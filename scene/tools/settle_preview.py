"""Before/after preview helper for mods/v8_settle.py.

    python3 settle_preview.py cams   <after.blend> <cams.json> name[,name..] ...   # pick 2 camera views per target (unobstructed, low, sees the base)
    python3 settle_preview.py render <any.blend> <cams.json> <out_dir> <tag> [spp]  # render every camera -> <out_dir>/<cam>_<tag>.jpg
"""
import re
import bpy, sys, json, math, os
from mathutils import Vector


def bbox(root):
    mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
    for o in [root] + list(root.children_recursive):
        if o.type != 'MESH': continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c); mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
    return mn, mx


def owner(o):
    while o.parent: o = o.parent
    return o


NEAR = float(os.environ.get('NEAR', 0.9))


def pick(names):
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); out = []
    boxes = []
    for o in bpy.data.objects:
        if o.parent is None and o.type in ('EMPTY', 'MESH') and o.name not in ('Walls', 'Ceilings', 'Openings') and not o.name.startswith('Floor'):
            a, b = bbox(o); e = b - a
            if 0 < e.x * e.y * e.z < 12: boxes.append((a - Vector((0.15,) * 3), b + Vector((0.15,) * 3)))
    inside = lambda p: any(a.x < p.x < b.x and a.y < p.y < b.y and a.z < p.z < b.z for a, b in boxes)
    for nm in names:
        r = bpy.data.objects[nm]; mn, mx = bbox(r); c = (mn + mx) / 2; size = (mx - mn).length
        tgt = Vector((c.x, c.y, mn.z + min(0.35, (mx.z - mn.z) * 0.45)))
        pts = [Vector((x, y, mn.z + 0.01)) for x in (mn.x, c.x, mx.x) for y in (mn.y, c.y, mx.y)] + [c]
        cands = []
        for dist in (max(2.3, size + 1.2), max(2.0, size + 0.8), 1.7):
            for k in range(16):
                a = k * math.pi / 8
                for hz in (1.5, 1.4):
                    cam = Vector((c.x + dist * math.cos(a), c.y + dist * math.sin(a), hz))
                    if inside(cam): continue
                    # camera must have air around it
                    if any(sc.ray_cast(dg, cam, Vector(d), distance=0.25)[0] for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, -1))): continue
                    up = sc.ray_cast(dg, cam, Vector((0, 0, 1)), distance=2.5); dn = sc.ray_cast(dg, cam, Vector((0, 0, -1)), distance=2.5)
                    if not (up[0] and dn[0] and owner(up[4]).name in ('Ceilings',) ): continue  # under the flat's ceiling = indoors
                    # clean foreground: nothing within 0.9 m across the view (no door leaf / chair back filling the frame)
                    fwd = (c - cam); yaw0 = math.atan2(fwd.y, fwd.x); near = False
                    for dy in (-0.45, -0.22, 0, 0.22, 0.45):
                        for pz in (-0.35, -0.1, 0.15):
                            v = Vector((math.cos(yaw0 + dy), math.sin(yaw0 + dy), pz)).normalized()
                            h = sc.ray_cast(dg, cam, v, distance=NEAR)
                            if h[0] and not owner(h[4]).name.startswith('Floor'): near = True; break
                        if near: break
                    if near: continue
                    vis = 0
                    for p in pts:
                        d = p - cam; h = sc.ray_cast(dg, cam, d.normalized(), distance=d.length + 0.05)
                        if h[0] and owner(h[4]) is r: vis += 1
                    cands.append((vis, -dist, hz, a, cam))
        cands.sort(key=lambda t: (t[0], -t[1], -t[2]), reverse=True)
        chosen = []
        for cd in cands:
            if cd[0] < 2: break
            if all(abs(math.remainder(cd[3] - o[3], 2 * math.pi)) > math.radians(60) for o in chosen): chosen.append(cd)
            if len(chosen) == 2: break
        for i, cd in enumerate(chosen):
            cam = cd[4]; d = tgt - cam
            out.append({'target': nm, 'cam': f'{nm.split(" – ")[-1].replace("#", "").replace(" ", "_").replace("/", "_")}_{i}',
                        'loc': list(cam), 'look': list(tgt), 'lens': 24, 'vis': cd[0]})
    return out


