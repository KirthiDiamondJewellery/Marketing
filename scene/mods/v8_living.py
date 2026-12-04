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
    elif variant == 'kantha':      # rows of running stitch with a gentle wave, every other row offset
        for r in range(8):
            yc = (r + 0.5) / 8 + 0.012 * np.sin(2 * np.pi * (xx * 2 + r * 0.3)); on = ((xx * 24 + (r % 2) * 0.5) % 1.0) < 0.55
            mask = np.maximum(mask, ((np.abs(yy - yc) < 0.010) & on).astype(np.float32))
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
    mr = N('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.40; mr.inputs['To Max'].default_value = 0.52; L(nz.outputs['Fac'], mr.inputs['Value'])
    hs = N('ShaderNodeHueSaturation'); hs.inputs['Hue'].default_value = 0.485; hs.inputs['Saturation'].default_value = 1.05; hs.inputs['Value'].default_value = 1.0
    if p.inputs['Base Color'].links: L(p.inputs['Base Color'].links[0].from_socket, hs.inputs['Color'])
    else: hs.inputs['Color'].default_value = p.inputs['Base Color'].default_value
    vm = N('ShaderNodeVectorMath'); vm.operation = 'SCALE'; L(hs.outputs['Color'], vm.inputs[0])
    at = N('ShaderNodeAttribute'); at.attribute_name = 'v8_board'; ab = N('ShaderNodeMapRange'); ab.inputs['To Min'].default_value = 0.84; ab.inputs['To Max'].default_value = 1.12; L(at.outputs['Fac'], ab.inputs['Value'])
    ao = N('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.015; ao.samples = 8
    ag = N('ShaderNodeMapRange'); ag.inputs['To Min'].default_value = 0.45; ag.inputs['To Max'].default_value = 1.0; L(ao.outputs['AO'], ag.inputs['Value'])
    f1 = N('ShaderNodeMath'); f1.operation = 'MULTIPLY'; L(mr.outputs[0], f1.inputs[0]); L(ab.outputs[0], f1.inputs[1])
    f2 = N('ShaderNodeMath'); f2.operation = 'MULTIPLY'; L(f1.outputs[0], f2.inputs[0]); L(ag.outputs[0], f2.inputs[1])
    L(f2.outputs[0], vm.inputs['Scale']); L(vm.outputs['Vector'], p.inputs['Base Color'])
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
    out = bmesh.new(); rng = np.random.default_rng(len(parts))
    for b in parts:
        lay = b.verts.layers.float.new('v8_board'); val = float(rng.random())
        for v in b.verts: v[lay] = val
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
def _mesh_islands(o):
    """list of vertex-index sets, one per connected piece of a mesh"""
    me = o.data; adj = [[] for _ in me.vertices]
    for e in me.edges: a, b = e.vertices; adj[a].append(b); adj[b].append(a)
    seen = [False] * len(me.vertices); out = []
    for s in range(len(me.vertices)):
        if seen[s]: continue
        st = [s]; seen[s] = True; comp = []
        while st:
            v = st.pop(); comp.append(v)
            for w in adj[v]:
                if not seen[w]: seen[w] = True; st.append(w)
        out.append(comp)
    return out

def _delete_verts(o, idx):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); s = set(idx)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index in s], context='VERTS'); bm.to_mesh(o.data); bm.free()

def _bvh_local(objs):
    V = []; F = []
    for c in objs:
        if c.type != 'MESH': continue
        off = len(V); V += [tuple(c.matrix_local @ v.co) for v in c.data.vertices]; F += [tuple(off + i for i in p.vertices) for p in c.data.polygons]
    return BVHTree.FromPolygons(V, F)

def _simulate_throw(name, colliders, x0, x1, yc, width, z, mat, frames=80):
    """cloth-simulated folded throw: a strip (x0..x1 along X, `width` along Y) dropped from height z onto the collider objects.
    Returns the mesh object (modifiers applied, 5 mm thick, straight stripe UVs: V runs along the drape)."""
    nx, ny = 48, 18
    bm = bmesh.new(); grid = []
    for i in range(nx + 1):
        row = []
        for j in range(ny + 1):
            row.append(bm.verts.new((x0 + (x1 - x0) * i / nx, yc - width / 2 + width * j / ny, z)))
        grid.append(row)
    for i in range(nx):
        for j in range(ny): bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (l.vert.co.y - (yc - width / 2), l.vert.co.x - x0)     # U across the throw, V along it (stripes run across)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat)
    for f in me.polygons: f.use_smooth = True
    cols = []
    for c in colliders:
        m = c.modifiers.new('v8_collision', 'COLLISION'); c.collision.thickness_outer = 0.004; c.collision.cloth_friction = 40.0; c.collision.damping = 0.6; cols.append(c)
    cl = o.modifiers.new('cloth', 'CLOTH'); s = cl.settings
    s.quality = 8; s.mass = 0.45; s.air_damping = 3.0
    cl.collision_settings.distance_min = 0.004; cl.collision_settings.friction = 40.0; cl.collision_settings.use_self_collision = False
    cl.point_cache.frame_start = 1; cl.point_cache.frame_end = frames
    sc = bpy.context.scene; f0 = sc.frame_current
    for f in range(1, frames + 1): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); nm = bpy.data.meshes.new_from_object(ev)
    sc.frame_set(f0)
    o.modifiers.clear(); old = o.data; o.data = nm; nm.name = name; bpy.data.meshes.remove(old)
    for c in cols:
        for m in [m for m in c.modifiers if m.name == 'v8_collision']: c.modifiers.remove(m)
    # thickness (woven throw folded in thirds ~ 5 mm) and soft shading
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.005); bm.to_mesh(o.data); bm.free()
    for f in o.data.polygons: f.use_smooth = True
    return o

def _fringe(o, xend_world_sign, length=0.03, mat=None):
    """short knotted fringe along the two short ends of the throw (verts at the min/max of the strip's original X)"""
    me = o.data; uvl = me.uv_layers[0].data; vpos = {}
    for p in me.polygons:
        for li in p.loop_indices: vpos[me.loops[li].vertex_index] = uvl[li].uv[1]
    vmax = max(vpos.values()); parts = []
    for end in (0.0, vmax):
        ends = sorted([i for i, v in vpos.items() if abs(v - end) < 1e-4], key=lambda i: me.vertices[i].co.y)
        inner = {i: min((j for j, v in vpos.items() if abs(v - (end + (0.02 if end == 0 else -0.02))) < 0.012), key=lambda j: (me.vertices[j].co - me.vertices[i].co).length, default=None) for i in ends[::2]}
        for i, j in inner.items():
            if j is None: continue
            a = me.vertices[i].co; d = (a - me.vertices[j].co).normalized(); d.z = min(d.z, -0.2); d.normalize()
            for k in range(2):
                p0 = a + Vector((0, 0.004 * k, 0)); _add_cyl(parts, 0.0018, 0.0012, length, p0 + d * length / 2, segs=5, rot=d.to_track_quat('Z', 'Y').to_matrix())
    return _mesh_obj(o.name + '_fringe', _merge(parts), mat or o.data.materials[0], 60) if parts else None

