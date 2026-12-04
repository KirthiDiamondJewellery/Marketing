"""v8_fullheight leaf-swing check AND plan drawings from ONE scene state (round 8).

For each tested leaf the REAL leaf meshes (frame, panel, field, pull) are rotated about their hinge edge (the stile away from the
pull) in 5 deg steps 0..90 and tested with BVH overlap + nearest distance against every other mesh whose height range overlaps the
leaf's (walls, doors - leaf, lining, hinges, handle -, fixtures, furniture). The plan is an orthographic render of the same blend
with the same rotated-leaf footprints (convex hull of the rotated vertices) drawn at 0/30/60/90 deg, the free-edge path, and the
nearest point pair at the tightest angle, so the numbers and the drawing cannot disagree.
    python3 swingplan.py <chain.blend> <outdir>        -> <outdir>/utility_door_plan.jpg, bed2_south_end_plan.jpg, swing_check.json"""
import bpy, sys, math, re, json, os
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
from PIL import Image, ImageDraw, ImageFont
src, outdir = sys.argv[1], sys.argv[2]
bpy.ops.wm.open_mainfile(filepath=src)
sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
try: FONT = ImageFont.truetype('DejaVuSans.ttf', 17); FONTS = ImageFont.truetype('DejaVuSans.ttf', 14)
except Exception: FONT = FONTS = ImageFont.load_default()


