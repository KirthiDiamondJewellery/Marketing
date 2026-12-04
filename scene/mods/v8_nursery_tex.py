"""Textures for v8_nursery (pure PIL/numpy, deterministic):
   python3 v8_nursery_tex.py [outdir]  ->  v8_nursery_mural.png, v8_nursery_rug.png
Mural: a hand-painted Indian / chinoiserie garden on warm cream (palms, fruit trees, deer, flamingos, blossoms in sage, blush and
ochre) laid out along the room's wall chain (u in metres, continuous round the corners), PX px per metre, covering z 0.90..2.90 m.
Chain (see v8_nursery.WALL_CHAIN): u 0 = joinery / north wall corner, running west along the north wall, south along the west
wall, east along the south wall and north along the east wall strip to the joinery side."""
import math, os, sys, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

PX = 360                 # px per metre in the final image
SS = 2                   # supersampling
Z0, Z1 = 0.90, 2.90
CHAIN_LEN = 12.24
C = dict(cream=(240, 231, 212), paper2=(233, 222, 200), sage=(150, 166, 128), sage_d=(103, 122, 88), sage_l=(190, 200, 170),
         olive=(112, 118, 72), blush=(222, 160, 158), rose=(196, 104, 110), pink=(232, 150, 150), ochre=(210, 160, 72),
         ochre_d=(176, 120, 52), trunk=(128, 100, 74), trunk_d=(92, 72, 56), deer=(184, 124, 78), deer_l=(232, 206, 170),
         ink=(96, 84, 70), hill=(200, 208, 180), hill2=(182, 196, 162), water=(214, 222, 214))


class Canvas:
    def __init__(self, w_m, z0, z1, px):
        self.px = px * SS; self.z1 = z1
        self.W = int(round(w_m * self.px)); self.H = int(round((z1 - z0) * self.px))
        self.im = Image.new('RGBA', (self.W, self.H), C['cream'] + (255,)); self.d = ImageDraw.Draw(self.im, 'RGBA')

    def P(self, u, z): return (u * self.px, (self.z1 - z) * self.px)
    def s(self, m): return m * self.px

    def poly(self, pts, fill, outline=None, w=0.0):
        q = [self.P(*p) for p in pts]; self.d.polygon(q, fill=fill)
        if outline and w: self.d.line(q + [q[0]], fill=outline, width=max(1, int(self.s(w))), joint='curve')

    def line(self, pts, col, w):
        self.d.line([self.P(*p) for p in pts], fill=col, width=max(1, int(self.s(w))), joint='curve')

    def ell(self, u, z, ru, rz, fill, outline=None, w=0.0):
        a, b = self.P(u - ru, z + rz), self.P(u + ru, z - rz)
        self.d.ellipse([a, b], fill=fill, outline=outline, width=max(0, int(self.s(w))))


def A(c, a=255): return tuple(c) + (int(a),)


def jit(rnd, c, k=10):
    return tuple(max(0, min(255, v + rnd.randint(-k, k))) for v in c)


def bez(p0, p1, p2, n=20):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
            for t in (i / n for i in range(n + 1))]


def leaf(cv, u, z, L, W, ang, col, rnd, outline=None):
    """lanceolate leaf from (u,z) along angle ang"""
    ca, sa = math.cos(ang), math.sin(ang); pts = []
    for i in range(9):
        t = i / 8; w = W * math.sin(math.pi * t) ** 0.8
        pts.append((t * L, w))
    pts += [(t, -w) for (t, w) in reversed(pts[1:-1])]
    q = [(u + x * ca - y * sa, z + x * sa + y * ca) for x, y in pts]
    cv.poly(q, A(jit(rnd, col, 12), 235), outline=A(outline or C['sage_d'], 140), w=0.0012)


