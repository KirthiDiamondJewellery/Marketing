"""v7 RIVER BACKDROP generator: a procedural 3D river landscape rendered ONCE into a float panorama band, used as the window view.

    python3 mods/v7_river.py <src.blend> <out.exr> [width=7168] [samples=64]   (v7_deck renders 6144 x 32 spp: ~10 min on 4 cores) [persp:<az>,<pitch>,<lens>,<out.jpg>]...

The landscape is built in a copy of the source scene (its 'Sun golden' lamp and its world sky image + mapping rotation are kept so the sun
direction, colour and the sky reflected in the water are exactly the scene's), everything else is deleted, and an equirectangular camera at the
deck eye point renders latitudes LAT0..LAT1 (deg) to an RGBA EXR (film transparent: alpha = 0 where the sky shows).

World (camera at the origin = deck eye, 1.5 m above the apartment floor; the floor is 40 m above the ground -> ground z = -41.5):
  - the building stands on the north bank of a wide (0.8-0.9 km) river that runs WSW -> ENE ~140 m south of it and bends north ~0.6 km east,
    so the lounge (looking S) and the bar (looking E) both look over water;
  - near bank (round 3): a long planted slope (28-48 m) down to an irregular water line: rough grass / dry grass / bare earth patches with a
    bump 'displacement', hummocks, a worn footpath on the bank top, a 2-4 m wet mud strip at the water line under a paler dried-silt band,
    reed / elephant-grass clumps at the edge, scrub and kans-grass tuft drifts over the slope, and irregular groves of mango, neem, banyan
    (aerial roots) and coconut palms (scale 0.6-1.6) with open glades; no cypress columns, no promenade, no lamp-posts;
  - sun for the landscape only: same azimuth, raised to ~26 deg with a 5 deg disc -> short, soft shadows;
  - water: silty olive near / blue-grey far, Principled Fresnel, four ripple scales (swell, wavelets, ripples, cat's-paws in wind patches),
    roughness 0.045-0.10; three wooden country boats; the old sand bar is gone;
  - far bank: a riparian belt broken into groves with gaps (stepped skyline), palms, plastered village houses in a few clusters, fields
    in a patchwork with groves, then wooded low hills (60-250 m) and a hazy ridge at 9-16 km;
  - aerial perspective: every landscape material fades towards the scene's own horizon sky colour in the view direction with distance.
"""
import bpy, bmesh, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix, noise as mnoise

Z0 = -41.5          # ground below the deck eye
ZW = Z0 - 3.0       # water surface
LAT0, LAT1 = -60.0, 10.0
EYE = (3.8, -2.4, 1.5)   # deck eye point in apartment coordinates (the pano centre)
# river centre line (x, y, half width) in metres relative to the pano centre
RIVER = np.array([(-9000, 9500, 480), (-4800, 4600, 450), (-2200, 1900, 420), (-1050, 700, 400), (-700, 60, 400), (-560, -330, 410), (-330, -560, 420), (0, -600, 430),
                  (520, -470, 410), (840, -170, 390), (960, 260, 380), (1020, 900, 380), (1250, 1900, 390), (1900, 3300, 400),
                  (3100, 5200, 420), (5200, 8200, 450), (8000, 12500, 480)], dtype=np.float64)
R_MIN, R_MAX, N_A, N_R = 18.0, 16500.0, 1536, 640

def _col(h):
    h = h.lstrip('#'); v = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)

# ------------------------------------------------------------------------------------------------ numpy noise
_PERM = np.random.RandomState(7).permutation(4096)
def _hash(ix, iy, s=0):
    return _PERM[(_PERM[(ix + s * 131) & 4095] + iy * 7 + s * 17) & 4095] / 4095.0
def vnoise(x, y, s=0):
    ix = np.floor(x).astype(np.int64); iy = np.floor(y).astype(np.int64); fx = x - ix; fy = y - iy
    ux = fx * fx * (3 - 2 * fx); uy = fy * fy * (3 - 2 * fy)
    a = _hash(ix, iy, s); b = _hash(ix + 1, iy, s); c = _hash(ix, iy + 1, s); d = _hash(ix + 1, iy + 1, s)
    return (a * (1 - ux) + b * ux) * (1 - uy) + (c * (1 - ux) + d * ux) * uy
def fbm(x, y, oct=5, s=0, lac=2.03, gain=0.5):
    t = np.zeros_like(x); a = 1.0; n = 0.0; f = 1.0
    for o in range(oct):
        t += a * vnoise(x * f + 17.3 * o, y * f - 9.1 * o, s + o); n += a; a *= gain; f *= lac
    return t / n
def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

def river_dist(X, Y):
    """distance to the centre line, interpolated half width, side (+1 = the building's (north/west) side)"""
    best = np.full(X.shape, 1e12); hw = np.zeros(X.shape); side = np.zeros(X.shape)
    for (ax, ay, aw), (bx, by, bw) in zip(RIVER[:-1], RIVER[1:]):
        dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy
        t = np.clip(((X - ax) * dx + (Y - ay) * dy) / L2, 0, 1); px = ax + t * dx; py = ay + t * dy
        d = np.hypot(X - px, Y - py); m = d < best
        best = np.where(m, d, best); hw = np.where(m, aw + t * (bw - aw), hw)
        cr = dx * (Y - ay) - dy * (X - ax); side = np.where(m, np.sign(cr), side)
    s0 = np.sign(RIVER_SIDE0) if RIVER_SIDE0 else 1.0
    return best, hw, side * s0
RIVER_SIDE0 = 0.0
def _side_of_origin():
    global RIVER_SIDE0
    RIVER_SIDE0 = 1.0; _, _, s = river_dist(np.array([0.0]), np.array([0.0])); RIVER_SIDE0 = float(s[0])

