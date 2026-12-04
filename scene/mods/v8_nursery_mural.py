"""Painterly garden mural for v8_nursery (pure PIL/numpy, deterministic).
   python3 v8_nursery_mural.py [out.jpg]      -> v8_nursery_mural.jpg (PX px/m over the wall chain, z 0.90..2.90 m)

Style: chinoiserie / Indian garden in gouache on warm cream (#efe6d6): misty pale hills with an atmospheric fade, mid-ground palms
with arching fronds of tapered bezier leaflets, citrus trees with ochre fruit, banana plants, foreground ferns and agave, a spotted
chital doe, two flamingos, blossom sprays. Fine dark-sage ink outlines over layered semi-transparent jittered fills, stipple, paper and
lime grain. Lots of cream breathing space. The lowest band (cap 0.965 .. 1.12 m) is a pale cream-green that fades to cream so the
mural separates cleanly from the sage wainscot.

Wall chain u (metres) as in v8_nursery.WALLS: 0 = joinery/north corner, west along N (u 0..3.72), south along W (3.72..7.04),
east along S (7.04..11.34), north along the E strip (11.34..12.20). Composition is keyed to the furniture: daybed on N (u ~1.0..2.8),
bath door u 2.92..3.69 below z 2.1, balcony door W u 4.19..6.20 below z 2.3, glider + sconce at the SW corner (sconce u ~7.70, keep
cream around it), crib centred at u ~9.3, passage door u 10.34..11.14 below z 2.1."""
import math, os, sys, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

PX = 720                  # final px per metre  (12.24 m -> 8813 px)
SS = 2                    # supersampling
Z0, Z1 = 0.90, 2.90
CHAIN_LEN = 12.24
INK = (84, 98, 78)
C = dict(cream=(239, 230, 214), sage=(150, 166, 132), sage2=(124, 143, 112), sage3=(98, 118, 92), sagel=(188, 199, 172), olive=(120, 128, 84),
         grey=(170, 176, 160), blush=(217, 165, 165), rose=(196, 118, 122), pink=(232, 160, 158), ochre=(212, 160, 76), ochre2=(190, 132, 58),
         trunk=(128, 100, 80), trunk2=(100, 80, 66), deer=(184, 122, 78), deer2=(160, 100, 62), belly=(236, 218, 190), mist=(214, 218, 204))


class Cv:
    def __init__(self):
        self.p = PX * SS; self.W = int(CHAIN_LEN * self.p); self.H = int((Z1 - Z0) * self.p)
        self.im = Image.new('RGBA', (self.W, self.H), C['cream'] + (255,)); self.d = ImageDraw.Draw(self.im, 'RGBA'); self.r = random.Random(17)
    def P(self, u, z): return (u * self.p, (Z1 - z) * self.p)
    def w(self, m): return max(1, int(round(m * self.p)))
    def poly(self, pts, col, a=235, ink=True, iw=0.0011, jit=2):
        q = [self.P(*t) for t in pts]
        self.d.polygon(q, fill=tuple(col) + (a,))
        for k in range(jit):      # gouache: semi-transparent jittered over-strokes in a slightly varied tone
            dx, dy = self.r.uniform(-2.5, 2.5) * SS, self.r.uniform(-2.5, 2.5) * SS; c2 = tuple(max(0, min(255, v + self.r.randint(-14, 10))) for v in col)
            self.d.polygon([(x + dx, y + dy) for x, y in q], fill=c2 + (38,))
        if ink: self.d.line(q + [q[0]], fill=INK + (150,), width=self.w(iw), joint='curve')
    def line(self, pts, col, wm, a=255):
        self.d.line([self.P(*t) for t in pts], fill=tuple(col) + (a,), width=self.w(wm), joint='curve')
    def dot(self, u, z, r, col, a=235, ink=False):
        x, y = self.P(u, z); rr = r * self.p
        self.d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=tuple(col) + (a,), outline=(INK + (120,)) if ink else None, width=self.w(0.0008) if ink else 0)


