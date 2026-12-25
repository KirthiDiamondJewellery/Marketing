"""v9 MASTER BALCONY: the master balcony fitted exactly to the working drawing WD-04 (client: "match the master balcony to the drawing exactly")

    import v9_mbalcony as MB; MB.apply()                      # on the open blend, AFTER v8_deck_plan (which builds the roof this module trims)
    python3 v9_mbalcony.py in.blend out.blend                 # CLI (never overwrites in.blend)

THE DRAWING -> scene metres (x east, y north; FD1 = y -8.9625..-6.9625, wall face x 1.231):
  120 x 240 outer, 110 x 220 clear inside a 10 cm parapet line; 10 cm past FD1's north jamb, 30 cm past its south jamb.
  outer x 1.231..2.431, y -9.2625..-6.8625;  clear tile x 1.231..2.331, y -9.1625..-6.9625;  the RCC block stands in the SW corner,
  finished faces x 1.861 (the drawing's 57 cm to the outer edge) and y -9.2625..-8.9325 (3 cm of plaster past FD1's south jamb).
WHAT IT DOES
  SLAB   the balcony part of 'Floor slab' and the terra tile of 'Floor' set to those two rectangles (tile UVs keep their texel size).
  KERB   'v9_mbalcony kerb': the 10 cm parapet base on the three open sides (south side from the RCC block's east face), top 5 cm over the tile.
         The drawing gives its width only: the height is an ASSUMPTION (KERB_TOP).
  PLASTER 'v9_mbalcony block plaster': the 3 cm plaster the drawing draws round the RCC block (the modelled block is short of those faces and hung
         2 cm over the tile); it goes down to the slab, so nothing shows under it.
  RAIL   glass, shoe channel, clamps, posts and teak rail stand on the kerb's centre line and go up by one common amount (DZ), so their mutual
         heights are as before.  Clamps and posts are only MOVED (posts also 4 mm taller: they stopped short of the rail); panes, channels and rails are lengthened / shortened by moving their end
         vertices (end profiles rigid).  The side rails butt against the east one (they used to overlap
         it, two coincident tops at each corner) and against wall and block.  The south run starts at the RCC block (its glass and channel used to run on inside the block).  The
         two posts stand in the open corner squares of the channel: beside the channel they would have stood half on the clear tile.
  ROOF   the v8_deckplan slab and its three beams (0.23 wide, unchanged) follow the outer rectangle.
  PLANT  the bougainvillea (with its pot) 6 cm west and 9.2 cm north, clear of the glass that came in by 5 cm and of the block's plaster.  Chair and slider are not touched.
Rules: nothing deleted; originals of every edited object kept in the property 'v9_mbalcony_orig' and every edit recomputed from them, so a second
apply() is a no-op (asserted); nothing else in the scene changes (asserted on matrices, visibility, materials and mesh data).
Checks are asserted and logged to mods/v9_mbalcony.json."""
import bpy, bmesh, hashlib, json, os, sys
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

_HERE = os.path.dirname(os.path.abspath(__file__))
PFX, COLL, BUILT, ORIG = 'v9_mbalcony ', 'v9_mbalcony', 'v9_mbalcony_built', 'v9_mbalcony_orig'
LOGF = os.path.join(_HERE, 'v9_mbalcony.json')
LOG = {}; TOUCHED = set()

FD1 = (-8.9625, -6.9625); WALL_X = 1.231
OUT = (WALL_X, -9.2625, 2.431, -6.8625)                    # 1.20 x 2.40
CLR = (WALL_X, -9.1625, 2.331, -6.9625)                    # 1.10 x 2.20
X_BLOCK0 = 1.84                                            # east face of the RCC block as modelled
X_BLOCK, Y_BLOCK = 1.861, -8.9325                          # its finished faces on the drawing: 57 cm to the outer edge, 3 cm past the jamb
KERB_W = 0.10; Z_SLAB, Z_TILE = -0.035, -0.020
KERB_TOP = 0.030                                           # ASSUMPTION: 5 cm over the tile
DZ = KERB_TOP + 0.019                                      # posts (base z -0.019) stand on the kerb; everything on the parapet goes up by this
XE, YS, YN = (round(v, 4) for v in (OUT[2] - KERB_W / 2, OUT[1] + KERB_W / 2, OUT[3] - KERB_W / 2))      # kerb centre lines = glass planes
CH = 0.022                                                 # half width of the shoe channel
GAP, JOINT = 0.012, 0.012                                  # glass / channel to wall (as before), joint between the two east panes
PLANT_D = (-0.060, 0.092, 0.0)
# the blend of record
G0 = dict(E=2.431, S=-9.243, N=-6.943); C0 = (1.243, 2.409, -9.221, -6.965); RAIL_OFF = dict(E=0.004, S=-0.002, N=-0.002)
SLAB0 = (WALL_X, -9.2725, 2.4626, -6.9125); TILE0 = (WALL_X, -9.2125, 2.40, -6.9125)

