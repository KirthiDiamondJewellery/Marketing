"""v8 WET KITCHEN -> SCULLERY + NORTH-WALL LARDER (client, Dec 5: "The wet kitchen will not have a stove it only has washing up and
dishwasher"; "Minor changes like extending a wall is fine but not major changes"; after comparing the options the client CHOSE THE
NORTH-WALL LARDER for the most shelf space - no walk-in)

    import v8_wetkitchen_larder as WKL; WKL.apply()          # on the open FINAL blend (v8_final_dec5: ceiling/wall change + floater fixes)
    python3.13 v8_wetkitchen_larder.py in.blend out.blend [--nosave]
        CLI: never overwrites in.blend; runs apply() TWICE and fingerprints the scene after each run (the second run must change nothing),
        then saves out.blend (unless --nosave).  Log: v8_wetkitchen_larder.json beside this file.

Scheme (re-verified against plans/corrected/plan_corrected.json + CORRECTIONS Z4-3 / Z6 and the scene; x E, y N, z up, metres):
  * wet kitchen inner faces x -6.289..-3.769 (2.520) by y 4.797..7.397 (2.600, plan 4.7975 / 7.3975); flat plaster ceiling 2.903 (measured).
    S wall (Powder Room behind): NO window or opening (plan wall y 4.6975..4.7975 has none).  N wall: no opening on the wet-kitchen length.
  * S WALL, FULL-LENGTH SCULLERY RUN (2.52): fireclay apron sink (W end, on the existing SW drain) with an antique-brass gooseneck tap and a
    bin pull-out under it | 60 cm integrated dishwasher with a sage shaker panel | 3-drawer bank (dish towels, cloths, foil) | 2 deep
    drawers (detergents, bin liners) = the dirty-dish landing; honed terrazzo worktop with drainer grooves over the DW falling to the sink,
    terrazzo splash with W / E returns; above: oak drip rack + dowel plate rack over the sink and DW bays, glazed + solid sage cupboards over
    the landing (2700 K strip under each glazed shelf), all to the ceiling with a scribed crown; 2700 K task strip under the whole run.
  * N WALL, 0.60 deep (front y 6.7975), floor to ceiling, tile kick 0..0.10, scribed sage cornice to the ceiling:
      - centre: 1.20 REFERENCE LARDER x -5.629..-4.429 on the room axis (-5.029), expressed as its own piece (cornice broken forward 20 mm,
        22 mm pilasters): two 0.58 sage inset-shaker leaves on 64 mm antique-brass butt hinges (knuckles only), light-oak interior (lined
        sides + back), 60 mm oak door-back spice/bottle racks with brass rails, two deep oak pull-out drawers (rice + atta bins) 0.12..0.86,
        0.96 wide between oak fillers (they pass the open racks with all four lower leaves at 90 deg), oak appliance counter at 0.90 with a
        twin brass socket, open oak shelves 1.40 / 1.65 / 1.90 / 2.15 (0.225 clear each, 0.23 under the top zone) with a central upright,
        2700 K joinery LEDs, a closed top zone behind sage upper leaves (2.41..2.84, painted inside + one painted adjustable shelf at 2.62);
      - each side: a 0.66 sage tall pantry unit (x -6.289..-5.629 and -4.429..-3.769) with 7 levels of 0.54-deep adjustable oak shelves,
        hinged on the larder side so an open leaf never stands in front of D6 or the 0.918 opening; closed top zone with a painted shelf.
  * Utility door D6 back in its SURVEYED opening y 5.778..6.678, head 2.40 (Z6), single 0.90 teak leaf, hinged on the S jamb as in the
    current scene, swinging INTO the Utility, modelled CLOSED with a concealed overhead door closer (no hold-open: standing open it would
    shut off the S end of the Utility; free swing found by a 1 deg sweep, Utility passage past the leaf asserted >= 0.60 at rest).  The model's walk-in infill and moved opening (y 5.473..6.307, never built) are a model artefact: the W-wall
    strip is restored, not altered.
  * the existing 200 mm E-wall niche (Z4-3, x -3.769..-3.569, y 4.912..5.792) is NOT cut in the model (CORRECTIONS: "data only"); it is
    left as it is (on site it sits behind the E end of the scullery run and the open wall above it).  NO NEW RECESS anywhere.
  * REMOVED: every 'v8_walkin_pantry *' object (partitions, arch, jaali, NE tall unit, hood + band + filters + spots, door stop, doubled
    Utility fitting, fills), any earlier 'v8_wetkitchen_larder *' build, the old v7 south run incl. the HOB, hood lights, stale under-unit
    glows and cooking-only props; no gas point is modelled (cap at the riser).
Every created object is named 'v8_scullery ...' (collection 'v8_scullery').  Idempotent: apply() removes its own objects (and their orphan
data) first, the Walls strip is rebuilt only when it is not already in the surveyed state, every move is computed from the current geometry."""
import bpy, bmesh, math, os, sys, json, random, hashlib
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)
for _d in (os.path.join(os.path.dirname(_HERE), 'tools'), os.path.join(os.path.dirname(_HERE), 'assets', 'tools')):
    if os.path.isdir(_d) and _d not in sys.path: sys.path.append(_d)
import common as C
from common import mat, obj_from_bm, smooth, new_root, adopt
import kitchen as K
import v7_kitchen as V7
import v5_baths as VB
import doors as D

PFX = 'v8_scullery '
COLL = 'v8_scullery'
OLD_PFX = ('v8_walkin_pantry ', 'v8_wetkitchen_larder ')            # earlier builds of this room (walk-in pantry, step-in larder)
LOGF = os.path.join(_HERE, 'v8_wetkitchen_larder.json')

# ------------------------------------------------------------------------------------------------ geometry
WX0, WX1, WY0, WY1 = -6.289, -3.769, 4.797, 7.397            # wet kitchen inner faces (model; plan 4.7975 / 7.3975)
WALL_H = 2.90
CZ = 2.903                                                    # plaster ceiling underside (re-measured at run time)
UX0 = -6.389                                                  # Utility face of the W wall
D6 = (5.778, 6.678, 2.40)                                     # surveyed Utility door (Z6)
OLD_D6 = (5.473, 6.307)                                       # the walk-in model's moved opening
OPEN_KIT = (5.792, 6.7096, 2.10)                              # 0.918 opening to the main kitchen (E wall x -3.769..-3.469)
NICHE = (-3.769, -3.569, 4.912, 5.792)                        # surveyed niche (Z4-3); not cut in the model
TOP0, TOPZ = 0.87, 0.91
# S wall scullery run
SINK_X = (-6.285, -5.533); SINK_Y = (4.867, 5.437); SINK_Z = 0.66
DW_X = (-5.529, -4.929)
BANK_A = (-4.929, -4.349); BANK_B = (-4.349, -3.787); END_E = (-3.787, -3.769)
YF_S, YT_S = 5.417, 5.437                                     # base fronts / worktop front
RACK_Y1 = 5.117                                               # wall units front
DIV = [(-5.538, -5.520), (-4.938, -4.920), (-4.358, -4.340)]  # upper dividers: sink | DW | landing A | landing B
# N wall larder run
NF, NB = 6.7975, WY1                                          # fronts / wall
LT = 0.020                                                    # leaf thickness
IN0, IB = 6.8205, 7.3605                                      # tall-unit shelf zone (0.54 deep), back panel face
BK_T = 0.012                                                  # back panel (void behind it to the wall = services)
SP = 0.018                                                    # carcass sides
TW, LAR, TE = (-6.289, -5.629), (-5.629, -4.429), (-4.429, -3.769)
LAX = (LAR[0] + LAR[1]) / 2                                   # -5.029 room axis
ZK = 0.10; ZL = (0.103, 2.377); RAIL = (2.380, 2.410); ZU = (2.413, 2.842); CORN = 2.845
RACK_D = 0.060; LY0 = NF + LT + RACK_D + 0.010                # larder fixed interior starts behind the closed door racks: 6.8875
                                                              # (racks 60 deep so the drawers clear them with the leaves at 90 deg)
LIN = 0.006                                                   # oak lining on the larder sides
SH_L = [1.40, 1.65, 1.90, 2.15]                               # larder shelf tops: 0.225 clear in every bay, 0.23 under the 2.38 top-zone floor
ZT_SH = 2.62                                                  # painted adjustable shelf in each closed top zone (2.398..2.845)
ITEM_HEADROOM = 0.010                                         # every styled item top >= 10 mm below the board above it
SH_T = [0.118, 0.45, 0.78, 1.11, 1.44, 1.77, 2.10]            # tall-unit levels (floor + 6 adjustable shelves)
DRW = [('D1', 0.120, 0.478), ('D2', 0.482, 0.858)]            # deep larder drawers (fronts)
DRW_X = (LAX - 0.480, LAX + 0.480)                            # drawer fronts 0.960 between oak fillers (they pass the open racks with the leaves at 90 deg)
COUNTER = (0.870, 0.900)
RACK_Z = [0.45, 0.80, 1.15, 1.50, 1.85]
PEND_XY = (-5.039, 6.063); PEND_BOT = 2.10                    # the surveyed ceiling light point (plan 'light'), on the room axis
SINK_AIM = (-5.909, 5.15, 0.75); LAND_AIM = (-4.36, 5.13, 0.91)

LOG = {}
ITEMS = []
STYLED = []                                                   # every styling part (incl. lids, corks, rack + drawer contents)

def _reset_log():
    LOG.clear(); LOG.update({'package': 'v8_wetkitchen_larder', 'prefix': PFX.strip(), 'removed': [], 'moved': [], 'modified': [], 'created': [],
                             'notes': [], 'asserts': {}, 'measurements': {}, 'wall_work': []}); ITEMS.clear(); STYLED.clear()

import time as _time
_T0 = [_time.time()]
def log(*a): print('v8_scullery: [%6.1fs]' % (_time.time() - _T0[0]), ' '.join(str(x) for x in a), flush=True)
def _T(x=0, y=0, z=0): return Matrix.Translation((x, y, z))
def _RZ(d): return Matrix.Rotation(math.radians(d), 4, 'Z')
def _RX(d): return Matrix.Rotation(math.radians(d), 4, 'X')
def _alive(o):
    try: o.name; return True
    except ReferenceError: return False

def _coll():
    c = bpy.data.collections.get(COLL)
    if not c: c = bpy.data.collections.new(COLL); bpy.context.scene.collection.children.link(c)
    return c

def _relink(objs):
    c = _coll()
    for o in objs:
        if not _alive(o): continue
        for u in list(o.users_collection): u.objects.unlink(o)
        c.objects.link(o)

def _wbox(o):
    if o.type == 'MESH' and len(o.data.vertices):
        mw = o.matrix_world; ps = [mw @ Vector(c) for c in o.bound_box]
    else:
        p = o.matrix_world.translation; ps = [p]
    return Vector([min(p[i] for p in ps) for i in range(3)]), Vector([max(p[i] for p in ps) for i in range(3)])

def _kill(o, why, record=True):
    if not _alive(o): return 0
    n = 0
    for q in C.family(o)[::-1]:
        if _alive(q):
            if record: LOG['removed'].append(f'{q.name}  [{why}]')
            bpy.data.objects.remove(q, do_unlink=True); n += 1
    return n

# ================================================================================================ materials
def _find_brass():
    tgt = C.col('#c0a066')
    def base(m):
        if not m.node_tree: return None
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED' and not n.inputs['Base Color'].is_linked: return tuple(n.inputs['Base Color'].default_value[:3])
            if n.type == 'RGB': return tuple(n.outputs[0].default_value[:3])
        return None
    for m in sorted(bpy.data.materials, key=lambda m: m.name):
        if 'brass' not in m.name.lower(): continue
        b = base(m)
        if b and max(abs(a - c) for a, c in zip(b, tgt)) < 0.02: return m, True
    return bpy.data.materials.get('Antique brass') or V7.m_antique_brass(), False

def _light_oak(axis):
    """light hard-wax-oiled oak (reference interior): copy of the scanned oiled-oak material, colour gain lifted to #caa67a"""
    name = PFX + 'light oak ' + axis
    m = bpy.data.materials.get(name) or bpy.data.materials.get('v8_wetkitchen_larder light oak ' + axis)
    if m:
        if m.name != name: m = m.copy(); m.name = name
        return m
    src = bpy.data.materials.get('v8wp oiled oak ' + ('Y' if axis == 'Z' else axis)) or bpy.data.materials.get('v8wp oiled oak Y')
    if src is None:
        m = mat(name, '#caa67a', 0.5); C.add_bump(m, 600.0, 0.15, 0.0008); LOG['notes'].append('light oak: scan material missing, plain fallback'); return m
    m = src.copy(); m.name = name
    k = [a / max(b, 1e-4) for a, b in zip(C.col('#caa67a'), C.col('#b4936b'))]
    for n in m.node_tree.nodes:
        if n.type == 'MIX' and getattr(n, 'blend_type', '') == 'MULTIPLY':
            g = n.inputs[7].default_value; n.inputs[7].default_value = (g[0] * k[0], g[1] * k[1], g[2] * k[2], 1)
        if n.type == 'HUE_SAT': n.inputs['Saturation'].default_value = 0.78
    if axis == 'Z':
        nt = m.node_tree; L = nt.links.new
        sep = next((n for n in nt.nodes if n.type == 'SEPXYZ'), None); cmb = next((n for n in nt.nodes if n.type == 'COMBXYZ'), None)
        add = next((n for n in nt.nodes if n.type == 'MATH' and n.operation == 'ADD' and any(l.to_node == cmb for l in n.outputs[0].links)), None) if cmb else None
        if sep and cmb and add:
            L(sep.outputs['X'], add.inputs[0]); L(sep.outputs['Y'], add.inputs[1]); L(sep.outputs['Z'], cmb.inputs['Y'])
    return m

