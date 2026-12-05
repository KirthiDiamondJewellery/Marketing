#!/usr/bin/env python3.13
"""W (integrator, one-room-per-worker rebake): merge a worker's delivered room GLB(s) into model3d/site.
  python3.13 tools/glb_merge_room.py <commit-or-branch> [expected_sha_prefix ...]
Reads renders/glb_<tag>.json + model3d/site/room_*.glb from that commit (fetched by sha if needed), checks the blend sha the json
records (if any) against the accepted prefixes (default bcbc4e72, 1535c4fe), shrinks > 6 MB GLBs (furn atlas 2048), checks the glTF
header, copies the GLB and updates that room's manifest entry (bytes / tris / atlases / kinds / bbox when given; other keys kept)."""
import os, sys, json, subprocess, struct, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from final_assembly import shrink_glb
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SITE = os.path.join(REPO, 'model3d', 'site')
def git(*a, b=False):
    r = subprocess.run(['git', '-C', REPO] + list(a), capture_output=True, text=not b); return r.stdout if r.returncode == 0 else None
ref = sys.argv[1]; ok_sha = sys.argv[2:] or ['bcbc4e72', '1535c4fe']
if git('cat-file', '-t', ref) is None:
    git('fetch', '-q', 'origin', ref) if len(ref) >= 7 else None
    if git('cat-file', '-t', ref) is None: git('fetch', '-q', 'origin', f'+refs/heads/{ref}:refs/remotes/origin/{ref}'); ref = f'origin/{ref}'
files = (git('ls-tree', '-r', '--name-only', ref) or '').split()
metas = [f for f in files if f.startswith('renders/glb_') and f.endswith('.json')]
glbs = [f for f in files if f.startswith('model3d/site/room_') and f.endswith('.glb')]
meta = {}
for m in metas:
    try: meta.update({m: json.loads(git('show', f'{ref}:{m}'))})
    except Exception: pass
txt = json.dumps(meta)
shas = [s for s in ok_sha if s in txt]
print(f'[merge] {ref}: metas {metas}, accepted blend sha in meta: {shas or "NONE FOUND"}')
man = json.load(open(os.path.join(SITE, 'manifest.json'))); ids = [r['id'] for r in man['rooms']]
want = None
for m in meta.values():          # rooms the worker says it baked
    rs = m.get('rooms') if isinstance(m, dict) else m
    if isinstance(rs, list): want = (want or set()) | {r['id'] if isinstance(r, dict) else r for r in rs}
    elif isinstance(rs, dict): want = (want or set()) | set(rs)
for g in glbs:
    rid = os.path.basename(g)[5:-4]
    if want is not None and rid not in want: continue
    if os.environ.get('ONLY_ROOMS') and rid not in os.environ['ONLY_ROOMS'].split(','): continue   # worker branches may carry older deliveries
    # only take GLBs this commit changed vs the site we have (workers' branches carry the whole site)
    data = git('show', f'{ref}:{g}', b=True); cur = os.path.join(SITE, os.path.basename(g))
    if os.path.exists(cur) and open(cur, 'rb').read() == data: continue
    tmp = os.path.join(tempfile.mkdtemp(), os.path.basename(g)); open(tmp, 'wb').write(data)
    _above = float(os.environ.get('SHRINK_ABOVE', '6e6')); _px = int(os.environ.get('SHRINK_PX', '2048'))
    ch = shrink_glb(tmp, max_px=_px) if len(data) > _above else []     # e.g. SHRINK_ABOVE=5e6 SHRINK_PX=1792 for the 5.0-5.5 MB rooms
    b = open(tmp, 'rb').read()
    assert b[:4] == b'glTF' and struct.unpack('<I', b[8:12])[0] == len(b), f'bad glTF header {g}'
    open(cur, 'wb').write(b)
    ent = None
    for m in meta.values():
        rs = m.get('rooms') if isinstance(m, dict) else m
        if isinstance(rs, list): ent = next((r for r in rs if isinstance(r, dict) and r.get('id') == rid), ent)
        elif isinstance(rs, dict) and rid in rs: ent = dict(id=rid, **rs[rid]) if isinstance(rs[rid], dict) else ent
    e = man['rooms'][ids.index(rid)] if rid in ids else dict(id=rid, name=rid.replace('_', ' ').title(), glb=os.path.basename(g))
    for k in ('tris', 'kinds', 'bbox', 'atlases'):
        if ent and ent.get(k) is not None: e[k] = ent[k]
    try:                                  # atlases as actually embedded (workers may deliver pre-shrunk GLBs with pre-shrink json)
        import io
        from PIL import Image
        jl = struct.unpack('<I', b[12:16])[0]; jj = json.loads(b[20:20 + jl]); bo = 20 + jl + 8
        e['atlases'] = {im['name'].rsplit('_', 1)[-1]: Image.open(io.BytesIO(b[bo + jj['bufferViews'][im['bufferView']].get('byteOffset', 0):
                        bo + jj['bufferViews'][im['bufferView']].get('byteOffset', 0) + jj['bufferViews'][im['bufferView']]['byteLength']])).size[0]
                        for im in jj.get('images', [])}
    except Exception as ex: print('[merge] atlas read failed', ex)
    e['bytes'] = len(b)
    if rid not in ids: man['rooms'].append(e); ids.append(rid)
    print(f"[merge] {rid}: {len(data) / 1e6:.2f} MB{' -> shrunk ' + str(ch) + ' ' + format(len(b) / 1e6, '.2f') + ' MB' if ch else ''}, tris {e.get('tris')}")
json.dump(man, open(os.path.join(SITE, 'manifest.json'), 'w'), indent=1)
bad = []
for r in man['rooms']:
    f = os.path.join(SITE, r['glb']); h = open(f, 'rb').read(12)
    if not (h[:4] == b'glTF' and struct.unpack('<I', h[8:12])[0] == os.path.getsize(f) == r['bytes']): bad.append(r['id'])
print('[merge] header check:', 'OK' if not bad else f'MISMATCH {bad}', f'({len(man["rooms"])} rooms)')
