"""median sRGB of the rendered pixels per material family (pixel lists from render_main's material_pixels.json)"""
import json, sys, os
from PIL import Image
d = sys.argv[1]; J = json.load(open(os.path.join(d, 'material_pixels.json')))
for k, fams in J.items():
    im = Image.open(os.path.join(d, k + '.jpg')).convert('RGB'); row = []
    for f, pts in fams.items():
        if not pts: row.append(f'{f} n/a'); continue
        cs = sorted(pts, key=lambda p: sum(im.getpixel(tuple(p))))
        cols = [im.getpixel(tuple(p)) for p in pts]
        med = [sorted(c[i] for c in cols)[len(cols) // 2] for i in range(3)]
        row.append(f'{f} #{med[0]:02x}{med[1]:02x}{med[2]:02x} (n={len(pts)})')
    print(k, ' | '.join(row))
