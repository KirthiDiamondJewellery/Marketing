"""Preview stills for v8_feature_light:  python3 v8_feature_light_preview.py in.blend outdir [spp] [scale%] [view ...]
Cycles CPU, 1280x800, OIDN denoise, the blend's view transform (Filmic) with the global grade: camera WB 3500 K (evening, lamp-lit) / 5000 K (day).
Preview-only light setup (not saved anywhere): every interior light is set to 2700 K blackbody and every plain emissive material
to a ~2700 K colour, as v8_lighting does flat-wide.
  evening: dusk (sun off, sky x0.04), interior lamps on, exposure +0.45
  day:     daylight exactly as in the blend; the lantern and the other lamps are on."""
import bpy, sys, os, math
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
blend, out = a[0], a[1]; spp = int(a[2]) if len(a) > 2 else 96; pct = int(a[3]) if len(a) > 3 else 100; want = a[4:]
os.makedirs(out, exist_ok=True); bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend)); sc = bpy.context.scene
EYE = 1.5
EV_EXP = 0.45
V = {   # name: (camera xyz, look-at xy, lens mm, shift_y, mood). Level cameras (straight verticals), framing by lens shift.
    '01_hero':    ((0.90, 0.75, 1.60), (5.89, 1.10), 28, 0.03, 'evening'),   # frontal from the dining edge: shade on plain brick, >=25 px under the wall plate
    '02_day':     ((0.90, 0.75, 1.60), (5.89, 1.10), 28, 0.03, 'day'),
    '03_detail':  ((1.40, 0.30, 1.62), (6.35, 1.00), 40, 0.20, 'evening'),   # along the hero sightline; checked clear of every gallery piece
    '04_context': ((2.30, 4.85, EYE), (3.70, 1.00), 24, 0.04, 'evening'),   # foyer route (walkthrough)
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
# PREVIEW-ONLY (coordinator r3): the living dome slid 0.8 m further from the lantern along its beam until the living package moves it;
# the dome's light goes with it (the opal diffuser is parented to the dome). Nothing is saved.
_dome = bpy.data.objects.get('Living – Ceiling pendant'); _dl = bpy.data.objects.get('Living – Light')
if _dome is not None and _dome.matrix_world.translation.y < 2.4:
    _dome.location.y += 0.8
    if _dl is not None and _dl.parent is None: _dl.location.y += 0.8
lantern_glow = bpy.data.objects.get('v8_feature_light glow'); glow_e = lantern_glow.data.energy if lantern_glow else None
exp0 = sc.view_settings.exposure
cam = bpy.data.objects.new('v8fl_preview_cam', bpy.data.cameras.new('v8fl_preview_cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_width = 36; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.05
for name, (loc, txy, lens, shift, mood) in V.items():
    if want and name not in want: continue
    ev = mood == 'evening'
    for o in sun: o.data.energy = sun_e[o.name] * (0.0 if ev else 1.0)          # dusk: sun below the horizon
    if bg: bg.inputs['Strength'].default_value = bg_s * (0.04 if ev else 1.0)
    sc.view_settings.exposure = exp0 + (EV_EXP if ev else 0.0)
    sc.view_settings.white_balance_temperature = 3500 if ev else 5000   # STYLE.md @380a094: lamp-lit views 3500 K, daylight views 5000 K
    if lantern_glow is not None: lantern_glow.data.energy = glow_e * (1.0 if ev else 0.4)   # review r3: lantern at 40 % by day
    cam.data.lens = lens; cam.data.shift_y = shift
    cam.location = loc; tgt = Vector((txy[0], txy[1], loc[2]))
    cam.rotation_euler = (tgt - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(out, f'{name}.jpg'); bpy.ops.render.render(write_still=True); print('wrote', sc.render.filepath, flush=True)
