#!/usr/bin/env python3.13
"""W: install freshly baked GLBs from a bake site dir into model3d/site: shrink furn atlases > 2048 for rooms over 6 MB,
check glTF headers, copy, merge manifest entries by id (other rooms and keys untouched). No git commit."""
import sys, os, json, shutil, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from final_assembly import shrink_glb
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SITE = os.path.join(REPO, 'model3d', 'site')
src = sys.argv[1]; new = json.load(open(os.path.join(src, 'manifest.json')))['rooms']
man = json.load(open(os.path.join(SITE, 'manifest.json'))); ids = [r['id'] for r in man['rooms']]
for r in new:
    p = os.path.join(src, r['glb'])
    if not os.path.exists(p): continue
    if os.path.getsize(p) > 6e6:
        ch = shrink_glb(p); r['atlases'] = {k: min(v, 2048) for k, v in r.get('atlases', {}).items()} if ch else r.get('atlases')
    r['bytes'] = os.path.getsize(p); shutil.copy2(p, os.path.join(SITE, r['glb']))
    if r['id'] in ids: man['rooms'][ids.index(r['id'])] = r
    else: man['rooms'].append(r); ids.append(r['id'])
    print(f"installed {r['id']}: {r['bytes'] / 1e6:.2f} MB, {r.get('tris')} tris, atlases {r.get('atlases')}")
json.dump(man, open(os.path.join(SITE, 'manifest.json'), 'w'), indent=1)
bad = []
for r in man['rooms']:
    f = os.path.join(SITE, r['glb']); b = open(f, 'rb').read(12)
    if not (b[:4] == b'glTF' and struct.unpack('<I', b[8:12])[0] == os.path.getsize(f) == r['bytes']): bad.append(r['id'])
print('header check:', 'OK' if not bad else f'MISMATCH {bad}', f'({len(man["rooms"])} rooms)'); sys.exit(1 if bad else 0)