def jit(r, c, k=10): return tuple(max(0, min(255, v + r.randint(-k, k))) for v in c)
def bez(p0, p1, p2, n=24):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in (i / n for i in range(n + 1))]
def cbez(p0, p1, p2, p3, n=30):
    out = []
    for i in range(n + 1):
        t = i / n; a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def blade(cv, base, ang, L, W, col, bend=0.0, a=235, ink=True, iw=0.0009, jitn=1):
    """tapered bezier leaflet from base along ang, bending by `bend` rad toward the tip"""
    pts_l, pts_r = [], []
    for i in range(13):
        t = i / 12; th = ang + bend * t * t; w = W * (math.sin(math.pi * min(1.0, t * 1.15)) ** 0.7) * (1 - t) ** 0.25
        x = base[0] + L * sum(math.cos(ang + bend * (k / 12) ** 2) / 12 for k in range(i))
        y = base[1] + L * sum(math.sin(ang + bend * (k / 12) ** 2) / 12 for k in range(i))
        nx, ny = -math.sin(th), math.cos(th); pts_l.append((x + nx * w / 2, y + ny * w / 2)); pts_r.append((x - nx * w / 2, y - ny * w / 2))
    cv.poly(pts_l + pts_r[::-1], col, a, ink, iw, jitn)
    return pts_l[-1]


def tapered(cv, path, w0, w1, col, a=255, ink=True):
    """tapered stroke (trunk / stem / leg) along a polyline"""
    n = len(path); L, R = [], []
    for i, (x, y) in enumerate(path):
        j0, j1 = max(0, i - 1), min(n - 1, i + 1); dx, dy = path[j1][0] - path[j0][0], path[j1][1] - path[j0][1]; l = math.hypot(dx, dy) or 1
        w = w0 + (w1 - w0) * i / (n - 1); nx, ny = -dy / l, dx / l
        L.append((x + nx * w / 2, y + ny * w / 2)); R.append((x - nx * w / 2, y - ny * w / 2))
    cv.poly(L + R[::-1], col, a, ink, 0.0010, 1)


# ------------------------------------------------------------------ layers
def background(cv):
    r = cv.r
    for zb, amp, col, alpha, f in ((1.33, 0.06, C['mist'], 40, 0.7), (1.22, 0.05, (208, 214, 198), 55, 1.1), (1.13, 0.035, (202, 210, 192), 70, 1.7)):
        ph = r.uniform(0, 6); pts = [(0, Z0)]
        for i in range(int(CHAIN_LEN * 25) + 1):
            u = i / 25; pts.append((u, zb + amp * (0.6 * math.sin(u * f + ph) + 0.4 * math.sin(u * f * 2.3 + ph * 1.7))))
        pts.append((CHAIN_LEN, Z0)); cv.d.polygon([cv.P(*t) for t in pts], fill=col + (alpha,))
        cv.line(pts[1:-1], (150, 160, 140), 0.0008, 70)
    # cream-green lower band fading out by z 1.15 (separates the mural from the sage wainscot)
    band = Image.new('RGBA', (cv.W, cv.H), (0, 0, 0, 0)); bd = np.zeros((cv.H, cv.W, 4), np.uint8); bd[..., :3] = (229, 230, 212)
    z = Z1 - (np.arange(cv.H) + 0.5) / cv.p; a = np.clip((1.15 - z) / 0.20, 0, 1) ** 1.3 * 110
    bd[..., 3] = a[:, None].astype(np.uint8); cv.im.alpha_composite(Image.fromarray(bd))
    for k in range(int(CHAIN_LEN * 6)):           # soft ground strokes
        u = r.uniform(0, CHAIN_LEN); z = r.uniform(1.0, 1.12); L = r.uniform(0.08, 0.3)
        cv.line([(u, z), (u + L, z + r.uniform(-0.01, 0.01))], (186, 196, 168), 0.002, 90)


