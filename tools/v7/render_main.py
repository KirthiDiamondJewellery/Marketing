"""main-kitchen previews: python3 render_main2.py <blend> <outdir> [samples] [views] [scale%]
One render per view; the view transform is graded twice from the same render (WB 3000 K and 5000 K, STYLE @f118c6a). WB ladder 3000/3250/3500/3800/4200/5000 K:
each view takes the LOWEST step at which the cream wall plaster stays warm (median R-B >= +4), lit teak (skirting, beams) stays >= h14,
AND the lit sage reads sage (hue 85-110); else the warm, teak-safe step whose sage hue is closest to that band;
+0.25/0.5 EV if dim. grade.json lists every step. Writes <view>.jpg,
grade.json (per-camera WB + neutral R-B) and samples.json (per material family: median sampled render hex in lit areas)."""
import bpy, sys, os, math, json
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
blend, outd = a[0], a[1]; samples = int(a[2]) if len(a) > 2 else 64; only = a[3].split(',') if len(a) > 3 and a[3] != 'all' else None
pct = int(a[4]) if len(a) > 4 else 100
bpy.ops.wm.open_mainfile(filepath=blend); os.makedirs(outd, exist_ok=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = samples; cy.use_denoising = True
try: cy.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.03; cy.max_bounces = 6; cy.diffuse_bounces = 3; cy.glossy_bounces = 3; cy.transmission_bounces = 6
vs = sc.view_settings; vs.use_white_balance = True; EV0 = vs.exposure
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 800, pct
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
sc.render.threads_mode = 'FIXED'; sc.render.threads = 4
# previews only: the dining feature wall is shown in the agreed Option B peacock-teal limewash (#0f5a60), not the old palm paper
def _teal():
    m = bpy.data.materials.get('Preview teal limewash')
    if m: return m
    m = bpy.data.materials.new('Preview teal limewash'); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']
    h = '0f5a60'; c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]; c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Roughness'].default_value = 0.9; return m
swapped = []
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    for s in o.material_slots:
        if s.material and s.material.name.startswith('Wallpaper palm'):
            swapped.append((o.name, s.material.name)); s.link = 'OBJECT'; s.material = _teal()
print('preview teal swap:', swapped, flush=True)
# EVENING set (coordinator, r2 review): one dusk backplate for all views, no hard sun
for o in bpy.data.objects:
    if o.type == 'LIGHT' and o.data.type == 'SUN': o.data.energy = 0.0
    if o.type == 'LIGHT' and o.name == 'Kitchen v7 – window sun': o.data.energy = 0.0
_w = sc.world; _nt = _w.node_tree; _bg = next(n for n in _nt.nodes if n.type == 'BACKGROUND')
if _bg.inputs['Color'].links and not _w.get('dusk'):
    _src = _bg.inputs['Color'].links[0].from_socket; _mx = _nt.nodes.new('ShaderNodeMix'); _mx.data_type = 'RGBA'; _mx.blend_type = 'MULTIPLY'
    _mx.inputs[0].default_value = 1.0; _nt.links.new(_src, _mx.inputs[6]); _mx.inputs[7].default_value = (0.95, 0.62, 0.48, 1.0)   # dusk: warm, low
    _nt.links.new(_mx.outputs[2], _bg.inputs['Color']); _w['dusk'] = 1
DUSK = float(os.environ.get('DUSK_STRENGTH', '0.22')); _bg.inputs['Strength'].default_value = DUSK
if os.environ.get('DUSK_TINT'):
    _mxn = next((n for n in _nt.nodes if n.type == 'MIX' and n.blend_type == 'MULTIPLY' and n.outputs[2].links and n.outputs[2].links[0].to_node == _bg), None)
    if _mxn: _mxn.inputs[7].default_value = (*[float(v) for v in os.environ['DUSK_TINT'].split(',')], 1.0)
