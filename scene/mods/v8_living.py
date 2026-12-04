"""v8 package LIVING: living-room furnishings (x 1.03..4.49, y -0.49..4.02). Ceiling, track spots, skirting, global light colour and decor
de-duplication belong to other packages and are not touched here.

    apply()                                   run on the open blend (idempotent: an earlier v8_living result is removed first)
    python3 v8_living.py in.blend out.blend   CLI

What it does (client-approved scene change + audit #20, #22, #24, #29, #41):
  1. The old sofa ('Living – Sofa #12', or any sofa root in the room) is replaced by a deep-seated cream boucle sofa (#e9e1d3, visible nubby
     loop texture) on a recessed teak plinth, with rust + indigo hand-block-print cushions and a mustard handloom throw.
  2. Antique focal piece: a carved teak sandook (bridal chest) with aged-brass corner straps, studs, hasp and ring handles replaces the marble
     round coffee table #16; the urli #17 that stood on that table now sits on the chest.
  3. Accent lounge chair: a teak-and-cane planter's chair with a cream cushion and a rust block-print lumbar pillow replaces Armchair #14
     (which had a tan-leather pad).  No leather.
  4. Plant #22 leaves the open slider half / curtain / brick; floor lamp #21 moves away from the Bedroom 3 door jamb; poufs clear the armchair;
     side tables are re-arranged so the walkway along the slider (>= 0.9 m) and the open slider half (x 3.0..4.44) stay clear.
Everything created is named 'v8_living ...'.  The list of removed / moved / created objects is written to v8_living.json next to this file.
"""
import bpy, bmesh, math, os, sys, json
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(os.path.dirname(HERE), 'tools')):
    if p not in sys.path: sys.path.insert(0, p)

PFX = 'v8_living '
ROOM = (1.031, -0.4925, 4.491, 4.0175)          # living floor rect
BRICK_X = 4.467                                   # face of the brick cladding on the east wall
LOG = dict(removed=[], moved=[], created=[], notes=[])

# ------------------------------------------------------------------------------------------------ helpers
def _srgb2lin(h):
    h = h.lstrip('#'); v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v)

def _family(o): return [o] + list(o.children_recursive)

def _hbounds(o):
    mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3); hit = False
    for c in _family(o):
        if c.type != 'MESH': continue
        for v in c.bound_box:
            w = c.matrix_world @ Vector(v); hit = True
            mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
    return (mn, mx) if hit else (None, None)

def _in_room(o, pad=0.05):
    mn, mx = _hbounds(o)
    if mn is None: return False
    cx, cy = (mn.x + mx.x) / 2, (mn.y + mx.y) / 2
    return ROOM[0] - pad < cx < ROOM[2] + pad and ROOM[1] - pad < cy < ROOM[3] + pad

def _roots():
    return [o for o in bpy.data.objects if o.parent is None]

def _find(name, kind=None, mats=None):
    """root by exact name, else a living-room root whose name contains `kind` (and optionally uses one of `mats`)"""
    o = bpy.data.objects.get(name)
    if o is not None and o.parent is None: return o
    if kind is None: return None
    cands = [r for r in _roots() if kind.lower() in r.name.lower() and not r.name.startswith(PFX) and _in_room(r)]
    if mats:
        def uses(r): return any(s.material and any(k in s.material.name.lower() for k in mats) for c in _family(r) for s in getattr(c, 'material_slots', []))
        cands = [r for r in cands if uses(r)]          # strict: never fall back to a piece without the material
    return cands[0] if cands else None

def _delete_tree(o):
    names = [c.name for c in _family(o)]
    for c in reversed(_family(o)): bpy.data.objects.remove(c, do_unlink=True)
    return names

def _remove(o, why):
    if o is None: return
    LOG['removed'].append(dict(name=o.name, why=why)); _delete_tree(o)

def _move_xy(o, x, y, why, z=None, rot=None, lights=()):
    """move a root so that its footprint centre lands on (x, y) (and its bottom on z if given); carry free lights along"""
    if o is None: return
    mn, mx = _hbounds(o); c0 = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
    if rot is not None:
        o.rotation_euler.z += rot; bpy.context.view_layer.update(); mn, mx = _hbounds(o); c0 = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
    d = Vector((x - c0.x, y - c0.y, 0.0 if z is None else z - c0.z))
    o.location += d
    for L in lights:
        if L is not None and L.parent is None: L.location += d
    bpy.context.view_layer.update()
    LOG['moved'].append(dict(name=o.name, from_=[round(c0.x, 3), round(c0.y, 3), round(c0.z, 3)], to=[round(x, 3), round(y, 3), round(c0.z + d.z, 3)],
                             lights=[L.name for L in lights if L is not None], why=why))

def _near_light(p, maxd=0.45):
    best = None; bd = maxd
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.parent is None and not o.name.startswith(PFX):
            d = (o.matrix_world.translation - Vector(p)).length
            if d < bd: best, bd = o, d
    return best

