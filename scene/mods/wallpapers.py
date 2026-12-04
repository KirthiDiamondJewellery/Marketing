"""Designer wallpapers for the feature walls (lane: wallpapers).

Hand-block / surface-printed wallpapers generated procedurally (PIL + numpy) as seamless 2048 px tiles, plus the Blender
material that hangs them on a wall.

PUBLIC API
  KEYS                      tuple of the wallpaper keys
  SPECS[key]                dict(repeat_m, room, accent, ground, description)   (accent = name of the crude plan material it replaces)
  ACCENT_KEYS               {'Wallpaper 1': 'jaal_sage', ... 'Wallpaper 7': 'buta_teal'}
  generate(keys=None, size=2048, ss=2, force=True, verbose=True) -> manifest dict
        writes S/assets/wall/<key>.png (+ <key>_gold.png for the palm papers, paper_grain.png) and S/assets/wall/manifest.json
  manifest() -> the manifest dict as written by generate()
  preview(key, px=1000, crop=False) -> path of the 2x2 tiled preview S/assets/thumbs/wall_<key>.jpg
  make_wallpaper_material(key, repeat_m=None, offset=(0, 0, 0), coord='Object') -> bpy material 'Wallpaper <key>' (get-or-create)
  make_wall_panel(key, w=3.0, h=2.9, t=0.04, sideboard=False) -> root Empty with a wall panel carrying the paper (front = -Y)
  swap_scene_wallpapers(mapping=None, coord='Object') -> number of material slots switched from the plan's 'Wallpaper 1..7'
        (and 'Paint Powder Room') to the new papers
  panel_thumb(key, name=None, views=('front', 'persp')) -> path of the check render S/assets/thumbs/wallpanel_<key>.jpg

Run 'python3 wallpapers.py' for the demo (all papers on 3 x 2.9 m panels -> S/assets/thumbs/proc_wallpapers.jpg),
'python3 wallpapers.py gen [keys...]' to (re)generate images, 'python3 wallpapers.py thumbs [keys...]' for per-key panel thumbnails.
"""
import os, sys, json, math, zlib

S = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WALL_DIR = os.path.join(S, 'assets', 'wall')
THUMB_DIR = os.path.join(S, 'assets', 'thumbs')
GRAIN_FILE, GRAIN_REPEAT_M = 'paper_grain.png', 0.25

SPECS = {
    'jaal_sage': dict(repeat_m=0.75, room='living', accent='Wallpaper 1', ground='#e4e3d0',
                      description='Living-room sofa wall: ogee jaal trellis of sage vines with small Mughal poppies and lilies in clay and ochre on warm stone-ivory.'),
    'palm_dark': dict(repeat_m=1.9, room='dining', accent='Wallpaper 2', ground='#1f3d36',
                      description='Dining wall: painterly banana, palm and monstera foliage on deep green with old-gold fronds and veins.'),
    'buta_indigo': dict(repeat_m=0.55, room='family', accent='Wallpaper 3', ground='#f1eadb',
                        description='Family-lounge wall: hand-block-printed paisley buta in indigo on ivory with small clay accents.'),
    'jaal_rose': dict(repeat_m=0.7, room='master', accent='Wallpaper 4', ground='#ecd6c6',
                      description='Master-bedroom bed wall: Mughal floral trellis in clay and rose tones with ivory highlights on blush.'),
    'buta_ochre': dict(repeat_m=0.5, room='bed1', accent='Wallpaper 5', ground='#e6ead9',
                       description='Bedroom 1 bed wall: flowering-shrub buta in sage with ochre blossoms on pale sage-ivory.'),
    'leaf_light': dict(repeat_m=1.6, room='bed2', accent='Wallpaper 6', ground='#f3ead6',
                       description='Bedroom 2 bed wall: airy watercolour botanical branches in sage, ochre and blush on warm ivory.'),
    'buta_teal': dict(repeat_m=0.55, room='bed3', accent='Wallpaper 7', ground='#1f5257',
                      description='Bedroom 3 bed wall: ivory and old-gold ochre buta on deep teal.'),
    'powder_palm': dict(repeat_m=1.3, room='powder', accent=None, ground='#15302a',
                        description='Powder room, all walls: denser, darker night-jungle variation of the dining palm paper with gold touches.'),
}
KEYS = tuple(SPECS)
ACCENT_KEYS = {v['accent']: k for k, v in SPECS.items() if v['accent']}

np = Image = ImageDraw = ImageFilter = None


def _need():
    """lazy import of numpy + PIL (only the image generator needs them, the Blender material does not)"""
    global np, Image, ImageDraw, ImageFilter
    if np is None:
        import numpy
        from PIL import Image as I, ImageDraw as D, ImageFilter as F
        np, Image, ImageDraw, ImageFilter = numpy, I, D, F


# ------------------------------------------------------------------------------------------------ small numeric helpers
def _rgb(c):
    if isinstance(c, str):
        c = c.lstrip('#')
        return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
    return np.asarray(c, np.float32)


def _ss(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _crc(s):
    return zlib.crc32(s.encode())


_NC = {}


def _tnoise(n, lo, hi, seed, beta=0.0):
    """seamless (periodic) band-limited gaussian noise, n x n float32, zero mean / unit std; wavelengths lo..hi in px"""
    key = (n, round(lo, 2), round(hi, 2), seed, beta)
    if key in _NC:
        return _NC[key]
    lo = max(lo, 2.2)
    hi = max(hi, lo * 1.5)
    k = 1
    while lo / (k * 2) >= 4 and n % (k * 2) == 0 and n // (k * 2) >= 64:
        k *= 2
    m = n // k
    rng = np.random.default_rng(seed)
    F = np.fft.rfft2(rng.standard_normal((m, m), dtype=np.float32))
    fy = np.fft.fftfreq(m).astype(np.float32)[:, None]
    fx = np.fft.rfftfreq(m).astype(np.float32)[None, :]
    f = np.sqrt(fx * fx + fy * fy) / k
    f[0, 0] = 1.0
    H = np.exp(-1.5 * (f * lo) ** 2) * (1 - np.exp(-1.5 * (f * hi) ** 2))
    if beta:
        H = H * f ** (-beta)
    H[0, 0] = 0
    a = np.fft.irfft2(F * H, s=(m, m)).astype(np.float32)
    a -= a.mean()
    a /= a.std() + 1e-9
    a = _up(a, n)
    _NC[key] = a
    return a


def _up(a, n):
    """periodic bicubic upsample of a square float field to n x n (n a multiple of its size)"""
    m = a.shape[0]
    if m == n:
        return a
    s = n // m
    p = 4
    b = np.pad(a, p, mode='wrap').astype(np.float32)
    im = Image.fromarray(b).resize(((m + 2 * p) * s, (m + 2 * p) * s), Image.BICUBIC)
    return np.asarray(im, np.float32)[p * s:p * s + n, p * s:p * s + n]


def _wblur(a, r):
    """periodic gaussian blur of a float field in [0,1] (8-bit precision, fast)"""
    if r < 0.3:
        return a
    p = int(r * 3) + 2
    u = np.pad(np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8), p, mode='wrap')
    im = Image.fromarray(u).filter(ImageFilter.GaussianBlur(r))
    return np.asarray(im, np.float32)[p:-p, p:-p] / 255


def _linen(n, pitch, seed, fine=0.35):
    """woven linen / paper-tooth height field (periodic, unit std): weft + warp threads ~pitch px apart with slubs"""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(n).astype(np.float32)[:, None]
    fx = np.fft.rfftfreq(n).astype(np.float32)[None, :]
    f0 = 1.0 / max(pitch, 2.6)

    def threads(fa, fb):
        H = np.exp(-((np.abs(fa) - f0) / (0.25 * f0)) ** 2) * np.exp(-(fb / (0.12 * f0)) ** 2)
        a = np.fft.irfft2(np.fft.rfft2(rng.standard_normal((n, n), dtype=np.float32)) * H, s=(n, n)).astype(np.float32)
        return a / (a.std() + 1e-9)
    h = threads(fy, fx) + 0.9 * threads(fx, fy)
    if fine:
        H = np.exp(-1.5 * (np.sqrt(fx * fx + fy * fy) * 2.3) ** 2)
        a = np.fft.irfft2(np.fft.rfft2(rng.standard_normal((n, n), dtype=np.float32)) * H, s=(n, n)).astype(np.float32)
        h += fine * 1.9 * a / (a.std() + 1e-9)
    h -= h.mean()
    return h / (h.std() + 1e-9)


# ------------------------------------------------------------------------------------------------ vector drawing (metres, y up)
class _Xf:
    """2-D similarity transform"""

    def __init__(s, M=None):
        s.M = np.eye(3) if M is None else M

    @staticmethod
    def at(x=0.0, y=0.0, ang=0.0, sc=1.0, flip=False):
        c, si = math.cos(ang) * sc, math.sin(ang) * sc
        f = -1.0 if flip else 1.0
        return _Xf(np.array([[c * f, -si, x], [si * f, c, y], [0, 0, 1.0]]))

    def __matmul__(s, o):
        return _Xf(s.M @ o.M)

    def __call__(s, pts):
        a = np.asarray(pts, np.float64).reshape(-1, 2)
        return a @ s.M[:2, :2].T + s.M[:2, 2]

    @property
    def sc(s):
        return abs(np.linalg.det(s.M[:2, :2])) ** 0.5


class _Sheet:
    """one printing block / screen: coverage mask drawn with PIL at work resolution (tile metres -> px, y flipped)"""

    def __init__(s, N, T):
        s.N, s.T, s.k = N, T, N / T
        s.im = Image.new('L', (N, N), 0)
        s.d = ImageDraw.Draw(s.im)

    def px(s, pts):
        a = np.asarray(pts, np.float64).reshape(-1, 2)
        return [(float(x) * s.k, (s.T - float(y)) * s.k) for x, y in a]

    def poly(s, pts, v=255):
        p = s.px(pts)
        if len(p) > 2:
            s.d.polygon(p, fill=v)

    def line(s, pts, w, v=255, closed=False):
        p = s.px(pts)
        if closed:
            p = p + [p[0]]
        wp = w * s.k
        if wp > 4.5:                                   # thick: capsules (PIL's wide joints leave slivers)
            r = wp / 2
            for (x0, y0), (x1, y1) in zip(p, p[1:]):
                dx, dy = x1 - x0, y1 - y0
                l = math.hypot(dx, dy)
                if l > 1e-6:
                    nx, ny = -dy / l * r, dx / l * r
                    s.d.polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], fill=v)
            for x, y in p:
                s.d.ellipse((x - r, y - r, x + r, y + r), fill=v)
            return
        if closed:
            p = p + [p[1]]
        wp = max(1, int(round(wp)))
        s.d.line(p, fill=v, width=wp, joint='curve')
        if wp > 2 and not closed:
            r = wp / 2 - 0.25
            for x, y in (p[0], p[-1]):
                s.d.ellipse((x - r, y - r, x + r, y + r), fill=v)

    def dot(s, c, r, v=255):
        (x, y), = s.px([c])
        r *= s.k
        s.d.ellipse((x - r, y - r, x + r, y + r), fill=v)

    def stroke(s, pts, w, v=255):
        """variable-width brush stroke: w = array of full widths (metres) per point"""
        p = np.asarray(s.px(pts))
        w = np.broadcast_to(np.asarray(w, np.float64) * s.k / 2, (len(p),))
        d = np.gradient(p, axis=0)
        d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)[:, None]
        nr = np.stack([-d[:, 1], d[:, 0]], 1)
        a, b = p + nr * w[:, None], p - nr * w[:, None]
        for i in range(len(p) - 1):
            s.d.polygon([tuple(a[i]), tuple(a[i + 1]), tuple(b[i + 1]), tuple(b[i])], fill=v)
        for i in range(len(p)):
            if w[i] > 0.8:
                s.d.ellipse((p[i, 0] - w[i], p[i, 1] - w[i], p[i, 0] + w[i], p[i, 1] + w[i]), fill=v)


