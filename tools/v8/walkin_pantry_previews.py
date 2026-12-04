"""render walk-in pantry previews: python3 render_previews.py test.blend outdir [name ...] [--spp N] [--wb KELVIN] [--exp EV] [--scale PCT]
--wb: view white balance (the scene's 2700 K lamps read warm, not butter-yellow); default 3400 K. Render-time only, the .blend is not saved."""
import bpy, sys, os, math
from mathutils import Vector, Euler
#  name: (cam loc, target, lens, (res x, res y), clip_start)
CAMS = {
    '01_wet_kitchen_to_pantry':  ((-3.95, 5.52, 1.55), (-5.55, 6.60, 1.62), 16, (1280, 800), 0.05),
    '02_inside_pantry':          ((-5.22, 6.50, 1.72), (-5.60, 7.30, 1.30), 16, (1280, 800), 0.05),
    '03_pantry_from_doorway':    ((-5.479, 5.50, 1.30), (-5.479, 7.30, 1.95), 16, (1280, 800), 0.05),
    '04_wet_kitchen_working':    ((-5.35, 6.40, 1.60), (-5.03, 4.80, 1.15), 16, (1280, 800), 0.05),
    '05_top_cutaway':            None,
    '06_wet_kitchen_from_main_kitchen': ((-3.72, 5.95, 1.55), (-6.18, 5.52, 1.30), 14, (1280, 800), 0.05),
    '07_arch_frontal':           ((-5.479, 4.95, 1.20), (-5.479, 6.40, 1.30), 16, (900, 1200), 0.50),   # clip 0.50 cuts the hood / units in front
    '08_pantry_ceiling_up':      ((-5.48, 6.55, 1.45), (-5.48, 7.30, 2.60), 16, (1280, 800), 0.05),
    '09_appliance_ledge':        ((-5.80, 6.52, 1.62), (-4.75, 6.98, 1.08), 18, (1280, 800), 0.05),
}
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
def opt(k, d, f):
    if k in args: i = args.index(k); v = f(args[i + 1]); del args[i:i + 2]; return v
    return d
spp = opt('--spp', 64, int); wb = opt('--wb', 3400.0, float); ev = opt('--exp', None, float); pct = opt('--scale', 100, int)
blend, out = args[0], args[1]; names = args[2:] or list(CAMS)
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene; r = sc.render; vs = sc.view_settings
r.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
r.threads_mode = 'FIXED'; r.threads = 4
vs.use_white_balance = True; vs.white_balance_temperature = wb
if ev is not None: vs.exposure = ev
print('VIEW', vs.view_transform, vs.look, 'exposure', vs.exposure, 'wb', vs.white_balance_temperature, flush=True)
r.resolution_percentage = pct; r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 90
cd = bpy.data.cameras.new('v8wp cam'); cam = bpy.data.objects.new('v8wp cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.sensor_width = 36; cd.sensor_fit = 'AUTO'; cd.clip_start = 0.05
os.makedirs(out, exist_ok=True)
for n in names:
    v = CAMS[n]
    if v is None:                      # orthographic plan cutaway: camera clip plane cuts everything above z 2.12 (ceiling, rafters, top band, hoods)
        zc, zcut = 9.0, 2.12
        r.resolution_x, r.resolution_y = 1280, 800
        cd.type = 'ORTHO'; cd.ortho_scale = 4.8; cd.clip_start = zc - zcut; cd.clip_end = zc + 1.0
        cam.location = (-5.65, 6.10, zc); cam.rotation_euler = Euler((0, 0, 0))
    else:
        loc, tgt, lens, (rx, ry), clip = v; cd.type = 'PERSP'; cd.clip_start = clip; cd.clip_end = 200
        r.resolution_x, r.resolution_y = rx, ry
        cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens
    r.filepath = os.path.join(out, n + '.jpg'); bpy.ops.render.render(write_still=True); print('RENDERED', r.filepath, flush=True)
