"""v7 KITCHEN: wet-kitchen rebuild in the client's SAGE reference style (7f15c698), a built-in floor-to-ceiling pantry, a large plaster
arch at the dining -> kitchen entrance and a matching arch at the mouth of the Bedroom 1 / 2 passage.

    python3 v7_kitchen.py            # opens out/v5.blend, applies, saves out/v7.blend (v5.blend is never written)
    import v7_kitchen; v7_kitchen.apply(log=print)

Plan (Blender metres; wet kitchen x -6.289..-3.769, y 4.797..7.397, ceiling 2.9, kept flat for the ceiling/beam agent):
  - SOUTH wall = cooking wall: sage satin inset-shaker base run ('Sage paint') with antique-brass cup pulls + knobs ('Antique brass'),
    honed cream terrazzo top + splashback ('Terrazzo worktop'), fireclay apron sink + brass gooseneck tap (west), black-enamel hob with
    brass burners/knobs under a smooth tapered sage hood to the ceiling, sage wall units to the ceiling either side (crown, no dust tops),
    one small open oak niche beside the hood as the only oak accent, brass globe sconce + potted plant on the plain east wall.
  - NORTH wall = BUILT-IN PANTRY: wall-to-wall, floor-to-ceiling sage dresser (plinth, solid shaker lower doors, terrazzo ledge, open
    oak-backed niche, divided-lite glazed upper doors, crown to the ceiling). Aisle between worktop edge and pantry 1.36 m.
  - copper bell pendant, brass-trim downlights, hidden 2700 K strip lights; every light 2700 K blackbody; cream flat-weave runner.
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
UD_Y0, UD_Y1 = 5.844, 6.678                                  # utility door lining (west wall)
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
SAGE = '#9caf94'                                                     # r4: the greener end of the client band, authored true
def m_terrazzo():
    """honed cream terrazzo: cream #e8e2d6 ground, three chip layers - dense 2-4 mm greys, 5-10 mm warm brown/terracotta, sparse 12-18 mm stone"""
    m = bpy.data.materials.get('Terrazzo worktop')
    if m: return m
    m, nt, p = VB._new('Terrazzo worktop'); L = nt.links.new; vec = VB._wpos(nt)
    c = _mixc(nt, _math(nt, 'MULTIPLY', _noise(nt, vec, 3.0, 3.0), 0.35), col('#e8e2d6'), col('#dfd6c5'))
    # (cell scale 1/m, chip radius in cell units, keep fraction, palette, seed); radius = chip radius [m] * scale
    for sc, rad, keep, pal, seed in ((160.0, 0.27, 0.80, ['#8f8a84', '#a7a198', '#6f6b67', '#bdb5aa'], 1.7),
                                     (40.0, 0.15, 0.55, ['#8a5a3c', '#a56c4c', '#6e4a34', '#b88a66'], 4.3),
                                     (22.0, 0.17, 0.30, ['#c9bba6', '#a49684', '#8e8a84', '#d6cbb9'], 7.1)):
        wv = VB._vadd(nt, vec, (seed, seed * 0.7, seed * 1.3))
        wv = VB._vadd(nt, wv, _math(nt, 'MULTIPLY', _noise(nt, vec, sc * 0.9, 2.0), 0.6 / sc))      # irregular chip outlines
        vo = _N(nt, 'TexVoronoi', Scale=sc, Randomness=1.0); L(wv, vo.inputs['Vector'])
        wn = _N(nt, 'TexWhiteNoise', _noise_dimensions='3D'); L(vo.outputs['Position'], wn.inputs['Vector'])
        size = _math(nt, 'MULTIPLY_ADD', wn.outputs['Value'], rad * 0.7, rad * 0.6)                 # varied chip sizes
        chip = _math(nt, 'MULTIPLY', _math(nt, 'LESS_THAN', vo.outputs['Distance'], size), _math(nt, 'LESS_THAN', _math(nt, 'FRACT', _math(nt, 'MULTIPLY', wn.outputs['Value'], 13.0)), keep))
        cc = _ramp(nt, _math(nt, 'FRACT', _math(nt, 'MULTIPLY', wn.outputs['Value'], 7.0)), [(0.0, col(pal[0])), (0.25, col(pal[1])), (0.5, col(pal[2])), (0.75, col(pal[3]))], 'CONSTANT')
        c = _mixc(nt, chip, c, cc)
    L(c, p.inputs['Base Color']); L(_math(nt, 'MULTIPLY_ADD', _noise(nt, vec, 25.0, 2.0), 0.10, 0.40), p.inputs['Roughness'])
    L(_bump(nt, _noise(nt, vec, 260.0, 2.0), 0.02, 0.0002), p.inputs['Normal']); return m

def m_antique_brass():
    """shared 'Antique brass': #8c6a3a metal, noise-driven roughness 0.35-0.55, darker patina in crevices (AO), lighter worn highs"""
    m = bpy.data.materials.get('Antique brass')
    if m and m.get('v8_brass_r5'): return m
    if m:                                                            # UPDATE the shared material in place (whoever created it), never a copy
        nt = m.node_tree; nt.nodes.clear(); o_ = nt.nodes.new('ShaderNodeOutputMaterial'); p = nt.nodes.new('ShaderNodeBsdfPrincipled')
        nt.links.new(p.outputs[0], o_.inputs[0])
    else:
        m, nt, p = VB._new('Antique brass')
    m['v8_brass_r5'] = 1; L = nt.links.new; vec = VB._wpos(nt)
    ao = _N(nt, 'AmbientOcclusion', Distance=0.015); ao.samples = 8
    n1 = _noise(nt, vec, 40.0, 4.0, 0.6)
    base = _mixc(nt, _math(nt, 'MULTIPLY', n1, 0.6), col('#a48a4c'), col('#b89d5f'))           # yellow-gold brass (lit ~#a88a55-#c2a46e), worn highs lighter
    base = _mixc(nt, _math(nt, 'SUBTRACT', 1.0, ao.outputs['AO']), base, col('#564b2c'))           # olive-brown patina in recesses (neutral, never magenta)
    L(base, p.inputs['Base Color']); p.inputs['Metallic'].default_value = 1.0
    L(_math(nt, 'MULTIPLY_ADD', _noise(nt, vec, 90.0, 3.0), 0.10, 0.35), p.inputs['Roughness'])       # 0.35-0.45
    L(_bump(nt, _noise(nt, vec, 400.0, 2.0), 0.05, 0.0002), p.inputs['Normal']); return m

def _eggshell(m):
    """'Sage paint' as eggshell, not satin lacquer: roughness 0.55-0.65, specular 0.3, no clear coat (the satin coat mirrored the sky:
    powder-blue hood, olive / teal doors in shade). Idempotent."""
    p = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not p or m.get('v8_eggshell'): return m
    if not p.inputs['Base Color'].is_linked: p.inputs['Base Color'].default_value = (*col(SAGE), 1)   # ONE sage, whoever created it
    for l in list(p.inputs['Roughness'].links):
        fr = l.from_node
        if fr.type == 'MAP_RANGE': fr.inputs[3].default_value, fr.inputs[4].default_value = 0.55, 0.65
    if not p.inputs['Roughness'].is_linked: p.inputs['Roughness'].default_value = 0.6
    if 'Specular IOR Level' in p.inputs: p.inputs['Specular IOR Level'].default_value = 0.3
    p.inputs['Coat Weight'].default_value = 0.0; m['v8_eggshell'] = 1
    return m

