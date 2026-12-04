"""STYLE RENDER GRADE (apartment-13c 5db0a49+ee9ea2a): per view, lowest ladder step where lit plaster R-B >= +4 (emitters/glow excluded),
lit teak hue >= 14 deg, peacock-teal wall hue 165-185 deg. usage: python3 grade.py blend out.json shot..."""
import bpy, sys, os, math, json, colorsys, statistics
args = sys.argv[1:]; blend, outp, shots = args[0], args[1], args[2:]
sys.path.insert(0, os.path.expanduser('~/w/scene/mods')); sys.path.insert(0, os.path.expanduser('~/w/scene/tools'))
src = open(os.path.expanduser('~/w/work/preview.py')).read()
SHOTS = eval(src[src.index('SHOTS'):].split('=', 1)[1].split('\n}', 1)[0] + '\n}')
bpy.ops.wm.open_mainfile(filepath=blend); sc = bpy.context.scene
import v6_doors; v6_doors.apply(log=lambda *a: None)
c = bpy.data.objects.get('Ceilings')
if c: c.hide_render = False
try:
    import detglass; detglass.fix_scene_glass()
except Exception: pass
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = 10; cy.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 320, 200, 100
sc.render.image_settings.file_format = 'PNG'; sc.render.use_persistent_data = True
sc.view_settings.use_white_balance = True; sc.view_settings.exposure = 0.0
LADDER = (3000, 3250, 3500, 3800, 4200, 5000)
from PIL import Image
cam = sc.camera; res = {}
def kind(m):
    n = m.name.lower()
    if n == 'plaster ext' or 'balcony plaster warm' in n: return 'plaster_ext'
    if n.startswith('plaster') or n.startswith('ceiling'): return 'plaster'
    if 'buta_teal' in n: return 'teal'
    if 'teak' in n: return 'teak'
    return None
for n in shots:
    eye, tgt, lens, shift = SHOTS[n]
    yaw = math.atan2(tgt[1] - eye[1], tgt[0] - eye[0]); cam.location = (eye[0], eye[1], 1.5); cam.rotation_mode = 'XYZ'; cam.rotation_euler = (math.pi / 2, 0, yaw - math.pi / 2)
    cam.data.lens = lens; cam.data.sensor_width = 36; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.shift_x = 0; cam.data.shift_y = shift; cam.data.clip_start = 0.05
    if cam.animation_data: cam.animation_data_clear()
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    fr = [cam.matrix_world @ v for v in cam.data.view_frame(scene=sc)]; mask = {}
    for py in range(0, 200, 2):
        for px in range(0, 320, 2):
            u, v = (px + 0.5) / 320, (py + 0.5) / 200; p = fr[3].lerp(fr[0], u).lerp(fr[2].lerp(fr[1], u), v)
            r = sc.ray_cast(dg, cam.location, (p - cam.location).normalized())
            if not r[0]: continue
            ev = r[4].evaluated_get(dg); mi = ev.data.polygons[r[3]].material_index
            m = ev.material_slots[mi].material if mi < len(ev.material_slots) else None
            k = kind(m) if m else None
            if k: mask.setdefault(k, []).append((px, py))
    rows = []
    for wb in LADDER:
        sc.view_settings.white_balance_temperature = wb; f = f'/tmp/claude-0/s/146363639841/scratchpad/g_{n}_{wb}.png'; sc.render.filepath = f
        bpy.ops.render.render(write_still=True); im = Image.open(f).convert('RGB'); row = {'wb': wb}
        pk = 'plaster' if len(mask.get('plaster', [])) >= 200 else 'plaster_ext'      # the room's own plaster; exterior only on balcony views
        pl = [im.getpixel(q) for q in mask.get(pk, [])]
        pl = [c_ for c_ in pl if max(c_) < 245]; pl.sort(key=sum); lit = pl[len(pl) // 2:]
        row['plaster_rb'] = statistics.median(c_[0] - c_[2] for c_ in lit) if lit else None
        row['plaster_L'] = statistics.median(sum(c_) / 3 for c_ in lit) if lit else None
        for k in ('teak', 'teal'):
            px = [im.getpixel(q) for q in mask.get(k, [])]; px.sort(key=sum); lit_ = px[len(px) // 2:]
            hs = [colorsys.rgb_to_hsv(*(x / 255 for x in c_))[0] * 360 for c_ in lit_ if max(c_) - min(c_) > 12]
            if k == 'teal': hs = [h for h in hs if 120 <= h <= 230]
            row[k + '_h'] = round(statistics.median(hs), 1) if len(hs) >= 8 else None
        row['teal_frac'] = round(len(mask.get('teal', [])) / (160 * 100), 3)
        row['pass'] = (row['plaster_rb'] is None or row['plaster_rb'] >= 4) and (row['teak_h'] is None or row['teak_h'] >= 14) and (row['teal_h'] is None or 165 <= row['teal_h'] <= 185)
        rows.append(row); print(n, row, flush=True)
    pick = next((r_ for r_ in rows if r_['pass']), None)
    if pick is None and rows[0]['teal_frac'] > 0.15: pick = next(r_ for r_ in rows if r_['wb'] == 3500); pick = dict(pick, note='teal > 15 % of frame and no step passes -> 3500 K')
    if pick is None: pick = dict(rows[-1], note='no step passes all checks -> 5000 K')
    ev = 0.0
    if pick['wb'] in (4200, 5000) and pick['plaster_L'] is not None and pick['plaster_L'] < 150: ev = 0.5 if pick['plaster_L'] < 110 else 0.25
    res[n] = dict(pick, ev=ev, ladder=rows); print('PICK', n, pick['wb'], 'EV', ev, flush=True)
json.dump(res, open(outp, 'w'), indent=1)
