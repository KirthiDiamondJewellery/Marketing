"""v8 DININGWALL: the dining room's west wall, rebuilt as one hand-finished terracotta clay-limewash wall with a single tall arched niche.

Client / audit #28: "the tropical palm wallpaper in the dining room stops abruptly". Audit #39: the end armchairs' arms run ~9.5 cm into the
table footprint.

Design (client decisions, Dec 4): option B chosen - "colour and clash", "the colour must end at the architectural features", "nothing may be
recessed into this wall", "it has to extend till the living room brick wall".
  ONE continuous solid peacock-teal limewash field (true albedo #0e5c68 / #156870; previews graded at 3500 K white balance) on the west
  wall line x -3.444: from the kitchen-arch inside corner, over the powder-room door head, along the dining wall, across the passage-arch
  wall (the arch reveal stays white lime, the colour edge is the opening arris, a reeded teak pilaster frames each side of the arch), along
  the family-lounge west wall to its south inside corner, and 147 mm round onto the south wall where it stops against the exposed-brick
  TV wall. Teal, burnt orange, antique brass and old teak clash on purpose with the jacquard / mustard chairs (no print on the wall).
  Accent: a tall surface-mounted arched old-teak vitrine (glazed display bay at eye height, closed cupboard above, crown scribed to the
  west wall plate), burnt-orange lime interior, brass lota / clay diya / brass surahi, hidden 2700 K strips.
  No cane / rattan / woven panels anywhere (v8_cane runs after this package; the sideboard's footprint and position are never changed).

What apply() does (on whatever blend is open; idempotent via scene['v8_diningwall_applied']):
  1. deletes the palm-wallpaper faces in the dining room - the ONLY geometry removed from 'Walls' (no boolean, no recess, no other face);
  2. 'v8_diningwall wall finish': a flat 25 mm slab in the old wallpaper volume (x -3.469..-3.444) on the dining west wall, floor to the
     underside of the v7 west plate / north header, passage-arch wall to the door lining and over the door head to the kitchen-arch face;
     the run continues by re-colouring the passage-arch wall face and the family-lounge west wall face (material only) and a 5 mm return
     overlay on the south wall up to the brick (REPORT['run'] lists it in plan coordinates);
  3. two reeded teak pilasters framing the passage arch (wall-plate teak, 43 mm proud, plinth + two-tier capital to the plate); the mandir
     moved north as far as the sideboard allows;
  4. teak door architrave on 24 mm plinth blocks; 100 x 18 teak skirting with mitred returns on the dining walls (skips runs covered by
     'v8_skirting*');
  5. the tall arched vitrine with its contents and lights;
  6. dining set: #39 end armchairs (arms 2 cm clear), bench pushed in (walkway 0.91 m), rug scaled so every leg is on it + thinned to 8 mm,
     set lifted onto it; 7. powder-room door leaf 30 deg ajar (door_ajar=False keeps it open for the walkthrough), powder bulbs 2700 K;
  8. dining pendants -> shared 'Antique brass', raised 8 cm, warm bulbs + opal linings; mandir -> old teak; sideboard lamp bases ->
     burnt-orange glaze; table bud vase -> teal glass; candlestick -> Antique brass.

    python3 v8_diningwall.py <in.blend> <out.blend>
    import v8_diningwall; v8_diningwall.apply(log=print)      # returns a report dict
"""
import bpy, bmesh, math, os, sys, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

PFX = 'v8_diningwall '
DX0, DY0, DX1, DY1 = -3.47, -0.41, 1.03, 4.02            # tour/rooms.json 'Dining'
XW = -3.469                                              # dining face of the structural west wall
XF = -3.444                                              # new finished face (= old wallpaper face)
XB = -3.5685                                             # back of the skin (0.5 mm in front of the Bedroom-1 face x -3.569)
DOOR_Y0, DOOR_Y1, DOOR_H = 3.199, 3.943, 2.10            # powder-room door opening in the west wall
LIN_IN_S, LIN_IN_N, LIN_HEAD = 3.220, 3.920, 2.060       # inner faces of the door lining
CEIL = 2.90
NICHE_W, NICHE_SILL, NICHE_CROWN, NICHE_BACK = 0.46, 0.90, 2.10, -3.5645   # back 4.5 mm in front of the Bedroom-1 face: 12 cm deep
ARR = 0.018                                              # rounded arris on the niche opening
ARCH_W, ARCH_T, ARCH_REVEAL = 0.075, 0.020, 0.005        # architrave width / thickness / reveal on the lining
FILL_W, FILL_X = 60.0, 0.3
OLD_TEAK_TONE = 0.82                                     # one old-teak tone for mandir / vitrine / pilasters (W re-points 'Door teak' to the #7a4f2c veneer)
PB_T, PB_H, PB_X = 0.024, 0.165, 0.004                   # plinth blocks: thickness (> skirting 18 mm), height, overhang each side
SK_H, SK_T, SK_BEV = 0.100, 0.018, 0.0025                # skirting 100 x 18, top bevel
SHELF_Z, SHELF_T, LIP_H = 1.40, 0.030, 0.015
WARM = (1.0, 0.70, 0.43)                                 # ~2700 K
LOG = print
REPORT = {'removed': [], 'moved': [], 'created': [], 'modified': [], 'notes': []}


# ------------------------------------------------------------------------------------------------ helpers
def _lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c) + (1.0,)


def _ob(name):
    """v8_wallfix (runs first in the shipped chain) rebuilds changed openings as 'v8_wallfix <name>'"""
    return bpy.data.objects.get(name) or bpy.data.objects.get('v8_wallfix ' + name)


POWDER_DOOR = 'Door Powder Room – Dining'


def _door_geometry():
    """read the powder-room door opening from its lining (v5 or v8_wallfix rebuild: head 2.10 -> 2.40); falls back to the v5 numbers"""
    global DOOR_Y0, DOOR_Y1, DOOR_H, LIN_IN_S, LIN_IN_N, LIN_HEAD
    lin = _ob(POWDER_DOOR + ' lining')
    if not lin: return
    lo, hi = _bounds([lin])
    DOOR_Y0, DOOR_Y1, DOOR_H = round(lo.y, 3), round(hi.y, 3), round(hi.z, 3)
    LIN_IN_S, LIN_IN_N, LIN_HEAD = DOOR_Y0 + 0.021, DOOR_Y1 - 0.023, DOOR_H - 0.040
    REPORT['notes'].append(f'powder-room door from {lin.name}: y {DOOR_Y0}..{DOOR_Y1}, head {DOOR_H}')


def _bounds(objs):
    lo = Vector((1e9, 1e9, 1e9)); hi = -lo
    for o in objs:
        for c in o.bound_box:
            p = o.matrix_world @ Vector(c); lo = Vector(map(min, lo, p)); hi = Vector(map(max, hi, p))
    return lo, hi


def _family(o):
    out = [o]
    for c in o.children: out += _family(c)
    return out


def _coll():
    c = bpy.data.collections.get('v8_diningwall')
    if not c: c = bpy.data.collections.new('v8_diningwall'); bpy.context.scene.collection.children.link(c)
    return c


def _new_obj(name, bm, mats):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(name, me); _coll().objects.link(o)
    REPORT['created'].append(name)
    return o


def _box_bm(x0, x1, y0, y1, z0, z1, bm=None, mi=0):
    bm = bm or bmesh.new()
    r = bmesh.ops.create_cube(bm, size=1.0); vs = r['verts']
    bmesh.ops.scale(bm, vec=(x1 - x0, y1 - y0, z1 - z0), verts=vs)
    bmesh.ops.translate(bm, vec=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), verts=vs)
    for f in {f for v in vs for f in v.link_faces}: f.material_index = mi
    return bm


def _bevel_box(name, x0, x1, y0, y1, z0, z1, m, off=0.003):
    bm = _box_bm(x0, x1, y0, y1, z0, z1)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=off, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
    _box_uv(bm)
    o = _new_obj(name, bm, [m])
    for p in o.data.polygons: p.use_smooth = True
    _tone(o, 0.95)
    return o


def _tone(o, v):
    """the scene's timber materials ('Door teak' ...) multiply base colour by a per-corner 'tone' attribute: missing = black"""
    a = o.data.color_attributes.get('tone') or o.data.color_attributes.new('tone', 'FLOAT_COLOR', 'CORNER')
    for d in a.data: d.color = (v, v, v, 1.0)


def _box_uv(bm, s=2.4):
    """box-projected UVs in metres (the textured timber materials read UVs; long axis of each face along U so the grain runs lengthwise)"""
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i])); a, b = [i for i in range(3) if i != ax]
        cs = [l.vert.co for l in f.loops]
        if (max(c[a] for c in cs) - min(c[a] for c in cs)) < (max(c[b] for c in cs) - min(c[b] for c in cs)): a, b = b, a
        for l in f.loops: l[uv].uv = (l.vert.co[a] * s, l.vert.co[b] * s)


def _lathe(name, prof, m, seg=48):
    """solid of revolution about local z from a (r, z) profile running bottom-centre -> top-centre"""
    bm = bmesh.new(); rings = []
    for r, z in prof:
        if r < 1e-6: rings.append([bm.verts.new((0, 0, z))]); continue
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1 and len(b) == 1: continue
        if len(a) == 1:
            for i in range(seg): bm.faces.new((a[0], b[i], b[(i + 1) % seg]))
        elif len(b) == 1:
            for i in range(seg): bm.faces.new((a[i], a[(i + 1) % seg], b[0]))
        else:
            for i in range(seg): bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = _new_obj(name, bm, [m])
    for p in o.data.polygons: p.use_smooth = True
    return o


def _wear(o, r0=0.80):
    """'v8_wear' corner attribute for 'Antique brass': 1 on the proudest part of a turned vessel (radius >= r0 * max radius), fading out"""
    me = o.data; rmax = max((v.co.x ** 2 + v.co.y ** 2) ** 0.5 for v in me.vertices) or 1.0
    a = me.attributes.get('v8_wear') or me.attributes.new('v8_wear', 'FLOAT', 'CORNER')
    for li, l in enumerate(me.loops):
        c = me.vertices[l.vertex_index].co; r = (c.x ** 2 + c.y ** 2) ** 0.5 / rmax
        a.data[li].value = max(0.0, min(1.0, (r - r0) / (1.0 - r0))) ** 1.5


def _oxide(o, bands):
    """'v8_oxide' corner attribute: 1 inside the given local z bands [(z0, z1), ...] (neck / foot recesses), feathered 3 mm"""
    me = o.data; a = me.attributes.get('v8_oxide') or me.attributes.new('v8_oxide', 'FLOAT', 'CORNER')
    for li, l in enumerate(me.loops):
        z = me.vertices[l.vertex_index].co.z; v = 0.0
        for z0, z1 in bands: v = max(v, min(1.0, max(0.0, min(z - z0, z1 - z) / 0.003 + 0.5)))
        a.data[li].value = v * 0.85