def _mats():
    M = K._materials()
    M['sage'] = bpy.data.materials.get('Sage paint') or K.lacquer_material('Sage paint', SAGE, 0.38)      # shared with the main kitchen
    _eggshell(M['sage'])
    M['sage_in'] = M['sage']
    M['plinth'] = M['sage']                                                               # one sage everywhere
    M['oak'] = K.wood_material('V7 honey oak', 'wood_oak_mid', ['oak_veneer_01', 'oak_veneer_03'], '#a07a52', tile=0.8, rough_mul=0.95, rough_add=0.15)
    M['limewash'] = mat('V7 cabinet limewash', '#ece3d2', 0.8); C.add_bump(M['limewash'], scale=60.0, strength=0.08)   # warm off-white pantry interiors
    M['terrazzo'] = m_terrazzo()
    ab = m_antique_brass()
    M['bronze'] = ab; M['brass'] = M['bronze']; M['steel'] = M['bronze']; M['steel_satin'] = M['bronze']
    M['ceramic'] = mat('V7 fireclay', '#f3efe7', 0.12, Coat_Weight=0.6, Coat_Roughness=0.05)
    M['copper'] = K.metal_material('V7 aged copper', (0.80, 0.42, 0.27), rough=0.3, rough_var=0.08)
    M['pane'] = mat('V7 cabinet glass thin', '#ffffff', 0.0, Transmission_Weight=1.0, IOR=1.12)     # low-IOR thin pane: shows the shelves, not the room
    M['glass'] = mat('V7 black enamel', '#151413', 0.38, Coat_Weight=0.3, Coat_Roughness=0.2)
    M['led'] = mat('V7 LED diffuser 2700K', '#fff1dc', 0.4, Emission_Color='#ffb46b', Emission_Strength=6.0)
    M['skirt'] = bpy.data.materials.get('PBR Floor terra') or mat('V7 terracotta skirting', '#b5653f', 0.7)
    M['spot'] = mat('V7 hood light lens 2700K', '#f6e6cc', 0.5, Emission_Color='#ffa654', Emission_Strength=0.7)   # warm opal, glows not glares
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

def _prism_wall(name, outer, t0, t1, axis, opening_idx, mats_fn, bevel=0.012, seg=3):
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
def m_lime():
    """shared 'Lime plaster': warm white #efe9df, low-frequency trowel mottling (+-4 % value, faint ochre cloud), roughness 0.85-0.95,
    a soft trowel bump (0.03) + fine sand grain; never grey/blue"""
    m = bpy.data.materials.get('Lime plaster')
    if m: return m
    m, nt, p = VB._new('Lime plaster'); L = nt.links.new; vec = VB._wpos(nt); base = col('#efe9df')
    cl = _noise(nt, vec, 1.8, 4.0, 0.62, 0.4)                                  # visible trowel clouds, 0.4-0.8 m
    c = _ramp(nt, cl, [(0.3, tuple(v * 0.955 for v in base)), (0.5, base), (0.7, tuple(min(1, v * 1.045) for v in base))])   # +-4.5 % albedo
    L(c, p.inputs['Base Color'])
    L(_math(nt, 'MULTIPLY_ADD', cl, 0.10, 0.85, clamp=True), p.inputs['Roughness'])            # 0.85-0.95
    L(_bump(nt, cl, 0.035, 0.004, _bump(nt, _noise(nt, vec, 420.0, 2.0), 0.05, 0.0002)), p.inputs['Normal']); return m
def _trim_stubs(A, Bx, y0, y1, inset=0.004):
    """v8_wallfix (run first) leaves kitchen/dining wall stubs inside the arch wall that poke into the opening (E stub x 0.181..0.781, W stub
    ..-2.769): clamp their vertices back to the jamb lines, 4 mm inside the reveal (clear of the 12 mm arris); the stubs stay, hidden in the wall"""
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('v8_wallfix') and 'stub' in o.name]:
        lo, hi = C.bounds([o])
        if hi.y < y0 or lo.y > y1 or hi.x <= A or lo.x >= Bx: continue
        west = (lo.x + hi.x) / 2 < (A + Bx) / 2; xl = A - inset if west else Bx + inset
        if o.data.users > 1: o.data = o.data.copy()
        mw = o.matrix_world; inv = mw.inverted(); n = 0
        for v in o.data.vertices:
            p = mw @ v.co
            if (west and p.x > xl) or (not west and p.x < xl): p.x = xl; v.co = inv @ p; n += 1
        o.data.update()
        LOG('v7: trimmed %s (x %.3f..%.3f) back to the arch jamb x %.3f (%d verts)' % (o.name, lo.x, hi.x, xl, n))

def build_kitchen_arch():
    st = _coll('Structure'); md = mk = m_lime()
    A, Bx, SPR, RISE = -2.84, 0.50, 1.85, 0.70
    pts, op = _arch_outline(-3.52, 0.80, A, Bx, SPR, RISE)
    o = _prism_wall('Kitchen arch wall', pts, 3.948, 4.128, 'y', op, lambda nn: 1 if nn.y > 0.5 else 0)
    o.data.materials.append(md); o.data.materials.append(mk)
    # short return that carries the east wall (x 0.781..1.036, which ends at y 4.017) down to the arch wall's dining face
    bm = K._box(0.79, 1.036, 3.948, 4.017, -0.01, H); r = obj_from_bm('Kitchen arch wall east return', bm)
    r.data.materials.append(md); r.data.materials.append(bpy.data.materials['Plaster Paint Foyer'])
    for f in r.data.polygons: f.material_index = 1 if f.normal.x > 0.5 else 0
    for q in (o, r): _link(q, st)
    _trim_stubs(A, Bx, 3.948, 4.128)
    wash = VB._light('Kitchen arch – dining wash', 'AREA', ((A + Bx) / 2, 3.25, 2.50), 40.0, aim=((A + Bx) / 2, 3.95, 1.7), sx=1.4, sy=0.4)
    wash.data.use_temperature = True; wash.data.temperature = 2700; wash.data.color = (1, 1, 1)                     # soft 2700 K bounce: warm cream arch face
    wash.visible_camera = False; wash.visible_glossy = False; _link(wash, st)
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
    if not kill:                                                    # v8_wallfix (run first) merges the posts into a larger island: fall back to
        for f in bm.faces:                                          # deleting every face lying wholly inside a post footprint (incl. the faces
            P_ = [M @ v.co for v in f.verts]                        # that would sit coplanar with the arch jamb reveals)
            for x0, y0, x1, y1 in regions:
                if all(x0 - tol <= p.x <= x1 + tol and y0 - tol <= p.y <= y1 + tol for p in P_): kill.append(f); break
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
    o.data.materials.append(bpy.data.materials['Plaster Paint Passage & Linen']); o.data.materials.append(m_lime())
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

def _glazed(B, F, x0, x1, z0, z1, yf, key='sage', rows=3, cols=2, knob_x=None, knob_z=None):
    """divided-lite glazed door (dresser style): sage frame, glass, cols x rows lites; face at y = yf (frame F). -> z of the horizontal bars (world)"""
    w, h = x1 - x0 - GAP, z1 - z0; D = F @ _T((x0 + x1) / 2, yf, z0); t = K.DT; s, r_ = 0.055, 0.065; bw = 0.016; out = []
    for a, b_, c, d in ((-w / 2, -w / 2 + s, 0, h), (w / 2 - s, w / 2, 0, h), (-w / 2 + s, w / 2 - s, 0, r_), (-w / 2 + s, w / 2 - s, h - r_, h)):
        B.add(key, K._box(a, b_, 0, t, c, d, bevel=0.0025, seg=2), D)
    for i in range(1, rows):
        zc = r_ + (h - 2 * r_) * i / rows; out.append(z0 + zc)
        B.add(key, K._box(-w / 2 + s - 0.002, w / 2 - s + 0.002, 0.004, t - 0.004, zc - bw / 2, zc + bw / 2, bevel=0.003, seg=2), D)
    for j in range(1, cols):
        xc = -w / 2 + s + (w - 2 * s) * j / cols
        B.add(key, K._box(xc - bw / 2, xc + bw / 2, 0.004, t - 0.004, r_ - 0.002, h - r_ + 0.002, bevel=0.003, seg=2), D)
    B.add('pane', K._box(-w / 2 + s - 0.004, w / 2 - s + 0.004, t * 0.5 - 0.002, t * 0.5 + 0.002, r_ - 0.004, h - r_ + 0.004), D)
    if knob_x is not None: B.add('bronze', K._knob(), D @ _T(knob_x * (w / 2 - s / 2), 0, knob_z if knob_z is not None else 0.12))
    return out

