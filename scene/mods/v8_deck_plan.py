"""v8 DECK PLAN (r2): deck / terrace garden / balconies brought back to the working drawing WD-04 (client instruction 5 Dec: "recheck the
dimensions of the deck and balcony; the deck part is covered and the garden is open to sky")

    import v8_deck_plan as DP; DP.apply()                     # on the open blend (after v8_dryrun_fixes); run it LAST
    python3 v8_deck_plan.py in.blend out.blend                # CLI (never overwrites in.blend)

WHAT THE DRAWING SAYS (vector measurement of plans/working-drawing.pdf, 8.4813 cm / pt; see DRAWING below) -> scene metres (x east, y north):
  DECK    the timber outline is 511 wide and runs 360 from the outer face of the Living wall (the FD3 outer line) to its south edge; the
          dimension string '350' starts at the face of the 30 cm shaft piers east of FD3 (10 cm proud of that wall face) and '98' goes on
          from the timber edge to the 75 x 75 column.  Scene: x 1.231..6.341, y -4.2925..-0.6925 (wall face); the visible boards start at
          the slider sill (y -0.7125).  r1 of this module had cut the timber at 350 from the slider line (y -4.2125): 8 cm short.
          Everything else inside the terrace outline is TERRACE GARDEN, open to sky: the south strip and the east strip (about 3.2 m).
  WBALC   tiled 100 wide with a 45 planter strip on its west side; the two ends are TERRACE GARDEN (145 / 138 wide).  The drawing's chain
          along the west side is 431 + 513 + 15 + 518 + 225 = 1702 (tile 1046); the scene shell gives 431 + 1026 + 235 = 1692 (10 cm
          partitions): the tiled length 10.26 m is a SHELL deviation of -20 cm that this module does not touch.
  MBALC   120 x 240 (outer; 110 x 220 clear).  Scene slab 1.2316 x 2.36, tile 1.16 x 2.32.
WHAT THIS MODULE DOES (ids = keys of the .json log):
  DECK    timber boards only on the 5.11 x 3.60 rect ('v8_deckplan deck boards'); the v8_decor deck 'bed cover' is render-hidden; the
          room floor object keeps its place but shows 'Terrace soil'; a slim 'Stone threshold' kerb (8 cm) edges the deck.
  LAYOUT  loose furniture on the smaller deck, ONE ROW facing the river: the jhoola 0.30 m north of where v7 put it (1.36 m clear of the
          Living slider, 1.57 m of deck in front of its seat), the rug (7 % smaller) between its posts, the floor cushion centred at its foot;
          the two armchairs at the deck's edge east of it, the chowki + urli as a side table in the nook at the bar's end; the bar stools
          0.40 m further north along the counter; the hurricane lamp beside the tulsi planter, which stays in its corner.
          Walking lines (asserted on a 2.5 cm obstacle grid, deck edge = boundary): Family Lounge door <-> Living door <-> bar, all >= 0.80.
  GARDEN  lawn (thatch base + grass blades built here, no imported asset) on the south and east strips, bark-mulch beds with soft edges
          behind the bar, round the column and along the east rim, existing drift plants duplicated with linked mesh data, a stone margin
          along the Bedroom-3 wall.
  ROOF    the deck is covered: slab over the deck rect (soffit 2.90 like 'Ceilings', top 3.02, 'Ceiling flat white') with a 0.23 x 0.50
          edge beam (soffit 2.40 = the door-head line) along the open south and east edges, two 2700 K recessed downlights built like the
          bathroom downlights.  flag ROOF_TIE_BEAM: the east edge beam runs on 0.94 m to the 74 x 74 column, which stands on the line of
          the deck's east edge in the drawing (the roof corner is then carried; 0.22 m2 of beam over 26 m2 of garden).  No timber.
  WBALC   the tile 'bed cover' over the two end gardens render-hidden (tile only on 1.00 x 10.26 m), end gardens mulched and planted
          (linked duplicates), stone kerb at both ends; roof slab + edge beam over the tiled strip only (ASSUMPTION).
          flag WB_MOUNDS_TO_STRIP: the flat mulch mounds that spread 20-35 cm over the tile are pulled back to the 45 cm planter strip (the
          tile then reads 1.00 m wide) and in from the parapet's outer face, which they pierced; flag WB_PLANTS_IN_PARAPET: the drift plants
          whose leaves reached up to 22 cm past that outer face are scaled down in plan about their east edge to stop inside it.  The four teak chairs are NOT moved
          (flag WB_CHAIRS_ON_TILE, off: it leaves a 0.43 m passage); the two side tables are set down on the tile (they hung 20 mm).
  MBALC   roof slab + edge beam over the master balcony (ASSUMPTION: a recessed balcony under the floor above).
Rules kept: nothing is deleted (an object is at most render- + viewport-hidden); every object created is named 'v8_deckplan ...'
(collection 'v8_deckplan', prop v8_deckplan_built) and rebuilt on every run; every edited object keeps its ORIGINAL state in the custom
property 'v8_deckplan_orig' (written on the first run only) and the edit is recomputed from that original, so a second apply() is a
no-op (asserted); an object an earlier revision edited and this one does not is put back to that original.  Nothing indoors is touched
(asserted).  Checks are asserted and logged to mods/v8_deck_plan.json."""
import bpy, bmesh, math, os, sys, json
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)

PFX, COLL = 'v8_deckplan ', 'v8_deckplan'
BUILT, ORIG = 'v8_deckplan_built', 'v8_deckplan_orig'
LOGF = os.path.join(_HERE, 'v8_deck_plan.json')
FLAGS = dict(GARDEN_PLANTS=True, ROOF_TIE_BEAM=True, WB_MOUNDS_TO_STRIP=True, WB_PLANTS_IN_PARAPET=True, WB_CHAIRS_ON_TILE=False)
LOG = {}
TOUCHED = set()          # names of pre-existing objects this module edits (excluded from the nothing-else-changed check)

# ------------------------------------------------------------------------------------------------ the drawing, in scene metres
DRAWING = {
    'source': 'plans/working-drawing.pdf (WD-04), vector paths, 8.4813 cm per pt (511 cm = 60.25 pt)',
    'deck_timber_outline_cm': dict(width=511.0, depth_from_FD3_outer_line=360.0, note='black outline x 141.653..201.899 pt at y 178.067 pt; '
                                   'east edge y 135.621..178.067 pt; timber hatch lines y 135.618..178.067 pt'),
    'deck_dimension_strings_cm': {'511': 'timber width', '350': 'from the south face of the 30 cm shaft piers (y 136.801 pt, 10 cm proud of the FD3 outer '
                                  'line) to the timber edge', '98': 'timber edge to the north face of the 75 x 75 column (y 189.622 pt)'},
    'scene_vs_drawing': 'wall face y -0.6925 -> column north face y -5.23 is 4.5375 m in the shell, 4.58 m on the drawing (shell 4.25 cm short): with the timber '
                        '3.60 from the wall face the strip to the column is 0.9375 m (drawing 0.98)',
    'west_balcony_chain_cm': dict(drawing='431 + 513 + 15 + 518 + 225 = 1702 (tile 513 + 15 + 518 = 1046, width 100, planter strip 45)',
                                  scene='431 + 1026 + 235 = 1692 (tile 10.26 m, width 1.00, planter strip 0.45)', deviation='tile -20 cm, south end garden +10 cm: shell (10 cm partitions), not changed here'),
    'master_balcony_cm': dict(drawing='120 x 240 outer, 110 x 220 clear', scene='slab 123.2 x 236, tile 116 x 232'),
}
WALL_N = -0.6925                                           # outer face of the Living wall = the drawing's FD3 outer line (the slider sill ends 2.6 cm in front of it)
DECK_DEPTH = 3.60                                          # drawn timber outline, from that wall face
DECK = (1.231, round(WALL_N - DECK_DEPTH, 4), 6.341, -0.7125)   # x0, y0, x1, y1 of the boards (5.11 wide; y1 = the slider line, 2 cm in front of the wall face)
X_SILL, Y_SILL = 1.257, -0.719                             # deck-side edges of the Family Lounge / Living slider sills
TERRACE = [(1.231, DECK[1]), (6.341, DECK[1]), (6.341, -0.5125), (9.551, -0.5125), (9.551, -5.06), (9.431, -5.513), (9.049, -5.863),
           (8.548, -6.023), (1.231, -6.023)]              # garden outline (the old floor outline minus the deck; SE corner = 3 chamfers)
Z_FLOOR, Z_TOP = -0.02, -0.019                             # room floor object / finished deck + lawn level (as the old bed cover)
Z_SOFFIT, Z_ROOF, BEAM_W, Z_HEAD = 2.90, 3.02, 0.23, 2.40
KERB_W, Z_KERB = 0.08, -0.005
WB_TILE = (-9.069, -5.4625, -8.069, 4.7975)                # 1.00 x 10.26 (shell; drawing 10.46)
WB_ALL = (-9.519, -7.8125, -8.069, 9.1075)
WB_PAR_OUT, WB_PAR_IN_STOP = -9.639, -9.630                # outer face of the west parapet ('Walls') / where squeezed drift plants stop
MB_SLAB = (1.231, -9.2725, 2.4626, -6.9125)
ROOM = 'Deck & Terrace Garden'; R = ROOM + ' – '
FLOOR, COVER = 'Floor ' + ROOM, 'v8_decor ' + ROOM + ' bed cover'
WB_FLOOR, WB_COVER = 'Floor West Balcony', 'v8_decor West Balcony bed cover'
COLUMN = 'v8_wallfix M6d structural column 74 x 74 in the terrace'


def log(*a): print('[v8_deck_plan]', *a, flush=True)


def note(fid, msg):
    LOG['fixes'].setdefault(fid, {'done': [], 'checks': {}})['done'].append(msg)


def check(fid, name, ok, value):
    LOG['fixes'].setdefault(fid, {'done': [], 'checks': {}})['checks'][name] = dict(ok=bool(ok), value=value)


# ------------------------------------------------------------------------------------------------ helpers
def O(name, required=True):
    o = bpy.data.objects.get(name)
    assert o or not required, f'missing object {name!r}'
    return o


def MAT(name):
    m = bpy.data.materials.get(name); assert m, f'missing material {name!r}'; return m


def _coll():
    c = bpy.data.collections.get(COLL)
    if not c:
        c = bpy.data.collections.new(COLL); bpy.context.scene.collection.children.link(c)
    return c


def own(o):
    for u in list(o.users_collection): u.objects.unlink(o)
    _coll().objects.link(o); o[BUILT] = 1; LOG['created'].append(o.name); return o


def clear():
    n = 0
    for o in list(bpy.data.objects):
        if o.get(BUILT):
            me = o.data if o.type == 'MESH' else None
            bpy.data.objects.remove(o, do_unlink=True); n += 1
            if me is not None and me.users == 0: bpy.data.meshes.remove(me)
    for L in list(bpy.data.lights):
        if L.users == 0 and L.name.startswith(PFX): bpy.data.lights.remove(L)
    return n


def r3(v): return [round(float(x), 4) for x in v]


def wbb(o):
    P = np.array([list(o.matrix_world @ Vector(c)) for c in o.bound_box]); return P.min(0), P.max(0)


def group(root):
    return [root] + list(root.children_recursive)


def gbb(root, pred=None):
    """world bbox of the mesh objects of a group (root + children)"""
    L = [o for o in group(root) if o.type == 'MESH' and (pred is None or pred(o))]
    P = np.array([list(o.matrix_world @ Vector(c)) for o in L for c in o.bound_box]); return P.min(0), P.max(0)


def orig(o, key, cur):
    """original value of `key` on object o (stored on the first run, JSON)"""
    d = json.loads(o.get(ORIG, '{}'))
    if key not in d:
        d[key] = cur; o[ORIG] = json.dumps(d)
    TOUCHED.add(o.name)
    return d[key]


def _mat_list(M): return [v for r in M for v in r]
def _list_mat(L): return Matrix([L[i * 4:(i + 1) * 4] for i in range(4)])


def move_world(o, delta=(0, 0, 0), pre=None):
    """o.matrix_world = T(delta) @ pre @ ORIGINAL matrix_world  (idempotent); children follow and are marked as touched"""
    M0 = _list_mat(orig(o, 'matrix_world', _mat_list(o.matrix_world)))
    M = Matrix.Translation(Vector(delta))
    if pre is not None: M = M @ pre
    o.matrix_world = M @ M0
    for c in o.children_recursive: TOUCHED.add(c.name)
    return o


def place(root, lo_xy=None, delta=None, dz=0.0):
    """move a group so that its ORIGINAL mesh bbox minimum lands on lo_xy (or by delta); returns (delta, lo, hi) after the move"""
    move_world(root); bpy.context.view_layer.update()
    lo, hi = gbb(root)
    d = Vector((lo_xy[0] - lo[0], lo_xy[1] - lo[1], dz)) if lo_xy is not None else Vector((delta[0], delta[1], dz))
    move_world(root, d); bpy.context.view_layer.update()
    lo, hi = gbb(root)
    return d, lo, hi


