"""Preview stills for v8_feature_light:  python3 v8_feature_light_preview.py in.blend outdir [spp] [scale%] [view ...]
Cycles CPU, 1280x800, OIDN denoise, the blend's view transform (Filmic). Grade per STYLE 5db0a49 + ee9ea2a: per-view WB = lowest ladder step
(3000/3250/3500/3800/4200/5000 K) with lit plaster R-B >= +4, lit teak hue >= 14, teal limewash h165-185; daylight 5000 K.
Preview-only light setup (not saved anywhere): every interior light is set to 2700 K blackbody and every plain emissive material
to a ~2700 K colour, as v8_lighting does flat-wide.
  evening: dusk (sun off, sky x0.04), interior lamps on; exposure only per the STYLE EV rule
  day:     daylight exactly as in the blend; the lantern and the other lamps are on."""
import bpy, sys, os, math
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
blend, out = a[0], a[1]; spp = int(a[2]) if len(a) > 2 else 96; pct = int(a[3]) if len(a) > 3 else 100; want = a[4:]
os.makedirs(out, exist_ok=True); bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend)); sc = bpy.context.scene
EYE = 1.5
EV_STEP = {4200: 0.25, 5000: 0.5}   # STYLE: +EV only on the 4200/5000 steps, only when the view is dim
V = {   # name: (camera xyz, look-at xy, lens mm, shift_y, mood). Level cameras (straight verticals), framing by lens shift.
    '01_hero':    ((0.90, 0.75, 1.60), (5.89, 1.10), 28, 0.03, 'evening'),   # frontal from the dining edge: shade on plain brick, >=25 px under the wall plate
    '02_day':     ((0.90, 0.75, 1.60), (5.89, 1.10), 28, 0.03, 'day'),
    '03_detail':  ((0.60, 0.75, 1.62), (5.60, 0.75), 45, 0.15, 'evening'),   # frontal: plain brick behind, >=25 px under the wall plate, no art overlap
    '04_context': ((2.60, 4.85, EYE), (3.12, -0.12), 24, 0.05, 'evening'),   # foyer route; lantern on the left thirds line; dome whole, dimmed (15 W, dense diffuser)
}
c = sc.cycles; sc.render.engine = 'CYCLES'; c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.015
c.use_denoising = True
try: c.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
c.max_bounces = 10; c.diffuse_bounces = 5; c.glossy_bounces = 4; c.transmission_bounces = 8; c.transparent_max_bounces = 12
c.sample_clamp_indirect = 10
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 800, pct
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92; sc.render.use_persistent_data = True
ceil = bpy.data.objects.get('Ceilings')
if ceil: ceil.hide_render = False
# 2700 K everywhere (preview stand-in for v8_lighting), remember daylight
sun = [o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'SUN']
for o in bpy.data.objects:
    if o.type == 'LIGHT' and o.data.type != 'SUN':
        flame = any(k in o.name.lower() for k in ('candle', 'diya', 'flame', 'urli'))
        o.data.use_temperature = True; o.data.temperature = 2000.0 if flame else 2700.0; o.data.color = (1, 1, 1)
sun_e = {o.name: o.data.energy for o in sun}
# preview stand-in for v8_lighting step 2: emissive bulbs / lenses / LED materials with a plain (unlinked) colour -> ~2700 K
WARM = (1.0, 0.56, 0.24, 1.0)
for m in bpy.data.materials:
    if not m.node_tree or any(k in m.name.lower() for k in ('flame', 'candle', 'diya', 'screen', 'display', 'clock')): continue
    for n in m.node_tree.nodes:
        if n.type == 'EMISSION' and not n.inputs['Color'].is_linked and n.inputs['Strength'].default_value > 0:
            n.inputs['Color'].default_value = WARM
        elif n.type == 'BSDF_PRINCIPLED' and not n.inputs['Emission Color'].is_linked and n.inputs['Emission Strength'].default_value > 0:
            n.inputs['Emission Color'].default_value = WARM
