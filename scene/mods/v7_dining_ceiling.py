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
TRACKS = ('Living – track', 'Family Lounge – track', 'Wet Kitchen – downlight')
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


def _beam(name, a, b, w, d, top, mat, coll):
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0)); L = (b - a).length; m = (a + b) / 2
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(L, w, d), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(BEVEL, min(L, w, d) * 0.45), segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
    uv = bm.loops.layers.uv.new('UVMap')                            # U = along the member (the texture's grain runs along U)
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for lp in f.loops:
            c = lp.vert.co
            lp[uv].uv = (c.y, c.z) if ax == 0 else (c.x, c.z) if ax == 1 else (c.x, c.y)
        if ax == 0 and abs(n.x) > 0.9: f.material_index = 1          # sawn ends: end-grain material
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat); me.materials.append(_end_grain())
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    for p in me.polygons: p.use_smooth = True
    try: me.set_sharp_from_angle(angle=math.radians(40))
    except Exception: pass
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


def _end_grain():
    """sawn teak end grain (growth rings) for the cut ends of the beams"""
    def f(m):
        nt = m.node_tree; N = nt.nodes; L = nt.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
        tc = N.new('ShaderNodeTexCoord'); oi = N.new('ShaderNodeObjectInfo')
        va = N.new('ShaderNodeVectorMath'); va.operation = 'ADD'; L.new(tc.outputs['Object'], va.inputs[0]); L.new(oi.outputs['Random'], va.inputs[1])
        w = N.new('ShaderNodeTexWave'); w.wave_type = 'RINGS'; w.rings_direction = 'X'; w.inputs['Scale'].default_value = 7.0
        w.inputs['Distortion'].default_value = 3.0; w.inputs['Detail'].default_value = 3.0; L.new(va.outputs[0], w.inputs['Vector'])
        r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
        e[0].position = 0.25; e[0].color = (0.075, 0.032, 0.012, 1); e[1].position = 0.8; e[1].color = (0.15, 0.072, 0.03, 1)
        L.new(w.outputs['Fac'], r.inputs['Fac']); L.new(r.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.68
    return _mat('Beam teak end grain', f)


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


def _tune_teak(m):
    """'Beam teak aged' (used only by these beams): UV grain along every member (UVs built in _beam), per-member random grain offset,
    a small random rotation (+-1.7 deg) and length scale, per-member tone variation inside old teak #6b4423..#8a5a30, roughness 0.45..0.65
    from the roughness map, and a slight darkening in the joints (ambient occlusion). Rebuilt from the v5 node set; idempotent."""
    nt = m.node_tree; N = nt.nodes; L = nt.links
    if N.get('v7 teak3'): return
    for n in [n for n in N if n.name.startswith('v7 ')]: N.remove(n)
    tc = next(n for n in N if n.type == 'TEX_COORD'); mp = next(n for n in N if n.type == 'MAPPING'); hsv = next(n for n in N if n.type == 'HUE_SAT')
    bsdf = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    for n in N:
        if n.type == 'TEX_IMAGE': n.projection = 'FLAT'
    def node(t, **kw):
        n = N.new(t); n.name = 'v7 ' + t + str(len(N))
        for k, v in kw.items(): setattr(n, k, v)
        return n
    tag = node('ShaderNodeValue'); tag.name = 'v7 teak3'
    oi = node('ShaderNodeObjectInfo')
    def math(op, a, b, c=None):
        n = node('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    rnd = oi.outputs['Random']
    r2 = math('FRACT', math('MULTIPLY', rnd, 7.31), 0.0); r3 = math('FRACT', math('MULTIPLY', rnd, 13.7), 0.0)
    off = node('ShaderNodeCombineXYZ'); L.new(math('MULTIPLY', rnd, 17.9), off.inputs[0]); L.new(math('MULTIPLY', r3, 5.3), off.inputs[1])
    va = node('ShaderNodeVectorMath', operation='ADD'); L.new(tc.outputs['UV'], va.inputs[0]); L.new(off.outputs[0], va.inputs[1])
    rot = node('ShaderNodeVectorRotate', rotation_type='Z_AXIS'); L.new(va.outputs[0], rot.inputs['Vector'])
    L.new(math('MULTIPLY_ADD', r2, 0.06, -0.03), rot.inputs['Angle'])
    sc = node('ShaderNodeCombineXYZ'); L.new(math('MULTIPLY_ADD', r3, 0.3, 0.85), sc.inputs[0]); sc.inputs[1].default_value = 1.0; sc.inputs[2].default_value = 1.0
    vs = node('ShaderNodeVectorMath', operation='MULTIPLY'); L.new(rot.outputs[0], vs.inputs[0]); L.new(sc.outputs[0], vs.inputs[1])
    L.new(vs.outputs[0], mp.inputs['Vector'])
    L.new(math('MULTIPLY_ADD', rnd, 0.010, 0.528), hsv.inputs['Hue'])
    L.new(math('MULTIPLY_ADD', r2, 0.30, 1.30), hsv.inputs['Value'])
    hsv.inputs['Saturation'].default_value = 0.95
    rg = next((n for n in N if n.type == 'MATH' and n.name == 'Math'), None)
    if rg: rg.operation = 'MULTIPLY_ADD'; rg.inputs[1].default_value = 0.2; rg.inputs[2].default_value = 0.45     # roughness 0.45..0.65
    ao = node('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.12; L.new(hsv.outputs['Color'], ao.inputs['Color'])
    mx = node('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); L.new(math('MULTIPLY_ADD', ao.outputs['AO'], -1.0, 1.0), mx.inputs[0])
    mx.inputs[0].default_value = 1.0
    L.new(hsv.outputs['Color'], mx.inputs[6]); mx.inputs[7].default_value = (0.7, 0.66, 0.62, 1)
    L.new(mx.outputs[2], bsdf.inputs['Base Color'])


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


def _family_fan(x, raf_y, beam_soffit, coll):
    """family-lounge fan: hung from the main beam (antique-brass block on its soffit) in the middle of a rafter bay, dropped so the blade
    tips are >= 0.30 m below the rafter soffits; teak blades, antique-brass motor + downrod, amber glass bowl glowing at 2700 K; the
    round ceiling canopy (now inside the beam) is removed"""
    root = bpy.data.objects.get('Family Lounge – Ceiling fan')
    if not root or root.get('v7_fan'): return None
    kids = {o.name[len(root.name) + 1:]: o for o in root.children}
    ys = sorted(raf_y); y0 = root.matrix_world.translation.y
    k = min(range(len(ys) - 1), key=lambda i: abs((ys[i] + ys[i + 1]) / 2 - y0)); y = (ys[k] + ys[k + 1]) / 2
    def zmax(o): return max((o.matrix_world @ Vector(c)).z for c in o.bound_box)
    blade_top = max(zmax(o) for n, o in kids.items() if n.startswith('blade'))
    dz = min(0.0, (beam_soffit + HDR_D - RAF_D) - 0.30 - blade_top)            # rafter soffit - 0.30
    mw = root.matrix_world.copy(); dxy = Vector((x, y, 0)) - Vector((mw.translation.x, mw.translation.y, 0))
    mw.translation += Vector((dxy.x, dxy.y, dz)); root.matrix_world = mw; root['v7_fan'] = 1
    bpy.context.view_layer.update()
    lt = bpy.data.objects.get('Family Lounge – Light')
    if lt: lt.location = lt.location + Vector((dxy.x, dxy.y, dz))
    if 'canopy' in kids: bpy.data.objects.remove(kids.pop('canopy'))
    motor_top = zmax(kids['motor']) if 'motor' in kids else beam_soffit - 0.12
    blk = beam_soffit - 0.028
    if 'downrod' in kids:                                           # downrod: motor -> brass block
        rd = kids['downrod']; rd.data = rd.data.copy(); M = rd.matrix_world; Mi = M.inverted()
        zs = [(M @ v.co).z for v in rd.data.vertices]; zmid = (min(zs) + max(zs)) / 2
        for v in rd.data.vertices:
            w = M @ v.co; w.z = blk - 0.0005 if w.z > zmid else motor_top - 0.01; v.co = Mi @ w
        rd.data.update()
    bm = bmesh.new(); c = root.matrix_world.translation
    _box(bm, Vector((c.x, c.y, (blk + beam_soffit - 0.0008) / 2)), Vector((0.09, 0.09, beam_soffit - 0.0008 - blk)), 0)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.002, segments=2, affect='EDGES', clamp_overlap=True)
    me = bpy.data.meshes.new('Family Lounge – fan beam block'); bm.to_mesh(me); bm.free(); me.materials.append(_brass())
    ob = bpy.data.objects.new(me.name, me); coll.objects.link(ob); _tag(ob); ob['v7_fitting'] = 1; ob['v7_mount'] = 'Dining – ceiling main beam'
    def blade_mat(m):
        nt = m.node_tree; N = nt.nodes; L = nt.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
        tc = N.new('ShaderNodeTexCoord'); w = N.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'Y'
        w.inputs['Scale'].default_value = 18.0; w.inputs['Distortion'].default_value = 6.0; w.inputs['Detail'].default_value = 4.0
        L.new(tc.outputs['Object'], w.inputs['Vector'])
        r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
        e[0].color = (0.115, 0.050, 0.020, 1); e[1].color = (0.205, 0.100, 0.042, 1)
        L.new(w.outputs['Fac'], r.inputs['Fac']); L.new(r.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.5
    def amber(m):
        nt = m.node_tree; N = nt.nodes; L = nt.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = (0.75, 0.42, 0.14, 1); b.inputs['Roughness'].default_value = 0.25
        b.inputs['Transmission Weight'].default_value = 0.6
        bb = N.new('ShaderNodeBlackbody'); bb.inputs['Temperature'].default_value = TEMP; L.new(bb.outputs[0], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = 2.5
    mats = {'blade': _mat('Fan blade teak', blade_mat), 'motor': _brass(), 'downrod': _brass(), 'opal': _mat('Fan amber glass 2700K', amber)}
    for n, o in kids.items():
        mt = next((m for kk, m in mats.items() if n.startswith(kk)), None)
        if mt and o.type == 'MESH':
            for sl in o.material_slots: sl.link = 'OBJECT'; sl.material = mt
    LOG('v7 beam ceiling: family fan moved to (%.3f, %.3f), dropped %.3f, blade top %.3f (rafter soffit %.3f)' % (x, y, -dz, blade_top + dz, beam_soffit + HDR_D - RAF_D))
    return ob


def apply(log=print):
    global LOG; LOG = log
    sc = bpy.context.scene
    mat = bpy.data.materials.get('Beam teak aged')
    if mat is None: raise RuntimeError('material "Beam teak aged" not found')
    _tune_teak(mat)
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

    coll = {r: _coll(r) for r in ROOMS}
    specs = []; objs = []
    def add(room, *a):
        o, s = _beam(*a, mat=mat, coll=coll[room]); objs.append(o); specs.append(s); return s
    add('Dining', 'Dining – ceiling header north', (x_w, yn_c), (x_e, yn_c), HDR_W, HDR_D, TOP)
    add('Dining', 'Dining – ceiling plate west', (x_w + PLT_W / 2, y_s), (x_w + PLT_W / 2, yn_in), PLT_W, PLT_D, TOP)
    add('Dining', 'Dining – ceiling girder east', (gx_c, y_s), (gx_c, yn_in), HDR_W, HDR_D, TOP)
    add('Dining', 'Dining – ceiling main beam', (MAIN_X, y_s_main), (MAIN_X, yn_in), HDR_W, HDR_D, TOP)
    add('Living', 'Living – ceiling main beam', (LIV_X, y_deck), (LIV_X, yn_in), HDR_W, HDR_D, TOP)
    add('Living', 'Living – ceiling plate east', (x_e - PLT_W / 2, y_deck), (x_e - PLT_W / 2, yn_in), PLT_W, PLT_D, TOP)
    bay = ((yn_in - y_s) - N_RAF * RAF_W) / (N_RAF + 1)
    raf_y = [y_s + bay * (k + 1) + RAF_W * (k + 0.5) for k in range(N_RAF)]
    for k, y in enumerate(raf_y):
        living = y - RAF_W / 2 > y_deck + 0.05
        room = 'Family Lounge' if y < ROOMS['Dining'][1] else 'Dining'
        add(room, '%s – ceiling rafter %02d' % (room, k + 1), (xw_in, y), (xe_in if living else gx_i, y), RAF_W, RAF_D, TOP)
    LOG('v7 beam ceiling: %d rafters, clear bay %.3f, c/c %.3f, y = %s' % (N_RAF, bay, bay + RAF_W, [round(y, 3) for y in raf_y]))
    cc = bay + RAF_W
    # ---- kitchen: wall plate on the kitchen face of the arch wall (the dining header is its twin on the other face), wall plates on the
    #      west / east walls, rafters at the same c/c with one exactly on the island pendants' line and the first 0.3-0.35 m north of
    #      the arch plate (so 3-4 rafters read through the arch). Where the floor-to-ceiling tall bank stands on the west wall, a plate
    #      runs on its crown face (scribed, 2 mm) from the arch plate to the side of the first rafter past it; the west wall plate starts
    #      at the bank's north end.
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
    isl_y = (sum(o.matrix_world.translation.y for o in pl) / len(pl)) if pl else ISLAND_Y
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
    k_y = [isl_y + cc * j for j in range(-4, 5)]
    k_y = [y for y in k_y if y - RAF_W / 2 > kys_in + 0.2 and y + RAF_W / 2 < ky_n - 0.75]       # north end bay clear over the wall units
    def plate_end_n(x):                                             # north end of a N-S plate: wall, or the face of ceiling-high joinery
        hs = [joinery_hit((x, 6.0, z), (0, 1, 0)) for z in zs]; hs = [h.y for h in hs if h]
        return min(hs) - 0.002 if hs else ky_n
    kx0 = kx_w if tb_x is None else tb_x + 0.002
    add('Kitchen', 'Kitchen – ceiling plate arch', (kx0, ky_s + PLT_W / 2), (kx_e, ky_s + PLT_W / 2), PLT_W, PLT_D, TOP)
    if tb_x is not None:
        nxt = [y for y in k_y if y - RAF_W / 2 > tb_yn + 0.005]
        yend = (nxt[0] - RAF_W / 2) if nxt else tb_yn
        add('Kitchen', 'Kitchen – ceiling plate tall bank', (tb_x + 0.002 + PLT_W / 2, kys_in), (tb_x + 0.002 + PLT_W / 2, yend), PLT_W, PLT_D, TOP)
        add('Kitchen', 'Kitchen – ceiling plate west', (kx_w + PLT_W / 2, tb_yn + 0.002), (kx_w + PLT_W / 2, plate_end_n(kx_w + PLT_W / 2)), PLT_W, PLT_D, TOP)
    else:
        add('Kitchen', 'Kitchen – ceiling plate west', (kx_w + PLT_W / 2, kys_in), (kx_w + PLT_W / 2, plate_end_n(kx_w + PLT_W / 2)), PLT_W, PLT_D, TOP)
    add('Kitchen', 'Kitchen – ceiling plate east', (kx_e - PLT_W / 2, kys_in), (kx_e - PLT_W / 2, plate_end_n(kx_e - PLT_W / 2)), PLT_W, PLT_D, TOP)
    for k, y in enumerate(k_y):
        x0 = tb_x + 0.002 + PLT_W if (tb_x is not None and y - RAF_W / 2 < tb_yn + 0.005) else kx_w + PLT_W
        add('Kitchen', 'Kitchen – ceiling rafter %02d' % (k + 1), (x0, y), (kx_e - PLT_W, y), RAF_W, RAF_D, TOP)
    LOG('v7 beam ceiling: kitchen rafters y = %s (c/c %.3f, island pendant line %.3f), arch plate y %.3f..%.3f, tall bank face %s north %s'
        % ([round(y, 3) for y in k_y], cc, isl_y, ky_s, kys_in, tb_x and round(tb_x, 3), tb_yn and round(tb_yn, 3)))
    # ---- wet kitchen (same ceiling height): teak wall plates on its west / east walls between the floor-to-ceiling south units and the
    #      pantry, rafters on the kitchen's lines between them
    wk_y = []
    ws = [joinery_hit((-5.0, 6.1, z), (0, -1, 0)) for z in zs]; wn = [joinery_hit((-5.0, 6.1, z), (0, 1, 0)) for z in zs]
    ws = max((h.y for h in ws if h), default=ROOMS['Wet Kitchen'][1]); wn = min((h.y for h in wn if h), default=ROOMS['Wet Kitchen'][3])
    band = [y for y in k_y + [k_y[-1] + cc * j for j in (1, 2)] if y - RAF_W / 2 > ws + 0.08 and y + RAF_W / 2 < wn - 0.08] if k_y else []
    if band:
        yc = sum(band) / len(band)
        wx_w = _face(sc, dg, [(-5.0, yc + dy, zq) for dy in (-0.2, 0, 0.2)], (-1, 0, 0), -6.4, -6.2, max)
        wx_e = _face(sc, dg, [(-5.0, yc + dy, zq) for dy in (-0.2, 0, 0.2)], (1, 0, 0), -3.85, -3.7, min)
        if wx_w is not None and wx_e is not None:
            for nm, xc in (('west', wx_w + PLT_W / 2), ('east', wx_e - PLT_W / 2)):
                jv = [p for jn in JOINERY[1:] if bpy.data.objects.get(jn) for o_ in [bpy.data.objects[jn]] for v in o_.data.vertices
                      for p in [o_.matrix_world @ v.co] if abs(p.x - xc) < PLT_W / 2 + 0.002 and p.z > TOP - PLT_D - 0.002]
                y0 = max([ws] + [p.y for p in jv if p.y < (ws + wn) / 2]); y1 = min([wn] + [p.y for p in jv if p.y > (ws + wn) / 2])
                add('Wet Kitchen', 'Wet Kitchen – ceiling plate %s' % nm, (xc, y0 + 0.002), (xc, y1 - 0.002), PLT_W, PLT_D, TOP)
            for y in band:
                add('Wet Kitchen', 'Wet Kitchen – ceiling rafter %02d' % (len(wk_y) + 1), (wx_w + PLT_W, y), (wx_e - PLT_W, y), RAF_W, RAF_D, TOP); wk_y.append(y)
    LOG('v7 beam ceiling: wet kitchen plates y %.3f..%.3f, rafters y = %s' % (ws, wn, [round(y, 3) for y in wk_y]))
    # wet-kitchen copper bell pendant onto the nearest wet rafter
    wp = bpy.data.objects.get('Wet Kitchen – copper bell pendant')
    if wp and wk_y:
        yr = min(wk_y, key=lambda y: abs(y - wp.matrix_world.translation.y)); mw = wp.matrix_world.copy(); mw.translation.y = yr; wp.matrix_world = mw
    # living: teak packer between the north header and the living north wall where that wall steps back (no gap behind the header)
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

    # ---------------------------------------------------------------- pendants hang from the beam / rafter undersides
    bpy.context.view_layer.update(); pend = []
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
    # kitchen island pendants (merged into the kitchen fitout): an ~80 mm antique-brass block canopy on the island rafter's soffit
    # down to the top of each pendant's own canopy
    blocks = []
    for lt in pl:
        x, y = lt.matrix_world.translation.x, lt.matrix_world.translation.y
        sp = next((s_ for s_ in specs if 'Kitchen – ceiling rafter' in s_['name'] and abs(s_['a'].y - y) < RAF_W / 2 - 0.01), None)
        if not sp: continue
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
    LOG('v7 beam ceiling: pendants re-hung:', pend, 'island pendant block canopies:', blocks)
    fan = _family_fan(MAIN_X, raf_y, TOP - HDR_D, coll['Family Lounge'])
    for nm in ('Living – Ceiling pendant canopy', 'Living – Ceiling pendant cord'):
        o = bpy.data.objects.get(nm)
        if o and o.type == 'MESH':
            for sl in o.material_slots: sl.link = 'OBJECT'; sl.material = _brass()

    # ---------------------------------------------------------------- beam-mounted lighting (2700 K)
    fits = []
    def side_pair(room, label, x, y, energy, deg, tilt=12):
        for sgn, sd in ((-1, 'W'), (1, 'E')):
            n = Vector((sgn, 0, 0)); m = Vector((x + sgn * HDR_W / 2, y, TOP - HDR_D * 0.42))
            aim = Vector((sgn * math.sin(math.radians(tilt)), 0, -math.cos(math.radians(tilt))))
            fits.append(_fitting('%s – beam downlight %s %s' % (room, label, sd), m, n, aim, energy, deg, coll[room], 'side'))
    def bay_mid(y):                                                 # middle of the rafter bay containing y (lights sit on the rhythm)
        ys = sorted(raf_y); k = max(i for i in range(len(ys)) if ys[i] <= y) if y >= ys[0] else 0
        return (ys[k] + ys[k + 1]) / 2 if k + 1 < len(ys) else y
    side_pair('Dining', 'S', MAIN_X, bay_mid(0.17), 35, 40); side_pair('Dining', 'N', MAIN_X, bay_mid(2.79), 35, 40)
    side_pair('Family Lounge', 'N', MAIN_X, bay_mid(-1.15), 35, 40)
    side_pair('Living', 'S', LIV_X, bay_mid(0.17), 35, 40); side_pair('Living', 'N', LIV_X, bay_mid(2.79), 35, 40)
    # living gallery wall (east): replaces the 5-head track at x 3.37 (160 W, ~24 deg, aimed at the frames)
    liv = [y for y in raf_y if y - RAF_W / 2 > y_deck + 0.05][1:6] if len([y for y in raf_y if y > y_deck]) >= 6 else [y for y in raf_y if y > y_deck][:5]
    for k, y in enumerate(liv):
        # spots 0 / 1 hang beside the living lantern (noggin at y ~0.80): aimed north into the gallery cluster (centred y ~2.0 on the
        # brick) instead of the brick behind the lantern, and at ~70 % so they don't flatten its glow
        ty, en = ((1.55, 110), (1.80, 110))[k] if k < 2 else (y, 160)
        m = Vector((3.37, y, TOP - RAF_D)); tgt = Vector((x_e - 0.02, ty, 1.72))
        fits.append(_fitting('Living – gallery spot %d' % k, m, (0, 0, -1), tgt - (m + Vector((0, 0, -0.075))), en, 24, coll['Living'], 'under'))
    # family lounge TV / brick wall (south): replaces the 4-head track at y -4.19 (110 W), hung from the rafter nearest to it
    yr = min(raf_y, key=lambda y: abs(y + 4.19))
    for k, x in enumerate((-2.735, -1.996, -1.25, -0.51)):
        if abs(x - MAIN_X) < HDR_W / 2 + 0.05: x = MAIN_X + (HDR_W / 2 + 0.06) * (1 if x > MAIN_X else -1)
        m = Vector((x, yr, TOP - RAF_D)); tgt = Vector((x * 0.9 + MAIN_X * 0.1 - 0.0, y_s_main + 0.02, 1.55))
        fits.append(_fitting('Family Lounge – TV wall spot %d' % k, m, (0, 0, -1), tgt - (m + Vector((0, 0, -0.075))), 110, 24, coll['Family Lounge'], 'under'))
    # kitchen: adjustable spots hung from the rafters at the worktops (north run, east return) and the west dresser (replaces the disc lamp)
    if k_y:
        yn = k_y[-1]; ys = k_y[0]
        xd = (tb_x + 0.002 + PLT_W + 0.45) if tb_x is not None else -2.55          # dresser spot >= 0.3 m clear of the tall-bank crown
        for k, (x, y, tgt) in enumerate(((-2.35, yn, (-2.35, 7.3, 0.9)), (-1.25, yn, (-1.25, 7.3, 0.9)), (0.25, yn, (0.55, 6.9, 0.9)),
                                         (xd, ys, (xd - 0.75, 4.95, 1.4)))):
            m = Vector((x, y, TOP - RAF_D))
            fits.append(_fitting('Kitchen – beam spot %d' % k, m, (0, 0, -1), Vector(tgt) - (m + Vector((0, 0, -0.075))), 45, 36, coll['Kitchen'], 'under'))
    if wk_y:                                                        # wet kitchen: beam spots on the rafter over the sink / worktop
        y = min(wk_y)
        for k, (x, tgt) in enumerate(((-5.95, (-5.99, 5.12, 0.91)), (-4.15, (-4.1, 5.12, 0.95)))):
            m = Vector((x, y, TOP - RAF_D))
            fits.append(_fitting('Wet Kitchen – beam spot %d' % k, m, (0, 0, -1), Vector(tgt) - (m + Vector((0, 0, -0.075))), 35, 36, coll['Wet Kitchen'], 'under'))
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.name in ('Living – Light', 'Family Lounge – Light'): _warm(o.data)
    LOG('v7 beam ceiling: %d beam-mounted fittings (2700 K):' % len(fits), [f[0].name for f in fits])

    bpy.context.view_layer.update()
    rep = check(specs)
    rep.update(removed=gone, arch=arch, top=TOP, rafters_y=raf_y, kitchen_rafters_y=k_y, wet_rafters_y=wk_y, pendants=pend,
               objects=[o.name for o in objs], fittings=[f[0].name for f in fits],
               soffits=dict(ceiling=ceil, beam_top=TOP, main_beam=TOP - HDR_D, plate=TOP - PLT_D, rafter=TOP - RAF_D))
    LOG('v7 beam ceiling: ceiling %.3f; soffits: header/girder/main beams %.3f, plates %.3f, rafters %.3f' % (ceil, TOP - HDR_D, TOP - PLT_D, TOP - RAF_D))
    LOG('v7 beam ceiling: kitchen members over the island (x -1.79..-0.41, y 4.95..5.94):',
        [(s_['name'], 'y %.3f' % s_['a'].y, 'x %.3f..%.3f' % (s_['a'].x, s_['b'].x), 'soffit %.3f' % (s_['top'] - s_['d'])) for s_ in specs
         if s_['name'].startswith('Kitchen – ceiling rafter') and 4.9 < s_['a'].y < 6.0])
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
            if o.get('v7_packer'): continue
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
