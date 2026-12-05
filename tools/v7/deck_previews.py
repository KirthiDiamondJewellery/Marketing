"""render deck preview stills: python3 v7/deck_previews.py <blend> <outdir> [spp=64] [res=1280x800] [names...]

House grade = STYLE.md RENDER GRADE on apartment-13c (5db0a49 + ee9ea2a): lamps 2700 K blackbody, true albedos; camera white balance PER VIEW
from the ladder 3000 / 3250 / 3500 / 3800 / 4200 / 5000 K: the lowest step where lit plaster stays warm (median R-B >= +4), lit teak is not
below h14, and teal limewash / emerald in frame stays on hue (h148-185).  Picked from 320 x 200 probes; WB + R-B + hues per view -> grade.json.
Dusk = blue hour: the lighting sky at 5 %, no sun, +1.3 EV, and the world's 'deck dusk' switch (v7_deck.river_world) turns the
camera-ray sky into a deep blue-hour gradient with a warm horizon, dims the river panorama and adds the village lights.
"""
import bpy, sys, os, math
from mathutils import Vector
blend, outdir = sys.argv[1], sys.argv[2]
spp = int(sys.argv[3]) if len(sys.argv) > 3 else 64
rx, ry = (int(v) for v in (sys.argv[4] if len(sys.argv) > 4 else '1280x800').split('x'))
only = sys.argv[5:]
VIEWS = {   # name: (eye, target, lens[, shift_y])  - eye 1.45-1.6 m, 24-28 mm, level-ish
    'deck_bar_hero': ((4.55, -5.92, 1.50), (6.00, -1.87, 0.89), 26),          # the whole L, all stools + feet, foot rail, floor, slat head / soffit; clear foreground
    'deck_bar_hero_dusk': ((4.55, -5.92, 1.50), (6.00, -1.87, 0.95), 26),     # a little more sky / river bend top right
    'deck_bar': ((4.85, -3.80, 1.50), (5.00, -1.00, 1.58), 28),                # tilted up: no stool pad at the bottom edge
    'deck_bar_dusk': ((4.60, -3.90, 1.50), (6.30, -1.05, 1.62), 24),          # the lit backbar + return, the dusk sky over the east parapet
    'deck_bar_seat': ((5.40, -2.60, 1.45), (12.0, -3.0, 1.50), 24),          # counter <= ~10 % of the frame
    'deck_from_living': ((3.45, 2.05, 1.50), (3.45, -4.5, 1.10), 24),
    'deck_outward': ((6.15, -4.65, 1.55), (1.70, -4.10, 0.70), 24),           # from the column side: the whole group (jhoola, both chairs, table) with the planter + river on the left
    'deck_column': ((4.05, -2.05, 1.50), (5.95, -5.60, 1.50), 28),            # the WD-04 column as a feature: lime render, brass cable trellis, jasmine, planter, river
    'river_from_railing': ((4.4, -5.35, 1.60), (6.0, -12.0, 1.05), 24),          # west of the WD-04 terrace column
    'master_window': ((-2.2, -6.0, 1.50), (2.6, -12.5, 1.10), 24),
    'bed1_window': ((-4.4, 1.56, 1.50), (-12.0, 1.4, 1.30), 24),
}
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene; c = sc.cycles
c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.03; c.use_denoising = True
try: c.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = rx, ry, 100
sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('THREADS', '4'))
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
vs = sc.view_settings
cd = bpy.data.cameras.new('deck_prev'); cam = bpy.data.objects.new('deck_prev', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.clip_start = 0.05; cd.clip_end = 500
os.makedirs(outdir, exist_ok=True)
nt = sc.world.node_tree; DUSK = nt.nodes.get('deck dusk')
SCONCE = [(o, o.data.energy) for o in bpy.data.objects if o.type == 'LIGHT' and 'Bar sconce' in o.name]
OPAL = bpy.data.materials.get('V7 deck opal globe')
def sconces(level):
    """daylight: the bar sconces at 10 % (a staged look otherwise); dusk: full"""
    for o, e in SCONCE: o.data.energy = e * level
    if OPAL and OPAL.node_tree.nodes.get('sconce level'): OPAL.node_tree.nodes['sconce level'].outputs[0].default_value = level

def dusk(on, _keep={}):
    sun = bpy.data.objects.get('Sun golden')
    if on and not _keep:
        _keep['bg'] = [(n, n.inputs['Strength'].default_value) for n in nt.nodes if n.type == 'BACKGROUND']
        for n, v in _keep['bg']: n.inputs['Strength'].default_value = v * 0.05
        if sun: _keep['sun'] = sun.data.energy; sun.data.energy = 0.0
        _keep['ev'] = vs.exposure; vs.exposure += 1.3
        if DUSK: DUSK.outputs[0].default_value = 1.0
    elif not on and _keep:
        for n, v in _keep['bg']: n.inputs['Strength'].default_value = v
        if sun and 'sun' in _keep: sun.data.energy = _keep['sun']
        vs.exposure = _keep['ev']; _keep.clear()
        if DUSK: DUSK.outputs[0].default_value = 0.0

import json
import numpy as np
def teak_hue(path):
    """median hue (deg) of the mid-tone, saturated warm-brown pixels (the teak proxy: hue 0-45, sat 0.35-0.9, 20th-80th luminance)"""
    im = bpy.data.images.load(path); im.colorspace_settings.name = 'Non-Color'
    a = np.array(im.pixels[:], dtype=np.float32).reshape(-1, 4)[:, :3]; bpy.data.images.remove(im)
    mx, mn = a.max(1), a.min(1); d = np.maximum(mx - mn, 1e-6); sat = d / np.maximum(mx, 1e-6)
    h = np.where(mx == a[:, 0], ((a[:, 1] - a[:, 2]) / d) % 6, np.where(mx == a[:, 1], (a[:, 2] - a[:, 0]) / d + 2, (a[:, 0] - a[:, 1]) / d + 4)) * 60
    lum = a @ np.array([0.2126, 0.7152, 0.0722]); sel = (h < 45) & (sat > 0.35) & (sat < 0.9) & (lum > 0.08) & (lum < 0.7)
    return float(np.median(h[sel])) if sel.sum() > 200 else float('nan')
def neutral_rb(path):
    """median R-B (8-bit) of the bright, low-saturation pixels of a rendered JPEG (STYLE.md 6b23080 neutral test)"""
    im = bpy.data.images.load(path); im.colorspace_settings.name = 'Non-Color'
    a = np.array(im.pixels[:], dtype=np.float32).reshape(-1, 4)[:, :3] * 255; bpy.data.images.remove(im)
    mx, mn = a.max(1), a.min(1); sat = (mx - mn) / np.maximum(mx, 1); lum = a @ np.array([0.2126, 0.7152, 0.0722])
    sel = (lum >= np.percentile(lum, 70)) & (sat < 0.25)
    return float(np.median(a[sel, 0] - a[sel, 2])) if sel.sum() > 50 else float('nan')
GRADE = {}
LADDER = (3000.0, 3250.0, 3500.0, 3800.0, 4200.0, 5000.0)
def hero_hue(path):
    """teal-limewash / emerald family: median hue of saturated blue-green pixels (hue 140-200) and their share of the frame"""
    im = bpy.data.images.load(path); im.colorspace_settings.name = 'Non-Color'
    a = np.array(im.pixels[:], dtype=np.float32).reshape(-1, 4)[:, :3]; bpy.data.images.remove(im)
    mx, mn = a.max(1), a.min(1); d = np.maximum(mx - mn, 1e-6); sat = d / np.maximum(mx, 1e-6)
    h = np.where(mx == a[:, 0], ((a[:, 1] - a[:, 2]) / d) % 6, np.where(mx == a[:, 1], (a[:, 2] - a[:, 0]) / d + 2, (a[:, 0] - a[:, 1]) / d + 4)) * 60
    sel = (h > 140) & (h < 200) & (sat > 0.25) & (mx > 0.08)
    return (float(np.median(h[sel])) if sel.sum() > 200 else float('nan')), float(sel.mean())
def pick_wb(name):
    """STYLE RENDER GRADE (apartment-13c 5db0a49 + ee9ea2a): the LOWEST ladder step at which lit plaster stays warm (median R-B >= +4 over bright,
    low-saturation pixels), lit teak is not below h14, and a teal / emerald hero colour in frame (> 2 % of it) samples h148-185;
    320 x 200 probes at 12 spp"""
    rx0, ry0, sp0 = sc.render.resolution_x, sc.render.resolution_y, c.samples
    sc.render.resolution_x, sc.render.resolution_y, c.samples = 320, 200, 12; pick = None; fp = os.path.join(outdir, '_probe.jpg')
    for wb in LADDER:
        vs.white_balance_temperature = wb; sc.render.filepath = fp; bpy.ops.render.render(write_still=True)
        rb = neutral_rb(fp); th = teak_hue(fp); hh, hf = hero_hue(fp)
        dusk_v = name.endswith('_dusk')
        ok = (rb == rb and rb >= 4.0) and (th != th or th >= (20.0 if dusk_v else 14.0)) and (hf < 0.02 or hh != hh or 148.0 <= hh <= 185.0)
        print('probe', name, wb, 'R-B', rb, 'teak h', th, 'teal/emerald h', hh, 'share', round(hf, 3), 'OK' if ok else '', flush=True)
        if ok:
            pick = wb
            if not dusk_v: break          # daylight: the LOWEST passing step; dusk: the HIGHEST step with teak h >= 20 + hero hues (coordinator r6 / W wbplan)
    os.remove(fp); sc.render.resolution_x, sc.render.resolution_y, c.samples = rx0, ry0, sp0
    return pick or 5000.0
for name, v in VIEWS.items():
    if only and name not in only: continue
    eye, tgt, lens = v[:3]
    is_dusk = name.endswith('_dusk')
    dusk(is_dusk); sconces(1.0 if is_dusk else 0.0)           # day: sconces off
    cd.lens = lens; cd.shift_y = v[3] if len(v) > 3 else 0.0
    cam.location = eye; cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    vs.use_white_balance = True
    vs.white_balance_temperature = pick_wb(name)
    sc.render.filepath = os.path.join(outdir, name + '.jpg'); bpy.ops.render.render(write_still=True); print('wrote', sc.render.filepath, flush=True)
    hh, hf = hero_hue(sc.render.filepath)
    GRADE[name] = {'wb': vs.white_balance_temperature, 'neutral_RB': neutral_rb(sc.render.filepath), 'teak_hue': teak_hue(sc.render.filepath), 'teal_emerald_hue': hh, 'teal_emerald_share': hf}
    json.dump(GRADE, open(os.path.join(outdir, 'grade.json'), 'w'), indent=1)
