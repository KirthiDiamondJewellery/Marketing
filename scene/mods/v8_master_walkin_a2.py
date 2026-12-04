"""v8 MASTER WALK-IN, OPTION A2b (client change Dec 4: "lights on top, wardrobe on either side, not at the end -> small dressing table;
full-length mirror in the room instead of in the walk-in")

    import v8_master_walkin_a2 as A2; A2.apply()                 # on the open blend (run AFTER v8_wallfix)
    python3 v8_master_walkin_a2.py in.blend out.blend             # CLI (never overwrites in.blend)

Design: v8/wardrobe/a2/DESIGN_A2B.md (supersedes DESIGN_A2.md; the A2 build is kept in v8/wardrobe/a2b_work/*_A2_backup.py).
  * the v8_wallfix walk-in is replaced; partition P (100: 75 stud / pocket cassette + 12.5 board each side) at x -2.869..-2.769 with
    the 900 opening O1 (y -6.5275..-5.6275, head 2.40) and a teak POCKET door (reeded glass over a SOLID TEAK fielded panel, no cane);
  * WEST run 580 deep (x -4.799..-4.219, front = W2's west jamb), y -6.510 -> -8.1125: long hang 768 + double hang 768;
  * EAST run 400 deep on the partition's passage face (x -3.269..-2.875, freestanding over the pocket: no fixings into it),
    y -6.5425 -> -8.1125: drawers + worktop + open shelves 736 | shoe shelves + end-on short hang 768;
  * both top bands 2.40-2.90 run the full length (block / notch face -> south wall), bridging the dressing alcove;
  * passage 950 clear (x -4.219..-3.269); the last 1.00 m at the W2 end is a dressing alcove: teak dressing table 950 x 450 (2 drawers,
    brass sabots) on the passage axis under W2, swing mirror on the table, upholstered block-print stool that tucks under;
  * "lights on top": a teak ceiling batten on the passage axis carrying 4 antique-brass cylinder spots (2700 K), hidden 2700 K strips
    behind 25 mm teak lips in both runs; NO wall sconces, no lanterns;
  * the arched full-length mirror moves to the BEDROOM (bedroom face of P, solid zone y -7.62..-8.18, opposite FD1);
  * bed axis BX = -0.96 (east/FD1 side 0.90, west 0.72); bed set, beams, fan, lights, rug, bench follow; block-print textile -> north
    wall under beam 1; SE corner plant -> dressing alcove; no cane anywhere in the master suite joinery or walk-in (headboard panel
    + nightstand cane panels -> linen / teak).
Every object created is named 'v8_walkin_a2 ...' (collection 'v8_walkin_a2'); removed / moved / created names and the checks are
logged to mods/v8_master_walkin_a2.json. Idempotent: a second apply() removes its own objects first and moves the bed only by the
difference to the stored axis."""
import bpy, bmesh, math, os, sys, json, random
import numpy as np
from mathutils import Vector, Matrix

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)
S = os.path.dirname(_HERE)
_TOOLS = os.path.join(S, 'assets', 'tools')
if _TOOLS not in sys.path: sys.path.insert(0, _TOOLS)
import common as C

PFX = 'v8_walkin_a2 '
COLL = 'v8_walkin_a2'
LOGF = os.path.join(_HERE, 'v8_master_walkin_a2.json')
PLAN1 = os.path.join(S, 'out', 'plan_corrected.json')
ROOM = 'Master Bedroom'; WIN = 'Master Walk-in'
LOG = {'package': 'v8_walkin_a2', 'removed': [], 'moved': [], 'created': [], 'notes': [], 'checks': {}, 'probe': {}}

# ------------------------------------------------------------------------------------------------ fixed geometry (scene metres)
H = 2.90                      # ceiling (probed)
XW = -4.819                   # west (bath / shaft) wall face of the walk-in (probed)
YN, YS = -5.4625, -9.1125     # master north / south wall faces
XE, XC = 1.031, 0.981         # east wall face, RCC column face (MZ-12)
NIB = (0.64, -9.0125)
BLKX, BLKY = -3.469, -5.6125  # NW RCC block (MZ-09): x XW..BLKX, y BLKY..YN
SKIM = 0.005                  # lime-plaster skim on the block + notch face (landing north wall = one plaster line)
PX0, PX1 = -2.869, -2.769     # partition P (passage face, bedroom face): 100 = 23 skin + 54 pocket slot + 23 skin
SK = 0.023                    # pocket skin each side
OY0, OY1 = -6.5425, -5.6125   # rough opening O1 (south jamb = pocket mouth, north jamb = block line)
LIN = 0.015                   # O1 teak liners -> 900 clear (y -6.5275..-5.6275)
OH = 2.40                     # head datum (doors, W2, band underside)
POCK = (-6.5425, -7.4925, -7.5425)   # pocket mouth, pocket end, end stud
JB, JF = -4.799, -4.219       # west carcass back (on 20 mm battens), west front (= W2 west jamb)
JY0 = -6.510                  # west run start (98 clear of D1's leaf arc)
YE = -8.1125                  # BOTH runs stop here: the last 1.000 m at the W2 end is the dressing alcove
EBK, EF = PX0 - 0.006, PX0 - 0.400   # east carcass back (6 mm off P: freestanding over the pocket) / east front
EY0 = OY0                     # east run starts on O1's south jamb line
T = 0.022                     # carcass panel
ZB = 2.40                     # top band underside
SH = 2.10                     # common shelf line (top)
W_PANELS = [(-6.510, -6.532), (-7.300, -7.322), (-8.0905, -8.1125)]
W_BAYS = [(-6.532, -7.300), (-7.322, -8.0905)]              # WA long hang 768 | WB double hang 768
E_PANELS = [(-6.5425, -6.5645), (-7.300, -7.322), (-8.0905, -8.1125)]
E_BAYS = [(-6.5645, -7.300), (-7.322, -8.0905)]             # EA drawers + shelves 736 | EB shoes + end-on short hang 768
W2X = (-4.219, -3.619); W2Z = (0.30, 2.40)
XAX = (JF + EF) / 2           # passage axis -3.744
DT = dict(x0=JF, x1=EF, y0=YS + 0.015, d=0.45, ztop=0.76)  # dressing table 950 x 450, top 760, 15 off the wall (clears the skirting)
MIRB = dict(yc=-7.90, half=0.235, z0=0.20, spring=1.78, frame=0.045, proud=0.028)   # bedroom full-length mirror (bedroom face of P)
SPOTS_Y = (-6.06, -6.90, -7.70, -8.82)                       # brass cylinder spots on the passage batten (last one: dressing table)
BATTEN = (0.12, 0.05)         # teak ceiling batten width / depth (bottom 2.853 clears the band doors' 2.834 top edge when open)
BX_OLD, BX = -0.90, -0.96     # bed axis (wall-fix -> A2b)
DOORD = (0.101, 0.977)
D1Y = (-6.412, -5.612)
BED_W, BED_L = 2.04, 2.19

# ------------------------------------------------------------------------------------------------ small helpers
def log(*a):
    s = ' '.join(str(x) for x in a); print('v8_walkin_a2:', s, flush=True)
def _srgb(h):
    h = h.lstrip('#'); v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v)
def _coll():
    c = bpy.data.collections.get(COLL)
    if c is None: c = bpy.data.collections.new(COLL); bpy.context.scene.collection.children.link(c)
    return c
def _own(o):
    """link object (and its children) into the package collection only, log it"""
    for u in list(o.users_collection): u.objects.unlink(o)
    _coll().objects.link(o)
    if o.name not in LOG['created']: LOG['created'].append(o.name)
    for ch in o.children: _own(ch)
    return o
def _family(root):
    out = []; st = [root]
    while st:
        o = st.pop(); out.append(o); st.extend(o.children)
    return out
def _remove_family(root, why):
    fam = _family(root)
    for o in reversed(fam):
        LOG['removed'].append(f'{o.name}  [{why}]'); bpy.data.objects.remove(o, do_unlink=True)
    return len(fam)
def _alive(o):
    try: return o.name in bpy.data.objects
    except ReferenceError: return False
def _wbox(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs))), Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
def _fam_box(root):
    pts = []
    for q in _family(root):
        if q.type in ('MESH', 'CURVE'):
            lo, hi = _wbox(q); pts += [lo, hi]
    if not pts: return None
    return Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))), Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
