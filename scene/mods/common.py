"""Shared helpers + the CONTRACT for procedural prop modules (S/mods/*.py).

CONTRACT
- A module must be importable with no side effects. Its make_* functions build INTO THE CURRENT bpy scene and return a root Empty
  (created with new_root(name)); every part is parented to the root. Callers then move/rotate/scale the root.
- Convention: metres, Z up. Floor-standing pieces stand on z=0 with their footprint centred on the origin and their FRONT facing -Y
  (a bed's headboard is at +Y, its foot at -Y; a wardrobe's doors face -Y; a sofa's seat faces -Y). Hanging pieces (pendants) have their
  origin at the ceiling fixing point and hang down -Z. Wall pieces (sconce, wall TV, mirror) have their origin at the wall contact point,
  the wall behind them at +Y, facing -Y.
- Set root['dims'] = (w, d, h). Lamps also set root['bulb'] = (x, y, z) in root-local coordinates (where a point light should sit).
- Materials: always get-or-create by name through mat()/pbr() below so repeated instances share materials. Colours are passed as sRGB hex
  strings ('#c17a58') or linear (r,g,b) tuples; use col() to normalise.
- Geometry must look SOFT and real: bevel every hard edge (no razor-sharp boxes), smooth-shade with sharp angle ~40 deg, subdivide cushions/
  pillows/duvets so they look stuffed, add small irregularity. Budget: <= 30k triangles per piece (beds <= 80k). Apply modifiers before returning
  (use finish(obj)) so pieces can be duplicated cheaply.
- Every module has a demo under `if __name__ == '__main__':` that calls reset_scene(), builds its variants side by side and calls
  thumb(objs, 'proc_<module>') -> S/assets/thumbs/proc_<module>.jpg. Look at the thumbnail and iterate until it looks like the real thing.
"""
import bpy, bmesh, math, os, sys, json
from mathutils import Vector, Matrix
S = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(S, 'assets')
sys.path.insert(0, os.path.join(ASSETS, 'tools'))
from pbr import pbr_material

def col(c):
    """'#rrggbb' (sRGB) or (r,g,b[,a]) linear -> linear (r,g,b)"""
    if isinstance(c, str):
        h = c.lstrip('#'); v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v)
    return tuple(c[:3])
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True); return bpy.context.scene
def new_root(name):
    r = bpy.data.objects.new(name, None); r.empty_display_size = 0.15; bpy.context.scene.collection.objects.link(r); return r
def adopt(root, *objs):
    bpy.context.view_layer.update()
    for o in objs:
        if o is root: continue
        mw = o.matrix_world.copy(); o.parent = root; o.matrix_world = mw
    return root
def P(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
def mat(name, color, rough=0.5, metallic=0.0, **inputs):
    """get-or-create a plain Principled material. extra kwargs are Principled input names with spaces as underscores, e.g. Sheen_Weight=0.3, Alpha=0.5, Emission_Strength=3."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; p = P(m)
    p.inputs['Base Color'].default_value = (*col(color), 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metallic
    for k, v in inputs.items():
        k = k.replace('_', ' ')
        if k in p.inputs: p.inputs[k].default_value = (*col(v), 1) if 'Color' in k else v
    return m
def pbr(name, tex_id, tile=1.0, tint=None, **kw):
    """get-or-create a material from a downloaded Poly Haven texture set (S/assets/tex/<tex_id>). tint: sRGB hex or linear rgb multiplied over the diffuse."""
    m = bpy.data.materials.get(name)
    return m or pbr_material(name, tex_id, tile=tile, tint=col(tint) if tint is not None else None, **kw)
def add_bump(m, scale=300.0, strength=0.3, distance=0.002, detail=2.0):
    """fine procedural noise bump (cloth weave / plaster grain) on a Principled material"""
    nt = m.node_tree; p = P(m)
    if p.inputs['Normal'].links: return m
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = strength; b.inputs['Distance'].default_value = distance
    nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs[0], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal']); return m
def obj_from_bm(name, bm, material=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if material: me.materials.append(material)
    return o
def box(name, size, loc=(0, 0, 0), material=None, bevel=0.0, segments=3):
    """axis-aligned box of size (x,y,z) centred at loc, optionally with rounded edges"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(size) * 0.45), segments=segments, profile=0.5, affect='EDGES', clamp_overlap=True)
    bmesh.ops.translate(bm, vec=loc, verts=bm.verts); o = obj_from_bm(name, bm, material); smooth(o); return o
def cyl(name, radius, depth, loc=(0, 0, 0), material=None, radius_top=None, segments=48, bevel=0.0, axis='Z'):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments, radius1=radius, radius2=radius if radius_top is None else radius_top, depth=depth)
    if bevel > 0:
        edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.6]
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=3, profile=0.5, affect='EDGES', clamp_overlap=True)
    if axis == 'X': bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'Y'), verts=bm.verts)
    if axis == 'Y': bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'X'), verts=bm.verts)
    bmesh.ops.translate(bm, vec=loc, verts=bm.verts); o = obj_from_bm(name, bm, material); smooth(o); return o
def smooth(o, angle=40):
    for p in o.data.polygons: p.use_smooth = True
    try: o.data.set_sharp_from_angle(angle=math.radians(angle))
    except Exception: pass
    return o
def finish(o):
    """apply all modifiers of a mesh object (so it can be duplicated cheaply) and smooth-shade it"""
    if o.type != 'MESH' or not o.modifiers: return o
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
    old = o.data; o.modifiers.clear(); o.data = me
    if old.users == 0: bpy.data.meshes.remove(old)
    return o