def build_sofa(center, rotz, width=1.9, depth=1.0):
    import seating
    cream = _mat_boucle(PFX + 'boucle cream e9e1d3', '#e9e1d3')
    root = seating.make_sofa(PFX + 'Sofa', width=width, depth=depth, style='boucle', color='#e9e1d3', seats=3, scatter=None, throw_color=None)
    W, D = width, depth; aw, foot, deck, seat_t, bt, ah = 0.27, 0.055, 0.265, 0.17, 0.17, 0.62; IW = W - 2 * aw
    dz = 0.015                                         # raise the upholstery onto a 70 mm plinth
    kids = list(root.children)
    for c in kids:
        if c.name.endswith('_feet'): bpy.data.objects.remove(c, do_unlink=True); continue
        if c.type == 'MESH':
            c.data.materials.clear(); c.data.materials.append(cream); c.location.z += dz
    up = next(c for c in root.children if c.name.endswith('_upholstery'))
    # the builder's seat deck is an open shell (top + front only) that stops short of the arms: remove it, build a closed base block instead
    deck_isl = []
    for isl in _mesh_islands(up):
        P = np.array([up.data.vertices[i].co for i in isl])
        if P[:, 2].max() < deck + 0.004 and P[:, 2].min() > foot - 0.004 and P[:, 0].max() - P[:, 0].min() > IW: deck_isl += isl
    if deck_isl: _delete_verts(up, deck_isl)
    else: LOG['notes'].append('sofa deck island not found; base block added in front of it')
    base = []; y_front = -D / 2 + 0.012 + 0.012; y_back = D / 2 - 0.03; hb = deck - foot
    _add_box(base, (IW + 0.03, y_back - y_front, hb), (0, (y_front + y_back) / 2, foot + dz + hb / 2), bevel=0.022, segs=4)
    for z in (foot + dz + hb - 0.012, foot + dz + 0.012):                               # welts along the front top and bottom edges
        _add_cyl(base, 0.004, 0.004, IW - 0.02, (0, y_front + 0.004, z), segs=8, rot=Matrix.Rotation(math.pi / 2, 3, 'Y'))
    bo = _mesh_obj(PFX + 'Sofa_base', _merge(base), cream, 50); _parent(root, bo)
    # continuous teak plinth under arms and base: 70 mm, recessed 20 mm, 2 mm bevel
    teak = _mat_copy(['seat_wood_6e4528', 'cg_wood_6e4528_teak_veneer', 'Wood #6a4326', 'Door teak'], PFX + 'teak oiled', fallback=('#6e4528', 0.5, 0.0))
    pl = []; _add_box(pl, (W - 0.04, D - 0.04, foot + dz), (0, 0, (foot + dz) / 2), bevel=0.002, segs=2)
    po = _mesh_obj(PFX + 'Sofa_plinth', _merge(pl), teak, 30); _parent(root, po)
    bpy.context.view_layer.update()
    # plump scatter cushions leaning on the back: rust kantha 60, olive block print 50, ivory/rust buti lumbar 35x55 (piped)
    backs = [c for c in root.children if c.type == 'MESH' and not c.name.endswith(('_plinth',))]
    bvh = _bvh_local(backs); z_seat = deck + seat_t + dz
    specs = [((0.56, 0.56, 0.16), IW / 2 - 0.30, 22, -11, 0.0, 0.015, _mat_print(PFX + 'kantha rust', '#a4462a', '#efe4d0', 'kantha', repeat=0.20)),
             ((0.47, 0.47, 0.15), IW / 2 - 0.66, 24, -5, 0.0, 0.012, _mat_print(PFX + 'block print peacock teal jaal', '#0e6b72', '#e0ab2a', 'jaal', repeat=0.16)),
             ((0.55, 0.35, 0.14), 0.12, 12, 4, 0.0035, 0.0, _mat_print(PFX + 'block print mustard-rust buti', '#d6a31c', '#9e3f22', 'buti', repeat=0.16))]
    placed = []
    for k, (sz, x, tilt, yaw, pipe, chop, m) in enumerate(specs):
        p = seating._pillow(sz[0], sz[1], sz[2], 9100 + k, n=16, pinch=0.06, plump=0.5, piping=pipe, chop=chop)
        seating._lean_pillow(bvh, p, x, z_seat + 0.006, sz, tilt=tilt, yaw=yaw, roll=(2, -3, 1)[k], press=0.03 if k < 2 else 0.015)
        ob = seating._obj(f'{PFX}Sofa_cushion{k}', [p], m); _parent(root, ob); placed.append(ob)
        bvh = _bvh_local(backs + placed)
    # cloth-simulated throw (oatmeal handloom with rust stripes) folded over the right arm, spilling onto the seat and the outside face
    tm = _mat_print(PFX + 'throw peacock teal handloom', '#0f6f74', '#e0ab2a', 'stripe', repeat=0.9)
    xa = -(W / 2 - aw / 2)                                    # left arm (north end in the room); cushions sit toward the other end
    col = [c for c in root.children if c.type == 'MESH' and c.name.endswith(('_upholstery', '_base'))] + placed
    th = _simulate_throw(PFX + 'Sofa_throw', col, xa - 0.36, xa + 0.58, -D / 2 + 0.30, 0.46, ah + dz + 0.05, tm)
    _parent(root, th)
    fr = _fringe(th, 1, 0.03, _mat_print(PFX + 'throw fringe', '#d3a43a', '#d3a43a', 'stripe', repeat=0.9))
    if fr: _parent(root, fr)
    root.location = (center[0], center[1], 0.0); root.rotation_euler = (0, 0, rotz)
    return root