# ------------------------------------------------------------------------------------------------ materials
def _limewash(name, base, scale=1.0, base2=None, relief=1.0, cloud=0.16, stroke=0.06):
    """hand-applied lime, world-space (seamless across skin, pier, niche). Built to read at frame scale:
    - clouds 0.4-0.7 m at +-16 % value, hue drifting between `base` and `base2`
    - chalky bloom: lighter, ~20 % desaturated patches where the lime dried thin
    - two crossing families of brush ARCS (20-40 cm, from distorted ring waves) at +-6 %
    - fine mineral grain; relief 0.5 mm; roughness 0.90-0.97"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    out = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    geo = N.new('ShaderNodeNewGeometry')
    def mapping(scale_xyz, loc=(0, 0, 0), rot=(0, 0, 0)):
        mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale_xyz; mp.inputs['Location'].default_value = loc
        mp.inputs['Rotation'].default_value = tuple(math.radians(r) for r in rot)
        L.new(geo.outputs['Position'], mp.inputs['Vector']); return mp
    def noise(sc, detail, rough, loc=(0, 0, 0), dist=0.0):
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Detail'].default_value = detail; nz.inputs['Roughness'].default_value = rough
        nz.inputs['Distortion'].default_value = dist; nz.inputs['Scale'].default_value = 1.0
        L.new(mapping((sc, sc, sc), loc).outputs['Vector'], nz.inputs['Vector']); return nz.outputs['Fac']
    def arcs(sc, loc, rot):
        wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.rings_direction = 'SPHERICAL'
        wv.inputs['Scale'].default_value = 1.0; wv.inputs['Distortion'].default_value = 4.0; wv.inputs['Detail'].default_value = 3.0
        wv.inputs['Detail Scale'].default_value = 1.5
        L.new(mapping((sc, sc, sc), loc, rot).outputs['Vector'], wv.inputs['Vector']); return wv.outputs['Fac']
    def rng(src, a, b, f0, f1):
        mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = f0; mr.inputs['From Max'].default_value = f1
        mr.inputs['To Min'].default_value = a; mr.inputs['To Max'].default_value = b; L.new(src, mr.inputs['Value']); return mr.outputs['Result']
    def op(o, a, b):
        mn = N.new('ShaderNodeMath'); mn.operation = o
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): mn.inputs[i].default_value = v
            else: L.new(v, mn.inputs[i])
        return mn.outputs['Value']
    clouds = noise(1.25 * scale, 4.0, 0.55, dist=0.35)                   # 0.6-1.0 m isotropic cloud (world space, uniform scale)
    huen = noise(1.1 * scale, 2.0, 0.5, loc=(7.3, 1.1, 3.7))
    chalk = noise(1.4 * scale, 3.0, 0.6, loc=(2.2, 9.1, 4.4))
    a1 = arcs(3.2 * scale, (0.3, 0.7, 0.2), (0, 0, 0)); a2 = arcs(2.6 * scale, (5.1, 2.3, 1.7), (90, 30, 0))
    strokes = op('MAXIMUM', a1, a2)
    grain = noise(230.0, 3.0, 0.5)
    # colour: base <-> base2 by hue noise, value +-16 % by clouds, +-6 % by arcs
    cm = N.new('ShaderNodeMix'); cm.data_type = 'RGBA'; cm.inputs['A'].default_value = _lin(base); cm.inputs['B'].default_value = _lin(base2 or base)
    L.new(rng(huen, 0.0, 1.0, 0.35, 0.65), cm.inputs['Factor'])
    val = op('MULTIPLY', rng(clouds, 1 - cloud, 1 + cloud, 0.32, 0.68), rng(strokes, 1 - stroke, 1 + stroke, 0.2, 0.8))
    vm = N.new('ShaderNodeVectorMath'); vm.operation = 'SCALE'; L.new(cm.outputs['Result'], vm.inputs[0]); L.new(val, vm.inputs['Scale'])
    # chalky bloom: lighter + desaturated where `chalk` is high
    hs = N.new('ShaderNodeHueSaturation'); L.new(vm.outputs['Vector'], hs.inputs['Color'])
    cf = rng(chalk, 0.0, 1.0, 0.55, 0.72)
    L.new(rng(cf, 1.0, 1.12, 0.0, 1.0), hs.inputs['Value'])                  # chalky bloom lifts VALUE only (no hue / saturation drift)
    L.new(hs.outputs['Color'], bs.inputs['Base Color'])
    L.new(rng(strokes, 0.97, 0.90, 0.2, 0.8) if relief <= 1.0 else rng(strokes, 0.78, 0.55, 0.2, 0.8), bs.inputs['Roughness'])   # tadelakt: burnished
    h = op('ADD', op('MULTIPLY', strokes, 0.6), op('ADD', op('MULTIPLY', clouds, 0.4), op('MULTIPLY', grain, 0.5)))
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = min(1.0, 0.45 * relief); bp.inputs['Distance'].default_value = 0.0005 * relief
    L.new(h, bp.inputs['Height']); L.new(bp.outputs['Normal'], bs.inputs['Normal'])
    L.new(bs.outputs['BSDF'], out.inputs['Surface'])
    return m


def _mat(name, fallback_hex, rough=0.5, metal=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = _lin(fallback_hex); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m


def _antique_brass():
    """shared 'Antique brass' (STYLE.md), tuned to read on large smooth pieces (pendant cones) as well as small vessels:
    base #8a6a32-#9a7638 (lower saturation), roughness 0.38-0.55 from a 20-40 cm noise, ~15 % darkening towards the top of each piece
    (generated z), brown-green oxide #4a3a1c in crevices / at the rim bead and canopy collar (AO, local) and where a 'v8_oxide' attribute is
    painted (vessel necks / feet); rubbed brighter, smoother metal on convex rims (pointiness) and where 'v8_wear' is painted (vessel bellies)"""
    m = bpy.data.materials.get('Antique brass')
    if m: return m
    m = bpy.data.materials.new('Antique brass'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    bs = N.get('Principled BSDF'); bs.inputs['Metallic'].default_value = 1.0
    tc = N.new('ShaderNodeTexCoord'); geo = N.new('ShaderNodeNewGeometry')
    def op(o, a, b, clamp=False):
        mn = N.new('ShaderNodeMath'); mn.operation = o; mn.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): mn.inputs[i].default_value = v
            else: L.new(v, mn.inputs[i])
        return mn.outputs['Value']
    def rng(src, a, b, f0, f1):
        mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = f0; mr.inputs['From Max'].default_value = f1
        mr.inputs['To Min'].default_value = a; mr.inputs['To Max'].default_value = b; L.new(src, mr.inputs['Value']); return mr.outputs['Result']
    def mixc(fac, a, b):
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        for sock, v in (('A', a), ('B', b)):
            if isinstance(v, tuple): mx.inputs[sock].default_value = v
            else: L.new(v, mx.inputs[sock])
        L.new(fac, mx.inputs['Factor']); return mx.outputs['Result']
    n_big = N.new('ShaderNodeTexNoise'); n_big.inputs['Scale'].default_value = 3.0; n_big.inputs['Detail'].default_value = 3.0
    L.new(geo.outputs['Position'], n_big.inputs['Vector'])                 # 20-40 cm patches in world space
    n_sm = N.new('ShaderNodeTexNoise'); n_sm.inputs['Scale'].default_value = 9.0; n_sm.inputs['Detail'].default_value = 8.0
    n_sm.inputs['Roughness'].default_value = 0.65; L.new(tc.outputs['Object'], n_sm.inputs['Vector'])
    base = mixc(rng(n_sm.outputs['Fac'], 0.0, 1.0, 0.35, 0.65), _lin('#9a7a48'), _lin('#b08d57'))
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs['Vector'])
    topdark = rng(sep.outputs['Z'], 1.0, 0.88, 0.15, 1.0)                    # ~12 % darker towards the top
    vm = N.new('ShaderNodeVectorMath'); vm.operation = 'SCALE'; L.new(base, vm.inputs[0]); L.new(topdark, vm.inputs['Scale'])
    pr = rng(geo.outputs['Pointiness'], 0.0, 1.0, 0.53, 0.64)
    wa = N.new('ShaderNodeAttribute'); wa.attribute_type = 'GEOMETRY'; wa.attribute_name = 'v8_wear'
    rub = op('MULTIPLY', op('MAXIMUM', pr, wa.outputs['Fac'], True), 0.7)
    c1 = mixc(rub, vm.outputs['Vector'], _lin('#b8924f'))
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.only_local = True; ao.samples = 8; ao.inputs['Distance'].default_value = 0.035
    oa = N.new('ShaderNodeAttribute'); oa.attribute_type = 'GEOMETRY'; oa.attribute_name = 'v8_oxide'
    rim = rng(sep.outputs['Z'], 0.75, 0.0, 0.0, 0.05)                         # oxidised band at the bottom edge (cone rim bead / vessel foot)
    blot = rng(n_big.outputs['Fac'], 0.0, 0.35, 0.55, 0.75)                   # broad brown-green patina blotches
    ox = op('MAXIMUM', op('MAXIMUM', rng(ao.outputs['AO'], 0.9, 0.0, 0.45, 0.97), oa.outputs['Fac'], True), op('MAXIMUM', rim, blot, True), True)
    c2 = mixc(ox, c1, _lin('#4a3a1c'))
    L.new(c2, bs.inputs['Base Color'])
    rough = rng(n_big.outputs['Fac'], 0.35, 0.58, 0.3, 0.7)
    rough = op('ADD', op('MULTIPLY', rough, op('SUBTRACT', 1.0, rub)), op('MULTIPLY', rub, 0.30))
    rough = op('ADD', op('MULTIPLY', rough, op('SUBTRACT', 1.0, ox)), op('MULTIPLY', ox, 0.62))
    L.new(rough, bs.inputs['Roughness'])
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 140.0; L.new(tc.outputs['Object'], n2.inputs['Vector'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.05; bp.inputs['Distance'].default_value = 0.0003
    L.new(n2.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], bs.inputs['Normal'])
    REPORT.setdefault('materials_created', []).append('Antique brass')
    return m


# ------------------------------------------------------------------------------------------------ 1. strip the wall
def _strip_walls(y0, yn, niche_y):
    """delete the palm-wallpaper faces in the dining room (any mesh) - the only geometry removed from the structure"""
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name.startswith(PFX): continue
        idx = [i for i, s in enumerate(o.material_slots) if s.material and 'palm' in s.material.name.lower()
               and s.material.name.lower().startswith('wallpaper')]
        if not idx: continue
        M = o.matrix_world; bm = bmesh.new(); bm.from_mesh(o.data)
        kill = []
        for f in bm.faces:
            if f.material_index not in idx: continue
            c = M @ f.calc_center_median()
            if DX0 - 0.15 < c.x < DX1 + 0.15 and DY0 - 0.05 < c.y < DY1 + 0.05: kill.append(f)
        if kill:
            bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data); o.data.update()
            REPORT['modified'].append(f"{o.name}: deleted {len(kill)} palm-wallpaper faces ({o.material_slots[idx[0]].material.name})")
            LOG('v8_diningwall: removed', len(kill), 'palm wallpaper faces from', o.name)
        bm.free()
    # client, Dec 4: nothing may be cut or recessed into this wall -> no other face of 'Walls' is touched; the new finish is a 25 mm slab
    # exactly where the wallpaper slab was (x -3.469..-3.444), in front of the existing plaster


# ------------------------------------------------------------------------------------------------ 2. the skin with its niche
def _top_profile(y0, yn):
    """underside of timber members that sit against the wall line (v7 wall plate / ledger): list of (ya, yb, ztop) covering y0..yn"""
    cuts = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name.startswith(PFX) or o.name in ('Walls', 'Ceilings'): continue
        n = o.name.lower()
        if not any(k in n for k in ('beam', 'plate', 'rafter', 'ledger', 'header', 'ceiling')): continue
        lo, hi = _bounds([o])
        if lo.x < XF - 0.001 and hi.x > XW + 0.001 and lo.z > 2.2 and lo.z < CEIL and hi.y > y0 and lo.y < yn:
            cuts.append((max(lo.y, y0), min(hi.y, yn), lo.z, o.name))
    bps = sorted({y0, yn} | {c[0] for c in cuts} | {c[1] for c in cuts})
    prof = []
    for a, b in zip(bps, bps[1:]):
        if b - a < 1e-4: continue
        m = (a + b) / 2; z = min([c[2] for c in cuts if c[0] <= m <= c[1]] + [CEIL])
        if prof and abs(prof[-1][2] - z) < 1e-4: prof[-1] = (prof[-1][0], b, z)
        else: prof.append((a, b, z))
    return prof, cuts


def _skin(y0, yn, prof, m_clay):
    """'v8_diningwall wall finish': a FLAT 25 mm finish slab on the wall face (x -3.469..-3.444), the old wallpaper volume - nothing is cut
    into the wall. Runs from the passage-arch wall (v7) to the powder-room door lining, over the door head to the kitchen-arch face, floor
    to the underside of the timber member against the wall (v7 west plate / north header)."""
    pts = [(y0, 0.0), (DOOR_Y0, 0.0), (DOOR_Y0, DOOR_H), (yn, DOOR_H)]
    for a, b, z in reversed(prof): pts += [(b, z), (a, z)]
    clean = []
    for p_ in pts:
        if not clean or (abs(clean[-1][0] - p_[0]) > 1e-5 or abs(clean[-1][1] - p_[1]) > 1e-5): clean.append(p_)
    if abs(clean[0][0] - clean[-1][0]) < 1e-5 and abs(clean[0][1] - clean[-1][1]) < 1e-5: clean.pop()
    bm = bmesh.new()
    fr = [bm.verts.new((XF, y, z)) for y, z in clean]; bk = [bm.verts.new((XW, y, z)) for y, z in clean]; n = len(clean)
    bm.faces.new(fr); bm.faces.new(bk[::-1])
    for i in range(n): bm.faces.new((fr[i], bk[i], bk[(i + 1) % n], fr[(i + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ystop = LIN_IN_S - ARCH_REVEAL - ARCH_W + 0.010
    bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0, ystop, 0), plane_no=(0, 1, 0))
    for f in bm.faces:
        f.material_index = 0          # the finish carries over the door head to the kitchen-arch inside corner (stops: architrave + corner)
    cream = bpy.data.materials.get('Plaster Paint Dining') or _mat('Plaster Paint Dining', '#efe6d6', 0.9)
    skin = _new_obj(PFX + 'wall finish', bm, [m_clay, cream])
    REPORT['notes'].append(f'finish: flat slab x {XW}..{XF}, y {y0:.3f}..{yn:.3f}, no recess / boolean; carried over the door head to the kitchen-arch inside corner')
    return skin


def _pilaster(yc, top, m_teak, tag, move_mandir=False):
    """BUILT STOP (client, Dec 4: the colour must end on something built): a reeded pilaster in the wall-plate teak ('Beam teak aged') where
    the passage-arch wall begins - 130 mm shaft, 43 mm proud (25 mm board + five 24 mm reeds, dark grooves between them), on a 150 x 165 x
    50 mm plinth that the skirting butts, with a two-tier capital (15 mm beyond the shaft) dying into the underside of the west wall plate.
    The teal ends behind its north edge; the arch side stays cream. The mandir is moved north as far as the sideboard allows."""
    m_pl = m_teak                                                     # shared old teak (was the wall-plate material)
    m_gr = bpy.data.materials.get('v8_diningwall teak groove') or _mat('v8_diningwall teak groove', '#2a1a0e', 0.7)
    Wp = 0.130; made = []; P = PFX + f'pilaster {tag} '
    zb, zc = PB_H, top - 0.065
    made.append(_bevel_box(P + 'plinth', XF, XF + 0.050, yc - 0.075, yc + 0.075, 0.0, PB_H, m_pl, off=0.004)); _tone(made[-1], OLD_TEAK_TONE)
    bd = _bevel_box(P + 'board', XF, XF + 0.025, yc - Wp / 2, yc + Wp / 2, zb, zc, m_pl, off=0.003)
    _tone(bd, OLD_TEAK_TONE); bd.data.materials.append(m_gr)
    for pl in bd.data.polygons:
        if pl.normal.x > 0.99 and pl.center.x > XF + 0.024: pl.material_index = 1          # groove face behind the reeds: dark
    made.append(bd)
    r = Wp / 10
    bm = bmesh.new()
    for k in range(5):
        res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=r, radius2=r, depth=zc - zb - 0.012)
        bmesh.ops.translate(bm, vec=(XF + 0.025 + 0.018 - r, yc - Wp / 2 + r * (2 * k + 1), (zb + zc) / 2), verts=res['verts'])
    _box_uv(bm)
    reeds = _new_obj(P + 'reeds', bm, [m_pl]); _tone(reeds, OLD_TEAK_TONE * 0.96)
    for pl in reeds.data.polygons: pl.use_smooth = abs(pl.normal.z) < 0.5
    made.append(reeds)
    made.append(_bevel_box(P + 'capital lower', XF, XF + 0.050, yc - 0.075, yc + 0.075, zc, zc + 0.028, m_pl, off=0.003)); _tone(made[-1], OLD_TEAK_TONE)
    made.append(_bevel_box(P + 'capital upper', XF, XF + 0.058, yc - 0.083, yc + 0.083, zc + 0.028, top, m_pl, off=0.003)); _tone(made[-1], OLD_TEAK_TONE)
    m = _root('Dining – Mandir #'); c = _root('Dining – Console #')
    if m and move_mandir:
        ml, mh = _bounds([q for q in _family(m) if q.type == 'MESH'])
        want = (yc + 0.075 + 0.175) - ml.y
        lim = ((_bounds([q for q in _family(c) if q.type == 'MESH'])[0].y - 0.025) - mh.y) if c else want
        dy = max(0.0, min(want, lim))
        if dy > 1e-4:
            m.location.y += dy
            REPORT['moved'].append(f'{m.name}: y +{dy:.3f} -> {ml.y + dy - (yc + 0.075):.3f} m of clear wall beside the pilaster plinth '
                                   f'({mh.y + dy:.3f}; sideboard starts {(mh.y + dy) + 0.025:.3f}) - 15-20 cm needs the sideboard to move north')
    REPORT['notes'].append(f'pilaster {tag}: shaft y {yc - Wp / 2:.3f}..{yc + Wp / 2:.3f}, 43 mm proud; plinth {yc - 0.075:.3f}..{yc + 0.075:.3f} x 50 mm; '
                           f'capital to {XF + 0.058:.3f}, top z {top:.3f} (west plate underside)')
    return made


def _extend_run(m_teal, top):
    """client (Dec 4): the teal runs on as ONE field along the same wall line to the brick TV wall. South of the dining finish:
      - 'Passage arch wall' lounge/dining face (x -3.444, y -2.013..-0.283, incl. the spandrel): teal; the arch reveal (jambs, soffit, the
        rounded arrises) stays white lime, so the colour changes exactly at the opening's arris;
      - family-lounge west wall: its existing proud face at x -3.444 (y -2.013..-5.363) is re-coloured (material only, no geometry change);
      - the 147 mm return onto the south wall between the inside corner (x -3.444) and the side of 'Family Lounge – brick TV wall'
        (x -3.297): a 5 mm overlay slab, up to the west wall plate / ceiling. The run stops against the brick."""
    k = []
    pa = bpy.data.objects.get('Passage arch wall')
    if pa:
        me = pa.data
        if m_teal.name not in [m.name for m in me.materials if m]: me.materials.append(m_teal)
        mi = [i for i, m in enumerate(me.materials) if m and m.name == m_teal.name][0]; R = pa.matrix_world.to_3x3(); M = pa.matrix_world; n_ = 0
        for p in me.polygons:
            n = (R @ p.normal).normalized(); c = M @ p.center
            if n.x > 0.97 and abs(c.x - XF) < 0.003: p.material_index = mi; n_ += 1
        k.append(f'Passage arch wall: {n_} lounge/dining-face polygons -> {m_teal.name} (reveal + arrises stay white lime)')
    W = bpy.data.objects.get('Walls')
    if W:
        me = W.data
        if m_teal.name not in [m.name for m in me.materials if m]: me.materials.append(m_teal)
        mi = [i for i, m in enumerate(me.materials) if m and m.name == m_teal.name][0]; R = W.matrix_world.to_3x3(); M = W.matrix_world; n_ = 0
        for p in me.polygons:
            n = (R @ p.normal).normalized()
            vs = [M @ me.vertices[v].co for v in p.vertices]
            if n.x > 0.99 and all(abs(v.x - XF) < 0.003 for v in vs) and min(v.y for v in vs) > -5.40 and max(v.y for v in vs) < -2.0:
                p.material_index = mi; n_ += 1
        k.append(f'Walls: {n_} polygons of the family-lounge west wall face x {XF} (y -5.363..-2.013) -> {m_teal.name} (material only)')
    brick = bpy.data.objects.get('Family Lounge – brick TV wall')
    if brick:
        bl, bh = _bounds([brick]); ys = -5.363; xe = bl.x
        pts = [(XF, 0.0), (xe, 0.0), (xe, CEIL)]
        plate = bpy.data.objects.get('Dining – ceiling plate west')
        if plate:
            pl, ph = _bounds([plate]); pts += [(ph.x, CEIL), (ph.x, pl.z), (XF, pl.z)]
        else: pts += [(XF, CEIL)]
        bm = bmesh.new()
        fr = [bm.verts.new((x, ys + 0.005, z)) for x, z in pts]; bk = [bm.verts.new((x, ys, z)) for x, z in pts]; n = len(pts)
        bm.faces.new(fr); bm.faces.new(bk[::-1])
        for i in range(n): bm.faces.new((fr[i], bk[i], bk[(i + 1) % n], fr[(i + 1) % n]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        _new_obj(PFX + 'teal return south', bm, [m_teal])
        k.append(f'teal return on the south wall: x {XF}..{xe:.3f} at y {ys}..{ys + 0.005} (stops against the side of {brick.name})')
    REPORT['modified'] += k
    REPORT['run'] = ['start: kitchen-arch inside corner (-3.444, 3.948), over the powder-room door head (z 2.10..2.633) and down to the floor beside it',
                     'dining west wall x -3.444: y 3.948 -> -0.283 (door y 3.199..3.943 framed by its architrave)',
                     'passage-arch wall face x -3.444: y -0.283 -> -2.013; arch opening y -1.913..-0.383 (spring 1.90, crown 2.665) keeps its white-lime reveal - colour edge on the arris; reeded pilasters each side',
                     'family-lounge west wall face x -3.444: y -2.013 -> -5.363 (inside corner)',
                     'return onto the south wall y -5.363: x -3.444 -> -3.297, ends against the brick TV wall side',
                     'top everywhere: underside of the west wall plate z 2.733 (north header z 2.633 over y 3.726..3.946)']


# ------------------------------------------------------------------------------------------------ 4. architrave, plinth blocks, skirting
def _architrave(yn, m_teak):
    made = []
    ys0 = LIN_IN_S - ARCH_REVEAL - ARCH_W; ys1 = LIN_IN_S - ARCH_REVEAL      # south jamb
    zh0 = LIN_HEAD - ARCH_REVEAL; zh1 = zh0 + ARCH_W
    made.append(_bevel_box(PFX + 'door architrave south', XF, XF + ARCH_T, ys0, ys1, PB_H, zh1, m_teak, off=0.0025))
    made.append(_bevel_box(PFX + 'door plinth block south', XF, XF + PB_T, ys0 - PB_X, ys1, 0.0, PB_H, m_teak, off=0.0025))
    yn1 = min(LIN_IN_N + ARCH_REVEAL + ARCH_W, yn); north = yn1 - (LIN_IN_N + ARCH_REVEAL) >= 0.012
    made.append(_bevel_box(PFX + 'door architrave head', XF, XF + ARCH_T, ys1, yn1 if north else yn, zh0, zh1, m_teak, off=0.0025))
    if north:
        # another package's skirting may already run into this corner (v7 'Kitchen arch – teak skirting W'): then the slim north jamb
        # stands on that skirting instead of on a plinth block of its own
        y_a, y_b = LIN_IN_N + ARCH_REVEAL, yn1; zb = PB_H; plinth = True
        for o in bpy.data.objects:
            if o.type != 'MESH' or o.name.startswith(PFX) or 'skirting' not in o.name.lower(): continue
            lo, hi = _bounds([o])
            if lo.x < XF + PB_T and hi.x > XF - 0.001 and lo.y < y_b + 0.03 and hi.y > y_a - 0.001 and lo.z < 0.05:
                plinth = False; zb = min(zb, hi.z) if not plinth else zb; zb = hi.z
                REPORT['notes'].append(f'north door jamb stands on {o.name} (top z {hi.z:.3f}); no north plinth block')
                break
        made.append(_bevel_box(PFX + 'door architrave north', XF, XF + ARCH_T, y_a, y_b, zb, zh0, m_teak, off=0.002))
        if plinth:
            made.append(_bevel_box(PFX + 'door plinth block north', XF, XF + PB_T, y_a, y_b, 0.0, PB_H, m_teak, off=0.002))
    return made, ys0 - PB_X, (yn1 if north else None)


def _skirt_run(name, a, b, n, end_a, end_b, m):
    """skirting along a wall face from plan point a to b, standing out along n (unit, horizontal) by SK_T.
    end_*: 'ext' (external corner: outer face runs on by SK_T, 45 deg mitre), 'int' (internal corner: outer face stops SK_T short),
    'butt' (square end against a plinth block / flush at an arris)"""
    a = Vector((a[0], a[1], 0)); b = Vector((b[0], b[1], 0)); n = Vector((n[0], n[1], 0)).normalized(); d = (b - a).normalized()
    k = {'ext': SK_T, 'int': -SK_T, 'butt': 0.0}
    ao = a + n * SK_T - d * k[end_a]; bo = b + n * SK_T + d * k[end_b]
    plan = [a, b, bo, ao]
    if (b - a).cross(ao - a).z < 0: plan = plan[::-1]
    bm = bmesh.new()
    lo = [bm.verts.new((p.x, p.y, 0.0)) for p in plan]; hi = [bm.verts.new((p.x, p.y, SK_H)) for p in plan]
    bm.faces.new(lo[::-1]); bm.faces.new(hi)
    for i in range(4): bm.faces.new((lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    top = [e for e in bm.edges if all(abs(v.co.z - SK_H) < 1e-6 for v in e.verts)]
    bmesh.ops.bevel(bm, geom=top, offset=SK_BEV, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
    _box_uv(bm)
    o = _new_obj(name, bm, [m])
    for p in o.data.polygons: p.use_smooth = abs(p.normal.z) < 0.999 and abs(p.normal.z) > 0.01
    _tone(o, 0.95)
    return o


def _skirting(y0, pb_s, pb_n, m_teak):
    """100 x 18 old-teak skirting on the dining side: west wall (+ return round the passage-arch pier) and the kitchen-arch wall piers
    (+ returns on the arch jambs). A run is skipped where a 'v8_skirting' object (skirting package) already covers it."""
    others = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith(PFX) and 'skirting' in o.name.lower()]   # any package's skirting (v8_skirting, v7 kitchen arch, ...)
    runs = []
    pa = bpy.data.objects.get('Passage arch wall'); ka = bpy.data.objects.get('Kitchen arch wall')
    if pa:
        lo, hi = _bounds([pa]); yj = hi.y - 0.100                     # the pier is 10 cm long: its jamb (arch opening edge) is at y -0.383
        runs.append(('west wall', (XF, hi.y - 0.015 + 0.075), (XF, pb_s), (1, 0), 'butt', 'butt'))   # starts against the pilaster plinth
    else:
        runs.append(('west wall', (XF, y0), (XF, pb_s), (1, 0), 'butt', 'butt'))
    if ka:
        lo, hi = _bounds([ka]); yk = lo.y
        A, B = -2.84, 0.50                                            # kitchen-arch opening (v7_kitchen.build_kitchen_arch)
        x_start = XF + PB_T if pb_n else XF
        runs.append(('kitchen arch west pier', (x_start, yk), (A, yk), (0, -1), 'butt', 'ext'))
        runs.append(('kitchen arch west jamb', (A, yk), (A, hi.y), (1, 0), 'ext', 'butt'))
        er = bpy.data.objects.get('Kitchen arch wall east return'); xe = _bounds([er])[1].x if er else hi.x
        runs.append(('kitchen arch east jamb', (B, hi.y), (B, yk), (-1, 0), 'butt', 'ext'))
        runs.append(('kitchen arch east pier', (B, yk), (xe, yk), (0, -1), 'ext', 'butt'))
    made = []
    for nm, a, b, n, ea, eb in runs:
        bl = Vector((min(a[0], b[0]) - 0.03, min(a[1], b[1]) - 0.03, 0)); bh = Vector((max(a[0], b[0]) + 0.03, max(a[1], b[1]) + 0.03, SK_H))
        hit = [o.name for o in others if (lambda l, h: all(h[i] > bl[i] and l[i] < bh[i] for i in range(3)))(*_bounds([o]))]
        if hit: REPORT['notes'].append(f'skirting {nm}: skipped, already covered by {hit[0]}'); continue
        made.append(_skirt_run(PFX + 'skirting ' + nm, a, b, n, ea, eb, m_teak))
    return made


# ------------------------------------------------------------------------------------------------ 5. niche contents and light
def _terracotta():
    m = bpy.data.materials.get('Decor terracotta diya')
    return m or _mat('v8_diningwall unglazed terracotta', '#a8603c', 0.9)


def _diya(name, m, r=0.047, spout_dir=0.0):
    """unglazed clay diya: shallow round bowl with a pinched pouring spout (spout_dir: plan angle, rad), solid lathe then pinched"""
    o = _lathe(name, [(0, 0), (0.55 * r, 0), (0.70 * r, 0.004), (0.88 * r, 0.014), (r, 0.024), (0.97 * r, 0.026), (0.86 * r, 0.019),
                      (0.55 * r, 0.013), (0, 0.012)], m, seg=72)
    for v in o.data.vertices:
        rr = (v.co.x ** 2 + v.co.y ** 2) ** 0.5
        if rr < 1e-6: continue
        th = math.atan2(v.co.y, v.co.x); d = math.atan2(math.sin(th - spout_dir), math.cos(th - spout_dir))
        w = math.exp(-(d / 0.42) ** 2); k = 1.0 + 0.38 * w * min(1.0, rr / (0.8 * r))
        nth = spout_dir + d * (1.0 - 0.55 * w)                         # pinch: pull the rim in towards the spout axis
        v.co.x = rr * k * math.cos(nth); v.co.y = rr * k * math.sin(nth)
        if w > 0.3 and v.co.z > 0.018: v.co.z += 0.004 * w            # spout lip lifts a little
    return o


def _arched_prism(name, yc, w, zb, zs, x0, x1, mats):
    """solid round-headed prism: width w centred on yc, flat bottom zb, semicircular head springing at zs, from x0 to x1"""
    r = w / 2; n = 40
    poly = [(yc - r, zb), (yc + r, zb)] + [(yc + r * math.cos(math.pi * k / n), zs + r * math.sin(math.pi * k / n)) for k in range(n + 1)]
    bm = bmesh.new(); fr = [bm.verts.new((x1, y, z)) for y, z in poly]; bk = [bm.verts.new((x0, y, z)) for y, z in poly]; m = len(poly)
    bm.faces.new(fr); bm.faces.new(bk[::-1])
    for k in range(m): bm.faces.new((fr[k], bk[k], bk[(k + 1) % m], fr[(k + 1) % m]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for mt in mats: me.materials.append(mt)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


CAB_W, CAB_D, CAB_ZB, CAB_ZS, CAB_T, CAB_BACK = 0.52, 0.165, 0.98, 1.72, 0.018, 0.012


def _glass():
    g = bpy.data.materials.get('v8_diningwall cabinet glass')
    if g: return g
    g = _mat('v8_diningwall cabinet glass', '#f6f1e6', 0.06)                 # 0.06: no hot puck reflections
    b = g.node_tree.nodes['Principled BSDF']
    try: b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.5
    except Exception: pass
    return g


def _wall_cabinet(yc, m_teak, m_brass, ztop):
    """TALL SURFACE-MOUNTED ARCHED VITRINE in old teak (client: nothing recessed; STYLE: all wall-mounted storage to the ceiling, no dust
    tops): 0.52 m wide, 165 mm deep + 20 mm doors, hung on a concealed cleat from z 0.98 up to a two-tier crown scribed to the underside of
    the west wall plate. Glazed round-headed display bay at eye height (burnt-orange lime interior, teak shelf, hidden 2700 K strips:
    crown strong, under-shelf soft so the lower bay falls off), a closed fielded-panel teak cupboard above, antique-brass knobs and hinges.
    Holds the brass lota on a teak block, the unlit clay diya and the long-necked brass surahi."""
    made = []
    W, D, T = CAB_W, CAB_D, CAB_T
    x0, x1 = XF, XF + D
    ri = W / 2 - T; zc = CAB_ZS + ri                                   # display opening crown
    m_or = _limewash('v8_diningwall burnt-orange lime', '#b85a2c', 1.3, '#c26a34')
    tone = OLD_TEAK_TONE
    # carcass: box, the arched display cavity cut out of its front (own object: no cut into the wall)
    bm = _box_bm(x0, x1, yc - W / 2, yc + W / 2, CAB_ZB, ztop - 0.075)
    me = bpy.data.meshes.new(PFX + 'cabinet carcass'); bm.to_mesh(me); bm.free()
    car = bpy.data.objects.new(PFX + 'cabinet carcass', me); bpy.context.scene.collection.objects.link(car)
    me.materials.append(m_teak); me.materials.append(m_or)
    cut = _arched_prism('v8dw_cab_cut', yc, 2 * ri, CAB_ZB + T, CAB_ZS, x0 + CAB_BACK, x1 + 0.05, [m_or])
    md = car.modifiers.new('cavity', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = cut
    dg = bpy.context.evaluated_depsgraph_get(); me2 = bpy.data.meshes.new_from_object(car.evaluated_get(dg)); car.modifiers.clear()
    car.data = me2; bpy.data.meshes.remove(me); me2.name = PFX + 'cabinet carcass'
    cd = cut.data; bpy.data.objects.remove(cut); bpy.data.meshes.remove(cd)
    while len(me2.materials) < 2: me2.materials.append(m_or)
    me2.materials[0] = m_teak; me2.materials[1] = m_or
    bm = bmesh.new(); bm.from_mesh(me2)
    for f in bm.faces:
        c = f.calc_center_median()
        inside = x0 + CAB_BACK - 1e-4 < c.x < x1 - 1e-4 and abs(c.y - yc) < ri + 1e-3 and CAB_ZB + T - 1e-3 < c.z < zc + 1e-3 and \
            (c.z < CAB_ZS or ((c.y - yc) ** 2 + (c.z - CAB_ZS) ** 2) ** 0.5 < ri + 1e-3)
        f.material_index = 1 if inside else 0
    _box_uv(bm); bm.to_mesh(me2); bm.free()
    for p in me2.polygons: p.use_smooth = p.material_index == 1 and abs(p.normal.x) < 0.5 and abs(p.normal.y) < 0.999 and abs(p.normal.z) < 0.999
    _coll().objects.link(car); bpy.context.scene.collection.objects.unlink(car); _tone(car, tone)
    bv = car.modifiers.new('v8 bevel', 'BEVEL'); bv.width = 0.003; bv.segments = 2; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(40)
    REPORT['created'].append(car.name); made.append(car)
    # two-tier crown scribed to the plate underside
    for k, (dz0, dz1, out) in enumerate(((0.075, 0.050, 0.012), (0.050, 0.0, 0.028))):
        cr = _bevel_box(PFX + f'cabinet crown {k + 1}', x0, x1 + out, yc - W / 2 - out, yc + W / 2 + out, ztop - dz0, ztop - dz1, m_teak, off=0.003)
        _tone(cr, tone); made.append(cr)
    # display shelf + lip
    sh = _bevel_box(PFX + 'cabinet shelf', x0 + CAB_BACK, x1 - 0.022, yc - ri, yc + ri, SHELF_Z, SHELF_Z + SHELF_T, m_teak, off=0.003)
    _tone(sh, tone); made.append(sh)
    lip = _bevel_box(PFX + 'cabinet shelf lip', x1 - 0.034, x1 - 0.022, yc - ri, yc + ri, SHELF_Z - LIP_H, SHELF_Z, m_teak, off=0.002)
    _tone(lip, tone); made.append(lip)
    # glazed arched door over the display opening
    dx0, dx1 = x1, x1 + 0.020; wo = 2 * ri + 0.020
    frame = _arched_prism(PFX + 'cabinet door frame', yc, wo, CAB_ZB + T - 0.010, CAB_ZS, dx0, dx1, [m_teak])
    gcut = _arched_prism('v8dw_door_cut', yc, wo - 0.060, CAB_ZB + T + 0.020, CAB_ZS, dx0 - 0.01, dx1 + 0.01, [m_teak])
    md = frame.modifiers.new('ring', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = gcut
    dg = bpy.context.evaluated_depsgraph_get(); me3 = bpy.data.meshes.new_from_object(frame.evaluated_get(dg)); frame.modifiers.clear()
    old = frame.data; frame.data = me3; bpy.data.meshes.remove(old)
    bm = bmesh.new(); bm.from_mesh(me3); _box_uv(bm); bm.to_mesh(me3); bm.free()
    gd = gcut.data; bpy.data.objects.remove(gcut); bpy.data.meshes.remove(gd)
    _coll().objects.link(frame); bpy.context.scene.collection.objects.unlink(frame); _tone(frame, tone)
    bv = frame.modifiers.new('v8 bevel', 'BEVEL'); bv.width = 0.003; bv.segments = 2; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(40)
    REPORT['created'].append(frame.name); made.append(frame)
    gl = _arched_prism(PFX + 'cabinet door glass', yc, wo - 0.050, CAB_ZB + T + 0.015, CAB_ZS, dx0 + 0.008, dx0 + 0.012, [_glass()])
    _coll().objects.link(gl); bpy.context.scene.collection.objects.unlink(gl); REPORT['created'].append(gl.name); made.append(gl)
    # closed fielded-panel cupboard door above
    zu0, zu1 = zc + 0.045, ztop - 0.085
    ud = _bevel_box(PFX + 'cabinet upper door', dx0, dx1, yc - W / 2 + 0.006, yc + W / 2 - 0.006, zu0, zu1, m_teak, off=0.003)
    _tone(ud, tone); made.append(ud)
    up = _bevel_box(PFX + 'cabinet upper door panel', dx1, dx1 + 0.008, yc - W / 2 + 0.060, yc + W / 2 - 0.060, zu0 + 0.060, zu1 - 0.060, m_teak, off=0.004)
    _tone(up, tone * 0.95); made.append(up)
    for nm, z in (('display', (CAB_ZB + CAB_ZS) / 2 + 0.05), ('upper', zu0 + 0.07)):
        kb = _lathe(PFX + f'cabinet brass knob {nm}', [(0, 0), (0.006, 0), (0.005, 0.010), (0.011, 0.016), (0.012, 0.022), (0.009, 0.027), (0, 0.028)], m_brass, seg=32)
        kb.rotation_euler = (0, math.radians(90), 0); kb.location = (dx1 + (0.008 if nm == 'upper' else 0.0), yc + W / 2 - 0.035, z); made.append(kb)
    for k, z in enumerate((CAB_ZB + 0.10, CAB_ZS - 0.02, zu0 + 0.05, zu1 - 0.10)):
        made.append(_bevel_box(PFX + f'cabinet brass hinge {k + 1}', x1 - 0.003, dx1 + 0.001, yc - W / 2 - 0.003, yc - W / 2 + 0.010, z, z + 0.050, m_brass, off=0.001))
    # contents: lota on a teak block + diya, centred as a pair; surahi above
    xc = (x0 + CAB_BACK + x1) / 2 - 0.006; zf = CAB_ZB + T
    m_block = bpy.data.materials.get('Beam teak aged') or m_teak
    yl = yc - 0.067
    made.append(_bevel_box(PFX + 'cabinet teak block', xc - 0.055, xc + 0.055, yl - 0.068, yl + 0.068, zf, zf + 0.036, m_block, off=0.004))
    lota = _lathe(PFX + 'cabinet brass lota', [(0, 0), (0.024, 0), (0.028, 0.003), (0.030, 0.006), (0.042, 0.018), (0.053, 0.038),
                                               (0.058, 0.058), (0.055, 0.076), (0.045, 0.090), (0.030, 0.100), (0.024, 0.106), (0.023, 0.113),
                                               (0.027, 0.119), (0.032, 0.122), (0.033, 0.125), (0.029, 0.126), (0.025, 0.122), (0, 0.118)], m_brass, seg=64)
    lota.location = (xc, yl, zf + 0.036); lota.scale = (1.08, 1.08, 1.08)
    _wear(lota, 0.78); _oxide(lota, [(0.094, 0.121), (-0.01, 0.010)]); made.append(lota)
    DR = 0.050; sd = math.radians(40)                                       # 10 cm diya, spout turned towards the off-axis camera
    yd = yl + 0.068 + 0.032 + DR
    diya = _diya(PFX + 'cabinet clay diya', _terracotta(), r=DR, spout_dir=sd)
    diya.location = (xc - 0.012, yd, zf); diya.scale = (1.0, 1.0, 1.3); made.append(diya)
    wk = _lathe(PFX + 'cabinet diya wick', [(0, 0), (0.0026, 0), (0.0026, 0.022), (0.0012, 0.026), (0, 0.027)],
                bpy.data.materials.get('Decor wick') or _mat('v8_diningwall charred wick', '#2a2018', 0.8), seg=10)
    b0 = 0.70 * DR; tilt = math.radians(35)
    wk.location = (diya.location.x + b0 * math.cos(sd), yd + b0 * math.sin(sd), zf + 0.024); wk.rotation_euler = (0, tilt, sd); made.append(wk)
    sur = _lathe(PFX + 'cabinet brass surahi', [(0, 0), (0.026, 0), (0.029, 0.004), (0.026, 0.010), (0.034, 0.020), (0.046, 0.040),
                                                (0.052, 0.065), (0.049, 0.092), (0.038, 0.113), (0.020, 0.128), (0.0115, 0.142), (0.010, 0.200),
                                                (0.011, 0.245), (0.015, 0.265), (0.022, 0.276), (0.024, 0.280), (0.020, 0.281), (0, 0.272)], m_brass, seg=64)
    sur.location = (xc, yc, SHELF_Z + SHELF_T); _wear(sur, 0.80); _oxide(sur, [(-0.01, 0.008), (0.128, 0.150)]); made.append(sur)
    # 15 mm teak valance across the top of the display bay: the crown strip sits behind it (show the glow, not the source)
    zv0, zv1 = zc - 0.090, zc - 0.055; hv = (ri ** 2 - (zv1 - CAB_ZS) ** 2) ** 0.5
    va = _bevel_box(PFX + 'cabinet valance', x1 - 0.036, x1 - 0.021, yc - hv, yc + hv, zv0, zv1, m_teak, off=0.0015); _tone(va, tone); made.append(va)
    for nm, loc, size, pw in (('cabinet strip crown', (x1 - 0.060, yc, zv1 - 0.004), (0.03, 2 * hv - 0.04), 0.9),
                              ('cabinet strip under shelf', (x1 - 0.040, yc, SHELF_Z - 0.004), (0.010, 2 * ri - 0.03), 0.6)):
        ld = bpy.data.lights.new(PFX + nm, 'AREA'); ld.shape = 'RECTANGLE'; ld.size, ld.size_y = size; ld.energy = pw
        try: ld.use_temperature = True; ld.temperature = 2700; ld.color = (1, 1, 1)
        except Exception: ld.color = WARM
        try: ld.spread = math.radians(120)
        except Exception: pass
        o = bpy.data.objects.new(PFX + nm, ld); o.location = loc; _coll().objects.link(o)
        try: o.visible_camera = False; o.visible_glossy = False
        except Exception: pass
        REPORT['created'].append(o.name)
    REPORT['notes'].append(f'tall vitrine: y {yc - W / 2:.3f}..{yc + W / 2:.3f}, z {CAB_ZB}..{ztop:.3f} (crown scribed to the plate), x {x0}..{dx1:.3f}; '
                           f'display opening crown {zc:.3f}, upper cupboard {zu0:.3f}..{zu1:.3f}')
    return made


# ------------------------------------------------------------------------------------------------ 6. dining set: #39, walkway, rug
def _root(prefix):
    return next((o for o in bpy.data.objects if o.name.startswith(prefix) and o.parent is None), None)


def _tuck_end_chairs(clear=0.02):
    tab = _root('Dining – Table #')
    if not tab: REPORT['notes'].append('#39: no dining table found'); return
    tl, th = _bounds([q for q in _family(tab) if q.type == 'MESH'])
    for o in bpy.data.objects:
        if not o.name.startswith('Dining – Chair #') or o.parent is not None: continue
        ms = [q for q in _family(o) if q.type == 'MESH']
        if not ms: continue
        lo, hi = _bounds(ms); cx = (lo.x + hi.x) / 2
        if not (tl.x < cx < th.x): continue                       # side chairs: not end chairs
        if (lo.y + hi.y) / 2 < (tl.y + th.y) / 2: dy = min(0.0, (tl.y - clear) - hi.y)     # south end
        else: dy = max(0.0, (th.y + clear) - lo.y)                                          # north end
        if abs(dy) < 1e-4: continue
        o.location.y += dy
        REPORT['moved'].append(f'{o.name}: root y {o.location.y - dy:.3f} -> {o.location.y:.3f} (dy {dy:+.3f}; arms now {clear * 100:.0f} cm clear of the table top)')
        LOG('v8_diningwall: #39', o.name, 'dy %+.3f' % dy)


def _bench_walkway(walk=0.91, leg_clear=0.015):
    """the bench on the console side is pushed in under the table edge so the walkway to the console front is >= 0.9 m"""
    b = _root('Dining – Bench #'); c = _root('Dining – Console #'); t = _root('Dining – Table #')
    if not (b and c and t): return
    bl, bh = _bounds([q for q in _family(b) if q.type == 'MESH']); cl, ch = _bounds([q for q in _family(c) if q.type == 'MESH'])
    tm = [q for q in _family(t) if q.type == 'MESH']
    legs_x = min((q.matrix_world @ v.co).x for q in tm for v in q.data.vertices if (q.matrix_world @ v.co).z < 0.70)
    dx = max(0.0, (ch.x + walk) - bl.x)
    dx = min(dx, (legs_x - leg_clear) - bh.x)                    # never into the table legs
    if dx > 1e-4:
        b.location.x += dx
        REPORT['moved'].append(f'{b.name}: x +{dx:.3f} (pushed in under the table edge; walkway console front -> bench {bl.x + dx - ch.x:.3f} m, '
                               f'{(legs_x - bh.x - dx) * 100:.1f} cm clear of the table legs)')


def _rug_and_lift(margin=0.10):
    """the dhurrie is scaled (uniformly in plan) so every leg of the table, bench and chairs stands on it, thinned to a flat-weave 8 mm,
    and the whole dining set (+ the table-top pieces) is lifted onto its surface"""
    rug = _root('Dining – Rug #')
    if not rug: return
    body = next((q for q in _family(rug) if q.type == 'MESH' and 'body' in q.name), None)
    if not body: return
    set_roots = [o for o in bpy.data.objects if o.parent is None and any(o.name.startswith(p) for p in
                 ('Dining – Chair #', 'Dining – Table #', 'Dining – Bench #'))]
    lo, hi = _bounds([q for r in set_roots for q in _family(r) if q.type == 'MESH'])
    rl, rh = _bounds([body]); c = rug.matrix_world.translation
    need = max((c.x - lo.x + margin) / (c.x - rl.x), (hi.x - c.x + margin) / (rh.x - c.x),
               (c.y - lo.y + margin) / (c.y - rl.y), (hi.y - c.y + margin) / (rh.y - c.y), 1.0)
    rz = rh.z - rug.matrix_world.translation.z; tz = 0.008 / max(rz, 1e-4)
    rug.scale = (rug.scale.x * need, rug.scale.y * need, rug.scale.z * tz)
    bpy.context.view_layer.update()
    top = _bounds([body])[1].z
    REPORT['moved'].append(f'{rug.name}: scaled x{need:.3f} in plan (now {(rh.x - rl.x) * need:.2f} x {(rh.y - rl.y) * need:.2f} m, all legs on it), '
                           f'thickness -> {top - rug.matrix_world.translation.z:.3f} m (flat-weave)')
    lifted = []; lifted_dz = 0.0
    for o in set_roots + [o for o in bpy.data.objects if o.parent is None and any(o.name.startswith(p) for p in
                          ('Dining – Urli #35', 'Dining – Candle #', 'Dining – Vase #'))]:
        ol, _ = _bounds([q for q in _family(o) if q.type == 'MESH'])
        if o.name.startswith(('Dining – Chair #', 'Dining – Table #', 'Dining – Bench #')): dz = top - ol.z
        else: dz = lifted_dz
        o.location.z += dz; lifted.append(o.name)
        if o.name.startswith('Dining – Table #'): lifted_dz = dz
    REPORT['moved'].append(f'lifted onto the rug surface (z {top:.4f}): ' + ', '.join(lifted))


# ------------------------------------------------------------------------------------------------ 8. pendants, mandir, powder bulbs
def _pendants_brass(m_brass):
    """dining pendants: 'Lamp brass' (mirror-like gold) -> shared 'Antique brass' on the three dining pendants only"""
    n = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.name.startswith('Dining – Pendant lamp #'): continue
        for sl in o.material_slots:
            if sl.material and sl.material.name in ('Lamp brass', 'brass', 'Decor brass bright'):
                sl.link = 'OBJECT'; sl.material = m_brass; n.append(o.name)
    if n: REPORT['modified'].append('MATERIAL OVERRIDE (object-linked slots, keep): dining pendant canopies / rods / cones -> Antique brass: ' + ', '.join(sorted(set(n))))
    # the bulb seen under each cone clipped to a hard white triangle: warm 2700 K blackbody at a lower strength + a warm opal cone lining
    bulb = bpy.data.materials.get('v8_diningwall pendant bulb')
    if not bulb:
        bulb = bpy.data.materials.new('v8_diningwall pendant bulb'); bulb.use_nodes = True; nt = bulb.node_tree; b = nt.nodes['Principled BSDF']
        bb = nt.nodes.new('ShaderNodeBlackbody'); bb.inputs['Temperature'].default_value = 2700
        nt.links.new(bb.outputs['Color'], b.inputs['Emission Color']); nt.links.new(bb.outputs['Color'], b.inputs['Base Color'])
        b.inputs['Emission Strength'].default_value = 2.2; b.inputs['Roughness'].default_value = 0.4
        try: b.inputs['Transmission Weight'].default_value = 0.0
        except Exception: pass
    opal = bpy.data.materials.get('v8_diningwall pendant opal') or _mat('v8_diningwall pendant opal', '#ecd2a8', 0.45)
    k = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.name.startswith('Dining – Pendant lamp #'): continue
        for sl in o.material_slots:
            if sl.material and sl.material.name == 'Lamp bulb': sl.link = 'OBJECT'; sl.material = bulb; k.append(o.name)
            elif sl.material and sl.material.name == 'Lamp inner white': sl.link = 'OBJECT'; sl.material = opal; k.append(o.name)
    if k: REPORT['modified'].append('MATERIAL OVERRIDE (object-linked, keep): dining pendant bulbs -> 2700 K blackbody 2.2, cone linings -> warm opal: ' + ', '.join(sorted(set(k))))


def _raise_pendants(dz=0.15):
    """the cones hung low enough to cut the mirror / shikhara / vitrine in the hero view: shades (+ bulbs and their point lights) up 15 cm,
    rods shortened about the canopy so they still meet it (cone bottom ~1.0 m above the table top)"""
    k = []
    for root in [o for o in bpy.data.objects if o.name.startswith('Dining – Pendant lamp #') and o.parent is None]:
        rx, ry = root.matrix_world.translation.x, root.matrix_world.translation.y
        for q in _family(root):
            if q is root or q.type != 'MESH': continue
            if 'canopy' in q.name: continue
            if 'rod' in q.name:
                lo, hi = _bounds([q]); f = (hi.z - lo.z - dz) / max(hi.z - lo.z, 1e-6)
                M = Matrix.Translation((0, 0, hi.z)) @ Matrix.Diagonal((1, 1, f, 1)) @ Matrix.Translation((0, 0, -hi.z))
                q.matrix_world = M @ q.matrix_world
            else:
                q.matrix_world = Matrix.Translation((0, 0, dz)) @ q.matrix_world
        for l in bpy.data.objects:
            if l.type == 'LIGHT' and abs(l.location.x - rx) < 0.06 and abs(l.location.y - ry) < 0.06 and 1.4 < l.location.z < 1.9:
                l.location.z += dz; k.append(l.name)
        k.append(root.name)
    if k: REPORT['moved'].append(f'dining pendants raised {dz * 100:.0f} cm (shade, bulb, light; rods shortened to the canopy): ' + ', '.join(k))


def _accents():
    """clash accents that repeat the wall colours (object-linked slots; the objects stay where they are):
    the sideboard lamp pair gets a burnt-orange glazed base (echoes the niche), the table bud vase becomes teal glass (echoes the wall)"""
    g = bpy.data.materials.get('v8_diningwall burnt-orange glaze')
    if not g:
        g = _mat('v8_diningwall burnt-orange glaze', '#b4542a', 0.22)
        b = g.node_tree.nodes['Principled BSDF']
        try: b.inputs['Coat Weight'].default_value = 0.6; b.inputs['Coat Roughness'].default_value = 0.08
        except Exception: pass
    t = bpy.data.materials.get('v8_diningwall teal glass')
    if not t:
        t = _mat('v8_diningwall teal glass', '#2d8a88', 0.04)
        b = t.node_tree.nodes['Principled BSDF']
        try: b.inputs['Transmission Weight'].default_value = 0.92; b.inputs['IOR'].default_value = 1.48
        except Exception: pass
    k = []
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        if o.name.startswith('Dining – Table lamp #') and o.name.endswith('base'):
            for sl in o.material_slots:
                if sl.material and sl.material.name.startswith('Lamp ceramic'): sl.link = 'OBJECT'; sl.material = g; k.append(o.name)
        if o.name.startswith('Dining – Candle #') and o.name.endswith('candle'):
            for sl in o.material_slots:
                if sl.material and 'brass' in sl.material.name.lower(): sl.link = 'OBJECT'; sl.material = _antique_brass(); k.append(o.name)
        if o.name.startswith('Dining – Vase #') and o.name.endswith('vase'):
            for sl in o.material_slots:
                if sl.material and sl.material.name.startswith('Decor glaze'): sl.link = 'OBJECT'; sl.material = t; k.append(o.name)
    if k: REPORT['modified'].append('MATERIAL OVERRIDE (object-linked, keep): ' + ', '.join(k) + ' -> burnt-orange glaze / teal glass')


def _mandir_teak(m_teak):
    """mandir carcass: 'Wood #7a4a28' -> old teak ('Door teak', satin) with per-board tone variation, box UVs and 2.5 mm bevels"""
    import random
    rnd = random.Random(46); k = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.name.startswith('Dining – Mandir #'): continue
        sl = [s_ for s_ in o.material_slots if s_.material and s_.material.name.startswith('Wood #7a4a28')]
        if not sl: continue
        for s_ in sl: s_.link = 'OBJECT'; s_.material = m_teak
        me = o.data
        if not me.uv_layers:
            bm = bmesh.new(); bm.from_mesh(me); _box_uv(bm); bm.to_mesh(me); bm.free()
        _tone(o, rnd.uniform(0.36, 0.44))                                # antique: darker old teak, board-to-board variation
        if not any(md.type == 'BEVEL' for md in o.modifiers):
            lo, hi = _bounds([o]); th = min(hi - lo)
            if th > 0.008:
                bv = o.modifiers.new('v8 bevel', 'BEVEL'); bv.width = min(0.0025, th * 0.2); bv.segments = 2
                bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(35); bv.harden_normals = False
        k.append(o.name)
    if k: REPORT['modified'].append(f'Dining – Mandir #46: {len(k)} carcass parts -> Door teak (object-linked), tone 0.36-0.44 per board, box UVs, 2.5 mm bevel modifier')


def _powder_bulbs():
    """powder-room glass pendants clipped white: filament emission -> 2700 K blackbody, dimmed; their point lamps -> 2700 K, dimmed"""
    m = bpy.data.materials.get('Baths filament')
    if m and m.node_tree:
        nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
        if b and not nt.nodes.get('v8 blackbody'):
            bb = nt.nodes.new('ShaderNodeBlackbody'); bb.name = 'v8 blackbody'; bb.inputs['Temperature'].default_value = 2700
            nt.links.new(bb.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.2
            REPORT['modified'].append('Baths filament: emission -> blackbody 2700 K (feeds Emission Color), strength 25 -> 1.2')
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.name.startswith('Powder Room – glass pendant') and o.data.type == 'POINT':
            try: o.data.use_temperature = True; o.data.temperature = 2700; o.data.color = (1, 1, 1)
            except Exception: o.data.color = WARM
            o.data.energy = min(o.data.energy, 2.5)
            REPORT['modified'].append(f'{o.name}: 2700 K, {o.data.energy:.1f} W')


def _mandir_local_teak(m_teak):
    """mandir-local copy of the shared 'Door teak' scan (the shared material is not touched): base colour pulled toward #7a4f2c
    (hue +7 deg out of red toward amber, saturation x0.88, value x1.10) and specular / coat cut so the cabinet doors stop
    mirroring the teal field into grey-mauve"""
    nm = 'v8_diningwall old teak'
    m = bpy.data.materials.get(nm)
    if m: return m
    try:
        m = m_teak.copy(); m.name = nm
        nt = m.node_tree
        b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None) if nt else None
        if b is None: return m
        bc = b.inputs['Base Color']
        hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.name = 'v8dw mandir warm'
        hs.inputs['Hue'].default_value = 0.499; hs.inputs['Saturation'].default_value = 1.01; hs.inputs['Value'].default_value = 0.97   # albedo = shared old teak #7a4e2c (W rehearsal measured r8's 0.535/1.10/1.12 at #83621b)
        if bc.links:
            src = bc.links[0].from_socket; nt.links.new(src, hs.inputs['Color'])
        else:
            hs.inputs['Color'].default_value = bc.default_value[:]
        nt.links.new(hs.outputs['Color'], bc)
        for n in nt.nodes:                                                # grain ~3x finer (mostly straight figure at frame scale)
            if n.type == 'MAPPING': n.inputs['Scale'].default_value = tuple(v * 3.0 for v in n.inputs['Scale'].default_value)
        r_in = b.inputs['Roughness']
        for l_ in list(r_in.links): nt.links.remove(l_)
        r_in.default_value = 0.45                                         # satin 0.45
        for k, f in (('Specular IOR Level', 0.6), ('Coat Weight', 0.4)):
            i = b.inputs.get(k)
            if i is not None and not i.links: i.default_value = i.default_value * f
        REPORT['created'].append('material ' + nm + " (ONE old teak for mandir, pilasters, vitrine carcass, architrave, skirting: copy of 'Door teak' at the shared old-teak albedo #7a4e2c (hue -0.001, sat x1.01, value x0.97), specular x0.6, coat x0.4)")
    except Exception as e:
        REPORT['notes'].append(f'mandir teak copy failed ({e}); using shared teak')
        return m_teak
    return m


# ------------------------------------------------------------------------------------------------ 9. the mandir, rebuilt
def _rebuild_mandir(m_teak, m_brass, y_lo, y_hi, yc_force=None):
    """the v5 mandir (0.63 m wide, flat stacked slabs, grey-ish plinth) could not stand between the pilaster and the sideboard with room
    either side, and read blocky. It is rebuilt here as a carved OLD-TEAK pooja mandir, 0.42 m wide x 0.40 deep x 1.90 high, centred in
    the open teal field between the north pilaster plinth (y_lo) and the sideboard (y_hi): teak plinth, panelled lower cabinet with brass
    knobs, ledge, four turned columns, red back panel, a small cusped toran under the lintel, a four-tier chamfered shikhara, a ribbed
    amalaka and a brass kalash. The ritual pieces of the old mandir (idol, idol plinth, diya + flame, marigolds) are kept and moved onto
    the new ledge; every other old part is deleted."""
    m_teak = _mandir_local_teak(m_teak)
    root = _root('Dining – Mandir #')
    TONE = OLD_TEAK_TONE                                                 # one shared old teak ('Door teak' veneer scan) for mandir / vitrine / pilasters
    W, D = 0.42, 0.40
    yc = yc_force if yc_force is not None else (y_lo + y_hi) / 2; xb = XF + SK_T + 0.002; xf = xb + D; xc = (xb + xf) / 2
    tone_lo = 0.38
    import random
    rnd = random.Random(46)
    made = []
    def tk(nm, x0, x1, y0, y1, z0, z1, off=0.0025, tone=None):
        o = _bevel_box(PFX + 'mandir ' + nm, x0, x1, y0, y1, z0, z1, m_teak, off=off); _tone(o, (tone or 1.0) * rnd.uniform(0.94, 1.0) * OLD_TEAK_TONE); made.append(o); return o
    # keep the ritual pieces, delete the old carcass
    kept, gone = [], []
    if root:
        keep_k = ('idol', 'diya', 'flame', 'marigold')
        fam = _family(root)
        ip = next((q for q in fam if 'idol plinth' in q.name), None) or next((q for q in fam if 'idol' in q.name), None)
        old_c = None
        if ip:
            lo, hi = _bounds([ip]); old_c = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, 0))
        for q in list(fam):
            if q is root: continue
            if any(k in q.name for k in keep_k): kept.append(q); continue
            gone.append(q.name); bpy.data.objects.remove(q, do_unlink=True)
        if old_c is not None:
            d = Vector((xc + 0.03 - old_c.x, yc - old_c.y, 0.0))
            root.location += d
        REPORT['removed'] += gone
        REPORT['moved'].append(f'{root.name}: ritual pieces kept and moved onto the new mandir ledge: ' + ', '.join(q.name for q in kept))
    # carcass
    tk('plinth', xb, xf + 0.012, yc - W / 2 - 0.012, yc + W / 2 + 0.012, 0.0, 0.07, off=0.004, tone=0.92)
    tk('cabinet', xb, xf, yc - W / 2, yc + W / 2, 0.07, 0.84, off=0.003)
    for k, (ya, yb) in enumerate(((yc - W / 2 + 0.020, yc - 0.004), (yc + 0.004, yc + W / 2 - 0.020))):
        tk(f'door {k + 1}', xf, xf + 0.012, ya, yb, 0.10, 0.80, off=0.002)
        tk(f'door {k + 1} panel', xf + 0.012, xf + 0.020, ya + 0.035, yb - 0.035, 0.16, 0.74, off=0.003)
        kb = _lathe(PFX + f'mandir knob {k + 1}', [(0, 0), (0.005, 0), (0.004, 0.008), (0.009, 0.013), (0.010, 0.018), (0.007, 0.022), (0, 0.023)], m_brass, seg=24)
        kb.rotation_euler = (0, math.radians(90), 0); kb.location = (xf + 0.012, (yb - 0.030) if k == 0 else (ya + 0.030), 0.50); made.append(kb)
    tk('ledge', xb - 0.006, xf + 0.022, yc - W / 2 - 0.020, yc + W / 2 + 0.020, 0.84, 0.87, off=0.003)
    tk('back panel frame', xb + 0.006, xb + 0.026, yc - W / 2 + 0.010, yc + W / 2 - 0.010, 0.87, 1.45, off=0.002)
    back = _bevel_box(PFX + 'mandir back panel', xb + 0.026, xb + 0.032, yc - W / 2 + 0.040, yc + W / 2 - 0.040, 0.90, 1.42, _mat('v8_diningwall mandir terracotta', '#a8482a', 0.75), off=0.0015)
    made.append(back)
    prof = [(0, 0), (0.024, 0), (0.024, 0.030), (0.019, 0.036), (0.016, 0.060), (0.021, 0.075), (0.016, 0.090), (0.014, 0.200), (0.016, 0.300),
            (0.013, 0.420), (0.017, 0.470), (0.021, 0.500), (0.016, 0.530), (0.022, 0.556), (0.024, 0.580), (0, 0.580)]
    for k, (x_, y_) in enumerate(((xb + 0.054, yc - W / 2 + 0.035), (xb + 0.054, yc + W / 2 - 0.035), (xf - 0.030, yc - W / 2 + 0.035), (xf - 0.030, yc + W / 2 - 0.035))):
        col = _lathe(PFX + f'mandir column {k + 1}', prof, m_teak, seg=32); col.location = (x_, y_, 0.87); _box_uv_obj(col); _tone(col, OLD_TEAK_TONE * rnd.uniform(0.94, 1.0)); made.append(col)
    # toran: a teak plate under the lintel with three cusped arches cut out of its lower edge
    t0, t1 = 1.37, 1.45
    tor = _box_bm(xf - 0.032, xf - 0.018, yc - W / 2 + 0.061, yc + W / 2 - 0.061, t0, t1)
    me = bpy.data.meshes.new(PFX + 'mandir toran'); tor.to_mesh(me); tor.free()
    to = bpy.data.objects.new(PFX + 'mandir toran', me); bpy.context.scene.collection.objects.link(to); me.materials.append(m_teak)
    for yy in (yc - 0.100, yc, yc + 0.100):
        cut = _arched_prism('v8dw_toran_cut', yy, 0.080, t0 - 0.05, t0 + 0.01, xf - 0.05, xf, [m_teak])
        md = to.modifiers.new('cusp', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = cut
        dg = bpy.context.evaluated_depsgraph_get(); m2 = bpy.data.meshes.new_from_object(to.evaluated_get(dg)); to.modifiers.clear()
        old = to.data; to.data = m2; bpy.data.meshes.remove(old); cd = cut.data; bpy.data.objects.remove(cut); bpy.data.meshes.remove(cd)
    bm = bmesh.new(); bm.from_mesh(to.data); _box_uv(bm); bm.to_mesh(to.data); bm.free()
    _coll().objects.link(to); bpy.context.scene.collection.objects.unlink(to); _tone(to, OLD_TEAK_TONE); REPORT['created'].append(to.name); made.append(to)
    tk('capital', xb - 0.004, xf + 0.008, yc - W / 2 + 0.004, yc + W / 2 - 0.004, 1.45, 1.48, off=0.003)
    tk('lintel', xb - 0.006, xf + 0.016, yc - W / 2, yc + W / 2, 1.48, 1.53, off=0.004)
    # shikhara: four chamfered tiers
    z = 1.53
    for k, (w, h) in enumerate(((0.40, 0.050), (0.33, 0.050), (0.26, 0.048), (0.19, 0.046))):
        d_ = w * 0.95
        o = _bevel_box(PFX + f'mandir shikhara tier {k + 1}', xc + 0.010 - d_ / 2, xc + 0.010 + d_ / 2, yc - w / 2, yc + w / 2, z, z + h, m_teak, off=0.010)
        _tone(o, OLD_TEAK_TONE * rnd.uniform(0.94, 1.0)); made.append(o); z += h
    am = _lathe(PFX + 'mandir amalaka', [(0, 0), (0.040, 0), (0.068, 0.012), (0.074, 0.026), (0.068, 0.040), (0.040, 0.050), (0.020, 0.054), (0, 0.054)], m_teak, seg=64)
    for v in am.data.vertices:
        r = (v.co.x ** 2 + v.co.y ** 2) ** 0.5
        if r > 0.045:
            th = math.atan2(v.co.y, v.co.x); f = 1.0 - 0.07 * (0.5 + 0.5 * math.cos(24 * th))
            v.co.x *= f; v.co.y *= f
    am.location = (xc + 0.010, yc, z); _box_uv_obj(am); _tone(am, OLD_TEAK_TONE); made.append(am)
    ka = _lathe(PFX + 'mandir brass kalash', [(0, 0), (0.016, 0), (0.026, 0.020), (0.030, 0.038), (0.024, 0.056), (0.012, 0.066), (0.016, 0.074),
                                              (0.006, 0.080), (0.004, 0.110), (0, 0.118)], m_brass, seg=40)
    ka.location = (xc + 0.010, yc, z + 0.054); made.append(ka)
    REPORT['notes'].append(f'mandir rebuilt: y {yc - W / 2:.3f}..{yc + W / 2:.3f} (clear {yc - W / 2 - y_lo:.3f} m to the pilaster plinth, {y_hi - (yc + W / 2):.3f} m to the sideboard), '
                           f'x {xb:.3f}..{xf + 0.02:.3f}, top z {z + 0.172:.3f}')
    return made


def _box_uv_obj(o):
    bm = bmesh.new(); bm.from_mesh(o.data); _box_uv(bm); bm.to_mesh(o.data); bm.free()


def _family_skirting(m_teak):
    """old-teak skirting along the teal run in the family lounge: west wall from the south pilaster plinth to the inside corner, mitred,
    and the 147 mm return to the brick TV wall (skipped where another package's skirting already runs)"""
    brick = bpy.data.objects.get('Family Lounge – brick TV wall')
    pl = bpy.data.objects.get(PFX + 'pilaster south plinth')
    if not (brick and pl): return
    others = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith(PFX) and 'skirting' in o.name.lower()]
    bl, bh = _bounds([brick]); ys = -5.363 + 0.005; pl_lo, pl_hi = _bounds([pl])
    runs = [('family west wall', (XF, pl_lo.y), (XF, ys), (1, 0), 'butt', 'int'),
            ('family brick return', (XF, ys), (bl.x, ys), (0, 1), 'int', 'butt')]
    for nm, a, b, n, ea, eb in runs:
        lo_ = Vector((min(a[0], b[0]) - 0.03, min(a[1], b[1]) - 0.03, 0)); hi_ = Vector((max(a[0], b[0]) + 0.03, max(a[1], b[1]) + 0.03, SK_H))
        if any(all(_bounds([o])[1][i] > lo_[i] and _bounds([o])[0][i] < hi_[i] for i in range(3)) for o in others):
            REPORT['notes'].append(f'skirting {nm}: skipped, already covered'); continue
        _skirt_run(PFX + 'skirting ' + nm, a, b, n, ea, eb, m_teak)


