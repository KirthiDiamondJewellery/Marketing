"""v8_walkin_pantry -- a U-shaped step-in pantry partitioned off the north-west corner of the wet kitchen
(design: v8/walkin_pantry/DESIGN.md).  The wet kitchen keeps its v7 south cooking run (sink, hob, hood, wall units) and its
0.918 m opening to the main kitchen.

  * v7 N-wall pantry dresser ('Wet kitchen pantry' root: dresser, jars, niche/pantry glow lights) removed.
  * 100 mm lime-plaster partition x -6.289..-4.569, y 6.347..6.447 with a soft round arch (clear 0.80, jambs 1.85, R 0.40, crown 2.25,
    30 mm rounded arrises) and a teak jaali transfer grille above it (x -5.679..-5.279, z 2.55..2.70);
    east partition x -4.669..-4.569, y 6.447..7.397; both full height.
  * pantry interior 1.62 x 0.95: open oak shelving on sage (W + E runs 0.35 deep, back run 0.30 deep), aisle 0.92;
    shelf tops 0.12 / 0.50 / 0.90 / 1.25 / 1.60 / 1.90 (E run: sage base cupboard + 0.35 terrazzo ledge 0.87..0.91, then 1.41 / 1.60 / 1.90),
    sage inset-shaker top band 2.15..ceiling with crown, brass gallery rails, brass label holders, 2700 K LED in brass channels,
    brass flush globe on the ceiling; jars with oak lids + brass labels, seagrass baskets, terracotta, brass, linen.
  * NE corner (x -4.569..-3.769, y 6.797..7.397): full-height sage tall unit (broom bay + larder pull-out).
  * Utility door moved 0.371 m south (lining y 5.473..6.307), the 'Walls' W-wall strip rebuilt around the new opening.
  * terracotta tile skirting rebuilt (new partition included); runner re-centred in the 0.91 m aisle (y 5.892).
  review round 2 (Dec 4):
  * shelves: 25 mm honey oiled-oak boards (real oak_veneer_01 scan, grain along each board, 0.55 m repeat, sat 0.85, roughness ~0.5 from the
    scan) with a separate 20 mm oak upstand lip set 3 mm back and 2.5 mm bevels; white shelf-edge label plates removed (brass labels on jars only);
    shelf LED 30 % lower.
  * wet-kitchen uppers rebuilt (v7 geometry above z 1.40 on the S wall deleted from the v7 batch meshes): identical sage wall units both sides
    (x -6.289..-5.534 and -4.524..-3.769, 1.45 to a continuous crown, two tiers of inset shaker doors, no oak niche), a sage hood that fills the
    gap between them flush (flat sides on the unit ends, front curving back to the door plane at 2.30, brass band 1.58..1.63, recessed filter),
    one-piece terrazzo splash that runs up behind the hood (no liner box, no slit).
  * two teak rafters (y 5.19..5.31 / 6.04..6.16, z 2.74..2.90, wall to wall, same section as the Kitchen rafters); the flat ceiling
    downlights replaced by antique-brass cylinder spots on the south rafter (x -5.95 / -4.12, y 5.25); copper pendant moved to the aisle
    centre (-5.029, 5.892) between the rafters; v7 niche herb pot + copper jug removed with the niche.
  * Utility door: lining clamped flush to the wall faces and finished in the wall plaster (no teak architrave), skirting stops at the jambs.
  * colour clash, indigo + saffron: hand-block dhurrie runner, block-print tea towels, enamel tins on the pantry shelves (saffron x2, indigo x1,
    plus the indigo crock); walls + partition neutralised to #f1ece2 lime white; sockets raised to z 1.20 (y 6.78 / 7.06) clear of the appliances.

Usage:  apply() on the open blend (idempotent: removes previous 'v8_walkin_pantry ' objects first; the door/wall/runner moves run once)
        python3 v8_walkin_pantry.py in.blend out.blend      (writes v8_walkin_pantry.json next to this file)
"""
import bpy, bmesh, math, os, sys, json, random
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)
import common as C
from common import mat, col, obj_from_bm, smooth, finish, new_root, adopt
import kitchen as K
import decor
import v5_baths as VB
import v7_kitchen as V7
import soft

PFX = 'v8_walkin_pantry '
COLL = 'v8_walkin_pantry'
H = 2.9
WX0, WY0, WX1, WY1 = -6.289, 4.797, -3.769, 7.397          # wet kitchen inner faces
YT = 5.437                                                  # v7 worktop front edge
PY0, PY1 = 6.347, 6.447                                     # front partition faces
PEX0, PEX1 = -4.669, -4.569                                 # east partition faces
AR0, AR1, SPR, RAD = -5.879, -5.079, 1.85, 0.40             # arch
JX0, JX1, JZ0, JZ1 = -5.679, -5.279, 2.55, 2.70             # jaali
WRX = -5.939; ERX = -5.019; BRY = 7.097                     # run front faces
TB0 = 2.15; ZC = H - 0.055                                  # top band bottom, crown underside
LV = [0.12, 0.50, 0.90, 1.25, 1.60, 1.90]                   # W + back run shelf tops
LVE = [1.41, 1.60, 1.90]                                    # E run shelf tops above the ledge
TOP0, TOPZ = 0.87, 0.91
DOOR = 'Door Utility / Drying – Wet Kitchen'; DY = -0.371; UHEAD = 2.40          # apartment-wide door head after v8_wallfix
UPARK = 45.0       # r4: leaf parked 45 deg open on the floor stop (hides the bright Utility window from 01; washer well clear)
PIVOT = [None]
UHINGE = -1        # S jamb (y 5.473): the open leaf lies along the S wall of the Utility, so the walk N to the maid's door and the washer stay clear
RUNNER = 'Wet Kitchen – cream flatweave runner'; RUNNER_Y = (YT + PY0) / 2
REMOVE = ['Wet kitchen pantry', 'Wet Kitchen – v7.skirt', 'Wet Kitchen – niche herb pot', 'Wet Kitchen – niche herb plant', 'Wet Kitchen – copper jug',
          'Wet Kitchen – downlight 0', 'Wet Kitchen – downlight 1', 'Utility door – teak casing', 'Wet Kitchen – brass towel rail',
          'Wet Kitchen – brass rail bracket 5.49', 'Wet Kitchen – brass rail bracket 5.74', 'Wet Kitchen – hanging linen towel',
          'Wet Kitchen – hanging linen towel back', 'Wet Kitchen – hanging linen towel fold',          # v7 W-wall rail: the moved door opens there
          'Wet Kitchen – niche brass vessel',                                                       # sat in the stripped v7 oak niche (would float)      # v7 brass ceiling cylinders are kept (shared helper)
          'Wet Kitchen – cream flatweave runner', 'Wet Kitchen – linen tea towel']             # v7 towel overhangs the worktop edge (floats)
PENDANT = 'Wet Kitchen – copper bell pendant'
RAFTERS = ((5.19, 5.31), (6.04, 6.16)); RFZ = 2.74                 # same section / line as 'Kitchen – rafter' and '.001'
SPOTS = ((-5.95, 5.25), (-4.12, 5.25))                              # brass cylinder spots under the south rafter
SOCK_Y, SOCK_Z = (6.78, 7.06), 1.20
WU0, WU_D = 1.60, 0.35; HB = WU0 - 0.028                            # r4: uppers lifted to 1.60 so the hood band bottom = the upper bottoms (0.66 above the hob)
HX0, HX1 = -5.534, -4.524                                           # hood = gap between the wall units (v7 hood 0.94 + 2 x 35 mm)
INDIGO, SAFFRON = '#2b3a6b', '#e39a2b'
GAP = 0.003
LOG = print
REP = {'package': 'walkin_pantry', 'removed': [], 'moved': [], 'modified': [], 'created': []}
PLACED = []                                                 # (name, x, y, z) free-standing items for the floating check

def _T(x=0, y=0, z=0): return Matrix.Translation((x, y, z))
def _RZ(d): return Matrix.Rotation(math.radians(d), 4, 'Z')
def _RX(d): return Matrix.Rotation(math.radians(d), 4, 'X')

def _coll():
    c = bpy.data.collections.get(COLL)
    if not c:
        c = bpy.data.collections.new(COLL); bpy.context.scene.collection.children.link(c)
    return c

def _kill(name):
    o = bpy.data.objects.get(name)
    if not o: LOG('v8wp: (missing)', name); return
    for q in C.family(o)[::-1]:
        REP['removed'].append(q.name); bpy.data.objects.remove(q, do_unlink=True)
    LOG('v8wp: removed', name)

# ================================================================================================ run frames
# every run: local x = u along the run, local y = 0 at the run's front face increasing towards its wall, z = world z
class Run:
    def __init__(s, key, F, u0, u1, depth, face, uopen):
        s.key, s.F, s.u0, s.u1, s.d, s.face, s.uopen = key, F, u0, u1, depth, Vector(face), uopen
    def w(s, u, v, z=0.0): return s.F @ Vector((u, v, z))
    def yaw(s): return {'W': 90, 'B': 0, 'E': -90}[s.key]

RW = Run('W', K._frame(WRX, 0, 90), PY1, WY1, 0.35, (1, 0, 0), (PY1, BRY))              # local x = world y, local y = -(x + 5.939)
RB = Run('B', K._frame(0, BRY, 0), WRX + 0.018, ERX - 0.018, 0.30, (0, -1, 0), (WRX + 0.018, ERX - 0.018))
RE = Run('E', K._frame(ERX, 0, -90), -WY1, -PY1, 0.35, (-1, 0, 0), (-BRY, -PY1))         # local x = -world y, local y = x + 5.019

# ================================================================================================ materials
def _lin(h):
    return tuple(C.col(h))

def _neutralise(m, target='#f1ece2'):
    """pull every literal colour of a plaster material (ramp stops, unlinked mix / RGB / base colours) onto the hue of `target`, keeping each
    colour's luminance relative to the brightest one (the brightest becomes `target`)"""
    if not m or not m.use_nodes: return
    t = _lin(target); Yt = 0.2126 * t[0] + 0.7152 * t[1] + 0.0722 * t[2]; slots = []
    for n in m.node_tree.nodes:
        if n.type == 'VALTORGB': slots += [(e, 'color') for e in n.color_ramp.elements]
        for s in n.inputs:
            if s.type == 'RGBA' and not s.is_linked and s.name in ('Base Color', 'A', 'B', 'Color', 'Color1', 'Color2'): slots.append((s, 'default_value'))
        if n.type == 'RGB': slots.append((n.outputs[0], 'default_value'))
    Ys = [(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]) for c in (getattr(o, a) for o, a in slots)]
    if not Ys: return
    Ym = max(Ys) or 1.0
    for (o, a), Y in zip(slots, Ys):
        k = Y / Ym; c = getattr(o, a); setattr(o, a, (t[0] * k, t[1] * k, t[2] * k, c[3]))