# ------------------------------------------------------------------------------------------------ 2. carved teak sandook (bridal chest)
def build_trunk(center, rotz, L=1.0, Wd=0.55, H=0.42):
    teak = _mat_teak_antique(); brass = _mat_brass()
    wood = []; met = []
    foot_h = 0.055; body0 = foot_h + 0.028; lid_t = 0.04; body1 = H - lid_t
    for sx in (-1, 1):
        for sy in (-1, 1):
            _add_uvsphere(wood, 0.042, (sx * (L / 2 - 0.07), sy * (Wd / 2 - 0.07), foot_h * 0.52), scale=(1, 1, 0.66), segs=16, rings=10)
            _add_cyl(wood, 0.03, 0.036, 0.012, (sx * (L / 2 - 0.07), sy * (Wd / 2 - 0.07), foot_h - 0.004), segs=16)
    _add_box(wood, (L + 0.03, Wd + 0.03, 0.03), (0, 0, foot_h + 0.015), bevel=0.006, segs=3)
    # carcass from 4 boards per long face (horizontal planks), 2-3 mm edge bevels so the joints read
    nb = 4; hb = (body1 - body0 + 0.004) / nb
    for k in range(nb):
        _add_box(wood, (L, Wd, hb - 0.0015), (0, 0, body0 - 0.002 + hb * (k + 0.5)), bevel=0.0025, segs=2)
    _add_box(wood, (L + 0.018, Wd + 0.018, 0.022), (0, 0, body1 - 0.006), bevel=0.003, segs=2)
    # lid: three boards along the length with V joints
    lw = (Wd + 0.034) / 3
    for k in range(3):
        _add_box(wood, (L + 0.034, lw - 0.002, lid_t - 0.004), (0, -(Wd + 0.034) / 2 + lw * (k + 0.5), body1 + (lid_t - 0.004) / 2 + 0.002), bevel=0.003, segs=2)
    _add_box(wood, (L + 0.04, Wd + 0.04, 0.012), (0, 0, body1 + 0.008), bevel=0.003, segs=2)        # lid lip moulding
    pz0, pz1 = body0 + 0.035, body1 - 0.035; ph = pz1 - pz0; npan = 3; pw = (L - 0.06 - (npan - 1) * 0.035) / npan
    for sy in (-1, 1):
        y = sy * (Wd / 2 + 0.006)
        for i in range(npan):
            cx = -L / 2 + 0.03 + pw / 2 + i * (pw + 0.035)
            _add_box(wood, (pw, 0.012, 0.016), (cx, y, pz1 - 0.008), bevel=0.0025)
            _add_box(wood, (pw, 0.012, 0.016), (cx, y, pz0 + 0.008), bevel=0.0025)
            _add_box(wood, (0.016, 0.012, ph), (cx - pw / 2 + 0.008, y, (pz0 + pz1) / 2), bevel=0.0025)
            _add_box(wood, (0.016, 0.012, ph), (cx + pw / 2 - 0.008, y, (pz0 + pz1) / 2), bevel=0.0025)
            mz = (pz0 + pz1) / 2; R = min(pw, ph) * 0.27
            for k in range(8):                                                      # lotus: 8 petals in 10 mm relief + 12 mm boss
                a = 2 * math.pi * k / 8
                _add_uvsphere(wood, 1.0, (cx + R * 0.62 * math.cos(a), y + sy * 0.003, mz + R * 0.62 * math.sin(a)), scale=(R * 0.5, 0.010, R * 0.22), segs=10, rings=6,
                              rot=Matrix.Rotation(a, 3, 'Y'))
            for k in range(8):                                                      # inner ring of small petals offset by half a step
                a = 2 * math.pi * (k + 0.5) / 8
                _add_uvsphere(wood, 1.0, (cx + R * 0.32 * math.cos(a), y + sy * 0.004, mz + R * 0.32 * math.sin(a)), scale=(R * 0.28, 0.009, R * 0.13), segs=8, rings=6,
                              rot=Matrix.Rotation(a, 3, 'Y'))
            _add_uvsphere(wood, 1.0, (cx, y + sy * 0.006, mz), scale=(R * 0.22, 0.012, R * 0.22), segs=12, rings=8)
            for dx in (-1, 1):
                for dz in (-1, 1):
                    _add_uvsphere(wood, 1.0, (cx + dx * (pw / 2 - 0.045), y + sy * 0.003, mz + dz * (ph / 2 - 0.04)), scale=(0.012, 0.008, 0.012), segs=8, rings=6)
        for i in range(17):
            x = -L / 2 + 0.03 + i * (L - 0.06) / 16
            for z in (body0 + 0.016, body1 - 0.016):
                _add_uvsphere(met, 0.0065, (x, sy * (Wd / 2 + 0.002), z), scale=(1, 0.6, 1), segs=8, rings=6)
    for sx in (-1, 1):
        x = sx * (L / 2 + 0.006)
        _add_box(wood, (0.012, Wd - 0.08, 0.016), (x, 0, pz1 - 0.008), bevel=0.0025); _add_box(wood, (0.012, Wd - 0.08, 0.016), (x, 0, pz0 + 0.008), bevel=0.0025)
        _add_box(wood, (0.012, 0.016, ph), (x, -(Wd - 0.08) / 2 + 0.008, (pz0 + pz1) / 2), bevel=0.0025); _add_box(wood, (0.012, 0.016, ph), (x, (Wd - 0.08) / 2 - 0.008, (pz0 + pz1) / 2), bevel=0.0025)
        _add_cyl(met, 0.032, 0.03, 0.006, (sx * (L / 2 + 0.004), 0, body1 - 0.07), segs=24, rot=Matrix.Rotation(math.pi / 2, 3, 'Y'))
        _add_torus(met, 0.042, 0.0055, (sx * (L / 2 + 0.012), 0, body1 - 0.07 - 0.046), rot=Matrix.Rotation(math.pi / 2, 3, 'Y'), segs=28, rsegs=8)
    for sx in (-1, 1):
        for sy in (-1, 1):
            _add_box(met, (0.06, 0.004, body1 - body0 + 0.03), (sx * (L / 2 - 0.028), sy * (Wd / 2 + 0.0035), (body0 + body1) / 2), bevel=0.0015)
            _add_box(met, (0.004, 0.06, body1 - body0 + 0.03), (sx * (L / 2 + 0.0035), sy * (Wd / 2 - 0.028), (body0 + body1) / 2), bevel=0.0015)
            for k in range(4):
                z = body0 + 0.04 + k * (body1 - body0 - 0.08) / 3
                _add_uvsphere(met, 0.006, (sx * (L / 2 - 0.028), sy * (Wd / 2 + 0.006), z), scale=(1, 0.6, 1), segs=8, rings=6)
            _add_box(met, (0.09, 0.09, 0.003), (sx * (L / 2 + 0.017 - 0.045), sy * (Wd / 2 + 0.017 - 0.045), H + 0.0005), bevel=0.0012)
            _add_box(met, (0.09, 0.004, lid_t - 0.006), (sx * (L / 2 + 0.017 - 0.045), sy * (Wd / 2 + 0.023), body1 + lid_t / 2), bevel=0.0012)
    _add_box(met, (0.11, 0.004, 0.13), (0, -(Wd / 2 + 0.012), body1 - 0.055), bevel=0.0025)
    _add_cyl(met, 0.016, 0.016, 0.006, (0, -(Wd / 2 + 0.016), body1 - 0.07), segs=20, rot=Matrix.Rotation(math.pi / 2, 3, 'X'))
    _add_box(met, (0.035, 0.008, 0.075), (0, -(Wd / 2 + 0.024), body1 + 0.005), bevel=0.003)
    root = _root(PFX + 'Antique sandook (carved teak chest)')
    ow = _mesh_obj(PFX + 'Antique sandook_teak', _merge(wood), teak, 35); om = _mesh_obj(PFX + 'Antique sandook_brass', _merge(met), brass, 35)
    _parent(root, ow, om); root.location = (center[0], center[1], 0.0); root.rotation_euler = (0, 0, rotz); root['dims'] = (L, Wd, H)
    return root