def palm(cv, u, z, h, lean=0.05, fronds=12):
    r = cv.r; top = (u + lean, z + h)
    trunk = cbez((u, z), (u - 0.02, z + h * 0.35), (u + lean * 1.4, z + h * 0.7), top, 40)
    tapered(cv, trunk, 0.05, 0.028, C['trunk'])
    for i in range(3, 40, 2):                     # ring scars
        x, y = trunk[i]; w = 0.05 - 0.022 * i / 40
        cv.line([(x - w / 2, y), (x + w / 2, y + 0.004)], C['trunk2'], 0.0018, 170)
    for k in range(fronds):
        a = math.radians(-25 + 230 * k / (fronds - 1) + r.uniform(-8, 8)); L = h * r.uniform(0.34, 0.44)
        up = math.sin(a); hz = 1 - max(0.0, up)
        p3 = (top[0] + L * math.cos(a) * 0.95, top[1] + L * 0.30 * up - L * (0.55 * hz + 0.12))
        p1 = (top[0] + L * 0.35 * math.cos(a), top[1] + L * (0.25 + 0.25 * max(up, 0)))
        p2 = (top[0] + L * 0.75 * math.cos(a), top[1] + L * (0.15 + 0.2 * up) - L * 0.15 * hz)
        rach = cbez(top, p1, p2, p3, 22); cv.line(rach, C['sage3'], 0.003, 230)
        for j in range(2, 22):
            x, y = rach[j]; dx, dy = rach[j][0] - rach[j - 1][0], rach[j][1] - rach[j - 1][1]; ang = math.atan2(dy, dx)
            ll = 0.16 * (h / 1.5) * (1 - (j / 23) ** 1.6) + 0.02
            for sgn in (1, -1):
                la = ang + sgn * 0.75; droop = -0.9 if math.cos(la) > 0 else 0.9
                col = jit(r, C['sage2'] if (j + k) % 3 else C['sage'], 8)
                blade(cv, (x, y), la, ll, 0.011, col, bend=droop * 0.5, a=230, iw=0.0007, jitn=0)
    for k in range(7): cv.dot(top[0] + r.uniform(-0.035, 0.035), top[1] - 0.015 - r.uniform(0, 0.04), 0.013, jit(r, C['ochre'], 10), 240, True)


def citrus(cv, u, z, h, fruit=None):
    r = cv.r; fruit = fruit or C['ochre']
    trunk = cbez((u, z), (u + 0.03, z + h * 0.2), (u - 0.03, z + h * 0.35), (u, z + h * 0.48), 20); tapered(cv, trunk, 0.045, 0.026, C['trunk'])
    cy = z + h * 0.72; R = h * 0.31; lobes = [(u + r.uniform(-R, R) * 0.7, cy + r.uniform(-R, R) * 0.45, R * r.uniform(0.45, 0.65)) for _ in range(7)]
    for (lx, ly, lr) in lobes:                    # branches into the lobes
        tapered(cv, bez(trunk[-1], ((trunk[-1][0] + lx) / 2 + r.uniform(-0.04, 0.04), (trunk[-1][1] + ly) / 2), (lx, ly), 10), 0.022, 0.008, C['trunk'])
    leaves = []
    for k in range(int(560 * (h / 1.4) ** 2)):
        lx, ly, lr = r.choice(lobes); a = r.uniform(0, 2 * math.pi); d = lr * math.sqrt(r.random())
        leaves.append((lx + d * math.cos(a), ly + d * math.sin(a) * 0.85))
    leaves.sort(key=lambda p: -p[1])
    for (x, y) in leaves:
        shade = C['sage3'] if y < cy - R * 0.2 and r.random() < 0.5 else (C['olive'] if r.random() < 0.25 else C['sage2'])
        blade(cv, (x, y), r.uniform(0, 2 * math.pi), r.uniform(0.035, 0.05), 0.017, jit(r, shade, 10), bend=r.uniform(-0.4, 0.4), a=235, iw=0.0007, jitn=0)
    for k in range(int(26 * (h / 1.4))):
        lx, ly, lr = r.choice(lobes); a = r.uniform(0, 2 * math.pi); d = lr * math.sqrt(r.random()) * 0.9
        x, y = lx + d * math.cos(a), ly + d * math.sin(a) * 0.85; rr = r.uniform(0.017, 0.023)
        cv.dot(x, y, rr, jit(r, fruit, 12), 250, True); cv.dot(x - rr * 0.3, y + rr * 0.3, rr * 0.3, (246, 222, 160), 150)


