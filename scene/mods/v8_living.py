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
LOG = dict(removed=[], moved=[], created=[], notes=[], gallery_bboxes={})

# ------------------------------------------------------------------------------------------------ helpers
def _srgb2lin(h):
    h = h.lstrip('#'); v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v)

def _family(o): return [o] + list(o.children_recursive)

def _hbounds(o):
    mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3); hit = False
    for c in _family(o):
        if c.type != 'MESH' or c.hide_render: continue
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
    yy, xx = np.mgrid[0:N_, 0:N_].astype(np.float32) / N_; mask = np.zeros((N_, N_), np.float32); rng = np.random.default_rng({'buti': 7, 'jaal': 11, 'kantha': 23, 'sprig': 29}.get(variant, 13))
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
    elif variant == 'kantha':      # hand running stitch: 8 wavy rows, dashes of uneven length and spacing
        for r in range(8):
            yc = (r + 0.5) / 8 + rng.uniform(-0.01, 0.01) + 0.010 * np.sin(2 * np.pi * (xx * 2 + r * 0.3)) + 0.004 * np.sin(2 * np.pi * (xx * 7 + r))
            ph = rng.uniform(0, 1); jit = 0.5 + 0.22 * np.sin(2 * np.pi * (xx * 5 + ph)) + 0.10 * np.sin(2 * np.pi * (xx * 13 + 2 * ph))
            pos = xx * 30 + ph + 0.15 * np.sin(2 * np.pi * xx * 3 + r); kd = np.floor(pos).astype(int) % 32
            ln = rng.uniform(0.38, 0.72, 32).astype(np.float32)                   # r8: every dash its own length (+-30 %), not a printed rhythm
            on = (pos % 1.0) < (0.6 * ln[kd] + 0.4 * jit * ln[kd] / 0.55)
            mask = np.maximum(mask, ((np.abs(yy - yc) < 0.008) & on).astype(np.float32))
    elif variant == 'sprig':       # bagru buti: small sprig (stem + two leaves + bud) in a half-drop, dots between
        for cx, cy in ((0.25, 0.25), (0.75, 0.75)):
            dx, dy = wr(xx, cx), wr(yy, cy)
            mask = np.maximum(mask, ((np.abs(dx + 0.15 * dy) < 0.012) & (dy > -0.12) & (dy < 0.10)).astype(np.float32))
            for s_ in (-1, 1):
                lx, ly = dx - s_ * 0.05, dy + 0.01; mask = np.maximum(mask, (((lx / 0.045) ** 2 + (ly / 0.022) ** 2) < 1).astype(np.float32))
            mask = np.maximum(mask, (np.hypot(dx - 0.02, dy - 0.12) < 0.03).astype(np.float32))
        for cx, cy in ((0.75, 0.25), (0.25, 0.75)): mask = np.maximum(mask, (np.hypot(wr(xx, cx), wr(yy, cy)) < 0.018).astype(np.float32))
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

