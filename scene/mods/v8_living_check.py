"""QA for v8_living: python3 v8_living_check.py some.blend  -> intersections, floating, walkway clearances (prints a report, exit 0)"""
import bpy, sys, os, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

blend = sys.argv[1]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend)); dg = bpy.context.evaluated_depsgraph_get()
HERE = os.path.dirname(os.path.abspath(__file__)); log = json.load(open(os.path.join(HERE, 'v8_living.json')))
def fam(o): return [o] + list(o.children_recursive)
def bvh_of(objs):
    V = []; F = []
    for c in objs:
        if c.type != 'MESH' or c.hide_render: continue
        e = c.evaluated_get(dg); me = e.to_mesh(); M = c.matrix_world; off = len(V)
        V += [tuple(M @ v.co) for v in me.vertices]; F += [tuple(off + i for i in p.vertices) for p in me.polygons]; e.to_mesh_clear()
    return (BVHTree.FromPolygons(V, F), np.array(V)) if F else (None, None)
def hb(o):
    _, V = bvh_of(fam(o)); return (V.min(0), V.max(0)) if V is not None else (None, None)
mine = list(dict.fromkeys([n for n in log['created'] if bpy.data.objects.get(n) and bpy.data.objects[n].parent is None and not bpy.data.objects[n].get('v8_cane_solid')] + [m['name'] for m in log['moved'] if bpy.data.objects.get(m['name']) and 'gallery' not in m['name']]))
roots = [o for o in bpy.data.objects if o.parent is None]
skip = ('Floor', 'Ceilings', 'Openings', 'Walls', 'Floor slab')
others = []
for o in roots:
    if o.name in mine or o.name.startswith(skip) or o.type == 'LIGHT' or o.type == 'CAMERA': continue
    lo, hi = hb(o)
    if lo is None: continue
    if hi[0] > 0.6 and lo[0] < 5.0 and hi[1] > -1.0 and lo[1] < 4.5: others.append((o, lo, hi))
walls = bvh_of(fam(bpy.data.objects['Walls']))[0]
_op = (fam(bpy.data.objects['Openings']) if bpy.data.objects.get('Openings') else []) + [x for o in bpy.data.objects if o.parent is None and o.name.startswith('v8_wallfix ') for x in fam(o)]
opens = bvh_of(_op)[0]                                                          # v5 openings + the v8_wallfix rebuilds
B = {}
for n in mine: B[n] = bvh_of(fam(bpy.data.objects[n]))
mine = [n for n in mine if B[n][1] is not None]                              # fully hidden (replaced) fittings have no render geometry
ok = True
print('== bounds / support')
for n in mine:
    b, V = B[n]; lo, hi = V.min(0), V.max(0)
    print(f'{n:52s} x {lo[0]:.3f}..{hi[0]:.3f}  y {lo[1]:.3f}..{hi[1]:.3f}  z {lo[2]:.4f}..{hi[2]:.3f}')
print('== intersections (mine vs walls/openings/other furniture/mine)')
def ov(a, b): return len(a.overlap(b)) if a and b else 0
for n in mine:
    b = B[n][0]
    for nm, w in (('Walls', walls), ('Openings', opens)):
        k = ov(b, w)
        if k: print(f'  !! {n} x {nm}: {k} tri pairs'); ok = False
    lo, hi = B[n][1].min(0), B[n][1].max(0)
    for o, olo, ohi in others:
        if (ohi[:2] < lo[:2] - 0.02).any() or (olo[:2] > hi[:2] + 0.02).any(): continue
        if 'Rug' in o.name or 'Rug' in n: continue                 # legs stand in the rug pile
        if 'Brass dome' in n and o.name.startswith('Living – Ceiling pendant'): print(f'  ok {n} x {o.name}: hangs from its own canopy rod (mount, expected)'); continue
        k = ov(b, bvh_of(fam(o))[0])
        if k: print(f'  !! {n} x {o.name}: {k} tri pairs'); ok = False
for i, a in enumerate(mine):
    for c in mine[i + 1:]:
        if 'Rug' in a or 'Rug' in c: continue          # furniture legs stand in the rug pile (1.4 cm): expected
        k = ov(B[a][0], B[c][0])
        if k: print(f'  !! {a} x {c}: {k} tri pairs'); ok = False
