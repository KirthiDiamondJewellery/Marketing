"""Build + render the A2 walk-in previews in ONE bpy session (one lock acquisition).

    flock audit/bpy.lock python3 v8/wardrobe/a2/run_a2.py build  [--spp 96] [cam ...]    # base -> (wallfix if needed) -> A2 -> test.blend -> renders
    flock audit/bpy.lock python3 v8/wardrobe/a2/run_a2.py rework [--spp 96] [cam ...]    # test.blend -> re-apply A2 (idempotent) -> test.blend -> renders
    flock audit/bpy.lock python3 v8/wardrobe/a2/run_a2.py render [--spp 96] [cam ...]    # test.blend -> renders only

Base: always out/v8_wallfix_test.blend (A2b; build fails if it is missing). The in-memory wall-fix path only runs if that blend lacks
the v8_wallfix_applied flag (its json log is redirected, the wall-fix test blend is never written here). Previews: v8/wardrobe/a2/previews/*.jpg, Cycles CPU 1280x800, OIDN, eye height 1.5 m, 24 mm,
verticals straight (pitch 0, lens shift for framing)."""
import bpy, sys, os, math, time, json, importlib
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(S, 'mods'))
OUT = os.path.join(HERE, 'previews'); TEST = os.path.join(HERE, 'test.blend')
WF_TEST = os.path.join(S, 'out', 'v8_wallfix_test.blend'); V5 = os.path.join(S, 'out', 'v5.blend')

#            location            aim (az deg or point)   lens  shift_y  pocket-out  drawer-out
def _az(loc, az, d=3.0): return (loc[0] + d * math.cos(math.radians(az)), loc[1] + d * math.sin(math.radians(az)), loc[2])
CAMS = {   # A2b (lights on top, runs on both sides, dressing alcove at W2, full-length mirror in the bedroom)
    '01_passage_to_dressing_W2': dict(loc=(-3.744, -5.76, 1.50), az=270.0, lens=24, shift=-0.04, pocket=0.0, drawer=0.0),
    '02_from_W2_looking_back':   dict(loc=(-3.42, -8.52, 1.50), az=95.0, lens=22, shift=0.02, pocket=0.0, drawer=0.0),
    '03_west_hanging_run':       dict(loc=(-3.30, -6.62, 1.50), az=236.0, lens=22, shift=-0.06, pocket=0.0, drawer=0.0),
    '04_east_shelf_run':         dict(loc=(-4.10, -6.62, 1.50), az=302.0, lens=22, shift=-0.08, pocket=0.0, drawer=0.0),
    '05_dressing_table_close':   dict(loc=(-3.35, -7.70, 1.40), az=248.0, lens=20, shift=-0.22, pocket=0.0, drawer=0.0),
    '06_bedroom_wide_bed_mirror': dict(loc=(0.70, -5.75, 1.50), az=213.0, lens=22, shift=-0.06, pocket=0.0, drawer=0.0),
    '07_bed_to_walkin_opening':  dict(loc=(-1.20, -8.30, 1.20), az=140.0, lens=24, shift=0.04, pocket=0.0, drawer=0.0),
}

def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    mode = args.pop(0); spp = 96
    if '--spp' in args: i = args.index('--spp'); spp = int(args[i + 1]); del args[i:i + 2]
    names = args or list(CAMS); t0 = time.time()
    import v8_master_walkin_a2 as A2
    if mode == 'build':
        src = WF_TEST                                                      # A2b: always the fixed wall-fix test blend
        if not os.path.exists(src): raise FileNotFoundError(src)
        print('RUN_A2 base', src, flush=True); bpy.ops.wm.open_mainfile(filepath=src)
        if not bpy.context.scene.get('v8_wallfix_applied'):
            import v8_wallfix as WF
            WF.LOGF = os.path.join(HERE, 'v8_wallfix_inmemory.json')       # never touch the wall-fix package's own log
            WF._master_clear = lambda: _safe_master_clear(WF)              # in-memory fix: the module reads removed objects (ReferenceError)
            WF.apply(); print('RUN_A2 wallfix applied in memory', round(time.time() - t0), flush=True)
        A2.apply(); bpy.ops.wm.save_as_mainfile(filepath=TEST, compress=False); print('RUN_A2 SAVED', TEST, round(time.time() - t0), flush=True)
    elif mode == 'rework':
        bpy.ops.wm.open_mainfile(filepath=TEST); A2.apply(); bpy.ops.wm.save_as_mainfile(filepath=TEST, compress=False); print('RUN_A2 SAVED', TEST, flush=True)
    else:
        bpy.ops.wm.open_mainfile(filepath=TEST)
    render(names, spp); print('RUN_A2 done', round(time.time() - t0), flush=True)