def hills(cv, rnd, w_m):
    # far wash hills, near hills, a soft lake band
    for zbase, amp, col, alpha, f in ((1.32, 0.10, C['hill'], 120, 0.9), (1.10, 0.12, C['hill2'], 150, 1.4), (0.97, 0.06, C['sage_l'], 170, 2.3)):
        ph = rnd.uniform(0, 6); pts = [(0, Z0 - 0.1)]
        for i in range(int(w_m * 20) + 1):
            u = i / 20; z = zbase + amp * (0.6 * math.sin(u * f + ph) + 0.4 * math.sin(u * f * 2.7 + ph * 1.3))
            pts.append((u, z))
        pts.append((w_m, Z0 - 0.1)); cv.poly(pts, A(col, alpha))
        cv.line(pts[1:-1], A(C['sage_d'], 70), 0.0012)
    for i in range(int(w_m * 3)):      # water streaks
        u = rnd.uniform(0, w_m); z = rnd.uniform(1.02, 1.18); cv.line([(u, z), (u + rnd.uniform(0.08, 0.25), z)], A(C['water'], 150), 0.003)


def palm(cv, rnd, u, z, h, lean=0.06):
    top = (u + lean, z + h); mid = (u + lean * 0.2 - 0.03, z + h * 0.5); trunk = bez((u, z), mid, top, 30)
    for i, (p, q) in enumerate(zip(trunk, trunk[1:])):
        w = 0.035 * (1 - 0.45 * i / 30); cv.line([p, q], A(C['trunk'], 255), w)
        if i % 2 == 0: cv.line([(p[0] - w / 2, p[1]), (p[0] + w / 2, p[1] + 0.006)], A(C['trunk_d'], 200), 0.0025)
    angs = [-15, 15, 40, 62, 82, 98, 118, 140, 165, 195]
    for k, ad in enumerate(angs):
        a = math.radians(ad + rnd.uniform(-5, 5)); L = h * rnd.uniform(0.30, 0.38)
        hz = 1 - max(0.0, math.sin(a))                               # 0 = upright frond, 1 = horizontal / drooping
        tip = (top[0] + L * math.cos(a) * 0.95, top[1] + L * math.sin(a) * 0.6 - L * 0.45 * hz - 0.05 * L)
        ctrl = (top[0] + L * 0.55 * math.cos(a), top[1] + L * (0.35 + 0.25 * math.sin(a)))
        sp = bez(top, ctrl, tip, 16); cv.line(sp, A(C['sage_d'], 255), 0.0035)
        for j in range(2, 16):
            p = sp[j]; dx, dz = sp[j][0] - sp[j - 1][0], sp[j][1] - sp[j - 1][1]; ang = math.atan2(dz, dx)
            ll = 0.10 * (1 - j / 19) * (h / 1.2)
            for sgn in (1, -1):
                la = ang + sgn * 0.9; la = la + 0.45 * (-math.pi / 2 - la) * 0.35      # leaflets hang a little
                leaf(cv, p[0], p[1], ll, 0.007, la, C['sage'] if (k + j) % 3 else C['sage_d'], rnd)
    for k in range(5): cv.ell(top[0] + rnd.uniform(-0.03, 0.03), top[1] - 0.02 - rnd.uniform(0, 0.03), 0.012, 0.012, A(C['ochre'], 230))


def fruit_tree(cv, rnd, u, z, h, fruit=C['ochre']):
    branches = []
    def grow(p, ang, L, w, d):
        q = (p[0] + L * math.cos(ang), p[1] + L * math.sin(ang)); m = ((p[0] + q[0]) / 2 + rnd.uniform(-0.03, 0.03), (p[1] + q[1]) / 2)
        cv.line(bez(p, m, q, 8), A(C['trunk'], 255), w); branches.append(q)
        if d > 0:
            for da in (-0.55, 0.5) + ((0.0,) if d > 2 else ()):
                grow(q, ang + da + rnd.uniform(-0.2, 0.2), L * rnd.uniform(0.62, 0.78), w * 0.68, d - 1)
    grow((u, z), math.pi / 2 + rnd.uniform(-0.1, 0.1), h * 0.34, 0.03, 4)
    for q in branches[3:]:
        for k in range(7):
            leaf(cv, q[0] + rnd.uniform(-0.05, 0.05), q[1] + rnd.uniform(-0.05, 0.05), rnd.uniform(0.035, 0.05), 0.012, rnd.uniform(0, 6.28),
                 C['olive'] if k % 3 == 0 else C['sage_d'], rnd)
        for k in range(2):
            fu, fz = q[0] + rnd.uniform(-0.05, 0.05), q[1] + rnd.uniform(-0.06, 0.02)
            cv.ell(fu, fz, 0.016, 0.019, A(jit(rnd, fruit, 12), 245), outline=A(C['ochre_d'], 200), w=0.0015)


