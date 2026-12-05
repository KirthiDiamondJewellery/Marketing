"""Per-view white balance from the STYLE RENDER GRADE ladder (apartment-13c 5db0a49 + ee9ea2a):
    python3 v8_living_grade.py chain.blend dir      (dir holds <view>.exr from v8_living_preview.py)
For each view: ray-cast an 80x50 grid to label pixels (plaster / teak / teal limewash), re-apply the view transform at every ladder step
(3000/3250/3500/3800/4200/5000 K) to the scene-linear EXR, and take the LOWEST step (all steps tested, STYLE cea2fe1; if none passes, the smallest total miss) where lit plaster median R-B >= +4, lit teak hue >= 14 deg
and teal limewash (if in frame) hue 165-185. Writes dir/<view>.jpg at the chosen step and dir/grade.md (the per-view table)."""
import bpy, sys, os, colorsys, numpy as np
from mathutils import Vector
LADDER = (3000, 3250, 3500, 3800, 4200, 5000)
blend, d = sys.argv[-2], sys.argv[-1]
here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, 'v8_living_preview.py')).read()
ns = {}; exec(src[src.index('V = {'):src.index('EYE = 1.5') + len('EYE = 1.5')], ns); V, EYE = ns['V'], ns['EYE']
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend)); sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 800, 100
sc.view_settings.use_white_balance = True
cam = bpy.data.objects.new('grade_cam', bpy.data.cameras.new('grade_cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_width = 36; cam.data.sensor_fit = 'HORIZONTAL'
dg = bpy.context.evaluated_depsgraph_get()
TOP_HIDE = ('Living – Ceiling pendant', 'Living – track', 'Ceilings', 'v8_living Brass dome')
def root(o):
    while o.parent: o = o.parent
    return o
def label(ob, idx):
    try: mn = ob.material_slots[ob.data.polygons[idx].material_index].material.name.lower()
    except Exception: mn = ''
    if 'teak' in mn: return 'teak'
    if mn.startswith(('plaster', 'ceiling')) or 'limewash' in mn: return 'plaster'
    return None
def hue(rgb):
    r, g, b = (c / 255 for c in rgb); h = colorsys.rgb_to_hsv(r, g, b)[0] * 360
    return h - 360 if h > 300 else h                                           # magenta-side hues are negative (mauve teak fails the h14 floor)
rows = []
for name, spec in V.items():
    exr = os.path.join(d, f'{name}.exr')
    if not os.path.exists(exr): continue
    xy, txy, lens, shift = spec[:4]; eye = spec[4] if len(spec) > 4 else EYE
    if name == 'top': loc, tgt = Vector((xy[0], xy[1], 2.62)), Vector((txy[0], txy[1], 0.0)); cam.data.type = 'ORTHO'; cam.data.ortho_scale = 5.0
    else: loc, tgt = Vector((xy[0], xy[1], eye)), Vector((txy[0], txy[1], eye)); cam.data.type = 'PERSP'; cam.data.lens = lens
    cam.data.shift_y = shift; cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); bpy.context.view_layer.update()
    tr, br, bl, tl = [cam.matrix_world @ v for v in cam.data.view_frame(scene=sc)]
    lab = {}
    for i in range(80):
        for j in range(50):
            u, v = (i + 0.5) / 80, (j + 0.5) / 50; p = tl + (tr - tl) * u + (bl - tl) * v
            o_, dr = (p, (tgt - loc).normalized()) if name == 'top' else (loc, (p - loc).normalized())
            for _ in range(4):
                hit, hl, nor, idx, ob, M = sc.ray_cast(dg, o_, dr)
                if not hit: break
                if name == 'top' and root(ob).name.startswith(TOP_HIDE) or ob.name.startswith(TOP_HIDE) and name == 'top': o_ = hl + dr * 1e-3; continue
                if ob.hide_render: o_ = hl + dr * 1e-3; continue
                lb = label(ob, idx)
                if lb: lab[(int(u * 1280), int(v * 800))] = lb
                break
    img = bpy.data.images.load(exr); res = {}
    for k in LADDER:
        sc.view_settings.white_balance_temperature = k
        sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
        tmp = os.path.join(d, f'_{name}_{k}.jpg'); img.save_render(tmp, scene=sc)
        from PIL import Image
        a = np.asarray(Image.open(tmp).convert('RGB')).astype(int); os.remove(tmp)
        pl, tk, tl_ = [], [], []
        for (x, y), lb in lab.items():
            px = np.median(a[max(0, y - 2):y + 3, max(0, x - 2):x + 3].reshape(-1, 3), 0)
            mx_, mn_ = px.max(), px.min(); sat = (mx_ - mn_) / max(mx_, 1)
            if lb == 'plaster':
                if 150 <= hue(px) <= 200 and sat > 0.25: tl_.append(px)
                elif sat < 0.45 and 60 < mx_ < 250: pl.append(px)          # lit plaster, not emitters / lamp glow / deep shadow
            elif lb == 'teak' and mx_ > 40: tk.append(px)
        rb = int(np.median([p[0] - p[2] for p in pl])) if len(pl) >= 8 else None
        th = hue(np.median(np.array(tk), 0)) if len(tk) >= 8 else None
        lh = hue(np.median(np.array(tl_), 0)) if len(tl_) >= 8 else None
        miss = (0 if rb is None else max(0, 4 - rb)) + (0 if th is None else max(0, 14 - th)) + (0 if lh is None else max(0, 165 - lh, lh - 185))
        res[k] = dict(rb=rb, teak=th, teal=lh, ok=miss == 0, miss=miss, n=(len(pl), len(tk), len(tl_)))
    # STYLE cea2fe1: every step tested; the lowest that passes all checks, else the smallest total miss
    pick = next((k for k in LADDER if res[k]['ok']), None) or min(LADDER, key=lambda k: (res[k]['miss'], k))
    sc.view_settings.white_balance_temperature = pick; img.save_render(os.path.join(d, f'{name}.jpg'), scene=sc)
    r = res[pick]; rows.append((name, pick, r, res))
    print(name, pick, r, flush=True)
f = lambda v, fmt: '-' if v is None else fmt.format(v)
with open(os.path.join(d, 'grade.md'), 'w') as fh:
    fh.write('| camera | WB (lowest passing step) | lit plaster R-B | lit teak hue | teal limewash hue | steps tried (R-B / teak h / teal h) |\n|---|---|---|---|---|---|\n')
    for name, pick, r, res in rows:
        tried = '; '.join(f"{k}: {f(res[k]['rb'], '{:+d}')} / {f(res[k]['teak'], '{:.0f}')} / {f(res[k]['teal'], '{:.0f}')}{'' if res[k]['ok'] else ' x'}" for k in LADDER)
        fh.write(f"| {name} | {pick} K | {f(r['rb'], '{:+d}')} | {f(r['teak'], '{:.0f}')} | {f(r['teal'], '{:.0f}')} | {tried} |\n")
print(open(os.path.join(d, 'grade.md')).read())