def render(cams, out, tag, spp):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True
    c.use_denoising = True
    try: c.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 800, 100
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 88
    # render grade (STYLE.md @380a094): lamps stay 2700 K, albedos true; camera WB per view: 3500 K where lamps light the main
    # surfaces, 5000 K (+ up to 0.5 EV when dim) where daylight does. 'wb'/'ev' per camera come from `classify` (measured, not guessed).
    sc.view_settings.use_white_balance = True
    ev0 = sc.view_settings.exposure
    # PREVIEW CHAIN ONLY (coordinator r4 item 6b): the interim v8_wallfix walk-in dressing-mirror set stands in the master-bath door
    # approach; v8_master_walkin_a2 (later in the shipped chain) replaces it. Hidden here for the previews, never in the module.
    for o in bpy.data.objects:
        if re.match(r'^v8_wallfix Master Walk-in – (dressing mirror|mirror sconce 1)', o.name) and not o.hide_render:
            o.hide_render = True; print('preview-only hide:', o.name, flush=True)
    cam = bpy.data.objects.get('Camera')
    for k in cams:
        sc.view_settings.white_balance_temperature = k.get('wb', 5000); sc.view_settings.exposure = ev0 + k.get('ev', 0.0)
        _aim(cam, k); sc.camera = cam
        sc.render.filepath = os.path.join(out, f'{k["cam"]}_{tag}.jpg'); bpy.ops.render.render(write_still=True)
        print('wrote', sc.render.filepath, 'wb', k.get('wb', 5000), 'ev', k.get('ev', 0.0), flush=True)


def _aim(cam, k):
        loc = Vector(k['loc'])
        if k.get('ortho'):     # top-down plan view for clearance QA (camera below the ceiling, pendants clipped by clip_start)
            cam.data.type = 'ORTHO'; cam.data.ortho_scale = k['ortho']; cam.location = loc
            cam.rotation_euler = (0, 0, math.radians(k.get('rot', 0))); cam.data.shift_x = cam.data.shift_y = 0
            cam.data.clip_start = k.get('clip', 0.05); cam.data.clip_end = 10; return
        cam.data.type = 'PERSP'
        look = Vector(k['look'])
        # level camera (straight verticals), aim with a vertical lens shift instead of tilting
        d = look - loc; h = math.hypot(d.x, d.y); yaw = math.atan2(d.y, d.x)
        cam.location = loc; cam.rotation_euler = (math.pi / 2, 0, yaw - math.pi / 2); cam.data.lens = k['lens']
        cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36
        cam.data.shift_x = 0; cam.data.shift_y = max(-0.33, min(0.0, d.z / h * k['lens'] / 36))
        cam.data.clip_start = 0.05; cam.data.clip_end = 100


def classify(cams, path_out):
    """per camera: render small lamp-only and daylight-only passes, mean linear luminance of each -> wb (3500 if lamps dominate else 5000);
    ev +0.5 / +0.25 when the combined frame is dim. Writes the cams list back with 'wb', 'ev', 'lum_lamp', 'lum_day'."""
    import numpy as np
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = 8; c.use_denoising = False
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 256, 160, 100
    sc.render.image_settings.file_format = 'OPEN_EXR'; cam = bpy.data.objects.get('Camera')
    lamps = [o for o in sc.objects if o.type == 'LIGHT' and o.data.type != 'SUN']; suns = [o for o in sc.objects if o.type == 'LIGHT' and o.data.type == 'SUN']
    w = sc.world; bg = [n for n in (w.node_tree.nodes if w and w.use_nodes else []) if n.type == 'BACKGROUND']
    bgs = [n.inputs['Strength'].default_value for n in bg]
    def lum(fp):
        im = bpy.data.images.load(fp); a = np.array(im.pixels[:]).reshape(-1, 4)[:, :3]; bpy.data.images.remove(im)
        return a @ np.array([0.2126, 0.7152, 0.0722])
    tmp = os.path.join(os.path.dirname(path_out), '_cls.exr')
    for k in cams:
        _aim(cam, k); sc.camera = cam; r = {}
        for mode in ('lamp', 'day'):
            for o in lamps: o.hide_render = (mode == 'day')
            for o in suns: o.hide_render = (mode == 'lamp')
            for n, v in zip(bg, bgs): n.inputs['Strength'].default_value = 0.0 if mode == 'lamp' else v
            sc.render.filepath = tmp; bpy.ops.render.render(write_still=True); r[mode] = lum(tmp)
        for o in lamps + suns: o.hide_render = False
        for n, v in zip(bg, bgs): n.inputs['Strength'].default_value = v
        # main surfaces = the lit area of the frame: share of non-dark pixels whose light is mostly lamp (by area, not by energy,
        # so one bright pendant cannot outvote a day-lit floor)
        Lt = r['lamp'] + r['day']; lit = Lt > max(0.01, np.percentile(Lt, 20) * 0.5)
        share = float((r['lamp'][lit] > r['day'][lit]).mean()) if lit.any() else 1.0; tot = float(Lt.mean())
        k['lum_lamp'], k['lum_day'], k['lamp_area_share'] = round(float(r['lamp'].mean()), 4), round(float(r['day'].mean()), 4), round(share, 3)
        k['wb'] = 3500 if share >= 0.5 else 5000
        k['ev'] = 0.0 if k['wb'] == 3500 else (0.5 if tot < 0.08 else 0.25 if tot < 0.14 else 0.0)
        print('cls', k['cam'], k['lum_lamp'], k['lum_day'], k['lamp_area_share'], k['wb'], k['ev'], flush=True)
    json.dump(cams, open(path_out, 'w'), indent=1)


