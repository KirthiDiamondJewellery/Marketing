"""Verify where the sun ends up in the world: aim a narrow camera at the wanted sun direction and look for the bright disc.
   python3 sun_check.py <hdr path | SKY> [SUN_AZ]"""
import bpy, sys, os, math, numpy as np
from mathutils import Vector
src = sys.argv[1]; SUN_AZ = float(sys.argv[2]) if len(sys.argv) > 2 else -50.0
bpy.ops.wm.read_factory_settings(use_empty=True); scene = bpy.context.scene
world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True; wn = world.node_tree; bg = wn.nodes['Background']
if src != 'SKY':
    img = bpy.data.images.load(src); w_, h_ = img.size; px = np.empty(w_ * h_ * 4, dtype=np.float32); img.pixels.foreach_get(px); px = px.reshape(h_, w_, 4)
    lum = px[..., 0] * 0.2126 + px[..., 1] * 0.7152 + px[..., 2] * 0.0722; iy, ix = np.unravel_index(np.argmax(lum), lum.shape)
    u, v = (ix + 0.5) / w_, (iy + 0.5) / h_; elev = (v - 0.5) * math.pi; az_tex = math.pi - 2 * math.pi * u; rot = math.radians(SUN_AZ) - az_tex
    tc = wn.nodes.new('ShaderNodeTexCoord'); mp = wn.nodes.new('ShaderNodeMapping'); env = wn.nodes.new('ShaderNodeTexEnvironment'); env.image = img
    mp.inputs['Rotation'].default_value = (0, 0, -rot)
    wn.links.new(tc.outputs['Generated'], mp.inputs['Vector']); wn.links.new(mp.outputs['Vector'], env.inputs['Vector']); wn.links.new(env.outputs['Color'], bg.inputs[0])
    print('peak lum', float(lum.max()), 'u,v', round(u, 4), round(v, 4), 'elev', round(math.degrees(elev), 1))
else:
    sky = wn.nodes.new('ShaderNodeTexSky')
    for t in ('MULTIPLE_SCATTERING', 'NISHITA'):
        try: sky.sky_type = t; break
        except Exception: pass
    elev = math.radians(38); sky.sun_elevation = elev; sky.sun_rotation = math.radians(float(os.environ.get('SKYROT', 90 - SUN_AZ)))
    wn.links.new(sky.outputs[0], bg.inputs[0])
cam = bpy.data.objects.new('C', bpy.data.cameras.new('C')); scene.collection.objects.link(cam); scene.camera = cam
cam.data.lens = 18; cam.data.sensor_width = 36; N = 256
scene.render.engine = 'CYCLES'; scene.cycles.samples = 8; scene.cycles.use_denoising = False; scene.cycles.pixel_filter_type = 'BOX'
scene.render.resolution_x = scene.render.resolution_y = N; scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'Raw'; scene.render.image_settings.file_format = 'OPEN_EXR'
OUTP = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tmp_sun.exr')
for daz in (0, 90, 180, 270):
    az = math.radians(SUN_AZ + daz); d = Vector((math.cos(az) * math.cos(elev), math.sin(az) * math.cos(elev), math.sin(elev)))
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); scene.render.filepath = OUTP
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(OUTP, check_existing=False); p = np.empty(N * N * 4, dtype=np.float32); im.pixels.foreach_get(p); p = p.reshape(N, N, 4)[..., :3].max(axis=2); bpy.data.images.remove(im)
    iy, ix = np.unravel_index(np.argmax(p), p.shape); f = (N / 2) / math.tan(math.atan(18 / 18) )  # 18mm lens on 36mm sensor: half-fov 45 deg
    dx = math.degrees(math.atan((ix + 0.5 - N / 2) / f)); dy = math.degrees(math.atan((iy + 0.5 - N / 2) / f))
    print('view offset', daz, 'peak', round(float(p.max()), 1), 'at dx(right)', round(dx, 1), 'dy(up)', round(dy, 1), flush=True)
    if p.max() > 2000:
        print(f'RESULT: sun found in the view aimed at wanted azimuth {daz:+d} deg; offset inside the view: {dx:+.1f} deg right, {dy:+.1f} deg up (0,0 = exactly as wanted)'); break
else: print('RESULT: sun not found')
