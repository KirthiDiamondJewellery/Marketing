"""render v7 preview stills: python3 render_previews.py [blend] name [name ...]"""
import bpy, sys, os
from mathutils import Vector
S = '/tmp/claude-0/-home-user-Kirthi/faf36dbd-5653-5766-9b53-830c112cca9f/scratchpad'
CAMS = {   # (eye, target at the same height -> straight verticals, lens mm, lens shift_y)
    'wet_kitchen_a': ((-3.58, 6.20, 1.5), (-6.29, 6.08, 1.5), 24, 0.03),
    'wet_kitchen_b': ((-5.03, 6.76, 1.5), (-5.03, 4.80, 1.5), 24, 0.02),
    'pantry':        ((-3.95, 5.47, 1.5), (-5.60, 7.25, 1.5), 24, -0.035),
    'kitchen_arch_from_dining': ((0.15, 0.35, 1.5), (-1.17, 4.0, 1.5), 24, 0.10),
    'passage_arch_from_lounge': ((-0.30, -1.55, 1.5), (-3.6, -1.12, 1.5), 24, 0.06),
}
OUT = {'wet_kitchen_a': '01_wet_kitchen', 'wet_kitchen_b': '02_wet_kitchen_b', 'pantry': '03_pantry',
       'kitchen_arch_from_dining': '04_kitchen_arch_from_dining', 'passage_arch_from_lounge': '05_passage_arch'}
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
blend = args[0] if args[0].endswith('.blend') else os.path.join(S, 'out', 'v7.blend'); names = [a for a in args if not a.endswith('.blend')]
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene; r = sc.render
r.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 800, 100; r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 90
vs = sc.view_settings
WB_K = 3500.0   # global preview grade (STYLE.md): lamps 2700 K, camera white balance 3500 K on every preview
cd = bpy.data.cameras.new('v7cam'); cam = bpy.data.objects.new('v7cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.sensor_width = 36; cd.clip_start = 0.05
os.makedirs(os.path.join(S, 'v7', 'previews'), exist_ok=True)
for n in names:
    vs.use_white_balance = True; vs.white_balance_temperature = WB_K
    loc, tgt, lens, sh = CAMS[n]; cd.shift_y = sh; cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens
    r.filepath = os.path.join(S, 'v7', 'previews', OUT.get(n, n) + '.jpg'); bpy.ops.render.render(write_still=True); print('RENDERED', r.filepath, flush=True)
