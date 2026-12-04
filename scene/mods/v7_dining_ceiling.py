"""v7 BEAM CEILING: one continuous exposed-teak beam ceiling over the Dining, Family Lounge, Living, Kitchen and Wet Kitchen, with the
light fittings on the beams.

Client: "The wooden ceiling features in the dining room ends abruptly it should extend to that entire space" (+ "still not going to the
living, family room and kitchen"). One system, one rafter rhythm (c/c 0.656, clear bay 0.556), every member end on a wall, a wall plate,
a header or floor-to-ceiling joinery; beams review r1 fixes included.

Removes: v5 'Dining – beam*' / 'Dining – rafter*' / 'Kitchen – rafter*', the flat disc fittings '<Room> – Light fixture', 'Dining – Light',
'Kitchen – Light', the living / family track systems, the wet-kitchen recessed discs 'Wet Kitchen – downlight *'.

Builds ('Beam teak aged', 3 mm bevel, sawn ends in 'Beam teak end grain'; main beam/header 0.22 x 0.28, plate 0.14 x 0.18, rafter 0.10 x 0.14):
  Dining/Family/Living: north header on the kitchen-arch line (+ packer to the stepped living north wall), west wall plate, girder on the
  dining|living line, main beam x -1.22 (dining pendants, family fan), living beam x 2.755 (living pendant), living east plate, 13 rafters.
  Kitchen: plate on the arch wall, west / east wall plates, a plate on the tall bank's crown face, 4 rafters (first ~0.33 m north of the
  arch plate, one exactly on the island pendant line) + 80 mm antique-brass block canopies for the island pendants.
  Wet kitchen: west / east wall plates between the ceiling-high units and the pantry, 2 rafters on the kitchen lines; copper pendant
  moved onto a rafter.
Lighting (all 2700 K blackbody, antique brass): cylinder downlights on the main / living beam sides at bay centres, adjustable spots under
rafters (living gallery, family TV wall, kitchen worktops + dresser, wet-kitchen sink / worktop); family fan re-hung from the main beam
(teak blades, brass motor + downrod, amber glass), living pendant canopy / cord in brass.

v8 (beams review r2): ONE clamped old-teak material ('Beam teak aged', albedo #6f4729..#85572e, mean #7a4f2c, +-5 % per object, box
mapping with a random roll / offset per object, end grain in the same shader, roughness 0.45..0.65, 3 mm 2-segment bevel + weighted
normals); family fan WITHOUT light kit (opal disc + its lamp deleted), brass motor / downrod from an 80 mm brass block, teak blades,
bay nearest y -2.46, blades 0.30 below the rafter soffits; kitchen rafters 600 mm c/c, first 350 mm clear of the arch plate; wet kitchen
100x150 wall plates at rafter-soffit height with the rafters bearing on them, a rafter on the copper pendant's line, 80 mm brass block
canopy, lamp raised inside the shade over an opal diffuser; dining cones: lamp + bulb raised 35 mm, opal 2700 K diffuser disc in the
mouth; beam cylinders are up/down (soft 2700 K up-wash); gallery spots on the living beam every second bay (30 deg) aimed at the brick
gallery, sideboard spots on the dining beam's west face; header / main-beam ends run 10 mm into the wall over teak bearing blocks.
Every step is guarded (_step: logged, never raises into the chain); re-running is idempotent.
v8 r3 (beams review r3): teak rebuilt as a 3D procedural (growth rings around a per-object pith line: ~3 mm latewood lines, ~16 mm growth
bands, figure + knot breakup, true end grain on cut ends, no projection seams); kitchen tall bank: 100 x 150 front plate on its crown line +
trimmer under rafter 03, rafters bear on them (extents logged as 'TALL-BANK PLATES' for the joinery crown); wet-kitchen plaster cylinders
removed; fan blades tapered + 3 mm bevel + value 0.92 ('teak_value'), blades 0.40 below the rafters; gallery / sideboard scallop spots on
every second rafter 0.85 m off the wall, aimed 32 deg down, 36 deg cone.

    python3 mods/v7_dining_ceiling.py <in.blend> <out.blend>
    import v7_dining_ceiling; v7_dining_ceiling.apply(log=print)      # on whatever blend is open; returns a report dict
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

ROOMS = {'Dining': (-3.47, -0.41, 1.03, 4.02), 'Family Lounge': (-3.47, -5.36, 1.03, -0.41), 'Living': (1.03, -0.49, 4.49, 4.02),
         'Kitchen': (-3.47, 4.02, 0.78, 7.63), 'Wet Kitchen': (-6.29, 4.8, -3.77, 7.4)}
ZONE = (-6.4, -5.5, 4.6, 7.7)                                       # plan box of the beam ceiling
ISLAND_Y = 5.274                                                    # island pendants' line when no kitchen pendants exist yet (first rafter 0.35 m off the arch plate)
ARCH_YK = 4.128                                                     # kitchen face of the kitchen-arch wall
MAIN_X = -1.22                                                      # dining pendants' line
LIV_X = 2.755                                                       # living pendant's line
FAN_DROP = 0.40                                                     # fan blades this far below the rafter soffits (longer visible downrod)
FAN_Y = -2.46                                                       # family fan: rafter bay nearest this line
UP_W = 9.0                                                          # up-component of each beam cylinder (W)
WET_PX = -5.70                                                      # wet-kitchen pendant x on its rafter: over the aisle in front of the sink
GIRDER_XO = 1.031                                                   # east face line of the dining / family = family east wall face
ARCH_Y = 3.948                                                      # dining face of the v7 kitchen-arch wall
NORTH_FACE = ARCH_Y - 0.002
HDR_W, HDR_D = 0.22, 0.28
PLT_W, PLT_D = 0.14, 0.18
RAF_W, RAF_D = 0.10, 0.14
N_RAF = 13
BEVEL = 0.003                                                       # 3 mm arris bevel, 2 segments
TEMP = 2700.0
OLD_PREFIX = ('Dining – beam', 'Dining – rafter', 'Kitchen – rafter')
FIXTURES = ['%s – Light fixture' % r for r in ('Dining', 'Kitchen', 'Foyer', 'Living', 'Family Lounge', 'Wet Kitchen')] + ['Dining – Light', 'Kitchen – Light']
TRACKS = ('Living – track', 'Family Lounge – track', 'Wet Kitchen – downlight', 'Wet Kitchen – brass ceiling cylinder')   # v8 r3: plaster-mounted cylinders out (the rafter spots do that job)
TAG = 'v7_beam_ceiling'
JOINERY = ('Kitchen v7.sage', 'Wet Kitchen – v7.sage', 'Wet Kitchen – v7 pantry.sage')   # floor-to-ceiling joinery a plate may butt
LOG = print


def _is_struct(o):
    n = o.name
    return n == 'Walls' or n.endswith(('arch wall', 'arch wall east return', 'return wall', 'brick TV wall'))


def _ray_struct(sc, dg, p, d, dist):
    p = Vector(p); d = Vector(d).normalized(); t = 0.0
    while t < dist:
        h, loc, n, i, o, m = sc.ray_cast(dg, p + d * t, d, distance=dist - t)
        if not h: return None
        if _is_struct(o): return (loc - p).dot(d), o.name
        t = (loc - p).dot(d) + 1e-4
    return None


def _face(sc, dg, pts, d, lo, hi, pick=min):
    """wall face coordinate along axis d hit from the sample points (only hits inside [lo, hi] along that axis); pick=min/max"""
    d = Vector(d); ax = 0 if abs(d.x) > 0.5 else 1; vals = []
    for p in pts:
        r = _ray_struct(sc, dg, p, d, 12)
        if r:
            c = Vector(p)[ax] + d[ax] * r[0]
            if lo <= c <= hi: vals.append(c)
    return pick(vals) if vals else None


def _coll(name):
    c = bpy.data.collections.get(name)
    if not c: c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c


def _tag(o): o[TAG] = 1; return o


def _finish_teak(o, mat):
    """one shared teak material + weighted normals over the 2-segment arris bevel (no shading streaks on the long faces)"""
    me = o.data; me.materials.clear(); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True; p.material_index = 0
    try: me.set_sharp_from_angle(angle=math.radians(40))
    except Exception: pass
    try:
        if not any(md.type == 'WEIGHTED_NORMAL' for md in o.modifiers):
            md = o.modifiers.new('v8 weighted normals', 'WEIGHTED_NORMAL'); md.keep_sharp = True; md.mode = 'FACE_AREA'
    except Exception as e: LOG('v8 teak: weighted normal skipped on %s (%s)' % (o.name, e))


def _block(name, c, size, mat, coll, bevel=BEVEL):
    """bevelled teak block (bearing blocks / corbels) centred on c, axis-aligned"""
    bm = bmesh.new(); res = bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=size, verts=res['verts'])
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.location = c; _finish_teak(o, mat); o['v7_dining_ceiling'] = 1; o['v8_block'] = 1; _tag(o)
    return o


def _beam(name, a, b, w, d, top, mat, coll):
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0)); L = (b - a).length; m = (a + b) / 2
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(L, w, d), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(BEVEL, min(L, w, d) * 0.45), segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o); _finish_teak(o, mat)
    o.location = (m.x, m.y, top - d / 2); o.rotation_euler = (0, 0, math.atan2(b.y - a.y, b.x - a.x))
    o['v7_dining_ceiling'] = 1; _tag(o)
    return o, dict(name=name, a=a, b=b, w=w, d=d, top=top)


# ------------------------------------------------------------------------------------------------ light fittings
def _mat(name, fn):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; fn(m); return m


def _lens_mat():
    def f(m):
        nt = m.node_tree; nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); bb = nt.nodes.new('ShaderNodeBlackbody')
        bb.inputs['Temperature'].default_value = TEMP; nt.links.new(bb.outputs[0], em.inputs['Color']); em.inputs['Strength'].default_value = 12.0
        nt.links.new(em.outputs[0], out.inputs['Surface'])
    return _mat('Beam spot lens 2700K', f)


def _brass():
    for n in ('Decor brass aged', 'Master aged brass', 'Lamp brass', 'soft_brass'):
        if bpy.data.materials.get(n): return bpy.data.materials[n]
    def f(m):
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (0.45, 0.30, 0.12, 1)
        b.inputs['Metallic'].default_value = 1; b.inputs['Roughness'].default_value = 0.4
    return _mat('Beam spot antique brass', f)


def _black():
    """darker patinated antique brass for the caps / bezels / stems (no black on the fittings)"""
    def f(m):
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (0.26, 0.16, 0.07, 1)
        b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.48
    return _mat('Beam spot brass patina', f)


def _cyl(bm, p0, p1, r, seg=24, mat_index=0):
    p0, p1 = Vector(p0), Vector(p1); ax = p1 - p0; L = ax.length
    q = ax.normalized().to_track_quat('Z', 'Y'); M = Matrix.Translation((p0 + p1) / 2) @ q.to_matrix().to_4x4()
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r, depth=L, matrix=M)
    for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = mat_index; f.smooth = True


def _box(bm, c, size, mat_index=0):
    res = bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=size, verts=res['verts']); bmesh.ops.translate(bm, vec=c, verts=res['verts'])
    for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = mat_index


def _fitting(name, mount, normal, aim, energy, spot_deg, coll, kind):
    """kind 'side': cylinder downlight on a brass clamp plate + arm off a vertical beam face (normal = face normal);
       kind 'under': adjustable spot on a brass canopy + black stem under a beam / rafter (normal = (0,0,-1)).
       Returns (parts object, light object). Mesh in world coordinates (identity transform), light at the lens."""
    mount, normal, aim = Vector(mount), Vector(normal).normalized(), Vector(aim).normalized()
    bm = bmesh.new()                                                # material slots: 0 brass, 1 black, 2 lens
    m0 = mount + normal * 0.001
    if kind == 'side':
        up = Vector((0, 0, 1)); side = normal.cross(up)
        _box(bm, m0 + normal * 0.003, Vector((abs(normal.x) * 0.006 + abs(side.x) * 0.05, abs(normal.y) * 0.006 + abs(side.y) * 0.05, 0.075)), 0)
        pivot = m0 + normal * 0.062
        _cyl(bm, m0 + normal * 0.006, pivot, 0.006, 12, 1)
        _cyl(bm, pivot - side * 0.016, pivot + side * 0.016, 0.009, 16, 1)      # knuckle
        r, top, L = 0.030, 0.035, 0.115
    else:
        _cyl(bm, m0, m0 + normal * 0.012, 0.032, 32, 0)                         # canopy
        pivot = m0 + normal * 0.075
        _cyl(bm, m0 + normal * 0.012, pivot, 0.005, 12, 1)                       # stem
        r, top, L = 0.032, 0.045, 0.13
    b0 = pivot - aim * top; b1 = pivot + aim * (L - top)
    _cyl(bm, b0, b1, r, 32, 0)                                                   # brass body
    _cyl(bm, b0 - aim * 0.004, b0 + aim * 0.002, r * 0.8, 32, 1)                # black end cap
    _cyl(bm, b1 - aim * 0.003, b1 + aim * 0.012, r * 1.04, 32, 1)               # black bezel / snoot
    _cyl(bm, b1 - aim * 0.012, b1 - aim * 0.004, r * 0.72, 32, 2)               # lens, recessed in the bezel
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for mt in (_brass(), _black(), _lens_mat()): me.materials.append(mt)
    o = _tag(bpy.data.objects.new(name, me)); coll.objects.link(o)
    ld = bpy.data.lights.new(name + ' lamp', 'SPOT'); ld.energy = energy; ld.color = (1, 1, 1)
    ld.use_temperature = True; ld.temperature = TEMP
    ld.spot_size = math.radians(spot_deg); ld.spot_blend = 0.35; ld.shadow_soft_size = 0.015
    lo = _tag(bpy.data.objects.new(name + ' lamp', ld)); coll.objects.link(lo)
    lo.location = b1 - aim * 0.002; lo.rotation_euler = aim.to_track_quat('-Z', 'Y').to_euler()
    o['v7_fitting'] = 1
    return o, lo


def _warm(ld):
    try: ld.use_temperature = True; ld.temperature = TEMP; ld.color = (1, 1, 1)
    except Exception: pass


TEAK_LO = '#6f4729'                                                 # grain dark / light ends (sRGB) inside the old-teak clamp #6b4428..#8a5a30;
TEAK_HI = '#85572e'                                                 # their mean is the #7a4f2c midtone, +-5 % per member stays inside the clamp
TEAK_K_LO, TEAK_K_HI = '#6f4a24', '#855a28'                         # kitchen members (teak_kitchen=1): same clamp, hue ~31, less red/blue


def _lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


def _img_range(img):
    """5th / 95th percentile of the texture's linear luminance (grain contrast normalised to 0..1 before the clamp)"""
    try:
        import numpy as np
        a = np.empty(len(img.pixels), dtype=np.float32); img.pixels.foreach_get(a); a = a.reshape(-1, 4)[::7, :3]
        a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
        l = a @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32); lo, hi = np.percentile(l, [5, 95])
        return float(lo), float(hi)
    except Exception as e:
        LOG('v8 teak: texture range fallback (%s)' % e); return 0.012, 0.07