def _mat_copy(src_names, new, color=None, fallback=('#7a4a28', 0.5, 0.0)):
    m = bpy.data.materials.get(new)
    if m: return m
    for s in src_names:
        if bpy.data.materials.get(s):
            m = bpy.data.materials[s].copy(); m.name = new; return m
    m = bpy.data.materials.new(new); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*_srgb2lin(fallback[0]), 1); p.inputs['Roughness'].default_value = fallback[1]; p.inputs['Metallic'].default_value = fallback[2]
    return m

def _principled(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')

# ------------------------------------------------------------------------------------------------ materials
def _mat_boucle(name, hexcol):
    """cream boucle: Principled + sheen, nubby loop relief (voronoi loops + noise clumps) that reads at close range, faint tonal mottle"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _principled(m)
    base = _srgb2lin(hexcol)
    tc = N('ShaderNodeTexCoord')
    vor = N('ShaderNodeTexVoronoi'); vor.feature = 'F1'; vor.distance = 'EUCLIDEAN'; vor.inputs['Scale'].default_value = 190.0; vor.inputs['Randomness'].default_value = 1.0
    L(tc.outputs['Object'], vor.inputs['Vector'])
    vor2 = N('ShaderNodeTexVoronoi'); vor2.feature = 'SMOOTH_F1'; vor2.inputs['Scale'].default_value = 420.0
    L(tc.outputs['Object'], vor2.inputs['Vector'])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 45.0; nz.inputs['Detail'].default_value = 4.0; nz.inputs['Roughness'].default_value = 0.6
    L(tc.outputs['Object'], nz.inputs['Vector'])
    # height: loops are round bumps (1 - F1 distance), with finer curls and clumps
    inv = N('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L(vor.outputs['Distance'], inv.inputs[1])
    pw = N('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 1.6; L(inv.outputs[0], pw.inputs[0])
    inv2 = N('ShaderNodeMath'); inv2.operation = 'SUBTRACT'; inv2.inputs[0].default_value = 1.0; L(vor2.outputs['Distance'], inv2.inputs[1])
    h1 = N('ShaderNodeMath'); h1.operation = 'MULTIPLY_ADD'; h1.inputs[1].default_value = 0.45; L(inv2.outputs[0], h1.inputs[0]); L(pw.outputs[0], h1.inputs[2])
    h2 = N('ShaderNodeMath'); h2.operation = 'MULTIPLY_ADD'; h2.inputs[1].default_value = 0.5; L(nz.outputs['Fac'], h2.inputs[0]); L(h1.outputs[0], h2.inputs[2])
    bump = N('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.85; bump.inputs['Distance'].default_value = 0.0022; L(h2.outputs[0], bump.inputs['Height']); L(bump.outputs['Normal'], p.inputs['Normal'])
    # colour: darker in the hollows between loops, faint large-scale mottle
    cr = N('ShaderNodeMapRange'); cr.inputs['From Min'].default_value = 0.2; cr.inputs['From Max'].default_value = 1.6; cr.inputs['To Min'].default_value = 0.74; cr.inputs['To Max'].default_value = 1.04
    L(h2.outputs[0], cr.inputs['Value'])
    mot = N('ShaderNodeTexNoise'); mot.inputs['Scale'].default_value = 4.0; mot.inputs['Detail'].default_value = 2.0; L(tc.outputs['Object'], mot.inputs['Vector'])
    mr = N('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.95; mr.inputs['To Max'].default_value = 1.04; L(mot.outputs['Fac'], mr.inputs['Value'])
    f = N('ShaderNodeMath'); f.operation = 'MULTIPLY'; L(cr.outputs[0], f.inputs[0]); L(mr.outputs[0], f.inputs[1])
    vm = N('ShaderNodeVectorMath'); vm.operation = 'SCALE'; vm.inputs[0].default_value = base; L(f.outputs[0], vm.inputs['Scale']); L(vm.outputs['Vector'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.94; p.inputs['Specular IOR Level'].default_value = 0.25
    p.inputs['Sheen Weight'].default_value = 0.6; p.inputs['Sheen Roughness'].default_value = 0.55; p.inputs['Sheen Tint'].default_value = (1, 0.98, 0.95, 1)
    return m

def _motif_image(name, variant, N_=256):
    """hand-block motif mask (buti sprig or jaal trellis) as a packed image (no file on disk)"""
    im = bpy.data.images.get(name)
    if im: return im
    yy, xx = np.mgrid[0:N_, 0:N_].astype(np.float32) / N_; mask = np.zeros((N_, N_), np.float32); rng = np.random.default_rng(7 if variant == 'buti' else 11)
    def wr(a, c): return (a - c + 0.5) % 1.0 - 0.5
    if variant == 'buti':
        for cx, cy in ((0.25, 0.25), (0.75, 0.75)):
            dx, dy = wr(xx, cx), wr(yy, cy); rr = np.hypot(dx, dy); th = np.arctan2(dy, dx)
            mask = np.maximum(mask, ((rr < 0.15 * (0.42 + 0.58 * np.abs(np.cos(3 * th)) ** 1.5)) & (rr > 0.035)).astype(np.float32)); mask = np.maximum(mask, (rr < 0.022).astype(np.float32))
            mask = np.maximum(mask, ((np.abs(dx) < 0.012) & (dy > 0.15) & (dy < 0.26)).astype(np.float32))
        for cx, cy in ((0.75, 0.25), (0.25, 0.75)): mask = np.maximum(mask, (np.hypot(wr(xx, cx), wr(yy, cy)) < 0.03).astype(np.float32))
    elif variant == 'jaal':
        a_ = np.abs(wr((xx + yy) * 2, 0.0)); b_ = np.abs(wr((xx - yy) * 2, 0.0)); mask = np.maximum(a_ < 0.035, b_ < 0.035).astype(np.float32)
        for cx, cy in ((0.25, 0.0), (0.75, 0.0), (0.0, 0.25), (0.0, 0.75), (0.5, 0.25), (0.5, 0.75), (0.25, 0.5), (0.75, 0.5)):
            mask = np.maximum(mask, (np.hypot(wr(xx, cx), wr(yy, cy)) < 0.04).astype(np.float32))
    else:   # 'stripe' (throw): bands across V, plus a fine handloom pick texture
        v = yy[:, 0]; band = np.zeros_like(v)
        for lo, hi in ((0.035, 0.05), (0.07, 0.115), (0.135, 0.15), (0.2, 0.208), (0.535, 0.55), (0.57, 0.615), (0.635, 0.65), (0.7, 0.708)): band = np.maximum(band, ((v >= lo) & (v < hi)).astype(np.float32))
        mask = np.broadcast_to(band[:, None], (N_, N_)).copy()
    mask = mask * (0.8 + 0.2 * rng.random((N_, N_)).astype(np.float32))
    # soften (3x3 box) like a hand-blocked impression
    k = np.zeros_like(mask)
    for dy_ in (-1, 0, 1):
        for dx_ in (-1, 0, 1): k += np.roll(np.roll(mask, dy_, 0), dx_, 1)
    mask = k / 9.0
    im = bpy.data.images.new(name, N_, N_, alpha=False, float_buffer=False); im.colorspace_settings.name = 'Non-Color'
    px = np.ones((N_, N_, 4), np.float32); px[..., 0] = px[..., 1] = px[..., 2] = mask
    im.pixels.foreach_set(px.ravel()); im.pack(); return im

def _mat_print(name, ground_hex, ink_hex, variant, repeat=0.085, kind='cotton'):
    """hand block-printed cotton/linen: ground colour with a small repeating motif in ink, fine weave bump"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _principled(m)
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / repeat, 1 / repeat, 1); L(tc.outputs['UV'], mp.inputs['Vector'])
    t = N('ShaderNodeTexImage'); t.image = _motif_image(PFX + 'motif ' + variant, variant); L(mp.outputs['Vector'], t.inputs['Vector'])
    ma = N('ShaderNodeMath'); ma.operation = 'MULTIPLY'; ma.inputs[1].default_value = 0.9; L(t.outputs['Color'], ma.inputs[0])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; L(ma.outputs[0], mx.inputs[0]); mx.inputs[6].default_value = (*_srgb2lin(ground_hex), 1); mx.inputs[7].default_value = (*_srgb2lin(ink_hex), 1)
    # weave: fine noise in base + bump
    w = N('ShaderNodeTexNoise'); w.inputs['Scale'].default_value = 900.0; w.inputs['Detail'].default_value = 1.0; L(tc.outputs['UV'], w.inputs['Vector'])
    mr = N('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.9; mr.inputs['To Max'].default_value = 1.05; L(w.outputs['Fac'], mr.inputs['Value'])
    vm = N('ShaderNodeVectorMath'); vm.operation = 'SCALE'; L(mx.outputs[2], vm.inputs[0]); L(mr.outputs[0], vm.inputs['Scale']); L(vm.outputs['Vector'], p.inputs['Base Color'])
    b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.35; b.inputs['Distance'].default_value = 0.0008; L(w.outputs['Fac'], b.inputs['Height']); L(b.outputs['Normal'], p.inputs['Normal'])
    p.inputs['Roughness'].default_value = 0.9; p.inputs['Sheen Weight'].default_value = 0.3; p.inputs['Sheen Roughness'].default_value = 0.5; p.inputs['Specular IOR Level'].default_value = 0.3
    return m

def _mat_teak_antique():
    m = bpy.data.materials.get(PFX + 'teak antique')
    if m: return m
    # 'Wood trunk' is box-mapped in object space and needs no vertex attributes (the carved-teak materials multiply by a cavity attribute)
    m = _mat_copy(['Wood trunk', 'Baths teak', 'Wood #8a5a33'], PFX + 'teak antique', fallback=('#6a4326', 0.5, 0.0))
    # darken / warm a touch and add wear: multiply base by a slow noise (patina), raise roughness (oiled, not lacquered)
    nt = m.node_tree; p = _principled(m); N = nt.nodes.new; L = nt.links.new
    tc = N('ShaderNodeTexCoord'); nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6.0; nz.inputs['Detail'].default_value = 3.0; L(tc.outputs['Object'], nz.inputs['Vector'])
    mr = N('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.48; mr.inputs['To Max'].default_value = 0.62; L(nz.outputs['Fac'], mr.inputs['Value'])
    hs = N('ShaderNodeHueSaturation'); hs.inputs['Hue'].default_value = 0.485; hs.inputs['Saturation'].default_value = 1.05; hs.inputs['Value'].default_value = 1.0
    if p.inputs['Base Color'].links: L(p.inputs['Base Color'].links[0].from_socket, hs.inputs['Color'])
    else: hs.inputs['Color'].default_value = p.inputs['Base Color'].default_value
    vm = N('ShaderNodeVectorMath'); vm.operation = 'SCALE'; L(hs.outputs['Color'], vm.inputs[0])
    L(mr.outputs[0], vm.inputs['Scale']); L(vm.outputs['Vector'], p.inputs['Base Color'])
    # satin oil finish with roughness variation (worn, handled areas a little glossier)
    rn = N('ShaderNodeTexNoise'); rn.inputs['Scale'].default_value = 14.0; rn.inputs['Detail'].default_value = 4.0; L(tc.outputs['Object'], rn.inputs['Vector'])
    rr = N('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.38; rr.inputs['To Max'].default_value = 0.62; L(rn.outputs['Fac'], rr.inputs['Value']); L(rr.outputs[0], p.inputs['Roughness'])
    try: p.inputs['Coat Weight'].default_value = 0.08
    except Exception: pass
    return m

def _mat_brass():
    """antique brass, not mirror gold: shared 'Antique brass' if another package created it, else our own with patina and roughness variation"""
    m = bpy.data.materials.get('Antique brass') or bpy.data.materials.get(PFX + 'antique brass')
    if m: return m
    m = bpy.data.materials.new(PFX + 'antique brass'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _principled(m)
    tc = N('ShaderNodeTexCoord'); nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 35.0; nz.inputs['Detail'].default_value = 6.0; L(tc.outputs['Object'], nz.inputs['Vector'])
    cr = N('ShaderNodeValToRGB'); L(nz.outputs['Fac'], cr.inputs['Fac'])
    cr.color_ramp.elements[0].position = 0.35; cr.color_ramp.elements[0].color = (*_srgb2lin('#5e4a2a'), 1)        # darkened, oxidised
    cr.color_ramp.elements[1].position = 0.7; cr.color_ramp.elements[1].color = (*_srgb2lin('#b08a4a'), 1)         # rubbed brass
    L(cr.outputs['Color'], p.inputs['Base Color']); p.inputs['Metallic'].default_value = 1.0
    rr = N('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.55; rr.inputs['To Max'].default_value = 0.3; L(nz.outputs['Fac'], rr.inputs['Value']); L(rr.outputs[0], p.inputs['Roughness'])
    return m

# ------------------------------------------------------------------------------------------------ mesh helpers
def _mesh_obj(name, bm, material, smooth_angle=40):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if material: me.materials.append(material)
    try: me.set_sharp_from_angle(angle=math.radians(smooth_angle))
    except Exception:
        for f in me.polygons: f.use_smooth = True
    return o

def _bm_box(bm, size, loc, bevel=0.0, segs=2, rot=None):
    sx, sy, sz = size
    g = bmesh.ops.create_cube(bm, size=1.0)['verts']
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=g)
    if bevel > 0:
        edges = list({e for v in g for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=min(bevel, min(size) * 0.45), segments=segs, affect='EDGES', profile=0.5)
        g = [v for v in bm.verts if v.tag is False] if False else None
    return g

def _add_box(parts, size, loc, bevel=0.004, segs=2, rotz=0.0):
    bm = bmesh.new(); g = bmesh.ops.create_cube(bm, size=1.0)['verts']; bmesh.ops.scale(bm, vec=size, verts=g)
    if bevel > 0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(size) * 0.45), segments=segs, affect='EDGES', profile=0.5)
    if rotz: bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(rotz, 3, 'Z'))
    bmesh.ops.translate(bm, verts=bm.verts, vec=loc); parts.append(bm)

def _add_uvsphere(parts, radius, loc, scale=(1, 1, 1), segs=12, rings=8, rot=None):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
    if rot is not None: bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=rot)
    bmesh.ops.translate(bm, verts=bm.verts, vec=loc); parts.append(bm)

def _add_cyl(parts, r1, r2, depth, loc, segs=24, rot=None):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    if rot is not None: bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=rot)
    bmesh.ops.translate(bm, verts=bm.verts, vec=loc); parts.append(bm)

