"""render the 5 main-kitchen previews: python3 v7/render_main.py <blend> <outdir> [samples] [views] [scale%]"""
import bpy, sys, os, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
blend, outd = a[0], a[1]; samples = int(a[2]) if len(a) > 2 else 48; only = a[3].split(',') if len(a) > 3 and a[3] != 'all' else None
pct = int(a[4]) if len(a) > 4 else 100
bpy.ops.wm.open_mainfile(filepath=blend); os.makedirs(outd, exist_ok=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = samples; cy.use_denoising = True
vs = sc.view_settings; vs.use_white_balance = True
# STYLE.md grade: lamp-lit views 3500 K, daylight-dominated views 4000-4500 K; the main kitchen's one window is small, so every view is lit mainly by the 2700 K lamps -> 3500 K
WB = {'01_entrance': 3500.0, '02_window_back': 3500.0, '03_range_wall': 3500.0, '04_dresser_island': 3500.0, '05_wide': 3500.0}
try: cy.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.03; cy.max_bounces = 6; cy.diffuse_bounces = 3; cy.glossy_bounces = 3; cy.transmission_bounces = 6
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 800, pct
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
sc.render.threads_mode = 'FIXED'; sc.render.threads = 4
VIEWS = {
    '01_entrance': ((-1.10, 2.00, 1.50), (-1.10, 7.0, 1.30), 24),
    '02_window_back': ((-2.55, 6.95, 1.50), (-0.35, 4.2, 1.25), 24),
    '03_range_wall': ((0.20, 4.40, 1.50), (-0.40, 7.6, 1.45), 24),
    '04_dresser_island': ((0.50, 6.30, 1.50), (-3.0, 4.9, 1.30), 24),
    '05_wide': ((-2.45, 2.30, 1.50), (-0.20, 7.30, 1.20), 24),
}
cd = bpy.data.cameras.new('prev'); cam = bpy.data.objects.new('prev cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.clip_start = 0.05
import json
FAM = {'sage': ('Sage paint',), 'terrazzo': ('Terrazzo worktop',), 'brass': ('Antique brass',)}
samp = {}
def _material_pixels(stride=4):
    """camera ray per pixel (stride) -> material family of the first hit; keeps pixels whose 4 neighbours hit the same family"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); mw = cam.matrix_world
    fr = [mw @ v for v in cd.view_frame(scene=sc)]; tr, br, bl, tl = fr; o = mw.translation
    W, H = sc.render.resolution_x * pct // 100, sc.render.resolution_y * pct // 100
    def fam(px, py):
        u, v = (px + 0.5) / W, (py + 0.5) / H; p = tl + (tr - tl) * u + (bl - tl) * v
        h, loc, n, i, ob, m = sc.ray_cast(dg, o, (p - o).normalized(), distance=30)
        if not h or ob.type != 'MESH': return None
        try:
            me = ob.evaluated_get(dg).data; mi = me.polygons[i].material_index; mat = ob.material_slots[mi].material
        except Exception: return None
        if not mat: return None
        for f, names in FAM.items():
            if mat.name in names: return f
        return None
    out = {f: [] for f in FAM}
    for py in range(stride, H - stride, stride):
        for px in range(stride, W - stride, stride):
            f = fam(px, py)
            if f and all(fam(px + dx, py + dy) == f for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2))): out[f].append((px, py))
    return out
for k, (loc, tgt, lens) in VIEWS.items():
    if only and k not in only: continue
    # level camera (straight verticals): yaw towards the target, pitch replaced by lens shift
    d = Vector(tgt) - Vector(loc); flat = Vector((d.x, d.y, 0)); pitch = math.atan2(d.z, flat.length)
    cam.location = loc; cam.rotation_euler = flat.to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36
    cd.shift_y = max(-0.3, min(0.3, math.tan(pitch) * lens / 36))
    vs.white_balance_temperature = WB.get(k, 3500.0)
    sc.render.filepath = os.path.join(outd, f'{k}.jpg'); bpy.ops.render.render(write_still=True); print('wrote', sc.render.filepath, 'WB', vs.white_balance_temperature, flush=True)
    samp[k] = _material_pixels(); json.dump(samp, open(os.path.join(outd, 'material_pixels.json'), 'w'))
