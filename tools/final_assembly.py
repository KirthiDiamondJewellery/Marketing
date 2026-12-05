#!/usr/bin/env python3
"""W, final assembly (orchestrator 03:39): video segments + GLB groups from the worker branches.

  python3 tools/final_assembly.py video [--partial]   gather seg_kNN.mp4 + frames.json from origin/apartment-13c-render-kNN into
                                                      ~/w/final/segs, check blend sha / contiguous 0..2262, concat (walk_v8 concat)
  python3 tools/final_assembly.py glb [--apply]       gather model3d/site-glb/<grp>/ from origin/apartment-13c-glb-g*, merge the
                                                      manifest_*.json rooms into model3d/site/manifest.json (replace by id; rooms no
                                                      group delivered, e.g. shell / west_balcony, keep their existing GLB)
No git writes here: committing / pushing is a separate step after the orchestrator's FINAL.
"""
import os, sys, json, subprocess, shutil

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLEND_SHA = '38cc567ba7495d03da90f76ce8e1aacfff7f2b6bbba7a69224ed6b6d7ea0dae0'
NFRAMES = 2262
W = os.path.expanduser('~/w/final')


def git(*a, binary=False):
    r = subprocess.run(['git', '-C', REPO] + list(a), capture_output=True, text=not binary)
    return r.stdout if r.returncode == 0 else None


def fetch():
    git('fetch', '-q', 'origin', '+refs/heads/apartment-13c-render-k*:refs/remotes/origin/apartment-13c-render-k*',
        '+refs/heads/apartment-13c-glb-g*:refs/remotes/origin/apartment-13c-glb-g*')


def video(partial):
    d = os.path.join(W, 'segs'); os.makedirs(d, exist_ok=True)
    metas, missing = [], []
    for k in range(24):
        b = f'origin/apartment-13c-render-k{k:02d}'; base = f'renders/v8-segments/seg_k{k:02d}'
        fj = git('show', f'{b}:{base}.frames.json')
        if fj is None: missing.append(k); continue
        m = json.loads(fj); mp4 = os.path.join(d, f'seg_k{k:02d}.mp4')
        data = git('show', f'{b}:{base}.mp4', binary=True)
        if not data: missing.append(k); continue
        open(mp4, 'wb').write(data); open(mp4[:-4] + '.frames.json', 'w').write(fj)
        n = subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets',
                            '-of', 'csv=p=0', mp4], capture_output=True, text=True).stdout.strip()
        m['mp4_frames'] = int(n or 0); metas.append(m)
    bad = []
    for m in metas:
        if m['blend_sha256'] != BLEND_SHA: bad.append(f"k{m['k']:02d} blend {m['blend_sha256'][:12]}")
        if m['frames'] != m['f1'] - m['f0'] or m['mp4_frames'] != m['frames']: bad.append(f"k{m['k']:02d} frames {m['frames']} / mp4 {m['mp4_frames']}")
        if not m.get('wb_plan'): bad.append(f"k{m['k']:02d} rendered without wb_plan")
    ms = sorted(metas, key=lambda m: m['f0']); cover = 0; gaps = []
    for m in ms:
        if m['f0'] != cover: gaps.append((cover, m['f0']))
        cover = m['f1']
    if cover != NFRAMES: gaps.append((cover, NFRAMES))
    print(f"[video] {len(metas)}/24 segments, missing {['k%02d' % k for k in missing]}, frame gaps {gaps}, problems {bad or 'none'}")
    if bad: sys.exit('[video] STOP: ' + '; '.join(bad))
    if missing or gaps:
        if not partial: sys.exit('[video] not complete; re-run when the last segments are pushed')
        # rehearsal: concat what we have (timing + playback check only)
        lst = os.path.join(d, 'partial.txt'); open(lst, 'w').write(''.join(f"file '{d}/seg_k{m['k']:02d}.mp4'\n" for m in ms))
        out = os.path.join(W, 'partial_12fps.mp4')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', out], check=True)
        print('[video] partial (stream copy, rehearsal only):', out); return
    for fps, env in (('12', {}),):          # 12 fps native (orchestrator 03:43: minterpolate smears pans)
        out = os.path.join(W, f'Walkthrough-v8_{fps}fps.mp4')
        subprocess.run([sys.executable, os.path.join(REPO, 'tools', 'walk_v8.py'), 'concat', d, out], env={**os.environ, **env}, check=True)
        print('[video] wrote', out)


