"""v8 package 'nursery': Bedroom 1 (x -7.869..-3.569, y -0.283..3.067) becomes a baby boy's room after the client references
(references/client/nursery-ref.jpg, nursery-daybed-ref.jpg) and the approved 'Indian jungle walk' mural artwork
(references/nursery-mural/jungle_walk_2880x1440.png), adapted to the room's real walls, balcony door and doors.

    import v8_nursery; v8_nursery.apply()              # on the open blend (idempotent)
    python3 v8_nursery.py in.blend out.blend            # CLI; also writes v8_nursery.json next to this file

Removed: adult bed, nightstands (+ lamps and their point lights), desk, desk lamp (+ light), desk chair, cane armchair, floor plant,
old rug, the wardrobe (it becomes the sage built-in joinery) and the cane ceiling pendant (+ its light; the chandelier replaces it).
Built (every object named 'v8_nursery ...', collection 'v8_nursery objects'):
  - herringbone oak floor over the room floor;
  - jungle-walk mural wallpaper (v8_nursery_mural.png, composed by v8_nursery_mural_compose.py; u = wall-chain metres, z 0.90..2.90):
    hero section on the daybed wall (ends on an antique-brass bead at the bath-door jamb), continuous paper across the whole crib
    wall (deer over the crib), landscape band on the window piers; above a sage panelled wainscot (ogee cap 0.965 m, base rail with
    shadow gap, picture-frame mouldings), stopping at the openings; old-teak architrave round the passage door; matte ochre
    stepped-cove crown round the whole room;
  - floor-to-ceiling sage joinery (east wall) with drawers, panelled cupboards, arched LED-washed niche, antique-brass mushroom knobs;
  - pale oak crib (south wall) with arched slatted sides, under-drawer, fitted sheet;
  - oatmeal boucle nursery glider (rounded track arms, crushed seat cushion, raked tight back) on a walnut glider base, saffron lumbar,
    cloth-draped peacock chunky-knit throw, indigo cotton lumbar; round saffron chunky-knit pouf; peacock drum table with a
    painted pitara and a turned wooden-bead lamp;
  - walnut platform daybed alone on the north wall (indigo linen mattress, saffron bolster, saffron chunky-knit + indigo linen cushions);
  - cream 5-arm chandelier with linen shades, frosted diffusers and glass drops; cloth-sim sage linen drapes on a brass rod;
  - flat-weave rug (2.95 x 2.30 m): plain cream wool field, indigo / saffron / peacock striped border; soft window fill + 2700 K
    ceiling bounce (camera-invisible area lights).
Clearances: >= 0.8 m in front of the joinery, Bathroom 1 door zone empty, passage door swing empty, >= 0.9 m walkways.
Objects are found by name and skipped if missing."""
import bpy, bmesh, math, os, sys, json, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
PFX = 'v8_nursery '
X0, Y0, X1, YN = -7.869, -0.283, -3.569, 3.040     # interior wall faces (YN = face of the old north paper slab, 25 mm proud)
Y1 = 3.067                                         # north plaster face
CEIL = 2.9
FZ = 0.004                                         # top of the herringbone floor
JX, JY = -4.15, 0.66                               # joinery front face x, joinery south side y (clear of the 900 mm passage door leaf parked open)
DADO = 0.965                                       # top of the wainscot cap rail
WARM = (1.0, 0.70, 0.42)                           # ~2700 K
REMOVE_ROOTS = ['Bedroom 1 – Bed #77', 'Bedroom 1 – Nightstand #78', 'Bedroom 1 – Nightstand #79', 'Bedroom 1 – Nightstand #78 lamp',
                'Bedroom 1 – Nightstand #79 lamp', 'Bedroom 1 – Table #81', 'Bedroom 1 – Table lamp #83', 'Bedroom 1 – Chair #82',
                'Bedroom 1 – Armchair #84', 'Bedroom 1 – Plant #85', 'Bedroom 1 – Rug #76', 'Bedroom 1 – Wardrobe #80',
                'Bedroom 1 – Ceiling pendant', 'Bedroom 1 – Light']
# wall chain for the mural (u continuous round the corners): (name, start xy, direction, inward normal, length, u0, openings)
WALLS = [
    ('N', (JX, YN), (-1, 0), (0, -1), JX - X0, 0.0, [(JX - (-7.073), JX - (-7.838), 2.1)]),
    ('W', (X0, YN), (0, -1), (1, 0), YN - Y0, JX - X0, [(YN - 2.573, YN - 0.555, 2.3)]),
    ('S', (X0, Y0), (1, 0), (0, 1), X1 - X0, (JX - X0) + (YN - Y0), [((-4.569) - X0, (-3.769) - X0, 2.1)]),
    ('E', (X1, Y0), (0, 1), (-1, 0), JY - Y0, (JX - X0) + (YN - Y0) + (X1 - X0), []),
]
CHAIN_LEN = 12.24                                  # must match v8_nursery_tex.CHAIN_LEN (image width / PX)
EAST = [X1, Y0]                                    # [x, y-extent] east face of the short east strip (v8_wallfix NW-1 RCC section moves it to x -3.719)
BATH_DOOR = [-7.838, -7.073, 2.1]                  # x0, x1, head of the bath-door opening (refreshed from the scene at apply time)


def _find_obj(n):
    """v5 name, or the v8_wallfix rebuild of it (the shipped chain runs v8_wallfix first)"""
    return bpy.data.objects.get(n) or bpy.data.objects.get('v8_wallfix ' + n)


def _opening_ext(base):
    """world extents (xmin, xmax, ymin, ymax, zmax) of an opening's lining / frame (falls back to the opening root + children)"""
    o = _find_obj(base + ' lining') or _find_obj(base + ' frame')
    objs = [o] if o else []
    if not o:
        r = _find_obj(base)
        if r: objs = [r] + [c for c in r.children_recursive]
    vs = [ob.matrix_world @ Vector(c) for ob in objs if ob.type == 'MESH' for c in ob.bound_box]
    if not vs: return None
    return (min(v.x for v in vs), max(v.x for v in vs), min(v.y for v in vs), max(v.y for v in vs), max(v.z for v in vs))


def refresh_openings(log=print):
    """read the real openings (v5 or v8_wallfix: heads raised to 2.40, passage door widened) into WALLS / BATH_DOOR; keep the
    defaults for any opening that is missing or implausible (more than 0.3 m off)"""
    def ok(new, old): return all(abs(a - b) < 0.3 for a, b in zip(new, old)) or all(abs(a - b) < 0.35 for a, b in zip(new[:2], old[:2]))
    for i, (name, o0, d, nrm, L, u0, holes) in enumerate(WALLS):
        if not holes: continue
        a0, b0, h0 = holes[0]
        try:
            if name == 'N':
                e = _opening_ext('Door Bath 1 – Bed 1')
                if e and ok((JX - e[1], JX - e[0]), (a0, b0)) and 1.9 < e[4] < 2.7:
                    holes[0] = (JX - e[1], JX - e[0], e[4]); BATH_DOOR[:] = [e[0], e[1], e[4]]
            elif name == 'W':
                e = _opening_ext('Sliding door West Balcony – Bed 1')
                if e and ok((YN - e[3], YN - e[2]), (a0, b0)) and 1.9 < e[4] < 2.7: holes[0] = (YN - e[3], YN - e[2], e[4])
            elif name == 'S':
                e = _opening_ext('Door Bed 1 – Passage & Linen')
                if e and ok((e[0] - X0, e[1] - X0), (a0, b0)) and 1.9 < e[4] < 2.7: holes[0] = (e[0] - X0, e[1] - X0, e[4])
        except Exception as ex: log(f'v8_nursery: opening {name} kept default ({ex!r})')
        LOG.setdefault('openings', {})[name] = [round(v, 3) for v in holes[0]]
    try:                                                            # structural section on the east strip (v8_wallfix NW-1)
        for o in bpy.data.objects:
            if o.type != 'MESH' or not o.name.startswith('v8_wallfix ') or 'RCC' not in o.name: continue
            vs = [o.matrix_world @ Vector(c) for c in o.bound_box]
            x0_, x1_ = min(v.x for v in vs), max(v.x for v in vs); y0_, y1_ = min(v.y for v in vs), max(v.y for v in vs)
            if abs(x1_ - X1) < 0.03 and X1 - 0.30 < x0_ < X1 - 0.02 and y0_ < Y0 + 0.05 and y1_ > JY:
                EAST[0] = x0_; EAST[1] = y1_
        if EAST[0] != X1:
            for i, w in enumerate(WALLS):
                if w[0] == 'S': WALLS[i] = (w[0], w[1], w[2], w[3], EAST[0] - X0, w[5], w[6])
            sw = next(w for w in WALLS if w[0] == 'S')
            for i, w in enumerate(WALLS):
                if w[0] == 'E': WALLS[i] = ('E', (EAST[0], Y0), w[2], w[3], JY - Y0, sw[5] + sw[4], w[6])
        LOG['east_face'] = round(EAST[0], 3)
    except Exception as ex: log(f'v8_nursery: east face kept default ({ex!r})')
LOG = {'package': 'nursery', 'removed': [], 'moved': [], 'created': []}


def srgb(h):
    h = h.lstrip('#'); v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v)


def _link(o):
    coll = bpy.data.collections.get(PFX + 'objects')
    if coll is None:
        coll = bpy.data.collections.new(PFX + 'objects'); bpy.context.scene.collection.children.link(coll)
    coll.objects.link(o); return o


def new_root(name, loc=(0, 0, 0), yaw=0.0):
    r = bpy.data.objects.new(PFX + name, None); r.empty_display_size = 0.2; _link(r)
    r.location = loc; r.rotation_euler = (0, 0, yaw); LOG['created'].append(r.name); return r


def obj_from_bm(name, bm, material, parent=None, smooth=True, uv_metric=False):
    if uv_metric:   # planar metric UVs (u along the larger horizontal axis, v = z) for image materials
        uvl = bm.loops.layers.uv.verify()
        for f in bm.faces:
            n = f.normal
            for l in f.loops:
                c = l.vert.co
                if abs(n.z) > 0.7: l[uvl].uv = (c.x, c.y)
                elif abs(n.x) > abs(n.y): l[uvl].uv = (c.y, c.z)
                else: l[uvl].uv = (c.x, c.z)
    me = bpy.data.meshes.new(PFX + name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(PFX + name, me); _link(o)
    if material: me.materials.append(material)
    if smooth:
        for p in me.polygons: p.use_smooth = True
        try: me.set_sharp_from_angle(angle=math.radians(40))
        except Exception: pass
    if parent: o.parent = parent
    LOG['created'].append(o.name); return o


def box(name, size, loc, material, parent=None, bevel=0.004, segs=2, rot=None):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(size) * 0.45), segments=segs, profile=0.5, affect='EDGES', clamp_overlap=True)
    if rot is not None: bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rot, verts=bm.verts)
    bmesh.ops.translate(bm, vec=loc, verts=bm.verts); return obj_from_bm(name, bm, material, parent)


def cyl(name, r, depth, loc, material, parent=None, r_top=None, segs=32, axis='Z', bevel=0.0):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r if r_top is None else r_top, depth=depth)
    if bevel > 0:
        edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.6]
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
    if axis == 'X': bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'Y'), verts=bm.verts)
    if axis == 'Y': bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'X'), verts=bm.verts)
    bmesh.ops.translate(bm, vec=loc, verts=bm.verts); return obj_from_bm(name, bm, material, parent)


def sphere(name, r, loc, material, parent=None, scale=(1, 1, 1), segs=16):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=max(6, segs // 2), radius=r)
    bmesh.ops.scale(bm, vec=scale, verts=bm.verts); bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
    return obj_from_bm(name, bm, material, parent)


def torus_arc(name, R, r, a0, a1, loc, material, parent=None, n=40, m=12, plane='XZ'):
    """tube of radius r along an arc of radius R from angle a0 to a1 (plane XZ: x = R cos a, z = R sin a)"""
    bm = bmesh.new(); rings = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n; c = Vector((R * math.cos(a), 0, R * math.sin(a)))
        t = Vector((-math.sin(a), 0, math.cos(a))); nrm = Vector((math.cos(a), 0, math.sin(a))); b = Vector((0, 1, 0))
        rings.append([bm.verts.new(c + r * (math.cos(2 * math.pi * j / m) * nrm + math.sin(2 * math.pi * j / m) * b)) for j in range(m)])
    for i in range(n):
        for j in range(m):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % m], rings[i + 1][(j + 1) % m], rings[i + 1][j]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    if plane == 'XY': bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'X'), verts=bm.verts)
    bmesh.ops.translate(bm, vec=loc, verts=bm.verts); return obj_from_bm(name, bm, material, parent)


def solidify_apply(o, t, offset=0.0):
    m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = t; m.offset = offset
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
    old = o.data; o.modifiers.clear(); o.data = me; me.name = old.name
    if old.users == 0: bpy.data.meshes.remove(old)
    return o


# ---------------------------------------------------------------- materials
def _P(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')


def mat(name, hexcol, rough=0.6, sheen=0.0, bump=None, noise_var=0.0, metallic=0.0, subsurf=0.0):
    """procedural principled material; bump=(scale, strength) fine noise; noise_var = colour variation amount"""
    full = PFX + name; m = bpy.data.materials.get(full)
    if m: return m
    m = bpy.data.materials.new(full); m.use_nodes = True; nt = m.node_tree; p = _P(m)
    c = srgb(hexcol); p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metallic
    if sheen and 'Sheen Weight' in p.inputs: p.inputs['Sheen Weight'].default_value = sheen; p.inputs['Sheen Roughness'].default_value = 0.6
    if subsurf and 'Subsurface Weight' in p.inputs: p.inputs['Subsurface Weight'].default_value = subsurf
    tc = nt.nodes.new('ShaderNodeTexCoord')
    if noise_var:
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3.0; n.inputs['Detail'].default_value = 3
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = noise_var; mix.inputs['A'].default_value = (*c, 1)
        nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs['Color'], mix.inputs['B'])
        nt.links.new(mix.outputs['Result'], p.inputs['Base Color'])
    if bump:
        n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = bump[0]; n2.inputs['Detail'].default_value = 2
        b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump[1]; b.inputs['Distance'].default_value = 0.002
        nt.links.new(tc.outputs['Object'], n2.inputs['Vector']); nt.links.new(n2.outputs['Fac'], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    return m


def boucle():
    full = PFX + 'boucle cream'; m = bpy.data.materials.get(full)
    if m: return m
    m = mat('boucle cream', '#e9e1d3', rough=0.95, sheen=0.6)
    nt = m.node_tree; p = _P(m); tc = next(n for n in nt.nodes if n.type == 'TEX_COORD')
    v = nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 260.0
    try: v.feature = 'SMOOTH_F1'
    except Exception: pass
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 90; n.inputs['Detail'].default_value = 4
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'
    nt.links.new(tc.outputs['Object'], v.inputs['Vector']); nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    nt.links.new(v.outputs['Distance'], add.inputs[0]); nt.links.new(n.outputs['Fac'], add.inputs[1])
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.55; b.inputs['Distance'].default_value = 0.003
    nt.links.new(add.outputs[0], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (*srgb('#d9cfbd'), 1); ramp.color_ramp.elements[1].color = (*srgb('#efe8db'), 1)
    nt.links.new(v.outputs['Distance'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], p.inputs['Base Color'])
    return m


def woven(name, hexcol, rings=False, scale=60.0):
    """jute / seagrass: wave bands (rings = braided coil for a round rug) with fibre noise"""
    full = PFX + name; m = bpy.data.materials.get(full)
    if m: return m
    m = mat(name, hexcol, rough=0.92, sheen=0.25); nt = m.node_tree; p = _P(m); tc = next(n for n in nt.nodes if n.type == 'TEX_COORD')
    w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'RINGS' if rings else 'BANDS'; w.inputs['Scale'].default_value = scale
    w.inputs['Distortion'].default_value = 1.2 if not rings else 0.4; w.inputs['Detail'].default_value = 3
    if not rings: w.bands_direction = 'Z'
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 400; n.inputs['Detail'].default_value = 2
    nt.links.new(tc.outputs['Object'], w.inputs['Vector']); nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY_ADD'; mx.inputs[1].default_value = 0.7
    nt.links.new(w.outputs['Fac'], mx.inputs[0]); nt.links.new(n.outputs['Fac'], mx.inputs[2])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); c = srgb(hexcol)
    ramp.color_ramp.elements[0].color = (*[x * 0.55 for x in c], 1); ramp.color_ramp.elements[1].color = (*[min(1, x * 1.25) for x in c], 1)
    nt.links.new(mx.outputs[0], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], p.inputs['Base Color'])
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.7; b.inputs['Distance'].default_value = 0.004
    nt.links.new(mx.outputs[0], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    return m


def teak():
    """the blend's packed teak veneer, box-projected in object space so grain follows every face; procedural fallback"""
    full = PFX + 'teak'; m = bpy.data.materials.get(full)
    if m: return m
    src = bpy.data.materials.get('Wood #8a5a33') or bpy.data.materials.get('Baths teak')
    if src and any(n.type == 'TEX_IMAGE' for n in src.node_tree.nodes):
        m = src.copy(); m.name = full
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE': n.projection = 'BOX'; n.projection_blend = 0.25
            if n.type == 'MAPPING': n.inputs['Scale'].default_value = (1.6, 1.6, 1.6)
        return m
    return mat('teak', '#8a5a33', rough=0.45, noise_var=0.3)


def wall_paper():
    """copy of 'Wallpaper buta_ochre' driven by metric UVs (u along the wall, v = height) so it reads on a north-facing plane"""
    full = PFX + 'wallpaper buta_ochre'; m = bpy.data.materials.get(full)
    if m: return m
    src = bpy.data.materials.get('Wallpaper buta_ochre')
    if not src: return mat('wallpaper fallback', '#e6ead9', rough=0.8, noise_var=0.1)
    m = src.copy(); m.name = full; nt = m.node_tree
    for tc in [n for n in nt.nodes if n.type == 'TEX_COORD']:
        for l in list(tc.outputs['Object'].links):
            to = l.to_socket; nt.links.remove(l); nt.links.new(tc.outputs['UV'], to)
    return m


def light_mat():
    return mat('warm glow', '#ffd9a8', rough=0.5)


def get_mat(name, fallback):
    return bpy.data.materials.get(name) or fallback


# ---------------------------------------------------------------- removal
def make_bunny(parent, p, s=1.0, col='#d9c7ae'):
    plush = mat('plush ' + col, col, rough=0.95, sheen=0.7, bump=(500, 0.25))
    x, y, z = p
    sphere('Bunny body', 0.07 * s, (x, y, z + 0.065 * s), plush, parent, scale=(1, 0.85, 0.95))
    sphere('Bunny head', 0.05 * s, (x, y - 0.01 * s, z + 0.165 * s), plush, parent)
    for sx in (-1, 1):
        sphere(f'Bunny ear {sx:+d}', 0.016 * s, (x + sx * 0.022 * s, y - 0.005 * s, z + 0.245 * s), plush, parent, scale=(1, 0.6, 3.2))
        sphere(f'Bunny paw {sx:+d}', 0.022 * s, (x + sx * 0.045 * s, y - 0.045 * s, z + 0.022 * s), plush, parent, scale=(1, 1.3, 1))


def make_bear(parent, p, s=1.0, col='#b98c62'):
    plush = mat('plush ' + col, col, rough=0.95, sheen=0.7, bump=(500, 0.3)); dark = mat('bear nose', '#3b2a20', rough=0.5)
    x, y, z = p
    sphere('Bear body', 0.075 * s, (x, y, z + 0.075 * s), plush, parent, scale=(1, 0.85, 1.05))
    sphere('Bear head', 0.055 * s, (x, y - 0.01 * s, z + 0.185 * s), plush, parent)
    sphere('Bear muzzle', 0.022 * s, (x, y - 0.06 * s, z + 0.175 * s), mat('plush #e6d5bd', '#e6d5bd', rough=0.95, sheen=0.7), parent)
    sphere('Bear nose', 0.007 * s, (x, y - 0.081 * s, z + 0.183 * s), dark, parent)
    for sx in (-1, 1):
        sphere(f'Bear ear {sx:+d}', 0.02 * s, (x + sx * 0.042 * s, y - 0.005 * s, z + 0.232 * s), plush, parent, scale=(1, 0.6, 1))
        sphere(f'Bear leg {sx:+d}', 0.03 * s, (x + sx * 0.045 * s, y - 0.055 * s, z + 0.028 * s), plush, parent, scale=(1, 1.4, 0.9))
        sphere(f'Bear eye {sx:+d}', 0.005 * s, (x + sx * 0.02 * s, y - 0.052 * s, z + 0.2 * s), dark, parent)


def make_basket(name, parent, c, w, d, h, col='#a98552', handles=True, fill=None):
    """woven basket, open top, centred at c (bottom at c.z); fill = list of (kind, colour)"""
    wv = woven('seagrass ' + col, col, scale=90.0)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts)
    top = [f for f in bm.faces if f.normal.z > 0.9]; bmesh.ops.delete(bm, geom=top, context='FACES_ONLY')
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if len(e.link_faces) == 2], offset=min(w, d) * 0.12, segments=3, profile=0.5, affect='EDGES', clamp_overlap=True)
    bmesh.ops.translate(bm, vec=(c[0], c[1], c[2] + h / 2), verts=bm.verts)
    o = obj_from_bm(name, bm, wv, parent); solidify_apply(o, 0.008, -1)
    if handles:
        for sx in (-1, 1):
            o2 = torus_arc(f'{name} handle {sx:+d}', 0.03, 0.005, 0.15, math.pi - 0.15, (0, 0, 0), wv, parent, n=12, m=6)
            o2.matrix_basis = Matrix.Translation((c[0] + sx * (w / 2 - 0.004), c[1], c[2] + h - 0.012)) @ Matrix.Rotation(math.pi / 2, 4, 'Z')
    if fill:
        k = len(fill); inner_w = w - 0.04
        for i, (kind, col2) in enumerate(fill):
            fx = c[0] - inner_w / 2 + inner_w * (i + 0.5) / k
            m2 = mat('cloth ' + col2, col2, rough=0.9, sheen=0.5, bump=(300, 0.2))
            if kind == 'roll':   # rolled muslin / nappy, axis along y
                cyl(f'{name} roll {i}', min(0.035, inner_w / k / 2 - 0.003), d - 0.05, (fx, c[1], c[2] + h - 0.01), m2, parent, axis='Y', segs=20, bevel=0.006)
            elif kind == 'toy':
                sphere(f'{name} toy {i}', min(0.06, inner_w / k / 2 - 0.004), (fx, c[1], c[2] + h - 0.005), m2, parent, scale=(1, 1, 0.8))
            elif kind == 'bottle':
                cyl(f'{name} bottle {i}', 0.022, 0.13, (fx, c[1], c[2] + 0.01 + 0.065), mat('bottle cream', '#f3eee4', rough=0.35), parent, segs=20, bevel=0.004)
                cyl(f'{name} bottle cap {i}', 0.012, 0.03, (fx, c[1], c[2] + 0.14 + 0.015), get_mat('Decor brass aged', m2), parent, segs=16)
    return o



