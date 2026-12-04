"""v5 MASTER SUITE: a calm, rustic, 'special' master bedroom with a walk-in wardrobe that leads on to the ensuite.

    import v5_master; cams = v5_master.apply(log=print)

apply(log=print) edits the CURRENTLY OPEN scene (out/v4.blend state, called after restyle section 6d and before the lighting section 7)
and returns camera suggestions {name: ((cam_x, cam_y, cam_z), (look_x, look_y, look_z))} plus cams['route'] = [(x, y), ...] (floor points
for the walkthrough from the family-lounge door to inside the walk-in, >= 0.45 m clear of everything).  Suggested focal lengths per camera
are in v5_master.LENS (mm, 36 mm sensor).

Plan (Blender metres; master bedroom x -4.82..1.03, y -9.11..-5.46, H 2.9; ensuite door in the west wall at y -6.36..-5.66):
  - the west band becomes a WALK-IN WARDROBE: a full-height limewashed partition at x -3.15..-3.05 from the north wall to y -7.75, a short
    return wall, and an ARCHED OPENING (1.0 m wide, teak-lined, spring 2.05 m, crown 2.55 m) in a partition at x -3.70..-3.60 that lands on
    the solid part of the south wall (the south window starts at x -3.53 and is not touched).
    Inside: open teak hanging unit with brass rails and clothes (long hang + double hang) along the partition, open shelves + drawers on
    the west wall, a tufted terracotta bench on a dhurrie under a full-length arched teak mirror flanked by brass sconces on the axis of the
    arch, a cotton runner down the aisle, a cane pendant, soft LED shelf strips. The aisle leads straight to the existing ensuite door.
  - bedroom: antique carved teak KING bed (mattress 1.93 x 2.03; carved headboard frieze, brass finials, draped duvet, kantha razai) on
    a terracotta limewash arch niche that frames bed, nightstands and lamps; cane nightstands with terracotta ceramic lamps; an antique
    carved teak door panel hung on the partition (the room's second antique); jaipur rug; two reclaimed beams on the bed axis; teak
    skirting; cane chik blinds with terracotta tape on the south window; warm-sand limewash on every master-bedroom wall.
Palette: warm sand, burnt orange / terracotta, olive accents; shared threads oak floor, aged brass, cane, teak."""
import bpy, bmesh, math, os, sys, json
import numpy as np
from mathutils import Vector, Matrix

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)
_TOOLS = os.path.join(os.path.dirname(_HERE), 'assets', 'tools')
if _TOOLS not in sys.path: sys.path.insert(0, _TOOLS)
import common as C

ROOM = 'Master Bedroom'; WI = 'Master Walk-in'
X0, Y0, X1, Y1, H = -4.82, -9.11, 1.03, -5.46, 2.9
YS = -9.113                      # finished face of the south wall
YN = -5.488                      # finished face of the north wall (a 2.5 cm wall-panel layer sits on it for x < 0.08)
XE = 1.031                       # finished face of the east wall
BX = -1.44                       # bed centre x (headboard on the north wall)
BED_W, BED_L = 2.04, 2.19        # teak frame for a 1.93 x 2.03 mattress
NSW, NSD, NSH, NSG = 0.40, 0.40, 0.58, 0.02   # nightstands: width, depth, height, gap to the bed frame
PX0, PX1 = -3.15, -3.05          # east partition (walk-in | bedroom)
JY0, JY1 = -7.85, -7.75          # return wall
AX0, AX1 = -3.70, -3.60          # arch partition
AYC, AW, ASPR = -8.45, 1.0, 2.05 # arch centre y, clear width, springing height (semicircular head)
HX0, HX1 = PX0 - 0.58, PX0 - 0.004   # hanging unit (walk-in, along the partition)
WX0, WX1 = X0 + 0.002, X0 + 0.35     # shelves + drawers (walk-in, west wall)
SAND, TERRA, BURNT, OLIVE, IVORY = '#dccab0', '#b45a36', '#c8642a', '#5a6a38', '#efe4d0'
REMOVE = ['Bed #111', 'Nightstand #112', 'Nightstand #113', 'Nightstand #112 lamp', 'Nightstand #113 lamp', 'Bench #114', 'Wardrobe #115',
          'Armchair #116', 'Floor lamp #117', 'Round table #118', 'Console #119', 'Mirror #120', 'Vase #121', 'Rug #110']
WARM = 2700

# ------------------------------------------------------------------------------------------------ small helpers
def _coll(name):
    c = bpy.data.collections.get(name)
    if not c: c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c
def _link(o, c):
    for u in list(o.users_collection): u.objects.unlink(o)
    c.objects.link(o)
    for ch in o.children: _link(ch, c)
def _lin(h): return C.col(h)
def _tint_for(target, mean_srgb):
    a = _lin(target); b = _lin('#%02x%02x%02x' % tuple(mean_srgb)); return tuple(min(3.0, x / max(1e-4, y)) for x, y in zip(a, b))
def _bevel_finish(o, w=0.004, seg=2, angle=40):
    m = o.modifiers.new('bev', 'BEVEL'); m.width = w; m.segments = seg; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(angle); m.harden_normals = False
    C.finish(o); C.smooth(o, 40); return o
def _light(name, kind, loc, energy, size=0.05, rot=None, shape=None, sx=None, sy=None, spot=None):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy
    try: ld.use_temperature = True; ld.temperature = WARM; ld.color = (1, 1, 1)
    except Exception: ld.color = (1.0, 0.71, 0.42)
    if kind in ('POINT', 'SPOT'): ld.shadow_soft_size = size
    if kind == 'SPOT' and spot: ld.spot_size = math.radians(spot); ld.spot_blend = 0.6
    if kind == 'AREA':
        ld.shape = shape or 'RECTANGLE'; ld.size = sx or size; ld.size_y = sy or size
    o = bpy.data.objects.new(name, ld); bpy.context.scene.collection.objects.link(o); o.location = loc
    if rot: o.rotation_euler = rot
    return o
def _aim(o, target):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()
def _ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def _blur(a, r):
    """separable box blur (3 passes ~ gaussian), r in pixels"""
    r = max(1, int(r)); out = a.astype(np.float64)
    for _ in range(3):
        for ax in (0, 1):
            p = np.pad(out, [(r, r) if k == ax else (0, 0) for k in range(2)], mode='edge'); c = np.cumsum(p, axis=ax)
            c = np.concatenate([np.zeros_like(np.take(c, [0], axis=ax)), c], axis=ax); n = out.shape[ax]
            out = (np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=ax) - np.take(c, np.arange(0, n), axis=ax)) / (2 * r + 1)
    return out

class MB:
    """mesh builder: collect bmesh pieces (per material index) and emit ONE mesh object"""
    def __init__(self): self.V = []; self.F = []; self.M = []; self.S = []
    def add_bm(self, bm, mi=0, M=None, smooth=True):
        if M is not None: bm.transform(M)
        off = len(self.V); self.V += [tuple(v.co) for v in bm.verts]; bm.verts.index_update()
        for f in bm.faces: self.F.append([off + v.index for v in f.verts]); self.M.append(mi); self.S.append(smooth)
        bm.free()
    def box(self, size, loc, mi=0, bevel=0.0, seg=2, rotz=0.0):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
        if bevel > 0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(size) * 0.45), segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
        M = Matrix.Translation(loc) @ Matrix.Rotation(rotz, 4, 'Z'); self.add_bm(bm, mi, M)
    def cyl(self, r, depth, loc, mi=0, axis='Z', seg=16, rtop=None):
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r if rtop is None else rtop, depth=depth)
        R = {'Z': Matrix(), 'X': Matrix.Rotation(math.pi / 2, 4, 'Y'), 'Y': Matrix.Rotation(math.pi / 2, 4, 'X')}[axis]
        self.add_bm(bm, mi, Matrix.Translation(loc) @ R)
    def sphere(self, r, loc, mi=0, seg=12, scale=(1, 1, 1)):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(6, seg // 2), radius=r)
        self.add_bm(bm, mi, Matrix.Translation(loc) @ Matrix.Diagonal((*scale, 1)))
    def torus(self, R, r, loc, mi=0, axis='Y', seg=24, seg2=8):
        pts = []; bm = bmesh.new(); rings = []
        for i in range(seg):
            a = 2 * math.pi * i / seg; c = Vector((R * math.cos(a), 0, R * math.sin(a)))
            rings.append([bm.verts.new(c + r * (math.cos(2 * math.pi * k / seg2) * c.normalized() + math.sin(2 * math.pi * k / seg2) * Vector((0, 1, 0)))) for k in range(seg2)])
        for i in range(seg):
            r0, r1 = rings[i], rings[(i + 1) % seg]
            for k in range(seg2): bm.faces.new((r0[k], r0[(k + 1) % seg2], r1[(k + 1) % seg2], r1[k]))
        R_ = {'Y': Matrix(), 'X': Matrix.Rotation(math.pi / 2, 4, 'Z')}[axis]; self.add_bm(bm, mi, Matrix.Translation(loc) @ R_)
    def sweep(self, pts, r, mi=0, seg=6):
        """tube of radius r along a polyline (list of Vector)"""
        bm = bmesh.new(); rings = []; pts = [Vector(p) for p in pts]
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); a = t.orthogonal().normalized(); b = t.cross(a)
            rings.append([bm.verts.new(p + r * (math.cos(2 * math.pi * k / seg) * a + math.sin(2 * math.pi * k / seg) * b)) for k in range(seg)])
        for r0, r1 in zip(rings, rings[1:]):
            for k in range(seg): bm.faces.new((r0[k], r0[(k + 1) % seg], r1[(k + 1) % seg], r1[k]))
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1]); self.add_bm(bm, mi)
    def build(self, name, mats, angle=40):
        me = bpy.data.meshes.new(name); me.from_pydata(self.V, [], self.F); me.update()
        for m in mats: me.materials.append(m)
        me.polygons.foreach_set('material_index', self.M); me.polygons.foreach_set('use_smooth', self.S)
        o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
        try: me.set_sharp_from_angle(angle=math.radians(angle))
        except Exception: pass
        return o