def shrink_glb(path, max_px=2048, q=85):
    """downscale embedded atlases larger than max_px (UVs are normalised, so geometry is untouched); rebuilds the BIN chunk"""
    import struct, io
    from PIL import Image
    b = open(path, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + jl])
    bo = 20 + jl; bl = struct.unpack('<I', b[bo:bo + 4])[0]; binc = b[bo + 8:bo + 8 + bl]
    views = [binc[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']] for v in j['bufferViews']]
    changed = []
    for im in j.get('images', []):
        vi = im['bufferView']; I = Image.open(io.BytesIO(views[vi]))
        if max(I.size) <= max_px: continue
        f = max_px / max(I.size); J = I.convert('RGB').resize((round(I.width * f), round(I.height * f)), Image.LANCZOS)
        o = io.BytesIO(); J.save(o, 'JPEG', quality=q, optimize=True); views[vi] = o.getvalue(); im['mimeType'] = 'image/jpeg'
        changed.append(f'{I.size[0]}->{J.size[0]}px')
    if not changed: return []
    out = bytearray()
    for v, data in zip(j['bufferViews'], views):
        while len(out) % 4: out += b'\0'
        v['byteOffset'] = len(out); v['byteLength'] = len(data); out += data
    while len(out) % 4: out += b'\0'
    j['buffers'][0]['byteLength'] = len(out)
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    g = b'glTF' + struct.pack('<II', 2, 12 + 8 + len(js) + 8 + len(out)) + struct.pack('<I', len(js)) + b'JSON' + js + struct.pack('<I', len(out)) + b'BIN\0' + bytes(out)
    open(path, 'wb').write(g); return changed


def glb(apply):
    site = os.path.join(REPO, 'model3d', 'site'); man = json.load(open(os.path.join(site, 'manifest.json')))
    stage = os.path.join(W, 'glb'); shutil.rmtree(stage, ignore_errors=True); os.makedirs(stage)
    refs = sorted(x.strip() for x in (git('for-each-ref', '--format=%(refname:short)', 'refs/remotes/origin/') or '').split() if '/apartment-13c-glb-g' in x)
    got = {}
    for ref in refs:
        files = (git('ls-tree', '-r', '--name-only', ref, '--', 'model3d/site-glb/') or '').split()
        for mf in [f for f in files if os.path.basename(f).startswith('manifest_') and f.endswith('.json')]:
            grp = mf.split('/')[2]; gm = json.loads(git('show', f'{ref}:{mf}'))
            for r in gm['rooms']:
                src = f'model3d/site-glb/{grp}/{r["glb"]}'
                if src not in files: print(f'[glb] {ref} {grp}: {r["id"]} listed but {r["glb"]} missing -> skipped'); continue
                data = git('show', f'{ref}:{src}', binary=True); p = os.path.join(stage, grp, r['glb']); os.makedirs(os.path.dirname(p), exist_ok=True)
                open(p, 'wb').write(data)
                if data[:4] != b'glTF' or len(data) != r.get('bytes', len(data)): print(f'[glb] WARN {grp}/{r["glb"]}: magic {data[:4]!r} size {len(data)} vs manifest {r.get("bytes")}')
                if len(data) > 6e6:
                    ch = shrink_glb(p); r['bytes'] = os.path.getsize(p)
                    if ch:
                        r.setdefault('atlases', {}); r['atlases'] = {k: min(v, 2048) for k, v in r['atlases'].items()}
                        print(f"[glb] {grp}/{r['glb']}: {len(data) / 1e6:.2f} MB > 6 MB -> atlas {ch} -> {r['bytes'] / 1e6:.2f} MB")
                if r['id'] in got: print(f"[glb] {r['id']}: {got[r['id']][0]} superseded by {ref}:{grp}")
                got[r['id']] = (f'{ref}:{grp}', r, p, gm.get('ceilingY'))
    old = {r['id']: r for r in man['rooms']}
    rooms = []
    for rid in sorted(set(old) | set(got)):
        if rid in got:
            src, r, p, _ = got[rid]; rooms.append(r)
            print(f"[glb] {rid:22s} NEW  {src:40s} {os.path.getsize(p) / 1e6:5.2f} MB  (was {old[rid]['bytes'] / 1e6:.2f} MB)" if rid in old else
                  f"[glb] {rid:22s} NEW  {src:40s} {os.path.getsize(p) / 1e6:5.2f} MB  (no previous entry)")
        else:
            rooms.append(old[rid]); print(f"[glb] {rid:22s} KEEP existing {old[rid]['glb']} ({old[rid]['bytes'] / 1e6:.2f} MB)")
    big = [r['id'] for r in rooms if r.get('bytes', 0) > 6e6]
    print(f"[glb] {len(got)} rooms from groups, {len(rooms) - len(got)} kept; over 6 MB: {big or 'none'}")
    if apply:
        for rid, (_, r, p, _) in got.items(): shutil.copy2(p, os.path.join(site, r['glb']))
        man['rooms'] = rooms
        json.dump(man, open(os.path.join(site, 'manifest.json'), 'w'), indent=1)
        print('[glb] APPLIED to model3d/site (not committed)')


if __name__ == '__main__':
    fetch()
    mode = sys.argv[1]
    if mode == 'video': video('--partial' in sys.argv)
    elif mode == 'glb': glb('--apply' in sys.argv)