def set_slot(o, i, m):
    """object-level material override of slot i (keeps the mesh untouched); original recorded"""
    sl = o.material_slots[i]
    orig(o, f'slot{i}', [sl.link, sl.material.name if sl.material else None])
    if sl.link != 'OBJECT': sl.link = 'OBJECT'
    if sl.material != m: sl.material = m


def hide(o, flag=True):
    orig(o, 'hide_render', o.hide_render); orig(o, 'hide_viewport', o.hide_viewport)
    o.hide_render = flag; o.hide_viewport = flag


def principled(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')


def box_obj(name, lo, hi, m):
    lo, hi = Vector(lo), Vector(hi); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=hi - lo, verts=bm.verts); bmesh.ops.translate(bm, vec=(lo + hi) / 2, verts=bm.verts)
    me = bpy.data.meshes.new(PFX + name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    o = bpy.data.objects.new(PFX + name, me); own(o); return o


def poly_obj(name, pts, z, m, z_bottom=None):
    """flat n-gon at z (world-xy UVs like the room floors: u = x, v = 1 - y); with z_bottom it gets a skirt down to z_bottom"""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    top = [bm.verts.new((x, y, z)) for x, y in pts]
    f = bm.faces.new(top); f.normal_update()
    if f.normal.z < 0: f.normal_flip()
    if z_bottom is not None:
        bot = [bm.verts.new((x, y, z_bottom)) for x, y in pts]; n = len(pts)
        for i in range(n): bm.faces.new([top[i], top[(i + 1) % n], bot[(i + 1) % n], bot[i]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if f.normal.z < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    for g in bm.faces:
        for l in g.loops: l[uv].uv = (l.vert.co.x, 1.0 - l.vert.co.y)
    bmesh.ops.triangulate(bm, faces=[g for g in bm.faces if len(g.verts) > 4])
    me = bpy.data.meshes.new(PFX + name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    o = bpy.data.objects.new(PFX + name, me); own(o); return o


def in_poly(P, poly):
    """vectorised point-in-polygon (P: n x 2)"""
    x, y = P[:, 0], P[:, 1]; inside = np.zeros(len(P), bool); n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]; x1, y1 = poly[(i + 1) % n]
        c = ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0 + 1e-30) + x0)
        inside ^= c
    return inside


def poly_area(poly):
    a = 0.0
    for i in range(len(poly)):
        x0, y0 = poly[i]; x1, y1 = poly[(i + 1) % len(poly)]; a += x0 * y1 - x1 * y0
    return abs(a) / 2


def visible_meshes(region=None, zmin=None):
    """render-visible mesh objects (optionally: world bbox overlapping region (x0,y0,x1,y1) / reaching above zmin)"""
    vl = bpy.context.view_layer.objects
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render or o.name not in vl: continue
        if region is not None or zmin is not None:
            lo, hi = wbb(o)
            if region is not None and (hi[0] < region[0] or lo[0] > region[2] or hi[1] < region[1] or lo[1] > region[3]): continue
            if zmin is not None and hi[2] < zmin: continue
        yield o


def up_faces(matname, region):
    """upward faces carrying material `matname` (effective slot material) on render-visible objects: [(object, xmin, ymin, xmax, ymax, area)]"""
    out = []
    for o in visible_meshes(region):
        idx = [i for i, s in enumerate(o.material_slots) if s.material and s.material.name == matname]
        if not idx: continue
        M = o.matrix_world; R3 = M.to_3x3()
        for p in o.data.polygons:
            if p.material_index not in idx or (R3 @ p.normal).z < 0.5: continue
            V = [M @ o.data.vertices[i].co for i in p.vertices]
            xs = [v.x for v in V]; ys = [v.y for v in V]
            if max(xs) < region[0] or min(xs) > region[2] or max(ys) < region[1] or min(ys) > region[3]: continue
            out.append((o.name, min(xs), min(ys), max(xs), max(ys), p.area))
    return out


def _match(name, pats):
    return any(name == a or (a.endswith('*') and name.startswith(a[:-1])) for a in pats)


def bvh_world(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    V = [o.matrix_world @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F, all_triangles=False, epsilon=0.0)


def collisions(objs, allowed=()):
    """names of render-visible meshes (not in objs, not allowed) whose surface intersects a mesh of objs"""
    own_names = {o.name for o in objs}; hit = {}
    cache = {}
    for o in objs:
        if o.type != 'MESH': continue
        lo, hi = wbb(o); b = None
        for q in visible_meshes((lo[0], lo[1], hi[0], hi[1])):
            if q.name in own_names or _match(q.name, allowed): continue
            ql, qh = wbb(q)
            if qh[2] < lo[2] or ql[2] > hi[2]: continue
            if b is None: b = bvh_world(o)
            if q.name not in cache: cache[q.name] = bvh_world(q)
            if b.overlap(cache[q.name]): hit.setdefault(o.name, []).append(q.name)
    return hit


def free_rect(rect, zmax=2.0, ignore=()):
    """render-visible meshes whose bbox enters the plan rectangle below zmax (flat things under 3 cm and `ignore` prefixes skipped)"""
    out = []
    for o in visible_meshes(rect):
        if _match(o.name, ignore): continue
        lo, hi = wbb(o)
        ox = min(hi[0], rect[2]) - max(lo[0], rect[0]); oy = min(hi[1], rect[3]) - max(lo[1], rect[1])
        if ox <= 0.004 or oy <= 0.004 or lo[2] > zmax or hi[2] < 0.03: continue
        out.append(o.name)
    return out


def snapshot():
    S = {}
    for o in bpy.data.objects:
        S[o.name] = (tuple(round(v, 6) for r in o.matrix_world for v in r), o.hide_render, o.parent.name if o.parent else None,
                     o.data.name if o.data else None, tuple(s.material.name if s.material else '' for s in getattr(o, 'material_slots', [])),
                     round(o.data.energy, 4) if o.type == 'LIGHT' else None)
    S['__counts__'] = (len(bpy.data.objects), len(bpy.data.meshes), len(bpy.data.lights))
    return S


def room_of(o):
    return o.users_collection[0].name if o.users_collection else ''



def chaikin(pts, n=2):
    """corner-cutting smoothing of an open polyline (end points kept): soft bed edges"""
    P = [tuple(p) for p in pts]
    for _ in range(n):
        Q = [P[0]]
        for a, b in zip(P[:-1], P[1:]):
            Q.append((0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1])); Q.append((0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]))
        Q.append(P[-1]); P = Q
    return P


def restore(o):
    """a pre-existing object back to the ORIGINAL state stored in its ORIG prop (an edit of an earlier revision that this one does not make)"""
    d = json.loads(o.get(ORIG, '{}'))
    if 'matrix_world' in d: o.matrix_world = _list_mat(d['matrix_world'])
    if 'hide_render' in d: o.hide_render = d['hide_render']
    if 'hide_viewport' in d: o.hide_viewport = d['hide_viewport']
    for k, v in d.items():
        if not k.startswith('slot'): continue
        sl = o.material_slots[int(k[4:])]
        if sl.link != v[0]: sl.link = v[0]
        if v[0] == 'OBJECT': sl.material = bpy.data.materials.get(v[1]) if v[1] else None


def tri_world(o):
    """world-space triangles of the evaluated mesh, (n, 3, 3)"""
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles(); nt = len(me.loop_triangles)
    if not nt: oe.to_mesh_clear(); return np.zeros((0, 3, 3))
    V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
    T = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get('vertices', T); T = T.reshape(-1, 3); oe.to_mesh_clear()
    M = np.array(o.matrix_world); Vw = V @ M[:3, :3].T + M[:3, 3]
    return Vw[T]


def surface_points(o, step, box):
    """points on the surface of o (about three per step x step, plus the vertices) inside box = (x0, y0, z0, x1, y1, z1)"""
    T = tri_world(o)
    if not len(T): return np.zeros((0, 3))
    lo, hi = T.min(1), T.max(1)
    T = T[(hi[:, 0] >= box[0]) & (lo[:, 0] <= box[3]) & (hi[:, 1] >= box[1]) & (lo[:, 1] <= box[4]) & (hi[:, 2] >= box[2]) & (lo[:, 2] <= box[5])]
    if not len(T): return np.zeros((0, 3))
    A, B, C = T[:, 0], T[:, 1], T[:, 2]; ar = np.linalg.norm(np.cross(B - A, C - A), axis=1) / 2
    n = np.clip(np.ceil(ar / (step * step) * 3).astype(int), 1, 20000)
    rng = np.random.default_rng(5); idx = np.repeat(np.arange(len(T)), n); u = rng.random((len(idx), 2)); f = u.sum(1) > 1; u[f] = 1 - u[f]
    P = np.concatenate([A[idx] + u[:, :1] * (B[idx] - A[idx]) + u[:, 1:] * (C[idx] - A[idx]), A, B, C])
    return P[(P[:, 0] >= box[0]) & (P[:, 0] <= box[3]) & (P[:, 1] >= box[1]) & (P[:, 1] <= box[4]) & (P[:, 2] >= box[2]) & (P[:, 2] <= box[5])]


def occupancy(rect, res, z0, z1, ignore=()):
    """plan occupancy grid of rect (x0, y0, x1, y1): True where a render-visible mesh has surface between z0 and z1; {object: cells}"""
    nx = int(round((rect[2] - rect[0]) / res)); ny = int(round((rect[3] - rect[1]) / res)); G = np.zeros((nx, ny), bool); who = {}
    for o in visible_meshes(rect):
        if _match(o.name, ignore): continue
        lo, hi = wbb(o)
        if hi[2] < z0 or lo[2] > z1: continue
        P = surface_points(o, res, (rect[0], rect[1], z0, rect[2], rect[3], z1))
        if not len(P): continue
        i = np.clip(((P[:, 0] - rect[0]) / res).astype(int), 0, nx - 1); j = np.clip(((P[:, 1] - rect[1]) / res).astype(int), 0, ny - 1)
        G[i, j] = True; who[o.name] = int(len(np.unique(i * ny + j)))
    return G, who


def clearance(G, res, closed=True):
    """clearance (m) of every free cell centre to the nearest occupied cell (and to the rect boundary when closed), conservative by 0.71 cell"""
    from scipy import ndimage as ndi
    F = np.pad(~G, 1, constant_values=not closed)
    return (ndi.distance_transform_edt(F)[1:-1, 1:-1] - 0.71) * res


def widest(D, rect, res, zone_a, zone_b):
    """widest walker (m, = 2 x clearance) that gets from zone_a(r) to zone_b(r) (functions radius -> (x0, y0, x1, y1)) over cells of clearance >= r"""
    from scipy import ndimage as ndi
    nx, ny = D.shape; X = rect[0] + (np.arange(nx) + 0.5) * res; Y = rect[1] + (np.arange(ny) + 0.5) * res
    def cells(z): return ((X >= z[0]) & (X <= z[2]))[:, None] & ((Y >= z[1]) & (Y <= z[3]))[None, :]
    lo, hi = 0.0, 1.2
    for _ in range(11):
        r = (lo + hi) / 2; ok = D >= r; lab, n = ndi.label(ok)
        a = set(np.unique(lab[cells(zone_a(r)) & ok]).tolist()) - {0}; b = set(np.unique(lab[cells(zone_b(r)) & ok]).tolist()) - {0}
        if a & b: lo = r
        else: hi = r
    return round(2 * lo, 3)


