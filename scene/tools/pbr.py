"""Shared PBR helper: build a Principled material from a downloaded Poly Haven texture set (assets/tex/<id>/maps.json).
   from pbr import pbr_material
   m = pbr_material('Oak floor', 'wood_floor', tile=2.0)          # tile = metres covered by one texture repeat
Uses box projection on OBJECT coordinates, so it works on meshes without UVs (walls, floors, primitive furniture)."""
import bpy, os, json, math
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def _img(path, colorspace):
    im = bpy.data.images.load(path, check_existing=True); im.colorspace_settings.name = colorspace; return im
def pbr_material(name, tex_id, tile=1.0, tint=None, tint_fac=1.0, rough_mul=1.0, rough_add=0.0, normal_strength=1.0, rotz=0.0, coord='Object', blend=0.15, value=1.0, saturation=1.0, uv_project=False):
    maps = json.load(open(os.path.join(ROOT, 'tex', tex_id, 'maps.json')))
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / tile, 1 / tile, 1 / tile); mp.inputs['Rotation'].default_value = (0, 0, math.radians(rotz))
    nt.links.new(tc.outputs['UV' if uv_project else coord], mp.inputs['Vector'])
    def tex(key, cs):
        if key not in maps: return None
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = _img(maps[key], cs)
        if not uv_project: t.projection = 'BOX'; t.projection_blend = blend
        nt.links.new(mp.outputs['Vector'], t.inputs['Vector']); return t
    d = tex('Diffuse', 'sRGB')
    if d:
        out = d.outputs['Color']
        if value != 1.0 or saturation != 1.0:
            hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value = value; hs.inputs['Saturation'].default_value = saturation
            nt.links.new(out, hs.inputs['Color']); out = hs.outputs['Color']
        if tint is not None:
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = tint_fac
            nt.links.new(out, mx.inputs[6]); mx.inputs[7].default_value = (*tint[:3], 1); out = mx.outputs[2]
        nt.links.new(out, p.inputs['Base Color'])
    elif tint is not None: p.inputs['Base Color'].default_value = (*tint[:3], 1)
    r = tex('Rough', 'Non-Color')
    if r:
        ma = nt.nodes.new('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; ma.inputs[1].default_value = rough_mul; ma.inputs[2].default_value = rough_add; ma.use_clamp = True
        nt.links.new(r.outputs['Color'], ma.inputs[0]); nt.links.new(ma.outputs[0], p.inputs['Roughness'])
    n = tex('nor_gl', 'Non-Color')
    if n:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = normal_strength
        if not uv_project: nm.space = 'OBJECT' if False else 'TANGENT'
        nt.links.new(n.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], p.inputs['Normal'])
    mt = tex('Metal', 'Non-Color')
    if mt: nt.links.new(mt.outputs['Color'], p.inputs['Metallic'])
    return m
