"""Procedural beds with real-looking bedding (see common.py for the module CONTRACT).

    make_bed(name, width=1.8, length=2.05, style='upholstered', head_color='#c17a58', cover_color='#f1eadb',
             runner_color=None, accent_color=None, wood='#4a2c1a', pillows=2, tuck='') -> root Empty
    surface(slot) -> Poly Haven texture-set id used for a slot of S/assets/manifest_surfaces.json (or None -> procedural)

Metres, Z up. The bed stands on z=0 inside the plan rectangle width x length centred on the origin, headboard at +Y (back face on
y=+length/2), foot at -Y. Styles: 'upholstered' (channel-padded fabric headboard + padded rails on tapered legs), 'cane' (slim teak
frame, arched headboard with woven cane panels), 'teak' (antique: turned posts, scalloped carved crest, spindle galleries, footboard),
'simple' (plain single bed). Bedding is built analytically (no cloth simulation): a rounded mattress under a fitted sheet, a duvet/quilt
that rolls over the mattress edge and hangs in irregular folds with a turned-back head end, plump pillows, optional runner + cushions.

Materials (get-or-create by name): '<name> cover' (duvet top, UV-mapped in METRES of cloth so a block print can follow the folds),
'<name> cover reverse', '<name> runner', '<name> accent', '<name> headboard'; shared: 'bed sheet', 'bed pillow', 'bed wood <hex>', ...
Scanned Poly Haven sets are used when the manifest provides the slot (fabric_cotton/linen/velvet/boucle, wood_teak_dark/wood_teak/
wood_oak_light, metal_brass) or a default set is already on disk; otherwise everything falls back to procedural Principled materials,
so the module never needs the manifest or a download (BED_NO_SCANS=1 forces the procedural look).
"""
import bpy, bmesh, math, os, sys, json, zlib, struct
import numpy as np
from mathutils import Vector, Matrix

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)
from common import col, mat, pbr, add_bump, box, cyl, smooth, finish, new_root, adopt, thumb, reset_scene, obj_from_bm, P, S, ASSETS

GEN = os.path.join(ASSETS, 'gen', 'beds')
STYLES = ('upholstered', 'cane', 'teak', 'simple')
CANE_COLOR = '#c9a26b'

# ================================================================================================ small helpers
def _hex(c):
    """sRGB hex key of a colour given as '#rrggbb' or linear rgb"""
    if isinstance(c, str): return '#' + c.lstrip('#').lower()
    return '#%02x%02x%02x' % tuple(int(round(255 * min(1.0, max(0.0, x * 12.92 if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055)))) for x in c[:3])
def _lum(c): r, g, b = col(c); return 0.2126 * r + 0.7152 * g + 0.0722 * b
def _mix(a, b, t): a = col(a); b = col(b); return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))
def _seed(*parts): return zlib.crc32(repr(parts).encode()) & 0x7fffffff
def _sstep(x, a=0.0, b=1.0):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0); return t * t * (3 - 2 * t)

class _Noise:
    """seeded, tileable 2-D gradient noise (vectorised numpy), values in about [-1, 1]"""
    def __init__(self, seed, n=89):
        rs = np.random.RandomState(seed & 0x7fffffff); self.n = n; self.a = rs.rand(n, n) * 2 * np.pi
    def __call__(self, x, y):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        xi = np.floor(x).astype(np.int64); yi = np.floor(y).astype(np.int64); fx = x - xi; fy = y - yi; n = self.n
        def g(ix, iy, dx, dy):
            a = self.a[ix % n, iy % n]; return np.cos(a) * dx + np.sin(a) * dy
        u = fx * fx * fx * (fx * (fx * 6 - 15) + 10); v = fy * fy * fy * (fy * (fy * 6 - 15) + 10)
        n0 = g(xi, yi, fx, fy) * (1 - u) + g(xi + 1, yi, fx - 1, fy) * u
        n1 = g(xi, yi + 1, fx, fy - 1) * (1 - u) + g(xi + 1, yi + 1, fx - 1, fy - 1) * u
        return (n0 * (1 - v) + n1 * v) * 1.5
    def fbm(self, x, y, octaves=3, gain=0.5, lac=2.03):
        s = 0.0; a = 1.0; f = 1.0; tot = 0.0
        for i in range(octaves): s = s + a * self(x * f + 17.3 * i, y * f - 9.1 * i); tot += a; a *= gain; f *= lac
        return s / tot

# ================================================================================================ surfaces / materials
_MAN = {'mtime': None, 'slots': {}}
_DISK = {   # scanned sets used (when already downloaded) if the manifest is missing or lacks the slot - the same picks as the other furniture modules
    'fabric_cotton': ('cotton_jersey', 'rough_linen'), 'fabric_linen': ('rough_linen', 'cotton_jersey'), 'fabric_velvet': ('velour_velvet',),
    'fabric_boucle': ('curly_teddy_natural',), 'wood_teak_dark': ('rosewood_veneer1', 'teak_veneer', 'walnut_veneer'),
    'wood_teak': ('teak_veneer', 'walnut_veneer', 'oak_veneer_01'), 'wood_oak_light': ('oak_veneer_01', 'oak_veneer_03', 'teak_veneer')}
USE_SCANS = not os.environ.get('BED_NO_SCANS')          # BED_NO_SCANS=1 forces the procedural fallback materials
def _manifest():
    """{slot: entry dict with 'id'} from S/assets/manifest_surfaces.json (re-read when the file changes); {} when missing / unreadable.
    Accepts {slot: id | {...} | [...]}, the same nested under 'slots' / 'surfaces' / 'materials' / 'entries', or a list of {'slot': ..}."""
    path = os.path.join(ASSETS, 'manifest_surfaces.json')
    try: mt = os.path.getmtime(path)
    except OSError: mt = -1
    if mt != _MAN['mtime']:
        slots = {}
        if mt != -1:
            try:
                d = json.load(open(path))
                for k in ('slots', 'surfaces', 'materials', 'entries'):
                    if isinstance(d, dict) and isinstance(d.get(k), (dict, list)): d = d[k]; break
                items = d.items() if isinstance(d, dict) else [((e.get('slot') or e.get('name')), e) for e in d if isinstance(e, dict)]
                for k, v in items:
                    if isinstance(v, (list, tuple)): v = next((x for x in v if isinstance(x, (str, dict))), None)
                    if isinstance(v, str): v = {'id': v}
                    if not isinstance(v, dict) or not isinstance(k, str) or v.get('rejected') or v.get('verified', True) is False: continue
                    tid = next((v[x] for x in ('id', 'tex', 'tex_id', 'texture', 'texture_id', 'ph_id', 'asset') if isinstance(v.get(x), str)), None)
                    if tid and k not in slots: slots[k] = dict(v, id=tid)
            except Exception: slots = {}
        _MAN.update(mtime=mt, slots=slots)
    return _MAN['slots']
def _on_disk(tex_id):
    try:
        maps = json.load(open(os.path.join(ASSETS, 'tex', tex_id, 'maps.json'))); return isinstance(maps.get('Diffuse'), str) and os.path.exists(maps['Diffuse'])
    except Exception: return False
_PH_DIMS = {}
def _tex_dim(tex_id, default):
    """real-world size (m) of one repeat of a Poly Haven set, from the catalogue"""
    if not _PH_DIMS:
        try: _PH_DIMS.update({k: v.get('dimensions') for k, v in json.load(open(os.path.join(ASSETS, 'ph_textures.json'))).items()})
        except Exception: pass
        _PH_DIMS['_'] = None
    d = _PH_DIMS.get(tex_id)
    try: return float(d[0]) / 1000.0 if d and d[0] else default
    except Exception: return default
def _entry(slot):
    """{'id': texture-set id, 'tile': metres per repeat or None} for a slot: manifest entry if its set is downloaded, else the first
    default set found on disk, else None"""
    if not USE_SCANS: return None
    e = _manifest().get(slot)
    if e and _on_disk(e['id']):
        return {'id': e['id'], 'tile': next((float(e[k]) for k in ('tile', 'tile_m', 'size_m', 'size') if isinstance(e.get(k), (int, float)) and not isinstance(e.get(k), bool) and e[k] > 0), None)}
    for tid in _DISK.get(slot, ()):
        if _on_disk(tid): return {'id': tid, 'tile': None}
    return None
def surface(slot):
    """Poly Haven texture-set id to use for a surface slot ('fabric_cotton', 'fabric_linen', 'fabric_velvet', 'fabric_boucle',
    'wood_teak_dark', 'wood_teak', 'wood_oak_light', 'metal_brass', ...): the entry of S/assets/manifest_surfaces.json when that set is
    downloaded (S/assets/tex/<id>/maps.json), else a default set already on disk, else None - callers then build a procedural
    Principled material (mat() + bump), so the module never depends on the manifest or on any download."""
    e = _entry(slot); return e['id'] if e else None
def _first(*slots):
    for s in slots:
        e = _entry(s)
        if e: return e
    return None
_TEXSTAT = {}
def _tex_stat(tex_id, saturation=1.0):
    """{'mean': linear rgb mean of the diffuse after an HSV saturation scale, 'grain': 'u'|'v' image axis the fibres run along}"""
    key = (tex_id, round(saturation, 3))
    if key in _TEXSTAT: return _TEXSTAT[key]
    st = {'mean': None, 'grain': 'v'}
    try:
        maps = json.load(open(os.path.join(ASSETS, 'tex', tex_id, 'maps.json')))
        im = bpy.data.images.load(maps['Diffuse'], check_existing=False); im.scale(64, 64)
        px = np.empty(64 * 64 * 4, np.float32); im.pixels.foreach_get(px); bpy.data.images.remove(im)
        px = px.reshape(64, 64, 4)[:, :, :3].astype(np.float64)
        g = px.mean(2); st['grain'] = 'v' if np.abs(np.diff(g, axis=1)).mean() >= np.abs(np.diff(g, axis=0)).mean() else 'u'
        lin = np.where(px <= 0.04045, px / 12.92, ((px + 0.055) / 1.055) ** 2.4)
        v = lin.max(2, keepdims=True); lin = v + (lin - v) * saturation          # what the Hue/Saturation node does to S
        st['mean'] = tuple(float(x) for x in lin.reshape(-1, 3).mean(0))
    except Exception: pass
    _TEXSTAT[key] = st; return st
def _tinted_pbr(name, entry, color, tile, saturation, uv=False, **kw):
    """material from a scanned set, re-coloured so that its mean diffuse equals `color` (keeps the scanned weave / grain contrast);
    None when the set cannot be built (a half-made material is removed) -> caller falls back to procedural"""
    try:
        c = col(color); st = _tex_stat(entry['id'], saturation); mean = st['mean'] or (0.5, 0.5, 0.5)
        tint = tuple(min(6.0, c[i] / max(mean[i], 2e-3)) for i in range(3))
        m = pbr(name, entry['id'], tile=tile, tint=tint, saturation=saturation, uv_project=uv, **kw)
        m['grain'] = st['grain']; return m
    except Exception:
        m = bpy.data.materials.get(name)
        if m: bpy.data.materials.remove(m)
        return None
def _insert_bump(m, height, strength, distance):
    """put a Bump node (driven by the socket `height`) IN FRONT of whatever already drives the Principled normal"""
    nt = m.node_tree; p = P(m); b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = strength; b.inputs['Distance'].default_value = distance
    nt.links.new(height, b.inputs['Height'])
    if p.inputs['Normal'].links: nt.links.new(p.inputs['Normal'].links[0].from_socket, b.inputs['Normal'])
    nt.links.new(b.outputs['Normal'], p.inputs['Normal']); return m
def _chain_bump(m, scale=24.0, strength=0.2, distance=0.004, detail=3.0, distortion=0.5, coord='Object', stretch=None):
    """soft creases: a noise bump added in front of the scanned normal map (or of nothing)"""
    nt = m.node_tree; tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Distortion'].default_value = distortion
    src = tc.outputs[coord]
    if stretch:
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; nt.links.new(src, mp.inputs['Vector']); src = mp.outputs['Vector']
    nt.links.new(src, n.inputs['Vector']); return _insert_bump(m, n.outputs[0], strength, distance)