class _Stamp:
    """one impression of a motif: local metres -> tile, with a tiny registration error per colour block (hand printing)"""

    def __init__(s, P, pos, seed, loc=None, mis=0.00035, tw=0.003, cache=None):
        s.P, s.pos, s.seed, s.mis, s.tw = P, pos, seed, mis, tw
        s.loc = loc if loc is not None else _Xf()
        s._c = cache if cache is not None else {}
        s.rng = np.random.default_rng(seed)

    def X(s, layer):
        g = s._c.get(layer)
        if g is None:
            r = np.random.default_rng([s.seed, _crc(layer)])
            x, y, a, sc, fl = s.pos
            g = s._c[layer] = _Xf.at(x + r.normal(0, s.mis), y + r.normal(0, s.mis), a + r.normal(0, s.tw), sc, fl)
        return g @ s.loc

    def sub(s, x=0.0, y=0.0, ang=0.0, sc=1.0, flip=False):
        t = _Stamp(s.P, s.pos, s.seed, s.loc @ _Xf.at(x, y, ang, sc, flip), s.mis, s.tw, s._c)
        t.rng = s.rng
        return t

    @property
    def k(s):
        return s.pos[3] * s.loc.sc

    def poly(s, layer, pts, v=255):
        s.P[layer].poly(s.X(layer)(pts), v)

    def line(s, layer, pts, w, v=255, closed=False):
        s.P[layer].line(s.X(layer)(pts), w * s.k, v, closed)

    def dot(s, layer, c, r, v=255):
        s.P[layer].dot(s.X(layer)([c])[0], r * s.k, v)

    def stroke(s, layer, pts, w, v=255):
        s.P[layer].stroke(s.X(layer)(pts), np.asarray(w) * s.k, v)

    def cut(s, pts, keep=()):
        for name in list(s.P.sheets):
            if name not in keep:
                s.P[name].poly(s.X(name)(pts), 0)

    def shape(s, fill, pts, line=None, lw=0.0006, keep=()):
        """painter's algorithm across all blocks: knock the shape out of every other block, fill it, outline it"""
        s.cut(pts, keep=(fill,) + tuple(keep))
        if fill:
            s.poly(fill, pts)
        if line:
            s.line(line, pts, lw, closed=True)

    def disc(s, fill, c, r, line=None, lw=0.0006):
        a = np.linspace(0, 2 * math.pi, 28, endpoint=False)
        s.shape(fill, np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)], 1), line, lw)


