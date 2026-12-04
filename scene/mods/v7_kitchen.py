"""v7 KITCHEN: wet-kitchen rebuild in the client's reference style (cc0d4e24), a built-in floor-to-ceiling pantry, a large plaster arch at
the dining -> kitchen entrance and a matching arch at the mouth of the Bedroom 1 / 2 passage.

    python3 v7_kitchen.py            # opens out/v5.blend, applies, saves out/v7.blend (v5.blend is never written)
    import v7_kitchen; v7_kitchen.apply(log=print)

Plan (Blender metres; wet kitchen x -6.289..-3.769, y 4.797..7.397, ceiling 2.9):
  - SOUTH wall = cooking wall: warm mid-oak slim-shaker base run with long aged-brass bar pulls, honed calacatta-viola marble top (4 cm),
    fireclay undermount sink + brass gooseneck tap (west), 4-burner brass/cast-iron hob under a rounded limewash chimney hood (centre),
    brass pot filler, deep olive/sage handmade zellige from the worktop to the ceiling, chunky floating oak shelves either side of the hood
    (no wall units), sparse styling (stoneware bowls, vase, crock, trailing pothos, two boards, limes), brass swing-arm sconce.
  - NORTH wall = BUILT-IN PANTRY: wall-to-wall, floor-to-ceiling oak (plinth, tall doors + top doors, scribe rail to the ceiling), the east
    bay open as a larder (oak shelves, glass jars of grains/pulses, seagrass baskets). Aisle between worktop edge and pantry 1.36 m.
  - recessed downlights, hood lights, faded rose/terracotta vintage runner.
  - KITCHEN ARCH: a new 18 cm plaster wall on the dining/kitchen line (y 3.948..4.128) with piers x -3.469..-2.84 and 0.50..1.036 and a
    3.34 m semi-elliptical arch (spring 1.85, crown 2.55) with 3 cm rounded arrises; 'Dining – beam plate.001' (which it swallows) removed.
  - PASSAGE ARCH: the two 10 cm wall posts at the passage mouth (x -3.569..-3.469) are cut out of 'Walls' and replaced by one 12.5 cm
    plaster piece (flush with the finish layers) holding a 1.53 m semicircular arch (spring 1.90, crown 2.665) with rounded arrises.
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)
import common as C
from common import mat, col, P, obj_from_bm, smooth, finish, new_root, adopt
import kitchen as K
import decor, soft
import v5_baths as VB
from decor import _N, _math, _mixc, _ramp, _noise, _bump

S = C.S
H = 2.9
WX0, WY0, WX1, WY1 = -6.289, 4.797, -3.769, 7.397          # wet kitchen inner faces
TOP0, TOPZ = 0.87, 0.91                                     # worktop underside / top
DEPTH = 0.62                                                # base run depth to door faces
YF = WY0 + DEPTH                                            # 5.417 door faces
YT = WY0 + 0.64                                             # worktop front edge
TILE_T = 0.012; YTILE = WY0 + TILE_T                        # zellige face
HOOD_CX, HOOD_W = -5.029, 0.94
SINK_CX, SINK_CY, SINK_W, SINK_D = -5.989, 5.10, 0.48, 0.40
HOB_CX, HOB_CY = -5.029, 5.11
PDEP = 0.60; PYF = WY1 - PDEP                               # pantry door faces 6.797
SH_Z = (1.48, 1.98); SH_T = 0.055; SH_D = 0.26              # shelf undersides, thickness, depth
REMOVE = ['Wet Kitchen – Counter #59', 'Wet Kitchen – Counter #60', 'Wet Kitchen – Decor', 'Wet Kitchen – Light', 'Wet Kitchen – Light fixture',
          'Dining – beam plate.001']
WARM = (1.0, 0.76, 0.54)
LOG = print

def _T(x=0, y=0, z=0): return Matrix.Translation((x, y, z))
def _RZ(d): return Matrix.Rotation(math.radians(d), 4, 'Z')
def _RX(d): return Matrix.Rotation(math.radians(d), 4, 'X')
def _coll(name):
    c = bpy.data.collections.get(name)
    if not c: c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c
def _link(o, c):
    for u in list(o.users_collection): u.objects.unlink(o)
    c.objects.link(o)
    for ch in o.children: _link(ch, c)
def _kill(name):
    o = bpy.data.objects.get(name)
    if not o: LOG('v7: (missing)', name); return
    for q in C.family(o)[::-1]: bpy.data.objects.remove(q, do_unlink=True)
    LOG('v7: removed', name)

# ================================================================================================ materials
SAGE = '#a0b197'
def m_terrazzo():
    """honed cream terrazzo / granite-look: cream #e8e2d6 ground with grey, taupe and brown chips of two sizes"""
    m = bpy.data.materials.get('V7 cream terrazzo')
    if m: return m
    m, nt, p = VB._new('V7 cream terrazzo'); L = nt.links.new; vec = VB._wpos(nt)
    c = (*col('#e8e2d6'),)
    c = _mixc(nt, _math(nt, 'MULTIPLY', _noise(nt, vec, 4.0, 3.0), 0.25), c, col('#ddd5c6'))
    for sc, thr, pal, seed in ((95.0, 0.20, ['#8c8a86', '#6e5a48', '#a89580', '#4f4a46'], 1.7), (330.0, 0.17, ['#9a948c', '#7a6552', '#c2b6a4', '#5a534d'], 4.3)):
        vo = _N(nt, 'TexVoronoi', Scale=sc, Randomness=1.0); L(VB._vadd(nt, vec, (seed, seed * 0.7, seed * 1.3)), vo.inputs['Vector'])
        wn = _N(nt, 'TexWhiteNoise', _noise_dimensions='3D'); L(vo.outputs['Position'], wn.inputs['Vector'])
        chip = _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', thr, thr - 0.04, vo.outputs['Distance']), _math(nt, 'GREATER_THAN', wn.outputs['Value'], 0.45))
        cc = _ramp(nt, _math(nt, 'FRACT', _math(nt, 'MULTIPLY', wn.outputs['Value'], 7.0)), [(0.0, col(pal[0])), (0.33, col(pal[1])), (0.66, col(pal[2])), (1.0, col(pal[3]))], 'CONSTANT')
        c = _mixc(nt, chip, c, cc)
    L(c, p.inputs['Base Color']); L(_math(nt, 'MULTIPLY_ADD', _noise(nt, vec, 30.0, 2.0), 0.08, 0.30), p.inputs['Roughness'])
    p.inputs['Coat Weight'].default_value = 0.1; p.inputs['Coat Roughness'].default_value = 0.25
    L(_bump(nt, _noise(nt, vec, 300.0, 2.0), 0.03, 0.0003), p.inputs['Normal']); return m