def _quilt_bump(m, size=0.09, depth=0.005):
    """diamond quilting of a razai: stitched valleys / puffed diamonds, as a bump in UV space (the UVs are metres of cloth)"""
    nt = m.node_tree; tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['UV'], sep.inputs[0])
    def op(kind, a, b=None):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = kind
        for k, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[k].default_value = v
            else: nt.links.new(v, n.inputs[k])
        return n.outputs[0]
    w = [op('ABSOLUTE', op('SINE', op('MULTIPLY', op(kind, sep.outputs[0], sep.outputs[1]), math.pi / (size * 1.41421)))) for kind in ('ADD', 'SUBTRACT')]
    return _insert_bump(m, op('POWER', op('MULTIPLY', w[0], w[1]), 0.4), 1.0, depth)
def _fabric(name, color, slots=('fabric_cotton', 'fabric_linen'), uv=True, sheen=0.25, velvet=False, crumple=0.0, tile=None, quilt=0.0):
    """get-or-create a cloth material in `color`: scanned weave (grey-scaled, re-tinted) when a slot is available, procedural thread
    grain otherwise. uv=True maps the weave through the mesh UVs (which this module writes in metres of cloth); crumple adds soft
    creases, quilt = size (m) of diamond quilting. The sheen is tinted with the cloth colour so that dark dyes stay dark."""
    m = bpy.data.materials.get(name)
    if m: return m
    c = col(color); e = _first(*slots)
    if e: m = _tinted_pbr(name, e, c, tile or e['tile'] or _tex_dim(e['id'], 0.3), 0.0, uv=uv)
    if m is None:
        m = mat(name, c, rough=0.78 if velvet else 0.9); nt = m.node_tree; p = P(m)
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 0.22, 1.0)
        nt.links.new(tc.outputs['UV' if uv else 'Object'], mp.inputs['Vector']); mth = nt.nodes.new('ShaderNodeMath'); mth.operation = 'ADD'
        for i, (sc, src) in enumerate(((1500.0 if velvet else 2200.0, mp.outputs['Vector']), (900.0, tc.outputs['UV' if uv else 'Object']))):
            n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = 1.0   # non-periodic thread grain (no moire)
            nt.links.new(src, n.inputs['Vector']); nt.links.new(n.outputs[0], mth.inputs[i])
        b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.18; b.inputs['Distance'].default_value = 0.0005
        nt.links.new(mth.outputs[0], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    p = P(m)
    p.inputs['Sheen Weight'].default_value = 0.7 if velvet else sheen; p.inputs['Sheen Roughness'].default_value = 0.3 if velvet else 0.5
    p.inputs['Sheen Tint'].default_value = (*_mix(c, (1, 1, 1), 0.25 if velvet else 0.15), 1)
    if crumple > 0: _chain_bump(m, scale=17.0, strength=crumple, distance=0.006, detail=2.5, distortion=0.9)
    if quilt > 0: _quilt_bump(m, quilt)
    return m
def _proc_wood(name, c):
    m = mat(name, c, rough=0.45); nt = m.node_tree; p = P(m)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    def noise(scale, detail, dist, stretch):
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
        n.inputs['Distortion'].default_value = dist; nt.links.new(mp.outputs['Vector'], n.inputs['Vector']); return n
    fine = noise(90.0, 5.0, 0.6, (1, 1, 0.035)); broad = noise(9.0, 2.0, 1.6, (1, 1, 0.12))       # fibres run along local Z
    mx = nt.nodes.new('ShaderNodeMix'); mx.inputs[0].default_value = 0.45
    nt.links.new(fine.outputs[0], mx.inputs[2]); nt.links.new(broad.outputs[0], mx.inputs[3])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); el = ramp.color_ramp.elements
    el[0].position = 0.3; el[0].color = (*[x * 0.6 for x in c], 1); el[1].position = 0.72; el[1].color = (*[min(1, x * 1.3) for x in c], 1)
    nt.links.new(mx.outputs[0], ramp.inputs[0]); nt.links.new(ramp.outputs[0], p.inputs['Base Color'])
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.12; b.inputs['Distance'].default_value = 0.0005
    nt.links.new(fine.outputs[0], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    m['grain'] = 'v'; return m
def _wood(color, polish=0.0):
    """-> (material, grain) for a wood colour: nearest scanned slot by brightness re-tinted to the colour, else procedural grain.
    grain = image axis the fibres run along ('v': local Z of the box projection, 'u': local X) - see _orient_grain()."""
    name = 'bed wood ' + _hex(color) + (' polished' if polish else ''); m = bpy.data.materials.get(name)
    if m is None:
        L = _lum(color); order = ('wood_teak_dark', 'wood_teak', 'wood_oak_light') if L < 0.07 else ('wood_teak', 'wood_teak_dark', 'wood_oak_light') if L < 0.22 else ('wood_oak_light', 'wood_teak', 'wood_teak_dark')
        e = _first(*order)
        if e: m = _tinted_pbr(name, e, color, e['tile'] or _tex_dim(e['id'], 1.2), 0.7, uv=False)
        if m is None: m = _proc_wood(name, col(color))
        if polish:
            p = P(m); p.inputs['Coat Weight'].default_value = polish; p.inputs['Coat Roughness'].default_value = 0.18
    return m, m.get('grain', 'v')
def _brass():
    m = bpy.data.materials.get('bed brass')
    if m: return m
    e = _entry('metal_brass')
    if e:
        try: return pbr('bed brass', e['id'], tile=e['tile'] or _tex_dim(e['id'], 0.5))
        except Exception:
            m = bpy.data.materials.get('bed brass')
            if m: bpy.data.materials.remove(m)
    return add_bump(mat('bed brass', '#b8893a', rough=0.32, metallic=1.0), scale=420, strength=0.06, distance=0.0003)

def _png(path, rgba):
    """write an (h, w, 4) uint8 array (top row first) as a PNG without any imaging library"""
    h, w = rgba.shape[:2]; raw = b''.join(b'\x00' + rgba[y].tobytes() for y in range(h))
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    tmp = path + '.part'
    with open(tmp, 'wb') as f: f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))
    os.replace(tmp, path)
_CANE_PITCH, _CANE_CELLS = 0.015, 4
def _cane_maps():
    """generate once (S/assets/gen/beds) a tileable six-way cane-webbing sheet: RGBA colour (alpha = open octagons) + height map"""
    pc = os.path.join(GEN, 'cane_webbing_rgba.png'); ph = os.path.join(GEN, 'cane_webbing_height.png')
    if os.path.exists(pc) and os.path.exists(ph): return pc, ph
    os.makedirs(GEN, exist_ok=True); px = 112; n = _CANE_CELLS * px
    yy, xx = np.mgrid[0:n, 0:n]; x = (xx + 0.5) / px; y = (yy + 0.5) / px                       # cell units, pitch = 1
    H = np.zeros((n, n)); A = np.zeros((n, n)); SH = np.zeros((n, n)); rs = np.random.RandomState(7)
    def wrap(v): return (v + 0.5) % 1.0 - 0.5
    def strand(dist, along, halfw, base, wav, tone):
        nonlocal H, A, SH
        prof = np.sqrt(np.clip(1 - (dist / halfw) ** 2, 0, 1)); cov = np.clip((halfw - np.abs(dist)) * px + 0.5, 0, 1)
        h = (base + wav + 0.22 * prof) * (cov > 0); top = h > H
        streak = 0.06 * np.sin(along * 2 * np.pi * 3 + tone * 40) * np.sin(dist / halfw * 9 + tone * 13)
        SH = np.where(top, tone * (0.74 + 0.26 * prof) + streak, SH); H = np.where(top, h, H); A = np.maximum(A, cov)
    d = 0.19
    for sgn in (-1, 1):
        strand(wrap(y - sgn * d), x, 0.072, 0.30, 0.10 * np.cos(2 * np.pi * x) * sgn, 0.93 + 0.03 * sgn)       # horizontal pairs
        strand(wrap(x - sgn * d), y, 0.072, 0.42, -0.10 * np.cos(2 * np.pi * y) * sgn, 0.99 + 0.03 * sgn)      # vertical pairs
    strand(wrap(x - y - 0.5) / math.sqrt(2), x + y, 0.066, 0.60, 0.08 * np.cos(2 * np.pi * (x + y)), 1.04)     # diagonals
    strand(wrap(x + y - 0.5) / math.sqrt(2), x - y, 0.066, 0.66, 0.08 * np.cos(2 * np.pi * (x - y)), 0.9)
    base = np.array([0.80, 0.64, 0.42]); rgb = np.clip(base[None, None, :] * SH[:, :, None] + rs.normal(0, 0.012, (n, n, 1)), 0, 1)
    _png(pc, np.dstack([rgb * 255, A * 255]).round().astype(np.uint8))
    hh = np.clip(H, 0, 1) * 255; _png(ph, np.dstack([hh, hh, hh, np.full((n, n), 255.0)]).round().astype(np.uint8))
    return pc, ph
def _cane_mat():
    """woven cane webbing with see-through holes (UV-mapped in metres); falls back to the manifest 'cane_rattan' set, then to plain cane"""
    m = bpy.data.materials.get('bed cane webbing')
    if m: return m
    try:
        pc, ph = _cane_maps()
        m = mat('bed cane webbing', CANE_COLOR, rough=0.42); nt = m.node_tree; p = P(m)
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); s = 1.0 / (_CANE_PITCH * _CANE_CELLS)
        mp.inputs['Scale'].default_value = (s, s, s); nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
        ci = nt.nodes.new('ShaderNodeTexImage'); ci.image = bpy.data.images.load(pc, check_existing=True)
        hi = nt.nodes.new('ShaderNodeTexImage'); hi.image = bpy.data.images.load(ph, check_existing=True); hi.image.colorspace_settings.name = 'Non-Color'
        for t in (ci, hi): nt.links.new(mp.outputs['Vector'], t.inputs['Vector'])
        b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.7; b.inputs['Distance'].default_value = 0.0015
        nt.links.new(ci.outputs['Color'], p.inputs['Base Color']); nt.links.new(ci.outputs['Alpha'], p.inputs['Alpha'])
        nt.links.new(hi.outputs['Color'], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
        p.inputs['Coat Weight'].default_value = 0.15; p.inputs['Coat Roughness'].default_value = 0.3
        return m
    except Exception:
        m = bpy.data.materials.get('bed cane webbing')
        if m: bpy.data.materials.remove(m)
    e = _entry('cane_rattan')
    m = _tinted_pbr('bed cane webbing', e, CANE_COLOR, e['tile'] or 0.3, 0.7, uv=True) if e else None
    if m: return m
    return add_bump(mat('bed cane webbing', CANE_COLOR, rough=0.5), scale=260, strength=0.5, distance=0.001)

# ================================================================================================ mesh helpers
def _shade(o, angle=None):
    me = o.data; me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if angle is not None:
        try: me.set_sharp_from_angle(angle=math.radians(angle))
        except Exception: pass
    me.update(); return o
def _grid_bm(bm, Pg, UV, fmask=None, mat_index=0, tag=None):
    """add an (nu, nv) vertex grid as quads to bm (normal = dP/di x dP/dj). UV (nu, nv, 2) in metres. tag (nu, nv) int -> vertex layer
    'tag' (1 = no hem on boundary edges whose two vertices are tagged)."""
    uvl = bm.loops.layers.uv.verify(); tl = bm.verts.layers.int.get('tag') or bm.verts.layers.int.new('tag')
    nu, nv = Pg.shape[:2]; need = np.ones((nu, nv), bool)
    if fmask is not None:
        need[:] = False
        need[:-1, :-1] |= fmask; need[1:, :-1] |= fmask; need[:-1, 1:] |= fmask; need[1:, 1:] |= fmask
    vs = [[None] * nv for _ in range(nu)]; Pl = Pg.tolist(); Ul = UV.tolist()
    for i in range(nu):
        for j in range(nv):
            if need[i, j]:
                v = bm.verts.new(Pl[i][j]); vs[i][j] = v
                if tag is not None and tag[i, j]: v[tl] = int(tag[i, j])
    for i in range(nu - 1):
        for j in range(nv - 1):
            if fmask is not None and not fmask[i, j]: continue
            f = bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1])); f.material_index = mat_index; f.smooth = True
            ls = f.loops; ls[0][uvl].uv = Ul[i][j]; ls[1][uvl].uv = Ul[i + 1][j]; ls[2][uvl].uv = Ul[i + 1][j + 1]; ls[3][uvl].uv = Ul[i][j + 1]
    return vs