def classify2(cams, path_out):
    """per camera: one small combined render, graded twice (WB 3500 / 5000 is a view transform, no re-render). The main surfaces'
    near-neutral pixels (walls, whites, marble: bright, low chroma) decide: 3500 K when they stay warm-neutral (R >= B) at 3500 K,
    i.e. lamps really light them; otherwise daylight dominates the surfaces' colour -> 5000 K, +0.25/+0.5 EV if the frame is dim.
    Energy alone misleads: a 2700 K lamp is only mildly warm at 3500 K, skylight turns strongly blue."""
    import numpy as np
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = 12; c.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 320, 200, 100
    sc.render.image_settings.file_format = 'PNG'; cam = bpy.data.objects.get('Camera'); vs = sc.view_settings; vs.use_white_balance = True
    tmp = os.path.join(os.path.dirname(path_out), '_cls2.png')
    def grade(wb):
        vs.white_balance_temperature = wb; bpy.data.images['Render Result'].save_render(tmp, scene=sc)
        im = bpy.data.images.load(tmp); a = np.array(im.pixels[:]).reshape(-1, 4)[:, :3]; bpy.data.images.remove(im); return a
    for k in cams:
        _aim(cam, k); sc.camera = cam; bpy.ops.render.render(); a35 = grade(3500); a50 = grade(5000)
        # neutral = bright and low saturation under BOTH grades (excludes warm wood/rugs, which stay saturated at 5000 K)
        def sat(a): return (a.max(1) - a.min(1)) / np.maximum(a.max(1), 1e-3)
        L = a50.mean(1); neut = (L > np.percentile(L, 70)) & (sat(a50) < 0.12) & (sat(a35) < 0.20)
        if neut.sum() < 40: neut = (L > np.percentile(L, 70)) & (sat(a50) < 0.2)
        k['neutral_px'] = int(neut.sum())
        rb35 = float(np.median(a35[neut, 0] - a35[neut, 2])); rb50 = float(np.median(a50[neut, 0] - a50[neut, 2]))
        k['rb_3500'], k['rb_5000'] = round(rb35, 3), round(rb50, 3)
        k['wb'] = 3500 if rb35 >= 0.0 else 5000
        Lm = float(np.median(a50.mean(1)))
        k['ev'] = 0.0 if k['wb'] == 3500 else (0.5 if Lm < 0.25 else 0.25 if Lm < 0.35 else 0.0)
        print('cls2', k['cam'], k['rb_3500'], k['rb_5000'], k['wb'], k['ev'], round(Lm, 3), flush=True)
    vs.white_balance_temperature = 5000
    json.dump(cams, open(path_out, 'w'), indent=1)


if __name__ == '__main__':
    a = sys.argv[1:]
    bpy.ops.wm.open_mainfile(filepath=a[1])
    if a[0] == 'classify2':
        classify2(json.load(open(a[2])), a[3])
    elif a[0] == 'classify':
        classify(json.load(open(a[2])), a[3])
    elif a[0] == 'cams':
        names = [n for s in a[3:] for n in s.split('|')]
        json.dump(pick(names), open(a[2], 'w'), indent=1)
    else:
        os.makedirs(a[3], exist_ok=True)
        render(json.load(open(a[2])), a[3], a[4], int(a[5]) if len(a) > 5 else 64)