# ------------------------------------------------------------------------------------------------ terrain
def terrain(X, Y):
    """-> z, albedo (N,3 linear), wetness, tree / palm / reed / scrub / building-plot density (per m2)"""
    r = np.hypot(X, Y); th = np.arctan2(Y, X)
    dist, hw, side = river_dist(X, Y)
    near = side > 0
    # irregular water line (+-3 m) so the bank never reads as a ruled edge
    d = dist - hw + 3.0 * (fbm(X / 40.0, Y / 40.0, 3, 21) - 0.5) * 2.0          # d < 0 in the water
    d = d + np.where(near, 0.0, 22.0 * (fbm(X / 110.0, Y / 110.0, 3, 32) - 0.5))  # far bank: +-5-15 m irregular line
    # ---------------------------------------------------------------- relief
    undul = (fbm(X / 180.0, Y / 180.0, 4, 1) - 0.5) * 3.0
    hills = (sstep(1800, 6500, r) * sstep(200, 1600, d)) * (40 + 230 * fbm(X / 2600.0, Y / 2600.0, 5, 2) ** 1.6)
    ridge_amp = 420 + 520 * fbm(np.cos(th) * 3.0 + 11, np.sin(th) * 3.0 + 5, 4, 3) + 160 * fbm(X / 1500.0, Y / 1500.0, 4, 4)
    ridge = sstep(8500, 15500, r) * ridge_amp
    land = Z0 + undul * sstep(60, 400, r) + hills + ridge
    hum = (fbm(X / 14.0, Y / 14.0, 3, 22) - 0.5) * 0.9                          # hummocks / scrub mounds on the near bank
    land = np.where(near & (r < 600), Z0 + undul * 0.5 + hum, land)
    # near bank: a long planted slope (28-48 m) from the riverside land down to the water; far bank: 25-70 m soft bank
    bank_w = np.where(near, 28.0 + 20.0 * fbm(X / 120.0, Y / 120.0, 3, 15), 25.0 + 45.0 * fbm(X / 300.0, Y / 300.0, 3, 5))
    t = np.clip(d / bank_w, 0, 1); prof = np.where(near, t ** 0.75, t * t * (3 - 2 * t))
    z = ZW + 0.15 + (land - ZW - 0.15) * prof
    z = z + np.where(near & (d > 0) & (d < 60), hum * 0.6 * sstep(0, 8, d), 0.0)
    bed = ZW - 0.6 - 3.0 * sstep(0, 60, -d)
    z = np.where(d < 0, bed, z)
    # ---------------------------------------------------------------- albedo: rough grass / dry grass / bare earth, scrub-dark patches
    n1 = fbm(X / 35.0, Y / 35.0, 4, 6)[:, None]; n2 = fbm(X / 9.0, Y / 9.0, 3, 7)[:, None]; n3 = fbm(X / 3.0, Y / 3.0, 2, 23)[:, None]
    g1, g2, g3 = _col('#55642c'), _col('#78773f'), _col('#3f5126')
    dry = sstep(0.52, 0.72, fbm(X / 60.0, Y / 60.0, 3, 13))[:, None]
    alb = g1 * (1 - n1) + g2 * n1
    alb = alb * (1 - dry * 0.65) + _col('#94865a') * dry * 0.65
    lush = sstep(0.5, 0.7, fbm(X / 22.0, Y / 22.0, 3, 24))[:, None]
    alb = alb * (1 - lush * 0.6) + g3 * lush * 0.6
    bare = (sstep(0.62, 0.74, fbm(X / 16.0, Y / 16.0, 3, 25)) * near)[:, None]
    alb = alb * (1 - bare * 0.7) + _col('#7d6a50') * bare * 0.7
    # a worn earth footpath along the top of the bank
    pth = (near & (np.abs(d - (bank_w + 6.0 + 4.0 * (fbm(X / 80.0, Y / 80.0, 2, 26) - 0.5))) < 0.9) & (r > 40))[:, None].astype(float)
    alb = alb * (1 - pth * 0.8) + _col('#8e7a5e') * pth * 0.8
    alb = alb * (0.78 + 0.32 * n2) * (0.9 + 0.2 * n3)
    # silt / mud: a 2-4 m wet strip at the water line (dark), a paler dried-silt band above it
    wet = np.clip(sstep(6.0 + 2.0 * n1[:, 0], 1.0, d), 0, 1) * (d > -6)
    silt = (sstep(-0.5, 2.0, d) * sstep(8.0 + 4 * n1[:, 0], 3.5, d))[:, None]
    alb = alb * (1 - silt * 0.7) + _col('#8b7a5c') * (0.85 + 0.3 * n3) * silt * 0.7
    alb = alb * (1 - wet[:, None]) + _col('#4a3d2c') * (0.8 + 0.3 * n3) * (1 - 0.25 * sstep(1.5, 0.0, d))[:, None] * wet[:, None]
    # far side: field patchwork between 60 m and 2.6 km from the bank, groves
    ca, sa = math.cos(0.35), math.sin(0.35); u = (X * ca + Y * sa); v = (-X * sa + Y * ca)
    cu = np.floor(u / (90 + 60 * vnoise(v / 400.0, u / 400.0, 8))); cv = np.floor(v / 140.0)
    fid = _hash(cu.astype(np.int64), cv.astype(np.int64), 9)
    pal = np.array([_col(h) for h in ('#7f8c3f', '#9aa152', '#a7945f', '#6c8a3a', '#8c9246', '#b39a63', '#5f7d34')])
    fcol = pal[(fid * len(pal)).astype(int) % len(pal)] * (0.9 + 0.2 * n2)
    fields = ((~near) & (d > 60) & (d < 2600) & (r < 5000)).astype(float)
    grove = sstep(0.56, 0.64, fbm(X / 420.0, Y / 420.0, 4, 10))
    fz = (fields * (1 - grove))[:, None]; alb = alb * (1 - fz) + fcol * fz
    forest = _col('#34492a') * (0.8 + 0.4 * n1)
    fo = np.clip(grove * (~near) + sstep(2600, 4200, d) + sstep(1800, 4000, r) * 0.6, 0, 1)[:, None] * (1 - wet[:, None])
    alb = alb * (1 - fo) + forest * fo
    rock = sstep(0.62, 0.72, fbm(X / 900.0, Y / 900.0, 4, 11)) * sstep(3000, 8000, r)
    alb = alb * (1 - rock[:, None] * 0.6) + _col('#8a7d60') * rock[:, None] * 0.6
    # ---------------------------------------------------------------- vegetation densities (clustered, with open glades)
    clump = fbm(X / 45.0, Y / 45.0, 3, 12); clump2 = fbm(X / 110.0, Y / 110.0, 4, 14)
    # far bank: a riparian belt broken into groves with gaps, so the skyline steps up and down
    gap = sstep(0.40, 0.50, fbm(X / 120.0, Y / 120.0, 3, 27))
    rip = sstep(4.0, 10.0, d) * sstep(90.0, 40.0, d) * np.where(near, 0.0, 1.0) * gap
    # near bank: groves on the land, a broken tree line on the top of the slope, singles in the grass
    grove_n = near * (d > 10) * (r > 34) * sstep(0.52, 0.60, clump2) * (0.8 + 0.6 * clump)          # dense groves only (no lone lollipop trees)
    single = near * (d > 6) * (r > 34) * 0.0                               # no isolated lollipop trees
    far_grove = (~near) * grove * sstep(60, 120, d)
    td = 0.020 * (rip * (0.4 + clump)) + 0.028 * grove_n + 0.002 * single + 0.016 * far_grove + 0.0005 * fields + 0.012 * sstep(1800, 3000, r) * (d > 200)
    td = td * sstep(3600, 3000, r) * (d > 4)
    td = td * sstep(10.0, 14.0, np.hypot(X - 43.0, Y + 90.0))                    # the lone ball tree under the railing view (r6 review), probed at px 460,690
    pd = 0.004 * sstep(3.0, 7.0, d) * sstep(35.0, 20.0, d) * (~near) * gap
    pd = pd + 0.006 * near * sstep(2.0, 6.0, d) * sstep(45.0, 25.0, d) * sstep(0.55, 0.68, fbm(X / 35.0, Y / 35.0, 3, 28))
    pd = pd + 0.0008 * near * (d > 40) * (r > 30) * (r < 600) * sstep(0.55, 0.7, clump)
    pd = 0.5 * pd * sstep(2500, 2000, r)                                       # fewer palms
    alb = alb * (1.0 - 0.22 * np.clip(grove_n, 0, 1))[:, None]                 # leaf litter / shade-dark ground under the groves
    # reeds / elephant grass in clumps at the water line; scrub over the slope and in the grass
    rd = 0.40 * sstep(-3.0, 0.0, d) * sstep(9.0, 4.5, d) * sstep(0.36, 0.46, fbm(X / 30.0, Y / 30.0, 3, 16)) * sstep(3000, 2000, r)   # ~60 % of the shore, open landings between
    sd = 0.045 * near * (d > 5) * (d < 50) * sstep(0.30, 0.55, fbm(X / 12.0, Y / 12.0, 3, 17)) * (r > 25)
    sd = sd + 0.006 * near * (d > 45) * (r > 30) * sstep(0.45, 0.62, fbm(X / 20.0, Y / 20.0, 3, 20))
    sd = sd + 0.006 * (~near) * sstep(2, 6, d) * sstep(40, 20, d) * (r < 3000)
    # tall-grass / kans-grass tufts in drifts over the whole near bank (breaks the lawn read)
    gd = 0.22 * near * sstep(4.0, 7.0, d) * (r > 22) * (r < 700) * sstep(0.45, 0.62, fbm(X / 9.0, Y / 9.0, 3, 30)) * sstep(0.3, 0.6, fbm(X / 40.0, Y / 40.0, 2, 31)) * (1 - 0.7 * dry[:, 0])
    sd = np.stack([sd, gd])
    # village plots on the far bank (a few clusters of plastered houses + a ghat), set back from the water
    vil = 0.003 * (~near) * sstep(0.66, 0.74, fbm(X / 260.0, Y / 260.0, 3, 29)) * sstep(25, 45, d) * sstep(260, 160, d) * (r < 3200)
    alb = alb * 0.85
    return z, alb, wet, td, pd, rd, sd, vil
