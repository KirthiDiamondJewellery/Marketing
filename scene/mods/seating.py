"""Seating built procedurally: sofas, armchairs, dining chairs, benches and counter stools (see common.py for the module CONTRACT).

    make_sofa(name, width=2.3, depth=0.95, style='boucle', color='#efe7d8', seats=3, scatter=None, throw_color=None)
    make_armchair(name, style='cane', wood='#8a5a33', cushion_color='#efe7d8', width=0.72)
    make_dining_chair(name, style='cane', wood='#8a5a33', seat_color='#efe7d8')
    make_bench(name, width=1.76, depth=0.36, height=0.46, wood='#8a5a33', cushion_color=None, style='plank')
    make_stool(name, height=0.68, wood='#8a5a33', seat_color='#c17a58')
    surface(slot)                      texture-set id chosen for a slot of S/assets/manifest_surfaces.json (None -> procedural fallback)

Everything is metres, Z up, built into the current scene under a root Empty; the piece stands on z=0, its footprint is centred on the origin
and you sit down from -Y (the back is at +Y). root['dims'] = (w, d, h).  All meshes are final (no modifiers), UV-mapped in metres and
parented to the root, one mesh object per material.
"""
import bpy, bmesh, math, os, sys, json, hashlib
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)
from common import col, mat, pbr, add_bump, box, cyl, smooth, finish, new_root, adopt, thumb, plan_xy, plan_rect, reset_scene, P, S, ASSETS

GEN = os.path.join(ASSETS, 'gen', 'seating')
PI = math.pi

# ================================================================================================ small helpers
def _hex(c):
    """colour ('#rrggbb' sRGB or linear rgb tuple) -> 'rrggbb' key"""
    if isinstance(c, str): return c.lstrip('#').lower()
    return ''.join('%02x' % int(round(255 * (12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055))) for x in (min(max(v, 0.0), 1.0) for v in c[:3]))
def _lum(c): r, g, b = col(c); return 0.2126 * r + 0.7152 * g + 0.0722 * b
def _mix(a, b, t):
    """mix two colours in linear space -> linear rgb tuple"""
    a, b = col(a), col(b); return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))
def _seed(*parts): return int(hashlib.md5(repr(parts).encode()).hexdigest()[:8], 16)
def _sstep(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def _unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def _noise(Pts, seed, wavelength, octaves=2):
    """smooth pseudo-random scalar field in about [-1, 1] sampled at points (n,3): a sum of random plane waves"""
    rng = np.random.default_rng(seed); Pts = np.asarray(Pts, float); out = np.zeros(len(Pts)); tot = 0.0
    for o in range(octaves):
        amp = 0.5 ** o
        for _ in range(5):
            k = rng.normal(size=3); k *= 2 * PI / (wavelength / 2 ** o) * rng.uniform(0.65, 1.35) / np.linalg.norm(k)
            out += amp * np.sin(Pts @ k + rng.uniform(0, 2 * PI))
        tot += amp * 5
    return out / tot * 2.2
def _vnormals(V, groups):
    """area-weighted vertex normals for vertices V and face groups [(idx (m,k)), ...]"""
    n = np.zeros_like(V)
    for F in groups:
        F = np.asarray(F)
        if F.ndim != 2 or F.shape[1] < 3: continue
        a = V[F[:, 0]]
        for j in range(1, F.shape[1] - 1):
            fn = np.cross(V[F[:, j]] - a, V[F[:, j + 1]] - a)
            for c in (0, j, j + 1): np.add.at(n, F[:, c], fn)
    return _unit(n)
def _rot(axis, deg):
    return np.array(Matrix.Rotation(math.radians(deg), 4, axis))
def _tr(x=0.0, y=0.0, z=0.0):
    m = np.eye(4); m[:3, 3] = (x, y, z); return m
def _frame(origin, ex, ey, ez=None):
    """4x4 matrix mapping local (x,y,z) to origin + x*ex + y*ey + z*ez"""
    ex, ey = np.asarray(ex, float), np.asarray(ey, float); ez = np.cross(ex, ey) if ez is None else np.asarray(ez, float)
    m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = ex, ey, ez, origin; return m

# ================================================================================================ surface manifest + materials
_MAN = {'mtime': None, 'slots': {}}
_SLOT_DEFAULTS = {   # scanned sets tried (when already downloaded) if the manifest is missing or lacks the slot; otherwise procedural
    'fabric_boucle': ('curly_teddy_natural', 'wool_boucle'), 'fabric_velvet': ('velour_velvet',), 'fabric_linen': ('rough_linen',), 'fabric_cotton': ('cotton_jersey', 'rough_linen'),
    'wood_teak_dark': ('walnut_veneer', 'teak_veneer'), 'wood_teak': ('teak_veneer',), 'wood_oak_light': ('oak_veneer_01', 'oak_veneer_03'), 'metal_brass': ()}
USE_SCANS = not os.environ.get('SEATING_NO_SCANS')      # set SEATING_NO_SCANS=1 to force the procedural fallback materials
def _manifest():
    path = os.path.join(ASSETS, 'manifest_surfaces.json')
    try: mt = os.path.getmtime(path)
    except OSError: mt = -1
    if mt != _MAN['mtime']:
        slots = {}
        if mt != -1:
            try:
                d = json.load(open(path))
                for k in ('slots', 'surfaces', 'materials'):
                    if isinstance(d, dict) and isinstance(d.get(k), (dict, list)): d = d[k]; break
                items = d.items() if isinstance(d, dict) else [((e.get('slot') or e.get('name')), e) for e in d if isinstance(e, dict)]
                for k, v in items:
                    if isinstance(v, (list, tuple)): v = next((x for x in v if isinstance(x, (str, dict))), None)
                    if isinstance(v, str): v = {'id': v}
                    if not isinstance(v, dict) or not isinstance(k, str): continue
                    tid = next((v[x] for x in ('id', 'tex', 'tex_id', 'texture', 'texture_id', 'ph_id', 'asset') if isinstance(v.get(x), str)), None)
                    if tid: slots[k] = dict(v, id=tid)
            except Exception: slots = {}
        _MAN.update(mtime=mt, slots=slots)
    return _MAN['slots']
def _texset(tex_id):
    try:
        maps = json.load(open(os.path.join(ASSETS, 'tex', tex_id, 'maps.json')))
        return {k: v for k, v in maps.items() if isinstance(v, str) and os.path.exists(v)}
    except Exception: return {}
def surface(slot):
    """Poly Haven texture-set id for a surface slot ('fabric_boucle', 'wood_teak', ...): the entry of S/assets/manifest_surfaces.json when present and
    downloaded, else an already-downloaded default set, else None (callers then build a procedural Principled material)."""
    if not USE_SCANS: return None
    e = _manifest().get(slot)
    if e and _texset(e['id']).get('Diffuse'): return e['id']
    for tid in _SLOT_DEFAULTS.get(slot, ()):
        if _texset(tid).get('Diffuse'): return tid
    return None
_PH_DIMS = {}
def _tile(slot, tex_id, default=0.3):
    """metres covered by one repeat of a scanned set: manifest value, else the catalogue's real-world size"""
    e = _manifest().get(slot) or {}
    if e.get('id') == tex_id:
        for k in ('tile', 'tile_m', 'size_m', 'size'):
            if isinstance(e.get(k), (int, float)) and e[k] > 0: return float(e[k])
    if not _PH_DIMS:
        try: _PH_DIMS.update({k: v.get('dimensions') for k, v in json.load(open(os.path.join(ASSETS, 'ph_textures.json'))).items()})
        except Exception: pass
        _PH_DIMS['_'] = None
    d = _PH_DIMS.get(tex_id)
    return float(d[0]) / 1000.0 if d and d[0] else default
_STATS = {}
def _tex_stats(path):
    """(mean linear rgb, grain axis 'U'|'V'|None) of a diffuse map"""
    if path not in _STATS:
        try:
            from PIL import Image
            im = Image.open(path).convert('RGB').resize((128, 128)); a = np.asarray(im, np.float32) / 255
            lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4); g = lin.mean(2)
            gx = np.abs(np.diff(g, axis=1)).mean(); gy = np.abs(np.diff(g, axis=0)).mean()
            _STATS[path] = (tuple(float(x) for x in lin.reshape(-1, 3).mean(0)), 'U' if gy > gx * 1.2 else ('V' if gx > gy * 1.2 else None))
        except Exception: _STATS[path] = ((0.5, 0.5, 0.5), None)
    return _STATS[path]
def _img(path, colorspace='sRGB'):
    im = bpy.data.images.load(path, check_existing=True); im.colorspace_settings.name = colorspace; return im