def _shift_sideboard(dy):
    """coordinator r6: >= 300 mm between the mandir and the sideboard and 150-200 mm between the mandir roof and the pilaster cannot both fit
    in the 0.73 m bay, so the sideboard group slides north along the wall by dy (the walkway in front of it is unchanged): the console,
    its two lamps (+ their point lights), the urli on it and the round mirror centred above it. Idempotent with the scene flag."""
    sc = bpy.context.scene
    if sc.get('v8_diningwall_sideboard_dy'): return
    con = _root('Dining – Console #')
    if not con: return
    cl, ch = _bounds([q for q in _family(con) if q.type == 'MESH'])
    group = [con]
    for o in bpy.data.objects:
        if o.parent is not None or o is con: continue
        if o.name.startswith(('Dining – Table lamp #', 'Dining – Urli #', 'Dining – Mirror #')):
            ms = [q for q in _family(o) if q.type == 'MESH']
            if not ms: continue
            lo, hi = _bounds(ms)
            if lo.x < ch.x + 0.05 and cl.y - 0.1 < (lo.y + hi.y) / 2 < ch.y + 0.1: group.append(o)
    lights = [o for o in bpy.data.objects if o.type == 'LIGHT' and o.parent is None and cl.x - 0.05 < o.location.x < ch.x + 0.05
              and cl.y < o.location.y < ch.y and ch.z < o.location.z < 1.6]
    for o in group + lights: o.location.y += dy
    bpy.context.view_layer.update()
    sc['v8_diningwall_sideboard_dy'] = dy
    REPORT['moved'].append(f'sideboard group +{dy:.2f} m in y (console y {cl.y:.3f}->{cl.y + dy:.3f}): ' + ', '.join(o.name for o in group + lights))


