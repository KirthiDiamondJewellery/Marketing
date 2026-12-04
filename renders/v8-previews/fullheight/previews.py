"""previews for v8_fullheight: level cameras (verticals straight), eye height 1.5-1.6 m, 24-28 mm, lens shift to frame the ceiling."""
import bpy, sys, math, os
from mathutils import Vector as V
src, outdir = sys.argv[1], sys.argv[2]; only = sys.argv[3].split(',') if len(sys.argv) > 3 else None
bpy.ops.wm.open_mainfile(filepath=src)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(os.environ.get('SPP', '64')); sc.cycles.use_denoising = True
try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 800, 100
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
# (name, camera xyz, aim xy (level), lens, frame-centre z at the aim point)
SHOTS = [   # name, camera, aim (level), lens, frame-centre z, exposure EV   (integration chain: v5 -> v8_wallfix -> v8_rooms -> v8_fullheight)
 ('bed2_wardrobe',             (-7.45, -3.60, 1.50), (-4.36, -4.40), 24, 1.60, 0.0),
 ('bed2_cornice_corner',       (-6.40, -3.40, 1.55), (-4.36, -5.33), 32, 2.70, 0.3),
 ('bed2_base',                 (-5.05, -2.40, 1.40), (-4.36, -3.60), 24, 0.70, 0.0),
 ('bed3_wardrobe',             ( 9.50,  0.00, 1.50), ( 8.90,  3.69), 28, 1.60, 0.0),
 ('bed3_cornice_corner',       ( 8.00,  2.40, 1.55), ( 9.55,  3.69), 32, 2.70, 0.3),
 ('bed3_base',                 ( 7.00,  2.60, 1.40), ( 8.60,  3.69), 24, 0.85, 0.0),
 ('maid_almirah',              (-7.70,  7.62, 1.50), (-5.65,  8.69), 24, 1.95, -0.3),
 ('utility_tall_cupboard',     (-7.00,  6.62, 1.50), (-6.90,  5.18), 24, 2.36, 0.0),
 ('utility_base',              (-7.00,  6.62, 1.40), (-6.90,  5.18), 24, 0.90, 0.0),
]
for name, cam, aim, lens, zc, ev in SHOTS:
    sc.view_settings.exposure = ev
    if only and not any(k in name for k in only): continue
    cam = V(cam); d = V((aim[0] - cam.x, aim[1] - cam.y, 0)); D = d.length; d.normalize()
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.05
    cd.shift_y = (zc - cam.z) / D * lens / 36.0
    co = bpy.data.objects.new(name, cd); sc.collection.objects.link(co); co.location = cam
    co.rotation_euler = (math.radians(90), 0, math.atan2(d.y, d.x) - math.radians(90)); sc.camera = co
    sc.render.filepath = os.path.join(outdir, name + '.jpg')
    print('RENDER', name, 'shift %.3f' % cd.shift_y, flush=True); bpy.ops.render.render(write_still=True); print('DONE', name, flush=True)
print('ALL DONE', flush=True)
