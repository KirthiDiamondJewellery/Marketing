"""v9 MAIN kitchen redo (client, Dec 25: colour, layout, wasted space, blank wall, clutter on the wall facing the living room).

    import v9_kitchen as KN; KN.apply()                                  # works on whatever blend is open, idempotent
    python3.13 mods/v9_kitchen.py <in.blend> [--nosave | <out.blend>]

Follows SPEC.md (kitchen2) with the owner's override of Dec 25: NO wood-coloured kitchen.  All joinery is hand-painted eggshell; veined marble, ivory plaster, aged brass.
  shell    kitchen arch rebuilt to the drawing (opening x -2.769..0.181), wall stubs and arch skirting resized to it
  north    base units only (sink under the window, 0.90 hob), one plaster hood, a plaster band that hides the duct, one tile field
  east     3.5 m floor-to-ceiling bank: breakfast cupboard, ovens, panelled fridge, corner larder
  island   1.36 x 1.05 with waterfall ends, painted reeded back, 2 stools; west: 0.30 deep wall-coloured cabinet
Never touched: Walls, Floor, Ceilings, window opening + glass, wet kitchen, dining, any shared material.
Colourway C, deep olive (owner's choice, Dec 25): bank, north units and island olive, west cabinet wall-coloured, ivory zellige, rust stools.
Every finish keeps its own slot in COLOUR (bank, north, island, west, plinth, plinth_island, tile, grout, stool), so any one can be swapped alone.
Other modules (v9_wetkitchen) reuse the finishes with  M = KN.shared_materials(way)  -> bank, plinth, shadow, marble, tile, grout, brass, plaster, fireclay, interior.
It returns the materials already in the blend and only builds missing ones, so call it after apply().  Paint and tile read a 'tone' colour attribute (Bat writes it; missing = tone 0).
"""
import bpy, bmesh, math, os, sys, json, random, hashlib
import numpy as np
from mathutils import Vector, Matrix
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)
for _d in (os.path.join(os.path.dirname(_HERE), 'tools'),):
    if os.path.isdir(_d) and _d not in sys.path: sys.path.append(_d)
import common as C
from common import col, new_root, adopt, smooth, finish
import kitchen as K
import v7_kitchen as V7
import v7_main_kitchen as MK
_T, _RZ, _RX, _RY = K._T, K._RZ, K._RX, K._RY

PFX = 'v9_kitchen '
COLL = 'v9_kitchen'
LOGF = os.path.join(_HERE, 'v9_kitchen.json')
WX0, WX1, WY1, YS = -3.469, 0.781, 7.627, 4.128                 # room faces (YS = kitchen face of the arch wall)
CZ = 2.903                                                       # plaster ceiling underside (re-measured at run time)
A0, A1, SPRING, RISE = -2.769, 0.181, 1.85, 0.70                 # arch opening per drawing
G = 0.003                                                        # gap between fronts
XB = 0.191                                                       # bank door face
YN = 7.007                                                       # north door face
Z0, ZJ1, ZJ2, ZT = 0.10, 0.90, 2.30, 2.84                        # bank joints
W0, W1 = 0.88, 0.92                                              # worktop
IX0, IX1, IY0, IY1 = -2.229, -0.869, 4.870, 5.920                # island top
XW = -3.169                                                      # west cabinet door face
STOOLS = [(-1.869, 4.95), (-1.229, 4.95)]
PEND = [(-1.869, 5.395), (-1.229, 5.395)]
SPOTS = [((-2.217, 6.55), (-2.217, 7.25, W1), 34.0), ((-0.615, 6.55), (-0.615, 7.62, 1.45), 26.0), ((-2.70, 6.10), (-1.60, 6.30, 0.0), 48.0),
         ((-2.70, 4.90), (-3.10, 4.90, 0.9), 26.0), ((-0.80, 6.00), (0.19, 6.10, 0.95), 68.0), ((-0.80, 4.75), (0.19, 4.70, 0.95), 60.0)]      # the last two wash the bank: 1 m off it, so no scallop at the lockers
_IVT = ('#D6C8AE', '#E9DFCC', '#F3ECDD')                          # ivory zellige, darkest to lightest tile
COLOUR = {'C': dict(bank='#4A4F35', north='#4A4F35', island='#4A4F35', west='#EFE6D8', plinth='#2E3122', plinth_island='#2E3122', shadow='#1E2016', shadow_island='#1E2016', tile=_IVT, grout='#CFC6B4', stool='#91502C')}
AISLE = 9.0                                                       # strip under the north worktop nosing, W
NSTRIP, NTILT = 6.5, 58.0                                         # drawer-side strip of the island: W, tilt away from the fronts
PAINT = {'#4A4F35': '#3E472C'}                                    # design colour -> shader base: under 2700 K lamps and the renders' own white balance (3000 K kitchen, 3500 K dining) the plain hex drifts to khaki
LOG = {}; PARTS = []
def log(*a): print('v9_kitchen:', *a, flush=True)
def _alive(o):
    try: o.name; return True
    except ReferenceError: return False

# ================================================================================================ materials
def _N(nt, kind, **kw):
    n = nt.nodes.new('ShaderNode' + kind)
    for k, v in kw.items():
        if k.startswith('_'): setattr(n, k[1:], v)
        else: n.inputs[k.replace('_', ' ')].default_value = v
    return n
def _m(name):
    m = bpy.data.materials.get(PFX + name)
    if not m: return K._new(PFX + name)
    nt = m.node_tree; nt.nodes.clear(); p = nt.nodes.new('ShaderNodeBsdfPrincipled'); o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(p.outputs[0], o.inputs['Surface'])    # rebuilt in place: other modules may use it
    return m, nt, p
def _ma(nt, op, a, b=None, c=None, clamp=False):
    n = nt.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
    for i, v in enumerate((a, b, c)):
        if v is None: continue
        if hasattr(v, 'links'): nt.links.new(v, n.inputs[i])
        else: n.inputs[i].default_value = v
    return n.outputs[0]
def _mix(nt, f, a, b, mode='MIX'):
    n = nt.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode
    for i, v in ((0, f), (6, a), (7, b)):
        if hasattr(v, 'links'): nt.links.new(v, n.inputs[i])
        else: n.inputs[i].default_value = v if i == 0 else (*v, 1)
    return n.outputs[2]
def _step(nt, v, lo, hi, a=0.0, b=1.0):
    r = nt.nodes.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'
    for i, q in enumerate((lo, hi, a, b)): r.inputs[i + 1].default_value = q
    nt.links.new(v, r.inputs[0]); return r.outputs[0]
def _tone(nt):
    at = _N(nt, 'Attribute', _attribute_name='tone'); s = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(at.outputs['Color'], s.inputs[0]); return s.outputs[0], s.outputs[1]

def _paint(name, hexc, rough=0.5, var=0.03):
    """hand-brushed paint (eggshell, the olive dead flat): faint tone shift from door to door, patchy sheen, brush drag along the piece (UV V runs along the grain)"""
    m, nt, p = _m(name); c = col(PAINT.get(hexc, hexc)); vec = K._obj_coords(nt); tn, tn2 = _tone(nt); uv = _N(nt, 'UVMap', _uv_map='UVMap')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 0.045, 1.0); nt.links.new(uv.outputs[0], mp.inputs['Vector']); drag = K._noise(nt, mp.outputs[0], 210.0, 3.0, 0.55)
    n = K._noise(nt, vec, 2.2, 4.0); v = _ma(nt, 'ADD', _step(nt, n, 0.3, 0.7, 0.975, 1.02), _ma(nt, 'MULTIPLY', _ma(nt, 'SUBTRACT', tn, 0.5), 2 * var))
    v = _ma(nt, 'ADD', v, _step(nt, drag, 0.3, 0.7, -0.35 * var, 0.35 * var))
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Color'].default_value = (*c, 1); nt.links.new(v, hs.inputs['Value']); nt.links.new(hs.outputs[0], p.inputs['Base Color'])
    p.inputs['Specular IOR Level'].default_value = 0.0 if hexc in PAINT else 0.26                            # the olive is dead flat: seen along the bank from the dining room, any sheen lays the lamps' amber over the green and it reads khaki
    r = _ma(nt, 'ADD', K._maprange(nt, K._noise(nt, vec, 5.5, 5.0, 0.6), rough - 0.04, rough + 0.06, 0.3, 0.7), K._maprange(nt, drag, -0.03, 0.03, 0.3, 0.7))
    nt.links.new(_ma(nt, 'ADD', r, _ma(nt, 'MULTIPLY', _ma(nt, 'SUBTRACT', tn2, 0.5), 0.04)), p.inputs['Roughness'])
    K._bump(nt, p, _ma(nt, 'ADD', drag, _ma(nt, 'MULTIPLY', K._noise(nt, vec, 34.0, 2.0), 0.8)), 0.12, 0.0006); return m