def _mats():
    M = K._materials()
    M['sage'] = K.lacquer_material('V7 sage satin', SAGE, 0.38)
    M['sage_in'] = mat('V7 sage interior', '#c3cbb8', 0.6)
    M['plinth'] = mat('V7 sage plinth', '#7f8f78', 0.6)
    M['oak'] = K.wood_material('V7 mid oak', 'wood_oak_mid', ['oak_veneer_01', 'oak_veneer_03'], '#a2703f', tile=1.0, rough_mul=0.95, rough_add=0.12)
    M['terrazzo'] = m_terrazzo()
    M['bronze'] = VB.m_brass(); M['brass'] = M['bronze']; M['steel'] = M['bronze']; M['steel_satin'] = M['bronze']
    M['ceramic'] = mat('V7 fireclay', '#f3efe7', 0.12, Coat_Weight=0.6, Coat_Roughness=0.05)
    M['copper'] = K.metal_material('V7 aged copper', (0.80, 0.42, 0.27), rough=0.3, rough_var=0.08)
    M['pane'] = VB.m_clear_glass('V7 cabinet glass', '#f2f6f2', 0.01)
    M['spot'] = mat('V7 hood light lens', '#fff2dc', 0.4, Emission_Color='#ffc58a', Emission_Strength=8.0)
    return M


# ================================================================================================ joinery helpers
GAP = 0.003
def _front(B, F, x0, x1, z0, z1, yf, pull=None, side=1, plen=None, pz=None, shaker=True, frame=0.042):
    """slim-shaker oak front between local x0..x1, z0..z1 of frame F (face on y = yf looking local -Y).
    pull: None | 'h' (horizontal bar, centred, near the top) | 'v' (vertical bar on the side `side` = +1 / -1 of the front)"""
    w, h = x1 - x0 - GAP, z1 - z0; D = F @ _T((x0 + x1) / 2, yf, z0)
    B.add('oak', K._door(w, h, frame=frame, shaker=shaker and h > 0.12 and w > 0.12, grain=True), D)
    if pull == 'h':
        Lb = plen or min(0.34, w - 0.14); zc = pz if pz is not None else (h - 0.055 if h > 0.25 else h / 2)
        K._bar_handle(B, D, (-Lb / 2, 0, zc), (Lb / 2, 0, zc), (0, -1, 0), r=0.0062, standoff=0.03, inset=0.028, key='brass')
    elif pull == 'v':
        Lb = plen or 0.24; xs = side * (w / 2 - 0.045); zc = pz if pz is not None else h - 0.06 - Lb / 2
        K._bar_handle(B, D, (xs, 0, zc - Lb / 2), (xs, 0, zc + Lb / 2), (0, -1, 0), r=0.0062, standoff=0.03, inset=0.028, key='brass')

def _drawers3(B, F, x0, x1, yf, top=0.14):
    zt = K.F1 - top; hm = (zt - GAP - K.F0 - GAP) / 2
    _front(B, F, x0, x1, zt, K.F1, yf, 'h'); _front(B, F, x0, x1, K.F0 + hm + GAP, zt - GAP, yf, 'h'); _front(B, F, x0, x1, K.F0, K.F0 + hm, yf, 'h')