def _table_lamps():
    """mint halos on the teal over the sideboard lamps: their point lights 2700 K blackbody at 60 % power, the shade made less translucent
    and closed on top with a linen diffuser disc"""
    k = []
    for o in bpy.data.objects:
        if not (o.parent is None and o.name.startswith('Dining – Table lamp #')): continue
        sh = next((q for q in _family(o) if q.type == 'MESH' and q.name.endswith('shade')), None)
        if not sh: continue
        lo, hi = _bounds([sh]); M = sh.matrix_world
        top = [M @ v.co for v in sh.data.vertices if (M @ v.co).z > hi.z - 0.003]
        cx = sum(v.x for v in top) / len(top); cy = sum(v.y for v in top) / len(top)
        r = max(((v.x - cx) ** 2 + (v.y - cy) ** 2) ** 0.5 for v in top) - 0.006
        bm = bmesh.new(); res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=40, radius1=r, radius2=r, depth=0.003)
        r = r - 0.010                                                           # the diffuser sits INSIDE the shade, 35 mm below its top
        bmesh.ops.translate(bm, vec=(cx, cy, hi.z - 0.035), verts=res['verts'])
        d = _new_obj(PFX + f'lamp diffuser {o.name.split("#")[-1]}', bm, [bpy.data.materials.get('v8_diningwall linen shade') or _mat('v8_diningwall linen shade', '#efe4cf', 0.85)])
        k.append(d.name)
        try:                                                                  # r9: opaque liner, rim -> 60 % of the shade height: no sideways leak
            lm = bpy.data.materials.get('v8_diningwall shade liner') or _mat('v8_diningwall shade liner', '#e8dcc6', 0.9)
            bl = bmesh.new(); bl.from_mesh(sh.data); bl.transform(M)
            zc = lo.z + 0.60 * (hi.z - lo.z)
            bmesh.ops.delete(bl, geom=[v for v in bl.verts if v.co.z > zc + 1e-4], context='VERTS')
            for v in bl.verts:
                dx, dy = v.co.x - cx, v.co.y - cy; v.co.x = cx + dx * 0.975; v.co.y = cy + dy * 0.975
            bmesh.ops.reverse_faces(bl, faces=bl.faces)
            ln = _new_obj(PFX + f'lamp liner {o.name.split("#")[-1]}', bl, [lm]); k.append(ln.name)
        except Exception as e:
            REPORT['notes'].append(f'lamp liner skipped: {e}')
        for l in bpy.data.objects:
            if l.type == 'LIGHT' and abs(l.location.x - cx) < 0.08 and abs(l.location.y - cy) < 0.08 and lo.z - 0.2 < l.location.z < hi.z:
                l.data.energy *= 0.18                                        # x0.27 of the r6 power: no mint pool on the teal
                try: l.data.shadow_soft_size = 0.065                          # 6.5 cm radius: the pool edge softens
                except Exception: pass
                try: l.data.use_temperature = True; l.data.temperature = 2700; l.data.color = (1, 1, 1)
                except Exception: pass
                k.append(f'{l.name} x0.18 2700 K r 6.5 cm')
    m = bpy.data.materials.get('v8_diningwall linen shade')
    if m:
        b = m.node_tree.nodes['Principled BSDF']
        try: b.inputs['Transmission Weight'].default_value = 0.0; b.inputs['Subsurface Weight'].default_value = 0.0
        except Exception: pass
    if k: REPORT['modified'].append('sideboard lamps: ' + ', '.join(k))