print('== floating (bottom vs floor 0 or the surface directly below)')
allb = [walls] + [bvh_of(fam(o))[0] for o, _, _ in others] + [B[n][0] for n in mine]
for n in mine:
    V = B[n][1]; zmin = V[:, 2].min()
    if 'pendant' in n.lower(): print(f'  {n}: ceiling-hung (from the living beam), not a floor piece'); continue
    if zmin < 0.012: print(f'  {n}: on floor (zmin {zmin:.4f})'); continue
    if V[:, 0].max() > 4.40 and zmin > 0.5:                                    # wall-hung on the brick (face x 4.467)
        gap = 4.467 - V[:, 0].max(); st = 'OK' if 0.0 <= gap <= 0.012 else '!! OFF THE WALL'
        if st != 'OK': ok = False
        print(f'  {n}: wall-hung, gap to brick {gap*1000:.1f} mm  {st}'); continue
    low = V[V[:, 2] < zmin + 0.003]; c = low.mean(0); best = None
    for bb in allb:
        if bb is None or bb is B[n][0]: continue
        h = bb.ray_cast(Vector((c[0], c[1], zmin - 0.0005)), Vector((0, 0, -1)), 0.5)
        if h[0] is not None and (best is None or h[3] < best): best = h[3]
    st = 'OK' if best is not None and best < 0.01 else '!! FLOATING'
    if st != 'OK': ok = False
    print(f'  {n}: zmin {zmin:.4f}, gap to support below {best}  {st}')
print('== clearances (footprints of all furniture in the room, ignoring rugs)')
zones = {'walkway along slider (x1.03..3.0, y-0.38..0.52)': (1.03, -0.38, 3.0, 0.52), 'open slider half approach (x3.0..4.44, y-0.49..0.45)': (3.0, -0.49, 4.44, 0.45),
         'Bed 3 door approach (x3.5..4.49, y3.06..3.98)': (3.5, 3.06, 4.49, 3.98), 'corridor north (x1.03..4.49, y3.06..4.0)': (1.03, 3.06, 4.49, 4.0)}
fp = [(n, B[n][1].min(0), B[n][1].max(0)) for n in mine if 'Rug' not in n] + [(o.name, lo, hi) for o, lo, hi in others if 'Rug' not in o.name and hi[2] - lo[2] > 0.05 and lo[2] < 1.0]
zones['foyer -> living opening (x1.6..2.9, y3.9..4.3)'] = (1.6, 3.9, 2.9, 4.3)
for zn, (x0, y0, x1, y1) in zones.items():
    hits = [n for n, lo, hi in fp if lo[0] < x1 and hi[0] > x0 and lo[1] < y1 and hi[1] > y0 and lo[2] < 1.2 and 'Curtains' not in n]
    print(f'  {zn}: {"clear" if not hits else "!! " + str(hits)}')
    if hits: ok = False
print('== entrance door swing (hinge (3.38, 5.28), leaf 0.94 m, opens into the foyer)')
H = Vector((3.38, 5.28, 0)); fpl = bpy.data.objects.get('Foyer – Plant #9')
for o in ([fpl] if fpl else []) + [bpy.data.objects[n] for n in mine]:
    _, V = bvh_of(fam(o))
    if V is None: continue
    W = V[V[:, 2] < 2.1]; d = np.hypot(W[:, 0] - H.x, W[:, 1] - H.y); inq = (W[:, 0] < H.x) & (W[:, 1] < H.y + 0.05)
    bad = (d < 0.97) & inq
    if bad.any(): print(f'  !! {o.name}: {int(bad.sum())} verts inside the door swing (min dist {d[inq].min():.3f})'); ok = False
    elif o == fpl: print(f'  {o.name}: clear of the swing (min dist {d[inq].min() if inq.any() else 9:.3f})')
print('== chair spacing')
def mind(a, b):
    ba = bvh_of(fam(bpy.data.objects[a]))[0]; _, Vb = bvh_of(fam(bpy.data.objects[b])); best = 9
    for v in Vb[::3]:
        h = ba.find_nearest(Vector(v), 1.0)
        if h[0] is not None: best = min(best, h[3])
    return best
lc = next((n for n in mine if 'Lounge chair' in n), None)
for other in ('Living – Armchair #13', 'Living – Round table #19', 'Living – Pouf #24'):
    if lc and bpy.data.objects.get(other):
        d = mind(lc, other); print(f'  {lc} <-> {other}: {d:.3f} m')
        if other.endswith('#13') and d < 0.25: print('  !! chairs closer than 0.25 m'); ok = False
print('RESULT', 'PASS' if ok else 'ISSUES')