def build_terrain(coll):
    _side_of_origin()
    rr = R_MIN * (R_MAX / R_MIN) ** (np.arange(N_R) / (N_R - 1)); aa = np.arange(N_A) * 2 * math.pi / N_A
    A, Rr = np.meshgrid(aa, rr); X = (Rr * np.cos(A)).ravel(); Y = (Rr * np.sin(A)).ravel()
    # centre cap
    X = np.concatenate([[0.0], X]); Y = np.concatenate([[0.0], Y])
    z, alb, wet, td, pd, rd, sd, vil = terrain(X, Y); sd, gd = sd
    nv = len(X); co = np.column_stack([X, Y, z]).astype(np.float32)
    faces = []
    idx = lambda i, j: 1 + i * N_A + (j % N_A)
    J = np.arange(N_A)
    tri0 = np.column_stack([np.zeros(N_A, int), idx(0, J), idx(0, J + 1)])
    I, JJ = np.meshgrid(np.arange(N_R - 1), J, indexing='ij'); I = I.ravel(); JJ = JJ.ravel()
    q = np.column_stack([idx(I, JJ), idx(I + 1, JJ), idx(I + 1, JJ + 1), idx(I, JJ + 1)])
    me = bpy.data.meshes.new('RV terrain')
    loops = np.concatenate([tri0.ravel(), q.ravel()]).astype(np.int32)
    sizes = np.concatenate([np.full(N_A, 3), np.full(len(q), 4)]).astype(np.int32); starts = np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32)
    me.vertices.add(nv); me.vertices.foreach_set('co', co.ravel())
    me.loops.add(len(loops)); me.loops.foreach_set('vertex_index', loops)
    me.polygons.add(len(sizes)); me.polygons.foreach_set('loop_start', starts)
    me.update(calc_edges=True); me.validate()
    for nm, val in (('tdens', td), ('pdens', pd), ('rdens', rd), ('sdens', sd), ('gdens', gd), ('wet', wet), ('vdens', vil)):
        at = me.attributes.new(nm, 'FLOAT', 'POINT'); at.data.foreach_set('value', val.astype(np.float32))
    ca = me.color_attributes.new('alb', 'FLOAT_COLOR', 'POINT')
    ca.data.foreach_set('color', np.column_stack([alb, np.ones(nv)]).astype(np.float32).ravel())
    me.shade_smooth() if hasattr(me, 'shade_smooth') else None
    o = bpy.data.objects.new('RV terrain', me); coll.objects.link(o)
    print('terrain verts', nv, 'trees ~', int(_area_sum(X, Y, td)), 'palms ~', int(_area_sum(X, Y, pd)), flush=True)
    return o

def _area_sum(X, Y, dens):
    r = np.hypot(X, Y)[1:].reshape(N_R, N_A); dd = dens[1:].reshape(N_R, N_A)
    rr = r[:, 0]; dr = np.gradient(rr); return float((dd * (rr * dr)[:, None] * (2 * math.pi / N_A)).sum())

# ------------------------------------------------------------------------------------------------ materials
def _N(nt, kind, **kw):
    n = nt.nodes.new(kind if kind.startswith(('Shader', 'Geometry', 'Function')) else 'ShaderNode' + kind)
    for k, v in kw.items():
        if k.startswith('_'): setattr(n, k[1:], v)
        else: n.inputs[k.replace('_', ' ')].default_value = v
    return n
def _M(nt, op, a, b=None, clamp=False):
    n = _N(nt, 'Math', _operation=op, _use_clamp=clamp)
    for s, v in zip(n.inputs, (a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): s.default_value = v
        else: nt.links.new(v, s)
    return n.outputs[0]

SKY = {}
LIGHTS = bool(os.environ.get('RV_LIGHTS'))   # lights-only pass: only the village / ghat lamps (and their reflections) render
def haze(m, surf, k=5500.0, amax=0.85, warm=1.0, sunboost=1.6):
    """surface shader -> mix towards a smooth horizon haze colour (mean horizon colour of the scene sky, brightened towards the sun)"""
    nt = m.node_tree; L = nt.links.new
    if LIGHTS:                                   # no haze glow and no surface colour: the landscape is black, only emitters + water glossy remain
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
        if m.name.startswith('RV water'):
            gl = _N(nt, 'BsdfGlossy'); gl.inputs['Color'].default_value = (0.6, 0.6, 0.6, 1); gl.inputs['Roughness'].default_value = 0.06
            p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); L(p.inputs['Normal'].links[0].from_socket, gl.inputs['Normal']) if p.inputs['Normal'].is_linked else None
            L(gl.outputs[0], out.inputs['Surface'])
        else:
            bk = _N(nt, 'Emission'); bk.inputs['Strength'].default_value = 0.0; L(bk.outputs[0], out.inputs['Surface'])
        return
    geo = _N(nt, 'NewGeometry'); dt = _N(nt, 'VectorMath', _operation='DOT_PRODUCT'); L(geo.outputs['Incoming'], dt.inputs[0]); dt.inputs[1].default_value = tuple(-c for c in SKY['sun'])
    g = _M(nt, 'POWER', _M(nt, 'MAXIMUM', dt.outputs['Value'], 0.0), 6.0)
    em = _N(nt, 'Emission'); em.inputs['Color'].default_value = (*SKY['hcol'], 1)
    L(_M(nt, 'MULTIPLY', _M(nt, 'ADD', 1.0, _M(nt, 'MULTIPLY', g, sunboost)), SKY['strength'] * warm), em.inputs['Strength'])
    cam = _N(nt, 'CameraData')
    f = _M(nt, 'MULTIPLY', _M(nt, 'SUBTRACT', 1.0, _M(nt, 'EXPONENT', _M(nt, 'DIVIDE', cam.outputs['View Distance'], -k))), amax)
    mx = _N(nt, 'MixShader'); L(f, mx.inputs[0]); L(surf, mx.inputs[1]); L(em.outputs[0], mx.inputs[2])
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); L(mx.outputs[0], out.inputs['Surface'])

def _newmat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); return m, nt, p

def m_terrain():
    m, nt, p = _newmat('RV terrain'); L = nt.links.new
    at = _N(nt, 'Attribute', _attribute_name='alb'); wa = _N(nt, 'Attribute', _attribute_name='wet'); tc = _N(nt, 'TexCoord')
    n = _N(nt, 'TexNoise', Scale=0.08, Detail=6.0, Roughness=0.62); L(tc.outputs['Object'], n.inputs['Vector'])
    n2 = _N(nt, 'TexNoise', Scale=0.9, Detail=4.0, Roughness=0.6); L(tc.outputs['Object'], n2.inputs['Vector'])
    n3 = _N(nt, 'TexNoise', Scale=6.0, Detail=3.0); L(tc.outputs['Object'], n3.inputs['Vector'])
    mul = _N(nt, 'Mix', _data_type='RGBA', _blend_type='MULTIPLY'); mul.inputs[0].default_value = 1.0
    L(at.outputs['Color'], mul.inputs[6])
    mr = _N(nt, 'MapRange'); L(n.outputs[0], mr.inputs[0]); mr.inputs[1].default_value = 0.3; mr.inputs[2].default_value = 0.7; mr.inputs[3].default_value = 0.78; mr.inputs[4].default_value = 1.15
    cm = _N(nt, 'CombineColor'); [L(mr.outputs[0], cm.inputs[i]) for i in range(3)]; L(cm.outputs[0], mul.inputs[7])
    L(mul.outputs[2], p.inputs['Base Color'])
    # wet mud is glossy, grass / soil matte
    L(_M(nt, 'SUBTRACT', 0.95, _M(nt, 'MULTIPLY', _N(nt, 'Math', _operation='MINIMUM').outputs[0] if False else wa.outputs['Fac'], 0.75)), p.inputs['Roughness'])
    hh = _M(nt, 'ADD', _M(nt, 'MULTIPLY', n2.outputs[0], 1.0), _M(nt, 'MULTIPLY', n3.outputs[0], 0.35))
    b = _N(nt, 'Bump', Strength=0.9, Distance=1.2); L(hh, b.inputs['Height']); L(b.outputs[0], p.inputs['Normal'])
    haze(m, p.outputs[0]); return m

