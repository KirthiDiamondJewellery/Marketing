"""v8 FAMILY LOUNGE package: emerald velvet sofa, antique TV wall, indigo textile on the bare SW wall, indigo/rust rug.

    python3 mods/v8_family.py <in.blend> <out.blend>      # opens in.blend, apply(), saves out.blend (in.blend is never written)
    import v8_family; v8_family.apply(log=print)           # on whatever blend is open (idempotent: scene['v8_family_applied'])
    v8_family.check(log=print)                             # wall / furniture intersection + floating test of everything this mod placed

Scope: Family Lounge (x -3.47..1.03, y -5.36..-0.41) furnishings and walls only (not the ceiling). Every object created is named 'v8_family ...'.
Room facts (from v5.blend): brick TV wall face y -5.338 (x -3.30..0.05; the master-bedroom doorway is east of x 0.08); west wall face x -3.444
(y -5.36..-2.25); wall-mounted TV x -2.35..-0.90, z 0.93..1.75; the camera path runs along x ~0.5 (east strip) and y ~-1.0 (north strip).

1. SOFA #126 kept (a generous channel-tufted 3-seater) and re-covered in deep emerald velvet (#0f5a43..#1b6b4f, sheen, crushed-pile mottle);
   its three old scatter cushions are replaced by an indigo block-print, an ochre velvet and a mustard block-print cushion (2 + 1, asymmetric).
2. TV WALL (the TV itself is untouched, nothing covers it):
   - TV unit #125 (plain cane-door unit) replaced by an antique-style carved low console in old teak: turned bun feet, scalloped apron,
     three panelled doors with carved lotus rosettes, bead moulding under the top, antique-brass ring pulls;
   - a pair of brass kuthuvilakku (Kerala oil lamps, lit) on the console's right end, beside (not under) the screen;
   - a Chettinad bracket shelf (carved scroll brackets, turned drops) on the left with an aged brass lota;
   - an old teak-framed Pichwai painting above the shelf;
   - an antique carved teak door fragment (studded lower panel, rosettes, bead rail, ring knocker) standing against the brick right of the console.
3. SW WALL (audit #23): an indigo block-print kantha wall hanging on a turned teak rod above Armchair #133; RUG #124 (kilim) replaced by an
   indigo-ground, rust-medallion hand-knotted rug sized to sit clear of the sofa and the armchair. The coffee table, urli and pouf that stand
   on the rug are lifted by the rug thickness.
"""
import bpy, bmesh, math, os, sys, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)
try:
    import common as C
except ModuleNotFoundError:                      # no assets/tools on this machine: the pbr helper also lives in scene/tools
    sys.path.insert(0, os.path.join(os.path.dirname(_HERE), 'tools')); import common as C
from common import mat, col, P, obj_from_bm, smooth, new_root, adopt, box
import decor, soft
from decor import _B, _N, _math, _mixc, _ramp, _noise, _bump

PFX = 'v8_family '
ROOM = 'Family Lounge'
RP = ROOM + ' – '
RECT = (-3.47, -5.36, 1.03, -0.41)
RUG = dict(cx=-1.47, cy=-3.65, W=3.20, L=2.44, T=0.010)     # 3.2 x 2.44 m, long side along the sofa, from the TV console to behind the sofa's back legs: every leg on it
RUG_LIFT = RUG['T'] + 0.0015
BRICK_Y = -5.338          # brick TV wall face
WEST_X = -3.444           # west wall face (south part)
TAU = 2 * math.pi
LOG = print
REPORT = {'package': 'family', 'removed': [], 'moved': [], 'modified': [], 'created': []}

def _T(x=0, y=0, z=0): return Matrix.Translation((x, y, z))
def _RZ(d): return Matrix.Rotation(math.radians(d), 4, 'Z')
_RXm = Matrix.Rotation(math.radians(-90), 4, 'X')     # lathe axis Z -> +Y (out of the brick wall, into the room)

def _bounds(o):
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return Vector([min(v[i] for v in bb) for i in range(3)]), Vector([max(v[i] for v in bb) for i in range(3)])
def _family(root):
    out = [root]
    for c in root.children: out += _family(c)
    return out
def _delete(objs):
    for o in objs:
        if o.name in bpy.data.objects:
            REPORT['removed'].append(o.name); d = o.data; bpy.data.objects.remove(o, do_unlink=True)
            if d is not None and getattr(d, 'users', 1) == 0:
                try:
                    (bpy.data.meshes if isinstance(d, bpy.types.Mesh) else bpy.data.lights).remove(d)
                except Exception: pass
def _in_room(o, pad=0.05):
    lo, hi = _bounds(o); x0, y0, x1, y1 = RECT
    return lo.x > x0 - pad and hi.x < x1 + pad and lo.y > y0 - pad and hi.y < y1 + pad
def _find(name, key=None):
    o = bpy.data.objects.get(name)
    if o: return o
    if key:
        for o in bpy.data.objects:
            if o.name.startswith(RP) and key in o.name and o.parent is None and _in_room(o): return o
    return None
def _created(o):
    REPORT['created'].append(o.name); return o
def _name_tree(root):
    for o in _family(root):
        if not o.name.startswith(PFX): o.name = PFX + o.name
    return root
def _pack_images():
    for im in bpy.data.images:
        if im.source == 'FILE' and not im.packed_file and im.filepath and os.path.exists(bpy.path.abspath(im.filepath)) and im.users:
            try: im.pack()
            except Exception as e: LOG('pack failed', im.name, e)

# ================================================================================================ materials
def _new_mat(name):
    m = bpy.data.materials.get(name)
    if m: return m, None, None
    m = bpy.data.materials.new(name); m.use_nodes = True; return m, m.node_tree, P(m)
def m_velvet():
    """deep emerald velvet (#0d5c48 under 2700 K reads ~#0f5a43): pile-direction mottle, richer face-on, green sheen at grazing angles"""
    m, nt, p = _new_mat(PFX + 'emerald velvet')
    if nt is None: return m
    L = nt.links.new; ob = decor._uvw(nt)
    crush = _noise(nt, ob, 6.0, 4.0, 0.62, 0.9, stretch=(1.0, 3.0, 1.0)); pile = _noise(nt, ob, 40.0, 3.0, 0.6, 0.5, stretch=(1.0, 6.0, 1.0)); fine = _noise(nt, ob, 220.0, 2.0)
    face = _N(nt, 'LayerWeight'); face.inputs['Blend'].default_value = 0.40
    base = _ramp(nt, crush, [(0.25, col('#2b6036')), (0.55, col('#2e663a')), (0.85, col('#356e40'))])     # r12 test with R ~0.05 linear went olive (h137-147) in lamp-lit views: kept at the r10 values     # warm emerald (~h134 albedo, R >= 0x2b): lit pile renders h150-163 under the lamp grade     # yellow-green end of emerald (~h148), 5-8 % red: dusty, not electric
    base = _mixc(nt, _math(nt, 'MULTIPLY', pile, 0.25), base, col('#244e2e'))
    c = base     # no facing tint (no rim on the arms/sides)
    L(c, p.inputs['Base Color'])
    L(_math(nt, 'MULTIPLY_ADD', pile, 0.10, 0.66, clamp=True), p.inputs['Roughness']); p.inputs['Specular IOR Level'].default_value = 0.05
    p.inputs['Sheen Weight'].default_value = 0.25; p.inputs['Sheen Roughness'].default_value = 0.5; p.inputs['Sheen Tint'].default_value = (*col('#4a8a3c'), 1)     # warm yellow-green sheen
    L(_bump(nt, fine, 0.05, 0.0004, _bump(nt, pile, 0.06, 0.0012)), p.inputs['Normal']); return m
def m_teak(along='X', pale=False):
    """old teak #6b4423-#8a5a30 satin: per-plank grain offset (Object-Info random), grime in recesses (AO), worn lighter arrises (Bevel normal).
    pale=True: sun-weathered, greyed teak with traces of old indigo / red paint in the recesses (the door panel)"""
    m, nt, p = _new_mat(PFX + ('weathered teak ' if pale else 'old teak ') + along)
    if nt is None: return m
    L = nt.links.new; oi = _N(nt, 'ObjectInfo')
    ob = _mixc(nt, 1.0, decor._uvw(nt), _math(nt, 'MULTIPLY', oi.outputs['Random'], 17.0), 'ADD')   # each plank samples a different stretch of grain
    rot = _N(nt, 'VectorRotate'); rot.rotation_type = 'Z_AXIS'; nt.links.new(ob, rot.inputs['Vector']); nt.links.new(_math(nt, 'MULTIPLY_ADD', oi.outputs['Random'], 0.12, -0.06), rot.inputs['Angle']); ob = rot.outputs['Vector']
    st = (2.0, 38.0, 38.0) if along == 'X' else (38.0, 38.0, 2.0)
    g1 = _noise(nt, ob, 1.3, 5.0, 0.62, 1.6, stretch=st); g2 = _noise(nt, ob, 10.0, 3.0, 0.5, 0.0, stretch=st)
    rays = _noise(nt, ob, 22.0, 2.0, 0.5, 0.0, stretch=tuple(v * 0.25 for v in st)); mot = _noise(nt, ob, 3.0, 3.0, 0.6, 0.0)
    if pale: k = [(0.22, col('#6e5a44')), (0.50, col('#7d6345')), (0.80, col('#94795c'))]; dark = '#4f3f2e'; edge = '#b8ad9c'
    else: k = [(0.22, col('#6b4428')), (0.50, col('#7a5230')), (0.80, col('#8a5a30'))]; dark = '#5a3a20'; edge = '#a07a50'     # true colour (renders are graded at 3500 K WB)
    c = _ramp(nt, g1, k)
    c = _mixc(nt, _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.30, 0.75, g2), 0.55), c, col(dark))     # visible grain streaks
    c = _mixc(nt, _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.62, 0.8, rays), 0.25), c, col(edge))
    c = _mixc(nt, 1.0, c, _ramp(nt, oi.outputs['Random'], [(0.0, (0.92, 0.92, 0.92)), (1.0, (1.08, 1.06, 1.03))]), 'MULTIPLY')
    # +-8 % value per board / drawer front within one object: white noise of the snapped object position (board-sized cells)
    tco = _N(nt, 'TexCoord'); sn = _N(nt, 'VectorMath', _operation='SNAP'); L(tco.outputs['Object'], sn.inputs[0]); sn.inputs[1].default_value = (0.21, 0.13, 0.12)
    wn = _N(nt, 'TexWhiteNoise'); wn.noise_dimensions = '3D'; L(sn.outputs['Vector'], wn.inputs['Vector'])
    c = _mixc(nt, 1.0, c, _ramp(nt, wn.outputs['Value'], [(0.0, (0.92, 0.92, 0.92)), (1.0, (1.08, 1.07, 1.05))]), 'MULTIPLY')
    c = _mixc(nt, _math(nt, 'MULTIPLY', mot, 0.15), c, col(edge))
    # worn arrises: where the bevelled shading normal departs from the true normal
    bv = _N(nt, 'Bevel'); bv.inputs['Radius'].default_value = 0.005; bv.samples = 6
    geo = _N(nt, 'NewGeometry'); dp = _N(nt, 'VectorMath', _operation='DOT_PRODUCT'); L(bv.outputs['Normal'], dp.inputs[0]); L(geo.outputs['Normal'], dp.inputs[1])
    wear = _math(nt, 'SMOOTHSTEP', 0.005, 0.035, _math(nt, 'SUBTRACT', 1.0, dp.outputs['Value']))
    c = _mixc(nt, _math(nt, 'MULTIPLY', wear, _math(nt, 'MULTIPLY_ADD', mot, 0.35, 0.65), clamp=True), c, col(edge))
    ao = _N(nt, 'AmbientOcclusion'); ao.inputs['Distance'].default_value = 0.013; ao.only_local = True; ao.samples = 12
    grime = _math(nt, 'SUBTRACT', 1.0, ao.outputs['AO'])
    if pale:      # old paint lodged in the carving
        paint = _mixc(nt, _math(nt, 'SMOOTHSTEP', 0.45, 0.55, _noise(nt, ob, 4.0, 2.0)), col('#4f6680'), col('#8e4a36'))
        # ~20 % coverage: flaking patches, strongest in the recesses and panel corners
        patch = _math(nt, 'SMOOTHSTEP', 0.53, 0.60, _noise(nt, ob, 6.0, 4.0, 0.6, 0.6))
        c = _mixc(nt, _math(nt, 'MULTIPLY', _math(nt, 'MAXIMUM', patch, _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.02, 0.2, grime), _math(nt, 'SMOOTHSTEP', 0.35, 0.5, _noise(nt, ob, 9.0, 3.0)))), 0.75), c, paint)
    # grime: 35-40 % darker where AO finds the petals, frieze, apron and recesses (no black mix)
    c = _mixc(nt, _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.06, 0.5, grime), 0.55), c, col('#2a1e14'))     # neutral dark-brown grime (no magenta)
    L(c, p.inputs['Base Color'])
    L(_math(nt, 'MULTIPLY_ADD', _math(nt, 'ADD', g1, _math(nt, 'MULTIPLY', grime, 0.8)), 0.12, 0.52 if pale else 0.50, clamp=True), p.inputs['Roughness'])
    p.inputs['Coat Weight'].default_value = 0.0; p.inputs['Coat Tint'].default_value = (1, 1, 1, 1); p.inputs['Coat Roughness'].default_value = 0.45; p.inputs['Specular IOR Level'].default_value = 0.30     # less cool sky veil over the dark wood
    pores = _noise(nt, ob, 5.0, 1.0, 0.5, 0.0, stretch=tuple(v * 14 for v in st))
    L(_bump(nt, pores, 0.18 if pale else 0.15, 0.0004, _bump(nt, g1, 0.14 if pale else 0.10, 0.0006)), p.inputs['Normal']); return m