def _prism_yz(poly, x0, x1, name, material, bevel=0.004):
    """extrude a polygon given in the (y, z) plane along x from x0 to x1 -> object"""
    bm = bmesh.new(); a = [bm.verts.new((x0, y, z)) for y, z in poly]; b = [bm.verts.new((x1, y, z)) for y, z in poly]; n = len(poly)
    bm.faces.new(a[::-1]); bm.faces.new(b)
    for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = C.obj_from_bm(name, bm, material)
    if bevel: _bevel_finish(o, bevel, 2, 30)
    else: C.smooth(o, 30)
    return o
def _arch_path(yc, a, spring, d, n=24, side=1):
    R = a + d; pts = [(yc - R, 0.0)]
    for i in range(n + 1):
        t = math.pi - math.pi * i / n; pts.append((yc + R * math.cos(t), spring + R * math.sin(t)))
    pts.append((yc + R, 0.0))
    return pts if side == 1 else pts[::-1]
def _arch_ring(yc, a, spring, d_in, d_out, x0, x1, name, material, bevel=0.003):
    return _prism_yz(_arch_path(yc, a, spring, d_out) + _arch_path(yc, a, spring, d_in, side=-1), x0, x1, name, material, bevel)

# ------------------------------------------------------------------------------------------------ carved relief (antique teak)
def _dome(d, r): return np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1))
def _rosette(X, Z, cx, cz, R, n=8, rot=0.0):
    """carved lotus rosette 0..1: domed petals with a midrib, a grooved ring and a raised boss"""
    dx, dz = X - cx, Z - cz; r = np.hypot(dx, dz); th = np.arctan2(dz, dx) + rot
    c = np.abs(np.cos(n * th / 2)); s = np.abs(np.sin(n * th / 2))
    pr = R * (0.42 + 0.58 * c ** 0.55)
    petal = _dome(r, pr) ** 0.7 * (0.55 + 0.45 * c)
    rib = np.exp(-(r * s * 2.0 / n / max(R * 0.05, 0.0025)) ** 2) * (r > 0.34 * R) * (r < 0.9 * pr)
    petal = petal * (1 - 0.35 * np.exp(-(r * s * 2.0 / n / max(R * 0.11, 0.004)) ** 2) * (r > 0.34 * R)) + 0.12 * rib
    ring = np.exp(-((r - 0.31 * R) / max(R * 0.035, 0.0015)) ** 2)
    boss = 0.95 * _dome(r, 0.27 * R) ** 0.6
    return np.clip(np.maximum(petal * 0.8 * (1 - 0.6 * ring), boss), 0, 1) * (r < R * 1.02)
def _leaf(X, Z, x0, z0, ang, L, W):
    """teardrop leaf from (x0, z0) pointing along ang, domed with a midrib groove"""
    ca, sa = math.cos(ang), math.sin(ang); u = (X - x0) * ca + (Z - z0) * sa; v = -(X - x0) * sa + (Z - z0) * ca
    t = np.clip(u / L, 0, 1); w = W * np.sin(np.pi * t) ** 0.8 * (1 - 0.35 * t) + 1e-5
    h = _dome(np.abs(v), w) ** 0.8 * ((u > 0) & (u < L)) * (0.45 + 0.55 * np.sin(np.pi * t))
    return np.clip(h * (1 - 0.4 * np.exp(-(v / max(W * 0.12, 0.0012)) ** 2)), 0, 1)
def _beads(X, Z, x0, x1, z, r, pitch):
    xs = np.arange(x0 + pitch / 2, x1, pitch); out = np.zeros_like(X)
    for xc in xs: out = np.maximum(out, _dome(np.hypot(X - xc, Z - z), r))
    return out
def _frieze_relief(w, h, px=0.0032, seed=3):
    """running lotus-and-vine frieze for the headboard gallery -> relief in metres (>= 0)"""
    nx, nz = int(w / px) + 1, int(h / px) + 1; X, Z = np.meshgrid(np.linspace(-w / 2, w / 2, nx), np.linspace(0, h, nz))
    m = np.zeros_like(X); zc = h / 2; P = w / 6.0
    stem = _dome(np.abs(Z - (zc + 0.032 * np.sin(2 * np.pi * X / P))), 0.0065)
    m = np.maximum(m, 0.55 * stem)
    for k in range(-3, 4):
        xr = k * P
        if abs(xr) <= w / 2 - 0.05: m = np.maximum(m, _rosette(X, Z, xr, zc, 0.062, n=10, rot=0.3 * k))
        xl = xr + P / 2
        if abs(xl) <= w / 2 - 0.08:
            for s in (-1, 1):
                m = np.maximum(m, 0.75 * _leaf(X, Z, xl, zc, math.pi / 2 * s + 0.55 * s * (-1) ** k, 0.065, 0.019))
                m = np.maximum(m, 0.6 * _leaf(X, Z, xl, zc, math.pi / 2 * s - 0.95 * s * (-1) ** k, 0.05, 0.015))
            m = np.maximum(m, 0.7 * _dome(np.hypot(X - xl, Z - zc), 0.012))
    m = np.maximum(m, 0.6 * _beads(X, Z, -w / 2, w / 2, 0.012, 0.0075, 0.019))
    m = np.maximum(m, 0.6 * _beads(X, Z, -w / 2, w / 2, h - 0.012, 0.0075, 0.019))
    rs = np.random.RandomState(seed); noise = _blur(rs.rand(nz, nx), 6) - 0.5
    return 0.0035 + 0.0085 * np.clip(m + 0.12 * noise * m, 0, 1), X, Z
def _door_relief(w=0.72, h=1.62, px=0.0034, seed=7):
    """antique Chettinad / Rajasthani carved teak door panel: frame (stiles + rails) with bead mouldings and three carved panels"""
    nx, nz = int(w / px) + 1, int(h / px) + 1; X, Z = np.meshgrid(np.linspace(-w / 2, w / 2, nx), np.linspace(0, h, nz))
    F, P = 0.024, 0.008                        # frame face / panel field (relief above the 2 cm back board)
    st = 0.085; rails = [(0.0, 0.13), (0.41, 0.49), (0.91, 0.99), (1.52, h)]
    panels = [(rails[i][1], rails[i + 1][0]) for i in range(3)]; px0, px1 = -w / 2 + st, w / 2 - st
    R = np.full_like(X, F)
    for k, (za, zb) in enumerate(panels):
        dx = np.minimum(X - px0, px1 - X); dz = np.minimum(Z - za, zb - Z)
        if k == 2:                                                   # top panel: cusped (multifoil) arch head, spandrels stay proud
            zs = za + (zb - za) * 0.52; a = (px1 - px0) / 2
            r = np.hypot(X, Z - zs); th = np.arctan2(Z - zs, X)
            cusp = a * (0.93 + 0.07 * np.abs(np.cos(5 * th)))
            inside = np.where(Z > zs, cusp - r, 9.0)
            dz = np.minimum(dz, inside)
        d = np.minimum(dx, dz)                                         # distance inside the panel
        field = (d > 0)
        mould = F - (F - P) * _ss(0.0, 0.016, d)                        # cove down to the field
        mould += 0.0035 * _dome(np.abs(d - 0.006), 0.0035)              # bead just inside the frame
        R = np.where(field, mould, R)
        Wp, Hp = px1 - px0, zb - za; cx, cz = 0.0, (za + zb) / 2; carve = np.zeros_like(X)
        if k == 1:                                                     # middle: big rosette, quarter rosettes in the corners, inset fillet
            carve = np.maximum(carve, _rosette(X, Z, cx, cz, min(Wp, Hp) * 0.36, n=12))
            for sx in (-1, 1):
                for sz in (-1, 1): carve = np.maximum(carve, 0.85 * _rosette(X, Z, sx * Wp / 2 - sx * 0.012, cz + sz * (Hp / 2 - 0.012), 0.085, n=8))
            fil = np.minimum(np.abs(X) - (Wp / 2 - 0.05), np.abs(Z - cz) - (Hp / 2 - 0.05)); carve = np.maximum(carve, 0.5 * _dome(np.abs(np.maximum(np.abs(X) - (Wp / 2 - 0.045), np.abs(Z - cz) - (Hp / 2 - 0.045))), 0.004))
        elif k == 0:                                                   # bottom: raised lozenge with a rosette
            lz = np.abs(X) / (Wp / 2 - 0.03) + np.abs(Z - cz) / (Hp / 2 - 0.03)
            carve = np.maximum(carve, 0.45 * _ss(1.0, 0.93, lz)); carve = np.maximum(carve, _rosette(X, Z, cx, cz, 0.075, n=8))
            for sx in (-1, 1): carve = np.maximum(carve, 0.7 * _leaf(X, Z, sx * 0.08, cz, 0 if sx > 0 else math.pi, 0.12, 0.03))
        else:                                                          # top: tree-of-life — stem, paired leaves, lotus and bud in the arch
            zs = za + Hp * 0.52; stem = _dome(np.abs(X - 0.006 * np.sin((Z - za) * 40)), 0.007) * (Z > za + 0.04) * (Z < zs + 0.06)
            carve = np.maximum(carve, 0.6 * stem)
            for i, zz in enumerate(np.linspace(za + 0.08, zs - 0.02, 4)):
                for s in (-1, 1): carve = np.maximum(carve, 0.8 * _leaf(X, Z, 0.0, zz, math.pi / 2 - s * (1.0 - 0.1 * i), 0.13 - 0.012 * i, 0.034 - 0.003 * i))
            carve = np.maximum(carve, _rosette(X, Z, 0.0, zs + 0.09, 0.12, n=14))
            carve = np.maximum(carve, 0.8 * _dome(np.hypot(X, Z - (za + 0.04)) , 0.03))
        R = np.where(field, np.maximum(R, P + 0.010 * carve * _ss(0.012, 0.026, d)), R)
    # spandrel rosettes of the top panel + nail-head studs at the frame joints are separate brass pieces (see _antique_door)
    rs = np.random.RandomState(seed); n1 = _blur(rs.rand(nz, nx), 10) - 0.5; n2 = _blur(rs.rand(nz, nx), 2) - 0.5
    R = R + 0.0012 * n1 + 0.0003 * n2                                  # hand-worked unevenness
    edge = np.minimum(np.minimum(X + w / 2, w / 2 - X), np.minimum(Z, h - Z)); R = R - 0.004 * _ss(0.012, 0.0, edge)   # worn outer arris
    return np.clip(R, 0.0, None), X, Z