def _safe_master_clear(WF):
    """same as v8_wallfix._master_clear, iterating over NAMES so removed children are never touched"""
    n = 0; ROOM, WIN = WF.ROOM, WF.WIN; kill_prefix = [WIN + ' – ']
    kill = [f'{ROOM} – terracotta arch panel', f'{ROOM} – teak skirting', f'{ROOM} – chik blinds', f'{ROOM} – Bedside lamp W', f'{ROOM} – Bedside lamp E',
            f'{ROOM} – Bedside lamp W light', f'{ROOM} – Bedside lamp E light', f'{ROOM} – ceiling spot', f'{ROOM} – carving spot']
    for nm in [o.name for o in bpy.data.objects]:
        o = bpy.data.objects.get(nm)
        if o is None: continue
        if (any(nm.startswith(p) for p in kill_prefix) or nm in kill) and o.parent is None:
            n += WF._remove_family(o, 'master re-plan')
    for nm in [o.name for o in bpy.data.objects]:
        o = bpy.data.objects.get(nm)
        if o is not None and o.type == 'LIGHT' and (nm.startswith(WIN) or nm.startswith(f'{ROOM} – Bedside')):
            WF.LOG['removed'].append(nm + '  [master re-plan]'); bpy.data.objects.remove(o); n += 1
    WF.log('master: removed', n, 'v5 pieces')

def render(names, spp):
    sc = bpy.context.scene; r = sc.render
    r.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    try: sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.02
    except Exception: pass
    r.threads_mode = 'FIXED'; r.threads = 4
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 800, 100; r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 92
    cd = bpy.data.cameras.get('v8_walkin_a2 cam') or bpy.data.cameras.new('v8_walkin_a2 cam')
    cam = bpy.data.objects.get('v8_walkin_a2 cam') or bpy.data.objects.new('v8_walkin_a2 cam', cd)
    if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
    sc.camera = cam; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.clip_start = 0.05; cd.clip_end = 100
    leaf = bpy.data.objects.get('v8_walkin_a2 Master Walk-in – pocket door leaf')
    drw = bpy.data.objects.get('v8_walkin_a2 Master Walk-in – saree drawer (Bay 1)')
    y_leaf = leaf.location.y if leaf else None; x_drw = drw.location.x if drw else None
    os.makedirs(OUT, exist_ok=True)
    print('RUN_A2 view', sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure, 'film', sc.cycles.film_exposure if hasattr(sc.cycles, 'film_exposure') else None, flush=True)
    for n in names:
        v = CAMS[n]; t = time.time()
        if leaf: leaf.location.y = y_leaf + v['pocket']
        if drw: drw.location.x = x_drw + v['drawer']
        loc = Vector(v['loc']); tgt = Vector(_az(v['loc'], v['az']))
        cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); cd.lens = v['lens']; cd.shift_x = 0.0; cd.shift_y = v['shift']
        r.filepath = os.path.join(OUT, n + '.jpg'); bpy.ops.render.render(write_still=True)
        print('RENDERED', r.filepath, round(time.time() - t), 's', flush=True)
    if leaf: leaf.location.y = y_leaf
    if drw: drw.location.x = x_drw

if __name__ == '__main__':
    main()
