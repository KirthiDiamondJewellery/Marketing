"""Tables and case furniture built procedurally (see common.py for the module CONTRACT).  FRONT = -Y (drawer / door fronts face -Y).

    make_table(name, width, depth, height=0.76, style='dining', wood='#8a5a33')            'dining' | 'desk' | 'side'
    make_round_table(name, radius=0.44, height=0.4, style='marble', wood='#8a5a33')       'marble' | 'brass_tray' | 'teak_drum' | 'cane'
    make_console(name, width, depth=0.4, height=0.82, style='antique', wood='#4a2c1a')    'antique' | 'cane' | 'modern' | 'open'
    make_nightstand(name, width=0.42, depth=0.42, height=0.55, style='teak', wood='#8a5a33')   'teak' | 'oak' | 'cane'
    make_counter(name, width, depth=0.6, height=0.88, color='#e7e2d6', top='#d9d4c8', sink=False)
    surface(slot)                                                                      texture-set id for a slot of assets/manifest_surfaces.json (or None)

Everything is metres, Z up, standing on z=0, footprint centred on the origin; each piece is ONE mesh object (several material slots)
parented to a root Empty with root['dims'] = (w, d, h).

How it is made to look real
- every part (plank, rail, stile, leg ...) is its own softly bevelled solid with weighted normals, so highlights roll over the edges;
- wood parts carry UVs in METRES with the grain running along the length of the part, wrapped continuously around the part, with a random
  offset per part (no two boards show the same figure) and a per-corner attribute 'cg' (R = board-to-board shade, G = end-grain flag) that
  the wood material uses to darken / roughen end grain and eased edges;
- the wood material samples a scanned veneer (manifest slots wood_teak_dark / wood_teak / wood_oak_light, else a scan already on disk,
  else a generated grain image), normalised so that its mean colour is exactly the requested `wood` colour, satin roughness + thin coat;
- cane webbing, white marble and the fallback wood grain are generated with numpy/PIL into S/assets/gen/casegoods (cached).
"""
import bpy, bmesh, math, os, sys, json, hashlib, random
import numpy as np
from mathutils import Vector, Matrix

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)
from common import col, mat, pbr, add_bump, box, cyl, smooth, finish, new_root, adopt, thumb, reset_scene, obj_from_bm, P, S, ASSETS

GEN = os.path.join(ASSETS, 'gen', 'casegoods')
_GEN_VERSION = 2                      # bump to invalidate the cached generated images
TAU = 2 * math.pi

# ================================================================================================ small helpers
def _clamp(x, a, b): return a if x < a else b if x > b else x
def _lerp(a, b, t): return a + (b - a) * t
def _seed(*parts): return int(hashlib.md5(repr(parts).encode()).hexdigest()[:8], 16)
def _srgb(c):
    """'#rrggbb' or linear (r,g,b) -> sRGB floats"""
    if isinstance(c, str):
        h = c.lstrip('#'); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return tuple((v * 12.92 if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055) for v in c[:3])
def _key(c): return ''.join('%02x' % int(round(_clamp(v, 0, 1) * 255)) for v in _srgb(c))
def _lum(c): r, g, b = col(c); return 0.2126 * r + 0.7152 * g + 0.0722 * b
def _scale_col(c, f): return tuple(_clamp(v * f, 0, 1) for v in col(c))
def _N(nt, kind, **props):
    n = nt.nodes.new(kind)
    for k, v in props.items(): setattr(n, k, v)
    return n
def _math(nt, op, a, b=None, c=None, clamp=False):
    """math node; a/b/c are sockets or floats"""
    n = _N(nt, 'ShaderNodeMath', operation=op, use_clamp=clamp)
    for i, v in enumerate((a, b, c)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: nt.links.new(v, n.inputs[i])
    return n.outputs[0]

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
            if isinstance(d, dict) and isinstance(d.get('entries'), list): d = d['entries']
            for k in ('slots', 'surfaces', 'materials'):
                if isinstance(d, dict) and isinstance(d.get(k), (dict, list)): d = d[k]; break
            items = d.items() if isinstance(d, dict) else [((e.get('slot') or e.get('name')), e) for e in d if isinstance(e, dict)]
            for k, v in items:
                if isinstance(v, (list, tuple)): v = next((x for x in v if isinstance(x, (str, dict))), None)
                if isinstance(v, str): v = {'id': v}
                if not isinstance(v, dict) or not isinstance(k, str): continue
                if v.get('verified', True) is False or v.get('rejected'): continue
                tid = next((v[x] for x in ('id', 'tex', 'tex_id', 'texture', 'texture_id', 'ph_id', 'asset') if isinstance(v.get(x), str)), None)
                if not tid: continue
                if k in slots and (slots[k].get('recommended') or not v.get('recommended')): continue      # keep the recommended / first entry
                slots[k] = dict(v, id=tid)
        except Exception: slots = {}
        _MAN.update(mtime=mt, slots=slots)
    return _MAN['slots']
def _texset(tex_id):
    try:
        maps = json.load(open(os.path.join(ASSETS, 'tex', tex_id, 'maps.json')))
        return {k: v for k, v in maps.items() if isinstance(v, str) and os.path.exists(v)}
    except Exception: return {}
def surface(slot):
    """Poly Haven texture-set id chosen for a surface slot ('wood_teak', 'stone_quartz', 'metal_brass', ...) in S/assets/manifest_surfaces.json,
    or None when the manifest, the slot or the downloaded set (S/assets/tex/<id>/maps.json) is missing -> callers fall back."""
    e = _manifest().get(slot)
    return e['id'] if e and _texset(e['id']).get('Diffuse') else None
_PH_CAT = {}
def _tex_words(tex_id):
    """lower-case id + catalogue name / tags / categories of a texture set (used to reject unsuitable scans, e.g. floor planks on furniture)"""
    if not _PH_CAT:
        try: _PH_CAT.update(json.load(open(os.path.join(ASSETS, 'ph_textures.json'))))
        except Exception: _PH_CAT['_'] = {}
    e = _PH_CAT.get(tex_id) or {}
    return ' '.join([tex_id, str(e.get('name', ''))] + list(e.get('tags') or []) + list(e.get('categories') or [])).lower()
def _surface_ok(slot, need=(), avoid=()):
    """surface(slot) unless its catalogue words miss every `need` word or contain an `avoid` word"""
    tid = surface(slot)
    if not tid: return None
    w = _tex_words(tid)
    if (need and not any(n in w for n in need)) or any(a in w for a in avoid): return None
    return tid
def _tex_tile(slot, tex_id, default=1.0):
    """metres covered by one repeat of a scanned set: manifest value, else the catalogue's real-world size"""
    e = _manifest().get(slot) or {}
    if e.get('id') == tex_id:
        for k in ('tile', 'tile_m', 'size_m', 'size'):
            if isinstance(e.get(k), (int, float)) and e[k] > 0: return float(e[k])
    if not _PH_DIMS:
        try: _PH_DIMS.update({k: v.get('dimensions') for k, v in json.load(open(os.path.join(ASSETS, 'ph_textures.json'))).items()})
        except Exception: _PH_DIMS['_'] = None
    d = _PH_DIMS.get(tex_id)
    return float(d[0]) / 1000.0 if d and d[0] else default
_STATS = {}
def _img_stats(path):
    """mean linear colour, mean raw value and grain direction (does the figure run along image X?) of an image file"""
    if path not in _STATS:
        try:
            from PIL import Image
            a = np.asarray(Image.open(path).convert('RGB').resize((256, 256), Image.BOX), np.float32) / 255
            lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
            g = a.mean(axis=2); gx = float(np.abs(np.diff(g, axis=1)).mean()); gy = float(np.abs(np.diff(g, axis=0)).mean())
            _STATS[path] = dict(mean=tuple(float(v) for v in lin.reshape(-1, 3).mean(0)), raw=float(a.mean()), along_u=gx <= gy)
        except Exception: _STATS[path] = dict(mean=(0.3, 0.2, 0.1), raw=0.5, along_u=True)
    return _STATS[path]

# ================================================================================================ generated images (numpy / PIL, cached)
def _fft_noise(N, k0, bw, rng, aniso=None):
    """tileable noise (N x N) in [-1, 1]. band-pass around k0 cycles per tile (bw = band width) or, with aniso=(ku, kv), a low-pass ellipse."""
    f = np.fft.fft2(rng.standard_normal((N, N))); fy = np.fft.fftfreq(N)[:, None] * N; fx = np.fft.fftfreq(N)[None, :] * N
    filt = np.exp(-(fx / aniso[0]) ** 2 - (fy / aniso[1]) ** 2) if aniso else np.exp(-((np.hypot(fx, fy) - k0) / bw) ** 2)
    out = np.real(np.fft.ifft2(f * filt)); out -= out.mean(); return (out / (np.abs(out).max() + 1e-9)).astype(np.float32)
def _save(a, path, mode):
    from PIL import Image
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), mode).save(path + '.tmp.png', compress_level=3); os.replace(path + '.tmp.png', path)
def _gen_paths(stem): p = os.path.join(GEN, '%s_v%d' % (stem, _GEN_VERSION)); return p + '.png', p + '_h.png'
def _regen(*paths): return bool(os.environ.get('CASEGOODS_REGEN')) or not all(os.path.exists(p) for p in paths)

def _gen_wood():
    """fallback plain-sawn grain (figure along image X, periodic along X): neutral warm colour map + height map"""
    pc, ph = _gen_paths('wood_grain')
    if not _regen(pc, ph): return pc, ph
    N = 1024; rng = np.random.default_rng(7); u = (np.arange(N) + 0.5) / N
    def per(k):
        out = np.zeros(N, np.float32)
        for m in range(1, k + 1): out += rng.normal() / m * np.sin(TAU * (m * u + rng.random()))
        return out
    V = u[:, None]
    pith = (0.5 + 0.22 * per(3))[None, :]; depth = (0.11 + 0.035 * per(2))[None, :]
    d = np.sqrt((V - pith) ** 2 + depth ** 2) + 0.010 * _fft_noise(N, 0, 0, rng, aniso=(3, 14)) + 0.003 * _fft_noise(N, 0, 0, rng, aniso=(6, 60))
    rings = d * 30.0; phs = rings - np.floor(rings); late = phs ** 2.6
    fibre = _fft_noise(N, 0, 0, rng, aniso=(5, 260)); pores = np.clip(_fft_noise(N, 0, 0, rng, aniso=(22, 400)) - 0.45, 0, 1) * 1.8
    blotch = _fft_noise(N, 0, 0, rng, aniso=(2, 5))
    val = 0.80 - 0.26 * late + 0.045 * fibre - 0.10 * pores + 0.04 * blotch
    rgb = np.stack([val, val * (0.80 + 0.04 * late), val * (0.58 + 0.06 * late)], axis=-1)
    _save(rgb, pc, 'RGB'); _save(0.6 - 0.35 * late + 0.12 * fibre - 0.25 * pores, ph, 'L'); return pc, ph

def _gen_marble():
    """white (Makrana-like) marble with soft grey veining: colour map only, tileable"""
    pc, _ = _gen_paths('marble_white')
    if not _regen(pc): return pc
    N = 1024; rng = np.random.default_rng(11)
    u = (np.arange(N) + 0.5) / N; U, V = np.meshgrid(u, u)
    lo1, lo2, mid, fine = _fft_noise(N, 2.5, 1.6, rng), _fft_noise(N, 3.5, 2.0, rng), _fft_noise(N, 9, 5, rng), _fft_noise(N, 40, 30, rng)
    w = 2.0 * (U * 0.62 + V * 0.78) + 0.55 * lo1 + 0.16 * mid + 0.03 * fine                        # warped ramp -> long, roughly parallel veins
    w2 = 3.0 * (U * 0.90 - V * 0.43) + 0.60 * lo2 + 0.22 * mid + 0.05 * fine
    veins = np.exp(-(np.sin(math.pi * w) / 0.055) ** 2) * np.clip(0.35 + 0.9 * lo2, 0, 1) ** 1.5 + 0.5 * np.exp(-(np.sin(math.pi * w2) / 0.035) ** 2) * np.clip(0.25 + lo1, 0, 1) ** 1.5
    halo = np.exp(-(np.sin(math.pi * w) / 0.35) ** 2) * np.clip(0.35 + 0.9 * lo2, 0, 1)
    cloud = np.clip(0.5 + 0.5 * _fft_noise(N, 1.5, 1.5, rng), 0, 1)
    g = 0.955 - 0.26 * np.clip(veins, 0, 1.2) - 0.05 * halo - 0.03 * cloud + 0.008 * fine
    rgb = np.stack([g * (1.0 - 0.02 * veins), g * (1.0 - 0.008 * veins), g * (0.985 + 0.02 * veins)], axis=-1)
    _save(rgb, pc, 'RGB'); return pc

CANE_PITCH = 0.0127                   # half-inch open cane webbing
_CANE_CELLS = 16
def _gen_cane():
    """classic six-way cane webbing (doubled horizontal + vertical strands, single diagonals, octagonal holes): colour + height, tileable.
    One tile = _CANE_CELLS x _CANE_CELLS cells of CANE_PITCH."""
    pc, ph = _gen_paths('cane_web')
    if not _regen(pc, ph): return pc, ph
    N = 1024; rng = np.random.default_rng(3); c = (np.arange(N) + 0.5) / N * _CANE_CELLS; X, Y = np.meshgrid(c, c)
    def fr(t): return np.abs((t + 0.5) % 1.0 - 0.5)
    col_img = np.zeros((N, N, 3), np.float32) + np.array([0.035, 0.026, 0.018], np.float32)          # holes: the dark inside of the cabinet
    hgt = np.zeros((N, N), np.float32)
    straw = np.array([0.80, 0.63, 0.40], np.float32)
    fib_x = _fft_noise(N, 0, 0, rng, aniso=(10, 220)); fib_y = fib_x.T; fib_d = _fft_noise(N, 60, 40, rng)
    def lay(dist, hw, idx, level, fib):
        """one strand family: dist = distance to the strand centre line (cells), hw = half width, idx = integer strand id for colour variation"""
        nonlocal col_img, hgt
        m = np.clip((hw - dist) / 0.012, 0, 1)                                                      # anti-aliased coverage
        prof = np.sqrt(np.clip(1 - (dist / hw) ** 2, 0, 1))                                         # rounded strand cross-section
        tone = 0.86 + 0.14 * np.sin(idx * 12.9898 + level * 5.0) * 0.5 + 0.07 * np.sin(idx * 78.233)   # strand-to-strand colour variation
        shade = (0.62 + 0.38 * prof) * (tone + 0.05 * fib)
        col_img = col_img * (1 - m[..., None]) + (straw[None, None, :] * shade[..., None]) * m[..., None]
        hgt = hgt * (1 - m) + (level + 0.18 * prof) * m
    o, hw = 0.115, 0.062
    for s in (-1, 1):                                                                               # vertical pairs (lowest)
        t = X + s * o; lay(fr(t), hw, np.round(t) * 2 + s, 0.30, fib_y)
    for s in (-1, 1):                                                                               # horizontal pairs
        t = Y + s * o; lay(fr(t), hw, np.round(t) * 2 + s + 100, 0.52, fib_x)
    t = X - Y - 0.5; lay(fr(t) / math.sqrt(2), 0.050, np.round(t) + 300, 0.70, fib_d)                # diagonals cut the hole corners -> octagons
    t = X + Y - 0.5; lay(fr(t) / math.sqrt(2), 0.050, np.round(t) + 500, 0.82, fib_d)
    _save(col_img, pc, 'RGB'); _save(hgt, ph, 'L'); return pc, ph