def _bell_pendant(name, M, drop=0.80, R=0.13):
    """copper bell pendant hanging from the ceiling at the origin of the returned root; shade diameter 2R, bottom at -drop"""
    cu = M['bronze']; k = R / 0.155                                   # r5: antique brass (copper pendants are the main kitchen's), cream-glass diffuser
    parts = [C.cyl(name + ' canopy', 0.045, 0.018, (0, 0, -0.009), cu, segments=36, bevel=0.004),
             C.cyl(name + ' rod', 0.004, drop - 0.19 * k - 0.02, (0, 0, -(drop - 0.19 * k) / 2 - 0.01), cu, segments=10)]
    prof = [(0.0, 0.0), (0.03, 0.0), (0.035, -0.02), (0.05, -0.06), (0.075, -0.12), (0.11, -0.16), (0.15, -0.185), (0.155, -0.19), (0.153, -0.193),
            (0.147, -0.188), (0.107, -0.164), (0.072, -0.125), (0.046, -0.064), (0.03, -0.024), (0.0, -0.022)]
    sh = _lathe_obj(name + ' shade', [(r * k, z * k) for r, z in prof], cu, 56); sh.location = (0, 0, -drop + 0.19 * k); parts.append(sh)
    opal = mat('V7 cream glass diffuser', '#f1e6d0', 0.45, Emission_Color='#ffb35e', Emission_Strength=0.45)
    rin = 0.072 * k                                                    # recessed ~70 mm up inside the shade: the copper glows, no bulb/disc
    d = C.cyl(name + ' opal diffuser', rin, 0.004, (0, 0, -drop + 0.07 * k), opal, segments=48); d.visible_shadow = False; parts.append(d)
    li = VB._light(name + ' lamp', 'SPOT', (0, 0, -drop + 0.02 * k), 26.0, aim=(0, 0, -5), size=0.08, spot=120, blend=0.9); li.visible_camera = False; parts.append(li)
    return VB._root(name, parts)

def m_old_teak():
    """old teak #6b4428-#8a5a30 (brown, not red): door leaf, lining, casing, arch skirting"""
    return K.wood_material('V7 old teak', 'wood_oak_dark', ['oak_veneer_03', 'oak_veneer_01'], '#735232', tile=0.9, rough_mul=0.95, rough_add=0.15)

CYL_Y = 5.60       # wet-kitchen cylinders: ceiling-mounted over the worktop front, in the rafter-free strip between the crown (5.18) and the first rafter
def _brass_cylinder(nm, x, y, energy=18.0, spot=60, ztop=None):
    """shared antique-brass surface cylinder (wet kitchen + passage; ztop = mounting surface, default the ceiling): recessed black baffle, warm
    lens set 40 mm up inside the body so no LED point reads, 2700 K blackbody spot (no white disc)"""
    zt = H if ztop is None else ztop
    ab = m_antique_brass(); blk = mat('V7 black enamel', '#151413', 0.38, Coat_Weight=0.3, Coat_Roughness=0.2)
    led = mat('V7 LED diffuser 2700K', '#fff1dc', 0.4, Emission_Color='#ffb46b', Emission_Strength=6.0)
    cp = [C.cyl(nm + ' body', 0.042, 0.10, (x, y, zt - 0.05), ab, segments=40, bevel=0.002),
          C.cyl(nm + ' baffle', 0.035, 0.002, (x, y, zt - 0.060), blk, segments=32),
          C.cyl(nm + ' lens', 0.016, 0.002, (x, y, zt - 0.058), led, segments=24)]
    li = VB._light(nm + ' spot', 'SPOT', (x, y, zt - 0.101), energy, aim=(x, y, 0.0), size=0.02, spot=spot); li.visible_camera = False
    li.data.use_temperature = True; li.data.temperature = 2700; li.data.color = (1, 1, 1); cp.append(li)
    return VB._root(nm, cp)

def _led_strip(B, x0, x1, y, z):
    """concealed LED: brass channel + warm opal diffuser facing down at (x0..x1, y, z)"""
    B.add('bronze', K._box(x0, x1, y - 0.009, y + 0.009, z - 0.007, z))
    B.add('led', K._box(x0 + 0.004, x1 - 0.004, y - 0.006, y + 0.006, z - 0.009, z - 0.007))