# ------------------------------------------------------------------------------------------------ 3. lounge chair (teak + cane planter's chair)
def build_lounge(center, rotz):
    import seating
    root = seating.make_armchair(PFX + 'Lounge chair (teak + cane)', style='planter', wood='#6e4528', cushion_color='#e9e1d3', width=0.72)
    cream = _mat_boucle(PFX + 'linen-boucle cream e9e1d3 fine', '#e9e1d3')
    for c in root.children:
        if c.name.endswith('_cushion'): c.data.materials.clear(); c.data.materials.append(cream)
    try:
        sz = (0.44, 0.27, 0.13); pl = seating._pillow(*sz, 4242, n=16, pinch=0.05, plump=0.5, piping=0.0)
        bvh = _bvh_local(list(root.children))
        top = bvh.ray_cast(Vector((0, 0.05, 1.5)), Vector((0, 0, -1))); zs = top[0].z if top[0] is not None else 0.47
        zc = zs + 0.15; hb = bvh.ray_cast(Vector((0, -0.4, zc)), Vector((0, 1, 0))); yb = hb[0].y if hb[0] is not None else 0.25
        rake = math.atan(0.405)
        M = Matrix.Translation((0, yb - sz[2] * 0.42 / math.cos(rake), zc)) @ Matrix.Rotation(-rake, 4, 'X') @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Rotation(math.radians(2), 4, 'Z')
        pl.xf(np.array(M))
        po = seating._obj(PFX + 'Lounge chair_lumbar', [pl], _mat_print(PFX + 'ochre handloom stripe', '#b8862e', '#efe4d0', 'stripe', repeat=0.5)); _parent(root, po)
    except Exception as e:
        LOG['notes'].append(f'lumbar pillow skipped: {e!r}')
    root.location = (center[0], center[1], 0.0); root.rotation_euler = (0, 0, rotz)
    return root

