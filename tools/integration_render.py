"""One eye-level overview still per room of the integrated blend, so cross-package conflicts are visible.

    python3.13 tools/integration_render.py [--blend ~/w/out/v8.blend] [--out renders/v8-integration] [--spp 48] [--res 1280x800]
                                           [--rooms 'Living,Dining'] [--list]

Rooms = every 'Floor <Room>' object (20). Camera: 1.50 m eye height, verticals straight (pitch 0, lens shift -0.08), placed 0.30 m in from
one of the room's four corners and aimed at the opposite corner; the corner is picked by a ray fan (largest median free distance inside the
camera's field of view, camera not inside any object). Lens 16-20 mm by room size. Cycles CPU + OIDN, 2700 K lamps as built; camera grade
use_white_balance on, chosen PER VIEW (STYLE.md @380a094): two tiny probe renders (daylight only / lamps only) decide; lamp-dominant -> 3500 K,
daylight-dominant -> 5000 K (+ up to 0.5 EV if dim). Every retuned material is sampled in the render -> SAMPLES.md (target vs rendered, per-camera WB).
"""
import bpy, os, sys, math, json, time, argparse, tempfile
import numpy as np
from mathutils import Vector, Euler

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTDOOR = ('Deck & Terrace Garden', 'West Balcony')


def args():
    ap = argparse.ArgumentParser(); ap.add_argument('--blend', default='~/w/out/v8.blend')
    ap.add_argument('--out', default=os.path.join(REPO, 'renders', 'v8-integration')); ap.add_argument('--spp', type=int, default=48)
    ap.add_argument('--res', default='1280x800'); ap.add_argument('--rooms', default=''); ap.add_argument('--list', action='store_true')
    ap.add_argument('--threads', type=int, default=0); ap.add_argument('--force', action='store_true')
    ap.add_argument('--build-log', default='~/w/out/integration/build_log.json')
    ap.add_argument('--view', action='append', default=[], help='extra fixed view NAME,ROOM,X,Y,Z,YAW_DEG,LENS (repeatable), e.g. dining_wall,Dining,0.7,1.8,1.5,180,20')
    ap.add_argument('--probe-only', action='store_true', help='only the per-room WB probe -> views.json (for walk_v8 wbplan), no full renders')
    ap.add_argument('--grade', default='auto', help="'auto' (neutral R-B test, coordinator 18:49), 'energy' (daylight vs lamp luminance), or a fixed WB in K")
    return ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])


def rooms():
    out = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith('Floor ') and o.name not in ('Floor slab',):
            bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
            out.append((o.name[6:], (min(v.x for v in bb), min(v.y for v in bb), max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb))))
    return sorted(out, key=lambda r: r[0])


