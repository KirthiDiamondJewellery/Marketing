#!/usr/bin/env python3
"""Poly Haven (CC0) fetcher.
  ph.py model <id> [res=1k]     -> assets/raw/<id>/<id>_<res>.gltf (+ .bin + textures)
  ph.py texture <id> [res=2k]   -> assets/tex/<id>/<id>_{diff,nor_gl,rough,arm,disp,...}_<res>.jpg
  ph.py hdri <id> [res=2k]      -> assets/hdri/<id>_<res>.hdr
  ph.py info <id>               -> catalogue entry (name, categories, tags, dimensions)
"""
import json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = 'blender-asset-fetch/1.0'
def curl(url, dest=None):
    if dest:
        if os.path.exists(dest) and os.path.getsize(dest) > 0: return dest
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        for attempt in range(4):
            r = subprocess.run(['curl', '-sS', '-f', '-L', '-m', '600', '-A', UA, '-o', dest + '.part', url])
            if r.returncode == 0: os.replace(dest + '.part', dest); return dest
        raise SystemExit(f'download failed: {url}')
    return subprocess.run(['curl', '-sS', '-f', '-L', '-m', '60', '-A', UA, url], capture_output=True, check=True).stdout
def files(i): return json.loads(curl(f'https://api.polyhaven.com/files/{i}'))
def model(i, res='1k'):
    f = files(i); g = f['gltf'].get(res) or f['gltf'][sorted(f['gltf'])[0]]; g = g['gltf']
    d = os.path.join(ROOT, 'raw', i); out = curl(g['url'], os.path.join(d, os.path.basename(g['url'])))
    for rel, inc in (g.get('include') or {}).items(): curl(inc['url'], os.path.join(d, rel))
    return out
TEXMAPS = ['Diffuse', 'nor_gl', 'Rough', 'arm', 'Displacement', 'AO', 'Metal', 'Translucent', 'Mask', 'opacity', 'Bump', 'spec']
def texture(i, res='2k'):
    f = files(i); d = os.path.join(ROOT, 'tex', i); got = {}
    for k in TEXMAPS:
        if k not in f or not isinstance(f[k], dict): continue
        r = f[k].get(res) or f[k].get('1k')
        if not r: continue
        fmt = r.get('jpg') or r.get('png')
        if fmt: got[k] = curl(fmt['url'], os.path.join(d, os.path.basename(fmt['url'])))
    json.dump(got, open(os.path.join(d, 'maps.json'), 'w'), indent=1); return got
def hdri(i, res='2k'):
    f = files(i); h = f['hdri'][res]['hdr']; out = curl(h['url'], os.path.join(ROOT, 'hdri', os.path.basename(h['url'])))
    tm = f.get('tonemapped')
    try:
        if isinstance(tm, dict) and tm.get('url'): curl(tm['url'], os.path.join(ROOT, 'hdri', i + '_preview.jpg'))
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(ROOT, 'hdri', i + '_preview.jpg'), '-vf', 'scale=1200:-1', os.path.join(ROOT, 'thumbs', 'hdri_' + i + '.jpg')])
    except Exception as e: print('preview failed', e, file=sys.stderr)
    return out
def info(i):
    for t in ('models', 'textures', 'hdris'):
        c = json.load(open(os.path.join(ROOT, f'ph_{t}.json')))
        if i in c: e = c[i]; return {k: e.get(k) for k in ('name', 'categories', 'tags', 'dimensions', 'polycount', 'description')} | {'type': t}
if __name__ == '__main__':
    cmd, i = sys.argv[1], sys.argv[2]; a = sys.argv[3:]
    print(json.dumps({'model': model, 'texture': texture, 'hdri': hdri, 'info': info}[cmd](i, *a), indent=1))