def _add_torus(parts, R, r, loc, rot=None, segs=24, rsegs=8):
    bm = bmesh.new(); vs = []
    for i in range(segs):
        a = 2 * math.pi * i / segs; ring = []
        for j in range(rsegs):
            b = 2 * math.pi * j / rsegs
            ring.append(bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))))
        vs.append(ring)
    for i in range(segs):
        for j in range(rsegs):
            bm.faces.new((vs[i][j], vs[(i + 1) % segs][j], vs[(i + 1) % segs][(j + 1) % rsegs], vs[i][(j + 1) % rsegs]))
    if rot is not None: bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=rot)
    bmesh.ops.translate(bm, verts=bm.verts, vec=loc); parts.append(bm)

def _merge(parts):
    out = bmesh.new()
    for b in parts:
        me = bpy.data.meshes.new('_tmp'); b.to_mesh(me); b.free(); out.from_mesh(me); bpy.data.meshes.remove(me)
    # box-project UVs in metres so the teak grain image maps at real scale
    uv = out.loops.layers.uv.verify(); out.normal_update()
    for f in out.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            co = l.vert.co
            l[uv].uv = (co.x, co.z) if ax == 1 else ((co.y, co.z) if ax == 0 else (co.x, co.y))
    return out

def _root(name, loc=(0, 0, 0), rotz=0.0):
    r = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(r); r.empty_display_size = 0.3
    r.location = loc; r.rotation_euler = (0, 0, rotz); return r