def _oak_mat(name, axis, tile=0.55, target='#b4936b', sat=0.85):
    """honey oiled oak from the oak_veneer_01 scan: flat projection whose image V (the grain) follows the board's long axis `axis` on every
    face, `tile` metres per image repeat, mean colour pulled to `target`, roughness ~0.4-0.6 from the scan's roughness map"""
    m = bpy.data.materials.get(name)
    if m: return m
    try: maps = K._maps('oak_veneer_01')
    except (OSError, ValueError):                                     # scan not downloaded on this machine: procedural honey oak, grain on `axis`
        return K.wood_material(name, 'wood_oak_light', [], target, tile=tile, rough_mul=0.95, rough_add=0.1, across=(axis == 'X'))
    m, nt, p = K._new(name); L = nt.links.new
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sep.inputs[0])
    along, across = (sep.outputs['X'], sep.outputs['Y']) if axis == 'X' else (sep.outputs['Y'], sep.outputs['X'])
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'; L(across, add.inputs[0]); L(sep.outputs['Z'], add.inputs[1])
    cmb = nt.nodes.new('ShaderNodeCombineXYZ'); L(add.outputs[0], cmb.inputs['X']); L(along, cmb.inputs['Y'])
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / tile, 1 / tile, 1); L(cmb.outputs[0], mp.inputs['Vector'])
    def tex(key, cs):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(maps[key], check_existing=True); t.image.colorspace_settings.name = cs
        L(mp.outputs['Vector'], t.inputs['Vector']); return t
    d = tex('Diffuse', 'sRGB'); hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = sat; L(d.outputs['Color'], hs.inputs['Color'])
    avg = K._avg_linear(maps['Diffuse']) or (0.35, 0.21, 0.10); tg = _lin(target)
    gain = [max(0.4, min(2.0, a / max(b, 1e-3))) for a, b in zip(tg, avg)]
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
    L(hs.outputs['Color'], mx.inputs[6]); mx.inputs[7].default_value = (*gain, 1); L(mx.outputs[2], p.inputs['Base Color'])
    r = tex('Rough', 'Non-Color'); ma = nt.nodes.new('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; ma.use_clamp = True
    ma.inputs[1].default_value = 0.35; ma.inputs[2].default_value = 0.30; L(r.outputs['Color'], ma.inputs[0]); L(ma.outputs[0], p.inputs['Roughness'])
    h = tex('Displacement', 'Non-Color'); K._bump(nt, p, h.outputs['Color'], 0.12, 0.0008)
    p.inputs['Coat Weight'].default_value = 0.12; p.inputs['Coat Roughness'].default_value = 0.35
    return m

def _print_mat(name, ground, ink, accent, scale=55.0):
    """hand-block print cotton: a grid of small buti (dot + ring) in `ink` on `ground`, with a narrow `accent` border stripe band"""
    m = bpy.data.materials.get(name)
    if m: return m
    m, nt, p = K._new(name); L = nt.links.new
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = scale; vo.inputs['Randomness'].default_value = 0.0; L(tc.outputs['Object'], vo.inputs['Vector'])
    def band(lo, hi):
        a = nt.nodes.new('ShaderNodeMath'); a.operation = 'GREATER_THAN'; a.inputs[1].default_value = lo; L(vo.outputs['Distance'], a.inputs[0])
        b = nt.nodes.new('ShaderNodeMath'); b.operation = 'LESS_THAN'; b.inputs[1].default_value = hi; L(vo.outputs['Distance'], b.inputs[0])
        c = nt.nodes.new('ShaderNodeMath'); c.operation = 'MULTIPLY'; L(a.outputs[0], c.inputs[0]); L(b.outputs[0], c.inputs[1]); return c.outputs[0]
    dot = band(-1.0, 0.16); ring = band(0.30, 0.37)
    mk = nt.nodes.new('ShaderNodeMath'); mk.operation = 'MAXIMUM'; L(dot, mk.inputs[0]); L(ring, mk.inputs[1])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L(mk.outputs[0], mx.inputs[0]); mx.inputs[6].default_value = (*_lin(ground), 1); mx.inputs[7].default_value = (*_lin(ink), 1)
    sz = nt.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sz.inputs[0])
    wv = nt.nodes.new('ShaderNodeMath'); wv.operation = 'PINGPONG'; wv.inputs[1].default_value = 0.06; L(sz.outputs['Z'], wv.inputs[0])
    st = nt.nodes.new('ShaderNodeMath'); st.operation = 'LESS_THAN'; st.inputs[1].default_value = 0.012; L(wv.outputs[0], st.inputs[0])
    m2 = nt.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'; L(st.outputs[0], m2.inputs[0]); L(mx.outputs[2], m2.inputs[6]); m2.inputs[7].default_value = (*_lin(accent), 1)
    L(m2.outputs[2], p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.9; p.inputs['Sheen Weight'].default_value = 0.4
    return m

def _mats():
    M = V7._mats()
    wk = bpy.data.materials.get('Plaster Paint Wet Kitchen')
    if wk and not wk.get('v8wp_neutral'): _neutralise(wk); wk['v8wp_neutral'] = 1
    M['wk_paint'] = wk or V7.m_lime()
    M['lime'] = V7.m_lime()                                            # ONE shared 'Lime plaster' (#efe9df) for the partition, its arch and the house arches
    M['oak'] = _oak_mat('v8wp oiled oak Y', 'Y'); M['oakx'] = _oak_mat('v8wp oiled oak X', 'X')
    M['teak'] = bpy.data.materials.get('Beam teak aged') or M['oak']
    M['saffron_en'] = mat('v8wp enamel saffron', SAFFRON, 0.22, Coat_Weight=0.6, Coat_Roughness=0.08)
    M['indigo_en'] = mat('v8wp enamel indigo', INDIGO, 0.22, Coat_Weight=0.6, Coat_Roughness=0.08)
    M['print_s'] = _print_mat('v8wp block print saffron', SAFFRON, INDIGO, '#f1e8d6')
    M['print_i'] = _print_mat('v8wp block print indigo', INDIGO, '#f1e8d6', SAFFRON)
    M['seagrass'] = decor._m_seagrass()
    M['terra'] = decor._m_terracotta('plain')
    M['cream'] = decor._m_ceramic('#e9e0cf'); M['white'] = decor._m_ceramic('#f1ece2'); M['indigo_glaze'] = decor._m_ceramic('#3b4f6b')
    M['enamel'] = mat('v8wp cream enamel', '#ece3cf', 0.28, Coat_Weight=0.4, Coat_Roughness=0.1)
    M['dark'] = mat('v8wp socket dark', '#1d1a17', 0.5)
    M['onion'] = C.add_bump(mat('v8wp red onion', '#7b3240', 0.42, Coat_Weight=0.3, Coat_Roughness=0.25), 120.0, 0.2, 0.001)
    M['potato'] = C.add_bump(mat('v8wp potato', '#a7814f', 0.85), 60.0, 0.5, 0.002)
    M['garlic'] = C.add_bump(mat('v8wp garlic', '#eee4d2', 0.6, Sheen_Weight=0.3), 90.0, 0.3, 0.001)
    M['oil'] = mat('v8wp mustard oil', '#c88a1a', 0.05, Transmission_Weight=0.9, IOR=1.47)
    M['cork'] = C.add_bump(mat('v8wp cork', '#b08860', 0.8), 400.0, 0.4, 0.0008)
    M['linen_c'] = mat('v8wp linen cream', '#e6dcc8', 0.92, Sheen_Weight=0.4)
    M['linen_i'] = mat('v8wp linen indigo', '#34476a', 0.9, Sheen_Weight=0.4)
    M['linen_r'] = mat('v8wp linen rust', '#a9553a', 0.9, Sheen_Weight=0.4)
    return M

# ================================================================================================ walls
def _rebuild_utility_wall():
    """move the 'Walls' opening of the Utility door 0.371 m south: delete the faces of the W-wall strip (x -6.389..-6.289) between the S and N
    walls and rebuild it as wall | new opening (y 5.473..6.307, head 2.40 = every door after v8_wallfix) | wall, keeping the per-side paint materials."""
    o = bpy.data.objects['Walls']; M = o.matrix_world; Mi = M.inverted(); me = o.data
    bm = bmesh.new(); bm.from_mesh(me); tol = 5e-4; kill = []
    uvl = bm.loops.layers.uv.active
    for f in bm.faces:
        ps = [M @ v.co for v in f.verts]
        if all(-6.389 - tol <= p.x <= -6.289 + tol and WY0 - tol <= p.y <= WY1 + tol for p in ps):
            if all(abs(p.y - WY0) < tol for p in ps) or all(abs(p.y - WY1) < tol for p in ps): continue
            kill.append(f)
    sample_uv = None
    if uvl and kill:
        f = next((f for f in kill if abs(f.normal.x) > 0.5), None)
        if f: sample_uv = [(tuple(round(c, 3) for c in (M @ l.vert.co)), tuple(round(c, 3) for c in l[uvl].uv)) for l in f.loops]
    LOG('v8wp: Walls: deleting %d faces of the Utility / wet-kitchen wall strip; sample uv %s' % (len(kill), sample_uv))
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    iwk = me.materials.find('Plaster Paint Wet Kitchen'); iut = me.materials.find('Plaster Paint Utility / Drying'); ine = me.materials.find('Plaster neutral')
    x0, x1 = -6.389, -6.289; ya, yb = 5.473, 6.307
    def quad(pts, mi, uvf):
        vs = [bm.verts.new(Mi @ Vector(p)) for p in pts]; f = bm.faces.new(vs); f.material_index = mi
        if uvl:
            for l, p in zip(f.loops, pts): l[uvl].uv = uvf(p)
        return f
    def box(y0, y1, z0, z1, ends):
        X, Yz, XY = (lambda p: (p[1], p[2])), (lambda p: (p[0], p[2])), (lambda p: (p[0], p[1]))
        quad([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], iwk, X)          # +x: wet kitchen face
        quad([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], iut, X)          # -x: utility face
        quad([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], ine, XY)
        quad([(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)], ine, XY)
        if '+y' in ends: quad([(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)], ine, Yz)
        if '-y' in ends: quad([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], ine, Yz)
    box(WY0, ya, 0.0, H, {'+y'}); box(ya, yb, UHEAD, H, {'+y', '-y'}); box(yb, WY1, 0.0, H, {'-y'})
    bm.to_mesh(me); bm.free(); me.update()
    REP['modified'].append('Walls: W-wall strip x -6.389..-6.289 rebuilt, door opening y 5.844..6.678 -> 5.473..6.307 (%d faces replaced by 14)' % len(kill))

def _move_door():
    """(re)hang the Utility door in the moved opening, whatever built it before (v5 'Door …' or v8_wallfix 'v8_wallfix Door …', which follows
    the corrected plan: 0.90 wide at y 5.778..6.678, head 2.4, swing flipped INTO the wet kitchen, where it would foul the sink run):
    doors.make_door, 0.834 x 2.40 in the 100 mm wall, hinge at the S jamb (y 5.473), leaf open into the Utility; then the shared v7 restyle"""
    import doors
    old = [o for o in bpy.data.objects if o.name in (DOOR, 'v8_wallfix ' + DOOR)]
    par = None
    for o in old:
        par = o.parent or par
        for q in C.family(o)[::-1]: bpy.data.objects.remove(q, do_unlink=True)
    d = doors.make_door(DOOR, 6.307 - 5.473, 0.10, hinge=UHINGE, swing=1, head=UHEAD, threshold='stone')
    d.location = (-6.339, (5.473 + 6.307) / 2, 0.0); d.rotation_euler = (0, 0, math.pi / 2)
    if par: d.parent = par; d.matrix_parent_inverse = par.matrix_world.inverted()
    V7._link(d, V7._coll('Wet Kitchen')); bpy.context.view_layer.update()
    V7.restyle_utility_door(casing=False)                            # shaker old-teak leaf (in place), brass lever; no casing: 36 mm nib to the sink
    lf = bpy.data.objects.get(DOOR + ' leaf'); hd = bpy.data.objects.get(DOOR + ' handle')
    if lf:                                                           # park the leaf at UPARK deg: rotate leaf + lever back about the hinge edge
        llo, lhi = C.bounds([lf]); pv = Vector((lhi.x, llo.y if UHINGE < 0 else lhi.y, 0.0)); PIVOT[0] = pv
        a = math.radians(90.0 - UPARK) * (-1 if UHINGE < 0 else 1)
        Mr = _T(pv.x, pv.y, 0) @ _RZ(math.degrees(a)) @ _T(-pv.x, -pv.y, 0)
        for q in (lf, hd):
            if q: q.matrix_world = Mr @ q.matrix_world
    REP['moved'].append('%s re-hung in the moved opening (replacing %d earlier door roots): lining y 5.473..6.307, head %.2f, hinge %s, leaf open into the Utility' % (DOOR, len(old), UHEAD, 'south' if UHINGE < 0 else 'north'))

def _plaster_lining(M):
    """no architrave: clamp the lining flush with both wall faces (x -6.389..-6.289) and finish it in the wall plaster, so the reveal reads as
    lime plaster wrapped into the opening; hinges / strike keep their brass"""
    li = bpy.data.objects.get(DOOR + ' lining') or bpy.data.objects.get('v8_wallfix ' + DOOR + ' lining')
    if not li: LOG('v8wp: WARNING door lining missing'); return
    li.data = li.data.copy(); mw = li.matrix_world; inv = mw.inverted(); n = 0
    for v in li.data.vertices:
        p = mw @ v.co
        if p.x > -6.289 or p.x < -6.389: p.x = min(-6.289, max(-6.389, p.x)); v.co = inv @ p; n += 1
    teak = V7.m_old_teak()
    for i, m in enumerate(li.data.materials):
        if m and m.name in ('Door teak', teak.name): li.material_slots[i].link = 'OBJECT'; li.material_slots[i].material = teak
    REP['modified'].append('%s lining: %d vertices clamped flush to the wall faces, old-teak lining (no architrave: 36 mm nib to the sink apron)' % (DOOR, n))

def _move_runner():
    r = bpy.data.objects.get(RUNNER)
    if not r: return
    mw = r.matrix_world.copy(); dy = RUNNER_Y - mw.translation.y; mw.translation.y = RUNNER_Y; r.matrix_world = mw
    REP['moved'].append('%s re-centred in the 0.91 m aisle: y %.3f (dy %.3f)' % (RUNNER, RUNNER_Y, dy))

# ================================================================================================ partition + arch
def build_partition(M, root):
    parts = []
    pts, op = V7._arch_outline(WX0, PEX1, AR0, AR1, SPR, RAD, z0=0.0, zt=H, n=48)
    o = V7._prism_wall(PFX + 'arch partition', pts, PY0, PY1, 'y', op, lambda nn: 0, bevel=0.03, seg=4)
    o.data.materials.append(M['lime'])
    # jaali transfer opening above the arch (boolean, applied)
    cut = obj_from_bm('_v8wp_cut', K._box(JX0, JX1, PY0 - 0.05, PY1 + 0.05, JZ0, JZ1))
    md = o.modifiers.new('jaali', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cut; md.solver = 'EXACT'
    finish(o); bpy.data.objects.remove(cut, do_unlink=True); smooth(o, 35); parts.append(o)
    e = obj_from_bm(PFX + 'east partition', K._box(PEX0, PEX1, PY1, WY1, 0.0, H), M['lime']); parts.append(e)
    # teak jaali: frame + diamond lattice, centred in the wall
    B = K._Batch(); t0, t1 = PY0 + 0.035, PY1 - 0.035; fw = 0.018
    for a, b_, c, d in ((JX0, JX0 + fw, JZ0, JZ1), (JX1 - fw, JX1, JZ0, JZ1), (JX0 + fw, JX1 - fw, JZ0, JZ0 + fw), (JX0 + fw, JX1 - fw, JZ1 - fw, JZ1)):
        B.add('teak', K._box(a, b_, t0, t1, c, d, bevel=0.002, seg=1))
    ix0, ix1, iz0, iz1 = JX0 + fw, JX1 - fw, JZ0 + fw, JZ1 - fw; pitch = 0.038; bw = 0.007
    for k in range(-12, 24):                                      # diagonal slats both ways, clipped to the inner frame
        for sgn in (1, -1):
            c0 = ix0 + k * pitch
            pts_ = []
            for s in range(0, 41):
                zz = iz0 + (iz1 - iz0) * s / 40; xx = c0 + sgn * (zz - iz0) if sgn > 0 else c0 + (iz1 - zz)
                pts_.append((xx, zz))
            seg_ = [(x, z) for x, z in pts_ if ix0 <= x <= ix1]
            if len(seg_) < 2: continue
            (xa, za), (xb, zb) = seg_[0], seg_[-1]; L = math.hypot(xb - xa, zb - za)
            if L < 0.01: continue
            bmx = K._box(-L / 2, L / 2, t0 + 0.004, t1 - 0.004, -bw / 2, bw / 2)
            ang = math.atan2(zb - za, xb - xa)
            B.add('teak', bmx, _T((xa + xb) / 2, 0, (za + zb) / 2) @ Matrix.Rotation(-ang, 4, 'Y'))
    parts += B.flush(root, PFX + 'jaali', M)
    for q in parts: REP['created'].append(q.name)
    adopt(root, *[q for q in parts if q.parent is None])
    LOG('v8wp: partition + arch: clear %.3f, spring %.2f, crown %.2f; jaali %.2f x %.2f' % (AR1 - AR0, SPR, SPR + RAD, JX1 - JX0, JZ1 - JZ0))

# ================================================================================================ joinery
def _run_box(B, R, key, u0, u1, v0, v1, z0, z1, bevel=0.0, seg=2):
    B.add(key, K._box(u0, u1, v0, v1, z0, z1, bevel=bevel, seg=seg), R.F)

def _strip(B, R, u0, u1, v, z):
    """concealed 2700 K LED: brass channel + opal diffuser, under a board whose underside is z, along u at local depth v"""
    _run_box(B, R, 'bronze', u0, u1, v - 0.009, v + 0.009, z - 0.007, z)
    _run_box(B, R, 'led', u0 + 0.004, u1 - 0.004, v - 0.006, v + 0.006, z - 0.009, z - 0.007)

def _board(B, R, u0, u1, z, t=0.025, lip=True, ulip=None, key=None):
    """25 mm oiled-oak board (2.5 mm bevel) + a separate 20 mm x 12 mm oak upstand lip set 3 mm back from the board's front edge"""
    key = key or ('oakx' if R is RB else 'oak')
    _run_box(B, R, key, u0, u1, 0.0, R.d, z - t, z, bevel=0.0025, seg=2)
    if lip:
        a, b_ = ulip or R.uopen
        _run_box(B, R, key, a + 0.002, b_ - 0.002, 0.003, 0.015, z - 0.0005, z + 0.020, bevel=0.0025, seg=2)

def _gallery(B, R, z):
    """antique-brass gallery rail on posts standing on the oak lip"""
    a, b_ = R.uopen; zr = z + 0.075; v = 0.009; n = max(2, int(round((b_ - a) / 0.30)) + 1)
    path = [Vector((a + 0.02, v, zr)), Vector((b_ - 0.02, v, zr))]
    B.add('bronze', K._sweep(path, 0.0045, 12), R.F)
    for i in range(n):
        u = a + 0.02 + (b_ - a - 0.04) * i / (n - 1)
        B.add('bronze', K._sweep([Vector((u, v, z + 0.0195)), Vector((u, v, zr))], 0.003, 10), R.F)

def build_joinery(M, root):
    B = K._Batch(); led_lights = []
    # ---------------- plinths (recessed 30 mm, sage)
    for R in (RW, RB, RE):
        u0, u1 = (R.u0, R.u1) if R is not RB else (R.u0 - 0.018, R.u1 + 0.018)
        if R is RW: u1 = BRY        # corner volumes belong to the side runs' plinths only once
        if R is RE: u0 = -BRY
        _run_box(B, R, 'plinth', u0, u1, 0.03, R.d, 0.0, 0.10)
    _run_box(B, RW, 'plinth', BRY, WY1, 0.03, 0.35, 0.0, 0.10)                       # W corner (under the back run's end)
    _run_box(B, RE, 'plinth', -WY1, -BRY, 0.03, 0.35, 0.0, 0.10)
    # ---------------- back-run sage uprights at the inner corners of the U
    for x in (WRX, ERX - 0.018):
        B.add('sage', K._box(x, x + 0.018, BRY, WY1, 0.10, TB0 - 0.02, bevel=0.0015, seg=1))
    # ---------------- W run + back run: open oak boards on every level
    for z in LV:
        t = 0.02 if z < 0.2 else 0.025
        _board(B, RW, RW.u0, RW.u1, z, t)                                             # runs into the corner
        _board(B, RB, RB.u0, RB.u1, z, t)
    # ---------------- E run: sage base cupboard, terrazzo appliance ledge, then oak boards
    _run_box(B, RE, 'sage_in', RE.u0, RE.u1, K.DT + 0.0015, RE.d, 0.10, TOP0 - 0.001)
    for (a, b_), hw, hg in (((-BRY, -6.772), 'knob', 'R'), ((-6.772, -PY1), 'knob', 'L')):
        K._front(B, RE.F, a, b_, 0.103, TOP0 - 0.005, 0.0, 'sage', shaker=True, hw=hw, hinge=hg, hwkey='bronze', knob_z=0.66)
    K._front(B, RE.F, RE.u0, -BRY, 0.103, TOP0 - 0.005, 0.0, 'sage', shaker=True)          # fixed corner panel
    led = [(RE.u0, 0.0), (-BRY, 0.0), (-BRY, -0.015), (RE.u1, -0.015), (RE.u1, RE.d), (RE.u0, RE.d)]
    B.add('terrazzo', K._prism(led, TOP0, TOPZ, top_r=0.005, bot_r=0.002, exposed=[False, False, True, False, False, False]), RE.F)
    for z in LVE: _board(B, RE, RE.u0, RE.u1, z)
    # ---------------- brass gallery rails on the 1.60 and 1.90 shelves
    for z in (1.60, 1.90):
        for R in (RW, RB, RE): _gallery(B, R, z)
    # ---------------- LED under the 1.60 / 1.90 lips and under the top band
    for R in (RW, RB, RE):
        a, b_ = R.uopen
        for z in (1.60 - 0.025, 1.90 - 0.025, TB0 - 0.02):
            _strip(B, R, a + 0.03, b_ - 0.03, 0.024, z)                                                # channel tight behind the lip
            fk = 'sage' if z > 2.0 else ('oakx' if R is RB else 'oak')                                   # 30 mm downstand hides the tape
            _run_box(B, R, fk, a + 0.002, b_ - 0.002, 0.0, 0.014, z - 0.045, z + 0.0005, bevel=0.002, seg=1)   # 45 mm lip: glow only, never the tape
            c = R.w((a + b_) / 2, 0.05, z - 0.012)
            li = VB._light(PFX + 'shelf LED %s %.2f' % (R.key, z), 'AREA', c, 1.55 if z < 2.0 else 1.95, sx=b_ - a - 0.08, sy=0.03)     # -30 % (review)
            li.rotation_euler = (0, 0, math.radians(R.yaw())); li.visible_camera = False; li.visible_glossy = False; led_lights.append(li)
    # ---------------- top band: sage inset-shaker cupboards to the ceiling, crown, no dust tops
    for R, uu in ((RW, (PY1, WY1)), (RB, (WRX, ERX)), (RE, (-WY1, -PY1))):
        u0, u1 = uu
        _run_box(B, R, 'sage', u0, u1, 0.0, R.d, TB0 - 0.02, TB0, bevel=0.0015, seg=1)          # soffit
        _run_box(B, R, 'sage_in', u0, u1, K.DT + 0.0015, R.d, TB0, ZC)
        a, b_ = R.uopen if R is not RB else (WRX, ERX); m_ = (a + b_) / 2
        for c, d, hg in ((a, m_, 'L'), (m_, b_, 'R')):
            K._front(B, R.F, c, d, TB0 + GAP, ZC - GAP, 0.0, 'sage', shaker=True, hw='knob', hinge=hg, hwkey='bronze', knob_z=0.06)
        if R is RW: K._front(B, R.F, BRY, WY1, TB0 + GAP, ZC - GAP, 0.0, 'sage', shaker=True)     # corner fillers (hidden)
        if R is RE: K._front(B, R.F, -WY1, -BRY, TB0 + GAP, ZC - GAP, 0.0, 'sage', shaker=True)
        ca, cb = (a, b_) if R is not RB else (WRX - 0.02, ERX + 0.02)
        _run_box(B, R, 'sage', ca, cb, -0.02, R.d, ZC, H + 0.002, bevel=0.004, seg=2)
        _run_box(B, R, 'sage', ca, cb, -0.032, R.d, ZC + 0.012, ZC + 0.04, bevel=0.008, seg=3)
    # ---------------- sockets on the east partition above the ledge, motion sensor at the arch
    sz = SOCK_Z
    for yy in SOCK_Y:
        B.add('bronze', K._box(PEX0 - 0.008, PEX0, yy - 0.043, yy + 0.043, sz - 0.043, sz + 0.043, bevel=0.002, seg=1))
        for dz in (-0.012, 0.012):
            B.add('dark', K._lathe([(0.0, 0.0), (0.004, 0.0), (0.004, 0.001), (0.0, 0.001)], 12), _T(PEX0 - 0.0085, yy - 0.012, sz + dz) @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
        B.add('bronze', K._box(PEX0 - 0.012, PEX0 - 0.008, yy + 0.012, yy + 0.026, sz - 0.015, sz + 0.015, bevel=0.001, seg=1))
    B.add('bronze', K._lathe([(0.0, 0.0), (0.022, 0.0), (0.022, 0.004), (0.016, 0.009), (0.0, 0.010)], 24), _T((AR0 + AR1) / 2, PY1, 2.38) @ _RX(-90))
    objs = B.flush(root, PFX + 'pantry joinery', M)
    for li in led_lights: li.data.use_temperature = True; li.data.temperature = 2700; li.data.color = (1, 1, 1)
    adopt(root, *led_lights)
    REP['created'] += [o.name for o in objs] + [l.name for l in led_lights]
    return objs

def build_tall_unit(M, root):
    """NE corner beside the pantry: full-height sage tall unit (broom bay + larder pull-out) x -4.569..-3.769, y 6.797..7.397"""
    B = K._Batch(); F = K._frame(0, 0, 0); x0, x1, yf = PEX1, WX1, 6.797; xm = (x0 + x1) / 2
    B.add('plinth', K._box(x0, x1, yf + 0.05, WY1, 0.0, 0.10))
    B.add('sage_in', K._box(x0, x1, yf + K.DT + 0.0015, WY1, 0.10, ZC))
    K._front(B, F, x0, xm, 0.103, TB0 - GAP, yf, 'sage', shaker=True, hw='knob', hinge='R', hwkey='bronze', knob_z=0.95, rails=(1.02,))
    K._front(B, F, xm, x1, 0.103, TB0 - GAP, yf, 'sage', shaker=True, rails=(1.02,))
    w = x1 - xm - GAP; D = F @ _T((xm + x1) / 2, yf, 0.103); xs = -(w / 2 - 0.045)
    K._bar_handle(B, D, (xs, 0, 0.75), (xs, 0, 1.15), (0, -1, 0), r=0.0062, standoff=0.03, inset=0.028, key='bronze')
    for c, d, hg in ((x0, xm, 'R'), (xm, x1, 'L')):
        K._front(B, F, c, d, TB0, ZC - GAP, yf, 'sage', shaker=True, hw='knob', hinge=hg, hwkey='bronze', knob_z=0.06)
    B.add('sage', K._box(x0, x1, yf - 0.02, WY1, ZC, H + 0.002, bevel=0.004, seg=2))
    B.add('sage', K._box(x0, x1, yf - 0.032, WY1, ZC + 0.012, ZC + 0.04, bevel=0.008, seg=3))
    objs = B.flush(root, PFX + 'tall unit', M); REP['created'] += [o.name for o in objs]

def build_skirting(M, root):
    B = K._Batch(); t = 0.012; hh = 0.10                       # 100 x 12 honed tile skirting, 3 mm chamfer (same as v7)
    pieces = [(WX1 - t, WX1, 5.417, 5.792), (WX1 - t, WX1, 6.710, 6.797),                  # E wall either side of the kitchen opening
              (WX0, WX0 + t, 5.417, 5.473), (WX0, WX0 + t, 6.307, PY0 - t),                # W wall either side of the moved Utility door
              (WX0 + t, AR0, PY0 - t, PY0), (AR1, PEX1 + t, PY0 - t, PY0),                 # new partition (stops at the arch)
              (PEX1, PEX1 + t, PY0, 6.797)]                                                # partition return beside the tall unit
    for x0, x1, y0, y1 in pieces: B.add('skirt', K._box(x0, x1, y0, y1, 0.0, hh, bevel=0.003, seg=1))
    objs = B.flush(root, PFX + 'skirting', M); REP['created'] += [o.name for o in objs]

# ================================================================================================ wet-kitchen cooking wall uppers + ceiling
def _strip_v7_uppers():
    """delete the v7 south-wall geometry above z 1.40 (wall units, oak niche, hood, chimney panel, hood liner box, crowns, under-unit LED,
    knobs) and the v7 terrazzo splash from the 'Wet Kitchen – v7.<key>' batch meshes; the base run, worktop, sink, tap and hob stay"""
    n = 0
    for o in list(bpy.data.objects):
        if o.type != 'MESH' or not o.name.startswith('Wet Kitchen – v7.'): continue
        key = o.name.split('.', 1)[1]; mw = o.matrix_world
        if o.data.users > 1: o.data = o.data.copy()
        bm = bmesh.new(); bm.from_mesh(o.data); kill = []
        for f in bm.faces:
            ps = [mw @ v.co for v in f.verts]
            if not all(p.y < 5.46 and WX0 - 0.01 <= p.x <= WX1 + 0.01 for p in ps): continue
            if all(p.z > 1.40 for p in ps) or (key.startswith('terrazzo') and all(p.y < WY0 + 0.02 and p.z > 0.90 for p in ps)): kill.append(f)
        if kill:
            bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data); n += len(kill)
        bm.free()
        if not o.data.polygons: REP['removed'].append(o.name); bpy.data.objects.remove(o, do_unlink=True)
    REP['modified'].append('v7 wet-kitchen batch meshes: %d faces above z 1.40 on the S wall + the splash removed (rebuilt by this package)' % n)
    LOG('v8wp: stripped %d v7 faces (uppers, hood, splash)' % n)

_ROT_YZX = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))      # local (a, b, c) -> world (x = c, y = a, z = b)