def m_water():
    """silty river: olive-green near, blue-grey far (Fresnel from the Principled specular), multi-scale wind ripples so the sky and sun
    reflections break into streaks and glitter instead of a mirror blob"""
    m, nt, p = _newmat('RV water'); L = nt.links.new
    p.inputs['IOR'].default_value = 1.333
    cam = _N(nt, 'CameraData'); gm = _M(nt, 'MINIMUM', _M(nt, 'DIVIDE', cam.outputs['View Distance'], 900.0), 1.0)
    bc = _N(nt, 'Mix', _data_type='RGBA'); L(gm, bc.inputs[0]); bc.inputs[6].default_value = (0.052, 0.058, 0.032, 1); bc.inputs[7].default_value = (0.030, 0.042, 0.046, 1)
    L(bc.outputs[2], p.inputs['Base Color'])
    tc = _N(nt, 'TexCoord'); mp = _N(nt, 'Mapping'); mp.inputs['Scale'].default_value = (1.0, 2.6, 1.0); mp.inputs['Rotation'].default_value = (0, 0, 0.5)
    L(tc.outputs['Object'], mp.inputs['Vector'])
    # four ripple scales: ~25 m swell, ~4 m wavelets, ~0.8 m ripples, ~0.2 m cat's-paws (wind patches modulate the small ones)
    sw = _N(nt, 'TexNoise', Scale=0.04, Detail=2.0); L(mp.outputs[0], sw.inputs['Vector'])
    w1 = _N(nt, 'TexNoise', Scale=0.25, Detail=3.0, Roughness=0.55); L(mp.outputs[0], w1.inputs['Vector'])
    w2 = _N(nt, 'TexNoise', Scale=1.3, Detail=3.0, Roughness=0.5); L(mp.outputs[0], w2.inputs['Vector'])
    w3 = _N(nt, 'TexNoise', Scale=5.0, Detail=2.0); L(mp.outputs[0], w3.inputs['Vector'])
    wind = _N(nt, 'TexNoise', Scale=0.012, Detail=2.0); L(tc.outputs['Object'], wind.inputs['Vector'])
    wf = _N(nt, 'MapRange'); L(wind.outputs[0], wf.inputs[0]); wf.inputs[1].default_value = 0.35; wf.inputs[2].default_value = 0.65; wf.inputs[3].default_value = 0.35; wf.inputs[4].default_value = 1.0
    small = _M(nt, 'MULTIPLY', _M(nt, 'ADD', _M(nt, 'MULTIPLY', w2.outputs[0], 0.35), _M(nt, 'MULTIPLY', w3.outputs[0], 0.12)), wf.outputs[0])
    h = _M(nt, 'ADD', _M(nt, 'ADD', _M(nt, 'MULTIPLY', sw.outputs[0], 3.0), _M(nt, 'MULTIPLY', w1.outputs[0], 1.0)), small)
    w4 = _N(nt, 'TexNoise', Scale=14.0, Detail=2.0); L(mp.outputs[0], w4.inputs['Vector'])
    near_f = _N(nt, 'MapRange'); L(cam.outputs['View Distance'], near_f.inputs[0]); near_f.inputs[1].default_value = 400.0; near_f.inputs[2].default_value = 2500.0; near_f.inputs[3].default_value = 1.0; near_f.inputs[4].default_value = 0.0
    h = _M(nt, 'ADD', h, _M(nt, 'MULTIPLY', _M(nt, 'MULTIPLY', w4.outputs[0], 0.6), near_f.outputs[0]))   # ~0.1 near-field ripple (breaks the sun glint)
    b = _N(nt, 'Bump', Strength=0.45, Distance=0.6); L(h, b.inputs['Height']); L(b.outputs[0], p.inputs['Normal'])
    # roughness 0.05-0.10: calm patches slightly glossier than wind patches
    L(_M(nt, 'ADD', 0.018, _M(nt, 'MULTIPLY', wf.outputs[0], 0.03)), p.inputs['Roughness'])     # sharp: the sun breaks into glitter
    haze(m, p.outputs[0], k=8000.0, amax=0.75, sunboost=0.25); return m        # no milky sun bloom on the water

def m_leaves():
    m, nt, p = _newmat('RV leaves'); L = nt.links.new
    oi = _N(nt, 'ObjectInfo'); rp = _N(nt, 'ValToRGB'); el = rp.color_ramp.elements
    stops = [(0.0, '#2b3d1c'), (0.3, '#3a5124'), (0.55, '#476129'), (0.8, '#58702e'), (1.0, '#76803a')]
    for i, (pos, h) in enumerate(stops):
        e = el[i] if i < 2 else el.new(pos); e.position = pos; e.color = (*_col(h), 1)
    L(oi.outputs['Random'], rp.inputs[0])
    tc = _N(nt, 'TexCoord'); n = _N(nt, 'TexNoise', Scale=2.2, Detail=3.0); L(tc.outputs['Object'], n.inputs['Vector'])
    mr = _N(nt, 'MapRange'); L(n.outputs[0], mr.inputs[0]); mr.inputs[3].default_value = 0.65; mr.inputs[4].default_value = 1.25
    mul = _N(nt, 'Mix', _data_type='RGBA', _blend_type='MULTIPLY'); mul.inputs[0].default_value = 1.0; L(rp.outputs[0], mul.inputs[6])
    cm = _N(nt, 'CombineColor'); [L(mr.outputs[0], cm.inputs[i]) for i in range(3)]; L(cm.outputs[0], mul.inputs[7])
    L(mul.outputs[2], p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.7
    vo = _N(nt, 'TexVoronoi', Scale=4.5); L(tc.outputs['Object'], vo.inputs['Vector'])
    hh = _M(nt, 'ADD', _M(nt, 'MULTIPLY', vo.outputs['Distance'], -0.6), n.outputs[0])
    b = _N(nt, 'Bump', Strength=1.0, Distance=0.35); L(hh, b.inputs['Height']); L(b.outputs[0], p.inputs['Normal'])
    dk = _N(nt, 'MapRange'); L(vo.outputs['Distance'], dk.inputs[0]); dk.inputs[1].default_value = 0.0; dk.inputs[2].default_value = 0.6; dk.inputs[3].default_value = 1.0; dk.inputs[4].default_value = 0.72
    cm2 = _N(nt, 'CombineColor'); [L(dk.outputs[0], cm2.inputs[i]) for i in range(3)]
    mul2 = _N(nt, 'Mix', _data_type='RGBA', _blend_type='MULTIPLY'); mul2.inputs[0].default_value = 1.0; L(mul.outputs[2], mul2.inputs[6]); L(cm2.outputs[0], mul2.inputs[7])
    L(mul2.outputs[2], p.inputs['Base Color'])
    tr = _N(nt, 'BsdfTranslucent'); L(mul.outputs[2], tr.inputs['Color'])
    mx = _N(nt, 'MixShader'); mx.inputs[0].default_value = 0.3; L(p.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2])
    haze(m, mx.outputs[0]); return m

def m_simple(name, hexc, rough=0.8):
    m, nt, p = _newmat(name); p.inputs['Base Color'].default_value = (*_col(hexc), 1); p.inputs['Roughness'].default_value = rough
    haze(m, p.outputs[0]); return m

