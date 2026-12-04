"""v5 bathrooms: every bathroom follows a different owner reference, none has an oak floor (DESIGN.md, 2026-12-03).

    apply(log=print) -> {camera_name: ((cx, cy, cz), (lx, ly, lz))}

Edits the CURRENTLY OPEN scene (out/v4.blend state, called from restyle.py after 6d, before lighting 7):
  Powder Room      c2b3657d  one continuous sepia/olive traveller's-palm panorama around the walls + canopy crop on a dropped ceiling with
                             cove LED, floating cream-marble vanity with integrated basin over a glowing walnut plinth, round brass mirror,
                             two clear-glass cylinder pendants, wall-hung WC + brass bidet spray, brass bin, cream marble floor
  Master Bathroom  0e431ffa  deep-green marble (polished walls, honed floor), full-width sepia/gold mosaic band (two panels + marble pilaster)
                             grazed by an LED on a marble ledge, walnut floating vanity, travertine vessel, bronze fittings, wall-hung WC +
                             bidet spray, walk-in shower behind bronze-framed glass (rain head centred in the bay)
  Bathroom 1       a9d5aa74  dense carved relief plaster (tree, hanging clusters, deer, bear, dahlias; displaced mesh) on N/W/S walls with a
                             rounded cove skirting, black/white marble triangle floor, faceted pedestal WC centred on the relief, black fittings
                             + bidet spray, black washstand, door leaf set 15 degrees ajar
  Bathroom 2, 3    ca88bf17  warm beige large-format stone tiles, round timber mirror between two opal globe sconces, floating vanity with
                             timber top and vessel basin, red-brick shower wall grazed by a ceiling-edge LED wall-washer, brass rain shower,
                             bidet spray, round jute mat
  Maid's Bathroom            tidy: terracotta floor tiles, chrome -> matte black, ceramics -> glazed white, bidet spray
  every bathroom             aged-brass two-tier towel shelf (4367d24c): draped waffle towel, glass jar with a trailing variegated pothos,
                             soap pump, brass openwork box
Also raises Cycles transparent (32) / transmission (16) bounce limits so the stacked glass renders clear (never lowers them).
Generated images (mural, canopy, mosaic, relief height) are cached in S/v5test/baths/tex and packed into the .blend by restyle.py.
All lights are warm (about 2700 K)."""
import bpy, bmesh, math, os, sys, json, random
from mathutils import Vector, Matrix
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)
import common as C
from common import box, cyl, mat, new_root, adopt, bounds, family, finish, smooth, col, P, obj_from_bm
import decor, lamps
from decor import _N, _math, _mixc, _ramp, _noise, _bump

S = C.S
TEXDIR = os.path.join(S, 'v5test', 'baths', 'tex')
H = 2.9
WARM = (1.0, 0.76, 0.54)          # ~2700 K
TAU = 2 * math.pi
LOG = print

# ================================================================================================ scene helpers
def _origin(): return bpy.data.objects.get('World origin (texture space)')
def _coll(name):
    c = bpy.data.collections.get(name)
    if not c: c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c
def _link(o, c):
    for u in list(o.users_collection): u.objects.unlink(o)
    c.objects.link(o)
    for ch in o.children: _link(ch, c)
def _rooms():
    plan = json.load(open(os.path.join(S, 'out', 'plan.json')))
    return {r['name']: tuple(r['rects'][0]) for r in plan['rooms']}, plan['walls']
def _openings(rect, side, walls):
    """openings on one side of a room: [(a, b, sill, head), ...] in the along-wall coordinate"""
    x0, y0, x1, y1 = rect; out = []
    for w in walls:
        r = w['rect']
        if side in 'NS':
            yy = y1 if side == 'N' else y0
            if w['axis'] != 'x' or not (r[1] - 0.02 <= yy <= r[3] + 0.02): continue
        else:
            xx = x0 if side == 'W' else x1
            if w['axis'] != 'y' or not (r[0] - 0.02 <= xx <= r[2] + 0.02): continue
        lo_, hi_ = (x0, x1) if side in 'NS' else (y0, y1)
        for o in w['openings']:
            a, b = sorted((o['a'], o['b']))
            if b <= lo_ or a >= hi_: continue
            out.append((max(a, lo_), min(b, hi_), o['sill'], o['head']))
    return out
def _put(root, rect, side, t, z=0.0, off=0.0):
    """stand a piece built in the wall-local frame (wall at y=0, room towards -Y) against wall `side` at along-wall world coordinate t"""
    x0, y0, x1, y1 = rect
    if side == 'N': root.location = (t, y1 - off, z); root.rotation_euler = (0, 0, 0)
    elif side == 'S': root.location = (t, y0 + off, z); root.rotation_euler = (0, 0, math.pi)
    elif side == 'W': root.location = (x0 + off, t, z); root.rotation_euler = (0, 0, math.pi / 2)
    else: root.location = (x1 - off, t, z); root.rotation_euler = (0, 0, -math.pi / 2)
    return root
def _frame(rect, side):
    """wall frame: (origin at along=0 / z=0 on the wall plane, along direction, into-room normal); along = world x (N/S) or y (W/E)"""
    x0, y0, x1, y1 = rect
    if side == 'N': return Vector((0, y1, 0)), Vector((1, 0, 0)), Vector((0, -1, 0))
    if side == 'S': return Vector((0, y0, 0)), Vector((1, 0, 0)), Vector((0, 1, 0))
    if side == 'W': return Vector((x0, 0, 0)), Vector((0, 1, 0)), Vector((1, 0, 0))
    return Vector((x1, 0, 0)), Vector((0, 1, 0)), Vector((-1, 0, 0))
def _wp(rect, side, a, z, d=0.0):
    o, u, n = _frame(rect, side); return o + u * a + Vector((0, 0, z)) + n * d

def _light(name, kind, loc, energy, aim=None, size=0.05, spot=70, blend=0.5, color=WARM, **kw):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color; ld.shadow_soft_size = size
    if kind == 'SPOT': ld.spot_size = math.radians(spot); ld.spot_blend = blend
    if kind == 'AREA':
        ld.shape = kw.get('shape', 'RECTANGLE'); ld.size = kw.get('sx', 0.5); ld.size_y = kw.get('sy', 0.05)
        if 'spread' in kw: ld.spread = math.radians(kw['spread'])
    o = bpy.data.objects.new(name, ld); bpy.context.scene.collection.objects.link(o); o.location = loc
    if aim is not None: o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o

# ================================================================================================ node helpers / materials
def _new(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; return m, m.node_tree, P(m)
def _wpos(nt):
    tc = _N(nt, 'TexCoord'); tc.object = _origin(); return tc.outputs['Object']
def _sepv(nt, v):
    n = _N(nt, 'SeparateXYZ'); nt.links.new(v, n.inputs[0]); return n.outputs[0], n.outputs[1], n.outputs[2]
def _comb(nt, x, y, z=0.0):
    n = _N(nt, 'CombineXYZ')
    for s, v in zip(n.inputs, (x, y, z)):
        if isinstance(v, (int, float)): s.default_value = v
        else: nt.links.new(v, s)
    return n.outputs[0]
def _vadd(nt, a, b, op='ADD'):
    n = _N(nt, 'VectorMath', _operation=op); nt.links.new(a, n.inputs[0])
    if isinstance(b, (tuple, list)): n.inputs[1].default_value = b
    else: nt.links.new(b, n.inputs[1])
    return n.outputs[0]
def _fmix(nt, fac, a, b):
    n = _N(nt, 'Mix', _data_type='FLOAT')
    for s, v in ((n.inputs[0], fac), (n.inputs[2], a), (n.inputs[3], b)):
        if isinstance(v, (int, float)): s.default_value = v
        else: nt.links.new(v, s)
    return n.outputs[0]
def _plan_uv(nt):
    """(u, v) on the surface: floors / ceilings -> (x, y); walls -> (x or y along the wall, z). World space."""
    x, y, z = _sepv(nt, _wpos(nt)); geo = _N(nt, 'NewGeometry'); nx, ny, nz = _sepv(nt, geo.outputs['Normal'])
    ax = _math(nt, 'ABSOLUTE', nx); ay = _math(nt, 'ABSOLUTE', ny); az = _math(nt, 'ABSOLUTE', nz)
    side = _math(nt, 'GREATER_THAN', ax, ay); flat = _math(nt, 'GREATER_THAN', az, 0.5)
    u = _fmix(nt, flat, _fmix(nt, side, x, y), x); v = _fmix(nt, flat, z, y); return u, v, (x, y, z)

def _veined(nt, vec, c_base, c_base2, c_vein, scale=1.6, width=0.035, amount=1.0, fine=0.5, c_fine=None, distort=1.6):
    """marble: cloudy base + ridged-noise vein network (+ a finer network); returns (colour, vein mask)"""
    cl = _noise(nt, vec, scale * 0.45, 3.0, 0.55)
    base = _mixc(nt, _math(nt, 'SMOOTHSTEP', 0.3, 0.7, cl), c_base, c_base2)
    n1 = _noise(nt, vec, scale, 6.0, 0.58, distort); r1 = _math(nt, 'ABSOLUTE', _math(nt, 'SUBTRACT', n1, 0.5))
    v1 = _math(nt, 'SMOOTHSTEP', width, 0.0, r1)
    n2 = _noise(nt, _vadd(nt, vec, (3.1, 7.7, 1.3)), scale * 2.7, 5.0, 0.55, distort * 0.8); r2 = _math(nt, 'ABSOLUTE', _math(nt, 'SUBTRACT', n2, 0.5))
    v2 = _math(nt, 'SMOOTHSTEP', width * 0.55, 0.0, r2)
    c = _mixc(nt, _math(nt, 'MULTIPLY', v1, amount), base, c_vein)
    c = _mixc(nt, _math(nt, 'MULTIPLY', v2, amount * fine), c, c_fine or c_vein)
    return c, _math(nt, 'MAXIMUM', v1, _math(nt, 'MULTIPLY', v2, fine))

def _tile_grid(nt, u, v, tw, th, joint, running=False):
    """rectangular tiling: returns (per-tile random vector, joint mask 1=grout, edge height 0..1)"""
    vv = _math(nt, 'DIVIDE', v, th); row = _math(nt, 'FLOOR', vv)
    uu = _math(nt, 'DIVIDE', u, tw)
    if running: uu = _math(nt, 'ADD', uu, _math(nt, 'MULTIPLY', _math(nt, 'MODULO', _math(nt, 'ABSOLUTE', row), 2.0), 0.5))
    colm = _math(nt, 'FLOOR', uu)
    fu = _math(nt, 'SUBTRACT', uu, colm); fv = _math(nt, 'SUBTRACT', vv, row)
    du = _math(nt, 'MULTIPLY', _math(nt, 'MINIMUM', fu, _math(nt, 'SUBTRACT', 1.0, fu)), tw)
    dv = _math(nt, 'MULTIPLY', _math(nt, 'MINIMUM', fv, _math(nt, 'SUBTRACT', 1.0, fv)), th)
    d = _math(nt, 'MINIMUM', du, dv)
    jm = _math(nt, 'SMOOTHSTEP', joint * 0.5 + 0.0004, joint * 0.5 - 0.0002, d)
    edge = _math(nt, 'SMOOTHSTEP', joint * 0.5, joint * 0.5 + 0.0025, d)
    wn = _N(nt, 'TexWhiteNoise', _noise_dimensions='3D'); nt.links.new(_comb(nt, colm, row, 0.37), wn.inputs['Vector'])
    return wn.outputs['Color'], jm, edge

def m_tiles(name, kind, tw, th, joint=0.0025, grout='#cbbfa9', running=False, rough=0.32, vary=0.06, coat=0.0):
    """large-format stone tiles on walls and floors (world projected). kind: 'cream', 'verde', 'beige'"""
    m = bpy.data.materials.get(name)
    if m: return m
    m, nt, p = _new(name); L = nt.links.new
    u, v, (x, y, z) = _plan_uv(nt); rnd, jm, edge = _tile_grid(nt, u, v, tw, th, joint, running)
    vec = _vadd(nt, _comb(nt, x, y, z), _vadd(nt, rnd, (13.0, 13.0, 13.0), 'MULTIPLY'))
    if kind == 'verde':
        c, vm = _veined(nt, vec, col('#18291d'), col('#2a4433'), col('#5d7d63'), scale=1.0, width=0.03, amount=0.35, fine=0.55, c_fine=col('#4a6a52'), distort=3.0)
        cl2 = _noise(nt, _vadd(nt, vec, (7.0, 3.0, 1.0)), 0.6, 4.0, 0.6, 3.0); c = _mixc(nt, _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.45, 0.75, cl2), 0.55), c, col('#2f4b38'))
        mot = _noise(nt, vec, 6.0, 5.0, 0.62, 1.2); c = _mixc(nt, _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.5, 0.72, mot), 0.4), c, col('#0f1d14'))
    elif kind == 'cream':
        c, vm = _veined(nt, vec, col('#efe6d6'), col('#e2d5bf'), col('#b6a58c'), scale=0.9, width=0.022, amount=0.65, fine=0.4, c_fine=col('#cdbfa8'), distort=2.0)
    else:   # beige limestone / porcelain: soft clouds, fine speckle, faint fossil specks
        cl = _noise(nt, vec, 2.2, 4.0, 0.55); c = _mixc(nt, _math(nt, 'SMOOTHSTEP', 0.25, 0.8, cl), col('#d2bfa1'), col('#e0d0b6'))
        sp = _N(nt, 'TexVoronoi', Scale=180.0); L(vec, sp.inputs['Vector']); spk = _math(nt, 'LESS_THAN', sp.outputs['Distance'], 0.08)
        c = _mixc(nt, _math(nt, 'MULTIPLY', spk, 0.25), c, col('#a38c6c')); vm = cl
    tone = _sepv(nt, rnd)[0]
    c = _mixc(nt, 1.0, c, _ramp(nt, tone, [(0.0, 1.0 - vary), (1.0, 1.0 + vary)]), 'MULTIPLY')
    c = _mixc(nt, jm, c, col(grout)); L(c, p.inputs['Base Color'])
    L(_math(nt, 'ADD', _math(nt, 'MULTIPLY', jm, 0.5), rough, clamp=True), p.inputs['Roughness'])
    if coat: p.inputs['Coat Weight'].default_value = coat; p.inputs['Coat Roughness'].default_value = 0.12
    L(_bump(nt, edge, 0.6, 0.0015, _bump(nt, _noise(nt, vec, 260.0, 2.0), 0.05, 0.0002)), p.inputs['Normal'])
    return m

def m_slab(name, kind):
    """solid stone without joints (vanity tops, ledges): 'cream', 'verde', 'carrara', 'travertine'"""
    m = bpy.data.materials.get(name)
    if m: return m
    m, nt, p = _new(name); L = nt.links.new; vec = _wpos(nt)
    if kind == 'verde':
        c, vm = _veined(nt, vec, col('#18291d'), col('#2a4433'), col('#5d7d63'), scale=1.2, width=0.03, amount=0.35, fine=0.55, c_fine=col('#4a6a52'), distort=3.0)
        cl2 = _noise(nt, _vadd(nt, vec, (7.0, 3.0, 1.0)), 0.8, 4.0, 0.6, 3.0); c = _mixc(nt, _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.45, 0.75, cl2), 0.55), c, col('#2f4b38')); r = 0.14
    elif kind == 'carrara':
        c, vm = _veined(nt, vec, col('#f2f0ea'), col('#e4e2dc'), col('#8c8b88'), scale=1.8, width=0.02, amount=0.8, fine=0.5, distort=1.8); r = 0.2
    elif kind == 'travertine':
        bands = _N(nt, 'TexWave', _wave_type='BANDS', _bands_direction='Z', Scale=7.0, Distortion=6.0, Detail=4.0); L(vec, bands.inputs['Vector'])
        c = _ramp(nt, bands.outputs['Fac'], [(0.0, col('#d9c9ad')), (0.5, col('#eee3cf')), (1.0, col('#c8b291'))])
        vo = _N(nt, 'TexVoronoi', Scale=60.0); L(vec, vo.inputs['Vector']); pit = _math(nt, 'MULTIPLY', _math(nt, 'LESS_THAN', vo.outputs['Distance'], 0.12), _math(nt, 'GREATER_THAN', _noise(nt, vec, 20.0), 0.55))
        c = _mixc(nt, _math(nt, 'MULTIPLY', pit, 0.5), c, col('#9c8463')); L(_bump(nt, pit, -0.4, 0.001), p.inputs['Normal']); r = 0.45
    else:
        c, vm = _veined(nt, vec, col('#efe6d6'), col('#e3d6c1'), col('#b09e84'), scale=1.4, width=0.022, amount=0.7, fine=0.45, c_fine=col('#cdbfa8'), distort=2.0); r = 0.22
    L(c, p.inputs['Base Color']); p.inputs['Roughness'].default_value = r
    if kind != 'travertine': p.inputs['Coat Weight'].default_value = 0.2; p.inputs['Coat Roughness'].default_value = 0.1
    p.inputs['Subsurface Weight'].default_value = 0.05
    return m