def _scan_mat(name, tex_id, tile, tint, mode='fabric', contrast=1.0, nstr=1.0, rough_mul=1.0, rough_add=0.0):
    """UV-mapped (metres) Principled material from a scanned set, re-coloured to `tint`:
    mode 'fabric' keeps only the scan's luminance structure; mode 'wood' keeps its hue variation and turns the grain along U."""
    maps = _texset(tex_id); m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = P(m); N = nt.nodes.new; L = nt.links.new
    mean, grain = _tex_stats(maps['Diffuse']); tint = col(tint)
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / tile, 1 / tile, 1)
    if mode == 'wood' and grain == 'V': mp.inputs['Rotation'].default_value = (0, 0, math.radians(90))
    L(tc.outputs['UV'], mp.inputs['Vector'])
    def tex(key, cs):
        t = N('ShaderNodeTexImage'); t.image = _img(maps[key], cs); L(mp.outputs['Vector'], t.inputs['Vector']); return t.outputs['Color']
    d = tex('Diffuse', 'sRGB')
    if mode == 'fabric':
        bw = N('ShaderNodeRGBToBW'); L(d, bw.inputs['Color']); lum = max(0.2126 * mean[0] + 0.7152 * mean[1] + 0.0722 * mean[2], 0.02)
        ma = N('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; ma.inputs[1].default_value = contrast / lum; ma.inputs[2].default_value = 1 - contrast; L(bw.outputs[0], ma.inputs[0])
        cl = N('ShaderNodeClamp'); cl.inputs['Min'].default_value = 0.3; cl.inputs['Max'].default_value = 1.6; L(ma.outputs[0], cl.inputs['Value'])
        vm = N('ShaderNodeVectorMath'); vm.operation = 'SCALE'; vm.inputs[0].default_value = tint; L(cl.outputs[0], vm.inputs['Scale']); base = vm.outputs['Vector']
    else:
        mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
        L(d, mx.inputs[6]); mx.inputs[7].default_value = (*[tint[i] / max(mean[i], 0.01) for i in range(3)], 1); base = mx.outputs[2]
        if contrast != 1.0:
            m2 = N('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.inputs[0].default_value = contrast; m2.inputs[6].default_value = (*tint, 1); L(base, m2.inputs[7]); base = m2.outputs[2]
    L(base, p.inputs['Base Color'])
    if 'Rough' in maps:
        ma = N('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; ma.inputs[1].default_value = rough_mul; ma.inputs[2].default_value = rough_add; ma.use_clamp = True
        L(tex('Rough', 'Non-Color'), ma.inputs[0]); L(ma.outputs[0], p.inputs['Roughness'])
    if 'nor_gl' in maps:
        nm = N('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = nstr; L(tex('nor_gl', 'Non-Color'), nm.inputs['Color']); L(nm.outputs['Normal'], p.inputs['Normal'])
    return m
def _mul_base(m, factor_socket):
    """multiply whatever feeds Base Color (or its constant) by a scalar socket"""
    nt = m.node_tree; p = P(m); vm = nt.nodes.new('ShaderNodeVectorMath'); vm.operation = 'SCALE'
    if p.inputs['Base Color'].links: nt.links.new(p.inputs['Base Color'].links[0].from_socket, vm.inputs[0])
    else: vm.inputs[0].default_value = p.inputs['Base Color'].default_value[:3]
    nt.links.new(factor_socket, vm.inputs['Scale']); nt.links.new(vm.outputs['Vector'], p.inputs['Base Color'])
def _chain_bump(m, height_socket, distance, strength=1.0):
    """add a bump on top of whatever already drives the normal"""
    nt = m.node_tree; p = P(m); b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = strength; b.inputs['Distance'].default_value = distance
    if p.inputs['Normal'].links: nt.links.new(p.inputs['Normal'].links[0].from_socket, b.inputs['Normal'])
    nt.links.new(height_socket, b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
def _obj_noise(m, scale, detail=2.0, k=1.0, c=0.0):
    """object-space noise * k + c -> scalar socket"""
    nt = m.node_tree; tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
    nt.links.new(tc.outputs['Object'], n.inputs['Vector']); ma = nt.nodes.new('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; ma.inputs[1].default_value = k; ma.inputs[2].default_value = c
    nt.links.new(n.outputs[0], ma.inputs[0]); return ma.outputs[0]

FABRICS = {  # slot = manifest slot; rough/sheen = Principled look; bump = add_bump(scale, strength, distance, detail) of the procedural fallback
    'boucle': dict(slot='fabric_boucle', rough=0.95, sheen=0.55, sheen_rough=0.65, nstr=1.8, contrast=0.9, rmul=0.25, radd=0.72, bump=(260.0, 0.9, 0.004, 3.0), mottle=0.05),
    'velvet': dict(slot='fabric_velvet', rough=0.78, sheen=1.0, sheen_rough=0.28, nstr=0.8, contrast=0.6, rmul=0.25, radd=0.60, bump=(900.0, 0.35, 0.0006, 2.0), mottle=0.0),
    'linen': dict(slot='fabric_linen', rough=0.92, sheen=0.3, sheen_rough=0.5, nstr=1.2, contrast=0.9, rmul=0.25, radd=0.70, bump=(520.0, 0.6, 0.0012, 3.0), mottle=0.06),
    'cotton': dict(slot='fabric_cotton', rough=0.9, sheen=0.3, sheen_rough=0.5, nstr=1.0, contrast=0.8, rmul=0.25, radd=0.68, bump=(700.0, 0.5, 0.0008, 2.0), mottle=0.05),
    'canvas': dict(slot='fabric_linen', rough=0.85, sheen=0.15, sheen_rough=0.5, nstr=0.9, contrast=0.7, rmul=0.25, radd=0.62, bump=(600.0, 0.5, 0.0008, 2.0), mottle=0.04),
}
def _fabric(kind, color):
    """get-or-create the upholstery material of a fabric kind ('boucle' | 'velvet' | 'linen' | 'cotton' | 'canvas') in a colour"""
    f = FABRICS[kind]; name = f'seat_{kind}_{_hex(color)}'
    m = bpy.data.materials.get(name)
    if m: return m
    tid = surface(f['slot'])
    if tid:
        try: m = _scan_mat(name, tid, _tile(f['slot'], tid), color, 'fabric', f['contrast'], f['nstr'], f['rmul'], f['radd'])
        except Exception: m = None
    if m is None:
        m = mat(name, color, f['rough']); add_bump(m, *f['bump'][:3], detail=f['bump'][3])
    p = P(m); p.inputs['Sheen Weight'].default_value = f['sheen']; p.inputs['Sheen Roughness'].default_value = f['sheen_rough']
    p.inputs['Sheen Tint'].default_value = (*_mix(color, '#ffffff', 0.55 if kind == 'velvet' else 0.8), 1); p.inputs['Specular IOR Level'].default_value = 0.2 if kind == 'velvet' else 0.3
    if kind == 'velvet': _mul_base(m, _obj_noise(m, 7.0, 2.5, 0.55, 0.70))          # brushed-nap patches
    elif f['mottle'] > 0: _mul_base(m, _obj_noise(m, 5.0, 3.0, 2 * f['mottle'], 1 - f['mottle']))
    return m

def _wood(color, gloss=0.0):
    """get-or-create a solid-wood material tinted to an sRGB hex (dark teak / teak / light oak scans by luminance, grain along UV-U)"""
    name = f'seat_wood_{_hex(color)}'
    m = bpy.data.materials.get(name)
    if m: return m
    lum = _lum(color); slot = 'wood_teak_dark' if lum < 0.07 else ('wood_teak' if lum < 0.3 else 'wood_oak_light'); tid = surface(slot)
    if tid:
        try: m = _scan_mat(name, tid, _tile(slot, tid, 1.0), color, 'wood', 0.9, 0.7, 0.55, 0.16)
        except Exception: m = None
    if m is None:       # procedural grain: stretched noise bands along U
        m = mat(name, color, 0.42); nt = m.node_tree; p = P(m); N = nt.nodes.new; L = nt.links.new
        tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.2, 55.0, 1.0); L(tc.outputs['UV'], mp.inputs['Vector'])
        n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3.0; n.inputs['Detail'].default_value = 6.0; n.inputs['Distortion'].default_value = 0.6; L(mp.outputs['Vector'], n.inputs['Vector'])
        ma = N('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; ma.inputs[1].default_value = 0.9; ma.inputs[2].default_value = 0.55; L(n.outputs[0], ma.inputs[0]); _mul_base(m, ma.outputs[0])
        _chain_bump(m, n.outputs[0], 0.0004, 0.5)
    P(m).inputs['Coat Weight'].default_value = 0.15 + gloss; P(m).inputs['Coat Roughness'].default_value = 0.25
    return m
def _brass():
    m = bpy.data.materials.get('seat_brass')
    if m: return m
    tid = surface('metal_brass')
    if tid:
        try: return pbr('seat_brass', tid, tile=_tile('metal_brass', tid, 0.5))
        except Exception: pass
    m = mat('seat_brass', '#b8893a', 0.3, 1.0); nt = m.node_tree       # antique brass: uneven polish
    nt.links.new(_obj_noise(m, 40.0, 4.0, 0.3, 0.14), P(m).inputs['Roughness']); return m
def _cane_mat():
    """natural cane / rattan skin: honey colour modulated by the per-strand 'tone' attribute, glossy skin, fibre lines along U"""
    m = bpy.data.materials.get('seat_cane')
    if m: return m
    m = mat('seat_cane', '#c9a36a', 0.42); nt = m.node_tree; p = P(m); N = nt.nodes.new; L = nt.links.new
    a = N('ShaderNodeAttribute'); a.attribute_name = 'tone'; _mul_base(m, a.outputs['Factor'])
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (60.0, 2500.0, 1.0); L(tc.outputs['UV'], mp.inputs['Vector'])
    n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.0; n.inputs['Detail'].default_value = 2.0; L(mp.outputs['Vector'], n.inputs['Vector'])
    _chain_bump(m, n.outputs[0], 0.00015, 0.6); p.inputs['Coat Weight'].default_value = 0.25; p.inputs['Coat Roughness'].default_value = 0.3
    return m

# ================================================================================================ mesh parts
class Part:
    """a chunk of mesh: vertices v (n,3), face groups [(idx (m,k) int, luv (m,k,2) float)], optional per-vertex tone (n,)"""
    def __init__(self, v, groups, tone=None):
        self.v = np.asarray(v, float).reshape(-1, 3); self.groups = groups; self.tone = tone
    def xf(self, M):
        """transform in place by a 4x4 matrix (rigid or scale)"""
        M = np.asarray(M, float); self.v = self.v @ M[:3, :3].T + M[:3, 3]; return self
    def move(self, x=0.0, y=0.0, z=0.0): self.v = self.v + np.array((x, y, z)); return self
    def copy(self): return Part(self.v.copy(), [(i.copy(), u.copy()) for i, u in self.groups], None if self.tone is None else self.tone.copy())
    def faces(self): return [g[0] for g in self.groups]
    def tris(self): return sum(len(i) * (i.shape[1] - 2) for i, _ in self.groups)
def _join(parts):
    off = 0; V = []; G = []; T = []; any_tone = any(p.tone is not None for p in parts)
    for p in parts:
        V.append(p.v); G += [(i + off, u) for i, u in p.groups]; off += len(p.v)
        if any_tone: T.append(np.ones(len(p.v)) if p.tone is None else np.broadcast_to(np.asarray(p.tone, float), (len(p.v),)))
    return Part(np.concatenate(V), G, np.concatenate(T) if any_tone else None)
def _obj(name, parts, material, sharp=None, weighted=False):
    """mesh object from parts (joined). sharp: auto-sharp angle in degrees (None = fully smooth); weighted: area-weighted normals (flat faces stay flat)"""
    p = _join([q for q in parts if q is not None]) if isinstance(parts, (list, tuple)) else parts
    faces = []; luv = []
    for idx, u in p.groups: faces += idx.tolist(); luv.append(np.asarray(u, np.float32).reshape(-1, 2))
    me = bpy.data.meshes.new(name); me.from_pydata(p.v.tolist(), [], faces)
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.concatenate(luv).ravel())
    if p.tone is not None:
        a = np.repeat(np.asarray(p.tone, np.float32)[:, None], 4, 1); a[:, 3] = 1.0
        me.color_attributes.new('tone', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', a.ravel())
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    if material: me.materials.append(material)
    if sharp:
        try: me.set_sharp_from_angle(angle=math.radians(sharp))
        except Exception: pass
    me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if weighted:
        try:
            md = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); md.keep_sharp = True; md.weight = 60; finish(o)
        except Exception: o.modifiers.clear()
    return o

def _grid(Pts, U, Vc, wrap=False, flip=False, off=0):
    """quads + loop uvs of a (nr, nc) vertex grid stored row-major. U, Vc: (nr, nc) uv arrays, or (nr, nc+1) when wrap (last column = seam value)"""
    nr, nc = Pts.shape[:2]; r = np.arange(nr - 1)[:, None]; c = np.arange(nc if wrap else nc - 1)[None, :]; c1 = (c + 1) % nc; c1u = c + 1
    a = r * nc + c; b = r * nc + c1; d = (r + 1) * nc + c; e = (r + 1) * nc + c1
    idx = np.stack([a, b, e, d], -1).reshape(-1, 4) + off
    U = np.broadcast_to(U, (nr, nc + (1 if wrap else 0))); Vc = np.broadcast_to(Vc, (nr, nc + (1 if wrap else 0)))
    rr = np.broadcast_to(r, a.shape); cc = np.broadcast_to(c, a.shape); cu = np.broadcast_to(c1u, a.shape)
    uv = np.stack([np.stack([U[rr, cc], Vc[rr, cc]], -1), np.stack([U[rr, cu], Vc[rr, cu]], -1), np.stack([U[rr + 1, cu], Vc[rr + 1, cu]], -1), np.stack([U[rr + 1, cc], Vc[rr + 1, cc]], -1)], -2).reshape(-1, 4, 2)
    if flip: idx = idx[:, ::-1]; uv = uv[:, ::-1]
    return idx, uv

# ---------------------------------------------------------------------------------------------- soft box (cushions, arms, upholstered bodies)
def _axis_coords(L, r, nf, ne):
    a = np.array([-L / 2 + r - r * math.tan(PI / 4 * (ne - m) / ne) for m in range(ne)])
    return np.concatenate([a, np.linspace(-L / 2 + r, L / 2 - r, nf + 1), -a[::-1]])
_SIDES = {'-x': (0, -1), '+x': (0, 1), '-y': (1, -1), '+y': (1, 1), '-z': (2, -1), '+z': (2, 1)}
class SoftBox:
    """Rounded-cube lattice (all quads) centred on the origin: size (w,d,h), fillet semi-axes r (rx,ry,rz) or scalar, nf flat segments per axis,
    ne segments per 45 degrees of fillet. Deform self.v freely (self.p = un-rounded lattice coordinate, self.n = outward normal), then part()/piping()."""
    def __init__(self, size, r=0.03, nf=(8, 8, 2), ne=3):
        size = np.asarray(size, float); r = np.broadcast_to(np.asarray(r, float), (3,)).copy(); r = np.minimum(r, size * 0.499); r0 = float(r.max()); s = r / r0
        self.size = size; ax = [_axis_coords(size[i] / s[i], r0, nf[i], ne) for i in range(3)]; self.dim = n = [len(a) - 1 for a in ax]
        I, J, K = np.meshgrid(np.arange(n[0] + 1), np.arange(n[1] + 1), np.arange(n[2] + 1), indexing='ij')
        surf = (I == 0) | (I == n[0]) | (J == 0) | (J == n[1]) | (K == 0) | (K == n[2])
        self.index = np.full(I.shape, -1, int); self.index[surf] = np.arange(surf.sum())
        Pl = np.stack([ax[0][I[surf]], ax[1][J[surf]], ax[2][K[surf]]], -1); half = size / s / 2
        inner = np.clip(Pl, -(half - r0), half - r0); d = _unit(Pl - inner)
        self.v = (inner + r0 * d) * s; self.n = _unit(d / s); self.p = Pl * s; self.ijk = np.stack([I[surf], J[surf], K[surf]], -1)
        self.quads = {}
        for side, (a, sg) in _SIDES.items():
            b, c = [x for x in range(3) if x != a]; sl = [slice(None)] * 3; sl[a] = 0 if sg < 0 else n[a]; g = self.index[tuple(sl)]        # (nb+1, nc+1)
            q = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4)
            if (sg > 0) != (a != 1): q = q[:, ::-1]           # b x c = +a for a in (0, 2), -a for a = 1
            self.quads[side] = q
    def mask(self, side):
        a, sg = _SIDES[side]; return self.ijk[:, a] == (0 if sg < 0 else self.dim[a])
    def crown(self, side, amount, power=2.0, shift=(0.0, 0.0)):
        """dome the interior of one face outwards (zero at its seams): crowned tops, bulging boxing strips"""
        a, sg = _SIDES[side]; b, c = [x for x in range(3) if x != a]; m = self.mask(side)
        u = self.p[m, b] / (self.size[b] / 2); w = self.p[m, c] / (self.size[c] / 2)
        u = u + shift[0] * (u * u - 1); w = w + shift[1] * (w * w - 1)
        self.v[m, a] += sg * amount * (1 - np.abs(u) ** power) * (1 - np.abs(w) ** power); return self
    def noise(self, amp, wavelength, seed, octaves=2):
        self.v += self.normals() * (amp * _noise(self.v, seed, wavelength, octaves))[:, None]; return self
    def normals(self): return _vnormals(self.v, list(self.quads.values()))
    def loop(self, side):
        """ordered vertex indices around the seam of a face"""
        a, sg = _SIDES[side]; sl = [slice(None)] * 3; sl[a] = 0 if sg < 0 else self.dim[a]; g = self.index[tuple(sl)]
        return np.concatenate([g[:-1, 0], g[-1, :-1], g[:0:-1, -1], g[0, :0:-1]])
    def part(self, sides=None, uv_off=(0.0, 0.0)):
        groups = []
        for side, q in self.quads.items():
            if sides is not None and side not in sides: continue
            a, sg = _SIDES[side]; b, c = [x for x in range(3) if x != a]
            uv = np.stack([self.p[q, b] * (sg if a != 1 else -sg), self.p[q, c]], -1) + np.asarray(uv_off) + (a * 0.37, a * 0.21)
            groups.append((q.copy(), uv))
        return Part(self.v.copy(), groups)
    def piping(self, side, radius=0.004, sides=5, lift=0.3, span=None):
        """welt cord along the seam of a face (span=(i0, i1) keeps only part of the loop -> open tube)"""
        lp = self.loop(side); nrm = self.normals()[lp]; pts = self.v[lp] + nrm * radius * lift
        if span is None: return _tube(pts, radius, sides, closed=True, up=nrm)
        i0, i1 = span; sel = np.arange(i0, i1 + 1) % len(lp); return _tube(pts[sel], radius, sides, closed=False, up=nrm[sel])

def _tube(path, radius, sides=6, closed=False, up=None, caps=True):
    """tube swept along a polyline (n,3); radius scalar or (n,); up: reference normals (n,3) or one vector"""
    path = np.asarray(path, float); n = len(path); rad = np.broadcast_to(np.asarray(radius, float), (n,))
    tan = _unit(np.roll(path, -1, 0) - np.roll(path, 1, 0)) if closed else _unit(np.gradient(path, axis=0))
    upv = np.broadcast_to(np.asarray((0, 0, 1) if up is None else up, float), (n, 3)); side = np.cross(tan, upv)
    bad = np.linalg.norm(side, axis=1) < 1e-6; side[bad] = np.cross(tan[bad], np.array([1.0, 0.3, 0.2])); side = _unit(side); nrm = np.cross(side, tan)
    a = np.linspace(0, 2 * PI, sides, endpoint=False)
    ring = rad[:, None, None] * (np.cos(a)[None, :, None] * nrm[:, None, :] + np.sin(a)[None, :, None] * side[:, None, :])
    seg = np.linalg.norm(np.diff(path, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(seg)])
    if closed:
        Pg = np.concatenate([path[:, None, :] + ring, (path[:1, None, :] + ring[:1])], 0)      # duplicate first ring (uv seam), merged below
        s = np.concatenate([s, [s[-1] + np.linalg.norm(path[0] - path[-1])]])
    else: Pg = path[:, None, :] + ring
    nr = len(Pg); U = np.broadcast_to(s[:, None], (nr, sides + 1)); Vc = np.broadcast_to((np.arange(sides + 1) * 2 * PI / sides * float(rad.mean()))[None, :], (nr, sides + 1))
    idx, uv = _grid(Pg, U, Vc, wrap=True)
    V = Pg.reshape(-1, 3)
    if closed: idx = np.where(idx >= n * sides, idx - n * sides, idx); V = V[:n * sides]
    groups = [(idx, uv)]
    if not closed and caps:
        for k, rev in ((0, True), (n - 1, False)):
            f = np.arange(sides)[None, :] + k * sides; groups.append((f[:, ::-1] if rev else f, np.zeros((1, sides, 2))))
    return Part(V, groups)

# ---------------------------------------------------------------------------------------------- knife-edge pillow (scatter cushions)
def _pillow(w, h, t, seed, n=14, pinch=0.04, plump=0.68, piping=0.0, chop=0.0):
    """stuffed square/lumbar pillow lying in the local xy plane (thickness along z, centred): concave sides, thin 'ears', lens profile,
    tension creases fanning out of the corners. piping > 0 adds a welt of that radius around the seam; chop = depth of a 'karate chop' in the top edge."""
    rng = np.random.default_rng(seed); a = np.linspace(-1, 1, n + 1); u = np.sin(a * PI / 2)
    Ug, Vg = np.meshgrid(u, u, indexing='ij'); Cu, Cv = np.meshgrid(np.cos(a * PI / 2), np.cos(a * PI / 2), indexing='ij')
    k = 1 - 0.03 * (np.abs(Ug) * np.abs(Vg)) ** 5
    X = w / 2 * Ug * (1 - pinch * (1 - Vg ** 2) ** 1.5) * k; Y = h / 2 * Vg * (1 - pinch * (1 - Ug ** 2) ** 1.5) * k
    prof = (np.clip(Cu, 0, 1) * np.clip(Cv, 0, 1)) ** (2 * plump)
    crease = np.zeros_like(prof)
    for su in (-1, 1):
        for sv in (-1, 1):
            du = 1 - su * Ug; dv = 1 - sv * Vg; dist = np.hypot(du, dv); ang = np.arctan2(dv, du)
            crease += np.sin(ang * rng.integers(5, 8) * 2 + rng.uniform(0, 6.28)) * np.exp(-(dist / 0.55) ** 2) * np.clip(dist / 0.25, 0, 1)
    prof = prof * (1 + 0.16 * crease)
    if chop > 0: Y = Y - chop * np.exp(-(Ug / 0.5) ** 2) * _sstep(0.0, 1.0, Vg) * (1 - 0.6 * prof) ; prof = prof * (1 - 0.25 * np.exp(-(Ug / 0.25) ** 2) * _sstep(0.2, 1.0, Vg))
    lump = _noise(np.stack([X, Y, 0 * X], -1).reshape(-1, 3), seed + 1, 0.22).reshape(X.shape) * 0.05
    Zf = t * 0.54 * prof * (1 + lump); Zb = t * 0.46 * prof * (1 - lump)
    N1 = n + 1; idf = np.arange(N1 * N1).reshape(N1, N1); inner = np.zeros((N1, N1), bool); inner[1:-1, 1:-1] = True
    idb = idf.copy(); idb[inner] = N1 * N1 + np.arange(inner.sum())
    V = np.concatenate([np.stack([X, Y, Zf], -1).reshape(-1, 3), np.stack([X, Y, -Zb], -1)[inner]])
    qf = np.stack([idf[:-1, :-1], idf[1:, :-1], idf[1:, 1:], idf[:-1, 1:]], -1).reshape(-1, 4); qb = np.stack([idb[:-1, :-1], idb[:-1, 1:], idb[1:, 1:], idb[1:, :-1]], -1).reshape(-1, 4)
    uvf = np.stack([X, Y], -1).reshape(-1, 2); off = rng.uniform(0, 1, 2)
    groups = [(qf, uvf[qf] + off), (qb, uvf[np.stack([idf[:-1, :-1], idf[:-1, 1:], idf[1:, 1:], idf[1:, :-1]], -1).reshape(-1, 4)] * (-1, 1) + off + 0.5)]
    part = Part(V, groups)
    if piping > 0:
        lp = np.concatenate([idf[:-1, 0], idf[-1, :-1], idf[:0:-1, -1], idf[0, :0:-1]]); pts = V[lp]; out = _unit(pts * (1 / w, 1 / h, 0))
        part = _join([part, _tube(pts + out * piping * 0.4, piping, 5, closed=True, up=out)])
    return part

# ---------------------------------------------------------------------------------------------- 2D outlines
def _fillet(pts, radii, seg=4):
    """round the corners of a closed polygon [(x, y), ...]; radii: one value or one per vertex (0 keeps the corner sharp)"""
    pts = np.asarray(pts, float); n = len(pts); radii = np.broadcast_to(np.asarray(radii, float), (n,)); out = []
    for i in range(n):
        B = pts[i]; A = pts[i - 1]; C = pts[(i + 1) % n]; u = A - B; v = C - B; lu = np.linalg.norm(u); lv = np.linalg.norm(v); u = u / lu; v = v / lv
        cosang = float(np.clip(np.dot(u, v), -1, 1)); ang = math.acos(cosang); r = float(radii[i])
        if r <= 0 or ang > PI - 1e-3 or ang < 1e-3: out.append(B); continue
        tl = min(r / math.tan(ang / 2), 0.48 * lu, 0.48 * lv); r = tl * math.tan(ang / 2); cen = B + _unit(u + v) * (r / math.sin(ang / 2))
        p0 = B + u * tl; p1 = B + v * tl; a0 = math.atan2(*(p0 - cen)[::-1]); a1 = math.atan2(*(p1 - cen)[::-1]); da = (a1 - a0 + PI) % (2 * PI) - PI
        ns = max(1, int(round(seg * (PI - ang) / (PI / 2))))
        for k in range(ns + 1): a = a0 + da * k / ns; out.append(cen + r * np.array((math.cos(a), math.sin(a))))
    return np.array(out)
def _ccw(poly):
    poly = np.asarray(poly, float); x, y = poly[:, 0], poly[:, 1]
    return poly if np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) > 0 else poly[::-1].copy()
def _inset(poly, d):
    """offset a counter-clockwise polygon inwards by d (mitred, clamped)"""
    e = _unit(np.roll(poly, -1, 0) - poly); nin = np.stack([-e[:, 1], e[:, 0]], -1); nprev = np.roll(nin, 1, 0)
    b = _unit(nin + nprev); c = np.clip(np.sum(b * nin, -1), 0.5, 1.0); return poly + b * (d / c)[:, None]
def _rrect(w, t, r, cs=3):
    """rounded rectangle outline (4(cs+1) points, counter-clockwise)"""
    r = max(min(r, w / 2 - 1e-5, t / 2 - 1e-5), 1e-5); pts = []
    for cx, cy, a0 in ((w / 2 - r, -t / 2 + r, -90), (w / 2 - r, t / 2 - r, 0), (-w / 2 + r, t / 2 - r, 90), (-w / 2 + r, -t / 2 + r, 180)):
        for k in range(cs + 1): a = math.radians(a0 + 90 * k / cs); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return np.array(pts)
def _perim(p2): return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([p2, p2[:1]]), axis=0), axis=1))])
def _spline(ctrl, per=6):
    """Catmull-Rom curve through control points (n,k) -> ((n-1)*per+1, k)"""
    c = np.asarray(ctrl, float); p = np.concatenate([c[:1] * 2 - c[1:2], c, c[-1:] * 2 - c[-2:-1]]); out = []
    for i in range(1, len(p) - 2):
        for k in range(per):
            t = k / per; out.append(0.5 * ((2 * p[i]) + (-p[i - 1] + p[i + 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t * t + (-p[i - 1] + 3 * p[i] - 3 * p[i + 1] + p[i + 2]) * t ** 3))
    out.append(c[-1]); return np.array(out)

# ---------------------------------------------------------------------------------------------- wood: lofted bars, prisms, turnings
_QR = lambda nb: [(1 - math.sin(PI / 2 * k / (nb + 1)), 1 - math.cos(PI / 2 * k / (nb + 1))) for k in range(nb + 1)]      # quarter-round: (inset, offset) fractions
def _loft(stations, r_end=None, cs=3, nb=2, caps=(True, True), uv_off=None):
    """solid bar through stations [(centre, ex, ey, w, t, r), ...]: a rounded rectangle (w along ex, t along ey, corner radius r) in the plane (ex, ey)
    at each station (planes may be oblique to the path: flat feet, mitres). Ends are closed with rounded edges. UV: U along the bar (grain), V around."""
    st = [(np.asarray(c, float), np.asarray(ex, float), np.asarray(ey, float), w, t, r) for c, ex, ey, w, t, r in stations]
    rings = []; U = []; s = 0.0
    def add(c, ex, ey, w, t, r, inset, s):
        p2 = _rrect(w - 2 * inset, t - 2 * inset, max(r - inset, 0.0004), cs); rings.append((c + p2[:, :1] * ex + p2[:, 1:] * ey, p2)); U.append(s)
    d0 = _unit(st[1][0] - st[0][0]); d1 = _unit(st[-1][0] - st[-2][0])
    for i, (c, ex, ey, w, t, r) in enumerate(st):
        if i > 0: s += float(np.linalg.norm(c - st[i - 1][0]))
        if i == 0 and caps[0]:
            b = min(r_end if r_end is not None else r, w * 0.45, t * 0.45)
            for fi, fo in _QR(nb): add(c + d0 * b * fo, ex, ey, w, t, r, b * fi, b * fo)
            add(c + d0 * b, ex, ey, w, t, r, 0.0, b)
        elif i == len(st) - 1 and caps[1]:
            b = min(r_end if r_end is not None else r, w * 0.45, t * 0.45); add(c - d1 * b, ex, ey, w, t, r, 0.0, s - b)
            for fi, fo in _QR(nb)[::-1]: add(c - d1 * b * fo, ex, ey, w, t, r, b * fi, s - b * fo)
        else: add(c, ex, ey, w, t, r, 0.0, s)
    Pg = np.stack([r[0] for r in rings]); nr, K = Pg.shape[:2]; rng = np.random.default_rng(_seed('loft', round(float(Pg.sum()), 5)))
    off = rng.uniform(0, 1, 2) if uv_off is None else np.asarray(uv_off, float)
    Ug = np.broadcast_to(np.array(U)[:, None], (nr, K + 1)) + off[0]; Vg = np.stack([_perim(r[1]) for r in rings]) + off[1]
    flip = float(np.dot(st[-1][0] - st[0][0], np.cross(st[0][1], st[0][2]))) < 0
    idx, uv = _grid(Pg, Ug, Vg, wrap=True, flip=flip); groups = [(idx, uv)]
    for k, on, rev in ((0, caps[0], not flip), (nr - 1, caps[1], flip)):
        if on:
            f = np.arange(K)[None, :] + k * K; u = rings[k][1][None, :, ::-1] + off
            groups.append((f[:, ::-1], u[:, ::-1]) if rev else (f, u))
    return Part(Pg.reshape(-1, 3), groups)
def _bar(p0, p1, w, t, w1=None, t1=None, r=0.005, up=(0, 0, 1), r_end=None, cs=3):
    """straight (optionally tapered) bar from p0 to p1; w is measured along `up` x axis... i.e. ex = normalised (up x axis), ey = axis x ex"""
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); ax = _unit(p1 - p0); ex = np.cross(np.asarray(up, float), ax)
    if np.linalg.norm(ex) < 1e-6: ex = np.cross((1.0, 0, 0), ax)
    ex = _unit(ex); ey = np.cross(ax, ex)
    return _loft([(p0, ex, ey, w, t, r), (p1, ex, ey, w if w1 is None else w1, t if t1 is None else t1, r)], r_end=r_end, cs=cs)
def _prism(poly, z0, z1, bevel=0.004, nb=2, grain=None, nlen=1, M=None, caps=(True, True)):
    """extrude a closed 2D outline (local xy) from local z0 to z1 with quarter-round top and bottom edges. grain=None: wood grain along the extrusion;
    grain=(gx, gy): grain along that direction of the outline plane (boards cut to a shape). M: 4x4 local -> piece matrix."""
    poly = _ccw(poly); K = len(poly); rings = []; zs = []; b0 = bevel if caps[0] else 0.0; b1 = bevel if caps[1] else 0.0
    if caps[0]:
        for fi, fo in _QR(nb): rings.append(_inset(poly, bevel * fi)); zs.append(z0 + bevel * fo)
    for k in range(nlen + 1): rings.append(poly); zs.append(z0 + b0 + (z1 - z0 - b0 - b1) * k / nlen)
    if caps[1]:
        for fi, fo in _QR(nb)[::-1]: rings.append(_inset(poly, bevel * fi)); zs.append(z1 - bevel * fo)
    Pg = np.stack([np.concatenate([r, np.full((K, 1), z)], 1) for r, z in zip(rings, zs)]); nr = len(rings)
    rng = np.random.default_rng(_seed('prism', round(float(Pg.sum()), 5))); off = rng.uniform(0, 1, 2); per = _perim(poly)
    if grain is None: Ug = np.broadcast_to(np.array(zs)[:, None], (nr, K + 1)) + off[0]; Vg = np.broadcast_to(per[None, :], (nr, K + 1)) + off[1]
    else: Ug = np.broadcast_to(per[None, :], (nr, K + 1)) + off[0]; Vg = np.broadcast_to(np.array(zs)[:, None], (nr, K + 1)) + off[1]
    idx, uv = _grid(Pg, Ug, Vg, wrap=True); groups = [(idx, uv)]
    g = np.array((0.0, 1.0)) if grain is None else _unit(np.asarray(grain, float)); gp = np.array((-g[1], g[0]))
    for k, on, rev in ((0, caps[0], True), (nr - 1, caps[1], False)):
        if on:
            f = np.arange(K)[None, :] + k * K; u = np.stack([rings[k] @ g, rings[k] @ gp], -1)[None] + off + (0.31 * k, 0.17)
            groups.append((f[:, ::-1], u[:, ::-1]) if rev else (f, u))
    p = Part(Pg.reshape(-1, 3), groups)
    return p.xf(M) if M is not None else p
def _lathe(profile, segs=20, M=None, cap=(True, True)):
    """surface of revolution about local z from a profile [(r, z), ...] listed bottom to top (r = 0 at an end closes it with a pole)"""
    pr = np.asarray(profile, float); a = np.linspace(0, 2 * PI, segs, endpoint=False); body = pr[(pr[:, 0] > 1e-6)]; lo_pole = pr[0, 0] <= 1e-6; hi_pole = pr[-1, 0] <= 1e-6
    body = pr[(1 if lo_pole else 0):(len(pr) - (1 if hi_pole else 0))]; nr = len(body)
    Pg = np.stack([body[:, :1] * np.cos(a)[None, :], body[:, :1] * np.sin(a)[None, :], np.broadcast_to(body[:, 1:], (nr, segs))], -1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pr, axis=0), axis=1))]); sb = s[(1 if lo_pole else 0):(len(pr) - (1 if hi_pole else 0))]; rmax = float(pr[:, 0].max())
    off = np.random.default_rng(_seed('lathe', round(float(pr.sum()), 5))).uniform(0, 1, 2)
    Ug = np.broadcast_to(sb[:, None], (nr, segs + 1)) + off[0]; Vg = np.broadcast_to((np.arange(segs + 1) * 2 * PI * rmax / segs)[None, :], (nr, segs + 1)) + off[1]
    idx, uv = _grid(Pg, Ug, Vg, wrap=True); V = [Pg.reshape(-1, 3)]; groups = [(idx, uv)]; nv = nr * segs
    for pole, row, zr, sv, rev in ((lo_pole, 0, pr[0], s[0], True), (hi_pole, nr - 1, pr[-1], s[-1], False)):
        ring = np.arange(segs) + row * segs
        if pole:
            V.append(np.array([[0, 0, zr[1]]])); tri = np.stack([ring, np.roll(ring, -1), np.full(segs, nv)], -1); tuv = np.stack([np.stack([Ug[row, :-1], Vg[row, :-1]], -1), np.stack([Ug[row, 1:], Vg[row, 1:]], -1), np.stack([np.full(segs, sv + off[0]), (Vg[row, :-1] + Vg[row, 1:]) / 2], -1)], 1)
            groups.append((tri[:, ::-1], tuv[:, ::-1]) if rev else (tri, tuv)); nv += 1
        elif cap[0 if rev else 1]:
            u = Pg[row][None, :, :2] + off; f = ring[None, :]
            groups.append((f[:, ::-1], u[:, ::-1]) if rev else (f, u))
    p = Part(np.concatenate(V), groups)
    return p.xf(M) if M is not None else p

