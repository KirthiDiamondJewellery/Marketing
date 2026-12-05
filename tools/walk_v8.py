"""Walkthrough video of the integrated v8 apartment, on the existing camera path (scene/campath.py), split across sessions by frame range.

    python3.13 tools/walk_v8.py info                         # path length, duration, frame count at FPS
    python3.13 tools/walk_v8.py split N                      # N balanced contiguous frame ranges (one per session), as F0 F1 lines
    python3.13 tools/walk_v8.py pathcheck                    # camera clearance against tall furniture / curtains in the v8 blend
    python3.13 tools/walk_v8.py wbplan [views.json]                # per-frame WB/EV: room WB from the overview probes, 1 s blends -> OUT/wb_plan.json
    python3.13 tools/walk_v8.py frames2 F0 F1               # per-frame OIDN at SPP_DN (12), fixed SEED -> OUT/out/o_#####.png (no synth)
    python3.13 tools/walk_v8.py segment K N                  # WORKER: segment K (0-based) of N = frames2 + CRF 12 H.264 OUT/seg_kKK.mp4 + .frames.json
    python3.13 tools/walk_v8.py concat DIR [out.mp4]         # W: abutting seg_k*.mp4 from one blend -> the video (INTERP=1: minterpolate to 24 fps)
    python3.13 tools/walk_v8.py frames F0 F1 [STEP]          # walk3 frames (6 spp EXR, needs synth; foil artefacts on v8 plaster)
    python3.13 tools/walk_v8.py synth F0 F1                  # accumulate + OIDN + grade -> OUT/out/o_#####.png (needs RADIUS frames
                                                             #   either side of the range: give each session its range +- 6 frames)
    python3.13 tools/walk_v8.py assemble [mp4]               # OUT/out/o_*.png -> renders/v8/Walkthrough-v8.mp4 (24 fps, interpolated)

Runs the unchanged scene/walk3.py renderer (multilayer EXR: colour + depth + albedo + normal, few spp, no denoise) and scene/synth.py
(temporal accumulation, one OIDN pass) with v8 defaults; only the environment and the white balance differ:
  BLEND ~/w/out/v8.blend   OUT ~/w/walk8   FPS 12   RES 1280   SPP 6   CLAMP_IND 4   GUIDING 1
  DOORS6 0   (v6_doors' bedroom 1 / 2 furniture nudges target v5 pieces the nursery / rooms packages replaced; set 1 to apply anyway)
  WB 3500    (fallback camera WB; with OUT/wb_plan.json synth keyframes WB / EV per room segment with 1 s blends, STYLE.md @380a094)
Frames are deterministic per index (seed = frame), so sessions can render disjoint ranges of the same OUT layout and the EXRs are merged
by copying them into one directory before synth. Every session must use the SAME v8.blend (same build_log sha list).
"""
import os, sys, json, math, subprocess, runpy

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCENE = os.path.join(REPO, 'scene')
DEFAULTS = dict(BLEND=os.path.expanduser('~/w/out/v8.blend'), OUT=os.path.expanduser('~/w/walk8'), FPS='12', RES='1280', SPP='6',
                CLAMP_IND='4', GUIDING='1', DOORS6='0', WB='3500')
for k, v in DEFAULTS.items(): os.environ.setdefault(k, v)


def _campath():
    sys.path[:0] = [SCENE, os.path.join(SCENE, 'mods'), os.path.join(SCENE, 'tools')]
    import campath as cp
    return cp


def nframes():
    cp = _campath(); return int(math.floor(cp.DURATION * float(os.environ['FPS']))) + 1, cp


def run_script(path, argv, patch=None):
    for p in (os.path.join(SCENE, 'tools'), os.path.join(SCENE, 'mods')):
        if p not in sys.path: sys.path.insert(0, p)
    """execute a repo script as __main__ with argv, optionally with in-memory source patches (old, new) - the file is never edited"""
    src = open(path).read()
    for old, new in (patch or []):
        assert old in src, f'patch anchor not found in {path}: {old!r}'
        src = src.replace(old, new, 1)
    sys.argv = [path] + list(argv)
    g = {'__name__': '__main__', '__file__': path}
    exec(compile(src, path, 'exec'), g)