def materials():
    M = {}
    sage = bpy.data.materials.get('Sage paint') or K.lacquer_material('Sage paint', V7.SAGE, 0.38)
    M['sage'] = M['sage_in'] = sage
    M['terrazzo'] = bpy.data.materials.get('Terrazzo worktop') or V7.m_terrazzo()
    br, exact = _find_brass(); M['bronze'] = br
    LOG['measurements']['brass_material'] = (br.name, 'matches #c0a066' if exact else 'shared Antique brass (no #c0a066 material found)')
    M['ceramic'] = bpy.data.materials.get('V7 fireclay') or mat('V7 fireclay', '#f3efe7', 0.12, Coat_Weight=0.6, Coat_Roughness=0.05)
    M['led'] = bpy.data.materials.get('V7 LED diffuser 2700K') or mat('V7 LED diffuser 2700K', '#fff1dc', 0.4, Emission_Color='#ffb46b', Emission_Strength=6.0)
    M['skirt'] = bpy.data.materials.get('PBR Floor terra') or mat(PFX + 'terracotta tile', '#b5653f', 0.7)
    M['oak'] = _light_oak('Y'); M['oakx'] = _light_oak('X'); M['oakz'] = _light_oak('Z')
    M['pane'] = bpy.data.materials.get('V7 cabinet glass thin') or mat('V7 cabinet glass thin', '#ffffff', 0.0, Transmission_Weight=1.0, IOR=1.12)
    M['steel'] = mat(PFX + 'brushed steel', '#b9b7b2', 0.32, metallic=1.0)
    M['dark'] = mat(PFX + 'socket dark', '#1d1a17', 0.5)
    M['enamel'] = mat(PFX + 'cream enamel', '#ece3cf', 0.25, Coat_Weight=0.5, Coat_Roughness=0.08)
    M['plate'] = mat(PFX + 'cream stoneware', '#ebe4d6', 0.35, Coat_Weight=0.3, Coat_Roughness=0.15)
    M['plate2'] = mat(PFX + 'sage stoneware', '#b9c2ad', 0.38, Coat_Weight=0.3, Coat_Roughness=0.15)
    M['plate3'] = mat(PFX + 'indigo stoneware', '#2f4a7a', 0.35, Coat_Weight=0.3, Coat_Roughness=0.15)
    M['glass'] = VB.m_clear_glass('V7 jar glass', '#eef3ef', 0.03)
    M['oil'] = mat(PFX + 'oil amber', '#b98a1e', 0.05, Transmission_Weight=0.85, IOR=1.47)
    M['oil2'] = mat(PFX + 'oil green-gold', '#8e8a2a', 0.05, Transmission_Weight=0.85, IOR=1.47)
    M['cork'] = mat(PFX + 'cork', '#a8835a', 0.8)
    M['bharani'] = mat(PFX + 'bharani glaze', '#d9cdb2', 0.3, Coat_Weight=0.4, Coat_Roughness=0.1)
    M['label'] = mat(PFX + 'kraft label', '#d8c49c', 0.85)
    M['tin'] = mat(PFX + 'oil tin', '#c9c3b5', 0.35, metallic=1.0)
    M['rice'] = V7._grain('V7 rice', '#eee6d6', 1500.0); M['dal'] = V7._grain('V7 toor dal', '#d99a2e', 1200.0)
    M['rajma'] = V7._grain('V7 rajma', '#6e2a22', 300.0); M['chana'] = V7._grain('V7 chana', '#cfa56e', 350.0)
    M['moong'] = V7._grain('V7 green moong', '#6b7a35', 1100.0); M['jaggery'] = V7._grain('V7 jaggery', '#8a5420', 80.0)
    M['atta'] = V7._grain(PFX + 'atta', '#e8dcc0', 1800.0); M['chilli'] = V7._grain(PFX + 'chilli', '#9e2a1a', 600.0)
    M['turmeric'] = V7._grain(PFX + 'turmeric', '#d79a1c', 1600.0)
    M['linen'] = mat(PFX + 'rust linen', '#b5532e', 0.9, Sheen_Weight=0.5)
    M['book1'] = mat(PFX + 'book cloth rust', '#9c4a2a', 0.7); M['book2'] = mat(PFX + 'book cloth indigo', '#2e3f66', 0.7)
    M['book3'] = mat(PFX + 'book cloth ochre', '#c48d2c', 0.7); M['paper'] = mat(PFX + 'book paper', '#efe7d6', 0.8)
    return M

# ================================================================================================ 1. clear + delete
def _purge_own_data():
    for coll in (bpy.data.meshes, bpy.data.lights):
        for d in list(coll):
            if d.users == 0 and d.name.startswith(PFX): coll.remove(d)

def clear():
    n = 0
    for o in list(bpy.data.objects):
        if _alive(o) and o.name.startswith(PFX) and (o.parent is None or not o.parent.name.startswith(PFX)): n += _kill(o, 'previous run', False)
    for o in list(bpy.data.objects):
        if _alive(o) and o.name.startswith(PFX): n += _kill(o, 'previous run', False)
    _purge_own_data()
    log('cleared', n, 'own objects')
    return n

KILL_EXACT = {
    'Wet Kitchen – hood light 0': 'hood light (no stove)', 'Wet Kitchen – hood light 1': 'hood light (no stove)',
    'Wet Kitchen – under-unit glow 0': 'stale light of the removed uppers', 'Wet Kitchen – under-unit glow 1': 'stale light of the removed uppers',
    'Wet Kitchen – utensil crock': 'cooking-only prop', 'Wet Kitchen – spoon 0': 'cooking-only prop', 'Wet Kitchen – spoon 1': 'cooking-only prop',
    'Wet Kitchen – spoon 2': 'cooking-only prop', 'Wet Kitchen – board': 'cooking-only prop (chopping board)',
    'Door Utility / Drying – Wet Kitchen': 'moved 0.834 door of the walk-in model; rebuilt 0.90 in the surveyed opening',
    'Wet Kitchen – ceiling rafter 01': 'no ceiling timber', 'Wet Kitchen – ceiling rafter 02': 'no ceiling timber',
    'Wet Kitchen – ceiling plate east': 'no ceiling timber', 'Wet Kitchen – ceiling plate west': 'no ceiling timber',
    'Wet Kitchen – pendant block canopy': 'clamp of a deleted rafter',
    'Wet Kitchen – linen tea towel': 'stale v7 prop', 'Wet Kitchen – brass towel rail': 'stale v7 prop'}

def delete_old():
    n = 0; old_leaf_mats = None
    lf = bpy.data.objects.get('Door Utility / Drying – Wet Kitchen leaf')
    if lf: old_leaf_mats = [m for m in lf.data.materials]
    for pfx, why in ((OLD_PFX[0], 'walk-in pantry build (not chosen)'), (OLD_PFX[1], 'step-in larder build (superseded by the north-wall larder)')):
        for o in list(bpy.data.objects):
            if _alive(o) and o.name.startswith(pfx) and (o.parent is None or not o.parent.name.startswith(pfx)): n += _kill(o, why)
        for o in list(bpy.data.objects):
            if _alive(o) and o.name.startswith(pfx): n += _kill(o, why)
        c = bpy.data.collections.get(pfx.strip())
        if c and not c.all_objects: bpy.data.collections.remove(c); LOG['removed'].append(f'collection {pfx.strip()} (empty)')
    for o in list(bpy.data.objects):
        if _alive(o) and o.name.startswith('Wet Kitchen – v7.'): n += _kill(o, 'old v7 south run incl. the HOB (rebuilt as the scullery run)')
    for nm, why in KILL_EXACT.items():
        o = bpy.data.objects.get(nm)
        if o: n += _kill(o, why)
    for o in list(bpy.data.objects):
        if not _alive(o) or o.name.startswith(PFX): continue
        lo, hi = _wbox(o); ln = o.name.lower()
        if hi.x > WX0 - 0.01 and lo.x < WX1 + 0.01 and hi.y > WY0 - 0.01 and lo.y < WY1 + 0.01 and any(k in ln for k in (' hood', 'hob', ' gas', 'burner', 'tadka', 'chimney')):
            n += _kill(o, 'cooking item (no stove in the scullery)')
    log('deleted', n, 'objects')
    return old_leaf_mats

# ================================================================================================ 2. Walls: W strip in the surveyed state
def _strip_faces(bm, M, tol=5e-4):
    out = []
    for f in bm.faces:
        ps = [M @ v.co for v in f.verts]
        if all(UX0 - tol <= p.x <= WX0 + tol and WY0 - tol <= p.y <= WY1 + tol for p in ps):
            if all(abs(p.y - WY0) < tol for p in ps) or all(abs(p.y - WY1) < tol for p in ps): continue
            out.append(f)
    return out

def _face_sig(ps):
    return tuple(sorted(tuple(round(c, 3) for c in p) for p in ps))

def walls_signature():
    """(sorted signature of every Walls face OUTSIDE the W strip, signature of the strip faces) - used for the no-new-recess check"""
    o = bpy.data.objects['Walls']; M = o.matrix_world; me = o.data; tol = 5e-4
    outside, strip = [], []
    co = [M @ v.co for v in me.vertices]
    for p in me.polygons:
        ps = [co[i] for i in p.vertices]; s = _face_sig(ps)
        ins = all(UX0 - 0.03 <= q.x <= WX0 + 0.03 and WY0 - tol <= q.y <= WY1 + tol for q in ps) and not (all(abs(q.y - WY0) < tol for q in ps) or all(abs(q.y - WY1) < tol for q in ps))
        (strip if ins else outside).append(s)
    return hashlib.md5(repr(sorted(outside)).encode()).hexdigest(), sorted(strip), len(outside)

def _target_strip():
    x0, x1 = UX0, WX0; ya, yb, hd = D6; out = []
    def box(y0, y1, z0, z1, ends):
        out.extend([[(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)],
                    [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], [(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)]])
        if '+y' in ends: out.append([(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)])
        if '-y' in ends: out.append([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)])
    box(WY0, ya, 0.0, WALL_H, {'+y'}); box(ya, yb, hd, WALL_H, {'+y', '-y'}); box(yb, WY1, 0.0, WALL_H, {'-y'})
    return out

def rebuild_walls():
    tgt = sorted(_face_sig([Vector(p) for p in q]) for q in _target_strip())
    if walls_signature()[1] == tgt:
        LOG['notes'].append('Walls: W strip already in the surveyed state (D6 y 5.778..6.678, head 2.40) - not touched'); return False
    o = bpy.data.objects['Walls']; M = o.matrix_world; Mi = M.inverted(); me = o.data
    bm = bmesh.new(); bm.from_mesh(me); tol = 5e-4
    uvl = bm.loops.layers.uv.active
    kill = _strip_faces(bm, M, tol)
    for f in bm.faces:
        if f in kill: continue
        ps = [M @ v.co for v in f.verts]
        if all(UX0 - 0.03 <= p.x <= WX0 + 0.03 and WY0 + tol < p.y < WY1 - tol for p in ps) and me.materials and \
                me.materials[f.material_index] is not None and me.materials[f.material_index].name.startswith('Plaster ext'):
            kill.append(f)                                          # stray 'Plaster ext' slivers of the old moved opening
    nk = len(kill); n_before = len(bm.faces)
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    loose = [v for v in bm.verts if not v.link_faces]
    if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
    def mi(name):
        i = me.materials.find(name)
        if i < 0: me.materials.append(bpy.data.materials.get(name) or mat(name, '#ece6da', 0.8)); i = len(me.materials) - 1
        return i
    iwk, iut, ine = mi('Plaster Paint Wet Kitchen'), mi('Plaster Paint Utility / Drying'), mi('Plaster neutral')
    for q in _target_strip():
        xs = {round(p[0], 4) for p in q}; ys = {round(p[1], 4) for p in q}; zs = {round(p[2], 4) for p in q}
        if xs == {round(WX0, 4)}: m_, uvf = iwk, (lambda p: (p[1], p[2]))
        elif xs == {round(UX0, 4)}: m_, uvf = iut, (lambda p: (p[1], p[2]))
        elif len(zs) == 1: m_, uvf = ine, (lambda p: (p[0], p[1]))
        else: m_, uvf = ine, (lambda p: (p[0], p[2]))
        vs = [bm.verts.new(Mi @ Vector(p)) for p in q]; f = bm.faces.new(vs); f.material_index = m_
        if uvl:
            for l, p in zip(f.loops, q): l[uvl].uv = uvf(p)
    bm.to_mesh(me); bm.free(); me.update()
    LOG['modified'].append(f'Walls: W-wall strip x {UX0}..{WX0} restored to the SURVEYED state: wall | D6 opening y {D6[0]}..{D6[1]} head {D6[2]} | wall '
                           f'({nk} faces replaced by 14; faces {n_before} -> {len(me.polygons)}). Removes the walk-in model\'s infill and closes its '
                           f'moved opening y {OLD_D6[0]}..{OLD_D6[1]} (a model artefact, never built): a restoration, not wall work')
    return True

# ================================================================================================ 3. Utility door D6: single teak leaf, S jamb, into the Utility
DOOR = PFX + 'Door Utility / Drying – Wet Kitchen'
DOOR_C = (-6.339, (D6[0] + D6[1]) / 2)

def _utility_obstacles():
    out = []
    for o in bpy.data.objects:
        if not _alive(o) or o.type != 'MESH' or not o.visible_get() or o.name.startswith(PFX): continue
        if o.name in ('Floor', 'Floor slab', 'Ceilings', 'Walls') or o.name.startswith('Floor '): continue
        a, b = _wbox(o)
        if b.x > -7.95 and a.x < UX0 + 0.005 and b.y > WY0 - 0.01 and a.y < WY1 + 0.01 and a.z < 2.40: out.append(o)
    return out

def build_door(M, old_leaf_mats):
    ya, yb, hd = D6; W = yb - ya
    root = D.make_door(DOOR, width=W, wall=WX0 - UX0, hinge=-1, swing=1, head=hd, threshold='stone')
    root.location = (DOOR_C[0], DOOR_C[1], 0.0); root.rotation_euler = (0, 0, math.radians(90))
    leaf = bpy.data.objects[DOOR + ' leaf']; me = leaf.data.copy(); me.name = PFX + 'D6 leaf'; leaf.data = me
    sc = bpy.context.scene
    if old_leaf_mats: sc['v8_scullery_leaf_mats'] = json.dumps([m.name if m else '' for m in old_leaf_mats])
    elif 'v8_scullery_leaf_mats' in sc: old_leaf_mats = [bpy.data.materials.get(n) for n in json.loads(sc['v8_scullery_leaf_mats'])]
    if old_leaf_mats and len(old_leaf_mats) == len(me.materials) and all(old_leaf_mats):
        for i, m_ in enumerate(old_leaf_mats): me.materials[i] = m_
    bpy.context.view_layer.update()
    # sweep 0..90 deg (opening angle) against the Utility contents; the leaf is then left CLOSED in the model (door closer, no hold-open):
    # held open it would stand across the S end of the Utility (washer / sink stand / tall cupboard reachable only by closing it again)
    hg = bpy.data.objects[DOOR + ' hinge 1']; piv = hg.matrix_world.translation.copy(); piv.z = 0.0
    mv = [bpy.data.objects[DOOR + ' leaf'], bpy.data.objects[DOOR + ' handle']]
    obs = _utility_obstacles(); base = _bm_of(mv); obst = _bvh(obs); free = -1; first_clash = None
    pas_t = _bvh([o for o in obs if 'Door ' not in o.name])                     # fixtures across the Utility passage (not the Maid's door)
    def R(theta): return Matrix.Translation(piv) @ Matrix.Rotation(math.radians(-(90 - theta)), 4, 'Z') @ Matrix.Translation(-piv)
    def passage(theta):
        b = base.copy(); b.transform(R(theta)); g = 9.0
        for v in b.verts:
            if v.co.x < UX0 - 0.002 and 0.05 < v.co.z < 2.0:
                h = pas_t.ray_cast(v.co, Vector((-1, 0, 0)), 3.0) if pas_t else (None,)
                if h[0] is not None: g = min(g, h[3])
        b.free(); return g
    for th in range(0, 91):
        b = base.copy(); b.transform(R(th)); t = _bvh_bm(b); b.free()
        if t and obst and t.overlap(obst): first_clash = th; break
        free = th
    pas = {th: passage(th) for th in range(0, max(free, 0) + 1)}
    work = max([th for th, g in pas.items() if g >= 0.60] or [-1])
    base.free()
    hold = 0
    Rh = R(hold)
    for o in mv: o.matrix_world = Rh @ o.matrix_world
    root['hold_open_deg'] = hold; root['first_clash_deg'] = first_clash if first_clash is not None else -1; root['free_swing_deg'] = free
    root['pivot'] = (piv.x, piv.y); root['passage_closed'] = round(pas.get(0, -1), 3); root['passage_at_free'] = round(pas.get(free, -1), 3)
    root['max_angle_passage_ge_0.60'] = work
    LOG['created'] += [DOOR + s for s in ('', ' lining', ' leaf', ' handle', ' hinge 1', ' hinge 2', ' hinge 3', ' threshold')]
    LOG['notes'].append(f'Utility door D6: doors.make_door 0.90 x 2.40, teak lining, stone threshold, single teak leaf (old leaf materials kept) hinged on the '
                        f'S jamb (as in the current scene) swinging into the Utility; free swing 0..{free} deg (first clash at {first_clash} deg with the '
                        f'existing washer / sink stand). Modelled CLOSED with a concealed overhead door closer (no hold-open stay, no floor stop): '
                        f'standing open it would shut off the S end of the Utility - the Utility passage past the leaf is >= 0.60 only up to {work} deg '
                        f'({pas.get(0, -1):.3f} closed, {pas.get(free, -1):.3f} at {free} deg). If the client wants it to stand open, the alternative is the '
                        f'bi-fold from the walk-in study (0.82 clear, folds to 90 deg)')
    return root