def mesh_world(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world
    vs = [mw @ v.co for v in me.vertices]; fs = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear(); return vs, fs


def wbb(objs):
    pts = [o.matrix_world @ V(c) for o in objs for c in o.bound_box]
    return V([min(p[i] for p in pts) for i in range(3)]), V([max(p[i] for p in pts) for i in range(3)])


def hull(pts):
    pts = sorted(set((round(p[0], 5), round(p[1], 5)) for p in pts))
    if len(pts) < 3: return pts
    def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def swing(label, parts, pull, front, own_prefixes, angles=range(0, 91, 5)):
    lo, hi = wbb(parts); c = (lo + hi) / 2
    ax = 0 if (hi.x - lo.x) > (hi.y - lo.y) else 1
    plo, phi = wbb([pull]); kp = (plo + phi) / 2
    hinge_w = lo[ax] if kp[ax] > c[ax] else hi[ax]
    face = hi if front[1 - ax] > 0 else lo
    hp = V((0, 0, 0)); hp[ax] = hinge_w; hp[1 - ax] = face[1 - ax]
    for sgn in (1, -1):
        R = Matrix.Translation(hp) @ Matrix.Rotation(math.radians(90 * sgn), 4, 'Z') @ Matrix.Translation(-hp)
        if (R @ c - c).dot(front) > 0: break
    base = []
    for o in parts + [pull]:
        vs, fs = mesh_world(o); b = len(base and base[0] or []); base.append((vs, fs))
    allv, allf = [], []
    for vs, fs in base:
        b = len(allv); allv += vs; allf += [tuple(b + i for i in f) for f in fs]
    reach = max((V((v.x, v.y, 0)) - V((hp.x, hp.y, 0))).length for v in allv) + 0.05
    zr = (min(v.z for v in allv), max(v.z for v in allv))
    targets = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render or any(o.name.startswith(p) for p in own_prefixes): continue
        if o.name.startswith(('Floor', 'Ceilings')): continue
        a, b_ = wbb([o])
        if b_.z < zr[0] or a.z > zr[1]: continue                          # entirely below / above the leaf: cannot be struck
        if b_.x < hp.x - reach or a.x > hp.x + reach or b_.y < hp.y - reach or a.y > hp.y + reach: continue
        vs, fs = mesh_world(o)
        if fs: targets.append((o.name, BVHTree.FromPolygons(vs, fs)))
    res = []
    for a in angles:
        R = Matrix.Translation(hp) @ Matrix.Rotation(math.radians(a * sgn), 4, 'Z') @ Matrix.Translation(-hp)
        rv = [R @ v for v in allv]; bl = BVHTree.FromPolygons(rv, allf)
        best = (9.0, None, None, None); hit = []
        for nm, bt in targets:
            if bl.overlap(bt): hit.append(nm)
            for v in rv[::2]:
                q = bt.find_nearest(v, 0.6)
                if q[0] is not None and q[3] < best[0]: best = (q[3], nm, v.copy(), q[0].copy())
        res.append(dict(angle=a, overlap=sorted(set(hit)), min_dist=round(best[0], 3), nearest=best[1], pa=best[2], pb=best[3],
                        hull=hull([(v.x, v.y) for v in rv])))
    tight = min((r for r in res if r['angle'] > 0), key=lambda r: r['min_dist'])
    print('SWING', label, 'hinge', (round(hp.x, 3), round(hp.y, 3)), 'free edge radius %.3f' % (reach - 0.05),
          ' '.join('%d:%s%.3f' % (r['angle'], 'HIT ' if r['overlap'] else '', r['min_dist']) for r in res if r['angle'] % 30 == 0),
          '| tightest %d deg %.3f m to %s' % (tight['angle'], tight['min_dist'], tight['nearest']), flush=True)
    return dict(label=label, hinge=hp, res=res, tight=tight, radius=reach - 0.05)


def short(n):
    if not n: return '-'
    n = re.sub(r'^(v8_rooms |v8_wallfix )', '', n); return n.replace('Bedroom 2 ', '').replace('Utility / Drying – ', '')[:28]


def objs(prefix, pat): return [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(prefix) and re.search(pat, o.name)]


def plan(name, centre, scale, rot_z, z_cam, tests, notes, dims=()):
    cd = bpy.data.cameras.new(name); cd.type = 'ORTHO'; cd.ortho_scale = scale; cd.clip_start = 0.01; cd.clip_end = 5
    co = bpy.data.objects.new(name, cd); sc.collection.objects.link(co); co.location = (centre[0], centre[1], z_cam)
    co.rotation_euler = (0, 0, math.radians(rot_z)); sc.camera = co
    ld = bpy.data.lights.new(name + ' fill', 'AREA'); ld.size = 3.0; ld.energy = 120; lo = bpy.data.objects.new(name + ' fill', ld)
    sc.collection.objects.link(lo); lo.location = (centre[0], centre[1], z_cam - 0.05)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 800, 100
    sc.view_settings.use_white_balance = True; sc.view_settings.white_balance_temperature = 4200; sc.view_settings.exposure = 0.3
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
    fp = os.path.join(outdir, name + '.jpg'); sc.render.filepath = fp
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(lo, do_unlink=True)
    im = Image.open(fp).convert('RGB'); W, H = im.size; dr = ImageDraw.Draw(im, 'RGBA')
    def P(x, y):
        c = world_to_camera_view(sc, co, V((x, y, 0.5))); return (c.x * W, (1 - c.y) * H)
    cols = {0: (255, 140, 0, 255), 30: (255, 170, 40, 200), 60: (255, 200, 80, 200), 90: (255, 90, 0, 255)}
    for t in tests:
        for r in t['res']:
            if r['angle'] in cols: dr.polygon([P(*p) for p in r['hull']], outline=cols[r['angle']], width=3 if r['angle'] in (0, 90) else 2)
        path = []
        for r in t['res']:                                          # free-edge path: the hull point farthest from the hinge
            far = max(r['hull'], key=lambda p: (p[0] - t['hinge'].x) ** 2 + (p[1] - t['hinge'].y) ** 2); path.append(P(*far))
        dr.line(path, fill=(255, 120, 0, 255), width=2)
        hx, hy = P(t['hinge'].x, t['hinge'].y); dr.ellipse((hx - 5, hy - 5, hx + 5, hy + 5), fill=(30, 30, 30, 255))
        tt = t['tight']
        if tt['pa'] is not None:
            a_, b_ = P(tt['pa'].x, tt['pa'].y), P(tt['pb'].x, tt['pb'].y)
            col = (200, 0, 0, 255) if tt['overlap'] else (0, 150, 60, 255)
            dr.line([a_, b_], fill=col, width=3); dr.ellipse((b_[0] - 4, b_[1] - 4, b_[0] + 4, b_[1] + 4), fill=col)
    for (x0, y0), (x1, y1), txt in dims:                                # dimension lines with ticks
        a_, b_ = P(x0, y0), P(x1, y1); dr.line([a_, b_], fill=(20, 60, 200, 255), width=2)
        for q in (a_, b_): dr.ellipse((q[0] - 3, q[1] - 3, q[0] + 3, q[1] + 3), fill=(20, 60, 200, 255))
        mx, my = (a_[0] + b_[0]) / 2, (a_[1] + b_[1]) / 2
        tw = dr.textlength(txt, font=FONTS); dr.rectangle((mx + 6, my - 10, mx + 10 + tw, my + 9), fill=(255, 255, 255, 220))
        dr.text((mx + 8, my - 9), txt, fill=(20, 60, 200, 255), font=FONTS)
    lines = notes + [f"{t['label']}: hinge ({t['hinge'].x:.3f}, {t['hinge'].y:.3f}), free edge r {t['radius']:.3f} m; "
                     + ', '.join(f"{r['angle']}° {'HIT' if r['overlap'] else 'clear'} {r['min_dist'] * 1000:.0f} mm ({short(r['nearest'])})" for r in t['res'] if r['angle'] % 30 == 0 and r['angle'])
                     + f"; tightest {t['tight']['angle']}°: {t['tight']['min_dist'] * 1000:.0f} mm to {t['tight']['nearest']}" for t in tests]
    wrapped = []                                                        # wrap long lines at '; ' / ', ' to the image width
    for ln in lines:
        f_ = FONT if ln in notes else FONTS; cur = ''
        for tok in re.split(r'(?<=[;,]) ', ln):
            if cur and dr.textlength(cur + ' ' + tok, font=f_) > W - 30: wrapped.append((cur, f_)); cur = '    ' + tok
            else: cur = (cur + ' ' + tok) if cur else tok
        wrapped.append((cur, f_))
    y = 8
    box_h = 10 + 22 * len(wrapped); dr.rectangle((6, 4, W - 6, 4 + box_h), fill=(255, 255, 255, 225))
    for ln, f_ in wrapped: dr.text((12, y), ln, fill=(20, 20, 20, 255), font=f_); y += 22
    im.save(fp, quality=92); print('PLAN', fp, flush=True)
    return fp


out = {}
# ---- utility: tall cupboard leaves vs the (closed) utility <-> wet-kitchen door, its lining / hinges / lever, walls, washer ...
U = 'v8_fullheight Utility / Drying tall cupboard '
ut = []
for tier in ('body', 'loft'):
    for k in (0, 1):
        parts = objs(U, rf'{tier} leaf{k} '); kn = objs(U, rf'{tier} knob{k}$')
        if parts and kn: ut.append(swing(f'utility {tier} leaf{k}', parts, kn[0], V((0, 1, 0)), (U, 'v8_fullheight Utility')))
door = [o for o in bpy.data.objects if o.name.startswith('Door Utility / Drying – Wet Kitchen') or o.name.startswith('v8_wallfix Door Utility / Drying – Wet Kitchen')]
lf = next((o for o in door if o.name.endswith(' leaf')), None)
door_note = f"utility <-> wet kitchen door leaf parked at {abs(math.degrees(lf.rotation_euler.z)):.0f} deg (closed), drawn as rendered" if lf else ''
fil = objs(U, r'filler')
fw = (wbb(fil)[1].x - wbb(fil)[0].x) if fil else 0
plan('utility_door_plan', (-6.95, 5.75), 2.6, 90, 2.86, [t for t in ut if t['label'].startswith('utility body')],
     [f'Utility tall cupboard: leaf swings from the real leaf meshes, same blend as the previews. {door_note}',
      f'scribed filler at the door end {fw * 1000:.0f} mm (70 mm added in r8). Orange = leaf footprint at 0/30/60/90 deg + free-edge path; green = nearest point pair at the tightest angle.'])
out['utility'] = ut
# ---- Bed 2 south end (rehinged leaves) vs bedside ledge + vase, sconce, walls, bed
W2 = 'v8_fullheight Bedroom 2 – Wardrobe #98 '
bt = []
for tier in ('lower', 'door', 'loft'):
    for k in (2, 3):
        parts = objs(W2, rf'{tier} leaf{k} '); kn = objs(W2, rf'{tier} pull{k} ring')
        if parts and kn: bt.append(swing(f'bed2 {tier} leaf{k}', parts, kn[0], V((-1, 0, 0)), (W2, 'Bedroom 2 – Wardrobe #98')))
ledge = bpy.data.objects.get('v8_rooms Bedroom 2 bedside ledge E'); sconce = [o for o in bpy.data.objects if o.name.startswith('v8_rooms Bedroom 2 sconce')]
dims = []
yfront = min(wbb(objs(W2, r'door leaf3 stile'))[0].x, 99)
if ledge:
    a, b_ = wbb([ledge])
    dims.append(((b_.x, a.y + 0.03), (yfront, a.y + 0.03), f'ledge to wardrobe face {abs(yfront - b_.x) * 1000:.0f} mm'))
    h3 = next((t for t in bt if t['label'] == 'bed2 lower leaf3'), None)
    if h3:
        dc = math.hypot(b_.x - h3['hinge'].x, b_.y - h3['hinge'].y)
        dims.append(((h3['hinge'].x, h3['hinge'].y), (b_.x, b_.y), f'hinge to ledge corner {dc * 1000:.0f} mm (leaf free edge r {h3["radius"] * 1000:.0f})'))
if sconce:
    a, b_ = wbb(sconce); dims.append(((b_.x, b_.y + 0.02), (yfront, b_.y + 0.02), f'sconce to wardrobe face {abs(yfront - b_.x) * 1000:.0f} mm'))
plan('bed2_south_end_plan', (-4.75, -4.75), 1.9, 0, 2.86, [t for t in bt if t['label'] in ('bed2 lower leaf3', 'bed2 door leaf3')],
     ['Bedroom 2 wardrobe, south end: end leaves hinged on the meeting stile (pull on the wall side); real leaf meshes, same blend.',
      'Orange = lower-tier leaf 3 + door-tier leaf 3 at 0/30/60/90 deg; green = nearest point pair at the tightest angle; blue = dimensions.'], dims)
out['bed2'] = bt
# ---- maid almirah: every leaf vs the return wall / door linings (no plan, numbers only)
MA = "v8_fullheight Maid's Room almirah "; mr = bpy.data.objects.get("v8_fullheight Maid's Room almirah")
if mr:
    fr = -(mr.matrix_world.to_3x3() @ V((0, 1, 0))).normalized(); mt = []
    for tier in ('body', 'loft'):
        for k in (0, 1):
            parts = objs(MA, rf'{tier} leaf{k} '); kn = objs(MA, rf'{tier} knob{k}$')
            if parts and kn: mt.append(swing(f'maid {tier} leaf{k}', parts, kn[0], fr, (MA, "v8_fullheight Maid")))
    out['maid'] = mt
json.dump({k: [dict(label=t['label'], hinge=[round(t['hinge'].x, 3), round(t['hinge'].y, 3)], free_edge_radius=round(t['radius'], 3),
                    steps=[dict(angle=r['angle'], overlap=r['overlap'], min_dist=r['min_dist'], nearest=r['nearest']) for r in t['res']])
               for t in v] for k, v in out.items()}, open(os.path.join(outdir, 'swing_check.json'), 'w'), indent=1)
print('ALL DONE', flush=True)