def tri_count(objs): return sum(len(p.vertices) - 2 for o in objs if o.type == 'MESH' for p in o.data.polygons)
def bounds(objs):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    return Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))), Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
def family(root):
    out = []; stack = [root]
    while stack:
        o = stack.pop(); out.append(o); stack.extend(o.children)
    return out
def thumb(roots, name, res=420, samples=16, views=('front', 'persp', 'top'), bg=(0.9, 0.9, 0.92)):
    """Render the given root objects (already placed in the scene) from 3 views into S/assets/thumbs/<name>.jpg. FRONT view = camera on the -Y side."""
    import subprocess
    scene = bpy.context.scene; objs = [o for r in roots for o in family(r)]; lo, hi = bounds(objs)
    c = (lo + hi) / 2; w, d, h = hi - lo; R = max(w, d, h, 0.05)
    world = bpy.data.worlds.new('w'); scene.world = world; world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (*bg, 1); world.node_tree.nodes['Background'].inputs[1].default_value = 0.9
    sun = bpy.data.objects.new('thumb_sun', bpy.data.lights.new('thumb_sun', 'SUN')); sun.data.energy = 2.5; sun.data.angle = math.radians(6); sun.rotation_euler = (math.radians(50), 0, math.radians(-35)); scene.collection.objects.link(sun)
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=R * 6); bmesh.ops.translate(bm, vec=(c.x, c.y, lo.z - 0.001), verts=bm.verts); obj_from_bm('thumb_floor', bm, mat('thumb_floor', (0.75, 0.75, 0.75), 0.9))
    cam = bpy.data.objects.new('thumb_cam', bpy.data.cameras.new('thumb_cam')); scene.collection.objects.link(cam); scene.camera = cam
    scene.render.engine = 'CYCLES'; scene.cycles.samples = samples; scene.cycles.use_denoising = True; scene.render.resolution_x = scene.render.resolution_y = res
    scene.render.image_settings.file_format = 'JPEG'; scene.render.image_settings.quality = 90
    def look(loc, tgt): cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    os.makedirs(os.path.join(ASSETS, 'thumbs'), exist_ok=True); outs = []
    for v in views:
        if v == 'front': cam.data.type = 'ORTHO'; cam.data.ortho_scale = max(w, h) * 1.2; look((c.x, lo.y - R * 6, c.z), (c.x, c.y, c.z))
        elif v == 'persp': cam.data.type = 'PERSP'; cam.data.lens = 40; look((c.x + R * 1.1, lo.y - R * 1.3, c.z + R * 0.7), (c.x, c.y, c.z - h * 0.05))
        elif v == 'top': cam.data.type = 'ORTHO'; cam.data.ortho_scale = max(w, d) * 1.25; cam.location = (c.x, c.y, hi.z + R * 6); cam.rotation_euler = (0, 0, 0)
        elif v == 'back': cam.data.type = 'PERSP'; cam.data.lens = 40; look((c.x - R * 1.1, hi.y + R * 1.3, c.z + R * 0.7), (c.x, c.y, c.z))
        scene.render.filepath = os.path.join(ASSETS, 'thumbs', f'_{name}_{v}.jpg'); bpy.ops.render.render(write_still=True); outs.append(scene.render.filepath)
    out = os.path.join(ASSETS, 'thumbs', name + '.jpg')
    cmd = ['ffmpeg', '-y', '-loglevel', 'error']
    for o in outs: cmd += ['-i', o]
    subprocess.run(cmd + ['-filter_complex', f'hstack=inputs={len(outs)}', out], check=True)
    for o in outs: os.remove(o)
    print('THUMB', out, 'tris', tri_count(objs), flush=True); return out

# ---- plan pixels (the drawing units used in S/apt/app.js) -> Blender metres
_AX = [[108,-177],[120,-165],[168,-120],[265,-20],[287,0],[432,148],[440,158],[527,243],[535,253],[557,275],[567,285],[585,305],[690,410],[695,430],[718,440],[1137,865],[1160,890],[1165,890.5],[1182,910],[1388,1125],[1410,1148],[1500,1236],[1512,1246],[1662,1399],[1672,1409],[1680,1421],[2000,1742],[2022,1762]]
_AY = [[135,-23],[158,0],[282,128],[300,148],[316,161],[326,171],[468,319],[490,342],[582,431],[598,441],[645,489],[668,509],[748,594],[756,604],[1088,939],[1097,949],[1250,1102],[1258,1112],[1590,1447],[1600,1457],[1835,1692],[1850,1707],[1965,1822],[1990,1847]]
def _cm(A, p):
    if p <= A[0][0]: return A[0][1] + (p - A[0][0]) * 1.012
    for (p0, c0), (p1, c1) in zip(A, A[1:]):
        if p <= p1: return c0 + (p - p0) * (c1 - c0) / (p1 - p0)
    return A[-1][1] + (p - A[-1][0]) * 1.012
_X0, _Z0 = _cm(_AX, 1060), _cm(_AY, 1060)
def plan_xy(px, py):
    """plan pixel (x east, y south) -> Blender (x, y) in metres (y north)"""
    return ((_cm(_AX, px) - _X0) / 100, -(_cm(_AY, py) - _Z0) / 100)
def plan_rect(r):
    """plan pixel rect [x1,y1,x2,y2] -> Blender (xmin, ymin, xmax, ymax)"""
    (xa, ya), (xb, yb) = plan_xy(r[0], r[1]), plan_xy(r[2], r[3]); return (min(xa, xb), min(ya, yb), max(xa, xb), max(ya, yb))
