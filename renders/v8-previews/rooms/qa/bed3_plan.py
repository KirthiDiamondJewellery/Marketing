"""Bedroom 3 top-down QA plan for candidate layouts (corrected walls M10-M13). Writes bed3_qa_<name>.png and prints the pass table."""
from PIL import Image, ImageDraw, ImageFont
import sys, json
S = 140  # px per m
X0, Y0, X1, Y1 = 4.3, -0.75, 9.9, 4.6
def P(x, y): return ((x - X0) * S, (Y1 - y) * S)
ROOM = [[4.591, 2.8556, 9.551, 4.0175], [6.221, -0.3381, 9.551, 2.8556], [7.383, 4.0175, 9.551, 4.3075]]
PIER = [6.121, -0.4925, 6.411, 0.94]
WARD = [8.911, 1.579, 9.551, 3.819]
SLIDE = (7.551, 9.551); OPEN = (8.666, 9.551)          # panels park west (v8_wallfix)
BATHD = (5.217, 6.117); ENTRY = (3.057, 3.975)
CUR_W = (7.42, 8.11); CUR_E = (9.31, 9.55)               # sheer stacks (after v8_rooms gather)
def rect(d, r, fill=None, outline='black', w=2):
    a = P(r[0], r[3]); b = P(r[2], r[1]); d.rectangle([a, b], fill=fill, outline=outline, width=w)
def text(d, x, y, s, col='black'): d.text(P(x, y), s, fill=col)
def evaluate(name, bed, ns, extra, ward=None, wfront='x'):
    global WARD
    WARD = ward or [8.911, 1.579, 9.551, 3.819]
    im = Image.new('RGB', (int((X1 - X0) * S), int((Y1 - Y0) * S)), 'white'); d = ImageDraw.Draw(im)
    for r in ROOM: rect(d, r, fill='#f4efe6', outline='#f4efe6')
    rect(d, PIER, fill='#888'); rect(d, [7.183, 4.0175, 7.383, 4.3075], fill='#888')
    rect(d, [6.121, -0.4925, 6.221, 2.7547], fill='#888'); rect(d, [4.591, 2.7547, 6.221, 2.8556], fill='#888')
    rect(d, [SLIDE[0], -0.39, SLIDE[1], -0.338], fill='#7fb3d5'); rect(d, [OPEN[0], -0.338, OPEN[1], 0.562], outline='#1f77b4', w=2)
    rect(d, [BATHD[0], 2.8556, BATHD[1], 3.7556], outline='#2ca02c'); rect(d, [4.591, ENTRY[0], 5.491, ENTRY[1]], outline='#2ca02c')
    rect(d, WARD, fill='#b07a4a')
    zone = [WARD[0] - 0.75, WARD[1], WARD[0], WARD[3]] if wfront == 'x' else [WARD[0], WARD[1] - 0.75, WARD[2], WARD[1]]
    rect(d, zone, outline='#d62728', w=3)
    for k in range(4):                                    # wardrobe door swing arcs (0.54 leaves, hinges at the outer edges of each pair)
        y = WARD[1] + k * 0.56
    rect(d, [CUR_W[0], -0.33, CUR_W[1], -0.23], fill='#ddd'); rect(d, [CUR_E[0], -0.33, CUR_E[1], -0.23], fill='#ddd')
    rect(d, bed, fill='#c2306f'); [rect(d, n, fill='#8a5a33') for n in ns]
    for e in extra: rect(d, e[0], fill=e[1])
    res = []
    def inz(b): return b[0] < zone[2] and b[2] > zone[0] and b[1] < zone[3] and b[3] > zone[1]
    res.append(('anything inside the 0.75 m wardrobe zone', any(inz(b) for b in [bed] + ns)))
    res.append(('bed side -> W wall/pier (walkway)', round(bed[0] - (6.411 if bed[1] < 0.94 else 6.221), 3)))
    res.append(('bed S side -> glazing / curtains', round(bed[1] - (-0.23), 3)))
    res.append(('bed N side -> N wall', round((4.0175 if bed[0] < 7.383 else 4.3075) - bed[3], 3)))
    res.append(('bed E/foot -> E wall', round(9.551 - bed[2], 3)))
    res.append(('open slider zone overlap', any(b[2] > OPEN[0] and b[1] < 0.562 for b in [bed] + ns)))
    y = 4.45
    for k, v in res: text(d, 4.35, y, f'{k}: {v}'); y -= 0.13
    text(d, 4.35, -0.65, f'Bedroom 3 QA - {name}   (1 m = {S} px; grey = walls/piers; red box = 0.75 m wardrobe clearance; blue = open half of FD1A + 0.9 m)')
    im.save(f'bed3_qa_{name}.png'); print(name, res)
C = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
for n, v in C.items(): evaluate(n, v['bed'], v.get('ns', []), [tuple(e) for e in v.get('extra', [])], v.get('ward'), v.get('wfront', 'x'))
