"""v8 MASTER WALK-IN, OPTION A2b (client change Dec 4: "lights on top, wardrobe on either side, not at the end -> small dressing table;
full-length mirror in the room instead of in the walk-in")

    import v8_master_walkin_a2 as A2; A2.apply()                 # on the open blend (run AFTER v8_wallfix)
    python3 v8_master_walkin_a2.py in.blend out.blend             # CLI (never overwrites in.blend)

Design: v8/wardrobe/a2/DESIGN_A2B.md (rev 3; supersedes DESIGN_A2.md).
  * partition P 100 at x -2.869..-2.769: steel pocket frame, 12.5 + 6 skins, 63 cavity; O1 899 clear; 35 master-teak pocket leaf, reeded glass;
  * WEST run 580 (WA long hang + WB double hang), EAST run 400 on P (EA drawers + shelves, removable back; EB shoes + end-on hang);
    both stop 1.0 m short of the south wall; teak frame vs pale ash liner; SLIDING band doors 2.404-2.815 to the ceiling;
  * dressing alcove: teak table 950 x 450 on the W2 axis (90 apron, modesty panel), 280 x 420 swing mirror (pivots 1.10), stool tucked,
    TDBU linen blind in the W2 reveal, pachira in an indigo pot;
  * lights on top only: 90 x 40 teak batten, S1 down + S2-S5 (36 deg, aimed 25 deg), S6 table fill, S7 / S8 ceiling face lights, C1 1 W glow;
    strips on the back face of the 40 lips + vertical stile LEDs; wall lights WL1 / WL2 = option only (not built);
  * bedroom: rectangular old-teak + brass-fillet mirror 480 x 1800 on MZ-12, turned 12 deg N; door D parks at 84 deg on a brass stop;
    bed axis -1.04; fan 2700 K 30 %; stray ceiling cylinder removed; pillows / duvet roll; balcony chair cane back -> teak slats.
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
PX0, PX1 = -2.869, -2.769     # partition P (passage face, bedroom face): 100 = 18.5 skin + 63 steel pocket frame cavity + 18.5 skin
SK = 0.0185                   # rev 3: proprietary steel pocket frame, 12.5 board + 6 ply skin each side -> 63 cavity for a 35 leaf (14 each side)
LEAF_T = 0.035                # rev 3: 35 mm teak pocket leaf (was 44: 5 mm each side in a 54 cavity)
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
W2C = (W2X[0] + W2X[1]) / 2   # W2 axis -3.919: dressing table, swing mirror, stool and the two flanking wall lights centre on it
XAX = (JF + EF) / 2           # passage axis -3.744
DT = dict(x0=W2C - 0.475, x1=W2C + 0.475, y0=YS + 0.015, d=0.45, ztop=0.76)
APRON = 0.090                 # rev 3: cusped apron 90 (was 110): underside 0.64 + 12 carcass -> 185 thigh room over the 0.467 stool top
STOOL_YC = -8.845             # rev 3: stool tucked under the table (y -9.005..-8.685)
STOOL_SEAT, STOOL_PAD = 0.450, 0.075   # rev 5: seat 450 (frame 0.375 + 75 cushion): 202 thigh room under the 0.652 drawer-box underside
MIRROR_YAW = 8.0              # rev 4: swing-mirror stand turned on the table top (reflects the lit west run)
SMIR = dict(half=0.145, fw=0.025, z_piv=1.10, posts=0.19, spring=0.085, zg0=-0.240, fillet=0.008)   # rev 5: 340 x 520 overall (glass 290 x 470), 25 teak + 8 brass fillet   # swing mirror 280 x 420 arched, posts 380 apart, pivots at 1.10  # dressing table 950 x 450 on the W2 axis (x -4.394..-3.444)
FILL = 0.070                  # teak scribe filler at the south end of both top bands (alcove doors' hinge edge 21 clear of the blind)
# bedroom full-length mirror (rev 3): MZ-12 column face, RECTANGULAR old-teak frame 480 x 1800 (45 frame, 8 mm antique-brass fillet),
# z 0.20..2.00, centred y -6.68, on a teak wedge cleat that turns it 12 deg north (normal W12N): the north edge sits 12 off the column,
# the south edge 62; from the pillows and from O1 the reflection runs north, clear of the bed
MIRB = dict(yc=-6.68, w=0.480, z0=0.20, z1=2.00, frame=0.045, fillet=0.010, depth=0.028, cleat=0.008, turn=0.0)   # rev 5: FLAT on 8 mm hidden French cleats (glass face x 0.945; bed foot -> face 0.90)
DOORD_PARK = 84.0             # rev 3: door D parks at 84 deg on an antique-brass skirting stop on the MZ-12 face (its lever hit the column at 90)
DSTOP = (-6.20, 0.10)         # door D stop on the column face: y, z
# rev 3 "lights on top": slim 90 x 40 teak batten, 5 antique-brass cylinders with deep snoots (lens 25 behind a honeycomb louvre, 40-45 deg
# cut-off), 36 deg optics aimed 25 deg across the passage. The top-band doors SLIDE (bypass, two tracks), so nothing swings under the batten.
SPOTS = ((-6.10, '0'), (-6.80, 'W'), (-7.10, 'E'), (-7.55, 'W'), (-7.85, 'E'))
SPOT_AIM = 25.0               # deg off vertical towards the run fronts
SPOT_BEAM = 36.0              # deg (was 60)
S4 = (W2C, -8.5775)           # S6 (fill) on a short teak spur at the W2 axis over the alcove mid-line, tilted 8 deg south
S4_TILT = 8.0
FACE = ((W2C - 0.17, -8.97), (W2C + 0.17, -8.97))   # rev 5: W2 axis +-170 (74 to the band crown), flush 50 mm recessed brass-trimmed adjustable downlights   # S7 / S8: ceiling face lights over the table front (replace the wall lights WL1/WL2)
FACE_TILT = 12.0              # deg, aimed north + inward onto the sitter's face (z 1.2-1.5)
WLX = (-4.37, -3.47); WLZ = 1.45   # OPTION only (not built): dressing wall lights flanking W2
SPOTS_Y = tuple(y for y, _ in SPOTS) + (S4[1],)
BATTEN = (0.09, 0.04)         # rev 3: teak ceiling batten 90 x 40 (underside 2.86)
DOOR_TOP = 2.815              # rev 3: band doors 2.404..2.815, 45 crown + 40 scribed fascia above (sliding, no swing)
BX_OLD, BX = -0.90, -1.04     # bed axis (wall-fix -> A2b rev 2): 0.90 east side to the FD1 curtain face / column mirror
DOORD = (0.101, 0.977)
D1Y = (-6.412, -5.612)
D1_PACK, D1_PARK = 0.015, 84.0   # D1: 15 teak jamb packer (hinges off the block line), parks at 84 deg on a brass floor/wall stop
FD1Y = (-8.9625, -6.9625); FD1_ROD = (-8.99, -6.97); FD1_STACK = (-8.99, -7.95)   # FD1 sheer: one-way draw, stacks south
BED_W, BED_L = 2.04, 2.19
TEXT_WALL_Y = YN                # finished north-wall face behind the textile (probed in textile_to_north_wall)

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
    m, new = _new_mat(PFX + 'old teak r4')
    if not new: return m
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _P(m)
    maps = json.load(open(os.path.join(S, 'assets', 'tex', 'teak_veneer', 'maps.json')))
    def img(key, cs):
        im = bpy.data.images.load(maps[key], check_existing=True); im.colorspace_settings.name = cs; return im
    uv = N('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    # rev 3: real scale - the 1.15 x 0.55 m veneer scan maps 1:1 onto the per-board metre UVs (u = along the grain), 1 repeat = 1.15-1.2 m of board
    mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / 1.20, 1 / 0.55, 1.0); L(uv.outputs['UV'], mp.inputs['Vector'])
    td = N('ShaderNodeTexImage'); td.image = img('Diffuse', 'sRGB'); L(mp.outputs[0], td.inputs['Vector'])
    tr = N('ShaderNodeTexImage'); tr.image = img('Rough', 'Non-Color'); L(mp.outputs[0], tr.inputs['Vector'])
    tn = N('ShaderNodeTexImage'); tn.image = img('nor_gl', 'Non-Color'); L(mp.outputs[0], tn.inputs['Vector'])
    # tint: scanned veneer mean (175,129,86) -> old teak mean ~#7c512c (golden mid brown, not red)
    a = _srgb('#7a4e2c'); b = _srgb('#af8156'); tint = tuple(min(3.0, x / y) for x, y in zip(a, b))   # rev 4: pulled to #7a4e2c
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
    L(td.outputs['Color'], mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1)
    # board-to-board tone: low-frequency noise on the (randomly offset) UVs
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.9; nz.inputs['Detail'].default_value = 0.3; L(uv.outputs['UV'], nz.inputs['Vector'])
    vr = N('ShaderNodeMapRange'); vr.inputs['From Min'].default_value = 0.32; vr.inputs['From Max'].default_value = 0.68
    vr.inputs['To Min'].default_value = 0.90; vr.inputs['To Max'].default_value = 1.12; L(nz.outputs['Fac'], vr.inputs['Value'])   # rev 3: value x1.0
    nz2 = N('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 0.7; nz2.inputs['Detail'].default_value = 0.0; L(uv.outputs['UV'], nz2.inputs['Vector'])
    hr = N('ShaderNodeMapRange'); hr.inputs['To Min'].default_value = 0.503; hr.inputs['To Max'].default_value = 0.513; L(nz2.outputs['Fac'], hr.inputs['Value'])   # rev 3: no red / plum drift
    hs = N('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.58   # rev 5: old teak, not salmon (sat 0.74 -> 0.58, hue +1.3 % towards yellow)
    L(mx.outputs[2], hs.inputs['Color']); L(vr.outputs[0], hs.inputs['Value']); L(hr.outputs[0], hs.inputs['Hue'])
    ao = N('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.06; ao.samples = 8
    # rev 4: AO / grime multiplies the neutral dark brown #2a1e14 (never magenta): factor = 0.32 x occlusion
    ar = N('ShaderNodeMapRange'); ar.inputs['From Min'].default_value = 0.0; ar.inputs['From Max'].default_value = 1.0
    ar.inputs['To Min'].default_value = 0.32; ar.inputs['To Max'].default_value = 0.0; L(ao.outputs['AO'], ar.inputs['Value'])
    ma = N('ShaderNodeMix'); ma.data_type = 'RGBA'; ma.blend_type = 'MIX'; L(ar.outputs[0], ma.inputs[0])
    gm = N('ShaderNodeMix'); gm.data_type = 'RGBA'; gm.blend_type = 'MULTIPLY'; gm.inputs[0].default_value = 1.0
    L(hs.outputs[0], gm.inputs[6]); gm.inputs[7].default_value = (*_srgb('#2a1e14'), 1)
    L(hs.outputs[0], ma.inputs[6]); L(gm.outputs[2], ma.inputs[7]); L(ma.outputs[2], p.inputs['Base Color'])
    rm = N('ShaderNodeMath'); rm.operation = 'MULTIPLY_ADD'; rm.use_clamp = True; rm.inputs[1].default_value = 0.20; rm.inputs[2].default_value = 0.36
    L(tr.outputs['Color'], rm.inputs[0]); L(rm.outputs[0], p.inputs['Roughness'])
    nm = N('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.45; nm.uv_map = 'UVMap'; L(tn.outputs['Color'], nm.inputs['Color']); L(nm.outputs[0], p.inputs['Normal'])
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

def mat_glow(name, strength, hexc='#fff3e0', cam_hidden=False):
    """warm (2700 K blackbody) emitter, used only for small diffusers / bulbs that are mostly hidden"""
    m, new = _new_mat(PFX + name)
    if not new: return m
    nt = m.node_tree; p = _P(m); p.inputs['Base Color'].default_value = (*_srgb(hexc), 1); p.inputs['Roughness'].default_value = 0.5
    bb = nt.nodes.new('ShaderNodeBlackbody'); bb.inputs['Temperature'].default_value = 2700.0; nt.links.new(bb.outputs[0], p.inputs['Emission Color'])
    p.inputs['Emission Strength'].default_value = strength
    if cam_hidden:      # the camera sees a dull opal channel face; every other ray sees the emitter (only its spill reads)
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); lp = nt.nodes.new('ShaderNodeLightPath')
        df = nt.nodes.new('ShaderNodeBsdfDiffuse'); df.inputs['Color'].default_value = (*_srgb('#cfc6b6'), 1)
        mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0])
        nt.links.new(p.outputs[0], mx.inputs[1]); nt.links.new(df.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    return m

def mat_limewash():
    """ivory lime-wash #ECE3D2, matt (0.9), soft large-scale mottling (walk-in walls / P passage face / block skim)"""
    m, new = _new_mat(PFX + 'ivory lime-wash r4')
    if not new: return m
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _P(m); p.inputs['Roughness'].default_value = 0.9
    # rev 3: stronger, larger mottle (+-4 % value at ~600 mm) and a less saturated ivory (0.80 x the #ECE3D2 chroma) so it reads ivory next to teak
    tc = N('ShaderNodeTexCoord'); nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.67; nz.inputs['Detail'].default_value = 5.0
    nz.inputs['Roughness'].default_value = 0.55; L(tc.outputs['Object'], nz.inputs['Vector'])
    cr = N('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.30; cr.color_ramp.elements[0].color = (*_srgb('#dfd6c5'), 1)
    cr.color_ramp.elements[1].position = 0.70; cr.color_ramp.elements[1].color = (*_srgb('#f5efe3'), 1); L(nz.outputs['Fac'], cr.inputs[0]); L(cr.outputs[0], p.inputs['Base Color'])
    # rev 4: lime-wash mottle also in roughness (0.82-0.95) and a soft trowel normal (brush clouds ~150 mm + fine grit)
    rr = N('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.82; rr.inputs['To Max'].default_value = 0.95; L(nz.outputs['Fac'], rr.inputs['Value']); L(rr.outputs[0], p.inputs['Roughness'])
    n3 = N('ShaderNodeTexNoise'); n3.inputs['Scale'].default_value = 7.0; n3.inputs['Detail'].default_value = 4.0; L(tc.outputs['Object'], n3.inputs['Vector'])
    n2 = N('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 180.0; L(tc.outputs['Object'], n2.inputs['Vector'])
    hm = N('ShaderNodeMath'); hm.operation = 'MULTIPLY_ADD'; hm.inputs[1].default_value = 0.35; L(n2.outputs['Fac'], hm.inputs[0]); L(n3.outputs['Fac'], hm.inputs[2])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.10; L(hm.outputs[0], bp.inputs['Height']); L(bp.outputs[0], p.inputs['Normal'])
    return m

def mat_reeded():
    """rev 3: neutral reeded glass - clear (IOR 1.5, roughness 0.05), 8 mm reeds as a bump on the leaf's local x+y, slight green edge tint
    (layer weight -> pale green at grazing angles); no warm translucency (it read as orange plastic)"""
    m, new = _new_mat(PFX + 'reeded glass r3')
    if not new: return m
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _P(m)
    p.inputs['Roughness'].default_value = 0.05; p.inputs['Transmission Weight'].default_value = 1.0; p.inputs['IOR'].default_value = 1.5
    lw = N('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (*_srgb('#f4f6f2'), 1); mx.inputs[7].default_value = (*_srgb('#b9cbb8'), 1)
    L(lw.outputs['Facing'], mx.inputs[0]); L(mx.outputs[2], p.inputs['Base Color'])
    tc = N('ShaderNodeTexCoord'); sp = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sp.inputs[0])
    ad = N('ShaderNodeMath'); ad.operation = 'ADD'; L(sp.outputs[0], ad.inputs[0]); L(sp.outputs[1], ad.inputs[1])
    cb = N('ShaderNodeCombineXYZ'); L(ad.outputs[0], cb.inputs[0])
    wv = N('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'; wv.wave_profile = 'SIN'; wv.inputs['Scale'].default_value = 78.5   # 8 mm reeds (Blender bands: period = 0.628 / scale)
    wv.inputs['Distortion'].default_value = 0.0; L(cb.outputs[0], wv.inputs['Vector'])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6; bp.inputs['Distance'].default_value = 0.002; L(wv.outputs['Fac'], bp.inputs['Height']); L(bp.outputs[0], p.inputs['Normal'])
    return m

def mat_liner():
    """rev 3: pale oiled-ash / linen-wrapped liner #E6DCC8 (roughness 0.8, faint grain) for carcass backs, shelf boards and bay interiors,
    so the teak frame (end panels, stiles, lips, band doors, plinth, skirting) reads against a light interior"""
    m, new = _new_mat(PFX + 'pale ash liner r4')
    if not new: return m
    # rev 4: FLAT-SAWN pale ash, matte 0.8, no ribs / bands: base #E6DCC8 with a faint, long, low-contrast grain streak (+-2 % value)
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _P(m); p.inputs['Roughness'].default_value = 0.8
    p.inputs['Specular IOR Level'].default_value = 0.35
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (60.0, 60.0, 2.5); L(tc.outputs['Object'], mp.inputs['Vector'])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.0; nz.inputs['Detail'].default_value = 2.0; nz.inputs['Roughness'].default_value = 0.4
    L(mp.outputs[0], nz.inputs['Vector'])
    cr = N('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.3; cr.color_ramp.elements[0].color = (*_srgb('#e1d6c1'), 1)
    cr.color_ramp.elements[1].position = 0.7; cr.color_ramp.elements[1].color = (*_srgb('#e9e0ce'), 1)
    L(nz.outputs['Fac'], cr.inputs[0]); L(cr.outputs[0], p.inputs['Base Color'])
    return m

def mat_fabric(hexc, kind='cotton'):
    """rev 3 garment fabric: cotton roughness 0.55 / silk 0.35, sheen 0.3, a fine weave normal (0.15)"""
    m, new = _new_mat(PFX + f'fabric {kind} {hexc}')
    if not new: return m
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _P(m)
    p.inputs['Base Color'].default_value = (*_srgb(hexc), 1); p.inputs['Roughness'].default_value = 0.35 if kind == 'silk' else 0.55
    p.inputs['Sheen Weight'].default_value = 0.3; p.inputs['Sheen Roughness'].default_value = 0.3; p.inputs['Sheen Tint'].default_value = (*_srgb(hexc), 1)
    if kind == 'silk': p.inputs['Anisotropic'].default_value = 0.4; p.inputs['Specular IOR Level'].default_value = 0.55
    tc = N('ShaderNodeTexCoord'); w1 = N('ShaderNodeTexWave'); w1.wave_type = 'BANDS'; w1.bands_direction = 'X'; w1.inputs['Scale'].default_value = 450.0
    w2 = N('ShaderNodeTexWave'); w2.wave_type = 'BANDS'; w2.bands_direction = 'Z'; w2.inputs['Scale'].default_value = 450.0
    L(tc.outputs['Object'], w1.inputs['Vector']); L(tc.outputs['Object'], w2.inputs['Vector'])
    mx = N('ShaderNodeMath'); mx.operation = 'MULTIPLY'; L(w1.outputs['Fac'], mx.inputs[0]); L(w2.outputs['Fac'], mx.inputs[1])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 9.0; nz.inputs['Detail'].default_value = 2.0; L(tc.outputs['Object'], nz.inputs['Vector'])
    ad = N('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = 0.6; L(mx.outputs[0], ad.inputs[0]); L(nz.outputs['Fac'], ad.inputs[2])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.15; bp.inputs['Distance'].default_value = 0.0015; L(ad.outputs[0], bp.inputs['Height']); L(bp.outputs[0], p.inputs['Normal'])
    return m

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
             diffuser=mat_glow('LED diffuser (camera-hidden)', 0.25, cam_hidden=True), bulb=mat_glow('bulb', 5.0, '#fff1d6'), opal=mat_glow('opal disc', 0.8, '#f7efe2'),
             opal_shade=mat_glow('opal glass shade', 1.6, '#f7efe2'), limewash=mat_limewash(),
             spot_brass=mat_plain('spot body antique brass', '#8A6A3A', 0.35, 1.0),
             leather=mat_plain('leather tan', '#7a4a2a', 0.42, bump=0.25, bump_scale=900.0), leather_dark=mat_plain('leather dark', '#3a2417', 0.4, bump=0.25, bump_scale=900.0),
             muslin=mat_cloth('#d9ccb4', 'cotton'), ivory_linen=mat_cloth('#efe6d4', 'linen'), insole=mat_plain('insole', '#6b4a33', 0.7))
    M['zari'] = mat_plain('zari gold r4', '#c09a52', 0.36, 0.55, bump=0.25, bump_scale=1400.0)   # rev 4: gold zari band, slightly metallic
    M['amber'] = mat_plain('amber glass', '#b8742a', 0.06, Transmission_Weight=1.0, IOR=1.5)
    M['indigo_glaze'] = mat_plain('indigo glaze r3', '#2B3A55', 0.15, bump=0.05, bump_scale=200.0, Coat_Weight=0.6, Coat_Roughness=0.05)
    M['olive_glaze'] = mat_plain('olive glaze', '#5F6B3E', 0.25, bump=0.08, bump_scale=200.0)
    M['oxblood'] = mat_plain('leather oxblood', '#4a1a1c', 0.40, bump=0.25, bump_scale=900.0)
    M['indigo_leather'] = mat_plain('leather indigo', '#27344f', 0.42, bump=0.25, bump_scale=900.0)
    M['canvas'] = mat_cloth('#e4d8c0', 'cotton')
    M['beam'] = bpy.data.materials.get('Master reclaimed beam') or M['teak']    # same timber as the bedroom ceiling beams
    M['liner'] = mat_liner()
    M['opal_plain'] = mat_plain('opal diffuser (non-emissive)', '#d9d2c4', 0.55, Transmission_Weight=0.0)   # rev 3: diffusers do not glow; hidden lights do
    M['lens'] = mat_glow('spot lens (recessed)', 1.2, '#ffe6c0')
    M['blind_cassette'] = mat_plain('blind cassette (ivory powder-coat)', '#e9e1d0', 0.45)
    M['mirror_r5'] = mat_plain('mirror glass r5 (silvered, rough 0.02)', '#e4e3df', 0.02, 1.0)
    M['louvre'] = mat_plain('honeycomb louvre (dark antique brass)', '#2a2118', 0.45, 0.8)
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
        mi = self._mi(m); off = (self.rnd.random() * 5.0, self.rnd.random() * 5.0); fl = -1.0 if self.rnd.random() < 0.5 else 1.0   # 0 / 180 deg per part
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
            for lp, i in zip(bf.loops, f): lp[self.uv].uv = (fl * verts[i][ua] + off[0], fl * verts[i][va] + off[1])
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

ART = os.path.join(S, 'assets', 'gen', 'decor', 'art_kalamkari_master_r2.png')   # indigo / olive / madder tree of life, 40 mm ivory mount

def _art_faces(o):
    """(object, polygon index, world normal, area) of the art (image-textured) faces in a family"""
    out = []
    for q in _family(o):
        if q.type != 'MESH': continue
        idx = [i for i, sl in enumerate(q.material_slots) if sl.material and sl.material.use_nodes and
               any(n.type == 'TEX_IMAGE' for n in sl.material.node_tree.nodes) and ('art' in sl.material.name.lower() or 'textile' in sl.material.name.lower())]
        if not idx: continue
        nm = q.matrix_world.to_3x3().inverted().transposed()
        for pg in q.data.polygons:
            if pg.material_index in idx: out.append((q, pg.index, (nm @ pg.normal).normalized(), pg.area))
    return out

def textile_to_north_wall():
    """the antique block-print textile frame moves from the column face (door D's leaf parks there) to the north wall, centred under
    ceiling beam 1 (x = BX - 1.00), z centre 1.52. rev 2: its art faces the ROOM (180 deg turn if the image faced the wall) and the
    blank / mustard image is replaced by a kalamkari tree of life in indigo / olive / madder with a 40 mm ivory mount (one accent)"""
    o = bpy.data.objects.get(f'{ROOM} – block print textile')
    if not o: LOG['notes'].append('textile missing'); return
    b = _fam_box(o)
    if not b: return
    lo, hi = b; c = (lo + hi) / 2
    if hi.x - lo.x < 0.08:                                       # on an x-facing wall: turn it to face south (-y)
        ang = math.pi / 2 if c.x > -1.0 else -math.pi / 2
        o.matrix_world = _T(c.x, c.y, 0) @ _Rz(ang) @ _T(-c.x, -c.y, 0) @ o.matrix_world
        bpy.context.view_layer.update(); lo, hi = _fam_box(o); c = (lo + hi) / 2
    elif hi.y - lo.y > 0.08:
        LOG['notes'].append('textile not a flat wall piece; left'); return
    af = _art_faces(o)
    if af:
        big = max(af, key=lambda t: t[3]); n = big[2]
        if n.y > 0.0:                                            # art faces the wall -> turn it round
            o.matrix_world = _T(c.x, c.y, 0) @ _Rz(math.pi) @ _T(-c.x, -c.y, 0) @ o.matrix_world
            bpy.context.view_layer.update(); lo, hi = _fam_box(o); c = (lo + hi) / 2
            LOG['moved'].append(f'{o.name}  [turned 180 deg: the art faced the wall]')
    tx = BX - 1.00
    # rev 2 build: the plaster face here is 25 proud of YN (y -5.4875): probe the real finished face so the art is not buried in it
    fam_ = {q.name for q in _family(o)}; dg = bpy.context.evaluated_depsgraph_get(); wy = []
    for dx in (-0.25, 0.0, 0.25):
        org = Vector((tx + dx, -6.5, 1.52))
        for _ in range(8):
            hit, loc, nrm, idx, ob, mw = bpy.context.scene.ray_cast(dg, org, Vector((0, 1, 0)), distance=2.0)
            if not hit: break
            if ob.name in fam_: org = loc + Vector((0, 1e-4, 0)); continue
            wy.append(loc.y); break
    wall_y = min(wy) if wy else YN
    global TEXT_WALL_Y
    TEXT_WALL_Y = wall_y
    o.matrix_world = _T(tx - c.x, (wall_y - 0.002) - hi.y, 1.52 - c.z) @ o.matrix_world
    LOG['notes'].append(f'textile: north wall finished face probed at y {wall_y:.4f} (YN {YN})')
    bpy.context.view_layer.update()
    # replace the art image (own material copy, so other rooms' art is untouched)
    if os.path.exists(ART):
        im = bpy.data.images.load(ART, check_existing=True)
        for q in _family(o):
            if q.type != 'MESH': continue
            for sl in q.material_slots:
                m = sl.material
                if not (m and m.use_nodes and ('art' in m.name.lower() or 'textile' in m.name.lower())): continue
                tex = [n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE']
                if not tex: continue
                LOG['notes'].append(f'textile art material was {m.name}: nodes {sorted({n.type for n in m.node_tree.nodes})}')
                m2 = _kalamkari_mat(im)
                if q.data.users > 1: q.data = q.data.copy()
                si = list(q.material_slots).index(sl)
                _uv_art_faces(q, si)
                sl.material = m2; LOG['moved'].append(f'{q.name}: art {m.name} -> {m2.name} (fresh image material, art faces re-UV\'d 0..1)')
        # rev 2 test: the art read blank: anything glazed / glass in FRONT of the art face is taken out of the render
        af = _art_faces(o)
        if af:
            big = max(af, key=lambda t: t[3]); ya = (big[0].matrix_world @ big[0].data.polygons[big[1]].center).y
            for q in _family(o):
                if q.type != 'MESH' or q is big[0]: continue
                mn = ' '.join((sl.material.name.lower() if sl.material else '') for sl in q.material_slots)
                lo2, hi2 = _wbox(q)
                if ('glass' in mn or 'glaz' in mn or 'acryl' in mn) and lo2.y < ya - 0.0005:
                    q.hide_render = True; LOG['moved'].append(f'{q.name}: glazing in front of the art hidden from render ({mn[:60]})')
    LOG['moved'].append(f'{o.name}  [onto the north wall, x {tx:.3f}, z 1.52 (door D leaf parks on the column face)]')

def _kalamkari_mat(im):
    nmn = PFX + 'kalamkari tree of life (art)'
    m = bpy.data.materials.get(nmn)
    if m: return m
    m = bpy.data.materials.new(nmn); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    tc = nt.nodes.new('ShaderNodeTexCoord'); tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = im; tx.extension = 'CLIP'
    nt.links.new(tc.outputs['UV'], tx.inputs['Vector']); nt.links.new(tx.outputs['Color'], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.62
    for k, v in (('Coat Weight', 0.12), ('Coat Roughness', 0.08)):
        try: bs.inputs[k].default_value = v
        except Exception: pass
    nt.links.new(bs.outputs['BSDF'], out.inputs['Surface'])
    return m

def _uv_art_faces(q, si):
    """UV the art faces (slot si) 0..1 over their own extent in the wall plane (world x across, z up), so the whole image shows"""
    me = q.data
    if not me.uv_layers: me.uv_layers.new(name='UVMap')
    uv = me.uv_layers.active.data; mw = q.matrix_world
    pol = [pg for pg in me.polygons if pg.material_index == si]
    if not pol: return
    ws = {i: mw @ me.vertices[i].co for pg in pol for i in pg.vertices}
    x0 = min(v.x for v in ws.values()); x1 = max(v.x for v in ws.values()); z0 = min(v.z for v in ws.values()); z1 = max(v.z for v in ws.values())
    nrm = (mw.to_3x3() @ pol[0].normal)
    flip = nrm.y > 0                                   # seen from -y the image runs west -> east
    for pg in pol:
        for li in pg.loop_indices:
            w = ws[me.loops[li].vertex_index]; u = (w.x - x0) / max(1e-6, x1 - x0)
            uv[li].uv = ((1.0 - u) if flip else u, (w.z - z0) / max(1e-6, z1 - z0))

PLANT = PFX + f'{ROOM} – Plant (pachira, indigo-glazed pot)'
PLANT_XY = (-3.125, -8.85)

def plant_to_alcove(M):
    """rev 3: the v5 corner plant (dark, 1.10 tall) is replaced by a lighter-leaved pachira (money tree) ~900 high overall, in a Ø300 x 280
    indigo-glazed pot (#2B3A55, roughness 0.15, clear-coat 0.6), in the dressing alcove's EAST recess (16+ clear of P, 160 off the table end);
    the plant's base sits ON the pot's soil (touching it)."""
    old = bpy.data.objects.get(f'{ROOM} – Plant #122')
    if old is not None: _remove_family(old, 'replaced by the lighter pachira in the indigo pot (rev 3)')
    tx, ty = PLANT_XY; rp, hp = 0.150, 0.280
    A = Acc(191)
    prof = [(0.0, 0.0), (0.118, 0.0), (0.124, 0.006), (0.140, 0.060), (0.150, 0.160), (0.148, 0.250), (0.152, 0.268), (0.150, hp), (0.136, hp),
            (0.134, hp - 0.020)]
    A.lathe(M['indigo_glaze'], prof, M=_T(tx, ty, 0), seg=48, caps=False)
    A.cyl(M['shadow'], 0.134, hp - 0.040, hp - 0.022, M=_T(tx, ty, 0), seg=40)                          # soil
    A.cyl(M['indigo_glaze'], 0.118, 0.0, 0.004, M=_T(tx, ty, 0), seg=40)                              # foot
    pot = A.build(PLANT + ' pot', 20); zsoil = hp - 0.022
    try:
        import assetlib as AL
        r = AL.instance('pachira_aquatica_01__1', PLANT, None, _coll())
        dims = r.get('dims') or [0.744, 0.647, 1.30]; sc_ = (0.90 - zsoil) / float(dims[2])
        r.scale = (sc_, sc_, sc_); r.location = (tx, ty, zsoil - 0.010); r.rotation_euler = (0, 0, math.radians(90))
        for q in [r] + list(r.children_recursive): _own(q)
        bpy.context.view_layer.update()
        lo, hi = _fam_box(r); r['pot'] = pot.name
        LOG['created'].append(f'{PLANT}  [pachira x{sc_:.2f}, box x {lo.x:.3f}..{hi.x:.3f} y {lo.y:.3f}..{hi.y:.3f} z {lo.z:.3f}..{hi.z:.3f}; pot Ø300 x 280 at ({tx}, {ty})]')
    except Exception as e:
        LOG['notes'].append('pachira instance failed ' + repr(e)[:150])

def fd1_sheer():
    """rev 2 (the north sheer panel parked inside FD1's open half; the rod ran into MZ-12 and the SE nib): rod shortened to y -8.99..-6.97
    (20 clear of the nib face -9.0125 and the column face -6.95), one-way draw - both sheer panels stack SOUTH over the parked sliding
    panels (y -8.99..-7.95); the north half of FD1 (y -7.848..-6.963) is completely free; north bracket at y -7.00"""
    root = bpy.data.objects.get(f'{ROOM} – Curtains #123')
    if root is None:
        cand = [o for o in bpy.data.objects if o.parent is None and 'urtain' in o.name and o.name.startswith(ROOM)]
        root = cand[0] if cand else None
    if root is None: LOG['notes'].append('FD1 curtain not found'); return
    kids = [q for q in _family(root) if q is not root and q.type in ('MESH', 'CURVE')]
    boxes = {q.name: _wbox(q) for q in kids}
    rod = next((q for q in kids if q.name.endswith('_rod')), None)
    if rod is None: LOG['notes'].append('FD1 rod not found: ' + ', '.join(q.name for q in kids)[:300]); return
    r0, r1 = boxes[rod.name][0].y, boxes[rod.name][1].y
    if root.get('a2_fd1_rod'): LOG['notes'].append('FD1 sheer already re-hung'); return
    # the finials (not just the rod) must stop 10 clear of the SE nib (y -9.0125) and the MZ-12 column face (y -6.95)
    fins = [q for q in kids if '_finial' in q.name]
    ov_s = max([r0 - boxes[q.name][0].y for q in fins if abs((boxes[q.name][0].y + boxes[q.name][1].y) / 2 - r0) < 0.3] or [0.0])
    ov_n = max([boxes[q.name][1].y - r1 for q in fins if abs((boxes[q.name][0].y + boxes[q.name][1].y) / 2 - r1) < 0.3] or [0.0])
    global FD1_ROD
    FD1_ROD = (round(NIB[1] + 0.010 + max(0.0, ov_s), 4), round(-6.95 - 0.010 - max(0.0, ov_n), 4))
    root['a2_fd1_rod'] = FD1_ROD
    LOG['notes'].append(f'FD1 finial overhang S / N {ov_s:.3f} / {ov_n:.3f} -> rod y {FD1_ROD}')
    def ymap(y): return FD1_ROD[0] + (y - r0) * (FD1_ROD[1] - FD1_ROD[0]) / (r1 - r0)
    def sy(q, ya, yb):                                            # world y-scale of q's box onto ya..yb
        lo, hi = boxes[q.name]; f = (yb - ya) / max(1e-4, hi.y - lo.y); oc = (lo.y + hi.y) / 2; nc = (ya + yb) / 2
        S = Matrix.Identity(4); S[1][1] = f
        q.matrix_world = _T(0, nc, 0) @ S @ _T(0, -oc, 0) @ q.matrix_world
    cloths = sorted([q for q in kids if '_cloth' in q.name], key=lambda q: boxes[q.name][0].y)
    half = (FD1_STACK[1] - FD1_STACK[0]) / max(1, len(cloths))
    tops = [q for q in kids if q.parent is root or q.parent not in kids]
    for q in tops:
        lo, hi = boxes[q.name]; n = q.name
        if q is rod: sy(q, FD1_ROD[0], FD1_ROD[1])
        elif '_cloth' in n:
            i = cloths.index(q); sy(q, FD1_STACK[0] + i * half + 0.005, FD1_STACK[0] + (i + 1) * half - 0.005)
        elif '_rings' in n: sy(q, FD1_STACK[0] + 0.01, FD1_STACK[1] - 0.01)
        elif '_bracket' in n:
            yc = (lo.y + hi.y) / 2; ny = min(max(ymap(yc), FD1_ROD[0] + 0.05), FD1_ROD[1] - 0.04)
            q.matrix_world = _T(0, ny - yc, 0) @ q.matrix_world
        elif '_finial' in n:
            yc = (lo.y + hi.y) / 2; end = r0 if abs(yc - r0) < abs(yc - r1) else r1
            ne = FD1_ROD[0] if end == r0 else FD1_ROD[1]
            q.matrix_world = _T(0, ne - end, 0) @ q.matrix_world
        else: LOG['notes'].append('FD1 curtain part left: ' + n)
    bpy.context.view_layer.update()
    LOG['moved'].append(f'{root.name}  [FD1 sheer: rod {FD1_ROD} (finials 10 clear of the nib / column), one-way draw stacked south {FD1_STACK}, north half free]')

def arch_panel_above_skirting():
    """the terracotta arch panel starts at z 0.09, above the new bedroom teak skirting (it was cut by it)"""
    o = bpy.data.objects.get(f'v8_wallfix {ROOM} – terracotta arch panel (south wall)')
    if not o: return
    n = 0
    for q in _family(o):
        if q.type != 'MESH': continue
        if q.data.users > 1: q.data = q.data.copy()
        mw = q.matrix_world; mi = mw.inverted()
        for v in q.data.vertices:
            w = mw @ v.co
            if w.z < 0.09: w.z = 0.09; v.co = mi @ w; n += 1
        q.data.update()
    if n: LOG['moved'].append(f'{o.name}  [{n} verts lifted to z 0.09, above the skirting]')

def arch_r4():
    """rev 4: the terracotta / madder arch is rebuilt so its apex sits fully below the ceiling (and any beam soffit) with >= 200 of clean
    painted wall above it, and both bedside sconces sit fully inside the painted field ~150 in from its edge: straight sides up to just
    above the sconces, then a flatter elliptical head. Bottom at 0.09 (above the skirting); same terracotta lime-wash material."""
    o = bpy.data.objects.get(f'v8_wallfix {ROOM} – terracotta arch panel (south wall)')
    if not o or o.type != 'MESH': LOG['notes'].append('arch_r4: arch panel missing'); return
    bpy.context.view_layer.update(); lo, hi = _wbox(o); xc = BX; y0, y1 = lo.y, hi.y   # rev 5: centred on the bed axis, not the old panel box
    mat = o.material_slots[0].material if o.material_slots else None
    sc_boxes = []
    for side in 'WE':
        q = bpy.data.objects.get(f'v8_wallfix {ROOM} – bedside sconce {side}')
        if q is None: continue
        l2, h2 = _fam_box(q); sc_boxes.append((l2, h2))
    dg = bpy.context.evaluated_depsgraph_get(); zc = 2.90
    for dx in (-1.2, -0.6, 0.0, 0.6, 1.2):
        h, l, n, i_, ob, mw = bpy.context.scene.ray_cast(dg, Vector((xc + dx, y1 + 0.03, 1.8)), Vector((0, 0, 1)), distance=3.0)
        if h and ob is not o: zc = min(zc, l.z)
    reach = max([max(abs(h2.x - xc), abs(l2.x - xc)) for l2, h2 in sc_boxes] or [1.38])
    ztop = max([h2.z for l2, h2 in sc_boxes] or [1.75])
    a = reach + 0.260; zs = ztop + 0.030; apex = min(zc - 0.300, 2.60, zs + 0.75 * a); b = max(0.25, apex - zs)   # rev 5: apex <= 2.60 (>= 300 below the 2.90 ceiling)
    if zs + b > zc - 0.15: zs = zc - 0.15 - b
    n_ = 48; arc = [(xc + a * math.cos(math.pi * k / n_), zs + b * math.sin(math.pi * k / n_)) for k in range(n_ + 1)]
    poly = [(xc + a, 0.09)] + arc + [(xc - a, 0.09)]
    bm = bmesh.new(); f = [bm.verts.new((x, y1, z)) for x, z in poly]; bk = [bm.verts.new((x, y0, z)) for x, z in poly]; k_ = len(poly)
    bm.faces.new(f); bm.faces.new(bk[::-1])
    for k in range(k_): bm.faces.new((f[k], bk[k], bk[(k + 1) % k_], f[(k + 1) % k_]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(PFX + 'terracotta arch r4'); bm.to_mesh(me); bm.free()
    if mat: me.materials.append(mat)
    for md in list(o.modifiers): o.modifiers.remove(md)
    o.data = me; o.matrix_world = Matrix()
    for c in list(o.children): c.parent = None
    LOG['moved'].append(f'{o.name}: rebuilt (rev 4) half-width {a:.3f}, spring {zs:.3f}, apex {zs + b:.3f} (ceiling/beam soffit {zc:.3f}), sconce reach {reach:.3f}')
    LOG['checks']['bedroom arch apex -> ceiling (>= 0.200)'] = round(zc - zs - b, 3)
    LOG['checks']['bedroom arch centre x / half-width / spring / apex / sconce inset'] = [round(xc, 3), round(a, 3), round(zs, 3), round(zs + b, 3), round(a - reach, 3)]

def brass_shared():
    """rev 4: every walk-in brass part (spot bodies / canopies, rails, hooks, heel rods, pulls, head rail) on the SHARED 'Antique brass';
    any copper / bronze / private spot-brass slot on a walk-in object is reassigned (the shared material itself is not edited)"""
    ab = bpy.data.materials.get('Antique brass'); n = 0
    if ab is None: return
    for o in bpy.data.objects:
        if o.type != 'MESH' or not (o.name.startswith(PFX) or o.name.startswith(WIN) or o.name.startswith('v8_wallfix ' + WIN)): continue
        for sl in o.material_slots:
            m = sl.material
            if m is None or m is ab: continue
            nm = m.name.lower()
            if any(k in nm for k in ('copper', 'bronze', 'spot body antique brass', 'brass')) and 'louvre' not in nm and m.name != 'Antique brass':
                if o.data.users > 1: o.data = o.data.copy()
                sl.material = ab; n += 1
    LOG['moved'].append(f'brass_shared: {n} slots -> Antique brass')

def rug_lift():
    """furniture standing on the 14 mm Jaipur rug is raised 8 mm (rug compression) so the legs do not sink into it (idempotent)"""
    sc = bpy.context.scene; done = float(sc.get('v8_walkin_a2_rug_lift', 0.0)); dz = 0.008 - done
    rug = bpy.data.objects.get(f'{ROOM} – Jaipur rug')
    if not rug or abs(dz) < 1e-6: return
    rl, rh = _fam_box(rug)
    for n in (f'{ROOM} – King bed (antique teak)', f'v8_wallfix {ROOM} – end-of-bed bench', f'{ROOM} – Nightstand W', f'{ROOM} – Nightstand E'):
        o = bpy.data.objects.get(n)
        if not o: continue
        lo, hi = _fam_box(o)
        if lo.x < rh.x and hi.x > rl.x and lo.y < rh.y and hi.y > rl.y:
            o.matrix_world = _T(0, 0, dz) @ o.matrix_world; LOG['moved'].append(f'{n}  [+{dz * 1000:.0f} mm onto the rug]')
    sc['v8_walkin_a2_rug_lift'] = 0.008; bpy.context.view_layer.update()

def buried_decor():
    """'Master Bedroom – Decor' sat buried in the south infill wall (z 0.40..0.53, y -9.34..-9.13): removed"""
    for o in list(bpy.data.objects):
        if _alive(o) and o.parent is None and o.name.startswith(f'{ROOM} – Decor'):
            b = _fam_box(o)
            if b and b[1].y < YS + 0.03: _remove_family(o, 'buried in the south infill wall')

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
def balcony_chair_slats(M):
    """rev 3 (consistency, high): the balcony chair #215 (1.2 m from FD1, seen in the bedroom views) had a CANE back. The cane panel is removed
    and replaced by 5 vertical oiled-teak slats 40 x 15 at 25 gaps, in the plane of the old panel (same rake), in the chair's own teak."""
    ch = bpy.data.objects.get('Master Balcony – Chair #215')
    if ch is None: LOG['notes'].append('balcony chair #215 not found'); return
    cane = [q for q in _family(ch) if q.type == 'MESH' and any(sl.material and any(k in sl.material.name.lower() for k in ('cane', 'rattan', 'wicker', 'straw'))
                                                             for sl in q.material_slots)]
    wood = next((sl.material for q in _family(ch) if q.type == 'MESH' for sl in q.material_slots if sl.material and 'wood' in sl.material.name.lower()), M['mteak'])
    if not cane: LOG['notes'].append('balcony chair: no cane mesh left'); return
    pts = [q.matrix_world @ v.co for q in cane for v in q.data.vertices]
    z0, z1 = min(p_.z for p_ in pts), max(p_.z for p_ in pts)
    bot = [p_ for p_ in pts if p_.z < z0 + 0.25 * (z1 - z0)]; top = [p_ for p_ in pts if p_.z > z1 - 0.25 * (z1 - z0)]
    cb = sum(bot, Vector()) / len(bot); ct = sum(top, Vector()) / len(top)
    ys = [p_.y for p_ in pts]; ymid = (min(ys) + max(ys)) / 2
    up = (ct - cb).normalized(); across = Vector((0, 1, 0)); nrm = up.cross(across).normalized()
    for q in cane:
        LOG['removed'].append(q.name + '  [cane back -> 5 teak slats]'); bpy.data.objects.remove(q, do_unlink=True)
    A = Acc(196); L0, L1 = -0.02, (ct - cb).length + 0.02
    for k in range(5):
        yc = ymid + (k - 2) * 0.065
        c0 = Vector((cb.x, yc, cb.z)); vs = []
        for l_ in (L0, L1):
            for a_, b_ in ((-0.020, -0.0075), (0.020, -0.0075), (0.020, 0.0075), (-0.020, 0.0075)):
                vs.append(tuple(c0 + up * l_ + across * a_ + nrm * b_))
        A.mesh(wood, vs, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], 'z')
    o = A.build(PFX + 'Master Balcony – Chair #215 back: 5 oiled-teak slats 40 x 15 (was cane)', 15)
    LOG['created'].append(f'{o.name}  [rake {math.degrees(math.atan2(abs(up.x), up.z)):.1f} deg, z {z0:.3f}..{z1:.3f}]')

def fan_2700():
    """rev 3: the bedroom fan's opal bowl was a 4000-ish neutral emitter at full output: now 2700 K blackbody at 30 % (dimmed), its point
    light 2700 K at 30 %"""
    fan = bpy.data.objects.get(f'{ROOM} – Ceiling fan opal')
    if fan is not None and fan.type == 'MESH':
        for sl in fan.material_slots:
            m = sl.material
            if not m or not m.use_nodes or m.name.startswith(PFX): continue
            n = m.copy(); n.name = PFX + 'fan opal 2700K amber (emission only)'; nt = n.node_tree
            # rev 5: the opal is a pure 2700 K emitter through an amber tint (#F2D9B0), strength 1.0: it ignores the fan's own point light
            # (which sat right under it and lit it to a white disc) and reads as a warm amber glow at <= ~0.85 display value
            for nd in [nd for nd in nt.nodes if nd.type != 'OUTPUT_MATERIAL']: nt.nodes.remove(nd)
            out_ = next(nd for nd in nt.nodes if nd.type == 'OUTPUT_MATERIAL')
            bb = nt.nodes.new('ShaderNodeBlackbody'); bb.inputs[0].default_value = 2700.0
            tm = nt.nodes.new('ShaderNodeMix'); tm.data_type = 'RGBA'; tm.blend_type = 'MULTIPLY'; tm.inputs[0].default_value = 1.0
            nt.links.new(bb.outputs[0], tm.inputs[6]); tm.inputs[7].default_value = (*_srgb('#f2d9b0'), 1)
            em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0; nt.links.new(tm.outputs[2], em.inputs['Color'])
            nt.links.new(em.outputs[0], out_.inputs['Surface'])
            if fan.data.users > 1: fan.data = fan.data.copy()
            sl.material = n
        LOG['moved'].append(f'{fan.name}: opal 2700 K blackbody, 30 %')
    lt = bpy.data.objects.get(f'{ROOM} – Light')
    if lt is not None and lt.type == 'LIGHT' and not lt.get('a2_dim'):
        lt.data = lt.data.copy(); lt.data.energy *= 0.30; lt['a2_dim'] = 1
        try: lt.data.use_temperature = True; lt.data.temperature = 2700
        except Exception: lt.data.color = (1.0, 0.71, 0.42)
        LOG['moved'].append(f'{lt.name}: 2700 K, {lt.data.energy:.1f} W (30 %)')

def fan_on_axis():
    """rev 5: the base fan hub / canopy / opal sat 154 mm west of its own point light (fan -1.054 vs light -0.900 in the base; the BX move
    carried the offset over), so the light floated east of and below the opal. The fan family is moved onto the bed / beam axis BX (its
    light already is), and the point light is put on the opal's centre line just below it. Idempotent (moves by the measured difference)."""
    fan = bpy.data.objects.get(f'{ROOM} – Ceiling fan'); opal = bpy.data.objects.get(f'{ROOM} – Ceiling fan opal')
    if fan is None: LOG['notes'].append('fan_on_axis: fan missing'); return
    bpy.context.view_layer.update()
    ref = opal if opal is not None else fan
    lo, hi = _wbox(ref) if ref.type == 'MESH' else _fam_box(ref); dx = BX - (lo.x + hi.x) / 2
    if abs(dx) > 0.0005:
        if fan.parent is None: fan.location.x += dx
        else: fan.matrix_world = _T(dx, 0, 0) @ fan.matrix_world
        bpy.context.view_layer.update(); LOG['moved'].append(f'{fan.name}: +{dx:.3f} in x onto the bed / beam axis {BX}')
    lo, hi = _wbox(ref) if ref.type == 'MESH' else _fam_box(ref)
    lt = bpy.data.objects.get(f'{ROOM} – Light')
    if lt is not None and lt.type == 'LIGHT':
        if lt.parent is not None: mw = lt.matrix_world.copy(); lt.parent = None; lt.matrix_world = mw
        lt.location = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z - 0.025)
        LOG['moved'].append(f'{lt.name}: on the opal centre line ({lt.location.x:.3f}, {lt.location.y:.3f}, {lt.location.z:.3f})')
    fb = _fam_box(fan)
    if fb: LOG['checks']['bedroom fan box (x0 y0 z0 x1 y1 z1)'] = [round(v, 3) for v in (fb[0].x, fb[0].y, fb[0].z, fb[1].x, fb[1].y, fb[1].z)]

def drop_ceiling_cylinder():
    """rev 3: the wall-fix brass ceiling cylinder over the carved panel (off the bed axis, read as a stray object) and its carving spot are removed"""
    for n in (f'v8_wallfix {ROOM} – brass ceiling spot', f'v8_wallfix {ROOM} – carving spot'):
        o = bpy.data.objects.get(n)
        if o is not None: _remove_family(o, 'stray brass ceiling cylinder off the bed axis (rev 3)')

def pillow_sag():
    """rev 3: the four pillows were rigid boxes: 10 % sag at the centre along their thickness (cosine falloff to the seams)"""
    bed = bpy.data.objects.get(f'{ROOM} – King bed (antique teak)')
    if bed is None: return
    n = 0
    for q in _family(bed):
        if q.type != 'MESH' or 'pillow' not in q.name.lower() or q.get('a2_sag'): continue
        if q.data.users > 1: q.data = q.data.copy()
        vs = q.data.vertices; co = np.array([v.co[:] for v in vs]); lo, hi = co.min(0), co.max(0); dim = hi - lo
        if min(dim) <= 0: continue
        k = int(np.argmin(dim)); a, b = [i for i in range(3) if i != k]; c = (lo + hi) / 2
        ra = np.abs(co[:, a] - c[a]) / (dim[a] / 2); rb = np.abs(co[:, b] - c[b]) / (dim[b] / 2)
        w = np.clip(np.cos(np.clip(ra, 0, 1) * math.pi / 2) * np.cos(np.clip(rb, 0, 1) * math.pi / 2), 0, 1)
        co[:, k] = c[k] + (co[:, k] - c[k]) * (1.0 - 0.10 * w) - np.sign(co[:, k] - c[k]) * 0.0 * w
        for i, v in enumerate(vs): v.co = co[i]
        q.data.update(); q['a2_sag'] = 1; n += 1
    LOG['moved'].append(f'pillows: centre sag 10 % on {n} pillows')

def duvet_roll(M):
    """rev 3: a soft turned-back roll of the duvet (its reverse fabric) across the bed just below the pillows, sitting on the duvet top
    (ray-probed), parented to the bed so it follows the axis"""
    bed = bpy.data.objects.get(f'{ROOM} – King bed (antique teak)')
    dv = next((q for q in _family(bed) if q.type == 'MESH' and q.name.endswith('duvet')), None) if bed else None
    if dv is None: LOG['notes'].append('duvet not found'); return
    mat = next((sl.material for sl in dv.material_slots if sl.material and 'reverse' in sl.material.name.lower()), None) or (dv.material_slots[0].material if dv.material_slots else M['ivory_linen'])
    lo, hi = _wbox(dv)
    pil = [_wbox(q) for q in _family(bed) if q.type == 'MESH' and 'pillow' in q.name.lower()]
    ypil = max(b[1].y for b in pil) if pil else lo.y + 0.55
    yr = ypil + 0.10
    dg = bpy.context.evaluated_depsgraph_get(); zs = []; fam = {q.name for q in _family(bed)}
    for x_ in np.linspace(lo.x + 0.15, hi.x - 0.15, 7):
        o_ = Vector((x_, yr, 1.5))
        for _ in range(6):
            h_, l_, n_, i_, ob_, mw_ = bpy.context.scene.ray_cast(dg, o_, Vector((0, 0, -1)), distance=1.5)
            if not h_: break
            if ob_.name in fam and 'pillow' not in ob_.name.lower(): zs.append(l_.z); break
            o_ = l_ + Vector((0, 0, -1e-4))
    if not zs: LOG['notes'].append('duvet roll: duvet top not found at y %.3f' % yr); return
    z = float(np.median(zs)); r = 0.045; A = Acc(197)
    prof = []
    for k in range(25):
        t = k / 24.0; xx = lo.x + 0.03 + t * (hi.x - lo.x - 0.06)
        prof.append(xx)
    import bmesh as _bm
    bm = _bm.new(); rings = []; segs = 16
    for xx in prof:
        tt = (xx - prof[0]) / (prof[-1] - prof[0]); taper = 0.75 + 0.25 * math.sin(math.pi * tt); ring = []
        for j in range(segs):
            ang = 2 * math.pi * j / segs
            ring.append(bm.verts.new((xx, yr + r * taper * math.cos(ang) * 1.25, z + r * 0.62 * taper * (1 + math.sin(ang)) - 0.004)))
        rings.append(ring)
    for a_, b_ in zip(rings[:-1], rings[1:]):
        for j in range(segs): bm.faces.new((a_[j], a_[(j + 1) % segs], b_[(j + 1) % segs], b_[j]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    me = bpy.data.meshes.new(PFX + 'duvet roll'); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    for f in me.polygons: f.use_smooth = True
    o = bpy.data.objects.new(PFX + f'{ROOM} – duvet roll (turned back)', me); bpy.context.scene.collection.objects.link(o); _own(o)
    o.parent = bed; o.matrix_parent_inverse = bed.matrix_world.inverted()
    LOG['created'].append(f'{o.name}  [y {yr:.3f}, top of duvet z {z:.3f}]')

M_cache = {}

def _mirror_frame():
    """world matrix of the bedroom mirror's local frame: local x = depth (back 0 -> front -depth, faces -x), local y = width, z up;
    turned `turn` deg about z so the normal points W-turn-N, north back corner `cleat` off the MZ-12 face"""
    phi = math.radians(MIRB['turn']); w = MIRB['w']
    xc = XC - MIRB['cleat'] - (w / 2) * math.sin(phi)
    return _T(xc, MIRB['yc'], 0.0) @ _Rz(-phi)

def bedroom_mirror(M):
    """full-length mirror in the BEDROOM (rev 5): rectangular old-teak frame 480 x 1800 x 28 (45 stiles / rails with a 10 mm chamfer that
    catches FD1's light, a 10 mm antique-brass inner fillet 2 behind the frame face with a 3 mm chamfer), glass 370 x 1690, z 0.20..2.00,
    centred y -6.68 on the MZ-12 column face, hung FLAT on two 10 mm hidden teak French cleats: glass / frame face x 0.943, box
    x 0.943..0.981, y -6.920..-6.440. (rev 3/4 turned it 12 deg N on wedge cleats: its south edge stood 137 proud and pinched the FD1 route
    to 0.80, and from door D it showed the bed in 20 of 63 rays; flat it shows the bed in 3 of 63.)
    Fallback (vastu / if the column is refused): a freestanding teak cheval mirror 560 x 1800 against P at y -7.0, turned 20 deg north."""
    A = Acc(115); w, z0, z1, fw, d = MIRB['w'], MIRB['z0'], MIRB['z1'], MIRB['frame'], MIRB['depth']; Mf = _mirror_frame(); fil = MIRB['fillet']
    t = M['mteak']; hw = w / 2; ch = 0.010
    A.box(t, -d, 0.0, -hw, -hw + fw, z0, z1, grain='z', M=Mf, bevel=ch, seg=1)                      # stiles (10 mm chamfer)
    A.box(t, -d, 0.0, hw - fw, hw, z0, z1, grain='z', M=Mf, bevel=ch, seg=1)
    A.box(t, -d, 0.0, -hw + fw - 0.001, hw - fw + 0.001, z1 - fw, z1, grain='y', M=Mf, bevel=ch, seg=1)   # rails
    A.box(t, -d, 0.0, -hw + fw - 0.001, hw - fw + 0.001, z0, z0 + fw, grain='y', M=Mf, bevel=ch, seg=1)
    b = M['brass']; xi0, xi1 = -d + 0.002, -d + 0.014                                                 # 10 mm fillet, 2 behind the frame face
    A.box(b, xi0, xi1, -hw + fw, -hw + fw + fil, z0 + fw, z1 - fw, grain='z', M=Mf, bevel=0.003, seg=1)
    A.box(b, xi0, xi1, hw - fw - fil, hw - fw, z0 + fw, z1 - fw, grain='z', M=Mf, bevel=0.003, seg=1)
    A.box(b, xi0, xi1, -hw + fw + fil - 0.0005, hw - fw - fil + 0.0005, z1 - fw - fil, z1 - fw, grain='y', M=Mf, bevel=0.003, seg=1)
    A.box(b, xi0, xi1, -hw + fw + fil - 0.0005, hw - fw - fil + 0.0005, z0 + fw, z0 + fw + fil, grain='y', M=Mf, bevel=0.003, seg=1)
    A.box(M['mirror'], -0.016, -0.012, -hw + fw + 0.0005, hw - fw - 0.0005, z0 + fw + 0.0005, z1 - fw - 0.0005, grain='z', M=Mf, bevel=0)   # glass
    A.box(t, -0.012, -0.002, -hw + 0.010, hw - 0.010, z0 + 0.010, z1 - 0.010, grain='z', M=Mf, bevel=0)           # 10 teak back
    # two hidden 10 mm teak French cleats (column face -> mirror back), z 1.78-1.88 and 0.32-0.42
    for za, zb in ((1.78, 1.88), (0.32, 0.42)):
        A.box(t, 0.0, MIRB['cleat'] - 0.0005, -hw + 0.03, hw - 0.03, za, zb, grain='y', M=Mf, bevel=0)
    o = A.build(PFX + f'{ROOM} – full-length mirror (old teak, brass fillet)', 30)
    nrm = (Mf.to_3x3() @ Vector((-1, 0, 0))).normalized()
    o['spec'] = f'frame 480 x 1800 x 28 (45 teak, 10 chamfer + 10 brass fillet), glass 370 x 1690, z 200-2000, centred y {MIRB["yc"]}; flat on 10 mm French cleats'
    o['normal'] = list(nrm); o['glass_frame'] = [list(Mf.col[i]) for i in range(4)]
    return [o]

def door_d_park(M):
    """rev 3: door D (entry, hinged at the east jamb against MZ-12) parked at 90 deg put its outside lever 25 mm into the column. An antique-brass
    skirting door stop on the column face at y -6.20, z 0.10 (rubber buffer) now parks the leaf at 84 deg; leaf + lever are re-modelled at 84
    (rotated 6 deg back about the hinge knuckles)."""
    root = next((o for o in bpy.data.objects if o.parent is not None and o.parent.name == 'Openings' and o.get('v8') == 'D' and o.name.endswith('– Master Bed')), None)
    if root is None: LOG['notes'].append('door D not found'); return None
    kids = {q.name.split(' – Master Bed ')[-1]: q for q in root.children}
    leaf, handle = kids.get('leaf'), kids.get('handle'); hinges = [q for k, q in kids.items() if k.startswith('hinge')]
    if leaf is None or not hinges: LOG['notes'].append('door D leaf / hinges not found'); return None
    hb = [_wbox(h) for h in hinges]; px = sum((a.x + b.x) / 2 for a, b in hb) / len(hb); py = sum((a.y + b.y) / 2 for a, b in hb) / len(hb)
    if not root.get('a2_park'):
        R = _T(px, py, 0) @ _Rz(-math.radians(90.0 - DOORD_PARK)) @ _T(-px, -py, 0)
        for q in (leaf, handle):
            if q is not None: q.matrix_world = R @ q.matrix_world
        root['a2_park'] = DOORD_PARK; bpy.context.view_layer.update()
        LOG['moved'].append(f'{root.name}: leaf + lever parked at {DOORD_PARK:.0f} deg (rotated about the hinge knuckles at ({px:.3f}, {py:.3f}))')
    # stop: rose on the skirting face (12 proud of MZ-12), stem, rubber buffer touching the leaf's east face at y -6.20
    me = leaf.data; mw = leaf.matrix_world; ys, zs = DSTOP
    pts = [mw @ v.co for v in me.vertices]; near = [p_ for p_ in pts if abs(p_.y - ys) < 0.06]
    xleaf = max(p_.x for p_ in near) if near else XC - 0.09
    x0 = XC - 0.012; L = x0 - xleaf - 0.0005
    B = Acc(116)
    B.cyl(M['brass'], 0.020, 0.0, 0.006, M=_T(x0, ys, zs) @ _Ry(-math.pi / 2), seg=24, bevel=0.0015)
    B.cyl(M['brass'], 0.010, 0.006, max(0.010, L - 0.016), M=_T(x0, ys, zs) @ _Ry(-math.pi / 2), seg=20)
    B.cyl(M['shadow'], 0.0125, max(0.010, L - 0.016), L, M=_T(x0, ys, zs) @ _Ry(-math.pi / 2), seg=20, bevel=0.003)
    st = B.build(PFX + f'{ROOM} – door D brass skirting stop (MZ-12 face)'); st['projection_mm'] = round((XC - xleaf) * 1000)
    hx = _wbox(handle)[1].x if handle is not None else None
    tip = min(pts, key=lambda p_: p_.y)
    LOG['notes'].append(f'door D: parked {DOORD_PARK:.0f} deg, stop {(XC - xleaf) * 1000:.0f} mm from the column face at y {ys}, z {zs}; '
                        f'lever max x {hx:.3f} (column {XC}); leaf tip ({tip.x:.3f}, {tip.y:.3f})')
    return root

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
    """rev 3: 950 x 2380 x 35 pocket leaf in the MASTER (old) teak of the bedroom doors: stiles 90, top rail 90, lock rail 120 at ~1.0, bottom
    rail 160; neutral reeded glass (8 mm reeds, IOR 1.5) above, a SOLID fielded panel below on both faces (no cane); antique-brass pull trays
    150 x 40 x 12 deep each face + edge pull. Runs in a 63 mm steel pocket-frame cavity (14 clear each side).
    Local frame: leaf centred on the partition line x, leading edge at y = 0, the leaf runs to y = -0.95 (into the pocket); bottom z = 0.008."""
    teak, brass = M['mteak'], M['brass']; Wl, Hl, t = 0.950, 2.380, LEAF_T; st, tr, lr, br = 0.090, 0.090, 0.120, 0.160; zl = 1.00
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
        A.box(teak, s * 0.009, s * (t / 2 - 0.004), y0 + st + 0.045, y1 - st - 0.045, za + 0.045, zb - 0.045, grain='z', bevel=0.005, seg=3)
    A.box(M['reeded'], -0.004, 0.004, y0 + st, y1 - st, zl + lr / 2, Hl - tr, grain='z', bevel=0)
    for s in (-1, 1):
        # rev 5: the 150 x 40 x 12 antique-brass flush tray reads as brass (the rev 4 dark 'recess' box sat flush in the stile face and read
        # as a black slot): a brass tray floor 0.4 proud of the teak inside the 1.5-proud brass rim (the 12 mm recess is the joiner's cut)
        A.box(brass, s * (t / 2) - 0.0010, s * (t / 2) + 0.0004, -0.0785, -0.0415, zl - 0.0735, zl + 0.0735, grain='z', bevel=0.0006)
        A.box(brass, s * (t / 2) - 0.0015, s * (t / 2) + 0.0015, -0.086, -0.034, zl + 0.073, zl + 0.083, grain='y', bevel=0.0012)
        A.box(brass, s * (t / 2) - 0.0015, s * (t / 2) + 0.0015, -0.086, -0.034, zl - 0.083, zl - 0.073, grain='y', bevel=0.0012)
        A.box(brass, s * (t / 2) - 0.0015, s * (t / 2) + 0.0015, -0.086, -0.078, zl - 0.075, zl + 0.075, grain='z', bevel=0.0012)
        A.box(brass, s * (t / 2) - 0.0015, s * (t / 2) + 0.0015, -0.042, -0.034, zl - 0.075, zl + 0.075, grain='z', bevel=0.0012)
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
    piece['wall_rect'] = list(w19['rect']); piece['a2'] = 'D1 opens out, parks at 84 deg on a brass stop clear of the RCC block face'
    bpy.context.view_layer.update(); return piece

def d1_hardware(M, piece):
    """rev 2 (D1 clashed with the block when parked): a 15 mm teak jamb packer sets the leaf + 3 brass butts 15 off the block line; the
    landing-side lever becomes a recessed antique-brass flush pull on both faces (<= 10 proud); an antique-brass wall door stop on the
    block face at x -4.12, z 0.12 parks the leaf at 84 deg; a concealed overhead closer makes it self-closing (rendered closed in the hero
    shots). The leaf + pulls hang on a pivot empty (rotation_euler.z = park; -84 deg more closes it)."""
    if piece is None: return None
    fam = _family(piece); bpy.context.view_layer.update()
    leaf = next((q for q in fam if q.name.endswith(' leaf')), None)
    if leaf is None: LOG['notes'].append('D1 leaf not found'); return None
    for q in fam:
        if q.name.endswith(' handle'):
            LOG['removed'].append(q.name + '  [D1 lever -> recessed flush pull (hit the block skim)]'); bpy.data.objects.remove(q, do_unlink=True)
    fam = _family(piece)
    for q in fam:                                                                  # packer: leaf + hinges 15 mm off the block line
        if q.name.endswith(' leaf') or ' hinge ' in q.name:
            q.matrix_world = _T(0, -D1_PACK, 0) @ q.matrix_world
    bpy.context.view_layer.update(); lo, hi = _wbox(leaf); t = hi.y - lo.y
    pv = bpy.data.objects.new(PFX + 'D1 leaf pivot', None); bpy.context.scene.collection.objects.link(pv)
    pv.location = (lo.x, hi.y, 0.0); bpy.context.view_layer.update()
    pv.parent = piece; pv.matrix_parent_inverse = piece.matrix_world.inverted(); bpy.context.view_layer.update()
    for col in list(pv.users_collection): col.objects.unlink(pv)
    for col in piece.users_collection: col.objects.link(pv)
    mw = leaf.matrix_world.copy(); leaf.parent = pv; leaf.matrix_parent_inverse = pv.matrix_world.inverted(); leaf.matrix_world = mw
    # recessed flush pulls (100 x 26, brass rim 2 proud) on both faces, 60 from the free edge, z 1.00 - built in the parked (90 deg) pose
    A = Acc(161); xc = hi.x - 0.075
    for yf, sg in ((hi.y, 1), (lo.y, -1)):
        A.box(M['shadow'], xc - 0.013, xc + 0.013, yf - sg * 0.007, yf + sg * 0.0004, 0.95, 1.05, grain='z', bevel=0.002)
        for (x0, x1, z0, z1) in ((xc - 0.017, xc + 0.017, 1.046, 1.050), (xc - 0.017, xc + 0.017, 0.950, 0.954), (xc - 0.017, xc - 0.013, 0.95, 1.05), (xc + 0.013, xc + 0.017, 0.95, 1.05)):
            A.box(M['brass'], x0, x1, yf - sg * 0.0005, yf + sg * 0.002, z0, z1, grain='z', bevel=0.0008)
    pl = A.build(PFX + 'D1 recessed flush pulls (both faces)'); pl.parent = pv; pl.matrix_parent_inverse = pv.matrix_world.inverted()
    for col in list(pl.users_collection): col.objects.unlink(pl)
    for col in piece.users_collection: col.objects.link(pl)
    if pl.name in LOG['created']: pass
    pv.rotation_euler.z = -math.radians(90.0 - D1_PARK); bpy.context.view_layer.update()
    pv['park_rz'] = pv.rotation_euler.z; pv['closed_rz'] = pv.rotation_euler.z - math.radians(D1_PARK)
    # wall door stop on the block skim: antique brass, rubber tip touching the parked leaf's north face at x -4.12
    xs, zs = -4.12, 0.12; d = xs - pv.location.x; yleaf = pv.location.y - d * math.sin(math.radians(90.0 - D1_PARK))
    L = (BLKY - SKIM) - yleaf - 0.001
    B = Acc(162)
    B.cyl(M['brass'], 0.022, 0.0, 0.006, M=_T(xs, BLKY - SKIM, zs) @ _Rx(math.pi / 2), seg=24, bevel=0.0015)            # rose
    B.cyl(M['brass'], 0.011, 0.006, L - 0.016, M=_T(xs, BLKY - SKIM, zs) @ _Rx(math.pi / 2), seg=20)                     # stem
    B.cyl(M['shadow'], 0.013, L - 0.016, L, M=_T(xs, BLKY - SKIM, zs) @ _Rx(math.pi / 2), seg=20, bevel=0.003)           # rubber buffer
    st = B.build(PFX + f'{WIN} – D1 brass wall door stop (block face)'); st['projection_mm'] = round(L * 1000)
    LOG['notes'].append(f'D1: packer {D1_PACK * 1000:.0f}, parked {D1_PARK:.0f} deg on a {L * 1000:.0f} mm brass stop at x {xs}, z {zs}; lever -> flush pull; overhead closer')
    bpy.context.view_layer.update(); return pv

# ================================================================================================ 5. joinery (s = +1: west run, front faces +x;  s = -1: east run, front faces -x)
LIP = 0.040   # teak lip 40 below the shelf (62 overall with the 22 board)
STRIPS = []   # (name, location, direction, length, energy, kind) collected by the joinery, turned into hidden area lights by strips()

def _shelf(A, M, xb, xf, yb, ya, ztop, s=1, strip=None):
    """rev 3: 22 mm open shelf board in the pale liner + 40 mm-deep teak lip flush with the run front. The LED channel (10 deep, opal diffuser,
    non-emissive) is on the BACK face of the lip, 22-34 behind the nose, and faces the back panel (40 deg down): a viewer in the passage only
    ever sees the lip's front / underside, never the emitting face (a back-facing strip cannot be seen from in front of the lip)."""
    A.box(M['liner'], xb, xf - s * 0.020, yb + 0.0005, ya - 0.0005, ztop - 0.022, ztop, grain='y', bevel=0.002)
    A.box(M['teak'], xf - s * 0.022, xf, yb + 0.0005, ya - 0.0005, ztop - 0.022 - LIP, ztop, grain='y', bevel=0.003)
    A.box(M['shadow'], xf - s * 0.032, xf - s * 0.022, yb + 0.03, ya - 0.03, ztop - 0.022 - 0.034, ztop - 0.022, grain='y', bevel=0.001)   # channel
    A.box(M['opal_plain'], xf - s * 0.034, xf - s * 0.032, yb + 0.032, ya - 0.032, ztop - 0.022 - 0.030, ztop - 0.026, grain='y', bevel=0)
    if strip:
        STRIPS.append((strip, (xf - s * 0.036, (ya + yb) / 2, ztop - 0.040), (-s * math.cos(math.radians(40)), 0.0, -math.sin(math.radians(40))),
                       (ya - yb) - 0.07, None, 'shelf'))

def _stile_strips(A, M, xf, ya, yb, z0, z1, s, tag):
    """rev 3: vertical 2700 K LED in a 10 mm channel on the inside of each bay's two side panels, 30 behind the front, opal cover facing
    diagonally into the bay (4 W/m); hidden from the passage behind the 22 panel edge (only the light on the garments / shelves reads)"""
    for yy, sy in ((ya, -1), (yb, 1)):
        # rev 3b: the profile sits in a 10 x 6 groove routed INTO the panel face (flush, dark anodised lip), so no lit line reads from the passage
        A.box(M['shadow'], xf - s * 0.042, xf - s * 0.028, yy + sy * 0.0003, yy + sy * 0.0008, z0, z1, grain='z', bevel=0)
        d = Vector((-s * 0.6, sy * 0.8, 0.0)).normalized()
        STRIPS.append((f'{tag} {"NS"[sy > 0]}', (xf - s * 0.035, yy + sy * 0.004, (z0 + z1) / 2), tuple(d), z1 - z0, None, 'stile'))

def _panel(A, M, xb, xf, yb, ya, z0, z1, s, outer=0):
    """rev 5: a 22 mm carcass division: an old-teak 22 x 22 front stile (the only teak seen inside a bay) with the pale ash liner behind it;
    at the run ends (outer = +1 north face exposed, -1 south face exposed) the exposed half of the thickness stays old teak"""
    A.box(M['teak'], xf - s * 0.022, xf, yb, ya, z0, z1, grain='z', bevel=0.0025)
    if outer == 0:
        A.box(M['liner'], xb, xf - s * 0.022, yb + 0.0003, ya - 0.0003, z0, z1, grain='z', bevel=0.0015); return
    ym = (ya + yb) / 2
    (ta, tb_), (la, lb) = ((ym, ya), (yb, ym)) if outer > 0 else ((yb, ym), (ym, ya))
    A.box(M['teak'], xb, xf - s * 0.022, ta + 0.0002, tb_, z0, z1, grain='z', bevel=0.0015)
    A.box(M['liner'], xb, xf - s * 0.022, la, lb - 0.0002, z0, z1, grain='z', bevel=0.0015)

def _rail(A, brass, xr, ya, yb, zr):
    """oval aged-brass wardrobe rail (30 x 15) along y with end sockets on the bay panels"""
    L = (ya - yb) - 0.004
    tb = bmesh.new(); bmesh.ops.create_cone(tb, cap_ends=True, cap_tris=False, segments=20, radius1=1.0, radius2=1.0, depth=L)
    bmesh.ops.scale(tb, vec=(0.0075, 0.015, 1.0), verts=tb.verts)
    A.add_bm(tb, brass, 'z', _T(xr, (ya + yb) / 2, zr) @ _Rx(math.pi / 2))
    for y, s in ((ya, -1), (yb, 1)):
        A.cyl(brass, 0.022, 0, 0.012, M=_T(xr, y, zr) @ _Rx(s * -math.pi / 2), seg=20, bevel=0.003)

def _band_door(A, M, xf, ya, yb, za, zb, s=1, pull_end=1):
    """rev 3 SLIDING top-band leaf (bypass, two tracks): 20 thick frame-and-panel, 60 stiles / rails, fielded panel set back 8, and a
    recessed antique-brass flush pull near the leaf's outer end (nothing proud, so the leaves pass each other); front plane xf facing s*x"""
    teak = M['teak']; fr = 0.060; t = 0.020
    A.box(teak, xf - s * t, xf, yb, yb + fr, za, zb, grain='z', bevel=0.0025)
    A.box(teak, xf - s * t, xf, ya - fr, ya, za, zb, grain='z', bevel=0.0025)
    A.box(teak, xf - s * t, xf, yb + fr - 0.001, ya - fr + 0.001, za, za + fr, grain='y', bevel=0.0025)
    A.box(teak, xf - s * t, xf, yb + fr - 0.001, ya - fr + 0.001, zb - fr, zb, grain='y', bevel=0.0025)
    A.box(teak, xf - s * t, xf - s * 0.008, yb + fr, ya - fr, za + fr, zb - fr, grain='y', bevel=0.006, seg=3)
    yp = (ya - 0.11) if pull_end > 0 else (yb + 0.11)
    _flush_pull(A, M, xf, yp, za + 0.035, s)

DOORS = {}   # band leaves per side: list of (y north, y south, plane x) - sliding, for the checks

LAND_RAISE = 0.020   # rev 5: west band floor over the landing raised to 2.420 (D1's 2.375 leaf top sweeps under it: 45 clear, was 25)

def _top_band(A, M, xb, xf, yb0, yb1, sec_lines, s, lip_from, fill=0.0, side='W', land=None):
    """closed cupboard band ZB..H from yb0 (north) to yb1 (south): carcass bottom + back, end panels; per section two SLIDING leaves on
    two tracks (front leaf on the front track, rear leaf 24 behind it, 20 overlap at the meeting stiles), doors 2.404..2.815,
    a 45 crown and a 40 fascia scribed to the ceiling above. 70 teak scribe filler at the south end."""
    teak = M['teak']; bt = 0.012; DOORS[side] = []
    yl = land if land is not None else yb0; dz = LAND_RAISE if land is not None else 0.0        # floor raised north of y = land
    A.box(M['liner'], xb, xf - s * 0.046, yb1, yl, ZB, ZB + T, grain='y', bevel=0.002)
    if land is not None:
        A.box(M['liner'], xb, xf - s * 0.046, yl, yb0, ZB + dz, ZB + dz + T, grain='y', bevel=0.002)
        A.box(teak, xf - s * 0.046, xf, yl, yb0 - 0.020, ZB + dz, ZB + dz + 0.004, grain='y', bevel=0.001)   # bottom track rail on the raised floor
    A.box(M['liner'], xb, xb + s * bt, yb1 + 0.001, yb0 - 0.001, ZB + T, H, grain='y', bevel=0)
    A.box(teak, xb, xf - s * 0.046, yb0 - 0.020, yb0, ZB + dz, H, grain='z', bevel=0.0015)
    A.box(teak, xb, xf - s * 0.046, yb1, yb1 + 0.020, ZB, H, grain='z', bevel=0.0015)
    A.box(teak, xf - s * 0.046, xf, yb1, lip_from, ZB - 0.025, ZB + 0.004, grain='y', bevel=0.003)            # lip + bottom track rail
    A.box(M['shadow'], xf - s * 0.044, xf - s * 0.002, yb1 + fill, yl, ZB + 0.004, ZB + 0.006, grain='y', bevel=0)   # track grooves
    if land is not None: A.box(M['shadow'], xf - s * 0.044, xf - s * 0.002, yl, yb0 - 0.020, ZB + dz + 0.004, ZB + dz + 0.006, grain='y', bevel=0)
    secs = list(zip([yb0] + sec_lines, sec_lines + [yb1]))
    for si, (sa, sb) in enumerate(secs):
        last = si == len(secs) - 1
        sa_ = sa - (0.020 if si == 0 else 0.0); sb_ = sb + ((fill if fill > 0 else 0.020) if last else 0.0)
        dw = (sa_ - sb_) / 2
        for k in range(2):
            ya = sa_ - k * dw + (0.010 if k == 1 else 0.0); yb = sa_ - (k + 1) * dw - (0.010 if k == 0 else 0.0)   # 20 overlap
            plane = xf if k == 0 else xf - s * 0.024
            zd = ZB + 0.006 + (dz if (land is not None and sb_ >= yl - 0.002) else 0.0)          # landing section rides on the raised floor
            _band_door(A, M, plane, ya - 0.002, yb + 0.002, zd, DOOR_TOP, s=s, pull_end=(1 if k == 0 else -1))
            DOORS[side].append((round(ya, 4), round(yb, 4), round(plane, 4)))
    if fill > 0:                                                                                       # scribe filler, flush with the front track
        A.box(teak, xf - s * 0.020, xf, yb1, yb1 + fill - 0.002, ZB, DOOR_TOP, grain='z', bevel=0.002)
    A.box(teak, xf - s * 0.050, xf, yb1, yb0, DOOR_TOP, DOOR_TOP + 0.005, grain='y', bevel=0.001)        # top track / head rail
    A.box(teak, xf - s * 0.020, xf + s * 0.022, yb1, yb0, DOOR_TOP + 0.005, H - 0.040, grain='y', bevel=0.004)   # 45 crown
    A.box(teak, xf - s * 0.020, xf + s * 0.004, yb1, yb0, H - 0.040, H, grain='y', bevel=0.002)          # 40 scribed fascia
    A.box(teak, xf - s * 0.046, xf - s * 0.020, yb1, yb0, DOOR_TOP + 0.005, H, grain='y', bevel=0)      # head block behind the crown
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
    A.box(M['liner'], xb, xb + bt, YE + 0.001, JY0 - 0.001, 0.10, ZB, grain='z', bevel=0)             # rev 3: pale ash / linen-wrapped back
    for i, (ya, yb) in enumerate(W_PANELS):                                                        # rev 5: teak stile + ash liner divisions
        z0 = 0.0 if i in (0, len(W_PANELS) - 1) else 0.10
        _panel(A, M, xb, xf, yb, ya, z0, ZB, 1, outer=(1 if i == 0 else (-1 if i == len(W_PANELS) - 1 else 0)))
    for (ya, yb) in (W_PANELS[0], W_PANELS[-1]):                                                    # returns to the wall (batten / cavity gap)
        A.box(teak, XW + 0.001, xb + 0.001, yb, ya, 0.0, ZB, grain='z', bevel=0.0015)
    yi0, yi1 = W_PANELS[0][1], W_PANELS[-1][0]
    A.box(teak, xb + bt, xf - 0.050, yi1, yi0, 0.0, 0.10, grain='y', bevel=0.002)                    # recessed plinth
    A.box(sh, xf - 0.051, xf - 0.049, yi1, yi0, 0.0, 0.004, grain='y', bevel=0)
    for i, (ya, yb) in enumerate(W_BAYS):
        A.box(M['liner'], xb + bt, xf - 0.022, yb, ya, 0.10, 0.122, grain='y', bevel=0.002)             # base board (liner) + teak nosing
        A.box(teak, xf - 0.022, xf, yb + 0.0005, ya - 0.0005, 0.10, 0.122, grain='y', bevel=0.002)
        _shelf(A, M, xb + bt, xf, yb, ya, SH, 1, strip=f'west {"AB"[i]} z2.10')                     # bag shelf 2.10 (lip + rear-facing strip)
        _stile_strips(A, M, xf, ya, yb, 0.15, 1.95, 1, f'west {"AB"[i]} stile')
    xr = (xb + xf) / 2 + 0.01
    _rail(A, brass, xr, W_BAYS[0][0], W_BAYS[0][1], 1.98)                                            # WA long hang
    _rail(A, brass, xr, W_BAYS[1][0], W_BAYS[1][1], 1.98)                                            # WB double hang
    _rail(A, brass, xr, W_BAYS[1][0], W_BAYS[1][1], 1.03)
    mids = [(a + b) / 2 for a, b in W_PANELS]
    secs = _top_band(A, M, xb, xf, BLKY - SKIM, YS, mids, 1, JY0, fill=FILL, side='W', land=mids[0])
    A.box(teak, xf - 0.045, xf + 0.004, YE - 0.004, YE + 0.024, 0.0, ZB, grain='z', bevel=0.012, seg=4)   # 45 rounded-nose return at the alcove end
    for yv in (-6.95, -7.70):                                                                          # brass grille vents (cavity)
        A.box(brass, xf - 0.052, xf - 0.049, yv - 0.15, yv + 0.15, 0.03, 0.07, grain='y', bevel=0.001)
    o = A.build(PFX + f'{WIN} – teak storage run (west wall)'); o['band_sections'] = [round(v, 4) for v in secs]
    return [o]

def joinery_east(M):
    """400-deep run on the partition's passage face: own 12 mm teak back, stands 6 mm off P on its own plinth; fixed only to the floor,
    a ceiling batten in the band and the solid zone of P south of the pocket end stud (no fixings into the pocket skins)"""
    teak, brass, sh = M['teak'], M['brass'], M['shadow']
    A = Acc(32); xb, xf = EBK, EF; bt = 0.012; s = -1
    A.box(M['liner'], xb - bt, xb, YE + 0.001, EY0 - 0.001, 0.0, ZB, grain='z', bevel=0)              # own back (screw-removable in front of the pocket), liner face
    for i, (ya, yb) in enumerate(E_PANELS):                                                        # rev 5: teak stile + ash liner divisions
        z0 = 0.0 if i in (0, len(E_PANELS) - 1) else 0.10
        _panel(A, M, xb - bt, xf, yb, ya, z0, ZB, s, outer=(1 if i == 0 else (-1 if i == len(E_PANELS) - 1 else 0)))
    yi0, yi1 = E_PANELS[0][1], E_PANELS[-1][0]
    A.box(teak, xf + 0.050, xb - bt, yi1, yi0, 0.0, 0.10, grain='y', bevel=0.002)
    A.box(sh, xf + 0.049, xf + 0.051, yi1, yi0, 0.0, 0.004, grain='y', bevel=0)
    for (ya, yb) in E_BAYS:
        A.box(M['liner'], xf + 0.022, xb - bt, yb, ya, 0.10, 0.122, grain='y', bevel=0.002)
        A.box(teak, xf, xf + 0.022, yb + 0.0005, ya - 0.0005, 0.10, 0.122, grain='y', bevel=0.002)
    xi = xb - bt                                                                                       # inside face of the back
    # ---- EA: 4 drawers (flush fronts, recessed brass pulls), teak worktop 930, open shelves 1320 / 1710 / 2100
    (ya, yb) = E_BAYS[0]
    for (za, zb) in ((0.125, 0.385), (0.388, 0.648), (0.651, 0.789), (0.792, 0.927)):
        A.box(teak, xf, xf + 0.020, yb + 0.003, ya - 0.003, za, zb, grain='y', bevel=0.003)
        A.box(sh, xf + 0.020, xf + 0.021, yb + 0.003, ya - 0.003, za, zb, grain='y', bevel=0)         # drawer box line in the gap
        _flush_pull(A, M, xf, (ya + yb) / 2, za + (zb - za) * 0.62, s)
    A.box(teak, xf, xi, yb + 0.0005, ya - 0.0005, 0.930, 0.960, grain='y', bevel=0.006, seg=3)        # worktop (flush: passage stays 950)
    for zt in (1.32, 1.71, SH):
        _shelf(A, M, xi, xf, yb, ya, zt, s, strip=f'east A z{zt:.2f}')
    _stile_strips(A, M, xf, ya, yb, 0.97, 1.95, s, 'east A stile')
    # ---- EB: 5 shoe levels (base 122 + shelves 290 / 460 / 630 / 800, brass shoe rods), shelf 1000, end-on short hang 1980, shelf 2100
    (ya, yb) = E_BAYS[1]
    for zt in (0.29, 0.46, 0.63, 0.80):
        A.box(M['liner'], xf + 0.003, xi, yb + 0.0005, ya - 0.0005, zt - 0.018, zt, grain='y', bevel=0.002)
    for zt in (0.122, 0.29, 0.46, 0.63, 0.80):
        A.cyl(brass, 0.005, -(ya - yb) / 2 + 0.0005, (ya - yb) / 2 - 0.0005, M=_T(xf + 0.016, (ya + yb) / 2, zt + 0.030) @ _Rx(math.pi / 2), seg=12)
    _shelf(A, M, xi, xf, yb, ya, 1.00, s, strip='east B z1.00')
    _shelf(A, M, xi, xf, yb, ya, SH, s, strip='east B z2.10')
    _stile_strips(A, M, xf, ya, yb, 0.15, 1.95, s, 'east B stile')
    yc = (ya + yb) / 2                                                                                 # end-on rail (front-to-back) on two drops
    for xd in (xf + 0.058, xi - 0.025):
        A.box(brass, xd - 0.006, xd + 0.006, yc - 0.006, yc + 0.006, 1.975, SH - 0.022, grain='z', bevel=0.002)
    A.cyl(brass, 0.0095, 0, (xi - 0.025) - (xf + 0.050), M=_T(xf + 0.050, yc, 1.98) @ _Ry(math.pi / 2), seg=16, bevel=0.002)
    A.box(teak, xf - 0.004, xf + 0.045, YE - 0.004, YE + 0.024, 0.0, ZB, grain='z', bevel=0.012, seg=4)   # 45 rounded-nose return at the alcove end
    mids = [(a + b) / 2 for a, b in E_PANELS]
    secs = _top_band(A, M, xb, xf, BLKY - SKIM, YS, mids, s, BLKY - SKIM, fill=FILL, side='E')
    o = A.build(PFX + f'{WIN} – teak storage run (east, on the partition)'); o['band_sections'] = [round(v, 4) for v in secs]
    return [o]

# ================================================================================================ 6. garments, sarees, shoes, folded knits, bags
# rev 3 garment palette (hero set): ~40 % ivory / ecru, 25 % indigo, 20 % olive, 15 % madder; no bright orange
IVORY, ECRU, OAT = '#efe6d4', '#e2d5bb', '#d6c6a6'
INDIGO, INDIGO2 = '#2b3a55', '#3a4c6e'
OLIVE, OLIVE2 = '#5f6b3e', '#727c4c'
MADDER = '#8e3b2e'

def _hanger_parts(W, seated=True, bar=False, arms=True):
    """6 mm flat teak hanger following the garment's shoulder line just inside the shell (only the hook shows), + an antique-brass hook
    seated ON the rail (oval 15 x 30: hook inner radius 19.5 about a centre 0.8 below the rail centre -> the wire sits on the rail top).
    Local frame: hook point at z = +0.045 (rail centre), garment shoulder line at z = 0. Returns [(bmesh, role)] role in teak / brass"""
    out = []
    if arms:
        n = 9; xs = np.linspace(-0.36 * W, 0.36 * W, n)
        def zc(x): return -0.040 - 0.090 * (abs(x) / (W / 2)) ** 1.3
        bm = bmesh.new(); top = []; bot = []
        for x in xs:
            for yy in (-0.003, 0.003):
                top.append(bm.verts.new((x, yy, zc(x) + 0.009))); bot.append(bm.verts.new((x, yy, zc(x) - 0.009)))
        for i in range(n - 1):
            a0, a1, b0, b1 = 2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 3
            for f in ((top[a0], top[b0], top[b1], top[a1]), (bot[a0], bot[a1], bot[b1], bot[b0]), (top[a0], bot[a0], bot[b0], top[b0]), (top[a1], top[b1], bot[b1], bot[a1])):
                bm.faces.new(f)
        bm.faces.new((top[0], top[1], bot[1], bot[0])); bm.faces.new((top[-2], bot[-2], bot[-1], top[-1]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); out.append((bm, 'teak'))
    if bar:
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.007, radius2=0.007, depth=0.80 * W)
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'Y')); bmesh.ops.translate(bm, vec=(0, 0, -0.005), verts=bm.verts)
        out.append((bm, 'teak'))
    rh = 0.0195; cz = 0.045 - 0.0008 if seated else 0.045
    pts = [Vector((0, 0, -0.030 if arms else -0.005)), Vector((0, 0, cz - rh))] + [Vector((rh * math.sin(t), 0, cz + rh * math.cos(t))) for t in np.linspace(math.pi, -0.7, 10)]
    bm = bmesh.new(); seg = 6; rings = []
    for i, p_ in enumerate(pts):
        t_ = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); a_ = t_.orthogonal().normalized(); b_ = t_.cross(a_)
        rings.append([bm.verts.new(p_ + 0.0022 * (math.cos(2 * math.pi * k / seg) * a_ + math.sin(2 * math.pi * k / seg) * b_)) for k in range(seg)])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(seg): bm.faces.new((r0[k], r0[(k + 1) % seg], r1[(k + 1) % seg], r1[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1]); out.append((bm, 'brass'))
    return out

def _sweep_bm(bm, path, radii, flat=0.5, seg=12, cap=True):
    """tube along a polyline path (list of Vector), elliptical section (radius r, depth r*flat along local y), returns nothing (adds to bm)"""
    rings = []
    for i, p_ in enumerate(path):
        t_ = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        a_ = Vector((0, 1, 0)).cross(t_); a_ = a_.normalized() if a_.length > 1e-6 else Vector((1, 0, 0))
        r = radii[i]; ring = []
        for k in range(seg):
            th = 2 * math.pi * k / seg
            ring.append(bm.verts.new(p_ + a_ * (r * math.cos(th)) + Vector((0, 1, 0)) * (r * flat * math.sin(th))))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(seg): bm.faces.new((r0[k], r0[(k + 1) % seg], r1[(k + 1) % seg], r1[k]))
    if cap: bm.faces.new(rings[0][::-1])

def _shirt_bm(kind, W, L, T, rs):
    """rev 4 procedural hung garment (local frame: shoulders along x, front faces +y, hangs down from the shoulder line z = 0):
    body tube with a real shoulder slope (55 mm drop to the sleeve head), chest / waist shaping and a shirt-tail hem, soft vertical front
    creases growing towards the hem, two sleeves hanging at the sides (long: cuffs at ~0.58, short: 0.20), a collar (shirt: stand + two
    pointed leaves; kurta: mandarin band; blouse / tunic: bound round neck) and a front placket with buttons.
    Returns (cloth bmesh, button bmesh)."""
    bm = bmesh.new(); bt = bmesh.new()
    a0 = W / 2; nu, nv = 28, 30; ph = rs.rand(4) * 6.28; drop = rs.uniform(0.060, 0.075)
    tail = 0.035 if kind == 'shirt' else 0.0; flare = {'shirt': 0.97, 'kurta': 1.06, 'blouse': 0.95, 'tunic': 1.02}[kind]
    def hw(zz):                                  # half width down the body
        t = -zz / L
        if t < 0.30: return a0 * (1.0 - 0.12 * min(1.0, t / 0.12))
        if t < 0.60: return a0 * (0.88 - 0.04 * (t - 0.30) / 0.30)
        return a0 * (0.84 + (flare - 0.06 - 0.84) * (t - 0.60) / 0.40)
    def hd(x, zz):                               # half depth: thin at the shoulder seam, fuller over the hanger, flat below
        f = min(1.0, -zz / 0.07); full = T / 2 + (0.022 - T / 2 if T / 2 < 0.022 else 0.0) * math.exp(-(x / 0.10) ** 2) * max(0.0, 1 + zz / 0.30)
        return 0.006 + (full - 0.006) * (f ** 0.6)
    V = {}
    for j in range(nv):
        v = (j / (nv - 1)) ** 1.15; zz = -0.002 - (L - 0.002) * v
        for i in range(nu):
            t = 2 * math.pi * i / nu; c, s_ = math.cos(t), math.sin(t)
            a = hw(zz); x = a * math.copysign(abs(c) ** 0.30, c)
            b = hd(x, zz); y = b * math.copysign(abs(s_) ** 0.6, s_)
            z = zz - drop * (abs(x) / a0) ** 1.3 * max(0.0, 1 - (-zz) / 0.22)               # shoulder slope at the top only
            hang = -zz / L
            if abs(s_) > 0.3:                                                                  # soft vertical front / back creases
                y += math.copysign(1, s_) * (0.0015 + 0.0045 * hang) * math.sin(x * 2 * math.pi / 0.085 + ph[0 if s_ > 0 else 1]) * min(1.0, abs(x) / 0.03)
            if j == nv - 1 and tail: z -= tail * (1 - (x / a0) ** 2)                            # shirt tail
            V[i, j] = bm.verts.new((x, y, z))
    for j in range(nv - 1):
        for i in range(nu): bm.faces.new((V[i, j], V[(i + 1) % nu, j], V[(i + 1) % nu, j + 1], V[i, j + 1]))
    bm.faces.new([V[i, 0] for i in range(nu)][::-1])
    # sleeves hanging at the sides
    sl = {'shirt': 0.60, 'kurta': 0.58, 'blouse': 0.20, 'tunic': 0.42}[kind] * (L / 0.78 if kind == 'shirt' else 1.0)
    sl = min(sl, L * 0.92); r0 = 0.048 * W / 0.44
    for sx in (-1, 1):
        ns = 9; path = []; rad = []
        for k in range(ns):
            t = k / (ns - 1)
            px = sx * (a0 - 0.046 + 0.010 * t)                                                 # inside the shoulder width (fits the 568 bay)
            path.append(Vector((px, 0.010 * t + 0.004 * math.sin(ph[2] + t * 3), -drop - 0.030 - sl * t)))
            rad.append(r0 * (1 - 0.30 * t) if not (kind in ('shirt',) and t > 0.88) else r0 * 0.76)   # cuff band
        _sweep_bm(bm, path, rad, flat=0.42, seg=12)
    yf = lambda zz: hd(0.0, zz) + 0.0010
    if kind == 'shirt':                                                                        # collar stand + two pointed leaves
        rg = []
        for zc_, sc_ in ((-0.018, 1.0), (0.020, 0.93)):
            rg.append([bm.verts.new((0.070 * sc_ * math.cos(2 * math.pi * k / 20), 0.040 * sc_ * math.sin(2 * math.pi * k / 20) - 0.004, zc_ + 0.006 * math.sin(2 * math.pi * k / 20)))
                       for k in range(20)])
        for k in range(20): bm.faces.new((rg[0][k], rg[0][(k + 1) % 20], rg[1][(k + 1) % 20], rg[1][k]))
        for sx in (-1, 1):                                                                     # collar leaves folded down over the stand front
            q = [bm.verts.new(p) for p in ((sx * 0.006, 0.046, 0.016), (sx * 0.062, 0.030, 0.014), (sx * 0.072, 0.046, -0.030), (sx * 0.030, 0.050, -0.062))]
            bm.faces.new(q if sx > 0 else q[::-1])
        pz0 = -0.035; pz1 = -L * 0.98
    elif kind == 'kurta':                                                                      # mandarin band
        rg = [[bm.verts.new((0.066 * math.cos(2 * math.pi * k / 20), 0.038 * math.sin(2 * math.pi * k / 20) - 0.003, zc_)) for k in range(20)] for zc_ in (-0.016, 0.016)]
        for k in range(20): bm.faces.new((rg[0][k], rg[0][(k + 1) % 20], rg[1][(k + 1) % 20], rg[1][k]))
        pz0 = -0.030; pz1 = -0.32
    else:                                                                                      # bound round neck
        rg = [[bm.verts.new((0.075 * math.cos(2 * math.pi * k / 20), 0.030 * math.sin(2 * math.pi * k / 20), zc_)) for k in range(20)] for zc_ in (-0.004, 0.004)]
        for k in range(20): bm.faces.new((rg[0][k], rg[0][(k + 1) % 20], rg[1][(k + 1) % 20], rg[1][k]))
        pz0 = -0.025; pz1 = -0.20 if kind == 'tunic' else -0.0
    if pz1 < pz0 - 0.05:                                                                       # placket strip + buttons
        n_ = 12; zs_ = [pz0 + (pz1 - pz0) * k / (n_ - 1) for k in range(n_)]
        left = [bm.verts.new((-0.016, yf(z_) + 0.0015, z_)) for z_ in zs_]; right = [bm.verts.new((0.016, yf(z_) + 0.0015, z_)) for z_ in zs_]
        for k in range(n_ - 1): bm.faces.new((left[k], right[k], right[k + 1], left[k + 1]))
        nb = max(2, int((pz0 - pz1) / 0.090))
        for k in range(nb + 1):
            z_ = pz0 - 0.03 - (pz0 - pz1 - 0.06) * k / max(1, nb)
            tb = bmesh.new(); bmesh.ops.create_cone(tb, cap_ends=True, cap_tris=False, segments=10, radius1=0.0055, radius2=0.0055, depth=0.002)
            bmesh.ops.rotate(tb, verts=tb.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'X'))
            bmesh.ops.translate(tb, vec=(0, yf(z_) + 0.0035, z_), verts=tb.verts)
            me_ = bpy.data.meshes.new('_tmpbtn'); tb.to_mesh(me_); tb.free(); bt.from_mesh(me_); bpy.data.meshes.remove(me_)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm, bt

def _folded_piece_bm(w, d, th, rs):
    """rev 4 folded garment: crisp 90-degree corners (3 mm radius) at the back and sides, the FOLD (a half-round of the piece's
    thickness) on the -x face towards the passage, a flat top with 1-2 mm of hand-unevenness, a slight skew along y"""
    bm = bmesh.new(); prof = []; rr = 0.003; h = th / 2
    for k in range(9):                                       # fold: half-round on -x, slightly flattened
        a = math.pi / 2 + math.pi * k / 8; prof.append((-w / 2 + h * 0.85 + h * 0.85 * math.cos(a), h * math.sin(a)))
    for cx, cz, a0_ in ((w / 2 - rr, -h + rr, -math.pi / 2), (w / 2 - rr, h - rr, 0.0)):
        for k in range(4): a = a0_ + (math.pi / 2) * k / 3; prof.append((cx + rr * math.cos(a), cz + rr * math.sin(a)))
    ny = 7; rings = []; sk = rs.uniform(-0.006, 0.006); bulge = rs.uniform(0.0008, 0.002)
    for j in range(ny):
        yy = -d / 2 + d * j / (ny - 1); t = yy / (d / 2)
        dx = sk * t + rs.normal(0, 0.0012)
        ring = []
        for (px, pz) in prof:
            top = pz > 0.3 * h; cz = pz + (bulge * (1 - t * t) * (1 - (2 * px / w) ** 2) if top else 0.0)
            ring.append(bm.verts.new((px + dx, yy, cz)))
        rings.append(ring)
    n = len(prof)
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(n): bm.faces.new((r0[k], r0[(k + 1) % n], r1[(k + 1) % n], r1[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm

def _saree_bm(W, L, rs):
    """rev 4 saree / dupatta folded over a saree-hanger bar (bar at z = 0, r 7): two thin silk drapes (~5 mm apart over the bar, the
    fold of silk hugging it) of unequal length, soft VERTICAL folds (~75 mm pitch, amplitude growing to the hem), a slight splay; the
    border flags mark a 45 mm zari band at both hems and the two selvedge columns"""
    bm = bmesh.new(); nu, nv = 26, 64; r = 0.0105
    ph = rs.rand(4) * 6.28; amp = rs.uniform(0.006, 0.009); a, b = 0.45, 0.55; LB = 0.86 * L
    def prof(s):
        if s < a: t = s / a; return (r + 0.010 * (1 - t) ** 2.0 + 0.0, -L * (1 - t))
        if s > b: t = (s - b) / (1 - b); return (-(r + 0.010 * t ** 2.0), -LB * t)
        t = (s - a) / (b - a) * math.pi; return (r * math.cos(t), r * math.sin(t) + 0.0015)
    V = {}
    for i in range(nu):
        u = -1 + 2 * i / (nu - 1); x = u * W / 2
        for j in range(nv):
            s_ = j / (nv - 1); y, z = prof(s_); hang = min(1.0, abs(z) / L)
            fold = amp * (0.25 + hang) * (math.sin(x * 2 * math.pi / 0.075 + ph[0]) + 0.35 * math.sin(x * 2 * math.pi / 0.031 + ph[1]))
            y += math.copysign(1, y if abs(y) > 1e-6 else 1) * (0.008 * hang) + fold * min(1.0, hang * 4)
            xx = x * (1 - 0.05 * hang) + 0.006 * hang * math.sin(ph[2] + u * 3)
            V[i, j] = bm.verts.new((xx, y, z))
    sA = a * 0.045 / L; sB = 1 - (1 - b) * 0.045 / LB
    border = []
    for i in range(nu - 1):
        for j in range(nv - 1):
            bm.faces.new((V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]))
            s_ = (j + 0.5) / (nv - 1); border.append(s_ < sA or s_ > sB or i in (0, nu - 2))
    return bm, border

def garments(M, rs):
    """rev 4: procedurally built garments - shirts with collar, placket + buttons, sloped shoulders, sleeves hanging at the sides and soft
    front creases; kurtas with a mandarin band; blouses / tunics with bound necks; sarees / dupattas as thin silk folded over the saree bar
    with a gold zari band and soft vertical folds. FEWER pieces per rail (so each one reads); fabric shader sheen 0.3 + weave normal."""
    import v5_master as VM
    xr = (JB + JF) / 2 + 0.01
    mats = [M['teak'], M['brass'], M['zari'], M['muslin'], mat_fabric('#e9e1cf', 'button')]; idx = {}
    def mi(hexc, kind='cotton'):
        k = (hexc, kind)
        if k not in idx: idx[k] = len(mats); mats.append(mat_fabric(hexc, kind))
        return idx[k]
    mb = VM.MB()
    def put(bm_parts, Mx):
        for bm_, role in bm_parts: mb.add_bm(bm_, {'teak': 0, 'brass': 1}[role], Mx)
    def garment(kind, hexc, fab, x, y, zr, W, L, T, endon=False):
        yaw = rs.normal(0, 0.035)
        Mx = (_T(y, x, zr - 0.045) @ _Rz(math.pi / 2 + yaw)) if endon else (_T(x, y, zr - 0.045) @ _Rz(yaw))
        if kind == 'skirt':
            mb.add_bm(VM._garment_bm('dress', W, L, T, rs.randint(1 << 30)), mi(hexc, fab), Mx)
        else:
            cb, bb = _shirt_bm(kind, W, L, T, rs); mb.add_bm(cb, mi(hexc, fab), Mx); mb.add_bm(bb, 4, Mx)
        put(_hanger_parts(W, arms=(kind != 'skirt'), bar=(kind == 'skirt')), Mx)
    def saree(hx, y, zr, W, L):
        bm, border = _saree_bm(W, L, rs); bmb = bm.copy()
        bmesh.ops.delete(bm, geom=[f for f, b in zip(bm.faces, border) if b], context='FACES')
        bmesh.ops.delete(bmb, geom=[f for f, b in zip(bmb.faces, border) if not b], context='FACES')
        Mx = _T(xr, y, zr - 0.045) @ _Rz(rs.normal(0, 0.03))
        mb.add_bm(bm, mi(hx, 'silk'), Mx @ _T(0, 0, -0.005)); mb.add_bm(bmb, 2, Mx @ _T(0, 0, -0.005))
        put(_hanger_parts(W, arms=False, bar=True), Mx)
    # ---- WA: 1 muslin lehenga cover, 2 long kurtas, 3 sarees folded over saree hangers
    (ya, yb) = W_BAYS[0]; y = ya - 0.075
    W = rs.uniform(0.50, 0.54); Mx = _T(xr, y, 1.98 - 0.045) @ _Rz(rs.normal(0, 0.03))
    mb.add_bm(VM._garment_bm('kurta', W, rs.uniform(1.18, 1.30), rs.uniform(0.07, 0.085), rs.randint(1 << 20)), 3, Mx)
    put(_hanger_parts(0.44), Mx); y -= 0.125
    for hx, fab, L in ((INDIGO, 'cotton', rs.uniform(1.00, 1.08)), (IVORY, 'silk', rs.uniform(0.96, 1.10))):
        garment('kurta', hx, fab, xr, y, 1.98, rs.uniform(0.42, 0.46), L, rs.uniform(0.030, 0.036)); y -= 0.115
    y -= 0.02
    for hx in (MADDER, OLIVE2, INDIGO2):
        saree(hx, y, 1.98, 0.40, rs.uniform(0.52, 0.62)); y -= rs.uniform(0.085, 0.095)
        if y < yb + 0.05: break
    # ---- WB upper (rev 5): 8 pieces at ~75-90 c-c (shirts, two silk blouses, two tunics): a lived-in rail, hems varied
    (ya, yb) = W_BAYS[1]; y = ya - 0.070
    top = [('shirt', IVORY, 'cotton'), ('shirt', INDIGO, 'cotton'), ('blouse', MADDER, 'silk'), ('tunic', OLIVE, 'cotton'), ('shirt', ECRU, 'cotton'),
           ('shirt', OAT, 'cotton'), ('blouse', IVORY, 'silk'), ('tunic', INDIGO2, 'cotton')]
    Lr = {'shirt': (0.72, 0.80), 'blouse': (0.50, 0.56), 'tunic': (0.72, 0.80), 'skirt': (0.58, 0.66)}
    for kind, hx, fab in top:
        W = rs.uniform(0.42, 0.46) if kind != 'blouse' else rs.uniform(0.38, 0.41); T_ = rs.uniform(0.026, 0.032)
        garment(kind, hx, fab, xr, y, 1.98, W, rs.uniform(*Lr[kind]), T_); y -= rs.uniform(0.075, 0.090)
        if y < yb + 0.06: break
    # ---- WB lower: 5 pieces (folded trousers over bar hangers, one skirt, one shirt)
    y = ya - 0.09
    low = [('trousers', ECRU), ('trousers', INDIGO), ('skirt', OLIVE2), ('shirt', OAT), ('trousers', OLIVE)]
    for kind, hx in low:
        if kind == 'trousers':
            bmT, _b = _saree_bm(0.36, rs.uniform(0.30, 0.36), rs)
            Mx = _T(xr, y, 1.03 - 0.045) @ _Rz(rs.normal(0, 0.03))
            mb.add_bm(bmT, mi(hx, 'cotton'), Mx @ _T(0, 0, -0.005)); put(_hanger_parts(0.42, arms=False, bar=True), Mx); y -= 0.125
        else:
            W = rs.uniform(0.36, 0.40) if kind == 'skirt' else rs.uniform(0.42, 0.45); T_ = rs.uniform(0.026, 0.032)
            garment(kind, hx, 'cotton', xr, y, 1.03, W, rs.uniform(0.62, 0.68) if kind == 'shirt' else rs.uniform(*Lr[kind]), T_); y -= 0.140
    # ---- EB: end-on short hang (3 blouses at 90 mm, facing the passage)
    (ea, eb) = E_BAYS[1]; yc = (ea + eb) / 2; xx = EF + 0.095   # rev 5: first hook 37 clear of the front rail drop (was ON it)
    for hx, fab in ((IVORY, 'silk'), (MADDER, 'cotton'), (INDIGO, 'silk')):
        garment('blouse', hx, fab, yc, xx, 1.98, rs.uniform(0.34, 0.37), rs.uniform(0.50, 0.56), rs.uniform(0.020, 0.024), endon=True); xx += 0.085
    o = mb.build(PFX + f'{WIN} – garments (WA, WB, EB)', mats, angle=50); _own(o)
    sm = o.modifiers.new('soften', 'SUBSURF'); sm.levels = 1; sm.render_levels = 1
    return [o]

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
    st = 0.012 if kind not in ('kolhapuri', 'heel') else (0.016 if kind == 'kolhapuri' else 0.006)
    slab(0.0, st, 1.0, 'sole'); slab(st, st + 0.002, 0.94, 'insole')
    if kind == 'heel':                                                       # 70 mm block heel: lift the rear of the sole, heel block, 2 straps
        hh = 0.070
        def lift(x): f = max(0.0, min(1.0, (L * 0.12 - x) / (L * 0.48))); return hh * (f ** 1.3)
        for bm, role in parts:
            for v in bm.verts: v.co.z += lift(v.co.x)
        hb = bmesh.new(); bmesh.ops.create_cone(hb, cap_ends=True, cap_tris=False, segments=16, radius1=0.013, radius2=0.017, depth=hh)
        bmesh.ops.translate(hb, vec=(-L / 2 + 0.030, 0, hh / 2), verts=hb.verts); parts.append((hb, 'sole'))
        for (xa, xb_, sc) in ((L * 0.10, L * 0.22, 1.0), (-L * 0.44, -L * 0.36, 0.9)):
            bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(xb_ - xa, Wd * 0.95 * sc, 0.004), verts=bm.verts)
            z0_ = lift((xa + xb_) / 2) + st + 0.022
            bmesh.ops.translate(bm, vec=((xa + xb_) / 2, 0, z0_), verts=bm.verts)
            for v in bm.verts: v.co.z -= 0.024 * (2 * v.co.y / (Wd * 0.95 * sc)) ** 2
            parts.append((bm, 'upper'))
        return parts
    if kind in ('jutti', 'loafer'):
        # rev 5: a real slip-on upper: a lofted leather shell over the last (toe box -> instep -> heel counter) with the foot opening cut
        # out, toe spring 15 mm (the sole curves up under the toe), jutti: low vamp and a pointed, curled toe; loafer: higher vamp + a brass bit
        jut = kind == 'jutti'; nu, nv = 30, 15
        def wx(c):
            c = max(-1.0, min(1.0, c)); sn = math.sqrt(max(0.0, 1 - c * c))
            return Wd / 2 * sn * (0.70 + 0.30 * max(0.0, c) ** 0.7 - 0.10 * max(0.0, -c))
        def Hx(c):
            if jut: knots = ((-1.0, 0.030), (-0.75, 0.036), (-0.2, 0.044), (0.45, 0.032), (0.85, 0.016), (1.0, 0.004))
            else: knots = ((-1.0, 0.046), (-0.80, 0.052), (-0.15, 0.066), (0.40, 0.046), (0.80, 0.030), (1.0, 0.010))
            for (c0, h0), (c1, h1) in zip(knots, knots[1:]):
                if c <= c1: t = (c - c0) / (c1 - c0); t = t * t * (3 - 2 * t); return h0 + (h1 - h0) * t
            return knots[-1][1]
        co, ac, vo = (-0.40, 0.60, 0.80) if jut else (-0.46, 0.44, 0.70)          # foot opening (ellipse in c / v)
        bm = bmesh.new(); G = {}
        for i in range(nu + 1):
            c = -1 + 2 * i / nu; x = L / 2 * c; w_ = wx(c); h_ = Hx(c)
            for j in range(nv + 1):
                v = -1 + 2 * j / nv; z = st + h_ * max(0.0, 1 - v * v) ** 0.42
                G[i, j] = bm.verts.new((x, v * w_ * (1.0 - 0.06 * max(0.0, 1 - v * v)), z))
        for i in range(nu):
            for j in range(nv):
                cc = -1 + 2 * (i + 0.5) / nu; vv = -1 + 2 * (j + 0.5) / nv
                if ((cc - co) / ac) ** 2 + (vv / vo) ** 2 < 1.0: continue                 # the opening
                try: bm.faces.new((G[i, j], G[i + 1, j], G[i + 1, j + 1], G[i, j + 1]))
                except ValueError: pass
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        lone = [v for v in bm.verts if not v.link_faces]
        if lone: bmesh.ops.delete(bm, geom=lone, context='VERTS')
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); parts.append((bm, 'upper'))
        if jut:                                                                   # zari-embroidered vamp patch + curled toe point
            bm2 = bmesh.new(); bmesh.ops.create_uvsphere(bm2, u_segments=16, v_segments=8, radius=1.0)
            bmesh.ops.scale(bm2, vec=(0.045, Wd * 0.30, 0.006), verts=bm2.verts); bmesh.ops.translate(bm2, vec=(L * 0.18, 0, st + Hx(0.36) - 0.003), verts=bm2.verts)
            parts.append((bm2, 'trim'))
        else:                                                                     # brass bit across the vamp
            bm2 = bmesh.new(); bmesh.ops.create_cone(bm2, cap_ends=True, cap_tris=False, segments=10, radius1=0.0028, radius2=0.0028, depth=Wd * 0.62)
            bmesh.ops.rotate(bm2, verts=bm2.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'X'))
            bmesh.ops.translate(bm2, vec=(-L * 0.01 + L / 2 * 0.0, 0, st + Hx(-0.02) + 0.001), verts=bm2.verts); parts.append((bm2, 'trim'))
        for bm_, role in parts:                                                   # toe spring 15 mm (+ jutti curl 12 mm at the tip)
            for v in bm_.verts:
                c = max(-1.0, min(1.0, v.co.x / (L / 2)))
                v.co.z += 0.015 * max(0.0, (c - 0.45) / 0.55) ** 2 + (0.012 * max(0.0, (c - 0.85) / 0.15) ** 2 if jut else 0.0)
    else:
        for (x0, x1, y0, y1, zt) in ((L * 0.06, L * 0.14, -Wd * 0.40, Wd * 0.40, 0.030), (-L * 0.06, L * 0.02, -Wd * 0.46, Wd * 0.46, 0.036)):
            bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(x1 - x0, y1 - y0, 0.004), verts=bm.verts)
            bmesh.ops.translate(bm, vec=((x0 + x1) / 2, (y0 + y1) / 2, st + zt), verts=bm.verts)
            for v in bm.verts: v.co.z -= 0.022 * (2 * v.co.y / (y1 - y0)) ** 2
            parts.append((bm, 'upper'))
    return parts

def shoes(M, rs):
    """rev 2: mojari row on the WA base + EB shoe shelves, 3 pairs per level with 60 mm gaps (toes to the passage): mojaris, kolhapuris,
    loafers and 2 pairs of 70 mm block heels in tan, oxblood and one indigo pair (no saffron / peach blobs)"""
    A = Acc(71); tan, ox, ind, dk = M['leather'], M['oxblood'], M['indigo_leather'], M['leather_dark']
    ins = M['insole']
    sets = {'mojari_ox': ('jutti', 0.260, 0.086, {'sole': dk, 'upper': ox, 'insole': ins, 'trim': M['zari']}),
            'mojari_tan': ('jutti', 0.255, 0.084, {'sole': dk, 'upper': tan, 'insole': ins, 'trim': M['zari']}),
            'mojari_ind': ('jutti', 0.255, 0.084, {'sole': dk, 'upper': ind, 'insole': ins, 'trim': M['zari']}),
            'loafer_tan': ('loafer', 0.265, 0.094, {'sole': dk, 'upper': tan, 'insole': ins, 'trim': M['brass']}),
            'loafer_ox': ('loafer', 0.260, 0.092, {'sole': dk, 'upper': ox, 'insole': ins, 'trim': M['brass']}),
            'kolhapuri': ('kolhapuri', 0.255, 0.092, {'sole': tan, 'upper': tan, 'insole': dk, 'trim': M['brass']}),
            'heel_ox': ('heel', 0.240, 0.080, {'sole': dk, 'upper': ox, 'insole': ins, 'trim': M['brass']}),
            'heel_tan': ('heel', 0.240, 0.080, {'sole': dk, 'upper': tan, 'insole': ins, 'trim': M['brass']})}
    def pair(key, x_toe, y, z, toe_dir):
        k, L, Wd, mm = sets[key]
        for s_ in (-1, 1):
            parts = _shoe_bm(k, L, Wd, s_, rs)
            Mx = _T(x_toe - toe_dir * (L / 2 + 0.01) + rs.normal(0, 0.003), y + s_ * (Wd / 2 + 0.006), z) @ _Rz((0 if toe_dir > 0 else math.pi) + rs.normal(0, 0.03))
            for bm, role in parts: A.add_bm(bm, mm[role], 'x', Mx)
    (ya, yb) = W_BAYS[0]; y = ya - 0.14
    for key in ('mojari_ox', 'kolhapuri', 'mojari_tan'):
        pair(key, JF - 0.04, y, 0.122, +1); y -= 0.25
    (ya, yb) = E_BAYS[1]; xt = EF + 0.035                                                        # toes just behind the brass rod
    # rev 3: 3 women's pairs (<= 0.20 per pair) or 2 men's pairs (loafers / kolhapuris 0.22-0.25) per level -> 10-15 pairs on 5 levels
    layout = {0.122: ['loafer_tan', 'loafer_ox'], 0.29: ['mojari_ox', 'mojari_ind', 'mojari_tan'], 0.46: ['heel_ox', 'heel_tan', 'mojari_ind'],
              0.63: ['kolhapuri', 'loafer_tan'], 0.80: ['mojari_ind', 'mojari_tan', 'mojari_ox']}
    for z, keys in layout.items():
        n = len(keys); pw = 0.19 if n == 3 else 0.215; gap = ((ya - yb) - n * pw) / (n + 1)
        for i, key in enumerate(keys):
            pair(key, xt, ya - gap - pw / 2 - i * (pw + gap), z, -1)
    return [A.build(PFX + f'{WIN} – shoes (WA base, EB shelves)', 40)]

def shelf_styling(M, rs):
    """rev 3: sparse, and real: two folded stacks of 4 per open bay with visible fold edges, one lidded teak box, a leather valet tray on
    the worktop; one structured bag (WA) and one lidded canvas box (WB) on the 2.10 shelves; folded dupattas on EB 1.00. Hero colours."""
    import v5_master as VM
    A = Acc(81); (ea, eb) = E_BAYS[0]; xc = (EF + EBK) / 2 - 0.01
    def stack(x, yc, z0, cols):
        zz = z0
        for i, (hx, fb) in enumerate(cols):
            th = rs.uniform(0.025, 0.040)                                               # rev 4: crisp folds, 25-40 per piece, slightly uneven
            bm = _folded_piece_bm(0.30 + rs.uniform(-0.012, 0.008), 0.28 + rs.uniform(-0.015, 0.01), th, rs)
            A.add_bm(bm, mat_fabric(hx, fb), 'x', _T(x + rs.normal(0, 0.006), yc + rs.normal(0, 0.007), zz + th / 2) @ _Rz(rs.normal(0, 0.025)))
            zz += th
    stack(xc, ea - 0.19, 1.32, [(IVORY, 'cotton'), (OAT, 'cotton'), (OLIVE, 'cotton'), (ECRU, 'cotton')])
    stack(xc, ea - 0.19, 1.71, [(INDIGO, 'cotton'), (IVORY, 'cotton'), (INDIGO2, 'cotton'), (ECRU, 'cotton')])
    stack(xc, eb + 0.19, 1.71, [(ECRU, 'cotton'), (MADDER, 'cotton'), (IVORY, 'cotton'), (OLIVE2, 'cotton')])
    # 1.32 south: lidded antique teak box with brass straps (the curated object of the run)
    cx, cy, z = xc, eb + 0.20, 1.32
    A.box(M['teak'], cx - 0.12, cx + 0.12, cy - 0.14, cy + 0.14, z, z + 0.11, grain='y', bevel=0.004)
    A.box(M['teak'], cx - 0.125, cx + 0.125, cy - 0.145, cy + 0.145, z + 0.11, z + 0.135, grain='y', bevel=0.006)     # lid
    for dy in (-0.10, 0.10):
        A.box(M['brass'], cx - 0.127, cx + 0.127, cy + dy - 0.009, cy + dy + 0.009, z + 0.002, z + 0.137, grain='z', bevel=0.002)
    # worktop: leather valet tray + folded silk scarf + small brass bowl
    cx, cy, z = EF + 0.17, (ea + eb) / 2 + 0.08, 0.960
    A.box(M['leather_dark'], cx - 0.12, cx + 0.12, cy - 0.17, cy + 0.17, z, z + 0.006, grain='y', bevel=0.003)
    for (x0, x1, y0, y1) in ((cx - 0.12, cx + 0.12, cy - 0.17, cy - 0.158), (cx - 0.12, cx + 0.12, cy + 0.158, cy + 0.17), (cx - 0.12, cx - 0.108, cy - 0.17, cy + 0.17), (cx + 0.108, cx + 0.12, cy - 0.17, cy + 0.17)):
        A.box(M['leather_dark'], x0, x1, y0, y1, z, z + 0.035, grain='y', bevel=0.003)
    bm = VM._folded_bm(0.16, 0.20, 0.012, 77); A.add_bm(bm, mat_fabric(INDIGO, 'silk'), 'x', _T(cx + 0.01, cy - 0.04, z + 0.012))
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
    # EB 1.00 shelf: one stack of 4 folded dupattas (madder / indigo / ivory / olive)
    stack((EF + EBK) / 2 - 0.02, (E_BAYS[1][0] + E_BAYS[1][1]) / 2 + 0.17, 1.00, [(MADDER, 'cotton'), (INDIGO, 'cotton'), (IVORY, 'silk'), (OLIVE, 'cotton')])
    return [A.build(PFX + f'{WIN} – shelf styling (sparse)', 45)]

# ================================================================================================ 7. dressing alcove: table, swing mirror, stool, blind
def _tleg(A, m, x, y, z0, z1, w0, w1):
    """tapered square leg, w0 at the foot -> w1 at the top, centred at (x, y)"""
    a, b = w0 / 2, w1 / 2
    vs = [(x - a, y - a, z0), (x + a, y - a, z0), (x + a, y + a, z0), (x - a, y + a, z0), (x - b, y - b, z1), (x + b, y - b, z1), (x + b, y + b, z1), (x - b, y + b, z1)]
    fs = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    A.mesh(m, vs, fs, 'z')

def _ring_pull(A, M, x, y, z, s=1):
    """28 mm antique-brass ring pull on a 22 mm rose, front plane y facing s*y"""
    A.cyl(M['brass'], 0.011, 0.0, 0.004, M=_T(x, y, z) @ _Rx(-s * math.pi / 2), seg=20, bevel=0.0012)
    A.cyl(M['brass'], 0.0035, 0.004, 0.010, M=_T(x, y, z) @ _Rx(-s * math.pi / 2), seg=10)
    A.torus(M['brass'], 0.012, 0.0022, M=_T(x, y + s * 0.0115, z - 0.012) @ _Rx(math.pi / 2) @ _Rx(math.radians(-s * 12)), seg=28, seg2=8)

def dressing_table(M, rs):
    """old-teak dressing table 950 x 450 x 760 centred on W2 (x -4.394..-3.444, rev 2): 30 top with a 6 mm bullnose and a 4 mm brass inlay
    line 20 in from the edge, cusped 110 apron with 2 drawers (~420 each, 50 centre stile, one 28 mm antique-brass ring pull each),
    45 -> 28 tapered legs on visible 40 mm antique-brass sabots, knee clearance 620. Swing mirror centred on W2 (brass pivots, turned posts);
    the face is lit at night by the two flanking wall lights; S4 overhead is fill."""
    teak, brass = M['teak'], M['brass']; A = Acc(141)
    x0, x1 = DT['x0'] + 0.002, DT['x1'] - 0.002; y0 = DT['y0']; y1 = y0 + DT['d']; zt = DT['ztop']; za = zt - 0.030 - APRON   # rev 3: 90 apron
    A.box(teak, x0, x1, y0, y1, zt - 0.030, zt, grain='x', bevel=0.006, seg=4)                           # top, 6 mm bullnose
    e = 0.020; w = 0.004                                                                                # brass inlay line, flush (0.3 proud)
    for (a0, a1, b0, b1) in ((x0 + e, x1 - e, y0 + e, y0 + e + w), (x0 + e, x1 - e, y1 - e - w, y1 - e), (x0 + e, x0 + e + w, y0 + e, y1 - e), (x1 - e - w, x1 - e, y0 + e, y1 - e)):
        A.box(brass, a0, a1, b0, b1, zt - 0.0015, zt + 0.0003, grain='x', bevel=0)
    for (lx, ly) in ((x0 + 0.030, y0 + 0.030), (x1 - 0.030, y0 + 0.030), (x0 + 0.030, y1 - 0.030), (x1 - 0.030, y1 - 0.030)):
        _tleg(A, teak, lx, ly, 0.040, zt - 0.030, 0.028, 0.045)                                       # 45 at the apron -> 28 at the sabot
        _tleg(A, brass, lx, ly, 0.0, 0.040, 0.031, 0.0295)                                            # 40 mm antique-brass sabot (visible)
        A.box(brass, lx - 0.0155, lx + 0.0155, ly - 0.0155, ly + 0.0155, 0.038, 0.042, grain='z', bevel=0.0008)   # sabot collar
    A.box(teak, x0 + 0.020, x1 - 0.020, y0 + 0.020, y1 - 0.030, za + 0.012, zt - 0.030, grain='x', bevel=0.002)   # drawer box / carcass
    A.box(teak, x0 + 0.020, x0 + 0.042, y0 + 0.020, y1 - 0.030, za, zt - 0.030, grain='x', bevel=0.002)          # side aprons
    A.box(teak, x1 - 0.042, x1 - 0.020, y0 + 0.020, y1 - 0.030, za, zt - 0.030, grain='x', bevel=0.002)
    # front apron frame: cusped lower rail (3 shallow cusps per drawer bay), 2 drawers ~420, 50 centre stile
    # rev 3: 12 mm teak modesty panel at the back, z 0.12..apron, 20 in from the rear edge, between the legs (screens W2's low glass)
    A.box(teak, x0 + 0.054, x1 - 0.054, y0 + 0.020, y0 + 0.032, 0.12, za + 0.012, grain='x', bevel=0.002)
    xin0, xin1 = x0 + 0.045, x1 - 0.045; cs = 0.050; dw = (xin1 - xin0 - cs) / 2; zd0, zd1 = za + 0.022, zt - 0.040
    prof = [(xin0 - 0.025, zt - 0.030), (xin1 + 0.025, zt - 0.030), (xin1 + 0.025, za)]
    cus = []
    for (u0, u1) in ((xin1, xin1 - dw), (xin1 - dw - cs, xin0)):
        for k in range(3):
            a_, b_ = u0 + (u1 - u0) * k / 3, u0 + (u1 - u0) * (k + 1) / 3
            for i in range(9):
                t = i / 8; cus.append((a_ + (b_ - a_) * t, za - 0.0 + 0.016 * math.sin(math.pi * t) ** 0.9))
        if u1 > xin0 + 0.01: cus += [(xin1 - dw - 0.002, za), (xin1 - dw - cs + 0.002, za)]
    prof += cus + [(xin0 - 0.025, za)]
    clean = []
    for p_ in prof:
        if not clean or (abs(p_[0] - clean[-1][0]) > 1e-5 or abs(p_[1] - clean[-1][1]) > 1e-5): clean.append(p_)
    _prism_profile(A, teak, [(u, z) for u, z in clean[::-1]], y1 - 0.030, y1 - 0.012, axis='y', grain='x', bevel=0.0)
    for (xa, xb) in ((xin0, xin0 + dw), (xin1 - dw, xin1)):
        A.box(teak, xa + 0.002, xb - 0.002, y1 - 0.012, y1 - 0.004, zd0, zd1, grain='x', bevel=0.003, seg=2)      # drawer front
        A.box(M['shadow'], xa + 0.001, xb - 0.001, y1 - 0.013, y1 - 0.012, zd0 - 0.001, zd1 + 0.001, grain='x', bevel=0)
        _ring_pull(A, M, (xa + xb) / 2, y1 - 0.004, (zd0 + zd1) / 2 + 0.006, 1)
    # swing-mirror stand: teak base, two turned posts with brass finials, centred on W2 (posts x -4.107..-3.731)
    xc, ym = W2C, y0 + 0.112; zb0 = zt + 0.002; zb1 = zb0 + 0.028   # rev 4: base 37 further forward (turned stand clears the wall)
    # rev 4: the whole swing-mirror stand is turned 8 deg on the table top so the glass reflects the lit west hanging run (not a blank wall)
    MY = _T(xc, ym, 0) @ _Rz(math.radians(MIRROR_YAW)) @ _T(-xc, -ym, 0)
    A.box(teak, xc - 0.215, xc + 0.215, ym - 0.055, ym + 0.055, zb0, zb1, grain='x', bevel=0.006, seg=3, M=MY)
    pz = SMIR['z_piv'] - zb1; px = SMIR['posts']; pin = px - (SMIR['half'] + SMIR['fw']) - 0.010 + 0.004   # rev 3: posts 380 apart, pivots at 1.10
    for sx in (-1, 1):
        A.lathe(teak, [(0.016, 0.0), (0.016, 0.012), (0.011, 0.020), (0.013, 0.06), (0.010, 0.10), (0.012, 0.16), (0.009, 0.30), (0.011, 0.34), (0.010, 0.36), (0.008, 0.40), (0.0, 0.40)],
                M=MY @ _T(xc + sx * px, ym, zb1), seg=16)
        A.lathe(brass, [(0.0, 0.0), (0.008, 0.002), (0.010, 0.010), (0.007, 0.020), (0.0, 0.024)], M=MY @ _T(xc + sx * px, ym, zb1 + 0.40), seg=14)
        A.cyl(brass, 0.006, 0, pin, M=MY @ _T(xc + sx * px - sx * 0.010, ym, zb1 + pz) @ _Ry(-sx * math.pi / 2), seg=12)   # pivot pin into the frame
        A.lathe(brass, [(0.0, 0.0), (0.010, 0.0), (0.012, 0.006), (0.006, 0.012), (0.0, 0.013)], M=MY @ _T(xc + sx * px + sx * 0.010, ym, zb1 + pz) @ _Ry(sx * math.pi / 2), seg=14)
    # styling (rev 2): brass tray + 2 amber bottles at the EAST end, olive-glazed lidded pot at the WEST end - clear of the mirror base
    tx, ty = x1 - 0.13, y0 + 0.22
    A.lathe(brass, [(0.0, 0.0), (0.095, 0.0), (0.105, 0.010), (0.108, 0.016), (0.102, 0.016), (0.096, 0.004), (0.0, 0.004)], M=_T(tx, ty, zt + 0.0004), seg=36)
    for (bx_, by_, h_) in ((tx - 0.03, ty + 0.01, 0.11), (tx + 0.04, ty - 0.02, 0.085)):
        A.lathe(M['amber'], [(0.0, 0.0), (0.026, 0.0), (0.028, 0.006), (0.028, h_ * 0.70), (0.012, h_ * 0.82), (0.010, h_ * 0.92), (0.0, h_ * 0.92)], M=_T(bx_, by_, zt + 0.0045), seg=24)
        A.cyl(brass, 0.011, zt + 0.0045 + h_ * 0.92, zt + 0.0045 + h_, M=_T(bx_, by_, 0), seg=16, bevel=0.002)
    px_, py_ = x0 + 0.11, y0 + 0.20
    A.lathe(M['olive_glaze'], [(0.0, 0.0), (0.040, 0.0), (0.055, 0.030), (0.052, 0.070), (0.040, 0.085), (0.0, 0.085)], M=_T(px_, py_, zt + 0.0004), seg=32)
    A.lathe(brass, [(0.0, 0.085), (0.006, 0.085), (0.007, 0.100), (0.0, 0.104)], M=_T(px_, py_, zt + 0.0004), seg=12)
    out = [A.build(PFX + f'{WIN} – dressing table (teak, brass sabots)', 35)]
    # the swing mirror (own object, 280 x 420 arched, pivots on the pins at z 1.10, tilted back 8 degrees): from the stool it hides ~16 % of
    # W2's glass (it was 324 x 480 at 1.04: 45 %)
    B = Acc(142); half, fw, zg0, spr, fil = SMIR['half'], SMIR['fw'], SMIR['zg0'], SMIR['spring'], SMIR['fillet']
    inner = _arch_loop(0.0, half, zg0, spr); outer = _arch_loop(0.0, half + fw, zg0 - fw, spr)
    glass = _arch_loop(0.0, half - fil, zg0 + fil, spr)                                                   # rev 5: 340 x 520, 8 mm brass fillet
    _ring_profile(B, M['teak'], outer, inner, -0.012, 0.012, axis='y', grain='z')
    _ring_profile(B, brass, inner, glass, 0.003, 0.010, axis='y', grain='z')
    _prism_profile(B, M['mirror_r5'], glass, 0.002, 0.008, axis='y')
    _prism_profile(B, M['teak'], outer, -0.012, -0.007, axis='y')
    o = B.build(PFX + f'{WIN} – dressing table swing mirror', 30)
    o.matrix_world = MY @ _T(xc, ym, SMIR['z_piv']) @ _Rx(math.radians(4.0)); out.append(o)   # rev 4: stand turned, glass tilted back 4 deg
    # 1 W warm LED hidden in the top of the frame, washing the sitter's face (2700 K)
    Mm = o.matrix_world; p_ = Mm @ Vector((0.0, 0.016, spr + half - 0.004)); d_ = (Mm.to_3x3() @ Vector((0, 0.85, -0.53))).normalized()
    LED_EXTRA.append((PFX + f'{WIN} – swing-mirror top LED (1 W)', tuple(p_), tuple(d_), 0.6, (0.12, 0.008)))
    return out
LED_EXTRA = []

def stool(M):
    """dressing stool (rev 2): seat 440 x 320 at 460 with a 70 mm upholstered pad; 4 turned teak legs (32 mm) with brass sabots and a
    single H-stretcher at 120; cushion in a deep-indigo dabu / ajrakh block print with a small madder motif (the walk-in's one print).
    Centred on W2, half tucked under the apron."""
    teak, brass = M['teak'], M['brass']; A = Acc(151)
    w, d = 0.44, 0.32; xc = W2C; yc = STOOL_YC; pad = STOOL_PAD; zr = STOOL_SEAT - pad - 0.0068   # rev 5: cushion top 0.450 (was 0.467)
    x0, x1, y0, y1 = xc - w / 2, xc + w / 2, yc - d / 2, yc + d / 2
    legs = ((x0 + 0.035, y0 + 0.035), (x1 - 0.035, y0 + 0.035), (x0 + 0.035, y1 - 0.035), (x1 - 0.035, y1 - 0.035))
    for (lx, ly) in legs:
        A.lathe(teak, [(0.0, 0.025), (0.012, 0.025), (0.013, 0.06), (0.011, 0.10), (0.016, 0.12), (0.016, 0.135), (0.012, 0.15), (0.014, 0.24),
                       (0.016, 0.30), (0.013, zr - 0.05), (0.016, zr - 0.045), (0.016, zr - 0.002), (0.0, zr - 0.002)], M=_T(lx, ly, 0), seg=18)
        A.lathe(brass, [(0.0, 0.0), (0.0125, 0.0), (0.0135, 0.004), (0.0125, 0.025), (0.0, 0.025)], M=_T(lx, ly, 0), seg=18)
    A.box(teak, x0 + 0.012, x1 - 0.012, y0 + 0.012, y1 - 0.012, zr - 0.055, zr, grain='x', bevel=0.003)          # seat rail box + board
    for (lx0, lx1) in ((x0 + 0.035, x0 + 0.035), (x1 - 0.035, x1 - 0.035)):                                      # H-stretcher at 120
        A.cyl(teak, 0.008, y0 + 0.035, y1 - 0.035, M=_T(lx0, 0, 0.12) @ _Rx(-math.pi / 2) @ _T(0, 0, 0), seg=12)
    A.cyl(teak, 0.008, x0 + 0.035, x1 - 0.035, M=_T(0, yc, 0.12) @ _Ry(math.pi / 2), seg=12)
    out = [A.build(PFX + f'{WIN} – dressing stool frame', 35)]
    try:
        import soft
        ip, tile = soft._print_image('block', '#2B3A55', '#a8452c')
        cl = soft._cloth_mat('soft_' + os.path.splitext(os.path.basename(ip))[0] + '_cotton', fabric='cotton', image=ip, img_tile=(tile, tile))
    except Exception as e:
        LOG['notes'].append('stool print ' + repr(e)[:120]); cl = mat_cloth('#2B3A55', 'cotton')
    B = Acc(152); t, rad = pad, 0.022
    tb = bmesh.new(); bmesh.ops.create_cube(tb, size=1.0); bmesh.ops.subdivide_edges(tb, edges=list(tb.edges), cuts=6, use_grid_fill=True)
    cw, cd = w - 0.004, d - 0.004; half = Vector((cw / 2, cd / 2, t / 2))
    for v in tb.verts:
        q = Vector((v.co.x * cw, v.co.y * cd, v.co.z * t)); inner = Vector(tuple(max(-half[i] + rad, min(half[i] - rad, q[i])) for i in range(3))); dv = q - inner
        if dv.length > 1e-9: q = inner + dv.normalized() * rad
        if q.z > 0: q.z += 0.006 * (1 - (2 * q.x / cw) ** 2) * (1 - (2 * q.y / cd) ** 2)
        v.co = q
    B.add_bm(tb, cl, 'x', _T(xc, yc, zr + t / 2 + 0.0008))
    out.append(B.build(PFX + f'{WIN} – dressing stool cushion (indigo block print)', 60))
    return out

def _w2_reveal():
    """probe W2's reveal: jamb faces, sill and head at the reveal (just behind the south wall face), frame face y"""
    dg = bpy.context.evaluated_depsgraph_get(); out = dict(x0=W2X[0], x1=W2X[1], z0=W2Z[0], z1=W2Z[1], yf=YS - 0.020)
    def hit(o, d, dist=1.0):
        h, l, n, i, ob, mw = bpy.context.scene.ray_cast(dg, Vector(o), Vector(d), distance=dist)
        return (l, ob.name) if h else (None, None)
    yy = YS - 0.008
    l, n = hit((W2C, yy, 1.2), (-1, 0, 0)); out['x0'] = l.x if l is not None and abs(l.x - W2X[0]) < 0.05 else W2X[0]
    l, n = hit((W2C, yy, 1.2), (1, 0, 0)); out['x1'] = l.x if l is not None and abs(l.x - W2X[1]) < 0.05 else W2X[1]
    l, n = hit((W2C, yy, 1.2), (0, 0, -1)); out['z0'] = l.z if l is not None and abs(l.z - W2Z[0]) < 0.20 else W2Z[0]
    l, n = hit((W2C, yy, 1.2), (0, 0, 1)); out['z1'] = l.z if l is not None and abs(l.z - W2Z[1]) < 0.20 else W2Z[1]
    l, n = hit((W2C, YS + 0.05, 1.2), (0, -1, 0)); out['yf'] = l.y if l is not None and l.y < YS - 0.005 else YS - 0.020
    out['frame'] = n; LOG['probe']['W2 reveal'] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in out.items()}
    return out

def mat_blind_linen():
    """rev 4: ivory linen for the pleated blind: warm off-white #EFE6D4, matte, ~0.3 translucent (daylight glows softly through), fine weave"""
    m, new = _new_mat(PFX + 'ivory linen blind (0.3 translucent)')
    if not new: return m
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _P(m); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    p.inputs['Base Color'].default_value = (*_srgb('#efe6d4'), 1); p.inputs['Roughness'].default_value = 0.88
    p.inputs['Sheen Weight'].default_value = 0.25; p.inputs['Sheen Roughness'].default_value = 0.4
    tl = N('ShaderNodeBsdfTranslucent'); tl.inputs['Color'].default_value = (*_srgb('#f0d8b0'), 1)   # rev 6: warmer, weaker transmission (read blue-grey)
    mx = N('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.16; L(p.outputs[0], mx.inputs[1]); L(tl.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs['Surface'])
    tc = N('ShaderNodeTexCoord'); w1 = N('ShaderNodeTexWave'); w1.wave_type = 'BANDS'; w1.bands_direction = 'X'; w1.inputs['Scale'].default_value = 500.0
    w1.inputs['Distortion'].default_value = 2.0; L(tc.outputs['Object'], w1.inputs['Vector'])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.12; bp.inputs['Distance'].default_value = 0.001; L(w1.outputs['Fac'], bp.inputs['Height']); L(bp.outputs[0], p.inputs['Normal'])
    tl.inputs['Normal'] if 'Normal' in tl.inputs else None
    return m

BLIND = dict(x0=-4.155, x1=-3.685, z0=0.456, z1=2.334, y0=-9.165, y1=-9.150, zmid=1.52)   # rev 6: bottom rail clears the reveal sill skin (0.452); band up to 1.52 so it reads above the mirror

def roman_blind(M):
    """rev 5: BEAD-FIXED ('perfect-fit' type) top-down / bottom-up pleated ivory-linen blind, sized to W2's glass sight line 470 x 1968
    (x -4.155..-3.685, z 0.366..2.334) in a 15 mm cassette clipped to the glazing beads at y -9.150..-9.165: nothing beyond the inner sash
    line, nothing in the 19.5 mm wall reveal, the dressing table can stay 15 off the wall. Bottom rail parks on the bottom bead (z 0.366 =
    the glass line; the structural sill is 0.30); middle rail at z 1.06 (300 above the 0.76 table top) in the day state: the pleated band
    screens the glass behind and under the table and reads above it; the glass is clear from 1.06 to the head. 25 mm pleats (a real
    zig-zag sheet), ivory linen #EFE6D4 ~0.32 translucent. Head cassette ivory powder-coat with antique-brass end caps; middle and bottom
    rails antique brass. (rev 4 modelled the blind inside the window frame: 972 face overlaps with the sash ring; it could not be built.)"""
    # rev 5 (test): PROBE the real opening the blind sits in at its back plane (y -9.1645): the glazing-bead lips (x -4.1495 / -3.6885)
    # and the plastered reveal (the wall opening is z 0.45..2.30 at the reveal: the frame's bottom / top rails are partly buried, so the
    # glass is seen from the room only above the 0.45 reveal sill); 2 mm fitting clearance all round
    dg = bpy.context.evaluated_depsgraph_get()
    def _hit(o, d):
        o = Vector(o); d = Vector(d)
        for _ in range(8):                                    # step through our own skins (reveal lime-wash etc.)
            h, l, n, i, ob, mw = bpy.context.scene.ray_cast(dg, o, d, distance=1.6)
            if not h: return None
            if not ob.name.startswith(PFX): return l
            o = l + d * 0.0002
        return None
    yp = BLIND['y0'] + 0.0005
    lw_ = _hit((W2C, yp, 1.2), (-1, 0, 0)); le_ = _hit((W2C, yp, 1.2), (1, 0, 0))
    ld_ = _hit((W2C, yp, 1.2), (0, 0, -1)); lu_ = _hit((W2C, yp, 1.2), (0, 0, 1))
    if lw_ is not None and abs(lw_.x - BLIND['x0']) < 0.04: BLIND['x0'] = round(lw_.x + 0.002, 4)
    if le_ is not None and abs(le_.x - BLIND['x1']) < 0.04: BLIND['x1'] = round(le_.x - 0.002, 4)
    if ld_ is not None and abs(ld_.z - BLIND['z0']) < 0.15: BLIND['z0'] = round(ld_.z + 0.003, 4)
    if lu_ is not None and abs(lu_.z - BLIND['z1']) < 0.15: BLIND['z1'] = round(lu_.z - 0.003, 4)
    LOG['probe']['W2 blind opening (bead lips / reveal sill / head) -> blind'] = dict(BLIND)
    B_ = BLIND; A = Acc(101); lin = mat_blind_linen(); br = M['brass']; cas = M['blind_cassette']
    x0, x1, ya, yb = B_['x0'], B_['x1'], B_['y1'], B_['y0']; yc = (ya + yb) / 2
    A.box(cas, x0 + 0.006, x1 - 0.006, yb, ya, B_['z1'] - 0.030, B_['z1'], grain='x', bevel=0.002)          # head cassette (ivory)
    for xe in (x0, x1 - 0.006):                                                                          # antique-brass end caps
        A.box(br, xe, xe + 0.006, yb, ya, B_['z1'] - 0.030, B_['z1'], grain='z', bevel=0.0012)
    zs = B_['z0']; zm = B_['zmid']
    A.box(br, x0 + 0.002, x1 - 0.002, yb + 0.002, ya - 0.002, zs, zs + 0.014, grain='x', bevel=0.002)    # bottom rail on the bead
    A.box(br, x0 + 0.002, x1 - 0.002, yb + 0.002, ya - 0.002, zm - 0.016, zm, grain='x', bevel=0.002)    # middle rail at 1.06
    za, zb_ = zs + 0.014, zm - 0.016; n = max(4, int(round((zb_ - za) / 0.025))); h = (zb_ - za) / n
    nx = 24; vs = []; fs = []
    for k in range(n + 1):
        zz = za + h * k; yy = yc + (0.0045 if k % 2 else -0.0045)
        for i in range(nx + 1):
            xx = x0 + 0.004 + (x1 - x0 - 0.008) * i / nx
            vs.append((xx, yy + 0.0006 * math.sin(i * 1.7 + k * 0.9), zz))
    for k in range(n):
        for i in range(nx):
            a_ = k * (nx + 1) + i; fs.append((a_, a_ + 1, a_ + nx + 2, a_ + nx + 1))
    A.mesh(lin, vs, fs, grain='x')
    for xx in (x0 + 0.06, x1 - 0.06):                                                                    # lift cords: head -> middle -> bottom rail
        A.cyl(M['muslin'], 0.0006, zs + 0.014, B_['z1'] - 0.030, M=_T(xx, yc + 0.0055, 0), seg=6)
    o = A.build(PFX + f'{WIN} – W2 pleated linen blind (bead-fixed TDBU, glass sight line)', 0)
    o['spec'] = f'bead-fixed TDBU pleated linen {1000 * (x1 - x0):.0f} x {1000 * (B_["z1"] - B_["z0"]):.0f}, 15 cassette y -9.150..-9.165; bottom rail z {B_["z0"]:.3f}, middle rail z {zm:.2f}'
    return [o]

def reveal_skins(M):
    """rev 3: W2's internal reveal (jambs, head, sill between the wall face and the frame) painted in the ivory lime-wash, so the black frame
    reads thinner"""
    rv = _w2_reveal(); A = Acc(182); lw = M['limewash']; t = 0.002; y0, y1 = rv['yf'] + 0.0005, YS
    if y1 - y0 < 0.004: return []
    A.box(lw, rv['x0'], rv['x0'] + t, y0, y1, rv['z0'], rv['z1'], grain='z', bevel=0)
    A.box(lw, rv['x1'] - t, rv['x1'], y0, y1, rv['z0'], rv['z1'], grain='z', bevel=0)
    A.box(lw, rv['x0'], rv['x1'], y0, y1, rv['z1'] - t, rv['z1'], grain='x', bevel=0)
    A.box(lw, rv['x0'], rv['x1'], y0, y1, rv['z0'], rv['z0'] + t, grain='x', bevel=0)
    return [A.build(PFX + f'{WIN} – W2 reveal lime-wash', 0)]

def dressing_wall_lights(M, lights):
    """OPTION ONLY in rev 3 (not built: the client asked for lights on top - S7 / S8 on the ceiling are the face light). Face light for the dressing table at night: a pair of small antique-brass wall lights with opal glass shades (2700 K, CRI >= 95,
    3 W each, own dimmer on the S4 circuit) on the south wall at z 1.45, flanking W2 150 off each jamb (x -4.37 / -3.47), 110 projection"""
    A = Acc(171); out = []
    for k, x in enumerate(WLX):
        Mb = _T(x, YS, WLZ)
        A.cyl(M['brass'], 0.038, 0.0, 0.010, M=Mb @ _Rx(-math.pi / 2), seg=32, bevel=0.002)                    # back plate (round)
        A.cyl(M['brass'], 0.006, 0.010, 0.080, M=Mb @ _Rx(-math.pi / 2), seg=14)                               # arm
        A.lathe(M['brass'], [(0.0, 0.0), (0.020, 0.0), (0.022, 0.010), (0.016, 0.022), (0.0, 0.024)], M=_T(x, YS + 0.080, WLZ - 0.020), seg=24)   # gallery
        A.lathe(M['opal_shade'], [(0.0, 0.020), (0.018, 0.020), (0.030, 0.040), (0.036, 0.070), (0.033, 0.100), (0.022, 0.118), (0.0, 0.120)],
                M=_T(x, YS + 0.080, WLZ - 0.020), seg=32)                                                          # opal glass (projection 116)
        lights.append(_light(PFX + f'{WIN} – dressing wall light {"WE"[k]}', 'POINT', (x, YS + 0.080, WLZ + 0.055), 3.2, size=0.03, hidden=True))
    out.append(A.build(PFX + f'{WIN} – dressing wall lights (antique brass, opal)', 30))
    return out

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

def _rot_from(d, along=(0, 1, 0)):
    """euler for a light whose -Z points along d and whose local Y (area length) lies along `along`"""
    z = -Vector(d).normalized(); y = Vector(along); y = (y - z * y.dot(z)).normalized(); x = y.cross(z)
    return Matrix((x, y, z)).transposed().to_euler()

def _spot(A, M, x, y, zb, tilt_y, mat, tilt_x=0.0):
    """rev 3 adjustable antique-brass cylinder Ø62 x 135 on a Ø68 canopy, short stem + knuckle; open deep snoot: the lens sits 25 behind a
    dark-brass honeycomb louvre (40-45 deg cut-off) so it is not seen from a 1.6 m eye in the passage; tilt_y about y (+ aims west), tilt_x about x
    (+ aims north). Lowest point ~2.70."""
    A.cyl(mat, 0.034, zb - 0.008, zb, M=_T(x, y, 0), seg=32, bevel=0.002)                       # canopy
    A.cyl(mat, 0.006, zb - 0.020, zb - 0.008, M=_T(x, y, 0), seg=12)                            # stem
    Mc = _T(x, y, zb - 0.026) @ _Ry(tilt_y) @ _Rx(tilt_x)
    A.cyl(mat, 0.012, -0.006, 0.006, M=Mc @ _Rx(math.pi / 2), seg=14)                           # knuckle (axis y)
    A.lathe(mat, [(0.0, -0.004), (0.029, -0.004), (0.031, -0.008), (0.031, -0.131), (0.0315, -0.135), (0.0285, -0.135)], M=Mc, seg=36, caps=False)   # body
    A.lathe(M['louvre'], [(0.0285, -0.135), (0.0285, -0.108), (0.0, -0.108)], M=Mc, seg=36, caps=False)      # snoot bore (dark)
    A.cyl(M['lens'], 0.019, -0.1095, -0.1085, M=Mc, seg=24)                                     # recessed lens (25 behind the louvre)
    for k in range(4):                                                                         # honeycomb louvre blades at the mouth
        A.box(M['louvre'], -0.0283, 0.0283, -0.0007, 0.0007, -0.132, -0.120, grain='x', M=Mc @ _Rz(k * math.pi / 4), bevel=0)
    return Mc @ Vector((0, 0, -0.140))

def _downlight(A, M, x, y, zc):
    """rev 5: flush recessed adjustable mini downlight: 50 mm antique-brass trim ring (3 thick, 6 mm face), a dark honeycomb baffle disc
    recessed behind it and a small warm lens: nothing projects below the surface it is set in (z = zc)"""
    A.cyl(M['brass'], 0.025, zc - 0.003, zc, M=_T(x, y, 0), seg=40, bevel=0.0012)                       # trim ring (outer face)
    A.cyl(M['louvre'], 0.019, zc - 0.0035, zc - 0.0030, M=_T(x, y, 0), seg=32)                          # baffle mouth (dark)
    A.cyl(M['lens'], 0.008, zc - 0.0038, zc - 0.0034, M=_T(x, y, 0), seg=20)                            # lens glint

def ceiling_lights(M, lights):
    """'lights on top' (rev 3): a 90 x 40 teak batten (bedroom-beam timber, 6 mm arris) on the passage axis, block-face skim -> south wall;
    S1 straight down on the landing, S2-S5 aimed 25 deg alternately W / E across the passage onto the run fronts (36 deg optics, beam centres
    ~z 1.7, the cones reach the base); S6 (fill) on a short spur over the alcove mid-line, tilted 8 deg south; S7 / S8 face lights on the
    ceiling over the table front, aimed 12 deg onto the sitter's face. C1: a faint 2700 K glow from a 20 mm rebate on each batten side,
    thrown outwards 300-400 mm across the ceiling (0.5 W each)."""
    A = Acc(131); w, d = BATTEN; mat = M['brass']   # rev 4: spot bodies + canopies on the SHARED 'Antique brass'
    # rev 5: ONE continuous batten from 50 off the landing's north wall (block skim) to 50 off the W2 wall, 45-degree chamfered ends;
    # a 20 x 20 rebate on each top edge (C1 channel) with a 3 mm opal cover laid in it, 15 below the ceiling line
    y0, y1 = YS + 0.050, BLKY - SKIM - 0.050; zb = H - d; rb = 0.020
    def _bat(xa, xb_, ztop):
        ch = min(d, ztop - zb)
        _prism_profile(A, M['beam'], [(y0, ztop), (y1, ztop), (y1 - ch, zb), (y0 + ch, zb)], xa, xb_, axis='x', grain='y', bevel=0.003)
    _bat(XAX - w / 2 + rb, XAX + w / 2 - rb, H)                                                        # core, up to the ceiling
    for sx in (-1, 1):                                                                                 # side cheeks below the 20 x 20 rebates
        xa, xb_ = sorted((XAX + sx * (w / 2 - rb), XAX + sx * w / 2)); _bat(xa, xb_, H - rb)
        xa, xb_ = sorted((XAX + sx * (w / 2 - rb + 0.001), XAX + sx * (w / 2 - 0.002)))
        A.box(M['opal_plain'], xa, xb_, y0 + rb + 0.01, y1 - rb - 0.01, H - 0.015 - 0.003, H - 0.015, grain='y', bevel=0)   # 3 mm opal cover
        A.box(M['shadow'], xa, xb_, y0 + rb + 0.01, y1 - rb - 0.01, H - rb, H - rb + 0.001, grain='y', bevel=0)              # channel floor
    for k, (ys, side) in enumerate(SPOTS):
        ty = 0.0 if side == '0' else math.radians(SPOT_AIM) * (1 if side == 'W' else -1)
        p = _spot(A, M, XAX, ys, zb, ty, mat)
        lights.append(_light(PFX + f'{WIN} – ceiling spot S{k + 1} light', 'SPOT', tuple(p), 10.0 if side == '0' else 14.0, size=0.015, rot=(0, ty, 0), spot=(SPOT_BEAM, 0.35)))
    # rev 4: S6 sits ON the batten (no spur, no drop) at the alcove mid-line, aimed south-west onto the dressing-table top (warm pool)
    tgt6 = Vector((W2C, -8.92, DT['ztop'])); src6 = Vector((XAX, S4[1], zb - 0.026)); d6 = (tgt6 - src6).normalized()
    tx6 = math.atan2(d6.y, -d6.z); ty6 = -math.atan2(d6.x, math.hypot(d6.y, d6.z))
    p = _spot(A, M, XAX, S4[1], zb, ty6, mat, tilt_x=tx6)
    lights.append(_light(PFX + f'{WIN} – ceiling spot S{len(SPOTS) + 1} (table pool) light', 'SPOT', tuple(p), 11.0, size=0.015, rot=(tx6, ty6, 0), spot=(40.0, 0.45)))
    # S7 / S8 (rev 5): FLUSH 50 mm brass-trimmed recessed adjustable downlights (no stems, no canopy) at the W2 axis +-170, y -8.97:
    # S7 in the ceiling (trim 83 to the west band crown), S8 recessed into the batten underside (it falls on the batten line, 5 off its
    # axis; a 32-deep mini gimbal fits the 40 batten). Both aimed ~9 deg N + ~6 deg inward: beam centre on the sitter's face (W2 axis, y -8.75, z 1.35)
    for k, (fx, fy) in enumerate(FACE):
        on_bat = abs(fx - XAX) < w / 2; zc = zb if on_bat else H
        face = Vector((W2C, -8.75, 1.35)); src = Vector((fx, fy, zc - 0.012)); dv = (face - src).normalized()
        _downlight(A, M, fx, fy, zc)
        lights.append(_light(PFX + f'{WIN} – recessed face light S{len(SPOTS) + 2 + k} light', 'SPOT', tuple(src), 9.0, size=0.012,
                             rot=_rot_from(dv, (1, 0, 0)), spot=(44.0, 0.5)))
        LOG['notes'].append(f'S{len(SPOTS) + 2 + k}: ({fx:.3f}, {fy:.3f}) {"in the batten underside" if on_bat else "in the ceiling"}, aim N {math.degrees(math.atan2(dv.y, -dv.z)):.1f} / x {math.degrees(math.atan2(dv.x, -dv.z)):.1f} deg')
    # C1: faint ceiling glow from the batten rebates, thrown outwards (up and 60 deg out)
    # rev 4: C1 cut ~60 % (0.5 -> 0.2 W) and diffused: a wider (60 mm) source set 25 mm lower and further out, aimed 45 deg out, so the ceiling
    # shows a soft gradient and no hard line along the batten
    for sx in (-1, 1):
        # rev 5: a broader, further source (100 mm wide, 60 out, 60 below the ceiling, aimed 55 deg out) at 0.15 W: the wash starts
        # ~100 off the batten and fades over ~400; no line (the rev 4 source sat 15 under the plaster and drew a hot stripe)
        dv = (sx * math.sin(math.radians(55)), 0.0, math.cos(math.radians(55)))
        lo = _light(PFX + f'{WIN} – batten ceiling glow C1 {"WE"[sx > 0]}', 'AREA', (XAX + sx * (w / 2 + 0.060), (y0 + y1) / 2, H - 0.060), 0.15,
                    sx=0.100, sy=(y1 - y0) - 0.10, rot=_rot_from(dv, (0, 1, 0)))   # camera-invisible (hidden); only its wash reads
        lights.append(lo)
    return [A.build(PFX + f'{WIN} – ceiling batten + brass cylinder spots', 40)]

def strips(lights):
    """rev 3 hidden 2700 K strips: (a) under each open shelf, on the BACK face of the 40 mm teak lip, facing the back panel 40 deg down;
    (b) vertical channels on the inside of each bay's side panels, 30 behind the front, facing diagonally into the bay (4 W/m).
    The shelf strips are left VISIBLE to the camera (only geometry hides them: the emitting face points away from the passage);
    the vertical ones are camera-hidden."""
    for (nm, loc, dv, L, e, kind) in STRIPS:
        if kind == 'shelf':
            o = _light(PFX + f'{WIN} – in-bay strip {nm}', 'AREA', loc, 0.8 * L,   # rev 5: -0.5 stop more (bay soffits <= ~0.85)
                        sx=0.010, sy=L, rot=_rot_from(dv, (0, 1, 0)), hidden=False); lights.append(o)
            try: o.visible_glossy = False
            except Exception: pass
        else:
            lights.append(_light(PFX + f'{WIN} – vertical bay strip {nm}', 'AREA', loc, 0.75 * L, sx=0.010, sy=L, rot=_rot_from(dv, (0, 0, 1))))   # rev 5: -30 % (shelf soffits <= ~0.85)
    for (nm, loc, dv, e, (sx_, sy_)) in LED_EXTRA:
        lights.append(_light(nm, 'AREA', loc, e, sx=sx_, sy=sy_, rot=_rot_from(dv, (1, 0, 0))))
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
    runs = [('x', yN, -1, max(xleaf, -4.10) + 0.012, PX0), ('y', XW, 1, D1Y[0] - 0.002, JY0),
            ('y', XW + 0.002, 1, YS, YE - 0.004), ('x', YS + 0.002, 1, XW, PX0), ('y', PX0 - 0.002, -1, YS, YE - 0.004),
            ('x', YE - 0.004, -1, XW + 0.002, JF - 0.050), ('x', YE - 0.004, -1, EF + 0.050, PX0 - 0.002)]   # skirting returns round the run ends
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

def limewash_skins(M):
    """rev 2: walk-in walls in an ivory lime-wash (#ECE3D2, matt, mottled) so the plaster reads ivory, not tan: 2 mm skins on the
    alcove's west wall, P's passage face and the south wall around W2 (the landing's north wall is the block skim, same finish)"""
    A = Acc(181); lw = M['limewash']; t = 0.002
    A.box(lw, XW, XW + t, YS, YE, 0.0, ZB, grain='z', bevel=0)                                   # west wall, alcove
    A.box(lw, PX0 - t, PX0, YS, YE, 0.0, ZB, grain='z', bevel=0)                                 # P passage face, alcove
    for (x0, x1, z0, z1) in ((XW, W2X[0], 0.0, H), (W2X[1], PX0, 0.0, H), (W2X[0], W2X[1], 0.0, W2Z[0]), (W2X[0], W2X[1], W2Z[1], H)):
        A.box(lw, x0, x1, YS, YS + t, z0, z1, grain='z', bevel=0)                                # south wall around W2
    return [A.build(PFX + f'{WIN} – ivory lime-wash skins (alcove walls)', 0)]

def block_skim(M):
    """5 mm lime-plaster skim on the RCC block's landing face and the notch fill: the landing's north wall is one plaster line from
    the bath wall to P"""
    # rev 2: the skim stops at D1's frame/architrave (it used to run through D1's north jamb + architrave at the west wall corner)
    x0 = XW; d1 = next((o for o in bpy.data.objects if _is_d1(o)), None); hit = []
    if d1:
        bpy.context.view_layer.update()
        for q in _family(d1):
            if q.type != 'MESH' or 'stop' in q.name.lower() or q.name.endswith(' leaf'): continue
            lo, hi = _wbox(q)
            if hi.y > BLKY - SKIM + 0.0005 and lo.y < BLKY and lo.x < XW + 0.30 and hi.x > x0: x0 = hi.x; hit.append(q.name)
    if hit: LOG['moved'].append(f'block skim starts at x {x0:.3f} (clear of D1 parts {hit})')
    o = C.box(PFX + f'{WIN} – lime plaster skim on the RCC block + notch face', (PX0 - x0, SKIM, H), ((x0 + PX0) / 2, BLKY - SKIM / 2, H / 2), M['limewash'])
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
    bpy.context.view_layer.update(); cl = {k: v for k, v in LOG['checks'].items() if k not in ('clearances', 'issues')}; issues = []
    get = lambda n: _fam_box(bpy.data.objects[n]) if n in bpy.data.objects else None
    # ---------------- bedroom
    bed = get(f'{ROOM} – King bed (antique teak)'); bench = get(f'v8_wallfix {ROOM} – end-of-bed bench')
    if bed:
        lo, hi = bed; cl['bed box (x0 y0 x1 y1)'] = [round(v, 3) for v in (lo.x, lo.y, hi.x, hi.y)]
        cl['bed west side -> P bedroom face (>=0.60)'] = round(lo.x - PX1, 3)
        cl['bed east side -> east wall (FD1 route >=0.90)'] = round(XE - hi.x, 3)
        r = [_ray_d((hi.x + 0.01, y, 0.6), (1, 0, 0)) for y in (-7.1, -7.5, -7.9, -8.3, -8.7)]
        cl['bed east side -> FD1 sheer curtain face (stacked south, rays y -7.1..-8.7)'] = min(v[0] + 0.01 for v in r if v[0] is not None) if any(v[0] for v in r) else None
        rn = [_ray_d((hi.x + 0.01, y, 1.2), (1, 0, 0)) for y in (-7.10, -7.40, -7.70)]
        cl['FD1 open (north) half: bed side -> glass/wall, nothing soft in between (y -7.1..-7.7)'] = [v[0] if v[0] is not None else 'open (sliding panel parked south; nothing within 4 m)' for v in rn]
        cl['bed axis BX / room centre'] = [BX, round((PX1 + XE) / 2, 3)]
        # hard frame (head rail 2.04 wide, the posts at the foot 2.174) and duvet: measured on the bed's parts
        bo = bpy.data.objects[f'{ROOM} – King bed (antique teak)']; parts = {}
        for q in _family(bo):
            if q.type != 'MESH': continue
            lo2, hi2 = _wbox(q); nm = q.name.lower()
            k = 'duvet' if any(t in nm for t in ('duvet', 'quilt', 'cover', 'throw', 'bedspread', 'blanket', 'mattress')) else 'frame'
            if hi2.z - lo2.z > 0.02 and hi2.x - lo2.x > 1.5:
                pl = parts.setdefault(k, [9, -9]); pl[0] = min(pl[0], lo2.x); pl[1] = max(pl[1], hi2.x)
        for k, (a_, b_) in parts.items():
            cl[f'bed {k} x / sides W (to P) / E (to the east wall)'] = [round(a_, 3), round(b_, 3), round(a_ - PX1, 3), round(XE - b_, 3)]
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
        if not b or 'skirting' in o.name or 'door D' in o.name or 'rug' in o.name.lower() or b[1].z < 0.02 or b[0].z > 2.38: continue
        lo, hi = b
        for fx in np.linspace(0, 1, 7):
            for fy in np.linspace(0, 1, 7):
                px, py = lo.x + (hi.x - lo.x) * fx, lo.y + (hi.y - lo.y) * fy
                if px <= hx and py <= hy and math.hypot(px - hx, py - hy) < R - 0.005: bad.append(o.name); break
            else: continue
            break
    cl['door D swing clear'] = not bad
    if bad: issues.append(('door D swing', sorted(set(bad))))
    mo = bpy.data.objects.get(PFX + f'{ROOM} – full-length mirror (old teak, brass fillet)'); mir = get(mo.name) if mo else None
    if mir:
        lo, hi = mir; cl['bedroom mirror box (MZ-12 column face, flat on French cleats)'] = [round(v, 3) for v in (lo.x, lo.y, lo.z, hi.x, hi.y, hi.z)]
        cl['bedroom mirror on the column face (y >= -6.95, cleats on the face)'] = bool(lo.y >= -6.95 and abs(hi.x - XC) < 0.003)
        cl['bedroom mirror north edge -> door D arc (y -6.339)'] = round(-6.339 - hi.y, 3)
        if bed: cl['bed foot / duvet -> mirror face (route D -> FD1, >= 0.90)'] = round(lo.x - bed[1].x, 3)
        if not lo.y >= -6.95: issues.append(('fixing', 'mirror off the column face'))
        if hi.y > -6.339: issues.append(('door D', 'mirror inside the door D arc'))
        if bed and lo.x - bed[1].x < 0.895: issues.append(('clearance', 'bed foot -> mirror < 0.90'))
        # what the mirror shows: eye -> 7 x 9 points on the glass -> reflect -> first hit (bed family = 'BED')
        Mf = _mirror_frame(); nr = Vector(mo['normal']); bedfam = {q.name for q in _family(bpy.data.objects[f'{ROOM} – King bed (antique teak)'])} if bed else set()
        hw = MIRB['w'] / 2 - MIRB['frame'] - 0.01; refl = {}
        for tag, eye in (('O1 threshold (-2.70, -6.05, 1.60)', (-2.70, -6.05, 1.60)), ('O1 seated / bedroom side (-2.45, -6.20, 1.45)', (-2.45, -6.20, 1.45)),
                         ('pillows (BX, -8.70, 0.90)', (BX, -8.70, 0.90)), ('door D threshold (0.55, -5.60, 1.60)', (0.55, -5.60, 1.60)),
                         ('route D -> FD1 mid (0.30, -6.60, 1.60)', (0.30, -6.60, 1.60))):
            hits_ = {}
            for yy in np.linspace(-hw, hw, 7):
                for zz in np.linspace(MIRB['z0'] + MIRB['frame'] + 0.01, MIRB['z1'] - MIRB['frame'] - 0.01, 9):
                    pg = Mf @ Vector((-0.016, yy, zz)); e = Vector(eye); d = (pg - e).normalized()
                    if d.dot(nr) >= 0: hits_['back of mirror'] = hits_.get('back of mirror', 0) + 1; continue
                    r_ = d - 2 * d.dot(nr) * nr; dist, ob = _ray_d(pg + r_ * 0.01, r_, 12.0, skip=())
                    k = 'BED' if ob in bedfam else (ob or 'none')[:38]
                    hits_[k] = hits_.get(k, 0) + 1
            refl[tag] = hits_
        cl['mirror shows (63 rays per eye)'] = refl
        cl['mirror shows the bed from (eyes): BED rays of 63'] = {t: h_.get('BED', 0) for t, h_ in refl.items()}
    dd = next((o for o in bpy.data.objects if o.parent is not None and o.parent.name == 'Openings' and o.get('v8') == 'D' and o.name.endswith('– Master Bed')), None)
    if dd is not None:
        kd = {q.name.split(' – Master Bed ')[-1]: q for q in dd.children}
        if kd.get('handle') is not None: cl['door D lever max x (parked %.0f) / column face' % DOORD_PARK] = [round(_wbox(kd['handle'])[1].x, 3), XC]
        if kd.get('handle') is not None and _wbox(kd['handle'])[1].x > XC - 0.003: issues.append(('door D lever hits MZ-12', round(_wbox(kd['handle'])[1].x - XC, 3)))
        if kd.get('leaf') is not None and mir:
            pts = [kd['leaf'].matrix_world @ v.co for v in kd['leaf'].data.vertices]; tip = min(pts, key=lambda p_: p_.y)
            cl['door D leaf tip (parked) -> mirror north edge (y)'] = round(tip.y - mir[1].y, 3)
        stp = get(PFX + f'{ROOM} – door D brass skirting stop (MZ-12 face)')
        if stp: cl['door D stop box'] = [round(v, 3) for v in (stp[0].x, stp[0].y, stp[0].z, stp[1].x, stp[1].y, stp[1].z)]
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
    cl['table on the W2 axis (table centre / W2 centre)'] = [round((DT['x0'] + DT['x1']) / 2, 3), round(W2C, 3)]
    # W2 glazing (0.60 x 2.10): table top + apron 0.62..0.76 across, (legs outside the jambs), stand base, swing mirror + 2 posts
    blocked = 0.60 * (0.030 + APRON) + 0.30 * 0.030 + 0.34 * 0.52 + 2 * 0.022 * 0.37
    cl['W2 glazing blocked by table + swing mirror (of 1.26 m2)'] = f'{blocked:.3f} m2 = {100 * blocked / 1.26:.0f} %'
    pl = get(PLANT)
    if pl: cl['plant (east alcove recess) box x / gap to the table end / to P'] = [round(pl[0].x, 3), round(pl[1].x, 3), round(pl[0].x - DT['x1'], 3), round(PX0 - pl[1].x, 3)]
    d1 = next((o for o in bpy.data.objects if _is_d1(o)), None)
    if d1:
        for q in _family(d1):
            if q.name.endswith(' leaf'):
                lo, hi = _wbox(q); cl['D1 leaf parked box'] = [round(v, 3) for v in (lo.x, lo.y, lo.z, hi.x, hi.y, hi.z)]
                cl['D1 leaf top -> west band underside over the landing (>= 0.040)'] = round(ZB + LAND_RAISE - hi.z, 3)
                if ZB + LAND_RAISE - hi.z < 0.040: issues.append(('D1 leaf top too close to the band', round(ZB + LAND_RAISE - hi.z, 3)))
        pv = bpy.data.objects.get(PFX + 'D1 leaf pivot')
        if pv:
            lf = next(q for q in _family(d1) if q.name.endswith(' leaf')); px_, py_ = pv.matrix_world.translation.x, pv.matrix_world.translation.y
            R = max(math.hypot((lf.matrix_world @ Vector(c)).x - px_, (lf.matrix_world @ Vector(c)).y - py_) for c in lf.bound_box)
            pts_ = [(px_ + R * math.sin(t), py_ - R * math.cos(t)) for t in np.linspace(0, math.radians(D1_PARK), 85)]
            arc = min([y_ - JY0 for x_, y_ in pts_ if x_ > JB - 0.001] or [9.0])
            cl['D1 parked angle / pivot / leaf radius'] = [D1_PARK, round(px_, 3), round(py_, 3), round(R, 3)]
            cl['D1 arc -> west run start (y -6.51)'] = round(arc, 3)
            if arc < 0.0: issues.append(('D1 arc hits the west run', round(arc, 3)))
        st = get(PFX + f'{WIN} – D1 brass wall door stop (block face)')
        if st: cl['D1 door stop box'] = [round(v, 3) for v in (st[0].x, st[0].y, st[0].z, st[1].x, st[1].y, st[1].z)]
        # D1 vs the RCC block MZ-09 and the plaster skim (exact triangle overlap)
        blk = [o for o in bpy.data.objects if o.parent is None and o.type == 'MESH' and ('MZ-09' in o.name or o.name == PFX + f'{WIN} – lime plaster skim on the RCC block + notch face')]
        bd = _bvh(d1); nt = {}
        for o in blk:
            tb = _bvh(o); k = sum(len(t1.overlap(t2)) for t1 in bd for t2 in tb)
            nt[o.name[:40]] = k
            if k: issues.append(('D1 collides', o.name[:40], k))
        cl['D1 overlaps with MZ-09 / block skim (BVH faces)'] = nt
    cl['band door top -> batten underside (>= 0.040)'] = round((H - BATTEN[1]) - DOOR_TOP, 3)
    if (H - BATTEN[1]) - DOOR_TOP < 0.040: issues.append(('band door top too close to the batten', round((H - BATTEN[1]) - DOOR_TOP, 3)))
    # band doors SLIDE (bypass, no swing): spot bodies (canopy, body, louvre; tilted) -> nearest door plane, horizontal
    worst = 9.0
    for k, (ys, sd) in enumerate(list(SPOTS) + [(S4[1], '0')] + [(fy, 'F') for fx, fy in FACE]):
        xs_ = XAX if k < len(SPOTS) else (XAX if k == len(SPOTS) else FACE[k - len(SPOTS) - 1][0])
        off = 0.0 if sd in ('0', 'F') else 0.135 * math.sin(math.radians(SPOT_AIM)) * (-1 if sd == 'W' else 1)
        for side in ('W', 'E'):
            for (yn_, ys_, xp) in DOORS.get(side, []):
                if not (min(yn_, ys_) - 0.05 <= ys <= max(yn_, ys_) + 0.05): continue
                worst = min(worst, abs(xs_ + off - xp) - 0.034)
    cl['sliding band doors: door planes -> nearest spot body (horizontal)'] = round(worst, 3)
    if worst < 0.040: issues.append(('band door plane < 40 from a spot', round(worst, 3)))
    cl['alcove south end: scribe filler -> W2 reveal (blind inside the reveal)'] = round(FILL, 3)
    # ---------------- support: nothing floats / sinks
    sup = {}
    for n in [f'{WIN} – teak storage run (west wall)', f'{WIN} – teak storage run (east, on the partition)', f'{WIN} – dressing table (teak, brass sabots)',
              f'{WIN} – dressing stool frame']:
        b = get(PFX + n)
        if b: sup[n] = round(b[0].z, 4)
    for n in (PLANT + ' pot', f'{ROOM} – King bed (antique teak)', f'{ROOM} – Nightstand W', f'{ROOM} – Nightstand E', f'v8_wallfix {ROOM} – end-of-bed bench'):
        b = get(n)
        if b: sup[n] = round(b[0].z, 4)
    cl['floor-standing lowest z (rug-standing pieces +8 mm)'] = sup
    for n, z in sup.items():
        if abs(z) > 0.012: issues.append(('floats/sinks', n, z))
    b = get(PFX + f'{ROOM} – full-length mirror (old teak, brass fillet)')
    if b and abs(b[1].x - XC) > 0.003: issues.append(('mirror off the column', round(b[1].x - XC, 4)))
    b = get(PFX + f'{WIN} – ceiling batten + brass cylinder spots')
    if b and abs(b[1].z - H) > 0.004: issues.append(('batten off the ceiling', round(b[1].z, 4)))
    b = get(f'{ROOM} – block print textile')
    if b: cl['textile box'] = [round(v, 3) for v in (b[0].x, b[0].y, b[0].z, b[1].x, b[1].y, b[1].z)]
    to = bpy.data.objects.get(f'{ROOM} – block print textile')
    if to:
        af = _art_faces(to)
        if af:
            big = max(af, key=lambda t: t[3]); dn = big[2].dot(Vector((0, -1, 0)))
            ims = sorted({n.image.name for q in _family(to) if q.type == 'MESH' for sl in q.material_slots if sl.material and sl.material.use_nodes
                          for n in sl.material.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image})
            cl['textile art normal . (0,-1,0) (> 0.9 = faces the room) / images'] = [round(dn, 3), ims]
            if dn < 0.9: issues.append(('textile art faces the wall', round(dn, 3)))
        else: issues.append(('textile art face not found',))
    cu = bpy.data.objects.get(f'{ROOM} – Curtains #123')
    if cu:
        rod = next((q for q in _family(cu) if q.name.endswith('_rod')), None); cls = [q for q in _family(cu) if '_cloth' in q.name]
        if rod: cl['FD1 rod y'] = [round(_wbox(rod)[0].y, 3), round(_wbox(rod)[1].y, 3)]
        if cls:
            cy1 = max(_wbox(q)[1].y for q in cls); cl['FD1 sheer stack y (max) / clear north half (to -6.9625)'] = [round(cy1, 3), round(-6.9625 - max(cy1, -7.848), 3)]
            if cy1 > -7.848 + 0.005: issues.append(('FD1 sheer in the open half', round(cy1, 3)))
        fam = [q for q in _family(cu) if q.type == 'MESH']; rcc = [o for o in bpy.data.objects if o.parent is None and o.type == 'MESH' and ('MZ-12' in o.name or 'MZ-03' in o.name)]
        k = 0
        for q in fam:
            lo2, hi2 = _wbox(q)
            for o in rcc:
                lo3, hi3 = _fam_box(o)
                if min(hi2.x, hi3.x) - max(lo2.x, lo3.x) > 0.0015 and min(hi2.y, hi3.y) - max(lo2.y, lo3.y) > 0.0015 and min(hi2.z, hi3.z) - max(lo2.z, lo3.z) > 0.0015: k += 1
        cl['FD1 curtain parts overlapping MZ-12 / MZ-03 (box)'] = k
        if k: issues.append(('FD1 curtain into the RCC', k))
    if b and abs(b[1].y - TEXT_WALL_Y) > 0.006: issues.append(('textile off the wall', round(b[1].y - TEXT_WALL_Y, 4)))
    if b: cl['textile back -> finished wall face (probed)'] = round(TEXT_WALL_Y - b[1].y, 4)
    b = get(PFX + f'{WIN} – dressing table swing mirror')
    if b:
        cl['swing mirror z / x'] = [round(b[0].z, 3), round(b[1].z, 3), round(b[0].x, 3), round(b[1].x, 3)]
        if b[0].z < DT['ztop'] + 0.028 + 0.005: issues.append(('swing mirror hits the stand base', round(b[0].z, 3)))
        if b[0].x < W2C - SMIR['posts'] + 0.011 or b[1].x > W2C + SMIR['posts'] - 0.011: issues.append(('swing mirror hits a post', round(b[0].x, 3), round(b[1].x, 3)))
    # rev 5: the bead-fixed blind against W2's frame, sash, beads and glass (exact triangle overlap, 1.5 mm shrink)
    bl = bpy.data.objects.get(PFX + f'{WIN} – W2 pleated linen blind (bead-fixed TDBU, glass sight line)')
    if bl:
        tb_ = _bvh(bl); res = {}
        for o in bpy.data.objects:
            if o.type != 'MESH' or o is bl or o.name.startswith(PFX) or not _alive(o): continue
            lo, hi = _wbox(o)
            if hi.x < -4.26 or lo.x > -3.58 or hi.y < -9.30 or lo.y > -9.10 or hi.z < 0.25 or lo.z > 2.45: continue
            if (hi.x - lo.x) > 3.0 or (hi.y - lo.y) > 3.0: continue                        # whole-building wall / floor meshes: rays below
            k = sum(len(t1.overlap(t2)) for t1 in tb_ for t2 in _bvh(o)); res[o.name[:48]] = k
            if k: issues.append(('W2 blind collides', o.name[:40], k))
        cl['W2 blind vs W2 frame / sash / glass (BVH faces)'] = res
        bb = _wbox(bl); cl['W2 blind box (x0 y0 z0 x1 y1 z1)'] = [round(v, 3) for v in (bb[0].x, bb[0].y, bb[0].z, bb[1].x, bb[1].y, bb[1].z)]
        g_, gn_ = _ray_d((W2C, YS + 0.2, 1.6), (0, -1, 0), 1.0, skip=('blind',)); cl['W2 first surface behind the blind line (y) / object'] = [round(YS + 0.2 - g_, 4) if g_ else None, gn_]
    st = get(PFX + f'{WIN} – dressing stool cushion (indigo block print)')
    za_ = DT['ztop'] - 0.030 - APRON
    if st:
        cl['stool top -> apron cusp tips / drawer-box underside (seated thigh room)'] = [round(za_ - st[1].z, 3), round(za_ + 0.012 - st[1].z, 3)]
        cl['stool cushion top z'] = round(st[1].z, 3)
        cl['stool tucked y / table front'] = [round(st[0].y, 3), round(st[1].y, 3), round(DT['y0'] + DT['d'], 3)]
    if st and st[1].z > za_ - 0.02: issues.append(('stool does not tuck under', round(st[1].z, 3)))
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
        if lo.y < YS - 0.003 and 'blind' not in n and 'reveal' not in n: issues.append(('into the south wall', n, round(YS - lo.y, 4)))
        if hi.y > YN + 0.003: issues.append(('into the north wall', n, round(hi.y - YN, 4)))
        if hi.z > H + 0.004: issues.append(('into the ceiling', n, round(hi.z - H, 4)))
        if lo.z < -0.02 and 'rug' not in n.lower() and 'runner' not in n.lower(): issues.append(('sinks', n, round(lo.z, 3)))
    # ---------------- object-object collisions: bbox prefilter, then exact triangle overlap (BVH) between families
    skip_pairs = (('stool', 'dressing table'), ('swing mirror', 'dressing table'), ('pachira', 'pachira'))   # checked above: tucks under the apron / pinned on its posts
    roots = [(o, bb) for (o, bb) in roots if 'lime-wash skins' not in o.name]       # 2 mm paint skins on the wall planes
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
    near = 0
    for o in bpy.data.objects:
        if o.type != 'MESH' or not _alive(o): continue
        lo, hi = _wbox(o)
        if hi.x < XE - 1.5 or lo.x > XE + 1.5 or hi.y < -8.73 - 1.5 or lo.y > -6.96 + 1.5: continue
        near += 1
        for sl in o.material_slots:
            if sl.material and any(k in sl.material.name.lower() for k in ('cane', 'rattan', 'wicker', 'straw')) and (o.name, sl.material.name) not in cane:
                cane.append((o.name, sl.material.name))
    cl['cane scan: meshes within 1.5 m of FD1 (incl. balcony)'] = near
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
    d1_hardware(M, next((o for o in bpy.data.objects if _is_d1(o)), None))
    dressing_table(M, rs); stool(M); roman_blind(M); reveal_skins(M)   # rev 3: no wall lights (WL1/WL2 = option)
    ceiling_lights(M, lights); block_skim(M); limewash_skins(M); strips(lights); runner(M); skirting(M)
    bedroom_mirror(M)
    for f in (lambda: door_d_park(M), textile_to_north_wall, lambda: plant_to_alcove(M), no_cane, lambda: balcony_chair_slats(M), fd1_sheer,
              arch_panel_above_skirting, arch_r4, rug_lift, buried_decor, fan_2700, fan_on_axis, drop_ceiling_cylinder, pillow_sag, lambda: duvet_roll(M), brass_shared):
        try: f()
        except Exception as e:
            import traceback; LOG['notes'].append(f'{getattr(f, "__name__", "fn")} ' + repr(e)[:150]); traceback.print_exc()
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
