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
sc.view_settings.use_white_balance = True            # STYLE render grade: 2700 K lamps; camera WB (nursery: daylight-dominated)
sc.view_settings.white_balance_temperature = int(os.environ.get('WB_K', 5000))   # STYLE @380a094: 5000 K for daylight-dominated views (all nursery previews are balcony-lit)
cam = bpy.data.objects.new('v8prev cam', bpy.data.cameras.new('v8prev cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_width = 36; cam.data.clip_start = 0.05
VIEWS = {   # (camera, look-at, lens mm, shift_y): level cameras (straight verticals), 1.45-1.55 m eye height, 24 mm
    'door_view':      ((-4.35, 0.78, 1.50), (-6.2, 3.3), 24, -0.04),
    'crib_wall':      ((-6.52, 3.00, 1.50), (-6.52, 0.00), 26, -0.0556),
    'joinery':        ((-7.35, 2.62, 1.50), (-3.8, 2.55), 24, 0.12),
    'glider_corner':  ((-4.95, 2.95, 1.50), (-6.30, 0.00), 26, -0.12),
    'daybed':         ((-4.55, 0.75, 1.45), (-5.90, 2.60), 24, -0.14),
    'window_wall':    ((-4.18, 1.50, 1.40), (-7.87, 1.50), 24, -0.034),
    'plan_check':     ((-5.72, 1.39, 3.40), None, 0, 0),
    'from_bath_door': ((-7.35, 2.80, 1.50), (-4.6, 0.6), 24, 0.06),
    'pouf_detail':    ((-5.55, 1.95, 0.95), (-6.66, 1.00), 30, -0.42),
    'glider_detail':  ((-6.30, 1.80, 1.20), (-7.15, 0.28), 28, -0.36),
    'skirting_detail': ((-6.75, 1.25, 0.50), (-7.869, -0.283), 26, 0.0),
    'skirting_casing': ((-4.30, 0.70, 0.40), (-4.75, -0.28), 26, 0.0),
    'skirting_jamb':  ((-7.00, 1.95, 0.35), (-7.87, 2.57), 26, 0.0),
    'niche_detail':   ((-5.00, 1.81, 1.55), (-3.62, 1.81), 32, 0.10),
    'chandelier_rose': ((-4.60, 2.60, 1.50), (-6.00, 1.15), 28, 0.42),
    'daybed_detail':  ((-5.00, 1.00, 1.25), (-5.95, 2.60), 30, -0.30),
}
os.makedirs(out, exist_ok=True)
for k, (loc, tgt, lens, sh) in VIEWS.items():
    if want and k not in want: continue
    if tgt is None:      # orthographic plan from just under the ceiling (chandelier hidden for this view)
        cam.data.type = 'ORTHO'; cam.data.ortho_scale = 4.7; cam.location = loc; cam.rotation_euler = (0, 0, 0); cam.data.shift_y = 0
        hid = [o for o in bpy.data.objects if o.name.startswith('v8_nursery Chandelier') or o.name.startswith('v8_nursery Fill') or o.name == 'Ceilings']   # plan cut above the joinery
        for o in hid: o.hide_render = True
    else:
        cam.data.type = 'PERSP'
        cam.location = loc; cam.rotation_euler = (math.pi / 2, 0, math.atan2(tgt[1] - loc[1], tgt[0] - loc[0]) - math.pi / 2)
        cam.data.lens = lens; cam.data.shift_y = sh; cam.data.sensor_fit = 'HORIZONTAL'
        for o in bpy.data.objects:
            if o.name.startswith('v8_nursery Chandelier') or o.name.startswith('v8_nursery Fill') or o.name == 'Ceilings': o.hide_render = False
    for o in bpy.data.objects:          # out of package scope: cane balcony chairs (handed to the balcony package) hidden in nursery previews
        if o.name.startswith('West Balcony – Chair #18'): o.hide_render = True
    def root(o):
        while o.parent: o = o.parent
        return o.name
    HIDE = {'skirting_detail': ('v8_nursery Glider armchair', 'v8_nursery Peacock drum table', 'v8_nursery Knit pouf'),     # detail views only
            'skirting_jamb': ('v8_nursery Sage drapes', 'Bedroom 1 – Curtains #86'),
            'skirting_casing': ('Passage & Linen – Rug #88',)}          # passage runner (pink stripes, passage package) out of the detail
    hid2 = [o for o in bpy.data.objects if root(o) in HIDE.get(k, ())]
    for o in hid2: o.hide_render = True
    sc.view_settings.exposure = {'skirting_jamb': -0.3}.get(k, 0.0)
    swung = []
    if k == 'crib_wall':                 # preview only: the passage door leaf closed for this view (no hall / brick in the frame)
        from mathutils import Matrix as _M
        piv = Vector((-3.737, -0.270, 0.0)); R90 = _M.Translation(piv) @ _M.Rotation(math.pi / 2, 4, 'Z') @ _M.Translation(-piv)
        for nm_ in ('leaf', 'handle'):
            o_ = bpy.data.objects.get('v8_wallfix Door Bed 1 – Passage & Linen ' + nm_) or bpy.data.objects.get('Door Bed 1 – Passage & Linen ' + nm_)
            if o_: swung.append((o_, o_.matrix_world.copy())); o_.matrix_world = R90 @ o_.matrix_world
    sc.render.filepath = os.path.join(out, f'nursery_{k}.jpg'); bpy.ops.render.render(write_still=True); print('WROTE', sc.render.filepath, flush=True)
    for o in hid2: o.hide_render = False
    for o_, mw_ in swung: o_.matrix_world = mw_
    if tgt is None:      # annotate the plan: clear path from the daybed's west end to the balcony opening
        from PIL import Image, ImageDraw
        im = Image.open(sc.render.filepath); d = ImageDraw.Draw(im); W_, H_ = im.size; ppm = W_ / cam.data.ortho_scale
        def px(x, y): return (W_ / 2 + (x - loc[0]) * ppm, H_ / 2 - (y - loc[1]) * ppm)
        db = [o for o in bpy.data.objects if o.name == 'v8_nursery Daybed rim']
        xw = min((o.matrix_world @ Vector(c)).x for o in db for c in o.bound_box) if db else -6.82
        a_, b_ = px(xw, 2.30), px(-7.869, 2.30)
        d.line([a_, b_], fill=(200, 30, 30), width=3); d.line([(a_[0], a_[1] - 10), (a_[0], a_[1] + 10)], fill=(200, 30, 30), width=3); d.line([(b_[0], b_[1] - 10), (b_[0], b_[1] + 10)], fill=(200, 30, 30), width=3)
        d.text(((a_[0] + b_[0]) / 2 - 60, a_[1] + 8), f'{xw + 7.869:.2f} m clear to balcony', fill=(200, 30, 30))
        im.save(sc.render.filepath, quality=92)
