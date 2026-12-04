"""v8 package 'nursery': Bedroom 1 (x -7.869..-3.569, y -0.283..3.067) becomes a baby room following the client references
references/client/nursery-ref.jpg (+ nursery-daybed-ref.jpg), adapted to the room's real walls, balcony door and doors.

    import v8_nursery; v8_nursery.apply()              # on the open blend (idempotent)
    python3 v8_nursery.py in.blend out.blend            # CLI; also writes v8_nursery.json next to this file

Removed: adult bed, both nightstands (+ lamps and their point lights), desk, desk lamp (+ light), desk chair, cane armchair, floor
plant, old rug, the wardrobe (it becomes the sage built-in joinery) and the cane ceiling pendant (+ its light; the chandelier replaces it).
Built (every object named 'v8_nursery ...', all in the collection 'v8_nursery objects'):
  - herringbone oak floor (0.09 x 0.45 m planks, 4 mm) over the room floor;
  - hand-painted garden mural (palms, fruit trees, deer, flamingos, blossoms in sage / blush / ochre on cream; texture
    v8_nursery_mural.png from v8_nursery_tex.py) on every wall that is not joinery, above a sage panelled wainscot (dado cap at
    0.965 m, picture-frame mouldings). Both run in one continuous band round the corners (u = distance along the wall chain) and stop
    only at the door / balcony-door openings (audit #12); a deep gilded-ochre crown moulding runs round the whole room, joinery included;
  - floor-to-ceiling sage joinery on the east wall: drawers, two tall panelled cupboards and a central arched open niche with three
    LED-lit shelves (teddy, trailing plant, basket, bunny), antique-brass knobs;
  - natural oak crib with arched slatted sides and an under-drawer, on the north wall;
  - cream slipcovered glider armchair + matching ottoman + blush lumbar cushion, blush drum side table, sage pleated brass wall sconce;
  - low walnut daybed (slim legs, cream linen mattress, long bolster, oatmeal knit cushion) along the south wall;
  - cream painted 5-arm chandelier with small pleated shades (2700 K point lights);
  - sage linen drapes on a second antique-brass rod in front of the existing sheers;
  - large cream floral rug with fringed ends (texture v8_nursery_rug.png).
Clearances: >= 0.8 m in front of the joinery, Bathroom 1 door zone (x -7.84..-7.07, y 2.2..3.07) empty, bedroom door swing empty.
Objects are found by name and skipped if missing."""
import bpy, bmesh, math, os, sys, json, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
PFX = 'v8_nursery '
X0, Y0, X1, YN = -7.869, -0.283, -3.569, 3.040     # interior wall faces (YN = face of the old north paper slab, 25 mm proud)
Y1 = 3.067                                         # north plaster face
CEIL = 2.9
FZ = 0.004                                         # top of the herringbone floor
JX, JY = -4.15, 0.58                               # joinery front face x, joinery south side y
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
def walnut(): return wood('walnut', 'walnut_veneer_diff_2k.jpg', 1.4, tint=(1.15, 1.05, 0.95), rough=0.5, fallback='#5a3a24')
def brass():
    """shared 'Antique brass' (STYLE.md): warm brass with darker patina in noise-driven patches, varied roughness"""
    m = bpy.data.materials.get('Antique brass')
    if m: return m
    m = bpy.data.materials.new('Antique brass'); m.use_nodes = True; nt = m.node_tree; p = _P(m)
    p.inputs['Metallic'].default_value = 1.0
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 18; n.inputs['Detail'].default_value = 6
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); e = ramp.color_ramp.elements
    e[0].position = 0.38; e[0].color = (*srgb('#6e5528'), 1); e[1].position = 0.62; e[1].color = (*srgb('#b8924c'), 1)
    nt.links.new(n.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], p.inputs['Base Color'])
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.48; rr.inputs['To Max'].default_value = 0.28
    nt.links.new(n.outputs['Fac'], rr.inputs['Value']); nt.links.new(rr.outputs['Result'], p.inputs['Roughness'])
    return m
def sage():
    """shared 'Sage paint' (STYLE.md #9caf94-#a3b39b): satin eggshell with faint brush texture and roughness variation"""
    m = bpy.data.materials.get('Sage paint')
    if m: return m
    m = bpy.data.materials.new('Sage paint'); m.use_nodes = True; nt = m.node_tree; p = _P(m)
    p.inputs['Base Color'].default_value = (*srgb('#a3b39b'), 1)
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 6; n.inputs['Detail'].default_value = 4
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 0.06
    mx.inputs['A'].default_value = (*srgb('#a3b39b'), 1); nt.links.new(n.outputs['Color'], mx.inputs['B']); nt.links.new(mx.outputs['Result'], p.inputs['Base Color'])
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
def make_floor():
    """herringbone oak: 0.09 x 0.45 planks, two staircases rotated 45 deg, clipped to the room; dark base under the joints"""
    R = new_root('Herringbone floor'); w, n = 0.09, 5; L = n * w; rnd = random.Random(21)
    im = bpy.data.images.get('oak_veneer_01_diff_2k.jpg') or bpy.data.images.get('oak_wood_planks_diff_2k.jpg')
    m = img_mat('herringbone oak', im, rough=0.5, uv=True, scale=1.0, tint=(1.0, 0.94, 0.84), vcol='tone') if im else mat('herringbone oak', '#b48a5c', rough=0.5)
    base = mat('floor joint', '#3a2a1e', rough=0.8)
    bm0 = bmesh.new(); bmesh.ops.create_grid(bm0, x_segments=1, y_segments=1, size=0.5)
    bmesh.ops.scale(bm0, vec=(X1 - X0, Y1 - Y0, 1), verts=bm0.verts); bmesh.ops.translate(bm0, vec=((X0 + X1) / 2, (Y0 + Y1) / 2, 0.0015), verts=bm0.verts)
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
    for co, no in (((X0, 0, 0), (-1, 0, 0)), ((X1, 0, 0), (1, 0, 0)), ((0, Y0, 0), (0, -1, 0)), ((0, Y1, 0), (0, 1, 0))):
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=co, plane_no=no, clear_outer=True)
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