def _integrate_beams():
    """the v7 beam ceiling (run before this module) puts teak rafters + wall plates in the wet kitchen, sized to the v7 dresser. With the
    walk-in pantry: drop any rafter over the partition / pantry / NE nook (y > PY0 - 0.06), stop the west plate on the partition face and land
    the east plate on the NE tall unit. The copper pendant stays on its rafter; the v7 brass cylinders (ceiling, y 5.60) stay.
    -> True when the beam rafters exist (then this module adds no rafters / spots of its own)"""
    raf = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('Wet Kitchen – ceiling rafter')]
    if not raf: return False
    for o in raf:
        lo, hi = C.bounds([o])
        if (lo.y + hi.y) / 2 > PY0 - 0.06:
            REP['removed'].append(o.name + ' (over the pantry partition)'); bpy.data.objects.remove(o, do_unlink=True)
    for nm, ymax in (('Wet Kitchen – ceiling plate west', PY0), ('Wet Kitchen – ceiling plate east', 6.797)):
        o = bpy.data.objects.get(nm)
        if not o: continue
        if o.data.users > 1: o.data = o.data.copy()
        mw = o.matrix_world; inv = mw.inverted(); lo, hi = C.bounds([o]); n = 0
        for v in o.data.vertices:
            p = mw @ v.co
            if p.y > (lo.y + hi.y) / 2: p.y = ymax - 0.001; v.co = inv @ p; n += 1
        o.data.update(); REP['modified'].append('%s: north end moved to y %.3f' % (nm, ymax - 0.001))
    LOG('v8wp: beam ceiling integrated: %d wet-kitchen rafters kept' % len([o for o in bpy.data.objects if o.name.startswith('Wet Kitchen – ceiling rafter')]))
    return True

