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
SHOTS = [
 ('bed2_wardrobe',             (-7.40, -3.98, 1.50), (-4.34, -3.98), 24, 1.62),
 ('bed2_cornice_corner',       (-6.20, -5.25, 1.55), (-4.34, -5.09), 32, 2.70),
 ('bed3_wardrobe',             ( 6.00,  3.30, 1.50), ( 8.93,  2.70), 24, 1.62),
 ('bed3_cornice_corner',       ( 7.00,  2.60, 1.55), ( 8.93,  3.82), 32, 2.70),
 ('maid_almirah',              (-7.70,  7.62, 1.50), (-5.65,  8.69), 24, 1.95),
 ('utility_tall_cupboard',     (-7.00,  6.62, 1.50), (-6.90,  5.18), 24, 2.36),
]
for name, cam, aim, lens, zc in SHOTS:
    if only and not any(k in name for k in only): continue
    cam = V(cam); d = V((aim[0] - cam.x, aim[1] - cam.y, 0)); D = d.length; d.normalize()
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.05
    cd.shift_y = (zc - cam.z) / D * lens / 36.0
    co = bpy.data.objects.new(name, cd); sc.collection.objects.link(co); co.location = cam
    co.rotation_euler = (math.radians(90), 0, math.atan2(d.y, d.x) - math.radians(90)); sc.camera = co
    sc.render.filepath = os.path.join(outdir, name + '.jpg')
    print('RENDER', name, 'shift %.3f' % cd.shift_y, flush=True); bpy.ops.render.render(write_still=True); print('DONE', name, flush=True)
print('ALL DONE', flush=True)