def main():
    a = sys.argv[1:] or ['info']; mode = a[0]
    if mode == 'info':
        nf, cp = nframes(); print(f"path {cp.LENGTH:.1f} m, {cp.DURATION:.1f} s, {nf} frames at {os.environ['FPS']} fps; env " +
                                  ' '.join(f'{k}={os.environ[k]}' for k in DEFAULTS))
    elif mode == 'split':
        n = int(a[1]); nf, _ = nframes(); b = [round(i * nf / n) for i in range(n + 1)]
        for i in range(n): print(b[i], b[i + 1])
    elif mode == 'pathcheck':
        run_script(os.path.join(SCENE, 'pathcheck2.py'), [])
    elif mode == 'wbplan':
        # RENDER GRADE (STYLE.md @380a094): WB keyframed per room segment, 1 s blend at room changes. Room WB / EV = the probe decision of
        # that room's overview (renders/v8-integration/views.json, tools/integration_render.py); a 1 s moving average makes each change a
        # linear 1 s blend centred on the doorway.
        nf, cp = nframes(); fps = float(os.environ['FPS'])
        views = json.load(open(a[1] if len(a) > 1 else os.path.join(REPO, 'renders', 'v8-integration', 'views.json')))
        rooms = [(v['room'], v['rect'], v['wb'], v.get('grade', {}).get('ev', 0.0)) for v in views.values() if 'rect' in v]
        cur = None; tgt = []; names = []
        for f in range(nf):
            loc, _ = cp.pose(f / fps)
            inside = [(abs((r[2] - r[0]) * (r[3] - r[1])), n, wb, ev) for n, r, wb, ev in rooms if r[0] <= loc.x <= r[2] and r[1] <= loc.y <= r[3]]
            if inside: cur = min(inside)[1:]
            k = cur or (None, 3500.0, 0.0); tgt.append((k[1], k[2])); names.append(k[0])
        h = int(round(fps / 2)); plan = {}
        for f in range(nf):
            w = tgt[max(0, f - h): min(nf, f + h + 1)]
            plan[f] = [round(sum(x[0] for x in w) / len(w), 1), round(sum(x[1] for x in w) / len(w), 3), names[f]]
        os.makedirs(os.environ['OUT'], exist_ok=True); pp = os.path.join(os.environ['OUT'], 'wb_plan.json'); json.dump(plan, open(pp, 'w'))
        seg = []; 
        for f in range(nf):
            if not seg or seg[-1][1] != names[f]: seg.append([f, names[f], tgt[f][0], tgt[f][1]])
        for f0, n, wb, ev in seg: print(f'frame {f0:5d}  {n}: {wb:.0f} K {ev:+.2f} EV')
        print('wrote', pp)
    elif mode == 'frames2':
        # build-7 test: 6 spp + temporal synth leaves crinkled-foil OIDN artefacts on the bump-mapped plaster / terrazzo; a per-frame
        # Cycles OIDN at SPP_DN (8) is clean (renders/v8-tests/walk_f252_ref_spp8.png) at ~1.2x the 6 spp cost. Same camera path, light
        # paths, glass and grade as walk3/synth; writes the display-referred PNG straight to OUT/out/o_#####.png (no synth pass needed).
        import bpy, time
        f0, f1 = int(a[1]), int(a[2]); fps = float(os.environ['FPS']); res = int(os.environ['RES']); spp = int(os.environ.get('SPP_DN', '12'))
        sys.path[:0] = [SCENE, os.path.join(SCENE, 'mods'), os.path.join(SCENE, 'tools')]
        bpy.ops.wm.open_mainfile(filepath=os.environ['BLEND'])
        import campath as cp, detglass
        sc = bpy.context.scene; cam = sc.camera; detglass.fix_scene_glass()
        ceil = bpy.data.objects.get('Ceilings')
        if ceil: ceil.hide_render = False
        c = sc.cycles; sc.render.engine = 'CYCLES'; c.device = 'CPU'; c.use_adaptive_sampling = False; c.samples = spp
        c.use_denoising = True
        try: c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'ACCURATE'
        except Exception as e: print('denoiser', e)
        B = int(os.environ.get('BOUNCES', 8)); c.max_bounces = B; c.diffuse_bounces = int(os.environ.get('DIFF', 4)); c.glossy_bounces = min(B, 4)
        c.transmission_bounces = B; c.transparent_max_bounces = max(B, 12); c.sample_clamp_indirect = float(os.environ['CLAMP_IND'])
        c.caustics_reflective = False; c.caustics_refractive = False; c.blur_glossy = 1.0; c.use_animated_seed = False
        SEED = int(os.environ.get('SEED', '0'))           # FIXED seed for every frame: the per-frame OIDN residual does not crawl (orchestrator 22:20)
        if os.environ.get('GUIDING', '1') == '1':
            try: c.use_guiding = True; c.use_surface_guiding = True; c.guiding_training_samples = 64
            except Exception as e: print('guiding', e)
        sc.render.use_persistent_data = True; sc.render.film_transparent = False; sc.render.use_motion_blur = False
        sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = res, res * 9 // 16, 100
        sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.color_depth = '8'
        vs = sc.view_settings; vs.use_white_balance = True; ev0 = vs.exposure
        pp = os.path.join(os.environ['OUT'], 'wb_plan.json'); plan = json.load(open(pp)) if os.path.exists(pp) else {}
        od = os.path.join(os.environ['OUT'], 'out'); os.makedirs(od, exist_ok=True)
        for f in range(f0, f1):
            path = os.path.join(od, f'o_{f:05d}.png')
            if os.path.exists(path): continue
            k = plan.get(str(f)); vs.white_balance_temperature = k[0] if k else float(os.environ['WB']); vs.exposure = ev0 + (k[1] if k else 0.0)
            cp.apply(cam, f / fps); c.seed = SEED; sc.render.filepath = path[:-4] + '.part.png'; t = time.time()
            bpy.ops.render.render(write_still=True); os.replace(path[:-4] + '.part.png', path)
            print(f'rendered {os.path.basename(path)} t={f / fps:.3f}s spp={spp} wb={vs.white_balance_temperature:.0f} in {time.time() - t:.1f}s', flush=True)
    elif mode == 'segment':
        # worker deliverable: segment k of N (0-based) = frames2 over its range, then a CRF 12 H.264 segment + frames.json
        k, n = int(a[1]), int(a[2]); nf, _ = nframes(); b = [round(i * nf / n) for i in range(n + 1)]; f0, f1 = b[k], b[k + 1]
        if '--frames-only' not in a:
            r = subprocess.run([sys.executable, os.path.abspath(__file__), 'frames2', str(f0), str(f1)], env=os.environ)
            if r.returncode: sys.exit(r.returncode)
        od = os.path.join(os.environ['OUT'], 'out'); have = [f for f in range(f0, f1) if os.path.exists(os.path.join(od, f'o_{f:05d}.png'))]
        if len(have) != f1 - f0: sys.exit(f'segment {k}: {f1 - f0 - len(have)} frames missing in {od}; re-run frames2 {f0} {f1}')
        seg = os.path.join(os.environ['OUT'], f'seg_k{k:02d}.mp4'); fps = os.environ['FPS']
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', fps, '-start_number', str(f0), '-i', os.path.join(od, 'o_%05d.png'),
                        '-frames:v', str(f1 - f0), '-c:v', 'libx264', '-preset', 'slow', '-crf', '12', '-pix_fmt', 'yuv420p', seg], check=True)
        meta = dict(k=k, n=n, f0=f0, f1=f1, frames=f1 - f0, fps=float(fps), spp=int(os.environ.get('SPP_DN', '12')), seed=int(os.environ.get('SEED', '0')),
                    blend=os.environ['BLEND'], blend_sha256=subprocess.run(['sha256sum', os.environ['BLEND']], capture_output=True, text=True).stdout.split()[0],
                    wb_plan=os.path.exists(os.path.join(os.environ['OUT'], 'wb_plan.json')))
        json.dump(meta, open(os.path.join(os.environ['OUT'], f'seg_k{k:02d}.frames.json'), 'w'), indent=1)
        print('wrote', seg, meta)
    elif mode == 'concat':
        # W: segments seg_kNN.mp4 (from the worker branches) in order -> one video; INTERP=1 adds minterpolate 12 -> 24 fps
        d = a[1]; segs = sorted(f for f in os.listdir(d) if f.startswith('seg_k') and f.endswith('.mp4'))
        metas = [json.load(open(os.path.join(d, x[:-4] + '.frames.json'))) for x in segs]
        assert [m['k'] for m in metas] == list(range(len(metas))), f'segments missing: have {[m["k"] for m in metas]}'
        assert all(metas[i]['f1'] == metas[i + 1]['f0'] for i in range(len(metas) - 1)), 'frame ranges do not abut'
        assert len({m['blend_sha256'] for m in metas}) == 1, 'segments rendered from different v8.blend files'
        lst = os.path.join(d, 'concat.txt'); open(lst, 'w').write(''.join(f"file '{os.path.join(d, x)}'\n" for x in segs))
        out = a[2] if len(a) > 2 else os.path.join(REPO, 'renders', 'v8', 'Walkthrough-v8.mp4'); os.makedirs(os.path.dirname(out), exist_ok=True)
        vf = ['-vf', 'minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,format=yuv420p'] if os.environ.get('INTERP') == '1' else []
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst] + vf +
                       ['-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], check=True)
        print('wrote', out, f'{sum(m["frames"] for m in metas)} frames from {len(segs)} segments')
    elif mode == 'frames':
        os.makedirs(os.environ['OUT'], exist_ok=True)
        run_script(os.path.join(SCENE, 'walk3.py'), ['frames'] + a[1:],
                   patch=[("'blend': blend}", "'blend': blend, 'white_balance': float(E('WB', 3500))}")])
    elif mode == 'synth':
        run_script(os.path.join(SCENE, 'synth.py'), [os.environ['OUT']] + a[1:3],
                   patch=[("vs.exposure = float(E('EXP', meta.get('exposure', 0.0)))",
                           "vs.exposure = float(E('EXP', meta.get('exposure', 0.0)))\n"
                           "vs.use_white_balance = True; vs.white_balance_temperature = float(E('WB', meta.get('white_balance', 3500)))\n"
                           "print('grade: white balance', vs.white_balance_temperature, 'K', flush=True)\n"
                           "_WBP = json.load(open(os.path.join(D, 'wb_plan.json'))) if os.path.exists(os.path.join(D, 'wb_plan.json')) else None\n"
                           "_EV0 = vs.exposure\n"
                           "print('grade: per-frame WB plan', 'ON' if _WBP else 'OFF (constant WB)', flush=True)"),
                          ("    scene.render.filepath = path[:-4] + '.part'; bpy.ops.render.render(write_still=True)",
                           "    if _WBP:\n"
                           "        _k = _WBP.get(str(int(os.path.basename(path)[2:7])))\n"
                           "        if _k: vs.white_balance_temperature = _k[0]; vs.exposure = _EV0 + _k[1]\n"
                           "    scene.render.filepath = path[:-4] + '.part'; bpy.ops.render.render(write_still=True)")])
    elif mode == 'assemble':
        out = a[1] if len(a) > 1 else os.path.join(REPO, 'renders', 'v8', 'Walkthrough-v8.mp4'); os.makedirs(os.path.dirname(out), exist_ok=True)
        d = os.path.join(os.environ['OUT'], 'out'); n = len([f for f in os.listdir(d) if f.startswith('o_') and f.endswith('.png')])
        fps = float(os.environ['FPS']); dur = n / fps
        vf = (f"minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,fade=t=in:st=0:d=0.8,"
              f"fade=t=out:st={dur - 1.0:.3f}:d=1.0,format=yuv420p") if fps < 24 else f'fade=t=in:st=0:d=0.8,fade=t=out:st={dur - 1.0:.3f}:d=1.0,format=yuv420p'
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', os.path.join(d, 'o_%05d.png'), '-vf', vf,
                        '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-movflags', '+faststart', out], check=True)
        print('wrote', out, f'({n} frames, {dur:.1f} s)')
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