def blossom(cv, rnd, u, z, h, col=None):
    col = col or C['blush']
    for k in range(rnd.randint(3, 5)):
        a = math.pi / 2 + rnd.uniform(-0.6, 0.6); L = h * rnd.uniform(0.6, 1.0)
        tip = (u + L * math.cos(a), z + L * math.sin(a)); sp = bez((u, z), (u + L * 0.2 * math.cos(a) + rnd.uniform(-0.05, 0.05), z + L * 0.6), tip, 14)
        cv.line(sp, A(C['trunk_d'], 220), 0.0035)
        for j in range(3, 15, 2):
            p = sp[j]
            if rnd.random() < 0.6: leaf(cv, p[0], p[1], 0.035, 0.009, a + rnd.choice((-1, 1)) * 0.9, C['sage'], rnd)
            if rnd.random() < 0.55:
                c2 = jit(rnd, col if rnd.random() < 0.7 else C['rose'], 14)
                for pp in range(5):
                    t = pp * 2 * math.pi / 5; cv.ell(p[0] + 0.011 * math.cos(t), p[1] + 0.011 * math.sin(t), 0.009, 0.009, A(c2, 230))
                cv.ell(p[0], p[1], 0.005, 0.005, A(C['ochre'], 255))


def tuft(cv, rnd, u, z, h, col=None):
    for k in range(9):
        a = math.pi / 2 + (k - 4) * 0.22 + rnd.uniform(-0.08, 0.08)
        leaf(cv, u, z, h * rnd.uniform(0.7, 1.0), 0.012, a, col or (C['sage_d'] if k % 2 else C['sage']), rnd)


def broadleaf(cv, rnd, u, z, h):
    for k in range(6):
        a = math.pi / 2 + (k - 2.5) * 0.35; L = h * rnd.uniform(0.7, 1.0)
        tip = (u + L * math.cos(a) * 0.6, z + L * math.sin(a)); cv.line([(u, z), tip], A(C['sage_d'], 255), 0.004)
        leaf(cv, tip[0], tip[1], 0.16 * h / 0.5, 0.05 * h / 0.5, a + rnd.uniform(-0.3, 0.3), C['sage'], rnd)