# ---------------------------------------------------------------------------------------------- woven cane
def _cane(w, h, pitch=0.014, clip='rect', seed=0, bend=None, margin=0.004, binder=0.0055):
    """open six-way cane weave filling a w x h window in the local xy plane (front = +z): pairs of vertical and horizontal strands plus single diagonals
    through the corners of the octagonal holes. Strands are modelled ribbons (you really see through the holes). clip: 'rect' | 'ellipse';
    bend: optional f(x, y) -> z offset (curved backs); binder: width of the flat cane strip covering the perimeter (0 = none)."""
    rng = np.random.default_rng(seed); Pp = pitch; ws = 0.165 * Pp; wd = 0.135 * Pp; dl = 0.125 * Pp; th = 0.0006; a2, b2 = w / 2 + margin, h / 2 + margin
    def span(c, d):
        """parameter range of the line c + t d inside the window"""
        if clip == 'ellipse':
            A = (d[0] / a2) ** 2 + (d[1] / b2) ** 2; B = 2 * (c[0] * d[0] / a2 ** 2 + c[1] * d[1] / b2 ** 2); C = (c[0] / a2) ** 2 + (c[1] / b2) ** 2 - 1; disc = B * B - 4 * A * C
            if disc <= 0: return None
            q = math.sqrt(disc); return ((-B - q) / (2 * A), (-B + q) / (2 * A))
        t0, t1 = -1e9, 1e9
        for k, lim in ((0, a2), (1, b2)):
            if abs(d[k]) < 1e-9:
                if abs(c[k]) > lim: return None
            else:
                ta, tb = (-lim - c[k]) / d[k], (lim - c[k]) / d[k]; t0 = max(t0, min(ta, tb)); t1 = min(t1, max(ta, tb))
        return (t0, t1) if t1 - t0 > 1e-4 else None
    ribbons = []        # (centre, dir, t0, t1, width, layer z)
    nx = int(math.ceil(a2 / Pp)) + 1; ny = int(math.ceil(b2 / Pp)) + 1; r2 = math.sqrt(0.5)
    for i in range(-nx, nx + 1):
        for sgn in (-1, 1):
            c = (i * Pp + sgn * dl, 0.0); sp = span(c, (0.0, 1.0))
            if sp: ribbons.append((c, (0.0, 1.0), sp, ws, 0.0 if sgn < 0 else 2 * th))
    for j in range(-ny, ny + 1):
        for sgn in (-1, 1):
            c = (0.0, j * Pp + sgn * dl); sp = span(c, (1.0, 0.0))
            if sp: ribbons.append((c, (1.0, 0.0), sp, ws, th if sgn < 0 else 3 * th))
    for k in range(-(nx + ny), nx + ny + 1):
        for d, zl, c in (((r2, r2), 4 * th, ((k + 0.5) * Pp, 0.0)), ((r2, -r2), 5 * th, ((k + 0.5) * Pp, 0.0))):
            sp = span(c, d)
            if sp: ribbons.append((c, d, sp, wd, zl))
    V = []; Q = []; UV = []; T = []; nv = 0
    for c, d, (t0, t1), wr, zl in ribbons:
        ns = 1 if bend is None else max(1, int(math.ceil((t1 - t0) / 0.035))); t = np.linspace(t0, t1, ns + 1); c = np.asarray(c); d = np.asarray(d); nrm = np.array((-d[1], d[0]))
        ctr = c[None, :] + t[:, None] * d[None, :]; rows = []
        for off, zz in ((-wr / 2, zl), (0.0, zl + th * 1.6), (wr / 2, zl)):
            pp = ctr + nrm * off; z = np.full(len(pp), zz) + (0.0 if bend is None else bend(pp[:, 0], pp[:, 1])); rows.append(np.column_stack([pp, z]))
        Pg = np.stack(rows, 1); u0 = rng.uniform(0, 1); Ug = np.broadcast_to((t - t0 + u0)[:, None], (ns + 1, 3)); Vg = np.broadcast_to(np.array((0, wr / 2, wr))[None, :], (ns + 1, 3))
        idx, uv = _grid(Pg, Ug, Vg, off=nv); V.append(Pg.reshape(-1, 3)); Q.append(idx); UV.append(uv); T.append(np.full(len(Pg) * 3, rng.uniform(0.8, 1.12))); nv += len(Pg) * 3
    part = Part(np.concatenate(V), [(np.concatenate(Q), np.concatenate(UV))], np.concatenate(T))
    if binder > 0:      # flat strip of binder cane laid over the edge where the strands disappear into the frame
        if clip == 'ellipse':
            aa = np.linspace(0, 2 * PI, 49)[:-1]; pin = np.stack([(w / 2 - binder) * np.cos(aa), (h / 2 - binder) * np.sin(aa)], -1); pout = np.stack([(w / 2 + 0.002) * np.cos(aa), (h / 2 + 0.002) * np.sin(aa)], -1)
        else:
            pin = np.array([(-w / 2 + binder, -h / 2 + binder), (w / 2 - binder, -h / 2 + binder), (w / 2 - binder, h / 2 - binder), (-w / 2 + binder, h / 2 - binder)])
            pout = np.array([(-w / 2 - 0.002, -h / 2 - 0.002), (w / 2 + 0.002, -h / 2 - 0.002), (w / 2 + 0.002, h / 2 + 0.002), (-w / 2 - 0.002, h / 2 + 0.002)])
            if bend is not None:
                dens = lambda q: np.concatenate([np.linspace(q[i], q[(i + 1) % 4], 9)[:-1] for i in range(4)]); pin, pout = dens(pin), dens(pout)
        K = len(pin); zb = 6.5 * th; rows = []
        for q, zz in ((pout, zb), ((pin + pout) / 2, zb + 0.0009), (pin, zb)):
            rows.append(np.column_stack([q, np.full(K, zz) + (0.0 if bend is None else bend(q[:, 0], q[:, 1]))]))
        Pg = np.stack(rows, 0); per = _perim(pout); idx, uv = _grid(Pg, np.broadcast_to(per[None, :], (3, K + 1)), np.broadcast_to(np.array((0, 0.003, 0.006))[:, None], (3, K + 1)), wrap=True)
        part = _join([part, Part(Pg.reshape(-1, 3), [(idx, uv)], np.full(3 * K, 0.78))])
    return part