def _T(x, y, z): return Matrix.Translation((x, y, z))
def _Rz(a): return Matrix.Rotation(a, 4, 'Z')
def _Rx(a): return Matrix.Rotation(a, 4, 'X')
def _Ry(a): return Matrix.Rotation(a, 4, 'Y')
def _P(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')

# ================================================================================================ materials
def _new_mat(name):
    m = bpy.data.materials.get(name)
    if m: return m, False
    m = bpy.data.materials.new(name); m.use_nodes = True; return m, True

def mat_teak():
    """old teak (#8a5a30-#6b4423, satin): scanned teak veneer mapped on per-board UVs in metres (grain along each board's length,
    random offset per board), low-frequency board tone variation, darker in recesses (AO), satin oil coat"""
    m, new = _new_mat(PFX + 'old teak')
    if not new: return m
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _P(m)
    maps = json.load(open(os.path.join(S, 'assets', 'tex', 'teak_veneer', 'maps.json')))
    def img(key, cs):
        im = bpy.data.images.load(maps[key], check_existing=True); im.colorspace_settings.name = cs; return im
    uv = N('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / 1.15, 1 / 0.55, 1.0); L(uv.outputs['UV'], mp.inputs['Vector'])
    td = N('ShaderNodeTexImage'); td.image = img('Diffuse', 'sRGB'); L(mp.outputs[0], td.inputs['Vector'])
    tr = N('ShaderNodeTexImage'); tr.image = img('Rough', 'Non-Color'); L(mp.outputs[0], tr.inputs['Vector'])
    tn = N('ShaderNodeTexImage'); tn.image = img('nor_gl', 'Non-Color'); L(mp.outputs[0], tn.inputs['Vector'])
    # tint: scanned veneer mean (175,129,86) -> old teak mean ~#7c512c (golden mid brown, not red)
    a = _srgb('#7c512c'); b = _srgb('#af8156'); tint = tuple(min(3.0, x / y) for x, y in zip(a, b))
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
    L(td.outputs['Color'], mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1)
    # board-to-board tone: low-frequency noise on the (randomly offset) UVs
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.9; nz.inputs['Detail'].default_value = 0.3; L(uv.outputs['UV'], nz.inputs['Vector'])
    vr = N('ShaderNodeMapRange'); vr.inputs['From Min'].default_value = 0.32; vr.inputs['From Max'].default_value = 0.68
    vr.inputs['To Min'].default_value = 0.86; vr.inputs['To Max'].default_value = 1.10; L(nz.outputs['Fac'], vr.inputs['Value'])
    nz2 = N('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 0.7; nz2.inputs['Detail'].default_value = 0.0; L(uv.outputs['UV'], nz2.inputs['Vector'])
    hr = N('ShaderNodeMapRange'); hr.inputs['To Min'].default_value = 0.49; hr.inputs['To Max'].default_value = 0.512; L(nz2.outputs['Fac'], hr.inputs['Value'])
    hs = N('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.92
    L(mx.outputs[2], hs.inputs['Color']); L(vr.outputs[0], hs.inputs['Value']); L(hr.outputs[0], hs.inputs['Hue'])
    ao = N('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.06; ao.samples = 8
    ar = N('ShaderNodeMapRange'); ar.inputs['To Min'].default_value = 0.70; ar.inputs['To Max'].default_value = 1.0; L(ao.outputs['AO'], ar.inputs['Value'])
    ma = N('ShaderNodeMix'); ma.data_type = 'RGBA'; ma.blend_type = 'MULTIPLY'; ma.inputs[0].default_value = 1.0
    cc = N('ShaderNodeCombineColor'); L(ar.outputs[0], cc.inputs[0]); L(ar.outputs[0], cc.inputs[1]); L(ar.outputs[0], cc.inputs[2])
    L(hs.outputs[0], ma.inputs[6]); L(cc.outputs[0], ma.inputs[7]); L(ma.outputs[2], p.inputs['Base Color'])
    rm = N('ShaderNodeMath'); rm.operation = 'MULTIPLY_ADD'; rm.use_clamp = True; rm.inputs[1].default_value = 0.45; rm.inputs[2].default_value = 0.30
    L(tr.outputs['Color'], rm.inputs[0]); L(rm.outputs[0], p.inputs['Roughness'])
    nm = N('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.35; nm.uv_map = 'UVMap'; L(tn.outputs['Color'], nm.inputs['Color']); L(nm.outputs[0], p.inputs['Normal'])
    p.inputs['Coat Weight'].default_value = 0.10; p.inputs['Coat Roughness'].default_value = 0.32
    return m

def mat_brass():
    """'Antique brass' (house-wide name, same recipe as v7_main_kitchen.antique_brass): patina variation, satin, not mirror gold"""
    m = bpy.data.materials.get('Antique brass')
    if m: return m
    m = bpy.data.materials.new('Antique brass'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _P(m)
    p.inputs['Metallic'].default_value = 1.0
    tc = N('ShaderNodeTexCoord')
    n1 = N('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 60.0; n1.inputs['Detail'].default_value = 4.0; n1.inputs['Roughness'].default_value = 0.6; L(tc.outputs['Object'], n1.inputs['Vector'])
    r = N('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = 0.35; r.color_ramp.elements[0].color = (0.30, 0.20, 0.09, 1)
    r.color_ramp.elements[1].position = 0.65; r.color_ramp.elements[1].color = (0.58, 0.41, 0.19, 1); L(n1.outputs['Fac'], r.inputs[0]); L(r.outputs[0], p.inputs['Base Color'])
    n2 = N('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 25.0; n2.inputs['Detail'].default_value = 3.0; L(tc.outputs['Object'], n2.inputs['Vector'])
    mr = N('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.3; mr.inputs['From Max'].default_value = 0.7
    mr.inputs['To Min'].default_value = 0.28; mr.inputs['To Max'].default_value = 0.45; L(n2.outputs['Fac'], mr.inputs['Value']); L(mr.outputs[0], p.inputs['Roughness'])
    return m

def mat_plain(name, hexc, rough=0.6, metallic=0.0, bump=0.0, bump_scale=300.0, **kw):
    m, new = _new_mat(PFX + name)
    if not new: return m
    p = _P(m); p.inputs['Base Color'].default_value = (*_srgb(hexc), 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metallic
    for k, v in kw.items():
        k = k.replace('_', ' ')
        if k in p.inputs: p.inputs[k].default_value = (*_srgb(v), 1) if 'Color' in k else v
    if bump > 0:
        nt = m.node_tree; tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = bump_scale; n.inputs['Detail'].default_value = 3.0
        b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump; b.inputs['Distance'].default_value = 0.002
        nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs[0], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    return m

def mat_glow(name, strength, hexc='#fff3e0'):
    """warm (2700 K blackbody) emitter, used only for small diffusers / bulbs that are mostly hidden"""
    m, new = _new_mat(PFX + name)
    if not new: return m
    nt = m.node_tree; p = _P(m); p.inputs['Base Color'].default_value = (*_srgb(hexc), 1); p.inputs['Roughness'].default_value = 0.5
    bb = nt.nodes.new('ShaderNodeBlackbody'); bb.inputs['Temperature'].default_value = 2700.0; nt.links.new(bb.outputs[0], p.inputs['Emission Color'])
    p.inputs['Emission Strength'].default_value = strength; return m

def mat_reeded():
    """reeded (fluted) glass: blurred transmission + warm translucency (glows when lit), vertical reeds as bump on object x+y"""
    m, new = _new_mat(PFX + 'reeded glass')
    if not new: return m
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _P(m); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    p.inputs['Base Color'].default_value = (*_srgb('#f6ecd8'), 1); p.inputs['Roughness'].default_value = 0.22
    p.inputs['Transmission Weight'].default_value = 1.0; p.inputs['IOR'].default_value = 1.5
    tc = N('ShaderNodeTexCoord'); sp = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sp.inputs[0])
    ad = N('ShaderNodeMath'); ad.operation = 'ADD'; L(sp.outputs[0], ad.inputs[0]); L(sp.outputs[1], ad.inputs[1])
    cb = N('ShaderNodeCombineXYZ'); L(ad.outputs[0], cb.inputs[0])
    wv = N('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'; wv.wave_profile = 'SIN'; wv.inputs['Scale'].default_value = 42.0
    wv.inputs['Distortion'].default_value = 0.0; L(cb.outputs[0], wv.inputs['Vector'])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.55; bp.inputs['Distance'].default_value = 0.003; L(wv.outputs['Fac'], bp.inputs['Height']); L(bp.outputs[0], p.inputs['Normal'])
    tl = N('ShaderNodeBsdfTranslucent'); tl.inputs['Color'].default_value = (*_srgb('#f4e2c0'), 1); L(bp.outputs[0], tl.inputs['Normal'])
    mx = N('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.42; L(p.outputs[0], mx.inputs[1]); L(tl.outputs[0], mx.inputs[2])
    L(mx.outputs[0], out.inputs['Surface']); return m

def mat_silk(name, hexc, rough=0.32):
    m, new = _new_mat(PFX + 'silk ' + name)
    if not new: return m
    p = _P(m); p.inputs['Base Color'].default_value = (*_srgb(hexc), 1); p.inputs['Roughness'].default_value = max(rough, 0.40)
    p.inputs['Sheen Weight'].default_value = 0.6; p.inputs['Sheen Roughness'].default_value = 0.25; p.inputs['Sheen Tint'].default_value = (*_srgb(hexc), 1)
    p.inputs['Anisotropic'].default_value = 0.5; p.inputs['Specular IOR Level'].default_value = 0.6
    nt = m.node_tree; tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 900.0
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.08; nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs[0], b.inputs['Height']); nt.links.new(b.outputs[0], p.inputs['Normal'])
    return m

def mat_cloth(hexc, fabric='linen'):
    try:
        import soft; return soft._plain_cloth(hexc, fabric)
    except Exception:
        return mat_plain('cloth ' + hexc, hexc, 0.85, bump=0.2, bump_scale=420.0, Sheen_Weight=0.4)

def materials():
    import v5_master as VM
    MV = VM._materials()
    M = dict(teak=mat_teak(), brass=mat_brass(), reeded=mat_reeded(), sand=MV['sand'], mteak=MV['teak'], mirror=MV['mirror'],
             shadow=mat_plain('shadow gap', '#17120d', 0.8), velvet=mat_plain('drawer velvet', '#5a1f22', 0.9, bump=0.15, bump_scale=600.0, Sheen_Weight=0.8),
             diffuser=mat_glow('LED diffuser', 0.3), bulb=mat_glow('bulb', 5.0, '#fff1d6'), opal=mat_glow('opal disc', 0.8, '#f7efe2'),
             leather=mat_plain('leather tan', '#7a4a2a', 0.42, bump=0.25, bump_scale=900.0), leather_dark=mat_plain('leather dark', '#3a2417', 0.4, bump=0.25, bump_scale=900.0),
             muslin=mat_cloth('#d9ccb4', 'cotton'), ivory_linen=mat_cloth('#efe6d4', 'linen'), insole=mat_plain('insole', '#6b4a33', 0.7))
    M['zari'] = mat_plain('zari gold', '#b8914a', 0.38, 0.75, bump=0.25, bump_scale=1400.0)
    M['amber'] = mat_plain('amber glass', '#b8742a', 0.06, Transmission_Weight=1.0, IOR=1.5)
    M['indigo_glaze'] = mat_plain('indigo glaze', '#2c3e66', 0.22, bump=0.08, bump_scale=200.0)
    M['canvas'] = mat_cloth('#e4d8c0', 'cotton')
    M['beam'] = bpy.data.materials.get('Master reclaimed beam') or M['teak']    # same timber as the bedroom ceiling beams
    return M

# ================================================================================================ geometry accumulator (per-board UVs)
class Acc:
    """accumulates parts per material into one bmesh, with metre-scaled UVs along a grain axis and a random UV offset per part
    (so every board of a joined object shows its own figure and tone)"""
    def __init__(self, seed=0):
        self.bm = bmesh.new(); self.uv = self.bm.loops.layers.uv.new('UVMap'); self.mats = []; self.idx = {}; self.rnd = random.Random(seed)
    def _mi(self, m):
        if m.name not in self.idx: self.idx[m.name] = len(self.mats); self.mats.append(m)
        return self.idx[m.name]
    def _finish(self, verts, faces, m, grain, M):
        mi = self._mi(m); off = (self.rnd.random() * 5.0, self.rnd.random() * 5.0)
        nv = [self.bm.verts.new(M @ Vector(v)) for v in verts]; g = 'xyz'.index(grain)
        for f in faces:
            try: bf = self.bm.faces.new([nv[i] for i in f])
            except ValueError: continue
            bf.material_index = mi
            ln = Vector((0, 0, 0)); pts = [Vector(verts[i]) for i in f]
            for k in range(len(pts)): ln += pts[k].cross(pts[(k + 1) % len(pts)])
            ax = max(range(3), key=lambda i: abs(ln[i])); tang = [i for i in range(3) if i != ax]
            if g in tang: ua, va = g, [t for t in tang if t != g][0]
            else: ua, va = tang
            for lp, i in zip(bf.loops, f): lp[self.uv].uv = (verts[i][ua] + off[0], verts[i][va] + off[1])
    def _bm_in(self, tb, m, grain, M):
        tb.verts.index_update(); vv = [tuple(v.co) for v in tb.verts]; ff = [tuple(v.index for v in f.verts) for f in tb.faces]; tb.free()
        self._finish(vv, ff, m, grain, M)
    def box(self, m, x0, x1, y0, y1, z0, z1, grain=None, M=Matrix(), bevel=0.0025, seg=2):
        x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
        if grain is None: grain = 'xyz'[max(range(3), key=lambda i: (x1 - x0, y1 - y0, z1 - z0)[i])]
        vs = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        bev = min(bevel, 0.45 * min(x1 - x0, y1 - y0, z1 - z0)) if bevel > 0 else 0
        if bev < 0.0003: self._finish(vs, fs, m, grain, M); return
        tb = bmesh.new(); tv = [tb.verts.new(v) for v in vs]
        for f in fs: tb.faces.new([tv[i] for i in f])
        bmesh.ops.recalc_face_normals(tb, faces=tb.faces[:])
        bmesh.ops.bevel(tb, geom=list(tb.edges), offset=bev, segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
        self._bm_in(tb, m, grain, M)
    def cyl(self, m, r, z0, z1, M=Matrix(), seg=24, r_top=None, grain='z', bevel=0.0):
        rt = r if r_top is None else r_top
        vs = [(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z0) for i in range(seg)] + \
             [(rt * math.cos(2 * math.pi * i / seg), rt * math.sin(2 * math.pi * i / seg), z1) for i in range(seg)]
        fs = [tuple(range(seg - 1, -1, -1)), tuple(range(seg, 2 * seg))] + [(i, (i + 1) % seg, seg + (i + 1) % seg, seg + i) for i in range(seg)]
        if bevel > 0:
            tb = bmesh.new(); tv = [tb.verts.new(v) for v in vs]
            for f in fs: tb.faces.new([tv[i] for i in f])
            cap = [e for e in tb.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-9]
            bmesh.ops.bevel(tb, geom=cap, offset=min(bevel, 0.45 * min(r, abs(z1 - z0))), segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
            self._bm_in(tb, m, grain, M); return
        self._finish(vs, fs, m, grain, M)
    def lathe(self, m, prof, M=Matrix(), seg=32, caps=True):
        n = len(prof); vs = []
        for i in range(seg):
            a = 2 * math.pi * i / seg; vs += [(r * math.cos(a), r * math.sin(a), z) for r, z in prof]
        fs = []
        for i in range(seg):
            j = (i + 1) % seg
            for q in range(n - 1): fs.append((i * n + q, j * n + q, j * n + q + 1, i * n + q + 1))
        if caps:
            if prof[0][0] > 1e-6: fs.append(tuple(i * n for i in range(seg - 1, -1, -1)))
            if prof[-1][0] > 1e-6: fs.append(tuple(i * n + n - 1 for i in range(seg)))
        self._finish(vs, fs, m, 'z', M)
    def torus(self, m, R, r, M=Matrix(), seg=32, seg2=10, arc=2 * math.pi):
        vs = []; fs = []; n1 = seg + (0 if arc >= 2 * math.pi - 1e-6 else 1)
        for i in range(n1):
            a = arc * i / seg
            for k in range(seg2):
                b = 2 * math.pi * k / seg2; rr = R + r * math.cos(b); vs.append((rr * math.cos(a), rr * math.sin(a), r * math.sin(b)))
        closed = n1 == seg
        for i in range(seg if closed else seg):
            j = (i + 1) % n1
            if not closed and i == n1 - 1: break
            for k in range(seg2): fs.append((i * seg2 + k, j * seg2 + k, j * seg2 + (k + 1) % seg2, i * seg2 + (k + 1) % seg2))
        self._finish(vs, fs, m, 'z', M)
    def mesh(self, m, verts, faces, grain='z', M=Matrix()):
        self._finish(verts, faces, m, grain, M)
    def add_bm(self, tb, m, grain='z', M=Matrix()):
        self._bm_in(tb, m, grain, M)
    def build(self, name, smooth_angle=35):
        me = bpy.data.meshes.new(name); self.bm.normal_update(); self.bm.to_mesh(me); self.bm.free()
        for m in self.mats: me.materials.append(m)
        if smooth_angle:
            for pg in me.polygons: pg.use_smooth = True
            try: me.set_sharp_from_angle(angle=math.radians(smooth_angle))
            except Exception: pass
        o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return _own(o)

def _prism_profile(A, m, pts2, a0, a1, axis='x', grain='z', bevel=0.0):
    """extrude a 2-D polygon pts2 [(u, z)] along `axis` from a0 to a1.  axis 'x': u = world y; axis 'y': u = world x"""
    n = len(pts2)
    area = sum(pts2[i][0] * pts2[(i + 1) % n][1] - pts2[(i + 1) % n][0] * pts2[i][1] for i in range(n))
    if area < 0: pts2 = list(reversed(pts2))
    def P3(u, z, a): return (a, u, z) if axis == 'x' else (u, a, z)
    vs = [P3(u, z, a0) for u, z in pts2] + [P3(u, z, a1) for u, z in pts2]
    fs = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    tb = bmesh.new(); tv = [tb.verts.new(v) for v in vs]
    for f in fs:
        try: tb.faces.new([tv[i] for i in f])
        except ValueError: pass
    bmesh.ops.recalc_face_normals(tb, faces=tb.faces[:])
    if bevel > 0:
        cap = [e for e in tb.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.5]
        bmesh.ops.bevel(tb, geom=cap, offset=bevel, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
    A.add_bm(tb, m, grain)

def _ring_profile(A, m, outer, inner, a0, a1, axis='x', grain='z'):
    """extrude the band between two closed 2-D loops with the same vertex count (frame / ring)"""
    n = len(outer); assert len(inner) == n
    def P3(u, z, a): return (a, u, z) if axis == 'x' else (u, a, z)
    vs = [P3(u, z, a0) for u, z in outer] + [P3(u, z, a0) for u, z in inner] + [P3(u, z, a1) for u, z in outer] + [P3(u, z, a1) for u, z in inner]
    fs = []
    for i in range(n):
        j = (i + 1) % n
        fs.append((i, j, n + j, n + i))                              # front (a0)
        fs.append((2 * n + i, 3 * n + i, 3 * n + j, 2 * n + j))      # back (a1)
        fs.append((i, 2 * n + i, 2 * n + j, j))                      # outer side
        fs.append((n + i, n + j, 3 * n + j, 3 * n + i))              # inner side
    tb = bmesh.new(); tv = [tb.verts.new(v) for v in vs]
    for f in fs:
        try: tb.faces.new([tv[i] for i in f])
        except ValueError: pass
    bmesh.ops.recalc_face_normals(tb, faces=tb.faces[:]); A.add_bm(tb, m, grain)

def _arch_loop(uc, half, z0, spring, n_arc=40, n_side=6):
    """closed loop (u, z), counter-clockwise, no repeated points: up the +u side, over the semicircle, down the -u side, along the bottom"""
    pts = []
    for k in range(n_side): pts.append((uc + half, z0 + (spring - z0) * k / n_side))
    for i in range(n_arc + 1):
        t = math.pi * i / n_arc; pts.append((uc + half * math.cos(t), spring + half * math.sin(t)))
    for k in range(1, n_side + 1): pts.append((uc - half, spring - (spring - z0) * k / n_side))
    for k in range(1, n_side): pts.append((uc - half + 2 * half * k / n_side, z0))
    return pts

# ================================================================================================ scene probing
def _ray(origin, direction, dist=4.0, skip=()):
    dg = bpy.context.evaluated_depsgraph_get(); o = Vector(origin); d = Vector(direction).normalized()
    for _ in range(12):
        hit, loc, nrm, idx, ob, mw = bpy.context.scene.ray_cast(dg, o, d, distance=dist)
        if not hit: return None, None
        if ob.name.startswith(PFX) or any(ob.name.startswith(s) for s in skip) or 'rug' in ob.name.lower() or 'skirting' in ob.name.lower():
            o = loc + d * 1e-4; continue
        return loc, ob.name
    return None, None

def probe():
    global XW, H
    res = {}
    xs = []
    for y in (-7.05, -7.6, -8.4, -8.9):
        for z in (1.2, 2.6):
            p, n = _ray((-4.0, y, z), (-1, 0, 0), skip=('v8_wallfix Master Walk-in',))
            res[f'west y{y} z{z}'] = (round(p.x, 4) if p else None, n)
            if p is not None and abs(p.x - XW) < 0.15: xs.append(p.x)
    if xs: XW = max(xs)
    zs = []
    for x, y in ((-3.7, -7.0), (-4.0, -8.3), (-3.6, -6.0)):
        p, n = _ray((x, y, 1.5), (0, 0, 1)); res[f'ceiling {x},{y}'] = (round(p.z, 4) if p else None, n)
        if p is not None and abs(p.z - H) < 0.1: zs.append(p.z)
    if zs: H = min(zs)
    for x in (-3.40, -4.6):
        p, n = _ray((x, -8.5, 1.2), (0, -1, 0)); res[f'south x{x}'] = (round(p.y, 4) if p else None, n)
    p, n = _ray((-4.3, -6.0, 1.2), (0, 1, 0)); res['block face'] = (round(p.y, 4) if p else None, n)
    p, n = _ray((-3.9, -9.0, 1.2), (0, -1, 0), dist=1.0); res['W2 glass'] = (round(p.y, 4) if p else None, n)
    LOG['probe'] = dict(res, XW=round(XW, 4), H=round(H, 4)); log('probe', LOG['probe'])

# ================================================================================================ 1. clear what A2b replaces
KILL_ROOTS_PREFIX = ('v8_wallfix Master Walk-in – ',)
KILL_ROOTS = ('v8_wallfix Master Bedroom – teak skirting',)
V5_GONE = ('#116', '#117', '#118', '#119', '#120', '#121')

def _is_d1(o):
    if o.type != 'EMPTY' or o.get('opening') != 'door' or 'wall_rect' not in o.keys(): return False
    r = [round(v, 3) for v in o['wall_rect']]
    return abs(r[1] + 7.8125) < 0.01 and abs(r[3] + 5.4625) < 0.01 and abs(r[0] + 5.019) < 0.01

def clear():
    n = 0
    for o in list(bpy.data.objects):
        if not _alive(o): continue
        if o.name.startswith(PFX) and (o.parent is None or not o.parent.name.startswith(PFX)) and not _is_d1(o):
            n += _remove_family(o, 'previous A2/A2b run')
    for o in list(bpy.data.objects):
        if not _alive(o): continue
        top = o.parent is None or o.parent.name == 'Openings' or not (o.parent.name.startswith('v8_wallfix Master Walk-in') or o.parent.name in KILL_ROOTS)
        if (o.name.startswith(KILL_ROOTS_PREFIX) or o.name in KILL_ROOTS) and top:
            n += _remove_family(o, 'A2b replaces the wall-fix walk-in')
    for o in list(bpy.data.objects):
        if not _alive(o): continue
        if o.parent is None and any(k in o.name for k in V5_GONE):
            n += _remove_family(o, 'v5 piece removed (passage / FD1 route)')
    for o in [q for q in bpy.data.objects if _is_d1(q)]:
        if _alive(o): n += _remove_family(o, 'D1 re-hung to open out into the landing')
    # anything else left standing inside the walk-in zone (furniture only; walls / openings / structure untouched)
    for o in list(bpy.data.objects):
        if not _alive(o) or o.parent is not None or o.type not in ('MESH', 'EMPTY'): continue
        nm = o.name
        if any(nm.startswith(p) for p in ('Walls', 'Ceiling', 'Floor', 'Openings', 'Skirting', 'v8_wallfix infill', 'v8_wallfix Door', 'v8_wallfix Window', 'v8_wallfix MZ', 'v8_wallfix solid')): continue
        if 'v8_wallfix' in nm and ('MZ' in nm or 'solid' in nm.lower() or 'RCC' in nm or 'ledge' in nm.lower() or 'duct' in nm.lower()): continue
        if nm.startswith(f'{ROOM} – Plant'): continue                                   # the corner plant is moved, not removed
        b = _fam_box(o)
        if not b: continue
        lo, hi = b
        if hi.x - lo.x > 3 or hi.y - lo.y > 3: continue
        c = (lo + hi) / 2
        if XW - 0.01 < c.x < PX1 - 0.02 and YS < c.y < YN and hi.z < H - 0.05 and lo.z < 1.0 and (hi.x < PX1 + 0.05):
            LOG['notes'].append(f'walk-in zone leftover {nm} box {tuple(round(v, 3) for v in lo)}..{tuple(round(v, 3) for v in hi)}')
            if '#' in nm or nm.startswith(ROOM) or nm.startswith(WIN): n += _remove_family(o, 'left inside the new walk-in zone')
    for o in list(bpy.data.objects):
        if _alive(o) and o.type == 'LIGHT' and o.name.startswith('v8_wallfix Master Walk-in'):
            LOG['removed'].append(o.name + '  [A2b]'); bpy.data.objects.remove(o, do_unlink=True); n += 1
    log('cleared', n, 'objects')

# ================================================================================================ 2. bedroom: bed axis, textile, mirror, plant, no cane
BED_SET = [f'{ROOM} – King bed (antique teak)', f'{ROOM} – Nightstand W', f'{ROOM} – Nightstand E',
           f'v8_wallfix {ROOM} – bedside sconce W', f'v8_wallfix {ROOM} – bedside sconce E', f'v8_wallfix {ROOM} – bedside sconce W light', f'v8_wallfix {ROOM} – bedside sconce E light',
           f'v8_wallfix {ROOM} – teak and cane headboard panel', f'v8_wallfix {ROOM} – terracotta arch panel (south wall)', f'v8_wallfix {ROOM} – end-of-bed bench',
           f'{ROOM} – antique carved door panel', f'v8_wallfix {ROOM} – brass ceiling spot', f'v8_wallfix {ROOM} – carving spot',
           f'{ROOM} – ceiling beam 1', f'{ROOM} – ceiling beam 2', f'{ROOM} – Ceiling fan', f'{ROOM} – Light', f'{ROOM} – Jaipur rug']

def bed_axis():
    """move the bed set by the difference between the stored axis (wall-fix -0.90, or A2's -1.02) and BX"""
    sc = bpy.context.scene; cur = float(sc.get('v8_walkin_a2_bx', BX_OLD)); dx = BX - cur
    if abs(dx) < 1e-6: log('bed axis already at', BX); return
    for n in BED_SET:
        o = bpy.data.objects.get(n)
        if not o: LOG['notes'].append('bed set: missing ' + n); continue
        if o.parent is not None and o.parent.name in BED_SET: continue
        if o.parent is None: o.location.x += dx
        else: o.matrix_world = _T(dx, 0, 0) @ o.matrix_world
        LOG['moved'].append(f'{n}  [bed axis {cur:+.3f} -> {BX:+.3f}]')
    sc['v8_walkin_a2_bx'] = BX; bpy.context.view_layer.update()

def textile_to_north_wall():
    """the antique block-print textile hung on the column face where door D's leaf parks: it moves to the north wall, centred under
    ceiling beam 1 (x = BX - 1.00), z centre 1.52 (seen from the bed; the mirror takes the partition)"""
    o = bpy.data.objects.get(f'{ROOM} – block print textile')
    if not o: LOG['notes'].append('textile missing'); return
    b = _fam_box(o)
    if not b: return
    lo, hi = b; c = (lo + hi) / 2
    if hi.x - lo.x < 0.08:                                       # on an x-facing wall: turn it to face south (-y)
        ang = math.pi / 2 if c.x > -1.0 else -math.pi / 2         # east column face (faces -x) -> +90 deg; partition (faces +x) -> -90 deg
        o.matrix_world = _T(c.x, c.y, 0) @ _Rz(ang) @ _T(-c.x, -c.y, 0) @ o.matrix_world
        bpy.context.view_layer.update(); lo, hi = _fam_box(o); c = (lo + hi) / 2
    elif hi.y - lo.y > 0.08:
        LOG['notes'].append('textile not a flat wall piece; left'); return
    tx = BX - 1.00
    o.matrix_world = _T(tx - c.x, (YN - 0.002) - hi.y, 1.52 - c.z) @ o.matrix_world
    bpy.context.view_layer.update()
    LOG['moved'].append(f'{o.name}  [onto the north wall, x {tx:.3f}, z 1.52 (door D leaf parks on the column face)]')

def plant_to_alcove():
    """the v5 corner plant stood across the SE nib and into the south wall; with the bed at BX it has no room there. It moves into the
    dressing alcove's west recess (x -4.819..-4.219 under the west band), beside W2's daylight"""
    o = bpy.data.objects.get(f'{ROOM} – Plant #122')
    if not o: return
    b = _fam_box(o)
    if not b: return
    lo, hi = b; c = (lo + hi) / 2
    tx, ty = XW + 0.012 + 0.012 + (hi.x - lo.x) / 2, YS + 0.012 + 0.012 + (hi.y - lo.y) / 2
    o.matrix_world = _T(tx - c.x, ty - c.y, -lo.z) @ o.matrix_world; bpy.context.view_layer.update()
    LOG['moved'].append(f'{o.name}  [SE corner (clashed with the nib / south wall) -> dressing alcove west recess ({tx:.3f}, {ty:.3f})]')

def no_cane():
    """no cane / wicker / rattan / straw in the master suite joinery or walk-in: the wall-fix headboard panel's cane insets become the
    bench's olive linen (upholstered panels, hero colour repeated), the nightstands' cane drawer panels become their own teak veneer"""
    olive = bpy.data.materials.get('seat_linen_5f6b3e') or mat_cloth('#5f6b3e', 'linen'); n = 0
    targets = [f'v8_wallfix {ROOM} – teak and cane headboard panel', f'{ROOM} – Nightstand W', f'{ROOM} – Nightstand E']
    for nm in targets:
        o = bpy.data.objects.get(nm)
        if not o: continue
        for q in _family(o):
            if q.type != 'MESH': continue
            teak = next((s.material for s in q.material_slots if s.material and 'wood' in s.material.name.lower()), None)
            for sl in q.material_slots:
                if sl.material and any(k in sl.material.name.lower() for k in ('cane', 'rattan', 'wicker', 'straw')):
                    if q.data.users > 1: q.data = q.data.copy()
                    new = olive if 'headboard' in nm else (teak or M_cache.get('mteak') or olive)
                    LOG['moved'].append(f'{q.name}: material {sl.material.name} -> {new.name}  [no cane in the master suite]'); sl.material = new; n += 1
    log('no-cane swaps', n)
M_cache = {}

def bedroom_mirror(M):
    """full-length mirror in the BEDROOM: bedroom face of P, solid zone (y -7.62..-8.18, south of the pocket end stud -7.5425),
    opposite FD1 (frontal daylight on the user), in the dead-end west bedside aisle (no walkway, no door swing). Arched top (the flat's
    arch language; replaces the walk-in's arched mirror), Master teak frame 45 wide, 28 proud, bead, bonded glass on a teak back"""
    A = Acc(115); yc, half, fw = MIRB['yc'], MIRB['half'], MIRB['frame']; xs = PX1
    inner = _arch_loop(yc, half, MIRB['z0'], MIRB['spring'])
    outer = _arch_loop(yc, half + fw, MIRB['z0'] - fw, MIRB['spring'])
    _ring_profile(A, M['mteak'], outer, inner, xs + 0.001, xs + MIRB['proud'], axis='x', grain='z')
    inner2 = _arch_loop(yc, half - 0.004, MIRB['z0'] + 0.004, MIRB['spring'])
    _ring_profile(A, M['mteak'], inner, inner2, xs + 0.004, xs + MIRB['proud'] - 0.006, axis='x', grain='z')
    _prism_profile(A, M['mirror'], inner, xs + 0.004, xs + 0.010, axis='x')
    _prism_profile(A, M['mteak'], outer, xs + 0.001, xs + 0.004, axis='x')
    o = A.build(PFX + f'{ROOM} – full-length arched mirror (teak)', 30)
    o['spec'] = 'glass 470 x 1815 (arched), frame 560 x 1905, 28 proud, z 155-2060; fixed in the solid zone of P'
    return [o]

# ================================================================================================ 3. architecture: partition, pocket, notch, O1 trims
def architecture(M):
    out = []
    sand = M['sand']; teak = M['teak']
    def wbox(name, x0, x1, y0, y1, z0, z1):
        o = C.box(PFX + name, (x1 - x0, abs(y1 - y0), z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), sand, bevel=0.0015); return _own(o)
    out.append(wbox(f'{WIN} – partition P (solid south)', PX0, PX1, YS, POCK[2], 0, H))
    out.append(wbox(f'{WIN} – partition P pocket skin passage side', PX0, PX0 + SK, POCK[2], OY0, 0, H))
    out.append(wbox(f'{WIN} – partition P pocket skin bedroom side', PX1 - SK, PX1, POCK[2], OY0, 0, H))
    out.append(wbox(f'{WIN} – partition P pocket head', PX0 + SK, PX1 - SK, POCK[2], OY0, OH + 0.03, H))
    out.append(wbox(f'{WIN} – partition P north', PX0, PX1, OY1, YN, 0, H))
    out.append(wbox(f'{WIN} – partition P head over O1', PX0, PX1, OY0, OY1, OH + LIN, H))
    out.append(wbox(f'{WIN} – notch fill (continues the RCC block face)', BLKX, PX0, BLKY, YN, 0, H))
    A = Acc(11)
    A.box(teak, PX0, PX1, OY1 - LIN, OY1, 0, OH + LIN, grain='z', bevel=0.002)                          # north jamb liner
    A.box(teak, PX0, PX1, OY0, OY1, OH, OH + LIN, grain='y', bevel=0.002)                               # head liner
    A.box(teak, PX0, PX0 + SK, OY0, OY0 + LIN, 0, OH, grain='z', bevel=0.002)                           # split south jamb, passage side
    A.box(teak, PX1 - SK, PX1, OY0, OY0 + LIN, 0, OH, grain='z', bevel=0.002)                           # split south jamb, bedroom side
    out.append(A.build(PFX + f'{WIN} – O1 teak liners'))
    B = Acc(12); mt = M['mteak']; aw, ap = 0.070, 0.020                                                  # bedroom face: 70 architrave, 20 proud
    B.box(mt, PX1, PX1 + ap, OY1 - LIN, OY1 - LIN + aw, 0, OH + LIN + aw, grain='z', bevel=0.004)
    B.box(mt, PX1, PX1 + ap, OY0 + LIN - aw, OY0 + LIN, 0, OH + LIN + aw, grain='z', bevel=0.004)
    B.box(mt, PX1, PX1 + ap, OY0 + LIN - aw, OY1 - LIN + aw, OH + LIN, OH + LIN + aw, grain='y', bevel=0.004)
    out.append(B.build(PFX + f'{ROOM} – O1 teak architrave (bedroom face)'))
    return out

def pocket_leaf(M, out_m=0.0):
    """950 x 2380 x 40 teak pocket leaf: stiles 90, top rail 90, lock rail 120 at ~1.0, bottom rail 160; reeded glass above, a SOLID
    old-teak fielded (raised) panel below on both faces (no cane), recessed aged-brass flush pulls + edge pull.
    Local frame: leaf centred on the partition line x, leading edge at y = 0, the leaf runs to y = -0.95 (into the pocket); bottom z = 0.008."""
    teak, brass = M['teak'], M['brass']; Wl, Hl, t = 0.950, 2.380, 0.040; st, tr, lr, br = 0.090, 0.090, 0.120, 0.160; zl = 1.00
    A = Acc(21); y0, y1 = -Wl, 0.0; x0, x1 = -t / 2, t / 2; z0 = 0.0
    A.box(teak, x0, x1, y1 - st, y1, z0, Hl, grain='z', bevel=0.003)
    A.box(teak, x0, x1, y0, y0 + st, z0, Hl, grain='z', bevel=0.003)
    for za, zb in ((z0, br), (zl - lr / 2, zl + lr / 2), (Hl - tr, Hl)):
        A.box(teak, x0 + 0.001, x1 - 0.001, y0 + st - 0.001, y1 - st + 0.001, za, zb, grain='y', bevel=0.003)
    for za, zb in ((br, zl - lr / 2), (zl + lr / 2, Hl - tr)):
        for s in (-1, 1):
            xf = s * (t / 2 - 0.004)
            A.box(teak, xf - 0.006, xf + 0.006, y0 + st, y0 + st + 0.012, za, zb, grain='z', bevel=0.003)
            A.box(teak, xf - 0.006, xf + 0.006, y1 - st - 0.012, y1 - st, za, zb, grain='z', bevel=0.003)
            A.box(teak, xf - 0.006, xf + 0.006, y0 + st, y1 - st, za, za + 0.012, grain='y', bevel=0.003)
            A.box(teak, xf - 0.006, xf + 0.006, y0 + st, y1 - st, zb - 0.012, zb, grain='y', bevel=0.003)
    # lower panel: 18 mm solid teak, with a raised field (bevelled, 5 proud) on each face
    za, zb = br, zl - lr / 2
    A.box(teak, -0.009, 0.009, y0 + st, y1 - st, za, zb, grain='z', bevel=0)
    for s in (-1, 1):
        A.box(teak, s * 0.009, s * 0.014, y0 + st + 0.045, y1 - st - 0.045, za + 0.045, zb - 0.045, grain='z', bevel=0.005, seg=3)
    A.box(M['reeded'], -0.004, 0.004, y0 + st, y1 - st, zl + lr / 2, Hl - tr, grain='z', bevel=0)
    for s in (-1, 1):
        A.box(M['shadow'], s * (t / 2 - 0.003) - 0.003, s * (t / 2 - 0.003) + 0.003, -0.080, -0.040, zl - 0.09, zl + 0.09, grain='z', bevel=0.002)
        A.box(brass, s * (t / 2) - 0.0015, s * (t / 2) + 0.0015, -0.086, -0.034, zl + 0.088, zl + 0.098, grain='y', bevel=0.0012)
        A.box(brass, s * (t / 2) - 0.0015, s * (t / 2) + 0.0015, -0.086, -0.034, zl - 0.098, zl - 0.088, grain='y', bevel=0.0012)
        A.box(brass, s * (t / 2) - 0.0015, s * (t / 2) + 0.0015, -0.086, -0.078, zl - 0.090, zl + 0.090, grain='z', bevel=0.0012)
        A.box(brass, s * (t / 2) - 0.0015, s * (t / 2) + 0.0015, -0.042, -0.034, zl - 0.090, zl + 0.090, grain='z', bevel=0.0012)
    A.box(brass, -0.008, 0.008, -0.002, 0.001, zl - 0.05, zl + 0.05, grain='z', bevel=0.001)
    o = A.build(PFX + f'{WIN} – pocket door leaf')
    o.location = ((PX0 + PX1) / 2, OY0 + LIN + out_m, 0.008); o['pocket_mouth_y'] = OY0 + LIN; o['clear_north_y'] = OY1 - LIN
    return o

# ================================================================================================ 4. D1 re-hung (opens OUT into the landing)
def rehang_d1():
    import v8_wallfix as WF
    P1 = json.load(open(PLAN1)); w19 = P1['walls'][19]
    op = next((o for o in w19['openings'] if o['type'] == 'door'), None)
    if not op: LOG['notes'].append('D1 not in plan_corrected wall 19'); return None
    w = dict(w19); w['rect'] = [w19['rect'][0], w19['rect'][1], XW, w19['rect'][3]]
    o2 = dict(op); o2['swing'] = 1
    piece = WF.build_opening(P1, w, o2)
    for q in _family(piece):
        q.name = q.name.replace('v8_wallfix ', PFX, 1)
        if q.name not in LOG['created']: LOG['created'].append(q.name)
    piece['wall_rect'] = list(w19['rect']); piece['a2'] = 'D1 opens out, parks on the RCC block face'
    bpy.context.view_layer.update(); return piece

# ================================================================================================ 5. joinery (s = +1: west run, front faces +x;  s = -1: east run, front faces -x)
def _shelf(A, M, xb, xf, yb, ya, ztop, s=1):
    """22 mm open shelf + 25 mm deep front lip (hides the LED channel) flush with the run front"""
    teak = M['teak']
    A.box(teak, xb, xf - s * 0.003, yb + 0.0005, ya - 0.0005, ztop - 0.022, ztop, grain='y', bevel=0.002)
    A.box(teak, xf - s * 0.022, xf, yb + 0.0005, ya - 0.0005, ztop - 0.047, ztop, grain='y', bevel=0.003)
    A.box(M['brass'], xf - s * 0.048, xf - s * 0.030, yb + 0.03, ya - 0.03, ztop - 0.034, ztop - 0.022, grain='y', bevel=0.001)
    A.box(M['diffuser'], xf - s * 0.045, xf - s * 0.033, yb + 0.032, ya - 0.032, ztop - 0.036, ztop - 0.034, grain='y', bevel=0)

def _rail(A, brass, xr, ya, yb, zr):
    """oval aged-brass wardrobe rail (30 x 15) along y with end sockets on the bay panels"""
    L = (ya - yb) - 0.004
    tb = bmesh.new(); bmesh.ops.create_cone(tb, cap_ends=True, cap_tris=False, segments=20, radius1=1.0, radius2=1.0, depth=L)
    bmesh.ops.scale(tb, vec=(0.0075, 0.015, 1.0), verts=tb.verts)
    A.add_bm(tb, brass, 'z', _T(xr, (ya + yb) / 2, zr) @ _Rx(math.pi / 2))
    for y, s in ((ya, -1), (yb, 1)):
        A.cyl(brass, 0.022, 0, 0.012, M=_T(xr, y, zr) @ _Rx(s * -math.pi / 2), seg=20, bevel=0.003)

def _band_door(A, M, xf, ya, yb, za, zb, knob_side=1, s=1):
    """frame-and-panel door, front plane xf facing s*x: 60 stiles/rails, panel set back 8 mm with a bevelled raise, brass knob low"""
    teak = M['teak']; fr = 0.060; t = 0.020
    A.box(teak, xf - s * t, xf, yb, yb + fr, za, zb, grain='z', bevel=0.0025)
    A.box(teak, xf - s * t, xf, ya - fr, ya, za, zb, grain='z', bevel=0.0025)
    A.box(teak, xf - s * t, xf, yb + fr - 0.001, ya - fr + 0.001, za, za + fr, grain='y', bevel=0.0025)
    A.box(teak, xf - s * t, xf, yb + fr - 0.001, ya - fr + 0.001, zb - fr, zb, grain='y', bevel=0.0025)
    A.box(teak, xf - s * t, xf - s * 0.008, yb + fr, ya - fr, za + fr, zb - fr, grain='y', bevel=0.006, seg=3)
    yk = (ya - fr / 2) if knob_side < 0 else (yb + fr / 2)
    A.lathe(M['brass'], [(0.004, 0.0), (0.006, 0.006), (0.005, 0.016), (0.014, 0.024), (0.015, 0.030), (0.010, 0.034), (0.0, 0.035)], M=_T(xf, yk, za + 0.09) @ _Ry(s * math.pi / 2), seg=18)

def _top_band(A, M, xb, xf, yb0, yb1, sec_lines, s, lip_from):
    """closed cupboard band ZB..H from yb0 (north) to yb1 (south): carcass bottom + back, end panels, pairs of doors per section
    (hinged at the section lines, knobs at the meeting stiles), 25 mm lip under the front (hides a strip), crown scribed to the ceiling"""
    teak = M['teak']; bt = 0.012
    A.box(teak, xb, xf, yb1, yb0, ZB, ZB + T, grain='y', bevel=0.002)
    A.box(teak, xb, xb + s * bt, yb1 + 0.001, yb0 - 0.001, ZB + T, H, grain='y', bevel=0)
    A.box(teak, xb, xf - s * 0.020, yb0 - 0.020, yb0, ZB, H, grain='z', bevel=0.0015)
    A.box(teak, xb, xf - s * 0.020, yb1, yb1 + 0.020, ZB, H, grain='z', bevel=0.0015)
    A.box(teak, xf - s * 0.021, xf + s * 0.002, yb1, lip_from, ZB - 0.025, ZB + 0.003, grain='y', bevel=0.003)
    secs = list(zip([yb0] + sec_lines, sec_lines + [yb1]))
    for si, (sa, sb) in enumerate(secs):
        sa_ = sa - (0.020 if si == 0 else 0.0); sb_ = sb + (0.020 if si == len(secs) - 1 else 0.0)
        dw = (sa_ - sb_) / 2
        for k in range(2):
            ya = sa_ - k * dw; yb = ya - dw
            _band_door(A, M, xf, ya - 0.004, yb + 0.004, ZB + 0.004, H - 0.066, knob_side=(1 if k == 0 else -1), s=s)
    A.box(teak, xf - s * 0.010, xf + s * 0.022, yb1, yb0, H - 0.046, H, grain='y', bevel=0.004)
    A.box(teak, xf - s * 0.010, xf + s * 0.012, yb1, yb0, H - 0.062, H - 0.046, grain='y', bevel=0.003)
    return [(sa - sb) for sa, sb in secs]

def _flush_pull(A, M, xf, yc, zc, s=1):
    """recessed antique-brass flush pull (100 x 26): dark recess + 2 mm brass rim -> nothing snags in the 950 passage"""
    A.box(M['shadow'], xf - s * 0.007, xf + s * 0.0004, yc - 0.046, yc + 0.046, zc - 0.010, zc + 0.010, grain='y', bevel=0.002)
    for (y0, y1, z0, z1) in ((yc - 0.050, yc + 0.050, zc + 0.010, zc + 0.014), (yc - 0.050, yc + 0.050, zc - 0.014, zc - 0.010),
                             (yc - 0.050, yc - 0.046, zc - 0.010, zc + 0.010), (yc + 0.046, yc + 0.050, zc - 0.010, zc + 0.010)):
        A.box(M['brass'], xf - s * 0.0005, xf + s * 0.0018, y0, y1, z0, z1, grain='y', bevel=0.0008)

def joinery_west(M):
    teak, brass, sh = M['teak'], M['brass'], M['shadow']
    A = Acc(31); xb, xf = JB, JF; bt = 0.012
    A.box(teak, xb, xb + bt, YE + 0.001, JY0 - 0.001, 0.10, ZB, grain='z', bevel=0)                   # warm teak back
    for i, (ya, yb) in enumerate(W_PANELS):
        z0 = 0.0 if i in (0, len(W_PANELS) - 1) else 0.10
        A.box(teak, xb, xf, yb, ya, z0, ZB, grain='z', bevel=0.0025)
    for (ya, yb) in (W_PANELS[0], W_PANELS[-1]):                                                    # returns to the wall (batten / cavity gap)
        A.box(teak, XW + 0.001, xb + 0.001, yb, ya, 0.0, ZB, grain='z', bevel=0.0015)
    yi0, yi1 = W_PANELS[0][1], W_PANELS[-1][0]
    A.box(teak, xb + bt, xf - 0.050, yi1, yi0, 0.0, 0.10, grain='y', bevel=0.002)                    # recessed plinth
    A.box(sh, xf - 0.051, xf - 0.049, yi1, yi0, 0.0, 0.004, grain='y', bevel=0)
    for (ya, yb) in W_BAYS:
        A.box(teak, xb + bt, xf, yb, ya, 0.10, 0.122, grain='y', bevel=0.002)                        # base board
        _shelf(A, M, xb + bt, xf, yb, ya, SH, 1)                                                     # bag shelf 2.10 (lip + strip)
    xr = (xb + xf) / 2 + 0.01
    _rail(A, brass, xr, W_BAYS[0][0], W_BAYS[0][1], 1.98)                                            # WA long hang
    _rail(A, brass, xr, W_BAYS[1][0], W_BAYS[1][1], 1.98)                                            # WB double hang
    _rail(A, brass, xr, W_BAYS[1][0], W_BAYS[1][1], 1.03)
    mids = [(a + b) / 2 for a, b in W_PANELS]
    secs = _top_band(A, M, xb, xf, BLKY - SKIM, YS, mids, 1, JY0)
    for yv in (-6.95, -7.70):                                                                          # brass grille vents (cavity)
        A.box(brass, xf - 0.052, xf - 0.049, yv - 0.15, yv + 0.15, 0.03, 0.07, grain='y', bevel=0.001)
    o = A.build(PFX + f'{WIN} – teak storage run (west wall)'); o['band_sections'] = [round(v, 4) for v in secs]
    return [o]

def joinery_east(M):
    """400-deep run on the partition's passage face: own 12 mm teak back, stands 6 mm off P on its own plinth; fixed only to the floor,
    a ceiling batten in the band and the solid zone of P south of the pocket end stud (no fixings into the pocket skins)"""
    teak, brass, sh = M['teak'], M['brass'], M['shadow']
    A = Acc(32); xb, xf = EBK, EF; bt = 0.012; s = -1
    A.box(teak, xb - bt, xb, YE + 0.001, EY0 - 0.001, 0.0, ZB, grain='z', bevel=0)                    # back (full height, own)
    for i, (ya, yb) in enumerate(E_PANELS):
        z0 = 0.0 if i in (0, len(E_PANELS) - 1) else 0.10
        A.box(teak, xf, xb - bt, yb, ya, z0, ZB, grain='z', bevel=0.0025)
    yi0, yi1 = E_PANELS[0][1], E_PANELS[-1][0]
    A.box(teak, xf + 0.050, xb - bt, yi1, yi0, 0.0, 0.10, grain='y', bevel=0.002)
    A.box(sh, xf + 0.049, xf + 0.051, yi1, yi0, 0.0, 0.004, grain='y', bevel=0)
    for (ya, yb) in E_BAYS:
        A.box(teak, xf, xb - bt, yb, ya, 0.10, 0.122, grain='y', bevel=0.002)
    xi = xb - bt                                                                                       # inside face of the back
    # ---- EA: 4 drawers (flush fronts, recessed brass pulls), teak worktop 930, open shelves 1320 / 1710 / 2100
    (ya, yb) = E_BAYS[0]
    for (za, zb) in ((0.125, 0.385), (0.388, 0.648), (0.651, 0.789), (0.792, 0.927)):
        A.box(teak, xf, xf + 0.020, yb + 0.003, ya - 0.003, za, zb, grain='y', bevel=0.003)
        A.box(sh, xf + 0.020, xf + 0.021, yb + 0.003, ya - 0.003, za, zb, grain='y', bevel=0)         # drawer box line in the gap
        _flush_pull(A, M, xf, (ya + yb) / 2, za + (zb - za) * 0.62, s)
    A.box(teak, xf, xi, yb + 0.0005, ya - 0.0005, 0.930, 0.960, grain='y', bevel=0.006, seg=3)        # worktop (flush: passage stays 950)
    for zt in (1.32, 1.71, SH):
        _shelf(A, M, xi, xf, yb, ya, zt, s)
    # ---- EB: 5 shoe levels (base 122 + shelves 290 / 460 / 630 / 800, brass shoe rods), shelf 1000, end-on short hang 1980, shelf 2100
    (ya, yb) = E_BAYS[1]
    for zt in (0.29, 0.46, 0.63, 0.80):
        A.box(teak, xf + 0.003, xi, yb + 0.0005, ya - 0.0005, zt - 0.018, zt, grain='y', bevel=0.002)
    for zt in (0.122, 0.29, 0.46, 0.63, 0.80):
        A.cyl(brass, 0.005, -(ya - yb) / 2 + 0.0005, (ya - yb) / 2 - 0.0005, M=_T(xf + 0.016, (ya + yb) / 2, zt + 0.030) @ _Rx(math.pi / 2), seg=12)
    _shelf(A, M, xi, xf, yb, ya, 1.00, s)
    _shelf(A, M, xi, xf, yb, ya, SH, s)
    yc = (ya + yb) / 2                                                                                 # end-on rail (front-to-back) on two drops
    for xd in (xf + 0.035, xi - 0.025):
        A.box(brass, xd - 0.006, xd + 0.006, yc - 0.006, yc + 0.006, 1.975, SH - 0.022, grain='z', bevel=0.002)
    A.cyl(brass, 0.0095, 0, (xi - 0.025) - (xf + 0.030), M=_T(xf + 0.030, yc, 1.98) @ _Ry(math.pi / 2), seg=16, bevel=0.002)
    mids = [(a + b) / 2 for a, b in E_PANELS]
    secs = _top_band(A, M, xb, xf, BLKY - SKIM, YS, mids, s, BLKY - SKIM)
    o = A.build(PFX + f'{WIN} – teak storage run (east, on the partition)'); o['band_sections'] = [round(v, 4) for v in secs]
    return [o]

# ================================================================================================ 6. garments, sarees, shoes, folded knits, bags
def _saree_bm(W, L, rs):
    bm = bmesh.new(); nu, nv = 16, 24; r = 0.018
    ph = rs.rand(4) * 6.28; amp = rs.uniform(0.008, 0.014)
    def prof(s):
        a = 0.42; b = 0.58
        if s < a: t = s / a; return (r + 0.006 + 0.022 * (1 - t) ** 1.5, -L * (1 - t))
        if s > b: t = (s - b) / (1 - b); return (-(r + 0.006 + 0.018 * t ** 1.5), -L * 0.94 * t)
        t = (s - a) / (b - a) * math.pi; return (r * math.cos(t) + 0.004 * math.cos(t), r * math.sin(t) + 0.002)
    V = {}
    for i in range(nu):
        u = -1 + 2 * i / (nu - 1); x = u * W / 2
        for j in range(nv):
            s = j / (nv - 1); y, z = prof(s); hang = abs(z) / L
            y += math.copysign(1, y if abs(y) > 1e-6 else 1) * amp * hang * (math.sin(u * 7 + ph[0]) + 0.5 * math.sin(u * 15 + ph[1]))
            xx = x * (1 + 0.04 * hang)
            V[i, j] = bm.verts.new((xx, y, z))
    border = []
    for i in range(nu - 1):
        for j in range(nv - 1):
            bm.faces.new((V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]))
            s = (j + 0.5) / (nv - 1); border.append(s < 0.07 or s > 0.95)
    return bm, border

def _hanger(A, M, xr, y, zr, W, bar=False):
    teak = M['teak']
    for s in (-1, 1):
        A.box(teak, -W * 0.20 - 0.002, W * 0.20 + 0.002, -0.0055, 0.0055, -0.008, 0.008, grain='x', bevel=0.003,
              M=_T(xr + s * W * 0.20 * 0.97, y, zr - 0.050) @ _Ry(-s * 0.26))
    if bar: A.cyl(teak, 0.007, -W * 0.40, W * 0.40, M=_T(xr, y, zr - 0.050) @ _Ry(math.pi / 2), seg=12)
    # brass hook: stem up to just under the oval rail (15 x 30), then round it at R 19.5 (wire 2.2 -> 2 mm clear of the brass)
    pts = [(0.0, -0.034), (0.0, -0.0195)] + [(0.0195 * math.sin(t), 0.0195 * math.cos(t)) for t in np.linspace(math.pi, -0.7, 10)]
    for p0, p1 in zip(pts, pts[1:]):
        a = Vector((xr + p0[0], y, zr + p0[1])); b = Vector((xr + p1[0], y, zr + p1[1])); d = b - a
        if d.length < 1e-6: continue
        rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        A.cyl(M['brass'], 0.0022, 0, d.length, M=_T(*a) @ rot, seg=6)

def _hang(mb, rs, slots, zr, idx, kinds, n_target, Wr=(0.38, 0.42), endon=False):
    """garments on teak-stained hangers along a rail. slots: (u0, u1, fixed) - rail runs along y (u = y, fixed = x) or, endon, along x
    (u = x, fixed = y; the garments face the passage)"""
    import v5_master as VM
    u0, u1, fx = slots; yy = u0 - 0.05 if not endon else u0 + 0.035; k = 0
    step = (abs(u1 - u0) - 0.08) / max(1, n_target)
    while k < n_target:
        kind = kinds[k % len(kinds)]; W = rs.uniform(*Wr); Lg = {'shirt': rs.uniform(0.70, 0.76), 'kurta': rs.uniform(0.98, 1.05), 'blouse': rs.uniform(0.52, 0.58)}[kind]
        Tg = rs.uniform(0.03, 0.05); mi = idx[min(len(idx) - 1, int(k * len(idx) / n_target))]
        rs.normal(0, 0.004)                                                         # (kept for the seed sequence) hooks sit centred on the rail
        if endon: Mx = _T(yy, fx, zr - 0.045) @ _Rz(math.pi / 2 + rs.normal(0, 0.03))
        else: Mx = _T(fx, yy, zr - 0.045) @ _Rz(rs.normal(0, 0.035))
        mb.add_bm(VM._garment_bm('shirt' if kind == 'blouse' else kind, W, Lg, Tg, rs.randint(1 << 30)), mi, Mx)
        for s in (-1, 1):
            bmh = bmesh.new(); bmesh.ops.create_cube(bmh, size=1.0); bmesh.ops.scale(bmh, vec=(W * 0.40, 0.011, 0.016), verts=bmh.verts)
            bmesh.ops.bevel(bmh, geom=list(bmh.edges), offset=0.004, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
            bmesh.ops.translate(bmh, vec=(s * W * 0.20, 0, 0), verts=bmh.verts)
            mb.add_bm(bmh, 1, Mx @ Matrix.Translation((0, 0, -0.022)) @ Matrix.Rotation(-s * 0.30, 4, 'Y'))
        rh = 0.0195 if not endon else 0.0140                                        # oval rail 15 x 30 / round end-on rail D 19; wire 2.2
        hook = [Vector((0, 0, -0.02)), Vector((0, 0, 0.045 - rh))] + [Vector((rh * math.sin(t), 0, 0.045 + rh * math.cos(t))) for t in np.linspace(math.pi, -0.7, 10)]
        mb.sweep([Mx @ p for p in hook], 0.0022, 2, seg=6)
        yy = yy - step * rs.uniform(0.85, 1.1) if not endon else yy + step * rs.uniform(0.85, 1.1); k += 1

def garments(M, rs):
    import v5_master as VM
    out = []; xr = (JB + JF) / 2 + 0.01
    # ---- WA: sarees on saree hangers (60 % full) + two muslin garment covers for heavy lehengas, colour graded N->S
    (ya, yb) = W_BAYS[0]; A = Acc(61)
    y = ya - 0.07
    for k in range(2):
        bm = VM._garment_bm('kurta', rs.uniform(0.50, 0.54), rs.uniform(1.20, 1.28), rs.uniform(0.07, 0.085), rs.randint(1 << 20))
        A.add_bm(bm, M['muslin'], 'z', _T(xr + rs.normal(0, 0.004), y, 1.98 - 0.045) @ _Rz(rs.normal(0, 0.03)))
        _hanger(A, M, xr, y, 1.98, 0.42); y -= 0.095
    sarees = [('#5e1f27', 'maroon'), ('#9a5262', 'dusty rose'), ('#a8703a', 'ochre'), ('#3b5546', 'bottle green'), ('#2f3a55', 'indigo')]
    y -= 0.02
    for k, (hx, nm) in enumerate(sarees):
        W = 0.40; L = rs.uniform(0.52, 0.60)
        bm, border = _saree_bm(W, L, rs); bmb = bm.copy()
        bmesh.ops.delete(bm, geom=[f for f, b in zip(bm.faces, border) if b], context='FACES')
        bmesh.ops.delete(bmb, geom=[f for f, b in zip(bmb.faces, border) if not b], context='FACES')
        Mx = _T(xr + rs.normal(0, 0.004), y, 1.98 - 0.050) @ _Rz(rs.normal(0, 0.03))
        A.add_bm(bm, mat_silk(nm, hx), 'z', Mx); A.add_bm(bmb, M['zari'], 'z', Mx)
        _hanger(A, M, xr, y, 1.98, 0.42, bar=True)
        y -= rs.uniform(0.072, 0.085)
        if y < yb + 0.05: break
    out.append(A.build(PFX + f'{WIN} – sarees and lehenga covers (west WA)', 50))
    # ---- WB: double hang, colour graded (ivory -> sand -> rust -> indigo), ~60 % full
    (ya, yb) = W_BAYS[1]; mb = VM.MB()
    pal_top = ['#f3ede2', '#e6d6bb', '#d9c2a0', '#c9a27e', '#9a6650', '#7a4232', '#3f4a2a', '#2b3f63']
    pal_low = ['#efe6d6', '#c8b08c', '#7a5a3c', '#4a3a2c', '#2f3440']
    pal_end = ['#a8452c', '#d9a441', '#1f5f5b', '#efe3c8', '#7a2e3a']                    # blouses: the walk-in's clash (madder / saffron / peacock)
    mats = [M['mteak'], M['mteak'], M['brass'], M['mteak']] + [mat_cloth(c, 'cotton' if i % 2 else 'linen') for i, c in enumerate(pal_top + pal_low + pal_end)]
    i_top = list(range(4, 4 + len(pal_top))); i_low = list(range(4 + len(pal_top), 4 + len(pal_top) + len(pal_low)))
    i_end = list(range(4 + len(pal_top) + len(pal_low), 4 + len(pal_top) + len(pal_low) + len(pal_end)))
    _hang(mb, rs, (ya - 0.005, yb + 0.005, xr), 1.98, i_top, ['shirt'], 8)
    _hang(mb, rs, (ya - 0.005, yb + 0.005, xr), 1.03, i_low, ['shirt'], 6)
    # ---- EB: end-on short hang (blouses / short kurtis) facing the passage
    (ea, eb) = E_BAYS[1]
    _hang(mb, rs, (EF + 0.03, EBK - 0.04, (ea + eb) / 2), 1.98, i_end, ['blouse'], 5, Wr=(0.36, 0.40), endon=True)
    o = mb.build(PFX + f'{WIN} – double hang (WB) and end-on short hang (EB)', mats, angle=50); out.append(_own(o))
    return out

def _shoe_bm(kind, L, Wd, side, rs):
    n = 36; pts = []
    for i in range(n):
        t = 2 * math.pi * i / n; c, s = math.cos(t), math.sin(t)
        x = L / 2 * c; w = Wd / 2 * s * (0.70 + 0.30 * max(0.0, c) ** 0.7 - 0.10 * max(0.0, -c))
        if kind == 'jutti' and c > 0.6: x += L * 0.05 * ((c - 0.6) / 0.4) ** 3; w *= 1 - 0.55 * ((c - 0.6) / 0.4) ** 2
        pts.append((x, w))
    parts = []
    def slab(z0, z1, shrink=1.0, role='sole'):
        bm = bmesh.new(); a = [bm.verts.new((x * shrink, y * shrink, z0)) for x, y in pts]; b = [bm.verts.new((x * shrink, y * shrink, z1)) for x, y in pts]
        bm.faces.new(a[::-1]); bm.faces.new(b)
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        e = [ed for ed in bm.edges if len(ed.link_faces) == 2 and ed.calc_face_angle(0) > 0.6]
        bmesh.ops.bevel(bm, geom=e, offset=min(0.003, (z1 - z0) * 0.4), segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
        parts.append((bm, role))
    st = 0.012 if kind != 'kolhapuri' else 0.016
    slab(0.0, st, 1.0, 'sole'); slab(st, st + 0.002, 0.94, 'insole')
    if kind in ('jutti', 'loafer'):
        xcut = -L * (0.05 if kind == 'jutti' else 0.20); hgt = 0.045 if kind == 'jutti' else 0.058
        bm = bmesh.new(); rings = []
        for k, (zf, sf) in enumerate(((0.0, 1.0), (0.35, 0.98), (0.7, 0.86), (1.0, 0.55))):
            ring = []
            for x, y in pts:
                xx = max(x, xcut); yy = y * sf * (1.0 if x >= xcut else max(0.25, 1 - (xcut - x) / (0.12 * L)))
                ring.append(bm.verts.new((xx * (0.98 + 0.02 * sf), yy, st + hgt * zf * (0.55 + 0.45 * max(0.0, min(1.0, (xx - xcut) / (0.35 * L)))))))
            rings.append(ring)
        for r0, r1 in zip(rings, rings[1:]):
            for i in range(n): bm.faces.new((r0[i], r0[(i + 1) % n], r1[(i + 1) % n], r1[i]))
        try: bm.faces.new(rings[-1])
        except ValueError: pass
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        parts.append((bm, 'upper'))
        if kind == 'jutti':
            bm2 = bmesh.new(); bmesh.ops.create_uvsphere(bm2, u_segments=16, v_segments=8, radius=1.0)
            bmesh.ops.scale(bm2, vec=(0.05, Wd * 0.33, 0.012), verts=bm2.verts); bmesh.ops.translate(bm2, vec=(L * 0.22, 0, st + hgt * 0.80), verts=bm2.verts)
            parts.append((bm2, 'trim'))
    else:
        for (x0, x1, y0, y1, zt) in ((L * 0.06, L * 0.14, -Wd * 0.40, Wd * 0.40, 0.030), (-L * 0.06, L * 0.02, -Wd * 0.46, Wd * 0.46, 0.036)):
            bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(x1 - x0, y1 - y0, 0.004), verts=bm.verts)
            bmesh.ops.translate(bm, vec=((x0 + x1) / 2, (y0 + y1) / 2, st + zt), verts=bm.verts)
            for v in bm.verts: v.co.z -= 0.022 * (2 * v.co.y / (y1 - y0)) ** 2
            parts.append((bm, 'upper'))
    return parts

def shoes(M, rs):
    """jutti row on the base of the long-hang bay (WA) + the EB shoe shelves (sparse, toes to the passage)"""
    A = Acc(71)
    sets = {'jutti': (0.245, 0.085, {'sole': M['leather_dark'], 'upper': mat_silk('jutti maroon', '#6e1c24', 0.45), 'insole': M['insole'], 'trim': M['zari']}),
            'jutti2': (0.24, 0.083, {'sole': M['leather_dark'], 'upper': mat_silk('jutti saffron', '#c8862a', 0.45), 'insole': M['insole'], 'trim': M['zari']}),
            'loafer': (0.270, 0.095, {'sole': M['leather_dark'], 'upper': M['leather'], 'insole': M['insole'], 'trim': M['brass']}),
            'loafer2': (0.265, 0.093, {'sole': M['leather_dark'], 'upper': M['leather_dark'], 'insole': M['insole'], 'trim': M['brass']}),
            'kolhapuri': (0.255, 0.092, {'sole': M['leather'], 'upper': M['leather'], 'insole': mat_plain('kolhapuri insole', '#9a6a3e', 0.6), 'trim': M['brass']})}
    def pair(kind, x_toe, y, z, toe_dir):
        L, Wd, mm = sets[kind]; k = kind.rstrip('2')
        for s in (-1, 1):
            parts = _shoe_bm(k, L, Wd, s, rs)
            Mx = _T(x_toe - toe_dir * (L / 2 + 0.01) + rs.normal(0, 0.004), y + s * (Wd / 2 + 0.010), z) @ _Rz((0 if toe_dir > 0 else math.pi) + rs.normal(0, 0.04))
            for bm, role in parts: A.add_bm(bm, mm[role], 'x', Mx)
    (ya, yb) = W_BAYS[0]; y = ya - 0.14
    for kind in ('jutti', 'kolhapuri', 'jutti2'):
        pair(kind, JF - 0.04, y, 0.122, +1); y -= 0.25
    (ya, yb) = E_BAYS[1]; xt = EF + 0.035                                                        # toes just behind the brass rod
    layout = {0.122: ['loafer', 'loafer2'], 0.29: ['jutti', 'kolhapuri', 'jutti2'], 0.46: ['loafer2', 'jutti'], 0.63: ['kolhapuri'], 0.80: ['jutti2', 'loafer']}
    for z, kinds in layout.items():
        n = len(kinds); gap = (ya - yb) / n
        for i, kind in enumerate(kinds):
            pair(kind, xt, ya - gap * (i + 0.5), z, -1)
    return [A.build(PFX + f'{WIN} – shoes (WA base, EB shelves)', 40)]

def shelf_styling(M, rs):
    """curated, sparse - one or two things per shelf, no cane / straw: folded knits, a brass-bound teak box, a leather valet tray with a
    silk scarf and a brass bowl, one structured leather bag, one lidded canvas box"""
    import v5_master as VM
    A = Acc(81); (ea, eb) = E_BAYS[0]; xc = (EF + EBK) / 2 - 0.01
    knit = [('#e9dfcc', 'linen'), ('#c9b28d', 'linen'), ('#7f8a5a', 'cotton'), ('#8e5f48', 'cotton'), ('#3b4a63', 'cotton'), ('#efe9de', 'linen')]
    def stack(x, yc, z0, cols):
        zz = z0
        for i, (hx, fb) in enumerate(cols):
            th = rs.uniform(0.034, 0.046)
            bm = VM._folded_bm(0.30 + rs.uniform(-0.01, 0.01), 0.30 + rs.uniform(-0.015, 0.01), th, rs.randint(1 << 20))
            A.add_bm(bm, mat_cloth(hx, fb), 'x', _T(x + rs.normal(0, 0.005), yc + rs.normal(0, 0.006), zz + th / 2) @ _Rz(rs.normal(0, 0.02)))
            zz += th
    stack(xc, ea - 0.20, 1.32, knit[:3])
    stack(xc, eb + 0.21, 1.71, knit[3:5])
    # 1.32 right: antique brass-bound teak box (the curated object of the run)
    cx, cy, z = xc, eb + 0.20, 1.32
    A.box(M['teak'], cx - 0.12, cx + 0.12, cy - 0.14, cy + 0.14, z, z + 0.13, grain='y', bevel=0.006)
    for dy in (-0.10, 0.10):
        A.box(M['brass'], cx - 0.122, cx + 0.122, cy + dy - 0.009, cy + dy + 0.009, z + 0.002, z + 0.132, grain='z', bevel=0.002)
    # worktop: leather valet tray + folded silk scarf + small brass bowl
    cx, cy, z = EF + 0.17, (ea + eb) / 2 + 0.08, 0.960
    A.box(M['leather_dark'], cx - 0.12, cx + 0.12, cy - 0.17, cy + 0.17, z, z + 0.006, grain='y', bevel=0.003)
    for (x0, x1, y0, y1) in ((cx - 0.12, cx + 0.12, cy - 0.17, cy - 0.158), (cx - 0.12, cx + 0.12, cy + 0.158, cy + 0.17), (cx - 0.12, cx - 0.108, cy - 0.17, cy + 0.17), (cx + 0.108, cx + 0.12, cy - 0.17, cy + 0.17)):
        A.box(M['leather_dark'], x0, x1, y0, y1, z, z + 0.035, grain='y', bevel=0.003)
    bm = VM._folded_bm(0.16, 0.20, 0.012, 77); A.add_bm(bm, mat_silk('scarf', '#3a4560'), 'x', _T(cx + 0.01, cy - 0.04, z + 0.012))
    A.lathe(M['brass'], [(0.0, 0.0), (0.045, 0.0), (0.058, 0.012), (0.062, 0.028), (0.056, 0.029), (0.052, 0.014), (0.0, 0.006)], M=_T(cx, cy - 0.27, z), seg=28)
    # WA bag shelf: one structured tan leather bag; WB bag shelf: one lidded canvas storage box with a leather pull
    xw = (JB + JF) / 2 + 0.03
    (ya, yb) = W_BAYS[0]; cx, cy, z = xw - 0.03, ya - 0.30, SH
    A.box(M['leather'], cx - 0.08, cx + 0.08, cy - 0.17, cy + 0.17, z, z + 0.21, grain='y', bevel=0.025, seg=3)   # handle top 2.375 < band 2.40
    A.torus(M['leather'], 0.06, 0.007, M=_T(cx, cy, z + 0.205) @ _Rz(math.pi / 2) @ _Rx(math.pi / 2), seg=20, seg2=8, arc=math.pi)
    (ya, yb) = W_BAYS[1]; cx, cy = xw - 0.04, yb + 0.24
    A.box(M['canvas'], cx - 0.17, cx + 0.17, cy - 0.15, cy + 0.15, z, z + 0.20, grain='y', bevel=0.012, seg=3)
    A.box(M['canvas'], cx - 0.175, cx + 0.175, cy - 0.155, cy + 0.155, z + 0.18, z + 0.215, grain='y', bevel=0.010, seg=3)
    A.box(M['leather_dark'], cx + 0.175, cx + 0.181, cy - 0.04, cy + 0.04, z + 0.17, z + 0.19, grain='y', bevel=0.002)
    # EB 1.00 shelf: folded dupattas (the walk-in's clash colours), short stack
    stack((EF + EBK) / 2 - 0.02, (E_BAYS[1][0] + E_BAYS[1][1]) / 2 + 0.17, 1.00, [('#a8452c', 'cotton'), ('#1f5f5b', 'cotton'), ('#d9a441', 'linen')])
    return [A.build(PFX + f'{WIN} – shelf styling (sparse)', 45)]

# ================================================================================================ 7. dressing alcove: table, swing mirror, stool, blind
def _tleg(A, m, x, y, z0, z1, w0, w1):
    """tapered square leg, w0 at the foot -> w1 at the top, centred at (x, y)"""
    a, b = w0 / 2, w1 / 2
    vs = [(x - a, y - a, z0), (x + a, y - a, z0), (x + a, y + a, z0), (x - a, y + a, z0), (x - b, y - b, z1), (x + b, y - b, z1), (x + b, y + b, z1), (x - b, y + b, z1)]
    fs = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    A.mesh(m, vs, fs, 'z')

def dressing_table(M, rs):
    """old-teak dressing table 950 x 450 x 760 on the passage axis under W2 (its ends line up with both run fronts): 30 top with a
    softened nose, 110 apron with two drawers (recessed knobs), knee clearance 620 in the middle, tapered legs on antique-brass sabots.
    Daylight from W2 falls straight on the sitter's face; the 330 x 480 swing mirror (brass pivots, teak posts) is the only thing in
    front of the glass (about 12 % of it)."""
    teak, brass = M['teak'], M['brass']; A = Acc(141)
    x0, x1 = DT['x0'] + 0.002, DT['x1'] - 0.002; y0 = DT['y0']; y1 = y0 + DT['d']; zt = DT['ztop']; za = zt - 0.030 - 0.110
    A.box(teak, x0, x1, y0, y1, zt - 0.030, zt, grain='x', bevel=0.006, seg=3)
    leg = 0.045
    for (lx, ly) in ((x0 + 0.035, y0 + 0.035), (x1 - 0.035, y0 + 0.035), (x0 + 0.035, y1 - 0.035), (x1 - 0.035, y1 - 0.035)):
        _tleg(A, teak, lx, ly, 0.040, zt - 0.030, 0.030, leg)
        _tleg(A, brass, lx, ly, 0.0, 0.040, 0.033, 0.032)                                            # brass sabot (toe cap)
    A.box(teak, x0 + 0.020, x1 - 0.020, y0 + 0.020, y1 - 0.024, za, zt - 0.030, grain='x', bevel=0.002)   # apron / drawer box
    dw = 0.31
    for xa, xb in ((x0 + 0.06, x0 + 0.06 + dw), (x1 - 0.06 - dw, x1 - 0.06)):
        A.box(teak, xa, xb, y1 - 0.024, y1 - 0.006, za + 0.012, zt - 0.042, grain='x', bevel=0.003)
        A.lathe(brass, [(0.0035, 0.0), (0.005, 0.005), (0.004, 0.012), (0.011, 0.019), (0.012, 0.024), (0.008, 0.028), (0.0, 0.029)],
                M=_T((xa + xb) / 2, y1 - 0.006, (za + zt - 0.030) / 2) @ _Rx(-math.pi / 2), seg=16)
    A.box(teak, x0 + 0.06 + dw + 0.02, x1 - 0.06 - dw - 0.02, y1 - 0.026, y1 - 0.016, za + 0.025, zt - 0.055, grain='x', bevel=0.003)  # centre bead panel
    # swing-mirror stand: teak base, two turned posts with brass finials
    xc, ym = XAX, y0 + 0.075; zb0 = zt; zb1 = zt + 0.028
    A.box(teak, xc - 0.215, xc + 0.215, ym - 0.055, ym + 0.055, zb0, zb1, grain='x', bevel=0.006, seg=3)
    for sx in (-1, 1):
        A.lathe(teak, [(0.016, 0.0), (0.016, 0.012), (0.011, 0.020), (0.012, 0.10), (0.009, 0.30), (0.010, 0.36), (0.008, 0.40), (0.0, 0.40)],
                M=_T(xc + sx * 0.188, ym, zb1), seg=16)
        A.lathe(brass, [(0.0, 0.0), (0.008, 0.002), (0.010, 0.010), (0.007, 0.020), (0.0, 0.024)], M=_T(xc + sx * 0.188, ym, zb1 + 0.40), seg=14)
        A.cyl(brass, 0.006, 0, 0.026, M=_T(xc + sx * 0.188 - sx * 0.010, ym, zb1 + 0.25) @ _Ry(-sx * math.pi / 2), seg=12)   # pivot pin
        A.lathe(brass, [(0.0, 0.0), (0.010, 0.0), (0.012, 0.006), (0.006, 0.012), (0.0, 0.013)], M=_T(xc + sx * 0.188 + sx * 0.010, ym, zb1 + 0.25) @ _Ry(sx * math.pi / 2), seg=14)
    # styling: small antique brass tray with two amber glass bottles; an indigo-glazed lidded pot
    tx, ty = x0 + 0.17, y0 + 0.20
    A.lathe(brass, [(0.0, 0.0), (0.095, 0.0), (0.105, 0.010), (0.108, 0.016), (0.102, 0.016), (0.096, 0.004), (0.0, 0.004)], M=_T(tx, ty, zt), seg=36)
    for (bx_, by_, h_) in ((tx - 0.03, ty + 0.01, 0.11), (tx + 0.04, ty - 0.02, 0.085)):
        A.lathe(M['amber'], [(0.0, 0.0), (0.026, 0.0), (0.028, 0.006), (0.028, h_ * 0.70), (0.012, h_ * 0.82), (0.010, h_ * 0.92), (0.0, h_ * 0.92)], M=_T(bx_, by_, zt + 0.004), seg=24)
        A.cyl(brass, 0.011, zt + 0.004 + h_ * 0.92, zt + 0.004 + h_, M=_T(bx_, by_, 0), seg=16, bevel=0.002)
    px_, py_ = x1 - 0.15, y0 + 0.17
    A.lathe(M['indigo_glaze'], [(0.0, 0.0), (0.040, 0.0), (0.055, 0.030), (0.052, 0.070), (0.040, 0.085), (0.0, 0.085)], M=_T(px_, py_, zt), seg=32)
    A.lathe(brass, [(0.0, 0.085), (0.006, 0.085), (0.007, 0.100), (0.0, 0.104)], M=_T(px_, py_, zt), seg=12)
    out = [A.build(PFX + f'{WIN} – dressing table (teak, brass sabots)', 35)]
    # the swing mirror (own object, pivots on the pins at zb1 + 0.25, tilted back 8 degrees)
    B = Acc(142); half, fw, zg0, spr = 0.140, 0.022, -0.200, 0.100
    inner = _arch_loop(0.0, half, zg0, spr); outer = _arch_loop(0.0, half + fw, zg0 - fw, spr)
    _ring_profile(B, M['teak'], outer, inner, -0.012, 0.012, axis='y', grain='z')
    _prism_profile(B, M['mirror'], inner, 0.002, 0.008, axis='y')
    _prism_profile(B, M['teak'], outer, -0.012, -0.007, axis='y')
    o = B.build(PFX + f'{WIN} – dressing table swing mirror', 30)
    o.matrix_world = _T(xc, ym, zb1 + 0.25) @ _Rx(math.radians(8.0)); out.append(o)
    return out

def stool(M):
    """dressing stool 440 x 320, seat 460: teak frame on tapered legs with brass sabots, upholstered top in a madder-ground hand-block
    print (the walk-in's one print accent; shares the madder of the dhurrie runner), shown half tucked under the table"""
    teak, brass = M['teak'], M['brass']; A = Acc(151)
    w, d, zs = 0.44, 0.32, 0.46; xc = XAX; yc = DT['y0'] + DT['d'] + 0.11
    x0, x1, y0, y1 = xc - w / 2, xc + w / 2, yc - d / 2, yc + d / 2
    for (lx, ly) in ((x0 + 0.03, y0 + 0.03), (x1 - 0.03, y0 + 0.03), (x0 + 0.03, y1 - 0.03), (x1 - 0.03, y1 - 0.03)):
        _tleg(A, teak, lx, ly, 0.035, zs - 0.07, 0.026, 0.036)
        _tleg(A, brass, lx, ly, 0.0, 0.035, 0.029, 0.028)
    A.box(teak, x0 + 0.012, x1 - 0.012, y0 + 0.012, y1 - 0.012, zs - 0.12, zs - 0.07, grain='x', bevel=0.003)     # seat rail box
    A.box(teak, x0 + 0.03, x1 - 0.03, y0 + 0.03, y1 - 0.03, 0.14, 0.16, grain='x', bevel=0.002)                   # stretcher shelf
    out = [A.build(PFX + f'{WIN} – dressing stool frame', 35)]
    try:
        import soft
        ip, tile = soft._print_image('block', '#a8452c', '#efe3c8')
        cl = soft._cloth_mat('soft_' + os.path.splitext(os.path.basename(ip))[0] + '_cotton', fabric='cotton', image=ip, img_tile=(tile, tile))
    except Exception as e:
        LOG['notes'].append('stool print ' + repr(e)[:120]); cl = mat_cloth('#a8452c', 'cotton')
    B = Acc(152); t, rad = 0.075, 0.026
    tb = bmesh.new(); bmesh.ops.create_cube(tb, size=1.0); bmesh.ops.subdivide_edges(tb, edges=list(tb.edges), cuts=6, use_grid_fill=True)
    cw, cd = w - 0.004, d - 0.004; half = Vector((cw / 2, cd / 2, t / 2))
    for v in tb.verts:
        q = Vector((v.co.x * cw, v.co.y * cd, v.co.z * t)); inner = Vector(tuple(max(-half[i] + rad, min(half[i] - rad, q[i])) for i in range(3))); dv = q - inner
        if dv.length > 1e-9: q = inner + dv.normalized() * rad
        if q.z > 0: q.z += 0.006 * (1 - (2 * q.x / cw) ** 2) * (1 - (2 * q.y / cd) ** 2)
        v.co = q
    B.add_bm(tb, cl, 'x', _T(xc, yc, zs - 0.07 + t / 2 + 0.0008))
    out.append(B.build(PFX + f'{WIN} – dressing stool cushion (madder block print)', 60))
    return out

def roman_blind(M):
    """ivory unlined linen roman blind, face-fixed above W2, raised to show the light: teak-capped cassette at 2.42-2.475, three folds"""
    A = Acc(101); lin = M['ivory_linen']; x0, x1 = W2X[0] + 0.010, W2X[1]; yb = YS + 0.004      # 10 clear of the west band's side
    A.box(M['teak'], x0, x1, yb, yb + 0.045, OH + 0.020, OH + 0.075, grain='x', bevel=0.004)
    zt = OH + 0.020; zfold = [0.095, 0.085, 0.080]; z = zt
    A.box(lin, x0 + 0.004, x1 - 0.004, yb + 0.012, yb + 0.016, z - 0.06, z, grain='x', bevel=0)
    z -= 0.06
    for k, fh in enumerate(zfold):
        n = 16; prof = []
        for i in range(n + 1):
            t = i / n; prof.append((yb + 0.016 + (0.030 + 0.006 * k) * math.sin(math.pi * t) ** 0.8, z - fh * t))
        verts = []; faces = []; nx = 18
        for ix in range(nx + 1):
            xx = x0 + 0.004 + (x1 - x0 - 0.008) * ix / nx; sag = 0.004 * math.sin(math.pi * ix / nx)
            for yy, zz in prof: verts.append((xx, yy + sag, zz - sag * 0.5))
        for ix in range(nx):
            for i in range(n): a = ix * (n + 1) + i; faces.append((a, a + 1, a + n + 2, a + n + 1))
        A.mesh(lin, verts, faces, 'x'); z -= fh
    A.box(M['teak'], x0 + 0.010, x1 - 0.010, yb + 0.016, yb + 0.030, z - 0.012, z, grain='x', bevel=0.003)
    return [A.build(PFX + f'{WIN} – W2 roman blind (ivory linen)', 60)]

# ================================================================================================ 8. lights on top + hidden in-cabinet light
def _light(name, kind, loc, energy, size=0.05, sx=None, sy=None, rot=(0, 0, 0), hidden=True, spot=None):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy
    try: ld.use_temperature = True; ld.temperature = 2700; ld.color = (1, 1, 1)
    except Exception: ld.color = (1.0, 0.71, 0.42)
    if kind in ('POINT', 'SPOT'): ld.shadow_soft_size = size
    if kind == 'SPOT' and spot: ld.spot_size = math.radians(spot[0]); ld.spot_blend = spot[1]
    if kind == 'AREA': ld.shape = 'RECTANGLE'; ld.size = sx or size; ld.size_y = sy or size
    o = bpy.data.objects.new(name, ld); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
    if hidden:
        try: o.visible_camera = False; o.visible_glossy = False
        except Exception: pass
    return _own(o)

def ceiling_lights(M, lights):
    """'lights on top': a 120 x 50 teak batten (same reclaimed timber as the bedroom beams) on the passage axis, wall to wall
    (block-face skim -> south wall over W2's lintel), wiring inside it; four antique-brass cylinder spots (dia 62, 2700 K, CRI 95, 7 W,
    40 deg), straight down over the landing and passage, the last one over the dressing table tilted 15 deg back towards the sitter's face"""
    A = Acc(131); w, d = BATTEN; br = M['brass']
    y0, y1 = YS, BLKY - SKIM; zb = H - d
    A.box(M['beam'], XAX - w / 2, XAX + w / 2, y0, y1, zb, H, grain='y', bevel=0.004)
    for k, ys in enumerate(SPOTS_Y):
        tilt = math.radians(15.0) if k == len(SPOTS_Y) - 1 else 0.0
        A.cyl(br, 0.034, zb - 0.008, zb, M=_T(XAX, ys, 0), seg=32, bevel=0.002)                     # canopy
        A.cyl(br, 0.006, zb - 0.030, zb - 0.008, M=_T(XAX, ys, 0), seg=12)                          # stem
        Mc = _T(XAX, ys, zb - 0.036) @ _Rx(tilt)
        A.cyl(br, 0.012, -0.006, 0.006, M=Mc @ _Ry(math.pi / 2), seg=14)                            # knuckle
        A.cyl(br, 0.031, -0.130, -0.004, M=Mc, seg=36, bevel=0.002)                                 # cylinder body
        A.cyl(br, 0.033, -0.134, -0.126, M=Mc, seg=36, bevel=0.0015)                                # rim bead
        A.cyl(M['shadow'], 0.027, -0.1352, -0.1342, M=Mc, seg=32)                                   # black baffle in the mouth
        A.cyl(M['bulb'], 0.011, -0.1358, -0.1350, M=Mc, seg=20)                                     # warm lens
        p = Mc @ Vector((0, 0, -0.140))
        lights.append(_light(PFX + f'{WIN} – ceiling spot {k + 1} light', 'SPOT', tuple(p), 14.0 if k == len(SPOTS_Y) - 1 else 20.0,
                             size=0.02, rot=(tilt, 0, 0), spot=(58.0, 0.55)))
    return [A.build(PFX + f'{WIN} – ceiling batten + brass cylinder spots', 40)]

def strips(lights):
    """hidden 2700 K strip light: area lights in the channels behind the 25 mm lips (the glow, not the tape, is seen)"""
    for i, (ya, yb) in enumerate(W_BAYS):
        lights.append(_light(PFX + f'{WIN} – in-bay strip west {"AB"[i]}', 'AREA', (JF - 0.040, (ya + yb) / 2, SH - 0.036), 8.0, sx=0.02, sy=ya - yb - 0.06,
                             rot=(0, math.radians(12), 0)))
    (ya, yb) = E_BAYS[0]
    for zt, e in ((SH, 4.0), (1.71, 3.0), (1.32, 3.0)):
        lights.append(_light(PFX + f'{WIN} – in-bay strip east A z{zt:.2f}', 'AREA', (EF + 0.040, (ya + yb) / 2, zt - 0.036), e, sx=0.02, sy=ya - yb - 0.06, rot=(0, math.radians(-12), 0)))
    (ya, yb) = E_BAYS[1]
    for zt, e in ((SH, 5.0), (1.00, 3.0)):
        lights.append(_light(PFX + f'{WIN} – in-bay strip east B z{zt:.2f}', 'AREA', (EF + 0.040, (ya + yb) / 2, zt - 0.036), e, sx=0.02, sy=ya - yb - 0.06, rot=(0, math.radians(-12), 0)))
    lights.append(_light(PFX + f'{WIN} – night route toe-kick (PIR, off)', 'AREA', (EF + 0.06, (E_BAYS[0][0] + E_BAYS[0][1]) / 2, 0.012), 0.0, sx=0.02, sy=0.70, rot=(0, math.radians(180), 0)))

def runner(M):
    out = []
    try:
        import soft
        rn = soft.make_rug(PFX + f'{WIN} – dhurrie runner', 0.60, 1.40, pattern='dhurrie', colors=['#e6d8bf', '#9a4a32', '#6b7a4a', '#c9a46a'], thickness=0.008, fringe=0.035, seed=17)
        rn.location = (XAX, -7.33, 0.0); out.append(_own(rn))
    except Exception as e: LOG['notes'].append('runner ' + repr(e)[:150])
    return out

def skirting(M):
    """walk-in skirting in old teak (90 x 12): landing north wall (D1's parked leaf -> P), landing west wall (D1 jamb -> run), and the
    three walls of the dressing alcove; bedroom skirting regenerated for the new partition with the wall-fix profile (Master teak)"""
    A = Acc(121); teak = M['teak']; Hs, Ts = 0.090, 0.012
    d1 = next((o for o in bpy.data.objects if _is_d1(o)), None); xleaf = -4.0
    if d1:
        for q in _family(d1):
            if q.name.endswith(' leaf'): lo2, hi2 = _wbox(q); xleaf = hi2.x
    yN = BLKY - SKIM
    runs = [('x', yN, -1, xleaf + 0.012, PX0), ('y', XW, 1, D1Y[0] - 0.002, JY0),
            ('y', XW, 1, YS, YE), ('x', YS, 1, XW, PX0), ('y', PX0, -1, YS, YE)]
    for ax, c, s, u0, u1 in runs:
        u0, u1 = sorted((u0, u1))
        if u1 - u0 < 0.03: continue
        if ax == 'x': A.box(teak, u0, u1, c + s * Ts if s < 0 else c, c if s < 0 else c + Ts, 0, Hs, grain='x', bevel=0.003)
        else: A.box(teak, c + s * Ts if s < 0 else c, c if s < 0 else c + Ts, u0, u1, 0, Hs, grain='y', bevel=0.003)
    out = [A.build(PFX + f'{WIN} – teak skirting')]
    import v8_wallfix as WF
    xp0, xp1 = BX - 1.435, BX + 1.435; ao0, ao1 = OY0 + LIN - 0.070, OY1 - LIN + 0.070
    runs_b = [('x', YN, -1, PX1, DOORD[0]), ('y', XC, -1, YN, -6.95), ('x', -6.95, -1, XC, XE), ('y', XE, -1, -8.9625, NIB[1]), ('x', NIB[1], 1, NIB[0], XE),
              ('y', NIB[0], -1, NIB[1], YS), ('x', YS, 1, xp1 + 0.016, NIB[0]), ('x', YS, 1, PX1, xp0 - 0.016), ('y', PX1, 1, YS, ao0), ('y', PX1, 1, ao1, YN)]
    o = WF._skirting({'teak': M['mteak']}, _coll(), runs_b, PFX + f'{ROOM} – teak skirting'); out.append(_own(o))
    return out

def block_skim(M):
    """5 mm lime-plaster skim on the RCC block's landing face and the notch fill: the landing's north wall is one plaster line from
    the bath wall to P"""
    o = C.box(PFX + f'{WIN} – lime plaster skim on the RCC block + notch face', (PX0 - XW, SKIM, H), ((XW + PX0) / 2, BLKY - SKIM / 2, H / 2), M['sand'])
    return _own(o)

# ================================================================================================ checks
def _ray_d(origin, direction, dist=4.0, skip=('rug', 'runner')):
    dg = bpy.context.evaluated_depsgraph_get(); o0 = Vector(origin); o = o0.copy(); d = Vector(direction).normalized()
    for _ in range(24):
        hit, loc, nrm, idx, ob, mw = bpy.context.scene.ray_cast(dg, o, d, distance=dist)
        if not hit: return None, None
        if any(k in ob.name.lower() for k in skip): o = loc + d * 1e-4; continue
        return round((loc - o0).length, 4), ob.name
    return None, None

def _bvh(o, shrink=0.0015):
    """world-space BVH of a family with every mesh ISLAND shrunk 1.5 mm about its own box centre, so parts that only TOUCH (a shoe on
    its shelf, a carcass on a wall line, a cushion on its rail) are not counted; anything still intersecting penetrates > ~1.5 mm"""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for q in _family(o):
        if q.type != 'MESH': continue
        qe = q.evaluated_get(dg); me = qe.to_mesh()
        n = len(me.vertices); ws = [q.matrix_world @ v.co for v in me.vertices]
        par = list(range(n))
        def find(i):
            while par[i] != i: par[i] = par[par[i]]; i = par[i]
            return i
        for e in me.edges:
            a_, b_ = find(e.vertices[0]), find(e.vertices[1])
            if a_ != b_: par[a_] = b_
        roots = [find(i) for i in range(n)]; isl = {}
        for i, r in enumerate(roots): isl.setdefault(r, []).append(i)
        vs = [None] * n
        for r, idx in isl.items():
            lo = [min(ws[i][k] for i in idx) for k in range(3)]; hi = [max(ws[i][k] for i in idx) for k in range(3)]
            c = [(lo[k] + hi[k]) / 2 for k in range(3)]; f = [max(0.0, 1 - shrink / max(1e-4, (hi[k] - lo[k]) / 2)) for k in range(3)]
            for i in idx: vs[i] = Vector(tuple(c[k] + (ws[i][k] - c[k]) * f[k] for k in range(3)))
        ps = [tuple(p.vertices) for p in me.polygons]
        qe.to_mesh_clear()
        if ps: out.append(BVHTree.FromPolygons(vs, ps, epsilon=0.0))
    return out

def checks():
    bpy.context.view_layer.update(); cl = {}; issues = []
    get = lambda n: _fam_box(bpy.data.objects[n]) if n in bpy.data.objects else None
    # ---------------- bedroom
    bed = get(f'{ROOM} – King bed (antique teak)'); bench = get(f'v8_wallfix {ROOM} – end-of-bed bench')
    if bed:
        lo, hi = bed; cl['bed box (x0 y0 x1 y1)'] = [round(v, 3) for v in (lo.x, lo.y, hi.x, hi.y)]
        cl['bed west side -> P bedroom face (>=0.60)'] = round(lo.x - PX1, 3)
        cl['bed east side -> east wall (FD1 route >=0.90)'] = round(XE - hi.x, 3)
        r = [_ray_d((hi.x + 0.01, y, 0.6), (1, 0, 0)) for y in (-7.1, -7.5, -7.9)]
        cl['bed east side -> FD1 sheer curtain face (soft)'] = min(v[0] + 0.01 for v in r if v[0] is not None) if any(v[0] for v in r) else None
        cl['bed clear of door D swing'] = bool(hi.x < DOORD[0] or hi.y < YN - (DOORD[1] - DOORD[0]))
        if cl['bed west side -> P bedroom face (>=0.60)'] < 0.60: issues.append(('clearance', 'bed west side < 0.60'))
        if cl['bed east side -> east wall (FD1 route >=0.90)'] < 0.895: issues.append(('clearance', 'bed east side < 0.90'))
    if bench:
        lo, hi = bench; cl['bench -> north wall (route D -> O1, >=0.90)'] = round(YN - hi.y, 3); cl['bench box'] = [round(v, 3) for v in (lo.x, lo.y, hi.x, hi.y)]
        if YN - hi.y < 0.90: issues.append(('clearance', 'bench band < 0.90'))
    for side in ('W', 'E'):
        b = get(f'{ROOM} – Nightstand {side}')
        if not b: continue
        lo, hi = b; cl[f'nightstand {side} x'] = [round(lo.x, 3), round(hi.x, 3)]
        if side == 'W': cl['nightstand W -> P'] = round(lo.x - PX1, 3)
        else:
            cl['nightstand E -> SE nib (x 0.64, y <= -9.0125)'] = round(NIB[0] - hi.x, 3)
            if hi.x > NIB[0] and lo.y < NIB[1]: issues.append(('collision', 'nightstand E hits the SE nib'))
    # door D sector (hinge at the east jamb, R = leaf width, into the room)
    R = DOORD[1] - DOORD[0]; hx, hy = DOORD[1], YN; bad = []
    for o in bpy.data.objects:
        if o.parent is not None or o.type not in ('MESH', 'EMPTY'): continue
        if not (o.name.startswith(PFX) or o.name.startswith(ROOM) or o.name.startswith('v8_wallfix ' + ROOM)): continue
        b = _fam_box(o)
        if not b or 'skirting' in o.name or 'rug' in o.name.lower() or b[1].z < 0.02 or b[0].z > 2.38: continue
        lo, hi = b
        for fx in np.linspace(0, 1, 7):
            for fy in np.linspace(0, 1, 7):
                px, py = lo.x + (hi.x - lo.x) * fx, lo.y + (hi.y - lo.y) * fy
                if px <= hx and py <= hy and math.hypot(px - hx, py - hy) < R - 0.005: bad.append(o.name); break
            else: continue
            break
    cl['door D swing clear'] = not bad
    if bad: issues.append(('door D swing', sorted(set(bad))))
    mir = get(PFX + f'{ROOM} – full-length arched mirror (teak)')
    if mir:
        lo, hi = mir; cl['bedroom mirror box'] = [round(v, 3) for v in (lo.x, lo.y, lo.z, hi.x, hi.y, hi.z)]
        cl['bedroom mirror in P solid zone (south of end stud -7.5425)'] = bool(hi.y < POCK[2] - 0.05)
        cl['bedroom mirror -> nightstand W (y gap)'] = round(lo.y - (-8.641), 3)
        if not hi.y < POCK[2] - 0.05: issues.append(('fixing', 'mirror on the pocket zone'))
        bw = get(f'{ROOM} – Nightstand W')
        if bw and lo.y < bw[1].y + 0.05: issues.append(('clearance', 'mirror over the nightstand'))
    # ---------------- walk-in
    for z in (0.11, 1.00, 1.80):
        vals = []
        for y in (-6.62, -6.95, -7.31, -7.70, -8.05):
            a, na = _ray_d((XAX, y, z), (-1, 0, 0)); b, nb = _ray_d((XAX, y, z), (1, 0, 0))
            if a is not None and b is not None: vals.append(round(a + b, 3))
        cl[f'passage clear at z {z:.2f} (min / max over y -6.62..-8.05)'] = [min(vals), max(vals)] if vals else None
        if vals and min(vals) < 0.90: issues.append(('passage', z, min(vals)))
    a, _ = _ray_d((PX0 + 0.05, -6.0, 1.0), (0, 1, 0)); b, _ = _ray_d((PX0 + 0.05, -6.0, 1.0), (0, -1, 0))
    cl['O1 clear width (pocket leaf stowed)'] = round(a + b, 3) if a and b else None
    cl['landing (block skim -> run starts) depth W / E'] = [round(BLKY - SKIM - JY0, 3), round(BLKY - SKIM - EY0, 3)]
    cl['landing width (bath wall -> P)'] = round(PX0 - (-4.919), 3)
    cl['dressing alcove (run ends -> south wall)'] = round(YE - YS, 3)
    cl['dressing table'] = dict(x=[round(DT['x0'], 3), round(DT['x1'], 3)], y=[round(DT['y0'], 4), round(DT['y0'] + DT['d'], 4)], top=DT['ztop'])
    cl['table front -> run end panels (sitting zone)'] = round(YE - (DT['y0'] + DT['d']), 3)
    # W2 glazing left visible (0.60 x 2.10): table apron / top band 0.62..0.76 across, the 2 back legs below, the swing mirror + posts
    blocked = 0.60 * (DT['ztop'] - (DT['ztop'] - 0.14)) + 2 * 0.045 * max(0, (DT['ztop'] - 0.14) - W2Z[0]) * (1 if DT['x0'] + 0.0575 > W2X[0] else 0)
    mx0, mx1 = XAX - 0.188 - 0.016, XAX + 0.188 + 0.016; ov = max(0.0, min(mx1, W2X[1]) - max(mx0, W2X[0]))
    blocked += ov * (DT['ztop'] + 0.028 + 0.25 + 0.262 - DT['ztop'])
    cl['W2 glazing blocked by table + swing mirror (of 1.26 m2)'] = f'{blocked:.3f} m2 = {100 * blocked / 1.26:.0f} %'
    d1 = next((o for o in bpy.data.objects if _is_d1(o)), None)
    if d1:
        for q in _family(d1):
            if q.name.endswith(' leaf'):
                lo, hi = _wbox(q); cl['D1 leaf parked box'] = [round(v, 3) for v in (lo.x, lo.y, lo.z, hi.x, hi.y, hi.z)]
                cl['D1 leaf top -> band underside'] = round(ZB - hi.z, 3)
        cl['D1 arc (R 0.80 from the north jamb) -> west run start'] = round((D1Y[1] - 0.80) - JY0, 3)
    cl['band door top (open) -> batten underside'] = round((H - BATTEN[1]) - (H - 0.066), 3)
    # ---------------- support: nothing floats / sinks
    sup = {}
    for n in [f'{WIN} – teak storage run (west wall)', f'{WIN} – teak storage run (east, on the partition)', f'{WIN} – dressing table (teak, brass sabots)',
              f'{WIN} – dressing stool frame']:
        b = get(PFX + n)
        if b: sup[n] = round(b[0].z, 4)
    for n in (f'{ROOM} – Plant #122', f'{ROOM} – King bed (antique teak)', f'{ROOM} – Nightstand W', f'{ROOM} – Nightstand E', f'v8_wallfix {ROOM} – end-of-bed bench'):
        b = get(n)
        if b: sup[n] = round(b[0].z, 4)
    cl['floor-standing lowest z'] = sup
    for n, z in sup.items():
        if abs(z) > 0.012: issues.append(('floats/sinks', n, z))
    b = get(PFX + f'{ROOM} – full-length arched mirror (teak)')
    if b and abs(b[0].x - PX1) > 0.003: issues.append(('mirror off the wall', round(b[0].x - PX1, 4)))
    b = get(PFX + f'{WIN} – ceiling batten + brass cylinder spots')
    if b and abs(b[1].z - H) > 0.004: issues.append(('batten off the ceiling', round(b[1].z, 4)))
    b = get(f'{ROOM} – block print textile')
    if b: cl['textile box'] = [round(v, 3) for v in (b[0].x, b[0].y, b[0].z, b[1].x, b[1].y, b[1].z)]
    if b and abs(b[1].y - YN) > 0.006: issues.append(('textile off the wall', round(b[1].y - YN, 4)))
    b = get(PFX + f'{WIN} – dressing table swing mirror')
    if b:
        cl['swing mirror z / x'] = [round(b[0].z, 3), round(b[1].z, 3), round(b[0].x, 3), round(b[1].x, 3)]
        if b[0].z < DT['ztop'] + 0.028 + 0.005: issues.append(('swing mirror hits the stand base', round(b[0].z, 3)))
        if b[0].x < XAX - 0.188 + 0.011 or b[1].x > XAX + 0.188 - 0.011: issues.append(('swing mirror hits a post', round(b[0].x, 3), round(b[1].x, 3)))
    st = get(PFX + f'{WIN} – dressing stool cushion (madder block print)')
    if st: cl['stool top -> table apron underside (tuck-under)'] = round((DT['ztop'] - 0.14) - st[1].z, 3)
    if st and st[1].z > DT['ztop'] - 0.14 - 0.02: issues.append(('stool does not tuck under', round(st[1].z, 3)))
    # ---------------- walls / partition: nothing penetrates (planes of the rectangular rooms)
    roots = []
    for o in bpy.data.objects:
        if o.parent is not None or o.type not in ('MESH', 'EMPTY'): continue
        if not (o.name.startswith(PFX) or o.name.startswith(ROOM) or o.name.startswith('v8_wallfix ' + ROOM)): continue
        b = _fam_box(o)
        if b and b[1].x > XW - 0.2 and b[0].x < XE + 0.2 and b[1].y > YS - 0.2 and b[0].y < YN + 0.2: roots.append((o, b))
    arch_k = ('partition', 'notch', 'liner', 'architrave', 'skim', 'pocket door leaf', 'D1', 'Door', 'skirting', 'Decor', 'Curtains')
    for o, (lo, hi) in roots:
        n = o.name
        if any(k in n for k in arch_k) or _is_d1(o): continue
        if n.startswith(PFX + WIN) or 'Plant' in n:                         # walk-in side of P
            if hi.x > PX0 + 0.003: issues.append(('into P (passage face)', n, round(hi.x - PX0, 4)))
            if lo.x < XW - 0.003: issues.append(('into the west wall', n, round(XW - lo.x, 4)))
        else:                                                               # bedroom side
            if lo.x < PX1 - 0.003 and hi.x > PX1: issues.append(('into P (bedroom face)', n, round(PX1 - lo.x, 4)))
            if hi.x > XE + 0.003: issues.append(('into the east wall', n, round(hi.x - XE, 4)))
        if lo.y < YS - 0.003 and 'blind' not in n: issues.append(('into the south wall', n, round(YS - lo.y, 4)))
        if hi.y > YN + 0.003: issues.append(('into the north wall', n, round(hi.y - YN, 4)))
        if hi.z > H + 0.004: issues.append(('into the ceiling', n, round(hi.z - H, 4)))
        if lo.z < -0.02 and 'rug' not in n.lower() and 'runner' not in n.lower(): issues.append(('sinks', n, round(lo.z, 3)))
    # ---------------- object-object collisions: bbox prefilter, then exact triangle overlap (BVH) between families
    skip_pairs = (('stool', 'dressing table'), ('swing mirror', 'dressing table'))   # checked above: tucks under the apron / pinned on its posts
    soft_k = ('rug', 'runner', 'skirting', 'light')
    bv = {}; hits = []
    for i in range(len(roots)):
        for j in range(i + 1, len(roots)):
            (o1, (a1, b1)), (o2, (a2, b2)) = roots[i], roots[j]
            n1, n2 = o1.name, o2.name
            ov = [min(b1[k], b2[k]) - max(a1[k], a2[k]) for k in range(3)]
            if min(ov) <= 0.0005: continue
            if any(k in n1.lower() for k in soft_k) or any(k in n2.lower() for k in soft_k): continue
            if any((a in n1 and b in n2) or (a in n2 and b in n1) for a, b in skip_pairs): continue
            for o in (o1, o2):
                if o.name not in bv: bv[o.name] = _bvh(o)
            nt = 0
            for t1 in bv[n1]:
                for t2 in bv[n2]: nt += len(t1.overlap(t2))
            if nt: hits.append((n1, n2, nt, [round(v, 3) for v in ov]))
    cl['triangle collisions checked (bbox pairs)'] = len(bv)
    for h in hits: issues.append(('collision',) + h)
    # ---------------- no cane / wicker / rattan / straw in the master suite joinery or walk-in
    cane = []
    for o, b in roots:
        for q in _family(o):
            if q.type != 'MESH': continue
            for sl in q.material_slots:
                if sl.material and any(k in sl.material.name.lower() for k in ('cane', 'rattan', 'wicker', 'straw')): cane.append((q.name, sl.material.name))
    cl['cane / wicker / rattan / straw in the suite'] = cane
    if cane: issues.append(('cane', cane))
    LOG['checks'] = dict(clearances=cl, issues=issues); log('checks', json.dumps(cl, default=str)); log('issues', issues)
    return issues

# ================================================================================================ apply
def apply():
    sc = bpy.context.scene
    if not sc.get('v8_wallfix_applied'): LOG['notes'].append('WARNING: v8_wallfix has not been applied to this scene')
    rs = np.random.RandomState(42)
    clear()
    for m in [m for m in bpy.data.materials if m.name.startswith(PFX) and m.users == 0]: bpy.data.materials.remove(m)
    probe(); bed_axis()
    M = materials(); M_cache.update(M); lights = []
    architecture(M)
    pocket_leaf(M, 0.0)
    rehang_d1()
    joinery_west(M); joinery_east(M); garments(M, rs); shoes(M, rs); shelf_styling(M, rs)
    dressing_table(M, rs); stool(M); roman_blind(M)
    ceiling_lights(M, lights); block_skim(M); strips(lights); runner(M); skirting(M)
    bedroom_mirror(M)
    for f in (textile_to_north_wall, plant_to_alcove, no_cane):
        try: f()
        except Exception as e: LOG['notes'].append(f'{f.__name__} ' + repr(e)[:150])
    try:   # W build 4: a 2.10 soffit face was left inside the re-hung master-bath door lining; cut to the lining head + drop it
        import v8_wallfix as WF; w_ = bpy.data.objects.get('Walls')
        n_ = WF.heads_to_linings(WF.WallIndex(w_) if w_ else None, prefix=PFX)
        LOG['notes'].append(f'heads_to_linings on {PFX}* linings: {n_} soffit faces removed')
    except Exception as e: LOG['notes'].append('heads_to_linings ' + repr(e)[:150])
    checks()
    sc['v8_walkin_a2_applied'] = 'A2b'
    json.dump(LOG, open(LOGF, 'w'), indent=1, default=str)
    log('removed', len(LOG['removed']), 'created', len(LOG['created']), 'moved', len(LOG['moved']), '->', LOGF)
    return LOG

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    src, dst = args[0], args[1]
    if os.path.abspath(src) == os.path.abspath(dst): raise SystemExit('refusing to overwrite the input blend')
    bpy.ops.wm.open_mainfile(filepath=src)
    apply()
    bpy.ops.wm.save_as_mainfile(filepath=dst, compress=False)
    print('SAVED', dst, flush=True)