print('evening: sun off, dusk sky x%.2f' % DUSK, os.environ.get('DUSK_TINT', 'warm tint'), flush=True)
VIEWS = {
    '01_entrance': ((-1.10, 2.00, 1.50), (-0.80, 7.0, 1.30), 24),
    '02_window_back': ((-2.55, 6.95, 1.50), (-0.95, 4.1, 1.25), 24),
    '03_range_wall': ((0.40, 4.25, 1.50), (-0.40, 7.6, 1.45), 30),
    '04_dresser_island': ((0.50, 6.30, 1.50), (-3.0, 4.9, 1.30), 24),
    '05_wide': ((-2.45, 2.30, 1.50), (-0.20, 7.30, 1.20), 24),
}
cd = bpy.data.cameras.new('prev'); cam = bpy.data.objects.new('prev cam', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.05
FAM = {'sage': ('Sage paint',), 'terrazzo': ('Terrazzo worktop',), 'brass': ('Antique brass',), 'copper': ('Kitchen v7 copper',),
       'teak skirting': ('V7 old teak',), 'runner': ('Kitchen v7 runner rug',), 'range enamel': ('Kitchen v7 range cream enamel',),
       'mustard velvet': ('Kitchen v7 mustard velvet',), 'wall plaster': ('Plaster Paint Kitchen',), 'beam teak': ('Beam teak aged', 'Beam teak end grain'), 'teal limewash': ('Preview teal limewash',)}
def _fam_pixels(stride=6):
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); mw = cam.matrix_world
    fr = [mw @ v for v in cd.view_frame(scene=sc)]; tr, br, bl, tl = fr; o = mw.translation
    W, H = sc.render.resolution_x * pct // 100, sc.render.resolution_y * pct // 100; out = {f: [] for f in FAM}
    for py in range(stride, H - stride, stride):
        for px in range(stride, W - stride, stride):
            u, v = (px + 0.5) / W, (py + 0.5) / H; p = tl + (tr - tl) * u + (bl - tl) * v
            h, loc, n, i, ob, m = sc.ray_cast(dg, o, (p - o).normalized(), distance=30)
            if not h or ob.type != 'MESH': continue
            try: mat = ob.material_slots[ob.evaluated_get(dg).data.polygons[i].material_index].material
            except Exception: continue
            for f, names in FAM.items():
                if mat and mat.name in names: out[f].append((px, py))
    return out
def _load(path):
    img = bpy.data.images.load(path); w, h = img.size; px = list(img.pixels); bpy.data.images.remove(img)
    return w, h, px
def _rgb(w, h, px, x, y):
    i = ((h - 1 - y) * w + x) * 4; return px[i] * 255, px[i + 1] * 255, px[i + 2] * 255
