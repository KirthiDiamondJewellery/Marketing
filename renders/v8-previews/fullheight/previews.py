"""previews for v8_fullheight: level cameras (verticals straight), eye height 1.0-1.55 m, 24-32 mm, lens shift to frame the ceiling,
optional 2700 K area fill, per-shot exposure; prints the sRGB hex of a 9x9 px patch at each sample point after rendering.
    python3 previews.py <chain.blend> <outdir> [name-filter,...]       (SPP env = samples, default 64)"""
import bpy, sys, math, os
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view
src, outdir = sys.argv[1], sys.argv[2]; only = sys.argv[3].split(',') if len(sys.argv) > 3 else None
bpy.ops.wm.open_mainfile(filepath=src)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(os.environ.get('SPP', '64')); sc.cycles.use_denoising = True
try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 800, 100
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
K2700 = (1.0, 0.655, 0.385)
sc.view_settings.use_white_balance = True                    # global render grade (STYLE.md @0db415c): camera WB 3500 K
sc.view_settings.white_balance_temperature = 3500
# name, camera, aim (level), lens, frame-centre z, exposure EV, fill W (0 = none), sample points[, low light (loc, target, W)]
SHOTS = [
 ('bed2_wardrobe',         (-7.45, -3.60, 1.50), (-4.36, -4.85), 24, 1.55, 0.0, 0,   [(-4.37, -4.20, 1.50)]),
 ('bed2_cornice_corner',   (-6.40, -3.40, 1.55), (-4.36, -5.33), 40, 2.78, 0.0, 20,  [(-4.37, -4.60, 2.60)]),
 ('bed2_base',             (-5.45, -2.22, 1.35), (-4.25, -3.30), 24, 0.85, 0.2, 15,  [(-4.37, -3.40, 0.50), (-4.38, -2.95, 0.6)]),
 ('bed3_wardrobe',         ( 6.60,  0.70, 1.50), ( 8.60,  3.69), 26, 1.62, 0.3, 0,  [( 8.10,  3.67, 1.50)]),
 ('bed3_cornice_corner',   ( 7.40,  2.00, 1.55), ( 9.55,  3.69), 40, 2.78, 0.3, 20,  [( 9.10,  3.67, 2.55)]),
 ('bed3_base',             ( 7.00,  2.60, 1.40), ( 8.60,  3.69), 24, 0.85, 0.35, 15,  [( 8.10,  3.67, 0.60)]),
 ('maid_almirah',          (-6.60,  7.58, 1.50), (-5.50,  8.58), 24, 1.85, -0.3, 0,  [(-5.50,  8.56, 1.40)]),
 ('maid_base',             (-5.85,  7.60, 1.00), (-5.50,  8.58), 18, 0.45, 0.0, 0,   [(-5.50,  8.56, 0.50)]),
 ('maid_top',              (-5.85,  7.60, 1.55), (-5.50,  8.58), 18, 2.55, 0.0, 0,   [(-5.50,  8.56, 2.50)]),
 ('utility_tall_cupboard', (-7.62,  5.62, 1.55), (-6.85,  5.21), 24, 2.20, 0.0, 0,   [(-6.95,  5.22, 2.45), (-6.60, 5.22, 1.6)]),
 ('utility_base',          (-7.62,  5.62, 1.30), (-6.85,  5.21), 24, 0.70, 0.0, 0,   [(-6.95,  5.22, 0.70), (-6.60, 5.22, 1.2)], ((-6.80, 5.95, 1.20), (-6.80, 5.18, 0.45), 50)),
]
fill = None; low = None
for shot in SHOTS:
    name, cam, aim, lens, zc, ev, fw, samples = shot[:8]; lowspec = shot[8] if len(shot) > 8 else None
    if only and not any(k in name for k in only): continue
    sc.view_settings.exposure = ev + float(os.environ.get('EV_' + name, '0'))
    sc.view_settings.white_balance_temperature = float(os.environ.get('WB_' + name, os.environ.get('WB', '5000')))   # STYLE @380a094: daylight-lit views 5000 K
    lamp = bpy.data.objects.get('v8fh preview room lamp')
    if lamp: bpy.data.objects.remove(lamp, do_unlink=True)
    if name.startswith('utility'):                                   # the room's 2700 K ceiling lamp on, ~50 W
        ld = bpy.data.lights.new('v8fh preview room lamp', 'AREA'); ld.size = 0.35; ld.energy = 80; ld.color = K2700
        lamp = bpy.data.objects.new('v8fh preview room lamp', ld); sc.collection.objects.link(lamp); lamp.location = (-7.12, 6.06, 2.78)
    cam = V(cam); d = V((aim[0] - cam.x, aim[1] - cam.y, 0)); D = d.length; d.normalize()
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.05
    cd.shift_y = (zc - cam.z) / D * lens / 36.0
    co = bpy.data.objects.new(name, cd); sc.collection.objects.link(co); co.location = cam
    co.rotation_euler = (math.radians(90), 0, math.atan2(d.y, d.x) - math.radians(90)); sc.camera = co
    for L_ in (fill, low):
        if L_: bpy.data.objects.remove(L_, do_unlink=True)
    fill = low = None
    if fw:                                                   # soft 2700 K bounce from just behind / above the camera
        ld = bpy.data.lights.new(name + ' fill', 'AREA'); ld.size = 1.2; ld.energy = fw; ld.color = K2700
        fill = bpy.data.objects.new(name + ' fill', ld); sc.collection.objects.link(fill)
        fill.location = cam - d * 0.3 + V((0, 0, 0.6)); fill.rotation_euler = (V((aim[0], aim[1], zc)) - fill.location).to_track_quat('-Z', 'Y').to_euler()
    if lowspec:                                              # 0.5 m 2700 K area light at ~1.2 m aimed at the base of the unit
        ld = bpy.data.lights.new(name + ' low', 'AREA'); ld.size = 0.5; ld.energy = lowspec[2]; ld.color = K2700
        low = bpy.data.objects.new(name + ' low', ld); sc.collection.objects.link(low); low.location = lowspec[0]
        low.rotation_euler = (V(lowspec[1]) - V(lowspec[0])).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    px = [world_to_camera_view(sc, co, V(p)) for p in samples]
    sc.render.filepath = os.path.join(outdir, name + '.jpg')
    print('RENDER', name, 'shift %.3f' % cd.shift_y, flush=True); bpy.ops.render.render(write_still=False)
    # STYLE neutral test (18:50 UTC): grade the one render at 3500 K and 5000 K (view transform only); median R-B of bright,
    # low-saturation pixels: warm at 3500 K -> lamp-lit -> 3500 K (sage views: 3000 K), else daylight -> 5000 K (+0.25 EV if dim)
    from PIL import Image
    rr = bpy.data.images['Render Result']; tmp = os.path.join(outdir, '_wb.jpg'); stats = {}
    for wb in (3500, 5000):
        sc.view_settings.white_balance_temperature = wb; rr.save_render(tmp, scene=sc)
        px_ = list(Image.open(tmp).convert('RGB').resize((160, 100)).getdata())
        neu = [q for q in px_ if max(q) - min(q) < 40 and sum(q) / 3 > 140]
        rb = sorted(q[0] - q[2] for q in neu); stats[wb] = (rb[len(rb) // 2] if rb else 0, len(neu), sum(sum(q) for q in px_) / (3 * len(px_)))
    forced = os.environ.get('WB_' + name)
    if forced: wbv = float(forced)
    elif stats[3500][0] > 0: wbv = 3000 if name.startswith('utility') else 3500
    else:
        wbv = 5000
        if stats[5000][2] < 95: sc.view_settings.exposure += 0.25
    sc.view_settings.white_balance_temperature = wbv; rr.save_render(sc.render.filepath, scene=sc)
    try: os.remove(tmp)
    except Exception: pass
    print('WBTEST', name, 'median R-B @3500 = %d, @5000 = %d (n=%d) -> WB %d' % (stats[3500][0], stats[5000][0], stats[3500][1], wbv), flush=True)
    try:
        from PIL import Image
        im = Image.open(sc.render.filepath).convert('RGB'); W, H = im.size
        for p, c in zip(samples, px):
            x, y = int(c.x * W), int((1 - c.y) * H); x0, y0 = max(0, x - 4), max(0, y - 4)
            box = [im.getpixel((i, j)) for i in range(x0, min(W, x0 + 9)) for j in range(y0, min(H, y0 + 9))]
            m = [sum(b[k] for b in box) // len(box) for k in range(3)]
            print('SAMPLE', name, 'WB %d' % sc.view_settings.white_balance_temperature, 'EV %+.2f' % sc.view_settings.exposure, p, (x, y), '#%02x%02x%02x' % tuple(m), flush=True)
    except Exception as e: print('SAMPLE failed', e)
    print('DONE', name, flush=True)
print('ALL DONE', flush=True)