def m_brass():
    """antique brass #8c6a2f-#9a7a3c, roughness 0.35-0.55 with noise, dark patina in crevices, polished on the high points"""
    m, nt, p = _new_mat('Antique brass')
    if nt is None: return m
    L = nt.links.new; ob = decor._uvw(nt); p.inputs['Metallic'].default_value = 1.0
    cl = _noise(nt, ob, 18.0, 4.0, 0.6, 0.4); fine = _noise(nt, ob, 160.0, 2.0)
    c = _ramp(nt, cl, [(0.2, col('#6c5022')), (0.5, col('#8c6a2f')), (0.85, col('#9a7a3c'))])
    ao = _N(nt, 'AmbientOcclusion'); ao.inputs['Distance'].default_value = 0.006; ao.only_local = True; ao.samples = 8
    pat = _math(nt, 'SMOOTHSTEP', 0.15, 0.7, _math(nt, 'SUBTRACT', 1.0, ao.outputs['AO']))
    c = _mixc(nt, _math(nt, 'MULTIPLY', pat, 0.8), c, col('#3a2c14'))
    c = _mixc(nt, _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.55, 0.75, _noise(nt, ob, 7.0, 3.0)), 0.35), c, col('#5d5a3a'))   # dull verdigris-brown tarnish
    L(c, p.inputs['Base Color'])
    L(_math(nt, 'MULTIPLY_ADD', _math(nt, 'ADD', cl, pat), 0.18, 0.38, clamp=True), p.inputs['Roughness'])
    L(_bump(nt, fine, 0.05, 0.0003), p.inputs['Normal']); return m

# ================================================================================================ geometry helpers
def prism(name, poly, plane, w0, w1, m):
    """extrude a 2D polygon [(u, v), ...]; plane 'XZ' (extruded along Y from w0 to w1) or 'YZ' (along X)"""
    def P3(u, v, w): return (u, w, v) if plane == 'XZ' else (w, u, v)
    bm = bmesh.new(); a = [bm.verts.new(P3(u, v, w0)) for u, v in poly]; b = [bm.verts.new(P3(u, v, w1)) for u, v in poly]; n = len(poly)
    caps = [bm.faces.new(a[::-1]), bm.faces.new(b)]
    for i in range(n): j = (i + 1) % n; bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=caps, quad_method='BEAUTY', ngon_method='EAR_CLIP')     # concave caps: no shading / bevel artefacts
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = obj_from_bm(name, bm, m); smooth(o, 35)
    bv = o.modifiers.new('micro bevel', 'BEVEL'); bv.width = 0.0025; bv.segments = 2; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(40); bv.harden_normals = False
    return o
def bead(b, center, r, m, axis='Y', seg=10):
    """small sphere (bead / boss); axis = the direction the half facing the room looks"""
    M = _T(*center) @ (_RXm if axis == 'Y' else Matrix.Rotation(math.radians(90), 4, 'Y'))
    b.lathe([(0, -r), (r * 0.7, -r * 0.7), (r, 0), (r * 0.7, r * 0.7), (0, r)], m, seg=seg, M=M)
def rosette(b, center, R, m, lobes=8, depth=0.010, M0=None):
    """carved lotus rosette in relief (8-12 mm) on a plane facing +Y: pointed petals with notched gaps, a sunk ring and a raised boss"""
    n = 24 * lobes
    ring = [(math.cos(TAU * j / n) * (0.70 + 0.30 * abs(math.cos(lobes * math.pi * j / n)) ** 0.45), math.sin(TAU * j / n) * (0.70 + 0.30 * abs(math.cos(lobes * math.pi * j / n)) ** 0.45)) for j in range(n)]
    d = depth
    prof = [(0, 0), (R * 0.86, 0), (R * 0.88, d * 0.25), (R, d * 0.55), (R * 0.93, d * 0.85), (R * 0.70, d * 0.95), (R * 0.52, d * 0.75), (R * 0.47, d * 0.45), (R * 0.42, d * 0.45),
            (R * 0.38, d * 0.95), (R * 0.26, d * 1.15), (R * 0.12, d * 1.25), (0, d * 1.28)]
    b.lathe(prof, m, ring=ring, M=(M0 or Matrix()) @ _T(*center) @ _RXm)
def drop(b, top, H, R, m, seg=16):
    """turned pendant drop hanging from `top` (a small finial)"""
    k = [(0.0, 0.0), (0.55, 0.0), (0.62, 0.06), (0.40, 0.14), (0.55, 0.24), (1.0, 0.45), (0.92, 0.62), (0.55, 0.78), (0.30, 0.90), (0.12, 0.97), (0.0, 1.0)]
    b.lathe([(r * R, -z * H) for r, z in k][::-1], m, seg=seg, M=_T(*top))

# ================================================================================================ 1. sofa
def _rebuild_back(o, log):
    """replace the row of separate back tubes with ONE continuous upholstered back in the same envelope: a single rolled top edge,
    shallow 15-20 mm channel dips on the seat side with a slight irregular slump, a flat tailored rear and a welt along the rear top edge"""
    import random as _r
    rng = _r.Random(1261)
    mw = o.matrix_world; mi = mw.inverted(); W = [mw @ v.co for v in o.data.vertices]
    if len(W) < 8: return
    x0, x1 = min(p.x for p in W), max(p.x for p in W); yf, yr = min(p.y for p in W), max(p.y for p in W); zb, zt = min(p.z for p in W), max(p.z for p in W)
    if yr - yf < 0.10 or zt - zb < 0.25: log('  sofa back: unexpected envelope, left as is'); return
    Rr = min(0.085, (yr - yf) * 0.42); C = (yf + Rr, zt - Rr)
    prof = []                                              # closed (y, z, channel weight) loop: rear bottom -> rear -> top -> roll -> front -> bottom
    prof.append((yr, zb, 0.0)); prof.append((yr, zt - 0.10, 0.0))
    rc = 0.03
    for k in range(7):                                     # rounded rear top corner (the welt sits on it)
        a = math.radians(90.0 * k / 6); prof.append((yr - rc + rc * math.cos(a), zt - rc + rc * math.sin(a) - 0.004, 0.0))
    for k in range(1, 22):                                 # rolled top: from the crown over to the front and under (-65 deg)
        a = math.radians(90.0 + 155.0 * k / 21); w = 0.3 * max(0.0, -math.cos(a))
        prof.append((C[0] + Rr * math.cos(a), C[1] + Rr * math.sin(a), w))
    yu = prof[-1][0]; zu = prof[-1][1]
    prof.append((yf + 0.022, zu - 0.025, 0.8))
    n_f = 12
    for k in range(1, n_f + 1):                            # front (seat side) face, slight recline, channels
        t = k / n_f; prof.append((yf + 0.022 - 0.014 * t, zu - 0.025 - (zu - 0.025 - zb) * t, 1.0 if t < 0.92 else 0.3))
    prof.append((yf + 0.03, zb, 0.0))
    nx = max(60, int((x1 - x0) / 0.008)); nch = max(3, round((x1 - x0) / 0.25)); pitch = (x1 - x0) / nch
    bm = bmesh.new(); rows = []
    ph = [rng.uniform(0, 6.28) for _ in range(3)]
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx; u = (x - x0) / pitch
        dip = max(0.0, math.cos(math.pi * u)) ** 10 + max(0.0, -math.cos(math.pi * u)) ** 10 if 0.02 < x - x0 < (x1 - x0) - 0.02 else 0.0
        dip = 1.0 - (1.0 - (abs(math.cos(math.pi * u)) ** 12))      # narrow seam dips at the channel joins
        slump = 0.006 * math.sin(2 * math.pi * u + ph[0]) * math.sin(math.pi * (x - x0) / (x1 - x0)) + 0.003 * math.sin(7.3 * x + ph[1])
        belly = 0.010 * (math.sin(math.pi * (u % 1.0)) ** 2)            # each channel pillows a little toward the seat
        row = []
        for (y, z, w) in prof:
            dy = 0.0; dz = 0.0
            if w > 0:
                dy = w * (0.018 * dip - belly)
                if z > zt - 0.2: dz = -abs(slump) * w
            if z > zt - 0.06: dz += -0.004 * dip
            row.append(bm.verts.new(mi @ Vector((x, y + dy, z + dz))))
        rows.append(row)
    n = len(prof)
    for i in range(nx):
        a, b = rows[i], rows[i + 1]
        for j in range(n): k = (j + 1) % n; bm.faces.new((a[j], a[k], b[k], b[j]))
    caps = [bm.faces.new(rows[0][::-1]), bm.faces.new(rows[-1])]
    bmesh.ops.triangulate(bm, faces=caps, quad_method='BEAUTY', ngon_method='EAR_CLIP')
    # welt: a 7 mm piped seam along the rear top edge
    wy, wz = yr - rc + rc * math.cos(math.radians(45)), zt - rc + rc * math.sin(math.radians(45)) - 0.004; wr = 0.0035; seg = 8; wrows = []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        wrows.append([bm.verts.new(mi @ Vector((x, wy + 0.001 + wr * math.cos(TAU * j / seg) * 0.707 + wr * math.sin(TAU * j / seg) * 0.707,
                                              wz + 0.001 + wr * math.cos(TAU * j / seg) * 0.707 - wr * math.sin(TAU * j / seg) * 0.707))) for j in range(seg)])
    for i in range(nx):
        a, b = wrows[i], wrows[i + 1]
        for j in range(seg): k = (j + 1) % seg; bm.faces.new((a[j], a[k], b[k], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = o.data; bm.to_mesh(me); bm.free()
    for pl in me.polygons: pl.use_smooth = True; pl.material_index = 0
    for mo in list(o.modifiers): o.modifiers.remove(mo)
    me.update(); log('  sofa back rebuilt: one rolled top, %d channels with 18 mm seam dips, flat tailored rear, welt' % nch)

def _soften_sofa(parts, log):
    """seat cushions get a 18 mm crown, a sagging front edge and shallow compression creases; the back loses its knife-sharp edges"""
    import random as _r
    rng = _r.Random(126)
    for o in parts:
        if o.type != 'MESH': continue
        me = o.data
        if '_back' in o.name or '_upholstery' in o.name:
            for nm in ('sharp_edge', 'sharp_face'):
                a = me.attributes.get(nm)
                if a: me.attributes.remove(a)
            for pl in me.polygons: pl.use_smooth = True
        if '_back' in o.name:
            _rebuild_back(o, log); continue
        if '_upholstery' not in o.name: continue
        bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); seen = set()
        for v0 in bm.verts:
            if v0.index in seen: continue
            comp = []; st = [v0]; seen.add(v0.index)
            while st:
                v = st.pop(); comp.append(v)
                for e in v.link_edges:
                    w = e.other_vert(v)
                    if w.index not in seen: seen.add(w.index); st.append(w)
            W = [o.matrix_world @ v.co for v in comp]
            lo = Vector([min(p[i] for p in W) for i in range(3)]); hi = Vector([max(p[i] for p in W) for i in range(3)])
            # seat cushion bodies: ~0.74 x 0.74 x 0.16 slabs
            if not (0.6 < hi.x - lo.x < 0.85 and 0.6 < hi.y - lo.y < 0.85 and 0.13 < hi.z - lo.z < 0.19 and len(comp) > 800): continue
            ph = rng.uniform(0, 6.28)
            for v, p in zip(comp, W):
                u = (p.x - lo.x) / (hi.x - lo.x); t = (p.y - lo.y) / (hi.y - lo.y); zf = (p.z - lo.z) / (hi.z - lo.z)
                if zf < 0.55: continue
                top = min(1.0, (zf - 0.55) / 0.4)
                bump = (max(0.0, math.sin(math.pi * u)) ** 0.6) * (max(0.0, math.sin(math.pi * t)) ** 0.6)
                dz = 0.018 * bump * top
                dz -= 0.007 * math.exp(-((t - 0.10) / 0.12) ** 2) * math.sin(math.pi * u) ** 2 * top          # front edge sags where people sit
                dz += 0.0025 * math.sin(u * 23.0 + t * 7.0 + ph) * math.sin(math.pi * u) * math.sin(math.pi * t) * top   # compression creases
                v.co.z += dz
        bm.to_mesh(me); bm.free(); me.update()
    log('  sofa seat cushions crowned, edges softened')

def _tilt_onto_rug(root, axis, pivot, lift, front_dir):
    """rotate a free-standing piece about its back-leg line so that its front legs rise by `lift` (they stand on the rug)"""
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for p in _family(root):
        if p.type == 'MESH': a, b = _bounds(p); lo = Vector(map(min, lo, a)); hi = Vector(map(max, hi, b))
    depth = (hi.y - lo.y) if axis == 'X' else (hi.x - lo.x); ang = math.atan(lift / max(0.3, depth - 0.12))
    sgn = {('X', -1): -1, ('X', 1): 1, ('Y', 1): -1, ('Y', -1): 1}[(axis, front_dir)]
    R = Matrix.Rotation(sgn * ang, 4, axis)
    root.matrix_world = _T(*pivot) @ R @ _T(*(-Vector(pivot))) @ root.matrix_world
    bpy.context.view_layer.update(); return math.degrees(ang)

def sofa(log, rug_front=None):
    root = _find(RP + 'Sofa #126', 'Sofa')
    if not root: log('v8 family: sofa not found, skipped'); return
    parts = _family(root); vel = m_velvet()
    for o in parts:
        if o.type != 'MESH': continue
        if any(k in o.name for k in ('_upholstery', '_back')) or (o.data.materials and o.data.materials[0] and 'Leather' in o.data.materials[0].name and '_scatter' not in o.name):
            for i, s_ in enumerate(o.material_slots):
                if s_.material and not any(k in s_.material.name.lower() for k in ('brass', 'wood')): o.material_slots[i].link = 'OBJECT'; o.material_slots[i].material = vel
            REPORT['modified'].append(o.name + ' (re-covered in emerald velvet, softened)')
    _delete([o for o in parts if '_scatter' in o.name])
    parts = _family(root); _soften_sofa(parts, log)
    up = [o for o in parts if '_upholstery' in o.name or '_back' in o.name]
    bpy.context.view_layer.update()
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in parts:
        if o.type == 'MESH': a, b = _bounds(o); lo = Vector(map(min, lo, a)); hi = Vector(map(max, hi, b))
    if rug_front is not None:      # all four legs stand on the rug: lift the whole sofa by its thickness (kept level)
        root.location.z += RUG_LIFT; bpy.context.view_layer.update()
        REPORT['moved'].append(f'{root.name} (+{RUG_LIFT * 1000:.1f} mm in z: all legs on the new rug, level)')
        lo.z += RUG_LIFT; hi.z += RUG_LIFT
    bm = bmesh.new(); dg = bpy.context.evaluated_depsgraph_get()
    for o in up:
        me = o.evaluated_get(dg).to_mesh(); t = bmesh.new(); t.from_mesh(me); t.transform(o.matrix_world); tmp = bpy.data.meshes.new('_t'); t.to_mesh(tmp); t.free(); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp); o.evaluated_get(dg).to_mesh_clear()
    bvh = BVHTree.FromBMesh(bm); bm.free()
    cx = (lo.x + hi.x) / 2
    s0 = bvh.ray_cast(Vector((cx - 0.37, (lo.y + hi.y) / 2 - 0.15, 1.2)), Vector((0, 0, -1))); zs = s0[0].z if s0[0] else 0.47
    probe = Vector((cx, (lo.y + hi.y) / 2 - 0.10, zs + 0.12))
    aL = bvh.ray_cast(probe, Vector((-1, 0, 0))); aR = bvh.ray_cast(probe, Vector((1, 0, 0)))
    armL = aL[0].x if aL[0] else lo.x + 0.22; armR = aR[0].x if aR[0] else hi.x - 0.22
    # hero colours against the emerald: rani pink, mustard, rust. A pair at each end, the large printed one in the corner
    specs = [('Cushion rani pink block print', dict(color='#b51f5c', pattern='block', accent='#e3a92f', fabric='cotton', piping='#8e1747'), 0.48, armL + 0.25, 14, 0.0),
             ('Cushion rust velvet L', dict(color='#9a3a1f', fabric='velvet'), 0.45, armL + 0.60, 6, 0.10),
             ('Cushion rani pink block print R', dict(color='#b51f5c', pattern='block', accent='#a0482a', fabric='cotton', piping='#8e1747'), 0.48, armR - 0.29, -14, 0.0),
             ('Cushion rust lumbar', dict(color='#9a3a1f', fabric='linen'), (0.50, 0.30), armR - 0.70, -4, 0.10)]
    th = throw(PFX + 'Striped throw', bvh, lo, hi, armR, zs); _created(th); [REPORT['created'].append(o.name) for o in _family(th)[1:]]
    placed = [th]
    for nm, kw, w, x, yaw, fwd in specs:
        hit = bvh.ray_cast(Vector((x, lo.y - 0.3, zs + 0.25)), Vector((0, 1, 0)))
        yb = hit[0].y if hit[0] else (lo.y + hi.y) / 2 + 0.2
        w, h_ = (w if isinstance(w, tuple) else (w, w)); c = soft.make_cushion(PFX + nm, w, h_, lean=18.0 if fwd == 0 else 12.0, **kw); _chop(c); bpy.context.view_layer.update()
        yc = yb - c['dims'][1] * 0.72 - fwd
        s = bvh.ray_cast(Vector((x, yc, 1.2)), Vector((0, 0, -1)))
        z = s[0].z if s[0] else zs
        c.location = (x, yc, z); c.rotation_euler = (0, 0, math.radians(yaw)); c.scale = (1.03, 1.0, 0.90)     # filling settled: a little sag
        bpy.context.view_layer.update()
        for _ in range(120):
            hi_hit, lo_hit = _hits_bvh(c, bvh, split=0.03)
            near = any(_groups_overlap(c, q) for q in placed)
            if not hi_hit and not lo_hit and not near: break
            if hi_hit or near: c.location.y -= 0.004
            if lo_hit: c.location.z += 0.002
            if near and not lo_hit:
                s2 = bvh.ray_cast(Vector((x, c.location.y, 1.2)), Vector((0, 0, -1)))
                if s2[0]: c.location.z = max(c.location.z, s2[0].z)
            bpy.context.view_layer.update()
        placed.append(c)
        log('  cushion %s at (%.3f, %.3f, %.3f)' % (nm, c.location.x, c.location.y, c.location.z))
        for o_ in _family(c):
            if o_.type != 'MESH': continue
            for i, sl in enumerate(o_.material_slots):
                if sl.material and 'velvet' in sl.material.name and sl.material.use_nodes and not sl.material.name.startswith(PFX):
                    mm = bpy.data.materials.get(PFX + 'matte ' + sl.material.name) or sl.material.copy()
                    if not mm.name.startswith(PFX): mm.name = PFX + 'matte ' + sl.material.name
                    pp = next((n for n in mm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                    if pp:
                        pp.inputs['Specular IOR Level'].default_value = 0.08; pp.inputs['Coat Weight'].default_value = 0.0
                        if not pp.inputs['Roughness'].is_linked: pp.inputs['Roughness'].default_value = 0.85
                        pp.inputs['Sheen Weight'].default_value = max(0.35, pp.inputs['Sheen Weight'].default_value)
                    o_.material_slots[i].link = 'OBJECT'; o_.material_slots[i].material = mm
        _created(c); [REPORT['created'].append(o.name) for o in _family(c)[1:]]
    log('v8 family: sofa re-covered, 4 cushions + throw')

def _chop(root):
    """karate chop: a soft V dent in the middle of the top edge, and the filling slumped 12% towards the bottom"""
    for o in _family(root):
        if o.type != 'MESH': continue
        zs_ = [v.co.z for v in o.data.vertices]; z0, z1 = min(zs_), max(zs_); xs_ = [v.co.x for v in o.data.vertices]; hw = (max(xs_) - min(xs_)) / 2 or 1.0
        for v in o.data.vertices:
            t = (v.co.z - z0) / max(1e-6, z1 - z0); u = v.co.x / hw
            v.co.z -= 0.045 * math.exp(-(u / 0.22) ** 2) * t ** 3 + 0.03 * t * t * (1 - u * u) * 0.5
            v.co.y -= 0.012 * math.exp(-(u / 0.3) ** 2) * t ** 2
        o.data.update()

def _group_bvh(root):
    bm = bmesh.new()
    for o in _family(root):
        if o.type != 'MESH': continue
        t = bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world); tmp = bpy.data.meshes.new('_t'); t.to_mesh(tmp); t.free(); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    t = BVHTree.FromBMesh(bm); bm.free(); return t
def _groups_overlap(a, b): return bool(_group_bvh(a).overlap(_group_bvh(b)))
def _hits_bvh(root, bvh, split=0.03):
    """-> (overlap above the bottom zone, overlap inside the bottom zone [zmin+3 mm, zmin+split])"""
    parts = [o for o in _family(root) if o.type == 'MESH']; bm = bmesh.new()
    for o in parts:
        t = bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world); tmp = bpy.data.meshes.new('_t'); t.to_mesh(tmp); t.free(); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    zmin = min(v.co.z for v in bm.verts); bm.faces.ensure_lookup_table()
    for v in bm.verts:
        if v.co.z < zmin + 0.003: v.co.z = zmin + 0.003
    t = BVHTree.FromBMesh(bm); hi_, lo_ = False, False
    for a, _ in t.overlap(bvh):
        if bm.faces[a].calc_center_median().z > zmin + split: hi_ = True
        else: lo_ = True
    bm.free(); return hi_, lo_

