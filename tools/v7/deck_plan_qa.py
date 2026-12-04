"""top-down QA plan of the deck bar, measured from the built blend: python3 tools/v7/deck_plan_qa.py <blend> <out.png>
Draws (to scale, 200 px/m) the backbar, the return + worktop overhang, the cooler door and its 90 deg swing, the stools with a seated
zone (stool + 0.25 m behind for the sitter's back), and dimensions: clear distance backbar door fronts -> nearest stool / seated zone,
cooler swing -> stools, knee overhang of the return worktop."""
import bpy, sys, math
sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', '..', 'scene', 'mods'))
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont
blend, out = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=blend)
PFX = 'Deck & Terrace Garden – '
def bb(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])
def fam(o):
    r = [o]
    for c in o.children: r += fam(c)
    return r
get = lambda n: [o for o in bpy.data.objects if o.name.startswith(PFX + n) and o.type == 'MESH']
doors = get('Bar door ')                                   # fluted cupboard doors
cooler = get('Bar cooler door frame')
top_r = get('Bar counter top'); body = get('Bar counter body'); top_b = get('Bar backbar top')
stools = [o for o in bpy.data.objects if o.name.startswith(PFX + 'Bar stool') and o.parent is None]
X0, X1, Y0, Y1, S = 4.1, 7.0, -4.2, -0.4, 200
W, H = int((X1 - X0) * S), int((Y1 - Y0) * S)
im = Image.new('RGB', (W + 420, H + 150), 'white'); dr = ImageDraw.Draw(im)
try: ft = ImageFont.truetype('DejaVuSans.ttf', 18); fs = ImageFont.truetype('DejaVuSans.ttf', 15)
except Exception: ft = fs = ImageFont.load_default()
P = lambda x, y: ((x - X0) * S, (Y1 - y) * S)
def rect(lo, hi, fill, outline='black'):
    a, b = P(lo.x, hi.y), P(hi.x, lo.y); dr.rectangle([a, b], fill=fill, outline=outline, width=2)
for g, c in ((top_b, '#e4dccb'), (top_r, '#e4dccb'), (body, '#b07a48')):
    if g: rect(*bb(g), c)
dlo, dhi = bb(doors); clo, chi = bb(cooler)
rect(dlo, dhi, '#8a5a30'); rect(clo, chi, '#6a5a48')
door_front = min(dlo.y, clo.y)
# cooler door swing: hinge at its west edge, leaf width = door width, 90 deg into the room
cw = chi.x - clo.x; hx, hy = clo.x, clo.y
a, b = P(hx - cw, hy + cw), P(hx + cw, hy - cw); dr.arc([a, b], 0, 90, fill='#c0392b', width=3)       # from closed (east) to open (south)
dr.line([P(hx, hy), P(hx, hy - cw)], fill='#c0392b', width=3)
swing_y = hy - cw
st_min = 9; seat_min = 9
for s in stools:
    lo, hi = bb([q for q in fam(s) if q.type == 'MESH']); c = (lo + hi) / 2; r = (hi.x - lo.x) / 2
    a, b = P(c.x - r, c.y + r), P(c.x + r, c.y - r); dr.ellipse([a, b], fill='#e2962a', outline='black', width=2)
    a, b = P(c.x - r - 0.25, c.y + r + 0.0), P(c.x + r, c.y - r - 0.0); dr.rectangle([a, b], outline='#7f8c8d', width=1)   # seated zone (sitter faces E)
    st_min = min(st_min, door_front - hi.y)
clear = st_min
rlo, rhi = bb(top_r); blo, bhi = bb(body); knee = blo.x - rlo.x
def dim(x, y0, y1, txt, col='#1f4e79'):
    dr.line([P(x, y0), P(x, y1)], fill=col, width=3)
    for yy in (y0, y1): dr.line([P(x - 0.06, yy), P(x + 0.06, yy)], fill=col, width=3)
    dr.text((P(x, (y0 + y1) / 2)[0] + 8, P(x, (y0 + y1) / 2)[1] - 10), txt, fill=col, font=ft)
s1 = min(stools, key=lambda s: -bb([q for q in fam(s) if q.type == 'MESH'])[1].y)
s1lo, s1hi = bb([q for q in fam(s1) if q.type == 'MESH'])
dim((s1lo.x + s1hi.x) / 2, door_front, s1hi.y, f'{clear:.2f} m clear (door fronts -> stool)')
dim(hx + cw * 0.5, swing_y, s1hi.y, f'{swing_y - s1hi.y:.2f} m (cooler swing -> stool)', '#c0392b')
dr.line([P(rlo.x, -3.0), P(blo.x, -3.0)], fill='#1f4e79', width=3); dr.text((P(rlo.x, -3.0)[0] - 10, P(rlo.x, -3.0)[1] + 6), f'knee overhang {knee * 1000:.0f} mm', fill='#1f4e79', font=fs)
y = H + 10
for t in (f'Bar QA plan (top view, 1 m = {S} px, north up) from {blend.split("/")[-1]}',
          f'door fronts y {door_front:.3f}; stools {len(stools)}; nearest stool edge y {s1hi.y:.3f} -> clear {clear:.2f} m (target >= 1.2 m)',
          f'cooler door {cw:.2f} m, 90 deg swing to y {swing_y:.2f}; worktop knee overhang on the stool side {knee * 1000:.0f} mm (target 250-300)',
          'grey box: seated zone (stool + 250 mm behind the sitter facing east)'):
    dr.text((10, y), t, fill='black', font=fs); y += 30
im.save(out); print('clear', round(clear, 3), 'swing gap', round(swing_y - s1hi.y, 3), 'knee', round(knee, 3))