def _parent(root, *objs):
    for o in objs:
        o.parent = root; o.matrix_parent_inverse = Matrix.Identity(4)

def _created(o):
    for c in _family(o): LOG['created'].append(c.name)

# ------------------------------------------------------------------------------------------------ 1. sofa
def build_sofa(center, rotz, width=2.0, depth=1.0):
    import seating
    cream = _mat_boucle(PFX + 'boucle cream e9e1d3', '#e9e1d3')
    prints = [_mat_print(PFX + 'block print rust buti', '#a4462a', '#efe4d0', 'buti'),
              _mat_print(PFX + 'block print indigo jaal', '#2b3f63', '#e9dfcc', 'jaal'),
              _mat_print(PFX + 'block print ivory-rust buti', '#e7dccb', '#a4462a', 'buti', repeat=0.07)]
    throw = _mat_print(PFX + 'throw mustard handloom', '#c98f26', '#efe4d0', 'stripe', repeat=0.5)
    # the builder's own scatter/throw materials would write texture files to assets/gen; hand it ours instead
    old_pm, old_tm = seating._print_mat, seating._throw_mat
    seating._print_mat = lambda color, variant='buti', kind='cotton': prints[0]
    seating._throw_mat = lambda color, stripe='#f1eadb': throw
    try:
        root = seating.make_sofa(PFX + 'Sofa', width=width, depth=depth, style='boucle', color='#e9e1d3', seats=3,
                                 scatter=['#a4462a', '#2b3f63', '#a4462a'], throw_color='#c98f26')
    finally:
        seating._print_mat, seating._throw_mat = old_pm, old_tm
    kids = list(root.children)
    feet = [c for c in kids if c.name.endswith('_feet')]
    for c in kids:
        if c.name.endswith('_upholstery') or c.name.endswith('_back'): c.data.materials.clear(); c.data.materials.append(cream)
        elif '_scatter' in c.name:
            k = int(c.name.rsplit('_scatter', 1)[1].split('.')[0]); c.data.materials.clear(); c.data.materials.append(prints[[0, 1, 2][k % 3]])
        elif c.name.endswith('_fringe'): c.data.materials.clear(); c.data.materials.append(_mat_print(PFX + 'throw fringe', '#d9b46a', '#d9b46a', 'stripe', repeat=0.5))
    # slim recessed teak plinth instead of bun feet (reads as a low teak base line under the deep seat)
    for f in feet: bpy.data.objects.remove(f, do_unlink=True)
    teak = _mat_copy(['seat_wood_6e4528', 'cg_wood_6e4528_teak_veneer', 'Wood #6a4326', 'Door teak'], PFX + 'teak oiled', fallback=('#6e4528', 0.5, 0.0))
    parts = []; W, D = width, depth
    _add_box(parts, (W - 0.10, D - 0.10, 0.052), (0, 0, 0.026), bevel=0.006)              # plinth, set back 5 cm all round
    for sx in (-1, 1):                                                                        # slim tapered teak legs at the four corners, just proud of the plinth
        for sy in (-1, 1):
            _add_cyl(parts, 0.016, 0.022, 0.056, (sx * (W / 2 - 0.075), sy * (D / 2 - 0.075), 0.028), segs=16)
    pl = _mesh_obj(PFX + 'Sofa_plinth', _merge(parts), teak); _parent(root, pl)
    root.location = (center[0], center[1], 0.0); root.rotation_euler = (0, 0, rotz)
    return root