def _prism_wall(name, outer, t0, t1, axis, opening_idx, mats_fn, bevel=0.03, seg=4):
    """extrude a (u, z) polygon between t0 and t1 along the wall's thickness axis ('y': u = x, t = y | 'x': u = y, t = x) and round the
    arrises of the opening outline (polygon edges whose start index is in opening_idx) on both faces. mats_fn(normal) -> material index"""
    def W(u, z, t): return (u, t, z) if axis == 'y' else (t, u, z)
    bm = bmesh.new(); a = [bm.verts.new(W(u, z, t0)) for u, z in outer]; b = [bm.verts.new(W(u, z, t1)) for u, z in outer]; n = len(outer)
    bm.faces.new(a); bm.faces.new(b[::-1])
    for i in range(n): bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    es = [bm.edges.get((s[i], s[(i + 1) % n])) for s in (a, b) for i in opening_idx]
    bmesh.ops.bevel(bm, geom=[e for e in es if e], offset=bevel, segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4], quad_method='BEAUTY', ngon_method='EAR_CLIP')
    bm.normal_update()
    for f in bm.faces: f.material_index = mats_fn(f.normal); f.smooth = True
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    try: me.set_sharp_from_angle(angle=math.radians(35))
    except Exception: pass
    return o

def _arch_outline(u0, u1, a, b, spring, rise, z0=-0.01, zt=H, n=56):
    """U-shaped wall elevation: outer u0..u1 x z0..zt with an opening a..b (jambs to `spring`, semi-elliptical head of `rise`).
    -> (points CCW, indices of the opening edges)"""
    c, hw = (a + b) / 2, (b - a) / 2
    head = [(c - hw * math.cos(math.pi * i / n), spring + rise * math.sin(math.pi * i / n)) for i in range(n + 1)]
    pts = [(u0, z0), (a, z0)] + head + [(b, z0), (u1, z0), (u1, zt), (u0, zt)]
    # CCW in (u, z): the outline above goes u0 -> a along the floor, then up the jamb and over the head: that is clockwise for the opening,
    # i.e. the solid stays on the left -> CCW overall
    return pts, list(range(1, 1 + len(head) + 1))

# ================================================================================================ arches
def build_kitchen_arch():
    st = _coll('Structure'); md = bpy.data.materials['Plaster Paint Dining']; mk = bpy.data.materials['Plaster Paint Kitchen']
    A, Bx, SPR, RISE = -2.84, 0.50, 1.85, 0.70
    pts, op = _arch_outline(-3.52, 0.80, A, Bx, SPR, RISE)
    o = _prism_wall('Kitchen arch wall', pts, 3.948, 4.128, 'y', op, lambda nn: 1 if nn.y > 0.5 else 0)
    o.data.materials.append(md); o.data.materials.append(mk)
    # short return that carries the east wall (x 0.781..1.036, which ends at y 4.017) down to the arch wall's dining face
    bm = K._box(0.79, 1.036, 3.948, 4.017, -0.01, H); r = obj_from_bm('Kitchen arch wall east return', bm)
    r.data.materials.append(md); r.data.materials.append(bpy.data.materials['Plaster Paint Foyer'])
    for f in r.data.polygons: f.material_index = 1 if f.normal.x > 0.5 else 0
    for q in (o, r): _link(q, st)
    LOG('v7: kitchen arch: opening x', A, '..', Bx, '(%.2f m), spring %.2f, crown %.2f, wall y 3.948..4.128' % (Bx - A, SPR, SPR + RISE))
    return o

def _cut_wall_posts(regions):
    """delete the separate box islands of 'Walls' lying inside the given (x0, y0, x1, y1) regions"""
    o = bpy.data.objects['Walls']; M = o.matrix_world; bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    seen = set(); kill = []; tol = 0.003
    for f in bm.faces:
        if f.index in seen: continue
        isl = []; stack = [f]; seen.add(f.index)
        while stack:
            g = stack.pop(); isl.append(g)
            for v in g.verts:
                for h in v.link_faces:
                    if h.index not in seen: seen.add(h.index); stack.append(h)
        P_ = [M @ v.co for g in isl for v in g.verts]
        lo = (min(p.x for p in P_), min(p.y for p in P_)); hi = (max(p.x for p in P_), max(p.y for p in P_))
        for x0, y0, x1, y1 in regions:
            if lo[0] > x0 - tol and lo[1] > y0 - tol and hi[0] < x1 + tol and hi[1] < y1 + tol: kill += isl; break
    LOG('v7: Walls: deleting', len(kill), 'faces of the passage-mouth posts')
    bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data); bm.free(); o.data.update()
    return len(kill)

def build_passage_arch():
    st = _coll('Structure')
    n = _cut_wall_posts([(-3.569, -0.383, -3.469, -0.283), (-3.569, -2.013, -3.469, -1.913)])
    if n == 0: LOG('v7: WARNING passage posts not found')
    A, Bx = -1.913, -0.383; R = (Bx - A) / 2; SPR = 1.90
    pts, op = _arch_outline(-2.013, -0.283, A, Bx, SPR, R)
    o = _prism_wall('Passage arch wall', pts, -3.569, -3.444, 'x', op, lambda nn: 0 if nn.x < -0.5 else 1)
    o.data.materials.append(bpy.data.materials['Plaster Paint Passage & Linen']); o.data.materials.append(bpy.data.materials['Plaster Paint Dining'])
    _link(o, st)
    # the wall sconce sat on the old post end: move it just inside the passage, on the bedroom-1 wall clear of the arch and the door lining
    sc = bpy.data.objects.get('Passage & Linen – Wall sconce #89'); lamp = bpy.data.objects.get('Lamp 17')
    lin = bpy.data.objects.get('Door Bed 1 – Passage & Linen lining')
    if sc:
        lo, hi = C.bounds([lin]) if lin else (None, Vector((-3.75, 0, 0)))
        nx = (hi.x - 0.003 + (-3.569)) / 2 if lin else -3.66; dx = nx - sc.matrix_world.translation.x
        sc.location.x += dx
        if lamp: lamp.location.x += dx
        LOG('v7: passage sconce moved by dx %.3f to x %.3f (door lining ends at %.3f)' % (dx, nx, hi.x))
    pl = bpy.data.objects.get('Family Lounge – Plant #136')
    if pl: pl.location.y -= 0.06; pl.location.x += 0.04
    LOG('v7: passage arch: opening y', A, '..', Bx, '(%.2f m), spring %.2f, crown %.3f' % (Bx - A, SPR, SPR + R))
    return o

