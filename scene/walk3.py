"""Frame renderer for the Apartment 13C walkthrough (v3).
Every output frame is path-traced at a few samples WITHOUT denoising and written as a multilayer EXR holding linear colour,
depth, denoising albedo and denoising normal. synth.py then accumulates each frame with its reprojected neighbours (the scene is
static, so the reprojection is exact), denoises the accumulated image once and tone-maps it. Compared with rendering fewer
denoised frames and interpolating, this spends every sample on the final video and is temporally stable.
   python3 walk3.py info
   python3 walk3.py frames F0 F1 [STEP]     frame indices [F0,F1), time of frame f = f / FPS; existing files are skipped
   python3 walk3.py ref T [T ...]           converged reference stills at times T (SPP_REF samples, denoised) -> <OUT>/ref_<ms>.exr
env: BLEND (out/v3.blend), OUT (walk3), FPS (24), RES (1280), SPP (5), SPP_REF (256), BOUNCES (8), DIFF (4), CLAMP_IND (10), CLAMP_DIR (0)"""
import bpy, sys, os, math, time, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
E = os.environ.get
blend = E('BLEND', 'out/v3.blend'); blend = blend if os.path.isabs(blend) else os.path.join(HERE, blend)
OUT = E('OUT', 'walk3'); OUT = OUT if os.path.isabs(OUT) else os.path.join(HERE, OUT); os.makedirs(OUT, exist_ok=True)
FPS = float(E('FPS', 24)); RES = int(E('RES', 1280)); SPP = int(E('SPP', 5))
import campath as cp
NF = int(math.floor(cp.DURATION * FPS)) + 1
mode = sys.argv[1] if len(sys.argv) > 1 else 'info'
if mode == 'info': print(f'path {cp.LENGTH:.1f} m, {cp.DURATION:.1f} s, {NF} frames at {FPS:g} fps'); sys.exit()
bpy.ops.wm.open_mainfile(filepath=blend); scene = bpy.context.scene; cam = scene.camera
if os.environ.get('DOORS6', '1') == '1':                   # v6: open the Bathroom 1 door + bed 1/bed 2 furniture nudges (mods/v6_doors.py)
    sys.path.insert(0, os.path.join(HERE, 'mods')); import v6_doors; v6_doors.apply()
ceil = bpy.data.objects.get('Ceilings')
if ceil: ceil.hide_render = False
scene.render.engine = 'CYCLES'; c = scene.cycles
c.use_adaptive_sampling = False; c.use_denoising = False
B = int(E('BOUNCES', 8)); c.max_bounces = B; c.diffuse_bounces = int(E('DIFF', 4)); c.glossy_bounces = min(B, 4); c.transmission_bounces = B; c.transparent_max_bounces = max(B, 12); c.volume_bounces = 0
c.sample_clamp_indirect = float(E('CLAMP_IND', 10)); c.sample_clamp_direct = float(E('CLAMP_DIR', 0)); c.caustics_reflective = False; c.caustics_refractive = False; c.blur_glossy = 1.0
if E('GUIDING', '1') == '1':
    try:
        c.use_guiding = True; c.use_surface_guiding = True; c.use_volume_guiding = False; c.guiding_training_samples = int(E('GTRAIN', 64)); c.use_guiding_direct_light = True; c.use_guiding_mis_weights = True
    except Exception as e: print('guiding', e)
c.use_animated_seed = False; scene.render.use_persistent_data = True; scene.render.threads_mode = 'AUTO'
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = RES, RES * 9 // 16, 100
scene.render.film_transparent = False; scene.render.use_motion_blur = False
vl = scene.view_layers[0]; vl.use_pass_z = True; vl.use_pass_combined = True; vl.cycles.denoising_store_passes = True
vl.use_pass_diffuse_direct = True; vl.use_pass_diffuse_indirect = True; vl.use_pass_diffuse_color = True
vl.pass_alpha_threshold = 0.2                           # semi-transparent surfaces (sheers) write depth; see detglass.py
import detglass
g = detglass.fix_scene_glass()
if g: print('window glass made deterministic:', g, flush=True)
im = scene.render.image_settings
try: im.media_type = 'MULTI_LAYER_IMAGE'
except Exception: pass
im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = E('DEPTH', '16'); im.exr_codec = E('CODEC', 'ZIP')
if E('CODEC', 'ZIP').startswith('DWA'): im.quality = int(E('DWAQ', 97))
scene.render.use_file_extension = True; scene.render.use_compositing = False; scene.render.use_sequencer = False
json.dump({'fps': FPS, 'res': [RES, RES * 9 // 16], 'spp': SPP, 'lens': cp.LENS, 'sensor_w': cp.SENSOR_W, 'duration': cp.DURATION, 'nf': NF,
           'view_transform': scene.view_settings.view_transform, 'look': scene.view_settings.look, 'exposure': scene.view_settings.exposure, 'blend': blend}, open(os.path.join(OUT, 'meta.json'), 'w'))
def render(t, path, seed, spp, denoise=False):
    if os.path.exists(path): return
    cp.apply(cam, t); c.seed = seed; c.samples = spp; c.use_denoising = denoise
    if denoise:
        try: c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'ACCURATE'
        except Exception as e: print('denoiser', e)
    tmp = path[:-4] + '.part'; scene.render.filepath = tmp; t0 = time.time(); bpy.ops.render.render(write_still=True)
    os.replace(tmp + '.exr', path)                      # atomic: synth.py never sees a half-written frame
    print(f'rendered {os.path.basename(path)} t={t:.3f}s spp={spp} in {time.time() - t0:.1f}s', flush=True)
if mode == 'frames':
    f0, f1 = int(sys.argv[2]), min(NF, int(sys.argv[3])); step = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    for f in range(f0, f1, step): render(f / FPS, os.path.join(OUT, f'f_{f:05d}.exr'), f, SPP)
elif mode == 'ref':
    for a in sys.argv[2:]: t = float(a); render(t, os.path.join(OUT, f'ref_{round(t * 1000):06d}.exr'), 7919, int(E('SPP_REF', 256)), denoise=True)
print('done', flush=True)
