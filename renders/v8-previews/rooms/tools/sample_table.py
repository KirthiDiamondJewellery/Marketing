"""per shot: raycast a pixel grid, find pixels whose first hit uses a target material, report the median of the
brighter half (lit area) of those render pixels. usage: python3 sample_table.py blend render_dir shot..."""
import bpy, sys, os, math, statistics
from mathutils import Vector
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
blend, rdir, shots = args[0], args[1], args[2:]
sys.path.insert(0, os.path.expanduser('~/w/scene/mods')); sys.path.insert(0, os.path.expanduser('~/w/scene/tools'))
src = open(os.path.expanduser('~/w/work/preview.py')).read()
SHOTS = eval(src[src.index('SHOTS'):].split('=', 1)[1].split('\n}', 1)[0] + '\n}')
bpy.ops.wm.open_mainfile(filepath=blend); sc = bpy.context.scene
import v6_doors; v6_doors.apply(log=lambda *a: None)
T = {'Plaster Paint Bedroom 2': '#e9dfcf', 'Plaster Paint Bedroom 3': '#e9dfcf', 'Plaster Paint Family Lounge': '#e9dfcf', 'Plaster Paint Living': '#e9dfcf',
     'v8_rooms ivory linen': '#efe8da', 'v8_rooms terracotta handloom': '#b5562f', 'v8_rooms rani khadi kantha': '#b8306e', 'v8 old teak': '#7a4e2c',
     'v8_rooms aged terracotta': '#a65a3c', 'v8_rooms old teak oiled': '#7a4f2c', 'v8_rooms shade rani linen': 'rani', 'v8_rooms ikat teal saffron': 'ikat (teal #1f6f6a ground)', 'v8_rooms block print mustard teal': '#d4a22a ground', 'v8_rooms headboard mustard upholstery': '#c9961c', 'v8_rooms balcony plaster warm': '#e9dfcf', 'v8_rooms stool cushion terracotta': '#b5562f'}
from PIL import Image
cam = sc.camera; sc.render.resolution_x, sc.render.resolution_y = 1280, 800
for n in shots:
    eye, tgt, lens, shift = SHOTS[n]
    yaw = math.atan2(tgt[1] - eye[1], tgt[0] - eye[0]); cam.location = (eye[0], eye[1], 1.5); cam.rotation_mode = 'XYZ'; cam.rotation_euler = (math.pi / 2, 0, yaw - math.pi / 2)
    cam.data.lens = lens; cam.data.sensor_width = 36; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.shift_x = 0; cam.data.shift_y = shift
    if cam.animation_data: cam.animation_data_clear()
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    fr = [cam.matrix_world @ v for v in cam.data.view_frame(scene=sc)]
    im = Image.open(os.path.join(rdir, n + '.jpg')).convert('RGB'); acc = {}
    for py in range(2, 800, 5):
        for px in range(2, 1280, 5):
            u, v = px / 1280, py / 800; p = fr[3].lerp(fr[0], u).lerp(fr[2].lerp(fr[1], u), v)
            r = sc.ray_cast(dg, cam.location, (p - cam.location).normalized())
            if not r[0]: continue
            ev = r[4].evaluated_get(dg); mi = ev.data.polygons[r[3]].material_index
            m = ev.material_slots[mi].material if mi < len(ev.material_slots) else None
            if m and m.name in T: acc.setdefault(m.name, []).append(im.getpixel((px, py)))
    for mn, px in sorted(acc.items()):
        if len(px) < 12: continue
        px.sort(key=lambda c: sum(c)); lit = px[len(px) // 2:]
        med = tuple(int(statistics.median(c[i] for c in lit)) for i in range(3))
        print(f'{n} | {mn} | target {T[mn]} | sampled #{med[0]:02x}{med[1]:02x}{med[2]:02x} | {len(px)} px', flush=True)