def _tune_teak(m):
    """ONE shared old-teak material for every beam, rafter, plate, block and the fan blades (v8 r3 rebuild, idempotent).
    3D procedural, no projection (so no box-map seams): growth rings around a pith line parallel to the member axis (object X),
    offset per object (Object Info random) 0.15..0.45 m outside the section, so the long faces show flat-sawn / quartered grain lines
    at ~3 mm spacing with noise distortion, figure and knot breakup, and the sawn ends show true end-grain rings. Base colour is
    CLAMPED: grain fac lerps #6f4729..#85572e (mean #7a4f2c), then +-5 % value and +-3 deg hue per object; an object property
    'teak_value' (default 1) scales value (fan blades 0.92). Roughness 0.45..0.65 with noise breakup; a fine bump from the grain."""
    nt = m.node_tree; N = nt.nodes; L = nt.links
    if N.get('v8 teak r5'): return
    N.clear()
    def node(t, x=0, y=0, **kw):
        n = N.new(t); n.location = (x, y)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    tag = node('ShaderNodeValue', -1600, 500); tag.name = 'v8 teak r5'; tag.label = 'v8 teak r5 (one old-teak material)'
    out = node('ShaderNodeOutputMaterial', 1000, 0); bsdf = node('ShaderNodeBsdfPrincipled', 700, 0)
    L.new(bsdf.outputs[0], out.inputs['Surface'])
    tc = node('ShaderNodeTexCoord', -1600, 0); oi = node('ShaderNodeObjectInfo', -1600, -300)
    def math(op, a, b=None, c=None):
        n = node('ShaderNodeMath', -1300, -500); n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    rnd = oi.outputs['Random']
    r2 = math('FRACT', math('MULTIPLY', rnd, 7.31)); r3 = math('FRACT', math('MULTIPLY', rnd, 13.7)); r4 = math('FRACT', math('MULTIPLY', rnd, 23.3))
    ang = math('MULTIPLY', r2, 6.2832); rad = math('MULTIPLY_ADD', r3, 0.30, 0.15)          # pith direction / distance from the axis
    off = node('ShaderNodeCombineXYZ', -1150, -200); L.new(math('MULTIPLY', rnd, 37.0), off.inputs[0])
    L.new(math('MULTIPLY', math('COSINE', ang), rad), off.inputs[1]); L.new(math('MULTIPLY', math('SINE', ang), rad), off.inputs[2])
    va = node('ShaderNodeVectorMath', -950, 0, operation='ADD'); L.new(tc.outputs['Object'], va.inputs[0]); L.new(off.outputs[0], va.inputs[1])
    # slight taper of the rings along the member (cone, not a perfect cylinder) + low-frequency wobble
    wob = node('ShaderNodeTexNoise', -800, 250); wob.inputs['Scale'].default_value = 2.5; wob.inputs['Detail'].default_value = 2.0
    L.new(va.outputs[0], wob.inputs['Vector'])
    wv = node('ShaderNodeVectorMath', -650, 250, operation='SUBTRACT'); L.new(wob.outputs['Color'], wv.inputs[0]); wv.inputs[1].default_value = (0.5, 0.5, 0.5)
    ws = node('ShaderNodeVectorMath', -500, 250, operation='SCALE'); L.new(wv.outputs[0], ws.inputs[0]); ws.inputs['Scale'].default_value = 0.09
    vg = node('ShaderNodeVectorMath', -350, 100, operation='ADD'); L.new(va.outputs[0], vg.inputs[0]); L.new(ws.outputs[0], vg.inputs[1])
    rings = node('ShaderNodeTexWave', -150, 200, wave_type='RINGS', rings_direction='X', wave_profile='SAW')
    rings.inputs['Scale'].default_value = 105.0; rings.inputs['Distortion'].default_value = 2.5
    rings.inputs['Detail'].default_value = 2.0; rings.inputs['Detail Scale'].default_value = 0.6; rings.inputs['Detail Roughness'].default_value = 0.6
    L.new(vg.outputs[0], rings.inputs['Vector'])
    lw = node('ShaderNodeMapRange', 50, 200, clamp=True); lw.inputs[1].default_value = 0.55; lw.inputs[2].default_value = 1.0      # latewood lines
    L.new(rings.outputs['Fac'], lw.inputs[0])
    fig = node('ShaderNodeTexNoise', -150, 450); fig.inputs['Scale'].default_value = 3.5; fig.inputs['Detail'].default_value = 4.0
    L.new(vg.outputs[0], fig.inputs['Vector'])
    knot = node('ShaderNodeTexVoronoi', -150, -100); knot.inputs['Scale'].default_value = 2.2; L.new(va.outputs[0], knot.inputs['Vector'])
    kn = node('ShaderNodeMapRange', 50, -100, clamp=True); kn.inputs[1].default_value = 0.0; kn.inputs[2].default_value = 0.06
    kn.inputs[3].default_value = 0.0; kn.inputs[4].default_value = 1.0; L.new(knot.outputs['Distance'], kn.inputs[0])
    # tone 0..1: figure (broad) minus latewood lines, darkened in the knot cores
    t1 = math('MULTIPLY_ADD', fig.outputs['Fac'], 1.6, -0.15)
    br = node('ShaderNodeTexWave', -150, 650, wave_type='RINGS', rings_direction='X', wave_profile='SIN')       # broad growth bands
    br.inputs['Scale'].default_value = 16.0; br.inputs['Distortion'].default_value = 5.0; br.inputs['Detail'].default_value = 2.5
    br.inputs['Detail Scale'].default_value = 0.8; L.new(vg.outputs[0], br.inputs['Vector'])
    bb_ = node('ShaderNodeMapRange', 50, 650, clamp=True); bb_.inputs[1].default_value = 0.35; bb_.inputs[2].default_value = 0.9
    L.new(br.outputs['Fac'], bb_.inputs[0])
    t2 = math('SUBTRACT', math('SUBTRACT', t1, math('MULTIPLY', lw.outputs[0], 0.15)), math('MULTIPLY', bb_.outputs[0], 0.25))
    fsc = node('ShaderNodeVectorMath', -350, 800, operation='MULTIPLY'); L.new(vg.outputs[0], fsc.inputs[0]); fsc.inputs[1].default_value = (2.0, 90.0, 90.0)
    fib = node('ShaderNodeTexNoise', -150, 850); fib.inputs['Scale'].default_value = 1.0; fib.inputs['Detail'].default_value = 3.0; L.new(fsc.outputs[0], fib.inputs['Vector'])
    t2 = math('ADD', t2, math('MULTIPLY_ADD', fib.outputs['Fac'], 0.30, -0.15))                    # ~30 % fine straight fibre streaks along the member
    tone = math('MULTIPLY', math('MULTIPLY_ADD', kn.outputs[0], 0.6, 0.4), t2)
    tone = math('MULTIPLY_ADD', tone, 1.0, 0.42)
    mix = node('ShaderNodeMix', 300, 200, data_type='RGBA', clamp_factor=True); mix.inputs[6].default_value = _lin(TEAK_LO); mix.inputs[7].default_value = _lin(TEAK_HI)
    L.new(tone, mix.inputs[0])
    # kitchens (STYLE 20a7bfd: sage kitchens graded at 3000 K, ceiling teak must hold h12 lit): members flagged 'teak_kitchen' use
    # endpoints inside the same clamp but less red / less blue (#6f4a24..#855a28, hue ~31) -> one material, per-object switch
    kmix = node('ShaderNodeMix', 300, 0, data_type='RGBA', clamp_factor=True); kmix.inputs[6].default_value = _lin(TEAK_K_LO); kmix.inputs[7].default_value = _lin(TEAK_K_HI)
    L.new(tone, kmix.inputs[0])
    kat = node('ShaderNodeAttribute', 300, -150, attribute_type='OBJECT', attribute_name='teak_kitchen')
    ksel = node('ShaderNodeMix', 400, 100, data_type='RGBA', clamp_factor=True); L.new(kat.outputs['Fac'], ksel.inputs[0])
    L.new(mix.outputs[2], ksel.inputs[6]); L.new(kmix.outputs[2], ksel.inputs[7])
    hsv = node('ShaderNodeHueSaturation', 500, 200); L.new(ksel.outputs[2], hsv.inputs['Color'])
    attr = node('ShaderNodeAttribute', 300, 450, attribute_type='OBJECT', attribute_name='teak_value')
    tv = math('MAXIMUM', attr.outputs['Fac'], 0.0); tv = math('ADD', tv, math('MULTIPLY', math('LESS_THAN', attr.outputs['Fac'], 0.01), 1.0))   # unset -> 1
    L.new(math('MULTIPLY_ADD', r4, 0.0167, 0.4917), hsv.inputs['Hue'])                     # +-3 deg
    L.new(math('MULTIPLY', math('MULTIPLY_ADD', rnd, 0.10, 0.95), tv), hsv.inputs['Value'])
    L.new(hsv.outputs['Color'], bsdf.inputs['Base Color'])
    rn = node('ShaderNodeTexNoise', 300, -300); rn.inputs['Scale'].default_value = 9.0; L.new(va.outputs[0], rn.inputs['Vector'])
    rr = math('MULTIPLY_ADD', math('ADD', rn.outputs['Fac'], math('MULTIPLY', lw.outputs[0], 0.3)), 0.2, 0.43)
    L.new(math('MINIMUM', math('MAXIMUM', rr, 0.45), 0.65), bsdf.inputs['Roughness'])
    bp = node('ShaderNodeBump', 500, -300); bp.inputs['Strength'].default_value = 0.08; bp.inputs['Distance'].default_value = 0.0004
    L.new(lw.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], bsdf.inputs['Normal'])
    try: bsdf.inputs['Specular IOR Level'].default_value = 0.5
    except Exception: pass