# ------------------------------------------------------------------------------------------------ 4. bird of paradise in a ribbed terracotta pot (replaces the duplicated potted_plant_01)
def _mat_leaf():
    m = bpy.data.materials.get(PFX + 'strelitzia leaf')
    if m: return m
    m = bpy.data.materials.new(PFX + 'strelitzia leaf'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _principled(m)
    tc = N('ShaderNodeTexCoord'); sep = N('ShaderNodeSeparateXYZ'); L(tc.outputs['UV'], sep.inputs['Vector'])
    # u = along the blade (0..1), v = across (-1..1): midrib, parallel side veins, colour drift by leaf (object random) and toward the tip
    av = N('ShaderNodeMath'); av.operation = 'ABSOLUTE'; L(sep.outputs['Y'], av.inputs[0])
    mid = N('ShaderNodeMath'); mid.operation = 'LESS_THAN'; mid.inputs[1].default_value = 0.05; L(av.outputs[0], mid.inputs[0])
    vv = N('ShaderNodeMath'); vv.operation = 'MULTIPLY_ADD'; vv.inputs[1].default_value = 0.35; L(av.outputs[0], vv.inputs[0]); L(sep.outputs['X'], vv.inputs[2])
    wv = N('ShaderNodeMath'); wv.operation = 'SINE'; m2 = N('ShaderNodeMath'); m2.operation = 'MULTIPLY'; m2.inputs[1].default_value = 260.0; L(vv.outputs[0], m2.inputs[0]); L(m2.outputs[0], wv.inputs[0])
    cr = N('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*_srgb2lin('#2f4a24'), 1); cr.color_ramp.elements[1].color = (*_srgb2lin('#4d6b34'), 1)
    oi = N('ShaderNodeObjectInfo'); nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; L(tc.outputs['Object'], nz.inputs['Vector'])
    f = N('ShaderNodeMath'); f.operation = 'MULTIPLY_ADD'; f.inputs[1].default_value = 0.6; L(nz.outputs['Fac'], f.inputs[0]); L(oi.outputs['Random'], f.inputs[2])
    f2 = N('ShaderNodeMath'); f2.operation = 'MULTIPLY'; f2.inputs[1].default_value = 0.7; L(f.outputs[0], f2.inputs[0]); L(f2.outputs[0], cr.inputs['Fac'])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; L(mid.outputs[0], mx.inputs[0]); L(cr.outputs['Color'], mx.inputs[6]); mx.inputs[7].default_value = (*_srgb2lin('#8a9a5a'), 1)
    L(mx.outputs[2], p.inputs['Base Color'])
    b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.25; b.inputs['Distance'].default_value = 0.0005; L(wv.outputs[0], b.inputs['Height']); L(b.outputs['Normal'], p.inputs['Normal'])
    p.inputs['Roughness'].default_value = 0.42; p.inputs['Specular IOR Level'].default_value = 0.45
    try:
        p.inputs['Subsurface Weight'].default_value = 0.0
        p.inputs['Transmission Weight'].default_value = 0.0
    except Exception: pass
    # thin-leaf translucency
    tr = N('ShaderNodeBsdfTranslucent'); L(mx.outputs[2], tr.inputs['Color']); ms = N('ShaderNodeMixShader'); ms.inputs[0].default_value = 0.18
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); L(p.outputs[0], ms.inputs[1]); L(tr.outputs[0], ms.inputs[2]); L(ms.outputs[0], out.inputs['Surface'])
    return m

def build_strelitzia(center, box, height=1.4, seed=5):
    """young bird of paradise (8 leaves) in a fluted terracotta pot; leaves are fitted inside the plan box (x0, y0, x1, y1) in world space"""
    import decor
    rng = np.random.default_rng(seed)
    pot = decor.make_planter(PFX + 'Plant (bird of paradise)', radius=0.17, height=0.36, style='concrete', color='#b5643c')
    soil = pot.get('soil_z', 0.33)
    leaf_m = _mat_leaf(); stem_m = bpy.data.materials.get(PFX + 'strelitzia stem') or _mat_copy([], PFX + 'strelitzia stem', fallback=('#5b6b3a', 0.5, 0.0))
    leaves = []; stems = []
    nleaf = 8
    for k in range(nleaf):
        az = (k / nleaf) * 2 * math.pi + rng.uniform(-0.25, 0.25)        # spiral-ish fan, later squeezed into the box
        lean = math.radians(rng.uniform(8, 24) + 6 * (k % 3)); plen = rng.uniform(0.42, 0.70); blen = rng.uniform(0.30, 0.40); bw = rng.uniform(0.11, 0.14)
        d = Vector((math.sin(lean) * math.cos(az), math.sin(lean) * math.sin(az), math.cos(lean)))
        base = Vector((0.02 * math.cos(az), 0.02 * math.sin(az), soil - 0.01)); top = base + d * plen
        _add_cyl(stems, 0.007, 0.010, plen, (base + top) / 2, segs=6, rot=d.to_track_quat('Z', 'Y').to_matrix())
        # blade: continues the petiole direction, flat face turned toward the outside, folded on the midrib, drooping slightly
        side = Vector((-math.sin(az), math.cos(az), 0)); nrm = d.cross(side).normalized()
        bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); nu, nv = 14, 6; G = []
        for i in range(nu + 1):
            u = i / nu; w = bw * (math.sin(math.pi * min(u * 1.05, 1.0)) ** 0.65 if u < 0.98 else 0.0) + 0.004; row = []
            droop = 0.10 * u * u * blen; tear = 0.0
            for j in range(nv + 1):
                v = -1 + 2 * j / nv
                fold = -0.025 * abs(v) * w / 0.12; wav = 0.004 * math.sin(9 * u + 3 * v + k)
                p = top + d * (u * blen) + side * (v * w / 2) + nrm * (fold - droop + wav)
                row.append(bm.verts.new(p))
            G.append(row)
        for i in range(nu):
            for j in range(nv):
                f = bm.faces.new((G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]))
                for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uvl].uv = (a / nu, -1 + 2 * b / nv)
        leaves.append(bm)
    lo = _mesh_obj(PFX + 'Plant (bird of paradise)_leaves', _merge_keep_uv(leaves), leaf_m, 70); so = _mesh_obj(PFX + 'Plant (bird of paradise)_stems', _merge(stems), stem_m, 60)
    # squeeze the foliage into the allowed plan box (keeps it off the sofa arm, the brick and the slider approach)
    x0, y0, x1, y1 = box; cx, cy = center
    V = np.concatenate([np.array([v.co for v in o.data.vertices]) for o in (lo, so)])
    sx = min(1.0, float(min(x1 - cx, cx - x0) / max(1e-6, np.abs(V[:, 0]).max())))
    sy = min(1.0, float(min(y1 - cy, cy - y0) / max(1e-6, np.abs(V[:, 1]).max())))
    for o in (lo, so):
        for v in o.data.vertices: v.co.x *= sx; v.co.y *= sy
    LOG['notes'].append(f'plant foliage fitted into its box: scale x {sx:.2f}, y {sy:.2f}')
    _parent(pot, lo, so)
    pot.location = (cx, cy, 0.0); return pot

def _merge_keep_uv(parts):
    out = bmesh.new()
    for b in parts:
        me = bpy.data.meshes.new('_tmp'); b.to_mesh(me); b.free(); out.from_mesh(me); bpy.data.meshes.remove(me)
    return out