def build_wet_uppers(M, root):
    """identical sage wall units both sides of a hood that fills the gap between them, continuous crown, one-piece splash, teak rafters with
    antique-brass cylinder spots"""
    B = K._Batch(); FS = K._frame(WX1, WY0, 180); lx = lambda wx: WX1 - wx; yw = -WU_D; zt2 = 2.47; zc = H - 0.055; yu = WY0 + WU_D
    def fr(a, b_, z0, z1, hg, kz): K._front(B, FS, lx(b_), lx(a), z0, z1, yw, 'sage', shaker=True, hw='knob', hinge=hg, hwkey='bronze', knob_z=kz)
    FILL = 0.06                                                      # fixed sage end panels between each upper and the hood: no door
    for xa, xb in ((HX0 - FILL + 0.003, HX0), (HX1, HX1 + FILL - 0.003)):   # 3 mm shadow-gap reveal at each upper door
        B.add('sage', K._box(xa, xb, WY0, WY0 + 0.425, WU0 - 0.028, H + 0.002, bevel=0.0015, seg=1))                  # r6: 60 mm sage cheeks as deep as the bell
        # (bell 0.42 deep): in plan the bell + band sit wholly between the cheek inner faces, so no flare can cross an upper's stile from any angle
    for a, b_ in ((WX0, HX0 - FILL), (HX1 + FILL, WX1)):
        B.add('sage_in', K._box(a, b_, WY0, yu - K.DT - 0.0015, WU0, zc))                                                   # carcass
        B.add('sage', K._box(a, b_, WY0, yu + 0.002, WU0, WU0 + 0.018, bevel=0.002, seg=1))                                # underside
        B.add('sage', K._box(a + 0.003, b_ - 0.003, yu - 0.02, yu + 0.002, WU0 - 0.028, WU0 + 0.001, bevel=0.002, seg=1))  # 28 mm LED lip (both units)
        m_ = (a + b_) / 2; zb = WU0 + 0.018
        for c, d, hg in ((a, m_, 'L'), (m_, b_, 'R')):
            fr(c, d, zb, zt2 - GAP, hg, 0.07); fr(c, d, zt2, zc - GAP, hg, 0.06)
        V7._led_strip(B, a + 0.03, b_ - 0.03, yu - 0.06, WU0)
    # continuous crown / scribe to the ceiling over both units and the hood
    B.add('sage', K._box(WX0, WX1, WY0, yu + 0.02, zc, H + 0.002, bevel=0.004, seg=2))
    B.add('sage', K._box(WX0, WX1, WY0, yu + 0.032, zc + 0.012, zc + 0.04, bevel=0.008, seg=3))
    # hood: profile in (y, z) extruded between the unit ends; flat sides die into the units, front curves back to the door plane at 2.30
    yb, yf0, zb0 = WY0 + 0.016, WY0 + 0.42, HB + 0.05                # r5: bell 0.42 deep (70 mm proud of the doors) so it does not lap the uppers in 01
    prof = [(yb, zb0), (yf0, zb0)]
    for i in range(1, 13):
        t = i / 12; e = 0.5 - 0.5 * math.cos(math.pi * t); prof.append((yf0 - (yf0 - yu) * e, zb0 + (2.30 - zb0) * t))
    prof += [(yu, zc), (yb, zc)]
    G3 = 0.003                                                       # 3 mm shadow gap to the end panels
    B.add('sage', K._prism(prof, HX0 + G3, HX1 - G3, top_r=0.004, bot_r=0.004, seg=2), _ROT_YZX)
    B.add('bronze', K._box(HX0 + G3, HX1 - G3, yb, yf0, HB, zb0, bevel=0.0015, seg=3))                                    # brass band (shared Antique brass), 1.5 mm arrises, underside = upper bottoms
    B.add('bronze', K._box(HX0 + 0.045, HX1 - 0.045, yb + 0.03, yf0 - 0.045, HB - 0.0015, HB + 0.002, bevel=0.001, seg=1))     # brass filter, flush: no dark slot
    for sx in (-5.029 - 0.22, -5.029 + 0.22):
        B.add('spot', K._lathe([(0.028, 0.0), (0.028, -0.003), (0.0, -0.003)], 20), _T(sx, 5.10, HB - 0.0005))
        B.add('bronze', K._lathe([(0.036, 0.0), (0.036, -0.002), (0.029, -0.002)], 20), _T(sx, 5.10, HB - 0.0005))
    # one-piece terrazzo splash: worktop to the unit undersides, and up behind the hood into it (no liner box, no joint at 1.45)
    sp = [(WX0, 0.908), (WX1, 0.908), (WX1, WU0 + 0.01), (HX1, WU0 + 0.01), (HX1, zb0 + 0.01), (HX0, zb0 + 0.01), (HX0, WU0 + 0.01), (WX0, WU0 + 0.01)]
    B.add('terrazzo', K._prism(sp, -(WY0 + 0.015), -(WY0 - 0.002)), _RX(90))
    # teak rafters wall to wall (same section and line as the main Kitchen rafters) + brass cylinder spots on the south one
    beams = _integrate_beams()                                       # v7_dining_ceiling already framed the wet kitchen: use its rafters
    for y0, y1 in ([] if beams else RAFTERS): B.add('teak', K._box(WX0, WX1, y0, y1, RFZ, H, bevel=0.004, seg=2))
    lights = []
    for i, (x, y) in enumerate([] if beams else SPOTS):
        B.add('bronze', K._lathe([(0.0, 0.0), (0.042, 0.0), (0.042, 0.10), (0.0, 0.10)], 40), _T(x, y, RFZ - 0.10))          # body
        B.add('bronze', K._box(x - 0.03, x + 0.03, y - 0.03, y + 0.03, RFZ - 0.004, RFZ, bevel=0.001, seg=1))               # mounting plate
        B.add('graphite', K._lathe([(0.0, 0.0), (0.034, 0.0), (0.034, 0.002), (0.0, 0.002)], 32), _T(x, y, RFZ - 0.097))     # dark baffle
        B.add('spot', K._lathe([(0.0, 0.0), (0.014, 0.0), (0.014, 0.002), (0.0, 0.002)], 24), _T(x, y, RFZ - 0.096))
        li = VB._light(PFX + 'rafter spot %d' % i, 'SPOT', (x, y, RFZ - 0.102), 18.0, aim=(x, y, 0.0), size=0.02, spot=55); li.visible_camera = False; lights.append(li)
    for nm, loc, aim, e, sx_, sy_ in (('fill tall-unit wall', (-4.20, 6.10, 2.75), (-4.0, 6.75, 1.2), 8.0, 0.6, 0.3),       # low 2700 K fills (hidden), 30 x 60
                                       ('fill hood alcove', (-5.03, 5.75, 2.45), (-5.03, 4.90, 1.8), 4.5, 0.6, 0.3)):
        li = VB._light(PFX + nm, 'AREA', loc, e, aim=aim, sx=sx_, sy=sy_); li.visible_camera = False; li.visible_glossy = False; lights.append(li)
    objs = B.flush(root, PFX + 'wet uppers', M); adopt(root, *lights)
    pd = bpy.data.objects.get(PENDANT)
    if pd and not beams:
        dy = RUNNER_Y - pd.matrix_world.translation.y; pd.location.y += dy
        REP['moved'].append('%s to the aisle centre y %.3f (dy %.3f), between the rafters' % (PENDANT, RUNNER_Y, dy))
    REP['created'] += [o.name for o in objs] + [l.name for l in lights]
    LOG('v8wp: wet uppers: units %.3f / %.3f wide, hood %.3f, rafters %s' % (HX0 - WX0, WX1 - HX1, HX1 - HX0, RAFTERS))

