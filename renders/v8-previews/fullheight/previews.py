"""previews for v8_fullheight (round 8): level cameras (verticals straight), lens shift to frame the ceiling, optional 2700 K
area fill, per-shot exposure. White balance per view from STYLE's ladder (c3ca23e): 3000 / 3250 / 3500 / 3800 / 4200 / 5000 K,
the LOWEST step passing ALL STYLE checks (cea2fe1): lit plaster median R-B >= +4 (8-bit), lit teak >= h14, teal h165-185, sage h85-110, plaster pixels found by ray-casting every
pixel of a 160 x 100 grid into the scene (hits on 'Walls*' / 'Ceilings' only, emitters / glow excluded); peacock teal must
sample hue 165-185, else step up; +0.25 EV only on 4200 / 5000 when the view is dim. Prints the sRGB hex of a 9x9 px patch at
each sample point.
    python3 previews.py <chain.blend> <outdir> [name-filter,...]       (SPP env = samples, default 64; PCT = resolution %)"""
import bpy, sys, math, os, colorsys
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view
from PIL import Image
src, outdir = sys.argv[1], sys.argv[2]; only = sys.argv[3].split(',') if len(sys.argv) > 3 else None
bpy.ops.wm.open_mainfile(filepath=src)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(os.environ.get('SPP', '64')); sc.cycles.use_denoising = True
try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
sc.render.resolution_percentage = int(os.environ.get('PCT', '100'))
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
K2700 = (1.0, 0.655, 0.385)
LADDER = (3000, 3250, 3500, 3800, 4200, 5000)
sc.view_settings.use_white_balance = True
# name, camera, aim (level), lens, frame-centre z, exposure EV, fill W (0 = none), sample points, extras
#   extras: low=(loc, target, W) 0.5 m 2700 K bounce at the base; res=(w, h); soften={light: radius m} (this camera only)
SHOTS = [
 ('bed2_wardrobe',         (-7.45, -3.60, 1.50), (-4.51, -5.30), 22, 2.03, 0.0, 0,   [(-4.33, -4.50, 1.50), (-4.33, -3.95, 1.60)], {}),
 ('bed2_cornice_corner',   (-6.40, -3.40, 1.55), (-4.36, -5.33), 40, 2.78, 0.0, 20,  [(-4.33, -4.60, 2.60)], {}),
 ('bed2_base',             (-5.25, -2.25, 0.60), (-4.30, -3.25), 28, 0.42, 0.2, 15,  [(-4.33, -3.40, 0.50), (-4.33, -3.75, 0.40)], {}),
 ('bed2_south_end',        (-5.75, -3.75, 1.10), (-4.55, -5.10), 24, 0.95, 0.0, 12,  [(-4.33, -5.00, 0.50)], {}),
 ('bed3_wardrobe',         ( 9.00,  1.55, 1.50), ( 8.47,  3.71), 26, 1.76, 0.0, 0,   [( 8.20,  3.71, 1.50), ( 7.70,  3.71, 1.40)], dict(res=(1024, 1280), soften={'Lamp 31': (3.0, 0.5)}, card=(39, 4.0, 0.6), teak_min=20)),
 ('bed3_cornice_corner',   ( 7.40,  2.00, 1.55), ( 9.55,  3.69), 40, 2.78, 0.25, 0,  [( 9.10,  3.71, 2.55)], dict(soften={'Lamp 31': 0.5}, card=(39, 2.0, 0.6), teak_min=22)),
 ('bed3_base',             ( 7.00,  2.60, 1.40), ( 8.60,  3.69), 24, 0.85, 0.45, 0,  [( 8.20,  3.71, 0.60), ( 8.70, 3.71, 0.60)], dict(soften={'Lamp 31': 0.5}, card=(27, 2.0, 0.6), teak_min=20)),
 ('maid_almirah',          (-6.60,  7.58, 1.50), (-5.50,  8.58), 24, 1.85, -0.3, 0,  [(-5.50,  8.56, 1.40)], {}),
 ('maid_base',             (-5.85,  7.60, 1.00), (-5.50,  8.58), 18, 0.45, 0.0, 0,   [(-5.50,  8.56, 0.50)], {}),
 ('maid_top',              (-5.85,  7.60, 1.55), (-5.50,  8.58), 18, 2.55, 0.0, 0,   [(-5.50,  8.56, 2.50)], {}),
 ('utility_straight',      (-6.52,  7.10, 1.50), (-7.00,  5.21), 24, 1.95, -1.5, 15,  [(-6.70,  5.21, 1.60), (-7.05, 5.21, 2.50)], dict(res=(800, 1280), low=((-6.89, 6.25, 1.0), (-6.89, 5.21, 0.25), 20))),
 ('utility_tall_cupboard', (-7.62,  5.62, 1.55), (-6.85,  5.21), 24, 2.20, -1.2, 0,  [(-6.95,  5.22, 2.45), (-7.05, 5.22, 1.90)], {}),
 ('utility_base',          (-6.95,  6.25, 0.70), (-6.85,  5.21), 24, 0.45, -1.8, 0,  [(-6.80,  5.22, 0.60), (-6.60, 5.22, 0.30)], dict(low=((-6.85, 5.90, 0.40), (-6.85, 5.21, 0.15), 25))),
]
PLASTER_SKIP = ('teal', 'peacock', 'tile', 'mural', 'stone', 'wood', 'teak', 'brass', 'glass', 'mirror', 'lamp', 'bulb', 'led')
GW, GH = 160, 100


