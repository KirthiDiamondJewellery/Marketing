import bpy, sys, math, os, time
from mathutils import Vector
args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
blend, outdir = args[0], args[1]; only = args[2].split(',') if len(args) > 2 else None
spp = int(os.environ.get('SPP', '64'))
CAMS = {
 'a_from_family':   ((-2.35, -1.15, 1.55), (-5.0, -1.15, 1.35), 24),
 'b_oblique':       ((-3.62, -0.52, 1.62), (-5.1, -1.5, 1.25), 18),
 'c_linen_ajar':    ((-3.85, -1.80, 1.15), (-5.0, -1.10, 0.55), 26),
 'd_library_up':    ((-3.70, -1.75, 1.35), (-5.1, -0.80, 2.25), 20),
}
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene; r = sc.render
r.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = spp
sc.cycles.use_denoising = True
try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception as e: print('denoiser', e)
r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 800, 100
r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 90
r.use_motion_blur = False
print('view', sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure, 'threads', r.threads_mode)
os.makedirs(outdir, exist_ok=True)
cd = bpy.data.cameras.new('qcam'); co = bpy.data.objects.new('qcam', cd); sc.collection.objects.link(co)
cd.sensor_width = 36; cd.clip_start = 0.05
for n, (p, t, lens) in CAMS.items():
    if only and n not in only: continue
    co.location = p; d = Vector(t) - Vector(p); co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens
    sc.camera = co; r.filepath = os.path.join(outdir, n + '.jpg'); t0 = time.time()
    bpy.ops.render.render(write_still=True); print('rendered', n, round(time.time() - t0), 's', flush=True)
