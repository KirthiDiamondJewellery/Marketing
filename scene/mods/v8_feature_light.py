"""v8 FEATURE LIGHT: the client's own driftwood + paper lantern (references/client/driftwood-pendant-ref.jpg), hung in the living-room
BRICK CORNER at the south end of the sofa, against the exposed-brick gallery wall (client's choice, Dec 4, via the coordinator).

    python3 v8_feature_light.py <in.blend> <out.blend> [spot]   # opens in.blend, apply(), check(), writes v8_feature_light.json, saves out.blend
    import v8_feature_light; v8_feature_light.apply(log=print)    # on whatever blend is open; returns the report dict (then check(rep))

Runs after v7_dining_ceiling, v8_living and v8_cane; it uses no furniture mesh (furniture only enters the clearance report).
Idempotent: everything named 'v8_feature_light ...' (objects, meshes, lights, materials) is removed and rebuilt on every run.

PLACEMENT (spot 'brick', the default; verified in the blend, see renders/v8-previews/feature_light/PLACEMENT.md)
  * Hang point x 3.94, y 0.80 (plan px 1445, 977): over the corner plant / sofa-end zone, shade 0.27 m off the brick (x 4.467).
  * Support, decided at apply time: a beam / rafter (name contains beam / rafter / joist / purlin, or the 'Beam teak aged' material)
    directly over the hang point -> hang from its underside (antique-brass rose + eye); else two parallel rafters either side of it
    (<= 0.75 m apart, the v7 beam ceiling's rafters 09 / 10 here) -> a teak noggin in the rafter section bridging them; else an
    antique-brass ceiling canopy (dia 150 mm) on the soffit.
  * Shade tip at 1.77 m (over furniture); the root tendrils trail back to 4 cm off the brick; nothing below 2.0 m over the slider walkway;
    0.12 m of air under the nearest rafter.
  * Branch face looks to azimuth 190 deg (west, into the room). Gallery art on the brick directly behind the lantern is removed (logged).
  * Corner plant: Plant #22 (removed by the decor package anyway) is replaced by the package's own rubber plant in a glazed petrol pot.
  * The living dome pendant moves along its beam to y 2.15 (over the sandook) and is raised to a semi-flush fitting (review r1).
  * Floor lamp #21 by the lounge chair is KEPT (spot 'lounge', the superseded first proposal, removed it and used a teak rafter stub).
"""
import bpy, bmesh, math, os, sys, json, random
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)

PFX = 'v8_feature_light '
TAG = 'v8_feature_light'

# ---------------------------------------------------------------------------------------------------------------- parameters
BRICK_X = 4.467                         # face of the exposed brick on the living room's east wall
SPOTS = {
    # CLIENT'S CHOICE (Dec 4, via coordinator): the brick corner at the south end of the sofa, against the exposed-brick gallery wall.
    # Shade >= 0.25 m off the brick, over the sofa end / plant zone (not the slider walkway), roots trailing toward the brick, hung
    # from a beam/rafter if one is over the point at apply time, else from an antique-brass ceiling canopy. Floor lamp #21 stays.
    # The gallery art directly behind the lantern is removed so the brick is plain behind it.
    'brick':  dict(xy=(3.94, 0.80), face_deg=215.0, z_bot=1.62, snap_rafter=False, fallback='canopy', remove_floor_lamp=False,
                   wall_x=BRICK_X, clear_art=True, dome=dict(name='Living – Ceiling pendant', xy=(2.80, 2.15), cord_left=0.06),
                   plant=dict(xy=(4.10, 0.70), top=1.10, replaces='Living – Plant #22'),
                   dim=dict(spots=(), spot_factor=1.0, dome_light='Living – Light', dome_watts=6.0)),
    # first proposal (superseded): lounge-chair corner, stub on the dining rafter 02 line, replaces floor lamp #21
    'lounge': dict(xy=(1.27, 0.80), face_deg=66.0, z_bot=1.80, snap_rafter=True, fallback='stub', remove_floor_lamp=True,
                   wall_x=None, clear_art=False),
}
SPOT = 'brick'
SHADE_H, SHADE_R = 0.74, 0.255          # paper shade height / widest radius (photo: ~0.5 x 0.75)
N_RIBS, TWIST = 9, 1.95                 # cane ribs and their spiral twist top->bottom (rad, ~112 deg as in the photo)
RIB_R = 0.0055                          # split-cane rib radius (ribs stand ~3 mm proud of the puffed paper)
BR_SCALE = 1.25                                                                                    # driftwood radius scale on the photo-measured radii
UPPER_SWING = -22.0  # r6: upper limb swung 22 deg about the cord axis toward the 01 camera (sign by projection: 208 px vs 164 px of limb in 01)
STUB_W, STUB_D, BEVEL = 0.10, 0.14, 0.012   # = v7 rafter section and bevel
TAIL = 0.22                             # stub length beyond the hang point
LIGHT_W, LIGHT_K = 12.0, 2700.0   # ~800 lm-equivalent         # point light inside the shade (tuned so the paper glows like a ~40 W-equivalent lamp)
LOG = print

# photo (references/client/driftwood-pendant-ref.jpg, 735 x 1012 px) -> lantern frame. Shade top centre at px (385, 180), shade
# 375 px wide x 510 px tall. u = photo right, z = up (m, origin at the shade top); w (toward the viewer) is solved in 3D.
PX0 = (385.0, 180.0)
SU, SZ = SHADE_R / 187.5, SHADE_H / 510.0
BRANCH_PX = [  # main limb: knobbed tip top-left -> over the shade top -> right shoulder -> down the right side -> across the front -> fork
    # (the upswept tip is ~55 px flatter than the photo so it keeps >= 0.1 m of air under the beam-ceiling rafters)
    # r5: the tip turned ~20 deg down and tapering to ~17 mm (first three points)
    (89, 250, 0.0068), (114, 231, 0.013), (143, 206, 0.021), (180, 178, 0.026), (236, 155, 0.027), (300, 166, 0.026), (352, 166, 0.026),
    (410, 160, 0.025), (470, 160, 0.026), (520, 172, 0.027), (560, 186, 0.030), (580, 205, 0.031), (588, 245, 0.029),
    (584, 300, 0.028), (574, 360, 0.027), (560, 420, 0.026), (550, 478, 0.025), (505, 528, 0.024), (458, 572, 0.023),
    (418, 612, 0.022), (386, 652, 0.021), (362, 698, 0.020), (348, 738, 0.019)]
ROOT_A_PX = [(352, 728, 0.016), (322, 752, 0.013), (290, 774, 0.011), (262, 792, 0.010), (240, 803, 0.010)]
ROOT_B_PX = [(350, 732, 0.016), (353, 782, 0.014), (348, 832, 0.012), (332, 880, 0.010), (306, 924, 0.008), (276, 956, 0.007),
             (246, 974, 0.006)]
CURL_PX = [(366, 742), (358, 750), (347, 750), (335, 752), (324, 738), (318, 708), (318, 672), (323, 645), (330, 631)]   # a tight loop close to the fork (kept clear of the gallery on screen)
KNOTS = [(6, 0.25), (10, 0.30), (12, 0.45), (17, 0.25), (22, 0.35)]   # last one: knobbly fork joint   # (index into BRANCH_PX, bulge as a fraction of the radius)


# ---------------------------------------------------------------------------------------------------------------- small helpers
def _srgb(h):
    h = h.lstrip('#'); v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v) + (1.0,)


def _coll():
    c = bpy.data.collections.get('Living')
    if c is None:
        c = bpy.data.collections.get(PFX.strip())
        if c is None: c = bpy.data.collections.new(PFX.strip()); bpy.context.scene.collection.children.link(c)
    return c


def _obj(name, bm, mat, smooth=True, parent=None, coll=None):
    me = bpy.data.meshes.new(PFX + name); bm.to_mesh(me); bm.free()
    if isinstance(mat, (list, tuple)):
        for m in mat: me.materials.append(m)
    else: me.materials.append(mat)
    for p in me.polygons: p.use_smooth = smooth
    o = bpy.data.objects.new(PFX + name, me); (coll or _coll()).objects.link(o)
    o[TAG] = 1
    if parent is not None: o.parent = parent
    return o


def _wbounds(objs):
    ps = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    if not ps: return None, None
    return Vector([min(p[i] for p in ps) for i in range(3)]), Vector([max(p[i] for p in ps) for i in range(3)])


def _fam(o): return [o] + list(o.children_recursive)


def _vbounds(objs):
    ps = [o.matrix_world @ v.co for o in objs if o.type == 'MESH' for v in o.data.vertices]
    return Vector([min(p[i] for p in ps) for i in range(3)]), Vector([max(p[i] for p in ps) for i in range(3)])


def _si(n, name, typ='RGBA'):
    return next(s for s in n.inputs if s.name == name and s.type == typ)


def _so(n, typ='RGBA'):
    return next(s for s in n.outputs if s.type == typ)


# ---------------------------------------------------------------------------------------------------------------- materials
def _nodes(m):
    m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); return nt, nt.nodes.new, nt.links.new, out