WU0, WU_D, HB = 1.45, 0.35, 1.58         # wall units: underside, depth; hood bottom
def build_wet_kitchen():
    room = 'Wet Kitchen'; coll = _coll(room); root = new_root('Wet kitchen fitout'); B = K._Batch(); M = _mats()
    proot = new_root('Wet kitchen pantry'); BP = K._Batch()            # pantry kept separate so a walk-in variant can swap it out cleanly
    FS = K._frame(WX1, WY0, 180)          # south run: local x 0 at the east wall, increasing westwards; fronts face +Y
    lx = lambda wx: WX1 - wx
    yfs = -DEPTH
    def fr(a, b_, z0, z1, hw=None, hinge='L', F=FS, yf=yfs, **kw): K._front(B, F, lx(b_) if F is FS else a, lx(a) if F is FS else b_, z0, z1, yf, 'sage', shaker=True, hw=hw, hinge=hinge, hwkey='bronze', **kw)
    zd = K.F1 - 0.15; hm = (zd - GAP - K.F0 - GAP) / 2
    SX0, SX1 = WX0 + 0.004, -5.689 - 0.002                       # fireclay apron sink bay (0.596)
    # ---------------- base run: sage inset shaker, antique brass cup pulls on drawers, knobs on doors
    B.add('sage', K._box(SX1 - 0.0, -5.689 + 0.0, WY0, YF, K.PLINTH, TOP0 - 0.001))          # (hidden divider)
    B.add('sage', K._box(-5.689, WX1, WY0, YF - K.DT - 0.0015, K.PLINTH, TOP0 - 0.001))
    B.add('plinth', K._box(WX0, WX1, WY0, YF - 0.05, 0.0, K.PLINTH))
    U = [(-5.689, -5.329), (-5.329, -4.729), (-4.729, -4.249), (-4.249, WX1)]
    for a, b_ in (U[0], U[2]):
        fr(a, b_, zd, K.F1, 'cup'); fr(a, b_, K.F0 + hm + GAP, zd - GAP, 'cup'); fr(a, b_, K.F0, K.F0 + hm, 'cup')
    a, b_ = U[1]; fr(a, b_, zd, K.F1, 'cup'); fr(a, b_, K.F0 + hm + GAP, zd - GAP, 'cup'); fr(a, b_, K.F0, K.F0 + hm, 'cup')
    fr(*U[3], zd, K.F1, 'cup'); fr(*U[3], K.F0, zd - GAP, 'knob', 'R')
    # sink bay: pair of sage doors under a 600 mm fireclay apron-front sink
    SZ0 = 0.66; mx = (SX0 + SX1) / 2
    B.add('sage_in', K._box(SX0, SX1, WY0, YF - K.DT - 0.0015, K.PLINTH, SZ0))                # sink sits on the carcass
    fr(SX0 - 0.002, mx, K.F0, SZ0 - 0.012, 'knob', 'R'); fr(mx, SX1 + 0.002, K.F0, SZ0 - 0.012, 'knob', 'L')
    sy0, sy1 = WY0 + 0.07, YT                                     # sink: back at 4.867, apron face at the worktop front line
    outer = K._rrect((SX0 + SX1) / 2, (sy0 + sy1) / 2, SX1 - SX0, sy1 - sy0, 0.018, 4); inner = K._rrect((SX0 + SX1) / 2, (sy0 + sy1) / 2 + 0.002, SX1 - SX0 - 0.07, sy1 - sy0 - 0.075, 0.035, 5)
    B.add('ceramic', K._prism(outer, SZ0 + 0.035, TOPZ, holes=[inner], top_r=0.012, bot_r=0.0, seg=3, hole_r=0.012))
    B.add('ceramic', K._prism(outer, SZ0, SZ0 + 0.036, top_r=0.0, bot_r=0.008, seg=2))
    B.add('bronze', K._lathe([(0.0, 0.0), (0.042, 0.0), (0.042, 0.002), (0.0, 0.002)], 24), _T((SX0 + SX1) / 2, (sy0 + sy1) / 2, SZ0 + 0.0355))
    B.add('sage_in', K._box(SX0, SX1, WY0, sy0, SZ0, TOPZ))                                    # back filler behind the sink
    K._tap(B, (SX0 + SX1) / 2, WY0 + 0.035, TOPZ, key='bronze', reach=0.24, rise=0.34, face=180)
    # ---------------- honed terrazzo worktop (stops at the sink) + splashback to the wall units
    B.add('terrazzo', K._prism([(SX1 + 0.002, WY0), (WX1, WY0), (WX1, YT), (SX1 + 0.002, YT)], TOP0, TOPZ, top_r=0.006, bot_r=0.003, exposed=[False, False, True, True]))
    hx0, hx1 = HOOD_CX - HOOD_W / 2, HOOD_CX + HOOD_W / 2
    B.add('terrazzo', K._box(WX0, WX1, WY0 - 0.002, WY0 + 0.015, TOPZ - 0.002, HB + 0.02, bevel=0.002, seg=1))   # one slab, runs up behind units + hood
    K._hob(B, HOB_CX, HOB_CY, 0.60, 0.50, z=TOPZ)
    # ---------------- smooth tapered sage hood with one brass trim band, straight to the ceiling
    yb = WY0 - 0.03
    def loop(hw, d, z, r=0.035): return [(HOOD_CX + x, yb + (y + d / 2), z) for x, y in K._rrect(0, 0, 2 * hw, d, r, 5)]
    levels = []
    for i in range(13):
        t = i / 12; e = 0.5 - 0.5 * math.cos(math.pi * t); z = HB + 0.05 + (2.30 - HB - 0.05) * t
        levels.append(loop(0.465 - 0.135 * e, 0.545 - 0.18 * e, z))
    levels.append(loop(0.33, 0.365, H + 0.002))
    hood = K._loft(levels, cap_first=True, cap_last=True); B.add('sage', hood)
    B.add('bronze', K._prism([(x, y) for x, y, _ in loop(0.475, 0.565, 0)], HB, HB + 0.05, top_r=0.006, bot_r=0.006, seg=2))   # brass trim band
    # flat sage chimney breast, flush with the upper fronts, 3 mm shadow gap to each upper; the bell flare grows out of its face below
    B.add('sage', K._box(hx0 - 0.032, hx1 + 0.032, WY0, WY0 + WU_D - 0.004, HB + 0.02, H + 0.002, bevel=0.002, seg=1))
    B.add('sage', K._box(hx0 - 0.035, hx1 + 0.035, WY0, WY0 + WU_D + 0.02, H - 0.055, H + 0.002, bevel=0.004, seg=2))      # crown runs on across the breast
    B.add('sage', K._box(hx0 - 0.035, hx1 + 0.035, WY0, WY0 + WU_D + 0.032, H - 0.043, H - 0.015, bevel=0.008, seg=3))
    B.add('sage', K._prism([(x, y) for x, y, _ in loop(0.462, 0.54, 0)], HB - 0.006, HB + 0.001, top_r=0.0, bot_r=0.003, seg=1))   # closed sage soffit, no dark slot
    for sx in (HOOD_CX - 0.22, HOOD_CX + 0.22):
        B.add('spot', K._lathe([(0.028, 0.0), (0.028, -0.003), (0.0, -0.003)], 20), _T(sx, 5.10, HB - 0.006))
        B.add('bronze', K._lathe([(0.036, 0.0), (0.036, -0.002), (0.029, -0.002)], 20), _T(sx, 5.10, HB - 0.006))
    # ---------------- sage wall units either side of the hood, 1.45 m to the ceiling, crown; oak niche (accent) east of the hood
    yw = -WU_D; zt2 = 2.47; zc = H - 0.055
    for side, (a, b_) in (('W', (WX0, hx0 - 0.035)), ('E', (hx1 + 0.035, WX1))):
        B.add('sage_in', K._box(a, b_, WY0, WY0 + WU_D - K.DT - 0.0015, 1.84 if side == 'E' else WU0, zc))   # E: open niche below 1.84
        B.add('sage', K._box(a + 0.003, b_ - 0.003, WY0 + WU_D - 0.02, WY0 + WU_D + 0.002, WU0 - 0.028, WU0 + 0.001, bevel=0.002, seg=1))   # 28 mm lip hides the LED
        B.add('sage', K._box(a, b_, WY0, WY0 + WU_D + 0.002, WU0, WU0 + 0.018, bevel=0.002, seg=1))           # underside
        B.add('sage', K._box(a + (0.0 if side == 'W' else 0.0), b_, WY0, WY0 + WU_D + 0.02, zc, H + 0.002, bevel=0.004, seg=2))   # crown / scribe
        B.add('sage', K._box(a, b_, WY0, WY0 + WU_D + 0.032, zc + 0.012, zc + 0.04, bevel=0.008, seg=3))
        m_ = (a + b_) / 2; zb = WU0 + 0.018
        if side == 'E':                                                                       # open oak niche 1.47..1.83
            zn = 1.84; B.add('oak', K._box(a + 0.018, b_ - 0.018, WY0 + 0.012, WY0 + WU_D - 0.002, zb, zb + 0.02))
            B.add('oak', K._box(a + 0.018, b_ - 0.018, WY0, WY0 + 0.012, zb, zn)); B.add('oak', K._box(a + 0.018, b_ - 0.018, WY0, WY0 + WU_D - 0.002, zn - 0.022, zn))
            for xx in (a, b_ - 0.018): B.add('sage', K._box(xx, xx + 0.018, WY0, WY0 + WU_D, zb, zn, bevel=0.0015, seg=1))
            zb = zn + GAP
        for c, d, hg in ((a, m_, 'L'), (m_, b_, 'R')):
            fr(c, d, zb, zt2 - GAP, 'knob', hg, F=FS, yf=yw, knob_z=0.07)
            fr(c, d, zt2, zc - GAP, 'knob', hg, F=FS, yf=yw, knob_z=0.06)
        _led_strip(B, a + 0.03, b_ - 0.03, WY0 + WU_D - 0.06, WU0)
    # ---------------- 100 mm terracotta-tile skirting on the exposed wet-kitchen walls
    for x0_, x1_, y0_, y1_ in ((WX1 - 0.012, WX1, YF, 5.792), (WX1 - 0.012, WX1, 6.71, PYF), (WX0, WX0 + 0.012, YF, UD_Y0 - 0.07), (WX0, WX0 + 0.012, UD_Y1 + 0.07, PYF)):
        B.add('skirt', K._box(x0_, x1_, y0_, y1_, 0.0, 0.10, bevel=0.003, seg=1))

    # ================= BUILT-IN PANTRY (north wall): sage to the ceiling, solid doors, open oak counter niche, divided-lite glazed uppers
    FN = K._frame(WX0, WY1, 0); LW = WX1 - WX0; bw = LW / 4; ypf = -PDEP; zg = 1.42; ztop = H - 0.055          # glazed base 0.51 m above the ledge
    BP.add('plinth', K._box(WX0, WX1, PYF + 0.05, WY1, 0.0, K.PLINTH))
    BP.add('sage_in', K._box(WX0, WX1, PYF + K.DT + 0.0015, WY1, K.PLINTH, TOP0 - 0.001))
    BP.add('terrazzo', K._prism([(WX0, PYF - 0.02), (WX1, PYF - 0.02), (WX1, WY1), (WX0, WY1)], TOP0, TOPZ, top_r=0.006, bot_r=0.003, exposed=[True, False, False, False]))
    BP.add('oak', K._box(WX0, WX1, WY1 - 0.015, WY1, TOPZ, zg - 0.02))                                           # niche back
    BP.add('sage', K._box(WX0, WX1, PYF, WY1, zg - 0.02, zg, bevel=0.002, seg=1))                                 # niche top / glazed base
    BP.add('sage', K._box(WX0 + 2 * bw - 0.01, WX0 + 2 * bw + 0.01, PYF + 0.03, WY1 - 0.015, TOPZ, zg - 0.02, bevel=0.003, seg=2))   # niche fin
    BP.add('oak', K._box(WX0 + 2 * bw - 0.011, WX0 + 2 * bw + 0.011, PYF + 0.01, PYF + 0.03, TOPZ, zg - 0.02, bevel=0.003, seg=2))     # oak front edge
    _led_strip(BP, WX0 + 0.03, WX1 - 0.03, PYF + 0.05, zg - 0.02)
    BP.add('sage', K._box(WX0, WX1, PYF - 0.002, PYF + 0.02, zg - 0.048, zg - 0.019, bevel=0.002, seg=1))           # niche lip hides the LED
    BP.add('sage', K._box(WX0, WX1, PYF - 0.02, WY1, ztop, H + 0.002, bevel=0.004, seg=2))                        # crown to the ceiling
    BP.add('sage', K._box(WX0, WX1, PYF - 0.032, WY1, ztop + 0.012, ztop + 0.04, bevel=0.008, seg=3))
    bars = []
    for i in range(4):
        a, b_ = i * bw, (i + 1) * bw; side = 'L' if i % 2 == 0 else 'R'
        K._front(BP, FN, a, b_, K.F0, K.F1, ypf, 'sage', shaker=True, hw='knob', hinge=side, hwkey='bronze')
        bars = _glazed(BP, FN, a, b_, zg, ztop - GAP, ypf, rows=3, cols=2, knob_x=(1 if side == 'L' else -1), knob_z=0.10)
    yi0, yi1 = PYF + K.DT + 0.004, WY1
    BP.add('limewash', K._box(WX0, WX1, WY1 - 0.012, WY1, zg, ztop))                                            # warm off-white lining
    BP.add('limewash', K._box(WX0, WX1, yi0, WY1, ztop - 0.012, ztop))
    for xx in (WX0, WX1 - 0.012): BP.add('limewash', K._box(xx, xx + 0.012, yi0, WY1, zg, ztop))
    BP.add('limewash', K._box(WX0 + 2 * bw - 0.01, WX0 + 2 * bw + 0.01, yi0, yi1, zg, ztop, bevel=0.002, seg=1))
    for zb_ in bars:                                                                                              # shelves on the muntin datum + oak nosing
        BP.add('limewash', K._box(WX0 + 0.012, WX1 - 0.012, yi0 + 0.03, yi1 - 0.012, zb_ - 0.01, zb_ + 0.008, bevel=0.002, seg=1))
        BP.add('oak', K._box(WX0 + 0.012, WX1 - 0.012, yi0 + 0.01, yi0 + 0.03, zb_ - 0.012, zb_ + 0.008, bevel=0.0025, seg=2))
    objs = B.flush(root, 'Wet Kitchen – v7', M) + BP.flush(proot, 'Wet Kitchen – v7 pantry', M)

    # ================= styling (grouped, calm) + lights
    rng = random.Random(7); parts = []
    cream = decor._m_ceramic('#e9e0cf'); terra = decor._m_terracotta('plain'); white = decor._m_ceramic('#f1ece2'); ab = M['bronze']
    # vignette by the hob: leaning board + crock of wooden spoons
    bm_ = K._prism(K._fillet([(-0.15, 0), (0.15, 0), (0.15, 0.38), (0.04, 0.42), (-0.04, 0.42), (-0.15, 0.38)], [0.02, 0.02, 0.03, 0.01, 0.01, 0.03])[0], 0.0, 0.022, top_r=0.004, bot_r=0.004)
    bm_.transform(_RX(90)); bo = K.wood_material('V7 board oak', 'wood_oak_light', ['oak_veneer_03'], '#b88a58', tile=0.6)
    o = obj_from_bm('Wet Kitchen – board', bm_, bo); smooth(o); o.matrix_world = _T(-4.47, WY0 + 0.075, TOPZ) @ _RX(-8) @ _RZ(180); parts.append(o)
    crock = _lathe_obj('Wet Kitchen – utensil crock', [(0.0, 0.0), (0.06, 0.0), (0.065, 0.02), (0.065, 0.15), (0.06, 0.155), (0.055, 0.15), (0.055, 0.012), (0.0, 0.012)], cream, 36)
    crock.location = (-4.62, WY0 + 0.11, TOPZ); parts.append(crock)
    for k, (dx, ln) in enumerate(((-0.015, 0.30), (0.012, 0.27), (0.0, 0.33))):
        parts.append(C.cyl(f'Wet Kitchen – spoon {k}', 0.008, ln, (-4.62 + dx, WY0 + 0.10 + 0.01 * k, TOPZ + 0.01 + ln / 2), bo, segments=10))
    # vignette by the sink: brass soap dish + bar, small plant at the east end under the sconce
    dish = _lathe_obj('Wet Kitchen – brass soap dish', [(0.0, 0.0), (0.045, 0.0), (0.055, 0.012), (0.058, 0.016), (0.052, 0.016), (0.044, 0.006), (0.0, 0.006)], ab, 32)
    dish.location = (-5.56, WY0 + 0.10, TOPZ); dish.scale = (1.0, 0.75, 1.0); parts.append(dish)
    so = C.box('Wet Kitchen – soap', (0.075, 0.05, 0.025), (-5.56, WY0 + 0.10, TOPZ + 0.019), mat('V7 soap', '#e8dcc4', 0.5), bevel=0.01); parts.append(so)
    tw = C.box('Wet Kitchen – linen tea towel', (0.20, 0.14, 0.022), (0, 0, 0), mat('V7 stonewashed linen', '#ddd3bf', 0.9, Sheen_Weight=0.5), bevel=0.008)
    C.add_bump(tw.active_material, scale=900.0, strength=0.25); tw.location = (-5.475, 5.20, TOPZ + 0.011); tw.rotation_euler.z = math.radians(-6); parts.append(tw)
    rx = WX0 + 0.04                                                 # west wall beside the utility door: antique-brass rail + hanging oat linen towel
    parts.append(C.cyl('Wet Kitchen – brass towel rail', 0.008, 0.27, (rx, 5.615, 1.62), ab, segments=20, axis='Y'))
    for yy in (5.49, 5.74):
        parts.append(C.cyl('Wet Kitchen – brass rail bracket %.2f' % yy, 0.011, 0.042, (WX0 + 0.021, yy, 1.62), ab, segments=20, bevel=0.002, axis='X'))
    lin2 = mat('V7 oat linen', '#c9b796', 0.92, Sheen_Weight=0.5); C.add_bump(lin2, scale=900.0, strength=0.25)
    parts.append(C.box('Wet Kitchen – hanging linen towel', (0.008, 0.19, 0.42), (rx + 0.012, 5.60, 1.62 - 0.21), lin2, bevel=0.003))
    parts.append(C.box('Wet Kitchen – hanging linen towel back', (0.008, 0.19, 0.30), (rx - 0.012, 5.60, 1.62 - 0.15), lin2, bevel=0.003))
    parts.append(C.cyl('Wet Kitchen – hanging linen towel fold', 0.02, 0.19, (rx, 5.60, 1.62), lin2, segments=16, axis='Y'))
    parts += _potted('Wet Kitchen – counter plant', -3.97, WY0 + 0.23, TOPZ, rng, r=0.09, h=0.14, ph=0.30)
    sc = VB.make_globe_sconce('Wet Kitchen – brass sconce', ab, r=0.06); sc.matrix_world = _T(WX1, 5.62, 1.72) @ _RZ(-90); parts.append(sc)
    # oak niche accent: herb pot + copper jug
    nx0 = hx1 + 0.035
    o = _lathe_obj('Wet Kitchen – niche brass vessel', [(0.0, 0.0), (0.04, 0.0), (0.06, 0.025), (0.068, 0.06), (0.058, 0.095), (0.045, 0.11), (0.047, 0.115), (0.041, 0.112),
                                                        (0.052, 0.094), (0.061, 0.06), (0.054, 0.027), (0.036, 0.005), (0.0, 0.005)], ab, 48)
    o.location = (nx0 + 0.22, WY0 + 0.17, WU0 + 0.038); parts.append(o)
    jug = _lathe_obj('Wet Kitchen – copper jug', [(0.0, 0.0), (0.05, 0.0), (0.062, 0.04), (0.06, 0.11), (0.045, 0.15), (0.05, 0.17), (0.047, 0.172), (0.042, 0.152), (0.055, 0.11),
                                                    (0.057, 0.04), (0.045, 0.006), (0.0, 0.006)], M['copper'], 40)
    jug.location = (nx0 + 0.52, WY0 + 0.17, WU0 + 0.038); parts.append(jug)
    # pantry: counter niche + glazed shelves, grouped and breathing
    jm = [_grain('V7 rice', '#eee6d6', 1500.0), _grain('V7 toor dal', '#d99a2e', 1200.0), _grain('V7 rajma', '#6e2a22', 300.0), _grain('V7 chana', '#cfa56e', 350.0),
          _grain('V7 green moong', '#6b7a35', 1100.0), _grain('V7 jaggery', '#8a5420', 80.0)]
    lid = M['oak']; jy = (yi0 + yi1) / 2
    # curated: max two of any piece; 1-2 varied pieces per bay, some bays deliberately sparse
    _jar(parts, 'Wet Kitchen – niche jar 0', WX0 + 0.17, jy, TOPZ, 0.085, 0.28, 0.70, jm[0], lid)       # the only two wooden-lid jars
    _jar(parts, 'Wet Kitchen – niche jar 1', WX0 + 0.37, jy + 0.02, TOPZ, 0.065, 0.17, 0.75, jm[1], lid)
    o = obj_from_bm('Wet Kitchen – niche board', K._prism(K._rrect(0, 0, 0.42, 0.30, 0.03, 4), 0.0, 0.025, top_r=0.005, bot_r=0.004), bo); smooth(o)
    o.matrix_world = _T(WX0 + 2 * bw + 0.45, WY1 - 0.03, TOPZ + 0.15) @ _RX(80); parts.append(o)
    sw = decor._m_ceramic('#d9d2c3'); marble = mat('V7 honed marble', '#ece8e2', 0.35); gl = VB.m_clear_glass('V7 jar glass', '#eef3ef', 0.03)
    o = _lathe_obj('Wet Kitchen – niche stoneware crock', [(0.0, 0.0), (0.07, 0.0), (0.078, 0.03), (0.078, 0.29), (0.072, 0.3), (0.066, 0.29), (0.066, 0.012), (0.0, 0.012)], sw, 40)
    o.location = (WX1 - 0.22, jy, TOPZ); parts.append(o)
    o = _lathe_obj('Wet Kitchen – niche marble salt pig', [(0.0, 0.0), (0.045, 0.0), (0.06, 0.03), (0.062, 0.06), (0.05, 0.09), (0.03, 0.1), (0.028, 0.095), (0.045, 0.08),
                                                         (0.05, 0.05), (0.04, 0.012), (0.0, 0.012)], marble, 40)
    o.location = (WX1 - 0.40, jy - 0.06, TOPZ); o.rotation_euler.z = math.radians(30); parts.append(o)
    zl = [zg, bars[0] + 0.008, bars[1] + 0.008]
    def lathe(tag, x, z, prof, m, y=None):
        o = _lathe_obj(f'Wet Kitchen – pantry {tag}', prof, m, 40); o.location = (x, jy if y is None else y, z); parts.append(o); return o
    b0, b1, b2, b3 = (WX0 + i * bw for i in range(4))
    # bay 0: cookbook run (varied spines) / cream plate stack
    x = b0 + 0.05
    for k, (t, h_, d_, c_) in enumerate(((0.032, 0.27, 0.20, '#7b3b2a'), (0.026, 0.24, 0.18, '#2f4a5a'), (0.042, 0.285, 0.21, '#c9b48a'), (0.03, 0.23, 0.17, '#5d6b3f'), (0.036, 0.255, 0.19, '#a5683a'))):
        bk = C.box(f'Wet Kitchen – pantry cookbook {k}', (t, d_, h_), (0, 0, 0), mat(f'V7 book cloth {k}', c_, 0.75), bevel=0.003)
        bk.location = (x + t / 2, WY1 - 0.02 - d_ / 2, zl[0] + h_ / 2); parts.append(bk); x += t + 0.002
    bk.rotation_euler.y = math.radians(9); bk.location.x += 0.024; bk.location.z -= 0.004
    for k in range(5):
        parts.append(C.cyl(f'Wet Kitchen – pantry plate {k}', 0.11 - 0.002 * (k % 2), 0.011, (b0 + 0.31, jy, zl[1] + 0.006 + 0.013 * k), cream, segments=48, bevel=0.003))
    # bay 1: terracotta jug / (empty) / lidded cream crock
    lathe('jug 10', b1 + 0.22, zl[0], [(0.0, 0.0), (0.05, 0.0), (0.065, 0.05), (0.06, 0.15), (0.045, 0.19), (0.055, 0.21), (0.0, 0.21)], terra)
    lathe('lidded crock 12', b1 + bw / 2, zl[2], [(0.0, 0.0), (0.07, 0.0), (0.09, 0.05), (0.09, 0.15), (0.075, 0.18), (0.08, 0.19), (0.03, 0.2), (0.02, 0.23), (0.0, 0.235)], cream)
    # bay 2: stoneware bowl pair / glass decanter
    for k, r in enumerate((0.14, 0.115)):
        o = _bowl(f'Wet Kitchen – pantry bowl 20{k}', r, 0.055 - 0.004 * k, sw); o.location = (b2 + 0.30, jy, zl[0] + k * 0.03); parts.append(o)
    lathe('glass decanter 21', b2 + 0.30, zl[1], [(0.0, 0.0), (0.07, 0.0), (0.075, 0.02), (0.072, 0.12), (0.03, 0.2), (0.018, 0.24), (0.02, 0.26), (0.014, 0.262), (0.012, 0.24),
                                                 (0.024, 0.2), (0.066, 0.12), (0.069, 0.02), (0.064, 0.006), (0.0, 0.006)], gl)
    lathe('decanter stopper 21', b2 + 0.30, zl[1] + 0.25, [(0.0, 0.0), (0.011, 0.0), (0.011, 0.02), (0.022, 0.035), (0.016, 0.055), (0.0, 0.06)], gl)
    # bay 3: ribbed glass jar with brass lid + brass canister / terracotta crock
    rj = C.cyl('Wet Kitchen – pantry ribbed glass jar 30', 0.07, 0.20, (b3 + 0.17, jy, zl[0] + 0.10), gl, segments=18)
    for pl in rj.data.polygons: pl.use_smooth = False
    parts += [rj, C.cyl('Wet Kitchen – pantry ribbed jar contents 30', 0.062, 0.13, (b3 + 0.17, jy, zl[0] + 0.07), jm[3], segments=18),
              C.cyl('Wet Kitchen – pantry ribbed jar brass lid 30', 0.074, 0.018, (b3 + 0.17, jy, zl[0] + 0.209), ab, segments=40, bevel=0.004),
              C.cyl('Wet Kitchen – pantry brass canister 30', 0.055, 0.16, (b3 + 0.37, jy + 0.02, zl[0] + 0.08), ab, segments=40, bevel=0.002),
              C.cyl('Wet Kitchen – pantry brass canister lid 30', 0.057, 0.02, (b3 + 0.37, jy + 0.02, zl[0] + 0.17), ab, segments=40, bevel=0.004)]
    lathe('crock 31', b3 + bw / 2, zl[1], [(0.0, 0.0), (0.06, 0.0), (0.075, 0.05), (0.075, 0.17), (0.055, 0.21), (0.0, 0.21)], terra)
    # lights: copper bell pendant on the aisle centreline (bottom 2.10 m), two brass-trim downlights over the worktop, hood lights, soft pantry glow
    pend = _bell_pendant('Wet Kitchen – copper bell pendant', M, drop=0.80, R=0.13); pend.location = ((WX0 + WX1) / 2, (YT + PYF) / 2 - 0.05, H); parts.append(pend)
    for i, (x, y) in enumerate(((-5.95, CYL_Y), (-4.12, CYL_Y))):
        parts.append(_brass_cylinder(f'Wet Kitchen – brass ceiling cylinder {i}', x, y))
    for k, sx in enumerate((HOOD_CX - 0.22, HOOD_CX + 0.22)):
        parts.append(VB._light(f'Wet Kitchen – hood light {k}', 'SPOT', (sx, 5.10, HB - 0.015), 7.0, aim=(sx, 5.10, 0.0), size=0.02, spot=80))
    for b in range(4):
        li = VB._light(f'Wet Kitchen – pantry glow {b}', 'AREA', (WX0 + (b + 0.5) * bw, PYF + 0.12, ztop - 0.02), 2.5, aim=(WX0 + (b + 0.5) * bw, PYF + 0.2, 0), sx=bw - 0.12, sy=0.03)
        li.visible_camera = False; li.visible_glossy = False; parts.append(li)
    for k, (x0_, x1_) in enumerate(((WX0, hx0 - 0.035), (hx1 + 0.035, WX1))):
        li = VB._light(f'Wet Kitchen – under-unit glow {k}', 'AREA', ((x0_ + x1_) / 2, WY0 + WU_D - 0.06, WU0 - 0.012), 6.0, aim=((x0_ + x1_) / 2, WY0 + WU_D - 0.1, 0), sx=x1_ - x0_ - 0.08, sy=0.02)
        li.visible_camera = False; li.visible_glossy = False; parts.append(li)
    for b in range(4):                                        # one soft concealed glow under each glazed shelf (front edge), 2700 K
        for k, zb_ in enumerate(bars):
            li = VB._light(f'Wet Kitchen – pantry shelf glow {b}{k}', 'AREA', (WX0 + (b + 0.5) * bw, PYF + 0.09, zb_ - 0.013), 1.6, aim=(WX0 + (b + 0.5) * bw, PYF + 0.15, 0), sx=bw - 0.14, sy=0.03)
            li.visible_camera = False; li.visible_glossy = False; parts.append(li)
    li = VB._light('Wet Kitchen – niche glow', 'AREA', ((WX0 + WX1) / 2, PYF + 0.05, zg - 0.03), 5.0, aim=((WX0 + WX1) / 2, PYF + 0.1, 0), sx=LW - 0.1, sy=0.02)
    li.visible_camera = False; li.visible_glossy = False; parts.append(li)
    # cream flat-weave runner
    rug = soft.make_rug('Wet Kitchen – cream flatweave runner', 1.75, 0.66, pattern='dhurrie', colors=['#ebe3d2', '#cdbfa6', '#b8a68a', '#ddd2bf', '#a8977b', '#c8baa2'], seed=11)
    rug.location = ((WX0 + WX1) / 2, (YT + PYF) / 2, 0.0); parts.append(rug)
    ispan = lambda q: any(t in q.name for t in ('pantry', 'niche jar', 'niche board', 'niche stoneware', 'niche marble', 'niche glow'))
    adopt(root, *[q for q in parts if q.parent is None and not ispan(q)]); adopt(proot, *[q for q in parts if q.parent is None and ispan(q)])
    for q in C.family(root) + C.family(proot):                 # every lamp warm white 2700 K (blackbody)
        if q.type == 'LIGHT':
            q.data.color = (1, 1, 1); q.data.use_temperature = True; q.data.temperature = 2700
            if not q.visible_camera: q.visible_transmission = False      # hidden strips stay hidden behind the cabinet glass
            if q.data.type in ('SPOT', 'POINT'): q.visible_camera = False   # the warm lens / opal glows; never a white LED point
    _link(root, coll); _link(proot, coll)
    LOG('v7: pantry root has %d objects, fitout root %d' % (len(C.family(proot)), len(C.family(root))))
    LOG('v7: wet kitchen built:', len(objs), 'batch objects +', len(parts), 'pieces; aisle %.2f m (worktop edge %.3f -> pantry %.3f)' % (PYF - YT, YT, PYF))
    return root