def surface_masks(co):
    """ray-cast a GW x GH grid through the camera: (plaster pixels, teal pixels) as grid coordinates"""
    dg = bpy.context.evaluated_depsgraph_get(); mw = co.matrix_world
    fr = co.data.view_frame(scene=sc); tr, br_, bl, tl = [V(f) for f in fr]
    pl, te, names, tk, sg = [], [], {}, [], []
    for j in range(GH):
        for i in range(GW):
            u, v = (i + 0.5) / GW, 1 - (j + 0.5) / GH
            p = bl + (br_ - bl) * u + (tl - bl) * v
            d = (mw.to_3x3() @ p).normalized()
            hit, loc, nrm, fi, ob, _ = sc.ray_cast(dg, mw.translation, d)
            if not hit: continue
            mn = ''
            try:
                me = ob.data; mi = me.polygons[fi].material_index if fi < len(me.polygons) else 0
                mt = ob.material_slots[mi].material if mi < len(ob.material_slots) else None; mn = mt.name if mt else ''
            except Exception: pass
            low = mn.lower()
            if (ob.name.startswith('Walls') or ob.name.startswith('Ceilings')) and not any(k in low for k in PLASTER_SKIP):
                pl.append((i, j)); names[mn] = names.get(mn, 0) + 1
            if 'teal' in low or 'peacock' in low: te.append((i, j))
            if low.startswith('v8 old teak') and 'fillet' not in low: tk.append((i, j))
            if 'sage paint' in low: sg.append((i, j))
    return pl, te, names, tk, sg


MH = {}
TK = SG = []