# ------------------------------------------------------------------------------------------------ materials made here (no imported asset)
def lawn_materials():
    th = bpy.data.materials.get(PFX + 'lawn thatch')
    if not th:
        th = bpy.data.materials.new(PFX + 'lawn thatch'); th.use_nodes = True; nt = th.node_tree; p = principled(th)
        p.inputs['Roughness'].default_value = 0.95
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 9.0; n.inputs['Detail'].default_value = 6.0
        g = nt.nodes.new('ShaderNodeNewGeometry'); nt.links.new(g.outputs['Position'], n.inputs['Vector'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        mx.inputs['A'].default_value = (0.020, 0.040, 0.010, 1); mx.inputs['B'].default_value = (0.045, 0.060, 0.018, 1)
        nt.links.new(n.outputs['Fac'], mx.inputs['Factor']); nt.links.new(mx.outputs['Result'], p.inputs['Base Color'])
    gr = bpy.data.materials.get(PFX + 'lawn grass')
    if not gr:
        gr = bpy.data.materials.new(PFX + 'lawn grass'); gr.use_nodes = True; nt = gr.node_tree; p = principled(gr)
        p.inputs['Roughness'].default_value = 0.55
        a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'Col'
        nt.links.new(a.outputs['Color'], p.inputs['Base Color'])
        try: p.inputs['Specular IOR Level'].default_value = 0.25
        except Exception: pass
    return th, gr


def lawn_blades(name, poly, keep_fn, density=11500, seed=13):
    """grass: one lean triangle per blade, 30-85 mm, scattered inside `poly` where keep_fn(xy) is True for the root AND the tip of the blade
    (no blade leans into a kerb, a planter or a sill); density, height and colour vary in soft patches so that it does not read as turf"""
    rng = np.random.default_rng(seed)
    xs = [p[0] for p in poly]; ys = [p[1] for p in poly]; x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    n = int((x1 - x0) * (y1 - y0) * density)
    P = np.column_stack([rng.uniform(x0, x1, n), rng.uniform(y0, y1, n)])
    wave = 0.5 + 0.5 * np.sin(P[:, 0] * 7.3 + 1.7 * np.sin(P[:, 1] * 5.1)) * np.sin(P[:, 1] * 6.1 + 1.3 * np.sin(P[:, 0] * 4.3))        # clumps, about 0.9 m
    patch = 0.5 + 0.25 * np.sin(P[:, 0] * 1.9 + 2.1 * np.sin(P[:, 1] * 1.3 + 0.7)) + 0.25 * np.sin(P[:, 1] * 2.3 + 1.1 + 1.5 * np.sin(P[:, 0] * 0.9))   # patches, about 3 m
    h = rng.uniform(0.030, 0.070, n) * (0.80 + 0.35 * wave) * (0.85 + 0.30 * patch); w = rng.uniform(0.005, 0.009, n)
    phi = rng.uniform(0, 2 * math.pi, n); psi = rng.uniform(0, 2 * math.pi, n); lean = rng.uniform(0.05, 0.60, n)
    dx, dy = np.cos(phi) * w / 2, np.sin(phi) * w / 2
    T = np.column_stack([P[:, 0] + np.cos(psi) * lean * h, P[:, 1] + np.sin(psi) * lean * h])
    keep = in_poly(P, poly) & in_poly(T, poly) & keep_fn(P) & keep_fn(T) & (rng.random(n) < 0.66 + 0.34 * wave)
    P, T, h, w, dx, dy, lean, wave, patch = P[keep], T[keep], h[keep], w[keep], dx[keep], dy[keep], lean[keep], wave[keep], patch[keep]; n = len(P)
    co = np.empty((n, 3, 3), np.float32)
    co[:, 0] = np.column_stack([P[:, 0] - dx, P[:, 1] - dy, np.full(n, Z_TOP - 0.002)])
    co[:, 1] = np.column_stack([P[:, 0] + dx, P[:, 1] + dy, np.full(n, Z_TOP - 0.002)])
    co[:, 2] = np.column_stack([T[:, 0], T[:, 1], Z_TOP + h * np.sqrt(1 - (lean * 0.8) ** 2)])
    # colour: dark base, green tip between a deep and a fresh green, brighter / duller in patches, some dry straw blades
    t = rng.random(n)[:, None]
    tip = (1 - t) * np.array([0.060, 0.150, 0.026]) + t * np.array([0.125, 0.215, 0.050])
    tip = tip * (0.78 + 0.40 * patch[:, None])
    dry = (rng.random(n) < 0.05 + 0.10 * (1 - patch))[:, None]; tip = np.where(dry, 0.45 * tip + 0.55 * np.array([0.230, 0.215, 0.090]), tip)
    base = tip * 0.42
    col = np.ones((n, 3, 4), np.float32); col[:, 0, :3] = base; col[:, 1, :3] = base; col[:, 2, :3] = tip
    me = bpy.data.meshes.new(PFX + name)
    me.vertices.add(n * 3); me.vertices.foreach_set('co', co.ravel())
    me.loops.add(n * 3); me.loops.foreach_set('vertex_index', np.arange(n * 3, dtype=np.int32))
    me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32))
    try: me.polygons.foreach_set('loop_total', np.full(n, 3, dtype=np.int32))
    except Exception: pass
    ca = me.color_attributes.new(name='Col', type='FLOAT_COLOR', domain='POINT'); ca.data.foreach_set('color', col.ravel())
    me.update(calc_edges=True); me.validate()
    o = bpy.data.objects.new(PFX + name, me); own(o); return o, n


def dup_plant(name, template, xy, rot=0.0, k=1.0, z=Z_TOP - 0.004):
    """linked-data duplicate of an existing drift plant (root empty + mesh child, or a mesh) with its base at xy"""
    t = O(template); src = t if t.type == 'MESH' else next(c for c in t.children if c.type == 'MESH')
    d = json.loads(t.get(ORIG, '{}'))            # a template this module also edits (WB_PLANTS_IN_PARAPET): use its stored ORIGINAL matrix, exactly
    Mt = _list_mat(d['matrix_world']) if 'matrix_world' in d else t.matrix_world.copy()
    Ms = Mt if src is t else Mt @ src.matrix_parent_inverse @ src.matrix_basis
    p0 = Mt.translation.copy()
    M = Matrix.Translation((xy[0], xy[1], z)) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Diagonal((k, k, k, 1)) @ Matrix.Translation(-p0) @ Ms
    o = bpy.data.objects.new(PFX + name, src.data); o.matrix_world = M
    for i, s in enumerate(src.material_slots):
        if s.link == 'OBJECT': o.material_slots[i].link = 'OBJECT'; o.material_slots[i].material = s.material
    own(o)
    return o


# ================================================================================================ fixes
FIXES = []
def fix(*ids):
    def deco(f): FIXES.append((ids, f)); return f
    return deco


# ------------------------------------------------------------------------------------------------ DECK: boards only on 5.11 x 3.60, kerb
@fix('DECK')
def f_deck():
    fid = 'DECK'; x0, y0, x1, y1 = DECK
    fl, cov = O(FLOOR), O(COVER)
    deck_mat = MAT('PBR Floor deck'); soil = MAT('Terrace soil'); stone = MAT('Stone threshold')
    hide(cov, True)
    note(fid, f"'{COVER}' (timber boards laid over x 1.23..8.75, y -5.22..-0.51) render- and viewport-hidden")
    for i, s in enumerate(fl.material_slots):
        name0 = json.loads(fl.get(ORIG, '{}')).get(f'slot{i}', [None, s.material.name if s.material else None])[1]
        if name0 == 'PBR Floor deck': set_slot(fl, i, soil)
    note(fid, f"'{FLOOR}' (the room floor, all 'PBR Floor deck' out to x 9.55 / y -6.02, z {Z_FLOOR}) stays in place and visible; its slot is "
              "overridden at object level to 'Terrace soil' (the garden's sub-base, under the lawn and the mulch)")
    b = poly_obj('deck boards', [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], Z_TOP, deck_mat)
    note(fid, f"'{b.name}': timber deck x {x0}..{x1}, y {y0}..{y1}, z {Z_TOP}, 'PBR Floor deck', boards north-south as drawn (world UVs of the old floor): "
              f"5.11 m wide, south edge {DECK_DEPTH:.2f} m from the Living wall's outer face (y {WALL_N}) = the drawn timber outline; r1 had it at y -4.2125")
    # kerb outside the deck rect: south edge and the east edge (it runs under the bar's fluted back / worktop overhang: z <= -0.005 < 0.12)
    ks = box_obj('deck kerb south', (X_SILL + 0.001, y0 - KERB_W, -0.034), (x1 + 0.0005 + KERB_W, y0, Z_KERB), stone)
    ke = box_obj('deck kerb east', (x1 + 0.0005, y0, -0.034), (x1 + 0.0005 + KERB_W, WALL_N, Z_KERB), stone)
    note(fid, f"'{ks.name}' / '{ke.name}': {KERB_W * 100:.0f} cm 'Stone threshold' kerb (the stone of the slider sills), top {Z_KERB} = 14 mm proud of the boards, "
              f"south x {X_SILL + 0.001:.3f}..{x1 + KERB_W:.3f} at y {y0 - KERB_W:.4f}..{y0}, east at x {x1:.3f}..{x1 + KERB_W:.3f} up to the stone margin along the Bedroom-3 wall")
    bpy.context.view_layer.update()
    F = up_faces('PBR Floor deck', (0.9, -6.3, 9.8, -0.3))
    bb = [min(f[1] for f in F), min(f[2] for f in F), max(f[3] for f in F), max(f[4] for f in F)] if F else None
    area = sum(f[5] for f in F); want = 5.11 * (y1 - y0)
    check(fid, 'decking_footprint==deck_rect(2cm)', bool(F) and max(abs(a - c) for a, c in zip(bb, DECK)) <= 0.02 and abs(area - want) < 0.05,
          dict(bbox=r3(bb) if bb else None, area_m2=round(area, 3), want=list(DECK), want_area=round(want, 3), objects=sorted({f[0] for f in F})))
    out = [f[0] for f in F if f[1] < x0 - 0.02 or f[2] < y0 - 0.02 or f[3] > x1 + 0.02 or f[4] > y1 + 0.02]
    check(fid, 'no_decking_outside_deck_rect', not out, sorted(set(out)))
    lo, hi = wbb(b); col_n = max(float(wbb(o)[1][1]) for o in bpy.data.objects if o.name.startswith(COLUMN))
    v = dict(width=round(float(hi[0] - lo[0]), 4), timber_edge_from_wall_face=round(float(WALL_N - lo[1]), 4), visible_boards_from_slider_line=round(float(hi[1] - lo[1]), 4),
             drawing=dict(width=5.11, timber_edge_from_wall_face=3.60, dimension_string_350_from_shaft_pier_face=round(float(WALL_N - 0.10 - lo[1]), 4)),
             strip_to_column=round(float(lo[1] - col_n), 4), drawing_strip_to_column=0.98)
    check(fid, 'deck_timber_511_wide_360_from_wall_face', abs(v['width'] - 5.11) < 1e-4 and abs(v['timber_edge_from_wall_face'] - 3.60) < 1e-4, v)


