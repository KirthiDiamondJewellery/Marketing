"""check_render.py <room> <pano_id> [out.jpg] : import site/room_<room>.glb (+ shell if present), render an equirect from the
tour point with emission-only (baked texture) shading, place it above the Cycles pano for comparison."""
import bpy, sys, os, json, math
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
room, pid = argv[0], argv[1]
H = os.path.dirname(os.path.abspath(__file__)); S = os.path.dirname(H)
out = argv[2] if len(argv) > 2 else os.path.join(H, 'check', 'check_%s.jpg' % room)
extra = argv[3].split(',') if len(argv) > 3 else []
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
for r in [room] + extra:
    bpy.ops.import_scene.gltf(filepath=os.path.join(H, 'site', 'room_%s.glb' % r))
for o in list(sc.objects):
    if o.name.startswith(('glass__', 'sheer__')): bpy.data.objects.remove(o)
for m in bpy.data.materials:                       # plain emission of the baked texture (= MeshBasicMaterial)
    if not m.node_tree: continue
    im = next((n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'), None)
    if im is None: continue
    nt = m.node_tree; nt.nodes.clear()
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; t.interpolation = 'Linear'
    e = nt.nodes.new('ShaderNodeEmission'); o = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(t.outputs['Color'], e.inputs['Color']); nt.links.new(e.outputs[0], o.inputs['Surface'])
pts = {p['id']: p for p in json.load(open(os.path.join(S, 'tour', 'points.json')))}
p = pts[pid]
cd = bpy.data.cameras.new('c'); cd.type = 'PANO'; cd.panorama_type = 'EQUIRECTANGULAR'
cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (p['xy'][0], p['xy'][1], p.get('z', 1.5)); cam.rotation_euler = (math.pi / 2, 0, -math.pi / 2)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.02, 0.0, 0.02, 1)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 8; sc.cycles.use_denoising = False
sc.render.threads_mode = 'FIXED'; sc.render.threads = 2
R = int(os.environ.get('RES', 1024)); sc.render.resolution_x = R; sc.render.resolution_y = R // 2; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0
sc.render.filepath = out + '.tmp.png'; sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True)
from PIL import Image
a = Image.open(out + '.tmp.png').convert('RGB')
b = Image.open(os.path.join(S, 'tour', 'pano_%s.jpg' % pid)).convert('RGB').resize((R, R // 2))
c = Image.new('RGB', (R, R)); c.paste(a, (0, 0)); c.paste(b, (0, R // 2)); c.save(out, quality=90)
os.remove(out + '.tmp.png')
print('wrote', out)