# ================================================================================================ styling
def _add(parts, o, x, y, z):
    parts.append(o); PLACED.append((o.name, x, y, z)); return o

def _label(parts, M, R, p, r, z, name):
    """flat brass label on the aisle side of a jar"""
    c = p + R.face * (r + 0.0026); o = obj_from_bm(name, K._box(-0.019, 0.019, -0.0007, 0.0007, -0.011, 0.011, bevel=0.0005, seg=1), M['bronze'])
    o.matrix_world = _T(c.x, c.y, z) @ _RZ(R.yaw()); parts.append(o)

JAR_N = [0]
def jar(parts, M, R, u, z, r, h, fill_m, name, label=True, v=None):
    """pantry storage, curated (QUALITY_BAR 2, review r2): ONE matched glass set (oak lids, two sizes, brass labels) on the back run 0.90
    shelf only; every other slot cycles stoneware barni / brass dabba / enamel tin (indigo, saffron) / lidded stoneware pot, sizes jittered,
    and ~30 % of the slots stay empty so the shelves breathe"""
    p = R.w(u, R.d / 2 if v is None else v, 0); nm = PFX + name; rnd = random.Random(name)
    if name.startswith('B jar 090'):
        i = int(name.split()[-1]); hh = 0.22 if i % 2 == 0 else 0.17
        V7._jar(parts, nm, p.x, p.y, z, 0.058, hh, 0.72, fill_m, M['oak']); PLACED.append((nm, p.x, p.y, z))
        _label(parts, M, R, Vector((p.x, p.y, 0)), 0.060, z + hh * 0.55, nm + ' label'); return
    k = JAR_N[0] % 7; JAR_N[0] += 1
    if name == 'W top jar 0': tiffin(parts, M, R, u, z, name); return              # r4 extras: stacked brass tiffin
    if name == 'E jar 160 0': ribbed_jar(parts, M, R, u, z, fill_m, name); return   # ribbed glass dal jar, brass lid
    if k in (2, 5): return                                           # ~30 % of the shelf left empty
    r = min(r, R.d / 2 - 0.02) * (1 + rnd.uniform(-0.10, 0.08)); h *= 1 + rnd.uniform(-0.15, 0.12)
    if k == 3:                                                       # labelled enamel tin, indigo / saffron
        tin(parts, M, R, u, z, r, h, M['indigo_en'] if rnd.random() < 0.5 else M['saffron_en'], name)
        _label(parts, M, R, Vector((p.x, p.y, 0)), r + 0.003, z + h * 0.5, nm + ' label'); return
    if k == 6:                                                       # achar barni: wide-mouth stoneware jar, cloth cap + string tie
        gl = (M['cream'], decor._m_ceramic('#c48a3c'), decor._m_ceramic('#7a4a3a'))[int(rnd.random() * 3)]
        o = V7._lathe_obj(nm + ' achar barni', [(0.0, 0.0), (r * 0.75, 0.0), (r, h * 0.35), (r * 0.95, h * 0.8), (r * 0.8, h * 0.92), (r * 0.82, h), (0.0, h)], gl, 40)
        o.location = (p.x, p.y, z); parts.append(o)
        cap = V7._lathe_obj(nm + ' cloth cap', [(0.0, 0.0), (r * 0.98, 0.0), (r * 0.96, -0.03), (r * 0.9, -0.035), (r * 0.86, -0.012), (r * 0.6, 0.012), (0.0, 0.018)],
                            M['print_s'] if rnd.random() < 0.5 else M['print_i'], 32)
        cap.location = (p.x, p.y, z + h); parts.append(cap)
        parts.append(C.cyl(nm + ' tie', r * 0.84, 0.004, (p.x, p.y, z + h - 0.018), M['cork'], segments=32))
        PLACED.append((nm, p.x, p.y, z)); return
    if k == 1 and rnd.random() < 0.6:                                # brass dabba, each its own proportions
        lr = rnd.uniform(0.35, 0.55)
        o = V7._lathe_obj(nm + ' brass dabba', [(0.0, 0.0), (r * 0.95, 0.0), (r, 0.006), (r * rnd.uniform(0.96, 1.04), h * 0.5), (r, h * 0.86), (r * 1.03, h * 0.87),
                                                (r * 1.03, h), (r * lr, h + 0.006), (r * lr, h + 0.016), (0.0, h + 0.018)], M['bronze'], 48)
    else:                                                            # one-off stoneware: seeded profile (belly, shoulder, neck, lid) + glaze
        b, sh, nk = rnd.uniform(0.3, 0.55), rnd.uniform(0.72, 0.9), rnd.uniform(0.62, 0.88)          # r5: fuller necks, no teardrops
        glz = [M['cream'], M['indigo_glaze'], M['terra'], decor._m_ceramic('#8a8f72'), decor._m_ceramic('#c48a3c'), decor._m_ceramic('#3b2f2a'),
               decor._m_ceramic('#b7c4a8'), M['white'], decor._m_ceramic('#7a4a3a'), decor._m_ceramic('#d9cdb4')]
        gl = glz[int(rnd.random() * len(glz))]
        prof = [(0.0, 0.0), (r * rnd.uniform(0.55, 0.8), 0.0), (r, h * b), (r * rnd.uniform(0.8, 0.95), h * sh), (r * nk, h * 0.95), (r * nk * 1.04, h)]
        if rnd.random() < 0.5: prof += [(r * nk * 1.02, h + 0.01), (r * nk * 0.8, h + 0.016), (0.0, h + 0.018)]                     # r7: flat lid, no teardrop knob
        else: prof += [(r * nk * 0.9, h), (r * nk * 0.9, h * 0.94), (0.0, h * 0.94)]                                               # open crock
        o = V7._lathe_obj(nm + ' stoneware', prof, gl, 40)
    o.location = (p.x, p.y, z); parts.append(o); PLACED.append((nm, p.x, p.y, z))

def tiffin(parts, M, R, u, z, name):
    """stacked brass tiffin: three tiers, lid, side clip bars and a carry handle"""
    p = R.w(u, R.d / 2, 0); r = 0.065; br = M['bronze']; zz = z
    for i in range(3):
        o = V7._lathe_obj(PFX + name + ' tiffin tier %d' % i, [(0.0, 0.0), (r * 0.94, 0.0), (r, 0.006), (r, 0.062), (r * 1.03, 0.066), (r * 0.96, 0.07), (0.0, 0.07)], br, 48)
        o.location = (p.x, p.y, zz); parts.append(o); zz += 0.07
    l = V7._lathe_obj(PFX + name + ' tiffin lid', [(0.0, 0.0), (r * 1.02, 0.0), (r * 0.8, 0.018), (r * 0.2, 0.025), (0.0, 0.026)], br, 48); l.location = (p.x, p.y, zz); parts.append(l)
    hb = decor._B(); d = R.face.cross(Vector((0, 0, 1))).normalized()
    pts = [Vector((p.x, p.y, z + 0.02)) + d * (r + 0.006), Vector((p.x, p.y, zz + 0.05)) + d * (r + 0.006), Vector((p.x, p.y, zz + 0.07)),
           Vector((p.x, p.y, zz + 0.05)) - d * (r + 0.006), Vector((p.x, p.y, z + 0.02)) - d * (r + 0.006)]
    hb.tube(pts, 0.004, br, seg=8); parts.append(hb.obj(PFX + name + ' tiffin handle')); PLACED.append((PFX + name, p.x, p.y, z))

def ribbed_jar(parts, M, R, u, z, fill_m, name):
    """ribbed (faceted) glass jar of dal with an antique-brass screw lid"""
    p = R.w(u, R.d / 2, 0); g = VB.m_clear_glass('V7 jar glass', '#eef3ef', 0.03); r, h = 0.06, 0.19
    o = C.cyl(PFX + name + ' ribbed glass', r, h, (p.x, p.y, z + h / 2), g, segments=20)
    for pl in o.data.polygons: pl.use_smooth = False
    parts += [o, C.cyl(PFX + name + ' dal', r - 0.007, h * 0.7, (p.x, p.y, z + h * 0.35 + 0.004), fill_m, segments=20),
              C.cyl(PFX + name + ' brass lid', r + 0.004, 0.022, (p.x, p.y, z + h + 0.011), M['bronze'], segments=40, bevel=0.004)]
    PLACED.append((PFX + name, p.x, p.y, z))