# ================================================================================================ wet kitchen
def _lathe_obj(name, prof, m, seg=40):
    b = decor._B(); b.lathe(prof, m, seg=seg); o = b.obj(name, angle=50)
    for pl in o.data.polygons: pl.use_smooth = True
    return o
def _bowl(name, r, h, m, t=0.006, foot=0.4):
    rf = r * foot
    prof = [(0.0, 0.0), (rf, 0.0), (rf, 0.008), (r * 0.75, h * 0.35), (r * 0.95, h * 0.8), (r, h), (r - t, h), (r * 0.94 - t, h * 0.78), (r * 0.72 - t, h * 0.33), (rf - t, 0.008 + t), (0.0, 0.008 + t)]
    return _lathe_obj(name, prof, m)
def _jar(parts, name, x, y, z, r, h, fill, fill_m, lid_m):
    g = VB.m_clear_glass('V7 jar glass', '#eef3ef', 0.03)
    o = _lathe_obj(name + ' glass', [(0.0, 0.0), (r, 0.0), (r + 0.002, 0.004), (r + 0.002, h), (r - 0.002, h), (r - 0.002, 0.006), (0.0, 0.006)], g, 36); o.location = (x, y, z); parts.append(o)
    f = C.cyl(name + ' contents', r - 0.004, h * fill, (x, y, z + 0.006 + h * fill / 2), fill_m, segments=28); parts.append(f)
    l = C.cyl(name + ' lid', r + 0.006, 0.022, (x, y, z + h + 0.011), lid_m, segments=32, bevel=0.004); parts.append(l)
def _grain(name, hexc, scale=900.0):
    m = bpy.data.materials.get(name)
    return m or C.add_bump(mat(name, hexc, 0.8), scale, 0.6, 0.0015)

def _bush(name, rng, h=0.26, n=16):
    """small leafy pot plant (peperomia-like): arching stems from the soil at the origin, glossy ovate leaves"""
    lm = mat('V7 leaf', '#3f6a2c', 0.35, Coat_Weight=0.3, Subsurface_Weight=0.1); sm = mat('V7 stem', '#5a7a31', 0.55); b = decor._B()
    for k in range(n):
        a = 2 * math.pi * k / n + rng.uniform(-0.2, 0.2); lean = rng.uniform(0.15, 0.75); L = h * rng.uniform(0.55, 1.0)
        tip = Vector((math.cos(a) * lean * L * 0.6, math.sin(a) * lean * L * 0.6, L * (1 - 0.35 * lean)))
        mid = tip * 0.5 + Vector((0, 0, L * 0.12)); b.tube([Vector((0, 0, 0)), mid, tip], 0.0025, sm, seg=5)
        ax = (tip - mid).normalized() + Vector((math.cos(a), math.sin(a), 0)) * 0.4
        b.leaf(tip, ax.normalized(), Vector((0, 0, 1)), rng.uniform(0.06, 0.09), rng.uniform(0.04, 0.055), lm, fold=0.2, bend=0.12)
    o = b.obj(name, angle=60)
    for pl in o.data.polygons: pl.use_smooth = True
    return o

def _potted(name, x, y, z, rng, r=0.085, h=0.13, ph=0.26):
    pot = decor.make_planter(name + ' pot', radius=r, height=h, style='terracotta'); pot.location = (x, y, z)
    pl = _bush(name + ' plant', rng, ph); pl.location = (x, y, z + pot['soil_z'] - 0.01)
    return [pot, pl]

def _glazed(B, F, x0, x1, z0, z1, yf, key='sage', bars=2, knob_x=None, knob_z=None):
    """glazed cabinet door (dresser style): moulded sage frame, glass pane, `bars` horizontal glazing bars; face at y = yf (frame F)"""
    w, h = x1 - x0 - GAP, z1 - z0; D = F @ _T((x0 + x1) / 2, yf, z0); t = K.DT; s, r_ = 0.058, 0.07; bw = 0.016
    for a, b_, c, d in ((-w / 2, -w / 2 + s, 0, h), (w / 2 - s, w / 2, 0, h), (-w / 2 + s, w / 2 - s, 0, r_), (-w / 2 + s, w / 2 - s, h - r_, h)):
        B.add(key, K._box(a, b_, 0, t, c, d, bevel=0.0025, seg=2), D)
    for i in range(bars):
        zc = r_ + (h - 2 * r_) * (i + 1) / (bars + 1); B.add(key, K._box(-w / 2 + s - 0.002, w / 2 - s + 0.002, 0.004, t - 0.004, zc - bw / 2, zc + bw / 2, bevel=0.003, seg=2), D)
    B.add('pane', K._box(-w / 2 + s - 0.004, w / 2 - s + 0.004, t * 0.5 - 0.002, t * 0.5 + 0.002, r_ - 0.004, h - r_ + 0.004), D)
    if knob_x is not None: B.add('bronze', K._knob(), D @ _T(knob_x * (w / 2 - s / 2), 0, knob_z if knob_z is not None else 0.12))