# ---------------------------------------------------------------- more helpers
def tube(name, pts, r, material, parent=None, m=10, caps=True):
    """round tube along a polyline of Vector-able points"""
    pts = [Vector(p) for p in pts]; bm = bmesh.new(); rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0)); n1 = t.cross(a).normalized(); n2 = t.cross(n1)
        rings.append([bm.verts.new(p + r * (math.cos(2 * math.pi * j / m) * n1 + math.sin(2 * math.pi * j / m) * n2)) for j in range(m)])
    for a_, b_ in zip(rings, rings[1:]):
        for j in range(m): bm.faces.new((a_[j], a_[(j + 1) % m], b_[(j + 1) % m], b_[j]))
    if caps: bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(name, bm, material, parent)


def prism(name, poly2d, x0, x1, material, parent=None, axis='X'):
    """extrude a 2-D polygon (in the (y, z) plane for axis X) from x0 to x1"""
    bm = bmesh.new(); vs = [bm.verts.new((x0, a, b)) for a, b in poly2d]; f = bm.faces.new(vs)
    ex = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(x1 - x0, 0, 0), verts=[v for v in ex['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj_from_bm(name, bm, material, parent, smooth=False)
    return o


def pleated_shade(name, r_bot, r_top, h, z0, material, parent, n=28, depth=0.006):
    bm = bmesh.new(); bot, top = [], []
    for i in range(2 * n):
        a = i * math.pi / n; k = 1.0 if i % 2 == 0 else 1.0 - depth / max(r_bot, 1e-3)
        bot.append(bm.verts.new((r_bot * k * math.cos(a), r_bot * k * math.sin(a), z0)))
        top.append(bm.verts.new((r_top * k * math.cos(a), r_top * k * math.sin(a), z0 + h)))
    for i in range(2 * n): bm.faces.new((bot[i], bot[(i + 1) % (2 * n)], top[(i + 1) % (2 * n)], top[i]))
    o = obj_from_bm(name, bm, material, parent, smooth=False); return solidify_apply(o, 0.0025)


def image(path, name):
    im = bpy.data.images.get(name)
    if im: return im
    im = bpy.data.images.load(path); im.name = name
    try: im.pack()
    except Exception as e: print('v8_nursery: could not pack', name, e)
    return im


def img_mat(name, img, rough=0.8, uv=True, scale=1.0, box_blend=0.25, tint=None, bump=0.0, sheen=0.0, vcol=None):
    """principled material from an image: UV (uv=True) or box-projected object coordinates; optional multiply tint / vertex tone"""
    full = PFX + name; m = bpy.data.materials.get(full)
    if m: return m
    m = bpy.data.materials.new(full); m.use_nodes = True; nt = m.node_tree; p = _P(m)
    p.inputs['Roughness'].default_value = rough
    if sheen and 'Sheen Weight' in p.inputs: p.inputs['Sheen Weight'].default_value = sheen
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs['UV' if uv else 'Object'], mp.inputs['Vector'])
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; t.interpolation = 'Cubic'
    if not uv: t.projection = 'BOX'; t.projection_blend = box_blend
    nt.links.new(mp.outputs['Vector'], t.inputs['Vector']); out = t.outputs['Color']
    if tint is not None:
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
        mx.inputs['B'].default_value = (*tint, 1); nt.links.new(out, mx.inputs['A']); out = mx.outputs['Result']
    if vcol:
        at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = vcol
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
        nt.links.new(out, mx.inputs['A']); nt.links.new(at.outputs['Color'], mx.inputs['B']); out = mx.outputs['Result']
    nt.links.new(out, p.inputs['Base Color'])
    if bump:
        b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump; b.inputs['Distance'].default_value = 0.001
        nt.links.new(t.outputs['Color'], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    return m


def wood(name, img_name, scale, tint=None, rough=0.5, fallback='#b08454'):
    im = bpy.data.images.get(img_name)
    if not im: return mat(name, fallback, rough=rough, noise_var=0.3)
    return img_mat(name, im, rough=rough, uv=False, scale=scale, tint=tint)


def oak(): return wood('oak natural', 'oak_veneer_01_diff_2k.jpg', 1.2, tint=(1.0, 0.93, 0.80), rough=0.55)
def walnut(): return wood('walnut satin', 'walnut_veneer_diff_2k.jpg', 1.4, tint=(1.25, 1.10, 0.95), rough=0.38, fallback='#5a3a24')
def brass():
    """shared 'Antique brass' (STYLE.md): warm brass with darker patina in noise-driven patches, varied roughness"""
    m = bpy.data.materials.get('Antique brass')
    if m: return m
    m = bpy.data.materials.new('Antique brass'); m.use_nodes = True; nt = m.node_tree; p = _P(m)
    p.inputs['Metallic'].default_value = 1.0
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 18; n.inputs['Detail'].default_value = 6
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); e = ramp.color_ramp.elements
    e[0].position = 0.30; e[0].color = (*srgb('#6c5228'), 1); e[1].position = 0.72; e[1].color = (*srgb('#a9864a'), 1)
    nt.links.new(n.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], p.inputs['Base Color'])
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.50; rr.inputs['To Max'].default_value = 0.36
    nt.links.new(n.outputs['Fac'], rr.inputs['Value']); nt.links.new(rr.outputs['Result'], p.inputs['Roughness'])
    return m
def sage():
    """shared 'Sage paint' (STYLE.md #9caf94-#a3b39b; #9db095 so shaded areas keep G > R): satin eggshell with faint brush texture and roughness variation"""
    m = bpy.data.materials.get('Sage paint')
    if m: return m
    m = bpy.data.materials.new('Sage paint'); m.use_nodes = True; nt = m.node_tree; p = _P(m)
    p.inputs['Base Color'].default_value = (*srgb('#9db095'), 1)
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 6; n.inputs['Detail'].default_value = 4
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 0.06
    mx.inputs['A'].default_value = (*srgb('#9db095'), 1); nt.links.new(n.outputs['Color'], mx.inputs['B']); nt.links.new(mx.outputs['Result'], p.inputs['Base Color'])
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.38; rr.inputs['To Max'].default_value = 0.55
    nt.links.new(n.outputs['Fac'], rr.inputs['Value']); nt.links.new(rr.outputs['Result'], p.inputs['Roughness'])
    w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'Z'; w.inputs['Scale'].default_value = 90; w.inputs['Distortion'].default_value = 6
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.04; b.inputs['Distance'].default_value = 0.0005
    nt.links.new(tc.outputs['Object'], w.inputs['Vector']); nt.links.new(w.outputs['Fac'], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    return m
def linen_cream(): return mat('linen cream', '#ece4d5', rough=0.9, sheen=0.45, bump=(320, 0.18), noise_var=0.05)


def place(o, loc, yaw=0.0):
    o.location = loc; o.rotation_euler = (0, 0, yaw); return o


# ---------------------------------------------------------------- removal
def _family(o):
    out, st = [], [o]
    while st:
        q = st.pop(); out.append(q); st.extend(q.children)
    return out


def remove_old():
    bpy.context.view_layer.update(); lamp_pts = []
    for rn in REMOVE_ROOTS:
        r = bpy.data.objects.get(rn)
        if not r: print('v8_nursery: not found (skipped)', rn); continue
        for o in _family(r):
            if o.type == 'MESH' and ('bulb' in o.name.lower() or 'lamp' in rn.lower()):
                lamp_pts.append(sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector()) / 8)
        for o in reversed(_family(r)):
            LOG['removed'].append(o.name); bpy.data.objects.remove(o, do_unlink=True)
    for o in list(bpy.data.objects):     # point lights that sat in the removed table lamps (Lamp 14 / 15 / 16 in v5)
        if o.type != 'LIGHT' or o.name.startswith(PFX): continue
        p = o.matrix_world.translation
        if X0 < p.x < X1 and Y0 < p.y < Y1 and any((p - b).length < 0.2 for b in lamp_pts):
            LOG['removed'].append(o.name); bpy.data.objects.remove(o, do_unlink=True)


# ---------------------------------------------------------------- floor
def clip_to_room(bm, e=0.002):
    """clip a floor bmesh to the room's real inner faces (2 mm inside, nothing in a wall): X0, the east face (with the notch round the
    v8_wallfix RCC section on the east strip), Y0 and the north face YN"""
    for co, no in (((X0 + e, 0, 0), (-1, 0, 0)), ((X1 - e, 0, 0), (1, 0, 0)), ((0, Y0 + e, 0), (0, -1, 0)), ((0, YN - e, 0), (0, 1, 0))):
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=co, plane_no=no, clear_outer=True)
    if EAST[0] < X1 - 1e-4:
        xe, ye = EAST[0] - e, EAST[1] + e
        for co, no in (((xe, 0, 0), (1, 0, 0)), ((0, ye, 0), (0, 1, 0))):
            bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=co, plane_no=no, clear_outer=False)
        dead = [f for f in bm.faces if f.calc_center_median().x > xe and f.calc_center_median().y < ye]
        bmesh.ops.delete(bm, geom=dead, context='FACES')


def make_floor():
    """herringbone oak: 0.09 x 0.45 planks, two staircases rotated 45 deg, clipped to the room; dark base under the joints"""
    R = new_root('Herringbone floor'); w, n = 0.09, 5; L = n * w; rnd = random.Random(21)
    im = bpy.data.images.get('oak_veneer_01_diff_2k.jpg') or bpy.data.images.get('oak_wood_planks_diff_2k.jpg')
    m = img_mat('herringbone oak', im, rough=0.5, uv=True, scale=1.0, tint=(1.0, 0.94, 0.84), vcol='tone') if im else mat('herringbone oak', '#b48a5c', rough=0.5)
    base = mat('floor joint', '#3a2a1e', rough=0.8)
    bm0 = bmesh.new(); bmesh.ops.create_grid(bm0, x_segments=1, y_segments=1, size=0.5)
    bmesh.ops.scale(bm0, vec=(X1 - X0, Y1 - Y0, 1), verts=bm0.verts); bmesh.ops.translate(bm0, vec=((X0 + X1) / 2, (Y0 + Y1) / 2, 0.0015), verts=bm0.verts)
    clip_to_room(bm0)
    obj_from_bm('Herringbone joint base', bm0, base, R, smooth=False)
    cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2; rot = Matrix.Rotation(math.radians(45), 2)
    bm = bmesh.new(); uvl = bm.loops.layers.uv.verify(); tone = bm.loops.layers.float_color.new('tone'); g = 0.0008
    for r in range(-16, 17):
        for k in range(-40, 41):
            ox, oy = -2 * n * r * w + k * w, k * w
            for (x, y, ww, hh) in ((ox, oy, L, w), (ox + L, oy + (1 - n) * w, w, L)):
                corners = [(x + g, y + g), (x + ww - g, y + g), (x + ww - g, y + hh - g), (x + g, y + hh - g)]
                wc = [rot @ Vector(c) for c in corners]; wc = [Vector((cx + c.x, cy + c.y)) for c in wc]
                if max(c.x for c in wc) < X0 or min(c.x for c in wc) > X1 or max(c.y for c in wc) < Y0 or min(c.y for c in wc) > Y1: continue
                vs = [bm.verts.new((c.x, c.y, FZ)) for c in wc]; f = bm.faces.new(vs)
                u0, v0 = rnd.uniform(0, 0.5), rnd.uniform(0, 0.5); horiz = ww > hh; tcol = rnd.uniform(0.86, 1.08)
                tc = (tcol, tcol * rnd.uniform(0.97, 1.0), tcol * rnd.uniform(0.93, 1.0), 1.0)
                for l, (px, py) in zip(f.loops, corners):
                    a, b = (px - x, py - y) if horiz else (py - y, px - x)
                    l[uvl].uv = (u0 + b, v0 + a); l[tone] = tc        # plank length along image v (grain)
    clip_to_room(bm)
    o = obj_from_bm('Herringbone planks', bm, m, R, smooth=False)
    return R


# ---------------------------------------------------------------- walls: mural, wainscot, crown
def _wall_pt(wall, s, off):
    _, (ox, oy), (dx, dy), (nx, ny), *_ = wall
    return ox + dx * s + nx * off, oy + dy * s + ny * off


def _intervals(wall, zlo, zhi):
    """split the wall into s-intervals with their usable z range (openings cut where they overlap zlo..zhi)"""
    L, holes = wall[4], wall[6]; cuts = sorted({0.0, L} | {a for a, b, h in holes} | {b for a, b, h in holes})
    out = []
    for a, b in zip(cuts, cuts[1:]):
        if b - a < 1e-4: continue
        m_ = (a + b) / 2; z0 = zlo
        for ha, hb, hz in holes:
            if ha <= m_ <= hb: z0 = max(z0, hz)
        if z0 < zhi: out.append((a, b, z0, zhi))
    return out


def knob(name, p, parent, out=(-1, 0, 0), d=0.028):
    """antique-brass mushroom knob, diameter d, standing off a face at p in direction `out`"""
    br = brass(); o = Vector(out); R = new_root(name); R.parent = parent
    R.matrix_basis = Matrix.Translation(p) @ o.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    cyl(name + ' rose', d * 0.36, 0.003, (0, 0, 0.0015), br, R, segs=24, bevel=0.001)
    cyl(name + ' stem', d * 0.2, 0.014, (0, 0, 0.010), br, R, r_top=d * 0.16, segs=20)
    sphere(name + ' cap', d / 2, (0, 0, 0.017 + d * 0.16), br, R, scale=(1, 1, 0.62), segs=24)
    return R


