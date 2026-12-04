"""Final frames of the walkthrough: temporal accumulation (synth_core) -> OIDN denoise (Blender compositor) -> view transform -> image.
   python3 synth.py DIR F0 F1          frames [F0, F1) of <DIR>/f_#####.exr  ->  <DIR>/out/o_#####.<ext>   (existing files are skipped)
env: RADIUS (6) SIGMA (3.5) FPS (from meta.json) EXT (png|jpg) OUTSUB (out) EXP (exposure stops, default from meta) LOOK VIEW
     DENOISE (1) SHARPEN (0.0 = off; e.g. 0.35) WAIT (0; 1 = wait for missing future frames, for running alongside the renderer)"""
import bpy, sys, os, math, time, json, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import synth_core as sc
E = os.environ.get
D = sys.argv[1]; D = D if os.path.isabs(D) else os.path.join(HERE, D); F0, F1 = int(sys.argv[2]), int(sys.argv[3])
meta = json.load(open(os.path.join(D, 'meta.json'))); FPS = float(E('FPS', meta['fps'])); W, H = meta['res']; NF = meta['nf']
RADIUS = int(E('RADIUS', 6)); SIGMA = float(E('SIGMA', 3.5)); EXT = E('EXT', 'png'); OUT = os.path.join(D, E('OUTSUB', 'out')); os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); scene = bpy.context.scene
cam = bpy.data.objects.new('C', bpy.data.cameras.new('C')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = W, H, 100
scene.render.engine = 'CYCLES'; scene.cycles.samples = 1; scene.cycles.use_denoising = False
vs = scene.view_settings; vs.view_transform = E('VIEW', meta.get('view_transform', 'AgX'))
try: vs.look = E('LOOK', meta.get('look', 'None'))
except Exception as e: print('look', e)
vs.exposure = float(E('EXP', meta.get('exposure', 0.0)))
im = scene.render.image_settings; im.file_format = 'PNG' if EXT == 'png' else 'JPEG'; im.color_mode = 'RGB'
if EXT == 'png': im.color_depth = '8'; im.compression = 15
else: im.quality = 97
imgs = {}
for n in ('color', 'albedo', 'normal'):
    imgs[n] = bpy.data.images.new('syn_' + n, W, H, alpha=True, float_buffer=True)
    if n != 'color': imgs[n].colorspace_settings.name = 'Non-Color'
ng = bpy.data.node_groups.new('SynthComp', 'CompositorNodeTree'); scene.compositing_node_group = ng
ng.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
out = ng.nodes.new('NodeGroupOutput'); nodes = {}
for n in imgs: nodes[n] = ng.nodes.new('CompositorNodeImage'); nodes[n].image = imgs[n]
DENOISE = E('DENOISE', '1') == '1'
if DENOISE:
    dn = ng.nodes.new('CompositorNodeDenoise')
    for k, v in (('prefilter', 'ACCURATE'), ('quality', 'HIGH'), ('use_hdr', True)):
        try: setattr(dn, k, v)
        except Exception: pass
    for s in dn.inputs:
        try:
            if s.name == 'HDR': s.default_value = True
            if s.name == 'Prefilter': s.default_value = 'Accurate'
            if s.name == 'Quality': s.default_value = 'High'
        except Exception as e: print('denoise input', s.name, e)
    ng.links.new(nodes['color'].outputs[0], dn.inputs['Image']); ng.links.new(nodes['albedo'].outputs[0], dn.inputs['Albedo']); ng.links.new(nodes['normal'].outputs[0], dn.inputs['Normal'])
    ng.links.new(dn.outputs[0], out.inputs[0])
else: ng.links.new(nodes['color'].outputs[0], out.inputs[0])
scene.render.use_compositing = True; scene.render.use_sequencer = False
scene.render.compositor_device = 'CPU'; scene.render.compositor_precision = 'FULL'
try: scene.render.compositor_denoise_device = 'CPU'
except Exception as e: print('denoise device', e)
def put(img, a):
    rgba = np.ones((H, W, 4), np.float32); rgba[..., :3] = a; img.pixels.foreach_set(np.ascontiguousarray(rgba[::-1]).ravel()); img.update()
SHARP = float(E('SHARPEN', 0))
def finish(acc, path):
    col = acc['color']
    if SHARP > 0: col = np.maximum(col + SHARP * (col - cv2.GaussianBlur(col, (0, 0), 1.0)), 0)
    put(imgs['color'], col); put(imgs['albedo'], np.clip(acc['albedo'], 0, 1)); put(imgs['normal'], acc['normal'])
    scene.render.filepath = path[:-4] + '.part'; bpy.ops.render.render(write_still=True); os.replace(path[:-4] + '.part.' + EXT, path)
t00 = time.time(); n = 0
for f in range(F0, min(F1, NF)):
    path = os.path.join(OUT, f'o_{f:05d}.{EXT}')
    if os.path.exists(path): continue
    need = [g for g in range(max(0, f - RADIUS), min(NF - 1, f + RADIUS) + 1)]
    if E('WAIT', '0') == '1':
        while not all(os.path.exists(os.path.join(D, f'f_{g:05d}.exr')) for g in need): time.sleep(5)
    if not os.path.exists(os.path.join(D, f'f_{f:05d}.exr')): print('missing frame', f); continue
    t0 = time.time(); acc = sc.accumulate(D, f, FPS, radius=RADIUS, sigma=SIGMA, f_max=NF - 1); t1 = time.time(); finish(acc, path); n += 1
    print(f'frame {f}: accumulate {t1 - t0:.1f}s, denoise+write {time.time() - t1:.1f}s, mean samples x{float(acc["count"].mean()):.1f}', flush=True)
print(f'done {n} frames in {time.time() - t00:.0f}s', flush=True)