def teak_crate(parts, M, R, u, z, w, d, h, fill, name, rng):
    """slatted old-teak crate (replaces a brass pot on the bottom shelf), produce inside"""
    p = R.w(u, R.d / 2, 0); B = K._Batch(); teak = V7.m_old_teak()
    for i in range(4):
        zz = 0.012 + i * (h - 0.012) / 4
        for sx, sy, ln, ax in ((0, -d / 2, w, 'x'), (0, d / 2, w, 'x'), (-w / 2, 0, d, 'y'), (w / 2, 0, d, 'y')):
            if ax == 'x': B.add('teak', K._box(-ln / 2, ln / 2, sy - 0.006, sy + 0.006, zz, zz + 0.035, bevel=0.002, seg=1))
            else: B.add('teak', K._box(sx - 0.006, sx + 0.006, -ln / 2, ln / 2, zz, zz + 0.035, bevel=0.002, seg=1))
    B.add('teak', K._box(-w / 2, w / 2, -d / 2, d / 2, 0.0, 0.012, bevel=0.002, seg=1))
    for cx in (-w / 2, w / 2):
        for cy in (-d / 2, d / 2): B.add('teak', K._box(cx - 0.012, cx + 0.012, cy - 0.012, cy + 0.012, 0.0, h, bevel=0.002, seg=1))
    for o in B.flush(None, PFX + name, {'teak': teak}):
        o.matrix_world = _T(p.x, p.y, z) @ _RZ(R.yaw()) @ o.matrix_world; parts.append(o)
    PB = bmesh.new(); rr = 0.034 if fill == 'onion' else 0.032; n = 0                     # produce heaped inside (onions / potatoes)
    for i in range(int((w - 0.04) / (2 * rr))):
        for j in range(int((d - 0.04) / (2 * rr))):
            for layer in range(2):
                if layer and rng.random() < 0.5: continue
                q = bmesh.new(); bmesh.ops.create_uvsphere(q, u_segments=12, v_segments=8, radius=rr * rng.uniform(0.85, 1.05))
                bmesh.ops.scale(q, vec=(1, 1, 0.85 if fill == 'onion' else 0.7), verts=q.verts)
                bmesh.ops.translate(q, vec=(-w / 2 + 0.02 + rr + i * 2 * rr + layer * rr * 0.6, -d / 2 + 0.02 + rr + j * 2 * rr + layer * rr * 0.5, h - 0.07 + layer * rr * 1.3 + rr), verts=q.verts)
                me = bpy.data.meshes.new('_t'); q.to_mesh(me); q.free(); PB.from_mesh(me); bpy.data.meshes.remove(me); n += 1
    po = obj_from_bm(PFX + name + ' ' + fill, PB, M[fill]); smooth(po, 80); po.matrix_world = _T(p.x, p.y, z) @ _RZ(R.yaw()); parts.append(po)
    PLACED.append((PFX + name, p.x, p.y, z))

BOT_N = [0]
def bottle(parts, M, R, u, z, r, h, name):
    p = R.w(u, R.d / 2, 0); g = VB.m_clear_glass('V7 jar glass', '#eef3ef', 0.03); BOT_N[0] += 1
    if BOT_N[0] > 2:                                                 # max two glass oil bottles; the third is a brass lota
        o = V7._lathe_obj(PFX + name + ' brass lota', [(0.0, 0.0), (r * 1.2, 0.0), (r * 1.7, h * 0.18), (r * 1.75, h * 0.3), (r * 1.3, h * 0.45), (r * 0.8, h * 0.52),
                                                        (r * 1.0, h * 0.58), (r * 0.95, h * 0.6), (0.0, h * 0.6)], M['bronze'], 48)
        o.location = (p.x, p.y, z); _add(parts, o, p.x, p.y, z); return
    prof = [(0.0, 0.0), (r, 0.0), (r + 0.001, 0.004), (r + 0.001, h * 0.62), (r * 0.45, h * 0.80), (r * 0.36, h * 0.86), (r * 0.36, h), (r * 0.32, h), (r * 0.32, h * 0.86),
            (r * 0.42, h * 0.80), (r - 0.002, h * 0.62), (r - 0.002, 0.005), (0.0, 0.005)]
    o = V7._lathe_obj(PFX + name + ' glass', prof, g, 32); o.location = (p.x, p.y, z); _add(parts, o, p.x, p.y, z)
    parts.append(C.cyl(PFX + name + ' oil', r - 0.004, h * 0.55, (p.x, p.y, z + 0.006 + h * 0.275), M['oil'], segments=24))
    parts.append(C.cyl(PFX + name + ' cork', r * 0.33, 0.03, (p.x, p.y, z + h + 0.008), M['cork'], segments=16, bevel=0.002))

def crock(parts, M, R, u, z, r, h, m, name, lid=True):
    p = R.w(u, R.d / 2, 0); q = random.Random(name); b, nk = q.uniform(0.2, 0.55), q.uniform(0.7, 0.88)
    o = V7._lathe_obj(PFX + name, [(0.0, 0.0), (r * q.uniform(0.7, 0.9), 0.0), (r, h * b), (r * q.uniform(0.9, 1.0), h * 0.8), (r * nk, h * 0.97), (r * nk, h), (r * (nk - 0.06), h),
                                   (r * (nk - 0.06), h * 0.9), (0.0, h * 0.9)], m, 40)
    o.location = (p.x, p.y, z); _add(parts, o, p.x, p.y, z)
    if lid:
        l = V7._lathe_obj(PFX + name + ' lid', [(0.0, 0.0), (r * (nk + 0.04), 0.0), (r * (nk + 0.04), 0.008), (r * 0.6, 0.016), (0.0, 0.018)], m, 40)   # r8: flat lid, no finial
        l.location = (p.x, p.y, z + h); parts.append(l)

def matka(parts, M, R, u, z, r, h, name):
    p = R.w(u, R.d / 2, 0); prof = [(0.0, 0.0), (r * 0.45, 0.0), (r * 0.8, h * 0.15), (r, h * 0.45), (r * 0.86, h * 0.72), (r * 0.5, h * 0.88), (r * 0.46, h * 0.94), (r * 0.55, h),
                                    (r * 0.5, h), (r * 0.42, h * 0.93), (0.0, h * 0.93)]
    o = V7._lathe_obj(PFX + name, prof, M['terra'], 48); o.location = (p.x, p.y, z); _add(parts, o, p.x, p.y, z)

def degchi(parts, M, R, u, z, r, h, name):
    p = R.w(u, R.d / 2, 0); br = M['bronze']
    prof = [(0.0, 0.0), (r * 0.7, 0.0), (r * 0.95, h * 0.2), (r, h * 0.55), (r * 0.9, h * 0.85), (r * 0.92, h * 0.95), (r * 0.98, h), (r * 0.94, h), (r * 0.86, h * 0.88), (0.0, h * 0.88)]
    o = V7._lathe_obj(PFX + name, prof, br, 48); o.location = (p.x, p.y, z); _add(parts, o, p.x, p.y, z)

def bowls(parts, M, R, u, z, name, m, n=4, r0=0.11):
    p = R.w(u, R.d / 2, 0)
    for k in range(n):
        r = r0 - 0.012 * k; o = V7._bowl(PFX + '%s %d' % (name, k), r, 0.05 - 0.002 * k, m); o.location = (p.x, p.y, z + k * 0.024)
        (_add(parts, o, p.x, p.y, z) if k == 0 else parts.append(o))

def linen(parts, M, R, u, z, name, n=4, w=0.22, d=0.18):
    p = R.w(u, R.d / 2, 0); ms = [M['linen_c'], M['linen_i'], M['linen_c'], M['linen_r'], M['linen_c']]; zz = z
    for k in range(n):
        t = 0.022; o = C.box(PFX + '%s %d' % (name, k), (w, d, t), (0, 0, 0), ms[k % len(ms)], bevel=0.008)
        o.matrix_world = _T(p.x, p.y, zz + t / 2) @ _RZ(R.yaw() + (k % 2) * 2 - 1); (_add(parts, o, p.x, p.y, zz) if k == 0 else parts.append(o)); zz += t

def basket(parts, M, R, u, z, w, d, h, fill, name, rng):
    p = R.w(u, R.d / 2, 0); rb = min(R.d / 2 - 0.01, max(w, d) / 2 + 0.004); t = 0.008      # wide stoneware bowl (no cane / wicker here)
    gl = M['cream'] if 'garlic' not in name else M['terra']
    o = V7._lathe_obj(PFX + name + ' stoneware bowl', [(0.0, 0.0), (rb * 0.55, 0.0), (rb * 0.85, h * 0.25), (rb, h * 0.7), (rb, h), (rb - t, h), (rb - t, h * 0.72),
                                                       (rb * 0.84 - t, h * 0.28), (rb * 0.55 - t, t), (0.0, t)], gl, 48)
    o.location = (p.x, p.y, z); _add(parts, o, p.x, p.y, z); w = d = rb * 1.25
    # produce: two loose layers of onions / potatoes / garlic
    B = bmesh.new(); m = M[fill]; rr = {'onion': 0.034, 'potato': 0.032, 'garlic': 0.024}[fill]
    nx, ny = max(1, int((w - 0.03) / (2 * rr))), max(1, int((d - 0.03) / (2 * rr)))
    for layer in range(2):
        for i in range(nx):
            for j in range(ny):
                if layer == 1 and rng.random() < 0.45: continue
                cx = -w / 2 + 0.015 + rr + i * (w - 0.03 - 2 * rr) / max(1, nx - 1) + rng.uniform(-0.006, 0.006) + (rr * 0.5 if layer else 0)
                cy = -d / 2 + 0.015 + rr + j * (d - 0.03 - 2 * rr) / max(1, ny - 1) + rng.uniform(-0.006, 0.006) + (rr * 0.5 if layer else 0)
                mg = rr * (1.4 if fill == 'potato' else 1.05)
                if abs(cx) > w / 2 - 0.012 - mg or abs(cy) > d / 2 - 0.012 - mg: continue
                s = rr * rng.uniform(0.85, 1.1); cz = h - 0.075 + layer * s * 1.35 + s
                q = bmesh.new(); bmesh.ops.create_uvsphere(q, u_segments=14, v_segments=9, radius=1.0)
                sc = (s, s, s * (0.85 if fill != 'potato' else 0.7)) if fill != 'potato' else (s * 1.35, s, s * 0.75)
                bmesh.ops.scale(q, vec=sc, verts=q.verts)
                if fill == 'onion':
                    for v in q.verts:
                        if v.co.z > 0: v.co.x *= 1 - 0.5 * (v.co.z / (s * 0.85)) ** 3; v.co.y *= 1 - 0.5 * (v.co.z / (s * 0.85)) ** 3
                bmesh.ops.rotate(q, cent=(0, 0, 0), matrix=Matrix.Rotation(rng.uniform(0, 6.28), 3, 'Z') @ Matrix.Rotation(rng.uniform(-0.4, 0.4), 3, 'X'), verts=q.verts)
                bmesh.ops.translate(q, vec=(cx, cy, cz), verts=q.verts)
                me = bpy.data.meshes.new('_t'); q.to_mesh(me); q.free(); B.from_mesh(me); bpy.data.meshes.remove(me)
    po = obj_from_bm(PFX + name + ' ' + fill, B, m); smooth(po, 80); po.matrix_world = _T(p.x, p.y, z) @ _RZ(R.yaw()); parts.append(po)

def tin(parts, M, R, u, z, r, h, m, name):
    """enamel storage tin with a fitted lid and a small brass knob"""
    p = R.w(u, R.d / 2, 0)
    o = V7._lathe_obj(PFX + name, [(0.0, 0.0), (r - 0.004, 0.0), (r, 0.004), (r, h - 0.006), (r - 0.002, h), (0.0, h)], m, 48); o.location = (p.x, p.y, z)
    _add(parts, o, p.x, p.y, z)
    l = V7._lathe_obj(PFX + name + ' lid', [(0.0, 0.0), (r + 0.003, 0.0), (r + 0.003, 0.022), (r - 0.004, 0.03), (0.0, 0.032)], m, 48); l.location = (p.x, p.y, z + h - 0.012); parts.append(l)
    # r8: no knob finial on the tins

def spice_tin(parts, M, R, u, z, name):
    """antique-brass masala dabba"""
    p = R.w(u, R.d / 2, 0)
    o = V7._lathe_obj(PFX + name, [(0.0, 0.0), (0.105, 0.0), (0.11, 0.006), (0.11, 0.075), (0.107, 0.08), (0.0, 0.08)], M['bronze'], 48); o.location = (p.x, p.y, z); _add(parts, o, p.x, p.y, z)
    k = V7._lathe_obj(PFX + name + ' knob', [(0.0, 0.0), (0.014, 0.0), (0.012, 0.01), (0.0, 0.016)], M['bronze'], 20); k.location = (p.x, p.y, z + 0.08); parts.append(k)