def deer(cv, rnd, u, z, s=1.0, face=1, grazing=False):
    f = face; col = C['deer']
    def T(x, y): return (u + f * x * s, z + y * s)
    for lx, ph in ((-0.16, 0.02), (-0.12, -0.02), (0.13, 0.03), (0.17, -0.01)):     # legs
        cv.line([T(lx, 0.36), T(lx + ph, 0.18), T(lx + ph * 0.5, 0.0)], A(C['trunk'], 255), 0.016 * s)
    cv.ell(u, z + 0.42 * s, 0.22 * s, 0.10 * s, A(col, 255), outline=A(C['ink'], 160), w=0.0015)
    cv.ell(u + f * 0.02 * s, z + 0.37 * s, 0.15 * s, 0.045 * s, A(C['deer_l'], 220))
    hx, hy = (0.30, 0.47) if grazing else (0.25, 0.72)
    neck = [T(0.13, 0.48), T(0.21, 0.50), T(hx + 0.03, hy - 0.02), T(hx - 0.04, hy - 0.05), T(0.12, 0.40)]
    cv.poly(neck, A(col, 255))
    cv.ell(u + f * hx * s, z + hy * s, 0.055 * s, 0.04 * s, A(col, 255))
    cv.poly([T(hx + 0.03, hy + 0.01), T(hx + 0.11, hy - 0.025), T(hx + 0.10, hy - 0.045), T(hx + 0.02, hy - 0.03)], A(col, 255))
    cv.ell(u + f * (hx + 0.105) * s, z + (hy - 0.035) * s, 0.008 * s, 0.008 * s, A(C['trunk_d'], 255))
    cv.ell(u + f * (hx + 0.015) * s, z + (hy + 0.005) * s, 0.006 * s, 0.006 * s, A(C['trunk_d'], 255))
    for ex in (-0.02, 0.03):
        leaf(cv, u + f * (hx + ex) * s, z + (hy + 0.03) * s, 0.06 * s, 0.014 * s, math.pi / 2 + f * (0.9 if ex > 0 else 1.6), col, rnd, C['ink'])
    if not grazing:   # antlers
        for side in (-1, 1):
            b = T(hx - 0.01 + side * 0.01, hy + 0.04); t = T(hx - 0.07 + side * 0.05, hy + 0.22)
            cv.line([b, t], A(C['trunk_d'], 255), 0.006 * s)
            for k in (0.35, 0.65):
                p = (b[0] + (t[0] - b[0]) * k, b[1] + (t[1] - b[1]) * k); cv.line([p, (p[0] + f * 0.05 * s, p[1] + 0.05 * s)], A(C['trunk_d'], 255), 0.005 * s)
    cv.line([T(-0.21, 0.47), T(-0.25, 0.44)], A(col, 255), 0.02 * s)
    for k in range(14):   # spots
        cv.ell(u + f * rnd.uniform(-0.15, 0.13) * s, z + rnd.uniform(0.43, 0.49) * s, 0.008 * s, 0.006 * s, A((248, 240, 225), 230))


def flamingo(cv, rnd, u, z, s=1.0, face=1):
    f = face; col = C['pink']
    def T(x, y): return (u + f * x * s, z + y * s)
    cv.line([T(0.0, 0.42), T(0.0, 0.0)], A(C['rose'], 255), 0.007 * s)
    cv.line([T(0.02, 0.42), T(0.03, 0.30), T(0.10, 0.33)], A(C['rose'], 255), 0.007 * s)      # raised leg
    cv.ell(u, z + 0.50 * s, 0.13 * s, 0.07 * s, A(col, 255), outline=A(C['rose'], 180), w=0.0015)
    for k in range(4): leaf(cv, u - f * 0.04 * s, z + (0.50 + 0.012 * k) * s, 0.12 * s, 0.025 * s, math.pi + f * 0.25 if f > 0 else -0.25, C['blush'], rnd, C['rose'])
    neck = bez(T(0.10, 0.53), T(0.22, 0.70), T(0.10, 0.84), 16) + bez(T(0.10, 0.84), T(0.04, 0.94), T(0.13, 0.93), 8)
    cv.line(neck, A(col, 255), 0.018 * s)
    cv.ell(u + f * 0.13 * s, z + 0.93 * s, 0.025 * s, 0.022 * s, A(col, 255))
    cv.poly([T(0.15, 0.94), T(0.20, 0.90), T(0.21, 0.87), T(0.15, 0.91)], A((60, 52, 48), 255))


def bird(cv, rnd, u, z, s=0.05):
    cv.line([(u - s, z + s * 0.4), (u, z), (u + s, z + s * 0.5)], A(C['ink'], 170), 0.002)