def _neutral(path):
    w, h, px = _load(path); vals = []; lum = []
    for y in range(0, h, 4):
        for x in range(0, w, 4):
            r, g, b = _rgb(w, h, px, x, y); mx, mn = max(r, g, b), min(r, g, b); lum.append(mx)
            if mx > 150 and (mx - mn) / mx < 0.18: vals.append(r - b)
    vals.sort(); lum.sort()
    return (vals[len(vals) // 2] if vals else None), len(vals), lum[len(lum) // 2]
grade, samp = {}, {}
for k, (loc, tgt, lens) in VIEWS.items():
    if only and k not in only: continue
    d = Vector(tgt) - Vector(loc); flat = Vector((d.x, d.y, 0)); pitch = math.atan2(d.z, flat.length)
    cam.location = loc; cam.rotation_euler = flat.to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36
    cd.shift_y = max(-0.3, min(0.3, math.tan(pitch) * lens / 36))
    vs.white_balance_temperature = 3000.0; vs.exposure = EV0
    bpy.ops.render.render(); rr = bpy.data.images['Render Result']; fp = _fam_pixels()
    import colorsys
    ladder, steps, wb = (3000.0, 3250.0, 3500.0, 3800.0, 4200.0, 5000.0), {}, None
    for st in ladder:      # coordinator WB ladder: the LOWEST step where the cream wall stays warm (R-B >= +4)
        vs.white_balance_temperature = st; p = os.path.join(outd, f'_{k}_{int(st)}.jpg'); rr.save_render(filepath=p); nl = _neutral(p)
        w_, h_, px_ = _load(p); rb = sorted(r - b for r, g, b in (_rgb(w_, h_, px_, x, y) for x, y in fp['wall plaster']))
        sg = sorted((_rgb(w_, h_, px_, x, y) for x, y in fp['sage']), key=sum); sg = sg[int(len(sg) * 0.75):] or sg
        lit = [sorted(c[i] for c in sg)[len(sg) // 2] for i in range(3)] if sg else [0, 0, 0]
        hh, ss, vv = colorsys.rgb_to_hsv(*[c / 255 for c in lit])
        steps[int(st)] = dict(wall_RminusB=rb[len(rb) // 2] if rb else None, sage_lit='#%02x%02x%02x' % tuple(int(c) for c in lit), sage_hue=round(hh * 360), sage_sat=round(ss, 2), median_lum=nl[2])
        tlp = sorted((_rgb(w_, h_, px_, x, y) for x, y in fp['teal limewash']), key=sum)
        if len(tlp) >= 20:
            tl_ = tlp[int(len(tlp) * 0.75):]; tc_ = [sorted(c[i] for c in tl_)[len(tl_) // 2] for i in range(3)]
            steps[int(st)]['teal_hue'] = round(colorsys.rgb_to_hsv(*[c / 255 for c in tc_])[0] * 360)
        for tf in ('teak skirting', 'beam teak'):                    # STYLE @5db0a49: lit teak must stay >= h14 (below that it reads mauve)
            tp = sorted((_rgb(w_, h_, px_, x, y) for x, y in fp[tf]), key=sum)
            if len(tp) >= 20:
                tl = tp[int(len(tp) * 0.75):]; tc = [sorted(c[i] for c in tl)[len(tl) // 2] for i in range(3)]
                steps[int(st)][tf.replace(' ', '_') + '_hue'] = round(colorsys.rgb_to_hsv(*[c / 255 for c in tc])[0] * 360)
    # STYLE 5db0a49 + ee9ea2a: lowest ladder step passing ALL of: lit plaster R-B >= +4; lit teak >= h12 (sage kitchen); every hero colour
    # in frame on-hue (sage h85-110, teal limewash h165-185).  If none passes, the step with the smallest total hue miss (ties: lower).
    def miss(st):
        d = steps[int(st)]; m = 0
        if d['wall_RminusB'] is None or d['wall_RminusB'] < 4: m += 100 + (4 - (d['wall_RminusB'] or 0))
        for kk, v in d.items():
            if kk.endswith('teak_hue') or kk.endswith('skirting_hue'): v = v if v < 180 else v - 360; m += max(0, 12 - v)
        m += max(0, 85 - d['sage_hue'], d['sage_hue'] - 110) if fp['sage'] else 0
        if 'teal_hue' in d: m += max(0, 165 - d['teal_hue'], d['teal_hue'] - 185)
        return m
    passing = [st for st in ladder if miss(st) == 0]
    wb = passing[0] if passing else min(ladder, key=lambda st: (miss(st), st))
    if os.environ.get('FIXED_WB'): wb = float(os.environ['FIXED_WB'])       # STYLE 20a7bfd: sage kitchens are graded at 3000 K in every view
    ev = EV0; ml = steps[int(wb)]['median_lum']
    if ml < 95: ev = EV0 + (0.5 if ml < 75 else 0.25)
    vs.white_balance_temperature = wb; vs.exposure = ev; final = os.path.join(outd, f'{k}.jpg'); rr.save_render(filepath=final)
    grade[k] = dict(wb=wb, ev=round(ev - EV0, 2), steps=steps)
    print('wrote', final, grade[k], flush=True)
    w, h, px = _load(final); sk = {}
    for f, pts in fp.items():
        if len(pts) < 6: continue
        cs = sorted((_rgb(w, h, px, x, y) for x, y in pts), key=lambda c: sum(c)); n = len(cs)
        def hexm(lo, hi):
            sub = cs[int(n * lo):max(int(n * hi), int(n * lo) + 1)]; m = [sorted(c[i] for c in sub)[len(sub) // 2] for i in range(3)]
            return '#%02x%02x%02x' % tuple(int(v) for v in m)
        sk[f] = dict(n=n, lit=hexm(0.75, 1.0), shaded=hexm(0.0, 0.25), median=hexm(0.25, 0.75))
    samp[k] = sk
    json.dump(grade, open(os.path.join(outd, 'grade.json'), 'w'), indent=1); json.dump(samp, open(os.path.join(outd, 'samples.json'), 'w'), indent=1)
