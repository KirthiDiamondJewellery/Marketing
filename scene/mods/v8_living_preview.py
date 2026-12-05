"""Preview stills for v8_living:  python3 v8_living_preview.py in.blend outdir [spp] [view ...]
Cycles CPU, 1280x800, OIDN denoise. Writes scene-linear EXRs; v8_living_grade.py then picks each view's WB from the STYLE ladder and writes the JPEGs. Views are defined below (camera at eye height unless noted)."""
import bpy, sys, os, math
from mathutils import Vector
a = sys.argv[1:]; blend, out = a[0], a[1]; spp = int(a[2]) if len(a) > 2 else 64; want = a[3:]
os.makedirs(out, exist_ok=True); bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend)); sc = bpy.context.scene
V = {   # name: (camera xy, look-at xy, lens mm, shift_y). Eye height 1.5 m, level camera (straight verticals), framing by lens shift.
    'top':          ((2.76, 1.76), (2.76, 1.7601), 'ORTHO', 0.0),
    'from_foyer':   ((2.314, 5.167), (3.25, 1.20), 24, -0.12),   # r8: 0.28 m forward past the jamb
    'from_dining':  ((-1.00, 3.35), (3.84, 1.27), 24, -0.14, 1.55),
    'sofa':         ((1.45, 1.55), (4.30, 1.85), 26, -0.10),
    'antique_chest':((1.55, 3.80), (3.00, 1.70), 28, -0.30),
    'lounge_chair': ((3.85, 3.85), (1.33, 1.55), 26, -0.19),   # r8: frame raised ~3 deg (shift), pan 3.5 deg right (stepping back puts the camera in the passage wall)
    'slider_plant': ((2.15, 3.75), (3.50, -0.50), 24, -0.18),   # r9: tilted further (shift -0.18) so the brass dome over the sandook is wholly out of frame; r8: frame lowered (shift) + pan right ~4 deg so the moved dome is out of frame
    'door_lamp':    ((1.20, 1.18), (4.45, 3.45), 24, -0.24),
}
EYE = 1.5
# camera white balance per view: 5000 K daylight views; lamp-lit views use the lowest of 3000/3250/3500 K whose neutral R-B >= +4 (3000 K for both)
WB = {'top': 5000, 'from_foyer': 5000, 'from_dining': 5000, 'antique_chest': 5000, 'lounge_chair': 5000, 'slider_plant': 5000, 'sofa': 3000, 'door_lamp': 3000}
c = sc.cycles; sc.render.engine = 'CYCLES'; c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.02
c.use_denoising = True
try: c.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
c.max_bounces = 8; c.diffuse_bounces = 4; c.glossy_bounces = 4; c.transparent_max_bounces = 12; c.sample_clamp_indirect = 0; c.sample_clamp_direct = 0
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 800, 100
# global render grade (STYLE.md @0db415c): camera white balance 3500 K, lamps stay 2700 K blackbody
sc.view_settings.use_white_balance = True
sc.view_settings.white_balance_temperature = 3500
sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '16'; sc.render.use_persistent_data = True
ceil = bpy.data.objects.get('Ceilings')
if ceil: ceil.hide_render = False
cam = bpy.data.objects.new('v8_preview_cam', bpy.data.cameras.new('v8_preview_cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_width = 36; cam.data.clip_start = 0.05
hide_top = [o for o in bpy.data.objects if o.name.startswith(('Living – Ceiling pendant', 'Living – track', 'Ceilings', 'v8_living Brass dome'))]
for name, spec in V.items():
    xy, txy, lens, shift = spec[:4]; eye = spec[4] if len(spec) > 4 else EYE
    if name == 'top': loc, tgt = (xy[0], xy[1], 2.62), (txy[0], txy[1], 0.0)
    else: loc, tgt = (xy[0], xy[1], eye), (txy[0], txy[1], eye)
    if want and name not in want: continue
    sc.view_settings.white_balance_temperature = WB.get(name, 3500)
    for o in hide_top:
        for ch in [o] + list(o.children_recursive): ch.hide_render = (name == 'top') or (ch.name == 'Ceilings' and False)
    if name == 'top':
        cam.data.type = 'ORTHO'; cam.data.ortho_scale = 5.0; cam.data.clip_start = 0.05
    else:
        cam.data.type = 'PERSP'; cam.data.lens = lens; cam.data.sensor_fit = 'HORIZONTAL'
    cam.data.shift_y = shift
    cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(out, f'{name}.exr'); bpy.ops.render.render(write_still=True); print('wrote', sc.render.filepath, flush=True)
