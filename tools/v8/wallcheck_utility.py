"""W wall (wet kitchen / Utility, x -6.389..-6.289) solidity: ray grid from both sides; leftover faces; stray objects in the strip"""
import bpy, sys
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1]); sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
Y0, Y1, HD = 5.473, 6.307, 2.40; holes = []; n = 0
for side, x, d in (('wet', -6.25, Vector((-1, 0, 0))), ('utility', -6.43, Vector((1, 0, 0)))):
    for iy in range(0, 51):
        y = 4.82 + iy * 0.05
        for iz in range(1, 58):
            z = iz * 0.05; n += 1
            inop = Y0 + 0.01 < y < Y1 - 0.01 and z < HD - 0.01
            h, loc, nrm, i, o, m = sc.ray_cast(dg, Vector((x, y, z)), d, distance=0.12)
            if not h and not inop: holes.append((side, round(y, 2), round(z, 2)))
            if h and inop and o.name == 'Walls': holes.append(('wall-in-opening', side, round(y, 2), round(z, 2)))
print('rays', n, 'holes/unexpected', len(holes), holes[:20])
w = bpy.data.objects['Walls']; mw = w.matrix_world; lf = []
for p in w.data.polygons:
    c = mw @ p.center
    if -6.384 < c.x < -6.294 and 4.80 < c.y < 7.39:
        nz = abs(p.normal.z)
        if nz > 0.9 and abs(c.z - HD) < 0.005 and Y0 < c.y < Y1: continue          # the new head soffit
        if nz > 0.9 and (c.z < 0.005 or c.z > 2.895): continue                      # floor / ceiling caps
        if abs(p.normal.y) > 0.9 and (abs(c.y - Y0) < 0.003 or abs(c.y - Y1) < 0.003): continue   # jamb returns
        lf.append((round(c.x, 3), round(c.y, 3), round(c.z, 3), tuple(round(v, 2) for v in p.normal)))
print('leftover Walls faces inside the strip:', len(lf), lf[:12])
for o in bpy.data.objects:
    if o.type != 'MESH' or o.name == 'Walls' or not o.visible_get(): continue
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector([min(p[i] for p in bb) for i in range(3)]); hi = Vector([max(p[i] for p in bb) for i in range(3)])
    if lo.x > -6.40 and hi.x < -6.28 and hi.y > 4.8 and lo.y < 7.4 and not o.name.startswith('Door Utility'):
        print('object in strip:', o.name, [round(v, 3) for v in lo], [round(v, 3) for v in hi])
