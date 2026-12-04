"""Walkthrough video of the integrated v8 apartment, on the existing camera path (scene/campath.py), split across sessions by frame range.

    python3.13 tools/walk_v8.py info                         # path length, duration, frame count at FPS
    python3.13 tools/walk_v8.py split N                      # N balanced contiguous frame ranges (one per session), as F0 F1 lines
    python3.13 tools/walk_v8.py pathcheck                    # camera clearance against tall furniture / curtains in the v8 blend
    python3.13 tools/walk_v8.py frames F0 F1 [STEP]          # render frames [F0, F1) -> OUT/f_#####.exr (existing frames skipped)
    python3.13 tools/walk_v8.py synth F0 F1                  # accumulate + OIDN + grade -> OUT/out/o_#####.png (needs RADIUS frames
                                                             #   either side of the range: give each session its range +- 6 frames)
    python3.13 tools/walk_v8.py assemble [mp4]               # OUT/out/o_*.png -> renders/v8/Walkthrough-v8.mp4 (24 fps, interpolated)

Runs the unchanged scene/walk3.py renderer (multilayer EXR: colour + depth + albedo + normal, few spp, no denoise) and scene/synth.py
(temporal accumulation, one OIDN pass) with v8 defaults; only the environment and the white balance differ:
  BLEND ~/w/out/v8.blend   OUT ~/w/walk8   FPS 12   RES 1280   SPP 6   CLAMP_IND 4   GUIDING 1
  DOORS6 0   (v6_doors' bedroom 1 / 2 furniture nudges target v5 pieces the nursery / rooms packages replaced; set 1 to apply anyway)
  WB 3500    (RENDER GRADE: camera white balance for the lamp-lit walkthrough; written to meta.json and applied in synth)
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
    elif mode == 'frames':
        os.makedirs(os.environ['OUT'], exist_ok=True)
        run_script(os.path.join(SCENE, 'walk3.py'), ['frames'] + a[1:],
                   patch=[("'blend': blend}", "'blend': blend, 'white_balance': float(E('WB', 3500))}")])
    elif mode == 'synth':
        run_script(os.path.join(SCENE, 'synth.py'), [os.environ['OUT']] + a[1:3],
                   patch=[("vs.exposure = float(E('EXP', meta.get('exposure', 0.0)))",
                           "vs.exposure = float(E('EXP', meta.get('exposure', 0.0)))\n"
                           "vs.use_white_balance = True; vs.white_balance_temperature = float(E('WB', meta.get('white_balance', 3500)))\n"
                           "print('grade: white balance', vs.white_balance_temperature, 'K', flush=True)")])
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
