"""Geometry check for v8_nursery on a blend: BVH overlaps (created roots vs walls / other furniture / each other), floating, clearances."""
import bpy, sys, json, itertools
from mathutils import Vector
from mathutils.bvhtree import BVHTree
path = sys.argv[1]; bpy.ops.wm.open_mainfile(filepath=path)
dg = bpy.context.evaluated_depsgraph_get()
PFX = 'v8_nursery '
def fam(o):
    out, st = [], [o]
    while st:
        q = st.pop(); out.append(q); st.extend(q.children)
    return out
def bvh(objs):
    verts, polys = [], []
    for o in objs:
        if o.type != 'MESH': continue
        me = o.evaluated_get(dg).to_mesh(); M = o.matrix_world; b = len(verts)
        verts += [M @ v.co for v in me.vertices]; polys += [[b + i for i in p.vertices] for p in me.polygons]
        o.evaluated_get(dg).to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys) if polys else None, verts
def bb(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])
roots = [o for o in bpy.data.objects if o.name.startswith(PFX) and o.parent is None and o.type == 'EMPTY']
R = {r.name[len(PFX):]: [q for q in fam(r) if q.type == 'MESH'] for r in roots}
R = {k: v for k, v in R.items() if v}
T = {k: bvh(v)[0] for k, v in R.items()}
walls = bvh([bpy.data.objects['Walls']])[0]
x0, y0, x1, y1 = -7.869, -0.283, -3.569, 3.067
others = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.name.startswith(PFX): continue
    r = o
    while r.parent: r = r.parent
    if r.name in ('Walls', 'Floor', 'Floor slab', 'Ceilings') or r.name.startswith('Floor '): continue
    lo, hi = bb([o])
    if hi.x < x0 - 0.05 or lo.x > x1 + 0.05 or hi.y < y0 - 0.05 or lo.y > y1 + 0.05: continue
    others.setdefault(r.name, []).append(o)
OT = {k: bvh(v)[0] for k, v in others.items()}
res = {}
for k, t in T.items():
    lo, hi = bb(R[k]); e = {'bounds': [[round(v, 3) for v in lo], [round(v, 3) for v in hi]]}
    if k not in ('Wall treatment', 'Sage drapes', 'Herringbone floor', 'Sage joinery') and t and walls: e['walls'] = len(t.overlap(walls))
    e['furniture'] = {n: len(t.overlap(ot)) for n, ot in OT.items() if ot and len(t.overlap(ot))}
    e['pkg'] = {n: len(t.overlap(T[n])) for n in T if n != k and T[n] and len(t.overlap(T[n]))}
    e['bottom_z'] = round(lo.z, 4)
    res[k] = e
for k, v in res.items(): print(k, json.dumps(v))
# clearances
def box_clear(name, lo, hi):
    hits = []
    for k, objs in list(R.items()) + list(others.items()):
        if k in ('Wall treatment', 'Sage drapes', 'Chandelier', 'Herringbone floor', 'Dhurrie rug', 'Fill lights') or k.startswith('Bedroom 1 – Curtains') or k == 'Openings': continue
        for o in objs:
            a, b = bb([o])
            if a.x < hi[0] and b.x > lo[0] and a.y < hi[1] and b.y > lo[1] and a.z < 1.8 and b.z > 0.02: hits.append((k, o.name)); break
    print('CLEAR ZONE', name, 'OK' if not hits else hits)
box_clear('joinery front 0.8 m', (-4.17 - 0.8, 0.58), (-4.17, 3.04))
box_clear('bath1 door', (-7.84, 2.2), (-7.07, 3.067))
box_clear('bedroom door swing', (-4.569, -0.283), (-3.769, 0.52))