# ------------------------------------------------------------------------------------------------ 2. carved teak sandook (bridal chest)
def build_trunk(center, rotz, L=1.0, Wd=0.55, H=0.42):
    teak = _mat_teak_antique(); brass = _mat_brass()
    wood = []; met = []
    foot_h = 0.055; body0 = foot_h + 0.028; lid_t = 0.04; body1 = H - lid_t
    # turned bun feet
    for sx in (-1, 1):
        for sy in (-1, 1):
            _add_uvsphere(wood, 0.042, (sx * (L / 2 - 0.07), sy * (Wd / 2 - 0.07), foot_h * 0.52), scale=(1, 1, 0.66), segs=16, rings=10)
            _add_cyl(wood, 0.03, 0.036, 0.012, (sx * (L / 2 - 0.07), sy * (Wd / 2 - 0.07), foot_h - 0.004), segs=16)
    # plinth moulding, body, top moulding, lid (slightly proud, softly bevelled)
    _add_box(wood, (L + 0.03, Wd + 0.03, 0.03), (0, 0, foot_h + 0.015), bevel=0.008, segs=3)
    _add_box(wood, (L, Wd, body1 - body0 + 0.004), (0, 0, (body0 + body1) / 2), bevel=0.006, segs=2)
    _add_box(wood, (L + 0.018, Wd + 0.018, 0.022), (0, 0, body1 - 0.006), bevel=0.006, segs=2)
    _add_box(wood, (L + 0.034, Wd + 0.034, lid_t - 0.004), (0, 0, body1 + (lid_t - 0.004) / 2 + 0.002), bevel=0.012, segs=3)
    # raised panel frames on the long faces: 3 panels each, with a carved lotus medallion in each
    pz0, pz1 = body0 + 0.035, body1 - 0.035; ph = pz1 - pz0; npan = 3; pw = (L - 0.06 - (npan - 1) * 0.035) / npan
    for sy in (-1, 1):
        y = sy * (Wd / 2 + 0.006)
        for i in range(npan):
            cx = -L / 2 + 0.03 + pw / 2 + i * (pw + 0.035)
            # frame: 4 bevelled mouldings around a recessed field
            _add_box(wood, (pw, 0.012, 0.016), (cx, y, pz1 - 0.008), bevel=0.004)
            _add_box(wood, (pw, 0.012, 0.016), (cx, y, pz0 + 0.008), bevel=0.004)
            _add_box(wood, (0.016, 0.012, ph), (cx - pw / 2 + 0.008, y, (pz0 + pz1) / 2), bevel=0.004)
            _add_box(wood, (0.016, 0.012, ph), (cx + pw / 2 - 0.008, y, (pz0 + pz1) / 2), bevel=0.004)
            # lotus medallion: ring of 8 petals + boss
            mz = (pz0 + pz1) / 2; R = min(pw, ph) * 0.26
            for k in range(8):
                a = 2 * math.pi * k / 8
                rot = Matrix.Rotation(-a, 3, 'Y') if sy < 0 else Matrix.Rotation(a, 3, 'Y')
                _add_uvsphere(wood, 1.0, (cx + R * 0.62 * math.cos(a), y + sy * 0.004, mz + R * 0.62 * math.sin(a)), scale=(R * 0.5, 0.007, R * 0.22), segs=10, rings=6,
                              rot=Matrix.Rotation(a, 3, 'Y') @ Matrix.Identity(3))
            _add_uvsphere(wood, 1.0, (cx, y + sy * 0.006, mz), scale=(R * 0.3, 0.012, R * 0.3), segs=12, rings=8)
            # small corner rosettes in the field
            for dx in (-1, 1):
                for dz in (-1, 1):
                    _add_uvsphere(wood, 1.0, (cx + dx * (pw / 2 - 0.045), y + sy * 0.003, mz + dz * (ph / 2 - 0.04)), scale=(0.011, 0.005, 0.011), segs=8, rings=6)
        # brass studs along top and bottom rails
        for i in range(17):
            x = -L / 2 + 0.03 + i * (L - 0.06) / 16
            for z in (body0 + 0.016, body1 - 0.016):
                _add_uvsphere(met, 0.0065, (x, sy * (Wd / 2 + 0.002), z), scale=(1, 0.6, 1), segs=8, rings=6)
    # end panels: one carved field + brass drop-ring handle with a round back plate
    for sx in (-1, 1):
        x = sx * (L / 2 + 0.006)
        _add_box(wood, (0.012, Wd - 0.08, 0.016), (x, 0, pz1 - 0.008), bevel=0.004); _add_box(wood, (0.012, Wd - 0.08, 0.016), (x, 0, pz0 + 0.008), bevel=0.004)
        _add_box(wood, (0.012, 0.016, ph), (x, -(Wd - 0.08) / 2 + 0.008, (pz0 + pz1) / 2), bevel=0.004); _add_box(wood, (0.012, 0.016, ph), (x, (Wd - 0.08) / 2 - 0.008, (pz0 + pz1) / 2), bevel=0.004)
        _add_cyl(met, 0.032, 0.03, 0.006, (sx * (L / 2 + 0.004), 0, body1 - 0.07), segs=24, rot=Matrix.Rotation(math.pi / 2, 3, 'Y'))
        _add_torus(met, 0.042, 0.0055, (sx * (L / 2 + 0.012), 0, body1 - 0.07 - 0.046), rot=Matrix.Rotation(math.pi / 2, 3, 'Y') @ Matrix.Rotation(0, 3, 'Z'), segs=28, rsegs=8)
    # brass corner straps: vertical L-angles on the four body corners and angle plates on the lid corners
    for sx in (-1, 1):
        for sy in (-1, 1):
            _add_box(met, (0.06, 0.004, body1 - body0 + 0.03), (sx * (L / 2 - 0.028), sy * (Wd / 2 + 0.0035), (body0 + body1) / 2), bevel=0.0015)
            _add_box(met, (0.004, 0.06, body1 - body0 + 0.03), (sx * (L / 2 + 0.0035), sy * (Wd / 2 - 0.028), (body0 + body1) / 2), bevel=0.0015)
            for k in range(4):
                z = body0 + 0.04 + k * (body1 - body0 - 0.08) / 3
                _add_uvsphere(met, 0.006, (sx * (L / 2 - 0.028), sy * (Wd / 2 + 0.006), z), scale=(1, 0.6, 1), segs=8, rings=6)
            _add_box(met, (0.09, 0.09, 0.003), (sx * (L / 2 + 0.017 - 0.045), sy * (Wd / 2 + 0.017 - 0.045), H + 0.0005), bevel=0.0012)
            _add_box(met, (0.09, 0.004, lid_t - 0.006), (sx * (L / 2 + 0.017 - 0.045), sy * (Wd / 2 + 0.019), body1 + lid_t / 2), bevel=0.0012)
    # front hasp + lock plate (front = -Y side)
    _add_box(met, (0.11, 0.004, 0.13), (0, -(Wd / 2 + 0.012), body1 - 0.055), bevel=0.0025)
    _add_cyl(met, 0.016, 0.016, 0.006, (0, -(Wd / 2 + 0.016), body1 - 0.07), segs=20, rot=Matrix.Rotation(math.pi / 2, 3, 'X'))
    _add_box(met, (0.035, 0.008, 0.075), (0, -(Wd / 2 + 0.02), body1 + 0.005), bevel=0.003)
    root = _root(PFX + 'Antique sandook (carved teak chest)')
    ow = _mesh_obj(PFX + 'Antique sandook_teak', _merge(wood), teak, 35); om = _mesh_obj(PFX + 'Antique sandook_brass', _merge(met), brass, 35)
    _parent(root, ow, om); root.location = (center[0], center[1], 0.0); root.rotation_euler = (0, 0, rotz); root['dims'] = (L, Wd, H)
    return root