BAL = 'Balustrade Master Balcony glass and rail'; CHAN = 'v8_rooms Master balcony shoe channel %d'
POST = 'Master Balcony – rail post %d'; RAIL = 'Master Balcony – teak handrail %d'
ROOF = 'v8_deckplan roof Master Balcony '; PLANT = 'v8_decor Master Balcony bougainvillea'; CHAIR = 'Master Balcony – Chair #215'
DOOR = 'v8_wallfix Sliding door Master Bed – Master Balcony'; BLOCK = 'v8_wallfix MZ-03 SE RCC block'
EDITED = ['Floor slab', 'Floor', BAL, PLANT] + [CHAN % i for i in range(3)] + [POST % i for i in range(2)] + [RAIL % i for i in range(3)] \
    + [ROOF + n for n in ('slab', 'beam east', 'beam north', 'beam south')]


def log(*a): print('[v9_mbalcony]', *a, flush=True)
def note(m): LOG['done'].append(m)
def check(n, ok, v): LOG['checks'][n] = dict(ok=bool(ok), value=v)
def r4(v): return [round(float(x), 4) for x in v]


def O(name):
    o = bpy.data.objects.get(name); assert o, f'missing object {name!r}'; return o


# ------------------------------------------------------------------------------------------------ mesh access in world space, originals
def local(me):
    a = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', a); return a.reshape(-1, 3)


def world(o):
    M = np.array(o.matrix_world, float); return local(o.data).astype(float) @ M[:3, :3].T + M[:3, 3]


def bb(P): return P.min(0), P.max(0)


def wbb(o): return bb(world(o))


def original(o, idx=None):
    """put the stored original vertices (all, or only idx) back - storing them on the first run - and return their world positions"""
    TOUCHED.add(o.name); me = o.data
    assert me.users == 1, f'{o.name}: shared mesh'
    if not o.get(ORIG):
        idx = list(range(len(me.vertices))) if idx is None else [int(i) for i in idx]; C = local(me)
        d = dict(idx=idx, co=[float(v) for i in idx for v in C[i]])
        if o.name == 'Floor':
            L = [l.index for l in me.loops if l.vertex_index in set(idx)]
            d['uv'] = [[l] + [float(v) for v in me.uv_layers.active.data[l].uv] for l in L]
        o[ORIG] = json.dumps(d)
    d = json.loads(o[ORIG])
    for k, i in enumerate(d['idx']): me.vertices[i].co = d['co'][3 * k:3 * k + 3]
    for l, u, v in d.get('uv', []): me.uv_layers.active.data[l].uv = (u, v)
    me.update()
    return d['idx'], world(o)[d['idx']]


def write(o, idx, W):
    """only vertices that really move are written (float round trips would touch the others)"""
    W0 = world(o)[idx]; I = o.matrix_world.inverted()
    for i, a, b in zip(idx, W0, W):
        if np.abs(a - b).max() > 1e-6: o.data.vertices[i].co = I @ Vector(b)
    o.data.update()


def run(P, ax, lo, hi):
    """lengthen a straight run along axis ax to lo..hi: each end moves rigidly, nothing in between is scaled"""
    Q = P.copy(); a, b = P[:, ax].min(), P[:, ax].max(); m = P[:, ax] < (a + b) / 2
    assert not ((P[:, ax] > a + 0.02) & (P[:, ax] < b - 0.02)).any(), 'run has vertices between its ends'
    Q[m, ax] += lo - a; Q[~m, ax] += hi - b; return Q


def rect_map(P, r0, r1):
    """corners of rectangle r0 -> corners of r1 (vertices must lie on r0's edges)"""
    Q = P.copy()
    for ax in (0, 1):
        for k in (ax, ax + 2):
            m = np.abs(P[:, ax] - r0[k]) < 5e-4; Q[m, ax] = r1[k]
        assert ((np.abs(P[:, ax] - r0[ax]) < 5e-4) | (np.abs(P[:, ax] - r0[ax + 2]) < 5e-4)).all(), 'vertex off the expected rectangle'
    return Q