def _mat_print(name, ground_hex, ink_hex, variant, repeat=0.085, kind='cotton', ink2_hex=None, variant2=None, stitch_bump=0.0, crackle=0.0):
    """hand block-printed cotton: ground + motif in ink with uneven ink density, a slightly misregistered second impression
    (ink2 / variant2, offset ~1.5 mm), fine weave bump; stitch_bump > 0 raises the motif (kantha running stitch)"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _principled(m)
    tc = N('ShaderNodeTexCoord')
    def layer(var, off, rep):
        mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / rep, 1 / rep, 1); mp.inputs['Location'].default_value = (off[0], off[1], 0); L(tc.outputs['UV'], mp.inputs['Vector'])
        t = N('ShaderNodeTexImage'); t.image = _motif_image(PFX + 'motif ' + var, var); t.interpolation = 'Cubic'; L(mp.outputs['Vector'], t.inputs['Vector']); return t.outputs['Color']
    # ink density: blotchy hand pressure (0.65..1)
    ib = N('ShaderNodeTexNoise'); ib.inputs['Scale'].default_value = 1.0 / (repeat * 0.6); ib.inputs['Detail'].default_value = 4.0; L(tc.outputs['UV'], ib.inputs['Vector'])
    dn = N('ShaderNodeMapRange'); dn.inputs['To Min'].default_value = 0.62; dn.inputs['To Max'].default_value = 1.0; L(ib.outputs['Fac'], dn.inputs['Value'])
    a = N('ShaderNodeMath'); a.operation = 'MULTIPLY'; L(layer(variant, (0, 0), repeat), a.inputs[0]); L(dn.outputs[0], a.inputs[1])
    col = N('ShaderNodeMix'); col.data_type = 'RGBA'; L(a.outputs[0], col.inputs[0]); col.inputs[6].default_value = (*_srgb2lin(ground_hex), 1); col.inputs[7].default_value = (*_srgb2lin(ink_hex), 1)
    out = col.outputs[2]
    if ink2_hex:
        b2 = N('ShaderNodeMath'); b2.operation = 'MULTIPLY'; L(layer(variant2 or variant, (0.012, 0.009) if variant2 is None else (0.5, 0.5), repeat), b2.inputs[0]); L(dn.outputs[0], b2.inputs[1])
        c2 = N('ShaderNodeMix'); c2.data_type = 'RGBA'; L(b2.outputs[0], c2.inputs[0]); L(out, c2.inputs[6]); c2.inputs[7].default_value = (*_srgb2lin(ink2_hex), 1); out = c2.outputs[2]
    if crackle > 0:                                                             # dabu mud-resist crackle: fine pale veins through the dyed ground
        vo = N('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 1.0 / 0.018; L(tc.outputs['UV'], vo.inputs['Vector'])
        dn2 = N('ShaderNodeTexNoise'); dn2.inputs['Scale'].default_value = 40.0; L(tc.outputs['UV'], dn2.inputs['Vector'])
        vin = N('ShaderNodeMapRange'); vin.inputs['From Min'].default_value = 0.0; vin.inputs['From Max'].default_value = 0.05; vin.inputs['To Min'].default_value = crackle; vin.inputs['To Max'].default_value = 0.0; L(vo.outputs['Distance'], vin.inputs['Value'])
        cm = N('ShaderNodeMath'); cm.operation = 'MULTIPLY'; L(vin.outputs[0], cm.inputs[0]); L(dn2.outputs['Fac'], cm.inputs[1])
        cx_ = N('ShaderNodeMix'); cx_.data_type = 'RGBA'; L(cm.outputs[0], cx_.inputs[0]); L(out, cx_.inputs[6]); cx_.inputs[7].default_value = tuple(min(1.0, 1.9 * v + 0.05) for v in _srgb2lin(ground_hex)) + (1,); out = cx_.outputs[2]
    w = N('ShaderNodeTexNoise'); w.inputs['Scale'].default_value = 900.0; w.inputs['Detail'].default_value = 1.0; L(tc.outputs['UV'], w.inputs['Vector'])
    dd = N('ShaderNodeTexNoise'); dd.inputs['Scale'].default_value = 1.0 / (repeat * 1.5); dd.inputs['Detail'].default_value = 3.0; L(tc.outputs['UV'], dd.inputs['Vector'])
    mr = N('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.9; mr.inputs['To Max'].default_value = 1.05; L(w.outputs['Fac'], mr.inputs['Value'])
    md = N('ShaderNodeMapRange'); md.inputs['To Min'].default_value = 0.92; md.inputs['To Max'].default_value = 1.08; L(dd.outputs['Fac'], md.inputs['Value'])
    mm_ = N('ShaderNodeMath'); mm_.operation = 'MULTIPLY'; L(mr.outputs[0], mm_.inputs[0]); L(md.outputs[0], mm_.inputs[1])
    vm = N('ShaderNodeVectorMath'); vm.operation = 'SCALE'; L(out, vm.inputs[0]); L(mm_.outputs[0], vm.inputs['Scale']); L(vm.outputs['Vector'], p.inputs['Base Color'])
    h = w.outputs['Fac']; dist = 0.001
    p.inputs['Roughness'].default_value = 0.9
    if stitch_bump > 0:                                                         # raised thread (1.5 mm) with sheen, quilting pucker between the rows
        sp = N('ShaderNodeSeparateXYZ'); L(tc.outputs['UV'], sp.inputs['Vector'])
        rw = N('ShaderNodeMath'); rw.operation = 'MULTIPLY'; rw.inputs[1].default_value = 2 * math.pi * 8 / repeat; L(sp.outputs['Y'], rw.inputs[0])
        sn = N('ShaderNodeMath'); sn.operation = 'COSINE'; L(rw.outputs[0], sn.inputs[0])
        pk = N('ShaderNodeMath'); pk.operation = 'MULTIPLY'; pk.inputs[1].default_value = 0.6; L(sn.outputs[0], pk.inputs[0])
        hs = N('ShaderNodeMath'); hs.operation = 'MULTIPLY_ADD'; hs.inputs[1].default_value = stitch_bump; L(a.outputs[0], hs.inputs[0]); L(pk.outputs[0], hs.inputs[2])
        h2 = N('ShaderNodeMath'); h2.operation = 'ADD'; L(hs.outputs[0], h2.inputs[0]); L(w.outputs['Fac'], h2.inputs[1]); h = h2.outputs[0]; dist = 0.0015
        rg = N('ShaderNodeMapRange'); rg.inputs['To Min'].default_value = 0.9; rg.inputs['To Max'].default_value = 0.35; L(a.outputs[0], rg.inputs['Value']); L(rg.outputs[0], p.inputs['Roughness'])
    b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.6; b.inputs['Distance'].default_value = dist; L(h, b.inputs['Height']); L(b.outputs['Normal'], p.inputs['Normal'])
    p.inputs['Sheen Weight'].default_value = 0.3; p.inputs['Sheen Roughness'].default_value = 0.5; p.inputs['Specular IOR Level'].default_value = 0.3
    return m

def _mat_teak_antique():
    """old teak v3 (r8), one node tree for the whole sandook (body, carving and lid boards): albedo #7a4a2a, open-pore grain with ray fleck,
    per-board hue/value offset +-4 % (mesh attribute v8_board), dark wax grime in joints/carving (AO), rubbed edges (pointiness), roughness 0.5-0.65 from the wear mask"""
    m = bpy.data.materials.get(PFX + 'teak antique v3')
    if m: return m
    m = bpy.data.materials.new(PFX + 'teak antique v3'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _principled(m)
    def mr(sock, a, b, c, d):
        n = N('ShaderNodeMapRange'); n.inputs['From Min'].default_value = a; n.inputs['From Max'].default_value = b; n.inputs['To Min'].default_value = c; n.inputs['To Max'].default_value = d; L(sock, n.inputs['Value']); return n.outputs[0]
    def mul(x, y):
        n = N('ShaderNodeMath'); n.operation = 'MULTIPLY'; L(x, n.inputs[0]); L(y, n.inputs[1]); return n.outputs[0]
    tc = N('ShaderNodeTexCoord'); ob = tc.outputs['Object']
    def tex(kind, scale, sc_vec=None, detail=4.0, rough=0.5):
        src = ob
        if sc_vec:
            mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = sc_vec; L(ob, mp.inputs['Vector']); src = mp.outputs['Vector']
        if kind == 'noise':
            n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough
        else:
            n = N('ShaderNodeTexVoronoi'); n.inputs['Scale'].default_value = scale
        L(src, n.inputs['Vector']); return n
    at = N('ShaderNodeAttribute'); at.attribute_name = 'v8_board'
    # grain: growth rings as cylinders along X (boards run along the chest length) so faces show long flat-sawn lines and cathedral figure,
    # each board cut from a different part of the log (v8_board offsets the ring centre)
    off = N('ShaderNodeCombineXYZ'); L(mr(at.outputs['Fac'], 0.0, 1.0, 0.0, 0.9), off.inputs['Y']); L(mr(at.outputs['Fac'], 0.0, 1.0, 0.35, -0.25), off.inputs['Z'])
    va = N('ShaderNodeVectorMath'); va.operation = 'ADD'; L(ob, va.inputs[0]); L(off.outputs[0], va.inputs[1])
    mp_ = N('ShaderNodeMapping'); mp_.inputs['Scale'].default_value = (0.12, 1.0, 1.0); mp_.inputs['Location'].default_value = (0.0, 0.31, 0.17); L(va.outputs[0], mp_.inputs['Vector'])
    ring = N('ShaderNodeTexWave'); ring.wave_type = 'RINGS'; ring.rings_direction = 'SPHERICAL'; ring.wave_profile = 'SAW'
    ring.inputs['Scale'].default_value = 18.0; ring.inputs['Distortion'].default_value = 9.0; ring.inputs['Detail'].default_value = 3.0; ring.inputs['Detail Scale'].default_value = 0.7; L(mp_.outputs['Vector'], ring.inputs['Vector'])
    g = mr(ring.outputs['Fac'], 0.0, 1.0, 1.09, 0.79)
    # open pores: fine dark dashes along the grain
    pore = tex('noise', 1.0, (60.0, 1400.0, 1400.0), 2.0, 0.5)
    pr = mr(pore.outputs['Fac'], 0.58, 0.68, 1.0, 0.78)
    # ray fleck: small lighter lens-shaped flecks across the grain
    fl = tex('voronoi', 1.0, (90.0, 260.0, 260.0))
    fk = mr(fl.outputs['Distance'], 0.0, 0.18, 1.12, 1.0)
    mott = tex('noise', 5.0, None, 3.0, 0.5); mo = mr(mott.outputs['Fac'], 0.3, 0.7, 0.93, 1.05)
    f = g
    for s in (pr, fk, mo): f = mul(f, s)
    base = N('ShaderNodeVectorMath'); base.operation = 'SCALE'; base.inputs[0].default_value = _srgb2lin('#7a4a2a'); L(f, base.inputs['Scale'])   # true albedo (STYLE: never pre-compensated; the per-view WB ladder handles the hue)
    # per-board +-4 % hue / value
    hsv = N('ShaderNodeHueSaturation'); L(base.outputs['Vector'], hsv.inputs['Color'])
    L(mr(at.outputs['Fac'], 0.0, 1.0, 0.488, 0.512), hsv.inputs['Hue']); L(mr(at.outputs['Fac'], 0.0, 1.0, 0.96, 1.04), hsv.inputs['Value'])
    hsv.inputs['Saturation'].default_value = 1.0
    # dark wax grime in joints, carving and around the fittings
    ao = N('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.018; ao.samples = 8
    gr = mr(ao.outputs['AO'], 0.35, 0.95, 1.0, 0.0)
    wax = N('ShaderNodeMix'); wax.data_type = 'RGBA'; wax.blend_type = 'MIX'; L(gr, wax.inputs['Factor']); L(hsv.outputs['Color'], wax.inputs[6]); wax.inputs[7].default_value = (*_srgb2lin('#2a1e14'), 1)   # STYLE 5db0a49: neutral grime
    # rubbed edges: a touch lighter and smoother
    gm_ = N('ShaderNodeNewGeometry'); ed = mr(gm_.outputs['Pointiness'], 0.52, 0.62, 0.0, 1.0)
    rub = N('ShaderNodeMix'); rub.data_type = 'RGBA'; rub.blend_type = 'MULTIPLY'; L(mul(ed, mr(mott.outputs['Fac'], 0.3, 0.7, 0.3, 0.8)), rub.inputs['Factor']); L(wax.outputs[2], rub.inputs[6]); rub.inputs[7].default_value = (1.18, 1.14, 1.08, 1)
    L(rub.outputs[2], p.inputs['Base Color'])
    # roughness 0.5-0.65 from the wear mask (worn edges satin 0.5, waxy grime 0.65)
    w = N('ShaderNodeMath'); w.operation = 'SUBTRACT'; L(gr, w.inputs[0]); L(ed, w.inputs[1])
    L(mr(w.outputs[0], -1.0, 1.0, 0.50, 0.65), p.inputs['Roughness'])
    bh = N('ShaderNodeMath'); bh.operation = 'ADD'; L(mr(ring.outputs['Fac'], 0.0, 1.0, 0.0, 0.3), bh.inputs[0]); L(mr(pore.outputs['Fac'], 0.58, 0.68, 0.0, -0.6), bh.inputs[1])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.25; bp.inputs['Distance'].default_value = 0.0006; L(bh.outputs[0], bp.inputs['Height']); L(bp.outputs['Normal'], p.inputs['Normal'])
    p.inputs['Specular IOR Level'].default_value = 0.35
    try: p.inputs['Coat Weight'].default_value = 0.0
    except Exception: pass
    return m

def _mat_iron():
    """aged hand-forged iron for the sandook straps and corner plates: near-black #3a3530 with brown rust bloom in the recesses, metallic 0.8, roughness 0.5-0.7"""
    m = bpy.data.materials.get(PFX + 'aged iron')
    if m: return m
    m = bpy.data.materials.new(PFX + 'aged iron'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _principled(m)
    tc = N('ShaderNodeTexCoord'); nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 90.0; nz.inputs['Detail'].default_value = 8.0; L(tc.outputs['Object'], nz.inputs['Vector'])
    ao = N('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.008; ao.samples = 8
    mx = N('ShaderNodeMath'); mx.operation = 'MULTIPLY'; L(nz.outputs['Fac'], mx.inputs[0]); L(ao.outputs['AO'], mx.inputs[1])
    cr = N('ShaderNodeValToRGB'); L(mx.outputs[0], cr.inputs['Fac'])
    cr.color_ramp.elements[0].position = 0.25; cr.color_ramp.elements[0].color = (*_srgb2lin('#4a2e1c'), 1)
    cr.color_ramp.elements[1].position = 0.6; cr.color_ramp.elements[1].color = (*_srgb2lin('#45403a'), 1)
    L(cr.outputs['Color'], p.inputs['Base Color'])
    mt = N('ShaderNodeMapRange'); mt.inputs['From Min'].default_value = 0.25; mt.inputs['From Max'].default_value = 0.6; mt.inputs['To Min'].default_value = 0.2; mt.inputs['To Max'].default_value = 0.85; L(mx.outputs[0], mt.inputs['Value']); L(mt.outputs[0], p.inputs['Metallic'])
    rr = N('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.72; rr.inputs['To Max'].default_value = 0.48; L(mx.outputs[0], rr.inputs['Value']); L(rr.outputs[0], p.inputs['Roughness'])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35; bp.inputs['Distance'].default_value = 0.0005; L(nz.outputs['Fac'], bp.inputs['Height']); L(bp.outputs['Normal'], p.inputs['Normal'])
    return m

def _mat_brass():
    """antique brass, not mirror gold: shared 'Antique brass' if another package created it, else ours: oxidised in recesses (AO), rubbed brighter on high points"""
    m = bpy.data.materials.get('Antique brass') or bpy.data.materials.get(PFX + 'antique brass')
    if m: return m
    m = bpy.data.materials.new(PFX + 'antique brass'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _principled(m)
    tc = N('ShaderNodeTexCoord'); nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 60.0; nz.inputs['Detail'].default_value = 6.0; L(tc.outputs['Object'], nz.inputs['Vector'])
    ao = N('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.01; ao.samples = 8
    mix = N('ShaderNodeMath'); mix.operation = 'MULTIPLY'; L(nz.outputs['Fac'], mix.inputs[0]); L(ao.outputs['AO'], mix.inputs[1])
    cr = N('ShaderNodeValToRGB'); L(mix.outputs[0], cr.inputs['Fac'])
    cr.color_ramp.elements[0].position = 0.2; cr.color_ramp.elements[0].color = (*_srgb2lin('#3e3020'), 1)
    cr.color_ramp.elements[1].position = 0.75; cr.color_ramp.elements[1].color = (*_srgb2lin('#9c7a42'), 1)
    L(cr.outputs['Color'], p.inputs['Base Color']); p.inputs['Metallic'].default_value = 0.9
    rr = N('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.62; rr.inputs['To Max'].default_value = 0.35; L(mix.outputs[0], rr.inputs['Value']); L(rr.outputs[0], p.inputs['Roughness'])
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

def _simulate_throw(name, colliders, x0, x1, yc, width, z, mat, frames=100, yaw=0.0):
    """cloth-simulated woven throw (folded in thirds, ~5 mm): a strip x0..x1 along X, `width` along Y, turned `yaw` in plan, dropped from z onto the colliders.
    Soft bending so it folds over the arm crown, high friction so it stays; a little initial ripple seeds natural folds. V runs along the drape (stripes across)."""
    nx, ny = 64, 30; cx = (x0 + x1) / 2
    bm = bmesh.new(); grid = []; R = Matrix.Rotation(yaw, 3, 'Z'); rng = np.random.default_rng(17)
    ph = rng.uniform(0, 6.28, 3)
    for i in range(nx + 1):
        row = []
        for j in range(ny + 1):
            u = i / nx; v = j / ny
            p = Vector((x0 + (x1 - x0) * u - cx, -width / 2 + width * v, 0.0))
            p.z = 0.012 * math.sin(6.0 * u + ph[0]) * math.sin(3.0 * v + ph[1]) + 0.006 * math.sin(13 * u + 5 * v + ph[2])
            row.append(bm.verts.new(R @ p + Vector((cx, yc, z))))
        grid.append(row)
    for i in range(nx):
        for j in range(ny): bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    uv = bm.loops.layers.uv.new('UVMap'); idx = {grid[i][j]: (i, j) for i in range(nx + 1) for j in range(ny + 1)}
    for f in bm.faces:
        for l in f.loops: i, j = idx[l.vert]; l[uv].uv = (width * j / ny, (x1 - x0) * i / nx)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat)
    for f in me.polygons: f.use_smooth = True
    # temporary floor so nothing can fall away if it slips off the arm
    fme = bpy.data.meshes.new('_v8_floor'); fme.from_pydata([(-5, -5, 0.0), (5, -5, 0.0), (5, 5, 0.0), (-5, 5, 0.0)], [], [(0, 1, 2, 3)])
    flo = bpy.data.objects.new('_v8_floor', fme); bpy.context.scene.collection.objects.link(flo); flo.matrix_world = colliders[0].parent.matrix_world if colliders and colliders[0].parent else Matrix.Identity(4)
    colliders = list(colliders) + [flo]
    cols = []
    for c in colliders:
        c.modifiers.new('v8_collision', 'COLLISION'); c.collision.thickness_outer = 0.004; c.collision.cloth_friction = 40.0; c.collision.damping = 0.6; cols.append(c)
    cl = o.modifiers.new('cloth', 'CLOTH'); s = cl.settings
    s.quality = 12; s.mass = 0.4; s.air_damping = 3.0; s.bending_stiffness = 0.15
    cl.collision_settings.distance_min = 0.004; cl.collision_settings.friction = 40.0; cl.collision_settings.use_self_collision = False
    cl.point_cache.frame_start = 1; cl.point_cache.frame_end = frames
    sc = bpy.context.scene; f0 = sc.frame_current
    for f in range(1, frames + 1): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); nm = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); sc.frame_set(f0)
    o.modifiers.clear(); old = o.data; o.data = nm; nm.name = name; bpy.data.meshes.remove(old)
    for c in cols:
        for m in [m for m in c.modifiers if m.name == 'v8_collision']: c.modifiers.remove(m)
    bpy.data.objects.remove(flo, do_unlink=True); bpy.data.meshes.remove(fme)
    bm = bmesh.new(); bm.from_mesh(o.data)
    for _ in range(2):                                                          # pull any stray simulated vertex back to its neighbours
        for v in bm.verts:
            nb = [e.other_vert(v).co for e in v.link_edges]
            if nb:
                avg = sum(nb, Vector()) / len(nb)
                if (v.co - avg).length > 0.04: v.co = avg
    bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=1, use_grid_fill=True, smooth=1.0)
    def _declip(th):
        for _ in range(3):
            for v in bm.verts:
                nb = [e.other_vert(v).co for e in v.link_edges]
                if nb:
                    avg = sum(nb, Vector()) / len(nb)
                    if (v.co - avg).length > th: v.co = avg
    _declip(0.03)
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.005); _declip(0.03); bm.to_mesh(o.data); bm.free()
    for f in o.data.polygons: f.use_smooth = True
    return o

def _build_throw_folded(name, colliders, cushions, mat, fr_mat, e=0.007):
    """hand-modelled folded throw (r8): a folded rectangle laid along the +X arm top, the front end rolling over the arm front with the fringe hanging off it,
    and one inner corner falling down the arm's inner face onto the seat in the gap beside the kantha cushion. Profile is measured from the sofa
    (ray casts) so it sits e above the upholstery everywhere; 2.5 mm solidify + subdivision 2 as modifiers; nothing touches a cushion."""
    bvh = _bvh_local(colliders); D = Vector((0, 0, -1))
    def rc(o, d):
        h = bvh.ray_cast(Vector(o), Vector(d)); return h[0]
    ym = -0.20
    x_in = rc((0.0, ym, 0.50), (1, 0, 0)).x; x_out = rc((4.0, ym, 0.50), (-1, 0, 0)).x
    xs = list(np.linspace(x_out - 0.004, x_in + 0.004, 14))
    tops = [(x, rc((x, ym, 2.0), D).z) for x in xs]
    z_seat = rc((x_in - 0.06, ym, 2.0), D).z
    xc = (x_in + x_out) / 2; zt = max(z for _, z in tops)
    y_f = None
    for y in np.linspace(-0.30, -0.60, 61):                                   # front edge of the arm top: where the crown drops 15 mm
        h = rc((xc, y, 2.0), D)
        if h is None or h.z < zt - 0.015: y_f = float(y); break
    y_f = y_f if y_f is not None else -0.45
    y_face = min(rc((xc, -3.0, z), (0, 1, 0)).y for z in (0.25, 0.35, 0.45))
    # cross profile (XZ): outer face 6 cm down -> crown -> inner face -> seat
    P = [(x_out + e, tops[0][1] - 0.07), (x_out + e, tops[0][1] - 0.012)] + [(x, z + e) for x, z in tops] + \
        [(x_in - e, tops[-1][1] - 0.02), (x_in - e, z_seat + 0.03), (x_in - 0.03, z_seat + e), (x_in - 0.40, z_seat + e)]
    for _ in range(3):                                                         # Chaikin: round every corner
        Q = [P[0]]
        for a, b in zip(P[:-1], P[1:]): Q += [(0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]), (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1])]
        Q.append(P[-1]); P = Q
    P = np.array(P); seg = np.linalg.norm(np.diff(P, axis=0), axis=1); S = np.concatenate([[0], np.cumsum(seg)])
    def prof(s):
        s = min(max(s, 0.0), S[-1]); return float(np.interp(s, S, P[:, 0])), float(np.interp(s, S, P[:, 1]))
    s_in0 = S[min(len(S) - 1, (len(tops) + 2) * 8)] + 0.05   # base inner reach: 5 cm down the inner face
    s_out = 0.01
    y_b = 0.22; r = 0.035; hang = 0.30
    L_top = y_b - y_f; L_arc = r * math.pi / 2; L_tot = L_top + L_arc + hang
    nu, nv = 36, 140; yc = -0.27; half = 0.16
    flat_x = lambda u: x_out + 0.03 - u * (x_out - x_in + 0.10)                # hanging front: the sheet unfolds flat in front of the arm
    V = []; UV = []
    rng = np.random.default_rng(23); ph = rng.uniform(0, 6.28, 4)
    for j in range(nv + 1):
        t = L_tot * j / nv
        if t <= L_top: y_on = y_b - t
        else: y_on = y_f
        extra = 0.0
        if t <= L_top:
            extra = 0.26 * max(0.0, 1.0 - abs(y_on - yc) / half) ** 1.2
        s_end = s_in0 + extra
        for i in range(nu + 1):
            u = i / nu; s = s_out + (s_end - s_out) * u
            x, z = prof(s)
            w = 0.004 * math.sin(9.0 * t + ph[0] + 2.0 * u) + 0.003 * math.sin(23.0 * t + 4.0 * u + ph[1])   # soft hand-laid ripples
            if t <= L_top:
                y = y_on; z += max(0.0, w)
            else:
                ta = t - L_top; ph_ = min(ta / L_arc, 1.0) * math.pi / 2; b = ph_ / (math.pi / 2)
                xb = x + (flat_x(u) - x) * b; zb = z + (zt + e - z) * b
                if ta <= L_arc: y = y_f - r * math.sin(ph_); zz = zb - r * (1 - math.cos(ph_))
                else:
                    d = ta - L_arc; y = min(y_f - r, y_face - e - 0.004) - 0.01 * (d / hang) ; zz = zb - r - d
                    y += 0.006 * math.sin(14.0 * u + ph[2]) * min(1.0, d / 0.08)  # vertical drape folds
                x, z = xb, zz
            V.append((x, y, z)); UV.append((0.42 * u, t))
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in V]
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i; bm.faces.new((vs[a], vs[a + 1], vs[a + nu + 2], vs[a + nu + 1]))
    uvl = bm.loops.layers.uv.new('UVMap'); bm.verts.index_update()
    for f in bm.faces:
        for l in f.loops: l[uvl].uv = UV[l.vert.index]
    bm.normal_update()
    # clearance pass: push any vertex that is inside or within 4 mm of the sofa back out along the surface normal
    npush = 0
    for v in bm.verts:
        loc, nrm, _, dist = bvh.find_nearest(v.co)
        if loc is None: continue
        inside = (v.co - loc).dot(nrm) < 0
        if inside or dist < 0.004: v.co = loc + nrm * 0.005; npush += 1
    cb = _bvh_local(cushions) if cushions else None; dmin = 9.0
    if cb:
        for v in bm.verts:
            h = cb.find_nearest(v.co)
            if h[0] is not None: dmin = min(dmin, h[3])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat)
    for f in me.polygons: f.use_smooth = True
    so = o.modifiers.new('solidify', 'SOLIDIFY'); so.thickness = 0.0025; so.offset = 1.0; so.use_even_offset = True
    sd = o.modifiers.new('subd', 'SUBSURF'); sd.levels = 2; sd.render_levels = 2
    # fringe: twisted tassels hanging straight off the front end
    parts = []; xs_f = [V[nv * (nu + 1) + i] for i in range(0, nu + 1, 2)]
    for k, p in enumerate(xs_f):
        ln = 0.045 + 0.008 * math.sin(k * 1.7)
        _add_cyl(parts, 0.0022, 0.0014, ln, (p[0], p[1], p[2] - ln / 2 - 0.002), segs=6)
    fo = _mesh_obj(name + '_fringe', _merge(parts), fr_mat, 60) if parts else None
    LOG['notes'].append(f'throw (r8): hand-modelled folded throw on the +X arm; arm inner/outer x {x_in:.3f}/{x_out:.3f}, crown z {zt:.3f}, front edge y {y_f:.3f}, '
                        f'front face y {y_face:.3f}, seat z {z_seat:.3f}; corner flap peak {0.26:.2f} m past the inner face at y {yc}; fringe hangs {hang:.2f} m below the arm front; {npush} verts nudged for clearance; nearest cushion {dmin*1000:.0f} mm')
    return o, fo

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