UDOOR = 'Door Utility / Drying – Wet Kitchen'
def restyle_utility_door(casing=True):
    """utility door in the shared old teak with antique-brass hardware; the raised-panel leaf mesh is REPLACED IN PLACE by a simple shaker
    leaf (same envelope, 110 mm stiles, 8 mm proud frame both faces) so whatever later moves / re-swings the leaf object carries it; the lever
    roses are spread to sit on the new frame. casing=True adds an 80 x 20 mm teak casing on the wet-kitchen face (v7 opening only: the moved
    v8 opening has a 36 mm nib to the sink apron, so v8 keeps a flush teak lining instead). Idempotent. -> the teak material"""
    teak = m_old_teak(); ab = m_antique_brass()
    d = bpy.data.objects.get(UDOOR) or bpy.data.objects.get('v8_wallfix ' + UDOOR)       # v8_wallfix (run first) renames the door
    if not d: LOG('v7: WARNING utility door missing'); return teak
    un = d.name
    for q in C.family(d):
        if q.type != 'MESH': continue
        for sl in q.material_slots:
            m0 = sl.material
            if m0 and m0.name in ('Door teak', 'Brass door hardware'):
                sl.link = 'OBJECT'; sl.material = teak if m0.name == 'Door teak' else ab
    lf = bpy.data.objects.get(un + ' leaf')
    if lf and not lf.get('v8_shaker'):
        lo, hi = C.bounds([lf]); sz = hi - lo; ax = 0 if sz.x > sz.y else 1                 # leaf width along x (open) or y (closed)
        c = (lo + hi) / 2; t = min(sz.x, sz.y); w = max(sz.x, sz.y); z0, z1 = lo.z, hi.z; st = 0.11
        boxes = [(lo.x, hi.x, lo.y, hi.y, z0, z1)]
        for sgn in (-1, 1):
            off = sgn * (t / 2 + 0.004)
            for u0, u1, zz0, zz1 in ((0, st, z0, z1), (w - st, w, z0, z1), (st, w - st, z1 - st, z1), (st, w - st, z0, z0 + 0.2), (st, w - st, z0 + 0.74, z0 + 0.86)):
                if ax == 0: boxes.append((lo.x + u0, lo.x + u1, c.y + off - 0.004, c.y + off + 0.004, zz0, zz1))
                else: boxes.append((c.x + off - 0.004, c.x + off + 0.004, lo.y + u0, lo.y + u1, zz0, zz1))
        teak_x = K.wood_material('V7 old teak across', 'wood_oak_dark', ['oak_veneer_03', 'oak_veneer_01'], '#735232', tile=0.9, rough_mul=0.95, rough_add=0.15, across=True)
        bm = bmesh.new(); inv = lf.matrix_world.inverted()
        for bi, b in enumerate(boxes):                               # rails (|z| short, long in plan) take the across-grain teak (index 1)
            rail = (b[5] - b[4]) < 0.25 and bi > 0
            bb = K._box(*b, bevel=0.003, seg=1); bb.transform(inv)
            for f in bb.faces: f.material_index = 1 if rail else 0
            me = bpy.data.meshes.new('tmp'); bb.to_mesh(me); bb.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
        me = bpy.data.meshes.new(UDOOR + ' shaker leaf'); bm.to_mesh(me); bm.free()
        for pl in me.polygons: pl.use_smooth = False
        me.materials.append(teak); me.materials.append(teak_x); lf.data = me; lf['v8_shaker'] = 1
        for sl in lf.material_slots: sl.link = 'DATA'
        hd = bpy.data.objects.get(un + ' handle')
        if hd:                                                       # spread the lever pair by 2 x 8 mm onto the new frame
            hs = C.bounds([hd]); hw_ = (hs[1] - hs[0])[1 - ax]; f = (hw_ + 0.016) / hw_
            if ax == 0: hd.scale.y *= f
            else: hd.scale.x *= f
    if casing and not bpy.data.objects.get('Utility door – teak casing'):
        li = bpy.data.objects.get(un + ' lining'); cx = WX0 + 0.010
        if li: lo_, hi_ = C.bounds([li]); y0_, y1_ = lo_.y, hi_.y
        else: y0_, y1_ = UD_Y0, UD_Y1
        UD = (y0_, y1_)
        cs = [C.box('Utility door – teak casing jamb S', (0.020, 0.080, 2.088), (cx, UD[0] - 0.030, 1.044), teak, bevel=0.003),
              C.box('Utility door – teak casing jamb N', (0.020, 0.080, 2.088), (cx, UD[1] + 0.030, 1.044), teak, bevel=0.003),
              C.box('Utility door – teak casing head', (0.022, UD[1] - UD[0] + 0.14, 0.080), (cx + 0.001, (UD[0] + UD[1]) / 2, 2.13), teak, bevel=0.003)]
        _link(VB._root('Utility door – teak casing', cs), _coll('Wet Kitchen'))
    LOG('v7: utility door: shaker old-teak leaf, teak lining%s, antique-brass lever + hinges' % (' + 80 mm casing' if casing else ''))
    return teak