def banana(cv, u, z, h):
    r = cv.r; tapered(cv, [(u, z), (u + 0.005, z + h * 0.35)], 0.05, 0.04, (140, 150, 112))
    base = (u + 0.005, z + h * 0.33)
    for k, a in enumerate((-20, 15, 55, 95, 130, 165, 200)):
        ang = math.radians(a + r.uniform(-8, 8)); L = h * r.uniform(0.55, 0.75); W = L * 0.22
        up = math.sin(ang); bend = (-0.9 if math.cos(ang) > 0 else 0.9) * (0.4 + 0.5 * (1 - max(up, 0)))
        tip = blade(cv, base, ang * 0.6 + math.pi / 2 * 0.4, L, W, jit(r, C['sage'] if k % 2 else C['sagel'], 8), bend=bend, a=230, iw=0.0012, jitn=2)
        # midrib + tears
        mid = bez(base, ((base[0] + tip[0]) / 2, (base[1] + tip[1]) / 2 + L * 0.12), tip, 14); cv.line(mid, C['sage3'], 0.003, 200)
        for j in range(3, 13, 3):
            x, y = mid[j]; dx, dy = mid[j + 1][0] - x, mid[j + 1][1] - y; l = math.hypot(dx, dy) or 1
            s = r.choice((1, -1)); cv.line([(x, y), (x - dy / l * s * W * 0.45, y + dx / l * s * W * 0.45)], C['cream'], 0.0025, 220)


def fern(cv, u, z, h):
    r = cv.r
    for k in range(7):
        a = math.radians(30 + 120 * k / 6 + r.uniform(-6, 6)); L = h * r.uniform(0.7, 1.0)
        tip = (u + L * math.cos(a) * 1.1, z + L * math.sin(a) * 0.75 - L * 0.25 * (1 - math.sin(a)))
        st = bez((u, z), (u + L * 0.5 * math.cos(a), z + L * 0.7 * math.sin(a) + 0.05), tip, 18); cv.line(st, C['sage3'], 0.0018, 220)
        for j in range(2, 18):
            x, y = st[j]; dx, dy = st[j][0] - st[j - 1][0], st[j][1] - st[j - 1][1]; ang = math.atan2(dy, dx); ll = 0.045 * (1 - j / 19) + 0.01
            for sgn in (1, -1): blade(cv, (x, y), ang + sgn * 1.1, ll, 0.010, jit(r, C['sage2'], 10), bend=-sgn * 0.3, a=225, iw=0.0006, jitn=0)


def agave(cv, u, z, h):
    r = cv.r
    for k in range(11):
        a = math.radians(15 + 150 * k / 10 + r.uniform(-5, 5)); L = h * (0.55 + 0.45 * math.sin(a))
        blade(cv, (u, z), a, L, 0.035, jit(r, C['grey'] if k % 2 else C['sage'], 8), bend=(0.25 if a > math.pi / 2 else -0.25), a=235, iw=0.0009)


def blossom(cv, u, z, h, col=None):
    r = cv.r; col = col or C['blush']
    for k in range(r.randint(3, 5)):
        a = math.pi / 2 + r.uniform(-0.55, 0.55); L = h * r.uniform(0.6, 1.0)
        st = bez((u, z), (u + L * 0.25 * math.cos(a) + r.uniform(-0.04, 0.04), z + L * 0.6), (u + L * math.cos(a), z + L * math.sin(a)), 14)
        cv.line(st, C['trunk2'], 0.0022, 220)
        for j in range(3, 15, 2):
            x, y = st[j]
            if r.random() < 0.6: blade(cv, (x, y), a + r.choice((-1, 1)) * 0.9, 0.03, 0.009, C['sage'], a=220, iw=0.0005, jitn=0)
            if r.random() < 0.5:
                c2 = jit(r, col if r.random() < 0.7 else C['rose'], 12)
                for pp in range(5):
                    t = pp * 2 * math.pi / 5 + r.uniform(0, 0.4); cv.dot(x + 0.009 * math.cos(t), y + 0.009 * math.sin(t), 0.0075, c2, 225)
                cv.dot(x, y, 0.0035, C['ochre'], 255)