def build_sofa(center, rotz, width=2.35, depth=1.0, arm_k=0.74):
    """deep cream boucle sofa: builder sofa (2 seats under 2 backs), arms slimmed to ~19 cm with a tighter roll, closed upholstered base,
    teak plinth recessed 20 mm inside the upholstered bottom outline, cloth-simmed throw over the +X arm, three plump printed cushions"""
    import seating
    cream = _mat_boucle(PFX + 'boucle cream e9e1d3', '#e9e1d3')
    root = seating.make_sofa(PFX + 'Sofa', width=width, depth=depth, style='boucle', color='#e9e1d3', seats=2, scatter=None, throw_color=None)
    W, D = width, depth; aw, foot, deck, seat_t, bt, ah = 0.27, 0.055, 0.265, 0.17, 0.17, 0.62; IW = W - 2 * aw
    dz = 0.015
    for c in list(root.children):
        if c.name.endswith('_feet'): bpy.data.objects.remove(c, do_unlink=True); continue
        if c.type == 'MESH': c.data.materials.clear(); c.data.materials.append(cream); c.location.z += dz
    up = next(c for c in root.children if c.name.endswith('_upholstery'))
    xin = IW / 2 + 0.006                                                        # inner face of each arm
    deck_isl = []; nar = 0; arm_isl = {-1: [], 1: []}
    for isl in _mesh_islands(up):
        P = np.array([up.data.vertices[i].co for i in isl])
        if P[:, 2].max() < deck + 0.004 and P[:, 2].min() > foot - 0.004 and P[:, 0].max() - P[:, 0].min() > IW: deck_isl += isl; continue
        for sd in (-1, 1):                                                      # slim the arm islands toward their inner face
            if (sd > 0 and P[:, 0].min() > IW / 2 - 0.02) or (sd < 0 and P[:, 0].max() < -IW / 2 + 0.02):
                for i in isl:
                    v = up.data.vertices[i]; v.co.x = sd * xin + (v.co.x - sd * xin) * arm_k
                nar += 1; arm_isl[sd] += isl
    LOG['notes'].append(f'sofa: {nar} arm pieces slimmed x{arm_k}; overall length {IW + 2 * (0.006 + (aw - 0.012) * arm_k):.3f} m')
    _arm_round(up, arm_isl, r=0.04)
    if deck_isl: _delete_verts(up, deck_isl)
    base = []; y_front = -D / 2 + 0.024; y_back = D / 2 - 0.03; hb = deck - foot
    _add_box(base, (IW + 0.03, y_back - y_front, hb), (0, (y_front + y_back) / 2, foot + dz + hb / 2), bevel=0.022, segs=4)
    for z in (foot + dz + hb - 0.012, foot + dz + 0.012):
        _add_cyl(base, 0.004, 0.004, IW - 0.02, (0, y_front + 0.004, z), segs=8, rot=Matrix.Rotation(math.pi / 2, 3, 'Y'))
    bo = _mesh_obj(PFX + 'Sofa_base', _merge(base), cream, 50); _parent(root, bo)
    bpy.context.view_layer.update()
    # plinth: measured from the OUTER upholstery faces, inset 45 mm on every side, 70 mm tall, 2 mm bevel, near-black teak: reads as a shadow gap
    B = np.concatenate([np.array([c.matrix_local @ v.co for v in c.data.vertices]) for c in (up, bo)])
    x0_, y0_ = B[:, 0].min() + 0.045, B[:, 1].min() + 0.045; x1_, y1_ = B[:, 0].max() - 0.045, B[:, 1].max() - 0.045
    teak = bpy.data.materials.get(PFX + 'teak plinth ebonised') or _mat_copy([], PFX + 'teak plinth ebonised', fallback=('#3a2414', 0.62, 0.0))
    pl = []; _add_box(pl, (x1_ - x0_, y1_ - y0_, foot + dz), ((x0_ + x1_) / 2, (y0_ + y1_) / 2, (foot + dz) / 2), bevel=0.002, segs=2)
    po = _mesh_obj(PFX + 'Sofa_plinth', _merge(pl), teak, 30); _parent(root, po)
    LOG['notes'].append(f'sofa plinth {x1_ - x0_:.3f} x {y1_ - y0_:.3f} x {foot + dz:.3f} m, 45 mm inside the outer upholstery faces, ebonised teak #3a2414; arm lower edge radius 40 mm')
    bpy.context.view_layer.update()
    # cushions: 60 rust kantha + 50 peacock-teal block print at the +X end, 35x55 mustard lumbar at the -X end; feather-plump, sinking into seat and back
    backs = [c for c in root.children if c.type == 'MESH' and not c.name.endswith('_plinth')]
    bvh = _bvh_local(backs); z_seat = deck + seat_t + dz
    kantha = _mat_print(PFX + 'kantha rust hand-stitched a8441f', '#a8441f', '#efe4d0', 'kantha', repeat=0.20, stitch_bump=1.0)
    teal = _mat_print(PFX + 'dabu resist peacock teal buti v2', '#0e6b72', '#e0ab2a', 'buti', repeat=0.08, ink2_hex='#a4462a', crackle=0.9)
    must = _mat_print(PFX + 'bagru sprig mustard', '#d6a31c', '#8f3a20', 'sprig', repeat=0.07, ink2_hex='#3d2a1c')
    specs = [((0.55, 0.55, 0.18), IW / 2 - 0.45, 26, -12, 0.0, 0.016, kantha),     # r8: both shifted 14 cm off the arm so the throw corner can fall onto the seat
             ((0.50, 0.50, 0.18), IW / 2 - 0.76, 23, -4, 0.0035, 0.012, teal),
             ((0.55, 0.35, 0.16), -IW / 2 + 0.36, 13, 6, 0.0, 0.0, must)]
    placed = []
    for k, (sz, x, tilt, yaw, pipe, chop, m) in enumerate(specs):
        p = seating._pillow(sz[0], sz[1], sz[2], 9100 + k, n=(56 if m is kantha else 18), pinch=0.07, plump=0.36, piping=pipe, chop=chop)
        if m is kantha:                                                         # quilting pucker: 1.2 mm ridges between the stitch rows (2.5 cm), both faces
            V = p.v; f = np.sign(V[:, 2]) * (np.abs(V[:, 2]) > 0.004)
            V[:, 2] += f * 0.0012 * np.cos(2 * np.pi * V[:, 1] / 0.025) * (0.7 + 0.3 * np.sin(V[:, 0] * 37.0))
        seating._lean_pillow(bvh, p, x, z_seat + 0.004, sz, tilt=tilt, yaw=yaw, roll=(2, -3, 1)[k], sink=0.025, press=0.035 if k < 2 else 0.02)
        ob = seating._obj(f'{PFX}Sofa_cushion{k}', [p], m); _parent(root, ob); placed.append(ob)
        bvh = _bvh_local(backs + placed)
    # throw over the +X arm (opposite the lumbar), diagonal, ~30 cm down the outside face, crumpling onto the front corner of the seat
    tm = _mat_print(PFX + 'throw peacock teal handloom', '#0f6f74', '#e0ab2a', 'stripe', repeat=0.9)
    xa = xin + (aw - 0.012) * arm_k / 2
    col = [c for c in root.children if c.type == 'MESH' and c.name.endswith(('_upholstery', '_base'))] + placed
    col = [c for c in root.children if c.type == 'MESH' and c.name.endswith(('_upholstery', '_base'))]
    th, fr = _build_throw_folded(PFX + 'Sofa_throw', col, placed, tm, _mat_print(PFX + 'throw fringe', '#d3a43a', '#d3a43a', 'stripe', repeat=0.9))
    _parent(root, th)
    if fr: _parent(root, fr)
    root.location = (center[0], center[1], 0.0); root.rotation_euler = (0, 0, rotz)
    return root

