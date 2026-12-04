"""render deck preview stills: python3 v7/deck_previews.py <blend> <outdir> [spp=48] [res=1280x800] [names...]"""
import bpy, sys, os, math
from mathutils import Vector
blend, outdir = sys.argv[1], sys.argv[2]
spp = int(sys.argv[3]) if len(sys.argv) > 3 else 48
rx, ry = (int(v) for v in (sys.argv[4] if len(sys.argv) > 4 else '1280x800').split('x'))
only = sys.argv[5:]
VIEWS = {   # name: (eye, target, lens)  - eye 1.45-1.6 m, 24-28 mm, level-ish
    'deck_from_living': ((3.45, 2.05, 1.50), (3.45, -4.5, 1.10), 24),
    'deck_outward': ((3.55, -0.85, 1.55), (3.60, -6.5, 1.10), 24),
    'deck_bar': ((4.95, -3.35, 1.50), (5.30, -1.00, 1.15), 28),
    'deck_bar_dusk': ((4.95, -3.35, 1.50), (5.30, -1.00, 1.15), 28),
    'deck_bar_seat': ((5.10, -2.60, 1.50), (12.0, -3.0, 1.05), 24),
    'river_from_railing': ((5.2, -5.30, 1.60), (7.0, -12.0, 1.05), 24),
    'master_window': ((-2.2, -6.0, 1.50), (2.6, -12.5, 1.10), 24),
    'bed1_window': ((-4.4, 1.56, 1.50), (-12.0, 1.4, 1.30), 24),
}
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene; c = sc.cycles
c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.03; c.use_denoising = True
try: c.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = rx, ry, 100
sc.render.threads_mode = 'FIXED'; sc.render.threads = 4
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
vs = sc.view_settings                                   # house grade (STYLE.md): lamps 2700 K, camera white balance 3500 K
try: vs.use_white_balance = True; vs.white_balance_temperature = 3500.0
except Exception as e: print('white balance not set:', e)
cd = bpy.data.cameras.new('deck_prev'); cam = bpy.data.objects.new('deck_prev', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.clip_start = 0.05; cd.clip_end = 500
os.makedirs(outdir, exist_ok=True)
def dusk(on, _keep={}):
    """blue-hour: sky at ~5 %, no sun, +1.3 EV, so the 2700 K sconces / hidden shelf LEDs / cooler read"""
    nt = sc.world.node_tree; sun = bpy.data.objects.get('Sun golden')
    if on:
        _keep['bg'] = [(n, n.inputs['Strength'].default_value) for n in nt.nodes if n.type == 'BACKGROUND']
        for n, v in _keep['bg']: n.inputs['Strength'].default_value = v * 0.05
        if sun: _keep['sun'] = sun.data.energy; sun.data.energy = 0.0
        _keep['ev'] = sc.view_settings.exposure; sc.view_settings.exposure += 1.3
    elif _keep:
        for n, v in _keep['bg']: n.inputs['Strength'].default_value = v
        if sun and 'sun' in _keep: sun.data.energy = _keep['sun']
        sc.view_settings.exposure = _keep['ev']; _keep.clear()
for name, (eye, tgt, lens) in VIEWS.items():
    if only and name not in only: continue
    dusk(name.endswith('_dusk'))
    cd.lens = lens; cam.location = eye; cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(outdir, name + '.jpg'); bpy.ops.render.render(write_still=True); print('wrote', sc.render.filepath, flush=True)