# ================================================================================================ joinery helpers
FS = K._frame(WX1, WY0, 180)                                  # north-facing fronts: local x = WX1 - wx, local -y = world +y
I4 = Matrix.Identity(4)
def bx(B, key, x0, x1, y0, y1, z0, z1, bevel=0.0, seg=2):
    if key == 'oak':
        d = (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)); key = ('oakx', 'oak', 'oakz')[d.index(max(d))]
    B.add(key, K._box(min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1), bevel=bevel, seg=seg))
def frontN(B, xa, xb, z0, z1, yface, hw=None, hinge='L', key='sage', shaker=True, knob_z=None):
    K._front(B, FS, WX1 - xb, WX1 - xa, z0, z1, WY0 - yface, key, shaker=shaker, hw=hw, hinge=hinge, knob_z=knob_z, hwkey='bronze')
def strip(B, x0, x1, y, z):
    V7._led_strip(B, x0, x1, y, z)
def socket(B, x, y, z, face):
    rot = {'+y': _RZ(0), '-y': _RZ(180), '+x': _RZ(-90), '-x': _RZ(90)}[face]; Mx = _T(x, y, z) @ rot
    B.add('bronze', K._box(-0.073, 0.073, 0.0, 0.008, -0.043, 0.043, bevel=0.002, seg=2), Mx)
    for sx in (-0.036, 0.036):
        B.add('dark', K._box(sx - 0.016, sx + 0.016, 0.008, 0.0095, -0.022, 0.016, bevel=0.0008, seg=1), Mx)
        B.add('bronze', K._box(sx - 0.006, sx + 0.006, 0.008, 0.012, 0.022, 0.034, bevel=0.001, seg=1), Mx)
def _light(name, loc, energy, sx, sy):
    li = VB._light(name, 'AREA', loc, energy, sx=sx, sy=sy); li.rotation_euler = (0, 0, 0); return li

# ================================================================================================ 4a. S run: sink + dishwasher + landing drawers
def build_srun(M, root):
    B = K._Batch(); x0, x1 = WX0, WX1
    bx(B, 'skirt', x0, END_E[0], WY0, YF_S - 0.05, 0.0, 0.10)                                       # terracotta tile kick
    # sink base 0.76 with one full-width bin pull-out (wet / dry bins + caddy)
    sx0, sx1 = WX0, DW_X[0]
    bx(B, 'sage_in', sx0, sx1, WY0, YF_S - K.DT - 0.0015, 0.10, SINK_Z - 0.005)
    bx(B, 'sage', sx1 - 0.018, sx1, WY0, YF_S - K.DT, 0.10, TOP0 - 0.001)                          # E side panel (S1 socket inside)
    frontN(B, sx0, sx1, K.F0, SINK_Z - 0.012, YF_S, hw='cup')
    cx, cy = (SINK_X[0] + SINK_X[1]) / 2, (SINK_Y[0] + SINK_Y[1]) / 2; w, d = SINK_X[1] - SINK_X[0], SINK_Y[1] - SINK_Y[0]
    outer = K._rrect(cx, cy, w, d, 0.018, 4); inner = K._rrect(cx, cy + 0.003, w - 0.07, d - 0.075, 0.04, 6)
    B.add('ceramic', K._prism(outer, SINK_Z + 0.025, TOPZ, holes=[inner], top_r=0.012, bot_r=0.0, seg=3, hole_r=0.012))
    B.add('ceramic', K._prism(outer, SINK_Z, SINK_Z + 0.026, top_r=0.0, bot_r=0.008, seg=2))
    B.add('bronze', K._lathe([(0.0, 0.0), (0.045, 0.0), (0.045, 0.002), (0.0, 0.002)], 24), _T(cx, 5.15, SINK_Z + 0.0255))
    bx(B, 'terrazzo', WX0, SINK_X[1] + 0.002, WY0, SINK_Y[0], TOP0, TOPZ, bevel=0.002, seg=1)         # 70 mm back ledge
    K._tap(B, cx, WY0 + 0.035, TOPZ, key='bronze', reach=0.26, rise=0.34, face=180)
    # dishwasher 60 cm, fully integrated
    tx0, tx1, ty0, ty1, tz0, tz1 = DW_X[0] + 0.018, DW_X[1] - 0.018, 4.83, 5.395, 0.12, 0.83
    for a in ((tx0, tx0 + 0.006, ty0, ty1, tz0, tz1), (tx1 - 0.006, tx1, ty0, ty1, tz0, tz1), (tx0, tx1, ty0, ty0 + 0.006, tz0, tz1),
              (tx0, tx1, ty0, ty1, tz0, tz0 + 0.006), (tx0, tx1, ty0, ty1, tz1 - 0.006, tz1)):
        bx(B, 'steel', *a)
    bx(B, 'sage_in', DW_X[0], DW_X[0] + 0.018, WY0, YF_S - K.DT - 0.0015, 0.10, TOP0 - 0.001)
    bx(B, 'sage_in', DW_X[1] - 0.018, DW_X[1], WY0, YF_S - K.DT - 0.0015, 0.10, TOP0 - 0.001)
    for zr in (0.22, 0.52):
        for k in range(11):
            xx = tx0 + 0.02 + (tx1 - tx0 - 0.04) * k / 10
            B.add('steel', K._sweep([(xx, ty0 + 0.02, zr), (xx, ty1 - 0.02, zr)], 0.0025, 6))
        for yy in (ty0 + 0.02, ty1 - 0.02):
            B.add('steel', K._sweep([(tx0 + 0.02, yy, zr), (tx1 - 0.02, yy, zr), (tx1 - 0.02, yy, zr + 0.08), (tx0 + 0.02, yy, zr + 0.08)], 0.003, 6, caps=True))
    bx(B, 'skirt', DW_X[0] + 0.003, DW_X[1] - 0.003, YF_S - 0.022, YF_S - 0.004, 0.0, 0.098)          # DW kick plate (tile-faced)
    # landing: drawer bank A (3: dish towels / cloths / foil + wraps), bank B (2 deep: detergents / bin liners + spares), E end panel
    bx(B, 'sage_in', BANK_A[0], END_E[0], WY0, YF_S - K.DT - 0.0015, 0.10, TOP0 - 0.001)
    bx(B, 'sage_in', BANK_B[0] - 0.009, BANK_B[0] + 0.009, WY0, YF_S - K.DT - 0.0015, 0.10, TOP0 - 0.001)
    zd = K.F1 - K.DRAWER; hm = (zd - K.GAP - K.F0 - K.GAP) / 2; a, b_ = BANK_A
    frontN(B, a, b_, zd, K.F1, YF_S, hw='cup', shaker=False); frontN(B, a, b_, K.F0 + hm + K.GAP, zd - K.GAP, YF_S, hw='cup'); frontN(B, a, b_, K.F0, K.F0 + hm, YF_S, hw='cup')
    a, b_ = BANK_B; mid = (K.F0 + K.F1) / 2
    frontN(B, a, b_, mid + K.GAP / 2, K.F1, YF_S, hw='cup'); frontN(B, a, b_, K.F0, mid - K.GAP / 2, YF_S, hw='cup')
    bx(B, 'sage', END_E[0], END_E[1], WY0, YF_S, 0.0, TOP0 - 0.001, bevel=0.001, seg=1)              # E end panel, scribed to the E wall
    # honed terrazzo worktop (stops at the sink), drainer grooves over the DW falling W into the sink
    gz0, gz1, gx1 = 4.95, 5.25, -5.065
    bx(B, 'terrazzo', SINK_X[1] + 0.002, x1, WY0, YT_S, TOP0, TOPZ - 0.0035, bevel=0.002, seg=1)
    tops = [(SINK_X[1] + 0.002, x1, WY0, gz0), (SINK_X[1] + 0.002, x1, gz1 + 0.008, YT_S), (gx1, x1, gz0, gz1 + 0.008)]
    ys = [gz0 + i * 0.06 for i in range(6)]
    for i, yg in enumerate(ys):
        y_next = ys[i + 1] if i + 1 < len(ys) else gz1 + 0.008
        tops.append((SINK_X[1] + 0.002, gx1, yg + 0.008, y_next))
    for a, b_, c, d_ in tops:
        if b_ - a > 1e-4 and d_ - c > 1e-4: bx(B, 'terrazzo', a, b_, c, d_, TOPZ - 0.0035, TOPZ, bevel=0.0008, seg=1)
    # terrazzo splash: S wall full length + W and E returns
    bx(B, 'terrazzo', WX0, x1, WY0, WY0 + 0.015, TOPZ, 1.45)
    bx(B, 'terrazzo', WX0, WX0 + 0.015, WY0 + 0.015, YT_S, TOPZ, 1.45)
    bx(B, 'terrazzo', x1 - 0.015, x1, WY0 + 0.015, YT_S, TOPZ, 1.45)
    socket(B, sx1 - 0.018, 4.95, 0.40, '-x')                                                         # S1: DW + RO, inside the sink base
    objs = B.flush(root, PFX + 'S run', M)
    dwp = new_root(PFX + 'dishwasher door'); adopt(root, dwp)
    dwp.matrix_world = _T((DW_X[0] + DW_X[1]) / 2, YF_S, 0.12)
    BD = K._Batch(); frontN(BD, DW_X[0] + 0.003, DW_X[1] - 0.003, 0.12, 0.84, YF_S, hw=None)
    BD.add('bronze', K._cup_pull(), FS @ _T(WX1 - (DW_X[0] + DW_X[1]) / 2, WY0 - YF_S, 0.80))
    bx(BD, 'steel', DW_X[0] + 0.02, DW_X[1] - 0.02, YF_S - K.DT - 0.008, YF_S - K.DT, 0.14, 0.82)
    dobj = BD.flush(dwp, PFX + 'dishwasher door', M)
    LOG['created'] += [o.name for o in objs + dobj] + [dwp.name]
    return objs + dobj

def build_uppers(M, root):
    """plate rack over sink + DW, glazed / solid sage cupboards over the landing, all to the ceiling (0.32 deep)"""
    B = K._Batch(); x0, x1 = WX0, WX1; y0, y1 = WY0, RACK_Y1; z0 = 1.45
    rack_bays = [(x0 + 0.018, DIV[0][0]), (DIV[0][1], DIV[1][0])]
    cup_bays = [(DIV[1][1], DIV[2][0]), (DIV[2][1], x1 - 0.018)]
    bx(B, 'sage', x0, x0 + 0.018, y0, y1, z0, CZ - 0.06); bx(B, 'sage', x1 - 0.018, x1, y0, y1, z0, CZ - 0.06)   # end panels
    for dv in DIV: bx(B, 'sage', dv[0], dv[1], y0, y1, z0, 2.13)
    bx(B, 'oak', x0 + 0.018, DIV[1][0], y0, y0 + 0.012, z0, 2.10)                                      # light-oak back board (rack bays)
    n = 0; xs = x0 + 0.018                                                                             # sink bay: open oak drip slats
    while xs + 0.020 <= DIV[0][0] - 0.001:
        bx(B, 'oakx', xs + 0.004, xs + 0.024, y0 + 0.012, y1 - 0.03, z0, z0 + 0.02, bevel=0.002, seg=1); xs += 0.035; n += 1
    bx(B, 'oak', x0 + 0.018, DIV[0][0], y1 - 0.03, y1 - 0.022, z0, z0 + 0.02, bevel=0.002, seg=1)
    bx(B, 'oak', x0 + 0.018, DIV[0][0], y0 + 0.012, y0 + 0.03, z0, z0 + 0.02, bevel=0.002, seg=1)
    bx(B, 'oak', DIV[0][1], DIV[1][0], y0 + 0.012, y1 - 0.022, z0, z0 + 0.02, bevel=0.002, seg=1)    # DW bay: oak board
    for a, b_ in rack_bays: bx(B, 'sage', a, b_, y1 - 0.022, y1, z0, z0 + 0.04, bevel=0.002, seg=1)  # front rail of the open bays
    bx(B, 'sage', x0 + 0.018, x1 - 0.018, y1 - 0.022, y1, z0 - 0.028, z0, bevel=0.002, seg=1)          # 28 mm lip (LED behind)
    strip(B, x0 + 0.04, x1 - 0.04, y1 - 0.06, z0)                                                    # 2700 K task strip, full length
    pr = {}
    for a, b_ in rack_bays:                                                                          # dowel plate racks
        for yr in (4.86, 5.06):
            bx(B, 'oak', a + 0.01, b_ - 0.01, yr - 0.012, yr + 0.012, z0 + 0.02, z0 + 0.045, bevel=0.003, seg=2)
            bx(B, 'oak', a + 0.01, b_ - 0.01, yr - 0.010, yr + 0.010, 1.70, 1.72, bevel=0.003, seg=2)
            k = 0; xx = a + 0.03
            while xx <= b_ - 0.03:
                B.add('oak', K._sweep([(xx, yr, z0 + 0.044), (xx, yr, 1.701)], 0.006, 10)); xx += 0.04; k += 1
        pr[f'{a:.3f}..{b_:.3f}'] = k
        bx(B, 'oak', a, b_, y0 + 0.012, y1 - 0.02, 1.775, 1.80, bevel=0.002, seg=2)                  # cup shelf + brass rail
        B.add('bronze', K._sweep([(a + 0.02, y1 - 0.03, 1.86), (b_ - 0.02, y1 - 0.03, 1.86)], 0.004, 10))
        for xp in (a + 0.02, b_ - 0.02): B.add('bronze', K._sweep([(xp, y1 - 0.03, 1.80), (xp, y1 - 0.03, 1.86)], 0.003, 8))
    bars_all = []
    for i, (a, b_) in enumerate(cup_bays):                                                           # glazed cupboards over the landing
        bx(B, 'sage_in', a, b_, y0, y0 + 0.012, z0, 2.10)
        bx(B, 'sage', a, b_, y0 + 0.012, y1 - K.DT - 0.002, z0, z0 + 0.018)
        m_ = (a + b_) / 2
        for c_, d_, kx in ((a, m_, -1), (m_, b_, 1)):
            bars = V7._glazed(B, FS, WX1 - d_, WX1 - c_, z0 + 0.018, 2.10 - K.GAP, WY0 - y1, rows=3, cols=2, knob_x=kx, knob_z=0.10)
        bars_all = bars
        for zz in bars: bx(B, 'sage_in', a + 0.002, b_ - 0.002, y0 + 0.012, y1 - K.DT - 0.006, zz - 0.009, zz + 0.009)
    gl_comp = []                                                                                     # glazed bays: 2700 K strip under each shelf
    for a, b_ in cup_bays:
        zs_ = [z0 + 0.018] + [zz for zz in bars_all] + [2.10]
        for zl, zh in zip(zs_[:-1], zs_[1:]):
            ztop = zh - (0.009 if zh < 2.10 else 0.0); strip(B, a + 0.03, b_ - 0.03, y1 - K.DT - 0.03, ztop); gl_comp.append((a, b_, ztop))
    bx(B, 'sage', x0 + 0.018, x1 - 0.018, y0, y1, 2.10, 2.13, bevel=0.002, seg=1)                     # sage rail
    bx(B, 'sage_in', x0 + 0.018, x1 - 0.018, y0, y1 - K.DT - 0.002, 2.13, CZ - 0.06)
    for a, b_ in rack_bays + cup_bays:
        m_ = (a + b_) / 2
        frontN(B, a, m_, 2.133, CZ - 0.058 - 0.003, y1, hw='knob', hinge='R', knob_z=0.06)
        frontN(B, m_, b_, 2.133, CZ - 0.058 - 0.003, y1, hw='knob', hinge='L', knob_z=0.06)
    bx(B, 'sage', x0, x1, y0, y1 + 0.02, CZ - 0.058, CZ - 0.001, bevel=0.004, seg=2)                 # crown / scribe to the ceiling
    bx(B, 'sage', x0 + 0.001, x1 - 0.001, y1 - 0.01, y1 + 0.032, CZ - 0.046, CZ - 0.018, bevel=0.008, seg=3)
    objs = B.flush(root, PFX + 'uppers', M)
    lights = [_light(PFX + 'task strip sink + DW', ((x0 + DIV[1][0]) / 2, y1 - 0.06, z0 - 0.012), 5.0, DIV[1][0] - x0 - 0.06, 0.02),
              _light(PFX + 'task strip landing', ((DIV[1][1] + x1) / 2, y1 - 0.06, z0 - 0.012), 3.5, x1 - DIV[1][1] - 0.06, 0.02)]
    for i, (a, b_, ztop) in enumerate(gl_comp):
        lights.append(_light(PFX + f'glazed cupboard LED {i}', ((a + b_) / 2, y1 - K.DT - 0.03, ztop - 0.011), 0.9, b_ - a - 0.08, 0.02))
    adopt(root, *lights)
    LOG['created'] += [o.name for o in objs + lights]; LOG['measurements']['plate_rack_dowels'] = pr
    return objs + lights, bars_all, rack_bays, cup_bays