# ------------------------------------------------------------------------------------------------ 2. carved teak sandook (bridal chest)
def build_trunk(center, rotz, L=1.0, Wd=0.55, H=0.42):
    teak = _mat_teak_antique(); brass = _mat_brass(); iron_m = _mat_iron()
    wood = []; met = []; iron = []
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
            _add_box(iron, (0.06, 0.003, body1 - body0 + 0.03), (sx * (L / 2 - 0.028), sy * (Wd / 2 + 0.0035), (body0 + body1) / 2), bevel=0.0015)
            _add_box(iron, (0.003, 0.06, body1 - body0 + 0.03), (sx * (L / 2 + 0.0035), sy * (Wd / 2 - 0.028), (body0 + body1) / 2), bevel=0.0015)
            for k in range(4):
                z = body0 + 0.04 + k * (body1 - body0 - 0.08) / 3
                _add_uvsphere(met, 0.006, (sx * (L / 2 - 0.028), sy * (Wd / 2 + 0.006), z), scale=(1, 0.6, 1), segs=8, rings=6)
            cxp, cyp = sx * (L / 2 + 0.017 - 0.045), sy * (Wd / 2 + 0.017 - 0.045)
            _add_box(iron, (0.09, 0.09, 0.0035), (cxp, cyp, H + 0.0012), bevel=0.0012)
            _add_box(iron, (0.09, 0.004, lid_t - 0.006), (sx * (L / 2 + 0.017 - 0.045), sy * (Wd / 2 + 0.023), body1 + lid_t / 2), bevel=0.0018)
            for nx_ in (-0.03, 0.0, 0.03):                                       # hand-forged nail heads on the cap plates
                for ny_ in (-0.03, 0.03):
                    if nx_ == 0.0 and ny_ < 0: continue
                    _add_uvsphere(met, 0.0042, (cxp + nx_, cyp + ny_, H + 0.004), scale=(1, 1, 0.55), segs=8, rings=6)
    _add_box(met, (0.11, 0.004, 0.13), (0, -(Wd / 2 + 0.012), body1 - 0.055), bevel=0.0025)
    _add_cyl(met, 0.016, 0.016, 0.006, (0, -(Wd / 2 + 0.016), body1 - 0.07), segs=20, rot=Matrix.Rotation(math.pi / 2, 3, 'X'))
    _add_box(met, (0.035, 0.008, 0.075), (0, -(Wd / 2 + 0.024), body1 + 0.005), bevel=0.003)
    root = _root(PFX + 'Antique sandook (carved teak chest)')
    ow = _mesh_obj(PFX + 'Antique sandook_teak', _merge(wood), teak, 35); om = _mesh_obj(PFX + 'Antique sandook_brass', _merge(met), brass, 35)
    oi = _mesh_obj(PFX + 'Antique sandook_iron', _merge(iron), iron_m, 35)
    _parent(root, ow, om, oi); root.location = (center[0], center[1], 0.0); root.rotation_euler = (0, 0, rotz); root['dims'] = (L, Wd, H)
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
    """antiqued mirror: ~82% warm smoky reflectance, roughness 0.03-0.05, foxing / desilvering concentrated toward the edges (Generated coords of the glass)"""
    m = bpy.data.materials.get(PFX + 'antique mirror glass')
    if m: return m
    m = bpy.data.materials.new(PFX + 'antique mirror glass'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _principled(m)
    tc = N('ShaderNodeTexCoord'); sep = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], sep.inputs['Vector'])
    def edge(sock):
        a = N('ShaderNodeMath'); a.operation = 'SUBTRACT'; a.inputs[0].default_value = 1.0; L(sock, a.inputs[1])
        b = N('ShaderNodeMath'); b.operation = 'MINIMUM'; L(sock, b.inputs[0]); L(a.outputs[0], b.inputs[1]); return b.outputs[0]
    e = N('ShaderNodeMath'); e.operation = 'MINIMUM'; L(edge(sep.outputs['Y']), e.inputs[0]); L(edge(sep.outputs['Z']), e.inputs[1])
    em = N('ShaderNodeMapRange'); em.inputs['From Min'].default_value = 0.0; em.inputs['From Max'].default_value = 0.16; em.inputs['To Min'].default_value = 1.0; em.inputs['To Max'].default_value = 0.0; L(e.outputs[0], em.inputs['Value'])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 14.0; nz.inputs['Detail'].default_value = 8.0; nz.inputs['Roughness'].default_value = 0.7; L(tc.outputs['Object'], nz.inputs['Vector'])
    vo = N('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 60.0; L(tc.outputs['Object'], vo.inputs['Vector'])
    sp = N('ShaderNodeMapRange'); sp.inputs['From Max'].default_value = 0.08; sp.inputs['To Min'].default_value = 0.6; sp.inputs['To Max'].default_value = 0.0; L(vo.outputs['Distance'], sp.inputs['Value'])
    f = N('ShaderNodeMath'); f.operation = 'MULTIPLY_ADD'; L(nz.outputs['Fac'], f.inputs[0]); L(em.outputs[0], f.inputs[1]); L(sp.outputs[0], f.inputs[2])
    fc = N('ShaderNodeMapRange'); fc.inputs['From Min'].default_value = 0.35; fc.inputs['From Max'].default_value = 0.8; L(f.outputs[0], fc.inputs['Value'])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; L(fc.outputs[0], mx.inputs[0]); mx.inputs[6].default_value = (*_srgb2lin('#e9e0cc'), 1); mx.inputs[7].default_value = (*_srgb2lin('#5c4a33'), 1)
    L(mx.outputs[2], p.inputs['Base Color']); p.inputs['Metallic'].default_value = 1.0
    rr = N('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.03; rr.inputs['To Max'].default_value = 0.16; L(fc.outputs[0], rr.inputs['Value']); L(rr.outputs[0], p.inputs['Roughness'])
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

def fix_gallery(sofa_cy=1.85, base_z=1.12, gap=0.065, south_edge=1.07, north_limit=2.80):
    """re-hang the brick gallery as one tight group, south edge at y >= 1.30 so the brick behind the driftwood lantern (v8_feature_light,
    shade y 0.54-1.06) stays plain, north edge short of the Bed 3 door lining (3.057).  Bottom line 1.12 m = 17-19 cm clear above the cushion tops.
    south -> north: column [kalamkari tree of life (teak) under a block-print/kantha panel (teak)] | Pichwai in the single gilt frame | arched antique mirror"""
    import decor
    BX = BRICK_X
    colw, h1 = 0.36, 0.50
    # --- remove the two near-identical English cottage landscapes and the stray leaf print
    for nm in ('Living – gallery fancy_picture_frame_01', 'Living – gallery fancy_picture_frame_01.001'):
        _remove(_find(nm, None), 'near-duplicate European cottage landscape (review r2): replaced by Indian pieces')
    _remove(_find('Living – gallery botanical', None), 'stray banana-leaf print hanging alone by the curtain (review r3); plain brick behind the lantern (coordinator)')
    # --- south column
    cy = south_edge + colw / 2; top = base_z + 0.884
    h2 = max(0.25, (top - base_z) - h1 - gap)
    a1 = build_panel(PFX + 'Art kalamkari tree of life', _kalamkari_image(PFX + 'kalamkari tree of life'), colw, h1)
    a1.location = (BX - 0.006, cy, base_z + h1 / 2)
    a2 = build_panel(PFX + 'Art kantha panel', _kantha_panel_image(PFX + 'kantha panel stitched'), colw, h2, mat_name=PFX + 'kantha panel cotton')
    a2.location = (BX - 0.006, cy, base_z + h1 + gap + h2 / 2)
    for a in (a1, a2): _created(a)
    py1 = south_edge + colw
    # --- centre: Pichwai in the gilt frame, scaled 0.85, 50 mm deep, 7 mm off the brick
    f2 = _find('Living – gallery fancy_picture_frame_02', None)
    if f2 is not None:
        # Pichwai with cows (asymmetric composition, border band, gold) painted for the canvas aspect 0.785; packed below
        try:
            ip = decor._art_image('miniature', 0.529 / 0.674, 0); img = bpy.data.images.load(ip, check_existing=True)
            mapping = ((1 / 0.709, 1 / 0.904), (-0.145 / 0.709, -0.045 / 0.904))
        except Exception as e:
            LOG['notes'].append(f'pichwai generator unavailable ({e!r}); using art_miniature_s4'); img = bpy.data.images.get('art_miniature_s4_a068_v1.png'); mapping = ((1.4104, 0.958), (-0.2045, 0.0239))
        cm = _tinted_copy('fancy_picture_frame_02_canvas', PFX + 'canvas Pichwai with cows', img=img, mapping=mapping) if img else None
        gf = _gilt_umber()
        for c in _family(f2):
            if c.type == 'MESH' and cm and 'canvas' in c.name: c.data.materials[0] = cm
            elif c.type == 'MESH' and gf is not None: c.data.materials[0] = gf
        f2.scale = f2.scale * 0.85; bpy.context.view_layer.update()
        mn0, mx0 = _hbounds(f2); f2.scale.y *= 0.05 / max(mx0.x - mn0.x, 1e-3); bpy.context.view_layer.update()
        mn, mx = _hbounds(f2); w2 = mx.y - mn.y
        f2.location += Vector(((BX - 0.007) - mx.x, (py1 + gap + w2 / 2) - (mn.y + mx.y) / 2, base_z - mn.z)); bpy.context.view_layer.update()
        mn, mx = _hbounds(f2); py1 = mx.y
        LOG['moved'].append(dict(name=f2.name, why='Pichwai with cows (asymmetric, border band) in the one gilt frame (umber in the recesses), scaled 0.85, 50 mm deep, 7 mm off the brick'))
        try: _reframe_pichwai(f2)
        except Exception as e: LOG['errors'].append(f'pichwai reframe: {e!r}')
        bpy.context.view_layer.update()
    # --- north: arched antique mirror (60 mm antique-brass frame)
    _remove(_find('Living – gallery ornate_mirror_01', None), 'thin dark frame read weak and milky (review r2): replaced by an arched antique mirror in a 60 mm antique-brass frame')
    fw = 0.06; gw = min(0.34, north_limit - (py1 + gap) - 2 * fw); top_line = (_hbounds(f2)[1].z if f2 is not None else base_z + 0.885); gh = top_line - base_z - 2 * fw     # crown level with the Pichwai top
    mr = build_arched_mirror(PFX + 'Arched antique mirror', (py1 + gap + fw + gw / 2, base_z + fw), gw, gh, fw); _created(mr)
    for im in bpy.data.images:
        if im.filepath and not im.packed_file and ('gen' in im.filepath.replace('\\', '/').split('/')):
            try: im.pack()
            except Exception as e: LOG['notes'].append(f'could not pack {im.name}: {e!r}')
    bpy.context.view_layer.update()
    bb = {}
    for o in [a1, a2] + ([f2] if f2 is not None else []) + [mr]:
        mn, mx = _hbounds(o); bb[o.name] = dict(x=[round(mn.x, 3), round(mx.x, 3)], y=[round(mn.y, 3), round(mx.y, 3)], z=[round(mn.z, 3), round(mx.z, 3)])
    LOG['gallery_bboxes'] = bb

def _reframe_pichwai(f2):
    """r8: swap the cream rococo gesso frame for a flat Nathdwara-style Indian frame filling the same outline: old-teak flat moulding with a
    low-relief rosette border, an antique-gilt inner slip around the painting, a 10 mm shadow step to the wall"""
    fam = [c for c in _family(f2) if c.type == 'MESH']; can = [c for c in fam if 'canvas' in c.name]
    if not can: raise RuntimeError('Pichwai canvas mesh not found')
    cv = can[0]
    P = np.array([cv.matrix_world @ v.co for v in cv.data.vertices]); cmn, cmx = P.min(0), P.max(0)
    fwid = 0.012 + 0.070                                                       # 12 mm gilt slip + 70 mm flat moulding
    mn = Vector((0, cmn[1] - fwid, cmn[2] - fwid)); mx = Vector((0, cmx[1] + fwid, cmx[2] + fwid))
    for c in fam:                                                              # hide (not delete: the canvas may hang under them in the hierarchy)
        if c is not cv:
            c.hide_render = True; c.hide_viewport = True
            LOG['removed'].append(dict(name=c.name, why='rococo gesso frame read European (review r7): hidden, replaced by a flat Indian frame'))
    BX = BRICK_X; x0 = BX - 0.007; dep = 0.034; xc = x0 - dep / 2
    y0, y1, z0, z1 = mn.y, mx.y, mn.z, mx.z; cy0, cy1, cz0, cz1 = cmn[1], cmx[1], cmn[2], cmx[2]
    wood = []; gilt = []
    for (ya, yb, za, zb) in ((y0, y1, z0, cz0 + 0.004), (y0, y1, cz1 - 0.004, z1), (y0, cy0 + 0.004, cz0, cz1), (cy1 - 0.004, y1, cz0, cz1)):
        _add_box(wood, (dep, yb - ya, zb - za), (xc, (ya + yb) / 2, (za + zb) / 2), bevel=0.003, segs=2)
    s = 0.012
    for (ya, yb, za, zb) in ((cy0 - s, cy1 + s, cz0 - s, cz0 + 0.004), (cy0 - s, cy1 + s, cz1 - 0.004, cz1 + s), (cy0 - s, cy0 + 0.004, cz0, cz1), (cy1 - 0.004, cy1 + s, cz0, cz1)):
        _add_box(gilt, (0.008, yb - ya, zb - za), (x0 - dep - 0.003, (ya + yb) / 2, (za + zb) / 2), bevel=0.002, segs=2)
    # low-relief rosettes along the middle of each flat member, 40 mm pitch
    for (ya, yb, z) in ((y0, y1, (z0 + cz0 - s) / 2), (y0, y1, (z1 + cz1 + s) / 2)):
        n = max(2, int((yb - ya - 0.06) / 0.04))
        for k in range(n + 1):
            _add_uvsphere(wood, 1.0, (x0 - dep - 0.001, ya + 0.03 + (yb - ya - 0.06) * k / n, z), scale=(0.004, 0.009, 0.009), segs=10, rings=6)
    for (y, za, zb) in (((y0 + cy0 - s) / 2, cz0, cz1), ((y1 + cy1 + s) / 2, cz0, cz1)):
        n = max(2, int((zb - za - 0.02) / 0.04))
        for k in range(n + 1):
            _add_uvsphere(wood, 1.0, (x0 - dep - 0.001, y, za + 0.01 + (zb - za - 0.02) * k / n), scale=(0.004, 0.009, 0.009), segs=10, rings=6)
    ow = _mesh_obj(PFX + 'Pichwai frame_teak', _merge(wood), _mat_teak_antique(), 35); og = _mesh_obj(PFX + 'Pichwai frame_gilt slip', _merge(gilt), _mat_brass(), 35)
    for o in (ow, og):
        o.parent = f2; o.matrix_parent_inverse = f2.matrix_world.inverted()
    LOG['notes'].append(f'Pichwai re-framed: flat old-teak moulding {(cy0 - y0) * 1000:.0f} mm with rosette border + 12 mm antique-gilt slip, {dep * 1000:.0f} mm deep, 7 mm off the brick')

def build_picture_light(target='Living – gallery fancy_picture_frame_02'):
    """slim antique-brass picture light over the Pichwai: wall plate, two arms, 0.36 m shade bar; a 2700 K area lamp, low energy, washing the canvas"""
    f2 = _find(target, None)
    if f2 is None: raise RuntimeError('Pichwai frame not found')
    mn, mx = _hbounds(f2); cy = (mn.y + mx.y) / 2; zt = mx.z; BX = BRICK_X; br = _mat_lamp_brass(); parts = []   # r8: the polished metallic-1.0 lamp brass so it reads as brass, not brick
    _add_box(parts, (0.008, 0.10, 0.05), (BX - 0.007, cy, zt + 0.075), bevel=0.002)                                # wall plate, 3 mm off the brick
    for dy in (-0.12, 0.12):
        _add_cyl(parts, 0.005, 0.005, 0.13, (BX - 0.07, cy + dy * 0.5, zt + 0.085), segs=10, rot=Matrix.Rotation(math.pi / 2, 3, 'Y') @ Matrix.Rotation(0.0, 3, 'Z'))
    _add_cyl(parts, 0.027, 0.027, 0.36, (BX - 0.135, cy, zt + 0.085), segs=32, rot=Matrix.Rotation(math.pi / 2, 3, 'X'))     # rounded hood along Y
    for dy in (-0.18, 0.18): _add_uvsphere(parts, 0.028, (BX - 0.135, cy + dy, zt + 0.085), scale=(1, 0.4, 1), segs=16, rings=8)
    o = _mesh_obj(PFX + 'Picture light_brass', _merge(parts), br, 40)
    ld = bpy.data.lights.new(PFX + 'Picture light lamp', 'AREA'); ld.shape = 'RECTANGLE'; ld.size = 0.34; ld.size_y = 0.03; ld.energy = 3.0
    try: ld.spread = math.radians(50)                                              # a picture light, not a flood: no spill up the brick
    except Exception: pass
    ld.color = (1.0, 0.66, 0.36)
    try: ld.use_temperature = True; ld.temperature = 2700
    except Exception: pass
    lo = bpy.data.objects.new(PFX + 'Picture light lamp', ld); bpy.context.scene.collection.objects.link(lo)
    lo.location = (BX - 0.135, cy, zt + 0.052); tgt = Vector((BX - 0.01, cy, (mn.z + mx.z) / 2))
    lo.rotation_euler = (tgt - lo.location).to_track_quat('-Z', 'Y').to_euler()
    try: lo.visible_glossy = False
    except Exception: pass
    root = _root(PFX + 'Picture light (antique brass, 2700 K)'); _parent(root, o, lo)
    return root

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

def _mat_ajrakh():
    """Ajrakh-style hand-block print for the hero pouf: madder-rust ground, peacock-teal trellis, mustard stars, dark outline impression"""
    return _mat_print(PFX + 'ajrakh rust teal mustard', '#8f3420', '#0f6f74', 'jaal', repeat=0.10, ink2_hex='#e0ab2a', variant2='buti')

def build_arched_mirror(name, center_yz, glass_w=0.42, glass_h=0.70, frame_w=0.06, depth=0.035, wall_x=BRICK_X):
    """arched antique mirror on the brick (wall at +X, facing -X): flat antiqued glass, 60 mm antique-brass frame with a rounded profile, hung 8 mm off the wall"""
    R = glass_w / 2; zs = glass_h - R
    def loop(off):
        r = R + off; pts = [(-r, -off)]
        pts += [(r * math.cos(math.pi - math.pi * i / 32), zs + r * math.sin(math.pi - math.pi * i / 32)) for i in range(33)]
        pts += [(r, -off)]; return pts
    gl = bmesh.new(); vs = [gl.verts.new((0, y, z)) for y, z in loop(0.0)]; gl.faces.new(vs)
    fr = bmesh.new(); prof = [(0.0, 0.0), (0.008, 0.014), (0.024, 0.030), (0.040, 0.034), (0.052, 0.026), (frame_w, 0.012), (frame_w, 0.0)]
    rings = [[fr.verts.new((-d, y, z)) for y, z in loop(o)] for o, d in prof]
    n = len(rings[0])
    for a in range(len(rings) - 1):                                             # closed loop: arch + straight bottom rail
        for i in range(n): fr.faces.new((rings[a][i], rings[a][(i + 1) % n], rings[a + 1][(i + 1) % n], rings[a + 1][i]))
    for i in range(n): fr.faces.new((rings[-1][i], rings[0][i], rings[0][(i + 1) % n], rings[-1][(i + 1) % n]))
    gm = _mesh_obj(name + '_glass', _merge_keep_uv([gl]), _mat_mirror_glass(), 5); fm = _mesh_obj(name + '_frame', _merge([fr]), _mat_brass(), 50)
    # the glass sits 6 mm behind the frame face
    for v in gm.data.vertices: v.co.x = -0.006
    root = _root(name); _parent(root, gm, fm)
    root.location = (wall_x - 0.008, center_yz[0], center_yz[1]); root['dims'] = (glass_w + 2 * frame_w, depth, glass_h + frame_w)
    return root

def _lathe_obj(name, profile, mat, segs=48, cap_top=True, cap_bot=True):
    """revolve an (r, z) profile (bottom to top) about Z; returns a smooth-shaded mesh object"""
    bm = bmesh.new(); rings = []
    for r, z in profile:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs), z)) for k in range(segs)])
    for a in range(len(rings) - 1):
        for k in range(segs): bm.faces.new((rings[a][k], rings[a][(k + 1) % segs], rings[a + 1][(k + 1) % segs], rings[a + 1][k]))
    if cap_bot and profile[0][0] > 1e-4: bm.faces.new(rings[0][::-1])
    if cap_top and profile[-1][0] > 1e-4: bm.faces.new(rings[-1])
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        for l in f.loops:
            co = l.vert.co; l[uv].uv = (math.atan2(co.y, co.x) * 0.25, co.z)          # metres around / up
    return _mesh_obj(name, bm, mat, 50)

