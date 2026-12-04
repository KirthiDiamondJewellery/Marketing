"""beams previews (helper K, v8 r3): python3 render_beams.py <final.blend> <out_dir> [name ...]
Cameras = tools/v7/render_dining.py's list with two logged reframes (beams r3 review):
  wide_family_north         eye 1.60 -> 1.40 m, shift_y 0.22 -> 0.25: the kitchen arch crown hid every rafter south of y 5.9 at 1.6 m;
                            at 1.40 m three kitchen rafter soffits (y 5.868 / 6.468 / 7.068) clear the intrados.
  junction_arch_from_dining camera 0.5 m back (y 0.4 -> -0.1): every dining cone pendant is now fully inside the frame (was cut).
Grade per camera (STYLE.md 6b23080 + coordinator r3): lamp-lit = lowest of 3000/3250/3500 K keeping whites warm (R-B >= +4) unless the
teal wall needs a step up; where no lamp step reaches +4 and teal fills < 15 % of the frame, plaster warmth wins (3800 / 4200 K);
daylight-dominated views 5000 K +0.5 EV; kitchen lamp-lit views +0.3 EV (soffits were near-black)."""
import bpy, sys, os
from mathutils import Vector
CAMS = {   # name: (loc, target, lens, shift_y)
    'dining_up_NE':   ((-2.25, 0.15, 1.25), (-0.6, 2.9, 2.9), 14, 0.0),                    # r5: 0.5 m east, the mandir pillar leaves the frame
    'dining_up_SW':   ((0.35, 3.45, 1.25), (-2.3, 0.3, 2.9), 14, 0.0),
    'family_up':      ((0.4, -1.0, 1.25), (-2.2, -4.6, 2.9), 14, 0.0),
    'living_up':      ((1.5, -0.2, 1.25), (4.0, 3.3, 2.9), 14, 0.0),
    'kitchen_up':     ((0.3, 4.5, 1.25), (-2.6, 7.2, 2.9), 14, 0.0),
    'wide_living_to_dining': ((4.25, -0.3, 1.5), (-2.4, 2.9, 1.5), 24, 0.22),
    'wide_family_north':     ((0.6, -4.2, 1.40), (-1.3, 2.5, 1.40), 24, 0.25),          # r3: eye 1.6 -> 1.4
    'family_to_kitchen_arch': ((0.25, -1.0, 1.6), (-1.2, 5.5, 1.6), 24, 0.25),
    'corner_passage_arch':   ((-1.7, -2.35, 1.55), (-3.44, -0.75, 1.55), 24, 0.32),
    'wide_dining_to_living': ((-3.25, 3.65, 1.5), (3.5, -0.3, 1.5), 24, 0.22),
    'junction_arch_from_dining':  ((-1.0, -0.1, 1.5), (-1.0, 4.6, 1.5), 24, 0.25),     # r3: 0.5 m back
    'junction_arch_from_kitchen': ((-1.2, 6.75, 1.5), (-1.3, 2.2, 1.5), 24, 0.25),
    'wet_kitchen':    ((-4.0, 6.65, 1.5), (-6.0, 4.9, 1.5), 24, 0.22),
}
GRADE = {  # name: (white balance K, exposure EV) per STYLE RENDER GRADE (5db0a49 + ee9ea2a + 20a7bfd): ladder 3000/3250/3500/3800/
           # 4200/5000; lowest step with lit plaster R-B >= +4 and lit teak >= h14; sage-kitchen views fixed at 3000 K; EV only on 4200/5000.
    'family_up': (4200, 0.25), 'wide_family_north': (4200, 0.25), 'wide_dining_to_living': (3800, 0.0), 'wide_living_to_dining': (3500, 0.0),
    'living_up': (3800, 0.0), 'family_to_kitchen_arch': (3500, 0.0), 'dining_up_NE': (3800, 0.0), 'dining_up_SW': (3800, 0.0),
    'junction_arch_from_dining': (3800, 0.0), 'corner_passage_arch': (3800, 0.0),
    'kitchen_up': (3000, 0.0), 'wet_kitchen': (3000, 0.0), 'junction_arch_from_kitchen': (3000, 0.0),
}
if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    blend, out, names = args[0], args[1], (args[2:] or list(CAMS))
    bpy.ops.wm.open_mainfile(filepath=blend)
    sc = bpy.context.scene; r = sc.render; vs = sc.view_settings; vs.use_white_balance = True
    r.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(os.environ.get('SPP', '64')); sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 800, int(os.environ.get('PCT', '100'))
    r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 90
    cd = bpy.data.cameras.new('bcam'); cam = bpy.data.objects.new('bcam', cd); sc.collection.objects.link(cam); sc.camera = cam
    cd.sensor_width = 36; cd.clip_start = 0.05; os.makedirs(out, exist_ok=True)
    for n in names:
        loc, tgt, lens, sy = CAMS[n]; wb, ev = GRADE[n]
        vs.white_balance_temperature = wb; vs.exposure = ev
        cd.shift_y = sy; cd.lens = lens; cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        r.filepath = os.path.join(out, n + '.jpg'); bpy.ops.render.render(write_still=True); print('RENDERED', r.filepath, wb, ev, flush=True)