# ------------------------------------------------------------------------------------------------ prototypes (leaf-card foliage)
SPECIES = {  # leaf colour stops (dark -> light) per species
    'mango': ['#1a2a14', '#22341a', '#2a3a1e', '#34482a'],          # dark glossy domes
    'neem': ['#5a7a2c', '#6c8c34', '#7e9c3e', '#93ac4c'],           # light yellow-green, fine and airy
    'banyan': ['#26401c', '#344f22', '#425e29', '#516c30'],
    'palm': ['#4a5e2a', '#5c7032', '#6e823a', '#849244'],
    'scrub': ['#46552a', '#5a6a32', '#6f7a3c', '#878a4a'],
    'reed': ['#6f7440', '#868a4c', '#9c9558', '#b0a468'],
    'kans': ['#a39a6a', '#b8ae80', '#cdc49a', '#e2dbc0'],           # kans / elephant grass with pale plumes
    'tuft': ['#5e5f2e', '#77733a', '#928a4c', '#a89a5e'],
}
def m_leafcard(name, stops, trans=0.30, leaf=True, rough=0.62, spec=0.35):
    """leaf-cluster card: colour ramp per object / noise; with leaf=True each triangle is alpha-cut to an ovate leaf (UVMap: tip (0.5, 1),
    base corners (0, 0) / (1, 0)); Principled + 30 % translucency, roughness ~0.6 so cards do not glint white"""
    m, nt, p = _newmat(name); L = nt.links.new
    oi = _N(nt, 'ObjectInfo'); tc = _N(nt, 'TexCoord')
    n = _N(nt, 'TexNoise', Scale=0.35, Detail=2.0); L(tc.outputs['Object'], n.inputs['Vector'])
    vo = _N(nt, 'TexVoronoi', Scale=3.0); L(tc.outputs['Object'], vo.inputs['Vector'])
    t = _M(nt, 'ADD', _M(nt, 'MULTIPLY', oi.outputs['Random'], 0.45), _M(nt, 'ADD', _M(nt, 'MULTIPLY', n.outputs[0], 0.35), _M(nt, 'MULTIPLY', vo.outputs['Color'] if False else vo.outputs['Distance'], 0.3)))
    rp = _N(nt, 'ValToRGB'); el = rp.color_ramp.elements
    for i, h in enumerate(stops):
        pos = 0.1 + 0.8 * i / (len(stops) - 1); e = el[i] if i < 2 else el.new(pos); e.position = pos; e.color = (*_col(h), 1)
    L(t, rp.inputs[0]); L(rp.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = rough
    try: p.inputs['Specular IOR Level'].default_value = spec
    except Exception: pass
    tr = _N(nt, 'BsdfTranslucent'); L(rp.outputs[0], tr.inputs['Color'])
    mx = _N(nt, 'MixShader'); mx.inputs[0].default_value = trans; L(p.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2])
    haze(m, mx.outputs[0])
    if leaf:
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); hz = out.inputs['Surface'].links[0].from_socket
        uv = _N(nt, 'UVMap'); uv.uv_map = 'UVMap'; sp = _N(nt, 'SeparateXYZ'); L(uv.outputs[0], sp.inputs[0])
        u, v = sp.outputs['X'], sp.outputs['Y']
        w = _M(nt, 'MULTIPLY', _M(nt, 'MULTIPLY', _M(nt, 'SUBTRACT', 1.0, v), _M(nt, 'MINIMUM', _M(nt, 'MULTIPLY', v, 3.0), 1.0)), 0.48)
        inside = _M(nt, 'LESS_THAN', _M(nt, 'ABSOLUTE', _M(nt, 'SUBTRACT', u, 0.5)), w)
        tp = _N(nt, 'BsdfTransparent'); cut = _N(nt, 'MixShader'); L(inside, cut.inputs[0]); L(tp.outputs[0], cut.inputs[1]); L(hz, cut.inputs[2])
        L(cut.outputs[0], out.inputs['Surface'])
    return m

def _trunk(bm, base, top, r0, r1, seg=6):
    d = Vector(top) - Vector(base); q = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    g = bmesh.ops.create_cone(bm, cap_ends=False, segments=seg, radius1=r0, radius2=r1, depth=d.length)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((Vector(base) + Vector(top)) / 2) @ q, verts=g['verts'])

def _cards(bm, rng, c, r, n, size, squash=0.8, shell=0.55):
    """n random leaf-cluster triangles filling a sphere clump (centre c, radius r), denser towards its surface"""
    for k in range(n):
        while True:
            q = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
            if q.length <= 1: break
        q = q.normalized() * (shell + (1 - shell) * rng.random() ** 0.5) * q.length ** 0.2
        p = Vector((c[0] + q.x * r, c[1] + q.y * r, c[2] + q.z * r * squash))
        s = size * rng.uniform(0.6, 1.3)
        a = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.6, 0.6))).normalized()
        b = a.cross(Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))).normalized()
        v0 = bm.verts.new(p + a * s); v1 = bm.verts.new(p - a * s * 0.5 + b * s * 0.85); v2 = bm.verts.new(p - a * s * 0.5 - b * s * 0.85)
        bm.faces.new((v0, v1, v2))

def _crown(bm, rng, rxy, rz, zc, nclump, cards, size, flat=False, squash=0.8):
    """irregular crown: nclump sub-clumps on an ellipsoid (a flat layer for umbrella trees), filled with leaf-cluster cards; gaps stay open"""
    cs = []
    for k in range(nclump):
        while True:
            q = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.2 if flat else -0.7, 1)))
            if q.length <= 1: break
        cs.append((q.x * rxy * 0.8, q.y * rxy * 0.8, zc + q.z * rz * 0.7))
    for c in cs:
        _cards(bm, rng, c, rxy * rng.uniform(0.28, 0.42), cards // nclump, size, squash)
    return cs

def _branches(bmT, rng, H0, cs, r0):
    for c in cs[:6]:
        _trunk(bmT, (0, 0, H0), (c[0] * 0.8, c[1] * 0.8, c[2] - 0.6), r0, r0 * 0.4, 5)

def make_tree(name, kind, seed, mats, bark, coll):
    rng = random.Random(seed); bmL = bmesh.new(); bmT = bmesh.new()
    if kind == 'mango':                       # dense dark dome, low-branching, crown nearly to the ground
        H = rng.uniform(8, 12); cr = rng.uniform(4.2, 5.8); zc = H * 0.58
        _trunk(bmT, (0, 0, -0.5), (0, 0, H * 0.25), 0.36, 0.28, 7)
        cs = _crown(bmL, rng, cr, cr * 0.75, zc, 12, 9000, 0.32); _branches(bmT, rng, H * 0.22, cs, 0.16)
    elif kind == 'neem':                      # taller, airy, finer leaves, an open irregular crown
        H = rng.uniform(10, 15); cr = rng.uniform(3.6, 5.0); zc = H * 0.64
        _trunk(bmT, (0, 0, -0.5), (rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), H * 0.48), 0.3, 0.17, 7)
        cs = _crown(bmL, rng, cr, cr * 0.9, zc, 16, 5200, 0.22); _branches(bmT, rng, H * 0.42, cs, 0.12)
    elif kind == 'banyan':                    # very wide low dome on several trunks, aerial roots hanging from the limbs
        H = rng.uniform(11, 15); cr = rng.uniform(9.0, 12.0); zc = H * 0.66
        for k in range(4):
            a_ = rng.uniform(0, 2 * math.pi); rr = rng.uniform(0.0, 1.4)
            _trunk(bmT, (math.cos(a_) * rr, math.sin(a_) * rr, -0.5), (math.cos(a_) * rr * 1.5, math.sin(a_) * rr * 1.5, H * 0.42), 0.55 if k == 0 else 0.3, 0.3, 8)
        cs = _crown(bmL, rng, cr, cr * 0.38, zc, 22, 14000, 0.36, flat=True, squash=0.65); _branches(bmT, rng, H * 0.4, cs, 0.22)
        for k in range(26):
            a_ = rng.uniform(0, 2 * math.pi); rr = cr * rng.uniform(0.25, 0.8); x, y = math.cos(a_) * rr, math.sin(a_) * rr
            ztop = zc - cr * 0.38 * 0.5; zb = rng.uniform(-0.3, ztop * 0.6)
            _trunk(bmT, (x, y, zb), (x + rng.uniform(-0.1, 0.1), y + rng.uniform(-0.1, 0.1), ztop), rng.uniform(0.03, 0.09), 0.03, 4)
    elif kind == 'scrub':
        H = rng.uniform(1.0, 2.2)
        for k in range(rng.randint(4, 7)):
            c = (rng.uniform(-2.2, 2.2), rng.uniform(-2.2, 2.2), H * 0.4); _cards(bmL, rng, c, H * rng.uniform(0.4, 0.6), 420, 0.22, 0.5)   # low, spreading thicket
    elif kind == 'tuft':
        for k in range(rng.randint(40, 70)):
            a = rng.uniform(0, 2 * math.pi); rr = rng.uniform(0, 0.5); x, y = math.cos(a) * rr, math.sin(a) * rr; h = rng.uniform(0.5, 1.3)
            lean = Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0.1, 0.5); w = rng.uniform(0.03, 0.06); side = Vector((-math.sin(a), math.cos(a), 0)) * w
            base = Vector((x, y, -0.2)); top = base + Vector((0, 0, h)) + lean
            v0 = bmL.verts.new(base - side); v1 = bmL.verts.new(base + side); v2 = bmL.verts.new(top); bmL.faces.new((v0, v1, v2))
    elif kind == 'kans':                      # elephant / kans grass: 1.2-2.5 m arching blades with pale plume cards
        for k in range(160):
            a = rng.uniform(0, 2 * math.pi); rr = rng.uniform(0, 1.6) ** 0.8; x, y = math.cos(a) * rr, math.sin(a) * rr; h = rng.uniform(1.2, 2.5)
            lean = Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0.2, 0.9); w = rng.uniform(0.02, 0.035); side = Vector((-math.sin(a), math.cos(a), 0)) * w
            base = Vector((x, y, -0.3)); top = base + Vector((0, 0, h)) + lean
            v0 = bmL.verts.new(base - side); v1 = bmL.verts.new(base + side); v2 = bmL.verts.new(top); bmL.faces.new((v0, v1, v2))
            if k % 4 == 0:
                pl = top + Vector((0, 0, 0.35)) + lean * 0.2; s2 = side * 2.2
                v0 = bmL.verts.new(top - s2); v1 = bmL.verts.new(top + s2); v2 = bmL.verts.new(pl); bmL.faces.new((v0, v1, v2))
    elif kind == 'reed':
        for k in range(110):
            a = rng.uniform(0, 2 * math.pi); rr = rng.uniform(0, 1.3) ** 0.7; x, y = math.cos(a) * rr, math.sin(a) * rr; h = rng.uniform(1.2, 2.6)
            lean = Vector((rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), 0)); w = rng.uniform(0.015, 0.03); side = Vector((-math.sin(a), math.cos(a), 0)) * w
            base = Vector((x, y, -0.3)); top = base + Vector((0, 0, h)) + lean
            v0 = bmL.verts.new(base - side); v1 = bmL.verts.new(base + side); v2 = bmL.verts.new(top); bmL.faces.new((v0, v1, v2))
    elif kind == 'palm':
        H = rng.uniform(12, 22); lean = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)).normalized() * rng.uniform(1.2, 4.5)
        pts = [Vector((0, 0, -0.5)) + lean * (t * t) + Vector((0, 0, H * t)) for t in np.linspace(0, 1, 8)]
        for a, b in zip(pts[:-1], pts[1:]): _trunk(bmT, a, b, 0.19, 0.16, 6)
        top = pts[-1]
        for k in range(rng.randint(22, 28)):
            az = 2 * math.pi * k / 24 + rng.uniform(-0.2, 0.2); el = rng.uniform(-0.45, 0.8); Lf = rng.uniform(4.0, 5.6)
            dirv = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))); side = Vector((-math.sin(az), math.cos(az), 0))
            droop = rng.uniform(1.4, 2.4)
            for i in range(1, 26):
                t = i / 25; p = top + dirv * (Lf * t) - Vector((0, 0, droop * t * t))
                ll = 0.85 * math.sin(math.pi * min(1.0, 0.15 + t)) + 0.15
                for sg in (-1, 1):
                    tip = p + side * sg * ll * 0.8 + Vector((0, 0, -ll * 0.55)) + dirv * 0.12
                    v0 = bmL.verts.new(p); v1 = bmL.verts.new(p + dirv * 0.06); v2 = bmL.verts.new(tip); bmL.faces.new((v0, v1, v2))
    uvl = bmL.loops.layers.uv.get('UVMap') or bmL.loops.layers.uv.new('UVMap')
    for f in bmL.faces:
        if len(f.loops) == 3:
            for lp, c in zip(f.loops, ((0.5, 1.0), (0.0, 0.0), (1.0, 0.0))): lp[uvl].uv = c
    for f in bmT.faces: f.material_index = 1
    me_t = bpy.data.meshes.new('tmp'); bmT.to_mesh(me_t); bmT.free(); bmL.from_mesh(me_t); bpy.data.meshes.remove(me_t)
    me = bpy.data.meshes.new(name); bmL.to_mesh(me); bmL.free(); me.materials.append(mats[kind]); me.materials.append(bark)
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    return o