def spray(cv, u, z, L, down=True):
    """branch spray hanging from above (over door heads / from under the crown)"""
    r = cv.r; tip = (u + r.uniform(-0.25, 0.25), z - L if down else z + L)
    st = bez((u, z), (u + r.uniform(-0.15, 0.15), z - L * 0.4), tip, 16); cv.line(st, C['trunk2'], 0.0025, 220)
    for j in range(1, 16):
        x, y = st[j]
        blade(cv, (x, y), r.uniform(-2.8, -0.3), r.uniform(0.03, 0.045), 0.014, jit(r, C['sage2'], 10), bend=r.uniform(-0.4, 0.4), a=230, iw=0.0006, jitn=0)
        if r.random() < 0.3: cv.dot(x + r.uniform(-0.02, 0.02), y - 0.01, 0.014, jit(r, C['ochre'], 10), 245, True)
        elif r.random() < 0.3:
            for pp in range(5):
                t = pp * 2 * math.pi / 5; cv.dot(x + 0.008 * math.cos(t), y + 0.008 * math.sin(t), 0.007, C['blush'], 225)


def deer(cv, u, z, s=1.0, face=1):
    """spotted chital doe, ~0.37 m to the ear tips at s=1 (bezier-smoothed outline)"""
    r = cv.r
    def T(x, y): return (u + face * x * s, z + y * s)
    def leg(pts, w0, w1, col): tapered(cv, [T(*p) for p in pts], w0 * s, w1 * s, col)
    far = (150, 96, 60)
    leg([(0.085, 0.19), (0.09, 0.10), (0.095, 0.012)], 0.026, 0.009, far)        # far fore leg
    leg([(-0.095, 0.20), (-0.115, 0.10), (-0.10, 0.012)], 0.04, 0.009, far)      # far hind leg
    body = [(-0.15, 0.255), (-0.10, 0.272), (0.02, 0.266), (0.10, 0.276), (0.14, 0.31), (0.162, 0.352), (0.178, 0.366), (0.20, 0.362),
            (0.243, 0.336), (0.253, 0.322), (0.24, 0.314), (0.205, 0.322), (0.172, 0.29), (0.152, 0.242), (0.137, 0.192), (0.10, 0.166),
            (-0.06, 0.163), (-0.12, 0.178), (-0.165, 0.213), (-0.168, 0.243)]
    sm = []
    for i in range(len(body)):        # Chaikin smoothing x2
        p, q = body[i], body[(i + 1) % len(body)]; sm += [(0.75 * p[0] + 0.25 * q[0], 0.75 * p[1] + 0.25 * q[1]), (0.25 * p[0] + 0.75 * q[0], 0.25 * p[1] + 0.75 * q[1])]
    sm2 = []
    for i in range(len(sm)):
        p, q = sm[i], sm[(i + 1) % len(sm)]; sm2 += [(0.75 * p[0] + 0.25 * q[0], 0.75 * p[1] + 0.25 * q[1]), (0.25 * p[0] + 0.75 * q[0], 0.25 * p[1] + 0.75 * q[1])]
    cv.poly([T(*p) for p in sm2], C['deer'], 250, True, 0.0011, 2)
    cv.poly([T(*p) for p in [(-0.10, 0.172), (0.0, 0.168), (0.09, 0.172), (0.11, 0.19), (0.0, 0.19), (-0.11, 0.195)]], C['belly'], 220, False, 0, 1)
    leg([(0.11, 0.19), (0.115, 0.10), (0.12, 0.012)], 0.028, 0.010, C['deer'])   # near fore leg
    leg([(-0.13, 0.215), (-0.12, 0.15), (-0.14, 0.09), (-0.125, 0.012)], 0.05, 0.010, C['deer'])  # near hind leg (thigh -> hock)
    for p in ((0.12, 0.012), (-0.125, 0.012), (0.095, 0.012), (-0.10, 0.012)): cv.dot(*T(*p), 0.006 * s, (70, 56, 46), 255)
    cv.poly([T(0.172, 0.362), T(0.155, 0.405), T(0.168, 0.40), T(0.186, 0.368)], C['deer2'], 250, True, 0.0008, 0)   # ears
    cv.poly([T(0.185, 0.364), T(0.182, 0.41), T(0.196, 0.398), T(0.198, 0.366)], C['deer'], 250, True, 0.0008, 0)
    cv.dot(*T(0.212, 0.345), 0.0045 * s, (46, 38, 34), 255); cv.dot(*T(0.251, 0.323), 0.004 * s, (46, 38, 34), 255)
    tapered(cv, [T(-0.165, 0.245), T(-0.178, 0.215)], 0.012 * s, 0.006 * s, C['deer2'])
    cv.line([T(-0.10, 0.268), T(0.08, 0.27)], C['deer2'], 0.006 * s, 160)
    for row, (z0, n) in enumerate(((0.245, 9), (0.228, 10), (0.21, 9), (0.195, 6))):
        for i in range(n):
            x = -0.13 + 0.24 * (i + 0.5 * (row % 2)) / n
            cv.dot(*T(x + r.uniform(-0.006, 0.006), z0 + r.uniform(-0.004, 0.004)), 0.0048 * s, (250, 244, 230), 235)