def _hem(bm, th, steps=3, lip=0.012, faces=None):
    """give an open cloth surface a rolled, thick-looking edge: every boundary edge (except those between two vertices tagged 1) is
    extruded around a half circle of diameter `th` towards the back of the cloth and then tucked `lip` under it. UVs continue outwards."""
    uvl = bm.loops.layers.uv.verify(); tl = bm.verts.layers.int.get('tag') or bm.verts.layers.int.new('tag')
    hid = bm.verts.layers.int.get('hid') or bm.verts.layers.int.new('hid')
    bm.normal_update()
    edges = [e for e in bm.edges if e.is_boundary and not (e.verts[0][tl] == 1 and e.verts[1][tl] == 1) and (faces is None or e.link_faces[0] in faces)]
    info = []
    for e in edges:
        for v in e.verts:
            if v[hid]: continue
            c = Vector(); cu = Vector((0.0, 0.0)); k = 0; uv0 = None
            for l in v.link_loops:
                f = l.face; c += f.calc_center_median(); uc = Vector((0.0, 0.0))
                for l2 in f.loops: uc += l2[uvl].uv
                cu += uc / len(f.loops); k += 1; uv0 = l[uvl].uv.copy()
            n = v.normal.copy(); o = v.co - c / k; o -= n * o.dot(n)
            o = o.normalized() if o.length > 1e-9 else Vector((0, 0, 0)); ou = uv0 - cu / k; ou = ou.normalized() if ou.length > 1e-9 else Vector((0, 0))
            info.append((v.co.copy(), n, o, uv0, ou)); v[hid] = len(info)
    prev = edges; r = th / 2
    for s in range(1, steps + 2):
        ret = bmesh.ops.extrude_edge_only(bm, edges=prev); prev = [g for g in ret['geom'] if isinstance(g, bmesh.types.BMEdge)]
        vuv = {}
        for v in (g for g in ret['geom'] if isinstance(g, bmesh.types.BMVert)):
            p0, n, o, uv0, ou = info[v[hid] - 1]
            if s <= steps: a = math.pi * s / steps; v.co = p0 - n * (r * (1 - math.cos(a))) + o * (r * math.sin(a)); arc = r * a
            else: v.co = p0 - n * th - o * lip; arc = r * math.pi + lip
            vuv[v] = uv0 + ou * arc
        for f in (g for g in ret['geom'] if isinstance(g, bmesh.types.BMFace)):
            f.smooth = True
            for l in f.loops:
                if l.vert in vuv: l[uvl].uv = vuv[l.vert]
    for v in bm.verts: v[hid] = 0
def _bm_obj(name, bm, mats=(), angle=None):
    o = obj_from_bm(name, bm, None)
    for m in mats: o.data.materials.append(m)
    return _shade(o, angle)

def _cuts(h, r, cell, rseg):
    """cut coordinates along one axis of a rounded box (half size h, corner radius r): equal-angle cuts across the rounded zones,
    the flat zone split into pieces <= cell"""
    r = min(r, h); flat = h - r; n = max(1, int(math.ceil(2 * flat / cell - 1e-6))) if flat > 1e-6 else 0
    lo = [r * math.tan(math.radians(45.0 * k / rseg)) for k in range(1, rseg)]
    xs = [-h + x for x in lo] + ([-flat + 2 * flat * k / n for k in range(n + 1)] if n else [0.0]) + [h - x for x in reversed(lo)]
    return xs
def _soft_box(size, r, cell=0.05, rseg=3, crown=0.0, cuts=None):
    """bmesh of a rounded box centred on the origin with a regular quad grid on every face (so it can be displaced like upholstery).
    cell: max quad size on the flats (float or per-axis tuple); crown: outward bulge of the middle of each face (float or per-axis);
    cuts: optional {axis: [coords]} overriding the automatic cuts of an axis. Returns (bm, normals) with normals (n, 3) per vertex."""
    h = [s / 2 for s in size]; cell = (cell,) * 3 if isinstance(cell, (int, float)) else cell; crown = (crown,) * 3 if isinstance(crown, (int, float)) else crown
    r = min(r, min(h)); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    cc = [sorted((cuts or {}).get(a) or _cuts(h[a], r, cell[a], rseg)) for a in range(3)]
    for a in sorted(range(3), key=lambda a: -len(cc[a])):
        no = [0, 0, 0]; no[a] = 1
        for x in cc[a]:
            if abs(abs(x) - h[a]) < 1e-7: continue
            co = [0, 0, 0]; co[a] = x; bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, dist=1e-7)
    V = np.array([v.co[:] for v in bm.verts]); H = np.array(h); F = H - r
    inner = np.clip(V, -F, F); d = V - inner; ln = np.linalg.norm(d, axis=1, keepdims=True); nrm = d / np.maximum(ln, 1e-12); V = inner + nrm * r
    if any(crown):
        w = np.where(F[None, :] > 1e-6, 1 - (inner / np.maximum(F[None, :], 1e-9)) ** 2, 1.0)
        for a in range(3):
            j, k = [b for b in range(3) if b != a]; V[:, a] += np.sign(nrm[:, a]) * nrm[:, a] ** 2 * crown[a] * w[:, j] * w[:, k]
    for v, p in zip(bm.verts, V.tolist()): v.co = p
    for f in bm.faces: f.smooth = True
    return bm, nrm
def _bm_coords(bm): return np.array([v.co[:] for v in bm.verts])
def _bm_set(bm, V):
    for v, p in zip(bm.verts, V.tolist()): v.co = p
def _bm_move(bm, loc=None, rot=None):
    if rot is not None: bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rot, verts=bm.verts)
    if loc is not None: bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
    return bm
class _Parts:
    """collects rigid parts into one bmesh (one object per material / grain direction)"""
    def __init__(self): self.bm = bmesh.new(); self.n = 0
    def add(self, part):
        me = bpy.data.meshes.new('_bedtmp'); part.to_mesh(me); part.free(); self.bm.from_mesh(me); bpy.data.meshes.remove(me); self.n += 1
    def box(self, size, loc, bevel=0.005, seg=2, taper=None):
        """rounded box; taper=(sx, sy) scales the BOTTOM face in x/y (tapered leg)"""
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
        if bevel > 0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(size) * 0.45), segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
        if taper:
            for v in bm.verts:
                t = 0.5 - v.co.z / size[2]; v.co.x *= 1 + (taper[0] - 1) * t; v.co.y *= 1 + (taper[1] - 1) * t
        _bm_move(bm, loc); self.add(bm)
    def lathe(self, profile, loc=(0, 0, 0), seg=20, axis='Z'):
        bm = bmesh.new(); _lathe(bm, profile, seg)
        if axis == 'X': _bm_move(bm, rot=Matrix.Rotation(math.radians(90), 3, 'Y'))
        if axis == 'Y': _bm_move(bm, rot=Matrix.Rotation(math.radians(-90), 3, 'X'))
        _bm_move(bm, loc); self.add(bm)
    def sweep(self, path, sec, binormal=(0, 0, 1)):
        bm = bmesh.new(); _sweep(bm, path, sec, binormal); self.add(bm)
    def obj(self, name, material, angle=40):
        if not self.n: self.bm.free(); return None
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        o = obj_from_bm(name, self.bm, material); return _shade(o, angle)
def _lathe(bm, profile, seg=20, uv=False):
    """revolve a list of (radius, z) points around Z; open ends are capped. uv=True writes a cylindrical unwrap in metres"""
    rings = []; cs = [(math.cos(2 * math.pi * k / seg), math.sin(2 * math.pi * k / seg)) for k in range(seg)]
    for r, z in profile: rings.append([bm.verts.new((0, 0, z))] if r < 1e-6 else [bm.verts.new((r * c, r * s, z)) for c, s in cs])
    uvl = bm.loops.layers.uv.verify() if uv else None; rmax = max(r for r, z in profile); arc = [0.0]
    for (r0, z0), (r1, z1) in zip(profile, profile[1:]): arc.append(arc[-1] + math.hypot(r1 - r0, z1 - z0))
    for ia, (a, b) in enumerate(zip(rings, rings[1:])):
        if len(a) == 1 and len(b) == 1: continue
        for k in range(seg):
            k2 = (k + 1) % seg
            if len(a) == 1: f = bm.faces.new((a[0], b[k2], b[k])); q = ((k + 0.5, ia), (k + 1, ia + 1), (k, ia + 1))
            elif len(b) == 1: f = bm.faces.new((a[k], a[k2], b[0])); q = ((k, ia), (k + 1, ia), (k + 0.5, ia + 1))
            else: f = bm.faces.new((a[k], a[k2], b[k2], b[k])); q = ((k, ia), (k + 1, ia), (k + 1, ia + 1), (k, ia + 1))
            if uv:
                for l, (kk, ii) in zip(f.loops, q): l[uvl].uv = (2 * math.pi * rmax * kk / seg, arc[ii])
    if len(rings[0]) > 1: bm.faces.new(rings[0][::-1])
    if len(rings[-1]) > 1: bm.faces.new(rings[-1])
def _turn(z0, *segs, q=1.0):
    """turned-wood profile builder -> [(r, z)]. Segments (bottom to top):
    ('cyl', h, r) | ('taper', h, r0, r1) | ('bead', h, r, bulge) | ('cove', h, r0, r1) | ('vase', h, r_low, r_belly, r_top, belly_at)
    | ('ball', d[, squash]) | ('tip', h, r)  - consecutive segments are joined with a crisp arris"""
    pts = []; z = z0
    def put(r, zz):
        if pts and abs(pts[-1][0] - r) < 1e-6 and abs(pts[-1][1] - zz) < 1e-6: return
        pts.append((max(r, 0.0), zz))
    for s in segs:
        k = s[0]
        if k == 'cyl': put(s[2], z); put(s[2], z + s[1]); z += s[1]
        elif k == 'taper': put(s[2], z); put(s[3], z + s[1]); z += s[1]
        elif k == 'bead':
            n = max(3, int(round(6 * q)))
            for i in range(n + 1): put(s[2] + s[3] * math.sin(math.pi * i / n), z + s[1] * (1 - math.cos(math.pi * i / n)) / 2)
            z += s[1]
        elif k == 'cove':
            n = 5
            for i in range(n + 1): t = i / n; put(s[2] + (s[3] - s[2]) * (1 - math.cos(math.pi * t / 2)) if s[3] > s[2] else s[3] + (s[2] - s[3]) * (1 - math.sin(math.pi * t / 2)), z + s[1] * t)
            z += s[1]
        elif k == 'vase':
            h, r0, rb, r1 = s[1:5]; at = s[5] if len(s) > 5 else 0.3; n = max(6, int(round(12 * q)))
            for i in range(n + 1):
                t = i / n
                if t <= at: u = t / at; r = r0 + (rb - r0) * (math.sin(math.pi * u / 2) ** 1.2)
                else: u = (t - at) / (1 - at); r = r1 + (rb - r1) * (0.5 + 0.5 * math.cos(math.pi * u)) ** 1.35
                put(r, z + h * t)
            z += h
        elif k == 'ball':
            dia = s[1]; sq = s[2] if len(s) > 2 else 1.0; n = 8
            for i in range(n + 1): a = math.pi * i / n; put(max(dia / 2 * math.sin(a), 0.0015 if i in (0, n) else 0), z + dia * sq * (1 - math.cos(a)) / 2)
            z += dia * sq
        elif k == 'tip':
            n = 5
            for i in range(n + 1): t = i / n; put(s[2] * math.cos(math.pi * t / 2) ** 0.8, z + s[1] * math.sin(math.pi * t / 2))
            z += s[1]
    return pts