# ------------------------------------------------------------------------------------------------ main
def _remove(o, gone):
    gone.append(o.name); data = o.data; bpy.data.objects.remove(o)
    if data is not None and data.users == 0:
        (bpy.data.meshes if isinstance(data, bpy.types.Mesh) else bpy.data.lights if isinstance(data, bpy.types.Light) else bpy.data.curves if isinstance(data, bpy.types.Curve) else None).remove(data) \
            if isinstance(data, (bpy.types.Mesh, bpy.types.Light, bpy.types.Curve)) else None


def _ceiling_z(sc, dg):
    zs = []
    for x, y in ((-2.6, 0.6), (-0.3, 3.2), (-2.6, -2.0), (0.3, -4.6), (2.0, 0.5), (3.9, 3.2), (1.15, 2.0)):
        p = Vector((x, y, 2.3)); t = 0.0
        while t < 1.5:
            h, loc, n, i, o, m = sc.ray_cast(dg, p + Vector((0, 0, t)), Vector((0, 0, 1)), distance=1.5 - t)
            if not h: break
            if o.name.startswith('Ceiling'): zs.append(loc.z); break
            t = loc.z - p.z + 1e-4
    return max(zs) if zs else 2.9


def _family_fan(x, raf_y, beam_soffit, coll, teak):
    """family-lounge fan, NO light kit (v8 beams r2): the white opal disc + its 70 W lamp are deleted; antique-brass motor housing and
    downrod, teak blades (the one beam-teak material), hung from an 80 mm antique-brass block on the main beam's soffit in the middle of
    a rafter bay, dropped so the blades sit >= 0.30 m below the rafter soffits. Idempotent: the move is done once (root['v7_fan']); the
    block (tagged, deleted with the module's objects) is rebuilt on every run."""
    root = bpy.data.objects.get('Family Lounge – Ceiling fan')
    if not root: LOG('v8 fan: no family fan'); return None
    kids = {o.name[len(root.name) + 1:]: o for o in root.children}
    for k in [k for k in kids if k.startswith(('opal', 'light', 'bulb', 'glass'))]:        # light kit + its emitter
        o = kids.pop(k); LOG('v8 fan: light kit part deleted:', o.name); bpy.data.objects.remove(o)
    lt = bpy.data.objects.get('Family Lounge – Light')
    if lt: LOG('v8 fan: fan light-kit lamp deleted:', lt.name); bpy.data.objects.remove(lt)
    def zmax(o): return max((o.matrix_world @ Vector(c)).z for c in o.bound_box)
    if not root.get('v7_fan'):
        ys = sorted(raf_y); y0 = FAN_Y                               # bay north of the old spot: the whole fan reads in the wide views
        k = min(range(len(ys) - 1), key=lambda i: abs((ys[i] + ys[i + 1]) / 2 - y0)); y = (ys[k] + ys[k + 1]) / 2
        blade_top = max(zmax(o) for n, o in kids.items() if n.startswith('blade'))
        dz = min(0.0, (beam_soffit + HDR_D - RAF_D) - FAN_DROP - blade_top)        # blades FAN_DROP below the rafter soffits
        mw = root.matrix_world.copy(); dxy = Vector((x, y, 0)) - Vector((mw.translation.x, mw.translation.y, 0))
        mw.translation += Vector((dxy.x, dxy.y, dz)); root.matrix_world = mw; root['v7_fan'] = 1
        bpy.context.view_layer.update()
        if 'canopy' in kids: bpy.data.objects.remove(kids.pop('canopy'))
    elif 'canopy' in kids: bpy.data.objects.remove(kids.pop('canopy'))
    bpy.context.view_layer.update()
    motor_top = zmax(kids['motor']) if 'motor' in kids else beam_soffit - 0.12
    blk = beam_soffit - 0.03
    if 'downrod' in kids:                                           # downrod: motor -> brass block
        rd = kids['downrod']
        if rd.data.users > 1: rd.data = rd.data.copy()
        M = rd.matrix_world; Mi = M.inverted()
        zs = [(M @ v.co).z for v in rd.data.vertices]; zmid = (min(zs) + max(zs)) / 2
        for v in rd.data.vertices:
            w = M @ v.co; w.z = blk - 0.0005 if w.z > zmid else motor_top - 0.01; v.co = Mi @ w
        rd.data.update()
    bm = bmesh.new(); c = root.matrix_world.translation
    _box(bm, Vector((c.x, c.y, (blk + beam_soffit - 0.0008) / 2)), Vector((0.08, 0.08, beam_soffit - 0.0008 - blk)), 0)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.002, segments=2, affect='EDGES', clamp_overlap=True)
    me = bpy.data.meshes.new('Family Lounge – fan beam block'); bm.to_mesh(me); bm.free(); me.materials.append(_brass())
    ob = bpy.data.objects.new(me.name, me); coll.objects.link(ob); _tag(ob); ob['v7_fitting'] = 1; ob['v7_mount'] = 'Dining – ceiling main beam'
    for n, o in kids.items():                                       # blades: tapered (root 100 % -> tip 70 %), 3 mm 2-seg bevel, value -8 %
        if n.startswith('blade') and o.type == 'MESH' and not o.get('v8_blade'):
            try:
                if o.data.users > 1: o.data = o.data.copy()
                vs = o.data.vertices; ax = max(range(3), key=lambda i: max(v.co[i] for v in vs) - min(v.co[i] for v in vs))
                c = root.matrix_world.translation; Mi = o.matrix_world.inverted(); hub = Mi @ c
                d0 = [abs(v.co[ax] - hub[ax]) for v in vs]; dmin, dmax = min(d0), max(d0)
                wa = max((i for i in range(3) if i != ax), key=lambda i: max(v.co[i] for v in vs) - min(v.co[i] for v in vs))
                mid = (max(v.co[wa] for v in vs) + min(v.co[wa] for v in vs)) / 2
                for v, d in zip(vs, d0):
                    t = (d - dmin) / max(dmax - dmin, 1e-6); v.co[wa] = mid + (v.co[wa] - mid) * (1.0 - 0.30 * t)
                o.data.update()
                md = o.modifiers.new('v8 blade bevel', 'BEVEL'); md.width = 0.003; md.segments = 2; md.limit_method = 'ANGLE'
                o['v8_blade'] = 1
            except Exception as e: LOG('v8 fan: blade shaping skipped on %s (%r)' % (o.name, e))
            o['teak_value'] = 0.92
        mt = teak if n.startswith('blade') else _brass() if n.startswith(('motor', 'downrod', 'cap', 'finial')) else None
        if mt and o.type == 'MESH':
            for sl in o.material_slots: sl.link = 'OBJECT'; sl.material = mt
    blade_top = max((zmax(o) for n, o in kids.items() if n.startswith('blade')), default=0)
    em = [o.name for o in root.children_recursive if o.type == 'LIGHT']
    LOG('v8 fan: at (%.3f, %.3f), blade top %.3f, rafter soffit %.3f (clear %.3f), kit emitters left: %s'
        % (c.x, c.y, blade_top, beam_soffit + HDR_D - RAF_D, beam_soffit + HDR_D - RAF_D - blade_top, em or 'none'))
    return ob