# ------------------------------------------------------------------------------------------------ LAYOUT: loose furniture on the smaller deck
JHOOLA_DY = 0.30                                 # jhoola: same x, 0.30 m north of its v7 place
RUG_K = 0.93                                     # the rug 7 % smaller: it then lies between the jhoola posts (1.886 m apart)
ARM_X, ARM_FRONT = (3.74, 4.72), 0.06            # armchairs: west edges, fronts 6 cm inside the deck edge
CHOWKI_X, LAMP_XY, STOOL_DY = 5.66, (2.03, -1.22), 0.40
DOOR_LOUNGE = (DECK[1], -3.181)                  # y range of the Family Lounge slider's open half that is on the deck (it runs on to y -5.32 over the garden)
DOOR_LIVING = (2.936, 4.442)                     # x range of the Living slider's open half
WALK = (X_SILL + 0.005, DECK[1], DECK[2], Y_SILL - 0.003)      # the walkable deck (sills to the open edges)
CAM_WALK = [(1.024, -4.281), (1.547, -4.262), (1.924, -4.223), (2.045, -4.202), (2.351, -4.111), (2.854, -3.871), (3.089, -3.748)]   # walkthrough frames 2188..2261 (scene/campath.py)
CAM_PANO = (4.4, -2.1)                           # pano 'deck' (model3d/site/manifest.json on apartment-13c; the a2d worktree still lists the old (3.4, -2.6))
SUPPORT = [PFX + 'deck boards', R + 'Rug #153_body', R + 'Rug #153_fringe', FLOOR]     # FLOOR: the old floor face 1 mm under the boards (the rug's underside lies on it)
@fix('LAYOUT')
def f_layout():
    """The deck shrinks from about 7.5 x 4.7 to 5.11 x 3.60 m: the armchairs, the chowki, the south end of the rug and the hurricane lamp stood
    on what is garden now.  The FD3 sliders open on their south half (Family Lounge: y -5.32..-3.18, of which y -4.29..-3.18 is on the deck) and
    their east half (Living: x 2.94..4.44).  Two rows (view <- armchairs <- jhoola, as v7 had it) do not fit in 3.6 m without putting the
    jhoola against the Living slider, so the seats stand in ONE row along the open edge, all facing south to the river."""
    fid = 'LAYOUT'; x0, y0, x1, y1 = DECK; moved = {}
    def rec(label, root, d, lo, hi):
        moved[label] = dict(object=root.name, delta=r3(d), bbox=r3(lo) + r3(hi))
        note(fid, f"{label}: '{root.name}' moved by ({d[0]:+.3f}, {d[1]:+.3f}, {d[2]:+.4f}) -> x {lo[0]:.3f}..{hi[0]:.3f}, y {lo[1]:.3f}..{hi[1]:.3f}, z {lo[2]:.3f}..{hi[2]:.3f}")
    jh = O(R + 'Jhoola swing #154'); a1 = O(R + 'Armchair #155'); a2 = O(R + 'Armchair #156'); rug = O(R + 'Rug #153')
    urli = O(R + 'Urli #158'); tulsi = O(R + 'Tulsi planter #171'); chowki = O('v8_decor Deck carved teak chowki')
    cush = O('v8_decor Deck saffron floor cushion'); lamp = O('v8_decor Deck brass hurricane lamp'); flame = O('v8_decor Deck brass hurricane lamp flame')
    s1 = O(R + 'Bar stool 1'); s2 = O(R + 'Bar stool 2')
    # jhoola: same x, JHOOLA_DY north, posts down onto the boards (they stood 9 mm above the old floor)
    move_world(jh); bpy.context.view_layer.update(); lo, hi = gbb(jh)
    rec('jhoola', jh, *place(jh, delta=(0.0, JHOOLA_DY), dz=Z_TOP - lo[2]))
    post = lambda o: 'post' in o.name and 'arm' not in o.name
    plo, phi = gbb(jh, post); jx = float(plo[0] + phi[0]) / 2
    pw = max(float(wbb(o)[1][0]) for o in group(jh) if o.type == 'MESH' and post(o) and wbb(o)[1][0] < jx)       # west post, east face
    pe = min(float(wbb(o)[0][0]) for o in group(jh) if o.type == 'MESH' and post(o) and wbb(o)[0][0] > jx)       # east post, west face
    slo, shi = gbb(jh, lambda o: o.name.endswith('seat'))
    # rug: RUG_K smaller, centred on the jhoola between its posts, from 8 cm inside the deck edge to under the seat
    move_world(rug); bpy.context.view_layer.update(); rlo, rhi = gbb(rug); c = Vector(((rlo[0] + rhi[0]) / 2, (rlo[1] + rhi[1]) / 2, rlo[2]))
    S = Matrix.Translation(c) @ Matrix.Diagonal((RUG_K, RUG_K, RUG_K, 1)) @ Matrix.Translation(-c)
    d = Vector((jx - c.x, (y0 + 0.08) - (c.y - (c.y - rlo[1]) * RUG_K), Z_FLOOR - rlo[2])); move_world(rug, d, pre=S); bpy.context.view_layer.update()
    rlo, rhi = gbb(rug); rec('rug', rug, d, rlo, rhi); note(fid, f'rug scaled x {RUG_K} about its centre (it was 1.967 m wide, the posts stand 1.886 m apart)')
    rug_top = float(wbb(O(R + 'Rug #153_body'))[1][2])
    # armchairs: side by side at the open south edge, east of the jhoola, facing south (their shallow V kept), on the boards
    for label, a, x in (('armchair 155', a1, ARM_X[0]), ('armchair 156', a2, ARM_X[1])):
        move_world(a); bpy.context.view_layer.update(); lo, hi = gbb(a)
        rec(label, a, *place(a, lo_xy=(x, y0 + ARM_FRONT), dz=Z_TOP - lo[2]))
    # chowki (+ urli on it): side table east of the armchairs, in the nook between the bar's south end and the kerb
    move_world(chowki); bpy.context.view_layer.update(); lo, hi = wbb(chowki)
    d = Vector((CHOWKI_X - lo[0], y0 + 0.03 - lo[1], Z_TOP - lo[2])); move_world(chowki, d); move_world(urli, d); bpy.context.view_layer.update()
    rec('chowki', chowki, d, *wbb(chowki)); rec('urli', urli, d, *gbb(urli))
    # floor cushion: on the rug at the foot of the jhoola, centred on it (10 cm in front of the seat edge, under its swing: the seat hangs at 0.41, the cushion
    # is 0.16 high); centred, it leaves 1.0 m between it and the west armchair for the way from the Family Lounge door to the Living door and the bar
    move_world(cush); bpy.context.view_layer.update(); lo, hi = wbb(cush)
    d = Vector((jx - (hi[0] - lo[0]) / 2 - lo[0], float(slo[1]) - 0.10 - hi[1], rug_top - lo[2])); move_world(cush, d); bpy.context.view_layer.update(); rec('floor cushion', cush, d, *wbb(cush))
    # hurricane lamp (+ its flame light): from the garden east of the bar to the deck, beside the tulsi planter
    move_world(lamp); bpy.context.view_layer.update(); lo, hi = wbb(lamp)
    d = Vector((LAMP_XY[0] - (lo[0] + hi[0]) / 2, LAMP_XY[1] - (lo[1] + hi[1]) / 2, Z_TOP - lo[2])); move_world(lamp, d); move_world(flame, d); bpy.context.view_layer.update()
    rec('hurricane lamp', lamp, d, *wbb(lamp))
    note(fid, f"'{flame.name}' (1.5 W point) moved with the lamp -> {r3(flame.matrix_world.translation)}")
    # bar stools: STOOL_DY north along the counter (the east armchair stands where stool 2 stood)
    for label, s in (('bar stool 1', s1), ('bar stool 2', s2)):
        move_world(s); bpy.context.view_layer.update(); lo, hi = gbb(s)
        rec(label, s, *place(s, delta=(0.0, STOOL_DY), dz=Z_TOP - lo[2]))
    note(fid, 'not moved: bar (backbar on the north wall + return on the deck east edge x 6.00..6.341), lantern #162 on the bar, the tulsi planter (its corner by the '
              'Living slider is free again), glazed planter / tree planters / column jasmine (they stand in the garden)')
    LOG['moved'] = moved
    # ---- checks
    # (1) every loose item of the deck is on the deck (between the sills and the open edges)
    deck_items = dict(jhoola=jh, rug=rug, armchair_155=a1, armchair_156=a2, chowki=chowki, urli=urli, floor_cushion=cush, hurricane_lamp=lamp,
                      bar_stool_1=s1, bar_stool_2=s2, lantern=O(R + 'Lantern #162'), tulsi=tulsi)
    outside = {}
    for k, o in deck_items.items():
        lo, hi = gbb(o)
        if lo[0] < X_SILL - 1e-4 or lo[1] < y0 - 1e-4 or hi[0] > x1 + 1e-4 or hi[1] > Y_SILL + 1e-4: outside[k] = r3(lo[:2]) + r3(hi[:2])
    check(fid, 'loose_items_on_the_deck', not outside, outside or {k: r3(gbb(o)[0][:2]) + r3(gbb(o)[1][:2]) for k, o in deck_items.items()})
    tl = gbb(tulsi)[0]
    check(fid, 'tulsi_planter_in_its_corner(not moved)', abs(tl[0] - 1.349) < 2e-3 and abs(tl[1] + 1.493) < 2e-3, r3(gbb(tulsi)[0]) + r3(gbb(tulsi)[1]))
    # (2) nothing floats: lowest point of each item on its support (the rug's underside lies 1 mm in the boards, like the old floor finish)
    sup = dict(jhoola=Z_TOP, rug=Z_FLOOR, armchair_155=Z_TOP, armchair_156=Z_TOP, chowki=Z_TOP, floor_cushion=rug_top, hurricane_lamp=Z_TOP,
               bar_stool_1=Z_TOP, bar_stool_2=Z_TOP, tulsi=Z_TOP)
    gaps = {k: round(float(gbb(deck_items[k])[0][2] - z), 4) for k, z in sup.items()}
    gaps['urli_on_chowki'] = round(float(gbb(urli)[0][2] - wbb(chowki)[1][2]), 4)
    check(fid, 'nothing_floats(|gap|<=1.5mm)', all(abs(g) <= 0.0015 for g in gaps.values()), gaps)
    check(fid, 'rug_between_jhoola_posts', rlo[0] >= pw + 0.01 and rhi[0] <= pe - 0.01 and rlo[1] >= y0 + 0.05,
          dict(rug_x=r3([rlo[0], rhi[0]]), posts_inner_faces=[round(pw, 3), round(pe, 3)], rug_y=r3([rlo[1], rhi[1]]), deck_edge=y0))
    # (3) walking lines >= 0.8 m: widest walker between the two FD3 doors and the bar on a 2.5 cm obstacle grid (everything between 5 cm and 1.9 m
    #     counts, the jhoola beam at 2.33 is overhead; the deck's open edges and the sills bound the walker)
    res = 0.025; flat = [PFX + 'garden*', PFX + 'deck*', PFX + 'roof*', FLOOR, 'Floor', 'Floor slab']
    G, who = occupancy(WALK, res, 0.05, 1.9, ignore=flat); D = clearance(G, res)
    zl = lambda r: (WALK[0], DOOR_LOUNGE[0] + r, WALK[0] + r + 0.06, DOOR_LOUNGE[1] - r)
    zv = lambda r: (DOOR_LIVING[0] + r, WALK[3] - r - 0.06, DOOR_LIVING[1] - r, WALK[3])
    zb = lambda r: (4.65, -2.30, 5.15, -1.25)                      # in front of the bar: between the stools and the backbar
    zj = lambda r: (float(slo[0]), float(slo[1]) - 0.75, float(shi[0]), float(slo[1]) - 0.05)      # in front of the jhoola seat
    za = lambda r: (ARM_X[0], y0 + ARM_FRONT + 0.86, ARM_X[1] + 0.87, y0 + ARM_FRONT + 1.50)      # behind the armchairs
    W = dict(lounge_door__living_door=widest(D, WALK, res, zl, zv), lounge_door__bar=widest(D, WALK, res, zl, zb), living_door__bar=widest(D, WALK, res, zv, zb),
             lounge_door__jhoola=widest(D, WALK, res, zl, zj), living_door__armchairs=widest(D, WALK, res, zv, za))
    check(fid, 'walking_lines>=0.80(grid)', min(W.values()) >= 0.80, dict(widest_walker_m=W, door_lounge_on_deck=round(DOOR_LOUNGE[1] - DOOR_LOUNGE[0], 3),
                                                                         door_living=round(DOOR_LIVING[1] - DOOR_LIVING[0], 3), obstacles=len(who)))
    lane = (WALK[0], y0, ARM_X[0] - 0.02, float(slo[1]) - 0.62)
    blk = free_rect(lane, ignore=flat + [R + 'Rug #153*', 'Walls', 'v8_wallfix Sliding door*'])
    check(fid, 'lane_lounge_door_to_armchairs_free', not blk and lane[3] - lane[1] >= 0.80, dict(rect=r3(lane), width=round(lane[3] - lane[1], 3), blocked_by=blk))
    # (4) clearances that matter
    alo, ahi = gbb(a1); a2lo, a2hi = gbb(a2); tlo, thi = gbb(tulsi); s2lo, s2hi = gbb(s2); s1lo, s1hi = gbb(s1); clo, chi = wbb(chowki)
    jback = float(gbb(jh, lambda o: o.name.endswith('seat') or 'backrail' in o.name)[1][1])
    cl = dict(jhoola_back_to_living_sill=round(Y_SILL - jback, 3),
              jhoola_seat_front_to_deck_edge=round(float(slo[1] - y0), 3), jhoola_back_to_tulsi=round(float(tlo[1] - jback), 3),
              living_door_width_east_of_jhoola_post=round(float(DOOR_LIVING[1] - phi[0]), 3), jhoola_beam_top_below_soffit=round(float(Z_SOFFIT - gbb(jh)[1][2]), 3),
              jhoola_seat_corner_to_armchair=round(float(math.hypot(alo[0] - shi[0], slo[1] - ahi[1])), 3), armchair_gap=round(float(a2lo[0] - ahi[0]), 3),
              armchair_to_bar_stool=round(float(s2lo[1] - a2hi[1]), 3), armchair_to_chowki=round(float(clo[0] - a2hi[0]), 3), chowki_to_bar_end=round(float(-3.609 - chi[1]), 3),
              bar_stool_to_backbar=round(float(-1.143 - s1hi[1]), 3), armchair_front_to_deck_edge=round(float(alo[1] - y0), 3),
              floor_cushion_to_west_armchair=round(float(alo[0] - wbb(cush)[1][0]), 3), west_armchair_to_lounge_sill=round(float(alo[0] - X_SILL), 3))
    check(fid, 'clearances', cl['jhoola_back_to_living_sill'] >= 1.2 and cl['jhoola_seat_front_to_deck_edge'] >= 1.2 and cl['jhoola_back_to_tulsi'] >= 0.45
          and cl['living_door_width_east_of_jhoola_post'] >= 0.9 and cl['jhoola_beam_top_below_soffit'] > 0.3 and cl['jhoola_seat_corner_to_armchair'] >= 0.8
          and cl['armchair_gap'] >= 0.05 and cl['armchair_to_bar_stool'] >= 0.2 and cl['armchair_to_chowki'] >= 0.04 and cl['chowki_to_bar_end'] >= 0.015
          and cl['bar_stool_to_backbar'] >= 0.8 and cl['floor_cushion_to_west_armchair'] >= 0.8, cl)
    # (5) the cameras that stand on the deck: nothing taller than 0.3 m within 0.30 m of the walkthrough path, 0.45 m of the pano point
    G2, _ = occupancy(WALK, res, 0.30, 1.9, ignore=flat); occ = np.argwhere(G2) * res + np.array([WALK[0], WALK[1]]) + res / 2
    dist = lambda p: round(float(np.sqrt(((occ - np.array(p)) ** 2).sum(1)).min()) - 0.71 * res, 3)
    cam = dict(walkthrough_min=min(dist(p) for p in CAM_WALK if p[0] > WALK[0]), walkthrough_end=dist(CAM_WALK[-1]), pano_deck=dist(CAM_PANO),
               walkthrough_inside_deck_edge_by=round(min(p[1] for p in CAM_WALK) - y0, 3))
    check(fid, 'cameras_clear(walk>=0.30,pano>=0.45)', cam['walkthrough_min'] >= 0.30 and cam['pano_deck'] >= 0.45, cam)


