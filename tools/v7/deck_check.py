"""deck clash + floating check: python3 tools/v7/deck_check.py <blend>
  - clipping: BVH overlap between meshes of DIFFERENT roots in the deck / Master Balcony rail (same-root joinery may touch by design)
  - floating: every deck root must rest on something: rays straight down from its lowest vertices hit another object within 15 mm"""
import bpy, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
dg = bpy.context.evaluated_depsgraph_get()
def root(o):
    while o.parent: o = o.parent
    return o
def bvh(o):
    e = o.evaluated_get(dg); me = e.to_mesh(); M = o.matrix_world
    # shrink 1.5 mm along the vertex normals: faces that merely touch (a plinth on the deck, a post on the upstand) are contact, not clipping
    t = BVHTree.FromPolygons([M @ (v.co - v.normal * 0.0015) for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); e.to_mesh_clear(); return t
PFX = ('Deck & Terrace Garden', 'Master Balcony – teak handrail')
mine = [o for o in bpy.data.objects if o.type == 'MESH' and root(o).name.startswith(PFX) and o.visible_get()]
lo_ = lambda o: min((o.matrix_world @ Vector(c)).z for c in o.bound_box)
near = [o for o in bpy.data.objects if o.type == 'MESH' and o.visible_get() and o.name in {q.name for q in mine} | set()]
others = [o for o in bpy.data.objects if o.type == 'MESH' and o.visible_get() and not root(o).name.startswith(PFX)]
def bb(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]; return Vector([min(c[i] for c in cs) for i in range(3)]), Vector([max(c[i] for c in cs) for i in range(3)])
X0, X1 = Vector((0.5, -9.6, -0.5)), Vector((10.2, 0.2, 3.2))
others = [o for o in others if (lambda b: all(b[1][i] > X0[i] and b[0][i] < X1[i] for i in range(3)))(bb(o))]
T = {o.name: bvh(o) for o in mine + others}; B = {o.name: bb(o) for o in mine + others}
clash = []
allo = mine + others
for i, a in enumerate(mine):
    ra = root(a)
    for b in allo:
        if b is a or (b in mine and mine.index(b) <= i) or root(b) is ra: continue
        A, Bb = B[a.name], B[b.name]
        if any(A[1][k] < Bb[0][k] or Bb[1][k] < A[0][k] for k in range(3)): continue
        if T[a.name].overlap(T[b.name]): clash.append((a.name, b.name))
FOLIAGE = ('fern', 'grass', 'leaves', 'sansevieria', 'Shrub')
clash = [c for c in clash if not (any(k in c[0] for k in FOLIAGE) and any(k in c[1] for k in FOLIAGE))]   # foliage through foliage is planting
print('CLASHES', len(clash))
for c in clash: print('  clash:', c[0], '<->', c[1])
# floating: per deck root, lowest verts must sit on something
from collections import defaultdict
fam = defaultdict(list)
for o in mine: fam[root(o).name].append(o)
scene_t = [(n, t) for n, t in T.items()]
fl = []
for rn, objs in fam.items():
    z0 = min(B[o.name][0].z for o in objs); pts = []
    for o in objs:
        M = o.matrix_world
        pts += [M @ v.co for v in o.data.vertices if (M @ v.co).z < z0 + 0.01]
    pts = pts[:: max(1, len(pts) // 12)]; ok = 0
    for p in pts:
        best = 9
        for n, t in scene_t:
            if n in {o.name for o in objs}: continue
            h = t.ray_cast(p + Vector((0, 0, 0.005)), Vector((0, 0, -1)), 0.05)
            if h[0] is not None: best = min(best, h[3] - 0.005)
        ok += best < 0.015
    if not pts or ok == 0: fl.append((rn, round(z0, 3)))
print('FLOATING', len(fl))
for f in fl: print('  floating:', f)