def make_walls():
    R = new_root('Wall treatment')
    mural_img = image(os.path.join(HERE, 'v8_nursery_mural.png'), 'v8_nursery_mural.png')
    mm = img_mat('mural', mural_img, rough=0.85, uv=True, bump=0.04)
    sg = sage(); cap_m = sg
    plaster = get_mat('Plaster Paint Bedroom 1', mat('plaster cream', '#efe7d8', rough=0.9))
    # backing boxes on the north wall west of the old paper slab (x -7.869..-7.052) so the 27 mm step reads as a solid reveal
    for nm, (a, b, za, zb) in (('left', (X0, -7.838, 0.0, CEIL)), ('over door', (-7.838, -7.073, 2.1, CEIL)), ('jamb', (-7.073, -7.052, 0.0, CEIL))):
        box(f'North backing {nm}', (b - a, Y1 - YN, zb - za), ((a + b) / 2, (YN + Y1) / 2, (za + zb) / 2), plaster, R, bevel=0.0)
    for wall in WALLS:
        name, (ox, oy), (dx, dy), (nx, ny), L, u0, holes = wall
        # mural plane 3 mm proud, from the dado cap to under the crown
        for k, (a, b, z0, z1) in enumerate(_intervals(wall, DADO - 0.01, 2.80)):
            bm = bmesh.new(); uvl = bm.loops.layers.uv.verify(); vs = []
            for s, z in ((a, z0), (b, z0), (b, z1), (a, z1)):
                x, y = _wall_pt(wall, s, 0.003); vs.append((bm.verts.new((x, y, z)), ((u0 + s) / CHAIN_LEN, (z - 0.90) / 2.0)))
            f = bm.faces.new([v for v, _ in vs])
            if f.normal.dot(Vector((nx, ny, 0))) < 0: f.normal_flip()
            for l in f.loops: l[uvl].uv = next(uv for v, uv in vs if v == l.vert)
            obj_from_bm(f'Mural {name}{k}', bm, mm, R, smooth=False)
        # wainscot: 14 mm panel, cap rail, picture-frame mouldings per bay
        for k, (a, b, z0, z1) in enumerate(_intervals(wall, 0.0, DADO)):
            if z0 > 0.0: continue
            ln = b - a; mid = (a + b) / 2; cx, cy = _wall_pt(wall, mid, 0.007)
            def wbox(nm_, along, depth, zlo, zhi, s_mid, off, bev=0.002, material=sg):
                x, y = _wall_pt(wall, s_mid, off)
                size = (along, depth, zhi - zlo) if dy == 0 else (depth, along, zhi - zlo)
                return box(nm_, size, (x, y, (zlo + zhi) / 2), material, R, bevel=bev)
            wbox(f'Wainscot panel {name}{k}', ln, 0.014, 0.0, DADO - 0.04, mid, 0.007, 0.0)
            wbox(f'Wainscot cap {name}{k}', ln, 0.032, DADO - 0.045, DADO, mid, 0.016, 0.006, cap_m)
            wbox(f'Wainscot base rail {name}{k}', ln, 0.024, 0.0, 0.105, mid, 0.012, 0.003, cap_m)
            wbox(f'Wainscot base bead {name}{k}', ln, 0.03, 0.105, 0.115, mid, 0.015, 0.003, cap_m)
            wbox(f'Wainscot bead {name}{k}', ln, 0.022, DADO - 0.07, DADO - 0.045, mid, 0.011, 0.004, cap_m)
            nb = max(1, round((ln - 0.1) / 0.8)); bw = (ln - 0.10 * (nb + 1)) / nb
            if bw < 0.18: continue
            for j in range(nb):
                s0 = a + 0.10 + j * (bw + 0.10); s1 = s0 + bw; zl, zh = 0.20, DADO - 0.16; t = 0.018
                wbox(f'Wainscot frame {name}{k}.{j} b', bw, 0.01, zl, zl + t, (s0 + s1) / 2, 0.019)
                wbox(f'Wainscot frame {name}{k}.{j} t', bw, 0.01, zh - t, zh, (s0 + s1) / 2, 0.019)
                wbox(f'Wainscot frame {name}{k}.{j} l', t, 0.01, zl + t, zh - t, s0 + t / 2, 0.019)
                wbox(f'Wainscot frame {name}{k}.{j} r', t, 0.01, zl + t, zh - t, s1 - t / 2, 0.019)
    make_crown(R)
    return R