def toaster(parts, M, R, u, z, name):
    p = R.w(u, R.d / 2, 0); Mx = _T(p.x, p.y, z) @ _RZ(R.yaw()); w, d, h = 0.27, 0.17, 0.19
    B = K._Batch(); B.add('enamel', K._box(-w / 2, w / 2, -d / 2, d / 2, 0.012, h, bevel=0.035, seg=5))
    for sy in (-0.03, 0.03): B.add('dark', K._box(-w / 2 + 0.05, w / 2 - 0.05, sy - 0.012, sy + 0.012, h - 0.004, h + 0.001))
    B.add('bronze', K._box(-w / 2, w / 2, -d / 2, d / 2, 0.0, 0.013, bevel=0.004, seg=2))
    B.add('bronze', K._box(w / 2 - 0.004, w / 2 + 0.012, -0.012, 0.012, h * 0.6, h * 0.68, bevel=0.003, seg=2))
    r = new_root(PFX + name); objs = B.flush(r, PFX + name, {'enamel': M['enamel'], 'dark': M['dark'], 'bronze': M['bronze']})
    for o in objs: o.matrix_world = Mx @ o.matrix_world
    parts.append(r); PLACED.append((objs[0].name, p.x, p.y, z))

def kettle(parts, M, R, u, z, name):
    p = R.w(u, R.d / 2, 0); cu = M['copper']; b = decor._B()
    b.lathe([(0.0, 0.0), (0.085, 0.0), (0.095, 0.03), (0.095, 0.09), (0.075, 0.15), (0.045, 0.17), (0.045, 0.175), (0.0, 0.175)], cu, seg=48)
    b.tube([Vector((0.08, 0, 0.05)), Vector((0.13, 0, 0.10)), Vector((0.16, 0, 0.15))], 0.012, cu, seg=10)
    b.tube([Vector((-0.04, 0, 0.17)), Vector((-0.03, 0, 0.25)), Vector((0.03, 0, 0.25)), Vector((0.04, 0, 0.17))], 0.007, M['bronze'], seg=8)
    b.lathe([(0.0, 0.17), (0.012, 0.17), (0.012, 0.19), (0.0, 0.195)], M['bronze'], seg=16)
    o = b.obj(PFX + name, angle=50)
    for pl in o.data.polygons: pl.use_smooth = True
    o.matrix_world = _T(p.x, p.y, z) @ _RZ(R.yaw() + 300); _add(parts, o, p.x, p.y, z)

def bread_bin(parts, M, R, u, z, name):
    p = R.w(u, R.d / 2, 0); Mx = _T(p.x, p.y, z) @ _RZ(R.yaw()); w, d, h = 0.30, 0.24, 0.19
    B = K._Batch(); B.add('oak', K._box(-w / 2, w / 2, -d / 2, d / 2, 0.0, h, bevel=0.012, seg=3))
    B.add('bronze', K._box(-0.05, 0.05, -d / 2 - 0.012, -d / 2 - 0.002, h * 0.62, h * 0.66, bevel=0.003, seg=2))
    for sx in (-0.045, 0.045): B.add('bronze', K._box(sx - 0.004, sx + 0.004, -d / 2 - 0.004, -d / 2, h * 0.6, h * 0.68))
    r = new_root(PFX + name); objs = B.flush(r, PFX + name, M)
    for o in objs: o.matrix_world = Mx @ o.matrix_world
    parts.append(r); PLACED.append((objs[0].name, p.x, p.y, z))

def board_lean(parts, M, R, u, z, name):
    p = R.w(u, R.d - 0.03, 0); bo = K.wood_material('V7 board oak', 'wood_oak_light', ['oak_veneer_03'], '#b88a58', tile=0.6)
    bm_ = K._prism(K._fillet([(-0.13, 0), (0.13, 0), (0.13, 0.34), (0.035, 0.38), (-0.035, 0.38), (-0.13, 0.34)], [0.02, 0.02, 0.03, 0.01, 0.01, 0.03])[0], 0.0, 0.02, top_r=0.004, bot_r=0.004)
    bm_.transform(_RX(90)); o = obj_from_bm(PFX + name, bm_, bo); smooth(o)
    o.matrix_world = _T(p.x, p.y, z) @ _RZ(R.yaw() + 180) @ _RX(-9); _add(parts, o, p.x, p.y, z)

def build_styling(M, root):
    rng = random.Random(13); parts = []
    G = V7._grain
    g = {'rice': G('V7 rice', '#eee6d6', 1500.0), 'toor': G('V7 toor dal', '#d99a2e', 1200.0), 'rajma': G('V7 rajma', '#6e2a22', 300.0), 'chana': G('V7 chana', '#cfa56e', 350.0),
         'moong': G('V7 green moong', '#6b7a35', 1100.0), 'jaggery': G('V7 jaggery', '#8a5420', 80.0), 'atta': G('v8wp atta', '#e3d3b4', 2000.0),
         'masoor': G('v8wp masoor', '#c2582c', 1100.0), 'poha': G('v8wp poha', '#efe6cf', 500.0), 'tea': G('v8wp assam tea', '#3a2216', 700.0),
         'turmeric': G('v8wp haldi', '#d99a12', 2500.0), 'chilli': G('v8wp chilli', '#9e2a1c', 2500.0), 'cumin': G('v8wp jeera', '#7a5a35', 900.0), 'sugar': G('v8wp sugar', '#f3efe6', 2200.0)}
    # ---------------- W run (faces east)
    basket(parts, M, RW, 6.63, 0.12, 0.28, 0.27, 0.20, 'onion', 'W basket onions', rng)
    basket(parts, M, RW, 6.98, 0.12, 0.28, 0.27, 0.20, 'potato', 'W basket potatoes', rng)
    matka(parts, M, RW, 7.27, 0.12, 0.12, 0.28, 'W matka')
    for k, (u, f) in enumerate(((6.55, 'atta'), (6.725, 'rice'), (6.90, 'sugar'))): jar(parts, M, RW, u, 0.50, 0.075, 0.27, g[f], 'W big jar %d' % k)
    degchi(parts, M, RW, 7.20, 0.50, 0.12, 0.16, 'W brass degchi')
    for k, u in enumerate((6.52, 6.61, 6.70)): bottle(parts, M, RW, u, 0.90, 0.038, 0.24, 'W oil bottle %d' % k)
    for k, (u, f, h) in enumerate(((6.90, 'toor', 0.22), (7.04, 'masoor', 0.19), (7.18, 'chana', 0.16))): jar(parts, M, RW, u, 0.90, 0.06, h, g[f], 'W dal jar %d' % k)
    bowls(parts, M, RW, 6.62, 1.25, 'W bowls', M['cream'])
    for k, (u, f) in enumerate(((6.88, 'poha'), (7.02, 'moong'))): jar(parts, M, RW, u, 1.25, 0.06, 0.21, g[f], 'W jar 125 %d' % k)
    crock(parts, M, RW, 7.25, 1.25, 0.075, 0.18, M['terra'], 'W pickle crock')
    for k, (u, f) in enumerate(((6.54, 'turmeric'), (6.665, 'chilli'), (6.79, 'cumin'), (6.915, 'tea'))): jar(parts, M, RW, u, 1.60, 0.05, 0.15, g[f], 'W spice jar %d' % k)
    crock(parts, M, RW, 7.17, 1.60, 0.07, 0.15, M['cream'], 'W cream crock')
    linen(parts, M, RW, 6.64, 1.90, 'W linen')
    for k, (u, f) in enumerate(((6.93, 'jaggery'), (7.06, 'rajma'))): jar(parts, M, RW, u, 1.90, 0.05, 0.14, g[f], 'W top jar %d' % k)
    # ---------------- back run (faces south)
    basket(parts, M, RB, -5.68, 0.12, 0.36, 0.25, 0.18, 'garlic', 'B basket garlic', rng)
    teak_crate(parts, M, RB, -5.25, 0.12, 0.30, 0.24, 0.20, 'potato', 'B teak crate', rng)
    for k, (u, f) in enumerate(((-5.80, 'rice'), (-5.635, 'atta'), (-5.47, 'toor'))): jar(parts, M, RB, u, 0.50, 0.07, 0.26, g[f], 'B big jar %d' % k)
    bowls(parts, M, RB, -5.20, 0.50, 'B bowls', M['white'], r0=0.12)
    for k, (u, f, h) in enumerate(((-5.83, 'chana', 0.22), (-5.69, 'rajma', 0.22), (-5.55, 'moong', 0.19), (-5.41, 'masoor', 0.19))): jar(parts, M, RB, u, 0.90, 0.058, h, g[f], 'B jar 090 %d' % k)
    crock(parts, M, RB, -5.17, 0.90, 0.08, 0.20, M['terra'], 'B crock 090')
    crock(parts, M, RB, -5.79, 1.25, 0.075, 0.16, M['indigo_glaze'], 'B indigo crock', lid=True)
    bowls(parts, M, RB, -5.52, 1.25, 'B stoneware', M['cream'], n=3, r0=0.10)
    for k, (u, f) in enumerate(((-5.27, 'sugar'), (-5.14, 'tea'))): jar(parts, M, RB, u, 1.25, 0.055, 0.20, g[f], 'B jar 125 %d' % k)
    for k, (u, f) in enumerate(((-5.84, 'cumin'), (-5.715, 'chilli'), (-5.59, 'turmeric'), (-5.465, 'jaggery'))): jar(parts, M, RB, u, 1.60, 0.05, 0.15, g[f], 'B spice jar %d' % k)
    spice_tin(parts, M, RB, -5.20, 1.60, 'B masala dabba')
    for k, (u, f) in enumerate(((-5.82, 'poha'), (-5.69, 'moong'))): jar(parts, M, RB, u, 1.90, 0.05, 0.14, g[f], 'B top jar %d' % k)
    linen(parts, M, RB, -5.28, 1.90, 'B linen', n=3)
    # ---------------- E run (faces west): appliance ledge + spice shelf
    toaster(parts, M, RE, -6.62, TOPZ, 'E toaster')
    teak_crate(parts, M, RE, -7.20, TOPZ, 0.30, 0.24, 0.16, 'onion', 'E teak crate onions', rng)      # r5: replaces the blank bread bin
    for k, (u, f) in enumerate(((-7.30, 'turmeric'), (-7.20, 'chilli'), (-7.10, 'cumin'), (-6.90, 'tea'), (-6.80, 'masoor'), (-6.70, 'moong'))):
        jar(parts, M, RE, u, 1.41, 0.038, 0.10, g[f], 'E spice jar %d' % k)
    for k, (u, f) in enumerate(((-7.25, 'rice'), (-7.12, 'poha'), (-6.99, 'sugar'))): jar(parts, M, RE, u, 1.60, 0.05, 0.16, g[f], 'E jar 160 %d' % k)
    crock(parts, M, RE, -6.66, 1.60, 0.07, 0.15, M['terra'], 'E crock 160')
    bowls(parts, M, RE, -7.12, 1.90, 'E bowls', M['white'], n=3, r0=0.10)
    jar(parts, M, RE, -6.80, 1.90, 0.05, 0.14, g['jaggery'], 'E top jar 0'); jar(parts, M, RE, -6.67, 1.90, 0.05, 0.14, g['rajma'], 'E top jar 1')
    # ---------------- hero colours in the pantry: enamel tins (saffron x2, indigo x1; + the indigo crock on the back run)
    tin(parts, M, RE, -7.31, 1.90, 0.060, 0.15, M['saffron_en'], 'E saffron tin')
    tin(parts, M, RB, -5.50, 1.90, 0.065, 0.14, M['saffron_en'], 'B saffron tin')
    tin(parts, M, RW, 7.31, 1.60, 0.060, 0.17, M['indigo_en'], 'W indigo tin')
    # ---------------- wet kitchen: indigo + saffron hand-block dhurrie runner in the 0.91 m aisle (replaces the v7 cream runner)
    rug = soft.make_rug(PFX + 'indigo saffron dhurrie runner', 1.75, 0.66, pattern='dhurrie',
                        colors=['#efe5d0', INDIGO, SAFFRON, '#f3ead6', '#1e2a52', '#c8812a'], seed=23)
    rug.location = ((WX0 + WX1) / 2, RUNNER_Y, 0.0); parts.append(rug)
    # ---------------- wet kitchen side: brass hook rail + linen towels on the partition, east of the arch
    xr0, xr1, zr = -4.92, -4.66, 1.50; yr = PY0 - 0.035                 # r5: >= 150 mm off the pantry arch reveal (x -5.079)
    B = K._Batch(); B.add('bronze', K._sweep([Vector((xr0, yr, zr)), Vector((xr1, yr, zr))], 0.007, 12))
    for x in (xr0 + 0.02, xr1 - 0.02):
        B.add('bronze', K._sweep([Vector((x, PY0 - 0.001, zr)), Vector((x, yr, zr))], 0.005, 10))
        B.add('bronze', K._lathe([(0.0, 0.0), (0.018, 0.0), (0.018, 0.004), (0.0, 0.006)], 20), _T(x, PY0, zr) @ _RX(90))
    tw = B.flush(root, PFX + 'towel rail', M)
    for k, (xc, m) in enumerate(((-4.85, M['print_s']), (-4.73, M['print_i']))):        # hand-block print tea towels (hero colours)
        tb = bmesh.new(); w_, L_ = 0.11, 0.40
        for side, dy in ((1, -0.009), (-1, 0.009)):                                     # folded over the rail: two leaves
            q = K._box(-w_ / 2, w_ / 2, dy - 0.003, dy + 0.003, -L_ * (0.95 if side > 0 else 0.75), -0.004, bevel=0.002, seg=1)
            me = bpy.data.meshes.new('_t'); q.to_mesh(me); q.free(); tb.from_mesh(me); bpy.data.meshes.remove(me)
        q = bmesh.new(); bmesh.ops.create_cone(q, cap_ends=False, segments=16, radius1=0.0105, radius2=0.0105, depth=w_)
        bmesh.ops.rotate(q, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'Y'), verts=q.verts)
        me = bpy.data.meshes.new('_t'); q.to_mesh(me); q.free(); tb.from_mesh(me); bpy.data.meshes.remove(me)
        o = obj_from_bm(PFX + 'towel %d' % k, tb, m); smooth(o, 60); o.matrix_world = _T(xc, yr, zr); parts.append(o)
    REP['created'] += [o.name for o in tw]
    # ---------------- brass flush globe on the pantry ceiling (motion-sensor switched)
    x, y = (AR0 + AR1) / 2, (PY1 + WY1) / 2 + 0.0
    # r8: antique-brass gallery ring (280 mm) with a recessed cream opal lens (no flat white disc); emitter -35 %
    lens = mat('v8wp brass fitting cream opal lens', '#f3e6cc', 0.5, Emission_Color='#ffcf9a', Emission_Strength=0.6)
    gl = [V7._lathe_obj(PFX + 'brass ceiling fitting ring', [(0.0, 0.0), (0.14, 0.0), (0.14, -0.012), (0.135, -0.06), (0.128, -0.065), (0.122, -0.06),
                                                             (0.122, -0.015), (0.0, -0.015)], M['bronze'], 64),
          C.cyl(PFX + 'brass ceiling fitting lens', 0.118, 0.004, (0, 0, 0), lens, segments=64)]
    gl[0].location = (x, y, H); gl[1].location = (x, y, H - 0.045); gl[1].visible_shadow = False
    li = VB._light(PFX + 'flush globe lamp', 'POINT', (x, y, H - 0.03), 14.3, size=0.05); li.visible_camera = False; gl.append(li)
    li.data.use_temperature = True; li.data.temperature = 2700; li.data.color = (1, 1, 1)
    gr = VB._root(PFX + 'flush globe', gl); parts.append(gr)
    sty = new_root(PFX + 'styling'); adopt(sty, *[q for q in parts if q.parent is None]); adopt(root, sty)
    REP['created'] += [q.name for q in C.family(sty)]
    LOG('v8wp: styling: %d objects' % len(C.family(sty)))

