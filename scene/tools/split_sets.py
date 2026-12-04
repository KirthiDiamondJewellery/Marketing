#!/usr/bin/env python3
"""Find library models that are SETS (several pieces side by side) and build single-piece assets <id>__<n> for each piece.
   python3 split_sets.py [id ...]     (default: every id in assets/lib). Writes assets/sets.json {id: [{id, dims, tris}]}."""
import json, os, re, subprocess, sys, glob
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
ids = sys.argv[1:] or sorted(os.path.basename(f)[:-5] for f in glob.glob(os.path.join(ROOT, 'lib', '*.json')) if '__' not in os.path.basename(f))
path = os.path.join(ROOT, 'sets.json'); sets = json.load(open(path)) if os.path.exists(path) else {}
for i in ids:
    r = subprocess.run([sys.executable, os.path.join(HERE, 'normalize.py'), i, '--list'], capture_output=True, text=True)
    m = re.search(r'PIECES (\d+)', r.stdout); n = int(m.group(1)) if m else 0
    if not 2 <= n <= 10: print(i, 'pieces', n, flush=True); continue
    parts = []
    for k in range(1, n + 1):
        pid = f'{i}__{k}'
        q = subprocess.run([sys.executable, os.path.join(HERE, 'normalize.py'), i, '--parts', str(k)], capture_output=True, text=True)
        jp = os.path.join(ROOT, 'lib', pid + '.json')
        if os.path.exists(jp): d = json.load(open(jp)); parts.append({'id': pid, 'dims': d['dims'], 'tris': d['tris']})
        else: print('  FAILED', pid, q.stdout[-300:], q.stderr[-300:], flush=True)
    sets[i] = parts; json.dump(sets, open(path, 'w'), indent=1)
    d = json.load(open(os.path.join(ROOT, 'lib', i + '.json'))); d['set_parts'] = [p['id'] for p in parts]; json.dump(d, open(os.path.join(ROOT, 'lib', i + '.json'), 'w'), indent=1)
    print(i, 'SET of', n, '->', [(p['id'], [round(x, 2) for x in p['dims']]) for p in parts], flush=True)
print('SPLIT DONE', len(sets))