# ================================================================================================ soft building blocks
def _seat_cushion(w, d, t, seed, crown=0.02, rplan=0.055, redge=0.032, pipe=0.004, relaxed=0.0, front_bulge=0.012, bottom=False):
    """loose box seat cushion centred on the origin (top at +t/2 before crowning): crowned top, bulging front boxing, welt cords"""
    rng = np.random.default_rng(seed); sb = SoftBox((w, d, t), (rplan, rplan, redge), nf=(max(6, int(w / 0.042)), max(6, int(d / 0.042)), 2), ne=3)
    sb.crown('+z', crown * rng.uniform(0.85, 1.2), 2.2, shift=(rng.uniform(-0.2, 0.2), rng.uniform(-0.05, 0.25)))
    sb.crown('-y', front_bulge); sb.crown('+x', 0.003); sb.crown('-x', 0.003)
    sb.noise(0.0022 + 0.004 * relaxed, 0.24, seed + 1)
    parts = [sb.part(sides=None if bottom else ('+z', '-y', '+y', '+x', '-x'))]
    if pipe > 0:
        nx = sb.dim[0]; parts += [sb.piping('+z', pipe, 5), sb.piping('-z', pipe, 4, span=(-5, nx + 5))]
    return _join(parts)
def _back_cushion(w, t, h, seed, lean=0.05, pipe=0.004, relaxed=0.0, belly=0.03):
    """loose back cushion centred on the origin, standing upright (front = -y): bellied front, slumped (thicker at the bottom, sagging top), soft dimples"""
    rng = np.random.default_rng(seed); r = min(0.062, t * 0.42); sb = SoftBox((w, t, h), r, nf=(max(8, int(w / 0.04)), 2, max(6, int(h / 0.042))), ne=4)
    sb.crown('-y', belly * rng.uniform(0.85, 1.15), 2.0, shift=(rng.uniform(-0.15, 0.15), rng.uniform(0.0, 0.3))); sb.crown('+y', 0.012); sb.crown('+z', 0.014); sb.crown('+x', 0.005); sb.crown('-x', 0.005)
    v = sb.v; front = np.clip(-sb.n[:, 1], 0, 1) ** 2
    for _ in range(2 + int(relaxed > 0)):      # dimples where somebody leaned
        cx, cz = rng.uniform(-0.3, 0.3) * w, rng.uniform(-0.25, 0.3) * h; sg = rng.uniform(0.07, 0.11)
        v[:, 1] += rng.uniform(0.007, 0.013) * (1 + relaxed) * np.exp(-((v[:, 0] - cx) ** 2 + (v[:, 2] - cz) ** 2) / sg ** 2) * front
    tz = v[:, 2] / h + 0.5; u = v[:, 0] / (w / 2)
    v[:, 1] = v[:, 1] * (1.13 - 0.28 * tz) + lean * tz ** 1.3                                   # slump: fat bottom, the top leans back on the frame
    v[:, 2] -= (0.016 * (1 - u * u) * tz ** 3 + 0.012 * np.abs(u) ** 3 * tz ** 2) * (1 + relaxed)   # the top edge sags, the top corners droop
    sb.noise(0.003 + 0.004 * relaxed, 0.2, seed + 1)
    parts = [sb.part()]
    if pipe > 0: parts += [sb.piping('-y', pipe, 5), sb.piping('+y', pipe, 4, span=(sb.dim[0] + sb.dim[2] // 2, 2 * sb.dim[0] + sb.dim[2] + sb.dim[2] // 2))]
    return _join(parts)
def _soften(part, amp, wavelength, seed):
    """lumpy stuffing: displace a part along its normals by smooth noise"""
    part.v = part.v + _vnormals(part.v, part.faces()) * (amp * _noise(part.v, seed, wavelength))[:, None]; return part
def _bvh(parts):
    p = _join(parts); polys = []
    for idx, _ in p.groups: polys += idx.tolist()
    return BVHTree.FromPolygons(p.v.tolist(), polys)
def _lean_pillow(bvh, part, x, z_seat, size, tilt, yaw, roll, y_start=-0.6, sink=0.012, press=0.02):
    """stand a pillow (built lying in xy) on the seat and slide it back (+y) until it presses into whatever is behind it"""
    hh = size[1] / 2; M = _tr(x, y_start, z_seat - sink + hh * math.cos(math.radians(tilt))) @ _rot('Z', yaw) @ _rot('X', 90 - tilt) @ _rot('Z', roll)
    part.xf(M); back = M[:3, :3] @ np.array((0, 0, -1.0)); moved = 0.0
    for it in range(3):                 # the target is not a plane: converge in a few steps
        best = 1e9
        for su in (-0.6, -0.3, 0, 0.3, 0.6):
            for sv in (-0.55, -0.2, 0.15, 0.5):
                o = M[:3, :3] @ np.array((su * size[0] / 2, sv * hh, 0.0)) + M[:3, 3] + (0, moved, 0); hit = bvh.ray_cast(Vector(o), Vector(back))
                if hit[0] is not None:
                    thick = size[2] * 0.46 * ((1 - su * su) * (1 - sv * sv)) ** 0.68; best = min(best, (hit[3] - thick + press) * back[1])
        if best > 1e8: break
        moved += best
    return part.move(y=moved)

# ================================================================================================ sofa
def _rolled_arm_profile(z0, h, wstem=0.105, R=0.075):
    """outline (x, z) of a slim rolled arm: inner face at x = 0, the roll flares outwards (+x); z0 = underside, h = top of the roll"""
    zc = h - R; pts = [(0.0, z0), (0.0, zc)]
    for k in range(1, 20): a = PI - (PI + math.radians(62)) * k / 19; pts.append((R + R * math.cos(a), zc + R * math.sin(a)))
    xe, ze = pts[-1]; pts += [(wstem + 0.012, ze - 0.012), (wstem, ze - 0.045), (wstem, z0)]
    return _fillet(pts, [0.02, 0] + [0] * 19 + [0.012, 0.03, 0.02], seg=3)
def _throw_mat(color, stripe='#f1eadb'):
    name = f'seat_throw_{_hex(color)}'
    m = bpy.data.materials.get(name)
    if m: return m
    src = _fabric('cotton', color); m = src.copy(); m.name = name; nt = m.node_tree; p = P(m)
    path = os.path.join(GEN, 'throw_stripes.png')
    if not os.path.exists(path):
        from PIL import Image
        a = np.zeros((256, 4), np.uint8)
        for lo, hi in ((0.035, 0.05), (0.07, 0.115), (0.135, 0.15), (0.2, 0.208)): a[int(lo / 0.5 * 256):int(hi / 0.5 * 256)] = 255
        os.makedirs(GEN, exist_ok=True); Image.fromarray(a[::-1].copy(), 'L').save(path)
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 2.0, 1.0); nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = _img(path, 'Non-Color'); t.extension = 'EXTEND'; nt.links.new(mp.outputs['Vector'], t.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(t.outputs['Color'], mx.inputs[0]); mx.inputs[7].default_value = (*col(stripe), 1)
    if p.inputs['Base Color'].links: nt.links.new(p.inputs['Base Color'].links[0].from_socket, mx.inputs[6])
    else: mx.inputs[6].default_value = p.inputs['Base Color'].default_value
    nt.links.new(mx.outputs[2], p.inputs['Base Color']); return m
def _print_mat(color, variant='buti', kind='cotton'):
    """hand block-printed cotton: a small repeating motif (generated mask, cached in assets/gen/seating) printed in ivory (or indigo on light grounds)"""
    name = f'seat_print_{variant}_{_hex(color)}'
    m = bpy.data.materials.get(name)
    if m: return m
    path = os.path.join(GEN, f'print_{variant}.png')
    if not os.path.exists(path):
        from PIL import Image, ImageFilter
        Nn = 256; yy, xx = np.mgrid[0:Nn, 0:Nn].astype(np.float32) / Nn; mask = np.zeros((Nn, Nn), np.float32); rng = np.random.default_rng(_seed('print', variant))
        def wrapd(a, c): return (a - c + 0.5) % 1.0 - 0.5
        if variant == 'buti':            # half-drop repeat of a small flower sprig with dots in between
            for cx, cy in ((0.25, 0.25), (0.75, 0.75)):
                dx, dy = wrapd(xx, cx), wrapd(yy, cy); rr = np.hypot(dx, dy); th = np.arctan2(dy, dx)
                mask = np.maximum(mask, (rr < 0.15 * (0.42 + 0.58 * np.abs(np.cos(3 * th)) ** 1.5)) & (rr > 0.035)); mask = np.maximum(mask, rr < 0.022)
                mask = np.maximum(mask, (np.abs(dx) < 0.012) & (dy > 0.15) & (dy < 0.26))
            for cx, cy in ((0.75, 0.25), (0.25, 0.75)): mask = np.maximum(mask, np.hypot(wrapd(xx, cx), wrapd(yy, cy)) < 0.03)
        else:                            # 'jaal': diagonal trellis with a dot in every diamond
            a_ = np.abs(wrapd((xx + yy) * 2, 0.0)); b_ = np.abs(wrapd((xx - yy) * 2, 0.0)); mask = np.maximum(a_ < 0.035, b_ < 0.035).astype(np.float32)
            for cx, cy in ((0.25, 0.0), (0.75, 0.0), (0.0, 0.25), (0.0, 0.75), (0.5, 0.25), (0.5, 0.75), (0.25, 0.5), (0.75, 0.5)): mask = np.maximum(mask, np.hypot(wrapd(xx, cx), wrapd(yy, cy)) < 0.04)
        mask = mask.astype(np.float32) * (0.8 + 0.2 * rng.random((Nn, Nn)).astype(np.float32))          # uneven hand-blocked ink
        os.makedirs(GEN, exist_ok=True); Image.fromarray((mask * 255).astype(np.uint8), 'L').filter(ImageFilter.GaussianBlur(0.8)).save(path)
    m = _fabric(kind, color).copy(); m.name = name; nt = m.node_tree; p = P(m); ink = '#f1eadb' if _lum(color) < 0.45 else '#2b3f63'
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / 0.085, 1 / 0.085, 1.0); nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = _img(path, 'Non-Color'); nt.links.new(mp.outputs['Vector'], t.inputs['Vector'])
    ma = nt.nodes.new('ShaderNodeMath'); ma.operation = 'MULTIPLY'; ma.inputs[1].default_value = 0.88; nt.links.new(t.outputs['Color'], ma.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(ma.outputs[0], mx.inputs[0]); mx.inputs[7].default_value = (*col(ink), 1)
    if p.inputs['Base Color'].links: nt.links.new(p.inputs['Base Color'].links[0].from_socket, mx.inputs[6])
    else: mx.inputs[6].default_value = p.inputs['Base Color'].default_value
    nt.links.new(mx.outputs[2], p.inputs['Base Color']); return m
def _throw(arm, xc, half_w, z_top, z_in, side, yc, width, seed, drop=0.34, fold=0.011):
    """a throw draped over an arm (Part `arm`, centred on x = xc, outer side towards `side`): hugs the arm (ray casts), hangs in folds outside, fringed hem.
    returns (cloth Part, fringe Part); cloth UV: U across, V = distance from the hem (for the stripe bands)."""
    rng = np.random.default_rng(seed); bvh = _bvh([arm]); zc = z_top - min(half_w, 0.1); nrow, ncol = 30, 15; t = np.linspace(-0.5, 0.5, ncol); t[1] = t[0] + 0.02; t[-2] = t[-1] - 0.02
    rip = lambda q: 0.6 * np.sin(2 * PI * (2.3 * q + rng_ph[0])) + 0.4 * np.sin(2 * PI * (4.1 * q + rng_ph[1])); rng_ph = rng.uniform(0, 1, 2)
    z_end = max(z_top - drop - 0.25, 0.14); cols = []; lens = []
    for j in range(ncol):
        y = yc + t[j] * width; rays = []
        for z in np.linspace(z_in, zc, 8, endpoint=False): rays.append(((xc - side * 0.6, y, z), (side, 0, 0)))
        for a in np.linspace(0, PI, 40): rays.append(((xc - side * 0.7 * math.cos(a), y, zc + 0.7 * math.sin(a)), (side * math.cos(a), 0, -math.sin(a))))
        for z in np.linspace(zc, z_end, 44)[1:]: rays.append(((xc + side * 0.6, y, z), (-side, 0, 0)))
        pts = []
        for o, d in rays:
            hit = bvh.ray_cast(Vector(o), Vector(d))
            if hit[0] is not None: pts.append((hit[0].x, hit[0].z))
            elif pts and d[2] == 0 and d[0] * side < 0: pts.append((pts[-1][0], o[2]))          # below the arm: hang straight down
        pts = np.array(pts); itop = int(np.argmax(pts[:, 1])); out = side * pts[itop:, 0]; pts[itop:, 0] = side * np.maximum.accumulate(out)      # outside: cloth cannot fold back under an overhang
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]); s_top = s[itop]
        L = min(s[-1], s_top + drop * (1 + 0.012 * math.sin(5 * t[j] + rng_ph[0] * 6))); sk = np.linspace(0, L, nrow)
        px = np.interp(sk, s, pts[:, 0]); pz = np.interp(sk, s, pts[:, 1]); tg = _unit(np.gradient(np.stack([px, pz], -1), axis=0)); nr = np.stack([-tg[:, 1], tg[:, 0]], -1) * side
        hang = _sstep(s_top + 0.05, s_top + 0.22, sk); edge = 0.3 if j in (0, ncol - 1) else 1.0
        lift = 0.004 * edge + 0.0015 + fold * hang * (1 + rip(t[j])) + 0.002 * (1 - hang) * (1 + rip(t[j] * 1.7)) * edge
        cols.append(np.stack([px + nr[:, 0] * lift, np.full(nrow, y) + 0.06 * (sk - s_top) + 0.008 * hang * np.cos(2 * PI * (2.3 * t[j] + rng_ph[0])), pz + nr[:, 1] * lift], -1)); lens.append(L - sk)
    Pg = np.stack(cols, 1); Vg = np.stack(lens, 1); Ug = np.broadcast_to((t * width)[None, :], Vg.shape)
    idx, uv = _grid(Pg, Ug, Vg, flip=side > 0); cloth = Part(Pg.reshape(-1, 3), [(idx, uv)])
    fr = []; hem = Pg[-1]; nt_ = int(width / 0.013)
    for k in range(nt_):
        q = (k + 0.5) / nt_ * (ncol - 1); j = int(q); f = q - j; p = hem[j] * (1 - f) + hem[min(j + 1, ncol - 1)] * f; ln = rng.uniform(0.045, 0.06); sw = rng.normal(0, 0.006, 2)
        path = np.array([p + (0, 0, 0.004), p + (sw[0] * 0.3, sw[1] * 0.3, -ln * 0.5), p + (sw[0], sw[1], -ln)]); fr.append(_tube(path, np.array((0.0022, 0.0026, 0.0012)), 3, caps=False))
    return cloth, _join(fr)

def make_sofa(name, width=2.3, depth=0.95, style='boucle', color='#efe7d8', seats=3, scatter=None, throw_color=None):
    """Plush sofa. style 'boucle' (chunky rounded arms, oak bun feet), 'velvet' (channel-tufted back, slim rolled arms, brass-capped legs) or
    'linen' (relaxed slip-cover with a skirt and soft piping). color = upholstery; seats = number of loose seat (and back) cushions;
    scatter = list of cushion colours (hex); throw_color = a fringed throw draped over the right arm. Seat ~0.44, arms 0.62, overall ~0.82 high."""
    if style not in ('boucle', 'velvet', 'linen'): raise ValueError(f'unknown sofa style {style!r}')
    W, D = float(width), float(depth); seats = max(1, int(seats)); seed = _seed('sofa', name, style, round(W, 3), round(D, 3)); rng = np.random.default_rng(seed)
    fab = _fabric(style, color); root = new_root(name); cloth = []; wood = []; brass = []; extra = []
    c = dict(boucle=dict(foot=0.055, deck=0.265, seat_t=0.17, arm_w=0.27, arm_h=0.62, back_t=0.17, back_h=0.69, cush_t=0.19, cush_h=0.39, lean=0.05, pipe=0.0042, relaxed=0.15),
             velvet=dict(foot=0.15, deck=0.295, seat_t=0.145, arm_w=0.155, arm_h=0.62, back_t=0.2, back_h=0.82, cush_t=0, cush_h=0, lean=0.055, pipe=0.0035, relaxed=0.0),
             linen=dict(foot=0.012, deck=0.265, seat_t=0.175, arm_w=0.2, arm_h=0.62, back_t=0.17, back_h=0.7, cush_t=0.18, cush_h=0.385, lean=0.05, pipe=0.004, relaxed=0.6))[style]
    foot, deck, seat_t, aw, ah, bt, bh = c['foot'], c['deck'], c['seat_t'], c['arm_w'], c['arm_h'], c['back_t'], c['back_h']
    IW = W - 2 * aw; z_seat = deck + seat_t; xa = W / 2 - aw / 2; arms = {}
    # ---- arms
    for sd in (-1, 1):
        if style == 'velvet':
            prof = _rolled_arm_profile(foot, ah); prof = prof * (sd, 1)       # mirrored outline for the left arm
            M = _frame((sd * (W / 2 - aw), 0, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0))       # outline (x, z) -> piece; local z -> -y
            a = _prism(prof, -D / 2 + 0.0, D / 2, bevel=0.022, nb=3, nlen=10, M=M); _soften(a, 0.0025, 0.3, seed + 7 + sd)
            lp = np.arange(len(prof)) + (3 + 10 + 1) * len(prof)       # outline ring where the front panel starts (welt around the arm front)
            a2 = _join([a, _tube(a.v[lp] + (0, 0.002, 0), 0.0035, 5, closed=True, up=(0, 1, 0))])
        else:
            r = min(0.105 if style == 'boucle' else 0.05, aw * 0.42)
            sb = SoftBox((aw - 0.012, D - 0.024, ah - foot - 0.008), r, nf=(2, 12, 5), ne=4); sb.crown('+z', 0.008); sb.crown('+x', 0.006); sb.crown('-x', 0.006); sb.crown('-y', 0.008); sb.crown('+y', 0.006)
            sb.noise(0.003 + 0.004 * c['relaxed'], 0.3, seed + 7 + sd); a = sb.part(sides=('+z', '-y', '+y', '+x', '-x')).move(sd * xa, 0, foot + (ah - foot - 0.008) / 2); a2 = a
            if style == 'linen': a2 = _join([a, sb.piping('-y', c['pipe'], 5).move(sd * xa, 0, foot + (ah - foot - 0.008) / 2)])
        arms[sd] = a; cloth.append(a2)
    # ---- seat base (deck) and back frame
    y_front = -D / 2 + 0.018; y_bf = D / 2 - bt - 0.008                       # front of the seat cushions, front face of the back frame
    if style == 'velvet':
        sb = SoftBox((IW + 0.02, D - 0.03, deck - foot), (0.02, 0.03, 0.03), nf=(8, 4, 1), ne=3); sb.crown('-y', 0.004); cloth.append(sb.part().move(0, 0.005, foot + (deck - foot) / 2))
        cloth.append(sb.piping('-z', 0.0035, 4, span=(-4, sb.dim[0] + 4)).move(0, 0.005, foot + (deck - foot) / 2))
        # channel-tufted back: one upholstered slab whose front, top and back are pulled in along vertical seams
        nch = max(3, int(round(IW / 0.125))); zb0 = deck - 0.02; hb = bh - zb0; rx = 0.02; sb = SoftBox((IW + 0.006, bt, hb), (rx, 0.07, 0.07), nf=(nch * 6, 1, 6), ne=4)
        flat = IW + 0.006 - 2 * rx; u = (sb.p[:, 0] + flat / 2) / (flat / nch); inside = (u > 0) & (u < nch); ch = np.clip(np.floor(u), 0, nch - 1).astype(int)
        amp = (0.036 * (1 + 0.1 * rng.normal(size=nch)))[ch]; g = 1 - np.sqrt(np.clip(1 - (2 * (u - ch) - 1) ** 2, 0, 1)); notbot = 1 - np.clip(-sb.n[:, 2], 0, 1)
        sb.v -= sb.n * (amp * g * inside * notbot)[:, None]; sb.v += sb.n * (0.003 * _noise(sb.v, seed + 3, 0.25))[:, None]
        tz = sb.v[:, 2] / hb + 0.5; sb.v[:, 1] += c['lean'] * (tz - 1)                    # raked: the foot of the back comes forward
        back = sb.part(sides=('+z', '-y', '+y', '+x', '-x')).move(0, D / 2 - bt / 2 - 0.008, zb0 + hb / 2); extra.append(('back', [back], 62)); behind = [back]
        y_back_seat = y_bf - c['lean'] * (1 - (z_seat - zb0) / hb) + 0.03
    else:
        sb = SoftBox((IW + 0.03, D - bt + 0.02, deck - foot), (0.02, 0.045, 0.045), nf=(8, 4, 1), ne=3); sb.crown('-y', 0.006)
        cloth.append(sb.part(sides=('+z', '-y')).move(0, -bt / 2 + 0.014, foot + (deck - foot) / 2))
        sb = SoftBox((IW + 0.03, bt, bh - foot), min(0.075, bt * 0.45), nf=(10, 1, 5), ne=4); sb.crown('+y', 0.006); sb.crown('+z', 0.006); sb.noise(0.003, 0.3, seed + 5)
        cloth.append(sb.part(sides=('+z', '-y', '+y', '+x', '-x')).move(0, D / 2 - bt / 2 - 0.008, foot + (bh - foot) / 2)); y_back_seat = y_bf - 0.004; behind = []
    # ---- loose seat cushions
    gap = 0.004; cw = (IW - 0.004 - gap * (seats - 1)) / seats; cd = y_back_seat - y_front
    for i in range(seats):
        x = -IW / 2 + 0.002 + cw / 2 + i * (cw + gap)
        cloth.append(_seat_cushion(cw, cd, seat_t, seed + 11 * i, crown=0.02 + 0.008 * c['relaxed'], rplan=0.05 if style == 'velvet' else 0.06, redge=0.028 if style == 'velvet' else 0.036,
                                   pipe=c['pipe'], relaxed=c['relaxed']).move(x, y_front + cd / 2, deck + seat_t / 2))
    # ---- loose back cushions
    if c['cush_t'] > 0:
        ct, chh = c['cush_t'], c['cush_h']; zb = z_seat + 0.004
        for i in range(seats):
            x = -IW / 2 + 0.002 + cw / 2 + i * (cw + gap)
            bc = _back_cushion(cw - 0.004, ct, chh, seed + 100 + 13 * i, lean=c['lean'], pipe=c['pipe'], relaxed=c['relaxed']).move(x, y_bf - c['lean'] - ct * 0.52, zb + chh / 2)
            cloth.append(bc); behind.append(bc)
    # ---- what stands on the floor
    if style == 'boucle':
        prof = _spline([(0.022, 0.0), (0.034, 0.008), (0.04, 0.026), (0.034, 0.046), (0.024, 0.06)], 4); xs = [-(W / 2 - 0.1), W / 2 - 0.1] + ([0.0] if W > 1.9 else [])
        for x in xs:
            for y in (-D / 2 + 0.1, D / 2 - 0.1): wood.append(_lathe(prof, 16, M=_tr(x, y, 0)))
        wood_m = _wood('#c7a274')
    elif style == 'velvet':
        xs = [-(W / 2 - 0.07), W / 2 - 0.07] + ([0.0] if W > 1.9 else [])
        for x in xs:
            for y in (-D / 2 + 0.075, D / 2 - 0.075):
                sx = np.sign(x) * 0.1; sy = np.sign(y) * 0.1; M = _tr(x, y, 0) @ np.array([[1, 0, sx, 0], [0, 1, sy, 0], [0, 0, 1, 0], [0, 0, 0, 1.0]])       # splayed by shearing
                wood.append(_lathe([(0.0175, 0.05), (0.0195, 0.075), (0.026, foot - 0.02), (0.029, foot + 0.01)], 14, M=M, cap=(False, False)))
                brass.append(_lathe([(0.0, 0.0), (0.0125, 0.0), (0.0145, 0.002), (0.0182, 0.048), (0.019, 0.0505), (0.019, 0.053)], 14, M=M, cap=(False, True)))
        wood_m = _wood('#4a2c1a')
    else:       # slip-cover skirt down to the floor: wavy hem, inverted kick pleats at the corners and in the middle of the front
        base = _rrect(W + 0.004, D + 0.006, 0.05, 8); sb_ = _perim(base); per = sb_[-1]; closed = np.concatenate([base, base[:1]])
        pleats = [float(sb_[int(np.argmin(np.linalg.norm(base - np.array((cx * (W / 2 + 0.1), cy * (D / 2 + 0.1))), axis=1)))]) for cx in (-1, 1) for cy in (-1, 1)]
        pleats.append(float(sb_[int(np.argmin(np.linalg.norm(base - np.array((0.0, -D)), axis=1)))]))
        ss = set(np.round(np.arange(0, per, 0.035), 4).tolist())
        for sp in pleats: ss |= set(np.round((sp + np.linspace(-0.05, 0.05, 15)) % per, 4).tolist())
        ss = np.array(sorted(ss)); path = np.column_stack([np.interp(ss, sb_, closed[:, 0]), np.interp(ss, sb_, closed[:, 1])]); K = len(path)
        nrmp = _unit(path - _inset(path, 0.004)); zt = deck - 0.012
        dsp = np.min(np.abs((ss[:, None] - np.array(pleats)[None, :] + per / 2) % per - per / 2), axis=1); notch = np.exp(-(dsp / 0.011) ** 2); flank = np.exp(-((dsp - 0.022) / 0.012) ** 2)
        p3 = np.column_stack([path, np.zeros(K)]); wav = _noise(p3, seed + 31, 0.2) + 0.5 * _noise(p3, seed + 32, 0.07); rows = []; nrow = 6
        for tz in np.linspace(0, 1, nrow):
            off = -0.003 * (1 - tz) + 0.006 * tz + 0.005 * wav * tz ** 1.5 - 0.03 * notch * (0.35 + 0.65 * tz) + 0.006 * flank * tz
            rows.append(np.column_stack([path + nrmp * off[:, None], np.full(K, zt + (foot - zt) * tz)]))
        Pg = np.stack(rows, 0); idx, uv = _grid(Pg, np.broadcast_to(np.concatenate([ss, [per]])[None, :], (nrow, K + 1)), np.broadcast_to(Pg[:, :1, 2], (nrow, K + 1)), wrap=True, flip=True)
        up3 = np.column_stack([nrmp, np.zeros(K)]); cloth.append(Part(Pg.reshape(-1, 3), [(idx, uv)])); cloth.append(_tube(Pg[0] + up3 * 0.004, 0.004, 5, closed=True, up=up3))
        wood_m = None
    # ---- scatter cushions (leaning on the back, pressed into arms and into each other) and the throw
    objs = []
    if throw_color:
        cl, fr = _throw(arms[1], xa if style != 'velvet' else W / 2 - aw + 0.075, aw / 2, ah, z_seat + 0.005, 1, -D / 2 + 0.36, 0.44, seed + 41)
        tm = _throw_mat(throw_color); objs.append(_obj(name + '_throw', [cl], tm)); objs.append(_obj(name + '_fringe', [fr], _fabric('cotton', _mix(throw_color, '#f1eadb', 0.5))))
    if scatter:
        bvh = _bvh(behind + [arms[-1], arms[1]]); placed = []
        ends = [(-1, 0.25), (1, 0.25), (-1, 0.62), (1, 0.66), (0, 0.0), (-1, 1.0), (1, 1.0)]
        for k, colr in enumerate(scatter):
            sd, f = ends[k % len(ends)]; big = k < 2; sz = (rng.uniform(0.47, 0.5), rng.uniform(0.46, 0.49), 0.17) if big else ((0.52, 0.31, 0.13) if k % 3 == 2 else (0.42, 0.42, 0.145))
            x = sd * (IW / 2 - sz[0] * (0.52 + f)) + (rng.uniform(-0.1, 0.1) if sd == 0 else 0.0)
            if throw_color and sd > 0: x -= 0.03
            kindf = ('linen', 'velvet', 'cotton')[k % 3] if style != 'velvet' else ('cotton', 'linen', 'boucle')[k % 3]
            pl = _pillow(sz[0], sz[1], sz[2], seed + 200 + k, piping=0.0035 if k % 2 == 0 else 0.0, chop=0.012 if big else 0.0)
            _lean_pillow(bvh, pl, x, z_seat + (0.008 if big else 0.004), sz, tilt=rng.uniform(14, 22), yaw=-sd * rng.uniform(8, 20) + rng.uniform(-4, 4), roll=rng.uniform(-5, 5), press=0.025 if big else 0.012)
            objs.append(_obj(f'{name}_scatter{k}', [pl], _print_mat(colr, ('buti', 'jaal')[(k // 3) % 2]) if k % 3 == 1 else _fabric(kindf, colr))); placed.append(pl); bvh = _bvh(behind + [arms[-1], arms[1]] + placed)
    objs.append(_obj(name + '_upholstery', cloth, fab))
    for nm, parts, sharp in extra: objs.append(_obj(f'{name}_{nm}', parts, fab, sharp=sharp))
    if wood: objs.append(_obj(name + '_feet', wood, wood_m, sharp=40))
    if brass: objs.append(_obj(name + '_caps', brass, _brass(), sharp=40))
    adopt(root, *objs); root['dims'] = (W, D, float(round(max(q.v[:, 2].max() for q in cloth + [x for _, ps, _ in extra for x in ps]), 3))); return root

# ================================================================================================ more soft / wood building blocks
def _soft_slab(outline, z0, z1, redge=0.02, crown=0.012, bulge=0.004, nin=4, seed=0, pipe=0.0, bottom=True, lumps=0.002):
    """soft cushion / upholstered body with any convex outline (local xy): rounded top and bottom edges, crowned top, bulging side, optional welts"""
    poly = _ccw(outline); K = len(poly); cen = poly.mean(0); q = _QR(3); rings = []; zs = []
    for fi, fo in q: rings.append(_inset(poly, redge * fi)); zs.append(z0 + redge * fo)
    rings += [poly, _inset(poly, -bulge), poly]; zs += [z0 + redge, (z0 + z1) / 2, z1 - redge]
    for fi, fo in q[::-1]: rings.append(_inset(poly, redge * fi)); zs.append(z1 - redge * fo)
    rim = rings[-1]; nside = len(rings)
    for j in range(1, nin): f = 1 - j / nin; rings.append(cen + (rim - cen) * f); zs.append(z1 + crown * (1 - f ** 2.2))
    Pg = np.stack([np.column_stack([r, np.full(K, z)]) for r, z in zip(rings, zs)]); nr = len(rings); per = _perim(poly)
    prof = np.concatenate([[0], np.cumsum(np.hypot(np.diff(zs[:nside]), [np.linalg.norm(rings[i + 1][0] - rings[i][0]) for i in range(nside - 1)]))])
    i1, u1 = _grid(Pg[:nside], np.broadcast_to(per[None, :], (nside, K + 1)), np.broadcast_to(prof[:, None], (nside, K + 1)), wrap=True)
    xy = np.concatenate([Pg[nside - 1:, :, :2], Pg[nside - 1:, :1, :2]], 1); i2, u2 = _grid(Pg[nside - 1:], xy[..., 0], xy[..., 1], wrap=True, off=(nside - 1) * K)
    last = np.arange(K) + (nr - 1) * K; ctr = nr * K; tri = np.stack([last, np.roll(last, -1), np.full(K, ctr)], -1); lxy = Pg[nr - 1, :, :2]
    tuv = np.stack([lxy, np.roll(lxy, -1, 0), np.broadcast_to(cen, (K, 2))], 1)
    V = np.concatenate([Pg.reshape(-1, 3), [[cen[0], cen[1], z1 + crown]]]); groups = [(i1, u1), (i2, u2), (tri, tuv)]
    if bottom: groups.append((np.arange(K)[None, ::-1].copy(), rings[0][None, ::-1].copy()))
    part = Part(V, groups)
    if lumps > 0: _soften(part, lumps, 0.2, seed)
    if pipe > 0:
        out = _unit(poly - _inset(poly, 0.01)); up = np.column_stack([out * 0.7, np.full(K, 0.7)]); dn = np.column_stack([out * 0.7, np.full(K, -0.7)])
        part = _join([part, _tube(part.v[8 * K:9 * K] + up * pipe * 0.3, pipe, 5, closed=True, up=up), _tube(part.v[2 * K:3 * K] + dn * pipe * 0.3, pipe, 4, closed=True, up=dn)])
    return part
def _buttons(sb, pts, depth=0.016, sigma=0.04, lines=None, line_depth=0.005, radius=0.011):
    """button tufting on the top face of a SoftBox: dimples at pts [(x, y)], optional crease lines [((x0, y0), (x1, y1))]; returns the button Parts"""
    m = sb.mask('+z'); x, y = sb.p[m, 0], sb.p[m, 1]; dz = np.zeros(m.sum())
    for (x0, y0), (x1, y1) in (lines or []):
        d = np.array((x1 - x0, y1 - y0)); L = np.linalg.norm(d); d = d / L; t = np.clip((x - x0) * d[0] + (y - y0) * d[1], 0, L); dist = np.hypot(x - x0 - t * d[0], y - y0 - t * d[1])
        dz = np.maximum(dz, line_depth * np.exp(-(dist / 0.012) ** 2))
    for px, py in pts: dz = dz + depth * np.exp(-((x - px) ** 2 + (y - py) ** 2) / sigma ** 2)
    sb.v[m, 2] -= dz; out = []
    for px, py in pts:
        i = int(np.argmin((x - px) ** 2 + (y - py) ** 2)); z = sb.v[m][i, 2]
        out.append(_lathe([(0, -0.002), (radius * 0.9, -0.002), (radius, 0.0015), (radius * 0.75, 0.0045), (radius * 0.35, 0.0058), (0, 0.006)], 10, M=_tr(px, py, z + 0.001)))
    return out
def _turned(ctrl, z0=0.0, segs=16, per=5, M=None, cap=(True, True)):
    """turned (lathe) member from control points [(r, z), ...] smoothed by a spline"""
    pr = _spline(ctrl, per); pr[:, 0] = np.maximum(pr[:, 0], 0.002); pr[:, 1] += z0
    return _lathe(pr, segs, M=M, cap=cap)
def _shear_to(p0, p1):
    """matrix that maps the local z axis segment (0,0,0)-(0,0,L) onto p0-p1 keeping horizontal sections horizontal (splayed legs with flat feet)"""
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); d = p1 - p0; m = np.eye(4); m[:3, 2] = (d[0] / d[2], d[1] / d[2], 1.0); m[:3, 3] = p0; return m
def _curve_loft(pts, sizes, ex=(1, 0, 0), ey=(0, 1, 0), r=0.006, per=5, **kw):
    """loft through a smooth curve: pts control centres [(x,y,z)], sizes [(w, t)] per control point; all sections in the fixed plane (ex, ey)"""
    c = _spline(pts, per); sz = _spline(sizes, per)
    return _loft([(c[i], ex, ey, sz[i, 0], sz[i, 1], r) for i in range(len(c))], **kw)
def _centre_y(parts):
    """shift parts so that their footprint is centred on y = 0; returns (depth, shift)"""
    lo = min(p.v[:, 1].min() for p in parts); hi = max(p.v[:, 1].max() for p in parts); sh = -(lo + hi) / 2
    for p in parts: p.move(y=sh)
    return hi - lo, sh
SHARE_MESHES = True      # identical chairs / stools / benches built with the same arguments share their mesh data (cheap repeats around a table)
_CACHE = {}
def _reuse(name, key):
    """a new instance (root + objects) of an already-built identical piece, or None"""
    ent = _CACHE.get(key) if SHARE_MESHES else None
    if not ent: return None
    meshes = [bpy.data.meshes.get(mn) for _, mn in ent['meshes']]
    try: ok = all(me is not None and me.get('seat_key') == repr(key) for me in meshes)
    except Exception: ok = False
    if not ok: _CACHE.pop(key, None); return None
    root = new_root(name); objs = []
    for (suffix, _), me in zip(ent['meshes'], meshes):
        o = bpy.data.objects.new(f'{name}_{suffix}', me); bpy.context.scene.collection.objects.link(o); objs.append(o)
    adopt(root, *objs); root['dims'] = ent['dims']; return root
def _finish_piece(root, name, groups, dims=None, key=None):
    """groups: [(suffix, parts, material, sharp, weighted)] -> objects parented to root; sets root['dims'] from the real bounds unless given"""
    objs = []; lo = np.full(3, 1e9); hi = np.full(3, -1e9); rec = []
    for suffix, parts, material, sharp, weighted in groups:
        parts = [p for p in parts if p is not None]
        if not parts: continue
        for p in parts: lo = np.minimum(lo, p.v.min(0)); hi = np.maximum(hi, p.v.max(0))
        o = _obj(f'{name}_{suffix}', parts, material, sharp=sharp, weighted=weighted); objs.append(o)
        if key is not None: o.data['seat_key'] = repr(key); rec.append((suffix, o.data.name))
    adopt(root, *objs); root['dims'] = tuple(float(round(v, 4)) for v in (dims or (hi - lo)))
    if key is not None: _CACHE[key] = dict(meshes=rec, dims=tuple(root['dims']))
    return root
def _leather(color):
    name = f'seat_leather_{_hex(color)}'
    m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, color, 0.48); nt = m.node_tree; p = P(m); tc = nt.nodes.new('ShaderNodeTexCoord'); v = nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 520.0
    nt.links.new(tc.outputs['Object'], v.inputs['Vector']); _chain_bump(m, v.outputs['Distance'], 0.0004, 0.6); _mul_base(m, _obj_noise(m, 9.0, 3.0, 0.3, 0.85))
    nt.links.new(_obj_noise(m, 30.0, 3.0, 0.25, 0.36), p.inputs['Roughness']); p.inputs['Specular IOR Level'].default_value = 0.4; return m
def _upholstery_kind(color):
    """pick a believable cloth for a colour: light ivories read as boucle, saturated deep colours as velvet, the rest as linen"""
    r, g, b = col(color); lum = _lum(color); sat = (max(r, g, b) - min(r, g, b)) / max(max(r, g, b), 1e-6)
    return 'boucle' if lum > 0.62 and sat < 0.3 else ('velvet' if lum < 0.12 and sat > 0.4 else 'linen')

# ================================================================================================ armchairs
def _cane_panel(M, w, h, seed, pitch=0.014, **kw): return _cane(w, h, pitch=pitch, seed=seed, **kw).xf(M)
def _armchair_cane(name, wood, cushion_color, W):
    """Chandigarh / Jeanneret-style easy armchair: compass (inverted V) legs, flat arms, cane seat and back in teak frames, loose seat pad"""
    tl = 0.032; xs = W / 2 - 0.036; fw = 2 * xs - tl - 0.002; zt = 0.572; wd = []; cane = []; cloth = []
    for sd in (-1, 1):
        x = sd * xs
        wd.append(_loft([((x, -0.305, 0), (1, 0, 0), (0, 1, 0), tl, 0.042, 0.006), ((x, -0.012, zt), (1, 0, 0), (0, 1, 0), tl, 0.1, 0.006)], r_end=0.004))
        wd.append(_loft([((x, 0.355, 0), (1, 0, 0), (0, 1, 0), tl - 0.0012, 0.042, 0.006), ((x, 0.052, zt), (1, 0, 0), (0, 1, 0), tl - 0.0012, 0.1, 0.006)], r_end=0.004))
        arm = _fillet([(-0.035, -0.325), (0.035, -0.325), (0.031, 0.35), (-0.031, 0.35)], [0.03, 0.03, 0.008, 0.008], seg=5)
        wd.append(_prism(arm, zt, zt + 0.03, bevel=0.007, nb=2, grain=(0, 1), M=_tr(x + sd * 0.001)))
    # seat frame (sloping back) with woven cane
    s = _unit((0, 0.52, -0.075)); n = np.cross((1, 0, 0), s); Ms = _frame((0, -0.285, 0.375), (1, 0, 0), s, n); L = 0.525; rw, rt = 0.036, 0.05
    for yl in (rw / 2, L - rw / 2): wd.append(_bar((-fw / 2, yl, -rt / 2), (fw / 2, yl, -rt / 2), rw, rt, r=0.006).xf(Ms))
    for sd in (-1, 1): wd.append(_bar((sd * (fw / 2 - rw / 2), rw, -rt / 2), (sd * (fw / 2 - rw / 2), L - rw, -rt / 2), rw, rt, r=0.006, up=(0, 0, 1)).xf(Ms))
    cane.append(_cane_panel(Ms @ _tr(0, L / 2, -0.014), fw - 2 * rw, L - 2 * rw, _seed(name, 'seat')))
    # back frame (reclined 22 degrees) with woven cane
    b = np.array((0, math.sin(math.radians(22)), math.cos(math.radians(22)))); Mb = _frame((0, 0.25, 0.318), (1, 0, 0), b); Lb = 0.47; bt_ = 0.032
    for sd in (-1, 1): wd.append(_bar((sd * (fw / 2 - rw / 2), 0, 0), (sd * (fw / 2 - rw / 2), Lb, 0), rw, bt_, r=0.006, up=(0, 0, 1)).xf(Mb))
    for yl, hh in ((0.03, 0.04), (Lb - 0.027, 0.054)): wd.append(_bar((-fw / 2 + rw, yl, 0), (fw / 2 - rw, yl, 0), hh, bt_ - 0.002, r=0.006, r_end=0.001).xf(Mb))
    cane.append(_cane_panel(Mb @ _tr(0, (0.05 + Lb - 0.054) / 2, 0.004), fw - 2 * rw, Lb - 0.054 - 0.05, _seed(name, 'back')))
    if cushion_color:
        pw, pd, pt = fw - 0.03, L - 0.03, 0.07; sb = SoftBox((pw, pd, pt), (0.045, 0.045, 0.026), nf=(12, 10, 2), ne=3)
        sb.crown('+z', 0.014, 2.2); sb.crown('-y', 0.006); sb.crown('+x', 0.004); sb.crown('-x', 0.004); sb.noise(0.0025, 0.2, _seed(name, 'pad'))
        cloth += [p.xf(Ms @ _tr(0, L / 2 + 0.004, pt / 2 + 0.001)) for p in (sb.part(), sb.piping('+z', 0.0038, 5), sb.piping('-z', 0.0038, 4))]
    return wd, cane, cloth
def _armchair_planter(name, wood, cushion_color, W):
    """colonial plantation chair: long flat arms, raked cane back under an arched crest rail, turned front legs, cane seat"""
    xs = W / 2 - 0.05; wd = []; cane = []; cloth = []; zarm = 0.635; ta = 0.028
    stile = lambda z: 0.30 + (z - 0.33) * 0.405            # y of the back stile centre above the seat
    for sd in (-1, 1):
        x = sd * xs
        wd.append(_turned([(0.019, 0.0), (0.024, 0.02), (0.018, 0.05), (0.02, 0.2), (0.027, 0.3), (0.024, 0.33), (0.0275, 0.36), (0.024, 0.39), (0.027, 0.42), (0.021, 0.5), (0.024, zarm - ta - 0.03), (0.027, zarm - ta + 0.004)], M=_tr(x, -0.2, 0)))
        wd.append(_curve_loft([(x, 0.43, 0), (x, 0.36, 0.17), (x, 0.3, 0.33), (x, stile(0.62), 0.62), (x, stile(0.97), 0.97)], [(0.04, 0.044), (0.042, 0.05), (0.044, 0.058), (0.042, 0.046), (0.04, 0.038)], r=0.007, r_end=0.006))
        arm = _fillet([(-0.04, -0.52), (0.05, -0.52), (0.055, -0.3), (0.042, 0.1), (0.04, stile(zarm) + 0.01), (-0.04, stile(zarm) + 0.01)], [0.035, 0.04, 0.2, 0.3, 0.006, 0.006], seg=6) * (sd, 1)
        wd.append(_prism(arm, zarm - ta, zarm, bevel=0.008, nb=2, grain=(0, 1), M=_tr(x)))
        wd.append(_turned([(0.011, 0.0), (0.014, 0.05), (0.017, 0.24), (0.014, 0.44), (0.011, 0.5)], per=3, segs=12, M=_tr(x, -0.2, 0.16) @ _rot('X', -90) @ np.diag([1, 1, (0.39 + 0.2) / 0.5, 1])))
    wd.append(_turned([(0.011, 0.0), (0.016, 0.3 * xs), (0.018, xs), (0.016, 1.7 * xs), (0.011, 2 * xs)], per=3, segs=12, M=_tr(-xs, 0.1, 0.16) @ _rot('Y', 90)))
    # seat frame with cane
    fw = 2 * xs - 0.044; s = _unit((0, 0.52, -0.07)); n = np.cross((1, 0, 0), s); Ms = _frame((0, -0.235, 0.4), (1, 0, 0), s, n); L = 0.55; rw, rt = 0.04, 0.05
    wd.append(_bar((-xs - 0.01, rw / 2, -rt / 2), (xs + 0.01, rw / 2, -rt / 2), rw, rt, r=0.007).xf(Ms)); wd.append(_bar((-fw / 2, L - rw / 2, -rt / 2), (fw / 2, L - rw / 2, -rt / 2), rw, rt, r=0.007).xf(Ms))
    for sd in (-1, 1): wd.append(_bar((sd * (fw / 2 - rw / 2 + 0.004), rw, -rt / 2), (sd * (fw / 2 - rw / 2 + 0.004), L - rw, -rt / 2), rw, rt, r=0.007).xf(Ms))
    cane.append(_cane_panel(Ms @ _tr(0, L / 2, -0.014), fw - 2 * rw + 0.008, L - 2 * rw, _seed(name, 'seat')))
    # raked back: lower rail, arched crest, cane between the stiles
    b = _unit((0, 0.405, 1.0)); Mb = _frame((0, stile(0.4), 0.4), (1, 0, 0), b); Lb = (0.955 - 0.4) / b[2]; iw = 2 * xs - 0.042
    wd.append(_bar((-iw / 2, 0.035, 0), (iw / 2, 0.035, 0), 0.045, 0.028, r=0.006, r_end=0.001).xf(Mb))
    crest = [(-xs - 0.024, -0.05)] + [(xx, 0.035 + 0.04 * math.cos(xx / (xs + 0.03) * PI / 2) ** 0.9) for xx in np.linspace(-xs - 0.024, xs + 0.024, 15)] + [(xs + 0.024, -0.05)]
    wd.append(_prism(_fillet(crest, [0.012] + [0.02] + [0] * 13 + [0.02] + [0.012], seg=3), -0.016, 0.016, bevel=0.006, grain=(1, 0), M=Mb @ _tr(0, Lb)))
    cane.append(_cane_panel(Mb @ _tr(0, (0.055 + Lb - 0.048) / 2, 0.0), iw + 0.004, Lb - 0.048 - 0.055, _seed(name, 'back')))
    if cushion_color:
        pw, pd, pt = fw - 0.012, L - 0.05, 0.075; sb = SoftBox((pw, pd, pt), (0.045, 0.045, 0.028), nf=(12, 10, 2), ne=3)
        sb.crown('+z', 0.015, 2.2); sb.crown('-y', 0.006); sb.noise(0.0025, 0.2, _seed(name, 'pad'))
        cloth += [p.xf(Ms @ _tr(0, L / 2 - 0.01, pt / 2 + 0.001)) for p in (sb.part(), sb.piping('+z', 0.0038, 5), sb.piping('-z', 0.0038, 4))]
    return wd, cane, cloth
def _tub_shell(W, D, z0, h_arm, h_back, tw, seed):
    """padded horseshoe shell of a tub chair -> (Part, inner outline (k,2) from the left arm front round the back to the right arm front)"""
    ht = tw / 2; a = W / 2 - ht - 0.004; yc = 0.02; b = D / 2 - ht - yc - 0.004; yf = -D / 2 + tw + 0.012; pts = [(-a, y) for y in np.linspace(yf, yc, 6)[:-1]]
    pts += [(a * math.cos(g), yc + b * math.sin(g)) for g in np.linspace(PI, 0, 33)] + [(a, y) for y in np.linspace(yc, yf, 6)[1:]]
    c = np.array(pts); n = len(c); t = _unit(np.gradient(c, axis=0)); o = np.stack([-t[:, 1], t[:, 0]], -1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); q = 1 - np.abs(2 * s / s[-1] - 1)
    htop = h_arm + (h_back - h_arm) * np.sin(PI / 2 * _sstep(0.08, 1.0, q)) ** 1.5; lean = 0.012 + 0.05 * _sstep(0.2, 1.0, q)
    def sec(h2, ztop_c, ln):
        """section outline in (outward, z): inner face, roll over the top, outer face, underside"""
        zr = ztop_c; g = lambda z: ln * np.clip((z - z0) / (zr - z0), 0, 1) ** 1.6; rb = min(0.02, h2 * 0.6); out = []
        for z in np.linspace(z0 + rb, zr, 6)[:-1]: out.append((-h2 + g(z), z))
        for ang in np.linspace(PI, 0, 10): out.append((ln + h2 * math.cos(ang), zr + h2 * math.sin(ang)))
        for z in np.linspace(zr, z0 + rb, 6)[1:]: out.append((h2 + g(z), z))
        out += [(h2 - rb, z0), (-h2 + rb, z0)]; return np.array(out)
    rings = []; U = []
    def add(cc, oo, sec2, u): rings.append(np.column_stack([cc[0] + oo[0] * sec2[:, 0], cc[1] + oo[1] * sec2[:, 0], sec2[:, 1]])); U.append(u)
    nose = [math.radians(v) for v in (86, 70, 50, 26)]
    for ph in nose: add(c[0] - t[0] * ht * math.sin(ph), o[0], sec(ht * math.cos(ph), htop[0] - ht, lean[0]), -ht * ph)
    for i in range(n): add(c[i], o[i], sec(ht, htop[i] - ht, lean[i]), s[i])
    for ph in nose[::-1]: add(c[-1] + t[-1] * ht * math.sin(ph), o[-1], sec(ht * math.cos(ph), htop[-1] - ht, lean[-1]), s[-1] + ht * ph)
    Pg = np.stack(rings); nr, K = Pg.shape[:2]; per = _perim(sec(ht, h_arm - ht, 0.0)); idx, uv = _grid(Pg, np.broadcast_to(np.array(U)[:, None], (nr, K + 1)), np.broadcast_to(per[None, :], (nr, K + 1)), wrap=True, flip=True)
    groups = [(idx, uv), (np.arange(K)[None, :].copy(), np.zeros((1, K, 2))), ((np.arange(K) + (nr - 1) * K)[None, ::-1].copy(), np.zeros((1, K, 2)))]
    shell = _soften(Part(Pg.reshape(-1, 3), groups), 0.003, 0.25, seed)
    return shell, c - o * ht
def _armchair_tub(name, wood, cushion_color, W, kind=None):
    """small soft tub / club chair: padded horseshoe back-and-arms, loose D-shaped seat cushion, short turned legs"""
    D = 0.74; leg = 0.15; deck = 0.3; seat_t = 0.15; tw = 0.125; seed = _seed(name, 'tub'); wd = []; cloth = []
    shell, inner = _tub_shell(W, D, leg, 0.6, 0.77, tw, seed); cloth.append(shell)
    yfc = -D / 2 + 0.012; out = np.concatenate([[(inner[0, 0] + 0.004, yfc), (inner[-1, 0] - 0.004, yfc)], (inner + _unit(inner.mean(0) - inner) * 0.004)[::-1]])
    rad = np.zeros(len(out)); rad[:2] = 0.045; out = _fillet(out, rad, seg=5)
    cloth.append(_soft_slab(out, leg, deck + 0.012, redge=0.03, crown=0.0, bulge=0.004, nin=2, seed=seed + 1, bottom=True))
    cloth.append(_soft_slab(_inset(out, 0.003), deck, deck + seat_t, redge=0.034, crown=0.022, bulge=0.008, nin=6, seed=seed + 2, pipe=0.004, bottom=False, lumps=0.003))
    for x, y in ((-W / 2 + 0.085, -D / 2 + 0.1), (W / 2 - 0.085, -D / 2 + 0.1), (-W * 0.26, D / 2 - 0.1), (W * 0.26, D / 2 - 0.1)):
        M = _shear_to((x + np.sign(x) * 0.012, y + np.sign(y) * 0.012, 0), (x, y, leg + 0.012))
        wd.append(_turned([(0.013, 0.0), (0.015, 0.012), (0.0165, 0.05), (0.023, 0.1), (0.027, 0.125), (0.024, 0.14), (0.028, 0.152), (0.028, 0.162)], M=M, cap=(True, False)))
    return wd, [], cloth
def _armchair_outdoor(name, wood, cushion_color, W):
    """slatted teak garden armchair with a weatherproof seat pad"""
    xs = W / 2 - 0.034; lg = 0.048; wd = []; cloth = []; zs_f, zs_b = 0.39, 0.365; yf, yb = -0.27, 0.27
    back = lambda z: yb + 0.012 + max(z - 0.37, 0.0) * 0.19
    for sd in (-1, 1):
        x = sd * xs
        wd.append(_bar((x, yf, 0), (x, yf, 0.616), lg, lg, r=0.006))
        wd.append(_curve_loft([(x, yb + 0.035, 0), (x, yb + 0.01, 0.2), (x, back(0.37), 0.37), (x, back(0.62), 0.62), (x, back(0.9), 0.9)], [(lg, 0.044), (lg, 0.048), (lg, 0.054), (lg, 0.046), (lg, 0.04)], r=0.006))
        wd.append(_bar((x, yf + lg / 2, zs_f - 0.052), (x, yb - 0.01, zs_b - 0.052), 0.028, 0.068, r=0.005, r_end=0.001))                       # side seat rail
        wd.append(_bar((x, yf + lg / 2, 0.14), (x, yb + 0.005, 0.14), 0.024, 0.04, r=0.005, r_end=0.001))                                   # side stretcher
        arm = _fillet([(-0.034, yf - 0.06), (0.034, yf - 0.06), (0.03, back(0.63) + 0.004), (-0.03, back(0.63) + 0.004)], [0.03, 0.03, 0.004, 0.004], seg=5)
        wd.append(_prism(arm, 0.616, 0.642, bevel=0.007, grain=(0, 1), M=_tr(x + sd * 0.004)))
    iw = 2 * xs - lg
    wd.append(_bar((-iw / 2, yf, zs_f - 0.04), (iw / 2, yf, zs_f - 0.04), 0.03, 0.08, r=0.006, r_end=0.001))                                # front apron
    wd.append(_bar((-iw / 2, yb, zs_b - 0.045), (iw / 2, yb, zs_b - 0.045), 0.028, 0.06, r=0.005, r_end=0.001))                             # back apron
    nsl = 7; ys = np.linspace(yf + 0.045, yb - 0.055, nsl)
    for k, y in enumerate(ys):                                                                                                                # seat slats (side to side)
        z = zs_f + (zs_b - zs_f) * (y - yf) / (yb - yf) - 0.004 * math.sin(PI * k / (nsl - 1)); wd.append(_bar((-iw / 2 - 0.004, y, z - 0.009), (iw / 2 + 0.004, y, z - 0.009), 0.058, 0.018, r=0.005, r_end=0.002))
    bdir = _unit((0, 0.19, 1.0))
    for z, hgt in ((0.47, 0.05), (0.865, 0.07)): wd.append(_bar((-iw / 2, back(z), z), (iw / 2, back(z), z), 0.026, hgt, r=0.006, r_end=0.001, up=bdir))
    for x in np.linspace(-iw / 2 + 0.05, iw / 2 - 0.05, 7): wd.append(_bar((x, back(0.49), 0.49), (x, back(0.835), 0.835), 0.042, 0.014, r=0.004, r_end=0.001, up=(0, -1, 0.19)))
    if cushion_color:
        pw, pd, pt = iw - 0.006, yb - yf - 0.03, 0.07; sb = SoftBox((pw, pd, pt), (0.04, 0.04, 0.024), nf=(12, 10, 2), ne=3); sb.crown('+z', 0.012, 2.4); sb.crown('-y', 0.005); sb.noise(0.002, 0.2, _seed(name, 'pad'))
        s = _unit((0, yb - yf, zs_b - zs_f)); M = _frame((0, (yf + yb) / 2 + 0.012, (zs_f + zs_b) / 2 + pt / 2 + 0.002), (1, 0, 0), s)
        cloth += [p.xf(M) for p in (sb.part(), sb.piping('+z', 0.0038, 5), sb.piping('-z', 0.0038, 4))]
    return wd, [], cloth
def make_armchair(name, style='cane', wood='#8a5a33', cushion_color='#efe7d8', width=0.72):
    """Armchair. style 'cane' (Chandigarh/Jeanneret easy chair: compass legs, woven cane seat + back, loose pad), 'planter' (colonial plantation
    chair with long arms and a cane back), 'upholstered' (small tub chair on turned legs, cushion_color = upholstery) or 'outdoor' (slatted teak
    garden armchair with a canvas seat pad). cushion_color=None leaves the cane / slats bare."""
    W = float(width); key = ('armchair', style, _hex(wood), _hex(cushion_color) if cushion_color else None, round(W, 4)); root = _reuse(name, key)
    if root: return root
    if style not in ('cane', 'planter', 'upholstered', 'outdoor'): raise ValueError(f'unknown armchair style {style!r}')
    root = new_root(name); name0 = name; name = 'armchair'      # seeds do not depend on the instance name: identical arguments -> identical piece
    if style == 'cane': wd, cane, cloth = _armchair_cane(name, wood, cushion_color, W); fab = 'linen'
    elif style == 'planter': wd, cane, cloth = _armchair_planter(name, wood, cushion_color, W); fab = 'linen'
    elif style == 'upholstered': wd, cane, cloth = _armchair_tub(name, wood, cushion_color or '#efe7d8', W); fab = _upholstery_kind(cushion_color or '#efe7d8')
    else: wd, cane, cloth = _armchair_outdoor(name, wood, cushion_color, W); fab = 'canvas'
    _centre_y(wd + cane + cloth)
    return _finish_piece(root, name0, key=key, groups=[('wood', wd, _wood(wood), 40, True), ('cane', cane, _cane_mat(), None, False), ('cushion', cloth, _fabric(fab, cushion_color or '#efe7d8'), None, False)])

# ================================================================================================ dining chairs
def make_dining_chair(name, style='cane', wood='#8a5a33', seat_color='#efe7d8'):
    """Dining chair, seat 0.46 / overall 0.85 high. style 'cane' (teak frame, curved cane back panel, upholstered drop-in seat), 'carver' (the same
    with arms, for the two ends of the table) or 'desk' (light-oak desk chair: round tapered legs, curved solid back rest; pass wood='#c7a274')."""
    if style not in ('cane', 'carver', 'desk'): raise ValueError(f'unknown dining chair style {style!r}')
    key = ('dining', style, _hex(wood), _hex(seat_color or '#efe7d8')); root = _reuse(name, key)
    if root: return root
    carver = style == 'carver'; desk = style == 'desk'; root = new_root(name); wd = []; cane = []; cloth = []; seed = _seed('dining', style)
    xf = 0.27 if carver else 0.212; xb = 0.228 if carver else 0.185; yf, yb = -0.2, 0.19; zr = 0.412; lf = 0.036       # leg centres (front / back), rail top
    ytop = 0.288; top = 0.85; bdir = _unit((0, ytop - yb, top - 0.42)); stile = lambda z: yb + (z - 0.42) * (ytop - yb) / (top - 0.42)
    for sd in (-1, 1):
        if desk:
            wd.append(_turned([(0.0125, 0.0), (0.0165, 0.2), (0.0195, zr - 0.03), (0.02, zr)], M=_shear_to((sd * (xf + 0.022), yf - 0.022, 0), (sd * xf, yf, zr)), cap=(True, True)))
            wd.append(_curve_loft([(sd * (xb + 0.014), yb + 0.055, 0), (sd * (xb + 0.004), yb + 0.012, 0.25), (sd * xb, yb, 0.42), (sd * xb, stile(0.62), 0.62), (sd * xb, stile(0.74), 0.74)],
                                  [(0.026, 0.026), (0.032, 0.034), (0.034, 0.04), (0.03, 0.032), (0.026, 0.026)], r=0.012, cs=4))
        else:
            ztop = 0.645 if carver else zr
            wd.append(_loft([((sd * (xf - 0.004), yf + 0.004, 0), (1, 0, 0), (0, 1, 0), 0.026, 0.026, 0.005), ((sd * xf, yf, zr - 0.06), (1, 0, 0), (0, 1, 0), lf, lf, 0.006), ((sd * xf, yf, ztop), (1, 0, 0), (0, 1, 0), lf if not carver else 0.032, lf if not carver else 0.032, 0.006)]))
            wd.append(_curve_loft([(sd * xb, yb + 0.05, 0), (sd * xb, yb + 0.012, 0.22), (sd * xb, yb, 0.42), (sd * xb, stile(0.64), 0.64), (sd * xb, ytop, top)],
                                  [(0.028, 0.03), (0.03, 0.036), (0.032, 0.044), (0.03, 0.036), (0.028, 0.028)], r=0.006))
        # side seat rail (the frame narrows towards the back)
        wd.append(_bar((sd * (xf - 0.003), yf + lf / 2 - 0.004, zr - 0.03), (sd * (xb - 0.001), yb - 0.016, zr - 0.03), 0.022, 0.058, r=0.005, r_end=0.001))
    wd.append(_bar((-xf + lf / 2 - 0.004, yf - 0.002, zr - 0.03), (xf - lf / 2 + 0.004, yf - 0.002, zr - 0.03), 0.022, 0.058, r=0.005, r_end=0.001))
    wd.append(_bar((-xb + 0.012, yb, zr - 0.03), (xb - 0.012, yb, zr - 0.03), 0.022, 0.058, r=0.005, r_end=0.001))
    if not desk:      # H stretcher
        for sd in (-1, 1): wd.append(_bar((sd * (xf - 0.003), yf + 0.01, 0.16), (sd * xb, yb + 0.02, 0.16), 0.018, 0.026, r=0.005, r_end=0.001))
        wd.append(_bar((-(xf + xb) / 2 + 0.01, (yf + yb) / 2 + 0.015, 0.16), ((xf + xb) / 2 - 0.01, (yf + yb) / 2 + 0.015, 0.16), 0.018, 0.026, r=0.005, r_end=0.001))
    # upholstered seat: a soft pad that sits on the frame between the back posts
    pw = 2 * xf + lf - 0.01 - (0.085 if carver else 0.0); pd = (yb - 0.03) - (yf - lf / 2 - 0.004); pt = 0.055
    sb = SoftBox((pw, pd, pt), (0.032, 0.032, 0.022), nf=(12, 10, 2), ne=3); sb.crown('+z', 0.014, 2.3); sb.crown('-y', 0.005); sb.noise(0.002, 0.18, seed)
    taper = 1 - (1 - (2 * xb - 0.036) / pw) * (sb.v[:, 1] / pd + 0.5) if not carver else 1 - 0.09 * (sb.v[:, 1] / pd + 0.5)
    sb.v[:, 0] *= taper; Mp = _tr(0, (yf - lf / 2 - 0.004) + pd / 2, zr - 0.006 + pt / 2)
    cloth += [q.xf(Mp) for q in (sb.part(), sb.piping('+z', 0.003, 5), sb.piping('-z', 0.003, 4))]
    # back
    Mb = _frame((0, 0, 0), (1, 0, 0), bdir); fn = Mb[:3, 2]; org = lambda z: np.array((0, stile(z), z))
    def rail(z, hgt, thick, depth, halfw, extra=0.0):
        """curved horizontal back rail between the posts: bows backwards by `depth` in the middle"""
        st = []
        for x in np.linspace(-halfw - extra, halfw + extra, 11): st.append((org(z) + (x, 0, 0) - fn * depth * (1 - (x / halfw) ** 2), bdir, fn, hgt, thick, 0.006))
        return _loft(st, r_end=0.002)
    iw = xb - 0.014
    if desk:
        wd.append(rail(0.745, 0.13, 0.024, 0.05, xb + 0.03))
    else:
        z0, z1 = 0.575, top - 0.03; dep = 0.022
        wd.append(rail(z1, 0.058, 0.024, dep, iw, 0.004)); wd.append(rail(z0, 0.034, 0.022, dep, iw, 0.004))
        hwin = (z1 - 0.029 - (z0 + 0.017)) / bdir[2]; zc = (z1 - 0.029 + z0 + 0.017) / 2
        cane.append(_cane(2 * iw, hwin, pitch=0.013, seed=seed, bend=lambda x, y: -dep * (1 - (x / iw) ** 2)).xf(_frame(org(zc), (1, 0, 0), bdir)))
    if carver:
        for sd in (-1, 1):
            wd.append(_curve_loft([(sd * (xb + 0.014), stile(0.655) - 0.012, 0.655), (sd * (xf + xb) / 2, 0.0, 0.668), (sd * xf, yf + 0.02, 0.663), (sd * (xf - 0.002), yf - 0.04, 0.655)],
                                  [(0.036, 0.024), (0.05, 0.027), (0.058, 0.027), (0.05, 0.025)], ex=(1, 0, 0), ey=(0, 0, 1), r=0.009, r_end=0.011))
    d, _ = _centre_y(wd + cane + cloth)
    return _finish_piece(root, name, key=key, groups=[('wood', wd, _wood(wood), 40, True), ('cane', cane, _cane_mat(), None, False), ('seat', cloth, _fabric('linen', seat_color or '#efe7d8'), None, False)])

# ================================================================================================ benches
def _tuft_layout(w, d, pitch=0.2):
    """button positions (and the crease lines between diagonal neighbours) for a w x d top: one row when shallow, else two staggered rows"""
    n = max(2, int(round(w / pitch))); xs = (np.arange(n) + 0.5) / n * w - w / 2
    if d < 0.42: return [(x, 0.0) for x in xs], [((xs[i], 0.0), (xs[i + 1], 0.0)) for i in range(n - 1)]
    pts = [(x, -d * 0.2) for x in xs] + [(x, d * 0.2) for x in (xs[:-1] + xs[1:]) / 2]; lines = []
    for i in range(n - 1): lines += [((xs[i], -d * 0.2), ((xs[i] + xs[i + 1]) / 2, d * 0.2)), (((xs[i] + xs[i + 1]) / 2, d * 0.2), (xs[i + 1], -d * 0.2))]
    return pts, lines
def make_bench(name, width=1.76, depth=0.36, height=0.46, wood='#8a5a33', cushion_color=None, style='plank'):
    """Bench; `height` is the sit height (top of the pad when there is one). style 'plank': solid teak plank with softened edges on slab-end trestle legs
    (through-tenoned stretcher); cushion_color adds a long buttoned seat pad. style 'upholstered': fully upholstered, button-tufted end-of-bed bench on
    turned legs with brass cups (cushion_color = upholstery, default ivory)."""
    if style not in ('plank', 'upholstered'): raise ValueError(f'unknown bench style {style!r}')
    W, D, H = float(width), float(depth), float(height); key = ('bench', style, round(W, 4), round(D, 4), round(H, 4), _hex(wood), _hex(cushion_color) if cushion_color else None); root = _reuse(name, key)
    if root: return root
    root = new_root(name); wd = []; cloth = []; btn = []; brass = []; seed = _seed('bench', style, W, D)
    if style == 'plank':
        pad_t = 0.055 if cushion_color else 0.0; zt = H - pad_t * 0.92; tt = 0.045                               # top of the plank, plank thickness
        sec = _fillet([(-D / 2, 0.012), (-D / 2 + 0.014, 0.0), (D / 2 - 0.014, 0.0), (D / 2, 0.012), (D / 2, tt), (-D / 2, tt)], [0.006, 0.006, 0.006, 0.006, 0.01, 0.01], seg=3)
        wd.append(_prism(sec, -W / 2, W / 2, bevel=0.006, M=_frame((0, 0, zt - tt), (0, 1, 0), (0, 0, 1), (1, 0, 0))))
        lw = D - 0.05; lt = 0.042; xl = W / 2 - max(0.13, W * 0.1); zl = zt - tt + 0.002
        leg = [(-lw / 2 - 0.012, 0.0), (-lw * 0.2, 0.0), (-lw * 0.12, 0.085), (lw * 0.12, 0.085), (lw * 0.2, 0.0), (lw / 2 + 0.012, 0.0), (lw / 2, zl), (-lw / 2, zl)]
        for sd in (-1, 1):
            wd.append(_prism(_fillet(leg, [0.008, 0.008, 0.04, 0.04, 0.008, 0.008, 0.004, 0.004], seg=4), -lt / 2, lt / 2, bevel=0.006, grain=(0, 1), M=_frame((sd * xl, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))))
        wd.append(_bar((-xl - lt / 2 - 0.014, 0, 0.2), (xl + lt / 2 + 0.014, 0, 0.2), 0.026, 0.062, r=0.005, r_end=0.004))
        if cushion_color:
            pw, pd = W - 0.03, D - 0.016; sb = SoftBox((pw, pd, pad_t), (0.03, 0.03, 0.02), nf=(max(8, int(pw / 0.017)), max(6, int(pd / 0.017)), 1), ne=3)
            sb.crown('+z', 0.006, 4.0); sb.crown('-y', 0.004); sb.crown('+y', 0.004); pts, lines = _tuft_layout(pw, pd, 0.21)
            btn = [b.move(0, 0, zt + pad_t / 2) for b in _buttons(sb, pts, depth=0.017, sigma=0.042, lines=None)]; sb.noise(0.0015, 0.15, seed)
            cloth += [q.move(0, 0, zt + pad_t / 2) for q in (sb.part(), sb.piping('+z', 0.0035, 5), sb.piping('-z', 0.0035, 4))]
        fab = _fabric('linen', cushion_color) if cushion_color else None
    else:
        colr = cushion_color or '#efe7d8'; leg_h = min(0.2, H * 0.45); body = H - leg_h - 0.006; kind = _upholstery_kind(colr)
        sb = SoftBox((W, D, body), (0.04, 0.04, 0.035), nf=(max(8, int(W / 0.019)), max(6, int(D / 0.019)), 2), ne=3)
        sb.crown('+z', 0.012, 3.0); sb.crown('-y', 0.006); sb.crown('+y', 0.006); sb.crown('+x', 0.005); sb.crown('-x', 0.005); pts, lines = _tuft_layout(W - 0.1, D - 0.04, 0.19)
        btn = [b.move(0, 0, leg_h + body / 2) for b in _buttons(sb, pts, depth=0.02, sigma=0.036, lines=lines, line_depth=0.0055)]; sb.noise(0.002, 0.2, seed)
        cloth += [q.move(0, 0, leg_h + body / 2) for q in (sb.part(), sb.piping('+z', 0.0038, 5), sb.piping('-z', 0.0038, 5))]
        xs = [-(W / 2 - 0.085), W / 2 - 0.085] + ([0.0] if W > 1.25 else [])
        for x in xs:
            for y in (-(D / 2 - 0.075), D / 2 - 0.075):
                M = _tr(x, y, 0)
                wd.append(_turned([(0.0135, 0.03), (0.014, 0.05), (0.02, 0.085), (0.025, leg_h - 0.07), (0.019, leg_h - 0.05), (0.027, leg_h - 0.03), (0.022, leg_h - 0.012), (0.03, leg_h), (0.03, leg_h + 0.012)], M=M, cap=(False, False)))
                brass.append(_lathe([(0.0, 0.0), (0.0115, 0.0), (0.0135, 0.002), (0.0152, 0.03), (0.0162, 0.032), (0.0162, 0.035)], 14, M=M, cap=(False, True)))
        fab = _fabric(kind, colr)
    return _finish_piece(root, name, key=key, groups=[('wood', wd, _wood(wood), 40, True), ('pad', cloth, fab, None, False), ('buttons', btn, fab, None, False), ('brass', brass, _brass(), 40, False)])

# ================================================================================================ counter stool
def make_stool(name, height=0.68, wood='#8a5a33', seat_color='#c17a58'):
    """Kitchen counter stool (`height` = seat height): four splayed turned legs, a brass ring footrest and a round seat - padded leather in seat_color,
    or woven cane in a teak ring when seat_color is None or 'cane'."""
    H = float(height); caned = seat_color in (None, 'cane'); key = ('stool', round(H, 4), _hex(wood), None if caned else _hex(seat_color)); root = _reuse(name, key)
    if root: return root
    root = new_root(name); wd = []; cane = []; cloth = []; brass = []; R = 0.168; name0 = name; name = 'stool'
    zs = H - (0.004 if caned else 0.062); ts = 0.03; r_top, r_foot = 0.1, 0.1 + 0.135 * H; ring_z = max(0.2, H - 0.45)
    for k in range(4):
        a = PI / 4 + k * PI / 2; ca, sa = math.cos(a), math.sin(a); M = _shear_to((r_foot * ca, r_foot * sa, 0), (r_top * ca, r_top * sa, zs - ts + 0.004)); L = zs - ts + 0.004
        wd.append(_turned([(0.012, 0.0), (0.0135, 0.02), (0.0155, ring_z - 0.05), (0.0185, ring_z - 0.018), (0.0165, ring_z), (0.0185, ring_z + 0.018), (0.0165, ring_z + 0.06), (0.021, L * 0.72), (0.0195, L - 0.03), (0.018, L)], M=M, segs=14))
    rr = r_foot + (r_top - r_foot) * ring_z / (zs - ts) + 0.0235; ang = np.linspace(0, 2 * PI, 49)[:-1]
    brass.append(_tube(np.column_stack([rr * np.cos(ang), rr * np.sin(ang), np.full(48, ring_z)]), 0.0075, 8, closed=True))
    circ = lambda r, n=40: np.column_stack([r * np.cos(np.linspace(0, 2 * PI, n + 1)[:-1]), r * np.sin(np.linspace(0, 2 * PI, n + 1)[:-1])])
    if caned:
        ri = R - 0.034; prof = [(ri, zs - ts + 0.006), (ri + 0.004, zs - ts), (R - 0.006, zs - ts), (R, zs - ts + 0.007), (R, zs - 0.008), (R - 0.007, zs), (ri + 0.006, zs), (ri, zs - 0.006), (ri, zs - ts + 0.006)]
        wd.append(_lathe(prof, 40, cap=(False, False))); cane.append(_cane(2 * ri, 2 * ri, pitch=0.013, clip='ellipse', seed=_seed(name), margin=0.005).move(0, 0, zs - 0.012))
        for k in range(2): wd.append(_bar((-(ri + 0.01) * math.cos(k * PI / 2 + PI / 4), -(ri + 0.01) * math.sin(k * PI / 2 + PI / 4), zs - ts - 0.008), ((ri + 0.01) * math.cos(k * PI / 2 + PI / 4), (ri + 0.01) * math.sin(k * PI / 2 + PI / 4), zs - ts - 0.008), 0.03, 0.02 - 0.001 * k, r=0.005))
    else:
        wd.append(_lathe([(0.0, zs - ts), (R - 0.012, zs - ts), (R - 0.004, zs - ts + 0.006), (R - 0.004, zs - 0.004), (R - 0.008, zs), (0.0, zs)], 40))
        cloth.append(_soft_slab(circ(R + 0.003), zs - 0.004, H - 0.02, redge=0.026, crown=0.02, bulge=0.006, nin=6, seed=_seed(name), pipe=0.003, bottom=False, lumps=0.0015))
    seat_m = None if caned else _leather(seat_color)
    return _finish_piece(root, name0, key=key, groups=[('wood', wd, _wood(wood), 40, True), ('cane', cane, _cane_mat(), None, False), ('seat', cloth, seat_m, None, False), ('ring', brass, _brass(), None, False)])

# ================================================================================================ demo
def _demo_row(items, y=0.0, gap=0.3):
    """line pieces up along x (centred on x = 0) at depth y"""
    total = sum(r['dims'][0] for r in items) + gap * (len(items) - 1); x = -total / 2
    for r in items: r.location = (x + r['dims'][0] / 2, y, 0); x += r['dims'][0] + gap
    return items
def demo(groups=None):
    """build the variants and write the thumbnails S/assets/thumbs/proc_seating*.jpg (one per group + an overview); returns the paths"""
    sets = {
        'sofa_boucle': lambda: [make_sofa('demo_sofa_boucle', 2.3, 0.95, 'boucle', '#efe7d8', 3, ['#c17a58', '#8f9c7c', '#cb9a3f'], '#2b3f63')],
        'sofa_velvet': lambda: [make_sofa('demo_sofa_velvet', 2.54, 0.96, 'velvet', '#1f5257', 3, ['#cb9a3f', '#f1eadb', '#c17a58'])],
        'sofa_linen': lambda: [make_sofa('demo_sofa_linen', 2.1, 0.95, 'linen', '#e4dccb', 3, ['#2b3f63', '#7a2e3a'], '#c17a58')],
        'armchairs_cane': lambda: [make_armchair('demo_arm_cane', 'cane', '#8a5a33', '#efe7d8'), make_armchair('demo_arm_planter', 'planter', '#4a2c1a', '#c17a58')],
        'armchairs_soft': lambda: [make_armchair('demo_arm_tub', 'upholstered', '#8a5a33', '#dcb5a3'), make_armchair('demo_arm_outdoor', 'outdoor', '#8a5a33', '#8f9c7c')],
        'dining': lambda: [make_dining_chair('demo_chair', 'cane', '#4a2c1a', '#c17a58'), make_dining_chair('demo_carver', 'carver', '#4a2c1a', '#8f9c7c'), make_dining_chair('demo_desk', 'desk', '#c7a274', '#2b3f63')],
        'stools': lambda: [make_stool('demo_stool', 0.68, '#8a5a33', '#c17a58'), make_stool('demo_stool_cane', 0.68, '#4a2c1a', None)],
        'bench_plank': lambda: [make_bench('demo_bench', 1.76, 0.36, 0.46, '#8a5a33', '#8f9c7c')],
        'bench_upholstered': lambda: [make_bench('demo_bench_up', 1.52, 0.42, 0.46, '#4a2c1a', '#2b3f63', 'upholstered')],
    }
    outs = []
    for g in (groups or list(sets)):
        if g == 'all': continue
        reset_scene(); outs.append(thumb(_demo_row(sets[g]()), 'proc_seating_' + g))
    if not groups or 'all' in groups:      # overview: everything in three rows
        reset_scene(); rows = [['sofa_boucle', 'sofa_velvet'], ['armchairs_cane', 'armchairs_soft', 'sofa_linen'], ['dining', 'stools', 'bench_plank', 'bench_upholstered']]; roots = []
        for k, row in enumerate(rows): roots += _demo_row([r for g in row for r in sets[g]()], y=2.2 - 1.9 * k)
        outs.append(thumb(roots, 'proc_seating', views=('persp', 'top')))
    return outs
if __name__ == '__main__':
    demo(sys.argv[1:] or None)
