import bpy, sys, bmesh
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1]); dg = bpy.context.evaluated_depsgraph_get()
def bvh(o):
    bm=bmesh.new(); bm.from_object(o, dg); bm.transform(o.matrix_world); t=BVHTree.FromBMesh(bm); bm.free(); return t
D='Door Utility / Drying – Wet Kitchen'
movers=[bpy.data.objects[D+' leaf'], bpy.data.objects[D+' handle']]
others=[o for o in bpy.data.objects if o.type=='MESH' and o.visible_get() and not o.name.startswith(D) and o.name not in ('Floor','Floor slab','Ceilings')]
for m in movers:
    tm=bvh(m)
    for o in others:
        n=len(tm.overlap(bvh(o)))
        if n: print('CLASH', m.name, '<->', o.name, n)
import math
l=bpy.data.objects[D+' leaf']; dome=bpy.data.objects['v8_walkin_pantry utility door stop dome']
# distance from dome to leaf surface
t=bvh(l); loc,nrm,i,dist=t.find_nearest(dome.matrix_world.translation + __import__('mathutils').Vector((0,0,0.02)))
print('stop->leaf distance %.4f' % dist)
print('done')