def grade(rr, tmp, wb, pl, te):
    sc.view_settings.white_balance_temperature = wb; rr.save_render(tmp, scene=sc)
    full = Image.open(tmp).convert('RGB'); im = full.resize((GW, GH), Image.BOX); px = im.load()
    W_, H_ = full.size; sx_, sy_ = int(SAMP0.x * W_), int((1 - SAMP0.y) * H_)
    pb = [full.getpixel((i, j)) for i in range(max(0, sx_ - 4), min(W_, sx_ + 5)) for j in range(max(0, sy_ - 4), min(H_, sy_ + 5))]
    STEPHEX[wb] = '#%02x%02x%02x' % tuple(sum(q[k] for q in pb) // len(pb) for k in range(3)) if pb else '-'
    lit = [px[i, j] for i, j in pl if 70 < sum(px[i, j]) / 3 < 245 and max(px[i, j]) < 252]
    rb = sorted(q[0] - q[2] for q in lit); gb = sorted(q[1] - q[2] for q in lit)
    def mhue(ms, lo=60):
        hs_ = []
        for i, j in ms:
            if sum(px[i, j]) / 3 > lo:
                h_ = colorsys.rgb_to_hsv(*[c / 255 for c in px[i, j]])[0] * 360; hs_.append(h_ - 360 if h_ > 300 else h_)
        hs_.sort(); return hs_[len(hs_) // 2] if hs_ else None
    hues = [x for x in [mhue(te)] if x is not None]
    MH['teak'], MH['sage'] = mhue(TK), mhue(SG)
    mean = sum(sum(px[i, j]) for i in range(GW) for j in range(GH)) / (3 * GW * GH)
    return (rb[len(rb) // 2] if rb else None), len(lit), (hues[len(hues) // 2] if hues else None), mean, (gb[len(gb) // 2] if gb else None)


fill = low = None; saved = {}
for shot in SHOTS:
    name, cam, aim, lens, zc, ev, fw, samples, ex = shot
    if only and not any(k in name for k in only): continue
    rx, ry = ex.get('res', (1280, 800)); sc.render.resolution_x, sc.render.resolution_y = rx, ry
    sc.view_settings.exposure = ev + float(os.environ.get('EV_' + name, '0'))
    lamp = bpy.data.objects.get('v8fh preview room lamp')
    if lamp: bpy.data.objects.remove(lamp, do_unlink=True)
    real = any(o.type == 'LIGHT' and o.name.startswith('v8_lighting') and (o.matrix_world.translation - V((-7.12, 6.06, 2.8))).length < 0.4 for o in bpy.data.objects)
    if name.startswith('utility') and not real:                      # the room's 2700 K ceiling lamp on (unless v8_lighting's fitting is in)
        ld = bpy.data.lights.new('v8fh preview room lamp', 'AREA'); ld.size = 0.35; ld.energy = 80; ld.color = K2700
        lamp = bpy.data.objects.new('v8fh preview room lamp', ld); sc.collection.objects.link(lamp); lamp.location = (-7.12, 6.06, 2.78)
    for ln, r0 in saved.items():                                     # undo the previous camera's lamp softening
        L_ = bpy.data.objects.get(ln)
        if L_: L_.data.shadow_soft_size, L_.data.energy = r0
    saved = {}
    for ln, r in ex.get('soften', {}).items():                       # this camera only: a larger lamp radius, no wall hotspot
        L_ = bpy.data.objects.get(ln)
        if L_ and L_.type == 'LIGHT': saved[ln] = (L_.data.shadow_soft_size, L_.data.energy); L_.data.shadow_soft_size = r[0] if isinstance(r, tuple) else r
        if L_ and L_.type == 'LIGHT' and isinstance(r, tuple): L_.data.energy *= r[1]
    cam = V(cam); d = V((aim[0] - cam.x, aim[1] - cam.y, 0)); D = d.length; d.normalize()
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.05
    cd.shift_y = (zc - cam.z) / D * lens / 36.0
    co = bpy.data.objects.new(name, cd); sc.collection.objects.link(co); co.location = cam
    co.rotation_euler = (math.radians(90), 0, math.atan2(d.y, d.x) - math.radians(90)); sc.camera = co
    for L_ in (fill, low):
        if L_: bpy.data.objects.remove(L_, do_unlink=True)
    fill = low = None
    if fw:                                                   # soft 2700 K bounce from just behind / above the camera
        ld = bpy.data.lights.new(name + ' fill', 'AREA'); ld.size = 1.2; ld.energy = fw; ld.color = K2700
        fill = bpy.data.objects.new(name + ' fill', ld); sc.collection.objects.link(fill)
        fill.location = cam - d * 0.3 + V((0, 0, 0.6)); fill.rotation_euler = (V((aim[0], aim[1], zc)) - fill.location).to_track_quat('-Z', 'Y').to_euler()
    if ex.get('card'):                                       # r10: one shared 2700 K card for a room's views: W, size, shift to camera right
        cw, csz, csh = ex['card']; rt = V((d.y, -d.x, 0))
        ld = bpy.data.lights.new(name + ' card', 'AREA'); ld.size = csz; ld.energy = cw; ld.color = K2700
        fill = bpy.data.objects.new(name + ' card', ld); sc.collection.objects.link(fill)
        fill.location = cam - d * 0.3 + rt * csh + V((0, 0, 0.6)); fill.rotation_euler = (V((aim[0], aim[1], zc)) - fill.location).to_track_quat('-Z', 'Y').to_euler()
    if ex.get('low'):                                        # 0.5 m 2700 K bounce aimed at the base of the unit
        lowspec = ex['low']
        ld = bpy.data.lights.new(name + ' low', 'AREA'); ld.size = 0.5; ld.energy = lowspec[2]; ld.color = K2700
        low = bpy.data.objects.new(name + ' low', ld); sc.collection.objects.link(low); low.location = lowspec[0]
        low.rotation_euler = (V(lowspec[1]) - V(lowspec[0])).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    px = [world_to_camera_view(sc, co, V(p)) for p in samples]
    pl, te, names, TK, SG = surface_masks(co)
    sc.render.filepath = os.path.join(outdir, name + '.jpg')
    print('RENDER', name, 'shift %.3f' % cd.shift_y, 'plaster px', len(pl), names, 'teal px', len(te), flush=True)
    bpy.ops.render.render(write_still=False)
    rr = bpy.data.images['Render Result']; tmp = os.path.join(outdir, '_wb.png'); stats = {}; STEPHEX = {}; SAMP0 = px[0]
    # STYLE RENDER GRADE (apartment-13c cea2fe1): test EVERY ladder step; keep the LOWEST step passing ALL checks - lit plaster
    # median R-B >= +4; lit teak median >= h14; hero colours on-hue (teal h165-185, sage h85-110); else the smallest total miss
    wbv = None; miss = {}; HUES = {}
    for wb in LADDER:
        stats[wb] = grade(rr, tmp, wb, pl, te)
        rb, n, hue, mean, gb = stats[wb]; HUES[wb] = dict(MH)
        m = max(0, 4 - rb) if rb is not None else 0
        if MH['teak'] is not None and len(TK) >= 40: m += max(0, ex.get('teak_min', 14) - MH['teak'])   # hero views may ask more
        if hue is not None and len(te) >= 40: m += max(0, 165 - hue, hue - 185)
        if MH['sage'] is not None and len(SG) >= 40: m += max(0, 85 - MH['sage'], MH['sage'] - 110)
        miss[wb] = m
        if wbv is None and m == 0: wbv = wb
    if wbv is None: wbv = min(LADDER, key=lambda w: (miss[w], w))
    if wbv is None:
        wbv = 3500 if (len(te) > 0.15 * GW * GH) else 5000
    forced = os.environ.get('WB_' + name)
    if forced: wbv = int(forced)
    if wbv in (4200, 5000) and stats[wbv][3] < 95: sc.view_settings.exposure += 0.25
    sc.view_settings.white_balance_temperature = wbv; rr.save_render(sc.render.filepath, scene=sc)
    try: os.remove(tmp)
    except Exception: pass
    print('WBTEST', name, 'n=%d' % stats[3500][1], ' '.join('%d:R-B=%s%s%s%s,miss=%.0f' % (w, s[0], (',teal h%.0f' % s[2]) if s[2] is not None else '',
          (',teak h%.0f' % HUES[w]['teak']) if HUES[w].get('teak') is not None and len(TK) >= 40 else '',
          (',sage h%.0f' % HUES[w]['sage']) if HUES[w].get('sage') is not None and len(SG) >= 40 else '', miss[w]) for w, s in stats.items()),
          'sample0 per step', STEPHEX, '-> WB %d EV %+.2f%s' % (wbv, sc.view_settings.exposure, ' (forced)' if forced else ''), flush=True)
    im = Image.open(sc.render.filepath).convert('RGB'); W, H = im.size
    for p, c in zip(samples, px):
        x, y = int(c.x * W), int((1 - c.y) * H); x0, y0 = max(0, x - 4), max(0, y - 4)
        box = [im.getpixel((i, j)) for i in range(x0, min(W, x0 + 9)) for j in range(y0, min(H, y0 + 9))]
        if not box: print('SAMPLE', name, p, 'outside frame', tuple(c)); continue
        m = [sum(b[k] for b in box) // len(box) for k in range(3)]
        print('SAMPLE', name, 'WB %d' % wbv, 'EV %+.2f' % sc.view_settings.exposure, p, (x, y), '#%02x%02x%02x' % tuple(m), flush=True)
    print('DONE', name, flush=True)
print('ALL DONE', flush=True)