def _relief_mesh(name, R, w, h, base_t, material):
    """slab with a carved front: x -w/2..w/2, z 0..h, back on y = 0, front (towards -Y) at y = -(base_t + R). Vertex colour 'ao' darkens the
    recesses and lightens the worn high points."""
    nz, nx = R.shape; X, Z = np.meshgrid(np.linspace(-w / 2, w / 2, nx), np.linspace(0, h, nz))
    front = np.stack([X, -(base_t + R), Z], -1).reshape(-1, 3); idx = np.arange(nz * nx).reshape(nz, nx)
    border = np.concatenate([idx[0, :], idx[1:, -1], idx[-1, -2::-1], idx[-2:0:-1, 0]]); nb = len(border)
    back = front[border].copy(); back[:, 1] = 0.0; V = np.concatenate([front, back]); off = nz * nx
    a = idx[:-1, :-1].ravel(); b = idx[:-1, 1:].ravel(); c = idx[1:, 1:].ravel(); d = idx[1:, :-1].ravel()
    F = np.stack([a, b, c, d], 1).tolist()                              # front faces (normal -Y)
    F += [[int(border[k2]), int(border[k]), off + k, off + k2] for k, k2 in ((k, (k + 1) % nb) for k in range(nb))]
    F.append([off + k for k in range(nb)][::-1])
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    cav = np.clip((_blur(R, 5) - R) / 0.0025, 0, 1); hi = np.clip((R - _blur(R, 7)) / 0.002, 0, 1)
    tone = (1.0 - 0.6 * cav) * (1.0 + 0.35 * hi); tone = np.concatenate([tone.ravel(), np.full(nb, 0.85)])
    cols = np.ones((len(tone), 4)); cols[:, :3] = np.clip(tone, 0, 2)[:, None]
    ca = me.color_attributes.new('ao', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', cols.ravel())
    me.materials.append(material); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def _ao_mat(base, name):
    """copy of a PBR material whose base colour is multiplied by the 'ao' colour attribute"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = base.copy(); m.name = name; nt = m.node_tree; p = C.P(m); lk = p.inputs['Base Color'].links
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'ao'; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
    if lk: nt.links.new(lk[0].from_socket, mx.inputs[6])
    else: mx.inputs[6].default_value = p.inputs['Base Color'].default_value
    nt.links.new(at.outputs['Color'], mx.inputs[7]); nt.links.new(mx.outputs[2], p.inputs['Base Color']); return m

# ------------------------------------------------------------------------------------------------ materials
def _materials():
    M = {}
    M['sand'] = C.pbr('Master limewash sand', 'white_stucco', tile=2.2, tint=_tint_for(SAND, (215, 211, 207)), normal_strength=0.25, rough_add=0.15)
    M['terra'] = C.pbr('Master limewash terracotta', 'white_stucco', tile=2.2, tint=_tint_for('#a8664a', (215, 211, 207)), normal_strength=0.6, rough_add=0.15)
    M['teak'] = C.pbr('Master teak', 'teak_veneer', tile=1.0, tint=_tint_for('#6a4126', (175, 129, 86)), rough_add=0.22, rough_mul=0.9)
    M['teak_dark'] = C.pbr('Master teak dark', 'teak_veneer', tile=1.0, tint=_tint_for('#46291a', (175, 129, 86)), rough_add=0.2, rough_mul=0.9)
    M['teak_old'] = _ao_mat(C.pbr('Master antique teak base', 'teak_veneer', tile=0.8, tint=_tint_for('#4f3020', (175, 129, 86)), rough_add=0.3, rough_mul=0.9), 'Master antique teak carved')
    M['beam'] = C.pbr('Master reclaimed beam', 'wood_planks', tile=1.6, tint=_tint_for('#6f4a2e', (120, 88, 56)), normal_strength=1.2)
    M['brass'] = C.mat('Master aged brass', '#b08a4a', 0.34, 1.0)
    M['mirror'] = C.mat('Master mirror', '#e9e6df', 0.03, 1.0)
    M['led'] = C.mat('Master LED strip', '#fff1dc', 0.4, 0.0, Emission_Color='#ffc68a', Emission_Strength=4.0)
    M['shadow'] = C.mat('Master shadow gap', '#1d1813', 0.8)
    M['black'] = C.mat('Master matte black metal', '#151312', 0.45, 0.6)
    from lamps import cane_mat
    M['cane'] = cane_mat()
    return M
def _cloth(color, fabric='linen'):
    try:
        import soft; return soft._plain_cloth(color, fabric)
    except Exception:
        return C.add_bump(C.mat('Master cloth ' + color, color, 0.85, Sheen_Weight=0.4), 400, 0.2)
def _chik_mat():
    """split-cane chik blind: fine horizontal slats with gaps (light passes), cotton warp threads every 6 cm"""
    m = bpy.data.materials.get('Master chik cane')
    if m: return m
    m = bpy.data.materials.new('Master chik cane'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N('ShaderNodeOutputMaterial'); pb = N('ShaderNodeBsdfPrincipled'); pb.inputs['Roughness'].default_value = 0.55
    tc = N('ShaderNodeTexCoord'); sl = N('ShaderNodeTexWave'); sl.wave_type = 'BANDS'; sl.bands_direction = 'Z'; sl.inputs['Scale'].default_value = 60.0
    sl.inputs['Distortion'].default_value = 0.6; sl.inputs['Detail'].default_value = 1.0; L(tc.outputs['Object'], sl.inputs['Vector'])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; L(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = N('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (*_lin('#a77a43'), 1); ramp.color_ramp.elements[1].color = (*_lin('#d6b27a'), 1)
    L(nz.outputs['Fac'], ramp.inputs['Fac']); L(ramp.outputs['Color'], pb.inputs['Base Color'])
    wp = N('ShaderNodeTexWave'); wp.wave_type = 'BANDS'; wp.bands_direction = 'X'; wp.inputs['Scale'].default_value = 5.2; L(tc.outputs['Object'], wp.inputs['Vector'])
    thr = N('ShaderNodeMath'); thr.operation = 'GREATER_THAN'; thr.inputs[1].default_value = 0.985; L(wp.outputs['Fac'], thr.inputs[0])
    gap = N('ShaderNodeMath'); gap.operation = 'LESS_THAN'; gap.inputs[1].default_value = 0.22; L(sl.outputs['Fac'], gap.inputs[0])
    sub = N('ShaderNodeMath'); sub.operation = 'SUBTRACT'; sub.use_clamp = True; L(gap.outputs[0], sub.inputs[0]); L(thr.outputs[0], sub.inputs[1])
    th = N('ShaderNodeBsdfPrincipled'); th.inputs['Base Color'].default_value = (*_lin('#8a3b22'), 1); th.inputs['Roughness'].default_value = 0.9
    mt = N('ShaderNodeMixShader'); L(thr.outputs[0], mt.inputs[0]); L(pb.outputs[0], mt.inputs[1]); L(th.outputs[0], mt.inputs[2])
    tr = N('ShaderNodeBsdfTransparent'); mx = N('ShaderNodeMixShader'); L(sub.outputs[0], mx.inputs[0]); L(mt.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2])
    bump = N('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.5; bump.inputs['Distance'].default_value = 0.001; L(sl.outputs['Fac'], bump.inputs['Height']); L(bump.outputs['Normal'], pb.inputs['Normal'])
    L(mx.outputs[0], out.inputs[0]); return m

# ------------------------------------------------------------------------------------------------ 1. clear the old room
def _clear(log):
    bpy.context.view_layer.update(); gone = 0; boxes = []
    for n in REMOVE:
        r = bpy.data.objects.get(f'{ROOM} – {n}')
        if not r: log('master: missing', n); continue
        fam = C.family(r); ms = [o for o in fam if o.type == 'MESH']
        if ms: lo, hi = C.bounds(ms); boxes.append((lo, hi))
        for o in fam: bpy.data.objects.remove(o); gone += 1
    nl = 0
    for l in [o for o in bpy.data.objects if o.type == 'LIGHT' and o.name.startswith('Lamp ')]:
        p = l.matrix_world.translation
        if any(lo.x - 0.12 <= p.x <= hi.x + 0.12 and lo.y - 0.12 <= p.y <= hi.y + 0.12 and lo.z - 0.2 <= p.z <= hi.z + 0.2 for lo, hi in boxes):
            bpy.data.objects.remove(l); nl += 1
    log(f'master: removed {gone} objects, {nl} lamp lights')

# ------------------------------------------------------------------------------------------------ 2. walls: warm sand limewash
def _repaint(M, log):
    w = bpy.data.objects.get('Walls')
    if not w: log('master: no Walls object'); return
    me = w.data; mats = [m.name if m else '' for m in me.materials]
    if M['sand'].name not in mats: me.materials.append(M['sand'])
    k = [m.name if m else '' for m in me.materials].index(M['sand'].name); mw = w.matrix_world; n = 0; was = {}
    for f in me.polygons:
        c = mw @ f.center; nz = (mw.to_3x3() @ f.normal).normalized()
        if not (X0 - 0.005 <= c.x <= X1 + 0.005 and Y0 - 0.005 <= c.y <= Y1 + 0.005 and 0.0 < c.z < H): continue
        if abs(nz.z) > 0.5: continue
        nm = mats[f.material_index] if f.material_index < len(mats) else ''
        if nm.startswith('Wallpaper') and c.y < Y1 - 0.004 and c.y > YN - 0.004:
            was[nm] = was.get(nm, 0) + 1; f.material_index = k; n += 1; continue
        inward = (abs(c.x - X0) < 0.01 and nz.x > 0.5) or (abs(c.x - X1) < 0.01 and nz.x < -0.5) or (abs(c.y - Y0) < 0.01 and nz.y > 0.5) or (abs(c.y - Y1) < 0.01 and nz.y < -0.5)
        if not inward: continue
        was[nm or '?'] = was.get(nm or '?', 0) + 1
        f.material_index = k; n += 1
    log('master: walls repainted sand', n, 'faces, were', was)

# ------------------------------------------------------------------------------------------------ 3. architecture
def _architecture(M, col, log):
    out = []
    # east partition (limewashed plaster) north wall -> return wall
    out.append(C.box(f'{WI} – partition east', (PX1 - PX0, Y1 - JY1 + 0.002, H), ((PX0 + PX1) / 2, (JY1 + Y1 + 0.002) / 2, H / 2), M['sand'], bevel=0.003))
    out.append(C.box(f'{WI} – return wall', (PX1 - AX1 + 0.002, JY1 - JY0, H), ((AX1 + PX1) / 2 - 0.001, (JY0 + JY1) / 2, H / 2), M['sand'], bevel=0.003))
    a = AW / 2; yA0, yA1 = AYC - a, AYC + a
    out.append(C.box(f'{WI} – arch pier north', (AX1 - AX0, JY1 - yA1, H), ((AX0 + AX1) / 2, (yA1 + JY1) / 2, H / 2), M['sand'], bevel=0.003))
    out.append(C.box(f'{WI} – arch pier south', (AX1 - AX0, yA0 - Y0 + 0.001, H), ((AX0 + AX1) / 2, (Y0 + yA0) / 2 - 0.0005, H / 2), M['sand'], bevel=0.003))
    arc = [(AYC + a * math.cos(math.pi - math.pi * i / 24), ASPR + a * math.sin(math.pi - math.pi * i / 24)) for i in range(25)]
    out.append(_prism_yz([(yA0, H)] + arc + [(yA1, H)], AX0, AX1, f'{WI} – arch spandrel', M['sand'], bevel=0.003))
    out.append(_arch_ring(AYC, a, ASPR, -0.022, 0.0, AX0 - 0.012, AX1 + 0.012, f'{WI} – arch lining', M['teak'], 0.003))
    for xa, xb, s in ((AX1, AX1 + 0.022, 'east'), (AX0 - 0.022, AX0, 'west')):
        out.append(_arch_ring(AYC, a, ASPR, -0.022, 0.085, xa, xb, f'{WI} – arch architrave {s}', M['teak'], 0.005))
    # terracotta limewash arch niche behind the bed: frames bed, both nightstands and both lamps (6 cm margin), crown 0.3 m under the ceiling
    pa = BED_W / 2 + NSG + NSW + 0.06; ps = 2.60 - pa
    out.append(_prism_xz_panel(f'{ROOM} – terracotta arch panel', BX, pa, ps, YN + 0.0005, YN - 0.009, M['terra']))
    # two reclaimed timber beams on the bed axis (BX +- 1.0)
    for i, xb in enumerate((BX - 1.0, BX + 1.0)):
        b = C.box(f'{ROOM} – ceiling beam {i + 1}', (0.15, YN - Y0 - 0.004, 0.19), (xb, (Y0 + YN) / 2, H - 0.095 - 0.0005), M['beam'], bevel=0.012, segments=3)
        _irregular(b, 0.004, seed=i); out.append(b)
    out.append(_skirting(M, log))
    for o in out: _link(o, col)
    log('master: architecture', len(out), 'pieces, niche half-width', round(pa, 3))
    return out
def _prism_xz_panel(name, xc, a, spring, y_back, y_front, material, n=40):
    """round-headed flat panel in the x-z plane (wall at +y), thickness y_back..y_front"""
    arc = [(xc + a * math.cos(math.pi * i / n), spring + a * math.sin(math.pi * i / n)) for i in range(n + 1)]
    poly = [(xc + a, 0.0)] + arc + [(xc - a, 0.0)]
    bm = bmesh.new(); f = [bm.verts.new((x, y_front, z)) for x, z in poly]; b = [bm.verts.new((x, y_back, z)) for x, z in poly]; k = len(poly)
    bm.faces.new(f); bm.faces.new(b[::-1])
    for i in range(k): bm.faces.new((f[i], b[i], b[(i + 1) % k], f[(i + 1) % k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); o = C.obj_from_bm(name, bm, material); return _bevel_finish(o, 0.004, 2, 30)
def _irregular(o, amp, seed=0):
    co = np.zeros(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    co[:, 0] += amp * np.sin(co[:, 1] * 3.1 + seed) * 0.5 + amp * 0.3 * np.sin(co[:, 1] * 11.0 + 2 * seed)
    co[:, 2] += amp * 0.4 * np.sin(co[:, 1] * 5.3 + 1.7 * seed)
    o.data.vertices.foreach_set('co', co.ravel()); o.data.update()
def _skirting(M, log):
    """90 mm teak skirting (12 mm, rounded top arris) on every free wall run of the bedroom and the walk-in"""
    T, Hs = 0.012, 0.09; a = AW / 2; yA0, yA1 = AYC - a, AYC + a
    runs = [  # (axis, fixed coord of the wall face, direction into the room, from, to)
        ('x', YN, -1, PX1, 0.08), ('x', -5.463, -1, 0.977, XE), ('y', XE, -1, -5.463, -6.9625), ('y', XE, -1, -8.9625, YS),
        ('x', YS, 1, AX1 + 0.022, XE), ('y', PX1, 1, YN, JY0), ('x', JY0, -1, AX1 + 0.022, PX1), ('y', AX1, 1, yA0 - 0.085, YS),
        ('y', X0, 1, YN, -5.656), ('y', X0, 1, -6.368, -6.489), ('y', X0, 1, -7.765, YS), ('x', YN, -1, X0, HX0), ('x', YS, 1, X0, AX0 - 0.022),
        ('y', AX0, -1, yA0 - 0.085, YS)]
    # keep clear of floor-standing pieces that stay against the walls (plant pots)
    bpy.context.view_layer.update(); avoid = []
    for o in bpy.data.objects:
        if o.parent is None and o.name.startswith(ROOM + ' – Plant'):
            ms = [q for q in C.family(o) if q.type == 'MESH']
            if ms: lo, hi = C.bounds(ms); avoid.append((lo.x - 0.01, lo.y - 0.01, hi.x + 0.01, hi.y + 0.01))
    mb = MB(); n = 0
    for ax, c, s, u0, u1 in runs:
        u0, u1 = min(u0, u1), max(u0, u1); segs = [(u0, u1)]
        for bx0, by0, bx1, by1 in avoid:
            lo_, hi_ = (bx0, bx1) if ax == 'x' else (by0, by1); cc0, cc1 = (by0, by1) if ax == 'x' else (bx0, bx1)
            if not (cc0 - T <= c <= cc1 + T): continue
            segs = [p for q0, q1 in segs for p in ((q0, min(q1, lo_)), (max(q0, hi_), q1)) if p[1] - p[0] > 0.03]
        for q0, q1 in segs:
            if q1 - q0 < 0.03: continue
            L = q1 - q0; m = (q0 + q1) / 2; cc = c + s * T / 2
            bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(L, T, Hs) if ax == 'x' else (T, L, Hs), verts=bm.verts)
            top = [e for e in bm.edges if all(v.co.z > 0 for v in e.verts) and all((v.co.y if ax == 'x' else v.co.x) * s > 0 for v in e.verts)]
            bmesh.ops.bevel(bm, geom=top, offset=0.005, segments=3, profile=0.5, affect='EDGES', clamp_overlap=True)
            mb.add_bm(bm, 0, Matrix.Translation((m, cc, Hs / 2) if ax == 'x' else (cc, m, Hs / 2))); n += 1
    o = mb.build(f'{ROOM} – teak skirting', [M['teak']], 30); log('master: skirting runs', n); return o

# ------------------------------------------------------------------------------------------------ 4a. antique carved door panel (partition)
def _antique_door(M, col):
    """antique carved teak door panel (0.72 x 1.62) hung on the bedroom face of the partition, with brass nail-head studs and a ring pull"""
    w, h, bt = 0.72, 1.62, 0.02
    R, _, _ = _door_relief(w, h); o = _relief_mesh(f'{ROOM} – antique carved door panel', R, w, h, bt, M['teak_old'])
    st = 0.085; rails = [(0.0, 0.13), (0.41, 0.49), (0.91, 0.99), (1.52, h)]; mb = MB()
    for za, zb in rails:
        for sx in (-1, 1):
            zc = (za + zb) / 2; mb.sphere(0.011, (sx * (w / 2 - st / 2), -(bt + 0.024) + 0.003, zc), 0, seg=12, scale=(1, 0.6, 1))
    for sx in (-1, 1):                                                     # spandrel bosses of the arched top panel
        mb.sphere(0.016, (sx * 0.2, -(bt + 0.024) + 0.004, 1.47), 0, seg=14, scale=(1, 0.55, 1))
    mb.cyl(0.02, 0.012, (0, -(bt + 0.024) - 0.004, 0.95), 0, axis='Y', seg=20); mb.torus(0.045, 0.0055, (0, -(bt + 0.024) - 0.012, 0.905), 0)
    br = mb.build(f'{ROOM} – antique door brass', [M['brass']], 40); br.parent = o
    o.rotation_euler = (0, 0, math.radians(90)); o.location = (PX1 + 0.0015, -6.72, 0.44)
    _link(o, col); return o

# ------------------------------------------------------------------------------------------------ 4b. bed: carved frieze, finials, draped duvet, kantha razai
def _bed_upgrade(b, M, log):
    bpy.context.view_layer.update(); fam = {o.name[len(b.name) + 1:]: o for o in C.family(b) if o is not b}
    hw, hl, PS = BED_W / 2, BED_L / 2, 0.07; px = hw - PS / 2; pyh, pyf = hl - PS / 2, -hl + PS / 2; hs = (BED_W - 2 * PS) / 2
    wz = fam.get('wood Z')
    if wz:
        # 1. remove the turned-spindle gallery (headboard), 2. thicken the four posts by 18 %
        bm = bmesh.new(); bm.from_mesh(wz.data)
        kill = [v for v in bm.verts if abs(v.co.x) < hs - 0.004 and 0.90 < v.co.z < 1.135 and abs(v.co.y - pyh) < 0.03]
        bmesh.ops.delete(bm, geom=kill, context='VERTS')
        tops = {}
        for v in bm.verts:
            for sx in (-1, 1):
                for py in (pyh, pyf):
                    d = Vector((v.co.x - sx * px, v.co.y - py, 0))
                    if d.length < 0.06:
                        v.co.x = sx * px + d.x * 1.18; v.co.y = py + d.y * 1.18; tops[(sx, py)] = max(tops.get((sx, py), 0), v.co.z)
        bm.to_mesh(wz.data); bm.free(); wz.data.update()
        # aged-brass finials on the four posts
        mb = MB()
        for (sx, py), zt in tops.items():
            big = py > 0; r = 0.024 if big else 0.02
            mb.cyl(r * 0.75, 0.012, (sx * px, py, zt + 0.004), 0, seg=20); mb.sphere(r, (sx * px, py, zt + 0.01 + r * 0.9), 0, seg=18)
            mb.cyl(0.006, 0.05 if big else 0.035, (sx * px, py, zt + 0.01 + r * 1.8 + (0.02 if big else 0.014)), 0, seg=10, rtop=0.0)
        fo = mb.build(f'{b.name} brass finials', [M['brass']], 40); fo.parent = b
    # carved lotus-and-vine frieze in place of the spindles (solid teak, ~9 mm relief), facing the bed
    R, _, _ = _frieze_relief(2 * hs + 0.004, 0.215)
    fr = _relief_mesh(f'{b.name} carved frieze', R, 2 * hs + 0.004, 0.215, 0.014, M['teak_old']); fr.parent = b; fr.location = (0, pyh + 0.012, 0.912)
    # bedding: drop the stock duvet + runner, drape a new duvet (cloth sim) and lay a folded kantha razai across the foot
    cover = fam.get('duvet'); runner = fam.get('runner'); mats = list(cover.data.materials) if cover else [_cloth('#ebdfcb')]
    for o in (cover, runner):
        if o: bpy.data.objects.remove(o)
    try:
        _drape_bedding(b, mats, fam, log)
    except Exception as e:
        import traceback; traceback.print_exc(); log('master: bedding sim failed', repr(e)[:200])

def _grid(nx, ny, x0, x1, y0, y1, z):
    xs = np.linspace(x0, x1, nx); ys = np.linspace(y0, y1, ny); Xg, Yg = np.meshgrid(xs, ys)
    V = np.stack([Xg, Yg, np.full_like(Xg, z)], -1).reshape(-1, 3); idx = np.arange(nx * ny).reshape(ny, nx)
    F = np.stack([idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()], 1)
    return V, F, idx
def _mesh_obj(name, V, F, mats, parent=None, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F.tolist()); me.update()
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if uv is not None: _set_uv(me, uv)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if parent: o.parent = parent
    return o
def _set_uv(me, uv):
    ul = me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap'); vi = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', vi); ul.data.foreach_set('uv', np.asarray(uv)[vi].ravel())
def _vnormals(me):
    n = np.zeros(len(me.vertices) * 3)
    try: me.vertex_normals.foreach_get('vector', n)
    except Exception: me.vertices.foreach_get('normal', n)
    return n.reshape(-1, 3)
def _drape_bedding(b, mats, fam, log):
    sc = bpy.context.scene; f_old = sc.frame_current; hl = BED_L / 2
    mt = fam.get('mattress'); lo, hi = C.bounds([mt]) if mt else (None, None)
    mx = (hi.x - lo.x) / 2 if mt else 0.965; ml0, ml1, mtop = (lo.y - b.location.y, hi.y - b.location.y, hi.z + 0.008) if mt else (-1.006, 1.02, 0.554)
    # collider: mattress block + frame rails + footboard (bed-local)
    cv = []; cf = []
    def cbox(x0, x1, y0, y1, z0, z1):
        o = len(cv); cv.extend([(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)])
        cf.extend([(o, o + 2, o + 3, o + 1), (o + 4, o + 5, o + 7, o + 6), (o, o + 1, o + 5, o + 4), (o + 2, o + 6, o + 7, o + 3), (o, o + 4, o + 6, o + 2), (o + 1, o + 3, o + 7, o + 5)])
    cbox(-mx, mx, ml0, ml1, 0.0, mtop); cbox(-BED_W / 2, BED_W / 2, -hl + 0.07, hl - 0.07, 0.0, 0.392); cbox(-BED_W / 2, BED_W / 2, -hl, -hl + 0.075, 0.0, 0.70)
    col_o = _mesh_obj('tmp bed collider', np.array(cv), np.array(cf), [], b); col_o.modifiers.new('col', 'COLLISION')
    col_o.collision.thickness_outer = 0.006; col_o.collision.cloth_friction = 8.0; col_o.collision.damping = 0.6
    # the duvet: 2.36 x 1.32 m (sim res 3 cm) falling from 6 cm above the mattress; top edge 0.79 m in front of the headboard
    yfoot, ytop = ml0 + 0.012, 0.30; nx, ny = 80, 45
    V, F, idx = _grid(nx, ny, -1.18, 1.18, yfoot, ytop, mtop + 0.055); rs = np.random.RandomState(11)
    V[:, 2] += 0.012 * (np.sin(V[:, 0] * 7.1 + 1.3) * np.sin(V[:, 1] * 5.3) + 0.5 * np.sin(V[:, 0] * 13 + V[:, 1] * 9))
    du = _mesh_obj(f'{b.name} duvet', V, F, mats[:1], b)
    cm = du.modifiers.new('cloth', 'CLOTH'); s = cm.settings; s.quality = 6; s.mass = 0.45; s.air_damping = 2.0
    s.tension_stiffness = s.compression_stiffness = 22; s.shear_stiffness = 8; s.bending_stiffness = 0.9; s.shrink_min = 0.015
    cm.collision_settings.distance_min = 0.006; cm.collision_settings.use_self_collision = False; cm.point_cache.frame_start = 1; cm.point_cache.frame_end = 60
    for f in range(1, 46): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(du.evaluated_get(dg)); old = du.data
    du.modifiers.clear(); du.data = me; bpy.data.meshes.remove(old); sc.frame_set(f_old); bpy.data.objects.remove(col_o)
    for m in mats: me.materials.append(m) if m.name not in [q.name for q in me.materials] else None
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); nrm = _vnormals(me)
    uvm = V[:, :2] - V[:, :2].min(0); _set_uv(me, uvm)                      # UVs in metres of cloth (the cover print / weave follows the folds)
    # creases: soft diagonal ridges on top, vertical folds where it hangs over the sides
    hang = np.clip((mtop + 0.02 - co[:, 2]) / 0.12, 0, 1)
    rid = sum(a * np.sin((co[:, 0] * math.cos(t) + co[:, 1] * math.sin(t)) * k + p) for a, t, k, p in ((0.006, 0.5, 21, 0.3), (0.0045, 2.2, 29, 1.7), (0.003, 1.2, 47, 2.9), (0.009, 1.9, 7, 0.4)))
    env = 0.6 + 0.4 * np.sin(co[:, 0] * 3.3 + 0.7) * np.sin(co[:, 1] * 2.9 + 1.1)
    fold = 0.010 * np.sin(co[:, 1] * 23 + 2.0 * np.sin(co[:, 1] * 4)) * hang
    co += nrm * ((rid * env) * (1 - hang) + fold)[:, None]; me.vertices.foreach_set('co', co.ravel()); me.update()
    sol = du.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = 0.034; sol.offset = 1.0; sol.use_even_offset = True
    ss = du.modifiers.new('soft', 'SUBSURF'); ss.levels = 1; ss.render_levels = 2
    nrm = _vnormals(me)
    if nrm[:, 2].mean() < 0: sol.offset = -1.0
    # turned-down top band (reverse side): the last 0.26 m of the duvet doubled back over itself
    up = np.sign(nrm[:, 2].mean()) or 1
    gx0 = np.linspace(-1.18, 1.18, nx); gy0 = np.linspace(yfoot, ytop, ny)
    rows = [j for j in range(ny) if gy0[j] >= ytop - 0.26]
    sub = idx[rows[0]:, :]; Vb = co[sub.ravel()] + nrm[sub.ravel()] * up * 0.038; Vb[:, 2] += 0.002
    k = np.arange(sub.size).reshape(sub.shape); Fb = np.stack([k[:-1, :-1].ravel(), k[:-1, 1:].ravel(), k[1:, 1:].ravel(), k[1:, :-1].ravel()], 1)
    band = _mesh_obj(f'{b.name} duvet fold', Vb, Fb, mats[1:2] or mats[:1], b, uv=uvm[sub.ravel()])
    s2 = band.modifiers.new('thick', 'SOLIDIFY'); s2.thickness = 0.022; s2.offset = 1.0 * up; s2.use_even_offset = True; s3 = band.modifiers.new('soft', 'SUBSURF'); s3.levels = 1; s3.render_levels = 2
    # kantha razai folded across the foot: lies on the duvet, hangs 5 cm shorter at the sides
    import soft
    kr = soft.make_rug('tmp kantha', 0.56, 2.24, pattern='kantha', colors=['#d8c3a0', '#a9522e', OLIVE, '#b98a52', '#6b3a22', IVORY], thickness=0.006, fringe=0)
    kmat = next(m for o in C.family(kr) if o.type == 'MESH' for m in o.data.materials); [bpy.data.objects.remove(o) for o in reversed(C.family(kr))]
    cols = [i for i in range(nx) if abs(gx0[i]) <= 1.12]; rr = [j for j in range(ny) if yfoot + 0.03 <= gy0[j] <= yfoot + 0.58]
    sub = idx[rr[0]:rr[-1] + 1, cols[0]:cols[-1] + 1]; Vk = co[sub.ravel()] + nrm[sub.ravel()] * up * 0.038
    Vk[:, 2] += 0.003 * np.sin(Vk[:, 0] * 17 + 0.4) * (Vk[:, 2] > mtop)
    gx = np.linspace(0, 1, sub.shape[1]); gy = np.linspace(0, 1, sub.shape[0]); UVx, UVy = np.meshgrid(gx, gy); uv = np.stack([UVy.ravel(), UVx.ravel()], 1)
    k = np.arange(sub.size).reshape(sub.shape); Fk = np.stack([k[:-1, :-1].ravel(), k[:-1, 1:].ravel(), k[1:, 1:].ravel(), k[1:, :-1].ravel()], 1)
    kz = _mesh_obj(f'{b.name} kantha razai', Vk, Fk, [kmat], b, uv=uv)
    s4 = kz.modifiers.new('thick', 'SOLIDIFY'); s4.thickness = 0.016; s4.offset = 1.0 * up; s4.use_even_offset = True; s5 = kz.modifiers.new('soft', 'SUBSURF'); s5.levels = 1; s5.render_levels = 2
    log('master: duvet draped, %d verts, z %.3f..%.3f' % (len(me.vertices), co[:, 2].min(), co[:, 2].max()))

# ------------------------------------------------------------------------------------------------ 4c. bedroom furniture
def _bedroom(M, col, log):
    import bed, casegoods, lamps, soft, decor
    out = []; lights = []
    b = bed.make_bed(f'{ROOM} – King bed (antique teak)', width=BED_W, length=BED_L, style='teak', cover_color='#ebdfcb', runner_color='#5f6b3e',
                     accent_color='#a9522e', wood='#43271a', pillows=4)
    b.location = (BX, YN - 0.012 - BED_L / 2, 0.0); out.append(b)
    _bed_upgrade(b, M, log)
    for side, sx in (('W', -1), ('E', 1)):
        x = BX + sx * (BED_W / 2 + NSG + NSW / 2); y = YN - 0.012 - NSD / 2
        ns = casegoods.make_nightstand(f'{ROOM} – Nightstand {side}', width=NSW, depth=NSD, height=NSH, style='cane', wood='#6e4528'); ns.location = (x, y, 0); out.append(ns)
        lp = lamps.make_table_lamp(f'{ROOM} – Bedside lamp {side}', height=0.52, base='ceramic', base_color='#a9522e', shade_color='#efe2c8')
        lp.location = (x + sx * 0.02, y + 0.03, NSH); out.append(lp)
        bpy.context.view_layer.update()
        lights.append(_light(f'{ROOM} – Bedside lamp {side} light', 'POINT', lp.matrix_world @ Vector(lp['bulb']), 25.0, size=0.04))
    rug = soft.make_rug(f'{ROOM} – Jaipur rug', 2.62, 2.35, pattern='jaipur', colors=['#d9c2a0', '#a9522e', '#5a6a38', '#efe4d0', BURNT, '#6b3a22'], thickness=0.012, fringe=0.06)
    rug.location = (BX, -7.50, 0.0); out.append(rug)
    out.append(_antique_door(M, col))
    try:
        art = decor.make_art(f'{ROOM} – block print textile', width=0.62, height=0.82, style='textile', frame='teak', seed=6)
        art.rotation_euler = (0, 0, math.radians(-90)); art.location = (XE - 0.001, -6.2, 1.52); out.append(art)
    except Exception as e: log('master: art', repr(e)[:160])
    # small black ceiling spot grazing the carved door panel
    sp = MB(); sp.cyl(0.035, 0.012, (0, 0, -0.006), 0, seg=24); sp.cyl(0.028, 0.09, (0, 0, -0.06), 0, seg=24)
    spo = sp.build(f'{ROOM} – ceiling spot', [M['black']]); spo.location = (-2.62, -6.72, H); out.append(spo)
    l = _light(f'{ROOM} – carving spot', 'SPOT', (-2.62, -6.72, H - 0.11), 18.0, size=0.02, spot=34); _aim(l, (PX1, -6.72, 1.2)); lights.append(l)
    # fan on the bed axis between the beams, its light with it
    fan = bpy.data.objects.get(f'{ROOM} – Ceiling fan'); fx, fy = BX, -7.45
    if fan:
        bpy.context.view_layer.update(); lo, hi = C.bounds([o for o in C.family(fan) if o.type == 'MESH']); fan.location += Vector((fx - (lo.x + hi.x) / 2, fy - (lo.y + hi.y) / 2, 0))
    l = bpy.data.objects.get(f'{ROOM} – Light')
    if l:
        l.location = (fx, fy, H - 0.47); l.data.energy = 20.0
        try: l.data.use_temperature = True; l.data.temperature = WARM; l.data.color = (1, 1, 1)
        except Exception: pass
    out.append(_chik_blinds(M))
    for o in out: _link(o, col)
    for o in lights: _link(o, col)
    return out, lights

def _chik_blinds(M):
    """three split-cane chik blinds in the south window reveal, rolled up to ~1.6 m and tied, terracotta cotton tape borders + valance"""
    xa, xb = -3.525 + 0.01, 0.609 - 0.01; n = 3; gap = 0.012; wb = (xb - xa - (n - 1) * gap) / n; yb = -9.158; ztop = 2.285; zbot = 1.62; mb = MB(); rs = np.random.RandomState(5)
    tape, chik = _cloth('#a9522e', 'cotton'), _chik_mat()
    for i in range(n):
        x0 = xa + i * (wb + gap); xc = x0 + wb / 2; zr = zbot + rs.uniform(-0.015, 0.015)
        mb.box((wb - 0.05, 0.003, ztop - 0.1 - zr), (xc, yb, (ztop - 0.1 + zr) / 2), 1)                       # cane screen
        for sx in (-1, 1): mb.box((0.03, 0.006, ztop - 0.1 - zr + 0.02), (xc + sx * (wb / 2 - 0.015), yb, (ztop - 0.1 + zr) / 2), 0, bevel=0.002)   # side tapes
        mb.box((wb, 0.012, 0.1), (xc, yb + 0.002, ztop - 0.05), 0, bevel=0.003)                                # valance
        mb.cyl(0.032, wb - 0.04, (xc, yb - 0.006, zr), 1, axis='X', seg=20); mb.box((wb - 0.02, 0.008, 0.035), (xc, yb - 0.035, zr - 0.012), 0, bevel=0.003)  # roll + bottom tape
        for sx in (-0.3, 0.3):
            cx = xc + sx * wb; pts = [Vector((cx, yb - 0.003, ztop - 0.1)), Vector((cx, yb - 0.006, zr + 0.05))] + [Vector((cx, yb - 0.006 + 0.036 * math.sin(t), zr + 0.036 * math.cos(t))) for t in np.linspace(0, 2 * math.pi, 14)]
            mb.sweep(pts, 0.0022, 2, seg=6)
    o = mb.build(f'{ROOM} – chik blinds', [tape, chik, _cloth('#efe4d0', 'cotton')], 40); return o

# ------------------------------------------------------------------------------------------------ 5. walk-in wardrobe
def _garment_bm(kind, W, L, T, seed):
    """garment on a hanger in its own frame: width along X, thickness along Y, hangs down from z=0 (shoulder line ~ -0.02).
    shirt / kurta: body with sleeves hanging along both sides (wider silhouette down to the cuffs) and a collar band, dress: fitted bodice + flared skirt."""
    rs = np.random.RandomState(seed); nu, nv = 15, 24; bm = bmesh.new()
    U = np.linspace(-1, 1, nu); V = np.linspace(0, 1, nv) ** 1.1
    ph = rs.rand(6) * 6.28; fa = rs.uniform(0.006, 0.014); cuff = {'shirt': 0.78, 'kurta': 0.5, 'dress': 0.0}[kind]
    def half_w(v):
        if kind == 'dress':
            waist = 0.38; return W / 2 * (0.78 - 0.12 * math.sin(math.pi * min(v, waist) / waist) ** 2 + (0.5 * ((v - waist) / (1 - waist)) ** 1.3 if v > waist else 0))
        body = 0.86 if kind == 'shirt' else 0.9 + 0.12 * v
        s_ = 1.0 / (1.0 + math.exp((v - cuff) / 0.02))
        return W / 2 * (body + (1.0 - body) * s_)
    F = {}; B = {}
    for i, u in enumerate(U):
        for j, v in enumerate(V):
            w = half_w(v) * (1 + 0.03 * math.sin(v * 11 + ph[3]) * v)
            sh = 0.012 + 0.055 * abs(u) ** 1.4
            hem = 0.02 * (1 - u * u) * (1 if kind != 'shirt' else 1.6) + 0.008 * math.sin(u * 5 + ph[4])
            z = -(1 - v) * sh - v * (L + hem * v)
            x = u * w * (0.5 + 0.5 * min(1.0, v / 0.06) ** 0.5)
            sleeve = (1.0 / (1.0 + math.exp((v - cuff) / 0.02))) if cuff else 0.0
            tu = math.sqrt(max(0.0, 1 - u * u)) ** 0.7
            t = T / 2 * tu * (0.65 + 0.35 * min(1.0, v / 0.1) ** 0.6) * (1 + 0.35 * sleeve * abs(u) ** 2)
            # sleeve seam: a soft groove where the sleeve meets the body
            seam = -0.004 * math.exp(-((abs(u) - 0.8) / 0.06) ** 2) * sleeve
            fold = fa * v * (math.sin(u * 6.0 + ph[0]) + 0.6 * math.sin(u * 13.0 + ph[1])) + 0.006 * math.sin(v * 8 + ph[2]) * v
            F[i, j] = bm.verts.new((x, fold + t + seam, z))
            B[i, j] = F[i, j] if i in (0, nu - 1) else bm.verts.new((x, fold - t - seam, z))
    for i in range(nu - 1):
        for j in range(nv - 1):
            bm.faces.new((F[i, j], F[i, j + 1], F[i + 1, j + 1], F[i + 1, j]))
            bm.faces.new((B[i, j], B[i + 1, j], B[i + 1, j + 1], B[i, j + 1]))
        for j in (0, nv - 1):
            q = [F[i, j], F[i + 1, j], B[i + 1, j], B[i, j]]; qq = []
            for v_ in q:
                if v_ not in qq: qq.append(v_)
            if len(qq) >= 3:
                try: bm.faces.new(qq)
                except ValueError: pass
    if kind != 'dress':                                                     # collar band around the hook
        ring = []
        for k in range(14):
            a = 2 * math.pi * k / 14; ring.append((0.055 * math.cos(a), (T / 2 + 0.006) * math.sin(a)))
        lo_ = [bm.verts.new((x, y, -0.03)) for x, y in ring]; hi_ = [bm.verts.new((x * 0.92, y * 0.92, 0.0)) for x, y in ring]
        for k in range(14): bm.faces.new((lo_[k], lo_[(k + 1) % 14], hi_[(k + 1) % 14], hi_[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm

def _hang_garments(mb, mats_idx, y0, y1, xc, zr, kinds, rs):
    """hangers + garments along a rail running in Y from y0 to y1 (y0 > y1) at x=xc, rail centre height zr; 3-6 cm air between pieces"""
    y = y0 - 0.06; n = 0
    while y > y1 + 0.06:
        kind = kinds[rs.randint(len(kinds))]; W = rs.uniform(0.38, 0.42) if kind != 'dress' else rs.uniform(0.34, 0.40)
        L = {'shirt': rs.uniform(0.70, 0.78), 'kurta': rs.uniform(1.0, 1.15), 'dress': rs.uniform(1.05, 1.25)}[kind]
        T = rs.uniform(0.03, 0.055); mi = mats_idx[rs.randint(len(mats_idx))]
        yaw = rs.normal(0, 0.04); Mx = Matrix.Translation((xc + rs.normal(0, 0.006), y, zr - 0.045)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(rs.normal(0, 0.02), 4, 'Y')
        mb.add_bm(_garment_bm(kind, W, L, T, rs.randint(1 << 30)), mi, Mx)
        for s in (-1, 1):                                                   # wooden hanger arms, inside the shoulders
            bmh = bmesh.new(); bmesh.ops.create_cube(bmh, size=1.0); bmesh.ops.scale(bmh, vec=(W * 0.40, 0.011, 0.016), verts=bmh.verts)
            bmesh.ops.bevel(bmh, geom=list(bmh.edges), offset=0.004, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
            bmesh.ops.translate(bmh, vec=(s * W * 0.20, 0, 0), verts=bmh.verts)
            mb.add_bm(bmh, 1, Mx @ Matrix.Translation((0, 0, -0.022)) @ Matrix.Rotation(-s * 0.30, 4, 'Y'))
        hook = [Vector((0, 0, -0.02)), Vector((0, 0, 0.032))] + [Vector((0.016 * math.sin(t), 0, 0.045 + 0.016 * math.cos(t))) for t in np.linspace(-0.6, 3.6, 9)]
        mb.sweep([Mx @ p for p in hook], 0.0022, 2, seg=6)
        y -= T + rs.uniform(0.04, 0.075); n += 1
    return n

def _folded_bm(L, W, T, seed):
    """folded textile: soft box (L along x = shelf depth, front at +x) with a fold crease across the front and a few mm of front sag"""
    rs = np.random.RandomState(seed); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=5, use_grid_fill=True); bmesh.ops.scale(bm, vec=(L, W, T), verts=bm.verts)
    sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal) > 0.5]
    bmesh.ops.bevel(bm, geom=sharp, offset=0.004, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
    sag = rs.uniform(0.003, 0.005); crease = rs.uniform(-0.2, 0.2) * T
    for v in bm.verts:
        x, y, z = v.co; u = max(-1, min(1, y / (W / 2))); fx = max(0.0, x / (L / 2))
        if z > 0: v.co.z -= sag * (1 - u * u) * fx * (z / (T / 2))
        if x > L / 2 - 0.006: v.co.x -= 0.0045 * math.exp(-((z - crease) / (T * 0.16)) ** 2) - 0.003 * (1 - u * u) * (1 - (2 * z / T) ** 2)
    return bm

def _walkin(M, col, log):
    import assetlib, decor, lamps, seating, soft
    out = []; lights = []; rs = np.random.RandomState(13)
    palette = [('#efe6d6', 'linen'), ('#d9c2a0', 'linen'), ('#b45a36', 'cotton'), (BURNT, 'linen'), ('#5a6a38', 'linen'), ('#2b3f63', 'cotton'),
               ('#f6f2ea', 'cotton'), ('#8a3b22', 'velvet'), ('#c9a27e', 'cotton'), ('#3f4a2a', 'linen'), ('#e7d6bd', 'cotton'), ('#7a2e3a', 'velvet')]
    cloth = [_cloth(c, f) for c, f in palette]
    # ---- hanging unit along the partition: x HX0..HX1, y HY0 (north) .. HY1 (south)
    HY0, HY1 = YN - 0.004, JY1 - 0.004; xc = (HX0 + HX1) / 2
    mb = MB(); t = 0.022; ztop = 2.24; ydiv = -6.56
    for yy in (HY0 - t / 2, ydiv, HY1 + t / 2):
        mb.box((HX1 - HX0, t, ztop + t), (xc, yy, (ztop + t) / 2), 0, bevel=0.004)
    mb.box((HX1 - HX0 + 0.01, HY0 - HY1, t), (xc, (HY0 + HY1) / 2, ztop + t / 2), 0, bevel=0.004)
    mb.box((HX1 - HX0 - 0.02, HY0 - HY1 - 0.01, 0.07), (xc + 0.01, (HY0 + HY1) / 2, 0.035), 3, bevel=0.002)
    mb.box((HX1 - HX0, HY0 - ydiv - t, t), (xc, (HY0 + ydiv) / 2 - 0.0, 0.08), 0, bevel=0.003)
    mb.box((HX1 - HX0, ydiv - HY1 - t, t), (xc, (ydiv + HY1) / 2, 0.08), 0, bevel=0.003)
    for (ya, yb), zs in (((HY0 - t, ydiv + t / 2), (2.02,)), ((ydiv - t / 2, HY1 + t), (2.02, 1.03))):
        for zr in zs: mb.cyl(0.0125, (ya - yb) - 0.002, (xc, (ya + yb) / 2, zr), 2, axis='Y', seg=16)
    nG = _hang_garments(mb, [4, 5, 6, 7, 8, 9, 10, 4, 6], HY0 - t, ydiv + t / 2, xc, 2.02, ['kurta', 'kurta', 'dress'], rs)
    nG += _hang_garments(mb, [4, 6, 9, 10, 11, 12, 13, 14, 15], ydiv - t / 2, HY1 + t, xc, 2.02, ['shirt'], rs)
    nG += _hang_garments(mb, [5, 8, 9, 12, 13, 15, 4], ydiv - t / 2, HY1 + t, xc, 1.03, ['shirt'], rs)
    # two lidded linen boxes + one folded blanket on the top shelf, LED strip under it
    for k, (yy, w, h) in enumerate(((HY0 - 0.25, 0.36, 0.2), (HY0 - 0.68, 0.36, 0.2), (HY1 + 0.45, 0.42, 0.12))):
        if k < 2: mb.box((0.42, w, h), (xc + 0.02, yy, ztop + t + h / 2), 4 + 1, bevel=0.008, seg=2); mb.box((0.43, w + 0.01, 0.025), (xc + 0.02, yy, ztop + t + h + 0.0115), 4 + 1, bevel=0.006, seg=2)
        else: mb.add_bm(_folded_bm(0.42, w, h, 99), 4 + 3, Matrix.Translation((xc + 0.02, yy, ztop + t + h / 2)))
    mb.box((0.012, HY0 - HY1 - 0.06, 0.006), (HX0 + 0.03, (HY0 + HY1) / 2, ztop - 0.004), 3, bevel=0.001)
    o = mb.build(f'{WI} – hanging rails', [M['teak'], M['teak_dark'], M['brass'], M['shadow']] + cloth, angle=50); out.append(o)
    led = C.box(f'{WI} – LED strip hanging', (0.01, HY0 - HY1 - 0.08, 0.004), (HX0 + 0.03, (HY0 + HY1) / 2, ztop - 0.009), M['led']); out.append(led)
    # ---- shoes on the shoe shelf of the long-hang bay
    sb = MB(); yy = HY0 - 0.1
    shoe_cols = [C.mat('Master leather tan', '#8a5530', 0.45), C.mat('Master leather dark', '#3b2416', 0.4), C.mat('Master suede olive', '#5f6440', 0.8), C.mat('Master jutti gold', '#b08a4a', 0.35, 0.6)]
    while yy > ydiv + 0.2:
        mi = rs.randint(len(shoe_cols)); L = rs.uniform(0.25, 0.29)
        for s in (-1, 1):
            sb.box((L, 0.085, 0.07), (xc + 0.04, yy + s * 0.05, 0.091 + 0.035), mi, bevel=0.03, seg=3)
        yy -= rs.uniform(0.3, 0.36)
    out.append(sb.build(f'{WI} – shoes', shoe_cols, 60))
    # ---- west wall: open shelves + drawers (two bays), 35 cm deep
    WY0, WY1 = -6.50, HY1; wx = (WX0 + WX1) / 2; mb = MB(); ym = (WY0 + WY1) / 2
    for yy in (WY0 - t / 2, ym, WY1 + t / 2): mb.box((WX1 - WX0, t, 2.3), (wx, yy, 1.15), 0, bevel=0.004)
    mb.box((WX1 - WX0 - 0.02, WY0 - WY1, 0.08), (wx - 0.01, (WY0 + WY1) / 2, 0.04), 3, bevel=0.002)
    for zz in (0.09, 2.3 - t / 2): mb.box((WX1 - WX0, WY0 - WY1, t), (wx, (WY0 + WY1) / 2, zz), 0, bevel=0.004)
    bayA = (WY0 - t, ym + t / 2); bayB = (ym - t / 2, WY1 + t)
    dz = (0.85 - 0.1) / 3
    for k in range(3):
        zc = 0.1 + dz * (k + 0.5); ya, yb = bayA
        mb.box((0.02, (ya - yb) - 0.006, dz - 0.008), (WX1 - 0.01, (ya + yb) / 2, zc), 0, bevel=0.004)
        mb.box((0.016, 0.12, 0.012), (WX1 + 0.012, (ya + yb) / 2, zc + dz * 0.15), 2, bevel=0.004)
        mb.box((0.02, (ya - yb) - 0.002, 0.004), (WX1 - 0.012, (ya + yb) / 2, 0.1 + dz * (k + 1)), 3)
    mb.box((WX1 - WX0, bayA[0] - bayA[1], t), (wx, (bayA[0] + bayA[1]) / 2, 0.86), 0, bevel=0.004)
    shelvesA = [1.22, 1.58, 1.94]; shelvesB = [0.46, 0.84, 1.22, 1.58, 1.94]
    for (ya, yb), zs in ((bayA, shelvesA), (bayB, shelvesB)):
        for zz in zs: mb.box((WX1 - WX0 - 0.005, ya - yb, t), (wx, (ya + yb) / 2, zz), 0, bevel=0.004)
    def stack(ya, yb, z0, items, frac=0.55, dy=0.0):
        """one neat stack of 2-4 folded pieces (60 % of the cubby width), slightly off-centre"""
        wb = (ya - yb) * frac; ys = (ya + yb) / 2 + dy; zz = z0
        for _ in range(items):
            th = rs.uniform(0.035, 0.06); mi = 4 + rs.randint(len(cloth))
            mb.add_bm(_folded_bm(0.27 + rs.uniform(-0.015, 0.01), wb + rs.uniform(-0.02, 0.01), th, rs.randint(1 << 20)), mi,
                      Matrix.Translation((wx + 0.01 + rs.normal(0, 0.005), ys + rs.normal(0, 0.008), zz + th / 2)) @ Matrix.Rotation(rs.normal(0, 0.025), 4, 'Z'))
            zz += th
    ba, bb = bayA, bayB; s2 = (bb[0] - bb[1]) * 0.25
    stack(*ba, 0.86 + t / 2, 3); stack(*ba, 1.58 + t / 2, 2, 0.5, -0.06)
    stack(*bb, 0.84 + t / 2, 4, 0.42, -s2); stack(*bb, 0.84 + t / 2, 2, 0.42, s2); stack(*bb, 1.58 + t / 2, 3, 0.5, 0.05); stack(*bb, 2.3, 2, 0.6)
    o = mb.build(f'{WI} – shelves and drawers', [M['teak'], M['teak_dark'], M['brass'], M['shadow']] + cloth, angle=50); out.append(o)
    out.append(C.box(f'{WI} – LED strip shelves', (0.01, WY0 - WY1 - 0.06, 0.004), (WX1 - 0.03, (WY0 + WY1) / 2, 1.94 - t / 2 - 0.004), M['led']))
    # baskets (Poly Haven wicker) on the lower shelves, scaled to the 35 cm depth
    for k, (aid, yb_, zb_, s) in enumerate((('wicker_basket_02', (bayB[0] + bayB[1]) / 2, 0.46 + t / 2, 0.95), ('wicker_basket_01', (bayA[0] + bayA[1]) / 2, 1.22 + t / 2, 0.92),
                                             ('wicker_basket_01', (bayB[0] + bayB[1]) / 2, 0.09 + t / 2, 1.05))):
        try:
            r = assetlib.instance(aid, f'{WI} – basket {k + 1}'); r.rotation_euler = (0, 0, math.radians(90)); r.scale = (1, 1, 1)
            bpy.context.view_layer.update(); lo, hi = C.bounds([q for q in C.family(r) if q.type == 'MESH'])
            s = min(s, 0.30 / max(1e-3, hi.x - lo.x), 0.34 / max(1e-3, hi.z - lo.z)); r.scale = (s, s, s); bpy.context.view_layer.update()
            lo, hi = C.bounds([q for q in C.family(r) if q.type == 'MESH'])
            r.location += Vector((wx + 0.01 - (lo.x + hi.x) / 2, yb_ - (lo.y + hi.y) / 2, zb_ + 0.001 - lo.z)); out.append(r)
        except Exception as e: log('master: basket', repr(e)[:120])
    # ---- runner down the aisle, dhurrie under the dressing bench
    ax_ = (WX1 + HX0) / 2
    rn = soft.make_rug(f'{WI} – aisle runner', 0.55, 1.95, pattern='dhurrie', colors=['#e3d3b8', '#a9522e', OLIVE, '#c98f26'], thickness=0.008, fringe=0.04)
    rn.location = (ax_, (YN - 0.3 + JY1 + 0.0) / 2 - 0.05, 0); out.append(rn)
    dh = soft.make_rug(f'{WI} – dressing dhurrie', 0.62, 0.92, pattern='kilim', colors=[BURNT, '#e3d3b8', OLIVE, '#6b3a22'], thickness=0.008, fringe=0.03)
    dh.location = (X0 + 0.02 + 0.31, AYC, 0); out.append(dh)
    # ---- dressing bay on the axis of the arch: tufted bench under a full-length arched teak mirror between two brass sconces
    try:
        bn = seating.make_bench(f'{WI} – dressing bench', width=0.8, depth=0.38, height=0.46, wood='#6e4528', cushion_color='#a9522e', style='upholstered')
        bn.rotation_euler = (0, 0, math.radians(90)); bn.location = (X0 + 0.235, AYC, 0.008); out.append(bn)
    except Exception as e: log('master: bench', repr(e)[:160])
    mw_, mh_, msp = 0.38, 0.45, 1.75
    poly_in = [(AYC + mw_, mh_)] + [(AYC + mw_ * math.cos(math.pi * i / 32), msp + mw_ * math.sin(math.pi * i / 32)) for i in range(33)] + [(AYC - mw_, mh_)]
    glass = _prism_yz(poly_in, X0 + 0.004, X0 + 0.012, f'{WI} – dressing mirror glass', M['mirror'], bevel=0)
    fo = 0.055; R2 = mw_ + fo
    outer = [(AYC + R2, mh_ - fo)] + [(AYC + R2 * math.cos(math.pi * i / 32), msp + R2 * math.sin(math.pi * i / 32)) for i in range(33)] + [(AYC - R2, mh_ - fo)]
    inner = [(AYC - mw_, mh_ - fo)] + [(AYC + mw_ * math.cos(math.pi - math.pi * i / 32), msp + mw_ * math.sin(math.pi - math.pi * i / 32)) for i in range(33)] + [(AYC + mw_, mh_ - fo)]
    frame = _prism_yz(outer + inner, X0 + 0.003, X0 + 0.034, f'{WI} – dressing mirror frame', M['teak_dark'], bevel=0.005)
    rail = C.box(f'{WI} – dressing mirror rail', (0.031, 2 * R2, fo), (X0 + 0.0185, AYC, mh_ - fo / 2), M['teak_dark'], bevel=0.005)
    out += [glass, frame, rail]
    for k, sy in enumerate((-1, 1)):
        sc_ = lamps.make_sconce(f'{WI} – mirror sconce {k + 1}', 'shade'); sc_.rotation_euler = (0, 0, math.radians(90)); sc_.location = (X0, AYC + sy * 0.545, 1.62); out.append(sc_)
        bpy.context.view_layer.update(); lights.append(_light(f'{WI} – mirror sconce {k + 1} light', 'POINT', sc_.matrix_world @ Vector(sc_['bulb']), 8.0, size=0.03))
    # framed miniature at the north end of the aisle
    try:
        art = decor.make_art(f'{WI} – miniature', width=0.42, height=0.56, style='miniature', frame='teak', seed=4); art.location = (ax_, YN - 0.001, 1.55); out.append(art)
    except Exception as e: log('master: miniature', repr(e)[:160])
    # cane pendant over the aisle + flush brass light over the dressing bay
    pd = lamps.make_pendant(f'{WI} – cane pendant', 'cane_dome', radius=0.2, drop=0.5); pd.location = (ax_, -6.55, H); out.append(pd)
    bpy.context.view_layer.update()
    bz = pd.matrix_world @ Vector(pd.get('bulb', (0, 0, -0.42))) if pd.get('bulb') else Vector((ax_, -6.55, H - 0.42))
    lights.append(_light(f'{WI} – pendant light', 'POINT', bz, 22.0, size=0.06))
    fx_ = (X0 + AX0) / 2 + 0.1
    fl = MB(); fl.cyl(0.11, 0.03, (fx_, AYC, H - 0.015), 0, seg=40); fl.cyl(0.085, 0.006, (fx_, AYC, H - 0.033), 1, seg=40)
    out.append(fl.build(f'{WI} – flush light', [M['brass'], C.mat('Master opal', '#fbf3e6', 0.3, 0.0, Emission_Color='#ffd6a0', Emission_Strength=1.5)]))
    lights.append(_light(f'{WI} – dressing light', 'AREA', (fx_, AYC, H - 0.05), 10.0, shape='DISK', sx=0.4))
    lights.append(_light(f'{WI} – fill', 'AREA', ((X0 + PX0) / 2, -6.6, H - 0.02), 20.0, sx=0.9, sy=1.4))
    for o in out: _link(o, col)
    for o in lights: _link(o, col)
    log('master: walk-in garments', nG)
    return out, lights

# ------------------------------------------------------------------------------------------------ 6. checks
def _check(roots, log):
    """floating / intersecting check of the new floor-standing pieces (axis-aligned boxes)"""
    bpy.context.view_layer.update(); bb = []
    for r in roots:
        ms = [o for o in C.family(r) if o.type == 'MESH']
        if not ms: continue
        lo, hi = C.bounds(ms); bb.append((r.name, lo, hi))
    issues = []
    for i in range(len(bb)):
        for j in range(i + 1, len(bb)):
            n1, a1, b1 = bb[i]; n2, a2, b2 = bb[j]
            ov = [min(b1[k], b2[k]) - max(a1[k], a2[k]) for k in range(3)]
            if min(ov) > 0.005 and not any(k in (n1 + n2).lower() for k in ('rug', 'runner', 'dhurrie', 'skirting')): issues.append((n1, n2, tuple(round(v, 3) for v in ov)))
    for n, lo, hi in bb:
        if hi.z < 2.0 and lo.z > 0.02 and not any(k in n.lower() for k in ('lamp', 'art', 'textile', 'miniature', 'mirror', 'basket', 'sconce', 'panel', 'shoes', 'led')): issues.append((n, 'floats', round(lo.z, 3)))
    log('master: bbox overlaps', issues[:40])
    return bb

ROUTE = [(0.45, -5.95), (0.45, -7.75), (-0.35, -8.45), (-3.15, -8.45), (-3.93, -8.45)]
CAMS = {
    'bed_axial': ((BX, -9.02, 1.36), (BX, -5.6, 0.98)),
    'walkin_entry': ((-1.25, -8.45, 1.42), (-4.8, -8.45, 1.15)),
    'walkin_inside': ((-4.12, -8.75, 1.45), (-4.06, -5.6, 1.0)),
    'suite_corner': ((0.62, -6.05, 1.55), (-3.0, -8.2, 0.95)),
}
LENS = {'bed_axial': 20, 'walkin_entry': 24, 'walkin_inside': 20, 'suite_corner': 18}

def apply(log=print):
    """build the master suite into the open scene; returns {'bed_axial': ((cx,cy,cz),(lx,ly,lz)), ..., 'route': [(x,y), ...]}"""
    if bpy.data.objects.get(f'{WI} – partition east'):
        log('master: already applied'); return dict(CAMS, route=list(ROUTE))
    col = _coll(ROOM); M = _materials()
    _clear(log); _repaint(M, log)
    arch = _architecture(M, col, log)
    bed_objs, bed_lights = _bedroom(M, col, log)
    wi_objs, wi_lights = _walkin(M, col, log)
    _check([o for o in bed_objs + wi_objs if o.parent is None], log)
    return dict(CAMS, route=list(ROUTE))
