"""usage: python3 check.py blend  -> applies v6_doors (render state) then tests v8_rooms objects for wall/furniture intersections and floating"""
import bpy, sys, os, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path[:0]=[os.path.expanduser('~/w/scene/mods'), os.path.expanduser('~/w/scene/tools')]
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
import v6_doors; v6_doors.apply(log=lambda *a: None)
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
rep=json.load(open(os.path.expanduser('~/w/scene/mods/v8_rooms.json')))
def fam(o): return [o]+list(o.children_recursive)
def bvh(objs):
    vs=[];ps=[]
    for o in objs:
        if o.type!='MESH': continue
        ev=o.evaluated_get(dg); me=ev.to_mesh(); n=len(vs)
        vs+= [o.matrix_world@v.co for v in me.vertices]; ps+=[tuple(i+n for i in p.vertices) for p in me.polygons]; ev.to_mesh_clear()
    return BVHTree.FromPolygons(vs,ps) if ps else None, vs
def bb(objs):
    lo=Vector((1e9,)*3); hi=-lo
    for q in objs:
        if q.type!='MESH': continue
        for c in q.bound_box:
            w=q.matrix_world@Vector(c); lo=Vector(map(min,lo,w)); hi=Vector(map(max,hi,w))
    return lo,hi
roots=[o for o in bpy.data.objects if o.parent is None]
SKIP=('Floor','Ceilings','Rug','rug','dhurrie','runner','World','Camera','Sun','Lamp ')
names=sorted({m['name'] for m in rep['moved']}|{c['name'] for c in rep['created'] if not c['name'].startswith('material')})
names=[n for n in names if bpy.data.objects.get(n) and bpy.data.objects[n].parent is None and 'Rug' not in n]
# Openings children are separate 'items' (doors, windows)
items=[]
for r in roots:
    if r.name=='Openings': items+= list(r.children)
    elif not r.name.startswith(SKIP): items.append(r)
wb,_=bvh([bpy.data.objects['Walls']])
for n in names:
    o=bpy.data.objects[n]; F=fam(o); lo,hi=bb(F)
    if lo.x>1e8: continue
    t,vs=bvh(F); res=[]
    if wb and t:
        k=len(t.overlap(wb));
        if k: res.append(f'WALL x{k}')
    for it in items:
        if it is o or it.name.startswith('Walls') or it in F: continue
        G=fam(it); l2,h2=bb(G)
        if l2.x>1e8 or any(l2[i]>hi[i]+0.002 or h2[i]<lo[i]-0.002 for i in range(3)): continue
        t2,_=bvh(G)
        if t2 and t:
            k=len(t.overlap(t2))
            if k: res.append(f'{it.name} x{k}')
            else: res.append(f'(bbox-near {it.name})')
    # floating: lowest vertex z vs ground below it
    zmin=min(v.z for v in vs) if vs else 0
    low=[v for v in vs if v.z<zmin+0.01]; c=sum(low,Vector())/len(low) if low else Vector()
    gz=None
    for q in bpy.data.objects:
        if q.type!='MESH' or q in F: continue
        ev=q.evaluated_get(dg); inv=q.matrix_world.inverted()
        h,loc,*_=ev.ray_cast(inv@Vector((c.x,c.y,zmin+0.005)), inv.to_3x3()@Vector((0,0,-1)))
        if h:
            z=(q.matrix_world@loc).z
            if gz is None or z>gz: gz=z
    fl='' if gz is None else f'bottom {zmin:.3f} ground {gz:.3f} gap {zmin-gz:+.3f}'
    print(f'{n:55s} [{lo.x:.2f},{lo.y:.2f},{lo.z:.2f}]..[{hi.x:.2f},{hi.y:.2f},{hi.z:.2f}] {fl} | '+(', '.join(res) or 'clear'))
