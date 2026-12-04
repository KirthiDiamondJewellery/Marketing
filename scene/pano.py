"""360° equirectangular stills for the interactive tour.
   BLEND=out/v5.blend RES=4096 SPP=96 python3 pano.py name [name ...]|all  -> tour/pano_<name>.jpg ; tour/points.json lists the viewpoints"""
import bpy, sys, os, json, math, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'mods')]
E = os.environ.get
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, E('BLEND', 'out/v5.blend')))
import detglass
detglass.fix_scene_glass()
POINTS = json.load(open(os.path.join(HERE, 'tour', 'points.json')))
sc = bpy.context.scene; c = sc.cycles; sc.render.engine = 'CYCLES'
c.samples = int(E('SPP', 96)); c.use_adaptive_sampling = True; c.adaptive_threshold = 0.02; c.use_denoising = True
c.max_bounces = 8; c.diffuse_bounces = 4; c.glossy_bounces = 3; c.transmission_bounces = 6; c.transparent_max_bounces = 16; c.sample_clamp_indirect = 4.0
try: c.use_guiding = True; c.use_surface_guiding = True
except Exception: pass
try: c.denoising_prefilter = 'ACCURATE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
except Exception: pass
W = int(E('RES', 4096)); sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, W // 2, 100
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 88; sc.render.use_persistent_data = True
cam = sc.camera; cd = cam.data; cd.type = 'PANO'
try: cd.panorama_type = 'EQUIRECTANGULAR'
except Exception: cd.cycles.panorama_type = 'EQUIRECTANGULAR'
cd.clip_start = 0.05; cd.shift_x = cd.shift_y = 0
os.makedirs(os.path.join(HERE, 'tour'), exist_ok=True)
names = [p['id'] for p in POINTS] if sys.argv[1:] == ['all'] else sys.argv[1:]
for p in POINTS:
    if p['id'] not in names: continue
    x, y = p['xy']; cam.location = (x, y, p.get('z', 1.5)); cam.rotation_euler = (math.pi / 2, 0, -math.pi / 2)   # centre of the image looks along +X
    sc.render.filepath = os.path.join(HERE, 'tour', f"pano_{p['id']}.jpg"); t0 = time.time(); bpy.ops.render.render(write_still=True)
    print('pano', p['id'], round(time.time() - t0, 1), 's', flush=True)