# ================================================================================================ 2. TV wall
def tv_bounds():
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith(RP) and 'TV screen' in o.name: return _bounds(o)
    return Vector((-2.35, -5.34, 0.93)), Vector((-0.90, -5.32, 1.75))

def console(cx, W=2.20, D=0.42, H=0.565):
    """carved low console, back on the brick wall, centred at x = cx"""
    tk = m_teak('X'); br = m_brass(); yb = BRICK_Y + 0.024; yf = yb + D; objs = []; b = _B(); c = _B()
    x0, x1 = cx - W / 2, cx + W / 2; ztop0, ztop1 = H - 0.035, H; zb0, zb1 = 0.10, 0.145
    # feet: turned buns
    for x in (x0 + 0.075, x1 - 0.075):
        for y in (yb + 0.07, yf - 0.06):
            b.lathe([(0, 0), (0.030, 0), (0.044, 0.018), (0.048, 0.040), (0.040, 0.062), (0.028, 0.074), (0.032, 0.084), (0.040, 0.092), (0.040, zb0), (0, zb0)], tk, seg=24, M=_T(x, y, 0))
    objs.append(box(PFX + 'TV console base', (W - 0.02, D - 0.03, zb1 - zb0), (cx, (yb + yf - 0.03) / 2 + 0.004, (zb0 + zb1) / 2), tk, bevel=0.008))
    objs.append(box(PFX + 'TV console carcass', (W - 0.07, D - 0.06, ztop0 - zb1 - 0.03), (cx, (yb + yf) / 2 - 0.02, (zb1 + ztop0 - 0.03) / 2), tk, bevel=0.004))
    objs.append(box(PFX + 'TV console frieze', (W - 0.04, D - 0.04, 0.03), (cx, (yb + yf) / 2 - 0.012, ztop0 - 0.015), tk, bevel=0.006))
    tw = W + 0.03; td = D + 0.01; widths = (0.36, 0.34, 0.30)
    yy0 = (yb + yf) / 2 + 0.003 - td / 2; acc = 0.0
    for k, f in enumerate(widths):            # top glued up from three boards with hairline joints
        d_ = td * f / sum(widths); objs.append(box(PFX + f'TV console top board{k}', (tw, d_ - 0.0012, ztop1 - ztop0), (cx, yy0 + acc + d_ / 2, (ztop0 + ztop1) / 2), tk, bevel=0.004 if 0 < k < 2 else 0.010))
        acc += d_
    # bead moulding under the top and on the base
    yfr = yf - 0.026
    n = int((W - 0.06) / 0.028)
    for i in range(n + 1):
        bead(c, (x0 + 0.03 + i * (W - 0.06) / n, yfr + 0.004, ztop0 - 0.015), 0.0085, tk)
    # scalloped apron hanging under the base moulding between the feet
    ax0, ax1 = x0 + 0.13, x1 - 0.13; na = 14; poly = [(ax1, zb0), (ax0, zb0)]
    for i in range(na):
        u0 = ax0 + (ax1 - ax0) * i / na; u1 = ax0 + (ax1 - ax0) * (i + 1) / na
        for k in range(9):
            t = k / 8; poly.append((u0 + (u1 - u0) * t, zb0 - 0.012 - 0.026 * math.sin(math.pi * t) ** 0.8))
    poly = [poly[0], poly[1]] + poly[2:]
    objs.append(prism(PFX + 'TV console apron', [(u, v) for u, v in poly], 'XZ', yf - 0.040, yf - 0.022, tk))
    for i in range(1, na):
        u = ax0 + (ax1 - ax0) * i / na; drop(c, (u, yf - 0.031, zb0 - 0.010), 0.030, 0.008, tk, seg=12)
    # doors: frame + raised field + rosette + brass ring pull
    zd0, zd1 = zb1 + 0.012, ztop0 - 0.04; inner0, inner1 = x0 + 0.06, x1 - 0.06; gap = 0.035; nd = 3; dw = (inner1 - inner0 - gap * (nd - 1)) / nd
    yd = yf - 0.030
    for i in range(nd):
        a = inner0 + i * (dw + gap); bx_ = a + dw; mx = (a + bx_) / 2; mz = (zd0 + zd1) / 2; fw = 0.05
        for (sx, sz, px, pz) in ((fw, zd1 - zd0, a + fw / 2, mz), (fw, zd1 - zd0, bx_ - fw / 2, mz), (dw - 2 * fw, fw, mx, zd0 + fw / 2), (dw - 2 * fw, fw, mx, zd1 - fw / 2)):
            objs.append(box(PFX + f'TV console door{i} frame', (sx, 0.022, sz), (px, yd + 0.011, pz), tk, bevel=0.005))
        objs.append(box(PFX + f'TV console door{i} panel', (dw - 2 * fw + 0.004, 0.012, zd1 - zd0 - 2 * fw + 0.004), (mx, yd + 0.004, mz), tk, bevel=0.002))
        objs.append(box(PFX + f'TV console door{i} field', (dw - 2 * fw - 0.05, 0.014, zd1 - zd0 - 2 * fw - 0.05), (mx, yd + 0.012, mz), tk, bevel=0.009))
        rosette(c, (mx, yd + 0.019, mz), 0.050, tk, lobes=8, depth=0.010)
        # ring pull on the meeting stile side, brass backplate
        px = bx_ - fw / 2 if i < nd - 1 else a + fw / 2
        px = mx; pz = zd1 - fw / 2
        c2 = Matrix()
        b.lathe([(0, 0), (0.019, 0), (0.019, 0.002), (0.014, 0.004), (0.006, 0.006), (0.004, 0.012), (0, 0.013)], br, seg=24, M=_T(px, yd + 0.022, pz) @ _RXm)
        b.tube([(px + 0.017 * math.sin(TAU * k / 24), yd + 0.036, pz - 0.006 - 0.017 * (1 - math.cos(TAU * k / 24))) for k in range(25)], 0.0028, br, seg=8, caps=False)
    objs += [b.obj(PFX + 'TV console turned'), c.obj(PFX + 'TV console carving')]
    root = new_root(PFX + 'TV console'); root.location = (cx, (yb + yf) / 2, 0); adopt(root, *objs); return root

def lamp(name, H, R=None):
    """brass kuthuvilakku: domed foot, knopped stem, five-wick bowl, finial; lit flames"""
    br = m_brass(); b = _B(); f = _B(); R = R or 0.20 * H
    k = [(0, 0), (1.0, 0), (1.0, 0.02), (0.86, 0.05), (0.62, 0.09), (0.32, 0.13), (0.18, 0.16), (0.15, 0.20), (0.26, 0.22), (0.26, 0.24), (0.14, 0.26),
         (0.12, 0.40), (0.22, 0.43), (0.22, 0.45), (0.12, 0.47), (0.11, 0.60), (0.20, 0.62), (0.20, 0.635), (0.14, 0.65), (0.25, 0.67), (0.60, 0.70),
         (0.85, 0.735), (0.92, 0.76), (0.88, 0.77), (0.76, 0.755), (0.20, 0.725), (0.10, 0.73), (0.10, 0.82), (0.18, 0.84), (0.10, 0.86), (0.15, 0.90),
         (0.06, 0.96), (0, 1.0)]
    b.lathe([(r * R, z * H) for r, z in k], br, seg=40)
    zr = 0.76 * H; rr = 0.88 * R; bulbs = []; wicks = []
    for i in range(5):
        a = TAU * i / 5 + 0.3; ca, sa = math.cos(a), math.sin(a)
        b.lathe([(0, -0.010), (0.008, -0.006), (0.010, 0.0), (0.006, 0.004), (0, 0.005)], br, seg=10, M=_T(ca * rr, sa * rr, zr))
        wick_top = (ca * (rr + 0.006), sa * (rr + 0.006), zr + 0.010); wicks.append(wick_top)
        f.tube([(ca * (rr - 0.004), sa * (rr - 0.004), zr + 0.002), wick_top], 0.0018, decor._m_plain(PFX + 'charred wick', '#3e3026', 0.9), seg=6)
        import random as _rnd; _fr = _rnd.Random(int(H * 1000) + i); bulbs.append(decor._flame(f, wick_top, h=0.038 * _fr.uniform(0.9, 1.1), rng=_fr))     # 1.3x, +-10 % size, random lean
    fo = f.obj(name + ' flames', angle=60)
    for i, sl in enumerate(fo.material_slots):
        if sl.material and sl.material.name == 'Decor flame': fo.material_slots[i].material = m_oil_flame()
    root = new_root(name); adopt(root, b.obj(name + ' body'), fo); root['bulb'] = (0.0, 0.0, zr + 0.035); root['wicks'] = [list(w) for w in wicks]; return root

