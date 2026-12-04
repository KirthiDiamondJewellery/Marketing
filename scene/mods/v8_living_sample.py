import bpy, sys, os, numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v8_living_preview.py')).read()
ns = {}; exec(src[src.index('V = {'):src.index("'door_lamp': 3000}") + len("'door_lamp': 3000}")], ns); V, EYE, WBV = ns['V'], ns['EYE'], ns['WB']
bpy.ops.wm.open_mainfile(filepath=os.environ.get('V8_CHAIN', 'v8_chain.blend')); sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 1280, 800
cam = bpy.data.objects.new('smp', bpy.data.cameras.new('smp')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.sensor_width = 36; cam.data.sensor_fit = 'HORIZONTAL'
OUT = sys.argv[-1]
import re as _re
for _l in open(f'{OUT}/grade.md'):
    _m = _re.match(r'\| (\w+) \| (\d+) K', _l)
    if _m: WBV[_m.group(1)] = int(_m.group(2))
def setcam(name):
    spec = V[name]; xy, txy, lens, shift = spec[:4]; eye = spec[4] if len(spec) > 4 else EYE
    if name == 'top': loc, tgt = Vector((xy[0], xy[1], 2.62)), Vector((txy[0], txy[1], 0.0)); cam.data.type = 'ORTHO'; cam.data.ortho_scale = 5.0
    else: loc, tgt = Vector((xy[0], xy[1], eye)), Vector((txy[0], txy[1], eye)); cam.data.type = 'PERSP'; cam.data.lens = lens
    cam.data.shift_y = shift; cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); bpy.context.view_layer.update()
def surf(objname, d=Vector((0, 0, -1)), frm=None):
    """a point on the object's surface: ray from `frm` (default: above its bbox centre) toward it"""
    o = bpy.data.objects.get(objname)
    if o is None: return None
    dg = bpy.context.evaluated_depsgraph_get(); ws = [c.matrix_world @ Vector(v) for c in [o] + list(o.children_recursive) if c.type == 'MESH' for v in c.bound_box]
    c = sum(ws, Vector()) / len(ws)
    st = frm if frm is not None else c - d * 2.0
    hit, loc, nor, idx, ob, M = sc.ray_cast(dg, st, d)
    return loc if hit else c
def sample(view, pt, r=5):
    setcam(view); co = world_to_camera_view(sc, cam, pt); px, py = int(co.x * 1280), int((1 - co.y) * 800)
    a = np.asarray(Image.open(f'{OUT}/{view}.jpg').convert('RGB')).astype(int)
    if not (r <= px < 1280 - r and r <= py < 800 - r) or co.z <= 0: return None, (px, py)
    return '#%02x%02x%02x' % tuple(np.median(a[py - r:py + r, px - r:px + r].reshape(-1, 3), 0).astype(int)), (px, py)
rows = [   # label, target albedo, view, world point to aim at, expected object prefix
 ('Sandook lid (old teak)', '#7a4a2a', 'top', (2.66, 2.18, 0.43), 'v8_living Antique sandook'),
 ('Sandook carved front', '#7a4a2a', 'antique_chest', (2.50, 1.62, 0.26), 'v8_living Antique sandook'),
 ('Madder drum pouf', '#7e2818', 'top', (2.86, 2.80, 0.42), 'v8_living Pouf drum'),
 ('Peacock round pouf', '#0e5f6a', 'top', (2.92, 0.92, 0.36), 'v8_living Pouf round'),
 ('Kantha cushion (rust)', '#a8441f', 'sofa', None, 'v8_living Sofa_cushion0'),
 ('Dabu cushion (peacock)', '#0e6b72', 'sofa', None, 'v8_living Sofa_cushion1'),
 ('Mustard bagru lumbar', '#d6a31c', 'sofa', None, 'v8_living Sofa_cushion2'),
 ('Sofa boucle seat', '#e9e1d3', 'top', (3.80, 2.45, 0.5), 'v8_living Sofa'),
 ('Throw (peacock handloom)', '#0f6f74', 'top', (3.80, 0.85, 0.7), 'v8_living Sofa_throw'),
 ('Kantha panel (cream ground)', '#eae0c8', 'sofa', (4.448, 1.115, 1.80), 'v8_living Art kantha'),
 ('Kalamkari (cotton ground)', '#e8dcc4', 'sofa', (4.448, 1.13, 1.52), 'v8_living Art kalamkari'),
 ('Table lamp khadi shade', '#efe4cf', 'from_dining', None, 'Living – Table lamp #20'),
 ('Rug jute field', '#9c8360', 'top', (3.25, 2.05, 0.02), 'Living – Rug #11'),
 ('Drum pouf vs kantha (distinct)', '-', 'from_foyer', (2.80, 2.50, 0.22), 'v8_living Pouf drum'),
 ('Sandook lid, same view as front', '#7a4a2a', 'antique_chest', (2.90, 1.95, 0.43), 'v8_living Antique sandook'),
 ('Madder drum, same view', '#7e2818', 'antique_chest', (2.72, 2.60, 0.30), 'v8_living Pouf drum'),
 ('Kantha cushion, same view as drum', '#a8441f', 'from_foyer', None, 'v8_living Sofa_cushion0'),
]
dg = bpy.context.evaluated_depsgraph_get()
def objc(name):
    o = bpy.data.objects.get(name); ws = [c.matrix_world @ Vector(v) for c in [o] + list(o.children_recursive) if c.type == 'MESH' for v in c.bound_box]; return sum(ws, Vector()) / len(ws)
def root(o):
    while o.parent: o = o.parent
    return o
import colorsys
def hue(h):
    if not h or h[0] != '#': return '-'
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)); return f'{colorsys.rgb_to_hsv(r, g, b)[0] * 360:.0f}'
print('| object | target albedo | view (WB) | px | hit | sampled render hex | hue deg |'); print('|---|---|---|---|---|---|---|')
for label, tgt, view, wp, pre in rows:
    setcam(view); c0 = cam.matrix_world.translation.copy()
    if wp is None:
        o = bpy.data.objects.get(pre)
        if o is None: print(f'| {label} | {tgt} | {view} | - | missing | - | - |'); continue
        wp = objc(pre)
    wp = Vector(wp)
    if view == 'top': st = Vector((wp.x, wp.y, 1.9)); d = Vector((0, 0, -1))   # start below the pendant, which the top view hides
    else: st = c0; d = (wp - c0).normalized()
    hit, loc, nor, idx, ob, M = sc.ray_cast(dg, st, d)
    hn = root(ob).name if hit else 'none'
    hx, pp = sample(view, loc if hit else wp)
    print(f'| {label} | {tgt} | {view} ({WBV.get(view)} K) | {pp} | {hn[:38]} | {hx} | {hue(hx)} |')
