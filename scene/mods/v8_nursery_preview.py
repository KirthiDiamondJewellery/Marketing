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
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 800, 100
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
sc.render.use_compositing = False
cam = bpy.data.objects.new('v8prev cam', bpy.data.cameras.new('v8prev cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_width = 36; cam.data.clip_start = 0.05
VIEWS = {
    'door_view':      ((-4.40, 0.30, 1.55), (-6.6, 2.4, 1.1), 16),
    'crib_wall':      ((-5.90, 0.80, 1.45), (-5.90, 3.0, 1.45), 17),
    'joinery':        ((-6.70, 1.60, 1.50), (-3.8, 1.80, 1.35), 16),
    'glider_corner':  ((-4.95, 2.45, 1.55), (-7.0, 0.15, 0.80), 16),
    'daybed':         ((-5.30, 2.10, 1.30), (-5.5, -0.25, 0.55), 18),
    'from_bath_door': ((-7.40, 2.80, 1.55), (-4.6, 0.50, 1.00), 16),
}
os.makedirs(out, exist_ok=True)
for k, (loc, tgt, lens) in VIEWS.items():
    if want and k not in want: continue
    cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
    sc.render.filepath = os.path.join(out, f'nursery_{k}.jpg'); bpy.ops.render.render(write_still=True); print('WROTE', sc.render.filepath, flush=True)
