"""clearance along the camera path (every 0.05 s): XY distance from the camera to the bbox of every tall object family (>1.0 m) and every curtain cloth"""
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'mods')]
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, os.environ.get('BLEND', 'out/v4.blend')))
import campath as cp, common as C
from mathutils import Vector
bpy.context.view_layer.update()
boxes = []
for r in [o for o in bpy.data.objects if o.parent is None and o.type == 'EMPTY' and ' – ' in o.name]:
    fam = [o for o in C.family(r) if o.type == 'MESH']
    if not fam: continue
    lo, hi = C.bounds(fam)
    if hi.z - max(lo.z, 0) > 1.0 and hi.z > 1.0 and lo.z < 1.6: boxes.append((r.name, lo, hi))
for o in bpy.data.objects:
    if '_cloth' in o.name and o.type == 'MESH': lo, hi = C.bounds([o]); boxes.append((o.name, lo, hi))
bad = 0; t = 0.0; worst = {}
while t <= cp.DURATION:
    loc, _ = cp.pose(t)
    for nm, lo, hi in boxes:
        dx = max(lo.x - loc.x, 0, loc.x - hi.x); dy = max(lo.y - loc.y, 0, loc.y - hi.y); d = math.hypot(dx, dy)
        if d < 0.45:
            bad += 1
            if nm not in worst or d < worst[nm][0]: worst[nm] = (d, t)
    t += 0.05
for nm, (d, t) in sorted(worst.items(), key=lambda kv: kv[1][1]): print(f'  t={t:5.2f}  {d:.2f} m  {nm}')
print('violations', bad, 'samples; duration', round(cp.DURATION, 2))