def pick_camera(name, r, dg, lens):
    x0, y0, x1, y1, fz = r; z = fz + 1.50; ins = 0.30
    if x1 - x0 < 2 * ins + 0.2: ins = (x1 - x0) / 3
    best = None
    hfov = 2 * math.atan(36 / 2 / lens)
    for cx, cy, tx, ty in ((x0, y0, x1, y1), (x1, y0, x0, y1), (x1, y1, x0, y0), (x0, y1, x1, y0)):
        p = Vector((cx + (ins if cx == x0 else -ins), cy + (ins if cy == y0 else -ins), z))
        t = Vector((tx, ty, z)); d = (t - p).normalized(); yaw = math.atan2(d.y, d.x)
        # camera inside something? (upward + downward rays both hit very close)
        up = bpy.context.scene.ray_cast(dg, p, Vector((0, 0, 1)))
        dn = bpy.context.scene.ray_cast(dg, p, Vector((0, 0, -1)))
        if (up[0] and (up[1] - p).length < 0.05) or (dn[0] and (dn[1] - p).length < 0.05): continue
        free = []
        for k in range(15):
            a = yaw - hfov / 2 + hfov * k / 14
            for el in (-0.25, 0.0, 0.2):
                v = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)))
                h = bpy.context.scene.ray_cast(dg, p, v)
                free.append((h[1] - p).length if h[0] else 8.0)
        free.sort(); med = free[len(free) // 2]; near = free[int(len(free) * 0.15)]
        score = med + 0.5 * min(near, 1.5)
        if best is None or score > best[0]: best = (score, p, yaw)
    if best is None: p = Vector(((x0 + x1) / 2, (y0 + y1) / 2, z)); best = (0, p, 0.0)
    return best[1], best[2]


DAY_WORDS = ('sun', 'window', 'daylight', 'sky')


def _mean_lum(path):
    im = bpy.data.images.load(path); px = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(px); bpy.data.images.remove(im)
    px = px.reshape(-1, 4); return float((px[:, :3] @ np.array([0.2126, 0.7152, 0.0722])).mean())


SAGE_ROOMS = ('Kitchen', 'Wet Kitchen')       # sage kitchens (the walk-in pantry is inside the Wet Kitchen)


def probe_wb(sc, tmp, room='', spp=8, res=(160, 100)):
    """RENDER GRADE (STYLE.md @380a094): which source lights the view? Two tiny renders, daylight only (lamps hidden) and lamps only
    (world strength 0, sun hidden). Daylight-dominant -> WB 5000 K (+ up to 0.5 EV if dim); lamp-dominant -> 3500 K."""
    r = sc.render; c = sc.cycles; keep = (r.resolution_x, r.resolution_y, c.samples, c.use_denoising, r.filepath, r.image_settings.file_format)
    r.resolution_x, r.resolution_y = res; c.samples = spp; c.use_denoising = False; r.image_settings.file_format = 'OPEN_EXR'
    lights = [o for o in bpy.data.objects if o.type == 'LIGHT' and not o.hide_render]
    day = [o for o in lights if o.data.type == 'SUN' or any(w in o.name.lower() for w in DAY_WORDS)]
    lamps = [o for o in lights if o not in day]
    bgs = [n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'] if sc.world and sc.world.node_tree else []
    bg0 = [n.inputs['Strength'].default_value for n in bgs]
    out = {}
    try:
        for o in lamps: o.hide_render = True
        r.filepath = os.path.join(tmp, '_probe_day'); bpy.ops.render.render(write_still=True); out['day'] = _mean_lum(r.filepath + '.exr')
        for o in lamps: o.hide_render = False
        for o in day: o.hide_render = True
        for n in bgs: n.inputs['Strength'].default_value = 0.0
        r.filepath = os.path.join(tmp, '_probe_lamp'); bpy.ops.render.render(write_still=True); out['lamp'] = _mean_lum(r.filepath + '.exr')
    finally:
        for o in lights: o.hide_render = False
        for n, v in zip(bgs, bg0): n.inputs['Strength'].default_value = v
        r.resolution_x, r.resolution_y, c.samples, c.use_denoising, r.filepath, r.image_settings.file_format = keep
    tot = out['day'] + out['lamp']; frac = out['day'] / tot if tot > 0 else 0.0
    if frac >= 0.5:
        wb = 5000.0; ev = round(min(0.5, max(0.0, math.log2(DIM_LUM / max(tot, 1e-6)))), 2)
    else: wb, ev = (3000.0 if room in SAGE_ROOMS else 3500.0), 0.0       # STYLE 8aff4d0: lamp-lit sage kitchens 3000 K (higher WB = warmer = more olive)
    return dict(wb=wb, ev=ev, daylight_fraction=round(frac, 3), lum_day=round(out['day'], 4), lum_lamp=round(out['lamp'], 4))


DIM_LUM = 0.12      # mean linear luminance below which a daylight view gets up to +0.5 EV


def _neutral_rb(path):
    """median R-B (8-bit) of the bright, low-saturation pixels of a display-referred image, + mean luma"""
    from PIL import Image
    a = np.asarray(Image.open(path).convert('RGB')).astype(np.float32).reshape(-1, 3)
    mx = a.max(1); mn = a.min(1); sat = (mx - mn) / np.maximum(mx, 1); luma = a @ np.array([0.2126, 0.7152, 0.0722])
    sel = (luma > np.percentile(luma, 60)) & (sat < 0.18)
    if sel.sum() < 30: sel = luma > np.percentile(luma, 70)
    return float(np.median(a[sel, 0] - a[sel, 2])), float(luma.mean())


WARM_RB = 4.0       # neutrals count as warm when the median R-B of bright neutrals is >= this (8-bit)
DIM_LUMA = 105.0    # mean display luma (0-255) under which a 5000 K view gets +0.25 EV (+0.5 under DIM_LUMA - 25)


def probe_wb2(sc, tmp, room='', spp=16, res=(320, 200), cam=None, dg=None):
    """RENDER GRADE (coordinator 18:49, helper T's classify2 test): render one small denoised probe, grade it at 3500 K (3000 K for the
    lamp-lit sage kitchens) and at 5000 K, and judge the median R-B of bright low-saturation pixels: neutrals still warm at the lamp
    WB -> keep it; else 5000 K (+0.25 / +0.5 EV if dim). Daylit skylight share turns neutrals blue at 3500 K even when lamps carry more energy."""
    r = sc.render; c = sc.cycles; vs = sc.view_settings
    keep = (r.resolution_x, r.resolution_y, c.samples, r.filepath, vs.white_balance_temperature, vs.exposure)
    r.resolution_x, r.resolution_y = res; c.samples = spp
    try:
        bpy.ops.render.render()
        rr = bpy.data.images['Render Result']; out = {}
        lamp_wb = 3000.0 if room in SAGE_ROOMS else 3500.0
        for wb in (lamp_wb, 5000.0):
            vs.white_balance_temperature = wb; pth = os.path.join(tmp, f'_probe_{int(wb)}.png')
            rr.save_render(filepath=pth, scene=sc); out[wb] = _neutral_rb(pth)
    finally:
        r.resolution_x, r.resolution_y, c.samples, r.filepath, vs.white_balance_temperature, vs.exposure = keep
    rb_l, luma_l = out[lamp_wb]; rb_d, luma_d = out[5000.0]
    teal = material_fraction(sc, cam, dg, TEAL_KEYS) if cam is not None else 0.0
    rule = 'neutral R-B'
    if rb_l >= WARM_RB: wb, ev = lamp_wb, 0.0
    else:
        wb = 5000.0; ev = 0.5 if luma_d < DIM_LUMA - 25 else 0.25 if luma_d < DIM_LUMA else 0.0
    if wb == 5000.0 and teal > 0.15:          # STYLE 5ca94fa: 5000 K turns the peacock-teal limewash forest green
        wb = 3500.0; ev = 0.5 if luma_l < DIM_LUMA - 25 else 0.25 if luma_l < DIM_LUMA else 0.0; rule = 'teal wall > 15 % of frame -> 3500 K'
    return dict(wb=wb, ev=ev, test=rule, rb_at_lamp_wb=round(rb_l, 1), lamp_wb=lamp_wb, rb_at_5000=round(rb_d, 1), luma_5000=round(luma_d, 1),
                teal_fraction=round(teal, 3))


BRASS_LIT = '#a88a55-#c2a46e (lit)'
TEAL_KEYS = ('peacock-teal', 'peacock teal')


def is_teal(name):        # coordinator 23:58: also any material named with both 'teal' and 'lime' (P r8 rename)
    n = name.lower(); return any(t in n for t in TEAL_KEYS) or ('teal' in n and 'lime' in n)       # v8_diningwall option B limewash (dining run + family west wall)
TEAL_HUE = (165.0, 185.0)


def material_fraction(sc, cam, dg, keys, nx=64, ny=40):
    """share of the frame whose first hit uses a material named with any of keys (ray cast through the camera frame)"""
    frame = cam.data.view_frame(scene=sc); mw = cam.matrix_world; o = mw.translation
    tr, br, bl, tl = [mw @ v for v in frame]; n = k = 0
    for j in range(ny):
        for i in range(nx):
            p = tl + (tr - tl) * ((i + 0.5) / nx) + (bl - tl) * ((j + 0.5) / ny); n += 1
            ok, loc, nrm, fi, ob, _ = sc.ray_cast(dg, o, (p - o).normalized())
            if not ok or ob is None or ob.type != 'MESH' or not ob.material_slots: continue
            ev = ob.evaluated_get(dg).data
            mi = ev.polygons[fi].material_index if fi < len(ev.polygons) else 0
            m = ob.material_slots[min(mi, len(ob.material_slots) - 1)].material
            if m is not None and (any(t in m.name.lower() for t in keys) or (keys is TEAL_KEYS and is_teal(m.name))): k += 1
    return k / max(n, 1)


def material_mask(sc, cam, dg, keys, nx=64, ny=40):
    """(u, v) frame positions whose first hit uses a material named with any of keys"""
    frame = cam.data.view_frame(scene=sc); mw = cam.matrix_world; o = mw.translation
    tr, br, bl, tl = [mw @ v for v in frame]; pts = []
    for j in range(ny):
        for i in range(nx):
            u = (i + 0.5) / nx; v = (j + 0.5) / ny; p = tl + (tr - tl) * u + (bl - tl) * v
            ok, loc, nrm, fi, ob, _ = sc.ray_cast(dg, o, (p - o).normalized())
            if not ok or ob is None or ob.type != 'MESH' or not ob.material_slots: continue
            ev = ob.evaluated_get(dg).data; mi = ev.polygons[fi].material_index if fi < len(ev.polygons) else 0
            m = ob.material_slots[min(mi, len(ob.material_slots) - 1)].material
            if m is not None and any(t in m.name.lower() for t in keys): pts.append((u, v))
    return pts, nx * ny


def _hue_at(path, pts):
    import colorsys
    from PIL import Image
    im = Image.open(path).convert('RGB'); w, h = im.size; px = im.load()
    cols = [px[min(w - 1, int(u * w)), min(h - 1, int(v * h))] for u, v in pts]
    if not cols: return None
    lum = sorted(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2] for c in cols); cut = lum[len(lum) // 2]
    lit = [c for c in cols if 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2] >= cut] or cols
    med = [sorted(c[k] for c in lit)[len(lit) // 2] for k in range(3)]
    return round(colorsys.rgb_to_hsv(*(x / 255 for x in med))[0] * 360, 1)


LAMP_WBS = (3000.0, 3250.0, 3500.0)     # STYLE 6b23080: lowest lamp WB that keeps neutrals warm (teak h28 renders h16 at 3500 K)


def probe_wb3(sc, tmp, room='', spp=16, res=(320, 200), cam=None, dg=None):
    """STYLE 6b23080 + 5ca94fa: lamp-lit -> the LOWEST of 3000 / 3250 / 3500 K at which bright neutrals stay warm (R-B >= WARM_RB) and the
    peacock-teal limewash (if in view) stays at hue 165-185 (else step up); no lamp WB keeps neutrals warm -> daylight 5000 K (+0.25/0.5 EV if
    dim), unless the teal wall fills > 15 % of the frame -> 3500 K. Every candidate's R-B / teal hue is recorded."""
    r = sc.render; c = sc.cycles; vs = sc.view_settings
    keep = (r.resolution_x, r.resolution_y, c.samples, vs.white_balance_temperature, vs.exposure)
    r.resolution_x, r.resolution_y = res; c.samples = spp
    teal_pts, n = material_mask(sc, cam, dg, TEAL_KEYS) if cam is not None else ([], 1)
    teal = len(teal_pts) / max(n, 1); cand = {}
    try:
        bpy.ops.render.render(); rr = bpy.data.images['Render Result']
        for wb in LAMP_WBS + (5000.0,):
            vs.white_balance_temperature = wb; pth = os.path.join(tmp, f'_probe_{int(wb)}.png'); rr.save_render(filepath=pth, scene=sc)
            rb, luma = _neutral_rb(pth); cand[wb] = dict(rb=round(rb, 1), luma=round(luma, 1), teal_hue=_hue_at(pth, teal_pts) if teal > 0.01 else None)
    finally:
        r.resolution_x, r.resolution_y, c.samples, vs.white_balance_temperature, vs.exposure = keep
    teal_ok = lambda wb: cand[wb]['teal_hue'] is None or TEAL_HUE[0] <= cand[wb]['teal_hue'] <= TEAL_HUE[1]
    dimev = lambda lu: 0.5 if lu < DIM_LUMA - 25 else 0.25 if lu < DIM_LUMA else 0.0
    warm = [wb for wb in LAMP_WBS if cand[wb]['rb'] >= WARM_RB]
    if warm:
        ok = [wb for wb in LAMP_WBS if wb >= warm[0] and teal_ok(wb)]
        wb = ok[0] if ok else warm[0]; ev = 0.0
        rule = 'lowest warm lamp WB' + ('' if ok and wb == warm[0] else ' (stepped up for teal)' if ok else ' (teal out of range at every lamp WB)')
    elif teal > 0.15:
        wb = 3500.0; ev = dimev(cand[3500.0]['luma']); rule = 'teal wall > 15 % of frame -> 3500 K'
    else:
        wb = 5000.0; ev = dimev(cand[5000.0]['luma']); rule = 'daylight (no lamp WB keeps neutrals warm)'
    return dict(wb=wb, ev=ev, test=rule, teal_fraction=round(teal, 3), candidates={str(int(k)): v for k, v in cand.items()})


TEAK_MIN_HUE = 14.0; EMERALD_HUE = (148.0, 165.0)     # STYLE 5db0a49
SAGE_HUE = (55.0, 85.0)                                # STYLE 20a7bfd (sage kitchens, lit hue accepted at 3000 K)
WB_LADDER = (3000.0, 3250.0, 3500.0, 3800.0, 4200.0, 5000.0)     # coordinator 19:52: lowest step whose neutrals stay warm
NEUTRAL_OBJS = ('Walls', 'Ceilings')                              # cream lime plaster: the neutral reference (no emitters / lamp glows)


def hit_mask(sc, cam, dg, pred, nx=80, ny=50):
    """(u, v) frame positions whose first ray hit satisfies pred(object, material)"""
    frame = cam.data.view_frame(scene=sc); mw = cam.matrix_world; o = mw.translation
    tr, br, bl, tl = [mw @ v for v in frame]; pts = []
    for j in range(ny):
        for i in range(nx):
            u = (i + 0.5) / nx; v = (j + 0.5) / ny; p = tl + (tr - tl) * u + (bl - tl) * v
            ok, loc, nrm, fi, ob, _ = sc.ray_cast(dg, o, (p - o).normalized())
            if not ok or ob is None or ob.type != 'MESH': continue
            m = None
            if ob.material_slots:
                ev = ob.evaluated_get(dg).data; mi = ev.polygons[fi].material_index if fi < len(ev.polygons) else 0
                m = ob.material_slots[min(mi, len(ob.material_slots) - 1)].material
            if pred(ob, m): pts.append((u, v))
    return pts, nx * ny


def _emissive(m):
    if m is None or not m.use_nodes: return False
    for n in m.node_tree.nodes:
        if n.type == 'EMISSION': return True
        if n.type == 'BSDF_PRINCIPLED' and (n.inputs['Emission Strength'].is_linked or n.inputs['Emission Strength'].default_value > 0) \
                and (n.inputs['Emission Color'].is_linked or max(n.inputs['Emission Color'].default_value[:3]) > 0.001): return True
    return False


def _rb_at(path, pts):
    """median R-B of the given positions, lit half, clipped / near-white glow pixels (luma > 245) excluded"""
    from PIL import Image
    im = Image.open(path).convert('RGB'); w, h = im.size; px = im.load()
    cols = [px[min(w - 1, int(u * w)), min(h - 1, int(v * h))] for u, v in pts]
    cols = [c for c in cols if 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2] <= 245]
    if len(cols) < 12: return None, None
    lum = sorted(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2] for c in cols); cut = lum[len(lum) // 2]
    lit = [c for c in cols if 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2] >= cut]
    rb = sorted(c[0] - c[2] for c in lit); return float(rb[len(rb) // 2]), float(sum(lum) / len(lum))


def probe_wb4(sc, tmp, room='', spp=16, res=(320, 200), cam=None, dg=None):
    """coordinator 19:52 (STYLE 6b23080 widened): one probe graded at every WB_LADDER step; neutral = lit cream Walls / Ceilings pixels
    (emitters and glows excluded); pick the LOWEST step with R-B >= WARM_RB, stepping up while the peacock-teal limewash leaves hue 165-185;
    teal > 15 % of frame and the pick is 5000 K with teal broken -> 3500 K. Falls back to bright-neutral pixels (non-emissive) without plaster in view."""
    r = sc.render; c = sc.cycles; vs = sc.view_settings
    keep = (r.resolution_x, r.resolution_y, c.samples, vs.white_balance_temperature, vs.exposure)
    r.resolution_x, r.resolution_y = res; c.samples = spp
    neut, n = hit_mask(sc, cam, dg, lambda ob, m: ob.name in NEUTRAL_OBJS and not _emissive(m))
    teal_pts, _ = hit_mask(sc, cam, dg, lambda ob, m: m is not None and is_teal(m.name))
    # STYLE 5db0a49 hero hues: lit teak >= h14 (below reads mauve), the emerald family sofa h148-165
    teak_pts, _ = hit_mask(sc, cam, dg, lambda ob, m: m is not None and 'teak' in m.name.lower() and 'walnut' not in m.name.lower())
    emer_pts, _ = hit_mask(sc, cam, dg, lambda ob, m: m is not None and 'emerald' in m.name.lower())
    sage_room = room in SAGE_ROOMS                     # STYLE ee9ea2a: sage band first in the sage kitchens, teak floor relaxed to h12
    sage_pts, _ = hit_mask(sc, cam, dg, lambda ob, m: m is not None and 'sage' in m.name.lower() and 'fabric' not in m.name.lower()) if sage_room else ([], 0)
    teak_min = 12.0 if sage_room else TEAK_MIN_HUE
    teal = len(teal_pts) / max(n, 1); cand = {}; src = 'plaster walls / ceilings'
    if len(neut) < 40:
        neut, _ = hit_mask(sc, cam, dg, lambda ob, m: not _emissive(m)); src = 'all non-emissive pixels (little plaster in view)'
    try:
        bpy.ops.render.render(); rr = bpy.data.images['Render Result']
        for wb in WB_LADDER:
            vs.white_balance_temperature = wb; pth = os.path.join(tmp, f'_probe_{int(wb)}.png'); rr.save_render(filepath=pth, scene=sc)
            rb, luma = _rb_at(pth, neut)
            if rb is None: rb, luma = _neutral_rb(pth)
            cand[wb] = dict(rb=round(rb, 1), luma=round(luma, 1), teal_hue=_hue_at(pth, teal_pts) if teal > 0.01 else None,
                            teak_hue=_hue_at(pth, teak_pts) if len(teak_pts) >= 12 else None,
                            emerald_hue=_hue_at(pth, emer_pts) if len(emer_pts) >= 12 else None,
                            sage_hue=_hue_at(pth, sage_pts) if len(sage_pts) >= 12 else None)
    finally:
        r.resolution_x, r.resolution_y, c.samples, vs.white_balance_temperature, vs.exposure = keep
    def teal_ok(wb):
        d = cand[wb]
        return ((d['teal_hue'] is None or TEAL_HUE[0] <= d['teal_hue'] <= TEAL_HUE[1]) and
                (d['sage_hue'] is None or SAGE_HUE[0] <= d['sage_hue'] <= SAGE_HUE[1]) and
                (d['teak_hue'] is None or d['teak_hue'] >= teak_min) and
                (d['emerald_hue'] is None or EMERALD_HUE[0] <= d['emerald_hue'] <= EMERALD_HUE[1]))
    dimev = lambda lu: 0.5 if lu < DIM_LUMA - 25 else 0.25 if lu < DIM_LUMA else 0.0
    warm = [wb for wb in WB_LADDER if cand[wb]['rb'] >= WARM_RB]
    if warm:
        first = warm[0]
        ok = [wb for wb in WB_LADDER if wb >= first and teal_ok(wb)]
        wb = ok[0] if ok else first
        rule = 'lowest warm step' + ('' if wb == first else ' (stepped up for hero hues: teal / teak / emerald / sage)')
    else:
        # no step keeps the plaster warm (e.g. the family lounge: the teal limewash bounce tints every white): the plaster can't decide,
        # so the hero hues do -> the HIGHEST step at which every hero hue still passes (warmest acceptable), else the top step
        ok = [wb for wb in WB_LADDER if teal_ok(wb)]
        wb = ok[-1] if ok else WB_LADDER[-1]
        rule = 'no step warm (tinted plaster) -> ' + ('highest step with every hero hue in range' if ok else 'top step (no hero-safe step)')
    if wb == 5000.0 and teal > 0.15 and cand[5000.0]['teal_hue'] is not None and not (TEAL_HUE[0] <= cand[5000.0]['teal_hue'] <= TEAL_HUE[1]):
        wb = 3500.0; rule = 'teal > 15 % of frame, 5000 K breaks it -> 3500 K'
    ev = dimev(cand[wb]['luma']) if wb >= 4200.0 else 0.0                      # +EV only for the daylight-side steps
    if sage_room:                    # STYLE 20a7bfd: every sage-kitchen view (main / wet kitchen, pantry) is graded at 3000 K
        wb, ev = 3000.0, 0.0; sh = cand[3000.0]['sage_hue']
        rule = 'sage kitchen fixed 3000 K' + ('' if sh is None else f' (lit sage h{sh}: ' + ('ok' if SAGE_HUE[0] <= sh <= SAGE_HUE[1] else 'OUT of 55-85') + ')')
    return dict(wb=wb, ev=ev, test=rule, neutral_source=src, neutral_px=len(neut), teal_fraction=round(teal, 3),
                candidates={str(int(k)): v for k, v in cand.items()})


def watchlist(build_log):
    """materials whose colour the integration changed (global retunes), with their target albedo"""
    W = {'v8_diningwall peacock-teal limewash': 'hue 165-185',
         'v8_skirting teak': '#7a4f2c (dining skirting)', 'v8_diningwall old teak': '#7a4e30 (pilaster plinth / mandir)'}   # tone-step check (21:04)
    try: G = json.load(open(build_log)).get('global', {})
    except Exception: return W
    if G.get('door_teak_retune', {}).get('after'): W['Door teak'] = G['door_teak_retune'].get('target')
    fr = G.get('finish_family_retune', {})
    for k in ('teak', 'brass'):
        for d in fr.get(k, []):
            if 'walnut' not in d['material'].lower(): W[d['material']] = d['after']     # walnut reverted (deliberate walnut, orchestrator)
    return W


def sample_materials(sc, cam, dg, path, W, nx=96, ny=60):
    """material under each pixel of a coarse grid (ray cast from the camera) -> median rendered sRGB of the pixels showing a watched material"""
    from PIL import Image
    im = Image.open(path).convert('RGB'); w, h = im.size; px = im.load()
    frame = cam.data.view_frame(scene=sc); mw = cam.matrix_world; o = mw.translation
    tr, br, bl, tl = [mw @ v for v in frame]
    hits = {}
    for j in range(ny):
        for i in range(nx):
            u = (i + 0.5) / nx; v = (j + 0.5) / ny
            p = tl + (tr - tl) * u + (bl - tl) * v
            ok, loc, nrm, fi, ob, _ = sc.ray_cast(dg, o, (p - o).normalized())
            if not ok or ob is None or ob.type != 'MESH' or not ob.material_slots: continue
            ev_ = ob.evaluated_get(dg).data                       # ray_cast face index refers to the EVALUATED mesh (modifiers)
            mi = ev_.polygons[fi].material_index if fi < len(ev_.polygons) else 0
            m = ob.material_slots[min(mi, len(ob.material_slots) - 1)].material
            if m is None: continue
            if m.name not in W:
                if is_teal(m.name): W[m.name] = 'hue 165-185'
                elif 'brass' in m.name.lower() and not _emissive(m): W[m.name] = BRASS_LIT       # coordinator 21:41: every brass in view
                else: continue
            hits.setdefault(m.name, []).append(px[min(w - 1, int(u * w)), min(h - 1, int(v * h))])
    out = {}
    for n, cols in hits.items():
        if len(cols) < 3: continue
        lum = sorted(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2] for c in cols); cut = lum[len(lum) // 2]
        lit = [c for c in cols if 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2] >= cut] or cols      # lit half (coordinator: sample lit areas)
        med = [sorted(c[k] for c in lit)[len(lit) // 2] for k in range(3)]
        import colorsys
        hue = round(colorsys.rgb_to_hsv(*(v / 255 for v in med))[0] * 360, 1)
        out[n] = dict(target_albedo=W[n], sampled_render='#%02x%02x%02x' % tuple(med), hue_deg=hue, pixels=len(cols))
        if is_teal(n): out[n]['teal_hue_ok'] = TEAL_HUE[0] <= hue <= TEAL_HUE[1]
        if W[n] == BRASS_LIT:                    # lit antique brass must sit between #a88a55 and #c2a46e (per channel, +-6)
            lo_, hi_ = (0xa8, 0x8a, 0x55), (0xc2, 0xa4, 0x6e)
            out[n]['brass_ok'] = all(lo_[k] - 6 <= med[k] <= hi_[k] + 6 for k in range(3))
            if not out[n]['brass_ok']: out[n]['brass_flag'] = 'copper / red' if med[0] - med[1] > 40 else 'dark bronze' if sum(med) < 3 * 0x80 else 'off-range'
    return out


def main():
    a = args(); bpy.ops.wm.open_mainfile(filepath=os.path.expanduser(a.blend))
    sc = bpy.context.scene; R = rooms()
    if a.list: print('\n'.join(f'{n}: {r}' for n, r in R)); return
    want = [s.strip() for s in a.rooms.split(',') if s.strip()]
    IDX = {n: k for k, (n, _) in enumerate(R, 1)}          # stable file numbers from the FULL room list (partial runs keep names)
    if want: R = [x for x in R if x[0] in want]
    os.makedirs(a.out, exist_ok=True)
    rx, ry = (int(v) for v in a.res.split('x'))
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = a.spp; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.03
    c.use_denoising = True
    # tour-pano light paths (scene/pano.py): 8 / 4 diffuse / 3 glossy / 6 transmission, indirect clamp 4; scene synced ONCE for all cameras
    c.max_bounces = 8; c.diffuse_bounces = 4; c.glossy_bounces = 3; c.transmission_bounces = 6; c.sample_clamp_indirect = 4.0
    sc.render.use_persistent_data = True
    try: c.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    if a.threads: sc.render.threads_mode = 'FIXED'; sc.render.threads = a.threads
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = rx, ry, 100
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
    sc.view_settings.use_white_balance = True
    cd = bpy.data.cameras.new('integration cam'); cam = bpy.data.objects.new('integration cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    cd.sensor_width = 36; cd.clip_start = 0.05; cd.shift_y = -0.08; ev0 = sc.view_settings.exposure
    dg = bpy.context.evaluated_depsgraph_get()
    W = watchlist(os.path.expanduser(a.build_log))
    try: DOOR_LOG = json.load(open(os.path.expanduser(a.build_log)))['global'].get('door_leaf_heights', {})
    except Exception: DOOR_LOG = {}
    vp = os.path.join(a.out, 'views.json'); meta = json.load(open(vp)) if os.path.exists(vp) else {}
    FIXED = {}
    for v in a.view:                                     # fixed cameras (e.g. the dining Option-B wall), graded / sampled like the rooms
        nm, room, x, y, z, yaw_d, lens = v.split(','); rr = dict(rooms()).get(room)
        if rr is None: sys.exit(f'--view: unknown room {room}')
        FIXED[nm] = (room, rr, Vector((float(x), float(y), float(z))), math.radians(float(yaw_d)), float(lens))
    if FIXED: R = [(nm, f[1]) for nm, f in FIXED.items()]
    for i_, (name, r) in enumerate(R, 1):
        i = IDX.get(name, i_)
        area = (r[2] - r[0]) * (r[3] - r[1]); cd.lens = 16 if min(r[2] - r[0], r[3] - r[1]) < 2.6 else 18 if area < 14 else 20
        if name in FIXED: _, r, p, yaw, cd.lens = FIXED[name]
        else: p, yaw = pick_camera(name, r, dg, cd.lens)
        cam.location = p; cam.rotation_euler = Euler((math.pi / 2, 0, yaw - math.pi / 2))
        bpy.context.view_layer.update()        # matrix_world must follow BEFORE the probe ray-casts (else they use the previous camera)
        if not a.probe_only and os.path.exists(os.path.join(a.out, '%02d_%s.jpg' % (i, name.lower().replace(' & ', '_').replace(' / ', '_').replace("'", '').replace(' ', '_')))) and not a.force:
            print(f'[render] {name}: exists, skipped', flush=True); continue
        if a.grade == 'auto': g = probe_wb4(sc, tempfile.gettempdir(), room=FIXED[name][0] if name in FIXED else name, cam=cam, dg=dg)
        elif a.grade == 'ladder3': g = probe_wb3(sc, tempfile.gettempdir(), room=name, cam=cam, dg=dg)
        elif a.grade == 'neutral': g = probe_wb2(sc, tempfile.gettempdir(), room=name, cam=cam, dg=dg)
        elif a.grade == 'energy': g = probe_wb(sc, tempfile.gettempdir(), room=name)
        else: g = dict(wb=float(a.grade), ev=0.0)
        sc.view_settings.white_balance_temperature = g['wb']; sc.view_settings.exposure = ev0 + g['ev']
        if a.probe_only:
            meta['probe_%02d_%s' % (i, name)] = dict(room=name, rect=[round(v, 3) for v in r[:4]], cam=[round(v, 3) for v in p], wb=g['wb'],
                                                    exposure_ev=round(sc.view_settings.exposure, 2), grade=g, probe_only=True)
            json.dump(meta, open(os.path.join(a.out, 'views.json'), 'w'), indent=1); print(f"[probe] {name}: {g['wb']:.0f} K {g['ev']:+.2f} EV ({g['test']})", flush=True)
            continue
        fn = ('view_%s.jpg' % name) if name in FIXED else '%02d_%s.jpg' % (i, name.lower().replace(' & ', '_').replace(' / ', '_').replace("'", '').replace(' ', '_'))
        sc.render.filepath = os.path.join(a.out, fn); t = time.time()
        if os.path.exists(sc.render.filepath) and not a.force: print(f'[render] {fn} exists, skipped', flush=True); continue
        bpy.ops.render.render(write_still=True)
        meta[fn] = dict(room=name, rect=[round(v, 3) for v in r[:4]], cam=[round(v, 3) for v in p], yaw_deg=round(math.degrees(yaw), 1), lens=cd.lens, wb=sc.view_settings.white_balance_temperature,
                        exposure_ev=round(sc.view_settings.exposure, 2), grade=g,
                        spp=a.spp, seconds=round(time.time() - t, 1))
        try: meta[fn]['samples'] = sample_materials(sc, cam, dg, sc.render.filepath, W)
        except Exception as e: meta[fn]['samples_error'] = repr(e)
        print(f'[render] {fn} {meta[fn]}', flush=True)
        meta['_door_leaves'] = DOOR_LOG          # leaves stretched to their 2.40 lining heads (integrate.py door_leaf_heights)
        json.dump(meta, open(os.path.join(a.out, 'views.json'), 'w'), indent=1)
        rows = [(m, d['target_albedo'], d['sampled_render'] + (' FLAG ' + d['brass_flag'] if d.get('brass_flag') else '') + ((' teal ' + ('ok' if d['teal_hue_ok'] else 'OUT')) if 'teal_hue_ok' in d else ''), d.get('hue_deg', ''), f, '%d K %+.2f EV (%s)' % (v['wb'], v.get('grade', {}).get('ev', 0), v.get('grade', {}).get('test', '')), d['pixels']) for f, v in sorted(meta.items()) if not f.startswith('_') for m, d in v.get('samples', {}).items()]
        with open(os.path.join(a.out, 'SAMPLES.md'), 'w') as fh:
            fh.write('# Integration colour changes: target albedo -> sampled render (median sRGB of the pixels showing that material, 3500 K grade)\n\n'
                     'Sampled = median of the LIT half of the pixels showing that material (ray-cast grid). Teal limewash must sit at hue 165-185.\n\n| material | target | sampled render | hue | view | camera WB (rule) | pixels |\n|---|---|---|---|---|---|---|\n')
            for r_ in rows: fh.write('| %s | %s | %s | %s | %s | %s | %d |\n' % r_)


if __name__ == '__main__':
    main()