def _sweep(bm, path, sec, binormal=(0, 0, 1)):
    """sweep a closed 2-D section [(out, up)] along an open polyline; 'up' = binormal, 'out' = binormal x tangent; ends capped"""
    path = np.asarray(path, float); sec = np.asarray(sec, float); B = np.asarray(binormal, float); B = B / np.linalg.norm(B)
    T = np.gradient(path, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); O = np.cross(B[None, :], T); O /= np.linalg.norm(O, axis=1, keepdims=True)
    rings = []
    for p, o in zip(path, O): rings.append([bm.verts.new(p + o * a + B * b) for a, b in sec])
    m = len(sec)
    for a, b in zip(rings, rings[1:]):
        for k in range(m): k2 = (k + 1) % m; bm.faces.new((a[k], a[k2], b[k2], b[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
def _rrect(w, h, r, seg=4):
    """closed rounded-rectangle section (w along 'out', h along 'up'), counter-clockwise"""
    r = min(r, w / 2 - 1e-5, h / 2 - 1e-5); pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(seg + 1): a = math.radians(a0 + 90 * i / seg); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts
def _polyline(points, radius, seg=8, step=None):
    """polyline through 3-D corner points with every interior corner replaced by an arc of `radius` (for sweeps)"""
    P_ = [np.asarray(p, float) for p in points]; out = [P_[0]]
    for a, b, c in zip(P_, P_[1:], P_[2:]):
        u = (a - b); v = (c - b); lu = np.linalg.norm(u); lv = np.linalg.norm(v); u /= lu; v /= lv
        ang = math.acos(float(np.clip(u @ v, -1, 1))); tl = min(radius / math.tan(ang / 2), lu * 0.49, lv * 0.49); rr = tl * math.tan(ang / 2)
        cen = b + (u + v) / np.linalg.norm(u + v) * (rr / math.sin(ang / 2)); p0 = b + u * tl; p1 = b + v * tl
        a0 = p0 - cen; a1 = p1 - cen; th = math.acos(float(np.clip((a0 @ a1) / (rr * rr), -1, 1)))
        for i in range(seg + 1):
            t = i / seg; out.append(cen + (a0 * math.sin((1 - t) * th) + a1 * math.sin(t * th)) / math.sin(th))
    out.append(P_[-1])
    if step:                                             # subdivide the long straight runs
        dense = [out[0]]
        for p, q in zip(out, out[1:]):
            n = max(1, int(math.ceil(np.linalg.norm(q - p) / step)))
            for i in range(1, n + 1): dense.append(p + (q - p) * i / n)
        out = dense
    return np.array(out)
def _orient_grain(o, axis, grain):
    """re-express a wood object so that the fibre axis of the box-projected texture (local Z for grain 'v', local X for 'u')
    points along the given WORLD axis ('X', 'Y', 'Z'); the object looks unchanged, only its local frame is turned."""
    if o is None: return None
    cyc1 = Matrix(((0, 0, 1), (1, 0, 0), (0, 1, 0))); cyc2 = Matrix(((0, 1, 0), (0, 0, 1), (1, 0, 0)))
    R = {('v', 'Z'): None, ('v', 'X'): cyc1, ('v', 'Y'): cyc2, ('u', 'X'): None, ('u', 'Y'): cyc1, ('u', 'Z'): cyc2}[(grain if grain in 'uv' else 'v', axis)]
    if R is not None: o.data.transform(R.inverted().to_4x4()); o.matrix_world = R.to_4x4(); o.data.update()
    return o

# ================================================================================================ bedding
class _Drape:
    """Analytic cloth resting on a mattress: flat (slightly lofted) on top, rolled over the rounded mattress edge, then hanging in
    vertical folds whose depth grows towards the hem, with a cone-shaped 'ear' at each foot corner. (a, b) are CLOTH coordinates in
    metres (a across the bed, b along it, equal to world x / y on the flat top); surf() returns the top face of the cloth, optionally
    lifted along its normal so that other layers (the turned-back flap, a runner) can lie on it without ever intersecting.
    split = no cloth at the foot corners (bed with a footboard); tuck = sides ('L' = -X, 'R' = +X) where the cloth must not hang
    (bed standing against a wall): it ends just under the mattress edge there."""
    def __init__(self, L, th, hem_z, seed, split=False, foot_hang=None, tuck='', fold=0.2, ear=0.3, wr=1.0):
        s = self; s.L = L; s.th = th; s.rm = L.rm; s.ro = L.rm + th; s.zs = L.zt + th; s.arc = s.ro * math.pi / 2
        s.X0 = L.mw - L.rm; s.Y0 = L.y0 + L.rm; s.split = split; hang = (s.zs - s.ro) - hem_z
        s.tk = {-1: 'L' in tuck.upper(), 1: 'R' in tuck.upper()}; s.hang = {g: 0.03 if s.tk[g] else hang for g in (-1, 1)}
        s.hang_f = hang if foot_hang is None else foot_hang
        s.A = {g: s.X0 + s.arc + s.hang[g] for g in (-1, 1)}; s.B0 = s.Y0 - s.arc - s.hang_f
        s.t_rail = max(0.03, (s.zs - s.ro) - L.rail_top); s.dx = L.ox - s.X0; s.dy = s.Y0 - L.oy
        s.fold = fold; s.fold_f = 0.0 if split else fold; s.ear = 0.0 if split else ear; s.k0 = 0.02; s.rc = 0.22; s.wr = wr
        s.n = _Noise(seed); s.seed = seed
    def _foldf(s, q, row, t):
        """0..1 fold profile along an edge: stretches where the cloth hangs flat against the bed, separated by rounded folds that lean a little"""
        n = s.n; q = q + 0.25 * t * n(q / 0.9, row + 2.0)
        return _sstep(0.5 + 0.8 * n(q / 0.37, row) + 0.22 * n(q / 0.15 + 3.0, row + 0.5), 0.12, 0.95)
    def _geom(s, a, b):
        X0, Y0, ro, arc = s.X0, s.Y0, s.ro, s.arc
        sx = np.where(a < 0, -1.0, 1.0); ex = np.maximum(np.abs(a) - X0, 0.0); ey = np.maximum(Y0 - b, 0.0)
        d = np.hypot(ex, ey); out = d > 1e-9; dd = np.maximum(d, 1e-9); c = np.where(out, ex / dd, 1.0); sn = ey / dd
        ang = np.minimum(d, arc) / ro; t = np.maximum(d - arc, 0.0); te = t * t / (t + 0.05)
        free = np.where(sx > 0, 0.0 if s.tk[1] else 1.0, 0.0 if s.tk[-1] else 1.0)                 # 0 on a tucked side
        dxi = np.maximum(X0 - np.abs(a), 0.0); dyi = np.maximum(b - Y0, 0.0)                      # distances to the edges, inside the top
        wf = np.where(out, sn * sn, dxi * dxi / (dxi * dxi + dyi * dyi + 1e-9)); live = free * (1 - wf) + wf
        need = np.minimum(s.dx / np.maximum(c, 1e-6), s.dy / np.maximum(sn, 1e-6)) - s.rm + 0.006   # push needed to clear the frame
        if s.split: need = need * c * c
        flare = np.maximum(need, 0.0) * _sstep(t / s.t_rail) * live
        phi = np.arctan2(ey, np.maximum(ex, 1e-12)) * out
        fs = s._foldf(np.maximum(b, Y0) - s.rc * phi, np.where(sx > 0, 3.3, 7.7), t)
        ff = s._foldf(sx * (np.minimum(np.abs(a), X0) + s.rc * (np.pi / 2 - phi)), 11.1, t)
        F = fs * (1 - wf) * s.fold * free + ff * wf * s.fold_f; ear = s.ear * (2 * c * sn) ** 2 * free
        hx = ro * np.sin(ang) + flare + te * (s.k0 * (free * (1 - wf) if s.split else live) + F + ear)
        p = np.stack([np.clip(a, -X0, X0) + sx * c * hx, np.maximum(b, Y0) - sn * hx, s.zs - ro * (1 - np.cos(ang)) - t], -1)
        return p, F, np.where(out, 0.0, np.minimum(dxi, dyi)), t
    def _wrinkle(s, a, b, F, di, t):
        n = s.n; u = a * 0.91 + b * 0.42; v = -a * 0.42 + b * 0.91; edge = np.exp(-di / 0.085)
        w = 0.011 * n.fbm(a / 0.55 + 3.1, b / 0.55 - 1.7, 2) + 0.0065 * n(u / 0.15 + 1.2 * n(a / 0.5, b / 0.5 + 9.0), v / 0.62 + 4.0)
        w = w * (1 - 0.5 * _sstep(t / 0.1)) + 0.011 * (1 - np.exp(-di / 0.14))                    # loft of the filling on top
        return s.wr * w + 0.045 * edge * F                                                        # buckles where the folds start at the edge
    def surf(s, a, b, lift=0.0):
        """-> (points (...,3), unit normals (...,3)) of the cloth top face at cloth coordinates a, b (arrays), lifted along the normal"""
        a = np.asarray(a, float); b = np.asarray(b, float); e = 2e-3
        p, F, di, t = s._geom(a, b); n = np.cross(s._geom(a + e, b)[0] - p, s._geom(a, b + e)[0] - p)
        n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
        return p + n * (s._wrinkle(a, b, F, di, t) + lift)[..., None], n
def _lines(*spans, res):
    """monotonic coordinate lines through the given breakpoints with spacing <= res"""
    out = [spans[0]]
    for a, b in zip(spans, spans[1:]):
        if b - a < 1e-6: continue
        n = max(1, int(math.ceil((b - a) / res - 1e-6))); out += [a + (b - a) * k / n for k in range(1, n + 1)]
    return np.array(out)
def _duvet(name, D, mats, seed, zone, fold_len=0.3, res=0.024, corner_r=0.18):
    """duvet / quilt object from a _Drape: main sheet + turned-back flap (material slot 1 = reverse side) + rolled hems.
    zone = depth of the pillow zone left uncovered at the head. Returns (object, bf) with bf = cloth coordinate of the fold line."""
    L = D.L; N = D.n; th = D.th; B0 = D.B0; bf0 = L.y1 - zone - th; AL, AR = D.A[-1], D.A[1]
    al = np.concatenate([-_lines(0.0, D.X0, D.X0 + D.arc, AL, res=res)[:0:-1], _lines(0.0, D.X0, D.X0 + D.arc, AR, res=res)])
    bl = _lines(B0, B0 + D.hang_f, D.Y0, bf0 - fold_len + 0.05, bf0, res=res)
    ap, bp = np.meshgrid(al, bl, indexing='ij')
    def warp(ap, bp):
        """grid parameters -> cloth coordinates: rounded cloth corners at the foot, slightly uneven hems, wavy fold line"""
        a = ap.copy(); b = bp.copy(); As = np.where(ap < 0, AL, AR)
        if not D.split and corner_r > 0:
            cr = np.minimum(corner_r, 0.8 * (As - D.X0)); p = np.clip((np.abs(ap) - (As - cr)) / cr, 0, 1); q = np.clip(((B0 + cr) - bp) / cr, 0, 1)
            a = np.sign(ap) * np.where(p > 0, (As - cr) + cr * p * np.sqrt(1 - q * q / 2), np.abs(ap)); b = np.where(q > 0, (B0 + cr) - cr * q * np.sqrt(1 - p * p / 2), bp)
        a = a * (1 + 0.012 * N(bp / 0.7, 5.5) * (np.abs(ap) / As) ** 2 * (As > D.X0 + D.arc + 0.1))
        wb = (bf0 - bp) / (bf0 - B0); b = b + 0.014 * N(ap / 0.6, 8.8) * wb * wb * (0.0 if D.split else 1.0) + 0.012 * N(ap / 0.5, 2.2) * (1 - wb) ** 2
        return a, b
    a, b = warp(ap, bp); Pm, _ = D.surf(a, b)
    am = (ap[:-1, :-1] + ap[1:, 1:]) / 2; bm_ = (bp[:-1, :-1] + bp[1:, 1:]) / 2
    fmask = bm_ < bf0 - fold_len + 0.05                                    # the part under the flap is never seen
    if D.split: fmask &= ~((np.abs(am) > D.X0) & (bm_ < D.Y0))             # split corners (bed with a footboard)
    tag = (bp >= bf0 - fold_len + 0.05 - 1e-6).astype(int)
    bm = bmesh.new(); _grid_bm(bm, Pm, np.stack([a + AL, b - B0], -1), fmask=fmask, tag=tag)
    # turned-back flap: rim -> flat part lying on the duvet -> half roll round the fold line down to the sheet
    nf = max(4, int(math.ceil(fold_len / res))); nr = 6; e = np.linspace(0, 1, nf + 1)
    af, ef = np.meshgrid(al, e, indexing='ij'); ln = fold_len * (1 + 0.07 * N(af / 0.45, 12.3))
    a2, b2 = warp(af, bf0 + 0.0 * af); b2 = b2 - ln * (1 - ef)
    rho = th * (1.08 + 0.14 * N(af[:, :1] / 0.33, 14.1))                    # roll radius along the fold line
    lift = rho * (1 + 0.12 * np.sin(np.pi * ef) * N(af / 0.25, ef * 1.3 + 16.0))
    Pf, _ = D.surf(a2, b2, lift)
    a1 = a2[:, -1]; b1 = b2[:, -1]; C, nC = D.surf(a1, b1); Tb = D.surf(a1, b1 + 4e-3)[0] - D.surf(a1, b1 - 4e-3)[0]
    Tb -= nC * np.sum(Tb * nC, -1, keepdims=True); Tb /= np.linalg.norm(Tb, axis=-1, keepdims=True)
    rows = [Pf]; uvr = [np.stack([a2 + AL, b2 - B0], -1)]; tg = [np.zeros(Pf.shape[:2], int)]
    for k in range(1, nr + 1):
        al_ = math.pi / 2 - math.pi * k / nr
        rows.append((C + rho * (math.cos(al_) * Tb + math.sin(al_) * nC))[:, None, :])
        uvr.append(np.stack([a1 + AL, b1 - B0 + rho[:, 0] * (math.pi / 2 - al_)], -1)[:, None, :]); tg.append(np.full((len(al), 1), 1 if k == nr else 0))
    _grid_bm(bm, np.concatenate(rows, 1), np.concatenate(uvr, 1), mat_index=1, tag=np.concatenate(tg, 1))
    _hem(bm, th * 0.92, steps=3)
    return _bm_obj(name, bm, mats), bf0
def _runner(name, D, material, seed, width=0.46, start=0.2, th=0.012, res=0.024, short=0.07, fringe=True):
    """throw folded in two lying across the foot of the bed on top of the duvet (same drape, lifted), its fringed ends hanging on
    both sides: a full-width lower layer and a slightly narrower, shifted upper layer so that the fold reads as real layers"""
    N = _Noise(seed); AL = D.A[-1] - (0.0 if D.tk[-1] else short); AR = D.A[1] - (0.0 if D.tk[1] else short); b0 = D.Y0 + start
    bm = bmesh.new(); uvl = bm.loops.layers.uv.verify(); rs = np.random.RandomState(seed); skew = 0.02 * float(N(0.3, 0.7)); ends = []
    for layer, (w0, w1, lift0, rr) in enumerate(((0.0, 1.0, 0.0, res), (0.0, 0.9, th * 1.25, res * 1.3))):
        al = _lines(-AL + 0.012 * layer, AR - 0.02 * layer, res=rr); v = _lines(w0, w1, res=rr / width); ap, vp = np.meshgrid(al, v, indexing='ij')
        b = b0 + skew * ap + width * vp + 0.012 * N(ap / 0.35, 1.5 + layer) * (1 - vp) + 0.014 * N(ap / 0.3, 7.5 + 3 * layer) * vp
        lump = 0.5 + 0.5 * N.fbm(ap / 0.3 + 5.0 * layer, b / 0.3 + 3.0, 2); ridge = (1 - np.abs(N(ap / 0.5 + 2.0 * layer, b / 0.085))) ** 3
        Pr, nr_ = D.surf(ap, b, lift0 + th * (1.0 + 0.45 * lump) + 0.0045 * ridge + 0.002)
        faces0 = set(bm.faces); _grid_bm(bm, Pr, np.stack([ap + AL, width * vp + 0.6 * layer], -1)); _hem(bm, th * 1.15, steps=3, lip=0.008, faces=set(bm.faces) - faces0)
        ends.append((al, v, Pr, nr_))
    if fringe:                                               # knotted fringe on the hanging ends
        al, v, Pr, nr_ = ends[0]
        for (i, i2), tucked in (((0, 1), D.tk[-1]), ((len(al) - 1, len(al) - 2), D.tk[1])):
            if tucked: continue
            for j in range(len(v) * 2 - 1):
                ja = j // 2; jb = min(ja + (j % 2), len(v) - 1); p = (Vector(Pr[i, ja]) + Vector(Pr[i, jb])) / 2; n = Vector(nr_[i, ja])
                dv = (Vector(Pr[i, ja]) - Vector(Pr[i2, ja])).normalized(); side = dv.cross(n).normalized()
                base = p - n * th * 0.6 + dv * th * 0.55; ln = 0.06 * (0.75 + 0.5 * rs.rand()); r = 0.0026
                tip = base + dv * ln + side * rs.normal(0, 0.005) + n * rs.normal(0, 0.003) + Vector((0, 0, -0.01)); ring = []
                for f_, k_ in ((0.0, 1.0), (0.16, 1.9), (1.0, 0.8)):
                    c = base.lerp(tip, f_); ring.append([bm.verts.new(c + (side * math.cos(t_) + n * math.sin(t_)) * r * k_) for t_ in (0.3, 2.4, 4.5)])
                fs = [bm.faces.new((ring[q][k], ring[q][(k + 1) % 3], ring[q + 1][(k + 1) % 3], ring[q + 1][k])) for q in (0, 1) for k in range(3)] + [bm.faces.new(ring[2])]
                for f in fs:
                    f.smooth = True
                    for l in f.loops: l[uvl].uv = (0.0 if i == 0 else AL + AR, width * ja / (len(v) - 1))
    return _bm_obj(name, bm, [material])
def _mattress(name, L, sheet_mat, core_mat, seed):
    """rounded mattress core + fitted sheet shell (open underneath) with slight looseness"""
    size = (2 * L.mw, L.y1 - L.y0, L.tm); cen = Vector((0, (L.y0 + L.y1) / 2, L.zt - L.tm / 2)); N = _Noise(seed)
    core = box(name + ' mattress', (size[0] - 0.008, size[1] - 0.008, size[2] - 0.006), cen - Vector((0, 0, 0.001)), core_mat, bevel=L.rm - 0.004, segments=3)
    bm, nrm = _soft_box(size, L.rm, cell=0.075, rseg=3, crown=(0.0, 0.0, 0.004)); V = _bm_coords(bm)
    side = 1 - np.abs(nrm[:, 2]); V += nrm * (0.0025 * side * (1 + N(V[:, 0] * 7 + V[:, 1] * 7, V[:, 2] * 3)))[:, None]
    _bm_set(bm, V); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.9 or f.calc_center_median().z < -size[2] / 2 + 0.02], context='FACES')
    _bm_move(bm, cen); return [core, _bm_obj(name + ' sheet', bm, [sheet_mat])]
def _pillow_bm(w, h, t, seed, sag=0.5, nu=36, nv=26, pinch=0.1, chop=0.0, bend=0.0, welt=0.0):
    """stuffed pillow as a closed bmesh in its own frame (X width, Y height, Z thickness, +Z = show face): domed belly rising steeply
    from a knife-edge seam, concave sides between corners that stick out as soft 'ears', lumpy filling settled towards -Y by `sag`,
    tension wrinkles fanning out of the corners. chop = depth (0..1) of a 'karate chop' dent in the top edge (feather cushion),
    bend = how far (fraction of h) the lower edge curls towards +Z (a pillow propped against a headboard), welt = radius of a piping
    cord sewn round the seam (0 = none). UVs in metres (front and back side by side)."""
    N = _Noise(seed); U = np.sin(np.pi * np.linspace(-1, 1, nu) / 2)[:, None] * np.ones((1, nv)); V = np.ones((nu, 1)) * np.sin(np.pi * np.linspace(-1, 1, nv) / 2)[None, :]
    x = (w / 2) * U * (1 - pinch * (1 - V ** 2) * np.abs(U) ** 1.5); y = (h / 2) * V * (1 - pinch * (1 - U ** 2) * np.abs(V) ** 1.5)
    Vs = np.clip(V + 0.3 * sag * (1 - V * V), -1, 1)                                      # the belly slides down
    F = ((1 - U ** 2) * (1 - Vs ** 2)) ** 0.55 * (1 - 0.1 * sag * V)
    up = _sstep(V, -0.2, 1.0); dent = np.exp(-(U / 0.34) ** 2)
    if chop > 0:
        F = F * (1 - 0.5 * chop * dent * up) * (1 + 0.14 * chop * np.exp(-((np.abs(U) - 0.55) / 0.3) ** 2) * up)
        y = y - chop * 0.085 * h * np.exp(-(U / 0.42) ** 2) * ((V + 1) / 2) ** 3 + chop * 0.012 * h * np.abs(U) ** 2 * ((V + 1) / 2) ** 3
    y = y - sag * 0.03 * U ** 2 * np.clip(V, 0, 1) ** 2 * (0.0 if chop > 0 else 1.0)       # top corners droop
    y = y + 0.006 * N(U * 1.3 + 4.0, V * 1.3) * (1 - np.abs(U * V))                        # seam never dead straight
    zmid = -sag * 0.03 * ((V + 1) / 2) ** 2 * (1 - 0.3 * U ** 2) + bend * h * ((1 - V) / 2) ** 2.2 + 0.004 * N(U * 1.1, V * 1.1 + 7.0)
    g = np.minimum(1.0, F * 3.0); wr = np.zeros_like(x)
    for cx in (-1, 1):
        for cy in (-1, 1):
            dx = x - cx * w / 2; dy = y - cy * h / 2; rho = np.hypot(dx, dy); th = np.arctan2(dy * cy, dx * cx)
            wr += np.exp(-rho / (0.3 * min(w, h))) * np.sin(6.0 * th + 3.0 * N(cx * 1.7 + 0.3, cy * 2.3)) * np.minimum(1, rho / 0.035)
    bm = bmesh.new(); uvl = bm.loops.layers.uv.verify(); sides = []
    for sgn in (1, -1):
        lump = 0.1 * N.fbm(x / 0.2 + 5.0 * sgn, y / 0.2 + 2.0, 2) + 0.04 * N(x / 0.07, y / 0.07 + 9.0 * sgn)
        sides.append(zmid + sgn * (t / 2) * F * (1 + lump) + 0.008 * wr * g * (1 if sgn > 0 else -0.7))
    top = [[bm.verts.new((x[i, j], y[i, j], sides[0][i, j])) for j in range(nv)] for i in range(nu)]
    bot = [[top[i][j] if i in (0, nu - 1) or j in (0, nv - 1) else bm.verts.new((x[i, j], y[i, j], sides[1][i, j])) for j in range(nv)] for i in range(nu)]
    for i in range(nu - 1):
        for j in range(nv - 1):
            idx = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            for grid, order, u0, flip in ((top, idx, 0.0, 1), (bot, idx[::-1], w + 0.03, -1)):
                f = bm.faces.new([grid[a][b] for a, b in order]); f.smooth = True
                for l, (a, b) in zip(f.loops, order): l[uvl].uv = (u0 + flip * x[a, b] + w / 2, y[a, b] + h / 2)
    if welt > 0:                                             # piping cord: a thin tube following the seam
        loop = [(i, 0) for i in range(nu - 1)] + [(nu - 1, j) for j in range(nv - 1)] + [(i, nv - 1) for i in range(nu - 1, 0, -1)] + [(0, j) for j in range(nv - 1, 0, -1)]
        pts = np.array([(x[i, j], y[i, j], sides[0][i, j]) for i, j in loop]); keep = [0]
        for k in range(1, len(pts)):
            if np.linalg.norm(pts[k] - pts[keep[-1]]) > welt * 1.6: keep.append(k)
        pts = pts[keep]; n = len(pts); T = np.roll(pts, -1, 0) - np.roll(pts, 1, 0); T /= np.linalg.norm(T, axis=1, keepdims=True)
        Zc = np.array([0.0, 0.0, 1.0]); O = np.cross(T, Zc); O /= np.maximum(np.linalg.norm(O, axis=1, keepdims=True), 1e-9); m = 6; rings = []; arc = 0.0
        for k in range(n):
            rings.append([bm.verts.new(pts[k] + O[k] * (welt * 0.55) + (O[k] * math.cos(a) + Zc * math.sin(a)) * welt) for a in np.linspace(0, 2 * math.pi, m, endpoint=False)])
        for k in range(n):
            k2 = (k + 1) % n; seg = float(np.linalg.norm(pts[k2] - pts[k]))
            for q in range(m):
                f = bm.faces.new((rings[k][q], rings[k][(q + 1) % m], rings[k2][(q + 1) % m], rings[k2][q])); f.smooth = True
                for l, (kk, qq) in zip(f.loops, ((0, q), (0, q + 1), (1, q + 1), (1, q))): l[uvl].uv = (arc + kk * seg, 2 * w + 0.06 + qq * welt)
            arc += seg
    return bm
def _bolster_bm(length, r, seed, seg=28):
    """Indian bolster (gol takia / masnad) along X: soft cylinder, piped shoulders, ends gathered into pleats round a covered button,
    slightly uneven stuffing; UVs in metres"""
    N = _Noise(seed); hl = length / 2; re = min(0.05, r * 0.55); prof = [(0.0, -hl - 0.004), (0.013, -hl - 0.0035), (0.0185, -hl + 0.001), (0.0205, -hl + 0.008), (0.024, -hl + 0.0105)]
    for q in np.linspace(0.0, 1.0, 7)[1:]:                    # end face: shallow dome falling into the rounded shoulder
        rad = 0.024 + (r - 0.024) * q; prof.append((rad, -hl + 0.0105 + 0.016 * q ** 2 + (re - math.sqrt(max(re * re - max(rad - (r - re), 0.0) ** 2, 0.0)))))
    z_sh = prof[-1][1]
    prof += [(r + 0.0015, z_sh + 0.003), (r + 0.0065, z_sh + 0.0065), (r + 0.0065, z_sh + 0.012), (r + 0.0015, z_sh + 0.0155)]                # piping
    body = [(r, z) for z in np.linspace(z_sh + 0.0155, -(z_sh + 0.0155), 17)[1:-1]]
    prof = prof + body + [(q, -z) for q, z in prof[::-1]]
    bm = bmesh.new(); _lathe(bm, prof, seg, uv=True); V = _bm_coords(bm); rad = np.hypot(V[:, 0], V[:, 1]); th = np.arctan2(V[:, 1], V[:, 0])
    end = (np.abs(V[:, 2]) > -z_sh - 1e-4) & (rad > 0.0245) & (rad < r + 0.001); q = np.clip((rad - 0.024) / (r - 0.024), 0, 1)
    V[:, 2] -= np.sign(V[:, 2]) * end * 0.007 * np.sin(np.pi * q) ** 0.7 * np.abs(np.sin(7 * th + 0.6 * N(th * 2.0, 3.0)))                     # gathered pleats
    inner = np.abs(V[:, 2]) < -z_sh - 0.02; zz = V[:, 2]
    k = 1 + inner * (0.04 * N.fbm(zz / 0.2, th * 0.8, 2) + 0.012 * N(zz / 0.045, th * 2.2 + 5.0) - 0.03 * np.cos(np.pi * zz / length) ** 2)   # stuffing + soft waist
    V[:, 0] *= k; V[:, 1] *= k; _bm_set(bm, V); _bm_move(bm, rot=Matrix.Rotation(math.radians(90), 3, 'Y'))
    for f in bm.faces: f.smooth = True
    return bm
def _seat(bm, M, planes=(), k=0.006):
    """place a soft body (transform by M) and press it against planes [(point, normal)]: whatever would pass a plane is squashed flat
    onto it (soft knee of width k) instead of intersecting - this is what makes pillows look heavy."""
    V = _bm_coords(bm); M = np.array(M); V = V @ M[:3, :3].T + M[:3, 3]
    for pt, n in planes:
        n = np.asarray(n, float); n = n / np.linalg.norm(n); d = (V - np.asarray(pt, float)) @ n
        d2 = np.where(d > 30 * k, d, k * np.log1p(np.exp(np.minimum(d / k, 30.0)))); V += np.outer(d2 - d, n)
    _bm_set(bm, V); return bm

# ================================================================================================ frames
from types import SimpleNamespace as _NS
class _WoodKit:
    """wood parts sorted by fibre direction (world X / Y / Z) so that the box-projected grain runs along every part"""
    def __init__(self, color, polish=0.0):
        self.m, self.grain = _wood(color, polish); self.X = _Parts(); self.Y = _Parts(); self.Z = _Parts()
    def objs(self, name):
        out = []
        for ax in 'XYZ':
            o = getattr(self, ax).obj(f'{name} wood {ax}', self.m)
            if o: out.append(_orient_grain(o, ax, self.grain))
        return out
def _underlay(): return mat('bed underlay', '#2e2823', rough=0.95)
def _crest_bm(x0, x1, zb, top, T, yc, n=72, r=0.006):
    """arched / scalloped rail: a board of thickness T centred on y=yc, from z=zb up to z=top(x) (vectorised), top edges rounded"""
    bm = bmesh.new(); xs = np.linspace(x0, x1, n); zt = np.maximum(top(xs), zb + 2.5 * r); cols = []; c30, s30 = math.cos(math.radians(30)), 0.5
    for x, z in zip(xs.tolist(), zt.tolist()):
        pts = [(-T / 2, zb), (-T / 2, z - r), (-T / 2 + r * (1 - c30), z - r + r * s30), (-T / 2 + r * (1 - s30), z - r + r * c30), (-T / 2 + r, z)]
        pts += [(-y, zz) for y, zz in pts[::-1]]
        cols.append([bm.verts.new((x, yc + y, zz)) for y, zz in pts])
    m = len(cols[0])
    for a, b in zip(cols, cols[1:]):
        for j in range(m): j2 = (j + 1) % m; bm.faces.new((a[j], b[j], b[j2], a[j2]))
    bm.faces.new(cols[0]); bm.faces.new(cols[-1][::-1]); return bm
def _lobes(lobes, base, k=1.6):
    """scalloped (cusped) arch profile: max over circular lobes [(x, half_width, top_z)], never below `base`"""
    def top(x):
        z = np.full(np.shape(x), float(base))
        for xc, w, zt in lobes:
            R = k * w; dx = np.abs(x - xc); z = np.maximum(z, np.where(dx < w, zt - (R - np.sqrt(np.maximum(R * R - dx * dx, 0.0))), -1e9))
        return z
    return top
def _rosette_bm(R, petals=12, depth=0.012, rings=8):
    """carved lotus medallion in the XZ plane facing -Y, centred on the origin (closed at the back)"""
    seg = petals * 4; bm = bmesh.new(); cen = bm.verts.new((0, -depth, 0)); prev = None; back = None
    for i in range(1, rings + 1):
        r = i / rings; ring = []
        for k in range(seg):
            th = 2 * math.pi * k / seg; p = abs(math.cos(petals * th / 2)) ** 0.6
            if r <= 0.25: h = 0.72 + 0.28 * math.sqrt(max(0.0, 1 - (r / 0.25) ** 2))
            elif r < 0.99: q = math.sin(math.pi * (r - 0.25) / 0.75) ** 0.55; h = 0.18 + 0.82 * p * q * (1 - 0.25 * r)
            else: h = -0.25
            rr = R * r * (1 - 0.1 * (1 - p) * (r > 0.6))
            ring.append(bm.verts.new((rr * math.cos(th), -depth * h, rr * math.sin(th))))
        for k in range(seg):
            k2 = (k + 1) % seg
            if prev is None: bm.faces.new((cen, ring[k2], ring[k]))
            else: bm.faces.new((prev[k], prev[k2], ring[k2], ring[k]))
        prev = ring
    bm.faces.new(prev); return bm

def _frame_upholstered(name, W, Ln, head_color, wood, seed):
    hw, hl = W / 2, Ln / 2; N = _Noise(seed + 5); yF = -hl + 0.085; HT = 0.105; Hh = 1.18 if W >= 1.2 else 1.06; objs = []
    fab = _fabric(name + ' headboard', head_color, slots=('fabric_velvet', 'fabric_boucle', 'fabric_linen'), uv=False, velvet=True)
    # channel-padded headboard: one rounded slab with seams pressed into its front and top
    n = max(3, int(round(W / 0.15))); cw = W / n; xs = set()
    for k in range(n + 1):
        for o in (0.0, 0.004, 0.011, 0.024, cw * 0.3):
            for sg in (-1, 1):
                x = round(-hw + k * cw + sg * o, 5)
                if -hw + 1e-4 < x < hw - 1e-4: xs.add(x)
    bm, nrm = _soft_box((W, HT, Hh - 0.03), 0.032, cell=(0.05, 0.05, 0.17), rseg=3, cuts={0: sorted(xs)}); V = _bm_coords(bm)
    g = 1 - np.abs(np.sin(np.pi * (V[:, 0] + hw) / cw)) ** 0.7; wgt = np.clip(-nrm[:, 1], 0, 1) + 0.9 * np.clip(nrm[:, 2], 0, 1)
    depth = 0.021 * (1 + 0.15 * N(V[:, 0] * 5, V[:, 2] * 2.5)); V -= nrm * (depth * g * wgt)[:, None]
    V += nrm * (0.004 * N.fbm(V[:, 0] * 6 + 9, V[:, 2] * 4, 2) * wgt * (1 - g))[:, None]            # hand-stuffed unevenness
    _bm_set(bm, V); bm.normal_update(); bmesh.ops.dissolve_faces(bm, faces=[f for f in bm.faces if f.normal.y > 0.995])
    _bm_move(bm, (0, hl - HT / 2, 0.03 + (Hh - 0.03) / 2)); objs.append(_bm_obj(name + ' headboard', bm, [fab], angle=60))
    objs.append(box(name + ' plinth', (W - 0.1, HT - 0.03, 0.034), (0, hl - HT / 2, 0.017), _underlay()))
    # padded rails: one U-shaped band round the mattress
    xr = hw - 0.0275; yf = yF + 0.0275; zc = 0.235; rb = bmesh.new()
    _sweep(rb, _polyline([(xr, hl - HT + 0.014, zc), (xr, yf, zc), (-xr, yf, zc), (-xr, hl - HT + 0.014, zc)], 0.075, seg=8), _rrect(0.055, 0.25, 0.021, seg=4))
    bmesh.ops.recalc_face_normals(rb, faces=rb.faces[:]); objs.append(_bm_obj(name + ' rails', rb, [fab], angle=50))
    objs.append(box(name + ' platform', (W - 0.1, hl - HT - yF - 0.05, 0.2), (0, (hl - HT + yF + 0.05) / 2, 0.21), _underlay()))
    kit = _WoodKit(wood); br = _Parts()
    for sx in (-1, 1):
        for y in (yF + 0.1, hl - HT - 0.12):
            kit.Z.lathe(_turn(0.026, ('taper', 0.092, 0.0165, 0.027)), (sx * (hw - 0.1), y, 0), seg=16)
            br.lathe(_turn(0.0, ('taper', 0.003, 0.0145, 0.0172), ('taper', 0.025, 0.0172, 0.0182), ('taper', 0.002, 0.0182, 0.0168)), (sx * (hw - 0.1), y, 0), seg=16)
    objs += kit.objs(name); objs.append(br.obj(name + ' ferrules', _brass()))
    L = _NS(mw=hw - 0.06, y0=yF + 0.06, y1=hl - HT - 0.004, zt=0.55, tm=0.24, rm=0.05, rail_top=0.36, ox=hw, oy=yF, yhb=hl - HT,
            footboard=False, th=0.035, hem=0.25, flat=False)
    return objs, L
def _frame_cane(name, W, Ln, wood, seed):
    hw, hl = W / 2, Ln / 2; yF = -hl + 0.08; kit = _WoodKit(wood); SW, ST = 0.05, 0.034; ZT = 1.10 if W >= 1.2 else 1.0; R = 0.1; yc = hl - ST / 2; xs = hw - SW / 2; objs = []
    seg = 10; path = _polyline([(-xs, yc, 0.0), (-xs, yc, ZT - SW / 2), (xs, yc, ZT - SW / 2), (xs, yc, 0.0)], R, seg=seg); sec = _rrect(SW, ST, 0.009, seg=3)
    i1 = 1 + seg // 2; i2 = 1 + (seg + 1) + seg // 2
    kit.Z.sweep(path[:i1 + 1], sec, (0, 1, 0)); kit.X.sweep(path[i1:i2 + 1], sec, (0, 1, 0)); kit.Z.sweep(path[i2:], sec, (0, 1, 0))
    for sx in (-1, 1):
        kit.Z.box((0.044, 0.044, 0.37), (sx * (hw - 0.022), yF + 0.022, 0.185), bevel=0.007, seg=3, taper=(0.66, 0.66))
        kit.Y.box((0.026, hl - ST + 0.004 - yF - 0.04, 0.13), (sx * (hw - 0.022), (hl - ST + 0.004 + yF + 0.04) / 2, 0.295), bevel=0.006)
    wi = W - 2 * SW
    kit.X.box((wi + 0.008, 0.026, 0.13), (0, yF + 0.022, 0.295), bevel=0.006); kit.X.box((wi + 0.008, 0.026, 0.13), (0, yc, 0.295), bevel=0.006)
    zb = 0.47; kit.X.box((wi + 0.008, 0.026, 0.05), (0, yc, zb - 0.025), bevel=0.006); npan = max(1, int(math.ceil(wi / 0.7)))
    for k in range(1, npan): kit.Z.box((0.03, 0.026, ZT - SW - zb + 0.012), (-wi / 2 + k * wi / npan, yc, (ZT - SW + zb) / 2), bevel=0.006)
    kit.Y.box((W - 0.07, hl - yF - 0.09, 0.02), (0, (hl + yF) / 2, 0.32), bevel=0.002)
    objs += kit.objs(name)
    cb = bmesh.new(); uvl = cb.loops.layers.uv.verify(); x0 = wi / 2 + 0.006; z1 = ZT - SW + 0.006                 # cane sheet set into the frame
    f = cb.faces.new([cb.verts.new(p) for p in ((-x0, yc, zb - 0.006), (x0, yc, zb - 0.006), (x0, yc, z1), (-x0, yc, z1))])
    for l in f.loops: l[uvl].uv = (l.vert.co.x, l.vert.co.z)
    objs.append(_bm_obj(name + ' cane', cb, [_cane_mat()]))
    L = _NS(mw=hw - 0.04, y0=yF + 0.04, y1=hl - ST - 0.004, zt=0.55, tm=0.22, rm=0.05, rail_top=0.37, ox=hw, oy=yF, yhb=hl - ST,
            footboard=False, th=0.03, hem=0.255, flat=False)
    return objs, L
def _frame_teak(name, W, Ln, wood, seed):
    hw, hl = W / 2, Ln / 2; kit = _WoodKit(wood, polish=0.3); PS = 0.07; px = hw - PS / 2; pyh = hl - PS / 2; pyf = -hl + PS / 2; span = W - 2 * PS; hs = span / 2
    foot = (('cyl', 0.012, 0.021), ('vase', 0.11, 0.016, 0.033, 0.019, 0.55), ('bead', 0.022, 0.022, 0.009), ('cove', 0.056, 0.021, 0.033))
    for sx in (-1, 1):
        for py, blocks, turns in ((pyh, ((0.20, 0.42), (0.84, 1.22)),
                                   ((0.42, (('cove', 0.03, 0.033, 0.022), ('bead', 0.02, 0.022, 0.009), ('vase', 0.30, 0.02, 0.033, 0.021, 0.3), ('bead', 0.02, 0.022, 0.009), ('cove', 0.05, 0.022, 0.033))),
                                    (1.22, (('cove', 0.022, 0.033, 0.02), ('bead', 0.018, 0.021, 0.01), ('vase', 0.10, 0.018, 0.036, 0.014, 0.42), ('bead', 0.012, 0.014, 0.006), ('ball', 0.052))))),
                                  (pyf, ((0.20, 0.42), (0.60, 0.74)),
                                   ((0.42, (('cove', 0.025, 0.033, 0.022), ('bead', 0.018, 0.022, 0.008), ('vase', 0.092, 0.02, 0.031, 0.021, 0.4), ('cove', 0.045, 0.022, 0.033))),
                                    (0.74, (('cove', 0.02, 0.033, 0.02), ('bead', 0.016, 0.021, 0.009), ('ball', 0.074, 0.92)))))):
            kit.Z.lathe(_turn(0.0, *foot), (sx * px, py, 0), seg=16)
            for z0, z1 in blocks: kit.Z.box((PS, PS, z1 - z0), (sx * px, py, (z0 + z1) / 2), bevel=0.006)
            for z0, segs in turns: kit.Z.lathe(_turn(z0, *segs), (sx * px, py, 0), seg=16)
        kit.Y.box((0.03, Ln - 2 * PS + 0.012, 0.16), (sx * (hw - 0.035), 0, 0.31), bevel=0.006)
    for py in (pyh, pyf): kit.X.box((span + 0.012, 0.03, 0.16), (0, py, 0.31), bevel=0.006)
    # headboard: plank panel, mid rail, spindle gallery, scalloped crest with a lotus medallion
    kit.X.box((span + 0.012, 0.018, 0.48), (0, pyh, 0.625), bevel=0.003); kit.X.box((span + 0.012, 0.036, 0.062), (0, pyh, 0.89), bevel=0.008, seg=3)
    ns = max(3, int(round(span / 0.105)) - 1)
    for k in range(ns):
        kit.Z.lathe(_turn(0.915, ('cyl', 0.012, 0.0105), ('bead', 0.014, 0.0105, 0.006), ('vase', 0.135, 0.009, 0.0185, 0.0095, 0.38), ('bead', 0.014, 0.0105, 0.006), ('cyl', 0.035, 0.0105), q=0.6),
                    (-hs + (k + 1) * span / (ns + 1), pyh, 0), seg=8)
    top = _lobes([(0.0, 0.34 * hs, 1.40), (-0.53 * hs, 0.25 * hs, 1.33), (0.53 * hs, 0.25 * hs, 1.33), (-0.86 * hs, 0.16 * hs, 1.265), (0.86 * hs, 0.16 * hs, 1.265)], 1.205)
    kit.X.add(_crest_bm(-hs - 0.006, hs + 0.006, 1.12, top, 0.036, pyh, n=96)); yf = pyh - 0.018
    bx = np.linspace(-hs * 0.985, hs * 0.985, 80); kit.X.sweep(np.stack([bx, np.full(80, yf + 0.001), top(bx) - 0.022], 1), [(0.0065 * math.cos(a), 0.0065 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 7)[:-1]], (0, 1, 0))
    kit.X.sweep([(-hs, yf + 0.001, 1.136), (hs, yf + 0.001, 1.136)], [(0.007 * math.cos(a), 0.007 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]], (0, 1, 0))
    for xc, zc, rr, pt in ((0.0, 1.268, 0.07, 12), (-0.53 * hs, 1.232, 0.045, 10), (0.53 * hs, 1.232, 0.045, 10)):
        kit.X.add(_bm_move(_rosette_bm(rr, pt, 0.012 * rr / 0.07 + 0.003, rings=7 if rr > 0.05 else 5), (xc, yf + 0.002, zc)))
    # footboard: fielded panel under a gently arched top rail
    kit.X.box((span + 0.012, 0.02, 0.26), (0, pyf, 0.51), bevel=0.003)
    nf = 2 if span > 1.1 else 1; fw = (span - 0.07 * (nf + 1)) / nf
    for k in range(nf):
        xc = -hs + 0.07 + fw / 2 + k * (fw + 0.07)
        for sy in (-1, 1): kit.X.box((fw, 0.012, 0.15), (xc, pyf + sy * 0.011, 0.505), bevel=0.0055, seg=2)
    kit.X.add(_crest_bm(-hs - 0.006, hs + 0.006, 0.625, lambda x: 0.684 + 0.036 * np.cos(np.pi * x / (2 * hs + 0.02)) ** 2, 0.04, pyf, n=40, r=0.009))
    kit.Y.box((W - 0.11, Ln - 0.16, 0.02), (0, 0, 0.34), bevel=0.002)
    L = _NS(mw=hw - 0.055, y0=-hl + PS + 0.015, y1=hl - PS - 0.002, zt=0.55, tm=0.2, rm=0.05, rail_top=0.39, ox=hw - 0.02, oy=-hl, yhb=pyh - 0.018,
            footboard=True, th=0.022, hem=0.27, flat=False)
    return kit.objs(name), L
def _frame_simple(name, W, Ln, wood, seed):
    hw, hl = W / 2, Ln / 2; yF = -hl + 0.07; kit = _WoodKit(wood); LS = 0.045; lx = hw - LS / 2; yb = hl - LS / 2; yf = yF + LS / 2; span = W - 2 * LS
    for sx in (-1, 1):
        kit.Z.box((LS, LS, 0.36), (sx * lx, yf, 0.18), bevel=0.007, seg=3, taper=(0.78, 0.78))
        kit.Z.box((LS, LS, 0.9), (sx * lx, yb, 0.45), bevel=0.009, seg=3)
        kit.Y.box((0.024, yb - yf - LS + 0.008, 0.12), (sx * lx, (yb + yf) / 2, 0.28), bevel=0.006)
    for y in (yf, yb): kit.X.box((span + 0.008, 0.024, 0.12), (0, y, 0.28), bevel=0.006)
    kit.X.box((span + 0.008, 0.02, 0.34), (0, yb, 0.62), bevel=0.004); kit.X.box((span + 0.008, 0.032, 0.07), (0, yb, 0.825), bevel=0.012, seg=3)
    kit.Y.box((W - 0.06, yb - yf - 0.02, 0.02), (0, (yb + yf) / 2, 0.32), bevel=0.002)
    L = _NS(mw=hw - 0.04, y0=yF + 0.04, y1=hl - LS - 0.003, zt=0.5, tm=0.17, rm=0.045, rail_top=0.36, ox=hw, oy=yF, yhb=yb - 0.016,
            footboard=False, th=0.02, hem=0.27, flat=True)
    return kit.objs(name), L

# ================================================================================================ pillows + assembly
def _lean(theta, yaw=0.0, roll=0.0):
    """rotation taking the pillow frame (X width, Y height, Z show face) to a pillow leaning back `theta` degrees from vertical"""
    th = math.radians(theta); R = Matrix(((1, 0, 0), (0, math.sin(th), -math.cos(th)), (0, math.cos(th), math.sin(th))))
    return Matrix.Rotation(yaw, 3, 'Z') @ R @ Matrix.Rotation(roll, 3, 'Z')
def _soft_goods(name, L, style, n_pillows, pillow_mat, accent_mat, lumbar_mat, seed):
    """sleeping pillows propped against the headboard (or lying flat on a 'simple' bed) plus accent cushions / a bolster in front.
    Every piece is pressed against the mattress and against whatever is behind it, so nothing floats or intersects.
    -> (objects, y of the front-most point)"""
    rs = np.random.RandomState(seed); objs = []; mwid = 2 * L.mw; wall = (Vector((0, L.yhb, 0)), Vector((0, -1, 0)))
    def place(bm, x, h, t, lean, back, contact, yaw=0.0, roll=0.0, floor_z=None, sink=0.014, press=0.012, bend=0.0):
        th = math.radians(lean); fz = L.zt + 0.004 if floor_z is None else floor_z; Yl = Vector((0, math.sin(th), math.cos(th))); Zl = Vector((0, -math.cos(th), math.sin(th)))
        zc = fz - sink + (h / 2) * math.cos(th) + (t / 2) * 0.8 * math.sin(th) * (lean > 60) - bend * h * math.sin(th); pt, n = back
        off = Yl * (contact[0] * h) - Zl * (contact[1] * t)
        y = pt.y - off.y + (-press - (x - pt.x) * n.x - (zc + off.z - pt.z) * n.z) / n.y
        R = _lean(lean, yaw, roll); M = R.to_4x4(); M.translation = (x, y, zc)
        _seat(bm, M, [((0, 0, fz), (0, 0, 1)), back]); Zw = R @ Vector((0, 0, 1))
        return (Vector((x, y, zc)) + Zw * (t * 0.45 + bend * h * 0.15), Zw)
    cols = 1 if mwid < 1.15 else 2; n_pillows = max(1, min(int(n_pillows), 2 * cols))
    pw = min(0.9, (mwid - 0.05) / cols - 0.035) if cols == 2 else min(0.7, mwid - 0.14); ph = 0.5 if pw > 0.8 else 0.47 if pw > 0.6 else 0.43; pt_ = 0.21
    xs = [0.0] if cols == 1 else [-(pw / 2 + 0.022), pw / 2 + 0.022]; planes = {}
    for i in range(n_pillows):
        row = i // cols; x = xs[i % cols] if (n_pillows - row * cols) >= cols else 0.0; x += rs.normal(0, 0.008)
        if L.flat:
            bm = _pillow_bm(pw * (1 - 0.03 * row), ph, pt_, seed + 31 * i, sag=0.25)
            planes[i % cols] = place(bm, x, ph, pt_, 86.0, wall, (0.5, 0.0), yaw=rs.normal(0, 0.03), floor_z=L.zt + 0.004 + row * pt_ * 0.62, press=-0.03)
        else:
            bm = _pillow_bm(pw * (1 - 0.03 * row), ph, pt_, seed + 31 * i, sag=0.7, bend=0.08)
            planes[i % cols] = place(bm, x, ph, pt_, 27.0 + 7.0 * row, planes.get(i % cols, wall) if row else wall, (0.0, 0.4) if row else (0.3, 0.35),
                                     yaw=rs.normal(0, 0.03), roll=rs.normal(0, 0.025), bend=0.08)
        objs.append(_bm_obj(f'{name} pillow {i + 1}', bm, [pillow_mat]))
    rows = (n_pillows + cols - 1) // cols
    if accent_mat is not None:
        cush = dict(nu=30, nv=30, pinch=0.13, welt=0.0035)
        if L.flat:                                           # one cushion standing on the mattress, slumped back onto the flat pillow
            yf = min(v.co.y for v in objs[-1].data.vertices); th = 50.0; ztop = L.zt + 0.004 + (rows - 1) * pt_ * 0.62
            back = (Vector((0, yf + 0.03, ztop + 0.12)), Vector((0, -math.cos(math.radians(th)), math.sin(math.radians(th)))))
            bm = _pillow_bm(0.4, 0.4, 0.16, seed + 77, sag=0.5, chop=0.5, **cush)
            place(bm, rs.normal(0, 0.03), 0.4, 0.16, th, back, (0.0, 0.5), yaw=0.12, roll=0.06, press=0.004)
            objs.append(_bm_obj(f'{name} cushion 1', bm, [accent_mat]))
        elif style == 'teak':                                # Indian bolster lying across in front of the pillows
            r = 0.1; ln = min(0.95, mwid * 0.58); bm = _bolster_bm(ln, r, seed + 78); pt, n = planes[0]; zc = L.zt + 0.004 + r - 0.016
            y = pt.y + ((r - 0.02) - (zc - pt.z) * n.z) / n.y; M = Matrix.Rotation(rs.normal(0, 0.02), 4, 'Z'); M.translation = (0.0, y, zc)
            _seat(bm, M, [((0, 0, L.zt + 0.004), (0, 0, 1)), (pt, Vector((0, n.y, n.z)).normalized())], k=0.009); objs.append(_bm_obj(f'{name} bolster', bm, [accent_mat]))
        else:
            sizes = [0.46, 0.46] if cols == 2 else [0.42]; cpl = []
            for k, sz in enumerate(sizes):
                sg = (-1, 1)[k] if cols == 2 else 0; x = sg * (pw / 2 - 0.05) + rs.normal(0, 0.012)
                bm = _pillow_bm(sz, sz, 0.19, seed + 80 + k, sag=0.45, chop=(0.7, 0.4)[k % 2], **cush)
                cpl.append(place(bm, x, sz, 0.19, 19.0, planes[k % cols], (0.0, 0.4), yaw=-sg * 0.1 + rs.normal(0, 0.03), roll=rs.normal(0, 0.04)))
                objs.append(_bm_obj(f'{name} cushion {k + 1}', bm, [accent_mat]))
            if lumbar_mat is not None and cols == 2 and style == 'upholstered':     # small lumbar cushion in the runner fabric, front and centre
                pt = (cpl[0][0] + cpl[1][0]) / 2; n = (cpl[0][1] + cpl[1][1]).normalized(); bm = _pillow_bm(0.52, 0.29, 0.14, seed + 90, sag=0.3, nu=30, nv=20, welt=0.003)
                place(bm, rs.normal(0, 0.015), 0.29, 0.14, 14.0, (pt, Vector((0, n.y, n.z)).normalized()), (0.0, 0.4), yaw=rs.normal(0, 0.03), roll=rs.normal(0, 0.03))
                objs.append(_bm_obj(f'{name} lumbar', bm, [lumbar_mat]))
    ymin = min(min(v.co.y for v in o.data.vertices) for o in objs)
    return objs, ymin

def make_bed(name, width=1.8, length=2.05, style='upholstered', head_color='#c17a58', cover_color='#f1eadb', runner_color=None,
             accent_color=None, wood='#4a2c1a', pillows=2, tuck=''):
    """Build a made-up bed into the current scene and return its root Empty (all parts parented, plain meshes without modifiers).

    width, length  the plan rectangle of the bed in metres: headboard back on y=+length/2, frame exactly `width` wide. The foot of
                   the frame stops ~8 cm short of y=-length/2 so that the hanging duvet ends on the rectangle (a bench can stand at
                   the foot); the 'teak' bed has a footboard and fills the full length. On the long sides the duvet overhangs the
                   frame by up to ~0.12 m (from ~0.6 m in front of the headboard, i.e. clear of nightstands).
    style          'upholstered' | 'cane' | 'teak' | 'simple'  (unknown -> 'upholstered')
    head_color     fabric of the padded headboard + rails ('upholstered' only; cane is natural cane, the others are wood)
    cover_color    duvet / quilt top -> material '<name> cover' (UVs in metres of cloth; reverse side '<name> cover reverse')
    runner_color   None, or the colour of a fringed throw folded across the foot -> material '<name> runner'
    accent_color   None, or the colour of the accent cushions (a bolster on the 'teak' bed) -> material '<name> accent'
    wood           legs / frame colour (nearest scanned wood re-tinted to it); pillows = number of sleeping pillows (1-4)
    tuck           '' | 'L' | 'R' | 'LR': long side(s) standing against a wall (L = -X, R = +X): the cover does not hang there
    root['dims'] = (w, d, h) true bounding size, root['frame'] = (width, length), root['mattress_top'] = z, root['style']."""
    style = style if style in STYLES else 'upholstered'; seed = _seed(name, style); width = max(0.75, float(width)); length = max(1.6, float(length))
    root = new_root(name)
    if style == 'upholstered': objs, L = _frame_upholstered(name, width, length, head_color, wood, seed)
    elif style == 'cane': objs, L = _frame_cane(name, width, length, wood, seed)
    elif style == 'teak': objs, L = _frame_teak(name, width, length, wood, seed)
    else: objs, L = _frame_simple(name, width, length, wood, seed)
    quilt = 0.1 if style in ('teak', 'simple') else 0.0                    # thin quilts are diamond-stitched, the duvets are plain
    cover = _fabric(f'{name} cover', cover_color, crumple=0.3, quilt=quilt); reverse = _fabric(f'{name} cover reverse', _mix(cover_color, '#f4efe6', 0.7), crumple=0.3)
    sheet = _fabric('bed sheet', '#f4efe5', crumple=0.25); pill = _fabric('bed pillow', '#f6f2ea', crumple=0.3)
    objs += _mattress(name, L, sheet, mat('bed mattress', '#e6dfd2', rough=0.9), seed + 1)
    accent = runner = None
    if accent_color is not None:
        vel = style in ('upholstered', 'teak')
        accent = _fabric(f'{name} accent', accent_color, slots=('fabric_velvet', 'fabric_linen') if vel else ('fabric_linen', 'fabric_cotton'), velvet=vel, crumple=0.0 if vel else 0.2)
    if runner_color is not None: runner = _fabric(f'{name} runner', runner_color, slots=('fabric_boucle', 'fabric_cotton', 'fabric_linen'), crumple=0.2)
    soft, ymin = _soft_goods(name, L, style, pillows, pill, accent, runner, seed + 2); objs += soft
    zone = min(0.78, max(0.4, L.y1 - ymin + 0.025))
    D = _Drape(L, L.th, L.hem, seed + 3, split=L.footboard, foot_hang=0.11 if L.footboard else None, tuck=tuck, wr=0.8 if L.th < 0.03 else 1.0)
    duvet, bf = _duvet(f'{name} duvet', D, [cover, reverse], seed + 3, zone=zone, fold_len=0.3 if width >= 1.2 else 0.24); objs.append(duvet)
    if runner is not None: objs.append(_runner(f'{name} runner', D, runner, seed + 4, width=0.44 if width >= 1.2 else 0.36))
    objs = [o for o in objs if o is not None]; adopt(root, *objs)
    bpy.context.view_layer.update(); pts = np.array([o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]); lo = pts.min(0); hi = pts.max(0)
    root['dims'] = tuple(float(x) for x in (hi - lo)); root['frame'] = (width, length); root['mattress_top'] = float(L.zt); root['style'] = style
    return root

if __name__ == '__main__':
    import time
    demo = [('Demo king upholstered', dict(width=1.8, length=2.05, style='upholstered', head_color='#c17a58', cover_color='#f1eadb', runner_color='#b9694a', accent_color='#1f5257', wood='#4a2c1a')),
            ('Demo queen cane', dict(width=1.6, length=2.05, style='cane', cover_color='#8f9c7c', runner_color='#c17a58', accent_color='#cb9a3f', wood='#8a5a33')),
            ('Demo queen teak', dict(width=1.6, length=2.1, style='teak', cover_color='#2b3f63', runner_color='#f1eadb', accent_color='#cb9a3f', wood='#4a2c1a')),
            ('Demo single simple', dict(width=1.0, length=2.0, style='simple', cover_color='#dcb5a3', accent_color='#2a6a6c', wood='#c7a274', pillows=1))]
    only = [a for a in sys.argv[1:] if a in STYLES]; combined = not only or 'all' in sys.argv[1:]
    for nm, kw in demo:
        if only and kw['style'] not in only: continue
        reset_scene(); t = time.time(); r = make_bed(nm, **kw)
        print(nm, 'built in %.1fs' % (time.time() - t), 'dims', [round(x, 3) for x in r['dims']], flush=True)
        thumb([r], 'proc_bed_' + kw['style'])
    if combined:
        reset_scene(); roots = []; x = 0.0
        for nm, kw in demo:
            r = make_bed(nm, **kw); r.location.x = x + kw['width'] / 2; x += kw['width'] + 0.55; roots.append(r)
        thumb(roots, 'proc_bed')