def mat_paper():
    """hand-made kozo/unryu paper: translucent warm membrane, cloudy thickness + long fibre strands that read against the glow"""
    m = bpy.data.materials.new(PFX + 'handmade paper'); nt, N, L, out = _nodes(m)
    tc = N('ShaderNodeTexCoord')
    cloud = N('ShaderNodeTexNoise'); cloud.inputs['Scale'].default_value = 3.2; cloud.inputs['Detail'].default_value = 3.0
    cloud.inputs['Roughness'].default_value = 0.45; L(tc.outputs['Object'], cloud.inputs['Vector'])
    fib = []   # long kozo strands: anisotropic noise stretched ~5x along the shade's height (strands ~1 cm wide, 3-8 cm long)
    for k, (rot, sc) in enumerate((((0.0, 0.0, 0.0), (95, 95, 18)), ((0.0, 0.35, 0.6), (80, 80, 14)), ((0.25, -0.3, 1.9), (110, 110, 22)))):
        mp = N('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = rot; mp.inputs['Scale'].default_value = sc
        L(tc.outputs['Object'], mp.inputs['Vector'])
        wv = N('ShaderNodeTexNoise'); wv.inputs['Scale'].default_value = 1.0; wv.inputs['Detail'].default_value = 3.0
        wv.inputs['Roughness'].default_value = 0.5; wv.inputs['Distortion'].default_value = 0.25 + 0.1 * k
        L(mp.outputs['Vector'], wv.inputs['Vector'])
        r = N('ShaderNodeMapRange'); r.inputs['From Min'].default_value = 0.60; r.inputs['From Max'].default_value = 0.78
        L(wv.outputs['Fac'], r.inputs['Value']); fib.append(r)
    mx1 = N('ShaderNodeMath'); mx1.operation = 'MAXIMUM'; L(fib[0].outputs[0], mx1.inputs[0]); L(fib[1].outputs[0], mx1.inputs[1])
    mx2 = N('ShaderNodeMath'); mx2.operation = 'MAXIMUM'; L(mx1.outputs[0], mx2.inputs[0]); L(fib[2].outputs[0], mx2.inputs[1])
    # layered paper build-up at the collar and toward the tip (object z: 0 at the top pole, -SHADE_H at the tip)
    sxyz = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sxyz.inputs[0])
    topb = N('ShaderNodeMapRange'); topb.inputs['From Min'].default_value = -0.19; topb.inputs['From Max'].default_value = 0.0
    topb.inputs['To Min'].default_value = 0.0; topb.inputs['To Max'].default_value = 2.2; L(sxyz.outputs['Z'], topb.inputs['Value'])
    tipb = N('ShaderNodeMapRange'); tipb.inputs['From Min'].default_value = -0.52; tipb.inputs['From Max'].default_value = -SHADE_H
    tipb.inputs['To Min'].default_value = 0.0; tipb.inputs['To Max'].default_value = 2.6; L(sxyz.outputs['Z'], tipb.inputs['Value'])
    pole = N('ShaderNodeMath'); pole.operation = 'ADD'; L(topb.outputs[0], pole.inputs[0]); L(tipb.outputs[0], pole.inputs[1])
    # thickness = cloud (0.55..1.25) + fibres (+0.6)
    cr = N('ShaderNodeMapRange'); cr.inputs['To Min'].default_value = 0.45; cr.inputs['To Max'].default_value = 1.4; L(cloud.outputs['Fac'], cr.inputs['Value'])
    fm0 = N('ShaderNodeMath'); fm0.operation = 'MULTIPLY_ADD'; fm0.inputs[1].default_value = 1.7
    L(mx2.outputs[0], fm0.inputs[0]); L(cr.outputs[0], fm0.inputs[2])
    fm = N('ShaderNodeMath'); fm.operation = 'ADD'; L(fm0.outputs[0], fm.inputs[0]); L(pole.outputs[0], fm.inputs[1])
    # transmission colour falls with thickness; reflectance colour darkens slightly with thickness
    tr = N('ShaderNodeMapRange'); tr.inputs['From Min'].default_value = 0.45; tr.inputs['From Max'].default_value = 4.0
    tr.inputs['To Min'].default_value = 1.0; tr.inputs['To Max'].default_value = 0.30; L(fm.outputs[0], tr.inputs['Value'])
    # transmission: pale peach where thin -> deep amber where thick, and darker (density) with thickness
    amb = N('ShaderNodeMix'); amb.data_type = 'RGBA'; _si(amb, 'A').default_value = _srgb('#f6d2a8'); _si(amb, 'B').default_value = _srgb('#e09a55')
    ar = N('ShaderNodeMapRange'); ar.inputs['From Min'].default_value = 0.7; ar.inputs['From Max'].default_value = 2.4; L(fm.outputs[0], ar.inputs['Value'])
    L(ar.outputs[0], amb.inputs[0])
    tcol = N('ShaderNodeMix'); tcol.data_type = 'RGBA'; tcol.blend_type = 'MULTIPLY'; tcol.inputs['Factor'].default_value = 1.0
    L(_so(amb), _si(tcol, 'A')); L(tr.outputs[0], _si(tcol, 'B'))
    dcol = N('ShaderNodeMix'); dcol.data_type = 'RGBA'; _si(dcol, 'A').default_value = _srgb('#e9d9bf'); _si(dcol, 'B').default_value = _srgb('#c9ae88')
    dr = N('ShaderNodeMapRange'); dr.inputs['From Min'].default_value = 0.6; dr.inputs['From Max'].default_value = 1.85
    L(fm.outputs[0], dr.inputs['Value']); L(dr.outputs[0], dcol.inputs[0])
    lw = N('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35            # soft radial falloff: brightest face-on
    fo = N('ShaderNodeMapRange'); fo.inputs['To Min'].default_value = 1.0; fo.inputs['To Max'].default_value = 0.62; L(lw.outputs['Facing'], fo.inputs['Value'])
    tc2 = N('ShaderNodeMix'); tc2.data_type = 'RGBA'; tc2.blend_type = 'MULTIPLY'; tc2.inputs[0].default_value = 1.0
    L(_so(tcol), _si(tc2, 'A')); cmb = N('ShaderNodeCombineColor'); L(fo.outputs[0], cmb.inputs[0]); L(fo.outputs[0], cmb.inputs[1]); L(fo.outputs[0], cmb.inputs[2])
    L(cmb.outputs[0], _si(tc2, 'B'))
    trn = N('ShaderNodeBsdfTranslucent'); L(_so(tc2), trn.inputs['Color'])
    dif = N('ShaderNodeBsdfDiffuse'); dif.inputs['Roughness'].default_value = 1.0; L(_so(dcol), dif.inputs['Color'])
    bump = N('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.45; bump.inputs['Distance'].default_value = 0.0008
    L(fm.outputs[0], bump.inputs['Height']); L(bump.outputs['Normal'], dif.inputs['Normal'])
    mix = N('ShaderNodeMixShader'); mix.inputs[0].default_value = 0.62
    L(dif.outputs[0], mix.inputs[1]); L(trn.outputs[0], mix.inputs[2]); L(mix.outputs[0], out.inputs['Surface'])
    return m


def mat_cane(name='cane', c0='#5e4630', c1='#7a5a3a', stria=False):
    """split rattan cane: honey, satin skin, fine lengthwise streaks (UV u runs along the length)"""
    m = bpy.data.materials.new(PFX + name); nt, N, L, out = _nodes(m)
    p = N('ShaderNodeBsdfPrincipled'); L(p.outputs[0], out.inputs['Surface'])
    uv = N('ShaderNodeUVMap'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = ((1.5, 260.0, 1.0) if stria else (3.0, 90.0, 1.0)); L(uv.outputs[0], mp.inputs['Vector'])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 4.0; nz.inputs['Detail'].default_value = 6.0; L(mp.outputs[0], nz.inputs['Vector'])
    cr = N('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = _srgb(c0); cr.color_ramp.elements[1].color = _srgb(c1)
    L(nz.outputs['Fac'], cr.inputs['Fac']); L(cr.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.42; p.inputs['Coat Weight'].default_value = 0.15
    bump = N('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.2; L(nz.outputs['Fac'], bump.inputs['Height']); L(bump.outputs[0], p.inputs['Normal'])
    return m


def mat_driftwood(name='driftwood bleached', lift=1.0, end_dark=False):
    """bleached silver-grey driftwood: lengthwise grain streaks and checks (UV u = length), greyer/whiter blotches, darker cracks"""
    m = bpy.data.materials.new(PFX + name); nt, N, L, out = _nodes(m)
    p = N('ShaderNodeBsdfPrincipled'); L(p.outputs[0], out.inputs['Surface'])
    uv = N('ShaderNodeUVMap')
    mg = N('ShaderNodeMapping'); mg.inputs['Scale'].default_value = (1.2, 22.0, 1.0); L(uv.outputs[0], mg.inputs['Vector'])
    grain = N('ShaderNodeTexNoise'); grain.inputs['Scale'].default_value = 3.0; grain.inputs['Detail'].default_value = 10.0
    grain.inputs['Roughness'].default_value = 0.7; grain.inputs['Distortion'].default_value = 0.4; L(mg.outputs[0], grain.inputs['Vector'])
    tc = N('ShaderNodeTexCoord')
    blot = N('ShaderNodeTexNoise'); blot.inputs['Scale'].default_value = 7.0; blot.inputs['Detail'].default_value = 4.0; L(tc.outputs['Object'], blot.inputs['Vector'])
    mc = N('ShaderNodeMapping'); mc.inputs['Scale'].default_value = (0.8, 30.0, 1.0); L(uv.outputs[0], mc.inputs['Vector'])
    crack = N('ShaderNodeTexVoronoi'); crack.feature = 'DISTANCE_TO_EDGE'; crack.inputs['Scale'].default_value = 2.2; L(mc.outputs[0], crack.inputs['Vector'])
    ck = N('ShaderNodeMapRange'); ck.inputs['From Min'].default_value = 0.0; ck.inputs['From Max'].default_value = 0.085
    ck.inputs['To Min'].default_value = 1.0; ck.inputs['To Max'].default_value = 0.0; L(crack.outputs['Distance'], ck.inputs['Value'])
    cr = N('ShaderNodeValToRGB'); el = cr.color_ramp.elements
    el[0].position = 0.28; el[0].color = _srgb('#857c6f'); el[1].position = 0.8; el[1].color = _srgb('#d4ccbf')
    mid = el.new(0.52); mid.color = _srgb('#b9b1a3')
    L(grain.outputs['Fac'], cr.inputs['Fac'])
    tint = N('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'
    _si(tint, 'B').default_value = _srgb('#cfc3ae'); L(cr.outputs['Color'], _si(tint, 'A'))
    bm_ = N('ShaderNodeMapRange'); bm_.inputs['From Min'].default_value = 0.45; bm_.inputs['From Max'].default_value = 0.65
    bm_.inputs['To Max'].default_value = 0.55; L(blot.outputs['Fac'], bm_.inputs['Value']); L(bm_.outputs[0], tint.inputs[0])
    dark = N('ShaderNodeMix'); dark.data_type = 'RGBA'; _si(dark, 'B').default_value = _srgb('#4d463d')
    L(_so(tint), _si(dark, 'A'))
    ckf = N('ShaderNodeMath'); ckf.operation = 'MULTIPLY'; ckf.inputs[1].default_value = 0.95; L(ck.outputs[0], ckf.inputs[0]); L(ckf.outputs[0], dark.inputs[0])
    geo = N('ShaderNodeNewGeometry')                 # ridges bleach to silver, recesses weather darker (curvature mask)
    pr = N('ShaderNodeMapRange'); pr.inputs['From Min'].default_value = 0.47; pr.inputs['From Max'].default_value = 0.56
    L(geo.outputs['Pointiness'], pr.inputs['Value'])
    cv = N('ShaderNodeValToRGB'); cv.color_ramp.elements[0].color = _srgb('#8d8273'); cv.color_ramp.elements[1].color = _srgb('#cfc8bb')
    cv.color_ramp.elements[0].position = 0.15; cv.color_ramp.elements[1].position = 0.85; L(pr.outputs[0], cv.inputs['Fac'])
    ov = N('ShaderNodeMix'); ov.data_type = 'RGBA'; ov.blend_type = 'OVERLAY'; ov.inputs[0].default_value = 0.55
    L(_so(dark), _si(ov, 'A')); L(cv.outputs['Color'], _si(ov, 'B'))
    if lift != 1.0:
        lf = N('ShaderNodeMix'); lf.data_type = 'RGBA'; lf.blend_type = 'MULTIPLY'; lf.inputs[0].default_value = 1.0
        L(_so(ov), _si(lf, 'A')); _si(lf, 'B').default_value = (lift, lift, lift, 1.0); L(_so(lf), p.inputs['Base Color'])
    else:
        L(_so(ov), p.inputs['Base Color'])
    if end_dark:                                     # r5: root ends weather darker (lowest 40 % of the object, Generated z)
        src = p.inputs['Base Color'].links[0].from_socket
        sz = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], sz.inputs[0])
        er = N('ShaderNodeMapRange'); er.inputs['From Min'].default_value = 0.0; er.inputs['From Max'].default_value = 0.4
        er.inputs['To Min'].default_value = 0.62; er.inputs['To Max'].default_value = 1.0; L(sz.outputs['Z'], er.inputs['Value'])
        ed = N('ShaderNodeMix'); ed.data_type = 'RGBA'; ed.blend_type = 'MULTIPLY'; ed.inputs[0].default_value = 1.0
        L(src, _si(ed, 'A')); cc = N('ShaderNodeCombineColor'); [L(er.outputs[0], cc.inputs[i]) for i in range(3)]
        L(cc.outputs[0], _si(ed, 'B')); L(_so(ed), p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.86
    h = N('ShaderNodeMath'); h.operation = 'MULTIPLY_ADD'; h.inputs[1].default_value = -0.6; L(ck.outputs[0], h.inputs[0]); L(grain.outputs['Fac'], h.inputs[2])
    bump = N('ShaderNodeBump'); bump.inputs['Strength'].default_value = 1.4; bump.inputs['Distance'].default_value = 0.004
    L(h.outputs[0], bump.inputs['Height']); L(bump.outputs[0], p.inputs['Normal'])
    return m


def mat_cord():
    m = bpy.data.materials.new(PFX + 'twisted cotton cord'); nt, N, L, out = _nodes(m)
    p = N('ShaderNodeBsdfPrincipled'); L(p.outputs[0], out.inputs['Surface'])
    p.inputs['Base Color'].default_value = _srgb('#e8dcc4'); p.inputs['Roughness'].default_value = 0.9
    p.inputs['Sheen Weight'].default_value = 0.5; p.inputs['Sheen Tint'].default_value = _srgb('#f1e7d4')
    uv = N('ShaderNodeUVMap'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (60.0, 1.0, 1.0); L(uv.outputs[0], mp.inputs['Vector'])
    wv = N('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.inputs['Scale'].default_value = 1.0; wv.inputs['Distortion'].default_value = 1.5
    L(mp.outputs[0], wv.inputs['Vector'])
    bump = N('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.6; L(wv.outputs['Fac'], bump.inputs['Height']); L(bump.outputs[0], p.inputs['Normal'])
    return m


def mat_brass():
    for n in ('Antique brass', 'Decor brass aged', 'Master aged brass', 'v8_living antique brass'):
        if bpy.data.materials.get(n): return bpy.data.materials[n]
    m = bpy.data.materials.new('Antique brass'); nt, N, L, out = _nodes(m)
    p = N('ShaderNodeBsdfPrincipled'); L(p.outputs[0], out.inputs['Surface'])
    p.inputs['Base Color'].default_value = _srgb('#a07b3f'); p.inputs['Metallic'].default_value = 1.0; p.inputs['Roughness'].default_value = 0.42
    return m


# ---------------------------------------------------------------------------------------------------------------- geometry builders
def _catmull(pts, step=0.008):
    """Catmull-Rom resample of a list of (Vector, value) to ~step spacing (values interpolated linearly)"""
    P = [p for p, _ in pts]; V = [v for _, v in pts]; out = []
    for i in range(len(P) - 1):
        p0 = P[i - 1] if i > 0 else P[i] * 2 - P[i + 1]; p1, p2 = P[i], P[i + 1]
        p3 = P[i + 2] if i + 2 < len(P) else P[i + 1] * 2 - P[i]
        n = max(2, int((p2 - p1).length / step))
        for k in range(n):
            t = k / n; t2, t3 = t * t, t * t * t
            q = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            out.append((q, V[i] + (V[i + 1] - V[i]) * t))
    out.append((P[-1], V[-1]))
    return out


def _tube(bm, samples, sides, uvl, rnoise=None, cap0=True, cap1=True, tipk=0.7):
    """sweep a ring along samples [(point, radius)] with parallel-transport frames; rnoise(p, ang, s) -> radius factor.
    Rounded end caps. UV: u = arc length * 4 (along), v = angle / 2pi."""
    pts = [p for p, _ in samples]; n = len(pts)
    T = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
    ref = Vector((0, 0, 1)) if abs(T[0].z) < 0.9 else Vector((1, 0, 0))
    Nn = (ref - T[0] * ref.dot(T[0])).normalized(); frames = []
    for i in range(n):
        if i > 0:
            Nn = Nn - T[i] * Nn.dot(T[i])
            if Nn.length < 1e-8: Nn = T[i].orthogonal()
            Nn.normalize()
        frames.append((Nn.copy(), T[i].cross(Nn).normalized()))
    rings = []; s = 0.0; uvs = []
    for i, (p, r) in enumerate(samples):
        if i: s += (pts[i] - pts[i - 1]).length
        a_, b_ = frames[i]; ring = []
        for k in range(sides):
            ang = 2 * math.pi * k / sides; d = a_ * math.cos(ang) + b_ * math.sin(ang)
            f = rnoise(p, ang, s) if rnoise else 1.0
            ring.append(bm.verts.new(p + d * r * f))
        rings.append(ring); uvs.append(s)
    uv = bm.loops.layers.uv.verify()
    for i in range(n - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            f = bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
            for lp, (ii, kk) in zip(f.loops, ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k))):
                lp[uv].uv = (uvs[ii] * 4.0 * uvl, kk / sides)
    for end, cap in ((0, cap0), (n - 1, cap1)):
        if not cap: continue
        p, r = samples[end]; t = T[end] * (-1 if end == 0 else 1)
        c = bm.verts.new(p + t * r * tipk); ring = rings[end]
        for k in range(sides):
            k2 = (k + 1) % sides
            vs = (ring[k], ring[k2], c) if end == n - 1 else (ring[k2], ring[k], c)
            f = bm.faces.new(vs)
            for lp in f.loops: lp[uv].uv = (uvs[end] * 4.0 * uvl, 0.5)
    return rings


def shade_profile(t):
    """radius of the onion/teardrop at t (0 = top pole, 1 = bottom tip), widest (SHADE_R) ~31% down"""
    t = min(max(t, 0.0), 1.0)
    return SHADE_R * max(math.sin(math.pi * t ** 0.6), 0.0) ** 0.85


class Shade:
    """the hand-made shade in its local frame (origin = top pole, z down to -SHADE_H): irregular radius, gently leaning axis,
    spiral ribs, paper puffing out between the ribs"""
    def __init__(self, seed=7):
        rnd = random.Random(seed)
        self.base = [2 * math.pi * k / N_RIBS + rnd.uniform(-0.055, 0.055) for k in range(N_RIBS)]   # spacing +-8 %
        self.rw = [rnd.uniform(0.75, 1.2) for _ in range(N_RIBS)]                                     # rib width 2.5-4 mm look
        self.tw = [TWIST * rnd.uniform(0.94, 1.06) for _ in range(N_RIBS)]
        self.seed = seed

    def axis(self, t):   # hand-made: a slightly leaning, bowed axis
        return Vector((0.010 * math.sin(math.pi * t) + 0.004 * t, -0.006 * math.sin(math.pi * t * 0.8), -SHADE_H * t))

    def rad(self, t, phi):
        n = noise.noise(Vector((math.cos(phi) * 1.4, math.sin(phi) * 1.4, t * 2.6 + self.seed)))
        return shade_profile(t) * (1.0 + 0.022 * n)

    def rib_phi(self, k, t):
        g = t + 0.05 * math.sin(math.pi * t)          # rib spiral (slightly stronger in the middle)
        return self.base[k] + self.tw[k] * g

    def paper_point(self, t, phi):
        # where is phi between the ribs at this height?
        ph = [self.rib_phi(k, t) % (2 * math.pi) for k in range(N_RIBS)]
        order = sorted(range(N_RIBS), key=lambda k: ph[k]); a = phi % (2 * math.pi)
        lo = max((ph[k] for k in order if ph[k] <= a), default=ph[order[-1]] - 2 * math.pi)
        hi = min((ph[k] for k in order if ph[k] > a), default=ph[order[0]] + 2 * math.pi)
        u = (a - lo) / max(hi - lo, 1e-6)
        puff = math.sin(math.pi * min(max(t, 0), 1)) ** 0.5
        f = 0.988 + 0.034 * puff * math.sin(math.pi * u) ** 0.8
        r = self.rad(t, phi) * f
        return self.axis(t) + Vector((math.cos(phi) * r, math.sin(phi) * r, 0))

    def rib_point(self, k, t, out=0.0):
        phi = self.rib_phi(k, t); r = self.rad(t, phi) * 0.988 + out
        return self.axis(t) + Vector((math.cos(phi) * r, math.sin(phi) * r, 0))

    def clearance_push(self, p, need, k=1.05):
        """push a point (shade frame) out of the (axisymmetric, puff-inclusive) shade envelope so it is >= need from it"""
        best = None
        for i in range(0, 297):
            t = i / 296; c = self.axis(t); r = shade_profile(t) * k
            rd = Vector((p.x - c.x, p.y - c.y, 0))
            if rd.length < 1e-6: rd = Vector((1, 0, 0))
            q = c + rd.normalized() * r; d = (p - q).length
            if best is None or d < best[0]: best = (d, q, t)
        d, q, t = best
        inside = False
        if -SHADE_H < p.z < 0:
            tt = -p.z / SHADE_H; c = self.axis(tt)
            inside = Vector((p.x - c.x, p.y - c.y, 0)).length < shade_profile(tt) * k
        if d >= need and not inside: return p
        c = self.axis(t); nrm = (p - q)
        if inside or nrm.length < 1e-6: nrm = (q - c) if (q - c).length > 1e-6 else Vector((0, 0, 1))
        return q + nrm.normalized() * need


def build_shade(sh, paper, cane, parent):
    nu, nv = 168, 120
    bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
    top = bm.verts.new(sh.axis(0.0)); bot = bm.verts.new(sh.axis(1.0) + Vector((0, 0, -0.004)))
    rings = []
    for j in range(1, nv):
        t = j / nv; t = 0.5 - 0.5 * math.cos(math.pi * t)   # denser rings at both poles
        rings.append([bm.verts.new(sh.paper_point(t, 2 * math.pi * i / nu)) for i in range(nu)])
    for j in range(len(rings) - 1):
        for i in range(nu):
            i2 = (i + 1) % nu; f = bm.faces.new((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))
    for i in range(nu):
        i2 = (i + 1) % nu
        bm.faces.new((top, rings[0][i2], rings[0][i])); bm.faces.new((rings[-1][i], rings[-1][i2], bot))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    po = _obj('shade paper', bm, paper, parent=parent)
    # ribs + top collar + bottom knot (one object)
    bm = bmesh.new()
    for k in range(N_RIBS):
        sm = []
        for i in range(0, 161):
            t = 0.012 + (0.988 - 0.012) * (0.5 - 0.5 * math.cos(math.pi * i / 160))
            wob = 0.0012 * noise.noise(Vector((k * 3.1, t * 9.0, 0.5)))
            sm.append((sh.rib_point(k, t, out=RIB_R * 0.9 + wob), RIB_R * sh.rw[k] * (0.85 + 0.15 * math.sin(math.pi * t))))
        _tube(bm, sm, 8, 1.0)
    c0 = sh.axis(0.0)
    for zz, R in ((-0.006, 0.030), (-0.014, 0.036)):            # cane wraps of the top collar
        sm = [(c0 + Vector((math.cos(a) * R, math.sin(a) * R, zz)), 0.0045) for a in [2 * math.pi * i / 48 for i in range(49)]]
        _tube(bm, sm, 8, 1.0, cap0=False, cap1=False)
    tip = sh.axis(1.0)
    for i, (dz, R) in enumerate(((0.026, 0.012), (0.016, 0.010), (0.006, 0.007))):   # bound tip knot
        sm = [(tip + Vector((math.cos(a) * R, math.sin(a) * R, dz)), 0.004) for a in [2 * math.pi * j / 32 for j in range(33)]]
        _tube(bm, sm, 8, 1.0, cap0=False, cap1=False)
    ro = _obj('shade ribs', bm, cane, parent=parent)
    return po, ro


def _photo_pt(px, py):
    return (px - PX0[0]) * SU, -(py - PX0[1]) * SZ


def build_branch(sh, wood, cane, cord, parent, wall=None):
    """driftwood limb laid out from the photo in (u, z); depth w solved so it hooks over the top, runs down the side and crosses in
    front of the lower shade with ~4 mm clearance; then roots and a curled cane tendril"""
    rnd = random.Random(11)
    def place(px, py, r, w0):
        u, z = _photo_pt(px, py)
        p = Vector((u, -w0, z))         # shade frame: x = photo right (u), -y = toward the viewer (w), z up
        return p
    W0 = [0.15, 0.12, 0.08, 0.04, 0.0, -0.012, -0.034, -0.034, -0.02, -0.005, 0.012, 0.03, 0.05, 0.06, 0.06, 0.06, 0.06,
          0.06, 0.06, 0.06, 0.07, 0.08, 0.09]
    main = []
    for i_, ((px, py, r), w0) in enumerate(zip(BRANCH_PX, W0)):
        r = r * BR_SCALE; p = place(px, py, r, w0)
        # r6: only the upper limb (tip .. over the collar) swings about the cord axis toward the hero camera, fading out by point 8
        f_ = max(0.0, 1.0 - i_ / 8.0); a_ = math.radians(UPPER_SWING) * f_
        if f_ > 0: p = Vector((p.x * math.cos(a_) - p.y * math.sin(a_), p.x * math.sin(a_) + p.y * math.cos(a_), p.z))
        p = sh.clearance_push(p, r + 0.004); main.append((p, r))
    sm = _catmull(main, 0.008)
    sm = [(sh.clearance_push(p, r + 0.0035), r) for p, r in sm]
    # knots: bulges along the main limb
    knot_pts = [(main[i][0], f) for i, f in KNOTS]; tip_pt = sm[0][0]
    def drift(p, ang, s):
        n1 = noise.noise(p * 13.0 + Vector((3, 1, 2))); n2 = noise.noise(p * 41.0)
        groove = 0.05 * math.sin(7 * ang + 2.5 * noise.noise(p * 6.0))
        k = sum(f * math.exp(-((p - kp).length / 0.022) ** 2) * (0.6 + 0.4 * math.cos(ang * 2 + i)) for i, (kp, f) in enumerate(knot_pts))
        d_tip = (p - tip_pt).length                     # r6: last 50 mm flattened and twisted (broken wood, not a beak)
        fl = 1.0 if d_tip > 0.05 else (1.0 - 0.42 * (1 - d_tip / 0.05) * abs(math.sin(ang + 9.0 * d_tip)))
        return max(0.4, (1.0 + 0.14 * n1 + 0.05 * n2 + 1.3 * groove + k) * fl)
    bm = bmesh.new()
    _tube(bm, sm, 14, 1.0, rnoise=drift, tipk=0.12)
    # split, knobbly tip: two short diverging stubs out of the blunt end
    t0 = sm[0][0]; tdir = (sm[0][0] - sm[3][0]).normalized(); side = tdir.cross(Vector((0, 0, 1)))
    if side.length < 1e-4: side = Vector((0, 1, 0))
    side.normalize()
    # r5: splintered end, three irregular prongs (no rounded head), each tapering to a near point
    upv = side.cross(tdir).normalized()             # r6: three prongs, bases ~10 mm apart, unequal 40 / 25 / 15 mm
    for sgn, ln, up, off in ((0.40, 0.040, -0.12, (0.005, 0.000)), (-0.38, 0.025, -0.30, (-0.005, -0.003)), (0.02, 0.015, 0.25, (0.000, 0.006))):
        d = (tdir + side * sgn + Vector((0, 0, up))).normalized(); r0 = sm[0][1] * 0.5
        base = t0 - tdir * 0.008 + side * off[0] + upv * off[1]
        stub = [(base + d * (ln * k / 6) + side * (0.0015 * math.sin(3.1 * k + sgn * 7)), r0 * (1 - 0.85 * k / 6)) for k in range(7)]
        _tube(bm, stub, 6, 1.0, rnoise=lambda p, a, s_: max(0.45, 1.0 + 0.35 * noise.noise(p * 60.0) + 0.2 * math.sin(3 * a)), tipk=0.15)
    # roots: start inside the limb near the fork, trail below
    roots = ((ROOT_A_PX, 0.13), (ROOT_B_PX, 0.10)) if wall is None else ()
    bmR = bmesh.new()
    if wall is not None:                         # roots hang under gravity and splay toward the brick (review r2)
        Mw, Mi = wall['M'], wall['Mi']; fork = Mw @ main[-1][0]; wall['fork'] = [round(v, 3) for v in fork]
        # gravity drape (review r3): gentle for the first 40 %, then 55 deg below horizontal; splayed +-25 deg in plan; one kink each
        for L_, d0, d1, az, samp, kink, r0, r1 in ((0.38, 8.0, 52.0, 25.0, 0.035, 0.72, 0.0125, 0.0075),   # r5: 7 cm S, kink low
                                                     (0.34, 10.0, 54.0, -10.0, -0.024, 0.55, 0.0125, 0.0075)):  # r5: B 15 deg toward 04
            pts = []; p = fork.copy(); n = 24; ds = L_ / n
            lat = Vector((-math.sin(math.radians(az)), math.cos(math.radians(az)), 0))
            for k in range(n + 1):
                f = k / n
                if k:
                    g = 0.0 if f < 0.4 else min(1.0, (f - 0.4) / 0.15)        # turns down over 0.4-0.55, then steady
                    dn = math.radians(d0 + (d1 - d0) * g)
                    azk = az + (18.0 if f > kink else 0.0) * (1 if az > 0 else -1)   # the kink: a sharp change of heading
                    d = Vector((math.cos(math.radians(azk)) * math.cos(dn), math.sin(math.radians(azk)) * math.cos(dn), -math.sin(dn)))
                    p = p + d * ds
                q = p + lat * (samp * math.sin(2 * math.pi * f)) + Vector((0, 0, 0.012 * math.sin(3 * math.pi * f)))   # S in two planes
                q.x = min(q.x, wall['x_root'] - r1)
                pts.append((Mi @ q, r0 + (r1 - r0) * f))
            smr = _catmull(pts, 0.007)
            _tube(bmR, smr, 10, 1.0, rnoise=lambda p, a, s_: max(0.7, 1.0 + 0.15 * noise.noise(p * 22.0) + 0.04 * math.sin(5 * a)), tipk=0.8)
    for pxs, w_end in roots:
        pts = []
        for i, (px, py, r) in enumerate(pxs):
            r = r * BR_SCALE
            w0_ = -main[-1][0].y; w = w0_ + (w_end - w0_) * i / (len(pxs) - 1)
            p = place(px, py, r, w)
            if wall is not None:                     # roots trail back toward the brick: pull them in plan toward the wall line
                f = (i / (len(pxs) - 1)) ** 1.2; pw = wall['M'] @ p
                tx = wall['x'] - r
                if pw.x < tx: pw.x += (tx - pw.x) * f
                p = wall['Mi'] @ pw
            pts.append((sh.clearance_push(p, r + 0.004), r))
        smr = _catmull(pts, 0.007)
        _tube(bm, smr, 10, 1.0, rnoise=lambda p, a, s: max(0.6, 1.0 + 0.12 * noise.noise(p * 25.0) + 0.04 * math.sin(5 * a)), tipk=0.8)
    bo = _obj('driftwood branch', bm, wood, parent=parent)
    if len(bmR.verts): _obj('driftwood roots', bmR, mat_driftwood('driftwood roots (lighter)', lift=1.12, end_dark=True), parent=parent)
    else: bmR.free()
    # curled cane tendril (thin split cane), starting inside the limb by the fork
    pts = [(main[-2][0].lerp(main[-1][0], 0.6), 0.006)]
    for i, (px, py) in enumerate(CURL_PX[1:], 1):
        w = -main[-1][0].y + 0.01 - 0.10 * i / (len(CURL_PX) - 1)
        pts.append((sh.clearance_push(place(px, py, 0.004, w), 0.010), 0.006))
    bm = bmesh.new(); _tube(bm, _catmull(pts, 0.006), 8, 1.0, tipk=0.6)
    for k in range(5):                                            # 5 tight split-cane wraps binding the tendril to the fork
        c = main[-2][0].lerp(main[-1][0], 0.35 + 0.09 * k); t_ = (main[-1][0] - main[-2][0]).normalized()
        a_ = t_.orthogonal().normalized(); b_ = t_.cross(a_).normalized(); R = main[-1][1] * 1.06 + 0.0022
        _tube(bm, [(c + (a_ * math.cos(u) + b_ * math.sin(u)) * R + t_ * (0.002 * math.sin(u)), 0.0021) for u in [2 * math.pi * i / 30 for i in range(31)]],
              6, 1.0, cap0=False, cap1=False)
    co = _obj('cane tendril and binding', bm, mat_cane('cane binding', '#7a5a3a', '#9a7444', stria=True), parent=parent)
    return bo, co, main, sm


def build_cord_and_hook(sh, top_world, hook_z, brass, cordm, parent, branch_top, canopy=False):
    """antique-brass rose + eye on the support underside, brass cord grip, two-ply twisted cord down to the collar, lashing round
    the branch where it crosses the collar"""
    objs = []
    x, y = top_world.x, top_world.y
    bm = bmesh.new()
    if canopy:
        # antique-brass ceiling canopy: 120 mm turned dish (flat back on the soffit, softly domed underside) + finial ring
        prof = [(0.0, 0.0), (0.075, 0.0), (0.075, -0.007), (0.071, -0.016), (0.059, -0.028), (0.038, -0.036), (0.015, -0.039), (0.0, -0.039)]
        verts = [[bm.verts.new((x + rr * math.cos(2 * math.pi * k / 64), y + rr * math.sin(2 * math.pi * k / 64), hook_z + zz)) for k in range(64)]
                 for rr, zz in prof[1:-1]]
        c_top = bm.verts.new((x, y, hook_z)); c_bot = bm.verts.new((x, y, hook_z - 0.039))
        for k in range(64):
            k2 = (k + 1) % 64; bm.faces.new((c_top, verts[0][k2], verts[0][k]))
            for j in range(len(verts) - 1): bm.faces.new((verts[j][k], verts[j][k2], verts[j + 1][k2], verts[j + 1][k]))
            bm.faces.new((verts[-1][k], verts[-1][k2], c_bot))
        sm = [(Vector((x + math.cos(a) * 0.014, y + math.sin(a) * 0.014, hook_z - 0.038)), 0.003) for a in [2 * math.pi * i / 32 for i in range(33)]]
        _tube(bm, sm, 8, 1.0, cap0=False, cap1=False)
        zg = hook_z - 0.039 + 0.002
    else:
        # rose (bevelled disc) on the underside
        bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=0.032, radius2=0.030, depth=0.008,
                              matrix=Matrix.Translation((x, y, hook_z - 0.004)))
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges], offset=0.0015, segments=2, affect='EDGES', clamp_overlap=True)
        bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.0035, radius2=0.0035, depth=0.012,
                              matrix=Matrix.Translation((x, y, hook_z - 0.008 - 0.006 + 0.001)))
        # eye ring in a vertical plane
        R, r = 0.009, 0.0026; zc = hook_z - 0.008 - 0.012 - R + 0.001
        sm = [(Vector((x + math.cos(a) * R, y, zc + math.sin(a) * R)), r) for a in [2 * math.pi * i / 40 for i in range(41)]]
        _tube(bm, sm, 8, 1.0, cap0=False, cap1=False)
        # cord grip hanging from the eye
        zg = zc - R - r * 0.6
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.0048, radius2=0.0052, depth=0.028,
                          matrix=Matrix.Translation((x, y, zg - 0.014)))
    sm = [(Vector((x, y, zg + 0.003)) + Vector((0, math.cos(a) * 0.0045, math.sin(a) * 0.0045)), 0.0013) for a in [2 * math.pi * i / 24 for i in range(25)]]
    _tube(bm, sm, 6, 1.0, cap0=False, cap1=False)
    objs.append(_obj('brass canopy and grip' if canopy else 'brass rose and grip', bm, brass, parent=parent))
    # twisted two-ply cord
    z_top = zg - 0.028 + 0.002; z_bot = top_world.z - 0.010
    bm = bmesh.new()
    L = z_top - z_bot; n = max(8, int(L / 0.001)); pitch = 0.008
    for ph in (0.0, math.pi):
        sm = []
        for i in range(n + 1):
            z = z_top - L * i / n; a = ph + 2 * math.pi * (z_top - z) / pitch
            sm.append((Vector((x + math.cos(a) * 0.0015, y + math.sin(a) * 0.0015, z)), 0.0018))
        _tube(bm, sm, 6, 1.0, tipk=0.4)
    # lashing: wraps of the same cord binding the branch to the collar (three turns round the limb next to the cord)
    if branch_top is not None:
        bp, tang, br = branch_top
        a_ = tang.orthogonal().normalized(); b_ = tang.cross(a_).normalized()
        for k in (-1, 0, 1):
            c = bp + tang * (k * 0.0075)
            sm = [(c + (a_ * math.cos(t) + b_ * math.sin(t)) * (br * 1.03 + 0.0016), 0.0017) for t in [2 * math.pi * i / 28 for i in range(29)]]
            _tube(bm, sm, 6, 1.0, cap0=False, cap1=False)
    objs.append(_obj('twisted cord', bm, cordm, parent=parent))
    return objs


def build_stub(x0, x1, y, runs, zb, mat):
    """rafter-section stub (STUB_W wide) from the header face x0 to x1. Its top follows the ceiling soffit runs [(xa, xb, z_top)]
    (the soffit steps 6 mm at the dining/living line), its underside is level at zb (= dining rafter 02 underside) and it ends in
    a cut rafter tail (bottom rises to 45 % depth over the last 0.11 m). Top edges stay sharp (they bear on the soffit)."""
    L = x1 - x0; W = STUB_W; D = max(z for _, _, z in runs) - zb
    top = []                                                       # top outline, from the tail end back to the header face
    for xa, xb, z in reversed(runs):
        top += [(xb - x0, z), (xa - x0, z)]
    top[0] = (L, top[0][1]); top[-1] = (0.0, top[-1][1])
    prof = [(0.0, zb), (L - 0.11, zb), (L, zb + D * 0.55)] + top
    clean = []
    for p in prof:
        if not clean or (abs(p[0] - clean[-1][0]) > 1e-6 or abs(p[1] - clean[-1][1]) > 1e-6): clean.append(p)
    if abs(clean[0][0] - clean[-1][0]) < 1e-6 and abs(clean[0][1] - clean[-1][1]) < 1e-6: clean.pop()
    bm = bmesh.new()
    va = [bm.verts.new((px, -W / 2, pz)) for px, pz in clean]; vb = [bm.verts.new((px, W / 2, pz)) for px, pz in clean]
    bm.faces.new(list(reversed(va))); bm.faces.new(vb)
    for i in range(len(clean)):
        j = (i + 1) % len(clean); bm.faces.new((va[i], va[j], vb[j], vb[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ztop_min = min(z for _, _, z in runs) - 1e-6
    edges = [e for e in bm.edges if not all(abs(v.co.x) < 1e-6 for v in e.verts) and not all(v.co.z >= ztop_min for v in e.verts)]
    bmesh.ops.bevel(bm, geom=edges, offset=BEVEL, segments=3, profile=0.5, affect='EDGES', clamp_overlap=True)
    me = bpy.data.meshes.new(PFX + 'teak stub'); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    try: me.set_sharp_from_angle(angle=math.radians(40))
    except Exception: pass
    o = bpy.data.objects.new(PFX + 'teak stub (rafter 02 line)', me); _coll().objects.link(o); o[TAG] = 1
    o.location = (x0, y, 0.0)
    return o


def ceiling_runs(sc, dg, xa, xb, y, step=0.01, gap=0.0003):
    """soffit height along the stub line, as runs of equal height [(x_from, x_to, z_top)] (z_top = soffit - gap)"""
    n = max(2, int(round((xb - xa) / step))); zs = []
    for i in range(n + 1):
        x = xa + (xb - xa) * i / n; z = None
        for dy in (-STUB_W / 2 * 0.98, 0.0, STUB_W / 2 * 0.98):
            c = _ray(sc, dg, (x, y + dy, 2.0), (0, 0, 1), 1.5, skip=lambda o: o.name.startswith(PFX) or 'Ceiling' not in o.name)
            if c: z = 2.0 + c[0] if z is None else min(z, 2.0 + c[0])
        zs.append((x, z))
    zs = [(x, z) for x, z in zs if z is not None]
    runs = []
    for x, z in zs:
        z = round(z - gap, 4)
        if runs and abs(runs[-1][2] - z) < 0.0008: runs[-1][1] = x
        elif runs:                                                   # step: put it half-way between the two probes
            xm = (runs[-1][1] + x) / 2; runs[-1][1] = xm; runs.append([xm, x, z])
        else: runs.append([x, x, z])
    runs[0][0] = xa; runs[-1][1] = xb
    return [tuple(r) for r in runs]


# ---------------------------------------------------------------------------------------------------------------- scene probes
def _ray(sc, dg, p, d, dist, skip=lambda o: False):
    p = Vector(p); d = Vector(d).normalized(); t = 0.0
    while t < dist:
        h, loc, n, i, o, m = sc.ray_cast(dg, p + d * t, d, distance=dist - t)
        if not h: return None
        if not skip(o): return (loc - p).dot(d), o
        t = (loc - p).dot(d) + 1e-4
    return None


def _is_beam(o):
    """a structural teak member: 'beam' / 'rafter' / 'joist' / 'purlin' in the name, or the shared 'Beam teak aged' material"""
    if o.type != 'MESH' or o.name.startswith(PFX): return False
    n = o.name.lower()
    if any(k in n for k in ('beam', 'rafter', 'joist', 'purlin')) and 'light' not in n and 'lamp' not in n: return True
    return any(s.material and s.material.name == 'Beam teak aged' for s in o.material_slots)


def ceiling_z(sc, dg, xy):
    c = _ray(sc, dg, (xy[0], xy[1], 2.0), (0, 0, 1), 1.5, skip=lambda o: o.name.startswith(PFX) or 'Ceiling' not in o.name)
    return 2.0 + c[0] if c else 2.9


def find_support(sc, dg, xy, fallback='stub'):
    """(kind, underside z, object, header): an existing beam/rafter right over xy (probed over a 6 cm disc so a narrow rafter is not
    missed), else ('canopy', None, ceiling z, None), else the dining east header to build the stub from"""
    for dx, dy in ((0, 0), (0.03, 0), (-0.03, 0), (0, 0.03), (0, -0.03)):
        r = _ray(sc, dg, (xy[0] + dx, xy[1] + dy, 2.0), (0, 0, 1), 1.5, skip=lambda o: o.name.startswith(PFX) or not (_is_beam(o) or 'Ceiling' in o.name))
        if r and _is_beam(r[1]) and dx == 0 and dy == 0: return 'beam', 2.0 + r[0], r[1], None
    nog = find_rafter_pair(xy)
    if nog is not None: return 'noggin', None, nog, None
    if fallback == 'canopy': return 'canopy', None, ceiling_z(sc, dg, xy), None
    hdr = bpy.data.objects.get('Dining – ceiling header east')
    if hdr is None:   # any N-S teak member west of the hang point that covers its y
        best = None
        for o in bpy.data.objects:
            if not _is_beam(o): continue
            mn, mx = _wbounds([o])
            if mx.x <= xy[0] and mn.y < xy[1] < mx.y and (mx.y - mn.y) > 2 * (mx.x - mn.x) and xy[0] - mx.x < 0.6:
                if best is None or mx.x > _wbounds([best])[1].x: best = o
        hdr = best
    zs = []
    x0 = _wbounds([hdr])[1].x if hdr is not None else xy[0] - 0.3
    for i in range(13):                                    # lowest ceiling soffit over the whole stub footprint
        for dy in (-STUB_W / 2, 0.0, STUB_W / 2):
            px = x0 + 0.002 + (xy[0] + TAIL - x0 - 0.004) * i / 12
            c = _ray(sc, dg, (px, xy[1] + dy * 0.98, 2.0), (0, 0, 1), 1.5, skip=lambda o: o.name.startswith(PFX) or 'Ceiling' not in o.name)
            if c: zs.append(2.0 + c[0])
    return 'stub', None, (min(zs) if zs else 2.9), hdr


def find_rafter_pair(xy, max_gap=0.75):
    """two parallel E-W teak members either side of the hang point (rafters of the beam ceiling): (south obj, north obj) or None"""
    s_best = n_best = None
    for o in bpy.data.objects:
        if not _is_beam(o): continue
        mn, mx = _wbounds([o])
        if mn is None or not (mn.x < xy[0] - 0.1 and mx.x > xy[0] + 0.1) or (mx.x - mn.x) < 3 * (mx.y - mn.y) or mx.z < 2.6: continue
        if mx.y <= xy[1] and (s_best is None or mx.y > _wbounds([s_best])[1].y): s_best = o
        if mn.y >= xy[1] and (n_best is None or mn.y < _wbounds([n_best])[0].y): n_best = o
    if s_best is None or n_best is None: return None
    if _wbounds([n_best])[0].y - _wbounds([s_best])[1].y > max_gap: return None
    return s_best, n_best


def build_noggin(x, ys, yn, top, mat):
    """teak noggin (rafter section) bridging two rafters N-S at x: end faces 0.3 mm off the rafter sides, top flush with them"""
    L = yn - ys - 0.0006; W, D = STUB_W, STUB_D
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(L, W, D), verts=bm.verts)   # length on local x = grain
    edges = [e for e in bm.edges if not all(abs(abs(v.co.x) - L / 2) < 1e-6 for v in e.verts)]
    bmesh.ops.bevel(bm, geom=edges, offset=BEVEL, segments=3, profile=0.5, affect='EDGES', clamp_overlap=True)
    me = bpy.data.meshes.new(PFX + 'teak noggin'); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    try: me.set_sharp_from_angle(angle=math.radians(40))
    except Exception: pass
    o = bpy.data.objects.new(PFX + 'teak noggin (between rafters)', me); _coll().objects.link(o); o[TAG] = 1
    o.location = (x, (ys + yn) / 2, top - D / 2); o.rotation_euler = (0, 0, math.pi / 2)
    return o


def snap_rafter_y(y, tol=0.15):
    best = None
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith('Dining – ceiling rafter'):
            yc = o.matrix_world.translation.y
            if abs(yc - y) < tol and (best is None or abs(yc - y) < abs(best[0] - y)): best = (yc, o.name)
    return best


def find_floor_lamp(xy, maxd=0.9):
    """floor lamp #21 (or any living-room floor-lamp root) near the hang point, plus its point light"""
    cands = [o for o in bpy.data.objects if o.parent is None and 'floor lamp' in o.name.lower() and not o.name.startswith(PFX)]
    best = None
    for o in cands:
        mn, mx = _wbounds(_fam(o))
        if mn is None: continue
        c = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2)); d = (c - Vector(xy)).length
        if d < maxd and (best is None or d < best[1]): best = (o, d, mn, mx)
    if best is None: return None, None
    o, d, mn, mx = best; light = None
    for L in bpy.data.objects:
        if L.type != 'LIGHT' or L.name.startswith(PFX): continue
        p = L.matrix_world.translation
        if mn.x - 0.15 < p.x < mx.x + 0.15 and mn.y - 0.15 < p.y < mx.y + 0.15 and mn.z < p.z < mx.z + 0.2:
            light = L; break
    return o, light


# ---------------------------------------------------------------------------------------------------------------- corner plant
def mat_glaze():
    """glazed stoneware pot in the living room's petrol / teal hero colour: deep glaze pooling darker, paler where it breaks over edges"""
    m = bpy.data.materials.new(PFX + 'glazed pot petrol'); nt, N, L, out = _nodes(m)
    p = N('ShaderNodeBsdfPrincipled'); L(p.outputs[0], out.inputs['Surface'])
    tc = N('ShaderNodeTexCoord'); sx = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sx.inputs[0])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 14.0; nz.inputs['Detail'].default_value = 6.0; L(tc.outputs['Object'], nz.inputs['Vector'])
    drip = N('ShaderNodeMath'); drip.operation = 'MULTIPLY_ADD'; drip.inputs[1].default_value = 1.6
    L(sx.outputs['Z'], drip.inputs[0]); L(nz.outputs['Fac'], drip.inputs[2])
    cr = N('ShaderNodeValToRGB'); el = cr.color_ramp.elements
    el[0].position = 0.35; el[0].color = _srgb('#072f3f'); el[1].position = 1.05; el[1].color = _srgb('#2a6f7e')
    mid = el.new(0.7); mid.color = _srgb('#0b4a63')
    L(drip.outputs[0], cr.inputs['Fac']); L(cr.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.12; p.inputs['Coat Weight'].default_value = 0.6; p.inputs['Coat Roughness'].default_value = 0.05
    bump = N('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.08; L(nz.outputs['Fac'], bump.inputs['Height']); L(bump.outputs[0], p.inputs['Normal'])
    return m


def mat_soil():
    m = bpy.data.materials.new(PFX + 'bark mulch'); nt, N, L, out = _nodes(m)
    p = N('ShaderNodeBsdfPrincipled'); L(p.outputs[0], out.inputs['Surface'])
    tc = N('ShaderNodeTexCoord'); vo = N('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 70.0; L(tc.outputs['Object'], vo.inputs['Vector'])
    cr = N('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = _srgb('#2a1d14'); cr.color_ramp.elements[1].color = _srgb('#5a3f2a')
    L(vo.outputs['Distance'], cr.inputs['Fac']); L(cr.outputs['Color'], p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.95
    bump = N('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.8; L(vo.outputs['Distance'], bump.inputs['Height']); L(bump.outputs[0], p.inputs['Normal'])
    return m


def mat_leaf():
    """rubber-plant leaf: deep glossy green, paler midrib and margin (UV u across the leaf, v along it), slight translucency"""
    m = bpy.data.materials.new(PFX + 'rubber plant leaf'); nt, N, L, out = _nodes(m)
    p = N('ShaderNodeBsdfPrincipled')
    uv = N('ShaderNodeUVMap'); sx = N('ShaderNodeSeparateXYZ'); L(uv.outputs[0], sx.inputs[0])
    rib = N('ShaderNodeMapRange'); rib.inputs['From Min'].default_value = 0.0; rib.inputs['From Max'].default_value = 0.06
    rib.inputs['To Min'].default_value = 1.0; rib.inputs['To Max'].default_value = 0.0
    ab = N('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; L(sx.outputs['X'], ab.inputs[0]); L(ab.outputs[0], rib.inputs['Value'])
    tc = N('ShaderNodeTexCoord'); nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6.0; L(tc.outputs['Object'], nz.inputs['Vector'])
    base = N('ShaderNodeValToRGB'); base.color_ramp.elements[0].color = _srgb('#1d3a1f'); base.color_ramp.elements[1].color = _srgb('#3b5e2c')
    L(nz.outputs['Fac'], base.inputs['Fac'])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; L(base.outputs['Color'], _si(mx, 'A')); _si(mx, 'B').default_value = _srgb('#9aa86a')
    L(rib.outputs[0], mx.inputs[0]); L(_so(mx), p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.32; p.inputs['Coat Weight'].default_value = 0.35
    tr = N('ShaderNodeBsdfTranslucent'); tr.inputs['Color'].default_value = _srgb('#4f7a2c')
    ms = N('ShaderNodeMixShader'); ms.inputs[0].default_value = 0.12
    L(p.outputs[0], ms.inputs[1]); L(tr.outputs[0], ms.inputs[2]); L(ms.outputs[0], out.inputs['Surface'])
    return m


def mat_stem():
    m = bpy.data.materials.new(PFX + 'rubber plant stem'); nt, N, L, out = _nodes(m)
    p = N('ShaderNodeBsdfPrincipled'); L(p.outputs[0], out.inputs['Surface'])
    p.inputs['Base Color'].default_value = _srgb('#5b5a3a'); p.inputs['Roughness'].default_value = 0.6
    return m


def _leaf(bm, base, d_out, length, width, droop, roll, uvl):
    """one leaf: elliptic blade folded along the midrib, arching, from `base` along `d_out` (unit, roughly horizontal-up)"""
    up = Vector((0, 0, 1)); side = d_out.cross(up)
    if side.length < 1e-4: side = Vector((1, 0, 0))
    side.normalize(); nrm = side.cross(d_out).normalized()
    rot = Matrix.Rotation(roll, 3, d_out); side = rot @ side; nrm = rot @ nrm
    nu, nv = 6, 9; grid = []
    for j in range(nv + 1):
        v = j / nv; half = width / 2 * (math.sin(math.pi * min(0.04 + v * 0.98, 1.0)) ** 0.55)                   # broad elliptic blade
        row = []
        for i in range(nu + 1):
            u = (i / nu) * 2 - 1
            p = base + d_out * (length * v) + side * (half * u) + nrm * (0.012 * abs(u) ** 1.6 * (1 - v) + 0.004 * abs(u)) - up * (droop * v * v)
            row.append(bm.verts.new(p))
        grid.append(row)
    uv = bm.loops.layers.uv.verify()
    for j in range(nv):
        for i in range(nu):
            f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
            for lp, (ii, jj) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lp[uv].uv = ((ii / nu) * 2 - 1, jj / nv)


def build_plant(P):
    """a Ficus elastica (rubber plant) in a glazed petrol stoneware pot: three canes of glossy leaves, total height P['top'] (<1.3 m,
    clear of the lantern's root tendrils)"""
    x, y = P['xy']; rnd = random.Random(23); objs = []
    # pot: tapered, rolled rim, 0.36 m diameter, 0.34 m tall, foot ring; standing 0.5 mm off the floor
    bm = bmesh.new(); prof = [(0.0, 0.0), (0.13, 0.0), (0.145, 0.02), (0.17, 0.18), (0.18, 0.31), (0.186, 0.335), (0.178, 0.345),
                              (0.165, 0.335), (0.162, 0.30)]
    ring = []
    for r_, z_ in prof:
        ring.append([bm.verts.new((x + r_ * math.cos(2 * math.pi * k / 48), y + r_ * math.sin(2 * math.pi * k / 48), 0.0005 + z_)) for k in range(48)])
    c0 = bm.verts.new((x, y, 0.0005))
    for k in range(48):
        k2 = (k + 1) % 48; bm.faces.new((c0, ring[1][k], ring[1][k2]))
        for j in range(1, len(ring) - 1): bm.faces.new((ring[j][k], ring[j + 1][k], ring[j + 1][k2], ring[j][k2]))
    objs.append(_obj('corner plant pot (glazed petrol stoneware)', bm, mat_glaze()))
    # mulch top (closes the pot, slightly domed)
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=48, radius=0.1622, matrix=Matrix.Translation((x, y, 0.0005 + 0.299)))
    objs.append(_obj('corner plant mulch', bm, mat_soil()))
    # canes + leaves
    bmS = bmesh.new(); bmL = bmesh.new(); bmH = bmesh.new(); zsoil = 0.2955; top = P['top']
    canes = [((-0.03, 0.02), top - 0.06, (-0.07, 0.04)), ((0.04, -0.02), top - 0.16, (0.08, -0.06)), ((0.0, 0.05), top - 0.36, (0.02, 0.10)),
             ((-0.05, -0.04), top - 0.48, (-0.10, -0.06)), ((0.05, 0.04), top - 0.58, (0.10, 0.07))]
    for (ox, oy), h, (lx, ly) in canes:
        b = Vector((x + ox, y + oy, zsoil - 0.04)); t = Vector((x + ox + lx, y + oy + ly, h))
        pts = [(b.lerp(t, k / 6) + Vector((0.01 * math.sin(k * 1.7), 0.01 * math.cos(k * 1.3), 0)), 0.011 - 0.005 * k / 6) for k in range(7)]
        sm = _catmull(pts, 0.02); _tube(bmS, sm, 8, 1.0, tipk=0.5)
        tipd = (sm[-1][0] - sm[-3][0]).normalized()                     # red-bronze sheath of the newest leaf
        _tube(bmH, [(sm[-1][0] - tipd * 0.01 + tipd * (0.07 * k / 5), 0.0065 * (1 - 0.85 * k / 5)) for k in range(6)], 8, 1.0, tipk=0.6)
        n = 9 + rnd.randint(0, 3); a0 = rnd.uniform(0, 6.28)
        for i in range(n):
            f = 0.18 + 0.82 * i / (n - 1); idx = min(int(f * (len(sm) - 1)), len(sm) - 1); bp = sm[idx][0]
            ang = a0 + i * math.radians(137.5)
            up_t = 0.25 + 0.55 * f                                 # younger leaves stand more upright
            d = Vector((math.cos(ang) * (1 - up_t), math.sin(ang) * (1 - up_t), up_t)).normalized()
            L = (0.22 + 0.06 * math.sin(math.pi * min(f * 1.15, 1))) * rnd.uniform(0.85, 1.15) * (0.7 if f > 0.93 else 1.0); W = L * 0.50
            _leaf(bmL, bp, d, L, W, droop=0.04 * (1 - f) + 0.01, roll=rnd.uniform(-0.25, 0.25), uvl=1.0)
    objs.append(_obj('corner plant canes', bmS, mat_stem()))
    objs.append(_obj('corner plant leaves', bmL, mat_leaf()))
    sh_m = bpy.data.materials.new(PFX + 'rubber plant sheath'); nt_, N_, L_, out_ = _nodes(sh_m); pp = N_('ShaderNodeBsdfPrincipled')
    pp.inputs['Base Color'].default_value = _srgb('#8a3b26'); pp.inputs['Roughness'].default_value = 0.35; L_(pp.outputs[0], out_.inputs['Surface'])
    objs.append(_obj('corner plant sheaths', bmH, sh_m))
    bpy.context.view_layer.update()
    mn, mx = _vbounds(objs)
    return objs, dict(name='rubber plant (Ficus elastica) in a glazed petrol stoneware pot', xy=[x, y], pot='dia 0.37 x 0.345 m',
                      bounds=[[round(v, 3) for v in mn], [round(v, 3) for v in mx]])


# ---------------------------------------------------------------------------------------------------------------- living dome pendant
def move_dome(D):
    """The living room's paper dome pendant competed with the lantern (review r1). It moves over the sandook / seating group
    (y 2.15; it stays on the beam line it hangs from when a beam is over it, else x 2.80) and is raised into a semi-flush fitting:
    its cord is shortened to D['cord_left'] and its point light follows. The canopy stays where it is (on the beam underside or the
    soffit). The root remembers its original place; a re-run re-applies the same target and never stacks the move."""
    r = bpy.data.objects.get(D['name'])
    if r is None:
        r = next((o for o in bpy.data.objects if o.parent is None and o.name.startswith('Living') and 'pendant' in o.name.lower()
                  and not o.name.startswith(PFX)), None)
    if r is None: return [dict(name=D['name'], note='not found, nothing moved')]
    if r.name in _protected_names() and TAG + '_orig' not in r:
        return [dict(name=r.name, note='placed by v8_living (listed in v8_living.json); position and height left as that package set them')]
    cord = next((c for c in r.children if 'cord' in c.name.lower() or 'rod' in c.name.lower()), None)
    if TAG + '_orig' not in r:
        r[TAG + '_orig'] = list(r.location); r[TAG + '_raised'] = 0.0
        if cord is not None:
            ps = [cord.matrix_world @ v.co for v in cord.data.vertices]; r[TAG + '_cord_len'] = max(p.z for p in ps) - min(p.z for p in ps)
        lt = bpy.data.objects.get('Living – Light')
        if lt is not None and lt.parent is None and (lt.matrix_world.translation.xy - r.matrix_world.translation.xy).length < 0.3:
            r[TAG + '_light'] = lt.name; r[TAG + '_light_orig'] = list(lt.location)
    ox, oy, oz = r[TAG + '_orig']
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    hit = _ray(sc, dg, (ox, oy, 2.3), (0, 0, 1), 1.0, skip=lambda o: not _is_beam(o) and not o.name.startswith('Ceilings'))
    on_beam = bool(hit and _is_beam(hit[1]))
    tx, ty = (ox if on_beam else D['xy'][0]), D['xy'][1]
    raise_m = max(0.0, r.get(TAG + '_cord_len', 0.0) - D['cord_left'])
    dz = raise_m - r[TAG + '_raised']
    r.location = (tx, ty, oz)
    for c in r.children:
        if c is cord or 'canopy' in c.name.lower(): continue
        c.location.z += dz
    if cord is not None and abs(dz) > 1e-9:
        if cord.data.users > 1: cord.data = cord.data.copy()
        vz = [v.co.z for v in cord.data.vertices]; top, bot = max(vz), min(vz); L0 = top - bot; L1 = L0 - dz
        for v in cord.data.vertices: v.co.z = top - (top - v.co.z) * (L1 / L0)
        cord.data.update()
    r[TAG + '_raised'] = raise_m
    out = [dict(name=r.name, from_xy=[round(ox, 3), round(oy, 3)], to_xy=[round(tx, 3), round(ty, 3)], raised_m=round(raise_m, 3),
                hangs_from=(hit[1].name if on_beam else 'ceiling'),
                why='review r1: the dome competed with the lantern; now over the sandook/seating group as a semi-flush fitting')]
    ln = r.get(TAG + '_light')
    if ln and bpy.data.objects.get(ln):
        lt = bpy.data.objects[ln]; lx, ly, lz = r[TAG + '_light_orig']
        lt.location = (lx + tx - ox, ly + ty - oy, lz + raise_m)
        out.append(dict(name=ln, to=[round(v, 3) for v in lt.location], why="the dome pendant's light, moved with it"))
    bpy.context.view_layer.update()
    mn, mx = _vbounds([c for c in r.children_recursive if c.type == 'MESH'])
    out[0]['new_bounds'] = [[round(v, 3) for v in mn], [round(v, 3) for v in mx]]
    return out


# ---------------------------------------------------------------------------------------------------------------- dimming + dome diffuser
def dim_lights(D):
    """review r2: gallery spots 0 / 1 (on the rafters either side of the lantern, washing the brick behind it) at 50 %, the dome's light at
    40 % (ambient fill). Original energies are stored on the light objects, so a re-run never compounds the factor."""
    out = []
    def scale(L, f, why):
        if TAG + '_e0' not in L: L[TAG + '_e0'] = L.data.energy
        if L.data.users > 1: L.data = L.data.copy()
        L.data.energy = L[TAG + '_e0'] * f
        out.append(dict(name=L.name, energy_from=round(L[TAG + '_e0'], 2), energy_to=round(L.data.energy, 2), why=why))
    for sp in D['spots']:
        for L in [o for o in bpy.data.objects if o.type == 'LIGHT' and o.name.startswith(sp)]:
            scale(L, D['spot_factor'], 'washes the brick right behind the lantern; dimmed so the lantern owns the corner (review r2)')
    L = bpy.data.objects.get(D['dome_light'])
    if L is not None and L.type == 'LIGHT':
        f = D['dome_watts'] / max(L.get(TAG + '_e0', L.data.energy), 1e-6) if 'dome_watts' in D else D['dome_factor']
        scale(L, f, 'dome is ambient fill, about 1.5 stops under the lantern (review r3)')
    return out


def mat_opal():
    m = bpy.data.materials.new(PFX + 'warm opal diffuser'); nt, N, L, out = _nodes(m)
    tr = N('ShaderNodeBsdfTranslucent'); tr.inputs['Color'].default_value = _srgb('#4a3a26')
    df = N('ShaderNodeBsdfDiffuse'); df.inputs['Color'].default_value = _srgb('#c9b08a')
    mx = N('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.45
    L(df.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs['Surface'])
    return m


def build_dome_diffuser(name):
    """a warm opal disc across the dome's open underside (it read as a flat white disc, review r2), touching the shell rim"""
    r = bpy.data.objects.get(name)
    dome = next((c for c in (r.children_recursive if r else []) if c.type == 'MESH' and c.name.lower().endswith('dome')), None)
    if dome is None: return None, None
    vs = [dome.matrix_world @ v.co for v in dome.data.vertices]; zmin = min(p.z for p in vs)
    low = [p for p in vs if p.z < zmin + 0.012]
    cx = sum(p.x for p in low) / len(low); cy = sum(p.y for p in low) / len(low)
    rin = min(math.hypot(p.x - cx, p.y - cy) for p in low)
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=64, radius=rin - 0.0015, matrix=Matrix.Translation((cx, cy, zmin + 0.004)))
    o = _obj('dome opal diffuser', bm, mat_opal())
    o.parent = r; o.matrix_parent_inverse = r.matrix_world.inverted()      # follows the dome if the living package re-hangs it
    return o, dict(name=o.name, centre=[round(cx, 3), round(cy, 3), round(zmin + 0.004, 3)], radius=round(rin - 0.0015, 3))


# ---------------------------------------------------------------------------------------------------------------- apply
ART_RADIUS = 0.6          # art on the brick within this plan distance of the hang point is cleared (coordinator, round 2)


def _protected_names():
    """names the living package (v8_living.json next to this file) created, moved or kept: never deleted here"""
    out = set()
    for fn in ('v8_living.json',):
        path = os.path.join(HERE, fn)
        if not os.path.exists(path): continue
        try: d = json.load(open(path))
        except Exception: continue
        for k in ('created', 'moved', 'kept'):
            for e in d.get(k, []) or []:
                out.add(e.get('name') if isinstance(e, dict) else e)
    out.discard(None)
    return out


def clear_previous():
    gone = []
    for o in [o for o in bpy.data.objects if o.name.startswith(PFX) or o.get(TAG)]:
        gone.append(o.name); bpy.data.objects.remove(o, do_unlink=True)
    for me in [m for m in bpy.data.meshes if m.name.startswith(PFX) and m.users == 0]: bpy.data.meshes.remove(me)
    for L in [l for l in bpy.data.lights if l.name.startswith(PFX) and l.users == 0]: bpy.data.lights.remove(L)
    for m in [m for m in bpy.data.materials if m.name.startswith(PFX) and m.users == 0]: bpy.data.materials.remove(m)
    return gone


def _apply(log=print, spot=None):
    global LOG; LOG = log
    S = SPOTS[spot or SPOT]; rep = dict(package='feature_light', spot=spot or SPOT, removed=[], created=[], notes=[])
    rep['cleared_previous_run'] = clear_previous()
    bpy.context.view_layer.update()
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    x, y = S['xy']
    sn = None
    if S['snap_rafter']:
        sn = snap_rafter_y(y)
        if sn: y = sn[0]; rep['notes'].append('hang line snapped to %s (y %.3f)' % (sn[1], y))
    # ---- remove the corner's floor lamp (the lantern is the single light moment)
    fl, fll = (_guard(rep, 'find floor lamp', find_floor_lamp, (x, y)) or (None, None)) if S['remove_floor_lamp'] else (None, None)
    if fl is not None:
        mn, mx = _wbounds(_fam(fl))
        rep['removed'].append(dict(name=fl.name, bounds=[[round(v, 3) for v in mn], [round(v, 3) for v in mx]], why='the lantern replaces it as the corner light'))
        for c in reversed(_fam(fl)): bpy.data.objects.remove(c, do_unlink=True)
    if fll is not None:
        rep['removed'].append(dict(name=fll.name, at=[round(v, 3) for v in fll.matrix_world.translation], why="floor lamp #21's point light"))
        bpy.data.objects.remove(fll, do_unlink=True)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    # ---- support
    # ---- art / sconces on the wall section behind the lantern: removed so the brick is plain behind it
    if S['clear_art']:
        protected = _protected_names(); rep['art_protected'] = sorted(protected)
        for o in [o for o in bpy.data.objects if o.parent is None and not o.name.startswith(PFX)]:
            n = o.name.lower()
            if not any(k in n for k in ('gallery', 'art', 'frame', 'sconce', 'mirror', 'picture', 'print')): continue
            if o.name.startswith('v8_') or o.name in protected: continue           # other packages' pieces are never touched
            mn, mx = _wbounds(_fam(o))
            if mn is None or mx.x < S['wall_x'] - 0.15: continue                     # only things on the wall face
            dxy = math.hypot(max(mn.x - x, 0, x - mx.x), max(mn.y - y, 0, y - mx.y))
            if dxy > ART_RADIUS or mx.z < 1.0: continue                             # only within 0.6 m of the hang point
            rep['removed'].append(dict(name=o.name, bounds=[[round(v, 3) for v in mn], [round(v, 3) for v in mx]],
                                       why='on the brick directly behind the lantern: brick left plain behind it (client)'))
            for c in reversed(_fam(o)): bpy.data.objects.remove(c, do_unlink=True)
        for L in [l for l in bpy.data.objects if l.type == 'LIGHT' and 'sconce' in l.name.lower()]:
            p = L.matrix_world.translation
            if p.x > S['wall_x'] - 0.3 and abs(p.y - y) < SHADE_R + 0.12:
                rep['removed'].append(dict(name=L.name, why='sconce light on the brick behind the lantern')); bpy.data.objects.remove(L, do_unlink=True)
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    if S.get('dome'):
        rep['moved'] = _guard(rep, 'dome move', move_dome, S['dome'])
        res = _guard(rep, 'dome diffuser', build_dome_diffuser, S['dome']['name'])
        if res and res[0] is not None: rep['created'].append(res[0].name); rep['dome_diffuser'] = res[1]
    if S.get('dim'): rep['dimmed'] = _guard(rep, 'dim lights', dim_lights, S['dim'])
    if S.get('plant'):                     # the decor package removes Plant #22; if it is still here, it goes (it stands on our spot)
        P = S['plant']; old = bpy.data.objects.get(P['replaces'])
        if old is not None and old.parent is None:
            mn_, mx_ = _wbounds(_fam(old))
            rep['removed'].append(dict(name=old.name, bounds=[[round(v, 3) for v in mn_], [round(v, 3) for v in mx_]],
                                       why='decor package S removes it; the lantern package owns the floor under the lantern and adds its own plant'))
            for c in reversed(_fam(old)): bpy.data.objects.remove(c, do_unlink=True)
        px, py = P['xy']; R = 0.30; hit = None
        for o in bpy.data.objects:                     # the plant only goes in when its footprint (incl. leaves) is free of furniture
            if o.parent is not None or o.name.startswith(PFX) or o.type not in ('MESH', 'EMPTY'): continue
            if not any(k in o.name.lower() for k in ('sofa', 'chair', 'table', 'pouf', 'plant', 'console', 'lamp')): continue
            mn_, mx_ = _wbounds(_fam(o))
            if mn_ is None or mn_.z > 1.2: continue
            if mn_.x - R < px < mx_.x + R and mn_.y - R < py < mx_.y + R: hit = o.name; break
        if hit:
            rep['plant'] = dict(skipped=True, why='footprint (%.2f, %.2f) r %.2f is taken by %s; the sofa end anchors the corner' % (px, py, R, hit))
        else:
            res = _guard(rep, 'corner plant', build_plant, P)
            if res: rep['plant'] = res[1]; rep['created'] += [o.name for o in res[0]]
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    kind, under_z, a, hdr = find_support(sc, dg, (x, y), S['fallback'])
    teak = bpy.data.materials.get('Beam teak aged')
    canopy = False
    if kind == 'beam':
        hook_z = round(under_z - 0.0003, 4); rep['support'] = dict(kind='existing beam / rafter found over the hang point at apply time', name=a.name, underside_z=round(under_z, 4))
    elif kind == 'noggin':
        so, no = a; smn, smx = _wbounds([so]); nmn, nmx = _wbounds([no])
        top = round(min(smx.z, nmx.z), 4); ceil = ceiling_z(sc, dg, (x, y))
        top = min(top, round(ceil - 0.0003, 4))
        nog = build_noggin(x, smx.y + 0.0003, nmn.y - 0.0003, top, teak)
        hook_z = round(top - STUB_D, 4); rep['created'].append(nog.name)
        rep['support'] = dict(kind='teak noggin (rafter section %.2f x %.2f) bridging two beam-ceiling rafters at the hang point' % (STUB_W, STUB_D),
                              between=[so.name, no.name], noggin_y=[round(smx.y, 3), round(nmn.y, 3)], top_z=top, underside_z=hook_z,
                              note='the hang point lies between rafters; the noggin keeps the verified placement and lands both ends on rafters')
    elif kind == 'canopy':
        canopy = True; hook_z = round(a - 0.0003, 4)
        rep['support'] = dict(kind='antique-brass ceiling canopy (no beam or rafter over the hang point at apply time)',
                              ceiling_z=round(a, 4), canopy='dia 0.15 m x 0.039 m, turned dish, domed underside, on the ceiling 0.3 mm off the soffit',
                              note='re-run the mod after the living beam package: it then hangs from the beam/rafter over this point')
    else:
        if hdr is None or teak is None: raise RuntimeError('no beam over the hang point and no dining east header / teak material to build a stub from')
        mn, mx = _wbounds([hdr]); x0 = mx.x + 0.0003
        runs = ceiling_runs(sc, dg, x0, x + TAIL, y)
        raf = bpy.data.objects.get(sn[1]) if S['snap_rafter'] and sn else None
        zb = round(_wbounds([raf])[0].z, 4) if raf is not None else round(min(r[2] for r in runs) - STUB_D, 4)
        stub = build_stub(x0, x + TAIL, y, runs, zb, teak)
        hook_z = zb; top = max(r[2] for r in runs)
        rep['support'] = dict(kind='teak stub, rafter section %.2f x %.2f, carries %s' % (STUB_W, STUB_D, 'the dining rafter 02 line' if S['snap_rafter'] else 'a new line'),
                              from_header=hdr.name, header_face_x=round(x0, 4), stub_x=[round(x0, 4), round(x + TAIL, 4)], y=round(y, 4),
                              top_runs=[[round(v, 4) for v in r] for r in runs], underside_z=round(hook_z, 4),
                              note='underside level with dining rafter 02; top follows the soffit (6 mm step at the dining/living line), 0.3 mm off it')
        rep['created'].append(stub.name)
    # ---- lantern root (empty) at the shade top pole, rotated so photo-right (u, local +x) and toward-viewer (w, local +y) face the camera side
    face = math.radians(S['face_deg'])
    root = bpy.data.objects.new(PFX + 'Driftwood lantern', None); _coll().objects.link(root); root[TAG] = 1
    root.empty_display_type = 'PLAIN_AXES'; root.empty_display_size = 0.2
    z_top = S['z_bot'] + SHADE_H
    root.location = (x, y, z_top); root.rotation_euler = (0, 0, face + math.pi / 2)   # local -y (viewer side) -> azimuth `face`
    bpy.context.view_layer.update()
    sh = Shade()
    paper, cane, wood, cordm, brass = mat_paper(), mat_cane('dark-stained bamboo splines'), mat_driftwood(), mat_cord(), mat_brass()
    po, ro = build_shade(sh, paper, cane, root)
    wall = None
    if S.get('wall_x'):
        wall = dict(M=root.matrix_world.copy(), Mi=root.matrix_world.inverted(), x=S['wall_x'] - 0.035, x_root=S['wall_x'] - 0.12)
    bo, co, main, sm = build_branch(sh, wood, cane, cordm, root, wall=wall)
    if wall is not None and wall.get('fork'): rep['root_fork_world'] = wall['fork']
    # lashing point: the branch sample closest to the pole (top centre), in world space
    k = min(range(len(sm)), key=lambda i: Vector((sm[i][0].x, sm[i][0].y)).length + abs(sm[i][0].z) * 0.5)
    M = root.matrix_world
    bp = M @ sm[k][0]; tang = (M.to_3x3() @ (sm[min(k + 1, len(sm) - 1)][0] - sm[max(k - 1, 0)][0])).normalized()
    # cord hangs from the hook down to the top pole; the branch is lashed next to it
    pole = M @ sh.axis(0.0)
    cobjs = build_cord_and_hook(sh, pole, hook_z, brass, cordm, None, (bp, tang, sm[k][1]), canopy=canopy)
    # light inside: ~40% down the shade, small radius, 2700 K
    ld = bpy.data.lights.new(PFX + 'glow', 'POINT'); ld.energy = LIGHT_W; ld.shadow_soft_size = 0.035
    ld.use_temperature = True; ld.temperature = LIGHT_K; ld.color = (1, 1, 1)
    lo = bpy.data.objects.new(PFX + 'glow', ld); _coll().objects.link(lo); lo[TAG] = 1; lo.parent = root
    lo.location = sh.axis(0.36); lo.visible_camera = False
    try: lo.visible_glossy = True
    except Exception: pass
    for o in [root, po, ro, bo, co, lo] + cobjs: rep['created'].append(o.name)
    if bpy.data.objects.get(PFX + 'driftwood roots'): rep['created'].append(PFX + 'driftwood roots')
    bpy.context.view_layer.update()
    # ---- measured numbers
    rt = bpy.data.objects.get(PFX + 'driftwood roots')
    lantern = [po, ro, bo, co] + ([rt] if rt else [])
    mn, mx = _vbounds(lantern)
    pmn, pmx = _vbounds([po])
    def length(samples): return sum((samples[i + 1][0] - samples[i][0]).length for i in range(len(samples) - 1))
    root_b = _catmull([(Vector((_photo_pt(px, py)[0], 0, _photo_pt(px, py)[1])), r) for px, py, r in ROOT_B_PX], 0.01)
    rep['lantern'] = dict(hang_xy=[round(x, 3), round(y, 3)], plan_px=[round(1051 + 100 * x), round(1057 - 100 * y)],
                          face_azimuth_deg=S['face_deg'], hook_underside_z=round(hook_z, 3),
                          shade=dict(width=round(max(po.dimensions.x, po.dimensions.y), 3), height=round(pmx.z - pmn.z, 3), top_z=round(pmx.z, 3), tip_z=round(pmn.z, 3)),
                          lowest_point_z=round(mn.z, 3), highest_point_z=round(mx.z, 3), overall_bbox=[[round(v, 3) for v in mn], [round(v, 3) for v in mx]],
                          branch_extent_tip_to_root_m=round(_vbounds([bo])[1].z - _vbounds([bo])[0].z, 3),
                          branch_path_length_main_limb_m=round(length(sm), 2), branch_path_length_with_long_root_m=round(length(sm) + length(root_b), 2),
                          cord_visible_length_m=round(_vbounds([cobjs[1]])[1].z - pole.z, 3), ribs=N_RIBS,
                          light=dict(type='point inside shade', watts_blender=LIGHT_W, kelvin=LIGHT_K, radius=0.035, z=round((M @ sh.axis(0.36)).z, 3)))
    LOG('v8 feature light: support', rep['support']); LOG('v8 feature light: lantern', rep['lantern'])
    return rep


def _guard(rep, step, fn, *a, **k):
    """run an optional step; on any error log it in the report and carry on (the module runs in one chain with every package)"""
    try:
        return fn(*a, **k)
    except Exception as e:
        import traceback
        rep.setdefault('errors', []).append(dict(step=step, error=repr(e), trace=traceback.format_exc()[-800:]))
        LOG('v8 feature light: step %s failed (%r); continuing' % (step, e))
        return None


def apply(log=print, spot=None):
    """defensive entry point: never raises into the shared chain. Returns the report; on a fatal error the report carries 'fatal'."""
    try:
        return _apply(log=log, spot=spot)
    except Exception as e:
        import traceback
        log('v8 feature light: FAILED, scene left with whatever was built so far: %r' % (e,))
        return dict(package='feature_light', fatal=repr(e), trace=traceback.format_exc()[-1500:])


# ---------------------------------------------------------------------------------------------------------------- verification
def _bvh(o, dg):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world
    verts = [mw @ v.co for v in me.vertices]; polys = [tuple(p.vertices) for p in me.polygons]
    oe.to_mesh_clear()
    return (BVHTree.FromPolygons(verts, polys), verts) if polys else (None, verts)


def _min_dist(ta, va, tb, vb, step=1):
    best = 9.0
    for v in va[::step]:
        r = tb.find_nearest(v, best)
        if r[0] is not None and r[3] < best: best = r[3]
    for v in vb[::step]:
        r = ta.find_nearest(v, best)
        if r[0] is not None and r[3] < best: best = r[3]
    return best


def check(rep=None):
    """1) zero intersections between the new objects and the rest of the scene (the stub's bearing faces sit 0.3 mm off the
    header and ceiling = contact, not overlap); 2) nothing floats: every new part is connected (overlap or <= 2 mm) through the
    others to the support (header + ceiling, or the existing beam); 3) clearances to the room."""
    rep = rep if rep is not None else {}
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    mine = [o for o in bpy.data.objects if o.type == 'MESH' and (o.name.startswith(PFX) or o.get(TAG))]
    T = {o.name: _bvh(o, dg) for o in mine}
    mn, mx = _vbounds(mine); lo = mn - Vector((1.0, 1.0, 1.0)); hi = mx + Vector((1.0, 1.0, 1.0))
    others = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o in mine or o.hide_render: continue
        a, b = _wbounds([o])
        if any(b[i] < lo[i] or a[i] > hi[i] for i in range(3)): continue
        others.append(o)
    OT = {o.name: _bvh(o, dg) for o in others}
    clashes = []
    for n, (t, v) in T.items():
        for on, (ot, ov) in OT.items():
            if t and ot and t.overlap(ot): clashes.append((n, on))
    # connectivity
    sup = rep.get('support', {})
    anchors = [n for n in OT if n == sup.get('from_header') or n == sup.get('name') or n in sup.get('between', ()) or n.startswith('Ceilings')
               or n.startswith('Floor') or n.startswith('Living – Ceiling pendant')]
    nodes = list(T) + anchors; adj = {n: set() for n in nodes}; contacts = []
    allT = dict(T); allT.update({n: OT[n] for n in anchors})
    for i, a in enumerate(nodes):
        for b in nodes[i + 1:]:
            if a in anchors and b in anchors: continue
            ta, va = allT[a]; tb, vb = allT[b]
            if not ta or not tb: continue
            if ta.overlap(tb): d = 0.0
            else: d = _min_dist(ta, va, tb, vb, step=1 if len(va) + len(vb) < 60000 else 3)
            if d <= 0.002:
                adj[a].add(b); adj[b].add(a); contacts.append((a, b, round(d * 1000, 2)))
    seen = set(anchors); stack = list(anchors)
    while stack:
        n = stack.pop()
        for m in adj[n]:
            if m not in seen: seen.add(m); stack.append(m)
    floating = [n for n in T if n not in seen]
    # clearances from the lantern itself (not the stub / rose)
    lant = [o for o in mine if not any(k in o.name for k in ('teak stub', 'teak noggin', 'brass rose', 'brass canopy', 'corner plant', 'dome opal'))]
    plant = [o for o in mine if 'corner plant' in o.name]
    lt = {o.name: T[o.name] for o in lant}
    def clear_to(pred, label):
        best = (9.0, None)
        for o in bpy.data.objects:
            if o.type != 'MESH' or o in mine or o.hide_render or not pred(o): continue
            if o.name not in OT: continue
            ot, ov = OT[o.name]
            if not ot: continue
            for n, (t, v) in lt.items():
                d = _min_dist(t, v, ot, ov, step=2)
                if d < best[0]: best = (d, o.name)
        return dict(what=label, min_m=round(best[0], 3) if best[1] else '> 1.0 (nothing within 1 m)', nearest=best[1])
    clear = [clear_to(lambda o: 'Curtain' in o.name or 'curtain' in o.name, 'curtains'),
             clear_to(lambda o: 'Lounge' in o.name or 'chair' in o.name.lower() or 'Armchair' in o.name, 'chairs'),
             clear_to(lambda o: any(k in o.name.lower() for k in ('lamp', 'pendant', 'spot', 'downlight')), 'other lamps / pendants / spots'),
             clear_to(lambda o: o.name in ('Walls',) or 'Wall' in o.name, 'walls (incl. the brick face)'),
             clear_to(lambda o: 'plant' in o.name.lower() or 'leaves' in o.name.lower() or 'pot' in o.name.lower(), 'plants'),
             clear_to(lambda o: 'sofa' in o.name.lower(), 'sofa'),
             clear_to(lambda o: 'track' in o.name.lower(), 'track spots'),
             clear_to(lambda o: 'beam' in o.name.lower() or 'ceiling' in o.name.lower(), 'beams / ceiling')]
    # far clearances computed from bounds (brick wall, fans, doors, other pendants)
    lmn, lmx = _vbounds(lant)
    far = {}
    far['to_brick_wall_x4.467_m'] = round(BRICK_X - lmx.x, 3)
    pap = [o for o in mine if 'shade paper' in o.name or 'shade ribs' in o.name]
    if pap: far['shade_to_brick_m'] = round(BRICK_X - _vbounds(pap)[1].x, 3)
    br = [o for o in mine if 'driftwood' in o.name or 'tendril' in o.name]
    if br: far['branch_or_roots_to_brick_m'] = round(BRICK_X - _vbounds(br)[1].x, 3)
    pend = [o for o in bpy.data.objects if o.parent is None and ('pendant' in o.name.lower() or 'fan' in o.name.lower()) and not o.name.startswith(PFX)]
    for o in pend:
        a, b = _wbounds(_fam(o))
        if a is None: continue
        dx = max(a.x - lmx.x, lmn.x - b.x, 0); dy = max(a.y - lmx.y, lmn.y - b.y, 0)
        far['to ' + o.name] = round(math.hypot(dx, dy), 3)
    # walkways: anything below 2.0 m over the slider strip / the dining-living route?
    # slider approach: south of y 0.46 (living package's measured line, coordinator note r2); dining/living route west of the girder
    walk = dict(slider_strip=dict(x=(1.031, 4.467), y=(-0.38, 0.46)), dining_living_route=dict(x=(-0.24, 1.031), y=(-0.41, 4.02)))
    low = {}
    for wn, z in walk.items():
        zmin = 9.0
        for n, (t, v) in lt.items():
            for p in v:
                if z['x'][0] <= p.x <= z['x'][1] and z['y'][0] <= p.y <= z['y'][1]: zmin = min(zmin, p.z)
        low[wn] = round(zmin, 3) if zmin < 9 else 'nothing over it'
    if plant:
        pt = [T[o.name] for o in plant]; best = 9.0
        for n, (t, v) in lt.items():
            for (ptt, pv) in pt:
                if t and ptt: best = min(best, _min_dist(t, v, ptt, pv, step=1))
        far['lantern_to_own_corner_plant_m'] = round(best, 3)
        far['corner_plant_top_z'] = round(_vbounds(plant)[1].z, 3)
    res = dict(intersections=clashes, floating=floating, contacts=contacts, clearances=clear, plan_clearances=far,
               lowest_point_over_walkways=low, lantern_bbox=[[round(v, 3) for v in lmn], [round(v, 3) for v in lmx]])
    LOG('v8 feature light CHECK: intersections %s; floating %s' % (clashes or 'none', floating or 'none'))
    for c in clear: LOG('   clearance', c)
    LOG('   plan clearances', far); LOG('   walkways', low)
    rep['check'] = res
    return rep


def write_log(rep, path=None):
    path = path or os.path.join(HERE, 'v8_feature_light.json')
    json.dump(rep, open(path, 'w'), indent=1, ensure_ascii=False, default=str)
    return path


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if len(args) < 2: sys.exit('usage: python3 v8_feature_light.py <in.blend> <out.blend> [spot]')
    src, dst = (os.path.abspath(a) for a in args[:2])
    if src == dst: sys.exit('refusing to overwrite the input blend')
    bpy.ops.wm.open_mainfile(filepath=src)
    rep = apply(log=print, spot=args[2] if len(args) > 2 else None)
    check(rep)
    print('log', write_log(rep))
    bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True)
    print('saved', dst)
