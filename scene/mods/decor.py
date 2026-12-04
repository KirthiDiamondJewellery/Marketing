"""Decor and planters built procedurally (see common.py for the module CONTRACT).

    make_mirror(name, radius=0.4, style='brass_round')                         wall piece: 'brass_round' | 'arched' | 'sunburst'
    make_art(name, width=0.8, height=1.0, style='miniature', frame='teak', seed=0, glass=True)
                                                                               wall piece: 'miniature' | 'botanical' | 'abstract' | 'textile', frame 'teak' | 'brass' | 'black'
    make_vase(name, height=0.3, style='ceramic', color='#2a6a6c', stems=None)  'ceramic' | 'brass' | 'terracotta'; stems None | 'pampas' | 'eucalyptus' | 'marigold' | 'palm'
    make_urli(name, radius=0.22)                                               brass urli with water, marigolds, rose petals, floating diyas; root['bulb']
    make_planter(name, radius=0.2, height=0.35, style='terracotta', color=None) 'terracotta' | 'ceramic' | 'brass' | 'basket' | 'concrete'; root['soil_z'], root['soil_r']
    make_books(name, count=4, width=0.24)                                      horizontal stack of cloth-bound hardbacks
    make_candle(name, height=0.25)                                             brass candlestick + taper candle; root['bulb']
    make_lantern(name, height=0.42, style='brass')                             'brass' (Moroccan, pierced + glazed) | 'wood' (teak frame, glass); root['bulb']
    make_tulsi(name, height=0.82)                                              tulsi vrindavan pedestal with diya niche and a holy-basil bush; root['bulb']
    add_glow(root, power=1.5, color=(1.0, 0.62, 0.30))                         optional: small warm point light at root['bulb'] (parented to the root)
    surface(slot)                                                              texture-set id for a slot of assets/manifest_surfaces.json (or None)

Everything is metres, Z up, built into the current scene under a root Empty (root['dims'] = (w, d, h)).
Floor/table pieces stand on z=0 centred on the origin; wall pieces have their origin on the wall plane (wall at +Y) at the CENTRE of the piece.
Pictures are painted with numpy/PIL into S/assets/gen/decor/ (cached by style, seed and aspect ratio).
Flames are emissive for camera and glossy rays only (no noise from tiny mesh lights): put a small point light at root['bulb'] (add_glow) to light the surroundings.
"""
import bpy, bmesh, math, os, sys, json, hashlib, random
import numpy as np
from mathutils import Vector, Matrix

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)
from common import col, mat, pbr, add_bump, box, cyl, smooth, finish, new_root, adopt, thumb, reset_scene, obj_from_bm, P, S, ASSETS

GEN = os.path.join(ASSETS, 'gen', 'decor')
_GEN_VERSION = 1                      # bump to invalidate the cached generated images
PAL = dict(teal='#1f5257', teal2='#2a6a6c', indigo='#2b3f63', clay='#c17a58', ochre='#cb9a3f', sage='#8f9c7c', blush='#dcb5a3',
           ivory='#f1eadb', maroon='#7a2e3a', teak_dark='#4a2c1a', teak='#8a5a33', oak='#c7a274', brass='#b8893a')
TAU = 2 * math.pi

# ================================================================================================ surface manifest (scanned texture sets)
_MAN = {'mtime': -1, 'slots': {}}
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
    """Poly Haven texture-set id chosen for a surface slot ('wood_teak', 'metal_brass', ...) in S/assets/manifest_surfaces.json, or None when the
    manifest, the slot or the downloaded set (S/assets/tex/<id>/maps.json) is missing -> callers fall back to a procedural material."""
    e = _manifest().get(slot)
    return e['id'] if e and _texset(e['id']) else None
_PH_DIMS = {}
def _tex_tile(slot, tex_id, default=0.5):
    """metres covered by one repeat of a scanned set: manifest value, else the catalogue's real-world size"""
    e = _manifest().get(slot) or {}
    for k in ('tile', 'tile_m', 'size_m', 'size'):
        if isinstance(e.get(k), (int, float)) and e[k] > 0: return float(e[k])
    if not _PH_DIMS:
        try: _PH_DIMS.update({k: v.get('dimensions') for k, v in json.load(open(os.path.join(ASSETS, 'ph_textures.json'))).items()})
        except Exception: _PH_DIMS['_'] = None
    d = _PH_DIMS.get(tex_id)
    return float(d[0]) / 1000.0 if d and d[0] else default
_GRAIN = {}
def _grain_along_u(tex_id):
    """True when the wood grain of a scanned set runs along the image U axis (horizontal streaks)"""
    if tex_id not in _GRAIN:
        try:
            from PIL import Image
            a = np.asarray(Image.open(_texset(tex_id)['Diffuse']).convert('L').resize((256, 256)), np.float32)
            _GRAIN[tex_id] = bool(np.abs(np.diff(a, axis=0)).mean() > np.abs(np.diff(a, axis=1)).mean())
        except Exception: _GRAIN[tex_id] = True
    return _GRAIN[tex_id]

# ================================================================================================ small numeric / image helpers
def _seed(*parts): return int(hashlib.md5(repr(parts).encode()).hexdigest()[:8], 16)
def _hx(h):
    """'#rrggbb' -> (r, g, b) 0..255"""
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def _mx(a, b, t): return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))
def _sh(c, f): return tuple(int(max(0, min(255, round(v * f)))) for v in c[:3])
def _sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def _vnoise(h, w, cells, rng, octaves=1, persist=0.5):
    """smooth value noise (h, w) in about [-1, 1]; cells = lattice cells along the longer side for the first octave"""
    from PIL import Image
    out = np.zeros((h, w), np.float32); amp, tot = 1.0, 0.0; m = float(max(h, w))
    for o in range(octaves):
        cy = max(1, int(round(cells * h / m * 2 ** o))); cx = max(1, int(round(cells * w / m * 2 ** o)))
        g = rng.random((cy + 3, cx + 3)).astype(np.float32)
        out += amp * np.asarray(Image.fromarray(g).resize((w, h), Image.Resampling.BICUBIC), np.float32); tot += amp; amp *= persist
    return (out / tot - 0.5) * 2.0
def _streaks(h, w, n_across, stretch, rng, horizontal=True):
    """brush / thread streak noise in about [-1, 1]: n_across streaks across the short direction, each `stretch` times longer than wide"""
    from PIL import Image
    if horizontal: g = rng.random((n_across + 3, max(2, int(n_across * w / h / stretch)) + 3)).astype(np.float32)
    else: g = rng.random((max(2, int(n_across * h / w / stretch)) + 3, n_across + 3)).astype(np.float32)
    return (np.asarray(Image.fromarray(g).resize((w, h), Image.Resampling.BICUBIC), np.float32) - 0.5) * 2.0
def _warp(a, dx, dy):
    """displace an (H, W, C) float image by per-pixel offsets (bilinear)"""
    H, W = a.shape[:2]; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    x = np.clip(xx + dx, 0, W - 1.001); y = np.clip(yy + dy, 0, H - 1.001); del xx, yy
    x0 = x.astype(np.int32); y0 = y.astype(np.int32); fx = (x - x0)[..., None]; fy = (y - y0)[..., None]
    return a[y0, x0] * (1 - fx) * (1 - fy) + a[y0, x0 + 1] * fx * (1 - fy) + a[y0 + 1, x0] * (1 - fx) * fy + a[y0 + 1, x0 + 1] * fx * fy
def _blur(a, r):
    """gaussian blur of a float (H, W) array in 0..1 through PIL"""
    from PIL import Image, ImageFilter
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
def _save_png(a, path):
    from PIL import Image
    im = a if isinstance(a, Image.Image) else Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    os.makedirs(os.path.dirname(path), exist_ok=True); tmp = path + '.tmp.png'; im.save(tmp, compress_level=4); os.replace(tmp, path)
def _regen(path): return bool(os.environ.get('DECOR_REGEN')) or not os.path.exists(path)
def _img(path, colorspace='sRGB'):
    im = bpy.data.images.load(path, check_existing=True); im.colorspace_settings.name = colorspace; return im
def _cr(pts, n=6, closed=False):
    """Catmull-Rom spline through 2D/3D control points -> list of tuples (n samples per span)"""
    P_ = [np.asarray(p, float) for p in pts]; k = len(P_)
    if k < 3 and not closed: return [tuple(map(float, p)) for p in P_]
    out = []; spans = k if closed else k - 1
    for i in range(spans):
        if closed: p0, p1, p2, p3 = P_[(i - 1) % k], P_[i], P_[(i + 1) % k], P_[(i + 2) % k]
        else: p0, p1, p2, p3 = P_[max(i - 1, 0)], P_[i], P_[i + 1], P_[min(i + 2, k - 1)]
        for j in range(n):
            t = j / n; out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    if not closed: out.append(P_[-1])
    return [tuple(map(float, p)) for p in out]
def _runs(*runs, n=6):
    """profile made of several smooth runs joined with sharp corners (consecutive runs share their end point)"""
    out = []
    for r in runs:
        c = _cr(r, n); out += c if not out else c[1:]
    return out

# ================================================================================================ pictures (painted with PIL)
_ART_PX = 1400                        # long side of a generated picture in pixels
_GOLD = (214, 172, 84); _GOLD_HI = (240, 214, 140); _GOLD_LO = (150, 108, 44)

def _lens(base, tip, wf=0.36, n=14, curl=0.0, belly=0.45):
    """pointed petal / leaf outline between two points -> closed list of (x, y)"""
    bx, by = base; tx, ty = tip; dx, dy = tx - bx, ty - by; L = math.hypot(dx, dy) or 1e-6; px, py = -dy / L, dx / L
    k = math.log(0.5) / math.log(belly); left, right = [], []
    for i in range(n + 1):
        t = i / n; hw = 0.5 * wf * L * math.sin(math.pi * t ** k) ** 0.85; b = curl * L * t * t
        cx, cy = bx + dx * t + px * b, by + dy * t + py * b
        left.append((cx + px * hw, cy + py * hw)); right.append((cx - px * hw, cy - py * hw))
    return left + right[::-1][1:-1]