def build_prototypes():
    bark = m_simple('RV bark', '#3b342c', 0.85)
    mats = {k: m_leafcard('RV leaves ' + k, v, 0.25 if k in ('reed', 'kans') else 0.30, leaf=k in ('mango', 'neem', 'banyan', 'scrub'),
                          rough=0.45 if k == 'mango' else 0.62, spec=0.45 if k == 'mango' else 0.3) for k, v in SPECIES.items()}
    cols = {}
    plan = {'tdens': (('mango', 4), ('neem', 4), ('banyan', 2)), 'pdens': (('palm', 4),), 'rdens': (('reed', 3), ('kans', 3)), 'sdens': (('scrub', 3),), 'gdens': (('tuft', 3),)}
    k = 0
    for att, kinds in plan.items():
        c = bpy.data.collections.new('RV protos ' + att); cols[att] = c
        for kind, n in kinds:
            for i in range(n): make_tree(f'RV {kind} {i}', kind, 100 + k, mats, bark, c); k += 1
    c = bpy.data.collections.new('RV protos vdens'); cols['vdens'] = c
    walls = [m_simple('RV house ' + h, h, 0.85) for h in ('#d8ccb2', '#cdb894', '#e2d9c6', '#b9a27c', '#c98f6a')]
    roof = m_simple('RV house opening', '#2a2420', 0.9)
    for i in range(6): make_house(f'RV house {i}', 300 + i, walls, roof, c)
    return cols

def m_lamp():
    m = bpy.data.materials.get('RV lamp')
    if m: return m
    m = bpy.data.materials.new('RV lamp'); m.use_nodes = True; nt = m.node_tree; out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    for n in list(nt.nodes):
        if n.name != out.name: nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    em = nt.nodes.new('ShaderNodeEmission'); bb = nt.nodes.new('ShaderNodeBlackbody'); bb.inputs['Temperature'].default_value = 2400.0
    nt.links.new(bb.outputs[0], em.inputs['Color']); em.inputs['Strength'].default_value = 90.0 if LIGHTS else 0.0
    if not LIGHTS:                                # day: a dark window / unlit lamp
        df = nt.nodes.new('ShaderNodeBsdfDiffuse'); df.inputs['Color'].default_value = (0.03, 0.025, 0.02, 1); nt.links.new(df.outputs[0], out.inputs['Surface'])
    else: nt.links.new(em.outputs[0], out.inputs['Surface'])
    return m

def make_house(name, seed, walls, roof, coll):
    """a cluster of 2-5 flat-roofed plastered houses (1-3 storeys, parapets, a few dark openings) on one plot, ~14 x 14 m"""
    rng = random.Random(seed); bm = bmesh.new(); dark = len(walls)
    for k in range(rng.randint(2, 5)):
        w, dpt, h = rng.uniform(4, 8), rng.uniform(4, 8), 3.1 * rng.randint(1, 3); x, y = rng.uniform(-5, 5), rng.uniform(-5, 5)
        g = bmesh.ops.create_cube(bm, size=1.0); mi = rng.randrange(len(walls))
        for v in g['verts']: v.co = Vector((x + v.co.x * w, y + v.co.y * dpt, -0.5 + (v.co.z + 0.5) * (h + 0.5)))
        for f in {f for v in g['verts'] for f in v.link_faces}: f.material_index = mi
        for j in range(rng.randint(1, 4)):                  # dark window / door openings on the river face
            wz = -0.5 + 1.0 + 3.1 * rng.randrange(max(1, int(h / 3.1))); wx = x + rng.uniform(-w / 2 + 0.8, w / 2 - 0.8)
            q = bmesh.ops.create_cube(bm, size=1.0)
            for v in q['verts']: v.co = Vector((wx + v.co.x * 0.9, y - dpt / 2 - 0.02 + v.co.y * 0.06, wz + v.co.z * 1.3))
            for f in {f for v in q['verts'] for f in v.link_faces}: f.material_index = dark
    for f in bm.faces:
        if f.material_index == dark and rng.random() < 0.6: f.material_index = dark + 1
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in walls: me.materials.append(m)
    me.materials.append(roof); me.materials.append(m_lamp())
    o = bpy.data.objects.new(name, me); coll.objects.link(o); return o