def m_triangles(name, s=0.16, joint=0.002):
    """black + white marble triangles (each square split on its diagonal, colours alternating) - Bathroom 1 floor (a9d5aa74)"""
    m = bpy.data.materials.get(name)
    if m: return m
    m, nt, p = _new(name); L = nt.links.new
    u, v, (x, y, z) = _plan_uv(nt)
    hh = s * 0.866; hw = s * 0.5
    uu = _math(nt, 'DIVIDE', u, hw); vv = _math(nt, 'DIVIDE', v, hh); i = _math(nt, 'FLOOR', uu); j = _math(nt, 'FLOOR', vv)
    fu = _math(nt, 'SUBTRACT', uu, i); fv = _math(nt, 'SUBTRACT', vv, j)
    odd = _math(nt, 'MODULO', _math(nt, 'ABSOLUTE', _math(nt, 'ADD', i, j)), 2.0)          # diagonal direction alternates per half-cell and per row
    fd = _fmix(nt, odd, fu, _math(nt, 'SUBTRACT', 1.0, fu)); t = _math(nt, 'GREATER_THAN', fv, fd)
    par = t
    dv = _math(nt, 'MULTIPLY', _math(nt, 'MINIMUM', fv, _math(nt, 'SUBTRACT', 1.0, fv)), hh)
    dd = _math(nt, 'MULTIPLY', _math(nt, 'ABSOLUTE', _math(nt, 'SUBTRACT', fv, fd)), hw * hh / math.hypot(hw, hh))
    d = _math(nt, 'MINIMUM', dv, dd)
    jm = _math(nt, 'SMOOTHSTEP', joint * 0.5 + 0.0004, joint * 0.5 - 0.0002, d); edge = _math(nt, 'SMOOTHSTEP', joint * 0.5, joint * 0.5 + 0.002, d)
    i = _math(nt, 'SUBTRACT', i, _math(nt, 'ABSOLUTE', _math(nt, 'SUBTRACT', odd, t)))     # one id per whole triangle
    wn = _N(nt, 'TexWhiteNoise', _noise_dimensions='3D'); L(_comb(nt, i, j, t), wn.inputs['Vector'])
    vec = _vadd(nt, _comb(nt, x, y, z), _vadd(nt, wn.outputs['Color'], (11.0, 11.0, 11.0), 'MULTIPLY'))
    cw, _ = _veined(nt, vec, col('#f1efe9'), col('#e2e0d9'), col('#8f8e8a'), scale=2.2, width=0.022, amount=0.75, fine=0.5, distort=1.8)
    cb, _ = _veined(nt, _vadd(nt, vec, (5.0, 2.0, 9.0)), col('#121212'), col('#1c1b1a'), col('#d9d6cf'), scale=2.0, width=0.012, amount=0.9, fine=0.35, c_fine=col('#55534f'), distort=2.0)
    c = _mixc(nt, par, cw, cb); c = _mixc(nt, jm, c, col('#9a958c')); L(c, p.inputs['Base Color'])
    L(_math(nt, 'ADD', _math(nt, 'MULTIPLY', jm, 0.5), 0.2, clamp=True), p.inputs['Roughness'])
    p.inputs['Coat Weight'].default_value = 0.15; p.inputs['Coat Roughness'].default_value = 0.08
    L(_bump(nt, edge, 0.5, 0.0012), p.inputs['Normal']); return m

def m_image_wall(name, path, repeat, rough=0.85, bump=0.08, tint=None):
    """image papered over walls and ceilings, world projected; `repeat` metres per tile"""
    m = bpy.data.materials.get(name)
    if m: return m
    m, nt, p = _new(name); L = nt.links.new; u, v, _ = _plan_uv(nt)
    vec = _comb(nt, _math(nt, 'DIVIDE', u, repeat), _math(nt, 'DIVIDE', v, repeat), 0.0)
    t = _N(nt, 'TexImage'); t.image = bpy.data.images.load(path, check_existing=True); L(vec, t.inputs['Vector'])
    c = t.outputs['Color']
    if tint: c = _mixc(nt, 1.0, c, col(tint), 'MULTIPLY')
    L(c, p.inputs['Base Color']); p.inputs['Roughness'].default_value = rough; p.inputs['Specular IOR Level'].default_value = 0.35
    bw = _N(nt, 'RGBToBW'); L(t.outputs['Color'], bw.inputs[0])
    L(_bump(nt, bw.outputs[0], bump, 0.0006, _bump(nt, _noise(nt, _wpos(nt), 420.0, 2.0), 0.12, 0.0003)), p.inputs['Normal'])
    return m

def _paper_shader(m, nt, p, t, rough, bump):
    L = nt.links.new; L(t.outputs['Color'], p.inputs['Base Color']); p.inputs['Roughness'].default_value = rough; p.inputs['Specular IOR Level'].default_value = 0.35
    bw = _N(nt, 'RGBToBW'); L(t.outputs['Color'], bw.inputs[0])
    L(_bump(nt, bw.outputs[0], bump, 0.0005, _bump(nt, _noise(nt, _wpos(nt), 420.0, 2.0), 0.12, 0.0003)), p.inputs['Normal'])
    return m

def m_pano_wall(name, path, rect, z0, h):
    """one unrepeated panorama papered once around a room, continuous across the corners as seen from inside:
    N wall x0->x1, E wall y1->y0, S wall x1->x0, W wall y0->y1; bottom of the image at z0 (top of the skirting), height h"""
    m = bpy.data.materials.get(name)
    if m: return m
    x0, y0, x1, y1 = rect; wn, we = x1 - x0, y1 - y0; tot = 2 * (wn + we)
    m, nt, p = _new(name); L = nt.links.new; x, y, z = _sepv(nt, _wpos(nt)); geo = _N(nt, 'NewGeometry'); nx, ny, nz = _sepv(nt, geo.outputs['Normal'])
    mN = _math(nt, 'LESS_THAN', ny, -0.5); mS = _math(nt, 'GREATER_THAN', ny, 0.5); mE = _math(nt, 'LESS_THAN', nx, -0.5); mW = _math(nt, 'GREATER_THAN', nx, 0.5)
    uN = _math(nt, 'SUBTRACT', x, x0); uE = _math(nt, 'SUBTRACT', wn + y1, y); uS = _math(nt, 'SUBTRACT', wn + we + x1, x); uW = _math(nt, 'ADD', y, wn + we + wn - y0)
    u = _math(nt, 'ADD', _math(nt, 'ADD', _math(nt, 'MULTIPLY', mN, uN), _math(nt, 'MULTIPLY', mE, uE)), _math(nt, 'ADD', _math(nt, 'MULTIPLY', mS, uS), _math(nt, 'MULTIPLY', mW, uW)))
    vec = _comb(nt, _math(nt, 'DIVIDE', u, tot), _math(nt, 'DIVIDE', _math(nt, 'SUBTRACT', z, z0), h), 0.0)
    t = _N(nt, 'TexImage'); t.image = bpy.data.images.load(path, check_existing=True); t.extension = 'EXTEND'; L(vec, t.inputs['Vector'])
    return _paper_shader(m, nt, p, t, 0.8, 0.05)

def m_plan_image(name, path, rect, rough=0.8):
    """image stretched once over a ceiling rectangle (plan projected)"""
    m = bpy.data.materials.get(name)
    if m: return m
    x0, y0, x1, y1 = rect; m, nt, p = _new(name); L = nt.links.new; x, y, z = _sepv(nt, _wpos(nt))
    vec = _comb(nt, _math(nt, 'DIVIDE', _math(nt, 'SUBTRACT', x, x0), x1 - x0), _math(nt, 'DIVIDE', _math(nt, 'SUBTRACT', y, y0), y1 - y0), 0.0)
    t = _N(nt, 'TexImage'); t.image = bpy.data.images.load(path, check_existing=True); t.extension = 'EXTEND'; L(vec, t.inputs['Vector'])
    return _paper_shader(m, nt, p, t, rough, 0.04)

def m_led(name='Baths LED strip', strength=12.0):
    return mat(name, '#fff2dc', 0.4, 0.0, Emission_Color='#ffc58a', Emission_Strength=strength)
def m_black(): return mat('Baths matte black metal', '#121110', 0.48, 0.85)
def m_bronze():
    m = bpy.data.materials.get('Baths aged bronze')
    if m: return m
    m, nt, p = _new('Baths aged bronze'); L = nt.links.new; vec = _wpos(nt); p.inputs['Metallic'].default_value = 1.0
    cl = _noise(nt, vec, 30.0, 4.0, 0.6); L(_ramp(nt, cl, [(0.2, col('#2a1d12')), (0.6, col('#5a3d22')), (0.9, col('#7a5530'))]), p.inputs['Base Color'])
    L(_math(nt, 'MULTIPLY_ADD', cl, 0.25, 0.28, clamp=True), p.inputs['Roughness']); return m
def m_brass(): return decor._m_brass('aged')
def m_ceramic(): return mat('Baths glazed ceramic', '#f4f1ea', 0.12, 0.0, Coat_Weight=0.6, Coat_Roughness=0.05)
def m_ceramic_faceted():
    """glazed ceramic with a band of relief diamond facets round the bowl and vertical flutes on the pedestal (a9d5aa74). Object space, z up from the floor."""
    m = bpy.data.materials.get('Baths faceted ceramic')
    if m: return m
    m, nt, p = _new('Baths faceted ceramic'); L = nt.links.new; ob = _N(nt, 'TexCoord').outputs['Object']; x, y, z = _sepv(nt, ob)
    ang = _math(nt, 'ARCTAN2', x, _math(nt, 'ADD', y, 0.36)); a_ = _math(nt, 'MULTIPLY', ang, 0.2)
    def tri(v): return _math(nt, 'ABSOLUTE', _math(nt, 'SUBTRACT', _math(nt, 'FRACT', v), 0.5))
    s1 = _math(nt, 'DIVIDE', _math(nt, 'ADD', a_, z), 0.035); s2 = _math(nt, 'DIVIDE', _math(nt, 'SUBTRACT', a_, z), 0.035)
    diamond = _math(nt, 'ADD', tri(s1), tri(s2))
    band = _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.245, 0.26, z), _math(nt, 'SMOOTHSTEP', 0.375, 0.36, z))
    flute = _math(nt, 'ABSOLUTE', _math(nt, 'SINE', _math(nt, 'MULTIPLY', ang, 18.0)))
    ped = _math(nt, 'SMOOTHSTEP', 0.23, 0.2, z)
    h = _math(nt, 'ADD', _math(nt, 'MULTIPLY', diamond, band), _math(nt, 'MULTIPLY', _math(nt, 'MULTIPLY', flute, 0.6), ped))
    p.inputs['Base Color'].default_value = (*col('#f4f1ea'), 1); p.inputs['Roughness'].default_value = 0.12; p.inputs['Coat Weight'].default_value = 0.6; p.inputs['Coat Roughness'].default_value = 0.05
    L(_bump(nt, h, 0.9, 0.004), p.inputs['Normal']); return m
def m_glass(): return mat('Glass pane baths', '#f2f6f4', 0.02, 0.0, Transmission_Weight=1.0, IOR=1.5)
def m_jar(): return decor._m_glass()
def m_wood(kind='walnut'):
    name = {'walnut': 'Baths walnut', 'teak': 'Baths teak'}[kind]; m = bpy.data.materials.get(name)
    if m: return m
    m = C.pbr(name, 'walnut_veneer' if kind == 'walnut' else 'teak_veneer', tile=1.0, value=0.85 if kind == 'walnut' else 1.0)
    for n in m.node_tree.nodes:
        if n.type == 'TEX_COORD': n.object = _origin()
    pb = P(m)
    if not pb.inputs['Roughness'].is_linked: pb.inputs['Roughness'].default_value = 0.4
    pb.inputs['Coat Weight'].default_value = 0.15; pb.inputs['Coat Roughness'].default_value = 0.2
    return m
def m_paint(name, hexc, rough=0.8):
    m = bpy.data.materials.get(name)
    return m or C.add_bump(mat(name, hexc, rough), 300.0, 0.12, 0.0004)
def m_plaster(name, hexc):
    """hand-trowelled limewash / tadelakt"""
    m = bpy.data.materials.get(name)
    if m: return m
    m, nt, p = _new(name); L = nt.links.new; vec = _wpos(nt); base = col(hexc)
    cl = _noise(nt, vec, 3.0, 5.0, 0.62, 0.3)
    L(_ramp(nt, cl, [(0.25, tuple(v * 0.86 for v in base)), (0.5, base), (0.8, tuple(min(1, v * 1.07) for v in base))]), p.inputs['Base Color'])
    L(_math(nt, 'MULTIPLY_ADD', cl, 0.2, 0.62, clamp=True), p.inputs['Roughness'])
    L(_bump(nt, _noise(nt, vec, 24.0, 4.0, 0.6), 0.12, 0.002, _bump(nt, _noise(nt, vec, 300.0, 2.0), 0.08, 0.0003)), p.inputs['Normal']); return m
def m_brick():
    m = bpy.data.materials.get('Baths brick slips')
    if m: return m
    m = C.pbr('Baths brick slips', 'red_brick', tile=1.6, normal_strength=1.3, rough_add=0.06, value=0.95)
    for n in m.node_tree.nodes:
        if n.type == 'TEX_COORD': n.object = _origin()
    return m
