"""QA strips: for every claimed item, 3 crops from SHIPPED preview images side by side, labelled.
    python3 tools/v7/deck_qa_strip.py <previews dir> <spec.json> <out dir>
spec.json: {"item_key": {"title": "...", "crops": [["view", [x0, y0, x1, y1], "note"], ... 3 ...]}, ...}   (pixel boxes in the 1280x800 views)
Each crop is scaled to 420 px high; the strip is saved as <out dir>/qa_<item_key>.jpg."""
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
pdir, spec, out = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)
try: ft = ImageFont.truetype('DejaVuSans.ttf', 20); fs = ImageFont.truetype('DejaVuSans.ttf', 16)
except Exception: ft = fs = ImageFont.load_default()
H = 420
for key, it in json.load(open(spec)).items():
    tiles = []
    for view, box, note in it['crops']:
        im = Image.open(os.path.join(pdir, view + '.jpg')).convert('RGB').crop(tuple(box))
        w = int(im.width * H / im.height); im = im.resize((w, H), Image.LANCZOS)
        t = Image.new('RGB', (w, H + 54), 'white'); t.paste(im, (0, 0)); d = ImageDraw.Draw(t)
        d.text((6, H + 4), f'{view}.jpg {box}', fill='black', font=fs); d.text((6, H + 26), note, fill='#1f4e79', font=fs)
        tiles.append(t)
    W = sum(t.width for t in tiles) + 10 * (len(tiles) + 1)
    s = Image.new('RGB', (W, H + 54 + 44), 'white'); d = ImageDraw.Draw(s); d.text((10, 10), it['title'], fill='black', font=ft)
    x = 10
    for t in tiles: s.paste(t, (x, 44)); x += t.width + 10
    s.save(os.path.join(out, f'qa_{key}.jpg'), quality=88); print('wrote', key)