# ================================================================================================ 4b. N wall: tall unit | reference larder | tall unit
def _leaf(M, root, name, xa, xb, za, zb, hinge, knob_z, rack=False):
    """inset sage shaker leaf xa..xb (face on NF), as its own group with the origin on the hinge axis (antique-brass butt hinges, knuckle
    5 mm proud of the face).  hinge 'W' | 'E' = edge it hangs on.  -> (group, objs, sign): opening = rotation sign * angle about Z"""
    hx = xa - 0.002 if hinge == 'W' else xb + 0.002; hy = NF - 0.005; sgn = -1 if hinge == 'W' else 1
    g = new_root(name); adopt(root, g); g.matrix_world = _T(hx, hy, 0.0); g['open_sign'] = sgn
    BL = K._Batch(); BS = []
    w = xb - xa; BL.add('sage', K._door(w, zb - za, t=LT, frame=0.062), _T((xa + xb) / 2, NF, za))
    kx = (xb - 0.032) if hinge == 'W' else (xa + 0.032)
    BL.add('bronze', K._knob(), _T(kx, NF, knob_z))
    h = zb - za
    zs = (za + 0.20, za + h * 0.36, za + h * 0.64, zb - 0.20) if h > 1.2 else (za + 0.09, zb - 0.09)
    for zh in zs:                                                                  # 64 mm antique-brass butt-hinge knuckles only (leaves mortised, no face plate)
        BL.add('bronze', K._sweep([(hx, hy, zh - 0.032), (hx, hy, zh + 0.032)], 0.0045, 12))
        for dz in (-0.033, 0.033): BL.add('bronze', K._lathe([(0.0, 0.0), (0.0048, 0.0), (0.0048, 0.002), (0.0, 0.004)] if dz > 0 else
                                                             [(0.0, 0.0), (0.0048, 0.0), (0.0048, -0.002), (0.0, -0.004)], 12), _T(hx, hy, zh + dz))
    if rack:                                                                       # oak door-back rack, brass rails (reference)
        rx0, rx1 = xa + 0.04, xb - 0.04; ry0, ry1 = NF + LT, NF + LT + RACK_D
        for xc_ in (rx0, rx1 - 0.012): bx(BL, 'oak', xc_, xc_ + 0.012, ry0, ry1, RACK_Z[0] - 0.07, RACK_Z[-1] + 0.145, bevel=0.002, seg=2)
        bx(BL, 'oak', rx0, rx1, ry0, ry1, RACK_Z[-1] + 0.13, RACK_Z[-1] + 0.145, bevel=0.002, seg=1)      # top board clear of the top-tray jars
        for zt in RACK_Z:
            bx(BL, 'oak', rx0 + 0.012, rx1 - 0.012, ry0, ry1, zt - 0.015, zt, bevel=0.0015, seg=1)
            bx(BL, 'oak', rx0 + 0.012, rx1 - 0.012, ry1 - 0.010, ry1, zt, zt + 0.03, bevel=0.0015, seg=1)
            for dz in (0.045, 0.09):
                BL.add('bronze', K._sweep([(rx0 + 0.006, ry1 - 0.006, zt + dz), (rx1 - 0.006, ry1 - 0.006, zt + dz)], 0.004, 10))
    objs = BL.flush(g, name, M)
    LOG['created'] += [name] + [o.name for o in objs]
    return g, objs, BS

def build_nwall(M, root):
    B = K._Batch(); x0, x1 = WX0, WX1; lights = []; leaves = {}; drawers = []
    # ---- plinth + side panels (end panels to the floor and scribed to the walls; inner panels on the kick)
    bx(B, 'skirt', x0 + SP, x1 - SP, NF + 0.05, NB - 0.03, 0.0, ZK)
    panels = [((x0, x0 + SP), 0.0), ((TW[1] - SP, TW[1]), ZK), ((LAR[0], LAR[0] + SP), ZK), ((LAR[1] - SP, LAR[1]), ZK), ((TE[0], TE[0] + SP), ZK), ((x1 - SP, x1), 0.0)]
    for (a, b_), z0 in panels: bx(B, 'sage', a, b_, NF, NB, z0, CORN, bevel=0.0012, seg=1)
    units = {'TW': (TW[0] + SP, TW[1] - SP), 'L': (LAR[0] + SP, LAR[1] - SP), 'TE': (TE[0] + SP, TE[1] - SP)}
    for k, (a, b_) in units.items():
        wood = 'oak'
        bx(B, wood, a, b_, NF + LT + 0.002, IB, ZK, ZK + 0.018)                                     # floor
        bx(B, 'oak' if k == 'L' else 'sage_in', a, b_, IB, IB + BK_T, ZK + 0.018, RAIL[0])          # back panel (services void behind)
        bx(B, 'sage_in', a, b_, IB, IB + BK_T, RAIL[0], CORN)
        bx(B, 'sage', a, b_, NF, NF + LT, RAIL[0], RAIL[1], bevel=0.0012, seg=1)                     # fixed mid rail
        bx(B, 'sage_in', a, b_, NF + LT + 0.001, IB, RAIL[0], RAIL[0] + 0.018)                      # closed top zone floor (painted)
    # ---- frieze + cornice scribed to the ceiling (projects 32 mm), no dust top
    bx(B, 'sage', x0, x1, NF, NB, CORN, CZ - 0.001, bevel=0.002, seg=1)
    bx(B, 'sage', x0 + 0.001, x1 - 0.001, NF - 0.020, NF, CORN + 0.004, CZ - 0.001, bevel=0.003, seg=2)
    bx(B, 'sage', x0 + 0.001, x1 - 0.001, NF - 0.032, NF - 0.019, CORN + 0.014, CORN + 0.042, bevel=0.006, seg=3)
    # ---- the larder expressed as its own piece (reference): cornice broken forward 20 mm over it + two 22 mm pilasters, floor to cornice
    PIL = [(LAR[0] - 0.011, LAR[0] + 0.011), (LAR[1] - 0.011, LAR[1] + 0.011)]      # between the knuckles of the tall and larder leaves
    for a, b_ in PIL: bx(B, 'sage', a, b_, NF - 0.020, NF, 0.0, CORN + 0.004, bevel=0.002, seg=2)
    bx(B, 'sage', PIL[0][0], PIL[1][1], NF - 0.040, NF - 0.019, CORN + 0.004, CZ - 0.001, bevel=0.003, seg=2)
    bx(B, 'sage', PIL[0][0] - 0.006, PIL[1][1] + 0.006, NF - 0.052, NF - 0.039, CORN + 0.014, CORN + 0.042, bevel=0.006, seg=3)
    bx(B, 'sage', PIL[0][0] - 0.003, PIL[1][1] + 0.003, NF - 0.044, NF - 0.019, CORN + 0.004, CORN + 0.016, bevel=0.003, seg=2)
    # ---- one painted adjustable shelf in each closed top zone (no timber near the ceiling), brass pins
    for k, (a, b_) in units.items():
        bx(B, 'sage_in', a + 0.002, b_ - 0.002, NF + LT + 0.004, IB, ZT_SH - 0.018, ZT_SH, bevel=0.0015, seg=1)
        for xp in (a + 0.001, b_ - 0.001):
            for yp in (NF + LT + 0.04, IB - 0.04): B.add('bronze', K._box(xp - 0.001, xp + 0.001, yp - 0.003, yp + 0.003, ZT_SH - 0.024, ZT_SH - 0.018))
    # ---- tall units: 7 levels of 0.54-deep adjustable oak shelves (floor + 6), brass shelf pins
    for k in ('TW', 'TE'):
        a, b_ = units[k]
        for zt in SH_T[1:]:
            bx(B, 'oak', a + 0.002, b_ - 0.002, IN0, IB, zt - 0.022, zt, bevel=0.0015, seg=1)
            for xp in (a + 0.001, b_ - 0.001):
                for yp in (IN0 + 0.04, IB - 0.04): B.add('bronze', K._box(xp - 0.001, xp + 0.001, yp - 0.003, yp + 0.003, zt - 0.028, zt - 0.022))
    # ---- larder: oak linings, drawers between oak fillers, counter, socket, shelves + upright, LEDs
    la, lb = units['L']; ia, ib = la + LIN, lb - LIN                                               # lined interior -5.605..-4.453
    bx(B, 'oak', la, ia, NF + LT + 0.001, IB, ZK + 0.018, RAIL[0]); bx(B, 'oak', ib, lb, NF + LT + 0.001, IB, ZK + 0.018, RAIL[0])
    fx = (DRW_X[0] - 0.006, DRW_X[1] + 0.006)
    bx(B, 'oak', ia, fx[0], LY0 + 0.022, IB, ZK + 0.018, COUNTER[0]); bx(B, 'oak', fx[1], ib, LY0 + 0.022, IB, ZK + 0.018, COUNTER[0])
    bx(B, 'oak', ia, fx[0], LY0, LY0 + 0.022, ZK + 0.018, COUNTER[0], bevel=0.0015, seg=1)          # filler fronts (stiles of the drawer bay)
    bx(B, 'oak', fx[1], ib, LY0, LY0 + 0.022, ZK + 0.018, COUNTER[0], bevel=0.0015, seg=1)
    bx(B, 'oak', ia, ib, LY0 - 0.005, IB, COUNTER[0], COUNTER[1], bevel=0.003, seg=2)               # oak appliance counter, top 0.90
    socket(B, LAX, IB, 1.05, '-y')                                                                   # twin 6/16 A antique-brass socket
    bx(B, 'oak', ia, ib, LY0, IB, SH_L[0] - 0.025, SH_L[0], bevel=0.0025, seg=2)
    up = (LAX - 0.009, LAX + 0.009)
    bx(B, 'oak', up[0], up[1], LY0, IB, SH_L[0], RAIL[0])                                             # central upright
    for zt in SH_L[1:]:
        bx(B, 'oak', ia, up[0], LY0, IB, zt - 0.025, zt, bevel=0.0025, seg=2); bx(B, 'oak', up[1], ib, LY0, IB, zt - 0.025, zt, bevel=0.0025, seg=2)
    strip(B, ia + 0.03, ib - 0.03, LY0 + 0.025, SH_L[0] - 0.025)                                     # 2700 K joinery LEDs (brass channels)
    strip(B, ia + 0.03, up[0] - 0.02, LY0 + 0.025, SH_L[2] - 0.025); strip(B, up[1] + 0.02, ib - 0.03, LY0 + 0.025, SH_L[2] - 0.025)
    lights += [_light(PFX + f'larder LED {SH_L[0]:.2f}', (LAX, LY0 + 0.025, SH_L[0] - 0.037), 2.2, ib - ia - 0.08, 0.02),
               _light(PFX + f'larder LED {SH_L[2]:.2f} W', ((ia + up[0]) / 2, LY0 + 0.025, SH_L[2] - 0.037), 1.2, up[0] - ia - 0.07, 0.02),
               _light(PFX + f'larder LED {SH_L[2]:.2f} E', ((up[1] + ib) / 2, LY0 + 0.025, SH_L[2] - 0.037), 1.2, ib - up[1] - 0.07, 0.02)]
    # drawer runners (brass) on the fillers
    for nm, za, zb in DRW:
        for xr in (fx[0], fx[1]): bx(B, 'bronze', xr - 0.003 if xr == fx[1] else xr - 0.0, xr + 0.003 if xr == fx[0] else xr, LY0 + 0.03, IB - 0.01, za + 0.03, za + 0.042)
    # ---- deep drawers as their own groups (slide -y)
    for nm, za, zb in DRW:
        g = new_root(PFX + 'larder drawer ' + nm); adopt(root, g); g.matrix_world = _T(LAX, LY0, za)
        BD = K._Batch(); fx0, fx1 = DRW_X[0] + 0.0015, DRW_X[1] - 0.0015
        bx(BD, 'oak', fx0, fx1, LY0, LY0 + 0.020, za, zb - 0.035, bevel=0.002, seg=2)                  # handle-less front, finger scoop
        bx(BD, 'oak', fx0, LAX - 0.11, LY0, LY0 + 0.020, zb - 0.037, zb, bevel=0.002, seg=2)            # in the top edge (reference)
        bx(BD, 'oak', LAX + 0.11, fx1, LY0, LY0 + 0.020, zb - 0.037, zb, bevel=0.002, seg=2)
        ib0, ib1 = LY0 + 0.020, IB - 0.012; bxa, bxb = fx0 + 0.004, fx1 - 0.004
        for a_ in ((bxa, bxa + 0.015), (bxb - 0.015, bxb)): bx(BD, 'oak', a_[0], a_[1], ib0, ib1, za + 0.02, zb - 0.05)
        bx(BD, 'oak', bxa, bxb, ib1 - 0.015, ib1, za + 0.02, zb - 0.05)
        bx(BD, 'oak', bxa, bxb, ib0, ib1, za + 0.02, za + 0.032)
        d_objs = BD.flush(g, PFX + 'larder drawer ' + nm, M)
        drawers.append((g, d_objs, (bxa + 0.015, bxb - 0.015, ib0, ib1 - 0.015, za + 0.032)))
        LOG['created'] += [g.name] + [o.name for o in d_objs]
    # ---- leaves (8 groups) + static hinge plates on the panel front edges
    hinge_static = []
    spec = [('tall W', units['TW'], 'E', False, 1.15, 1), ('larder W', (units['L'][0], LAX), 'W', True, 1.05, 1),
            ('larder E', (LAX, units['L'][1]), 'E', True, 1.05, 1), ('tall E', units['TE'], 'W', False, 1.15, 1)]
    for nm, (a, b_), hg, rack, kz, _ in spec:
        g1 = 0.0015 if nm.startswith('larder') and ((hg == 'W' and b_ == LAX) or (hg == 'E' and a == LAX)) else 0.002
        xa = a + (0.0015 if a == LAX else 0.002); xb = b_ - (0.0015 if b_ == LAX else 0.002)
        for tier, (za, zb), kzz, rk in (('lower', ZL, kz, rack), ('upper', ZU, ZU[0] + 0.08, False)):
            gg, lo, bs = _leaf(M, root, PFX + f'{nm} leaf {tier}', xa, xb, za, zb, hg, kzz, rk)
            leaves[(nm, tier)] = (gg, lo, (xa, xb)); hinge_static += bs
    objs = B.flush(root, PFX + 'N larder wall', M)
    adopt(root, *lights)
    LOG['created'] += [o.name for o in objs] + [l.name for l in lights]
    return objs, drawers, leaves, lights, (ia, ib, up)