# ------------------------------------------------------------------------------------------------ GARDEN: lawn, beds, plants (open to sky)
Z_MARGIN = 0.0                                                         # top of the stone margin along the Bedroom-3 wall (its sill top is 0.004)
X_KERB_E = DECK[2] + 0.0005 + KERB_W                                   # outer face of the deck's east kerb
RIM = chaikin([(8.548, -6.023), (8.44, -5.40), (8.63, -4.75), (8.47, -4.05), (8.66, -3.35), (8.49, -2.60), (8.64, -1.85), (8.50, -1.20), (8.56, WALL_N)], 3)   # lawn / east-rim bed edge
LAWN = [(1.231, -6.023)] + RIM + [(6.341, WALL_N), (6.341, DECK[1]), (1.231, DECK[1])]
BED_RIM = RIM + [(9.551, WALL_N), (9.551, -5.06), (9.431, -5.513), (9.049, -5.863)]         # under the existing drift plants along the glass balustrade
BED_BAR = [(X_KERB_E, WALL_N)] + chaikin([(7.52, WALL_N), (7.58, -0.98), (7.22, -1.32), (7.16, -1.88), (7.10, -2.46), (6.98, -3.05), (7.05, -3.48), (6.80, -3.88),
                                          (X_KERB_E, -3.92)], 3)                             # behind the bar / under the Bed-3 wall
BED_COL = [(5.578, -5.955), (5.578, -5.40)] + chaikin([(5.578, -5.40), (5.22, -5.38), (5.20, -4.98), (5.50, -4.75), (6.00, -4.70), (6.42, -4.86), (6.44, -5.38),
                                                        (6.322, -5.40)], 3)[1:-1] + [(6.322, -5.40), (6.322, -5.955)]      # round the column + jasmine trough
PLANTS = [  # (bed, template drift plant, x, y, rot deg, scale)
    ('bar', 'v8_decor Deck drift iceplant 1', 6.60, -3.42, 20, 1.0), ('bar', 'v8_decor Deck drift iceplant 2', 6.63, -2.96, 140, 1.0),
    ('bar', 'v8_decor Deck drift iceplant 3', 6.58, -2.52, 70, 1.6), ('bar', 'v8_decor Deck drift iceplant 4', 6.60, -1.30, 200, 1.5),
    ('bar', 'v8_decor Deck drift iceplant 1', 6.62, -0.96, 300, 0.9), ('bar', 'v8_decor Deck drift iceplant 2', 7.32, -1.04, 45, 0.9),
    ('bar', 'v8_decor Deck drift calathea 3', 6.87, -3.02, 30, 1.0), ('bar', 'v8_decor Deck drift calathea 8', 6.88, -2.42, 250, 1.0),
    ('bar', 'v8_decor Deck drift calathea 3', 6.90, -1.20, 160, 1.1), ('bar', 'v8_decor Deck drift anthurium 9', 6.84, -3.46, 100, 1.0),
    ('bar', 'v8_decor Deck drift anthurium 14', 6.92, -0.90, 0, 1.2), ('bar', 'v8_decor Deck drift anthurium 9', 7.26, -0.86, 210, 1.0),
    ('column', 'v8_decor Deck drift iceplant 3', 5.44, -5.02, 0, 1.6), ('column', 'v8_decor Deck drift iceplant 4', 6.26, -4.93, 90, 1.4),
    ('column', 'v8_decor Deck drift iceplant 1', 5.43, -5.27, 180, 0.8),
]
SOFT = ('drift', 'leaves', 'leaf', 'grasses', 'sansevieria', 'frond', 'foliage', 'jasmine flower', 'jasmine stem', 'petal')     # plant parts: a blade may brush them
GARDEN_BOX = (1.20, -6.10, 9.60, -0.45)
def is_soft(name):
    return any(w in name for w in SOFT) or name.startswith(PFX + 'garden bar ') or name.startswith(PFX + 'garden column ') or name.endswith(' plant')


def garden_hard():
    """render-visible meshes a grass blade must not touch: everything in the garden box that is not ground, mulch or foliage"""
    out = []
    for o in visible_meshes(GARDEN_BOX):
        n = o.name
        if n.startswith(PFX + 'garden lawn') or 'mulch' in n or n in (FLOOR, 'Floor slab', PFX + 'deck boards') or is_soft(n): continue
        if wbb(o)[0][2] > 0.15: continue
        out.append(o)
    return out


@fix('GARDEN')
def f_garden():
    fid = 'GARDEN'; th, gr = lawn_materials(); mulch = MAT('v8_decor bark mulch r6'); stone = MAT('Stone threshold')
    base = poly_obj('garden lawn base', LAWN, Z_TOP, th)
    note(fid, f"'{base.name}': lawn ground (south strip y -6.023..{DECK[1]}, east strip up to the Living wall line y {WALL_N}) at the finished level z {Z_TOP}, "
              f"{poly_area(LAWN):.1f} m2 of the {poly_area(TERRACE):.1f} m2 garden; its east edge meanders (x 8.44..8.66) along the bed under the existing drift plants")
    # stone margin along the Bedroom-3 wall: the main 'Floor' object shows a bare strip at z -0.012 there (y -0.6925..-0.5125)
    m1 = box_obj('garden stone margin a', (X_KERB_E, WALL_N, -0.034), (7.551, -0.5135, Z_MARGIN), stone)
    m2 = box_obj('garden stone margin b', (7.551, WALL_N, -0.034), (9.551, -0.5385, Z_MARGIN), stone)
    note(fid, f"'{m1.name}' / '{m2.name}': 18 / 15 cm 'Stone threshold' margin along the Bedroom-3 wall and in front of its slider sill (top {Z_MARGIN}); it covers the strip "
              "of the main 'Floor' object that lay bare at z -0.012 (r1 let grass and mulch run through that face)")
    b1 = poly_obj('garden mulch bar', BED_BAR, -0.010, mulch, z_bottom=Z_FLOOR)
    b2 = poly_obj('garden mulch column', BED_COL, 0.0, mulch, z_bottom=Z_FLOOR)
    b3 = poly_obj('garden mulch east rim', BED_RIM, -0.016, mulch)
    note(fid, f"bark-mulch beds ('v8_decor bark mulch r6'), soft edges: '{b1.name}' behind the bar up to the stone margin, '{b2.name}' round the 74 x 74 column and the "
              f"jasmine trough (top z 0.0 = the trough's underside, which hung 2 cm over the old floor), '{b3.name}' ({poly_area(BED_RIM):.1f} m2, z -0.016) under the "
              "existing drift plants along the glass balustrade, where r1 left bare soil")
    made = []
    if FLAGS['GARDEN_PLANTS']:
        for i, (bed, tpl, x, y, rot, k) in enumerate(PLANTS):
            o = dup_plant(f'garden {bed} {tpl.split("drift ")[1]} #{i}', tpl, (x, y), math.radians(rot), k, z=(0.0 if bed == 'column' else -0.010) - 0.004)
            made.append(o)
        note(fid, f'{len(made)} plants: linked-data duplicates of existing v8_decor deck drift plants (iceplant, calathea, anthurium), bases on the mulch')
    bpy.context.view_layer.update()
    # grass: nowhere within 6 cm of anything hard that stands on / lies in the garden (kerbs, margin, planter beds, pots, sills, column, balustrade feet)
    res = 0.02; hard = garden_hard(); nx = int(round((GARDEN_BOX[2] - GARDEN_BOX[0]) / res)); ny = int(round((GARDEN_BOX[3] - GARDEN_BOX[1]) / res)); H = np.zeros((nx, ny), bool)
    for o in hard:
        P = surface_points(o, res, (GARDEN_BOX[0], GARDEN_BOX[1], -0.025, GARDEN_BOX[2], GARDEN_BOX[3], 0.13))     # down to -0.025: the planter beds' bottoms
                                                                                                             # (z -0.019) mark their whole footprint
        if len(P): H[np.clip(((P[:, 0] - GARDEN_BOX[0]) / res).astype(int), 0, nx - 1), np.clip(((P[:, 1] - GARDEN_BOX[1]) / res).astype(int), 0, ny - 1)] = True
    from scipy import ndimage as ndi
    yy, xx = np.mgrid[-3:4, -3:4]; H = ndi.binary_dilation(H, structure=(xx * xx + yy * yy) <= 9)
    def keep(P):
        k = H[np.clip(((P[:, 0] - GARDEN_BOX[0]) / res).astype(int), 0, nx - 1), np.clip(((P[:, 1] - GARDEN_BOX[1]) / res).astype(int), 0, ny - 1)]
        k |= (P[:, 0] < DECK[2] + 0.01) & (P[:, 1] > DECK[1] - 0.01)                   # the deck
        for bed in (BED_BAR, BED_COL, BED_RIM): k |= in_poly(P, bed)
        return ~k
    g, n = lawn_blades('garden lawn grass', LAWN, keep); g.data.materials.append(gr)
    note(fid, f"'{g.name}': {n} grass blades (one lean triangle each, 30-85 mm, vertex-coloured, height / density / colour in soft patches, some dry blades), root and "
              f"tip of every blade clear of beds and of the {len(hard)} hard objects in the garden; materials '{th.name}' and '{gr.name}' are procedural, made here "
              "(no imported asset)")
    bpy.context.view_layer.update()
    # checks
    shared = [o.name for o in made if o.data.users < 2]
    check(fid, 'plants_share_mesh_data', not shared, shared or len(made))
    zs = {o.name: round(float(wbb(o)[0][2]), 3) for o in made}
    check(fid, 'plants_grounded(-0.08..0.03)', all(-0.08 <= z <= 0.03 for z in zs.values()), zs)
    V = np.empty(len(g.data.vertices) * 3); g.data.vertices.foreach_get('co', V); P = V.reshape(-1, 3, 3)[:, :, :2]
    out = int((~in_poly(P.reshape(-1, 2), TERRACE)).sum()); ond = int(((P[:, :, 0] < DECK[2]) & (P[:, :, 1] > DECK[1])).sum()); wall = int((P[:, :, 1] > WALL_N).sum())
    check(fid, 'lawn_inside_garden_not_on_deck', out == 0 and ond == 0 and wall == 0, dict(blades=len(P), vertices_outside_garden=out, on_deck=ond, north_of_wall_line=wall))
    gb = bvh_world(g); hit = {}
    for o in hard:
        k = len(gb.overlap(bvh_world(o)))
        if k: hit[o.name] = k
    check(fid, 'grass_touches_nothing_hard', not hit, hit or f'no blade intersects any of the {len(hard)} hard objects in the garden (BVH)')
    beds = {o.name: round(float(wbb(o)[1][2]), 4) for o in (b1, b2, b3)}
    cop = [o.name for o in (b1, b3, base) if wbb(o)[1][1] > WALL_N + 1e-4]
    check(fid, 'no_bed_or_lawn_on_the_wall_strip(z-fight)', not cop, dict(north_of_wall_line=cop, bed_tops=beds, floor_strip_z=-0.012, margin_top=Z_MARGIN))


def sky_cover(poly, zmin=2.0, min_area=0.05, allow=()):
    """render-visible faces looking down (n.z < -0.7) above zmin whose centre lies over `poly`: {object: area}"""
    xs = [p[0] for p in poly]; ys = [p[1] for p in poly]; out = {}
    for o in visible_meshes((min(xs), min(ys), max(xs), max(ys)), zmin):
        if 'leaves' in o.name or 'jasmine' in o.name.lower() or _match(o.name, allow): continue
        M = o.matrix_world; R3 = M.to_3x3(); a = 0.0
        for p in o.data.polygons:
            if (R3 @ p.normal).normalized().z > -0.7: continue
            c = M @ p.center
            if c.z < zmin or not in_poly(np.array([[c.x, c.y]]), poly)[0]: continue
            a += p.area
        if a > min_area: out[o.name] = round(a, 3)
    return out


