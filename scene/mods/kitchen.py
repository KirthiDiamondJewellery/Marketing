"""Fitted kitchen for Apartment 13C (lane: kitchen).  POSITIONAL module: everything is built at its real place in Blender metres.

    import kitchen
    root = kitchen.build_kitchen()            # -> Empty 'Kitchen fitout' at the world origin, all parts parented to it
    wet  = kitchen.build_wet_kitchen()        # -> Empty 'Wet kitchen fitout' (simpler utility kitchen behind the west opening)

Geometry source: the '/* Kitchen:' and '/* Wet Kitchen */' blocks of furnish() in S/apt/app.js (plan pixels -> common.plan_rect).
What it replaces in the plan: the three Kitchen 'Counter' placements, every loose B()/fcyl()/fsph() box of the Kitchen block (the
'Kitchen - Decor' group: wall units, backsplash, sink, tap, hob, hood, fridge, pantry, oven, fruit bowl, jars) and the Kitchen 'Pot plant'
placement (plan (1105,560): its footprint lies inside the east base run, so a potted herb stands on the worktop at that spot instead).
NOT built here (placed by other systems): the three island stools, the two pendants over the island, the Kitchen 'Vase' (plan (790,330),
on the worktop left of the sink: that patch of worktop is kept free for it).
"""
import bpy, bmesh, math, os, sys, json, random
from mathutils import Vector, Matrix, geometry
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)
from common import (S, ASSETS, col, mat, add_bump, P, obj_from_bm, smooth, finish, new_root, adopt, thumb, plan_xy, plan_rect, reset_scene,
                    family, bounds, tri_count)

GEN = os.path.join(ASSETS, 'gen', 'kitchen')
TILE = 0.20                       # backsplash tile size (m)
SHEET = (6, 3)                    # tiles per generated sheet (x, y)

# ------------------------------------------------------------------------------------------------ plan geometry (Blender metres)
class _R:
    """axis-aligned plan rectangle"""
    def __init__(s, px): s.x0, s.y0, s.x1, s.y1 = plan_rect(px); s.w = s.x1 - s.x0; s.d = s.y1 - s.y0; s.cx = (s.x0 + s.x1) / 2; s.cy = (s.y0 + s.y1) / 2
ROOM, NORTH, EAST = _R([718, 300, 1137, 668]), _R([770, 300, 1077, 360]), _R([1077, 300, 1137, 600])
WALL_N, WALL_E = _R([925, 300, 1137, 335]), _R([1102, 335, 1137, 600])
SINK, HOB, HOOD, DUCT = _R([800, 308, 880, 352]), _R([975, 308, 1050, 352]), _R([965, 300, 1060, 350]), _R([995, 300, 1030, 330])
FRIDGE, PANTRY, OVEN, ISLAND = _R([720, 500, 790, 575]), _R([720, 580, 780, 655]), _R([1081, 430, 1133, 490]), _R([850, 560, 1050, 640])
WET_ROOM, WET_S, WET_N, WET_SINK, WET_HOB = _R([440, 326, 690, 582]), _R([444, 522, 686, 582]), _R([500, 328, 686, 384]), _R([520, 530, 600, 574]), _R([620, 336, 675, 376])
WIN_X = (plan_xy(768, 300)[0], plan_xy(915, 300)[0])      # window in the north wall above the sink (sill 1.1 m)
CEIL = 2.9
PLINTH, TOP0, TOP1 = 0.10, 0.87, 0.90                     # toe-kick height, worktop underside / top
F0, F1 = 0.104, 0.866                                     # base fronts: bottom / top
DRAWER = 0.140                                            # top drawer front height
GAP = 0.003                                               # shadow gap between fronts
DT = 0.020                                                # door thickness
UP0, UP1 = 1.50, 2.25                                     # wall units
OVER = 0.010                                              # worktop edge beyond the plan rect (door faces sit 1 cm inside it -> 2 cm overhang)

def _frame(x, y, deg): return Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(deg), 4, 'Z')
def _T(x=0, y=0, z=0): return Matrix.Translation((x, y, z))
def _RZ(deg): return Matrix.Rotation(math.radians(deg), 4, 'Z')
def _RX(deg): return Matrix.Rotation(math.radians(deg), 4, 'X')
def _RY(deg): return Matrix.Rotation(math.radians(deg), 4, 'Y')

# ------------------------------------------------------------------------------------------------ surfaces / materials
_MANIFEST = None
def _have(tid): return isinstance(tid, str) and os.path.exists(os.path.join(ASSETS, 'tex', tid, 'maps.json'))
def _tex_id(e): return e.get('id') or e.get('tex') or e.get('tex_id') or e.get('texture') or e.get('asset')
def surface(slot):
    """Texture set chosen for a surface slot in S/assets/manifest_surfaces.json -> dict(id=..., tile=<metres, when given>, ...) or None when
    the file, the slot or the downloaded texture (S/assets/tex/<id>/maps.json) is missing.  Reads the shared format
    {'entries': [{'slot', 'id', 'recommended', 'verified', 'tile_m', ...}]} with the same filter as build_v3.py (recommended, not
    verified == False, downloaded, last one wins) and also plain {slot: id | {...}} dictionaries."""
    global _MANIFEST
    if _MANIFEST is None:
        _MANIFEST = {}
        try:
            d = json.load(open(os.path.join(ASSETS, 'manifest_surfaces.json')))
            if isinstance(d, dict):
                for key in ('entries', 'slots', 'surfaces', 'materials'):
                    if isinstance(d.get(key), (dict, list)): d = d[key]; break
            if isinstance(d, list):
                rows = [e for e in d if isinstance(e, dict) and isinstance(e.get('slot') or e.get('name'), str)]
                flagged = any('recommended' in e for e in rows); d = {}
                for e in rows:
                    if (flagged and not e.get('recommended')) or e.get('verified') is False or e.get('kind') == 'hdri': continue
                    if _have(_tex_id(e)): d[e.get('slot') or e.get('name')] = e
            if isinstance(d, dict): _MANIFEST = d
        except Exception: pass
    e = _MANIFEST.get(slot)
    if isinstance(e, str): e = {'id': e}
    if not isinstance(e, dict): return None
    tid = _tex_id(e)
    if not _have(tid): return None
    out = dict(e); out['id'] = tid
    for k in ('tile_m', 'tile', 'scale_m', 'size_m'):
        if isinstance(e.get(k), (int, float)) and not isinstance(e.get(k), bool) and e[k] > 0: out['tile'] = float(e[k]); break
    return out

def _maps(tid):
    maps = json.load(open(os.path.join(ASSETS, 'tex', tid, 'maps.json')))
    return {k: (v if os.path.exists(v) else os.path.join(ASSETS, 'tex', tid, os.path.basename(v))) for k, v in maps.items()}
_AVG = {}
def _avg_linear(path):
    """mean linear colour of an sRGB image (to pull a scanned wood towards the palette colour)"""
    if path not in _AVG:
        try:
            from PIL import Image
            im = Image.open(path); im.draft('RGB', (64, 64)); px = list(im.convert('RGB').resize((16, 16)).getdata())
            lin = lambda v: (v / 255 / 12.92) if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4
            _AVG[path] = tuple(sum(lin(p[i]) for p in px) / len(px) for i in range(3))
        except Exception: _AVG[path] = None
    return _AVG[path]

def _new(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; return m, m.node_tree, P(m)
def _obj_coords(nt, scale=(1, 1, 1)):
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); return mp.outputs['Vector']
def _noise(nt, vec, scale, detail=2.0, rough=0.5):
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough
    nt.links.new(vec, n.inputs['Vector']); return n.outputs[0]
def _ramp(nt, fac, stops):
    r = nt.nodes.new('ShaderNodeValToRGB'); els = r.color_ramp.elements
    while len(els) < len(stops): els.new(0.5)
    for e, (pos, c) in zip(els, stops): e.position = pos; e.color = (*c, 1) if len(c) == 3 else c
    nt.links.new(fac, r.inputs[0]); return r.outputs[0]
def _maprange(nt, val, a, b, lo=0.0, hi=1.0):
    r = nt.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value = lo; r.inputs[2].default_value = hi; r.inputs[3].default_value = a; r.inputs[4].default_value = b
    nt.links.new(val, r.inputs[0]); return r.outputs[0]