def islands(me):
    p = list(range(len(me.vertices)))
    def f(i):
        while p[i] != i: p[i] = p[p[i]]; i = p[i]
        return i
    for e in me.edges:
        a, b = f(e.vertices[0]), f(e.vertices[1])
        if a != b: p[a] = b
    G = {}
    for i in range(len(p)): G.setdefault(f(i), []).append(i)
    return [np.array(v) for v in G.values()]


# ------------------------------------------------------------------------------------------------ the edits
def f_slab():
    o = O('Floor slab'); W = world(o)
    idx = None if o.get(ORIG) else np.nonzero((W[:, 0] > 1.23) & (W[:, 0] < 2.6) & (W[:, 1] > -9.30) & (W[:, 1] < -6.8))[0]
    idx, P = original(o, idx); assert len(idx) == 24, ('Floor slab balcony box', len(idx))
    write(o, idx, rect_map(P, SLAB0, OUT)); note(f"'Floor slab' balcony part {r4(SLAB0)} -> {list(OUT)}")
    o = O('Floor'); W = world(o); idx = None
    if not o.get(ORIG):
        k = [i for i, m in enumerate(o.data.materials) if m and m.name == 'PBR Floor terra']
        idx = sorted({v for p in o.data.polygons if p.material_index in k for v in p.vertices if W[v, 0] > 1.23 and W[v, 1] > -9.3 and W[v, 1] < -6.8 and W[v, 0] < 2.6})
    idx, P = original(o, idx); assert len(idx) == 4, ('Floor balcony tile', len(idx))
    Q = rect_map(P, TILE0, CLR); write(o, idx, Q)
    d = json.loads(o[ORIG])['uv']; me = o.data; at = {v: k for k, v in enumerate(idx)}; vi = [at[me.loops[l].vertex_index] for l, _, _ in d]
    A = np.c_[P[vi][:, :2] - P[0, :2], np.ones(len(vi))]; X, *_ = np.linalg.lstsq(A, np.array([[u, v] for _, u, v in d]), rcond=None)
    N = np.c_[Q[vi][:, :2] - P[0, :2], np.ones(len(vi))] @ X
    for (l, _, _), uv in zip(d, N): me.uv_layers.active.data[l].uv = uv
    note(f"'Floor' terra tile {list(TILE0)} -> {list(CLR)}")


