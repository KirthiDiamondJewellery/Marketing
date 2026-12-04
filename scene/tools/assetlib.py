"""Instancing + recolouring of normalised library assets (S/assets/lib/<id>.blend).
   from assetlib import instance, lib_info
   root = instance('sofa_02', 'Living sofa', recolor={'tint': '#efe7d8', 'sat': 0.15, 'val': 1.4})      # recolor is optional
recolor keys: tint (sRGB hex multiplied over the diffuse), sat (saturation multiplier applied first, 0 = greyscale), val (brightness multiplier),
              fac (0-1 strength of the tint multiply), only (list of material-name substrings to affect; default all), skip (substrings to leave alone).
Library convention: metres, Z up, stands on z=0, footprint centred on the origin, front faces -Y. Instances share mesh data."""
import bpy, os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_templates, _variants = {}, {}
def lib_info(aid): return json.load(open(os.path.join(ROOT, 'lib', aid + '.json')))
def _lin(h):
    h = h.lstrip('#'); v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v)
def _load(aid):
    if aid in _templates: return _templates[aid]
    path = os.path.join(ROOT, 'lib', aid + '.blend')
    with bpy.data.libraries.load(path, link=False) as (src, dst): dst.objects = list(src.objects)
    objs = [o for o in dst.objects if o is not None]
    root = next(o for o in objs if o.parent is None and o.type == 'EMPTY' and o.name.split('.')[0] == aid) if any(o.parent is None and o.type == 'EMPTY' for o in objs) else objs[0]
    _templates[aid] = (root, objs); return _templates[aid]
def _recolored(m, rc):
    key = (m.name, json.dumps(rc, sort_keys=True))
    if key in _variants: return _variants[key]
    n = m.copy(); n.name = m.name + ' ' + (rc.get('tint') or 'hsv'); nt = n.node_tree
    p = next((x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'), None)
    if p:
        bc = p.inputs['Base Color']; hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = rc.get('sat', 1.0); hs.inputs['Value'].default_value = rc.get('val', 1.0)
        if bc.links: nt.links.new(bc.links[0].from_socket, hs.inputs['Color'])
        else: hs.inputs['Color'].default_value = bc.default_value[:]
        out = hs.outputs['Color']
        if rc.get('tint'):
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = rc.get('fac', 1.0)
            nt.links.new(out, mx.inputs[6]); mx.inputs[7].default_value = (*_lin(rc['tint']), 1); out = mx.outputs[2]
        nt.links.new(out, bc)
    _variants[key] = n; return n
def instance(aid, name=None, recolor=None, collection=None):
    troot, tobjs = _load(aid); col = collection or bpy.context.scene.collection; mp = {}
    for o in tobjs:
        c = o.copy(); mp[o] = c; col.objects.link(c)
        if recolor and c.type == 'MESH':
            mats = [s.material for s in c.material_slots]
            def hit(m): return m and (not recolor.get('only') or any(k.lower() in m.name.lower() for k in recolor['only'])) and not any(k.lower() in m.name.lower() for k in recolor.get('skip', []))
            if any(hit(m) for m in mats):
                vkey = ('mesh', o.data.name, json.dumps(recolor, sort_keys=True))
                if vkey not in _variants:
                    me = o.data.copy()
                    for i, m in enumerate(mats):
                        if hit(m): me.materials[i] = _recolored(m, recolor)
                    _variants[vkey] = me
                c.data = _variants[vkey]
    for o, c in mp.items():
        if o.parent in mp: c.parent = mp[o.parent]; c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
    r = mp[troot]; r.name = name or aid; r['asset'] = aid; r['dims'] = lib_info(aid)['dims']; return r
