"""Soft goods built procedurally: rugs, poufs, cushions, bolsters and curtains (see common.py for the module CONTRACT).

    make_rug(name, width, length, pattern='dhurrie', colors=None)      flat-woven / knotted rug with fringe on its two short ends
    make_pouf(name, radius=0.22, height=0.38, color='#c17a58', style='round')
    make_cushion(name, width=0.45, height=0.45, color='#cb9a3f', pattern=None)
    make_bolster(name, length=0.6, radius=0.09, color='#7a2e3a')
    make_curtain(name, width, height=2.55, color='#f4eee2', sheer=True, side='both', gather=0.3)
    surface(slot)                                                     texture-set id for a slot of assets/manifest_surfaces.json (or None)

Everything is metres, Z up, built into the current scene under a root Empty (root['dims'] = (w, d, h)).
Pattern images and weave height maps are generated with numpy/PIL into S/assets/gen/soft/ (cached by content hash) and UV-mapped.
Cloth materials use a scanned Poly Haven weave when the manifest provides the slot (fabric_cotton, fabric_linen, fabric_velvet,
fabric_boucle, rug_weave, metal_brass) and fall back to generated weave bump maps otherwise, so the module never depends on downloads.
"""
import bpy, bmesh, math, os, sys, json, hashlib
import numpy as np
from mathutils import Vector, Matrix

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)
from common import col, mat, pbr, add_bump, box, cyl, smooth, finish, new_root, adopt, thumb, reset_scene, obj_from_bm, P, S, ASSETS

GEN = os.path.join(ASSETS, 'gen', 'soft')
_GEN_VERSION = 1                      # bump to invalidate the cached generated images
PALETTE = dict(teal='#1f5257', teal2='#2a6a6c', indigo='#2b3f63', clay='#c17a58', ochre='#cb9a3f', sage='#8f9c7c', blush='#dcb5a3',
               ivory='#f1eadb', maroon='#7a2e3a', brass='#b8893a', linen='#f4eee2')

# ================================================================================================ small numeric / image helpers
def _rgb(c):
    """'#rrggbb' (sRGB) or linear (r,g,b) -> sRGB float32 array (3,)"""
    if isinstance(c, str):
        h = c.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
    a = np.clip(np.array(c[:3], np.float32), 0, 1)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055).astype(np.float32)
def _key(c): return ''.join('%02x' % int(round(float(v) * 255)) for v in _rgb(c))
def _luma(c): r, g, b = _rgb(c); return float(0.2126 * r + 0.7152 * g + 0.0722 * b)
def _mixc(a, b, t): return _rgb(a) * (1 - t) + _rgb(b) * t
def _hex(a): return '#' + ''.join('%02x' % int(round(float(np.clip(v, 0, 1)) * 255)) for v in a)
def _seed(*parts): return int(hashlib.md5(repr(parts).encode()).hexdigest()[:8], 16)
def _sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def _vnoise(shape, cells, rng, octaves=1, persist=0.5):
    """smooth value noise in about [-1, 1]; cells = lattice cells (rows, cols) of the first octave"""
    from PIL import Image
    H, W = int(shape[0]), int(shape[1]); out = np.zeros((H, W), np.float32); amp, tot = 1.0, 0.0
    for o in range(octaves):
        cy = max(1, int(round(cells[0] * 2 ** o))); cx = max(1, int(round(cells[1] * 2 ** o)))
        g = rng.random((cy + 3, cx + 3)).astype(np.float32)
        out += amp * np.asarray(Image.fromarray(g, mode='F').resize((W, H), Image.BICUBIC), np.float32); tot += amp; amp *= persist
    return (out / tot - 0.5) * 2.0
def _noise1(n, cells, rng, octaves=2): return _vnoise((1, n), (1, cells), rng, octaves)[0]
def _abrash(n, rng, mean_len, amp):
    """dye-lot banding of hand-dyed yarn: piecewise-constant levels with soft steps plus a slow drift -> (n,) offsets"""
    out = np.zeros(n, np.float32); i = 0
    while i < n:
        ln = max(2, int(rng.exponential(mean_len) + mean_len * 0.3)); out[i:i + ln] = rng.normal(0, 1); i += ln
    k = max(1, int(mean_len * 0.05)); out = np.convolve(np.pad(out, k, mode='edge'), np.ones(2 * k + 1, np.float32) / (2 * k + 1), mode='valid')
    return amp * (0.7 * out + 0.6 * _noise1(n, max(1.0, n / mean_len / 2), rng))
def _fft_noise(N, k0, bw, rng):
    """tileable band-passed noise (N x N), feature frequency k0 cycles per tile"""
    f = np.fft.fft2(rng.standard_normal((N, N))); fy = np.fft.fftfreq(N)[:, None] * N; fx = np.fft.fftfreq(N)[None, :] * N
    out = np.real(np.fft.ifft2(f * np.exp(-((np.hypot(fx, fy) - k0) / bw) ** 2))); return (out / (np.abs(out).max() + 1e-9)).astype(np.float32)
def _save_rgb(a, path, blur=0.0):
    from PIL import Image, ImageFilter
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGB')
    if blur > 0: im = im.filter(ImageFilter.GaussianBlur(blur))
    os.makedirs(os.path.dirname(path), exist_ok=True); im.save(path + '.tmp.png', compress_level=3); os.replace(path + '.tmp.png', path)
def _save_gray(a, path):
    from PIL import Image
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), 'L').save(path + '.tmp.png', compress_level=3); os.replace(path + '.tmp.png', path)
def _img(path, colorspace='sRGB'):
    im = bpy.data.images.load(path, check_existing=True); im.colorspace_settings.name = colorspace; return im
def _regen(path): return bool(os.environ.get('SOFT_REGEN')) or not os.path.exists(path)
def _new_mat(name):
    """new node material (Blender 5 creates the Principled tree itself; older versions need use_nodes, which is deprecated in 5.x)"""
    m = bpy.data.materials.new(name)
    if m.node_tree is None or not len(m.node_tree.nodes): m.use_nodes = True
    return m

# ================================================================================================ surface manifest (scanned texture sets)
_MAN = {'mtime': -1, 'slots': {}}
_PH_DIMS = {}
def _manifest():
    path = os.path.join(ASSETS, 'manifest_surfaces.json')
    try: mt = os.path.getmtime(path)
    except OSError:
        _MAN.update(mtime=-1, slots={}); return _MAN['slots']
    if mt != _MAN['mtime']:
        slots = {}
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
    """Poly Haven texture-set id chosen for a surface slot ('fabric_linen', 'rug_weave', 'metal_brass', ...) in S/assets/manifest_surfaces.json,
    or None when the manifest, the slot or the downloaded texture set (S/assets/tex/<id>/maps.json) is missing -> callers fall back to procedural."""
    e = _manifest().get(slot)
    return e['id'] if e and _texset(e['id']) else None
def _tex_tile(slot, tex_id, default=0.3):
    """metres covered by one repeat of a scanned set: manifest value, else the catalogue's real-world size"""
    e = _manifest().get(slot) or {}
    for k in ('tile', 'tile_m', 'size_m', 'size'):
        if isinstance(e.get(k), (int, float)) and e[k] > 0: return float(e[k])
    if not _PH_DIMS:
        try: _PH_DIMS.update({k: v.get('dimensions') for k, v in json.load(open(os.path.join(ASSETS, 'ph_textures.json'))).items()})
        except Exception: _PH_DIMS['_'] = None
    d = _PH_DIMS.get(tex_id)
    return float(d[0]) / 1000.0 if d and d[0] else default
_MEANLUM = {}
def _mean_lum(path):
    """mean linear luminance of an image file (used to normalise a scanned diffuse so that any tint can be multiplied over it)"""
    if path not in _MEANLUM:
        try:
            from PIL import Image
            a = np.asarray(Image.open(path).convert('RGB').resize((48, 48)), np.float32) / 255
            a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4); _MEANLUM[path] = float((a @ np.array([0.2126, 0.7152, 0.0722], np.float32)).mean())
        except Exception: _MEANLUM[path] = 0.5
    return max(_MEANLUM[path], 0.02)

# ================================================================================================ generated weave height maps (tileable)
def _weave_image(kind):
    """tileable 512 px grey height map: 'plain' (cotton/linen, 32 threads), 'rib' (weft-faced rug weave), 'pile' (velvet/knotted pile),
    'boucle' (nubby loops), 'slub' (linen thread-density streaks for sheers)"""
    path = os.path.join(GEN, f'weave_{kind}_v{_GEN_VERSION}.png')
    if not _regen(path): return path
    rng = np.random.default_rng(_seed('weave', kind)); N = 512; y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    if kind == 'plain':
        n = 32; p = N / n; i = np.floor(x / p).astype(int); j = np.floor(y / p).astype(int)
        tw = (1 + 0.22 * rng.standard_normal(n)).clip(0.6, 1.5); tf = (1 + 0.22 * rng.standard_normal(n)).clip(0.6, 1.5)
        pw = np.sin(np.pi * (x / p % 1)) ** 0.6 * tw[i]; pf = np.sin(np.pi * (y / p % 1)) ** 0.6 * tf[j]
        hw = 0.5 + 0.5 * np.where(i % 2 == 0, 1, -1) * np.sin(np.pi * y / p); hf = 0.5 - 0.5 * np.where(j % 2 == 0, 1, -1) * np.sin(np.pi * x / p)
        h = np.maximum(pw * (0.3 + 0.7 * hw), pf * (0.3 + 0.7 * hf)) + 0.10 * _fft_noise(N, 90, 40, rng)
    elif kind == 'rib':
        nx, ny = 16, 32; px, py = N / nx, N / ny; j = np.floor(y / py).astype(int)
        tf = (1 + 0.18 * rng.standard_normal(ny)).clip(0.7, 1.4)
        h = np.sin(np.pi * (y / py % 1)) ** 0.7 * tf[j] * (0.62 + 0.38 * np.where(j % 2 == 0, 1, -1) * np.sin(np.pi * x / px)) + 0.12 * _fft_noise(N, 70, 40, rng)
    elif kind == 'pile':
        h = 0.5 + 0.30 * _fft_noise(N, 110, 60, rng) + 0.22 * _fft_noise(N, 28, 16, rng) + 0.12 * _fft_noise(N, 6, 4, rng)
    elif kind == 'boucle':
        h = np.abs(_fft_noise(N, 26, 9, rng)) * 1.3 + 0.35 * np.abs(_fft_noise(N, 60, 20, rng)) + 0.1 * _fft_noise(N, 5, 3, rng)
    elif kind == 'slub':        # long thin thread-density streaks along both thread directions + fine grain
        fy = np.fft.fftfreq(N)[:, None] * N; fx = np.fft.fftfreq(N)[None, :] * N
        def streaks(along_x):
            f = np.fft.fft2(rng.standard_normal((N, N))); k_long, k_thin = (fx, fy) if along_x else (fy, fx)
            o = np.real(np.fft.ifft2(f * np.exp(-(k_long / 5.0) ** 2) * np.exp(-((np.abs(k_thin) - 70) / 45.0) ** 2))); return o / np.abs(o).max()
        h = 0.5 + 0.55 * np.clip(streaks(True), -0.2, 1) + 0.45 * np.clip(streaks(False), -0.2, 1) + 0.12 * _fft_noise(N, 120, 50, rng)
    else: raise ValueError(kind)
    h = h - h.min(); _save_gray(h / (h.max() + 1e-9), path); return path

