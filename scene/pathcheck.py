"""clearance along the camera path: min horizontal distance to geometry at eye and chest height, and blocked lines of sight"""
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, os.environ.get('BLEND', 'out/v4.blend')))
import campath as cp
from mathutils import Vector
sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); bad = []
t = 0.0
while t <= cp.DURATION:
    loc, rot = cp.pose(t); worst = (9, None)
    for z in (1.48, 1.0, 0.5):
        o = Vector((loc.x, loc.y, z))
        for k in range(16):
            a = 2 * math.pi * k / 16; d = Vector((math.cos(a), math.sin(a), 0))
            hit, p, n, i, ob, _ = sc.ray_cast(dg, o, d, distance=2.0)
            if hit and (p - o).length < worst[0]: worst = ((p - o).length, ob.name)
    fwd = rot.to_matrix() @ Vector((0, 0, -1)); hit, p, n, i, ob, _ = sc.ray_cast(dg, loc, fwd, distance=5)
    view = (p - loc).length if hit else 99
    flag = worst[0] < 0.3 or view < 0.8
    if flag or abs(t - round(t)) < 1e-6 and int(round(t)) % 3 == 0: print(f't={t:5.1f} clear={worst[0]:.2f} ({worst[1]})  view={view:.2f} ({ob.name if hit else "-"}) {"<<<" if flag else ""}', flush=True)
    t += 0.25