def m_towel():
    m = bpy.data.materials.get('Baths waffle towel')
    if m: return m
    m, nt, p = _new('Baths waffle towel'); L = nt.links.new; uv = _N(nt, 'TexCoord').outputs['UV']; u, v, _ = _sepv(nt, uv)
    k = TAU / 0.009
    w = _math(nt, 'MULTIPLY', _math(nt, 'ABSOLUTE', _math(nt, 'SINE', _math(nt, 'MULTIPLY', u, k))), _math(nt, 'ABSOLUTE', _math(nt, 'SINE', _math(nt, 'MULTIPLY', v, k))))
    L(_mixc(nt, _math(nt, 'MULTIPLY', w, 0.25), col('#f3f0ea'), col('#d9d4ca')), p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.95; p.inputs['Sheen Weight'].default_value = 0.6; p.inputs['Sheen Roughness'].default_value = 0.5
    L(_bump(nt, w, -0.7, 0.0015, _bump(nt, _noise(nt, _N(nt, 'TexCoord').outputs['Object'], 900.0, 2.0), 0.3, 0.0003)), p.inputs['Normal']); return m
def m_jute():
    m = bpy.data.materials.get('Baths jute braid')
    if m: return m
    m, nt, p = _new('Baths jute braid'); L = nt.links.new; ob = _N(nt, 'TexCoord').outputs['Object']; x, y, z = _sepv(nt, ob)
    r = _math(nt, 'SQRT', _math(nt, 'ADD', _math(nt, 'MULTIPLY', x, x), _math(nt, 'MULTIPLY', y, y))); ang = _math(nt, 'ARCTAN2', y, x)
    ring = _math(nt, 'SINE', _math(nt, 'MULTIPLY', r, TAU / 0.016)); twist = _math(nt, 'SINE', _math(nt, 'ADD', _math(nt, 'MULTIPLY', ang, 160.0), _math(nt, 'MULTIPLY', r, 400.0)))
    hgt = _math(nt, 'MULTIPLY', _math(nt, 'MULTIPLY_ADD', ring, 0.5, 0.5), _math(nt, 'MULTIPLY_ADD', twist, 0.2, 0.8))
    c = _mixc(nt, _math(nt, 'MULTIPLY_ADD', _noise(nt, ob, 25.0, 3.0), 0.6, 0.2), col('#9c7a4c'), col('#c8a774'))
    c = _mixc(nt, _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', 1.0, hgt), 0.5), c, col('#5e4628'))
    L(c, p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.92; p.inputs['Sheen Weight'].default_value = 0.3
    L(_bump(nt, hgt, 0.9, 0.003, _bump(nt, _noise(nt, ob, 600.0, 2.0), 0.3, 0.0004)), p.inputs['Normal']); return m

# ================================================================================================ generated images
def _np():
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    return np, Image, ImageDraw, ImageFilter

def _hex(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def _paint_palms(W_m, H_m, ppm, seed, plan, bg='#e8dcc6', wrap=True, canopy=False):
    """sepia / olive traveller's palms, bananas and a misty understorey on cream.
    plan: [(u_m, kind, scale, layer)] kinds 'ravenala', 'banana', 'fern'; layer 0 far .. 2 near.
    canopy: draw fans seen from below (for the ceiling) instead of a landscape."""
    np, Image, ImageDraw, ImageFilter = _np()
    SS = 2; W, H = int(W_m * ppm * SS), int(H_m * ppm * SS); k = ppm * SS
    R = random.Random(seed); bgc = np.array(_hex(bg), np.float32)
    canvas = np.ones((H, W, 3), np.float32) * bgc
    layers = {0: [], 1: [], 2: []}
    for it in plan: layers[it[3]].append(tuple(it) + ((None,) if len(it) == 4 else ()))
    inks = {0: ('#cdbfa3', '#c4b597', '#d6cab0'), 1: ('#9c8b6c', '#8a7d5c', '#a89a7c'), 2: ('#4f4733', '#5d573c', '#6b5f45')}
    olive = {0: '#c8c2a2', 1: '#8b8a62', 2: '#4d5236'}
    def to_px(u, z): return (u * k, (H_m - z) * k)
    for lay in (0, 1, 2):
        im = Image.new('L', (W, H), 0); ink = Image.new('RGB', (W, H), (0, 0, 0)); d = ImageDraw.Draw(im); di = ImageDraw.Draw(ink)
        lines = Image.new('L', (W, H), 0); dl = ImageDraw.Draw(lines)
        hi = Image.new('L', (W, H), 0); dh = ImageDraw.Draw(hi)
        def paddle(base, ang, L, wid, colr, droop=0.0, tatter=0.35):
            """long oblong leaf from base along ang (radians, image space), with parallel side veins and splits"""
            n = 28; pts_l, pts_r = [], []; mid = []
            for i in range(n + 1):
                t = i / n; a = ang + droop * t * t
                if i == 0: p = base
                else: p = (mid[-1][0] + L / n * math.cos(a), mid[-1][1] + L / n * math.sin(a))
                mid.append(p)
            for i, p in enumerate(mid):
                t = i / n; a = ang + droop * t * t; nx, ny = -math.sin(a), math.cos(a)
                w = wid * 0.5 * (math.sin(math.pi * (0.04 + 0.96 * t)) ** 0.5) * (1 - 0.25 * t)
                pts_l.append((p[0] + nx * w, p[1] + ny * w)); pts_r.append((p[0] - nx * w, p[1] - ny * w))
            poly = pts_l + pts_r[::-1]; _f = R.uniform(0.88, 1.12); colr = tuple(int(max(0, min(255, v * _f))) for v in colr); d.polygon(poly, fill=255); di.polygon(poly, fill=colr)
            # splits (tatter): thin background wedges from the edge towards the midrib
            for side, pts in ((1, pts_l), (-1, pts_r)):
                for i in range(3, n - 2):
                    if R.random() < tatter * 0.35:
                        a = ang + droop * (i / n) ** 2; q = pts[i]; m_ = mid[i]
                        tip = (m_[0] + (q[0] - m_[0]) * 0.15 + math.cos(a) * L * 0.02, m_[1] + (q[1] - m_[1]) * 0.15 + math.sin(a) * L * 0.02)
                        d.polygon([q, (q[0] + math.cos(a) * L * 0.012, q[1] + math.sin(a) * L * 0.012), tip], fill=0)
            # veins: parallel lines from midrib to edge, angled to the tip; midrib line
            vw = max(1, int(0.0011 * k)); dl.line(mid, fill=200, width=max(2, int(0.003 * k)))
            for i in range(1, n, 1):
                for side, pts in ((1, pts_l), (-1, pts_r)):
                    m_ = mid[i]; q = pts[min(n, i + 2)]
                    dl.line([m_, q], fill=110, width=vw)
            # light edge on one side
            dh.line(pts_l, fill=140, width=max(1, int(0.002 * k)))
        def ravenala(u, z0, s, colr, linec):
            """traveller's palm: trunk + flat fan of paddle leaves"""
            th = (1.0 + R.uniform(-0.15, 0.2)) * s; tw = 0.055 * s * k
            p0 = to_px(u, z0); p1 = to_px(u + R.uniform(-0.04, 0.04), z0 + th)
            # trunk with ring scars
            for i in range(24):
                t = i / 24; t2 = (i + 1) / 24
                a = (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t); b = (p0[0] + (p1[0] - p0[0]) * t2, p0[1] + (p1[1] - p0[1]) * t2)
                w = tw * (1.15 - 0.3 * t); d.line([a, b], fill=255, width=int(w)); di.line([a, b], fill=colr, width=int(w))
                dl.line([(a[0] - w * 0.45, a[1]), (a[0] + w * 0.45, a[1] - w * 0.05)], fill=150, width=max(1, int(0.0015 * k)))
            # fan base (sheathing) and petioles + blades
            nl = R.randint(15, 19); spread = math.radians(R.uniform(150, 172))
            for j in range(nl):
                t = j / (nl - 1); ang = -math.pi / 2 - spread / 2 + spread * t + R.uniform(-0.03, 0.03)
                pet = (0.42 + 0.14 * math.sin(math.pi * t)) * s * k; L = (0.48 + 0.18 * math.sin(math.pi * t) + R.uniform(-0.06, 0.06)) * s * k
                q = (p1[0] + pet * math.cos(ang), p1[1] + pet * math.sin(ang))
                d.line([p1, q], fill=255, width=max(2, int(0.012 * s * k))); di.line([p1, q], fill=colr, width=max(2, int(0.012 * s * k)))
                dl.line([p1, q], fill=90, width=max(1, int(0.0015 * k)))
                droop = (0.55 if math.cos(ang) > 0 else -0.55) * (1 - abs(math.sin(ang))) ** 0.7 + R.uniform(-0.08, 0.08)
                paddle(q, ang, L, (0.13 + R.uniform(-0.02, 0.02)) * s * k, colr, droop=droop, tatter=0.5)
            for j in range(R.randint(1, 3)):
                ang = math.pi / 2 + R.uniform(-0.35, 0.35); paddle((p1[0] + R.uniform(-0.03, 0.03) * s * k, p1[1] + 0.05 * s * k), ang, R.uniform(0.35, 0.5) * s * k, 0.08 * s * k, tuple(int(v * 1.12) for v in colr), droop=R.uniform(-0.2, 0.2), tatter=1.0)
            # sheath "fan" wedge
            sh = [p1]
            for j in range(9):
                a = -math.pi / 2 - spread * 0.42 + spread * 0.84 * j / 8; sh.append((p1[0] + 0.16 * s * k * math.cos(a), p1[1] + 0.16 * s * k * math.sin(a)))
            d.polygon(sh, fill=255); di.polygon(sh, fill=colr)
            for j in range(1, 9): dl.line([p1, sh[j]], fill=120, width=max(1, int(0.0015 * k)))
        def banana(u, z0, s, colr):
            top = to_px(u, z0 + 0.7 * s); base = to_px(u, z0)
            d.line([base, top], fill=255, width=int(0.07 * s * k)); di.line([base, top], fill=colr, width=int(0.07 * s * k))
            for j in range(R.randint(5, 7)):
                ang = -math.pi / 2 + R.uniform(-1.3, 1.3); L = R.uniform(0.55, 0.85) * s * k
                droop = (0.7 if math.cos(ang) > 0 else -0.7) * R.uniform(0.6, 1.2)
                paddle((top[0], top[1] + R.uniform(0, 0.1) * s * k), ang, L, 0.2 * s * k, colr, droop=droop, tatter=0.9)
        def fern(u, z0, s, colr):
            base = to_px(u, z0)
            for j in range(R.randint(7, 11)):
                ang = -math.pi / 2 + R.uniform(-1.2, 1.2); L = R.uniform(0.25, 0.45) * s * k; pts = [base]
                for i in range(1, 16):
                    t = i / 15; a = ang + (0.9 if math.cos(ang) > 0 else -0.9) * t * t
                    pts.append((pts[-1][0] + L / 15 * math.cos(a), pts[-1][1] + L / 15 * math.sin(a)))
                d.line(pts, fill=255, width=max(2, int(0.004 * k))); di.line(pts, fill=colr, width=max(2, int(0.004 * k)))
                for i in range(1, 15):
                    t = i / 15; ln = (1 - t) * 0.06 * s * k + 0.01 * s * k
                    a = math.atan2(pts[i + 1][1] - pts[i][1], pts[i + 1][0] - pts[i][0])
                    for sg in (-1, 1):
                        q = (pts[i][0] + ln * math.cos(a + sg * 1.0), pts[i][1] + ln * math.sin(a + sg * 1.0))
                        d.line([pts[i], q], fill=255, width=max(2, int(0.006 * s * k))); di.line([pts[i], q], fill=colr, width=max(2, int(0.006 * s * k)))
        def fan_from_below(cx, cy, s, colr):
            p1 = (cx * k, cy * k); nl = R.randint(16, 20); a0 = R.uniform(0, TAU)
            for j in range(nl):
                ang = a0 + TAU * j / nl + R.uniform(-0.05, 0.05); pet = 0.25 * s * k; L = R.uniform(0.45, 0.6) * s * k
                q = (p1[0] + pet * math.cos(ang), p1[1] + pet * math.sin(ang)); d.line([p1, q], fill=255, width=int(0.012 * s * k)); di.line([p1, q], fill=colr, width=int(0.012 * s * k))
                paddle(q, ang, L, 0.13 * s * k, colr, droop=R.uniform(-0.25, 0.25), tatter=0.5)
        for (u, kind, s, _, zc) in layers[lay]:
            colr = _hex(R.choice(inks[lay])) if kind != 'fern' else _hex(olive[lay])
            us = [u] + ([u - W_m, u + W_m] if wrap else [])
            for uu in us:
                if kind == 'ravenala': ravenala(uu, 0.0 if lay == 2 else R.uniform(0.15, 0.4), s, colr, None)
                elif kind == 'banana': banana(uu, 0.0, s, _hex(olive[lay]) if R.random() < 0.6 else colr)
                elif kind == 'fern': fern(uu, R.uniform(0.0, 0.25), s, colr)
                elif kind == 'fanb': fan_from_below(uu, H_m - zc, s, colr)
        a = np.asarray(im.filter(ImageFilter.GaussianBlur(0.6 * SS)), np.float32)[..., None] / 255
        c = np.asarray(ink, np.float32)
        ln = np.asarray(lines, np.float32)[..., None] / 255; hl = np.asarray(hi, np.float32)[..., None] / 255
        c = c * (1 - ln * (0.45 if lay == 2 else 0.3)) + 255 * hl * 0.18 * (lay == 2)
        # brush texture inside shapes
        nz = np.asarray(Image.fromarray((np.random.default_rng(seed + lay).random((H // 8 + 1, W // 8 + 1)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32)[..., None] / 255
        c = c * (0.92 + 0.16 * nz)
        canvas = canvas * (1 - a) + c * a
        # mist band over this layer (atmospheric understorey)
        if lay < 2 and not canopy:
            zz = (H_m - np.arange(H) / k)[:, None, None]
            mist = np.clip(1.0 - zz / (0.9 + 0.3 * lay), 0, 1) ** 1.5 * 0.55 + 0.18
            canvas = canvas * (1 - mist) + bgc * mist
        elif lay < 2: canvas = canvas * 0.45 + bgc * 0.55
    # paper grain
    g = np.random.default_rng(seed).normal(0, 3.0, (H, W, 1)); canvas = canvas + g
    out = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)).resize((W // SS, H // SS), Image.LANCZOS)
    return out


PALM_PERIM = None
def palm_mural_image(total_w, h_m=2.66, ppm=360, seed=7):
    """one continuous sepia/olive traveller's-palm panorama that runs once around the Powder Room (c2b3657d): tall ravenala trunks rising
    from a misty fern understorey, banana plants, fine vein linework on a cream #e8dcc6 ground. -> path"""
    path = os.path.join(TEXDIR, f'palm_pano_v4_{int(total_w * 100)}_{ppm}_s{seed}.png')
    if os.path.exists(path): return path
    os.makedirs(TEXDIR, exist_ok=True); np, Image, _, _ = _np()
    R0 = random.Random(seed); Wt = total_w; plan = []
    for i in range(13): plan.append((i * Wt / 13 + R0.uniform(0, 0.3), 'ravenala', R0.uniform(0.48, 0.6), 0))
    for i in range(10): plan.append((i * Wt / 10 + 0.25 + R0.uniform(-0.1, 0.1), 'ravenala' if i % 3 else 'banana', R0.uniform(0.6, 0.72), 1))
    for u in PALM_PERIM or (0.55, 2.35, 4.3, 5.85): plan.append((u, 'ravenala', R0.uniform(0.8, 0.9), 2))
    for u in (1.45, 3.35, 5.1): plan.append((u, 'banana', 0.72, 2))
    for i in range(int(Wt * 2.6)): plan.append((R0.uniform(0, Wt), 'fern', R0.uniform(0.8, 1.15), 2 if i % 2 else 1))
    _paint_palms(Wt, h_m, ppm, seed, plan).save(path); return path

def palm_canopy_image(w_m, h_m, ppm=420, seed=12):
    """ceiling crop of the same mural: traveller's-palm fans seen from below on cream"""
    path = os.path.join(TEXDIR, f'palm_canopy_v3_{int(w_m * 100)}x{int(h_m * 100)}_s{seed}.png')
    if os.path.exists(path): return path
    os.makedirs(TEXDIR, exist_ok=True); np, Image, _, _ = _np()
    R0 = random.Random(seed); plan = []
    for i in range(6): plan.append((R0.uniform(0, w_m), 'fanb', 0.7, 0, R0.uniform(0, h_m)))
    for i in range(3): plan.append((R0.uniform(0, w_m), 'fanb', 0.85, 1, R0.uniform(0, h_m)))
    plan += [(w_m * 0.28, 'fanb', 1.0, 2, h_m * 0.3), (w_m * 0.75, 'fanb', 0.95, 2, h_m * 0.72)]
    _paint_palms(w_m, h_m, ppm, seed, plan, wrap=False, canopy=True).save(path); return path

def mosaic_images(w_m, h_m, seed=5, tess=0.012):
    """figurative mosaic (an Indian miniature re-laid in 12 mm tesserae): sepia / umber / ochre glass with ~15 % gold-leaf smalti,
    every tessera slightly tilted - Master Bathroom (0e431ffa). -> (colour, height, gold) paths"""
    key = f'mosaic_v3_{int(w_m * 100)}x{int(h_m * 100)}_s{seed}'
    pc, ph, pg = (os.path.join(TEXDIR, key + s_ + '.png') for s_ in ('', '_h', '_g'))
    if all(os.path.exists(q) for q in (pc, ph, pg)): return pc, ph, pg
    os.makedirs(TEXDIR, exist_ok=True); np, Image, _, IF = _np()
    src = Image.open(decor._art_image('miniature', w_m / h_m, seed)).convert('RGB')
    nx, ny = int(round(w_m / tess)), int(round(h_m / tess)); k = 12
    small = np.asarray(src.resize((nx, ny), Image.BOX)).astype(np.float32) / 255
    rng = np.random.default_rng(seed); lum = small.mean(-1)
    lo, hi = np.percentile(lum, 3), np.percentile(lum, 97); l = np.clip((lum - lo) / max(1e-3, hi - lo), 0, 1)
    stops = np.array([0.0, 0.3, 0.55, 0.8, 1.0]); cols = np.array([[0.13, 0.09, 0.06], [0.30, 0.20, 0.12], [0.55, 0.40, 0.23], [0.76, 0.60, 0.38], [0.90, 0.80, 0.62]])
    sep = np.stack([np.interp(l, stops, cols[:, i]) for i in range(3)], -1)
    small = sep * 0.82 + (small * (sep.mean(-1, keepdims=True) / np.maximum(1e-3, small.mean(-1, keepdims=True)))) * 0.18
    small = small * rng.uniform(0.86, 1.12, (ny, nx, 1))
    gold = ((l > 0.72) & (rng.random((ny, nx)) < 0.45)) | (rng.random((ny, nx)) < 0.05)
    gc = np.array([0.80, 0.62, 0.32]) * rng.uniform(0.75, 1.15, (ny, nx, 1)); small = np.where(gold[..., None], gc, small)
    big = np.repeat(np.repeat(small, k, 0), k, 1); gb = np.repeat(np.repeat(gold, k, 0), k, 1).astype(np.float32)
    yy, xx = np.mgrid[0:ny * k, 0:nx * k]
    jx = np.repeat(np.repeat(rng.integers(-1, 2, (ny, nx)), k, 0), k, 1); jy = np.repeat(np.repeat(rng.integers(-1, 2, (ny, nx)), k, 0), k, 1)
    gx = ((xx + jx) % k < 2) | ((yy + jy) % k < 2)
    big = np.where(gx[..., None], np.array([0.33, 0.29, 0.24]), big)
    tx = np.repeat(np.repeat(rng.uniform(-1, 1, (ny, nx)), k, 0), k, 1); ty = np.repeat(np.repeat(rng.uniform(-1, 1, (ny, nx)), k, 0), k, 1)
    fx = (xx % k) / k - 0.5; fy = (yy % k) / k - 0.5
    hgt = np.where(gx, 0.0, 0.75 + 0.25 * (tx * fx + ty * fy) * (1.0 + gb)).astype(np.float32)
    Image.fromarray(np.clip(big * 255, 0, 255).astype(np.uint8)).save(pc)
    Image.fromarray((np.clip(hgt, 0, 1) * 255).astype(np.uint8)).filter(IF.GaussianBlur(0.8)).save(ph)
    Image.fromarray((np.where(gx, 0, gb) * 255).astype(np.uint8)).save(pg)
    return pc, ph, pg

def _relief_paint(w_m, h_m, seed=3, ppm=360, animals=('deer',), trees=1, path=None):
    """dense carved-plaster relief (a9d5aa74): a tree with continuous branches and hanging wisteria clusters across the upper wall,
    animals at mid height, dahlia rosettes and leafy shrubs below, small leaves and hearts filling the gaps. Returns a float height map 0..1."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    from scipy.ndimage import gaussian_filter
    W_, H_ = int(w_m * ppm), int(h_m * ppm); R = random.Random(seed)
    base = Image.new('L', (W_, H_), 0); d = ImageDraw.Draw(base)          # raised shapes (255)
    cut = Image.new('L', (W_, H_), 0); dc = ImageDraw.Draw(cut)           # carved detail lines inside shapes
    occ = np.zeros((H_ // 20 + 1, W_ // 20 + 1), bool)
    def px(xm, zm): return (xm * ppm, (h_m - zm) * ppm)
    def mark(c, r):
        i0, i1 = int((c[1] - r) // 20), int((c[1] + r) // 20) + 1; j0, j1 = int((c[0] - r) // 20), int((c[0] + r) // 20) + 1
        occ[max(0, i0):max(0, i1), max(0, j0):max(0, j1)] = True
    def free(c, r):
        i0, i1 = int((c[1] - r) // 20), int((c[1] + r) // 20) + 1; j0, j1 = int((c[0] - r) // 20), int((c[0] + r) // 20) + 1
        if i0 < 0 or j0 < 0 or i1 > occ.shape[0] or j1 > occ.shape[1]: return False
        return not occ[i0:i1, j0:j1].any()
    def ell(c, rx, ry, ang=0.0, fill=255, dd=None):
        pts = [(c[0] + rx * math.cos(t) * math.cos(ang) - ry * math.sin(t) * math.sin(ang), c[1] + rx * math.cos(t) * math.sin(ang) + ry * math.sin(t) * math.cos(ang)) for t in [TAU * i / 20 for i in range(20)]]
        (dd or d).polygon(pts, fill=fill)
    def leaf(c, L, ang, wid=0.36, vein=True):
        tip = (c[0] + L * math.cos(ang), c[1] + L * math.sin(ang)); n = (-math.sin(ang), math.cos(ang)); pl, pr = [], []
        for i in range(11):
            t = i / 10; w = math.sin(math.pi * t) ** 0.7 * L * wid * 0.5; q = (c[0] + (tip[0] - c[0]) * t, c[1] + (tip[1] - c[1]) * t)
            pl.append((q[0] + n[0] * w, q[1] + n[1] * w)); pr.append((q[0] - n[0] * w, q[1] - n[1] * w))
        d.polygon(pl + pr[::-1], fill=255)
        if vein and L > 0.045 * ppm: dc.line([c, tip], fill=255, width=max(1, int(0.0016 * ppm)))
        mark(((c[0] + tip[0]) / 2, (c[1] + tip[1]) / 2), L * 0.4)
    def cluster(c, n, r):
        for i in range(n):
            t = i / max(1, n - 1); rr = r * (1 - 0.5 * t)
            for j in range(max(1, int(3 - 2 * t))):
                q = (c[0] + R.uniform(-1, 1) * r * (1.4 - t) * 1.1, c[1] + t * r * n * 0.95)
                ell(q, rr, rr * 0.9); mark(q, rr)
    from PIL import ImageDraw
    def branch(p, ang, L, w, depth):
        pts = [p]; a = ang; seg = 16
        for i in range(seg):
            a += R.uniform(-0.14, 0.14); a = min(-0.15, max(-math.pi + 0.15, a))
            if pts[-1][0] < 0.04 * W_: a += 0.15
            if pts[-1][0] > 0.96 * W_: a -= 0.15
            if pts[-1][1] < 0.05 * H_: a = a * 0.8 + 0.2 * (-math.pi / 2 + (0.6 if math.cos(a) > 0 else -0.6))
            q = (pts[-1][0] + L / seg * math.cos(a), pts[-1][1] + L / seg * math.sin(a)); ww = w * (1 - 0.55 * i / seg)
            d.line([pts[-1], q], fill=255, width=max(2, int(ww))); d.ellipse([q[0] - ww / 2, q[1] - ww / 2, q[0] + ww / 2, q[1] + ww / 2], fill=255); pts.append(q); mark(q, ww)
            if ww > 0.012 * ppm: dc.line([pts[-2], q], fill=160, width=max(1, int(0.0012 * ppm)))
            if depth <= 2 and i > 2 and R.random() < 0.55:
                for sg in (-1, 1):
                    if R.random() < 0.7: leaf(q, R.uniform(0.025, 0.045) * ppm, a + sg * R.uniform(0.7, 1.3), 0.4)
            if depth <= 2 and i > 3 and R.random() < 0.3: cluster((q[0], q[1] + 0.01 * ppm), R.randint(5, 9), R.uniform(0.006, 0.009) * ppm)
        if depth > 0:
            for k in range(R.choice((2, 2, 3))):
                branch(pts[R.randint(6, seg)], a + R.uniform(-0.9, 0.9), L * R.uniform(0.55, 0.75), w * 0.6, depth - 1)
        else:
            cluster(pts[-1], R.randint(7, 11), R.uniform(0.008, 0.011) * ppm)
    def dahlia(c, r0):
        for ring, sc in ((16, 1.0), (12, 0.72), (9, 0.46), (6, 0.24)):
            for j in range(ring):
                t = TAU * j / ring + sc * 0.4; q = (c[0] + math.cos(t) * r0 * sc * 0.6, c[1] + math.sin(t) * r0 * sc * 0.6)
                ell(q, r0 * sc * 0.36, r0 * sc * 0.13, t)
                dc.line([(c[0] + math.cos(t) * r0 * sc * 0.35, c[1] + math.sin(t) * r0 * sc * 0.35), (c[0] + math.cos(t) * r0 * sc * 0.88, c[1] + math.sin(t) * r0 * sc * 0.88)], fill=200, width=max(1, int(0.0012 * ppm)))
        ell(c, r0 * 0.12, r0 * 0.12); mark(c, r0)
    def shrub(c, s):
        for j in range(R.randint(7, 12)):
            a = -math.pi / 2 + R.uniform(-1.35, 1.35); L = R.uniform(0.06, 0.12) * s * ppm
            stem_end = (c[0] + math.cos(a) * L * 0.4, c[1] + math.sin(a) * L * 0.4)
            d.line([c, stem_end], fill=255, width=max(2, int(0.004 * ppm))); leaf(stem_end, L, a + R.uniform(-0.2, 0.2), 0.42)
    def deer(c, s, flip=1):
        u = s * ppm; X = lambda x: c[0] + flip * x * u; Y = lambda y: c[1] - y * u
        ell((X(0), Y(0.5)), 0.23 * u, 0.13 * u)
        d.polygon([(X(0.15), Y(0.6)), (X(0.25), Y(0.88)), (X(0.31), Y(0.86)), (X(0.24), Y(0.55))], fill=255)
        ell((X(0.3), Y(0.9)), 0.07 * u, 0.04 * u, -0.3 * flip)
        for lx in (-0.16, -0.08, 0.1, 0.17):
            d.line([(X(lx), Y(0.45)), (X(lx + 0.015), Y(0.22)), (X(lx + 0.005), Y(0.06))], fill=255, width=int(0.03 * u))
        for sg in (-1, 1):
            q = (X(0.28), Y(0.94)); pts = [q]
            for i in range(5): pts.append((pts[-1][0] + flip * sg * 0.02 * u, pts[-1][1] - 0.035 * u))
            d.line(pts, fill=255, width=int(0.012 * u))
            for i in (2, 4): d.line([pts[i], (pts[i][0] + flip * 0.04 * u, pts[i][1] - 0.02 * u)], fill=255, width=int(0.01 * u))
        for i in range(14):
            q = (X(R.uniform(-0.18, 0.18)), Y(R.uniform(0.47, 0.63))); rr = 0.007 * u; dc.ellipse([q[0] - rr, q[1] - rr, q[0] + rr, q[1] + rr], fill=255)
        dc.line([(X(-0.2), Y(0.5)), (X(0.18), Y(0.5))], fill=200, width=max(1, int(0.004 * u)))
        mark((X(0), Y(0.55)), 0.35 * u); mark((X(0), Y(0.2)), 0.25 * u)
    def bear(c, s, flip=1):
        u = s * ppm; X = lambda x: c[0] + flip * x * u; Y = lambda y: c[1] - y * u
        ell((X(0), Y(0.42)), 0.3 * u, 0.2 * u); ell((X(0.3), Y(0.45)), 0.11 * u, 0.09 * u); ell((X(0.4), Y(0.43)), 0.05 * u, 0.04 * u)
        ell((X(0.26), Y(0.55)), 0.03 * u, 0.03 * u)
        for lx in (-0.2, -0.1, 0.12, 0.2): d.rectangle([min(X(lx), X(lx + 0.07)), Y(0.35), max(X(lx), X(lx + 0.07)), Y(0.03)], fill=255)
        for i in range(30):  # fur: carved little strokes
            q = (X(R.uniform(-0.26, 0.26)), Y(R.uniform(0.3, 0.58))); dc.line([q, (q[0] + flip * 0.02 * u, q[1] + 0.012 * u)], fill=255, width=max(1, int(0.004 * u)))
        mark((X(0.05), Y(0.4)), 0.4 * u)
    def sprig(c, L, ang):
        pts = [c]; a = ang
        for i in range(8):
            a += R.uniform(-0.25, 0.25); q = (pts[-1][0] + L / 8 * math.cos(a), pts[-1][1] + L / 8 * math.sin(a)); pts.append(q)
        d.line(pts, fill=255, width=max(2, int(0.0045 * ppm)))
        for i in range(2, 9):
            sg = 1 if i % 2 else -1; aa = math.atan2(pts[i][1] - pts[i - 1][1], pts[i][0] - pts[i - 1][0])
            leaf(pts[i], R.uniform(0.022, 0.04) * ppm * (1.1 - i / 12), aa + sg * R.uniform(0.6, 1.0), 0.42, vein=False)
        if R.random() < 0.5: cluster(pts[-1], R.randint(3, 6), R.uniform(0.005, 0.007) * ppm)
        mark(pts[len(pts) // 2], L * 0.3)
    # 1. trees: trunks from the floor, main limbs spreading wide across the upper wall, hanging clusters everywhere
    for k in range(trees):
        x = (k + 0.5) / trees * w_m + R.uniform(-0.12, 0.12); p0 = px(x, 0.0); trunk = [p0]; a = -math.pi / 2
        for i in range(14):
            a += R.uniform(-0.06, 0.06); q = (trunk[-1][0] + 1.25 * ppm / 14 * math.cos(a), trunk[-1][1] + 1.25 * ppm / 14 * math.sin(a)); ww = 0.075 * ppm * (1 - 0.3 * i / 14)
            d.line([trunk[-1], q], fill=255, width=int(ww)); d.ellipse([q[0] - ww / 2, q[1] - ww / 2, q[0] + ww / 2, q[1] + ww / 2], fill=255)
            dc.line([(trunk[-1][0] + R.uniform(-0.3, 0.3) * ww, trunk[-1][1]), (q[0] + R.uniform(-0.3, 0.3) * ww, q[1])], fill=150, width=max(1, int(0.002 * ppm))); trunk.append(q); mark(q, ww)
        for ang in (-math.pi / 2 - 1.15, -math.pi / 2 - 0.55, -math.pi / 2 + 0.05, -math.pi / 2 + 0.6, -math.pi / 2 + 1.2):
            branch(trunk[R.randint(10, 14)], ang + R.uniform(-0.12, 0.12), R.uniform(0.75, 1.0) * ppm, 0.04 * ppm, 3)
    # 2. animals at mid height, cut out of the branches with a narrow halo
    for i, kind in enumerate(animals):
        x = (i + 0.5) / len(animals) * w_m + R.uniform(-0.05, 0.05); z = R.uniform(0.72, 0.85); s_ = R.uniform(0.62, 0.7); c = px(x, z)
        ell((c[0], c[1] - 0.5 * s_ * ppm), 0.36 * s_ * ppm, 0.36 * s_ * ppm, fill=0); ImageDraw.Draw(cut).ellipse([c[0] - 0.36 * s_ * ppm, c[1] - 0.86 * s_ * ppm, c[0] + 0.36 * s_ * ppm, c[1] - 0.14 * s_ * ppm], fill=0)
        (deer if kind == 'deer' else bear)(c, s_, 1 if i % 2 else -1)
    # 3. dahlias + shrubs in the lower band
    for i in range(int(w_m * 40)):
        c = px(R.uniform(0.06, w_m - 0.06), R.uniform(0.12, 1.25)); r0 = R.uniform(0.05, 0.085) * ppm
        if free(c, r0): (dahlia(c, r0) if R.random() < 0.5 else shrub((c[0], c[1] + r0 * 0.8), R.uniform(0.9, 1.3)))
    # 4. leafy sprigs fill the gaps to ~60 % coverage
    a = np.asarray(base, np.float32) / 255; tries = 0
    while a.mean() < 0.5 and tries < 8000:
        tries += 1; c = px(R.uniform(0.02, w_m - 0.02), R.uniform(0.05, h_m - 0.06))
        if free(c, 0.02 * ppm): sprig(c, R.uniform(0.07, 0.15) * ppm, R.uniform(0, TAU))
        if tries % 100 == 0: a = np.asarray(base, np.float32) / 255
    a = np.asarray(base, np.float32) / 255; cc = np.asarray(cut, np.float32) / 255
    h = gaussian_filter(a, 2.5) * 0.8 + gaussian_filter(a, 6) * 0.2 * (a > 0.1)
    h = np.clip(h / max(1e-6, h.max()) * 1.08, 0, 1) - 0.35 * gaussian_filter(cc, 1.0) * (a > 0.5)
    h = np.clip(h, 0, 1); cov = float((a > 0.5).mean())
    if path: Image.fromarray((h * 255).astype(np.uint8)).save(path)
    return h, cov


def relief_image(w_m, h_m, seed=3, animals=(), trees=1, ppm=360):
    """cached carved-plaster height map (PNG, 0..1) for a w_m x h_m wall"""
    key = f'relief_v3_{int(w_m * 100)}x{int(h_m * 100)}_s{seed}_{"-".join(animals) or "x"}_{trees}'; path = os.path.join(TEXDIR, key + '.png')
    if os.path.exists(path): return path
    os.makedirs(TEXDIR, exist_ok=True); _relief_paint(w_m, h_m, seed, ppm, animals, trees, path); return path

# ================================================================================================ geometry builders
def _supell(t, p): c = math.cos(t); return math.copysign(abs(c) ** (2.0 / p), c)
def loft(name, secs, m, n=32, axis='y', subd=2, cap0=True, cap1=True):
    """closed loft through superellipse sections. axis 'y': secs (y, cx, cz, a, b, p) rings in XZ; axis 'z': secs (z, cx, cy, a, b, p) rings in XY"""
    bm = bmesh.new(); rings = []
    for s, c1, c2, a, b, pw in secs:
        ring = []
        for i in range(n):
            t = TAU * i / n; u = c1 + a * _supell(t, pw); w = c2 + b * _supell(t - math.pi / 2, pw)
            ring.append(bm.verts.new((u, s, w) if axis == 'y' else (u, w, s)))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(n): bm.faces.new((r0[i], r0[(i + 1) % n], r1[(i + 1) % n], r1[i]))
    if cap0: bm.faces.new(rings[0][::-1])
    if cap1: bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj_from_bm(name, bm, m)
    if subd: md = o.modifiers.new('sub', 'SUBSURF'); md.levels = subd; md.render_levels = subd; finish(o)
    for pl in o.data.polygons: pl.use_smooth = True
    return o
def _rev(name, prof, m, segs=48):
    o = lamps.lathe(name, prof, m, segs=segs); return o
def _tube(name, pts, r, m, seg=12):
    b = decor._B(); b.tube(pts, r, m, seg=seg); o = b.obj(name, angle=60)
    for pl in o.data.polygons: pl.use_smooth = True
    return o
def _arc(c, r, a0, a1, n=8, plane='xz', y=0.0):
    out = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        if plane == 'xz': out.append((c[0] + r * math.cos(a), y, c[1] + r * math.sin(a)))
        else: out.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a), y))
    return out
def _bend(p0, corner, p1, r=0.02, n=5):
    """polyline p0 -> corner -> p1 with the corner rounded (radius r)"""
    p0, c, p1 = Vector(p0), Vector(corner), Vector(p1); a = (p0 - c).normalized(); b = (p1 - c).normalized()
    q0 = c + a * r; q1 = c + b * r; out = [tuple(p0)]
    for i in range(n + 1):
        t = i / n; q = (1 - t) ** 2 * q0 + 2 * (1 - t) * t * c + t * t * q1; out.append(tuple(q))
    out.append(tuple(p1)); return out
def _root(name, parts, dims=None):
    r = new_root(name); adopt(r, *[q for q in parts if q.parent is None])
    if dims: r['dims'] = dims
    return r

def make_wc(name, style='hung', plate=None, cer=None):
    """WC in the wall-local frame (wall at y=0, projects to -Y, stands on z=0). 'hung' = wall-hung pan (seat 0.40); 'classic' = pedestal pan.
    plate: material of the flush plate (placed at z 1.0 on the wall) or None"""
    cer = cer or m_ceramic(); parts = []
    if style == 'hung':
        secs = [(-0.0, 0, 0.27, 0.165, 0.13, 3.0), (-0.02, 0, 0.27, 0.168, 0.13, 3.0), (-0.16, 0, 0.27, 0.178, 0.128, 3.0), (-0.34, 0, 0.28, 0.172, 0.118, 3.0),
                (-0.47, 0, 0.295, 0.145, 0.10, 3.0), (-0.525, 0, 0.31, 0.095, 0.07, 2.6), (-0.54, 0, 0.32, 0.035, 0.03, 2.2)]
        parts.append(loft(name + ' pan', secs, cer, n=32, axis='y', subd=2)); zs = 0.40
        ls = [(-0.03, 0, zs + 0.016, 0.16, 0.016, 6.0), (-0.20, 0, zs + 0.016, 0.172, 0.017, 6.0), (-0.40, 0, zs + 0.016, 0.155, 0.017, 6.0), (-0.50, 0, zs + 0.016, 0.11, 0.016, 5.0), (-0.535, 0, zs + 0.016, 0.04, 0.015, 4.0)]
    else:
        secs = [(0.0, 0, -0.34, 0.12, 0.16, 2.6), (0.03, 0, -0.34, 0.125, 0.165, 2.6), (0.14, 0, -0.35, 0.105, 0.145, 2.6), (0.25, 0, -0.36, 0.15, 0.22, 2.4),
                (0.34, 0, -0.37, 0.18, 0.26, 2.3), (0.385, 0, -0.37, 0.185, 0.265, 2.3), (0.39, 0, -0.37, 0.17, 0.25, 2.3)]
        parts.append(loft(name + ' pan', secs, cer, n=32, axis='z', subd=2))
        parts.append(box(name + ' back', (0.30, 0.2, 0.385), (0, -0.1, 0.1925), cer, bevel=0.05, segments=4))
        zs = 0.39
        ls = [(-0.03, 0, zs + 0.018, 0.17, 0.018, 6.0), (-0.20, 0, zs + 0.018, 0.19, 0.018, 6.0), (-0.45, 0, zs + 0.018, 0.17, 0.018, 6.0), (-0.58, 0, zs + 0.018, 0.10, 0.017, 5.0), (-0.625, 0, zs + 0.018, 0.035, 0.015, 4.0)]
    lid = loft(name + ' lid', ls, cer, n=32, axis='y', subd=1); parts.append(lid)
    for sx in (-0.08, 0.08): parts.append(cyl(name + ' hinge', 0.012, 0.03, (sx, -0.04, zs + 0.012), cer, segments=12, axis='X'))
    if plate is not None:
        if style == 'classic':
            parts.append(box(name + ' flush plate', (0.24, 0.012, 0.16), (0, -0.006, 1.02), plate, bevel=0.004))
            for sx in (-0.045, 0.045): parts.append(cyl(name + ' button', 0.026, 0.016, (sx, -0.018, 1.02), plate, segments=24, axis='Y', bevel=0.004))
        else:
            parts.append(box(name + ' flush plate', (0.22, 0.008, 0.15), (0, -0.004, 1.0), plate, bevel=0.003))
            parts.append(box(name + ' button split', (0.004, 0.002, 0.14), (0.02, -0.009, 1.0), mat('Baths shadow', '#0a0908', 0.9)))
    return _root(name, parts, (0.37, 0.6, 0.42))

def make_vessel(name, kind='stone', rx=0.21, ry=None, h=0.15):
    """countertop vessel basin standing on z=0: 'stone' (thick travertine drum), 'oval' (thin glazed ceramic)"""
    if kind == 'stone':
        t = 0.025
        prof = [(0.0, 0.0), (rx - 0.03, 0.0), (rx - 0.005, 0.01), (rx, 0.03), (rx, h - 0.012), (rx - 0.004, h - 0.002), (rx - t * 0.5, h), (rx - t + 0.004, h - 0.002), (rx - t, h - 0.012),
                (rx - t - 0.01, 0.05), (rx * 0.45, t + 0.006), (0.03, t), (0.0, t)]
        o = _rev(name + ' bowl', prof, m_slab('Baths travertine', 'travertine'), 64)
    else:
        t = 0.008; prof = [(0.0, 0.0), (rx * 0.45, 0.0), (rx * 0.75, 0.01), (rx * 0.95, h * 0.45), (rx, h - 0.01), (rx - t * 0.5, h), (rx - t, h - 0.01), (rx * 0.93 - t, h * 0.45), (rx * 0.7, t + 0.01), (0.0, t + 0.005)]
        o = _rev(name + ' bowl', prof, m_ceramic(), 64)
    if ry: o.scale = (1.0, ry / rx, 1.0); bpy.context.view_layer.update(); finish(o)
    drain = cyl(name + ' drain', 0.02, 0.004, (0, 0, (0.025 if kind == 'stone' else 0.013) + 0.002), m_brass() if kind != 'stone' else m_bronze(), segments=24)
    return _root(name, [o, drain], (2 * rx, 2 * (ry or rx), h))

def make_wall_spout(name, metal, L=0.2, z=0.0, handle=True):
    """wall-mounted basin spout at height z (wall at y=0) reaching L into the room; lever above"""
    parts = [cyl(name + ' rose', 0.028, 0.01, (0, -0.005, z), metal, segments=32, axis='Y', bevel=0.003)]
    parts.append(_tube(name + ' spout', [(0, -0.005, z)] + _bend((0, -0.01, z), (0, -L, z), (0, -L, z - 0.03), r=0.012)[1:], 0.0105, metal, seg=16))
    if handle:
        parts.append(cyl(name + ' lever rose', 0.024, 0.01, (0, -0.005, z + 0.11), metal, segments=32, axis='Y', bevel=0.003))
        parts.append(_tube(name + ' lever', [(0, -0.008, z + 0.11), (0, -0.05, z + 0.11), (0, -0.07, z + 0.125)], 0.0055, metal, seg=10))
    return _root(name, parts)

def make_deck_mixer(name, metal, h=0.30, reach=0.14):
    """tall vessel mixer standing on z=0, spout reaching -Y"""
    parts = [cyl(name + ' base', 0.026, 0.012, (0, 0, 0.006), metal, segments=32, bevel=0.003)]
    parts.append(_tube(name + ' body', [(0, 0, 0.0)] + _bend((0, 0, 0.01), (0, 0, h), (0, -reach, h), r=0.04, n=8)[1:] + [(0, -reach, h - 0.035)], 0.012, metal, seg=16))
    parts.append(_tube(name + ' lever', [(0, 0.0, h * 0.55), (0.06, 0.0, h * 0.58)], 0.005, metal, seg=10))
    parts.append(cyl(name + ' lever cap', 0.012, 0.03, (0.0, 0.0, h * 0.55), metal, segments=20, axis='X'))
    return _root(name, parts)

def make_shower_set(name, metal, head_h=2.15, reach=0.42, head_r=0.13, mixer_z=1.05, square=False):
    """wall-arm rain shower + concealed mixer (wall at y=0)"""
    parts = [cyl(name + ' arm rose', 0.03, 0.012, (0, -0.006, head_h + 0.06), metal, segments=32, axis='Y', bevel=0.003)]
    parts.append(_tube(name + ' arm', [(0, -0.006, head_h + 0.06), (0, -reach, head_h + 0.06), (0, -reach, head_h + 0.02)], 0.011, metal, seg=14))
    if square: parts.append(box(name + ' head', (2 * head_r, 2 * head_r, 0.012), (0, -reach, head_h + 0.008), metal, bevel=0.004))
    else: parts.append(cyl(name + ' head', head_r, 0.012, (0, -reach, head_h + 0.008), metal, segments=64, bevel=0.004))
    parts.append(cyl(name + ' face', head_r * 0.92, 0.002, (0, -reach, head_h + 0.001), mat('Baths shower face', '#2b2a28', 0.5, 0.6), segments=64))
    parts.append(cyl(name + ' mixer plate', 0.075, 0.01, (0, -0.005, mixer_z), metal, segments=48, axis='Y', bevel=0.003))
    parts.append(cyl(name + ' mixer knob', 0.022, 0.05, (0, -0.035, mixer_z), metal, segments=24, axis='Y', bevel=0.004))
    parts.append(_tube(name + ' mixer lever', [(0, -0.055, mixer_z), (0, -0.06, mixer_z + 0.075)], 0.006, metal, seg=10))
    return _root(name, parts)

def make_glass_screen(name, w, h=2.0, metal=None, bar=True):
    """fixed shower screen in the local X-Z plane (from x=0 to x=w), 8 mm glass, thin frame channel on the wall side and a stabiliser bar"""
    g = m_glass(); metal = metal or m_black(); parts = [box(name + ' glass', (w, 0.008, h), (w / 2, 0, h / 2 + 0.005), g, bevel=0.002)]
    parts.append(box(name + ' channel', (0.02, 0.022, h), (0.01, 0, h / 2 + 0.005), metal, bevel=0.002))
    parts.append(box(name + ' foot', (w, 0.02, 0.012), (w / 2, 0, 0.006), metal, bevel=0.002))
    if bar: parts.append(box(name + ' top rail', (w, 0.016, 0.016), (w / 2, 0, h + 0.005 - 0.008), metal, bevel=0.003))
    return _root(name, parts)

def make_round_timber_mirror(name, r=0.32, wood=None):
    """round mirror in a solid timber ring (ca88bf17), wall piece (wall at y=0)"""
    wood = wood or m_wood('teak'); fw = 0.035; fd = 0.03
    ring = _rev(name + ' frame', [(r - fw, fd * 0.2), (r - fw, fd * 0.85), (r - fw + 0.006, fd), (r - 0.006, fd), (r, fd * 0.8), (r, 0.0)], wood, 96)
    ring.rotation_euler = (math.radians(90), 0, 0); ring.location = (0, 0, 0)
    glass = cyl(name + ' glass', r - fw + 0.002, 0.004, (0, 0, fd * 0.45), decor._m_mirror(), segments=96); glass.rotation_euler = (math.radians(90), 0, 0)
    bpy.context.view_layer.update()
    for o in (ring, glass): finish(o)
    return _root(name, [ring, glass], (2 * r, fd, 2 * r))

def make_rect_mirror(name, w, h, metal):
    """rectangular mirror in a slim bronze frame (wall at y=0, origin at its centre)"""
    fw, fd = 0.018, 0.025; parts = [box(name + ' glass', (w - 0.02, 0.006, h - 0.02), (0, -0.012, 0), decor._m_mirror())]
    for sx in (-1, 1): parts.append(box(name + ' stile', (fw, fd, h), (sx * (w - fw) / 2, -fd / 2, 0), metal, bevel=0.003))
    for sz in (-1, 1): parts.append(box(name + ' rail', (w, fd, fw), (0, -fd / 2, sz * (h - fw) / 2), metal, bevel=0.003))
    return _root(name, parts, (w, fd, h))

def make_brass_bin(name, r=0.105, h=0.27, metal=None):
    metal = metal or m_brass()
    o = _rev(name + ' body', [(0.0, 0.0), (r - 0.004, 0.0), (r, 0.006), (r, h - 0.004), (r - 0.002, h), (r - 0.006, h), (r - 0.006, 0.012), (0.0, 0.012)], metal, 48)
    return _root(name, [o], (2 * r, 2 * r, h))

def make_roll_holder(name, metal):
    parts = [cyl(name + ' rose', 0.022, 0.008, (0, -0.004, 0), metal, segments=24, axis='Y', bevel=0.002)]
    parts.append(_tube(name + ' arm', _bend((0, -0.008, 0), (0, -0.07, 0), (0.12, -0.07, 0), r=0.02), 0.006, metal, seg=10))
    parts.append(cyl(name + ' roll', 0.055, 0.1, (0.06, -0.07, -0.0), mat('Baths paper roll', '#f6f3ee', 0.95), segments=40, axis='X', bevel=0.004))
    parts.append(cyl(name + ' core', 0.021, 0.101, (0.06, -0.07, -0.0), mat('Baths roll core', '#b79c7a', 0.9), segments=24, axis='X'))
    return _root(name, parts)

def make_jute_mat(name, r=0.34):
    o = cyl(name + ' mat', r, 0.008, (0, 0, 0.004), m_jute(), segments=96, bevel=0.003)
    return _root(name, [o], (2 * r, 2 * r, 0.008))

def make_downlight(name, x, y, energy=20.0, spot=75, trim=None, z=H):
    trim = trim or mat('Baths downlight trim', '#ece7dd', 0.5)
    parts = [cyl(name + ' trim', 0.048, 0.006, (x, y, z - 0.003), trim, segments=40, bevel=0.002),
             cyl(name + ' lens', 0.032, 0.002, (x, y, z - 0.0065), m_led('Baths downlight lens', 6.0), segments=32)]
    li = _light(name + ' spot', 'SPOT', (x, y, z - 0.012), energy, aim=(x, y, 0.0), size=0.03, spot=spot, blend=0.6)
    r = _root(name, parts + [li]); return r

def make_led_strip(name, a, b, w=0.012, strength=12.0):
    """emissive strip (thin box) from a to b (world points), width w, 4 mm high"""
    a, b = Vector(a), Vector(b); d = b - a; L = d.length
    o = box(name, (L, w, 0.004), (0, 0, 0), m_led('Baths LED strip', strength)); o.location = (a + b) / 2; o.rotation_euler = (0, 0, math.atan2(d.y, d.x)); return o

def m_clear_glass(name='Baths clear glass', tint='#f4f8f5', rough=0.02, ior=1.5):
    """real refracting glass (jars, pendant cylinders, shelf plates)"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.remove(P(m)); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    g = _N(nt, 'BsdfGlass', Roughness=rough, IOR=ior); g.inputs['Color'].default_value = (*col(tint), 1.0); nt.links.new(g.outputs[0], out.inputs['Surface']); return m
def m_water():
    return m_clear_glass('Baths jar water v2', '#f2f7f1', 0.0, 1.33)
def m_opal():
    """opal glass globe that glows evenly (the lamp inside is a point light; the globe skips shadow rays)"""
    m = bpy.data.materials.get('Baths opal globe')
    if m: return m
    m, nt, p = _new('Baths opal globe'); L = nt.links.new
    p.inputs['Base Color'].default_value = (*col('#f7f1e7'), 1); p.inputs['Roughness'].default_value = 0.45
    p.inputs['Coat Weight'].default_value = 1.0; p.inputs['Coat Roughness'].default_value = 0.05
    p.inputs['Subsurface Weight'].default_value = 0.2; p.inputs['Emission Color'].default_value = (*col('#ffd9a8'), 1)
    lw = _N(nt, 'LayerWeight', Blend=0.5); L(_math(nt, 'MULTIPLY_ADD', _math(nt, 'SUBTRACT', 1.0, lw.outputs['Facing']), 2.2, 0.8), p.inputs['Emission Strength']); return m
def _no_shadow(o):
    for q in family(o) if o.children else [o]:
        try: q.visible_shadow = False
        except Exception: pass

def make_globe_sconce(name, metal, r=0.075):
    """wall sconce: round back plate, short arm, smooth opal globe (subdivided sphere) with a 3.5 W lamp inside. Wall at y=0, projects -Y."""
    parts = [cyl(name + ' plate', 0.05, 0.014, (0, -0.007, 0), metal, segments=40, axis='Y', bevel=0.004)]
    parts.append(_tube(name + ' arm', _bend((0, -0.01, 0), (0, -0.13, 0), (0, -0.13, 0.05), r=0.03), 0.0065, metal, seg=14))
    parts.append(_rev(name + ' cup', [(0.0, 0.0), (0.028, 0.0), (0.032, 0.012), (0.03, 0.026), (0.0, 0.026)], metal, 40)); parts[-1].location = (0, -0.13, 0.04)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=r)
    for v in bm.verts:
        if v.co.z < -r * 0.82: v.co.z = -r * 0.82
    g = obj_from_bm(name + ' globe', bm, m_opal()); g.location = (0, -0.13, 0.066 + r * 0.82)
    sd = g.modifiers.new('sub', 'SUBSURF'); sd.levels = 2; sd.render_levels = 2
    for pl in g.data.polygons: pl.use_smooth = True
    g.visible_shadow = False; parts.append(g)
    li = _light(name + ' lamp', 'POINT', (0, -0.13, 0.066 + r * 0.82), 3.5, size=0.03); parts.append(li)
    return _root(name, parts, (2 * r, 0.13 + r, 0.07 + 2 * r))

def make_glass_pendant(name, drop, metal, r=0.045, h=0.2):
    """clear glass cylinder pendant on a thin brass rod (c2b3657d). Origin at the ceiling fixing point, hangs to z = -drop (bottom of the glass)."""
    parts = [cyl(name + ' canopy', 0.035, 0.012, (0, 0, -0.006), metal, segments=32, bevel=0.003)]
    parts.append(cyl(name + ' rod', 0.0035, drop - h - 0.03, (0, 0, -(drop - h - 0.03) / 2 - 0.012), metal, segments=10))
    parts.append(_rev(name + ' cap', [(0.0, 0.0), (r + 0.004, 0.0), (r + 0.004, 0.022), (0.012, 0.03), (0.0, 0.03)], metal, 40)); parts[-1].location = (0, 0, -drop + h - 0.002)
    gl = _rev(name + ' glass', [(r - 0.003, 0.004), (r - 0.003, h - 0.002), (r, h - 0.002), (r, 0.003), (r - 0.002, 0.0), (0.0, 0.0), (0.0, 0.003), (r - 0.003, 0.004)], m_clear_glass(), 48)
    gl.location = (0, 0, -drop); gl.visible_shadow = False; parts.append(gl)
    fil = mat('Baths filament', '#ffcf8a', 0.5, 0.0, Emission_Color='#ffb35c', Emission_Strength=25.0)
    parts.append(cyl(name + ' bulb stem', 0.006, 0.05, (0, 0, -drop + h - 0.03), metal, segments=12))
    parts.append(_tube(name + ' filament', [(0, 0, -drop + h - 0.055), (0, 0, -drop + 0.06)], 0.0016, fil, seg=6))
    li = _light(name + ' lamp', 'POINT', (0, 0, -drop + 0.11), 4.0, size=0.02); parts.append(li)
    return _root(name, parts)

def make_bidet_spray(name, metal, z=0.62):
    """health faucet (bidet spray): wall outlet with stop valve, holder bracket, handset and a hose looping below. Wall at y=0, room -Y."""
    parts = [cyl(name + ' rose', 0.026, 0.01, (0, -0.005, z), metal, segments=32, axis='Y', bevel=0.003),
             cyl(name + ' valve', 0.012, 0.045, (0, -0.03, z), metal, segments=20, axis='Y', bevel=0.002),
             _tube(name + ' valve lever', [(0, -0.035, z), (0.0, -0.04, z + 0.045)], 0.004, metal, seg=8),
             cyl(name + ' outlet', 0.009, 0.03, (0, -0.045, z - 0.025), metal, segments=16)]
    hx, hz = 0.07, z + 0.1
    parts.append(cyl(name + ' holder rose', 0.018, 0.008, (hx, -0.004, hz + 0.07), metal, segments=24, axis='Y', bevel=0.002))
    parts.append(_tube(name + ' holder', [(hx, -0.006, hz + 0.07), (hx, -0.035, hz + 0.07), (hx, -0.045, hz + 0.055)], 0.0055, metal, seg=10))
    # handset: tapered grip, head tilted to the wall
    parts.append(loft(name + ' handset', [(hz - 0.08, hx, -0.045, 0.011, 0.011, 2.0), (hz - 0.0, hx, -0.045, 0.0135, 0.0135, 2.0), (hz + 0.04, hx, -0.046, 0.017, 0.015, 2.2), (hz + 0.055, hx, -0.047, 0.017, 0.015, 2.2), (hz + 0.06, hx, -0.047, 0.012, 0.010, 2.2)], metal, n=20, axis='z', subd=1))
    pts = []
    for i in range(25):
        t = i / 24; a = math.pi * t
        pts.append((hx * t + 0.04 * math.sin(a), -0.047 - 0.012 * math.sin(a), (z - 0.04) * (1 - t) + (hz - 0.085) * t - 0.36 * math.sin(a) ** 1.3))
    parts.append(_tube(name + ' hose', pts, 0.0055, metal, seg=10))
    return _root(name, parts)

# ------------------------------------------------------------------------------------------------ the shelf of 4367d24c
_HEART = ((0.0, 0.42), (0.05, 0.86), (0.16, 1.0), (0.34, 0.95), (0.55, 0.74), (0.75, 0.44), (0.9, 0.17), (1.0, 0.0))
def m_pothos():
    """golden-pothos leaf: waxy green with cream streaks along the veins, translucent"""
    m = bpy.data.materials.get('Baths pothos leaf v2')
    if m: return m
    m, nt, p = _new('Baths pothos leaf v2'); L = nt.links.new; uv = _N(nt, 'TexCoord').outputs['UV']; u, v, _ = _sepv(nt, uv); geo = _N(nt, 'NewGeometry')
    c = _mixc(nt, geo.outputs['Random Per Island'], col('#26521f'), col('#3f7a2c'))
    st = _noise(nt, _comb(nt, _math(nt, 'MULTIPLY', u, 3.0), _math(nt, 'MULTIPLY', v, 0.6), geo.outputs['Random Per Island']), 4.0, 3.0, 0.6)
    var = _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.56, 0.68, st), _math(nt, 'GREATER_THAN', geo.outputs['Random Per Island'], 0.35))
    c = _mixc(nt, _math(nt, 'MULTIPLY', var, 0.8), c, col('#d9d39a'))
    mid = _math(nt, 'SMOOTHSTEP', 0.05, 0.0, _math(nt, 'ABSOLUTE', _math(nt, 'SUBTRACT', u, 0.5)))
    c = _mixc(nt, _math(nt, 'MULTIPLY', mid, 0.5), c, col('#a6b86a')); L(c, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.38; p.inputs['Coat Weight'].default_value = 0.35; p.inputs['Coat Roughness'].default_value = 0.15
    p.inputs['Transmission Weight'].default_value = 0.0; p.inputs['Subsurface Weight'].default_value = 0.15
    L(_bump(nt, mid, -0.3, 0.0008), p.inputs['Normal'])
    try: m.node_tree.nodes['Principled BSDF'].subsurface_method = 'BURLEY'
    except Exception: pass
    return m

def _pothos(name, base, rng, vines=((-0.35, 0.30), (0.1, 0.38), (0.45, 0.26)), edge_y=-0.21, edge_z=0.0):
    """golden pothos cutting in a jar: 2-3 vines leave the jar mouth (`base`, local), run over the shelf front edge (y = edge_y, z = edge_z) and trail
    25-40 cm; alternating heart-shaped leaves 3-7 cm with cream variegation; a short upright tuft at the mouth"""
    leafm = m_pothos(); stem = mat('Baths pothos stem', '#5a7a31', 0.55); b = decor._B(); base = Vector(base)
    for k, (dx, trail) in enumerate(vines):
        lip = Vector((base.x + dx * 0.35, edge_y - 0.01, edge_z + 0.02)); end = Vector((base.x + dx * 0.5 + rng.uniform(-0.03, 0.03), edge_y - 0.05, edge_z - trail))
        pts = []
        for i in range(25):
            t = i / 24
            if t < 0.35:
                s = t / 0.35; q = base.lerp(lip, s) + Vector((0, 0, 0.06 * math.sin(math.pi * s)))
            else:
                s = (t - 0.35) / 0.65; q = lip.lerp(end, s) + Vector((0.015 * math.sin(s * 7 + k), -0.02 * math.sin(math.pi * s), 0))
            pts.append(q)
        b.tube(pts, [0.0022 * (1 - 0.35 * i / 24) for i in range(25)], stem, seg=6)
        for i in range(2, 25, 2):
            p = pts[i]; tng = (pts[min(24, i + 1)] - pts[i - 1]).normalized(); side = tng.cross(Vector((0, -1, 0.2)))
            if side.length < 1e-3: side = Vector((1, 0, 0))
            side.normalize(); sgn = 1 if (i // 2) % 2 else -1
            t = i / 24; Lf = rng.uniform(0.03, 0.07) * (1.0 - 0.35 * t)
            ax = (side * sgn * 0.75 + tng * 0.45 + Vector((0, -0.25, -0.15))).normalized()
            nrm = Vector((0, -1, 0.35)).normalized() if t > 0.35 else Vector((0, -0.3, 1)).normalized()
            pet = p + ax * 0.012; b.tube([p, pet], 0.0012, stem, seg=4)
            b.leaf(pet, ax, nrm, Lf, Lf * 0.78, leafm, shape=_HEART, fold=0.16, bend=0.1)
    for k in range(4):
        a = TAU * k / 4 + rng.uniform(0, 0.6); ax = Vector((math.cos(a) * 0.45, math.sin(a) * 0.45, 0.9)).normalized()
        tip = base + ax * rng.uniform(0.04, 0.07); b.tube([base, tip], 0.0018, stem, seg=5)
        b.leaf(tip, (ax + Vector((math.cos(a), math.sin(a), 0)) * 0.6).normalized(), Vector((math.cos(a), math.sin(a), 0.8)), rng.uniform(0.045, 0.065), 0.04, leafm, shape=_HEART, fold=0.18, bend=0.12)
    o = b.obj(name, angle=60)
    for pl in o.data.polygons: pl.use_smooth = True
    return o

def _towel_drape(name, w, rw, yb, front=0.48, back=0.40, seed=1):
    """waffle towel folded in half lengthwise and hung over a horizontal bar (axis X, at y=yb, z=0, radius rw): soft vertical folds that grow
    towards the hem, a sag of the hem, a rolled edge"""
    rng = random.Random(seed); nu, nv = 40, 90; arc = math.pi * (rw + 0.003); Ltot = back + arc + front
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); V = []
    fr = [(rng.uniform(1.2, 2.0), rng.uniform(0, TAU), 0.6), (rng.uniform(2.6, 3.6), rng.uniform(0, TAU), 0.3), (rng.uniform(5.0, 6.5), rng.uniform(0, TAU), 0.12)]
    for j in range(nv + 1):
        s = Ltot * j / nv; row = []
        for i in range(nu + 1):
            xf = i / nu; x = -w / 2 + w * xf
            if s < back: y, z, hang = yb + rw + 0.003, -(back - s), back - s
            elif s < back + arc: th = (s - back) / (rw + 0.003); y, z, hang = yb + (rw + 0.003) * math.cos(th), (rw + 0.003) * math.sin(th), 0.0
            else: y, z, hang = yb - rw - 0.003, -(s - back - arc), s - back - arc
            g = min(1.0, hang / 0.3) ** 0.8; amp = 0.016 * g
            fold = amp * sum(a * math.sin(xf * TAU * f + ph) for f, ph, a in fr)
            edge = math.sin(math.pi * xf) ** 0.25
            y += (-abs(fold) if y < yb else abs(fold) * 0.6) * edge
            x *= 1.0 - 0.05 * g * (1 - edge)
            z += 0.012 * g * math.sin(math.pi * xf) * (hang / max(front, back)) ** 2 * (1 if y < yb else 0.6)
            row.append(bm.verts.new((x, y, z)))
        V.append(row)
    for j in range(nv):
        for i in range(nu):
            f = bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
            for l, (a, b_) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uvl].uv = (a / nu * w, b_ / nv * Ltot)
    o = obj_from_bm(name, bm, m_towel()); sd = o.modifiers.new('t', 'SOLIDIFY'); sd.thickness = 0.006; sd.offset = 0.0
    sb = o.modifiers.new('s', 'SUBSURF'); sb.levels = 1; sb.render_levels = 2; finish(o)
    for pl in o.data.polygons: pl.use_smooth = True
    return o

def m_lattice():
    """brass openwork box sides: rows of round holes (alpha masked) in an aged-brass sheet"""
    m = bpy.data.materials.get('Baths brass lattice')
    if m: return m
    m, nt, p = _new('Baths brass lattice'); L = nt.links.new; ob = _N(nt, 'TexCoord').outputs['Object']; x, y, z = _sepv(nt, ob)
    geo = _N(nt, 'NewGeometry'); nx, ny, nz = _sepv(nt, geo.outputs['Normal'])
    a_ = _fmix(nt, _math(nt, 'GREATER_THAN', _math(nt, 'ABSOLUTE', nx), 0.5), x, y)
    pitch = 0.012; uu = _math(nt, 'DIVIDE', a_, pitch); vv = _math(nt, 'DIVIDE', z, pitch)
    du = _math(nt, 'SUBTRACT', _math(nt, 'FRACT', uu), 0.5); dv = _math(nt, 'SUBTRACT', _math(nt, 'FRACT', vv), 0.5)
    r = _math(nt, 'SQRT', _math(nt, 'ADD', _math(nt, 'MULTIPLY', du, du), _math(nt, 'MULTIPLY', dv, dv)))
    hole = _math(nt, 'SMOOTHSTEP', 0.30, 0.27, r)
    rim = _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.25, 0.42, r), 1.0)
    p.inputs['Metallic'].default_value = 1.0; p.inputs['Base Color'].default_value = (*col('#b08a4a'), 1); p.inputs['Roughness'].default_value = 0.35
    L(_math(nt, 'SUBTRACT', 1.0, hole), p.inputs['Alpha']); L(_bump(nt, rim, 0.5, 0.001), p.inputs['Normal'])
    try: m.blend_method = 'HASHED'
    except Exception: pass
    return m

def make_lattice_box(name, w=0.13, d=0.09, h=0.07):
    """small brass openwork box (4367d24c): perforated sides, solid brass rim and lid band, closed bottom"""
    br = m_brass(); lat = m_lattice(); parts = []
    for (sx, sy, sw, sd_) in ((0, -d / 2 + 0.001, w, 0.002), (0, d / 2 - 0.001, w, 0.002), (-w / 2 + 0.001, 0, 0.002, d), (w / 2 - 0.001, 0, 0.002, d)):
        parts.append(box(name + ' side', (sw, sd_, h - 0.02), (sx, sy, 0.006 + (h - 0.02) / 2), lat))
    parts.append(box(name + ' bottom', (w, d, 0.006), (0, 0, 0.003), br, bevel=0.0015))
    for zz in (0.006 + (h - 0.02) + 0.007,):
        parts.append(box(name + ' rim', (w + 0.004, d + 0.004, 0.014), (0, 0, zz), br, bevel=0.002))
    parts.append(box(name + ' lid', (w - 0.004, d - 0.004, 0.004), (0, 0, h - 0.002), br, bevel=0.0012))
    parts.append(cyl(name + ' knob', 0.008, 0.008, (0, 0, h + 0.004), br, segments=20, bevel=0.002))
    return _root(name, parts, (w, d, h))

def make_towel_shelf(name, seed=1, items=True):
    """aged-brass two-tier wall shelf with towel bar (4367d24c). Wall piece: origin on the wall at the height of the towel bar, wall at y=0.
    Overall 0.60 w x 0.23 d x 0.56 h above the bar; the towel hangs 0.48 below the bar. Styling kept to 3 pieces + the towel:
    glass jar of water with a trailing pothos (upper), soap pump and a brass openwork box (lower)."""
    rng = random.Random(seed); br = m_brass(); g = m_clear_glass('Baths shelf glass', '#e9f1ec', 0.03); parts = []; yb = -0.12; rt = 0.0085
    parts.append(_tube(name + ' bar', _bend((-0.30, -0.005, 0), (-0.30, yb, 0), (0.0, yb, 0), r=0.03, n=6)[:-1] + _bend((0.0, yb, 0), (0.30, yb, 0), (0.30, -0.005, 0), r=0.03, n=6)[1:], rt, br, seg=14))
    for sx in (-0.30, 0.30): parts.append(cyl(name + ' rose', 0.024, 0.01, (sx, -0.005, 0), br, segments=28, axis='Y', bevel=0.003))
    for s in (-1, 1):
        x0, x1, zt = s * 0.255, s * 0.15, 0.50
        pts = [(x0, yb, 0.0), (x0, yb, zt)] + _arc(((x0 + x1) / 2, zt), abs(x0 - x1) / 2, 0 if s > 0 else math.pi, math.pi if s > 0 else 0, n=10, y=yb)[1:] + [(x1, yb, 0.43)]
        parts.append(_tube(name + ' frame', pts, rt, br, seg=14))
    for zs in (0.17, 0.42):
        w, d, t = 0.49, 0.215, 0.014
        for (sx, sy, sw, sd_) in ((0, -0.006 - 0.004, w, 0.008), (0, -0.006 - d + 0.004, w, 0.008), (-w / 2 + 0.004, -0.006 - d / 2, 0.008, d), (w / 2 - 0.004, -0.006 - d / 2, 0.008, d)):
            parts.append(box(name + ' tray', (sw, sd_, t), (sx, sy, zs - t / 2), br, bevel=0.002))
        parts.append(box(name + ' glass shelf', (w - 0.016, d - 0.016, 0.006), (0, -0.006 - d / 2, zs - 0.003), g, bevel=0.0015))
        for s in (-1, 1): parts.append(_tube(name + ' bracket', [(s * 0.244, -0.006 - d / 2, zs - t / 2), (s * 0.255, yb, zs - t / 2)], 0.004, br, seg=8))
    parts.append(_towel_drape(name + ' towel', 0.30, rt, yb, seed=seed))
    if items:
        jx = 0.09; jy = -0.10; jz = 0.42
        jar = _rev(name + ' jar', [(0.0, 0.0), (0.052, 0.0), (0.057, 0.006), (0.058, 0.12), (0.05, 0.142), (0.036, 0.152), (0.036, 0.17), (0.032, 0.17), (0.032, 0.152), (0.046, 0.14), (0.053, 0.12), (0.052, 0.009), (0.0, 0.006)], m_clear_glass(), 48)
        jar.location = (jx, jy, jz); parts.append(jar)
        parts.append(_rev(name + ' jar collar', [(0.0335, 0.0), (0.039, 0.0), (0.039, 0.016), (0.0335, 0.016)], br, 48)); parts[-1].location = (jx, jy, jz + 0.155)
        wtr = _rev(name + ' water', [(0.0, 0.0), (0.0505, 0.0), (0.0515, 0.11), (0.0, 0.11)], m_water(), 40); wtr.location = (jx, jy, jz + 0.011); parts.append(wtr)
        parts.append(_pothos(name + ' pothos', (jx, jy, jz + 0.168), rng, edge_y=-0.006 - 0.215, edge_z=jz))
        parts.append(_rev(name + ' soap', [(0.0, 0.0), (0.03, 0.0), (0.032, 0.006), (0.032, 0.12), (0.026, 0.13), (0.012, 0.135), (0.012, 0.15), (0.0, 0.15)], mat('Baths soap bottle', '#f5f3ee', 0.3, Coat_Weight=0.4), 32))
        parts[-1].location = (-0.15, -0.1, 0.17)
        parts.append(_rev(name + ' pump collar', [(0.0, 0.0), (0.014, 0.0), (0.014, 0.012), (0.0, 0.012)], br, 24)); parts[-1].location = (-0.15, -0.1, 0.32)
        parts.append(_tube(name + ' pump', [(-0.15, -0.1, 0.33), (-0.15, -0.1, 0.355), (-0.15, -0.128, 0.355)], 0.006, br, seg=10))
        bx_ = make_lattice_box(name + ' lattice box'); bx_.location = (0.03, -0.105, 0.17); parts.append(bx_)
    return _root(name, parts, (0.62, 0.23, 1.05))

# ------------------------------------------------------------------------------------------------ vanities
def make_float_vanity(name, W, D, top, body, kind='drawers', top_t=0.03, z_top=0.86, body_h=0.38, metal=None):
    """wall-hung vanity (wall at y=0). kind: 'drawers' (two drawer fronts with pulls), 'fluted' (reeded timber doors), 'slab' (plain)"""
    parts = []; zb = z_top - top_t - body_h; metal = metal or m_brass()
    parts.append(box(name + ' top', (W, D, top_t), (0, -D / 2, z_top - top_t / 2), top, bevel=0.004))
    parts.append(box(name + ' carcass', (W - 0.01, D - 0.03, body_h), (0, -(D - 0.03) / 2 - 0.005, zb + body_h / 2), body, bevel=0.003))
    if kind == 'drawers':
        for i in range(2):
            h_ = body_h / 2 - 0.004; zc = zb + body_h * (0.25 + 0.5 * i)
            parts.append(box(name + ' drawer', (W - 0.016, 0.02, h_), (0, -D + 0.02, zc), body, bevel=0.004))
            parts.append(box(name + ' pull', (0.14, 0.012, 0.012), (0, -D + 0.004, zc + h_ / 2 - 0.02), metal, bevel=0.003))
    elif kind == 'fluted':
        n = int(W / 0.022)
        for i in range(n):
            x = -W / 2 + 0.011 + i * (W - 0.022) / (n - 1)
            parts.append(cyl(name + ' reed', 0.0115, body_h - 0.01, (x, -D + 0.02, zb + body_h / 2), body, segments=10))
        parts.append(box(name + ' front back', (W - 0.012, 0.012, body_h - 0.01), (0, -D + 0.028, zb + body_h / 2), body))
        for sx in (-1, 1): parts.append(cyl(name + ' knob', 0.012, 0.02, (sx * 0.03, -D + 0.002, zb + body_h * 0.75), metal, segments=20, axis='Y', bevel=0.003))
    return _root(name, parts, (W, D, z_top))

def make_powder_vanity(name, W=1.0, D=0.46, bx=-0.12):
    """floating cream-marble block with an integrated trough basin, wall spout, timber plinth below with LED under-glow (c2b3657d)"""
    mar = m_slab('Baths cream marble', 'cream'); parts = []; zt = 0.86; th = 0.17
    blk = box(name + ' marble block', (W, D, th), (0, -D / 2, zt - th / 2), mar, bevel=0.006)
    cut = box(name + ' basin cut', (0.46, 0.28, 0.2), (W * bx, -D / 2 - 0.02, zt - 0.11 + 0.1 + 0.01), mar, bevel=0.03, segments=4)
    md = blk.modifiers.new('basin', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cut; md.solver = 'EXACT'
    bpy.context.view_layer.update(); finish(blk); bpy.data.objects.remove(cut)
    for pl in blk.data.polygons: pl.use_smooth = True
    try: blk.data.set_sharp_from_angle(angle=math.radians(35))
    except Exception: pass
    parts.append(blk)
    parts.append(cyl(name + ' waste', 0.022, 0.003, (W * bx, -D / 2 - 0.02, zt - 0.1 + 0.0015), m_brass(), segments=24))
    parts.append(make_led_strip(name + ' under glow', (-W / 2 + 0.03, -D + 0.04, zt - th - 0.003), (W / 2 - 0.03, -D + 0.04, zt - th - 0.003), strength=18.0))
    # walnut plinth / low floating shelf, glowing underneath
    pw, pd, ph, pz = W + 0.05, 0.40, 0.09, 0.07
    parts.append(box(name + ' plinth', (pw, pd, ph), (0.02, -pd / 2, pz + ph / 2), m_wood('walnut'), bevel=0.006))
    parts.append(make_led_strip(name + ' plinth glow', (-pw / 2 + 0.05, -pd + 0.03, pz - 0.003), (pw / 2 - 0.01, -pd + 0.03, pz - 0.003), strength=10.0))
    # seagrass basket with rolled towels on the plinth
    kx = (W / 2 - 0.2) if W * bx < 0 else (-W / 2 + 0.2); bz = pz + ph
    parts.append(_rev(name + ' basket', [(0.0, 0.0), (0.11, 0.0), (0.125, 0.02), (0.13, 0.1), (0.12, 0.1), (0.115, 0.02), (0.0, 0.012)], decor._m_seagrass(), 48)); parts[-1].scale = (1.35, 1.0, 1.0); parts[-1].location = (kx, -0.2, bz)
    for i, dx in enumerate((-0.07, 0.0, 0.07)):
        parts.append(cyl(name + ' rolled towel', 0.038, 0.24, (kx + dx, -0.2, bz + 0.05 + (0.012 if i == 1 else 0)), m_towel(), segments=32, axis='Y', bevel=0.012))
    sp = make_wall_spout(name + ' spout', m_brass(), L=0.2, z=zt + 0.13); sp.location = (W * bx, 0, 0); parts.append(sp)
    return _root(name, parts, (W, D, zt))

# ------------------------------------------------------------------------------------------------ claddings
def wall_panel(name, rect, side, a0, a1, z0, z1, m, t=0.02, holes=(), bevel=0.004):
    """flat cladding on a wall between a0..a1 (along-wall world coord) and z0..z1, split around rectangular holes [(a, b, z_lo, z_hi)]"""
    xs = sorted({a0, a1, *[max(a0, min(a1, h[0])) for h in holes], *[max(a0, min(a1, h[1])) for h in holes]})
    zs = sorted({z0, z1, *[max(z0, min(z1, h[2])) for h in holes], *[max(z0, min(z1, h[3])) for h in holes]})
    objs = []
    for (xa, xb) in zip(xs, xs[1:]):
        for (za, zb) in zip(zs, zs[1:]):
            if xb - xa < 1e-4 or zb - za < 1e-4: continue
            xm, zm = (xa + xb) / 2, (za + zb) / 2
            if any(h[0] <= xm <= h[1] and h[2] <= zm <= h[3] for h in holes): continue
            c = _wp(rect, side, xm, zm, t / 2); o, u, n = _frame(rect, side)
            size = (xb - xa, t, zb - za) if side in 'NS' else (t, xb - xa, zb - za)
            objs.append(box(f'{name} {len(objs)}', size, tuple(c), m, bevel=bevel))
    if not objs: return None
    if len(objs) == 1: return objs[0]
    return decor._join(name, objs)

def cove_skirting(name, rect, side, a0, a1, m, h=0.12, d=0.045, base=0.006, holes=()):
    """rounded plaster cove skirting (a9d5aa74): a convex quarter-round bulge h high and d deep, run along a wall from a0 to a1, split at holes [(a, b)]"""
    prof = [(0.0, h)] + [(d * math.sin(t), h * math.cos(t)) for t in [math.pi / 2 * i / 10 for i in range(1, 11)]] + [(0.0, 0.0)]
    prof = [(dd + base, zz) for dd, zz in prof]
    cuts = sorted([a0, a1] + [q for hh in holes for q in hh]); spans = []
    x = a0
    for ha, hb in sorted(holes):
        if ha > x: spans.append((x, min(ha, a1)))
        x = max(x, hb)
    if x < a1: spans.append((x, a1))
    objs = []
    for (sa, sb) in spans:
        if sb - sa < 0.02: continue
        bm = bmesh.new(); r0 = [bm.verts.new(tuple(_wp(rect, side, sa, zz, dd))) for dd, zz in prof]; r1 = [bm.verts.new(tuple(_wp(rect, side, sb, zz, dd))) for dd, zz in prof]
        n = len(prof)
        for i in range(n): bm.faces.new((r0[i], r0[(i + 1) % n], r1[(i + 1) % n], r1[i]))
        bm.faces.new(r0[::-1]); bm.faces.new(r1); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        o = obj_from_bm(f'{name} {len(objs)}', bm, m)
        for pl in o.data.polygons: pl.use_smooth = True
        try: o.data.set_sharp_from_angle(angle=math.radians(40))
        except Exception: pass
        objs.append(o)
    if not objs: return None
    return objs[0] if len(objs) == 1 else decor._join(name, objs)

def relief_panel(name, rect, side, a0, a1, z0, z1, img, m, base_t=0.006, depth=0.007, res=0.01, holes=()):
    """displaced plaster relief on a wall (grid with ~1 cm cells, displaced by the height image, bump from the same image for fine detail)"""
    nu, nv = max(2, int((a1 - a0) / res)), max(2, int((z1 - z0) / res)); o_, u_, n_ = _frame(rect, side)
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); V = []
    for j in range(nv + 1):
        z = z0 + (z1 - z0) * j / nv; V.append([bm.verts.new(tuple(_wp(rect, side, a0 + (a1 - a0) * i / nu, z, base_t))) for i in range(nu + 1)])
    flip = (u_.cross(Vector((0, 0, 1)))).dot(n_) < 0
    for j in range(nv):
        for i in range(nu):
            am = a0 + (a1 - a0) * (i + 0.5) / nu; zm = z0 + (z1 - z0) * (j + 0.5) / nv
            if any(h[0] <= am <= h[1] and h[2] <= zm <= h[3] for h in holes): continue
            q = (V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]); idx = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            if flip: q = q[::-1]; idx = idx[::-1]
            f = bm.faces.new(q)
            for l, (a, b) in zip(f.loops, idx): l[uvl].uv = (a / nu, b / nv)
    o = obj_from_bm(name, bm, m)
    tex = bpy.data.textures.new(name + ' height', 'IMAGE'); tex.image = bpy.data.images.load(img, check_existing=True); tex.extension = 'EXTEND'
    md = o.modifiers.new('relief', 'DISPLACE'); md.texture = tex; md.texture_coords = 'UV'; md.strength = depth; md.mid_level = 0.0; md.direction = 'NORMAL'
    finish(o)
    for pl in o.data.polygons: pl.use_smooth = True
    # back skin so the panel is a closed slab from the wall plane
    return o

def m_relief(name, img):
    m = bpy.data.materials.get(name)
    if m: return m
    m, nt, p = _new(name); L = nt.links.new; uv = _N(nt, 'TexCoord').outputs['UV']; t = _N(nt, 'TexImage'); t.image = bpy.data.images.load(img, check_existing=True)
    t.image.colorspace_settings.name = 'Non-Color'; t.extension = 'EXTEND'; L(uv, t.inputs['Vector']); h = _N(nt, 'RGBToBW'); L(t.outputs['Color'], h.inputs[0]); hv = h.outputs[0]
    vec = _wpos(nt); cl = _noise(nt, vec, 3.0, 5.0, 0.6, 0.3); base = col('#cdb89b')
    c = _ramp(nt, cl, [(0.25, tuple(v * 0.92 for v in base)), (0.5, base), (0.8, tuple(min(1, v * 1.05) for v in base))])
    c = _mixc(nt, _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.3, 0.9, hv), 0.12), c, col('#dccbb0'))
    ao = _N(nt, 'AmbientOcclusion', Distance=0.012); ao.samples = 8; L(c, ao.inputs['Color'])
    c = _mixc(nt, 0.55, c, ao.outputs['Color'], 'MULTIPLY') if False else _mixc(nt, _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', 1.0, ao.outputs['AO']), 0.6), c, tuple(v * 0.55 for v in base))
    L(c, p.inputs['Base Color']); L(_math(nt, 'MULTIPLY_ADD', cl, 0.08, 0.86, clamp=True), p.inputs['Roughness']); p.inputs['Specular IOR Level'].default_value = 0.3
    L(_bump(nt, hv, 0.45, 0.004, _bump(nt, _noise(nt, vec, 160.0, 3.0), 0.18, 0.0004)), p.inputs['Normal']); return m

def m_mosaic(name, imgs):
    m = bpy.data.materials.get(name)
    if m: return m
    pc, ph, pg = imgs; m, nt, p = _new(name); L = nt.links.new; uv = _N(nt, 'TexCoord').outputs['UV']
    def tex(path, cs):
        t = _N(nt, 'TexImage'); t.image = bpy.data.images.load(path, check_existing=True); t.image.colorspace_settings.name = cs; t.extension = 'EXTEND'; L(uv, t.inputs['Vector']); return t.outputs['Color']
    c = tex(pc, 'sRGB'); hh = tex(ph, 'Non-Color'); gg = tex(pg, 'Non-Color')
    gb = _N(nt, 'RGBToBW'); L(gg, gb.inputs[0]); hb = _N(nt, 'RGBToBW'); L(hh, hb.inputs[0])
    L(c, p.inputs['Base Color']); L(gb.outputs[0], p.inputs['Metallic'])
    L(_fmix(nt, gb.outputs[0], _fmix(nt, hb.outputs[0], 0.85, 0.18), 0.25), p.inputs['Roughness'])
    L(_bump(nt, hb.outputs[0], 0.8, 0.002, _bump(nt, _noise(nt, _wpos(nt), 180.0, 2.0), 0.25, 0.0004)), p.inputs['Normal']); return m

def uv_panel(name, rect, side, a0, a1, z0, z1, m, d=0.0):
    """flat UV-mapped (0..1) quad on the wall, offset d into the room"""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); o_, u_, n_ = _frame(rect, side)
    vs = [bm.verts.new(tuple(_wp(rect, side, a, z, d))) for a, z in ((a0, z0), (a1, z0), (a1, z1), (a0, z1))]; uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    if (u_.cross(Vector((0, 0, 1)))).dot(n_) < 0: vs = vs[::-1]; uvs = uvs[::-1]
    f = bm.faces.new(vs)
    for l, uv in zip(f.loops, uvs): l[uvl].uv = uv
    return obj_from_bm(name, bm, m)

# ================================================================================================ scene surgery
def _wall_slot(room_mat_names, new):
    w = bpy.data.objects.get('Walls'); n = 0
    if not w: return 0
    for i, m in enumerate(w.data.materials):
        if m and m.name in room_mat_names: w.data.materials[i] = new; n += 1
    return n
def _floor(room, new):
    f = bpy.data.objects.get('Floor ' + room)
    if f:
        for i in range(len(f.data.materials)): f.data.materials[i] = new
    return f
def _clear_room(room, rect, keep=()):
    """delete the room's old furniture roots (and their plan lamp lights)"""
    x0, y0, x1, y1 = rect; gone = []
    for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith(room + ' – ')]:
        if any(k in o.name for k in keep): continue
        for q in reversed(family(o)): gone.append(q.name); bpy.data.objects.remove(q)
    for o in [o for o in bpy.data.objects if o.type == 'LIGHT' and o.parent is None and o.name.startswith('Lamp ')]:
        p = o.matrix_world.translation
        if x0 - 0.15 < p.x < x1 + 0.15 and y0 - 0.15 < p.y < y1 + 0.15 and p.z < 2.6: gone.append(o.name); bpy.data.objects.remove(o)
    return gone