def _diffuser_mat():
    def f(m):
        nt = m.node_tree; N = nt.nodes; L = nt.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = (0.86, 0.80, 0.70, 1); b.inputs['Roughness'].default_value = 0.6
        try: b.inputs['Subsurface Weight'].default_value = 0.0
        except Exception: pass
        bb = N.new('ShaderNodeBlackbody'); bb.inputs['Temperature'].default_value = TEMP; L.new(bb.outputs[0], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = 2.2
    return _mat('Pendant opal diffuser 2700K', f)


def _disc(name, c, r, coll, thick=0.003):
    """frosted / opal diffuser disc in a shade mouth: glows 2700 K, invisible to shadow rays so the lamp above still lights the room"""
    bm = bmesh.new(); _cyl(bm, Vector(c) - Vector((0, 0, thick / 2)), Vector(c) + Vector((0, 0, thick / 2)), r, 48, 0)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(_diffuser_mat())
    o = bpy.data.objects.new(name, me); coll.objects.link(o); _tag(o); o['v7_fitting'] = 1
    try: o.visible_shadow = False
    except Exception: pass
    return o


def _step(name, fn, *a, **kw):
    """run one build step; log and swallow any failure so the chain never breaks"""
    try: return fn(*a, **kw)
    except Exception as e:
        import traceback
        LOG('v8 beams: STEP FAILED %s: %r' % (name, e)); LOG(traceback.format_exc()); return None


def _teak_material():
    mat = bpy.data.materials.get('Beam teak aged')
    if mat is None:
        mat = bpy.data.materials.new('Beam teak aged'); mat.use_nodes = True; LOG('v8 teak: "Beam teak aged" missing, created (procedural grain)')
    _step('teak material', _tune_teak, mat)
    return mat


def _shade_mouth(cone):
    """(centre xy, mouth z, mouth inner radius) of a downward-open shade mesh"""
    M = cone.matrix_world; ps = [M @ v.co for v in cone.data.vertices]; z0 = min(p.z for p in ps)
    c = sum(ps, Vector()) / len(ps); rim = [p for p in ps if p.z < z0 + 0.004]
    r = min(max((Vector((p.x - c.x, p.y - c.y)).length for p in rim), default=0.05), 0.5)
    return Vector((c.x, c.y)), z0, r


def _dining_pendants(coll):
    """dining brass cones (v8 beams r2 #5): lamp + bulb raised 35 mm into each cone, an opal diffuser disc 4 mm inside the mouth (2700 K
    blackbody glow, shadow-invisible), the lamp itself 2700 K blackbody -> the mouth glows evenly, no point core"""
    done = []
    for root in [o for o in bpy.data.objects if o.parent is None and o.name.startswith('Dining – Pendant lamp')]:
        cone = bpy.data.objects.get(root.name + ' cone'); bulb = bpy.data.objects.get(root.name + ' bulb')
        if not cone or cone.type != 'MESH': continue
        cxy, z0, r = _shade_mouth(cone)
        lamps = [o for o in bpy.data.objects if o.type == 'LIGHT' and (o.matrix_world.translation.xy - cxy).length < 0.06
                 and z0 - 0.08 < o.matrix_world.translation.z < z0 + 0.2]
        if not root.get('v8_raised'):
            for o in lamps: o.matrix_world.translation.z += 0.035
            if bulb: bulb.matrix_world.translation.z += 0.035
            root['v8_raised'] = 1
        for o in lamps:
            _warm(o.data)
            try: o.data.shadow_soft_size = max(o.data.shadow_soft_size, 0.04)
            except Exception: pass
        if bulb: bulb.hide_render = True                                    # the disc is the visible light; no core
        _disc(root.name + ' diffuser', (cxy.x, cxy.y, z0 + 0.004), r * 0.96, coll)
        done.append((root.name, round(z0, 3), round(r, 3), [o.name for o in lamps]))
    LOG('v8 dining pendants: lamps raised 35 mm + opal diffusers:', done)
    return done


def _wet_pendant(wk_y, specs, coll):
    """wet-kitchen copper pendant (v8 beams r2 #4): on the rafter laid on its own line, 80 mm antique-brass block canopy on the rafter
    soffit (the round copper canopy hidden), lamp raised inside the shade above the opal diffuser (2700 K, no visible core)"""
    root = bpy.data.objects.get('Wet Kitchen – copper bell pendant')
    if not root or not wk_y: return None
    yr = min(wk_y, key=lambda y: abs(y - root.matrix_world.translation.y)); mw = root.matrix_world.copy(); mw.translation.y = yr; root.matrix_world = mw
    bpy.context.view_layer.update()
    sp = next((s_ for s_ in specs if s_['name'].startswith('Wet Kitchen – ceiling rafter') and abs(s_['a'].y - yr) < 1e-4), None)
    soff = (sp['top'] - sp['d']) if sp else None
    x, y = root.matrix_world.translation.x, yr
    can = bpy.data.objects.get(root.name + ' canopy')
    if can: can.hide_render = True; can.hide_viewport = True
    rod = bpy.data.objects.get(root.name + ' rod')
    if rod and soff is not None:
        if rod.data.users > 1: rod.data = rod.data.copy()
        M = rod.matrix_world; Mi = M.inverted(); zs = [(M @ v.co).z for v in rod.data.vertices]; zt = max(zs)
        for v in rod.data.vertices:
            w = M @ v.co
            if w.z > zt - 0.002: w.z = soff - 0.032; v.co = Mi @ w
        rod.data.update()
    blk = None
    if soff is not None:
        bm = bmesh.new(); _box(bm, Vector((x, y, soff - 0.015 - 0.0004)), Vector((0.08, 0.08, 0.03)), 0)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.002, segments=2, affect='EDGES', clamp_overlap=True)
        me = bpy.data.meshes.new('Wet Kitchen – pendant block canopy'); bm.to_mesh(me); bm.free(); me.materials.append(_brass())
        blk = bpy.data.objects.new(me.name, me); coll.objects.link(blk); _tag(blk); blk['v7_fitting'] = 1; blk['v7_mount'] = sp['name']
    sh = bpy.data.objects.get(root.name + ' shade'); df = bpy.data.objects.get(root.name + ' opal diffuser'); lt = bpy.data.objects.get(root.name + ' lamp')
    if sh and sh.type == 'MESH':
        cxy, z0, r = _shade_mouth(sh)
        if lt:
            lt.matrix_world.translation.z = z0 + 0.07; _warm(lt.data)
            try: lt.data.shadow_soft_size = max(lt.data.shadow_soft_size, 0.04)
            except Exception: pass
        if df and df.type == 'MESH':
            for sl in df.material_slots: sl.link = 'OBJECT'; sl.material = _diffuser_mat()
            try: df.visible_shadow = False
            except Exception: pass
        else: _disc(root.name + ' diffuser v8', (cxy.x, cxy.y, z0 + 0.004), r * 0.96, coll)
    LOG('v8 wet pendant: on rafter y %.3f (soffit %s), block canopy %s, lamp z %s' % (yr, soff and round(soff, 3), blk and blk.name, lt and round(lt.matrix_world.translation.z, 3)))
    return blk


def apply(log=print):
    """build / rebuild the beam ceiling; every step guarded (logged, never raises into the chain); idempotent (all objects it makes are
    tagged and deleted first; one-off moves are flagged)"""
    global LOG; LOG = log
    try:
        return _apply()
    except Exception as e:
        import traceback
        LOG('v8 beams: apply FAILED, chain continues: %r' % e); LOG(traceback.format_exc()); return {'error': repr(e)}


