"""render v8_baths previews: python3 v8_baths_preview.py in.blend outdir [view ...] (Cycles CPU, 1280x800, 64 spp, OIDN)"""
import bpy, sys, os, math
from mathutils import Vector
VIEWS = {   # name: (camera xyz, look-at xy, lens mm, vertical shift) - eye height 1.5 m, level camera (straight verticals)
    'bath1_shower':      ((-7.55, 3.56, 1.5), (-5.70, 4.90), 24, -0.05),
    'bath1_vanity':      ((-6.72, 3.40, 1.5), (-6.72, 4.69), 24, -0.04),
    'bath2_vanity':      ((-6.85, -1.75, 1.5), (-6.85, -0.38), 24, -0.01),
    'bath2_sconce':      ((-6.85, -1.30, 1.5), (-6.85, -0.38), 24, 0.10),
    'bath2_vent':        ((-5.95, -0.75, 1.5), (-7.55, -1.85), 24, 0.08),
    'bath3_shower':      ((5.62, 2.40, 1.5), (5.35, -0.49), 24, -0.02),
    'bath3_brick':       ((5.95, 0.55, 1.5), (4.85, -0.49), 24, 0.20),
    'bath3_vanity':      ((5.95, 2.05, 1.5), (4.59, 2.05), 24, -0.07),
    'powder_door':       ((-4.95, 4.40, 1.4), (-3.57, 3.55), 24, -0.40),
    'powder_pier':       ((-4.21, 3.32, 1.5), (-4.21, 4.69), 28, -0.046),
    'powder_shelf':      ((-3.92, 4.45, 1.5), (-4.85, 3.17), 24, -0.06),
    'master_vanity':     ((-5.75, -6.20, 1.5), (-7.87, -6.20), 24, -0.06),
    'master_shower':     ((-6.30, -5.55, 1.5), (-6.30, -7.81), 24, -0.03),
    'master_mosaic':     ((-6.44, -7.35, 1.5), (-6.44, -5.46), 24, 0.17),
    'master_wide':       ((-7.20, -6.50, 1.5), (-5.40, -5.46), 24, 0.04),
}
def main(a):
    src, outd = a[0], a[1]; names = a[2:] or list(VIEWS)
    bpy.ops.wm.open_mainfile(filepath=src)
    sc = bpy.context.scene; cy = sc.cycles
    sc.render.engine = 'CYCLES'; cy.device = 'CPU'; cy.samples = 64; cy.use_adaptive_sampling = True; cy.use_denoising = True
    try: cy.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 800, 100
    # STYLE.md global render grade: lamps 2700 K, camera white balance 3500 K (same as v8_lighting VIEW_WB_K)
    sc.view_settings.use_white_balance = True
    sc.view_settings.white_balance_temperature = 3500
    # preview-only emulation of the global lighting pass (v8_lighting): every lamp -> 2700 K blackbody (the scene file is not changed)
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.data.type != 'SUN':
            try: o.data.use_temperature = True; o.data.temperature = 2700.0; o.data.color = (1.0, 1.0, 1.0)
            except Exception: o.data.color = (1.0, 0.62, 0.32)
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
    cd = bpy.data.cameras.new('v8 preview cam'); cam = bpy.data.objects.new('v8 preview cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    cd.sensor_width = 36; cd.clip_start = 0.05
    os.makedirs(outd, exist_ok=True)
    for n in names:
        loc, look, lens, sh = VIEWS[n]; cam.location = loc; cd.lens = lens; cd.shift_y = sh; cd.shift_x = 0.0
        cam.rotation_euler = (math.pi / 2, 0.0, math.atan2(look[1] - loc[1], look[0] - loc[0]) - math.pi / 2)
        sc.render.filepath = os.path.join(outd, n + '.jpg'); bpy.ops.render.render(write_still=True); print('WROTE', n, flush=True)
if __name__ == '__main__': main(sys.argv[1:])