class _Room:
    def __init__(s, name, rect):
        s.name, s.rect, s.roots = name, rect, []; s.col = _coll(name)
    def add(s, root):
        _link(root, s.col); s.roots.append(root); return root
    def check(s):
        x0, y0, x1, y1 = s.rect; bad = []
        for r in s.roots:
            fam = [o for o in family(r) if o.type == 'MESH']
            if not fam: continue
            lo, hi = bounds(fam)
            if lo.x < x0 - 0.005 or lo.y < y0 - 0.005 or hi.x > x1 + 0.005 or hi.y > y1 + 0.005 or lo.z < -0.003 or hi.z > H + 0.003:
                bad.append((r.name, tuple(round(v, 3) for v in (*lo, *hi))))
        for b in bad: LOG('  !! outside room:', *b)
        return bad

# ================================================================================================ rooms
def powder(R, walls):
    room = 'Powder Room'; rect = R[room]; x0, y0, x1, y1 = rect; gone = _clear_room(room, rect); r = _Room(room, rect)
    wn, we = x1 - x0, y1 - y0; zc = 2.74
    # one continuous palm panorama around the room (N x0->x1, E y1->y0, S x1->x0, W y0->y1); big ravenalas behind the WC and beside the mirror
    global PALM_PERIM
    PALM_PERIM = (0.3, wn + 0.55, wn + we + 0.45, wn + we + wn - 0.05, wn + we + wn + 0.5, wn + we + wn + 1.25)
    mural = m_pano_wall('Baths palm panorama', palm_mural_image(2 * (wn + we), zc - 0.08), rect, 0.08, zc - 0.08)
    _wall_slot(('Wallpaper powder_palm', 'Plaster Paint Powder Room'), mural)
    _floor(room, m_tiles('Baths cream marble floor', 'cream', 0.6, 0.6, joint=0.0018, grout='#d8ccb8', rough=0.22, vary=0.04, coat=0.2))
    olive = m_paint('Baths olive paint', '#5f6648', 0.55)
    for side in 'NSWE':
        a0, a1 = (x0, x1) if side in 'NS' else (y0, y1); holes = [(a, b, s, hd) for a, b, s, hd in _openings(rect, side, walls)]
        sk = wall_panel(f'{room} – skirting {side}', rect, side, a0, a1, 0.0, 0.08, olive, t=0.012, holes=holes, bevel=0.003)
        if sk: r.add(_root(f'{room} – skirting {side} root', [sk]))
    # floating marble vanity on the north wall (basin towards the east end), round brass mirror over the basin, glass pendants west of the mirror
    W = 1.0; vx = -4.36; bxo = 0.15
    v = make_powder_vanity(f'{room} – marble vanity', W, 0.46, bx=bxo); _put(v, rect, 'N', vx); r.add(v)
    mx_ = vx + W * bxo
    mi = decor.make_mirror(f'{room} – round brass mirror', 0.36, 'brass_round'); _put(mi, rect, 'N', mx_, z=1.62); r.add(mi)
    va = decor.make_vase(f'{room} – olive branches', 0.16, 'ceramic', '#d9cfbf', stems='eucalyptus'); _put(va, rect, 'N', vx - 0.36, z=0.86, off=0.2); r.add(va)
    for i, (dx, drop) in enumerate(((-0.47, 2.74 - 1.66), (-0.36, 2.74 - 1.8))):
        pd = make_glass_pendant(f'{room} – glass pendant {i}', drop, m_brass()); pd.location = (mx_ + dx, y1 - 0.2 - 0.07 * i, zc); r.add(pd)
    # wall-hung WC on the west wall (plumbing stays on that wall), brass flush plate, bidet spray, brass bin, roll holder
    wy = 3.95; wc = make_wc(f'{room} – wall-hung WC', 'hung', plate=m_brass()); _put(wc, rect, 'W', wy); r.add(wc)
    bd = make_bidet_spray(f'{room} – bidet spray', m_brass()); _put(bd, rect, 'W', wy + 0.36); r.add(bd)
    bn = make_brass_bin(f'{room} – brass bin'); bn.location = (x0 + 0.17, y0 + 0.36, 0); r.add(bn)
    rh = make_roll_holder(f'{room} – roll holder', m_brass()); _put(rh, rect, 'W', y0 + 0.45, z=0.72); r.add(rh)
    # towel shelf on the east wall north of the door (out of the hero view, beside the vanity)
    sh = make_towel_shelf(f'{room} – brass towel shelf', seed=11); _put(sh, rect, 'E', 4.33, z=0.98); r.add(sh)
    # dropped mural ceiling (canopy crop of the mural) with a perimeter cove of light
    m_in = 0.07
    canopy = m_plan_image('Baths palm canopy', palm_canopy_image(wn - 2 * m_in, we - 2 * m_in), (x0 + m_in, y0 + m_in, x1 - m_in, y1 - m_in))
    cz = box(f'{room} – mural ceiling', (wn - 2 * m_in, we - 2 * m_in, 0.04), ((x0 + x1) / 2, (y0 + y1) / 2, zc + 0.02), canopy, bevel=0.004)
    hang = [cyl(f'{room} – ceiling hanger', 0.006, H - zc - 0.04, (xx, yy, (H + zc + 0.04) / 2), m_black(), segments=8) for xx in (x0 + 0.4, x1 - 0.4) for yy in (y0 + 0.4, y1 - 0.4)]
    leds = []
    for (a, b) in (((x0 + m_in + 0.02, y0 + m_in + 0.03), (x1 - m_in - 0.02, y0 + m_in + 0.03)), ((x0 + m_in + 0.02, y1 - m_in - 0.03), (x1 - m_in - 0.02, y1 - m_in - 0.03)),
                   ((x0 + m_in + 0.03, y0 + m_in + 0.02), (x0 + m_in + 0.03, y1 - m_in - 0.02)), ((x1 - m_in - 0.03, y0 + m_in + 0.02), (x1 - m_in - 0.03, y1 - m_in - 0.02))):
        leds.append(make_led_strip(f'{room} – cove LED', (*a, zc + 0.042), (*b, zc + 0.042), w=0.014, strength=70.0))
    r.add(_root(f'{room} – cove ceiling', [cz] + hang + leds))
    for i, (xx, yy) in enumerate(((mx_, y1 - 0.45), (x0 + 0.55, (y0 + y1) / 2 - 0.1))):
        r.add(make_downlight(f'{room} – downlight {i}', xx, yy, energy=28.0, spot=60, trim=m_brass(), z=zc))
    LOG(room, 'cleared', len(gone)); r.check()
    return {'powder': ((x1 - 0.05, y0 + 0.2, 1.45), (x0 + 0.25, y1 - 0.3, 1.1))}