def tidy_neighbours():
    """wet-kitchen floor to warm terracotta tile, passage disc light -> antique-brass flush globe, mandir 0.3 m clear of the passage arch"""
    fl = bpy.data.objects.get('Floor Wet Kitchen'); terra = bpy.data.materials.get('PBR Floor terra')
    if fl and terra: fl.data.materials.clear(); fl.data.materials.append(terra); LOG('v7: Floor Wet Kitchen -> PBR Floor terra')
    fx = bpy.data.objects.get('Passage & Linen – Light fixture')
    if fx:
        x, y = fx.matrix_world.translation.x, fx.matrix_world.translation.y; ab = bpy.data.materials.get('Antique brass') or VB.m_brass()
        _kill('Passage & Linen – Light fixture')
        r = _brass_cylinder('Passage & Linen – brass ceiling cylinder', x, y, energy=22.0, spot=80); _link(r, _coll('Passage & Linen'))
        lt = bpy.data.objects.get('Passage & Linen – Light')
        if lt: lt.data.energy *= 0.5; lt.location.z = H - 0.12; lt.data.use_temperature = True; lt.data.temperature = 2700; lt.data.color = (1, 1, 1)   # fill, below the cylinder
    md = bpy.data.objects.get('Dining – Mandir #46'); con = bpy.data.objects.get('Dining – Console #41')
    if md:
        lo, hi = C.bounds([q for q in C.family(md) if q.type == 'MESH']); room = 0.3
        if con:
            clo, chi = C.bounds([q for q in C.family(con) if q.type == 'MESH']); room = min(0.3, clo.y - 0.02 - hi.y)
        md.location.y += max(0.0, room); LOG('v7: mandir moved north by %.3f (arch return at y -0.283, mandir was at %.3f)' % (room, lo.y))
    _wardrobe87()
    teak = restyle_utility_door(casing=True)
    _lounge_vignette(teak)
    sk = [C.box('Kitchen arch – teak skirting W', (0.68, 0.012, 0.10), (-3.18, 3.942, 0.05), teak, bevel=0.002),   # dining face, stops at the reveals
          C.box('Kitchen arch – teak skirting E', (0.536, 0.012, 0.10), (0.768, 3.942, 0.05), teak, bevel=0.002)]
    r = VB._root('Kitchen arch – teak skirting', sk); _link(r, _coll('Structure'))
    LOG('v7: teak skirting on the dining face of the kitchen arch piers: x -3.52..-2.84 and 0.50..1.036 (y 3.936..3.948)')
    wb = bpy.data.objects.get('West Balcony – Decor')                # the low-poly cartoon tree seen through the utility window
    if wb and wb.type == 'MESH':
        idx = {i for i, sl in enumerate(wb.material_slots) if sl.material and sl.material.name in ('Wood trunk', 'leaf', 'leaf2')}
        bm = bmesh.new(); bm.from_mesh(wb.data); dead = [f for f in bm.faces if f.material_index in idx]
        bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(wb.data); bm.free()
        LOG('v7: West Balcony – Decor: removed %d faces of the low-poly tree (trunk/leaf/leaf2)' % len(dead))
    ud = bpy.data.objects.get('Utility / Drying – Decor')            # seen through the wet-kitchen door: no blue/steel appliance, no white box
    if ud:
        enamel = mat('V7 appliance enamel', '#ece6da', 0.35, Coat_Weight=0.3, Coat_Roughness=0.15)
        swap = {'steel': enamel, 'Fabric white': enamel, 'cab': bpy.data.materials.get('Sage paint'), 'Stone stone': bpy.data.materials.get('Terrazzo worktop')}
        for sl in ud.material_slots:
            m0 = sl.material
            if m0 and swap.get(m0.name):
                sl.link = 'OBJECT'; sl.material = swap[m0.name]
        LOG('v7: Utility decor (object-level slots): steel + Fabric white (washer) -> V7 appliance enamel, cab -> Sage paint, stone -> Terrazzo worktop')

