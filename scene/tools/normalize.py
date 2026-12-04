#!/usr/bin/env python3
"""Download (if needed) + normalise a Poly Haven model into the local library.
  python3 normalize.py <id> [--rotz DEG] [--res 1k] [--no-thumb] [--force]
  python3 normalize.py <id> --list                       list the separate pieces of a SET (several pieces laid out side by side in one model)
  python3 normalize.py <id> --parts 2[,3] [--as NEWID]    build a library asset from only those pieces (numbers from --list, or object-name substrings);
                                                          default NEWID is <id>__<parts>, e.g. pachira_aquatica_01__2
Result:
  assets/lib/<id>.blend   one collection named <id>; a root empty named <id> at the origin; all parts parented to it.
                          Convention: metres, Z up, the piece stands on z=0, footprint centred on the origin, FRONT FACES -Y.
  assets/lib/<id>.json    {id, dims:[w(x),d(y),h(z)], tris, rotz, materials:[...]}
  assets/thumbs/<id>.jpg  three views side by side: FRONT (camera on the -Y side looking +Y) | three-quarter | TOP (red arrow = front, -Y)
--rotz rotates the piece about Z before saving (use 90/180/270 when the FRONT view does not show the front of the piece).
"""
import bpy, sys, os, json, math, subprocess
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); import ph
args = sys.argv[1:]; aid = args[0]
rotz = float(args[args.index('--rotz') + 1]) if '--rotz' in args else 0.0
res = args[args.index('--res') + 1] if '--res' in args else '1k'
src_id = aid; parts = args[args.index('--parts') + 1] if '--parts' in args else None
if parts: aid = args[args.index('--as') + 1] if '--as' in args else f"{src_id}__{parts.replace(',', '_')}"
if os.path.exists(os.path.join(ROOT, 'lib', aid + '.blend')) and os.path.exists(os.path.join(ROOT, 'thumbs', aid + '.jpg')) and '--rotz' not in args and '--force' not in args and '--list' not in args:
    print('CACHED', open(os.path.join(ROOT, 'lib', aid + '.json')).read()); sys.exit(0)
gltf = ph.model(src_id, res)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=gltf)
scene = bpy.context.scene
objs = list(bpy.data.objects); meshes = [o for o in objs if o.type == 'MESH']
bpy.context.view_layer.update()
def bbox(ms):
    pts = [o.matrix_world @ Vector(c) for o in ms for c in o.bound_box]
    return Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))), Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
def clusters(ms, eps=0.004):
    """pieces of a set: groups of meshes whose XY bounding boxes touch/overlap; sorted left to right"""
    bb = [bbox([m]) for m in ms]; par = list(range(len(ms)))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for i in range(len(ms)):
        for j in range(i + 1, len(ms)):
            (a0, a1), (b0, b1) = bb[i], bb[j]
            if a0.x - eps < b1.x and b0.x - eps < a1.x and a0.y - eps < b1.y and b0.y - eps < a1.y: par[find(i)] = find(j)
    g = {}
    for i, m in enumerate(ms): g.setdefault(find(i), []).append(m)
    return sorted(g.values(), key=lambda c: (round(sum(bbox(c), Vector()).x / 2, 3), round(sum(bbox(c), Vector()).y / 2, 3)))
CL = clusters(meshes)
if '--list' in args:
    for i, c in enumerate(CL):
        l, h_ = bbox(c); print(f"PIECE {i + 1}: dims w,d,h = {[round(h_[k] - l[k], 3) for k in range(3)]} centre x,y = {round((l.x + h_.x) / 2, 2)}, {round((l.y + h_.y) / 2, 2)} tris {sum(len(p.vertices) - 2 for m in c for p in m.data.polygons)} objects {[m.name for m in c]}")
    print('PIECES', len(CL)); sys.exit(0)
if parts:
    keep = set()
    for tok in parts.split(','):
        if tok.isdigit(): keep |= set(CL[int(tok) - 1])
        else: keep |= {m for m in meshes if tok.lower() in m.name.lower()}
    if not keep: print('NO SUCH PARTS', parts); sys.exit(1)
    for m in meshes:
        if m not in keep: bpy.data.objects.remove(m)
    meshes = [m for m in meshes if m in keep]; objs = list(bpy.data.objects); bpy.context.view_layer.update(); CL = [meshes]