# ------------------------------------------------------------------------------------------------ 3. lounge chair (teak + cane planter's chair)
def build_lounge(center, rotz):
    import seating
    root = seating.make_armchair(PFX + 'Lounge chair (teak + cane)', style='planter', wood='#6e4528', cushion_color='#e9e1d3', width=0.72)
    # cream cushion in the same nubby boucle family as the sofa (lighter weave), rust block-print lumbar pillow
    cream = _mat_boucle(PFX + 'linen-boucle cream e9e1d3 fine', '#e9e1d3')
    for c in root.children:
        if c.name.endswith('_cushion'): c.data.materials.clear(); c.data.materials.append(cream)
    try:
        sz = (0.42, 0.26, 0.12); pl = seating._pillow(*sz, 4242, piping=0.0035)
        # one BVH over the chair (root still at the origin, so object space = chair space): seat top and the raked cane back by ray casts
        V = []; F = []
        for c in root.children:
            if c.type != 'MESH': continue
            off = len(V); V += [tuple(c.matrix_local @ v.co) for v in c.data.vertices]; F += [tuple(off + i for i in p.vertices) for p in c.data.polygons]
        bvh = BVHTree.FromPolygons(V, F)
        top = bvh.ray_cast(Vector((0, 0.05, 1.5)), Vector((0, 0, -1))); zs = top[0].z if top[0] is not None else 0.47
        zc = zs + 0.15; hb = bvh.ray_cast(Vector((0, -0.4, zc)), Vector((0, 1, 0))); yb = hb[0].y if hb[0] is not None else 0.25
        rake = math.atan(0.405)                                   # the planter back leans back by atan(0.405) from vertical
        # pillow lies in xy with thickness along z: stand it up (rotate +90 about X: its +z face looks toward -y), then lean it back with the chair
        M = Matrix.Translation((0, yb - sz[2] * 0.42 / math.cos(rake), zc)) @ Matrix.Rotation(-rake, 4, 'X') @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Rotation(math.radians(2), 4, 'Z')
        pl.xf(np.array(M))
        po = seating._obj(PFX + 'Lounge chair_lumbar', [pl], _mat_print(PFX + 'block print rust buti small', '#a4462a', '#efe4d0', 'buti', repeat=0.06))
        _parent(root, po)
    except Exception as e:
        LOG['notes'].append(f'lumbar pillow skipped: {e!r}')
    root.location = (center[0], center[1], 0.0); root.rotation_euler = (0, 0, rotz)
    return root