def rail(name, wall, s0, s1, prof, material, parent, mitre=(False, False)):
    """moulding along a wall from s0 to s1; prof = [(d off the wall, z), ...] (closed by the wall); ends capped square (stops at
    openings / casings) or mitred at 45 deg where the run meets an inside room corner (mitre = (at s0, at s1))"""
    bm = bmesh.new(); rings = []
    for s, sg_, mt in ((s0, 1, mitre[0]), (s1, -1, mitre[1])):
        rings.append([bm.verts.new((*_wall_pt(wall, s + (sg_ * d if mt else 0.0), d), z)) for d, z in prof])
    n = len(prof)
    for j in range(n): bm.faces.new((rings[0][j], rings[0][(j + 1) % n], rings[1][(j + 1) % n], rings[1][j]))
    bm.faces.new(rings[0]); bm.faces.new(list(reversed(rings[1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(name, bm, material, parent, smooth=False)


OGEE = [(0.0, 0.905), (0.016, 0.905), (0.016, 0.912), (0.022, 0.912), (0.029, 0.916), (0.035, 0.922), (0.039, 0.930), (0.040, 0.939),
        (0.038, 0.946), (0.033, 0.951), (0.028, 0.955), (0.026, 0.960), (0.026, DADO), (0.0, DADO)]
BASE = [(0.0, 0.0), (0.024, 0.0), (0.024, 0.097), (0.021, 0.100), (0.0, 0.100)]
CASING = 0.07                                    # teak architrave width at the passage door


def make_walls():
    R = new_root('Wall treatment')
    swap = os.path.join(HERE, 'v8_nursery_mural.png')          # drop-in replacement (u = wall-chain metres, z 0.90..2.90)
    mpath = swap if os.path.exists(swap) else os.path.join(HERE, 'v8_nursery_mural.jpg')
    mural_img = image(mpath, os.path.basename(mpath))
    mm = img_mat('mural', mural_img, rough=0.8, uv=True, bump=0.03)
    sg = sage()
    plaster = get_mat('Plaster Paint Bedroom 1', mat('plaster cream', '#efe7d8', rough=0.9))
    teakm = wood('teak architrave', 'teak_veneer_diff_2k.jpg', 1.3, tint=(0.95, 0.80, 0.66), rough=0.45, fallback='#8a5a30')
    bx0, bx1, bh = BATH_DOOR
    for nm, (a, b, za, zb) in (('left', (X0, bx0, 0.0, CEIL)), ('over door', (bx0, bx1, bh, CEIL)), ('jamb', (bx1, bx1 + 0.021, 0.0, CEIL))):
        box(f'North backing {nm}', (b - a, Y1 - YN, zb - za), ((a + b) / 2, (YN + Y1) / 2, (za + zb) / 2), plaster, R, bevel=0.0)
    for wall in WALLS:
        name, (ox, oy), (dx, dy), (nx, ny), L, u0, holes = wall
        for k, (a, b, z0, z1) in enumerate(_intervals(wall, DADO - 0.01, 2.80)):
            bm = bmesh.new(); uvl = bm.loops.layers.uv.verify(); vs = []
            for s, z in ((a, z0), (b, z0), (b, z1), (a, z1)):
                x, y = _wall_pt(wall, s, 0.003); vs.append((bm.verts.new((x, y, z)), ((u0 + s) / CHAIN_LEN, (z - 0.90) / 2.0)))
            f = bm.faces.new([v for v, _ in vs])
            if f.normal.dot(Vector((nx, ny, 0))) < 0: f.normal_flip()
            for l in f.loops: l[uvl].uv = next(uv for v, uv in vs if v == l.vert)
            obj_from_bm(f'Mural {name}{k}', bm, mm, R, smooth=False)
        # wainscot runs stop at the casing on the passage door, at the lining on the other openings
        cas = [(a - CASING, b + CASING, h) for a, b, h in holes] if name == 'S' else holes
        w2 = (name, (ox, oy), (dx, dy), (nx, ny), L, u0, cas)
        for k, (a, b, z0, z1) in enumerate(_intervals(w2, 0.0, DADO)):
            if z0 > 0.0: continue
            ln = b - a; mid = (a + b) / 2
            def wbox(nm_, along, depth, zlo, zhi, s_mid, off, bev=0.002, material=sg):
                x, y = _wall_pt(wall, s_mid, off)
                size = (along, depth, zhi - zlo) if dy == 0 else (depth, along, zhi - zlo)
                return box(nm_, size, (x, y, (zlo + zhi) / 2), material, R, bevel=bev)
            wbox(f'Wainscot panel {name}{k}', ln, 0.014, 0.106, 0.905, mid, 0.007, 0.0)
            mt = (a < 1e-4 and name != 'N', b > L - 1e-4 and name != 'E')    # inside room corners (N starts / E ends at the joinery)
            rail(f'Wainscot ogee cap {name}{k}', wall, a, b, OGEE, sg, R, mitre=mt)
            grain_uv(rail(f'Wainscot base rail {name}{k}', wall, a, b, BASE, old_teak_uv(), R, mitre=mt), 1.5, seed=k + 3)   # 100 mm old-teak skirting
            nb = max(1, round((ln - 0.1) / 0.8)); bw = (ln - 0.10 * (nb + 1)) / nb
            if bw < 0.18: continue
            for j in range(nb):
                s0 = a + 0.10 + j * (bw + 0.10); s1 = s0 + bw; zl, zh = 0.21, 0.80; t = 0.018
                wbox(f'Wainscot frame {name}{k}.{j} b', bw, 0.01, zl, zl + t, (s0 + s1) / 2, 0.019, 0.003)
                wbox(f'Wainscot frame {name}{k}.{j} t', bw, 0.01, zh - t, zh, (s0 + s1) / 2, 0.019, 0.003)
                wbox(f'Wainscot frame {name}{k}.{j} l', t, 0.01, zl + t, zh - t, s0 + t / 2, 0.019, 0.003)
                wbox(f'Wainscot frame {name}{k}.{j} r', t, 0.01, zl + t, zh - t, s1 - t / 2, 0.019, 0.003)
        if name == 'S':        # teak architrave round the passage opening (covers the plaster edge where mural + wainscot stop)
            for a, b, h in holes:
                for nm2, (s0, s1, z0, z1) in (('L', (a - CASING, a, 0.0, h + CASING)), ('R', (b, min(b + CASING, L), 0.0, h + CASING)), ('head', (a, min(b + CASING, L), h, h + CASING))):
                    if s1 - s0 < 0.02: continue                    # jamb flush with the structural section: no casing room
                    x, y = _wall_pt(wall, (s0 + s1) / 2, 0.010)
                    grain_uv(box(f'Passage architrave {nm2}', (s1 - s0, 0.020, z1 - z0), (x, y, (z0 + z1) / 2), old_teak_uv(), R, bevel=0.003), 1.5)
    # skirting ends at the balcony jambs and the bath opening butt into 20 mm old-teak plinth blocks (no raw end grain)
    for wall in WALLS:
        if wall[0] not in ('W', 'N'): continue
        for a, b, h in wall[6]:
            for nm_, sm in (('a', a - 0.010), ('b', b + 0.010)):
                x, y = _wall_pt(wall, sm, 0.018); dx_ = wall[2][0]
                size = (0.030, 0.036, 0.125) if dx_ != 0 else (0.036, 0.030, 0.125)
                grain_uv(box(f'Skirting plinth block {wall[0]}{nm_}', size, (x, y, 0.0625), old_teak_uv(), R, bevel=0.002), 4.0)
    make_crown(R)
    return R


def make_crown(R):
    """matte painted ochre stepped cove crown (170 mm drop, three fillets) swept round the room, joinery and window wall included"""
    poly = [(X0, YN), (X0, Y0), (EAST[0], Y0), (EAST[0], JY), (JX, JY), (JX, YN)]
    prof = [(0.0, 2.73), (0.012, 2.73), (0.012, 2.742), (0.022, 2.742), (0.022, 2.752)]
    for i in range(1, 11):
        a = math.pi / 2 * i / 10; prof.append((0.022 + 0.080 * (1 - math.cos(a)), 2.752 + 0.080 * math.sin(a)))
    prof += [(0.102, 2.845), (0.112, 2.845), (0.112, 2.862), (0.122, 2.862), (0.122, 2.884), (0.117, 2.890), (0.117, CEIL), (0.0, CEIL)]
    n = len(poly); norms = []
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]; d = Vector((bx - ax, by - ay)).normalized(); norms.append(Vector((-d.y, d.x)))
    bm = bmesh.new(); rings = []
    for i in range(n):
        n0, n1 = norms[i - 1], norms[i]; v = Vector(poly[i])
        rings.append([bm.verts.new((v.x + ((n0 + n1) * d).x, v.y + ((n0 + n1) * d).y, z)) for d, z in prof])
    m = len(prof)
    for i in range(n):
        a_, b_ = rings[i], rings[(i + 1) % n]
        for j in range(m): bm.faces.new((a_[j], a_[(j + 1) % m], b_[(j + 1) % m], b_[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ochre = bpy.data.materials.get(PFX + 'crown ochre paint') or mat('crown ochre paint', '#c9a24a', rough=0.6, noise_var=0.03)
    obj_from_bm('Crown moulding', bm, ochre, R, smooth=False)


def pillow(name, w, h, t, material, parent, crease=0.0, sag=0.0, nu=22, nv=16, piping=None, knit=False, ears=False):
    """soft pillow in the local XZ plane (w along x, h along z, thickness t along y); crease = centre dip, sag = top droop;
    knit = real displaced chunky-knit V-stitch columns on both faces"""
    if knit: nu, nv = max(nu, 180), max(nv, 180)
    if ears: nu, nv = max(nu, 30), max(nv, 24)
    bm = bmesh.new(); front, back = {}, {}
    def pos(i, j, side):
        u = -1 + 2 * i / nu; v = -1 + 2 * j / nv
        if ears: f = max(0.0, 1 - abs(u) ** 2.4) ** 0.55 * max(0.0, 1 - abs(v) ** 2.4) ** 0.55
        else: f = max(0.0, (1 - abs(u) ** 6)) ** 0.5 * max(0.0, (1 - abs(v) ** 6)) ** 0.5
        y = side * t / 2 * f * (1 - crease * math.exp(-(u / 0.12) ** 2) * (1 - v * v))
        pinch = 0.10 if ears else 0.05
        x = u * w / 2 * (1 - pinch * (1 - v * v)); z = v * h / 2 * (1 - (pinch * 0.8 if ears else 0) * (1 - u * u)) - sag * (1 - u * u) * max(0.0, v) ** 2
        if knit and side != 0:      # chunky knit: paired V-stitch loops, ~16 mm lobes, 14 mm deep (see knit_h)
            y += side * 0.014 * min(1.0, f * 2.5) * (knit_h(x + 0.5, z + 0.5, 0.034, 0.026) - 0.3)
        return (x, y, z)
    border = lambda i, j: i in (0, nu) or j in (0, nv)
    for i in range(nu + 1):
        for j in range(nv + 1):
            front[i, j] = bm.verts.new(pos(i, j, -1))
            back[i, j] = front[i, j] if border(i, j) else bm.verts.new(pos(i, j, 1))
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((front[i, j], front[i + 1, j], front[i + 1, j + 1], front[i, j + 1]))
            bm.faces.new((back[i, j + 1], back[i + 1, j + 1], back[i + 1, j], back[i, j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj_from_bm(name, bm, material, parent)
    if piping:
        pts = [pos(i, 0, 0) for i in range(nu + 1)] + [pos(nu, j, 0) for j in range(1, nv + 1)] + [pos(i, nv, 0) for i in range(nu - 1, -1, -1)] + [pos(0, j, 0) for j in range(nv - 1, -1, -1)]
        p = tube(name + ' piping', pts, 0.0045, piping, parent, m=8)
        return o, p
    return o, None


def grain_uv(o, scale=1.6, seed=0):
    """per-face planar UVs with the wood grain (image v) along the part's longest axis, random offset per part"""
    me = o.data; uvl = me.uv_layers.new(name='grain') if not me.uv_layers else me.uv_layers[0]
    co = [v.co for v in me.vertices]
    if not co: return o
    lo = [min(c[i] for c in co) for i in range(3)]; hi = [max(c[i] for c in co) for i in range(3)]
    dims = [hi[i] - lo[i] for i in range(3)]; long_ax = max(range(3), key=lambda i: dims[i])
    rnd = random.Random(seed or hash(o.name) & 0xffff); ou, ov = rnd.uniform(0, 1), rnd.uniform(0, 1)
    for p in me.polygons:
        n = p.normal; nax = max(range(3), key=lambda i: abs(n[i]))
        axes = [i for i in range(3) if i != nax]
        va = long_ax if long_ax in axes else axes[1]; ua = axes[0] if axes[0] != va else axes[1]
        for li in p.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            uvl.data[li].uv = (ou + c[ua] * scale, ov + c[va] * scale)
    return o


def wood_uv(name, img_name, tint, rough=0.45, fallback='#8a5a30', ao_dirt=0.0):
    """image wood on the 'grain' UVs (see grain_uv), tinted to the species colour; optional AO darkening in recesses (wear)"""
    full = PFX + name; m = bpy.data.materials.get(full)
    if m: return m
    im = bpy.data.images.get(img_name)
    if not im: return mat(name, fallback, rough=rough, noise_var=0.3)
    m = img_mat(name, im, rough=rough, uv=True, scale=1.0, tint=tint, bump=0.02)
    if ao_dirt:
        nt = m.node_tree; p = _P(m); src = p.inputs['Base Color'].links[0].from_socket
        ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.02
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 1.0 - ao_dirt; mr.inputs['To Max'].default_value = 1.0
        nt.links.new(ao.outputs['AO'], mr.inputs['Value'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
        cv = nt.nodes.new('ShaderNodeCombineColor')
        for i in range(3): nt.links.new(mr.outputs['Result'], cv.inputs[i])
        nt.links.new(src, mx.inputs['A']); nt.links.new(cv.outputs['Color'], mx.inputs['B']); nt.links.new(mx.outputs['Result'], p.inputs['Base Color'])
    return m


def oak_uv(): return wood_uv('oak pale natural', 'oak_veneer_01_diff_2k.jpg', (0.873, 0.771, 0.569), rough=0.5, fallback='#c4a67a')   # true albedo: texture mean -> #c4a67a pale oak
def walnut_uv(): return wood_uv('walnut dark satin', 'walnut_veneer_diff_2k.jpg', (0.212, 0.116, 0.060), rough=0.35, fallback='#5f3e26')   # true albedo -> #5f3e26
def old_teak_uv(dirt=0.0): return wood_uv('old teak' + (' worn' if dirt else ''), 'teak_veneer_diff_2k.jpg', (0.283, 0.151, 0.074), rough=0.45, fallback='#7a4e2c', ao_dirt=dirt)
def linen_weave(name, hexcol, scale=420.0, strength=0.25):
    full = PFX + name; m = bpy.data.materials.get(full)
    if m: return m
    m = mat(name, hexcol, rough=0.9, sheen=0.4, noise_var=0.05); nt = m.node_tree; p = _P(m); tc = nt.nodes.new('ShaderNodeTexCoord')
    w1 = nt.nodes.new('ShaderNodeTexWave'); w1.wave_type = 'BANDS'; w1.bands_direction = 'X'; w1.inputs['Scale'].default_value = scale
    w2 = nt.nodes.new('ShaderNodeTexWave'); w2.wave_type = 'BANDS'; w2.bands_direction = 'Y'; w2.inputs['Scale'].default_value = scale
    w3 = nt.nodes.new('ShaderNodeTexWave'); w3.wave_type = 'BANDS'; w3.bands_direction = 'Z'; w3.inputs['Scale'].default_value = scale
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'; mx2 = nt.nodes.new('ShaderNodeMath'); mx2.operation = 'MULTIPLY'
    for w_ in (w1, w2, w3): w_.inputs['Distortion'].default_value = 1.5; nt.links.new(tc.outputs['Object'], w_.inputs['Vector'])
    nt.links.new(w1.outputs['Fac'], mx.inputs[0]); nt.links.new(w2.outputs['Fac'], mx.inputs[1]); nt.links.new(mx.outputs[0], mx2.inputs[0]); nt.links.new(w3.outputs['Fac'], mx2.inputs[1])
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = strength; b.inputs['Distance'].default_value = 0.0008
    nt.links.new(mx2.outputs[0], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    return m
def blockprint_mat(repeat_m=0.30):
    return img_mat('blockprint %.2f' % repeat_m, image(os.path.join(HERE, 'v8_nursery_blockprint.png'), 'v8_nursery_blockprint.png'),
                   rough=0.85, uv=False, scale=1.0 / repeat_m, sheen=0.4)
INDIGO, SAFFRON, PEACOCK = '#34477a', '#d39a35', '#2f6f78'   # TRUE albedos (STYLE render grade: 2700 K lamps, 3500 K camera WB; no pre-compensation)



def make_stacker(R, loc, s=1.0):
    """Channapatna lacquered wooden ring stacker (indigo / saffron / leaf green / peacock) on a turned peg"""
    cols = [INDIGO, SAFFRON, '#6f8f4e', PEACOCK, '#e0b04a']
    base = mat('lacquer ' + INDIGO, INDIGO, rough=0.25)
    x, y, z = loc
    cyl('Stacker base', 0.05 * s, 0.018 * s, (x, y, z + 0.009 * s), base, R, segs=40, bevel=0.004)
    cyl('Stacker peg', 0.008 * s, 0.13 * s, (x, y, z + 0.08 * s), mat('lacquer ' + SAFFRON, SAFFRON, rough=0.25), R, segs=16)
    zz = z + 0.018 * s
    for i, c in enumerate(cols):
        r = (0.045 - 0.006 * i) * s; t = 0.018 * s
        torus_arc(f'Stacker ring {i}', r * 0.72, t * 0.55, 0, 2 * math.pi, (x, y, zz + t * 0.55), mat('lacquer ' + c, c, rough=0.25), R, n=32, m=12, plane='XY')
        zz += t * 1.08
    sphere('Stacker top', 0.012 * s, (x, y, zz + 0.012 * s), mat('lacquer #c43f2f', '#b5552f', rough=0.25), R, segs=16)


def soft_box(name, size, loc, material, parent, bevel=0.03, sag=0.0, cuts=10, rot=None):
    """upholstered block with rounded edges and an optional dished top (sag, m)"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=cuts, use_grid_fill=True)
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > 1.2], offset=bevel, segments=3, affect='EDGES', clamp_overlap=True)
    if sag:
        for v in bm.verts:
            if v.co.z > size[2] / 2 - bevel * 1.5:
                v.co.z -= sag * max(0.0, 1 - (2 * v.co.x / size[0]) ** 2) * max(0.0, 1 - (2 * v.co.y / size[1]) ** 2)
    if rot is not None: bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rot, verts=bm.verts)
    bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
    return obj_from_bm(name, bm, material, parent)


def rounded_rect(cx, cy, w, d, r, z, n=6):
    pts = []
    for (sx, sy, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        ox, oy = cx + sx * (w / 2 - r), cy + sy * (d / 2 - r)
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n); pts.append((ox + r * math.cos(a), oy + r * math.sin(a), z))
    pts.append(pts[0]); return pts


def boucle_oat():
    """oatmeal boucle: looped-yarn voronoi bump + tonal variation, no white sheen"""
    full = PFX + 'boucle oatmeal'; m = bpy.data.materials.get(full)
    if m: return m
    m = mat('boucle oatmeal', '#d6c8b0', rough=0.95)
    nt = m.node_tree; p = _P(m); tc = next(n for n in nt.nodes if n.type == 'TEX_COORD')
    v = nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 220.0
    try: v.feature = 'SMOOTH_F1'
    except Exception: pass
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 70; n.inputs['Detail'].default_value = 4
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'
    nt.links.new(tc.outputs['Object'], v.inputs['Vector']); nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    nt.links.new(v.outputs['Distance'], add.inputs[0]); nt.links.new(n.outputs['Fac'], add.inputs[1])
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.7; b.inputs['Distance'].default_value = 0.003
    nt.links.new(add.outputs[0], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (*srgb('#bfae92'), 1); ramp.color_ramp.elements[1].color = (*srgb('#e2d6c2'), 1)
    nt.links.new(v.outputs['Distance'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], p.inputs['Base Color'])
    return m


def knit_throw(name, R, sec, y0, y1, material, fringe_mat, nfold=7, fold_amp=0.012, thick=0.010, fringe_len=0.06):
    """draped knit throw: a cross-section (x, z) polyline extruded along y with soft folds, solidified, with a fringe on the hanging end"""
    bm = bmesh.new(); rows = []; nj = 28
    for j in range(nj + 1):
        t = j / nj; y = y0 + (y1 - y0) * t
        rows.append([bm.verts.new((x + fold_amp * math.sin(t * math.pi * nfold) * (i / (len(sec) - 1)) ** 1.5,
                                   y + 0.006 * math.sin(i * 1.3 + j * 0.7), z)) for i, (x, z) in enumerate(sec)])
    for a_, b_ in zip(rows, rows[1:]):
        for i in range(len(sec) - 1): bm.faces.new((a_[i], a_[i + 1], b_[i + 1], b_[i]))
    o = obj_from_bm(name, bm, material, R); solidify_apply(o, thick, 0.0)
    bm = bmesh.new(); x_end, z_end = sec[-1]; x_pr, z_pr = sec[-2]
    d = Vector((x_end - x_pr, 0, z_end - z_pr)).normalized()
    for j in range(int((y1 - y0) / 0.011)):
        y = y0 + 0.006 + j * 0.011; t = (y - y0) / (y1 - y0)
        x = x_end + fold_amp * math.sin(t * math.pi * nfold); L = fringe_len * (0.85 + 0.3 * ((j * 37) % 10) / 10)
        p0 = Vector((x, y, z_end)); p1 = p0 + d * L
        tub = [p0 + (p1 - p0) * k / 4 for k in range(5)]
        rings = []
        for c in tub: rings.append([bm.verts.new(c + Vector((0.0022 * math.cos(2 * math.pi * q / 4), 0.0022 * math.sin(2 * math.pi * q / 4), 0))) for q in range(4)])
        for a_, b_ in zip(rings, rings[1:]):
            for q in range(4): bm.faces.new((a_[q], a_[(q + 1) % 4], b_[(q + 1) % 4], b_[q]))
    obj_from_bm(name + ' fringe', bm, fringe_mat, R)
    return o


def tame_sheen():
    """no white sheen haze on the package's fabrics: sheen tinted to the base colour and capped (white sheen greyed the indigo)"""
    for m in bpy.data.materials:
        if not m.name.startswith(PFX) or not m.use_nodes: continue
        p = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not p or 'Sheen Weight' not in p.inputs: continue
        if p.inputs['Sheen Weight'].default_value <= 0: continue
        p.inputs['Sheen Weight'].default_value = min(p.inputs['Sheen Weight'].default_value, 0.15)
        bc = p.inputs['Base Color']
        if bc.links: m.node_tree.links.new(bc.links[0].from_socket, p.inputs['Sheen Tint'])
        else: p.inputs['Sheen Tint'].default_value = bc.default_value
def make_joinery():
    R = new_root('Sage joinery'); sg = sage(); cream = mat('niche warm cream', '#efe3cb', rough=0.7)
    dark = mat('joinery plinth', '#8a9883', rough=0.6)
    xb, xf, xd = X1 - 0.002, JX + 0.02, JX                                    # 2 mm off the wall face (no coplanar contact)
    yab = max(1.36, EAST[1] + 0.004) if EAST[0] < X1 - 1e-4 else 1.36       # A/B split just north of the RCC section
    xbA = (EAST[0] if EAST[0] < X1 - 1e-4 else X1) - 0.002                             # section A backs onto the RCC face (no overlap)
    A, B, C_ = (JY, yab), (yab, 2.26), (2.26, YN)
    zt = CEIL
    def bx(nm, x0, x1, y0, y1, z0, z1, m_=sg, bev=0.002):
        return box(nm, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), m_, R, bevel=bev)
    grain_uv(bx('plinth skirting', xf - 0.012, xbA, JY + 0.01, A[1], FZ, 0.10, old_teak_uv(), 0.002), 1.5, seed=7)
    grain_uv(bx('plinth skirting BC', xf - 0.012, xb, A[1], YN, FZ, 0.10, old_teak_uv(), 0.002), 1.5, seed=8)
    bx('carcass A', xf, xbA, A[0], A[1], 0.09, zt, sg, 0.0025)
    bx('carcass C', xf, xb, C_[0], C_[1], 0.09, zt, sg, 0.0025)
    bx('carcass B low', xf, xb, B[0], B[1], 0.09, 0.86, sg, 0.0025)
    bx('carcass B top', xf, xb, B[0], B[1], 2.62, zt, sg, 0.0025)
    bx('niche back', xb - 0.05, xb, B[0], B[1], 0.86, 2.62, cream, 0.0)
    bx('niche side L', xf, xb - 0.05, B[0], B[0] + 0.02, 0.86, 2.62, cream, 0.0)
    bx('niche side R', xf, xb - 0.05, B[1] - 0.02, B[1], 0.86, 2.62, cream, 0.0)
    bx('niche ceiling', xf, xb - 0.05, B[0], B[1], 2.60, 2.62, cream, 0.0)
    bx('counter', JX - 0.02, xbA, JY, A[1], 0.86, 0.90, sg, 0.004)
    bx('counter BC', JX - 0.02, xb, A[1], YN, 0.86, 0.90, sg, 0.004)
    bx('side panel', JX - 0.01, xbA, JY - 0.012, JY, 0.09, zt, sg, 0.0025)
    for nm, (a, b, za, zb) in (('b', (JX + 0.08, xbA - 0.08, 0.30, 0.318)), ('t', (JX + 0.08, xbA - 0.08, 2.45, 2.468)),
                               ('l', (JX + 0.08, JX + 0.098, 0.318, 2.45)), ('r', (xbA - 0.098, xbA - 0.08, 0.318, 2.45))):
        bx(f'side frame {nm}', a, b, JY - 0.022, JY - 0.012, za, zb, sg, 0.002)
    for nm, (y0, y1) in (('A', A), ('B', B), ('C', C_)):
        for j, (za, zb) in enumerate(((0.10, 0.465), (0.485, 0.845))):
            bx(f'drawer {nm}{j}', xd, xf, y0 + 0.012, y1 - 0.012, za, zb, sg, 0.005)
            for kk in ((0.5,) if (y1 - y0) < 0.85 else (0.3, 0.7)):
                knob(f'drawer knob {nm}{j}.{kk}', Vector((xd - 0.010, y0 + (y1 - y0) * kk, (za + zb) / 2)), R)
            for nm2, (a, b, c, d) in (('b', (y0 + 0.08, y1 - 0.08, za + 0.06, za + 0.074)), ('t', (y0 + 0.08, y1 - 0.08, zb - 0.074, zb - 0.06)),
                                      ('l', (y0 + 0.08, y0 + 0.094, za + 0.074, zb - 0.074)), ('r', (y1 - 0.094, y1 - 0.08, za + 0.074, zb - 0.074))):
                bx(f'drawer frame {nm}{j}{nm2}', xd - 0.008, xd, a, b, c, d, sg, 0.0028)
    for nm, (y0, y1), ky in (('A', A, A[1] - 0.07), ('C', C_, C_[0] + 0.07)):
        za, zb = 0.92, 2.72
        bx(f'door {nm}', xd, xf, y0 + 0.012, y1 - 0.012, za, zb, sg, 0.005)
        for pz0, pz1 in ((za + 0.10, za + 0.95), (za + 1.05, zb - 0.10)):
            for nm2, (a, b, c, d) in (('b', (y0 + 0.09, y1 - 0.09, pz0, pz0 + 0.018)), ('t', (y0 + 0.09, y1 - 0.09, pz1 - 0.018, pz1)),
                                      ('l', (y0 + 0.09, y0 + 0.108, pz0 + 0.018, pz1 - 0.018)), ('r', (y1 - 0.108, y1 - 0.09, pz0 + 0.018, pz1 - 0.018))):
                bx(f'door frame {nm}{pz0:.2f}{nm2}', xd - 0.01, xd, a, b, c, d, sg, 0.0028)
        knob(f'door knob {nm}', Vector((xd - 0.010, ky, 1.30)), R, d=0.030)
    ya, yb = B[0], B[1]; r = 0.37; yc = (ya + yb) / 2; zs = 2.18
    bx('niche pillar L', xd, xf, ya, yc - r, 0.90, zs, sg, 0.002)
    bx('niche pillar R', xd, xf, yc + r, yb, 0.90, zs, sg, 0.002)
    span = [(ya, zs), (ya, zt), (yb, zt), (yb, zs)] + [(yc + r * math.cos(a), zs + r * math.sin(a)) for a in [math.pi * i / 32 for i in range(33)]]
    prism('niche arch spandrel', span, xd, xf, sg, R)
    arc = [(xd - 0.004, yc + (r - 0.006) * math.cos(a), zs + (r - 0.006) * math.sin(a)) for a in [math.pi * i / 40 for i in range(41)]]
    tube('niche arch bead', [(xd - 0.004, yc + r - 0.006, 0.90)] + arc + [(xd - 0.004, yc - r + 0.006, 0.90)], 0.008, sg, R, m=8)
    # sage shelves with a 25 mm nosing; LED in a routed channel behind a 10 mm lip, opal diffuser facing down (even wash, no streak)
    opal = mat('LED opal diffuser', '#fff1dc', rough=0.5); P = _P(opal)
    if 'Emission Color' in P.inputs: P.inputs['Emission Color'].default_value = (*WARM, 1); P.inputs['Emission Strength'].default_value = 0.5
    for k, z in enumerate((1.30, 1.70, 2.10)):
        bx(f'niche shelf {k}', xf + 0.01, xb - 0.05, ya + 0.02, yb - 0.02, z - 0.015, z + 0.010, sg, 0.002)
        bx(f'niche shelf nosing {k}', xf - 0.006, xf + 0.012, ya + 0.02, yb - 0.02, z - 0.025, z + 0.010, sg, 0.003)
        bx(f'niche LED channel {k}', xf + 0.012, xf + 0.032, ya + 0.04, yb - 0.04, z - 0.020, z - 0.015, opal, 0.0)
    bx('niche top nosing', xf - 0.006, xf + 0.012, ya + 0.02, yb - 0.02, 2.575, 2.60, sg, 0.003)
    bx('niche LED channel top', xf + 0.012, xf + 0.032, ya + 0.04, yb - 0.04, 2.595, 2.60, opal, 0.0)
    for k, z in enumerate((1.275, 1.675, 2.075, 2.59)):
        ld = bpy.data.lights.new(f'{PFX}niche wash {k}', 'AREA'); ld.shape = 'RECTANGLE'; ld.size = 0.40; ld.size_y = 0.78
        ld.energy = 2.3; ld.color = WARM
        lo = bpy.data.objects.new(f'{PFX}niche wash {k}', ld); _link(lo); lo.parent = R; lo.location = ((xf + xb - 0.05) / 2, yc, z)
        try: lo.visible_camera = False; lo.visible_glossy = False
        except Exception: pass
        LOG['created'].append(lo.name)
    # styling: one larger piece per shelf. counter: stacker + teddy; shelf 1: books (indigo 240 standing, saffron leaning, sage pair
    # flat under the elephant); shelf 2: trailing plant in a 200 mm terracotta pot; shelf 3: 260 mm seagrass basket of muslin rolls
    make_stacker(R, (-3.86, yc + 0.20, 0.90), 1.7)
    t = new_root('Niche teddy'); t.parent = R; place(t, (-3.88, yc - 0.12, 0.90), -math.pi / 2 + 0.25); make_bear(t, (0, 0, 0), 1.35, '#c9a27c')
    bk = lambda c: mat('book ' + c, c, rough=0.7)
    box('Niche book indigo', (0.17, 0.034, 0.24), (-3.84, yc - 0.20, 1.31 + 0.12), bk('#1c3888'), R, bevel=0.003)
    box('Niche book saffron', (0.15, 0.028, 0.20), (-3.84, yc - 0.17, 1.31 + 0.098), bk('#d39a35'), R, bevel=0.003, rot=Matrix.Rotation(math.radians(-14), 3, 'X'))
    box('Niche book sage', (0.22, 0.16, 0.030), (-3.84, yc + 0.12, 1.31 + 0.015), bk('#a9b796'), R, bevel=0.003)
    box('Niche book cream', (0.20, 0.15, 0.024), (-3.845, yc + 0.12, 1.34 + 0.012), bk('#e6d9bd'), R, bevel=0.003, rot=Matrix.Rotation(0.12, 3, 'Z'))
    b2 = new_root('Niche wooden elephant'); b2.parent = R; place(b2, (-3.86, yc + 0.12, 1.364), -math.pi / 2); make_wood_elephant(b2, 1.25)
    # string-of-pearls in a terracotta pot set forward on the middle shelf: 7 irregular strands (160..450 mm) spill over the rim,
    # lie on the shelf and the longer ones curl over the nosing lip and hang in front of it; nothing passes through wood
    pot = mat('terracotta pot', '#b0603a', rough=0.75, noise_var=0.12); soil = mat('potting soil', '#3b2a1e', rough=0.95)
    px_, py_, zsh = -3.95, yc + 0.05, 1.71
    cyl('Niche plant pot', 0.085, 0.17, (px_, py_, zsh + 0.085), pot, R, r_top=0.10, segs=36, bevel=0.006)
    cyl('Niche plant pot rim', 0.104, 0.025, (px_, py_, zsh + 0.17), pot, R, segs=36, bevel=0.004)
    cyl('Niche plant soil', 0.094, 0.01, (px_, py_, zsh + 0.172), soil, R, segs=36)
    greens = [mat('pearl leaf ' + c, c, rough=0.45, subsurf=0.1) for c in ('#5f8a6a', '#6f8a4a', '#86964a')]; stem = mat('pearl stem', '#5b6b3a', rough=0.6); rnd = random.Random(11)
    lip_x = xf - 0.006 - 0.009; z_on = zsh + 0.0045; z_rim = zsh + 0.183
    def pearls(name, path):
        tube(name + ' stem', path, 0.0013, stem, R, m=5)
        acc = 0.0; nxt = 0.0
        for a_, b_ in zip(path, path[1:]):
            seg = (b_ - a_).length
            while nxt <= acc + seg:
                q = a_ + (b_ - a_) * ((nxt - acc) / seg if seg else 0); r_ = rnd.uniform(0.0025, 0.0045)
                pz = q.z + (r_ - 0.0045 + 0.0012 if q.z < z_on + 0.002 else rnd.uniform(-0.002, 0.002))
                o_ = sphere(name + f' pearl {nxt:.3f}', r_, (q.x, q.y + rnd.uniform(-0.003, 0.003), pz), rnd.choice(greens), R, scale=(1, 1, 1.0), segs=10)
                tip = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.3, 1))).normalized()          # tiny pointed tip
                tube(name + f' tip {nxt:.3f}', [Vector(o_.data.vertices[0].co) * 0 + Vector((q.x, q.y, pz)) + tip * r_ * 0.6, Vector((q.x, q.y, pz)) + tip * r_ * 1.45], r_ * 0.28, o_.data.materials[0], R, m=5)
                nxt += rnd.uniform(0.008, 0.015)
            acc += seg
    for k, L in enumerate((0.16, 0.21, 0.26, 0.30, 0.34, 0.41, 0.45)):
        th = math.pi + rnd.uniform(-1.0, 1.0); d_ = Vector((math.cos(th), math.sin(th), 0))
        p0 = Vector((px_, py_, z_rim)) + d_ * 0.095; path = [p0.copy()]; left = L; p = p0.copy()
        for t in range(1, 6):                                       # over the rim and down the pot side onto the shelf
            a = math.pi / 2 * t / 5; q = Vector((px_, py_, 0)) + d_ * (0.103 + 0.03 * math.sin(a)); q.z = z_rim - (z_rim - z_on) * (1 - math.cos(a))
            left -= (q - p).length; path.append(q); p = q
        hd = Vector((-1.0, rnd.uniform(-0.5, 0.5) + 0.6 * d_.y, 0)).normalized()
        while left > 0.0 and p.x > lip_x + 0.002:                   # along the shelf toward the lip, wandering
            hd = (hd + Vector((0, rnd.uniform(-0.25, 0.25), 0))).normalized(); q = p + hd * 0.02
            q.y = min(max(q.y, ya + 0.04), yb - 0.04); q.z = z_on; q.x = max(q.x, lip_x)
            left -= (q - p).length; path.append(q); p = q
        if left > 0.02:                                             # over the nosing and hanging in front of it
            for t in range(1, 5):
                a = math.pi / 2 * t / 4; q = Vector((lip_x - 0.012 * math.sin(a), p.y, z_on - 0.012 * (1 - math.cos(a)) - 0.004 * t))
                left -= (q - path[-1]).length; path.append(q)
            p = path[-1]; sw_ = rnd.uniform(-1, 1)
            while left > 0.0:
                q = Vector((p.x - 0.0015 * abs(sw_), p.y + 0.006 * sw_, p.z - 0.02)); sw_ = 0.75 * sw_ + rnd.uniform(-0.5, 0.5)
                left -= 0.02; path.append(q); p = q
        pearls(f'Niche plant strand {k}', path)
    for k in range(60):                                             # pearl mound on the soil
        a = rnd.uniform(0, 2 * math.pi); r_ = rnd.uniform(0, 0.085)
        sphere(f'Niche plant crown pearl {k}', rnd.uniform(0.003, 0.0045), (px_ + r_ * math.cos(a), py_ + r_ * math.sin(a), zsh + 0.186 + rnd.uniform(0, 0.02)), rnd.choice(greens), R, segs=10)
    make_basket('Niche basket', R, (-3.85, yc, 2.11), 0.24, 0.26, 0.20, col='#b08a55', handles=True,
                fill=[('roll', '#f1ead9'), ('roll', '#c9d3c0'), ('roll', '#f1ead9')])
    return R


def make_wood_elephant(R, s=1.0):
    """small turned-and-carved oak elephant on four wheels (pull toy), ~0.17 m long, facing -Y"""
    T = oak(); dark = mat('toy eye', '#2b2420', rough=0.4)
    box('Toy elephant base', (0.07 * s, 0.15 * s, 0.012 * s), (0, 0, 0.02 * s), T, R, bevel=0.003)
    for sx in (-1, 1):
        for sy in (-1, 1): cyl(f'Toy elephant wheel {sx:+d}{sy:+d}', 0.016 * s, 0.008 * s, (sx * 0.04 * s, sy * 0.05 * s, 0.016 * s), T, R, axis='X', segs=20, bevel=0.002)
    sphere('Toy elephant body', 0.05 * s, (0, 0.01 * s, 0.085 * s), T, R, scale=(0.8, 1.25, 0.95), segs=24)
    for sx in (-1, 1): cyl(f'Toy elephant leg {sx:+d}', 0.013 * s, 0.05 * s, (sx * 0.022 * s, -0.025 * s, 0.045 * s), T, R, segs=16)
    for sx in (-1, 1): cyl(f'Toy elephant hind leg {sx:+d}', 0.013 * s, 0.05 * s, (sx * 0.022 * s, 0.045 * s, 0.045 * s), T, R, segs=16)
    sphere('Toy elephant head', 0.036 * s, (0, -0.06 * s, 0.115 * s), T, R, segs=24)
    for sx in (-1, 1):
        sphere(f'Toy elephant ear {sx:+d}', 0.03 * s, (sx * 0.035 * s, -0.05 * s, 0.118 * s), T, R, scale=(0.25, 0.8, 1.0), segs=16)
        sphere(f'Toy elephant eye {sx:+d}', 0.004 * s, (sx * 0.02 * s, -0.087 * s, 0.128 * s), dark, R, segs=8)
    tube('Toy elephant trunk', [(0, -0.088 * s, 0.11 * s), (0, -0.105 * s, 0.085 * s), (0, -0.108 * s, 0.06 * s), (0, -0.098 * s, 0.045 * s)], 0.009 * s, T, R, m=10)
    return R


def make_crib(loc, yaw):
    """pale natural-oak crib 1.40 x 0.78: arched long-side rails, slats, under-drawer; per-part grain UVs, micro-bevels"""
    R = new_root('Crib', loc, yaw); T = oak_uv(); W, D, ps = 1.40, 0.78, 0.06; parts = []
    def arch_z(x): return 0.93 + 0.13 * math.cos(math.pi * x / (W - ps)) ** 1.5 if abs(x) < (W - ps) / 2 else 0.93
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(box(f'Crib post {sx:+d}{sy:+d}', (ps, ps, 0.97), (sx * (W - ps) / 2, sy * (D - ps) / 2, 0.485), T, R, bevel=0.006))
            parts.append(sphere(f'Crib post cap {sx:+d}{sy:+d}', 0.034, (sx * (W - ps) / 2, sy * (D - ps) / 2, 0.975), T, R, scale=(1, 1, 0.55)))
    xs = [-(W - ps) / 2 + (W - ps) * i / 30 for i in range(31)]
    for sy in (-1, 1):
        y = sy * (D - ps) / 2
        parts.append(tube(f'Crib arched rail {sy:+d}', [(x, y, arch_z(x)) for x in xs], 0.024, T, R, m=12))
        parts.append(box(f'Crib bottom rail {sy:+d}', (W - ps, 0.045, 0.06), (0, y, 0.30), T, R, bevel=0.004))
    for sx in (-1, 1):
        parts.append(box(f'Crib end top rail {sx:+d}', (0.045, D - ps, 0.06), (sx * (W - ps) / 2, 0, 0.90), T, R, bevel=0.005))
        parts.append(box(f'Crib end bottom rail {sx:+d}', (0.045, D - ps, 0.06), (sx * (W - ps) / 2, 0, 0.30), T, R, bevel=0.004))
    for i in range(15):
        x = -(W - ps) / 2 + (W - ps) * (i + 0.5) / 15
        for sy in (-1, 1): parts.append(box(f'Crib slat {i}{sy:+d}', (0.03, 0.022, arch_z(x) - 0.34), (x, sy * (D - ps) / 2, (0.33 + arch_z(x) - 0.01) / 2), T, R, bevel=0.004))
    for i in range(7):
        y = -(D - ps) / 2 + (D - ps) * (i + 0.5) / 7
        for sx in (-1, 1): parts.append(box(f'Crib end slat {i}{sx:+d}', (0.022, 0.03, 0.54), (sx * (W - ps) / 2, y, 0.60), T, R, bevel=0.004))
    parts.append(box('Crib drawer front', (W - ps - 0.02, 0.024, 0.19), (0, -(D - ps) / 2 - 0.004, 0.155), T, R, bevel=0.003))
    parts.append(box('Crib drawer back panel', (W - ps - 0.02, 0.02, 0.19), (0, (D - ps) / 2, 0.155), T, R, bevel=0.003))
    parts.append(box('Crib drawer box', (W - ps - 0.06, D - ps - 0.06, 0.15), (0, 0, 0.135), T, R, bevel=0.003))
    parts.append(box('Crib base', (W - ps - 0.02, D - ps - 0.02, 0.025), (0, 0, 0.3425), T, R, bevel=0.003))
    for i, o in enumerate(parts): grain_uv(o, 5.1, seed=i + 1)          # grain figure at a believable size (3x)
    for sx in (-0.3, 0.3): knob(f'Crib drawer knob {sx:+.1f}', Vector((sx, -(D - ps) / 2 - 0.016, 0.16)), R, out=(0, -1, 0), d=0.026)
    # fitted cotton sheet: indigo-on-cream ticking stripe (stripes along the crib), corner tension wrinkles
    sheet = bpy.data.materials.get(PFX + 'crib ticking sheet')
    if not sheet:
        sheet = linen_weave('crib ticking sheet', '#efe6d2', 420, 0.25); nt = sheet.node_tree; p_ = _P(sheet)
        tc = next(n for n in nt.nodes if n.type == 'TEX_COORD'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
        dv = nt.nodes.new('ShaderNodeMath'); dv.operation = 'DIVIDE'; dv.inputs[1].default_value = 0.032; nt.links.new(sep.outputs['Y'], dv.inputs[0])
        fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'FRACT'; nt.links.new(dv.outputs[0], fr.inputs[0])
        a_ = nt.nodes.new('ShaderNodeMath'); a_.operation = 'LESS_THAN'; a_.inputs[1].default_value = 0.16; nt.links.new(fr.outputs[0], a_.inputs[0])
        b_ = nt.nodes.new('ShaderNodeMath'); b_.operation = 'COMPARE'; b_.inputs[1].default_value = 0.31; b_.inputs[2].default_value = 0.035; nt.links.new(fr.outputs[0], b_.inputs[0])
        mxm = nt.nodes.new('ShaderNodeMath'); mxm.operation = 'MAXIMUM'; nt.links.new(a_.outputs[0], mxm.inputs[0]); nt.links.new(b_.outputs[0], mxm.inputs[1])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['A'].default_value = (*srgb('#efe6d2'), 1); mx.inputs['B'].default_value = (*srgb('#2f3f78'), 1)
        nt.links.new(mxm.outputs[0], mx.inputs['Factor']); nt.links.new(mx.outputs['Result'], p_.inputs['Base Color'])
        if 'Sheen Weight' in p_.inputs: p_.inputs['Sheen Weight'].default_value = 0.0
    msh = cushion('Crib mattress fitted sheet', W - ps - 0.03, D - ps - 0.03, 0.13, sheet, R, M=Matrix.Translation((0, 0, 0.355)), r_plan=0.035,
                  r_edge=0.03, crown=-0.004, bulge=0.004, piping=sheet, pipe_r=0.003, pipe_where=('bottom',))       # elastic edge tuck, 4 mm sag
    hx, hy, ztop = (W - ps - 0.03) / 2, (D - ps - 0.03) / 2, 0.355 + 0.10
    for v in msh.data.vertices:                                     # tension wrinkles fanning from each corner of the fitted sheet
        if v.co.z < ztop: continue
        for cx_, cy_ in ((hx, hy), (-hx, hy), (hx, -hy), (-hx, -hy)):
            dx_, dy_ = v.co.x - cx_, v.co.y - cy_; d_ = math.hypot(dx_, dy_)
            if d_ < 0.12: v.co.z += 0.0028 * math.sin(math.atan2(dy_, dx_) * 9) * (1 - d_ / 0.12) * min(1, d_ / 0.02)
    msh.data.update()
    pts = [(x_, y_, 0.355 + 0.075) for x_, y_ in rrect2(W - ps - 0.03 + 0.007, D - ps - 0.03 + 0.007, 0.038, 6)]
    tube('Crib sheet pocket seam', pts + [pts[0]], 0.0014, sheet, R, m=6)
    # folded indigo block-print quilt at the foot: 3 layers folded in thirds (350 x 250 x 40), rounded folds, kantha running stitch
    qm = bpy.data.materials.get(PFX + 'kantha patchwork')            # its own cloth: saffron / indigo patchwork (not the Bagru print)
    if not qm:
        qm = linen_weave('kantha patchwork', '#d39a35', 400, 0.3); nt = qm.node_tree; p_ = _P(qm)
        tc = next(n for n in nt.nodes if n.type == 'TEX_COORD'); ck = nt.nodes.new('ShaderNodeTexChecker'); ck.inputs['Scale'].default_value = 16.0
        ck.inputs['Color1'].default_value = (*srgb('#d39a35'), 1); ck.inputs['Color2'].default_value = (*srgb('#34477a'), 1)
        nt.links.new(tc.outputs['Object'], ck.inputs['Vector']); nt.links.new(ck.outputs['Color'], p_.inputs['Base Color'])
        if 'Sheen Weight' in p_.inputs: p_.inputs['Sheen Weight'].default_value = 0.0
    thread = mat('kantha thread cream', '#efe4cc', rough=0.9)
    qx, qy, qz = (W - ps) / 2 - 0.24, 0.02, 0.355 + 0.13 - 0.008
    for k in range(3):
        cushion(f'Crib quilt layer {k}', 0.35, 0.25, 0.0125, qm, R, M=Matrix.Translation((qx + 0.004 * (k % 2), qy, qz + k * 0.0128)),
                r_plan=0.012, r_edge=0.005, crown=-0.003 if k == 2 else 0.0, bulge=0.001, n_top=6, n_side=3, n_edge=3)
        if k < 2:                                                    # rounded fold joining this layer to the next, alternate ends
            ex = qx + (0.175 if k == 0 else -0.175)
            cyl(f'Crib quilt fold {k}', 0.0068, 0.25, (ex, qy, qz + k * 0.0128 + 0.0128), qm, R, axis='Y', segs=16)
    bmq = bmesh.new()
    for row in range(9):                                             # kantha running stitch rows on the top layer
        yy = qy - 0.11 + row * 0.0275
        for c in range(22):
            xx = qx - 0.16 + c * 0.0148 + (0.006 if row % 2 else 0.0)
            if abs(xx - qx) > 0.165: continue
            bmesh.ops.create_cube(bmq, size=1.0, matrix=Matrix.Translation((xx, yy, qz + 2 * 0.0128 + 0.0128 - 0.0026)) @ Matrix.Diagonal((0.0065, 0.0012, 0.0012, 1)))
    obj_from_bm('Crib quilt kantha stitch', bmq, thread, R, smooth=False)
    # peacock muslin hung over the near (room-side) rail: cloth sim over the arched rail and slats
    try:
        cols = [o for o in R.children if o.name.endswith('Crib arched rail -1') or ('Crib slat' in o.name and o.name.endswith('-1')) or o is msh]
        mus = mat('muslin sage cream r14', '#d9d8c0', rough=0.8, bump=(420, 0.3)); mp_ = _P(mus)
        if 'Sheen Weight' in mp_.inputs: mp_.inputs['Sheen Weight'].default_value = 0.2
        if 'Transmission Weight' in mp_.inputs: mp_.inputs['Transmission Weight'].default_value = 0.35
        mo, _ = cloth_drape('Crib peacock muslin', R, -0.34, 0.06, -0.58, -0.16, 1.13, cols, mus, res=0.010, frames=80, stiff=0.12)
        subsurf_apply(mo, 1); solidify_apply(mo, 0.0006, 0.0)
    except Exception as e: LOG.setdefault('errors', []).append(f'crib muslin: {e!r}')
    return R


def rrect2(w, d, r, n=8):
    """closed rounded rectangle (no repeated point), CCW, 4*(n+1) points"""
    w = max(w, 0.002); d = max(d, 0.002); r = max(1e-4, min(r, w / 2 - 1e-4, d / 2 - 1e-4))
    pts = []
    for (sx, sy, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        ox, oy = sx * (w / 2 - r), sy * (d / 2 - r)
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n); pts.append((ox + r * math.cos(a), oy + r * math.sin(a)))
    return pts


def loft(name, rings, material, parent, cap0=True, cap1=True, smooth=True):
    """mesh through closed rings of equal length (list of lists of 3D points); optional fan caps"""
    bm = bmesh.new(); vs = [[bm.verts.new(p) for p in r] for r in rings]; n = len(rings[0])
    for a, b in zip(vs, vs[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    for cap, rr in ((cap0, vs[0]), (cap1, vs[-1])):
        if cap:
            c = bm.verts.new(sum((v.co for v in rr), Vector()) / n)
            for i in range(n): bm.faces.new((rr[i], rr[(i + 1) % n], c))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(name, bm, material, parent, smooth=smooth)


def cushion(name, w, d, h, material, parent, M=None, r_plan=0.03, r_edge=0.03, crown=0.0, bulge=0.0, piping=None, pipe_r=0.004,
            pipe_where=('top', 'bottom'), n_edge=6, n_side=8, n_top=12, nc=8):
    """upholstered block, base at z 0, centred on x/y: plan corners r_plan, rounded top/bottom edges r_edge, sides bulge out
    (bulge, m, max at mid-height), top crowned (crown > 0) or crushed / sagging (crown < 0) toward the centre. Built as concentric
    rounded-rect rings so the surface is smooth everywhere (no lid seam). piping: self-welt tubes centred ON the surface at the
    45-degree point of the edge round (flush welt, no overhang). M: 4x4 placement in the parent's space."""
    M = M or Matrix.Identity(4); rings = []
    def ring(off, z):
        return [(M @ Vector((x, y, z)))[:] for x, y in rrect2(w + 2 * off, d + 2 * off, r_plan + off, nc)]
    inset_max = min(w, d) / 2 - 0.003
    for k in range(n_top, 0, -1):                                  # bottom face, centre -> edge (flat)
        s = k / n_top; rings.append(ring(-(r_edge + (inset_max - r_edge) * s), 0.0))
    for k in range(n_edge + 1):                                    # bottom edge round
        a = -math.pi / 2 + math.pi / 2 * k / n_edge; rings.append(ring(r_edge * (math.cos(a) - 1), r_edge + r_edge * math.sin(a)))
    for k in range(1, n_side):                                     # side with bulge
        t = k / n_side; rings.append(ring(bulge * math.sin(math.pi * t), r_edge + (h - 2 * r_edge) * t))
    for k in range(n_edge + 1):                                    # top edge round
        a = math.pi / 2 * k / n_edge; rings.append(ring(r_edge * (math.cos(a) - 1), h - r_edge + r_edge * math.sin(a)))
    for k in range(1, n_top + 1):                                  # top face, edge -> centre, crowned / crushed
        s = k / n_top; rings.append(ring(-(r_edge + (inset_max - r_edge) * s), h + crown * (1 - (1 - s) ** 2.2)))
    o = loft(name, rings, material, parent)
    if piping:
        oc = r_edge * (math.cos(math.pi / 4) - 1); dz = r_edge * math.sin(math.pi / 4)
        for wh, z in (('top', h - r_edge + dz), ('bottom', r_edge - dz)):
            if wh in pipe_where:
                pts = ring(oc, z); tube(f'{name} welt {wh}', pts + [pts[0]], pipe_r, piping, parent, m=8)
    return o


def knit_h(u, v, sw=0.030, rh=0.024):
    """chunky-knit V-stitch height field in [0, 1]: columns of paired leaning loops (sw wide, rh tall)"""
    c = u / sw; fx = c - math.floor(c) - 0.5                       # -0.5..0.5 across a stitch column
    r = v / rh + abs(fx) * 0.9; fr = r - math.floor(r) - 0.5        # chevron lean
    dx = (abs(fx) - 0.25) / 0.25                                     # each lobe centred at |fx| = 0.25
    lobe = max(0.0, 1 - dx * dx) ** 0.5 * max(0.0, 1 - (2 * fr) ** 2) ** 0.6
    return lobe


def knit_displace(o, depth, sw, rh, uv_name=None):
    """displace a mesh along vertex normals by the knit height field evaluated on its (metric) UVs"""
    me = o.data; uvl = me.uv_layers[uv_name] if uv_name else me.uv_layers[0]; uvv = {}
    for l in me.loops: uvv[l.vertex_index] = uvl.data[l.index].uv[:]
    nrm = [v.normal.copy() for v in me.vertices]
    for v in me.vertices:
        if v.index in uvv:
            u, w_ = uvv[v.index]; v.co += nrm[v.index] * depth * (knit_h(u, w_, sw, rh) - 0.35)
    me.update()


def knit_mat(name, hexcol, dark=0.55, bump=0.35):
    """chunky knit yarn: base colour with groove darkening (pointiness) and a fine fibre bump"""
    full = PFX + name; m = bpy.data.materials.get(full)
    if m: return m
    m = mat(name, hexcol, rough=0.95); nt = m.node_tree; p = _P(m); tc = next(n for n in nt.nodes if n.type == 'TEX_COORD')
    geo = nt.nodes.new('ShaderNodeNewGeometry'); mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.42; mr.inputs['From Max'].default_value = 0.56; mr.inputs['To Min'].default_value = dark; mr.inputs['To Max'].default_value = 1.0
    nt.links.new(geo.outputs['Pointiness'], mr.inputs['Value'])
    src = p.inputs['Base Color'].links[0].from_socket if p.inputs['Base Color'].links else None
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
    if src: nt.links.new(src, mx.inputs['A'])
    else: mx.inputs['A'].default_value = p.inputs['Base Color'].default_value
    cv = nt.nodes.new('ShaderNodeCombineColor')
    for i in range(3): nt.links.new(mr.outputs['Result'], cv.inputs[i])
    nt.links.new(cv.outputs['Color'], mx.inputs['B']); nt.links.new(mx.outputs['Result'], p.inputs['Base Color'])
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 900; n.inputs['Detail'].default_value = 3
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump; b.inputs['Distance'].default_value = 0.0008
    nt.links.new(n.outputs['Fac'], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    return m


def cloth_drape(name, parent, x0, x1, y0, y1, z, colliders, material, res=0.012, frames=70, stiff=1.2):
    """flat grid (parent-local x0..x1, y0..y1 at height z) dropped with Blender cloth onto colliders; returns the object (sim applied)
    and the hanging-edge (x = x1) vertex positions in parent space. UV 'knit' = metric (x, y) of the flat grid."""
    nx = int(round((x1 - x0) / res)); ny = int(round((y1 - y0) / res)); bm = bmesh.new(); uvl = bm.loops.layers.uv.new('knit'); g = {}
    for i in range(nx + 1):
        for j in range(ny + 1): g[i, j] = bm.verts.new((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, z))
    for i in range(nx):
        for j in range(ny):
            f = bm.faces.new((g[i, j], g[i + 1, j], g[i + 1, j + 1], g[i, j + 1]))
            for l in f.loops: l[uvl].uv = (l.vert.co.x - x0, l.vert.co.y - y0)
    o = obj_from_bm(name, bm, material, parent)
    for c in colliders:
        cm = c.modifiers.new('v8n_collision', 'COLLISION'); c.collision.thickness_outer = 0.006; c.collision.cloth_friction = 20.0
    cm = o.modifiers.new('v8n_cloth', 'CLOTH'); s = cm.settings
    s.quality = 8; s.mass = 0.4; s.air_damping = 2.0
    s.tension_stiffness = 15; s.compression_stiffness = 15; s.shear_stiffness = 8; s.bending_stiffness = stiff
    cs = cm.collision_settings; cs.distance_min = 0.006; cs.use_self_collision = True; cs.self_distance_min = 0.004; cs.collision_quality = 4
    sc = bpy.context.scene; fs, fe = sc.frame_start, sc.frame_end; fc = sc.frame_current
    sc.frame_start, sc.frame_end = 1, max(frames, fe); cm.point_cache.frame_start = 1; cm.point_cache.frame_end = frames
    for f in range(1, frames + 1): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
    old = o.data; o.modifiers.clear(); o.data = me; me.name = old.name
    if old.users == 0: bpy.data.meshes.remove(old)
    for c in colliders:
        m_ = c.modifiers.get('v8n_collision')
        if m_: c.modifiers.remove(m_)
    sc.frame_start, sc.frame_end = fs, fe; sc.frame_set(fc)
    edge = [me.vertices[i_].co.copy() for i_ in range(len(me.vertices)) if abs(_uv_x(me, i_) - (x1 - x0)) < 1e-5]
    o['edge0'] = [tuple(me.vertices[i_].co) for i_ in range(len(me.vertices)) if abs(_uv_x(me, i_)) < 1e-5]
    return o, edge


def _uv_x(me, vi, _cache={}):
    key = me.as_pointer()
    if key not in _cache:
        uvl = me.uv_layers['knit']; d = {}
        for l in me.loops: d[l.vertex_index] = uvl.data[l.index].uv[0]
        _cache.clear(); _cache[key] = d
    return _cache[key].get(vi, -1)


def subsurf_apply(o, levels=2):
    m = o.modifiers.new('ss', 'SUBSURF'); m.levels = levels; m.render_levels = levels
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
    old = o.data; o.modifiers.clear(); o.data = me; me.name = old.name
    if old.users == 0: bpy.data.meshes.remove(old)
    for p in me.polygons: p.use_smooth = True
    return o


def make_bolster(name, Lb, Rb, loc, material, parent, pipe_mat):
    """bolster along x: 5 mm belly sag, piped end seams, gathered pleated ends drawn into a covered button"""
    nseg = 48
    def ring(x, r, pleat=0.0, z_off=0.0):
        return [(x, (r * (1 + pleat * math.sin(16 * 2 * math.pi * j / nseg))) * math.cos(2 * math.pi * j / nseg),
                 z_off + (r * (1 + pleat * math.sin(16 * 2 * math.pi * j / nseg))) * math.sin(2 * math.pi * j / nseg)) for j in range(nseg)]
    def sagz(x): return -0.005 * (1 - (2 * x / Lb) ** 2)
    end = []
    for k in range(9):                                              # end face from the button (r 12 mm) out to the seam, pleated
        t = k / 8; r = 0.012 + (Rb - 0.012) * t; x = -Lb / 2 - 0.018 * (1 - t) ** 1.6
        end.append(ring(x, r, 0.10 * (1 - t) * t * 2.5, sagz(-Lb / 2)))
    body = [ring(-Lb / 2 + Lb * k / 30, Rb * (1 + 0.02 * math.sin(math.pi * k / 30)), 0.0, sagz(-Lb / 2 + Lb * k / 30)) for k in range(31)]
    end2 = [[(-p[0], p[1], p[2]) for p in r] for r in reversed(end)]
    M = Matrix.Translation(loc)
    rings = [[(M @ Vector(p))[:] for p in r] for r in end + body[1:-1] + end2]
    o = loft(name, rings, material, parent)
    for sx in (-1, 1):
        x = sx * Lb / 2; pts = [(M @ Vector(p))[:] for p in ring(x, Rb + 0.001, 0.0, sagz(x))]
        tube(f'{name} piping {sx:+d}', pts + [pts[0]], 0.0045, pipe_mat, parent, m=8)
        ce = M @ Vector((sx * (Lb / 2 + 0.018), 0, sagz(x)))                # cord binding + tassel at the gathered end (no knob)
        torus_arc(f'{name} cord {sx:+d}', 0.011, 0.0035, 0, 2 * math.pi, (0, 0, 0), material, parent, n=16, m=6).matrix_basis = Matrix.Translation(ce) @ Matrix.Rotation(math.pi / 2, 4, 'Y')
        tube(f'{name} tassel cord {sx:+d}', [ce, ce + Vector((sx * 0.012, 0, -0.03))], 0.0018, material, parent, m=6)
        cyl(f'{name} tassel {sx:+d}', 0.004, 0.045, (ce + Vector((sx * 0.014, 0, -0.055)))[:], material, parent, r_top=0.009, segs=12)
        if False: sphere(f'{name} button {sx:+d}', 0.016, (M @ Vector((sx * (Lb / 2 + 0.018), 0, sagz(x))))[:], material, parent, scale=(0.5, 1, 1), segs=16)
    return o


def make_glider(loc, yaw):
    """nursery glider (front -Y): oatmeal boucle; rounded track arms (68 mm top radius) with self-piped front panels; separate seat
    cushion with a crushed top and self welts; tight back raked 15 deg; on a visible walnut glider base (20 mm plinth, two curved
    side runners, antique-brass swing links); saffron lumbar with ears and sag (no outline); peacock chunky-knit throw draped by a
    cloth simulation over the window-side arm onto the seat, 60 mm fringe"""
    R = new_root('Glider armchair', loc, yaw); B = boucle_oat(); Wd = walnut_uv(); br = brass()
    W, D, aw, zb = 0.76, 0.82, 0.15, 0.15; base = []
    # --- walnut glider base: plinth frame, curved runners, brass links
    for sx in (-1, 1):
        base.append(box(f'Glider plinth side {sx:+d}', (0.05, D - 0.04, 0.02), (sx * (W / 2 - 0.08), 0, 0.01), Wd, R, bevel=0.003))
    for sy in (-1, 1):
        base.append(box(f'Glider plinth rail {sy:+d}', (W - 0.21, 0.05, 0.02), (0, sy * (D / 2 - 0.045), 0.01), Wd, R, bevel=0.003))
    for sx in (-1, 1):
        x = sx * (W / 2 - 0.08); L = D - 0.02; rings = []
        for i in range(25):
            y = -L / 2 + L * i / 24; zc = 0.085 + 0.045 * (2 * y / L) ** 2
            rings.append([(x + px, y, zc + pz) for px, pz in rrect2(0.034, 0.034, 0.006, 3)])
        base.append(loft(f'Glider runner {sx:+d}', rings, Wd, R))
        for yy in (-0.24, 0.24):
            tube(f'Glider brass link {sx:+d}{yy:+.2f}', [(x + sx * 0.024, yy, 0.02), (x + sx * 0.024, yy * 0.86, 0.10 + 0.045 * (2 * yy / L) ** 2)], 0.006, br, R, m=10)
            cyl(f'Glider link pivot {sx:+d}{yy:+.2f}', 0.011, 0.008, (x + sx * 0.024, yy, 0.022), br, R, axis='X', segs=16)
    for i, o in enumerate(base): grain_uv(o, 1.6, seed=40 + i)
    # --- upholstered body (bottom of the body at zb, 150 mm over the floor so the walnut base reads)
    cushion('Glider seat deck', W - 2 * aw + 0.04, D - 0.08, 0.17, B, R, M=Matrix.Translation((0, 0.0, zb)), r_plan=0.02, r_edge=0.02)
    arms = []
    for sx in (-1, 1):                                             # rounded track arm: profile in XZ swept along y, soft nose
        ax = sx * (W / 2 - aw / 2); zt = 0.63; yf, yb = -D / 2, D / 2 - 0.03; rings = []
        def prof(ins, y):
            pts = rrect2(aw - 2 * ins, (zt - zb) - ins, 0.068 - ins, 10)          # (x, z) with the top rounded
            return [(ax + px, y, zb + (zt - zb - ins) / 2 + pz) for px, pz in pts]
        rn = 0.035
        for k in range(7):                                          # front nose round
            a = math.pi / 2 * k / 6; rings.append(prof(rn * (1 - math.sin(a)) * 0.6, yf + rn * (1 - math.cos(a))))
        for k in range(1, 12):
            rings.append(prof(-0.006 * math.sin(math.pi * k / 12), yf + rn + (yb - yf - rn) * k / 12))
        rings.append(prof(0.0, yb))
        arms.append(loft(f'Glider arm {sx:+d}', rings, B, R))
        pts = prof(rn * 0.18, yf + 0.006); tube(f'Glider arm front piping {sx:+d}', pts + [pts[0]], 0.0042, B, R, m=8)
    # tight back, raked 15 deg, between the arms
    Mb = Matrix.Translation((0, D / 2 - 0.14, zb + 0.13)) @ Matrix.Rotation(math.radians(-14), 4, 'X')
    cushion('Glider tight back', W - 2 * aw + 0.03, 0.17, 0.66, B, R, M=Mb, r_plan=0.05, r_edge=0.07, bulge=0.012, crown=0.0,
            piping=B, pipe_where=('top',))
    # separate seat cushion: crushed 18 mm, self welts top and bottom
    bp = blockprint_mat(0.108)                                      # the room's patterned hero (repeat 0.6x): small indigo-saffron Bagru print
    seat = cushion('Glider seat cushion', W - 2 * aw - 0.006, D - 0.25, 0.13, bp, R, M=Matrix.Translation((0, -0.085, zb + 0.17)),
                   r_plan=0.04, r_edge=0.03, crown=0.010, bulge=0.010, piping=linen_weave('indigo linen slub', INDIGO, 260, 0.55))
    # saffron lumbar: ears, sag, crease, no contrast outline
    cot = linen_weave('indigo linen lumbar', INDIGO, 300, 0.5); cp_ = _P(cot); cp_.inputs['Roughness'].default_value = 0.7
    if 'Specular IOR Level' in cp_.inputs: cp_.inputs['Specular IOR Level'].default_value = 0.25
    o, pw = pillow('Glider lumbar', 0.42, 0.28, 0.13, cot, R, crease=0.35, sag=0.014, ears=True, piping=linen_weave('saffron linen', SAFFRON, 380, 0.2))
    o.matrix_basis = Matrix.Translation((0.0, 0.12, zb + 0.17 + 0.11 + 0.15)) @ Matrix.Rotation(math.radians(-20), 4, 'X') @ Matrix.Rotation(math.radians(4), 4, 'Y')
    if pw: pw.matrix_basis = o.matrix_basis
    # peacock chunky-knit throw: cloth-sim drape over the +x arm onto the seat, knit loops displaced, fringe on the hanging edge
    kn = knit_mat('peacock chunky knit r11', PEACOCK, bump=0.1); fr = mat('peacock fringe', PEACOCK, rough=0.95)
    ax = W / 2 - aw / 2
    th, edge = cloth_drape('Glider peacock throw', R, ax - 0.24, ax + 0.36, -0.36, 0.0, 0.665, arms + [seat], kn, res=0.012, frames=90)
    edge0 = [Vector(v) for v in th.get('edge0', [])]
    subsurf_apply(th, 2); knit_displace(th, 0.009, 0.026, 0.020, 'knit'); solidify_apply(th, 0.007, 0.0)
    bm = bmesh.new(); rnd = random.Random(5)
    edge.sort(key=lambda p: p.y); edge0.sort(key=lambda p: p.y)
    jobs = [(e_, k_) for e_ in (edge, edge0) if len(e_) > 1 for k_ in range(len(e_) * 2 - 1)]
    for e_, k in jobs:
        p = e_[k // 2] if k % 2 == 0 else (e_[k // 2] + e_[k // 2 + 1]) / 2
        L = 0.055 * rnd.uniform(0.85, 1.15); top = Vector(p)
        if e_ is edge0 and top.z < 0.52:     # seat-side end lies on the cushion: fringe trails forward along the seat, 3 mm above it
            bot = top + Vector((-L * 0.95, rnd.uniform(-0.006, 0.006), 0.0)); top.z += 0.004; bot.z = top.z
        else:
            bot = top + Vector((rnd.uniform(-0.006, 0.006), rnd.uniform(-0.004, 0.004), -L))
        rings = []
        for t in range(5):
            c = top + (bot - top) * t / 4; rr = 0.0028 * (1 - 0.3 * t / 4)
            rings.append([bm.verts.new(c + Vector((rr * math.cos(2 * math.pi * q / 5), rr * math.sin(2 * math.pi * q / 5), 0))) for q in range(5)])
        for a_, b_ in zip(rings, rings[1:]):
            for q in range(5): bm.faces.new((a_[q], a_[(q + 1) % 5], b_[(q + 1) % 5], b_[q]))
    obj_from_bm('Glider peacock throw fringe', bm, fr, R)
    return R


def cable_knit_h(u, v):
    """cable-knit height field in [0, 1] on the side of the pouf: repeat of a 2-strand braided cable (60 mm), purl ridge, two
    stockinette loop columns (~24 mm loops), purl ridge"""
    P = 0.131; x = u % P
    def tube(d, w=0.0135): return max(0.0, 1 - (d / w) ** 2) ** 0.5
    if x < 0.060:                                                   # braided cable: two strands crossing every 100 mm
        uc = 0.030; ph = 2 * math.pi * v / 0.10; c = 0.014 * math.cos(ph)
        top = 0 if math.sin(ph) > 0 else 1
        h1 = tube(x - uc - c) * (0.85 + 0.15 * math.cos(2 * math.pi * v / 0.022)) * (1.0 if top == 0 else 0.78)
        h2 = tube(x - uc + c) * (0.85 + 0.15 * math.cos(2 * math.pi * v / 0.022 + 1.5)) * (1.0 if top == 1 else 0.78)
        return max(h1, h2)
    if x < 0.072 or x > 0.119:                                      # purl ridges: small horizontal bumps
        return 0.18 + 0.18 * (0.5 + 0.5 * math.cos(2 * math.pi * v / 0.012))
    return 0.85 * knit_h(x - 0.072, v, 0.0235, 0.025)               # stockinette columns


def make_pouf(loc, yaw=0.0, D=0.50, H=0.38):
    """client decision r5 / review r9: soft round chunky-knit wool footstool, 500 x 380, solid saffron #d9a03a. Real instanced knit:
    every stitch is a V of two ~20 mm roving lobes (~28 mm across, 26 mm rows) sitting on a smooth wool core, rows following the
    barrel; four braided 2-strand cable columns; the top is knitted in concentric rounds into a soft gathered centre ~40 mm across
    with an 18 mm dome sag; +-5 % size / tone variation per stitch, sheen 0.35, roughness 0.8, fibre-fuzz bump; no print, no legs"""
    R = new_root('Knit pouf', loc, yaw); Rr = D / 2; rnd = random.Random(31)
    m = bpy.data.materials.get(PFX + 'pouf wool r11')
    if not m:
        m = mat('pouf wool r11', '#d6952f', rough=0.8); nt = m.node_tree; p_ = _P(m)
        if 'Sheen Weight' in p_.inputs: p_.inputs['Sheen Weight'].default_value = 0.35; p_.inputs['Sheen Roughness'].default_value = 0.5
        at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'tone'
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; nt.links.new(at.outputs['Alpha'], mx.inputs['Factor'])   # no 'tone' -> unchanged
        mx.inputs['A'].default_value = p_.inputs['Base Color'].default_value; nt.links.new(at.outputs['Color'], mx.inputs['B']); nt.links.new(mx.outputs['Result'], p_.inputs['Base Color'])
        tc = next(n for n in nt.nodes if n.type == 'TEX_COORD'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1500; nz.inputs['Detail'].default_value = 4
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector']); b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.3; b.inputs['Distance'].default_value = 0.0006
        nt.links.new(nz.outputs['Fac'], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p_.inputs['Normal'])
    core_m = mat('pouf wool core', '#b9852c', rough=0.85)
    plain = mat('pouf wool plain r11', '#d6952f', rough=0.8, bump=(1500, 0.3)); pp_ = _P(plain)
    if 'Sheen Weight' in pp_.inputs: pp_.inputs['Sheen Weight'].default_value = 0.35
    # profile of the core (r, z) by angle a in [-pi/2, pi/2]; soft waist bulge; dome sag at the centre
    def prof(a):
        c, s_ = math.cos(a), math.sin(a)
        r = Rr * 0.94 * (abs(c) ** 0.40) * (1 + 0.045 * math.exp(-((s_ + 0.05) / 0.45) ** 2))
        z = (H - 0.02) / 2 + (H - 0.02) / 2 * math.copysign(abs(s_) ** 0.80, s_)
        if s_ > 0: z -= 0.018 * math.exp(-(r / 0.09) ** 2)
        return r, max(0.0, z) + 0.004
    # smooth core
    bm = bmesh.new(); rings = []; NS = 96
    for k in range(61):
        a = -math.pi / 2 + math.pi * k / 60; r, z = prof(a)
        rings.append([bm.verts.new((max(r, 1e-4) * math.cos(2 * math.pi * j / NS), max(r, 1e-4) * math.sin(2 * math.pi * j / NS), z)) for j in range(NS)])
    for a_, b_ in zip(rings, rings[1:]):
        for j in range(NS): bm.faces.new((a_[j], a_[(j + 1) % NS], b_[(j + 1) % NS], b_[j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj_from_bm('Knit pouf core', bm, core_m, R)
    # lobe template (unit ellipsoid, 8 x 5)
    tmpl = []; tf = []; nu_, nv_ = 8, 5
    for iv in range(nv_ + 1):
        ph = -math.pi / 2 + math.pi * iv / nv_
        for iu in range(nu_): th = 2 * math.pi * iu / nu_; tmpl.append((math.cos(ph) * math.cos(th), math.cos(ph) * math.sin(th), math.sin(ph)))
    for iv in range(nv_):
        for iu in range(nu_): tf.append((iv * nu_ + iu, iv * nu_ + (iu + 1) % nu_, (iv + 1) * nu_ + (iu + 1) % nu_, (iv + 1) * nu_ + iu))
    bm = bmesh.new(); tone = bm.loops.layers.float_color.new('tone')
    def lobe(c, ax, sd, nrm, la, lb, lc, t):
        tcol = (t * rnd.uniform(0.98, 1.03), t, t * rnd.uniform(0.95, 1.02), 1.0)          # +-5 % value, small hue drift
        vs = [bm.verts.new(c + ax * (u * la) + sd * (v * lb) + nrm * (w * lc)) for (v, w, u) in tmpl]
        for f in tf:
            try:
                ff = bm.faces.new([vs[q] for q in f])
                for l in ff.loops: l[tone] = tcol
            except ValueError: pass
    def stitch(P, Tup, Tside, N, sc=1.0):
        t = rnd.uniform(0.95, 1.05); k = sc * rnd.uniform(0.95, 1.05)
        for sgn in (-1, 1):
            ax = (Tup * math.cos(math.radians(24)) - Tside * sgn * math.sin(math.radians(24))).normalized()
            sd = N.cross(ax).normalized()
            c = P + N * 0.0065 * k + Tside * (sgn * 0.0068 * k)
            lobe(c, ax, sd, N, 0.0152 * k, 0.0078 * k, 0.0085 * k, t)
    NC = 56; cable_cols = {0, 1, 14, 15, 28, 29, 42, 43}
    # side rows by arc length
    A = [-math.pi / 2 + math.pi * k / 400 for k in range(401)]; P_ = [prof(a) for a in A]; arc = [0.0]
    for (r0, z0), (r1, z1) in zip(P_, P_[1:]): arc.append(arc[-1] + math.hypot(r1 - r0, z1 - z0))
    def at_arc(sv):
        for q in range(len(arc) - 1):
            if arc[q + 1] >= sv:
                f = (sv - arc[q]) / max(arc[q + 1] - arc[q], 1e-9); r = P_[q][0] + (P_[q + 1][0] - P_[q][0]) * f; z = P_[q][1] + (P_[q + 1][1] - P_[q][1]) * f
                dr, dz = P_[q + 1][0] - P_[q][0], P_[q + 1][1] - P_[q][1]; L = math.hypot(dr, dz) or 1
                return r, z, dr / L, dz / L, A[q]
        return P_[-1][0], P_[-1][1], -1.0, 0.0, A[-1]
    s0 = next(arc[q] for q in range(len(A)) if A[q] > math.radians(-62)); s1 = next(arc[q] for q in range(len(A)) if A[q] > math.radians(52))
    sv = s0
    while sv < s1:
        r, z, dr, dz, a = at_arc(sv)
        for jc in range(NC):
            if jc in cable_cols: continue
            th = 2 * math.pi * (jc + 0.5 * ((round((sv - s0) / 0.026)) % 2) * 0) / NC
            Tth = Vector((-math.sin(th), math.cos(th), 0)); Ta = Vector((dr * math.cos(th), dr * math.sin(th), dz)).normalized()
            N = Tth.cross(Ta).normalized()
            if N.dot(Vector((math.cos(th), math.sin(th), 0))) < 0 and abs(dz) > 0.3: N = -N
            stitch(Vector((r * math.cos(th), r * math.sin(th), z)), Ta, Tth, N, sc=min(1.0, 0.55 + r / Rr * 0.5))
        sv += 0.026
    # top: concentric rounds into a soft gathered centre
    r_sh, z_sh, *_ = at_arc(s1); rho = r_sh - 0.012
    while rho > 0.035:
        n = max(8, int(round(2 * math.pi * rho / 0.029)))
        for jn in range(n):
            ph = 2 * math.pi * (jn + 0.5 * (int(rho * 100) % 2)) / n
            # height on the core dome at radius rho
            aa = math.acos(min(1.0, (rho / (Rr * 0.94)) ** (1 / 0.40))); zz = prof(aa)[1]
            P = Vector((rho * math.cos(ph), rho * math.sin(ph), zz)); Tin = Vector((-math.cos(ph), -math.sin(ph), 0)); Ts = Vector((-math.sin(ph), math.cos(ph), 0))
            N = Vector((0, 0, 1)).lerp(-Tin, min(0.6, rho / Rr * 0.6)).normalized()
            stitch(P, Tin, Ts, N, sc=0.95)
        rho -= 0.027
    zc = prof(math.pi / 2)[1]
    torus_arc('Knit pouf gathered centre', 0.016, 0.0095, 0, 2 * math.pi, (0, 0, zc + 0.006), plain, R, n=24, m=10, plane='XY')
    sphere('Knit pouf centre knot', 0.012, (0, 0, zc + 0.004), plain, R, scale=(1, 1, 0.7), segs=12)
    ob = obj_from_bm('Knit pouf stitches', bm, m, R)
    # four braided 2-strand cables
    for cc in (0.5, 14.5, 28.5, 42.5):
        thc = 2 * math.pi * (cc + 0.5) / NC
        for strand in (0, 1):
            pts = []; sv = s0 - 0.005
            while sv < s1 + 0.004:
                r, z, dr, dz, a = at_arc(sv); ph = 2 * math.pi * (sv - s0) / 0.092 + strand * math.pi
                lat = 0.0105 * math.cos(ph); up = 0.0095 + 0.0035 * math.sin(ph)
                th = thc + lat / max(r, 0.05)
                Tth = Vector((-math.sin(th), math.cos(th), 0)); Ta = Vector((dr * math.cos(th), dr * math.sin(th), dz)).normalized(); N = Tth.cross(Ta).normalized()
                if N.dot(Vector((math.cos(th), math.sin(th), 0))) < 0 and abs(dz) > 0.3: N = -N
                pts.append(Vector((r * math.cos(th), r * math.sin(th), z)) + N * up); sv += 0.004
            tube(f'Knit pouf cable {cc:.0f}.{strand}', pts, 0.0098, plain, R, m=10)
    return R


def make_pitara(parent, loc, yaw):
    """flat-lidded painted wooden pitara ~280 x 180 x 150: saffron lac-painted body with a cream painted border, indigo lid with worn
    edges, antique-brass corner caps and hasp"""
    br = brass(); P = new_root('Painted pitara'); P.parent = parent; place(P, loc, yaw)
    def painted(name, hexcol, wear='#7a4f2c', wear_k=1.0):
        full = PFX + name; m = bpy.data.materials.get(full)
        if m: return m
        m = mat(name, hexcol, rough=0.38, noise_var=0.06); nt = m.node_tree; p = _P(m)
        geo = nt.nodes.new('ShaderNodeNewGeometry'); mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value = 0.52; mr.inputs['From Max'].default_value = 0.60
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 180
        mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
        nt.links.new(geo.outputs['Pointiness'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], mul.inputs[0]); nt.links.new(nz.outputs['Fac'], mul.inputs[1])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['B'].default_value = (*srgb(wear), 1)   # worn edges
        src = p.inputs['Base Color'].links[0].from_socket if p.inputs['Base Color'].links else None
        if src: nt.links.new(src, mx.inputs['A'])
        else: mx.inputs['A'].default_value = p.inputs['Base Color'].default_value
        k_ = nt.nodes.new('ShaderNodeMath'); k_.operation = 'MULTIPLY'; k_.inputs[1].default_value = wear_k; nt.links.new(mul.outputs[0], k_.inputs[0])
        nt.links.new(k_.outputs[0], mx.inputs['Factor']); nt.links.new(mx.outputs['Result'], p.inputs['Base Color'])
        return m
    body = painted('pitara saffron lac r9', '#c98a2e', wear_k=0.15); lid = painted('pitara indigo lid r11', '#1c2450', wear='#b8862e', wear_k=0.0);   # coarse box: pointiness wear would tint the whole face
    lp_ = _P(lid); lp_.inputs['Roughness'].default_value = 0.75
    if 'Specular IOR Level' in lp_.inputs: lp_.inputs['Specular IOR Level'].default_value = 0.08
    if 'Coat Weight' in lp_.inputs: lp_.inputs['Coat Weight'].default_value = 0.0
    crm = mat('pitara cream paint', '#e8dcc0', rough=0.5)
    L, Wt, Hb, Hl = 0.24, 0.16, 0.104, 0.026
    box('Pitara body', (L, Wt, Hb), (0, 0, Hb / 2), body, P, bevel=0.004, segs=3)
    box('Pitara lid', (L + 0.008, Wt + 0.008, Hl), (0, 0, Hb + Hl / 2), lid, P, bevel=0.005, segs=3)
    for sy in (-1, 1):                                              # painted cream border panels on the long faces
        for nm, (sx_, sz_, cx, cz) in (('t', (L - 0.04, 0.005, 0, Hb - 0.022)), ('b', (L - 0.04, 0.005, 0, 0.022)),
                                       ('l', (0.005, Hb - 0.044, -L / 2 + 0.022, Hb / 2)), ('r', (0.005, Hb - 0.044, L / 2 - 0.022, Hb / 2))):
            box(f'Pitara border {sy:+d}{nm}', (sx_, 0.0012, sz_), (cx, sy * (Wt / 2 + 0.0004), cz), crm, P, bevel=0.0)
        for k in range(3):
            sphere(f'Pitara painted dot {sy:+d}{k}', 0.009, ((k - 1) * 0.07, sy * (Wt / 2 + 0.0005), Hb / 2), crm, P, scale=(1, 0.08, 1), segs=12)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z0, hh in ((0.0, 0.03), (Hb + Hl - 0.026, 0.026)):
                box(f'Pitara corner cap {sx:+d}{sy:+d}{z0:.2f}', (0.026, 0.026, hh), (sx * (L / 2 - 0.009), sy * (Wt / 2 - 0.009), z0 + hh / 2), br, P, bevel=0.002)
    box('Pitara hasp', (0.024, 0.005, 0.05), (0, -(Wt / 2 + 0.006), Hb + 0.002), br, P, bevel=0.0015)
    cyl('Pitara hasp staple', 0.007, 0.007, (0, -(Wt / 2 + 0.008), Hb - 0.016), br, P, axis='Y', segs=14)
    return P


def make_bead_lamp(parent, loc):
    """the nursery's own table lamp (replaces the removed gourd lamp #83, no cane / rattan): turned wooden-bead column (graduated
    oak and walnut beads with antique-brass spacers) on a 100 mm walnut foot, solid saffron linen drum shade with a self-trim
    band, 2700 K 4 W; ~600 mm tall"""
    P = new_root('Bead table lamp'); P.parent = parent; P.location = loc; br = brass(); oakm = oak_uv(); wal = walnut_uv(); parts = []
    parts.append(cyl('Lamp foot', 0.050, 0.022, (0, 0, 0.011), wal, P, segs=40, bevel=0.006)); z = 0.022
    for k, (r, m_) in enumerate(((0.040, oakm), (0.032, wal), (0.046, oakm), (0.030, wal), (0.036, oakm), (0.024, wal))):
        z += 0.004; cyl(f'Lamp spacer {k}', 0.012, 0.008, (0, 0, z), br, P, segs=20, bevel=0.002); z += 0.004
        parts.append(sphere(f'Lamp bead {k}', r, (0, 0, z + r * 0.92), m_, P, scale=(1, 1, 0.92), segs=28)); z += 2 * r * 0.92
    cyl('Lamp neck', 0.008, 0.05, (0, 0, z + 0.025), br, P, segs=16); z += 0.05
    for i, o in enumerate(parts): grain_uv(o, 1.8, seed=140 + i)
    sh = bpy.data.materials.get(PFX + 'lamp shade cream linen')
    if not sh:
        sh = linen_weave('lamp shade cream linen', '#efe3c8', 380, 0.25); sp = _P(sh); sp.inputs['Subsurface Weight'].default_value = 0.2 if 'Subsurface Weight' in sp.inputs else 0
        if 'Transmission Weight' in sp.inputs: sp.inputs['Transmission Weight'].default_value = 0.0
    zs = z - 0.04
    bm = bmesh.new(); segs = 48; rings = []
    for rr, zz in ((0.105, zs), (0.105, zs + 0.135)):
        rings.append([bm.verts.new((rr * math.cos(2 * math.pi * j / segs), rr * math.sin(2 * math.pi * j / segs), zz)) for j in range(segs)])
    for j in range(segs): bm.faces.new((rings[0][j], rings[0][(j + 1) % segs], rings[1][(j + 1) % segs], rings[1][j]))
    o = obj_from_bm('Lamp drum shade', bm, sh, P); solidify_apply(o, 0.003, 0.0)
    for zz in (zs + 0.006, zs + 0.129): torus_arc(f'Lamp shade trim {zz:.3f}', 0.1065, 0.003, 0, 2 * math.pi, (0, 0, zz), sh, P, n=48, m=6, plane='XY')
    sphere('Lamp bulb', 0.022, (0, 0, zs + 0.06), get_mat('Lamp bulb', mat('bulb', '#fff0d8', rough=0.3)), P)
    ld = bpy.data.lights.new(PFX + 'Bead lamp light', 'POINT'); ld.energy = 2.5; ld.shadow_soft_size = 0.03; ld.color = WARM
    lo = bpy.data.objects.new(PFX + 'Bead lamp light', ld); _link(lo); lo.parent = P; lo.location = (0, 0, zs + 0.065); LOG['created'].append(lo.name)
    return P


def make_drum_table(loc):
    """450 mm peacock painted-wood drum table: lacquer with fine vertical brush texture, antique-brass foot ring; a flat-lidded painted
    pitara set off-centre with the bead table lamp beside it"""
    R = new_root('Peacock drum table', loc)
    m = bpy.data.materials.get(PFX + 'peacock painted wood r14')
    if not m:
        m = mat('peacock painted wood r14', '#1f6f73', rough=0.65, noise_var=0.05); nt = m.node_tree; p = _P(m); tc = next(n for n in nt.nodes if n.type == 'TEX_COORD')
        w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'Z'; w.inputs['Scale'].default_value = 140; w.inputs['Distortion'].default_value = 8
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 0.08); nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], w.inputs['Vector'])
        b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.08; b.inputs['Distance'].default_value = 0.0006
        nt.links.new(w.outputs['Fac'], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
        rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.60; rr.inputs['To Max'].default_value = 0.70
        if 'Specular IOR Level' in p.inputs: p.inputs['Specular IOR Level'].default_value = 0.3
        nt.links.new(w.outputs['Fac'], rr.inputs['Value']); nt.links.new(rr.outputs['Result'], p.inputs['Roughness'])
    bm = bmesh.new(); segs = 96; Rd, Hd, bv = 0.21, 0.50, 0.003             # clean level drum, 420 x 500, 3 mm top bevel
    prof = [(0.0, 0.004), (Rd - 0.004, 0.004), (Rd, 0.008), (Rd, Hd - bv), (Rd - bv * 0.3, Hd - bv * 0.3), (Rd - bv, Hd), (0.0, Hd)]
    rings = [[bm.verts.new((max(r, 1e-4) * math.cos(2 * math.pi * j / segs), max(r, 1e-4) * math.sin(2 * math.pi * j / segs), z)) for j in range(segs)] for r, z in prof]
    for a_, b_ in zip(rings, rings[1:]):
        for j in range(segs): bm.faces.new((a_[j], a_[(j + 1) % segs], b_[(j + 1) % segs], b_[j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj_from_bm('Drum body', bm, m, R)
    torus_arc('Drum brass foot ring', Rd + 0.002, 0.008, 0, 2 * math.pi, (0, 0, 0.012), brass(), R, n=96, m=10, plane='XY')
    make_pitara(R, (0.06, -0.05, 0.50), math.radians(-24))
    make_bead_lamp(R, (-0.11, 0.105, 0.50))
    return R


def make_daybed(loc, yaw):
    """walnut platform daybed after nursery-daybed-ref.jpg: 40 mm walnut rim, 4 square 60 mm legs set in 120 mm; indigo woven-linen
    mattress with 30 mm rounded edges, 12 mm plan corner radius, 6 mm dark-indigo piping top and bottom and a 12 mm sag; saffron
    bolster with belly sag, piped ends and gathered buttoned end caps; one displaced chunky-knit saffron cushion (~25 mm loops, centre
    crease) and one self-piped indigo slub-linen cushion; front -Y"""
    R = new_root('Daybed', loc, yaw); Wd = walnut_uv(); W, D = 1.80, 0.84; parts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(box(f'Daybed leg {sx:+d}{sy:+d}', (0.06, 0.06, 0.23), (sx * (W / 2 - 0.12), sy * (D / 2 - 0.12), 0.115), Wd, R, bevel=0.002, segs=1))
    parts.append(box('Daybed rim', (W, D, 0.04), (0, 0, 0.25), Wd, R, bevel=0.002, segs=1))
    for i, o in enumerate(parts): grain_uv(o, 1.5, seed=20 + i)
    ind = linen_weave('indigo linen mattress r10', '#24336a', 260, 0.55); _ip = _P(ind)
    if 'Sheen Weight' in _ip.inputs: _ip.inputs['Sheen Weight'].default_value = 0.0
    pipe = mat('piping indigo dark', '#081a5c', rough=0.7)
    mt = cushion('Daybed mattress', W - 0.06, D - 0.03, 0.15, ind, R, M=Matrix.Translation((0, 0.015, 0.27)), r_plan=0.012, r_edge=0.03,
            crown=-0.012, bulge=0.006, piping=pipe, pipe_r=0.0032, n_top=16)
    for v in mt.data.vertices:                                       # 10-15 mm compression under the two cushions
        if v.co.z > 0.27 + 0.12:
            for cx_, cy_ in ((-W / 2 + 0.38, D / 2 - 0.26), (W / 2 - 0.36, D / 2 - 0.25)):
                v.co.z -= 0.013 * math.exp(-((v.co.x - cx_) ** 2 + (v.co.y - cy_) ** 2) / 0.16 ** 2)
    mt.data.update()
    sbol = linen_weave('saffron linen bolster', SAFFRON, 300, 0.45)
    make_bolster('Daybed bolster', W - 0.20, 0.088, (0, D / 2 - 0.105, 0.42 - 0.012 + 0.088), sbol, R, sbol)
    knit = knit_mat('saffron chunky knit', SAFFRON, 0.5)
    o, _ = pillow('Daybed knit cushion', 0.45, 0.45, 0.16, knit, R, crease=0.22, sag=0.03, knit=True, ears=True)
    o.matrix_basis = Matrix.Translation((-W / 2 + 0.38, D / 2 - 0.27, 0.42 - 0.012 + 0.21)) @ Matrix.Rotation(math.radians(6), 4, 'Y') @ Matrix.Rotation(math.radians(-16), 4, 'X')
    bpm = blockprint_mat(0.18)                                   # small indigo-saffron block print (echoes the mural; one print only)
    o2, p2 = pillow('Daybed block-print cushion', 0.38, 0.38, 0.14, bpm, R, crease=0.28, sag=0.025, piping=linen_weave('indigo linen slub', INDIGO, 260, 0.55), ears=True)
    M = Matrix.Translation((W / 2 - 0.36, D / 2 - 0.26, 0.42 - 0.012 + 0.19)) @ Matrix.Rotation(math.radians(-5), 4, 'Y') @ Matrix.Rotation(math.radians(-17), 4, 'X')
    o2.matrix_basis = M; p2.matrix_basis = M
    return R


def make_crib_art(xc, z0, w=1.20, h=0.90):
    """hard-edged framed print over the crib (placeholder for the companion mural panel): the artwork's deer / palms section,
    25 mm walnut moulding with an antique-brass inner bead, hung flat on the south wall (bottom 250 mm above the dado cap)"""
    R = new_root('Crib wall framed print'); Wd = walnut_uv(); br = brass(); yw = Y0 + 0.004; fw, fd = 0.025, 0.028
    im = image(os.path.join(HERE, 'v8_nursery_print_deer.png'), 'v8_nursery_print_deer.png')
    canvas = img_mat('deer print canvas', im, rough=0.85, uv=True, bump=0.02)
    bm = bmesh.new(); uvl = bm.loops.layers.uv.verify(); iw, ih = w - 2 * fw, h - 2 * fw
    vs = [bm.verts.new((xc + sx * iw / 2, yw + 0.012, z0 + fw + (ih if sz else 0))) for sx, sz in ((1, 0), (-1, 0), (-1, 1), (1, 1))]
    f = bm.faces.new(vs)
    if f.normal.y < 0: f.normal_flip()
    for l in f.loops:                                  # a viewer facing south sees +x on the left: u runs from +x to -x
        c = l.vert.co; l[uvl].uv = ((xc + iw / 2 - c.x) / iw, (c.z - z0 - fw) / ih)
    obj_from_bm('Framed print canvas', bm, canvas, R, smooth=False)
    parts = []
    for nm, (cx, cz, sx, sz) in (('top', (xc, z0 + h - fw / 2, w, fw)), ('bottom', (xc, z0 + fw / 2, w, fw)),
                                  ('left', (xc - w / 2 + fw / 2, z0 + h / 2, fw, h - 2 * fw)), ('right', (xc + w / 2 - fw / 2, z0 + h / 2, fw, h - 2 * fw))):
        parts.append(box(f'Framed print moulding {nm}', (sx, fd, sz), (cx, yw + fd / 2, cz), Wd, R, bevel=0.004))
    for i, o in enumerate(parts): grain_uv(o, 1.6, seed=90 + i)
    bw, bt = 0.008, 0.005                                 # 8 mm antique-brass inner fillet, face 6 mm behind the moulding face
    yb = yw + fd - 0.006 - bt / 2
    for nm, (cx, cz, sx, sz) in (('top', (xc, z0 + h - fw - bw / 2, iw, bw)), ('bottom', (xc, z0 + fw + bw / 2, iw, bw)),
                                  ('left', (xc - iw / 2 + bw / 2, z0 + h / 2, bw, ih - 2 * bw)), ('right', (xc + iw / 2 - bw / 2, z0 + h / 2, bw, ih - 2 * bw))):
        box(f'Framed print brass bead {nm}', (sx, bt + 0.010, sz), (cx, yb - 0.005, cz), br, R, bevel=0.0015)
    return R


def make_sconce(wall_pt, normal, z):
    nx, ny = normal; yaw = math.atan2(-nx, ny)
    R = new_root('Wall sconce', (wall_pt[0], wall_pt[1], z), yaw); br = brass()
    cyl('Sconce backplate', 0.055, 0.012, (0, 0.006, 0), br, R, axis='Y', segs=32, bevel=0.003)
    tube('Sconce arm', [(0, 0.01, 0), (0, 0.08, 0.0), (0, 0.15, 0.04), (0, 0.17, 0.10)], 0.008, br, R, m=10)
    cyl('Sconce cup', 0.022, 0.04, (0, 0.17, 0.12), br, R, segs=24, bevel=0.004)
    shade = mat('pleated saffron linen shade', SAFFRON, rough=0.85, sheen=0.3)
    P = _P(shade)
    if 'Transmission Weight' in P.inputs: P.inputs['Transmission Weight'].default_value = 0.0
    if 'Subsurface Weight' in P.inputs: P.inputs['Subsurface Weight'].default_value = 0.25
    sh = pleated_shade('Sconce pleated shade', 0.115, 0.075, 0.17, 0.135, shade, R); sh.location = (0, 0.17, 0)
    sphere('Sconce bulb', 0.025, (0, 0.17, 0.19), get_mat('Lamp bulb', mat('bulb', '#fff0d8', rough=0.3)), R)
    ld = bpy.data.lights.new(PFX + 'Sconce light', 'POINT'); ld.energy = 6.0; ld.shadow_soft_size = 0.10; ld.color = WARM
    lo = bpy.data.objects.new(PFX + 'Sconce light', ld); _link(lo); lo.parent = R; lo.location = (0, 0.19, 0.20); LOG['created'].append(lo.name)
    return R


def make_chandelier(loc):
    """cream painted 5-arm chandelier, ~650 mm wide: ceiling rose, slim chain, turned column, smooth S/C-scroll arms (12 mm tube),
    bobeches, candle sleeves, small pleated linen shades, a glass drop under each bobeche; 2700 K"""
    R = new_root('Chandelier', loc); paint = mat('chandelier cream paint e8dcc0', '#e8dcc0', rough=0.45)
    shade = mat('chandelier linen shade warm linen', '#ecd9b8', rough=0.85, sheen=0.3, subsurf=0.3)
    glass = bpy.data.materials.get(PFX + 'crystal drop')
    if not glass:
        glass = mat('crystal drop', '#ffffff', rough=0.02); p = _P(glass)
        if 'Transmission Weight' in p.inputs: p.inputs['Transmission Weight'].default_value = 1.0
        p.inputs['IOR'].default_value = 1.5
    frost = bpy.data.materials.get(PFX + 'frosted diffuser')
    if not frost:
        frost = mat('frosted diffuser', '#f6ead6', rough=0.7, subsurf=0.0); fp = _P(frost)
        if 'Transmission Weight' in fp.inputs: fp.inputs['Transmission Weight'].default_value = 0.6
    def lathe(name, prof, mat_, segs=32):
        bm = bmesh.new(); rings = [[bm.verts.new((max(r, 1e-4) * math.cos(2 * math.pi * j / segs), max(r, 1e-4) * math.sin(2 * math.pi * j / segs), z)) for j in range(segs)] for r, z in prof]
        for a_, b_ in zip(rings, rings[1:]):
            for j in range(segs): bm.faces.new((a_[j], a_[(j + 1) % segs], b_[(j + 1) % segs], b_[j]))
        return obj_from_bm(name, bm, mat_, R)
    lathe('Chandelier ceiling rose', [(0.0, -0.045), (0.018, -0.045), (0.022, -0.038), (0.035, -0.034), (0.045, -0.026), (0.055, -0.012), (0.060, -0.004), (0.062, 0.0)], paint)
    lathe('Chandelier plaster rose', [(0.0, -0.004), (0.050, -0.004), (0.070, -0.010), (0.090, -0.012), (0.105, -0.009), (0.115, -0.006), (0.120, -0.002), (0.121, 0.0)], paint, 48)
    torus_arc('Chandelier rose bead', 0.048, 0.004, 0, 2 * math.pi, (0, 0, -0.022), brass(), R, n=40, m=8, plane='XY')
    zc = -0.50
    for i in range(16):
        zl = -0.04 - i * 0.0285
        o = torus_arc(f'Chandelier chain {i}', 0.010, 0.0024, 0, 2 * math.pi, (0, 0, 0), paint, R, n=16, m=6, plane='XZ')
        o.matrix_basis = Matrix.Translation((0, 0, zl)) @ Matrix.Rotation(math.pi / 2 * (i % 2), 4, 'Z') @ Matrix.Diagonal((1, 1, 1.45, 1))
    lathe('Chandelier column', [(0.0, zc + 0.03), (0.010, zc + 0.03), (0.008, zc + 0.0), (0.014, zc - 0.02), (0.009, zc - 0.05), (0.010, zc - 0.10),
                                (0.014, zc - 0.13), (0.020, zc - 0.17), (0.020, zc - 0.20), (0.014, zc - 0.23), (0.009, zc - 0.27), (0.013, zc - 0.31),
                                (0.007, zc - 0.35), (0.0, zc - 0.36)], paint)
    za = zc - 0.20
    for k in range(5):
        a = k * 2 * math.pi / 5 + 0.3; c, s = math.cos(a), math.sin(a)
        def P(r_, z_): return (r_ * c, r_ * s, z_)
        arm = cbez3(P(0.03, za), P(0.13, za - 0.10), P(0.26, za - 0.06), P(0.255, za + 0.06), 40)
        tube(f'Chandelier arm {k}', arm, 0.006, paint, R, m=12)
        scroll = cbez3(P(0.035, za + 0.06), P(0.11, za + 0.10), P(0.17, za + 0.04), P(0.13, za + 0.005), 24)
        tube(f'Chandelier arm scroll {k}', scroll, 0.004, paint, R, m=8)
        ex, ey, ez = arm[-1]
        cyl(f'Chandelier bobeche {k}', 0.034, 0.010, (ex, ey, ez + 0.005), paint, R, segs=32, bevel=0.003)
        cyl(f'Chandelier candle {k}', 0.012, 0.075, (ex, ey, ez + 0.048), paint, R, segs=20)
        sphere(f'Chandelier bulb {k}', 0.013, (ex, ey, ez + 0.096), get_mat('Lamp bulb', mat('bulb', '#fff0d8', rough=0.3)), R, scale=(1, 1, 1.5))
        sh = pleated_shade(f'Chandelier shade {k}', 0.070, 0.042, 0.11, 0.0, shade, R, n=20, depth=0.005); sh.location = (ex, ey, ez + 0.068)
        cyl(f'Chandelier frosted diffuser {k}', 0.064, 0.002, (ex, ey, ez + 0.074), frost, R, segs=32)
        sphere(f'Chandelier drop {k}', 0.014, (ex * 0.93, ey * 0.93, ez - 0.05), glass, R, scale=(1, 1, 1.9), segs=16)
        mx_, my_ = 0.13 * math.cos(a + 0.63), 0.13 * math.sin(a + 0.63)
        sphere(f'Chandelier mid drop {k}', 0.010, (mx_, my_, za - 0.09), glass, R, scale=(1, 1, 1.9), segs=14)
        tube(f'Chandelier mid drop wire {k}', [(mx_, my_, za - 0.072), (mx_ * 0.9, my_ * 0.9, za - 0.04)], 0.0008, paint, R, m=4)
        tube(f'Chandelier drop wire {k}', [(ex * 0.93, ey * 0.93, ez - 0.026), (ex * 0.95, ey * 0.95, ez - 0.004)], 0.0008, paint, R, m=4)
        ld = bpy.data.lights.new(f'{PFX}Chandelier light {k}', 'POINT'); ld.energy = 4.9; ld.shadow_soft_size = 0.03; ld.color = WARM
        lo = bpy.data.objects.new(f'{PFX}Chandelier light {k}', ld); _link(lo); lo.parent = R; lo.location = (ex, ey, ez + 0.10); LOG['created'].append(lo.name)
    return R


def cbez3(p0, p1, p2, p3, n):
    out = []
    for i in range(n + 1):
        t = i / n; a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
        out.append(tuple(a * p0[k] + b * p1[k] + c * p2[k] + d * p3[k] for k in range(3)))
    return out


def make_rug(c, w=2.64, d=2.0):
    R = new_root('Dhurrie rug', (c[0], c[1], FZ))
    swap = os.path.join(HERE, 'v8_nursery_rug.png')
    im = image(swap, 'v8_nursery_rug.png')
    m = img_mat('dhurrie rug r13', im, rough=0.95, uv=True, sheen=0.0, bump=0.15)
    try:                                                            # r13: Base Color driven by a mask, field forced to undyed #e9e1cf
        nt = m.node_tree; p_ = _P(m); src = p_.inputs['Base Color'].links[0].from_socket
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(src, bw.inputs[0])
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.55; mr.inputs['From Max'].default_value = 0.70
        nt.links.new(bw.outputs[0], mr.inputs['Value'])
        hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.6; hs.inputs['Value'].default_value = 0.8; nt.links.new(src, hs.inputs['Color'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['B'].default_value = (*srgb('#eedcc0'), 1)
        nt.links.new(hs.outputs['Color'], mx.inputs['A']); nt.links.new(mr.outputs['Result'], mx.inputs['Factor']); nt.links.new(mx.outputs['Result'], p_.inputs['Base Color'])
    except Exception as e: LOG.setdefault('errors', []).append(f'rug mask: {e!r}')
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(w, d, 0.008), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.003, segments=2, affect='EDGES', clamp_overlap=True)
    bmesh.ops.translate(bm, vec=(0, 0, 0.004), verts=bm.verts); uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for l in f.loops: l[uvl].uv = ((l.vert.co.x + w / 2) / w, (l.vert.co.y + d / 2) / d)
    obj_from_bm('Rug body', bm, m, R, smooth=False)
    fr = mat('rug fringe', '#ece3d0', rough=0.95, sheen=0.4); rnd = random.Random(9); bm = bmesh.new()
    for sx in (-1, 1):
        for i in range(int(d / 0.012)):
            y = -d / 2 + 0.006 + i * 0.012; ln = 0.055 + rnd.uniform(-0.006, 0.006)
            p0 = Vector((sx * w / 2, y, 0.004)); p1 = Vector((sx * (w / 2 + ln), y + rnd.uniform(-0.004, 0.004), 0.0015)); side = Vector((0, 0.0022, 0))
            vs = [bm.verts.new(p0 - side), bm.verts.new(p1 - side), bm.verts.new(p1 + side), bm.verts.new(p0 + side)]
            bm.faces.new(vs if sx > 0 else list(reversed(vs)))
    obj_from_bm('Rug fringe', bm, fr, R, smooth=False)
    return R


def make_drapes():
    """sage linen dress drapes (~#a3b39b, weave normal) on a 25 mm antique-brass rod with finials just under the crown: ripple-fold
    headings at 2.2x fullness on carriers, stacked open on the two piers clear of the balcony jambs; each panel is a Blender cloth
    sim (pinned heading, gravity, floor collision) from an irregular ripple start, so the folds vary in depth and width, swell
    toward the hem and the weighted hem breaks ~10 mm onto the floor"""
    R = new_root('Sage drapes'); br = brass(); rx, rz, ya, yb = X0 + 0.17, 2.685, 0.04, 2.98
    cyl('Drape rod', 0.0125, yb - ya, (rx, (ya + yb) / 2, rz), br, R, axis='Y', segs=20)
    for y, s_ in ((ya, -1), (yb, 1)):
        sphere(f'Drape finial {s_:+d}', 0.026, (rx, y + s_ * 0.022, rz), br, R)
        cyl(f'Drape finial collar {s_:+d}', 0.016, 0.012, (rx, y + s_ * 0.004, rz), br, R, axis='Y', segs=16)
    for y in (ya + 0.10, yb - 0.10):
        cyl(f'Drape bracket {y:.2f}', 0.007, 0.17, (X0 + 0.085, y, rz), br, R, axis='X', segs=10)
        cyl(f'Drape rose {y:.2f}', 0.025, 0.012, (X0 + 0.009, y, rz), br, R, axis='X', segs=20)
    lin = bpy.data.materials.get(PFX + 'drape sage linen r10')
    if not lin:                                                    # sage linen #9caf94, weave normal, 15 % translucency
        lin = linen_weave('drape sage linen r10', '#9caf94', 300, 0.35); nt = lin.node_tree; p_ = _P(lin)
        p_.inputs['Roughness'].default_value = 0.8
        if 'Sheen Weight' in p_.inputs: p_.inputs['Sheen Weight'].default_value = 0.0
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); tr = nt.nodes.new('ShaderNodeBsdfTranslucent')
        src = p_.inputs['Base Color'].links[0].from_socket if p_.inputs['Base Color'].links else None
        if src: nt.links.new(src, tr.inputs['Color'])
        else: tr.inputs['Color'].default_value = p_.inputs['Base Color'].default_value
        ms = nt.nodes.new('ShaderNodeMixShader'); ms.inputs['Fac'].default_value = 0.0    # opaque (review r9)
        nt.links.new(p_.outputs['BSDF'], ms.inputs[1]); nt.links.new(tr.outputs['BSDF'], ms.inputs[2]); nt.links.new(ms.outputs['Shader'], out.inputs['Surface'])
    lining = mat('drape lining cotton r12', '#ece4d2', rough=0.9)        # opaque lining on the window side
    floor = None
    bmf = bmesh.new(); bmesh.ops.create_grid(bmf, x_segments=1, y_segments=1, size=2.0)
    bmesh.ops.translate(bmf, vec=(rx, 1.5, FZ + 0.001), verts=bmf.verts); floor = obj_from_bm('Drape floor collider (temp)', bmf, None, None, smooth=False)
    rnd = random.Random(7)
    for k, (y0, y1) in enumerate(((0.07, 0.50), (2.585, 2.95))):        # stack widths on the piers, both clear of the jambs (0.555 / 2.573)
        top = rz - 0.03; L = top - FZ + 0.016                              # weighted hem: clean ~20 mm break on the floor
        nfold = 5; lam = (y1 - y0) / nfold; res_y = 0.012; nv = int(round(L / 0.025))
        # ripple fold at ~2.2x: per-fold depth irregular, swelling toward the hem
        amps = [rnd.uniform(0.85, 1.2) for _ in range(nfold * 2 + 2)]
        ny = int(round((y1 - y0) * 2.2 / res_y)); bm = bmesh.new(); grid = {}; pins = []
        for jv in range(nv + 1):
            z = top - L * jv / nv; zf = jv / nv
            for iu in range(ny + 1):
                t = iu / ny; y = y0 + (y1 - y0) * t; ph = (t + 0.20 / (2 * nfold) * math.sin(2 * math.pi * t * 3.3 + k * 1.7)) * nfold * 2 * math.pi
                fi = min(int(t * nfold * 2), len(amps) - 1)
                A = 0.052 * amps[fi] * (1 + 0.35 * zf) * (1 + 0.08 * math.sin(3.1 * zf + fi))
                x = rx + A * math.sin(ph + 0.25 * math.sin(zf * 2.3 + fi)) + 0.004 * math.sin(zf * 9 + iu * 0.3)
                lead = t if k == 0 else 1 - t                                 # leading edge toward the opening, 30-50 mm off-plane
                x += 0.042 * max(0.0, (lead - 0.88) / 0.12) ** 1.5 * min(1.0, zf * 4)
                v = bm.verts.new((x, y + 0.006 * math.sin(zf * 5 + fi) * zf, max(z, FZ + 0.004))); grid[jv, iu] = v
                if jv == 0: pins.append(v.index if False else (jv, iu))
        for jv in range(nv):
            for iu in range(ny): bm.faces.new((grid[jv, iu], grid[jv, iu + 1], grid[jv + 1, iu + 1], grid[jv + 1, iu]))
        bm.verts.index_update(); pin_idx = [grid[0, iu].index for iu in range(ny + 1)]
        o = obj_from_bm(f'Drape {k}', bm, lin, R)
        vg = o.vertex_groups.new(name='pin'); vg.add(pin_idx, 1.0, 'REPLACE')
        cm = floor.modifiers.new('v8n_collision', 'COLLISION'); floor.collision.thickness_outer = 0.003; floor.collision.cloth_friction = 15
        cl = o.modifiers.new('v8n_cloth', 'CLOTH'); st = cl.settings
        st.quality = 6; st.mass = 0.35; st.air_damping = 3.0; st.vertex_group_mass = 'pin'
        st.tension_stiffness = 25; st.compression_stiffness = 25; st.shear_stiffness = 10; st.bending_stiffness = 1.8
        cl.collision_settings.distance_min = 0.004; cl.collision_settings.use_self_collision = False
        sc = bpy.context.scene; fs, fe, fc = sc.frame_start, sc.frame_end, sc.frame_current
        sc.frame_start, sc.frame_end = 1, max(fe, 50); cl.point_cache.frame_start = 1; cl.point_cache.frame_end = 50
        for f in range(1, 51): sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
        old = o.data; o.modifiers.clear(); o.data = me; me.name = old.name
        if old.users == 0: bpy.data.meshes.remove(old)
        for p_ in me.polygons: p_.use_smooth = True
        floor.modifiers.remove(floor.modifiers['v8n_collision']); sc.frame_start, sc.frame_end = fs, fe; sc.frame_set(fc)
        me_ = o.data
        if sum(pl.normal.x * pl.area for pl in me_.polygons) < 0:        # face normals toward the room (+x)
            bmn = bmesh.new(); bmn.from_mesh(me_); bmesh.ops.reverse_faces(bmn, faces=bmn.faces); bmn.to_mesh(me_); bmn.free()
        # lining: a separate layer stitched inside, 35 mm narrower than the face, 4 mm behind it, stopping above the hem
        bml = bmesh.new(); bml.from_mesh(me_); yc_ = (y0 + y1) / 2; ksh = ((y1 - y0) - 0.120) / (y1 - y0)
        for v in bml.verts:
            n_ = v.normal.copy(); v.co.y = yc_ + (v.co.y - yc_) * ksh; v.co -= n_ * 0.007; v.co.x -= 0.004
        bmesh.ops.delete(bml, geom=[v for v in bml.verts if v.co.z < FZ + 0.085], context='VERTS')
        bml.free()                                                  # r13: no separate lining layer (it read as white strips)
        # weighted 100 mm double hem: the bottom band doubled on the room side
        bmh = bmesh.new(); bmh.from_mesh(me_); zmin = min(v.co.z for v in bmh.verts)
        bmesh.ops.delete(bmh, geom=[v for v in bmh.verts if v.co.z > zmin + 0.10], context='VERTS')
        for v in bmh.verts: v.co += v.normal * 0.0028
        bmh.free()                                                  # r14: single turned hem, no offset cuff layer
        solidify_apply(o, 0.0015, 0.0)
        for i_ in range(nfold * 2 + 1):                                    # ripple-fold carriers at the heading, spacing jittered +-15 %
            step = (y1 - y0) / (nfold * 2); y = y0 + step * i_ + (rnd.uniform(-0.15, 0.15) * step if 0 < i_ < nfold * 2 else 0.0)
            torus_arc(f'Drape carrier {k}.{i_}', 0.018, 0.0028, 0, 2 * math.pi, (rx, y, rz), br, R, n=18, m=6)
    bpy.data.objects.remove(floor, do_unlink=True)
    if 'v8_nursery Drape floor collider (temp)' in LOG['created']: LOG['created'].remove('v8_nursery Drape floor collider (temp)')
    return R


def make_fill_lights():
    """soft daylight fill from the balcony door INTO the room (it used to face the window wall and wash the drapes / piers mint), a
    2700 K bounce up onto the ceiling and a warm bounce back onto the window wall; all invisible to camera"""
    R = new_root('Fill lights')
    for nm, loc, rot, size, en, col in (('window fill', (X0 + 0.30, 1.56, 1.25), (0, -math.pi / 2, 0), (2.0, 2.2), 90.0, (1.0, 0.92, 0.82)),
                                        ('ceiling bounce', (-6.0, 1.4, 2.62), (math.pi, 0, 0), (1.6, 1.6), 75.0, WARM),
                                        # warm room bounce back onto the window wall (drape folds, jamb piers): the floor / wall bounce
                                        # a real room returns; keeps the shaded sage from going olive and the sunlit piers from going mint
                                        ('window wall warm bounce', (X0 + 1.05, 1.56, 1.15), (0, math.pi / 2, 0), (3.2, 2.4), 45.0, (1.0, 0.84, 0.66))):
        ld = bpy.data.lights.new(PFX + nm, 'AREA'); ld.shape = 'RECTANGLE'; ld.size, ld.size_y = size; ld.energy = en; ld.color = col
        lo = bpy.data.objects.new(PFX + nm, ld); _link(lo); lo.parent = R; lo.location = loc; lo.rotation_euler = rot
        try: lo.visible_camera = False; lo.visible_glossy = False
        except Exception: pass
        LOG['created'].append(lo.name)
    return R


# ---------------------------------------------------------------- main
def apply(log=print):
    """defensive: runs in one chain with every package; each step is isolated, a failing step is logged (LOG['errors']) and skipped,
    never raised, and any temporary cloth / collision modifiers and frame changes are restored"""
    sc = bpy.context.scene
    if sc.get('v8_nursery_applied'): log('v8_nursery: already applied'); return LOG
    LOG.setdefault('errors', []); f0 = sc.frame_current
    gy = math.pi - math.radians(15)
    steps = [
        ('openings', lambda: refresh_openings(log)),
        ('remove_old', lambda: remove_old()),
        ('floor', lambda: make_floor()),
        ('walls', lambda: make_walls()),
        ('joinery', lambda: make_joinery()),
        ('crib', lambda: make_crib((-5.60, Y0 + 0.050 + 0.39, FZ + 0.008), math.pi)),       # south wall, back clear of the ogee cap
        ('glider', lambda: make_glider((-7.12, 0.335, FZ + 0.008), gy)),                     # SW corner, angled 15 deg toward the crib
        ('pouf', lambda: make_pouf((-6.66, 1.00, FZ + 0.006), 0.3)),                        # round knit footstool in front of the glider
        ('drum table', lambda: make_drum_table((-7.38, 1.05, FZ + 0.008))),                 # beside the glider (window side)
        ('daybed', lambda: make_daybed((-5.97, YN - 0.050 - 0.42, FZ), 0.0)),     # 0.92 m clear in front of the joinery               # alone on the north wall
        ('chandelier', lambda: make_chandelier((-6.00, 1.15, CEIL))),
        ('rug', lambda: make_rug((-6.125, 0.92), w=2.95, d=2.30)),
        ('drapes', lambda: make_drapes()),
        ('fill lights', lambda: make_fill_lights()),
        ('tame sheen', lambda: tame_sheen()),
    ]
    for name, fn in steps:
        try:
            fn()
        except Exception as e:                                       # never fail the whole chain
            import traceback; LOG['errors'].append(f'{name}: {e!r}'); log(f'v8_nursery: step {name} FAILED, skipped: {e!r}')
            traceback.print_exc()
            for o in bpy.data.objects:                               # leave no simulation modifiers behind
                for m in list(getattr(o, 'modifiers', [])):
                    if m.name.startswith('v8n_'): o.modifiers.remove(m)
    try:
        tmp = bpy.data.objects.get(PFX + 'Drape floor collider (temp)')
        if tmp: bpy.data.objects.remove(tmp, do_unlink=True)
        if sc.frame_current != f0: sc.frame_set(f0)
        bpy.context.view_layer.update()
    except Exception as e: LOG['errors'].append(f'cleanup: {e!r}')
    sc['v8_nursery_applied'] = 1
    log(f"v8_nursery: removed {len(LOG['removed'])} objects, created {len(LOG['created'])}, errors {len(LOG['errors'])}")
    return LOG


REVIEW_NOTES = {
    '1 mural': 'Replaced by the client jungle-walk artwork (references/nursery-mural/jungle_walk_2880x1440.png), composed round the wall chain at '
               '792 src px/m (elephant ~0.6 m, banyan/mango ~1.6 m) by v8_nursery_mural_compose.py -> v8_nursery_mural.png (8813x1440). Elephants once, '
               'over the daybed (north/hero wall); south wall = mirrored mango+bamboo, banyan+langur, deer, parakeets over the passage door; cream kept at '
               'the sconce, window and joinery; lowest 150 mm fades to cream; paper grain; matte roughness 0.8.',
    '2 daybed': 'Rebuilt per nursery-daybed-ref: walnut satin, 45 mm platform with timber showing on 3 sides, 4 tapered 60->45 mm legs set in 120 mm, '
                'oatmeal woven-linen mattress (top 0.42 m), full-length 180 mm bolster at the wall, one chunky-knit ochre cushion with crease/sag, '
                'sage throw draped over the foot; old pad and slab removed.',
    '3 layout': 'Daybed alone on the north wall; crib on the south wall; glider in the SW corner angled 15 deg to the crib, drum table beside it, '
                'ottoman in front on the rug; rug 2.5 x 2.0 under the glider/ottoman/crib front legs; >= 0.6 m between groups; 0.95 m+ walkways; '
                'furniture 70-150 mm off door casings.',
    '4 chandelier': 'Rebuilt: cream ceiling rose, slim chain, turned 40 mm column, 5 smooth S/C-scroll arms (12 mm tube), bobeches, candle sleeves, '
                    '140 mm pleated linen shades, a glass drop per arm, ~0.65 m wide, 2700 K.',
    '5 crown': 'Matte painted ochre #c9a24a, roughness 0.6, no grain; stepped cove 170 mm drop with 3 fillets; continuous over joinery and window wall; '
               '25 mm antique-brass drape rod with finials at 2.685 m just under it.',
    '6 sage': "Shared 'Sage paint' #a3b39b eggshell with roughness variation; 40 mm ogee cap with shadow step; 100 mm base rail with 3 mm bevel and "
              '6 mm shadow gap; wainscot stops at the casings; teak architrave round the passage opening.',
    '7 knobs': "28-30 mm antique-brass mushroom knobs (shared 'Antique brass', lighter patina) on every drawer, door and the crib drawer.",
    '8 niche': 'Sage shelves with 25 mm nosing; LED in a channel behind a 10 mm lip with an opal diffuser at low emission + camera-invisible area '
               'wash lights -> even wash, no streaks.',
    '9 light': 'Camera-invisible window fill (200 W area, behind the sheers) + 2700 K ceiling bounce; sconce lowered to 6 W, wider, moved into clear '
               'cream space; whites ~240-245 at p99.',
    '10 cameras': 'Level 24 mm cameras at 1.42-1.50 m; crib_wall shows the whole crib; joinery excludes the chandelier; glider_corner has no crib '
                  'rail in the foreground; daybed shows the whole daybed without cutting the ottoman.',
    '11 crib': 'Pillow/blanket removed; fitted sheet; folded sage muslin over the end rail.',
    '12 lumbar': '500 x 300 pillow with soft centre crease and contrast ochre piping (indigo/ochre block print per the boy palette).',
    '13 pitara': 'Domed old-teak box 300 x 200 x 180 with antique-brass corner straps, lid straps, hasp and lock.',
    'boy palette': 'No pink anywhere: dusty-blue drum table, indigo block-print lumbar, sage/ochre dhurrie, sage muslin + throw, wooden elephant in the niche.',
}


REVIEW_R2 = {
    'H mural continuity': 'One continuous scene: a painted misty-hill horizon + sandy ground band at the artwork heights wraps all walls unbroken; north wall '
                          'carries the artwork from the banyan to the bamboo (opaque, no vignette); the crib wall carries the artwork\'s palms + deer keyed onto '
                          'the same band (no rectangles); horizon height identical on every wall.',
    'H motif repeats': 'Each motif once: banyan/langur, elephants, parakeets, mango, bamboo on the daybed wall only; palms + deer on the crib wall only.',
    'H colour direction': f'Hero colours indigo {INDIGO} + saffron {SAFFRON} + peacock {PEACOCK} with leaf green from the mural: indigo piped mattress, '
                          'indigo/ochre block-print ottoman (80 mm flowers, the patterned hero piece) + matching daybed cushion, indigo/ochre rug borders, '
                          'saffron knit cushion, saffron lumbar + throw on the glider, saffron sconce shade, peacock drum table. No pink.',
    'H daybed': 'Dark satin walnut (tinted veneer on per-part grain UVs) 40 mm rim + 60 mm square legs set 120 mm in; sage pad removed; real displaced '
                'chunky-knit cushion (V-stitch columns) with crease + sag; indigo woven-linen mattress with piped edges and slight sag; oatmeal bolster.',
    'M doors orange': 'OUT OF SCOPE: the door leaves/linings use the flat-wide shared material \'Door teak\' (same objects seen from passage/bath); '
                      'retune it globally to old teak. In scope done: crib re-textured pale natural oak with per-part UV grain + micro-bevels; passage '
                      'architrave, wainscot base rail and joinery plinth in old teak.',
    'M framing': 'crib_wall from the NE corner (whole crib incl. feet, glider, ottoman, table); glider_corner turned toward the room, curtain on the '
                 'right edge, ottoman and table in frame; door_view clear of the chandelier.',
    'M glider': 'Rebuilt: tight raked back, slim track arms, piped seams, crushed seat cushion, walnut glider base on tapered legs, oatmeal linen weave.',
    'L sconce': 'Moved 300 mm toward the window into clear cream sky; saffron pleated linen shade.',
    'L pitara': 'Table enlarged to 450 mm in peacock lacquer; pitara 300x200x180 with AO edge wear / darkened recesses, carved front, brass straps, hasp, lock.',
    'L niche': 'Basket replaced by a Channapatna lacquer ring stacker (indigo/saffron/green/peacock); niche LED -30 %.',
    'L chandelier': '120 mm cream ceiling rose with brass bead, column slimmed to ~40 mm, 10 glass drops, warm ivory translucent shades, bulbs 9 W.',
    'L balcony path': 'Daybed moved 80 mm toward the room door: >= 0.94 m clear in front of the balcony opening.',
    'L skirting': 'Wainscot has a 100 mm old-teak base rail (3 mm bevel) with a shadow gap; joinery plinth is a 100 mm teak skirting.',
    'L STYLE.md': 'OUT OF SCOPE (orchestrator file): nursery line should read indigo/saffron/sage hero palette + jungle_walk_2880x1440.png.',
    'L ceiling disc next door': 'OUT OF SCOPE: adjacent room package.',
}


REVIEW_R5 = {
    'glider': 'Verified no old v5 armchair or duplicate glider overlaps the spot (only v8_nursery Glider parts). Body rebuilt from scratch: rounded track '
              'arms (profile swept along y, 68 mm top radius, soft 35 mm nose) with self-piped front panels; separate seat cushion (crushed 18 mm, '
              'side bulge, self welts top and bottom); tight back raked 15 deg; body lifted 150 mm on a walnut base (20 mm plinth frame, two curved '
              'runners, antique-brass swing links) with a small camera-invisible fill so the base reads; lumbar without piping, with ears and sag; '
              'peacock throw = Blender cloth sim over the window-side arm, subdivided, displaced chunky knit (26 x 20 mm stitches, 9 mm), 60 mm fringe. '
              'Close-up: nursery_glider_detail.jpg.',
    'ottoman': 'CLIENT DECISION: the printed box ottoman is removed (box, print, legs) together with the matching daybed print cushion. '
               'Replaced by a round saffron chunky-knit pouf (450 x 320 mm) in front of the glider: barrel profile, soft domed top with a slight '
               'sag, squashed flat where it sits with the belly bulging just above the floor, displaced knit (44 paired V-stitch columns round the '
               'circumference, 15 mm deep, no seam), no print, no legs. The mural is the one patterned hero. Indigo repeats: daybed mattress, '
               'indigo slub-linen daybed cushion (replaces the print cushion), rug border stripes.',
    'rug': 'Field is now plain cream wool (tonal abrash, weft ribs, no motifs); indigo / saffron / peacock striped ends and borders kept.',
    'daybed': 'Mattress rebuilt: 30 mm edge round, 12 mm plan corner radius, 12 mm sag, 6 mm dark-indigo piping top and bottom, coarser slub '
              'weave bump; bolster with 5 mm belly sag, piped ends, pleated gathered end caps into covered buttons; knit cushion = real displaced '
              'paired V-stitch chunky knit (~17 mm lobes, 14 mm deep) with crease; print cushion uses the new block print.',
    'framing': 'crib_wall: square to the wall at 1.45 m, 26 mm, from the north wall (door casing a <5% sliver at the left edge, print uncut); '
               'glider_corner: 26 mm, near-level (shift -0.12), turned into the room so the balcony is a sliver; window_wall: camera stepped past '
               'the crib and ottoman, 1.55 m, slider and both drapes centred, nothing in the foreground.',
    'crib wall': 'CLIENT DECISION: the framed print and its frame are removed; the crib wall is continuous wallpaper from the cap rail to the '
                 'crown and from the window corner to the passage-door casing and over the door head (no frame, border or alpha). Every column '
                 'is a real artwork column at the hero-wall scale and ground line: deer + palms centred over the crib, banyan + langur, the '
                 'elephant pair and parakeets toward the window corner (sconce in the misty-hill band), bamboo + mango by the door joined on '
                 'the artwork wrap seam (x 2880 | 0), mango canopy mirrored over the door head. Per wall: 1 deer, 1 langur, 2 elephants, 2 parakeets.',
    'low items': 'Pitara: flat-lidded 280 x 180 x 150 painted box (saffron lac body with cream painted border, indigo lid, worn edges, brass corner '
                 'caps + hasp) set off-centre on the drum beside the new bead table lamp. Chandelier: bulbs -30%, frosted diffuser discs in the shades, 120 mm plaster rose. Joinery: '
                 'one larger piece per shelf (basket of muslin rolls / trailing plant in a terracotta pot / books + elephant / teddy + stacker), '
                 'varied books (indigo 240 standing, saffron leaning, two flat), door and drawer bevels 5 mm, frame bevels 2.8 mm.',
    'table lamp': 'The shared gourd table lamp #83 stays removed; the nursery has its own lamp on the drum table: turned wooden-bead column '
                  '(graduated oak and walnut beads, antique-brass spacers) on a walnut foot, solid saffron linen drum shade with self trim, 4 W '
                  '2700 K, ~600 mm; no cane or rattan.',
    'skirting': 'The wainscot carries its own skirting: 100 x 24 mm old-teak base rail (old_teak_uv, the same tone as the passage '
                'architrave and joinery plinth) on every wall run of the room (N, W piers, S, E strip), mitred 45 deg at the three inside '
                'corners (cap rail too), stopping square at the bath-door opening, the balcony lining, the passage-door casing and the '
                'joinery plinth. Low preview: nursery_skirting_detail.jpg.',
    'mural': 'Hero-wall artwork now ends on a 20 mm antique-brass bead from the cap rail to the crown on the bath-door jamb line; bottom fade '
             'removed (ground band at full strength onto the cap).',
}


REVIEW_R7 = {
    'trailing plant': 'Rebuilt: string-of-pearls in a terracotta pot set forward on the middle shelf, 7 irregular strands (160..450 mm) over '
                      'the rim, lying on the shelf with wander, the longer ones curling over the nosing and hanging just in front of it; '
                      'BVH check: 0 intersections with any joinery part, lowest pearl z 1.547 (none past the shelf below).',
    'wallpaper corner to corner': 'Daybed wall paper now runs over the bath-door head and on round the NW corner across the window pier to '
                                  'the lining (horizon continuous round the corner, door_view); the full-height brass bead is removed. '
                                  'The crib-wall paper also runs round the SE corner along the east strip to the joinery.',
    'no repeated figures': 'Elephants, langur/banyan and parakeets only on the daybed wall. Crib wall: open misty landscape span (artwork '
                           'fern foreground, hills retuned to the artwork horizon, tone-matched at the joint) from the window corner, then '
                           'palms + deer over the crib, bamboo + mango, mango canopy over the door head; the banyan canopy dissolves into '
                           'sky above the deer.',
    'drum table': 'Rebuilt as one clean lathe: level 420 x 500 drum, 3 mm top bevel, antique-brass foot ring; no booleans.',
    'drapes': 'Cloth-sim sage linen (#a3b39b, weave normal): ripple-fold headings at 2.2x on carriers, irregular per-fold depth swelling '
              'toward the hem, weighted hem breaking ~10 mm on the floor; stacked on the piers clear of both balcony jambs; rod with finials.',
    'framing': 'crib_wall 24 mm, 1.5 m, square, door casing <= 3%. Crown + whole pouf cannot both fit square at 24 mm from the room depth '
               '(crown needs +24 deg, pouf base -42 deg vs 50 deg vertical FOV); furniture kept whole, crown shown in chandelier_rose / '
               'window_wall. window_wall: 24 mm vignette, rod + finials, both drapes, glider corner, whole pouf and lamp, nothing cut at '
               'the bottom.',
    'skirting colour': 'Old teak authored at its true albedo (texture mean x tint 0.283/0.151/0.074 = #7a4e2c) on skirting, architrave '
                       'and joinery plinth; the red read came from the 2700 K light, now judged under the 3500 K grade; stop views skirting_casing (passage casing) and skirting_jamb (balcony jamb + bath opening; sheers and '
                       'drapes hidden for that detail).',
    'render grade': 'Previews use the global grade: 2700 K lamps, camera white balance 3500 K. All albedos are true colour: oak #c4a67a, '
                    'walnut #5f3e26, old teak #7a4e2c, indigo #34477a (was pre-compensated #0b2680), saffron #d39a35, peacock #2f6f78.',
    'low': 'Wall sconce removed (less saffron in the glider corner); lumbar is indigo cotton (bump, low specular); throw re-simulated onto '
           'the seat with fringe; pitara 240 x 160 x 130 with #2f3a6e lid, off-centre; plaster rose + canopy shown in chandelier_rose.',
}


REVIEW_R8 = {
    'crib wall (HIGH)': 'Full-opacity artwork from the window inside corner to the joinery, no fades and no column edges: deer + palms with '
                        'the block edge on the window corner (a real stop), then on the artwork wrap seam into a bamboo / palm / mango grove '
                        'continued by reflection about the bamboo (x 2880) and the mango crown edge (x 2090) across the crib, over the door '
                        'head and round the SE corner to the joinery. Horizon and ground line at the hero-wall heights. No animal from the '
                        'daybed wall. No peacock or myna exists in the approved artwork, so none was invented.',
    'drum table': 'The "wedge" was the glider base fill light, which after the glider rotation sat beside the drum (inside the pouf); removed. '
                  'Drum = one lathe, deep peacock lacquer #1f5f6b, roughness 0.45-0.55 with brush bump, brass foot ring.',
    'grade': 'Camera WB 4200 K for all nursery previews (all are daylight-dominated); lamps stay 2700 K; albedos unchanged.',
    'crib_wall framing': 'Kept as the wallpaper + furniture vignette (24 mm, 1.5 m, square, door casing <= 3%): crown + whole pouf cannot fit '
                         'square in this room depth at 24 mm. Crown-proof views: door_view, from_bath_door, chandelier_rose, window_wall.',
    'chain': 'Previewed on v5 -> v8_wallfix (apartment-13c c56cdeb) -> v8_nursery. Openings are read at apply time by v5 name with the '
             "'v8_wallfix ' fallback (bath door, passage door, balcony slider: heads now 2.40, passage door 900 mm), so the paper, wainscot, "
             'skirting plinth blocks, passage architrave and bath-door backing follow them; the east-strip face follows the v8_wallfix NW-1 RCC '
             'section (x -3.719); the joinery now starts at y 0.66 so the wider passage-door leaf parks clear of it. apply() is defensive: '
             'every step isolated, failures logged in LOG[errors], temporary sim modifiers removed, frame restored.',
    'integration (W build 4)': 'Floor planks + joint base clipped 2 mm inside the real faces (north face YN, east face with a notch round '
                               'the NW-1 RCC section); crown follows the RCC face; joinery section A backs onto the RCC face, every joinery '
                               'back sits 2 mm off the wall, plinth / counter split at the RCC; passage architrave R dropped where the jamb is '
                               'flush with the RCC. Remaining BVH pairs are face contacts only (penetration 0).',
    'lows': 'drapes: fold spacing jitter +-15%; pearls 5-9 mm, varied spacing, pointed tips, 3 greens, curving strands, pearl mound; pouf '
            '500 x 380, saffron wool #d9a03a with sheen, chunkier 30 mm loops; crib fitted pale-saffron cotton sheet (crushed top, elastic '
            'tuck) and 3x finer oak grain; glider back raked 18 deg, indigo linen lumbar with welt (roughness 0.7); pitara lid #2f3c7a '
            'roughness 0.6; daybed: one small indigo-saffron block-print cushion, bolster linen texture + ties, mattress compression; '
            'skirting butts into 20 mm old-teak plinth blocks at the balcony jambs and bath opening; daybed moved 50 mm west (0.92 m '
            'clear in front of the joinery); chandelier cream #e8dcc0 with warm-linen shades; plan_check cut above the joinery; cane '
            'balcony chairs (balcony package) hidden in nursery previews.',
}


REVIEW_R9 = {
    'pouf': 'Rebuilt as chunky CABLE-KNIT wool, 500 x 380: side = 12 repeats of a braided 2-strand cable between purl ridges and two '
            'stockinette loop columns (~24 mm loops), displacement up to 22 mm; top = a planar loop field (no radial pleats); waist '
            'bulge, domed top with a slight sag; saffron wool #d9a03a, sheen 0.3, roughness 0.8, light groove darkening. Moved to '
            '(-6.66, 1.00), clear of the glider and the crib. pouf_detail.jpg.',
    'sage': "Drapes #9caf94 linen with 15 % translucency and an opaque cream lining on the window side; 'Sage paint' #9db095 where this "
            'package creates it; skirting_jamb rendered at -0.3 EV.',
    'pitara lid': 'The lavender was the pointiness wear: on the coarse box every top-face vertex is an edge vertex, so the ochre/brown '
                  'wear tinted the whole face. Lid wear off, indigo #2f3c7a, roughness 0.65, specular 0.15, no coat; body wear 0.15.',
    'print hero': 'Glider seat cushion upholstered in the small indigo-saffron Bagru print matching the daybed cushion (self-piped '
                  'indigo welts); daybed mattress deepened to #2a3a70.',
    'lows': 'glider back raked 14 deg; throw fringe on both ends (seat-side fringe trails on the cushion); passage runner (pink, passage '
            'package) hidden in skirting_casing only.',
    'crib_wall': '26 mm, 1.5 m, square, cx -6.96: hall casing and brick excluded; slider ~22 %; whole pouf impossible from this square '
                 'view (see message).',
}


REVIEW_R10 = {
    'base': 'v5 -> v8_wallfix @ad87e9d -> v8_nursery.',
    'drapes (HIGH)': 'Opaque: translucency 0, roughness 0.8, sheen 0, albedo #9caf94, real second layer (cream lining shell on the window '
                     'side); 20 mm floor break; +-15 % pleat jitter. Root cause of the mint: the "window fill" area light sat 0.30 m from '
                     'the window wall FACING it (200 W) and washed the drapes and piers; it now faces into the room (90 W, slightly warm) '
                     'and a 45 W warm bounce returns onto the window wall.',
    'jamb pier': "Pier panel, frames, cap rail = shared 'Sage paint'; mint was the same window-fill wash (fixed above).",
    'pouf': 'Instanced knit: every stitch is a V of two ~20 mm roving lobes (~28 x 26 mm) on a smooth wool core, rows following the '
            'barrel, 4 braided 2-strand cable columns (tubes), top knitted in concentric rounds into a 40 mm gathered centre with an '
            '18 mm dome sag; +-5 % size / tone per stitch; sheen 0.35, roughness 0.8, fibre-fuzz bump. pouf_detail reframed.',
    'crib': 'Fitted indigo-on-cream ticking-stripe cotton sheet with corner tension wrinkles; peacock muslin cloth-simulated over the '
            'near rail; folded indigo block-print quilt at the foot.',
    'lows': 'daybed mattress #24336a with no sheen; bolster ties (loop tabs) removed; pitara lid #232d62 (lit target ~#3a4680); glider '
            'seat cushion crowned 10 mm and the Bagru repeat at 0.6x, throw re-simulated over the arm with fringe both ends; plinth '
            'blocks 30 x 36 mm butted into the reveal edge, shared old teak. The beige panel above the bath door is inside the '
            'v8_wallfix door frame (between the 2.1 m leaf and the 2.40 m lining head), so it belongs to v8_wallfix, not this package.',
}


REVIEW_R11 = {
    'crib styling': 'Muslin: cloth sim at 0.6 mm (solidify), sheen 0.2, transmission 0.3, crinkled gauze bump, soft fold over the near '
                    'top rail, ~180 mm uneven drop. Quilt: 3 layers folded in thirds (350 x 250 x ~40) with rounded folds at alternate '
                    'ends, kantha running-stitch rows in cream thread, slight slump. Sheet: ticking stripe, corner tension wrinkles at '
                    'all 4 corners, 4 mm centre sag, pocket seam.',
    'drape form': 'Lining is a separate layer stitched inside: 35 mm narrower than the face, 4 mm behind it, ending above the hem, so it '
                  'never shows past the leading edge. Carriers jittered +-15 %; 100 mm double hem; stiffer linen (bending 1.8) for a '
                  'clean ~20 mm floor break; leading edge 40 mm off-plane.',
    'lows': 'rug border indigo #2f3c7a, undyed cotton field #e9e1cf; bolster cord binding + tassel at the gathered ends (no knob); '
            'mattress 13 mm compression under the cushions; glider back rake 20 deg on the mesh, lumbar linen with a saffron welt, '
            'throw knit bump softened; pitara lid #1c2450, roughness 0.75, specular 0.08; pouf albedo #d6952f with +-5 % value and '
            'small hue drift per stitch; drum lacquer #1f6f73; lamp shade cream linen; crib_wall shift -0.068 (pitara and lamp foot in, '
            'pouf out); mural: south window pier now full bamboo/mango ink to the corner; the Bathroom 1 roll holder hidden in '
            'skirting_jamb (bathroom package).',
}


REVIEW_R12 = {
    'bpy check': 'In the r11 build the lining object/material existed (Drape k lining, own cream material) but was only 56 mm narrower '
                 'in total and followed every fold 4 mm behind, so it showed at the pulled-forward leading edge; the rug image held the '
                 'new albedos (field ~#e9e1cf, borders #2f3c7a), the cool look is the daylight grade; the muslin had transmission 0.3, '
                 'sheen capped 0.15 by tame_sheen.',
    'fixes': 'Lining 120 mm narrower (60 mm each side), 7 mm behind the face plus 4 mm toward the wall, tint #ece4d2; muslin dusty '
             'peacock #3f8f92; quilt in its own kantha patchwork cloth (saffron / indigo) with cream running stitch; glider back rake 14 '
             'deg; every preview graded at 5000 K (one step for the room), ladder rows still logged.',
}


def write_json(path):
    roots = [n for n in LOG['created'] if bpy.data.objects.get(n) and bpy.data.objects[n].parent is None]
    json.dump({**LOG, 'created_roots': roots, 'review_round1': REVIEW_NOTES, 'review_round2': REVIEW_R2, 'review_round5': REVIEW_R5, 'review_round7': REVIEW_R7, 'review_round8': REVIEW_R8, 'review_round9': REVIEW_R9, 'review_round10': REVIEW_R10, 'review_round11': REVIEW_R11, 'review_round12': REVIEW_R12}, open(path, 'w'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    src, dst = a[0], a[1]
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src))
    apply()
    write_json(os.path.join(HERE, 'v8_nursery.json'))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(dst), compress=True)
    print('saved', dst)
