"""python3 render_dining.py <blend> <suffix> name [name ...]"""
import bpy, sys, os
from mathutils import Vector
S = '/tmp/claude-0/-home-user-Kirthi/faf36dbd-5653-5766-9b53-830c112cca9f/scratchpad'
CAMS = {   # name: (loc, target, lens[, shift_y]) - wide views: eye height 1.5, level (straight verticals), 24 mm, lens shift for the ceiling
    'dining_up_NE':   ((-2.75, 0.15, 1.25), (-0.6, 2.9, 2.9), 14),
    'dining_up_SW':   ((0.35, 3.45, 1.25), (-2.3, 0.3, 2.9), 14),
    'family_up':      ((0.4, -1.0, 1.25), (-2.2, -4.6, 2.9), 14),
    'living_up':      ((1.5, -0.2, 1.25), (4.0, 3.3, 2.9), 14),
    'kitchen_up':     ((0.3, 4.5, 1.25), (-2.6, 7.2, 2.9), 14),
    'wide_living_to_dining': ((4.25, -0.3, 1.5), (-2.4, 2.9, 1.5), 24, 0.22),
    'wide_family_north':     ((0.6, -4.2, 1.6), (-1.3, 2.5, 1.6), 24, 0.22),
    'family_to_kitchen_arch': ((0.25, -1.0, 1.6), (-1.2, 5.5, 1.6), 24, 0.25),
    'corner_passage_arch':   ((-1.7, -2.35, 1.55), (-3.44, -0.75, 1.55), 24, 0.32),
    'wide_dining_to_living': ((-3.25, 3.65, 1.5), (3.5, -0.3, 1.5), 24, 0.22),
    'junction_arch_from_dining':  ((-1.0, 0.4, 1.5), (-1.0, 4.6, 1.5), 24, 0.25),
    'junction_arch_from_kitchen': ((-1.2, 6.75, 1.5), (-1.3, 2.2, 1.5), 24, 0.25),
    'wet_kitchen':    ((-4.0, 6.65, 1.5), (-6.0, 4.9, 1.5), 24, 0.22),
}
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
apply_mod = '--apply' in args; args = [a for a in args if a != '--apply']
blend, suf, names = args[0], args[1], args[2:]
bpy.ops.wm.open_mainfile(filepath=blend)
if apply_mod:
    sys.path.insert(0, os.path.join(S, 'mods')); import v7_dining_ceiling as M; M.apply(log=print)
sc = bpy.context.scene; r = sc.render
vs = sc.view_settings; vs.use_white_balance = True; vs.white_balance_temperature = 3500   # STYLE.md global grade
r.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 800, 100; r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 90
cd = bpy.data.cameras.new('dcam'); cam = bpy.data.objects.new('dcam', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.sensor_width = 36; cd.clip_start = 0.05
out = os.path.join(S, 'v7', 'previews_dining'); os.makedirs(out, exist_ok=True)
for n in names:
    loc, tgt, lens = CAMS[n][:3]; cd.shift_y = CAMS[n][3] if len(CAMS[n]) > 3 else 0.0; cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens
    r.filepath = os.path.join(out, n + suf + '.jpg'); bpy.ops.render.render(write_still=True); print('RENDERED', r.filepath, flush=True)