# ------------------------------------------------------------------------------------------------ layout
LAYOUT = dict(
    sofa=(3.94, 1.98, -math.pi / 2, 2.0, 1.0),       # centre x, y, rotation (front faces -X / west), width, depth  -> x 3.44..4.44, y 0.98..2.98
    trunk=(2.78, 1.98, math.pi / 2),                 # long axis along y, hasp facing the sofa (east)        -> x 2.505..3.055, y 1.48..2.48
    lounge=(1.97, 1.11, math.radians(125)),          # front (-Y) turned to face north-east, toward the chest and sofa
    plant=(4.14, 0.70, 0.8),                         # (x, y, scale) against the brick, beside the sofa's south end
    side19=(1.33, 1.55),                             # teak side table + clay table lamp, between the lounge chair and the cane armchair
    lamp21=(1.27, 0.80),                             # floor lamp behind the lounge chair (reading light), clear of the Bedroom 3 door
    table15=(2.66, 0.86),                            # small brass table at the lounge chair's elbow
    pouf23=(2.80, 2.74),
    rug11=(2.84, 1.87),                              # jute rug re-centred under the new group: front legs of sofa, chairs on it
    arm13=(1.904, 2.06),                             # cane armchair nudged 0.12 m north to make room for the lounge chair
    pouf24=(2.86, 1.25),
)