def master_bath(R, walls):
    room = 'Master Bathroom'; rect = R[room]; x0, y0, x1, y1 = rect; gone = _clear_room(room, rect); r = _Room(room, rect)
    verde = m_tiles('Baths verde marble', 'verde', 0.6, 1.2, joint=0.0015, grout='#24362a', rough=0.12, vary=0.05, coat=0.25)
    verde_f = m_tiles('Baths verde marble honed', 'verde', 0.6, 0.6, joint=0.0018, grout='#24362a', rough=0.35, vary=0.05, coat=0.0)
    _wall_slot(('Plaster Paint Master Bathroom',), verde); _floor(room, verde_f)
    bronze = m_bronze(); wal = m_wood('walnut'); slab = m_slab('Baths verde slab', 'verde')
    # walnut floating vanity on the west wall, verde top, travertine vessel, bronze wall spout, bronze mirror
    vy = -6.08; W = 1.1
    v = make_float_vanity(f'{room} – walnut vanity', W, 0.52, slab, wal, kind='slab', top_t=0.04, z_top=0.86, body_h=0.36, metal=bronze); _put(v, rect, 'W', vy); r.add(v)
    for i, dx in enumerate((-W / 6, W / 6)):
        g = box(f'{room} – vanity groove', (0.004, 0.004, 0.33), (0, 0, 0), mat('Baths shadow', '#0a0908', 0.9)); g.location = (x0 + 0.495 + 0.0015, vy + dx, 0.86 - 0.04 - 0.18); r.add(_root(f'{room} – vanity groove root {i}', [g]))
    ve = make_vessel(f'{room} – stone vessel', 'stone', 0.2, h=0.15); _put(ve, rect, 'W', vy - 0.12, z=0.86, off=0.27); r.add(ve)
    sp = make_wall_spout(f'{room} – bronze spout', bronze, L=0.24, z=1.13); _put(sp, rect, 'W', vy - 0.12); r.add(sp)
    mi = make_rect_mirror(f'{room} – bronze mirror', 0.62, 0.9, bronze); _put(mi, rect, 'W', vy - 0.12, z=1.68); r.add(mi)
    li = _light(f'{room} – mirror wash', 'AREA', (x0 + 0.06, vy - 0.12, 2.2), 45.0, aim=(x0 + 0.06, vy - 0.12, 0.0), size=0.1, sx=0.7, sy=0.05, spread=60)
    li.data.size = 0.7; r.add(_root(f'{room} – mirror wash root', [li]))
    # wall-hung WC on the north wall + bidet spray
    wx = -6.55; wc = make_wc(f'{room} – wall-hung WC', 'hung', plate=bronze); _put(wc, rect, 'N', wx); r.add(wc)
    bd = make_bidet_spray(f'{room} – bidet spray', bronze); _put(bd, rect, 'N', wx + 0.36); r.add(bd)
    # mosaic band across the whole north wall from 1.25 m to the ceiling, two panels split by a green-marble pilaster, washed from an LED on the ledge
    pz0, pz1 = 1.25, H; px_ = -6.0; pil = 0.12
    pans = [(x0 + 0.002, px_ - pil / 2, 5), (px_ + pil / 2, x1 - 0.002, 9)]; objs = []
    for i, (a0, a1, sd) in enumerate(pans):
        objs.append(uv_panel(f'{room} – mosaic art {i}', rect, 'N', a0, a1, pz0, pz1, m_mosaic(f'Baths mosaic art {i}', mosaic_images(a1 - a0, pz1 - pz0, seed=sd)), d=0.012))
        objs.append(wall_panel(f'{room} – mosaic bed {i}', rect, 'N', a0, a1, pz0, pz1, mat('Baths mosaic bed', '#3a332b', 0.8), t=0.0115, bevel=0.0))
    objs.append(wall_panel(f'{room} – mosaic pilaster', rect, 'N', px_ - pil / 2, px_ + pil / 2, pz0 - 0.03, pz1, slab, t=0.03, bevel=0.003))
    objs.append(box(f'{room} – mosaic ledge', (x1 - x0 - 0.004, 0.10, 0.03), ((x0 + x1) / 2, y1 - 0.05, pz0 - 0.015), slab, bevel=0.004))
    for i, (a0, a1, sd) in enumerate(pans):
        objs.append(make_led_strip(f'{room} – mosaic LED {i}', (a0 + 0.02, y1 - 0.028, pz0 + 0.002), (a1 - 0.02, y1 - 0.028, pz0 + 0.002), w=0.012, strength=30.0))
        objs.append(_light(f'{room} – mosaic wash {i}', 'AREA', ((a0 + a1) / 2, y1 - 0.06, pz0 + 0.01), 16.0 * (a1 - a0), aim=((a0 + a1) / 2, y1 - 0.0, 3.0), size=0.05, sx=a1 - a0 - 0.06, sy=0.03, spread=40))
    r.add(_root(f'{room} – mosaic panel', objs))
    # walk-in shower along the south wall behind glass: rain head centred in the screened bay, linear drain under it, bench at the east end
    sx0 = -6.95; sy1 = -6.78
    g1 = make_glass_screen(f'{room} – shower screen', 0.95, 2.0, bronze); g1.location = (sx0, sy1, 0); r.add(g1)
    g2 = make_glass_screen(f'{room} – shower return', sy1 - y0, 2.0, bronze); g2.location = (sx0, y0, 0); g2.rotation_euler = (0, 0, math.pi / 2); r.add(g2)
    ss = make_shower_set(f'{room} – rain shower', bronze, head_h=2.15, reach=0.45, head_r=0.15); _put(ss, rect, 'S', -6.50); r.add(ss)
    dr = box(f'{room} – linear drain', (0.9, 0.05, 0.004), (-6.45, y0 + 0.08, 0.002), bronze, bevel=0.001); r.add(_root(f'{room} – drain root', [dr]))
    bench = box(f'{room} – shower bench', (0.42, 0.9, 0.04), (x1 - 0.21, y0 + 0.55, 0.46), slab, bevel=0.005); r.add(_root(f'{room} – bench root', [bench]))
    sh = make_towel_shelf(f'{room} – brass towel shelf', seed=7); _put(sh, rect, 'W', y0 + 0.5, z=0.98); r.add(sh)
    for i, (xx, yy, e) in enumerate(((x0 + 0.55, vy - 0.1, 48.0), (wx, y1 - 0.75, 14.0), (-6.5, y0 + 0.45, 36.0))):
        r.add(make_downlight(f'{room} – downlight {i}', xx, yy, energy=e, spot=60, trim=bronze))
    LOG(room, 'cleared', len(gone)); r.check()
    return {'master_bath': ((x1 - 0.3, y0 + 0.3, 1.5), (x0 + 0.4, y1 - 0.4, 1.35))}

