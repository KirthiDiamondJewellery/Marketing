"""walk-pose check stills: BLEND=out/v4.blend TAG=q5 SPP=32 RES=960 python3 qa_stills.py T [T ...] -> shots/<TAG>_<ms>.jpg"""
import bpy, sys, os, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'mods')]
E = os.environ.get
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, E('BLEND', 'out/v4.blend')))
if os.environ.get('DOORS6', '1') == '1':                   # v6: open the Bathroom 1 door + bed 1/bed 2 furniture nudges (mods/v6_doors.py)
    sys.path.insert(0, os.path.join(HERE, 'mods')); import v6_doors; v6_doors.apply()
import campath as cp, detglass
detglass.fix_scene_glass()
sc = bpy.context.scene; c = sc.cycles; sc.render.engine = 'CYCLES'
c.samples = int(E('SPP', 32)); c.use_adaptive_sampling = False; c.use_denoising = True; c.max_bounces = 8; c.diffuse_bounces = 4; c.glossy_bounces = 3; c.transmission_bounces = 6; c.transparent_max_bounces = 16
c.sample_clamp_indirect = 4.0
try: c.use_guiding = True; c.use_surface_guiding = True
except Exception: pass
sc.render.use_persistent_data = True; W = int(E('RES', 960)); sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, W * 9 // 16, 100
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
cam = sc.camera; os.makedirs(os.path.join(HERE, 'shots'), exist_ok=True)
for a in sys.argv[1:]:
    t = float(a); cp.apply(cam, t); t0 = time.time()
    sc.render.filepath = os.path.join(HERE, 'shots', f"{E('TAG', 'q5')}_{round(t * 1000):06d}.jpg"); bpy.ops.render.render(write_still=True)
    print('still', a, round(time.time() - t0, 1), 's', flush=True)