def _bell_pendant(name, M, drop=0.75):
    """copper bell pendant hanging from the ceiling at the origin of the returned root"""
    cu = M['copper']; parts = [C.cyl(name + ' canopy', 0.05, 0.02, (0, 0, -0.01), cu, segments=36, bevel=0.004),
                                C.cyl(name + ' rod', 0.004, drop - 0.2, (0, 0, -(drop - 0.2) / 2 - 0.02), cu, segments=10)]
    sh = _lathe_obj(name + ' shade', [(0.0, 0.0), (0.03, 0.0), (0.035, -0.02), (0.05, -0.06), (0.075, -0.12), (0.11, -0.16), (0.15, -0.185), (0.155, -0.19), (0.153, -0.193),
                                       (0.147, -0.188), (0.107, -0.164), (0.072, -0.125), (0.046, -0.064), (0.03, -0.024), (0.0, -0.022)], cu, 56)
    sh.location = (0, 0, -drop + 0.19); parts.append(sh)
    parts.append(C.cyl(name + ' bulb', 0.03, 0.04, (0, 0, -drop + 0.03), mat('V7 warm bulb', '#ffe4bd', 0.3, Emission_Color='#ffc58a', Emission_Strength=5.0), segments=20))
    li = VB._light(name + ' lamp', 'SPOT', (0, 0, -drop + 0.02), 30.0, aim=(0, 0, -5), size=0.03, spot=110, blend=0.8); parts.append(li)
    return VB._root(name, parts)

