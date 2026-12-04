"""render v8 wet-kitchen preview stills (adapted from tools/v7/render_previews.py; env PCT/SPP/OUTDIR/CAMS for quick tests): python3 render_previews.py [blend] name [name ...]"""
import bpy, sys, os
from mathutils import Vector
S = os.environ.get('V8_WORK', os.path.expanduser('~/w'))   # work dir holding out/v8.blend
CAMS = {   # (eye, target at the same height -> straight verticals, lens mm, lens shift_y)
    'wet_kitchen_a': ((-3.12, 6.26, 1.48), (-6.29, 6.12, 1.48), 24, 0.0),   # r3: a touch right + lower, cuts the dark return   # just behind the east opening: floor, skirting and rafters in frame
    'wet_kitchen_b': ((-5.03, 6.28, 1.5), (-5.03, 4.80, 1.5), 24, -0.05),
    'pantry':        ((-3.95, 5.55, 1.5), (-5.75, 7.10, 1.5), 24, -0.02),    # the walk-in pantry partition + arch and the NE tall unit
    'walkin_pantry': ((-5.479, 5.50, 1.5), (-5.479, 7.30, 1.5), 24, 0.09),   # r3: shift up ~5 deg: ceiling scribe + brass globe   # from the sink run, through the pantry arch
    'kitchen_arch_from_dining': ((0.15, 0.35, 1.5), (-1.17, 4.0, 1.5), 24, 0.10),
    'passage_arch_from_lounge': ((0.20, -1.90, 1.45), (-3.6, -2.45, 1.45), 24, 0.02),   # r5: back + south: lamp table + pot whole, mandir out   # r4: mandir + sideboard out of frame   # r4: tighter on the arch, mandir + sideboard out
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
EXP = {'kitchen_arch_from_dining': 0.3, 'passage_arch_from_lounge': 0.3}   # r5: 01 back to 0 EV (sage was overexposed)   # r3: whites to cream (daylight views: STYLE allows up to +0.5 EV)
WB_K = 3500.0   # global preview grade (STYLE.md): lamps 2700 K, camera white balance 3500 K on every preview
EXP0 = vs.exposure
cd = bpy.data.cameras.new('v7cam'); cam = bpy.data.objects.new('v7cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.sensor_width = 36; cd.clip_start = 0.05
os.makedirs(os.path.join(S, os.environ.get('OUTDIR', 'prev')), exist_ok=True)
# r4 grade ladder (STYLE 3474830): each view takes the LOWEST step at which its cream wall / ceiling stays warm (R-B >= +4), lamp glow excluded
LADDER = [3000.0, 3250.0, 3500.0, 3800.0, 4200.0, 5000.0]
NEUTRAL = {'wet_kitchen_a': (820, 300), 'wet_kitchen_b': (640, 480), 'pantry': (750, 250), 'walkin_pantry': (640, 320),
           'kitchen_arch_from_dining': (900, 110), 'passage_arch_from_lounge': (300, 400)}
SAGEPT = {'wet_kitchen_a': (420, 700), 'wet_kitchen_b': (640, 120), 'pantry': (1150, 400), 'walkin_pantry': (410, 600),
          'kitchen_arch_from_dining': (1120, 450), 'passage_arch_from_lounge': (640, 500)}
WORLDPT = {'kitchen_arch_from_dining': ((0.76, 3.946, 2.25), (0.76, 3.946, 1.25)),        # lime arch face (E pier, dining side): upper = neutral, lower = feature
           'passage_arch_from_lounge': ((-3.50, -0.385, 1.30), (-3.50, -1.15, 2.64))}     # N jamb reveal (lime) = neutral, soffit = feature
from bpy_extras.object_utils import world_to_camera_view
def _proj(xyz):
    v = world_to_camera_view(sc, cam, Vector(xyz)); return (int(v.x * r.resolution_x * r.resolution_percentage / 100), int((1 - v.y) * r.resolution_y * r.resolution_percentage / 100))
import numpy as np, colorsys
TEAKPT = {'wet_kitchen_a': (550, 420), 'pantry': (60, 300), 'kitchen_arch_from_dining': (700, 240), 'passage_arch_from_lounge': (900, 400)}   # lit teak (STYLE 5db0a49: hue >= 14)
TEAKMIN = {'wet_kitchen_b': 12.0, 'walkin_pantry': 12.0}   # r5 review: lit utility leaf h >= 14 in 01 / 03   # STYLE ee9ea2a: sage kitchens, sage band first, teak floor h12
HERO = {'wet_kitchen_a': [('sage', (420, 700), 85, 110)], 'wet_kitchen_b': [('sage', (640, 120), 85, 110)], 'pantry': [('sage', (1150, 400), 85, 110)],
        'walkin_pantry': [('sage', (410, 600), 85, 110)], 'kitchen_arch_from_dining': [('teal', (1250, 350), 165, 185)],
        'passage_arch_from_lounge': [('teal', (300, 300), 165, 185)]}       # STYLE 5db0a49 + ee9ea2a: hero colours on hue
FIXED = {k: 3000.0 for k in ('wet_kitchen_a', 'wet_kitchen_b', 'pantry', 'walkin_pantry', 'kitchen_arch_from_dining', 'passage_arch_from_lounge')}   # coordinator r5: every view at 3000 K (STYLE 20a7bfd)
def _hue(px): return colorsys.rgb_to_hsv(*(v / 255 for v in px))[0] * 360
from PIL import Image
def _px(path, xy, rx=7):
    a = np.asarray(Image.open(path).convert('RGB')).astype(int); x, y = xy
    return [int(v) for v in np.median(a[y - rx:y + rx + 1, x - rx:x + rx + 1].reshape(-1, 3), axis=0)]
for n in names:
    vs.use_white_balance = True; vs.exposure = EXP0 + EXP.get(n, 0.0)
    loc, tgt, lens, sh = CAMS[n]; cd.shift_y = sh; cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens
    out = os.path.join(S, os.environ.get('OUTDIR', 'prev'), OUT.get(n, n) + '.jpg'); bpy.ops.render.render()
    img = bpy.data.images['Render Result']; tmp = os.path.join(S, 'tmp_grade.jpg'); pick = None; base_pick = None; rows = []
    if n in WORLDPT: npx, spx = _proj(WORLDPT[n][0]), _proj(WORLDPT[n][1])
    else: npx, spx = [(c[0] * r.resolution_percentage // 100, c[1] * r.resolution_percentage // 100) for c in (NEUTRAL[n], SAGEPT[n])]
    print('GRADE %s neutral px %s feature px %s' % (n, npx, spx), flush=True)
    for K_ in LADDER:
        vs.white_balance_temperature = K_; img.save_render(tmp, scene=sc)
        nw = _px(tmp, npx, 4); sg = _px(tmp, spx, 4)
        tk = _px(tmp, (TEAKPT[n][0] * r.resolution_percentage // 100, TEAKPT[n][1] * r.resolution_percentage // 100), 4) if n in TEAKPT else None
        th = _hue(tk) if tk else None
        hs = [(lab, _hue(_px(tmp, (xy[0] * r.resolution_percentage // 100, xy[1] * r.resolution_percentage // 100), 4)), lo, hi) for lab, xy, lo, hi in HERO.get(n, [])]
        base_ok = nw[0] - nw[2] >= 4 and (th is None or TEAKMIN.get(n, 14.0) <= th <= 60.0)
        hero_ok = all(lo <= h <= hi for lab, h, lo, hi in hs)
        rows.append((K_, nw, nw[0] - nw[2], sg, th, hs))
        if pick is None and base_ok and hero_ok: pick = K_
        if base_ok and base_pick is None: base_pick = K_
    note = '' if pick else ' (no step keeps every hero on hue -> lowest step passing plaster + teak)'
    pick = pick or base_pick or LADDER[-1]
    if n in FIXED: pick, note = FIXED[n], ' (coordinator r5 / STYLE 20a7bfd: graded at 3000 K)'
    vs.white_balance_temperature = pick; img.save_render(out, scene=sc)
    for K_, nw, rb, sg, th, hs in rows: print('GRADE %-26s %6.0f K  plaster #%02x%02x%02x R-B %+4d   feature #%02x%02x%02x  teak h %s  %s %s' % (n, K_, *nw, rb, *sg, '%.1f' % th if th is not None else '-', '  '.join('%s h%.1f' % (l, h) for l, h, a, b in hs), '<- PICK' + note if K_ == pick else ''), flush=True)
    print('RENDERED', out, 'WB', pick, flush=True)