def paper(img, rnd_seed=3):
    a = np.asarray(img).astype(np.float32); h, w = a.shape[:2]; rng = np.random.default_rng(rnd_seed)
    lo = rng.normal(0, 1, (h // 64 + 2, w // 64 + 2)).astype(np.float32)
    lo = np.array(Image.fromarray(lo).resize((w, h), Image.BICUBIC)); fine = rng.normal(0, 1, (h, w)).astype(np.float32)
    a[..., :3] *= (1 + 0.010 * lo[..., None] + 0.012 * fine[..., None]); return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def painterly(im, seed=7):
    """watercolour treatment: value variation inside painted shapes, darker pooled edges, soft bleed"""
    a = np.asarray(im).astype(np.float32); h, w = a.shape[:2]; rng = np.random.default_rng(seed)
    ground = np.array(C['cream'], np.float32); dist = np.abs(a - ground).sum(2); mask = np.clip(dist / 60.0, 0, 1)
    def noise(cell):
        n = rng.normal(0, 1, (h // cell + 2, w // cell + 2)).astype(np.float32)
        return np.array(Image.fromarray(n).resize((w, h), Image.BICUBIC))
    var = 1 + 0.045 * noise(60) + 0.025 * noise(12)
    a = a * (1 - mask[..., None]) + a * var[..., None] * mask[..., None]
    m_img = Image.fromarray((mask * 255).astype(np.uint8)); edge = np.asarray(m_img.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32) / 255
    a *= (1 - 0.22 * np.clip(edge * 3, 0, 1))[..., None]
    bleed = np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.0))).astype(np.float32)
    a = 0.82 * a + 0.18 * bleed
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def vine_border(cv, rnd, w_m):
    """loose blossom vines and leaves falling from under the crown, as in the reference"""
    u = 0.05
    while u < w_m:
        L = rnd.uniform(0.12, 0.32); a = -math.pi / 2 + rnd.uniform(-0.5, 0.5)
        p0 = (u, Z1 - 0.06); tip = (u + L * math.cos(a) * 0.6, Z1 - 0.06 - L)
        sp = bez(p0, (u + rnd.uniform(-0.08, 0.08), Z1 - 0.06 - L * 0.4), tip, 10); cv.line(sp, A(C['trunk_d'], 160), 0.0025)
        for j in range(1, 10):
            p = sp[j]
            if rnd.random() < 0.7: leaf(cv, p[0], p[1], 0.03, 0.009, rnd.uniform(-2.6, -0.5), C['sage'] if j % 2 else C['olive'], rnd)
            if rnd.random() < 0.25:
                c2 = jit(rnd, rnd.choice((C['blush'], C['rose'], C['ochre'])), 10)
                for pp in range(5):
                    t = pp * 2 * math.pi / 5; cv.ell(p[0] + 0.009 * math.cos(t), p[1] + 0.009 * math.sin(t), 0.008, 0.008, A(c2, 220))
        u += rnd.uniform(0.22, 0.45)


def flowering_tree(cv, rnd, u, z, h):
    """slender pink-blossom tree (the reference's rose trees)"""
    fruit_tree(cv, rnd, u, z, h, fruit=C['blush'])
    for k in range(40):
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(0.05, 0.28) * h / 1.6
        p = (u + r * math.cos(a), z + h * rnd.uniform(0.55, 0.92) + r * 0.4 * math.sin(a))
        c2 = jit(rnd, rnd.choice((C['blush'], C['rose'], C['pink'])), 12)
        for pp in range(5):
            t = pp * 2 * math.pi / 5; cv.ell(p[0] + 0.009 * math.cos(t), p[1] + 0.009 * math.sin(t), 0.0085, 0.0085, A(c2, 225))


def mural(out):
    rnd = random.Random(13); cv = Canvas(CHAIN_LEN, Z0, Z1, PX)
    hills(cv, rnd, CHAIN_LEN)
    # --- north wall u 0..3.72 (crib centred at u ~1.77; bath door u 2.92..3.69 below z 2.1): the focal scene
    fruit_tree(cv, rnd, 0.22, 1.05, 1.95)
    flowering_tree(cv, rnd, 0.80, 1.02, 1.55)
    palm(cv, rnd, 1.22, 1.12, 1.62, lean=0.08)
    broadleaf(cv, rnd, 1.45, 1.02, 0.30)
    flamingo(cv, rnd, 1.95, 1.0, 0.78, face=-1)
    blossom(cv, rnd, 2.15, 1.05, 1.2, C['rose'])
    deer(cv, rnd, 2.50, 1.30, 0.95, face=-1)
    palm(cv, rnd, 2.88, 1.18, 1.50, lean=-0.05)
    fruit_tree(cv, rnd, 3.45, 1.05, 1.85)
    # --- west wall u 3.72..7.04 (visible: u 3.72..4.19, above the balcony door z > 2.3, u 6.20..7.04)
    flowering_tree(cv, rnd, 3.98, 1.0, 1.75)
    for uu in np.arange(4.3, 6.2, 0.45): flowering_tree(cv, rnd, uu, 1.9, 0.75)     # canopies over the balcony door
    palm(cv, rnd, 6.50, 1.12, 1.62, lean=0.07)
    blossom(cv, rnd, 6.85, 1.0, 0.95, C['rose'])
    # --- south wall u 7.04..11.34 (x = -7.869 + (u - 7.04)); glider SW, daybed x -6.33..-4.77, sconce at x -6.56
    fruit_tree(cv, rnd, 7.35, 1.05, 1.9, fruit=(226, 170, 90))
    flamingo(cv, rnd, 7.85, 1.0, 0.72, face=1)
    flamingo(cv, rnd, 8.12, 0.98, 0.64, face=-1)
    flowering_tree(cv, rnd, 8.75, 1.02, 1.6)
    palm(cv, rnd, 9.25, 1.15, 1.62, lean=-0.07)
    deer(cv, rnd, 9.80, 1.18, 0.78, face=1, grazing=True)
    broadleaf(cv, rnd, 10.25, 1.0, 0.32)
    fruit_tree(cv, rnd, 10.65, 1.05, 1.85)
    flowering_tree(cv, rnd, 11.10, 1.0, 1.6)
    # --- east strip u 11.34..12.20
    palm(cv, rnd, 11.75, 1.12, 1.6, lean=0.05)
    fruit_tree(cv, rnd, 12.10, 1.05, 1.7)
    for k in range(34):
        u = rnd.uniform(0.1, CHAIN_LEN - 0.1); r = rnd.random()
        if r < 0.55: blossom(cv, rnd, u, rnd.uniform(0.97, 1.05), rnd.uniform(0.35, 0.7), rnd.choice((C['blush'], C['rose'], C['blush'])))
        else: tuft(cv, rnd, u, rnd.uniform(0.96, 1.02), rnd.uniform(0.15, 0.28))
    vine_border(cv, rnd, CHAIN_LEN)
    for k in range(14): bird(cv, rnd, rnd.uniform(0.2, CHAIN_LEN - 0.2), rnd.uniform(2.35, 2.65), rnd.uniform(0.02, 0.035))
    im = cv.im.filter(ImageFilter.GaussianBlur(0.6 * SS)).resize((cv.W // SS, cv.H // SS), Image.LANCZOS).convert('RGB')
    paper(painterly(im)).save(out, optimize=True); print('mural', out, im.size)


def rug(out, w_m=2.5, d_m=2.0, px=420):
    """flat-weave cotton dhurrie: cream ground, sage and ochre bands toward the ends, small ochre/sage buti grid in the field"""
    rnd = random.Random(5); W, H = int(w_m * px * SS), int(d_m * px * SS)
    im = Image.new('RGB', (W, H), (236, 229, 212)); d = ImageDraw.Draw(im, 'RGBA'); s = px * SS
    sage, sage2, ochre, ink = (163, 179, 155), (128, 146, 120), (201, 162, 74), (120, 112, 96)
    for side in (0, 1):                      # stripe bands near both ends (warp runs along x)
        for (x0, wdt, col) in ((0.04, 0.12, (11, 38, 128)), (0.18, 0.03, (211, 154, 53)), (0.225, 0.018, (32, 110, 120)), (0.262, 0.03, (211, 154, 53)), (0.31, 0.05, (11, 38, 128))):
            a0 = x0 * s if side == 0 else W - (x0 + wdt) * s
            d.rectangle([a0, 0, a0 + wdt * s, H], fill=col + (255,))
    for side in (0, 1):                      # indigo + ochre border along the long edges too
        b0 = 0.04 * s if side == 0 else H - 0.10 * s
        d.rectangle([0, b0, W, b0 + 0.06 * s], fill=(11, 38, 128, 255)); d.rectangle([0, b0 + (0.075 if side == 0 else -0.025) * s, W, b0 + (0.09 if side == 0 else -0.01) * s], fill=(211, 154, 53, 255))
    for k in range(int((w_m - 0.8) / 0.16)):                 # buti grid
        for j in range(1, int((d_m - 0.2) / 0.16) - 1):
            x = (0.40 + k * 0.16 + (0.08 if j % 2 else 0)) * s; y = (0.12 + j * 0.16) * s
            if x > W - 0.40 * s: continue
            col = ochre if (k + j) % 2 else sage2; r = 0.014 * s
            for p in range(4):
                a = p * math.pi / 2; d.ellipse([x + r * math.cos(a) - r * 0.55, y + r * math.sin(a) - r * 0.55, x + r * math.cos(a) + r * 0.55, y + r * math.sin(a) + r * 0.55], fill=col + (230,))
            d.ellipse([x - r * 0.3, y - r * 0.3, x + r * 0.3, y + r * 0.3], fill=ink + (200,))
    a = np.asarray(im).astype(np.float32); rng = np.random.default_rng(1)
    weft = (np.sin(np.arange(H) * 2 * np.pi / (0.004 * s)) * 0.04)[:, None]      # flat-weave weft ribs
    a *= (1 + weft + 0.05 * rng.normal(0, 1, a.shape[:2]))[..., None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8 * SS)).resize((W // SS, H // SS), Image.LANCZOS)
    im.save(out, optimize=True); print('rug', out, im.size)


def blockprint(out, n=1024):
    """indigo Bagru/dabu hand-block print tile (one repeat = 0.09 m): dense ochre 6-petal flowers with cream centres, cream leaf
    sprigs and dot clusters; layers printed with slight misregistration, ink bleed and uneven take-up; fine cotton weave"""
    rnd = random.Random(2); S2 = n * SS; INDG = (11, 38, 128); OCH = (201, 150, 52); CRM = (234, 222, 194)
    base = Image.new('RGB', (S2, S2), INDG)
    def layer(draw_fn, col, off):
        L = Image.new('L', (S2, S2), 0); d = ImageDraw.Draw(L); draw_fn(d, off)
        L = L.filter(ImageFilter.GaussianBlur(2.2 * SS))                                    # ink bleed
        a = np.asarray(L).astype(np.float32) / 255; rng = np.random.default_rng(len(col) + off[0] + 7)
        nz = np.asarray(Image.fromarray((rng.random((S2 // 6, S2 // 6)) * 255).astype(np.uint8)).resize((S2, S2), Image.BICUBIC)).astype(np.float32) / 255
        take = np.clip((a - 0.5 + 0.32 * (nz - 0.5)) / 0.12, 0, 1)                                   # rough hand-printed edge
        take *= np.clip(0.80 + 0.3 * rng.random(a.shape), 0, 1) * (rng.random(a.shape) > 0.015)      # uneven take-up, pinholes
        return take, col
    def wrap(d, f, x, y, *args):                       # draw a motif and its wrapped copies so the tile repeats seamlessly
        for dx in (-S2, 0, S2):
            for dy in (-S2, 0, S2): f(d, x + dx, y + dy, *args)
    def flower(d, x, y, r):
        for p in range(6):
            a = p * math.pi / 3; d.ellipse([x + r * math.cos(a) - r * 0.55, y + r * math.sin(a) - r * 0.55, x + r * math.cos(a) + r * 0.55, y + r * math.sin(a) + r * 0.55], fill=255)
    def centre(d, x, y, r): d.ellipse([x - r * 0.42, y - r * 0.42, x + r * 0.42, y + r * 0.42], fill=255)
    def sprig(d, x, y, r, a0):
        pts = [(x + 2.4 * r * t * math.cos(a0) + 0.4 * r * math.sin(t * 3) * math.sin(a0), y + 2.4 * r * t * math.sin(a0) - 0.4 * r * math.sin(t * 3) * math.cos(a0)) for t in [i / 10 for i in range(11)]]
        d.line(pts, fill=255, width=max(2, int(r * 0.16)))
        for j, k in ((3, 1), (5, -1), (7, 1), (9, -1)):
            px, py = pts[j]; a = a0 + k * 0.9; lx, ly = px + 0.55 * r * math.cos(a), py + 0.55 * r * math.sin(a)
            d.polygon([(px, py), (lx + 0.22 * r * math.cos(a + 1.57), ly + 0.22 * r * math.sin(a + 1.57)), (px + 1.0 * r * math.cos(a), py + 1.0 * r * math.sin(a)), (lx - 0.22 * r * math.cos(a + 1.57), ly - 0.22 * r * math.sin(a + 1.57))], fill=255)
    def dots(d, x, y, r):
        for p in range(4):
            a = p * math.pi / 2 + math.pi / 4; d.ellipse([x + r * math.cos(a) - r * 0.28, y + r * math.sin(a) - r * 0.28, x + r * math.cos(a) + r * 0.28, y + r * math.sin(a) + r * 0.28], fill=255)
    fl = [(0.25, 0.25, 0.085), (0.75, 0.75, 0.085), (0.75, 0.25, 0.06), (0.25, 0.75, 0.06), (0.0, 0.0, 0.045), (0.5, 0.5, 0.045)]
    ochre = layer(lambda d, o: [wrap(d, flower, (fx * S2) + o[0], (fy * S2) + o[1], r * S2) for fx, fy, r in fl], OCH, (rnd.randint(4, 9) * SS, rnd.randint(-6, 6) * SS))
    def veins(d, x, y, r):
        for p in range(6):
            a = p * math.pi / 3; d.line([(x + r * 0.45 * math.cos(a), y + r * 0.45 * math.sin(a)), (x + r * 1.25 * math.cos(a), y + r * 1.25 * math.sin(a))], fill=255, width=max(2, int(r * 0.09)))
        d.ellipse([x - r * 1.62, y - r * 1.62, x + r * 1.62, y + r * 1.62], outline=255, width=max(2, int(r * 0.07)))
    outline = layer(lambda d, o: [wrap(d, veins, (fx * S2) + o[0], (fy * S2) + o[1], r * S2) for fx, fy, r in fl], (8, 26, 92), (0, 0))
    cream = layer(lambda d, o: ([wrap(d, centre, (fx * S2) + o[0], (fy * S2) + o[1], r * S2) for fx, fy, r in fl] +
                                [wrap(d, sprig, (sx * S2) + o[0], (sy * S2) + o[1], 0.04 * S2, a) for sx, sy, a in ((0.5, 0.15, 0.8), (0.0, 0.62, 3.9), (0.5, 0.88, 2.4), (0.0, 0.38, -0.8), (0.62, 0.0, 1.9), (0.38, 0.5, -2.2))] +
                                [wrap(d, dots, (sx * S2) + o[0], (sy * S2) + o[1], 0.022 * S2) for sx, sy in ((0.5, 0.32), (0.12, 0.5), (0.88, 0.5), (0.5, 0.68), (0.12, 0.12), (0.88, 0.88))]), CRM, (0, 0))
    a = np.asarray(base).astype(np.float32)
    for take, col in (ochre, outline, cream): a = a * (1 - take[..., None]) + np.array(col, np.float32) * take[..., None]
    rng = np.random.default_rng(4); yy, xx = np.mgrid[0:S2, 0:S2]
    weave = 1 + 0.05 * np.sin(xx * 2 * np.pi / (3.2 * SS)) * np.sin(yy * 2 * np.pi / (3.2 * SS)) + 0.05 * rng.normal(0, 1, (S2, S2))
    a *= weave[..., None]
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((n, n), Image.LANCZOS).save(out, optimize=True); print('blockprint', out)


if __name__ == '__main__':
    od = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    rug(os.path.join(od, 'v8_nursery_rug.png'), 2.95, 2.30); blockprint(os.path.join(od, 'v8_nursery_blockprint.png'))