def _apply():
    sc = bpy.context.scene
    mat = _teak_material()
    # ---------------------------------------------------------------- removals
    gone = []
    for o in list(bpy.data.objects):
        n = o.name
        if o.get(TAG) or o.get('v7_dining_ceiling') or (o.type == 'MESH' and n.startswith(OLD_PREFIX)) or n in FIXTURES \
                or n.startswith(TRACKS):
            _remove(o, gone)
    LOG('v7 beam ceiling: removed %d objects:' % len(gone), gone)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    ceil = _ceiling_z(sc, dg); TOP = round(ceil + 0.004, 4)
    zq = TOP - 0.09
    LOG('v7 beam ceiling: ceiling underside max z %.3f -> beam tops %.3f' % (ceil, TOP))
    arch = bpy.data.objects.get('Kitchen arch wall') is not None

    # ---------------------------------------------------------------- wall faces
    x_w = _face(sc, dg, [(-2.0, y, zq) for y in (-5.0, -4.0, -3.0, -1.5, -0.6, 0.3, 1.5, 2.5, 3.5, 3.85)], (-1, 0, 0), -3.6, -3.35, min) or -3.469
    y_s = _face(sc, dg, [(x, -3.0, zq) for x in (-3.3, -2.6, -1.22, 0.3, 0.92)], (0, -1, 0), -5.45, -5.25, min) or -5.363
    y_s_main = _face(sc, dg, [(MAIN_X + dx, -3.0, zq) for dx in (-0.08, 0, 0.08)], (0, -1, 0), -5.45, -5.25, max) or y_s
    x_e = _face(sc, dg, [(3.0, y, zq) for y in (-0.3, 0.5, 1.5, 2.5, 3.0, 3.5, 3.85)], (1, 0, 0), 4.4, 4.6, max) or 4.491
    y_deck = _face(sc, dg, [(x, 1.0, zq) for x in (1.2, 2.0, LIV_X, 3.5, 4.3)], (0, -1, 0), -0.6, -0.4, min) or -0.493
    x_fam = _face(sc, dg, [(0.0, y, zq) for y in (-5.0, -3.0, -1.0, -0.6)], (1, 0, 0), 0.95, 1.1, min) or GIRDER_XO
    LOG('v7 beam ceiling: faces west %.3f south %.3f (brick %.3f) living-east %.3f deck %.3f family-east %.3f; kitchen arch %s'
        % (x_w, y_s, y_s_main, x_e, y_deck, x_fam, 'present' if arch else 'absent'))
    gx_o = x_fam; gx_i = gx_o - HDR_W; gx_c = gx_o - HDR_W / 2
    yn_c = NORTH_FACE - HDR_W / 2; yn_in = NORTH_FACE - HDR_W
    xw_in = x_w + PLT_W; xe_in = x_e - PLT_W
    EMB = 0.010                                                     # main members run 10 mm into the wall (end hidden, no seam)

    coll = {r: _coll(r) for r in ROOMS}
    specs = []; objs = []
    def add(room, *a):
        o, s = _beam(*a, mat=mat, coll=coll[room]); objs.append(o); specs.append(s)
        return s
    add('Dining', 'Dining – ceiling header north', (x_w - EMB, yn_c), (x_e + EMB, yn_c), HDR_W, HDR_D, TOP)
    add('Dining', 'Dining – ceiling plate west', (x_w + PLT_W / 2, y_s), (x_w + PLT_W / 2, yn_in), PLT_W, PLT_D, TOP)
    add('Dining', 'Dining – ceiling girder east', (gx_c, y_s - EMB), (gx_c, yn_in), HDR_W, HDR_D, TOP)
    add('Dining', 'Dining – ceiling main beam', (MAIN_X, y_s_main - EMB), (MAIN_X, yn_in), HDR_W, HDR_D, TOP)
    add('Living', 'Living – ceiling main beam', (LIV_X, y_deck - EMB), (LIV_X, yn_in), HDR_W, HDR_D, TOP)
    add('Living', 'Living – ceiling plate east', (x_e - PLT_W / 2, y_deck), (x_e - PLT_W / 2, yn_in), PLT_W, PLT_D, TOP)
    bay = ((yn_in - y_s) - N_RAF * RAF_W) / (N_RAF + 1)
    raf_y = [y_s + bay * (k + 1) + RAF_W * (k + 0.5) for k in range(N_RAF)]
    for k, y in enumerate(raf_y):
        living = y - RAF_W / 2 > y_deck + 0.05
        room = 'Family Lounge' if y < ROOMS['Dining'][1] else 'Dining'
        add(room, '%s – ceiling rafter %02d' % (room, k + 1), (xw_in, y), (xe_in if living else gx_i, y), RAF_W, RAF_D, TOP)
    LOG('v7 beam ceiling: %d rafters, clear bay %.3f, c/c %.3f, y = %s' % (N_RAF, bay, bay + RAF_W, [round(y, 3) for y in raf_y]))
    cc = bay + RAF_W
    # ---- teak bearing blocks (corbels) under the main-member ends that land on a wall: 200 along x 180 across x 120 high, bevelled
    def bearing(room, nm, c_xy, along):
        sx, sy = (0.20, 0.18) if along == 'x' else (0.18, 0.20)
        _block(nm, Vector((c_xy[0], c_xy[1], TOP - HDR_D - 0.06)), Vector((sx, sy, 0.12)), mat, coll[room])
    def bearings():
        bearing('Dining', 'Dining – ceiling header north bearing W', (x_w + 0.10, yn_c), 'x')
        bearing('Living', 'Living – ceiling header north bearing E', (x_e - 0.10, yn_c), 'x')
        bearing('Family Lounge', 'Family Lounge – ceiling main beam bearing S', (MAIN_X, y_s_main + 0.10), 'y')
    _step('bearing blocks', bearings)

    # ---- kitchen (v8 beams r2 #3): plate on the arch wall, west / east wall plates, rafters at 600 mm c/c with the first one 350 mm clear
    #      north of the arch plate (so 3-4 rafters read through the arch from the family / dining cameras); the island pendants pick the
    #      rafter on their line (v7_main_kitchen hangs them from the rafter in 5.10..5.60)
    K_PITCH, K_FIRST = 0.60, 0.50
    def joinery_hit(p, d):
        p = Vector(p); d = Vector(d); t = 0.0
        while t < 6:
            h, loc, n, i, o, m = sc.ray_cast(dg, p + d * t, d, distance=6 - t)
            if not h: return None
            if o.name in JOINERY: return loc
            if _is_struct(o): return None
            t = (loc - p).dot(d) + 1e-4
        return None
    pl = sorted([o for o in bpy.data.objects if o.type == 'LIGHT' and o.name.startswith('Kitchen v7 – pendant light')], key=lambda o: o.name)
    kx_w = _face(sc, dg, [(-1.5, y, zq) for y in (5.9, 6.2, 6.7, 7.0)], (-1, 0, 0), -3.6, -3.35, min) or -3.469
    kx_e = _face(sc, dg, [(-1.5, y, zq) for y in (4.5, 5.4, 6.1, 6.7)], (1, 0, 0), 0.7, 0.85, max) or 0.781
    ky_n = _face(sc, dg, [(x, 5.6, zq) for x in (-3.0, -1.2, 0.5)], (0, 1, 0), 7.5, 7.75, min) or 7.627
    ky_s = (ARCH_YK if arch else NORTH_FACE + 0.18)
    kys_in = ky_s + PLT_W
    zs = [TOP - PLT_D + 0.004, TOP - 0.09, TOP - 0.02]
    tb = [joinery_hit((-1.5, y, z), (-1, 0, 0)) for y in (4.35, 4.8, 5.2, 5.6) for z in zs]; tb = [h for h in tb if h]
    tb_x = max(h.x for h in tb) if tb else None
    tbn = [joinery_hit((x, 6.6, z), (0, -1, 0)) for x in (-3.3, -3.0) for z in zs] if tb else []
    tb_yn = max((h.y for h in tbn if h), default=None)
    if tb_x is None or tb_yn is None: tb_x = tb_yn = None
    def n_clear(y):                                                 # rafter clear of ceiling-high joinery on the north wall
        hs = [joinery_hit((x, y - 0.3, TOP - RAF_D + 0.01), (0, 1, 0)) for x in (-2.8, -1.5, -0.5, 0.4)]
        lim = min([h.y for h in hs if h] + [ky_n - 0.62])          # v8 r5: clear of the north-wall sage wall cabinets (front ~7.03)
        return y + RAF_W / 2 < lim - 0.03
    k_y = []; y = kys_in + K_FIRST + RAF_W / 2
    while n_clear(y): k_y.append(round(y, 4)); y += K_PITCH
    isl_y = (sum(o.matrix_world.translation.y for o in pl) / len(pl)) if pl else None
    def plate_end_n(x):                                             # north end of a N-S plate: wall, or the face of ceiling-high joinery
        hs = [joinery_hit((x, 6.0, z), (0, 1, 0)) for z in zs]; hs = [h.y for h in hs if h]
        return min(hs) - 0.002 if hs else ky_n
    # ---- v8 r3: the west tall bank (v7_main_kitchen, built after this module) stands floor-to-ceiling: a 100 x 150 teak plate runs on
    #      its front face line (top = rafter soffit, underside 2.623 for a 2.773 soffit) from the arch plate to a 100 x 150 trimmer laid
    #      under the first rafter north of the bank; the rafters south of it bear on the front plate, the trimmer's rafter runs to the
    #      wall over the trimmer; the bank's crown scribes to these undersides (helper Y). Bank extents from v7_main_kitchen's constants.
    bank = None
    try:
        import importlib; MKm = importlib.import_module('v7_main_kitchen')
        bank = (MKm.WX0, MKm.TALL_Y0, MKm.TALL_Y1, MKm.TALL_D + MKm.DT)
    except Exception as e:
        LOG('v8 kitchen: v7_main_kitchen constants unavailable (%r), default tall bank' % (e,)); bank = (-3.469, 4.22, 5.72, 0.66)
    KP_W, KP_D = 0.10, 0.15; kp_top = TOP - RAF_D
    kb = None
    if bank:
        fx_e = bank[0] + bank[3] + 0.052                                 # plate east face = the bank's crown face line (-2.757)
        fx_w = fx_e - KP_W
        yt = next((y for y in k_y if y - RAF_W / 2 > bank[2] + 0.04), None)
        if yt is not None:
            kb = dict(x_w=fx_w, x_e=fx_e, y_t=yt)
            add('Kitchen', 'Kitchen – ceiling plate tall bank', ((fx_w + fx_e) / 2, kys_in), ((fx_w + fx_e) / 2, yt + RAF_W / 2), KP_W, KP_D, kp_top)
            add('Kitchen', 'Kitchen – ceiling trimmer tall bank', (kx_w, yt), (fx_w, yt), RAF_W, KP_D, kp_top)
    add('Kitchen', 'Kitchen – ceiling plate arch', (kx_w, ky_s + PLT_W / 2), (kx_e, ky_s + PLT_W / 2), PLT_W, PLT_D, TOP)
    yw0 = (kb['y_t'] + RAF_W / 2 + 0.001) if kb else kys_in
    add('Kitchen', 'Kitchen – ceiling plate west', (kx_w + PLT_W / 2, yw0), (kx_w + PLT_W / 2, plate_end_n(kx_w + PLT_W / 2)), PLT_W, PLT_D, TOP)
    add('Kitchen', 'Kitchen – ceiling plate east', (kx_e - PLT_W / 2, kys_in), (kx_e - PLT_W / 2, plate_end_n(kx_e - PLT_W / 2)), PLT_W, PLT_D, TOP)
    for k, y in enumerate(k_y):
        if kb and y < kb['y_t'] - 1e-4: x0 = kb['x_w']                  # bears on the bank plate (full width)
        elif kb and abs(y - kb['y_t']) < 1e-4: x0 = kx_w                # over the trimmer to the wall
        else: x0 = kx_w + PLT_W
        add('Kitchen', 'Kitchen – ceiling rafter %02d' % (k + 1), (x0, y), (kx_e - PLT_W, y), RAF_W, RAF_D, TOP)
    if kb:
        LOG('v8 kitchen TALL-BANK PLATES (for the joinery crown): front plate x %.3f..%.3f y %.3f..%.3f, trimmer x %.3f..%.3f y %.3f..%.3f, '
            'both underside z %.3f (top %.3f); arch plate y %.3f..%.3f underside z %.3f'
            % (kb['x_w'], kb['x_e'], kys_in, kb['y_t'] + RAF_W / 2, kx_w, kb['x_w'], kb['y_t'] - RAF_W / 2, kb['y_t'] + RAF_W / 2, kp_top - KP_D, kp_top,
               ky_s, kys_in, TOP - PLT_D))
    LOG('v7 beam ceiling: kitchen rafters y = %s (c/c %.3f, first %.3f clear of the arch plate %.3f..%.3f), island pendants %s, tall bank %s / %s'
        % (k_y, K_PITCH, K_FIRST, ky_s, kys_in, isl_y and round(isl_y, 3), bank and round(bank[0] + bank[3], 3), bank and bank[2]))
    # ---- wet kitchen (v8 beams r2 #4): 100 x 150 teak wall plates on the west / east walls between the ceiling-high south units and
    #      the pantry, top at rafter-soffit height; rafters bear on them and run to the wall face; one rafter on the copper pendant's
    #      line, the others at 600 mm c/c within the band
    wk_y = []
    WP_W, WP_D = 0.10, 0.15
    def wet():
        ws = [joinery_hit((-5.0, 6.1, z), (0, -1, 0)) for z in zs]; wn = [joinery_hit((-5.0, 6.1, z), (0, 1, 0)) for z in zs]
        ws = max((h.y for h in ws if h), default=ROOMS['Wet Kitchen'][1]); wn = min((h.y for h in wn if h), default=ROOMS['Wet Kitchen'][3])
        wp = bpy.data.objects.get('Wet Kitchen – copper bell pendant')
        if wp is not None and 'v8_y0' not in wp: wp['v8_y0'] = wp.matrix_world.translation.y
        yp = wp['v8_y0'] if wp is not None else (ws + wn) / 2
        ok = lambda y: y - RAF_W / 2 > ws + 0.08 and y + RAF_W / 2 < wn - 0.08
        band = sorted(y for y in (yp + K_PITCH * j for j in range(-3, 4)) if ok(y))
        if not band: LOG('v8 wet: no rafter band (%.3f..%.3f)' % (ws, wn)); return
        yc = sum(band) / len(band)
        wx_w = _face(sc, dg, [(-5.0, yc + dy, zq) for dy in (-0.2, 0, 0.2)], (-1, 0, 0), -6.4, -6.2, max)
        wx_e = _face(sc, dg, [(-5.0, yc + dy, zq) for dy in (-0.2, 0, 0.2)], (1, 0, 0), -3.85, -3.7, min)
        if wx_w is None or wx_e is None: LOG('v8 wet: wall faces not found'); return
        ptop = TOP - RAF_D
        for nm, xc in (('west', wx_w + WP_W / 2), ('east', wx_e - WP_W / 2)):
            zz = (ptop - WP_D + 0.01, ptop - WP_D / 2, ptop - 0.01)          # plate ends butt the joinery / wall at the plate's own height
            hs_ = [joinery_hit((xc, (ws + wn) / 2, z), (0, -1, 0)) for z in zz]; hn_ = [joinery_hit((xc, (ws + wn) / 2, z), (0, 1, 0)) for z in zz]
            y0 = max([h.y for h in hs_ if h] or [ws]) + 0.0008; y1 = min([h.y for h in hn_ if h] or [wn]) - 0.0008
            add('Wet Kitchen', 'Wet Kitchen – ceiling plate %s' % nm, (xc, y0), (xc, y1), WP_W, WP_D, ptop)
        for y in band:
            add('Wet Kitchen', 'Wet Kitchen – ceiling rafter %02d' % (len(wk_y) + 1), (wx_w, y), (wx_e, y), RAF_W, RAF_D, TOP); wk_y.append(y)
        LOG('v8 wet kitchen: plates 100x150 top %.3f, y %.3f..%.3f; rafters y = %s (pendant line %.3f), wall faces x %.3f / %.3f'
            % (ptop, ws, wn, [round(y, 3) for y in wk_y], yp, wx_w, wx_e))
    _step('wet kitchen beams', wet)
    # living: teak packer between the north header and the living north wall where that wall steps back (no gap behind the header)
    def packer():
        px = []
        for k in range(int((x_e - 1.1) / 0.05)):
            x = 1.1 + 0.05 * k + 0.025; r = _ray_struct(sc, dg, (x, 3.5, zq), (0, 1, 0), 1.0)
            px.append((x, 3.5 + r[0] if r else None))
        run = []
        for x, y in reversed(px):
            if y is None or not (NORTH_FACE + 0.01 < y < NORTH_FACE + 0.2): break
            run.append((x, y))
        if run:
            x0 = min(x for x, y in run) - 0.025; yw = min(y for x, y in run) - 0.001
            o, _s = _beam('Living – ceiling header packer', (x0, (NORTH_FACE + yw) / 2), (x_e, (NORTH_FACE + yw) / 2), yw - NORTH_FACE, HDR_D - 0.002, TOP - 0.001, mat, coll['Living'])
            o['v7_packer'] = 1; objs.append(o)
            LOG('v7 beam ceiling: living header packer x %.3f..%.3f, y %.3f..%.3f' % (x0, x_e, NORTH_FACE, yw))
    _step('living packer', packer)

    # ---------------------------------------------------------------- pendants hang from the beam / rafter undersides
    bpy.context.view_layer.update(); pend = []
    def rehang():
        for cn in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith(' canopy') and not o.get(TAG)]:
            bb = [cn.matrix_world @ Vector(c) for c in cn.bound_box]; ctop = max(p.z for p in bb)
            c = sum(bb, Vector()) / 8
            if ctop < TOP - 0.06 or 'fan' in cn.name.lower(): continue
            sp = None
            for s_ in specs:
                ax = (s_['b'] - s_['a']).normalized(); v = Vector((c.x, c.y, 0)) - (s_['a'] + s_['b']) / 2
                if abs(v.dot(ax)) < (s_['b'] - s_['a']).length / 2 and abs(v.dot(Vector((-ax.y, ax.x, 0)))) < s_['w'] / 2 - 0.005:
                    if sp is None or s_['d'] > sp['d']: sp = s_
            if not sp: continue
            soff = sp['top'] - sp['d']; dz = soff - 0.001 - ctop
            mw = cn.matrix_world.copy(); mw.translation.z += dz; cn.matrix_world = mw
            base = cn.name[:-len(' canopy')]
            for sfx in (' rod', ' cord', ' downrod'):
                rd = bpy.data.objects.get(base + sfx)
                if not rd or rd.type != 'MESH': continue
                if rd.data.users > 1: rd.data = rd.data.copy()
                M = rd.matrix_world; Mi = M.inverted()
                for v in rd.data.vertices:
                    w = M @ v.co
                    if w.z > ctop - 0.03: w.z = soff - 0.005; v.co = Mi @ w
                rd.data.update()
            pend.append((base, sp['name'], round(soff, 3)))
    # the wet pendant moves onto its rafter first so the generic re-hang finds the rafter above its canopy
    wp = bpy.data.objects.get('Wet Kitchen – copper bell pendant')
    if wp is not None and wk_y:
        yr = min(wk_y, key=lambda y: abs(y - wp.matrix_world.translation.y)); mw = wp.matrix_world.copy(); mw.translation.y = yr
        mw.translation.x = WET_PX; wp.matrix_world = mw                # its canopy then shows on the rafter in the wet-kitchen view
        bpy.context.view_layer.update()
    _step('re-hang pendants', rehang)
    _step('wet pendant', _wet_pendant, wk_y, specs, coll['Wet Kitchen'])
    _step('dining pendants', _dining_pendants, coll['Dining'])
    # kitchen island pendants (only when the kitchen fitout ran first): ~80 mm antique-brass block canopy on the island rafter's soffit
    blocks = []
    def island_blocks():
        for lt in pl:
            x, y = lt.matrix_world.translation.x, lt.matrix_world.translation.y
            sp = next((s_ for s_ in specs if 'Kitchen – ceiling rafter' in s_['name'] and abs(s_['a'].y - y) < RAF_W / 2 - 0.01), None)
            if not sp: LOG('v8 kitchen: pendant %s not under a rafter (y %.3f)' % (lt.name, y)); continue
            soff = sp['top'] - sp['d']; ctop = None
            for dx, dy in ((0, 0), (0.012, 0), (-0.012, 0), (0, 0.012), (0, -0.012)):
                p0 = Vector((x + dx, y + dy, lt.matrix_world.translation.z + 0.3)); t = 0.0
                while t < soff - p0.z:
                    h, loc, n, i, o, m = sc.ray_cast(dg, p0 + Vector((0, 0, t)), Vector((0, 0, 1)), distance=soff - p0.z - t)
                    if not h: break
                    if not o.get(TAG): ctop = max(ctop or 0, loc.z)
                    t = loc.z - p0.z + 1e-4
            z0 = (ctop + 0.0008) if ctop and ctop < soff - 0.006 else soff - 0.025
            bm = bmesh.new(); _box(bm, Vector((x, y, (z0 + soff - 0.0008) / 2)), Vector((0.08, 0.08, soff - 0.0008 - z0)), 0)
            bmesh.ops.bevel(bm, geom=[e for e in bm.edges], offset=0.002, segments=2, affect='EDGES', clamp_overlap=True)
            nm = 'Kitchen – pendant block canopy %d' % (len(blocks) + 1)
            me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free(); me.materials.append(_brass())
            ob = bpy.data.objects.new(nm, me); coll['Kitchen'].objects.link(ob); _tag(ob); ob['v7_fitting'] = 1; ob['v7_mount'] = sp['name']
            blocks.append((nm, round(x, 3), round(y, 3), round(z0, 3), round(soff, 3)))
    _step('island pendant blocks', island_blocks)
    LOG('v7 beam ceiling: pendants re-hung:', pend, 'island pendant block canopies:', blocks)
    _step('family fan', _family_fan, MAIN_X, raf_y, TOP - HDR_D, coll['Family Lounge'], mat)
    for nm in ('Living – Ceiling pendant canopy', 'Living – Ceiling pendant cord'):
        o = bpy.data.objects.get(nm)
        if o and o.type == 'MESH':
            for sl in o.material_slots: sl.link = 'OBJECT'; sl.material = _brass()

    # ---------------------------------------------------------------- beam-mounted lighting (2700 K)
    fits = []
    def side(room, label, x, y, sgn, aim, energy, deg, blend=0.35):
        n = Vector((sgn, 0, 0)); m = Vector((x + sgn * HDR_W / 2, y, TOP - HDR_D * 0.42))
        f = _fitting('%s – %s' % (room, label), m, n, aim, energy, deg, coll[room], 'side'); f[1].data.spot_blend = blend; fits.append(f)
        # up/down cylinder: a soft 2700 K up-component washes the ceiling bay and the beam / rafter sides (no beam reads black)
        ud = bpy.data.lights.new(f[0].name + ' up', 'SPOT'); ud.energy = UP_W; ud.use_temperature = True; ud.temperature = TEMP; ud.color = (1, 1, 1)
        ud.spot_size = math.radians(160); ud.spot_blend = 1.0; ud.shadow_soft_size = 0.15
        uo = _tag(bpy.data.objects.new(ud.name, ud)); coll[room].objects.link(uo)
        uo.location = m + n * 0.07 + Vector((0, 0, 0.03)); uo.rotation_euler = Vector((0, 0, 1)).to_track_quat('-Z', 'Y').to_euler()
        return f
    def down(sgn, tilt=12): return Vector((sgn * math.sin(math.radians(tilt)), 0, -math.cos(math.radians(tilt))))
    def toward(x, y, sgn, tgt):                                     # aim from the lamp position on that beam face to a target point
        return Vector(tgt) - Vector((x + sgn * (HDR_W / 2 + 0.062), y, TOP - HDR_D * 0.42))
    bays = sorted(raf_y); mids = [(bays[i] + bays[i + 1]) / 2 for i in range(len(bays) - 1)]
    def bay_mid(y): return min(mids, key=lambda m: abs(m - y))
    def lights():
        # dining main beam: E face downlights over the table ends, W face spots on every second bay aimed at the sideboard wall
        for lab, y in (('S', bay_mid(0.17)), ('N', bay_mid(2.79))):
            side('Dining', 'beam downlight %s E' % lab, MAIN_X, y, 1, down(1), 35, 40)
        # v8 r3 scallops: adjustable heads on every second rafter, 0.85 m off the wall, aimed 32 deg below horizontal at the wall,
        # 36 deg cone, blend 0.3 -> a soft scallop on the wall above each piece (sideboard wall west, brick gallery east)
        def wall_spot(room, nm, x, y, sgn, energy):
            m = Vector((x, y, TOP - RAF_D)); aim = Vector((sgn, 0, -math.tan(math.radians(32))))
            f = _fitting(nm, m, (0, 0, -1), aim, energy, 36, coll[room], 'under'); f[1].data.spot_blend = 0.3; fits.append(f)
        con = bpy.data.objects.get('Dining – Console #41'); cy = con.matrix_world.translation.y if con else 1.31
        dr = sorted([y for y in raf_y if ROOMS['Dining'][1] < y < yn_in], key=lambda y: abs(y - cy))[:3]
        for k, y in enumerate(sorted(dr)[0::2]): wall_spot('Dining', 'Dining – sideboard wall spot %d' % k, x_w + 0.85, y, -1, 170)
        # family: N + S downlight pairs (the fan has no light kit any more)
        for lab, y in (('N', bay_mid(-1.15)), ('S', bay_mid(-4.4))):
            for sgn, sd in ((-1, 'W'), (1, 'E')): side('Family Lounge', 'beam downlight %s %s' % (lab, sd), MAIN_X, y, sgn, down(sgn), 35, 40)
        # living beam: W face downlights; E face spots on every second bay aimed at the brick gallery frames (34 deg, soft scallops)
        for lab, y in (('S', bay_mid(0.17)), ('N', bay_mid(2.79))):
            side('Living', 'beam downlight %s W' % lab, LIV_X, y, -1, down(-1), 35, 40)
        lr = [y for y in raf_y if y - RAF_W / 2 > y_deck + 0.05]
        for k, y in enumerate(lr[0::2]): wall_spot('Living', 'Living – gallery wall spot %d' % k, x_e - 0.85, y, 1, 170)
        # family lounge TV / brick wall (south): 4 adjustable spots under the rafter nearest the wall
        yr = min(raf_y, key=lambda y: abs(y + 4.19))
        for k, x in enumerate((-2.735, -1.996, -1.25, -0.51)):
            if abs(x - MAIN_X) < HDR_W / 2 + 0.05: x = MAIN_X + (HDR_W / 2 + 0.06) * (1 if x > MAIN_X else -1)
            m = Vector((x, yr, TOP - RAF_D)); tgt = Vector((x * 0.9 + MAIN_X * 0.1, y_s_main + 0.02, 1.55))
            fits.append(_fitting('Family Lounge – TV wall spot %d' % k, m, (0, 0, -1), tgt - (m + Vector((0, 0, -0.075))), 110, 30, coll['Family Lounge'], 'under'))
        # kitchen (replaced by v7_main_kitchen's own beam spots when that runs after this module)
        if k_y:
            yn = k_y[-1]; ys = k_y[0]
            xd = (kb['x_w'] + 0.75) if kb else -2.55
            for k, (x, y, tgt) in enumerate(((-2.35, yn, (-2.35, 7.3, 0.9)), (-1.25, yn, (-1.25, 7.3, 0.9)), (0.25, yn, (0.55, 6.9, 0.9)),
                                             (xd, ys, (xd - 0.75, 4.95, 1.4)))):
                m = Vector((x, y, TOP - RAF_D))
                fits.append(_fitting('Kitchen – beam spot %d' % k, m, (0, 0, -1), Vector(tgt) - (m + Vector((0, 0, -0.075))), 45, 36, coll['Kitchen'], 'under'))
        # v8 r5b: soft 2700 K up-wash, aimed at the rafter sides (no hard ovals on the plaster)
        def upwash(room, nm, loc, aim, energy, deg, blend):
            ud = bpy.data.lights.new(nm, 'SPOT'); ud.energy = energy; ud.use_temperature = True; ud.temperature = TEMP; ud.color = (1, 1, 1)
            ud.spot_size = math.radians(deg); ud.spot_blend = blend; ud.shadow_soft_size = 0.25
            uo = _tag(bpy.data.objects.new(nm, ud)); coll[room].objects.link(uo); uo.location = loc
            uo.rotation_euler = Vector(aim).normalized().to_track_quat('-Z', 'Y').to_euler()
        for k, y in enumerate(k_y[:-1]):                            # kitchen bays: one lamp per bay side, tilted toward that rafter
            for j, x in enumerate((-1.9, -0.6)):
                sgn = -1 if j == 0 else 1
                upwash('Kitchen', 'Kitchen – rafter up-wash %d%d' % (k, j), (x, y + K_PITCH / 2, TOP - RAF_D - 0.03), (0, sgn * 0.55, 1), 9.0, 95, 0.65)
        # dining bays nearest the kitchen arch + the main beam (girder) there: warm the members seen through the arch
        dn = sorted(raf_y)[-3:] + [yn_in + RAF_W / 2]
        for k in range(len(dn) - 1):
            ym = (dn[k] + dn[k + 1]) / 2
            for j, x in enumerate((-2.45, 0.05)):
                upwash('Dining', 'Dining – arch bay up-wash %d%d' % (k, j), (x, ym, TOP - RAF_D - 0.05), (0, (-1) ** j * 0.4, 1), 60.0, 55, 0.6)
            for sgn in (-1, 1):                                     # girder sides, from below its soffit
                upwash('Dining', 'Dining – girder up-wash %d%s' % (k, 'W' if sgn < 0 else 'E'), (MAIN_X + sgn * 0.30, ym, TOP - HDR_D - 0.12),
                       (-sgn * 0.6, 0, 1), 24.0, 55, 0.6)
        if wk_y:                                                    # wet kitchen: beam spots on the rafter nearest the worktop
            y = min(wk_y)
            for k, (x, tgt) in enumerate(((-5.95, (-5.99, 5.12, 0.91)), (-4.15, (-4.1, 5.12, 0.95)))):
                m = Vector((x, y, TOP - RAF_D))
                fits.append(_fitting('Wet Kitchen – beam spot %d' % k, m, (0, 0, -1), Vector(tgt) - (m + Vector((0, 0, -0.075))), 35, 36, coll['Wet Kitchen'], 'under'))
    _step('beam lights', lights)
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.name in ('Living – Light',): _warm(o.data)
    LOG('v7 beam ceiling: %d beam-mounted fittings (2700 K):' % len(fits), [f[0].name for f in fits])

    bpy.context.view_layer.update()
    rep = _step('check', check, specs) or {}
    rep.update(removed=gone, arch=arch, top=TOP, rafters_y=raf_y, kitchen_rafters_y=k_y, wet_rafters_y=wk_y, pendants=pend,
               objects=[o.name for o in objs], fittings=[f[0].name for f in fits],
               soffits=dict(ceiling=ceil, beam_top=TOP, main_beam=TOP - HDR_D, plate=TOP - PLT_D, rafter=TOP - RAF_D))
    LOG('v7 beam ceiling: ceiling %.3f; soffits: header/girder/main beams %.3f, plates %.3f, rafters %.3f' % (ceil, TOP - HDR_D, TOP - PLT_D, TOP - RAF_D))
    return rep