# ------------------------------------------------------------------------------------------------ 5. gallery wall: antiqued mirror, one gilt frame, Indian miniature, frame depth
def _mat_mirror_glass():
    m = bpy.data.materials.get(PFX + 'antique mirror glass')
    if m: return m
    m = bpy.data.materials.new(PFX + 'antique mirror glass'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _principled(m)
    tc = N('ShaderNodeTexCoord')
    fox = N('ShaderNodeTexVoronoi'); fox.inputs['Scale'].default_value = 22.0; L(tc.outputs['Object'], fox.inputs['Vector'])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 9.0; nz.inputs['Detail'].default_value = 6.0; L(tc.outputs['Object'], nz.inputs['Vector'])
    spots = N('ShaderNodeMapRange'); spots.inputs['From Min'].default_value = 0.0; spots.inputs['From Max'].default_value = 0.12; spots.inputs['To Min'].default_value = 1.0; spots.inputs['To Max'].default_value = 0.0
    L(fox.outputs['Distance'], spots.inputs['Value'])
    cl = N('ShaderNodeMath'); cl.operation = 'MULTIPLY'; L(spots.outputs[0], cl.inputs[0]); g = N('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = 0.55; L(nz.outputs['Fac'], g.inputs[0]); L(g.outputs[0], cl.inputs[1])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; L(cl.outputs[0], mx.inputs[0]); mx.inputs[6].default_value = (*_srgb2lin('#ece3d2'), 1); mx.inputs[7].default_value = (*_srgb2lin('#7a6a52'), 1)
    L(mx.outputs[2], p.inputs['Base Color']); p.inputs['Metallic'].default_value = 1.0
    rr = N('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.06; rr.inputs['To Max'].default_value = 0.10; L(nz.outputs['Fac'], rr.inputs['Value'])
    ra = N('ShaderNodeMath'); ra.operation = 'MULTIPLY_ADD'; ra.inputs[1].default_value = 0.25; L(cl.outputs[0], ra.inputs[0]); L(rr.outputs[0], ra.inputs[2]); L(ra.outputs[0], p.inputs['Roughness'])
    return m

def _tinted_copy(src, new, mul_hex=None, img=None, mapping=None):
    """copy a material; optionally multiply its base colour, or swap its diffuse image (with an optional UV (scale, offset))"""
    m = bpy.data.materials.get(new)
    if m: return m
    s = bpy.data.materials.get(src)
    if s is None: return None
    m = s.copy(); m.name = new; nt = m.node_tree; p = _principled(m); N = nt.nodes.new; L = nt.links.new
    if img is not None:
        lk = p.inputs['Base Color'].links
        t = lk[0].from_node if lk and lk[0].from_node.type == 'TEX_IMAGE' else None
        if t is None: t = N('ShaderNodeTexImage'); L(t.outputs['Color'], p.inputs['Base Color'])
        t.image = img
        if mapping:
            uvn = N('ShaderNodeUVMap'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (*mapping[0], 1); mp.inputs['Location'].default_value = (*mapping[1], 0)
            L(uvn.outputs['UV'], mp.inputs['Vector']); L(mp.outputs['Vector'], t.inputs['Vector'])
    if mul_hex:
        mxn = N('ShaderNodeMix'); mxn.data_type = 'RGBA'; mxn.blend_type = 'MULTIPLY'; mxn.inputs[0].default_value = 1.0; mxn.inputs[7].default_value = (*_srgb2lin(mul_hex), 1)
        if p.inputs['Base Color'].links: L(p.inputs['Base Color'].links[0].from_socket, mxn.inputs[6])
        else: mxn.inputs[6].default_value = p.inputs['Base Color'].default_value
        L(mxn.outputs[2], p.inputs['Base Color'])
    return m

def fix_gallery():
    # mirror: antiqued glass on the glass faces, frame toned down to aged brass, tilted 4 deg forward so it reflects the room below eye level
    mr = _find('Living – gallery ornate_mirror_01', None)
    if mr is not None:
        g = _mat_mirror_glass(); fr = _tinted_copy('ornate_mirror_01', PFX + 'mirror frame aged brass', mul_hex='#8f7a5e')
        for c in _family(mr):
            if c.type != 'MESH': continue
            me = c.data; Mw = c.matrix_world; R3 = Mw.to_3x3()
            if fr: me.materials[0] = fr
            me.materials.append(g); gi = len(me.materials) - 1
            xs = [(Mw @ p.center).x for p in me.polygons if (R3 @ p.normal).normalized().x < -0.98]
            if not xs: continue
            # the glass is the largest flat sheet facing the room: the most common front x among room-facing faces (by area)
            area = {}
            for p in me.polygons:
                if (R3 @ p.normal).normalized().x < -0.98: k = round((Mw @ p.center).x, 3); area[k] = area.get(k, 0) + p.area
            kx = max(area, key=area.get); n = 0
            for p in me.polygons:
                if (R3 @ p.normal).normalized().x < -0.98 and abs((Mw @ p.center).x - kx) < 0.0006: p.material_index = gi; n += 1
            # the asset's custom split normals are wavy across the glass (blurred, warped reflection): make the glass loops exactly flat
            if me.has_custom_normals:
                try: cn = [Vector(c.vector) for c in me.corner_normals]
                except AttributeError: me.calc_normals_split(); cn = [Vector(l.normal) for l in me.loops]
                for p in me.polygons:
                    if p.material_index == gi:
                        for li in p.loop_indices: cn[li] = p.normal.copy()
                me.normals_split_custom_set([tuple(v) for v in cn])
            LOG['notes'].append(f'mirror glass faces re-surfaced: {n}')
        mn, mx = _hbounds(mr); piv = Vector((mx.x, (mn.y + mx.y) / 2, mn.z))
        T = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(-4), 4, 'Y') @ Matrix.Translation(-piv)
        mr.matrix_world = T @ mr.matrix_world; bpy.context.view_layer.update()
        LOG['moved'].append(dict(name=mr.name, why='antiqued glass (rough 0.06-0.10, smoky, foxing), frame toned to aged brass, top tilted 4 deg off the brick so it reflects the room, not the ceiling'))
    # main painting: Indian miniature in the one gilt frame; frame depth 50 mm, hung 7 mm off the brick
    f2 = _find('Living – gallery fancy_picture_frame_02', None)
    if f2 is not None:
        img = bpy.data.images.get('art_miniature_s4_a068_v1.png')
        cm = _tinted_copy('fancy_picture_frame_02_canvas', PFX + 'canvas Indian miniature', img=img, mapping=((1.4104, 0.958), (-0.2045, 0.0239))) if img else None
        mn0, mx0 = _hbounds(f2); depth0 = mx0.x - mn0.x
        for c in _family(f2):
            if c.type == 'MESH' and cm and 'canvas' in c.name: c.data.materials[0] = cm
        s = 0.05 / max(depth0, 1e-3)
        f2.scale.y *= s; bpy.context.view_layer.update(); mn, mx = _hbounds(f2); f2.location.x += (BRICK_X - 0.007) - mx.x; bpy.context.view_layer.update()
        LOG['moved'].append(dict(name=f2.name, why=f'canvas swapped to an Indian miniature (art_miniature_s4); frame depth {depth0:.3f} -> 0.050 m, 7 mm off the brick (removes the dark slab)'))
    # the two small gilt frames become dark teak so only one ornate gilt frame remains on the wall
    tf = _tinted_copy('fancy_picture_frame_01', PFX + 'picture frame dark teak', mul_hex='#5c3d26')
    for nm in ('Living – gallery fancy_picture_frame_01', 'Living – gallery fancy_picture_frame_01.001'):
        o = _find(nm, None)
        if o is None or tf is None: continue
        for c in _family(o):
            if c.type == 'MESH' and 'canvas' not in c.name: c.data.materials[0] = tf
        LOG['moved'].append(dict(name=o.name, why='frame finish gilt -> dark teak (one gilt frame per wall)'))

# ------------------------------------------------------------------------------------------------ 6. jute rug
def _mat_jute():
    m = bpy.data.materials.get(PFX + 'jute basketweave bordered')
    if m: return m
    m = bpy.data.materials.new(PFX + 'jute basketweave bordered'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _principled(m)
    tc = N('ShaderNodeTexCoord'); sep = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sep.inputs['Vector'])
    cell = 0.036                                                    # basket cell 36 mm holding 2 strands of 18 mm
    def fl(sock, k):
        a = N('ShaderNodeMath'); a.operation = 'MULTIPLY'; a.inputs[1].default_value = 1.0 / k; L(sock, a.inputs[0])
        b = N('ShaderNodeMath'); b.operation = 'FLOOR'; L(a.outputs[0], b.inputs[0]); return a.outputs[0], b.outputs[0]
    ax, fx = fl(sep.outputs['X'], cell); ay, fy = fl(sep.outputs['Y'], cell)
    par = N('ShaderNodeMath'); par.operation = 'ADD'; L(fx, par.inputs[0]); L(fy, par.inputs[1])
    md = N('ShaderNodeMath'); md.operation = 'MODULO'; md.inputs[1].default_value = 2.0; L(par.outputs[0], md.inputs[0])
    # strands: |sin| bands across the cell, running along X in even cells and along Y in odd cells
    sx_ = N('ShaderNodeMath'); sx_.operation = 'MULTIPLY'; sx_.inputs[1].default_value = 2 * math.pi; L(ay, sx_.inputs[0])
    sy_ = N('ShaderNodeMath'); sy_.operation = 'MULTIPLY'; sy_.inputs[1].default_value = 2 * math.pi; L(ax, sy_.inputs[0])
    s1 = N('ShaderNodeMath'); s1.operation = 'SINE'; L(sx_.outputs[0], s1.inputs[0]); s2 = N('ShaderNodeMath'); s2.operation = 'SINE'; L(sy_.outputs[0], s2.inputs[0])
    a1 = N('ShaderNodeMath'); a1.operation = 'ABSOLUTE'; L(s1.outputs[0], a1.inputs[0]); a2 = N('ShaderNodeMath'); a2.operation = 'ABSOLUTE'; L(s2.outputs[0], a2.inputs[0])
    sel = N('ShaderNodeMix'); sel.data_type = 'FLOAT'; L(md.outputs[0], sel.inputs[0]); L(a1.outputs[0], sel.inputs[2]); L(a2.outputs[0], sel.inputs[3])
    fib = N('ShaderNodeTexNoise'); fib.inputs['Scale'].default_value = 420.0; fib.inputs['Detail'].default_value = 3.0; L(tc.outputs['Object'], fib.inputs['Vector'])
    h = N('ShaderNodeMath'); h.operation = 'MULTIPLY_ADD'; h.inputs[1].default_value = 0.35; L(fib.outputs['Fac'], h.inputs[0]); L(sel.outputs[0], h.inputs[2])
    b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.8; b.inputs['Distance'].default_value = 0.003; L(h.outputs[0], b.inputs['Height']); L(b.outputs['Normal'], p.inputs['Normal'])
    var = N('ShaderNodeTexNoise'); var.inputs['Scale'].default_value = 3.5; var.inputs['Detail'].default_value = 3.0; L(tc.outputs['Object'], var.inputs['Vector'])
    cr = N('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*_srgb2lin('#7d6a4c'), 1); cr.color_ramp.elements[1].color = (*_srgb2lin('#b8a07a'), 1)
    mixf = N('ShaderNodeMath'); mixf.operation = 'MULTIPLY_ADD'; mixf.inputs[1].default_value = 0.55; L(h.outputs[0], mixf.inputs[0]); L(var.outputs['Fac'], mixf.inputs[2])
    f3 = N('ShaderNodeMath'); f3.operation = 'MULTIPLY'; f3.inputs[1].default_value = 0.75; L(mixf.outputs[0], f3.inputs[0]); L(f3.outputs[0], cr.inputs['Fac'])
    gen = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], gen.inputs['Vector'])
    def edge(sock, size):
        a = N('ShaderNodeMath'); a.operation = 'SUBTRACT'; a.inputs[0].default_value = 1.0; L(sock, a.inputs[1])
        b = N('ShaderNodeMath'); b.operation = 'MINIMUM'; L(sock, b.inputs[0]); L(a.outputs[0], b.inputs[1])
        c = N('ShaderNodeMath'); c.operation = 'MULTIPLY'; c.inputs[1].default_value = size; L(b.outputs[0], c.inputs[0]); return c.outputs[0]
    dmin = N('ShaderNodeMath'); dmin.operation = 'MINIMUM'; L(edge(gen.outputs['X'], 1.99), dmin.inputs[0]); L(edge(gen.outputs['Y'], 2.69), dmin.inputs[1])
    def band(lo, hi):
        g1 = N('ShaderNodeMath'); g1.operation = 'GREATER_THAN'; g1.inputs[1].default_value = lo; L(dmin.outputs[0], g1.inputs[0])
        g2 = N('ShaderNodeMath'); g2.operation = 'LESS_THAN'; g2.inputs[1].default_value = hi; L(dmin.outputs[0], g2.inputs[0])
        m_ = N('ShaderNodeMath'); m_.operation = 'MULTIPLY'; L(g1.outputs[0], m_.inputs[0]); L(g2.outputs[0], m_.inputs[1]); return m_.outputs[0]
    def tint(fac, hexc, base):
        mx_ = N('ShaderNodeMix'); mx_.data_type = 'RGBA'; mx_.blend_type = 'MULTIPLY'; L(fac, mx_.inputs[0]); L(base, mx_.inputs[6])
        mx_.inputs[7].default_value = tuple(min(1.0, 1.6 * v) for v in _srgb2lin(hexc)) + (1,); return mx_.outputs[2]
    c1 = tint(band(0.06, 0.13), '#a4462a', cr.outputs['Color']); c2 = tint(band(0.16, 0.19), '#0f6f74', c1); c3 = tint(band(0.22, 0.235), '#d6a31c', c2)
    L(c3, p.inputs['Base Color'])
    rr = N('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.85; rr.inputs['To Max'].default_value = 0.9; L(fib.outputs['Fac'], rr.inputs['Value']); L(rr.outputs[0], p.inputs['Roughness'])
    p.inputs['Specular IOR Level'].default_value = 0.3
    try: p.inputs['Sheen Weight'].default_value = 0.2
    except Exception: pass
    return m

# ------------------------------------------------------------------------------------------------ layout
LAYOUT = dict(
    sofa=(3.94, 1.98, -math.pi / 2, 1.9, 1.0),       # centre x, y, rotation (front faces -X / west), width, depth  -> x 3.44..4.44, y 1.03..2.93
    trunk=(2.78, 1.98, math.pi / 2),                 # long axis along y, hasp facing the sofa (east)        -> x 2.505..3.055, y 1.48..2.48
    lounge=(1.95, 1.15, math.radians(137)),          # front (-Y) turned to face the chest (north-east)
    plant=(4.13, 0.70),                              # bird of paradise beside the sofa's south end
    plant_box=(3.80, 0.47, 4.43, 0.94),              # its foliage stays inside this plan box: off the slider approach (y>=0.46), 9 cm off the sofa arm, off the brick
    side19=(1.31, 1.60),                             # teak side table + clay table lamp between the two chairs: the corner's one light
    pouf23=(2.80, 2.74),
    pouf24=(2.60, 0.78),                             # teal pouf beside the planter's chair, clear of the chest
    rug11=(2.84, 1.87),
    arm13=(1.904, 2.52, math.radians(-19)),          # cane armchair: north, turned toward the chest
    foyer_plant=(3.05, 4.17, 0.55),                  # Foyer plant: beside the green wall, south of the entrance door's swing, out of the living corridor
)

def _clear_previous():
    for o in [o for o in bpy.data.objects if o.name.startswith(PFX) and o.parent is None]: _delete_tree(o)

def apply(layout=None):
    lay = dict(LAYOUT, **(layout or {})); LOG.update(removed=[], moved=[], created=[], notes=[])
    _clear_previous()
    old = _find('Living – Sofa #12', 'sofa')
    if old is not None:
        mn, mx = _hbounds(old); LOG['notes'].append(f'old sofa {old.name} bounds {[round(v, 2) for v in mn]}..{[round(v, 2) for v in mx]}'); _remove(old, 'replaced by cream boucle sofa (client)')
    x, y, r, w, d = lay['sofa']; s = build_sofa((x, y), r, w, d); _created(s)
    t16 = _find('Living – Round table #16', None)
    if t16 is None:
        cands = [o for o in _roots() if 'round table' in o.name.lower() and _in_room(o) and any(sl.material and 'marble' in sl.material.name.lower() for c in _family(o) for sl in getattr(c, 'material_slots', []))]
        t16 = cands[0] if cands else None
    _remove(t16, 'replaced by antique carved teak sandook (audit #22)')
    x, y, r = lay['trunk']; tr = build_trunk((x, y), r); _created(tr)
    urli = _find('Living – Urli #17', None)
    if urli is not None: _move_xy(urli, x, y, 'onto the sandook top (its table was replaced)', z=0.42 + 0.0005)
    a14 = _find('Living – Armchair #14', 'armchair', mats=['leather'])
    _remove(a14, 'replaced by teak + cane lounge chair (audit #24, no leather)')
    x, y, r = lay['lounge']; lc = build_lounge((x, y), r); _created(lc)
    bpy.context.view_layer.update()
    # plant: the shared potted_plant_01 is replaced by a different species in a different pot
    pl = _find('Living – Plant #22', None)
    _remove(pl, 'duplicate of the potted_plant_01 used flat-wide; replaced by a bird of paradise in a ribbed terracotta pot (audit #20 position fix)')
    st = build_strelitzia(lay['plant'], lay['plant_box']); _created(st)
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
        _remove(l21, 'second cream-drum lamp crowding the chair corner (round-2 review); the table lamp is the corner light. Audit #29 (door jamb) resolved by removal')
        if L3 is not None: LOG['removed'].append(dict(name=L3.name, why='point light of the removed floor lamp')); bpy.data.objects.remove(L3, do_unlink=True)
    for nm, why in (('Living – Round table #15', 'small brass table no longer needed; the teal pouf takes its place by the lounge chair'),
                    ('Living – Round table #18', 'redundant low brass table next to the new coffee chest; it stood in the walkway along the slider')):
        _remove(_find(nm, None), why)
    rug = _find('Living – Rug #11', None)
    if rug is not None:
        _move_xy(rug, *lay['rug11'], 're-centred under the new seating group; basket-weave jute surface')
        jm = _mat_jute()
        for c in _family(rug):
            if c.type == 'MESH':
                for i, ms in enumerate(c.material_slots):
                    if ms.material and 'fringe' not in ms.material.name.lower(): c.material_slots[i].material = jm
    a13 = _find('Living – Armchair #13', None)
    if a13 is not None: _move_xy(a13, lay['arm13'][0], lay['arm13'][1], 'moved north and turned toward the chest: >= 25 cm from the lounge chair', rot=lay['arm13'][2])
    p23 = _find('Living – Pouf #23', None); p24 = _find('Living – Pouf #24', None)
    if p23 is not None: _move_xy(p23, *lay['pouf23'], 'at the chest\'s north end')
    if p24 is not None: _move_xy(p24, *lay['pouf24'], 'beside the lounge chair, clear of the chest and Armchair #13 (audit #41)')
    fp = _find('Foyer – Plant #9', None)
    if fp is not None:
        fx, fy, fs = lay['foyer_plant']; fp.scale = fp.scale * fs; bpy.context.view_layer.update()
        _move_xy(fp, fx, fy, f'out of the living corridor and the entrance-door swing (hinge y 5.27, radius 0.94); scaled x{fs}')
    fix_gallery()
    LOG['notes'] += [
        'COLOUR (client: colour and clash of colours): hero colours rust #a4462a, peacock teal #0f6f74, mustard #d6a31c on the warm base (cream sofa, brick, teak, brass). '
        'Rust: kantha cushion, rug outer border, lumbar print ink. Teal: jaal cushion, handloom throw, rug inner band, pouf #24. Mustard: lumbar cushion, throw stripes, rug pin-stripe, pouf #23. '
        'Walls, ceiling and floor are left calm; the miniature brings rani pink and leaf green.',
        'PRINTS: the sofa stays solid cream (the v8_cane statement chairs carry the hero print). Printed accents only on cushions and the throw: hand-block buti and jaal, kantha running stitch, handloom stripe; '
        'UV-mapped at real scale (buti sprig and jaal diamond about 6-8 cm, kantha rows 2.5 cm apart). Cushions are small accents grouped on one sofa, so there are no two large prints in one sightline.',
        'COORDINATION v8_feature_light (applied after this package): the floor lamp is removed; the only lamp left in the chair corner is the small table lamp #20. '
        'This package adds no pendant, sconce or art and nothing taller than 1.5 m in the living corners (the bird of paradise is 1.27 m); the ceiling above the corners is untouched.',
        'COORDINATION v8_cane (applied after this package): this package adds no other cane, rattan or woven pieces. The lounge chair \'v8_living Lounge chair (teak + cane)\' '
        'keeps its round-2 position and footprint (centre 1.95, 1.15; rot 137 deg) so v8_cane can swap it; it is not re-styled here.',
    ]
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