def _lounge_vignette(teak):
    """05 frames the passage arch from the family lounge: the table lamp stands on a ~600 mm old-teak side table with the potted plant on the
    floor beside it; the passage wall sconce (no 150 mm clearance between the bedroom-1 casing and the arch) is removed - the passage keeps its
    antique-brass ceiling cylinder"""
    lamp = bpy.data.objects.get('Family Lounge – Table lamp #128'); pl = bpy.data.objects.get('Family Lounge – Plant #136')
    tx, ty = -2.88, -2.40                                            # clear of the sofa-back console (x >= -2.64) by 20 mm
    if lamp:
        top = 0.60; B = K._Batch()
        B.add('teak', K._box(tx - 0.22, tx + 0.22, ty - 0.20, ty + 0.20, top - 0.03, top, bevel=0.004, seg=2))
        B.add('teak', K._box(tx - 0.19, tx + 0.19, ty - 0.17, ty + 0.17, 0.12, 0.14, bevel=0.003, seg=1))            # low shelf
        for sx in (-1, 1):
            for sy in (-1, 1): B.add('teak', K._box(tx + sx * 0.19 - 0.02, tx + sx * 0.19 + 0.02, ty + sy * 0.17 - 0.02, ty + sy * 0.17 + 0.02, 0.0, top - 0.03, bevel=0.003, seg=1))
        r = new_root('Family Lounge – teak side table'); B.flush(r, 'Family Lounge – teak side table', {'teak': teak}); _link(r, _coll('Family Lounge'))
        mw = lamp.matrix_world.copy(); lo, hi = C.bounds([q for q in C.family(lamp) if q.type == 'MESH'])
        mw.translation += Vector((tx - (lo.x + hi.x) / 2, ty - (lo.y + hi.y) / 2, top - lo.z)); lamp.matrix_world = mw
    if pl:
        mw = pl.matrix_world.copy(); mw.translation.x, mw.translation.y = tx - 0.42, ty + 0.30; pl.matrix_world = mw
    for n in ('Passage & Linen – Wall sconce #89', 'Lamp 17'):
        if bpy.data.objects.get(n): _kill(n)
    LOG('v7: lounge vignette: lamp on a 600 mm teak side table at (%.2f, %.2f), plant on the floor beside it; passage sconce removed' % (tx, ty))