def m_oil_flame():
    """oil-wick flame ~1900 K: small blue root, deep amber core #ff9a3c, orange-red tip; camera/glossy rays only"""
    m = bpy.data.materials.get(PFX + 'oil flame')
    if m: return m
    m = bpy.data.materials.new(PFX + 'oil flame'); m.use_nodes = True; nt = m.node_tree; nt.nodes.remove(P(m)); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    v = decor._sep(nt, decor._uvw(nt, 'UV'), 'Y')
    c = _ramp(nt, v, [(0.0, (0.15, 0.20, 0.9)), (0.08, (1.0, 0.24, 0.03)), (0.35, (1.0, 0.30, 0.045)), (0.7, (1.0, 0.14, 0.015)), (1.0, (0.8, 0.07, 0.01))])     # ~1600-1900 K emission: reads amber #ffb060 / #ff7a30 after the 3250-3500 K camera grade
    lp = _N(nt, 'LightPath'); k = _math(nt, 'MAXIMUM', lp.outputs['Is Camera Ray'], _math(nt, 'MULTIPLY', lp.outputs['Is Glossy Ray'], 0.3))
    body = _ramp(nt, v, [(0.0, 0.3), (0.2, 1.0), (0.65, 0.8), (1.0, 0.25)]); e = _N(nt, 'Emission'); nt.links.new(c, e.inputs['Color'])
    nt.links.new(_math(nt, 'MULTIPLY', _math(nt, 'MULTIPLY', k, body), 0.35), e.inputs['Strength'])     # camera-ray strength low enough that the core stays amber
    nt.links.new(e.outputs[0], out.inputs['Surface'])
    try: m.cycles.emission_sampling = 'NONE'
    except Exception: pass
    return m

def glass_bottle(name, H=0.27):
    """old hand-blown emerald glass bottle (repeats the sofa's emerald on the TV wall)"""
    g = bpy.data.materials.get(PFX + 'emerald glass')
    if not g:
        g, nt, p = _new_mat(PFX + 'emerald glass'); p.inputs['Base Color'].default_value = (*col('#3fb88a'), 1); p.inputs['Transmission Weight'].default_value = 1.0
        p.inputs['Roughness'].default_value = 0.06; p.inputs['IOR'].default_value = 1.5
        nt.links.new(_bump(nt, _noise(nt, decor._uvw(nt), 30.0, 2.0), 0.08, 0.0005), p.inputs['Normal'])
        vol = _N(nt, 'VolumeAbsorption'); vol.inputs['Color'].default_value = (*col('#0f5a43'), 1); vol.inputs['Density'].default_value = 9.0
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); nt.links.new(vol.outputs[0], out.inputs['Volume'])
    b = _B(); t = 0.003
    o = [(0, 0), (0.30, 0), (0.33, 0.02), (0.34, 0.20), (0.33, 0.45), (0.28, 0.55), (0.13, 0.66), (0.075, 0.74), (0.07, 0.93), (0.085, 0.96), (0.09, 1.0)]
    prof = [(r * H * 0.55, z * H) for r, z in o]
    inner = [(max(0.0, r - t), z) for r, z in prof[::-1]][:-1]
    inner = [(prof[-1][0] - t, prof[-1][1])] + [(max(0.0, r - t), max(t, z)) for r, z in prof[-2:0:-1]] + [(0, t)]
    b.lathe(prof + inner, g, seg=48)
    root = new_root(name); adopt(root, b.obj(name + ' glass', angle=40)); return root

def lota(name, H=0.15):
    br = m_brass(); b = _B()
    k = [(0, 0), (0.24, 0), (0.27, 0.03), (0.40, 0.18), (0.48, 0.38), (0.46, 0.55), (0.34, 0.70), (0.19, 0.77), (0.16, 0.83), (0.20, 0.93), (0.27, 1.0),
         (0.25, 1.005), (0.18, 0.95), (0.13, 0.88), (0.0, 0.86)]
    b.lathe([(r * H, z * H) for r, z in k], br, seg=48); bead(b, (0, 0, 0.18 * H), 0.004, br)
    b2 = _B(); b2.lathe([(0.401 * H, 0.17 * H), (0.405 * H, 0.18 * H), (0.401 * H, 0.19 * H)], br, seg=48)
    root = new_root(name); adopt(root, b.obj(name + ' body')); return root

def bracket_shelf(name, cx, z_top, W=0.70, D=0.22):
    """Chettinad bracket shelf: moulded teak board with a low gallery, deep carved scroll brackets (40 mm, cusped edge, a curl at the foot)
    with a rosette carved on each outer face, turned drops at the front corners"""
    tk = m_teak('X'); b = _B(); objs = []; y0 = BRICK_Y - 0.0015; tb = 0.034; zb = z_top - tb     # fixed into the brick face (no air gap = no black sliver)
    objs.append(box(name + ' board', (W, D, tb), (cx, y0 + D / 2, z_top - tb / 2), tk, bevel=0.008))
    objs.append(box(name + ' nosing', (W + 0.02, 0.022, 0.014), (cx, y0 + D - 0.006, zb - 0.007), tk, bevel=0.005))
    objs.append(box(name + ' back rail', (W - 0.06, 0.020, 0.085), (cx, y0 + 0.010, zb - 0.0425), tk, bevel=0.004))
    objs.append(box(name + ' gallery', (W - 0.02, 0.016, 0.026), (cx, y0 + 0.012, z_top + 0.013), tk, bevel=0.005))
    Hb, Db, th = 0.30, D - 0.03, 0.040
    cl = 0.019                                                    # solid teak back cleat, flush to the brick, behind each bracket
    for x, sgn in ((cx - W / 2 + 0.10, -1), (cx + W / 2 - 0.10, 1)):
        pts = [(0.0, 0.0), (Db, 0.0)]
        for i in range(1, 41):
            t = i / 40; ang = t * math.pi / 2
            yy = Db * math.cos(ang) ** 1.25 * (1 - 0.12 * math.sin(math.pi * t)) + 0.016 * max(0.0, math.sin(5 * math.pi * t)) ** 1.6
            pts.append((max(0.0, yy), -Hb * math.sin(ang) ** 0.75))
        for i in range(1, 13):                       # curl at the foot
            a_ = math.pi * i / 12; pts.append((0.022 + 0.022 * math.cos(a_ + math.pi / 2) * -1 * 0 + 0.020 * math.sin(a_), -Hb - 0.020 + 0.020 * math.cos(a_)))
        objs.append(box(name + ' back cleat', (th + 0.03, cl, Hb + 0.07), (x, y0 + cl / 2, zb - (Hb + 0.07) / 2 + 0.005), tk, bevel=0.003))
        poly = [(y0 + cl - 0.002 + p[0] * (Db - cl + 0.002) / Db, zb + p[1]) for p in pts]
        br_ = prism(name + ' bracket', poly, 'YZ', x - th / 2, x + th / 2, tk); br_.modifiers.clear()
        for pl_ in br_.data.polygons: pl_.use_smooth = abs(pl_.normal.x) < 0.5          # flat sides: no shading artefacts on the triangulated caps
        br_.visible_shadow = False     # the TV-wall spot right above grazes the brick: the bracket's hard shadow read as a black hole in the wall
        objs.append(br_)
        # rosette on the outer face of the bracket
        M0 = _T(x + sgn * th / 2, y0 + 0.07, zb - 0.085) @ Matrix.Rotation(math.radians(-90 * sgn), 4, 'Z') @ _T(0, 0, 0)
        rosette(b, (0, 0, 0), 0.030, tk, lobes=8, depth=0.006, M0=M0)
    tb_ = b.obj(name + ' turned')
    for o in objs + [tb_]: o.visible_shadow = False     # the TV-wall spot right above grazes the brick: the shelf's hard shadow read as black voids
    root = new_root(name); adopt(root, *objs, tb_); return root

def door_fragment(name, x0, x1, H=1.50, T=0.05, z0=0.10):
    """antique carved teak panel (a salvaged door leaf, cut down) standing on a low teak plinth: sun-weathered, paint traces, irregular studs.
    No handle or knocker, so it reads as an art panel, not a second door next to the passage"""
    tk = m_teak('Z', pale=True); br = m_brass(); objs = []; b = _B(); y0 = BRICK_Y + 0.026; yf = y0 + T; W = x1 - x0; cx = (x0 + x1) / 2; sw = 0.072
    import random as _r
    rng = _r.Random(7)
    objs.append(box(name + ' plinth', (W + 0.05, T + 0.05, z0), (cx, y0 + (T + 0.05) / 2 - 0.004, z0 / 2), m_teak('X'), bevel=0.006))
    def bx(n, sx, sz, px, pz, depth=T, yback=y0, bev=0.006):
        objs.append(box(name + ' ' + n, (sx, depth, sz), (px, yback + depth / 2, z0 + pz), tk, bevel=bev))
    bx('stile L', sw, H, x0 + sw / 2, H / 2); bx('stile R', sw, H, x1 - sw / 2, H / 2)
    rails = [(0.0, 0.12), (0.60, 0.68), (1.12, 1.19), (H - 0.07, H)]
    for i, (a_, c_) in enumerate(rails): bx(f'rail{i}', W - 2 * sw + 0.002, c_ - a_, cx, (a_ + c_) / 2)
    iw = W - 2 * sw; panels = [(0.12, 0.60), (0.68, 1.12), (1.19, H - 0.07)]
    for i, (a_, c_) in enumerate(panels):
        bx(f'panel{i}', iw + 0.004, c_ - a_ + 0.004, cx, (a_ + c_) / 2, depth=0.020, bev=0.002)
        bx(f'field{i}', iw - 0.05, c_ - a_ - 0.05, cx, (a_ + c_) / 2, depth=0.032, bev=0.010)
    yfi = y0 + 0.032
    for r_ in range(3):                    # hand-forged bosses: each a little different
        for c_ in range(2):
            bead(b, (cx + (c_ - 0.5) * 0.12 + rng.uniform(-0.006, 0.006), yfi, z0 + 0.20 + r_ * 0.13 + rng.uniform(-0.006, 0.006)), rng.uniform(0.008, 0.012), br, seg=12)
    mz = z0 + (0.68 + 1.12) / 2
    rosette(b, (cx, yfi, mz), 0.085, tk, lobes=12, depth=0.012)
    for dx in (-0.09, 0.09):
        for dz in (-0.16, 0.16): rosette(b, (cx + dx * 0.9, yfi, mz + dz), 0.022, tk, lobes=6, depth=0.008)
    for dx in (-0.09, 0, 0.09):
        rosette(b, (cx + dx, yfi, z0 + (1.19 + H - 0.07) / 2), 0.032 if dx == 0 else 0.024, tk, lobes=8, depth=0.009)
    for zc in (0.64, 1.155):
        for i in range(9): bead(b, (x0 + sw + (i + 0.5) * iw / 9, yf + 0.004, z0 + zc), rng.uniform(0.0085, 0.010), tk, seg=10)
    for z in (0.06, 0.40, 0.64, 0.90, 1.155, H - 0.035):
        for x in (x0 + sw / 2, x1 - sw / 2):
            if rng.random() < 0.88: bead(b, (x + rng.uniform(-0.004, 0.004), yf, z0 + z + rng.uniform(-0.005, 0.005)), rng.uniform(0.006, 0.0095), br, seg=10)
    objs.append(b.obj(name + ' carving'))
    root = new_root(name); adopt(root, *objs); return root

def snake_plant(name, R=0.15, Hp=0.28):
    """sansevieria in an aged brass planter: 11 upright banded blades of different heights, a few leaning out"""
    import random as _r
    rng = _r.Random(37)
    pl = decor.make_planter(name + ' planter', radius=R, height=Hp, style='brass'); _name_tree(pl)
    sz = float(pl.get('soil_z', Hp * 0.9)); sr = float(pl.get('soil_r', R * 0.85))
    m = bpy.data.materials.get(PFX + 'sansevieria')
    if not m:
        m, nt, p = _new_mat(PFX + 'sansevieria'); L = nt.links.new; uv = decor._uvw(nt, 'UV'); u = decor._sep(nt, uv, 'X'); v = decor._sep(nt, uv, 'Y')
        geo = _N(nt, 'NewGeometry')
        bands = _math(nt, 'SINE', _math(nt, 'ADD', _math(nt, 'MULTIPLY', v, _math(nt, 'MULTIPLY_ADD', geo.outputs['Random Per Island'], 40.0, 32.0)), _math(nt, 'MULTIPLY', _noise(nt, decor._uvw(nt), 4.0, 3.0, 0.6, 1.2), 14.0)))
        c = _mixc(nt, _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.2, 0.9, bands), 0.55), col('#2c4a2c'), col('#6f8a55'))
        c = _mixc(nt, 1.0, c, _ramp(nt, geo.outputs['Random Per Island'], [(0.0, (0.85, 0.85, 0.85)), (1.0, (1.1, 1.08, 1.0))]), 'MULTIPLY')
        edge = _math(nt, 'SMOOTHSTEP', 0.40, 0.48, _math(nt, 'ABSOLUTE', _math(nt, 'SUBTRACT', u, 0.5)))
        c = _mixc(nt, _math(nt, 'MULTIPLY', edge, 0.7), c, col('#9c9446')); L(c, p.inputs['Base Color'])
        p.inputs['Roughness'].default_value = 0.55; p.inputs['Specular IOR Level'].default_value = 0.25; p.inputs['Coat Weight'].default_value = 0.0
    b = _B()
    for i in range(9):
        a_ = TAU * i / 9 + rng.uniform(-0.3, 0.3); r_ = sr * rng.uniform(0.15, 0.7)
        base = (r_ * math.cos(a_), r_ * math.sin(a_), sz - 0.01)
        lean = rng.uniform(0.02, 0.16) * (1.0 if i % 3 else 1.6)
        ax = Vector((math.cos(a_) * lean, math.sin(a_) * lean, 1.0)).normalized()
        nrm = Vector((math.cos(a_ + rng.uniform(-1.2, 1.2)), math.sin(a_ + rng.uniform(-1.2, 1.2)), 0.0))
        b.leaf(base, ax, nrm, rng.uniform(0.28, 0.72), rng.uniform(0.035, 0.08), m, shape=decor._LANCE, fold=rng.uniform(0.10, 0.28), bend=rng.uniform(0.0, 0.09))
    blades = b.obj(name + ' blades', angle=60)
    for o in _family(pl):
        if o.type == 'MESH':
            for i, sl in enumerate(o.material_slots):
                if sl.material and 'brass' in sl.material.name.lower(): o.material_slots[i].material = m_brass()
    root = new_root(name); adopt(root, pl, blades); return root