class _Press:
    """a printing job: named colour blocks (sheets) for one seamless tile of T metres, then inked onto the paper one by one"""

    def __init__(s, T, size, ss, seed):
        s.T, s.size, s.ss, s.N, s.seed = T, size, ss, size * ss, seed
        s.mm = s.N / (T * 1000.0)          # work px per millimetre
        s.sheets = {}
        s.rng = np.random.default_rng(seed)
        s._n = 0
        pitch = min(max(1.5 * size / (T * 1000.0), 3.0), 6.0)
        s.grain = _linen(size, pitch, seed + 5)

    def __getitem__(s, name):
        if name not in s.sheets:
            s.sheets[name] = _Sheet(s.N, s.T)
        return s.sheets[name]

    def place(s, x, y, R, ang=0.0, sc=1.0, flip=False, mis=0.00035, tw=0.003):
        """yield a stamp for every wrapped copy of an impression at (x, y) whose radius R reaches into the tile"""
        T = s.T
        x %= T
        y %= T
        s._n += 1
        for ox in (-T, 0, T):
            for oy in (-T, 0, T):
                if -R < x + ox < T + R and -R < y + oy < T + R:
                    yield _Stamp(s, (x + ox, y + oy, ang, sc, flip), s.seed * 1000 + s._n, mis=mis, tw=tw)

    def noise(s, lo_mm, hi_mm, seed):
        return _tnoise(s.N, lo_mm * s.mm, hi_mm * s.mm, s.seed * 100 + seed)

    def paper(s, ground, mottle=0.007):
        c = np.empty((s.N, s.N, 3), np.float32)
        c[:] = _rgb(ground)
        if mottle:
            c *= (1 + mottle * s.noise(4, 30, 3))[..., None]
        return c

    def ink(s, canvas, layer, color, opacity=0.96, spread=0.24, thr=0.5, wobble=0.6, pin=0.015, halo=0.08, mottle=0.10,
            tooth=0.08, mode='over'):
        """print one block: ink spread + wobbly edges, pinholes, squeezed darker rim, uneven density; composite onto the paper"""
        sh = s.sheets.get(layer)
        if sh is None:
            return canvas
        m = np.asarray(sh.im, np.float32) / 255
        sig = max(0.8, spread * s.mm)
        b = _wblur(m, sig)
        if wobble:
            b = b + (0.2 * wobble) * s.noise(0.45, 2.4, 11 + _crc(layer) % 7) * (4 * b * (1 - b))
        c = np.clip((b - thr) * (sig * 2.5 / s.ss) + 0.5, 0, 1)
        del b, m
        if pin:
            p = s.noise(0.28, 0.75, 23 + _crc(layer) % 5)
            z = float(np.quantile(p[::7, ::7], 1 - pin))
            c *= 1 - 0.9 * _ss(p, z, z + 0.45)
        d = np.full_like(c, opacity)
        if mottle:
            d *= 1 - mottle * _ss(s.noise(5, 36, 37 + _crc(layer) % 50), -1.3, 1.5)
        if tooth:
            g = np.repeat(np.repeat(s.grain, s.ss, 0), s.ss, 1) if s.ss > 1 else s.grain
            d *= 1 - tooth * np.clip(0.5 * g + 0.25, 0, 1)
        col = _rgb(color)
        if halo:
            r = np.clip((c - _wblur(c, 0.5 * s.mm)) * 2.2, 0, 1)
            d = np.minimum(1.0, d + 0.5 * halo * r)
            r *= halo
        a = c * d
        for i in range(3):
            ci = col[i] * (1 - r) if halo else col[i]
            if mode == 'mul':
                canvas[..., i] *= 1 - a * (1 - ci)
            else:
                canvas[..., i] *= 1 - a
                canvas[..., i] += a * ci
        return canvas

    def finish(s, canvas, grain=0.022):
        """box-downsample the work canvas (exactly periodic), add the paper/linen tooth, dither to 8 bit"""
        n, ss = s.size, s.ss
        img = canvas.reshape(n, ss, n, ss, 3).mean((1, 3)) if ss > 1 else canvas
        img = img * (1 + grain * np.clip(s.grain, -2.5, 2.5))[..., None]
        img = img * 255 + np.random.default_rng(s.seed).uniform(-0.5, 0.5, img.shape).astype(np.float32)
        return np.clip(img + 0.5, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------------------------------------ motif geometry
def _curve(L, bend=0.0, n=24, a0=math.pi / 2, s_curve=0.0):
    """a growing stem/midrib of length L from the origin: heading starts at a0 and turns clockwise by 'bend' radians
    (plus an S wiggle). returns (points, left normals)"""
    t = np.linspace(0, 1, n)
    th = a0 - bend * t - s_curve * np.sin(2 * math.pi * t)
    c, si = np.cos(th), np.sin(th)
    d = L / (n - 1)
    x = np.concatenate([[0], np.cumsum((c[:-1] + c[1:]) * 0.5 * d)])
    y = np.concatenate([[0], np.cumsum((si[:-1] + si[1:]) * 0.5 * d)])
    return np.stack([x, y], 1), np.stack([-si, c], 1)


def _blade(L, W, bend=0.0, a=0.8, b=1.2, n=26, skew=0.0, a0=math.pi / 2, tip=0.0):
    """leaf / petal outline grown along a curved midrib: half-width ~ t^a (1-t)^b (a,b: 0.5 round .. 1 pointed .. >1 drawn out).
    tip > 0 adds a small ogee point of that relative length to a round petal. returns (polygon, midrib points)"""
    mid, nr = _curve(L, bend, n, a0)
    t = np.linspace(0, 1, n)
    if tip:
        hw = t ** a * (1 - (1 - tip * 0.6) * t) ** b * np.clip((1 - t) / tip, 0, 1) ** 0.85
    else:
        hw = t ** a * (1 - t) ** b
    hw *= (W / 2) / hw.max()
    hl, hr = hw * (1 + skew), hw * (1 - skew)
    return np.concatenate([mid + nr * hl[:, None], (mid - nr * hr[:, None])[::-1][1:-1]]), mid


def _paisley(Ls, W, curl=3.8, lean=0.45, p=4.0, a=0.5, b=1.15, n=110):
    """paisley as a tapering ribbon around a spine that grows up from the bulb and curls over to the right at the tip.
    returns (t, spine, left normals, half widths)"""
    t = np.linspace(0, 1, n)
    th = math.pi / 2 - (lean * t + (curl - lean) * t ** p)
    c, si = np.cos(th), np.sin(th)
    d = Ls / (n - 1)
    x = np.concatenate([[0], np.cumsum((c[:-1] + c[1:]) * 0.5 * d)])
    y = np.concatenate([[0], np.cumsum((si[:-1] + si[1:]) * 0.5 * d)])
    hw = t ** a * (1 - t) ** b
    hw *= (W / 2) / hw.max()
    return t, np.stack([x, y], 1), np.stack([-si, c], 1), hw


def _ribbon(sp, nr, hw):
    return np.concatenate([sp + nr * hw[:, None], (sp - nr * hw[:, None])[::-1][1:-1]])


def _along(pts, spacing, closed=False):
    """points spaced evenly (by arc length) along a polyline -> (points, unit tangents)"""
    p = np.asarray(pts, np.float64)
    if closed:
        p = np.concatenate([p, p[:1]])
    seg = np.hypot(*np.diff(p, axis=0).T)
    cum = np.concatenate([[0], np.cumsum(seg)])
    n = max(1, int(round(cum[-1] / spacing)))
    s = (np.arange(n) + (0.0 if closed else 0.5)) * cum[-1] / n
    x, y = np.interp(s, cum, p[:, 0]), np.interp(s, cum, p[:, 1])
    e = 1e-3 * cum[-1]
    tx = np.interp(s + e, cum, p[:, 0]) - np.interp(s - e, cum, p[:, 0])
    ty = np.interp(s + e, cum, p[:, 1]) - np.interp(s - e, cum, p[:, 1])
    l = np.maximum(np.hypot(tx, ty), 1e-12)
    return np.stack([x, y], 1), np.stack([tx / l, ty / l], 1)


def _rot(pts, ang, o=(0, 0)):
    """rotate points counter-clockwise by ang about o"""
    c, s = math.cos(ang), math.sin(ang)
    p = np.asarray(pts, np.float64) - o
    return p @ np.array([[c, s], [-s, c]]) + o


def _heading(v):
    """rotation (ccw from +y) that turns the +y growing direction onto vector v"""
    return math.atan2(v[1], v[0]) - math.pi / 2


def _rosette(st, c, r, n, fill, line=None, lw=0.0005, core=None, core_r=0.28, ph=0.0, a=1.0, b=0.45, wide=0.95, r0=0.0, vein=None):
    """top-view flower: n petals around c (obovate by default; a=b=0.9 gives pointed lotus petals)"""
    pet, mid = _blade(r - r0, wide * 2 * r * math.sin(math.pi / n), 0, a, b, 14)
    for i in range(n):
        ang = ph + i * 2 * math.pi / n
        o = _rot([[0, r0]], ang)[0] + c
        st.shape(fill, _rot(pet, ang) + o, line, lw)
        if vein:
            st.line(vein, _rot(mid[3:9], ang) + o, lw * 0.8)
    if core:
        st.disc(core, c, r * core_r)


def _gul(st, r, fill, line, lw=0.0005, n=5, spread=1.05, calyx=None, stamen=None, inner=None):
    """Mughal side-view blossom at the origin opening towards +y: fanned ogee-tipped petals (centre one on top), streaks, calyx"""
    order = sorted(range(n), key=lambda i: -abs(i - (n - 1) / 2))
    for i in order:
        u = (i - (n - 1) / 2) / max((n - 1) / 2, 1)
        L = r * (1 - 0.2 * abs(u))
        pet, mid = _blade(L, r * (0.74 - 0.14 * abs(u)), bend=-0.5 * u, a=0.9, b=0.5, n=20, tip=0.2)
        q = st.sub(0, 0, -u * spread)
        q.shape(fill, pet, line, lw)
        if inner:
            ip, _ = _blade(L * 0.5, r * 0.36, bend=-0.4 * u, a=0.9, b=0.5, n=12, tip=0.25)
            q.shape(inner, ip + mid[7] * 1.0)
        for da in ((0.0,) if abs(u) > 0.6 else (-0.22, 0.0, 0.22)):
            q.line(line, _rot(mid[2:8 if da else 9], da), lw * 0.75)
    if stamen:
        for j in range(-2, 3):
            a = math.pi / 2 - j * 0.27
            st.dot(stamen, (math.cos(a) * r * 1.2, math.sin(a) * r * 1.2 - 0.09 * r * abs(j)), r * 0.055)
    if calyx:
        for sgn in (-1, 1):
            sp_, _ = _blade(r * 0.42, r * 0.2, sgn * 0.9, 0.7, 1.1, 10)
            st.shape(calyx, _rot(sp_, sgn * 1.15) + (0, -r * 0.02), line, lw)
        cp, _ = _blade(r * 0.44, r * 0.5, 0, 0.5, 0.9, 12)
        st.shape(calyx, cp + (0, -r * 0.15), line, lw)


def _leafv(st, fill, line, L, W, bend=0.0, lw=0.0005, a=0.8, b=1.25, veins=0, rib=True):
    """a leaf at the stamp origin growing +y with outline and midrib (plus optional side veins)"""
    pl, mid = _blade(L, W, bend, a, b)
    st.shape(fill, pl, line, lw)
    if line and rib:
        st.line(line, mid[1:int(len(mid) * 0.82)], lw * 0.9)
        for j in range(veins):
            i = int(len(mid) * (0.2 + 0.5 * j / max(veins, 1)))
            tg = mid[i + 1] - mid[i]
            tg = tg / np.hypot(*tg)
            w = W * 0.5 * (1 - abs(i / len(mid) - 0.4))
            for sgn in (-1, 1):
                st.line(line, [mid[i], mid[i] + _rot([tg], sgn * 0.7)[0] * w * 0.62], lw * 0.7)


def _bud(st, fill, line, calyx=None, L=0.02, W=0.012, lw=0.0005):
    """closed bud at the origin pointing +y with two sepals"""
    bp, mid = _blade(L, W, 0, 0.6, 0.85, 16)
    st.shape(fill, bp, line, lw)
    if line:
        st.line(line, mid[5:12], lw * 0.8)
    if calyx:
        for sgn in (-1, 1):
            sp, _ = _blade(L * 0.5, W * 0.5, sgn * 0.5, 0.7, 1.2, 10)
            st.shape(calyx, _rot(sp, sgn * 0.45) + (0, -L * 0.04), line, lw)


def _branch(st, layer, p0, L, a0, bend, w0, w1, n=16, s_curve=0.0):
    """a tapering stem from p0; returns (points, heading at the end)"""
    pts, _ = _curve(L, bend, n, a0, s_curve)
    pts = pts + p0
    st.stroke(layer, pts, np.linspace(w0, w1, n))
    return pts, _heading(pts[-1] - pts[-2])


# ------------------------------------------------------------------------------------------------ designs: buta block prints
def _buta_keri(st, line, band, core, acc, detail=None, Ls=0.150, W=0.080, curl=3.8, lw=0.0011, inset=0.0052, scallop=True):
    """curled-tip paisley (keri): pearl border, outline, tinted band, solid inner keri with a flower and ascending leaves.
    detail=None reserves the inner drawing out of the core (band colour shows); otherwise it is over-printed in that block."""
    t, sp, nr, hw = _paisley(Ls, W, curl)
    sp = sp - (sp.min(0) + sp.max(0)) / 2 + (0.006, 0.012)
    body = _ribbon(sp, nr, hw)
    n = len(t)

    def put(pts):
        if detail:
            st.shape(detail, pts)
        else:
            st.poly(core, pts, 0)

    def putline(pts, w):
        if detail:
            st.line(detail, pts, w)
        else:
            st.line(core, pts, w, v=0)

    def putdot(c, r):
        if detail:
            st.disc(detail, c, r)
        else:
            st.dot(core, c, r, v=0)
    st.shape(band, body)
    st.poly(core, body)
    st.line(core, body, 2 * inset, v=0, closed=True)                 # erode -> inner keri
    if scallop:                                                      # scalloped edge of the inner keri
        for side in (1, -1):
            m = (hw > inset + 0.004) & (t < 0.80)
            pp, _ = _along(sp[m] + side * nr[m] * (hw[m] - inset)[:, None], 0.0050)
            for q in pp:
                st.dot(core, q, 0.00155, v=0)
    for side, tmax in ((1, 0.972), (-1, 0.705)):                     # pearl border
        m = (t > 0.012) & (t < tmax)
        pp, _ = _along(sp[m] + side * nr[m] * (hw[m] + 0.0031)[:, None], 0.0047)
        for q in pp:
            st.dot(line, q, 0.00135)
    st.dot(line, sp[0] - (0, 0.0031), 0.00135)
    st.line(line, body, lw, closed=True)
    i0 = int(np.argmax(hw)) + 3
    c = sp[i0]
    pet, _ = _blade(0.0118, 0.0074, 0, 0.95, 0.45, 12)
    for i in range(7):                                               # flower in the bulb
        ang = i * 2 * math.pi / 7 + 0.2
        put(_rot(pet, ang) + c + _rot([[0, 0.0040]], ang)[0])
    st.disc(acc, c, 0.0031)
    for dx, dy in ((-0.012, -0.021), (0.0, -0.0255), (0.012, -0.021)):   # seeds under the flower
        putdot(c + (dx, dy), 0.0013)
    for tt, sz in ((0.50, 1.0), (0.585, 0.84), (0.66, 0.68), (0.725, 0.52)):   # ascending leaf pairs
        i = int(tt * (n - 1))
        a0 = _heading((nr[i, 1], -nr[i, 0]))
        for sgn in (-1, 1):
            lf, _ = _blade(0.0128 * sz, 0.0054 * sz, sgn * 0.5, 0.8, 1.1, 12)
            put(_rot(lf, a0 - sgn * 0.85) + sp[i])
    putline(sp[i0 + 13:int(0.80 * n)], 0.0009)
    e = sp[-1]                                                       # tip finial: bud
    q = st.sub(e[0], e[1], _heading((nr[-1, 1], -nr[-1, 0])))
    bp, _ = _blade(0.0105, 0.0066, 0, 0.6, 0.85, 12)
    q.shape(acc, bp + (0, -0.002))
    b0 = sp[0] - (0, 0.0046)                                         # base: short stem, two out-curving leaves, a bud
    st.line(line, [b0, b0 - (0, 0.0125)], 0.0017)
    for sgn in (-1, 1):
        q = st.sub(b0[0], b0[1] - 0.0115, sgn * 1.0)
        lf, mid = _blade(0.030, 0.0105, -sgn * 1.0, 0.75, 1.3, 18)
        q.shape(line, lf)
        q.line(line, mid[2:13], 0.0008, v=0)
    q = st.sub(b0[0], b0[1] - 0.0125, math.pi)
    bp, _ = _blade(0.0115, 0.0074, 0, 0.6, 0.8, 12)
    q.shape(acc, bp)


def _sprig_small(st, stem, flower, r=0.0088, core=None):
    """filler buti: five-petal floret on a short curved stem with two leaves"""
    pts, _ = _branch(st, stem, np.array([0.004, -0.022]), 0.021, math.pi / 2 + 0.25, -0.3, 0.0013, 0.0009, 10)
    for sgn, i in ((1, 3), (-1, 5)):
        q = st.sub(pts[i][0], pts[i][1], sgn * 0.95)
        lf, _ = _blade(0.0105, 0.0042, -sgn * 0.3, 0.8, 1.1, 10)
        q.shape(stem, lf)
    _rosette(st, pts[-1] + (0, 0.004), r, 5, flower, ph=0.2, wide=0.9)
    st.disc(core or stem, pts[-1] + (0, 0.004), r * 0.27)


def _dots(st, layer, c, r, n=4, rad=0.0012, ph=math.pi / 4):
    for i in range(n):
        a = ph + i * 2 * math.pi / n
        st.dot(layer, (c[0] + math.cos(a) * r, c[1] + math.sin(a) * r), rad)


def _halfdrop(P, a, b=None):
    """half-drop lattice over the tile: yields (x, y, h) with h = 0 for the straight rows, 1 for the dropped ones"""
    b = b or a
    for i in range(int(round(P.T / a))):
        for j in range(int(round(P.T / b))):
            for h in (0, 1):
                yield (i + 0.5 * h + 0.25) * a, (j + 0.5 * h + 0.25) * b, h


def _design_buta_indigo(P):
    a = P.T / 2
    for x, y, h in _halfdrop(P, a):
        for st in P.place(x, y, 0.15, flip=bool(h)):
            _buta_keri(st.sub(sc=1.16), 'dark', 'tint', 'dark', 'clay')
        for st in P.place(x + a / 2, y + 0.006, 0.06, flip=not h):
            _sprig_small(st.sub(sc=1.3), 'dark', 'clay')
            _dots(st, 'dark', (0.002, -0.004), 0.036, 4, 0.0012, 0.5)
    c = P.paper('#f1eadb')
    P.ink(c, 'tint', '#8fa3bd', opacity=0.92, spread=0.3, pin=0.025, mottle=0.2, halo=0.1)
    P.ink(c, 'clay', '#c17a58', opacity=0.95, spread=0.26, pin=0.02, mottle=0.14)
    P.ink(c, 'dark', '#2b3f63', opacity=0.97, spread=0.2, thr=0.46, pin=0.012, mottle=0.12)
    return P.finish(c), {}


def _design_buta_teal(P):
    a = P.T / 2
    for x, y, h in _halfdrop(P, a):
        for st in P.place(x, y + 0.004, 0.14, flip=bool(h)):
            _buta_keri(st, 'ivory', 'mid', 'ochre', 'ivory', detail='ivory', Ls=0.176, W=0.078, curl=4.15, lw=0.0012)
        for st in P.place(x + a / 2, y, 0.05):
            _rosette(st, (0, 0), 0.0105, 8, 'ochre', a=0.9, b=0.9, wide=0.8)
            st.disc('ivory', (0, 0), 0.0026)
            _dots(st, 'ivory', (0, 0), 0.0185, 8, 0.0011, math.pi / 8)
    c = P.paper('#1f5257', mottle=0.03)
    P.ink(c, 'mid', '#35777a', opacity=0.9, spread=0.3, pin=0.02, mottle=0.25, halo=0.0)
    P.ink(c, 'ochre', '#cb9a3f', opacity=0.95, spread=0.24, pin=0.02, mottle=0.14, halo=0.05)
    P.ink(c, 'ivory', '#f1eadb', opacity=0.95, spread=0.2, thr=0.46, pin=0.02, mottle=0.14, halo=0.0)
    return P.finish(c, grain=0.03), {}


def _buta_shrub(st, leaf, gline, petal, pline, pale):
    """Mughal flowering-shrub buta: a leaning stem whose top bends over under a full blossom, a second blossom on an arching side
    stalk, a nodding bud, paired leaves and a tuft at the foot"""
    lw = 0.00055
    stem, _ = _curve(0.112, 0.95, 30, s_curve=-0.10)
    stem = stem + (-0.014, -0.060)
    st.stroke(gline, stem, np.linspace(0.0026, 0.0012, 30))
    for i, sgn, L, ang in ((3, 1, 0.050, 1.05), (3, -1, 0.046, 1.0), (11, 1, 0.034, 0.9), (9, -1, 0.032, 0.95), (21, 1, 0.022, 0.8)):
        a0 = _heading(stem[i + 1] - stem[i])
        q = st.sub(stem[i][0], stem[i][1], a0 + sgn * ang)
        _leafv(q, leaf, gline, L, L * 0.33, -sgn * 0.55, lw, veins=2 if L > 0.03 else 0)
    a0 = _heading(stem[9] - stem[8]) + math.pi / 2                                           # open blossom on an arching side stalk
    pts, hd = _branch(st, gline, stem[8], 0.052, a0 + 0.75, 0.5, 0.0014, 0.0009, 12)
    _gul(st.sub(pts[-1][0], pts[-1][1], hd), 0.019, petal, pline, lw, 5, 1.0, calyx=leaf, stamen=pline, inner=pale)
    a0 = _heading(stem[18] - stem[17]) + math.pi / 2                                         # nodding bud under the leaning top
    pts, hd = _branch(st, gline, stem[17], 0.040, a0 - 0.95, 0.75, 0.0013, 0.0008, 12)
    _bud(st.sub(pts[-1][0], pts[-1][1], hd), petal, pline, leaf, 0.021, 0.0125, lw)
    q = st.sub(stem[-1][0], stem[-1][1], _heading(stem[-1] - stem[-2]))                       # top blossom
    _gul(q, 0.027, petal, pline, lw, 5, 1.05, calyx=leaf, stamen=pline, inner=pale)
    f = stem[0]
    for ang, L in ((1.25, 0.02), (0.55, 0.017), (-0.5, 0.017), (-1.2, 0.02)):                  # tuft at the foot
        q = st.sub(f[0], f[1] - 0.001, ang)
        lf, _ = _blade(L, 0.0062, -ang * 0.4, 0.7, 1.2, 10)
        q.shape(gline, lf)


def _design_buta_ochre(P):
    a = P.T / 2
    for x, y, h in _halfdrop(P, a):
        for st in P.place(x, y, 0.15, flip=bool(h)):
            _buta_shrub(st.sub(0.004, 0, sc=1.22), 'sage', 'deep', 'ochre', 'tan', 'pale')
        for st in P.place(x + a / 2, y - 0.005, 0.04):
            _rosette(st, (0, 0), 0.0078, 4, 'ochre', ph=math.pi / 4, wide=0.8)
            st.disc('deep', (0, 0), 0.0017)
            _dots(st, 'sage', (0, 0), 0.0165, 4, 0.0013, 0)
    c = P.paper('#e6ead9')
    P.ink(c, 'sage', '#93a07f', opacity=0.94, spread=0.28, pin=0.02, mottle=0.18)
    P.ink(c, 'ochre', '#cb9a3f', opacity=0.94, spread=0.26, pin=0.02, mottle=0.16)
    P.ink(c, 'pale', '#ead9a4', opacity=0.9, spread=0.24, pin=0.02, mottle=0.1, halo=0.0)
    P.ink(c, 'tan', '#a06f2b', opacity=0.95, spread=0.18, thr=0.45, pin=0.012, mottle=0.12)
    P.ink(c, 'deep', '#5f7a5c', opacity=0.96, spread=0.18, thr=0.45, pin=0.012, mottle=0.12)
    return P.finish(c), {}


# ------------------------------------------------------------------------------------------------ designs: jaal trellises
def _plant_poppy(st, leaf, gline, petal, pline, bud, pale=None):
    """Mughal poppy plant: blossom on an S stem, two nodding buds, four leaves, a tuft"""
    lw = 0.00055
    stem, _ = _curve(0.100, 0.0, 22, s_curve=0.13)
    stem = stem + (0.0, -0.072)
    st.stroke(gline, stem, np.linspace(0.0026, 0.0013, 22))
    for i, sgn, L, ang in ((2, 1, 0.052, 1.0), (2, -1, 0.052, 1.0), (9, 1, 0.034, 0.85), (11, -1, 0.032, 0.85)):
        a0 = _heading(stem[i + 1] - stem[i])
        q = st.sub(stem[i][0], stem[i][1], a0 + sgn * ang)
        _leafv(q, leaf, gline, L, L * 0.34, -sgn * 0.6, lw, veins=2 if L > 0.04 else 0)
    for i, sgn in ((6, 1), (8, -1)):
        pts, hd = _branch(st, gline, stem[i], 0.050, math.pi / 2 + sgn * 0.35, -sgn * 0.75, 0.0014, 0.0009, 12)
        q = st.sub(pts[-1][0], pts[-1][1], hd)
        _bud(q, bud, pline, leaf, 0.019, 0.0115, lw)
    q = st.sub(stem[-1][0], stem[-1][1] - 0.002, _heading(stem[-1] - stem[-2]))
    _gul(q, 0.031, petal, pline, lw, 5, 1.05, calyx=leaf, stamen=bud, inner=pale)
    for ang, L in ((1.2, 0.017), (-1.2, 0.017)):
        q = st.sub(stem[0][0], stem[0][1], ang)
        lf, _ = _blade(L, 0.006, -ang * 0.4, 0.7, 1.2, 10)
        q.shape(gline, lf)


def _plant_lily(st, leaf, gline, petal, pline, core, pale=None, side=None):
    """three star-lilies on a fan of strap leaves (side: block of the two lower blossoms, default the same as the top one)"""
    lw = 0.00055
    f = np.array([0.0, -0.070])
    for ang, L, bend in ((0.62, 0.085, 0.75), (-0.62, 0.085, -0.75), (0.22, 0.062, 0.3), (-0.22, 0.062, -0.3)):
        q = st.sub(f[0], f[1], -ang)
        _leafv(q, leaf, gline, L, 0.0115, bend, lw, a=0.6, b=1.3)
    heads = []
    for ang, L, bend in ((0.0, 0.095, 0.0), (0.42, 0.082, 0.5), (-0.42, 0.082, -0.5)):
        pts, hd = _branch(st, gline, f, L, math.pi / 2 - ang, bend, 0.0022, 0.0011, 16)
        heads.append((pts[-1], hd))
    for (p, hd), r, pf in zip(heads[::-1], (0.0165, 0.0165, 0.021), (side or petal, side or petal, petal)):
        _rosette(st, p, r, 6, pf, pline, lw, core=None, ph=hd, a=0.9, b=0.8, wide=0.92, vein=pline)
        st.disc(core, p, r * 0.24)
        if pale:
            _dots(st, pale if pf == petal else petal, p, r * 0.42, 6, r * 0.07, hd + math.pi / 6)


def _design_jaal_sage(P):
    """ogee jaal: wavy vine stems that kiss at the cell tips (tied with a floret), a poppy or a lily plant in alternate cells"""
    T = P.T
    n, m = 3, 2
    Wc, H = T / n, T / m
    d = Wc / 2
    A = d / 2 * 0.93
    G = _Stamp(P, (0, 0, 0, 1, False), 7, mis=0.0003, tw=0.0)

    def gx(y):
        return np.cos(2 * math.pi * y / H) - 0.035 * np.cos(6 * math.pi * y / H)
    ys = np.linspace(-0.14 * T, 1.14 * T, 560)
    q = 8                                                            # leaf stations per stem period
    for k in range(-1, 2 * n + 2):
        sg = 1 if k % 2 == 0 else -1
        pts = np.stack([k * d + sg * A * gx(ys), ys], 1)
        G.line('pale', pts, 0.0074)
        G.line('sage', pts, 0.0034)
        for j in range(int(-0.14 * T / (H / q)) - 1, int(1.14 * T / (H / q)) + 1):
            jj = j % q
            if jj in (0, q // 2):                                    # leave room for the ties
                continue
            y = j * H / q
            x = k * d + sg * A * gx(y)
            tg = np.array([sg * A * (gx(y + 1e-4) - gx(y - 1e-4)) / 2e-4, 1.0])
            r = np.random.default_rng([k % (2 * n), j % (q * m), 5])
            for side in ((1, -1) if jj % 2 else ((1,) if (j + k) % 4 < 2 else (-1,))):
                st = G.sub(x, y, _heading(tg) + side * (0.78 + r.normal(0, 0.05)))
                L = (0.023 if jj % 2 else 0.017) * (1 + r.normal(0, 0.06))
                _leafv(st, 'sage', 'deep', L, L * 0.38, -side * 0.5, 0.0005)
    for i in range(n):                                               # ties where the stems kiss + plants in the cells
        for j in range(m):
            for h in (0, 1):
                kx, ky = (2 * i + 0.5 + h) * d, (j + 0.5 * h) * H
                for st in P.place(kx, ky, 0.04):
                    for ang in (0.5, -0.5, math.pi - 0.5, math.pi + 0.5):
                        _leafv(st.sub(0, 0, ang).sub(0, 0.006), 'sage', 'deep', 0.017, 0.0065, 0, 0.0005, rib=False)
                    _rosette(st, (0, 0), 0.0125, 6, 'clay', 'brown', 0.0005, ph=0, wide=0.8)
                    st.disc('ochre', (0, 0), 0.0034)
                for st in P.place(kx, ky + H / 2, 0.14):
                    if h == 0:
                        _plant_poppy(st.sub(0, 0.006, sc=1.24), 'sage', 'deep', 'clay', 'brown', 'ochre', 'blush')
                    else:
                        _plant_lily(st.sub(0, 0.004, sc=1.2), 'sage', 'deep', 'ochre', 'brown', 'clay', 'cream', side='cream')
    c = P.paper('#e4e3d0')
    P.ink(c, 'pale', '#cdd1b8', opacity=0.9, spread=0.3, pin=0.01, mottle=0.2, halo=0.0)
    P.ink(c, 'sage', '#8f9c7c', opacity=0.95, spread=0.24, pin=0.012, mottle=0.14)
    P.ink(c, 'clay', '#c17a58', opacity=0.95, spread=0.24, pin=0.012, mottle=0.14)
    P.ink(c, 'ochre', '#cb9a3f', opacity=0.95, spread=0.24, pin=0.012, mottle=0.14)
    P.ink(c, 'blush', '#e6bba4', opacity=0.9, spread=0.22, pin=0.01, mottle=0.1, halo=0.0)
    P.ink(c, 'cream', '#f1e3b4', opacity=0.9, spread=0.2, pin=0.01, mottle=0.1, halo=0.0)
    P.ink(c, 'brown', '#98533a', opacity=0.95, spread=0.17, thr=0.44, pin=0.008, mottle=0.1)
    P.ink(c, 'deep', '#687759', opacity=0.95, spread=0.17, thr=0.44, pin=0.008, mottle=0.1)
    return P.finish(c), {}


def _design_jaal_rose(P):
    """Mughal medallion jaal: a ribbon lattice of cusped (three-scallop) arcs enclosing lobed medallions with a poppy plant,
    lotus rosettes on the crossings and a star flower in the pointed cells between"""
    T = P.T
    n = 2
    a = T / n
    l = a / math.sqrt(2)
    A, B = 0.17 * l, 0.042 * l
    G = _Stamp(P, (0, 0, 0, 1, False), 9, mis=0.0003, tw=0.0)
    s = np.linspace(-0.25 * T * 1.42, 1.25 * T * 1.42, 1400)
    u = np.array([1, 1]) / math.sqrt(2)
    v = np.array([-1, 1]) / math.sqrt(2)
    ph = s / l
    sgn = np.where(np.floor(ph) % 2 == 0, 1.0, -1.0)
    disp = A * np.sin(math.pi * ph) + sgn * B * np.abs(np.sin(3 * math.pi * ph)) ** 0.8
    lines = []
    for k in range(-n - 1, n + 2):
        for fam in (1, -1):
            pts = s[:, None] * u + disp[:, None] * v + (0, k * a)
            if fam < 0:
                pts = pts * (1, -1) + (0, 2 * k * a)
            lines.append(pts)
    # ground block: the pointed cells between the medallions in a deeper blush, so the jaal still reads from across the room.
    # in each family's own (along, across) coordinates the lines are  across = (-1)^k disp(along) + k l ; the cell type is the
    # parity of the two band indices
    N = P.N
    M = G.X('tint').M
    ax = (np.arange(N, dtype=np.float32) + 0.5) / N * T
    X, Y = ax[None, :] - np.float32(M[0, 2]), (T - ax)[:, None] - np.float32(M[1, 2])
    r2 = np.float32(1 / math.sqrt(2))

    def bands(U, V):
        q = U / l
        d = (A * np.sin(math.pi * q) + np.where(np.floor(q) % 2 == 0, B, -B) * np.abs(np.sin(3 * math.pi * q)) ** 0.8).astype(np.float32)
        K = np.zeros(U.shape, np.int8)
        for k in range(-6, 7):
            K += V > (d if k % 2 == 0 else -d) + np.float32(k * l)
        return K
    odd = (bands((X + Y) * r2, (Y - X) * r2) + bands((X - Y) * r2, -(X + Y) * r2)) % 2 == 1
    sh = P['tint']
    sh.im = Image.fromarray((odd * 255).astype(np.uint8))
    sh.d = ImageDraw.Draw(sh.im)
    for pts in lines:
        G.line('clay', pts, 0.0084)
    for pts in lines:
        P['clay'].line(G.X('clay')(pts), 0.0050, 0)
        P['tint'].line(G.X('tint')(pts), 0.0058, 0)
        G.line('ivory', pts, 0.0054)
    for i in range(n):
        for j in range(n):
            for h in (0, 1):                                         # crossings: lotus rosette with four leaves
                for st in P.place((i + 0.5 * h) * a, (j + 0.5 * h) * a, 0.08):
                    for ang in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
                        q = st.sub(0, 0, ang)
                        _leafv(q.sub(0, 0.016), 'rose', 'deep', 0.036, 0.0135, 0.0, 0.0005, a=0.7, b=1.0, veins=2)
                    _rosette(st, (0, 0), 0.0225, 8, 'clay', 'deep', 0.0005, ph=math.pi / 8, a=0.9, b=0.5, wide=0.95)
                    _rosette(st, (0, 0), 0.0135, 8, 'ivory', None, ph=0, a=0.9, b=0.6, wide=0.8)
                    st.disc('deep', (0, 0), 0.0036)
            for st in P.place((i + 0.5) * a, j * a, 0.16):           # medallions: poppy plant
                _plant_poppy(st.sub(0, 0.012, sc=1.62), 'rose', 'deep', 'clay', 'deep', 'ivory', 'ivory')
            for st in P.place(i * a, (j + 0.5) * a, 0.07):           # pointed cells: star flower between four sprigs
                for ang in (math.pi / 4, 3 * math.pi / 4, 5 * math.pi / 4, 7 * math.pi / 4):
                    q = st.sub(0, 0, ang)
                    q.line('deep', [(0, 0.024), (0, 0.042)], 0.0009)
                    _bud(q.sub(0, 0.041), 'clay', 'deep', None, 0.014, 0.008, 0.0005)
                _rosette(st, (0, 0), 0.026, 8, 'ivory', 'clay', 0.0005, ph=0, a=0.9, b=0.85, wide=0.8)
                _rosette(st, (0, 0), 0.013, 8, 'rose', None, ph=math.pi / 8, a=0.9, b=0.6, wide=0.85)
                st.disc('deep', (0, 0), 0.0034)
    c = P.paper('#ecd6c6')
    P.ink(c, 'tint', '#d9b3a1', opacity=0.56, spread=0.3, pin=0.012, mottle=0.2, halo=0.05)
    P.ink(c, 'ivory', '#f6efe2', opacity=0.9, spread=0.28, pin=0.01, mottle=0.16, halo=0.0)
    P.ink(c, 'rose', '#d79f8d', opacity=0.94, spread=0.26, pin=0.012, mottle=0.16)
    P.ink(c, 'clay', '#c17a58', opacity=0.95, spread=0.22, pin=0.012, mottle=0.14)
    P.ink(c, 'deep', '#a0503a', opacity=0.95, spread=0.17, thr=0.44, pin=0.008, mottle=0.1)
    return P.finish(c), {}


_DESIGNS = {'buta_indigo': _design_buta_indigo, 'buta_teal': _design_buta_teal, 'buta_ochre': _design_buta_ochre,
            'jaal_sage': _design_jaal_sage, 'jaal_rose': _design_jaal_rose}


# ------------------------------------------------------------------------------------------------ painted foliage (palm papers)
class _Frame:
    """pixel block around one leaf with leaf coordinates: s = arc length along the (bent) midrib, n = signed lateral offset (px)"""
    __slots__ = ('box', 's', 'n', 'P', 'off')


class _Painter:
    """paints shaded leaves straight into a seamless canvas (work px, y down); everything wraps through modular indexing"""

    def __init__(s, T, size, ss, seed, ground):
        s.T, s.size, s.ss, s.N, s.seed = T, size, ss, size * ss, seed
        s.rng = np.random.default_rng(seed)
        s.c = np.empty((s.N, s.N, 3), np.float32)
        s.c[:] = _rgb(ground)
        s.gold = np.zeros((s.N, s.N), np.float32)
        s.tex = [_tnoise(1024, 3, 70, seed + 1, beta=1.0), _tnoise(1024, 2.4, 9, seed + 2), _tnoise(1024, 12, 200, seed + 3, beta=1.0)]

    def frame(s, base, ang, L, turn, reach, back=0.0):
        """leaf coordinates for a midrib starting at base (px), heading ang (image radians), length L, total clockwise turn 'turn'"""
        k = turn / L
        ts = np.linspace(-back * L, L, 28)
        if abs(k) > 1e-7:
            lx, ly = np.sin(k * ts) / k, (1 - np.cos(k * ts)) / k
        else:
            lx, ly = ts, ts * 0
        ca, sa = math.cos(ang), math.sin(ang)
        wx, wy = base[0] + ca * lx - sa * ly, base[1] + sa * lx + ca * ly
        x0, x1 = int(math.floor(wx.min() - reach)), int(math.ceil(wx.max() + reach))
        y0, y1 = int(math.floor(wy.min() - reach)), int(math.ceil(wy.max() + reach))
        x1, y1 = min(x1, x0 + s.N), min(y1, y0 + s.N)
        dx = (np.arange(x0, x1, dtype=np.float32) + 0.5 - base[0])[None, :]
        dy = (np.arange(y0, y1, dtype=np.float32) + 0.5 - base[1])[:, None]
        qx, qy = ca * dx + sa * dy, -sa * dx + ca * dy
        F = _Frame()
        F.box, F.P = (y0, y1, x0, x1), s
        F.off = s.rng.integers(0, 1024, 2)
        if abs(k) > 1e-7:
            R = 1.0 / k
            sg = 1.0 if R > 0 else -1.0
            F.s = (abs(R) * np.arctan2(qx, sg * (R - qy))).astype(np.float32)
            F.n = (sg * (abs(R) - np.hypot(qx, R - qy))).astype(np.float32)
        else:
            F.s, F.n = np.broadcast_to(qx, (y1 - y0, x1 - x0)).astype(np.float32), np.broadcast_to(qy, (y1 - y0, x1 - x0)).astype(np.float32)
        return F

    def t(s, F, k, a, b):
        """sample periodic texture k at leaf coordinates (a, b)"""
        return s.tex[k][(b.astype(np.int32) + int(F.off[1])) & 1023, (a.astype(np.int32) + int(F.off[0])) & 1023]

    def lay(s, F, alpha, rgb, shadow=0.42, gold=0.0, wash=False):
        """composite a leaf (alpha, rgb) onto the canvas with a soft drop shadow underneath"""
        y0, y1, x0, x1 = F.box
        N = s.N
        idx = np.ix_(np.arange(y0, y1) % N, np.arange(x0, x1) % N)
        sub = s.c[idx]
        if wash:                                                     # transparent watercolour glaze
            sub *= 1 - alpha[..., None] * (1 - rgb)
        else:
            if shadow:
                r = 5.0 * s.ss
                sh = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
                sh = np.roll(sh, (int(4.5 * s.ss), int(2.5 * s.ss)), (0, 1))
                sub *= (1 - shadow * sh * (1 - alpha))[..., None]
            a3 = alpha[..., None]
            sub = sub * (1 - a3) + rgb * a3
            g = s.gold[idx]
            s.gold[idx] = g * (1 - alpha) + (alpha * gold if np.isscalar(gold) else gold)
        s.c[idx] = sub


def _ramp(cols, v):
    """colour ramp lookup: cols (k,3), v array in [0,1] -> (..., 3)"""
    k = len(cols) - 1
    x = np.clip(v, 0, 1) * k
    i = np.minimum(x.astype(np.int32), k - 1)
    f = (x - i)[..., None]
    return cols[i] * (1 - f) + cols[i + 1] * f


def _pal(hexes, rib, toward=None, amt=0.0, gold=0.0):
    cols = np.stack([_rgb(h) for h in hexes])
    r = _rgb(rib)
    if toward is not None and amt:
        cols = cols * (1 - amt) + _rgb(toward) * amt
        r = r * (1 - amt) + _rgb(toward) * amt
    return dict(cols=cols.astype(np.float32), rib=r.astype(np.float32), gold=gold)


def _aa(d):
    return np.clip(d + 0.5, 0, 1)


def _leaf_banana(F, L, W, pal, R, tears=7, fold=1.0, gild=None):
    """banana / strelitzia blade: oblong, parallel side veins, torn flaps, pale midrib"""
    P, s, n = F.P, F.s, F.n
    u = s / L
    uu = np.clip(u, 0, 1)
    prof = np.clip(1 - np.abs(2 * uu - 1) ** 2.4, 0, 1) ** 0.6 * (1 - 0.12 * uu)
    prof = prof * (1 + 0.03 * np.sin(u * 37 + R.uniform(0, 6)))
    hw = 0.5 * W * prof
    an = np.abs(n)
    v = an / np.maximum(hw, 1e-3)
    alpha = _aa(hw - an) * (u > 0) * (u < 1)
    s0 = s - 0.16 * an - 0.20 * an * an / W
    side = n > 0
    seg = np.zeros_like(s)
    for _ in range(tears):
        sd = R.random() < 0.5
        tj, D, g = R.uniform(0.14, 0.9) * L, R.uniform(0.25, 0.92), R.uniform(0.004, 0.015) * L
        m = (side == sd)
        op = g * np.clip((v - (1 - D)) / D, 0, 1) ** 0.8
        alpha *= 1 - _aa(op - np.abs(s0 - tj)) * m * (op > 0)
        seg += (s0 > tj) * m * R.uniform(-0.09, 0.09) * _ss(v, 1 - D - 0.1, 1 - D + 0.25)
    rip = P.t(F, 0, s0 * 0.8, an * 0.05)
    fine = P.t(F, 1, s0 * 1.6, an * 0.18)
    lit = np.where(side, 1.0, -1.0) * fold
    val = 0.50 + 0.10 * lit + 0.11 * rip + 0.035 * fine + 0.22 * (uu - 0.5) - 0.14 * _ss(v, 0.5, 1.0) + seg
    val += 0.035 * np.sin(s0 * (2 * math.pi / max(7.0, 0.0105 * L)))
    val += 0.16 * np.exp(-((v - 0.4) / 0.22) ** 2) * (0.5 + 0.5 * lit) * (0.55 + 0.3 * rip)
    val += 0.10 * _ss(hw - an, 2.5 * P.ss, 0) * (v > 0.5)                      # thin light rim
    mw = 0.015 * L * (1 - 0.8 * uu) + 0.8
    rib = _aa(mw - np.where(s < -0.07 * L, np.hypot(s + 0.07 * L, an), an))     # midrib, running on as a short stalk with a rounded foot
    alpha = np.maximum(alpha, rib * (u <= 0))
    val -= 0.12 * np.exp(-((an - 1.8 * mw) / (1.2 * mw)) ** 2)                  # groove beside the midrib
    if gild is not None:                                                       # dark blade drawn with gilded veins, rim and midrib
        lam = max(10.0 * P.ss, 0.03 * L)
        ph = s0 / lam
        ln = _aa(0.9 * P.ss - np.abs(ph - np.floor(ph) - 0.5) * lam) * (v > 0.05) * (v < 0.97)
        gm = np.clip(ln + _aa(1.6 * P.ss - np.abs(hw - an - 1.6 * P.ss)) + rib, 0, 1) * (0.75 + 0.25 * np.clip(rip, -1, 1))
        rgb = _ramp(pal['cols'], 0.12 + 0.5 * (val - 0.5))
        g3 = gm[..., None]
        rgb = rgb * (1 - g3) + _ramp(gild['cols'], 0.6 + 0.25 * rip + 0.1 * fine) * g3
        return alpha, rgb, gm * alpha
    rgb = _ramp(pal['cols'], val)
    rgb = rgb * (1 - rib[..., None] * 0.92) + pal['rib'] * (rib[..., None] * 0.92)
    return alpha, rgb


def _leaf_frond(F, L, W, pal, R, nl=26, beta=0.95, droop=0.25, lw=0.46):
    """pinnate palm frond: tapering leaflets either side of a rachis"""
    P, s, n = F.P, F.s, F.n
    an = np.abs(n)
    side = (n > 0)
    cb, sb = math.cos(beta) / math.sin(beta), math.sin(beta)
    d = L / nl
    sa = s - an * cb + droop * an * an / W + side * (0.5 * d)
    i = np.floor(sa / d + 0.5)
    ua = np.clip(i * d / L, 0, 1)
    tab = R.uniform(0.82, 1.08, 256).astype(np.float32)
    tab2 = R.uniform(-1, 1, 256).astype(np.float32)
    ii = (i.astype(np.int32) + side * 97) & 255
    env = 0.5 * W * np.sin(math.pi * ua ** 0.72) ** 0.62 * tab[ii]
    t = an / np.maximum(env, 1e-3)
    off = (sa - i * d) * sb
    prof = np.clip(t, 0, 1) ** 0.22 * np.clip(1 - t, 0, 1) ** 0.85
    alpha = _aa(lw * d * sb * prof * 1.55 - np.abs(off)) * (i * d > 0.04 * L) * (i * d < L) * (t < 1)
    crease = np.where(off > 0, 1.0, -1.0) * np.where(side, 1.0, -1.0)
    fine = P.t(F, 1, an * 0.5, off * 3.0 + i * 13)
    val = 0.5 + 0.13 * crease + 0.17 * tab2[ii] + 0.16 * (t - 0.4) + 0.06 * fine + 0.08 * (ua - 0.5)
    uu = np.clip(s / L, 0, 1)
    rw = 0.0085 * L * (1 - 0.85 * uu) + 0.7
    rib = _aa(rw - np.where(s < -0.11 * L, np.hypot(s + 0.11 * L, an), an)) * (s < L * 0.985)      # rachis + stalk, rounded foot
    rgb = _ramp(pal['cols'], val)
    rc = 0.6 * pal['rib'] + 0.4 * pal['cols'][3]
    rgb = rgb * (1 - rib[..., None]) + rc * rib[..., None]
    return np.maximum(alpha, rib), rgb


def _leaf_monstera(F, L, W, pal, R, nv=6):
    """split-leaf monstera: heart-shaped blade cut between the side veins, holes near the midrib (base at s=0, tip at s=L)"""
    P, s, n = F.P, F.s, F.n
    an = np.abs(n)
    side = (n > 0)
    u = s / L
    uc = np.clip(u, 0, 1)
    e = np.clip(1 - ((u - 0.34) / 0.66) ** 2, 0, 1) ** 0.5 * (1 - 0.32 * uc ** 5)
    hw = 0.5 * W * e * (1 + 0.015 * np.sin(u * 23 + 1))
    v = an / np.maximum(hw, 1e-3)
    alpha = _aa(hw - an)
    alpha *= 1 - _aa((-u) * L * 0.36 + 0.006 * L - an) * (u < 0.02)             # basal sinus
    beta = 0.95
    cb, sb = math.cos(beta) / math.sin(beta), math.sin(beta)
    d = 1.30 * L / nv
    sa = s - an * cb - 0.35 * an * an / W + 0.30 * L
    fi = sa / d
    i = np.floor(fi)
    f = fi - i
    ii = (i.astype(np.int32) + side * 61) & 63
    org = ((i + 0.5) * d - 0.30 * L) / L                                       # where the split's vein pair leaves the midrib
    vin = R.uniform(0.2, 0.42, 64).astype(np.float32)
    vin[R.random(64) < 0.12] = 3.0
    gmx = R.uniform(0.2, 0.3, 64).astype(np.float32)
    op = gmx[ii] * d * sb * np.clip((v - vin[ii]) / (1 - vin[ii]), 0, 1) ** 0.5 * (org > 0.0) * (org < 0.8)
    alpha *= 1 - _aa(op - np.abs(f - 0.5) * d * sb) * (op > 0)
    hole = (R.random(64) < 0.62).astype(np.float32)
    hv = R.uniform(0.12, 0.2, 64).astype(np.float32)
    hd = ((f - 0.5) / 0.2) ** 2 + ((v - hv[ii]) / 0.06) ** 2
    alpha *= 1 - np.clip((1 - hd) * 5, 0, 1) * hole[ii] * (org > 0.1) * (org < 0.72)
    dv = np.minimum(f, 1 - f) * d * sb                                         # distance to the nearest side vein
    vw = (0.0055 * L) * np.clip(1 - v, 0, 1) + 0.6
    vein = _aa(vw - dv) * (v > 0.03) * (u > -0.2)
    broad = P.t(F, 2, s * 0.6, n * 0.6)
    fine = P.t(F, 1, sa * 1.3, an * 0.15)
    lit = np.where(side, 1.0, -1.0) * R.choice([-1.0, 1.0])
    val = 0.47 + 0.07 * lit + 0.17 * (f - 0.5) * (1 - 0.3 * v) + 0.05 * broad + 0.035 * fine + 0.2 * (uc - 0.45)
    val += 0.15 * np.exp(-((v - 0.5) / 0.22) ** 2) * (0.5 + 0.5 * lit) * (0.6 + 0.25 * broad)
    val += 0.10 * _ss(hw - an, 2.5 * P.ss, 0)
    mw = 0.011 * L * (1 - 0.8 * uc) + 0.8
    rib = np.maximum(_aa(mw - an) * (u > -0.01), vein * 0.8)
    rgb = _ramp(pal['cols'], val)
    rgb = rgb * (1 - rib[..., None] * 0.9) + pal['rib'] * (rib[..., None] * 0.9)
    return alpha, rgb


def _leaf_fan(F, L, W, pal, R, nseg=17, spread=1.75):
    """fan palm: pleated segments radiating from the hub, split and pointed at the rim (L = radius; W is not used, the fan is
    as wide as its spread makes it - the argument only keeps the leaf shaders' signatures alike)"""
    P, s, n = F.P, F.s, F.n
    r = np.hypot(s, n)
    th = np.arctan2(n, s)
    dl = 2 * spread / nseg
    fi = (th + spread) / dl
    i = np.floor(fi)
    f = fi - i
    ii = i.astype(np.int32) & 63
    tab = R.uniform(0.86, 1.06, 64).astype(np.float32)
    Rm = L * (1 - 0.20 * (th / spread) ** 2) * tab[ii]
    rs = R.uniform(0.42, 0.62) * Rm
    x = np.clip((r - rs) / np.maximum(Rm - rs, 1e-3), 0, 1)
    half = 0.5 * dl * r * (1 - 0.98 * x ** 1.25)                                 # half width of a segment (px) tapering to its tip
    alpha = _aa(half - np.abs(f - 0.5) * dl * r) * (np.abs(th) < spread) * (r < Rm) * (r > 0.035 * L)
    pleat = np.where(f > 0.5, 1.0, -1.0)
    fine = P.t(F, 1, r * 0.5, th * 300)
    rip = P.t(F, 0, r * 0.4, th * 80)
    val = 0.48 + 0.15 * pleat + 0.20 * (r / L - 0.5) + 0.05 * fine + 0.08 * rip + 0.10 * (tab[ii] - 0.96) * 8
    val -= 0.10 * np.exp(-((np.abs(f - 0.5) - 0.5) / 0.08) ** 2)
    crease = _aa(0.0035 * L * (1 - r / L) + 0.5 - np.abs(f - 0.5) * dl * r) * (r > 0.05 * L)
    pet = _aa(0.012 * L - np.where(s < -0.54 * L, np.hypot(s + 0.54 * L, n), np.abs(n))) * (s < 0.05 * L)   # petiole, rounded foot
    rgb = _ramp(pal['cols'], val)
    k = np.clip(crease * 0.7 + pet, 0, 1)[..., None]
    rgb = rgb * (1 - k) + pal['rib'] * k
    return np.maximum(alpha, pet), rgb


_GREENS = {
    'emerald': (('#132f27', '#1f4d3a', '#2f6f4f', '#4f9364', '#93c08a'), '#b5c98c'),
    'forest': (('#15332b', '#225140', '#2f6a52', '#48875f', '#7fae7c'), '#a3ba86'),
    'teal': (('#10302e', '#1b4c48', '#2a6a62', '#479084', '#8dbfae'), '#a9cdb9'),
    'olive': (('#22361f', '#3a552c', '#587839', '#7f9a4f', '#b4c27e'), '#cdd597'),
    'gold': (('#4a3a1b', '#755f2b', '#a08442', '#c2a660', '#dfca93'), '#eadba6'),
}


def _jungle(P, seed, layers, dim=0.0):
    """layered banana / palm / monstera planting over the whole tile. layers = [(grid, count, kinds, palettes, tone, scale, shadow)]:
    'count' leaves on a jittered grid x grid lattice, kinds / palettes dealt from the given decks, tone = blend towards the ground"""
    N, R = P.N, np.random.default_rng(seed)
    flow = _tnoise(N // 8, 50, 300, seed + 9)                                 # coherent growth directions
    ground = P.c[0, 0].copy()

    def pal(name, amt):
        h, rib = _GREENS[name]
        p = _pal(h, rib, ground, amt)
        if dim and name != 'gold':
            p['cols'] = p['cols'] * (1 - dim)
            p['rib'] = p['rib'] * (1 - dim)
        return p

    def grow(c, L, jit=0.3):
        a = -math.pi / 2 + 0.62 * float(flow[int(c[1] / 8) % (N // 8), int(c[0] / 8) % (N // 8)]) + R.normal(0, jit)
        return a, (c[0] - 0.5 * L * math.cos(a), c[1] - 0.5 * L * math.sin(a))

    def one(kind, c, sc, p, shadow, gold):
        pad = 14 * P.ss
        if kind in ('banana', 'gilt'):
            L = R.uniform(0.34, 0.43) * N * sc
            W = L * R.uniform(0.29, 0.34)
            a, b = grow(c, L)
            F = P.frame(b, a, L, R.normal(0, 0.4), 0.5 * W + pad)
            if kind == 'gilt':
                al, rgb, gold = _leaf_banana(F, L, W, pal('forest', 0.35), R, tears=int(R.integers(3, 7)), gild=p)
            else:
                al, rgb = _leaf_banana(F, L, W, p, R, tears=int(R.integers(4, 9)), fold=R.choice([-1.0, 1.0]))
        elif kind == 'frond':
            L, W = R.uniform(0.38, 0.47) * N * sc, R.uniform(0.21, 0.27) * N * sc
            a, b = grow(c, L)
            F = P.frame(b, a, L, R.normal(0, 0.5), 0.55 * W + pad, back=0.12)
            al, rgb = _leaf_frond(F, L, W, p, R, nl=int(R.integers(22, 30)), beta=R.uniform(0.85, 1.05), droop=R.uniform(0.1, 0.45))
        elif kind == 'fern':
            L, W = R.uniform(0.18, 0.25) * N * sc, R.uniform(0.055, 0.075) * N * sc
            a, b = grow(c, L, 0.55)
            F = P.frame(b, a, L, R.normal(0, 0.7), 0.55 * W + pad, back=0.1)
            al, rgb = _leaf_frond(F, L, W, p, R, nl=int(R.integers(26, 34)), beta=1.2, droop=0.1, lw=0.4)
        elif kind == 'monstera':
            L = R.uniform(0.2, 0.245) * N * sc
            W = L * R.uniform(0.9, 1.02)
            a = math.pi / 2 + R.normal(0, 0.8)
            b = (c[0] - 0.4 * L * math.cos(a), c[1] - 0.4 * L * math.sin(a))
            F = P.frame(b, a, L, R.normal(0, 0.12), 0.55 * W + pad, back=0.34)
            al, rgb = _leaf_monstera(F, L, W, p, R, nv=int(R.integers(5, 8)))
        else:                                                        # fan palm
            L = R.uniform(0.18, 0.225) * N * sc
            a, b = grow(c, L * 0.6, 0.45)
            F = P.frame(b, a, L, 0.0, L * 1.02 + pad, back=0.6)
            al, rgb = _leaf_fan(F, L, L, p, R, nseg=int(R.integers(15, 21)), spread=R.uniform(1.55, 1.95))
        P.lay(F, al.astype(np.float32), rgb.astype(np.float32), shadow=shadow, gold=gold)

    for g, count, kinds, pals, tone, sc, shadow in layers:
        jit = 0.34
        pts = [((i + 0.5 + R.uniform(-jit, jit)) / g * N, (j + 0.5 + R.uniform(-jit, jit)) / g * N) for i in range(g) for j in range(g)]
        R.shuffle(pts)
        kinds, pals = list(kinds), list(pals)
        R.shuffle(kinds)
        for q, c in enumerate(pts[:count]):
            pn = pals[int(R.integers(0, len(pals)))]
            one(kinds[q % len(kinds)], c, sc * R.uniform(0.92, 1.08), pal(pn, tone), shadow, 1.0 if pn == 'gold' else 0.0)


def _paint_finish(P, seed, grain=0.035, pitch=3.2, fine=0.6):
    n, ss = P.size, P.ss
    img = P.c.reshape(n, ss, n, ss, 3).mean((1, 3)) if ss > 1 else P.c
    gold = P.gold.reshape(n, ss, n, ss).mean((1, 3)) if ss > 1 else P.gold
    g = _linen(n, pitch, seed + 5, fine=fine)
    img = img * (1 + grain * np.clip(g, -2.5, 2.5))[..., None]
    img = img * 255 + np.random.default_rng(seed).uniform(-0.5, 0.5, img.shape).astype(np.float32)
    return np.clip(img + 0.5, 0, 255).astype(np.uint8), np.clip(gold * 255 + 0.5, 0, 255).astype(np.uint8)


def _design_palm(P0, ground, seed, layers, dim=0.0):
    P = _Painter(P0.T, P0.size, P0.ss, seed, ground)
    P.c *= (1 + 0.07 * _tnoise(P.N, 14 * P.ss, 120 * P.ss, seed + 4, beta=0.6))[..., None]
    _jungle(P, seed, layers, dim)
    img, gold = _paint_finish(P, seed)
    return img, {'gold': gold}


def _design_palm_dark(P0, seed=11):
    B, F, M, A = 'banana', 'frond', 'monstera', 'fan'
    return _design_palm(P0, '#1f3d36', seed, [
        (3, 9, (B, F, A, B, F, B, A, F, B), ('forest', 'teal'), 0.66, 1.15, 0.25),          # dark silhouettes
        (3, 9, (B, F, B, A, F, B, M, A, B), ('forest', 'teal', 'forest', 'emerald'), 0.3, 1.0, 0.42),
        (2, 3, ('gilt',), ('gold',), 0.0, 0.95, 0.45),                                       # dark leaves with gilded veins
        (3, 9, (B, M, B, M, A, F, B, M, A), ('emerald', 'emerald', 'forest', 'teal'), 0.0, 1.0, 0.5),   # hero leaves
        (2, 4, ('fern',), ('emerald', 'olive'), 0.08, 0.9, 0.4),
        (2, 3, ('fern',), ('gold',), 0.0, 0.95, 0.4),                                        # old-gold ferns on top
    ])


def _design_powder_palm(P0, seed=29):
    B, F, M, A = 'banana', 'frond', 'monstera', 'fan'
    return _design_palm(P0, '#15302a', seed, [
        (3, 9, (B, F, A, B, F, B, A, F, B), ('forest', 'teal'), 0.7, 1.2, 0.25),
        (4, 14, (B, F, B, A, F, B, M, A, B, F), ('forest', 'teal', 'forest', 'emerald'), 0.36, 0.92, 0.45),
        (2, 4, ('gilt',), ('gold',), 0.0, 0.9, 0.45),
        (4, 14, (B, M, B, M, A, F, B, M, A, B), ('emerald', 'forest', 'teal', 'teal'), 0.06, 0.88, 0.55),
        (3, 7, ('fern',), ('emerald', 'teal'), 0.1, 0.9, 0.45),
        (2, 4, ('fern',), ('gold',), 0.0, 0.85, 0.45),
    ], dim=0.14)


# ------------------------------------------------------------------------------------------------ watercolour botanical (leaf_light)
def _leaf_soft(F, L, W, pig, pig2, R, strength=0.7, a=0.8, b=1.2, nv=8):
    """one watercolour leaf: pigment pooled at the rim, lifted midrib and side veins, granulation; returns (density, pigment)"""
    P, s, n = F.P, F.s, F.n
    u = s / L
    uu = np.clip(u, 0, 1)
    um = a / (a + b)
    hw = 0.5 * W * uu ** a * (1 - uu) ** b / (um ** a * (1 - um) ** b)
    an = np.abs(n)
    edge = hw - an
    cov = _aa(edge) * (u > 0) * (u < 1)
    pool = 1 - _ss(edge, 0, 0.16 * W)
    bloom = P.t(F, 2, s * 0.7, n * 0.7)
    gran = P.t(F, 1, s * 1.4, n * 1.4)
    dens = strength * (0.6 + 0.34 * pool ** 1.6 + 0.13 * bloom + 0.05 * gran)
    mw = 0.011 * L * (1 - 0.7 * uu) + 0.6
    rib = _aa(mw - an)
    d = L / nv
    sa = (s - 0.8 * an) / d
    f = sa - np.floor(sa)
    vein = _aa(0.004 * L + 0.4 - np.minimum(f, 1 - f) * d * 0.78) * (an > mw) * _ss(edge, 0.0, 0.12 * W)
    dens = dens * (1 - 0.5 * rib - 0.28 * vein)
    k = _ss(0.45 * bloom + (uu - 0.5) * 1.3 + R.normal(0, 0.25), -0.7, 0.7)[..., None]
    return (cov * np.clip(dens, 0, 1)).astype(np.float32), (pig * (1 - k) + pig2 * k).astype(np.float32)


def _branch_soft(P, R, base, ang, L, turn, kind, pigs, strength=0.7, size=1.0):
    """a watercolour branch: thin stem with leaves down both sides (kind: 'olive' alternate lance leaves, 'euca' round pairs)"""
    k = turn / L
    ss, N = P.ss, P.N
    F = P.frame(base, ang, L, turn, 8 * ss)
    w = (0.0046 * L * (1 - 0.65 * np.clip(F.s / L, 0, 1)) + 0.8) * (0.35 + 0.65 * _ss(F.s, 0.0, 0.12 * L))   # brush lifts in at the foot
    al = _aa(w - np.where(F.s < 0, np.hypot(F.s, F.n), np.abs(F.n))) * (F.s < L) * (0.5 + 0.5 * _ss(F.s, 0.0, 0.18 * L))
    stem = _rgb(pigs[2])
    P.lay(F, (al * 0.66).astype(np.float32), np.broadcast_to(stem, al.shape + (3,)).astype(np.float32), wash=True)
    nl = max(4, int(L / ((0.047 if kind == 'olive' else 0.064) * N * size)))
    ca, sa = math.cos(ang), math.sin(ang)
    for j in range(nl + 1):
        t = 0.1 + 0.9 * j / nl
        sj = t * L
        lx, ly = (math.sin(k * sj) / k, (1 - math.cos(k * sj)) / k) if abs(k) > 1e-7 else (sj, 0.0)
        p = (base[0] + ca * lx - sa * ly, base[1] + sa * lx + ca * ly)
        tang = ang + k * sj
        sides = (1, -1) if (kind == 'euca' and j < nl) else ((1 if j % 2 else -1),)
        if j == nl:
            sides = (0,)
        for sd in sides:
            a1, a2 = _rgb(pigs[int(R.integers(0, 2))]), _rgb(pigs[int(R.integers(0, len(pigs)))])
            if kind == 'olive':
                Lf = 0.098 * N * size * (1 - 0.3 * t) * R.uniform(0.85, 1.15)
                Wf, pa, pb = Lf * 0.27, 0.75, 1.25
                la = tang + sd * (0.72 + R.normal(0, 0.1))
            else:
                Lf = 0.064 * N * size * (1 - 0.35 * t) * R.uniform(0.85, 1.15)
                Wf, pa, pb = Lf * 0.8, 0.62, 0.7
                la = tang + sd * (1.0 + R.normal(0, 0.12))
            F2 = P.frame(p, la, Lf, -sd * R.uniform(0.1, 0.5), 0.5 * Wf + 4 * ss)
            al, rgb = _leaf_soft(F2, Lf, Wf, a1, a2, R, strength * R.uniform(0.8, 1.1), pa, pb)
            P.lay(F2, al, rgb, wash=True)


def _design_leaf_light(P0, seed=54):
    """airy watercolour botanical: eucalyptus and olive branches, fern fronds and a few big pale leaves, glazed over each other"""
    P = _Painter(P0.T, P0.size, P0.ss, seed, '#f3ead6')
    N, R = P.N, np.random.default_rng(seed)
    P.c *= (1 + 0.006 * _tnoise(N, 10 * P.ss, 90 * P.ss, seed + 4))[..., None]
    flow = _tnoise(N // 8, 50, 300, seed + 9)
    sage, pale, grey, ochre, straw, blush, rose, teal = '#8f9c7c', '#b4c29c', '#98ab8b', '#c9a24f', '#d9c48a', '#dcb5a3', '#d79f8d', '#8ba59b'
    sets = [(sage, pale, '#7d8468', grey), (grey, sage, '#7d8468', teal), (straw, ochre, '#a08a55', pale), (blush, rose, '#b08a78', straw),
            (pale, teal, '#7d8468', sage), (sage, grey, '#7d8468', straw)]

    def spots(g, jit=0.3):
        pts = [((i + 0.5 + R.uniform(-jit, jit)) / g * N, (j + 0.5 + R.uniform(-jit, jit)) / g * N) for i in range(g) for j in range(g)]
        R.shuffle(pts)
        return pts

    def grow(c, L, jit=0.2):
        a = -math.pi / 2 + 0.42 * float(flow[int(c[1] / 8) % (N // 8), int(c[0] / 8) % (N // 8)]) + R.normal(0, jit)
        return a, (c[0] - 0.5 * L * math.cos(a), c[1] - 0.5 * L * math.sin(a))

    def big_leaf(c, pa, pb, strength, L):
        a, b = grow(c, L, 0.45)
        F = P.frame(b, a, L, R.normal(0, 0.4), 0.2 * L)
        al, rgb = _leaf_soft(F, L, L * R.uniform(0.3, 0.36), _rgb(pa), _rgb(pb), R, strength, 0.7, 0.9, nv=13)
        P.lay(F, al, rgb, wash=True)
    for c in spots(2, 0.4):                                          # pale ghost leaves far behind
        big_leaf(c, straw, blush, 0.2, R.uniform(0.36, 0.44) * N)
    deck = ['euca', 'olive', 'fern', 'olive', 'euca', 'fern', 'olive', 'euca', 'big']
    for q, c in enumerate(spots(3)):                                 # the main planting
        ps = sets[q % len(sets)]
        kind = deck[q]
        if kind == 'fern':
            L, W = R.uniform(0.36, 0.46) * N, R.uniform(0.14, 0.18) * N
            a, b = grow(c, L)
            F = P.frame(b, a, L, R.normal(0, 0.5), 0.55 * W + 8 * P.ss, back=0.1)
            p = dict(cols=np.stack([_rgb(ps[1]), _rgb(ps[0]), _rgb(ps[0]), _rgb(ps[3]), _rgb(ps[1])]).astype(np.float32), rib=_rgb(ps[2]), gold=0)
            al, rgb = _leaf_frond(F, L, W, p, R, nl=int(R.integers(17, 22)), beta=1.0, droop=0.3, lw=0.42)
            dens = (0.62 + 0.12 * P.t(F, 2, F.s * 0.7, F.n * 0.7)) * (0.4 + 0.6 * _ss(F.s, -0.12 * L, 0.02 * L))   # stalk fades out
            P.lay(F, (al * np.clip(dens, 0, 1)).astype(np.float32), rgb.astype(np.float32), wash=True)
        elif kind == 'big':
            big_leaf(c, blush, rose, 0.5, R.uniform(0.26, 0.3) * N)
        else:
            L = R.uniform(0.44, 0.58) * N
            a, b = grow(c, L)
            _branch_soft(P, R, b, a, L, R.normal(0, 0.45), kind, ps, R.uniform(0.7, 0.85))
    for q, c in enumerate(spots(2, 0.42)):                           # a second, lighter veil of small sprigs
        ps = sets[(q + 2) % len(sets)]
        L = R.uniform(0.26, 0.34) * N
        a, b = grow(c, L, 0.35)
        _branch_soft(P, R, b, a, L, R.normal(0, 0.6), 'euca' if q % 2 else 'olive', ps, R.uniform(0.42, 0.55), size=0.72)
    img, _ = _paint_finish(P, seed, grain=0.02, pitch=4.0, fine=1.4)
    return img, {}


_DESIGNS.update(palm_dark=_design_palm_dark, powder_palm=_design_powder_palm, leaf_light=_design_leaf_light)


# ------------------------------------------------------------------------------------------------ generation
def generate(keys=None, size=2048, ss=2, force=True, verbose=True):
    """Draw the wallpapers as seamless size x size PNGs (drawn at ss x and box-downsampled) into S/assets/wall and write manifest.json.
    keys: iterable of keys (default all). force=False keeps existing files. Returns the manifest dict."""
    _need()
    import time
    os.makedirs(WALL_DIR, exist_ok=True)
    mpath = os.path.join(WALL_DIR, 'manifest.json')
    man = json.load(open(mpath)) if os.path.exists(mpath) else {}
    gp = os.path.join(WALL_DIR, GRAIN_FILE)
    if force or not os.path.exists(gp):
        g = _linen(1024, 5.6, 77)
        Image.fromarray(np.clip(128 + 46 * g, 0, 255).astype(np.uint8)).save(gp)
    for key in (keys or KEYS):
        if key not in _DESIGNS:
            continue
        spec = SPECS[key]
        path = os.path.join(WALL_DIR, key + '.png')
        if force or not os.path.exists(path):
            t0 = time.time()
            _NC.clear()
            P = _Press(spec['repeat_m'], size, ss, _crc(key) % 9973)
            img, extra = _DESIGNS[key](P)
            Image.fromarray(img).save(path)
            for name, arr in extra.items():
                Image.fromarray(arr).save(os.path.join(WALL_DIR, f'{key}_{name}.png'))
            _NC.clear()
            if verbose:
                print(f'wallpaper {key}: {img.shape[1]}x{img.shape[0]} px in {time.time() - t0:.1f}s -> {path}', flush=True)
        e = dict(file=key + '.png', repeat_m=spec['repeat_m'], description=spec['description'], room=spec['room'], accent=spec['accent'],
                 ground=spec['ground'], grain=GRAIN_FILE, grain_repeat_m=GRAIN_REPEAT_M)
        if os.path.exists(os.path.join(WALL_DIR, key + '_gold.png')):
            e['gold'] = key + '_gold.png'
        man[key] = e
    man = {k: man[k] for k in KEYS if k in man}
    json.dump(man, open(mpath, 'w'), indent=1)
    return man


def manifest():
    """the manifest written by generate(): {key: {file, repeat_m, description, room, accent, ground, grain, grain_repeat_m[, gold]}}"""
    p = os.path.join(WALL_DIR, 'manifest.json')
    return json.load(open(p)) if os.path.exists(p) else {}


def preview(key, px=1000, crop=False):
    """2x2 tiled preview (to check the seams) -> S/assets/thumbs/wall_<key>.jpg"""
    _need()
    im = Image.open(os.path.join(WALL_DIR, key + '.png')).convert('RGB')
    w, h = im.size
    big = Image.new('RGB', (2 * w, 2 * h))
    for i in (0, 1):
        for j in (0, 1):
            big.paste(im, (i * w, j * h))
    os.makedirs(THUMB_DIR, exist_ok=True)
    out = os.path.join(THUMB_DIR, f'wall_{key}.jpg')
    big.resize((px, px), Image.LANCZOS).save(out, quality=92)
    if crop:                                                         # 1:1 crop across the four-corner seam, for close inspection
        os.makedirs(os.path.join(S, 'tmp_wallpapers'), exist_ok=True)
        big.crop((w - 500, h - 500, w + 500, h + 500)).save(os.path.join(S, 'tmp_wallpapers', f'crop_{key}.jpg'), quality=93)
    return out


# ------------------------------------------------------------------------------------------------ Blender side
def make_wallpaper_material(key, repeat_m=None, offset=(0.0, 0.0, 0.0), coord='Object'):
    """get-or-create the bpy material 'Wallpaper <key>'.
    The paper image is box-projected on OBJECT coordinates (no UVs needed) so that one repeat = repeat_m metres and the pattern stands
    upright on vertical walls (image up = +Z); matte paper (roughness ~0.9), a faint linen-tooth bump, and for the palm papers a
    gold mask that makes the gilded leaves slightly metallic / glossier.
      repeat_m  override the manifest repeat (metres per tile)
      offset    (x, y, z) metres: slide the pattern, e.g. to centre a motif on a wall
      coord     'Object' (default) | 'Generated' | 'UV' | 'World' ('World' projects from world position + world normal, so it also
                works on rotated / joined wall meshes and keeps the pattern continuous across separate wall objects)
    Non-default arguments get their own material name ('Wallpaper <key> r0.6 ...'). Images are generated on demand if missing."""
    import bpy
    if key not in SPECS:
        raise KeyError(f'unknown wallpaper {key!r}; choose from {KEYS}')
    e = manifest().get(key)
    if e is None or not os.path.exists(os.path.join(WALL_DIR, e['file'])):
        e = generate([key], force=False)[key]
    rep = float(repeat_m or e['repeat_m'])
    off = tuple(float(v) for v in offset)
    name = f'Wallpaper {key}'
    if repeat_m and abs(rep - e['repeat_m']) > 1e-6:
        name += f' r{rep:g}'
    if any(abs(v) > 1e-9 for v in off):
        name += ' o{:g},{:g},{:g}'.format(*off)
    if coord != 'Object':
        name += ' ' + coord
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, lk = nt.nodes, nt.links
    p = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    flat = coord == 'World'
    if flat:                                                         # world-space wall projection: v = z, u = the horizontal axis
        def math_node(op, a, b=None):                                # of the wall, signed so the print reads un-mirrored from the room
            n = N.new('ShaderNodeMath')
            n.operation = op
            for i, v in enumerate((a, b)):
                if v is None:
                    continue
                if isinstance(v, (int, float)):
                    n.inputs[i].default_value = v
                else:
                    lk.new(v, n.inputs[i])
            return n.outputs[0]
        geo = N.new('ShaderNodeNewGeometry')
        sh = N.new('ShaderNodeVectorMath')
        sh.operation = 'SUBTRACT'
        sh.inputs[1].default_value = off
        lk.new(geo.outputs['Position'], sh.inputs[0])
        sp, sn = N.new('ShaderNodeSeparateXYZ'), N.new('ShaderNodeSeparateXYZ')
        lk.new(sh.outputs[0], sp.inputs[0])
        lk.new(geo.outputs['True Normal'], sn.inputs[0])
        nx, ny = sn.outputs['X'], sn.outputs['Y']
        u_x = math_node('MULTIPLY', sp.outputs['Y'], math_node('SIGN', nx))                              # wall facing +-X
        u_y = math_node('MULTIPLY', sp.outputs['X'], math_node('MULTIPLY', math_node('SIGN', ny), -1.0))  # wall facing +-Y
        mx = N.new('ShaderNodeMix')
        mx.data_type = 'FLOAT'
        lk.new(math_node('GREATER_THAN', math_node('ABSOLUTE', nx), math_node('ABSOLUTE', ny)), mx.inputs[0])
        lk.new(u_y, mx.inputs[2])
        lk.new(u_x, mx.inputs[3])
        cb = N.new('ShaderNodeCombineXYZ')
        lk.new(mx.outputs[0], cb.inputs['X'])
        lk.new(sp.outputs['Z'], cb.inputs['Y'])
        src = cb.outputs[0]
        off = (0.0, 0.0, 0.0)
    else:
        tc = N.new('ShaderNodeTexCoord')
        src = tc.outputs[coord]

    def tex(fname, tile, colorspace, shift=(0.0, 0.0, 0.0)):
        mp = N.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1 / tile, 1 / tile, 1 / tile)
        mp.inputs['Location'].default_value = tuple(-v / tile for v in shift)
        lk.new(src, mp.inputs['Vector'])
        t = N.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(os.path.join(WALL_DIR, fname), check_existing=True)
        t.image.colorspace_settings.name = colorspace
        if not flat and coord != 'UV':
            t.projection = 'BOX'
            t.projection_blend = 0.0
        lk.new(mp.outputs['Vector'], t.inputs['Vector'])
        return t
    col = tex(e['file'], rep, 'sRGB', off)
    lk.new(col.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.9
    if 'Sheen Weight' in p.inputs:
        p.inputs['Sheen Weight'].default_value = 0.06
    gf = e.get('grain', GRAIN_FILE)
    if os.path.exists(os.path.join(WALL_DIR, gf)):                   # linen / paper tooth
        g = tex(gf, e.get('grain_repeat_m', GRAIN_REPEAT_M), 'Non-Color')
        b = N.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = 0.22
        b.inputs['Distance'].default_value = 0.0005
        lk.new(g.outputs['Color'], b.inputs['Height'])
        lk.new(b.outputs['Normal'], p.inputs['Normal'])
    if e.get('gold') and os.path.exists(os.path.join(WALL_DIR, e['gold'])):   # gilded touches: a little metal, a little gloss
        gm = tex(e['gold'], rep, 'Non-Color', off)
        mr = N.new('ShaderNodeMapRange')
        mr.inputs['To Min'].default_value = 0.9
        mr.inputs['To Max'].default_value = 0.42
        lk.new(gm.outputs['Color'], mr.inputs['Value'])
        lk.new(mr.outputs[0], p.inputs['Roughness'])
        mm = N.new('ShaderNodeMath')
        mm.operation = 'MULTIPLY'
        mm.inputs[1].default_value = 0.7
        lk.new(gm.outputs['Color'], mm.inputs[0])
        lk.new(mm.outputs[0], p.inputs['Metallic'])
    m['wallpaper_key'] = key
    m['repeat_m'] = rep
    return m


def make_wall_panel(key, w=3.0, h=2.9, t=0.04, sideboard=False):
    """test / demo piece: a w x h wall panel carrying the paper (standing on z=0, centred in x, papered face at y=0 looking to -Y).
    sideboard=True adds a 0.9 m high dark-teak box in front for scale. Returns the root Empty (root['dims'] = (w, t, h))."""
    import common as C
    root = C.new_root(f'WallPanel {key}')
    panel = C.box(f'wallpanel_{key}', (w, t, h), (0, t / 2, h / 2), make_wallpaper_material(key))
    parts = [panel]
    if sideboard:
        teak = C.mat('WP demo teak', '#4a2c1a', 0.45)
        parts.append(C.box(f'wallpanel_{key}_sideboard', (1.7, 0.45, 0.75), (0, -0.26, 0.495), teak, bevel=0.012))
        parts.append(C.box(f'wallpanel_{key}_top', (1.76, 0.49, 0.03), (0, -0.26, 0.885), teak, bevel=0.008))
        for sx in (-0.78, 0.78):
            for sy in (-0.43, -0.09):
                parts.append(C.box(f'wallpanel_{key}_leg', (0.05, 0.05, 0.12), (sx, sy, 0.06), teak, bevel=0.006))
    C.adopt(root, *parts)
    root['dims'] = (w, t, h)
    return root


def swap_scene_wallpapers(mapping=None, coord='Object'):
    """Replace the crude wallpaper materials of an imported plan (material names 'Wallpaper 1'..'Wallpaper 7', see ACCENT_KEYS; plus
    'Paint Powder Room' -> powder_palm) on every object of the current scene. mapping: {old material name: key} to override.
    Returns the number of material slots changed."""
    import bpy
    mp = dict(ACCENT_KEYS)
    mp['Paint Powder Room'] = 'powder_palm'
    mp.update(mapping or {})
    n = 0
    for o in bpy.context.scene.objects:
        for sl in getattr(o, 'material_slots', ()):
            if sl.material is None:
                continue
            base = sl.material.name.rsplit('.', 1)[0] if sl.material.name[-3:].isdigit() and '.' in sl.material.name else sl.material.name
            if base in mp:
                sl.material = make_wallpaper_material(mp[base], coord=coord)
                n += 1
    return n


def panel_thumb(key, name=None, views=('front', 'persp')):
    """render the check thumbnail of one paper: 3 x 2.9 m panel + sideboard -> S/assets/thumbs/wallpanel_<key>.jpg"""
    import common as C
    C.reset_scene()
    root = make_wall_panel(key, sideboard=True)
    return C.thumb([root], name or f'wallpanel_{key}', views=views)


if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    args = sys.argv[1:]
    if args and args[0] in ('gen', 'draft'):                         # python3 wallpapers.py gen [keys]   (draft = 1024 px)
        ks = [a for a in args[1:] if a in SPECS] or list(KEYS)
        generate(ks, size=1024 if args[0] == 'draft' else 2048)
        for k in ks:
            print(preview(k, crop=True))
    elif args and args[0] == 'thumbs':                               # python3 wallpapers.py thumbs [keys]
        for k in ([a for a in args[1:] if a in SPECS] or list(KEYS)):
            panel_thumb(k)
    else:                                                            # demo: every paper on a 3 x 2.9 m panel, two rows of four
        import common as C
        C.reset_scene()
        generate(force=False)
        roots = []
        for i, k in enumerate(KEYS):
            r = make_wall_panel(k, sideboard=True)
            r.location = ((i % 4) * 3.3, 0, (1 - i // 4) * 3.2)
            roots.append(r)
        C.thumb(roots, 'proc_wallpapers', views=('front',))
