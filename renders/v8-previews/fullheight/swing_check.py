import bpy, sys, math, re
sys.path.insert(0, '/root/w/scene/mods')
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
import v8_fullheight as m
dg = bpy.context.evaluated_depsgraph_get()
def world_tris(objs, M=Matrix.Identity(4)):
    vs, fs = [], []
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world; b = len(vs)
        vs += [M @ (mw @ v.co) for v in me.vertices]; fs += [tuple(b + i for i in p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return vs, fs
def swing(label, parts, knob, front, targets, angles=(30, 60, 90)):
    lo, hi = m._wbbox(parts); c = (lo + hi) / 2
    ax = 0 if (hi.x - lo.x) > (hi.y - lo.y) else 1                        # width axis of the leaf
    kp = (m._wbbox([knob])[0] + m._wbbox([knob])[1]) / 2
    hinge_w = lo[ax] if kp[ax] > c[ax] else hi[ax]                          # hinge on the edge away from the knob
    face = hi if front[1 - ax] > 0 else lo
    hp = Vector((0, 0, 0)); hp[ax] = hinge_w; hp[1 - ax] = face[1 - ax]
    tv, tf = world_tris(targets); bt = BVHTree.FromPolygons(tv, tf)
    for sgn in (1, -1):                                                     # pick the rotation sense that swings the leaf out to the front
        R = Matrix.Translation(hp) @ Matrix.Rotation(math.radians(90 * sgn), 4, 'Z') @ Matrix.Translation(-hp)
        if (R @ c - c).dot(front) > 0: break
    res = []
    for a in angles:
        R = Matrix.Translation(hp) @ Matrix.Rotation(math.radians(a * sgn), 4, 'Z') @ Matrix.Translation(-hp)
        vs, fs = world_tris(parts + [knob], R); bl = BVHTree.FromPolygons(vs, fs)
        hit = bool(bl.overlap(bt)); d = min(bt.find_nearest(v)[3] for v in vs[::3])
        res.append((a, hit, round(d, 3)))
    print('SWING', label, 'hinge', tuple(round(x, 3) for x in hp[:2]), 'knob side', 'E/N' if kp[ax] > c[ax] else 'W/S', '->', res)
def objs(prefix, pat): return [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(prefix) and re.search(pat, o.name)]
# utility cupboard leaves vs the utility door (leaf, lining, handle, hinges) and everything else nearby
U = 'v8_fullheight Utility / Drying tall cupboard '
door = [o for o in bpy.data.objects if o.type == 'MESH' and 'Door Utility / Drying – Wet Kitchen' in o.name]
for tier in ('body', 'loft'):
    for k in (0, 1):
        parts = objs(U, rf'{tier} leaf{k} '); kn = objs(U, rf'{tier} knob{k}$')
        if parts and kn: swing(f'utility {tier} leaf{k}', parts, kn[0], Vector((0, 1, 0)), door)
# Bed 2 south end leaves (rehinged) vs sconce + ledge
W = 'v8_fullheight Bedroom 2 – Wardrobe #98 '
fix = [o for o in bpy.data.objects if o.type == 'MESH' and re.search(r'v8_rooms Bedroom 2 (sconce|bedside ledge|ledge)', o.name) and ' W' not in o.name]
for tier in ('door', 'lower'):
    parts = objs(W, rf'{tier} leaf3 '); kn = objs(W, rf'{tier} pull3 (ring|rosette)')
    if parts and kn: swing(f'bed2 {tier} leaf3 (rehinged)', parts, kn[0], Vector((-1, 0, 0)), fix)
