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
# name, camera, aim (level), lens, frame-centre z, exposure EV, fill W (0 = none), sample points
SHOTS = [
 ('bed2_wardrobe',         (-7.45, -3.60, 1.50), (-4.36, -4.40), 24, 1.60, 0.0, 0,   [(-4.37, -4.20, 1.50)]),
 ('bed2_cornice_corner',   (-6.40, -3.40, 1.55), (-4.36, -5.33), 32, 2.70, 0.0, 20,  [(-4.37, -4.60, 2.60)]),
 ('bed2_base',             (-5.05, -2.40, 1.40), (-4.36, -3.60), 24, 0.70, 0.0, 0,   [(-4.37, -3.40, 0.50)]),
 ('bed3_wardrobe',         ( 8.20,  0.10, 1.50), ( 8.50,  3.69), 28, 1.60, 0.15, 25,  [( 8.10,  3.67, 1.50)]),
 ('bed3_cornice_corner',   ( 8.00,  2.40, 1.55), ( 9.55,  3.69), 32, 2.70, 0.0, 20,  [( 9.10,  3.67, 2.55)]),
 ('bed3_base',             ( 7.00,  2.60, 1.40), ( 8.60,  3.69), 24, 0.85, 0.1, 15,  [( 8.10,  3.67, 0.60)]),
 ('maid_almirah',          (-6.60,  7.58, 1.50), (-5.50,  8.58), 24, 1.85, -0.3, 0,  [(-5.50,  8.56, 1.40)]),
 ('utility_tall_cupboard', (-7.00,  6.62, 1.50), (-6.90,  5.18), 24, 2.36, -0.7, 50, [(-6.65,  5.16, 2.45)]),
 ('utility_base',          (-7.00,  6.62, 1.40), (-6.90,  5.18), 24, 0.45, 0.6, 50,  [(-6.65,  5.16, 0.70)]),
]
fill = None
for name, cam, aim, lens, zc, ev, fw, samples in SHOTS:
    if only and not any(k in name for k in only): continue
    sc.view_settings.exposure = ev
    cam = V(cam); d = V((aim[0] - cam.x, aim[1] - cam.y, 0)); D = d.length; d.normalize()
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.05
    cd.shift_y = (zc - cam.z) / D * lens / 36.0
    co = bpy.data.objects.new(name, cd); sc.collection.objects.link(co); co.location = cam
    co.rotation_euler = (math.radians(90), 0, math.atan2(d.y, d.x) - math.radians(90)); sc.camera = co
    if fill: bpy.data.objects.remove(fill, do_unlink=True); fill = None
    if fw:                                                   # soft 2700 K bounce from just behind / above the camera
        ld = bpy.data.lights.new(name + ' fill', 'AREA'); ld.size = 1.2; ld.energy = fw; ld.color = K2700
        fill = bpy.data.objects.new(name + ' fill', ld); sc.collection.objects.link(fill)
        fill.location = cam - d * 0.3 + V((0, 0, 0.6)); fill.rotation_euler = (V((aim[0], aim[1], zc)) - fill.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    px = [world_to_camera_view(sc, co, V(p)) for p in samples]
    sc.render.filepath = os.path.join(outdir, name + '.jpg')
    print('RENDER', name, 'shift %.3f' % cd.shift_y, flush=True); bpy.ops.render.render(write_still=True)
    try:
        from PIL import Image
        im = Image.open(sc.render.filepath).convert('RGB'); W, H = im.size
        for p, c in zip(samples, px):
            x, y = int(c.x * W), int((1 - c.y) * H); x0, y0 = max(0, x - 4), max(0, y - 4)
            box = [im.getpixel((i, j)) for i in range(x0, min(W, x0 + 9)) for j in range(y0, min(H, y0 + 9))]
            m = [sum(b[k] for b in box) // len(box) for k in range(3)]
            print('SAMPLE', name, p, (x, y), '#%02x%02x%02x' % tuple(m), flush=True)
    except Exception as e: print('SAMPLE failed', e)
    print('DONE', name, flush=True)
print('ALL DONE', flush=True)