def _clear_previous():
    for o in [o for o in bpy.data.objects if o.name.startswith(PFX) and o.parent is None]: _delete_tree(o)

def apply(layout=None):
    lay = dict(LAYOUT, **(layout or {})); LOG.update(removed=[], moved=[], created=[], notes=[])
    _clear_previous()
    # ---- 1. sofa
    old = _find('Living – Sofa #12', 'sofa')
    if old is not None:
        mn, mx = _hbounds(old); LOG['notes'].append(f'old sofa {old.name} bounds {[round(v, 2) for v in mn]}..{[round(v, 2) for v in mx]}'); _remove(old, 'replaced by cream boucle sofa (client)')
    x, y, r, w, d = lay['sofa']; s = build_sofa((x, y), r, w, d); _created(s)
    # ---- 2. antique chest replaces the marble round coffee table; urli moves onto it
    t16 = _find('Living – Round table #16', None)
    if t16 is None:
        cands = [o for o in _roots() if 'round table' in o.name.lower() and _in_room(o) and any(sl.material and 'marble' in sl.material.name.lower() for c in _family(o) for sl in getattr(c, 'material_slots', []))]
        t16 = cands[0] if cands else None
    _remove(t16, 'replaced by antique carved teak sandook (audit #22)')
    x, y, r = lay['trunk']; tr = build_trunk((x, y), r); _created(tr)
    urli = _find('Living – Urli #17', None)
    if urli is not None: _move_xy(urli, x, y, 'onto the sandook top (its table was replaced)', z=0.42 + 0.0005)
    # ---- 3. lounge chair replaces Armchair #14 (tan-leather pad)
    a14 = _find('Living – Armchair #14', 'armchair', mats=['leather'])
    _remove(a14, 'replaced by teak + cane lounge chair (audit #24, no leather)')
    x, y, r = lay['lounge']; lc = build_lounge((x, y), r); _created(lc)
    # ---- 4. re-arrangement
    bpy.context.view_layer.update()
    pl = _find('Living – Plant #22', None)
    if pl is not None:
        sc = lay['plant'][2]; pl.scale = pl.scale * sc; bpy.context.view_layer.update()
        _move_xy(pl, lay['plant'][0], lay['plant'][1], f'off the open slider track / curtain / brick (audit #20), scaled x{sc}, turned 90 deg', rot=math.pi / 2)
    t19 = _find('Living – Round table #19', None); l20 = _find('Living – Table lamp #20', None)
    if t19 is not None:
        mn, mx = _hbounds(t19); c19 = ((mn.x + mx.x) / 2, (mn.y + mx.y) / 2)
        L2 = _near_light((c19[0], c19[1], 0.93), 0.4) if l20 is not None else None
        _move_xy(t19, *lay['side19'], 'cleared from the open slider half; now between the two chairs')
        if l20 is not None:
            mn2, mx2 = _hbounds(t19); _move_xy(l20, *lay['side19'], 'with its side table', z=mx2.z + 0.0005, lights=[L2])
    l21 = _find('Living – Floor lamp #21', None)
    if l21 is not None:
        mn, mx = _hbounds(l21); L3 = _near_light(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, 1.43), 0.4)
        _move_xy(l21, *lay['lamp21'], 'shade overlapped the Bedroom 3 door jamb (audit #29); now a reading lamp behind the lounge chair', lights=[L3])
    t15 = _find('Living – Round table #15', None)
    if t15 is not None: _move_xy(t15, *lay['table15'], 'side table for the lounge chair')
    t18 = _find('Living – Round table #18', None)
    _remove(t18, 'redundant low brass table next to the new coffee chest; it stood in the walkway along the slider')
    rug = _find('Living – Rug #11', None)
    if rug is not None: _move_xy(rug, *lay['rug11'], 're-centred under the new seating group')
    a13 = _find('Living – Armchair #13', None)
    if a13 is not None: _move_xy(a13, *lay['arm13'], 'nudged north to make room for the lounge chair')
    p23 = _find('Living – Pouf #23', None); p24 = _find('Living – Pouf #24', None)
    if p23 is not None: _move_xy(p23, *lay['pouf23'], 'cleared from the new chest')
    if p24 is not None: _move_xy(p24, *lay['pouf24'], 'cleared from Armchair #13 (audit #41)')
    bpy.context.view_layer.update()
    return LOG

def write_log(path=None):
    path = path or os.path.join(HERE, 'v8_living.json')
    json.dump(dict(package='living', scope='Living room x 1.03..4.49, y -0.49..4.02 (furnishings only)', **LOG), open(path, 'w'), indent=1, ensure_ascii=False)
    return path

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if len(argv) < 2: print('usage: python3 v8_living.py in.blend out.blend'); sys.exit(2)
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(argv[0]))
    apply(); print(json.dumps(LOG, indent=1, ensure_ascii=False))
    write_log()
    bpy.ops.file.pack_all() if False else None
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(argv[1]), compress=True)
    print('saved', argv[1])