# ------------------------------------------------------------------------------------------------ ROOF: the deck is covered
DOWNLIGHTS = [(2.45, -3.42), (4.62, -3.00)]          # over the rug in front of the jhoola / over the armchairs and the way to the bar
DL_WATT = 20.0
TIE = PFX + 'roof deck tie beam to column'
@fix('ROOF')
def f_roof():
    fid = 'ROOF'; x0, y0, x1, y1 = DECK; white = MAT('Ceiling flat white')
    s = box_obj('roof deck slab', (x0, y0, Z_SOFFIT), (x1, WALL_N, Z_ROOF), white)
    bs = box_obj('roof deck beam south', (x0, y0, Z_HEAD), (x1, y0 + BEAM_W, Z_SOFFIT), white)
    be = box_obj('roof deck beam east', (x1 - BEAM_W, y0 + BEAM_W, Z_HEAD), (x1, -0.745, Z_SOFFIT), white)
    note(fid, f"'{s.name}': x {x0}..{x1}, y {y0}..{WALL_N} (the deck rect up to the wall face; it butts the 'Ceilings' slabs at x {x0} and y {WALL_N}), "
              f"soffit {Z_SOFFIT}, top {Z_ROOF}, 'Ceiling flat white'")
    note(fid, f"'{bs.name}' / '{be.name}': {BEAM_W} x {Z_SOFFIT - Z_HEAD:.2f} edge beams, soffit {Z_HEAD} (= the FD3 head line), along the open south edge "
              f"(full length) and the open east edge (stops 3 mm short of the bar's slat-wall trim at y -0.742); white plaster, no timber")
    extra = []
    if FLAGS['ROOF_TIE_BEAM']:
        col = [o for o in bpy.data.objects if o.name.startswith(COLUMN)]; cn = max(float(wbb(o)[1][1]) for o in col)
        clo = np.min([wbb(o)[0] for o in col], 0); chi = np.max([wbb(o)[1] for o in col], 0)
        tb = box_obj('roof deck tie beam to column', (x1 - BEAM_W, cn, Z_HEAD), (x1, y0, Z_ROOF), white)
        cap = box_obj('roof deck column head', (float(clo[0]), float(clo[1]), float(chi[2])), (float(chi[0]), float(chi[1]), Z_ROOF), white)
        extra = [tb, cap]
        note(fid, f"ROOF_TIE_BEAM: '{tb.name}' {BEAM_W} wide, x {x1 - BEAM_W:.3f}..{x1}, y {cn:.3f}..{y0} ({y0 - cn:.2f} m), soffit {Z_HEAD}, top {Z_ROOF} (the roof's fascia line): "
                  f"the east edge beam carried on to the 74 x 74 column, which stands on the line of the deck's east edge in the drawing (scene: its east face is 2.1 cm inside "
                  f"that line), so that the roof's south-east corner is carried; '{cap.name}' brings the column (top {float(chi[2]):.2f}) up to the roof top. "
                  f"{BEAM_W * (y0 - cn):.2f} m2 of beam over the {poly_area(TERRACE):.1f} m2 garden; no slab over the garden")
    tl, tt = O('Bathroom 3 – downlight 0 lens'), O('Bathroom 3 – downlight 0 trim'); t0 = O('Bathroom 3 – downlight 0 spot')
    c0 = (wbb(tt)[0] + wbb(tt)[1]) / 2
    for i, (x, y) in enumerate(DOWNLIGHTS):
        T = Matrix.Translation((x - c0[0], y - c0[1], Z_SOFFIT - float(wbb(tt)[1][2])))
        for src, part in ((tl, 'lens'), (tt, 'trim')):
            o = bpy.data.objects.new(PFX + f'roof deck downlight {i} {part}', src.data); o.matrix_world = T @ src.matrix_world; own(o)
        L = bpy.data.lights.new(PFX + f'roof deck downlight {i} spot', 'SPOT'); L.energy = DL_WATT; L.shadow_soft_size = t0.data.shadow_soft_size
        L.spot_size = t0.data.spot_size; L.spot_blend = t0.data.spot_blend; L.use_temperature = True; L.temperature = 2700.0
        o = bpy.data.objects.new(L.name, L); o.matrix_world = T @ t0.matrix_world; own(o)
        note(fid, f"downlight {i} at ({x}, {y}): lens + antique-brass trim (linked mesh data of 'Bathroom 3 – downlight 0'), SPOT {DL_WATT:.0f} W, 2700 K, "
                  f"cone {math.degrees(L.spot_size):.0f} deg, blend {L.spot_blend:.2f}, z {o.matrix_world.translation.z:.3f}")
    bpy.context.view_layer.update()
    lo, hi = wbb(s)
    check(fid, 'roof_footprint==deck_rect(to_the_wall_face)', abs(lo[0] - x0) < 1e-4 and abs(hi[0] - x1) < 1e-4 and abs(lo[1] - y0) < 1e-4 and abs(hi[1] - WALL_N) < 1e-4,
          dict(slab=r3(lo[:2]) + r3(hi[:2]), deck_boards=list(DECK), wall_face=WALL_N, size=[round(float(hi[0] - lo[0]), 4), round(float(hi[1] - lo[1]), 4)]))
    check(fid, 'soffit_2.90_top_3.02', abs(lo[2] - Z_SOFFIT) < 1e-5 and abs(hi[2] - Z_ROOF) < 1e-5, [round(float(lo[2]), 4), round(float(hi[2]), 4)])
    inside = all(wbb(b)[0][0] >= x0 - 1e-4 and wbb(b)[1][0] <= x1 + 1e-4 and wbb(b)[0][1] >= y0 - 1e-4 and wbb(b)[1][1] <= WALL_N + 1e-4 for b in (bs, be))
    check(fid, 'beams_inside_roof_footprint_soffit_2.40', inside and all(abs(wbb(b)[0][2] - Z_HEAD) < 1e-5 for b in (bs, be)), [r3(wbb(b)[0]) + r3(wbb(b)[1]) for b in (bs, be)])
    # the whole deck is under the slab; over the garden there is nothing but the tie beam and the column head (which stands on the column)
    roofs = [o for o in bpy.data.objects if o.get(BUILT) and o.name.startswith(PFX + 'roof deck') and o.type == 'MESH']
    over = [o.name for o in roofs if o not in extra and (wbb(o)[0][0] < x0 - 1e-4 or wbb(o)[1][0] > x1 + 1e-4 or wbb(o)[0][1] < y0 - 1e-4 or wbb(o)[1][1] > WALL_N + 1e-4)]
    tie_area = round(BEAM_W * float(wbb(extra[0])[1][1] - wbb(extra[0])[0][1]), 3) if extra else 0.0
    check(fid, 'no_roof_slab_over_garden', not over and tie_area <= 0.25, dict(outside_deck_rect=over, tie_beam_plan_m2=tie_area, garden_m2=round(poly_area(TERRACE), 1),
                                                                             share=round(tie_area / poly_area(TERRACE), 4)))
    n = sum(1 for o in bpy.data.objects if o.get(BUILT) and o.type == 'LIGHT')
    check(fid, 'downlights<=2_2700K', n <= 2 and all(o.data.temperature == 2700.0 and o.data.use_temperature for o in bpy.data.objects if o.get(BUILT) and o.type == 'LIGHT'), n)
    # the column's wire trellis (top rail z 2.63..2.65 on the column's north face, x 5.59..6.17) ends in the tie beam's side: anchored, allowed
    hit = collisions(roofs, ['Ceilings', 'Walls', R + 'Bar slat*', COLUMN + '*'] + [o.name for o in roofs]
                     + ([R + 'Column trellis rail north*', R + 'Column trellis cable north*', R + 'Column trellis standoff north*'] if extra else []))
    soft = {k: v for k, v in hit.items() if all('jasmine' in n.lower() for n in v)}; hard = {k: v for k, v in hit.items() if k not in soft}
    check(fid, 'roof_no_intersections', not hard, hard or dict(note='none (it butts Ceilings / Walls / the column; the bar slat wall runs up to the soffit as it ran up to the wall head)',
                                                               jasmine_brushing_the_tie_beam=soft))
    timber = [o.name for o in roofs for sl in o.material_slots if sl.material and any(w in sl.material.name.lower() for w in ('teak', 'wood', 'timber', 'deck'))]
    check(fid, 'no_timber_in_roof', not timber, timber)


# ------------------------------------------------------------------------------------------------ WBALC: west balcony
WB_PLANTS_S = [('lantana orange 3', -8.52, -7.30, 40, 1.0), ('lantana orange 7', -8.38, -6.72, 200, 0.9), ('lantana orange 12', -8.55, -6.18, 110, 1.0),
               ('mondo 4', -8.30, -7.62, 0, 1.0), ('mondo 9', -8.28, -5.86, 70, 1.0), ('periwinkle b 3', -8.42, -5.70, 0, 0.8)]
WB_PLANTS_N = [('lantana pink b 2', -8.50, 5.15, 0, 1.0), ('lantana pink b 9', -8.36, 5.70, 150, 0.9), ('iceplant c 3', -8.30, 6.05, 0, 1.2),
               ('iceplant c 8', -8.32, 7.42, 90, 1.2), ('mondo c 2', -8.28, 7.20, 0, 1.0), ('mondo c 7', -8.26, 7.72, 60, 1.0),
               ('lantana orange c 4', -8.50, 8.05, 30, 1.0), ('lantana orange c 11', -8.38, 8.62, 250, 0.9), ('lantana pink b 13', -8.55, 6.30, 300, 0.8),
               ('mondo c 11', -8.27, 5.38, 20, 1.0), ('iceplant b 5', -8.30, 4.98, 0, 1.2), ('lantana orange c 8', -8.52, 7.55, 180, 0.85)]