lo, hi = bbox(meshes)
M = Matrix.Rotation(math.radians(rotz), 4, 'Z') @ Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
tops = [o for o in objs if o.parent is None]
for o in tops: o.matrix_world = M @ o.matrix_world
bpy.context.view_layer.update()
lo, hi = bbox(meshes)
# re-centre after rotation (bbox of a rotated piece is still centred, but be exact)
T = Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
for o in tops: o.matrix_world = T @ o.matrix_world
bpy.context.view_layer.update(); lo, hi = bbox(meshes); dims = [round(hi[i] - lo[i], 4) for i in range(3)]
col = bpy.data.collections.new(aid); scene.collection.children.link(col)
root = bpy.data.objects.new(aid, None); root.empty_display_size = 0.2; col.objects.link(root)
for o in objs:
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o)
for o in tops: o.parent = root   # root is identity, so world transforms are kept
for m in meshes:
    for p in m.data.polygons: p.use_smooth = True
tris = sum(len(p.vertices) - 2 for m in meshes for p in m.data.polygons)
mats = sorted({s.material.name for m in meshes for s in m.material_slots if s.material})
os.makedirs(os.path.join(ROOT, 'lib'), exist_ok=True); os.makedirs(os.path.join(ROOT, 'thumbs'), exist_ok=True)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'lib', aid + '.blend'))
json.dump({'id': aid, 'dims': dims, 'tris': tris, 'rotz': rotz, 'res': res, 'materials': mats, 'objects': len(meshes), 'pieces': len(CL), **({'source': src_id, 'parts': parts} if parts else {})}, open(os.path.join(ROOT, 'lib', aid + '.json'), 'w'), indent=1)
print('SAVED', aid, 'dims w,d,h =', dims, 'tris', tris, 'materials', mats, flush=True)
if len(CL) > 1: print(f'NOTE: {aid} is a SET of {len(CL)} separate pieces side by side; use --list and --parts N to build single-piece assets', flush=True)
if '--no-thumb' in args: sys.exit(0)
# ---------- thumbnail ----------
w, d, h = dims; R = max(w, d, h, 0.05)
world = bpy.data.worlds.new('w'); scene.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.9, 0.9, 0.92, 1); world.node_tree.nodes['Background'].inputs[1].default_value = 0.9
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 2.5; sun.rotation_euler = (math.radians(50), 0, math.radians(-35)); scene.collection.objects.link(sun)
# floor + red arrow pointing to the FRONT (-Y)
def emat(name, rgb, emit=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); p.inputs['Base Color'].default_value = (*rgb, 1)
    if emit: p.inputs['Emission Color'].default_value = (*rgb, 1); p.inputs['Emission Strength'].default_value = emit
    return m
bpy.ops.mesh.primitive_plane_add(size=R * 8, location=(0, 0, -0.001)); bpy.context.object.data.materials.append(emat('floor', (0.75, 0.75, 0.75)))
bpy.ops.mesh.primitive_cone_add(radius1=R * 0.09, depth=R * 0.28, location=(0, -d / 2 - R * 0.28, 0.01), rotation=(math.radians(90), 0, 0)); bpy.context.object.data.materials.append(emat('arrow', (1, 0, 0), 2))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); scene.collection.objects.link(cam); scene.camera = cam
scene.render.engine = 'CYCLES'; scene.cycles.samples = 12; scene.cycles.use_denoising = True; scene.render.resolution_x = scene.render.resolution_y = 360
scene.render.image_settings.file_format = 'JPEG'; scene.render.image_settings.quality = 88
def look(loc, tgt): cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
tmp = os.path.join(ROOT, 'thumbs', '_' + aid); outs = []
for i, (kind, loc, tgt, scale) in enumerate([('ORTHO', (0, -R * 6, h / 2), (0, 0, h / 2), max(w, h) * 1.25), ('PERSP', (R * 1.15, -R * 1.55, h * 0.5 + R * 0.75), (0, 0, h * 0.45), 0), ('ORTHO', (0, 0, R * 6), (0, 0, 0), max(w, d + R * 0.7) * 1.3)]):
    cam.data.type = kind
    if kind == 'ORTHO': cam.data.ortho_scale = scale
    else: cam.data.lens = 40
    look(loc, tgt)
    if i == 2: cam.rotation_euler = (0, 0, 0)
    scene.render.filepath = f'{tmp}_{i}.jpg'; bpy.ops.render.render(write_still=True); outs.append(scene.render.filepath)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', outs[0], '-i', outs[1], '-i', outs[2], '-filter_complex', 'hstack=inputs=3', os.path.join(ROOT, 'thumbs', aid + '.jpg')], check=True)
for o in outs: os.remove(o)
print('THUMB', os.path.join(ROOT, 'thumbs', aid + '.jpg'), flush=True)
