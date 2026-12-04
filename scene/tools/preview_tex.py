#!/usr/bin/env python3
"""Download (if needed) and preview a Poly Haven texture set.
  python3 preview_tex.py <tex_id> [tile_m=1.0] [res=2k]   -> assets/thumbs/tex_<id>.jpg  (2 m floor plane + 1 m cube + 0.5 m sphere)"""
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import ph; from pbr import pbr_material
tid = sys.argv[1]; tile = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0; res = sys.argv[3] if len(sys.argv) > 3 else '2k'
print(ph.texture(tid, res))
bpy.ops.wm.read_factory_settings(use_empty=True); scene = bpy.context.scene
m = pbr_material(tid, tid, tile=tile)
bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 0, 0)); bpy.context.object.data.materials.append(m)
bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.7, 0.6, 0.5)); bpy.context.object.data.materials.append(m)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.35, location=(0.6, 0.2, 0.35), segments=48, ring_count=24); bpy.ops.object.shade_smooth(); bpy.context.object.data.materials.append(m)
world = bpy.data.worlds.new('w'); scene.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.85, 0.9, 1, 1); world.node_tree.nodes['Background'].inputs[1].default_value = 0.7
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3; sun.data.angle = math.radians(4); sun.rotation_euler = (math.radians(55), 0, math.radians(40)); scene.collection.objects.link(sun)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); scene.collection.objects.link(cam); scene.camera = cam; cam.data.lens = 32
from mathutils import Vector
cam.location = (0.4, -3.0, 1.7); cam.rotation_euler = (Vector((0, 0.2, 0.3)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
scene.render.engine = 'CYCLES'; scene.cycles.samples = 24; scene.cycles.use_denoising = True; scene.render.resolution_x, scene.render.resolution_y = 640, 420
scene.render.image_settings.file_format = 'JPEG'; scene.render.filepath = os.path.join(ROOT, 'thumbs', 'tex_' + tid + '.jpg'); bpy.ops.render.render(write_still=True)
print('THUMB', scene.render.filepath)