def flamingo(cv, u, z, s=1.0, face=1, lift=True):
    def T(x, y): return (u + face * x * s, z + y * s)
    pink, deep = C['pink'], C['rose']
    cv.line([T(0.0, 0.49), T(0.005, 0.24), T(0.0, 0.0)], deep, 0.006 * s, 255)
    if lift: cv.line([T(0.02, 0.49), T(0.03, 0.31), T(0.10, 0.35)], deep, 0.006 * s, 255)
    else: cv.line([T(0.03, 0.49), T(0.04, 0.22), T(0.035, 0.0)], deep, 0.006 * s, 255)
    body = []
    for k in range(32):           # egg-shaped body, fuller at the breast, narrowing to the tail
        t = 2 * math.pi * k / 32; x = -0.02 + 0.125 * math.cos(t); y = 0.515 + 0.052 * math.sin(t) * (1 + 0.28 * math.cos(t))
        body.append(T(x, y))
    cv.poly(body, pink, 250, True, 0.0011, 2)
    for k in range(5):            # wing feathers
        y0 = 0.535 - 0.011 * k
        cv.line(bez(T(0.06, y0 + 0.004), T(-0.03, y0 + 0.012), T(-0.13 + 0.008 * k, y0 - 0.006), 10), C['rose'], 0.0022 * s, 150)
    cv.poly([T(-0.13, 0.522), T(-0.175, 0.505), T(-0.135, 0.505)], (60, 50, 48), 230, False, 0, 0)
    neck = cbez(T(0.07, 0.54), T(0.22, 0.70), T(0.02, 0.80), T(0.11, 0.93), 26)
    tapered(cv, neck, 0.026 * s, 0.017 * s, pink)
    cv.dot(*T(0.125, 0.935), 0.022 * s, pink, 255, True)
    cv.poly([T(0.14, 0.945), T(0.19, 0.915), T(0.20, 0.885), T(0.15, 0.915)], (54, 46, 44), 255, False, 0, 0)
    cv.poly([T(0.14, 0.945), T(0.175, 0.928), T(0.17, 0.915), T(0.14, 0.93)], (236, 222, 196), 255, False, 0, 0)


def bird(cv, u, z, s=0.03):
    cv.line([(u - s, z + s * 0.35), (u - s * 0.3, z + s * 0.1), (u, z), (u + s * 0.3, z + s * 0.1), (u + s, z + s * 0.45)], INK, 0.0015, 170)


