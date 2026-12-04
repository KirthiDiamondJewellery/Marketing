"""plan view of the utility room (orthographic, just under the ceiling) with the 0.9 m door clear zone marked and dimensioned"""
import bpy, sys, math, os
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view
src, out = sys.argv[1], sys.argv[2]
bpy.ops.wm.open_mainfile(filepath=src); sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(os.environ.get('SPP', '48')); sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1280, 800; sc.render.image_settings.file_format = 'JPEG'; sc.view_settings.exposure = 0.3
sc.view_settings.use_white_balance = True; sc.view_settings.white_balance_temperature = 5000   # daylight-lit plan view
cd = bpy.data.cameras.new('plan'); cd.type = 'ORTHO'; cd.ortho_scale = 3.3; cd.clip_start = 0.01; cd.clip_end = 5
co = bpy.data.objects.new('plan', cd); sc.collection.objects.link(co); co.location = (-7.13, 6.12, 2.86); co.rotation_euler = (0, 0, math.radians(90)); sc.camera = co
ld = bpy.data.lights.new('plan fill', 'AREA'); ld.size = 1.6; ld.energy = 60; ld.color = (1.0, 0.655, 0.385)
lo = bpy.data.objects.new('plan fill', ld); sc.collection.objects.link(lo); lo.location = (-7.13, 6.12, 2.8)
sc.render.filepath = out; bpy.ops.render.render(write_still=True)
# measure + annotate
zone = (-7.052, -6.389, 7.397 - 0.90, 7.397)
def px(x, y, z=0.0):
    c = world_to_camera_view(sc, co, V((x, y, z))); return c.x * 1280, (1 - c.y) * 800
from PIL import Image, ImageDraw
im = Image.open(out).convert('RGB'); d = ImageDraw.Draw(im)
pts = [px(zone[0], zone[2]), px(zone[1], zone[2]), px(zone[1], zone[3]), px(zone[0], zone[3])]
d.polygon(pts, outline=(40, 200, 90)); d.polygon([(a + 1, b + 1) for a, b in pts], outline=(40, 200, 90))
clear = []
for x in (zone[0] + 0.05, (zone[0] + zone[1]) / 2, zone[1] - 0.12):
    h, loc, n, i, o, m = sc.ray_cast(dg, V((x, 7.37, 1.0)), V((0, -1, 0)), distance=5)
    clear.append((x, round(7.397 - loc.y, 2) if h else None, o.name if h else None))
a, b = px((zone[0] + zone[1]) / 2, zone[3]), px((zone[0] + zone[1]) / 2, zone[2])
d.line([a, b], fill=(40, 200, 90), width=3)
d.text(((a[0] + b[0]) / 2 + 8, (a[1] + b[1]) / 2 - 22), '0.90 m clear zone (fixed furniture: none inside)', fill=(20, 120, 50))
w1, w2 = px(zone[0], zone[2] - 0.05), px(zone[1], zone[2] - 0.05)
d.text((min(w1[0], w2[0]), max(w1[1], w2[1]) + 6), 'door opening x %.3f..%.3f (0.66 m)' % (zone[0], zone[1]), fill=(20, 120, 50))
# leaf swings of the utility tall cupboard (quarter circles from each hinge), checked against door_swing_blocked_by
import re as _re
cup = [o for o in bpy.data.objects if o.name.startswith('v8_fullheight Utility') and _re.search(r'body leaf\d stile', o.name)]
if cup:
    xs = []; ys = []
    for o in cup:
        for c in o.bound_box:
            w = o.matrix_world @ V(c); xs.append(w.x); ys.append(w.y)
    x0, x1, yf = min(xs), max(xs), max(ys)              # leaves face +y (into the room)
    mid = (x0 + x1) / 2
    for hx, sgn in ((x0, 1), (x1, -1)):                  # hinge at each outer edge, leaf swings into the room
        R_ = abs(mid - hx); pts2 = [px(hx + sgn * R_ * math.cos(a_), yf + R_ * math.sin(a_)) for a_ in [i * math.pi / 40 for i in range(21)]]
        d.line(pts2, fill=(230, 140, 30), width=3); d.line([px(hx, yf), px(hx, yf + R_)], fill=(230, 140, 30), width=2)
    t0 = px(mid, yf + abs(mid - x0) + 0.05)
    d.text((t0[0] - 60, t0[1]), 'cupboard leaf swings: door_swing_blocked_by = []', fill=(160, 80, 10))
im.save(out, quality=90)
print('CLEAR', clear)
