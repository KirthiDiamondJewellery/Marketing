"""re-grade v8_baths previews from their linear EXRs (no re-render): python3 v8_baths_grade.py in.blend exrdir outdir [view ...]
STYLE c3ca23e + 5db0a49: ladder 3000/3250/3500/3800/4200/5000 K (higher = warmer); per view take the LOWEST step where
 (a) lit plaster / wall finish median R-B >= +4 (8-bit, emitters excluded), (b) teal h165-185 where a teal wall is present,
 (c) lit teak (old teak, door teak, teak reeds) median hue >= 14 deg. EV is added only at 4200 / 5000 (+0.25 if the frame is dim).
Object masks come from ray casts through the preview camera, so each test reads only its own surfaces."""
import bpy, sys, os, math, json, colorsys
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v8_baths_preview as P
LADDER = (3000, 3250, 3500, 3800, 4200, 5000)
# r7 coordinator: lamp-lit views 3500 K; master views 3000 K so the (greyer) verde stays in its h99-109 hero band
WB_FORCE = {v: 3500 for v in ('bath1_shower', 'bath1_vanity', 'bath2_sconce', 'bath2_vanity', 'bath2_vent', 'bath3_shower', 'bath3_vanity', 'powder_door', 'powder_pier', 'powder_shelf')}
WB_FORCE.update({v: 3000 for v in ('master_mosaic', 'master_shower', 'master_vanity', 'master_wide')})
EV_OVERRIDE = {'bath3_vanity': 0.5, 'bath3_shower': 0.5}   # coordinator r6: Bath 3 +0.5 EV (dim, brick-lined)

def masks(sc, cam, cd, view, step=5):
    loc, look, lens, sh = P.VIEWS[view]; cam.location = loc; cd.lens = lens; cd.shift_y = sh; cd.shift_x = 0.0
    cam.rotation_euler = (math.pi / 2, 0.0, math.atan2(look[1] - loc[1], look[0] - loc[0]) - math.pi / 2)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    tr, br, bl, tl = [cam.matrix_world @ v for v in cd.view_frame(scene=sc)]; o = cam.matrix_world.translation
    cls = {'wall': [], 'teak': [], 'verde': [], 'teal': []}
    for py in range(2, 800, step):
        for px in range(2, 1280, step):
            u, v = px / 1280, py / 800; p = tl.lerp(tr, u).lerp(bl.lerp(br, u), v)
            ok, l, n, i, ob, mi = sc.ray_cast(dg, o, (p - o).normalized())
            if not ok or ob.type != 'MESH': continue
            mats = [m for m in ob.data.materials if m]
            mm = (ob.material_slots[ob.data.polygons[i].material_index].material if ob.data.polygons and i < len(ob.data.polygons) and ob.material_slots else (mats[0] if mats else None)) if mats else None
            nm = (mm.name.lower() if mm else '') + ' ' + ob.name.lower()
            if any(k in nm for k in ('globe', 'lens', 'led', 'louvre', 'opal', 'glow', 'mirror glass', 'emit')): continue
            if 'teak' in nm or 'reed' in nm: cls['teak'].append((px, py))
            elif 'verde' in nm: cls['verde'].append((px, py))
            elif 'teal' in nm or 'peacock lime' in nm: cls['teal'].append((px, py))
            elif ob.name == 'Walls' or any(k in nm for k in ('plaster', 'relief', 'zellige', 'tile', 'limewash', 'paint', 'wallpaper', 'mural', 'backer', 'wall')): cls['wall'].append((px, py))
    return cls

def stats(im, pts, lit=True):
    px = [im.getpixel(q) for q in pts]
    if len(px) < 30: return None
    px.sort(key=sum); px = px[len(px) // 3:] if lit else px          # lit part: drop the darkest third
    rb = sorted(r - b for r, g, b in px)[len(px) // 2]
    hs = sorted(colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)[0] * 360 for r, g, b in px)
    return {'rb': rb, 'hue': round(hs[len(hs) // 2], 1), 'n': len(px)}

def main(a):
    from PIL import Image
    src, exrd, outd = a[0], a[1], a[2]; names = a[3:] or [f[:-4] for f in sorted(os.listdir(exrd)) if f.endswith('.exr')]
    bpy.ops.wm.open_mainfile(filepath=src); sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 800, 100
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
    sc.view_settings.use_white_balance = True; ev0 = sc.view_settings.exposure
    cd = bpy.data.cameras.new('grade cam'); cam = bpy.data.objects.new('grade cam', cd); sc.collection.objects.link(cam); cd.sensor_width = 36
    rep = {}
    for n in names:
        img = bpy.data.images.load(os.path.join(exrd, n + '.exr')); cls = masks(sc, cam, cd, n); rows = {}; pick = None
        for K in LADDER:
            sc.view_settings.white_balance_temperature = K; sc.view_settings.exposure = ev0
            tp = os.path.join(outd, f'.g_{n}_{K}.jpg'); img.save_render(tp, scene=sc); im = Image.open(tp).convert('RGB')
            w, t, v, tl = stats(im, cls['wall']), stats(im, cls['teak']), stats(im, cls['verde']), stats(im, cls['teal'])
            ok = (w is None or w['rb'] >= 4) and (t is None or t['hue'] >= 14) and (tl is None or 165 <= tl['hue'] <= 185)
            mean = sum(sum(p) for p in im.resize((64, 40)).getdata()) / (64 * 40 * 3)
            rows[K] = {'wall': w, 'teak': t, 'verde': v, 'teal': tl, 'pass': ok, 'mean': round(mean, 1)}
            os.remove(tp)
            if ok and pick is None: pick = K
        pick = WB_FORCE.get(n, pick or 5000); sc.view_settings.white_balance_temperature = pick
        ev = EV_OVERRIDE.get(n, 0.25 if pick >= 4200 and rows[pick]['mean'] < 95 else 0.0); sc.view_settings.exposure = ev0 + ev
        img.save_render(os.path.join(outd, n + '.jpg'), scene=sc); bpy.data.images.remove(img)
        rep[n] = {'wb_K': pick, 'ev': ev, 'ladder': rows}
        r = rows[pick]; print('GRADED', n, pick, 'K ev', ev, 'wall', r['wall'], 'teak', r['teak'], 'verde', r['verde'], flush=True)
        with open(os.path.join(outd, '.grade.json'), 'w') as f: json.dump(rep, f, indent=1)

if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