def _plain(name, hexc, rough, metal=0.0, **kw):
    m, nt, p = _m(name); p.inputs['Base Color'].default_value = (*col(hexc), 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    for k, v in kw.items(): p.inputs[k.replace('_', ' ')].default_value = v
    return m

QUIET = ((-0.615, 7.33, 0.50, 0.44), (-2.217, 7.29, 0.33, 0.44), (-5.91, 5.11, 0.40, 0.34))                        # hob, sink, wet-kitchen sink: x, y, half sizes kept free of the strong veins
def _marble():
    """honed Calacatta look: warm ivory ground, few broad greige veins on the diagonal with a feathered edge, thinner companions, faint hairlines.
    Solid (3D): every family is a set of planes tilted against x, y AND z, so a vein crosses tops, edges and waterfalls at a slant and never runs along an arris"""
    m, nt, p = _m('calacatta marble'); L = nt.links.new; vec = K._obj_coords(nt)
    def noise(sc, seed, det=2.0, ro=0.5):
        o = nt.nodes.new('ShaderNodeVectorMath'); o.operation = 'ADD'; L(vec, o.inputs[0]); o.inputs[1].default_value = (seed, -seed * 0.7, seed * 0.4); return K._noise(nt, o.outputs[0], sc, det, ro)
    def vein(d, period, wander, wsc, seed, off):
        """distance in metres to the nearest of a family of parallel wandering planes"""
        o = nt.nodes.new('ShaderNodeVectorMath'); o.operation = 'DOT_PRODUCT'; L(vec, o.inputs[0]); o.inputs[1].default_value = Vector(d).normalized()
        t = _ma(nt, 'MULTIPLY_ADD', noise(wsc, seed, 2.6, 0.40), wander, _ma(nt, 'ADD', o.outputs['Value'], off))
        return _ma(nt, 'MULTIPLY', _ma(nt, 'ABSOLUTE', _ma(nt, 'SUBTRACT', _ma(nt, 'FRACT', _ma(nt, 'DIVIDE', t, period)), 0.5)), period)
    def band(d, w, soft, op): return _ma(nt, 'MULTIPLY', _step(nt, _ma(nt, 'DIVIDE', d, w), 1 - soft, 1.0, 1.0, 0.0), op)
    sx = nt.nodes.new('ShaderNodeSeparateXYZ'); L(vec, sx.inputs[0]); q = None
    for x, y, hx, hy in QUIET:
        k = _ma(nt, 'MAXIMUM', _ma(nt, 'DIVIDE', _ma(nt, 'ABSOLUTE', _ma(nt, 'SUBTRACT', sx.outputs[0], x)), hx), _ma(nt, 'DIVIDE', _ma(nt, 'ABSOLUTE', _ma(nt, 'SUBTRACT', sx.outputs[1], y)), hy)); k = _step(nt, k, 0.95, 1.45, 0.10, 1.0)
        q = k if q is None else _ma(nt, 'MULTIPLY', q, k)
    q = _ma(nt, 'MULTIPLY', q, _ma(nt, 'SUBTRACT', 1.0, _ma(nt, 'MULTIPLY', _ma(nt, 'MULTIPLY', _step(nt, sx.outputs[2], 0.850, 0.880), _step(nt, sx.outputs[2], 0.908, 0.9185, 1.0, 0.0)), 0.55)))      # quieter on the 40 mm worktop edge: it lies in shade, a full-strength vein there reads as a notch
    c = _mix(nt, _step(nt, noise(1.5, 3.1, 3.0), 0.35, 0.70), col('#EAE3D7'), col('#E1D9CC'))
    a = vein((0.62, 0.50, 0.60), 0.62, 0.60, 0.85, 2.0, 0.10); w = _step(nt, noise(2.2, 7.7), 0.30, 0.70, 0.010, 0.048); s = _ma(nt, 'MULTIPLY', _step(nt, noise(1.7, 13.0), 0.28, 0.56, 0.35, 1.0), q)
    c = _mix(nt, band(a, _ma(nt, 'MULTIPLY', w, 1.9), 1.0, _ma(nt, 'MULTIPLY', s, 0.45)), c, col('#C8BDAD'))         # feather
    c = _mix(nt, band(a, w, 0.85, _ma(nt, 'MULTIPLY', s, 0.78)), c, col('#A09384'))                                  # body
    c = _mix(nt, band(a, _ma(nt, 'MULTIPLY', w, 0.26), 0.9, _ma(nt, 'MULTIPLY', s, 0.42)), c, col('#7C7268'))        # core
    a = vein((0.74, 0.20, 0.64), 0.47, 0.38, 1.7, 5.3, 0.0); c = _mix(nt, band(a, _step(nt, noise(4.0, 21.0), 0.3, 0.7, 0.002, 0.009), 0.9, _ma(nt, 'MULTIPLY', _step(nt, noise(1.9, 12.0), 0.42, 0.62, 0.0, 0.62), q)), c, col('#94897D'))
    a = vein((0.34, 0.78, 0.52), 0.31, 0.34, 2.1, 9.1, 0.0); c = _mix(nt, band(a, _step(nt, noise(5.0, 27.0), 0.3, 0.7, 0.0010, 0.0035), 0.9, _step(nt, noise(2.3, 20.0), 0.48, 0.66, 0.0, 0.32)), c, col('#A0917F'))
    L(c, p.inputs['Base Color']); L(K._maprange(nt, noise(7.0, 1.0, 3.0), 0.30, 0.40, 0.3, 0.7), p.inputs['Roughness']); return m

def _plaster(name, hexc='#EFE6D8'):
    m, nt, p = _m(name); c = col(hexc); vec = K._obj_coords(nt); w = _N(nt, 'TexNoise', Scale=1.9, Detail=5.0, Roughness=0.6, Distortion=0.5); nt.links.new(vec, w.inputs['Vector'])
    nt.links.new(K._ramp(nt, w.outputs[0], [(0.28, tuple(v * 0.90 for v in c)), (0.55, c), (0.8, tuple(min(1, v * 1.03) for v in c))]), p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.9
    h = _ma(nt, 'MULTIPLY_ADD', K._noise(nt, vec, 380.0, 2.0), 0.10, _ma(nt, 'MULTIPLY', K._noise(nt, vec, 9.0, 4.0), 1.0)); K._bump(nt, p, h, 0.16, 0.004); return m

def _tile(name, stops):
    """hand-cut zellige: tone per tile, glaze pooling, wavy gloss"""
    m, nt, p = _m(name); vec = K._obj_coords(nt); tn, hu = _tone(nt); a, b, c = (col(s) for s in stops)
    base = K._ramp(nt, tn, [(0.0, a), (0.5, b), (1.0, c)]); n = K._noise(nt, vec, 26.0, 3.0, 0.55)
    nt.links.new(_mix(nt, _step(nt, n, 0.35, 0.72, 0.0, 0.22), base, tuple(v * 0.72 for v in a)), p.inputs['Base Color'])
    nt.links.new(K._maprange(nt, K._noise(nt, vec, 40.0, 2.0), 0.18, 0.32, 0.3, 0.7), p.inputs['Roughness']); p.inputs['Coat Weight'].default_value = 0.35; p.inputs['Coat Roughness'].default_value = 0.10
    K._bump(nt, p, K._noise(nt, vec, 17.0, 2.0), 0.32, 0.004); return m

def _wool(name, hexc):
    m, nt, p = _m(name); c = col(hexc); vec = K._obj_coords(nt); n = K._noise(nt, vec, 420.0, 3.0, 0.6)
    nt.links.new(K._ramp(nt, n, [(0.25, tuple(v * 0.36 for v in c)), (0.55, tuple(v * 0.60 for v in c)), (0.85, tuple(v * 0.78 for v in c))]), p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.95
    p.inputs['Sheen Weight'].default_value = 0.10; p.inputs['Sheen Roughness'].default_value = 0.5; K._bump(nt, p, n, 0.5, 0.0015); return m

def _emit(name, hexc, strength, kelvin=2700.0):
    m = _plain(name, hexc, 0.4); return MK._warm_emit(m, strength, kelvin)

def _oven():
    """black oven glass with a faint, even gloss: a plain dielectric turns into a silver mirror at the flat angle of the dining axis"""
    m = _plain('oven glass', '#110F0D', 0.5, Specular_IOR_Level=0.0); nt = m.node_tree; L = nt.links.new; out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    g = nt.nodes.new('ShaderNodeBsdfAnisotropic'); g.inputs['Roughness'].default_value = 0.22; mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.022; L(p.outputs[0], mx.inputs[1]); L(g.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs['Surface']); return m

def _opal(glow=0.85):
    """lit opal glass as the eye sees it: brightest at the lamp, dimmer to the ends and to the silhouette, so the capsule keeps its shape.  The room light comes from the lamp inside"""
    m = _emit('opal glass', '#F6ECD8', glow); nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); lw = _N(nt, 'LayerWeight', Blend=0.35); p.inputs['Roughness'].default_value = 0.28
    tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sp.inputs[0]); e = _ma(nt, 'ABSOLUTE', _ma(nt, 'SUBTRACT', sp.outputs[2], 0.45))
    nt.links.new(_ma(nt, 'MULTIPLY', _ma(nt, 'MULTIPLY', _step(nt, lw.outputs['Facing'], 0.05, 0.95, 1.0, 0.45), _step(nt, e, 0.05, 0.58, 1.0, 0.50)), glow), p.inputs['Emission Strength']); return m

def _fluted():
    """fluted glass pane: pale, half-obscuring; straight-through for shadow rays so the cabinet stays lit"""
    m, nt, p = _m('fluted glass'); p.inputs['Base Color'].default_value = (0.96, 0.97, 0.93, 1); p.inputs['Roughness'].default_value = 0.10; p.inputs['IOR'].default_value = 1.30; p.inputs['Transmission Weight'].default_value = 1.0
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); lp = nt.nodes.new('ShaderNodeLightPath'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    f = _ma(nt, 'MAXIMUM', lp.outputs['Is Shadow Ray'], lp.outputs['Is Diffuse Ray']); nt.links.new(f, mx.inputs[0]); nt.links.new(p.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface']); return m

def _runner_image():
    """flat-woven runner, 8 mm stitches: rust field, indigo stepped medallions, oatmeal outlines, indigo border"""
    name = PFX + 'runner weave'; im = bpy.data.images.get(name)
    if im: bpy.data.images.remove(im)
    sw, sh, k = 225, 88, 6; rng = np.random.default_rng(5); y, x = np.mgrid[0:sh, 0:sw]; cy = (sh - 1) / 2
    R, I, O, D = (np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]) for h in ('#A4502C', '#2C3E5C', '#D9CBB2', '#7E3820'))
    a = np.empty((sh, sw, 3)); a[:] = R; fx, fy = x, np.abs(y - cy); per = 44
    u = np.abs((fx - sw / 2) % per - per / 2); u = per / 2 - u; d = u / 0.62 + fy                               # stepped lozenges along the length
    d2 = np.round(d / 2) * 2
    for lo, hi, c in ((0, 5, O), (5, 9, D), (9, 19, I), (19, 22, O), (22, 25, D)): a[(d2 >= lo) & (d2 < hi)] = c
    v = np.abs((fx - sw / 2 + per / 2) % per - per / 2); v = per / 2 - v; e = np.round((v + (cy - 13 - fy)) / 1.0)
    a[(e < 6) & (fy < cy - 12)] = O; a[(e < 4) & (fy < cy - 12)] = I
    b = np.minimum(np.minimum(x, sw - 1 - x), np.minimum(y, sh - 1 - y))
    a[b < 12] = I; a[b < 3] = D; a[(b >= 3) & (b < 4)] = O; a[(b >= 11) & (b < 13)] = O
    s = (x + y) % 8; a[(b >= 6) & (b < 9) & (s < 4)] = R; a[(b == 7) & (s < 2)] = O
    a *= (1 + rng.normal(0, 0.035, (sh, sw, 1))) * (1 + rng.normal(0, 0.03, (1, sw, 1)))                         # abrash
    a = np.kron(a, np.ones((k, k, 1))); yy, xx = np.mgrid[0:sh * k, 0:sw * k]; a *= (0.90 + 0.10 * np.sin(np.pi * ((yy % k) + 0.5) / k) * (0.6 + 0.4 * np.sin(np.pi * ((xx + (yy // k % 2) * 3) % k + 0.5) / k)))[..., None]
    a = np.clip(a, 0, 1); im = bpy.data.images.new(name, sw * k, sh * k); buf = np.ones((sh * k, sw * k, 4), np.float32); buf[..., :3] = a; im.pixels.foreach_set(buf.ravel()); im.update(); im.pack(); return im

BUILD = {'bank': lambda c: _paint('bank finish', c['bank']), 'north': lambda c: _paint('north finish', c['north']), 'island': lambda c: _paint('island finish', c['island']),
         'west': lambda c: _paint('west cabinet finish', c['west'], 0.6, 0.012), 'interior': lambda c: _paint('painted ivory interior', '#EAE0CE', 0.55, 0.01),
         'plinth': lambda c: _plain('plinth', c['plinth'], 0.7), 'plinth_island': lambda c: _plain('island plinth', c['plinth_island'], 0.7),
         'shadow': lambda c: _plain('carcass shadow', c['shadow'], 0.85), 'shadow_island': lambda c: _plain('island carcass shadow', c['shadow_island'], 0.85), 'shadow_west': lambda c: _plain('west carcass shadow', '#6A5F51', 0.85),
         'marble': lambda c: _marble(), 'plaster': lambda c: _plaster('lime plaster'), 'tile': lambda c: _tile('zellige', c['tile']), 'grout': lambda c: _plain('grout', c['grout'], 0.95),
         'brass': lambda c: _brass(), 'fireclay': lambda c: _plain('ivory fireclay', '#F1EADC', 0.16, Coat_Weight=0.5, Coat_Roughness=0.08), 'stool': lambda c: _wool('stool wool', c['stool'])}
NAMES = {'bank': 'bank finish', 'north': 'north finish', 'island': 'island finish', 'west': 'west cabinet finish', 'interior': 'painted ivory interior', 'plinth': 'plinth', 'plinth_island': 'island plinth', 'shadow': 'carcass shadow',
         'shadow_island': 'island carcass shadow', 'shadow_west': 'west carcass shadow', 'marble': 'calacatta marble', 'plaster': 'lime plaster', 'tile': 'zellige', 'grout': 'grout', 'brass': 'aged brass', 'fireclay': 'ivory fireclay', 'stool': 'stool wool'}
def shared_materials(way=None):
    """the kitchen finishes for other modules: whatever apply() left in the blend, missing ones are built for the same colourway"""
    way = (way or bpy.context.scene.get('v9_kitchen_applied') or os.environ.get('KIT_COLOUR', 'C')).upper()
    return {k: bpy.data.materials.get(PFX + NAMES[k]) or f(COLOUR[way]) for k, f in BUILD.items()}

def _brass():
    """antique brass #C0A066: darker, matter patina in patches, brighter where hands polish it; base set yellower than the hex, the lamps add the red"""
    m, nt, p = _m('aged brass'); vec = K._obj_coords(nt); tn, _ = _tone(nt); p.inputs['Metallic'].default_value = 0.92
    n = _ma(nt, 'ADD', K._noise(nt, vec, 16.0, 4.0, 0.55), _ma(nt, 'MULTIPLY', _ma(nt, 'SUBTRACT', tn, 0.5), 0.16))
    nt.links.new(K._ramp(nt, n, [(0.28, col('#9A925A')), (0.55, col('#BAB06E')), (0.82, col('#CDC584'))]), p.inputs['Base Color'])
    nt.links.new(K._maprange(nt, n, 0.42, 0.25, 0.3, 0.7), p.inputs['Roughness']); return m

def materials(way):
    c = COLOUR[way]; M = {k: f(c) for k, f in BUILD.items()}
    M['wall'] = bpy.data.materials.get('Plaster Paint Kitchen') or M['plaster']; M['steel'] = M['brass']
    M['teak'] = bpy.data.materials['V7 old teak']                                                               # the flat's skirting timber (shared, only assigned): the one wood left here besides the floor
    M['oven'] = _oven(); M['hob'] = _plain('hob enamel', '#1B1A19', 0.28)
    M['iron'] = C.add_bump(_plain('cast iron', '#1C1A19', 0.62), 600.0, 0.25, 0.0006); M['stool_frame'] = C.add_bump(_plain('stool blackened iron', '#23201D', 0.45, 0.6), 500.0, 0.08, 0.0004)
    M['filter'] = _plain('hood filter', '#2B2723', 0.55); M['duct'] = _plain('galvanised duct (concealed)', '#8D8F8E', 0.5, 0.8)
    M['opal'] = _opal(); M['lens'] = _emit('spot lens', '#FFF4E0', 8.0); M['led'] = _emit('LED diffuser 2700K', '#FFF1DC', 5.0)
    M['fluted'] = _fluted(); M['frame_black'] = C.add_bump(_plain('window steel black', '#1F1D1A', 0.5), 500.0, 0.06, 0.0004)
    M['ivory'] = _plain('ivory stoneware', '#EBE2D0', 0.35, Coat_Weight=0.25, Coat_Roughness=0.15)
    m, nt, p = _m('speckled stoneware'); vec = K._obj_coords(nt); c2 = col('#CDBFA6')
    b = K._ramp(nt, K._noise(nt, vec, 7.0, 4.0), [(0.3, tuple(v * 0.75 for v in c2)), (0.7, c2)]); nt.links.new(_mix(nt, _step(nt, K._noise(nt, vec, 330.0, 1.0), 0.66, 0.72, 0.0, 0.5), b, col('#6E5A44')), p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.55; M['stone'] = m
    M['stone_dark'] = _plain('brown stoneware', '#8C7C64', 0.42, Coat_Weight=0.2, Coat_Roughness=0.2); M['rust'] = _plain('muted rust glaze', '#8F4F33', 0.38, Coat_Weight=0.25, Coat_Roughness=0.18)
    m, nt, p = _m('terracotta'); vec = K._obj_coords(nt); c2 = col('#9C5C38'); nt.links.new(K._ramp(nt, K._noise(nt, vec, 14.0, 5.0), [(0.3, tuple(v * 0.75 for v in c2)), (0.7, c2)]), p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.85; K._bump(nt, p, K._noise(nt, vec, 240.0, 3.0), 0.25, 0.001); M['terracotta'] = m
    M['lime'] = K.peel_material(PFX + 'lime fruit', '#7C9130', '#98A440', 0.42, 0.25, 900.0); M['leaf'] = _plain('olive leaf', '#66734A', 0.5); M['leaf2'] = _plain('olive leaf pale', '#8A9470', 0.6); M['twig'] = _plain('olive twig', '#6B5842', 0.8)
    m, nt, p = _m('runner'); tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = _runner_image(); uv = _N(nt, 'UVMap', _uv_map='UVMap'); nt.links.new(uv.outputs[0], tx.inputs[0]); nt.links.new(tx.outputs[0], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.95; bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(tx.outputs[0], bw.inputs[0]); K._bump(nt, p, bw.outputs[0], 0.25, 0.002); M['runner'] = m
    return M

# ================================================================================================ batching
class Bat(K._Batch):
    """per key one mesh; every part gets its own UVs (V along the grain, metres), a random UV offset and a tone.  The part register feeds the checks"""
    def __init__(s, group): s.parts = {}; s.group = group; s.rng = random.Random('v9' + group)
    def add(s, key, bm, M=None, g=None, name='', kind='mesh', bevel=None, tone=None):
        d = s.parts.get(key)
        if d is None:
            t = bmesh.new(); d = s.parts[key] = (t, t.loops.layers.uv.new('UVMap'), t.loops.layers.float_color.new('tone'))
        t, uvl, tl = d; bm.normal_update(); r = s.rng; ou, ov = r.uniform(0, 7), r.uniform(0, 7); tc = (r.random() if tone is None else tone, r.random(), 0, 1)
        dims = [max(v.co[i] for v in bm.verts) - min(v.co[i] for v in bm.verts) for i in range(3)]
        ga = 'xyz'.index(g) if g else dims.index(max(dims)); W = M or Matrix.Identity(4); flip = W.to_3x3().determinant() < 0
        vm = {v: t.verts.new(W @ v.co) for v in bm.verts}
        for f in bm.faces:
            vs = [vm[v] for v in f.verts]
            try: nf = t.faces.new(vs)
            except ValueError: continue
            a = max(range(3), key=lambda i: abs(f.normal[i])); rest = [i for i in range(3) if i != a]
            vi = ga if ga in rest else rest[1]; ui = rest[0] if rest[1] == vi else rest[1]
            for lp, v in zip(nf.loops, f.verts): lp[uvl].uv = (v.co[ui] + ou, v.co[vi] + ov); lp[tl] = tc
            if flip: nf.normal_flip()
        ps = list(vm.values()); lo = [min(v.co[i] for v in ps) for i in range(3)]; hi = [max(v.co[i] for v in ps) for i in range(3)]
        ax = W.to_3x3() @ Vector([1.0 if i == ga else 0.0 for i in range(3)]); wa = max(range(3), key=lambda i: abs(ax[i]))
        PARTS.append(dict(group=s.group, key=key, name=name, kind=kind, lo=lo, hi=hi, grain=wa if g else None, bevel=bevel)); bm.free()
    def box(s, key, x0, x1, y0, y1, z0, z1, g=None, M=None, bevel=0.002, name='', tone=None):
        b = min(bevel, 0.45 * min(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)))
        s.add(key, K._box(x0, x1, y0, y1, z0, z1, bevel=b), M, g, name, 'box', b, tone)
    def flush(s, root, M, angle=40):
        objs = []
        for key, (bm, _, _) in s.parts.items():
            bm.normal_update(); o = C.obj_from_bm(f'{PFX}{s.group}.{key}', bm, M[key]); smooth(o, angle)
            md = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); md.mode = 'FACE_AREA'; md.weight = 100; md.keep_sharp = True; finish(o); adopt(root, o); objs.append(o)
        s.parts = {}; return objs

def bar(B, F, x, y, z, L, horiz, r=0.006):
    """brass bar pull, 30 mm total projection"""
    d = Vector((L / 2, 0, 0)) if horiz else Vector((0, 0, L / 2)); c = Vector((x, y, z)); K._bar_handle(B, F, c - d, c + d, (0, -1, 0), r=r, standoff=0.024, inset=min(0.03, L * 0.15), key='brass')

def front(B, key, F, x0, x1, z0, z1, pull=None, yf=0.0, fr=0.060, name='', glass=False, t=0.020, slab=False):
    """slim shaker front in frame F (face on local y = yf looking -Y): 2 stiles, 2 rails, recessed panel, each its own painted piece.
    pull: ('h', len) | ('v', side -1/+1, zc, len) | ('nt',) | ('nb',) finger notch in the top / bottom rail"""
    a, b, c, d = x0 + G / 2, x1 - G / 2, z0 + G / 2, z1 - G / 2; f = min(fr, (b - a) * 0.28, (d - c) * 0.30); tone = B.rng.random()
    tn = lambda: min(1, max(0, tone + B.rng.uniform(-0.18, 0.18)))
    if slab: B.box(key, a, b, yf, yf + t, c, d, 'z', F, name=name + ' slab', tone=tone)
    else:
        for u, v in ((a, a + f), (b - f, b)): B.box(key, u, v, yf, yf + t, c, d, 'z', F, name=name + ' stile', tone=tn())
        for k, (u, v) in enumerate(((c, c + f), (d - f, d))):
            notch = pull and ((pull[0] == 'nb' and k == 0) or (pull[0] == 'nt' and k == 1))
            if notch:                                                                                            # routed finger pull: 110 x 16 mm scoop in the rail edge
                m_, w, h = (a + b) / 2, 0.055, 0.016; e, s_ = (u, 1) if k == 0 else (v, -1); o = v if k == 0 else u
                pts, _ = K._fillet([(a + f, e), (m_ - w, e), (m_ - w + 0.006, e + s_ * h), (m_ + w - 0.006, e + s_ * h), (m_ + w, e), (b - f, e), (b - f, o), (a + f, o)], [0, 0.004, 0.008, 0.008, 0.004, 0, 0, 0], n=3)
                bm = K._prism(pts, 0, t, top_r=0.002, seg=2); bm.transform(_T(0, yf + t, 0) @ _RX(90)); B.add(key, bm, F, 'x', name + ' rail', 'rail', 0.002, tn())
            else: B.box(key, a + f, b - f, yf, yf + t, u, v, 'x', F, name=name + ' rail', tone=tn())
        if glass:
            n = max(8, round((b - a - 2 * f) / 0.012)); gx0, gx1 = a + f - 0.004, b - f + 0.004; bm = bmesh.new(); top = []                                     # reeded pane, 12 mm flutes
            for i in range(n * 4 + 1):
                x = gx0 + (gx1 - gx0) * i / (n * 4); y = yf + 0.008 + 0.0022 * abs(math.sin(math.pi * i / 4)) * -1; top.append((x, y))
            pr = [(bm.verts.new((x, y, c + f - 0.004)), bm.verts.new((x, y, d - f + 0.004))) for x, y in top]
            for (p0, p1), (q0, q1) in zip(pr, pr[1:]): bm.faces.new((p0, q0, q1, p1))
            bk = [bm.verts.new(q) for q in ((gx0, yf + 0.012, c + f - 0.004), (gx1, yf + 0.012, c + f - 0.004), (gx1, yf + 0.012, d - f + 0.004), (gx0, yf + 0.012, d - f + 0.004))]; bm.faces.new(bk[::-1])
            B.add('fluted', bm, F, None, name + ' pane')
        else:
            wide = (b - a - 2 * f) > 1.3 * (d - c - 2 * f)
            B.box(key, a + f - 0.004, b - f + 0.004, yf + 0.010, yf + t - 0.001, c + f - 0.004, d - f + 0.004, 'x' if wide else 'z', F, bevel=0.001, name=name + ' panel', tone=tn())
    if pull and pull[0] == 'h': bar(B, F, (a + b) / 2, yf, d - max(f, 0.05) / 2, pull[1], True)
    if pull and pull[0] == 'v': bar(B, F, (b - f / 2) if pull[1] > 0 else (a + f / 2), yf, pull[2], pull[3], False)

# ================================================================================================ removal + shell
KILL = ['.sage', '.terrazzo', '.range', '.black', '.iron', '.glass', '.oven_glass', '.steel', '.steel_satin', '.spot', '.hood_in', '.brass', '.bulb', '.copper', '.enamel', '.enamel_in', '.fireclay',
        '.cab_in', '.cab_led', '.glass_clear', '.glaze_indigo', '.glaze_ivory', '.glaze_ochre', '.glaze_sage', '.oak', '.mustard', '.teak', '.teak_dark', '.euc', '.flower', '.leaf', '.leaf2', '.lemon',
        '.soil', '.stem', '.terracotta', '.tea towel', '.frame_wood', '.frosted', ' – botanical print', ' – runner rug', ' – teak skirting', ' – pendant light 3', ' – picture light 1']
KILL_X = ['v8_cw Kitchen – tall dresser sage frieze (cornice to ceiling)', 'Kitchen – Vase #58']
def remove_old():
    sc = bpy.context.scene; past = json.loads(sc.get('v9_kitchen_removed', '[]'))                                  # what earlier runs took out of this blend: kept on the scene, so a re-run still reports it
    for o in [o for o in bpy.data.objects if o.name.startswith(PFX)]:
        if _alive(o): bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.lights):
        for d in list(coll):
            if d.users == 0 and d.name.startswith(PFX): coll.remove(d)
    for n in ['Kitchen v7' + s for s in KILL] + KILL_X:
        o = bpy.data.objects.get(n)
        if not o:
            if n not in past: LOG['missing'].append(n)
            continue
        for q in C.family(o)[::-1]:
            LOG['removed_this_run'].append(q.name); me = q.data if q.type == 'MESH' else None; bpy.data.objects.remove(q, do_unlink=True)
            if me and me.users == 0: bpy.data.meshes.remove(me)
    LOG['removed'] = past + [n for n in LOG['removed_this_run'] if n not in past]; sc['v9_kitchen_removed'] = json.dumps(LOG['removed'], ensure_ascii=False)

def _slide_x(name, side, target):
    """move one x end of a box-like mesh (side -1 = min, +1 = max) to target; world space, idempotent"""
    o = bpy.data.objects.get(name)
    if not o: LOG['notes'].append('missing ' + name); return
    mw, inv = o.matrix_world, o.matrix_world.inverted(); ws = [mw @ v.co for v in o.data.vertices]; e = (max if side > 0 else min)(p.x for p in ws); d = target - e
    if abs(d) < 1e-5: return
    if o.data.users > 1: o.data = o.data.copy()
    for v, p in zip(o.data.vertices, ws):
        if abs(p.x - e) < 0.03: v.co = inv @ Vector((p.x + d, p.y, p.z))
    o.data.update(); LOG['modified'].append(f'{name}: x end {e:.3f} -> {target:.3f}')

def shell():
    o = bpy.data.objects['Kitchen arch wall']; pts, op = V7._arch_outline(-3.52, 0.80, A0, A1, SPRING, RISE, zt=2.9)
    n = V7._prism_wall(PFX + 'tmp arch', pts, 3.948, YS, 'y', op, lambda nn: 1 if nn.y > 0.5 else 0)
    for m in o.data.materials: n.data.materials.append(m)
    old = o.data; o.data = n.data; o.data.name = 'Kitchen arch wall'; o.matrix_world = Matrix.Identity(4); bpy.data.objects.remove(n)
    if old.users == 0: bpy.data.meshes.remove(old)
    o.data.name = 'Kitchen arch wall'; LOG['modified'].append(f'Kitchen arch wall: opening x {A0}..{A1}, spring {SPRING}, crown {SPRING + RISE}')
    _slide_x('v8_wallfix Z4-2 kitchen/dining stub E 60 1', -1, A1 + 0.015); _slide_x('v8_wallfix Z4-2 kitchen/dining stub W 70 1', 1, A0 - 0.015)      # core clear of the 30 mm rounded arris
    _slide_x('Kitchen arch – teak skirting E', -1, A1 + 0.03); _slide_x('Kitchen arch – teak skirting W', 1, A0 - 0.03)      # stop where the flat wall ends and the arris begins

# ================================================================================================ joinery
def _skirting(B):
    def run(p, q, n):                                                                                           # 100 x 12 with eased top, back on the wall
        p, q, n = Vector((*p, 0)), Vector((*q, 0)), Vector((*n, 0)); L = (q - p).length; bm = K._prism([(0, 0), (0.012, 0), (0.012, 0.094), (0.006, 0.10), (0, 0.10)], 0, L, top_r=0)
        X = (q - p).normalized(); R = Matrix((n, Vector((0, 0, 1)), X)).transposed().to_4x4(); B.add('teak', bm, _T(*p) @ R, 'z', 'skirting', 'rail', 0.006)
    run((WX0, 5.6925), (WX0, 5.792), (1, 0)); run((WX0, 6.710), (WX0, 7.0265), (1, 0)); run((XW, YS), (A0 - 0.03, YS), (0, 1))

def _north(B):
    F = K._frame(0, YN, 0); E = 0.0005; cb = (YN + 0.0205, WY1)
    U = [(-3.469, -3.415, 'filler'), (-3.415, -3.015, 'N1 trays'), (-3.015, -2.565, 'N2 bins'), (-2.565, -1.965, 'N3 sink'), (-1.965, -1.065, 'N4 drawers'), (-1.065, -0.165, 'N5 hob drawers'), (-0.165, 0.135, 'N6 oils'), (0.135, 0.191, 'filler E')]
    zt = 0.87 + G / 2; z0 = Z0 - G / 2
    for x0, x1, n in U:
        if 'filler' in n: B.box('north', x0 + (0 if n == 'filler' else G / 2), x1 - (G / 2 if n == 'filler' else 0), 0, 0.02, Z0, 0.87, 'z', F, name=n)
        elif n[:2] in ('N1', 'N2', 'N6'): front(B, 'north', F, x0, x1, z0, zt, ('h', 0.16), name=n)
        elif n[:2] == 'N3':
            c = (x0 + x1) / 2; front(B, 'north', F, x0, c, z0, zt, ('v', 1, 0.68, 0.16), name=n); front(B, 'north', F, c, x1, z0, zt, ('v', -1, 0.68, 0.16), name=n)
        else:
            for a, b in ((z0, 0.40), (0.40, 0.66), (0.66, zt)): front(B, 'north', F, x0, x1, a, b, ('h', 0.16), name=n)
    for x0, x1, zc in ((WX0, -2.565, W0), (-2.565, -1.965, 0.665), (-1.965, XB, W0)): B.box('shadow', x0, x1, *cb, Z0, zc - E, None, bevel=0.0, name='north carcass')
    B.box('shadow', -2.565, -1.965, YN + 0.0205, YN + 0.040, 0.665, W0 - E, None, bevel=0.0, name='sink rail')
    B.box('plinth', WX0, XB + 0.045, 7.067, 7.087, 0.0, Z0, 'x', bevel=0.001, name='north toe-kick')
    B.box('shadow', WX0, XB, 7.087, WY1, 0.0, Z0, None, bevel=0.0, name='north plinth core')
    # worktop with the undermount cut-out, upstand to the sill
    hole = K._rrect(-2.217, 7.290, 0.45, 0.40, 0.035, 5)
    B.add('marble', K._prism([(WX0, 6.987), (XB - E, 6.987), (XB - E, WY1), (WX0, WY1)], W0, W1, holes=[hole], top_r=0.003, bot_r=0.002, exposed=[True, False, False, False], hole_r=0.003), None, None, 'north worktop', 'slab', 0.003)
    B.box('marble', WX0, -1.4163, 7.607, WY1, W1, 1.0995, None, name='upstand')
    K._sink_bowl(B, -2.217, 7.290, w=0.45, d=0.40, r=0.035, z_top=W0, depth=0.195, key='fireclay')
    K._tap(B, -2.217, 7.545, W1, key='brass', reach=0.23, rise=0.235)

def _hob(B):
    x0, x1, y0, y1 = -1.045, -0.185, 7.080, 7.580; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; z = W1
    B.add('hob', K._prism(K._rrect(cx, cy, x1 - x0, y1 - y0, 0.014, 4), z, z + 0.010, top_r=0.003, seg=2), None, None, 'hob plate', 'slab', 0.003); z += 0.010
    zones = [(-0.283, [(-0.283, 0.125, 0.036), (-0.283, -0.095, 0.045)], 0.255), (0.0, [(0.0, 0.045, 0.062)], 0.275), (0.283, [(0.283, 0.125, 0.045), (0.283, -0.095, 0.036)], 0.255)]
    for gx, burners, gw in zones:
        ya, yb = (-0.215, 0.232) if len(burners) == 2 else (-0.120, 0.232); T = _T(cx + gx, cy, z)
        for u0, u1, v0, v1 in ((-gw / 2, gw / 2, ya, ya + 0.011), (-gw / 2, gw / 2, yb - 0.011, yb), (-gw / 2, -gw / 2 + 0.011, ya, yb), (gw / 2 - 0.011, gw / 2, ya, yb)):
            B.box('iron', u0, u1, v0, v1, 0.024, 0.036, None, T, name='pan support')
        for u in (-gw / 2 + 0.006, gw / 2 - 0.006):
            for v in (ya + 0.006, yb - 0.006): B.add('iron', K._lathe([(0, 0), (0.007, 0), (0.006, 0.026), (0, 0.026)], 10), T @ _T(u, v, 0), None, 'pan support foot')
        for bx, by, r in burners:
            Q = _T(cx + bx, cy + by, z); B.add('brass', K._lathe([(0, 0), (r * 1.12, 0), (r * 1.12, 0.004), (r, 0.006), (r, 0.013), (r * 0.8, 0.014), (0, 0.014)], 28), Q, None, 'burner'); B.add('iron', K._lathe([(0, 0.0135), (r * 0.78, 0.0135), (r * 0.80, 0.018), (r * 0.70, 0.021), (0, 0.022)], 28), Q, None, 'burner cap')
            for k in range(4):
                hx, hy = ((gw / 2 - 0.006), 0) if k % 2 == 0 else (0, 0.100); s_ = 1 if k < 2 else -1; q = 0.020
                a, b = Vector((bx - gx + s_ * hx * (q / max(hx, hy)), by + s_ * hy * (q / max(hx, hy)), 0.034)), Vector((bx - gx + s_ * hx, by + s_ * hy, 0.034))
                if hy: b.y = 0.015 if len(burners) == 2 and (by > 0) != (s_ > 0) else (yb - 0.006 if s_ > 0 else ya + 0.006)                     # each finger lands on a bar
                d = Vector((0.0045 if hy else 0, 0.0045 if hx else 0, 0)); lo = Vector((min(a.x, b.x), min(a.y, b.y), 0)) - d; hi = Vector((max(a.x, b.x), max(a.y, b.y), 0)) + d; B.box('iron', lo.x, hi.x, lo.y, hi.y, 0.026, 0.040, None, T, name='pan finger')
        if len(burners) == 2: B.box('iron', -gw / 2 + 0.003, gw / 2 - 0.003, 0.010, 0.020, 0.0245, 0.0365, None, T, name='pan mid bar')
    for i in range(5):
        B.add('brass', K._lathe([(0, 0), (0.017, 0), (0.017, 0.003), (0.0145, 0.005), (0.0135, 0.021), (0.0115, 0.024), (0, 0.0245)], 24), _T(cx + (i - 2) * 0.045, cy - 0.185, z), None, 'hob knob')

def _hood(B):
    cx = -0.615
    def ring(xin, yin, z, r=0.025, n=6, gap=0.0):                                                               # open at the wall: back corners square
        x0, x1, y0 = -1.165 + xin, -0.065 - xin, 7.107 + yin; pts = [(x0, WY1, z)]
        for ox, oy, a0 in ((x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)): pts += [(ox + r * math.cos(math.radians(a0 + 90 * i / n)), oy + r * math.sin(math.radians(a0 + 90 * i / n)), z) for i in range(n + 1)]
        return pts + [(x1, WY1, z)]
    loops = [ring(0, 0, 1.6795), ring(0, 0, 1.774), ring(0.0012, 0.0022, 1.7815)]
    for i in range(1, 25):
        t = i / 24; f = 1 - (1 - t) ** 2.3; loops.append(ring(max(0.0012, 0.070 * f), max(0.0022, 0.160 * f), 1.78 + 0.52 * t))
    loops.append(ring(0.070, 0.160, CZ + 0.001)); B.add('plaster', K._loft(loops), None, None, 'hood', 'slab', 0.025)
    base = [(x, y) for x, y, _ in ring(0, 0, 0)]; ex = [False] + [True] * (len(base) - 3) + [False, False]
    B.add('plaster', K._prism(base, 1.660, 1.680, holes=[[(-1.045, 7.160), (-0.185, 7.160), (-0.185, 7.560), (-1.045, 7.560)]], bot_r=0.006, exposed=ex), None, None, 'hood underside', 'slab', 0.006)
    B.box('filter', -1.05, -0.18, 7.155, 7.565, 1.680, 1.690, None, bevel=0.0, name='filter plate')
    for i in range(24):
        x = -1.030 + i * 0.8300 / 23; B.box('filter', x - 0.011, x + 0.011, 7.215, 7.553, 1.673, 1.6805, None, bevel=0.0015, name='baffle')
    for a in ((-1.045, -0.185, 7.160, 7.164), (-1.045, -0.185, 7.556, 7.560), (-1.045, -1.041, 7.164, 7.556), (-0.189, -0.185, 7.164, 7.556)): B.box('brass', *a, 1.6605, 1.680, None, bevel=0.0008, name='filter rim')
    B.box('led', -1.00, -0.23, 7.180, 7.196, 1.6735, 1.6805, None, bevel=0.001, name='hood light strip')

def _band_duct(B, D):
    B.box('wall', WX0, XB - 0.0005, 7.497, WY1, ZJ2, CZ + 0.001, None, bevel=0.003, name='plaster band')
    D.box('duct', -0.135, 0.440, 7.517, 7.607, 2.34, 2.56, None, bevel=0.003, name='flat duct 220x90'); D.box('duct', 0.440, 0.670, 7.397, 7.607, 2.34, 2.56, None, bevel=0.003, name='plenum box')
    D.add('duct', K._sweep([(0.556, 7.6065, 2.45), (0.556, WY1 - 0.0005, 2.45)], 0.075, 24), None, None, 'rear spigot to the chimney hole')
    D.box('duct', -0.735, -0.495, 7.30, 7.607, 1.86, 2.10, None, bevel=0.003, name='hood motor'); D.box('duct', -0.705, -0.525, 7.40, 7.607, 2.10, 2.34, None, bevel=0.003, name='riser'); D.box('duct', -0.705, -0.135, 7.517, 7.607, 2.34, 2.56, None, bevel=0.003, name='transition')

def _tiles(B):
    x0, x1, z0, z1 = -1.4155, XB - 0.0005, W1, 1.660; nx, nz, jt = 16, 7, 0.0016; tx0 = -1.4095; zb = z1 - 0.012; px, pz = (x1 - tx0) / nx, (zb - z0) / nz; r = B.rng
    B.box('grout', x0, x1, WY1 - 0.0095, WY1, z0, z1 - 0.002, None, bevel=0.0, name='tile bed')
    for j in range(nz + 1):
        for i in range(nx):
            a, b = tx0 + i * px + jt / 2, tx0 + (i + 1) * px - jt / 2; c, d = (z0 + j * pz + jt / 2, z0 + (j + 1) * pz - jt / 2) if j < nz else (zb + 0.0003, z1)
            u = r.uniform(-0.0004, 0.0005); bm = K._box(-(b - a) / 2, (b - a) / 2, 0, 0.010, -(d - c) / 2, (d - c) / 2, bevel=0.0016 if j < nz else 0.004, seg=2)
            tl = _RX(r.uniform(-0.35, 0.35)) @ _RZ(r.uniform(-0.35, 0.35)) if j < nz else Matrix.Identity(4)
            B.add('tile', bm, _T((a + b) / 2, 7.6155 + u, (c + d) / 2) @ tl, None, 'zellige' if j < nz else 'bullnose', 'tile', 0.0016, r.triangular(0, 1, 0.5))

def _bank(B):
    F = K._frame(XB, WY1, -90); L = lambda y: WY1 - y                                                          # local x runs south
    def fr(ya, yb, za, zb, pull=None, name='', **k): front(B, 'bank', F, L(yb), L(ya), za, zb, pull, name=name, **k)
    N_, S_ = -1, 1                                                                                               # opening edge north / south
    B.box('bank', L(4.180) + G / 2, L(4.1285), 0, 0.02, Z0, ZT, 'z', F, name='scribe')
    fr(4.180, 4.980, Z0, 0.50, ('h', 0.16), 'T1 drawer'); fr(4.180, 4.980, 0.50, ZJ1, ('h', 0.16), 'T1 drawer')
    fr(4.180, 4.580, ZJ1, ZJ2, ('v', N_, 1.22, 0.30), 'T1 door'); fr(4.580, 4.980, ZJ1, ZJ2, ('v', S_, 1.22, 0.30), 'T1 door')
    fr(4.180, 4.580, ZJ2, ZT, ('nb',), 'T1 locker'); fr(4.580, 4.980, ZJ2, ZT, ('nb',), 'T1 locker')
    fr(4.980, 5.580, Z0, 0.50, ('h', 0.16), 'T2 pan drawer'); fr(4.980, 5.580, 0.50, ZJ1, ('h', 0.16), 'T2 pan drawer'); fr(4.980, 5.580, 1.950, ZJ2, ('nb',), 'T2 door'); fr(4.980, 5.580, ZJ2, ZT, ('nb',), 'T2 locker')
    a, b = L(5.580) + G / 2, L(4.980) - G / 2; m = (a + b) / 2
    for za, zb, n in ((ZJ1, 1.375, 'oven door'), (1.375, 1.495, 'oven control'), (1.495, 1.950, 'combi-microwave door')): B.box('oven', a, b, 0, 0.020, za + G / 2, zb - G / 2, None, F, bevel=0.0025, name=n)
    bar(B, F, m, 0, 1.325, 0.46, True, 0.007); bar(B, F, m, 0, 1.900, 0.46, True, 0.007)
    for dx in (-0.20, 0.20): B.add('brass', K._lathe([(0, 0), (0.021, 0), (0.021, 0.003), (0.018, 0.005), (0.0165, 0.022), (0.014, 0.025), (0, 0.0255)], 28), F @ _T(m + dx, 0, 1.435) @ _RX(90), None, 'oven knob')
    fr(5.580, 6.330, Z0, ZJ1, ('h', 0.40), 'T3 freezer drawer'); fr(5.580, 6.330, ZJ1, ZJ2, ('v', N_, 1.27, 0.40), 'T3 fridge door'); fr(5.580, 5.955, ZJ2, ZT, ('nb',), 'T3 locker'); fr(5.955, 6.330, ZJ2, ZT, ('nb',), 'T3 locker')
    fr(6.330, 6.880, Z0, ZJ1, ('v', N_, 0.70, 0.30), 'T4 larder door'); fr(6.330, 6.880, ZJ1, ZJ2, ('v', N_, 1.22, 0.30), 'T4 larder door'); fr(6.330, 6.880, ZJ2, ZT, ('nb',), 'T4 locker')
    B.box('bank', L(YN) + 0.0005, L(6.880) - G / 2, 0, 0.02, Z0, ZT, 'z', F, name='corner post')
    B.box('bank', 0.0005, L(YN) - 0.0005, 0, 0.02, W1 + 0.0005, ZT, 'z', F, name='north gable')
    B.box('bank', 0.0005, L(4.1285), 0.0, 0.02, ZT + G / 2, CZ + 0.001, 'x', F, name='ceiling scribe')
    B.box('shadow', XB + 0.0205, WX1, 4.1285, WY1, Z0, CZ - 0.0005, None, bevel=0.0, name='bank carcass')
    B.box('plinth', 0.241, 0.261, 4.1285, 7.0665, 0, Z0, 'y', bevel=0.001, name='bank plinth'); B.box('shadow', 0.261, WX1, 4.1285, WY1, 0, Z0, None, bevel=0.0, name='bank plinth core')

def _island(B):
    U = [(IX0, 0), (IX0 + 0.04, 0), (IX0 + 0.04, W0), (IX1 - 0.04, W0), (IX1 - 0.04, 0), (IX1, 0), (IX1, W1), (IX0, W1)]                                                # one mitred U: veins run over the edges
    bm = K._prism(U, 0, IY1 - IY0, top_r=0, bot_r=0); bm.transform(_T(0, IY1, 0) @ _RX(90))
    bmesh.ops.dissolve_limit(bm, angle_limit=0.001, verts=bm.verts, edges=bm.edges); es = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.5]; bmesh.ops.bevel(bm, geom=es, offset=0.003, segments=3, profile=0.5, affect='EDGES', clamp_overlap=True)
    B.add('marble', bm, None, None, 'island top + waterfalls', 'slab', 0.003)
    x0, x1 = IX0 + 0.04, IX1 - 0.04; F = K._frame(0, 5.880, 180)
    for xa, xb in ((x0, -1.549), (-1.549, x1)):
        for a, b in ((Z0 - G / 2, 0.40), (0.40, 0.66), (0.66, 0.87 + G / 2)): front(B, 'island', F, -xb, -xa, a, b, ('h', 0.16), name='island drawer')
    B.box('shadow_island', x0, x1, 5.2705, 5.8595, Z0, W0, None, bevel=0.0, name='island carcass'); B.box('plinth_island', x0, x1, 5.2705, 5.820, 0, Z0, None, bevel=0.0, name='island plinth')
    B.box('island', x0, x1, 5.2620, 5.2705, 0, W0, 'z', bevel=0.0, name='reeded back board'); n = 51; p = (x1 - x0) / n
    for i in range(n):
        q = 8; r = p / 2 - 0.0004; cx = x0 + (i + 0.5) * p; pts = [(cx + r * math.cos(math.pi + math.pi * k / q), 5.2625 + r * math.sin(math.pi + math.pi * k / q)) for k in range(q + 1)]
        B.add('island', K._prism(pts, 0.0, W0, exposed=[False] * len(pts)), None, 'z', 'reed', 'rail', r)

def _island_glow(B): B.box('led', IX0 + 0.24, IX1 - 0.24, 5.140, 5.152, W0 - 0.006, W0, None, bevel=0.001, name='island overhang light strip')      # 28 cm behind the worktop edge: seen only from floor level
def _island_north_glow(B): B.box('led', IX0 + 0.06, IX1 - 0.06, IY1 - 0.022, IY1 - 0.012, W0 - 0.0012, W0, None, bevel=0.0, name='island drawer-side light strip')      # let into the 40 mm nosing, 1 mm proud: hidden from standing height, clear of the drawers (tops at 0.87)

def _west(B):
    F = K._frame(XW, 0, 90); ys = [4.151 + 0.38 * i for i in range(5)]; ye = 5.692
    for i in range(4):
        a, b = ys[i], ys[i + 1]; n = f'W{i + 1}'
        front(B, 'west', F, a, b, Z0, ZJ1, ('nt',), name=n + ' lower door', fr=0.05); front(B, 'west', F, a, b, ZJ1, ZJ2, ('nb',), name=n + ' upper door', glass=i in (1, 2), fr=0.05); front(B, 'west', F, a, b, ZJ2, ZT, ('nb',), name=n + ' locker', fr=0.05)
    x1 = XW - 0.0205
    B.box('west', WX0, XW, 4.1285, 4.151 - G / 2, 0, ZT, 'z', name='S scribe'); B.box('west', WX0, XW, ys[4] + G / 2, ye, 0, ZT, 'z', name='N end panel'); B.box('west', WX0, XW, 4.1285, ye, ZT + G / 2, CZ + 0.001, 'y', name='ceiling scribe W')
    B.box('west', XW - 0.070, XW - 0.050, 4.151, 5.6695, 0, Z0, 'y', bevel=0.001, name='west plinth')
    for a, b, c, d in ((4.151, ys[1], Z0, ZT), (ys[3], ys[4], Z0, ZT), (ys[1], ys[3], Z0, ZJ1), (ys[1], ys[3], ZJ2, ZT)): B.box('shadow_west', WX0, x1, a, b, c, d, None, bevel=0.0, name='west carcass')
    # the two glazed bays: painted ivory lining, shelves, about half full
    a, b = ys[1], ys[3]; m = ys[2]; B.box('interior', WX0, WX0 + 0.010, a + 0.010, b - 0.010, ZJ1 + 0.012, ZJ2 - 0.012, 'z', bevel=0.0005, name='bay back')
    for u, v in ((a, a + 0.010), (m - 0.009, m + 0.009), (b - 0.010, b)): B.box('interior', WX0 + (0.010 if u > a and v < b else 0), x1 - 0.004, u, v, ZJ1 + 0.012, ZJ2 - 0.012, 'z', bevel=0.0005, name='bay side')
    for z in (ZJ1, ZJ2 - 0.012): B.box('interior', WX0, x1 - 0.004, a, b, z, z + 0.012, 'y', bevel=0.0005, name='bay floor/top')
    SH = [ZJ1 + 0.012, 1.26, 1.60, 1.94]
    for lo, hi in ((a + 0.010, m - 0.009), (m + 0.009, b - 0.010)):
        for z in SH[1:]: B.box('interior', WX0 + 0.010, x1 - 0.016, lo, hi, z - 0.018, z, 'y', name='bay shelf')
        for z in [q - 0.018 for q in SH[1:]] + [ZJ2 - 0.012]: B.box('led', x1 - 0.027, x1 - 0.0215, lo + 0.01, hi - 0.01, z - 0.003, z, None, bevel=0.001, name='bay light strip'); B.box('interior', x1 - 0.021, x1 - 0.0165, lo, hi, z - 0.014, z, 'y', bevel=0.001, name='bay light lip')
    r = B.rng; X = -3.330
    def plates(y, z, n, R, key='ivory'): [B.add(key, K._lathe([(0, 0), (R * 0.55, 0), (R * 0.6, 0.003), (R, 0.014), (R - 0.003, 0.0165), (R * 0.58, 0.007), (0, 0.006)], 36), _T(X + r.uniform(-.002, .002), y + r.uniform(-.002, .002), z + i * 0.0062), None, 'plates', 'item') for i in range(n)]
    def bowls(y, z, n, R, h, key='stone'): [B.add(key, K._lathe([(0, 0), (R * 0.45, 0), (R * 0.47, 0.005), (R * 0.85, h * 0.55), (R, h), (R - 0.004, h), (R * 0.8, h * 0.58), (R * 0.4, 0.012), (0, 0.011)], 36), _T(X + r.uniform(-.002, .002), y + r.uniform(-.002, .002), z + i * h * 0.36), None, 'bowls', 'item') for i in range(n)]
    def cup(y, z, x=X, key='ivory'): B.add(key, K._lathe([(0, 0), (0.028, 0), (0.036, 0.02), (0.039, 0.078), (0.036, 0.078), (0.033, 0.02), (0, 0.008)], 28), _T(x, y, z), None, 'cups', 'item')
    def jug(y, z): B.add('stone_dark', K._lathe([(0, 0), (0.05, 0), (0.075, 0.05), (0.078, 0.10), (0.05, 0.17), (0.046, 0.20), (0.052, 0.225), (0.048, 0.225), (0.041, 0.20), (0, 0.19)], 36), _T(X, y, z), None, 'jug', 'item')
    y1, y2 = (a + m) / 2, (m + b) / 2
    plates(y1, SH[0], 9, 0.112); bowls(y2, SH[0], 5, 0.095, 0.075, 'stone_dark'); bowls(y1, SH[1], 4, 0.080, 0.065, 'rust'); plates(y2, SH[1], 6, 0.100, 'stone_dark'); jug(y1 + 0.02, SH[2])
    for dy in (-0.10, 0.0, 0.10): cup(y2 + dy, SH[2], X - 0.02 + 0.03 * (dy == 0), 'rust' if dy == 0 else 'ivory')
    bowls(y2, SH[3], 2, 0.105, 0.09, 'rust')

# ================================================================================================ stools, lights, objects
def _stool(B, x, y):
    T = _T(x, y, 0)
    def leg(p, r): B.add('stool_frame', K._sweep(p, r, 14), T, 'z', 'stool leg', 'rail')
    for s in (-1, 1):
        leg([(s * 0.192, 0.188, 0.0015), (s * 0.150, 0.135, 0.585)], [0.0115, 0.016]); leg([(s * 0.192, -0.186, 0.0015), (s * 0.168, -0.158, 0.56), (s * 0.150, -0.121, 0.70), (s * 0.147, -0.119, 0.72)], [0.0115, 0.0155, 0.012, 0.011])
        at = lambda z, f: Vector((s * (0.192 - 0.042 * z / 0.585), 0.188 - 0.053 * z / 0.585, z)) if f else Vector((s * (0.192 - 0.024 * z / 0.56), -0.186 + 0.028 * z / 0.56, z))
        B.add('stool_frame', K._sweep([at(0.30, 1), at(0.30, 0)], 0.009, 10), T, 'y', 'stool side rail', 'rail')
    f = lambda sx, z: Vector((sx * (0.192 - 0.042 * z / 0.585), 0.188 - 0.053 * z / 0.585, z)); b = lambda sx, z: Vector((sx * (0.192 - 0.024 * z / 0.56), -0.186 + 0.028 * z / 0.56, z))
    B.add('brass', K._sweep([f(-1, 0.22), f(1, 0.22)], 0.0085, 12), T, None, 'stool foot rail'); B.add('stool_frame', K._sweep([b(-1, 0.30), b(1, 0.30)], 0.009, 10), T, 'x', 'stool back rail', 'rail')
    B.add('stool_frame', K._prism(K._rrect(0, 0.008, 0.350, 0.300, 0.10, 8), 0.553, 0.583, top_r=0.003, bot_r=0.006), T, 'x', 'stool apron', 'slab', 0.003)
    B.add('stool_frame', K._sweep([(-0.168, -0.158, 0.565), (0.168, -0.158, 0.565)], 0.010, 10), T, 'x', 'stool rear apron rail', 'rail')
    for sx in (-0.09, 0.09): B.box('stool_frame', sx - 0.012, sx + 0.012, -0.160, -0.135, 0.558, 0.576, 'y', T, name='stool block')
    B.add('stool', K._prism(K._rrect(0, 0.015, 0.385, 0.340, 0.125, 10), 0.583, 0.650, top_r=0.026, bot_r=0.012, seg=6), T, None, 'stool seat', 'item', 0.026)
    # low curved back: rounded pad swept round the rear of the seat
    R, h, th = 0.186, 0.150, 0.040; zc = 0.765; loops = []; n = 40
    for i in range(n + 1):
        a = math.radians(-82 + 164 * i / n); k = min(1.0, math.sin(math.pi * min(max(i / n, 0.0), 1.0)) ** 0.22 + 0.0) if 0 < i < n else 0.05; lp = []
        for q in range(20):
            ph = 2 * math.pi * q / 20; e = 0.55; u = math.copysign(abs(math.cos(ph)) ** e, math.cos(ph)) * th / 2 * (0.55 + 0.45 * k); v = math.copysign(abs(math.sin(ph)) ** e, math.sin(ph)) * h / 2 * k
            lp.append(((R + u) * math.sin(a), -(R + u) * math.cos(a) + 0.0, zc + v))
        loops.append(lp)
    bm = K._loft(loops, True, True); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); B.add('stool', bm, T, None, 'stool back', 'item', 0.02)

def _pendant(B, O, x, y):
    zb, zt, r = 1.72, 1.98, 0.09; prof = [(0, zb)]
    for i in range(1, 24):
        t = i / 24; prof.append((r * max(0.0, 1 - abs(2 * t - 1) ** 3.0) ** (1 / 2.1), zb + (zt - zb) * (0.5 - 0.5 * math.cos(math.pi * t))))
    prof = [(rr, z) for rr, z in prof if not (z > zt - 0.012)] + [(0.034, zt - 0.008), (0, zt - 0.008)]
    O.add('opal', K._lathe(prof, 48), _T(x, y, 0), None, 'pendant glass', 'item')
    B.add('brass', K._lathe([(0, 1.966), (0.036, 1.966), (0.038, 1.972), (0.036, 1.992), (0.020, 2.004), (0.012, 2.035), (0.0065, 2.040), (0, 2.040)], 36), _T(x, y, 0), None, 'pendant cap')
    B.add('brass', K._sweep([(x, y, 2.03), (x, y, CZ - 0.015)], 0.006, 14), None, None, 'pendant rod'); B.add('brass', K._lathe([(0, CZ - 0.022), (0.042, CZ - 0.022), (0.050, CZ - 0.016), (0.050, CZ + 0.0005), (0, CZ + 0.0005)], 36), _T(x, y, 0), None, 'pendant rose')

def _north_glow(B): B.box('led', -2.349, -0.749, 6.991, 7.001, W0 - 0.0012, W0, None, bevel=0.0, name='north nosing light strip')      # the same strip under the north worktop nosing, across the aisle: lights the lower island drawers from the front

def _spot(B, x, y, tgt):
    """small brass ceiling spot, 0.12 overall: plate, knuckle, short can"""
    B.add('brass', K._lathe([(0, CZ - 0.010), (0.040, CZ - 0.010), (0.045, CZ - 0.006), (0.045, CZ + 0.0005), (0, CZ + 0.0005)], 32), _T(x, y, 0), None, 'spot plate')
    k = Vector((x, y, CZ - 0.030)); B.add('brass', K._sweep([(x, y, CZ - 0.008), tuple(k)], 0.007, 12), None, None, 'spot stem'); d = (Vector(tgt) - k).normalized(); R = Vector((0, 0, -1)).rotation_difference(d).to_matrix().to_4x4(); M = _T(*k) @ R
    B.add('brass', K._lathe([(0, 0.010), (0.016, 0.008), (0.031, -0.004), (0.033, -0.012), (0.033, -0.084), (0.029, -0.084), (0.028, -0.060), (0, -0.060)][::-1], 32), M, None, 'spot can'); B.add('lens', K._lathe([(0, -0.062), (0.025, -0.062), (0.025, -0.0605), (0, -0.0605)], 24), M, None, 'spot lens', 'item'); return k + d * 0.088, d

def _thrown(p, i, j, n=7):
    """lathe profile p with the points i..j rounded by a centripetal Catmull-Rom spline (no facets in the silhouette)"""
    q = [Vector(v) for v in p[i:j + 1]]; e = [2 * q[0] - q[1]] + q + [2 * q[-1] - q[-2]]; out = []
    for a, b, c, d in zip(e, e[1:], e[2:], e[3:]):
        t0 = 0.0; t1 = t0 + (b - a).length ** 0.5; t2 = t1 + (c - b).length ** 0.5; t3 = t2 + (d - c).length ** 0.5
        for k in range(n):
            t = t1 + (t2 - t1) * k / n; A1_ = a.lerp(b, (t - t0) / (t1 - t0)); A2 = b.lerp(c, (t - t1) / (t2 - t1)); A3 = c.lerp(d, (t - t2) / (t3 - t2)); out.append(tuple(A1_.lerp(A2, (t - t0) / (t2 - t0)).lerp(A2.lerp(A3, (t - t1) / (t3 - t1)), (t - t1) / (t2 - t1))))
    return list(p[:i]) + out + list(p[j:])

def _objects(B, rng):
    # 1 plain ivory jug by the hob
    T = _T(-1.24, 7.42, W1) @ _RZ(-35); B.add('ivory', K._lathe(_thrown([(0, 0), (0.052, 0), (0.058, 0.006), (0.078, 0.060), (0.080, 0.095), (0.062, 0.160), (0.050, 0.195), (0.052, 0.222), (0.060, 0.240), (0.057, 0.242), (0.047, 0.222), (0.044, 0.195), (0.054, 0.160), (0.070, 0.095), (0, 0.020)], 2, 8), 64), T, None, 'ivory jug', 'item')
    B.add('ivory', K._sweep([(0.050, 0, 0.212), (0.082, 0, 0.222), (0.106, 0, 0.190), (0.104, 0, 0.140), (0.074, 0, 0.098)], [0.0075, 0.008, 0.008, 0.0075, 0.007], 12), T, None, 'ivory jug handle', 'item')
    # 2 terracotta bowl of limes
    x, y = -1.20, 5.60; T = _T(x, y, W1); B.add('terracotta', K._lathe(_thrown([(0, 0), (0.065, 0), (0.070, 0.006), (0.118, 0.036), (0.144, 0.074), (0.150, 0.092), (0.145, 0.094), (0.138, 0.076), (0.112, 0.043), (0.066, 0.014), (0, 0.012)], 2, 5), 72), T, None, 'lime bowl', 'item')
    for i in range(10):
        if i == 0: p = (0, 0, 0.043)
        elif i < 7: a = math.radians(60 * i + 8); p = (0.066 * math.cos(a), 0.066 * math.sin(a), 0.045)
        else: a = math.radians(120 * i + 25); p = (0.037 * math.cos(a), 0.037 * math.sin(a), 0.092)
        bm = K._uvsphere(0.031, 20, 14); bmesh.ops.scale(bm, vec=(1.12, 1.0, 1.0), verts=bm.verts); B.add('lime', bm, T @ _T(*p) @ _RZ(rng.uniform(0, 360)) @ _RY(rng.uniform(-40, 40)), None, 'lime', 'item')
    # 3 stoneware jug with two olive branches
    T = _T(-1.98, 5.64, W1); B.add('stone', K._lathe(_thrown([(0, 0), (0.052, 0), (0.058, 0.006), (0.088, 0.070), (0.090, 0.115), (0.066, 0.190), (0.044, 0.225), (0.043, 0.255), (0.052, 0.278), (0.048, 0.280), (0.038, 0.256), (0.036, 0.222), (0, 0.215)], 2, 8), 72), T, None, 'olive jug', 'item')
    for br, (az, lean, H) in enumerate(((205, 0.21, 0.54), (25, 0.16, 0.50))):
        d = Vector((math.cos(math.radians(az)), math.sin(math.radians(az)), 0)); stem = [Vector((0, 0, 0.216)) - d * 0.006, Vector((0, 0, 0.275)) + d * 0.012, Vector((0, 0, 0.275 + (H - 0.275) * 0.55)) + d * lean * 0.45, Vector((0, 0, H)) + d * lean]
        B.add('twig', K._sweep(stem, [0.0036, 0.0033, 0.0025, 0.0012], 7), T, None, 'olive branch', 'item')
        def at(t): t = 1 + t * 2; i = min(int(t), 2); return stem[i].lerp(stem[i + 1], t - i)
        tw = [(None, 22)]
        for j in range(7):
            t0 = 0.18 + 0.11 * j; p = at(t0); a2 = math.radians(az + (70 if j % 2 else -70) + rng.uniform(-25, 25)); q = Vector((math.cos(a2), math.sin(a2), 0)); ln = 0.15 * (1 - 0.45 * t0) * rng.uniform(0.8, 1.1)
            path = [p, p + q * ln * 0.5 + Vector((0, 0, ln * 0.35)), p + q * ln + Vector((0, 0, ln * 0.42))]; path = [Vector((v.x, v.y, min(v.z, 0.545))) for v in path]; B.add('twig', K._sweep(path, [0.0016, 0.0013, 0.0008], 6), T, None, 'olive twig', 'item'); tw.append((path, 12))
        for path, n in tw:
            for k in range(n):
                t = (k + 1) / n
                if path is None: t = 0.25 + 0.75 * t; p = at(t); dr = (at(min(1, t + 0.04)) - at(max(0, t - 0.04))).normalized()
                else: i = 0 if t <= 0.5 else 1; p = path[i].lerp(path[i + 1], (t - i * 0.5) * 2); dr = (path[i + 1] - path[i]).normalized()
                yaw = math.degrees(math.atan2(dr.y, dr.x)) + (48 if k % 2 else -48) + rng.uniform(-14, 14); L_ = rng.uniform(0.036, 0.052)
                if p.z + 0.02 > 0.575: continue
                B.add('leaf' if rng.random() < 0.68 else 'leaf2', K._leaf(L_, L_ * 0.24, droop=rng.uniform(0.05, 0.25), cup=0.15), T @ _T(*p) @ _RZ(yaw) @ _RY(-rng.uniform(0, 30)) @ _RX(rng.uniform(-30, 30)), None, 'olive leaf', 'item')

def _runner(root, M):
    x0, x1, y0, y1, t = -2.300, -0.500, 6.100, 6.800, 0.008; bm = K._box(x0, x1, y0, y1, 0.0005, t, bevel=0.002); uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        for lp in f.loops: lp[uv].uv = ((lp.vert.co.x - x0) / (x1 - x0), (lp.vert.co.y - y0) / (y1 - y0))
    o = C.obj_from_bm(PFX + 'Runner.weave', bm, M['runner']); smooth(o, 50); fr = []; B = Bat('Runner'); rng = random.Random(3); B.rng = rng
    for sx, xe in ((-1, x0), (1, x1)):                                                                           # short knotted fringe
        for i in range(58):
            y = y0 + 0.012 + (y1 - y0 - 0.024) * i / 57; B.add('fringe', K._sweep([(xe - sx * 0.004, y, 0.004), (xe + sx * 0.022, y + rng.uniform(-.003, .003), 0.003), (xe + sx * 0.040, y + rng.uniform(-.006, .006), 0.0022)], [0.0022, 0.0018, 0.0014], 5), None, None, 'fringe', 'item')
    adopt(root, o); return [o] + B.flush(root, {'fringe': _plain('runner fringe', '#D9CBB2', 0.95)})

def _area(root, name, loc, rot, sx, sy, e):
    l = bpy.data.lights.new(PFX + name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.energy = sx, sy, e; l.use_temperature = True; l.temperature = 2700.0; l.color = (1, 1, 1)
    o = bpy.data.objects.new(l.name, l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; o.visible_camera = False; adopt(root, o); return o

def _lights(root, aims):
    for i, (loc, d) in enumerate(aims):
        o = bpy.data.objects.get(f'Kitchen v7 – beam spot {i + 1}')
        if not o: LOG['notes'].append(f'beam spot {i + 1} missing'); continue
        o.matrix_world = Matrix.Translation(loc) @ d.to_track_quat('-Z', 'Y').to_matrix().to_4x4(); o.data.energy = SPOTS[i][2]; o.data.spot_size = math.radians({2: 84, 4: 124, 5: 124}.get(i, 60)); o.data.spot_blend = 1.0 if i in (2, 4, 5) else 0.75; o.data.shadow_soft_size = 0.06 if i > 3 else 0.03; o.data.use_temperature = True; o.data.temperature = 2700.0
        LOG['modified'].append(f'{o.name}: moved to the section-11 position, 2700 K')
    for i, (x, y) in enumerate(PEND):
        o = bpy.data.objects.get(f'Kitchen v7 – pendant light {i + 1}')
        if o: o.matrix_world = Matrix.Translation((x, y, 1.85)); o.data.energy = 20.7; o.data.shadow_soft_size = 0.07; o.data.use_temperature = True; o.data.temperature = 2700.0; LOG['modified'].append(f'{o.name}: moved into the opal pendant')
    _area(root, 'hood light', (-0.615, 7.30, 1.6585), (math.radians(-12), 0, 0), 0.70, 0.05, 5.0)
    _area(root, 'island overhang light', ((IX0 + IX1) / 2, 5.146, W0 - 0.0075), (math.radians(28), 0, 0), 0.88, 0.02, 2.4)                 # washes the olive reeds so they do not go black under the top
    _area(root, 'island drawer light', ((IX0 + IX1) / 2, IY1 - 0.017, W0 - 0.0030), (math.radians(NTILT), 0, 0), 1.22, 0.008, NSTRIP)               # same strip on the drawer side
    _area(root, 'north nosing light', (-1.549, 6.996, W0 - 0.0030), (math.radians(-68), 0, 0), 1.60, 0.008, AISLE)                                # across the aisle on to the island drawers
    for i, y in enumerate((4.721, 5.101)): _area(root, f'glazed bay light {i + 1}', (-3.215, y, 2.27), (0, math.radians(-8), 0), 0.03, 0.30, 0.35)

# ================================================================================================ checks
ALLOW = {'Kitchen arch wall', 'Kitchen arch – teak skirting E', 'Kitchen arch – teak skirting W', 'v8_wallfix Z4-2 kitchen/dining stub E 60 1', 'v8_wallfix Z4-2 kitchen/dining stub W 70 1', 'Kitchen v7 – window frame', 'Kitchen v7 – window sill'} | {f'Kitchen v7 – beam spot {i}' for i in range(1, 7)} | {f'Kitchen v7 – pendant light {i}' for i in (1, 2)}
def fingerprint():
    bpy.context.view_layer.update(); out = {}
    for o in bpy.data.objects:
        d = None
        if o.type == 'MESH':
            n = len(o.data.vertices); a = np.zeros(n * 3); o.data.vertices.foreach_get('co', a); d = (n, len(o.data.polygons), round(float(a.sum()), 3), round(float(np.abs(a).sum()), 3), tuple(m.name if m else '' for m in o.data.materials))
        elif o.type == 'LIGHT': d = (round(o.data.energy, 3), round(o.data.temperature, 1))
        out[o.name] = (o.type, tuple(round(v, 4) for r in o.matrix_world for v in r), d, o.hide_render)
    return out
def _bb(sel):
    ps = [p for p in PARTS if sel(p)]; return [min(p['lo'][i] for p in ps) for i in range(3)], [max(p['hi'][i] for p in ps) for i in range(3)]

def checks(fp0):
    A = {}
    def chk(n, ok, v): A[n] = {'ok': bool(ok), 'value': v}
    g = lambda q: (lambda p: p['group'] == q and p['key'] not in ('brass',)); fronts = lambda q, k: (lambda p: p['group'] == q and p['key'] == k)
    top = _bb(lambda p: p['name'] == 'north worktop'); isl = _bb(lambda p: p['name'].startswith('island top')); bk = _bb(fronts('East bank', 'bank')); nf = _bb(fronts('North run', 'north')); idr = _bb(lambda p: p['name'].startswith('island drawer')); wc = _bb(fronts('West cabinet', 'west'))
    pulls = _bb(lambda p: p['group'] == 'East bank' and p['key'] == 'brass'); st = _bb(lambda p: p['group'] == 'Stools')
    R = lambda v: round(v, 4)
    cl = {'north worktop - island': (top[0][1] - isl[1][1], 1.05), 'north fronts - island fronts': (nf[0][1] - idr[1][1], 1.05), 'island - east bank': (bk[0][0] - isl[1][0], 1.05), 'island - bank pulls': (pulls[0][0] - isl[1][0], 0.90), 'island - arch E reveal': (A1 - isl[1][0], 1.05 - 1e-4),
          'island - west cabinet': (isl[0][0] - wc[1][0], 0.90), 'arch W corner - island corner': (math.hypot(isl[0][0] - A0, isl[0][1] - YS), 0.90), 'arch W corner - stool': (math.hypot(st[0][0] - A0, st[0][1] - YS), 0.90),
          'wet-kitchen opening S jamb': (5.792 - wc[1][1], 0.0), 'wet-kitchen opening N jamb': (top[0][1] - 6.710, 0.0), 'hood - pan supports': (1.66 - _bb(lambda p: p['name'].startswith('pan'))[1][2], 0.65), 'pendant - worktop': (1.72 - W1, 0.75)}
    chk('clearances', all(v >= m - 1e-4 for v, m in cl.values()), {k: (R(v), 'need', m) for k, (v, m) in cl.items()})
    out = [(p['group'], p['name'], [R(v) for v in p['lo'] + p['hi']]) for p in PARTS if p['lo'][0] < WX0 - 1e-3 or p['hi'][0] > WX1 + 1e-3 or p['hi'][1] > WY1 + 1e-3 or p['lo'][1] < YS - 1e-3 or p['lo'][2] < -1e-3 or p['hi'][2] > CZ + 0.0015]
    chk('inside_room', not out, out[:10])
    tall = {q: R(_bb(g(q))[1][2]) for q in ('East bank', 'West cabinet', 'Hood', 'Plaster band')}; chk('tall_units_reach_ceiling', all(v >= CZ - 1e-4 for v in tall.values()), tall)
    # fixed: every part must touch another part / the shell, chained back to the floor, walls or ceiling
    n = len(PARTS); lo = np.array([p['lo'] for p in PARTS]); hi = np.array([p['hi'] for p in PARTS]); e = 0.0021; par = list(range(n))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for i in range(n):
        h = np.nonzero(np.all((lo[i] - e <= hi[i + 1:]) & (hi[i] + e >= lo[i + 1:]), axis=1))[0] + i + 1
        for j in h: par[find(i)] = find(int(j))
    base = {find(i) for i in range(n) if lo[i][2] < e or hi[i][2] > CZ - e or lo[i][0] < WX0 + e or hi[i][0] > WX1 - e or hi[i][1] > WY1 - e}
    fl = [(PARTS[i]['group'], PARTS[i]['name'], [R(v) for v in lo[i]]) for i in range(n) if find(i) not in base]; chk('nothing_floats', not fl, fl[:12] or f'{n} parts all chained to floor, wall or ceiling')
    # solid clashes and coplanar faces between box parts
    BX = [i for i in range(n) if PARTS[i]['kind'] == 'box' and PARTS[i]['group'] != 'Duct (concealed)']; cl_, zf = [], []
    for a in range(len(BX)):
        i = BX[a]
        for j in BX[a + 1:]:
            o = np.minimum(hi[i], hi[j]) - np.maximum(lo[i], lo[j])
            if o.min() < -1e-4: continue
            ni, nj = PARTS[i]['name'], PARTS[j]['name']
            if o.min() > 0.0025 and not ('panel' in ni or 'panel' in nj or 'pan ' in ni or 'baffle' in ni + nj): cl_.append((ni, nj, [R(v) for v in o]))
            for k in range(3):
                q = [m for m in range(3) if m != k]
                if o[q[0]] > 0.003 and o[q[1]] > 0.003 and o[q[0]] * o[q[1]] > 2e-4 and o[k] > 0.0002:
                    if abs(lo[i][k] - lo[j][k]) < 1.5e-4 or abs(hi[i][k] - hi[j][k]) < 1.5e-4: zf.append((ni, nj, 'xyz'[k], [R(v) for v in o]))
    chk('no_solid_clash', not cl_, cl_[:12]); chk('no_coplanar_overlap', not zf, zf[:16])
    wd = {}
    for o in bpy.data.objects:
        if o.name.startswith(PFX) and o.type == 'MESH':
            for m in o.data.materials:
                if m and (any(k in m.name.lower() for k in ('wood', 'oak', 'teak', 'walnut', 'timber')) or any(n.type == 'TEX_IMAGE' and n.image and 'veneer' in n.image.name for n in m.node_tree.nodes)): wd[o.name] = m.name
    chk('no_wood_but_skirting', all('Skirting' in k for k in wd), wd)
    bv = sorted({round(p['bevel'], 4) for p in PARTS if p['kind'] == 'box' and p['key'] in ('bank', 'north', 'island', 'west') and p['name'].split()[-1] in ('stile', 'rail', 'post', 'gable', 'scribe')}); chk('painted_edges_eased_2mm', bv == [0.002], bv)
    left = [q for q in ['Kitchen v7' + s for s in KILL] + KILL_X if bpy.data.objects.get(q)]; chk('old_fitout_gone', not left, left)
    fp1 = fingerprint(); ch = [k for k in fp0 if k in fp1 and fp0[k] != fp1[k] and k not in ALLOW and not k.startswith(PFX)]; gone = [k for k in fp0 if k not in fp1 and k not in LOG['removed'] and not k.startswith(PFX)]
    chk('nothing_else_changed', not ch and not gone, {'changed': ch[:10], 'gone': gone[:10]})
    lt = {o.name: o.data.temperature for o in bpy.data.objects if o.type == 'LIGHT' and (o.name.startswith(PFX) or o.name.startswith('Kitchen v7'))}; chk('lights_2700K', all(v == 2700.0 for v in lt.values()), lt)
    aw = bpy.data.objects['Kitchen arch wall']; js = sorted({round((aw.matrix_world @ v.co).x, 3) for v in aw.data.vertices if 0.3 < v.co.z < 1.0 or abs(v.co.z - SPRING) < 0.01}); chk('arch_opening_2.95', A0 in js and A1 in js, [x for x in js if -3.5 < x < 0.75])
    from mathutils.bvhtree import BVHTree
    bm = bmesh.new(); bm.from_mesh(aw.data); bm.transform(aw.matrix_world); T = BVHTree.FromBMesh(bm); bm.free(); dep = {}
    for n in ('E 60 1', 'W 70 1'):                                                                              # the masonry cores must stay inside the plaster arch wall
        o = bpy.data.objects.get('v8_wallfix Z4-2 kitchen/dining stub ' + n); d = []
        for v in (o.data.vertices if o else ()):
            q = o.matrix_world @ v.co
            if A0 - 0.10 < q.x < A1 + 0.10 and q.z < 2.88: c, nn, _, r = T.find_nearest(q); d.append(r if (q - c).dot(nn) < 0 else -r)
        dep[n] = R(min(d)) if d else None
    chk('cores_inside_arch', all(v is not None and v > 0.001 for v in dep.values()), dep)
    sk = {n: [R(f((o.matrix_world @ v.co).x for v in o.data.vertices)) for f in (min, max)] for n in 'EW' for o in [bpy.data.objects['Kitchen arch – teak skirting ' + n]]}; chk('arch_skirting_on_flat_wall', abs(sk['E'][0] - A1 - 0.03) < 1e-3 and abs(sk['W'][1] - A0 + 0.03) < 1e-3, sk)
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); hits = []
    for z in (0.3, 1.0, 1.9):
        for y in (5.80, 6.25, 6.70):
            h = sc.ray_cast(dg, Vector((-2.45, y, z)), Vector((-1, 0, 0)), distance=1.02 + 0.299)
            if h[0]: hits.append((y, z, h[4].name))
    chk('wet_kitchen_opening_clear', not hits, hits)
    vol = {q: R(sum(np.prod(np.array(p['hi']) - np.array(p['lo'])) for p in PARTS if 'carcass' in p['name'] and p['group'] == q)) for q in ('North run', 'East bank', 'Island', 'West cabinet')}; LOG['measurements']['carcass_volume_m3'] = vol
    items = sorted({p['name'].split()[0] for p in PARTS if p['group'] == 'Objects'}); LOG['measurements']['objects'] = items
    return A

# ================================================================================================ apply
def apply(way=None, save_log=True, strict=True):
    global CZ
    way = (way or os.environ.get('KIT_COLOUR', 'C')).upper(); assert way in COLOUR, 'only colourway C (deep olive) exists: the owner chose it'
    LOG.clear(); LOG.update({'package': 'v9_kitchen', 'colourway': way, 'removed': [], 'removed_this_run': [], 'missing': [], 'modified': [], 'created': [], 'notes': [], 'measurements': {}, 'asserts': {}}); PARTS.clear()
    sc = bpy.context.scene; h = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((-1.5, 6.2, 2.2)), Vector((0, 0, 1)), distance=2.0)
    if h[0] and h[4].name == 'Ceilings': CZ = round(h[1].z, 4)
    LOG['measurements']['ceiling_z'] = CZ; fp0 = fingerprint(); remove_old(); shell()
    M = materials(way); root = new_root(PFX + 'Main kitchen (root)'); objs = []; rng = random.Random(9)
    def grp(name, *fns):
        B = Bat(name)
        for f in fns: f(B)
        objs.extend(B.flush(root, M))
    grp('Skirting', _skirting); grp('North run', _north, _north_glow); grp('Hob', _hob); grp('Hood', _hood)
    B, D = Bat('Plaster band'), Bat('Duct (concealed)'); _band_duct(B, D); objs += B.flush(root, M) + D.flush(root, M)
    grp('Zellige field', _tiles); grp('East bank', _bank); grp('Island', _island, _island_glow, _island_north_glow); grp('West cabinet', _west)
    grp('Stools', *[lambda B, p=p: _stool(B, *p) for p in STOOLS])
    B, O = Bat('Pendants'), Bat('Pendant glass')
    for x, y in PEND: _pendant(B, O, x, y)
    objs += B.flush(root, M); og = O.flush(root, M, 60); objs += og
    for o in og: o.visible_shadow = False                                                                      # the lamp sits inside the opal glass
    aims = []; grp('Ceiling spots', lambda B: aims.extend(_spot(B, x, y, t) for (x, y), t, _ in SPOTS)); grp('Objects', lambda B: _objects(B, rng)); objs += _runner(root, M)
    _lights(root, aims)
    for n, k in (('Kitchen v7 – window frame', 'frame_black'), ('Kitchen v7 – window sill', 'marble')):
        o = bpy.data.objects.get(n)
        if o:
            for i in range(len(o.data.materials)): o.data.materials[i] = M[k]
            LOG['modified'].append(f'{n}: material -> {M[k].name}')
    c = bpy.data.collections.get(COLL) or bpy.data.collections.new(COLL)
    if c.name not in sc.collection.children: sc.collection.children.link(c)
    for o in C.family(root):
        for u in list(o.users_collection): u.objects.unlink(o)
        c.objects.link(o)
    for m in [m for m in bpy.data.materials if m.name.startswith(PFX) and m.users == 0]: bpy.data.materials.remove(m)
    bpy.context.view_layer.update(); LOG['created'] = [o.name for o in C.family(root)]; LOG['asserts'] = checks(fp0); LOG['summary'] = {k: v['ok'] for k, v in LOG['asserts'].items()}
    LOG['measurements']['parts'] = len(PARTS); LOG['measurements']['triangles'] = C.tri_count(C.family(root)); sc['v9_kitchen_applied'] = way
    if save_log: json.dump(LOG, open(LOGF, 'w'), indent=1, default=str)
    log('colourway', way, '| created', len(LOG['created']), '| removed', len(LOG['removed_this_run']), '| parts', len(PARTS), '| tris', LOG['measurements']['triangles']); log('checks', json.dumps(LOG['summary']))
    bad = {k: v['value'] for k, v in LOG['asserts'].items() if not v['ok']}
    if bad: log('FAILED', json.dumps(bad, default=str)[:3000])
    if strict: assert not bad, 'v9_kitchen checks failed: ' + ', '.join(bad)
    return LOG

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a != '--']; nosave = '--nosave' in args; args = [a for a in args if not a.startswith('--')]
    if len(args) > 1 and (os.path.abspath(args[0]) == os.path.abspath(args[1]) or (os.path.exists(args[1]) and os.path.samefile(args[0], args[1]))): sys.exit('refusing to overwrite the input blend')
    bpy.ops.wm.open_mainfile(filepath=args[0]); apply(save_log=False); f1 = fingerprint(); r1 = len(LOG['removed_this_run']); L2 = apply(save_log=False); f2 = fingerprint()
    idem = f1 == f2 and not L2['removed_this_run'] and len(L2['removed']) >= r1; LOG['asserts']['idempotent'] = {'ok': idem, 'value': {'diff': [k for k in set(f1) | set(f2) if f1.get(k) != f2.get(k)][:20]}}; LOG['summary']['idempotent'] = idem; LOG['measurements']['removed_first_run'] = r1
    json.dump(LOG, open(LOGF, 'w'), indent=1, default=str); print('IDEMPOTENT', idem, LOG['asserts']['idempotent']['value'], flush=True); print('SUMMARY', json.dumps(LOG['summary']), flush=True)
    if not nosave and len(args) > 1: bpy.ops.wm.save_as_mainfile(filepath=args[1], compress=True); print('SAVED', args[1])