bg = next((n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'), None); bg_s = bg.inputs['Strength'].default_value if bg else 1.0
# global render grade (STYLE.md @380a094): camera WB 3500 K for lamp-lit (evening) views, 5000 K for daylight views; lamps 2700 K, albedos true
sc.view_settings.use_white_balance = True
sc.view_settings.white_balance_temperature = 3500
# The living dome sits where v8_living r7+ (helper-o 0841cb1) moved it, 0.8 m from the lantern: no preview-only slide any more.
lantern_glow = bpy.data.objects.get('v8_feature_light glow'); glow_e = lantern_glow.data.energy if lantern_glow else None
exp0 = sc.view_settings.exposure
GRADE = {}
LADDER = (3000, 3250, 3500, 3800, 4200, 5000)
def _classify_grid(nx=96, ny=60):
    """ray-cast a pixel grid through the camera: (u, v, class) for lit plaster / teak / teal-limewash hits"""
    dg = bpy.context.evaluated_depsgraph_get(); fr = cam.data.view_frame(scene=sc); mw = cam.matrix_world
    tr_ = mw @ fr[0]; br = mw @ fr[1]; bl = mw @ fr[2]; tl = mw @ fr[3]; o = mw.translation; out = []
    for iy in range(ny):
        for ix in range(nx):
            u = (ix + 0.5) / nx; v = (iy + 0.5) / ny
            top = tl.lerp(tr_, u); bot = bl.lerp(br, u); pt = top.lerp(bot, v); d = (pt - o).normalized()
            h, loc, n, idx, ob, m = sc.ray_cast(dg, o, d, distance=60.0)
            if not h or ob.type != 'MESH': continue
            try: mat = ob.material_slots[ob.data.polygons[idx].material_index].material
            except Exception: mat = None
            mn = (mat.name if mat else '').lower()
            if 'teak' in mn and 'ebonis' not in mn: cls = 'teak'
            elif 'limewash' in mn and ('teal' in mn or 'peacock' in mn): cls = 'teal'
            elif 'plaster' in mn or 'ceiling flat' in mn: cls = 'plaster'
            else: continue
            out.append((u, v, cls))
    return out
def _hue(r, g, b):
    import colorsys
    h, l, s_ = colorsys.rgb_to_hls(r / 255, g / 255, b / 255); return h * 360.0, l, s_
def _grade_stats(path, grid):
    from PIL import Image
    im = Image.open(path).convert('RGB'); W, H = im.size; P = {'plaster': [], 'teak': [], 'teal': []}
    gl = sorted(0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b in im.getdata()); frame_luma = gl[len(gl) // 2]
    for u, v, cls in grid:
        r, g, b = im.getpixel((min(int(u * W), W - 1), min(int(v * H), H - 1)))
        luma = 0.2126 * r + 0.7152 * g + 0.0722 * b; mx = max(r, g, b)
        if luma > 240 or mx >= 254: continue                         # emitters / lamp glow (clipped) excluded
        if luma < (60 if cls == 'plaster' else 18): continue          # unlit excluded
        P[cls].append((r, g, b))
    med = lambda a: sorted(a)[len(a) // 2] if a else None
    rb = med([r - b for r, g, b in P['plaster']])
    teak_h = med([_hue(*c)[0] for c in P['teak']])
    teal_h = med([_hue(*c)[0] for c in P['teal']]); pl_h = med([_hue(*c)[0] for c in P['plaster']])
    return dict(frame_luma=round(frame_luma, 1), plaster_rb=rb, plaster_hue=None if pl_h is None else round(pl_h, 1), n_plaster=len(P['plaster']), teak_hue=None if teak_h is None else round(teak_h, 1), n_teak=len(P['teak']),
                teal_hue=None if teal_h is None else round(teal_h, 1), n_teal=len(P['teal']))
def choose_wb(daylight=False):
    """STYLE 5db0a49 + ee9ea2a + cea2fe1: every ladder step tested; lowest with lit plaster R-B >= +4, lit teak hue >= 14, teal limewash hue 165-185;
    daylight views start at 5000 K"""
    keep = (sc.render.resolution_percentage, c.samples, sc.render.filepath, sc.render.image_settings.file_format)
    sc.render.resolution_percentage = 25; c.samples = 12; sc.render.image_settings.file_format = 'PNG'
    grid = _classify_grid(); tried = []
    for k in ((5000,) if daylight else LADDER):                     # STYLE cea2fe1: test EVERY step
        sc.view_settings.white_balance_temperature = k
        tmp = os.path.join(out, '_wbtest.png'); sc.render.filepath = tmp; bpy.ops.render.render(write_still=True)
        st = _grade_stats(tmp, grid); st['wb'] = k
        miss = 0.0                                                   # total miss over all checks (0 = passes everything)
        if st['plaster_rb'] is not None: miss += max(0, 4 - st['plaster_rb'])
        if st['teak_hue'] is not None: miss += max(0, 14 - st['teak_hue'])
        if st['teal_hue'] is not None: miss += max(0, 165 - st['teal_hue'], st['teal_hue'] - 185)
        st['miss'] = round(miss, 2); st['pass'] = miss == 0; tried.append(st)
    passing = [t['wb'] for t in tried if t['pass']]
    chosen = min(passing) if passing else min(tried, key=lambda t: (t['miss'], t['wb']))['wb']   # lowest pass, else smallest total miss
    sc.render.resolution_percentage, c.samples, sc.render.filepath, sc.render.image_settings.file_format = keep
    try: os.remove(os.path.join(out, '_wbtest.png'))
    except Exception: pass
    return chosen, dict(chosen=chosen, tried=tried)
cam = bpy.data.objects.new('v8fl_preview_cam', bpy.data.cameras.new('v8fl_preview_cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_width = 36; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.05
for name, (loc, txy, lens, shift, mood) in V.items():
    if want and name not in want: continue
    ev = mood == 'evening'
    for o in sun: o.data.energy = sun_e[o.name] * (0.0 if ev else 1.0)          # dusk: sun below the horizon
    if bg: bg.inputs['Strength'].default_value = bg_s * (0.04 if ev else 1.0)
    sc.view_settings.exposure = exp0
    if lantern_glow is not None: lantern_glow.data.energy = glow_e * (1.0 if ev else 0.4)   # review r3: lantern at 40 % by day
    cam.data.lens = lens; cam.data.shift_y = shift
    cam.location = loc; tgt = Vector((txy[0], txy[1], loc[2]))
    cam.rotation_euler = (tgt - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.view_settings.white_balance_temperature, rb = choose_wb(daylight=not ev)   # STYLE 5db0a49 + ee9ea2a ladder and hue checks
    k = sc.view_settings.white_balance_temperature; ev_add = 0.0
    if k in EV_STEP and rb['tried'][-1]['frame_luma'] < 70: ev_add = EV_STEP[k]           # dim view on the 4200/5000 step
    sc.view_settings.exposure = exp0 + ev_add
    GRADE[name] = dict(wb_k=k, ev=ev_add, ladder_test=rb)
    sc.render.filepath = os.path.join(out, f'{name}.jpg')
    if not os.environ.get('FL_GRADE_ONLY'): bpy.ops.render.render(write_still=True); print('wrote', sc.render.filepath, GRADE[name], flush=True)
    import json as _json; _json.dump(GRADE, open(os.path.join(out, 'grade.json'), 'w'), indent=1)