def make_crown(R):
    """gilded-ochre cove crown swept round the room polygon (joinery front included); mitres come from offsetting each vertex"""
    poly = [(X0, YN), (X0, Y0), (X1, Y0), (X1, JY), (JX, JY), (JX, YN)]
    prof = [(0.0, 2.73), (0.016, 2.73), (0.016, 2.745), (0.028, 2.755)]
    for i in range(1, 9):   # cove: quarter circle from (0.028, 2.755) to (0.118, 2.845)
        a = math.pi / 2 * i / 8; prof.append((0.028 + 0.09 * (1 - math.cos(a)) , 2.755 + 0.09 * math.sin(a)))
    prof += [(0.118, 2.86), (0.13, 2.865), (0.13, 2.885), (0.122, 2.895), (0.122, CEIL), (0.0, CEIL)]
    n = len(poly); norms = []
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]; d = Vector((bx - ax, by - ay)).normalized(); norms.append(Vector((-d.y, d.x)))
    bm = bmesh.new(); rings = []
    for i in range(n):
        n0, n1 = norms[i - 1], norms[i]; v = Vector(poly[i]); ring = []
        for d, z in prof:
            off = (n0 + n1) * d if abs(n0.dot(n1)) < 0.5 else n1 * d
            ring.append(bm.verts.new((v.x + off.x, v.y + off.y, z)))
        rings.append(ring)
    m = len(prof)
    for i in range(n):
        a_, b_ = rings[i], rings[(i + 1) % n]
        for j in range(m): bm.faces.new((a_[j], a_[(j + 1) % m], b_[(j + 1) % m], b_[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    gold = mat('crown gilded ochre', '#d8b25a', rough=0.42, metallic=0.12, noise_var=0.06)
    obj_from_bm('Crown moulding', bm, gold, R, smooth=False)


# ---------------------------------------------------------------- joinery
def make_joinery():
    R = new_root('Sage joinery'); sg = sage(); br = brass(); cream = mat('niche cream', '#efe6d4', rough=0.7)
    dark = mat('joinery plinth', '#7f8c78', rough=0.6)
    xb, xf, xd = X1, JX + 0.02, JX                      # back, carcass front, door face
    A, B, C_ = (JY, 1.36), (1.36, 2.26), (2.26, YN)
    zt = CEIL
    def bx(nm, x0, x1, y0, y1, z0, z1, m_=sg, bev=0.002):
        return box(nm, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), m_, R, bevel=bev)
    bx('plinth', xf + 0.04, xb, JY + 0.01, YN, FZ, 0.09, dark, 0.0)
    for nm, (y0, y1) in (('A', A), ('C', C_)):
        bx(f'carcass {nm}', xf, xb, y0, y1, 0.09, zt, sg, 0.0025)
    bx('carcass B low', xf, xb, B[0], B[1], 0.09, 0.86, sg, 0.0025)
    bx('carcass B top', xf, xb, B[0], B[1], 2.62, zt, sg, 0.0025)
    bx('niche back', xb - 0.05, xb, B[0], B[1], 0.86, 2.62, cream, 0.0)
    bx('niche side L', xf, xb - 0.05, B[0], B[0] + 0.02, 0.86, 2.62, cream, 0.0)
    bx('niche side R', xf, xb - 0.05, B[1] - 0.02, B[1], 0.86, 2.62, cream, 0.0)
    bx('niche ceiling', xf, xb - 0.05, B[0], B[1], 2.60, 2.62, cream, 0.0)
    bx('counter', JX - 0.02, xb, JY, YN, 0.86, 0.90, sg, 0.006)
    bx('side panel', JX - 0.01, xb, JY - 0.012, JY, 0.09, zt, sg, 0.0025)
    # side panel picture frame (visible from the bedroom door)
    for nm, (a, b, za, zb) in (('b', (JX + 0.08, X1 - 0.08, 0.30, 0.318)), ('t', (JX + 0.08, X1 - 0.08, 2.45, 2.468)),
                               ('l', (JX + 0.08, JX + 0.098, 0.318, 2.45)), ('r', (X1 - 0.098, X1 - 0.08, 0.318, 2.45))):
        bx(f'side frame {nm}', a, b, JY - 0.022, JY - 0.012, za, zb, sg, 0.002)
    # drawers (2 per bay) and knobs
    for nm, (y0, y1) in (('A', A), ('B', B), ('C', C_)):
        for j, (za, zb) in enumerate(((0.10, 0.465), (0.485, 0.845))):
            bx(f'drawer {nm}{j}', xd, xf, y0 + 0.012, y1 - 0.012, za, zb, sg, 0.004)
            for kk in ((0.5,) if (y1 - y0) < 0.85 else (0.3, 0.7)):
                cyl(f'drawer knob {nm}{j}.{kk}', 0.016, 0.03, (xd - 0.012, y0 + (y1 - y0) * kk, (za + zb) / 2), br, R, axis='X', segs=16, bevel=0.005)
            for nm2, (a, b, c, d) in (('b', (y0 + 0.08, y1 - 0.08, za + 0.06, za + 0.074)), ('t', (y0 + 0.08, y1 - 0.08, zb - 0.074, zb - 0.06)),
                                      ('l', (y0 + 0.08, y0 + 0.094, za + 0.074, zb - 0.074)), ('r', (y1 - 0.094, y1 - 0.08, za + 0.074, zb - 0.074))):
                bx(f'drawer frame {nm}{j}{nm2}', xd - 0.008, xd, a, b, c, d, sg, 0.002)
    # tall doors A and C with panel mouldings and a knob on the niche side
    for nm, (y0, y1), ky in (('A', A, A[1] - 0.07), ('C', C_, C_[0] + 0.07)):
        za, zb = 0.92, 2.72
        bx(f'door {nm}', xd, xf, y0 + 0.012, y1 - 0.012, za, zb, sg, 0.004)
        for pz0, pz1 in ((za + 0.10, za + 0.95), (za + 1.05, zb - 0.10)):
            for nm2, (a, b, c, d) in (('b', (y0 + 0.09, y1 - 0.09, pz0, pz0 + 0.018)), ('t', (y0 + 0.09, y1 - 0.09, pz1 - 0.018, pz1)),
                                      ('l', (y0 + 0.09, y0 + 0.108, pz0 + 0.018, pz1 - 0.018)), ('r', (y1 - 0.108, y1 - 0.09, pz0 + 0.018, pz1 - 0.018))):
                bx(f'door frame {nm}{pz0:.2f}{nm2}', xd - 0.01, xd, a, b, c, d, sg, 0.002)
        cyl(f'door knob {nm}', 0.018, 0.032, (xd - 0.013, ky, 1.30), br, R, axis='X', segs=16, bevel=0.006)
    # niche fascia with the arch: pillars + spandrel (prism in the y-z plane)
    ya, yb = B[0], B[1]; r = 0.37; yc = (ya + yb) / 2; zs = 2.18
    bx('niche pillar L', xd, xf, ya, yc - r, 0.90, zs, sg, 0.002)
    bx('niche pillar R', xd, xf, yc + r, yb, 0.90, zs, sg, 0.002)
    span = [(ya, zs), (ya, zt), (yb, zt), (yb, zs)] + [(yc + r * math.cos(a), zs + r * math.sin(a)) for a in [math.pi * i / 32 for i in range(33)]]
    prism('niche arch spandrel', span, xd, xf, sg, R)
    # arch soffit (inside of the arch, the depth of the fascia + carcass front) and a fine bead round the opening
    arc = [(xd - 0.004, yc + (r - 0.006) * math.cos(a), zs + (r - 0.006) * math.sin(a)) for a in [math.pi * i / 40 for i in range(41)]]
    tube('niche arch bead', [(xd - 0.004, yc + r - 0.006, 0.90)] + arc + [(xd - 0.004, yc - r + 0.006, 0.90)], 0.008, sg, R, m=8)
    # shelves + LED strips + soft area lights
    led = mat('LED strip', '#ffe2b8', rough=0.5); P = _P(led)
    if 'Emission Color' in P.inputs: P.inputs['Emission Color'].default_value = (*WARM, 1); P.inputs['Emission Strength'].default_value = 3.0
    for k, z in enumerate((1.30, 1.70, 2.10)):
        bx(f'niche shelf {k}', xf - 0.005, xb - 0.05, ya + 0.02, yb - 0.02, z - 0.015, z + 0.015, cream, 0.003)
        bx(f'niche shelf lip {k}', xf - 0.005, xf + 0.012, ya + 0.02, yb - 0.02, z - 0.040, z - 0.015, cream, 0.002)
        bx(f'niche LED diffuser {k}', xf + 0.014, xf + 0.030, ya + 0.04, yb - 0.04, z - 0.022, z - 0.015, led, 0.0)
    bx('niche top lip', xf - 0.005, xf + 0.012, ya + 0.02, yb - 0.02, 2.565, 2.60, cream, 0.002)
    bx('niche LED diffuser top', xf + 0.014, xf + 0.030, ya + 0.04, yb - 0.04, 2.593, 2.60, led, 0.0)
    for k, z in enumerate((1.28, 1.68, 2.08, 2.585)):
        ld = bpy.data.lights.new(f'{PFX}niche light {k}', 'AREA'); ld.shape = 'RECTANGLE'; ld.size = 0.45; ld.size_y = 0.2
        ld.energy = 3.0; ld.color = WARM
        lo = bpy.data.objects.new(f'{PFX}niche light {k}', ld); _link(lo); lo.parent = R; lo.location = (xf + 0.12, yc, z); LOG['created'].append(lo.name)
    # contents: basket on the counter, teddy, trailing plant, bunny + books
    make_basket('Niche basket', R, (-3.84, yc, 0.90), 0.40, 0.30, 0.21, '#b08b58', handles=True, fill=[('toy', '#efe6d6'), ('roll', '#d8a99a')])
    t = new_root('Niche teddy'); t.parent = R; place(t, (-3.86, yc, 1.315), -math.pi / 2); make_bear(t, (0, 0, 0), 1.1, '#c9a27c')
    pot = mat('pot cream', '#e9e0d0', rough=0.5)
    cyl('Niche plant pot', 0.075, 0.13, (-3.82, yc + 0.18, 1.715 + 0.065), pot, R, r_top=0.085, segs=32, bevel=0.006)
    leafm = mat('trailing leaf', '#5f7a45', rough=0.5); rnd = random.Random(4)
    for k in range(12):    # trailing stems over the shelf edge
        a = (k / 12 - 0.5) * 1.8; p0 = Vector((-3.82, yc + 0.18, 1.84)); ln = rnd.uniform(0.10, 0.30)
        pts = [p0 + Vector((-0.06 * math.cos(a) * i - (0.0 if i < 3 else 0.02 * (i - 2)), 0.06 * math.sin(a) * i, 0.02 * i if i < 2 else 0.04 - 0.05 * (i - 2) ** 1.25)) for i in range(int(ln / 0.06) + 3)]
        pts = [Vector((max(p.x, xd + 0.015) if p.z < 1.715 else max(p.x, xf + 0.02), p.y, p.z)) for p in pts]
        tube(f'Niche plant stem {k}', pts, 0.0025, leafm, R, m=5)
        for j, p in enumerate(pts[1:]):
            sphere(f'Niche plant leaf {k}.{j}', 0.026, (p.x, p.y + rnd.uniform(-0.015, 0.015), p.z), leafm, R, scale=(1, 0.35, 0.8), segs=10)
    b2 = new_root('Niche bunny'); b2.parent = R; place(b2, (-3.86, yc - 0.15, 2.115), -math.pi / 2); make_bunny(b2, (0, 0, 0), 1.0, '#efe6d6')
    book_cols = ['#a9b796', '#d8a99a', '#e8dfcf', '#d6b25e']
    for k, c in enumerate(book_cols):
        h = 0.20 + 0.015 * (k % 2)
        box(f'Niche book {k}', (0.17, 0.022, h), (-3.83, yc + 0.12 + k * 0.026, 2.115 + h / 2), mat('book ' + c, c, rough=0.7), R, bevel=0.002)
    return R


# ---------------------------------------------------------------- furniture
def make_crib(loc, yaw):
    """oak crib 1.40 x 0.78: arched long-side rails (1.06 m at the centre), slatted, under-drawer; origin floor centre, front -Y"""
    R = new_root('Crib', loc, yaw); T = oak(); br = brass(); W, D, ps = 1.40, 0.78, 0.06
    def arch_z(x): return 0.93 + 0.13 * math.cos(math.pi * x / (W - ps)) ** 1.5 if abs(x) < (W - ps) / 2 else 0.93
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(f'Crib post {sx:+d}{sy:+d}', (ps, ps, 0.97), (sx * (W - ps) / 2, sy * (D - ps) / 2, 0.485), T, R, bevel=0.01)
            sphere(f'Crib post cap {sx:+d}{sy:+d}', 0.034, (sx * (W - ps) / 2, sy * (D - ps) / 2, 0.975), T, R, scale=(1, 1, 0.55))
    xs = [-(W - ps) / 2 + (W - ps) * i / 30 for i in range(31)]
    for sy in (-1, 1):
        y = sy * (D - ps) / 2
        tube(f'Crib arched rail {sy:+d}', [(x, y, arch_z(x)) for x in xs], 0.024, T, R, m=12)
        box(f'Crib bottom rail {sy:+d}', (W - ps, 0.045, 0.06), (0, y, 0.30), T, R, bevel=0.006)
    for sx in (-1, 1):
        box(f'Crib end top rail {sx:+d}', (0.045, D - ps, 0.06), (sx * (W - ps) / 2, 0, 0.90), T, R, bevel=0.008)
        box(f'Crib end bottom rail {sx:+d}', (0.045, D - ps, 0.06), (sx * (W - ps) / 2, 0, 0.30), T, R, bevel=0.006)
    bm = bmesh.new()
    def slat(x, y, z0, z1):
        b2 = bmesh.new(); bmesh.ops.create_cube(b2, size=1.0); bmesh.ops.scale(b2, vec=(0.03, 0.022, z1 - z0), verts=b2.verts)
        bmesh.ops.bevel(b2, geom=list(b2.edges), offset=0.006, segments=2, affect='EDGES', clamp_overlap=True)
        bmesh.ops.translate(b2, vec=(x, y, (z0 + z1) / 2), verts=b2.verts); me = bpy.data.meshes.new('tmp'); b2.to_mesh(me); b2.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    n = 15
    for i in range(n):
        x = -(W - ps) / 2 + (W - ps) * (i + 0.5) / n
        for sy in (-1, 1): slat(x, sy * (D - ps) / 2, 0.33, arch_z(x) - 0.01)
    for i in range(7):
        y = -(D - ps) / 2 + (D - ps) * (i + 0.5) / 7
        for sx in (-1, 1): slat(sx * (W - ps) / 2, y, 0.33, 0.87)
    obj_from_bm('Crib slats', bm, T, R)
    # under-drawer
    box('Crib drawer front', (W - ps - 0.02, 0.024, 0.19), (0, -(D - ps) / 2 - 0.004, 0.155), T, R, bevel=0.006)
    box('Crib drawer back panel', (W - ps - 0.02, 0.02, 0.19), (0, (D - ps) / 2, 0.155), T, R, bevel=0.004)
    box('Crib drawer box', (W - ps - 0.06, D - ps - 0.06, 0.15), (0, 0, 0.135), T, R, bevel=0.003)
    for sx in (-0.3, 0.3): cyl(f'Crib drawer knob {sx:+.1f}', 0.016, 0.028, (sx, -(D - ps) / 2 - 0.03, 0.16), br, R, axis='Y', segs=16, bevel=0.005)
    box('Crib base', (W - ps - 0.02, D - ps - 0.02, 0.025), (0, 0, 0.3425), T, R, bevel=0.003)
    sheet = mat('crib sheet', '#f4f0e8', rough=0.85, sheen=0.4, bump=(250, 0.12))
    box('Crib mattress', (W - ps - 0.03, D - ps - 0.03, 0.13), (0, 0, 0.355 + 0.065), sheet, R, bevel=0.03, segs=3)
    muslin = mat('muslin blush', '#e7c7bd', rough=0.9, sheen=0.5, bump=(300, 0.2))
    box('Crib folded blanket', (0.42, 0.30, 0.035), (0.34, 0.03, 0.485 + 0.0175), muslin, R, bevel=0.014, segs=3)
    return R


def make_glider(loc, yaw):
    """cream slipcovered glider armchair, 0.80 x 0.88 x 0.94; skirt to the floor, rolled arms, blush lumbar cushion; front -Y"""
    R = new_root('Glider armchair', loc, yaw); Lm = linen_cream(); W, D = 0.80, 0.88
    box('Glider skirted base', (W - 0.02, D - 0.04, 0.33), (0, 0.0, 0.015 + 0.165), Lm, R, bevel=0.03, segs=3)
    box('Glider skirt hem', (W, D - 0.02, 0.012), (0, 0.0, 0.012), Lm, R, bevel=0.004)
    box('Glider seat cushion', (W - 0.25, D - 0.24, 0.15), (0, -0.07, 0.40), Lm, R, bevel=0.06, segs=4)
    box('Glider back cushion', (W - 0.22, 0.20, 0.50), (0, 0.29, 0.66), Lm, R, bevel=0.08, segs=4, rot=Matrix.Rotation(math.radians(-8), 3, 'X'))
    box('Glider back frame', (W - 0.04, 0.14, 0.64), (0, D / 2 - 0.09, 0.62), Lm, R, bevel=0.06, segs=4)
    for sx in (-1, 1):
        box(f'Glider arm {sx:+d}', (0.13, D - 0.06, 0.28), (sx * (W / 2 - 0.075), -0.01, 0.46), Lm, R, bevel=0.05, segs=4)
        cyl(f'Glider arm roll {sx:+d}', 0.068, D - 0.08, (sx * (W / 2 - 0.06), -0.02, 0.62), Lm, R, axis='Y', segs=32, bevel=0.03)
    blush = mat('linen blush', '#e2b3ae', rough=0.85, sheen=0.5, bump=(300, 0.15))
    box('Glider blush cushion', (0.42, 0.11, 0.27), (0, 0.15, 0.62), blush, R, bevel=0.05, segs=4, rot=Matrix.Rotation(math.radians(-12), 3, 'X'))
    throw = mat('throw terracotta waffle', '#c99579', rough=0.95, sheen=0.5, bump=(420, 0.35))
    box('Glider throw top', (0.16, 0.36, 0.014), (W / 2 - 0.06, 0.05, 0.695), throw, R, bevel=0.006)
    box('Glider throw drop', (0.014, 0.36, 0.30), (W / 2 + 0.019, 0.05, 0.55), throw, R, bevel=0.006)
    piping = mat('piping rose', '#a86f6f', rough=0.7)
    tube('Glider cushion piping', [(-0.2, 0.093, 0.495), (0.2, 0.093, 0.495)], 0.005, piping, R, m=6)
    return R


def make_ottoman(loc, yaw):
    R = new_root('Ottoman', loc, yaw); Lm = linen_cream()
    box('Ottoman skirted base', (0.60, 0.44, 0.31), (0, 0, 0.002 + 0.155), Lm, R, bevel=0.03, segs=3)
    box('Ottoman cushion', (0.62, 0.46, 0.12), (0, 0, 0.36), Lm, R, bevel=0.05, segs=4)
    return R


def make_drum_table(loc):
    R = new_root('Blush drum table', loc); m = mat('blush lacquer', '#dcaea6', rough=0.35)
    cyl('Drum body', 0.19, 0.48, (0, 0, 0.24), m, R, segs=64, bevel=0.01)
    cyl('Drum top', 0.192, 0.02, (0, 0, 0.49), m, R, segs=64, bevel=0.008)
    cer = mat('ceramic cream', '#f1ebe0', rough=0.35)
    # the room's antique accent: an old carved teak pitara (keepsake box) with brass corners and hasp
    old = get_mat('Wood #8a5a33', mat('old teak', '#6b4423', rough=0.55)); br = brass(); P0 = Vector((0.02, 0.02, 0.50))
    pit = new_root('Antique pitara'); pit.parent = R; place(pit, P0, math.radians(18))
    box('Pitara body', (0.20, 0.13, 0.075), (0, 0, 0.0375), old, pit, bevel=0.004)
    box('Pitara lid', (0.21, 0.14, 0.03), (0, 0, 0.09), old, pit, bevel=0.006)
    for i in range(5): box(f'Pitara carving {i}', (0.008, 0.002, 0.045), (-0.07 + i * 0.035, -0.066, 0.038), old, pit, bevel=0.001)
    for sx in (-1, 1):
        for sy in (-1, 1): box(f'Pitara corner {sx:+d}{sy:+d}', (0.022, 0.022, 0.104), (sx * 0.095, sy * 0.06, 0.052), br, pit, bevel=0.002)
    box('Pitara hasp', (0.024, 0.004, 0.04), (0, -0.072, 0.075), br, pit, bevel=0.001)
    return R


def make_daybed(loc, yaw):
    """low walnut platform daybed 1.66 x 0.82, slim inset legs, cream linen mattress, long bolster, oatmeal knit cushion; front -Y"""
    R = new_root('Daybed', loc, yaw); Wd = walnut(); Lm = linen_cream(); W, D = 1.56, 0.82
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(f'Daybed leg {sx:+d}{sy:+d}', (0.04, 0.04, 0.16), (sx * (W / 2 - 0.16), sy * (D / 2 - 0.10), 0.08), Wd, R, bevel=0.004)
    for sy in (-1, 1): box(f'Daybed side rail {sy:+d}', (W, 0.035, 0.085), (0, sy * (D / 2 - 0.0175), 0.2025), Wd, R, bevel=0.006)
    for sx in (-1, 1): box(f'Daybed end rail {sx:+d}', (0.035, D - 0.07, 0.085), (sx * (W / 2 - 0.0175), 0, 0.2025), Wd, R, bevel=0.006)
    box('Daybed deck', (W - 0.07, D - 0.07, 0.02), (0, 0, 0.215), Wd, R, bevel=0.002)
    box('Daybed mattress', (W - 0.10, D - 0.08, 0.15), (0, -0.005, 0.225 + 0.075), Lm, R, bevel=0.05, segs=4)
    cyl('Daybed bolster', 0.095, W - 0.26, (0.02, D / 2 - 0.15, 0.375 + 0.09), Lm, R, axis='X', segs=40, bevel=0.035)
    knit = woven('oatmeal knit', '#c8b394', scale=160.0)
    throw = mat('throw sage linen', '#9fae92', rough=0.95, sheen=0.5, bump=(380, 0.3))
    box('Daybed folded throw', (0.34, D - 0.16, 0.035), (W / 2 - 0.27, -0.03, 0.375 + 0.0175), throw, R, bevel=0.015, segs=3)
    box('Daybed throw fold', (0.32, D - 0.20, 0.03), (W / 2 - 0.27, -0.03, 0.41 + 0.015), throw, R, bevel=0.013, segs=3)
    box('Daybed knit cushion', (0.44, 0.15, 0.42), (-0.46, 0.13, 0.375 + 0.20), knit, R, bevel=0.07, segs=4, rot=Matrix.Rotation(math.radians(-14), 3, 'X') @ Matrix.Rotation(math.radians(8), 3, 'Z'))
    return R


def make_sconce(wall_pt, normal, z):
    """antique-brass wall sconce with a sage pleated shade; wall_pt = point on the mural face, normal = into the room"""
    nx, ny = normal; yaw = math.atan2(-nx, ny)
    R = new_root('Wall sconce', (wall_pt[0], wall_pt[1], z), yaw); br = brass()
    # local +y = into the room
    cyl('Sconce backplate', 0.055, 0.012, (0, 0.006, 0), br, R, axis='Y', segs=32, bevel=0.003)
    tube('Sconce arm', [(0, 0.01, 0), (0, 0.08, 0.0), (0, 0.15, 0.04), (0, 0.17, 0.10)], 0.008, br, R, m=10)
    cyl('Sconce cup', 0.022, 0.04, (0, 0.17, 0.12), br, R, segs=24, bevel=0.004)
    shade = mat('pleated sage shade', '#9fae92', rough=0.85, sheen=0.3)
    pleated_shade('Sconce pleated shade', 0.115, 0.075, 0.17, 0.135, shade, R)
    for o in [q for q in R.children if q.name.endswith('pleated shade')]: o.location = (0, 0.17, 0)
    sphere('Sconce bulb', 0.025, (0, 0.17, 0.19), get_mat('Lamp bulb', mat('bulb', '#fff0d8', rough=0.3)), R)
    ld = bpy.data.lights.new(PFX + 'Sconce light', 'POINT'); ld.energy = 9.0; ld.shadow_soft_size = 0.04; ld.color = WARM
    lo = bpy.data.objects.new(PFX + 'Sconce light', ld); _link(lo); lo.parent = R; lo.location = (0, 0.17, 0.20); LOG['created'].append(lo.name)
    return R


def make_chandelier(loc):
    """cream painted 5-arm chandelier with small pleated ivory shades, hanging from the ceiling at loc (x, y, ceiling z)"""
    R = new_root('Chandelier', loc); paint = mat('chandelier cream paint', '#eee6d6', rough=0.4, metallic=0.1)
    shade = get_mat('Lamp shade #f2eadb', mat('ivory shade', '#f2eadb', rough=0.85))
    cyl('Chandelier canopy', 0.07, 0.03, (0, 0, -0.015), paint, R, r_top=0.05, segs=32, bevel=0.006)
    cyl('Chandelier stem', 0.006, 0.50, (0, 0, -0.27), paint, R, segs=10)
    ztop = -0.52; col = [(0.0, ztop), (0.03, ztop - 0.02), (0.045, ztop - 0.08), (0.02, ztop - 0.12), (0.06, ztop - 0.20), (0.06, ztop - 0.24),
                         (0.025, ztop - 0.29), (0.03, ztop - 0.35), (0.0, ztop - 0.40)]
    bm = bmesh.new(); rings = []
    for r, z in col:
        rings.append([bm.verts.new((max(r, 1e-4) * math.cos(2 * math.pi * j / 24), max(r, 1e-4) * math.sin(2 * math.pi * j / 24), z)) for j in range(24)])
    for a_, b_ in zip(rings, rings[1:]):
        for j in range(24): bm.faces.new((a_[j], a_[(j + 1) % 24], b_[(j + 1) % 24], b_[j]))
    obj_from_bm('Chandelier column', bm, paint, R)
    for k in range(5):
        a = k * 2 * math.pi / 5 + 0.3; c, s = math.cos(a), math.sin(a); rr = 0.30
        pts = []
        for i in range(17):
            t = i / 16; r_ = 0.05 + rr * t; z = ztop - 0.22 - 0.09 * math.sin(math.pi * t) + 0.12 * t * t
            pts.append((r_ * c, r_ * s, z))
        tube(f'Chandelier arm {k}', pts, 0.011, paint, R, m=10)
        tube(f'Chandelier arm scroll {k}', [(0.06 * c, 0.06 * s, ztop - 0.12), (0.16 * c, 0.16 * s, ztop - 0.08), (0.24 * c, 0.24 * s, ztop - 0.13), (0.27 * c, 0.27 * s, ztop - 0.19)], 0.005, paint, R, m=6)
        ex, ey, ez = pts[-1]
        cyl(f'Chandelier bobeche {k}', 0.035, 0.012, (ex, ey, ez + 0.006), paint, R, segs=24, bevel=0.003)
        cyl(f'Chandelier candle {k}', 0.013, 0.07, (ex, ey, ez + 0.047), paint, R, segs=16)
        sphere(f'Chandelier bulb {k}', 0.016, (ex, ey, ez + 0.095), get_mat('Lamp bulb', mat('bulb', '#fff0d8', rough=0.3)), R)
        sh = pleated_shade(f'Chandelier shade {k}', 0.075, 0.045, 0.10, 0.0, shade, R, n=18, depth=0.005)
        sh.location = (ex, ey, ez + 0.06)
        cyl(f'Chandelier shade clip {k}', 0.004, 0.05, (ex, ey, ez + 0.13), paint, R, segs=6)
        ld = bpy.data.lights.new(f'{PFX}Chandelier light {k}', 'POINT'); ld.energy = 11.0; ld.shadow_soft_size = 0.02; ld.color = WARM
        lo = bpy.data.objects.new(f'{PFX}Chandelier light {k}', ld); _link(lo); lo.parent = R; lo.location = (ex, ey, ez + 0.10); LOG['created'].append(lo.name)
    sphere('Chandelier finial', 0.03, (0, 0, ztop - 0.43), paint, R, scale=(1, 1, 1.4))
    return R


def make_rug(c, w=2.0, d=1.45):
    R = new_root('Floral rug', (c[0], c[1], FZ))
    im = image(os.path.join(HERE, 'v8_nursery_rug.png'), 'v8_nursery_rug.png')
    m = img_mat('floral rug', im, rough=0.95, uv=True, sheen=0.4, bump=0.15)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(w, d, 0.010), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.003, segments=2, affect='EDGES', clamp_overlap=True)
    bmesh.ops.translate(bm, vec=(0, 0, 0.005), verts=bm.verts); uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for l in f.loops: l[uvl].uv = ((l.vert.co.x + w / 2) / w, (l.vert.co.y + d / 2) / d)
    obj_from_bm('Rug body', bm, m, R, smooth=False)
    fr = mat('rug fringe', '#ece3d0', rough=0.95, sheen=0.4); rnd = random.Random(9); bm = bmesh.new()
    for sx in (-1, 1):
        for i in range(int(d / 0.012)):
            y = -d / 2 + 0.006 + i * 0.012; ln = 0.055 + rnd.uniform(-0.006, 0.006)
            p0 = Vector((sx * w / 2, y, 0.004)); p1 = Vector((sx * (w / 2 + ln), y + rnd.uniform(-0.004, 0.004), 0.0015))
            dv = (p1 - p0); side = Vector((0, 0.0022, 0))
            vs = [bm.verts.new(p0 - side), bm.verts.new(p1 - side), bm.verts.new(p1 + side), bm.verts.new(p0 + side)]
            bm.faces.new(vs if sx > 0 else list(reversed(vs)))
    obj_from_bm('Rug fringe', bm, fr, R, smooth=False)
    return R


def make_drapes():
    """sage linen drapes on a second antique-brass rod 0.17 m off the west wall, stacked open beside the balcony door"""
    R = new_root('Sage drapes'); br = brass(); rx, rz, ya, yb = X0 + 0.17, 2.66, 0.25, 2.88
    cyl('Drape rod', 0.014, yb - ya, (rx, (ya + yb) / 2, rz), br, R, axis='Y', segs=16)
    for y, s in ((ya, -1), (yb, 1)):
        sphere(f'Drape finial {s:+d}', 0.028, (rx, y + s * 0.022, rz), br, R)
    for y in (ya + 0.08, yb - 0.08):
        cyl(f'Drape bracket {y:.2f}', 0.007, 0.17, (X0 + 0.085, y, rz), br, R, axis='X', segs=10)
        cyl(f'Drape rose {y:.2f}', 0.025, 0.012, (X0 + 0.009, y, rz), br, R, axis='X', segs=20)
    lin = mat('drape sage linen', '#9fab8e', rough=0.92, sheen=0.45, bump=(260, 0.25), noise_var=0.07)
    for k, (y0, y1) in enumerate(((ya + 0.03, ya + 0.46), (yb - 0.46, yb - 0.03))):
        bm = bmesh.new(); nx, nz = 40, 26; zb, zt = FZ + 0.008, rz - 0.035; rows = []
        for j in range(nz + 1):
            z = zb + (zt - zb) * j / nz; row = []
            for i in range(nx + 1):
                u = i / nx; y = y0 + (y1 - y0) * u; amp = 0.036 * (1.0 + 0.3 * (1 - z / zt))
                row.append(bm.verts.new((rx + amp * math.sin(u * 2 * math.pi * 6.5), y, z)))
            rows.append(row)
        for j in range(nz):
            for i in range(nx): bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
        o = obj_from_bm(f'Drape {k}', bm, lin, R); solidify_apply(o, 0.006, 0)
        for i in range(7):
            torus_arc(f'Drape ring {k}.{i}', 0.021, 0.003, 0, 2 * math.pi, (rx, y0 + (y1 - y0) * i / 6, rz), br, R, n=20, m=6)
    return R


# ---------------------------------------------------------------- main
def apply(log=print):
    sc = bpy.context.scene
    if sc.get('v8_nursery_applied'): log('v8_nursery: already applied'); return LOG
    remove_old()
    make_floor()
    make_walls()
    make_joinery()
    make_crib((-5.92, 2.99 - 0.39, FZ), 0.0)                          # back long side 5 cm off the wainscot cap
    make_glider((-7.19, 0.21, FZ), math.pi)                             # SW corner, back to the south wall, faces the room
    make_ottoman((-7.19, 1.02, FZ), 0.0)
    make_drum_table((-6.56, 0.0, FZ))
    make_daybed((-5.55, 0.155, FZ), math.pi)                            # back (bolster) against the south wall
    make_sconce((-6.56, Y0 + 0.003), (0, 1), 1.42)
    make_chandelier((-5.85, 1.42, CEIL))
    make_rug((-5.85, 1.42))
    make_drapes()
    bpy.context.view_layer.update()
    sc['v8_nursery_applied'] = 1
    log(f"v8_nursery: removed {len(LOG['removed'])} objects, created {len(LOG['created'])}")
    return LOG


def write_json(path):
    roots = [n for n in LOG['created'] if bpy.data.objects.get(n) and bpy.data.objects[n].parent is None]
    json.dump({**LOG, 'created_roots': roots}, open(path, 'w'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    src, dst = a[0], a[1]
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src))
    apply()
    write_json(os.path.join(HERE, 'v8_nursery.json'))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(dst), compress=True)
    print('saved', dst)