def build_pouf(name, kind, center, color):
    """'drum': 50 x 40 cm cylinder pouf, softly rounded edges, self piping top and bottom.  'bun': low round 45 x 38 cm pouf, domed top,
    one piped seam at the waist and a covered button.  Velvet in `color`."""
    import seating
    vel = _mat_velvet(PFX + 'velvet ' + color.lstrip('#'), color); parts = []
    root = _root(name)
    if kind == 'drum':
        # r8: deep cool madder (#7e2818 with a slight blue-red bias), the teal pouf's sheen set-up per review (sheen 0.9, tint 0.5, roughness 0.65), crushed-pile normal 0.2
        vel = _mat_velvet(PFX + 'velvet madder 7e2818', '#7e2818', sheen=0.9, tint=0.5, rough=0.65, sheen_rough=0.22, bump=0.2, ver='v3', crush=0.12)
        R, H, e = 0.25, 0.40, 0.018
        prof = [(0.0, 0.0), (R - e - 0.01, 0.0)] + [(R - e + e * math.sin(math.pi / 2 * i / 6), e - e * math.cos(math.pi / 2 * i / 6)) for i in range(1, 7)]
        prof += [(R, z_) for z_ in (0.03, 0.045, 0.06, 0.08, 0.10, 0.12, 0.14, 0.16, 0.22, 0.28, 0.34)]
        prof += [(R - e + e * math.cos(math.pi / 2 * i / 6), H - e + e * math.sin(math.pi / 2 * i / 6)) for i in range(0, 7)]
        prof += [(R * 0.82, H + 0.006), (R * 0.55, H + 0.011), (R * 0.25, H + 0.0125), (R * 0.08, H + 0.0115), (0.0, H + 0.011)]   # 1.25 cm crown with a slight sag at the centre
        body = _lathe_obj(name + '_body', prof, vel, segs=192)
        # 4 soft vertical compression creases near the base (up to 5 mm deep, fading out by 15 cm)
        angs = (0.4, 1.9, 3.3, 4.6); nd = 0
        for v in body.data.vertices:
            r_ = math.hypot(v.co.x, v.co.y)
            if r_ < R - 0.004 or v.co.z > 0.16 or v.co.z < e * 0.5: continue
            th = math.atan2(v.co.y, v.co.x); d = 0.0
            for a in angs:
                dd = (th - a + math.pi) % (2 * math.pi) - math.pi; d += math.exp(-(dd / 0.09) ** 2)
            k = 0.008 * min(1.0, d) * (1.0 - v.co.z / 0.16) * min(1.0, (v.co.z - e * 0.5) / 0.02)
            if k > 1e-5: v.co.x *= (r_ - k) / r_; v.co.y *= (r_ - k) / r_; nd += 1
        rng_ = np.random.default_rng(5); ph_ = rng_.uniform(0, 6.28, 3)          # soft upholstered silhouette: +-3 mm wobble, not a turned cylinder
        for v in body.data.vertices:
            r_ = math.hypot(v.co.x, v.co.y)
            if r_ < 0.05: continue
            th = math.atan2(v.co.y, v.co.x); s_ = math.sin(math.pi * min(1.0, max(0.0, v.co.z / H)))
            dr = 0.003 * s_ * (math.sin(3 * th + ph_[0]) * 0.6 + math.sin(5 * th + 7 * v.co.z + ph_[1]) * 0.4)
            v.co.x *= (r_ + dr) / r_; v.co.y *= (r_ + dr) / r_
        LOG['notes'].append(f'drum pouf: {nd} verts in 4 base creases; madder velvet v3 true albedo #7e2818, sheen 0.9 tint 0.5, roughness 0.65, pile normal 0.2')
        pip = []
        for z in (e, H - e):                                                                            # self-piped welts on the two seams
            _add_torus(pip, R + 0.002, 0.0035, (0, 0, z), segs=72, rsegs=8)
        pp = _mesh_obj(name + '_piping', _merge(pip), vel, 60); _parent(root, body, pp)
    else:
        R, H, e = 0.225, 0.34, 0.035
        prof = [(0.0, 0.0), (R - 0.03, 0.0), (R - 0.01, 0.008), (R - 0.002, 0.035), (R + 0.004, H * 0.45), (R, H - e)]
        prof += [(R - e + e * math.cos(math.pi / 2 * i / 6), H - e + e * math.sin(math.pi / 2 * i / 6)) for i in range(1, 7)]
        prof += [(R * 0.7, H + 0.012), (R * 0.4, H + 0.019), (R * 0.15, H + 0.021), (0.0, H + 0.022)]       # soft 2 cm crown, no dimple
        body = _lathe_obj(name + '_body', prof, vel)
        pip = []; _add_torus(pip, R + 0.002, 0.0035, (0, 0, H - e), segs=72, rsegs=8); _add_torus(pip, R - 0.004, 0.0035, (0, 0, 0.03), segs=72, rsegs=8)
        _add_uvsphere(pip, 0.016, (0, 0, H + 0.022), scale=(1, 1, 0.35), segs=20, rings=8)                  # shallow fabric-covered button
        pp = _mesh_obj(name + '_seam', _merge(pip), vel, 60); _parent(root, body, pp)
    root.location = (center[0], center[1], 0.0)
    return root

