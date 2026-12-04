"""geometry QA for v8_baths: python3 v8_baths_check.py out.blend report.json
For every object v8_baths created or moved: (1) penetration into Walls or other furniture (mesh shrunk 2 mm about its centre, so flush contact
is not counted), (2) floating: the piece must reach the floor (z < 1 cm), a wall / ceiling plane of its room (within 1 cm), or rest on a mesh
(ray down from its lowest point hits within 1 cm)."""
import bpy, sys, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, __import__('os').path.dirname(__file__))
import v8_baths as P
def wverts(o, shrink=0.0):
    me = o.evaluated_get(dg).to_mesh(); M = o.matrix_world
    vs = [M @ v.co for v in me.vertices]; polys = [tuple(p.vertices) for p in me.polygons]; o.evaluated_get(dg).to_mesh_clear()
    if shrink and vs:      # shrink every loose part about its own centre
        par = list(range(len(vs)))
        def fd(i):
            while par[i] != i: par[i] = par[par[i]]; i = par[i]
            return i
        for pl in polys:
            for a in pl[1:]: par[fd(a)] = fd(pl[0])
        isl = {}
        for i in range(len(vs)): isl.setdefault(fd(i), []).append(i)
        out = list(vs)
        for ids in isl.values():
            pv = [vs[i] for i in ids]
            lo = Vector([min(v[k] for v in pv) for k in range(3)]); hi = Vector([max(v[k] for v in pv) for k in range(3)]); c = (lo + hi) / 2; d = hi - lo
            f = [max(0.0, (d[k] - 2 * shrink) / d[k]) if d[k] > 1e-6 else 1.0 for k in range(3)]
            for i in ids: out[i] = c + Vector([(vs[i] - c)[k] * f[k] for k in range(3)])
        vs = out
    return vs, polys
def bvh(o, shrink=0.0):
    vs, ps = wverts(o, shrink); return BVHTree.FromPolygons(vs, ps) if ps else None, vs
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); dg = bpy.context.evaluated_depsgraph_get()
rep = json.load(open(sys.argv[2]))
names = set(rep['created']) | {m['name'] for m in rep['moved']}
targets = []
for n in names:
    o = bpy.data.objects.get(n)
    if not o: continue
    for q in [o] + list(o.children_recursive):
        if q.type == 'MESH' and q not in targets: targets.append(q)
walls = bpy.data.objects['Walls']; WB, _ = bvh(walls)
others = [o for o in bpy.data.objects if o.type == 'MESH' and (o not in targets or True) and o.name != 'Walls' and not o.name.startswith(('Floor', 'Ceiling')) and o.visible_get()]
def bb(vs): return Vector([min(v[i] for v in vs) for i in range(3)]), Vector([max(v[i] for v in vs) for i in range(3)])
ob = {}
for o in others:
    vs, _ = wverts(o)
    if vs: ob[o] = bb(vs)
problems = []; ok = 0
for t in targets:
    tb, tvs = bvh(t, 0.002)
    if not tb: continue
    lo, hi = bb(wverts(t)[0])
    room = next((r for r, (x0, y0, x1, y1) in P.RECT.items() if x0 - 0.3 < (lo.x + hi.x) / 2 < x1 + 0.3 and y0 - 0.3 < (lo.y + hi.y) / 2 < y1 + 0.3), None)
    w = len(tb.overlap(WB))
    if w and not t.name.startswith('Vent '): problems.append((t.name, 'walls', w))
    for o, (olo, ohi) in ob.items():
        if any(hi[i] < olo[i] or lo[i] > ohi[i] for i in range(3)): continue
        if o is t or (o.parent and t.parent and o.parent == t.parent): continue
        ob_, _ = bvh(o); n = len(tb.overlap(ob_)) if ob_ else 0
        if n: problems.append((t.name, o.name, n))
    ok += 1
roots = [bpy.data.objects[n] for n in names if bpy.data.objects.get(n) and (bpy.data.objects[n].parent is None or bpy.data.objects[n].parent.name not in names)]
for r in roots:
    ms = [q for q in [r] + list(r.children_recursive) if q.type == 'MESH']
    if not ms: continue
    vs = [v for q in ms for v in wverts(q)[0]]; lo, hi = bb(vs)
    room = next((k for k, (x0, y0, x1, y1) in P.RECT.items() if x0 - 0.3 < (lo.x + hi.x) / 2 < x1 + 0.3 and y0 - 0.3 < (lo.y + hi.y) / 2 < y1 + 0.3), None)
    why = 'floor' if lo.z < 0.01 else 'ceiling' if hi.z > 2.89 else None
    if room and not why:
        x0, y0, x1, y1 = P.RECT[room]; dmin = min(abs(lo.x - x0), abs(hi.x - x1), abs(lo.y - y0), abs(hi.y - y1))
        if dmin < 0.01: why = 'wall %.4f' % dmin
    if not why and (r.name.startswith('Vent ') or r.name.endswith((' backer', ' backing'))): why = 'set in the wall opening'
    if not why:      # wall-mounted on a cladding / other piece: a bbox face flush (1 cm) with another object's bbox face
        for o2, (olo, ohi) in ob.items():
            if o2 in ms: continue
            ov = [min(hi[k], ohi[k]) - max(lo[k], olo[k]) for k in range(3)]
            for k in range(3):
                if all(ov[j] > 0.005 for j in range(3) if j != k) and (abs(lo[k] - ohi[k]) < 0.01 or abs(hi[k] - olo[k]) < 0.01): why = 'mounted on ' + o2.name
            if not why and ov[0] > 0 and ov[1] > 0 and olo.z - 0.01 < hi.z < ohi.z + 0.01 and lo.z < olo.z: why = 'hanging from ' + o2.name
            if why: break
    if not why:
        c = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2))
        for o2, (olo, ohi) in ob.items():
            if olo.x <= c.x <= ohi.x and olo.y <= c.y <= ohi.y and abs(ohi.z - lo.z) < 0.01: why = 'on ' + o2.name; break
    print('  support', r.name, why, [round(v, 3) for v in (*lo, *hi)])
    if not why: problems.append((r.name, 'FLOATING', round(lo.z, 3)))
print('checked', ok, 'meshes')
for p in problems: print('  !!', *p)
print('PROBLEMS', len(problems))