def _door_ajar(prefix, deg):
    """swing an existing door leaf (and its handle) about its hinge axis to `deg` degrees open from closed"""
    lf = bpy.data.objects.get(prefix + ' leaf'); hg = bpy.data.objects.get(prefix + ' hinge 1')
    if not lf or not hg: return False
    piv = hg.matrix_world.translation.copy(); piv.z = 0.0; cur = lf.matrix_world.to_euler().z
    dz = math.radians(deg) * (1 if cur >= 0 else -1) - cur
    M = Matrix.Translation(piv) @ Matrix.Rotation(dz, 4, 'Z') @ Matrix.Translation(-piv)
    for o in (lf, bpy.data.objects.get(prefix + ' handle')):
        if o: o.matrix_world = M @ o.matrix_world
    return True

def bath1(R, walls):
    room = 'Bathroom 1'; rect = R[room]; x0, y0, x1, y1 = rect; gone = _clear_room(room, rect); r = _Room(room, rect)
    sand = m_plaster('Baths sand plaster', '#cdb89b'); _wall_slot(('Plaster Paint Bathroom 1',), sand)
    _floor(room, m_triangles('Baths black white triangles', 0.16)); blk = m_black()
    shx = x1 - 0.82          # shower zone east of this line
    _door_ajar('Door Bath 1 – Bed 1', 15.0)
    # carved relief: north (WC) wall, west wall (around the vent) and south wall (around the door), dense displaced mesh
    wwin = [(a, b, s, hd) for a, b, s, hd in _openings(rect, 'W', walls) if s > 0.5]
    sdoor = [(a - 0.005, b + 0.005, -1.0, hd + 0.01) for a, b, s, hd in _openings(rect, 'S', walls)]
    n0, n1 = x0 + 0.02, shx - 0.02
    img_n = relief_image(n1 - n0, H, seed=8, animals=('deer', 'bear'), trees=1)
    img_w = relief_image(y1 - y0 - 0.04, H, seed=3, animals=(), trees=1)
    img_s = relief_image(n1 - n0, H, seed=5, animals=(), trees=1)
    pn_ = relief_panel(f'{room} – relief north', rect, 'N', n0, n1, 0.0, H, img_n, m_relief('Baths relief north', img_n), depth=0.008, res=0.004)
    pw_ = relief_panel(f'{room} – relief west', rect, 'W', y0 + 0.02, y1 - 0.02, 0.0, H, img_w, m_relief('Baths relief west', img_w), holes=wwin, depth=0.008, res=0.005)
    ps_ = relief_panel(f'{room} – relief south', rect, 'S', n0, n1, 0.0, H, img_s, m_relief('Baths relief south', img_s), holes=sdoor, depth=0.008, res=0.005)
    cove = [cove_skirting(f'{room} – cove skirting N', rect, 'N', x0 + 0.05, shx - 0.01, sand, base=0.008), cove_skirting(f'{room} – cove skirting W', rect, 'W', y0 + 0.05, y1 - 0.05, sand, base=0.008),
            cove_skirting(f'{room} – cove skirting S', rect, 'S', x0 + 0.05, shx - 0.01, sand, base=0.008, holes=[(a, b) for a, b, _, _ in sdoor])]
    r.add(_root(f'{room} – carved relief', [pn_, pw_, ps_] + [c for c in cove if c]))
    # classic faceted pedestal WC centred on the carved north wall, black two-button plate on the relief, black bidet spray on the west wall
    wxc = x0 + 0.42; wc = make_wc(f'{room} – classic WC', 'classic', plate=blk, cer=m_ceramic_faceted()); _put(wc, rect, 'N', wxc, off=0.019); r.add(wc)
    bd = make_bidet_spray(f'{room} – bidet spray', blk, z=0.64); _put(bd, rect, 'W', y1 - 0.2, off=0.014); r.add(bd)
    rh = make_roll_holder(f'{room} – roll holder', blk); _put(rh, rect, 'W', y1 - 0.52, z=0.7, off=0.014); r.add(rh)
    brush = _rev(f'{room} – brush holder body', [(0.0, 0.0), (0.05, 0.0), (0.052, 0.01), (0.045, 0.03), (0.045, 0.3), (0.05, 0.31), (0.05, 0.33), (0.0, 0.33)], blk, 32)
    brush_h = cyl(f'{room} – brush handle', 0.008, 0.14, (0, 0, 0.4), blk, segments=12); brush_k = cyl(f'{room} – brush knob', 0.016, 0.03, (0, 0, 0.48), blk, segments=16, bevel=0.006)
    br_ = _root(f'{room} – brush holder', [brush, brush_h, brush_k]); br_.location = (wxc + 0.3, y1 - 0.13, 0); r.add(br_)
    # black steel washstand with a Carrara top, white vessel, black wall spout, black arched mirror, black globe sconce to its east
    vx = -6.72; W = 0.60; D = 0.46; zt = 0.86
    parts = [box(f'{room} – washstand top', (W, D, 0.03), (0, -D / 2, zt - 0.015), m_slab('Baths carrara', 'carrara'), bevel=0.004)]
    for sx in (-1, 1):
        for sy in (-0.03, -D + 0.03): parts.append(box(f'{room} – washstand leg', (0.025, 0.025, zt - 0.03), (sx * (W / 2 - 0.03), sy, (zt - 0.03) / 2), blk, bevel=0.003))
        parts.append(box(f'{room} – washstand rail', (0.02, D - 0.06, 0.02), (sx * (W / 2 - 0.03), -D / 2, 0.2), blk, bevel=0.003))
    parts.append(box(f'{room} – washstand shelf', (W - 0.04, D - 0.04, 0.02), (0, -D / 2, 0.2), m_wood('walnut'), bevel=0.004))
    for i, dx in enumerate((-0.1, 0.0, 0.1)): parts.append(cyl(f'{room} – rolled towel', 0.04, 0.3, (dx, -D / 2, 0.25), m_towel(), segments=32, axis='Y', bevel=0.012))
    ws = _root(f'{room} – washstand', parts); _put(ws, rect, 'N', vx, off=0.016); r.add(ws)
    ve = make_vessel(f'{room} – white vessel', 'oval', 0.18, h=0.13); _put(ve, rect, 'N', vx, z=zt, off=0.26); r.add(ve)
    sp = make_wall_spout(f'{room} – black spout', blk, L=0.25, z=zt + 0.25); _put(sp, rect, 'N', vx, off=0.016); r.add(sp)
    mi = decor.make_mirror(f'{room} – arched mirror', 0.25, 'arched'); _put(mi, rect, 'N', vx, z=1.62, off=0.016)
    for o in family(mi):
        if o.type == 'MESH':
            for i, m_ in enumerate(o.data.materials):
                if m_ and 'wood' in m_.name.lower(): o.data.materials[i] = blk
    r.add(mi)
    sc = make_globe_sconce(f'{room} – black sconce', blk); _put(sc, rect, 'N', vx + 0.36, z=1.66, off=0.016); r.add(sc)
    # shower in the east end: black-framed glass, black rain set
    g = make_glass_screen(f'{room} – shower screen', 0.85, 2.0, blk); g.location = (shx, y1, 0); g.rotation_euler = (0, 0, -math.pi / 2); r.add(g)
    ss = make_shower_set(f'{room} – rain shower', blk, head_h=2.15, reach=0.4, head_r=0.13, square=True); _put(ss, rect, 'E', (y0 + y1) / 2); r.add(ss)
    dr = box(f'{room} – linear drain', (0.05, 1.0, 0.004), (x1 - 0.08, (y0 + y1) / 2, 0.002), blk, bevel=0.001); r.add(_root(f'{room} – drain root', [dr]))
    sh = make_towel_shelf(f'{room} – brass towel shelf', seed=3); _put(sh, rect, 'S', -6.66, z=0.98, off=0.014); r.add(sh)
    # grazing light on the relief (narrow spots close to the walls) + two dimmed downlights
    for i, (a, b) in enumerate((((wxc, y1 - 0.14, H - 0.04), (wxc, y1 - 0.0, 0.6)), ((x0 + 0.85, y1 - 0.14, H - 0.04), (x0 + 0.85, y1 - 0.0, 0.8)),
                                ((x0 + 0.14, (y0 + y1) / 2 + 0.2, H - 0.04), (x0 + 0.0, (y0 + y1) / 2 + 0.2, 0.8)), ((-6.66, y0 + 0.14, H - 0.04), (-6.66, y0, 0.8)))):
        r.add(_root(f'{room} – relief graze {i}', [_light(f'{room} – relief graze {i}', 'SPOT', a, 32.0, aim=b, size=0.015, spot=50, blend=0.6)]))
    for i, (xx, yy, e) in enumerate((((x0 + shx) / 2, (y0 + y1) / 2 - 0.15, 16.0), ((shx + x1) / 2, (y0 + y1) / 2, 24.0))):
        r.add(make_downlight(f'{room} – downlight {i}', xx, yy, energy=e, spot=65, trim=blk))
    LOG(room, 'cleared', len(gone)); r.check()
    return {'bath1': ((-6.36, 3.56, 1.4), (-7.45, 4.62, 0.85))}