def _petal(d, base, tip, wf, c_tip, c_base, line, lw, curl=0.0, steps=7, belly=0.45, vein=None):
    """flat-shaded petal: nested lenses grading from the tip colour to the base colour, inked outline"""
    for s in range(steps):
        f = 1 - 0.74 * s / steps; tp = (base[0] + (tip[0] - base[0]) * f, base[1] + (tip[1] - base[1]) * f)
        d.polygon(_lens(base, tp, wf * (1 - 0.3 * s / steps), curl=curl * f, belly=belly), fill=_mx(c_tip, c_base, (s / max(1, steps - 1)) ** 0.8))
    o = _lens(base, tip, wf, curl=curl, belly=belly)
    if vein:
        for a in (-0.16, 0.0, 0.16):
            dx, dy = tip[0] - base[0], tip[1] - base[1]; mid = (base[0] + dx * 0.55 - dy * a, base[1] + dy * 0.55 + dx * a)
            d.line(_cr([base, mid, (base[0] + dx * 0.86 - dy * a * 0.4, base[1] + dy * 0.86 + dx * a * 0.4)], 5), fill=vein, width=max(1, lw // 2))
    d.line(o + [o[0]], fill=line, width=lw, joint='curve')
def _lotus_side(d, cx, cy, L, u, rng, pink, openness=1.0, gold=True):
    """Pichwai lotus seen from the side; (cx, cy) = base of the cup, L = petal length in px"""
    c_tip, c_mid, c_base, line = pink; lw = max(2, int(1.6 * u))
    def pet(a, lf, wf, curl=0.0):
        a = math.radians(a) * openness; tip = (cx + math.sin(a) * L * lf, cy - math.cos(a) * L * lf)
        _petal(d, (cx + math.sin(a) * L * 0.05, cy), tip, wf, c_tip, c_base, line, lw, curl=curl, vein=(*c_mid, 150))
    for a, lf in ((-96, 0.80), (96, 0.80), (-74, 0.92), (74, 0.92)): pet(a, lf, 0.40, curl=0.10 * (1 if a < 0 else -1))
    for a, lf in ((-50, 1.0), (50, 1.0), (-25, 1.04), (25, 1.04)): pet(a, lf, 0.42, curl=0.05 * (1 if a < 0 else -1))
    pet(0, 1.02, 0.44)
    pw = L * 0.21; d.pieslice([cx - pw, cy - L * 0.52, cx + pw, cy - L * 0.16], 180, 360, fill=(196, 170, 70)); d.rectangle([cx - pw, cy - L * 0.345, cx + pw, cy - L * 0.30], fill=(196, 170, 70))
    for i in range(5): d.ellipse([cx - pw * 0.8 + i * pw * 0.4 - 1.6 * u, cy - L * 0.44 - 1.6 * u, cx - pw * 0.8 + i * pw * 0.4 + 1.6 * u, cy - L * 0.44 + 1.6 * u], fill=_GOLD_LO)
    for a, lf in ((-62, 0.74), (62, 0.74), (-36, 0.84), (36, 0.84)): pet(a, lf, 0.40, curl=0.07 * (1 if a < 0 else -1))
    for a, lf in ((-13, 0.80), (13, 0.80)): pet(a, lf, 0.42)
    cal = (86, 128, 84)
    for a in (-118, 118, -150, 150):
        r = math.radians(a); d.polygon(_lens((cx, cy - L * 0.02), (cx + math.sin(r) * L * 0.34, cy - math.cos(r) * L * 0.34), 0.5), fill=cal, outline=_sh(cal, 0.6))
    if gold:
        for a in (-50, -25, 0, 25, 50):
            r = math.radians(a) * openness; lf = 1.04 if abs(a) == 25 else 1.0
            x, y = cx + math.sin(r) * L * lf, cy - math.cos(r) * L * lf; d.ellipse([x - 2.4 * u, y - 2.4 * u, x + 2.4 * u, y + 2.4 * u], fill=_GOLD_HI)
def _lotus_top(d, cx, cy, r, u, rng, pink, rot=0.0):
    c_tip, c_mid, c_base, line = pink; lw = max(2, int(1.4 * u))
    for n, rr, ph, wf in ((11, 1.0, 0.0, 0.50), (9, 0.72, 0.5, 0.54), (7, 0.46, 0.25, 0.6)):
        for i in range(n):
            a = rot + TAU * (i + ph) / n; _petal(d, (cx + math.cos(a) * r * 0.10, cy + math.sin(a) * r * 0.10), (cx + math.cos(a) * r * rr, cy + math.sin(a) * r * rr), wf, c_tip, c_base, line, lw, steps=5)
    rc = r * 0.17; d.ellipse([cx - rc, cy - rc, cx + rc, cy + rc], fill=(200, 160, 62), outline=_GOLD_LO, width=lw)
    for i in range(7):
        a = TAU * i / 7; x, y = cx + math.cos(a) * rc * 0.58, cy + math.sin(a) * rc * 0.58; d.ellipse([x - 1.5 * u, y - 1.5 * u, x + 1.5 * u, y + 1.5 * u], fill=_GOLD_HI)
def _lotus_bud(d, base, tip, u, pink):
    c_tip, c_mid, c_base, line = pink; lw = max(2, int(1.4 * u)); dx, dy = tip[0] - base[0], tip[1] - base[1]
    _petal(d, base, tip, 0.46, c_tip, c_mid, line, lw, belly=0.36, steps=5)
    _petal(d, base, (base[0] + dx * 0.9 - dy * 0.10, base[1] + dy * 0.9 + dx * 0.10), 0.22, c_tip, c_base, line, max(1, lw // 2), belly=0.4, steps=3)
    cal = (86, 128, 84)
    for s in (-1, 1): d.polygon(_lens(base, (base[0] + dx * 0.36 - dy * 0.2 * s, base[1] + dy * 0.36 + dx * 0.2 * s), 0.5), fill=cal, outline=_sh(cal, 0.6))
def _lotus_leaf(d, cx, cy, r, u, rng, green, squash=1.0, rot=0.0, notch=None):
    """round lotus pad with a split, scalloped rim and radial veins"""
    notch = rng.uniform(0, TAU) if notch is None else notch; n = 72; pts = []; ph = rng.uniform(0, TAU); cr_, sr_ = math.cos(rot), math.sin(rot)
    def P2(a, rr):
        x, y = math.cos(a) * rr, math.sin(a) * rr * squash; return (cx + x * cr_ - y * sr_, cy + x * sr_ + y * cr_)
    for i in range(n + 1):
        a = notch + 0.10 + (TAU - 0.20) * i / n; pts.append(P2(a, r * (1 + 0.022 * math.sin(11 * a + ph) + 0.012 * math.sin(23 * a))))
    pts.append(P2(notch, r * 0.12))
    d.polygon(pts, fill=green); d.polygon([P2(notch + 0.14 + (TAU - 0.28) * i / n, r * 0.80) for i in range(n + 1)] + [P2(notch, r * 0.2)], fill=_mx(green, (255, 250, 200), 0.10))
    d.polygon([P2(notch + 0.2 + (TAU - 0.4) * i / n, r * 0.5) for i in range(n + 1)] + [P2(notch, r * 0.2)], fill=_mx(green, (255, 250, 200), 0.19))
    vein = (*_mx(green, (240, 232, 170), 0.5), 210)
    for i in range(15):
        a = notch + 0.28 + (TAU - 0.56) * i / 14; d.line([P2(a, r * 0.06), P2(a + 0.02, r * 0.90)], fill=vein, width=max(1, int(1.1 * u)))
        for s in (-1, 1): d.line([P2(a + 0.012, r * 0.62), P2(a + s * 0.075, r * 0.90)], fill=vein, width=max(1, int(0.8 * u)))
    d.line(pts + [pts[0]], fill=_sh(green, 0.5), width=max(2, int(1.5 * u)), joint='curve')
    c0 = P2(0, 0); d.ellipse([c0[0] - 2.6 * u, c0[1] - 2.6 * u, c0[0] + 2.6 * u, c0[1] + 2.6 * u], fill=_GOLD)

_COW_BODY = [(40, 9.4), (44.6, 13.4), (50, 16.8), (60, 17.8), (70, 17.2), (80, 17.6), (86, 20), (89.8, 25.5), (90.6, 33), (90, 40), (88.4, 46), (89, 51), (87.2, 60), (87, 66),
             (82.8, 66), (83.4, 60), (84, 53), (82, 48.6), (78.5, 46.6), (70, 47.4), (60, 47.6), (51, 46.6), (45.2, 44.4), (44.2, 49), (43.5, 54), (43, 60), (43, 66),
             (39, 66), (39.2, 60), (38.8, 54), (38.2, 48), (36.6, 43.5), (34, 40), (30.5, 36), (27.4, 30), (25.4, 23.6), (21.6, 24.8), (15, 28.2), (10.4, 28.8), (7.4, 26.2),
             (7.8, 22.4), (12.4, 17.2), (17.6, 12.4), (22, 9.8), (27, 9.6), (32, 10.2), (36, 9.0)]
_COW_FAR = [[(48, 43), (48.6, 49), (48, 54), (47.6, 60), (47.6, 66), (51.6, 66), (51.7, 60), (52.2, 54), (53.2, 48), (53.8, 43)],
            [(74, 44), (76.6, 49), (76.2, 53), (75.4, 60), (75.4, 66), (79.4, 66), (79.5, 60), (80.4, 53), (81.8, 48), (82.6, 44)]]
def _cow(k, rng, accent=(196, 74, 44)):
    """Pichwai-style white cow facing left on a transparent layer; k = pixels per cow unit (the cow is 100 units long)"""
    from PIL import Image, ImageDraw, ImageFilter, ImageChops
    W, H = int(104 * k), int(80 * k); oy = 10.0
    def T(pts): return [(x * k, (y + oy) * k) for x, y in pts]
    ink = (70, 48, 40); lw = max(2, int(0.42 * k)); layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    def part(polys, fill, shade=True):
        m = Image.new('L', (W, H), 0); dm = ImageDraw.Draw(m)
        for p in polys: dm.polygon(T(p), fill=255)
        big = m.filter(ImageFilter.MaxFilter(2 * lw + 1)); layer.paste(Image.new('RGB', (W, H), ink), (0, 0), big)
        body = Image.new('RGB', (W, H), fill)
        if shade:        # soft grey modelling along the undersides
            sh = ImageChops.subtract(m, ImageChops.offset(m, 0, -int(3.2 * k))).filter(ImageFilter.GaussianBlur(1.6 * k))
            body = Image.composite(Image.new('RGB', (W, H), _mx(fill, (150, 132, 120), 0.55)), body, sh.point(lambda v: int(v * 0.55)))
        layer.paste(body, (0, 0), m)
    d = ImageDraw.Draw(layer, 'RGBA')
    tail = _cr([(89.6, 24), (93.2, 30), (94.4, 41), (93.6, 51), (93.2, 57)], 8)
    d.line(T(tail), fill=ink, width=int(1.5 * k) + 2 * lw, joint='curve'); d.line(T(tail), fill=(236, 228, 212), width=int(1.5 * k), joint='curve')
    d.polygon(T(_lens((93.3, 55.5), (93.8, 65.5), 0.42)), fill=(58, 40, 34))
    part([_cr(p, 5, closed=True) for p in _COW_FAR], (226, 216, 198))
    def horn(pts, w0):
        c = _cr(pts, 8); n = len(c); L_, R_ = [], []
        for i, (x, y) in enumerate(c):
            x2, y2 = c[min(i + 1, n - 1)]; x1, y1 = c[max(i - 1, 0)]; tx, ty = x2 - x1, y2 - y1; q = math.hypot(tx, ty) or 1; hw = w0 * (1 - i / (n - 1)) ** 0.8 * 0.5
            L_.append((x - ty / q * hw, y + tx / q * hw)); R_.append((x + ty / q * hw, y - tx / q * hw))
        poly = L_ + R_[::-1]; d.polygon(T(poly), fill=_GOLD); d.line(T(poly + [poly[0]]), fill=_GOLD_LO, width=lw, joint='curve')
        d.line(T(c[1:n // 2]), fill=(*_GOLD_HI, 230), width=max(1, lw // 2))
    horn([(23.6, 10.4), (24.2, 5.6), (27.0, 1.6), (31.4, -0.4)], 3.0)
    part([_cr([(76.4, 46.4), (80.8, 46.6), (80.4, 49.9), (78.6, 50.8), (76.8, 49.6)], 4, closed=True)], (238, 200, 190), shade=False)
    part([_cr(_COW_BODY, 5, closed=True)], (246, 240, 226))
    horn([(19.6, 11.8), (18.0, 6.8), (19.6, 2.4), (23.4, 0.2)], 2.8)
    ear = _cr([(22.6, 11.6), (26.6, 10.6), (31.4, 13.6), (27.4, 15.8), (23.2, 14)], 5, closed=True)
    d.polygon(T(ear), fill=(240, 220, 204)); d.line(T(ear + [ear[0]]), fill=ink, width=lw, joint='curve'); d.line(T([(23.6, 12.8), (29.4, 13.6)]), fill=(206, 150, 136), width=lw)
    for x0 in (39.0, 82.8, 47.6, 75.4):       # hooves + ankle bells
        d.polygon(T([(x0 - 0.1, 63.4), (x0 + 4.1, 63.4), (x0 + 4.3, 66.3), (x0 - 0.3, 66.3)]), fill=(58, 40, 34))
        d.line(T([(x0 + 0.1, 60.6), (x0 + 4.0, 60.6)]), fill=accent, width=max(2, int(0.75 * k)))
        for i in range(3): cxx, cyy = (x0 + 0.8 + 1.25 * i) * k, (61.7 + oy) * k; d.ellipse([cxx - 0.38 * k, cyy - 0.38 * k, cxx + 0.38 * k, cyy + 0.38 * k], fill=_GOLD)
    d.polygon(T(_lens((13.0, 19.0), (17.9, 17.3), 0.52)), fill=(250, 248, 240), outline=ink); ex, ey = 15.5 * k, (18.15 + oy) * k
    d.ellipse([ex - 0.95 * k, ey - 0.95 * k, ex + 0.95 * k, ey + 0.95 * k], fill=(30, 22, 20)); d.ellipse([ex - 0.2 * k, ey - 0.6 * k, ex + 0.25 * k, ey - 0.15 * k], fill=(255, 255, 255))
    d.line(T(_cr([(12.4, 17.4), (15.4, 15.6), (19.0, 15.4)], 5)), fill=ink, width=lw); d.line(T([(17.9, 17.3), (19.6, 16.6)]), fill=ink, width=lw)
    d.polygon(T(_cr([(7.5, 26.0), (8.0, 22.9), (10.3, 22.6), (10.9, 25.6), (9.6, 28.2)], 4, closed=True)), fill=(222, 184, 174))
    d.ellipse([8.5 * k, (23.9 + oy) * k, 9.6 * k, (25.0 + oy) * k], fill=ink); d.line(T(_cr([(8.4, 27.2), (10.6, 27.3), (12.8, 26.2)], 4)), fill=ink, width=lw)
    d.line(T(_cr([(26.6, 23.4), (29.4, 29.4), (33.2, 35.4), (37.2, 40.6)], 6)), fill=(*ink, 140), width=max(1, lw // 2))        # dewlap fold
    neck = _cr([(32.6, 10.6), (31.0, 18), (31.0, 26), (33.0, 33.6)], 8)
    d.line(T(neck), fill=accent, width=int(1.5 * k)); d.line(T(neck), fill=_GOLD, width=max(1, int(0.4 * k)))
    for i, (x, y) in enumerate(neck[2::3]): d.ellipse([(x - 1.1) * k - 0.55 * k, (y + oy) * k - 0.55 * k, (x - 1.1) * k + 0.55 * k, (y + oy) * k + 0.55 * k], fill=_GOLD, outline=_GOLD_LO)
    bx, by = 33.8 * k, (35.8 + oy) * k; d.ellipse([bx - 1.3 * k, by - 1.3 * k, bx + 1.3 * k, by + 1.3 * k], fill=_GOLD, outline=_GOLD_LO, width=lw)
    for (x, y, r) in ((49, 24, 1.0), (58, 31, 1.1), (65.5, 23.5, 1.0), (73, 31.5, 1.1), (81, 25, 1.0), (51, 35, 0.9), (84.5, 35, 0.9), (40.6, 15.2, 0.9), (57.5, 41, 0.9), (73.5, 41, 0.9), (65.5, 37.4, 1.0), (41.6, 28, 0.9), (44.6, 39, 0.8)):
        for i in range(5):        # five-dot flowers
            a = TAU * i / 5 + x; px, py = (x + math.cos(a) * r * 1.25) * k, (y + oy + math.sin(a) * r * 1.25) * k
            d.ellipse([px - r * 0.62 * k, py - r * 0.62 * k, px + r * 0.62 * k, py + r * 0.62 * k], fill=accent)
        d.ellipse([(x - 0.42 * r) * k, (y + oy - 0.42 * r) * k, (x + 0.42 * r) * k, (y + oy + 0.42 * r) * k], fill=_GOLD)
    return layer

def _art_miniature(W, H, seed):
    """Pichwai-inspired lotus pond (kamal talai): cows among lotuses on jewel-coloured water inside a floral border"""
    from PIL import Image, ImageDraw
    rng = np.random.default_rng(_seed('miniature', seed)); ss = 2; w, h = W * ss, H * ss; u = min(w, h) / 1000.0; variant = seed % 3
    water = [((24, 70, 80), (14, 40, 58)), ((20, 30, 46), (10, 14, 26)), ((148, 56, 50), (108, 36, 44))][variant]
    bground = [(112, 36, 50), (188, 142, 62), (26, 72, 76)][variant]; cows = variant != 1
    pinks = [((204, 74, 112), (236, 150, 170), (252, 236, 232), (128, 34, 66)), ((222, 110, 132), (242, 178, 186), (253, 242, 236), (140, 44, 74)), ((236, 222, 206), (246, 238, 226), (255, 252, 244), (140, 96, 84))]
    if variant == 2: pinks = [((244, 226, 208), (250, 240, 228), (255, 252, 246), (150, 84, 70)), ((238, 168, 150), (246, 206, 192), (254, 240, 232), (136, 52, 50)), pinks[2]]
    greens = [(70, 122, 88), (48, 98, 78), (112, 146, 96), (88, 134, 104)]
    im = Image.new('RGB', (w, h), bground); bw = int(88 * u); x0, y0, x1, y1 = bw, bw, w - bw, h - bw; Fw, Fh = x1 - x0, y1 - y0; cx = (x0 + x1) / 2
    g = np.linspace(0, 1, Fh, dtype=np.float32)[:, None, None]; fld = (np.array(water[0], np.float32) * (1 - g) + np.array(water[1], np.float32) * g) * np.ones((1, Fw, 1), np.float32)
    fld *= (1 + 0.10 * _vnoise(Fh, Fw, 5, rng, 3))[..., None]; im.paste(Image.fromarray(np.clip(fld, 0, 255).astype(np.uint8)), (x0, y0)); d = ImageDraw.Draw(im, 'RGBA')
    rip = (*_mx(water[0], (190, 226, 220), 0.30), 70); row = 0; yy = y0 + 10 * u       # stylised ripples: rows of little arcs
    while yy < y1 - 6 * u:
        xx = x0 + (row % 2) * 13 * u - 6 * u
        while xx < x1:
            d.arc([xx, yy - 5 * u, xx + 22 * u, yy + 7 * u], 200, 340, fill=rip, width=max(1, int(1.3 * u))); xx += 26 * u
        yy += 12.5 * u; row += 1
    # ---- hero elements and the cow zone
    avoid = []; cwid = 0.47 * Fw; kc = cwid / 100.0; hoof_y = y1 - 0.065 * Fh
    if cows:
        gap = 0.012 * Fw; cow_top = hoof_y - 76 * kc
        avoid.append((cx - gap - 0.97 * cwid, cow_top + 14 * kc, cx + gap + 0.97 * cwid, hoof_y - 13 * kc))
    hero_L = 0.155 * Fw; hero = (cx, y0 + (0.30 if cows else 0.36) * Fh)
    # ---- dart throwing on the left half, mirrored
    def blocked(x, y, r):
        return any(x + r > a and x - r < c and y + r > b and y - r < e for a, b, c, e in avoid)
    leaves, flowers, tops = [], [], []
    def throw(lst, n, rmin, rmax, others, sep, tries=400, yr=(0.02, 0.98)):
        for _ in range(tries):
            if len(lst) >= n: break
            r = rng.uniform(rmin, rmax) * Fw; x = rng.uniform(x0 + r * 0.75, cx + r * 0.2); y = rng.uniform(y0 + yr[0] * Fh + r * 0.7, y0 + yr[1] * Fh - r * 0.7)
            if cx - x < r * 1.02: x = cx
            if blocked(x, y, r * 0.6): continue
            if any(math.hypot(x - a, y - b) < (r + c) * sep for a, b, c in others + lst): continue
            if any(math.hypot(2 * cx - x - a, y - b) < (r + c) * sep for a, b, c in lst) and x != cx: continue
            lst.append((x, y, r))
    area = Fw * Fh / (Fw * Fw)
    throw(leaves, int(7.5 * area) + 2, 0.085, 0.125, [], 0.80)
    throw(leaves, int(13 * area) + 4, 0.05, 0.075, [], 0.84)
    hero_c = [(hero[0], hero[1] - hero_L * 0.45, hero_L * 1.05)]
    throw(flowers, int(3.6 * area) + 1, 0.085, 0.105, hero_c, 1.0)
    throw(tops, int(2.2 * area) + 1, 0.050, 0.062, hero_c + flowers, 1.02)
    def both(lst): return [(x, y, r, 1) for x, y, r in lst] + [(2 * cx - x, y, r, -1) for x, y, r in lst if x != cx]
    for i, (x, y, r, s) in enumerate(sorted(both(leaves), key=lambda e: -e[2])):
        lr = np.random.default_rng(_seed('leaf', seed, round(min(x, 2 * cx - x)), round(y))); a = lr.uniform(0, TAU)
        _lotus_leaf(d, x, y, r, u, lr, greens[int(lr.integers(0, len(greens)))], squash=lr.uniform(0.78, 1.0), rot=lr.uniform(-0.4, 0.4) * s, notch=a if s > 0 else math.pi - a)
    # buds on curved stems growing out of the pads
    budl = []
    for (x, y, r) in leaves:
        lr = np.random.default_rng(_seed('bud', seed, round(x), round(y)))
        for j in range(int(lr.integers(0, 3))):
            a = lr.uniform(-2.5, -0.6); L = r * lr.uniform(1.15, 1.7); bx, by = x + math.cos(a) * r * 0.5, y + math.sin(a) * r * 0.5; tx, ty = x + math.cos(a) * (r * 0.5 + L), y + math.sin(a) * (r * 0.5 + L) - 0.2 * L
            if not (x0 + 30 * u < tx < cx - 20 * u and y0 + 30 * u < ty < y1 - 30 * u) or blocked(tx, ty, 26 * u): continue
            if any(math.hypot(tx - a_, ty - b_) < c_ * 1.0 + 26 * u for a_, b_, c_ in flowers + tops + hero_c + budl): continue
            budl.append((tx, ty, 30 * u)); bl = 0.058 * Fw * lr.uniform(0.85, 1.15)
            for s in (1, -1):
                X = (lambda v: v) if s > 0 else (lambda v: 2 * cx - v); bend = lr.uniform(-0.25, 0.25) if s > 0 else 0
                mid = ((bx + tx) / 2 + (ty - by) * 0.22, (by + ty) / 2 - (tx - bx) * 0.22); stem = _cr([(X(bx), by), (X(mid[0]), mid[1]), (X(tx), ty)], 8)
                d.line(stem, fill=(52, 86, 60), width=max(2, int(3.2 * u)), joint='curve'); d.line(stem, fill=(126, 160, 104), width=max(1, int(1.5 * u)), joint='curve')
                dx_, dy_ = stem[-1][0] - stem[-3][0], stem[-1][1] - stem[-3][1]; q = math.hypot(dx_, dy_) or 1
                _lotus_bud(d, stem[-1], (stem[-1][0] + dx_ / q * bl, stem[-1][1] + dy_ / q * bl), u, pinks[j % 2])
    for (x, y, r, s) in both(tops): _lotus_top(d, x, y, r, u, rng, pinks[1], rot=0.3 * s)
    if cows:
        cow = _cow(kc, rng, accent=(196, 74, 44) if variant == 0 else (176, 52, 60)); ch = cow.size[1]; top = int(hoof_y - (66.3 + 10) * kc)
        im.paste(cow, (int(cx + 0.012 * Fw - 7 * kc), top), cow); cl = cow.transpose(Image.Transpose.FLIP_LEFT_RIGHT); im.paste(cl, (int(cx - 0.012 * Fw + 7 * kc) - cl.size[0], top), cl)
        d = ImageDraw.Draw(im, 'RGBA')
        fg = []          # foreground pads and blooms hiding the hooves
        throw(fg, 5, 0.05, 0.07, [], 0.86, yr=(1 - 0.115, 1.0))
        for (x, y, r, s) in both(fg):
            lr = np.random.default_rng(_seed('fg', seed, round(min(x, 2 * cx - x)), round(y))); _lotus_leaf(d, x, y, r, u, lr, greens[int(lr.integers(0, len(greens)))], squash=0.7, rot=0.2 * s)
        for (x, y, r, s) in both([(cx - 0.33 * Fw, y1 - 0.02 * Fh, 0.07 * Fw), (cx, y1 - 0.012 * Fh, 0.075 * Fw), (cx - 0.165 * Fw, y1 - 0.03 * Fh, 0.045 * Fw)]): _lotus_side(d, x, y, r, u, rng, pinks[0 if r > 0.05 * Fw else 1])
    for (x, y, r, s) in both(flowers): _lotus_side(d, x, y + r * 0.42, r, u, rng, pinks[0], openness=1.0)
    _lotus_side(d, hero[0], hero[1] + hero_L * 0.42, hero_L, u, rng, pinks[0])
    for _ in range(int(70 * area)):        # gold flecks on the water
        x, y = rng.uniform(x0 + 8 * u, x1 - 8 * u), rng.uniform(y0 + 8 * u, y1 - 8 * u); r = rng.uniform(1.0, 2.0) * u; px = im.getpixel((int(x), int(y)))
        if abs(px[0] - water[0][0]) + abs(px[1] - water[0][1]) + abs(px[2] - water[0][2]) < 110: d.ellipse([x - r, y - r, x + r, y + r], fill=(*_GOLD_HI, 220))
    # ---- border: vine scroll with leaves and little blossoms between ruled gold lines
    d.rectangle([0, 0, w, bw], fill=bground); d.rectangle([0, h - bw, w, h], fill=bground); d.rectangle([0, 0, bw, h], fill=bground); d.rectangle([w - bw, 0, w, h], fill=bground)
    vine = _GOLD if variant != 1 else (112, 36, 50); leafc = (96, 140, 96) if variant != 2 else (150, 178, 120); blossom = pinks[1]
    def band(p0, p1, n):
        (ax, ay), (bx_, by_) = p0, p1; dx, dy = bx_ - ax, by_ - ay; L = math.hypot(dx, dy); tx, ty = dx / L, dy / L; nx, ny = -ty, tx; amp = bw * 0.17; per = L / n
        pts = [(ax + tx * s + nx * amp * math.sin(TAU * s / per), ay + ty * s + ny * amp * math.sin(TAU * s / per)) for s in np.linspace(0, L, n * 16 + 1)]
        d.line(pts, fill=vine, width=max(2, int(2.6 * u)), joint='curve')
        for i in range(2 * n):
            s = (i + 0.5) * per / 2; sg = 1 if i % 2 == 0 else -1; bx2, by2 = ax + tx * s + nx * amp * sg, ay + ty * s + ny * amp * sg
            if i % 2 == 0:
                c = (bx2 - nx * amp * 1.5 * sg + tx * 0, by2 - ny * amp * 1.5 * sg); r = bw * 0.135
                for j in range(6):
                    a = TAU * j / 6 + 0.3; _petal(d, c, (c[0] + math.cos(a) * r, c[1] + math.sin(a) * r), 0.62, blossom[0], blossom[2], blossom[3], max(1, int(1.0 * u)), steps=3)
                d.ellipse([c[0] - r * 0.24, c[1] - r * 0.24, c[0] + r * 0.24, c[1] + r * 0.24], fill=_GOLD_HI, outline=_GOLD_LO)
            else:
                for q in (-1, 1):
                    tip = (bx2 - nx * amp * 1.75 * sg + tx * q * bw * 0.20, by2 - ny * amp * 1.75 * sg + ty * q * bw * 0.20)
                    d.polygon(_lens((bx2 - nx * amp * 0.3 * sg, by2 - ny * amp * 0.3 * sg), tip, 0.46), fill=leafc, outline=_sh(leafc, 0.55))
    mid = bw * 0.5; nx_ = max(3, int(round((w - 2 * bw) / (bw * 1.25)))); ny_ = max(3, int(round((h - 2 * bw) / (bw * 1.25))))
    band((bw, mid), (w - bw, mid), nx_); band((w - bw, h - mid), (bw, h - mid), nx_); band((mid, h - bw), (mid, bw), ny_); band((w - mid, bw), (w - mid, h - bw), ny_)
    for (qx, qy) in ((mid, mid), (w - mid, mid), (mid, h - mid), (w - mid, h - mid)): _lotus_top(d, qx, qy, bw * 0.36, u, rng, pinks[0])
    for inset, colr, wd in ((bw * 0.045, _GOLD, 3.2), (bw * 0.13, (240, 230, 208), 1.4), (bw * 0.90, (240, 230, 208), 1.4), (bw * 0.975, _GOLD, 3.6)):
        d.rectangle([inset, inset, w - inset, h - inset], outline=colr, width=max(2, int(wd * u)))
    d.rectangle([0, 0, w - 1, h - 1], outline=_sh(bground, 0.55), width=max(2, int(3 * u)))
    a = np.asarray(im.resize((W, H), Image.Resampling.LANCZOS), np.float32) / 255
    a *= (1 + 0.045 * _vnoise(H, W, 7, rng, 3) + 0.018 * rng.standard_normal((H, W)).astype(np.float32))[..., None]       # pigment mottling + cloth grain
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); vg = 1 - 0.10 * (((xx / W - 0.5) * 2) ** 2 + ((yy / H - 0.5) * 2) ** 2) ** 1.5
    return np.clip(a * vg[..., None] * np.array([1.0, 0.985, 0.95], np.float32), 0, 1)

def _paper(H, W, rng, base=(243, 235, 214)):
    """cream watercolour paper: soft tonal clouds, grain, a few fibres and foxing specks -> float (H, W, 3)"""
    from PIL import Image, ImageDraw
    a = np.ones((H, W, 3), np.float32) * (np.array(base, np.float32) / 255)
    a *= (1 + 0.022 * _vnoise(H, W, 4, rng, 3) + 0.016 * _vnoise(H, W, 90, rng, 2) + 0.010 * rng.standard_normal((H, W)).astype(np.float32))[..., None]
    f = Image.new('L', (W, H), 0); d = ImageDraw.Draw(f)
    for _ in range(260):
        x, y = rng.uniform(0, W), rng.uniform(0, H); a_ = rng.uniform(0, TAU); L = rng.uniform(6, 22); d.line([(x, y), (x + math.cos(a_) * L, y + math.sin(a_) * L)], fill=int(rng.uniform(40, 110)), width=1)
    for _ in range(24):
        x, y = rng.uniform(0, W), rng.uniform(0, H); r = rng.uniform(0.8, 2.4); d.ellipse([x - r, y - r, x + r, y + r], fill=int(rng.uniform(60, 160)))
    a -= (np.asarray(f, np.float32) / 255 * 0.09)[..., None] * np.array([0.6, 0.8, 1.2], np.float32); return a
def _watercolour(pig, mask, paper, rng, pool=2.0):
    """lay a transparent wash over paper: pig = (H, W, 3) pigment colour 0..1, mask = (H, W) coverage. Uneven density, pooling at the wet edge, soft bleed."""
    H, W = mask.shape; st = np.concatenate([pig, mask[..., None]], 2)
    st = _warp(st, 1.6 * _vnoise(H, W, 70, rng, 2), 1.6 * _vnoise(H, W, 70, rng, 2)); pig, mask = st[..., :3], st[..., 3]
    dens = np.clip(1.0 + 0.26 * _vnoise(H, W, 7, rng, 4) + 0.12 * _vnoise(H, W, 60, rng, 2) + 0.05 * rng.standard_normal((H, W)).astype(np.float32), 0.5, 1.5)
    edge = np.clip(mask - _blur(mask, 4.0), 0, 1) * pool
    t = np.clip(pig, 0.02, 1) ** ((dens * (1 + edge))[..., None])
    return paper * (1 - mask[..., None] + mask[..., None] * t)
def _caption(im_arr, text, rng, frac=0.925):
    """small italic pencil caption under the study (skipped when no serif font is installed)"""
    from PIL import Image, ImageDraw, ImageFont
    H, W = im_arr.shape[:2]; font = None
    for f in ('/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf', '/usr/share/fonts/truetype/freefont/FreeSerifItalic.ttf'):
        try: font = ImageFont.truetype(f, max(10, int(0.021 * H))); break
        except Exception: pass
    if font is None: return im_arr
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m); tw = d.textlength(text, font=font); d.text(((W - tw) / 2, H * frac), text, fill=255, font=font)
    a = np.asarray(m, np.float32) / 255 * (0.62 + 0.2 * _vnoise(H, W, 120, rng)); return im_arr * (1 - a[..., None]) + np.array([0.30, 0.27, 0.25], np.float32) * a[..., None]

def _art_botanical(W, H, seed):
    """a single large leaf study in watercolour on cream paper: banana leaf / areca frond / fan palm (seed % 3)"""
    from PIL import Image, ImageDraw
    rng = np.random.default_rng(_seed('botanical', seed)); ss = 2; w, h = W * ss, H * ss; u = min(w, h) / 1000.0; kind = seed % 3
    pig = Image.new('RGB', (w, h), (255, 255, 255)); msk = Image.new('L', (w, h), 0); d = ImageDraw.Draw(pig); dm = ImageDraw.Draw(msk)
    def poly(pts, c): d.polygon(pts, fill=c); dm.polygon(pts, fill=255)
    def stroke(pts, c, wd): d.line(pts, fill=c, width=wd, joint='curve'); dm.line(pts, fill=255, width=wd, joint='curve')
    def taper(c, w0, w1, colr):
        n = len(c); L_, R_ = [], []
        for i, (x, y) in enumerate(c):
            x2, y2 = c[min(i + 1, n - 1)]; x1, y1 = c[max(i - 1, 0)]; tx, ty = x2 - x1, y2 - y1; q = math.hypot(tx, ty) or 1; hw = 0.5 * (w0 + (w1 - w0) * i / (n - 1))
            L_.append((x - ty / q * hw, y + tx / q * hw)); R_.append((x + ty / q * hw, y - tx / q * hw))
        poly(L_ + R_[::-1], colr)
    flip = -1 if (seed // 3) % 2 else 1
    def FX(x): return w / 2 + (x - 0.5) * w * flip
    if kind == 0:        # ---------------- banana leaf
        B = np.array([FX(0.44), 0.800 * h]); T = np.array([FX(0.60), 0.075 * h]); C = (B + T) / 2 + np.array([-0.10 * w * flip, 0.02 * h])
        def M(t): return (1 - t) ** 2 * B + 2 * t * (1 - t) * C + t * t * T
        def Tn(t):
            v = 2 * (1 - t) * (C - B) + 2 * t * (T - C); return v / np.linalg.norm(v)
        Lf = float(np.linalg.norm(T - B)) * 1.03; Wm = Lf * 0.205
        def hw(t): return Wm * (4 * t * (1 - t)) ** 0.40 * (1.06 - 0.16 * t) * (0.55 + 0.45 * min(1.0, t / 0.10)) if 0 < t < 1 else 0.0
        def E(t, s, f=1.0):
            m, tg = M(t), Tn(t); nr = np.array([-tg[1], tg[0]]); return m + (nr * s + tg * (0.42 + 0.30 * t) * min(1.0, (1 - t) / 0.14) ** 0.7) * hw(t) * f
        pet = _cr([tuple(M(0.02)), tuple(B - Tn(0) * 0.045 * h + np.array([0.003 * w * flip, 0])), tuple(B - Tn(0) * 0.088 * h + np.array([0.010 * w * flip, 0.003 * h]))], 8)
        taper(pet, 20 * u, 15 * u, (150, 168, 88))
        N = 62; g_in, g_out = np.array([158, 186, 84], float), np.array([52, 112, 58], float)
        for s in (1, -1):
            sr = np.random.default_rng(_seed('ban', seed, s)); tears = {int(i): (sr.uniform(0.35, 0.96), sr.uniform(0.003, 0.009)) for i in sr.choice(np.arange(5, N - 3), 9, replace=False)}
            tone = 1.0 if s == flip else 0.86
            for i in range(N):
                t0, t1 = i / N, (i + 1) / N; a_low = t0 + (tears[i][1] if i in tears else 0); a_up = t1 - (tears[i + 1][1] if i + 1 in tears else 0)
                jit = (1.04 if i % 2 else 0.96) * sr.uniform(0.94, 1.06) * tone; K = 8; ph = sr.uniform(-0.07, 0.07)
                for kb in range(K):
                    f0, f1 = kb / K, (kb + 1) / K
                    def edge_pt(tm, te, f, tear):       # along the lateral vein from the midrib point tm towards the margin point of te
                        if tear is not None and f > 1 - tear: te_ = te
                        else: te_ = tm
                        return M(tm) + (E(te_ if f > 0 else tm, s) - M(te_ if f > 0 else tm)) * f if f > 0 else M(tm)
                    lo_tear = tears[i][0] if i in tears else None; up_tear = tears[i + 1][0] if i + 1 in tears else None
                    p0 = edge_pt(t0, a_low, f0, lo_tear); p1 = edge_pt(t0, a_low, f1, lo_tear); p2 = edge_pt(t1, a_up, f1, up_tear); p3 = edge_pt(t1, a_up, f0, up_tear)
                    fm = min(1.0, max(0.0, (f0 + f1) / 2 + ph)); c = (g_in * (1 - fm ** 0.8) + g_out * fm ** 0.8) * jit * (1.04 - 0.10 * abs(t0 - 0.45))
                    poly([tuple(p0), tuple(p1), tuple(p2), tuple(p3)], tuple(int(max(0, min(255, v))) for v in c))
                if i % 2 == 0: d.line([tuple(M(t0)), tuple(E(t0, s, 0.97))], fill=(120, 160, 84), width=max(1, int(1.2 * u)))
        mid = [tuple(M(t)) for t in np.linspace(0, 0.985, 60)]; taper(mid, 17 * u, 2.5 * u, (196, 204, 128))
        d.line([(x + 3.5 * u * flip, y) for x, y in mid[2:-6]], fill=(120, 150, 70), width=max(1, int(1.6 * u)))
        name = 'Musa paradisiaca'
    elif kind == 1:      # ---------------- areca palm frond
        B = np.array([FX(0.36), 0.885 * h]); T = np.array([FX(0.66), 0.085 * h]); C = np.array([FX(0.40), 0.35 * h])
        def M(t): return (1 - t) ** 2 * B + 2 * t * (1 - t) * C + t * t * T
        def Tn(t):
            v = 2 * (1 - t) * (C - B) + 2 * t * (T - C); return v / np.linalg.norm(v)
        Lm = 0.40 * w; N = 26; greens = [(74, 122, 62), (96, 142, 70), (58, 104, 60), (118, 156, 80)]
        for s in (1, -1):
            sr = np.random.default_rng(_seed('areca', seed, s))
            for i in range(N):
                t = 0.20 + 0.80 * (i + (0.5 if s < 0 else 0)) / N
                if t > 0.995: continue
                tg = Tn(t); nr = np.array([-tg[1], tg[0]]) * s; ang = math.radians(64 - 34 * t + sr.uniform(-4, 4)); dirv = tg * math.cos(ang) + nr * math.sin(ang)
                L = Lm * (math.sin(math.pi * (0.10 + 0.86 * t) ** 0.8) ** 0.75) * sr.uniform(0.9, 1.06); base = M(t); tip = base + dirv * L + np.array([0, 0.10 * L])
                c = greens[int(sr.integers(0, len(greens)))]; crl = 0.10 * s * flip * (1 if dirv[0] * flip > 0 else -1)
                poly(_lens(tuple(base), tuple(tip), 0.115, n=18, curl=crl, belly=0.36), c)
                half = _lens(tuple(base), tuple(tip), 0.115, n=18, curl=crl, belly=0.36); nh = 19
                cen = [((half[j][0] + half[-j][0]) / 2, (half[j][1] + half[-j][1]) / 2) if 0 < j < nh - 1 else half[j] for j in range(nh)]
                d.polygon(half[:nh] + cen[::-1], fill=_mx(c, (190, 214, 120), 0.30)); d.line(cen, fill=_sh(c, 0.72), width=max(1, int(1.2 * u)))
        tl = M(1.0); poly(_lens(tuple(M(0.985)), (tl[0] + Tn(1)[0] * Lm * 0.34, tl[1] + Tn(1)[1] * Lm * 0.34), 0.13, belly=0.36), greens[1])
        rach = [tuple(M(t)) for t in np.linspace(-0.04, 1.0, 70)]; taper(rach, 13 * u, 3 * u, (150, 160, 84))
        name = 'Dypsis lutescens'
    else:                # ---------------- fan palm
        hub = np.array([FX(0.50), 0.600 * h]); R = 0.46 * w; N = 19; greens = [(92, 132, 78), (70, 112, 70), (116, 150, 88)]
        stem = _cr([(FX(0.475), 0.885 * h), (FX(0.487), 0.78 * h), tuple(hub)], 10); taper(stem, 15 * u, 9 * u, (140, 150, 90))
        order = sorted(range(N), key=lambda i: -abs(i - (N - 1) / 2))
        for i in order:
            a = math.radians(-104 + 208 * i / (N - 1)) + rng.uniform(-0.02, 0.02); L = R * (0.72 + 0.28 * math.cos(a * 0.82)) * rng.uniform(0.95, 1.04)
            tip = hub + np.array([math.sin(a), -math.cos(a)]) * L; c = greens[i % 3]; wf = 0.150 * R / L
            lens = _lens(tuple(hub), tuple(tip), wf, n=18, belly=0.50, curl=0.03 * (1 if a > 0 else -1)); poly(lens, c); nh = 19
            cen = [((lens[j][0] + lens[-j][0]) / 2, (lens[j][1] + lens[-j][1]) / 2) if 0 < j < nh - 1 else lens[j] for j in range(nh)]
            d.polygon(lens[:nh] + cen[::-1], fill=_mx(c, (196, 214, 130), 0.34)); d.line(cen, fill=_sh(c, 0.70), width=max(1, int(1.3 * u)))
        poly([(hub[0] + math.cos(a) * 16 * u, hub[1] + math.sin(a) * 12 * u) for a in np.linspace(0, TAU, 20)], (150, 160, 96))
        name = 'Livistona chinensis'
    P_ = np.asarray(pig.resize((W, H), Image.Resampling.LANCZOS), np.float32) / 255; Mk = np.asarray(msk.resize((W, H), Image.Resampling.LANCZOS), np.float32) / 255
    out = _watercolour(P_, Mk, _paper(H, W, rng), rng)
    return np.clip(_caption(out, name, rng), 0, 1)

_PAINT = dict(ivory=(232, 220, 196), clay=(190, 96, 62), maroon=(122, 46, 58), teal=(31, 82, 87), teal2=(52, 116, 114), ochre=(205, 156, 64), indigo=(43, 63, 99),
              blush=(222, 184, 166), sage=(143, 156, 124), ink=(36, 32, 38))
def _art_abstract(W, H, seed):
    """warm modernist geometric colour fields (sun discs, triangles, strata) in hand-brushed gouache on canvas"""
    from PIL import Image, ImageDraw
    rng = np.random.default_rng(_seed('abstract', seed)); ss = 2; w, h = W * ss, H * ss; layout = seed % 3 if H >= W * 0.95 else 2
    rot = [dict(), dict(teal='indigo', indigo='teal', clay='maroon', maroon='clay'), dict(teal='maroon', maroon='teal', ochre='blush', blush='ochre')][(seed // 3) % 3]
    def C(n): return _PAINT[rot.get(n, n)]
    ground = C('ivory'); im = Image.new('RGB', (w, h), ground); dirm = Image.new('L', (w, h), 0); d = ImageDraw.Draw(im); dd = ImageDraw.Draw(dirm)
    mg = 0.045 * min(w, h); bx0, by0, bx1, by1 = mg, mg, w - mg, h - mg; bw_, bh_ = bx1 - bx0, by1 - by0; gp = 0.011 * min(w, h)
    def X(x, y): return (bx0 + x * bw_, by0 + y * bh_)
    def jit(c): f = rng.uniform(0.95, 1.05); return tuple(int(max(0, min(255, v * f + rng.uniform(-4, 4)))) for v in c)
    def poly(pts, c, px=False):
        q = pts if px else [X(*p) for p in pts]; d.polygon(q, fill=jit(C(c) if isinstance(c, str) else c)); dd.polygon(q, fill=int(rng.integers(0, 2)) * 255)
    def rect(x0, y0, x1, y1, c, inset=True):
        (ax, ay), (bx, by) = X(x0, y0), X(x1, y1); g = gp / 2 if inset else 0; poly([(ax + g, ay + g), (bx - g, ay + g), (bx - g, by - g), (ax + g, by - g)], c, px=True)
    def disc(cx, cy, r, c, a0=0.0, a1=360.0, sq=1.0):          # r in units of the block width
        (px, py) = X(cx, cy); rr = r * bw_; n = 90; pts = [(px + math.cos(math.radians(a0 + (a1 - a0) * i / n)) * rr, py + math.sin(math.radians(a0 + (a1 - a0) * i / n)) * rr * sq) for i in range(n + 1)]
        poly(pts if a1 - a0 >= 360 else pts + [(px, py)], c, px=True)
    def ring(cx, cy, r, c, wd=0.006):
        (px, py) = X(cx, cy); rr = r * bw_; d.ellipse([px - rr, py - rr, px + rr, py + rr], outline=jit(C(c)), width=max(2, int(wd * bw_)))
    asp = bh_ / bw_
    if layout == 0:      # "Surya": sun panel over a frieze of triangles and three small panels
        top = 0.585; rect(0, 0, 1, top, 'teal'); cy = top / 2; R = min(0.36, top * asp * 0.40) ; ry = R / asp
        for (dx, dy) in ((0, 0), (1, 0), (0, 1), (1, 1)):
            x0, y0 = dx, dy * top; sx, sy = (1 if dx == 0 else -1), (1 if dy == 0 else -1)
            poly([(x0 + sx * 0.012, y0 + sy * 0.012 / asp), (x0 + sx * 0.20, y0 + sy * 0.012 / asp), (x0 + sx * 0.012, y0 + sy * 0.20 / asp)], 'teal2')
        disc(0.5, cy, R, 'clay'); disc(0.5, cy, R * 0.74, 'ochre'); disc(0.5, cy, R * 0.60, 'maroon'); disc(0.5, cy, R * 0.26, 'ink'); ring(0.5, cy, R * 0.87, 'ivory', 0.005)
        f0, f1 = top + 0.012, top + 0.105; n = 7
        for i in range(n):
            xa, xb = i / n, (i + 1) / n; poly([(xa + 0.006, f1), ((xa + xb) / 2, f0), (xb - 0.006, f1)], ('clay', 'ochre', 'maroon')[i % 3])
            if i < n - 1: poly([((xa + xb) / 2 + 0.012, f0), (xb + (xb - xa) / 2 - 0.012, f0), (xb, f1 - 0.012 / asp * 0.6)], 'indigo')
        p0 = f1 + 0.014
        rect(0, p0, 0.325, 1, 'maroon'); disc(0.1625, 1 - 0.006, 0.118, 'blush', 180, 360); disc(0.1625, 1 - 0.006, 0.062, 'clay', 180, 360)
        rect(0.3375, p0, 0.6625, 1, 'ochre')
        for i in range(4): yb = p0 + (1 - p0) * (0.16 + 0.19 * i); poly([(0.365, yb), (0.635, yb), (0.635, yb + (1 - p0) * 0.085), (0.365, yb + (1 - p0) * 0.085)], 'indigo' if i % 2 == 0 else 'teal')
        rect(0.675, p0, 1, 1, 'indigo'); poly([(0.715, 1 - 0.022), (0.8375, p0 + (1 - p0) * 0.40), (0.96, 1 - 0.022)], 'clay'); disc(0.8375, p0 + (1 - p0) * 0.21, 0.034, 'ivory')
    elif layout == 1:    # "Prakriti": strata, a divided disc on two fields, a row of split squares
        cols = ('maroon', 'clay', 'ochre', 'blush'); t1 = 0.150
        for i, c in enumerate(cols): rect(0, t1 * i / 4, 1, t1 * (i + 1) / 4 + 0.001, c, inset=False)
        m0, m1 = t1 + 0.016, 0.745; rect(0, m0, 0.5, m1, 'clay'); rect(0.5, m0, 1, m1, 'teal'); cy = (m0 + m1) / 2; R = min(0.335, (m1 - m0) * asp * 0.42)
        disc(0.5 - 0.006, cy, R, 'indigo', 90, 270); disc(0.5 + 0.006, cy, R, 'ochre', -90, 90)
        disc(0.5 - 0.006, cy, R * 0.52, 'blush', 90, 270); disc(0.5 + 0.006, cy, R * 0.52, 'maroon', -90, 90)
        dz = R * 0.22; poly([(0.5, cy - dz / asp), (0.5 + dz, cy), (0.5, cy + dz / asp), (0.5 - dz, cy)], 'ivory')
        for sx in (0.115, 0.885): disc(sx, m0 + 0.055, 0.030, 'ivory'); disc(sx, m1 - 0.055, 0.030, 'ink')
        b0 = m1 + 0.016; pairs = (('teal', 'ochre'), ('maroon', 'blush'), ('indigo', 'clay'), ('sage', 'ink'))
        for i, (ca, cb) in enumerate(pairs):
            xa, xb = i / 4 + 0.004, (i + 1) / 4 - 0.004
            if i % 2 == 0: poly([(xa, b0), (xb, b0), (xa, 1)], ca); poly([(xb, b0 + 0.012), (xb, 1), (xa + 0.012 * asp, 1)], cb)
            else: poly([(xa, b0), (xb, b0), (xb, 1)], ca); poly([(xa, b0 + 0.012), (xb - 0.012 * asp, 1), (xa, 1)], cb)
    else:                # "Dhara": a sun over overlapping hills with contour lines
        rect(0, 0, 1, 1, 'blush', inset=False); hz = 0.50 if asp > 1 else 0.44
        for i in range(5): yb = 0.03 + i * 0.062; poly([(0, yb), (1, yb + 0.004), (1, yb + 0.026), (0, yb + 0.022)], 'ivory')
        sx, sy = 0.66, hz - (0.18 if asp > 1 else 0.14); R = 0.155 if asp > 1 else 0.155 * asp
        disc(sx, sy, R, 'ochre', sq=1.0); disc(sx, sy, R * 0.66, 'clay'); disc(sx, sy, R * 0.30, 'maroon')
        hills = [(0.18, 1.10, 0.62, 'teal'), (0.86, 1.16, 0.60, 'maroon'), (0.50, 1.30, 0.66, 'clay'), (0.06, 1.38, 0.52, 'indigo'), (0.98, 1.44, 0.56, 'teal2'), (0.56, 1.62, 0.70, 'ochre')]
        for (hx, hy, hr, c) in hills:
            hy_ = hz + (hy - 1.0) * (1 - hz) * 1.25 + hr / asp; (px, py) = X(hx, hy_); rr = hr * bw_
            pts = [(px + math.cos(a) * rr, py + math.sin(a) * rr) for a in np.linspace(math.pi, TAU, 80)]; poly(pts + [(px + rr, by1 + 5), (px - rr, by1 + 5)], c, px=True)
            if c in ('teal', 'clay', 'indigo'):
                for k in (0.86, 0.72, 0.58): d.arc([px - rr * k, py - rr * k, px + rr * k, py + rr * k], 180, 360, fill=jit(C('ivory')), width=max(2, int(0.0042 * bw_)))
        d.rectangle([0, by1, w, h], fill=ground); d.rectangle([0, 0, bx0, h], fill=ground); d.rectangle([bx1, 0, w, h], fill=ground); d.rectangle([0, 0, w, by0], fill=ground)
    a = np.asarray(im.resize((W, H), Image.Resampling.LANCZOS), np.float32) / 255; dm = np.asarray(dirm.resize((W, H), Image.Resampling.BILINEAR), np.float32)[..., None] / 255
    amp = min(W, H) / 1000.0        # hand-painted edges: slow wobble + a dry ragged edge
    a = _warp(np.concatenate([a, dm], 2), amp * (2.6 * _vnoise(H, W, 9, rng, 2) + 1.3 * _vnoise(H, W, 110, rng, 2)), amp * (2.6 * _vnoise(H, W, 9, rng, 2) + 1.3 * _vnoise(H, W, 110, rng, 2)))
    a, dm = a[..., :3], a[..., 3:]
    brush = _streaks(H, W, 300, 22, rng, True)[..., None] * (1 - dm) + _streaks(H, W, 300, 22, rng, False)[..., None] * dm
    a = a * (1 + 0.05 * brush + 0.045 * _vnoise(H, W, 6, rng, 3)[..., None])
    tooth = _sstep(0.45, 0.95, _vnoise(H, W, 520, rng, 1))[..., None] * 0.16 * (0.4 + 0.6 * np.abs(brush))        # canvas tooth showing through thin paint
    a = a * (1 - tooth) + (np.array(ground, np.float32) / 255 * 0.93) * tooth
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); a *= (1 + 0.018 * (np.sin(xx * TAU / 2.9) + np.sin(yy * TAU / 2.9)))[..., None]
    return np.clip(a * (1 + 0.012 * rng.standard_normal((H, W, 1)).astype(np.float32)), 0, 1)

_TEXTILE_WAYS = [  # ground, ink 1 (outline block), ink 2 (fill block), kantha thread
    ((236, 226, 204), (40, 56, 96), (168, 66, 56), (196, 150, 70)), ((38, 56, 96), (236, 226, 204), (208, 156, 66), (236, 226, 204)),
    ((208, 164, 74), (112, 38, 52), (30, 80, 86), (240, 230, 208)), ((226, 196, 178), (30, 80, 86), (176, 84, 56), (246, 238, 222))]
def _art_textile(W, H, seed):
    """hand block-printed cotton panel (buta sprigs in a half-drop repeat inside printed borders) quilted with rows of kantha running stitch"""
    from PIL import Image, ImageDraw, ImageFilter, ImageChops
    rng = np.random.default_rng(_seed('textile', seed)); ss = 2; w, h = W * ss, H * ss; u = min(w, h) / 1000.0
    ground, ink1, ink2, thread = _TEXTILE_WAYS[seed % 4]; design = (seed // 4) % 2
    L1 = Image.new('L', (w, h), 0); L2 = Image.new('L', (w, h), 0)
    def block(B, draw):
        """carve one wooden block (two colour layers) of B x B pixels"""
        a = Image.new('L', (B, B), 0); b = Image.new('L', (B, B), 0); draw(ImageDraw.Draw(a), ImageDraw.Draw(b), B); return a, b
    def stamp(blk, cx, cy, ang=0.0):
        """print a block centred at (cx, cy) with the small misregistration and uneven pressure of hand printing"""
        for lay, dst, mis in ((blk[0], L1, 1.0), (blk[1], L2, 2.2)):
            t = lay.rotate(ang + rng.uniform(-1.2, 1.2), resample=Image.Resampling.BICUBIC, expand=False).point(lambda v, f=rng.uniform(0.82, 1.0): int(v * f))
            x = int(cx - t.size[0] / 2 + rng.normal(0, mis * u)); y = int(cy - t.size[1] / 2 + rng.normal(0, mis * u))
            reg = dst.crop((x, y, x + t.size[0], y + t.size[1])); dst.paste(ImageChops.lighter(reg, t), (x, y))
    def buta(a, b, B):
        st = _cr([(0.50 * B, 0.95 * B), (0.52 * B, 0.74 * B), (0.48 * B, 0.56 * B), (0.50 * B, 0.40 * B)], 8); a.line(st, fill=255, width=max(2, int(0.026 * B)), joint='curve')
        for (yy, ang, L) in ((0.84, 58, 0.22), (0.84, -58, 0.22), (0.66, 62, 0.19), (0.66, -62, 0.19)):
            r = math.radians(ang); bx = (0.515 if yy > 0.7 else 0.49) * B; tip = (bx + math.sin(r) * L * B, yy * B - math.cos(r) * L * B)
            a.polygon(_lens((bx, yy * B), tip, 0.44, curl=0.12 * (1 if ang < 0 else -1)), fill=255); a.line([(bx, yy * B), ((bx + tip[0]) / 2, (yy * B + tip[1]) / 2)], fill=0, width=max(1, int(0.010 * B)))
        for sg in (-1, 1):
            br = _cr([(0.49 * B, 0.58 * B), ((0.5 + sg * 0.15) * B, 0.52 * B), ((0.5 + sg * 0.24) * B, 0.40 * B)], 6); a.line(br, fill=255, width=max(2, int(0.017 * B)), joint='curve')
            tip = ((0.5 + sg * 0.27) * B, 0.29 * B); b.polygon(_lens(br[-1], tip, 0.56, belly=0.4), fill=255); a.polygon(_lens(br[-1], ((0.5 + sg * 0.255) * B, 0.355 * B), 0.9, belly=0.4), fill=255)
        fc = (0.50 * B, 0.27 * B); R = 0.165 * B
        for i in range(7):
            an = TAU * i / 7 - math.pi / 2; tip = (fc[0] + math.cos(an) * R, fc[1] + math.sin(an) * R); b.polygon(_lens(fc, tip, 0.62, belly=0.6), fill=255)
            a.line(_lens(fc, tip, 0.62, belly=0.6) + [fc], fill=255, width=max(1, int(0.009 * B)))
        a.ellipse([fc[0] - 0.042 * B, fc[1] - 0.042 * B, fc[0] + 0.042 * B, fc[1] + 0.042 * B], fill=255)
        for i in range(7):
            an = TAU * (i + 0.5) / 7 - math.pi / 2; x, y = fc[0] + math.cos(an) * R * 1.12, fc[1] + math.sin(an) * R * 1.12; a.ellipse([x - 0.013 * B, y - 0.013 * B, x + 0.013 * B, y + 0.013 * B], fill=255)
    def paisley(a, b, B):
        body = []
        for i in range(60):
            t = i / 59; an = -math.pi / 2 + t * 4.6; r = 0.30 * B * (1 - t) ** 0.9 + 0.012 * B; body.append((0.47 * B + math.cos(an) * r * 0.92 + 0.10 * B * t, 0.60 * B + math.sin(an) * r * 1.25 - 0.36 * B * t ** 1.5))
        outer = [(0.47 * B + math.cos(-math.pi / 2 + (i / 59) * 4.6) * (0.30 * B * (1 - i / 59) ** 0.9 + 0.012 * B) * 0.92 + 0.10 * B * (i / 59), 0.60 * B + math.sin(-math.pi / 2 + (i / 59) * 4.6) * (0.30 * B * (1 - i / 59) ** 0.9 + 0.012 * B) * 1.25 - 0.36 * B * (i / 59) ** 1.5) for i in range(60)]
        pts = [(0.47 * B + math.cos(an) * 0.30 * B * 0.92, 0.60 * B + math.sin(an) * 0.30 * B * 1.25) for an in np.linspace(math.pi * 0.05, math.pi * 1.12, 30)]
        tipc = _cr([pts[-1], (0.20 * B, 0.36 * B), (0.33 * B, 0.17 * B), (0.52 * B, 0.13 * B), (0.56 * B, 0.20 * B)], 8); back = _cr([(0.56 * B, 0.20 * B), (0.46 * B, 0.24 * B), (0.52 * B, 0.36 * B), (0.70 * B, 0.46 * B), pts[0]], 8)
        shape = pts + tipc[1:] + back[1:]; b.polygon(shape, fill=255); a.line(shape + [shape[0]], fill=255, width=max(2, int(0.022 * B)), joint='curve')
        cxs, cys = 0.47 * B, 0.60 * B
        for i in range(6):
            an = TAU * i / 6; a.polygon(_lens((cxs, cys), (cxs + math.cos(an) * 0.13 * B, cys + math.sin(an) * 0.13 * B), 0.6, belly=0.6), fill=255)
        b.ellipse([cxs - 0.035 * B, cys - 0.035 * B, cxs + 0.035 * B, cys + 0.035 * B], fill=0); a.ellipse([cxs - 0.035 * B, cys - 0.035 * B, cxs + 0.035 * B, cys + 0.035 * B], fill=0)
        for i, (x, y) in enumerate(shape[::5]):
            cx_, cy_ = sum(p[0] for p in shape) / len(shape), sum(p[1] for p in shape) / len(shape); q = math.hypot(x - cx_, y - cy_) or 1
            a.ellipse([x + (x - cx_) / q * 0.035 * B - 0.011 * B, y + (y - cy_) / q * 0.035 * B - 0.011 * B, x + (x - cx_) / q * 0.035 * B + 0.011 * B, y + (y - cy_) / q * 0.035 * B + 0.011 * B], fill=255)
        st = _cr([(0.44 * B, 0.985 * B), (0.47 * B, 0.94 * B)], 4); a.line(st, fill=255, width=max(2, int(0.02 * B)))
    def filler(a, b, B):
        for i in range(4):
            an = TAU * i / 4 + math.pi / 4; b.polygon(_lens((0.5 * B, 0.5 * B), (0.5 * B + math.cos(an) * 0.30 * B, 0.5 * B + math.sin(an) * 0.30 * B), 0.6, belly=0.6), fill=255)
        a.ellipse([0.43 * B, 0.43 * B, 0.57 * B, 0.57 * B], fill=255)
    def rosette(a, b, B):
        for i in range(8):
            an = TAU * i / 8; tip = (0.5 * B + math.cos(an) * 0.40 * B, 0.5 * B + math.sin(an) * 0.40 * B); b.polygon(_lens((0.5 * B, 0.5 * B), tip, 0.52, belly=0.62), fill=255)
            a.line(_lens((0.5 * B, 0.5 * B), tip, 0.52, belly=0.62), fill=255, width=max(1, int(0.022 * B)))
        a.ellipse([0.41 * B, 0.41 * B, 0.59 * B, 0.59 * B], fill=255); b.ellipse([0.455 * B, 0.455 * B, 0.545 * B, 0.545 * B], fill=0); a.ellipse([0.455 * B, 0.455 * B, 0.545 * B, 0.545 * B], fill=0)
    def leafpair(a, b, B):
        for sg in (-1, 1): a.polygon(_lens((0.5 * B, 0.5 * B), (0.5 * B, 0.5 * B + sg * 0.42 * B), 0.50, belly=0.5), fill=255); a.line([(0.5 * B, 0.5 * B + sg * 0.08 * B), (0.5 * B, 0.5 * B + sg * 0.34 * B)], fill=0, width=max(1, int(0.03 * B)))
        b.ellipse([0.44 * B, 0.44 * B, 0.56 * B, 0.56 * B], fill=255)
    bw = 0.105 * min(w, h); m0 = 0.022 * min(w, h); fx0, fy0, fx1, fy1 = m0 + bw, m0 + bw, w - m0 - bw, h - m0 - bw
    d1, d2 = ImageDraw.Draw(L1), ImageDraw.Draw(L2)
    # ---- field: sprigs in a half-drop repeat with little fillers between them
    ncol = 5 if design == 0 else 4; cw = (fx1 - fx0) / ncol; chh = cw * (1.12 if design == 0 else 1.22); nrow = int(math.ceil((fy1 - fy0) / chh)) + 1
    main = block(int(cw * 0.94), buta if design == 0 else paisley); fil = block(int(cw * 0.26), filler)
    fieldm = Image.new('L', (w, h), 0); ImageDraw.Draw(fieldm).rectangle([fx0 + 4 * u, fy0 + 4 * u, fx1 - 4 * u, fy1 - 4 * u], fill=255)
    oy = (fy1 - fy0 - (nrow - 1) * chh) / 2
    for c in range(ncol):
        for r in range(-1, nrow + 1):
            cxp = fx0 + (c + 0.5) * cw; cyp = fy0 + oy + (r + (0.5 if c % 2 else 0.0)) * chh + chh * 0.25
            stamp(main, cxp, cyp, ang=(8 if (c + r) % 2 else -8) if design == 1 else 0); stamp(fil, cxp + cw / 2, cyp + chh * 0.02)
    L1 = ImageChops.multiply(L1, fieldm); L2 = ImageChops.multiply(L2, fieldm); d1, d2 = ImageDraw.Draw(L1), ImageDraw.Draw(L2)
    # ---- borders: ruled lines, a row of dots, a band of rosettes and leaf pairs, corner blocks
    rb = block(int(bw * 0.62), rosette); lb = block(int(bw * 0.62), leafpair); cb = block(int(bw * 0.86), rosette)
    def ruled(inset, wd, dst=None):
        dd = dst or d1; r = [m0 + inset, m0 + inset, w - m0 - inset, h - m0 - inset]
        for (p, q) in (((r[0], r[1]), (r[2], r[1])), ((r[2], r[1]), (r[2], r[3])), ((r[2], r[3]), (r[0], r[3])), ((r[0], r[3]), (r[0], r[1]))):
            n = 24; pts = [(p[0] + (q[0] - p[0]) * i / n + rng.normal(0, 0.5 * u), p[1] + (q[1] - p[1]) * i / n + rng.normal(0, 0.5 * u)) for i in range(n + 1)]; dd.line(pts, fill=int(rng.uniform(215, 255)), width=max(2, int(wd * u)))
    def dots(inset, r, pitch, dst=None):
        dd = dst or d1; x0_, y0_, x1_, y1_ = m0 + inset, m0 + inset, w - m0 - inset, h - m0 - inset
        for (p, q) in (((x0_, y0_), (x1_, y0_)), ((x1_, y0_), (x1_, y1_)), ((x1_, y1_), (x0_, y1_)), ((x0_, y1_), (x0_, y0_))):
            L = math.hypot(q[0] - p[0], q[1] - p[1]); n = max(2, int(L / (pitch * u)))
            for i in range(n):
                x, y = p[0] + (q[0] - p[0]) * i / n + rng.normal(0, 0.5 * u), p[1] + (q[1] - p[1]) * i / n + rng.normal(0, 0.5 * u); dd.ellipse([x - r * u, y - r * u, x + r * u, y + r * u], fill=int(rng.uniform(200, 255)))
    ruled(0, 4.5); ruled(bw * 0.085, 2.0); dots(bw * 0.165, 2.6, 11, d2); ruled(bw * 0.24, 2.0); ruled(bw * 0.80, 2.0); dots(bw * 0.875, 2.6, 11, d2); ruled(bw * 0.955, 4.5)
    mid = m0 + bw * 0.52
    for (p, q, ang) in (((m0 + bw, mid), (w - m0 - bw, mid), 0), ((m0 + bw, h - mid), (w - m0 - bw, h - mid), 0), ((mid, m0 + bw), (mid, h - m0 - bw), 90), ((w - mid, m0 + bw), (w - mid, h - m0 - bw), 90)):
        L = math.hypot(q[0] - p[0], q[1] - p[1]); n = max(3, int(round(L / (bw * 0.60)))); n += (n + 1) % 2
        for i in range(n): stamp(rb if i % 2 == 0 else lb, p[0] + (q[0] - p[0]) * (i + 0.5) / n, p[1] + (q[1] - p[1]) * (i + 0.5) / n, ang=ang + (90 if i % 2 else 0))
    for (x, y) in ((mid, mid), (w - mid, mid), (mid, h - mid), (w - mid, h - mid)): stamp(cb, x, y, ang=22.5)
    # ---- compose: cloth, inks, kantha stitches
    def lay(L_): return np.asarray(L_.filter(ImageFilter.GaussianBlur(0.9 * ss)).resize((W, H), Image.Resampling.LANCZOS), np.float32) / 255
    a1, a2 = lay(L1), lay(L2); g = np.array(ground, np.float32) / 255
    cloth = np.ones((H, W, 3), np.float32) * g * (1 + 0.035 * _vnoise(H, W, 5, rng, 3) + 0.030 * _streaks(H, W, H // 3, 30, rng, True) + 0.030 * _streaks(H, W, W // 3, 30, rng, False))[..., None]
    def ink(base, a, c, k):
        dens = np.clip(a * (0.80 + 0.24 * _vnoise(H, W, 46, rng, 2) + 0.10 * rng.standard_normal((H, W)).astype(np.float32)) * k, 0, 1)[..., None]
        return base * (1 - dens) + (np.array(c, np.float32) / 255) * dens * (0.90 + 0.10 * base / g)
    out = ink(cloth, a2, ink2, 0.92); out = ink(out, a1, ink1, 0.95)
    st = Image.new('L', (w, h), 0); ds = ImageDraw.Draw(st); pitch = 9.5 * u; y = m0 + 6 * u; row = 0
    while y < h - m0 - 4 * u:
        x = m0 + 4 * u + rng.uniform(0, 12 * u); ph = rng.uniform(0, TAU)
        while x < w - m0 - 10 * u:
            L = rng.uniform(6.0, 8.5) * u; yy_ = y + 1.6 * u * math.sin(x / (90 * u) + ph); ds.line([(x, yy_ + rng.normal(0, 0.5 * u)), (x + L, yy_ + rng.normal(0, 0.5 * u))], fill=int(rng.uniform(170, 255)), width=max(2, int(1.9 * u))); x += L + rng.uniform(4.5, 6.5) * u
        y += pitch; row += 1
    sa = np.asarray(st.resize((W, H), Image.Resampling.LANCZOS), np.float32)[..., None] / 255
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); out *= (1 + 0.022 * np.cos((yy * ss - m0 - 6 * u) / pitch * TAU))[..., None]        # quilted pucker between the stitch rows
    sh = np.roll(sa, 1, axis=0) * 0.22; out = out * (1 - sh); out = out * (1 - 0.85 * sa) + (np.array(thread, np.float32) / 255) * 0.85 * sa
    out *= (1 + 0.016 * rng.standard_normal((H, W, 1)).astype(np.float32)); return np.clip(out, 0, 1)

_ART_STYLES = {'miniature': _art_miniature, 'botanical': _art_botanical, 'abstract': _art_abstract, 'textile': _art_textile}
def _art_image(style, aspect, seed):
    """path of the painted picture for (style, seed, aspect = width / height); generated on first use, cached on disk"""
    aspect = round(max(0.3, min(3.3, aspect)), 2); path = os.path.join(GEN, f'art_{style}_s{int(seed)}_a{int(round(aspect * 100)):03d}_v{_GEN_VERSION}.png')
    if _regen(path):
        W, H = (int(round(_ART_PX * aspect)), _ART_PX) if aspect <= 1 else (_ART_PX, int(round(_ART_PX / aspect)))
        _save_png(_ART_STYLES[style](W, H, int(seed)), path)
    return path

# ================================================================================================ mesh builder
_OVATE = ((0.0, 0.0), (0.10, 0.52), (0.30, 0.96), (0.52, 0.94), (0.78, 0.56), (1.0, 0.0))
_ROUND = ((0.0, 0.0), (0.08, 0.50), (0.26, 0.90), (0.50, 1.0), (0.74, 0.90), (0.92, 0.52), (1.0, 0.0))
_LANCE = ((0.0, 0.0), (0.18, 0.70), (0.42, 1.0), (0.72, 0.62), (1.0, 0.0))
class _B:
    """collects lathes, tubes, sweeps, leaf cards and loose faces of several materials into one bmesh with a UV layer"""
    def __init__(s): s.bm = bmesh.new(); s.uv = s.bm.loops.layers.uv.new('UVMap'); s.mats = []
    def mi(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def v(s, co, M=None): return s.bm.verts.new(M @ Vector(co) if M is not None else co)
    def face(s, vs, m, uvs=None, smooth_=True):
        try: f = s.bm.faces.new(vs)
        except ValueError: return None
        f.material_index = s.mi(m); f.smooth = smooth_
        if uvs:
            for l, uv in zip(f.loops, uvs): l[s.uv].uv = uv
        return f
    def lathe(s, prof, m, seg=32, M=None, ring=None, vspan=None, phase=0.0):
        """revolve prof [(r, z), ...] about Z (points with r ~ 0 become poles; list the outside bottom-up, then the inside top-down).
        m = material, or one material per profile segment. ring = optional unit cross-section [(x, y), ...] instead of a circle.
        UV: u = turn fraction, v = height fraction of the part (or of vspan=(z0, z1))."""
        if ring is None: ring = [(math.cos(TAU * j / seg + phase), math.sin(TAU * j / seg + phase)) for j in range(seg)]
        n = len(ring); zs = [p[1] for p in prof]; z0, z1 = vspan or (min(zs), max(zs)); dz = (z1 - z0) or 1.0
        rows = [[s.v((0, 0, z), M)] if r < 1e-7 else [s.v((r * x, r * y, z), M) for x, y in ring] for r, z in prof]
        for i in range(len(rows) - 1):
            a, b = rows[i], rows[i + 1]; va, vb = (prof[i][1] - z0) / dz, (prof[i + 1][1] - z0) / dz; mm = m[i] if isinstance(m, (list, tuple)) else m
            if len(a) == 1 and len(b) == 1: continue
            for j in range(n):
                j2 = (j + 1) % n; u0, u1 = j / n, (j + 1) / n
                if len(a) == 1: s.face((a[0], b[j2], b[j]), mm, ((0.5 * (u0 + u1), va), (u1, vb), (u0, vb)))
                elif len(b) == 1: s.face((a[j], a[j2], b[0]), mm, ((u0, va), (u1, va), (0.5 * (u0 + u1), vb)))
                else: s.face((a[j], a[j2], b[j2], b[j]), mm, ((u0, va), (u1, va), (u1, vb), (u0, vb)))
        return rows
    def tube(s, pts, radius, m, seg=8, caps=True, M=None):
        """circle swept along a polyline (parallel-transport frames); radius = float or one per point. UV: u around, v along 0..1"""
        Q = [Vector(p) for p in pts]; n = len(Q); rad = list(radius) if hasattr(radius, '__len__') else [radius] * n
        t0 = (Q[1] - Q[0]).normalized(); ref = Vector((0, 0, 1)) if abs(t0.z) < 0.9 else Vector((1, 0, 0)); nrm = t0.cross(ref).normalized(); prev = t0; rings = []
        for i in range(n):
            t = (Q[min(i + 1, n - 1)] - Q[max(i - 1, 0)]).normalized()
            if i > 0:
                nrm = prev.rotation_difference(t) @ nrm; nrm = (nrm - t * nrm.dot(t)).normalized()
            prev = t; bn = t.cross(nrm)
            rings.append([s.v(Q[i] + (nrm * math.cos(TAU * j / seg) + bn * math.sin(TAU * j / seg)) * rad[i], M) for j in range(seg)])
        for i in range(n - 1):
            for j in range(seg):
                j2 = (j + 1) % seg; s.face((rings[i][j], rings[i][j2], rings[i + 1][j2], rings[i + 1][j]), m, ((j / seg, i / (n - 1)), ((j + 1) / seg, i / (n - 1)), ((j + 1) / seg, (i + 1) / (n - 1)), (j / seg, (i + 1) / (n - 1))))
        if caps and seg > 2: s.face(rings[0][::-1], m, [(0.5, 0.0)] * seg); s.face(rings[-1], m, [(0.5, 1.0)] * seg)
    def sweep(s, loop, prof, m, M=None):
        """closed profile [(o, y), ...] (o = offset outwards from the loop, y = depth: negative = towards the room) swept along a closed loop [(x, z), ...]
        lying in the wall plane, counter-clockwise seen from the front; mitred at every loop vertex. UV: u = metres along the loop, v = metres around the profile."""
        n, k = len(loop), len(prof); rings = []; ul = [0.0]; vl = [0.0]; new = []
        for i in range(n):
            p0, p1, p2 = Vector(loop[i - 1]), Vector(loop[i]), Vector(loop[(i + 1) % n]); d1 = (p1 - p0).normalized(); d2 = (p2 - p1).normalized()
            n1, n2 = Vector((d1.y, -d1.x)), Vector((d2.y, -d2.x)); mt = (n1 + n2) / max(0.25, 1 + n1.dot(n2))
            rings.append([s.v((p1.x + mt.x * o, y, p1.y + mt.y * o), M) for o, y in prof]); ul.append(ul[-1] + (p2 - p1).length)
        for j in range(k): vl.append(vl[-1] + math.hypot(prof[(j + 1) % k][0] - prof[j][0], prof[(j + 1) % k][1] - prof[j][1]))
        for i in range(n):
            a, b = rings[i], rings[(i + 1) % n]
            for j in range(k):
                j2 = (j + 1) % k; f = s.face((a[j], b[j], b[j2], a[j2]), m, ((ul[i], vl[j]), (ul[i + 1], vl[j]), (ul[i + 1], vl[j + 1]), (ul[i], vl[j + 1])))
                if f: new.append(f)
        bmesh.ops.recalc_face_normals(s.bm, faces=new)
    def leaf(s, base, axis, normal, length, width, m, shape=_OVATE, fold=0.25, bend=0.15, M=None):
        """leaf card: outline stations along its axis, folded in a V along the midrib and arched backwards. UV: u across (0.5 = midrib), v base -> tip"""
        base = Vector(base); axis = Vector(axis).normalized(); normal = Vector(normal); normal = (normal - axis * normal.dot(axis)).normalized(); side = axis.cross(normal); prev = None
        for t, wf in shape:
            c = base + axis * (t * length) - normal * (bend * t * t * length); hw = wf * width * 0.5
            if hw < 1e-9: cur = (s.v(c, M),)
            else: up = normal * (fold * hw); cur = (s.v(c - side * hw + up, M), s.v(c, M), s.v(c + side * hw + up, M))
            if prev:
                (pt, pv), cv = prev, cur
                if len(pv) == 1 and len(cv) == 3: s.face((pv[0], cv[1], cv[0]), m, ((0.5, pt), (0.5, t), (0, t))); s.face((pv[0], cv[2], cv[1]), m, ((0.5, pt), (1, t), (0.5, t)))
                elif len(pv) == 3 and len(cv) == 1: s.face((pv[0], pv[1], cv[0]), m, ((0, pt), (0.5, pt), (0.5, t))); s.face((pv[1], pv[2], cv[0]), m, ((0.5, pt), (1, pt), (0.5, t)))
                elif len(pv) == 3: s.face((pv[0], pv[1], cv[1], cv[0]), m, ((0, pt), (0.5, pt), (0.5, t), (0, t))); s.face((pv[1], pv[2], cv[2], cv[1]), m, ((0.5, pt), (1, pt), (1, t), (0.5, t)))
            prev = (t, cur)
    def obj(s, name, angle=40):
        o = obj_from_bm(name, s.bm)
        for m in s.mats: o.data.materials.append(m)
        if angle is not None:
            try: o.data.set_sharp_from_angle(angle=math.radians(angle))
            except Exception: pass
        return o
def _join(name, objs):
    """merge mesh objects built in the same space into one object (materials, UVs and smooth / sharp flags are kept)"""
    objs = [o for o in objs if o is not None and o.type == 'MESH']; bm = bmesh.new(); mats = []
    for o in objs:
        nv, nf = len(bm.verts), len(bm.faces); bm.from_mesh(o.data); M = o.matrix_basis.copy(); remap = []
        for m in o.data.materials:
            if m not in mats: mats.append(m)
            remap.append(mats.index(m))
        for i, v in enumerate(bm.verts):
            if i >= nv: v.co = M @ v.co
        for i, f in enumerate(bm.faces):
            if i >= nf: f.material_index = remap[f.material_index] if f.material_index < len(remap) else 0
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    for o in objs:
        old = o.data; bpy.data.objects.remove(o)
        if old.users == 0: bpy.data.meshes.remove(old)
    out = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(out); return out
def _offset_loop(loop, d):
    """offset a closed counter-clockwise 2D loop outwards by d (mitred)"""
    out = []; n = len(loop)
    for i in range(n):
        p0, p1, p2 = Vector(loop[i - 1]), Vector(loop[i]), Vector(loop[(i + 1) % n]); d1 = (p1 - p0).normalized(); d2 = (p2 - p1).normalized()
        n1, n2 = Vector((d1.y, -d1.x)), Vector((d2.y, -d2.x)); mt = (n1 + n2) / max(0.25, 1 + n1.dot(n2)); out.append((p1.x + mt.x * d, p1.y + mt.y * d))
    return out
def _rsquare(k=5, rho=0.12):
    """unit rounded square (half-width 1, corner radius rho) as a lathe cross-section"""
    pts = []
    for q in range(4):
        cx, cy = [(1 - rho, 1 - rho), (-(1 - rho), 1 - rho), (-(1 - rho), -(1 - rho)), (1 - rho, -(1 - rho))][q]
        for i in range(k + 1): a = math.pi / 2 * q + math.pi / 2 * i / k; pts.append((cx + rho * math.cos(a), cy + rho * math.sin(a)))
    return pts
def _npoly(n, phase=0.0, rho=0.0, k=2):
    """unit regular polygon (circumradius 1) cross-section, optionally with rounded corners"""
    if rho <= 0: return [(math.cos(TAU * i / n + phase), math.sin(TAU * i / n + phase)) for i in range(n)]
    pts = []
    for i in range(n):
        a = TAU * i / n + phase; cx, cy = (1 - rho) * math.cos(a), (1 - rho) * math.sin(a)
        for j in range(k + 1): b = a - math.pi / n + TAU / n * j / k; pts.append((cx + rho * math.cos(b), cy + rho * math.sin(b)))
    return pts

# ================================================================================================ materials
def _new(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; return m, m.node_tree, P(m)
def _N(nt, kind, **kw):
    n = nt.nodes.new('ShaderNode' + kind)
    for k, v in kw.items():
        if k.startswith('_'): setattr(n, k[1:], v)
        else: n.inputs[k.replace('_', ' ')].default_value = v
    return n
def _uvw(nt, which='Object'): return _N(nt, 'TexCoord').outputs[which]
def _sep(nt, vec, axis):
    n = _N(nt, 'SeparateXYZ'); nt.links.new(vec, n.inputs[0]); return n.outputs[axis]
def _noise(nt, vec, scale, detail=2.0, rough=0.5, dist=0.0, stretch=None):
    if stretch:
        mp = _N(nt, 'Mapping'); mp.inputs['Scale'].default_value = stretch; nt.links.new(vec, mp.inputs['Vector']); vec = mp.outputs[0]
    n = _N(nt, 'TexNoise', Scale=scale, Detail=detail, Roughness=rough, Distortion=dist); nt.links.new(vec, n.inputs['Vector']); return n.outputs[0]
def _ramp(nt, fac, stops, interp='LINEAR'):
    """stops: [(pos, (r, g, b) linear | float), ...] -> colour socket"""
    r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.interpolation = interp; el = r.color_ramp.elements
    for i, (pos, c) in enumerate(stops):
        e = el[i] if i < 2 else el.new(pos); e.position = pos; e.color = (c, c, c, 1) if isinstance(c, (int, float)) else (*c[:3], 1)
    nt.links.new(fac, r.inputs[0]); return r.outputs[0]
def _mixc(nt, fac, a, b, mode='MIX'):
    mx = _N(nt, 'Mix', _data_type='RGBA', _blend_type=mode)
    for sock, val in ((mx.inputs[0], fac), (mx.inputs[6], a), (mx.inputs[7], b)):
        if isinstance(val, (int, float)): sock.default_value = val
        elif isinstance(val, (tuple, list)): sock.default_value = (*val[:3], 1)
        else: nt.links.new(val, sock)
    return mx.outputs[2]
def _math(nt, op, a, b=None, c=None, clamp=False):
    """Math node -> output socket; operands are sockets or numbers. 'SMOOTHSTEP' takes (edge0, edge1, x) like GLSL (edges may be reversed)."""
    if op == 'SMOOTHSTEP':
        n = _N(nt, 'MapRange', _interpolation_type='SMOOTHSTEP'); n.inputs[1].default_value = a; n.inputs[2].default_value = b; n.inputs[3].default_value = 0.0; n.inputs[4].default_value = 1.0
        if isinstance(c, (int, float)): n.inputs[0].default_value = c
        else: nt.links.new(c, n.inputs[0])
        return n.outputs[0]
    n = _N(nt, 'Math', _operation=op, _use_clamp=clamp)
    for sock, val in zip(n.inputs, (a, b, c)):
        if val is None: continue
        if isinstance(val, (int, float)): sock.default_value = val
        else: nt.links.new(val, sock)
    return n.outputs[0]
def _bump(nt, height, strength=0.3, dist=0.001, normal=None):
    b = _N(nt, 'Bump', Strength=strength, Distance=dist); nt.links.new(height, b.inputs['Height'])
    if normal is not None: nt.links.new(normal, b.inputs['Normal'])
    return b.outputs[0]
def _hexkey(c): return ''.join('%02x' % int(round(max(0.0, min(1.0, v)) ** (1 / 2.2) * 255)) for v in col(c))
def _lum(c): r, g, b = col(c); return 0.2126 * r + 0.7152 * g + 0.0722 * b

def _m_brass(kind='aged'):
    """'aged' (uneven antique polish with tarnish), 'hammered' (dimpled) or 'bright' (lacquered); a scanned set from the manifest slot metal_brass is used when present"""
    name = 'Decor brass ' + kind; m = bpy.data.materials.get(name)
    if m: return m
    tid = surface('metal_brass')
    if tid and kind != 'hammered':
        try: return pbr(name, tid, tile=_tex_tile('metal_brass', tid, 0.5))
        except Exception: pass
    m, nt, p = _new(name); L = nt.links.new; ob = _uvw(nt); p.inputs['Metallic'].default_value = 1.0
    cloud = _noise(nt, ob, 22.0, 4.0, 0.6, 0.4); fine = _noise(nt, ob, 190.0, 2.0)
    tarn = {'aged': 1.0, 'hammered': 0.8, 'bright': 0.35}[kind]
    c = _ramp(nt, cloud, [(0.16, (0.40, 0.25, 0.085)), (0.48, (0.68, 0.46, 0.16)), (0.86, (0.83, 0.60, 0.24))]) if tarn > 0.5 else _ramp(nt, cloud, [(0.2, (0.66, 0.43, 0.13)), (0.8, (0.88, 0.63, 0.23))])
    L(c, p.inputs['Base Color'])
    r = _math(nt, 'MULTIPLY_ADD', cloud, -0.24 * tarn, 0.22 + 0.20 * tarn, clamp=True); L(_math(nt, 'MULTIPLY_ADD', fine, 0.10, r, clamp=True), p.inputs['Roughness'])
    nrm = _bump(nt, fine, 0.06, 0.0004)
    if kind == 'hammered':
        vo = _N(nt, 'TexVoronoi', Scale=95.0, Randomness=0.9, _feature='SMOOTH_F1'); vo.inputs['Smoothness'].default_value = 0.35; L(ob, vo.inputs['Vector']); nrm = _bump(nt, vo.outputs['Distance'], 0.55, 0.0018, nrm)
    L(nrm, p.inputs['Normal']); return m
def _m_mirror(): return mat('Decor mirror glass', (0.90, 0.92, 0.91), rough=0.02, metallic=1.0)
def _m_wood(kind='teak', uv=False, along='Z'):
    """'teak' | 'teak_dark' | 'oak'. uv=True: grain follows the U axis of UVs given in metres (frames); otherwise box-projected / along local Z (along='X': boards)"""
    slot = {'teak': 'wood_teak', 'teak_dark': 'wood_teak_dark', 'oak': 'wood_oak_light'}[kind]; name = f'Decor wood {kind}' + (' uv' if uv else (' x' if along == 'X' else '')); m = bpy.data.materials.get(name)
    if m: return m
    tid = surface(slot)
    if tid:
        try: return pbr(name, tid, tile=min(_tex_tile(slot, tid, 0.8), 0.8), uv_project=uv, rotz=0.0 if (not uv or _grain_along_u(tid)) else 90.0)
        except Exception: pass
    base = col(PAL[kind]); m, nt, p = _new(name); L = nt.links.new; vec = _uvw(nt, 'UV' if uv else 'Object')
    st = (2.2, 42.0, 42.0) if (uv or along == 'X') else (42.0, 42.0, 2.2)
    g1 = _noise(nt, vec, 1.0, 5.0, 0.62, 1.4, stretch=st); g2 = _noise(nt, vec, 9.0, 3.0, 0.5, 0.0, stretch=st); pores = _noise(nt, vec, 6.0, 1.0, 0.5, 0.0, stretch=tuple(v * 14 for v in st))
    c = _ramp(nt, g1, [(0.28, tuple(v * 0.50 for v in base)), (0.50, base), (0.74, tuple(min(1.0, v * 1.42) for v in base))])
    c = _mixc(nt, _math(nt, 'MULTIPLY', g2, 0.35), c, tuple(v * 0.55 for v in base), 'MIX'); L(c, p.inputs['Base Color'])
    L(_math(nt, 'MULTIPLY_ADD', g1, 0.22, 0.30, clamp=True), p.inputs['Roughness']); p.inputs['Coat Weight'].default_value = 0.25; p.inputs['Coat Roughness'].default_value = 0.25
    L(_bump(nt, pores, 0.18, 0.0004, _bump(nt, g1, 0.10, 0.0006)), p.inputs['Normal']); return m
def _m_lacquer():
    m = bpy.data.materials.get('Decor black lacquer')
    if m: return m
    m = mat('Decor black lacquer', (0.012, 0.011, 0.011), rough=0.32, Coat_Weight=0.5, Coat_Roughness=0.12); return add_bump(m, 500.0, 0.05, 0.0003)
def _m_mount(glass=True):
    name = 'Decor mount' + (' glazed' if glass else ''); m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, col('#f4eee0'), rough=0.9); add_bump(m, 900.0, 0.12, 0.0002)
    if glass: p = P(m); p.inputs['Coat Weight'].default_value = 0.55; p.inputs['Coat Roughness'].default_value = 0.06; p.inputs['Coat IOR'].default_value = 1.5
    return m
def _m_picture(path, glass=True, bump=0.0):
    name = 'Decor art ' + os.path.splitext(os.path.basename(path))[0] + (' glazed' if glass else ''); m = bpy.data.materials.get(name)
    if m: return m
    m, nt, p = _new(name); t = _N(nt, 'TexImage', _extension='EXTEND'); t.image = _img(path); nt.links.new(_uvw(nt, 'UV'), t.inputs[0]); nt.links.new(t.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.62; p.inputs['Specular IOR Level'].default_value = 0.3
    if bump > 0: nt.links.new(_bump(nt, t.outputs['Color'], bump, 0.0006), p.inputs['Normal'])
    if glass: p.inputs['Coat Weight'].default_value = 0.55; p.inputs['Coat Roughness'].default_value = 0.06; p.inputs['Coat IOR'].default_value = 1.5
    return m
def _m_ceramic(color='#2a6a6c'):
    """reactive glaze: flowing two-tone mottle, iron speckle, colour breaking to tan on the rim, unglazed foot (uses the lathe UV v = height fraction)"""
    name = 'Decor glaze ' + _hexkey(color); m = bpy.data.materials.get(name)
    if m: return m
    c = col(color); m, nt, p = _new(name); L = nt.links.new; ob = _uvw(nt); v = _sep(nt, _uvw(nt, 'UV'), 'Y'); light = _lum(c) > 0.35
    flow = _noise(nt, ob, 13.0, 4.0, 0.62, 1.1, stretch=(1.0, 1.0, 0.32)); dark = tuple(x * 0.50 for x in c); pale = tuple(x * 0.80 + y * 0.20 for x, y in zip(c, (0.80, 0.72, 0.55)))
    g = _ramp(nt, flow, [(0.24, dark), (0.52, c), (0.86, pale)])
    vo = _N(nt, 'TexVoronoi', Scale=210.0, Randomness=1.0); L(ob, vo.inputs['Vector']); sp = _math(nt, 'LESS_THAN', vo.outputs['Distance'], 0.16)
    spn = _math(nt, 'MULTIPLY', sp, _math(nt, 'GREATER_THAN', _noise(nt, ob, 60.0, 1.0), 0.52)); g = _mixc(nt, _math(nt, 'MULTIPLY', spn, 0.8), g, (0.10, 0.05, 0.025) if light else tuple(min(1.0, x * 2.2 + 0.08) for x in c))
    rim = _math(nt, 'SMOOTHSTEP', 0.90, 0.985, v); g = _mixc(nt, _math(nt, 'MULTIPLY', rim, 0.75), g, (0.36, 0.22, 0.10))
    foot = _math(nt, 'SUBTRACT', 1.0, _math(nt, 'SMOOTHSTEP', 0.012, 0.030, _math(nt, 'ADD', v, _math(nt, 'MULTIPLY', _noise(nt, ob, 40.0, 2.0), 0.012))))
    L(_mixc(nt, foot, g, (0.50, 0.36, 0.24)), p.inputs['Base Color']); L(_math(nt, 'MULTIPLY_ADD', foot, 0.6, 0.22), p.inputs['Roughness'])
    L(_math(nt, 'SUBTRACT', 1.0, foot), p.inputs['Coat Weight']); p.inputs['Coat Roughness'].default_value = 0.035
    L(_bump(nt, flow, 0.05, 0.0012, _bump(nt, spn, 0.15, 0.0003)), p.inputs['Normal']); return m
def _m_terracotta(kind='plain'):
    """'plain' (matte, hand-thrown rings), 'aged' (planters: lime bloom and damp stains), 'diya' (darker, fired)"""
    name = 'Decor terracotta ' + kind; m = bpy.data.materials.get(name)
    if m: return m
    base = col({'plain': '#b0603e', 'aged': '#b96a45', 'diya': '#9a4f33'}[kind]); m, nt, p = _new(name); L = nt.links.new; ob = _uvw(nt); v = _sep(nt, _uvw(nt, 'UV'), 'Y')
    cl = _noise(nt, ob, 9.0, 4.0, 0.6, 0.3); c = _ramp(nt, cl, [(0.25, tuple(x * 0.72 for x in base)), (0.5, base), (0.78, tuple(min(1, x * 1.22 + 0.01) for x in base))])
    if kind == 'aged':
        bloom = _math(nt, 'SMOOTHSTEP', 0.50, 0.72, _noise(nt, ob, 6.5, 5.0, 0.7, 0.5)); band = _math(nt, 'ADD', _math(nt, 'SMOOTHSTEP', 0.55, 0.0, v), _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.80, 1.0, v), 0.6))
        c = _mixc(nt, _math(nt, 'MULTIPLY', bloom, _math(nt, 'MULTIPLY_ADD', band, 0.55, 0.22)), c, (0.74, 0.69, 0.60))
        damp = _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.22, 0.0, v), _math(nt, 'SMOOTHSTEP', 0.35, 0.7, _noise(nt, ob, 14.0, 3.0))); c = _mixc(nt, _math(nt, 'MULTIPLY', damp, 0.6), c, (0.20, 0.15, 0.09))
    L(c, p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.88; p.inputs['Specular IOR Level'].default_value = 0.25
    rings = _math(nt, 'SINE', _math(nt, 'MULTIPLY_ADD', _sep(nt, ob, 'Z'), 760.0, _math(nt, 'MULTIPLY', cl, 9.0)))
    L(_bump(nt, _noise(nt, ob, 520.0, 2.0), 0.28, 0.0004, _bump(nt, rings, 0.22 if kind != 'diya' else 0.0, 0.0006)), p.inputs['Normal']); return m
def _m_paint(color, name=None, rough=0.6):
    """matte limewash / enamel paint over clay with a little weathering"""
    name = name or 'Decor paint ' + _hexkey(color); m = bpy.data.materials.get(name)
    if m: return m
    c = col(color); m, nt, p = _new(name); L = nt.links.new; ob = _uvw(nt); cl = _noise(nt, ob, 7.0, 5.0, 0.65, 0.4)
    L(_ramp(nt, cl, [(0.22, tuple(x * 0.62 for x in c)), (0.48, c), (0.8, tuple(min(1, x * 1.12 + 0.01) for x in c))]), p.inputs['Base Color'])
    L(_math(nt, 'MULTIPLY_ADD', cl, 0.2, rough - 0.1, clamp=True), p.inputs['Roughness']); L(_bump(nt, _noise(nt, ob, 260.0, 3.0), 0.22, 0.0005), p.inputs['Normal']); return m
def _m_water():
    m = bpy.data.materials.get('Decor urli water')
    if m: return m
    m, nt, p = _new('Decor urli water'); p.inputs['Base Color'].default_value = (0.004, 0.011, 0.012, 1); p.inputs['Roughness'].default_value = 0.025; p.inputs['IOR'].default_value = 1.33
    p.inputs['Specular IOR Level'].default_value = 0.9; nt.links.new(_bump(nt, _noise(nt, _uvw(nt), 55.0, 2.0), 0.05, 0.0006), p.inputs['Normal']); return m
def _thin(nt, p, color, amount):
    """mix a translucent lobe into a Principled material (light glowing through petals and leaves) -> wires the material output"""
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); tr = _N(nt, 'BsdfTranslucent'); mx = _N(nt, 'MixShader'); mx.inputs[0].default_value = amount
    if isinstance(color, (tuple, list)): tr.inputs['Color'].default_value = (*color[:3], 1)
    else: nt.links.new(color, tr.inputs['Color'])
    nt.links.new(p.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
def _m_leaf(name, c1, c2, trans=0.28, rough=0.5, rib=0.35, sheen=0.0):
    """leaf-card material: every card (mesh island) gets its own tone between c1 and c2; lighter midrib and tip from the card UVs"""
    m = bpy.data.materials.get(name)
    if m: return m
    m, nt, p = _new(name); L = nt.links.new; geo = _N(nt, 'NewGeometry'); uv = _uvw(nt, 'UV'); u = _sep(nt, uv, 'X'); v = _sep(nt, uv, 'Y')
    c = _mixc(nt, geo.outputs['Random Per Island'], col(c1), col(c2)); mid = _math(nt, 'SMOOTHSTEP', 0.10, 0.0, _math(nt, 'ABSOLUTE', _math(nt, 'SUBTRACT', u, 0.5)))
    c = _mixc(nt, _math(nt, 'MULTIPLY', mid, rib), c, tuple(min(1.0, x * 1.9 + 0.03) for x in col(c2))); c = _mixc(nt, _math(nt, 'MULTIPLY', v, 0.25), c, tuple(min(1.0, x * 1.25) for x in col(c2)))
    L(c, p.inputs['Base Color']); p.inputs['Roughness'].default_value = rough; p.inputs['Sheen Weight'].default_value = sheen; p.inputs['Sheen Roughness'].default_value = 0.4
    side = _math(nt, 'MULTIPLY', _math(nt, 'ABSOLUTE', _math(nt, 'SUBTRACT', u, 0.5)), 2.0); L(_bump(nt, _math(nt, 'SINE', _math(nt, 'MULTIPLY_ADD', v, 60.0, _math(nt, 'MULTIPLY', side, -22.0))), 0.10, 0.0004), p.inputs['Normal'])
    if trans > 0: _thin(nt, p, _mixc(nt, 0.5, c, (0.55, 0.75, 0.12)), trans)
    return m
def _m_petal(name, c_base, c_tip, trans=0.22, rough=0.6, sheen=0.3):
    """petal material: base -> tip gradient along the card / lathe UV v, per-island tone"""
    m = bpy.data.materials.get(name)
    if m: return m
    m, nt, p = _new(name); L = nt.links.new; geo = _N(nt, 'NewGeometry'); v = _sep(nt, _uvw(nt, 'UV'), 'Y')
    c = _mixc(nt, v, col(c_base), col(c_tip)); c = _mixc(nt, 1.0, c, _ramp(nt, geo.outputs['Random Per Island'], [(0.0, 0.72), (1.0, 1.12)]), 'MULTIPLY'); L(c, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = rough; p.inputs['Sheen Weight'].default_value = sheen; p.inputs['Sheen Roughness'].default_value = 0.35; L(c, p.inputs['Sheen Tint'])
    if trans > 0: _thin(nt, p, c, trans)
    return m
def _m_plain(name, color, rough=0.6, **kw):
    m = bpy.data.materials.get(name)
    return m or add_bump(mat(name, col(color), rough=rough, **kw), 320.0, 0.12, 0.0004)
def _m_flame():
    """candle flame: blue base, white-yellow body, orange tip (along UV v). Emits for camera and glossy rays only, never sampled as a lamp."""
    m = bpy.data.materials.get('Decor flame')
    if m: return m
    m = bpy.data.materials.new('Decor flame'); m.use_nodes = True; nt = m.node_tree; nt.nodes.remove(P(m)); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    v = _sep(nt, _uvw(nt, 'UV'), 'Y'); c = _ramp(nt, v, [(0.0, (0.10, 0.22, 1.0)), (0.10, (1.0, 0.40, 0.07)), (0.32, (1.0, 0.82, 0.46)), (0.72, (1.0, 0.55, 0.12)), (1.0, (1.0, 0.28, 0.03))])
    lp = _N(nt, 'LightPath'); k = _math(nt, 'MAXIMUM', lp.outputs['Is Camera Ray'], _math(nt, 'MULTIPLY', lp.outputs['Is Glossy Ray'], 0.3))
    body = _ramp(nt, v, [(0.0, 0.35), (0.18, 1.0), (0.6, 1.0), (1.0, 0.45)]); e = _N(nt, 'Emission'); nt.links.new(c, e.inputs['Color'])
    nt.links.new(_math(nt, 'MULTIPLY', _math(nt, 'MULTIPLY', k, body), 26.0), e.inputs['Strength']); nt.links.new(e.outputs[0], out.inputs['Surface'])
    try: m.cycles.emission_sampling = 'NONE'
    except Exception: pass
    return m
def _m_wax(lit=True):
    """ivory candle wax; the top glows where the flame shines through it (UV v = height fraction)"""
    name = 'Decor wax' + (' lit' if lit else ''); m = bpy.data.materials.get(name)
    if m: return m
    m, nt, p = _new(name); p.inputs['Base Color'].default_value = (*col('#f3e9d2'), 1); p.inputs['Roughness'].default_value = 0.42
    p.inputs['Subsurface Weight'].default_value = 0.35; p.inputs['Subsurface Radius'].default_value = (1.0, 0.6, 0.3); p.inputs['Subsurface Scale'].default_value = 0.012
    if lit:
        v = _sep(nt, _uvw(nt, 'UV'), 'Y'); g = _math(nt, 'POWER', _math(nt, 'SMOOTHSTEP', 0.45, 1.0, v), 1.8)
        p.inputs['Emission Color'].default_value = (1.0, 0.50, 0.16, 1); nt.links.new(_math(nt, 'MULTIPLY', g, 1.4), p.inputs['Emission Strength'])
        try: m.cycles.emission_sampling = 'NONE'
        except Exception: pass
    return m
def _m_glass():
    """thin clear pane without refraction: transparent with a Fresnel reflection (cheap, lets light and shadows through)"""
    m = bpy.data.materials.get('Decor pane glass')
    if m: return m
    m = bpy.data.materials.new('Decor pane glass'); m.use_nodes = True; nt = m.node_tree; nt.nodes.remove(P(m)); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    tr = _N(nt, 'BsdfTransparent'); tr.inputs['Color'].default_value = (0.96, 0.98, 0.97, 1); gl = _N(nt, 'BsdfGlossy', Roughness=0.03); fr = _N(nt, 'Fresnel', IOR=1.5); mx = _N(nt, 'MixShader')
    nt.links.new(_math(nt, 'MULTIPLY', fr.outputs[0], 1.6, clamp=True), mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface']); return m
def _m_soil():
    m = bpy.data.materials.get('Decor soil')
    if m: return m
    m, nt, p = _new('Decor soil'); ob = _uvw(nt); n1 = _noise(nt, ob, 130.0, 4.0, 0.7); n2 = _noise(nt, ob, 18.0, 3.0)
    nt.links.new(_ramp(nt, n1, [(0.3, (0.018, 0.012, 0.008)), (0.6, (0.05, 0.032, 0.02)), (0.8, (0.11, 0.075, 0.05))]), p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.95
    nt.links.new(_bump(nt, n1, 0.9, 0.004, _bump(nt, n2, 0.5, 0.006)), p.inputs['Normal']); return m

# ================================================================================================ shared parts
def _flame(b, base, h=0.022, rng=None, seg=10):
    """teardrop flame + wick standing on `base` (added to builder b)"""
    rng = rng or random.Random(0); x, y, z = base; wk = _m_plain('Decor wick', (0.012, 0.010, 0.009), 0.9)
    b.tube([(x, y, z - h * 0.05), (x + h * 0.03, y, z + h * 0.22)], h * 0.035, wk, seg=5)
    a, bb = 0.5, 1.15; tm = a / (a + bb); mx = tm ** a * (1 - tm) ** bb; lean = Vector((rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), 0)); prof = [(0.0, 0.0)]
    for i in range(1, 12): t = i / 12; prof.append((0.19 * h * (t ** a * (1 - t) ** bb) / mx, t * h))
    prof.append((0.0, h)); M = Matrix.Translation((x + h * 0.02, y, z + h * 0.10)) @ Matrix.Shear('XY', 4, (lean.x, lean.y))
    b.lathe(prof, _m_flame(), seg=seg, M=M); return (x, y, z + h * 0.55)
def _pillar(b, radius, height, z0=0.0, xy=(0.0, 0.0), rng=None, lit=True, seg=28):
    """pillar candle with a melted pool and a lit wick -> flame position"""
    r, h = radius, height; e = min(0.004, r * 0.25); prof = _runs([(0, 0), (r - e, 0)], [(r - e, 0), (r - e * 0.3, e * 0.3), (r, e), (r, h * 0.5), (r, h - e)],
                                                             [(r, h - e), (r - e * 0.35, h - e * 0.2), (r - e, h), (r * 0.72, h - e * 0.6), (r * 0.35, h - r * 0.22), (0, h - r * 0.26)], n=4)
    b.lathe(prof, _m_wax(lit), seg=seg, M=Matrix.Translation((xy[0], xy[1], z0)))
    return _flame(b, (xy[0], xy[1], z0 + h - r * 0.26), h=max(0.016, min(0.03, r * 0.55)), rng=rng) if lit else (xy[0], xy[1], z0 + h)
def add_glow(root, power=1.5, color=(1.0, 0.62, 0.30), radius=0.012):
    """optional: a small warm point light at root['bulb'] so the candle flame lights its surroundings (the flame mesh itself does not). Returns the light object."""
    li = bpy.data.lights.new(root.name + ' glow', 'POINT'); li.energy = power; li.color = color; li.shadow_soft_size = radius
    o = bpy.data.objects.new(root.name + ' glow', li); bpy.context.scene.collection.objects.link(o); o.parent = root; o.location = tuple(root['bulb']); return o
def _root(name, objs, dims, **props):
    r = new_root(name); adopt(r, *objs); r['dims'] = tuple(float(v) for v in dims)
    for k, v in props.items(): r[k] = v
    return r

# ================================================================================================ mirrors
_RX = Matrix.Rotation(math.radians(90), 4, 'X')          # turns a lathe (axis Z) so that its axis points into the room (-Y)
def make_mirror(name, radius=0.4, style='brass_round'):
    """Wall mirror, origin at the wall contact in the CENTRE of the piece, wall at +Y, facing -Y.
    'brass_round': disc of the given radius in a thin aged-brass rim.  'arched': tall arch in a slim teak frame, radius = half width, height = 2.6 x radius.
    'sunburst': small convex mirror in a brass collar with two lengths of brass rays and fine rods; radius = overall radius to the ray tips."""
    R = float(radius); mir = _m_mirror(); g = _B(); f = _B()
    if style == 'arched':
        fw, fd = 0.022, 0.030; zs = 0.3 * R; zb = -1.3 * R; cr = min(0.02, R * 0.08); loop = []
        for (cx, a0) in ((-R + cr, 180), (R - cr, 270)): loop += [(cx + cr * math.cos(math.radians(a0 + 90 * i / 4)), zb + cr + cr * math.sin(math.radians(a0 + 90 * i / 4))) for i in range(5)]
        loop += [(R * math.cos(math.pi * i / 40), zs + R * math.sin(math.pi * i / 40)) for i in range(41)]
        e = 0.003; f.sweep(loop, [(0, -0.0005), (0, -fd + e), (-e * 0.3, -fd + e * 0.3), (-e, -fd), (-fw + e, -fd), (-fw + e * 0.3, -fd + e * 0.3), (-fw, -fd + e), (-fw, -0.006)], _m_wood('teak', uv=True))
        bev = 0.014; L1 = _offset_loop(loop, -(fw - 0.004)); L2 = _offset_loop(loop, -(fw - 0.004 + bev)); v1 = [g.v((x, -0.0100, z)) for x, z in L1]; v2 = [g.v((x, -0.0135, z)) for x, z in L2]; n = len(L1)
        for i in range(n): g.face((v1[i], v1[(i + 1) % n], v2[(i + 1) % n], v2[i]), mir)
        g.face(v2, mir); dims = (2 * R, fd, 2.6 * R)
    elif style == 'sunburst':
        r_m, r_c = 0.34 * R, 0.43 * R; bulge = 0.05 * R; n = 12
        g.lathe([(r_m * (1 - i / n), 0.016 + bulge * (1 - (1 - i / n) ** 2)) for i in range(n + 1)], mir, seg=64, M=_RX)
        f.lathe(_runs([(r_c, 0.004), (r_c, 0.017)], [(r_c, 0.017), (r_c - 0.004, 0.023), ((r_m + r_c) / 2, 0.0265), (r_m + 0.003, 0.0235), (r_m - 0.004, 0.0185)], [(r_m - 0.004, 0.0185), (r_m - 0.004, 0.010)], n=3), _m_brass('bright'), seg=64, M=_RX)
        nb = 44; rb = min(0.0055, 0.016 * R); br = _m_brass('aged')
        for i in range(nb):       # beaded edge of the collar
            a = TAU * i / nb; M = Matrix.Translation((math.cos(a) * (r_c + rb * 0.2), -0.014, math.sin(a) * (r_c + rb * 0.2)))
            f.lathe([(0, -rb), (rb * 0.7, -rb * 0.7), (rb, 0), (rb * 0.7, rb * 0.7), (0, rb)], br, seg=8, M=M @ _RX)
        nr = 40; r0 = r_c - 0.012
        for i in range(nr):
            a = TAU * i / nr; ca, sa = math.cos(a), math.sin(a); r1 = R if i % 2 == 0 else 0.80 * R; hw = math.pi * r0 / nr * 0.94; th = 0.0075
            c0 = Vector((ca * r0, -0.010, sa * r0)); tn = Vector((-sa, 0, ca)); A = f.v(c0 + tn * hw); Bv = f.v(c0 + Vector((0, -th, 0))); C = f.v(c0 - tn * hw); D = f.v(c0 + Vector((0, th * 0.6, 0))); T = f.v((ca * r1, -0.0085, sa * r1))
            for tri in ((A, T, Bv), (Bv, T, C), (C, T, D), (D, T, A)):
                fc = f.face(tri, br, smooth_=False)
                if fc is not None:
                    fc.normal_update()
                    if fc.normal.dot(fc.calc_center_median() - (c0 * 0.5 + Vector((ca * r1, -0.008, sa * r1)) * 0.5)) < 0: fc.normal_flip()
            a2 = a + math.pi / nr; c2, s2 = math.cos(a2), math.sin(a2); rr = 0.66 * R
            f.tube([(c2 * r0, -0.009, s2 * r0), (c2 * rr, -0.009, s2 * rr)], 0.0016, br, seg=5, caps=False); q = min(0.0042, 0.012 * R)
            f.lathe([(0, -q), (q * 0.7, -q * 0.7), (q, 0), (q * 0.7, q * 0.7), (0, q)], br, seg=8, M=Matrix.Translation((c2 * rr, -0.009, s2 * rr)))
        dims = (2 * R, 0.03, 2 * R)
    else:
        Rg = R - 0.011; bev = min(0.014, R * 0.06)
        g.lathe([(Rg, 0.0085), (Rg - bev, 0.0125), (0, 0.0125)], mir, seg=96, M=_RX)
        f.lathe(_runs([(R, 0.0005), (R, 0.018)], [(R, 0.018), (R - 0.0025, 0.0232), (R - 0.008, 0.0256), (R - 0.0135, 0.0232), (R - 0.016, 0.018)], [(R - 0.016, 0.018), (R - 0.016, 0.006)], n=3), _m_brass('aged'), seg=96, M=_RX)
        dims = (2 * R, 0.026, 2 * R)
    return _root(name, [g.obj(name + ' glass', angle=30 if style == 'sunburst' else 6), f.obj(name + ' frame', angle=40)], dims)

# ================================================================================================ framed art
def make_art(name, width=0.8, height=1.0, style='miniature', frame='teak', seed=0, glass=True):
    """Framed picture, wall piece (origin = centre of the piece on the wall plane, wall at +Y, facing -Y), 3 cm deep.
    style: 'miniature' (Pichwai lotus pond; seed % 3 = teal with cows / night pond / red with cows), 'botanical' (seed % 3 = banana leaf / areca frond / fan palm),
    'abstract' (seed % 3 = three warm geometric compositions, landscape formats use the hills), 'textile' (block print + kantha; seed % 4 = colourway, (seed // 4) % 2 = sprig / paisley).
    frame: 'teak' (stepped moulding) | 'brass' (slim) | 'black' (lacquer). Ivory window mount with a bevelled core; glass=True adds a soft picture-glass sheen."""
    w, h = float(width), float(height); fd = 0.030; b = _B(); e = 0.0015
    if frame == 'brass':
        fw = 0.012; fm = _m_brass('aged'); prof = [(0, -0.0005), (0, -fd + e), (-e, -fd), (-fw + e, -fd), (-fw, -fd + e), (-fw, -0.010)]
    elif frame == 'black':
        fw = max(0.016, min(0.026, 0.028 * max(w, h))); fm = _m_lacquer(); prof = [(0, -0.0005), (0, -fd + 2 * e), (-0.6 * e, -fd + 0.6 * e), (-2 * e, -fd), (-fw + 2 * e, -fd), (-fw + 0.6 * e, -fd + 0.6 * e), (-fw, -fd + 2 * e), (-fw, -0.010)]
    else:
        fw = max(0.024, min(0.042, 0.042 * max(w, h))); fm = _m_wood('teak', uv=True)
        prof = [(0, -0.0005), (0, -fd + 0.004), (-0.0012, -fd + 0.0012), (-0.004, -fd), (-fw * 0.52, -fd), (-fw * 0.60, -fd + 0.0035), (-fw + 0.005, -fd + 0.0035), (-fw + 0.0015, -fd + 0.0045), (-fw, -fd + 0.0075), (-fw, -0.010)]
    b.sweep([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], prof, fm)
    ym = -(fd - 0.009); mw = max(0.035, min(0.10, 0.11 * min(w, h))) * (0.55 if style == 'abstract' else 1.0); bev = 0.0022
    ox, oz = w / 2 - fw + 0.003, h / 2 - fw + 0.003; x1 = w / 2 - fw - mw; z1 = h / 2 - fw - mw; z0 = -(h / 2 - fw - mw * 1.18); x0 = -x1
    mm = _m_mount(glass); core = _m_plain('Decor mount core', '#fbf8f0', 0.8)
    O = [(-ox, -oz), (ox, -oz), (ox, oz), (-ox, oz)]; Wd = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]; I = [(x0 + bev, z0 + bev), (x1 - bev, z0 + bev), (x1 - bev, z1 - bev), (x0 + bev, z1 - bev)]
    vo = [b.v((x, ym, z)) for x, z in O]; vw = [b.v((x, ym, z)) for x, z in Wd]; vw2 = [b.v((x, ym, z)) for x, z in Wd]; vi = [b.v((x, ym + bev, z)) for x, z in I]
    for i in range(4):
        j = (i + 1) % 4; b.face((vo[i], vo[j], vw[j], vw[i]), mm, smooth_=False); b.face((vw2[i], vw2[j], vi[j], vi[i]), core, smooth_=False)
    asp = (I[1][0] - I[0][0]) / (I[2][1] - I[1][1]); pm = _m_picture(_art_image(style, asp, seed), glass, bump=0.12 if style == 'textile' else 0.0)
    yp = ym + bev + 0.0002; b.face([b.v((x, yp, z)) for x, z in I], pm, uvs=((0, 0), (1, 0), (1, 1), (0, 1)), smooth_=False)
    r = _root(name, [b.obj(name + ' frame', angle=35)], (w, fd, h)); r['picture'] = (I[1][0] - I[0][0], I[2][1] - I[1][1]); return r

# ================================================================================================ plants: stems, leaves, flowers
def _bez(p0, p1, p2, p3, n=10):
    P0, P1, P2, P3 = Vector(p0), Vector(p1), Vector(p2), Vector(p3)
    return [((1 - t) ** 3) * P0 + 3 * (1 - t) ** 2 * t * P1 + 3 * (1 - t) * t * t * P2 + t ** 3 * P3 for t in (i / n for i in range(n + 1))]
def _frame_at(pts, i):
    """tangent and two perpendiculars at point i of a polyline"""
    t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); ref = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((1, 0, 0))
    a = t.cross(ref).normalized(); return t, a, t.cross(a)
def _stem_curve(rng, mouth, r_open, length, lean, phi, droop=0.0, n=12, inside=0.5):
    """a stem leaving a vase: starts inside (inside x mouth height), passes the mouth within r_open, leans out by `lean` rad towards azimuth phi and nods by `droop`"""
    d = Vector((math.cos(phi), math.sin(phi), 0)); m = Vector(mouth); k = min(1.0, lean / 0.5); p1 = m + d * (r_open * 0.55 * k) + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)) * r_open * 0.25
    p0 = Vector((m.x - d.x * r_open * 0.5 * k, m.y - d.y * r_open * 0.5 * k, m.z * inside)); up = Vector((0, 0, 1))
    dir1 = (up * math.cos(lean) + d * math.sin(lean)); p2 = p1 + dir1 * length * 0.55; dir2 = (up * math.cos(lean + droop) + d * math.sin(lean + droop)); p3 = p2 + dir2 * length * 0.45
    pts = _bez(p1, p1 + (p1 - p0).normalized() * length * 0.25, p2 - dir1 * length * 0.15, p3, n)
    return [p0] + pts
def _marigold(b, centre, up, radius, rng, yellow=False, calyx=True):
    """pom-pom marigold head: rings of ruffled petals from drooping outer rows to upright inner ones"""
    up = Vector(up).normalized(); ref = Vector((0, 0, 1)) if abs(up.z) < 0.92 else Vector((1, 0, 0)); ax = up.cross(ref).normalized(); ay = up.cross(ax); c = Vector(centre)
    pm = _m_petal('Decor marigold ' + ('yellow' if yellow else 'orange'), '#d98a0c' if yellow else '#b8430c', '#f3c220' if yellow else '#f08a12'); K = 6
    shape = ((0.0, 0.42), (0.58, 1.0), (1.0, 0.78))
    for k in range(K):
        f = k / (K - 1); beta = math.radians(-18 + 100 * f); n = int(round(15 - 8.5 * f)); L = radius * (0.74 - 0.30 * f); core = radius * 0.34; ph = rng.uniform(0, TAU)
        for i in range(n):
            a = ph + TAU * i / n + rng.uniform(-0.12, 0.12); rd = ax * math.cos(a) + ay * math.sin(a); bt = beta + rng.uniform(-0.14, 0.14)
            root = c + (rd * math.cos(beta) + up * math.sin(beta)) * core; d = rd * math.cos(bt + 0.2) + up * math.sin(bt + 0.2); nrm = up * math.cos(bt + 0.2) - rd * math.sin(bt + 0.2)
            b.leaf(root, d, nrm, L * rng.uniform(0.85, 1.12), radius * (0.50 - 0.16 * f) * rng.uniform(0.85, 1.15), pm, shape=shape, fold=rng.uniform(0.15, 0.5), bend=rng.uniform(0.05, 0.4))
    r = radius * 0.36; b.lathe([(r * 0.5, 0), (r * 0.9, r * 0.5), (r * 0.7, r * 1.05), (0, r * 1.3)], pm, seg=8, M=Matrix.Translation(c - up * r * 0.3) @ up.to_track_quat('Z', 'Y').to_matrix().to_4x4())
    if calyx:
        g = _m_plain('Decor flower stem', '#4d6b35', 0.6); q = radius * 0.34
        b.lathe([(0, -q * 1.5), (q * 0.45, -q * 1.3), (q, -q * 0.3), (q * 1.05, q * 0.25)], g, seg=8, M=Matrix.Translation(c) @ up.to_track_quat('Z', 'Y').to_matrix().to_4x4())
def _add_stems(b, kind, mouth, r_open, H, rng):
    """arrangement growing out of a vase mouth; everything is scaled with the vase height H"""
    s = H / 0.30; top = mouth[2]
    if kind == 'pampas':
        stalk = _m_plain('Decor dry stalk', '#c9b07f', 0.75); pl = _m_petal('Decor pampas plume', '#cdb690', '#efe4cb', trans=0.35, rough=0.9, sheen=0.7); n = 7
        for i in range(n):
            phi = TAU * i / n + rng.uniform(-0.4, 0.4); lean = rng.uniform(0.05, 0.36) if i else 0.03; L = s * rng.uniform(0.42, 0.58) * (1.08 if i == 0 else 1.0)
            pts = _stem_curve(rng, mouth, r_open, L, lean, phi, droop=rng.uniform(0.25, 0.7), n=18); m = len(pts)
            b.tube(pts, [0.0022 * s * (1 - 0.6 * j / (m - 1)) for j in range(m)], stalk, seg=5); j0 = int(m * 0.50); ns = 250
            for k in range(ns):
                t = rng.random() ** 0.85; fi = j0 + t * (m - 1 - j0); j = min(m - 2, int(fi)); p = pts[j].lerp(pts[j + 1], fi - j); tg, a1, a2 = _frame_at(pts, j); psi = rng.uniform(0, TAU)
                rad = a1 * math.cos(psi) + a2 * math.sin(psi); al = math.radians(rng.uniform(16, 44) * (1.15 - 0.6 * t)); d = (tg * math.cos(al) + rad * math.sin(al) - Vector((0, 0, 0.22 + 0.25 * rng.random()))).normalized()
                ln = s * 0.075 * (0.50 + 0.75 * math.sin(math.pi * t ** 0.7)) * rng.uniform(0.7, 1.15)
                b.leaf(p, d, rad.cross(d) + rad * rng.uniform(-0.6, 0.6), ln, 0.0052 * s * rng.uniform(0.7, 1.3), pl, shape=((0.0, 0.7), (0.5, 1.0), (1.0, 0.0)), fold=0.5, bend=rng.uniform(0.1, 0.5))
    elif kind == 'eucalyptus':
        st = _m_plain('Decor eucalyptus stem', '#6e5a4c', 0.7); lf = _m_leaf('Decor leaf eucalyptus', '#6f8f84', '#a2b8a6', trans=0.14, rough=0.62, rib=0.2, sheen=0.35); n = 6
        for i in range(n):
            phi = TAU * i / n + rng.uniform(-0.5, 0.5); L = s * rng.uniform(0.38, 0.56); pts = _stem_curve(rng, mouth, r_open, L, rng.uniform(0.08, 0.50) if i else 0.04, phi, droop=rng.uniform(0.1, 0.5), n=22); m = len(pts)
            b.tube(pts, [0.0019 * s * (1 - 0.65 * j / (m - 1)) for j in range(m)], st, seg=5); tw = rng.uniform(0, TAU)
            for j in range(6, m):
                f = (j - 6) / (m - 7); tg, a1, a2 = _frame_at(pts, j); tw += math.pi / 2 + rng.uniform(-0.3, 0.3); size = s * (0.046 - 0.026 * f) * rng.uniform(0.85, 1.15)
                for sg in (1, -1):
                    rad = (a1 * math.cos(tw) + a2 * math.sin(tw)) * sg; d = (rad * 0.82 + tg * 0.55).normalized(); nrm = (tg * 0.82 - rad * 0.55)
                    b.leaf(pts[j] + rad * 0.002 * s, d, nrm, size, size * rng.uniform(0.86, 1.0), lf, shape=_ROUND, fold=rng.uniform(0.05, 0.25), bend=rng.uniform(-0.1, 0.25))
    elif kind == 'marigold':
        st = _m_plain('Decor flower stem', '#4d6b35', 0.6); lf = _m_leaf('Decor leaf marigold', '#3c6030', '#5d8040', trans=0.25, rough=0.5); n = 9
        for i in range(n):
            ring = 0 if i == 0 else (1 if i < 5 else 2); phi = TAU * i / (4 if ring == 1 else 4) + ring * 0.8 + rng.uniform(-0.3, 0.3)
            lean = (0.0, 0.42, 0.85)[ring] + rng.uniform(-0.06, 0.06); L = s * (0.115, 0.10, 0.085)[ring] * rng.uniform(0.9, 1.1)
            pts = _stem_curve(rng, mouth, r_open, L, lean, phi, droop=rng.uniform(-0.15, 0.1), n=8); b.tube(pts, 0.0022 * s, st, seg=5); tg, a1, a2 = _frame_at(pts, len(pts) - 1)
            _marigold(b, pts[-1] + tg * 0.006 * s, tg, s * rng.uniform(0.027, 0.033), rng, yellow=(i % 3 == 1))
            for k in range(3):
                j = 2 + k * 2; tgj, b1, b2 = _frame_at(pts, j); psi = rng.uniform(0, TAU); rad = b1 * math.cos(psi) + b2 * math.sin(psi)
                b.leaf(pts[j], (rad * 0.9 + tgj * 0.35).normalized(), tgj, s * rng.uniform(0.04, 0.06), s * 0.014, lf, shape=_LANCE, fold=0.3, bend=rng.uniform(0.1, 0.5))
    elif kind == 'palm':
        st = _m_plain('Decor palm stem', '#7a8050', 0.6); lf = _m_leaf('Decor leaf palm', '#5c7a44', '#8a9c58', trans=0.22, rough=0.5, rib=0.5); n = 3
        for i in range(n):
            phi = TAU * i / n + rng.uniform(-0.3, 0.3) + 0.6; L = s * (0.32, 0.24, 0.18)[i]; lean = (0.10, 0.34, 0.50)[i]
            pts = _stem_curve(rng, mouth, r_open, L, lean, phi, droop=0.1, n=10); m = len(pts); b.tube(pts, [0.0032 * s * (1 - 0.35 * j / (m - 1)) for j in range(m)], st, seg=6)
            tg, a1, a2 = _frame_at(pts, m - 1); out = Vector((math.cos(phi), math.sin(phi), 0)); nrm = (out * 0.6 + Vector((0, 0, 0.55)) - tg * 0.2).normalized(); nrm = (nrm - tg * nrm.dot(tg)).normalized(); side = tg.cross(nrm)
            R = s * (0.20, 0.17, 0.15)[i]; N = 17; hub = pts[-1]
            for k in range(N):
                a = math.radians(-112 + 224 * k / (N - 1)); d = (tg * math.cos(a) + side * math.sin(a)); ln = R * (0.70 + 0.30 * math.cos(a * 0.8)) * rng.uniform(0.93, 1.05)
                b.leaf(hub, d, nrm + d * 0.25, ln, R * 0.165, lf, shape=((0.0, 0.0), (0.22, 0.62), (0.55, 1.0), (0.82, 0.55), (1.0, 0.0)), fold=0.55, bend=rng.uniform(0.02, 0.12))

# ================================================================================================ vases
_VASE = {  # outer wall control points (r / H, z / H), foot to lip
    'ceramic': [(0.150, 0.0), (0.160, 0.014), (0.216, 0.14), (0.262, 0.34), (0.236, 0.56), (0.152, 0.74), (0.092, 0.865), (0.098, 0.95), (0.120, 1.0)],
    'lota': [(0.190, 0.0), (0.205, 0.016), (0.330, 0.17), (0.395, 0.39), (0.350, 0.60), (0.225, 0.76), (0.205, 0.84), (0.255, 0.95), (0.300, 1.0)],
    'surahi': [(0.150, 0.0), (0.160, 0.014), (0.255, 0.13), (0.300, 0.27), (0.262, 0.42), (0.130, 0.56), (0.074, 0.68), (0.062, 0.84), (0.078, 0.95), (0.108, 1.0)],
    'terracotta': [(0.140, 0.0), (0.150, 0.014), (0.240, 0.16), (0.300, 0.40), (0.262, 0.62), (0.152, 0.78), (0.122, 0.865), (0.140, 0.95), (0.168, 1.0)]}
def _vessel(b, pts, H, m, seg=40, t=None, inner_to=0.3, wobble=0.0, rng=None):
    """thrown vessel from outer control points (r/H, z/H): foot, wall, rounded lip and the inside down to inner_to x H -> (mouth radius, narrowest inner radius)"""
    t = t or max(0.0025, 0.012 * H); out = _cr([(r * H, z * H) for r, z in pts], 5); r0 = out[0][0]
    inner = [(max(r - t, r * 0.3), z) for r, z in out[::-1][::2] if z >= inner_to * H]; rt, zt = out[-1]
    prof = [(0.0, 0.004 * H), (r0 * 0.78, 0.004 * H), (r0 * 0.84, 0.0), (r0 * 0.97, 0.0)] + out + [(rt - t * 0.5, zt + t * 0.38)] + [(max(r, 0.001), z + 0) for r, z in inner] + [(0.0, inner[-1][1])]
    rows = b.lathe(prof, m, seg=seg)
    if wobble > 0:
        rng = rng or random.Random(1); p1, p2, lean = rng.uniform(0, TAU), rng.uniform(0, TAU), (rng.uniform(-1, 1) * wobble * 0.5, rng.uniform(-1, 1) * wobble * 0.5)
        for row in rows:
            for v in row:
                a = math.atan2(v.co.y, v.co.x); k = 1 + wobble * (math.sin(2 * a + p1 + 3 * v.co.z / H) + 0.5 * math.sin(3 * a + p2 - 5 * v.co.z / H)); v.co.x = v.co.x * k + lean[0] * v.co.z; v.co.y = v.co.y * k + lean[1] * v.co.z
    return rt, min(r for r, z in inner)
def _bead(b, r, z, tr, m, seg=40):
    """thin ring moulding (torus) around a lathe-turned piece"""
    b.lathe([(r + tr * math.cos(a), z + tr * math.sin(a)) for a in (math.radians(-90 + 60 * i) for i in range(7))], m, seg=seg)
def make_vase(name, height=0.3, style='ceramic', color='#2a6a6c', stems=None):
    """Vase standing on z=0. style: 'ceramic' (reactive speckled glaze in `color`), 'brass' (aged brass lota, or a long-necked surahi when stems are tall),
    'terracotta' (matte hand-thrown, slightly out of true; `color` is ignored). height = height of the vessel itself.
    stems: None | 'pampas' (plumes ~2 x height above the rim) | 'eucalyptus' | 'marigold' (tight posy) | 'palm' (three fan leaves). root['dims'] includes the stems."""
    H = float(height); rng = random.Random(_seed('vase', name, style, stems)); b = _B()
    if style == 'brass':
        shape = 'lota' if stems in (None, 'marigold') else 'surahi'; br = _m_brass('aged'); rt, rn = _vessel(b, _VASE[shape], H, br)
        cp = _cr([(r * H, z * H) for r, z in _VASE[shape]], 5)
        for zf in ((0.70, 0.74, 0.90) if shape == 'lota' else (0.50, 0.535, 0.90)):
            r = min(cp, key=lambda q: abs(q[1] - zf * H))[0]; _bead(b, r, zf * H, 0.0045 * H, br)
    elif style == 'terracotta': rt, rn = _vessel(b, _VASE['terracotta'], H, _m_terracotta('plain'), t=max(0.004, 0.02 * H), wobble=0.012, rng=rng)
    else: rt, rn = _vessel(b, _VASE['ceramic'], H, _m_ceramic(color))
    objs = [b.obj(name + ' vase')]
    if stems:
        sb = _B(); _add_stems(sb, stems, (0.0, 0.0, H), rn, H, rng); objs.append(sb.obj(name + ' stems', angle=60))
    lo, hi = _bounds(objs); return _root(name, objs, (max(hi.x - lo.x, 0.01), max(hi.y - lo.y, 0.01), hi.z), vase_h=H, mouth_r=float(rn))
def _bounds(objs):
    xs = [v.co for o in objs for v in o.data.vertices]
    return Vector((min(c.x for c in xs), min(c.y for c in xs), min(c.z for c in xs))), Vector((max(c.x for c in xs), max(c.y for c in xs), max(c.z for c in xs)))
# ================================================================================================ urli
def _diya(b, centre, r, yaw, rng, lit=True):
    """hand-pinched terracotta oil lamp: shallow bowl with a spout, oil, cotton wick and flame -> flame position"""
    tc = _m_terracotta('diya'); h = 0.58 * r; M = Matrix.Translation(centre) @ Matrix.Rotation(yaw, 4, 'Z')
    def put(prof, m, seg=20):
        for row in b.lathe(prof, m, seg=seg):
            for v in row:
                a = math.atan2(v.co.y, v.co.x); wgt = math.exp(-(a / 0.50) ** 2) * max(0.0, v.co.z / h) ** 1.2; v.co.x *= 1 + 0.42 * wgt; v.co.y *= 1 - 0.55 * wgt; v.co = M @ v.co
    put([(0, 0), (0.50 * r, 0), (0.80 * r, 0.14 * r), (0.97 * r, 0.40 * r), (1.0 * r, h), (0.93 * r, h), (0.88 * r, 0.42 * r), (0.62 * r, 0.20 * r), (0, 0.16 * r)], tc)
    put([(0.86 * r, 0.37 * r), (0.5 * r, 0.37 * r), (0, 0.37 * r)], mat('Decor lamp oil', (0.30, 0.13, 0.015), rough=0.04))
    b.tube([M @ Vector((0.40 * r, 0, 0.36 * r)), M @ Vector((0.85 * r, 0.0, 0.50 * r)), M @ Vector((1.20 * r, 0, 0.66 * r))], 0.07 * r, _m_plain('Decor cotton wick', '#e9e1cf', 0.9), seg=6)
    return _flame(b, tuple(M @ Vector((1.22 * r, 0, 0.66 * r))), h=max(0.012, 0.55 * r), rng=rng) if lit else tuple(M @ Vector((1.2 * r, 0, 0.7 * r)))
def make_urli(name, radius=0.22):
    """Traditional brass urli (wide shallow bowl with an everted rim, bead mouldings, ring handles on the X axis, three small feet), filled with dark still water,
    floating marigold heads, rose petals and 2-3 lit terracotta diyas. radius = rim radius. root['bulb'] = point just above the flames."""
    R = float(radius); rng = random.Random(_seed('urli', name)); b = _B(); br = _m_brass('aged'); K = lambda pts: [(r * R, z * R) for r, z in pts]
    prof = [(0.0, 0.060 * R)] + _runs(K([(0.44, 0.060), (0.62, 0.078), (0.81, 0.165), (0.905, 0.285), (0.875, 0.375), (0.80, 0.425)]), K([(0.80, 0.425), (0.87, 0.458), (0.965, 0.477), (1.0, 0.486)]),
                                      K([(1.0, 0.486), (1.006, 0.497), (0.998, 0.509), (0.97, 0.512)]), K([(0.97, 0.512), (0.86, 0.494), (0.775, 0.452), (0.762, 0.42)]),
                                      K([(0.762, 0.42), (0.835, 0.37), (0.868, 0.285), (0.775, 0.172), (0.58, 0.102), (0.30, 0.086)]), n=4) + [(0.0, 0.084 * R)]
    b.lathe(prof, br, seg=64); _bead(b, 0.908 * R, 0.285 * R, 0.0085 * R, br, seg=64); _bead(b, 0.806 * R, 0.428 * R, 0.0075 * R, br, seg=64)
    for i in range(3):        # feet
        a = math.radians(90 + 120 * i); b.lathe(K([(0, 0), (0.05, 0), (0.078, 0.018), (0.088, 0.046), (0.062, 0.072), (0, 0.078)]), br, seg=14, M=Matrix.Translation((0.5 * R * math.cos(a), 0.5 * R * math.sin(a), 0)))
    for sx in (1, -1):        # lugs with hanging ring handles
        q = 0.022 * R; b.lathe([(0, -q), (q * 0.7, -q * 0.7), (q, 0), (q * 0.7, q * 0.7), (0, q)], br, seg=10, M=Matrix.Translation((sx * 0.868 * R, 0, 0.395 * R)))
        rr = 0.085 * R; cx, cz = sx * (0.905 * R + 0.02 * R), 0.395 * R - rr * 0.93
        b.tube([(cx + sx * 0.012 * R * math.cos(a_ + math.pi / 2) , rr * math.sin(a_), cz + rr * math.cos(a_)) for a_ in (TAU * j / 20 for j in range(21))], 0.011 * R, br, seg=8, caps=False)
    zw = 0.405 * R; b.lathe([(0.80 * R, zw), (0.4 * R, zw), (0, zw)], _m_water(), seg=48)
    f = _B(); placed = []; rw = 0.74 * R
    nd = 3 if R >= 0.15 else 2; rd = min(0.030, 0.150 * R); a0 = rng.uniform(0, TAU); bulbs = []
    for i in range(nd):
        a = a0 + TAU * i / nd + rng.uniform(-0.25, 0.25); rad = rw * rng.uniform(0.42, 0.56); x, y = rad * math.cos(a), rad * math.sin(a); placed.append((x, y, rd * 1.25))
        bulbs.append(_diya(f, (x, y, zw - rd * 0.14), rd, a + math.pi + rng.uniform(-0.8, 0.8), rng))
    rm = min(0.027, 0.150 * R); n_m = 0
    for _ in range(300):
        if n_m >= max(3, int(round(6.5 * (R / 0.22) ** 1.2))): break
        a, rad = rng.uniform(0, TAU), rw * math.sqrt(rng.random()) * 0.93; x, y = rad * math.cos(a), rad * math.sin(a); r_ = rm * rng.uniform(0.85, 1.1)
        if rad + r_ > rw or any(math.hypot(x - px, y - py) < r_ + pr for px, py, pr in placed): continue
        placed.append((x, y, r_)); n_m += 1; tilt = Vector((rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), 1)).normalized(); _marigold(f, (x, y, zw + r_ * 0.22), tilt, r_, rng, yellow=(n_m % 3 == 0), calyx=False)
    rose = _m_petal('Decor rose petal', '#e7a2b0', '#a3163c', trans=0.25, rough=0.5, sheen=0.4); n_p = 0
    for _ in range(400):
        if n_p >= int(round(15 * (R / 0.22) ** 1.5)) + 3: break
        a, rad = rng.uniform(0, TAU), rw * math.sqrt(rng.random()); x, y = rad * math.cos(a), rad * math.sin(a); r_ = 0.011
        if rad + r_ > rw or any(math.hypot(x - px, y - py) < r_ * 0.8 + pr for px, py, pr in placed): continue
        placed.append((x, y, r_ * 0.6)); n_p += 1; ph = rng.uniform(0, TAU); d = Vector((math.cos(ph), math.sin(ph), rng.uniform(-0.05, 0.12)))
        f.leaf((x - d.x * 0.011, y - d.y * 0.011, zw + 0.0012), d, (0, 0, 1), rng.uniform(0.019, 0.026), rng.uniform(0.017, 0.023), rose, shape=((0.0, 0.25), (0.3, 0.86), (0.66, 1.0), (1.0, 0.5)), fold=rng.uniform(0.2, 0.45), bend=rng.uniform(-0.28, -0.08))
    objs = [b.obj(name + ' bowl'), f.obj(name + ' floats', angle=60)]; lo, hi = _bounds(objs); bz = max(p[2] for p in bulbs) + 0.02
    return _root(name, objs, (hi.x - lo.x, hi.y - lo.y, hi.z), bulb=(0.0, 0.0, float(bz)), water_z=float(zw))

# ================================================================================================ planters
def _soil(b, r, z, rng, ring=None, seg=24):
    """lumpy potting soil of radius r, its surface at height z"""
    rows = b.lathe([(r, z - 0.005), (r * 0.86, z), (r * 0.6, z + 0.002), (r * 0.3, z + 0.003), (0, z + 0.003)], _m_soil(), seg=seg, ring=ring)
    for row in rows[1:]:
        for v in row: v.co.z += rng.uniform(-0.004, 0.004)
def _m_seagrass(color=None):
    """coiled seagrass rope: stacked coils with a twisted-strand relief, straw tones varying from coil to coil; `color` = dip-dyed lower part"""
    name = 'Decor seagrass' + (' ' + _hexkey(color) if color else ''); m = bpy.data.materials.get(name)
    if m: return m
    m, nt, p = _new(name); L = nt.links.new; ob = _uvw(nt); z = _sep(nt, ob, 'Z'); pitch = 0.0105
    zz = _math(nt, 'DIVIDE', z, pitch); row = _math(nt, 'FLOOR', zz); fz = _math(nt, 'FRACT', zz); ang = _math(nt, 'ARCTAN2', _sep(nt, ob, 'Y'), _sep(nt, ob, 'X'))
    alt = _math(nt, 'MULTIPLY_ADD', _math(nt, 'MODULO', row, 2.0), 2.0, -1.0); coil = _math(nt, 'SINE', _math(nt, 'MULTIPLY', fz, math.pi))
    tw = _math(nt, 'SINE', _math(nt, 'ADD', _math(nt, 'MULTIPLY', ang, 140.0), _math(nt, 'MULTIPLY', _math(nt, 'MULTIPLY', fz, alt), 5.0)))
    hgt = _math(nt, 'MULTIPLY', coil, _math(nt, 'MULTIPLY_ADD', tw, 0.22, 0.78))
    wn = _N(nt, 'TexWhiteNoise', _noise_dimensions='1D'); L(row, wn.inputs['W']); cl = _noise(nt, ob, 30.0, 3.0)
    c = _ramp(nt, _math(nt, 'MULTIPLY_ADD', cl, 0.5, _math(nt, 'MULTIPLY', wn.outputs['Value'], 0.5)), [(0.2, col('#a07c44')), (0.5, col('#c6a468')), (0.85, col('#d8c48e'))])
    c = _mixc(nt, _math(nt, 'MULTIPLY_ADD', hgt, -0.55, 0.55, clamp=True), c, tuple(v * 0.35 for v in col('#a07c44')))
    if color:
        v = _sep(nt, _uvw(nt, 'UV'), 'Y'); dip = _math(nt, 'SMOOTHSTEP', 0.46, 0.42, _math(nt, 'ADD', v, _math(nt, 'MULTIPLY', _noise(nt, ob, 9.0, 2.0), 0.03)))
        c = _mixc(nt, _math(nt, 'MULTIPLY', dip, _math(nt, 'MULTIPLY_ADD', hgt, 0.25, 0.72)), c, col(color))
    L(c, p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.78; p.inputs['Specular IOR Level'].default_value = 0.3
    L(_bump(nt, hgt, 0.9, 0.0030, _bump(nt, _noise(nt, ob, 700.0, 2.0), 0.2, 0.0004)), p.inputs['Normal']); return m
def _m_concrete(color=None):
    name = 'Decor concrete' + (' ' + _hexkey(color) if color else ''); m = bpy.data.materials.get(name)
    if m: return m
    base = col(color) if color else col('#a9a59b'); m, nt, p = _new(name); L = nt.links.new; ob = _uvw(nt); cl = _noise(nt, ob, 11.0, 5.0, 0.65, 0.3)
    c = _ramp(nt, cl, [(0.25, tuple(v * 0.70 for v in base)), (0.5, base), (0.8, tuple(min(1, v * 1.15 + 0.01) for v in base))])
    vo = _N(nt, 'TexVoronoi', Scale=260.0, Randomness=1.0); L(ob, vo.inputs['Vector']); pit = _math(nt, 'MULTIPLY', _math(nt, 'LESS_THAN', vo.outputs['Distance'], 0.22), _math(nt, 'GREATER_THAN', _noise(nt, ob, 45.0, 2.0), 0.56))
    L(_mixc(nt, _math(nt, 'MULTIPLY', pit, 0.6), c, tuple(v * 0.35 for v in base)), p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.86; p.inputs['Specular IOR Level'].default_value = 0.3
    L(_bump(nt, pit, -0.5, 0.0012, _bump(nt, _noise(nt, ob, 420.0, 3.0), 0.25, 0.0005)), p.inputs['Normal']); return m
def make_planter(name, radius=0.2, height=0.35, style='terracotta', color=None):
    """Plant pot standing on z=0, with potting soil 3 cm below the rim. radius = largest outer radius, height = rim height.
    'terracotta' (aged clay pot with a rim band on a saucer; `color` paints the rim band), 'ceramic' (reactive glaze in `color`, default deep teal), 'brass' (hammered cachepot),
    'basket' (coiled seagrass belly basket with two ear handles; `color` = dip-dyed lower half), 'concrete' (fluted, thick-walled; `color` = pigment).
    root['soil_z'] = height of the soil surface, root['soil_r'] = radius of the soil disc (put the plant's root ball there)."""
    R, H = float(radius), float(height); rng = random.Random(_seed('planter', name, style)); b = _B(); soil_z = H - 0.03
    if style == 'ceramic':
        gl = _m_ceramic(color or PAL['teal']); t = max(0.006, 0.04 * R); rb = 0.80 * R; cr = min(0.03, 0.15 * R); ri = rb + (R - rb) * soil_z / H - t
        b.lathe([(0.0, 0.0)] + _runs([(rb - cr, 0.0), (rb - cr * 0.3, cr * 0.3), (rb, cr)], [(rb, cr), (R, H - 0.006)], [(R, H - 0.006), (R - t * 0.15, H - 0.0015), (R - t * 0.5, H), (R - t * 0.85, H - 0.0015), (R - t, H - 0.006)],
                                     [(R - t, H - 0.006), (ri, soil_z - 0.012)], n=4), gl, seg=56)
    elif style == 'brass':
        br = _m_brass('hammered'); ri = 0.905 * R
        b.lathe([(0.0, 0.0)] + _runs([(0.64 * R, 0.0), (0.69 * R, 0.005)], [(0.69 * R, 0.005), (0.90 * R, 0.22 * H), (1.0 * R, 0.52 * H), (0.95 * R, 0.82 * H), (0.915 * R, H - 0.022)],
                                     [(0.915 * R, H - 0.022), (0.915 * R + 0.007, H - 0.019), (0.915 * R + 0.010, H - 0.011), (0.915 * R + 0.007, H - 0.003), (0.915 * R, H), (0.915 * R - 0.006, H - 0.004), (0.915 * R - 0.008, H - 0.012)],
                                     [(0.915 * R - 0.008, H - 0.012), (ri, soil_z - 0.012)], n=4), br, seg=56)
        _bead(b, 0.905 * R, 0.80 * H, 0.004, _m_brass('aged'), seg=56)
    elif style == 'basket':
        sg = _m_seagrass(color); t = 0.011; body = _cr([(0.60 * R, 0.004), (0.86 * R, 0.14 * H), (1.0 * R, 0.40 * H), (0.93 * R, 0.66 * H), (0.775 * R, 0.90 * H), (0.76 * R, H - 0.006)], 6); ri = 0.775 * R - t
        b.lathe([(0.0, 0.0), (0.55 * R, 0.0)] + body + [(0.76 * R - t * 0.25, H - 0.001), (0.76 * R - t * 0.75, H - 0.001), (0.76 * R - t, H - 0.006), (ri, soil_z - 0.012)], sg, seg=56, vspan=(0.0, H))
        rope = _m_seagrass(None)
        for sx in (1, -1):
            pts = _bez((sx * 0.80 * R, 0, 0.80 * H), (sx * (0.80 * R + 0.05), 0, 0.81 * H), (sx * (0.76 * R + 0.055), 0, 0.95 * H), (sx * 0.765 * R, 0, 0.935 * H), 10); b.tube(pts, 0.0065, rope, seg=8)
    elif style == 'concrete':
        cm = _m_concrete(color); t = max(0.012, 0.075 * R); rb = 0.80 * R; rz = lambda z: rb + (R - rb) * z / H; z0, z1 = 0.055 * H, 0.925 * H; nfl = 24; k = 6
        flut = [((1 - 0.075 * abs(math.sin(nfl * a / 2))) * math.cos(a), (1 - 0.075 * abs(math.sin(nfl * a / 2))) * math.sin(a)) for a in (TAU * i / (nfl * k) for i in range(nfl * k))]
        b.lathe([(rz(z0), z0), (rz(z1), z1)], cm, ring=flut, vspan=(0.0, H)); ri = rz(soil_z) - t
        b.lathe([(0.0, 0.0), (rb - 0.004, 0.0), (rb + 0.002, 0.005), (rz(z0) + 0.003, z0 - 0.003), (rz(z0) + 0.001, z0), (rz(z0) - 0.03, z0)], cm, seg=56, vspan=(0.0, H))
        b.lathe([(rz(z1) - 0.03, z1), (rz(z1) + 0.001, z1), (rz(z1) + 0.003, z1 + 0.003), (R, H - 0.004), (R - 0.004, H), (R - t + 0.004, H), (R - t, H - 0.004), (ri, soil_z - 0.012)], cm, seg=56, vspan=(0.0, H))
    else:
        tc = _m_terracotta('aged'); bandm = _m_paint(color, rough=0.7) if color else tc; t = max(0.007, 0.055 * R); sh = min(0.028, 0.085 * H); rs = 0.80 * R
        b.lathe([(0, 0), (rs * 0.84, 0), (rs * 0.90, 0.003), (rs, sh - 0.003), (rs, sh), (rs - t * 0.6, sh), (rs * 0.86, 0.009), (0, 0.009)], tc, seg=48, vspan=(0.0, H))      # saucer
        zp = 0.009; rb = 0.62 * R; band = 0.17 * H; rn = 0.90 * R; ri = R - t - 0.004
        prof = [(0, zp), (rb - 0.004, zp), (rb, zp + 0.004), (rn, H - band), (R - 0.003, H - band), (R, H - band + 0.003), (R, H - 0.003), (R - 0.003, H), (R - t + 0.002, H), (R - t, H - 0.003), (ri, soil_z - 0.012)]
        b.lathe(prof, [tc, tc, tc, bandm, bandm, bandm, bandm, bandm, tc, tc], seg=56, vspan=(0.0, H))
    _soil(b, ri + 0.002, soil_z, rng); o = b.obj(name + ' pot'); lo, hi = _bounds([o])
    return _root(name, [o], (hi.x - lo.x, hi.y - lo.y, H), soil_z=float(soil_z), soil_r=float(ri))
# ================================================================================================ books
_BOOK_CLOTH = ('#1f5257', '#2b3f63', '#c17a58', '#cb9a3f', '#8f9c7c', '#7a2e3a', '#e6dcc4', '#dcb5a3', '#3a2a22', '#2a6a6c', '#56634c', '#a4472f')
def _m_cloth(color):
    """book cloth (buckram) with a soft sheen"""
    name = 'Decor book cloth ' + _hexkey(color); m = bpy.data.materials.get(name)
    if m: return m
    c = col(color); m, nt, p = _new(name); L = nt.links.new; ob = _uvw(nt); cl = _noise(nt, ob, 14.0, 4.0, 0.6)
    L(_ramp(nt, cl, [(0.25, tuple(x * 0.78 for x in c)), (0.6, c), (0.9, tuple(min(1.0, x * 1.12 + 0.012) for x in c))]), p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.8; p.inputs['Sheen Weight'].default_value = 0.3; p.inputs['Sheen Roughness'].default_value = 0.4; p.inputs['Specular IOR Level'].default_value = 0.3
    L(_bump(nt, _noise(nt, ob, 1100.0, 2.0), 0.25, 0.0003), p.inputs['Normal']); return m
def _m_pages():
    """edges of a page block: fine striations across the thickness"""
    m = bpy.data.materials.get('Decor book pages')
    if m: return m
    m, nt, p = _new('Decor book pages'); L = nt.links.new; ob = _uvw(nt); st = _noise(nt, ob, 1.0, 2.0, 0.6, 0.0, stretch=(5.0, 5.0, 2400.0))
    L(_ramp(nt, st, [(0.30, col('#c9bb9a')), (0.55, col('#e6dcc2')), (0.80, col('#f3ebd6'))]), p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.85
    L(_bump(nt, st, 0.5, 0.0004), p.inputs['Normal']); return m
def _book(b, L, D, T, z0, yaw, off, cloth, label, gilt, pages, flip=False):
    """one hardback lying flat: length L along X with the rounded spine towards -Y, depth D, thickness T, underside at z0"""
    M = Matrix.Translation((off[0], off[1], z0)) @ Matrix.Rotation(yaw + (math.pi if flip else 0.0), 4, 'Z') @ Matrix.Translation((-L / 2, -D / 2, 0.0))
    tb = 0.0026; sb = min(0.004, T * 0.16); e = 0.0007; ov = 0.0035; gr = min(0.0013, T * 0.05)
    arc = [(sb * (2 * i / 6 - 1) ** 2, T * i / 6) for i in range(7)]
    prof = [(D, tb - e), (D, e), (D - e, 0.0), (0.0135, 0.0), (0.0105, gr), (0.0075, 0.0)] + arc + [(0.0075, T), (0.0105, T - gr), (0.0135, T), (D - e, T), (D, T - e), (D, T - tb + e), (D - e, T - tb), (0.0066, T - tb), (0.0066, tb), (D - e, tb)]
    g1 = 0.085 * L; gw = 0.0035; la, lb = 0.27 * L, 0.56 * L; xs = [0.0, g1, g1 + gw, L - g1 - gw, L - g1, L] + ([la - 0.0025, la, lb, lb + 0.0025] if label is not None else []); xs.sort()
    def smat(x):
        if g1 < x < g1 + gw or L - g1 - gw < x < L - g1: return gilt
        if label is not None and la < x < lb: return label
        if label is not None and (la - 0.0025 < x < la or lb < x < lb + 0.0025): return gilt
        return cloth
    k = len(prof); rings = [[b.v((x, y, z), M) for y, z in prof] for x in xs]; new = []
    for i in range(len(xs) - 1):
        sm = smat(0.5 * (xs[i] + xs[i + 1]))
        for j in range(k):
            j2 = (j + 1) % k; new.append(b.face((rings[i][j], rings[i + 1][j], rings[i + 1][j2], rings[i][j2]), sm if 6 <= j < 12 else cloth))
    new.append(b.face(rings[0][::-1], cloth, smooth_=False)); new.append(b.face(rings[-1], cloth, smooth_=False))
    bmesh.ops.recalc_face_normals(b.bm, faces=[f for f in new if f is not None])
    x0, x1, y0, y1, za, zb = ov, L - ov, 0.0068, D - ov, tb + 0.0002, T - tb - 0.0002
    vs = [b.v((x, y, z), M) for z in (za, zb) for (x, y) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    for q in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): b.face([vs[i] for i in q], pages, smooth_=False)
def make_books(name, count=4, width=0.24):
    """Neat stack of `count` cloth-bound hardbacks lying flat, the biggest at the bottom, each a little rotated and offset. Spines (gilt bands, some with a title label) face
    the room (-Y); in stacks of 3 or more one book is turned round so that its page block shows. width = length of the largest book (its depth is ~0.72 x width).
    Cloth colours are drawn from the project palette, seeded by the name."""
    n = max(1, int(count)); rng = random.Random(_seed('books', name, n)); b = _B(); s = float(width) / 0.24; gilt = _m_brass('bright'); pages = _m_pages()
    cols = rng.sample(_BOOK_CLOTH, min(n, len(_BOOK_CLOTH)))
    while len(cols) < n: cols.append(rng.choice(_BOOK_CLOTH))
    Ls = sorted((float(width) * (1.0 if i == 0 else rng.uniform(0.76, 0.97)) for i in range(n)), reverse=True); flip = rng.randrange(1, n) if n >= 3 else -1; z = 0.0
    for i in range(n):
        L = Ls[i]; D = L * rng.uniform(0.68, 0.75); T = math.sqrt(s) * rng.uniform(0.022, 0.042); c = cols[i]; lab = None
        yaw = math.radians(rng.uniform(-2.0, 2.0) if i == 0 else rng.uniform(-8.0, 8.0)); off = (0.0, 0.0) if i == 0 else (rng.uniform(-0.008, 0.008) * s, rng.uniform(-0.006, 0.008) * s)
        if rng.random() < 0.7:
            lc = '#2a1a14' if _lum(c) > 0.2 else rng.choice(('#7a2e3a', '#e6dcc4', '#15120f')); lab = _m_plain('Decor book label ' + _hexkey(lc), lc, 0.5)
        _book(b, L, D, T, z, yaw, off, _m_cloth(c), lab, gilt, pages, flip=(i == flip)); z += T + 0.0003
    o = b.obj(name + ' books', angle=40); lo, hi = _bounds([o]); return _root(name, [o], (hi.x - lo.x, hi.y - lo.y, hi.z))

# ================================================================================================ candle
def make_candle(name, height=0.25):
    """Turned aged-brass candlestick (domed foot, knop and baluster stem, drip pan, socket) with an ivory taper candle, wax drips and a small flame.
    height = top of the candle; the flame rises ~3 cm above it. root['bulb'] = centre of the flame."""
    H = float(height); s = H / 0.25; rng = random.Random(_seed('candle', name)); b = _B(); br = _m_brass('aged'); K = lambda pts: [(r * s, z * s) for r, z in pts]
    prof = [(0.0, 0.0)] + _runs(K([(0.040, 0.0), (0.0425, 0.0025), (0.042, 0.006)]), K([(0.042, 0.006), (0.0385, 0.0085), (0.030, 0.0125), (0.019, 0.019), (0.0115, 0.025), (0.0085, 0.032)]),
                                K([(0.0085, 0.032), (0.012, 0.037), (0.015, 0.043), (0.012, 0.049), (0.008, 0.053)]), K([(0.008, 0.053), (0.0072, 0.064), (0.0088, 0.076), (0.0112, 0.085), (0.0088, 0.092), (0.007, 0.096)]),
                                K([(0.007, 0.096), (0.010, 0.099), (0.0255, 0.102), (0.0285, 0.1045)]), K([(0.0285, 0.1045), (0.028, 0.1068), (0.015, 0.1055)]),
                                K([(0.015, 0.1055), (0.0132, 0.108), (0.0138, 0.125)]), K([(0.0138, 0.125), (0.014, 0.1272), (0.0128, 0.128), (0.0118, 0.1268)]), K([(0.0118, 0.1268), (0.0116, 0.113)]), n=3) + [(0.0, 0.113 * s)]
    b.lathe(prof, br, seg=40); z0 = 0.113 * s; r0, r1 = 0.0108 * s, 0.0086 * s; e = 0.0015 * s; wax = _m_wax(True)
    b.lathe([(0.0, z0), (r0, z0), (r1, H - e), (r1 - e * 0.4, H - e * 0.3), (r1 * 0.6, H), (r1 * 0.3, H - 0.0010 * s), (0.0, H - 0.0018 * s)], wax, seg=20, vspan=(H - 0.075, H))
    for k in range(rng.randint(2, 3)):        # wax runs
        a = rng.uniform(0, TAU); ln = rng.uniform(0.012, 0.038) * s; pts = []; rads = []
        for i in range(6):
            t = i / 5; z = H - e - ln * t; r = r1 + (r0 - r1) * (H - z) / (H - z0) + 0.0005 * s; pts.append((r * math.cos(a), r * math.sin(a), z)); rads.append(0.0011 * s * (0.7 + 1.0 * t * t))
        b.tube(pts, rads, _m_wax(False), seg=6)
    bulb = _flame(b, (0.0, 0.0, H - 0.0018 * s), h=0.027 * min(1.5, max(0.8, s)), rng=rng); o = b.obj(name + ' candle'); lo, hi = _bounds([o])
    return _root(name, [o], (0.085 * s, 0.085 * s, hi.z), bulb=tuple(float(v) for v in bulb))

# ================================================================================================ lanterns
def _fret_image(kind):
    """pierced-brass masks for the lantern (white = metal, black = open): 'panel' = side with an ogee-arched window, jali spandrels and a pierced skirt; 'roof' = one facet of the dome"""
    path = os.path.join(GEN, f'fret_{kind}_v{_GEN_VERSION}.png')
    if not _regen(path): return path
    from PIL import Image, ImageDraw
    ss = 3
    if kind == 'panel':
        W, H = 240 * ss, 720 * ss; im = Image.new('L', (W, H), 255); d = ImageDraw.Draw(im); Y = lambda v: H * (1.0 - v); cx = W / 2
        hw = 0.37 * W; zb, zs, zt = 0.155, 0.56, 0.80; arch = _cr([(1.0, 0.0), (0.97, 0.30), (0.80, 0.58), (0.52, 0.76), (0.25, 0.87), (0.08, 0.95), (0.0, 1.0)], 8)
        d.polygon([(cx - hw, Y(zb)), (cx + hw, Y(zb))] + [(cx + hw * ax, Y(zs + (zt - zs) * az)) for ax, az in arch] + [(cx - hw * ax, Y(zs + (zt - zs) * az)) for ax, az in arch[::-1][1:]], fill=0)
        def halfw(v):                         # half-width of the window at height fraction v
            if v <= zs: return hw
            if v >= zt: return 0.0
            az = (v - zs) / (zt - zs)
            for (x0, z0), (x1, z1) in zip(arch, arch[1:]):
                if z0 <= az <= z1: return hw * (x0 + (x1 - x0) * (az - z0) / max(1e-9, z1 - z0))
            return 0.0
        for i in range(4):                    # skirt: a row of pierced diamonds
            x, y, r = W * (0.14 + 0.24 * i), Y(0.078), 0.062 * W; d.polygon([(x - r, y), (x, y - r * 1.55), (x + r, y), (x, y + r * 1.55)], fill=0)
        pitch = 0.118 * W; r = 0.036 * W; row = 0; v = 0.585
        while v < 0.955:                      # jali of round holes around the arch
            y = Y(v); n = 9; x0 = cx - (n - 1) / 2 * pitch + (pitch / 2 if row % 2 else 0)
            for i in range(n):
                x = x0 + i * pitch
                if abs(x - cx) + r < 0.455 * W and abs(x - cx) - r > max(halfw(v - 0.012), halfw(v + 0.012), halfw(v)) + 0.03 * W and not (v > zt - 0.02 and abs(x - cx) < 0.16 * W and v < 0.93):
                    d.ellipse([x - r, y - r, x + r, y + r], fill=0)
            row += 1; v += pitch * 0.866 / H
        x, y = cx, Y(0.872)                   # rosette over the point of the arch
        d.ellipse([x - 0.03 * W, y - 0.03 * W, x + 0.03 * W, y + 0.03 * W], fill=0)
        for i in range(6):
            a = TAU * i / 6 + math.pi / 6; px, py = x + 0.088 * W * math.cos(a), y + 0.088 * W * math.sin(a); d.ellipse([px - 0.03 * W, py - 0.03 * W, px + 0.03 * W, py + 0.03 * W], fill=0)
        out = im.resize((W // ss, H // ss), Image.Resampling.LANCZOS)
    else:
        W = H = 256 * ss; im = Image.new('L', (W, H), 255); d = ImageDraw.Draw(im)
        for v, n, r in ((0.15, 4, 0.062), (0.34, 3, 0.070), (0.54, 3, 0.064), (0.73, 2, 0.070)):
            for i in range(n):
                x = W * (0.5 + (i - (n - 1) / 2) * (0.76 / max(n, 3) + 0.03)); y = H * (1 - v); rr = r * W
                d.polygon([(x + rr * math.cos(a), y + rr * 0.9 * math.sin(a)) for a in (math.radians(20 + 140 * j / 10) for j in range(11))] + [(x - rr * 0.86, y - rr * 0.5), (x, y - rr * 2.0), (x + rr * 0.86, y - rr * 0.5)], fill=0)
        out = im.resize((W // ss, H // ss), Image.Resampling.LANCZOS)
    _save_png(out, path); return path
def _m_fret(path, tile_u=1.0):
    """pierced brass sheet: aged brass where the mask is white, open where it is black (single sheet, alpha)"""
    name = 'Decor fret ' + os.path.splitext(os.path.basename(path))[0]; m = bpy.data.materials.get(name)
    if m: return m
    m, nt, p = _new(name); L = nt.links.new; ob = _uvw(nt); p.inputs['Metallic'].default_value = 1.0; cloud = _noise(nt, ob, 22.0, 4.0, 0.6, 0.4)
    L(_ramp(nt, cloud, [(0.16, (0.40, 0.25, 0.085)), (0.48, (0.68, 0.46, 0.16)), (0.86, (0.83, 0.60, 0.24))]), p.inputs['Base Color']); L(_math(nt, 'MULTIPLY_ADD', cloud, -0.24, 0.42, clamp=True), p.inputs['Roughness'])
    mp = _N(nt, 'Mapping'); mp.inputs['Scale'].default_value = (tile_u, 1.0, 1.0); L(_uvw(nt, 'UV'), mp.inputs['Vector']); t = _N(nt, 'TexImage'); t.image = _img(path, 'Non-Color'); L(mp.outputs[0], t.inputs[0])
    L(t.outputs['Color'], p.inputs['Alpha']); L(_bump(nt, t.outputs['Color'], 0.4, 0.0008, _bump(nt, _noise(nt, ob, 190.0, 2.0), 0.06, 0.0004)), p.inputs['Normal']); return m
def _m_rope():
    """twisted jute rope for tubes (UV: u around, v along)"""
    m = bpy.data.materials.get('Decor jute rope')
    if m: return m
    m, nt, p = _new('Decor jute rope'); L = nt.links.new; uv = _uvw(nt, 'UV'); ob = _uvw(nt)
    tw = _math(nt, 'SINE', _math(nt, 'ADD', _math(nt, 'MULTIPLY', _sep(nt, uv, 'X'), TAU * 3), _math(nt, 'MULTIPLY', _sep(nt, uv, 'Y'), 200.0))); h = _math(nt, 'MULTIPLY_ADD', tw, 0.5, 0.5)
    c = _mixc(nt, h, tuple(x * 0.42 for x in col('#b08a52')), col('#cdab72')); c = _mixc(nt, _math(nt, 'MULTIPLY', _noise(nt, ob, 300.0, 2.0), 0.35), c, col('#8a6a3c'))
    L(c, p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.88; p.inputs['Specular IOR Level'].default_value = 0.25
    L(_bump(nt, h, 0.8, 0.0016, _bump(nt, _noise(nt, ob, 900.0, 2.0), 0.3, 0.0003)), p.inputs['Normal']); return m
def make_lantern(name, height=0.42, style='brass'):
    """Floor / table lantern with a lit pillar candle inside. height = overall height including the handle.
    'brass': hexagonal Moroccan / Indian lantern - ball feet, moulded base, six glazed sides behind pierced brass panels with ogee-arched windows, pierced ogee dome,
    finial with a ring.  'wood': square light-oak frame lantern with four glass panes, a brass vent cap and a jute rope handle.
    root['bulb'] = centre of the candle flame (the flame does not light the scene: see add_glow)."""
    H = float(height); q = H / 0.42; rng = random.Random(_seed('lantern', name, style)); b = _B(); g = _B(); br = _m_brass('aged'); gl = _m_glass()
    if style == 'wood':
        wd = _m_wood('oak'); wdx = _m_wood('oak', along='X'); W2 = 0.20 * H; zb = 0.050 * H; zt0 = 0.690 * H; zt1 = 0.740 * H; pw = 0.024 * H; pc = W2 - pw - 0.008 * H; sq = _rsquare(k=3, rho=0.07); e = 0.002 * q
        for z0, z1 in ((0.0, zb), (zt0, zt1)): b.lathe([(0.0, z0), (W2 - e, z0), (W2, z0 + e), (W2, z1 - e), (W2 - e, z1), (0.0, z1)], wdx, ring=sq)
        for sx in (1, -1):
            for sy in (1, -1): b.lathe([(0.0, zb), (pw, zb), (pw, zt0), (0.0, zt0)], wd, ring=_rsquare(k=2, rho=0.16), M=Matrix.Translation((sx * pc, sy * pc, 0.0)))
        cs = [(-pc, -pc), (pc, -pc), (pc, pc), (-pc, pc)]
        for k in range(4): (x0, y0), (x1, y1) = cs[k], cs[(k + 1) % 4]; g.face([g.v((x0, y0, zb)), g.v((x1, y1, zb)), g.v((x1, y1, zt0)), g.v((x0, y0, zt0))], gl, smooth_=False)
        b.lathe(_runs([(0.086 * H, zt1 - 0.001), (0.086 * H, zt1 + 0.004 * H)], [(0.086 * H, zt1 + 0.004 * H), (0.070 * H, zt1 + 0.016 * H), (0.036 * H, zt1 + 0.026 * H), (0.012 * H, zt1 + 0.030 * H)],
                      [(0.012 * H, zt1 + 0.030 * H), (0.015 * H, zt1 + 0.040 * H), (0.008 * H, zt1 + 0.050 * H), (0.0, zt1 + 0.052 * H)], n=3), br, seg=32)
        rr = 0.0062 * q; a = W2 - 0.034 * H; zc = (4 * (H - rr) - zt1) / 3
        b.tube(_bez((-a, 0, zt1 - 0.004), (-a, 0, zc), (a, 0, zc), (a, 0, zt1 - 0.004), 28), rr, _m_rope(), seg=8, caps=False)
        for sx in (1, -1): b.lathe([(rr * 0.9, -0.001), (rr * 1.7, 0.0), (rr * 1.8, 0.004 * q), (rr * 1.5, 0.008 * q), (rr * 0.9, 0.010 * q)], br, seg=12, M=Matrix.Translation((sx * a, 0.0, zt1)))
        bulb = _pillar(b, 0.075 * H, 0.27 * H, z0=zb, rng=rng)
    else:
        Rb = 0.19 * H; hexr = _npoly(6); zf = 0.022 * H; zb1 = 0.058 * H; zc0 = 0.600 * H; zc1 = 0.638 * H; zr1 = 0.835 * H; pr = 0.0045 * q; e = 0.0015 * q; rf = 0.013 * H
        for i in range(6):        # ball feet
            a = TAU * i / 6; b.lathe([(0.0, 0.0), (rf * 0.6, rf * 0.12), (rf, rf * 0.8), (rf * 0.75, rf * 1.5), (0.0, rf * 1.9)], br, seg=10, M=Matrix.Translation((0.90 * Rb * math.cos(a), 0.90 * Rb * math.sin(a), 0.0)))
        b.lathe([(0.0, zf), (1.03 * Rb, zf), (1.06 * Rb, zf + 2 * e), (1.06 * Rb, zf + 0.014 * H), (1.03 * Rb, zf + 0.020 * H), (1.0 * Rb, zf + 0.024 * H), (1.0 * Rb, zb1), (0.0, zb1)], br, ring=hexr)
        Rp = Rb - pr; panel = _m_fret(_fret_image('panel')); Rg = Rp - 0.004 * q
        for i in range(6):
            a0, a1 = TAU * i / 6, TAU * (i + 1) / 6; c0, s0, c1, s1 = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1)
            b.tube([(Rp * c0, Rp * s0, zb1), (Rp * c0, Rp * s0, zc0)], pr, br, seg=8, caps=False)
            b.face([b.v((Rp * c0, Rp * s0, zb1)), b.v((Rp * c1, Rp * s1, zb1)), b.v((Rp * c1, Rp * s1, zc0)), b.v((Rp * c0, Rp * s0, zc0))], panel, uvs=((0, 0), (1, 0), (1, 1), (0, 1)), smooth_=False)
            g.face([g.v((Rg * c0, Rg * s0, zb1)), g.v((Rg * c1, Rg * s1, zb1)), g.v((Rg * c1, Rg * s1, zc0)), g.v((Rg * c0, Rg * s0, zc0))], gl, smooth_=False)
        b.lathe([(0.90 * Rb, zc0), (1.0 * Rb, zc0), (1.06 * Rb, zc0 + 0.008 * H), (1.08 * Rb, zc0 + 0.014 * H), (1.08 * Rb, zc0 + 0.024 * H), (1.03 * Rb, zc0 + 0.032 * H), (1.0 * Rb, zc1)], br, ring=hexr)
        dome = [(r * Rb, zc1 + t * (zr1 - zc1)) for r, t in _cr([(1.0, 0.0), (0.95, 0.10), (0.84, 0.26), (0.66, 0.46), (0.44, 0.66), (0.26, 0.84), (0.15, 1.0)], 3)]
        b.lathe(dome, _m_fret(_fret_image('roof'), 6.0), ring=hexr)
        for i in range(6): a = TAU * i / 6; b.tube([(r * math.cos(a), r * math.sin(a), z) for r, z in dome], 0.0032 * q, br, seg=6, caps=False)
        K = lambda pts: [(r * H, z * H) for r, z in pts]
        b.lathe([(0.0, 0.826 * H)] + _runs(K([(0.030, 0.826), (0.034, 0.835), (0.030, 0.843), (0.014, 0.848), (0.012, 0.853)]), K([(0.012, 0.853), (0.021, 0.858), (0.029, 0.868), (0.031, 0.880), (0.026, 0.892), (0.016, 0.900), (0.010, 0.905)]),
                                         K([(0.010, 0.905), (0.009, 0.913)]), n=3) + [(0.0, 0.913 * H)], br, seg=24)
        rr = 0.046 * H; wr = 0.0055 * H; zc = H - rr - wr
        b.tube([(rr * math.cos(TAU * j / 32), 0.0, zc + rr * math.sin(TAU * j / 32)) for j in range(33)], wr, br, seg=8, caps=False)
        bulb = _pillar(b, 0.058 * H, 0.21 * H, z0=zb1, rng=rng)
    objs = [b.obj(name + ' frame'), g.obj(name + ' glass', angle=30)]; lo, hi = _bounds(objs)
    return _root(name, objs, (hi.x - lo.x, hi.y - lo.y, hi.z), bulb=tuple(float(v) for v in bulb))

# ================================================================================================ tulsi vrindavan
_TULSI_PROF = [  # (half-width / W2, z / H) of the pedestal from the ground up, W2 = 0.28 H
    (1.00, 0.000), (1.00, 0.066), (0.975, 0.078), (0.89, 0.082), (0.89, 0.140), (0.86, 0.150), (0.76, 0.168), (0.70, 0.198), (0.725, 0.204), (0.725, 0.226),          # plinth, step, cyma, fillet
    (0.655, 0.236), (0.655, 0.620), (0.70, 0.630), (0.70, 0.652), (0.665, 0.662), (0.68, 0.690), (0.755, 0.740), (0.875, 0.782), (0.955, 0.800),                       # shaft, necking, cavetto
    (0.985, 0.806), (0.985, 0.858), (0.955, 0.868), (0.93, 0.872), (0.93, 0.962), (0.955, 0.972), (0.955, 0.994), (0.94, 1.0), (0.86, 1.0), (0.845, 0.992), (0.83, 0.94)]   # corona, basin, rim
def _tulsi_hw(z):
    """half-width fraction of the pedestal at height fraction z"""
    P_ = _TULSI_PROF[:27]
    for (r0, z0), (r1, z1) in zip(P_, P_[1:]):
        if z0 <= z <= z1: return r0 + (r1 - r0) * (z - z0) / max(1e-9, z1 - z0)
    return P_[-1][0]
def _niche_loop(nw, zb, zs, zt, n=5):
    """ogee-arched opening of half-width nw: sill zb, springing zs, point zt; counter-clockwise seen from the front"""
    right = [(nw * ax, zs + (zt - zs) * az) for ax, az in _cr([(1.0, 0.0), (0.97, 0.30), (0.80, 0.58), (0.52, 0.76), (0.25, 0.87), (0.08, 0.95), (0.0, 1.0)], n)]
    return [(-nw, zb), (nw, zb)] + right + [(-x, z) for x, z in right[::-1][1:]]
_TULSI_NICHE = (0.30, 0.285, 0.445, 0.555)          # half-width / W2, sill / H, springing / H, point / H
def _tulsi_image():
    """the painted elevation of the pedestal (geru red with ivory and ochre folk borders, a lotus under a painted arch), projected on all four sides"""
    path = os.path.join(GEN, f'tulsi_paint_v{_GEN_VERSION}.png')
    if not _regen(path): return path
    from PIL import Image, ImageDraw
    ss = 2; W, H = 560 * ss, 1000 * ss; red, ivory, ochre, dark = (150, 58, 38), (238, 228, 204), (205, 156, 64), (112, 40, 28); rng = random.Random(7); u = float(ss)
    im = Image.new('RGB', (W, H), red); d = ImageDraw.Draw(im); X = lambda x: W * (0.5 + 0.5 * x); Y = lambda z: H * (1.0 - z); lw = int(round(3 * u))
    def band(z0, z1, c): d.rectangle([0, Y(z1), W, Y(z0)], fill=c)
    def dot(x, z, r, c): d.ellipse([X(x) - r * u, Y(z) - r * u, X(x) + r * u, Y(z) + r * u], fill=c)
    band(0.200, 0.231, ivory); band(0.625, 0.657, ivory); band(0.803, 0.863, ochre); band(0.967, 1.0, ivory)
    n = 9
    for i in range(n):          # plinth: temple border of triangles
        x = -1 + (i + 0.5) * 2 / n; d.polygon([(X(x - 0.84 / n), Y(0.014)), (X(x + 0.84 / n), Y(0.014)), (X(x), Y(0.058))], fill=ivory); dot(x, 0.029, 3.4, red)
    d.rectangle([0, Y(0.135), W, Y(0.128)], fill=ochre)
    for i in range(11): dot(-0.80 + 1.6 * i / 10, 0.105, 4.4, ivory)
    for i in range(12): dot(-0.66 + 1.32 * i / 11, 0.181, 3.0, ochre)
    ws = 0.655; z0, z1 = 0.236, 0.620          # shaft: ruled panel, painted arch, lotus
    d.rectangle([X(-ws + 0.07), Y(z1 - 0.016), X(ws - 0.07), Y(z0 + 0.016)], outline=ivory, width=lw); d.rectangle([X(-ws + 0.105), Y(z1 - 0.026), X(ws - 0.105), Y(z0 + 0.026)], outline=ochre, width=max(1, lw // 2))
    for sx in (-1, 1):
        for zz in (z0 + 0.050, z1 - 0.050):
            for k in range(8): a = TAU * k / 8; d.ellipse([X(sx * (ws - 0.20)) + 9 * u * math.cos(a) - 3.4 * u, Y(zz) + 9 * u * math.sin(a) - 3.4 * u, X(sx * (ws - 0.20)) + 9 * u * math.cos(a) + 3.4 * u, Y(zz) + 9 * u * math.sin(a) + 3.4 * u], fill=ivory)
            dot(sx * (ws - 0.20), zz, 3.6, ochre)
    nw, zb, zs, zt = _TULSI_NICHE; loop = [(X(x), Y(z)) for x, z in _niche_loop(nw, zb, zs, zt, 8)]
    d.polygon(loop, fill=dark); d.line(loop + [loop[0]], fill=ivory, width=int(round(5 * u)), joint='curve')
    cx, cy = X(0.0), Y(zb + 0.062); green = (122, 148, 96)
    d.line([(cx, Y(zb + 0.008)), (cx, cy)], fill=green, width=int(round(4 * u)))
    for sx in (-1, 1):
        d.polygon(_lens((cx, Y(zb + 0.012)), (cx + sx * 62 * u, Y(zb + 0.060)), 0.42, curl=-0.18 * sx), fill=green, outline=_sh(green, 0.6))
        _lotus_bud(d, (cx + sx * 52 * u, Y(zb + 0.085)), (cx + sx * 60 * u, Y(zb + 0.135)), u, ((236, 150, 150), (240, 190, 180), (248, 232, 214), (120, 40, 40)))
        d.line(_cr([(cx, Y(zb + 0.010)), (cx + sx * 34 * u, Y(zb + 0.045)), (cx + sx * 52 * u, Y(zb + 0.085))], 5), fill=green, width=int(round(3 * u)))
    _lotus_side(d, cx, cy, 66 * u, u, rng, ((236, 150, 150), (240, 190, 180), (250, 236, 220), (120, 40, 40)))
    n = 7; za, zc = 0.668, 0.796          # cavetto: lotus-petal moulding following the flare
    for i in range(n):
        xc = -1 + (2 * i + 1) / n; L_, R_ = [], []
        for j in range(15):
            t = j / 14; z = za + (zc - za) * t; hw = _tulsi_hw(z); wd = (0.93 / n) * (1 - t ** 2.4) ** 0.6; L_.append((X(hw * (xc - wd)), Y(z))); R_.append((X(hw * (xc + wd)), Y(z)))
        pts = L_ + R_[::-1]; d.polygon(pts, fill=_mx(red, ivory, 0.22)); d.line(pts + [pts[0]], fill=ivory, width=lw, joint='curve')
        d.line([(X(_tulsi_hw(za) * xc), Y(za + 0.012)), (X(_tulsi_hw(zc - 0.03) * xc), Y(zc - 0.03))], fill=ochre, width=max(1, lw // 2))
    for i in range(9):
        x = -0.86 + 1.72 * i / 8; d.polygon([(X(x - 0.055), Y(0.833)), (X(x), Y(0.851)), (X(x + 0.055), Y(0.833)), (X(x), Y(0.815))], fill=red)
    n = 8          # basin: scallops hanging from the rim
    for i in range(n):
        x = 0.93 * (-1 + (2 * i + 1) / n); w_ = 0.93 / n * W / 2; h_ = 0.036 * H; d.arc([X(x) - w_, Y(0.962) - h_, X(x) + w_, Y(0.962) + h_], 0, 180, fill=ivory, width=lw); dot(x, 0.944, 3.2, ochre)
    _save_png(im.resize((W // ss, H // ss), Image.Resampling.LANCZOS), path); return path
def _m_tulsi(W2, H):
    """limewashed, painted terracotta: the elevation painting is box-projected on the four sides (normalised object coordinates), flat tops stay red"""
    name = 'Decor tulsi paint %d' % int(round(H * 1000)); m = bpy.data.materials.get(name)
    if m: return m
    m, nt, p = _new(name); L = nt.links.new; ob = _uvw(nt); mp = _N(nt, 'Mapping'); mp.inputs['Location'].default_value = (0.5, 0.5, 0.0); mp.inputs['Scale'].default_value = (0.5 / W2, 0.5 / W2, 1.0 / H); L(ob, mp.inputs['Vector'])
    t = _N(nt, 'TexImage', _projection='BOX', _extension='EXTEND'); t.projection_blend = 0.0; t.image = _img(_tulsi_image()); L(mp.outputs[0], t.inputs[0])
    geo = _N(nt, 'NewGeometry'); top = _math(nt, 'SMOOTHSTEP', 0.80, 0.92, _math(nt, 'ABSOLUTE', _sep(nt, geo.outputs['Normal'], 'Z'))); cl = _noise(nt, ob, 8.0, 5.0, 0.65, 0.4)
    c = _mixc(nt, top, t.outputs['Color'], col('#963a26')); c = _mixc(nt, 1.0, c, _ramp(nt, cl, [(0.2, 0.70), (0.5, 0.95), (0.85, 1.08)]), 'MULTIPLY'); L(c, p.inputs['Base Color'])
    L(_math(nt, 'MULTIPLY_ADD', cl, 0.2, 0.66, clamp=True), p.inputs['Roughness']); p.inputs['Specular IOR Level'].default_value = 0.35; L(_bump(nt, _noise(nt, ob, 240.0, 3.0), 0.25, 0.0006), p.inputs['Normal']); return m
def _tulsi_plant(b, base, q, rng):
    """holy basil: woody stems branching in opposite pairs, small ovate leaves in crossed pairs, slender flower spikes (manjari) at the tips"""
    wood = _m_plain('Decor tulsi wood', '#6b5338', 0.8); green = _m_plain('Decor tulsi stem', '#5d6936', 0.6); fl = _m_plain('Decor tulsi manjari', '#7b5a70', 0.7)
    lf = _m_leaf('Decor leaf tulsi', '#33602a', '#6d9a3e', trans=0.30, rough=0.48, rib=0.3); SH = ((0.0, 0.0), (0.18, 0.72), (0.44, 1.0), (0.76, 0.62), (1.0, 0.0)); cnt = [0]
    def pair(pt, tg, a1, a2, tw, size):
        for sg in (1, -1):
            rad = (a1 * math.cos(tw) + a2 * math.sin(tw)) * sg; d = (rad * 0.85 + tg * 0.45 - Vector((0, 0, 0.18))).normalized(); cnt[0] += 1
            b.leaf(pt + rad * 0.002 * q, d, tg * 0.8 - rad * 0.4 + Vector((0, 0, 0.5)), size * rng.uniform(0.8, 1.15), size * 0.60 * rng.uniform(0.85, 1.1), lf, shape=SH, fold=rng.uniform(0.15, 0.4), bend=rng.uniform(0.05, 0.4))
    def spike(pt, tg, ln):
        pts = [pt + tg * (ln * i / 5) + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)) * 0.0015 * q * i for i in range(6)]; b.tube(pts, [0.0014 * q * (1 - 0.12 * i) for i in range(6)], green, seg=4, caps=False)
        R_ = tg.to_track_quat('Z', 'Y').to_matrix().to_4x4(); nwh = max(5, int(ln / (0.0075 * q)))
        for k in range(nwh):
            t = (k + 0.6) / nwh; fi = t * 5; j = min(4, int(fi)); c = pts[j].lerp(pts[j + 1], fi - j); r = 0.0048 * q * (1 - 0.55 * t)
            b.lathe([(0.0012 * q, -0.0016 * q), (r, 0.0002 * q), (r * 0.7, 0.003 * q), (0.0012 * q, 0.0022 * q)], fl, seg=5, M=Matrix.Translation(c) @ R_, phase=k * 0.6)
    def grow(p0, d0, length, rad, depth):
        n = max(3, int(round(length / (0.032 * q)))); pts = [Vector(p0)]; d = Vector(d0).normalized()
        for i in range(n):
            d = (d + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)) * 0.10 + Vector((0, 0, 0.12))).normalized(); pts.append(pts[-1] + d * (length / n))
        m = len(pts); b.tube(pts, [rad * (1 - 0.55 * j / (m - 1)) for j in range(m)], wood if depth == 0 else green, seg=6 if depth == 0 else 4, caps=False); tw = rng.uniform(0, TAU)
        for j in range(1, m):
            tg, a1, a2 = _frame_at(pts, j); tw += math.pi / 2 + rng.uniform(-0.3, 0.3); f = j / (m - 1)
            if depth == 0 and f < 0.28: continue
            pair(pts[j], tg, a1, a2, tw, 0.040 * q * (1.0 - 0.25 * f) * (1.0 if depth < 2 else 0.85))
            if depth < 2 and j < m - 1 and cnt[0] < 1500 and rng.random() < (0.85 if depth == 0 else 0.30):
                for sg in (1, -1):
                    rd = (a1 * math.cos(tw + math.pi / 2) + a2 * math.sin(tw + math.pi / 2)) * sg; grow(pts[j], tg * 0.72 + rd * 0.68, length * rng.uniform(0.40, 0.58) * (1.0 - 0.35 * f), rad * 0.55, depth + 1)
        tg = (pts[-1] - pts[-2]).normalized()
        if rng.random() < (0.9 if depth == 0 else 0.5): spike(pts[-1], tg, rng.uniform(0.05, 0.10) * q)
        else:
            t_, a1, a2 = _frame_at(pts, m - 1); pair(pts[-1], tg, a1, a2, tw + math.pi / 2, 0.026 * q)
    ns = 6; a0 = rng.uniform(0, TAU)
    for i in range(ns):
        a = a0 + TAU * i / ns + rng.uniform(-0.3, 0.3); lean = rng.uniform(0.16, 0.50) if i else 0.05; out = Vector((math.cos(a), math.sin(a), 0))
        grow(Vector(base) + out * 0.012 * q * (1 if i else 0), out * math.sin(lean) + Vector((0, 0, math.cos(lean))), rng.uniform(0.36, 0.46) * q * (1.12 if i == 0 else 1.0), 0.0055 * q, 0)
    return cnt[0]
def make_tulsi(name, height=0.82):
    """Tulsi vrindavan: square painted-terracotta pedestal planter (plinth, step, cyma, shaft, lotus-petal flare, corona, basin with four corner finials) in geru red with ivory and
    ochre folk painting, an ogee-arched niche on the front (-Y) with a lit clay diya, and a bushy holy-basil plant growing from the basin.
    height = height of the pedestal (footprint 0.56 x height); the plant adds ~0.55 x height. root['bulb'] = diya flame; root['soil_z'], root['soil_r'] describe the basin."""
    H = float(height); W2 = 0.28 * H; q = H / 0.82; rng = random.Random(_seed('tulsi', name)); sq = _rsquare(k=3, rho=0.05); b = _B(); ivory = _m_paint('#e9dcc0', rough=0.75)
    b.lathe([(0.0, 0.0)] + [(r * W2, z * H) for r, z in _TULSI_PROF] + [(0.0, _TULSI_PROF[-1][1] * H)], _m_tulsi(W2, H), ring=sq); ped = b.obj(name + ' pedestal', angle=40)
    ws = 0.655 * W2; nw, zb, zs, zt = _TULSI_NICHE[0] * W2, _TULSI_NICHE[1] * H, _TULSI_NICHE[2] * H, _TULSI_NICHE[3] * H; depth = 0.60 * ws; loop = _niche_loop(nw, zb, zs, zt); niche = False; d = _B()
    try:
        cb = bmesh.new(); n = len(loop); fr = [cb.verts.new((x, -ws - 0.05, z)) for x, z in loop]; bk = [cb.verts.new((x, -ws + depth, z)) for x, z in loop]; cb.faces.new(fr); cb.faces.new(bk[::-1])
        for i in range(n): cb.faces.new((fr[i], bk[i], bk[(i + 1) % n], fr[(i + 1) % n]))
        bmesh.ops.recalc_face_normals(cb, faces=cb.faces[:]); cut = obj_from_bm(name + ' cutter', cb); md = ped.modifiers.new('niche', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cut
        try: md.solver = 'EXACT'
        except Exception: pass
        finish(ped); cme = cut.data; bpy.data.objects.remove(cut); bpy.data.meshes.remove(cme); ped.data.materials.append(ivory); k = 0
        for pl in ped.data.polygons:
            c = pl.center
            if -ws + 0.0015 < c.y < -ws + depth + 0.002 and abs(c.x) < nw + 0.002 and zb - 0.002 < c.z < zt + 0.002: pl.material_index = 1; pl.use_smooth = False; k += 1
        niche = k > 0
        try: ped.data.set_sharp_from_angle(angle=math.radians(40))
        except Exception: pass
    except Exception: niche = False
    if niche:
        d.sweep(loop, [(-0.002 * q, 0.004), (-0.002 * q, -0.004 * q), (0.001 * q, -0.008 * q), (0.011 * q, -0.008 * q), (0.015 * q, -0.004 * q), (0.015 * q, 0.003)], ivory, M=Matrix.Translation((0.0, -ws, 0.0)))
        bulb = _diya(d, (0.0, -ws + depth * 0.52, zb), 0.030 * q, -math.pi / 2, rng)
    else: bulb = _diya(d, (0.0, -W2 - 0.05 * q, 0.0), 0.030 * q, -math.pi / 2, rng)
    for sx in (1, -1):          # corner finials
        for sy in (1, -1):
            d.lathe([(0.0, -0.002)] + _cr([(r * q, z * q) for r, z in ((0.017, -0.002), (0.020, 0.004), (0.014, 0.012), (0.009, 0.019), (0.013, 0.027), (0.018, 0.039), (0.014, 0.053), (0.006, 0.065), (0.0, 0.074))], 3), ivory, seg=14,
                    M=Matrix.Translation((sx * 0.905 * W2, sy * 0.905 * W2, H)))
    soil_z = H - 0.03; _soil(d, 0.84 * W2, soil_z, rng, ring=sq); pb = _B(); _tulsi_plant(pb, (0.0, 0.0, soil_z - 0.004), q, rng)
    objs = [ped, d.obj(name + ' details'), pb.obj(name + ' plant', angle=60)]; lo, hi = _bounds(objs)
    return _root(name, objs, (hi.x - lo.x, hi.y - lo.y, hi.z), bulb=tuple(float(v) for v in bulb), soil_z=float(soil_z), soil_r=float(0.83 * W2), pedestal_h=H)

# ================================================================================================ demo
def _backdrop(x0, x1, z0=0.0, z1=2.4, table=None, depth=0.5):
    """plaster wall behind the pieces (at y = +0.02) and optionally a table-height teak box in front of it"""
    wall = box('demo wall', (x1 - x0, 0.04, z1 - z0), ((x0 + x1) / 2, 0.04, (z0 + z1) / 2), add_bump(mat('demo plaster', col('#efe6d6'), 0.9), 200.0, 0.2, 0.001))
    out = [wall]
    if table: out.append(box('demo table', (x1 - x0, depth, table), ((x0 + x1) / 2, -depth / 2 + 0.02, table / 2), _m_wood('teak_dark'), bevel=0.006))
    return out
def _row(items, gap=0.12, y=-0.25, z=0.0, x=0.0):
    """place roots side by side along X (left edge of the first at x); wall pieces (dims[1] <= 0.05) go on the wall at their own height"""
    out = []
    for it in items:
        r, zz = it if isinstance(it, tuple) else (it, None); w = r['dims'][0]; wallp = zz is not None
        r.location = (x + w / 2, 0.0 if wallp else y, zz if wallp else z); x += w + gap; out.append(r)
    return out, x - gap
_GROUPS = {
    'mirrors': lambda: [(make_mirror('m round', 0.36, 'brass_round'), 0.5), (make_mirror('m arch', 0.30, 'arched'), 0.5), (make_mirror('m sun', 0.40, 'sunburst'), 0.5)],
    'art': lambda: [(make_art('a mini', 0.62, 0.82, 'miniature', 'teak', 0), 0.5), (make_art('a bot', 0.55, 0.75, 'botanical', 'black', 0), 0.5), (make_art('a abs', 0.6, 0.8, 'abstract', 'brass', 0), 0.5), (make_art('a tex', 0.6, 0.8, 'textile', 'teak', 0), 0.5)],
}
def _demo(group, res=420, views=None):
    reset_scene(); items = _GROUPS[group](); wallp = isinstance(items[0], tuple); roots, x1 = _row(items)
    _backdrop(-0.3, x1 + 0.3, z0=-0.2 if wallp else 0.0, z1=1.6)
    return thumb(roots, 'proc_decor_' + group, res=res, views=views or (('front', 'persp') if wallp else ('front', 'persp', 'top')))
if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    for g in (args[:1] or list(_GROUPS)): _demo(g, res=int(args[1]) if len(args) > 1 else 420)
