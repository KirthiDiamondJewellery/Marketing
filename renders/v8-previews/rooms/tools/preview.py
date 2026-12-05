"""python3 preview.py BLEND OUTDIR [shot ...]  -> Cycles CPU 1280x800 64spp OIDN jpgs, v6_doors applied as in walk3"""
import bpy, sys, os, math, time
from mathutils import Vector
sys.path[:0]=[os.path.expanduser('~/w/scene/mods'), os.path.expanduser('~/w/scene/tools'), os.path.expanduser('~/w/scene')]
blend, out = sys.argv[1], sys.argv[2]; want=set(sys.argv[3:]); os.makedirs(out, exist_ok=True)
SHOTS = {   # name: (eye xy, look-at xy, lens mm, shift_y) - level camera at 1.5 m (verticals straight)
 'bed2_from_door':      ((-4.55,-2.30), (-6.4,-4.8), 24, -0.12),
 'bed2_wardrobe_clear': ((-7.30,-2.50), (-4.6,-4.7), 24, -0.15),
 'bed2_desk_walkway':   ((-5.20,-4.60), (-6.0,-2.0), 24, -0.10),
 'bed2_slider_path':    ((-5.40,-2.55), (-7.8,-4.6), 24, -0.08),
 'bed3_from_entry':     ((7.20,3.45), (8.5,-0.3), 24, -0.10),
 'bed3_wardrobe_alcove':((7.60,0.05), (8.5,4.3), 24, -0.02),
 'bed3_headboard':      ((9.10,1.10), (6.4,1.35), 24, -0.10),
 'bed3_slider_path':    ((8.30,3.20), (8.9,-0.3), 24, -0.10),
 'bed3_plant_slider':   ((8.40,3.00), (7.9,-0.3), 24, -0.15),
 'bed3_desk':           ((8.70,1.00), (7.3,3.8), 24, -0.10),
 'bed3_curtain_end':    ((8.30,1.40), (9.15,-0.35), 28, 0.12),
 'master_door':         ((-1.80,-8.40), (0.3,-5.6), 24, -0.05),
 'master_from_family':  ((0.55,-3.20), (0.5,-7.2), 24, -0.05),
 'master_plant_curtain':((-1.20,-7.00), (0.8,-9.0), 24, -0.05),
 'master_balustrade':   ((-1.10,-7.85), (2.5,-8.3), 22, -0.05),
 'maid_almirah':        ((-7.45,7.75), (-5.4,8.75), 24, -0.05),
 'maid_room':           ((-5.55,7.70), (-7.5,8.55), 24, -0.18),
 'maid_bath':           ((-5.10,7.85), (-3.9,8.20), 24, -0.20),
 'bed2_wide':           ((-7.45,-2.30), (-4.6,-4.6), 24, 0.04),
 'west_balcony_frangipani': ((-8.80,-1.10), (-8.85,6.8), 24, -0.15),
 'utility_frangipani':  ((-6.60,5.70), (-8.6,6.7), 24, 0.0),
 'kitchen_to_utility':  ((-1.30,6.40), (-8.6,6.75), 32, 0.0),
 'living_curtain_end':  ((2.80,1.30), (4.45,-0.45), 28, 0.15),
 'family_curtain_end':  ((-2.50,-3.00), (1.0,-3.0), 20, 0.10),
}
bpy.ops.wm.open_mainfile(filepath=blend); sc=bpy.context.scene
import v6_doors; v6_doors.apply(log=lambda *a: None)
ceil=bpy.data.objects.get('Ceilings')
if ceil: ceil.hide_render=False
try:
    import detglass; detglass.fix_scene_glass()
except Exception as e: print('detglass', e)
sc.view_settings.use_white_balance=True; sc.view_settings.white_balance_temperature=3500   # global render grade (STYLE.md @0db415c)
sc.render.engine='CYCLES'; c=sc.cycles; c.device='CPU'; c.samples=int(os.environ.get('SPP',64)); c.use_adaptive_sampling=True
c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'
c.max_bounces=8; c.diffuse_bounces=4; c.glossy_bounces=4; c.transmission_bounces=8; c.transparent_max_bounces=12; c.sample_clamp_indirect=10
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 800, int(os.environ.get('PCT',100))
sc.render.use_persistent_data=True; sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=90
cam=sc.camera
import json as _j
GRADE=_j.load(open(os.environ['GRADE'])) if os.environ.get('GRADE') else {}   # per-view ladder WB from grade.py (STYLE 5db0a49+ee9ea2a)
WB_DAY=int(os.environ.get('WB_DAY',5000)); EV_DAY=float(os.environ.get('EV_DAY',0.4))
LAMPLIT={'bed2_desk_walkway': 3000, 'bed2_from_door': 3000, 'bed2_wide': 3000, 'bed3_wardrobe_alcove': 3000, 'bed3_headboard': 3250}   # STYLE 6b23080: lowest of 3000/3250/3500 with R-B >= +4 (teal wall hue 165-185 -> 3250 on bed3_headboard)
DAYLIGHT=set(SHOTS) - set(LAMPLIT)
for n,(eye,tgt,lens,shift) in SHOTS.items():
    if want and n not in want: continue
    p=os.path.join(out,n+'.jpg')
    yaw=math.atan2(tgt[1]-eye[1], tgt[0]-eye[0]); cam.location=(eye[0],eye[1],1.5); cam.rotation_mode='XYZ'; cam.rotation_euler=(math.pi/2,0,yaw-math.pi/2)
    cam.data.lens=lens; cam.data.sensor_width=36; cam.data.sensor_fit='HORIZONTAL'; cam.data.clip_start=0.05; cam.data.shift_x=0; cam.data.shift_y=shift
    if cam.animation_data: cam.animation_data_clear()
    if cam.data.animation_data: cam.data.animation_data_clear()
    sc.view_settings.white_balance_temperature = GRADE[n]['wb'] if n in GRADE else (WB_DAY if n in DAYLIGHT else LAMPLIT.get(n, 3500))   # STYLE @380a094: daylight-lit views 5000 K (+<=0.5 EV if dim); lamp-lit 3500 K
    sc.view_settings.exposure = GRADE[n]['ev'] if n in GRADE else (EV_DAY if n in DAYLIGHT else 0.0)
    print('grade', n, sc.view_settings.white_balance_temperature, 'K', sc.view_settings.exposure, 'EV', flush=True)
    sc.render.filepath=p; t=time.time(); bpy.ops.render.render(write_still=True); print('rendered',n,round(time.time()-t),'s',flush=True)
print('done')