def _powder_leaf(m_teak):
    """the powder-room door leaf onto the wall's ONE old teak (object-linked slot override; the leaf belongs to v6_doors / v8_wallfix)"""
    lf = _ob('Door Powder Room – Dining leaf')
    if not lf: return
    for sl in lf.material_slots:
        if sl.material and sl.material.name == 'Door teak': sl.link = 'OBJECT'; sl.material = m_teak
    REPORT['modified'].append(f'MATERIAL OVERRIDE (object-linked, keep): {lf.name} Door teak -> {m_teak.name}')


def _pendant_linen():
    """pendant cones: own linen (the sideboard lamp shades keep their low transmission): #efe4cf, ~18 % transmission so the upper shell
    glows softly, fine plain-weave bump (0.6 mm threads)"""
    m = bpy.data.materials.get('v8_diningwall pendant linen')
    if m: return m
    m = _mat('v8_diningwall pendant linen', '#efe4cf', 0.85); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    for k_, v_ in (('Transmission Weight', 0.18), ('Subsurface Weight', 0.15)):
        try: b.inputs[k_].default_value = v_
        except Exception: pass
    try:
        tc = nt.nodes.new('ShaderNodeTexCoord'); ws = []
        for ax in ('X', 'Z'):
            w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = ax
            w.inputs['Scale'].default_value = 260.0; w.inputs['Distortion'].default_value = 0.6; w.inputs['Detail'].default_value = 0.0
            nt.links.new(tc.outputs['Object'], w.inputs['Vector']); ws.append(w)
        mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'
        nt.links.new(ws[0].outputs['Fac'], mx.inputs[0]); nt.links.new(ws[1].outputs['Fac'], mx.inputs[1])
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35; bp.inputs['Distance'].default_value = 0.0004
        nt.links.new(mx.outputs['Value'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    except Exception as e:
        REPORT['notes'].append(f'pendant linen weave skipped: {e}')
    return m


def _dining_fill():
    """the dining stretch of the teal fell to L 0.05-0.07 in its upper half while the lounge stretch sits at L 0.14-0.20: a very low
    2700 K soft area fill high in the dining bay, aimed at the west wall (no visible source, no hard shadow)"""
    if bpy.data.objects.get(PFX + 'dining fill'): return
    ld = bpy.data.lights.new(PFX + 'dining fill', 'AREA'); ld.shape = 'RECTANGLE'; ld.size = 3.2; ld.size_y = 0.9
    ld.energy = FILL_W
    try: ld.use_temperature = True; ld.temperature = 2700
    except Exception: ld.color = (1.0, 0.73, 0.42)
    try: ld.visible_glossy = False
    except Exception: pass
    lo = bpy.data.objects.new(PFX + 'dining fill', ld); _coll().objects.link(lo)
    lo.location = (FILL_X, 1.85, 2.45); lo.rotation_euler = (0.0, math.radians(75), 0.0)       # local -Z -> west, 15 deg down
    try: lo.visible_camera = False
    except Exception: pass
    REPORT['created'].append(f'{lo.name} (2700 K area 3.2 x 0.9 m, {FILL_W} W, x {FILL_X}, aimed west, invisible to camera)')


def _pendant_shades():
    """pendants read as dark copper cones with a bare bulb: the cone becomes a translucent linen shade (#efe4cf) with an opal diffuser across
    its mouth; canopy and rod stay 'Antique brass'"""
    lin = _pendant_linen()
    opal = bpy.data.materials.get('v8_diningwall opal diffuser')
    if not opal:
        opal = _mat('v8_diningwall opal diffuser', '#f4ead8', 0.5)
        b = opal.node_tree.nodes['Principled BSDF']
        try: b.inputs['Transmission Weight'].default_value = 0.55; b.inputs['Roughness'].default_value = 0.6
        except Exception: pass
    k = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.name.startswith('Dining – Pendant lamp #') or not o.name.endswith('cone'): continue
        for sl in o.material_slots: sl.link = 'OBJECT'; sl.material = lin
        lo, hi = _bounds([o]); M = o.matrix_world
        bot = [M @ v.co for v in o.data.vertices if (M @ v.co).z < lo.z + 0.003]
        cx = sum(v.x for v in bot) / len(bot); cy = sum(v.y for v in bot) / len(bot)
        r = max(((v.x - cx) ** 2 + (v.y - cy) ** 2) ** 0.5 for v in bot) - 0.004
        bm = bmesh.new(); res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=48, radius1=r, radius2=r, depth=0.003)
        bulb = next((q for q in bpy.data.objects if q.type == 'MESH' and q.name == o.name.replace(' cone', ' bulb')), None)
        zd = lo.z + 0.006
        if bulb: zd = min(zd, _bounds([bulb])[0].z - 0.006)
        bmesh.ops.translate(bm, vec=(cx, cy, zd), verts=res['verts'])
        d = _new_obj(PFX + f'pendant diffuser {o.name.split("#")[-1].split()[0]}', bm, [opal]); k.append(o.name)
        # antique-brass galleries: 15 mm ring at the rim, 12 mm collar at the top where the rod meets the cone
        top = [M @ v.co for v in o.data.vertices if (M @ v.co).z > hi.z - 0.003]
        rt = max(((v.x - cx) ** 2 + (v.y - cy) ** 2) ** 0.5 for v in top) if top else 0.02
        for tag, rr, zz, h_ in (('rim', r + 0.004, lo.z, 0.015), ('collar', max(rt, 0.012) + 0.003, hi.z - 0.012, 0.012)):
            bg = bmesh.new()
            a_ = bmesh.ops.create_cone(bg, cap_ends=False, cap_tris=False, segments=48, radius1=rr + 0.003, radius2=rr + 0.003, depth=h_)
            b_ = bmesh.ops.create_cone(bg, cap_ends=False, cap_tris=False, segments=48, radius1=rr, radius2=rr, depth=h_)
            lo_e = [e for e in bg.edges if e.is_boundary and e.verts[0].co.z < 0]; hi_e = [e for e in bg.edges if e.is_boundary and e.verts[0].co.z > 0]
            bmesh.ops.bridge_loops(bg, edges=lo_e); bmesh.ops.bridge_loops(bg, edges=hi_e); bmesh.ops.recalc_face_normals(bg, faces=bg.faces)
            bmesh.ops.translate(bg, vec=(cx, cy, zz + h_ / 2), verts=bg.verts)
            g = _new_obj(PFX + f'pendant {tag} gallery {o.name.split("#")[-1].split()[0]}', bg, [bpy.data.materials.get('Antique brass')])
    if k: REPORT['modified'].append('MATERIAL OVERRIDE (object-linked, keep): pendant cones -> translucent linen + opal diffuser discs: ' + ', '.join(k))


def _lampshades():
    """the sideboard lamp shades read paper-white: warm cream #efe4cf linen with translucency so they glow cream-amber when lit"""
    m = bpy.data.materials.get('v8_diningwall linen shade')
    if not m:
        m = _mat('v8_diningwall linen shade', '#efe4cf', 0.85)
        b = m.node_tree.nodes['Principled BSDF']
        for k, v in (('Transmission Weight', 0.35), ('Subsurface Weight', 0.25)):
            try: b.inputs[k].default_value = v
            except Exception: pass
        try: b.inputs['Subsurface Radius'].default_value = (0.02, 0.012, 0.006)
        except Exception: pass
    k = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith('Dining – Table lamp #') and o.name.endswith('shade'):
            for sl in o.material_slots:
                if sl.material: sl.link = 'OBJECT'; sl.material = m; k.append(o.name)
    if k: REPORT['modified'].append('MATERIAL OVERRIDE (object-linked, keep): ' + ', '.join(k) + ' -> warm linen #efe4cf, translucent')


# ------------------------------------------------------------------------------------------------ 7. powder-room door leaf
def _door_ajar(open_deg=30.0):
    """the powder-room leaf (teak, antique-brass lever) stood 90 deg open against the powder-room wall: set it ~30 deg ajar"""
    door = POWDER_DOOR; leaf = _ob(f'{door} leaf')
    root = _ob(door); pref = root.name if root else door
    if not leaf: return
    bpy.context.view_layer.update()
    hg = _ob(f'{door} hinge 1'); hp = (hg or leaf).matrix_world.translation.copy(); hp.z = 0
    ll, lh = _bounds([leaf]); far = Vector(((ll.x + lh.x) / 2, (ll.y + lh.y) / 2, 0)) - hp
    lin = _ob(f'{door} lining'); li_l, li_h = _bounds([lin]) if lin else (None, None)
    cur = math.atan2(far.y, far.x)
    closed = math.atan2(1.0, 0.0) if (li_h and (li_l.y + li_h.y) / 2 > hp.y) else math.atan2(-1.0, 0.0)
    # the leaf opens into the powder room (-x side): target = closed direction rotated towards -x by open_deg
    tgt = closed + math.radians(open_deg) * (1 if closed > 0 else -1)
    ang = tgt - cur
    R = Matrix.Translation(hp) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Translation(-hp)
    moved = []
    for o in bpy.data.objects:
        if o.name.startswith(pref) and o.parent and o.parent.name == pref and any(k in o.name for k in ('leaf', 'handle')):
            o.matrix_world = R @ o.matrix_world; moved.append(o.name)
    REPORT['moved'].append(f'{door}: leaf + handle rotated {math.degrees(ang):+.1f} deg about the hinge -> {open_deg:.0f} deg ajar ({", ".join(moved)})')


# ------------------------------------------------------------------------------------------------ checks
def _bvh(o, dg):
    """BVH of the object shrunk 1 mm along its vertex normals: touching / coplanar contact is not reported, real penetration is"""
    ev = o.evaluated_get(dg); me = ev.to_mesh(); M = o.matrix_world; R = M.to_3x3()
    vs = [M @ (v.co - v.normal * (0.001 / max(1e-6, (R @ v.normal).length))) for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return BVHTree.FromPolygons(vs, ps) if ps else None


def check(log=print):
    """intersection + support check of everything this package created or moved (returns a dict)"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    mine = [o for o in bpy.data.objects if o.name.startswith(PFX) and o.type == 'MESH']
    groups = [o for o in bpy.data.objects if o.parent is None and o.name.startswith(('Dining – Chair #', 'Dining – Bench #', 'Dining – Table #',
              'Dining – Rug #', 'Dining – Urli #35', 'Dining – Candle #', 'Dining – Vase #'))]
    moved = [q for o in groups for q in _family(o) if q.type == 'MESH']
    moved += [o for o in bpy.data.objects if o.name.startswith('Door Powder Room – Dining') and ('leaf' in o.name or 'handle' in o.name) and o.type == 'MESH']
    others = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith(PFX) and o.visible_get()]
    res = {'intersections': [], 'support': []}
    cache = {}
    def T(o):
        if o.name not in cache: cache[o.name] = _bvh(o, dg)
        return cache[o.name]
    for a in mine + moved:
        la, ha = _bounds([a]); ta = T(a)
        if not ta: continue
        for b in mine + others:
            if b is a or (b.parent is not None and b.parent == a.parent): continue
            if b in moved and moved.index(b) < moved.index(a) if a in moved else False: continue
            lb, hb = _bounds([b])
            if any(ha[i] < lb[i] - 1e-4 or hb[i] < la[i] - 1e-4 for i in range(3)): continue
            tb = T(b)
            if not tb: continue
            ov = ta.overlap(tb)
            if ov: res['intersections'].append((a.name, b.name, len(ov)))
    # support: bottom of each placed piece within 1 cm of the floor / a support surface below it (BVH rays against the other meshes,
    # started 2 mm above the piece's bottom so coplanar contact counts)
    raw = {}
    def RT(o):
        if o.name not in raw:
            ev = o.evaluated_get(dg); me = ev.to_mesh(); M = o.matrix_world
            raw[o.name] = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); ev.to_mesh_clear()
        return raw[o.name]
    for a in mine:
        lo, hi = _bounds([a])
        if lo.z < 0.01: res['support'].append((a.name, 'floor', round(lo.z, 4))); continue
        if a.name.endswith('shelf'):
            res['support'].append((a.name, 'carcass sides (spans %.3f m side to side)' % (hi.y - lo.y), 0.0)); continue
        if a.name.endswith('lip'):
            res['support'].append((a.name, 'fixed to the shelf front', 0.0)); continue
        cands = [b for b in mine + others if b is not a and b.type == 'MESH']
        best = None
        for b in cands:
            lb, hb = _bounds([b])
            if hb.x < lo.x or lb.x > hi.x or hb.y < lo.y or lb.y > hi.y or hb.z < lo.z - 0.05 or lb.z > lo.z + 0.003: continue
            t = RT(b)
            for fx, fy in ((0.5, 0.5), (0.3, 0.3), (0.7, 0.7), (0.3, 0.7), (0.7, 0.3)):
                o_ = Vector((lo.x + (hi.x - lo.x) * fx, lo.y + (hi.y - lo.y) * fy, lo.z + 0.002))
                h = t.ray_cast(o_, Vector((0, 0, -1)), 0.06)
                if h[0] is not None and (best is None or lo.z - h[0].z < best[1]): best = (b.name, lo.z - h[0].z)
        res['support'].append((a.name, best[0] if best else None, round(best[1], 4) if best else None))
    for r in res['intersections']: log('  INTERSECT', r)
    for r in res['support']: log('  SUPPORT', r)
    return res


# ------------------------------------------------------------------------------------------------ entry
def _apply(log=print, door_ajar=True):
    global LOG; LOG = log
    sc = bpy.context.scene
    if sc.get('v8_diningwall_applied'): log('v8_diningwall: already applied'); return REPORT
    bpy.context.view_layer.update()
    try: _door_geometry()
    except Exception as e: REPORT.setdefault('errors', []).append(f'door geometry: {e}')
    pa = bpy.data.objects.get('Passage arch wall'); ka = bpy.data.objects.get('Kitchen arch wall')
    y0 = _bounds([pa])[1].y if pa else -0.283                     # v7: the passage-arch pier's north end; v5: the old post (kept: v5's sconce is on it)
    yn = _bounds([ka])[0].y if ka else DY1 - 0.003               # v7: the kitchen-arch wall's dining face; v5: room edge (4.017)
    try: _shift_sideboard(0.20)
    except Exception as e: REPORT.setdefault('errors', []).append(f'sideboard shift: {e}')
    console = next((o for o in bpy.data.objects if o.name.startswith('Dining – Console #') and o.parent is None), None)
    c_hi = _bounds([q for q in _family(console) if q.type == 'MESH'])[1].y if console else 2.12
    for o in bpy.data.objects:                                     # the console's lamps may overhang its end
        if o.name.startswith('Dining – Table lamp #') and o.parent is None:
            c_hi = max(c_hi, _bounds([q for q in _family(o) if q.type == 'MESH'])[1].y)
    a_out = LIN_IN_S - ARCH_REVEAL - ARCH_W
    niche_yc = (c_hi + a_out) / 2
    log('v8_diningwall: wall run y %.3f..%.3f, cabinet centre y %.3f (between console/lamps %.3f and architrave %.3f)' % (y0, yn, niche_yc, c_hi, a_out))
    # client, Dec 4: "I like colour and clash of colours" -> a confident deep peacock-teal limewash wall, the niche lined in burnt-orange
    # lime: teal / burnt orange / brass clash on purpose with the mismatched coloured chair seats (v8_cane)
    # ONE material on every teal face of the run: DESIGN teal #0f6f74 at true colour, saturation -10 % -> #196f74; cloud +-8 %
    m_clay = _limewash('Peacock teal limewash', '#186b78', 1.0, '#196c79', cloud=0.03, stroke=0.02)   # true peacock h188, no pre-compensation (STYLE); renders h169-172 under the 3500 K grade
    m_teak = _mandir_local_teak(_mat('Door teak', '#6b4428', 0.55))      # ONE old teak on this wall (the shared 'Door teak' scan stays untouched)
    m_brass = _antique_brass()
    try: prof, cuts = _top_profile(y0, yn)
    except Exception as e: prof, cuts = [(y0, yn, CEIL)], []; REPORT.setdefault('errors', []).append(f'top profile: {e}')
    for c in cuts: REPORT['notes'].append(f'finish top stops under {c[3]} (z {c[2]:.3f}) for y {c[0]:.3f}..{c[1]:.3f}')
    def step(label, fn, *a, **k):
        """every sub-step is isolated: a failure is logged into the report and the chain continues (this module runs inside the shared
        apply chain of all packages and must never fail it)"""
        try: return fn(*a, **k)
        except Exception as e:
            import traceback
            REPORT.setdefault('errors', []).append(f'{label}: {type(e).__name__}: {e}'); log('v8_diningwall: STEP FAILED', label, e)
            log(traceback.format_exc())
            return None
    step('strip wallpaper', _strip_walls, y0, yn, None)
    step('wall finish', _skin, y0, yn, prof, m_clay)
    if pa:
        top = prof[0][2] if prof else CEIL
        A, B = -1.913, -0.383                                        # passage-arch opening (v7_kitchen.build_passage_arch)
        yN = y0 - 0.015; yS = (A + B) - yN                           # the two pilasters frame the arch symmetrically
        step('pilaster north', _pilaster, yN, top, m_teak, 'north', move_mandir=False)
        step('pilaster south', _pilaster, yS, top, m_teak, 'south')
        step('teal run', _extend_run, m_clay, top)
        con = _root('Dining – Console #')
        y_hi = _bounds([q for q in _family(con) if q.type == 'MESH'])[0].y if con else 0.505
        y_shaft = yN + 0.065                                         # north pilaster shaft edge
        step('mandir rebuild', _rebuild_mandir, m_teak, m_brass, y_shaft, y_hi, yc_force=y_shaft + 0.165 + 0.234 + 0.070)   # r8.2: 70 mm further south, clear of the pilaster in camera
        step('family skirting', _family_skirting, m_teak)
    arch = step('architrave', _architrave, yn, m_teak)
    if arch: step('skirting', _skirting, y0, arch[1], arch[2], m_teak)
    step('vitrine', _wall_cabinet, niche_yc, m_teak, m_brass, prof[0][2] if prof else CEIL)
    step('#39 end chairs', _tuck_end_chairs)
    step('bench walkway', _bench_walkway)
    step('rug + lift', _rug_and_lift)
    if door_ajar: step('powder door', _door_ajar)
    step('pendant brass', _pendants_brass, m_brass)
    step('raise pendants', _raise_pendants)
    step('accents', _accents)
    step('lampshades', _lampshades)
    step('table lamps', _table_lamps)
    step('pendant shades', _pendant_shades)
    step('dining fill', _dining_fill)
    step('powder leaf teak', _powder_leaf, m_teak)
    step('powder bulbs', _powder_bulbs)
    bpy.context.view_layer.update()
    sc['v8_diningwall_applied'] = 1
    REPORT['geometry'] = dict(wall_run_y=[round(y0, 3), round(yn, 3)], finish_slab_x=[XW, XF], cabinet_centre_y=round(niche_yc, 3),
                              top_profile=[[round(a, 3), round(b, 3), round(z, 3)] for a, b, z in prof])
    return REPORT



def apply(log=print, door_ajar=True):
    """entry point for the shared apply chain: never raises (errors are logged and returned in REPORT['errors'])"""
    try: return _apply(log=log, door_ajar=door_ajar)
    except Exception as e:
        import traceback
        REPORT.setdefault('errors', []).append(f'apply: {type(e).__name__}: {e}'); log('v8_diningwall: FAILED (chain continues)', e); log(traceback.format_exc())
        return REPORT


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if len(args) != 2: sys.exit('usage: python3 v8_diningwall.py <in.blend> <out.blend>')
    src, dst = (os.path.abspath(a) for a in args)
    if src == dst: sys.exit('refusing to overwrite the input blend')
    bpy.ops.wm.open_mainfile(filepath=src)
    rep = apply(log=print)
    rep['check'] = check(log=print)
    bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True)
    print(json.dumps({k: v for k, v in rep.items() if k != 'check'}, indent=1))
    print('saved', dst)