def f_kerb():
    for o in [o for o in bpy.data.objects if o.get(BUILT)]:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me.users == 0: bpy.data.meshes.remove(me)
    x0, y0, x1, y1 = OUT; a0, b0, a1, b1 = CLR
    pts = [(X_BLOCK, y0), (x1, y0), (x1, y1), (x0, y1), (x0, b1), (a1, b1), (a1, b0), (X_BLOCK, b0)]
    bm = bmesh.new()
    low = [bm.verts.new((x, y, Z_SLAB)) for x, y in pts]; top = [bm.verts.new((x, y, KERB_TOP)) for x, y in pts]; n = len(pts)
    bm.faces.new(top); bm.faces.new(low[::-1])
    for i in range(n): bm.faces.new([low[i], low[(i + 1) % n], top[(i + 1) % n], top[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    E = [e for e in bm.edges if all(abs(v.co.z - KERB_TOP) < 1e-6 for v in e.verts) and
         not any(all(abs(v.co.x - w) < 1e-6 for v in e.verts) for w in (x0, X_BLOCK))]
    bmesh.ops.bevel(bm, geom=E, offset=0.004, segments=2, profile=0.5, affect='EDGES')
    # bmesh's bevel numbers its vertices differently from run to run: write the mesh in sorted order so that every run gives the same one
    co = {v: tuple(round(c, 6) for c in v.co) for v in bm.verts}; V = sorted(set(co.values())); at = {c: i for i, c in enumerate(V)}; F = []
    for f in bm.faces:
        q = [at[co[v]] for v in f.verts]; i = q.index(min(q)); F.append(q[i:] + q[:i])
    assert len(V) == len(bm.verts); bm.free()
    me = bpy.data.meshes.new(PFX + 'kerb'); me.from_pydata(V, [], sorted(F)); me.update(); uv = me.uv_layers.new(name='UVMap').data
    for f in me.polygons:
        k = max(range(3), key=lambda i: abs(f.normal[i]))
        for l in f.loop_indices: c = V[me.loops[l].vertex_index]; uv[l].uv = (c[1] if k == 0 else c[0], c[1] if k == 2 else c[2])
    m = bpy.data.materials.get('Stone threshold'); assert m; me.materials.append(m)
    o = bpy.data.objects.new(PFX + 'kerb', me); o[BUILT] = 1
    # the plaster round the RCC block, slab top to 2 mm inside the roof slab (off the block's own top: coincident faces show black when the roof is hidden)
    b = [(x, y, z) for z in (Z_SLAB, 2.902) for x, y in ((WALL_X, y0), (X_BLOCK, y0), (X_BLOCK, Y_BLOCK), (WALL_X, Y_BLOCK))]
    F = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new(PFX + 'block plaster'); me.from_pydata(b, [], F); me.update(); uv = me.uv_layers.new(name='UVMap').data
    for f in me.polygons:
        k = max(range(3), key=lambda i: abs(f.normal[i]))
        for l in f.loop_indices: v = b[me.loops[l].vertex_index]; uv[l].uv = (v[1] if k == 0 else v[0], v[1] if k == 2 else v[2])
    m = bpy.data.materials.get('Plaster ext'); assert m; me.materials.append(m); sk = bpy.data.objects.new(me.name, me); sk[BUILT] = 1
    c = bpy.data.collections.get(COLL)
    if not c: c = bpy.data.collections.new(COLL); bpy.context.scene.collection.children.link(c)
    c.objects.link(o); c.objects.link(sk); LOG['created'] = [o.name, sk.name]
    note(f"'{sk.name}': RCC block finished to x {X_BLOCK}, y {y0}..{Y_BLOCK}, down to the slab")
    note(f"'{o.name}': 10 cm parapet base, z {Z_SLAB}..{KERB_TOP} (ASSUMED 5 cm over the tile), 'Stone threshold' like the deck kerb; south side from the RCC block x {X_BLOCK}")


RAIL_Z0 = 1.102                                            # underside of the teak rails in the blend of record (posts ended 4 mm below)
XRUN = dict(S=(X_BLOCK + GAP, XE - CH), N=(WALL_X + GAP, XE - CH)); YRUN = (YS + CH, YN - CH)
LINE = dict(E=XE, S=YS, N=YN)


def f_rail():
    o = O(BAL); idx, P = original(o); Q = P.copy(); Q[:, 2] += DZ; mv = []
    ym0 = (C0[2] + C0[3]) / 2; ym = sum(YRUN) / 2
    for I in islands(o.data):
        lo, hi = bb(P[I]); c = (lo + hi) / 2
        s = 'E' if abs(c[0] - G0['E']) < 0.02 else min('SN', key=lambda k: abs(c[1] - G0[k])); ax = 1 if s == 'E' else 0
        cx = 1 - ax; assert abs(c[cx] - G0[s]) < 0.02, ('part off the glass lines', r4(c))
        if s == 'E':
            p = 0 if c[1] < ym0 else 1; r0 = [(C0[2], ym0 - JOINT / 2), (ym0 + JOINT / 2, C0[3])][p]; r1 = [(YRUN[0], ym - JOINT / 2), (ym + JOINT / 2, YRUN[1])][p]
        else: r0, r1 = C0[:2], XRUN[s]
        Q[I, cx] += LINE[s] - G0[s]
        if hi[ax] - lo[ax] > 0.5:                          # glass pane / glass edges: the straight runs
            assert abs(lo[ax] - r0[0]) < 2e-3 and abs(hi[ax] - r0[1]) < 2e-3, (s, r4(lo), r4(hi), r0)
            Q[I, ax] = run(P[I], ax, *r1)[:, ax]
        else:                                              # a clamp part: rigid, same relative place along its pane
            # the three parts of one clamp share the clamp's centre, so one shift moves them together
            t = (round(c[ax], 2 + 1) - r0[0]) / (r0[1] - r0[0]); d = round(r1[0] + t * (r1[1] - r1[0]) - round(c[ax], 3), 4); Q[I, ax] += d; mv.append((s, round(float(c[ax]), 3), float(d)))
    write(o, idx, Q); note(f"'{BAL}': glass planes x {XE}, y {YS:.4f} / {YN:.4f}; clamps moved (side, old place, shift along the run) {sorted(set(mv))}; dz {DZ:+.3f}")
    for i, s in enumerate('SEN'):
        o = O(CHAN % i); idx, P = original(o); ax = 1 if s == 'E' else 0
        Q = run(P, ax, *(YRUN if s == 'E' else XRUN[s])); Q[:, 1 - ax] += LINE[s] - G0[s]; Q[:, 2] += DZ; write(o, idx, Q)
    note('shoe channels on the same lines; the south one starts at the RCC block')
    for i, y in enumerate((YN, YS)):
        o = O(POST % i); idx, P = original(o); lo, hi = bb(P); write(o, idx, run(P, 2, lo[2], RAIL_Z0) + np.array([XE - (lo[0] + hi[0]) / 2, y - (lo[1] + hi[1]) / 2, DZ]))
    note(f'posts (moved only) in the corner squares of the channel: ({XE}, {YN:.4f}) and ({XE}, {YS:.4f})')
    H = 0.025; e, s_, n_ = XE, YS, YN                      # rails: centred over the posts and glass, 0 and 2 butt against 1, the wall and the block
    for i, (ax, lo, hi, c) in enumerate([(0, WALL_X, e - H, n_), (1, s_ - H, n_ + H, e), (0, X_BLOCK, e - H, s_)]):
        o = O(RAIL % i); idx, P = original(o); a, b = bb(P); Q = run(P, ax, lo, hi)
        Q[:, 1 - ax] += c - (a[1 - ax] + b[1 - ax]) / 2; Q[:, 2] += DZ; write(o, idx, Q)
    note(f'teak rails centred over glass and posts, top z {1.142 + DZ:.3f} ({1.142 + DZ - Z_TILE:.3f} over the tile; was 1.162)')


def f_roof():
    x0, y0, x1, y1 = OUT; B = 0.23; X0, Y0, X1, Y1 = SLAB0
    for n, r0, r1 in [('slab', SLAB0, OUT), ('beam east', (X1 - B, Y0, X1, Y1), (x1 - B, y0, x1, y1)),
                      ('beam north', (X0 + 0.001, Y1 - B, X1 - B, Y1), (x0 + 0.001, y1 - B, x1 - B, y1)),
                      ('beam south', (X_BLOCK0, Y0, X1 - B, Y0 + B), (X_BLOCK, y0, x1 - B, y0 + B))]:
        o = O(ROOF + n); idx, P = original(o); write(o, idx, rect_map(P, r0, r1))
    note(f'roof slab and beams follow the outer rectangle {list(OUT)} (beams stay 0.23 x 0.50)')


def f_plant():
    o = O(PLANT); TOUCHED.add(o.name); TOUCHED.update(c.name for c in o.children_recursive)
    if not o.get(ORIG): o[ORIG] = json.dumps(dict(matrix_world=[v for r in o.matrix_world for v in r]))
    m = json.loads(o[ORIG])['matrix_world']; o.matrix_world = Matrix.Translation(PLANT_D) @ Matrix([m[i:i + 4] for i in (0, 4, 8, 12)])
    note(f'bougainvillea and pot moved by {PLANT_D}')


# ------------------------------------------------------------------------------------------------ checks
def snapshot():
    S = {}; H = {}
    for o in bpy.data.objects:
        me = o.data if o.type == 'MESH' else None; h = None
        if me:
            if me.name not in H:
                g = hashlib.md5(local(me).tobytes())
                for u in me.uv_layers:
                    a = np.empty(len(u.data) * 2, np.float32); u.data.foreach_get('uv', a); g.update(a.tobytes())
                a = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', a); g.update(a.tobytes()); H[me.name] = g.hexdigest()
            h = H[me.name]
        S[o.name] = (tuple(round(v, 6) for r in o.matrix_world for v in r), o.hide_render, o.hide_viewport, o.parent.name if o.parent else None, o.data.name if o.data else None,
                     tuple(s.material.name if s.material else '' for s in getattr(o, 'material_slots', [])), h, round(o.data.energy, 4) if o.type == 'LIGHT' else None)
    return S


def bvh(o):
    me = o.data; return BVHTree.FromPolygons([Vector(p) for p in world(o)], [tuple(p.vertices) for p in me.polygons], epsilon=0.0)


def near():
    """render-visible meshes round the balcony"""
    L = []
    for o in bpy.context.scene.objects:
        if o.type != 'MESH' or o.hide_render or not o.data.vertices: continue
        C = np.array([list(o.matrix_world @ Vector(c)) for c in o.bound_box]); a, b = bb(C)
        if b[0] > 1.0 and a[0] < 2.8 and b[1] > -9.6 and a[1] < -6.5: L.append(o)
    return L


def clashes():
    """intersecting pairs (surface against surface) of everything round the balcony, within one furniture group excepted"""
    L = near(); T = {o.name: (bvh(o), *wbb(o)) for o in L}; R = set()
    def fam(n): return next((k for k in (PLANT, CHAIR, DOOR, 'Curtains', 'v8_wallfix MZ-') if k.lower() in n.lower()), n)
    N = sorted(T)
    for i, a in enumerate(N):
        for b in N[i + 1:]:
            if fam(a) == fam(b): continue
            A, B = T[a], T[b]
            if (A[1] > B[2] + 1e-6).any() or (B[1] > A[2] + 1e-6).any(): continue
            if A[0].overlap(B[0]): R.add((a, b))
    return R


def f_check():
    bpy.context.view_layer.update()
    # sizes, measured on the meshes
    o = O('Floor slab'); W = world(o); V = sorted({v for p in o.data.polygons for v in p.vertices if W[p.vertices[0], 0] > 1.23 and all(W[q, 1] > -9.30 and W[q, 0] > 1.23 and W[q, 1] < -6.8 and W[q, 0] < 2.6 for q in p.vertices)})
    a, b = bb(W[V]); outer = r4([b[0] - a[0], b[1] - a[1]])
    check('outer==1.200x2.400(1mm)', max(abs(a[0] - OUT[0]), abs(a[1] - OUT[1]), abs(b[0] - OUT[2]), abs(b[1] - OUT[3])) < 1e-3, dict(size=outer, x=r4([a[0], b[0]]), y=r4([a[1], b[1]])))
    o = O('Floor'); W = world(o); k = [i for i, m in enumerate(o.data.materials) if m.name == 'PBR Floor terra']
    V = [v for p in o.data.polygons if p.material_index in k for v in p.vertices if W[v, 0] > 1.23 and W[v, 0] < 2.6 and -9.4 < W[v, 1] < -6.8]; a, b = bb(W[V])
    check('clear_tile==1.100x2.200(1mm)', max(abs(a[0] - CLR[0]), abs(a[1] - CLR[1]), abs(b[0] - CLR[2]), abs(b[1] - CLR[3])) < 1e-3, dict(size=r4([b[0] - a[0], b[1] - a[1]]), x=r4([a[0], b[0]]), y=r4([a[1], b[1]])))
    kb = O(PFX + 'kerb'); T = bvh(kb); z = 0.0
    e = T.ray_cast(Vector((2.0, -8.0, z)), Vector((1, 0, 0)))[0]; n = T.ray_cast(Vector((2.0, -8.0, z)), Vector((0, 1, 0)))[0]; s = T.ray_cast(Vector((2.0, -8.0, z)), Vector((0, -1, 0)))[0]
    a, b = wbb(kb); w = dict(clear_x=round(e.x - WALL_X, 4), clear_y=round(n.y - s.y, 4), east=round(b[0] - e.x, 4), north=round(b[1] - n.y, 4), south=round(s.y - a[1], 4))
    check('clear_between_kerbs_and_kerb_width==0.100(1mm)', abs(w['clear_x'] - 1.1) < 1e-3 and abs(w['clear_y'] - 2.2) < 1e-3 and all(abs(w[q] - .1) < 1e-3 for q in ('east', 'north', 'south')), w)
    a, b = wbb(O(DOOR + ' frame'))
    check('past_FD1_jambs==0.10_north,0.30_south', abs(OUT[3] - b[1] - .10) < 1.5e-3 and abs(a[1] - OUT[1] - .30) < 1.5e-3, dict(north=round(OUT[3] - float(b[1]), 4), south=round(float(a[1]) - OUT[1], 4)))
    # the whole guard stands on the kerb: inside the outer line and off the clear floor
    bad = {}
    for nm in [BAL] + [CHAN % i for i in range(3)] + [POST % i for i in range(2)] + [RAIL % i for i in range(3)]:
        P = world(O(nm)); t = 1e-4
        if (P[:, 0].max() > OUT[2] + t) or (P[:, 1].min() < OUT[1] - t) or (P[:, 1].max() > OUT[3] + t): bad[nm] = 'over the outer line'
        if ((P[:, 0] < CLR[2] - t) & (P[:, 1] > CLR[1] + t) & (P[:, 1] < CLR[3] - t)).any(): bad[nm] = 'over the clear floor'
    check('guard_stands_on_the_kerb', not bad, bad or 'every vertex of glass, clamps, channel, posts and rails is over the 10 cm band')
    # rigid parts: each profile kept, only runs changed length
    bad = []
    for nm, axes in [(BAL, None)] + [(CHAN % i, (1 if i == 1 else 0,)) for i in range(3)] + [(POST % i, (2,)) for i in range(2)] + [(RAIL % i, (1 if i == 1 else 0,)) for i in range(3)]:
        o = O(nm); P = world(o); d = json.loads(o[ORIG]); M = np.array(o.matrix_world); P0 = np.array(d['co']).reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        for I in (islands(o.data) if axes is None else [np.arange(len(P))]):
            D = np.ptp(P[I] - P0[I], axis=0); L = np.ptp(P0[I], axis=0)
            free = axes if axes is not None else ((int(L[:2].argmax()),) if L[:2].max() > 0.5 else ())
            if any(D[k] > 1e-4 for k in range(3) if k not in free): bad.append((nm, r4(D), r4(L)))
            for k in free:                                 # each end of a run is rigid
                m = P0[I][:, k] < P0[I][:, k].mean()
                if max(np.ptp((P[I] - P0[I])[m, k]), np.ptp((P[I] - P0[I])[~m, k])) > 1e-4: bad.append((nm, 'end profile', k))
    check('no_profile_stretched', not bad, bad or 'clamps rigid; posts 4 mm longer; panes, channels and rails changed length only, end profiles rigid')
    lo, hi = wbb(O(POST % 0)); check('posts_on_kerb', abs(lo[2] - KERB_TOP) < 5e-4, r4([lo[2], KERB_TOP]))
    # clashes: none that was not there before; the plant, the chair and the slider touch nothing but what they touched before
    now = clashes(); own_ = {kb.name}; ok = set()
    for p in now:
        if kb.name in p and any(q in (BAL, 'Floor', 'Floor slab', 'Walls', DOOR + ' sill') or q.startswith(('v8_rooms Master balcony shoe', BLOCK)) for q in p if q != kb.name): ok.add(p)
    sk = PFX + 'block plaster'
    for p in now:                                          # the plaster encloses the block and butts against its neighbours
        if sk in p and any(q in (kb.name, 'Floor', 'Floor slab', 'Walls', 'Ceilings', RAIL % 2, DOOR + ' frame', DOOR + ' sill') or q.startswith((BLOCK, ROOF)) for q in p if q != sk): ok.add(p)
        if set(p) in ({RAIL % 0, 'Walls'}, {POST % 0, RAIL % 1}, {POST % 1, RAIL % 1}): ok.add(p)          # end faces in contact
    base = {tuple(p) for p in json.loads(bpy.context.scene['v9_mbalcony_clashes0'])}
    new = sorted(now - base - ok)
    check('no_new_clash', not new, new or dict(shoe_set_in_kerb_or_butt_joint=sorted(ok), cleared_by_this_module=sorted(base - now), already_in_the_blend=sorted(now & base)))
    own2 = [p for p in now - base if any(k in q for q in p for k in (PLANT, CHAIR, DOOR)) and p not in ok]
    check('chair_plant_slider_clear', not own2, own2 or 'none of the three clips anything it did not touch before')
    P = np.concatenate([world(c) for c in [O(PLANT)] + list(O(PLANT).children_recursive) if c.type == 'MESH']); G = bvh(O(BAL)); near_ = min(G.find_nearest(Vector(p))[3] for p in P[::3])
    check('plant_to_glass>=5mm', near_ >= 0.005, round(near_, 4))
    D = min(max(max(a - v, v - b) for a, v, b in zip((WALL_X, OUT[1]), p[:2], (X_BLOCK, Y_BLOCK))) for p in P); check('plant_to_block>=5mm', D >= 0.005, round(float(D), 4))
    rl = [wbb(O(RAIL % i)) for i in range(3)]; check('rails_butt_no_overlap', abs(rl[0][1][0] - rl[1][0][0]) < 2e-4 and abs(rl[2][1][0] - rl[1][0][0]) < 2e-4 and abs(rl[0][0][0] - WALL_X) < 2e-4 and abs(rl[2][0][0] - X_BLOCK) < 2e-4,
                                                                  [r4(l) + r4(h) for l, h in rl])
    pz = [float(wbb(O(POST % i))[1][2] - rl[1][0][2]) for i in range(2)]; check('posts_reach_the_rail', max(map(abs, pz)) < 2e-4, r4(pz))
    # slider travel: the zone the leaves and pulls sweep, the whole opening
    pr = [wbb(O(DOOR + s)) for s in (' panel A', ' panel B', ' pull A', ' pull B')]; x0 = min(l[0] for l, h in pr); x1 = max(h[0] for l, h in pr); inv = []
    for nm in EDITED + [kb.name, sk] + [c.name for c in O(CHAIR).children_recursive]:
        o = bpy.data.objects[nm]
        if o.type != 'MESH' or nm in ('Floor', 'Floor slab'): continue
        lo, hi = wbb(o)
        if lo[0] < x1 + 0.005 and hi[0] > x0 and hi[1] > FD1[0] + 1e-3 and lo[1] < FD1[1] - 1e-3: inv.append(nm)
    check('slider_travel_free', not inv, inv or dict(sweep_x=r4([x0, x1]), wall_face=WALL_X))
    lo, hi = wbb(O(CHAIR + '_wood')); check('chair_on_tile_inside_clear', abs(lo[2] - Z_TILE) < 1.5e-3 and hi[0] < CLR[2] and lo[1] > CLR[1], r4(lo) + r4(hi))
    S = [wbb(O(ROOF + n)) for n in ('slab', 'beam east', 'beam north', 'beam south')]
    check('roof==outer', max(np.abs(S[0][0][:2] - OUT[:2]).max(), np.abs(S[0][1][:2] - OUT[2:]).max()) < 1e-3 and all(abs(min(h[0] - l[0], h[1] - l[1]) - .23) < 1e-3 for l, h in S[1:]), [r4(l) + r4(h) for l, h in S])


def _run_all():
    LOG['done'] = []; LOG['checks'] = {}
    f_slab(); f_kerb(); f_rail(); f_roof(); f_plant(); f_check()


def apply(_second=True):
    sc = bpy.context.scene; bpy.context.view_layer.update()
    LOG.clear(); LOG.update(package='v9_mbalcony', revision=2, drawing_cm='120 x 240 outer, 110 x 220 clear, 10 past the north jamb of FD1, 30 past the south jamb',
                            target=dict(outer=list(OUT), clear=list(CLR)), was=dict(slab=list(SLAB0), tile=list(TILE0)),
                            assumptions=dict(kerb_height='the drawing gives the 10 cm width only; top 5 cm over the tile',
                                             v8_deck_plan='run after it; if v8_deck_plan.apply() is run again it rebuilds the roof at the old size and this module must follow'),
                            done=[], checks={})
    if not sc.get('v9_mbalcony_clashes0'): sc['v9_mbalcony_clashes0'] = json.dumps(sorted(clashes()))
    def rest(n):                                            # the vertices of the two shared shell meshes that are not the balcony's
        W = world(O(n)); return W[~((W[:, 0] > 1.23) & (W[:, 0] < 2.6) & (W[:, 1] > -9.30) & (W[:, 1] < -6.8))]
    sh0 = {n: rest(n) for n in ('Floor', 'Floor slab')}
    pre = snapshot(); TOUCHED.clear(); _run_all(); s1 = snapshot(); A = LOG['checks']; built = {o.name for o in bpy.data.objects if o.get(BUILT)}
    diff = [k for k in pre if k not in TOUCHED and k not in built and pre[k] != s1.get(k)]; newo = [k for k in s1 if k not in pre and k not in built]; gone = [k for k in pre if k not in s1]
    extra = dict(objects_compared=len(pre), edited_by_this_module=sorted(TOUCHED - built), changed_in_this_run=len([k for k in pre if pre[k] != s1.get(k)]))
    sh = {n: int(len(a)) for n, a in sh0.items() if np.array_equal(a, rest(n))}
    if _second:
        checks, done = json.dumps(A, default=str), list(LOG['done']); _run_all(); s2 = snapshot(); d = [k for k in set(s1) | set(s2) if s1.get(k) != s2.get(k)]
        same = json.dumps(LOG['checks'], default=str) == checks; LOG['done'] = done; A = LOG['checks'] = json.loads(checks)
        A['idempotent'] = dict(ok=not d and same, value=d or 'second apply: no matrix, mesh, UV, material or visibility change; same check values')
    A['rest_of_floor_and_slab_mesh_untouched'] = dict(ok=len(sh) == 2, value=sh)
    A['nothing_else_changed'] = dict(ok=not diff and not newo and not gone, value=dict(changed=diff, new=newo, removed=gone) if diff or newo or gone else extra)
    bad = LOG['failed'] = [k for k, v in A.items() if not v['ok']]
    json.dump(LOG, open(LOGF, 'w'), indent=1, default=str); log('checks', len(A), 'failed', bad, '->', LOGF)
    if os.environ.get('V9_MBALCONY_NO_ASSERT') != '1': assert not bad, f'v9_mbalcony asserts failed: {bad}'
    sc['v9_mbalcony_applied'] = 1
    return LOG


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    src, dst = args[0], args[1]
    if os.path.abspath(src) == os.path.abspath(dst) or os.path.exists(dst): raise SystemExit('refusing to overwrite a blend')
    bpy.ops.wm.open_mainfile(filepath=src); apply(); bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True); print('SAVED', dst, flush=True)