# ================================================================================================ checks
def check(tol=0.006):
    """BVH overlaps of the new joinery / partitions against the room shell and the kept v7 fit-out; supports under free-standing items"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); out = {'intersections': [], 'floating': [], 'supports': {}}
    def tree(o):
        bm = bmesh.new(); bm.from_object(o, dg); bm.transform(o.matrix_world); bmesh.ops.triangulate(bm, faces=bm.faces)
        return BVHTree.FromBMesh(bm), bm
    mine = [o for o in bpy.data.objects if o.name.startswith(PFX) and o.type == 'MESH' and ('joinery' in o.name or 'partition' in o.name or 'tall unit' in o.name or 'jaali' in o.name or 'wet uppers' in o.name)]
    def region(o):
        cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
        return max(c.x for c in cs) > -6.45 and min(c.x for c in cs) < -3.70 and max(c.y for c in cs) > 5.3 and min(c.y for c in cs) < 7.45
    others = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith(PFX) and o.name not in ('Walls', 'Floor', 'Floor slab', 'Ceilings')
              and o.data.polygons and region(o)]
    T = {}
    for o in mine + others: T[o.name] = tree(o)
    for a in mine:
        for b in others:
            n = len(T[a.name][0].overlap(T[b.name][0]))
            if n: out['intersections'].append((a.name, b.name, n))
    for i, a in enumerate(mine):
        for b in mine[i + 1:]:
            n = len(T[a.name][0].overlap(T[b.name][0]))
            if n: out.setdefault('internal_contacts', []).append((a.name, b.name, n))
    sup_names = [o.name for o in mine]
    for name, x, y, z in PLACED:
        best = None
        for sn in sup_names:
            loc, nrm, idx, dist = T[sn][0].ray_cast(Vector((x, y, z + 0.004)), Vector((0, 0, -1)), 0.004 + 0.05)
            if loc is not None and (best is None or dist < best[1]): best = (sn, dist)
        if best is None or abs(best[1] - 0.004) > tol: out['floating'].append((name, round(x, 3), round(y, 3), round(z, 4), best))
        else: out['supports'][best[0]] = out['supports'].get(best[0], 0) + 1
    for t, bm in T.values(): bm.free()
    # clearances
    out['clearances'] = {'pantry aisle (W run face -> E run face)': round(ERX - WRX, 3), 'pantry aisle at ledge': round(ERX - 0.015 - WRX, 3),
                         'U internal width': round(PEX0 - WX0, 3), 'U internal depth': round(WY1 - PY1, 3), 'arch clear': round(AR1 - AR0, 3),
                         'wet kitchen aisle worktop -> partition': round(PY0 - YT, 3), 'worktop -> tall unit': round(6.797 - YT, 3),
                         'kitchen opening y': '5.792..6.710 (unchanged)', 'utility door lining y': '5.473..6.307'}
    return out

# ================================================================================================ entry
def utility_warmth(root):
    """the Utility is the focal centre of the wet-kitchen view through the moved door: terracotta tile floor (same as the wet kitchen, object
    slot) and a 2700 K antique-brass ceiling cylinder so it reads warm, not daylight-blue"""
    fl = bpy.data.objects.get('Floor Utility / Drying'); terra = bpy.data.materials.get('PBR Floor terra')
    if fl and terra:
        for sl in fl.material_slots: sl.link = 'OBJECT'; sl.material = terra
        REP['modified'].append('Floor Utility / Drying -> PBR Floor terra (object slot)')
    cyl = V7._brass_cylinder(PFX + 'utility brass ceiling cylinder', -7.10, 6.10, energy=120.0, spot=120)
    for q in C.family(cyl):
        if q.type == 'LIGHT': q.visible_camera = False
    fl_ = VB._light(PFX + 'utility warm fill', 'AREA', (-6.85, 5.95, 2.55), 40.0, aim=(-6.7, 5.8, 0.6), sx=0.6, sy=0.3)   # warms the leaf + floor
    fl_.visible_camera = False; fl_.visible_glossy = False
    adopt(root, cyl, fl_); REP['created'] += [cyl.name, fl_.name]

def build_door_stop(root):
    """floor-mounted antique-brass dome stop on the Utility floor on the leaf's leading face, 0.62 m from the hinge: holds the leaf at UPARK
    so it never reaches the washer under the Utility window"""
    pv = PIVOT[0] or Vector((-6.403, 5.473, 0)); a = math.radians(UPARK)
    d = Vector((-math.sin(a), math.cos(a) if UHINGE < 0 else -math.cos(a), 0))               # leaf direction from the hinge
    n = Vector((d.y, -d.x, 0)) if UHINGE < 0 else Vector((-d.y, d.x, 0))                   # leading-face normal (opening direction)
    lf = bpy.data.objects.get(DOOR + ' leaf'); ext = 0.036
    if lf: ext = max((lf.matrix_world @ v.co - pv).dot(n) for v in lf.data.vertices)        # leading-face extent of the real leaf mesh
    c = pv + d * 0.62 + n * (ext + 0.031)                                                     # dome (r 30) 1 mm off the leading face, 0.62 m out
    ab = V7.m_antique_brass(); rub = mat('v8wp door stop rubber', '#2a2622', 0.7); sx, sy = c.x, c.y
    d = V7._lathe_obj(PFX + 'utility door stop dome', [(0.0, 0.0), (0.03, 0.0), (0.03, 0.004), (0.024, 0.018), (0.016, 0.026), (0.0, 0.028)], ab, 40)
    d.location = (sx, sy, 0.0)
    b = C.cyl(PFX + 'utility door stop buffer', 0.013, 0.012, (sx, sy, 0.033), rub, segments=24, bevel=0.003)
    adopt(root, d, b); REP['created'] += [d.name, b.name]; PLACED.append((d.name, sx, sy, 0.0))

def apply(log=print):
    global LOG; LOG = log
    sc = bpy.context.scene; PLACED.clear(); JAR_N[0] = 0; BOT_N[0] = 0
    for k in ('removed', 'moved', 'modified', 'created'): REP[k] = []
    for o in [o for o in bpy.data.objects if o.name.startswith(PFX)]: bpy.data.objects.remove(o, do_unlink=True)
    if not sc.get('v8_walkin_pantry_moved'):
        for n in REMOVE: _kill(n)
        _rebuild_utility_wall(); _move_door(); _move_runner(); sc['v8_walkin_pantry_moved'] = 1
    if not sc.get('v8_walkin_pantry_uppers'): _strip_v7_uppers(); sc['v8_walkin_pantry_uppers'] = 1
    M = _mats(); coll = _coll(); root = new_root(PFX + 'Walk-in pantry (root)'); _plaster_lining(M)
    build_partition(M, root); build_joinery(M, root); build_tall_unit(M, root); build_skirting(M, root); build_wet_uppers(M, root); build_styling(M, root); build_door_stop(root); utility_warmth(root)
    V7._link(root, coll); REP['created'].insert(0, root.name)
    for q in C.family(root):
        if q.type == 'LIGHT': q.data.use_temperature = True; q.data.temperature = 2700; q.data.color = (1, 1, 1)
        if q.type == 'LIGHT' and q.data.type in ('SPOT', 'POINT'): q.visible_camera = False      # glow from lenses / globes, never an LED point
    bpy.context.view_layer.update(); sc['v8_walkin_pantry_applied'] = 1
    REP['created'] = sorted(set(REP['created']))
    LOG('v8wp: created %d objects' % len(REP['created']))
    return REP

def main(argv):
    argv = argv[argv.index('--') + 1:] if '--' in argv else argv[1:]
    if len(argv) < 2: print('usage: python3 v8_walkin_pantry.py in.blend out.blend [--nosave]'); return 2
    src, dst = argv[0], argv[1]
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src))
    rep = apply(); rep['check'] = check()
    if '--nosave' not in argv: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(dst), compress=False); print('saved', dst)
    with open(os.path.join(_HERE, 'v8_walkin_pantry.json'), 'w') as f: json.dump(rep, f, indent=1)
    print(json.dumps({k: v for k, v in rep.items() if k != 'created'}, indent=1)); print('created', len(rep['created']), 'objects')
    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv))