def beige_bath(R, walls, room, key, layout):
    rect = R[room]; x0, y0, x1, y1 = rect; gone = _clear_room(room, rect); r = _Room(room, rect)
    wall_t = m_tiles('Baths beige stone wall', 'beige', 0.6, 0.6, joint=0.002, grout='#c4b49a', rough=0.38, vary=0.05)
    floor_t = m_tiles('Baths beige stone floor', 'beige', 0.6, 0.6, joint=0.0025, grout='#a89878', rough=0.45, vary=0.07)
    _wall_slot((f'Plaster Paint {room}',), wall_t); _floor(room, floor_t); br = m_brass(); teak = m_wood('teak')
    L_ = layout
    # brick accent wall in the shower, grazed by a ceiling-edge LED wall-washer
    bs = L_['brick']; holes = [(a, b, s, hd) for a, b, s, hd in _openings(rect, bs[0], walls)]
    bw = wall_panel(f'{room} – brick accent', rect, bs[0], bs[1], bs[2], 0.0, H, m_brick(), t=0.02, holes=holes, bevel=0.003)
    pa, pb = _wp(rect, bs[0], bs[1] + 0.04, H - 0.012, 0.05), _wp(rect, bs[0], bs[2] - 0.04, H - 0.012, 0.05)
    strip = make_led_strip(f'{room} – wall washer LED', tuple(pa), tuple(pb), w=0.014, strength=15.0)
    wash = _light(f'{room} – wall washer', 'AREA', tuple((pa + pb) / 2 - Vector((0, 0, 0.01))), 22.0 * (bs[2] - bs[1]), aim=tuple(_wp(rect, bs[0], (bs[1] + bs[2]) / 2, 0.0, 0.25)), size=0.03, sx=bs[2] - bs[1] - 0.1, sy=0.03, spread=50)
    if bs[0] in 'WE': wash.data.size, wash.data.size_y = 0.03, bs[2] - bs[1] - 0.1
    r.add(_root(f'{room} – brick accent wall', [bw, strip, wash]))
    # vanity, mirror, sconces
    vs, vt = L_['vanity']; W = 0.8
    body = mat('Baths warm white lacquer', '#efe9de', 0.45, Coat_Weight=0.2) if L_['style'] == 'drawers' else teak
    v = make_float_vanity(f'{room} – floating vanity', W, 0.47, teak, body, kind=L_['style'], top_t=0.035, z_top=0.84, body_h=0.36, metal=br); _put(v, rect, vs, vt); r.add(v)
    ve = make_vessel(f'{room} – oval vessel', 'oval', 0.22, ry=0.17, h=0.13); _put(ve, rect, vs, vt, z=0.84, off=0.25); r.add(ve)
    mx = make_deck_mixer(f'{room} – brass mixer', br, h=0.3, reach=0.15); _put(mx, rect, vs, vt, z=0.84, off=0.05); r.add(mx)
    mi = make_round_timber_mirror(f'{room} – round timber mirror', 0.29, teak); _put(mi, rect, vs, vt, z=1.58); r.add(mi)
    for i, dx in enumerate((-0.4, 0.4)):
        sc = make_globe_sconce(f'{room} – sconce {i}', br, r=0.07); _put(sc, rect, vs, vt + dx * (1 if vs in 'NW' else -1), z=1.56); r.add(sc)
    mt = make_jute_mat(f'{room} – jute mat', 0.34); mt.location = L_['mat']; r.add(mt)
    # WC + bidet spray
    ws, wt = L_['wc']; wc = make_wc(f'{room} – wall-hung WC', 'hung', plate=br); _put(wc, rect, ws, wt); r.add(wc)
    bd = make_bidet_spray(f'{room} – bidet spray', br); _put(bd, rect, *L_['bidet']); r.add(bd)
    rh = make_roll_holder(f'{room} – roll holder', br); _put(rh, rect, *L_['roll'], z=0.7); r.add(rh)
    # shower: glass screen, brass rain set, drain
    (gx, gy, grot, gw) = L_['glass']; g = make_glass_screen(f'{room} – shower screen', gw, 2.0, br); g.location = (gx, gy, 0); g.rotation_euler = (0, 0, grot); r.add(g)
    ss_side, ss_t = L_['shower']; ss = make_shower_set(f'{room} – rain shower', br, head_h=2.15, reach=0.38, head_r=0.13, square=True); _put(ss, rect, ss_side, ss_t, off=0.02 if ss_side == bs[0] else 0.0); r.add(ss)
    sh = make_towel_shelf(f'{room} – brass towel shelf', seed=L_['seed']); _put(sh, rect, *L_['shelf'], z=0.98); r.add(sh)
    for i, (xx, yy, e) in enumerate(L_['downs']): r.add(make_downlight(f'{room} – downlight {i}', xx, yy, energy=e * 2.2, spot=70))
    LOG(room, 'cleared', len(gone)); r.check()
    return {key: L_['cam']}