# ================================================================================================ cloth materials
FABRICS = {  # slot = manifest slot of a scanned set; weave/tile/dist = generated fallback (tile in metres per repeat, dist = bump depth)
    'cotton': dict(slot='fabric_cotton', weave='plain', tile=0.036, dist=0.0007, rough=0.93, sheen=0.35, sheen_rough=0.5, spec=0.25),
    'linen': dict(slot='fabric_linen', weave='plain', tile=0.052, dist=0.0010, rough=0.90, sheen=0.25, sheen_rough=0.5, spec=0.25),
    'velvet': dict(slot='fabric_velvet', weave='pile', tile=0.07, dist=0.0005, rough=1.0, sheen=1.0, sheen_rough=0.3, spec=0.04, sheen_tint=0.6, value=0.8),
    'boucle': dict(slot='fabric_boucle', weave='boucle', tile=0.11, dist=0.0028, rough=0.96, sheen=0.3, sheen_rough=0.6, spec=0.2),
    'rug': dict(slot='rug_weave', weave='rib', tile=0.064, dist=0.0013, rough=0.95, sheen=0.22, sheen_rough=0.6, spec=0.2),
    'pile': dict(slot='rug_pile', weave='pile', tile=0.09, dist=0.0016, rough=0.96, sheen=0.4, sheen_rough=0.55, spec=0.15),
}
def _cloth_mat(name, color='#ffffff', fabric='cotton', image=None, img_tile=None, uv_size=(1.0, 1.0), height=None, height_dist=0.0012,
               vcol=None, mottle=0.05, bump_mul=1.0, sheen=None):
    """get-or-create a cloth Principled material.
    color: plain tint (ignored when image is given). image: sRGB pattern file, mapped over UV 0..1 (img_tile None) or repeated every img_tile=(u_m, v_m).
    uv_size: metres spanned by one UV unit (objects whose UVs are in metres pass (1, 1)); height: optional pattern relief map (same mapping as image)."""
    m = bpy.data.materials.get(name)
    if m: return m
    f = FABRICS[fabric]; m = _new_mat(name); nt = m.node_tree; p = P(m); N = nt.nodes.new; L = nt.links.new
    tc = N('ShaderNodeTexCoord')
    def mapping(tu, tv=None):
        mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (uv_size[0] / tu, uv_size[1] / (tv or tu), 1.0); L(tc.outputs['UV'], mp.inputs['Vector']); return mp.outputs['Vector']
    def tex(path, cs, vec=None, ext='REPEAT'):
        t = N('ShaderNodeTexImage'); t.image = _img(path, cs); t.extension = ext
        if vec is not None: L(vec, t.inputs['Vector'])
        return t
    def mul(a, b, fac=1.0):
        mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = fac; L(a, mx.inputs[6])
        if isinstance(b, (tuple, list)): mx.inputs[7].default_value = (*b[:3], 1)
        else: L(b, mx.inputs[7])
        return mx.outputs[2]
    def madd(sock, k, c, clamp=True):
        ma = N('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; ma.inputs[1].default_value = k; ma.inputs[2].default_value = c; ma.use_clamp = clamp; L(sock, ma.inputs[0]); return ma.outputs[0]
    pvec = mapping(*img_tile) if img_tile else None
    if image: base = tex(image, 'sRGB', pvec, 'REPEAT' if img_tile else 'EXTEND').outputs['Color']
    else:
        r = N('ShaderNodeRGB'); r.outputs[0].default_value = (*(np.array(col(color)) * f.get('value', 1.0)), 1); base = r.outputs[0]
    normal = None; rough = None; tid = surface(f['slot']); maps = _texset(tid) if tid else {}
    if maps.get('nor_gl'):          # scanned weave: structure of the diffuse (normalised to mean 1) x our colour, scanned normal + roughness
        vec = mapping(_tex_tile(f['slot'], tid))
        if maps.get('Diffuse'):
            bw = N('ShaderNodeRGBToBW'); L(tex(maps['Diffuse'], 'sRGB', vec).outputs['Color'], bw.inputs['Color'])
            dv = N('ShaderNodeMath'); dv.operation = 'DIVIDE'; dv.inputs[1].default_value = _mean_lum(maps['Diffuse']); L(bw.outputs[0], dv.inputs[0])
            ma = N('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; ma.inputs[1].default_value = 0.75; ma.inputs[2].default_value = 0.25; L(dv.outputs[0], ma.inputs[0])
            cl = N('ShaderNodeClamp'); cl.inputs['Min'].default_value = 0.45; cl.inputs['Max'].default_value = 1.5; L(ma.outputs[0], cl.inputs['Value']); base = mul(base, cl.outputs[0])
        nm = N('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.0 * bump_mul; L(tex(maps['nor_gl'], 'Non-Color', vec).outputs['Color'], nm.inputs['Color']); normal = nm.outputs['Normal']
        if maps.get('Rough'): rough = madd(tex(maps['Rough'], 'Non-Color', vec).outputs['Color'], 0.35, f['rough'] - 0.3)
    else:                           # generated weave height: bump + a little thread shading in the albedo
        h = tex(_weave_image(f['weave']), 'Non-Color', mapping(f['tile'])).outputs['Color']
        b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.9; b.inputs['Distance'].default_value = f['dist'] * bump_mul; L(h, b.inputs['Height']); normal = b.outputs['Normal']
        base = mul(base, madd(h, 0.24, 0.85, clamp=False))
    if height:                      # pattern relief (ribs, slits, stitches, worn pile) on top of the weave
        b2 = N('ShaderNodeBump'); b2.inputs['Strength'].default_value = 1.0; b2.inputs['Distance'].default_value = height_dist
        L(tex(height, 'Non-Color', pvec, 'REPEAT' if img_tile else 'EXTEND').outputs['Color'], b2.inputs['Height'])
        if normal is not None: L(normal, b2.inputs['Normal'])
        normal = b2.outputs['Normal']
    if mottle > 0:                  # large soft tonal variation (uneven dye, wear, dust)
        n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 6.0; n.inputs['Detail'].default_value = 3.0; L(tc.outputs['Object'], n.inputs['Vector'])
        base = mul(base, madd(n.outputs[0], 2 * mottle, 1 - mottle, clamp=False))
    if vcol:
        a = N('ShaderNodeAttribute'); a.attribute_name = vcol; base = mul(base, a.outputs['Color'])
    L(base, p.inputs['Base Color'])
    st = N('ShaderNodeMix'); st.data_type = 'RGBA'; st.blend_type = 'MIX'; st.inputs[0].default_value = f.get('sheen_tint', 0.8)      # fibre fuzz takes the cloth colour, otherwise dark dyes wash out
    st.inputs[6].default_value = (1, 1, 1, 1); L(base, st.inputs[7]); L(st.outputs[2], p.inputs['Sheen Tint'])
    if normal is not None: L(normal, p.inputs['Normal'])
    if rough is not None: L(rough, p.inputs['Roughness'])
    else: p.inputs['Roughness'].default_value = f['rough']
    p.inputs['Sheen Weight'].default_value = f['sheen'] if sheen is None else sheen; p.inputs['Sheen Roughness'].default_value = f['sheen_rough']
    p.inputs['Specular IOR Level'].default_value = f['spec']
    return m

def _brass():
    m = bpy.data.materials.get('soft_brass')
    if m: return m
    tid = surface('metal_brass')
    if tid:
        try: return pbr('soft_brass', tid, tile=_tex_tile('metal_brass', tid, 0.5))
        except Exception: pass
    m = mat('soft_brass', PALETTE['brass'], 0.3, 1.0); nt = m.node_tree; p = P(m)      # antique brass: uneven polish
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 35.0; n.inputs['Detail'].default_value = 4.0
    ma = nt.nodes.new('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; ma.inputs[1].default_value = 0.28; ma.inputs[2].default_value = 0.16
    nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs[0], ma.inputs[0]); nt.links.new(ma.outputs[0], p.inputs['Roughness'])
    return m

# ================================================================================================ mesh helpers
def _mesh(name, verts, faces, uvs=None, material=None, vcols=None, shade=True, sharp_angle=None):
    """mesh object from numpy/list data. uvs: per-vertex (n,2) array; vcols: {attr_name: (n,3|4) per-vertex colours}"""
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in verts] if not isinstance(verts, list) else verts, [], faces if isinstance(faces, list) else [tuple(map(int, f)) for f in faces])
    if uvs is not None:
        li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li)
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.asarray(uvs, np.float32)[li].ravel())
    for an, a in (vcols or {}).items():
        a = np.asarray(a, np.float32)
        if a.shape[1] == 3: a = np.concatenate([a, np.ones((len(a), 1), np.float32)], 1)
        me.color_attributes.new(an, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', a.ravel())
    if material: me.materials.append(material)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if shade:
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
        if sharp_angle:
            try: me.set_sharp_from_angle(angle=math.radians(sharp_angle))
            except Exception: pass
    me.update(); return o
def _grid_faces(nr, nc, wrap_c=False, flip=False, offset=0):
    """quad faces of a (nr x nc) vertex grid stored row-major; wrap_c closes the columns into a loop"""
    r = np.arange(nr - 1)[:, None]; c = np.arange(nc if wrap_c else nc - 1)[None, :]; c1 = (c + 1) % nc
    a = r * nc + c; b = r * nc + c1; d = (r + 1) * nc + c; e = (r + 1) * nc + c1
    q = np.stack([a, b, e, d], -1).reshape(-1, 4) + offset
    return q[:, ::-1] if flip else q
def _tube(path, radius, sides=6, closed=False, up=(0, 0, 1)):
    """verts/faces of a tube swept along a polyline (n,3); radius scalar or (n,). returns (verts (n*sides,3), faces)"""
    path = np.asarray(path, np.float64); n = len(path); rad = np.broadcast_to(np.asarray(radius, np.float64), (n,))
    if closed: tan = np.roll(path, -1, 0) - np.roll(path, 1, 0)
    else: tan = np.gradient(path, axis=0)
    tan /= np.linalg.norm(tan, axis=1, keepdims=True) + 1e-12
    upv = np.broadcast_to(np.asarray(up, np.float64), (n, 3)); side = np.cross(tan, upv); bad = np.linalg.norm(side, axis=1) < 1e-6
    side[bad] = np.cross(tan[bad], np.array([1.0, 0, 0])); side /= np.linalg.norm(side, axis=1, keepdims=True); nrm = np.cross(side, tan)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    v = path[:, None, :] + rad[:, None, None] * (np.cos(a)[None, :, None] * side[:, None, :] + np.sin(a)[None, :, None] * nrm[:, None, :])
    f = _grid_faces(n + 1 if closed else n, sides, wrap_c=True, flip=True)
    if closed: f = f % (n * sides)
    return v.reshape(-1, 3), f

# ================================================================================================ rug pattern images
RUG_PATTERNS = ('dhurrie', 'kilim', 'jaipur', 'kantha', 'indigo_stripe')
RUG_COLORS = {      # default palettes; colors=[...] passed to make_rug replaces them from the front (first entry = ground / main colour)
    'dhurrie': ['#ece2cf', '#2b3f63', '#c17a58', '#cb9a3f', '#2a6a6c', '#8f9c7c'],          # ground, indigo, terracotta, ochre, teal, sage
    'indigo_stripe': ['#2b3f63', '#f1eadb', '#cb9a3f', '#8f9c7c'],                          # main stripe, light stripe, pin stripes, accent band
    'kilim': ['#7a2e3a', '#f1eadb', '#2b3f63', '#cb9a3f', '#2a6a6c', '#c17a58'],            # ground, ivory, indigo, ochre, teal, terracotta
    'jaipur': ['#dccdb4', '#b5613f', '#8f9c7c', '#f1eadb', '#cb9a3f', '#2b3f63'],           # soft ground, medallion, secondary, ivory, accent, outline
    'kantha': ['#7a2e3a', '#cb9a3f', '#2a6a6c', '#f1eadb', '#c17a58', '#2b3f63', '#dcb5a3', '#8f9c7c'],
}
RUG_FRINGE = {'dhurrie': 0.07, 'indigo_stripe': 0.07, 'kilim': 0.08, 'jaipur': 0.05, 'kantha': 0.035}

def _band(idx, r0, n, kind, a, b):
    """paint rows r0..r0+n of the yarn-index image with one woven band: plain | diamond | zigzag | saw | dash"""
    blk = idx[r0:r0 + n]; n = blk.shape[0]
    if n <= 0: return
    blk[:] = a
    if kind == 'plain' or n < 3: return
    Wn = idx.shape[1]; c = (np.arange(Wn, dtype=np.float32) - (Wn - 1) / 2)[None, :]; dy = np.arange(n, dtype=np.float32)[:, None] - (n - 1) / 2
    if kind == 'diamond':
        hh = (n - 1) / 2 - 0.4; hw = hh * 1.5; per = 2 * round(hw + max(1.5, hw * 0.4)); dx = (c + per / 2) % per - per / 2
        d = np.abs(dx) / hw + np.abs(dy) / hh; blk[d <= 1.0] = b; blk[d <= 0.36] = a
        blk[(np.abs(np.abs(dx) - per / 2) <= 0.6) & (np.abs(dy) <= 0.6)] = b
    elif kind == 'zigzag':
        amp = (n - 1) / 2 - 1.2; per = max(4, 2 * round(2 * amp)); tri = amp * (4 * np.abs((c / per) % 1 - 0.5) - 1)
        blk[np.abs(dy - tri) <= 1.0] = b
    elif kind == 'saw':
        per = max(4, 2 * round(n * 0.6)); dx = np.abs((c + per / 2) % per - per / 2) / (per / 2); r = np.arange(n, dtype=np.float32)[:, None]
        blk[dx <= 1.0 - (r + 0.5) / n] = b
    elif kind == 'dash':
        blk[((np.floor((c + 0.5) / 3) % 2) == 0) & (np.abs(dy) <= 0.6)] = b
def _stack_bands(Wn, Ln, cell, border, groups, ground, g0, gmin=0.045):
    """symmetric stack of weft bands: end border, then motif groups separated by plain ground bands, mirrored about the middle (which falls inside a ground band)"""
    H = Ln * cell / 2; b = sum(t for t, *_ in border); gh = lambda i: sum(t for t, *_ in groups[i % len(groups)])
    k = max(1, int(round((H - b - g0 / 2) / (np.mean([gh(i) for i in range(len(groups))]) + g0))))
    while k > 1 and (H - b - sum(gh(i) for i in range(k))) / (k + 0.5) < gmin: k -= 1
    g = max(0.02, (H - b - sum(gh(i) for i in range(k))) / (k + 0.5)); seq = list(border)
    for i in range(k): seq += [(g, 'plain', ground, ground)] + groups[i % len(groups)]
    seq += [(g, 'plain', ground, ground)]
    idx = np.full((Ln, Wn), ground, np.uint8); r = 0; half = (Ln + 1) // 2; acc = 0.0
    for t, kind, a, c in seq:
        acc += t; r1 = min(half, int(round(acc / cell)))
        if r1 > r: _band(idx, r, r1 - r, kind, a, c)
        r = r1
        if r >= half: break
    idx[Ln - half:] = idx[:half][::-1]; return idx
def _dhurrie_idx(Wn, Ln, cell, rng):
    G, A, B, C, D, E = range(6); pl = 'plain'
    border = [(0.030, pl, A, A), (0.008, pl, C, C), (0.008, pl, A, A), (0.030, 'saw', G, A), (0.014, pl, G, G), (0.020, pl, B, B), (0.008, pl, G, G), (0.012, pl, D, D)]
    groups = [[(0.012, pl, A, A), (0.060, 'diamond', B, G), (0.012, pl, A, A)],
              [(0.008, pl, C, C), (0.008, pl, G, G), (0.026, pl, D, D), (0.008, pl, G, G), (0.008, pl, C, C)],
              [(0.008, pl, C, C), (0.052, 'zigzag', A, G), (0.008, pl, C, C)],
              [(0.020, pl, E, E), (0.008, pl, G, G), (0.014, pl, B, B), (0.008, pl, G, G), (0.020, pl, E, E)]]
    return _stack_bands(Wn, Ln, cell, border, groups, G, 0.105)
def _indigo_idx(Wn, Ln, cell, rng):
    A, G, C, E = range(4); pl = 'plain'
    border = [(0.055, pl, A, A), (0.008, pl, G, G), (0.012, pl, A, A), (0.008, pl, G, G), (0.012, pl, A, A), (0.045, pl, G, G)]
    groups = [[(0.012, pl, C, C), (0.040, pl, G, G), (0.012, pl, C, C)],
              [(0.050, pl, G, G)],
              [(0.014, pl, G, G), (0.010, pl, A, A), (0.022, pl, E, E), (0.010, pl, A, A), (0.014, pl, G, G)],
              [(0.050, pl, G, G)]]
    return _stack_bands(Wn, Ln, cell, border, groups, A, 0.12, gmin=0.06)
def _kilim_idx(Wn, Ln, cell, rng):
    G, I, A, C, D, B = range(6); idx = np.full((Ln, Wn), G, np.uint8)
    r = np.arange(Ln, dtype=np.float32)[:, None] + np.zeros((1, Wn), np.float32); c = np.arange(Wn, dtype=np.float32)[None, :] + np.zeros((Ln, 1), np.float32)
    de_r = np.minimum(r, Ln - 1 - r); de_c = np.minimum(c, Wn - 1 - c)
    skirt = max(5, int(round(0.06 / cell))); gw = max(2, int(round(0.012 / cell))); bw = max(6, int(round(min(max(0.05 * Wn * cell, 0.05), 0.085) / cell)))
    fr = skirt + 2 * gw + bw; fc = 2 * gw + bw                 # field starts fr rows / fc columns in from the edges
    # ---- frame: guard stripe, reciprocal sawtooth band, guard stripe
    tr = de_r - skirt; t = np.minimum(tr, de_c); on_end = tr < de_c
    s = np.where(on_end, c - (Wn - 1) / 2, r - (Ln - 1) / 2); per = 2 * max(3, round(bw * 0.9))
    ds = np.abs((s + per / 2) % per - per / 2) / (per / 2); tt = (t - gw + 0.5) / bw
    frame = (t >= 0) & (t < 2 * gw + bw)
    idx[frame & (t < gw)] = A; idx[frame & (t >= gw + bw)] = C
    band = frame & (t >= gw) & (t < gw + bw); idx[band & (ds < tt)] = I; idx[band & (ds >= tt)] = A
    # ---- striped skirts at the two ends
    q = de_r / skirt
    for lo, hi, ci in ((0.0, 0.30, G), (0.30, 0.42, I), (0.42, 0.64, A), (0.64, 0.76, C), (0.76, 1.01, G)): idx[(de_r < skirt) & (q >= lo) & (q < hi)] = ci
    # ---- field: a column of big serrated diamonds, half diamonds along the sides
    fW = Wn - 2 * fc; fL = Ln - 2 * fr; n = max(1, int(round(1.45 * fL / max(fW, 1)))); seg = fL / n
    cu = (Wn - 1) / 2; a = max(fW / 2 * 0.95, 2.0); b = max(seg / 2, 2.0)
    def dmed(r, c): i = np.clip(np.floor((r - fr) / seg), 0, n - 1); return np.abs(c - cu) / a + np.abs(r - (fr + (i + 0.5) * seg)) / b
    def dside(r, c): j = np.round((r - fr) / seg); return np.minimum(np.abs(c - (fc - 0.5)), np.abs(c - (Wn - fc - 0.5))) / (a * 0.42) + np.abs(r - (fr + j * seg)) / (b * 0.42)
    i = np.clip(np.floor((r - fr) / seg), 0, n - 1); dv = r - (fr + (i + 0.5) * seg); du = c - cu
    comb = (np.floor(r / 2) % 2) * 2 - 1; d = dmed(r, c) + 0.03 * comb; d2 = dside(r, c) + 0.05 * comb      # comb = serrated outlines
    field = (de_r >= fr) & (de_c >= fc)
    for thr, ci in ((1.0, D), (0.62, I), (0.34, C)): idx[field & (d2 < thr) & (d >= 1.0)] = ci
    sp = max(8, int(round(0.085 / cell))); ga = (c - cu + r) / sp; gb = (c - cu - r + fr) / sp                       # small stars scattered over the open ground
    sd = (np.abs(ga - np.round(ga)) + np.abs(gb - np.round(gb))) * sp / 2; par = (np.round(ga) + np.round(gb)) % 2
    cc_ = cu + (np.round(ga) + np.round(gb)) * sp / 2 - fr / 2; rc_ = (np.round(ga) - np.round(gb)) * sp / 2 + fr / 2          # centre of the nearest star
    mrg = 3.5; open_ = field & (dmed(rc_, cc_) >= 1.0 + 0.035 + (mrg + 1) / min(a, b)) & (dside(rc_, cc_) >= 1.0 + 0.06 + (mrg + 1) / (0.42 * min(a, b))) \
        & (rc_ >= fr + mrg) & (rc_ <= Ln - 1 - fr - mrg) & (cc_ >= fc + mrg) & (cc_ <= Wn - 1 - fc - mrg)
    idx[open_ & (sd <= 2.6)] = I; idx[open_ & (sd <= 1.2) & (par == 0)] = C; idx[open_ & (sd <= 1.2) & (par == 1)] = D
    for thr, ci in ((1.0, A), (0.86, D), (0.70, I), (0.54, B), (0.40, A), (0.22, I), (0.10, C)): idx[field & (d < thr)] = ci
    idx[field & (((np.abs(du) <= 1) & (np.abs(dv) <= 3)) | ((np.abs(du) <= 3) & (np.abs(dv) <= 1)))] = A
    return idx
def _yarn_fx(idx, pal, k, rng, cell, abrash=0.055, streak=0.03, wobble=(0.9, 0.0), slits=False):
    """index image at yarn resolution -> (rgb, height) at k px per yarn with hand-woven character: wavy bands, dye-lot abrash, weft streaks, rib shading"""
    Ln, Wn = idx.shape
    rgb = pal[idx].astype(np.float32)
    ab = np.stack([_abrash(Ln, rng, max(8.0, 0.22 / cell), abrash) for _ in range(len(pal))])          # (colours, rows)
    v = 1.0 + ab[idx, np.arange(Ln)[:, None]]
    from PIL import Image
    st = np.asarray(Image.fromarray(rng.random((Ln, max(2, Wn // 14))).astype(np.float32), mode='F').resize((Wn, Ln), Image.BILINEAR)); v = v + streak * (st - 0.5) * 2
    v = v + 0.03 * _vnoise((Ln, Wn), (Ln * cell / 0.6, Wn * cell / 0.6), rng, 3)
    rgb = rgb * v[..., None]; rgb[..., 2] *= (1 - 0.25 * (v - 1))                                     # lighter lots are also a touch warmer
    edge = np.zeros((Ln, Wn), bool)
    if slits: edge[:, 1:] = idx[:, 1:] != idx[:, :-1]
    up = lambda a: np.repeat(np.repeat(a, k, 0), k, 1)
    rgb = up(rgb); H, W = rgb.shape[:2]; yy = np.arange(H)[:, None]; xx = np.arange(W)[None, :]
    rib = (0.5 - 0.5 * np.cos(2 * np.pi * (yy + 0.5) / k)); bead = 0.5 + 0.5 * np.cos(2 * np.pi * (xx + (yy // k % 2) * k) / (2 * k))
    shade = 0.93 + 0.09 * rib * (0.75 + 0.25 * bead) + 0.022 * rng.standard_normal((H, W)).astype(np.float32)
    e = up(edge); shade = shade * np.where(e & (xx % k == 0), 0.86, 1.0)
    h = 0.25 + 0.5 * rib * (0.7 + 0.3 * bead) - 0.3 * (e & (xx % k == 0)) + 0.18 * _vnoise((H, W), (H / 40, W / 40), rng, 2)
    rgb = rgb * shade[..., None]
    # hand-woven lines are never straight: bands wander a few mm (smooth sub-pixel resampling along the warp, and across it for kilims)
    yy = yy + np.zeros((1, W), np.float32)
    def warp(a, d, axis):
        n = a.shape[axis]; src = np.clip((yy if axis == 0 else xx + np.zeros((H, 1), np.float32)) + d, 0, n - 1.001); i0 = np.floor(src).astype(np.int32); f = (src - i0).astype(np.float32)
        if a.ndim == 3: f = f[..., None]
        if axis == 0: return a[i0, xx] * (1 - f) + a[i0 + 1, xx] * f
        return a[np.arange(H)[:, None], i0] * (1 - f) + a[np.arange(H)[:, None], i0 + 1] * f
    if wobble[0] > 0:
        d = wobble[0] * k * (_vnoise((H, W), (Ln * cell / 0.55, Wn * cell / 0.45), rng, 2) + 0.6 * _vnoise((H, 1), (Ln * cell / 0.3, 1), rng, 1)); rgb = warp(rgb, d, 0); h = warp(h, d, 0)
    if wobble[1] > 0:
        d = wobble[1] * k * _vnoise((H, W), (Ln * cell / 0.4, Wn * cell / 0.5), rng, 2); rgb = warp(rgb, d, 1); h = warp(h, d, 1)
    return rgb, h

def _kantha_img(Wc, Lc, ppm, pal, rng):
    Wn, Ln = int(round(Wc * ppm)), int(round(Lc * ppm)); u = (np.arange(Wn, dtype=np.float32) + 0.5) / ppm; v = (np.arange(Ln, dtype=np.float32) + 0.5) / ppm
    U, V = np.meshgrid(u, v)
    # ---- patchwork stripes (bands across the width) with slightly wavy hand-sewn joins
    edges = [0.0]; cols = []; last = -1
    while edges[-1] < Lc + 0.2:
        edges.append(edges[-1] + rng.uniform(0.055, 0.115)); ci = int(rng.integers(len(pal)))
        while ci == last: ci = int(rng.integers(len(pal)))
        cols.append(ci); last = ci
    edges = np.array(edges, np.float32); cols = np.array(cols)
    Vw = V + 0.0035 * _vnoise((Ln, Wn), (Lc / 0.1, Wc / 0.25), rng, 2)
    bi = np.clip(np.searchsorted(edges, Vw.ravel(), side='right').reshape(Ln, Wn) - 1, 0, len(cols) - 1); ci = cols[bi]
    grey = np.array([0.80, 0.77, 0.72], np.float32); palf = pal * 0.93 + grey * 0.07                 # washed cotton
    rgb = palf[ci].astype(np.float32); lum = (palf @ np.array([0.2126, 0.7152, 0.0722], np.float32))
    # ---- some patches are printed cottons: polka dots, mini checks, pin stripes
    kind = rng.choice(4, size=len(cols), p=[0.5, 0.2, 0.15, 0.15])[bi]; alt = palf[(cols + 3) % len(pal)][bi]
    light = np.where((lum[ci] > 0.45)[..., None], palf[ci] * 0.62, np.minimum(palf[ci] * 1.0 + 0.42, 1.0))
    dots = (np.hypot((U + (np.floor(V / 0.016) % 2) * 0.008) % 0.016 - 0.008, V % 0.016 - 0.008) < 0.0032)
    chk = ((U % 0.012) < 0.0022) | ((V % 0.012) < 0.0022); pin = (U % 0.007) < 0.0018
    for kk, msk, colr, al in ((1, dots, light, 0.9), (2, chk, alt, 0.55), (3, pin, light, 0.6)):
        mm = ((kind == kk) & msk)[..., None] * al; rgb = rgb * (1 - mm) + colr * mm
    rgb *= (1 + 0.05 * _vnoise((Ln, Wn), (Lc / 0.3, Wc / 0.3), rng, 3) + 0.02 * rng.standard_normal((Ln, Wn)).astype(np.float32))[..., None]
    # ---- running stitches: rows along the length every 9.5 mm, dashes 6.5 mm on an 11 mm period
    su = 0.0095; ri = np.round(U / su).astype(int); nrow = ri.max() + 2; ph = rng.random(nrow).astype(np.float32) * 0.011; wob = 0.0007 * _vnoise((Ln, nrow), (Lc / 0.08, nrow / 3), rng, 1)
    du = np.abs(U - ri * su - wob[np.arange(Ln)[:, None], ri]); dash = ((V + ph[ri]) % 0.011) < 0.0065
    st = np.clip(1.25 - du * ppm * 1.25, 0, 1) * dash
    thread = np.where((lum[ci] > 0.5)[..., None], palf[int(np.argmin(lum))] * 0.9, np.array([0.93, 0.90, 0.83], np.float32))
    rgb = rgb * (1 - 0.8 * st[..., None]) + thread * 0.8 * st[..., None]
    # ---- quilted relief: fabric puckers between the stitch rows, dimples at the stitches
    pucker = 0.5 - 0.5 * np.cos(2 * np.pi * (U / su)); h = 0.35 + 0.4 * pucker * (1 - 0.5 * dash) + 0.3 * st + 0.12 * _vnoise((Ln, Wn), (Lc / 0.05, Wc / 0.05), rng, 2)
    rgb *= (0.955 + 0.06 * pucker * (1 - 0.5 * dash))[..., None]
    return rgb, h
def _lobed(rho, phi, R, n, depth=0.12, p=0.7):
    """normalised radius inside a scalloped medallion outline with n lobes (1.0 = on the outline)"""
    return rho / (R * (1 - depth + depth * np.abs(np.cos(n * phi / 2)) ** p))
def _jaipur_img(Wc, Lc, ppm, pal, rng):
    WF, LF = int(round(Wc * ppm)), int(round(Lc * ppm)); ppm_full = ppm; ppm = ppm / 2                     # design at half resolution (soft pile), ageing at full
    Wn, Ln = (WF + 1) // 2, (LF + 1) // 2; x = (np.arange(Wn, dtype=np.float32) + 0.5) / ppm - Wc / 2; y = (np.arange(Ln, dtype=np.float32) + 0.5) / ppm - Lc / 2
    X, Y = np.meshgrid(x, y); G, M1, M2, IV, AC, OL = [pal[i] for i in range(6)]; OL = OL * 0.55 + G * 0.45     # outlines are a faded slate
    img = np.empty((Ln, Wn, 3), np.float32); img[:] = G; px = 1.0 / ppm
    def put(sd, colour, alpha=1.0):                        # sd: signed distance in metres (negative = inside), antialiased over ~1.5 px
        nonlocal img
        m = (np.clip(0.5 - sd / (1.5 * px), 0, 1) * alpha)[..., None]; img = img * (1 - m) + colour * m
    dxe = Wc / 2 - np.abs(X); dye = Lc / 2 - np.abs(Y); de = np.minimum(dxe, dye)
    g0 = 0.016; gw = float(np.clip(0.014 * Wc + 0.008, 0.018, 0.035)); bw = float(np.clip(0.105 * Wc, 0.075, 0.2)); inner = g0 + 2 * gw + bw
    # ---- field: faint trellis (jaal) with small flowers
    sp = float(np.clip(Wc / 9.0, 0.11, 0.19)); a = (X + Y) / sp; b = (X - Y) / sp; fa = a - np.round(a); fb = b - np.round(b)
    dx = (fa + fb) / 2 * sp; dy = (fa - fb) / 2 * sp; rho = np.hypot(dx, dy); phi = np.arctan2(dy, dx)
    L1 = G * 0.78 + M1 * 0.22; L2 = G * 0.8 + M2 * 0.2
    put(np.minimum(0.5 - np.abs(fa), 0.5 - np.abs(fb)) * sp / 1.414 - 0.0016, L2)
    put(rho - 0.024 * (0.62 + 0.38 * np.abs(np.cos(2 * phi)) ** 0.8), L1); put(rho - 0.007, G * 0.5 + IV * 0.5)
    ga = np.abs(fa) - 0.5; gb = np.abs(fb) - 0.5; put(np.hypot(ga, gb) * sp / 1.414 - 0.008, L2)
    # ---- centre medallion with pendants
    Rm = min(0.34 * Wc, (Wc / 2 - inner) * 0.84); el = float(np.clip(0.30 * Lc / Rm, 1.0, 1.32)); ym = Y / el; rho = np.hypot(X, ym); phi = np.arctan2(ym, X)
    def medallion(rho, phi, R, n, mask=None):
        q = _lobed(rho, phi, R, n); sc = R                 # q: normalised radius; distances below are (q - threshold) * R
        def lay(thr, colour, extra=None):
            sd = (q - thr) * sc
            if extra is not None: sd = np.maximum(sd, extra)
            if mask is not None: sd = np.maximum(sd, mask)
            put(sd, colour)
        lay(1.075, M2 * 0.5 + G * 0.5); lay(1.045, G); lay(1.0, OL); lay(0.965, M1); lay(0.86, IV); lay(0.835, M2)
        psid = (phi * 2 * n / (2 * np.pi)) % 1 - 0.5; sdp = np.hypot((q - 0.915) * R, psid * R * 0.19) - 0.017 * R           # pearl ring on the outer band
        put(sdp if mask is None else np.maximum(sdp, mask), IV)
        psi = (phi * n / (2 * np.pi)) % 1 - 0.5; qq = np.clip((q - 0.64) / 0.185, 0, 1)                # ring of ivory lotus petals
        lay(0.82, IV, extra=(np.abs(psi) - 0.33 * np.clip(np.sin(np.pi * qq), 0, 1) ** 0.8) * R * 0.3)
        lay(0.60, OL); lay(0.585, IV)
        n2 = max(4, n // 2); psi2 = (phi * n2 / (2 * np.pi) + 0.5) % 1 - 0.5; qq = np.clip((q - 0.34) / 0.23, 0, 1)   # boteh-like petals
        lay(0.57, M1, extra=(np.abs(psi2) - 0.30 * np.clip(np.sin(np.pi * qq), 0, 1) ** 0.65) * R * 0.35)
        psi3 = (phi * n2 / (2 * np.pi)) % 1 - 0.5; put(np.maximum(np.hypot((q - 0.47) * R, psi3 * R * 0.36) - 0.035 * R, -1 if mask is None else mask), AC)
        q8 = _lobed(rho, phi, R, n2, 0.2, 0.6)
        for thr, colour in ((0.345, OL), (0.325, M1), (0.235, IV), (0.215, M2), (0.12, AC), (0.05, IV)):
            sd = (q8 - thr) * R; put(sd if mask is None else np.maximum(sd, mask), colour)
    medallion(rho, phi, Rm, 16)
    rp = 0.21 * Rm
    for sgn in (-1, 1):
        yc = sgn * (Rm * el + rp * 0.80); r2 = np.hypot(X, (Y - yc) / 1.25); p2 = np.arctan2((Y - yc) / 1.25, X)
        put(np.maximum(np.abs(X) - 0.004, np.abs(Y - sgn * (Rm * el)) - rp * 0.5), M1)
        q = _lobed(r2, p2, rp, 8, 0.2, 0.7)
        for thr, colour in ((1.0, OL), (0.90, M1), (0.62, IV), (0.52, M2), (0.22, AC)): put((q - thr) * rp, colour)
        yt = sgn * (Rm * el + rp * 2.05); put((np.abs(X) / 0.018 + np.abs(Y - yt) / 0.036 - 1) * 0.018, M1)
    # ---- corner spandrels (quarter medallions) clipped to the field
    fx, fy = Wc / 2 - inner, Lc / 2 - inner; fmask = inner - de
    for sx in (-1, 1):
        for sy in (-1, 1):
            xs = X - sx * fx; ys = (Y - sy * fy) / el; medallion(np.hypot(xs, ys), np.arctan2(ys, xs), 0.66 * Rm, 12, mask=fmask)
    # ---- borders: edge binding, guard stripes with dashes, main border with rosettes on a meandering vine
    BG = M1 * 0.6 + G * 0.4; t = de - (g0 + gw); side = dxe < dye; s = np.where(side, Y, X); half = np.where(side, Lc / 2, Wc / 2)
    put(de - inner, BG); put(np.maximum(g0 - de, de - (g0 + gw)), OL)
    put(np.maximum((g0 + gw + bw) - de, de - inner), OL); put(de - g0, M1 * 0.8)
    for lo in (g0, g0 + gw + bw):                          # dashes in both guards
        mid = lo + gw / 2; put(np.maximum(np.abs(de - mid) - gw * 0.2, np.abs((s % 0.03) - 0.015) - 0.007), IV)
    nmot = np.maximum(2, np.round(2 * half / (1.55 * bw))); spb = 2 * half / nmot; loc = ((s + half) / spb) % 1 - 0.5; tt = t - bw / 2
    corner = (dxe < inner) & (dye < inner)
    inb = np.maximum(-t, t - bw) + np.where(corner, 1.0, 0.0)                                           # > 0 outside the main border band
    put(np.maximum(np.abs(tt - 0.27 * bw * np.cos(2 * np.pi * loc)) - 0.0028, inb), M2 * 0.6 + IV * 0.4)   # vine
    l2 = (loc + 1.0) % 1 - 0.5; r2 = np.hypot(l2 * spb, tt); p2 = np.arctan2(tt, l2 * spb)             # buds midway between rosettes
    lb = ((loc + 0.5) % 1 - 0.5) * spb; rbud = np.hypot(lb, tt + 0.0 * bw); pbud = np.arctan2(tt, lb)
    put(np.maximum(rbud - 0.17 * bw * (0.6 + 0.4 * np.abs(np.cos(2 * pbud))), inb), M2); put(np.maximum(rbud - 0.06 * bw, inb), IV)
    r1 = np.hypot(loc * spb, tt); p1 = np.arctan2(tt, loc * spb)
    put(np.maximum(r1 - 0.40 * bw * (0.70 + 0.30 * np.abs(np.cos(4 * p1)) ** 0.8), inb), IV)
    put(np.maximum(r1 - 0.23 * bw * (0.75 + 0.25 * np.abs(np.cos(4 * p1 + np.pi / 2)) ** 0.8), inb), M2); put(np.maximum(r1 - 0.10 * bw, inb), AC)
    cx_ = Wc / 2 - (g0 + gw + bw / 2); cy_ = Lc / 2 - (g0 + gw + bw / 2); rc = np.hypot(np.abs(X) - cx_, np.abs(Y) - cy_); pc = np.arctan2(np.abs(Y) - cy_, np.abs(X) - cx_)
    cm = np.where(corner, -1.0, 1.0)                                                                    # corner rosettes
    put(np.maximum(rc - 0.44 * bw * (0.72 + 0.28 * np.abs(np.cos(4 * pc)) ** 0.8), cm), IV); put(np.maximum(rc - 0.26 * bw, cm), M1); put(np.maximum(rc - 0.11 * bw, cm), AC)
    # ---- age: lower contrast, worn patches down to the cotton foundation, tonal mottling, knot grain
    from PIL import Image
    img = np.asarray(Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGB').resize((WF, LF), Image.BICUBIC), np.float32) / 255
    Wn, Ln, ppm = WF, LF, ppm_full; x = (np.arange(Wn, dtype=np.float32) + 0.5) / ppm - Wc / 2; y = (np.arange(Ln, dtype=np.float32) + 0.5) / ppm - Lc / 2; X, Y = np.meshgrid(x, y)
    wear = 0.55 * _vnoise((Ln, Wn), (Lc / 0.55, Wc / 0.55), rng, 4) + 0.30 * _vnoise((Ln, Wn), (Lc / 0.04, Wc / 0.7), rng, 2) + 0.18 * np.exp(-(X / (0.33 * Wc)) ** 2 - (Y / (0.4 * Lc)) ** 2)
    kn = 2; gh, gwid = Ln // kn + 1, Wn // kn + 1; grain = np.repeat(np.repeat(rng.standard_normal((gh, gwid)).astype(np.float32), kn, 0), kn, 1)[:Ln, :Wn]
    w = _sstep(0.05, 0.60, wear + 0.11 * grain)                                                       # worn pile: speckled, not foggy
    img = G + (img - G) * 0.70; found = G * 0.45 + np.array([0.88, 0.85, 0.79], np.float32) * 0.55
    img = img * (1 - 0.72 * w[..., None]) + found * 0.72 * w[..., None]
    img *= (1 + 0.045 * _vnoise((Ln, Wn), (Lc / 0.4, Wc / 0.4), rng, 3) + _abrash(Ln, rng, 0.25 * ppm, 0.03)[:, None])[..., None]
    img *= (1 + 0.03 * grain)[..., None]
    h = 0.62 - 0.38 * w + 0.10 * grain + 0.08 * _vnoise((Ln, Wn), (Ln / 30, Wn / 30), rng, 2)
    return img, h

def _rug_images(pattern, Wc, Lc, colors):
    """generate (or reuse) the colour + relief images of a rug in canonical orientation: columns across the short side, rows along the long side.
    returns (colour_path, height_path, palette_srgb)"""
    if pattern not in RUG_PATTERNS: raise ValueError(f'unknown rug pattern {pattern!r}; choose from {RUG_PATTERNS}')
    cl = list(RUG_COLORS[pattern])
    if colors: colors = list(colors); cl = colors + cl[len(colors):] if len(colors) < len(cl) else (colors if pattern == 'kantha' else colors[:len(cl)])
    pal = np.stack([_rgb(c) for c in cl]); tag = f'{pattern}_{int(round(Wc * 100))}x{int(round(Lc * 100))}_{hashlib.md5((repr([_key(c) for c in cl]) + str(_GEN_VERSION)).encode()).hexdigest()[:8]}'
    pc = os.path.join(GEN, f'rug_{tag}.png'); ph = os.path.join(GEN, f'rug_{tag}_h.png')
    if not (_regen(pc) or _regen(ph)): return pc, ph, pal
    rng = np.random.default_rng(_seed('rug', tag)); k = 3
    if pattern in ('dhurrie', 'indigo_stripe', 'kilim'):
        cell = max({'dhurrie': 0.004, 'indigo_stripe': 0.004, 'kilim': 0.005}[pattern], Lc * k / 2048.0); Wn, Ln = max(12, int(round(Wc / cell))), max(12, int(round(Lc / cell)))
        idx = {'dhurrie': _dhurrie_idx, 'indigo_stripe': _indigo_idx, 'kilim': _kilim_idx}[pattern](Wn, Ln, cell, rng)
        rgb, h = _yarn_fx(idx, pal * 0.94 + 0.02, k, rng, cell, abrash={'dhurrie': 0.06, 'indigo_stripe': 0.10, 'kilim': 0.085}[pattern],
                          wobble=(0.9, 0.6) if pattern == 'kilim' else (1.1, 0.0), slits=pattern == 'kilim')
        blur = 0.45
    else:
        ppm = min(760.0, 2048.0 / Lc); rgb, h = (_kantha_img if pattern == 'kantha' else _jaipur_img)(Wc, Lc, ppm, pal, rng); blur = 0.7 if pattern == 'jaipur' else 0.4
    _save_rgb(rgb, pc, blur=blur); _save_gray((h - h.min()) / (h.max() - h.min() + 1e-9), ph); return pc, ph, pal

# ================================================================================================ RUG
def _wave1(t, rng, lam, n=3):
    """smooth 1-D wobble in about [-1, 1] evaluated at positions t (metres); lam = longest wavelength"""
    out = np.zeros_like(np.asarray(t, np.float64))
    for i in range(n): out += rng.uniform(0.5, 1.0) / (i + 1) * np.sin(2 * np.pi * np.asarray(t) / (lam / (i + 1) * rng.uniform(0.8, 1.25)) + rng.uniform(0, 6.283))
    return out / 1.4
def _fringe_mat(color):
    name = 'soft_fringe_' + _key(color); m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, color, 0.95, 0.0, Sheen_Weight=0.35, Sheen_Roughness=0.6, Specular_IOR_Level=0.2); nt = m.node_tree; p = P(m); N = nt.nodes.new; L = nt.links.new
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 22.0, 1.0); L(tc.outputs['UV'], mp.inputs['Vector'])
    wv = N('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'DIAGONAL'; wv.inputs['Scale'].default_value = 1.0; wv.inputs['Distortion'].default_value = 1.5; L(mp.outputs['Vector'], wv.inputs['Vector'])
    b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.8; b.inputs['Distance'].default_value = 0.0008; L(wv.outputs['Factor'], b.inputs['Height']); L(b.outputs['Normal'], p.inputs['Normal'])
    a = N('ShaderNodeAttribute'); a.attribute_name = 'Col'; mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
    L(a.outputs['Color'], mx.inputs[6]); ma = N('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; ma.inputs[1].default_value = 0.22; ma.inputs[2].default_value = 0.86; L(wv.outputs['Factor'], ma.inputs[0])
    L(ma.outputs[0], mx.inputs[7]); L(mx.outputs[2], p.inputs['Base Color']); return m
def make_rug(name, width, length, pattern='dhurrie', colors=None, thickness=0.012, fringe=None, fringe_color=None, seed=None):
    """Hand-made rug lying on z=0, centred on the origin: width along X, length along Y (the woven body is exactly width x length).
    pattern: 'dhurrie' (flat-woven stripes with small diamond / zigzag bands), 'kilim' (serrated diamond medallions, sawtooth border),
             'jaipur' (faded hand-knotted medallion carpet on a soft ground), 'kantha' (multicolour patchwork stripes covered in running stitch),
             'indigo_stripe' (indigo / ivory striped dhurrie).  The stripes always run across the SHORT side, whichever axis that is.
    colors: optional list of '#rrggbb' replacing the default palette from the front (see RUG_COLORS; first = ground / main colour).
    fringe: tassel length in metres on the two short ends, lying on the floor OUTSIDE the width x length footprint (None = per-pattern default
            3.5-8 cm, 0 = no fringe).  About 1.2 cm thick with a rounded edge, <= 4 mm unevenness; root['dims'] = (width, length, thickness)."""
    width, length = float(width), float(length); long_x = width > length; Wc, Lc = (length, width) if long_x else (width, length); T = float(thickness)
    pc, ph, pal = _rug_images(pattern, Wc, Lc, colors); rng = np.random.default_rng(_seed('rug', name, Wc, Lc) if seed is None else seed); root = new_root(name)
    fab, hd = {'jaipur': ('pile', 0.0016), 'kantha': ('cotton', 0.0012)}.get(pattern, ('rug', 0.0010))
    m = _cloth_mat('soft_' + os.path.splitext(os.path.basename(pc))[0], fabric=fab, image=pc, uv_size=(Wc, Lc), height=ph, height_dist=hd, mottle=0.035, bump_mul=0.7)
    # ---- outline irregularity of a hand-made piece (a few mm), shared by body and fringe
    w1 = [rng.uniform(0.6, 1.0) * s for s in (1, -1)]; ph_ = rng.uniform(0, 6.283, 6); lam = [rng.uniform(0.5, 0.9), rng.uniform(0.35, 0.6), rng.uniform(0.45, 0.8)]
    def warp(u, v):
        wv = 0.0035 * (np.sin(2 * np.pi * v / lam[0] + ph_[0]) + 0.5 * np.sin(2 * np.pi * v / lam[1] + ph_[1])); sh = 0.003 * np.sin(2 * np.pi * v / lam[2] + ph_[2])
        ev = 0.003 * (np.sin(2 * np.pi * u / lam[1] + ph_[3]) * w1[0] * (1 - v / Lc) + np.sin(2 * np.pi * u / lam[0] + ph_[4]) * w1[1] * (v / Lc))
        return Wc / 2 + (u - Wc / 2) * (1 + wv) + sh, v + ev
    def world(u, v, z):
        u, v = warp(u, v)
        return np.stack([v - Lc / 2, Wc / 2 - u, z], -1) if long_x else np.stack([u - Wc / 2, v - Lc / 2, z], -1)
    # ---- body: grid with a dense rounded rim
    edge = np.array([0.0, 0.0016, 0.004, 0.0075, 0.012]); rc = float(edge[-1]); cell = float(np.clip(max(Wc, Lc) / 56.0, 0.03, 0.06))
    def axis(n):
        k = max(2, int(round((n - 2 * rc) / cell))); return np.concatenate([edge[:-1], np.linspace(rc, n - rc, k + 1), n - edge[:-1][::-1]])
    us, vs = axis(Wc), axis(Lc); U, V = np.meshgrid(us, vs); d = np.minimum(np.minimum(U, Wc - U), np.minimum(V, Lc - V))
    cu = np.clip(U, rc, Wc - rc); cv = np.clip(V, rc, Lc - rc); dx = U - cu; dy = V - cv; hyp = np.hypot(dx, dy)
    sc = np.where(hyp > 1e-9, np.maximum(np.abs(dx), np.abs(dy)) / np.maximum(hyp, 1e-9), 1.0); U2 = cu + dx * sc; V2 = cv + dy * sc     # round the corners
    z = T * np.sqrt(np.clip(1 - (1 - np.minimum(d / 0.0105, 1)) ** 2, 0, 1))                                                          # rounded edge profile
    nz = 0.0017 * _vnoise(U.shape, (Lc / 0.5, Wc / 0.6), rng, 2) + 0.0009 * _vnoise(U.shape, (Lc / 0.2, Wc / 0.9), rng, 1)
    z = z + np.clip(nz, -0.002, 0.002) * _sstep(0.008, 0.07, d)                                                                       # ripples / lumps <= 4 mm
    body = _mesh(name + '_body', world(U2, V2, z).reshape(-1, 3), _grid_faces(len(vs), len(us)), uvs=np.stack([U / Wc, V / Lc], -1).reshape(-1, 2), material=m)
    parts = [body]
    # ---- fringe: knotted warp-end tassels lying on the floor beyond the two short ends
    flen = RUG_FRINGE[pattern] if fringe is None else float(fringe or 0)
    if flen > 0.004:
        fc = fringe_color or {'kilim': '#dfd3b8', 'kantha': '#e9dfca'}.get(pattern, '#e2d8c0')
        sp = max(0.0115, 2 * (Wc - 0.02) / 620.0); n = max(2, int((Wc - 0.02) / sp)); hw0 = 0.0026 * min(1.0, sp / 0.0115) ** 0.5
        V_, F_, UV_, C_ = [], [], [], []; off = 0
        for end in (0, 1):
            u0 = 0.01 + (np.arange(n) + 0.5) * (Wc - 0.02) / n + rng.uniform(-0.18, 0.18, n) * sp
            Lt = flen * (0.80 + 0.32 * rng.random(n)) * (1 + 0.10 * _wave1(u0, rng, 0.35)); th = np.radians(7.0) * rng.standard_normal(n) + np.radians(9.0) * _wave1(u0, rng, 0.5)
            bend = 0.10 * rng.standard_normal(n) * Lt; hw = hw0 * rng.uniform(0.8, 1.25, n)
            ts = np.stack([np.full(n, -0.006), np.full(n, 0.0015), np.full(n, 0.0075), np.full(n, 0.0135), 0.36 * Lt, 0.72 * Lt, Lt], 1)       # (n, 7) distance out from the edge
            wf = np.array([1.0, 1.0, 1.35, 0.85, 1.05, 1.2, 0.7]); zt = np.array([0.72 * T, 0.60 * T, 0.0058, 0.0040, 0.0034, 0.0028, 0.0014]); zb = np.array([0.35 * T, 0.0, 0, 0, 0, 0, 0])
            lat = ts * np.tan(th)[:, None] + bend[:, None] * np.clip(ts / Lt[:, None], 0, 1) ** 2
            zt = zt[None, :] * rng.uniform(0.85, 1.2, (n, 1)) + 0.0012 * rng.random((n, 1)) * (ts / Lt[:, None]).clip(0, 1) ** 3              # some tips lift a little
            cross = (np.array([-1.0, 0.0, 1.0]) * (1 if end else -1))[None, None, :] * (hw[:, None] * wf[None, :])[:, :, None]                  # (n, 7, 3) L, top, R
            uu = (u0[:, None] + lat)[:, :, None] + cross; vv = np.broadcast_to(((Lc + ts) if end else (-ts))[:, :, None], uu.shape)
            zz = np.stack([np.broadcast_to(zb, zt.shape), zt, np.broadcast_to(zb, zt.shape)], -1)
            V_.append(world(uu.reshape(-1), vv.reshape(-1), zz.reshape(-1)))
            UV_.append(np.stack([np.broadcast_to(np.array([0.0, 0.5, 1.0]), uu.shape).reshape(-1), np.broadcast_to(ts[:, :, None], uu.shape).reshape(-1)], -1))
            tint = (0.84 + 0.2 * rng.random((n, 1))) * np.array([1.0, 0.975, 0.93]) ** rng.uniform(-1, 2.5, (n, 1)); C_.append(np.repeat(tint, 21, 0))
            base = (np.arange(n) * 21)[:, None, None] + (np.arange(6) * 3)[None, :, None] + np.arange(2)[None, None, :]                         # quads between stations
            F_.append((np.stack([base, base + 1, base + 4, base + 3], -1).reshape(-1, 4) + off)); off += n * 21
        fr = _mesh(name + '_fringe', np.concatenate(V_), np.concatenate(F_), uvs=np.concatenate(UV_), material=_fringe_mat(fc), vcols={'Col': np.concatenate(C_)}); parts.append(fr)
    adopt(root, *parts); root['dims'] = (width, length, T); root['fringe'] = flen; root['pattern'] = pattern
    return root

# ================================================================================================ shared geometry for stuffed pieces
def _weld(o, dist=1e-5, recalc=True):
    """merge coincident vertices (UVs are per face corner, so UV seams survive) and make the normals consistent"""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if all(len(e.link_faces) == 2 for e in bm.edges) and bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)   # closed shell: outward
    bm.to_mesh(o.data); bm.free(); o.data.polygons.foreach_set('use_smooth', np.ones(len(o.data.polygons), bool)); o.data.update(); return o
class _Patches:
    """collects quad/tri patches (each with its own UVs) and builds one welded, smooth-shaded mesh"""
    def __init__(self): self.v, self.f, self.uv, self.mi, self.n = [], [], [], [], 0
    def add(self, verts, faces, uvs, mi=0):
        verts = np.asarray(verts, np.float64).reshape(-1, 3); self.v.append(verts); self.uv.append(np.asarray(uvs, np.float64).reshape(-1, 2))
        self.f += [tuple(int(i) + self.n for i in f) for f in faces]; self.mi += [mi] * len(faces); self.n += len(verts)
    def grid(self, P3, UV, flip=False, wrap=False, mi=0):
        """P3: (rows, cols, 3) positions, UV: (rows, cols, 2); mi = material slot"""
        self.add(P3.reshape(-1, 3), _grid_faces(P3.shape[0], P3.shape[1], wrap_c=wrap, flip=flip), UV.reshape(-1, 2), mi)
    def build(self, name, material, weld=1e-5, recalc=True):
        """material: one material or a list of slots"""
        mats = material if isinstance(material, (list, tuple)) else [material]
        o = _mesh(name, np.concatenate(self.v), self.f, uvs=np.concatenate(self.uv), material=mats[0])
        for m in mats[1:]: o.data.materials.append(m)
        if len(mats) > 1: o.data.polygons.foreach_set('material_index', np.array(self.mi, np.int32))
        return _weld(o, weld, recalc) if weld else o
def _settle(objs, depth, centre_y=False):
    """rest soft mesh objects (sharing one local frame) on the floor: everything within `depth` of the lowest point is pressed flat with a smooth
    clamp, then the group is moved so that min z = 0 (and, with centre_y, so that the contact patch is centred on y = 0). returns (lo, hi) bounds"""
    vs = []
    for o in objs:
        v = np.empty(len(o.data.vertices) * 3, np.float64); o.data.vertices.foreach_get('co', v); vs.append(v.reshape(-1, 3))
    fl = min(v[:, 2].min() for v in vs) + depth; k = depth * 0.45
    for v in vs: v[:, 2] = fl + k * np.logaddexp(0, (v[:, 2] - fl) / k)
    zmin = min(v[:, 2].min() for v in vs); yc = 0.0
    if centre_y:
        low = np.concatenate([v[v[:, 2] < zmin + 0.004] for v in vs]); yc = float(low[:, 1].mean()) if len(low) else 0.0
    for o, v in zip(objs, vs):
        v[:, 2] -= zmin; v[:, 1] -= yc; o.data.vertices.foreach_set('co', v.ravel()); o.data.update()
    return np.min([v.min(0) for v in vs], 0), np.max([v.max(0) for v in vs], 0)
def _pernoise(rows, nseg, cells, rng, octaves=2):
    """(rows, nseg + 1) smooth noise in about [-1, 1] that is periodic along the columns (first column == last column)"""
    a = _vnoise((rows, nseg), cells, rng, octaves); j = np.arange(nseg); w = _sstep(0, max(4, nseg // 8), np.minimum(j, nseg - 1 - j))[None, :]
    a = a * w + np.roll(a, nseg // 2, 1) * (1 - w); return np.concatenate([a, a[:, :1]], 1)
def _resample(r, z, n):
    """resample the polyline (r, z) to n points uniformly spaced along its length; also returns arc length"""
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(r), np.diff(z)))]); t = np.linspace(0, s[-1], n); return np.interp(t, s, r), np.interp(t, s, z), t
def _contrast(color):
    """a trim colour from the palette that sits well against `color` (piping, buttons, bands)"""
    r, g, b = _rgb(color); lum = _luma(color)
    if lum > 0.62: return PALETTE['clay'] if b > r * 0.92 else PALETTE['teal2']                 # light cloth: clay on cool ivory, teal on warm
    if r > 0.6 and g > 0.45 and b < 0.45: return PALETTE['maroon']                              # ochre / mustard cloth
    return PALETTE['ochre']
def _plain_cloth(color, fabric):
    return _cloth_mat(f'soft_{fabric}_{_key(color)}', color, fabric)

# ================================================================================================ POUF
def make_pouf(name, radius=0.22, height=0.38, color='#c17a58', style='round', fabric=None, trim=None, seed=None):
    """Stuffed floor pouf standing on z=0, centred on the origin.
    style 'round': squashed ball-like pouf sewn from 8 gores with corded seams and a covered button on top (default fabric 'boucle');
    style 'drum' : cylinder with slightly domed top, corded piping around the top and bottom edges and a side seam at the back (default 'cotton').
    radius = largest radius, height = overall height.  fabric: 'cotton' | 'linen' | 'velvet' | 'boucle'.  trim: piping/button colour (default: slightly
    darker shade of the cloth).  root['dims'] = (2r, 2r, h)."""
    R, H = float(radius), float(height); rng = np.random.default_rng(_seed('pouf', name) if seed is None else seed); root = new_root(name)
    fabric = fabric or ('boucle' if style == 'round' else 'cotton'); m = _plain_cloth(color, fabric)
    tcol = trim or _hex(_rgb(color) * 0.7); mt = _plain_cloth(tcol, 'cotton'); nseg = 72; th = np.linspace(0, 2 * np.pi, nseg + 1)
    # ---- profile from the bottom centre, out along the floor, up the side, in to the top centre
    if style == 'drum':
        f = min(0.04, 0.22 * R); a = np.linspace(0, np.pi / 2, 8); dome = 0.022; Rs = R / 1.03                               # Rs: radius at the seams, the side bellies out to R
        pr = np.concatenate([[0, 0.5 * Rs, Rs - f], Rs - f + f * np.sin(a), Rs + 0 * np.linspace(0, 1, 14)[1:-1], Rs - f + f * np.cos(a), Rs * np.array([0.72, 0.5, 0.25, 0.0])])
        pz = np.concatenate([[0, 0, 0], f - f * np.cos(a), np.linspace(f, H - f - dome, 14)[1:-1], H - dome - f + f * np.sin(a), H - dome * np.array([0.62, 0.3, 0.08, 0.0])])
        zz = np.clip(pz / H, 0, 1); pr = pr + (0.03 * Rs * np.sin(np.pi * zz ** 0.85) ** 0.8) * (pr > 0.9 * (Rs - f)); npro = 48
    elif style == 'round':
        e = 3.0; ph = np.linspace(-np.pi / 2, np.pi / 2, 90); pr = R * np.abs(np.cos(ph)) ** (2 / e); u = np.sign(np.sin(ph)) * np.abs(np.sin(ph)) ** (2 / e)
        pz = H / 2 * (1 + u); pz = H * (pz / H) ** 1.10; pr = pr * (1 + 0.035 * (1 - pz / H)); pz[pr < 0.52 * R] = np.where(pz[pr < 0.52 * R] < H / 2, 0.0, pz[pr < 0.52 * R]); npro = 46
    else: raise ValueError("style must be 'round' or 'drum'")
    pr, pz, sarc = _resample(pr, pz, npro); pr[0] = pr[-1] = 0.0
    tr, tz = np.gradient(pr), np.gradient(pz); ln = np.hypot(tr, tz) + 1e-12; nr, nz = tz / ln, -tr / ln                     # outward profile normal
    TH, PR = np.meshgrid(th, pr); _, PZ = np.meshgrid(th, pz); _, NR = np.meshgrid(th, nr); _, NZ = np.meshgrid(th, nz); _, SA = np.meshgrid(th, sarc)
    # ---- stuffing: lumps, lobes between seams, grooves at the seams (all displaced along the profile normal, periodic in theta)
    def pernoise(amp, k): return amp * _pernoise(npro, nseg, (npro / k, nseg / k), rng)
    side = _sstep(0.0, 0.03, PZ) * np.clip(PR / R, 0, 1)                                                                     # nothing moves on the floor contact
    disp = pernoise(0.0045, 9) * side
    if style == 'round':
        ng = 8; g = np.abs(np.sin(ng * TH / 2)); groove = np.exp(-(g / 0.20) ** 2); disp += (0.012 * (g ** 0.8 - 0.62) - 0.009 * groove) * side * _sstep(0.1 * R, 0.45 * R, PR)
        disp -= 0.007 * np.exp(-(PR / 0.045) ** 2) * (PZ > H / 2)                                                           # tufted dip under the button
        disp += 0.0012 * np.cos(ng * 5 * TH) * groove * side                                                                  # tiny puckers along the seams
    else:
        wall = _sstep(f * 0.6, f * 1.4, PZ) * _sstep(f * 0.6, f * 1.4, H - dome - PZ) * (PR > 0.8 * Rs)                       # the side panel only
        seam = np.exp(-((np.angle(np.exp(1j * (TH - np.pi / 2)))) / 0.04) ** 2); disp -= 0.004 * seam * wall                 # side seam at the back
        disp += pernoise(0.006, 12) * wall + 0.0022 * np.cos(7 * TH + 2.0 * np.sin(3 * PZ / H + 1.0)) * wall                # soft slack in the side panel
        edge_t = np.exp(-((PZ - (H - dome - f)) / 0.03) ** 2) + np.exp(-((PZ - f) / 0.03) ** 2); disp += 0.0016 * np.cos(34 * TH + 3 * PZ / H) * edge_t * side   # gathers at the piping
        disp += pernoise(0.004, 7) * (PZ > H - dome - 0.5 * f) * _sstep(0.0, 0.5 * R, PR)                                    # slightly uneven top
    NR[0] = NR[-1] = 0.0                                                                                                     # the two poles stay on the axis
    X = (PR + NR * disp) * np.cos(TH); Y = (PR + NR * disp) * np.sin(TH); Z = np.maximum(PZ + NZ * disp, 0.0)
    P3 = np.stack([X, Y, Z], -1); pt = _Patches(); iside = np.abs(nz) < 0.72
    i0, i1 = int(np.argmax(iside)), int(len(iside) - np.argmax(iside[::-1]) - 1)                                             # rows of the side wall: cylindrical UVs
    uv_planar = np.stack([X, Y], -1); uv_side = np.stack([TH * R, SA], -1)
    pt.grid(P3[:i0 + 1], uv_planar[:i0 + 1]); pt.grid(P3[i0:i1 + 1], uv_side[i0:i1 + 1]); pt.grid(P3[i1:], uv_planar[i1:])
    body = pt.build(name + '_body', m); parts = [body]
    # ---- cords
    def surf(i, j): return P3[i, j % nseg]
    if style == 'round':
        rows = [i for i in range(npro) if pz[i] > 0.012 and pr[i] > 0.035]
        for k in range(8):
            j = int(round(k * nseg / 8)); path = np.array([surf(i, j) + 0.0015 * np.array([nr[i] * np.cos(th[j]), nr[i] * np.sin(th[j]), nz[i]]) for i in rows])
            v, f = _tube(path, 0.0030, 5, up=(np.cos(th[j] + 0.3), np.sin(th[j] + 0.3), 0.3)); parts.append(_mesh(f'{name}_seam{k}', v, f, material=mt))
        bt = cyl(name + '_button', 0.019, 0.008, (0, 0, float(Z[-1, 0]) + 0.004), mt, radius_top=0.012, segments=20, bevel=0.0025); parts.append(bt)
    else:
        for zc, rr in ((H - dome - f + f * 0.72, Rs - f + f * 0.72), (f - f * 0.72, Rs - f + f * 0.72)):
            i = int(np.argmin(np.hypot(pr - rr, pz - zc))); path = P3[i, :nseg] + 0.003 * np.stack([nr[i] * np.cos(th[:nseg]), nr[i] * np.sin(th[:nseg]), np.full(nseg, nz[i])], -1)
            v, fcs = _tube(path, 0.0052, 6, closed=True); parts.append(_mesh(f'{name}_piping{len(parts)}', v, fcs, material=mt))
    adopt(root, *parts); root['dims'] = (2 * R, 2 * R, H); root['style'] = style
    return root

# ================================================================================================ CUSHION
def _print_image(pattern, color, accent=None):
    """tileable hand block-print / woven stripe on a `color` ground -> (path, tile_metres)"""
    g = _rgb(color); lum = _luma(color); pal = PALETTE
    if accent is not None: c1 = _rgb(accent); c2 = _mixc(accent, color, 0.35)
    elif lum > 0.6: c1 = _rgb(pal['indigo']); c2 = _rgb(pal['clay'])
    elif g[0] > 0.6 and g[1] > 0.45: c1 = _rgb(pal['ivory']); c2 = _rgb(pal['maroon'])
    else: c1 = _rgb(pal['ivory']); c2 = _rgb(pal['ochre'])
    tag = f'{pattern}_{_key(color)}_{_hex(c1)[1:]}_v{_GEN_VERSION}'; path = os.path.join(GEN, f'print_{tag}.png')
    tile = 0.15 if pattern == 'block' else 0.09
    if not _regen(path): return path, tile
    rng = np.random.default_rng(_seed('print', tag)); N = 640; px = tile / N; y, x = np.mgrid[0:N, 0:N].astype(np.float32); X = (x + 0.5) * px; Y = (N - 0.5 - y) * px
    img = np.empty((N, N, 3), np.float32); img[:] = g
    def put(sd, colour, alpha=1.0):
        nonlocal img
        m = (np.clip(0.5 - sd / (1.6 * px), 0, 1) * alpha)[..., None]; img = img * (1 - m) + colour * m
    wrapd = lambda a, c: (a - c + tile / 2) % tile - tile / 2                       # periodic offset from a centre
    if pattern == 'block':
        ink = 0.80 + 0.2 * (0.5 + 0.5 * _fft_noise(N, 9, 5, rng)); rough = 0.0004 * _fft_noise(N, 40, 20, rng)        # uneven hand-printed ink, slightly ragged edges
        for (cx, cy, flip) in ((0.25 * tile, 0.27 * tile, 1), (0.75 * tile, 0.77 * tile, -1)):                         # buti sprig: half-drop repeat
            dx = wrapd(X, cx) * flip; dy = wrapd(Y, cy); s = tile / 0.15
            stem = np.maximum(np.abs(dx - 0.004 * s * np.sin((dy + 0.02 * s) * 60 / s)) - 0.0011 * s, np.abs(dy + 0.012 * s) - 0.017 * s)
            put(stem + rough, c2, ink)
            for (lx, ly, ang) in ((-0.008, -0.014, 0.9), (0.009, -0.006, -0.8)):                                       # two leaves
                ex = (dx - lx * s) * np.cos(ang) + (dy - ly * s) * np.sin(ang); ey = -(dx - lx * s) * np.sin(ang) + (dy - ly * s) * np.cos(ang)
                put((np.hypot(ex / 1.0, ey / 0.42) - 0.0085 * s) * 0.6 + rough, c2, ink)
            fx, fy = dx, dy - 0.012 * s; rho = np.hypot(fx, fy); phi = np.arctan2(fy, fx)                              # five-petal flower head
            put(rho - 0.0125 * s * (0.55 + 0.45 * np.abs(np.cos(2.5 * phi + 0.3)) ** 0.7) + rough, c1, ink)
            put(rho - 0.0035 * s + rough, c2, ink)
        for (cx, cy) in ((0.75 * tile, 0.27 * tile), (0.25 * tile, 0.77 * tile)):                                      # small four-dot filler between sprigs
            dx = wrapd(X, cx); dy = wrapd(Y, cy)
            for (ox, oy) in ((0.0045, 0), (-0.0045, 0), (0, 0.0045), (0, -0.0045)): put(np.hypot(dx - ox * tile / 0.15, dy - oy * tile / 0.15) - 0.0021 * tile / 0.15 + rough, c1, ink * 0.95)
    elif pattern == 'stripe':                                                           # yarn-dyed awning stripe (vertical): broad ivory band with pin lines
        u = X % tile; lightc = _rgb(pal['ivory']) if lum < 0.72 else _rgb(pal['indigo'])
        for (a, b, colr) in ((0.036, 0.062, lightc), (0.0465, 0.0515, g), (0.070, 0.0735, lightc), (0.0245, 0.028, lightc)): put(np.abs(u - (a + b) / 2) - (b - a) / 2, colr)
        f = np.fft.fft2(rng.standard_normal((N, N))); fy = np.fft.fftfreq(N)[:, None] * N; fx = np.fft.fftfreq(N)[None, :] * N
        streak = np.real(np.fft.ifft2(f * np.exp(-(fy / 3.0) ** 2) * np.exp(-((np.abs(fx) - 90) / 60.0) ** 2))); img *= (1 + 0.05 * streak / np.abs(streak).max())[..., None]
    else: raise ValueError("pattern must be None, 'block' or 'stripe'")
    img *= (1 + 0.025 * _fft_noise(N, 4, 3, rng))[..., None]; _save_rgb(img, path, blur=0.5); return path, tile
def make_cushion(name, width=0.45, height=0.45, color='#cb9a3f', pattern=None, fabric=None, thickness=None, lean=15.0, piping=None, accent=None, seed=None):
    """Plump throw cushion standing on its bottom edge and leaning back `lean` degrees (top towards +Y); bottom centre at the origin, face towards -Y.
    pattern: None (plain cloth) | 'block' (small hand block-print sprigs on the `color` ground) | 'stripe' (woven vertical stripes on `color`).
    fabric: 'cotton' (default) | 'linen' | 'velvet' | 'boucle'.  accent: print colour (default picked for contrast).  piping: cord colour
    (default: the print colour for patterned covers, a darker shade of the cloth otherwise).  thickness: stuffed depth (default 0.32 x smaller side).
    root['dims'] = (width, depth_including_lean, standing_height)."""
    w, h = float(width), float(height); T = float(thickness or 0.32 * min(w, h)); rng = np.random.default_rng(_seed('cushion', name) if seed is None else seed); root = new_root(name)
    fabric = fabric or 'cotton'
    if pattern:
        ip, tile = _print_image(pattern, color, accent); m = _cloth_mat('soft_' + os.path.splitext(os.path.basename(ip))[0] + '_' + fabric, fabric=fabric, image=ip, img_tile=(tile, tile))
    else: m = _plain_cloth(color, fabric)
    pcol = piping or (accent or (_contrast(color) if pattern == 'block' else _hex(_rgb(color) * 0.74)))
    N = 31; lin = np.linspace(-1, 1, N); sv = 0.45 * lin + 0.55 * np.sin(np.pi / 2 * lin); Sg, Tg = np.meshgrid(sv, sv)        # denser towards the seams
    c = 0.08; p, a = 2.5, 0.72
    def shape(sign, rs):
        up = _sstep(-1.0, -0.15, Tg); X = (w / 2) * Sg * (1 - c * (1 - Tg ** 2)); Z = (h / 2) * Tg * (1 - c * (1 - Sg ** 2) * up)
        f1 = (1 - np.abs(Sg) ** p) ** a; tb = np.where(Tg < 0, Tg * 0.935, Tg); g1 = (1 - np.abs(tb) ** p) ** a
        th = (T / 2) * (f1 * g1) ** 0.86 * (1 - 0.15 * Tg)                                                                    # filling settles downwards
        ds = np.minimum(1 - np.abs(Sg), 1 - Tg) * min(w, h) / 2; fade = _sstep(0.0, 0.03, ds)                                  # distance from the side/top seams
        th += 0.0055 * _vnoise(Sg.shape, (2.5, 2.5), rs, 2) * fade + 0.0018 * _vnoise(Sg.shape, (9, 9), rs, 1) * fade        # lumps and soft dents
        for sx in (-1, 1):                                                                                                     # creases fanning out of the corners
            for sz in (-1, 1):
                ex = (1 - sx * Sg) * w / 2; ez = (1 - sz * Tg) * h / 2; rr = np.hypot(ex, ez); an = np.arctan2(ez, ex)
                th += (0.0052 if sz > 0 else 0.003) * np.cos(7 * an + rs.uniform(0, 6.28)) * np.exp(-rr / 0.085) * _sstep(0.006, 0.035, rr) * np.sin(2 * an) ** 2
        pk = np.exp(-ds / 0.016) * fade; th += 0.0011 * np.cos(2 * np.pi * (Sg * 9 + Tg * 9) + rs.uniform(0, 6.28)) * pk     # puckers along the piping
        th = np.maximum(th, 0.0); th[:, 0] = th[:, -1] = th[-1, :] = 0.0                                                       # front and back meet exactly on the seam
        return np.stack([X, sign * th, Z], -1), np.stack([X * (-sign), Z], -1)
    Pf, UVf = shape(-1, rng); Pb, UVb = shape(+1, np.random.default_rng(rng.integers(1 << 30)))
    pt = _Patches(); pt.grid(Pf, UVf); pt.grid(Pb, UVb, flip=True)
    bot = np.stack([Pf[0], Pb[0]], 0); pt.grid(bot, np.stack([np.stack([Pf[0, :, 0], Pf[0, :, 1] - h / 2], -1), np.stack([Pb[0, :, 0], Pb[0, :, 1] - h / 2], -1)], 0), flip=True)   # flattened bottom
    body = pt.build(name + '_body', m)
    # ---- piping cord along the left, top and right seams (the bottom seam is pressed under the cushion)
    seam = np.concatenate([Pf[:, 0], Pf[-1, 1:], Pf[::-1, -1][1:]]); seam = seam.copy(); seam[:, 1] = 0.0
    v, f = _tube(seam, 0.0036, 6, up=(0, 1, 0)); cord = _mesh(name + '_piping', v, f, material=_plain_cloth(pcol, 'cotton'))
    # ---- lean back and settle on the seat
    rot = Matrix.Rotation(math.radians(-lean), 4, 'X')
    for o in (body, cord): o.data.transform(rot)
    lo, hi = _settle((body, cord), 0.008, centre_y=True)
    adopt(root, body, cord); root['dims'] = (w, float(hi[1] - lo[1]), float(hi[2])); root['thickness'] = T
    return root

# ================================================================================================ BOLSTER
def _trim_mat(color, width):
    """woven ribbon (gota) for bolster bands: `color` ground with a small zigzag and edge lines; UV: u = metres along the band, v = 0..1 across"""
    name = f'soft_trim_{_key(color)}'; m = bpy.data.materials.get(name)
    if m: return m
    path = os.path.join(GEN, f'trim_{_key(color)}_v{_GEN_VERSION}.png'); tile = 0.02
    if _regen(path):
        Wp, Hp = 128, 160; g = _rgb(color); dark = g * 0.55; light = _rgb(PALETTE['ivory']) if _luma(color) < 0.7 else _rgb(PALETTE['maroon'])
        y, x = np.mgrid[0:Hp, 0:Wp].astype(np.float32); v = (y + 0.5) / Hp; u = (x + 0.5) / Wp; img = np.empty((Hp, Wp, 3), np.float32); img[:] = g
        tri = 0.5 + 0.2 * (4 * np.abs(u - 0.5) - 1); img[np.abs(v - tri) < 0.045] = light; img[(np.abs(v - 0.5) < 0.04) & (np.abs(u - 0.5) < 0.07)] = dark
        for lo, hi, c_ in ((0.0, 0.07, dark), (0.93, 1.0, dark), (0.12, 0.16, light), (0.84, 0.88, light)): img[(v >= lo) & (v < hi)] = c_
        img *= (0.93 + 0.07 * np.sin(np.pi * ((x % 4) + 0.5) / 4) + 0.02 * np.random.default_rng(7).standard_normal((Hp, Wp)))[..., None]; _save_rgb(img, path, blur=0.6)
    m = _cloth_mat(name, fabric='cotton', image=path, img_tile=(tile, 1.0), mottle=0.0); P(m).inputs['Sheen Weight'].default_value = 0.15; return m
def make_bolster(name, length=0.6, radius=0.09, color='#7a2e3a', fabric=None, trim='auto', seed=None):
    """Cylindrical bolster (gol takiya) lying along X on z=0, centred on the origin: softly barrelled body, gathered end caps pleated into a
    covered button, corded piping at both ends and a narrow woven band next to each end.
    fabric: 'velvet' (default) | 'cotton' | 'linen' | 'boucle'.  trim: colour of piping, bands and buttons ('auto' = a palette colour that
    contrasts with the cloth, None = self-coloured, no bands).  root['dims'] = (length, 2r, 2r)."""
    Lb, R = float(length), float(radius); rng = np.random.default_rng(_seed('bolster', name) if seed is None else seed); root = new_root(name)
    fabric = fabric or 'velvet'; m = _plain_cloth(color, fabric); tcol = _contrast(color) if trim == 'auto' else (trim or _hex(_rgb(color) * 0.76)); mt = _plain_cloth(tcol, 'cotton')
    nseg = 72; th = np.linspace(0, 2 * np.pi, nseg + 1); e = 0.24 * R; xe = Lb / 2 - e; npl = 16                                 # e = bulge of the end caps
    b0, b1 = xe - 0.052, xe - 0.030; bw = b1 - b0                                                                                # woven band (gota) next to each end
    xs = np.unique(np.concatenate([xe * np.sin(np.pi / 2 * np.linspace(-1, 1, 23)) * 0.35 + xe * np.linspace(-1, 1, 23) * 0.65, [-b1, -b1 + bw / 2, -b0, b0, b0 + bw / 2, b1]])); nx = len(xs)
    TH, XS = np.meshgrid(th, xs); dend = xe - np.abs(XS); r = R * (1 + 0.04 * (1 - (XS / xe) ** 2) ** 1.5) - 0.0025 * np.exp(-dend / 0.012)   # barrel, nipped in at the piping
    r += 0.0016 * np.cos(npl * TH + 1.3 * np.sign(XS)) * np.exp(-dend / 0.045)                                                   # gathers running in from the ends
    r += 0.003 * _pernoise(nx, nseg, (2, 4), rng) * _sstep(0, 0.03, dend)                                                        # soft, slightly uneven filling
    P3 = np.stack([XS, r * np.cos(TH), r * np.sin(TH)], -1); pt = _Patches(); cut = [0] + [int(np.searchsorted(xs, v)) for v in (-b1, -b0, b0, b1)] + [nx - 1]
    for k in range(5):
        i0, i1 = cut[k], cut[k + 1]; band = trim and k in (1, 3)
        uv = np.stack([TH[i0:i1 + 1] * R, (np.abs(XS[i0:i1 + 1]) - b0) / bw], -1) if band else np.stack([XS[i0:i1 + 1], TH[i0:i1 + 1] * R], -1)
        pt.grid(P3[i0:i1 + 1], uv, flip=True, mi=1 if band else 0)
    nr_ = 14; rho = np.linspace(1, 0.0, nr_) ** 1.15; TH2, RHO = np.meshgrid(th, rho); parts = []
    for sgn in (-1, 1):
        tw = TH2 + sgn * 0.5 * (1 - RHO) ** 1.5 + rng.uniform(0, 6.28)                                                           # pleats spiral a little into the button
        xc = e * np.sqrt(np.clip(1 - RHO ** 2.2, 0, 1)) - 0.55 * e * np.exp(-(RHO / 0.3) ** 2)                                   # dome, drawn in at the centre
        xc += 0.0045 * np.cos(npl * tw) * np.sin(np.pi * np.clip(RHO, 0, 1) ** 0.8) ** 0.9 * (0.5 + 0.5 * RHO)                    # radial pleats
        rr = RHO * r[0 if sgn < 0 else -1][None, :] * (1 + 0.012 * np.cos(npl * tw) * (1 - RHO) * RHO * 4)
        P3 = np.stack([sgn * (xe + xc), rr * np.cos(TH2), rr * np.sin(TH2)], -1); pt.grid(P3, np.stack([rr * np.cos(TH2) * sgn, rr * np.sin(TH2)], -1), flip=(sgn > 0))
    body = pt.build(name + '_body', [m, _trim_mat(tcol, bw)] if trim else m); parts.append(body)
    for sgn in (-1, 1):
        ring = np.stack([np.full(nseg, sgn * xe), (R * 1.0 + 0.0015) * np.cos(th[:nseg]), (R * 1.0 + 0.0015) * np.sin(th[:nseg])], -1)
        v, f = _tube(ring, 0.0036, 6, closed=True, up=(1, 0, 0)); parts.append(_mesh(f'{name}_piping{sgn}', v, f, material=mt))
        bt = cyl(f'{name}_button{sgn}', 0.2 * R, 0.009, (sgn * (xe + 0.45 * e + 0.003), 0, 0), mt, radius_top=0.13 * R, segments=20, bevel=0.003, axis='X')
        if sgn < 0: bt.data.transform(Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Translation((0, 0, 0))); bt.data.transform(Matrix.Translation((2 * sgn * (xe + 0.45 * e + 0.003), 0, 0)))
        parts.append(bt)
    # ---- let it sag onto the floor
    lo, hi = _settle(parts, 0.085 * R)
    adopt(root, *parts); root['dims'] = (Lb, 2 * R, float(hi[2]))
    return root

# ================================================================================================ CURTAIN
def _curtain_mat(color, sheer):
    """sheer linen: Principled + Translucent, mixed with Transparent (more see-through face-on, denser at grazing angles, in slubs and in the
    doubled hems; reads the 'hem' colour attribute = (distance to side edge, to bottom edge, to top edge) in metres).  Opaque cloth: Principled + a
    little Translucent so that it still glows when back-lit.  No volumes / SSS."""
    name = f"soft_curtain_{'sheer' if sheer else 'cloth'}_{_key(color)}"; m = bpy.data.materials.get(name)
    if m: return m
    m = _new_mat(name); nt = m.node_tree; p = P(m); N = nt.nodes.new; L = nt.links.new; out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    def mth(op, a, b=None, c=None, clamp=False):
        n = N('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / 0.28, 1 / 0.28, 1); L(tc.outputs['UV'], mp.inputs['Vector'])
    sl = N('ShaderNodeTexImage'); sl.image = _img(_weave_image('slub'), 'Non-Color'); L(mp.outputs['Vector'], sl.inputs['Vector']); slub = sl.outputs['Color']      # thread density 0..1
    at = N('ShaderNodeAttribute'); at.attribute_name = 'hem'; sep = N('ShaderNodeSeparateXYZ'); L(at.outputs['Vector'], sep.inputs[0])
    hem = mth('MAXIMUM', mth('MAXIMUM', mth('LESS_THAN', sep.outputs[0], 0.022), mth('LESS_THAN', sep.outputs[1], 0.085)), mth('LESS_THAN', sep.outputs[2], 0.05))
    rgb = N('ShaderNodeRGB'); rgb.outputs[0].default_value = (*col(color), 1)
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0; L(rgb.outputs[0], mx.inputs[6]); L(mth('MULTIPLY_ADD', slub, 0.16, 0.9), mx.inputs[7])
    base = mx.outputs[2]; L(base, p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.88; p.inputs['Sheen Weight'].default_value = 0.25; p.inputs['Sheen Roughness'].default_value = 0.5
    p.inputs['Specular IOR Level'].default_value = 0.2
    b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.6; b.inputs['Distance'].default_value = 0.0005; L(slub, b.inputs['Height']); L(b.outputs['Normal'], p.inputs['Normal'])
    tl = N('ShaderNodeBsdfTranslucent'); wm = N('ShaderNodeMix'); wm.data_type = 'RGBA'; wm.blend_type = 'MULTIPLY'; wm.inputs[0].default_value = 1.0; L(base, wm.inputs[6]); wm.inputs[7].default_value = (1.0, 0.95, 0.86, 1)
    L(wm.outputs[2], tl.inputs['Color'])                                                                    # light coming through linen is a little warmer
    m1 = N('ShaderNodeMixShader'); L(p.outputs[0], m1.inputs[1]); L(tl.outputs[0], m1.inputs[2])
    if sheer:
        L(mth('MULTIPLY_ADD', hem, -0.18, 0.56), m1.inputs[0])                                             # translucency (a bit less in the doubled hems)
        lw = N('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
        t = mth('MULTIPLY', mth('POWER', mth('SUBTRACT', 1.0, lw.outputs['Facing'], clamp=True), 1.5), 0.46)       # openness of the weave seen face-on
        t = mth('MULTIPLY', t, mth('MULTIPLY_ADD', slub, -0.6, 1.0, clamp=True)); t = mth('MULTIPLY', t, mth('MULTIPLY_ADD', hem, -0.62, 1.0))
        tr = N('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (1, 0.99, 0.97, 1); m2 = N('ShaderNodeMixShader'); L(t, m2.inputs[0]); L(m1.outputs[0], m2.inputs[1]); L(tr.outputs[0], m2.inputs[2])
        L(m2.outputs[0], out.inputs['Surface'])
    else:
        m1.inputs[0].default_value = 0.16; L(m1.outputs[0], out.inputs['Surface'])
    try: m.use_transparent_shadow = True
    except Exception: pass
    return m
def _lathe_x(prof, nseg=20):
    """revolve the profile [(x, r), ...] about the X axis -> (verts, faces); closed with centre vertices where r reaches 0"""
    prof = np.asarray(prof, np.float64); a = np.linspace(0, 2 * np.pi, nseg, endpoint=False)
    v = np.stack([np.repeat(prof[:, 0], nseg), (prof[:, 1][:, None] * np.cos(a)[None, :]).ravel(), (prof[:, 1][:, None] * np.sin(a)[None, :]).ravel()], -1)
    return v, _grid_faces(len(prof), nseg, wrap_c=True)
def _curtain_panel(x0, x1, z_top, z_bot, rng, lam, fullness, cols_half, rows, free, ylim=(0.085, 0.085)):
    """one hanging panel between x0 and x1: S-folds pinned by a ring at every half wave, relaxing into looser, irregular folds further down.
    free: -1 / +1 = which end is the free (leading) edge, 0 = none.  ylim = (front, back): soft limits of the fold depth towards -Y / +Y.
    returns P (rows+1, cols, 3), UV (metres on the cloth), HEM, ring x positions"""
    Wst = x1 - x0; m = max(2, int(round(2 * Wst / lam))); gaps = rng.uniform(0.62, 1.45, m); gaps *= Wst / gaps.sum(); Xk = x0 + np.concatenate([[0.0], np.cumsum(gaps)])
    ell = fullness * Wst / m; dk = 0.45 * np.sqrt(np.maximum(ell ** 2 - gaps ** 2, (0.3 * ell) ** 2))            # cloth between two rings is constant: closer rings -> deeper fold
    nc = m * cols_half + 1; q = np.arange(nc) / cols_half; k = np.minimum(q.astype(int), m - 1); tau = q - k; phi = np.pi * q; s0 = rng.choice([-1.0, 1.0])
    kk = np.arange(m + 1, dtype=np.float64); drift = 0.017 * _wave1(kk, rng, 9.0) + 0.006 * rng.standard_normal(m + 1)
    if free: drift += free * 0.02 * rng.uniform(-0.6, 1.0) * _sstep(m - 4, m, kk if free > 0 else m - kk)         # the leading edge hangs where it likes
    db = dk * rng.uniform(0.7, 1.5, m); Db = np.interp(q, np.arange(m) + 0.5, db)                               # depth of the relaxed folds lower down
    xt = Xk[k] + gaps[k] * (tau - 0.55 * np.sin(2 * np.pi * tau) / (2 * np.pi)); yt = s0 * np.sign(np.sin(phi)) * dk[k] * np.abs(np.sin(phi)) ** 0.85
    xb = np.interp(q, kk, Xk + drift) - 0.3 * gaps[k] * np.sin(2 * phi) / (2 * np.pi); yb = s0 * Db * np.sin(phi) + 0.012 * _wave1(q, rng, 14.0)
    zn = (np.arange(rows + 1) / rows) ** 1.45; e = (1 - np.exp(-zn / 0.17)) / (1 - math.exp(-1 / 0.17))            # how far the fold has relaxed at each row
    foldn = 1 + 0.2 * np.repeat(_vnoise((rows + 1, m), (3, m / 1.5), rng, 2), cols_half, 1)[:, :nc - 1]; foldn = np.concatenate([foldn, foldn[:, -1:]], 1)
    foldn = foldn * (1 + 0.18 * zn[:, None] ** 3)                                                                 # folds open a little towards the hem
    X = xt[None, :] + (xb - xt)[None, :] * e[:, None] + 0.004 * _vnoise((rows + 1, nc), (3, m / 3), rng, 1) * e[:, None]
    Y = (yt[None, :] + (yb - yt)[None, :] * e[:, None]) * foldn
    Y = np.where(Y > 0, ylim[1] * np.tanh(Y / ylim[1]), ylim[0] * np.tanh(Y / ylim[0]))                           # folds stay clear of the wall behind / within reach in front
    zt = z_top - 0.006 * np.abs(np.sin(phi)) ** 1.4 * (gaps[k] / gaps.mean()); zb = z_bot + 0.003 * (1 + _wave1(q, rng, 7.0)).clip(0, 2)   # header sags between rings, hem not dead level
    Z = zt[None, :] + (zb - zt)[None, :] * zn[:, None]
    u = ell * q; UV = np.stack([np.broadcast_to(u[None, :], Z.shape), Z], -1)
    HEM = np.stack([np.broadcast_to(np.minimum(u, u[-1] - u)[None, :], Z.shape), Z - zb[None, :], zt[None, :] - Z], -1)
    return np.stack([X, Y, Z], -1), UV, HEM, Xk
def make_curtain(name, width, height=2.55, color='#f4eee2', sheer=True, side='both', gather=0.3, wall_gap=0.10, seed=None):
    """Curtain on a brass rod.  Origin on the floor under the rod centre, rod along X at z=height (length width+0.2, ball finials beyond that),
    front towards -Y, wall/window at +Y: the brackets reach back to y = +wall_gap, so place the root wall_gap in front of the wall face.
    The cloth hangs from brass rings to 1 cm above z=0 in deep irregular folds that reach about 7 cm in front of the rod (-Y) and stay at
    least 2 cm clear of the wall plane y = +wall_gap behind it.
    side: 'both' = two stacks, each covering gather*width of the opening at its end; 'left' (-X) / 'right' (+X) = a single, fuller stack;
          'closed' = two panels drawn across the full width, meeting in the middle.
    sheer=True: light linen voile that lets daylight through softly (Principled + Translucent + Transparent mix; give Cycles >= 12 transparent
    bounces); sheer=False: opaque cotton-linen drape of the same colour.
    root['dims'] = (width+0.35, depth from the front of the folds to the wall plane, height+0.026); root['wall_gap'], root['side']."""
    W, Hh, wall_gap = float(width), float(height), float(max(wall_gap, 0.04)); rng = np.random.default_rng(_seed('curtain', name) if seed is None else seed); root = new_root(name); brass = _brass()
    rr = 0.011; z_top = Hh - 0.046; z_bot = 0.01; g = float(np.clip(gather, 0.08, 0.5)); parts = []
    # ---- panels
    if side == 'both': spans = [(-W / 2 - 0.05, -W / 2 + g * W, +1), (W / 2 - g * W, W / 2 + 0.05, -1)]; lam, full = 0.108, 2.0
    elif side == 'left': spans = [(-W / 2 - 0.05, -W / 2 + g * W, +1)]; lam, full = 0.1, 2.5
    elif side == 'right': spans = [(W / 2 - g * W, W / 2 + 0.05, -1)]; lam, full = 0.1, 2.5
    elif side == 'closed': spans = [(-W / 2 - 0.05, -0.004, +1), (0.004, W / 2 + 0.05, -1)]; lam, full = 0.165, 1.55
    else: raise ValueError("side must be 'both', 'left', 'right' or 'closed'")
    if not sheer: lam *= 1.15
    halfwaves = sum(max(2, int(round(2 * (b - a) / lam))) for a, b, _ in spans); rows, ch = 30, 8
    while halfwaves * ch * rows > 9200 and rows > 20: rows -= 2
    while halfwaves * ch * rows > 9200 and ch > 5: ch -= 1
    mfab = _curtain_mat(color, sheer); ring_x = []; ylim = (0.085, float(np.clip(wall_gap - 0.022, 0.03, 0.085))); y_front = 0.0
    for i, (a, b, free) in enumerate(spans):
        P3, UV, HEM, Xk = _curtain_panel(a, b, z_top, z_bot, rng, lam, full, ch, rows, free, ylim); ring_x += list(Xk); y_front = min(y_front, float(P3[..., 1].min()))
        o = _mesh(f'{name}_cloth{i}', P3.reshape(-1, 3), _grid_faces(P3.shape[0], P3.shape[1], flip=True), uvs=UV.reshape(-1, 2), material=mfab, vcols={'hem': HEM.reshape(-1, 3)}); parts.append(o)
    # ---- rod, finials, brackets
    Lr = W + 0.2; parts.append(cyl(name + '_rod', rr, Lr, (0, 0, Hh), brass, segments=20, axis='X'))
    prof = [(0.0, 0.0), (0.0, 0.0145), (0.004, 0.0155), (0.012, 0.0155), (0.016, 0.0125), (0.021, 0.0085), (0.027, 0.011), (0.033, 0.018), (0.042, 0.0225), (0.052, 0.0225), (0.061, 0.018), (0.067, 0.011), (0.071, 0.006), (0.076, 0.0055), (0.079, 0.0)]
    for sgn in (-1, 1):
        v, f = _lathe_x(prof, 20); v[:, 0] = sgn * (Lr / 2 - 0.004 + v[:, 0]); v[:, 2] += Hh; fin = _weld(_mesh(f'{name}_finial{sgn}', v, f, material=brass)); smooth(fin, 50); parts.append(fin)
    bx = [-(W / 2 + 0.075), W / 2 + 0.075] + ([0.0] if Lr > 2.4 else [])
    for i, x in enumerate(bx):
        parts.append(cyl(f'{name}_bracket{i}_cup', rr + 0.0045, 0.018, (x, 0, Hh), brass, segments=20, bevel=0.0015, axis='X'))
        parts.append(cyl(f'{name}_bracket{i}_arm', 0.0055, wall_gap, (x, wall_gap / 2, Hh), brass, segments=12, axis='Y'))
        parts.append(cyl(f'{name}_bracket{i}_plate', 0.026, 0.006, (x, wall_gap - 0.003, Hh), brass, segments=24, bevel=0.0015, axis='Y'))
    # ---- rings with clips (one mesh)
    Rr, rt = 0.0185, 0.0022; nmaj, nmin = (14, 6) if len(ring_x) <= 40 else (12, 5); A, B = np.meshgrid(np.linspace(0, 2 * np.pi, nmaj, endpoint=False), np.linspace(0, 2 * np.pi, nmin, endpoint=False), indexing='ij')
    loc = np.stack([rt * np.sin(B), (Rr + rt * np.cos(B)) * np.cos(A), (Rr + rt * np.cos(B)) * np.sin(A)], -1).reshape(-1, 3); zc = Hh + rr - (Rr - rt)
    ii, jj = np.meshgrid(np.arange(nmaj), np.arange(nmin), indexing='ij'); q = lambda i, j: (i % nmaj) * nmin + (j % nmin)
    fr = np.stack([q(ii, jj), q(ii + 1, jj), q(ii + 1, jj + 1), q(ii, jj + 1)], -1).reshape(-1, 4); V_, F_ = [], []; off = 0
    cv = np.array([[-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1], [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]], np.float64); cf = np.array([[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])
    for x in ring_x:
        yaw = rng.normal(0, 0.16); c_, s_ = math.cos(yaw), math.sin(yaw); v = loc @ np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]]) + np.array([x, 0, zc]); V_.append(v); F_.append(fr + off); off += len(v)
        for half, ctr in (((0.0011, 0.0011, 0.011), (x, 0, zc - Rr - 0.009)), ((0.0035, 0.0028, 0.007), (x, 0, z_top - 0.003))):            # stem and clip
            V_.append(cv * np.array(half) + np.array(ctr)); F_.append(cf + off); off += 8
    parts.append(_mesh(name + '_rings', np.concatenate(V_), np.concatenate(F_), material=brass, sharp_angle=40))
    adopt(root, *parts); root['dims'] = (W + 0.35, wall_gap - y_front, Hh + 0.026); root['wall_gap'] = wall_gap; root['side'] = side
    return root

# ================================================================================================ demo
def _demo(which='all'):
    """builds the demo scenes and writes S/assets/thumbs/proc_soft*.jpg; which = 'all' | 'set' | 'rugs' | 'pouf' | 'cushion' | 'curtain' | 'curtain2'"""
    out = []
    def place(o, x, y=0.0, rz=0.0): o.location = (x, y, 0); o.rotation_euler = (0, 0, math.radians(rz)); return o
    if which in ('all', 'set'):          # everything together: two rugs, poufs, cushions, bolster under a 3 m sheer curtain
        reset_scene()
        objs = [place(make_curtain('demo_curtain', 3.0), 0, 1.25), place(make_rug('demo_rug_dhurrie', 1.5, 2.2, 'dhurrie'), -0.85, -0.25), place(make_rug('demo_rug_kilim', 1.4, 2.0, 'kilim'), 0.9, -0.3),
                place(make_pouf('demo_pouf_round', 0.22, 0.38, '#c17a58', 'round'), -1.0, 0.25), place(make_pouf('demo_pouf_drum', 0.20, 0.36, '#8f9c7c', 'drum'), -0.45, 0.55),
                place(make_cushion('demo_cushion_plain', 0.45, 0.45, '#cb9a3f'), 0.45, 0.35, 8), place(make_cushion('demo_cushion_block', 0.45, 0.45, '#f1eadb', 'block'), 0.95, 0.4, -6),
                place(make_cushion('demo_cushion_stripe', 0.5, 0.32, '#2a6a6c', 'stripe'), 1.38, 0.1, -20), place(make_bolster('demo_bolster', 0.6, 0.09, '#7a2e3a'), 0.75, -0.25, 12)]
        out.append(thumb(objs, 'proc_soft'))
    if which in ('all', 'rugs'):
        reset_scene()             # all five patterns: three portrait rugs behind, two landscape ones in front (stripes always run across the short side)
        objs = [place(make_rug('demo_rug_' + p, 1.2, 1.8, p), (i - 1) * 1.45, 0.95) for i, p in enumerate(RUG_PATTERNS[:3])]
        objs += [place(make_rug('demo_rug_' + p, 1.8, 1.2, p), (i - 0.5) * 2.15, -0.85) for i, p in enumerate(RUG_PATTERNS[3:])]
        out.append(thumb(objs, 'proc_soft_rugs', views=('persp', 'top')))
    if which in ('all', 'pouf'):
        reset_scene(); objs = [place(make_pouf('demo_pouf_round', 0.22, 0.38, '#c17a58', 'round'), -0.27), place(make_pouf('demo_pouf_drum', 0.22, 0.38, '#8f9c7c', 'drum'), 0.27)]; out.append(thumb(objs, 'proc_soft_pouf'))
    if which in ('all', 'cushion'):
        reset_scene()
        objs = [place(make_cushion('demo_cushion_plain', 0.45, 0.45, '#cb9a3f'), -0.5, 0.12), place(make_cushion('demo_cushion_block', 0.45, 0.45, '#f1eadb', 'block'), 0.0, 0.14),
                place(make_cushion('demo_cushion_stripe', 0.5, 0.32, '#2a6a6c', 'stripe'), 0.52, 0.12), place(make_bolster('demo_bolster', 0.6, 0.09, '#7a2e3a'), 0.0, -0.22)]
        out.append(thumb(objs, 'proc_soft_cushion'))
    if which in ('all', 'curtain'):
        reset_scene(); out.append(thumb([make_curtain('demo_curtain_both', 3.0)], 'proc_soft_curtain', views=('front', 'persp')))
    if which in ('all', 'curtain2'):
        reset_scene()
        objs = [place(make_curtain('demo_curtain_closed', 1.8, side='closed'), 0), place(make_curtain('demo_curtain_left', 1.6, color='#c17a58', sheer=False, side='left'), 2.3)]
        out.append(thumb(objs, 'proc_soft_curtain2', views=('front', 'persp')))
    return out

if __name__ == '__main__':
    _demo(sys.argv[1] if len(sys.argv) > 1 else 'all')