# ------------------------------------------------------------------------------------------------ verification
def _bvh(o, dg):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world
    verts = [mw @ v.co for v in me.vertices]; polys = [tuple(p.vertices) for p in me.polygons]
    oe.to_mesh_clear(); return BVHTree.FromPolygons(verts, polys) if polys else None


def check(specs=None):
    """(1) every beam end within 2 cm of a wall face or another member (3x3 sample points per end face);
       (2) clash test of the new beams + fittings against every other mesh in the zone (walls/ceilings = intended contact; a fitting may
           touch the beam it is mounted on); (3) clearance under the north header to the kitchen-arch soffit and under the west plate to
           the passage-arch soffit"""
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    beams = [o for o in bpy.data.objects if o.get('v7_dining_ceiling')]
    fits = [o for o in bpy.data.objects if o.get('v7_fitting')]
    if specs is None:
        specs = []
        for o in beams:
            if o.get('v7_packer') or o.get('v8_block'): continue
            d = o.dimensions; ax = o.matrix_world.to_3x3() @ Vector((1, 0, 0)); c = o.matrix_world.translation
            specs.append(dict(name=o.name, a=Vector((*(c - ax * d.x / 2).xy, 0)), b=Vector((*(c + ax * d.x / 2).xy, 0)), w=d.y, d=d.z, top=c.z + d.z / 2))
    names = {o.name for o in beams}
    wtrees = [(o.name, _bvh(o, dg)) for o in bpy.data.objects if o.type == 'MESH' and (_is_struct(o) or o.name in JOINERY)]
    boxes = []
    for s in specs:
        ax = (s['b'] - s['a']).normalized()
        boxes.append((s['name'], (s['a'] + s['b']) / 2, ax, Vector((-ax.y, ax.x, 0)), (s['b'] - s['a']).length, s['w'], s['top'] - s['d'] / 2, s['d']))
    def in_box(p, bx, eps=0.001):
        nm, c, ax, lat, L, w, zc, d = bx; v = Vector((p.x - c.x, p.y - c.y, 0))
        return abs(v.dot(ax)) <= L / 2 + eps and abs(v.dot(lat)) <= w / 2 + eps and abs(p.z - zc) <= d / 2 + eps
    ends = []; ok_all = True
    for s in specs:
        ax = (s['b'] - s['a']).normalized(); lat = Vector((-ax.y, ax.x, 0))
        for tag, P, dirv in (('a', s['a'], -ax), ('b', s['b'], ax)):
            hit_n = 0; tot = 0; what = set(); best = 9
            for u in (-0.35, 0, 0.35):
                for v in (-0.3, 0, 0.3):
                    tot += 1; found = None
                    q = Vector((P.x, P.y, s['top'] - s['d'] / 2 + v * s['d'])) + lat * (u * s['w'])
                    for gap in (0.002, 0.005, 0.01, 0.015, 0.02):
                        bx = next((b for b in boxes if b[0] != s['name'] and in_box(q + dirv * gap, b)), None)
                        if bx: found = (bx[0], max(gap - 0.002, 0)); break
                    if not found:
                        for wn, t in wtrees:
                            if not t: continue
                            co, n, i, dist = t.find_nearest(q, 0.03)
                            if co is None: continue
                            dv = co - q; along = dv.dot(dirv); lat_d = (dv - dirv * along).length
                            if -0.03 <= along <= 0.02 and lat_d <= (0.012 if wn in JOINERY else 0.003): found = (wn, max(along, 0)); break
                    if found: hit_n += 1; what.add(found[0]); best = min(best, found[1])
            if hit_n == 0:                                          # bearing: the end sits on (or carries) a member directly below / above it
                for dz in (-(s['d'] / 2 + 0.004), (s['d'] / 2 + 0.004)):
                    q = Vector((P.x, P.y, s['top'] - s['d'] / 2 + dz)) - dirv * 0.03
                    bx = next((b for b in boxes if b[0] != s['name'] and in_box(q, b, 0.002)), None)
                    if bx: hit_n = 1; what.add(bx[0] + (' (bearing)' if dz < 0 else ' (carried)')); best = 0; break
            ok = hit_n > 0; ok_all &= ok
            ends.append(dict(beam=s['name'], end=tag, xy=(round(P.x, 3), round(P.y, 3)), contact='%d/%d' % (hit_n, tot),
                             gap_cm=round(best * 100, 1) if ok else None, on=sorted(what), ok=ok))
    # clash test
    lo_z, hi_z = 2.2, 3.2
    mine = {o.name: _bvh(o, dg) for o in beams + fits}
    clashes = []
    fitn = {o.name for o in fits}
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name in mine or _is_struct(o) or o.name.startswith('Ceiling') or o.hide_render: continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        lo = Vector([min(p[i] for p in bb) for i in range(3)]); hi = Vector([max(p[i] for p in bb) for i in range(3)])
        if hi.x < ZONE[0] or lo.x > ZONE[2] or hi.y < ZONE[1] or lo.y > ZONE[3] or hi.z < lo_z or lo.z > hi_z: continue
        t = _bvh(o, dg)
        if not t: continue
        for bn, bt in mine.items():
            if bt and bt.overlap(t): clashes.append((bn, o.name))
    for fn in fitn:                                                 # fittings vs beams: only their own mount may touch
        for bn in names:
            if mine[fn].overlap(mine[bn]):
                fo = bpy.data.objects[fn]; c = sum((fo.matrix_world @ Vector(v) for v in fo.bound_box), Vector()) / 8
                b = next(x for x in boxes if x[0] == bn); v = Vector((c.x - b[1].x, c.y - b[1].y, 0))
                near = abs(v.dot(b[3])) < b[5] / 2 + 0.12 and abs(v.dot(b[2])) < b[4] / 2
                if not near: clashes.append((fn, bn))
    # arch clearances
    gaps = {}
    for arch_name, sel in (('Kitchen arch wall', 'header north'), ('Kitchen arch wall', 'plate arch'), ('Passage arch wall', 'plate west')):
        if not bpy.data.objects.get(arch_name): continue
        sp = next((s for s in specs if sel in s['name']), None); g = []
        if not sp: continue
        off_sgn = -1 if 'plate arch' in sel else 1
        for k in range(161):
            p = sp['a'].lerp(sp['b'], k / 160)
            for dl in (-0.45, 0, 0.45):
                lat = Vector((-(sp['b'] - sp['a']).normalized().y, (sp['b'] - sp['a']).normalized().x, 0))
                for off in (0, 0.06, 0.12, 0.2):
                    q = Vector((p.x, p.y, sp['top'] - sp['d'] - 0.001)) + lat * (dl * sp['w'])
                    q2 = q + Vector((-off, 0, 0)) if 'Passage' in arch_name else q + Vector((0, off * off_sgn, 0))
                    h, loc, n, i, o, m = sc.ray_cast(dg, q2, Vector((0, 0, -1)), distance=1.5)
                    if h and o.name == arch_name: g.append(q2.z - loc.z)
        gaps[sel + ' / ' + arch_name] = round(min(g), 3) if g else None
    rep = dict(ends=ends, all_ends_ok=ok_all, clashes=clashes, arch_gaps=gaps)
    LOG('v7 beam ceiling CHECK: %d beam ends, all supported (<=2 cm from a wall face or member): %s; clashes: %s; arch soffit clearances: %s'
        % (len(ends), ok_all, clashes or 'none', gaps))
    for e in ends:
        LOG('   %-38s %s %-18s contact %-4s gap %-5s on %s' % (e['beam'], e['end'], e['xy'], e['contact'], e['gap_cm'], ', '.join(e['on'])))
    return rep


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if len(args) != 2: sys.exit('usage: python3 mods/v7_dining_ceiling.py <in.blend> <out.blend>')
    src, dst = (os.path.abspath(a) for a in args)
    if src == dst: sys.exit('refusing to overwrite the input blend')
    bpy.ops.wm.open_mainfile(filepath=src)
    rep = apply(log=print)
    bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True)
    print('saved', dst, 'ends ok:', rep['all_ends_ok'], 'clashes:', len(rep['clashes']))