def finish(cv):
    im = cv.im.filter(ImageFilter.GaussianBlur(0.45 * SS)).resize((cv.W // SS, cv.H // SS), Image.LANCZOS).convert('RGB')
    a = np.asarray(im).astype(np.float32); h, w = a.shape[:2]; rng = np.random.default_rng(5)
    ground = np.array(C['cream'], np.float32); mask = np.clip(np.abs(a - ground).sum(2) / 90.0, 0, 1) ** 1.5
    def noise(cell):
        n = rng.normal(0, 1, (h // cell + 2, w // cell + 2)).astype(np.float32); return np.array(Image.fromarray(n).resize((w, h), Image.BICUBIC))
    stip = rng.random((h, w)).astype(np.float32)
    var = 1 + 0.05 * noise(50) + 0.035 * noise(8) + 0.05 * (stip - 0.5)          # gouache value variation + stipple in paint
    a = a * (1 - mask[..., None]) + a * var[..., None] * mask[..., None]
    grain = 1 + 0.012 * noise(90) + 0.018 * (rng.random((h, w)).astype(np.float32) - 0.5) + 0.01 * noise(3)   # paper / lime grain
    a *= grain[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def build(out):
    cv = Cv(); r = cv.r
    background(cv)
    # ---- north wall u 0..3.72 (daybed u ~1.0..2.8 below z 0.62; bath door u 2.92..3.69 below z 2.1)
    citrus(cv, 0.42, 1.06, 1.62)
    fern(cv, 0.80, 1.02, 0.28)
    palm(cv, 1.18, 1.10, 1.55, lean=0.07)
    agave(cv, 1.42, 1.02, 0.22)
    deer(cv, 1.92, 1.08, 1.0, face=-1)
    blossom(cv, 2.32, 1.03, 0.75, C['blush'])
    banana(cv, 2.62, 1.04, 0.95)
    spray(cv, 3.05, 2.84, 0.42); spray(cv, 3.45, 2.84, 0.35)
    # ---- west wall u 3.72..7.04
    blossom(cv, 3.95, 1.03, 1.05, C['rose']); fern(cv, 4.08, 1.02, 0.25)
    for uu in (4.45, 5.0, 5.55, 6.05): spray(cv, uu, 2.84, r.uniform(0.18, 0.28))
    palm(cv, 6.62, 1.10, 1.45, lean=-0.05); agave(cv, 6.85, 1.02, 0.2)
    # ---- south wall u 7.04..11.34 (sconce u ~7.70 z 1.55 kept in cream; crib centred u ~9.3; passage door u 10.34..11.14)
    fern(cv, 7.28, 1.02, 0.26)
    citrus(cv, 8.25, 1.06, 1.60, fruit=(224, 168, 88))
    flamingo(cv, 8.85, 1.02, 0.78, face=1, lift=True)
    flamingo(cv, 9.18, 1.0, 0.70, face=-1, lift=False)
    blossom(cv, 9.55, 1.03, 0.85, C['blush'])
    palm(cv, 9.98, 1.10, 1.58, lean=-0.06)
    agave(cv, 10.22, 1.02, 0.18)
    spray(cv, 10.55, 2.84, 0.40); spray(cv, 10.95, 2.84, 0.32)
    # ---- east strip u 11.34..12.20
    citrus(cv, 11.78, 1.06, 1.55); fern(cv, 12.05, 1.02, 0.22)
    for k in range(18):
        u = r.uniform(0.1, CHAIN_LEN - 0.1)
        if 7.45 < u < 7.98 or 2.9 < u < 3.7 or 10.3 < u < 11.15: continue
        (blossom if r.random() < 0.6 else fern)(cv, u, r.uniform(1.0, 1.04), r.uniform(0.18, 0.4))
    for k in range(12):
        u = r.uniform(0.2, CHAIN_LEN - 0.2)
        if 7.45 < u < 7.98: continue
        bird(cv, u, r.uniform(2.35, 2.62), r.uniform(0.018, 0.03))
    im = finish(cv); im.save(out, quality=92, subsampling=0); print('mural', out, im.size)


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v8_nursery_mural.jpg')
    build(out)