# ------------------------------------------------------------------------------------------------ scatter (geometry nodes)
SCALES = {'tdens': (0.6, 1.6), 'pdens': (0.65, 1.35), 'rdens': (0.9, 1.6), 'sdens': (0.5, 1.5), 'gdens': (0.5, 1.9), 'vdens': (0.8, 1.2)}
def add_scatter(terr, cols):
    ng = bpy.data.node_groups.new('RV scatter', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = ng.nodes; L = ng.links.new; gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput'); join = N.new('GeometryNodeJoinGeometry')
    L(gi.outputs[0], join.inputs[0])
    for si, (att, coll) in enumerate(cols.items()):
        seed = 3 + 6 * si; smin, smax = SCALES[att]
        na = N.new('GeometryNodeInputNamedAttribute'); na.data_type = 'FLOAT'; na.inputs['Name'].default_value = att
        dp = N.new('GeometryNodeDistributePointsOnFaces'); dp.distribute_method = 'RANDOM'; dp.inputs['Seed'].default_value = seed
        L(gi.outputs[0], dp.inputs['Mesh']); L(na.outputs[0] if na.outputs[0].enabled else [s for s in na.outputs if s.enabled][0], dp.inputs['Density'])
        ci = N.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = coll; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
        rv = N.new('FunctionNodeRandomValue'); rv.data_type = 'FLOAT_VECTOR'
        mins = [s for s in rv.inputs if s.name == 'Min' and s.enabled]; maxs = [s for s in rv.inputs if s.name == 'Max' and s.enabled]
        mins[0].default_value = (0, 0, 0); maxs[0].default_value = (0, 0, 2 * math.pi); rv.inputs['Seed'].default_value = seed + 1
        e2r = N.new('FunctionNodeEulerToRotation'); L([s for s in rv.outputs if s.enabled][0], e2r.inputs[0])
        rs = N.new('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'
        [s for s in rs.inputs if s.name == 'Min' and s.enabled][0].default_value = smin; [s for s in rs.inputs if s.name == 'Max' and s.enabled][0].default_value = smax; rs.inputs['Seed'].default_value = seed + 2
        ri = N.new('FunctionNodeRandomValue'); ri.data_type = 'INT'
        [s for s in ri.inputs if s.name == 'Min' and s.enabled][0].default_value = 0; [s for s in ri.inputs if s.name == 'Max' and s.enabled][0].default_value = 99; ri.inputs['Seed'].default_value = seed + 3
        ip = N.new('GeometryNodeInstanceOnPoints'); L(dp.outputs['Points'], ip.inputs['Points']); L(ci.outputs[0], ip.inputs['Instance'])
        ip.inputs['Pick Instance'].default_value = True; L([s for s in ri.outputs if s.enabled][0], ip.inputs['Instance Index'])
        L(e2r.outputs[0], ip.inputs['Rotation']); L([s for s in rs.outputs if s.enabled][0], ip.inputs['Scale'])
        L(ip.outputs[0], join.inputs[0])
    L(join.outputs[0], go.inputs[0])
    md = terr.modifiers.new('RV scatter', 'NODES'); md.node_group = ng


def build_boats(coll):
    wood = m_simple('RV boat wood', '#5a3a22', 0.7); canopy = m_simple('RV boat canopy', '#6d5a3c', 0.9); paint = m_simple('RV boat paint', '#2d5d6a', 0.6)
    for i, (x, y, az, L_, cov) in enumerate(((210, -330, 15, 8.5, True), (-420, -540, -5, 7.0, False), (640, -120, 60, 9.0, True), (-80, -910, 10, 6.5, False))):
        bm = bmesh.new(); g = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=1.0)
        for v in g['verts']:
            if v.co.z > 0: v.co.z = 0.0
            v.co = Vector((v.co.x * L_ / 2, v.co.y * 0.85, v.co.z * 0.75 + 0.25 + 0.25 * (abs(v.co.x)) ** 4))
        me = bpy.data.meshes.new(f'RV boat {i}'); bm.to_mesh(me); bm.free(); me.materials.append(wood if i % 2 else paint)
        o = bpy.data.objects.new(f'RV boat {i}', me); coll.objects.link(o); o.location = (x, y, ZW - 0.3); o.rotation_euler = (0, 0, math.radians(az))
        if cov:
            bm = bmesh.new(); g = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=1.0)
            for v in g['verts']: v.co = Vector((v.co.x * L_ * 0.18, v.co.y * 0.8, max(0.0, v.co.z) * 0.9 + 0.3))
            me = bpy.data.meshes.new(f'RV boat cover {i}'); bm.to_mesh(me); bm.free(); me.materials.append(canopy)
            c = bpy.data.objects.new(f'RV boat cover {i}', me); coll.objects.link(c); c.parent = o; c.location = (-L_ * 0.1, 0, 0.2)

def _m_clear(name, hexc, rough=0.8):
    """landmark material with ~30 % less aerial haze, so the ghat / temple read at 1 km"""
    m, nt, p = _newmat(name); p.inputs['Base Color'].default_value = (*_col(hexc), 1); p.inputs['Roughness'].default_value = rough
    haze(m, p.outputs[0], k=9500.0, amax=0.5); return m

