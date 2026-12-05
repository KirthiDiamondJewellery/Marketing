#!/usr/bin/env python3.13
"""W (orchestrator, post-freeze): 360 equirectangular panos for the viewer from the FINAL v8.blend.

  BLEND=~/w/out/v8.blend RES=4096 SPP=64 OUT=~/w/pano python3.13 tools/pano_v8.py all | id [id ...]
  -> $OUT/pano_<id>.png (+ .json meta) ; then  python3.13 tools/pano_v8.py jpeg  -> model3d/site/pano_<id>.jpg (q85, <= 600 KB)

Viewpoints: model3d/site/manifest.json "panos" (three.js [x, y, z] -> Blender (x, -z, y)); the image centre looks along +X
(same convention as scene/pano.py and the viewer's panoConvention). Grade: per-room white balance / EV from the final WB probe
(audit/final_wb_views.json), the same values the walkthrough's wb_plan uses. Cycles settings as the video (OIDN albedo+normal,
fixed seed, clamp 4, guiding) with more samples.
"""
import os, sys, json, math, time, subprocess
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = os.environ.get
OUT = os.path.expanduser(E('OUT', '~/w/pano')); os.makedirs(OUT, exist_ok=True)
MAN = json.load(open(os.path.join(REPO, 'model3d', 'site', 'manifest.json')))
VIEWS = json.load(open(os.path.join(REPO, 'audit', 'final_wb_views.json')))


def room_grade(x, y):
    best = None
    for v in VIEWS.values():
        r = v.get('rect')
        if not r: continue
        x0, y0, x1, y1 = r[0], r[1], r[2], r[3]
        if min(x0, x1) <= x <= max(x0, x1) and min(y0, y1) <= y <= max(y0, y1):
            area = abs(x1 - x0) * abs(y1 - y0)
            if best is None or area < best[0]: best = (area, v)
    if best is None: return None, 3000.0, 0.0
    v = best[1]; g = v.get('grade', {})
    return v['room'], float(g.get('wb', v.get('wb', 3000.0))), float(g.get('ev', 0.0))


def render(ids):
    import bpy
    sys.path[:0] = [os.path.join(REPO, 'scene'), os.path.join(REPO, 'scene', 'mods')]
    bpy.ops.wm.open_mainfile(filepath=os.path.expanduser(E('BLEND', '~/w/out/v8.blend')))
    import detglass
    sc = bpy.context.scene; detglass.fix_scene_glass()
    ceil = bpy.data.objects.get('Ceilings')
    if ceil: ceil.hide_render = False
    c = sc.cycles; sc.render.engine = 'CYCLES'; c.device = 'CPU'
    c.samples = int(E('SPP', 64)); c.use_adaptive_sampling = True; c.adaptive_threshold = float(E('ADAPT', 0.015))
    c.use_denoising = True
    try: c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'ACCURATE'
    except Exception as e: print('denoiser', e)
    c.max_bounces = 8; c.diffuse_bounces = 4; c.glossy_bounces = 4; c.transmission_bounces = 8; c.transparent_max_bounces = 12
    c.sample_clamp_indirect = 4.0; c.caustics_reflective = False; c.caustics_refractive = False; c.blur_glossy = 1.0; c.seed = 0
    try: c.use_guiding = True; c.use_surface_guiding = True
    except Exception: pass
    W = int(E('RES', 4096)); sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, W // 2, 100
    sc.render.use_persistent_data = True; sc.render.film_transparent = False; sc.render.use_motion_blur = False
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.color_depth = '8'
    vs = sc.view_settings; vs.use_white_balance = True; ev0 = vs.exposure
    cam = sc.camera; cd = cam.data; cd.type = 'PANO'
    try: cd.panorama_type = 'EQUIRECTANGULAR'
    except Exception: cd.cycles.panorama_type = 'EQUIRECTANGULAR'
    cd.clip_start = 0.05; cd.shift_x = cd.shift_y = 0
    for p in MAN['panos']:
        if p['id'] not in ids: continue
        x, y, z = p['pos'][0], -p['pos'][2], p['pos'][1]
        room, wb, ev = room_grade(x, y)
        vs.white_balance_temperature = wb; vs.exposure = ev0 + ev
        cam.location = (x, y, z); cam.rotation_euler = (math.pi / 2, 0, -math.pi / 2)        # image centre looks along +X
        path = os.path.join(OUT, f"pano_{p['id']}.png"); sc.render.filepath = path[:-4] + '.part.png'; t = time.time()
        bpy.ops.render.render(write_still=True); os.replace(path[:-4] + '.part.png', path)
        meta = dict(id=p['id'], room=room, blender_xyz=[x, y, z], wb=wb, ev=ev, res=W, spp=c.samples, seconds=round(time.time() - t, 1),
                    blend_sha256=subprocess.run(['sha256sum', os.path.expanduser(E('BLEND', '~/w/out/v8.blend'))], capture_output=True, text=True).stdout.split()[0])
        json.dump(meta, open(path[:-4] + '.json', 'w'), indent=1); print('pano', meta, flush=True)


def jpeg(ids):
    from PIL import Image
    for p in MAN['panos']:
        if p['id'] not in ids: continue
        src = os.path.join(OUT, f"pano_{p['id']}.png")
        if not os.path.exists(src): print('missing', src); continue
        im = Image.open(src).convert('RGB'); dst = os.path.join(REPO, 'model3d', 'site', p['img'])
        for q in (85, 80, 76, 72, 68):
            im.save(dst, 'JPEG', quality=q, optimize=True, progressive=True, subsampling='4:2:0')
            if os.path.getsize(dst) <= 600 * 1024: break
        print(f"{p['img']}: {im.size[0]}x{im.size[1]} q{q} {os.path.getsize(dst) / 1024:.0f} KB", flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]; allids = [p['id'] for p in MAN['panos']]
    if a and a[0] == 'jpeg': jpeg(a[1:] if a[1:] and a[1:] != ['all'] else allids)
    else: render(allids if a in ([], ['all']) else a)