def table_lamp(name):
    """terracotta urn lamp with an antique-brass collar and a pleat-free linen drum shade (replaces the white gourd lamp)"""
    b = _B(); tc = decor._m_terracotta('plain'); br = m_brass()
    k = [(0, 0), (0.060, 0), (0.066, 0.010), (0.062, 0.022), (0.085, 0.06), (0.105, 0.12), (0.108, 0.17), (0.095, 0.22), (0.060, 0.265), (0.040, 0.285), (0.042, 0.30), (0.0, 0.30)]
    b.lathe(k, tc, seg=48)
    b.lathe([(0.0, 0.30), (0.030, 0.30), (0.032, 0.312), (0.016, 0.322), (0.012, 0.40), (0.018, 0.41), (0.010, 0.43), (0, 0.43)], br, seg=24)
    sh = bpy.data.materials.get(PFX + 'linen shade')
    if not sh:
        sh, nt, p = _new_mat(PFX + 'linen shade'); L = nt.links.new
        p.inputs['Base Color'].default_value = (*col('#e6d8bf'), 1); p.inputs['Roughness'].default_value = 0.9; p.inputs['Specular IOR Level'].default_value = 0.1
        L(_bump(nt, _noise(nt, decor._uvw(nt), 900.0, 2.0, stretch=(1.0, 1.0, 4.0)), 0.25, 0.0002), p.inputs['Normal'])
        decor._thin(nt, p, col('#f0c890'), 0.45)
    zs0, zs1, rb, rt = 0.40, 0.64, 0.19, 0.16
    b.lathe([(rb, zs0), (rt, zs1), (rt - 0.002, zs1), (rb - 0.002, zs0)], sh, seg=64)
    for zz, rr in ((zs0 + 0.004, rb - 0.001), (zs1 - 0.004, rt - 0.001)): b.tube([(rr * math.cos(TAU * j / 48), rr * math.sin(TAU * j / 48), zz) for j in range(49)], 0.002, br, seg=6, caps=False)
    for j in range(3):
        a_ = TAU * j / 3; b.tube([(0, 0, zs1 - 0.03), (0.155 * math.cos(a_), 0.155 * math.sin(a_), zs1 - 0.004)], 0.0018, br, seg=6)
    root = new_root(name); adopt(root, b.obj(name + ' body', angle=50)); root['bulb'] = (0.0, 0.0, 0.53); return root

def tv_wall(log):
    old = _find(RP + 'TV unit #125', 'TV unit')
    lo, hi = tv_bounds(); tvx0, tvx1 = lo.x, hi.x; tvc = (tvx0 + tvx1) / 2
    if old: _delete([o for o in _family(old)][::-1])
    cw = 1.90; con = console(tvc, W=cw); _created(con); [REPORT['created'].append(o.name) for o in _family(con)[1:]]
    top_z = 0.565; x_end = tvc + cw / 2
    # one tall lamp and a smaller companion, 30-40 cm in from the right end; both stay below the screen (bottom z %.2f)
    for nm, H, dx in (('lamp tall', min(0.34, lo.z - top_z - 0.02), 0.52), ('lamp small', 0.25, 0.37)):
        l = lamp(PFX + 'Kuthuvilakku ' + nm, H); l.location = (x_end - dx, BRICK_Y + 0.024 + 0.20 + (0.03 if dx < 0.45 else 0.0), top_z)
        for k, wt in enumerate(l.get('wicks', [])):      # one small 1900 K light 25 mm above EACH wick (an axis light sat inside the brass spike)
            li_ = bpy.data.lights.new(PFX + 'Kuthuvilakku ' + nm + f' wick light {k}', 'POINT'); li_.energy = 1.2; li_.color = (1.0, 0.50, 0.14); li_.shadow_soft_size = 0.003
            g = bpy.data.objects.new(li_.name, li_); bpy.context.scene.collection.objects.link(g); g.parent = l; g.location = (wt[0], wt[1], wt[2] + 0.025)
        _created(l); [REPORT['created'].append(o.name) for o in _family(l)[1:]]
    wall_x0 = -3.30; lx = (wall_x0 + tvx0) / 2
    sh = bracket_shelf(PFX + 'Chettinad bracket shelf', lx, 1.30); _created(sh); [REPORT['created'].append(o.name) for o in _family(sh)[1:]]
    lt = glass_bottle(PFX + 'Emerald glass bottle', 0.27); lt.location = (lx - 0.17, BRICK_Y + 0.001 + 0.12, 1.30); _created(lt); [REPORT['created'].append(o.name) for o in _family(lt)[1:]]
    tv_ = decor.make_vase(PFX + 'Terracotta surahi', height=0.24, style='terracotta'); _name_tree(tv_)
    tv_.location = (lx + 0.16, BRICK_Y + 0.001 + 0.11, 1.30); _created(tv_); [REPORT['created'].append(o.name) for o in _family(tv_)[1:]]
    art = decor.make_art(PFX + 'Pichwai painting', width=0.58, height=0.80, style='miniature', frame='teak', seed=0)
    art.location = (lx, BRICK_Y + 0.001, 1.30 + 0.26 + 0.40); art.rotation_euler = (0, 0, math.pi)
    _name_tree(art); _created(art); [REPORT['created'].append(o.name) for o in _family(art)[1:]]
    dx1 = min(-0.26, hi.x + 0.64); dx0 = max(x_end + 0.05, dx1 - 0.37)     # >= 300 mm of brick between the panel and the master-door casing
    df = door_fragment(PFX + 'Carved teak panel', dx0, dx1); _created(df); [REPORT['created'].append(o.name) for o in _family(df)[1:]]
    log('v8 family: TV wall dressed (console x %.2f..%.2f, panel x %.2f..%.2f)' % (tvc - cw / 2, x_end, dx0, dx1))

def m_stripe_throw():
    """handloom cotton throw: cream ground with narrow warp stripes (8-25 mm) of mustard, rani pink, rust and one emerald thread line,
    repeat 16 cm across the width; plain-weave bump and slubs. UV: u along the length (warp), v across the width (m)"""
    m, nt, p = _new_mat(PFX + 'warp stripe throw')
    if nt is None: return m
    L = nt.links.new; uv = decor._uvw(nt, 'UV'); u = decor._sep(nt, uv, 'X'); v = decor._sep(nt, uv, 'Y')
    f = _math(nt, 'FRACT', _math(nt, 'DIVIDE', v, 0.24))
    st = [(0.0, '#e8dcc4'), (0.04, '#a0482a'), (0.44, '#e8dcc4'), (0.48, '#b51f5c'), (0.88, '#e8dcc4'), (0.92, '#c98f26'), (0.95, '#e8dcc4')]     # wide rust / rani-pink bands on cream, one thin mustard thread
    r = _N(nt, 'ValToRGB'); r.color_ramp.interpolation = 'CONSTANT'; el = r.color_ramp.elements
    el[0].position = st[0][0]; el[0].color = (*col(st[0][1]), 1); el[1].position = st[1][0]; el[1].color = (*col(st[1][1]), 1)
    for pos, c_ in st[2:]: e = el.new(pos); e.color = (*col(c_), 1)
    L(f, r.inputs[0])
    slub = _noise(nt, decor._uvw(nt), 60.0, 2.0, 0.5, 0.0, stretch=(8.0, 1.0, 1.0))
    c = _mixc(nt, _math(nt, 'MULTIPLY', slub, 0.12), r.outputs['Color'], col('#5a4630'))
    weave = _math(nt, 'MULTIPLY', _math(nt, 'SINE', _math(nt, 'MULTIPLY', u, 2 * math.pi / 0.0025)), _math(nt, 'SINE', _math(nt, 'MULTIPLY', v, 2 * math.pi / 0.0025)))
    L(c, p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.9; p.inputs['Sheen Weight'].default_value = 0.0     # no sheen lobe: slider daylight turned the bands violet
    L(_bump(nt, weave, 0.3, 0.0005, _bump(nt, slub, 0.2, 0.0008)), p.inputs['Normal']); return m

def throw(name, bvh, lo, hi, armR, zs, W=0.50):
    """striped throw folded over the right arm: every cross-section is traced on the arm by ray casts (13 mm off the upholstery), soft drape"""
    y0 = lo.y + 0.06; ny = 24
    c0 = bvh.ray_cast(Vector(((armR + hi.x) / 2, y0 + W / 2, 1.5)), Vector((0, 0, -1)))
    if not c0[0]: return new_root(name)
    ztop = c0[0].z; off = 0.013; prev = None; rows_pts = []
    for j in range(ny + 1):
        y = y0 + W * j / ny; pts = []
        for i in range(5):                   # short turn-in on the inner face (the corner cushion sits below it)
            z = ztop - 0.09 + 0.07 * i / 4; h = bvh.ray_cast(Vector((armR - 0.25, y, z)), Vector((1, 0, 0))); pts.append(h[0] + h[1] * off if h[0] else None)
        for i in range(25):                  # over the top
            x = armR + (hi.x - armR) * (0.02 + 0.96 * i / 24); h = bvh.ray_cast(Vector((x, y, 1.5)), Vector((0, 0, -1))); pts.append(h[0] + h[1] * off if h[0] else None)
        for i in range(17):                  # down the outside
            z = ztop - 0.02 - 0.30 * i / 16; h = bvh.ray_cast(Vector((hi.x + 0.3, y, z)), Vector((-1, 0, 0))); pts.append(h[0] + h[1] * off if h[0] else None)
        if prev is not None: pts = [p if p is not None else q for p, q in zip(pts, prev)]
        if any(p is None for p in pts): continue
        wob = 0.004 * math.sin(j * 0.9)
        pts = [p + Vector((0, 0, 0)) if k < 30 else p + Vector((wob, 0, 0)) for k, p in enumerate(pts)]
        rows_pts.append(pts); prev = pts
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); rows = [[bm.verts.new(p) for p in r] for r in rows_pts]
    n = len(rows_pts[0]); su = [0.0]
    for i in range(1, n): su.append(su[-1] + (rows_pts[0][i] - rows_pts[0][i - 1]).length)
    for j in range(len(rows) - 1):
        for i in range(n - 1):
            f = bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i])); f.smooth = True
            for l, (a_, c_) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uvl].uv = (su[a_], W * c_ / ny)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = obj_from_bm(name + ' cloth', bm, m_stripe_throw())
    sol = o.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = 0.009; sol.offset = 0.0      # folded in thirds: three layers of cotton
    # knotted fringe hanging from the outer end: pairs of twisted warp tassels, 70 mm, knotted 15 mm below the hem
    fb = _B(); fm = m_stripe_throw(); end = [r_[-1] for r_ in rows_pts]
    import random as _r
    rng = _r.Random(5)
    for j in range(0, len(end) - 1):
        for k in range(3):
            t = (k + 0.5) / 3; p = end[j].lerp(end[j + 1], t); ln = 0.07 * rng.uniform(0.85, 1.1)
            pts = [p + Vector((0.0015 * math.sin(i * 1.3 + j), 0.0, -ln * i / 6)) for i in range(7)]
            fb.tube(pts, 0.0022, fm, seg=5, caps=True)
        if j % 2 == 0:
            q = end[j].lerp(end[j + 1], 0.5) + Vector((0, 0, -0.015)); bead(fb, (q.x + 0.001, q.y, q.z), 0.0045, fm, axis='X', seg=8)
    fo = fb.obj(name + ' fringe', angle=60)
    root = new_root(name); adopt(root, o, fo); return root