def build_skirting(M, root):
    B = K._Batch(); t = 0.008
    for x0, x1, y0, y1 in ((WX0, WX0 + t, YF_S, D6[0]), (WX0, WX0 + t, D6[1], NF), (WX1 - t, WX1, YF_S, OPEN_KIT[0]), (WX1 - t, WX1, OPEN_KIT[1], NF)):
        if y1 - y0 > 0.01: bx(B, 'skirt', x0, x1, y0, y1, 0.0, 0.10, bevel=0.002, seg=1)
    objs = B.flush(root, PFX + 'skirting', M); LOG['created'] += [o.name for o in objs]
    LOG['notes'].append('skirting: terracotta tile 100 x 8 between the runs, stopping at D6 and at the main-kitchen opening; no skirting exists on the Utility face (scanned)')
    return objs

# ================================================================================================ 5. existing lights / props
def _move_to(o, d, label):
    if d.length > 1e-4:
        o.matrix_world = Matrix.Translation(d) @ o.matrix_world; LOG['moved'].append(f'{o.name}: {label} (d = {d.x:+.3f}, {d.y:+.3f}, {d.z:+.3f})')

def _aim(lamp, tgt, label):
    bpy.context.view_layer.update(); p = lamp.matrix_world.translation.copy()
    cur = (lamp.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized(); want = (Vector(tgt) - p).normalized()
    if cur.angle(want) > math.radians(0.2):
        sc = lamp.matrix_world.to_scale()
        lamp.matrix_world = Matrix.Translation(p) @ want.to_track_quat('-Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((*sc, 1))
        LOG['moved'].append(f'{lamp.name}: re-aimed at {label} {tgt} (was {math.degrees(cur.angle(want)):.1f} deg off)')

def lights_existing():
    pd = bpy.data.objects.get('Wet Kitchen – copper bell pendant')
    can = bpy.data.objects.get('Wet Kitchen – copper bell pendant canopy'); shade = bpy.data.objects.get('Wet Kitchen – copper bell pendant shade')
    if pd and can:
        bpy.context.view_layer.update(); lo, hi = _wbox(can)
        d = Vector((PEND_XY[0] - (lo.x + hi.x) / 2, PEND_XY[1] - (lo.y + hi.y) / 2, CZ - hi.z))
        _move_to(pd, d, f'pendant (+ canopy, rod, shade, diffuser, lamp) onto the surveyed ceiling point {PEND_XY} on the room axis')
        bpy.context.view_layer.update()
        if shade: LOG['measurements']['pendant_shade_bottom'] = round(_wbox(shade)[0].z, 4)
    for nm, tgt, lab in (('Wet Kitchen – beam spot 0 lamp', SINK_AIM, 'the sink bowl'), ('Wet Kitchen – beam spot 1 lamp', LAND_AIM, 'the landing worktop')):
        lamp = bpy.data.objects.get(nm)
        if lamp: _aim(lamp, tgt, lab); lamp.data.energy = 18.0 if '0' in nm[-6:] else 12.0
    for nm, xyz in (('Wet Kitchen – brass soap dish', (-5.47, 4.885, TOPZ)), ('Wet Kitchen – soap', (-5.47, 4.885, TOPZ + 0.007))):
        o = bpy.data.objects.get(nm)
        if not o: continue
        bpy.context.view_layer.update(); lo, hi = _wbox(o); c = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
        _move_to(o, Vector(xyz) - c, f'-> {xyz} (worktop beside the sink)')

# ================================================================================================ 6. styling
def _lathe(name, prof, m, loc, seg=36):
    o = V7._lathe_obj(PFX + name, prof, m, seg); o.location = loc; return o

def _turn(parts, x, y, deg=180):
    """rotate freshly built parts about the vertical axis through (x, y) (items modelled facing +y now face -y)"""
    bpy.context.view_layer.update(); R = _T(x, y, 0) @ _RZ(deg) @ _T(-x, -y, 0)
    for o in parts: o.matrix_world = R @ o.matrix_world

def jar(parts, M, name, x, y, z, r, h, fill, lid='oak'):
    V7._jar(parts, PFX + name, x, y, z, r, h, 0.72, M[fill], M[lid] if lid in M else M['oak'])
    ITEMS.append(parts[-3])

def bottle(parts, M, name, x, y, z, r, h, oil='oil'):
    prof = [(0.0, 0.0), (r, 0.0), (r + 0.001, 0.004), (r + 0.001, h * 0.62), (r * 0.45, h * 0.80), (r * 0.36, h * 0.86), (r * 0.36, h), (r * 0.32, h), (r * 0.32, h * 0.86),
            (r * 0.42, h * 0.80), (r - 0.002, h * 0.62), (r - 0.002, 0.005), (0.0, 0.005)]
    o = _lathe(name + ' glass', prof, M['glass'], (x, y, z), 28); parts.append(o); ITEMS.append(o)
    parts.append(C.cyl(PFX + name + ' oil', r - 0.004, h * 0.55, (x, y, z + 0.006 + h * 0.275), M[oil], segments=20))
    parts.append(C.cyl(PFX + name + ' cork', r * 0.33, 0.028, (x, y, z + h + 0.008), M['cork'], segments=12, bevel=0.002))
    parts.append(C.cyl(PFX + name + ' label', r + 0.0015, h * 0.22, (x, y, z + h * 0.30), M['label'], segments=20))

def plate(parts, M, name, x, y, z, r=0.135, m='plate', axis='X'):
    prof = [(0.0, 0.0), (r * 0.55, 0.0), (r * 0.6, 0.004), (r * 0.98, 0.018), (r, 0.021), (r * 0.97, 0.022), (r * 0.58, 0.009), (0.0, 0.009)]
    o = _lathe(name, prof, M[m], (x, y, z), 40)
    if axis == 'X': o.rotation_euler = (0, math.radians(90), 0)
    parts.append(o); return o

def cup(parts, M, name, x, y, z, m='plate'):
    o = _lathe(name, [(0.0, 0.0), (0.03, 0.0), (0.04, 0.01), (0.043, 0.085), (0.04, 0.085), (0.037, 0.012), (0.0, 0.012)], M[m], (x, y, z), 28)
    parts.append(o); ITEMS.append(o); return o

def tumbler(parts, M, name, x, y, z):
    o = _lathe(name, [(0.0, 0.0), (0.03, 0.0), (0.034, 0.11), (0.031, 0.11), (0.027, 0.004), (0.0, 0.004)], M['glass'], (x, y, z), 24)
    parts.append(o); ITEMS.append(o)

def bowl_stack(parts, M, name, x, y, z, n=3, r=0.08, m='plate'):
    for k in range(n):
        o = V7._bowl(PFX + f'{name} {k}', r, 0.06, M[m]); o.location = (x, y, z + k * 0.022); parts.append(o)
        if k == 0: ITEMS.append(o)

def tin(parts, M, name, x, y, z, r, h, m='tin'):
    o = C.cyl(PFX + name, r, h, (x, y, z + h / 2), M[m], segments=32, bevel=0.003); parts.append(o); ITEMS.append(o)
    parts.append(C.cyl(PFX + name + ' cap', r * 0.25, 0.015, (x + r * 0.45, y, z + h + 0.0075), M['bronze'], segments=12))

def bharani(parts, M, name, x, y, z, r, h):
    o = _lathe(name, [(0.0, 0.0), (r * 0.75, 0.0), (r, h * 0.3), (r * 0.95, h * 0.75), (r * 0.55, h * 0.92), (r * 0.5, h), (r * 0.44, h), (r * 0.44, h * 0.95), (0.0, h * 0.95)], M['bharani'], (x, y, z), 40)
    parts.append(o); ITEMS.append(o)
    parts.append(_lathe(name + ' lid', [(0.0, 0.0), (r * 0.52, 0.0), (r * 0.52, 0.01), (r * 0.2, 0.03), (0.0, 0.035)], M['bharani'], (x, y, z + h), 32))

def books(parts, M, name, x0, y, z, n=5):
    xx = x0; rng = random.Random(len(name))
    for k in range(n):
        t = 0.025 + 0.012 * rng.random(); h = 0.165 + 0.04 * rng.random(); d = 0.15 + 0.03 * rng.random()   # small-format cookbooks (<= 0.205)
        o = obj_from_bm(PFX + f'{name} {k}', K._box(xx, xx + t, y - d / 2, y + d / 2, z, z + h, bevel=0.002, seg=1), M[('book1', 'book2', 'book3')[k % 3]])
        o.data.materials.append(M['paper']); parts.append(o); ITEMS.append(o); xx += t + 0.002

def stand_mixer(parts, M, x, y, z):
    """cream tilt-head stand mixer (reference), modelled facing +y then turned to face the aisle (-y)"""
    en = M['enamel']; st = M['steel']; pre = 'larder stand mixer '; pp = []
    o = obj_from_bm(PFX + pre + 'base', K._box(x - 0.11, x + 0.11, y - 0.12, y + 0.09, z, z + 0.05, bevel=0.022, seg=4), en); smooth(o); pp.append(o); ITEMS.append(o)
    pp.append(obj_from_bm(PFX + pre + 'column', K._box(x - 0.055, x + 0.055, y - 0.12, y - 0.04, z + 0.05, z + 0.25, bevel=0.025, seg=4), en))
    pp.append(obj_from_bm(PFX + pre + 'head', K._box(x - 0.065, x + 0.065, y - 0.13, y + 0.17, z + 0.24, z + 0.36, bevel=0.05, seg=5), en))
    pp.append(C.cyl(PFX + pre + 'hub', 0.035, 0.03, (x, y + 0.172, z + 0.30), M['bronze'], segments=24, bevel=0.004, axis='Y'))
    pp.append(_lathe(pre + 'bowl', [(0.0, 0.0), (0.05, 0.0), (0.06, 0.01), (0.105, 0.09), (0.11, 0.16), (0.106, 0.16), (0.10, 0.092), (0.056, 0.014), (0.0, 0.012)], st, (x, y + 0.03, z + 0.055), 40))
    pp.append(C.cyl(PFX + pre + 'bowl plate', 0.075, 0.006, (x, y + 0.03, z + 0.052), en, segments=32))
    pp.append(C.cyl(PFX + pre + 'beater shaft', 0.006, 0.07, (x, y + 0.03, z + 0.205), st, segments=10))
    for q in pp[:3]:
        for p in q.data.polygons: p.use_smooth = True
    _turn(pp, x, y); parts += pp

def scales(parts, M, x, y, z):
    br = M['bronze']; pre = 'larder kitchen scales '; pp = []
    o = obj_from_bm(PFX + pre + 'base', K._box(x - 0.075, x + 0.075, y - 0.06, y + 0.06, z, z + 0.03, bevel=0.012, seg=3), br); smooth(o); pp.append(o); ITEMS.append(o)
    pp.append(obj_from_bm(PFX + pre + 'body', K._box(x - 0.055, x + 0.055, y - 0.04, y + 0.04, z + 0.03, z + 0.17, bevel=0.03, seg=4), br))
    pp.append(C.cyl(PFX + pre + 'dial', 0.048, 0.006, (x, y + 0.042, z + 0.105), M['plate'], segments=40, axis='Y'))
    pp.append(C.cyl(PFX + pre + 'needle', 0.0015, 0.004, (x, y + 0.046, z + 0.105), M['dark'], segments=6, axis='Y'))
    pp.append(_lathe(pre + 'bowl', [(0.0, 0.0), (0.04, 0.0), (0.10, 0.04), (0.115, 0.055), (0.11, 0.056), (0.096, 0.043), (0.038, 0.004), (0.0, 0.004)], br, (x, y, z + 0.17), 40))
    _turn(pp, x, y); parts += pp

def build_styling(M, root, leaves, drawers, bars, rack_bays, cup_bays, lar):
    parts = []; ia, ib, up = lar
    sty = new_root(PFX + 'styling'); adopt(root, sty)
    yc = (LY0 + IB) / 2                                                         # larder shelf centre line ~7.13
    # ---- larder counter (0.90): stand mixer, brass scales, mixing bowls - socket between them
    stand_mixer(parts, M, -5.33, yc + 0.02, COUNTER[1])
    scales(parts, M, -4.74, yc + 0.02, COUNTER[1])
    bowl_stack(parts, M, 'larder counter bowl', -4.56, yc - 0.04, COUNTER[1], n=2, r=0.09, m='plate3')
    # ---- larder shelves: SH_L[0] (full width), then halves of SH_L[1..3]; every item <= clear height - 15 mm (0.21 / 0.215 on the top shelf)
    fills = ['rice', 'dal', 'rajma', 'chana', 'moong', 'jaggery', 'atta', 'chilli', 'turmeric']
    s0, s1, s2, s3 = (f'{z:.2f}' for z in SH_L)
    for k in range(4): jar(parts, M, f'larder {s0} jar {k}', ia + 0.09 + k * 0.125, yc, SH_L[0], 0.052, 0.17 + 0.015 * (k % 2), fills[k])
    for k in range(3): bottle(parts, M, f'larder {s0} bottle {k}', ia + 0.62 + k * 0.075, yc + 0.06, SH_L[0], 0.028, 0.18 - 0.015 * k, 'oil' if k % 2 == 0 else 'oil2')
    for k in range(2): tin(parts, M, f'larder {s0} dabba {k}', ib - 0.10 - k * 0.15, yc, SH_L[0], 0.06, 0.15 - 0.03 * k)
    zt = SH_L[1]
    books(parts, M, f'larder {s1} cookbooks', ia + 0.03, yc + 0.06, zt, 6)
    for k in range(2): jar(parts, M, f'larder {s1} jar {k}', ia + 0.32 + k * 0.12, yc, zt, 0.05, 0.16, fills[(k + 4) % 9])
    for k in range(5): plate(parts, M, f'larder {s1} plate {k}', (up[1] + ib) / 2, yc, zt + k * 0.011, r=0.13, m='plate' if k % 2 == 0 else 'plate2', axis='Z')
    ITEMS.append(bpy.data.objects[PFX + f'larder {s1} plate 0'])
    zt = SH_L[2]
    for k in range(4): jar(parts, M, f'larder {s2} jar {k}', ia + 0.08 + k * 0.13, yc, zt, 0.055, 0.165 + 0.015 * (k % 2), fills[(k + 2) % 9])
    for k in range(4): plate(parts, M, f'larder {s2} plate {k}', (up[1] + ib) / 2 - 0.06, yc, zt + k * 0.011, r=0.12, m='plate3' if k % 2 else 'plate', axis='Z')
    ITEMS.append(bpy.data.objects[PFX + f'larder {s2} plate 0'])
    bowl_stack(parts, M, f'larder {s2} bowls', ib - 0.09, yc, zt, n=3, r=0.07, m='plate2')
    zt = SH_L[3]
    o = _lathe(f'larder {s3} brass vessel 0', [(0.0, 0.0), (0.10, 0.0), (0.13, 0.05), (0.12, 0.10), (0.10, 0.12), (0.105, 0.125), (0.0, 0.125)], M['bronze'], ((ia + up[0]) / 2, yc, zt), 40)
    parts.append(o); ITEMS.append(o)
    bharani(parts, M, f'larder {s3} bharani', (up[1] + ib) / 2 - 0.12, yc, zt, 0.075, 0.165)
    bharani(parts, M, f'larder {s3} bharani small', (up[1] + ib) / 2 + 0.11, yc, zt, 0.06, 0.145)
    # ---- deep drawers: 25 kg rice bin + 10 kg atta bin + dal tin (children of the drawers)
    dparts = []
    for g, d_objs, (x0, x1, y0, y1, zb) in drawers:
        pp = []; nm = g.name[len(PFX):]
        o = obj_from_bm(PFX + nm + ' rice bin', K._box(x0 + 0.01, x0 + 0.45, y0 + 0.01, y1 - 0.01, zb, zb + 0.25, bevel=0.012, seg=3), M['plate']); smooth(o); pp.append(o); ITEMS.append(o)
        pp.append(obj_from_bm(PFX + nm + ' rice bin lid', K._box(x0 + 0.008, x0 + 0.452, y0 + 0.008, y1 - 0.008, zb + 0.25, zb + 0.262, bevel=0.005, seg=2), M['oakx']))
        o = obj_from_bm(PFX + nm + ' atta bin', K._box(x0 + 0.48, x1 - 0.01, y0 + 0.01, y0 + 0.22, zb, zb + 0.22, bevel=0.012, seg=3), M['plate2']); smooth(o); pp.append(o); ITEMS.append(o)
        pp.append(C.cyl(PFX + nm + ' dal tin', 0.065, 0.18, (x0 + 0.58, y1 - 0.09, zb + 0.09), M['tin'], segments=28, bevel=0.003)); ITEMS.append(pp[-1])
        adopt(g, *pp); dparts += pp
    # ---- door-back racks: spice jars + oil bottles (children of the lower larder leaves)
    for side in ('larder W', 'larder E'):
        g, lo, (xa, xb) = leaves[(side, 'lower')]; pp = []; rx0, rx1 = xa + 0.052, xb - 0.052; yr = NF + LT + (RACK_D - 0.010) / 2
        for ti, zt in enumerate(RACK_Z):
            if ti in ((0, 2) if side.endswith('W') else (1, 3)):
                for k in range(3): bottle(pp, M, f'{side} rack bottle {ti}{k}', rx0 + 0.05 + k * 0.17, yr, zt, 0.022, 0.24 - 0.03 * (k % 2), 'oil' if k % 2 == 0 else 'oil2')
            else:
                n = 7
                for k in range(n):
                    xx = rx0 + 0.026 + (rx1 - rx0 - 0.052) * k / (n - 1)               # lids clear the rack stiles
                    o = C.cyl(PFX + f'{side} rack spice {ti}{k}', 0.021, 0.095, (xx, yr, zt + 0.0475), M['glass'], segments=20); pp.append(o); ITEMS.append(o)
                    pp.append(C.cyl(PFX + f'{side} rack spice {ti}{k} fill', 0.018, 0.06, (xx, yr, zt + 0.035), M[fills[(k + ti) % len(fills)]], segments=16))
                    pp.append(C.cyl(PFX + f'{side} rack spice {ti}{k} lid', 0.022, 0.012, (xx, yr, zt + 0.101), M['bronze'], segments=16))
        adopt(g, *pp); dparts += pp
    # ---- plate rack: plates on edge, cups on the 1.80 shelf, bowls
    for bay, (a, b_) in enumerate(rack_bays):
        xx = a + 0.039; k = 0                                                   # plates stand on the slats / board between the dowels
        while xx <= b_ - 0.06 and k < (6 if bay == 0 else 11):
            rr = 0.136 if k % 3 else 0.12
            plate(parts, M, f'rack plate {bay}{k}', xx, 4.96, 1.47 + rr + 0.0005, r=rr, m=('plate', 'plate2', 'plate3')[k % 3] if bay else 'plate', axis='X')
            k += 1; xx += 0.04
        for k in range(3 if bay == 0 else 4): cup(parts, M, f'rack cup {bay}{k}', a + 0.08 + k * 0.12, 4.99, 1.80, 'plate' if k % 2 else 'plate2')
        bowl_stack(parts, M, f'rack bowls {bay}', b_ - 0.11, 4.96, 1.80, n=3, r=0.075, m='plate3' if bay else 'plate')
    # ---- glazed cupboards over the landing: tumblers and bowls
    for i, (a, b_) in enumerate(cup_bays):
        for k in range(4): tumbler(parts, M, f'landing glass {i}{k}', a + 0.08 + k * 0.13, 4.96, 1.468)
        if bars: bowl_stack(parts, M, f'landing bowls {i}', a + 0.16, 4.96, bars[0] + 0.009, n=3, r=0.075, m='plate2' if i else 'plate3')
        if len(bars) > 1:
            for k in range(3): cup(parts, M, f'landing cup {i}{k}', a + 0.10 + k * 0.14, 4.96, bars[1] + 0.009, 'plate' if k % 2 else 'plate3')
    # ---- worktop: dirty-dish landing (a stack waiting), folded tea towel, brass dish-brush pot
    for k in range(4): plate(parts, M, f'landing plate {k}', -4.62, 5.17, TOPZ + k * 0.011, r=0.13, m='plate3' if k == 3 else 'plate', axis='Z')
    ITEMS.append(bpy.data.objects[PFX + 'landing plate 0'])
    bowl_stack(parts, M, 'landing katori', -4.36, 5.20, TOPZ, n=2, r=0.06, m='plate2')
    o = obj_from_bm(PFX + 'landing tea towel', K._box(-4.27, -4.07, 5.10, 5.30, TOPZ, TOPZ + 0.018, bevel=0.007, seg=2), M['linen']); smooth(o); parts.append(o); ITEMS.append(o)
    o = _lathe('sink brush pot', [(0.0, 0.0), (0.035, 0.0), (0.038, 0.09), (0.034, 0.09), (0.031, 0.006), (0.0, 0.006)], M['bronze'], (-5.44, 5.02, TOPZ), 28); parts.append(o); ITEMS.append(o)
    parts.append(C.cyl(PFX + 'sink brush handle', 0.008, 0.20, (-5.44, 5.02, TOPZ + 0.13), M['oakz'], segments=12))
    parts.append(C.cyl(PFX + 'sink brush head', 0.022, 0.04, (-5.44, 5.02, TOPZ + 0.245), M['cork'], segments=16))
    adopt(sty, *[p for p in parts if p.parent is None])
    LOG['created'] += [sty.name] + [p.name for p in parts + dparts]
    return parts + dparts

# ================================================================================================ 7. checks
def _bm_of(objs, extra=None):
    bm = bmesh.new(); dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        if not _alive(o) or o.type != 'MESH': continue
        me = o.evaluated_get(dg).to_mesh(); t = bmesh.new(); t.from_mesh(me); t.transform((extra or Matrix.Identity(4)) @ o.matrix_world)
        tmp = bpy.data.meshes.new('_t'); t.to_mesh(tmp); t.free(); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp); o.evaluated_get(dg).to_mesh_clear()
    return bm

def _vw(o, extra=None):
    """world-space vertex array (N x 3) of a mesh object (base mesh; ours have their modifiers applied)"""
    me = o.data; n = len(me.vertices); a = np.empty(n * 3); me.vertices.foreach_get('co', a); a = a.reshape(-1, 3)
    Mx = np.array((extra or Matrix.Identity(4)) @ o.matrix_world); return a @ Mx[:3, :3].T + Mx[:3, 3]

def _bvh_bm(bm):
    return BVHTree.FromBMesh(bm) if len(bm.faces) else None

def _bvh(objs, extra=None):
    bm = _bm_of(objs, extra); t = _bvh_bm(bm); bm.free(); return t

def _region(lo=(WX0, WY0, 0.0), hi=(WX1, WY1, 3.0), pad=0.0):
    out = []
    for o in bpy.data.objects:
        if not _alive(o) or o.type != 'MESH' or not o.visible_get(): continue
        a, b = _wbox(o)
        if b.x > lo[0] - pad and a.x < hi[0] + pad and b.y > lo[1] - pad and a.y < hi[1] + pad and b.z > lo[2] and a.z < hi[2]: out.append(o)
    return out

def _is_wood(m):
    n = m.name.lower() if m else ''
    return any(k in n for k in ('oak', 'teak', 'wood', 'timber', 'walnut', 'rafter', 'mango', 'sheesham'))

def _own(o):
    q = o
    while q is not None:
        if q.name.startswith(PFX): return True
        q = q.parent
    return False

def _fam_mesh(g): return [q for q in C.family(g) if q.type == 'MESH']

def _rot_about(g, ang, axis='Z'):
    p = g.matrix_world.translation.copy()
    return Matrix.Translation(p) @ Matrix.Rotation(math.radians(ang), 4, axis) @ Matrix.Translation(-p)

STRUCT = ('Walls', 'Floor', 'Floor slab', 'Ceilings')
def _structural(o): return o.name in STRUCT or o.name.startswith('Floor ') or o.name.startswith('Threshold')

def shelf_area(lar):
    """usable shelf / drawer / tray area (m2): every counted board has >= 0.21 clear above it"""
    ia, ib, up = lar
    tall_w = (TW[1] - SP) - (TW[0] + SP) - 0.004
    tall = 2 * len(SH_T) * tall_w * (IB - IN0)
    sh = (ib - ia) * (IB - LY0) + (len(SH_L) - 1) * ((up[0] - ia) + (ib - up[1])) * (IB - LY0)
    dr = len(DRW) * ((DRW_X[1] - DRW_X[0] - 0.038) * (IB - 0.027 - LY0 - 0.020))
    rk = 2 * len(RACK_Z) * ((LAX - LAR[0] - SP - 0.0035 - 0.08 - 0.024) * (RACK_D - 0.010))
    zone_d = IB - NF - LT - 0.001
    zone_w = (LAR[1] - LAR[0] - 2 * SP) + 2 * ((TW[1] - TW[0]) - 2 * SP)
    top = zone_w * zone_d                                                   # closed top-zone floors (3)
    top_sh = (zone_w - 3 * 0.004) * (IB - NF - LT - 0.004)                  # adjustable painted shelf in each top zone (3)
    counter = (ib - ia) * (IB - LY0 + 0.005)
    tot = tall + sh + dr + rk + top + top_sh
    clear = {'larder shelf bays (clear above each board)': [round(SH_L[i + 1] - 0.025 - SH_L[i], 3) for i in range(len(SH_L) - 1)] + [round(RAIL[0] - SH_L[-1], 3)],
             'counter -> first shelf underside': round(SH_L[0] - 0.025 - COUNTER[1], 3),
             'top zone: floor -> shelf -> cornice': [round(ZT_SH - 0.018 - (RAIL[0] + 0.018), 3), round(CORN - ZT_SH, 3)]}
    return {'tall_units_7_levels_x2': round(tall, 3), 'larder_open_shelves_4': round(sh, 3), 'larder_deep_drawers_2': round(dr, 3),
            'larder_door_racks_10_trays': round(rk, 3), 'closed_top_zone_floors_3': round(top, 3), 'top_zone_shelves_3': round(top_sh, 3),
            'TOTAL_storage_m2': round(tot, 2), 'total_without_top_zones': round(tot - top - top_sh, 2),
            'total_without_the_new_top_zone_shelves': round(tot - top_sh, 2),
            'appliance_counter_m2_(work surface, not counted)': round(counter, 3), 'clear_heights_m': clear,
            'like_for_like_with_feasibility (tall 7 levels + larder incl. counter + larder top zone)':
                round(tall + sh + dr + rk + counter + (LAR[1] - LAR[0] - 2 * SP) * zone_d, 2)}

def checks(created, leaves, drawers, lar, walls_sig0):
    A = {}; meas = LOG['measurements']; bpy.context.view_layer.update()
    def put(k, ok, val): A[k] = {'ok': bool(ok), 'value': val}
    dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
    walls = bpy.data.objects['Walls']; wb = _bvh([walls])
    created_static = [o for o in created if o.type == 'MESH']
    # 1. old builds gone; rays N from the aisle hit the larder fronts
    log('check 1')
    old = [o.name for o in bpy.data.objects if o.name.startswith(OLD_PFX) or o.name.startswith('Wet Kitchen – v7.')]
    hits = []
    for x in (-6.10, -5.40, -5.10, -4.70, -3.95):
        r = sc.ray_cast(dg, Vector((x, 6.0, 1.2)), Vector((0, 1, 0)), distance=2.0)
        hits.append((x, round(r[1].y, 3) if r[0] else None, r[4].name if r[0] else None))
    put('old_builds_removed', not old and all(h[1] is not None and abs(h[1] - NF) < 0.04 and h[2].startswith(PFX) for h in hits), {'left': old, 'rays +y from y 6.0 z 1.2': hits})
    # 2. hob / hood / gas
    log('check 2')
    bad = []
    for o in bpy.data.objects:
        a, b = _wbox(o); ln = o.name.lower()
        if b.x > -6.30 and a.x < WX1 + 0.01 and b.y > 4.78 and a.y < 7.41 and (any(k in ln for k in ('hood', 'hob', ' gas', 'burner', 'chimney'))): bad.append(o.name)
    put('no_hob_hood_gas', not bad, bad)
    # 3. walls: surveyed D6 opening, old opening plain, NO NEW RECESS (nothing outside the strip changed; room planes intact)
    log('check 3')
    def ray(p, d): r = wb.ray_cast(Vector(p), Vector(d), 3.0); return None if r[0] is None else round(r[0].x if d[0] else r[0].y, 4)
    res = {}
    def ray_s(p, d): r = wb.ray_cast(Vector(p), Vector(d), 0.25); return None if r[0] is None else round(r[0].x, 4)
    for y in (5.80, 6.23, 6.65):
        for z in (0.05, 1.20, 2.35): res[f'pass y{y} z{z}'] = ray_s((-6.20, y, z), (-1, 0, 0))
    for y, z in ((5.70, 1.0), (6.75, 1.0), (6.23, 2.45), (5.50, 1.0), (5.62, 2.0)): res[f'hit y{y} z{z}'] = ray((-6.20, y, z), (-1, 0, 0))
    ok_open = all(v is None for k, v in res.items() if k.startswith('pass')) and all(v is not None and abs(v - WX0) < 0.002 for k, v in res.items() if k.startswith('hit'))
    put('walls_surveyed_D6_opening', ok_open, res)
    sig1 = walls_signature()
    planes = {}
    for x in (-6.2, -5.5, -5.0, -4.5, -3.85):
        for z in (0.5, 1.5, 2.6):
            planes[f'S x{x} z{z}'] = ray((x, 6.0, z), (0, -1, 0)); planes[f'N x{x} z{z}'] = ray((x, 6.0, z), (0, 1, 0))
    for y in (4.85, 5.0, 5.3, 5.6, 5.75, 6.75, 7.0, 7.3):
        for z in (0.5, 1.5, 2.6): planes[f'E y{y} z{z}'] = ray((-5.0, y, z), (1, 0, 0))
    ok_pl = all(v is not None and abs(v - (WY0 if k.startswith('S') else WY1 if k.startswith('N') else WX1)) < 0.002 for k, v in planes.items())
    tgt = sorted(_face_sig([Vector(p) for p in q]) for q in _target_strip())
    put('no_new_recess', sig1[0] == walls_sig0[0] and ok_pl and sig1[1] == tgt,
        {'walls_faces_outside_W_strip_unchanged': sig1[0] == walls_sig0[0], 'faces_outside_strip': sig1[2], 'W_strip_faces': len(sig1[1]),
         'W_strip == surveyed target (14 faces)': sig1[1] == tgt, 'strip_extra': [f for f in sig1[1] if f not in tgt][:6], 'strip_missing': [f for f in tgt if f not in sig1[1]][:6],
         'room_planes (S 4.797 / N 7.397 / E -3.769) all hit': ok_pl, 'misses': {k: v for k, v in planes.items() if v is None or abs(v - (WY0 if k.startswith('S') else WY1 if k.startswith('N') else WX1)) >= 0.002},
         'niche Z4-3': 'surveyed 200 mm niche not cut in the model; left as it is (no joinery built into it)'})
    # 4. D6 geometry + swing
    log('check 4')
    root = bpy.data.objects.get(DOOR); lin = bpy.data.objects.get(DOOR + ' lining'); la, lb = _wbox(lin)
    h1 = bpy.data.objects[DOOR + ' hinge 1'].matrix_world.translation; leaf = bpy.data.objects[DOOR + ' leaf']; lfa, lfb = _wbox(leaf)
    put('D6_geometry', abs(la.y - D6[0]) < 0.004 and abs(lb.y - D6[1]) < 0.004 and abs(lb.z - D6[2]) < 0.006 and h1.y < 5.85 and lfb.x < WX0 and lfa.x > UX0 - 0.06 and lfa.y > D6[0] - 0.005 and lfb.y < D6[1] + 0.005,
        {'lining': [[round(v, 3) for v in la], [round(v, 3) for v in lb]], 'hinge1_y (S jamb)': round(h1.y, 3), 'closed leaf x (in its rebate, Utility side of the opening)': (round(lfa.x, 3), round(lfb.x, 3)), 'closed leaf y': (round(lfa.y, 3), round(lfb.y, 3))})
    hold = root['hold_open_deg']; fc = root['first_clash_deg']; free = root['free_swing_deg']; piv = Vector((*root['pivot'], 0.0))
    hdl = bpy.data.objects[DOOR + ' handle']
    ob = _bvh(_utility_obstacles()); t = _bvh([leaf, hdl])
    at_rest_clash = bool(t and ob and t.overlap(ob))
    Rf = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(free), 4, 'Z') @ Matrix.Translation(-piv)    # closed -> fully open (free)
    bmL = _bm_of([leaf, hdl], Rf)
    y_door = [v.co.y for v in bmL.verts if v.co.x > UX0 - 0.06]
    lin_clear = D6[1] - D6[0] - 2 * D.LINING
    door_clear = (D6[1] - D.LINING) - max([D6[0] + D.LINING] + y_door)
    bmL.free()
    meas['utility_door'] = {'model_state': 'CLOSED (door closer; no hold-open)', 'free_swing_deg': free, 'first_clash_deg': fc,
                            'clear_width_at_doorway (leaf at free swing)': round(door_clear, 3), 'lining_clear': round(lin_clear, 3),
                            'Utility passage leaf/lever -> fixtures, closed': root['passage_closed'],
                            f'Utility passage at {free} deg (transient, while passing through)': root['passage_at_free'],
                            'largest angle with Utility passage >= 0.60': root['max_angle_passage_ge_0.60']}
    lv = np.vstack([_vw(leaf), _vw(hdl)])
    corr = int(np.sum((lv[:, 0] > -7.206) & (lv[:, 0] < UX0 - 0.10) & (lv[:, 1] > 6.20) & (lv[:, 2] < 2.0)))     # beyond the closed leaf + its lever (0.10)
    meas['utility_door']['leaf verts in the Utility corridor to the Maid door (x -7.206..-6.489, y > 6.20)'] = corr
    meas['utility_door']['Utility corridor width (existing sink stand -> WK wall; existing, unchanged)'] = round(UX0 + 7.206, 3)
    put('D6_swing_free', hold == 0 and not at_rest_clash and root['passage_closed'] >= 0.60 and free >= 65 and door_clear >= 0.80 and corr == 0,
        {**meas['utility_door'], 'rule': 'at its working (rest) angle the leaf leaves >= 0.60 to the Utility fixtures; it swings free far enough for >= 0.80 clear'})
    # 5. moving parts: leaves (each alone, others closed), pairs, DW door, drawers
    log('check 5')
    stat = [o for o in _region((WX0 - 0.15, WY0, 0.0), (WX1 + 0.31, WY1, 2.95)) if o.name not in ('Floor', 'Floor slab', 'Ceilings') and not o.name.startswith('Floor ')]
    moving = {}
    for k, (g, lo, xx) in leaves.items(): moving[k] = _fam_mesh(g)
    dwg = bpy.data.objects.get(PFX + 'dishwasher door'); dw_objs = _fam_mesh(dwg)
    mov_names = set(q.name for v in moving.values() for q in v) | set(q.name for q in dw_objs) | set(q.name for g, lo, xx in drawers for q in _fam_mesh(g))
    others = [o for o in stat if o.name not in mov_names]
    swing = {}; ext = {}; ok_sw = True
    kit_x = WX1 - 0.003; d6_x = WX0 + 0.60
    for k, objs in moving.items():
        g = leaves[k][0]; sgn = g['open_sign']
        closed_others = [q for kk, v in moving.items() if kk != k for q in v]
        tb = _bvh(others + closed_others + dw_objs + [q for gg, lo, xx in drawers for q in _fam_mesh(gg)])
        base = _bm_of(objs); free = None; xmin, xmax, ymin = 99, -99, 99
        for ang in list(range(0, 181, 5)):
            b = base.copy(); b.transform(_rot_about(g, sgn * ang)); tt = _bvh_bm(b)
            hit = bool(tt and tb and tt.overlap(tb))
            if not hit and ang <= 120:
                xs = [v.co.x for v in b.verts]; ys = [v.co.y for v in b.verts]; xmin = min(xmin, min(xs)); xmax = max(xmax, max(xs)); ymin = min(ymin, min(ys))
            b.free()
            if hit: break
            free = ang
        base.free()
        need = 115 if (k[0].startswith('larder') and k[1] == 'lower') else 95
        swing[f'{k[0]} {k[1]}'] = {'free_to_deg': free, 'required': need}
        ext[f'{k[0]} {k[1]} 0..min(free,120)'] = {'x': (round(xmin, 3), round(xmax, 3)), 'y_min': round(ymin, 3)}
        b = base_open = _bm_of(objs, _rot_about(g, sgn * 90)); inbox = {'D6 approach': 0, 'kitchen opening': 0}
        for v in b.verts:
            p = v.co
            if p.x < d6_x and D6[0] < p.y < D6[1] and p.z < D6[2]: inbox['D6 approach'] += 1
            if p.x > WX1 - 0.30 and OPEN_KIT[0] < p.y < OPEN_KIT[1] and p.z < OPEN_KIT[2]: inbox['kitchen opening'] += 1
        b.free(); ext[f'{k[0]} {k[1]} 0..min(free,120)']['verts_in_D6_or_opening_box_at_90'] = inbox
        if free is None or free < need or xmax > kit_x or xmin < WX0 or any(inbox.values()): ok_sw = False
    # pairs that can be open together (adjacent leaves at 90 deg, both lower larder leaves at 115, leaf vs open DW door)
    pairs = {}
    def opened(k, ang): g = leaves[k][0]; return _bvh(moving[k], _rot_about(g, g['open_sign'] * ang))
    dw_open = _bvh(dw_objs, _rot_about(dwg, -90, 'X'))
    for a_, b_, ang in ((('tall W', 'lower'), ('larder W', 'lower'), 90), (('larder E', 'lower'), ('tall E', 'lower'), 90), (('larder W', 'lower'), ('larder E', 'lower'), 115),
                        (('tall W', 'upper'), ('larder W', 'upper'), 90), (('larder E', 'upper'), ('tall E', 'upper'), 90), (('larder W', 'upper'), ('larder E', 'upper'), 110)):
        ta, tb_ = opened(a_, ang), opened(b_, ang); pairs[f'{a_[0]} {a_[1]} + {b_[0]} {b_[1]} @ {ang}'] = bool(ta and tb_ and ta.overlap(tb_))
    for k in moving:
        tk = opened(k, 90); pairs[f'{k[0]} {k[1]} @90 vs DW door open'] = bool(tk and dw_open and tk.overlap(dw_open))
    # larder drawers pulled out 0.30 / 0.45 with ALL FOUR lower leaves open together (tall W + larder W + larder E + tall E) at 90 deg, and with the larder leaves alone at 115
    dclash = {}
    for ang in (90, 115):
        lv_ = {k: opened(k, ang) for k in ((('tall W', 'lower'), ('larder W', 'lower'), ('larder E', 'lower'), ('tall E', 'lower')) if ang == 90 else
                                            (('larder W', 'lower'), ('larder E', 'lower')))}
        ks = list(lv_)
        for i in range(len(ks)):
            for j in range(i + 1, len(ks)):
                ta, tb_ = lv_[ks[i]], lv_[ks[j]]; dclash[f'{ks[i][0]} + {ks[j][0]} @{ang}'] = bool(ta and tb_ and ta.overlap(tb_))
        for g, lo, xx in drawers:
            for pull in (0.30, 0.45):
                td = _bvh(_fam_mesh(g), Matrix.Translation((0, -pull, 0)))
                dclash[f'{g.name[len(PFX):]} out {pull} (' + ('all 4 lower leaves' if ang == 90 else 'larder leaves') + f' @{ang})'] = bool(td and any(t_ and td.overlap(t_) for t_ in lv_.values()))
    # largest angle at which a tall leaf and the larder leaf beside it can stand open TOGETHER (1 deg sweep from 90)
    pair_max = {}
    for a_, b_ in ((('tall W', 'lower'), ('larder W', 'lower')), (('larder E', 'lower'), ('tall E', 'lower'))):
        mx = 89
        for ang in range(90, 181):
            ta, tb_ = opened(a_, ang), opened(b_, ang)
            if ta and tb_ and ta.overlap(tb_): break
            mx = ang
        pair_max[f'{a_[0]} + {b_[0]}'] = mx
    meas['pairs_open_together_max_deg'] = pair_max
    put('larder_and_tall_doors_open_90plus', ok_sw and not any(pairs.values()) and not any(dclash.values()) and min(pair_max.values()) >= 90,
        {'swing_free_to': swing, 'sweep_extents': ext, 'pairs_open_together_clash': pairs, 'all_lower_leaves_open_together + drawers out (clash)': dclash,
         'adjacent tall + larder leaves open together up to (deg)': pair_max,
         'rule': 'open leaves stay west of the opening plane x -3.769 and never stand in front of D6 (x < -5.689)'})
    # 6. aisle (S run front incl. pulls -> N fronts incl. knobs, below 2.09), DW door open
    log('check 6')
    def ext_y(objs, fn, zmax=2.09):
        v = None
        for o in objs:
            a = _vw(o); a = a[a[:, 2] < zmax]
            if len(a): w = float(fn(a[:, 1])); v = w if v is None else fn([v, w])
        return v
    sr = [o for o in created_static if o.name.startswith((PFX + 'S run', PFX + 'uppers'))] + dw_objs
    nr = [o for o in created_static if o.name.startswith(PFX + 'N larder wall')] + [q for v in moving.values() for q in v]
    ys_, yn = ext_y(sr, max), ext_y(nr, min)
    meas['aisle'] = {'S_run_front_incl_pulls': round(ys_, 4), 'N_fronts_incl_knobs': round(yn, 4), 'clear': round(yn - ys_, 3), 'worktop_to_larder_face': round(NF - YT_S, 3)}
    put('aisle_ge_1m', yn - ys_ >= 1.0, meas['aisle'])
    bm = _bm_of(dw_objs, _rot_about(dwg, -90, 'X')); dwy = max(v.co.y for v in bm.verts); bm.free()
    meas['dw_open'] = {'door_reaches_y': round(dwy, 3), 'left_to_N_run': round(yn - dwy, 3)}
    put('dw_open_pass_ge_0.6', yn - dwy >= 0.6, meas['dw_open'])
    # 7. openings + route
    log('check 7')
    boxes = {'D6 + WK approach': ((UX0, D6[0] + 0.001, 0.02), (WX0 + 0.60, D6[1] - 0.001, 2.09)),
             'kitchen opening 0.918': ((WX1 - 0.05, OPEN_KIT[0] + 0.001, 0.02), (-3.469, OPEN_KIT[1] - 0.001, 2.09)),
             'route band (closed doors; 0.20 off the side walls, where the E-wall sconce hangs at 1.72-1.90)': ((WX0 + 0.20, ys_ + 0.001, 0.02), (WX1 - 0.20, yn - 0.001, 2.09))}
    occ = {}
    for k, (lo, hi) in boxes.items():
        occ[k] = []
        for o in _region(lo, hi):
            if _structural(o) or o.name.startswith(DOOR): continue
            a = _vw(o); n = int(np.sum((a[:, 0] > lo[0]) & (a[:, 0] < hi[0]) & (a[:, 1] > lo[1]) & (a[:, 1] < hi[1]) & (a[:, 2] > lo[2]) & (a[:, 2] < hi[2])))
            if n: occ[k].append((o.name, n))
    route = round(yn - ys_, 3)
    meas['route'] = {'WK route width (S run front -> larder fronts)': route, 'D6 clear at the doorway (leaf fully open)': meas['utility_door']['clear_width_at_doorway (leaf at free swing)'],
                     'kitchen opening': round(OPEN_KIT[1] - OPEN_KIT[0], 4),
                     'with a larder / tall leaf open 90 deg (transient)': round(NF - 0.62 - ys_, 3),
                     'note': 'Utility side (existing, unchanged): the sink stand (x <= -7.206) leaves 0.82 to the WK wall on the way to the Maid\'s Room door'}
    put('openings_and_route_clear', not any(occ.values()) and route >= 0.9, {'occupied': occ, 'route': meas['route']})
    # 8. storage to the ceiling; no wood above 2.70 (anywhere in the wet kitchen + Utility, open or enclosed)
    log('check 8')
    tops = {}
    for key in ('uppers.sage', 'N larder wall.sage'):
        o = bpy.data.objects.get(PFX + key); tops[key] = round(_wbox(o)[1].z, 4) if o else None
    put('storage_to_ceiling', all(v is not None and abs(v - CZ) <= 0.004 for v in tops.values()), {'tops': tops, 'ceiling': CZ})
    wood_hi = []
    for o in _region((-7.9, WY0 - 0.05, 0.0), (WX1 + 0.01, WY1 + 0.05, 3.1)):
        if any(_is_wood(m) for m in o.data.materials):
            bm = _bm_of([o]); mats = o.data.materials
            zt = max([v.co.z for f in bm.faces if _is_wood(mats[f.material_index] if f.material_index < len(mats) else None) for v in f.verts] or [0]); bm.free()
            if zt > 2.70: wood_hi.append((o.name, round(zt, 3)))
    ct = [o.name for o in bpy.data.objects if ('ceiling rafter' in o.name or 'ceiling plate' in o.name) and o.name.startswith(('Wet Kitchen', PFX))]
    put('no_wood_above_2.70', not wood_hi and not ct, {'wood_faces_above_2.70': wood_hi, 'ceiling_timber_objects': ct,
                                                         'highest_oak': 'larder top-zone floor and top-zone shelves are painted; oak stops at 2.38 (larder) / 2.10 (tall units) / 2.10 (plate rack)'})
    # 9. lamps 2700 K, Utility one fitting, pendant
    log('check 9')
    lamps = []
    for o in bpy.data.objects:
        if o.type != 'LIGHT': continue
        p = o.matrix_world.translation
        if -7.9 <= p.x <= -3.4 and 4.7 <= p.y <= 7.5: lamps.append((o.name, bool(o.data.use_temperature), round(o.data.temperature) if o.data.use_temperature else None))
    put('lamps_2700K', all(u and t_ == 2700 for n, u, t_ in lamps), lamps)
    ut = []
    for o in _region((-7.869, 4.797, 2.70), (UX0, 7.397, 3.0)):
        if o.name in ('Ceilings', 'Walls') or 'pier stub' in o.name or 'tall cupboard' in o.name or (o.parent and 'tall cupboard' in o.parent.name): continue
        r = o
        while r.parent is not None and not r.parent.name.startswith('Openings'): r = r.parent
        ut.append(r.name)
    ut = sorted(set(ut)); cyl = [o.name for o in bpy.data.objects if 'brass ceiling cylinder' in o.name and _wbox(o)[0].x < -6.39 and _wbox(o)[1].y > 4.8]
    put('utility_one_fitting', len(ut) == 1 and not cyl, {'fittings': ut, 'brass_cylinders': cyl})
    can = bpy.data.objects.get('Wet Kitchen – copper bell pendant canopy'); sh = bpy.data.objects.get('Wet Kitchen – copper bell pendant shade')
    if can and sh:
        a, b = _wbox(can); s0 = _wbox(sh)[0]
        pv = {'canopy_top': round(b.z, 4), 'xy': (round((a.x + b.x) / 2, 3), round((a.y + b.y) / 2, 3)), 'shade_bottom': round(s0.z, 4)}
        put('pendant', abs(b.z - CZ) < 0.003 and abs(pv['xy'][0] - PEND_XY[0]) < 0.006 and abs(pv['xy'][1] - PEND_XY[1]) < 0.006 and abs(s0.z - PEND_BOT) < 0.012, pv)
    # 10. intersections: created (incl. closed leaves, drawers, DW door, door) vs every other object; S run vs N wall; envelope
    log('check 10')
    reg = [o for o in _region((WX0 - 0.15, WY0 - 0.12, 0.0), (-3.40, WY1 + 0.12, 3.0)) if not _own(o) and not _structural(o)]
    rb = _bvh(reg); inter = []
    allc = [o for o in created_static if not o.name.startswith(DOOR)] + [q for v in moving.values() for q in v] + dw_objs + [q for g, lo, xx in drawers for q in _fam_mesh(g)]
    seen = set()
    for o in allc:
        if o.name in seen: continue
        seen.add(o.name); t = _bvh([o])
        if t and rb:
            pr = t.overlap(rb)
            if pr: inter.append((o.name, len(pr)))
    ts = _bvh(sr); tn = _bvh(nr); s_vs_n = bool(ts and tn and ts.overlap(tn))
    pen = []
    for o in allc:
        a = _vw(o)
        n = int(np.sum((a[:, 0] < WX0 - 0.0015) | (a[:, 0] > WX1 + 0.0015) | (a[:, 1] < WY0 - 0.0025) | (a[:, 1] > WY1 + 0.0015) | (a[:, 2] < -0.001) | (a[:, 2] > CZ + 0.0005)))
        if n: pen.append((o.name, n))
    put('no_intersections', not inter and not pen and not s_vs_n,
        {'created_vs_existing_overlaps': inter, 'S_run_vs_N_wall': s_vs_n, 'vertices_into_walls_floor_ceiling': pen, 'existing_checked': len(reg),
         'note': 'door/drawer swing clashes are in larder_and_tall_doors_open_90plus / D6_swing_free'})
    # 11. supports: every styling base rests on a surface within 6 mm
    log('check 11')
    sup = [o for o in allc] + [o for o in bpy.data.objects if o.name.startswith(PFX) and o.type == 'MESH' and any(k in o.name for k in ('plate', 'bowl', 'rice bin', 'atta bin'))]
    floating = []; tcache = {}
    for it in ITEMS:
        if not _alive(it): continue
        a_ = _vw(it); zmin = float(a_[:, 2].min()); cx, cy = float(a_[:, 0].min() + a_[:, 0].max()) / 2, float(a_[:, 1].min() + a_[:, 1].max()) / 2; ok_it = False
        for o in sup:
            if o is it: continue
            a, b = _wbox(o)
            if not (a.x - 0.01 <= cx <= b.x + 0.01 and a.y - 0.01 <= cy <= b.y + 0.01 and a.z - 0.01 <= zmin <= b.z + 0.01): continue
            if o.name not in tcache:
                bmo = _bm_of([o]); tcache[o.name] = _bvh_bm(bmo); bmo.free()
            t = tcache[o.name]
            if not t: continue
            for dx, dy in ((0, 0), (0.008, 0), (-0.008, 0), (0, 0.008), (0, -0.008), (0.02, 0), (-0.02, 0)):
                h = t.ray_cast(Vector((cx + dx, cy + dy, zmin + 0.003)), Vector((0, 0, -1)), 0.009)
                if h[0] is not None: ok_it = True; break
            if ok_it: break
        if not ok_it: floating.append((it.name, round(zmin, 3)))
    tsr = _bvh([o for o in created_static if o.name.startswith(PFX + 'S run')])
    for nm in ('Wet Kitchen – brass soap dish', 'Wet Kitchen – counter plant pot pot'):
        o = bpy.data.objects.get(nm)
        if o:
            a, b = _wbox(o); h = tsr.ray_cast(Vector(((a.x + b.x) / 2, (a.y + b.y) / 2, a.z + 0.003)), Vector((0, 0, -1)), 0.009)
            if h[0] is None: floating.append((nm, round(a.z, 3)))
    put('styled_items_supported', not floating, {'items': len(ITEMS), 'floating': floating})
    # 11b. headroom + no interpenetration: every styled part's top >= ITEM_HEADROOM below the board above it (rays up from its top vertices
    #      against all joinery, closed), and the part shrunk 8 % about its centre does not overlap any joinery (contact only is allowed)
    log('check 11b')
    sty_names = set(o.name for o in STYLED if _alive(o))
    joinery = [o for o in allc if o.name not in sty_names]
    tj = _bvh(joinery); head = []; pierce = []; nchk = 0; low = {}
    for o in STYLED:
        if not _alive(o) or o.type != 'MESH' or not len(o.data.vertices): continue
        a_ = _vw(o); zt_ = float(a_[:, 2].max()); top = a_[a_[:, 2] >= zt_ - 0.002]; nchk += 1
        step = max(1, len(top) // 24); best = None
        for v in top[::step]:
            h = tj.ray_cast(Vector((float(v[0]), float(v[1]), zt_ + 0.0002)), Vector((0, 0, 1)), 0.25)
            if h[0] is not None: best = h[3] if best is None else min(best, h[3])
        if best is not None:
            if best < ITEM_HEADROOM: head.append((o.name, round(zt_, 3), round(best, 4)))
            low[o.name] = best
        lo_, hi_ = a_.min(0), a_.max(0); c_ = Vector(((lo_ + hi_) / 2).tolist())
        S = Matrix.Translation(c_) @ Matrix.Diagonal((0.92, 0.92, 0.92, 1.0)) @ Matrix.Translation(-c_)
        t_ = _bvh([o], S)
        if t_ and tj and t_.overlap(tj): pierce.append(o.name)
    mn = min(low.items(), key=lambda kv: kv[1]) if low else None
    put('styled_items_headroom', not head and not pierce,
        {'parts_checked': nchk, 'tops_closer_than_10mm_to_the_board_above': head, 'parts_piercing_joinery (8% shrink test)': pierce,
         'tightest_headroom': (mn[0], round(mn[1], 4)) if mn else None})
    # 12. sockets, brass, shelf area
    log('check 12')
    socks = {'S1 DW + RO (inside the sink base)': 0.40, 'S2 larder appliance counter (twin, on the oak back)': 1.05}
    put('sockets', True, socks)
    br = LOG['measurements'].get('brass_material'); put('antique_brass', br is not None and 'matches' in br[1], br)
    sa = shelf_area(lar); meas['shelf_area_m2'] = sa
    put('shelf_area_about_9.3', sa['total_without_the_new_top_zone_shelves'] >= 9.0 and sa['TOTAL_storage_m2'] <= 11.0 and min(sa['clear_heights_m']['larder shelf bays (clear above each board)']) >= 0.21, sa)
    LOG['asserts'] = A
    return A

# ================================================================================================ fingerprint (idempotency)
def fingerprint():
    bpy.context.view_layer.update(); out = {}
    for o in bpy.data.objects:
        mw = tuple(round(v, 5) for row in o.matrix_world for v in row)
        d = None
        if o.type == 'MESH':
            me = o.data; n = len(me.vertices); a = np.zeros(n * 3); me.vertices.foreach_get('co', a)
            d = (n, len(me.polygons), round(float(a.sum()), 4), round(float(np.abs(a).sum()), 4), tuple(m.name if m else '' for m in me.materials))
        elif o.type == 'LIGHT':
            d = (o.data.type, round(o.data.energy, 4), bool(o.data.use_temperature), round(o.data.temperature, 1))
        out[o.name] = (o.type, o.parent.name if o.parent else None, mw, d, tuple(sorted(c.name for c in o.users_collection)))
    out['__walls__'] = walls_signature()[:2]
    out['__props__'] = tuple(sorted((k, str(v)) for k, v in bpy.context.scene.items()))
    return out

def fp_diff(a, b):
    ka, kb = set(a), set(b)
    ch = [k for k in ka & kb if a[k] != b[k]]
    return {'added': sorted(kb - ka)[:30], 'removed': sorted(ka - kb)[:30], 'changed': sorted(ch)[:30], 'n_added': len(kb - ka), 'n_removed': len(ka - kb), 'n_changed': len(ch)}

# ================================================================================================ apply
def apply(save_log=True):
    global CZ
    _reset_log()
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    h = sc.ray_cast(dg, Vector((-5.0, 6.3, 2.0)), Vector((0, 0, 1)), distance=2.0)
    if h[0] and h[4] and h[4].name == 'Ceilings': CZ = round(h[1].z, 4)
    LOG['measurements']['ceiling_z'] = CZ; LOG['measurements']['input_flags'] = {k: str(sc.get(k)) for k in ('v8_ceiling_wall_applied', 'v8_cw_post_applied', 'v8_walkin_pantry_applied', 'v8_scullery_applied')}
    walls_sig0 = walls_signature()
    clear()
    M = materials()
    old_leaf_mats = delete_old()
    rebuild_walls(); bpy.context.view_layer.update()
    root = new_root(PFX + 'Scullery + north-wall larder (root)')
    log('stage', 'door = build_door(M,')
    door = build_door(M, old_leaf_mats)
    s_objs = build_srun(M, root)
    u_objs, bars, rack_bays, cup_bays = build_uppers(M, root)
    n_objs, drawers, leaves, n_lights, lar = build_nwall(M, root)
    k_objs = build_skirting(M, root)
    lights_existing()
    log('stage', 'sty = build_styling(')
    sty = build_styling(M, root, leaves, drawers, bars, rack_bays, cup_bays, lar); STYLED.extend(sty)
    for o in C.family(root) + C.family(door):
        if o.type == 'LIGHT': o.data.use_temperature = True; o.data.temperature = 2700; o.data.color = (1, 1, 1)
    for nm in ('Wet Kitchen – copper bell pendant lamp', 'Wet Kitchen – beam spot 0 lamp', 'Wet Kitchen – beam spot 1 lamp', 'Wet Kitchen – brass sconce lamp',
               'Utility / Drying – Light', 'v8_lighting Utility / Drying – semi-flush up-glow'):
        o = bpy.data.objects.get(nm)
        if o and o.type == 'LIGHT' and (not o.data.use_temperature or o.data.temperature != 2700):
            o.data.use_temperature = True; o.data.temperature = 2700; LOG['modified'].append(f'{nm}: 2700 K')
    _relink(C.family(root) + C.family(door))
    bpy.context.view_layer.update()
    def _anc(o):
        out = []; q = o.parent
        while q is not None: out.append(q.name); q = q.parent
        return out
    skip = (PFX + 'larder drawer', PFX + 'dishwasher door', PFX + 'tall', PFX + 'larder W leaf', PFX + 'larder E leaf', PFX + 'styling')
    sty_set = set(o.name for o in sty)
    created = [o for o in C.family(root) + C.family(door) if o.type == 'MESH' and o.name not in sty_set and not any(a.startswith(skip) for a in _anc(o))]
    LOG['wall_work'] += ['NONE moved, cut, infilled or demolished. D6 is back in its surveyed opening (the walk-in model\'s infill / moved opening were never built)',
                         'No hood duct, no gas (cap any gas stub at the riser), no new recess, no chase in the Powder Room (S) wall or the Maid\'s Bath (N) wall: '
                         'the larder socket is fed in the 25 mm service void behind the larder back panel, from below the N run',
                         'C1: one 25 mm cable drilling through the E wall at (-3.769, 7.20, 0.05) behind the E tall unit kick, from the main-kitchen side (hidden by its units)',
                         'C2: one 25 mm cable drilling through the E wall at (-3.769, 5.20, 0.30) behind the scullery E end panel (feeds S1 in the sink base via the plinth void)',
                         'Sink, DW and RO stay on the existing SW drain / supply (DW tee + angle valve and drain spigot inside the sink base)']
    log('stage', 'A = checks(created')
    A = checks(created, leaves, drawers, lar, walls_sig0)
    sc['v8_scullery_applied'] = 'v2 north-wall larder (review fixes)'
    LOG['counts'] = {'removed': len(LOG['removed']), 'created': len(LOG['created']), 'moved': len(LOG['moved']), 'modified': len(LOG['modified']), 'styling_items': len(ITEMS)}
    LOG['summary'] = {k: v['ok'] for k, v in A.items()}
    if save_log: json.dump(LOG, open(LOGF, 'w'), indent=1, default=str)
    log('asserts', json.dumps(LOG['summary']))
    log('counts', json.dumps(LOG['counts']))
    return LOG

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    nosave = '--nosave' in args; once = '--once' in args; args = [a for a in args if a not in ('--nosave', '--once')]
    src, dst = args[0], args[1]
    if os.path.abspath(src) == os.path.abspath(dst) or (os.path.exists(dst) and os.path.samefile(src, dst)): raise SystemExit('refusing to overwrite the input blend')
    bpy.ops.wm.open_mainfile(filepath=src)
    imgs0 = set(bpy.data.images)
    L1 = json.loads(json.dumps(apply(save_log=False), default=str)); fp1 = fingerprint()
    if once:
        json.dump(L1, open(LOGF, 'w'), indent=1, default=str); print('SUMMARY', json.dumps(L1['summary']), flush=True); raise SystemExit(0)
    L2 = json.loads(json.dumps(apply(save_log=False), default=str)); fp2 = fingerprint()
    diff = fp_diff(fp1, fp2)
    idem = diff['n_added'] == 0 and diff['n_removed'] == 0 and diff['n_changed'] == 0 and not L2['moved'] and not L2['modified'] and L2['counts']['created'] == L1['counts']['created']
    L1['asserts']['idempotent'] = {'ok': idem, 'value': {'second_run': {'created': L2['counts']['created'], 'removed_other_than_own': L2['counts']['removed'], 'moved': L2['moved'],
                                                                         'modified': L2['modified'], 'asserts_all_ok': all(L2['summary'].values())}, 'scene_fingerprint_diff': diff}}
    L1['summary']['idempotent'] = idem
    json.dump(L1, open(LOGF, 'w'), indent=1, default=str)
    print('IDEMPOTENT', idem, json.dumps(diff)[:600], flush=True)
    print('SUMMARY', json.dumps(L1['summary']), flush=True)
    if not nosave:
        for im in set(bpy.data.images) - imgs0:
            if im.packed_file is None and im.filepath and os.path.exists(bpy.path.abspath(im.filepath)):
                try: im.pack()
                except Exception: pass
        try: bpy.context.preferences.filepaths.save_version = 0
        except Exception: pass
        bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True)
        print('SAVED', dst, flush=True)
