"""Preview renders of the nursery: python3 v8_nursery_preview.py in.blend outdir [view ...]"""
import bpy, sys, os, math
from mathutils import Vector
src, out = sys.argv[1], sys.argv[2]; want = sys.argv[3:]
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
bpy.ops.wm.open_mainfile(filepath=src)
try:
    import v6_doors; v6_doors.apply()
except Exception as e: print('v6_doors', e)
sc = bpy.context.scene; c = sc.cycles
ceil = bpy.data.objects.get('Ceilings')
if ceil: ceil.hide_render = False
sc.render.engine = 'CYCLES'; c.device = 'CPU'; c.samples = int(os.environ.get('SPP', 64)); c.use_adaptive_sampling = True
c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
c.max_bounces = 8; c.diffuse_bounces = 4; c.glossy_bounces = 4; c.sample_clamp_indirect = 10
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 800, int(os.environ.get('PCT', 100))
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
sc.render.use_compositing = False
cam = bpy.data.objects.new('v8prev cam', bpy.data.cameras.new('v8prev cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_width = 36; cam.data.clip_start = 0.05
VIEWS = {   # (camera, look-at, lens mm, shift_y): level cameras (straight verticals), 1.45-1.55 m eye height, 24 mm
    'door_view':      ((-4.35, 0.78, 1.50), (-6.2, 3.3), 24, -0.04),
    'crib_wall':      ((-4.85, 2.40, 1.45), (-5.75, 0.0), 24, -0.16),
    'joinery':        ((-7.35, 2.62, 1.50), (-3.8, 2.55), 24, 0.04),
    'glider_corner':  ((-6.97, 2.62, 1.42), (-7.10, 0.20), 24, -0.205),
    'daybed':         ((-4.55, 0.75, 1.45), (-5.90, 2.60), 24, -0.14),
    'from_bath_door': ((-7.35, 2.80, 1.50), (-4.6, 0.6), 24, 0.06),
}
os.makedirs(out, exist_ok=True)
for k, (loc, tgt, lens, sh) in VIEWS.items():
    if want and k not in want: continue
    cam.location = loc; cam.rotation_euler = (math.pi / 2, 0, math.atan2(tgt[1] - loc[1], tgt[0] - loc[0]) - math.pi / 2)
    cam.data.lens = lens; cam.data.shift_y = sh; cam.data.sensor_fit = 'HORIZONTAL'
    sc.render.filepath = os.path.join(out, f'nursery_{k}.jpg'); bpy.ops.render.render(write_still=True); print('WROTE', sc.render.filepath, flush=True)