def _mat_lamp_brass():
    m = bpy.data.materials.get(PFX + 'lamp brass gourd')
    if m: return m
    m = bpy.data.materials.new(PFX + 'lamp brass gourd'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _principled(m)
    tc = N('ShaderNodeTexCoord'); nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40.0; nz.inputs['Detail'].default_value = 6.0; L(tc.outputs['Object'], nz.inputs['Vector'])
    ao = N('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.02; mul = N('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L(nz.outputs['Fac'], mul.inputs[0]); L(ao.outputs['AO'], mul.inputs[1])
    cr = N('ShaderNodeValToRGB'); L(mul.outputs[0], cr.inputs['Fac'])
    cr.color_ramp.elements[0].position = 0.25; cr.color_ramp.elements[0].color = (*_srgb2lin('#4a3a22'), 1); cr.color_ramp.elements[1].position = 0.7; cr.color_ramp.elements[1].color = (*_srgb2lin('#8a6a3a'), 1)
    L(cr.outputs['Color'], p.inputs['Base Color']); p.inputs['Metallic'].default_value = 1.0
    rr = N('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.55; rr.inputs['To Max'].default_value = 0.32; L(mul.outputs[0], rr.inputs['Value']); L(rr.outputs[0], p.inputs['Roughness'])
    return m

def _mat_khadi():
    """khadi / slub-linen lamp shade: warm cream #efe4cf, fibre mottle, strong translucency so it glows warm when lit"""
    m = bpy.data.materials.get(PFX + 'khadi shade')
    if m: return m
    m = bpy.data.materials.new(PFX + 'khadi shade'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _principled(m)
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 1.0, 14.0); L(tc.outputs['Object'], mp.inputs['Vector'])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 60.0; nz.inputs['Detail'].default_value = 6.0; L(mp.outputs['Vector'], nz.inputs['Vector'])
    mr = N('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.88; mr.inputs['To Max'].default_value = 1.05; L(nz.outputs['Fac'], mr.inputs['Value'])
    vm = N('ShaderNodeVectorMath'); vm.operation = 'SCALE'; vm.inputs[0].default_value = _srgb2lin('#efe4cf'); L(mr.outputs[0], vm.inputs['Scale']); L(vm.outputs['Vector'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.9; p.inputs['Specular IOR Level'].default_value = 0.2
    tr = N('ShaderNodeBsdfTranslucent'); tr.inputs['Color'].default_value = (*_srgb2lin('#f6dcae'), 1); ms = N('ShaderNodeMixShader'); ms.inputs[0].default_value = 0.45
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); L(p.outputs[0], ms.inputs[1]); L(tr.outputs[0], ms.inputs[2]); L(ms.outputs[0], out.inputs['Surface'])
    return m


def _mat_velvet(name, hexcol, sheen=1.0, tint=None, rough=0.9, sheen_rough=0.45, bump=0.45, ver='v2', crush=0.08):
    """cotton velvet: NO specular / coat, roughness 0.9, full sheen (1.0, roughness 0.45) tinted toward a lighter version of the colour,
    darker base so the pile glows at grazing angles, crushed-pile value variation (+-5 % fine, +-8 % patches) and a pile normal"""
    m = bpy.data.materials.get(name + ' ' + ver)
    if m: return m
    m = bpy.data.materials.new(name + ' ' + ver); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _principled(m)
    tc = N('ShaderNodeTexCoord')
    cr = N('ShaderNodeTexNoise'); cr.inputs['Scale'].default_value = 7.0; cr.inputs['Detail'].default_value = 4.0; cr.inputs['Distortion'].default_value = 1.5; L(tc.outputs['Object'], cr.inputs['Vector'])
    fz = N('ShaderNodeTexNoise'); fz.inputs['Scale'].default_value = 900.0; fz.inputs['Detail'].default_value = 2.0; L(tc.outputs['Object'], fz.inputs['Vector'])
    a1 = N('ShaderNodeMapRange'); a1.inputs['To Min'].default_value = 1.0 - crush; a1.inputs['To Max'].default_value = 1.0 + crush; L(cr.outputs['Fac'], a1.inputs['Value'])
    a2 = N('ShaderNodeMapRange'); a2.inputs['To Min'].default_value = 0.95; a2.inputs['To Max'].default_value = 1.05; L(fz.outputs['Fac'], a2.inputs['Value'])
    f = N('ShaderNodeMath'); f.operation = 'MULTIPLY'; L(a1.outputs[0], f.inputs[0]); L(a2.outputs[0], f.inputs[1])
    vm = N('ShaderNodeVectorMath'); vm.operation = 'SCALE'; vm.inputs[0].default_value = tuple(0.8 * v for v in _srgb2lin(hexcol)); L(f.outputs[0], vm.inputs['Scale'])
    if ver == 'v3':                                                            # pile lifts toward the silhouette: base lightens with grazing view (classic velvet falloff)
        lw = N('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.45
        pw_ = N('ShaderNodeMath'); pw_.operation = 'POWER'; pw_.inputs[1].default_value = 2.0; L(lw.outputs['Facing'], pw_.inputs[0])
        hi = N('ShaderNodeVectorMath'); hi.operation = 'SCALE'; hi.inputs['Scale'].default_value = 2.1; L(vm.outputs['Vector'], hi.inputs[0])
        mxv = N('ShaderNodeMix'); mxv.data_type = 'RGBA'; L(pw_.outputs[0], mxv.inputs['Factor']); L(vm.outputs['Vector'], mxv.inputs[6]); L(hi.outputs['Vector'], mxv.inputs[7])
        L(mxv.outputs[2], p.inputs['Base Color'])
        fz.inputs['Scale'].default_value = 320.0
    else: L(vm.outputs['Vector'], p.inputs['Base Color'])
    h = N('ShaderNodeMath'); h.operation = 'MULTIPLY_ADD'; h.inputs[1].default_value = 0.5; L(fz.outputs['Fac'], h.inputs[0]); L(cr.outputs['Fac'], h.inputs[2])
    b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = bump; b.inputs['Distance'].default_value = 0.002 if ver != 'v3' else 0.005; L(h.outputs[0], b.inputs['Height']); L(b.outputs['Normal'], p.inputs['Normal'])
    p.inputs['Roughness'].default_value = rough; p.inputs['Specular IOR Level'].default_value = 0.0; p.inputs['Metallic'].default_value = 0.0
    p.inputs['Sheen Weight'].default_value = sheen; p.inputs['Sheen Roughness'].default_value = sheen_rough
    if tint is None: p.inputs['Sheen Tint'].default_value = (*[min(1.0, v * 2.2 + 0.04) for v in _srgb2lin(hexcol)], 1)
    else: p.inputs['Sheen Tint'].default_value = (*[1.0 + (v - 1.0) * tint for v in _srgb2lin(hexcol)], 1)
    for k in ('Coat Weight', 'Transmission Weight', 'Subsurface Weight'):
        if k in p.inputs: p.inputs[k].default_value = 0.0
    return m
def _gilt_umber():
    """the Pichwai's gilt frame with dark umber settled in the recesses (AO) so the carved high points catch the light"""
    m = bpy.data.materials.get(PFX + 'gilt frame umber recesses')
    if m: return m
    s0 = bpy.data.materials.get('fancy_picture_frame_02')
    if s0 is None: return None
    m = s0.copy(); m.name = PFX + 'gilt frame umber recesses'; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _principled(m)
    ao = N('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.012; ao.samples = 8
    f = N('ShaderNodeMapRange'); f.inputs['From Min'].default_value = 0.35; f.inputs['From Max'].default_value = 0.9; f.inputs['To Min'].default_value = 1.0; f.inputs['To Max'].default_value = 0.0; L(ao.outputs['AO'], f.inputs['Value'])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; L(f.outputs[0], mx.inputs[0]); mx.inputs[7].default_value = (*_srgb2lin('#2e2114'), 1)
    if p.inputs['Base Color'].links: L(p.inputs['Base Color'].links[0].from_socket, mx.inputs[6])
    else: mx.inputs[6].default_value = p.inputs['Base Color'].default_value
    L(mx.outputs[2], p.inputs['Base Color'])
    return m

def _kalamkari_image(name, W=600, H=820):
    """Srikalahasti-style kalamkari on unbleached cotton (#e8dcc4): fine black kalam outlines, madder / indigo / ochre fills with dye bleed,
    a tree of life with paisley flowers and two birds, a printed border; weave texture"""
    im = bpy.data.images.get(name)
    if im: return im
    from PIL import Image, ImageDraw, ImageFilter, ImageChops
    rng = np.random.default_rng(31); S = 2; w, h = W * S, H * S
    ground = (232, 220, 196); ink = (28, 22, 18); mad = (158, 44, 30); ind = (38, 52, 92); och = (200, 142, 40); grn = (70, 96, 60)
    fill = Image.new('RGB', (w, h), ground); line = Image.new('L', (w, h), 0); fd = ImageDraw.Draw(fill); ld = ImageDraw.Draw(line)
    def shape(pts, col, lw=3):
        fd.polygon(pts, fill=col); ld.line(pts + [pts[0]], fill=255, width=lw * S)
    def ell(cx, cy, rx, ry, col, lw=3, ang=0.0):
        pts = [(cx + rx * math.cos(t) * math.cos(ang) - ry * math.sin(t) * math.sin(ang), cy + rx * math.cos(t) * math.sin(ang) + ry * math.sin(t) * math.cos(ang)) for t in np.linspace(0, 2 * math.pi, 40)]
        shape(pts, col, lw)
    def paisley(cx, cy, r, ang, col):
        pts = []
        for t in np.linspace(0, 2 * math.pi, 60):
            rr = r * (0.55 + 0.45 * math.cos(t / 2) ** 2); x = rr * math.cos(t); y = rr * math.sin(t) * 0.75
            if t > math.pi * 1.4: x += r * 0.6 * (t - math.pi * 1.4); y -= r * 0.3 * (t - math.pi * 1.4)
            pts.append((cx + x * math.cos(ang) - y * math.sin(ang), cy + x * math.sin(ang) + y * math.cos(ang)))
        shape(pts, col, 3); ell(cx + 0.15 * r * math.cos(ang), cy + 0.15 * r * math.sin(ang), r * 0.3, r * 0.22, ground, 2, ang)
    # border: madder band with ochre lozenges between two fine rules
    b = 46 * S; fd.rectangle((0, 0, w, h), outline=mad, width=b); ld.rectangle((b, b, w - b, h - b), outline=255, width=2 * S); ld.rectangle((6 * S, 6 * S, w - 6 * S, h - 6 * S), outline=255, width=2 * S)
    for x in list(range(b, w - b, 40 * S)):
        for y in (b // 2, h - b // 2): shape([(x, y - 12 * S), (x + 12 * S, y), (x, y + 12 * S), (x - 12 * S, y)], och, 2)
    for y in list(range(b, h - b, 40 * S)):
        for x in (b // 2, w - b // 2): shape([(x, y - 12 * S), (x + 12 * S, y), (x, y + 12 * S), (x - 12 * S, y)], och, 2)
    cx = w * 0.52
    shape([(cx - 150 * S, h - b - 20 * S), (cx + 150 * S, h - b - 20 * S), (cx + 90 * S, h - b - 70 * S), (cx - 90 * S, h - b - 70 * S)], ind)          # mound
    trunk = [(cx + 14 * S * math.sin(t / 60.0) - 10 * S, h - b - 70 * S - t * S) for t in range(0, 560, 6)]
    for i in range(len(trunk) - 1):
        (x0, y0), (x1, y1) = trunk[i], trunk[i + 1]; wd = (16 - i * 0.12) * S
        fd.line([(x0, y0), (x1, y1)], fill=(120, 70, 40), width=int(wd)); ld.line([(x0 - wd / 2, y0), (x1 - wd / 2, y1)], fill=255, width=2 * S); ld.line([(x0 + wd / 2, y0), (x1 + wd / 2, y1)], fill=255, width=2 * S)
    cols = [mad, ind, och, grn]
    for k in range(8):
        t0 = 0.12 + k * 0.1; tx, ty = trunk[int(t0 * (len(trunk) - 1))]; sd = -1 if k % 2 else 1; L_ = (190 - 10 * k + rng.uniform(-15, 15)) * S
        br = [(tx + sd * L_ * t, ty - 90 * S * t * t + 20 * S * t) for t in np.linspace(0, 1, 20)]; ld.line(br, fill=255, width=3 * S)
        for t in (0.3, 0.55, 0.8):
            x, y = tx + sd * L_ * t, ty - 90 * S * t * t + 20 * S * t
            for s2 in (-1, 1): ell(x + s2 * 4 * S, y - 22 * S * s2, 9 * S, 20 * S, cols[(k + (s2 > 0)) % 4], 2, 0.5 * sd * s2)
        fx, fy = br[-1]; paisley(fx, fy, 30 * S, (0.3 if sd > 0 else math.pi - 0.3) + rng.uniform(-0.3, 0.3), cols[k % 3])
    tx, ty = trunk[-1]
    for r_, c_ in ((52, mad), (36, och), (18, ind)): ell(tx, ty, r_ * S, r_ * S, c_, 3)
    for k in range(14):
        a_ = k * math.pi / 7; ell(tx + 66 * S * math.cos(a_), ty + 66 * S * math.sin(a_), 14 * S, 7 * S, mad if k % 2 else och, 2, a_)
    for bx, by, sd in ((cx - 170 * S, h * 0.42, 1), (cx + 170 * S, h * 0.30, -1)):                     # two birds (parakeets) facing the tree
        ell(bx, by, 34 * S, 20 * S, grn, 3); ell(bx + sd * 30 * S, by - 14 * S, 14 * S, 13 * S, grn, 3)
        shape([(bx + sd * 42 * S, by - 16 * S), (bx + sd * 56 * S, by - 10 * S), (bx + sd * 42 * S, by - 6 * S)], mad, 2)
        shape([(bx - sd * 30 * S, by), (bx - sd * 80 * S, by + 26 * S), (bx - sd * 74 * S, by + 34 * S), (bx - sd * 26 * S, by + 10 * S)], ind, 2)
        ell(bx + sd * 33 * S, by - 17 * S, 3 * S, 3 * S, ink, 1)
    # dye bleed: blur the fills a little beyond the kalam line, then draw the line on top with uneven ink
    fill = fill.filter(ImageFilter.GaussianBlur(1.6 * S)); line = line.filter(ImageFilter.GaussianBlur(0.5 * S))
    a = np.asarray(fill).astype(np.float32) / 255.0; lm = np.asarray(line).astype(np.float32)[..., None] / 255.0
    inkv = (0.75 + 0.25 * rng.random((h, w, 1))).astype(np.float32); a = a * (1 - lm * inkv) + np.array(ink, np.float32) / 255.0 * lm * inkv
    yy, xx = np.mgrid[0:h, 0:w]; weave = 0.93 + 0.035 * (np.sin(xx * 0.9) + np.sin(yy * 0.9)); a *= weave[..., None].astype(np.float32)
    a *= (0.95 + 0.05 * rng.random((h // 8 + 1, w // 8 + 1))).repeat(8, 0).repeat(8, 1)[:h, :w, None].astype(np.float32)
    img = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS); a = np.asarray(img).astype(np.float32) / 255.0
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    im = bpy.data.images.new(name, W, H, alpha=False); px = np.ones((H, W, 4), np.float32); px[..., :3] = lin[::-1]
    im.pixels.foreach_set(px.ravel()); im.pack(); return im
def _kantha_panel_image(name, W=480, H=420):
    """real kantha: cream cotton ground densely quilted with running-stitch rows, a lotus medallion and corner buds in rust and peacock thread"""
    im = bpy.data.images.get(name)
    if im: return im
    from PIL import Image, ImageDraw, ImageFilter
    rng = np.random.default_rng(41); S = 2; w, h = W * S, H * S
    img = Image.new('RGB', (w, h), (234, 224, 200)); d = ImageDraw.Draw(img)
    rust = (168, 68, 31); pea = (14, 107, 114); och = (196, 140, 40); bg = (205, 190, 160)
    def stitch_path(pts, col, dash=7, gapl=5, wd=2):
        acc = 0.0; on = True; seg = []
        for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
            L_ = math.hypot(x1 - x0, y1 - y0); n = max(1, int(L_))
            for i in range(n):
                x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n; acc += L_ / n
                lim = (dash if on else gapl) * S * rng.uniform(0.7, 1.3)
                if on: seg.append((x, y))
                if acc >= lim:
                    if on and len(seg) > 1: d.line(seg, fill=col, width=wd * S)
                    seg = []; acc = 0.0; on = not on
    for y in range(10 * S, h, 9 * S):
        pts = [(x, y + 2 * S * math.sin(x / (40.0 * S) + y)) for x in range(0, w, 6 * S)]; stitch_path(pts, bg, 5, 4, 1)
    cx, cy = w / 2, h / 2
    for r_, col in ((150, rust), (128, pea), (106, rust)):
        pts = [(cx + r_ * S * math.cos(t), cy + r_ * S * math.sin(t) * 0.8) for t in np.linspace(0, 2 * math.pi, 220)]; stitch_path(pts, col, 6, 4, 2)
    for k in range(12):
        a0 = k * math.pi / 6; pts = []
        for t in np.linspace(-1, 1, 40):
            rr = (40 + 60 * (1 - t * t)) * S; aa = a0 + 0.22 * t
            pts.append((cx + rr * math.cos(aa), cy + rr * math.sin(aa) * 0.8))
        stitch_path(pts, rust if k % 2 else pea, 5, 3, 2)
    for r_ in range(8, 40, 7):
        pts = [(cx + r_ * S * math.cos(t), cy + r_ * S * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 90)]; stitch_path(pts, och, 4, 3, 2)
    for qx, qy in ((0.16, 0.18), (0.84, 0.18), (0.16, 0.82), (0.84, 0.82)):
        bx, by = qx * w, qy * h
        for r_, col in ((30, pea), (20, rust), (10, och)):
            pts = [(bx + r_ * S * math.cos(t), by + r_ * S * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 60)]; stitch_path(pts, col, 4, 3, 2)
    for inset, col in ((14, rust), (22, pea)):
        pts = [(inset * S, inset * S), (w - inset * S, inset * S), (w - inset * S, h - inset * S), (inset * S, h - inset * S), (inset * S, inset * S)]; stitch_path(pts, col, 7, 4, 2)
    img = img.filter(ImageFilter.GaussianBlur(0.6 * S)).resize((W, H), Image.LANCZOS)
    a = np.asarray(img).astype(np.float32) / 255.0; yy, xx = np.mgrid[0:H, 0:W]
    a *= (0.95 + 0.03 * np.sin(yy * 2.1) ** 2)[..., None].astype(np.float32)
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    im = bpy.data.images.new(name, W, H, alpha=False); px = np.ones((H, W, 4), np.float32); px[..., :3] = lin[::-1]
    im.pixels.foreach_set(px.ravel()); im.pack(); return im


def build_panel(name, img, w, h, frame_w=0.020, depth=0.032, gap=0.012, mat_name=None):
    """textile panel in a slim teak FLOAT frame: the cloth sits on a dark backing board with a 12 mm shadow gap to the frame; facing -X, wall at +X"""
    mat_name = mat_name or (PFX + 'kalamkari cotton'); m = bpy.data.materials.get(mat_name)
    if m is None:
        m = bpy.data.materials.new(mat_name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _principled(m)
        t = N('ShaderNodeTexImage'); t.image = img; L(t.outputs['Color'], p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.9
        bw = N('ShaderNodeRGBToBW'); L(t.outputs['Color'], bw.inputs['Color'])
        w_ = N('ShaderNodeTexNoise'); w_.inputs['Scale'].default_value = 1200.0; tc = N('ShaderNodeTexCoord'); L(tc.outputs['Object'], w_.inputs['Vector'])
        hh = N('ShaderNodeMath'); hh.operation = 'MULTIPLY_ADD'; hh.inputs[1].default_value = 0.4; L(bw.outputs[0], hh.inputs[0]); L(w_.outputs['Fac'], hh.inputs[2])
        b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.35; b.inputs['Distance'].default_value = 0.0006; L(hh.outputs[0], b.inputs['Height']); L(b.outputs['Normal'], p.inputs['Normal'])
    back = bpy.data.materials.get(PFX + 'float frame backing') or _mat_copy([], PFX + 'float frame backing', fallback=('#2a1d14', 0.8, 0.0))
    iw, ih = w - 2 * frame_w, h - 2 * frame_w; pw, ph = iw - 2 * gap, ih - 2 * gap
    bm = bmesh.new(); vs = [bm.verts.new((-0.014, y, z)) for y, z in ((pw / 2, -ph / 2), (-pw / 2, -ph / 2), (-pw / 2, ph / 2), (pw / 2, ph / 2))]; f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new('UVMap')
    for l, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = c
    po = _mesh_obj(name + '_textile', bm, m, 5)
    bb = []; _add_box(bb, (0.006, iw, ih), (-0.004, 0, 0), bevel=0.001); bo = _mesh_obj(name + '_backing', _merge(bb), back, 30)
    fr = []
    for y, z, sy, sz in ((0, h / 2 - frame_w / 2, w, frame_w), (0, -h / 2 + frame_w / 2, w, frame_w), (w / 2 - frame_w / 2, 0, frame_w, h - 2 * frame_w), (-w / 2 + frame_w / 2, 0, frame_w, h - 2 * frame_w)):
        _add_box(fr, (depth, sy, sz), (-depth / 2, y, z), bevel=0.0025)
    fo = _mesh_obj(name + '_frame', _merge(fr), _mat_teak_antique(), 35)
    root = _root(name); _parent(root, po, bo, fo); return root
def _arm_round(up, sides_islands, r=0.04, R0=0.12):
    """re-profile the lower edge of each arm: the builder rounds it with ~0.1 m; bring the upholstery down near-vertical with a ~40 mm radius"""
    for sd, isl in sides_islands.items():
        if not isl: continue
        vs = [up.data.vertices[i] for i in isl]; P = np.array([v.co for v in vs]); zb = P[:, 2].min()
        xc = (P[:, 0].min() + P[:, 0].max()) / 2; yc = (P[:, 1].min() + P[:, 1].max()) / 2
        mid = P[(P[:, 2] > zb + R0) & (P[:, 2] < zb + R0 + 0.15)]
        Ex = np.abs(mid[:, 0] - xc).max(); Ey = np.abs(mid[:, 1] - yc).max()
        bins = {}
        for v in vs:
            h = v.co.z - zb
            if h < R0: k = int(h / 0.004); bx, by = bins.get(k, (0.0, 0.0)); bins[k] = (max(bx, abs(v.co.x - xc)), max(by, abs(v.co.y - yc)))
        for v in vs:
            h = v.co.z - zb
            if h >= R0: continue
            cx_, cy_ = bins[int(h / 0.004)]; hh = min(h, r); inset = r - math.sqrt(max(0.0, r * r - (r - hh) ** 2))
            if cx_ > 1e-4: v.co.x = xc + (v.co.x - xc) * (Ex - inset) / cx_
            if cy_ > 1e-4: v.co.y = yc + (v.co.y - yc) * (Ey - inset) / cy_

# ------------------------------------------------------------------------------------------------ layout
LAYOUT = dict(
    sofa=(3.94, 1.85, -math.pi / 2, 2.35, 1.0),      # centre x, y, rotation (front faces -X / west), builder width (arms slimmed -> 2.20 m), depth  -> y 0.75..2.95
    trunk=(2.78, 1.85, math.pi / 2),                 # long axis along y, centred on the sofa                -> x 2.505..3.055, y 1.35..2.35
    lounge=(1.95, 1.15, math.radians(137)),          # front (-Y) turned to face the chest (north-east)
    plant=(4.13, 0.70),                              # bird of paradise beside the sofa's south end
    plant_box=(3.80, 0.47, 4.43, 0.94),              # its foliage stays inside this plan box: off the slider approach (y>=0.46), 9 cm off the sofa arm, off the brick
    side19=(1.31, 1.60),                             # teak side table + clay table lamp between the two chairs: the corner's one light
    pendant_y=1.85,                                  # r8: 400 mm brass dome on the living beam (x 2.755) centred over the sandook / seating group; 1.58 m in plan from the lantern, 2.3 m from the curtain track
    pouf23=(2.80, 2.735),                             # madder-rust velvet drum pouf at the chest's north end
    pouf24=(2.86, 0.98),                             # teal pouf beside the planter's chair, clear of the chest
    rug11=(2.59, 1.87),
    arm13=(1.904, 2.52, math.radians(-19)),          # cane armchair: north, turned toward the chest
    foyer_plant=(3.05, 4.17, 0.55),                  # Foyer plant: beside the green wall, south of the entrance door's swing, out of the living corridor
)

def _clear_previous():
    for o in [o for o in bpy.data.objects if o.name.startswith(PFX) and o.parent is None]: _delete_tree(o)

def _safe(step, fn):
    """run one step; a failure is logged and the rest of the package (and the chain) carries on"""
    try:
        r = fn(); bpy.context.view_layer.update(); return r
    except Exception as e:
        import traceback
        LOG.setdefault('errors', []).append(dict(step=step, error=repr(e), trace=traceback.format_exc()[-1500:]))
        print(f'[v8_living] step {step!r} failed, skipped: {e!r}', flush=True)
        return None

def _swap(step, old, build, why):
    """build the replacement first; only when that succeeded is the old piece removed (never leaves the room without it)"""
    def run():
        new = build()
        if new is None: raise RuntimeError('builder returned nothing')
        _created(new)
        if old is not None: _remove(old, why)
        return new
    r = _safe(step, run)
    if r is None:                                                               # half-built pieces of a failed build are cleaned up
        for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith(PFX) and o.name not in LOG['created']]:
            try: _delete_tree(o)
            except Exception: pass
    return r

def apply(layout=None):
    lay = dict(LAYOUT, **(layout or {})); LOG.update(removed=[], moved=[], created=[], notes=[], gallery_bboxes={}, errors=[])
    _safe('clear previous run', _clear_previous)
    # --- 1. sofa
    old = _find('Living – Sofa #12', 'sofa')
    if old is not None:
        mn, mx = _hbounds(old)
        if mn is not None: LOG['notes'].append(f'old sofa {old.name} bounds {[round(v, 2) for v in mn]}..{[round(v, 2) for v in mx]}')
    x, y, r, w, d = lay['sofa']
    _swap('sofa', old, lambda: build_sofa((x, y), r, w, d), 'replaced by cream boucle sofa (client)')
    # --- 2. sandook replaces the marble round table; urli onto it
    t16 = _find('Living – Round table #16', None)
    if t16 is None:
        cands = [o for o in _roots() if 'round table' in o.name.lower() and _in_room(o) and any(sl.material and 'marble' in sl.material.name.lower() for c in _family(o) for sl in getattr(c, 'material_slots', []))]
        t16 = cands[0] if cands else None
    tx, ty, tr_ = lay['trunk']
    if _swap('sandook', t16, lambda: build_trunk((tx, ty), tr_), 'replaced by antique carved teak sandook (audit #22)') is not None:
        def urli():
            u = _find('Living – Urli #17', None)
            if u is not None: _move_xy(u, tx, ty, 'onto the sandook top (its table was replaced)', z=0.42 + 0.0005)
        _safe('urli', urli)
    # --- 3. lounge chair (v8_cane swaps it later)
    a14 = _find('Living – Armchair #14', 'armchair', mats=['leather'])
    lx, ly, lr = lay['lounge']
    _swap('lounge chair', a14, lambda: build_lounge((lx, ly), lr), 'replaced by teak + cane lounge chair (audit #24, no leather)')
    # --- 4. small moves / removals
    _safe('plant #22', lambda: _remove(_find('Living – Plant #22', None), 'duplicate potted_plant_01; its brick corner belongs to the client\'s driftwood lantern (v8_feature_light) and the sofa grows to 2.2 m'))
    def side_table():
        t19 = _find('Living – Round table #19', None); l20 = _find('Living – Table lamp #20', None)
        if t19 is None: return
        mn, mx = _hbounds(t19); c19 = ((mn.x + mx.x) / 2, (mn.y + mx.y) / 2)
        L2 = _near_light((c19[0], c19[1], 0.93), 0.4) if l20 is not None else None
        _move_xy(t19, *lay['side19'], 'cleared from the open slider half; now between the two chairs')
        if l20 is not None:
            mn2, mx2 = _hbounds(t19); _move_xy(l20, *lay['side19'], 'with its side table', z=mx2.z + 0.0005, lights=[L2])
    _safe('side table + lamp', side_table)
    def lamp_restyle():
        l20 = _find('Living – Table lamp #20', None)
        if l20 is None: return
        br = _mat_lamp_brass(); kh = _mat_khadi(); n = 0
        for c in _family(l20):
            for ms in getattr(c, 'material_slots', []):
                nm_ = ms.material.name.lower() if ms.material else ''
                if 'ceramic' in nm_: ms.link = 'OBJECT'; ms.material = br; n += 1
                elif 'shade' in nm_: ms.link = 'OBJECT'; ms.material = kh; n += 1
        mn, mx = _hbounds(l20); L2 = _near_light(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, 0.93), 0.5)
        if L2 is not None:
            L2.data.color = (1.0, 0.66, 0.36); L2.data.energy = 30.0
            try: L2.data.use_temperature = True; L2.data.temperature = 2700
            except Exception: pass
        LOG['moved'].append(dict(name=l20.name, why=f'blush ceramic base -> antique-brass gourd, white drum -> khadi shade with warm translucency ({n} slots, object-level); lamp 2700 K, 30 W', lights=[L2.name] if L2 else []))
    _safe('table lamp restyle', lamp_restyle)
    def floor_lamp():
        l21 = _find('Living – Floor lamp #21', None)
        if l21 is None: return
        mn, mx = _hbounds(l21); L3 = _near_light(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, 1.43), 0.4)
        _remove(l21, 'second cream-drum lamp crowding the chair corner (round-2 review); the table lamp is the corner light. Audit #29 (door jamb) resolved by removal')
        if L3 is not None: LOG['removed'].append(dict(name=L3.name, why='point light of the removed floor lamp')); bpy.data.objects.remove(L3, do_unlink=True)
    _safe('floor lamp', floor_lamp)
    for nm, why in (('Living – Round table #15', 'small brass table no longer needed; the teal pouf takes its place by the lounge chair'),
                    ('Living – Round table #18', 'redundant low brass table next to the new coffee chest; it stood in the walkway along the slider')):
        _safe(nm, lambda nm=nm, why=why: _remove(_find(nm, None), why))
    def rug():
        rg = _find('Living – Rug #11', None)
        if rg is None: return
        _move_xy(rg, *lay['rug11'], 're-centred under the new seating group; basket-weave jute surface')
        jm = _mat_jute()
        for c in _family(rg):
            if c.type == 'MESH':
                for i, ms in enumerate(c.material_slots):
                    if ms.material and 'fringe' not in ms.material.name.lower(): c.material_slots[i].material = jm
    _safe('rug', rug)
    def arm13():
        a13 = _find('Living – Armchair #13', None)
        if a13 is not None: _move_xy(a13, lay['arm13'][0], lay['arm13'][1], 'moved north and turned toward the chest: >= 25 cm from the lounge chair', rot=lay['arm13'][2])
    _safe('armchair #13', arm13)
    for nm, kind, col_, key, why in (('Living – Pouf #23', 'drum', '#8a2e1a', 'pouf23', 'pumpkin mesh x3 in one sightline (review r3): solid madder-rust velvet drum pouf 50 x 40 with self piping'),
                                     ('Living – Pouf #24', 'bun', '#0e5f6a', 'pouf24', 'pumpkin mesh x3 in one sightline (review r3): low round peacock-teal velvet pouf 45 x 34, piped top seam, soft crown, covered button')):
        _swap('pouf ' + kind, _find(nm, None), lambda kind=kind, col_=col_, key=key: build_pouf(PFX + ('Pouf drum madder velvet' if kind == 'drum' else 'Pouf round teal velvet'), kind, lay[key], col_), why)
    # --- 5. pendant over the sandook, in antique brass
    def pendant():
        pd = _find('Living – Ceiling pendant', None); nb = 0
        if pd is None: return
        br = _mat_brass()
        for c in _family(pd):
            for ms in getattr(c, 'material_slots', []):
                if ms.material and 'black' in ms.material.name.lower(): ms.link = 'OBJECT'; ms.material = br; nb += 1
        mn, mx = _hbounds(pd); dy = lay['pendant_y'] - (mn.y + mx.y) / 2; Lp = _near_light(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, 2.13), 0.5)
        pd.location.y += dy
        if Lp is not None and Lp.parent is None: Lp.location.y += dy
        bpy.context.view_layer.update(); mn2, mx2 = _hbounds(pd)
        LOG['moved'].append(dict(name=pd.name, why=f'canopy / rod / cord in antique brass ({nb} slots, object-level); slid {dy:+.2f} m along the living beam to y {lay["pendant_y"]:.2f} (centred over the sandook and the seating group, {math.hypot(2.755 - 3.94, lay["pendant_y"] - 0.80):.2f} m in plan from the brick-corner lantern at (3.94, 0.80), 2.3 m from the curtain track at y -0.44), bottom {mn2.z:.2f} m', lights=[Lp.name] if Lp else []))
    _safe('pendant', pendant)
    # --- 5b. (feature_light r4 decision) the 0.6 m cream paper dome competed with the driftwood paper lantern: swap it for a 400 mm antique-brass dome
    def brass_dome():
        pd = _find('Living – Ceiling pendant', None)
        if pd is None: raise RuntimeError('living pendant not found')
        domes = [c for c in _family(pd) if c.type == 'MESH' and ('dome' in c.name.lower() or 'shade' in c.name.lower())]
        if not domes: raise RuntimeError('pendant dome mesh not found')
        P = np.concatenate([np.array([c.matrix_world @ v.co for v in c.data.vertices]) for c in domes]); cx, cy = (P[:, 0].min() + P[:, 0].max()) / 2, (P[:, 1].min() + P[:, 1].max()) / 2; ztop = P[:, 2].max()
        R, Hd = 0.20, 0.165
        outer = [(R * math.cos(math.pi / 2 * k / 12) ** 0.85 + 0.0015, Hd * math.sin(math.pi / 2 * k / 12)) for k in range(13)]
        outer[-1] = (0.0, Hd + 0.0015)
        inner = [(max(0.0, r_ - 0.003), max(0.0, z_ - 0.003)) for r_, z_ in outer]
        ob = _lathe_obj(PFX + 'Brass dome_outer', [(R + 0.0015, -0.002)] + outer[1:], _mat_lamp_brass(), segs=96, cap_bot=False)
        lin = bpy.data.materials.get(PFX + 'brass dome inside') or _mat_copy([], PFX + 'brass dome inside', fallback=('#d8c49a', 0.45, 0.6))
        ib = _lathe_obj(PFX + 'Brass dome_inner', inner, lin, segs=96, cap_bot=False, cap_top=False)
        for f in ib.data.polygons: f.flip()
        rim = []; _add_torus(rim, R + 0.0005, 0.0035, (0, 0, -0.001), segs=96, rsegs=8); ro = _mesh_obj(PFX + 'Brass dome_rim', _merge(rim), _mat_lamp_brass(), 60)
        dm = bpy.data.materials.get(PFX + 'opal diffuser 2700K')
        if dm is None:
            dm = bpy.data.materials.new(PFX + 'opal diffuser 2700K'); dm.use_nodes = True; pz = _principled(dm)
            pz.inputs['Base Color'].default_value = (*_srgb2lin('#efe4cf'), 1); pz.inputs['Roughness'].default_value = 0.5
            pz.inputs['Emission Color'].default_value = (1.0, 0.72, 0.45, 1); pz.inputs['Emission Strength'].default_value = 2.5
            if 'Transmission Weight' in pz.inputs: pz.inputs['Transmission Weight'].default_value = 0.7
        df = []; _add_cyl(df, R - 0.012, R - 0.012, 0.004, (0, 0, 0.03), segs=64); do = _mesh_obj(PFX + 'Brass dome_opal diffuser', _merge(df), dm, 30)
        root = _root(PFX + 'Brass dome pendant (400 mm, antique brass, 2700 K)'); _parent(root, ob, ib, ro, do)
        root.location = (cx, cy, ztop - Hd - 0.0015)
        try: do.visible_glossy = False
        except Exception: pass
        Lp = _near_light((cx, cy, ztop - 0.3), 0.6)
        if Lp is not None:
            Lp.location = (cx, cy, ztop - Hd - 0.03)                         # just below the rim: not trapped by the dome, keeps its room energy
            try: Lp.data.shadow_soft_size = 0.05; Lp.data.use_temperature = True; Lp.data.temperature = 2700
            except Exception: pass
            try: Lp.visible_glossy = False
            except Exception: pass
        Pall = np.concatenate([np.array([c.matrix_world @ v.co for v in c.data.vertices]) for c in _family(pd) if c.type == 'MESH']); zc = Pall[:, 2].max() - 0.004   # canopy stops 4 mm under the beam soffit
        rp = []; _add_cyl(rp, 0.005, 0.005, zc - ztop + 0.002, (0, 0, (zc + ztop) / 2 - ztop + Hd + 0.0015), segs=12); _add_cyl(rp, 0.045, 0.045, 0.015, (0, 0, zc - 0.0075 - ztop + Hd + 0.0015), segs=32)
        rpo = _mesh_obj(PFX + 'Brass dome_rod and canopy', _merge(rp), _mat_lamp_brass(), 40); _parent(root, rpo)
        domes = [c for c in _family(pd) if c.type == 'MESH']                   # the whole old fitting (shade, rod, canopy) goes: one fitting at this point
        for c in domes:
            c.hide_render = True; c.hide_viewport = True
            LOG['removed'].append(dict(name=c.name, why='cream paper dome competed with the driftwood paper lantern (feature_light r4): hidden, replaced by a 400 mm antique-brass dome'))
        LOG['notes'].append(f'pendant: 400 mm antique-brass dome (lamp brass outside, light brass inside, opal diffuser 2700 K) at ({cx:.3f}, {cy:.3f}), rim z {ztop - Hd:.3f}, '
                            f'same beam-mounted canopy and rod; lamp {Lp.name if Lp else "-"} ({Lp.data.energy if Lp else 0:.0f} W) 2700 K inside; the driftwood lantern stays the statement light')
        return root
    _swap('brass dome', None, brass_dome, '')
    # --- 6. slider glass + glossy-hidden point lamps (no 'moons' in the glass)
    def glass():
        gm = None; ng = 0
        for o in bpy.data.objects:
            if o.type == 'MESH' and 'Sliding door Living – Deck' in o.name and 'panel' in o.name:        # v5 name or the v8_wallfix rebuild
                for ms in o.material_slots:
                    if ms.material and 'glass' in ms.material.name.lower() and 'gasket' not in ms.material.name.lower():
                        if gm is None:
                            gm = ms.material.copy(); gm.name = PFX + 'slider glass low-reflect'
                            pg = next((n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                            if pg is not None:
                                if 'IOR' in pg.inputs: pg.inputs['IOR'].default_value = 1.2
                                if 'Specular IOR Level' in pg.inputs: pg.inputs['Specular IOR Level'].default_value = 0.5
                            out_ = next((n for n in gm.node_tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.inputs['Surface'].links), None)
                            if out_ is not None:                                # thin glass: 85 % pass-through, so reflections cap at ~0.08
                                src_ = out_.inputs['Surface'].links[0].from_socket; tp = gm.node_tree.nodes.new('ShaderNodeBsdfTransparent'); mx_ = gm.node_tree.nodes.new('ShaderNodeMixShader')
                                mx_.inputs[0].default_value = 0.85; gm.node_tree.links.new(src_, mx_.inputs[1]); gm.node_tree.links.new(tp.outputs[0], mx_.inputs[2]); gm.node_tree.links.new(mx_.outputs[0], out_.inputs['Surface'])
                        ms.link = 'OBJECT'; ms.material = gm; ng += 1
        if ng: LOG['notes'].append(f'living slider panes: object-level thin-glass copy (IOR 1.2 mixed 0.85 with transparent, {ng} slots): reflections of the lights fall to a faint ghost')
        hid = []
        for nm in ('Foyer – Light', 'Lamp 1', 'Living – Light', 'Lamp 0', 'Lamp 4', 'Lamp 5', 'Lamp 6', 'Lamp 9', 'Lamp 10'):
            o = bpy.data.objects.get(nm)
            if o is not None and o.type == 'LIGHT':
                try: o.visible_glossy = False; hid.append(nm)
                except Exception: pass
        for o in bpy.data.objects:                                              # r8: the twin beam downlights were the double blob in the slider sky
            if o.type == 'LIGHT' and o.name.startswith(('Living – beam downlight', 'Kitchen – beam spot')):
                try: o.visible_glossy = False; hid.append(o.name)
                except Exception: pass
        for o in bpy.data.objects:                                              # glowing shades / bulbs that ghosted in the glass and the mirror
            if o.type == 'MESH' and ((o.name.startswith('Living – Ceiling pendant') and ('dome' in o.name or 'shade' in o.name)) or o.name.startswith('Foyer – Pendant lamp #10 bulb')
                                     or (o.name.startswith('Kitchen – globe pendant') and 'globe' in o.name)
                                     or o.name.startswith(('Living – beam downlight', 'Kitchen – beam spot')) or (o.name.startswith('Kitchen – Pendant') and 'bulb' in o.name) or (o.name.startswith(('Dining – Pendant lamp', 'Foyer – Table lamp')) and 'bulb' in o.name)):
                try: o.visible_glossy = False; hid.append(o.name)
                except Exception: pass
        if hid: LOG['notes'].append(f'glossy visibility off for {hid} (they showed as moons in the living slider glass / mirror)')
        warm = None; nw = 0
        for o in bpy.data.objects:
            if o.type == 'MESH' and o.name.startswith('Kitchen – globe pendant') and 'globe' in o.name:
                for ms in o.material_slots:
                    if ms.material and 'opal' in ms.material.name.lower():
                        if warm is None:
                            warm = ms.material.copy(); warm.name = PFX + 'opal globe warm 2700K'
                            for n in warm.node_tree.nodes:
                                if n.type == 'EMISSION': n.inputs['Color'].default_value = (1.0, 0.70, 0.42, 1); n.inputs['Strength'].default_value *= 0.6
                                if n.type == 'BSDF_PRINCIPLED' and 'Emission Color' in n.inputs:
                                    n.inputs['Emission Color'].default_value = (1.0, 0.70, 0.42, 1); n.inputs['Emission Strength'].default_value *= 0.6
                        ms.link = 'OBJECT'; ms.material = warm; nw += 1
        if nw: LOG['notes'].append(f'kitchen opal globe (reflected in the living mirror) warmed to 2700 K emission and dimmed 40 % via an object-level copy ({nw} slots)')
    _safe('slider glass / glossy lamps', glass)
    def foyer_plant():
        fp = _find('Foyer – Plant #9', None)
        if fp is None: return
        fx, fy, fs = lay['foyer_plant']; fp.scale = fp.scale * fs; bpy.context.view_layer.update()
        _move_xy(fp, fx, fy, f'out of the living corridor and the entrance-door swing (hinge y 5.27, radius 0.94); scaled x{fs}')
    _safe('foyer plant', foyer_plant)
    _safe('gallery', lambda: fix_gallery(sofa_cy=lay['sofa'][1]))
    _swap('picture light', None, build_picture_light, '')
    LOG['notes'] += [
        'COLOUR (client: colour and clash of colours): hero colours rust #a4462a, peacock teal #0f6f74, mustard #d6a31c on the warm base (cream sofa, brick, teak, brass). '
        'Rust: kantha cushion, velvet drum pouf, kalamkari madder, rug border, lumbar ink. Teal: dabu cushion, throw, round velvet pouf, rug band. Mustard: lumbar, throw stripes, rug pin-stripe, block-print panel, kalamkari ochre.',
        'PRINTS: the sofa and both poufs are solid velvet. The living room\'s one patterned hero is the ikat lumbar on v8_cane\'s barrel lounge chairs (coordinator decision). '
        'Accents: 55 cm rust kantha (geometric quilting ridges + raised running stitch), 50 cm teal dabu buti with resist crackle, 35x55 mustard bagru sprig lumbar, teal handloom throw; kalamkari tree of life on the wall.',
        'COORDINATION v8_feature_light (applied after this package): floor lamp removed, the chair corner keeps only table lamp #20; no plant, art or sconce south of y 1.18 on the brick; nothing above 1.5 m in the lantern corner.',
        'COORDINATION v8_cane (applied after this package): no other cane/rattan/woven pieces are added; the placeholder lounge chair keeps centre (1.95, 1.15), rot 137 deg, for the swap. Teal pouf #24 is placed clear of the barrel chairs.',
        'PREVIEWS: chain v5 + v7_dining_ceiling + v8_living + v8_cane, camera white balance 3500 K (STYLE.md grade), albedos at true colour.',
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
    _safe('apply', apply); print(json.dumps(LOG, indent=1, ensure_ascii=False))
    write_log()
    bpy.ops.file.pack_all() if False else None
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(argv[1]), compress=True)
    print('saved', argv[1])