def maid(R, walls):
    room = "Maid's Bathroom"; rect = R[room]; x0, y0, x1, y1 = rect; r = _Room(room, rect)
    f = C.pbr('Baths terracotta floor', 'terracotta_floor_tiles', tile=1.2)
    for n in f.node_tree.nodes:
        if n.type == 'TEX_COORD': n.object = _origin()
    _floor(room, f); blk = m_black(); cer = m_ceramic(); k = 0
    swap = {'steel': blk, 'ceramic': cer, 'Fabric white': cer, 'water': m_water()}
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith(room + ' – '):
            for i, m_ in enumerate(o.data.materials):
                if m_ and m_.name in swap: o.data.materials[i] = swap[m_.name]; k += 1
    wc = next((o for o in bpy.data.objects if o.name.startswith(room + ' – WC')), None)
    if wc:
        lo, hi = bounds([q for q in family(wc) if q.type == 'MESH'])
        bd = make_bidet_spray(f'{room} – bidet spray', blk); _put(bd, rect, 'N', min(x1 - 0.12, hi.x + 0.12)); r.add(bd)
    sh = make_towel_shelf(f'{room} – brass towel shelf', seed=5); _put(sh, rect, 'S', x0 + 0.40, z=0.98); r.add(sh)
    LOG(room, 'tidied: terracotta floor, chrome -> black, ceramic -> glazed white, slots', k); r.check()
    return {'maid_bath': ((x1 - 0.15, y0 + 0.12, 1.5), (x0 + 0.45, y1 - 0.2, 0.9))}

def apply(log=print):
    """restyle every bathroom (see module doc). Returns camera suggestions {name: ((cam xyz), (look-at xyz))}.
    Also raises Cycles transparent / transmission bounce limits (never lowers them) so stacked glass (jar + water + shelf, screens) renders clear."""
    global LOG
    LOG = log
    sc = bpy.context.scene
    try:
        sc.cycles.transparent_max_bounces = max(sc.cycles.transparent_max_bounces, 32); sc.cycles.transmission_bounces = max(sc.cycles.transmission_bounces, 16)
        sc.cycles.max_bounces = max(sc.cycles.max_bounces, 16)
    except Exception: pass
    R, walls = _rooms(); cams = {}
    cams.update(powder(R, walls))
    cams.update(master_bath(R, walls))
    cams.update(bath1(R, walls))
    x0, y0, x1, y1 = R['Bathroom 2']
    cams.update(beige_bath(R, walls, 'Bathroom 2', 'bath2', dict(
        style='drawers', brick=('E', y0, y1), vanity=('N', -6.66), mat=(-6.66, -1.2, 0.0), wc=('N', -7.47), bidet=('W', -0.62 - 0.3), roll=('W', -0.62),
        glass=(-6.2, y1, -math.pi / 2, 0.86), shower=('E', -0.95), shelf=('S', -6.62), seed=9,
        downs=((-6.9, -1.15, 14.0), (-5.82, -1.15, 14.0)), cam=((-7.80, -1.86, 1.4), (-5.9, -0.55, 0.9)))))
    x0, y0, x1, y1 = R['Bathroom 3']
    cams.update(beige_bath(R, walls, 'Bathroom 3', 'bath3', dict(
        style='fluted', brick=('S', x0, x1), vanity=('W', 2.05), mat=(5.37, 2.05, 0.0), wc=('W', 1.16), bidet=('W', 1.50), roll=('W', 0.72),
        glass=(x0, 0.62, 0.0, 0.86), shower=('S', 5.36), shelf=('E', 1.25), seed=13,
        downs=((5.36, 1.65, 14.0), (5.36, 0.30, 14.0)), cam=((5.62, 2.95, 1.45), (5.0, -0.2, 0.9)))))
    cams.update(maid(R, walls))
    bpy.context.view_layer.update()
    return cams