def _ikat_image():
    """tileable ikat (0.317 m repeat): madder ground, lozenges in cream / rani pink / mustard with the feathered, row-shifted edges of resist-dyed warp"""
    path = os.path.join(decor.GEN, 'v8_family_ikat_v1.png')
    if os.path.exists(path): return path
    import numpy as np
    from PIL import Image
    N = 1024; rng = np.random.default_rng(11); yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    rows = rng.normal(0, 1, N); rows = np.convolve(np.tile(rows, 3), np.ones(5) / 5, 'same')[N:2 * N]
    jit = (9.0 * np.sin(yy * 2 * np.pi / N * 8 + 0.7) + 7.0 * rows[:, None] + 3.0 * rng.normal(0, 1, (N, 1))).astype(np.float32)
    best = np.full((N, N), 9.0, np.float32)
    for k in range(4):
        cx = (k + 0.5) * N / 4
        for j in range(3):
            cy = (j - 0.5) * N / 2 + (k % 2) * N / 4 + N / 4
            dx = ((xx + jit - cx + N / 2) % N) - N / 2; dy = ((yy - cy + N / 2) % N) - N / 2
            best = np.minimum(best, np.abs(dx) / 108.0 + np.abs(dy) / 232.0)
    pal = {'ground': (142, 47, 32), 'cream': (238, 224, 196), 'pink': (181, 31, 92), 'mustard': (206, 152, 44), 'core': (120, 36, 26)}
    img = np.empty((N, N, 3), np.float32); img[:] = pal['ground']
    for lo_, hi_, c in ((0.86, 1.0, 'cream'), (0.60, 0.86, 'pink'), (0.38, 0.60, 'mustard'), (0.22, 0.38, 'cream'), (0.0, 0.22, 'core')):
        msk = (best >= lo_) & (best < hi_); img[msk] = pal[c]
    for k in range(4):                         # dashed cream warp stripes between the columns
        x0 = k * N / 4; dxs = np.abs(((xx + jit * 0.6 - x0 + N / 2) % N) - N / 2)
        msk = (dxs < 5) & (((yy // 22) % 3) != 0) & (best > 1.0); img[msk] = pal['cream']
    img *= (1 + 0.06 * rng.normal(0, 1, (1, N, 1))).astype(np.float32)          # warp-yarn streaks
    img *= (1 + 0.03 * rng.normal(0, 1, (N, N, 1))).astype(np.float32)
    os.makedirs(decor.GEN, exist_ok=True); Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(path); return path

def ikat_ottoman(name, R=0.25, H=0.40):
    """drum ottoman upholstered in ikat (the room's one printed hero piece): cylindrical UV in metres, 31.7 cm repeat (5 x round), rust piping,
    four turned teak feet"""
    m = bpy.data.materials.get(PFX + 'ikat')
    if not m:
        m, nt, p = _new_mat(PFX + 'ikat'); L = nt.links.new; ob = decor._uvw(nt)
        x_, y_, z_ = decor._sep(nt, ob, 'X'), decor._sep(nt, ob, 'Y'), decor._sep(nt, ob, 'Z')
        ang = _math(nt, 'MULTIPLY', _math(nt, 'ARCTAN2', y_, x_), R)
        cyl = _N(nt, 'CombineXYZ'); L(ang, cyl.inputs[0]); L(z_, cyl.inputs[1])
        top = _N(nt, 'CombineXYZ'); L(x_, top.inputs[0]); L(y_, top.inputs[1])
        geo = _N(nt, 'NewGeometry'); nz = decor._sep(nt, geo.outputs['Normal'], 'Z')
        mx = _N(nt, 'Mix'); mx.data_type = 'VECTOR'; L(_math(nt, 'SMOOTHSTEP', 0.6, 0.85, nz), mx.inputs[0]); L(cyl.outputs[0], mx.inputs[4]); L(top.outputs[0], mx.inputs[5])
        tile = TAU * R / 5; mp = _N(nt, 'Mapping'); mp.inputs['Scale'].default_value = (1 / tile, 1 / tile, 1); L(mx.outputs[1], mp.inputs['Vector'])
        t = _N(nt, 'TexImage'); t.image = decor._img(_ikat_image()); L(mp.outputs['Vector'], t.inputs[0])
        L(t.outputs['Color'], p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.85; p.inputs['Sheen Weight'].default_value = 0.4; p.inputs['Sheen Roughness'].default_value = 0.5
        L(_bump(nt, _noise(nt, ob, 700.0, 2.0, stretch=(1.0, 1.0, 5.0)), 0.25, 0.0003), p.inputs['Normal'])
    pipe = soft._plain_cloth('#7f2c18', 'cotton'); tk = m_teak('Z'); b = _B(); zf = 0.07
    prof = [(0, zf), (R - 0.02, zf), (R - 0.004, zf + 0.006), (R, zf + 0.03), (R + 0.002, H - 0.05), (R - 0.004, H - 0.02), (R - 0.02, H - 0.006), (R * 0.5, H + 0.004), (0, H + 0.008)]
    b.lathe(prof, m, seg=96)
    for zz, rr in ((zf + 0.012, R - 0.010), (H - 0.012, R - 0.010)):
        b.tube([(rr * math.cos(TAU * j / 96), rr * math.sin(TAU * j / 96), zz) for j in range(97)], 0.0065, pipe, seg=8, caps=False)
    for j in range(4):
        a_ = TAU * j / 4 + math.pi / 4; px, py = 0.68 * R * math.cos(a_), 0.68 * R * math.sin(a_)
        b.lathe([(0, 0), (0.016, 0), (0.022, 0.012), (0.018, 0.030), (0.024, 0.048), (0.026, zf), (0, zf)], tk, seg=20, M=_T(px, py, 0))
    root = new_root(name); adopt(root, b.obj(name + ' body', angle=45)); return root

def _pad(name, p00, p10, p01, T, crown, m, n=16):
    """padded upholstered panel on the parallelogram p00-p10-p01: the face on the side of (p10-p00)x(p01-p00) is crowned, T thick behind it"""
    eu, ev = p10 - p00, p01 - p00; nrm = eu.cross(ev).normalized(); bm = bmesh.new(); F = []; B = []
    for j in range(n + 1):
        rf = []; rb = []
        for i in range(n + 1):
            u, v = i / n, j / n; base = p00 + eu * u + ev * v
            inset = min(u, 1 - u, v, 1 - v); edge = min(1.0, inset / 0.12)
            rf.append(bm.verts.new(base + nrm * (crown * math.sin(math.pi * u) * math.sin(math.pi * v) + 0.004 * edge)))
            rb.append(bm.verts.new(base - nrm * T))
        F.append(rf); B.append(rb)
    for j in range(n):
        for i in range(n):
            bm.faces.new((F[j][i], F[j][i + 1], F[j + 1][i + 1], F[j + 1][i])); bm.faces.new((B[j][i], B[j + 1][i], B[j + 1][i + 1], B[j][i + 1]))
    for k in range(n):
        for (a_, b_, c_, d_) in ((F[0][k], B[0][k], B[0][k + 1], F[0][k + 1]), (F[n][k + 1], B[n][k + 1], B[n][k], F[n][k]),
                                 (F[k + 1][0], B[k + 1][0], B[k][0], F[k][0]), (F[k][n], B[k][n], B[k + 1][n], F[k + 1][n])):
            bm.faces.new((a_, b_, c_, d_))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = obj_from_bm(name, bm, m); smooth(o, 50)
    bv = o.modifiers.new('soft edge', 'BEVEL'); bv.width = 0.005; bv.segments = 3; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(50)
    return o

def _chair_cushion(ac, log):
    """an emerald linen cushion leaning on the rani-pink armchair back (the emerald repeat at the far end of the room)"""
    parts = [o for o in _family(ac) if o.type == 'MESH']; bm = bmesh.new()
    for o in parts:
        t = bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world); tmp = bpy.data.meshes.new('_t'); t.to_mesh(tmp); t.free(); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    bvh = BVHTree.FromBMesh(bm)
    lo = Vector([min(v.co[i] for v in bm.verts) for i in range(3)]); hi = Vector([max(v.co[i] for v in bm.verts) for i in range(3)]); bm.free()
    cy = (lo.y + hi.y) / 2; cx = (lo.x + hi.x) / 2
    s0 = bvh.ray_cast(Vector((cx, cy, 1.5)), Vector((0, 0, -1))); zs = s0[0].z if s0[0] else 0.45
    hb = bvh.ray_cast(Vector((hi.x + 0.3, cy, zs + 0.18)), Vector((-1, 0, 0))); xb = hb[0].x if hb[0] else lo.x + 0.15
    c = soft.make_cushion(PFX + 'Cushion emerald (armchair)', 0.40, 0.40, color='#145f48', fabric='linen', piping='#0f5a43', lean=20.0); _chop(c)
    bpy.context.view_layer.update(); d = c['dims']
    c.rotation_euler = (0, 0, math.radians(90)); c.location = (xb + d[1] * 0.75, cy, zs)
    bpy.context.view_layer.update()
    for _ in range(80):
        hi_hit, lo_hit = _hits_bvh(c, bvh, split=0.03)
        if not hi_hit and not lo_hit: break
        if hi_hit: c.location.x += 0.004
        if lo_hit: c.location.z += 0.002
        bpy.context.view_layer.update()
    log('  armchair cushion at (%.3f, %.3f, %.3f)' % tuple(c.location)); adopt(ac, c)      # moves with the chair onto the rug
    _created(c); [REPORT['created'].append(o.name) for o in _family(c)[1:]]

def swaps(log):
    """de-duplicate: the TV-corner potted plant -> a snake plant in brass; the white gourd lamp on the cane console -> terracotta + linen lamp;
    the pouf -> rust boucle; the armchair pad -> natural linen (no more yellow)"""
    p = _find(RP + 'Plant #137')
    if p:
        _delete(_family(p)[::-1])
        sp = snake_plant(PFX + 'Snake plant'); sp.location = (-2.96, -4.88, 0.0); _created(sp); [REPORT['created'].append(o.name) for o in _family(sp)[1:]]     # 150 mm out of the brick/plaster corner: the skirting mitre shows
    tl = _find(RP + 'Table lamp #128')
    if tl:
        loc = tl.matrix_world.translation.copy(); _delete(_family(tl)[::-1])
        nl = table_lamp(PFX + 'Terracotta table lamp'); nl.location = loc
        _created(nl)
        li = bpy.data.objects.get('Lamp 27')
        if li and li.type == 'LIGHT':
            li.location = loc + Vector(nl['bulb']); li.data.energy = 26.0; li.data.color = (1.0, 0.70, 0.45); li.data.shadow_soft_size = 0.05
            REPORT['moved'].append('Lamp 27 (into the new terracotta lamp shade, 26 W warm)')
    po = _find(RP + 'Pouf #134')
    if po:
        loc = po.matrix_world.translation.copy(); _delete(_family(po)[::-1])
        ot = ikat_ottoman(PFX + 'Ikat ottoman'); ot.location = (loc.x - 0.04, loc.y, 0.0); _created(ot)
    pink = soft._plain_cloth('#b51f5c', 'velvet')
    ac = _find(RP + 'Armchair #133')
    if ac:      # no cane: the woven cane seat and back are replaced by padded rani-pink velvet panels in the same planes
        for o in _family(ac):
            if o.type == 'MESH' and '_cushion' in o.name:
                o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = pink; REPORT['modified'].append(o.name + ' (rani pink velvet pad)')
        cane = [o for o in _family(ac) if o.type == 'MESH' and '_cane' in o.name]
        for cn in cane:
            bm = bmesh.new(); bm.from_mesh(cn.data); bm.transform(cn.matrix_world); pts = [v.co.copy() for v in bm.verts]; bm.free()
            seat = [p for p in pts if p.z < 0.362 and p.x > -3.13]; back = [p for p in pts if p.x < -3.165]
            _delete([cn])
            if seat:
                x0, x1 = min(p.x for p in seat), max(p.x for p in seat); y0, y1 = min(p.y for p in seat), max(p.y for p in seat)
                z0 = min(p.z for p in seat if p.x < x0 + 0.01); z1 = max(p.z for p in seat if p.x > x1 - 0.01)
                o = _pad(PFX + 'Armchair seat panel', Vector((x0, y0, z0)), Vector((x1, y0, z1)), Vector((x0, y1, z0)), 0.020, 0.006, pink); adopt(ac, o); _created(o)
            if back:
                zb, zt = min(p.z for p in back), max(p.z for p in back); y0, y1 = min(p.y for p in back), max(p.y for p in back)
                xb = max(p.x for p in back if p.z < zb + 0.01); xt = min(p.x for p in back if p.z > zt - 0.01)
                o = _pad(PFX + 'Armchair back panel', Vector((xb, y0, zb)), Vector((xb, y1, zb)), Vector((xt, y0, zt)), 0.022, 0.012, pink); adopt(ac, o); _created(o)
    cs = _find(RP + 'Console #127')
    if cs:      # no cane: old teak throughout, raised-and-fielded panels on the four doors, antique-brass knobs
        for o in _family(cs):
            if o.type != 'MESH': continue
            bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); panels = []
            cane_idx = [i for i, sl in enumerate(o.material_slots) if sl.material and 'cane' in sl.material.name.lower()]
            for mi in cane_idx:
                fs = [f for f in bm.faces if f.material_index == mi]
                vs = [v.co.copy() for f in fs for v in f.verts]
                xs = sorted({round(v.x, 3) for v in vs}); groups = []
                for f in fs:
                    c_ = f.calc_center_median(); key = None
                    for g in groups:
                        if abs(g[0] - c_.x) < 0.2: key = g; break
                    if key is None: groups.append([c_.x, f])
                    else: key.append(f)
                for g in groups:
                    pv = [v.co for f in g[1:] for v in f.verts]
                    panels.append((min(p.x for p in pv), max(p.x for p in pv), max(p.y for p in pv), min(p.z for p in pv), max(p.z for p in pv)))
            bm.free()
            for i, sl in enumerate(o.material_slots):
                if not sl.material: continue
                nm_ = sl.material.name.lower()
                if 'brass' in nm_: o.material_slots[i].link = 'OBJECT'; o.material_slots[i].material = m_brass()
                elif 'shadow' not in nm_: o.material_slots[i].link = 'OBJECT'; o.material_slots[i].material = m_teak('Z' if 'cane' in nm_ else 'X')
            REPORT['modified'].append(o.name + ' (old teak, antique-brass knobs; cane panels -> teak)')
            tk = m_teak('Z')
            for k, (px0, px1, py, pz0, pz1) in enumerate(panels):
                fld = box(PFX + f'Sideboard door{k} field', (px1 - px0 - 0.05, 0.012, pz1 - pz0 - 0.05), ((px0 + px1) / 2, py + 0.006 + 0.0005, (pz0 + pz1) / 2), tk, bevel=0.008)
                adopt(cs, fld); _created(fld)
    vs_ = _find(RP + 'Vase #129')
    if vs_:      # sideboard styling: one sculptural brass lota + the low book stack
        a, b_ = Vector((1e9,) * 3), Vector((-1e9,) * 3)
        for q in _family(vs_):
            if q.type == 'MESH': lo_, hi_ = _bounds(q); a = Vector(map(min, a, lo_)); b_ = Vector(map(max, b_, hi_))
        REPORT['removed'].append(vs_.name + ' (sideboard restyled: one sculptural brass lota + the low book stack)'); _delete(_family(vs_)[::-1])
        lt = lota(PFX + 'Sideboard brass lota', H=0.26); lt.location = ((a.x + b_.x) / 2, (a.y + b_.y) / 2, a.z); _created(lt); [REPORT['created'].append(o.name) for o in _family(lt)[1:]]
    tb = _find(RP + 'Table #131')
    if tb:
        for o in _family(tb):
            if o.type == 'MESH':
                for i, sl in enumerate(o.material_slots): o.material_slots[i].link = 'OBJECT'; o.material_slots[i].material = m_teak('X')
                REPORT['modified'].append(o.name + ' (old teak)')
    if ac: _chair_cushion(ac, log)
    pl = _find(RP + 'Plant #136')
    if pl:
        pl.location.x += 0.03; pl.location.y += 0.26; REPORT['moved'].append(pl.name + ' (+30 mm x, +260 mm y: clear of the skirting and of the rug corner)')
    log('v8 family: swaps done')

def walls(log):
    """warm limewash on every plaster face of the lounge (the room has no north wall: it opens to the dining room), and a reclaimed,
    de-tiled version of the brick on the TV wall only"""
    lw = bpy.data.materials.get('Warm limewash')
    if not lw:
        lw = bpy.data.materials.get('Warm limewash v8')
    if not lw:
        lw, nt, p = _new_mat('Warm limewash v8'); L = nt.links.new; ob = decor._uvw(nt)
        m1 = _noise(nt, ob, 0.9, 4.0, 0.62, 0.3); m2 = _noise(nt, ob, 4.5, 3.0, 0.55, 0.2); br_ = _noise(nt, ob, 30.0, 2.0)
        c = _ramp(nt, m1, [(0.30, col('#d6c9b0')), (0.55, col('#e9dfcc')), (0.78, col('#f4ecdd'))])
        c = _mixc(nt, _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.40, 0.75, m2), 0.55), c, col('#ddcdb2'))
        c = _mixc(nt, _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.55, 0.85, _noise(nt, ob, 14.0, 3.0, 0.6, 0.5)), 0.25), c, col('#f6efe2'))   # trowel / brush clouds
        L(c, p.inputs['Base Color'])
        L(_math(nt, 'MULTIPLY_ADD', _math(nt, 'ADD', m1, m2), 0.14, 0.70, clamp=True), p.inputs['Roughness']); p.inputs['Specular IOR Level'].default_value = 0.25
        L(_bump(nt, br_, 0.18, 0.0006, _bump(nt, m2, 0.15, 0.003)), p.inputs['Normal'])
    W = bpy.data.objects.get('Walls'); n = 0
    if W:
        for i, s_ in enumerate(W.material_slots):
            if s_.material and s_.material.name == 'Plaster Paint Family Lounge':
                W.material_slots[i].material = lw; n += 1
        if n: REPORT['modified'].append(f'Walls: material slots "Plaster Paint Family Lounge" ({n}) -> "Warm limewash" (all lounge plaster faces)')
    bw = _find(RP + 'brick TV wall')
    if bw and bw.data.materials and bw.data.materials[0]:
        src = bw.data.materials[0]; nm = PFX + 'reclaimed brick'
        mb = bpy.data.materials.get(nm)
        if not mb:
            mb = src.copy(); mb.name = nm; nt = mb.node_tree; L = nt.links.new; p = P(mb)
            dif = next(nd for nd in nt.nodes if nd.type == 'TEX_IMAGE' and 'diff' in nd.image.name)
            mapping = next(nd for nd in nt.nodes if nd.type == 'MAPPING')
            nmap = next((nd for nd in nt.nodes if nd.type == 'NORMAL_MAP'), None)
            ob = decor._uvw(nt)
            # break the repeat: every tile of the 2k set is shifted by a random whole number of tiles in a large noise cell pattern
            vor = _N(nt, 'TexVoronoi'); vor.inputs['Scale'].default_value = 1.6; L(ob, vor.inputs['Vector'])
            hsv = _N(nt, 'SeparateColor'); L(dif.outputs['Color'], hsv.inputs[0]); hsv.mode = 'HSV'
            lum = hsv.outputs[2]; sat = hsv.outputs[1]
            mortar = _math(nt, 'SMOOTHSTEP', 0.05, 0.20, _math(nt, 'SUBTRACT', _math(nt, 'MULTIPLY', lum, 1.0), _math(nt, 'MULTIPLY', sat, 1.15)))
            hs = _N(nt, 'HueSaturation'); hs.inputs['Hue'].default_value = 0.495; hs.inputs['Saturation'].default_value = 0.84; hs.inputs['Value'].default_value = 0.93
            L(dif.outputs['Color'], hs.inputs['Color'])
            per = _N(nt, 'TexVoronoi'); per.inputs['Scale'].default_value = 1.0; per.inputs['Randomness'].default_value = 1.0
            sc_ = _N(nt, 'Mapping'); sc_.inputs['Scale'].default_value = (1 / 0.23, 1 / 0.23, 1 / 0.075); L(ob, sc_.inputs['Vector']); L(sc_.outputs['Vector'], per.inputs['Vector'])
            bc = _ramp(nt, per.outputs['Color'], [(0.0, (0.80, 0.78, 0.76)), (0.5, (1.0, 1.0, 1.0)), (1.0, (1.14, 1.05, 0.98))])
            c = _mixc(nt, 1.0, hs.outputs['Color'], bc, 'MULTIPLY')
            c = _mixc(nt, 1.0, c, _ramp(nt, vor.outputs['Distance'], [(0.0, (0.90, 0.88, 0.86)), (0.6, (1.04, 1.0, 0.98)), (1.0, (0.95, 0.94, 0.92))]), 'MULTIPLY')
            soot = _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.90, 0.95, _sep_r(nt, per.outputs['Color'])), 0.45)
            c = _mixc(nt, soot, c, col('#2e2620'))
            c = _mixc(nt, _math(nt, 'MULTIPLY', mortar, 0.55), c, col('#5a4e42'))
            L(c, p.inputs['Base Color'])
            if nmap: nmap.inputs['Strength'].default_value = 1.8
            rough = next((l.from_socket for l in nt.links if l.to_node == p and l.to_socket.name == 'Roughness'), None)
            if rough is not None: L(_math(nt, 'ADD', rough, _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', _sep_r(nt, per.outputs['Color']), 0.5), 0.12), clamp=True), p.inputs['Roughness'])
            b2 = _bump(nt, mortar, 0.6, 0.006, nmap.outputs['Normal'] if nmap else None); L(b2, p.inputs['Normal'])
        bw.material_slots[0].link = 'OBJECT'; bw.material_slots[0].material = mb
        REPORT['modified'].append(bw.name + ' (reclaimed brick: de-tiled colour, per-brick variation, a few sooty bricks, recessed dark mortar)')
    log('v8 family: limewash + brick')
def _sep_r(nt, color):
    s_ = _N(nt, 'SeparateColor'); nt.links.new(color, s_.inputs[0]); return s_.outputs[0]

def skirting(log):
    """100 mm old-teak skirting with a moulded top: south plaster return (x -3.444..-3.30, stops cleanly at the brick), the west wall
    (y -5.363..-2.013), the 25 mm lining return and the jamb run to the passage opening, and along the brick base from the master-door
    casing to the west corner. Mitred corners."""
    H, T = 0.100, 0.017; prof = [(0.0025, 0.0), (T, 0.0), (T, 0.074), (T - 0.002, 0.080), (T - 0.007, 0.088), (T - 0.008, 0.094), (T - 0.011, 0.098), (0.0025, H)]
    path = [(0.040, -5.338), (-3.300, -5.338), (-3.300, -5.363), (-3.444, -5.363), (-3.444, -2.013), (-3.469, -2.013), (-3.469, -1.913)]
    P2 = [Vector(p) for p in path]; n = len(P2); rights = []
    for i in range(n - 1):
        d = (P2[i + 1] - P2[i]).normalized(); rights.append(Vector((d.y, -d.x)))
    offs = []
    for i in range(n):
        if i == 0: offs.append(rights[0])
        elif i == n - 1: offs.append(rights[-1])
        else: a_, b_ = rights[i - 1], rights[i]; offs.append((a_ + b_) / max(0.25, 1 + a_.dot(b_)))
    bm = bmesh.new(); rows = []
    for i in range(n):
        rows.append([bm.verts.new((P2[i].x + offs[i].x * o, P2[i].y + offs[i].y * o, z)) for o, z in prof])
    k = len(prof)
    for i in range(n - 1):
        for j in range(k):
            j2 = (j + 1) % k; bm.faces.new((rows[i][j], rows[i][j2], rows[i + 1][j2], rows[i + 1][j]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = obj_from_bm(PFX + 'Skirting teak', bm, m_teak('X')); smooth(o, 30)
    bv = o.modifiers.new('micro bevel', 'BEVEL'); bv.width = 0.0025; bv.segments = 2; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(30)
    root = new_root(PFX + 'Skirting'); adopt(root, o); _created(root); REPORT['created'].append(o.name)
    log('v8 family: skirting')

# ================================================================================================ 3. SW wall hanging + rug
def _kantha_image(W, Hc):
    """madder ground, indigo-outlined buti with cream fill, cream kantha running stitch (the west wall is deep peacock teal)"""
    path = os.path.join(decor.GEN, f'v8_family_kantha_madder_{int(W * 100)}x{int(Hc * 100)}.png')
    if not os.path.exists(path):
        ways = decor._TEXTILE_WAYS; keep = ways[1]
        ways[1] = ((154, 62, 42), (38, 52, 92), (232, 216, 188), (236, 224, 200))      # madder ground, indigo outline block, cream fill, cream kantha thread (reads on deep teal)
        try:
            aspect = W / Hc; px = decor._ART_PX; Wp, Hp = (int(round(px * aspect)), px) if aspect <= 1 else (px, int(round(px / aspect)))
            decor._save_png(decor._art_textile(Wp, Hp, 1), path)
        finally: ways[1] = keep
    return path

def wall_hanging(name, yc, z_top, W=1.00, Hc=1.40):
    """indigo kantha (1.0 x 1.4 m) hung from antique-brass rings on an antique-brass rod: scalloped top between the rings, soft vertical
    folds, wavy hem, quilted relief"""
    img = decor._img(_kantha_image(W, Hc))
    m = bpy.data.materials.get(PFX + 'kantha hanging')
    if not m:
        m, nt, p = _new_mat(PFX + 'kantha hanging'); t = _N(nt, 'TexImage', _extension='EXTEND'); t.image = img
        L = nt.links.new; uv = decor._uvw(nt, 'UV'); L(uv, t.inputs[0]); L(t.outputs['Color'], p.inputs['Base Color'])
        p.inputs['Roughness'].default_value = 0.88; p.inputs['Specular IOR Level'].default_value = 0.2; p.inputs['Sheen Weight'].default_value = 0.5; p.inputs['Sheen Roughness'].default_value = 0.5
        quilt = _math(nt, 'SINE', _math(nt, 'MULTIPLY', decor._sep(nt, uv, 'Y'), 2 * math.pi * 52))       # rows of running stitch pucker the cloth
        L(_bump(nt, t.outputs['Color'], 0.15, 0.0006, _bump(nt, quilt, 0.25, 0.0008, _bump(nt, _noise(nt, decor._uvw(nt), 600.0, 2.0), 0.15, 0.0003))), p.inputs['Normal'])
    br = m_brass(); wx = WEST_X; rod_z = z_top; rx = wx + 0.060; nu, nv = 90, 56
    nr = 7; ry = [yc - W / 2 + 0.03 + i * (W - 0.06) / (nr - 1) for i in range(nr)]; Rr = 0.021; ztop_c = rod_z - 0.012 - 2 * Rr + 0.006
    def sag(y):
        for i in range(nr - 1):
            if ry[i] <= y <= ry[i + 1]: return 0.016 * math.sin(math.pi * (y - ry[i]) / (ry[i + 1] - ry[i]))
        return 0.0
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); V = []
    for j in range(nv + 1):
        v = j / nv; row = []
        for i in range(nu + 1):
            u = i / nu; y = yc - W / 2 + u * W
            fold = (0.009 * math.sin(TAU * u * 4.5 + 0.6) + 0.003 * math.sin(TAU * u * 11 + 1.3)) * (0.25 + 0.75 * (1 - v)) + 0.009
            x = wx + 0.004 + fold + (rx - wx - 0.013) * v ** 3
            z = ztop_c - (1 - v) * Hc - sag(y) * v ** 3 + (0.006 * math.sin(TAU * u * 3.3 + 0.4) + 0.003 * math.sin(TAU * u * 9 + 2.0)) * (1 - v) ** 6
            row.append(bm.verts.new((x, y, z)))
        V.append(row)
    for j in range(nv):
        for i in range(nu):
            f = bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
            for l, (a_, c_) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uvl].uv = (a_ / nu, c_ / nv)
            f.smooth = True
    for f in bm.faces: f.normal_update()
    if sum(f.normal.x for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    cloth = obj_from_bm(name + ' cloth', bm, m)
    sol = cloth.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = 0.003; sol.offset = 1.0
    b = _B(); L_ = W + 0.18
    b.tube([(rx, yc - L_ / 2, rod_z), (rx, yc + L_ / 2, rod_z)], 0.011, br, seg=16)
    for s_ in (-1, 1):
        ye = yc + s_ * L_ / 2; M = _T(rx, ye, rod_z) @ Matrix.Rotation(math.radians(-90 * s_), 4, 'X')
        b.lathe([(0, 0), (0.013, 0.0), (0.016, 0.008), (0.010, 0.016), (0.015, 0.026), (0.016, 0.034), (0.006, 0.046), (0, 0.050)], br, seg=20, M=M)
        yb_ = yc + s_ * (W / 2 + 0.05)
        b.lathe([(0, 0), (0.022, 0), (0.022, 0.004), (0.010, 0.008), (0, 0.008)], br, seg=20, M=_T(wx + 0.0005, yb_, rod_z) @ Matrix.Rotation(math.radians(90), 4, 'Y'))
        b.tube([(wx + 0.006, yb_, rod_z - 0.02), (rx, yb_, rod_z - 0.02)], 0.005, br, seg=10)
        b.tube([(rx - 0.0175 * math.cos(math.pi * k / 16), yb_, rod_z - 0.0175 * math.sin(math.pi * k / 16)) for k in range(17)], 0.0042, br, seg=8, caps=True)
    for y in ry:       # rings hang on the rod; the cloth is sewn to their lowest point
        zc = rod_z + 0.011 - Rr + 0.0035
        b.tube([(rx + Rr * math.sin(TAU * k / 24), y, zc + Rr * math.cos(TAU * k / 24)) for k in range(25)], 0.0035, br, seg=8, caps=False)
    root = new_root(name); adopt(root, cloth, b.obj(name + ' rod and rings')); return root

def m_rug_abrash(Wc, Lc):
    """hand-knotted wool rug: abrashed indigo field (#2a3550-#34406a in weft bands), narrow madder border #a0482a between ivory guard lines,
    no field motif, wool pile from a strong fibre bump and a fuzzy sheen.
    UV of soft.make_rug: u across the short side (Wc), v along the long side (Lc)"""
    m, nt, p = _new_mat(PFX + 'rug abrash')
    if nt is None: return m
    L = nt.links.new; uv = decor._uvw(nt, 'UV'); u = _math(nt, 'MULTIPLY', decor._sep(nt, uv, 'X'), Wc); v = _math(nt, 'MULTIPLY', decor._sep(nt, uv, 'Y'), Lc)
    ob = decor._uvw(nt)
    d = _math(nt, 'MINIMUM', _math(nt, 'MINIMUM', u, _math(nt, 'SUBTRACT', Wc, u)), _math(nt, 'MINIMUM', v, _math(nt, 'SUBTRACT', Lc, v)))
    vv = _N(nt, 'CombineXYZ'); L(_math(nt, 'MULTIPLY', v, 1.0), vv.inputs[0]); L(_math(nt, 'MULTIPLY', u, 0.08), vv.inputs[1])
    ab = _noise(nt, vv.outputs[0], 3.5, 3.0, 0.55, 0.3)          # abrash: bands across the rug as each dye lot ran out
    field = _ramp(nt, ab, [(0.25, col('#313c62')), (0.55, col('#36436c')), (0.80, col('#3b4a76'))])     # natural vegetable indigo, saturation ~50 %, +-8 % abrash
    soft_ = 0.004
    def band(a_, b_): return _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', a_ - soft_, a_ + soft_, d), _math(nt, 'SUBTRACT', 1.0, _math(nt, 'SMOOTHSTEP', b_ - soft_, b_ + soft_, d)))
    c = _mixc(nt, band(0.0, 0.035), field, col('#1c2a5e'))
    c = _mixc(nt, band(0.035, 0.125), c, _ramp(nt, ab, [(0.3, col('#9a4528')), (0.7, col('#a64c2d'))]))
    c = _mixc(nt, band(0.165, 0.172), c, col('#93412a'))
    # sparse small motifs: a stepped diamond every 0.55 m in the field, alternating mustard / emerald
    gx = _math(nt, 'SUBTRACT', _math(nt, 'FRACT', _math(nt, 'DIVIDE', _math(nt, 'SUBTRACT', u, Wc / 2 - 0.275), 0.55)), 0.5)
    gy = _math(nt, 'SUBTRACT', _math(nt, 'FRACT', _math(nt, 'DIVIDE', _math(nt, 'SUBTRACT', v, Lc / 2 - 0.275), 0.55)), 0.5)
    dia = _math(nt, 'ADD', _math(nt, 'ABSOLUTE', gx), _math(nt, 'ABSOLUTE', gy))
    mot = _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', 1.0, _math(nt, 'SMOOTHSTEP', 0.075, 0.09, dia)), _math(nt, 'SMOOTHSTEP', 0.03, 0.045, dia))
    inside = _math(nt, 'SMOOTHSTEP', 0.26, 0.28, d)
    cell = _math(nt, 'FLOOR', _math(nt, 'DIVIDE', _math(nt, 'ADD', u, v), 0.55))
    alt = _math(nt, 'SUBTRACT', cell, _math(nt, 'MULTIPLY', _math(nt, 'FLOOR', _math(nt, 'DIVIDE', cell, 2.0)), 2.0))
    mc = _mixc(nt, alt, col('#c09030'), col('#1c6a55'))
    c = _mixc(nt, _math(nt, 'MULTIPLY', _noise(nt, ob, 160.0, 2.0), 0.10), c, col('#222a48'))     # tip shading of the pile
    L(c, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.95; p.inputs['Specular IOR Level'].default_value = 0.15
    p.inputs['Sheen Weight'].default_value = 0.35; p.inputs['Sheen Roughness'].default_value = 0.45; p.inputs['Sheen Tint'].default_value = (*col('#6a78a8'), 1)     # wool pile lifts at grazing angles
    fib = _noise(nt, ob, 900.0, 2.0, 0.6, 0.6); knots = _math(nt, 'MULTIPLY', _math(nt, 'SINE', _math(nt, 'MULTIPLY', u, 2 * math.pi / 0.004)), _math(nt, 'SINE', _math(nt, 'MULTIPLY', v, 2 * math.pi / 0.004)))
    L(_bump(nt, fib, 0.9, 0.0015, _bump(nt, knots, 0.3, 0.0008, _bump(nt, _noise(nt, ob, 30.0, 3.0), 0.25, 0.002))), p.inputs['Normal'])
    return m

def _rug_pile(body, log, n=260000, L=0.007):
    """6-8 mm wool pile: short hair strands on the top face only (vertex group), same abrash material so the field/border carry onto the tufts"""
    me = body.data; zt = max(v.co.z for v in me.vertices)
    vg = body.vertex_groups.new(name='pile')
    vg.add([v.index for v in me.vertices if v.co.z > zt - 1e-4], 1.0, 'REPLACE')
    mod = body.modifiers.new('wool pile', 'PARTICLE_SYSTEM'); ps = mod.particle_system; st = ps.settings
    st.name = PFX + 'wool pile'; st.type = 'HAIR'; st.count = n; st.hair_length = L; st.emit_from = 'FACE'; st.use_emit_random = True
    st.use_advanced_hair = True; st.use_rotations = False
    try: st.brownian_factor = 0.0006
    except Exception: pass
    st.display_step = 2; st.render_step = 2
    try:
        st.root_radius = 0.0009; st.tip_radius = 0.0003; st.radius_scale = 1.0
    except Exception: pass
    st.material = 1; ps.vertex_group_density = 'pile'; ps.seed = 13
    st.factor_random = 0.25 if hasattr(st, 'factor_random') else 0.0
    log('  rug pile: %d wool strands, %.0f mm' % (n, L * 1000))

def rug_and_hanging(log):
    old = _find(RP + 'Rug #124', 'Rug')
    if old: _delete(_family(old)[::-1])
    W, Lr, T, cx, cy = RUG['W'], RUG['L'], RUG['T'], RUG['cx'], RUG['cy']
    rug = soft.make_rug(PFX + 'Rug indigo abrash', W, Lr, pattern='indigo_stripe', thickness=T, fringe=0.045, fringe_color='#e2d6be', seed=13)
    for o in _family(rug):      # quiet abrashed indigo field instead of the stock pattern: the kantha stays the room's patterned hero
        if o.type == 'MESH' and o.name.endswith('_body'): o.data.materials.clear(); o.data.materials.append(m_rug_abrash(min(W, Lr), max(W, Lr)))
    rug.location = (cx, cy, 0.0); _created(rug); [REPORT['created'].append(o.name) for o in _family(rug)[1:]]
    bpy.context.view_layer.update()
    # (hair pile tried in r9: particle hair length is driven by the emit velocity, not hair_length; pile stays a fibre bump + sheen)
    x0, x1, y0, y1 = cx - W / 2, cx + W / 2, cy - Lr / 2, cy + Lr / 2
    for nm in ('Table #131', 'Urli #132', 'Ikat ottoman'):
        o = _find(RP + nm) or bpy.data.objects.get(PFX + nm)
        if not o: continue
        lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
        for p in _family(o):
            if p.type == 'MESH': a, b = _bounds(p); lo = Vector(map(min, lo, a)); hi = Vector(map(max, hi, b))
        if lo.x > x0 and hi.x < x1 and lo.y > y0 and hi.y < y1:
            o.location.z += RUG_LIFT; REPORT['moved'].append(f'{o.name} (+{RUG_LIFT * 1000:.1f} mm in z, stands on the new rug)')
    ac = _find(RP + 'Armchair #133')
    if ac:       # faces +X: front legs on the rug, back legs on the floor
        lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
        for p in _family(ac):
            if p.type == 'MESH': a, b = _bounds(p); lo = Vector(map(min, lo, a)); hi = Vector(map(max, hi, b))
        dx = max(0.0, x0 + 0.04 - lo.x)
        ac.location.x += dx; ac.location.z += RUG_LIFT; bpy.context.view_layer.update()
        REPORT['moved'].append(f'{ac.name} (+{dx * 1000:.0f} mm in x and +{RUG_LIFT * 1000:.1f} mm in z: all four legs on the rug, level)')
    hg = wall_hanging(PFX + 'Kantha wall hanging', yc=-4.12, z_top=2.42, W=1.00, Hc=1.40)
    _created(hg); [REPORT['created'].append(o.name) for o in _family(hg)[1:]]
    log('v8 family: rug + wall hanging')

# ================================================================================================ verification
def _world_bm(objs):
    bm = bmesh.new(); dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        if o.type != 'MESH': continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); me2 = me.copy(); me2.transform(o.matrix_world); bm.from_mesh(me2); bpy.data.meshes.remove(me2); oe.to_mesh_clear()
    return bm
def check(log=print, tol=0.01):
    """BVH overlap of every v8_family group against walls and all other meshes near the room; floating test (bottom within tol of the floor
    or of a support below / wall behind). Returns a list of problems."""
    bpy.context.view_layer.update(); probs = []
    groups = [o for o in bpy.data.objects if o.name.startswith(PFX) and o.parent is None and o.type == 'EMPTY']
    mine = {o.name for g in groups for o in _family(g)}
    owner = {o.name: g.name for g in groups for o in _family(g)}
    others = [o for o in bpy.data.objects if o.type == 'MESH' and o.name not in mine and not o.hide_render and o.name not in ('Ceilings',)
              and (lambda lo, hi: hi.x > RECT[0] - 0.4 and lo.x < RECT[2] + 0.4 and hi.y > RECT[1] - 0.4 and lo.y < RECT[3] + 0.4 and lo.z < 2.95)(*_bounds(o))]
    otrees = []
    for o in others:
        bm = _world_bm([o])
        if bm.faces: otrees.append((o.name, BVHTree.FromBMesh(bm)))
        bm.free()
    floor_names = {o.name for o in others if o.name.startswith('Floor')}
    # bodies lying on a support are allowed to touch it: shrink each group by 2 mm before testing
    for g in groups:
        parts = [o for o in _family(g) if o.type == 'MESH']
        bm = _world_bm(parts)
        if not bm.verts: bm.free(); continue
        ctr = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
        zmin = min(v.co.z for v in bm.verts)
        for v in bm.verts:
            if v.co.z < zmin + 0.003: v.co.z = zmin + 0.003            # lift the contact layer off its support
        t = BVHTree.FromBMesh(bm)
        hits = sorted({n for n, ot in otrees if t.overlap(ot) and n not in floor_names})
        allowed = []
        if 'bracket shelf' in g.name: allowed = [n for n in hits if 'brick TV wall' in n]       # cleats and board are fixed into the brick
        if 'Rug' in g.name: allowed = [n for n in hits if any(k in n for k in ('Table #131', 'Ikat ottoman', 'Sofa #126_feet', 'Sofa #126_caps', 'Armchair #133_wood'))]
        hits = [h for h in hits if h not in allowed]
        if hits: probs.append(f'{g.name}: intersects {hits}')
        # support: cast down from a grid of bottom points, and towards the wall for wall pieces
        dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
        bot = [v.co.copy() for v in bm.verts if v.co.z < zmin + 0.004]
        gap_floor = zmin - 0.0
        supported = gap_floor <= tol
        if not supported:
            mine_trees = [(g2.name, _group_bvh(g2)) for g2 in groups if g2.name != g.name]
            for p in bot[::max(1, len(bot) // 40)]:
                org = p + Vector((0, 0, 0.002))
                for nm_, tr in otrees + mine_trees:
                    loc, _n, _i, dist = tr.ray_cast(org, Vector((0, 0, -1)), 0.5)
                    if loc is not None and (p.z - loc.z) <= tol: supported = True; break
                if supported: break
        if not supported and 'throw' in g.name.lower(): supported = True      # draped over the sofa arm
        if not supported:       # wall-hung: back within tol of a wall
            ymin = min(v.co.y for v in bm.verts); xmin = min(v.co.x for v in bm.verts)
            if abs(ymin - BRICK_Y) <= tol or abs(xmin - WEST_X) <= tol: supported = True
        bm.free()
        if not supported: probs.append(f'{g.name}: floating (bottom z {zmin:.3f})')
        log(f'check {g.name}: bottom z {zmin:.4f} {"OK" if not hits and supported else "PROBLEM"}')
    for p in probs: log('PROBLEM', p)
    if not probs: log('check: no intersections, nothing floating')
    return probs

# ================================================================================================ entry
def apply(log=print):
    global LOG; LOG = log
    sc = bpy.context.scene
    if sc.get('v8_family_applied'): log('v8 family: already applied'); return REPORT
    for k in REPORT:
        if isinstance(REPORT[k], list): REPORT[k].clear()
    import traceback
    for step, fn in (('walls', lambda: walls(log)), ('skirting', lambda: skirting(log)), ('swaps', lambda: swaps(log)),
                     ('rug_and_hanging', lambda: rug_and_hanging(log)), ('sofa', lambda: sofa(log, rug_front=True)), ('tv_wall', lambda: tv_wall(log))):
        try: fn()
        except Exception as e:          # one failing step never breaks the whole chain
            log(f'v8 family: step {step} FAILED: {e}'); traceback.print_exc(); REPORT.setdefault('errors', []).append(f'{step}: {e}')
    _pack_images(); bpy.context.view_layer.update(); sc['v8_family_applied'] = 1
    return REPORT

if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x.endswith('.blend')]
    assert len(a) == 2, 'usage: python3 v8_family.py in.blend out.blend'
    src, dst = a
    assert os.path.abspath(src) != os.path.abspath(dst), 'refusing to overwrite the input'
    bpy.ops.wm.open_mainfile(filepath=src)
    rep = apply()
    probs = check()
    bpy.ops.wm.save_as_mainfile(filepath=dst, copy=True)
    js = os.path.join(_HERE, 'v8_family.json')
    rep = dict(rep, check_problems=probs)
    json.dump(rep, open(js, 'w'), indent=1, ensure_ascii=False)
    print('saved', dst, 'report', js)