# ================================================================================================ materials
def _img_node(nt, path, cs, vec=None):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True); t.image.colorspace_settings.name = cs
    if vec is not None: nt.links.new(vec, t.inputs['Vector'])
    return t
def _uv_vec(nt, tile, rot90=False, tile_v=None):
    """UV (metres) -> texture space of a tile of `tile` metres; rot90 swaps the axes (image whose grain runs along V)"""
    uv = _N(nt, 'ShaderNodeUVMap'); mp = _N(nt, 'ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / tile, 1 / (tile_v or tile), 1); mp.inputs['Rotation'].default_value = (0, 0, math.radians(90) if rot90 else 0)
    nt.links.new(uv.outputs['UV'], mp.inputs['Vector']); return mp.outputs['Vector']

_WOOD_SLOTS = (('wood_teak_dark', 0.07), ('wood_teak', 0.24), ('wood_oak_light', 9.0))
_WOOD_DISK = {'wood_teak_dark': ('rosewood_veneer1', 'teak_veneer', 'walnut_veneer'), 'wood_teak': ('teak_veneer', 'walnut_veneer', 'oak_veneer_01'),
              'wood_oak_light': ('oak_veneer_01', 'oak_veneer_03', 'teak_veneer')}
_WOOD_FINISH = {'wood_teak_dark': (0.40, 0.14, 1.0), 'wood_teak': (0.44, 0.07, 0.9), 'wood_oak_light': (0.52, 0.0, 0.62)}      # (mean roughness, coat weight, figure contrast)
def _wood_slot(wood):
    L = _lum(wood)
    return next(s for s, lim in _WOOD_SLOTS if L < lim)
def _wood_source(slot):
    """(tex_id or None, maps dict, tile metres)"""
    tid = _surface_ok(slot, avoid=('plank', 'floor', 'laminate', 'parquet', 'tile'))       # a scan with board seams would fight the modelled parts
    if not tid: tid = next((t for t in _WOOD_DISK[slot] if _texset(t).get('Diffuse')), None)
    if tid: return tid, _texset(tid), _tex_tile(slot, tid, 1.0)
    pc, ph = _gen_wood(); return None, {'Diffuse': pc, 'Height': ph}, 0.9
def _wood_mat(wood='#8a5a33', dark=1.0):
    """Wood for kit-built parts: UV-mapped scanned veneer (grain along U) tinted so that its MEAN colour is `wood` (x dark), with the
    per-corner attribute 'cg' (R = shade, G = end grain) darkening / roughening end grain and eased edges. Satin finish."""
    slot = _wood_slot(wood); tid, maps, tile = _wood_source(slot)
    name = 'cg_wood_%s_%s%s' % (_key(wood), tid or 'gen', '' if dark == 1.0 else '_d%02d' % int(dark * 100))
    m = bpy.data.materials.get(name)
    if m: return m
    rough, coat, contrast = _WOOD_FINISH[slot]
    m = mat(name, wood, rough=rough); nt = m.node_tree; p = P(m); L = nt.links.new
    st = _img_stats(maps['Diffuse']); vec = _uv_vec(nt, tile, rot90=not st['along_u'])
    d = _img_node(nt, maps['Diffuse'], 'sRGB', vec); dcol = d.outputs['Color']
    if contrast < 0.999:                                                       # calm a loud figure: pull the scan towards its own mean colour
        cm = _N(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MIX'); cm.inputs[0].default_value = contrast; cm.inputs[6].default_value = (*st['mean'], 1); L(dcol, cm.inputs[7]); dcol = cm.outputs[2]
    target = col(wood); tint = tuple(_clamp(dark * t / max(mn, 1e-3), 0.02, 6.0) for t, mn in zip(target, st['mean']))
    mx = _N(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mx.inputs[0].default_value = 1.0; L(dcol, mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1)
    at = _N(nt, 'ShaderNodeAttribute', attribute_name='cg'); sep = _N(nt, 'ShaderNodeSeparateColor'); L(at.outputs['Color'], sep.inputs[0])
    sc = _N(nt, 'ShaderNodeVectorMath', operation='SCALE'); L(mx.outputs[2], sc.inputs[0]); L(sep.outputs[0], sc.inputs[3]); L(sc.outputs[0], p.inputs['Base Color'])
    if 'Rough' in maps:
        r = _img_node(nt, maps['Rough'], 'Non-Color', vec); k = 0.55; base = rough - k * _img_stats(maps['Rough'])['raw']
        rr = _math(nt, 'MULTIPLY_ADD', r.outputs['Color'], k, base)
    else: rr = None
    endr = _math(nt, 'MULTIPLY_ADD', sep.outputs[1], 0.22, rough if rr is None else 0.0)
    L(_math(nt, 'ADD', endr, rr, clamp=True) if rr is not None else endr, p.inputs['Roughness'])
    if 'nor_gl' in maps:
        n = _img_node(nt, maps['nor_gl'], 'Non-Color', vec); nm = _N(nt, 'ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.7
        L(n.outputs['Color'], nm.inputs['Color']); L(nm.outputs['Normal'], p.inputs['Normal'])
    elif 'Height' in maps:
        h = _img_node(nt, maps['Height'], 'Non-Color', vec); b = _N(nt, 'ShaderNodeBump'); b.inputs['Strength'].default_value = 0.35; b.inputs['Distance'].default_value = 0.0006
        L(h.outputs['Color'], b.inputs['Height']); L(b.outputs['Normal'], p.inputs['Normal'])
    p.inputs['Coat Weight'].default_value = coat; p.inputs['Coat Roughness'].default_value = 0.3; p.inputs['Specular IOR Level'].default_value = 0.42
    m['cg_tile'] = tile; return m

def _brass(kind='satin'):
    """'satin' (pulls, studs, rods), 'hammered' (tray), 'dark' (aged ferrules). Scanned set when the manifest has metal_brass, else procedural."""
    name = 'cg_brass_' + kind; m = bpy.data.materials.get(name)
    if m: return m
    tid = _surface_ok('metal_brass', need=('brass', 'gold', 'bronze'))
    if tid and kind != 'hammered':
        m = pbr(name, tid, tile=_tex_tile('metal_brass', tid, 0.5)); p = P(m)
        if not p.inputs['Metallic'].links: p.inputs['Metallic'].default_value = 1.0
        return m
    base = {'satin': '#c9a04e', 'hammered': '#cda552', 'dark': '#9c7a3a'}.get(kind, '#c9a04e')
    m = mat(name, base, rough=0.3, metallic=1.0); nt = m.node_tree; p = P(m); L = nt.links.new
    tc = _N(nt, 'ShaderNodeTexCoord'); n = _N(nt, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 55; n.inputs['Detail'].default_value = 5; L(tc.outputs['Object'], n.inputs['Vector'])
    lo, hi = {'satin': (0.20, 0.42), 'hammered': (0.16, 0.36), 'dark': (0.32, 0.55)}.get(kind, (0.2, 0.42))
    L(_math(nt, 'MULTIPLY_ADD', n.outputs[0], hi - lo, lo, clamp=True), p.inputs['Roughness'])
    b = _N(nt, 'ShaderNodeBump'); b.inputs['Strength'].default_value = 0.06; b.inputs['Distance'].default_value = 0.0004
    n2 = _N(nt, 'ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 900; n2.inputs['Detail'].default_value = 2; L(tc.outputs['Object'], n2.inputs['Vector']); L(n2.outputs[0], b.inputs['Height'])
    if kind == 'hammered':
        v = _N(nt, 'ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 62; v.inputs['Randomness'].default_value = 0.85; L(tc.outputs['Object'], v.inputs['Vector'])
        dimple = _math(nt, 'POWER', _math(nt, 'MULTIPLY', v.outputs['Distance'], 1.6, clamp=True), 2.0)
        b2 = _N(nt, 'ShaderNodeBump'); b2.inputs['Strength'].default_value = 0.55; b2.inputs['Distance'].default_value = 0.0012
        L(dimple, b2.inputs['Height']); L(b.outputs['Normal'], b2.inputs['Normal']); L(b2.outputs['Normal'], p.inputs['Normal'])
    else: L(b.outputs['Normal'], p.inputs['Normal'])
    return m

def _marble():
    name = 'cg_marble_white'; m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, '#f0eeea', rough=0.16); nt = m.node_tree; p = P(m)
    d = _img_node(nt, _gen_marble(), 'sRGB', _uv_vec(nt, 1.25)); nt.links.new(d.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Coat Weight'].default_value = 0.25; p.inputs['Coat Roughness'].default_value = 0.06
    try: p.inputs['Subsurface Weight'].default_value = 0.08; p.inputs['Subsurface Radius'].default_value = (0.012, 0.011, 0.009); p.inputs['Subsurface Scale'].default_value = 1.0
    except Exception: pass
    return m

def _cane(tone='#d9b77e'):
    """woven cane webbing (generated colour + bump, UV in metres)"""
    name = 'cg_cane_' + _key(tone); m = bpy.data.materials.get(name)
    if m: return m
    pc, ph = _gen_cane(); m = mat(name, tone, rough=0.48); nt = m.node_tree; p = P(m); L = nt.links.new
    vec = _uv_vec(nt, CANE_PITCH * _CANE_CELLS); d = _img_node(nt, pc, 'sRGB', vec)
    st = _img_stats(pc); t = col(tone); straw = (0.80 ** 2.2, 0.63 ** 2.2, 0.40 ** 2.2); tint = tuple(_clamp(a / b, 0.2, 3) for a, b in zip(t, straw))
    mx = _N(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mx.inputs[0].default_value = 1.0; L(d.outputs['Color'], mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1)
    L(mx.outputs[2], p.inputs['Base Color'])
    h = _img_node(nt, ph, 'Non-Color', vec); b = _N(nt, 'ShaderNodeBump'); b.inputs['Strength'].default_value = 0.9; b.inputs['Distance'].default_value = 0.0018
    L(h.outputs['Color'], b.inputs['Height']); L(b.outputs['Normal'], p.inputs['Normal'])
    L(_math(nt, 'MULTIPLY_ADD', h.outputs['Color'], -0.25, 0.62, clamp=True), p.inputs['Roughness'])
    return m

def _rattan(tone='#c9a468'):
    """peeled rattan pole: glossy honey skin with long streaks (object-space noise stretched along Z)"""
    name = 'cg_rattan_' + _key(tone); m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, tone, rough=0.34); nt = m.node_tree; p = P(m); L = nt.links.new
    tc = _N(nt, 'ShaderNodeTexCoord'); mp = _N(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (60, 60, 4); L(tc.outputs['Object'], mp.inputs['Vector'])
    n = _N(nt, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.0; n.inputs['Detail'].default_value = 4; L(mp.outputs['Vector'], n.inputs['Vector'])
    c = col(tone); mx = _N(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MIX'); L(n.outputs[0], mx.inputs[0])
    mx.inputs[6].default_value = (*[v * 0.72 for v in c], 1); mx.inputs[7].default_value = (*[min(1, v * 1.18) for v in c], 1); L(mx.outputs[2], p.inputs['Base Color'])
    b = _N(nt, 'ShaderNodeBump'); b.inputs['Strength'].default_value = 0.12; b.inputs['Distance'].default_value = 0.0006; L(n.outputs[0], b.inputs['Height']); L(b.outputs['Normal'], p.inputs['Normal'])
    p.inputs['Coat Weight'].default_value = 0.2; p.inputs['Coat Roughness'].default_value = 0.15
    return m

def _glass():
    """clear table glass that does not throw a black shadow on what lies under it (shadow rays pass through)"""
    name = 'cg_glass'; m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, (0.86, 0.95, 0.92), rough=0.015, Transmission_Weight=1.0, IOR=1.5); nt = m.node_tree; p = P(m); L = nt.links.new
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); lp = _N(nt, 'ShaderNodeLightPath'); tr = _N(nt, 'ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (0.90, 0.97, 0.94, 1)
    mix = _N(nt, 'ShaderNodeMixShader'); L(lp.outputs['Is Shadow Ray'], mix.inputs[0]); L(p.outputs[0], mix.inputs[1]); L(tr.outputs[0], mix.inputs[2]); L(mix.outputs[0], out.inputs['Surface'])
    return m

def _stone(top='#d9d4c8'):
    """counter-top stone: scanned quartz/granite from the manifest (stone_quartz) tinted to `top`, else a fine speckled composite"""
    tid = _surface_ok('stone_quartz', avoid=('tiles', 'tiled', 'grid', 'grout', 'paving', 'brick'))     # a worktop is one slab: no grout lines
    name = 'cg_stone_%s_%s' % (_key(top), tid or 'proc'); m = bpy.data.materials.get(name)
    if m: return m
    if tid:
        mean = _img_stats(_texset(tid)['Diffuse'])['mean']; t = col(top)
        return pbr(name, tid, tile=_tex_tile('stone_quartz', tid, 1.0), tint=tuple(_clamp(a / max(b, 1e-3), 0.05, 4) for a, b in zip(t, mean)), rough_mul=0.6)
    m = mat(name, top, rough=0.22); nt = m.node_tree; p = P(m); L = nt.links.new; c = col(top)
    tc = _N(nt, 'ShaderNodeTexCoord'); v = _N(nt, 'ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 420; L(tc.outputs['Object'], v.inputs['Vector'])
    n = _N(nt, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 9; n.inputs['Detail'].default_value = 5; L(tc.outputs['Object'], n.inputs['Vector'])
    sep = _N(nt, 'ShaderNodeSeparateColor'); L(v.outputs['Color'], sep.inputs[0])
    f = _math(nt, 'ADD', _math(nt, 'MULTIPLY_ADD', sep.outputs[0], 0.22, 0.86), _math(nt, 'MULTIPLY_ADD', n.outputs[0], 0.10, -0.05))
    sc = _N(nt, 'ShaderNodeVectorMath', operation='SCALE'); sc.inputs[0].default_value = c; L(f, sc.inputs[3]); L(sc.outputs[0], p.inputs['Base Color'])
    p.inputs['Coat Weight'].default_value = 0.2; p.inputs['Coat Roughness'].default_value = 0.08
    return m

def _paint(color, rough=0.42):
    name = 'cg_paint_' + _key(color); m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, color, rough=rough); add_bump(m, scale=420.0, strength=0.035, distance=0.0006, detail=2.0)
    p = P(m); p.inputs['Coat Weight'].default_value = 0.15; p.inputs['Coat Roughness'].default_value = 0.3; return m
def _steel():
    name = 'cg_steel'; m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, (0.62, 0.63, 0.64), rough=0.26, metallic=1.0); nt = m.node_tree; p = P(m); L = nt.links.new
    tc = _N(nt, 'ShaderNodeTexCoord'); mp = _N(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (6, 900, 900); L(tc.outputs['Object'], mp.inputs['Vector'])
    n = _N(nt, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.0; n.inputs['Detail'].default_value = 3; L(mp.outputs['Vector'], n.inputs['Vector'])
    L(_math(nt, 'MULTIPLY_ADD', n.outputs[0], 0.16, 0.18, clamp=True), p.inputs['Roughness'])
    b = _N(nt, 'ShaderNodeBump'); b.inputs['Strength'].default_value = 0.05; b.inputs['Distance'].default_value = 0.0003; L(n.outputs[0], b.inputs['Height']); L(b.outputs['Normal'], p.inputs['Normal'])
    return m
def _shadow(): return mat('cg_shadow', (0.012, 0.010, 0.009), rough=0.9)

# ================================================================================================ geometry kit
_RY = Matrix.Rotation(math.radians(90), 4, 'X')        # turns a lathe / pull built along +Z so that it points out of the front (-Y)
def _T(x, y, z): return Matrix.Translation((x, y, z))
def _R(axis, deg): return Matrix.Rotation(math.radians(deg), 4, axis)
_PLANES = {'E': (0, 1), 'W': (0, -1), 'N': (1, 1), 'S': (1, -1), 'T': (2, 1), 'B': (2, -1)}
def _sel_edges(bm, sel, hs, eps=2e-6):
    """Edges of a (possibly already bevelled) box by the faces they lie on: E/W = +x/-x, N/S = +y/-y (back/front), T/B = top/bottom.
    'TS' = the top-front edge, 'T' = the whole perimeter of the top face (arcs of rounded corners included), 'T-N' = that perimeter
    without the part on the back face, 'V' = the four vertical edges. Several selectors are separated by ','."""
    out = set()
    def on(v, c): ax, sg = _PLANES[c]; return abs(v.co[ax] - sg * hs[ax]) < eps
    for s in sel.split(','):
        for t in (['ES', 'EN', 'WS', 'WN'] if s == 'V' else [s]):
            inc, _, exc = t.partition('-')
            for e in bm.edges:
                a, b = e.verts
                if all(on(a, c) and on(b, c) for c in inc) and not any(on(a, c) and on(b, c) for c in exc): out.add(e)
    return list(out)
def _rbox(size, r=0.0025, seg=2, big=()):
    """bmesh box centred on the origin; `big` = [(selector, radius, segments)] rounded first (largest radius first), every remaining hard edge gets r"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    hs = [s / 2 for s in size]; lim = min(size) * 0.45
    for sel, rad, sg in sorted(big, key=lambda b: -b[1]):
        ed = _sel_edges(bm, sel, hs)
        if ed and rad > 1e-5: bmesh.ops.bevel(bm, geom=ed, offset=min(rad, lim), segments=sg, profile=0.5, affect='EDGES', clamp_overlap=True)
    _ease(bm, r, seg, lim); return bm
def _ease(bm, r, seg=2, lim=1.0):
    if r > 1e-5:
        ed = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.9]
        if ed: bmesh.ops.bevel(bm, geom=ed, offset=min(r, lim), segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update(); bm.verts.index_update()
_GA = {'x': (0, 1, 1, 2, 1), 'y': (1, 0, 1, 2, 1), 'z': (2, 0, 1, 1, -1)}        # grain axis -> (g, a axis, a sign, b axis, b sign)
def _wood_arrays(bm, grain, hs, uoff, voff, shade, ustretch=1.0, endshade=0.6, edgeshade=0.88):
    """verts / faces / per-corner UV (metres: U along the grain, V = wrapped perimeter around it, seam at the back / underside) / per-corner cg"""
    g, ia, sa, ib, sb = _GA[grain]; A, B = hs[ia], hs[ib]; wide = A >= B
    verts = [tuple(v.co) for v in bm.verts]; faces, uvs, cgs = [], [], []
    for f in bm.faces:
        n = f.normal; fuv = []; na, nb = sa * n[ia], sb * n[ib]
        if abs(n[g]) > 0.8:                                                    # end grain
            for v in f.verts:
                a, b = sa * v.co[ia], sb * v.co[ib]
                fuv.append((a + uoff + 0.37, b * 2.5 + voff + 0.11) if wide else (b + uoff + 0.37, a * 2.5 + voff + 0.11))
            cg = (shade * endshade, 1.0, 0.0)
        else:
            side = (0 if na > 0 else 2) if abs(na) >= abs(nb) else (1 if nb > 0 else 3)
            for v in f.verts:
                a, b = sa * v.co[ia], sb * v.co[ib]
                s = (b + B) if side == 0 else (2 * B + A - a) if side == 1 else (3 * B + 2 * A - b) if side == 2 else (4 * B + 3 * A + a)
                fuv.append((v.co[g] / ustretch + uoff, s + voff))
            cg = (shade * (1.0 if max(abs(n.x), abs(n.y), abs(n.z)) > 0.985 else edgeshade), 0.0, 0.0)
        faces.append([v.index for v in f.verts]); uvs.append(fuv); cgs.append([cg] * len(fuv))
    return verts, faces, uvs, cgs
def _planar_arrays(bm, uoff=0.0, voff=0.0, cg=(1.0, 0.0, 0.0)):
    verts = [tuple(v.co) for v in bm.verts]; faces, uvs, cgs = [], [], []
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i])); ia, ib = ((1, 2), (0, 2), (0, 1))[ax]
        faces.append([v.index for v in f.verts]); uvs.append([(v.co[ia] + uoff, v.co[ib] + voff) for v in f.verts]); cgs.append([cg] * len(f.verts))
    return verts, faces, uvs, cgs
def _clip(poly, a, keep_above):
    """Sutherland-Hodgman clip of [(x, y, idx)] against y >= a (keep_above) or y <= a; new points get idx None"""
    out = []; n = len(poly)
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]; pi = (p[1] >= a) if keep_above else (p[1] <= a); qi = (q[1] >= a) if keep_above else (q[1] <= a)
        if pi: out.append(p)
        if pi != qi:
            t = (a - p[1]) / (q[1] - p[1]); out.append((p[0] + t * (q[0] - p[0]), a, None))
    return out

class Kit:
    """Collects every part of one piece as raw arrays (positions, faces, per-corner UV + 'cg' attribute, material) and bakes them into ONE
    mesh object with weighted normals. All coordinates are piece coordinates (metres, footprint centred on the origin, floor at z = 0)."""
    def __init__(self, name, seed=None):
        self.name = name; self.rng = random.Random(_seed(name) if seed is None else seed)
        self.V, self.F, self.UV, self.CG, self.MI, self.mats = [], [], [], [], [], []
        self.pre = None                                                        # optional matrix applied to the whole piece when it is built
    def _mi(self, material):
        for i, m in enumerate(self.mats):
            if m.name == material.name: return i
        self.mats.append(material); return len(self.mats) - 1
    def _emit(self, verts, faces, uvs, cgs, material, M=None):
        base = len(self.V); flip = False
        if M is not None:
            verts = [tuple(M @ Vector(v)) for v in verts]; flip = M.to_3x3().determinant() < 0
        self.V.extend(verts); mi = self._mi(material)
        for f, uv, cg in zip(faces, uvs, cgs):
            if flip: f, uv, cg = f[::-1], uv[::-1], cg[::-1]
            self.F.append([base + i for i in f]); self.UV.append(uv); self.CG.append(cg); self.MI.append(mi)
    # ------------------------------------------------------------------------------------------ parts
    def board(self, size, loc, grain='x', mat=None, r=0.0025, seg=2, big=(), rot=None, shade=None, vary=0.05, deform=None, uv='wood', stretch=None, end=None, post=None):
        """rounded box of `size` centred at `loc`. grain = axis the wood figure runs along; big = selective edge rounding (see _sel_edges);
        deform(co) -> co is applied to the local vertices (tapers), post(co) -> co to the placed ones; uv = 'wood' | 'planar'."""
        bm = _rbox(size, r, seg, big); hs = [s / 2 for s in size]; rng = self.rng
        sh = shade if shade is not None else 1 + rng.uniform(-vary, vary)
        if uv == 'wood':
            Lg = size['xyz'.index(grain)]; st = stretch or (1.0 if Lg < 1.2 else min(1.6, Lg / 1.2))
            arr = _wood_arrays(bm, grain, hs, rng.uniform(0, 7), rng.uniform(0, 7), sh, st)
            if end is not None: arr = (arr[0], arr[1], arr[2], [[(c[0], end, 0.0) for c in f] for f in arr[3]])
        else: arr = _planar_arrays(bm, rng.uniform(0, 3), rng.uniform(0, 3), (sh, 0.0, 0.0))
        bm.free()
        if deform: arr = ([deform(v) for v in arr[0]],) + arr[1:]
        M = _T(*loc) if rot is None else _T(*loc) @ rot
        if post: arr = ([post(tuple(M @ Vector(v))) for v in arr[0]],) + arr[1:]; M = None
        self._emit(*arr, mat, M)
    def prism(self, outline, depth, loc=(0, 0, 0), mat=None, grain='x', r=0.002, seg=2, shade=None, vary=0.05, rot=None, uv='wood'):
        """outline [(x, z)] counter-clockwise seen from the front (-Y), extruded from y = 0 (front) to y = depth, then rot / loc"""
        bm = bmesh.new(); fv = [bm.verts.new((x, 0.0, z)) for x, z in outline]; bv = [bm.verts.new((x, depth, z)) for x, z in outline]; n = len(outline)
        bm.faces.new(fv); bm.faces.new(bv[::-1])
        for i in range(n): j = (i + 1) % n; bm.faces.new([fv[i], bv[i], bv[j], fv[j]])
        xs = [p[0] for p in outline]; zs = [p[1] for p in outline]; c = Vector(((min(xs) + max(xs)) / 2, depth / 2, (min(zs) + max(zs)) / 2))
        bmesh.ops.translate(bm, vec=-c, verts=bm.verts); hs = [(max(xs) - min(xs)) / 2, depth / 2, (max(zs) - min(zs)) / 2]
        _ease(bm, r, seg, min(depth, 2 * hs[2]) * 0.45); rng = self.rng; sh = shade if shade is not None else 1 + rng.uniform(-vary, vary)
        arr = _wood_arrays(bm, grain, hs, rng.uniform(0, 7), rng.uniform(0, 7), sh) if uv == 'wood' else _planar_arrays(bm, rng.uniform(0, 3), rng.uniform(0, 3), (sh, 0.0, 0.0))
        bm.free(); M = _T(*loc) @ (rot or Matrix.Identity(4)) @ _T(*c); self._emit(*arr, mat, M)
    def lathe(self, prof, loc=(0, 0, 0), segs=24, mat=None, uv='wood', rot=None, M=None, closed=False, staves=0, shade=None, vary=0.04, rmod=None, rref=None,
              end=0.0, shades=None, phase=0.0, ustretch=1.0, cap=None, cap_shade=1.0):
        """Surface of revolution about local Z. prof = [(r, z)] ordered so that the outside is on the right when walking along it
        (bottom centre -> out -> up -> in); r = 0 makes a pole. closed = profile is a loop (rings / tori). uv: 'wood' (grain along the axis,
        flat faces planar), 'cyl' (U around, V up), 'planar'. staves = number of vertical boards the side is glued up from (UV offsets + shade).
        rmod(theta, i) -> radius multiplier (scalloped rims). cap = ('planks', n) closes the LAST ring with n planks running along X."""
        rng = self.rng; n = len(prof); verts = []; rings = []
        for i, (r, z) in enumerate(prof):
            if r < 1e-6: rings.append([len(verts)] * segs); verts.append((0.0, 0.0, z)); continue
            ids = []
            for j in range(segs):
                th = TAU * j / segs + phase; rr = r * (rmod(th, i) if rmod else 1.0); ids.append(len(verts)); verts.append((rr * math.cos(th), rr * math.sin(th), z))
            rings.append(ids)
        rref = rref if rref is not None else max(r for r, _ in prof)
        sh = shade if shade is not None else 1 + rng.uniform(-vary, vary)
        uo, vo, uo2, vo2 = (rng.uniform(0, 7) for _ in range(4))
        st = [(rng.uniform(0, 7), rng.uniform(0, 7), 1 + rng.uniform(-0.07, 0.07)) for _ in range(staves)] if staves else None
        faces, uvs, cgs = [], [], []
        for i in range(n if closed else n - 1):
            i2 = (i + 1) % n; (r0, z0), (r1, z1) = prof[i], prof[i2]; steep = abs(z1 - z0) >= 0.6 * abs(r1 - r0); fsh = sh * (shades[i] if shades else 1.0)
            for j in range(segs):
                idx, fuv = [], []; k = (j * staves) // segs if staves else 0
                for ri, sj in ((i, j), (i, j + 1), (i2, j + 1), (i2, j)):
                    vi = rings[ri][sj % segs]
                    if idx and vi == idx[-1]: continue
                    z = prof[ri][1]; th = TAU * sj / segs
                    if uv == 'planar' or not steep: fuv.append((verts[vi][0] + uo2, verts[vi][1] + vo2))
                    elif uv == 'wood': fuv.append((z / ustretch + (st[k][0] if st else uo), th * rref + (st[k][1] if st else vo)))
                    else: fuv.append((th * rref + uo, z + vo))
                    idx.append(vi)
                if len(idx) > 2 and idx[0] == idx[-1]: idx.pop(); fuv.pop()
                if len(idx) < 3: continue
                s = fsh * (st[k][2] if st and steep else 1.0)
                faces.append(idx); uvs.append(fuv); cgs.append([(s, end, 0.0)] * len(idx))
        if cap and cap[0] == 'planks':
            ring = rings[-1]; z = prof[-1][1]; poly = [(verts[i][0], verts[i][1], i) for i in ring]; R = prof[-1][0]; npl = max(1, cap[1])
            ws = [1 + rng.uniform(-0.15, 0.15) for _ in range(npl)]; sc = 2 * R / sum(ws); y = -R
            for w in ws:
                y2 = y + w * sc; pg = poly
                if y > -R + 1e-9: pg = _clip(pg, y, True)
                if y2 < R - 1e-9: pg = _clip(pg, y2, False)
                y = y2
                if len(pg) < 3: continue
                idx = []; du, dv, s = rng.uniform(0, 7), rng.uniform(0, 7), sh * cap_shade * (1 + rng.uniform(-0.06, 0.06))
                for (px, py, pi) in pg:
                    if pi is None: pi = len(verts); verts.append((px, py, z))
                    idx.append(pi)
                faces.append(idx); uvs.append([(verts[i][0] + du, verts[i][1] + dv) for i in idx]); cgs.append([(s, 0.0, 0.0)] * len(idx))
        if M is None: M = _T(*loc) if rot is None else _T(*loc) @ rot
        self._emit(verts, faces, uvs, cgs, mat, M)
    def ring(self, R, r, loc=(0, 0, 0), mat=None, segs=40, sides=8, rot=None, M=None, uv='cyl', **kw):
        """torus of major radius R and tube radius r about local Z, centred on loc"""
        self.lathe([(R + r * math.cos(TAU * a / sides - math.pi / 2), r * math.sin(TAU * a / sides - math.pi / 2)) for a in range(sides)], loc=loc, segs=segs, mat=mat, closed=True, rot=rot, M=M, uv=uv, **kw)
    def rod(self, p0, p1, r0, r1=None, sides=10, mat=None, uv='cyl', ease=0.0, **kw):
        """straight round bar from p0 to p1 (capped, optionally with eased ends)"""
        p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; L = d.length; r1 = r0 if r1 is None else r1
        q = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4(); e = min(ease, L * 0.3, min(r0, r1) * 0.7)
        prof = [(0, 0), (r0 - e, 0)] + ([(r0, e), (r1, L - e)] if e > 0 else []) + [(r1 - e, L), (0, L)]
        self.lathe(prof, segs=sides, mat=mat, M=_T(*p0) @ q, uv=uv, **kw)
    def tube(self, pts, r, sides=10, mat=None, caps=True, shade=1.0):
        """round tube swept along a polyline (parallel-transport frames)"""
        pts = [Vector(p) for p in pts]; n = len(pts); rs = r if isinstance(r, (list, tuple)) else [r] * n
        tg = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
        a = Vector((0, 0, 1)) if abs(tg[0].z) < 0.9 else Vector((1, 0, 0)); nrm = (a - a.dot(tg[0]) * tg[0]).normalized()
        verts, faces, uvs, cgs = [], [], [], []; s = 0.0
        for i in range(n):
            t = tg[i]
            if i: nrm = tg[i - 1].rotation_difference(t) @ nrm; nrm = (nrm - nrm.dot(t) * t).normalized(); s += (pts[i] - pts[i - 1]).length
            b = t.cross(nrm)
            for j in range(sides): c, sn = math.cos(TAU * j / sides), math.sin(TAU * j / sides); verts.append(tuple(pts[i] + rs[i] * (c * nrm + sn * b)))
        for i in range(n - 1):
            for j in range(sides):
                j2 = (j + 1) % sides; faces.append([i * sides + j, i * sides + j2, (i + 1) * sides + j2, (i + 1) * sides + j]); uvs.append([(0, 0)] * 4); cgs.append([(shade, 0, 0)] * 4)
        if caps:
            c0 = len(verts); verts.append(tuple(pts[0])); c1 = len(verts); verts.append(tuple(pts[-1]))
            for j in range(sides):
                j2 = (j + 1) % sides
                faces.append([c0, j2, j]); faces.append([c1, (n - 1) * sides + j, (n - 1) * sides + j2]); uvs += [[(0, 0)] * 3] * 2; cgs += [[(shade, 0, 0)] * 3] * 2
        self._emit(verts, faces, uvs, cgs, mat)
    def mesh(self, verts, faces, mat, M=None, shade=1.0, uvscale=1.0):
        """raw mesh with planar (x, y) UVs"""
        self._emit(verts, faces, [[(verts[i][0] * uvscale, verts[i][1] * uvscale) for i in f] for f in faces], [[(shade, 0.0, 0.0)] * len(f) for f in faces], mat, M)
    # ------------------------------------------------------------------------------------------ bake
    def bounds(self):
        P_ = [self.pre @ Vector(v) for v in self.V] if self.pre is not None else self.V
        return tuple(min(p[i] for p in P_) for i in range(3)), tuple(max(p[i] for p in P_) for i in range(3))
    def build(self, root=None):
        V = [tuple(self.pre @ Vector(v)) for v in self.V] if self.pre is not None else self.V
        me = bpy.data.meshes.new(self.name); me.from_pydata(V, [], self.F); n = len(self.F)
        me.polygons.foreach_set('material_index', self.MI); me.polygons.foreach_set('use_smooth', [True] * n)
        uvl = me.uv_layers.new(name='UVMap'); uvl.data.foreach_set('uv', [c for f in self.UV for uv in f for c in uv])
        ca = me.color_attributes.new('cg', 'FLOAT_COLOR', 'CORNER'); ca.data.foreach_set('color', [c for f in self.CG for cg in f for c in (cg[0], cg[1], cg[2], 1.0)])
        for m in self.mats: me.materials.append(m)
        me.update(); o = bpy.data.objects.new(self.name + ' mesh', me); bpy.context.scene.collection.objects.link(o)
        me.set_sharp_from_angle(angle=math.radians(42))
        wn = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); wn.keep_sharp = True; wn.weight = 60; wn.mode = 'FACE_AREA'
        finish(o)
        if root is not None: o.parent = root
        return o

# ================================================================================================ shared sub-assemblies
def _top_planks(k, W, D, t, z, wm, bb=0.0, n=None, Rt=0.006, Rb=0.003, Rc=0.014, joint=0.0013, pegs=False):
    """solid-wood top of visible planks running along X, top surface at z. bb = width of the breadboard ends (0 = none).
    The outer perimeter is softly rounded (Rt on top, Rb below, Rc at the plan corners); plank joints are hairline V-grooves."""
    zc = z - t / 2; inner = W - 2 * bb; n = n or max(1, int(round(D / 0.165)))
    ws = [1 + k.rng.uniform(-0.12, 0.12) for _ in range(n)]; sc = D / sum(ws); ws = [w * sc for w in ws]; y = -D / 2; centres = []
    for j, w in enumerate(ws):
        first, last = j == 0, j == n - 1; big = []
        if bb <= 0:
            cn = ','.join(c for c, on in (('ES', first), ('WS', first), ('EN', last), ('WN', last)) if on)
            if cn: big.append((cn, Rc, 3))
            ex = ('' if first else 'S') + ('' if last else 'N')
            big += [('T-' + ex if ex else 'T', Rt, 3), ('B-' + ex if ex else 'B', Rb, 2)]
        else:
            if first: big += [('TS', Rt, 3), ('BS', Rb, 2)]
            if last: big += [('TN', Rt, 3), ('BN', Rb, 2)]
        k.board((inner, w, t), (0, y + w / 2, zc), 'x', wm, r=joint, seg=2, big=big, vary=0.07); centres.append(y + w / 2); y += w
    if bb > 0:
        for sx in (-1, 1):
            o, i = ('E', 'W') if sx > 0 else ('W', 'E')
            k.board((bb, D, t), (sx * (W / 2 - bb / 2), 0, zc), 'y', wm, r=joint, seg=2, big=[(o + 'S,' + o + 'N', Rc, 3), ('T-' + i, Rt, 3), ('B-' + i, Rb, 2)], vary=0.07)
            if pegs:                                                          # draw-bored pegs: little end-grain dots, a hair proud
                for yc in centres[::2] if len(centres) > 4 else centres:
                    k.lathe([(0.0056, -0.002), (0.0056, 0.0003), (0.0045, 0.0007), (0, 0.0007)], loc=(sx * (W / 2 - bb * 0.66), yc, z), segs=10, mat=wm, uv='planar', shade=0.5, end=1.0)
def _turn_profile(Lt, s, ctrl, beads=(), n=22, foot=0.0025, top_ext=0.004):
    """lathe profile of a turned leg / foot of length Lt standing on z = 0: smooth curve through ctrl [(z / Lt, radius / s)] plus
    half-round beads [(z / Lt, half height in metres, amplitude / s)]. Starts with a pole on the floor, ends open (hidden in the block above)."""
    zs = [c[0] * Lt for c in ctrl]; rs = [c[1] * s for c in ctrl]; m = len(zs)
    def slope(i):
        a, b = max(i - 1, 0), min(i + 1, m - 1); return (rs[b] - rs[a]) / (zs[b] - zs[a])
    def base(z):
        i = max(0, min(m - 2, next((j for j in range(m - 1) if z <= zs[j + 1]), m - 2))); h = zs[i + 1] - zs[i]; t = _clamp((z - zs[i]) / h, 0, 1)
        return (2 * t ** 3 - 3 * t * t + 1) * rs[i] + (t ** 3 - 2 * t * t + t) * h * slope(i) + (-2 * t ** 3 + 3 * t * t) * rs[i + 1] + (t ** 3 - t * t) * h * slope(i + 1)
    zl = set(round(Lt * i / n, 5) for i in range(n + 1)) | set(round(z, 5) for z in zs)
    bd = [(f * Lt, min(hw, Lt * 0.06), amp * s) for f, hw, amp in beads]
    for zc, hw, amp in bd:
        zl = set(z for z in zl if abs(z - zc) > hw * 1.02) | set(round(zc + hw * math.cos(math.pi * i / 6), 5) for i in range(7))
    def rad(z): return base(z) + sum(amp * math.sqrt(max(0.0, 1 - ((z - zc) / hw) ** 2)) for zc, hw, amp in bd)
    pts = [(rad(z), z) for z in sorted(zl) if foot <= z <= Lt]
    return [(0.0, 0.0), (max(rad(0) - foot, 0.003), 0.0)] + pts + [(pts[-1][0], Lt + top_ext)]
def _leg_taper(k, x, y, ztop, L, s, wm, f=0.6, keep=0.0, r=0.003, outer=(True, True)):
    """square leg with its top at ztop: straight for `keep` metres, then tapering to f * s at the floor. outer = (x, y): keep the outer
    face plumb on that axis (taper on the inside only) instead of tapering symmetrically."""
    sx = (1 if x >= 0 else -1) if outer[0] else 0; sy = (1 if y >= 0 else -1) if outer[1] else 0
    def deform(co):
        t = max(0.0, (L / 2 - co[2] - keep) / max(L - keep, 1e-6)); g = 1 + (f - 1) * t; off = s * (1 - f) / 2 * t
        return (co[0] * g + sx * off, co[1] * g + sy * off, co[2])
    k.board((s, s, L), (x, y, ztop - L / 2), 'z', wm, r=r, seg=2, deform=deform)
def _leg_round(k, x, y, ztop, L, r_top, r_bot, wm, brass=None, splay=(0.0, 0.0), ferrule=0.035, segs=16):
    """round tapered leg whose foot is offset by `splay` (sheared, so top and foot stay level); optional brass ferrule on the foot"""
    dx, dy = splay; M = Matrix(((1, 0, -dx / L, x + dx), (0, 1, -dy / L, y + dy), (0, 0, 1, ztop - L), (0, 0, 0, 1)))
    def rad(z): return _lerp(r_bot, r_top, (z / L) ** 0.85)
    if brass is not None and ferrule > 0:
        k.lathe([(0, 0), (r_bot - 0.0015, 0), (r_bot + 0.0006, 0.0015), (rad(ferrule) + 0.0008, ferrule), (rad(ferrule) - 0.001, ferrule + 0.0008)], M=M, segs=segs, mat=brass, uv='cyl')
        prof = [(rad(z), z) for z in (ferrule - 0.004, ferrule + 0.02, L * 0.35, L * 0.7, L)]
    else: prof = [(0, 0), (r_bot - 0.002, 0), (r_bot, 0.002)] + [(rad(z), z) for z in (L * 0.15, L * 0.4, L * 0.7, L)]
    k.lathe(prof, M=M, segs=segs, mat=wm, uv='wood')
_KNOB_PROJ = 0.0278 / 0.026                                                        # projection of a knob per metre of diameter
def _knob(k, x, y, z, brass, d=0.026):
    r = d / 2; q = d / 0.026
    k.lathe([(rr * r, zz * q) for rr, zz in ((0, 0), (0.66, 0), (0.66, 0.0018), (0.36, 0.0035), (0.30, 0.010), (0.50, 0.0135), (0.90, 0.017), (1.0, 0.0205), (0.93, 0.024), (0.6, 0.0268), (0, 0.0278))],
            M=_T(x, y, z) @ _RY, segs=14, mat=brass, uv='cyl')
def _ring_pull(k, x, y, z, brass, R=0.019, plate=0.015):
    """drop-ring pull: domed rosette back-plate, boss and a ring that hangs from it resting against the front"""
    k.lathe([(0, 0), (plate, 0), (plate, 0.0014), (plate * 0.82, 0.0028), (plate * 0.5, 0.004), (0.0048, 0.0052), (0.0044, 0.0105), (0.0062, 0.012), (0.0062, 0.0145), (0.0035, 0.0162), (0, 0.0166)],
            M=_T(x, y, z) @ _RY, segs=12, mat=brass, uv='cyl')
    tube = 0.0027; tilt = math.atan2(0.0085 - tube, 2 * R)
    k.ring(R, tube, M=_T(x, y - 0.0052, z - R + 0.004) @ _R('X', math.degrees(tilt)) @ _RY, mat=brass, segs=18, sides=5)
def _bar_pull(k, x, y, z, brass, length=0.14, vertical=True, sec=0.008, stand=0.02):
    """slim bar pull on two posts"""
    size = (sec, sec, length) if vertical else (length, sec, sec)
    k.board(size, (x, y - stand + sec / 2, z), 'z' if vertical else 'x', brass, r=0.0018, seg=2, uv='planar')
    for s in (-1, 1):
        o = s * length * 0.36; p = (x, y, z + o) if vertical else (x + o, y, z)
        k.rod(p, (p[0], y - stand + sec * 0.6, p[2]), sec * 0.36, sides=8, mat=brass)
def _flush_pull(k, x, y, z, brass, r=0.015):
    """round brass finger cup let into a sliding-door stile"""
    k.lathe([(r, 0), (r, 0.0012), (r * 0.86, 0.0016), (r * 0.78, 0.0007), (r * 0.4, 0.0003), (0, 0.0003)], M=_T(x, y, z) @ _RY, segs=18, mat=brass, uv='cyl')
def _stud(k, x, y, z, brass, d=0.016):
    r = d / 2; k.lathe([(r, 0), (r * 0.97, r * 0.2), (r * 0.82, r * 0.44), (r * 0.5, r * 0.62), (0, r * 0.7)], M=_T(x, y, z) @ _RY, segs=10, mat=brass, uv='cyl')
def _rosette(k, x, y, z, R, wm, petals=8, shade=0.9):
    """carved lotus medallion in relief on a panel face (facing -Y): beaded ring, two tiers of rounded petals, domed boss"""
    M0 = _T(x, y, z) @ _RY; h = R * 0.17; rb = R * 0.2
    k.ring(R * 0.93, R * 0.065, M=M0 @ _T(0, 0, R * 0.015), mat=wm, segs=24, sides=5, uv='planar', shade=shade)
    k.lathe([(rb, 0), (rb * 0.96, h * 0.6), (rb * 0.72, h * 1.0), (rb * 0.36, h * 1.2), (0, h * 1.25)], M=M0, segs=10, mat=wm, uv='planar', shade=shade)
    us = (0.0, 0.22, 0.46, 0.68, 0.86, 1.0)
    for tier, (r0, r1, hh0, rot0) in enumerate(((rb * 0.7, R * 0.84, h, 0.0), (rb * 0.7, R * 0.60, h * 1.25, 0.5))):
        wmax = math.pi * (r0 + r1) / 2 / petals * (1.0 if tier == 0 else 1.15)
        for i in range(petals):
            verts, faces = [], []
            for u in us:
                xx = _lerp(r0, r1, u)
                if u >= 1.0: verts.append((xx, 0.0, 0.0)); continue
                w = wmax * math.sin(math.pi * (0.10 + 0.82 * u)) ** 0.75; hh = hh0 * (0.5 + 0.5 * math.sin(math.pi * min(u * 1.1, 1.0)))
                verts += [(xx, -w, 0.0), (xx, -w * 0.62, hh * 0.72), (xx, 0.0, hh), (xx, w * 0.62, hh * 0.72), (xx, w, 0.0)]
            for a in range(len(us) - 2):
                for b in range(4): q = a * 5 + b; faces.append([q, q + 5, q + 6, q + 1])
            tip = len(verts) - 1; q = (len(us) - 2) * 5
            for b in range(4): faces.append([q + b, tip, q + b + 1])
            k.mesh(verts, faces, wm, M=M0 @ _R('Z', 360.0 * (i + rot0) / petals + 90), shade=shade * (0.95 if tier == 0 else 1.02))

# ================================================================================================ tables
def _dining_leg(k, x, y, L, s, block_h, wm):
    """corner leg of the dining table: square block under the top, then a vase turning with a collar and an ankle ring"""
    k.board((s, s, block_h), (x, y, L - block_h / 2), 'z', wm, r=0.004, seg=2)
    Lt = L - block_h; q = min(1.0, Lt / 0.45)
    ctrl = [(0.0, 0.27), (0.07, 0.295), (0.115, 0.30), (0.19, 0.255), (0.40, 0.31), (0.62, 0.40), (0.76, 0.455), (0.86, 0.40), (0.915, 0.30), (0.955, 0.31), (0.985, 0.40), (1.0, 0.42)]
    beads = [(0.135, 0.011 * q, 0.075), (0.935, 0.0095 * q, 0.10)]
    k.lathe(_turn_profile(Lt, s, ctrl, beads), loc=(x, y, 0), segs=20, mat=wm, uv='wood')
def _table_dining(k, W, D, H, wm):
    t = _clamp(0.020 + 0.012 * W, 0.030, 0.048); s = _clamp(0.042 + 0.020 * W, 0.05, 0.09); ap_h = _clamp(0.045 + 0.02 * W, 0.055, 0.088); ap_t = 0.024
    ins = 0.03 + 0.012 * W; L = H - t; lx, ly = W / 2 - ins - s / 2, D / 2 - ins - s / 2
    bb = _clamp(0.045 * W, 0.055, 0.105) if W >= 0.75 else 0.0
    _top_planks(k, W, D, t, H, wm, bb=bb, Rt=min(0.0075, t * 0.17), Rb=0.0035, Rc=0.016, pegs=bb > 0)
    block_h = min(ap_h + 0.04, L * 0.45)
    for sx in (-1, 1):
        for sy in (-1, 1): _dining_leg(k, sx * lx, sy * ly, L, s, block_h, wm)
    set_in = 0.007
    for sy in (-1, 1): k.board((2 * lx - s + 0.004, ap_t, ap_h), (0, sy * (ly + s / 2 - set_in - ap_t / 2), L - ap_h / 2), 'x', wm, r=0.003)
    for sx in (-1, 1): k.board((ap_t, 2 * ly - s + 0.004, ap_h), (sx * (lx + s / 2 - set_in - ap_t / 2), 0, L - ap_h / 2), 'y', wm, r=0.003)
def _drawer_row(k, xa, xb, zb, zt, yf, wm, brass, n, pull='knob', th=0.019, gap=0.002, rail_t=0.015, rail_b=0.016, stile=0.03, depth=0.022, recess=0.0012, dark=None):
    """front apron made of a top rail, a bottom rail, dividers and n inset drawer fronts with pulls, between x = xa..xb and z = zb..zt.
    yf = y of the front face of the rails."""
    w = xb - xa; yc = yf + depth / 2
    k.board((w, depth, rail_t), ((xa + xb) / 2, yc, zt - rail_t / 2), 'x', wm, r=0.002); k.board((w, depth, rail_b), ((xa + xb) / 2, yc, zb + rail_b / 2), 'x', wm, r=0.002)
    oz0, oz1 = zb + rail_b, zt - rail_t; dw = (w - (n + 1) * stile) / n
    for i in range(n + 1): k.board((stile, depth, oz1 - oz0), (xa + stile / 2 + i * (dw + stile), yc, (oz0 + oz1) / 2), 'z', wm, r=0.002)
    if dark is not None: k.board((w - 0.004, 0.004, oz1 - oz0), ((xa + xb) / 2, yf + depth - 0.004, (oz0 + oz1) / 2), 'x', dark, r=0, uv='planar')
    for i in range(n):
        cx = xa + stile + dw / 2 + i * (dw + stile); fw, fh = dw - 2 * gap, oz1 - oz0 - 2 * gap; zc = (oz0 + oz1) / 2
        k.board((fw, th, fh), (cx, yf + recess + th / 2, zc), 'x', wm, r=0.0022, seg=2, big=[('S', 0.0035, 2)])
        for px in ((cx,) if fw < 0.5 else (cx - fw * 0.27, cx + fw * 0.27)):
            if pull == 'ring': _ring_pull(k, px, yf + recess, zc + 0.008, brass, R=min(0.019, fh * 0.26))
            else: _knob(k, px, yf + recess, zc, brass, d=min(0.026, fh * 0.42))
def _table_desk(k, W, D, H, wm, brass):
    t = 0.026; s = _clamp(0.034 + 0.007 * W, 0.038, 0.05); ap_h = _clamp(0.15 * H, 0.07, 0.108); ap_t = 0.02; ins = 0.025; L = H - t
    lx, ly = W / 2 - ins - s / 2, D / 2 - ins - s / 2
    _top_planks(k, W, D, t, H, wm, n=max(1, int(round(D / 0.19))), Rt=0.006, Rb=0.003, Rc=0.012)
    for sx in (-1, 1):
        for sy in (-1, 1): _leg_taper(k, sx * lx, sy * ly, L, L, s, wm, f=0.58, keep=ap_h + 0.012)
    set_in = 0.005; yf = -(ly + s / 2 - set_in)
    k.board((2 * lx - s + 0.004, ap_t, ap_h), (0, ly + s / 2 - set_in - ap_t / 2, L - ap_h / 2), 'x', wm, r=0.0025)
    for sx in (-1, 1): k.board((ap_t, 2 * ly - s + 0.004, ap_h), (sx * (lx + s / 2 - set_in - ap_t / 2), 0, L - ap_h / 2), 'y', wm, r=0.0025)
    span = 2 * lx - s; n = 1 if span < 0.62 else 2 if span < 1.75 else 3
    _drawer_row(k, -lx + s / 2 - 0.002, lx - s / 2 + 0.002, L - ap_h, L, yf, wm, brass, n, pull='knob', dark=_shadow())
def _table_side(k, W, D, H, wm):
    t = _clamp(0.017 + 0.008 * W, 0.02, 0.03); s = _clamp(0.028 + 0.013 * W, 0.032, 0.056); ap_h = _clamp(0.09 * H + 0.012, 0.042, 0.075); ap_t = 0.02
    ins = 0.014 + 0.012 * W; L = H - t; lx, ly = W / 2 - ins - s / 2, D / 2 - ins - s / 2
    _top_planks(k, W, D, t, H, wm, n=max(1, int(round(D / 0.19))), Rt=min(0.006, t * 0.25), Rb=0.003, Rc=0.012)
    for sx in (-1, 1):
        for sy in (-1, 1): _leg_taper(k, sx * lx, sy * ly, L, L, s, wm, f=0.62, keep=ap_h + 0.01)
    set_in = 0.005
    for sy in (-1, 1): k.board((2 * lx - s + 0.004, ap_t, ap_h), (0, sy * (ly + s / 2 - set_in - ap_t / 2), L - ap_h / 2), 'x', wm, r=0.0025)
    for sx in (-1, 1): k.board((ap_t, 2 * ly - s + 0.004, ap_h), (sx * (lx + s / 2 - set_in - ap_t / 2), 0, L - ap_h / 2), 'y', wm, r=0.0025)
def make_table(name, width, depth, height=0.76, style='dining', wood='#8a5a33'):
    """Rectangular table standing on z = 0, footprint width (X) x depth (Y), 0.4 .. 2.6 m.
    'dining': thick solid top of visible planks with breadboard ends and pegs, softly rounded edges, turned legs at the corners, apron <= 9 cm
              (63 cm knee clearance at the default height). 'desk': writing desk, two shallow drawers with brass knobs facing -Y (one below
              0.75 m, three above 1.9 m), tapered legs. 'side': small plain table, plank top, tapered legs.
    For 'dining' / 'side' the planks run along the longer side whichever it is."""
    W, D, H = _clamp(float(width), 0.3, 3.2), _clamp(float(depth), 0.3, 3.2), max(0.22, float(height))
    root = new_root(name); k = Kit(name); wm = _wood_mat(wood)
    swap = style != 'desk' and D > W * 1.05
    if swap: W, D = D, W; k.pre = _R('Z', 90)
    if style == 'desk': _table_desk(k, W, D, H, wm, _brass('satin'))
    elif style == 'side': _table_side(k, W, D, H, wm)
    else: _table_dining(k, W, D, H, wm)
    k.build(root); root['dims'] = (D, W, H) if swap else (W, D, H); return root

# ================================================================================================ round tables
def _round_marble(k, R, H, wm):
    """white marble disc with a full pencil edge on a brass cage: two hoops tied by zig-zag rods"""
    brass = _brass('satin'); coffee = R >= 0.3; t = 0.024 if coffee else 0.018; e = t / 2
    prof = [(0, H - t)] + [(R - e + e * math.sin(a), H - e - e * math.cos(a)) for a in (math.pi * i / 8 for i in range(9))] + [(0, H)]
    k.lathe(prof, segs=64 if coffee else 44, mat=_marble(), uv='planar', shade=1.0)
    tube = 0.0075 if coffee else 0.0055; Rc = R * (0.74 if coffee else 0.80); zt = H - t - tube; zb = tube; n = 5 if coffee else 3
    k.ring(Rc, tube, loc=(0, 0, zt), mat=brass, segs=48, sides=8); k.ring(Rc, tube, loc=(0, 0, zb), mat=brass, segs=48, sides=8)
    k.lathe([(Rc * 0.55, H - t - 0.004), (Rc + tube, H - t - 0.004), (Rc + tube, H - t - 0.0002), (Rc * 0.55, H - t - 0.0002)], segs=48, mat=brass, uv='cyl', closed=True)   # bearing plate under the stone
    rr = tube * 0.72; ph = math.pi / 2 + (math.pi / n if n % 2 == 0 else 0)
    for i in range(n):
        a = ph + TAU * i / n; top = (Rc * math.cos(a), Rc * math.sin(a), zt)
        for s in (-1, 1):
            b = a + s * math.pi / n; k.rod(top, (Rc * math.cos(b), Rc * math.sin(b), zb), rr, sides=8, mat=brass)
def _round_brass_tray(k, R, H, wm):
    """hammered brass tray with a rolled, lightly scalloped rim on a folding teak stand (crossed slats, brass rivets)"""
    brass = _brass('hammered'); pin = _brass('satin'); coffee = R >= 0.3
    rim_h = _clamp(0.07 * R, 0.014, 0.03); tk = 0.0022; zt = H - rim_h; lobes = 24 if coffee else 16; segs = lobes * 4
    Rf = R * 0.86                                                                 # flat bottom radius
    prof = [(0, zt), (Rf * 0.5, zt), (Rf, zt), (Rf + (R - Rf) * 0.45, zt + rim_h * 0.25), (R - 0.004, zt + rim_h * 0.8), (R - 0.001, H - 0.002), (R, H - 0.0005), (R - 0.002, H),
            (R - 0.005, H - 0.0015), (R - 0.006 - tk, zt + rim_h * 0.8), (Rf + (R - Rf) * 0.4 - tk, zt + rim_h * 0.3 + tk), (Rf - 0.004, zt + tk + 0.0012), (Rf - 0.012, zt + tk),
            (Rf * 0.78, zt + tk), (Rf * 0.775, zt + tk + 0.0009), (Rf * 0.765, zt + tk), (Rf * 0.5, zt + tk), (Rf * 0.495, zt + tk + 0.0009), (Rf * 0.485, zt + tk), (Rf * 0.16, zt + tk), (Rf * 0.15, zt + tk + 0.0012), (0, zt + tk + 0.0012)]
    def rmod(th, i): return 1.0 + (0.012 * (math.cos(lobes * th) - 1.0) if 3 <= i <= 9 else 0.0)
    k.lathe(prof, segs=segs, mat=brass, uv='cyl', rmod=rmod)
    n = 6 if coffee else 4; Rt_, Rb_ = R * 0.52, R * 0.64; sw, st_ = (0.032, 0.014) if coffee else (0.024, 0.011); hz = zt - 0.0005; zn = 0.026
    def cut(co): return (co[0], co[1], _clamp(co[2], 0.0, hz))                     # slat ends are sawn level with the floor / the tray
    tx = Rb_ / (Rb_ + Rt_)                                                        # where two crossing slats meet
    for i in range(n):
        for s in (-1, 1):                                                         # s = +1 slats rise anticlockwise (outer layer), -1 clockwise (inner layer)
            a0 = TAU * i / n + math.pi / n; a1 = a0 + s * TAU / n
            p0 = Vector((Rb_ * math.cos(a0), Rb_ * math.sin(a0), zn)); p1 = Vector((Rt_ * math.cos(a1), Rt_ * math.sin(a1), hz - zn))
            d = p1 - p0; Lg = d.length; ex = d / Lg; mid = (p0 + p1) / 2; rad = Vector((mid.x, mid.y, 0)).normalized(); ez = (rad - rad.dot(ex) * ex).normalized(); ey = ez.cross(ex)
            M = Matrix((ex, ey, ez)).transposed().to_4x4(); c = mid + ez * (s * (st_ / 2 + 0.0006)); ext = (zn + 0.012) / ex.z + sw * 0.35
            k.board((Lg + 2 * ext, sw, st_), tuple(c), 'x', wm, r=0.003, seg=2, rot=M, post=cut)
            if s > 0:                                                             # rivets through the crossing and the two hinged ends
                for q, rr_ in ((p0 + d * tx, 0.0065), (p0, 0.0055), (p1, 0.0055)):
                    rd = Vector((q.x, q.y, 0)).normalized(); k.rod(tuple(q - rd * (st_ + 0.0035)), tuple(q + rd * (st_ + 0.0035)), rr_, sides=10, mat=pin, ease=0.0015)
def _round_teak_drum(k, R, H, wm):
    """solid turned teak: a staved drum (coffee-table proportions) or a waisted pedestal (side-table proportions)"""
    segs = 64 if R >= 0.3 else 48
    if H / R < 1.5:                                                               # drum
        e = 0.012; rb = R * 0.93
        prof = [(0, 0), (rb - 0.006, 0), (rb, 0.006), (rb + 0.004, 0.03), (rb + 0.004, 0.045), (rb, 0.05)]
        for i in range(1, 9): z = _lerp(0.05, H - 0.07, i / 9.0); prof.append((_lerp(rb, R * 0.985, i / 9.0) + 0.012 * R * math.sin(math.pi * i / 9.0), z))
        prof += [(R * 0.985, H - 0.07), (R * 0.985 - 0.003, H - 0.066), (R * 0.985 - 0.003, H - 0.058), (R, H - 0.054), (R, H - e)]
        prof += [(R - e + e * math.cos(a), H - e + e * math.sin(a)) for a in (math.pi / 2 * i / 4 for i in range(1, 5))]
        k.lathe(prof, segs=segs, mat=wm, uv='wood', staves=max(8, int(round(TAU * R / 0.11))), cap=('planks', max(3, int(round(2 * R / 0.15)))))
    else:                                                                         # pedestal
        e = 0.008; tt = 0.032
        ctrl = [(0.0, 0.80), (0.04, 0.82), (0.10, 0.74), (0.20, 0.50), (0.34, 0.36), (0.50, 0.32), (0.66, 0.38), (0.80, 0.56), (0.90, 0.72), (1.0, 0.78)]
        body = _turn_profile(H - tt, R, ctrl, beads=[(0.50, 0.012, 0.06), (0.13, 0.008, 0.04)], n=26, foot=0.004, top_ext=0.0)
        prof = body[:-1] + [(R * 0.9, H - tt), (R, H - tt + 0.004), (R, H - e)] + [(R - e + e * math.cos(a), H - e + e * math.sin(a)) for a in (math.pi / 2 * i / 4 for i in range(1, 5))]
        k.lathe(prof, segs=segs, mat=wm, uv='wood', staves=max(6, int(round(TAU * R / 0.11))), cap=('planks', max(2, int(round(2 * R / 0.15)))))
def _round_cane(k, R, H, wm):
    """rattan drum: pole hoops and uprights with cane-wrapped joints, a woven cane skin and a glass top"""
    rat = _rattan(); cane = _cane(); gl = _glass(); bind = _rattan('#a57f4b'); coffee = R >= 0.3
    pr = 0.013 if coffee else 0.010; gt = 0.008; Rg = R; Rh = R - pr - 0.004; zt = H - gt - pr; zb = pr; segs = 56 if coffee else 40
    for z in (zb, zt): k.ring(Rh, pr, loc=(0, 0, z), mat=rat, segs=segs, sides=10, uv='cyl')
    if H > 0.34: k.ring(Rh - 0.002, pr * 0.8, loc=(0, 0, (zb + zt) / 2), mat=rat, segs=segs, sides=8, uv='cyl')
    Rs = Rh - pr * 0.35                                                           # the woven skin sits just inside the pole centres
    k.lathe([(Rs, zb), (Rs, zt)], segs=segs, mat=cane, uv='cyl', rref=round(TAU * Rs / CANE_PITCH) * CANE_PITCH / TAU)      # whole number of cells around
    k.lathe([(Rs, zt + pr * 0.25), (0, zt + pr * 0.25)], segs=segs, mat=cane, uv='planar')
    n = max(4, int(round(TAU * R / 0.26)))
    for i in range(n):
        a = TAU * (i + 0.5) / n; x, y = Rh * math.cos(a), Rh * math.sin(a)
        k.rod((x, y, zb), (x, y, zt), pr * 0.82, sides=10, mat=rat)
        for z in (zb, zt):                                                        # cane-strip binding at each joint
            k.lathe([(pr * 0.86, -0.016), (pr * 1.02, -0.013), (pr * 1.02, 0.013), (pr * 0.86, 0.016)], loc=(x, y, z + (0.02 if z == zb else -0.02)), segs=10, mat=bind, uv='cyl', rref=pr)
    e = gt / 2
    prof = [(0, H - gt)] + [(Rg - e + e * math.sin(a), H - e - e * math.cos(a)) for a in (math.pi * i / 6 for i in range(7))] + [(0, H)]
    k.lathe(prof, segs=segs, mat=gl, uv='planar')
def make_round_table(name, radius=0.44, height=0.4, style='marble', wood='#8a5a33'):
    """Round coffee / side table standing on z = 0 (radius 0.4-0.5 x height 0.38-0.42 = coffee table; radius 0.2-0.28 x height 0.5-0.6 = side table).
    'marble': white marble disc with a pencil edge on a brass cage (5 rod pairs; 3 = tripod for side tables). 'brass_tray': hammered brass tray
    with a rolled scalloped rim on a folding stand of crossed `wood` slats with brass rivets. 'teak_drum': solid turned `wood` -- a staved drum,
    or a waisted pedestal when height / radius >= 1.5. 'cane': rattan-pole drum with a woven cane skin and a glass top."""
    R, H = _clamp(float(radius), 0.12, 0.9), max(0.2, float(height)); root = new_root(name); k = Kit(name); wm = _wood_mat(wood)
    {'marble': _round_marble, 'brass_tray': _round_brass_tray, 'teak_drum': _round_teak_drum, 'cane': _round_cane}.get(style, _round_marble)(k, R, H, wm)
    k.build(root); root['dims'] = (2 * R, 2 * R, H); return root

# ================================================================================================ consoles / sideboards / dressers
def _panel_door(k, cx, zc, w, h, yf, wm, brass, hinge=-1, pull=True, rosette=True, studs=True, th=0.022):
    """frame-and-panel door (front face at y = yf): stiles + rails, recessed panel with a raised field, carved rosette, brass corner studs,
    two barrel hinges on the `hinge` side (-1 = left, +1 = right) and a drop-ring pull on the other stile"""
    fs = _clamp(0.15 * w, 0.036, 0.058); yc = yf + th / 2
    for sx in (-1, 1):
        inn = 'W' if sx > 0 else 'E'
        k.board((fs, th, h), (cx + sx * (w / 2 - fs / 2), yc, zc), 'z', wm, r=0.0022, big=[('S' + inn, 0.0045, 3)])
    for sz in (-1, 1):
        inn = 'B' if sz > 0 else 'T'
        k.board((w - 2 * fs + 0.001, th, fs), (cx, yc, zc + sz * (h / 2 - fs / 2)), 'x', wm, r=0.0022, big=[('S' + inn, 0.0045, 3)])
    pw, ph = w - 2 * fs, h - 2 * fs; rec = 0.011
    k.board((pw + 0.006, 0.008, ph + 0.006), (cx, yf + rec + 0.004, zc), 'z', wm, r=0, shade=0.9)
    fw, fh = pw - 0.036, ph - 0.036
    if fw > 0.05 and fh > 0.05:
        k.board((fw, 0.03, fh), (cx, yf + rec - 0.004, zc), 'z', wm, r=0.001, seg=1, big=[('S', 0.012, 1)], deform=lambda co: (co[0], co[1] * 0.3, co[2]))
        if rosette: _rosette(k, cx, yf + rec - 0.009, zc, _clamp(0.36 * min(fw, fh), 0.022, 0.078), wm)
    if studs:
        d = min(0.019, fs * 0.38)
        for sx in (-1, 1):
            for sz in (-1, 1): _stud(k, cx + sx * (w / 2 - fs / 2), yf, zc + sz * (h / 2 - fs / 2), brass, d)
    for sz in (-1, 1):
        zh = zc + sz * (h / 2 - min(0.11, h * 0.22)); xh = cx + hinge * (w / 2 + 0.0012)
        k.rod((xh, yf - 0.0025, zh - 0.026), (xh, yf - 0.0025, zh + 0.026), 0.0042, sides=8, mat=brass, ease=0.0015)
    if pull: _ring_pull(k, cx - hinge * (w / 2 - fs / 2), yf, zc + min(0.05, h * 0.12), brass, R=min(0.019, fs * 0.42))
def _console_antique(k, W, D, H, wood):
    """heirloom sideboard: corner posts on turned feet, moulded top, frieze drawers over frame-and-panel doors with carved rosettes, brass studs and ring pulls"""
    wm = _wood_mat(wood); brass = _brass('satin'); sh = _shadow()
    ov = 0.018; tt = 0.028; bm_t = 0.014; base_t = 0.026; leg_h = _clamp(0.2 * H, 0.11, 0.18); post = _clamp(0.04 + 0.008 * W, 0.044, 0.058)
    cw = W - 2 * ov; x0, x1 = -cw / 2, cw / 2; yf, yb = -D / 2 + ov, D / 2; z0 = leg_h + base_t; z1 = H - tt - bm_t
    # top with an eased front / side edge, bed moulding under it, base frame and feet
    _top_planks(k, W, D, tt, H, wm, n=max(1, int(round(D / 0.2))), Rt=0.009, Rb=0.004, Rc=0.012)
    k.board((cw + 0.022, D - ov + 0.011, bm_t), (0, (yf - 0.011 + yb) / 2, z1 + bm_t / 2), 'x', wm, r=0.0015, big=[('B-N', 0.009, 3)])
    k.board((cw + 0.026, D - ov + 0.013, base_t), (0, (yf - 0.013 + yb) / 2, leg_h + base_t / 2), 'x', wm, r=0.002, big=[('T-N', 0.011, 3), ('B-N', 0.004, 2)])
    ctrl = [(0.0, 0.30), (0.10, 0.36), (0.26, 0.48), (0.42, 0.46), (0.58, 0.30), (0.70, 0.27), (0.84, 0.36), (1.0, 0.45)]
    nmid = 0 if cw < 1.5 else 1 if cw < 2.3 else 2
    fx = [x0 + post / 2 + (cw - post) * i / (nmid + 1) for i in range(nmid + 2)]
    for x in fx:
        for y in (yf + post / 2, yb - post / 2 - 0.004): k.lathe(_turn_profile(leg_h, post * 1.1, ctrl, beads=[(0.64, 0.006, 0.07)], n=10), loc=(x, y, 0), segs=14, mat=wm, uv='wood')
    # carcass: posts, rails, panelled ends, back
    for x in (x0 + post / 2, x1 - post / 2):
        for y in (yf + post / 2, yb - post / 2): k.board((post, post, z1 - z0), (x, y, (z0 + z1) / 2), 'z', wm, r=0.003)
    tr, br = 0.03, 0.042; sl = yb - yf - 2 * post
    for sx in (-1, 1):
        xs = sx * (cw / 2 - 0.004 - 0.011)
        for zc_, hh in ((z1 - tr / 2, tr), (z0 + br / 2, br)): k.board((0.022, sl + 0.004, hh), (xs, (yf + yb) / 2, zc_), 'y', wm, r=0.002)
        k.board((0.01, sl + 0.004, z1 - z0 - tr - br + 0.004), (sx * (cw / 2 - 0.016), (yf + yb) / 2, (z0 + br + z1 - tr) / 2), 'z', wm, r=0, shade=0.92)
    k.board((cw - 2 * post + 0.004, 0.01, z1 - z0), (0, yb - 0.012, (z0 + z1) / 2), 'x', wm, r=0, shade=0.85)
    k.board((cw - 0.03, D - ov - 0.05, z1 - z0 - 0.004), (0, (yf + 0.034 + yb - 0.016) / 2, (z0 + z1) / 2), 'x', sh, r=0, uv='planar')
    # front: bays between posts
    ip = 0.04; iw = cw - 2 * post; nb = 1 if iw < 1.02 else 2 if iw < 1.9 else 3; bw = (iw - (nb - 1) * ip) / nb
    ry = yf + 0.0015; rd = 0.024; fy = yf + 0.004                                 # rails sit a hair behind the posts, fronts a little further in
    for b in range(1, nb): k.board((ip, post - 0.002, z1 - z0), (x0 + post + b * (bw + ip) - ip / 2, yf + 0.001 + (post - 0.002) / 2, (z0 + z1) / 2), 'z', wm, r=0.0025)
    ch = z1 - z0; drawers = ch > 0.42; dh = _clamp(0.2 * ch, 0.095, 0.135) if drawers else 0.0; dr = 0.022; gap = 0.002
    for b in range(nb):
        bx0 = x0 + post + b * (bw + ip); bx1 = bx0 + bw; bc = (bx0 + bx1) / 2
        k.board((bw + 0.003, rd, tr), (bc, ry + rd / 2, z1 - tr / 2), 'x', wm, r=0.002); k.board((bw + 0.003, rd, br), (bc, ry + rd / 2, z0 + br / 2), 'x', wm, r=0.002)
        zt = z1 - tr; zb = z0 + br
        if drawers:
            zd = zt - dh; k.board((bw + 0.003, rd, dr), (bc, ry + rd / 2, zd - dr / 2), 'x', wm, r=0.002)
            nd = 1 if bw < 0.62 else 2; dv = 0.028; dw = (bw - (nd - 1) * dv) / nd
            for i in range(nd):
                cx = bx0 + dw / 2 + i * (dw + dv)
                if i: k.board((dv, rd, dh), (cx - dw / 2 - dv / 2, ry + rd / 2, zd + dh / 2), 'z', wm, r=0.002)
                fw_, fh_ = dw - 2 * gap, dh - 2 * gap
                k.board((fw_, 0.02, fh_), (cx, fy + 0.01, zd + dh / 2), 'x', wm, r=0.002, big=[('S', 0.004, 2)])
                k.board((fw_ - 0.05, 0.02, fh_ - 0.044), (cx, fy - 0.0025, zd + dh / 2), 'x', wm, r=0.0008, seg=1, big=[('S', 0.009, 1)], deform=lambda co: (co[0], co[1] * 0.3, co[2]))
                for px in ((cx,) if fw_ < 0.46 else (cx - fw_ * 0.26, cx + fw_ * 0.26)): _ring_pull(k, px, fy - 0.0048, zd + dh / 2 + 0.01, brass, R=min(0.018, fh_ * 0.2))
            zt = zd - dr
        nd = 1 if bw < 0.56 else 2; dw = (bw - (nd + 1) * gap) / nd; dhh = zt - zb - 2 * gap
        for i in range(nd):
            cx = bx0 + gap + dw / 2 + i * (dw + gap); hinge = -1 if (i == 0) else 1
            _panel_door(k, cx, (zt + zb) / 2, dw, dhh, fy, wm, brass, hinge=hinge)
    # cusped apron between the front feet
    ah0, ah1 = 0.018, min(0.062, leg_h * 0.45)
    for a in range(len(fx) - 1):
        xa, xb = fx[a] + post * 0.42, fx[a + 1] - post * 0.42; half = (xb - xa) / 2; xc = (xa + xb) / 2
        if half < 0.12: continue
        def dep(u):
            q = 0.0
            for u0, u1 in ((0.46, 0.73), (0.73, 1.0)):
                t = _clamp((u - u0) / (u1 - u0), 0, 1); q += 0.5 * (1 - math.sqrt(max(0.0, 1 - t * t)))
            return ah0 + (ah1 - ah0) * q
        m = 44; low = [(xc + half * (2 * i / m - 1), -dep(abs(2 * i / m - 1))) for i in range(m + 1)]
        k.prism(low + [(xb, 0.0), (xa, 0.0)], 0.018, loc=(0, yf + 0.008, leg_h), mat=wm, grain='x', r=0.0025)
def _slide_door(k, cx, zc, w, h, yf, wm, cane, th=0.017, fs=0.04):
    """sliding door: slim frame with a woven cane panel let in behind a bead"""
    yc = yf + th / 2
    for sx in (-1, 1): k.board((fs, th, h), (cx + sx * (w / 2 - fs / 2), yc, zc), 'z', wm, r=0.003)
    for sz in (-1, 1): k.board((w - 2 * fs + 0.001, th, fs), (cx, yc, zc + sz * (h / 2 - fs / 2)), 'x', wm, r=0.003)
    k.board((w - 2 * fs + 0.006, 0.003, h - 2 * fs + 0.006), (cx, yf + 0.008, zc), 'x', cane, r=0, uv='planar')
def _console_cane(k, W, D, H, wood):
    """mid-century case on slim splayed legs with brass ferrules, woven-cane sliding doors with brass finger cups"""
    wm = _wood_mat(wood); cane = _cane(); brass = _brass('satin'); sh = _shadow()
    leg_h = _clamp(0.24 * H, 0.13, 0.21); tb = 0.021; z0 = leg_h; ch = H - z0
    k.board((W, D, tb), (0, 0, H - tb / 2), 'x', wm, r=0.0045, seg=3); k.board((W, D, tb), (0, 0, z0 + tb / 2), 'x', wm, r=0.0045, seg=3)
    for sx in (-1, 1): k.board((tb, D, ch - 2 * tb + 0.001), (sx * (W / 2 - tb / 2), 0, z0 + ch / 2), 'z', wm, r=0.0045, seg=3)
    iw = W - 2 * tb; ih = ch - 2 * tb; zc = z0 + ch / 2; yf = -D / 2
    k.board((iw + 0.004, 0.008, ih + 0.004), (0, D / 2 - 0.014, zc), 'x', wm, r=0, shade=0.85)
    k.board((iw - 0.002, D - 0.085, ih - 0.002), (0, (yf + 0.062 + D / 2 - 0.02) / 2, zc), 'x', sh, r=0, uv='planar')
    fs = 0.04; dt = 0.017; n = 2 if iw < 1.45 else 3 if iw < 1.95 else 4
    tracks = {2: (0, 1), 3: (1, 0, 1), 4: (1, 0, 0, 1)}[n]                      # 0 = front track, 1 = rear track
    nov = sum(1 for a, b in zip(tracks, tracks[1:]) if a != b); dw = (iw - 0.004 + nov * fs) / n; x = -iw / 2 + 0.002
    for i, trk in enumerate(tracks):
        yd = yf + 0.007 + trk * (dt + 0.004); cx = x + dw / 2
        _slide_door(k, cx, zc, dw, ih - 0.005, yd, wm, cane, th=dt, fs=fs)
        side = {2: (-1, 1), 3: (-1, 1, 1), 4: (-1, 1, -1, 1)}[n][i]                     # stile that carries the finger cup (always an exposed one)
        px = cx + side * (dw / 2 - fs / 2)
        _flush_pull(k, px, yd, zc, brass, r=0.016)
        x += dw - (fs if i < n - 1 and tracks[i + 1] != trk else 0)
    # under-frame and legs
    ix, iy = 0.075, 0.05; ry = D / 2 - iy; rx = W / 2 - ix; rail = (0.022, 0.042)
    for sy in (-1, 1): k.board((2 * rx, rail[0], rail[1]), (0, sy * ry, z0 - rail[1] / 2), 'x', wm, r=0.003)
    xs = [-rx, rx] if W < 1.9 else [-rx, 0.0, rx]
    for x in xs:
        k.board((rail[0], 2 * ry, rail[1]), (x, 0, z0 - rail[1] / 2), 'y', wm, r=0.003)
        for sy in (-1, 1):
            sp = (0.11 * leg_h * (1 if x > 0 else -1 if x < 0 else 0), 0.07 * leg_h * sy)
            _leg_round(k, x, sy * ry, z0 - 0.002, leg_h - 0.002, 0.0205, 0.0115, wm, brass, splay=sp, ferrule=min(0.04, leg_h * 0.22))
def _console_modern(k, W, D, H, wood):
    """light flat-fronted case on a recessed dark plinth: inset slab fronts with shadow gaps, slim brass bar pulls"""
    wm = _wood_mat(wood); brass = _brass('satin'); sh = _shadow(); dk = mat('cg_plinth', '#1c1a18', rough=0.5)
    pp = 0.0195; D = D - pp; k.pre = _T(0, pp / 2, 0)                                # built shallower and pushed back so the pulls end on the footprint line
    pl = _clamp(0.085 * H, 0.05, 0.08); tb = 0.022; gap = 0.003; yf = -D / 2
    k.board((W - 0.07, D - 0.075, pl), (0, 0.0175, pl / 2), 'x', dk, r=0.002, uv='planar')
    k.board((W, D, tb), (0, 0, H - tb / 2), 'x', wm, r=0.0022, vary=0.04)
    for sx in (-1, 1): k.board((tb, D, H - pl - tb + 0.0005), (sx * (W / 2 - tb / 2), 0, (pl + H - tb) / 2), 'z', wm, r=0.0022)
    k.board((W - 2 * tb + 0.001, D - 0.002, tb), (0, 0.001, pl + tb / 2), 'x', wm, r=0.0015)
    iw = W - 2 * tb; z0 = pl + tb; z1 = H - tb; ih = z1 - z0; zc = (z0 + z1) / 2
    k.board((iw + 0.004, 0.008, ih + 0.004), (0, D / 2 - 0.012, zc), 'x', wm, r=0, shade=0.85)
    k.board((iw - 0.001, D - 0.06, ih - 0.001), (0, (yf + 0.04 + D / 2 - 0.018) / 2, zc), 'x', sh, r=0, uv='planar')
    ft = 0.019; fy = yf + 0.0012 + ft / 2
    if iw < 0.68: bays = [('drawers', iw)]
    elif iw < 1.28: bays = [('doors', iw)]
    else:
        dwid = _clamp(iw * 0.3, 0.42, 0.56); rest = iw - dwid
        bays = [('doors', rest / 2), ('drawers', dwid), ('doors', rest / 2)] if iw >= 1.9 else [('doors', rest), ('drawers', dwid)]
    x = -iw / 2
    for kind, bw in bays:
        if kind == 'drawers':
            nd = 3 if ih > 0.5 else 2; fh = (ih - (nd + 1) * gap) / nd
            for i in range(nd):
                z = z0 + gap + fh / 2 + i * (fh + gap)
                k.board((bw - 2 * gap, ft, fh), (x + bw / 2, fy, z), 'x', wm, r=0.0016, vary=0.04)
                _bar_pull(k, x + bw / 2, yf + 0.0012, z + fh * 0.22, brass, length=min(0.16, bw * 0.4), vertical=False, sec=0.007, stand=0.019)
        else:
            nd = max(1, int(round(bw / 0.46))); fw = (bw - (nd + 1) * gap) / nd
            for i in range(nd):
                cx = x + gap + fw / 2 + i * (fw + gap)
                k.board((fw, ft, ih - 2 * gap), (cx, fy, zc), 'z', wm, r=0.0016, vary=0.04)
                side = 1 if (i % 2 == 0 and i < nd - 1) or (nd == 1) else -1       # pulls on the meeting edges of each pair
                _bar_pull(k, cx + side * (fw / 2 - 0.028), yf + 0.0012, z0 + ih * 0.62, brass, length=0.15, vertical=True, sec=0.007, stand=0.019)
        x += bw
def _console_open(k, W, D, H, wood):
    """console table: plank top, drawers in the apron, straight legs that taper below a low shelf"""
    wm = _wood_mat(wood); brass = _brass('satin'); sh = _shadow()
    s = _clamp(0.034 + 0.006 * W, 0.038, 0.05); t = 0.026; ov = 0.025; ap_h = _clamp(0.15 * H, 0.085, 0.125); L = H - t
    lx = W / 2 - ov - s / 2; yfl = -D / 2 + ov + s / 2; ybl = D / 2 - 0.004 - s / 2; zs = _clamp(0.21 * H, 0.12, 0.2); sht = 0.02
    _top_planks(k, W, D, t, H, wm, n=max(1, int(round(D / 0.17))), Rt=0.006, Rb=0.003, Rc=0.012)
    xs = [-lx, lx] if W <= 1.7 else [-lx, 0.0, lx]
    for x in xs:
        for y in (yfl, ybl): _leg_taper(k, x, y, L, L, s, wm, f=0.66, keep=L - zs + sht + 0.012, outer=(x != 0, True))
    set_in = 0.004; ap_t = 0.02
    for a in range(len(xs) - 1):
        xa, xb = xs[a] + s / 2 - 0.002, xs[a + 1] - s / 2 + 0.002
        k.board((xb - xa, ap_t, ap_h), ((xa + xb) / 2, ybl + s / 2 - set_in - ap_t / 2, L - ap_h / 2), 'x', wm, r=0.0025)
        span = xb - xa; n = 2 if (len(xs) == 3 or span < 1.25) else 3
        if span < 0.5: n = 1
        _drawer_row(k, xa, xb, L - ap_h, L, yfl - s / 2 + set_in, wm, brass, n, pull='ring' if _lum(wood) < 0.07 else 'knob', dark=sh)
    for x in (-lx, lx): k.board((ap_t, ybl - yfl - s + 0.004, ap_h), ((1 if x > 0 else -1) * (lx + s / 2 - set_in - ap_t / 2), (yfl + ybl) / 2, L - ap_h / 2), 'y', wm, r=0.0025)
    # shelf notched round the legs (one board per span so that the grain reads as planks)
    y0, y1 = yfl - s / 2 + 0.006, ybl + s / 2 - 0.006; e = s / 2 + 0.0005
    ol = [(-lx + e, y0), (lx - e, y0), (lx - e, yfl + e), (lx + s / 2 - 0.006, yfl + e), (lx + s / 2 - 0.006, ybl - e), (lx - e, ybl - e), (lx - e, y1),
          (-lx + e, y1), (-lx + e, ybl - e), (-lx - s / 2 + 0.006, ybl - e), (-lx - s / 2 + 0.006, yfl + e), (-lx + e, yfl + e)]
    k.prism([(x, -y) for x, y in ol][::-1], sht, loc=(0, 0, zs - sht), mat=wm, grain='x', r=0.003, rot=_R('X', 90))
def make_console(name, width, depth=0.4, height=0.82, style='antique', wood='#4a2c1a'):
    """Sideboard / console / dresser against a wall (back at +Y, fronts facing -Y), any width 0.45 .. 2.6 m.
    'antique': dark heirloom piece -- corner posts on turned feet, moulded top, cusped apron, frieze drawers (when tall enough) over
               frame-and-panel doors with carved lotus rosettes, brass corner studs, barrel hinges and drop-ring pulls; 1-3 bays by width.
    'cane':    mid-century case with 2-4 woven-cane sliding doors (brass finger cups) on slim splayed legs with brass ferrules.
    'modern':  flat inset fronts with 3 mm shadow gaps on a recessed dark plinth, slim brass bar pulls; < 0.7 m wide = chest of drawers,
               wider = doors, >= 1.3 m = doors + a bank of drawers.
    'open':    console table: plank top, 2-4 small drawers in the apron (knobs; ring pulls on dark wood), low shelf, legs tapering below it."""
    W, D, H = _clamp(float(width), 0.4, 3.2), _clamp(float(depth), 0.22, 0.9), max(0.4, float(height)); root = new_root(name); k = Kit(name)
    {'antique': _console_antique, 'cane': _console_cane, 'modern': _console_modern, 'open': _console_open}.get(style, _console_antique)(k, W, D, H, wood)
    k.build(root); root['dims'] = (W, D, H); return root

# ================================================================================================ nightstands
def make_nightstand(name, width=0.42, depth=0.42, height=0.55, style='teak', wood='#8a5a33'):
    """Bedside table, front facing -Y.
    'teak': one drawer over an open shelf, small brass knob, short turned legs.  'oak': two flat drawers with shadow gaps, small brass knobs,
    slim tapered legs (pass a light `wood`, e.g. '#c7a274').  'cane': softly rounded mid-century case, drawer front with a woven-cane inset
    over an open shelf, splayed round legs with brass ferrules."""
    W, Dn, H = _clamp(float(width), 0.3, 0.9), _clamp(float(depth), 0.28, 0.7), max(0.32, float(height)); root = new_root(name); k = Kit(name)
    ov = 0.008 if style == 'teak' else 0.0; kd = {'teak': 0.024, 'oak': 0.021}.get(style, 0.019)
    kn = kd * _KNOB_PROJ - ov - 0.0015; D = Dn - kn; k.pre = _T(0, kn / 2, 0)      # the case is built kn shallower and pushed back: the knob ends on the footprint line
    wm = _wood_mat(wood); brass = _brass('satin'); sh = _shadow(); tb = 0.018; yf = -D / 2
    leg_h = _clamp(0.24 * H, 0.09, 0.15); z0 = leg_h; ch = H - z0; rr = 0.011 if style == 'cane' else 0.004 if style == 'teak' else 0.0022
    # case: top, two sides, bottom, back
    k.board((W, D, tb), (0, 0, H - tb / 2), 'x', wm, r=0.0025, big=[('ES,WS', rr * 1.4, 3), ('T-N', min(rr, 0.006), 3), ('B-N', min(rr, 0.004) * 0.6, 2)] if style != 'oak' else ())
    cw = W - 2 * ov; cd = D - ov
    for sx in (-1, 1):
        fr = 'S' + ('E' if sx > 0 else 'W')
        k.board((tb, cd, ch - tb + 0.0005), (sx * (cw / 2 - tb / 2), ov / 2, z0 + (ch - tb) / 2), 'z', wm, r=0.0025, big=[(fr, rr, 3)] if style == 'cane' else ())
    iw = cw - 2 * tb; z1 = H - tb; zb = z0 + tb
    k.board((iw + 0.001, cd - 0.002, tb), (0, ov / 2 + 0.001, z0 + tb / 2), 'x', wm, r=0.002)
    k.board((iw + 0.004, 0.008, z1 - zb + 0.004), (0, D / 2 - 0.012, (zb + z1) / 2), 'z', wm, r=0, shade=0.88)
    fy = yf + ov + 0.0015; ft = 0.018; gap = 0.003 if style == 'oak' else 0.002
    if style == 'oak':
        nd = 2; fh = (z1 - zb - (nd + 1) * gap) / nd
        k.board((iw - 0.002, cd - 0.05, z1 - zb - 0.002), (0, (fy + 0.03 + D / 2 - 0.016) / 2, (zb + z1) / 2), 'x', sh, r=0, uv='planar')
        for i in range(nd):
            z = zb + gap + fh / 2 + i * (fh + gap)
            k.board((iw - 2 * gap, ft, fh), (0, fy + ft / 2, z), 'x', wm, r=0.0016, vary=0.04); _knob(k, 0, fy, z + fh * 0.12, brass, d=kd)
    else:
        dh = _clamp(0.34 * (z1 - zb), 0.10, 0.16); zd = z1 - dh; fh = dh - 2 * gap; zc = zd + dh / 2
        k.board((iw + 0.001, cd - 0.012, 0.014), (0, ov / 2 + 0.006, zd - 0.007), 'x', wm, r=0.002)                    # shelf under the drawer
        k.board((iw - 0.002, cd - 0.05, dh - 0.002), (0, (fy + 0.03 + D / 2 - 0.016) / 2, zc), 'x', sh, r=0, uv='planar')
        if style == 'cane':
            fs = 0.026; fw = iw - 2 * gap
            for sx in (-1, 1): k.board((fs, ft, fh), (sx * (fw / 2 - fs / 2), fy + ft / 2, zc), 'z', wm, r=0.0025)
            for sz in (-1, 1): k.board((fw - 2 * fs + 0.001, ft, fs), (0, fy + ft / 2, zc + sz * (fh / 2 - fs / 2)), 'x', wm, r=0.0025)
            k.board((fw - 2 * fs + 0.005, 0.003, fh - 2 * fs + 0.005), (0, fy + 0.0075, zc), 'x', _cane(), r=0, uv='planar')
            _knob(k, 0, fy, zc + fh / 2 - fs / 2, brass, d=kd)
        else:
            k.board((iw - 2 * gap, ft, fh), (0, fy + ft / 2, zc), 'x', wm, r=0.002, big=[('S', 0.0035, 2)]); _knob(k, 0, fy, zc, brass, d=kd)
    # legs
    ins = 0.035 if style != 'oak' else 0.03; lx, ly = W / 2 - ins, D / 2 - ins
    for sx in (-1, 1):
        for sy in (-1, 1):
            if style == 'cane': _leg_round(k, sx * lx, sy * ly, z0 + 0.001, leg_h + 0.001, 0.017, 0.0105, wm, brass, splay=(0.10 * leg_h * sx, 0.10 * leg_h * sy), ferrule=min(0.03, leg_h * 0.24), segs=14)
            elif style == 'oak': _leg_taper(k, sx * (W / 2 - 0.028), sy * (D / 2 - 0.028), z0 + 0.001, leg_h + 0.001, 0.03, wm, f=0.6, r=0.0025)
            else:
                ctrl = [(0.0, 0.26), (0.12, 0.30), (0.45, 0.40), (0.72, 0.50), (0.80, 0.50), (0.88, 0.36), (1.0, 0.44)]
                k.lathe(_turn_profile(leg_h, 0.042, ctrl, beads=[(0.84, 0.0045, 0.10)], n=10, top_ext=0.002), loc=(sx * lx, sy * ly, 0), segs=14, mat=wm, uv='wood')
    k.build(root); root['dims'] = (W, Dn, H); return root

# ================================================================================================ utility counter
def _sink(k, cx, cy, ztop, sw, sd, depth, steel, dark):
    """inset stainless bowl (rounded corners) with a flat rim lying on the counter, waste, and a goose-neck mixer tap behind it"""
    rim = 0.02; bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(sw, sd, depth), verts=bm.verts)
    hs = (sw / 2, sd / 2, depth / 2)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z > 0.5], context='FACES')
    bmesh.ops.bevel(bm, geom=_sel_edges(bm, 'V', hs), offset=min(0.055, sw * 0.2, sd * 0.2), segments=5, profile=0.5, affect='EDGES')
    bot = [e for e in bm.edges if all(abs(v.co.z + hs[2]) < 1e-6 for v in e.verts) and len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.9]
    bmesh.ops.bevel(bm, geom=bot, offset=min(0.03, depth * 0.3), segments=3, profile=0.5, affect='EDGES')
    top = [e for e in bm.edges if e.is_boundary]
    r1 = bmesh.ops.extrude_edge_only(bm, edges=top); nv = [g for g in r1['geom'] if isinstance(g, bmesh.types.BMVert)]
    for v in nv:                                                                    # push the new loop outwards to form the rim
        d = Vector((v.co.x, v.co.y, 0)); ax = max(abs(d.x) - (hs[0] - 0.055), 0.0); ay = max(abs(d.y) - (hs[1] - 0.055), 0.0)
        nrm = Vector((math.copysign(ax, d.x), math.copysign(ay, d.y), 0)); nrm = nrm.normalized() if nrm.length > 1e-9 else Vector((math.copysign(1, d.x) if abs(d.x) / hs[0] > abs(d.y) / hs[1] else 0, math.copysign(1, d.y) if abs(d.x) / hs[0] <= abs(d.y) / hs[1] else 0, 0))
        v.co += nrm * rim; v.co.z += 0.0016
    edge2 = [g for g in r1['geom'] if isinstance(g, bmesh.types.BMEdge)]
    r2 = bmesh.ops.extrude_edge_only(bm, edges=edge2)
    for v in [g for g in r2['geom'] if isinstance(g, bmesh.types.BMVert)]: v.co.z -= 0.0022
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum(f.normal.z for f in bm.faces if abs(f.calc_center_median().z + hs[2]) < 1e-4) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)   # the visible side is the inside
    bm.normal_update(); bm.verts.index_update(); arr = _planar_arrays(bm); bm.free()
    k._emit(*arr, steel, _T(cx, cy, ztop - depth / 2 + 0.0006))
    zb = ztop - depth + 0.0006
    k.lathe([(0.028, 0.0002), (0.028, 0.002), (0.022, 0.0026), (0.02, 0.0012), (0.006, 0.0008)], loc=(cx, cy, zb), segs=20, mat=steel, uv='cyl')
    k.lathe([(0.006, 0.0009), (0, 0.0009)], loc=(cx, cy, zb), segs=12, mat=dark, uv='planar')
    # mixer tap
    tx, ty = cx, cy + sd / 2 + rim + 0.03; R = 0.075; h1 = 0.24; pr = 0.0115
    k.lathe([(0.026, 0), (0.026, 0.004), (0.022, 0.008), (0.021, 0.05), (0.018, 0.056), (pr + 0.001, 0.06)], loc=(tx, ty, ztop), segs=18, mat=steel, uv='cyl')
    pts = [(tx, ty, ztop + 0.05), (tx, ty, ztop + h1)] + [(tx, ty - R + R * math.cos(a), ztop + h1 + R * math.sin(a)) for a in (math.pi * i / 10 for i in range(1, 11))] + [(tx, ty - 2 * R, ztop + h1 - 0.035)]
    k.tube(pts, pr, sides=12, mat=steel)
    k.lathe([(pr + 0.0015, 0), (pr + 0.0015, 0.018), (pr, 0.02)], loc=(tx, ty - 2 * R, ztop + h1 - 0.052), segs=12, mat=steel, uv='cyl')
    k.rod((tx + 0.02, ty, ztop + 0.034), (tx + 0.05, ty, ztop + 0.04), 0.008, sides=10, mat=steel, ease=0.002)
    k.rod((tx + 0.046, ty, ztop + 0.04), (tx + 0.062, ty - 0.004, ztop + 0.115), 0.0045, 0.0035, sides=8, mat=steel, ease=0.0015)
def make_counter(name, width, depth=0.6, height=0.88, color='#e7e2d6', top='#d9d4c8', sink=False, upstand=True, sink_x=0.0):
    """Plain utility run of base cabinets (laundry / wet kitchen) against a wall, fronts facing -Y: painted slab doors (`color`) with slim steel
    bar pulls, recessed dark plinth, stone top (`top`) with a 2.4 cm front overhang and (upstand=True) a 7 cm upstand at the back (dims / height refer to the worktop).
    sink=True insets a stainless bowl with a goose-neck mixer tap, centred at x = sink_x."""
    W, D, H = _clamp(float(width), 0.3, 6.0), _clamp(float(depth), 0.35, 1.2), max(0.5, float(height)); root = new_root(name); k = Kit(name)
    pt = _paint(color); st = _stone(top); steel = _steel(); sh = _shadow(); dk = _paint(_scale_col(color, 0.22), rough=0.6)
    tt = 0.03; kick = 0.10; ovf = 0.024; yf = -D / 2 + ovf; ft = 0.019; yb = D / 2; z0 = kick; z1 = H - tt; bt = 0.018
    k.board((W - 0.012, D - ovf - 0.075, kick), (0, (yf + 0.06 + yb - 0.015) / 2, kick / 2), 'x', dk, r=0.002, uv='planar')
    for sx in (-1, 1): k.board((bt, yb - yf - ft - 0.001, z1 - z0), (sx * (W / 2 - 0.003 - bt / 2), (yf + ft + 0.001 + yb) / 2, (z0 + z1) / 2), 'z', pt, r=0.0015, uv='planar')
    k.board((W - 0.006 - 2 * bt, yb - yf - ft - 0.001, bt), (0, (yf + ft + 0.001 + yb) / 2, z0 + bt / 2), 'x', pt, r=0.0015, uv='planar')
    k.board((W - 0.006 - 2 * bt, 0.008, z1 - z0), (0, yb - 0.006, (z0 + z1) / 2), 'x', pt, r=0, uv='planar')
    k.board((W - 0.012 - 2 * bt, 0.004, z1 - z0 - bt - 0.004), (0, yf + ft + 0.006, (z0 + bt + z1) / 2), 'x', sh, r=0, uv='planar')
    gap = 0.003; n = max(1, int(round((W - 0.006) / 0.48))); fw = (W - 0.006 - (n - 1) * gap) / n; fh = z1 - z0 - 0.004
    for i in range(n):
        cx = -W / 2 + 0.003 + fw / 2 + i * (fw + gap); k.board((fw, ft, fh), (cx, yf + ft / 2, z0 + fh / 2), 'z', pt, r=0.0022, uv='planar')
        side = 1 if (i % 2 == 0 and i < n - 1) else -1
        _bar_pull(k, cx + side * (fw / 2 - 0.035), yf, z0 + fh - 0.12, steel, length=0.13, vertical=True, sec=0.009, stand=0.023)
    zc = H - tt / 2; Rt, Rb, Rc = 0.004, 0.002, 0.006
    sw, sd, sdep = min(0.5, W - 0.2), min(0.4, D - 0.21), 0.19; has_sink = bool(sink) and sw > 0.2 and sd > 0.2
    if not has_sink: k.board((W, D, tt), (0, 0, zc), 'x', st, r=0.0015, big=[('ES,WS', Rc, 3), ('T-N', Rt, 3), ('B-N', Rb, 2)], uv='planar', shade=1.0)
    else:
        sx0 = _clamp(float(sink_x), -W / 2 + sw / 2 + 0.08, W / 2 - sw / 2 - 0.08); sy0 = -D / 2 + 0.075 + sd / 2; hw, hd = sw / 2 + 0.006, sd / 2 + 0.006
        ya, yb2 = sy0 - hd, sy0 + hd; xa, xb = sx0 - hw, sx0 + hw
        k.board((W, ya + D / 2, tt), (0, (ya - D / 2) / 2, zc), 'x', st, r=0, big=[('ES,WS', Rc, 3), ('T-N', Rt, 3), ('B-N', Rb, 2)], uv='planar', shade=1.0)
        k.board((W, D / 2 - yb2, tt), (0, (yb2 + D / 2) / 2, zc), 'x', st, r=0, big=[('T-NS', Rt, 3), ('B-NS', Rb, 2)], uv='planar', shade=1.0)
        k.board((xa + W / 2, yb2 - ya, tt), ((xa - W / 2) / 2, sy0, zc), 'x', st, r=0, big=[('TW', Rt, 3), ('BW', Rb, 2)], uv='planar', shade=1.0)
        k.board((W / 2 - xb, yb2 - ya, tt), ((xb + W / 2) / 2, sy0, zc), 'x', st, r=0, big=[('TE', Rt, 3), ('BE', Rb, 2)], uv='planar', shade=1.0)
        _sink(k, sx0, sy0, H, sw, sd, sdep, steel, sh)
    if upstand: k.board((W, 0.018, 0.07), (0, D / 2 - 0.009, H + 0.035 - 0.0005), 'x', st, r=0.0015, big=[('TS', 0.003, 2)], uv='planar', shade=1.0)
    k.build(root); root['dims'] = (W, D, H); root['top_z'] = H; return root

# ================================================================================================ demo
DEMO = {
    'dining': lambda: [make_table('Dining table', 2.2, 1.0, 0.76, 'dining', '#8a5a33')],
    'desk_side': lambda: [make_table('Writing desk', 1.35, 0.5, 0.74, 'desk', '#c7a274'), make_table('Side table', 0.8, 0.45, 0.6, 'side', '#8a5a33')],
    'round_coffee': lambda: [make_round_table('Marble coffee table', 0.44, 0.40, 'marble'), make_round_table('Brass tray table', 0.40, 0.40, 'brass_tray'),
                             make_round_table('Teak drum table', 0.42, 0.40, 'teak_drum'), make_round_table('Cane drum table', 0.42, 0.40, 'cane')],
    'round_side': lambda: [make_round_table('Marble side table', 0.21, 0.55, 'marble'), make_round_table('Brass tray side table', 0.23, 0.52, 'brass_tray'),
                           make_round_table('Teak pedestal', 0.21, 0.55, 'teak_drum', '#4a2c1a'), make_round_table('Cane side table', 0.22, 0.52, 'cane')],
    'console_antique': lambda: [make_console('Antique sideboard', 1.63, 0.49, 0.90, 'antique', '#4a2c1a')],
    'console_cane': lambda: [make_console('Cane sideboard', 1.6, 0.42, 0.78, 'cane', '#8a5a33')],
    'console_modern': lambda: [make_console('Oak sideboard', 1.6, 0.42, 0.78, 'modern', '#c7a274')],
    'console_open': lambda: [make_console('Console table', 1.3, 0.34, 0.8, 'open', '#8a5a33')],
    'nightstands': lambda: [make_nightstand('Nightstand teak', style='teak'), make_nightstand('Nightstand oak', style='oak', wood='#c7a274'), make_nightstand('Nightstand cane', style='cane')],
    'counter': lambda: [make_counter('Utility counter', 1.9, 0.6, 0.88, sink=True)],
}
def _row(roots, gap=0.25):
    x = 0.0
    for r in roots: w = r['dims'][0]; r.location.x = x + w / 2; x += w + gap
    return roots
if __name__ == '__main__':
    import subprocess
    groups = [g for g in sys.argv[1:] if g in DEMO] or list(DEMO)
    for g in groups: reset_scene(); thumb(_row(DEMO[g]()), 'proc_casegoods_' + g)
    tdir = os.path.join(ASSETS, 'thumbs'); have = [os.path.join(tdir, 'proc_casegoods_%s.jpg' % g) for g in DEMO]; have = [p for p in have if os.path.exists(p)]
    if len(have) >= 2:                                                         # contact sheet of every group thumbnail -> proc_casegoods.jpg (2 columns)
        if len(have) % 2: have.append(have[-1])
        cmd = ['ffmpeg', '-y', '-loglevel', 'error']
        for p in have: cmd += ['-i', p]
        rows = len(have) // 2; fc = ''.join('[%d][%d]hstack[r%d];' % (2 * i, 2 * i + 1, i) for i in range(rows)) + ''.join('[r%d]' % i for i in range(rows)) + 'vstack=inputs=%d' % rows
        subprocess.run(cmd + ['-filter_complex', fc if rows > 1 else '[0][1]hstack', os.path.join(tdir, 'proc_casegoods.jpg')], check=True)
        print('THUMB', os.path.join(tdir, 'proc_casegoods.jpg'), flush=True)