def _bump(nt, p, height, strength, distance):
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = strength; b.inputs['Distance'].default_value = distance
    nt.links.new(height, b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal']); return b

def _across(nt, vec):
    """remap object coordinates (x, y, z) -> (z, z, x + y): a box-projected image whose grain runs along V then lies horizontally on upright
    faces of either orientation (rails of frame-and-panel doors, drawer heads)"""
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(vec, sep.inputs[0]); add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'
    nt.links.new(sep.outputs['X'], add.inputs[0]); nt.links.new(sep.outputs['Y'], add.inputs[1]); cmb = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(sep.outputs['Z'], cmb.inputs['X']); nt.links.new(sep.outputs['Z'], cmb.inputs['Y']); nt.links.new(add.outputs[0], cmb.inputs['Z'])
    return cmb.outputs[0]

def tex_material(name, tex_id, tile=1.0, target=None, rough_mul=1.0, rough_add=0.0, bump=0.2, sat=1.0, val=1.0, coat=0.0, across=False):
    """Principled material from a Poly Haven set, box-projected in object space (no UVs needed, bump from the height map instead of a tangent
    normal map so it is safe on UV-less meshes).  target: palette colour the texture's mean colour is pulled to.  across: turn the image a
    quarter on upright faces (wood grain horizontal instead of vertical)."""
    m = bpy.data.materials.get(name)
    if m: return m
    maps = _maps(tex_id); m, nt, p = _new(name); vec = _obj_coords(nt, (1 / tile,) * 3)
    if across: vec = _across(nt, vec)
    def tex(key, cs):
        if key not in maps or not os.path.exists(maps[key]): return None
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(maps[key], check_existing=True); t.image.colorspace_settings.name = cs
        t.projection = 'BOX'; t.projection_blend = 0.15; nt.links.new(vec, t.inputs['Vector']); return t
    d = tex('Diffuse', 'sRGB')
    if d:
        out = d.outputs['Color']
        if sat != 1.0 or val != 1.0:
            hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = sat; hs.inputs['Value'].default_value = val
            nt.links.new(out, hs.inputs['Color']); out = hs.outputs['Color']
        avg = _avg_linear(maps['Diffuse']) if target is not None else None
        if avg:
            gain = [max(0.45, min(1.8, t / max(a * val, 1e-3))) for t, a in zip(col(target), avg)]
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
            nt.links.new(out, mx.inputs[6]); mx.inputs[7].default_value = (*gain, 1); out = mx.outputs[2]
        nt.links.new(out, p.inputs['Base Color'])
    elif target is not None: p.inputs['Base Color'].default_value = (*col(target), 1)
    r = tex('Rough', 'Non-Color')
    if r:
        ma = nt.nodes.new('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; ma.inputs[1].default_value = rough_mul; ma.inputs[2].default_value = rough_add; ma.use_clamp = True
        nt.links.new(r.outputs['Color'], ma.inputs[0]); nt.links.new(ma.outputs[0], p.inputs['Roughness'])
    else: p.inputs['Roughness'].default_value = min(1.0, 0.5 * rough_mul + rough_add)
    h = tex('Displacement', 'Non-Color') if bump > 0 else None
    if h: _bump(nt, p, h.outputs['Color'], bump, 0.0015)
    if coat: p.inputs['Coat Weight'].default_value = coat; p.inputs['Coat Roughness'].default_value = 0.25
    return m

def _try_tex(name, tex_id, **kw):
    """tex_material that leaves nothing half-built behind -> material or None"""
    try: return tex_material(name, tex_id, **kw)
    except Exception as e:
        print('kitchen: texture', tex_id, 'failed:', e); bad = bpy.data.materials.get(name)
        if bad: bpy.data.materials.remove(bad)
        return None

def wood_material(name, slot, fallbacks, color, tile=1.5, rough_mul=1.0, rough_add=0.0, bump=0.2, across=False):
    """wood for a manifest slot; else the first downloaded texture of `fallbacks`; else a procedural grain.  The grain is vertical on upright
    faces (horizontal with across=True) and runs along X on level ones."""
    m = bpy.data.materials.get(name)
    if m: return m
    s = surface(slot)
    for tid, tl in ([(s['id'], s.get('tile', tile))] if s else []) + [(f, tile) for f in fallbacks]:
        m = _try_tex(name, tid, tile=tl, target=color, rough_mul=rough_mul, rough_add=rough_add, bump=bump, across=across) if _have(tid) else None
        if m: return m
    m, nt, p = _new(name); c = col(color)
    # grain runs along Z on upright faces and along X on level ones
    geo = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Normal'], sep.inputs[0])
    ab = nt.nodes.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; nt.links.new(sep.outputs['Z'], ab.inputs[0])
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.7; nt.links.new(ab.outputs[0], gt.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'VECTOR'; nt.links.new(gt.outputs[0], mx.inputs[0])
    nt.links.new(_obj_coords(nt, (1.3, 1.3, 26) if across else (26, 26, 1.3)), mx.inputs[4]); nt.links.new(_obj_coords(nt, (1.3, 26, 26)), mx.inputs[5]); vec = mx.outputs[1]
    n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 3.0; n1.inputs['Detail'].default_value = 6.0; n1.inputs['Distortion'].default_value = 1.2; nt.links.new(vec, n1.inputs['Vector'])
    n2 = _noise(nt, vec, 34.0, 3.0)
    base = _ramp(nt, n1.outputs[0], [(0.25, tuple(v * 0.72 for v in c)), (0.55, c), (0.8, tuple(min(1, v * 1.12) for v in c))])
    mm = nt.nodes.new('ShaderNodeMix'); mm.data_type = 'RGBA'; mm.blend_type = 'MULTIPLY'; mm.inputs[0].default_value = 0.35
    nt.links.new(base, mm.inputs[6]); nt.links.new(_ramp(nt, n2, [(0.35, (0.55, 0.5, 0.45)), (0.6, (1, 1, 1))]), mm.inputs[7]); nt.links.new(mm.outputs[2], p.inputs['Base Color'])
    nt.links.new(_maprange(nt, n2, min(1, 0.62 * rough_mul + rough_add), min(1, 0.45 * rough_mul + rough_add)), p.inputs['Roughness']); _bump(nt, p, n2, 0.12, 0.0006)
    return m

def lacquer_material(name, color, rough=0.36):
    """satin painted joinery: faint orange-peel + slow sheen variation"""
    m = bpy.data.materials.get(name)
    if m: return m
    m, nt, p = _new(name); p.inputs['Base Color'].default_value = (*col(color), 1)
    vec = _obj_coords(nt); nt.links.new(_maprange(nt, _noise(nt, vec, 3.0, 3.0), rough - 0.05, rough + 0.07, 0.3, 0.7), p.inputs['Roughness'])
    _bump(nt, p, _noise(nt, vec, 420.0, 1.0), 0.05, 0.0003)
    p.inputs['Coat Weight'].default_value = 0.15; p.inputs['Coat Roughness'].default_value = 0.25
    return m

def _slab_like(tid):
    """is this texture id usable as one seamless stone slab?  (tiled / plastered scans would put joints or stucco across a worktop;
    marble_01 is a wall of beige stone tiles)"""
    t = tid.lower()
    return (any(w in t for w in ('quartz', 'slab', 'granite', 'marble', 'terrazzo', 'travertine', 'onyx', 'stone'))
            and not any(w in t for w in ('tile', 'brick', 'paving', 'mosaic', 'wall', 'floor', 'block', 'cobble')) and t != 'marble_01')

def quartz_material(name='Kitchen quartz', color='#e9e5dd'):
    """engineered quartz worktop; the manifest slot 'stone_quartz' when that is a slab-like stone texture, else a procedural polished stone
    (warm white, fine mineral fleck, a few soft grey-beige veins)."""
    m = bpy.data.materials.get(name)
    if m: return m
    s = surface('stone_quartz')
    if s and _slab_like(s['id']):
        m = _try_tex(name, s['id'], tile=s.get('tile', 1.5), target=color, rough_mul=0.6, bump=0.0, coat=0.3)
        if m: return m
    m, nt, p = _new(name); c = col(color); vec = _obj_coords(nt)
    fleck = _ramp(nt, _noise(nt, vec, 520.0, 2.0, 0.7), [(0.34, (0.60, 0.57, 0.52)), (0.46, (1, 1, 1)), (0.64, (1, 1, 1)), (0.74, (0.86, 0.84, 0.80))])
    cloud = _ramp(nt, _noise(nt, vec, 2.2, 5.0, 0.6), [(0.3, tuple(v * 0.94 for v in c)), (0.7, c)])
    # veins: a distorted band pattern, thin and soft
    w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'DIAGONAL'; w.inputs['Scale'].default_value = 0.55; w.inputs['Distortion'].default_value = 9.0
    w.inputs['Detail'].default_value = 4.0; w.inputs['Detail Scale'].default_value = 0.9; w.inputs['Detail Roughness'].default_value = 0.62; nt.links.new(vec, w.inputs['Vector'])
    vein = _ramp(nt, w.outputs['Fac'], [(0.0, (0.0, 0.0, 0.0)), (0.035, (0.0, 0.0, 0.0)), (0.06, (1, 1, 1)), (0.075, (0, 0, 0)), (0.11, (0, 0, 0))])
    m1 = nt.nodes.new('ShaderNodeMix'); m1.data_type = 'RGBA'; m1.blend_type = 'MULTIPLY'; m1.inputs[0].default_value = 0.55; nt.links.new(cloud, m1.inputs[6]); nt.links.new(fleck, m1.inputs[7])
    m2 = nt.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.blend_type = 'MIX'; nt.links.new(_maprange(nt, vein, 0.0, 0.42), m2.inputs[0])
    nt.links.new(m1.outputs[2], m2.inputs[6]); m2.inputs[7].default_value = (*col('#a0947f'), 1); nt.links.new(m2.outputs[2], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.16; p.inputs['Coat Weight'].default_value = 0.25; p.inputs['Coat Roughness'].default_value = 0.08
    return m

def metal_material(name, color, rough=0.3, brushed=0.0, rough_var=0.05):
    """metal; brushed > 0 adds anisotropic vertical brushing (streaked reflections, as on appliance fronts)"""
    m = bpy.data.materials.get(name)
    if m: return m
    m, nt, p = _new(name); p.inputs['Base Color'].default_value = (*col(color), 1); p.inputs['Metallic'].default_value = 1.0
    vec = _obj_coords(nt)
    nt.links.new(_maprange(nt, _noise(nt, vec, 7.0, 3.0), rough - rough_var, rough + rough_var, 0.3, 0.7), p.inputs['Roughness'])
    if brushed > 0:
        p.inputs['Anisotropic'].default_value = brushed; p.inputs['Anisotropic Rotation'].default_value = 0.25
        t = nt.nodes.new('ShaderNodeCombineXYZ'); t.inputs[0].default_value = 0.06; t.inputs[1].default_value = 0.04; t.inputs[2].default_value = 1.0
        nt.links.new(t.outputs[0], p.inputs['Tangent'])
    return m

def brass_material(name='Kitchen brass'):
    m = bpy.data.materials.get(name)
    if m: return m
    s = surface('metal_brass')
    m = _try_tex(name, s['id'], tile=s.get('tile', 0.4), target=(0.78, 0.55, 0.22), bump=0.1) if s else None
    if m:
        P(m).inputs['Metallic'].default_value = 1.0; return m
    return metal_material(name, (0.78, 0.55, 0.22), rough=0.24, rough_var=0.07)

def emission_material(name, color, strength):
    m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, color, 0.5); p = P(m); p.inputs['Emission Color'].default_value = (*col(color), 1); p.inputs['Emission Strength'].default_value = strength
    return m

# ---- generated images (PIL): Athangudi backsplash sheet + microwave clock
def _hexrgb(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def _draw_tile(px, rng, ivory, terra, ochre, indigo):
    """one hand-poured Athangudi tile: ivory ground, terracotta eight-petal flower, ochre heart, indigo corner rings (4x supersampled)"""
    from PIL import Image, ImageDraw
    n = px * 4; im = Image.new('RGB', (n, n), ivory); d = ImageDraw.Draw(im); U = lambda v: v * n
    def disc(cx, cy, r, c): d.ellipse([U(cx - r), U(cy - r), U(cx + r), U(cy + r)], fill=c)
    def poly(pts, c): d.polygon([(U(x), U(y)) for x, y in pts], fill=c)
    def petal(a, r0, r1, hw, c, k=14):
        ca, sa = math.cos(a), math.sin(a); pts = [(r0 + (r1 - r0) * i / k, hw * math.sin(math.pi * i / k) ** 0.75) for i in range(k + 1)]
        pts += [(r, -w) for r, w in reversed(pts)]; poly([(0.5 + r * ca - w * sa, 0.5 + r * sa + w * ca) for r, w in pts], c)
    w = rng.uniform(-0.004, 0.004)
    for cx, cy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        disc(cx, cy, 0.305 + w, indigo); disc(cx, cy, 0.225 + w, ivory); disc(cx, cy, 0.135, ochre); disc(cx, cy, 0.055, terra)
    for ex, ey, dx, dy in ((0.5, 0, 1, 0), (0.5, 1, 1, 0), (0, 0.5, 0, 1), (1, 0.5, 0, 1)):
        a, b = 0.085, 0.06; poly([(ex - dx * a, ey - dy * a), (ex + dy * b, ey + dx * b), (ex + dx * a, ey + dy * a), (ex - dy * b, ey - dx * b)], ochre)
    for k in range(8):
        petal(k * math.pi / 4 + rng.uniform(-0.01, 0.01), 0.05, 0.215 if k % 2 else 0.345, 0.05 if k % 2 else 0.072, terra)
    for k in range(8):
        a = (k + 0.5) * math.pi / 4; disc(0.5 + 0.255 * math.cos(a), 0.5 + 0.255 * math.sin(a), 0.017, indigo)
    disc(0.5, 0.5, 0.098, ivory); disc(0.5, 0.5, 0.082, ochre); disc(0.5, 0.5, 0.034, indigo)
    return im.resize((px, px), Image.LANCZOS)

def make_tile_images(px=320, grout_px=4, seed=7, force=False):
    """write S/assets/gen/kitchen/athangudi_backsplash_{albedo,height}.png (6 x 3 tiles of 20 cm) -> (albedo_path, height_path) or None without PIL"""
    alb, hgt = os.path.join(GEN, 'athangudi_backsplash_albedo.png'), os.path.join(GEN, 'athangudi_backsplash_height.png')
    if os.path.exists(alb) and os.path.exists(hgt) and not force: return alb, hgt
    try:
        import numpy as np
        from PIL import Image, ImageFilter
    except Exception as e:
        print('kitchen: PIL/numpy missing, plain backsplash:', e); return None
    os.makedirs(GEN, exist_ok=True); rng = random.Random(seed); nrng = np.random.default_rng(seed); nx, ny = SHEET; W, H = px * nx, px * ny; g = grout_px
    ivory, terra, ochre, indigo, grout = map(_hexrgb, ('#f1e8d6', '#b5532f', '#d6a03d', '#2b3f63', '#c9bda8'))
    jit = lambda c, a: tuple(max(0, min(255, int(v + rng.uniform(-a, a)))) for v in c)
    sheet = Image.new('RGB', (W, H), grout); height = Image.new('L', (W, H), 0)
    for j in range(ny):
        for i in range(nx):
            t = _draw_tile(px, rng, jit(ivory, 4), jit(terra, 9), jit(ochre, 8), jit(indigo, 6)).rotate(90 * rng.randrange(4))
            sheet.paste(t.resize((px - g, px - g), Image.LANCZOS), (i * px + g // 2, j * px + g // 2))
            height.paste(Image.new('L', (px - g, px - g), 255), (i * px + g // 2, j * px + g // 2))
    hw = Image.new('L', (W * 3, H * 3)); [hw.paste(height, (x * W, y * H)) for x in range(3) for y in range(3)]
    ha = np.asarray(hw.filter(ImageFilter.GaussianBlur(1.6)).crop((W, H, 2 * W, 2 * H)), np.float32) / 255
    ha = np.clip((ha - 0.25) / 0.6, 0, 1); ha = ha * ha * (3 - 2 * ha)                       # eased arris, 0 in the joint
    def fbm():
        out = np.zeros((H, W), np.float32)
        for cells, amp in ((6, 1.0), (14, 0.5), (40, 0.25)):
            gr = nrng.random((max(2, cells * H // W + 1), cells + 1)).astype(np.float32)
            out += (np.asarray(Image.fromarray((gr * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255 - 0.5) * amp
        return out
    cloud = fbm(); speck = nrng.random((H, W)).astype(np.float32) - 0.5
    a = np.asarray(sheet, np.float32) / 255 * (1 + 0.07 * cloud + 0.035 * speck)[..., None] * (0.90 + 0.10 * ha)[..., None]
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(alb)
    Image.fromarray((np.clip(ha * (1 + 0.03 * cloud), 0, 1) * 255 + 0.5).astype(np.uint8)).save(hgt)
    return alb, hgt

def tile_material(name='Kitchen athangudi tiles'):
    """UV-mapped (1 UV unit = one 6x3 sheet) glossy cement tile with recessed matt joints and a small per-tile tone shift"""
    m = bpy.data.materials.get(name)
    if m: return m
    imgs = make_tile_images(); m, nt, p = _new(name)
    uv = nt.nodes.new('ShaderNodeTexCoord').outputs['UV']
    if not imgs:                                   # no PIL: plain ivory tiles with a brick-texture joint
        sc = nt.nodes.new('ShaderNodeMapping'); sc.inputs['Scale'].default_value = (SHEET[0], SHEET[1], 1); nt.links.new(uv, sc.inputs['Vector'])
        b = nt.nodes.new('ShaderNodeTexBrick'); b.offset = 0.0; b.inputs['Scale'].default_value = 1.0; b.inputs['Mortar Size'].default_value = 0.008
        b.inputs['Brick Width'].default_value = 1.0; b.inputs['Row Height'].default_value = 1.0
        b.inputs['Color1'].default_value = b.inputs['Color2'].default_value = (*col('#f1e8d6'), 1); b.inputs['Mortar'].default_value = (*col('#c9bda8'), 1)
        nt.links.new(sc.outputs[0], b.inputs['Vector']); nt.links.new(b.outputs['Color'], p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.22; return m
    def img(path, cs):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True); t.image.colorspace_settings.name = cs; nt.links.new(uv, t.inputs['Vector']); return t
    a, h = img(imgs[0], 'sRGB'), img(imgs[1], 'Non-Color')
    # per-tile tone: white noise on the tile index
    sc = nt.nodes.new('ShaderNodeMapping'); sc.inputs['Scale'].default_value = (SHEET[0], SHEET[1], 1); nt.links.new(uv, sc.inputs['Vector'])
    fl = nt.nodes.new('ShaderNodeVectorMath'); fl.operation = 'FLOOR'; nt.links.new(sc.outputs[0], fl.inputs[0])
    wn = nt.nodes.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '2D'; nt.links.new(fl.outputs[0], wn.inputs['Vector'])
    hs = nt.nodes.new('ShaderNodeHueSaturation'); nt.links.new(a.outputs['Color'], hs.inputs['Color']); nt.links.new(_maprange(nt, wn.outputs['Value'], 0.90, 1.05), hs.inputs['Value'])
    nt.links.new(hs.outputs['Color'], p.inputs['Base Color'])
    smudge = _noise(nt, _obj_coords(nt), 9.0, 4.0)
    rt = nt.nodes.new('ShaderNodeMix'); rt.data_type = 'FLOAT'; nt.links.new(h.outputs['Color'], rt.inputs[0]); rt.inputs[2].default_value = 0.85
    nt.links.new(_maprange(nt, smudge, 0.14, 0.30, 0.3, 0.7), rt.inputs[3]); nt.links.new(rt.outputs[0], p.inputs['Roughness'])
    _bump(nt, p, h.outputs['Color'], 0.55, 0.0012)
    return m

def make_clock_image(text='12:45', force=False):
    """tiny seven-segment clock for the oven display -> path or None"""
    path = os.path.join(GEN, 'oven_clock.png')
    if os.path.exists(path) and not force: return path
    try: from PIL import Image, ImageDraw
    except Exception: return None
    os.makedirs(GEN, exist_ok=True); W, H = 256, 96; im = Image.new('RGB', (W, H), (0, 0, 0)); d = ImageDraw.Draw(im)
    SEG = {'0': 'abcdef', '1': 'bc', '2': 'abdeg', '3': 'abcdg', '4': 'bcfg', '5': 'acdfg', '6': 'acdefg', '7': 'abc', '8': 'abcdefg', '9': 'abcdfg'}
    def digit(x, ch, w=36, h=64, t=7, y=16):
        segs = {'a': (x + t, y, x + w - t, y + t), 'g': (x + t, y + h / 2 - t / 2, x + w - t, y + h / 2 + t / 2), 'd': (x + t, y + h - t, x + w - t, y + h),
                'f': (x, y + t, x + t, y + h / 2 - t / 2), 'b': (x + w - t, y + t, x + w, y + h / 2 - t / 2), 'e': (x, y + h / 2 + t / 2, x + t, y + h - t), 'c': (x + w - t, y + h / 2 + t / 2, x + w, y + h - t)}
        for s in SEG[ch]: d.rounded_rectangle(segs[s], 3, fill=(255, 255, 255))
    x = 30
    for ch in text:
        if ch == ':': d.ellipse((x + 2, 38, x + 10, 46), fill=(255, 255, 255)); d.ellipse((x + 2, 60, x + 10, 68), fill=(255, 255, 255)); x += 22
        else: digit(x, ch); x += 48
    im.save(path); return path

def _materials(led=30.0):
    M = {}
    M['indigo'] = lacquer_material('Kitchen indigo lacquer', '#2b3f63', 0.36)
    M['indigo_in'] = mat('Kitchen indigo carcass', '#25365a', 0.55)
    M['plinth'] = mat('Kitchen plinth', '#1c2233', 0.5)
    M['oak'] = wood_material('Kitchen light oak', 'wood_oak_light', ['oak_veneer_01', 'white_oak_veneer', 'oak_veneer_03'], '#c7a274', tile=1.5, rough_mul=0.9, rough_add=0.08)
    M['teak'] = wood_material('Kitchen teak', 'wood_teak', ['teak_veneer', 'sapele_veneer'], '#8a5a33', tile=0.9, rough_add=0.05)
    M['teak_dark'] = wood_material('Kitchen dark teak', 'wood_teak_dark', ['walnut_veneer', 'rosewood_veneer1', 'dark_wood'], '#4a2c1a', tile=0.9, rough_add=0.05)
    M['quartz'] = quartz_material()
    M['steel'] = metal_material('Kitchen brushed steel', (0.60, 0.61, 0.62), rough=0.30, brushed=0.7, rough_var=0.012)
    M['steel_satin'] = metal_material('Kitchen satin steel', (0.62, 0.63, 0.64), rough=0.24, brushed=0.0, rough_var=0.02)
    M['graphite'] = mat('Kitchen graphite panel', '#3b3e43', 0.42, 0.7)
    M['brass'] = brass_material()
    M['glass'] = mat('Kitchen black glass', (0.010, 0.010, 0.012), 0.045, 0.0, Coat_Weight=0.5, Coat_Roughness=0.03)
    M['iron'] = add_bump(mat('Kitchen cast iron', (0.018, 0.018, 0.02), 0.62), scale=700.0, strength=0.25, distance=0.0006)
    M['black'] = mat('Kitchen black plastic', (0.012, 0.012, 0.013), 0.4)
    M['rubber'] = mat('Kitchen gasket', (0.01, 0.01, 0.01), 0.85)
    M['led'] = emission_material('Kitchen LED strip', (1.0, 0.71, 0.40), led)
    M['spot'] = emission_material('Kitchen hood light', (1.0, 0.80, 0.56), led * 0.8)
    return M

# ------------------------------------------------------------------------------------------------ mesh helpers (fresh bmesh, local coordinates)
def _box(x0, x1, y0, y1, z0, z1, bevel=0.0, seg=2):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); sz = (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)); bmesh.ops.scale(bm, vec=sz, verts=bm.verts)
    if bevel > 0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(sz) * 0.45), segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
    bmesh.ops.translate(bm, vec=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), verts=bm.verts); return bm

def _rrect(cx, cy, w, d, r, n=5):
    """CCW rounded-rectangle outline [(x, y)]"""
    r = max(0.0, min(r, w / 2 - 1e-5, d / 2 - 1e-5))
    if r <= 1e-6: return [(cx - w / 2, cy - d / 2), (cx + w / 2, cy - d / 2), (cx + w / 2, cy + d / 2), (cx - w / 2, cy + d / 2)]
    pts = []
    for sx, sy, a0 in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        ox, oy = cx + sx * (w / 2 - r), cy + sy * (d / 2 - r)
        pts += [(ox + r * math.cos(math.radians(a0 + 90 * i / n)), oy + r * math.sin(math.radians(a0 + 90 * i / n))) for i in range(n + 1)]
    return pts

def _fillet(poly, radii, flags=None, n=4):
    """round polygon corners: radii[i] at vertex i (0 keeps it sharp); flags[i] belongs to edge i -> i+1.  -> (points, flags)"""
    m = len(poly); flags = [True] * m if flags is None else flags; pts, out = [], []
    for i in range(m):
        p, a, b = Vector(poly[i]), Vector(poly[i - 1]), Vector(poly[(i + 1) % m]); r = radii[i]
        if r <= 0: pts.append(tuple(p)); out.append(flags[i]); continue
        u, v = (a - p).normalized(), (b - p).normalized(); half = u.angle(v) / 2; t = r / math.tan(half); c = p + (u + v).normalized() * (r / math.sin(half))
        t1, t2 = p + u * t, p + v * t; a1 = math.atan2(t1.y - c.y, t1.x - c.x); a2 = math.atan2(t2.y - c.y, t2.x - c.x); da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
        for k in range(n + 1):
            pts.append((c.x + r * math.cos(a1 + da * k / n), c.y + r * math.sin(a1 + da * k / n))); out.append((flags[i - 1] and flags[i]) if k < n else flags[i])
    return pts, out

def _prism(outer, z0, z1, holes=(), top_r=0.0, bot_r=0.0, seg=3, exposed=None, hole_r=None):
    """vertical prism of a CCW polygon with optional holes; the top (and bottom) arris of the `exposed` outer edges and of the holes is rounded"""
    area = lambda p: 0.5 * sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))
    outer = list(outer); exposed = [True] * len(outer) if exposed is None else list(exposed)
    if area(outer) < 0: outer.reverse(); exposed = exposed[-2::-1] + exposed[-1:]
    loops = [outer] + [list(h) if area(h) < 0 else list(h)[::-1] for h in holes]; flat = [p for lp in loops for p in lp]
    bm = bmesh.new(); vt = [bm.verts.new((x, y, z1)) for x, y in flat]; vb = [bm.verts.new((x, y, z0)) for x, y in flat]
    for a, b, c in geometry.tessellate_polygon([[Vector((x, y, 0)) for x, y in lp] for lp in loops]):
        cr = (flat[b][0] - flat[a][0]) * (flat[c][1] - flat[a][1]) - (flat[b][1] - flat[a][1]) * (flat[c][0] - flat[a][0])
        if abs(cr) < 1e-12: continue
        if cr < 0: b, c = c, b
        bm.faces.new((vt[a], vt[b], vt[c])); bm.faces.new((vb[a], vb[c], vb[b]))
    k = 0; te, be, he = [], [], []
    for li, lp in enumerate(loops):
        m = len(lp)
        for i in range(m):
            a, b = k + i, k + (i + 1) % m; bm.faces.new((vb[a], vb[b], vt[b], vt[a]))
            if li == 0 and exposed[i]: te.append((vt[a], vt[b])); be.append((vb[a], vb[b]))
            elif li > 0: he.append((vt[a], vt[b]))
        k += m
    def bev(pairs, r, s):
        es = [e for e in (bm.edges.get(p) for p in pairs) if e]
        if es and r > 0: bmesh.ops.bevel(bm, geom=es, offset=r, segments=s, profile=0.5, affect='EDGES', clamp_overlap=True)
    bev(te, top_r, seg); bev(be, bot_r, max(1, seg - 1)); bev(he, top_r * 0.6 if hole_r is None else hole_r, max(2, seg - 1))
    return bm

def _lathe(profile, seg=20):
    """surface of revolution about Z.  profile [(r, z)] drawn anticlockwise round the section (bottom centre -> out -> up -> in) gives outward normals"""
    bm = bmesh.new(); rings = []
    for r, z in profile:
        rings.append([bm.verts.new((0, 0, z))] if r <= 1e-7 else [bm.verts.new((r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z)) for k in range(seg)])
    for A, B in zip(rings, rings[1:]):
        if len(A) == 1 and len(B) == 1: continue
        for k in range(seg):
            k2 = (k + 1) % seg
            if len(A) == 1: bm.faces.new((A[0], B[k2], B[k]))
            elif len(B) == 1: bm.faces.new((A[k], A[k2], B[0]))
            else: bm.faces.new((A[k], A[k2], B[k2], B[k]))
    return bm

def _sweep(path, radius, seg=10, caps=True, squash=1.0):
    """tube along a 3D polyline (parallel-transport frame); radius scalar or one per point; squash flattens the section along the frame binormal"""
    pts = [Vector(p) for p in path]; n = len(pts); rad = list(radius) if isinstance(radius, (list, tuple)) else [radius] * n
    tans = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
    ref = Vector((0, 0, 1)) if abs(tans[0].z) < 0.9 else Vector((1, 0, 0)); nrm = (ref - tans[0] * ref.dot(tans[0])).normalized()
    bm = bmesh.new(); rings = []
    for i in range(n):
        t = tans[i]; nrm = (nrm - t * nrm.dot(t)).normalized(); bi = t.cross(nrm)
        rings.append([bm.verts.new(pts[i] + rad[i] * (math.cos(2 * math.pi * k / seg) * nrm + squash * math.sin(2 * math.pi * k / seg) * bi)) for k in range(seg)])
    for A, B in zip(rings, rings[1:]):
        for k in range(seg): bm.faces.new((A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]))
    if caps: bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    return bm

def _loft(loops, cap_first=False, cap_last=False):
    """skin between closed loops of equal point count (CCW loops stacked downwards give inward normals, upwards outward)"""
    bm = bmesh.new(); rings = [[bm.verts.new(p) for p in lp] for lp in loops]; m = len(rings[0])
    for A, B in zip(rings, rings[1:]):
        for k in range(m): bm.faces.new((A[k], A[(k + 1) % m], B[(k + 1) % m], B[k]))
    if cap_first: bm.faces.new(rings[0][::-1])
    if cap_last: bm.faces.new(rings[-1])
    return bm

def _arc(c, r, a0, a1, n, plane='xz'):
    """points on an arc (degrees) around centre c in the given plane"""
    out = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n); u, v = r * math.cos(a), r * math.sin(a)
        out.append((c[0] + u, c[1], c[2] + v) if plane == 'xz' else (c[0], c[1] + u, c[2] + v) if plane == 'yz' else (c[0] + u, c[1] + v, c[2]))
    return out

def _door(w, h, t=DT, frame=0.058, recess=0.006, ease=0.0022, shaker=True, rails=(), grain=False):
    """cabinet front, local: x in [-w/2, w/2], z in [0, h], face at y = 0 looking -Y, back at y = t.  shaker = frame + recessed flat panel;
    rails = heights (from the bottom) of extra mid rails (tall doors).  grain (timber fronts): the faces whose grain runs across - rails,
    the panel of a wide drawer front, a whole slab drawer head - get material index 1 (the batch gives them the '<key>_h' material)."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(w, t, h), verts=bm.verts); bmesh.ops.translate(bm, vec=(0, t / 2, h / 2), verts=bm.verts)
    f = min(frame, w * 0.3, h * 0.3)
    if shaker and w - 2 * f > 0.02 and h - 2 * f > 0.02:
        cuts = [((-w / 2 + f, 0, 0), (1, 0, 0)), ((w / 2 - f, 0, 0), (1, 0, 0)), ((0, 0, f), (0, 0, 1)), ((0, 0, h - f), (0, 0, 1))]
        for zc in rails: cuts += [((0, 0, zc - f / 2), (0, 0, 1)), ((0, 0, zc + f / 2), (0, 0, 1))]
        front = lambda: [fc for fc in bm.faces if all(abs(v.co.y) < 1e-7 for v in fc.verts)]
        for co, no in cuts:
            fr = front(); bmesh.ops.bisect_plane(bm, geom=fr + list({e for fc in fr for e in fc.edges}) + list({v for fc in fr for v in fc.verts}), dist=1e-7, plane_co=co, plane_no=no)
        zs = sorted([f, h - f] + [zc + s * f / 2 for zc in rails for s in (-1, 1)]); spans = list(zip(zs[0::2], zs[1::2])); loop = []
        wide = not rails and (w - 2 * f) > 1.3 * (h - 2 * f)                       # drawer front: the panel's grain runs across too
        for fc in front():
            c = fc.calc_center_median()
            if abs(c.x) >= w / 2 - f: continue                                    # stiles run the full height
            panel = any(a < c.z < b for a, b in spans)
            if grain and (wide or not panel): fc.material_index = 1
            if panel:
                loop += list(fc.edges); bmesh.ops.inset_region(bm, faces=[fc], thickness=0.0016, depth=0.0, use_even_offset=True)
                bmesh.ops.translate(bm, vec=(0, recess, 0), verts=fc.verts)
        loop = [e for e in loop if e.is_valid]
        if loop: bmesh.ops.bevel(bm, geom=loop, offset=0.0012, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
    elif grain and w > 1.5 * h:
        for fc in bm.faces: fc.material_index = 1
    if ease > 0:
        def planes(v): return {i for i, (c, lim) in enumerate(((v.co.x, -w / 2), (v.co.x, w / 2), (v.co.y, 0), (v.co.y, t), (v.co.z, 0), (v.co.z, h))) if abs(c - lim) < 1e-6}
        pl = {v: planes(v) for v in bm.verts}
        outer = [e for e in bm.edges if len(pl[e.verts[0]] & pl[e.verts[1]]) >= 2]
        bmesh.ops.bevel(bm, geom=outer, offset=ease, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
    return bm

def _knob(r=0.0155):
    """small mushroom cabinet knob on a rose, base on the plane y = 0, pointing -Y"""
    k = r / 0.0155
    prof = [(0.0, 0.0), (0.0115 * k, 0.0), (0.0115 * k, 0.002), (0.0095 * k, 0.0035), (0.0062 * k, 0.005), (0.0052 * k, 0.012), (0.0075 * k, 0.0165), (0.0135 * k, 0.019),
            (0.0155 * k, 0.0222), (0.0150 * k, 0.0258), (0.0118 * k, 0.0288), (0.006 * k, 0.0304), (0.0, 0.0308)]
    bm = _lathe(prof, 16); bm.transform(_RX(90)); return bm

def _cup_pull(w=0.098, h=0.036, proj=0.026, t=0.0022, nu=12, nv=5):
    """bin / cup pull: quarter-ellipsoid shell open underneath, top edge on the door plane y = 0, lip at z = 0"""
    a, b, c = w / 2, proj, h; bm = bmesh.new(); grid = []
    for i in range(nu + 1):
        th = math.pi * i / nu; row = []
        for j in range(nv + 1):
            ph = (math.pi / 2) * j / nv
            row.append(bm.verts.new((-a * math.cos(th), -b * math.sin(th) * math.sin(ph), c * math.sin(th) * math.cos(ph))) if 0 < i < nu else None)
        grid.append(row)
    pl, pr = bm.verts.new((-a, 0, 0)), bm.verts.new((a, 0, 0))
    for i in range(nu):
        for j in range(nv):
            q = [grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]]
            if i == 0: q = [pl, grid[1][j], grid[1][j + 1]]
            elif i == nu - 1: q = [grid[i][j], pr, grid[i][j + 1]]
            bm.faces.new(q)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.faces[:][len(bm.faces) // 2].normal.y > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=t)
    # little back plate so the pull reads as fixed to the front
    plate = _box(-a - 0.004, a + 0.004, -0.0016, 0.0, c - 0.006, c + 0.009, bevel=0.0007, seg=1)
    me = bpy.data.meshes.new('_t'); plate.to_mesh(me); plate.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    return bm

# ------------------------------------------------------------------------------------------------ batching
class _Batch:
    """collects parts per material key in world space and turns each key into one smooth-shaded object"""
    def __init__(s): s.parts = {}
    def add(s, key, bm, M=None):
        if M is not None: bm.transform(M)
        tgt = s.parts.get(key)
        if tgt is None: s.parts[key] = bm; return
        me = bpy.data.meshes.new('_t'); bm.to_mesh(me); bm.free(); tgt.from_mesh(me); bpy.data.meshes.remove(me)
    def flush(s, root, prefix, mats, angle=40):
        objs = []
        for key, bm in s.parts.items():
            bm.normal_update(); o = obj_from_bm(f'{prefix}.{key}', bm, mats[key]); smooth(o, angle)
            md = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); md.mode = 'FACE_AREA'; md.weight = 100; md.keep_sharp = True
            finish(o); adopt(root, o); objs.append(o)
        s.parts = {}; return objs

# ------------------------------------------------------------------------------------------------ cabinet fronts
def _front(B, M, x0, x1, z0, z1, yf, key='indigo', shaker=True, hw=None, hinge='L', knob_z=None, rails=(), face=0.0, hwkey='brass'):
    """one door / drawer front between x0..x1 (gap taken off both sides), z0..z1, its face on the plane y = yf of frame M (looking -y).
    hw: None | 'knob' | 'cup'.  hinge 'L'/'R' puts the knob on the other stile.  face: extra rotation (deg) about Z for panels on other sides."""
    w, h = x1 - x0 - GAP, z1 - z0; D = M @ _T((x0 + x1) / 2, yf, z0) @ _RZ(face)
    B.add(key, _door(w, h, shaker=shaker, rails=rails), D); f = min(0.058, w * 0.3, h * 0.3)
    if hw == 'knob':
        kx = (w / 2 - f / 2) * (1 if hinge == 'L' else -1) if w > 0.2 else 0.0
        B.add(hwkey, _knob(), D @ _T(kx, 0, (h - 0.07) if knob_z is None else knob_z))
    elif hw == 'cup':
        zc = (h - f / 2 - 0.016) if (shaker and h > 0.2) else h / 2 - 0.016
        for cx in ((-w / 4, w / 4) if w > 0.7 else (0.0,)): B.add(hwkey, _cup_pull(), D @ _T(cx, 0, zc))

def _base_units(B, M, x, units, yf, key='indigo', hw=True, shaker=True, hwkey='brass'):
    """lay base units left to right from local x.  unit = (kind, width, *args):
       ('door', w, hinge) full-height door | ('doors', w) pair | ('dl', w, n_drawers, n_doors[, false_fronts[, hinge]]) drawer line over doors |
       ('dr3', w) three-drawer stack | ('skip', w) nothing."""
    zd = F1 - DRAWER; kn, cu = ('knob', 'cup') if hw else (None, None)
    def fr(a, b, z0, z1, sh, h, hinge='L'): _front(B, M, a, b, z0, z1, yf, key, shaker=sh, hw=h, hinge=hinge, hwkey=hwkey)
    for u in units:
        kind, w = u[0], u[1]; a, b = x, x + w; x = b
        if kind == 'door': fr(a, b, F0, F1, shaker, kn, u[2])
        elif kind == 'doors': fr(a, (a + b) / 2, F0, F1, shaker, kn, 'L'); fr((a + b) / 2, b, F0, F1, shaker, kn, 'R')
        elif kind == 'dl':
            nd, n = u[2], u[3]; false = len(u) > 4 and u[4]
            for i in range(nd): fr(a + w * i / nd, a + w * (i + 1) / nd, zd, F1, False, None if false else cu)
            for i in range(n): fr(a + w * i / n, a + w * (i + 1) / n, F0, zd - GAP, shaker, kn, ('L' if i % 2 == 0 else 'R') if n > 1 else (u[5] if len(u) > 5 else 'R'))
        elif kind == 'dr3':
            hm = (zd - GAP - F0 - GAP) / 2
            fr(a, b, zd, F1, False, cu); fr(a, b, F0 + hm + GAP, zd - GAP, shaker, cu); fr(a, b, F0, F0 + hm, shaker, cu)
    return x

# ------------------------------------------------------------------------------------------------ the main kitchen: runs, worktop, sink, tap
SINK_W, SINK_D, SINK_R = 0.76, 0.39, 0.03
def _sink_centre(): return SINK.cx, SINK.y0 + 0.0085 + SINK_D / 2

def _sink_bowl(B, cx, cy, w=SINK_W, d=SINK_D, r=SINK_R, z_top=TOP0, depth=0.195, fil=0.03, drain_r=0.045, key='steel_satin'):
    """undermount bowl hung below a worktop cut-out (inside faces only), bottom dished to a basket strainer"""
    W, D, R = w + 0.008, d + 0.008, r + 0.004; zb = z_top - depth
    prof = [(z_top + 0.002, 0.0), (zb + fil, 0.0)] + [(zb + fil * (1 - math.sin(math.radians(a))), fil * (1 - math.cos(math.radians(a)))) for a in (18, 36, 54, 72, 90)]
    bm = bmesh.new(); rings = [[bm.verts.new((x, y, z)) for x, y in _rrect(cx, cy, W - 2 * i, D - 2 * i, max(R - i, 0.004), 5)] for z, i in prof]; m = len(rings[0])
    for A, C in zip(rings, rings[1:]):
        for k in range(m): bm.faces.new((A[k], A[(k + 1) % m], C[(k + 1) % m], C[k]))
    nd = 20; drain = [bm.verts.new((cx + drain_r * math.cos(2 * math.pi * k / nd), cy + drain_r * math.sin(2 * math.pi * k / nd), zb - 0.004)) for k in range(nd)]
    last = rings[-1]; allv = last + drain; flat = [(v.co.x, v.co.y) for v in allv]
    for a, b, c in geometry.tessellate_polygon([[Vector((v.co.x, v.co.y, 0)) for v in last], [Vector((v.co.x, v.co.y, 0)) for v in drain[::-1]]]):
        idx = [a, b, c]; idx = [i if i < m else m + (nd - 1 - (i - m)) for i in idx]; a, b, c = idx
        cr = (flat[b][0] - flat[a][0]) * (flat[c][1] - flat[a][1]) - (flat[b][1] - flat[a][1]) * (flat[c][0] - flat[a][0])
        if abs(cr) < 1e-12: continue
        if cr < 0: b, c = c, b
        bm.faces.new((allv[a], allv[b], allv[c]))
    B.add(key, bm)
    dr = drain_r; sp = [(dr + 0.006, 0.0008), (dr + 0.004, 0.0022), (dr - 0.003, 0.0022), (dr - 0.007, -0.001), (dr - 0.012, -0.014), (0.013, -0.016), (0.011, -0.007), (0.006, -0.004), (0.0, -0.0035)]
    B.add('steel', _lathe(sp, 20), _T(cx, cy, zb - 0.004))

def _tap(B, x, y, z, key='brass', reach=0.20, rise=0.30, face=0.0):
    """gooseneck kitchen mixer with a side lever; base centre at (x, y, z), spout towards -Y (rotated by `face` degrees about Z)"""
    M = _T(x, y, z) @ _RZ(face); R = reach / 2
    B.add(key, _lathe([(0.0, 0.0), (0.026, 0.0), (0.026, 0.004), (0.0235, 0.007), (0.0225, 0.050), (0.0205, 0.058), (0.0140, 0.066), (0.0128, 0.085), (0.0, 0.085)], 20), M)
    path = [(0, 0, 0.06), (0, 0, rise)] + _arc((0, -R, rise), R, 0, 180, 14, 'yz')[1:] + [(0, -reach, rise - 0.035), (0, -reach, rise - 0.0355), (0, -reach, rise - 0.060)]
    rad = [0.0125] * (len(path) - 2) + [0.0152, 0.0152]
    B.add(key, _sweep(path, rad, 14), M)
    B.add(key, _sweep([(0.018, 0, 0.034), (0.047, 0, 0.034)], 0.0115, 14), M)                                       # lever boss
    B.add(key, _sweep([(0.040, 0, 0.034), (0.052, -0.004, 0.050), (0.060, -0.010, 0.074), (0.064, -0.014, 0.096), (0.065, -0.015, 0.100)], [0.0062, 0.0058, 0.0052, 0.0048, 0.002], 10), M)

def _build_runs(B):
    FN, FE = _frame(NORTH.x0, NORTH.y1, 0), _frame(EAST.x1, EAST.y1, -90)
    LN, LE = NORTH.w, EAST.d; yn, ye = -(NORTH.d - OVER), -(EAST.w - OVER); ep, post = 0.018, 0.06
    sc, hc = SINK.cx - NORTH.x0, HOB.cx - NORTH.x0; xpost = LN + OVER - post; mid = (hc - 0.45) - (sc + 0.45)
    t0, t1 = EAST.y1 - OVEN.y1 - 0.003, EAST.y1 - OVEN.y0 + 0.003                       # appliance tower on the east run (local x)
    # fronts
    _base_units(B, FN, ep, [('door', sc - 0.45 - ep, 'L'), ('dl', 0.9, 2, 2, True), ('dl', mid / 2, 1, 1, False, 'L'), ('dr3', mid / 2), ('dr3', 0.9), ('door', xpost - (hc + 0.45), 'L')], yn)
    _base_units(B, FE, -yn + post, [('dl', t0 - (-yn + post), 1, 2), ('dr3', t1 - t0), ('dl', LE - ep - t1, 2, 2)], ye)
    # end panels + corner post
    B.add('indigo', _box(0, ep, yn, 0, 0, TOP0 - 0.001, bevel=0.0015), FN); B.add('indigo', _box(LE - ep, LE, ye, 0, 0, TOP0 - 0.001, bevel=0.0015), FE)
    x1, y1, g = EAST.x0 + OVER, NORTH.y0 + OVER, 0.0015
    B.add('indigo', _prism([(x1 - post + g, y1), (x1, y1), (x1, y1 - post + g), (x1 + DT, y1 - post + g), (x1 + DT, y1 + DT), (x1 - post + g, y1 + DT)], F0, F1))
    # carcass (only seen through the shadow gaps), open where the sink bowl hangs
    scx, scy = _sink_centre()
    _carcass(B, FN, ep, LN + OVER + DT + 0.0015, yn + DT + 0.0015, 'indigo_in', (sc, scy - SINK_D / 2 - NORTH.y1, scy + SINK_D / 2 - NORTH.y1, SINK_W / 2 + 0.012))
    _carcass(B, FE, 0, LE - ep, ye + DT + 0.0015, 'indigo_in')
    B.add('plinth', _box(ep, LN + OVER + 0.05, yn + 0.05, 0, 0, PLINTH), FN); B.add('plinth', _box(0, LE - ep, ye + 0.05, 0, 0, PLINTH), FE)
    # L-shaped worktop with the sink cut-out
    xw, yN, yf, xf, ys, xE = NORTH.x0 - OVER, NORTH.y1, NORTH.y0 - OVER, EAST.x0 - OVER, EAST.y0 - OVER, EAST.x1
    pts, fl = _fillet([(xw, yN), (xw, yf), (xf, yf), (xf, ys), (xE, ys), (xE, yN)], [0, 0.008, 0.012, 0.008, 0, 0], [True, True, True, True, False, False])
    B.add('quartz', _prism(pts, TOP0, TOP1, holes=[_rrect(scx, scy, SINK_W, SINK_D, SINK_R, 5)], top_r=0.005, bot_r=0.002, exposed=fl, hole_r=0.003))
    _sink_bowl(B, scx, scy); _tap(B, SINK.cx, NORTH.y1 - 0.052, TOP1)
    return FN, FE, t0, t1

# ------------------------------------------------------------------------------------------------ hob + chimney hood
def _hob(B, cx, cy, w, d, z=TOP1, face=0.0, burners=4):
    """built-in gas hob: black glass plate, brass burners with enamel caps, cast-iron pan supports, steel knobs in the middle. -> z of the pan-support top"""
    M = _T(cx, cy, z) @ _RZ(face); zg = 0.008
    B.add('glass', _prism(_rrect(0, 0, w, d, 0.012, 4), 0, zg, top_r=0.002, seg=2), M)
    dx = min(0.20, w / 2 - 0.115); dy = min(0.103, d / 2 - 0.10); spots = [(-dx, dy, 1), (dx, dy, 0), (-dx, -dy, 0), (dx, -dy, 1)] if burners == 4 else [(-dx, 0, 1), (dx, 0, 0)]
    for bx, by, big in spots:
        rb, rc, rk = (0.052, 0.036, 0.030) if big else (0.043, 0.029, 0.023); T = M @ _T(bx, by, zg)
        B.add('steel_satin', _lathe([(rb, 0.0), (rb, 0.004), (rb - 0.003, 0.0065), (rc - 0.002, 0.0065)], 24), T)
        B.add('brass', _lathe([(rc, 0.003), (rc, 0.016), (rc - 0.003, 0.018), (rk - 0.004, 0.018)], 24), T)
        B.add('iron', _lathe([(rk, 0.016), (rk, 0.0215), (rk - 0.004, 0.0245), (0.0, 0.0255)], 24), T)
        s = 0.192
        B.add('iron', _prism(_rrect(0, 0, s, s, 0.022, 4), 0.020, 0.032, holes=[_rrect(0, 0, s - 0.024, s - 0.024, 0.011, 4)], top_r=0.002, seg=2, hole_r=0.002), T)
        for k in range(4):
            Rk = T @ _RZ(90 * k)
            B.add('iron', _box(0.030, s / 2 - 0.004, -0.005, 0.005, 0.021, 0.034, bevel=0.002, seg=1), Rk)
            B.add('iron', _lathe([(0.0, 0.0), (0.0075, 0.0), (0.0065, 0.021), (0.0, 0.021)], 10), Rk @ _T(s / 2 - 0.018, s / 2 - 0.018, 0))
    n = 4 if burners == 4 else 2
    for i in range(n):
        ky = (i - (n - 1) / 2) * 0.075
        B.add('steel_satin', _lathe([(0.0, 0.0), (0.021, 0.0), (0.021, 0.003), (0.0175, 0.005), (0.0165, 0.022), (0.0145, 0.025), (0.0, 0.0255)], 20), M @ _T(0, ky, zg))
        B.add('black', _box(-0.0012, 0.0012, -0.0165, -0.006, 0.0252, 0.0262), M @ _T(0, ky, zg) @ _RZ(-35 if i % 2 else 20))
    return z + zg + 0.034

def _hood(B):
    x0, x1, y0, y1, zb = HOOD.x0 + 0.002, HOOD.x1 - 0.002, HOOD.y0, HOOD.y1, 1.55; cx = (x0 + x1) / 2
    B.add('steel', _box(x0, x1, y0, y1, zb, zb + 0.05, bevel=0.003))
    lo = [(x0 + 0.002, y0 + 0.002, zb + 0.049), (x1 - 0.002, y0 + 0.002, zb + 0.049), (x1 - 0.002, y1, zb + 0.049), (x0 + 0.002, y1, zb + 0.049)]
    hi = [(DUCT.x0 - 0.004, DUCT.y0 - 0.004, 1.75), (DUCT.x1 + 0.004, DUCT.y0 - 0.004, 1.75), (DUCT.x1 + 0.004, y1, 1.75), (DUCT.x0 - 0.004, y1, 1.75)]
    py = _loft([lo, hi], cap_first=True, cap_last=True); bmesh.ops.bevel(py, geom=list(py.edges), offset=0.003, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True); B.add('steel', py)
    B.add('steel', _box(DUCT.x0, DUCT.x1, DUCT.y0, DUCT.y1, 1.748, 2.32, bevel=0.003)); B.add('steel', _box(DUCT.x0 + 0.004, DUCT.x1 - 0.004, DUCT.y0 + 0.004, DUCT.y1, 2.30, CEIL - 0.001, bevel=0.003))
    B.add('graphite', _box(x0 + 0.03, x1 - 0.03, y0 + 0.09, y1 - 0.04, zb - 0.003, zb + 0.002, bevel=0.001, seg=1))
    for i in range(14):                                                                     # baffle-filter slats
        sx = x0 + 0.05 + (x1 - x0 - 0.1) * i / 13; B.add('steel_satin', _box(sx - 0.012, sx + 0.012, y0 + 0.105, y1 - 0.055, zb - 0.0045, zb - 0.002))
    for sx in (x0 + 0.13, x1 - 0.13):
        B.add('spot', _lathe([(0.026, 0.001), (0.026, -0.002), (0.0, -0.002)], 20), _T(sx, y0 + 0.047, zb))
        B.add('steel_satin', _lathe([(0.033, 0.001), (0.033, -0.001), (0.027, -0.001)], 20), _T(sx, y0 + 0.047, zb))
    B.add('glass', _box(cx - 0.085, cx + 0.085, y0 - 0.0012, y0 + 0.002, zb + 0.014, zb + 0.036, bevel=0.0005, seg=1))
    for i in range(4): B.add('steel_satin', _box(cx - 0.06 + i * 0.04 - 0.006, cx - 0.06 + i * 0.04 + 0.006, y0 - 0.0018, y0, zb + 0.022, zb + 0.028))

# ------------------------------------------------------------------------------------------------ wall units, light strips, backsplash
def _led(B, M, a, b, y, z=UP0 + 0.02):
    """LED profile under a wall unit: local x a..b at depth y; aluminium channel + emissive diffuser facing down"""
    B.add('steel_satin', _box(a, b, y - 0.009, y + 0.009, z - 0.008, z), M); B.add('led', _box(a + 0.004, b - 0.004, y - 0.006, y + 0.006, z - 0.0095, z - 0.0075), M)

def _wall_units(B, FN, FE, t0, t1):
    yn, ye, cp, top, zc = -(NORTH.y1 - WALL_N.y0), -(EAST.x1 - WALL_E.x0), 0.035, UP1 - 0.003, UP0 + 0.02
    a0, a1, b0, b1 = WALL_N.x0 - NORTH.x0, HOOD.x0 - NORTH.x0, HOOD.x1 - NORTH.x0, WALL_E.x0 - cp - NORTH.x0
    _front(B, FN, a0, a1, UP0, top, yn, 'oak', hw='knob', hinge='L', knob_z=0.07); _front(B, FN, b0, b1, UP0, top, yn, 'oak', hw='knob', hinge='R', knob_z=0.07)
    e0 = -yn + cp; LE = EAST.d
    for a, b in ((e0, t0), (t0, t1), (t1, LE)):
        _front(B, FE, a, (a + b) / 2, UP0, top, ye, 'oak', hw='knob', hinge='L', knob_z=0.07); _front(B, FE, (a + b) / 2, b, UP0, top, ye, 'oak', hw='knob', hinge='R', knob_z=0.07)
    x1, y1, g = WALL_E.x0, WALL_N.y0, 0.0015
    B.add('oak', _prism([(x1 - cp + g, y1), (x1, y1), (x1, y1 - cp + g), (x1 + DT, y1 - cp + g), (x1 + DT, y1 + DT), (x1 - cp + g, y1 + DT)], UP0, top))
    yb = WALL_N.y0 + DT + 0.0015
    B.add('oak', _box(WALL_N.x0, HOOD.x0, yb, NORTH.y1, zc, UP1, bevel=0.0015)); B.add('oak', _box(HOOD.x1, EAST.x1, yb, NORTH.y1, zc, UP1, bevel=0.0015))
    B.add('oak', _box(WALL_E.x0 + DT + 0.0015, EAST.x1, EAST.y0, yb, zc, UP1, bevel=0.0015))
    _led(B, FN, a0 + 0.03, a1 - 0.03, yn + 0.055); _led(B, FN, b0 + 0.03, b1 - 0.01, yn + 0.055)
    _led(B, FE, e0 + 0.05, t0 - 0.03, ye + 0.055); _led(B, FE, t1 + 0.03, LE - 0.03, ye + 0.055)

def _backsplash(root, name, B, material, th=0.008):
    """Athangudi tile field on the north and east walls (UV mapped: full tiles start in the NE corner and on the worktop)"""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); su, sv = TILE * SHEET[0], TILE * SHEET[1]; top = UP0 + 0.02
    def slab(wall, a, b, z0, z1):
        if wall == 'N': c = [(a, NORTH.y1 - th), (b, NORTH.y1 - th), (b, NORTH.y1), (a, NORTH.y1)]; ua, ub = (a - EAST.x1) / su, (b - EAST.x1) / su
        else: c = [(EAST.x1 - th, b), (EAST.x1 - th, a), (EAST.x1, a), (EAST.x1, b)]; ua, ub = (NORTH.y1 - b) / su, (NORTH.y1 - a) / su
        lo = [bm.verts.new((x, y, z0)) for x, y in c]; hi = [bm.verts.new((x, y, z1)) for x, y in c]
        f = bm.faces.new((lo[0], lo[1], hi[1], hi[0]))
        for lp, uv in zip(f.loops, ((ua, (z0 - TOP1) / sv), (ub, (z0 - TOP1) / sv), (ub, (z1 - TOP1) / sv), (ua, (z1 - TOP1) / sv))): lp[uvl].uv = uv
        for q in ((lo[1], lo[2], hi[2], hi[1]), (lo[3], lo[0], hi[0], hi[3]), (hi[0], hi[1], hi[2], hi[3])):
            for lp in bm.faces.new(q).loops: lp[uvl].uv = (0.0, 0.0)
    slab('N', NORTH.x0, WALL_N.x0, TOP1, 1.10); slab('N', WALL_N.x0, HOOD.x0, TOP1, top); slab('N', HOOD.x0, HOOD.x1, TOP1, 1.70); slab('N', HOOD.x1, EAST.x1, TOP1, top)
    slab('E', EAST.y0, NORTH.y1 - th, TOP1, top)
    o = obj_from_bm(f'{name}.backsplash', bm, material); adopt(root, o)
    # slim brass edge trims where the tile field ends in the open
    B.add('brass', _box(NORTH.x0 - 0.003, WALL_N.x0, NORTH.y1 - th - 0.001, NORTH.y1, 1.10, 1.103)); B.add('brass', _box(NORTH.x0 - 0.003, NORTH.x0, NORTH.y1 - th - 0.001, NORTH.y1, TOP1, 1.10))
    B.add('brass', _box(EAST.x1 - th - 0.001, EAST.x1, EAST.y0 - 0.003, EAST.y0, TOP1, top))
    return o

# ------------------------------------------------------------------------------------------------ oven tower, fridge, pantry, island
def _bar_handle(B, M, p0, p1, out, r=0.009, standoff=0.034, inset=0.05, key='steel_satin'):
    """straight bar handle from p0 to p1 (points on the door face, local to M) standing `standoff` off the face along the unit vector `out`"""
    p0, p1, out = Vector(p0), Vector(p1), Vector(out); ax = (p1 - p0).normalized(); a, b = p0 + out * standoff, p1 + out * standoff
    path = [a - ax * r * 0.55, a - ax * r * 0.42, a, b, b + ax * r * 0.42, b + ax * r * 0.55]; B.add(key, _sweep(path, [r * 0.45, r * 0.85, r, r, r * 0.85, r * 0.45], 14), M)
    for q in (p0 + ax * inset, p1 - ax * inset): B.add(key, _sweep([q - out * 0.001, q + out * standoff], r * 0.72, 12), M)

def _tower(B, FE, t0, t1):
    """built-in compact oven in an oak housing that stands on the east worktop, with an open shelf above it"""
    yf, th, pt = -(EAST.x1 - OVEN.x0), 0.008, 0.018; yh = yf + 0.022; z0, z1, xc = TOP1, UP0 - 0.003, (t0 + t1) / 2; zo0, zo1 = 0.9515, 1.2985
    for a, b in ((t0, t0 + pt), (t1 - pt, t1)): B.add('oak', _box(a, b, yh, -th, z0, z1, bevel=0.0015), FE)
    B.add('oak', _box(t0 + pt, t1 - pt, yh, -th, z1 - pt, z1, bevel=0.0015), FE); B.add('oak', _box(t0 + pt, t1 - pt, yh, -th, zo1 + 0.007, zo1 + 0.007 + pt, bevel=0.0015), FE)
    B.add('oak', _box(t0 + pt, t1 - pt, yh + 0.284, yh + 0.296, zo1 + 0.007 + pt, z1 - pt), FE)                      # back of the open shelf
    B.add('oak', _box(t0 + pt, t1 - pt, yh + 0.004, yh + 0.022, z0, zo0 - 0.0035, bevel=0.001, seg=1), FE)
    B.add('graphite', _box(t0 + 0.03, t1 - 0.03, yh + 0.001, -0.03, zo0, zo1 + 0.004), FE)
    B.add('glass', _box(t0 + 0.0045, t1 - 0.0045, yf, yh - 0.0005, zo0, zo1, bevel=0.002), FE)
    zs = zo1 - 0.066                                                                                                   # control band / door split
    B.add('steel_satin', _box(t0 + 0.0045, t1 - 0.0045, yf - 0.0008, yf + 0.001, zs - 0.0012, zs + 0.0012), FE)
    _bar_handle(B, FE, (xc - 0.235, yf, zs - 0.036), (xc + 0.235, yf, zs - 0.036), (0, -1, 0), r=0.0075, standoff=0.032, inset=0.045)
    for kx in (xc - 0.225, xc + 0.225):
        B.add('steel_satin', _lathe([(0.0, 0.0), (0.017, 0.0), (0.017, 0.002), (0.0145, 0.004), (0.0135, 0.016), (0.012, 0.018), (0.0, 0.0185)], 18), FE @ _T(kx, yf, zs + 0.033) @ _RX(90))
    return dict(yf=yf, yh=yh, xc=xc, zs=zs, shelf_z=zo1 + 0.007 + pt, shelf_top=z1 - pt)

def _clock(root, name, FE, tw, strength=1.5):
    """small glowing clock on the oven's control band (own UV-mapped object)"""
    path = make_clock_image()
    if not path: return None
    m = bpy.data.materials.get('Kitchen oven clock')
    if not m:
        m, nt, p = _new('Kitchen oven clock'); t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True)
        p.inputs['Base Color'].default_value = (0.004, 0.004, 0.005, 1); p.inputs['Roughness'].default_value = 0.05
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0; nt.links.new(t.outputs['Color'], mx.inputs[6]); mx.inputs[7].default_value = (1.0, 0.62, 0.30, 1)
        nt.links.new(mx.outputs[2], p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = strength
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); w, h = 0.076, 0.0285; y = tw['yf'] - 0.0006; z = tw['zs'] + 0.033
    f = bm.faces.new([bm.verts.new(FE @ Vector(c)) for c in ((tw['xc'] - w / 2, y, z - h / 2), (tw['xc'] + w / 2, y, z - h / 2), (tw['xc'] + w / 2, y, z + h / 2), (tw['xc'] - w / 2, y, z + h / 2))])
    for lp, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[uvl].uv = uv
    bm.normal_update()
    if (FE.to_3x3() @ Vector((0, -1, 0))).dot(f.normal) < 0:
        bmesh.ops.reverse_faces(bm, faces=[f])
    o = obj_from_bm(f'{name}.oven clock', bm, m); adopt(root, o); return o

def _fridge(B):
    """free-standing bottom-freezer fridge, brushed steel doors facing east, graphite cabinet"""
    F = _frame(FRIDGE.x0, FRIDGE.y0, 90); w, d, h = FRIDGE.d, FRIDGE.w, 1.9; dt = 0.064; split = 0.704
    B.add('graphite', _box(0.004, w - 0.004, -(d - dt - 0.008), -0.025, 0.045, h - 0.012, bevel=0.006), F)
    B.add('black', _box(0.03, w - 0.03, -(d - 0.10), -0.05, 0.0, 0.05), F); B.add('rubber', _box(0.012, w - 0.012, -(d - dt + 0.002), -(d - dt - 0.010), 0.07, h - 0.02), F)
    for z0, z1 in ((0.055, split - 0.004), (split + 0.004, h - 0.006)):
        B.add('steel', _prism(_rrect(w / 2, -d + dt / 2, w - 0.008, dt, 0.012, 4), z0, z1, top_r=0.004, bot_r=0.004, seg=2), F)
    hx = 0.062
    _bar_handle(B, F, (hx, -d, 0.80), (hx, -d, 1.40), (0, -1, 0), r=0.0095, standoff=0.031); _bar_handle(B, F, (hx, -d, 0.36), (hx, -d, 0.66), (0, -1, 0), r=0.0095, standoff=0.031)
    B.add('graphite', _box(w - 0.075, w - 0.012, -d + 0.006, -d + 0.058, h - 0.008, h + 0.005, bevel=0.003), F)
    B.add('glass', _box(w / 2 - 0.05, w / 2 + 0.05, -d - 0.0008, -d + 0.002, 1.50, 1.545, bevel=0.0004, seg=1), F)

def _pantry(B):
    """tall oak larder: two long lower doors with a mid rail on the worktop line, two top doors on the wall-unit line"""
    F = _frame(PANTRY.x0, PANTRY.y0, 90); w, d, h = PANTRY.d, PANTRY.w, UP1; yc = -(d - DT - 0.0015); pt = 0.018
    for a, b in ((0, pt), (w - pt, w)): B.add('oak', _box(a, b, yc, 0, 0, h, bevel=0.0015), F)
    B.add('oak', _box(pt, w - pt, yc, 0, PLINTH, h, bevel=0.001, seg=1), F); B.add('plinth', _box(pt, w - pt, -(d - 0.07), 0, 0, PLINTH), F)
    for i, hinge in enumerate('LR'):
        a, b = w * i / 2, w * (i + 1) / 2
        _front(B, F, a, b, F0, UP0 - GAP, -d, 'oak', hw='knob', hinge=hinge, knob_z=1.02 - F0, rails=(0.885 - F0,))
        _front(B, F, a, b, UP0, h - 0.003, -d, 'oak', hw='knob', hinge=hinge, knob_z=0.07)

def _island(B):
    """island: oak shaker fronts to the north (working side), panelled ends and back, quartz top with a 27 cm seating overhang to the south"""
    F = _frame(ISLAND.x1, ISLAND.y0, 180); L, D = ISLAND.w, ISLAND.d; yf, yb = -(D - OVER), -0.27; xa, xb = OVER, L - OVER; u = (xb - xa - 2 * DT) / 4
    _base_units(B, F, xa + DT, [('dl', u, 1, 1, False, 'R'), ('dr3', u), ('dr3', u), ('dl', u, 1, 1, False, 'L')], yf, key='oak')
    for x, rot in ((xa, -90), (xb, 90)): B.add('oak', _door(yb - yf, F1 - F0), F @ _T(x, (yf + yb) / 2, F0) @ _RZ(rot))
    for i in range(4): B.add('oak', _door(u - GAP, F1 - F0), F @ _T(xa + DT + u * (i + 0.5), yb, F0) @ _RZ(180))
    g = 0.0015
    B.add('oak', _box(xa + DT + g, xb - DT - g, yf + DT + g, yb - DT - g, PLINTH, TOP0 - 0.001), F); B.add('plinth', _box(xa + 0.045, xb - 0.045, yf + 0.05, yb - 0.045, 0, PLINTH), F)
    B.add('quartz', _prism(_rrect(ISLAND.cx, ISLAND.cy, L + 2 * OVER, D + 2 * OVER, 0.012, 4), TOP0, TOP1, top_r=0.005, bot_r=0.002))
    # brass foot rail under the overhang
    zr, yr = 0.21, yb + 0.085; B.add('brass', _sweep([(xa + 0.16, yr, zr), (xb - 0.16, yr, zr)], 0.014, 16), F)
    for x in (xa + 0.16, L / 2, xb - 0.16):
        B.add('brass', _sweep([(x, yb - 0.001, zr), (x, yr, zr)], 0.009, 12), F); B.add('brass', _lathe([(0.0, 0.0), (0.02, 0.0), (0.02, 0.003), (0.012, 0.006), (0.0, 0.006)], 16), F @ _T(x, yb, zr) @ _RX(-90))
    for x in (xa + 0.16, xb - 0.16): B.add('brass', _lathe([(0.0, 0.0), (0.0165, 0.0), (0.0165, 0.004), (0.012, 0.008), (0.0, 0.009)], 16), F @ _T(x, yr, zr) @ _RY(90 if x > L / 2 else -90))
    return F

# ------------------------------------------------------------------------------------------------ worktop accessories
def glaze_material(name, color, rough=0.16):
    """glazed stoneware: glossy coat over a slightly mottled body"""
    m = bpy.data.materials.get(name)
    if m: return m
    m, nt, p = _new(name); c = col(color); vec = _obj_coords(nt)
    nt.links.new(_ramp(nt, _noise(nt, vec, 55.0, 4.0, 0.6), [(0.3, tuple(v * 0.80 for v in c)), (0.62, c), (0.85, tuple(min(1, v * 1.10) for v in c))]), p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = rough; p.inputs['Coat Weight'].default_value = 0.6; p.inputs['Coat Roughness'].default_value = 0.06
    return m

def peel_material(name, color, color2=None, rough=0.42, pores=0.25, scale=700.0):
    """fruit skin: two-tone mottling + pore bump"""
    m = bpy.data.materials.get(name)
    if m: return m
    m, nt, p = _new(name); c = col(color); c2 = col(color2) if color2 else tuple(v * 0.8 for v in c); vec = _obj_coords(nt)
    nt.links.new(_ramp(nt, _noise(nt, vec, 38.0, 3.0), [(0.32, c2), (0.62, c)]), p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = rough; p.inputs['Subsurface Weight'].default_value = 0.08; p.inputs['Subsurface Radius'].default_value = (0.01, 0.006, 0.003); p.inputs['Subsurface Scale'].default_value = 0.4
    _bump(nt, p, _noise(nt, vec, scale, 1.0), pores, 0.0005)
    return m

def make_towel_image(force=False):
    """block-printed cotton tea towel (ivory ground, indigo buti, terracotta end stripes) -> path or None"""
    path = os.path.join(GEN, 'blockprint_towel.png')
    if os.path.exists(path) and not force: return path
    try: from PIL import Image, ImageDraw
    except Exception: return None
    os.makedirs(GEN, exist_ok=True); W, H, SS = 320, 896, 3; im = Image.new('RGB', (W * SS, H * SS), _hexrgb('#f1eadb')); d = ImageDraw.Draw(im); rng = random.Random(11)
    ind, ter, och = _hexrgb('#2b3f63'), _hexrgb('#c17a58'), _hexrgb('#cb9a3f'); U = lambda v: v * SS
    def buti(cx, cy, s):
        j = lambda: rng.uniform(-0.6, 0.6)
        for k in range(4):
            a = k * math.pi / 2 + math.pi / 4; px, py = cx + math.cos(a) * s * 0.62 + j(), cy + math.sin(a) * s * 0.62 + j()
            d.ellipse([U(px - s * 0.36), U(py - s * 0.36), U(px + s * 0.36), U(py + s * 0.36)], fill=ind)
        d.ellipse([U(cx - s * 0.26), U(cy - s * 0.26), U(cx + s * 0.26), U(cy + s * 0.26)], fill=och)
        d.line([U(cx), U(cy + s * 0.5), U(cx + j()), U(cy + s * 1.5)], fill=ind, width=int(U(1.6)))
    step = 40
    for r, y in enumerate(range(110, H - 100, step)):
        for x in range(20 + (step // 2 if r % 2 else 0), W, step): buti(x, y, 7.5)
    for y0 in (22, H - 62):
        d.rectangle([0, U(y0), U(W), U(y0 + 16)], fill=ter); d.rectangle([0, U(y0 + 22), U(W), U(y0 + 26)], fill=ind); d.rectangle([0, U(y0 + 32), U(W), U(y0 + 40)], fill=och)
    im.resize((W, H), Image.LANCZOS).save(path); return path

def _accessory_materials():
    A = {}
    A['brass_hammered'] = bpy.data.materials.get('Kitchen hammered brass')
    if not A['brass_hammered']:
        m = metal_material('Kitchen hammered brass', (0.80, 0.56, 0.21), rough=0.22, rough_var=0.06); nt, p = m.node_tree, P(m)
        v = nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 85.0; nt.links.new(_obj_coords(nt), v.inputs['Vector']); _bump(nt, p, v.outputs['Distance'], 0.35, 0.0012); A['brass_hammered'] = m
    for k, c in (('terra', '#c17a58'), ('ochre', '#cb9a3f'), ('sage', '#8f9c7c'), ('ivory', '#f1eadb'), ('teal', '#1f5257'), ('blush', '#dcb5a3')): A['glaze_' + k] = glaze_material('Kitchen glaze ' + k, c)
    A['enamel'] = mat('Kitchen kettle enamel', '#1f5257', 0.14, 0.0, Coat_Weight=1.0, Coat_Roughness=0.04)
    A['terracotta'] = add_bump(mat('Kitchen terracotta', '#b9663f', 0.88), scale=260.0, strength=0.35, distance=0.0012, detail=4.0)
    A['soil'] = add_bump(mat('Kitchen potting soil', '#2a1d14', 1.0), scale=120.0, strength=0.8, distance=0.004, detail=5.0)
    A['leaf'] = mat('Kitchen basil leaf', '#3f6f2c', 0.42, 0.0, Subsurface_Weight=0.15, Sheen_Weight=0.2); P(A['leaf']).inputs['Subsurface Radius'].default_value = (0.02, 0.05, 0.01); P(A['leaf']).inputs['Subsurface Scale'].default_value = 0.05
    A['stem'] = mat('Kitchen herb stem', '#6e8f3e', 0.6)
    A['orange'] = peel_material('Kitchen orange peel', '#e2801f', '#d96c12', 0.45, 0.3, 900.0)
    A['pome'] = peel_material('Kitchen pomegranate', '#a3262a', '#c2603a', 0.3, 0.08, 300.0)
    A['lime'] = peel_material('Kitchen lime', '#7fa02e', '#5c8424', 0.4, 0.22, 1000.0)
    A['lemon'] = peel_material('Kitchen lemon', '#e6c63c', '#d9b02a', 0.42, 0.25, 900.0)
    A['calyx'] = mat('Kitchen fruit calyx', '#5a4a26', 0.8)
    A['paper'] = mat('Kitchen book pages', '#e9e0cc', 0.9)
    for k, c in (('maroon', '#7a2e3a'), ('tealb', '#2a6a6c'), ('ochreb', '#cb9a3f'), ('indigob', '#2b3f63')): A['book_' + k] = add_bump(mat('Kitchen book cloth ' + k, c, 0.85, 0.0, Sheen_Weight=0.3), scale=900.0, strength=0.2, distance=0.0004)
    tw = bpy.data.materials.get('Kitchen block-print towel')
    if not tw:
        tw, nt, p = _new('Kitchen block-print towel'); path = make_towel_image(); p.inputs['Roughness'].default_value = 0.92; p.inputs['Sheen Weight'].default_value = 0.35; p.inputs['Sheen Roughness'].default_value = 0.5
        if path:
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True); t.extension = 'EXTEND'; nt.links.new(t.outputs['Color'], p.inputs['Base Color'])
        else: p.inputs['Base Color'].default_value = (*col('#f1eadb'), 1)
        w = nt.nodes.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 420.0; w.inputs['Distortion'].default_value = 0.6; nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['UV'], w.inputs['Vector']); _bump(nt, p, w.outputs['Fac'], 0.25, 0.0004)
    A['towel'] = tw
    return A

def _uvsphere(r, u=20, v=12):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r); return bm
def _fruit(kind, r, rng):
    """-> [(key, bmesh)] for one fruit of radius r centred on the origin, stem up"""
    bm = _uvsphere(r); parts = []
    for vv in bm.verts:
        x, y, z = vv.co; ang = math.acos(max(-1, min(1, z / r))); top = math.exp(-(ang / 0.24) ** 2); bot = math.exp(-((math.pi - ang) / 0.24) ** 2)
        if kind == 'orange': vv.co = (x, y, z * 0.93 - r * (0.10 * top + 0.03 * bot))
        elif kind == 'pome':
            k = 1 + 0.035 * math.cos(6 * math.atan2(y, x)) * math.sin(ang); vv.co = (x * k, y * k, z * 0.95 + r * 0.03 * bot)
        else:
            e = 1.16 if kind == 'lime' else 1.28; vv.co = (x, y, z * e + r * (0.13 * top - 0.10 * bot))
    parts.append(({'orange': 'orange', 'pome': 'pome', 'lime': 'lime', 'lemon': 'lemon'}[kind], bm))
    if kind == 'orange': parts.append(('calyx', _lathe([(0.0, r * 0.845), (r * 0.085, r * 0.84), (r * 0.06, r * 0.86), (0.0, r * 0.865)], 8)))
    if kind == 'pome':
        cr = bmesh.new(); n = 12; k = r / 0.042
        r0 = [cr.verts.new((0.0085 * k * math.cos(2 * math.pi * i / n), 0.0085 * k * math.sin(2 * math.pi * i / n), r * 0.93)) for i in range(n)]
        r1 = [cr.verts.new((0.0095 * k * math.cos(2 * math.pi * i / n), 0.0095 * k * math.sin(2 * math.pi * i / n), r * 0.93 + 0.008 * k)) for i in range(n)]
        r2 = [cr.verts.new(((0.0155 if i % 2 else 0.0115) * k * math.cos(2 * math.pi * i / n), (0.0155 if i % 2 else 0.0115) * k * math.sin(2 * math.pi * i / n), r * 0.93 + (0.021 if i % 2 else 0.012) * k)) for i in range(n)]
        for A_, B_ in ((r0, r1), (r1, r2)):
            for i in range(n): cr.faces.new((A_[i], A_[(i + 1) % n], B_[(i + 1) % n], B_[i]))
        parts.append(('pome', cr))
    return parts

def _settle(items, inner):
    """drop spheres (rho, angle_deg, r) one after another into a bowl whose inside section is `inner` [(r, z)] -> [(x, y, z, r)]"""
    segs = list(zip(inner, inner[1:])); placed = []
    def dist(p, a, b):
        ax, ay = a; bx, by = b; px, py = p; dx, dy = bx - ax, by - ay; t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy + 1e-12))); return math.hypot(px - ax - t * dx, py - ay - t * dy)
    for rho, ang, r in items:
        lo, hi = min(z for _, z in inner), max(z for _, z in inner) + 0.3
        for _ in range(30):
            mid = (lo + hi) / 2; ok = all(dist((rho, mid), a, b) >= r and dist((-rho, mid), a, b) >= r for a, b in segs)
            if ok: hi = mid
            else: lo = mid
        x, y, z = rho * math.cos(math.radians(ang)), rho * math.sin(math.radians(ang)), hi
        for px, py, pz, pr in placed:
            d = math.hypot(x - px, y - py)
            if d < r + pr: z = max(z, pz + math.sqrt(max(0.0, (r + pr) ** 2 - d * d)))
        placed.append((x, y, z, r))
    return placed

def _fruit_bowl(B, x, y, z, rng):
    outer = [(0.0, 0.0), (0.062, 0.0), (0.064, 0.003), (0.060, 0.012), (0.058, 0.016), (0.085, 0.022), (0.120, 0.040), (0.145, 0.064), (0.158, 0.086), (0.161, 0.090), (0.160, 0.093), (0.156, 0.092)]
    inner = [(0.142, 0.068), (0.117, 0.045), (0.083, 0.028), (0.040, 0.021), (0.0, 0.020)]
    B.add('brass_hammered', _lathe(outer + inner, 40), _T(x, y, z))
    items = [('orange', 0.088, 15, 0.037), ('pome', 0.082, 88, 0.044), ('orange', 0.090, 160, 0.036), ('lime', 0.100, 215, 0.027), ('pome', 0.085, 270, 0.042), ('lime', 0.102, 330, 0.026),
             ('orange', 0.012, 40, 0.037), ('lime', 0.052, 200, 0.027), ('lemon', 0.047, 320, 0.028)]
    spots = _settle([(rho, a, r * (1.18 if k in ('lime', 'lemon') else 1.0)) for k, rho, a, r in items], [(0.156, 0.092)] + inner)
    for (kind, _, _, r), (fx, fy, fz, _) in zip(items, spots):
        R = Matrix.Rotation(rng.uniform(0, 6.28), 4, 'Z') @ Matrix.Rotation(rng.uniform(0.2, 1.4) if kind != 'pome' else rng.uniform(0.2, 0.7), 4, 'X')
        for key, bm in _fruit(kind, r, rng): B.add(key, bm, _T(x + fx, y + fy, z + fz) @ R)

def _jar(B, x, y, z, r, h, glaze, lid='oak'):
    body = [(0.0, 0.0), (r - 0.007, 0.0), (r - 0.002, 0.002), (r, 0.008), (r, h - 0.016), (r - 0.003, h - 0.006), (r - 0.008, h - 0.001), (r - 0.012, h), (r - 0.014, h - 0.004), (0.0, h - 0.004)]
    B.add(glaze, _lathe(body, 28), _T(x, y, z))
    lr = r - 0.004; B.add(lid, _lathe([(0.0, h - 0.002), (lr, h - 0.002), (lr + 0.002, h + 0.002), (lr + 0.002, h + 0.014), (lr - 0.002, h + 0.018), (0.012, h + 0.0185), (0.0115, h + 0.024), (0.016, h + 0.032), (0.014, h + 0.039), (0.0, h + 0.041)], 28), _T(x, y, z))

def _leaf(L, W, droop=0.22, cup=0.25, nu=6, nv=2):
    """ovate basil-like leaf from the origin along +X, upper face +Z"""
    bm = bmesh.new(); rows = []
    for i in range(nu + 1):
        u = i / nu; w = max(W * math.sin(math.pi * min(1.0, u * 0.97 + 0.03) ** 0.72) ** 0.85 / 2, 0.0006)
        rows.append([bm.verts.new((u * L, (j / nv) * w, -droop * L * u * u - cup * (j / nv) ** 2 * w + 0.12 * W * math.sin(math.pi * u))) for j in range(-nv, nv + 1)])
    for a, b in zip(rows, rows[1:]):
        for j in range(2 * nv): bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
    return bm

def _herb(B, x, y, z, rng):
    """basil in a terracotta pot with saucer"""
    T = _T(x, y, z)
    B.add('terracotta', _lathe([(0.0, 0.0), (0.078, 0.0), (0.080, 0.003), (0.080, 0.010), (0.076, 0.013), (0.070, 0.008), (0.0, 0.008)], 28), T)
    pot = [(0.0, 0.008), (0.048, 0.008), (0.050, 0.010), (0.066, 0.108), (0.071, 0.110), (0.072, 0.128), (0.070, 0.131), (0.064, 0.131), (0.063, 0.127), (0.060, 0.112), (0.0, 0.112)]
    B.add('terracotta', _lathe(pot, 28), T); B.add('soil', _lathe([(0.061, 0.110), (0.058, 0.116), (0.03, 0.119), (0.0, 0.120)], 20), T)
    for s in range(9):
        a = rng.uniform(0, 6.28); r0 = rng.uniform(0.0, 0.035); hgt = rng.uniform(0.11, 0.21); lean = rng.uniform(0.01, 0.05) * (0.5 + r0 / 0.035); la = a + rng.uniform(-0.6, 0.6)
        base = Vector((r0 * math.cos(a), r0 * math.sin(a), 0.117)); path = [base + Vector((lean * math.cos(la) * t * t, lean * math.sin(la) * t * t, hgt * t)) for t in (0, 0.25, 0.5, 0.75, 1.0)]
        B.add('stem', _sweep(path, [0.0022, 0.002, 0.0018, 0.0015, 0.0011], 6, caps=False), T)
        nodes = 4 if hgt > 0.15 else 3; az = rng.uniform(0, 180)
        for k in range(nodes):
            t = 0.35 + 0.65 * k / (nodes - 1); p = base + Vector((lean * math.cos(la) * t * t, lean * math.sin(la) * t * t, hgt * t)); size = (0.75 + 0.5 * (1 - abs(t - 0.6))) * rng.uniform(0.8, 1.1) * (0.62 if k == nodes - 1 else 1.0)
            for side in (0, 180):
                B.add('leaf', _leaf(0.052 * size, 0.034 * size, droop=rng.uniform(0.1, 0.4)), T @ _T(*p) @ _RZ(az + 90 * k + side + rng.uniform(-18, 18)) @ _RY(-rng.uniform(15, 48)))

def _paddle_board(B, M, key='teak', w=0.25, l=0.36, t=0.02):
    """paddle chopping board lying in its local XY plane (length +Y, handle at the far end), thickness +Z"""
    hw = 0.024; top = l + 0.11
    pts, _ = _fillet([(-w / 2, 0), (w / 2, 0), (w / 2, l), (hw, l), (hw, top), (-hw, top), (-hw, l), (-w / 2, l)], [0.03, 0.03, 0.04, 0.012, 0.0235, 0.0235, 0.012, 0.04], n=5)
    hole = [(0.008 * math.cos(2 * math.pi * k / 12), top - 0.028 + 0.008 * math.sin(2 * math.pi * k / 12)) for k in range(12)]
    B.add(key, _prism(pts, 0, t, holes=[hole], top_r=0.004, bot_r=0.004, seg=2, hole_r=0.002), M)
    return top

def _kettle(B, x, y, z, face=0.0):
    """stove-top enamel kettle, spout along local +X"""
    T = _T(x, y, z) @ _RZ(face)
    B.add('enamel', _lathe([(0.0, 0.0), (0.084, 0.0), (0.094, 0.005), (0.100, 0.020), (0.0995, 0.058), (0.091, 0.094), (0.072, 0.117), (0.050, 0.127), (0.0475, 0.1305), (0.046, 0.1345), (0.031, 0.1425), (0.011, 0.1465), (0.0, 0.147)], 32), T)
    B.add('steel_satin', _lathe([(0.0495, 0.1262), (0.0505, 0.1285), (0.0490, 0.1310), (0.0470, 0.1310)], 32), T)
    B.add('black', _lathe([(0.0, 0.146), (0.0065, 0.146), (0.0075, 0.152), (0.0145, 0.158), (0.0155, 0.165), (0.010, 0.172), (0.0, 0.1735)], 16), T)
    B.add('enamel', _sweep([(0.070, 0, 0.038), (0.104, 0, 0.050), (0.129, 0, 0.076), (0.145, 0, 0.106), (0.155, 0, 0.127), (0.157, 0, 0.131)], [0.0200, 0.0170, 0.0138, 0.0115, 0.0102, 0.0100], 14), T)
    arch = [(0.060, 0, 0.118)] + _arc((0, 0, 0.135), 0.085, 22, 158, 12, 'xz') + [(-0.060, 0, 0.118)]
    B.add('steel_satin', _sweep(arch, 0.0042, 8, squash=2.2), T); B.add('teak_dark', _sweep(_arc((0, 0, 0.135), 0.085, 62, 118, 8, 'xz'), [0.008] + [0.0105] * 7 + [0.008], 12), T)

def _soap(B, x, y, z):
    T = _T(x, y, z)
    B.add('glaze_ivory', _lathe([(0.0, 0.0), (0.030, 0.0), (0.033, 0.004), (0.033, 0.094), (0.029, 0.110), (0.015, 0.121), (0.014, 0.131), (0.0, 0.131)], 24), T)
    B.add('brass', _lathe([(0.0165, 0.129), (0.0165, 0.140), (0.007, 0.143), (0.0045, 0.170), (0.0, 0.170)], 16), T)
    B.add('brass', _sweep([(0, 0.004, 0.170), (0, -0.036, 0.170), (0, -0.045, 0.166), (0, -0.047, 0.158)], [0.0058, 0.0048, 0.0042, 0.0040], 10), T)

def _book(B, M, w, d, t, cover):
    """book lying flat: spine along local X on the y = 0 side"""
    c = 0.0025; B.add(cover, _box(0, w, 0, d, 0, c, bevel=0.0008, seg=1), M); B.add(cover, _box(0, w, 0, d, t - c, t, bevel=0.0008, seg=1), M); B.add(cover, _box(0, w, 0, c, c * 0.4, t - c * 0.4, bevel=0.0008, seg=1), M)
    B.add('paper', _box(0.004, w - 0.004, c, d - 0.004, c, t - c), M)

def _towel(root, name, FE, tw, material, width=0.21, front=0.25, back=0.15):
    """block-print tea towel folded over the oven handle (own UV-mapped object)"""
    yb, zb, rb = tw['yf'] - 0.032, tw['zs'] - 0.036, 0.0075 + 0.0035; x0 = tw['xc'] + 0.045; nx = 16; rng = random.Random(5)
    sec = [(yb - rb, zb - front + front * i / 12) for i in range(12)] + [(yb + rb * math.cos(math.radians(a)), zb + rb * math.sin(math.radians(a))) for a in range(180, -1, -30)] + [(yb + rb, zb - back * i / 7) for i in range(1, 8)]
    s = [0.0]
    for a, b in zip(sec, sec[1:]): s.append(s[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); grid = []; ph = [rng.uniform(0, 6.28) for _ in range(3)]
    for j, (y, z) in enumerate(sec):
        hang = max(0.0, zb - z) / front; side = -1 if j < 12 else 1; row = []
        for i in range(nx + 1):
            u = i / nx; fold = 0.006 * hang ** 0.8 * (math.sin(u * 9.0 + ph[0]) + 0.6 * math.sin(u * 17.0 + ph[1] + hang * 2)) + 0.004 * hang; sag = 0.004 * hang * math.sin(u * math.pi)
            row.append((bm.verts.new(FE @ Vector((x0 + (u - 0.5) * width * (1 - 0.05 * hang), y + side * (fold + (0.002 if side > 0 else 0.0)), z - sag))), (u, s[j] / s[-1])))
        grid.append(row)
    for a, b in zip(grid, grid[1:]):
        for i in range(nx):
            f = bm.faces.new((a[i][0], a[i + 1][0], b[i + 1][0], b[i][0]))
            for lp, q in zip(f.loops, (a[i], a[i + 1], b[i + 1], b[i])): lp[uvl].uv = q[1]
    o = obj_from_bm(f'{name}.tea towel', bm, material); smooth(o, 60)
    md = o.modifiers.new('solid', 'SOLIDIFY'); md.thickness = 0.0028; md.offset = 0.0; finish(o); smooth(o, 60); adopt(root, o); return o

def _accessories(B, FN, FE, FI, tw, pan_z):
    rng = random.Random(13)
    bx, by = plan_xy(950, 598); _fruit_bowl(B, bx, by, TOP1, rng)
    jx = EAST.x1 - 0.165
    for jy, r, h, g in ((6.985, 0.058, 0.205, 'glaze_terra'), (6.835, 0.053, 0.170, 'glaze_ochre'), (6.697, 0.048, 0.138, 'glaze_sage')): _jar(B, jx + rng.uniform(-0.006, 0.006), jy, TOP1, r, h, g)
    hx, hy = plan_xy(1105, 560); _herb(B, hx, hy, TOP1, rng)
    # paddle board leaning on the backsplash between sink and hob
    tilt = 8.0; top = 0.47; yw = NORTH.y1 - 0.008; bxw = WALL_N.cx - (WALL_N.cx - (WALL_N.x0 + HOOD.x0) / 2) ; bxw = (WALL_N.x0 + HOOD.x0) / 2 - 0.02
    _paddle_board(B, _T(bxw, yw - top * math.sin(math.radians(tilt)) - 0.001, TOP1) @ _RX(90 - tilt), 'teak')
    _kettle(B, HOB.cx - min(0.20, HOB.w / 2 - 0.115), HOB.cy + min(0.103, HOB.d / 2 - 0.10), pan_z, face=-140)
    _soap(B, SINK.cx + 0.17, NORTH.y1 - 0.058, TOP1)
    # open shelf above the oven: a few cookbooks lying flat and two small bowls
    sz = tw['shelf_z']; sx = tw['xc'] - 0.275; sy = tw['yh'] + 0.02; zz = sz
    for w, d, t, c, dx, rot in ((0.255, 0.20, 0.030, 'book_maroon', 0.0, 0.0), (0.235, 0.185, 0.026, 'book_tealb', 0.012, 2.5), (0.215, 0.17, 0.022, 'book_ochreb', 0.004, -3.0)):
        _book(B, FE @ _T(sx + dx, sy, zz) @ _RZ(rot), w, d, t, c); zz += t
    bowl = lambda r, hh: [(0.0, 0.0), (r * 0.42, 0.0), (r * 0.45, 0.004), (r * 0.82, hh * 0.55), (r, hh), (r - 0.003, hh + 0.001), (r * 0.80, hh * 0.56), (r * 0.42, 0.008), (0.0, 0.007)]
    B.add('glaze_ivory', _lathe(bowl(0.066, 0.058), 28), FE @ _T(tw['xc'] + 0.17, tw['yh'] + 0.10, sz)); B.add('glaze_blush', _lathe(bowl(0.066, 0.058), 28), FE @ _T(tw['xc'] + 0.172, tw['yh'] + 0.101, sz + 0.021))

# ------------------------------------------------------------------------------------------------ public builders
def build_kitchen(name='Kitchen fitout', accessories=True, lights=True, led_strength=30.0):
    """Build the whole fitted kitchen at its real position (Blender metres, z up) and return the root Empty (at the origin; do not move it).
    accessories: fruit bowl, jars, herb, boards, kettle, soap, books.  lights: under-cabinet LED strips, hood spots and oven clock emit
    (led_strength = emission strength of the 12 mm strip diffusers)."""
    root = new_root(name); B = _Batch(); M = _materials(); s = led_strength if lights else 0.0
    P(M['led']).inputs['Emission Strength'].default_value = s; P(M['spot']).inputs['Emission Strength'].default_value = s * 0.8
    FN, FE, t0, t1 = _build_runs(B)
    pan_z = _hob(B, HOB.cx, HOB.cy, HOB.w, HOB.d); _hood(B); _wall_units(B, FN, FE, t0, t1)
    extra = [_backsplash(root, name, B, tile_material())]
    tw = _tower(B, FE, t0, t1); clock = _clock(root, name, FE, tw, 1.5 if lights else 0.0)
    if clock: extra.append(clock)
    _fridge(B); _pantry(B); FI = _island(B)
    if accessories:
        M.update(_accessory_materials()); _accessories(B, FN, FE, FI, tw, pan_z); extra.append(_towel(root, name, FE, tw, M['towel']))
    objs = B.flush(root, name, M) + extra
    root['dims'] = (ROOM.w, ROOM.d, CEIL); root['rect'] = (ROOM.x0, ROOM.y0, ROOM.x1, ROOM.y1)
    root['emitters'] = [o.name for o in objs if o.name.split('.')[-1] in ('led', 'spot', 'oven clock')]
    return root

# ------------------------------------------------------------------------------------------------ wet kitchen (utility, mostly off camera)
def _wet_materials():
    W = {}
    W['cab_wet'] = lacquer_material('Kitchen wet cabinets', '#e7e2d6', 0.42)
    W['cab_wet_in'] = mat('Kitchen wet carcass', '#d9d3c6', 0.6)
    g = bpy.data.materials.get('Kitchen wet granite')
    if not g:
        g, nt, p = _new('Kitchen wet granite'); vec = _obj_coords(nt); c = col('#cfcac0')
        sp = _ramp(nt, _noise(nt, vec, 380.0, 3.0, 0.75), [(0.30, (0.10, 0.10, 0.11)), (0.42, tuple(v * 0.62 for v in c)), (0.55, c), (0.72, (0.93, 0.92, 0.90))])
        nt.links.new(sp, p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.2; p.inputs['Coat Weight'].default_value = 0.2; p.inputs['Coat Roughness'].default_value = 0.1
    W['granite'] = g
    t = bpy.data.materials.get('Kitchen wet wall tiles')
    if not t:
        t, nt, p = _new('Kitchen wet wall tiles'); tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); cmb = nt.nodes.new('ShaderNodeCombineXYZ')
        nt.links.new(tc.outputs['Object'], sep.inputs[0]); nt.links.new(sep.outputs['X'], cmb.inputs['X']); nt.links.new(sep.outputs['Z'], cmb.inputs['Y'])
        b = nt.nodes.new('ShaderNodeTexBrick'); b.offset = 0.5; b.inputs['Scale'].default_value = 1.0; b.inputs['Mortar Size'].default_value = 0.0015; b.inputs['Mortar Smooth'].default_value = 0.3
        b.inputs['Brick Width'].default_value = 0.15; b.inputs['Row Height'].default_value = 0.075; b.inputs['Bias'].default_value = -0.6
        b.inputs['Color1'].default_value = (*col('#f2efe8'), 1); b.inputs['Color2'].default_value = (*col('#ece8de'), 1); b.inputs['Mortar'].default_value = (*col('#b9b3a6'), 1)
        nt.links.new(cmb.outputs[0], b.inputs['Vector']); nt.links.new(b.outputs['Color'], p.inputs['Base Color'])
        nt.links.new(_maprange(nt, b.outputs['Fac'], 0.12, 0.8), p.inputs['Roughness']); iv = nt.nodes.new('ShaderNodeInvert'); nt.links.new(b.outputs['Fac'], iv.inputs['Color']); _bump(nt, p, iv.outputs['Color'], 0.5, 0.001)
    W['wet_tiles'] = t
    return W

def _carcass(B, M, x0, x1, yc, key, sink=None):
    """carcass body between local x0..x1 from the wall (y = 0) to yc; sink = (centre x, y near, y far, half width) leaves the bowl space open"""
    zc = TOP0 - 0.001
    if not sink: B.add(key, _box(x0, x1, yc, 0, PLINTH, zc), M); return
    sx, ya, yb, hw = sink
    for a, b, c, d in ((x0, sx - hw, yc, 0), (sx - hw, sx + hw, yc, ya - 0.012), (sx - hw, sx + hw, yb + 0.012, 0), (sx + hw, x1, yc, 0)): B.add(key, _box(a, b, c, d, PLINTH, zc), M)

def build_wet_kitchen(name='Wet kitchen fitout', accessories=True, lights=True, led_strength=30.0):
    """Utility kitchen west of the main one (plan block 'Wet Kitchen'): two runs of plain off-white slab units with speckled granite tops,
    steel sink + mixer on the south run, two-burner hob on the north run, wall units with light strips, white wall tiles.  Positional; returns the root."""
    root = new_root(name); B = _Batch(); M = _materials(); M.update(_wet_materials()); s = led_strength if lights else 0.0
    P(M['led']).inputs['Emission Strength'].default_value = s; P(M['spot']).inputs['Emission Strength'].default_value = s * 0.8
    R = WET_ROOM; kw = dict(key='cab_wet', shaker=False, hwkey='steel_satin'); sw, sd = 0.70, 0.38; top = UP1 - 0.003; ud = 0.354; th = 0.006
    # ---- south run (fronts face north): sink
    FS = _frame(WET_S.x1, WET_S.y0, 180); LS = WET_S.w; ys = -(WET_S.d - OVER); sc = WET_S.x1 - WET_SINK.cx; e0, e1 = WET_S.x1 - R.x1, LS + (WET_S.x0 - R.x0)     # local x of the east / west walls
    _base_units(B, FS, 0.0, [('dl', sc - 0.45, 2, 2), ('dl', 0.9, 2, 2, True), ('dl', LS - sc - 0.45, 1, 2)], ys, **kw)
    _front(B, FS, e0, 0.0, F0, F1, ys, 'cab_wet', shaker=False); _front(B, FS, LS, e1, F0, F1, ys, 'cab_wet', shaker=False)
    ly = WET_S.y0 - WET_SINK.cy; _carcass(B, FS, e0, e1, ys + DT + 0.0015, 'cab_wet_in', (sc, ly - sd / 2, ly + sd / 2, sw / 2 + 0.012)); B.add('plinth', _box(e0, e1, ys + 0.05, 0, 0, PLINTH), FS)
    yf = WET_S.y1 + OVER
    B.add('granite', _prism([(R.x0, R.y0), (R.x1, R.y0), (R.x1, yf), (R.x0, yf)], TOP0, TOP1, holes=[_rrect(WET_SINK.cx, WET_SINK.cy, sw, sd, 0.03, 5)], top_r=0.004, bot_r=0.002, exposed=[False, False, True, False], hole_r=0.003))
    _sink_bowl(B, WET_SINK.cx, WET_SINK.cy, sw, sd, depth=0.185); _tap(B, WET_SINK.cx, R.y0 + 0.052, TOP1, key='steel_satin', face=180)
    # ---- north run (fronts face south): hob
    FN = _frame(WET_N.x0, R.y1, 0); LN = R.x1 - WET_N.x0; yn = -(R.y1 - WET_N.y0 - OVER); hc = WET_HOB.cx - WET_N.x0; ep = 0.018; a = (hc - 0.35 - ep) / 2
    _base_units(B, FN, ep, [('dl', a, 1, 1, False, 'L'), ('dl', a, 1, 1), ('dr3', 0.7)], yn, **kw); _front(B, FN, hc + 0.35, LN, F0, F1, yn, 'cab_wet', shaker=False)
    B.add('cab_wet', _box(0, ep, yn, 0, 0, TOP0 - 0.001, bevel=0.0015), FN); _carcass(B, FN, ep, LN, yn + DT + 0.0015, 'cab_wet_in'); B.add('plinth', _box(ep, LN, yn + 0.05, 0, 0, PLINTH), FN)
    xw, yf = WET_N.x0 - OVER, WET_N.y0 - OVER
    pts, fl = _fillet([(xw, yf), (R.x1, yf), (R.x1, R.y1), (xw, R.y1)], [0.008, 0, 0, 0], [True, False, False, True])
    B.add('granite', _prism(pts, TOP0, TOP1, top_r=0.004, bot_r=0.002, exposed=fl))
    pan_z = _hob(B, WET_HOB.cx, WET_HOB.cy, WET_HOB.w, WET_HOB.d, burners=2)
    B.add('steel', _box(WET_HOB.cx - 0.30, WET_HOB.cx + 0.30, R.y1 - 0.45, R.y1 - th, UP0 - 0.045, UP0 - 0.001, bevel=0.003)); B.add('graphite', _box(WET_HOB.cx - 0.26, WET_HOB.cx + 0.26, R.y1 - 0.42, R.y1 - 0.06, UP0 - 0.048, UP0 - 0.044))
    # ---- wall units + light strips on both walls, tiles between
    for F, x0, x1, n in ((FS, e0, e1, 6), (FN, 0.0, LN, 4)):
        for i in range(n): _front(B, F, x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n, UP0, top, -ud, 'cab_wet', shaker=False, hw='knob', hinge='L' if i % 2 == 0 else 'R', knob_z=0.06, hwkey='steel_satin')
        B.add('cab_wet', _box(x0, x1, -ud + DT + 0.0015, 0, UP0 + 0.02, UP1, bevel=0.0015), F); _led(B, F, x0 + 0.05, x1 - 0.05, -ud + 0.055)
        B.add('wet_tiles', _box(x0, x1, -th, 0, TOP1, UP0 + 0.02), F)
    if accessories:
        M.update(_accessory_materials()); px, py = plan_xy(540, 356)
        B.add('brass_hammered', _lathe([(0.0, 0.0), (0.06, 0.0), (0.095, 0.012), (0.112, 0.045), (0.108, 0.085), (0.088, 0.108), (0.092, 0.118), (0.098, 0.122), (0.094, 0.126), (0.06, 0.134), (0.02, 0.140), (0.0, 0.141)], 36), _T(px, py, TOP1))
        B.add('brass', _lathe([(0.0, 0.140), (0.012, 0.140), (0.010, 0.150), (0.018, 0.158), (0.016, 0.166), (0.0, 0.168)], 16), _T(px, py, TOP1))
        _soap(B, WET_SINK.cx - 0.2, R.y0 + 0.058, TOP1)
    objs = B.flush(root, name, M)
    root['dims'] = (R.w, R.d, UP1); root['rect'] = (R.x0, R.y0, R.x1, R.y1); root['emitters'] = [o.name for o in objs if o.name.split('.')[-1] in ('led', 'spot')]
    return root

# ------------------------------------------------------------------------------------------------ demo (python3 kitchen.py)
def _demo_shell(wet=False):
    """plain room shell + lights around the kitchen so eye-level test renders read like the walkthrough (demo only, not part of the fitout)"""
    sc = bpy.context.scene; sh = new_root('demo shell'); wall = mat('demo plaster', '#efe6d6', 0.9); R = ROOM; S0 = R.y0 - 3.6
    try: floor = tex_material('demo oak floor', 'wood_floor', tile=2.0)
    except Exception: floor = mat('demo oak floor', '#b98a5a', 0.45)
    def bx(x0, x1, y0, y1, z0, z1, m=wall):
        o = obj_from_bm('demo', _box(x0, x1, y0, y1, z0, z1), m); adopt(sh, o); return o
    xw = WET_ROOM.x0 - 0.2 if wet else R.x0 - 0.3
    bx(xw, R.x1 + 0.25, S0, R.y1 + 0.2, -0.05, 0.0, floor); bx(xw, R.x1 + 0.25, S0, R.y1 + 0.2, CEIL, CEIL + 0.1)
    for a, b, z0, z1 in ((xw, WIN_X[0], 0, CEIL), (WIN_X[1], R.x1 + 0.25, 0, CEIL), (WIN_X[0], WIN_X[1], 0, 1.1), (WIN_X[0], WIN_X[1], 2.1, CEIL)): bx(a, b, R.y1, R.y1 + 0.2, z0, z1)
    bx(R.x1, R.x1 + 0.25, S0, R.y1, 0, CEIL); bx(xw, R.x1 + 0.25, S0 - 0.2, S0, 0, CEIL)
    oy0, oy1 = plan_xy(718, 480)[1], plan_xy(718, 392)[1]                                   # opening to the wet kitchen in the west wall
    for a, b, z0, z1 in ((S0, oy0, 0, CEIL), (oy1, R.y1, 0, CEIL), (oy0, oy1, 2.1, CEIL)): bx(R.x0 - 0.3, R.x0, a, b, z0, z1)
    if wet: bx(xw - 0.1, xw, S0, R.y1, 0, CEIL); bx(xw, R.x0 - 0.3, WET_ROOM.y0 - 0.1, WET_ROOM.y0, 0, CEIL); bx(xw, R.x0 - 0.3, WET_ROOM.y1, WET_ROOM.y1 + 0.1, 0, CEIL)
    else: bx(R.x0 - 1.6, R.x0 - 1.5, oy0 - 1, oy1 + 1, 0, CEIL)
    w = bpy.data.worlds.new('demo sky'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.75, 0.86, 1.0, 1); bg.inputs[1].default_value = 1.2
    def light(kind, loc, energy, color=(1.0, 0.86, 0.70), size=0.3, rot=(0, 0, 0)):
        d = bpy.data.lights.new('demo light', kind); d.energy = energy; d.color = color
        if kind == 'AREA': d.size = size
        else: d.shadow_soft_size = size
        o = bpy.data.objects.new('demo light', d); sc.collection.objects.link(o); o.parent = sh; o.location = loc; o.rotation_euler = rot; return o
    lx, ly = plan_xy(930, 470); light('AREA', (lx, ly, CEIL - 0.02), 70, size=0.6)                                   # ceiling fitting
    for px in (905, 995): light('POINT', (*plan_xy(px, 600), 1.62), 6, size=0.07)                                    # the two island pendants
    light('AREA', (R.cx, S0 + 0.3, 1.5), 330, (1.0, 0.95, 0.88), size=2.6, rot=(math.radians(90), 0, 0))                # daylight spilling in from the living side
    light('AREA', ((WIN_X[0] + WIN_X[1]) / 2, R.y1 + 0.6, 1.6), 130, (0.85, 0.92, 1.0), size=1.2, rot=(math.radians(-90), 0, 0))   # sky through the sink window
    return sh

def _demo_shot(path, loc, tgt, lens=20, res=(640, 400), samples=16):
    sc = bpy.context.scene; cam = bpy.data.objects.get('demo cam')
    if not cam: cam = bpy.data.objects.new('demo cam', bpy.data.cameras.new('demo cam')); sc.collection.objects.link(cam)
    sc.camera = cam; cam.data.lens = lens; cam.data.clip_start = 0.05; cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92; sc.render.filepath = path; bpy.ops.render.render(write_still=True); print('SHOT', path, flush=True); return path

if __name__ == '__main__':
    reset_scene(); k = build_kitchen(); out = [thumb([k], 'proc_kitchen')]
    for o in list(bpy.data.objects):
        if o.name.startswith('thumb_'): bpy.data.objects.remove(o)
    _demo_shell(); T = os.path.join(ASSETS, 'thumbs')
    out.append(_demo_shot(os.path.join(T, 'proc_kitchen_eye_ne.jpg'), (-2.35, 4.75, 1.5), (-0.55, 7.2, 1.1), lens=17))
    out.append(_demo_shot(os.path.join(T, 'proc_kitchen_eye_w.jpg'), (-0.75, 6.2, 1.5), (-3.3, 4.8, 1.05), lens=17))
    out.append(_demo_shot(os.path.join(T, 'proc_kitchen_eye_s.jpg'), (-1.3, 2.3, 1.5), (-1.1, 6.0, 0.95), lens=20))
    print('\n'.join(out))
