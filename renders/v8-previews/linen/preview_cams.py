import bpy, sys, math, os, time, json
from mathutils import Vector
args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
blend, outdir = args[0], args[1]; only = args[2].split(',') if len(args) > 2 else None
spp = int(os.environ.get('SPP', '64'))
CAMS = {   # name: (position, look-at xy, lens mm, shift_y, shift_x) -- level cameras, verticals straight
 'a_from_family':   ((-2.25, -1.15, 1.45), (-5.0, -1.10), 24, -0.141, -0.06),
 'b_oblique':       ((-3.60, -1.84, 1.50), (-5.25, -0.95), 24, 0.03, -0.15),
 'c_linen_ajar':    ((-3.65, -1.85, 1.40), (-5.00, -1.00), 26, -0.34, -0.15),
 'd_library_up':    ((-3.55, -0.50, 1.55), (-5.20, -1.10), 22, 0.31, 0.0),
 'e_low':           ((-3.66, -0.92, 1.00), (-4.95, -1.92), 26, -0.30, 0.0),
}
if 'CAMS_JSON' in os.environ: CAMS = {k: tuple(tuple(x) if isinstance(x, list) else x for x in v) for k, v in json.loads(os.environ['CAMS_JSON']).items()}
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene; r = sc.render
r.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = spp
sc.cycles.use_denoising = True
try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception as e: print('denoiser', e)
r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 800, int(os.environ.get('PCT', '100'))
r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 90
r.use_motion_blur = False
sc.view_settings.use_white_balance = True
WBS = [int(x) for x in os.environ.get('WBS', '3000,3250,3500,3800,4200,5000').split(',')]   # STYLE ladder c3ca23e: every step saved
EVS = [float(x) for x in os.environ.get('EVS', '0,0.25,0.5').split(',')]   # exposure offsets saved per step (grade only)
EV0 = sc.view_settings.exposure
print('tint', sc.view_settings.white_balance_tint)
if 'TINT' in os.environ: sc.view_settings.white_balance_tint = float(os.environ['TINT'])
print('view', sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure, 'threads', r.threads_mode)
os.makedirs(outdir, exist_ok=True)
# preview-only: the diningwall package replaces the dining palm wallpaper with teal limewash (STYLE.md); mirror that here
_pm = bpy.data.materials.get('Wallpaper palm_dark')
if _pm and _pm.node_tree:
    _nt = _pm.node_tree; _out = next(n for n in _nt.nodes if n.type == 'OUTPUT_MATERIAL'); _b = _nt.nodes.new('ShaderNodeBsdfPrincipled')
    _b.inputs['Base Color'].default_value = (0.0052, 0.159, 0.175, 1); _b.inputs['Roughness'].default_value = 0.9
    _nt.links.new(_b.outputs[0], _out.inputs['Surface'])
cd = bpy.data.cameras.new('qcam'); co = bpy.data.objects.new('qcam', cd); sc.collection.objects.link(co)
cd.sensor_width = 36; cd.clip_start = 0.05
for n, (p, t, lens, sh, shx) in CAMS.items():
    if only and n not in only: continue
    co.location = p; dx, dy = t[0] - p[0], t[1] - p[1]
    co.rotation_euler = (math.pi / 2, 0, math.atan2(-dx, dy)); cd.lens = lens; cd.shift_x = shx; cd.shift_y = sh
    for o_ in bpy.data.objects:
        if o_.parent and o_.parent.name == 'Family Lounge – Plant #136': o_.hide_render = (n == 'a_from_family')
    sc.camera = co; t0 = time.time()
    bpy.ops.render.render(write_still=False); print('rendered', n, round(time.time() - t0), 's', flush=True)
    for wb in WBS:      # one render, saved at every ladder step and exposure offset (grade only)
        for ev in EVS:
            sc.view_settings.white_balance_temperature = wb; sc.view_settings.exposure = EV0 + ev
            d_ = os.path.join(outdir, 'wb%d' % wb + ('' if ev == 0 else '_ev%+.2f' % ev)); os.makedirs(d_, exist_ok=True)
            bpy.data.images['Render Result'].save_render(os.path.join(d_, n + '.jpg'), scene=sc)
    sc.view_settings.exposure = EV0