def build_ghat(coll, az_deg=-82.0):
    """a 50 m sandstone ghat (10 steps of 0.45 m, #b89a72) with three chhatris and moored boats, and a 22 m ochre / white shikhara temple
    behind it, on the far bank where the azimuth az_deg meets it (centre of the lounge / railing views)"""
    a = math.radians(az_deg); rr = np.linspace(250, 3000, 2800); X = rr * math.cos(a); Y = rr * math.sin(a)
    z, *_ = terrain(X, Y); _, _, side = river_dist(X, Y)
    idx = np.where((side < 0) & (z > ZW + 0.3))[0]
    if not len(idx): return
    i = idx[0]; r0 = rr[i] - 6.0; ux, uy = math.cos(a), math.sin(a); px, py = -uy, ux        # u: away from us (up the bank), p: along the bank
    stone = _m_clear('RV ghat sandstone', '#c9ab80', 0.85); tread = _m_clear('RV ghat tread', '#d6bd94', 0.8)
    white = _m_clear('RV temple lime', '#f2ead8', 0.75); ochre = _m_clear('RV temple ochre', '#d99a4e', 0.75); wood = _m_clear('RV boat timber', '#5a3a22', 0.7)
    mats = [stone, tread, white, ochre, wood, m_lamp()]
    bm = bmesh.new()
    def box(cx, cy, z0, lx, ly, h, mi, ang=0.0):
        g = bmesh.ops.create_cube(bm, size=1.0); ca, sa = math.cos(ang), math.sin(ang)
        for v in g['verts']:
            lx_, ly_ = v.co.x * lx, v.co.y * ly
            x_, y_ = lx_ * ca - ly_ * sa, lx_ * sa + ly_ * ca
            v.co = Vector((cx + ux * x_ + px * y_, cy + uy * x_ + py * y_, z0 + (v.co.z + 0.5) * h))
        for f in {f for v in g['verts'] for f in v.link_faces}: f.material_index = mi
    def at(du, dp): return ux * (r0 + du) + px * dp, uy * (r0 + du) + py * dp
    nst, rise, run, W = 12, 0.75, 2.0, 72.0
    for k in range(nst):                         # each step: a block from the water up to its tread
        cx, cy = at(k * run + run / 2, 0.0); top = ZW - 0.6 + rise * (k + 1)
        box(cx, cy, ZW - 3.0, run, W, top - (ZW - 3.0) - 0.08, 0); box(cx, cy, top - 0.08, run, W, 0.08, 1)
    du_top = nst * run; ztop = ZW - 0.6 + rise * nst
    cx, cy = at(du_top + 6.0, 0.0); box(cx, cy, ZW - 2.0, 12.0, W + 6, ztop - (ZW - 2.0), 0)      # landing behind the steps
    for dp in (-28.0, -9.0, 10.0, 29.0):           # chhatris: plinth, 4 pillars, dome stack
        cx, cy = at(du_top + 4.0, dp); box(cx, cy, ztop, 4.2, 4.2, 0.6, 0)
        for sx_ in (-1.6, 1.6):
            for sy_ in (-1.6, 1.6):
                qx, qy = at(du_top + 4.0 + sx_, dp + sy_); box(qx, qy, ztop + 0.6, 0.35, 0.35, 2.6, 2)
        box(cx, cy, ztop + 3.2, 4.2, 4.2, 0.4, 2)
        for k in range(4): box(cx, cy, ztop + 3.6 + k * 0.45, 3.2 * (1 - k / 4.5), 3.2 * (1 - k / 4.5), 0.45, 3 if k == 3 else 2)
    for k in range(48):                          # diyas: 48 small points along the steps, landing and shrine (lit in the lights pass)
        qx, qy = at(du_top - 0.6 - 1.7 * (k % 3), -33 + (k // 3) * 4.4 + (k % 2) * 1.3); box(qx, qy, ztop - 0.75 * (k % 3), 0.35, 0.35, 0.35, 5)
    for k, (du, dp, ang) in enumerate(((-9.0, -12.0, 0.3), (-11.0, 8.0, -0.2), (-14.0, 20.0, 0.5), (-8.0, 26.0, 0.1))):   # moored boats
        cx, cy = at(du, dp); box(cx, cy, ZW - 0.4, 2.2, 8.0, 0.8, 4, ang)
    # temple: plinth, sanctum, a 22 m curvilinear shikhara in white courses with ochre bands, finial
    tu = du_top + 30.0; tx, ty = at(tu, 9.0); zb = ztop + 0.5
    box(tx, ty, zb - 1.0, 18.0, 18.0, 2.5, 0); box(tx, ty, zb + 1.5, 10.0, 10.0, 6.5, 2)
    h = zb + 8.0
    for k in range(12):
        f = 1 - k / 12.5; box(tx, ty, h, 8.5 * f ** 0.65, 8.5 * f ** 0.65, 1.9, 3 if k % 3 == 2 else 2); h += 1.9
    box(tx, ty, h, 1.2, 1.2, 1.8, 3)
    for k in range(4):                           # temple lamps for the lights pass
        qx, qy = at(tu - 8.5, 9.0 - 3 + k * 2.0); box(qx, qy, zb + 1.6, 0.6, 0.6, 0.6, 5)
    me = bpy.data.meshes.new('RV ghat temple'); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new('RV ghat temple', me); coll.objects.link(o)
    print('ghat + temple at r %.0f m, az %.0f deg, temple top %.1f m above the ghat' % (r0, az_deg, h + 1.8 - zb), flush=True)

def build_water(coll):
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=256, radius=R_MAX * 1.02)
    me = bpy.data.meshes.new('RV water'); bm.to_mesh(me); bm.free(); me.materials.append(m_water())
    o = bpy.data.objects.new('RV water', me); coll.objects.link(o); o.location = (0, 0, ZW); return o

# ------------------------------------------------------------------------------------------------ scene
def setup(src):
    bpy.ops.wm.open_mainfile(filepath=src)
    sc = bpy.context.scene; w = sc.world; nt = w.node_tree
    env = next(n for n in nt.nodes if n.type == 'TEX_ENVIRONMENT' and n.image and n.image.name.startswith('sky'))
    mp = next(n for n in nt.nodes if n.type == 'MAPPING'); bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    SKY.update(img=env.image, rot=tuple(mp.inputs['Rotation'].default_value), strength=bg.inputs['Strength'].default_value)
    sun = bpy.data.objects['Sun golden']
    # landscape only: same azimuth, sun raised to ~26 deg with a 5 deg disc -> shorter, softer tree shadows (no long hard stripes)
    sun.rotation_euler.x = math.radians(64.0); sun.data.angle = math.radians(1.2); sun.data.energy *= 0.85; bpy.context.view_layer.update()
    sd = (sun.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized(); SKY['sun'] = (sd.x, sd.y, 0.0) if False else tuple(sd)
    im = SKY['img']; w_, h_ = im.size; px = np.empty(w_ * h_ * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(h_, w_, 4)
    r0 = int((0.5 + 1.0 / 180) * h_); r1 = int((0.5 + 5.0 / 180) * h_); band = px[r0:r1, :, :3].reshape(-1, 3)
    lum = band @ np.array([0.2126, 0.7152, 0.0722]); keep = lum < np.percentile(lum, 85)
    SKY['hcol'] = tuple(float(v) for v in band[keep].mean(0)); print('haze colour', SKY['hcol'], 'sun', SKY['sun'], flush=True)
    for o in list(bpy.data.objects):
        if o != sun: bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections): bpy.data.collections.remove(c)
    if sun.name not in sc.collection.objects: sc.collection.objects.link(sun)
    for n in list(nt.nodes):
        if n not in (env, mp, bg) and n.type not in ('OUTPUT_WORLD', 'TEX_COORD'): nt.nodes.remove(n)
    tc = next(n for n in nt.nodes if n.type == 'TEX_COORD')
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs[0], env.inputs['Vector']); nt.links.new(env.outputs['Color'], bg.inputs['Color'])
    for m in list(bpy.data.materials): bpy.data.materials.remove(m)
    for me in list(bpy.data.meshes): bpy.data.meshes.remove(me)
    coll = bpy.data.collections.new('RV landscape'); sc.collection.children.link(coll)
    ter = build_terrain(coll); ter.data.materials.append(m_terrain())
    add_scatter(ter, build_prototypes())
    build_water(coll); build_ghat(coll)
    if LIGHTS:                                   # lights-only pass: no sky, no sun
        bg.inputs['Strength'].default_value = 0.0; sun.data.energy = 0.0
    c = sc.cycles; c.device = 'CPU'; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.02; c.use_denoising = True
    try: c.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transmission_bounces = 2; c.transparent_max_bounces = 48; c.sample_clamp_indirect = 8.0
    sc.render.film_transparent = True; sc.render.threads_mode = 'FIXED'; sc.render.threads = 4
    return sc

def pano_camera(sc, width):
    cd = bpy.data.cameras.new('RV pano'); cd.type = 'PANO'
    try: cd.panorama_type = 'EQUIRECTANGULAR'
    except Exception: cd.cycles.panorama_type = 'EQUIRECTANGULAR'
    cd.latitude_min = math.radians(LAT0); cd.latitude_max = math.radians(LAT1); cd.clip_start = 0.5; cd.clip_end = 60000
    cam = bpy.data.objects.new('RV pano', cd); sc.collection.objects.link(cam); sc.camera = cam; cam.rotation_euler = (math.pi / 2, 0, -math.pi / 2)
    sc.render.resolution_x = width; sc.render.resolution_y = int(round(width * (LAT1 - LAT0) / 360.0)); sc.render.resolution_percentage = 100
    return cam

def persp_camera(sc, az, pitch, lens, res=tuple(int(v) for v in os.environ.get('RV_RES', '1280x800').split('x'))):
    cd = bpy.data.cameras.new('RV persp'); cd.lens = lens; cd.clip_start = 0.5; cd.clip_end = 60000
    cam = bpy.data.objects.new('RV persp', cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.rotation_euler = (math.radians(90 + pitch), 0, math.radians(az - 90)); sc.render.resolution_x, sc.render.resolution_y = res
    return cam

def main(argv):
    src, out = argv[0], argv[1]; width = int(argv[2]) if len(argv) > 2 else 7168; spp = int(argv[3]) if len(argv) > 3 else 64
    sc = setup(src); sc.cycles.samples = spp
    for a in argv[4:]:
        if a.startswith('persp:'):
            az, pitch, lens, path = a[6:].split(','); persp_camera(sc, float(az), float(pitch), float(lens))
            sc.render.film_transparent = False
            sc.render.image_settings.file_format = 'JPEG'; sc.render.filepath = path; bpy.ops.render.render(write_still=True); print('wrote', path, flush=True)
            sc.render.film_transparent = True
    if out != '-':
        pano_camera(sc, width)
        st = sc.render.image_settings; st.file_format = 'OPEN_EXR'; st.color_depth = '16'; st.exr_codec = 'ZIP'; st.color_mode = 'RGBA'
        sc.render.filepath = out; bpy.ops.render.render(write_still=True); print('wrote', out, flush=True)
    if os.environ.get('RV_SAVE'): bpy.ops.wm.save_as_mainfile(filepath=os.environ['RV_SAVE'])

if __name__ == '__main__':
    main(sys.argv[1:])