def build_wet_kitchen():
    room = 'Wet Kitchen'; coll = _coll(room); root = new_root('Wet Kitchen – v7 fitout'); B = K._Batch(); M = _mats()
    FS = K._frame(WX1, WY0, 180)          # south run: local x 0 at the east wall, increasing westwards; fronts face +Y
    lx = lambda wx: WX1 - wx
    yfs = -DEPTH; fr = lambda a, b_, z0, z1, hw=None, hinge='L', **kw: K._front(B, FS, lx(b_), lx(a), z0, z1, yfs, 'sage', shaker=True, hw=hw, hinge=hinge, hwkey='bronze', **kw)
    # ---------------- carcass, plinth, fronts (south run): sage inset shaker, bronze cup pulls on drawers, knobs on doors
    cy0, cy1, z0, z1 = WY0, YF - K.DT - 0.0015, K.PLINTH, TOP0 - 0.001
    sx0, sx1, sy0, sy1 = SINK_CX - SINK_W / 2 - 0.012, SINK_CX + SINK_W / 2 + 0.012, SINK_CY - SINK_D / 2 - 0.012, SINK_CY + SINK_D / 2 + 0.012
    for a, b_, c, d in ((WX0, sx0, cy0, cy1), (sx1, WX1, cy0, cy1), (sx0, sx1, cy0, sy0), (sx0, sx1, sy1, cy1)): B.add('sage_in', K._box(a, b_, c, d, z0, z1))
    B.add('plinth', K._box(WX0, WX1, WY0, YF - 0.05, 0.0, K.PLINTH))
    zd = K.F1 - 0.15
    U = [(WX0, -5.689), (-5.689, -5.329), (-5.329, -4.729), (-4.729, -4.249), (-4.249, WX1)]
    a, b_ = U[0]; m_ = (a + b_) / 2
    fr(a, m_, zd, K.F1, 'cup'); fr(m_, b_, zd, K.F1, 'cup')                                 # sink: false-front drawer line over two doors
    fr(a, m_, K.F0, zd - GAP, 'knob', 'R'); fr(m_, b_, K.F0, zd - GAP, 'knob', 'L')
    for a, b_ in (U[1], U[3]):                                                              # three-drawer stacks
        hm = (zd - GAP - K.F0 - GAP) / 2
        fr(a, b_, zd, K.F1, 'cup'); fr(a, b_, K.F0 + hm + GAP, zd - GAP, 'cup'); fr(a, b_, K.F0, K.F0 + hm, 'cup')
    a, b_ = U[2]; hm = (zd - GAP - K.F0 - GAP) / 2                                          # hob: cutlery + two deep pan drawers
    fr(a, b_, zd, K.F1, 'cup'); fr(a, b_, K.F0 + hm + GAP, zd - GAP, 'cup'); fr(a, b_, K.F0, K.F0 + hm, 'cup')
    fr(*U[4], K.F0, zd - GAP, 'knob', 'R'); fr(*U[4], zd, K.F1, 'cup')
    # ---------------- honed terrazzo worktop + upstand, fireclay sink, bronze tap, hob
    B.add('terrazzo', K._prism([(WX0, WY0), (WX1, WY0), (WX1, YT), (WX0, YT)], TOP0, TOPZ, holes=[K._rrect(SINK_CX, SINK_CY, SINK_W, SINK_D, 0.03, 5)],
                               top_r=0.006, bot_r=0.003, exposed=[False, False, True, False], hole_r=0.004))
    B.add('terrazzo', K._box(WX0, WX1, WY0 - 0.002, WY0 + 0.015, TOPZ - 0.002, TOPZ + 0.10, bevel=0.003, seg=2))
    K._sink_bowl(B, SINK_CX, SINK_CY, SINK_W, SINK_D, 0.03, z_top=TOP0, depth=0.2, key='ceramic')
    K._tap(B, SINK_CX, WY0 + 0.06, TOPZ, key='bronze', reach=0.21, rise=0.33, face=180)
    K._hob(B, HOB_CX, HOB_CY, 0.60, 0.50, z=TOPZ)
    # ---------------- sage painted hood: canopy, crown moulding, chimney to the ceiling
    hx0, hx1 = HOOD_CX - HOOD_W / 2, HOOD_CX + HOOD_W / 2; hb = WY0 - 0.003
    def rect(x0, x1, y1, r=0.012):
        return K._fillet([(x0, hb), (x1, hb), (x1, y1), (x0, y1)], [0, 0, r, r], [False, True, True, True], n=3)
    p, f = rect(hx0, hx1, 5.30); B.add('sage', K._prism(p, 1.60, 1.68, top_r=0.006, bot_r=0.008, seg=2, exposed=f))
    canopy = K._loft([[(hx0 + 0.01, hb, 1.68), (hx1 - 0.01, hb, 1.68), (hx1 - 0.01, 5.29, 1.68), (hx0 + 0.01, 5.29, 1.68)],
                      [(hx0 + 0.07, hb, 2.16), (hx1 - 0.07, hb, 2.16), (hx1 - 0.07, 5.18, 2.16), (hx0 + 0.07, 5.18, 2.16)]], True, True)
    bmesh.ops.bevel(canopy, geom=[e for e in canopy.edges if not all(abs(v.co.y - hb) < 1e-6 for v in e.verts)], offset=0.006, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
    B.add('sage', canopy)
    p, f = rect(hx0 + 0.04, hx1 - 0.04, 5.21); B.add('sage', K._prism(p, 2.155, 2.21, top_r=0.012, bot_r=0.008, seg=3, exposed=f))       # crown moulding
    p, f = rect(hx0 + 0.06, hx1 - 0.06, 5.19); B.add('sage', K._prism(p, 2.205, 2.25, top_r=0.006, bot_r=0.0, seg=2, exposed=f))
    p, f = rect(hx0 + 0.13, hx1 - 0.13, 5.13); B.add('sage', K._prism(p, 2.245, H + 0.002, exposed=f))                                  # chimney
    B.add('graphite', K._box(hx0 + 0.04, hx1 - 0.04, hb + 0.03, 5.27, 1.596, 1.603, bevel=0.002, seg=1))
    for sx in (HOOD_CX - 0.22, HOOD_CX + 0.22):
        B.add('spot', K._lathe([(0.028, 0.0), (0.028, -0.003), (0.0, -0.003)], 20), _T(sx, 5.14, 1.596))
        B.add('bronze', K._lathe([(0.036, 0.0), (0.036, -0.002), (0.029, -0.002)], 20), _T(sx, 5.14, 1.596))
    # ---------------- small chunky oak open shelf west of the hood
    shz = 1.52; B.add('oak', K._box(WX0 + 0.001, hx0 - 0.04, WY0 - 0.002, WY0 + 0.24, shz, shz + 0.05, bevel=0.005, seg=2))
    for bx in (WX0 + 0.12, hx0 - 0.16):
        B.add('oak', K._prism(K._fillet([(0, 0), (0.17, 0), (0, -0.15)], [0, 0, 0])[0], 0, 0.035), _T(bx + 0.0175, WY0, shz) @ Matrix.Rotation(math.pi / 2, 4, 'Y') @ Matrix.Rotation(math.pi / 2, 4, 'Z'))

    # ================= BUILT-IN PANTRY (north wall): sage, floor to ceiling, solid lower doors + glazed dresser uppers
    FN = K._frame(WX0, WY1, 0); LW = WX1 - WX0; bw = LW / 4; ypf = -PDEP; zs = 0.955; ztop = H - 0.06
    B.add('plinth', K._box(WX0, WX1, PYF + 0.05, WY1, 0.0, K.PLINTH))
    B.add('sage_in', K._box(WX0, WX1, PYF + K.DT + 0.0015, WY1, K.PLINTH, zs - 0.03))                          # lower carcass (hidden)
    B.add('sage', K._box(WX0, WX1, PYF - 0.012, WY1, zs - 0.035, zs - 0.005, bevel=0.004, seg=2))             # counter ledge between the tiers
    B.add('sage', K._box(WX0, WX1, PYF - 0.02, WY1, ztop, H + 0.002, bevel=0.004, seg=2))                     # cornice to the ceiling
    B.add('sage', K._box(WX0, WX1, PYF - 0.03, WY1, ztop + 0.012, ztop + 0.04, bevel=0.008, seg=3))
    for i in range(4):
        a, b_ = i * bw, (i + 1) * bw; side = 'L' if i % 2 == 0 else 'R'
        K._front(B, FN, a, b_, K.F0, zs - 0.035 - GAP, ypf, 'sage', shaker=True, hw='knob', hinge=side, hwkey='bronze')
        _glazed(B, FN, a, b_, zs, ztop - GAP, ypf, bars=3, knob_x=(1 if side == 'L' else -1), knob_z=0.20)
    # interior of the glazed tier: back, sides, centre partition, top, shelves (pale sage)
    yi0, yi1 = PYF + K.DT + 0.004, WY1
    B.add('sage_in', K._box(WX0, WX1, WY1 - 0.012, WY1, zs, ztop))
    B.add('sage_in', K._box(WX0, WX1, yi0, yi1, zs - 0.005, zs + 0.012))
    B.add('sage_in', K._box(WX0 + 2 * bw - 0.01, WX0 + 2 * bw + 0.01, yi0, yi1, zs, ztop))
    pshelves = [1.40, 1.86, 2.32]
    for zz in pshelves: B.add('sage_in', K._box(WX0, WX1, yi0 + 0.01, yi1, zz, zz + 0.02, bevel=0.002, seg=1))
    objs = B.flush(root, 'Wet Kitchen – v7', M)

    # ================= styling + lights
    rng = random.Random(7); parts = []
    cream = decor._m_ceramic('#e9e0cf'); terra = decor._m_terracotta('plain'); white = decor._m_ceramic('#f1ece2')
    # oak shelf: potted herb + copper jug
    parts += _potted('Wet Kitchen – shelf herb', WX0 + 0.20, WY0 + 0.12, shz + 0.05, rng, r=0.07, h=0.11, ph=0.20)
    jug = _lathe_obj('Wet Kitchen – copper jug', [(0.0, 0.0), (0.05, 0.0), (0.062, 0.04), (0.06, 0.11), (0.045, 0.15), (0.05, 0.17), (0.047, 0.172), (0.042, 0.152), (0.055, 0.11),
                                                    (0.057, 0.04), (0.045, 0.006), (0.0, 0.006)], M['copper'], 40)
    jug.location = (hx0 - 0.20, WY0 + 0.12, shz + 0.05); parts.append(jug)
    # plain wall east of the hood: small brass sconce + potted plant on the worktop
    sc = VB.make_globe_sconce('Wet Kitchen – brass sconce', M['bronze'], r=0.06); sc.matrix_world = _T(-4.12, WY0, 1.78) @ _RZ(180); parts.append(sc)
    parts += _potted('Wet Kitchen – counter plant', -3.98, WY0 + 0.20, TOPZ, rng, r=0.10, h=0.16, ph=0.34)
    # board + bowl of lemons by the hob, crock of utensils
    bm_ = K._prism(K._fillet([(-0.15, 0), (0.15, 0), (0.15, 0.38), (0.04, 0.42), (-0.04, 0.42), (-0.15, 0.38)], [0.02, 0.02, 0.03, 0.01, 0.01, 0.03])[0], 0.0, 0.022, top_r=0.004, bot_r=0.004)
    bm_.transform(_RX(90)); mm = K.wood_material('V7 board oak', 'wood_oak_light', ['oak_veneer_03'], '#b88a58', tile=0.6)
    o = obj_from_bm('Wet Kitchen – board', bm_, mm); smooth(o); o.matrix_world = _T(-4.42, WY0 + 0.065, TOPZ) @ _RX(-9) @ _RZ(180); parts.append(o)
    lb = _bowl('Wet Kitchen – lemon bowl', 0.11, 0.055, white); lb.location = (-4.40, 5.24, TOPZ); parts.append(lb)
    lem = C.add_bump(mat('V7 lemon', '#e8c23a', 0.45, Coat_Weight=0.3), 700.0, 0.4, 0.0008)
    for k, (dx, dy, dz) in enumerate(((-0.03, -0.02, 0.0), (0.035, 0.0, 0.0), (0.0, 0.035, 0.0), (0.0, 0.0, 0.034))):
        bm_ = bmesh.new(); bmesh.ops.create_uvsphere(bm_, u_segments=20, v_segments=12, radius=0.03); bmesh.ops.scale(bm_, vec=(1.15, 1, 0.95), verts=bm_.verts)
        o = obj_from_bm(f'Wet Kitchen – lemon {k}', bm_, lem); smooth(o); o.location = (-4.40 + dx, 5.24 + dy, TOPZ + 0.036 + dz); parts.append(o)
    crock = _lathe_obj('Wet Kitchen – utensil crock', [(0.0, 0.0), (0.06, 0.0), (0.065, 0.02), (0.065, 0.15), (0.06, 0.155), (0.055, 0.15), (0.055, 0.012), (0.0, 0.012)], cream, 36)
    crock.location = (-5.55, WY0 + 0.10, TOPZ); parts.append(crock)
    for k, (dx, ln) in enumerate(((-0.015, 0.30), (0.012, 0.27), (0.0, 0.33))):
        parts.append(C.cyl(f'Wet Kitchen – spoon {k}', 0.008, ln, (-5.55 + dx, WY0 + 0.10 + 0.01 * k, TOPZ + 0.01 + ln / 2), K.wood_material('V7 board oak', 'x', [], '#b88a58'), segments=10))
    # glazed pantry contents (seen through the glass)
    jm = [_grain('V7 rice', '#eee6d6', 1500.0), _grain('V7 toor dal', '#d99a2e', 1200.0), _grain('V7 rajma', '#6e2a22', 300.0), _grain('V7 chana', '#cfa56e', 350.0),
          _grain('V7 green moong', '#6b7a35', 1100.0), _grain('V7 jaggery', '#8a5420', 80.0)]
    lid = M['oak']; jy = (yi0 + yi1) / 2
    zsh = [zs + 0.012, pshelves[0] + 0.02, pshelves[1] + 0.02, pshelves[2] + 0.02]
    for bay in range(4):
        bx0 = WX0 + bay * bw
        for lvl in range(4):
            kind = (bay + lvl) % 3; z = zsh[lvl]
            if kind == 0:
                for k in range(3): _jar(parts, f'Wet Kitchen – pantry jar {bay}{lvl}{k}', bx0 + 0.14 + k * 0.17, jy, z, 0.06, [0.24, 0.20, 0.17][k], 0.75, jm[(bay * 3 + lvl + k) % 6], lid)
            elif kind == 1:
                for k, (r, h) in enumerate(((0.12, 0.05), (0.105, 0.048), (0.09, 0.045), (0.075, 0.042))):
                    o = _bowl(f'Wet Kitchen – pantry bowl {bay}{lvl}{k}', r, h, cream if (bay + lvl) % 2 else white); o.location = (bx0 + 0.2, jy, z + k * 0.027); parts.append(o)
                o = _lathe_obj(f'Wet Kitchen – pantry crock {bay}{lvl}', [(0.0, 0.0), (0.06, 0.0), (0.075, 0.05), (0.075, 0.17), (0.055, 0.21), (0.0, 0.21)], terra, 36)
                o.location = (bx0 + 0.45, jy, z); parts.append(o)
            else:
                for k, (r, h, fill) in enumerate(((0.075, 0.26, 0.7), (0.075, 0.26, 0.55))):
                    _jar(parts, f'Wet Kitchen – pantry tall jar {bay}{lvl}{k}', bx0 + 0.16 + k * 0.19, jy, z, r, h, fill, jm[(bay + lvl + 3 * k) % 6], lid)
                o = _bowl(f'Wet Kitchen – pantry dish {bay}{lvl}', 0.09, 0.05, terra); o.location = (bx0 + 0.50, jy, z); parts.append(o)
    # lights: copper bell pendant over the aisle, two downlights over the worktop, hood lights, soft pantry glow
    pend = _bell_pendant('Wet Kitchen – copper bell pendant', M, drop=0.80); pend.location = ((WX0 + WX1) / 2, (YT + PYF) / 2, H); parts.append(pend)
    for i, (x, y, e) in enumerate(((-5.95, 5.62, 22.0), (-4.15, 5.62, 22.0))):
        parts.append(VB.make_downlight(f'Wet Kitchen – downlight {i}', x, y, energy=e, spot=70))
    for k, sx in enumerate((HOOD_CX - 0.22, HOOD_CX + 0.22)):
        parts.append(VB._light(f'Wet Kitchen – hood light {k}', 'SPOT', (sx, 5.14, 1.585), 7.0, aim=(sx, 5.14, 0.0), size=0.02, spot=80))
    for k, zz in enumerate(pshelves + [ztop - 0.01]):
        li = VB._light(f'Wet Kitchen – pantry strip {k}', 'AREA', ((WX0 + WX1) / 2, PYF + 0.10, zz - 0.005), 3.0, aim=((WX0 + WX1) / 2, PYF + 0.14, 0), sx=LW - 0.1, sy=0.02)
        li.visible_camera = False; li.visible_glossy = False; parts.append(li)
    # cream flat-weave runner
    rug = soft.make_rug('Wet Kitchen – cream flatweave runner', 1.75, 0.66, pattern='dhurrie', colors=['#ebe3d2', '#cdbfa6', '#b8a68a', '#ddd2bf', '#a8977b', '#c8baa2'], seed=11)
    rug.location = ((WX0 + WX1) / 2, (YT + PYF) / 2, 0.0); parts.append(rug)
    adopt(root, *[q for q in parts if q.parent is None])
    for q in C.family(root):                                   # every lamp warm white 2700 K (blackbody)
        if q.type == 'LIGHT':
            q.data.color = (1, 1, 1); q.data.use_temperature = True; q.data.temperature = 2700
    _link(root, coll)
    LOG('v7: wet kitchen built:', len(objs), 'batch objects +', len(parts), 'pieces; aisle %.2f m (worktop edge %.3f -> pantry %.3f)' % (PYF - YT, YT, PYF))
    return root


# ================================================================================================ entry
def apply(log=print):
    global LOG; LOG = log
    sc = bpy.context.scene
    if sc.get('v7_kitchen_applied'): log('v7: already applied'); return
    for n in REMOVE: _kill(n)
    build_kitchen_arch(); build_passage_arch(); build_wet_kitchen()
    bpy.context.view_layer.update(); sc['v7_kitchen_applied'] = 1

if __name__ == '__main__':
    src = os.path.join(S, 'out', 'v5.blend'); dst = os.path.join(S, 'out', 'v7.blend')
    bpy.ops.wm.open_mainfile(filepath=src)
    apply()
    bpy.ops.wm.save_as_mainfile(filepath=dst, copy=True)
    print('saved', dst)
