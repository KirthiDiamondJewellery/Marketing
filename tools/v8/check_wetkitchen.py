"""BVH overlap + floating check for wet-kitchen package objects"""
import bpy, sys, bmesh
from mathutils.bvhtree import BVHTree
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
dg = bpy.context.evaluated_depsgraph_get()
def fam(o): return [o] + [q for c in o.children for q in fam(c)]
roots = [bpy.data.objects.get(n) for n in ('Wet kitchen fitout', 'Wet kitchen pantry', 'Utility door – teak casing', 'Kitchen arch – teak skirting')]
objs = [q for r in roots if r for q in fam(r) if q.type == 'MESH']
objs += [bpy.data.objects[n] for n in ('Kitchen arch wall', 'Passage arch wall') if n in bpy.data.objects]
def bvh(o):
    bm = bmesh.new(); bm.from_object(o, dg); bm.transform(o.matrix_world); t = BVHTree.FromBMesh(bm); bb = [v.co.copy() for v in bm.verts]; bm.free()
    lo = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb))); hi = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    return t, lo, hi
T = {o.name: bvh(o) for o in objs if len(o.data.polygons)}
# neighbours: all meshes in scene near the wet kitchen
others = [o for o in bpy.data.objects if o.type == 'MESH' and o.name not in T and o.visible_get()]
names = list(T)
hits = []
for i, a in enumerate(names):
    ta, la, ha = T[a]
    for b in names[i + 1:]:
        tb, lb, hb = T[b]
        if any(la[k] > hb[k] or lb[k] > ha[k] for k in range(3)): continue
        n = len(ta.overlap(tb))
        if n: hits.append((n, a, b))
for o in others:
    try: t, lo, hi = bvh(o)
    except Exception: continue
    for a in names:
        ta, la, ha = T[a]
        if any(la[k] > hi[k] or lo[k] > ha[k] for k in range(3)): continue
        n = len(ta.overlap(t))
        if n: hits.append((n, a, o.name))
for h in sorted(hits, reverse=True): print('OVERLAP %5d  %s  <->  %s' % h)
# floating: from just above each piece's lowest point (several xy samples), the first non-self hit below must be within 4 mm
sc = bpy.context.scene
def down(o, x, y, z):
    p = Vector((x, y, z)); left = 0.3
    while left > 0:
        h, loc, n, i, ob, m = sc.ray_cast(dg, p, Vector((0, 0, -1)), distance=left)
        if not h: return None
        if ob.name != o: return z - loc.z
        left -= (p.z - loc.z) + 1e-4; p = loc - Vector((0, 0, 1e-4))
    return None
for a in names:
    o = bpy.data.objects[a]; t, lo, hi = T[a]
    if hi.z - lo.z > 2.0 or lo.z < 0.005: continue
    bm = bmesh.new(); bm.from_object(o, dg); bm.transform(o.matrix_world)
    low = sorted(bm.verts, key=lambda v: v.co.z)[:12]; zmin = low[0].co.z
    gaps = [down(a, v.co.x, v.co.y, zmin + 0.002) for v in low if v.co.z < zmin + 0.003]; bm.free()
    g = min([x for x in gaps if x is not None], default=None)
    if g is None or g > 0.006:
        side = any(sc.ray_cast(dg, (lo + hi) / 2, d, distance=0.8)[4] not in (None, o) for d in (Vector((1,0,0)),Vector((-1,0,0)),Vector((0,1,0)),Vector((0,-1,0)),Vector((0,0,1))))
        print('FLOAT?' if not side else 'hung/side', a, 'gap', None if g is None else round(g, 4), tuple(round(v, 3) for v in lo))
print('CHECK DONE', len(names), 'objects')
