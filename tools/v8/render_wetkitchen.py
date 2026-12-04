"""render v8 wet-kitchen preview stills (adapted from tools/v7/render_previews.py; env PCT/SPP/OUTDIR/CAMS for quick tests): python3 render_previews.py [blend] name [name ...]"""
import bpy, sys, os
from mathutils import Vector
S = os.environ.get('V8_WORK', os.path.expanduser('~/w'))   # work dir holding out/v8.blend
CAMS = {   # (eye, target at the same height -> straight verticals, lens mm, lens shift_y)
    'wet_kitchen_a': ((-3.12, 6.26, 1.48), (-6.29, 6.12, 1.48), 24, -0.03),   # r3: a touch right + lower, cuts the dark return   # just behind the east opening: floor, skirting and rafters in frame
    'wet_kitchen_b': ((-5.03, 6.28, 1.5), (-5.03, 4.80, 1.5), 24, -0.05),
    'pantry':        ((-3.95, 5.55, 1.5), (-5.75, 7.10, 1.5), 24, -0.02),    # the walk-in pantry partition + arch and the NE tall unit
    'walkin_pantry': ((-5.479, 5.50, 1.5), (-5.479, 7.30, 1.5), 24, 0.045),   # r3: shift up ~5 deg: ceiling scribe + brass globe   # from the sink run, through the pantry arch
    'kitchen_arch_from_dining': ((0.15, 0.35, 1.5), (-1.17, 4.0, 1.5), 24, 0.10),
    'passage_arch_from_lounge': ((-0.30, -1.55, 1.5), (-3.6, -1.12, 1.5), 24, 0.04),
}
OUT = {'wet_kitchen_a': '01_wet_kitchen', 'wet_kitchen_b': '02_wet_kitchen_b', 'pantry': '03_pantry',
    'kitchen_arch_from_dining': '04_kitchen_arch_from_dining', 'passage_arch_from_lounge': '05_passage_arch', 'walkin_pantry': '06_walkin_pantry'}
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
blend = args[0] if args[0].endswith('.blend') else os.path.join(S, 'out', 'v8.blend'); names = [a for a in args if not a.endswith('.blend')]
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene; r = sc.render
r.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 64; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 800, int(os.environ.get('PCT', 100))
if os.environ.get('SPP'): sc.cycles.samples = int(os.environ['SPP'])
import json
CAMS.update({k: tuple(v) for k, v in json.loads(os.environ.get('CAMS', '{}')).items()}); r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 90
vs = sc.view_settings
WB = {'kitchen_arch_from_dining': 5000.0, 'passage_arch_from_lounge': 5000.0,   # STYLE @380a094: daylight views 5000 K
      'wet_kitchen_a': 3000.0, 'wet_kitchen_b': 3000.0, 'pantry': 3000.0, 'walkin_pantry': 3000.0}   # STYLE @8aff4d0: lamp-lit sage kitchens 3000 K (lower = cooler)
EXP = {'wet_kitchen_a': 0.4, 'kitchen_arch_from_dining': 0.3, 'passage_arch_from_lounge': 0.3}   # r3: whites to cream (daylight views: STYLE allows up to +0.5 EV)
WB_K = 3500.0   # global preview grade (STYLE.md): lamps 2700 K, camera white balance 3500 K on every preview
EXP0 = vs.exposure
cd = bpy.data.cameras.new('v7cam'); cam = bpy.data.objects.new('v7cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.sensor_width = 36; cd.clip_start = 0.05
os.makedirs(os.path.join(S, os.environ.get('OUTDIR', 'prev')), exist_ok=True)
for n in names:
    vs.use_white_balance = True; vs.white_balance_temperature = WB.get(n, WB_K); vs.exposure = EXP0 + EXP.get(n, 0.0)
    loc, tgt, lens, sh = CAMS[n]; cd.shift_y = sh; cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens
    r.filepath = os.path.join(S, os.environ.get('OUTDIR', 'prev'), OUT.get(n, n) + '.jpg'); bpy.ops.render.render(write_still=True); print('RENDERED', r.filepath, flush=True)