def _wardrobe87():
    """the passage wardrobe the new arch frames: teak inset-shaker door frames, a scribed teak filler + crown to the ceiling, timber plinth"""
    root = bpy.data.objects.get('Passage & Linen – Wardrobe #87')
    if not root: return
    oak = K.wood_material('V7 teak joinery', 'wood_oak_mid', ['oak_veneer_01', 'oak_veneer_03'], '#7e5230', tile=0.9, rough_mul=0.95, rough_add=0.14)   # flat's teak family
    kids = [q for q in C.family(root) if q.type == 'MESH']
    ab = bpy.data.materials.get('Antique brass')
    for q in kids:
        q.data.materials.clear(); q.data.materials.append(ab if ('pull' in q.name and ab) else oak)
    lo, hi = C.bounds(kids)
    for q in kids:
        if 'pull' in q.name: q.location.x += 0.014                  # pulls stay proud of the new frames
    doors = sorted([q for q in kids if q.name.split(' ')[-1].startswith('door')], key=lambda q: C.bounds([q])[0].y)
    parts = []
    for i, d in enumerate(doors):                                   # 60 mm stiles/rails, 14 mm proud = inset-shaker read on the slab doors
        dl, dh = C.bounds([d]); x = dh.x + 0.007; fw = 0.06; y0, y1, z0, z1 = dl.y, dh.y, dl.z, dh.z
        for nm, (sy, sz, cy, cz) in {'l': (fw, z1 - z0, y0 + fw / 2, (z0 + z1) / 2), 'r': (fw, z1 - z0, y1 - fw / 2, (z0 + z1) / 2),
                                       'b': (y1 - y0 - 2 * fw, fw + 0.02, (y0 + y1) / 2, z0 + (fw + 0.02) / 2),
                                       't': (y1 - y0 - 2 * fw, fw, (y0 + y1) / 2, z1 - fw / 2),
                                       'm': (y1 - y0 - 2 * fw, fw * 0.8, (y0 + y1) / 2, z0 + 0.38 * (z1 - z0))}.items():
            parts.append(C.box('Passage & Linen – Wardrobe #87 shaker %d%s' % (i, nm), (0.014, sy, sz), (x, cy, cz), oak, bevel=0.003))
    xb, xfr = lo.x, hi.x
    if hi.z < H - 0.01:                                             # scribed filler from the carcass top to the ceiling + 45 mm crown
        parts.append(C.box('Passage & Linen – Wardrobe #87 scribe', (xfr - xb, hi.y - lo.y, H - hi.z + 0.002), ((xb + xfr) / 2, (lo.y + hi.y) / 2, (hi.z + H) / 2 + 0.001), oak))
        parts.append(C.box('Passage & Linen – Wardrobe #87 crown', (0.03, hi.y - lo.y + 0.02, 0.045), (xfr + 0.012, (lo.y + hi.y) / 2, H - 0.0225), oak, bevel=0.006))
        parts.append(C.box('Passage & Linen – Wardrobe #87 frieze', (0.016, hi.y - lo.y, 0.05), (xfr + 0.004, (lo.y + hi.y) / 2, hi.z + 0.025), oak, bevel=0.003))
    for p in parts:
        p.parent = root; p.matrix_parent_inverse = root.matrix_world.inverted()
        for c in p.users_collection: c.objects.unlink(p)
        for c in root.users_collection: c.objects.link(p)
    LOG('v7: Wardrobe #87 -> V7 teak joinery, %d shaker/scribe parts, filler %.3f..%.1f' % (len(parts), hi.z, H))

# ================================================================================================ entry
def apply(log=print):
    global LOG; LOG = log
    sc = bpy.context.scene
    if sc.get('v7_kitchen_applied'): log('v7: already applied'); return
    for n in REMOVE: _kill(n)
    build_kitchen_arch(); build_passage_arch(); build_wet_kitchen(); tidy_neighbours()
    bpy.context.view_layer.update(); sc['v7_kitchen_applied'] = 1

if __name__ == '__main__':
    src = os.path.join(S, 'out', 'v5.blend'); dst = os.path.join(S, 'out', 'v7.blend')
    bpy.ops.wm.open_mainfile(filepath=src)
    apply()
    bpy.ops.wm.save_as_mainfile(filepath=dst, copy=True)
    print('saved', dst)