WB_CHAIRS = ['v8_cane Balcony teak chair %d' % i for i in (186, 187, 188, 189)]
WB_DOORS = {'Bed 1': (0.555, 1.448), 'Bed 2': (-5.009, -4.116)}          # y ranges of the open halves of the two bedroom sliders
@fix('WBALC')
def f_wbalc():
    fid = 'WBALC'; x0, y0, x1, y1 = WB_TILE; white = MAT('Ceiling flat white'); mulch = MAT('v8_decor bark mulch r6'); stone = MAT('Stone threshold')
    hide(O(WB_COVER), True)
    note(fid, f"'{WB_COVER}' (a 0.70 m tile strip x -8.77..-8.07 over BOTH end gardens, y -7.81..-5.46 and 4.80..9.11) render- and viewport-hidden: "
              f"the tile of '{WB_FLOOR}' (x {x0}..{x1}, y {y0}..{y1} = 1.00 x 10.26 m) is the only tile left; the ends show the floor's 'Terrace soil'")
    ms = poly_obj('W. Balcony end garden mulch south', [(WB_ALL[0], WB_ALL[1]), (x1, WB_ALL[1]), (x1, y0), (WB_ALL[0], y0)], -0.024, mulch)
    mn = poly_obj('W. Balcony end garden mulch north', [(WB_ALL[0], y1), (x1, y1), (x1, WB_ALL[3]), (WB_ALL[0], WB_ALL[3])], -0.024, mulch)
    ks = box_obj('W. Balcony kerb south', (x0, y0 - KERB_W, -0.034), (x1 - 0.002, y0, Z_KERB), stone)
    kn = box_obj('W. Balcony kerb north', (x0, y1, -0.034), (x1 - 0.002, y1 + KERB_W, Z_KERB), stone)
    note(fid, f"end gardens (1.45 m wide, south y {WB_ALL[1]}..{y0}, north y {y1}..{WB_ALL[3]}): bark mulch over the soil ('{ms.name}', '{mn.name}', z -0.024 under the "
              f"existing mounds), an 8 cm stone kerb across the tile at both ends ('{ks.name}', '{kn.name}')")
    made = []
    if FLAGS['GARDEN_PLANTS']:
        for side, L in (('south', WB_PLANTS_S), ('north', WB_PLANTS_N)):
            for i, (tpl, x, y, rot, k) in enumerate(L):
                made.append(dup_plant(f'W. Balcony {side} {tpl} #{i}', 'v8_decor W. Balcony drift ' + tpl, (x, y), math.radians(rot), k, z=-0.028))
        note(fid, f'{len(made)} plants on the strip the tile cover used to hide (x -8.6..-8.2): linked-data duplicates of the existing west-balcony drift plants')
    if FLAGS['WB_MOUNDS_TO_STRIP']:
        # the planter strip is 45 cm on the drawing (x -9.519..-9.069); the flat v8_decor mulch mounds (2 cm) reach x -8.72 (20-35 cm of tile under mulch) and
        # x -9.86 (22 cm beyond the outer face of the 1.1 m parapet wall, x -9.639): remap each mound in x into the strip / the garden
        sq = []
        for o in bpy.data.objects:
            if not o.name.startswith('v8_decor W. Balcony mulch mound'): continue
            move_world(o); bpy.context.view_layer.update(); lo, hi = wbb(o)
            on_tile = min(hi[1], y1) - max(lo[1], y0) > 0.02
            a = max(float(lo[0]), WB_ALL[0] + 0.004); b = min(float(hi[0]), x0 - 0.006) if on_tile else min(float(hi[0]), x1 - 0.004)
            if abs(a - lo[0]) < 1e-6 and abs(b - hi[0]) < 1e-6: continue
            k = (b - a) / float(hi[0] - lo[0])
            move_world(o, pre=Matrix.Translation((a, 0, 0)) @ Matrix.Diagonal((k, 1, 1, 1)) @ Matrix.Translation((-float(lo[0]), 0, 0)))
            sq.append((o.name.split('mound ')[1], [round(float(lo[0]), 3), round(float(hi[0]), 3)], [round(a, 3), round(b, 3)]))
        note(fid, f'WB_MOUNDS_TO_STRIP: {len(sq)} flat mulch mounds remapped in x (name, old x range, new x range): inside the parapet (x >= {WB_ALL[0] + 0.004:.3f}) and, '
                  f'along the tiled length, back to the planter-strip edge x {x0 - 0.006:.3f}: {sq}')
    if FLAGS['WB_PLANTS_IN_PARAPET']:
        # many v8_decor drift plants of the planter strip reach up to 22 cm (vertices) beyond the parapet's outer face (x -9.639): their leaves show on the
        # outside of the building.  Each such plant (root + children) is scaled in plan (x and y alike; z, i.e. its height, kept; the plants turn about z
        # only, so the scale stays a clean object scale) about the middle of its east edge, so that its west-most vertex stops at x -9.630, inside the
        # 12 cm parapet; its east edge stays where it was
        def vbb(root):
            P = []
            for m in group(root):
                if m.type != 'MESH' or not len(m.data.vertices): continue
                V = np.empty(len(m.data.vertices) * 3); m.data.vertices.foreach_get('co', V); M = np.array(m.matrix_world)
                P.append(V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
            P = np.concatenate(P); return P.min(0), P.max(0)
        pq = []
        roots = [o for o in bpy.data.objects if o.name.startswith('v8_decor W. Balcony drift') and not (o.parent and o.parent.name.startswith('v8_decor W. Balcony drift'))]
        for o in sorted(roots, key=lambda o: o.name):
            if not any(c.type == 'MESH' for c in group(o)): continue
            move_world(o); bpy.context.view_layer.update(); lo, hi = vbb(o)
            if lo[0] >= WB_PAR_OUT: continue
            k = (float(hi[0]) - WB_PAR_IN_STOP) / float(hi[0] - lo[0]); c = Vector((float(hi[0]), float(lo[1] + hi[1]) / 2, 0.0))
            move_world(o, pre=Matrix.Translation(c) @ Matrix.Diagonal((k, k, 1, 1)) @ Matrix.Translation(-c))
            pq.append((o.name.split('drift ')[1], round(float(lo[0]), 3), round(k, 3)))
        bpy.context.view_layer.update()
        note(fid, f'WB_PLANTS_IN_PARAPET: {len(pq)} drift plants that reached past the parapet\'s outer face x {WB_PAR_OUT} scaled in plan about the middle of their east '
                  f'edge to end at x {WB_PAR_IN_STOP} (name, old west-most vertex, plan factor): {pq}')
        outp = {}
        for o in roots:
            if not any(c.type == 'MESH' for c in group(o)): continue
            lo = vbb(o)[0]
            if lo[0] < WB_PAR_OUT - 1e-4: outp[o.name] = round(float(lo[0]), 3)
        check(fid, 'drift_plants_inside_parapet_outer_face', not outp, outp or f'{len(roots)} drift plants checked, none past x {WB_PAR_OUT}')
    # the two side tables hung 20 mm over the tile
    dec = O('West Balcony – Decor'); move_world(dec); bpy.context.view_layer.update(); lo, hi = wbb(dec)
    d = Vector((0, 0, Z_FLOOR - lo[2])); ddz = d[2]; move_world(dec, d)
    note(fid, f"'{dec.name}' (the two side tables between the chair pairs) set down on the tile: dz {d[2]:+.3f}")
    mv = []
    if FLAGS['WB_CHAIRS_ON_TILE']:
        for nm in WB_CHAIRS:
            o = O(nm); move_world(o); bpy.context.view_layer.update(); lo, hi = gbb(o)
            d = Vector((x0 + 0.010 - lo[0], 0, max(0.0, Z_FLOOR - lo[2]))); move_world(o, d); mv.append((nm, r3(d)))
        move_world(dec, Vector((mv[0][1][0], 0, ddz)))
        note(fid, f'WB_CHAIRS_ON_TILE: the four teak chairs and the side tables moved east onto the tile: {mv}; it leaves 0.43 m between chair fronts and the house wall')
    else:
        note(fid, 'the four teak chairs keep their v8_cane places (back legs on the planter strip, fronts 0.79 m from the house wall): r1 had moved them 0.367 m onto '
                  'the tile, which left a 0.43 m passage in front of the bedroom sliders')
    # roof over the tiled strip only (ASSUMPTION: the balcony of the floor above), edge beams on the three open sides
    s = box_obj('roof W. Balcony slab', (x0, y0, Z_SOFFIT), (x1, y1, Z_ROOF), white)
    bw = box_obj('roof W. Balcony beam west', (x0, y0, Z_HEAD), (x0 + BEAM_W, y1, Z_SOFFIT), white)
    b1 = box_obj('roof W. Balcony beam south', (x0 + BEAM_W, y0, Z_HEAD), (x1 - 0.001, y0 + BEAM_W, Z_SOFFIT), white)
    b2 = box_obj('roof W. Balcony beam north', (x0 + BEAM_W, y1 - BEAM_W, Z_HEAD), (x1 - 0.001, y1, Z_SOFFIT), white)
    note(fid, f"ASSUMPTION roof: '{s.name}' x {x0}..{x1}, y {y0}..{y1}, soffit {Z_SOFFIT}, top {Z_ROOF}; {BEAM_W} x 0.50 edge beams (soffit {Z_HEAD}) on the west edge "
              "and both ends; the end gardens and the planter strip stay open to sky")
    bpy.context.view_layer.update()
    F = up_faces('PBR Floor terra', (-9.9, -8.2, -8.0, 9.4))
    bb = [min(f[1] for f in F), min(f[2] for f in F), max(f[3] for f in F), max(f[4] for f in F)] if F else None
    area = sum(f[5] for f in F)
    check(fid, 'tile_footprint==1.00x10.26(2cm;shell,drawing_10.46)', bool(F) and max(abs(a - c) for a, c in zip(bb, WB_TILE)) <= 0.02 and abs(area - 10.26) < 0.05,
          dict(bbox=r3(bb) if bb else None, area_m2=round(area, 3), want=list(WB_TILE), objects=sorted({f[0] for f in F}), drawing_tile_length=10.46,
               shell_deviation='-0.20 m: the shell places the bedroom walls with 10 cm partitions; not changed by this module'))
    if FLAGS['WB_MOUNDS_TO_STRIP']:
        over = {}; out = {}
        for o in visible_meshes((WB_ALL[0] - 1.0, WB_ALL[1] - 0.5, x1, WB_ALL[3] + 0.5)):
            if 'mulch mound' not in o.name: continue
            lo, hi = wbb(o)
            if lo[0] < WB_ALL[0] - 1e-4: out[o.name] = round(float(lo[0]), 3)
            if min(hi[1], y1 - 0.02) - max(lo[1], y0 + 0.02) > 0 and hi[0] > x0 + 0.003: over[o.name] = round(float(hi[0]), 3)
        check(fid, 'no_mulch_on_the_tile', not over, over)
        check(fid, 'mulch_mounds_inside_parapet', not out, out)
    ch = {}; front = []
    for nm in WB_CHAIRS:
        lo, hi = gbb(O(nm)); ch[nm[-3:]] = r3(lo) + r3(hi); front.append(float(hi[0]))
    doors = {k: [nm[-3:] for nm in WB_CHAIRS if min(gbb(O(nm))[1][1], b) - max(gbb(O(nm))[0][1], a) > 0] for k, (a, b) in WB_DOORS.items()}
    passage = round(x1 - max(front), 3)
    if FLAGS['WB_CHAIRS_ON_TILE']:
        check(fid, 'chairs_grounded_passage>=0.40', all(abs(v[2] - Z_FLOOR) <= 0.0015 for v in ch.values()) and passage >= 0.40,
              dict(chairs=ch, clear_width_chair_front_to_house_wall=passage, chairs_in_front_of_open_door_halves=doors))
    else:
        # the chairs are not edited: they must still be exactly where the blend of record has them (chair 186 sits 4.8 mm into the tile there, as before)
        def _moved(o):
            d = json.loads(o.get(ORIG, '{}'))
            return 'matrix_world' in d and max(abs(u - v) for u, v in zip(d['matrix_world'], _mat_list(o.matrix_world))) > 1e-6
        moved_ch = [nm[-3:] for nm in WB_CHAIRS if _moved(O(nm))]
        check(fid, 'chairs_unmoved_passage>=0.75', not moved_ch and passage >= 0.75,
              dict(chairs=ch, edited=moved_ch, clear_width_chair_front_to_house_wall=passage, chairs_in_front_of_open_door_halves=doors,
                   note='chairs as in the blend of record; they stood in front of the bedroom sliders before this module too'))
    lo, hi = wbb(dec)
    check(fid, 'side_tables_on_the_tile(|gap|<=1.5mm)', abs(lo[2] - Z_FLOOR) <= 0.0015, round(float(lo[2] - Z_FLOOR), 4))
    lo, hi = wbb(s)
    check(fid, 'roof_footprint==tiled_strip', max(abs(a - c) for a, c in zip([lo[0], lo[1], hi[0], hi[1]], WB_TILE)) < 1e-4, r3(lo[:2]) + r3(hi[:2]))
    ends = [(WB_ALL[0], WB_ALL[1]), (x1, WB_ALL[1]), (x1, y0 - 0.001), (WB_ALL[0], y0 - 0.001)], [(WB_ALL[0], y1 + 0.001), (x1, y1 + 0.001), (x1, WB_ALL[3]), (WB_ALL[0], WB_ALL[3])]
    cov = {**sky_cover(ends[0]), **sky_cover(ends[1])}
    check(fid, 'end_gardens_open_to_sky', not cov, cov)
    roofs = [s, bw, b1, b2]
    hit = collisions(roofs, ['Ceilings', 'Walls', 'v8_wallfix NW-5/M2*'] + [o.name for o in roofs])
    check(fid, 'roof_no_intersections', not hit, hit or 'none (it butts Ceilings / Walls and the top of the NW-5/M2 duct box, z 2.90)')
    shared = [o.name for o in made if o.data.users < 2]
    check(fid, 'plants_share_mesh_data', not shared, shared or len(made))
    hd = collisions([dec], [WB_FLOOR, 'v8_decor W. Balcony drift*', 'v8_decor W. Balcony mulch*', 'West Balcony – Shrub*'])
    check(fid, 'side_tables_no_intersections(plants excepted)', not hd, hd or 'none')


# ------------------------------------------------------------------------------------------------ MBALC: master balcony roof
@fix('MBALC')
def f_mbalc():
    fid = 'MBALC'; x0, y0, x1, y1 = MB_SLAB; white = MAT('Ceiling flat white')
    s = box_obj('roof Master Balcony slab', (x0, y0, Z_SOFFIT), (x1, y1, Z_ROOF), white)
    be = box_obj('roof Master Balcony beam east', (x1 - BEAM_W, y0, Z_HEAD), (x1, y1, Z_SOFFIT), white)
    blk = [o for o in bpy.data.objects if o.name.startswith('v8_wallfix MZ-03 SE RCC block') and wbb(o)[0][0] >= x0 - 0.01]     # full-height RCC block on the balcony's south end
    xb = max([float(wbb(o)[1][0]) for o in blk] + [x0 + 0.001])
    b1 = box_obj('roof Master Balcony beam south', (xb, y0, Z_HEAD), (x1 - BEAM_W, y0 + BEAM_W, Z_SOFFIT), white)
    b2 = box_obj('roof Master Balcony beam north', (x0 + 0.001, y1 - BEAM_W, Z_HEAD), (x1 - BEAM_W, y1, Z_SOFFIT), white)
    note(fid, f"ASSUMPTION roof (a recessed balcony under the floor above): '{s.name}' over the balcony slab x {x0}..{x1}, y {y0}..{y1} (1.2316 x 2.36; drawing 120 x 240 "
              f"outer, 110 x 220 clear), soffit {Z_SOFFIT}, top {Z_ROOF}; {BEAM_W} x 0.50 edge beams (soffit {Z_HEAD}) on the east, south and north edges; the south beam "
              f"starts at the RCC block's east face x {xb:.3f} (the block runs up to the soffit)")
    bpy.context.view_layer.update()
    F = up_faces('PBR Floor terra', (1.2, -9.4, 2.6, -6.8)); bb = [min(f[1] for f in F), min(f[2] for f in F), max(f[3] for f in F), max(f[4] for f in F)]
    check(fid, 'balcony_tile_dims(drawing 120x240 outer, 110x220 clear)', abs((bb[2] - bb[0]) - 1.20) <= 0.05 and abs((bb[3] - bb[1]) - 2.40) <= 0.11,
          dict(bbox=r3(bb), w=round(bb[2] - bb[0], 3), l=round(bb[3] - bb[1], 3), slab=[round(x1 - x0, 4), round(y1 - y0, 4)]))
    lo, hi = wbb(s)
    check(fid, 'roof_covers_balcony', lo[0] <= bb[0] + 1e-4 and lo[1] <= bb[1] + 1e-4 and hi[0] >= bb[2] - 1e-4 and hi[1] >= bb[3] - 1e-4, r3(lo[:2]) + r3(hi[:2]))
    roofs = [s, be, b1, b2]
    hit = collisions(roofs, ['Ceilings', 'Walls', 'v8_wallfix MZ-03 SE RCC block*'] + [o.name for o in roofs])
    check(fid, 'roof_no_intersections', not hit, hit or 'none (it butts Ceilings / Walls and the top + east face of the MZ-03 RCC block)')


# ------------------------------------------------------------------------------------------------ CHECK: cross checks once everything stands
@fix('CHECK')
def f_check():
    fid = 'CHECK'
    jh = O(R + 'Jhoola swing #154'); a1 = O(R + 'Armchair #155'); a2 = O(R + 'Armchair #156'); rug = O(R + 'Rug #153')
    urli = O(R + 'Urli #158'); tulsi = O(R + 'Tulsi planter #171'); chowki = O('v8_decor Deck carved teak chowki')
    cush = O('v8_decor Deck saffron floor cushion'); lamp = O('v8_decor Deck brass hurricane lamp')
    items = dict(jhoola=jh, rug=rug, armchair_155=a1, armchair_156=a2, chowki=chowki, urli=urli, floor_cushion=cush, hurricane_lamp=lamp,
                 bar_stool_1=O(R + 'Bar stool 1'), bar_stool_2=O(R + 'Bar stool 2'), tulsi=tulsi)
    # no intersections: every loose mesh on the deck against every render-visible mesh of the scene (its support and its own group excepted)
    bad = {}
    for k, o in items.items():
        allow = list(SUPPORT) + ([chowki.name] if k == 'urli' else []) + ([n.name for n in group(urli)] if k == 'chowki' else [])
        h = collisions(group(o), allow)
        if h: bad[k] = h
    check(fid, 'deck_furniture_no_intersections', not bad, bad or 'none (BVH surface overlap of every loose mesh on the deck against all render-visible meshes; supports = deck boards / rug)')
    if FLAGS['WB_CHAIRS_ON_TILE']:
        bad = {}
        for nm in WB_CHAIRS:
            h = collisions(group(O(nm)), [WB_FLOOR, 'West Balcony – Decor', 'v8_decor W. Balcony drift*', 'v8_decor W. Balcony mulch*', 'West Balcony – Shrub*'])
            if h: bad[nm[-3:]] = h
        check(fid, 'wb_chairs_no_intersections(plants excepted)', not bad, bad or 'none (floor tile = support; foliage of the planter strip brushes the chair backs as before)')
    # garden open to sky: no render-visible downward-facing surface above 2.0 m over the garden outline but the tie beam (the column head stands on the column)
    extra = [TIE, PFX + 'roof deck column head', COLUMN + '*']
    cover = sky_cover(TERRACE, allow=extra); tie = sky_cover(TERRACE, min_area=0.0).get(TIE, 0.0)
    check(fid, 'garden_open_to_sky(no_soffit_over_it)', not cover and tie <= 0.25,
          dict(soffits=cover or 'no downward face above 2.0 m over the terrace-garden outline (plants excepted)', tie_beam_soffit_m2=tie, garden_m2=round(poly_area(TERRACE), 1)))
    # the deck is covered: a 0.25 m grid over the deck rect, straight up from z 2.0 -> always the roof slab / beams
    slab = [O(PFX + n) for n in ('roof deck slab', 'roof deck beam south', 'roof deck beam east')]; T = [(o, bvh_world(o)) for o in slab]
    miss = 0; tot = 0
    for x in np.arange(DECK[0] + 0.05, DECK[2], 0.25):
        for y in np.arange(DECK[1] + 0.05, WALL_N, 0.25):
            tot += 1
            if not any(b.ray_cast(Vector((x, y, 2.0)), Vector((0, 0, 1)))[0] for o, b in T): miss += 1
    check(fid, 'deck_fully_under_roof', miss == 0, f'{tot - miss} of {tot} grid points under the slab')
    # things that stand in the garden are garden things (no furniture left on what became garden)
    stand = []
    for o in visible_meshes((1.231, -6.023, 9.551, -0.5125)):
        if not (o.name.startswith(R) or o.name.startswith('v8_decor Deck')) or 'drift' in o.name or 'mulch' in o.name: continue
        lo, hi = wbb(o); c = np.array([[(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2]])
        if in_poly(c, TERRACE)[0] and lo[2] < 0.3: stand.append(o.name)
    ok_words = ('Planter', 'planter', 'Tree', 'jasmine', 'trellis', 'Balustrade', 'pachira', 'Glazed', 'Bar counter east flutes')   # the bar's fluted east face is the deck edge (9 mm proud of it)
    odd = [n for n in stand if not any(w in n for w in ok_words)]
    check(fid, 'only_garden_things_stand_in_garden', not odd, odd or sorted(stand)[:60])


# ================================================================================================ run
ASSUMPTIONS = {
    'deck_depth': 'the timber runs 3.60 m from the outer face of the Living wall (y -0.6925), as the drawing draws it; the drawing\'s "350" is measured from the face of '
                  'the shaft piers, 10 cm proud of that wall, which the shell does not have at the deck.  The coordinator brief said 3.50 from the slider line '
                  '(y -4.2125); DECK_DEPTH = 3.52 gives that back',
    'deck_roof': 'slab over exactly the deck rect (to the wall face), soffit 2.90, top 3.02, white; 0.23 x 0.50 edge beams south + east',
    'roof_tie_beam': 'ASSUMED (flag ROOF_TIE_BEAM): the east edge beam runs on 0.94 m over the garden to the 74 x 74 column and a head block brings the column up to the '
                     'roof top, so that the roof\'s south-east corner is carried; 0.22 m2 of beam over the garden, no slab.  Off = the column stands free, the corner hangs',
    'garden_corner': 'the rounded SE corner (arc 204) stays the three chamfers of the existing parapet / balustrade / planter',
    'west_balcony_roof': 'ASSUMED: slab + edge beams over the tiled 1.00 x 10.26 m strip only; planter strip and end gardens open to sky',
    'west_balcony_length': 'the tiled length is 10.26 m in the shell, 10.46 m on the drawing (513 + 15 + 518): a shell deviation, not changed here',
    'west_balcony_chairs': 'the four teak chairs stay where v8_cane put them (back legs on the 45 cm planter strip, 0.79 m clear to the house wall); they stand in front '
                           'of the bedroom sliders as before',
    'master_balcony_roof': 'ASSUMED: slab + edge beams over the balcony slab (recessed balcony under the floor above)',
    'layout': 'seats in one row facing south; the jhoola moved 0.30 m north, the rug scaled to 93 %, the bar stools 0.40 m north; the tulsi planter is not moved',
    'camera': 'walkthrough frames 2188-2261 walk along the deck\'s south edge (y -4.28..-3.75; 1.5 cm inside the timber edge at frame 2190); pano "deck" is taken at '
              '(4.4, -2.1) as on apartment-13c; the a2d worktree manifest still lists (3.4, -2.6), which is 0.14 m from the jhoola\'s east post',
}


def _run_all():
    LOG['created'] = []; n = clear(); LOG['cleared_previous'] = n
    # every object this module (any revision) ever edited goes back to its stored original first; the fixes below then edit from that original
    back = [o for o in bpy.data.objects if o.get(ORIG) and not o.get(BUILT)]
    for o in back:
        restore(o); TOUCHED.add(o.name); TOUCHED.update(c.name for c in o.children_recursive)
    bpy.context.view_layer.update(); LOG['reset_to_original'] = len(back)
    for ids, f in FIXES:
        try:
            f()
        except AssertionError as e:
            LOG['fixes'].setdefault(ids[0], {'done': [], 'checks': {}})['checks']['precondition'] = dict(ok=False, value=str(e)); raise
    bpy.context.view_layer.update()


INDOOR = ('Bathroom', 'Bedroom', 'Dining', 'Family Lounge', 'Foyer', 'Kitchen', 'Living', "Maid's", 'Master Bathroom', 'Master Bedroom', 'Passage', 'Powder',
          'Utility', 'Wet Kitchen', 'Lamps')


def apply(_second=True):
    sc = bpy.context.scene
    LOG.clear(); LOG.update({'package': 'v8_deck_plan', 'revision': 2, 'flags': dict(FLAGS), 'drawing': DRAWING,
                             'scene': dict(deck_boards=list(DECK), deck_wall_face=WALL_N, west_balcony_tile=list(WB_TILE), master_balcony_slab=list(MB_SLAB)),
                             'fixes': {}, 'created': [], 'assumptions': ASSUMPTIONS, 'checks': {}})
    if not sc.get('v8_dryrun_fixes_applied'): LOG['warning'] = 'v8_dryrun_fixes not applied on this blend'
    pre = snapshot(); TOUCHED.clear()
    _run_all()
    post = snapshot(); created = {o.name for o in bpy.data.objects if o.get(BUILT)}
    diff = [k for k in pre if k != '__counts__' and k not in TOUCHED and pre[k] != post.get(k)]
    gone = [k for k in pre if k != '__counts__' and k not in post]
    newo = [k for k in post if k != '__counts__' and k not in pre and k not in created]
    A = LOG['checks']
    A['nothing_else_changed'] = dict(ok=not diff and not gone and not newo, value=dict(changed=diff[:10], removed=gone[:10], new_unowned=newo[:10]))
    changed = sorted(k for k in pre if k != '__counts__' and pre[k] != post.get(k))
    LOG['edited_objects'] = sorted(n for n in changed if bpy.data.objects[n].get(ORIG))
    LOG['edited_children'] = len(changed) - len(LOG['edited_objects'])
    indoor = [n for n in changed if any(room_of(bpy.data.objects[n]).startswith(w) for w in INDOOR)]
    A['nothing_indoors_changed'] = dict(ok=not indoor, value=indoor[:20] or f'{len(changed)} pre-existing objects changed, all in outdoor collections: '
                                        + str(sorted({room_of(bpy.data.objects[n]) for n in changed})))
    A['nothing_deleted'] = dict(ok=not gone, value=gone[:10])
    if _second:
        s1 = snapshot(); fx = json.dumps(LOG['fixes'], sort_keys=True, default=str); cr = list(LOG['created']); mv = LOG.get('moved')
        LOG['fixes'] = {}; _run_all(); s2 = snapshot()
        d = [k for k in set(s1) | set(s2) if s1.get(k) != s2.get(k)]
        A['idempotent'] = dict(ok=not d, value=d[:10] or 'second apply: no object, matrix, material, visibility or energy change')
        f1 = json.loads(fx); f2 = json.loads(json.dumps(LOG['fixes'], sort_keys=True, default=str))
        dl = [f'{i}.{k}' for i in f1 for k in f1[i]['checks'] if f1[i]['checks'][k] != f2.get(i, {}).get('checks', {}).get(k)] + [f'{i}.done' for i in f1 if f1[i]['done'] != f2.get(i, {}).get('done')]
        A['idempotent_log'] = dict(ok=not dl, value=dl or 'second apply logs the same notes and check values')
        LOG['created'] = cr; LOG['fixes'] = json.loads(fx); LOG['moved'] = mv
    bad = [f'{fid}.{k}' for fid, r in LOG['fixes'].items() for k, v in r['checks'].items() if not v['ok']]
    bad += [k for k, v in A.items() if not v['ok']]
    LOG['failed'] = bad
    json.dump(LOG, open(LOGF, 'w'), indent=1, default=str)
    log('fixes', len(LOG['fixes']), 'created', len(LOG['created']), 'failed', bad, '->', LOGF)
    if os.environ.get('V8_DECK_PLAN_NO_ASSERT') != '1': assert not bad, f'v8_deck_plan asserts failed: {bad}'
    sc['v8_deck_plan_applied'] = json.dumps(sorted(LOG['fixes']))
    return LOG


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    src, dst = args[0], args[1]
    if os.path.abspath(src) == os.path.abspath(dst) or (os.path.exists(dst) and os.path.samefile(src, dst)): raise SystemExit('refusing to overwrite the input blend')
    bpy.ops.wm.open_mainfile(filepath=src)
    apply()
    bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True)
    print('SAVED', dst, flush=True)
