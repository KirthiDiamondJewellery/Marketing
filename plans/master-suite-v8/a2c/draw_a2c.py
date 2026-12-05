#!/usr/bin/env python3
"""Apartment 13C - master suite, walk-in option A2c (table on P facing east, W2 on the right, west run
to the S wall, P moved 170 W to enlarge the bedroom): feasibility drawing set.

A3 landscape (420 x 297 mm), true scale. World units: scene metres (x east, y north, z up),
exactly as in docs/DESIGN_A2B.md and a2c/DESIGN_A2C.md. Walls from plans/corrected/plan_corrected.json (WD-04
corrections MZ-01..MZ-12). Copied and adapted from ../a2b/draw_a2b.py (not edited).

Run:  python3 draw_a2c.py      -> master_suite_A2c.pdf + a2c_sheetN_*.png (150 dpi) in this folder.
"""
import json, math, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, Arc, FancyBboxPatch, Circle, Ellipse
from matplotlib.backends.backend_pdf import PdfPages

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
PLAN = json.load(open(os.path.join(REPO, "plans", "corrected", "plan_corrected.json")))
WALLS = PLAN["walls"]

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["hatch.linewidth"] = 0.3
PT = 0.3528
A3 = (420, 297)
DATE = "2026-12-05"
REV = "A2c / issue P1"
PROJECT = "Apartment 13C — Master suite: bedroom + walk-in option A2c"
NSHEETS = 6
K = "black"
GREY = "#555555"
NEWC = "#3a3a3a"
JOINC = "#f3e9da"     # tone for built-in joinery carcasses in plan
ASSUME = "#9a5a00"     # colour for assumed items (switches, sockets, heights not in the doc)

# line weights (pt)
LW_CUT = 1.0
LW_JOIN = 0.55
LW_FURN = 0.35
LW_THIN = 0.25

# ------------------------------------------------------------------ A2c geometry (DESIGN_A2C.md §11)
H = 2.90; HEAD = 2.40
XW = -4.819                     # walk-in west wall face
YN, YS = -5.4625, -9.1125       # master north / south wall faces
XE, XC = 1.031, 0.981           # east wall face / column MZ-12 face
NIB = (0.64, 1.031, YS, -9.0125)
BLK = (-5.019, -3.469, -5.6125, -5.3625)   # MZ-09
SKIM = -5.6175
PX0, PX1 = -3.039, -2.939       # partition P (A2c: moved 170 W)
PB0, PB1 = -2.869, -2.769       # partition P as A2b (dashed on the key plan)
DPX = PX0 - PB0                 # -0.170
SKIN = 0.0185
POCK_MOUTH, POCK_END, POCK_STUD = -6.5425, -7.4925, -7.5425
O1 = (-6.5425, -5.6125); LIN = 0.015
W2 = (-4.219, -3.619); W2C = -3.919
D1 = (-6.4125, -5.6125); D1_PIV = (-4.804, -5.635); D1_R = 0.751
DD = (0.101, 0.977); DD_HINGE = (0.977, YN); DD_R = 0.8765; DD_TIP = (0.880, -6.298)
FD1 = (-8.9625, -6.9625); FD1_OPEN = (-7.848, -6.963)
JB, JF = -4.799, -4.249         # west run back / front (550)
EBK, EF = -3.045, -3.339        # east run back / front (294 + 6 off P)
JY0, EY0, YE = -6.510, -6.5425, -8.1125   # YE = east run end
YWE = -9.0925                   # west run end (20 scribe to the S wall)
W_PANELS = [(-6.510, -6.532), (-7.300, -7.322), (-8.0905, -8.1125), (-9.0705, -9.0925)]
E_PANELS = [(-6.5425, -6.5645), (-7.300, -7.322), (-8.0905, -8.1125)]
XAX = -3.794                    # passage / batten axis
SPOTS = [("S1", -6.10, "↓"), ("S2", -6.80, "W"), ("S3", -7.10, "E"), ("S4", -7.55, "W"), ("S5", -7.85, "E"), ("S6", -8.60, "W")]
S78 = [(-3.48, -8.4225), (-3.48, -8.8225)]
DT = (-3.439, -3.039, -9.0975, -8.1475); DT_H = 0.76; APRON = 0.65
STOOL = (-3.409, -3.089, -8.8125, -8.4325); SEAT = 0.45   # tucked
STOOL_OUT = (-3.889, -3.569)                               # stool in use (x)
ENV_X = -3.939                  # seated envelope rear: buttock-knee P95 600 - knee insertion 100 = 500 behind the table front
MR = (-3.067, -3.039, -8.9225, -8.3225, 1.00, 1.90)         # wall mirror on P, arched r 0.30, springing 1.60
MRC = (MR[2] + MR[3]) / 2
ML1 = (-3.127, -8.6225, 1.93)    # centre; bar from the mirror face x -3.067 to the tip x -3.187 (120 projection)
ML1_TIP = MR[0] - 0.12
BX = -1.10
BED = (BX - 1.090, BX + 1.084, -9.046, -6.840)  # posts / duvet 2174
BEDF = (BX - 1.044, BX + 1.045)                  # frame 2089
NS_W = (-2.554, -2.154); NS_E = (-0.045, 0.355); NS_Y = (-9.046, -8.646)
POCK_TOP = 2.39
BENCH = (-1.804, -0.395, -6.806, -6.392)
RUG = (BX - 1.31, BX + 1.31, -7.50 - 1.175, -7.50 + 1.175)
FAN = (BX, -7.55, 0.66)
BEAMS = [BX - 1.0, BX + 1.0]; BEAM_W = 0.15; BEAM_SOFF = 2.71
SCONCE_X = [-2.38, 0.18]
HB = (BX - 1.42, BX + 1.42, 1.36)
ARCH = (BX, 1.641, 1.78, 2.60)
# bedroom mirror: 480 x 1800 frame, hung FLAT on French cleats on MZ-12, glass face x 0.945, centre y -6.68
MIRROR = [(0.945, -6.92), (XC, -6.92), (XC, -6.44), (0.945, -6.44)]


# ------------------------------------------------------------------ paper / views
class Sheet:
    def __init__(self):
        self.fig = plt.figure(figsize=(A3[0] / 25.4, A3[1] / 25.4))
        self.P = self.fig.add_axes([0, 0, 1, 1])
        self.P.set_xlim(0, A3[0]); self.P.set_ylim(0, A3[1]); self.P.axis("off")
        self.P.add_patch(Rectangle((10, 10), 400, 277, fill=False, lw=1.0, ec=K))

    def view(self, view, scale, origin):
        return View(self, view, scale, origin)


class View:
    def __init__(self, S, view, scale, origin):
        x0, x1, y0, y1 = view
        self.S = S; self.scale = scale
        wmm = (x1 - x0) * 1000 / scale; hmm = (y1 - y0) * 1000 / scale
        self.box = (origin[0], origin[1], wmm, hmm)
        self.D = S.fig.add_axes([origin[0] / A3[0], origin[1] / A3[1], wmm / A3[0], hmm / A3[1]])
        self.D.set_xlim(x0, x1); self.D.set_ylim(y0, y1); self.D.axis("off"); self.D.set_zorder(2)
        self.D.patch.set_alpha(0)
        self.m = scale / 1000.0

    def p(self, x, y):
        x0, _ = self.D.get_xlim(); y0, _ = self.D.get_ylim()
        return (self.box[0] + (x - x0) * 1000 / self.scale, self.box[1] + (y - y0) * 1000 / self.scale)


# ------------------------------------------------------------------ primitives
HATCH = {"rcc": "xxxx", "mas": "////", "new": None, "slab": "....", "cutj": "\\\\\\\\"}


def cut(V, x0, y0, x1, y1, kind="mas", z=3, lw=LW_CUT):
    """cut solid (wall / slab / joinery in section)."""
    if kind == "new":
        V.D.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#6b6b6b", ec=K, lw=lw, zorder=z))
    elif kind == "cutj":   # joinery cut in section
        V.D.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#d9c3a5", ec=K, lw=0.6, zorder=z))
    else:
        V.D.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="white", ec=K, lw=lw, hatch=HATCH[kind], zorder=z))


def R(V, x0, y0, x1, y1, lw=LW_JOIN, ls="-", fc="white", ec=K, z=4, hatch=None, alpha=1.0):
    V.D.add_patch(Rectangle((min(x0, x1), min(y0, y1)), abs(x1 - x0), abs(y1 - y0), fc=fc, ec=ec, lw=lw, ls=ls,
                            zorder=z, hatch=hatch, alpha=alpha))


def L(V, xs, ys, lw=LW_JOIN, ls="-", c=K, z=5):
    V.D.plot(xs, ys, color=c, lw=lw, ls=ls, zorder=z, solid_capstyle="butt")


def txt(V, x, y, s, size=6, ha="center", va="center", rot=0, weight="normal", color=K, style="normal", z=9, bg=False):
    kw = {}
    if bg:
        kw["bbox"] = dict(fc="white", ec="none", pad=0.4)
    V.D.text(x, y, s, fontsize=size, ha=ha, va=va, rotation=rot, fontweight=weight, color=color, style=style,
             zorder=z, linespacing=1.1, **kw)


def tw(s, size):
    return max(len(l) for l in s.split("\n")) * size * 0.56 * PT


def dim_chain(V, pts, at, axis="h", ref=None, size=6, over=None, color=K, z=6, fmt=None, ext=True):
    """chained dimension. axis 'h': pts are x values, dim line at y=at; 'v': pts are y values, line at x=at.
    over: {i: (dx_mm, dy_mm) | 'skip' | ('txt', label)}"""
    over = over or {}
    m = V.m; tick = 1.1 * m
    pts = list(pts)
    for p in pts:
        if ref is not None and ext:
            sgn = 1 if at > ref else -1
            if axis == "h":
                V.D.plot([p, p], [ref + sgn * 0.8 * m, at + sgn * 1.4 * m], color=color, lw=0.25, zorder=z)
            else:
                V.D.plot([ref + sgn * 0.8 * m, at + sgn * 1.4 * m], [p, p], color=color, lw=0.25, zorder=z)
        if axis == "h":
            V.D.plot([p - tick, p + tick], [at - tick, at + tick], color=color, lw=0.8, zorder=z)
        else:
            V.D.plot([at - tick, at + tick], [p - tick, p + tick], color=color, lw=0.8, zorder=z)
    if axis == "h":
        V.D.plot([min(pts) - 1.4 * m, max(pts) + 1.4 * m], [at, at], color=color, lw=0.3, zorder=z)
    else:
        V.D.plot([at, at], [min(pts) - 1.4 * m, max(pts) + 1.4 * m], color=color, lw=0.3, zorder=z)
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        o = over.get(i, (0, 0))
        if o == "skip":
            continue
        s = f"{math.floor(abs(b - a) * 1000 + 0.5 + 1e-6):.0f}" if fmt is None else fmt(a, b)
        dx, dy = (0, 0)
        if isinstance(o, tuple) and len(o) == 2 and o[0] == "txt":
            s = o[1]
        elif isinstance(o, tuple):
            dx, dy = o
        fits = tw(s, size) + 1.0 < abs(b - a) / m
        if not fits and (i not in over or (isinstance(o, tuple) and o[0] == "txt")):
            dy = 2.4
        if axis == "h":
            V.D.text((a + b) / 2 + dx * m, at + (0.6 + dy) * m, s, fontsize=size, ha="center", va="bottom", zorder=z + 1,
                     color=color, bbox=dict(fc="white", ec="none", pad=0.15))
        else:
            V.D.text(at - (0.6 + dy) * m, (a + b) / 2 + dx * m, s, fontsize=size, ha="right", va="center", rotation=90,
                     zorder=z + 1, color=color, bbox=dict(fc="white", ec="none", pad=0.15))


def level(V, h, z, s, size=5.8, side="r", c=K):
    """level marker: small triangle + text"""
    m = V.m
    V.D.add_patch(Polygon([(h, z), (h - 1.0 * m, z + 1.6 * m), (h + 1.0 * m, z + 1.6 * m)], closed=True, fc=c, ec=c, lw=0.3, zorder=8))
    if side == "r":
        V.D.text(h + 1.6 * m, z + 0.9 * m, s, fontsize=size, ha="left", va="center", zorder=8, color=c,
                 bbox=dict(fc="white", ec="none", pad=0.1))
    else:
        V.D.text(h - 1.6 * m, z + 0.9 * m, s, fontsize=size, ha="right", va="center", zorder=8, color=c,
                 bbox=dict(fc="white", ec="none", pad=0.1))


def leader(V, xy, xytext, s, size=5.8, ha="left", va="center", color=K, z=10):
    V.D.annotate(s, xy=xy, xytext=xytext, fontsize=size, ha=ha, va=va, zorder=z, color=color, linespacing=1.1,
                 arrowprops=dict(arrowstyle="-", lw=0.35, color=color, shrinkA=0, shrinkB=0),
                 bbox=dict(fc="white", ec="none", pad=0.3))


def room(V, x, y, name, sub=None, size=8):
    V.D.text(x, y, name, fontsize=size, fontweight="bold", ha="center", va="bottom", zorder=9,
             bbox=dict(fc="white", ec="none", pad=0.3), linespacing=1.05)
    if sub:
        V.D.text(x, y - 0.6 * V.m, sub, fontsize=size - 2.2, ha="center", va="top", zorder=9,
                 bbox=dict(fc="white", ec="none", pad=0.3), linespacing=1.1)


def door_swing(V, hinge, r, a0, a1, leaf_to=None, lw=LW_JOIN, z=6):
    """arc from angle a0 to a1 (deg) about hinge; leaf drawn to angle leaf_to (or point)."""
    lo, hi = sorted([a0, a1])
    V.D.add_patch(Arc(hinge, 2 * r, 2 * r, theta1=lo, theta2=hi, color=K, lw=0.35, ls=(0, (3, 1.5)), zorder=z))
    if leaf_to is not None:
        if isinstance(leaf_to, tuple):
            tip = leaf_to
        else:
            tip = (hinge[0] + r * math.cos(math.radians(leaf_to)), hinge[1] + r * math.sin(math.radians(leaf_to)))
        L(V, [hinge[0], tip[0]], [hinge[1], tip[1]], lw=1.1, z=z + 0.5)
        return tip


def spot_sym(V, x, y, r=0.035, aim=None, label=None, lsize=5.2, c=K, z=8, loff=(0.0, 0.07)):
    V.D.add_patch(Circle((x, y), r, fc="white", ec=c, lw=0.6, zorder=z))
    V.D.add_patch(Circle((x, y), r * 0.45, fc=c, ec=c, lw=0.3, zorder=z + 0.1))
    if aim:
        L(V, [x, x + aim[0]], [y, y + aim[1]], lw=0.5, c=c, z=z)
        V.D.add_patch(Polygon([(x + aim[0], y + aim[1]),
                               (x + aim[0] * 0.6 - aim[1] * 0.25, y + aim[1] * 0.6 + aim[0] * 0.25),
                               (x + aim[0] * 0.6 + aim[1] * 0.25, y + aim[1] * 0.6 - aim[0] * 0.25)],
                              closed=True, fc=c, ec=c, lw=0.2, zorder=z))
    if label:
        txt(V, x + loff[0], y + loff[1], label, size=lsize, color=c, bg=True, z=z + 1)


def socket_sym(V, x, y, ang=0, c=ASSUME, label=None, loff=(0, -0.09), s=0.06, size=5):
    """socket outlet: half-disc on a wall line, ang = direction into room (deg)"""
    a = math.radians(ang)
    V.D.add_patch(Arc((x, y), 2 * s, 2 * s, theta1=ang - 90, theta2=ang + 90, color=c, lw=0.7, zorder=8))
    px, py = -math.sin(a), math.cos(a)
    L(V, [x - px * s, x + px * s], [y - py * s, y + py * s], lw=0.7, c=c, z=8)
    L(V, [x + math.cos(a) * s, x + math.cos(a) * s * 1.7], [y + math.sin(a) * s, y + math.sin(a) * s * 1.7], lw=0.7, c=c, z=8)
    if label:
        txt(V, x + loff[0], y + loff[1], label, size=size, color=c, bg=True)


def switch_sym(V, x, y, ang=0, c=ASSUME, label=None, loff=(0, -0.09), s=0.05, size=5, n=1):
    a = math.radians(ang)
    V.D.add_patch(Circle((x + math.cos(a) * s * 0.6, y + math.sin(a) * s * 0.6), s * 0.45, fc=c, ec=c, lw=0.4, zorder=8))
    ex, ey = x + math.cos(a) * s * 0.6 + math.cos(a + 0.8) * s * 1.8, y + math.sin(a) * s * 0.6 + math.sin(a + 0.8) * s * 1.8
    L(V, [x + math.cos(a) * s * 0.6, ex], [y + math.sin(a) * s * 0.6, ey], lw=0.6, c=c, z=8)
    if label:
        txt(V, x + loff[0], y + loff[1], label, size=size, color=c, bg=True)


# ------------------------------------------------------------------ title block, legends, tables
def title_block(S, no, title, scale_txt):
    P = S.P
    x0, y0, w, h = 262, 10, 148, 46
    P.add_patch(Rectangle((x0, y0), w, h, fc="white", lw=1.0, ec=K, zorder=20))
    for yy in (32, 20, 9):
        P.plot([x0, x0 + w], [y0 + yy, y0 + yy], color=K, lw=0.5, zorder=21)
    for xx in (37, 74, 111):
        P.plot([x0 + xx, x0 + xx], [y0 + 9, y0 + 20], color=K, lw=0.5, zorder=21)
    P.text(x0 + 2.5, y0 + 40.5, PROJECT, fontsize=7.6, fontweight="bold", va="center", zorder=22)
    P.text(x0 + 2.5, y0 + 35.3, "Rustic modern Indian · teak, antique brass #c0a066, 2700 K · drawn from a2c/DESIGN_A2C.md (on DESIGN_A2B rev 3)",
           fontsize=5.0, va="center", color="#333", zorder=22)
    P.text(x0 + 2.5, y0 + 26, f"A2c-0{no}  {title}", fontsize=8.4, fontweight="bold", va="center", zorder=22)
    for i, (k, v) in enumerate((("SCALE", scale_txt), ("DATE", DATE), ("SHEET", f"A2c-0{no} of 0{NSHEETS}"), ("REVISION", "A2c / issue P1"))):
        P.text(x0 + 2 + 37 * i, y0 + 17.6, k, fontsize=5.0, color="#444", va="center", zorder=22)
        P.text(x0 + 2 + 37 * i, y0 + 12.6, v, fontsize=7.2, fontweight="bold", va="center", zorder=22)
    P.add_patch(Rectangle((x0, y0), w, 9, fc="#f2e3c9", lw=0.5, ec=K, zorder=21))
    P.text(x0 + w / 2, y0 + 4.5, "NOT FOR CONSTRUCTION UNTIL SITE CHECKS (FEASIBILITY_A2C.md §9). Units mm, to finished faces.",
           fontsize=5.4, fontweight="bold", va="center", ha="center", zorder=22)


def north_arrow(S, x, y, r=6):
    P = S.P
    P.add_patch(Circle((x, y), r, fill=False, lw=0.7, ec=K))
    P.add_patch(Polygon([(x, y + r * 0.95), (x - r * 0.35, y - r * 0.6), (x, y - r * 0.3)], closed=True, fc=K, ec=K, lw=0.5))
    P.add_patch(Polygon([(x, y + r * 0.95), (x + r * 0.35, y - r * 0.6), (x, y - r * 0.3)], closed=True, fc="white", ec=K, lw=0.5))
    P.text(x, y + r + 2.4, "N", fontsize=9, fontweight="bold", ha="center", va="center")


def scale_bar(S, x, y, scale, metres, step, label=None):
    P = S.P
    u = 1000 / scale
    n = int(round(metres / step))
    for i in range(n):
        P.add_patch(Rectangle((x + i * step * u, y), step * u, 1.4, fc=K if i % 2 == 0 else "white", ec=K, lw=0.4))
        P.text(x + i * step * u, y - 1.0, f"{int(round(i * step * 1000))}", fontsize=4.8, ha="center", va="top")
    P.text(x + metres * u, y - 1.0, f"{int(metres * 1000)} mm", fontsize=4.8, ha="left", va="top")
    P.text(x, y + 2.6, label or f"SCALE 1:{scale} @ A3", fontsize=6, fontweight="bold", va="bottom")


def view_title(S, x, y, tag, title, scale_txt, w=None):
    P = S.P
    P.add_patch(Circle((x + 4, y), 4, fc="white", ec=K, lw=0.8))
    P.text(x + 4, y, tag, fontsize=6.6, fontweight="bold", ha="center", va="center")
    P.text(x + 10, y + 0.9, title, fontsize=7.6, fontweight="bold", va="bottom")
    P.text(x + 10, y - 0.6, scale_txt, fontsize=6, va="top", color="#333")


def vt(S, x, y, tag, title, scale_txt):
    """compact view title placed under a view (paper mm)"""
    P = S.P
    P.add_patch(Circle((x + 3, y), 3, fc="white", ec=K, lw=0.7, zorder=15))
    P.text(x + 3, y, tag, fontsize=5.6, fontweight="bold", ha="center", va="center", zorder=16)
    P.text(x + 7.5, y, title, fontsize=6.8, fontweight="bold", va="center", zorder=16,
           bbox=dict(fc="white", ec="none", pad=0.3))
    P.text(x + 7.5 + tw(title, 6.8) * 1.22 + 3, y, scale_txt, fontsize=5.6, va="center", color="#333", zorder=16,
           bbox=dict(fc="white", ec="none", pad=0.3))


def notes(S, x, y, title, lines, size=5.9, lh=3.1, width=None):
    P = S.P
    if title:
        P.text(x, y, title, fontsize=7, fontweight="bold", va="top")
        y -= 4.6
    for s in lines:
        P.text(x, y, s, fontsize=size, va="top", linespacing=1.12)
        y -= lh * (s.count("\n") + 1) + 0.6
    return y


def table(S, x, y, cols, rows, widths, size=5.7, rowh=3.9, head=True, colors=None):
    P = S.P
    tw_ = sum(widths); yy = y
    allrows = ([cols] if head else []) + rows
    for ri, row in enumerate(allrows):
        nl = max(str(c).count("\n") + 1 for c in row)
        rh = rowh + (nl - 1) * 2.4
        P.add_patch(Rectangle((x, yy - rh), tw_, rh, fc="#e6e6e6" if (ri == 0 and head) else "white", ec=K, lw=0.35))
        xx = x
        for ci, c in enumerate(row):
            col = K
            if colors and ri > 0 and ci in colors:
                col = colors[ci](str(c))
            P.text(xx + 1.0, yy - rh / 2, str(c), fontsize=size, va="center", color=col,
                   fontweight="bold" if (ri == 0 and head) else "normal", linespacing=1.05)
            xx += widths[ci]
        yy -= rh
    xx = x
    for wdt in widths[:-1]:
        xx += wdt
        P.plot([xx, xx], [y, yy], color=K, lw=0.35)
    return yy


def legend(S, x, y, items, title="LEGEND", rowh=4.4):
    P = S.P
    P.text(x, y, title, fontsize=7, fontweight="bold", va="top")
    yy = y - 5.6
    for kind, lab in items:
        sx, sy, sw, sh = x, yy - 1.4, 8, 2.8
        if kind in ("rcc", "mas"):
            P.add_patch(Rectangle((sx, sy), sw, sh, fc="white", ec=K, lw=0.9, hatch=HATCH[kind]))
        elif kind == "new":
            P.add_patch(Rectangle((sx, sy), sw, sh, fc="#6b6b6b", ec=K, lw=0.9))
        elif kind == "cutj":
            P.add_patch(Rectangle((sx, sy), sw, sh, fc="#d9c3a5", ec=K, lw=0.6))
        elif kind == "join":
            P.add_patch(Rectangle((sx, sy), sw, sh, fc=JOINC, ec=K, lw=LW_JOIN))
        elif kind == "furn":
            P.add_patch(Rectangle((sx, sy), sw, sh, fc="white", ec="#444", lw=LW_FURN))
        elif kind == "duvet":
            P.add_patch(Rectangle((sx, sy), sw, sh, fill=False, ec=K, lw=0.35, ls=(0, (2.5, 1.5))))
        elif kind == "p2b":
            P.add_patch(Rectangle((sx, sy), sw, sh, fill=False, ec="#b02a1a", lw=0.6, ls=(0, (4, 2))))
        elif kind == "seat":
            P.add_patch(Rectangle((sx, sy), sw, sh, fc="#fbe7d0", ec="#b0703a", lw=0.3, hatch="...."))
        elif kind == "over":
            P.add_patch(Rectangle((sx, sy), sw, sh, fill=False, ec=K, lw=0.4, ls=(0, (3, 1.5))))
        elif kind == "door":
            P.plot([sx + 1, sx + 1], [sy - 0.4, sy + sh + 0.4], color=K, lw=1.1)
            P.add_patch(Arc((sx + 1, sy - 0.4), 2 * (sh + 0.8), 2 * (sh + 0.8), theta1=0, theta2=90, lw=0.35, ls=(0, (3, 1.5))))
        elif kind == "route":
            P.plot([sx, sx + sw], [yy, yy], color="#2b6cb0", lw=1.2, ls=(0, (6, 2, 1, 2)))
        elif kind == "clear":
            P.add_patch(Rectangle((sx, sy), sw, sh, fc="#dbeee0", ec="#2f7d45", lw=0.4))
        elif kind == "rail":
            P.plot([sx, sx + sw], [yy, yy], color=K, lw=0.6, ls="-.")
        elif kind == "led":
            P.plot([sx, sx + sw], [yy, yy], color="#c0a066", lw=1.6)
        elif kind == "spot":
            P.add_patch(Circle((sx + 4, yy), 1.3, fc="white", ec=K, lw=0.6)); P.add_patch(Circle((sx + 4, yy), 0.6, fc=K))
        elif kind == "assume":
            P.text(sx + 4, yy, "A", fontsize=6, color=ASSUME, fontweight="bold", ha="center", va="center")
        P.text(x + 11, yy, lab, fontsize=5.6, va="center")
        yy -= rowh
    return yy


def save(S, n, slug, pdf):
    S.fig.savefig(os.path.join(HERE, f"a2c_sheet{n}_{slug}.png"), dpi=150)
    pdf.savefig(S.fig)
    plt.close(S.fig)


# ------------------------------------------------------------------ plan building blocks
def plan_walls(V, ctx=True):
    """cut walls of the suite in plan (scene metres)."""
    # north wall 18 (100, existing) with door D; MZ-09 RCC block; notch fill (new)
    cut(V, -3.469, YN, DD[0], -5.3625, "mas"); cut(V, DD[1], YN, XE, -5.3625, "mas")
    cut(V, *BLK[:1], BLK[2], BLK[1], BLK[3], "rcc") if False else cut(V, BLK[0], BLK[2], BLK[1], BLK[3], "rcc")
    cut(V, -3.469, -5.6125, PX0, YN, "new")
    # wall 19 (bath / walk-in, scene 200) with D1; wall 21 (RCC 300) south of the bath
    cut(V, -5.019, -5.3625, XW, D1[1], "mas"); cut(V, -5.019, -7.8125, XW, D1[0], "mas")
    cut(V, -5.119, -9.2525, XW, -7.8125, "rcc")
    # south wall 22 (110) with W2; SE nib; ledge outside
    cut(V, XW, -9.2225, W2[0], YS, "mas"); cut(V, W2[1], -9.2225, NIB[0], YS, "mas")
    cut(V, 0.64, -9.25, 1.231, -9.0125, "rcc")
    # east wall 23 with FD1; column MZ-12
    cut(V, XE, -9.25, 1.231, FD1[0], "mas"); cut(V, XE, FD1[1], 1.231, -5.3625, "mas")
    cut(V, XC, -6.95, XE, YN, "rcc")
    # partition P: solid south, pocket skins, north stub
    cut(V, PX0, YS, PX1, POCK_STUD, "new")
    cut(V, PX0, POCK_STUD, PX0 + SKIN, POCK_MOUTH, "new", lw=0.6); cut(V, PX1 - SKIN, POCK_STUD, PX1, POCK_MOUTH, "new", lw=0.6)
    cut(V, PX0, O1[1], PX1, YN, "new")
    if ctx:
        # bath walls
        cut(V, -8.069, -7.9625, -5.019, -7.8125, "mas")   # wall 20 (vent V3 shown as gap)
        cut(V, -8.069, -7.9625, -7.869, -5.3625, "rcc")   # west external
        cut(V, -7.869, YN, -5.019, -5.3625, "mas")        # wall 38
        # balcony parapets 34 / 35
        cut(V, 1.231, -6.96, 2.43, -6.86, "mas"); cut(V, 2.33, -9.26, 2.43, -6.86, "mas")
        # ledge / duct outside the south wall (WD-04, MZ-03) + shaft
        R(V, -3.619, -9.8325, 0.64, -9.2225, lw=0.4)
        L(V, [-3.619, 0.64], [-9.7225, -9.7225], lw=0.4)
        R(V, -5.03, -9.86, -4.24, -9.2525, lw=0.4)
        L(V, [-5.03, -4.24], [-9.86, -9.2525], lw=0.25, c=GREY); L(V, [-5.03, -4.24], [-9.2525, -9.86], lw=0.25, c=GREY)
        # V3 vent in wall 20
        R(V, -7.869, -7.9625, -6.969, -7.8125, lw=0.4)
    # W2
    R(V, W2[0], -9.2225, W2[1], YS, lw=0.5)
    L(V, [W2[0], W2[1]], [-9.168, -9.168], lw=0.5); L(V, [W2[0], W2[1]], [-9.156, -9.156], lw=0.3)
    # FD1 slider (panels parked south)
    L(V, [XE + 0.06, XE + 0.06], [FD1[0], FD1[0] + 1.04], lw=1.0); L(V, [XE + 0.12, XE + 0.12], [FD1[0], FD1[0] + 1.04], lw=1.0)
    L(V, [XE, 1.231], [FD1[0], FD1[0]], lw=0.5); L(V, [XE, 1.231], [FD1[1], FD1[1]], lw=0.5)


def plan_doors(V, d1=True, dd=True, pocket=True):
    if d1:
        # D1 opens OUT into the walk-in landing, hinge north jamb (pivot -4.804, -5.635), r 0.751, parked 84 deg
        door_swing(V, D1_PIV, D1_R, -90, 0, leaf_to=-6.0)
        R(V, -4.142, -5.706, -4.098, -5.617, lw=0.4, fc="#c0a066")
        L(V, [XW, -5.019], [D1[0], D1[0]], lw=0.5); L(V, [XW, -5.019], [D1[1], D1[1]], lw=0.5)
    if dd:
        door_swing(V, DD_HINGE, DD_R, 180, 270)
        L(V, [0.959, DD_TIP[0]], [YN, DD_TIP[1]], lw=1.1, z=6.5)
        R(V, 0.894, -6.22, 0.969, -6.18, lw=0.4, fc="#c0a066")
        L(V, [DD[0], DD[0]], [YN, -5.3625], lw=0.5); L(V, [DD[1], DD[1]], [YN, -5.3625], lw=0.5)
    if pocket:
        # pocket leaf stowed (35 in 63 cavity) + closed position dashed
        cx = (PX0 + PX1) / 2
        R(V, cx - 0.0175, POCK_END, cx + 0.0175, POCK_MOUTH, lw=0.5, fc="#d9c3a5", z=6)
        R(V, cx - 0.0175, POCK_MOUTH, cx + 0.0175, POCK_MOUTH + 0.95, lw=0.35, ls=(0, (2, 1.5)), fc="none", z=6)
        # liners
        for yy in (O1[0], O1[1] - LIN):
            R(V, PX0, yy, PX1, yy + LIN, lw=0.4, fc="#d9c3a5", z=6)


def bands_over(V):
    """top bands 2.40-2.90 overhead (dashed): full length both sides, 70 filler at the south wall"""
    R(V, JB, -9.0425, JF, SKIM, lw=0.35, ls=(0, (4, 2)), fc="none", z=7)
    R(V, EF, -9.0425, EBK, SKIM, lw=0.35, ls=(0, (4, 2)), fc="none", z=7)


def runs_plan(V, detail=True, tags=True, tagsize=6):
    # west run carcass + bays: runs ALL THE WAY to the south wall (WA, WB, WC)
    R(V, JB, YWE, JF, JY0, lw=LW_JOIN, fc=JOINC)
    for a, b in W_PANELS:
        R(V, JB, b, JF, a, lw=0.4, fc="#e8d8c0")
    # east run (on P, north of the table)
    R(V, EF, YE, EBK, EY0, lw=LW_JOIN, fc=JOINC)
    for a, b in E_PANELS:
        R(V, EF, b, EBK, a, lw=0.4, fc="#e8d8c0")
    L(V, [EBK - 0.018, EBK - 0.018], [YE, EY0], lw=0.3, ls=(0, (2, 1)))   # removable back
    if detail:
        xr = (JB + JF) / 2
        L(V, [xr, xr], [-6.55, -7.28], lw=0.6, ls="-.")                                    # WA long hang
        L(V, [xr, xr], [-7.34, -8.07], lw=0.6, ls="-."); L(V, [xr + 0.03, xr + 0.03], [-7.34, -8.07], lw=0.4, ls="-.")  # WB
        L(V, [xr, xr], [-8.13, -9.05], lw=0.6, ls="-.")                                    # WC long hang
        V.D.add_patch(Circle((xr, (-8.1125 + -9.0705) / 2), 0.012, fc=K, zorder=6))       # WC centre drop bracket
        for y0, y1, n in ((-6.532, -7.300, 8), (-7.322, -8.0905, 8), (-8.1125, -9.0705, 10)):
            for i in range(1, n):
                yy = y0 + (y1 - y0) * i / n
                L(V, [JB + 0.07, JF - 0.07], [yy + 0.012, yy - 0.012], lw=0.25, c="#777")
        R(V, EF + 0.01, -7.300, EBK - 0.02, -6.5645, lw=0.0, fc="none", hatch="////", ec="#999")
        R(V, EF + 0.01, -8.0905, EBK - 0.02, -7.322, lw=0.0, fc="none", hatch="xx", ec="#999")
        L(V, [EF + 0.04, EBK - 0.04], [-7.706, -7.706], lw=0.6, ls="-.")              # EB end-on rail 250
    if tags:
        for s, x, y in (("WA", (JB + JF) / 2, -6.916), ("WB", (JB + JF) / 2, -7.706), ("WC", (JB + JF) / 2, -8.75),
                        ("EA", (EF + EBK) / 2, -6.93), ("EB", (EF + EBK) / 2, -7.88)):
            V.D.text(x, y, s, fontsize=tagsize, ha="center", va="center", zorder=12, fontweight="bold",
                     bbox=dict(fc="white", ec=K, lw=0.4, boxstyle="round,pad=0.2"))


def dressing_plan(V, detail=True, seated=False):
    """table DT on P (user faces EAST, W2 on the right), stool tucked, wall mirror MR on P, ML1 on top"""
    if seated:
        # seated envelope (stool pulled out): table front -> x -3.939 (500), hatched light
        R(V, ENV_X, -8.88, DT[0], -8.365, lw=0.3, fc="#fbe7d0", ec="#b0703a", hatch="....", z=3.8)
        R(V, STOOL_OUT[0], -8.8125, STOOL_OUT[1], -8.4325, lw=LW_FURN, ls=(0, (2, 1)), fc="none", z=5, ec="#b0703a")
    R(V, DT[0], DT[2], DT[1], DT[3], lw=LW_FURN + 0.15)
    R(V, STOOL[0], STOOL[2], STOOL[1], STOOL[3], lw=LW_FURN, ls=(0, (2, 1)), fc="none", z=5)
    R(V, MR[0], MR[2], MR[1], MR[3], lw=0.6, fc="#8f6a44", z=6)            # mirror (above the top) on P
    if detail:
        for yy in (DT[2] + 0.03, DT[3] - 0.03):                              # front legs 25 in
            V.D.add_patch(Circle((DT[0] + 0.025, yy), 0.018, fc="none", ec=K, lw=0.3, zorder=6))
        R(V, ML1_TIP, ML1[1] - 0.225, MR[0], ML1[1] + 0.225, lw=0.4, fc="#c0a066", z=6.5)   # ML1 bar (120 proj.)


def bedroom_furn(V, rug=True):
    if rug:
        R(V, RUG[0], RUG[2], RUG[1], RUG[3], lw=0.3, ls=(0, (1, 1.5)), fc="none", z=3.5, ec="#666")
    # headboard panel
    R(V, HB[0], -9.1035, HB[1], -9.0675, lw=0.4, fc="#e8d8c0")
    # bed: frame 2089 (solid) + duvet / foot posts 2174 (dashed overhang, foot to pillows)
    R(V, BEDF[0], BED[2], BEDF[1], BED[3], lw=0.6, z=4)
    R(V, BED[0], NS_Y[1] + 0.02, BED[1], BED[3], lw=0.35, ls=(0, (2.5, 1.5)), fc="none", z=4.3)
    for px in ((BX - 0.92, BX - 0.06), (BX + 0.06, BX + 0.92)):
        V.D.add_patch(FancyBboxPatch((px[0], BED[2] + 0.10), px[1] - px[0], 0.30, boxstyle="round,pad=0,rounding_size=0.05",
                                     fc="white", ec="#555", lw=0.3, zorder=4.5))
    L(V, [BED[0] + 0.02, BED[1] - 0.02], [-8.30, -8.42], lw=0.3, c="#777", z=4.5)
    for xx in (BED[0], BED[1] - 0.09):
        R(V, xx, BED[3], xx + 0.09, BED[3] + 0.09, lw=0.5, fc="#e8d8c0", z=4.6)
    # nightstands
    for a, b in (NS_W, NS_E):
        R(V, a, NS_Y[0], b, NS_Y[1], lw=LW_FURN, ec="#444")
    # bench
    R(V, BENCH[0], BENCH[2], BENCH[1], BENCH[3], lw=LW_FURN, ec="#444")
    # mirror on MZ-12 (turned 12 deg N)
    V.D.add_patch(Polygon(MIRROR, closed=True, fc="#8f6a44", ec=K, lw=0.5, zorder=6))
    # carved panel (north wall) + kalamkari
    R(V, BX - 0.36, YN - 0.035, BX + 0.36, YN, lw=0.4, fc="#e8d8c0")
    R(V, -2.35, YN - 0.03, -1.73, YN, lw=0.4, fc="#e8d8c0")


def bath_fixtures(V):
    R(V, -7.869, -6.63, -7.349, -5.53, lw=0.45)                     # vanity
    V.D.add_patch(FancyBboxPatch((-6.74, -6.02), 0.38, 0.50, boxstyle="round,pad=0,rounding_size=0.14", fc="white", ec=K, lw=0.45, zorder=5))
    R(V, -6.77, -5.56, -6.33, YN, lw=0.45)                          # WC cistern
    L(V, [-6.95, -6.0], [-6.78, -6.78], lw=1.0); L(V, [-6.95, -6.95], [-7.8125, -6.78], lw=1.0)   # screen
    R(V, -5.439, -7.7125, -5.019, -6.8125, lw=0.35, fc="none")      # bench
    V.D.add_patch(Circle((-6.5, -7.60), 0.15, fc="none", ec=GREY, lw=0.35, zorder=5))


def route(V, pts, z=7.5):
    V.D.plot([p[0] for p in pts], [p[1] for p in pts], color="#2b6cb0", lw=1.1, ls=(0, (6, 2, 1, 2)), zorder=z)
    (x1, y1), (x2, y2) = pts[-2], pts[-1]
    V.D.annotate("", xy=(x2, y2), xytext=(x1 + (x2 - x1) * 0.6, y1 + (y2 - y1) * 0.6),
                 arrowprops=dict(arrowstyle="-|>", color="#2b6cb0", lw=1.0, mutation_scale=7), zorder=z)


# =================================================================== SHEET 1 — key plan 1:50
def sheet1(pdf):
    S = Sheet()
    V = S.view((-8.40, 3.10, -10.75, -4.65), 50, (16, 156))
    plan_walls(V); plan_doors(V); runs_plan(V, detail=True, tags=True, tagsize=5); dressing_plan(V, detail=False)
    bedroom_furn(V); bath_fixtures(V)
    # A2b partition P, dashed (for comparison) + 170 shift
    R(V, PB0, YS, PB1, YN, lw=0.6, ls=(0, (4, 2)), fc="none", ec="#b02a1a", z=7)
    leader(V, (PB1, -7.95), (-1.95, -10.00), "P as A2b (dashed, x −2.869…−2.769):\nremoved in A2c, floor continuous", size=5.0,
           ha="center", color="#b02a1a")
    dim_chain(V, [PX1, PB1], -5.90, "h", size=5.4, color="#b02a1a", fmt=lambda a, b: "170")
    # batten overhead
    L(V, [XAX, XAX], [SKIM, YS], lw=0.35, ls=(0, (6, 2)))
    # balcony
    L(V, [1.231, 2.33], [-8.96, -8.96], lw=0.35, ls=(0, (4, 2)))
    R(V, 1.55, -8.35, 2.05, -7.85, lw=0.35)
    txt(V, 1.80, -8.10, "teak\nchair", size=4.8)
    room(V, -1.55, -4.95, "FAMILY LOUNGE", None, size=6.5)
    room(V, -6.4, -4.95, "BEDROOM 2", None, size=6.5)
    room(V, -0.95, -7.62, "MASTER BEDROOM", "3970 x 3650 = 14.49 m²\n(A2b 13.87: +0.62 m², +4.5 %)", size=7.5)
    room(V, XAX, -6.15, "WALK-IN", None, size=6)
    txt(V, XAX, -7.62, "1780 x 3500\n= 6.23 m²\npassage\n910", size=5, bg=True)
    room(V, -6.45, -6.25, "ENSUITE", "2850 x 2350 = 6.70 m²\n(unchanged)", size=7)
    room(V, 1.78, -7.30, "BALCONY", "1100 x 2000\n= 2.20 m²", size=6)
    txt(V, -7.60, -6.08, "vanity", size=4.8, rot=90); txt(V, -6.55, -5.80, "WC", size=4.8)
    txt(V, -6.40, -7.30, "shower", size=4.8, style="italic")
    route(V, [(0.54, -5.55), (0.40, -6.05), (-2.20, -6.12), (XAX, -6.12), (-4.60, -6.12), (-5.30, -6.12)])
    route(V, [(0.54, -5.55), (0.62, -6.40), (0.56, -7.20), (0.75, -7.40), (1.35, -7.40)])
    # clearance dimensions (bed axis -1.10)
    dim_chain(V, [PX1, BED[0]], -8.05, "h", size=5.4, fmt=lambda a, b: "749 posts")
    dim_chain(V, [BED[1], XE], -8.05, "h", size=5.4, fmt=lambda a, b: "1047 posts")
    dim_chain(V, [PX1, BEDF[0]], -8.32, "h", size=5.2, fmt=lambda a, b: "795 frame")
    dim_chain(V, [BEDF[1], XE], -8.32, "h", size=5.2, fmt=lambda a, b: "1086 frame")
    txt(V, -1.70, -7.25, "rug 2620 x 2350\n(dotted)", size=4.6, color=GREY, style="italic", bg=True)
    leader(V, (-4.64, -9.55), (-6.30, -10.25), "duct / shaft (outside, unchanged)", size=5.0, ha="center")
    leader(V, (-0.40, -9.78), (0.30, -10.25), "ledge / chajja outside S wall (MZ-03)", size=5.0, ha="center")
    dim_chain(V, [BENCH[3], YN], -0.70, "v", size=5.6, over={0: (0, -0.2)})
    dim_chain(V, [JF, EF], -7.10, "h", size=5.2, over={0: (0, 0.2)})
    leader(V, (0.95, -6.86), (1.45, -6.45), "pinch bed foot post →\nmirror (hung FLAT) 961", size=5.2)
    leader(V, (1.06, -7.40), (1.30, -9.55), "FD1 2000 slider; north\nhalf clear 885 (way out)", size=5.2)
    leader(V, (-2.99, -6.08), (-2.55, -5.18), "O1 899 clear, pocket leaf (moved 170 W with P)", size=5.2)
    leader(V, (-4.45, -5.69), (-5.85, -5.10), "D1 opens OUT, parks 84°", size=5.2, ha="center")
    leader(V, (0.92, -6.25), (1.60, -5.40), "door D parks 84° on\nbrass stop (lever 25 clear)", size=5.2)
    leader(V, (W2C, -9.20), (-3.85, -10.08), "W2 600 (fully clear)", size=5.2, ha="center")
    leader(V, ((DT[0] + DT[1]) / 2, -8.70), (-2.30, -9.48), "dressing table on P,\nfacing E (W2 on the right)", size=5.0)
    leader(V, (0.84, -9.06), (1.10, -10.08), "SE nib 100", size=5.2, ha="center")
    leader(V, (-4.2, -5.50), (-4.30, -4.85), "MZ-09 RCC block (150 proud)", size=5.2, ha="center")
    leader(V, (1.006, -6.0), (1.55, -5.85), "MZ-12 (50 proud)", size=5.0)
    dim_chain(V, [-7.869, -5.019, XW, PX0, PX1, XE], -10.50, "h", ref=-9.85, size=5.6, over={1: (0, 2.2), 3: (0, 2.2)})
    dim_chain(V, [YS, FD1[0], FD1[1], YN], 2.95, "v", ref=2.43, size=5.6, over={0: (0, 1.8)})
    dim_chain(V, [-7.8125, YN], -8.20, "v", ref=-8.069, size=5.6)
    north_arrow(S, 396, 270)
    scale_bar(S, 252, 268, 50, 4, 1)
    yy = legend(S, 252, 258, [("rcc", "RCC (MZ-09, MZ-12, nib, columns)"), ("mas", "Existing masonry / partition (cut)"),
                              ("new", "New partition P (A2c position) + notch fill"), ("p2b", "P at the A2b position (for comparison)"),
                              ("join", "Built-in joinery (teak, toned)"),
                              ("furn", "Loose furniture (white, thin)"), ("duvet", "Duvet / post overhang, rug (dashed)"), ("over", "Overhead: top band 2.40–2.90, batten"),
                              ("door", "Door + swing"), ("route", "Route: bedroom → walk-in → ensuite / FD1")])
    notes(S, 252, yy - 1, "NOTES", [
        "1. Geometry: DESIGN_A2C.md (scene metres) on DESIGN_A2B rev 3 /",
        "   plan_corrected.json / WD-04. mm to finished faces; verify on site.",
        "2. A2c moves P (and O1 / pocket) 170 W: x −3.039…−2.939. Set P out",
        "   from the MEASURED bath-wall face + 1780 (900 comfort target).",
        "3. Bed axis x −1.10 (A2b −1.04): bed set, beams, fan, rug, bench and",
        "   sconces shift 60 W. Axes −1.04 / −1.15 tabled in DESIGN_A2C §8.",
        "4. Walk-in clear 1780 wall to P. Bedroom area excludes MZ-12 / nib.",
        "5. Bedroom mirror on MZ-12 hung FLAT (FEASIBILITY_A2B remedy).",
        "6. Bed: frame 2089 solid, duvet / foot posts 2174 dashed.",
        "7. No new recesses; no plumbing change; D1 opens OUT (as A2b).",
    ], size=5.5, lh=2.9)
    rows = [["North passage, walk-in", "≥ 750 min / 900 comf.", "910", "OK (comf., 10 tol.)"],
            ["Table zone, stool tucked", "≥ 750", "810", "OK"],
            ["Past a SEATED user (dead end)", "aim ≥ 800", "310", "NOT MET (by design)"],
            ["O1 clear (leaf stowed)", "≥ 800", "899", "OK"],
            ["Landing depth W / E", "≥ 850", "893 / 925", "OK"],
            ["Bed W side → P (posts / frame)", "≥ 600 (700 comf.)", "749 / 795", "OK"],
            ["Bed E side → E wall (posts / frame)", "≥ 900 (route)", "1047 / 1086", "OK"],
            ["Bed foot post → mirror (flat)", "≥ 800 pinch", "961", "OK"],
            ["Bench → N wall (D → O1)", "≥ 900", "929", "OK"],
            ["D1 arc → west run start", "> 0", "124", "OK"],
            ["P → W2 E jamb (W2 inside walk-in)", "≥ 100", "580", "OK"]]
    stat = lambda s: "#2f7d45" if s.startswith("OK") else ("#9a6a00" if "design" in s else "#b02a1a")
    table(S, 16, 150, ["Clearance (A2c)", "Rule", "A2c", "Status"], rows, [50, 30, 18, 30], size=5.4, rowh=3.6,
          colors={3: stat})
    rows2 = [["Master bedroom", "3970 x 3650", "14.49", "13.87"], ["Walk-in", "1780 x 3500", "6.23", "6.83"],
             ["  of which table zone", "1780 x 965", "1.72", "1.95"], ["Ensuite (unchanged)", "2850 x 2350", "6.70", "6.70"],
             ["Balcony", "1100 x 2000", "2.20", "2.20"], ["Suite total (excl. balcony)", "", "27.42", "27.40"]]
    table(S, 148, 150, ["Room", "Clear (mm)", "A2c m²", "A2b m²"], rows2, [40, 24, 14, 14], size=5.4, rowh=3.6)
    notes(S, 148, 122, "AREAS", ["Areas to finished faces, excluding joinery. Bedroom gains the", "170 strip along P (0.17 x 3.65 = 0.62 m²)."], size=5.3, lh=2.7)
    notes(S, 16, 102, "WHAT THIS PLAN SHOWS (plain English)", [
        "• P, the new 100 mm wall with the pocket door O1, moves 170 mm west (A2b position dashed red). The bedroom becomes 3.97 x 3.65 m = 14.49 m² (+0.62 m²).",
        "• The walk-in is 1.78 m wide: a 550 hanging wardrobe on the west that now runs all the way to the window wall (WA, WB, new WC), a 910 walkway,",
        "  and a 300 drawer / shoe unit on P. At the window end the dressing table stands against P: you sit facing P and its mirror, with W2 on your right.",
        "• Route bedroom → O1 (899) → walk-in landing → ensuite door D1 is unchanged. W2 is completely clear of furniture.",
        "• King bed on axis x −1.10: 749 on the walk-in side (A2b 639), 1047 on the balcony side. Bed foot → mirror (hung flat) 961.",
        "• Trade-off: someone seated at the table leaves only 310 behind them, so nobody walks past a seated user to WC. That end is a dead end.",
        "• Bigger still (client to choose): A2c-max, walk-in 1.73 m, bedroom 4.02 x 3.65 = 14.67 m² (+0.80); passage 860, table clear 760 (brief minima met).",
    ], size=5.6, lh=2.9)
    title_block(S, 1, "Key plan — master suite", "1:50 @ A3")
    save(S, 1, "keyplan", pdf)


# =================================================================== SHEET 2 — walk-in enlarged plan 1:25
def sheet2(pdf):
    S = Sheet()
    V = S.view((-6.15, -1.80, -9.95, -5.15), 25, (14, 62))
    plan_walls(V, ctx=False); plan_doors(V, dd=False)
    cut(V, -6.15, -7.9625, -5.019, -7.8125, "mas"); cut(V, -6.15, YN, -5.019, -5.3625, "mas")
    txt(V, -5.60, -6.60, "ENSUITE", size=6.5, weight="bold", bg=True)
    runs_plan(V, detail=True, tags=True, tagsize=7); dressing_plan(V, detail=True, seated=True); bands_over(V)
    # A2b P line (dashed) in the bedroom
    R(V, PB0, YS, PB1, O1[1], lw=0.5, ls=(0, (4, 2)), fc="none", ec="#b02a1a", z=7)
    R(V, NS_W[0], NS_Y[0], NS_W[1], NS_Y[1], lw=0.45)
    R(V, PX1, -6.5925, PX1 + 0.02, -6.5275, lw=0.4, fc="#d9c3a5", z=6); R(V, PX1, -5.6275, PX1 + 0.02, -5.5625, lw=0.4, fc="#d9c3a5", z=6)
    L(V, [BED[0], BED[0]], [-8.2, -6.84], lw=0.5); L(V, [BED[0], -1.80], [-6.84, -6.84], lw=0.5)
    R(V, HB[0], -9.1035, -1.80, -9.0675, lw=0.4, fc="#e8d8c0")
    # batten + spots (overhead, dashed)
    R(V, XAX - 0.045, YS, XAX + 0.045, SKIM, lw=0.35, ls=(0, (4, 2)), fc="none", z=7)
    for tag, y, a in SPOTS:
        aim = None if a == "↓" else ((-0.10, 0) if a == "W" else (0.10, 0))
        spot_sym(V, XAX, y, r=0.03, aim=aim, label=None)
        txt(V, XAX + (0.10 if a != "E" else -0.10), y + 0.055, tag, size=5.2, color=GREY, bg=True)
    for i, (x, y) in enumerate(S78):
        spot_sym(V, x, y, r=0.025); txt(V, x - 0.11, y + (0.06 if i == 0 else -0.06), f"S{7 + i}", size=5.2, color=GREY, bg=True)
    # labels
    room(V, XAX, -5.98, "LANDING", None, size=6.5)
    txt(V, XAX, -7.25, "PASSAGE\n910", size=6.5, weight="bold", bg=True)
    txt(V, -2.40, -7.95, "BEDROOM", size=6.5, weight="bold", bg=True)
    leader(V, (-4.45, -5.72), (-6.10, -5.95), "D1 (ensuite) 800, opens OUT,\nhinge N jamb r 751, parks 84°\non brass stop x −4.12; closer", size=5.2)
    leader(V, (-4.799, -6.40), (-6.10, -6.95), "D1 arc → run start 124", size=5.2)
    leader(V, ((PX0 + PX1) / 2, -7.0), (-2.62, -7.25), "pocket: 35 leaf in\n63 steel-frame cavity", size=5.2)
    leader(V, (-2.97, -6.10), (-2.62, -6.20), "O1 899 clear\n(15 teak liners)", size=5.2)
    leader(V, (-3.469, -5.55), (-3.30, -5.25), "notch fill 430 + 5 lime skim", size=5.2)
    leader(V, (-4.40, -5.50), (-5.60, -5.28), "MZ-09 RCC block", size=5.2, ha="center")
    leader(V, (JB + 0.02, -7.4), (-6.10, -7.55), "west run 550 on 20\nbattens off wall", size=5.2)
    leader(V, (JB + 0.02, -8.6), (-6.10, -8.45), "WC (new) long hang 958,\nrail with centre bracket", size=5.2)
    leader(V, (EBK - 0.02, -7.9), (-2.62, -8.10), "east run 294 + 6 off P;\nown removable back", size=5.2)
    leader(V, (PB1, -8.0), (-2.30, -7.60), "P as A2b (dashed)", size=5.0, color="#b02a1a")
    leader(V, (MR[1] - 0.01, MR[2] + 0.05), (-2.62, -8.85), "mirror MR 600 x 900 on P\n(solid zone), ML1 on top", size=5.2)
    leader(V, (DT[1] - 0.05, DT[2] + 0.03), (-2.62, -9.30), "table 950 x 400 x 760\nstool 380 x 320, seat 450", size=5.2)
    leader(V, (-3.74, -8.80), (-6.10, -9.62), "seated envelope (stool out) 500:\n310 left to WC, dead end", size=5.2, color="#b0703a")
    leader(V, (W2C + 0.10, -9.20), (-3.50, -9.82), "W2 600, fully clear", size=5.2)
    leader(V, (-4.50, -9.07), (-6.10, -9.22), "band filler 70\n(both sides)", size=5.2)
    # dimensions
    dim_chain(V, [XW, JB, JF, EF, EBK, PX0, PX1], -6.70, "h", size=5.6, over={0: (-2.2, 2.2), 3: (0, 0), 4: (2.0, 2.2)})
    dim_chain(V, [JF, ENV_X, DT[0], DT[1]], -8.24, "h", size=5.6)
    dim_chain(V, [JF, DT[0]], -8.95, "h", size=5.6, fmt=lambda a, b: "810 stool tucked")
    dim_chain(V, [XW, W2[0], W2[1], PX0], -9.75, "h", ref=-9.2225, size=5.8)
    dim_chain(V, [XW, PX0], -5.32, "h", size=5.8, over={0: (6, 0)})
    dim_chain(V, [YWE, -9.0705, -8.1125, -8.0905, -7.322, -7.300, -6.532, JY0], -4.10, "v", size=5.6,
              over={0: "skip", 2: "skip", 3: ("txt", "768"), 4: "skip", 6: "skip"})
    dim_chain(V, [YS, JY0, SKIM], -5.30, "v", ref=-5.119, size=5.8)
    dim_chain(V, [YE, -8.0905, -7.322, -7.300, -6.5645, EY0], -3.44, "v", size=5.6, over={0: "skip", 1: ("txt", "768"), 2: "skip", 4: "skip"})
    dim_chain(V, [EY0, SKIM], -3.44, "v", size=5.6)
    dim_chain(V, [DT[2], MR[2], MR[3], DT[3], YE], -2.66, "v", size=5.0, over={3: (2.4, 0)})
    dim_chain(V, [YS, POCK_STUD, POCK_MOUTH, O1[1], YN], -1.92, "v", size=5.8, over={3: (0, 0)})
    north_arrow(S, 392, 262)
    scale_bar(S, 200, 70, 25, 1, 0.25)
    view_title(S, 18, 272, "2", "WALK-IN — ENLARGED PLAN", "1:25 @ A3   (plan cut at 1.00 m; dashed = overhead)")
    rows = [["WA", "550", "768", "Long hang, brass oval rail 1980 (drop 1858); 2.10 shelf; mojari row ≈ 8"],
            ["WB", "550", "768", "Double hang 1980 / 1030; 2.10 shelf"],
            ["WC", "550", "958", "NEW: long hang 1980, centre drop bracket; 2.10 shelf; mojari ≈ 10"],
            ["EA", "294+6", "736", "4 flush drawers 100–900 (≈ 250 internal); worktop 930–960;\nopen shelves 1320 / 1710 / 2100; back removable (pocket)"],
            ["EB", "294+6", "768", "Shoes 5 levels 122…800 on brass heel rods (10–15 pairs);\nshelf 1000; end-on short rail 1980 (250); shelf 2100"],
            ["Band", "550 / 294", "full", "Closed cupboards 2404–2815, bypass sliding leaves; east band\nalso over the table; u/s 2420 over the D1 landing"],
            ["Table", "400", "950", "Teak 950 x 400 x 760 on P, apron u/s 650, 2 trays; stool seat\n450 tucks; mirror 600 x 900 arched on P z 1.00–1.90; ML1 5 W"]]
    yy = table(S, 200, 272, ["Bay", "Depth", "Clear", "Contents (heights AFF)"], rows, [12, 15, 12, 100], size=5.3, rowh=3.6)
    rows = [["North passage (z 0.11 / 1.00 / 1.80)", "≥ 750 min / 900 comf.", "910 / 910 / 910"],
            ["Table zone, stool tucked (z 0.11/1.00/1.80)", "≥ 750", "835 / 1182 / 1182; min 810"],
            ["Behind a SEATED user (envelope 500)", "aim ≥ 800", "310 (dead end, WC only)"],
            ["O1 clear; leaf / cavity", "≥ 800", "899; 35 in 63"],
            ["Landing depth W / E x width", "≥ 850", "893 / 925 x 1780"],
            ["Thigh room seat 450 → apron 650", "190–200", "200"],
            ["Elbows seated → S wall / EB return", "≥ 240", "490 / 510"],
            ["Mirror MR → pocket end stud", "solid zone", "780 south"],
            ["D1 arc → west run / → EA", "> 0", "124 / ≥ 710"],
            ["Band door plane → spot body; top → batten", "≥ 40", "≥ 50; 45"],
            ["Run front → W2 W jamb; P → W2 E jamb", "> 0; ≥ 100", "30; 580"]]
    yy = table(S, 200, yy - 4, ["Check", "Rule", "A2c"], rows, [52, 24, 40], size=5.2, rowh=3.4)
    yy = legend(S, 200, yy - 3, [("new", "Partition P (A2c, steel pocket frame)"), ("p2b", "P at A2b position"),
                                 ("join", "Teak carcass / panels (22)"), ("rail", "Hanging rail"), ("over", "Overhead band / batten"),
                                 ("seat", "Seated envelope (stool out)"), ("spot", "Brass spot (ceiling / batten)")], rowh=3.7)
    notes(S, 316, 128, "NOTES", [
        "1. West run runs to the S wall (end panel −9.0925,",
        "   20 scribe). East run stops at y −8.1125.",
        "2. Table 15 off the S wall, 35 off EB's end panel;",
        "   back scribed to P, no modesty panel.",
        "3. East run + mirror fixed to P's SOLID zone only,",
        "   never into the pocket zone (y −7.5425…−6.5425).",
        "4. S6 re-aimed 25° W onto WC; S7/S8 on the",
        "   ceiling 40 W of the table front (face fill).",
        "5. Set P out from the MEASURED bath-wall face",
        "   + 1780 (site check 1).",
    ], size=5.3, lh=2.7)
    title_block(S, 2, "Walk-in enlarged plan", "1:25 @ A3")
    save(S, 2, "walkin_plan", pdf)


# =================================================================== elevation helpers
def slab(V, h0, h1, top=H):
    cut(V, h0, top, h1, top + 0.07, "slab", lw=0.8)


def floor_line(V, h0, h1):
    L(V, [h0, h1], [0, 0], lw=1.2)
    cut(V, h0, -0.10, h1, 0, "slab", lw=0.6)


def band_elev(V, a, b, filler_end=None, sections=None):
    """top band seen in elevation between h=a..b (a<b): doors 2.404-2.815, fascia, crown"""
    R(V, a, 2.40, b, 2.404, lw=0.3)
    secs = sections or [(a, b)]
    for s0, s1 in secs:
        mid = (s0 + s1) / 2
        R(V, s0, 2.404, mid + 0.01, 2.815, lw=0.5, fc="#efe2cf")
        R(V, mid - 0.01, 2.404, s1, 2.815, lw=0.5, fc="#efe2cf")
        for x in (mid - 0.06, mid + 0.06):
            R(V, x - 0.012, 2.58, x + 0.012, 2.64, lw=0.3, fc="#c0a066")
    R(V, a, 2.815, b, 2.855, lw=0.5)
    R(V, a, 2.855, b, H, lw=0.5)


def spot_elev(V, h, zc=2.86, tilt=0):
    R(V, h - 0.031, zc - 0.135, h + 0.031, zc, lw=0.5, fc="#c0a066", z=7)


# =================================================================== SHEET 3 — walk-in elevations
def arched(V, h0, h1, z0, z1, r, n=24, fc="#dfe7ea", lw=0.6, z=6, ec=K):
    """arched-head rectangle in elevation, h0<h1, head radius r springing at z1 - r"""
    hc = (h0 + h1) / 2; zs = z1 - r
    pts = [(h1, z0)] + [(hc + r * math.cos(math.radians(t)), zs + r * math.sin(math.radians(t))) for t in range(0, 181, 180 // n)] + [(h0, z0)]
    if abs((h1 - h0) / 2 - r) > 1e-6:
        pts = [(h1, z0), (h1, zs)] + [(hc + (h1 - h0) / 2 * math.cos(math.radians(t)), zs + r * math.sin(math.radians(t))) for t in range(0, 181, 180 // n)] + [(h0, zs), (h0, z0)]
    V.D.add_patch(Polygon(pts, closed=True, fc=fc, ec=ec, lw=lw, zorder=z))


def mirror_elev(V, h0, h1):
    """MR seen face-on: teak frame 45 + 8 brass fillet, glass, arched head (r 0.30, springing 1.60)"""
    arched(V, h0, h1, MR[4], MR[5], 0.30, fc="#8f6a44", lw=0.7, z=6)
    arched(V, h0 + 0.045, h1 - 0.045, MR[4] + 0.045, MR[5] - 0.045, 0.255, fc="#c0a066", lw=0.3, z=6.1)
    arched(V, h0 + 0.053, h1 - 0.053, MR[4] + 0.053, MR[5] - 0.053, 0.247, fc="#dfe7ea", lw=0.4, z=6.2)


def table_elev(V, h0, h1, drawers=True):
    """dressing table seen from the front: top 30, cusped apron 80 (u/s 0.65), turned legs"""
    R(V, h0, 0.73, h1, DT_H, lw=0.7, fc="#d9c3a5", z=5.5)
    R(V, h0 + 0.025, APRON, h1 - 0.025, 0.73, lw=0.5, fc="#e8d8c0", z=5.5)
    if drawers:
        w = (h1 - h0 - 0.13) / 2
        for k in range(2):
            xa = h0 + 0.05 + k * (w + 0.03)
            R(V, xa, 0.665, xa + w, 0.715, lw=0.3, fc="none", z=5.6)
            V.D.add_patch(Circle((xa + w / 2, 0.69), 0.011, fc="#c0a066", ec=K, lw=0.2, zorder=5.7))
    for xx in (h0 + 0.025, h1 - 0.065):
        R(V, xx, 0.015, xx + 0.04, APRON, lw=0.5, fc="#e8d8c0", z=5.4)
        R(V, xx - 0.003, 0, xx + 0.043, 0.015, lw=0.3, fc="#c0a066", z=5.4)


def sheet3(pdf):
    S = Sheet()
    # ---------------- A: west run (looking west): h = y, full length WA / WB / WC
    A = S.view((-9.40, -5.00, -0.36, 2.97), 25, (16, 150))
    slab(A, -9.40, -5.00); floor_line(A, -9.40, -5.00)
    cut(A, -9.2225, 0, YS, 0.30, "mas"); cut(A, -9.2225, 2.40, YS, H, "mas")
    R(A, -9.2225, 0.30, YS, 2.40, lw=0.4); L(A, [-9.168, -9.168], [0.30, 2.40], lw=0.5)
    cut(A, BLK[2], 0, BLK[3], H, "rcc"); cut(A, BLK[3], 0, -5.00, H, "mas")
    L(A, [SKIM, SKIM], [0, H], lw=0.4)
    R(A, D1[0], 0, D1[1], HEAD, lw=0.7, fc="#f4f4f4")
    R(A, -5.754, 0.01, -5.635, 2.375, lw=0.5, fc="#d9c3a5")
    txt(A, (D1[0] + D1[1]) / 2 - 0.12, 1.20, "D1 to ensuite\n800 x 2400\n(leaf parked\nopen 84°)", size=5.3, bg=True)
    R(A, YWE, 0.05, JY0, 0.10, lw=0.3, fc="#cccccc")
    L(A, [YWE, JY0], [0.10, 0.10], lw=0.5)
    R(A, YS, 0, YWE, HEAD, lw=0.4, fc="#d9c3a5")                      # 20 scribe filler at the S wall
    for a, b in W_PANELS:
        R(A, b, 0, a, HEAD, lw=0.5, fc="#e8d8c0")
    bays = ((-6.532, -7.300), (-7.322, -8.0905), (-8.1125, -9.0705))
    for y0, y1 in bays:
        R(A, y1, 2.078, y0, 2.10, lw=0.4, fc="#f3ece0")
        L(A, [y1, y0], [2.072, 2.072], lw=1.2, c="#c0a066")
    L(A, [-7.300, -6.532], [1.98, 1.98], lw=1.0, c=K)                    # WA rail
    for zz in (1.98, 1.03):
        L(A, [-8.0905, -7.322], [zz, zz], lw=1.0, c=K)                   # WB rails
    L(A, [-9.0705, -8.1125], [1.98, 1.98], lw=1.0, c=K)                  # WC rail
    L(A, [-8.5915, -8.5915], [1.98, 2.078], lw=1.0, c=K)                 # WC centre drop bracket
    for i in range(7):
        y = -6.58 - i * 0.10
        R(A, y - 0.07, 0.15 + (i % 3) * 0.08, y, 1.96, lw=0.25, fc="none", ec="#999")
    for i in range(8):
        y = -7.36 - i * 0.09
        R(A, y - 0.06, 1.25 + (i % 3) * 0.06, y, 1.96, lw=0.25, fc="none", ec="#999")
        R(A, y - 0.06, 0.45 + (i % 2) * 0.08, y, 1.01, lw=0.25, fc="none", ec="#999")
    for i in range(9):
        y = -8.16 - i * 0.10
        if abs(y - 0.035 - (-8.5915)) < 0.05:
            continue
        R(A, y - 0.07, 0.15 + (i % 3) * 0.07, y, 1.96, lw=0.25, fc="none", ec="#999")
    for y0 in (-6.56, -8.14):
        n = 9 if y0 > -7 else 11
        for i in range(n):
            R(A, y0 - i * 0.08, 0.10, y0 - i * 0.08 - 0.06, 0.16, lw=0.25, fc="none", ec="#999")
    for y0, y1 in bays:
        for yy in (y0 - 0.03, y1 + 0.03):
            L(A, [yy, yy], [0.15, 2.05], lw=0.7, c="#c0a066", ls=(0, (1, 1)))
    band_elev(A, -9.0425, SKIM, sections=[(-9.0425, YE), (YE, -7.311), (-7.311, JY0), (JY0, SKIM)])
    R(A, YS, 2.40, -9.0425, H, lw=0.5, fc="#d9c3a5")
    R(A, JY0, 2.40, SKIM, 2.42, lw=0, fc="white", ec="none", z=4.5)
    R(A, JY0, 2.42, SKIM, 2.424, lw=0.4, z=4.6)
    L(A, [JY0, SKIM], [2.42, 2.42], lw=0.5, z=4.7)
    R(A, YS, 2.86, SKIM, H, lw=0.5, fc="#a07850")
    for tag, y, _ in SPOTS:
        spot_elev(A, y)
    for s_, y in (("WA  long hang", -6.916), ("WB  double hang", -7.706), ("WC  long hang (NEW)", -8.5915)):
        txt(A, y, 2.25, s_, size=5.6, weight="bold", bg=True)
    txt(A, -5.85, 2.62, "band over landing\nu/s 2420", size=4.8, bg=True)
    txt(A, -8.5915, 0.95, "958 clear", size=5.0, bg=True)
    dim_chain(A, [0, 0.10, 1.03, 1.98, 2.10, HEAD, 2.815, H], -5.06, "v", ref=None, size=5.6,
              over={0: (0, 0), 3: (-1.2, 0), 4: (1.0, 0)})
    dim_chain(A, [0, 0.30, HEAD, H], -9.40, "v", size=5.6)
    dim_chain(A, [YS, YWE, -9.0705, -8.1125, -8.0905, -7.322, -7.300, -6.532, JY0, SKIM], -0.17, "h", size=5.0,
              over={0: (-2.2, 0), 1: (1.6, 0), 3: (-0.2, 0), 4: ("txt", "768"), 5: (-0.2, 0), 7: (0, 0)})   # WB 768.5 → 768 as DESIGN §4.1
    vt(S, 16, 153, "A", "WEST RUN — looking west: WA, WB + new WC to the south wall", "1:25, cut on passage axis x −3.794")
    # ---------------- B: east run + dressing place on P (looking east): h = -y
    B = S.view((5.00, 9.40, -0.36, 2.97), 25, (16, 13))
    slab(B, 5.00, 9.40); floor_line(B, 5.00, 9.40)
    cut(B, 5.00, 0, 5.3625, H, "mas"); cut(B, 5.3625, 0, 5.6125, H, "rcc")
    cut(B, -YS, 0, 9.2225, 0.30, "mas"); cut(B, -YS, 2.40, 9.2225, H, "mas"); R(B, -YS, 0.30, 9.2225, 2.40, lw=0.4)
    L(B, [-SKIM, -SKIM], [0, H], lw=0.4)
    R(B, -POCK_MOUTH, 0, -POCK_STUD, HEAD, lw=0.0, fc="#f4ead8", z=2.5)          # pocket zone tone on P
    R(B, -O1[1], 0, -O1[0], HEAD, lw=0.8, fc="#f4f4f4")
    R(B, -O1[1], 0, -O1[1] + LIN, HEAD, lw=0.4, fc="#d9c3a5"); R(B, -O1[0] - LIN, 0, -O1[0], HEAD, lw=0.4, fc="#d9c3a5")
    R(B, -POCK_MOUTH, 0.01, -POCK_END, POCK_TOP, lw=0.35, fc="none", ls=(0, (2, 1.5)), z=6.5)
    txt(B, 6.08, 1.25, "O1  899 clear\nx 2400\n(pocket leaf\nstowed)", size=5.3, bg=True)
    L(B, [-EY0, -YE], [0.10, 0.10], lw=0.5); R(B, -EY0, 0.05, -YE, 0.10, lw=0.3, fc="#cccccc")
    for a, b in E_PANELS:
        R(B, -a, 0, -b, HEAD, lw=0.5, fc="#e8d8c0")
    for z0, z1 in ((0.10, 0.30), (0.30, 0.50), (0.50, 0.70), (0.70, 0.90)):
        R(B, 6.5645, z0 + 0.003, 7.300, z1 - 0.003, lw=0.45, fc="#efe2cf")
        R(B, 6.91, (z0 + z1) / 2 - 0.006, 6.95, (z0 + z1) / 2 + 0.006, lw=0.3, fc="#c0a066")
    R(B, 6.5645, 0.93, 7.300, 0.96, lw=0.5, fc="#d9c3a5")
    for zz in (1.32, 1.71, 2.10):
        R(B, 6.5645, zz - 0.04, 7.300, zz, lw=0.4, fc="#f3ece0"); L(B, [6.5645, 7.300], [zz - 0.046, zz - 0.046], lw=1.2, c="#c0a066")
    for zz in (0.122, 0.29, 0.46, 0.63, 0.80):
        L(B, [7.322, 8.0905], [zz, zz], lw=0.4); L(B, [7.322, 8.0905], [zz + 0.035, zz + 0.035], lw=0.6, c="#c0a066")
        for k in range(3):
            R(B, 7.36 + k * 0.25, zz + 0.01, 7.36 + k * 0.25 + 0.20, zz + 0.09, lw=0.25, fc="none", ec="#999")
    for zz in (1.00, 2.10):
        R(B, 7.322, zz - 0.04, 8.0905, zz, lw=0.4, fc="#f3ece0"); L(B, [7.322, 8.0905], [zz - 0.046, zz - 0.046], lw=1.2, c="#c0a066")
    B.D.add_patch(Circle((7.706, 1.98), 0.016, fc=K, zorder=6))
    for k in range(4):
        R(B, 7.62 + k * 0.06 - 0.02, 1.40, 7.62 + k * 0.06 + 0.02, 1.96, lw=0.25, fc="none", ec="#999")
    band_elev(B, -SKIM, 9.0425, sections=[(-SKIM, -EY0), (-EY0, 7.311), (7.311, -YE), (-YE, 9.0425)])
    R(B, 9.0425, 2.40, -YS, H, lw=0.5, fc="#d9c3a5")
    R(B, -SKIM, 2.86, -YS, H, lw=0.5, fc="#a07850")
    for tag, y, _ in SPOTS:
        spot_elev(B, -y)
    for x, y in S78:
        spot_elev(B, -y, zc=H)
    # dressing place on P: table, stool tucked (dashed), mirror, ML1, SO2
    table_elev(B, -DT[3], -DT[2])
    R(B, -STOOL[3], 0, -STOOL[2], SEAT, lw=0.4, fc="none", ls=(0, (2, 1)), z=5.8)
    mirror_elev(B, -MR[3], -MR[2])
    R(B, -ML1[1] - 0.225, 1.915, -ML1[1] + 0.225, 1.945, lw=0.5, fc="#c0a066", z=7)
    B.D.add_patch(Polygon([(-ML1[1] - 0.20, 1.915), (-ML1[1] + 0.20, 1.915), (-ML1[1] + 0.26, 1.70), (-ML1[1] - 0.26, 1.70)],
                          closed=True, fc="#fff3c8", ec="none", alpha=0.5, zorder=5.9))
    R(B, 8.22, 0.87, 8.28, 0.93, lw=0.4, fc=ASSUME, z=6)
    for s_, h in (("EA  drawers + shelves", 6.93), ("EB  shoes + short hang", 7.706)):
        txt(B, h, 2.25, s_, size=5.6, weight="bold", bg=True)
    txt(B, 8.6225, 2.25, "band over table", size=5.0, bg=True)
    txt(B, 7.05, 1.52, "pocket zone\n(no fixings)", size=4.6, color="#7a5a20", bg=True, z=7)
    txt(B, -MRC, 2.13, "ML1 + mirror MR 600 x 900 (P solid zone)", size=4.8, bg=True, z=8)
    txt(B, 8.31, 0.90, "SO2 (A)", size=4.6, ha="left", color=ASSUME, bg=True, z=8)
    leader(B, (8.95, 0.30), (9.22, 0.55) if False else (9.25, 0.62), "stool\n(tucked)", size=4.8, ha="center")
    dim_chain(B, [0, 0.10, 0.93, 1.32, 1.71, 2.10, HEAD, 2.815, H], 9.40, "v", ref=None, size=5.6,
              over={0: (0, -1.8), 6: (0, 0)})
    dim_chain(B, [-SKIM, -EY0, 6.5645, 7.300, 7.322, 8.0905, 8.1125, -DT[3], -DT[2], -YS], -0.17, "h", size=5.0,
              over={1: (-0.2, 0), 3: (-0.2, 0), 4: ("txt", "768"), 5: (-2.2, 0), 6: (1.6, 0), 8: (1.8, 0)})   # EB 768.5 → 768
    vt(S, 16, 16, "B", "EAST SIDE on P — east run + dressing table + mirror, looking east", "1:25")
    # ---------------- C: section at the dressing place y -8.62, looking south: h = -x
    C = S.view((2.78, 5.14, -0.36, 2.97), 25, (204, 150))
    slab(C, 2.78, 5.12); floor_line(C, 2.78, 5.12)
    cut(C, -XW, 0, 5.119, H, "rcc"); cut(C, -PX1, 0, -PX0, H, "new")
    L(C, [-XW, -PX0], [0.09, 0.09], lw=0.4, c="#999")
    # W2 beyond (fully clear)
    R(C, -W2[1], 0.30, -W2[0], HEAD, lw=0.9, fc="#eef3f6", z=2.6)
    R(C, -W2[1] + 0.03, 0.33, -W2[0] - 0.03, HEAD - 0.03, lw=0.4, fc="none", z=2.7)
    R(C, -W2[1] + 0.02, 2.33, -W2[0] - 0.02, 2.37, lw=0.4, fc="#c0a066", z=2.7)
    # WC cut: back, base, shelf, rail, band
    cut(C, -(JB + 0.018), 0.10, -JB, HEAD, "cutj"); cut(C, -JF, 0.10, -JB, 0.122, "cutj")
    R(C, -(JF - 0.05), 0, -JB, 0.10, lw=0.4, fc="#e8d8c0")
    cut(C, -JF, 2.078, -JB, 2.10, "cutj")
    C.D.add_patch(Ellipse((-(JB + JF) / 2, 1.98), 0.030, 0.015, fc="#c0a066", ec=K, lw=0.4, zorder=6))
    R(C, -JF - 0.0 + 0.04, 0.22, -JB - 0.05, 1.96, lw=0.3, fc="none", ec="#999")
    cut(C, -JF, 2.40, -JB, 2.422, "cutj"); cut(C, -JF, 2.404, -(JF - 0.04), H, "cutj")
    # east band (over the table) cut
    cut(C, -EBK, 2.40, -EF, 2.422, "cutj"); cut(C, -(EF + 0.04), 2.404, -EF, H, "cutj")
    cut(C, -(XAX + 0.045), 2.86, -(XAX - 0.045), H, "cutj")
    spot_elev(C, -S78[0][0], zc=H)
    # table cut (400) with apron, leg seen; mirror cut on P; ML1
    cut(C, -DT[1], 0.73, -DT[0], DT_H, "cutj")
    cut(C, -(DT[0] + 0.025 + 0.025), APRON, -(DT[0] + 0.025), 0.73, "cutj")
    R(C, -(DT[0] + 0.065), 0, -(DT[0] + 0.025), APRON, lw=0.5, fc="#e8d8c0")
    R(C, -(-3.079), 0, -(-3.039) , APRON, lw=0.5, fc="#e8d8c0")       # rear leg (notched over skirting)
    cut(C, -MR[1], MR[4], -MR[0], MR[5], "cutj")
    R(C, -MR[0], 1.915, -ML1_TIP, 1.945, lw=0.4, fc="#c0a066", z=7)                     # ML1 arm: mirror face -> tip (120)
    C.D.add_patch(Polygon([(-ML1_TIP - 0.05, 1.95), (-ML1_TIP + 0.01, 1.95), (-ML1_TIP + 0.025, 1.89), (-ML1_TIP - 0.035, 1.89)],
                          closed=True, fc="#c0a066", ec=K, lw=0.3, zorder=7))                 # shade, aimed down-out
    # stool tucked (dashed) + seated user (stool out)
    R(C, -STOOL[1], 0, -STOOL[0], SEAT, lw=0.35, fc="none", ls=(0, (2, 1)))
    R(C, -STOOL_OUT[1], 0, -STOOL_OUT[0], SEAT, lw=0.5, fc="#fbe7d0", ec="#b0703a", z=5)
    seat_c = "#b0703a"
    hip = (-(-3.80), SEAT + 0.10); knee = (-(DT[0] + 0.09), SEAT + 0.13); foot = (-(DT[0] + 0.06), 0.03)
    sh = (-(-3.72), 1.03); eye = (-(-3.66), 1.20)
    L(C, [hip[0], knee[0], foot[0]], [hip[1], knee[1], foot[1]], lw=1.6, c=seat_c, z=6)
    L(C, [hip[0], sh[0]], [hip[1], sh[1]], lw=1.8, c=seat_c, z=6)
    L(C, [sh[0], -(DT[0] + 0.12)], [sh[1] - 0.02, DT_H + 0.06], lw=1.2, c=seat_c, z=6)
    C.D.add_patch(Circle((-(-3.69), 1.25), 0.10, fc="none", ec=seat_c, lw=1.0, zorder=6))
    L(C, [eye[0], -MR[0]], [eye[1], eye[1]], lw=0.4, c=seat_c, ls=(0, (2, 1.5)), z=6)
    # SW3 on the S wall face beyond (above the table's south end), assumed
    R(C, -(-3.33) - 0.035, 1.05 - 0.035, -(-3.33) + 0.035, 1.05 + 0.035, lw=0.4, fc=ASSUME, z=7)
    txt(C, -(-3.33), 1.05 - 0.085, "SW3 (A)", size=4.4, color=ASSUME, bg=True, z=8)
    # bedroom beyond P: nightstand W, headboard
    txt(C, 2.86, 1.30, "BED-\nROOM", size=4.8, bg=True)
    txt(C, -(JB + JF) / 2, 1.10, "WC\n(cut)", size=5.2, weight="bold", bg=True, z=7)
    leader(C, (-W2C, 2.05), (3.70, 2.62), "W2 beyond — fully clear;\nTDBU linen blind", size=4.8, ha="center")
    leader(C, (-(-3.69), 1.25), (3.30, 2.12), "seated eye ≈ 1.15–1.22,\n≈ 590 to the mirror", size=4.6, ha="center", color=seat_c)
    # dims
    dim_chain(C, [-XW, -JB, -JF, -ENV_X, -DT[0], -DT[1], -PX1], -0.17, "h", size=5.0,
              over={0: (0, 1.8), 5: (0, 1.8)})
    dim_chain(C, [0, SEAT, APRON, DT_H, MR[4], MR[5], HEAD, H], 5.10, "v", ref=None, size=5.0,
              over={1: (-2.0, 0), 2: (2.0, 0)})
    vt(S, 204, 153, "C", "SECTION at the table, looking south", "1:25, y −8.62")
    # ---------------- D: P walk-in face at the table, joinery omitted — fixing zones (looking east)
    Dv = S.view((7.22, 9.40, -0.36, 2.97), 25, (312, 150))
    slab(Dv, 7.22, 9.40); floor_line(Dv, 7.22, 9.40)
    cut(Dv, -YS, 0, 9.2225, 0.30, "mas"); cut(Dv, -YS, 2.40, 9.2225, H, "mas"); R(Dv, -YS, 0.30, 9.2225, 2.40, lw=0.4)
    R(Dv, 7.22, 0, -POCK_STUD, H, lw=0.0, fc="#f4ead8", z=2.5)
    R(Dv, -POCK_END, 0, -POCK_STUD, H, lw=0.5, fc="#bbbbbb", z=2.6)     # end stud
    R(Dv, 7.22, 0.01, -POCK_END, POCK_TOP, lw=0.35, fc="none", ls=(0, (2, 1.5)), z=4)
    txt(Dv, 7.36, 1.30, "POCKET\nZONE\nno\nfixings", size=4.6, color="#7a5a20", bg=True)
    # solid zone: noggings (hatched) for the mirror cleat, ML1 box, SO2, east-run fixings
    for z0, z1 in ((1.20, 1.26), (1.60, 1.66), (1.90, 1.98)):
        R(Dv, -MR[2] - 0.05, z0, -MR[3] + 0.05, z1, lw=0.3, fc="#d8c7a0", hatch="////", z=3)
    R(Dv, 8.20, 0.84, 8.30, 0.96, lw=0.3, fc="#d8c7a0", hatch="////", z=3)
    R(Dv, -YE + 0.0, 2.30, -YS, 2.40, lw=0.3, fc="#d8c7a0", hatch="////", z=3)
    R(Dv, 7.60, 2.30, -YE, 2.40, lw=0.3, fc="#d8c7a0", hatch="////", z=3)
    mirror_elev(Dv, -MR[3], -MR[2])
    R(Dv, -ML1[1] - 0.225, 1.915, -ML1[1] + 0.225, 1.945, lw=0.5, fc="#c0a066", z=7)
    R(Dv, 8.22, 0.87, 8.28, 0.93, lw=0.4, fc=ASSUME, z=6)
    R(Dv, -DT[3], 0, -DT[2], DT_H, lw=0.45, fc="none", ls=(0, (3, 1.5)), z=5)
    R(Dv, -YE - 0.022, 0, -YE, HEAD, lw=0.45, fc="none", ls=(0, (3, 1.5)), z=5)
    txt(Dv, -MRC, 0.40, "table\n(dashed)", size=4.6, bg=True)
    txt(Dv, 7.85, 0.60, "EB end\n(dashed)", size=4.6, bg=True)
    leader(Dv, (8.25, 0.96), (8.25, 1.12) if False else (7.92, 1.10), "SO2 (A)", size=4.6, ha="center", color=ASSUME)
    leader(Dv, (-MR[3] - 0.03, 1.63), (7.85, 1.82), "ply noggings\n(cleat, ML1)", size=4.6, ha="center")
    dim_chain(Dv, [-POCK_STUD, -MR[3], -MR[2], -YS], -0.17, "h", size=5.0)
    dim_chain(Dv, [0, DT_H, MR[4], 1.60, MR[5], HEAD, H], 9.36, "v", size=5.0, over={0: (0, 0), 3: (0, 0)})
    vt(S, 312, 153, "D", "P FACE at the table (joinery omitted)", "1:25")
    # notes + legend
    yy = legend(S, 204, 140, [("new", "Partition P (cut)"), ("mas", "Masonry (cut)"), ("rcc", "RCC (wall 21)"),
                              ("cutj", "Joinery / batten in section"), ("join", "Joinery seen (old teak)"),
                              ("led", "LED lip / stile (2700 K)"), ("seat", "Seated user / stool out")], rowh=3.9)
    notes(S, 204, yy - 1, "HEIGHT DATUMS (mm AFF)", [
        "Plinth 0–100; WB lower rail 1030", "Top rails 1980; shelf line 2100", "Table top 760, apron u/s 650, seat 450",
        "Mirror 1000–1900 (springing 1600)", "Head 2400; band doors 2404–2815", "Batten u/s 2860; ceiling 2900",
    ], size=5.0, lh=2.5)
    notes(S, 266, 140, "NOTES", [
        "1. A and B are cut on the passage axis x −3.794: batten seen full length, W2 cut in the south wall.",
        "2. The west run runs to the S wall: WC (958 clear) is long hang with a centre drop bracket from the",
        "   2.10 shelf; 20 scribe filler at the S wall; run front 30 W of W2's west jamb (no overlap).",
        "3. Table 950 x 400 on P: you sit facing P (east), W2 on your right. Apron u/s 650 → thigh room 200",
        "   at seat 450; the stool tucks fully under. No modesty panel (P is behind).",
        "4. Mirror MR + ML1 + SO2 fixed into ply noggings in P's SOLID zone: MR's north edge is 780 S of",
        "   the pocket end stud (y −7.5425). Nothing fixes into the pocket zone; EA back screw-removable.",
        "5. W2 is 0 % obstructed (A2b 32 %). East band runs over the table: u/s 2404 is 504 above MR.",
        "6. Section C: seated envelope 500 (buttock–knee P95 600 − 100 under the apron): 310 left to WC.",
        "7. Garment and shoe outlines indicative. (A) = assumed position (SO2).",
    ], size=5.0, lh=2.55)
    scale_bar(S, 204, 24, 25, 1, 0.25)
    title_block(S, 3, "Walk-in elevations + section", "1:25 @ A3")
    save(S, 3, "walkin_elevations", pdf)


# =================================================================== SHEET 4 — bedroom elevations
def bed_side(V, h0, h1, cut_=False):
    """bed seen from the side / end (indicative heights, A)"""
    R(V, h0, 0.25, h1, 0.42, lw=0.5, fc="#d9c3a5", z=5.2)
    R(V, h0 + 0.02, 0.42, h1 - 0.02, 0.64, lw=0.4, fc="#f6f1e7", z=5.2)


def sheet4(pdf):
    S = Sheet()
    # ---------------- E1: headboard (south) wall, looking south, h = -x
    E = S.view((-1.30, 3.25, -0.36, 2.97), 25, (12, 150))
    slab(E, -1.231, 3.20); floor_line(E, -1.231, 3.20)
    cut(E, -1.231, 0, -XE, H, "mas")                      # east wall cut (at FD1 head: wall above 2.40)
    R(E, -XE, 0, -XE + 0.0, H, lw=0.3)
    cut(E, -PX1, 0, -PX0, H, "new")
    # FD1 cut: glass + head
    cut(E, -1.231, 0, -XE, HEAD, "mas") if False else None
    # beams cut
    for bx in BEAMS:
        cut(E, -(bx + BEAM_W / 2), BEAM_SOFF, -(bx - BEAM_W / 2), H, "cutj")
    # SE nib face
    L(E, [-NIB[0], -NIB[0]], [0, H], lw=0.6)
    txt(E, -0.835, 1.55, "SE nib\n(100\nproud)", size=4.8, bg=True)
    # terracotta arch panel (straight sides to spring, elliptical head)
    xc, a, zs, zt = ARCH
    pts = [(-(xc + a), 0.09), (-(xc + a), zs)]
    pts += [(-(xc + a * math.cos(math.radians(t))), zs + (zt - zs) * math.sin(math.radians(t))) for t in range(0, 181, 5)]
    pts += [(-(xc - a), 0.09)]
    E.D.add_patch(Polygon(pts, closed=True, fc="#e7b79a", ec="#8a4a2a", lw=0.6, zorder=3.2))
    # teak half-round bead 25 round the arch panel = the paint stop (STYLE.md PAINT EDGES)
    E.D.plot([q[0] for q in pts], [q[1] for q in pts], color="#6b4423", lw=2.2, zorder=3.3, solid_capstyle="butt")
    # headboard panel 0-1.36 (olive linen insets, no cane)
    R(E, -HB[1], 0, -HB[0], HB[2], lw=0.6, fc="#d9c3a5", z=4)
    n = 5; st = 0.07; bw = (HB[1] - HB[0] - (n + 1) * st) / n
    for k in range(n):
        xa = HB[0] + st + k * (bw + st)
        R(E, -(xa + bw), 0.18, -xa, HB[2] - 0.12, lw=0.35, fc="#8c9466", z=4.1)
    # nightstands + sconces + bed
    for a_, b_ in (NS_W, NS_E):
        R(E, -b_, 0, -a_, 0.55, lw=0.5, fc="#efe2cf", z=5)
    for sx in SCONCE_X:
        E.D.add_patch(Polygon([(-sx - 0.09, 1.50), (-sx + 0.09, 1.50), (-sx + 0.06, 1.66), (-sx - 0.06, 1.66)],
                              closed=True, fc="#f3e6c8", ec=K, lw=0.4, zorder=5))
        L(E, [-sx, -sx], [1.42, 1.50], lw=0.8, c="#c0a066")
    # bed CUT at y -7.60 (foot posts at y -6.84 are behind the viewer: not shown)
    for xa, xb in ((BEDF[0], BEDF[0] + 0.04), (BEDF[1] - 0.04, BEDF[1])):
        cut(E, -xb, 0.25, -xa, 0.42, "cutj", z=5.3)
    R(E, -BEDF[1] + 0.04, 0.25, -BEDF[0] - 0.04, 0.42, lw=0.3, fc="#efe2cf", z=5.2)      # rail seen beyond (head end)
    R(E, -BED[1], 0.42, -BED[0], 0.64, lw=0.6, fc="#f6f1e7", hatch="....", z=5.3)        # mattress + duvet cut
    # fan
    L(E, [-FAN[0], -FAN[0]], [2.62, H], lw=0.8)
    R(E, -FAN[0] - FAN[2], 2.535, -FAN[0] + FAN[2], 2.555, lw=0.5, fc="#a07850")
    E.D.add_patch(Ellipse((-FAN[0], 2.50), 0.26, 0.07, fc="#f6e9c8", ec=K, lw=0.4, zorder=6))
    L(E, [-XE + 0.0, -PX1], [0.09, 0.09], lw=0.4)     # skirting
    # labels
    txt(E, -BX, 2.20, "terracotta lime-wash arch\n(spring 1780, apex 2600)", size=5.2, bg=True)
    txt(E, -BX, 1.00, "headboard panel: teak, olive-linen insets (no cane)", size=5.0, bg=True)
    txt(E, -BX, 0.53, "KING BED cut at y −7.60 (duvet 2174, frame 2089)", size=5.0, bg=True)
    leader(E, (-(ARCH[0] + ARCH[1]) + 0.005, 1.20), (-2.55 + 0.0, 1.95) if False else (-0.45, 1.95),
           "25 teak half-round bead =\npaint stop (STYLE: PAINT EDGES)", size=4.8, ha="center")
    leader(E, (-SCONCE_X[0], 1.62), (2.85, 1.85), "brass shade\nsconce 1550", size=5.0, ha="center")
    leader(E, (-BEAMS[0], 2.75), (2.75, 2.45) if False else (2.78, 2.50), "teak beam\n150 x 190", size=5.0, ha="center")
    leader(E, (-FAN[0] + 0.40, 2.545), (0.15, 2.30), "fan Ø1320,\nopal 2700 K", size=5.0, ha="center")
    txt(E, -1.13, 1.20, "FD1\n(cut)", size=4.8, bg=True)
    dim_chain(E, [-XE, -NIB[0], -NS_E[1], -NS_E[0], -BX, -NS_W[1], -NS_W[0], -PX1], -0.17, "h", size=5.2,
              over={0: (0, 0), 1: (0, 0), 2: (0, 0), 5: (0, 0)})
    dim_chain(E, [0, 0.55, HB[2], 1.55, ARCH[2], ARCH[3], BEAM_SOFF, H], 3.22, "v", size=5.2,
              over={0: (0, 0), 6: (-1.2, 0)})
    vt(S, 14, 153, "E1", "HEADBOARD (SOUTH) WALL — looking south", "1:25, cut y −7.60 (through the bed)")
    # ---------------- E2: east wall (mirror), looking east, h = -y
    F = S.view((5.20, 9.45, -0.36, 2.97), 25, (220, 150))
    slab(F, 5.25, 9.40); floor_line(F, 5.25, 9.40)
    cut(F, 5.25, 0, -YN, H, "mas"); cut(F, -YS, 0, 9.2225, H, "mas")
    for bx in [BEAMS[1]]:
        R(F, -YN, BEAM_SOFF, -YS, H, lw=0.5, fc="#a07850")
    # column MZ-12 face (50 proud) y -6.95..YN
    L(F, [6.95, 6.95], [0, BEAM_SOFF], lw=0.8)
    # FD1 opening + panels parked south + sheer stacked south
    R(F, -FD1[1], 0, -FD1[0], HEAD, lw=0.9, fc="#eef3f6")
    R(F, 7.9625, 0.02, -FD1[0], HEAD - 0.02, lw=0.5, fc="none"); R(F, 7.9125, 0.02, -FD1[0] - 0.05, HEAD - 0.02, lw=0.35, fc="none", ls=(0, (2, 1)))
    R(F, 7.95, 0.05, 8.99, 2.44, lw=0.3, fc="#f6f1e7", hatch="||", alpha=0.9)
    L(F, [7.035, 8.927], [2.46, 2.46], lw=1.0, c="#c0a066")
    txt(F, 7.40, 1.20, "FD1 north half\n885 clear\n(way out)", size=5.2, bg=True)
    txt(F, 8.47, 1.65, "sheer stacked\nsouth", size=4.8, bg=True)
    # mirror 480 x 1800, z 0.20-2.00 (seen ~470 wide)
    R(F, 6.44, 0.20, 6.92, 2.00, lw=0.8, fc="#8f6a44", z=6)
    R(F, 6.44 + 0.045, 0.245, 6.92 - 0.045, 1.955, lw=0.5, fc="#dfe7ea", z=6.1)
    # door D parked leaf (dashed) + stop
    R(F, 5.4625, 0.0, 6.298, HEAD - 0.01, lw=0.5, fc="none", ls=(0, (3, 1.5)), z=5)
    R(F, 6.18, 0.08, 6.22, 0.12, lw=0.4, fc="#c0a066", z=6)
    txt(F, 5.88, 1.55, "door D\nparked 84°\n(dashed)", size=4.8, bg=True)
    # nightstand E + bed (cut at x -0.5)
    R(F, -NS_Y[1], 0, -NS_Y[0], 0.55, lw=0.5, fc="#efe2cf", z=4)
    bed_side(F, -BED[3], -BED[2])
    R(F, -BED[3] - 0.09, 0, -BED[3], 0.95, lw=0.5, fc="#d9c3a5", z=5.5)
    L(F, [5.4625, -YS], [0.09, 0.09], lw=0.4)
    txt(F, 6.68, 1.10, "mirror\n480 x\n1800", size=5.0, bg=True, z=7)
    leader(F, (6.20, 0.10), (5.75, 0.70) if False else (5.80, 0.85), "brass stop\ny −6.20", size=4.8, ha="center")
    dim_chain(F, [-YN, 6.44, 6.92, -FD1[1], -FD1[0], -YS], -0.17, "h", size=5.2, over={2: "skip", 4: (0, 0)})
    leader(F, ((6.92 - FD1[1]) / 2, -0.17), (7.12, -0.225), "42 (mirror → FD1 jamb)", size=4.8, ha="left")
    F.D.text(5.42, -0.17 + 0.6 * F.m, "Σ 3650", fontsize=5.0, ha="right", va="bottom", zorder=8, bbox=dict(fc="white", ec="none", pad=0.15))
    dim_chain(F, [-BED[3], -BED[2]], 0.80, "h", size=5.0, fmt=lambda a, b: "bed 2206")
    dim_chain(F, [0, 0.20, 2.00, HEAD, BEAM_SOFF, H], 9.37, "v", size=5.2, over={0: (0, 0)})
    vt(S, 220, 153, "E2", "EAST WALL — mirror + FD1, looking east", "1:25, cut x −0.50")
    # ---------------- E3: P bedroom face, looking west, h = y
    G = S.view((-9.45, -5.20, -0.36, 2.97), 25, (14, 13))
    slab(G, -9.40, -5.25); floor_line(G, -9.40, -5.25)
    cut(G, -9.2225, 0, YS, H, "mas"); cut(G, YN, 0, -5.25, H, "mas")
    # pocket zone + O1
    R(G, POCK_STUD, 0, POCK_MOUTH, H, lw=0.0, fc="#f4ead8", z=2.5)
    R(G, O1[0] - 0.065, 0, O1[1] + 0.065, HEAD + 0.065, lw=0.6, fc="#d9c3a5", z=4)
    R(G, O1[0], 0, O1[1], HEAD, lw=0.8, fc="#f4f4f4", z=4.1)
    R(G, O1[0] + LIN, 0.0, O1[1] - LIN, HEAD - 0.0, lw=0.3, fc="none", z=4.2)
    R(G, POCK_END, 0.01, POCK_MOUTH, POCK_TOP, lw=0.35, fc="none", ls=(0, (2, 1.5)), z=4)
    # view through O1: east run end + band
    R(G, -6.5645, 0.10, O1[0], HEAD, lw=0.3, fc="none", ec="#999", z=4.3)
    txt(G, -6.08, 1.30, "O1\n899 clear\nx 2400\n(view to\nlanding)", size=5.0, bg=True)
    txt(G, -7.04, 1.70, "POCKET ZONE\nno fixings\n(leaf 950 x 2380\nx 35 inside)", size=5.0, bg=True, color="#7a5a20")
    # headboard panel cut + nightstand W cut + arch panel edge + sconce
    cut(G, -9.1035, 0, -9.0675, HB[2], "cutj")
    cut(G, NS_Y[0], 0, NS_Y[1], 0.55, "cutj")
    L(G, [YS + 0.009, YS + 0.009], [0.09, 2.6], lw=0.6, c="#8a4a2a")
    L(G, [-5.49, -5.49], [1.11, 1.93], lw=1.2)
    L(G, [YS, YN], [0.09, 0.09], lw=0.4)
    txt(G, -8.30, 1.40, "P bedroom face: ivory lime-wash;\nsolid zone y < −7.5425\n(fixings / light art here only)", size=5.0, bg=True)
    txt(G, -8.85, 0.30, "NS W\n(cut)", size=4.8, bg=True)
    leader(G, (-5.49, 1.5), (-5.70, 2.25) if False else (-5.62, 2.20), "kalamkari\n(N wall, cut)", size=4.8, ha="center")
    leader(G, (O1[1] + 0.03, 1.0), (-5.45, 0.55) if False else (-5.55, 0.62), "architrave\n65 teak (A)", size=4.8, ha="center")
    dim_chain(G, [YS, POCK_STUD, POCK_MOUTH, O1[1], YN], -0.17, "h", size=5.2, over={3: (0, 0)})
    dim_chain(G, [O1[0] + LIN, O1[1] - LIN], 2.75, "h", size=5.2)
    dim_chain(G, [0, 0.09, HEAD, H], -9.33, "v", size=5.2, over={0: (4.0, 0)})
    vt(S, 14, 16, "E3", "PARTITION P — bedroom face, looking west", "1:25, cut x −2.20")
    # notes + legend
    yy = legend(S, 196, 136, [("mas", "Existing wall (cut)"), ("new", "Partition P (cut)"), ("cutj", "Joinery / beam cut"),
                              ("join", "Joinery / furniture seen"), ("over", "Hidden / parked (dashed)")], rowh=4.0)
    notes(S, 196, yy - 2, "NOTES (A2c)", [
        "1. Bed axis x −1.10 (A2b −1.04): arch, headboard",
        "   panel, nightstands, sconces, beams and fan move",
        "   60 W. P's bedroom face is now x −2.939 (170 W).",
        "2. Bedroom 3970 x 3650 = 14.49 m² (A2b 13.87).",
        "   Bed W side → P 749 posts / 795 frame;",
        "   E side → E wall 1047 / 1086 (MZ-12 997).",
        "3. Mirror old teak 480 x 1800 with 8 brass fillet,",
        "   z 200–2000, centred y −6.68 on MZ-12, hung",
        "   FLAT on French cleats (glass face x 0.945):",
        "   pinch bed foot post → mirror 961.",
        "4. Nightstand gaps: W → P 385, E → SE nib 285.",
        "5. P bedroom face: no fixings in the pocket zone;",
        "   the mirror / ML1 / SO2 boxes on the walk-in face",
        "   are in the solid zone and do not show here.",
        "6. Bed / nightstand heights indicative (A).",
        "7. Arch panel edged with a 25 teak half-round bead",
        "   (paint stop, STYLE PAINT EDGES).",
        "8. Old A2b P line (x −2.869…−2.769): continuous",
        "   floor, no threshold joint (site check 6).",
    ], size=5.2, lh=2.65)
    scale_bar(S, 196, 24, 25, 1, 0.25)
    title_block(S, 4, "Bedroom elevations", "1:25 @ A3")
    save(S, 4, "bedroom_elevations", pdf)


# =================================================================== SHEET 5 — RCP + lighting / electrical
def sheet5(pdf):
    S = Sheet()
    V = S.view((-5.30, 1.45, -9.70, -5.10), 25, (14, 70))
    plan_walls(V, ctx=False); plan_doors(V, d1=True, dd=True, pocket=False)
    # walk-in ceiling: bands (seen from below = solid outlines), batten
    R(V, JB, -9.0425, JF, SKIM, lw=0.5, fc="#f1e6d5", z=3.5); R(V, EF, -9.0425, EBK, SKIM, lw=0.5, fc="#f1e6d5", z=3.5)
    R(V, JB, YS, JF, -9.0425, lw=0.4, fc="#d9c3a5", z=3.6); R(V, EF, YS, EBK, -9.0425, lw=0.4, fc="#d9c3a5", z=3.6)
    R(V, XAX - 0.045, YS, XAX + 0.045, SKIM, lw=0.6, fc="#a07850", z=4)
    for sgn in (-1, 1):
        L(V, [XAX + sgn * 0.075, XAX + sgn * 0.075], [YS + 0.05, SKIM - 0.05], lw=1.5, c="#c0a066", z=4.1)
    # LED lip strips (L1/L2) + stile LEDs (runs are below the band; shown dotted)
    for x, y_end, y_start in ((JF - 0.03, YWE, JY0), (EF + 0.03, YE, EY0)):     # west strip incl. WC; east to EB end
        L(V, [x, x], [y_end + 0.03, y_start - 0.03], lw=1.0, c="#c0a066", ls=(0, (1, 1)), z=4.2)
    L(V, [EF + 0.02, EF + 0.02], [-7.30, -6.57], lw=1.4, c="#2b6cb0", ls=(0, (3, 1)), z=4.3)   # L3 toe-kick
    # spots
    for tag, y, a in SPOTS:
        aim = None if a == "↓" else ((-0.13, 0) if a == "W" else (0.13, 0))
        spot_sym(V, XAX, y, r=0.035, aim=aim)
        txt(V, XAX + (0.17 if a != "E" else -0.17), y + 0.07, tag, size=5.4, bg=True)
    for i, (x, y) in enumerate(S78):
        spot_sym(V, x, y, r=0.03, aim=(-0.09, -0.06 if i == 0 else 0.06))
        txt(V, x + 0.03, y + (0.09 if i == 0 else -0.09), f"S{7 + i}", size=5.4, bg=True)
    # dressing table outline (below) + ML1 mirror-top picture light on P
    R(V, DT[0], DT[2], DT[1], DT[3], lw=0.35, ls=(0, (2, 1.5)), fc="none", z=4.2)
    R(V, ML1_TIP, ML1[1] - 0.225, MR[0], ML1[1] + 0.225, lw=0.5, fc="#c0a066", z=8)
    # setting-out dimensions (walk-in): batten axis + S7/S8 off the bath-wall face / P; spot y chain from the block skim
    dim_chain(V, [XW, XAX, S78[0][0], PX0], -9.42, "h", ref=YS, size=5.2)
    txt(V, -2.99, -9.40, "S7/S8: 441 from P,\n41 W of the table front", size=4.6, ha="left", color=GREY, bg=True)
    dim_chain(V, [SKIM, -6.10, -6.80, -7.10, -7.55, -7.85, -8.60, YS], -4.12, "v", size=5.0)
    dim_chain(V, [S78[1][1], MRC, S78[0][1]], -3.30, "v", size=4.8)
    # bedroom: beams, fan, sconces
    for bx in BEAMS:
        R(V, bx - BEAM_W / 2, YS, bx + BEAM_W / 2, YN, lw=0.6, fc="#c9a77f", z=3.5)
    V.D.add_patch(Circle(FAN[:2], FAN[2], fc="none", ec=K, lw=0.5, ls=(0, (4, 2)), zorder=5))
    for a in (90, 210, 330):
        L(V, [FAN[0], FAN[0] + 0.6 * math.cos(math.radians(a))], [FAN[1], FAN[1] + 0.6 * math.sin(math.radians(a))], lw=0.8, z=5)
    V.D.add_patch(Circle(FAN[:2], 0.13, fc="#f6e9c8", ec=K, lw=0.6, zorder=6))
    for sx in SCONCE_X:
        V.D.add_patch(Polygon([(sx - 0.09, YS), (sx + 0.09, YS), (sx + 0.05, YS + 0.11), (sx - 0.05, YS + 0.11)],
                              closed=True, fc="#f3e6c8", ec=K, lw=0.5, zorder=6))
    # FD1 curtain rod
    L(V, [XE - 0.07, XE - 0.07], [-8.927, -7.035], lw=1.0, c="#c0a066")
    # ---------------- switches / sockets (ASSUMED — not in the doc)
    switch_sym(V, -0.05, YN - 0.04, ang=-90, label="SW1", loff=(0.0, -0.16))
    switch_sym(V, -3.40, SKIM - 0.04, ang=-90, label="SW2", loff=(0.08, -0.16))
    switch_sym(V, -3.33, YS + 0.04, ang=90, label="SW3", loff=(0.16, 0.13))
    switch_sym(V, NS_W[0] - 0.06, YS + 0.04, ang=90, label="SW4", loff=(-0.14, 0.16))
    switch_sym(V, NS_E[1] + 0.06, YS + 0.04, ang=90, label="SW4", loff=(0.14, 0.16))
    socket_sym(V, -2.25, YS + 0.06, ang=90, label="SO1", loff=(-0.04, 0.33))
    socket_sym(V, 0.17, YS + 0.06, ang=90, label="SO1", loff=(0.04, 0.33))
    socket_sym(V, PX0 - 0.06, -8.25, ang=180, label="SO2", loff=(-0.20, 0.0))
    socket_sym(V, 0.30, YN - 0.05, ang=-90, label="SO3", loff=(0.0, -0.17))
    socket_sym(V, PX1 + 0.05, -8.30, ang=0, label="SO3", loff=(0.18, 0.0))
    V.D.add_patch(Rectangle(((PX0 + PX1) / 2 - 0.03, -6.48), 0.06, 0.06, fc=ASSUME, ec=K, lw=0.3, zorder=9))
    txt(V, -2.77, -6.40, "DC", size=5, color=ASSUME, bg=True)
    V.D.add_patch(Rectangle((EF + 0.01, -6.62), 0.05, 0.05, fc=ASSUME, ec=K, lw=0.3, zorder=9))
    txt(V, -3.19, -6.80, "PIR", size=5, color=ASSUME, bg=True)
    R(V, JB + 0.05, -6.20, JB + 0.30, -5.80, lw=0.5, fc="none", ec=ASSUME, ls=(0, (2, 1)), z=8)
    txt(V, JB + 0.175, -6.00, "DRV", size=4.8, color=ASSUME, bg=True)
    # labels
    txt(V, -3.744, -5.85, "batten 90 x 40, u/s 2860\nC1 glow strips both sides", size=5.0, bg=True) if False else None
    leader(V, (XAX + 0.045, -6.35), (-3.40, -6.05) if False else (-3.30, -6.35), "batten 90 x 40\nu/s 2860; C1\nstrips both sides", size=5.0)
    leader(V, (BEAMS[0], -6.20), (-2.40, -5.75) if False else (-2.30, -5.80), "teak beams 150 x 190,\nsoffit 2710, at x −2.10 / −0.10", size=5.0)
    leader(V, (FAN[0] + 0.13, FAN[1]), (-0.30, -8.40), "fan Ø1320 + opal,\n2700 K 30 %, 6 W\n(on bed axis −1.10)", size=5.0)
    leader(V, (SCONCE_X[0], YS + 0.10), (-1.70, -8.65) if False else (-1.95, -8.70), "bedside sconces W / E\n(z 1550)", size=5.0)
    leader(V, (JB + 0.05, -8.30), (-5.25, -9.50), "bands seen from below", size=5.0)
    leader(V, (EF + 0.03, -8.05), (-3.20, -9.64), "L1/L2 lip + stile LEDs (W run incl. WC)", size=5.0)
    leader(V, (EF + 0.02, -7.10), (-3.55, -7.65) if False else (-3.62, -7.68), "L3 toe-kick\n(PIR 5 %)", size=5.0, color="#2b6cb0")
    leader(V, (ML1[0] + 0.0, ML1[1] + 0.1), (-2.62, -8.20), "ML1 brass picture light\non mirror top (z 1.93)", size=5.0)
    txt(V, -1.10, -6.60, "MASTER BEDROOM — CLG 2900", size=6, weight="bold", bg=True)
    txt(V, -4.05, -5.95, "WALK-IN\nCLG\n2900", size=5.0, weight="bold", bg=True)
    north_arrow(S, 262, 270)
    scale_bar(S, 14, 64, 25, 2, 0.5)
    view_title(S, 14, 282, "5", "REFLECTED CEILING + LIGHTING / ELECTRICAL PLAN", "1:25 @ A3   (looking up; walls cut at 1.00 m; orange = assumed)")
    # schedule
    rows = [["S1", "1", "Brass cyl. Ø62 x 135, snoot+louvre, 36°; down, landing", "7", "SW2 dim"],
            ["S2–S5", "4", "same, on batten, aimed 25° W/E/W/E onto runs", "4 x 7", "SW2 dim"],
            ["S6", "1", "same, on batten y −8.60, aimed 25° W onto WC", "7", "SW2 dim"],
            ["S7/S8", "2", "ceiling (−3.48, −8.42 / −8.82), ~8° W + inward (face)", "2 x 5", "SW3 dim"],
            ["ML1", "1", "brass picture light 450 on mirror top, 45° down-out", "5", "SW3 dim"],
            ["C1", "2", "0.5 W strips in batten rebates, 60° out", "2 x 0.5", "with S1–S5"],
            ["L1/L2", "—", "lip strips + stile LEDs: WA, WB, WC (new); EA, EB", "7 x 2–5", "DC (A)"],
            ["L3", "1", "EA toe-kick night route (swing-mirror LED removed)", "3", "PIR"],
            ["Fan", "1", "ceiling fan + opal light, 2700 K 30 %", "6 + fan", "SW1 / SW4"],
            ["Sconce", "2", "bedside brass shade sconces, z 1550", "2 x ~5", "SW4 2-way"],
            ["WL1/2", "(0)", "option only, not built (opal, z 1450)", "—", "—"]]
    yy = table(S, 284, 280, ["Tag", "No", "Fitting (all 2700 K, CRI ≥ 95, dim., antique brass)", "W", "Control"], rows,
               [11, 6, 72, 12, 15], size=5.0, rowh=3.5)
    rows = [["SW1", "door D latch side, z 1050: fan light, fan reg., sconces (2-way)"],
            ["SW2", "landing N face (block skim) x −3.40: S1–S6 dimmer + C1"],
            ["SW3", "S wall above the table's S end (x −3.33, z 1050): S7, S8, ML1"],
            ["SW4", "each nightstand, z 700 on the headboard panel: sconce, fan light"],
            ["SO1", "2 x twin 6 A + USB, z 300 behind nightstands (panel cut-out)"],
            ["SO2", "6/16 A (dryer), P solid zone y −8.25, z 900, above the table"],
            ["SO3", "general 6 A: N wall by D, P solid zone y −8.30 (z 300)"],
            ["DC/PIR", "pocket-leaf contact for L1/L2; PIR in EA toe-kick for L3"],
            ["DRV", "LED drivers in the west band over the landing (accessible)"]]
    yy = table(S, 284, yy - 3, ["Tag", "ASSUMED position / function (DESIGN_A2C §5 (A))"], rows, [12, 104], size=5.0, rowh=3.4,
               colors={0: lambda s: ASSUME})
    yy = legend(S, 284, yy - 3, [("spot", "Brass spot (arrow = aim)"), ("led", "LED strip (C1, L1/L2)"),
                                 ("over", "Fan sweep Ø1320"), ("assume", "Assumed item (orange)")], rowh=3.8)
    notes(S, 14, 56, "NOTES", [
        "1. 'Lights on top' only in the walk-in: no wall lights (WL1/WL2 remain an option). All lamps 2700 K, dimmable, antique brass.",
        "2. Feeds to the batten and spots drop from the ceiling slab in surface conduit inside the batten / band — no chasing of the RCC soffit.",
        "3. Switches / sockets in EXISTING walls: surface boxes or back boxes in the headboard panel / band; P is new (boxes in its solid zone only).",
        "4. No point in P's pocket zone (y −7.5425…−6.5425): ML1 feed and SO2 in P's SOLID zone. DC = magnetic contact on the pocket leaf. Electrician to confirm.",
        "5. No plumbing points change. Ensuite lighting unchanged (not shown).",
    ], size=5.3, lh=2.7)
    title_block(S, 5, "Reflected ceiling + lighting / electrical", "1:25 @ A3")
    save(S, 5, "rcp_electrical", pdf)


# =================================================================== SHEET 6 — section + details
def sheet6(pdf):
    S = Sheet()
    # ---------------- Section A-A at y -7.00 looking north, h = x
    A = S.view((-5.40, -1.85, -0.40, 3.20), 25, (16, 108))
    cut(A, -5.35, -0.20, -1.90, 0.0, "slab", lw=0.8)
    cut(A, -5.35, H, -1.90, H + 0.15, "slab", lw=0.8)
    L(A, [-5.35, -1.90], [0, 0], lw=1.2)
    cut(A, -5.019, 0, XW, H, "mas")
    # west run WA cut at y -7.0: back + battens, base, sides seen, rail, shelf, band
    cut(A, JB, 0.10, JB + 0.018, HEAD, "cutj"); R(A, XW, 0.10, JB, HEAD, lw=0.3, fc="none", hatch="..")
    cut(A, JB, 0.10, JF, 0.122, "cutj"); R(A, JB, 0, JF - 0.05, 0.10, lw=0.4, fc="#e8d8c0")
    cut(A, JB, 2.078, JF, 2.10, "cutj"); cut(A, JF - 0.04, 2.04, JF, 2.10, "cutj")
    A.D.add_patch(Ellipse(((JB + JF) / 2, 1.98), 0.030, 0.015, fc="#c0a066", ec=K, lw=0.4, zorder=6))
    L(A, [JF - 0.03, JF - 0.03], [2.04, 2.07], lw=1.5, c="#c0a066")
    cut(A, JB, 2.40, JF, 2.422, "cutj"); cut(A, JB, 2.404, JB + 0.018, H, "cutj")
    cut(A, JF - 0.04, 2.404, JF, 2.815, "cutj"); cut(A, JF - 0.064, 2.404, JF - 0.044, 2.815, "cutj")
    cut(A, JF - 0.04, 2.815, JF, H, "cutj")
    R(A, -4.75, 0.22, -4.30, 1.96, lw=0.3, fc="none", ec="#999")
    # east run EA cut: back, drawers, worktop, shelves, band
    cut(A, EBK - 0.018, 0.10, EBK, HEAD, "cutj")
    R(A, EF + 0.05, 0, EBK - 0.018, 0.10, lw=0.4, fc="#e8d8c0")
    for z0, z1 in ((0.10, 0.30), (0.30, 0.50), (0.50, 0.70), (0.70, 0.90)):
        R(A, EF, z0 + 0.003, EBK - 0.03, z1 - 0.003, lw=0.4, fc="#efe2cf")
    cut(A, EF, 0.93, EBK - 0.018, 0.96, "cutj")
    for zz in (1.32, 1.71, 2.10):
        cut(A, EF + 0.04, zz - 0.022, EBK - 0.018, zz, "cutj"); cut(A, EF, zz - 0.04, EF + 0.04, zz, "cutj")
        L(A, [EF + 0.045, EF + 0.045], [zz - 0.04, zz - 0.022], lw=1.5, c="#c0a066")
    cut(A, EF, 2.40, EBK, 2.422, "cutj"); cut(A, EF, 2.404, EF + 0.04, 2.815, "cutj"); cut(A, EF + 0.044, 2.404, EF + 0.064, 2.815, "cutj")
    cut(A, EF, 2.815, EF + 0.04, H, "cutj")
    # P cut in the pocket zone: skins + cavity + stowed leaf
    cut(A, PX0, 0, PX0 + SKIN, H, "new", lw=0.7); cut(A, PX1 - SKIN, 0, PX1, H, "new", lw=0.7)
    R(A, PX0 + SKIN, 2.40, PX1 - SKIN, 2.45, lw=0.6, fc="#999999")
    R(A, (PX0 + PX1) / 2 - 0.0175, 0.01, (PX0 + PX1) / 2 + 0.0175, 2.39, lw=0.5, fc="#d9c3a5")
    R(A, PX0 + SKIN, 2.45, PX1 - SKIN, H, lw=0.3, fc="none", hatch="////")
    # batten + spot S2 beyond
    cut(A, XAX - 0.045, 2.86, XAX + 0.045, H, "cutj")
    R(A, XAX - 0.031, 2.725, XAX + 0.031, 2.86, lw=0.5, fc="#c0a066")
    # bedroom: beam cut, rug, bed foot seen
    cut(A, BEAMS[0] - BEAM_W / 2, BEAM_SOFF, BEAMS[0] + BEAM_W / 2, H, "cutj")
    R(A, PX1, 0, -1.90, 0.012, lw=0.4, fc="#c98a5a")
    R(A, BED[0], 0.25, -1.90, 0.64, lw=0.4, fc="none")
    txt(A, (BED[0] - 1.90) / 2, 0.445, "king bed\n(cut)", size=4.2)
    # labels + dims
    txt(A, -5.18, 1.30, "ENSUITE", size=5.4, rot=90)
    txt(A, XAX, 1.10, "PASSAGE\n910", size=6, weight="bold", bg=True)
    txt(A, -2.20, 1.35, "BEDROOM", size=6, weight="bold", bg=True)
    leader(A, (JF - 0.06, 2.6), (-4.55, 3.12) if False else (-4.95, 3.12), "sliding band doors (2 tracks)", size=5.0)
    leader(A, (PX0 + 0.04, 2.42), (-2.55, 2.80) if False else (-2.40, 2.60), "pocket head\n(detail 2)", size=5.0)
    leader(A, (EBK - 0.01, 0.90), (-2.40, 1.70), "run / P junction\n(detail 1)", size=5.0)
    dim_chain(A, [-5.019, XW, JB, JF, EF, EBK, PX0, PX1], -0.30, "h", size=5.2,
              over={0: (0, 0), 1: (-1.5, -4.2), 2: (0, 0), 3: (0, 0), 4: (0, 0), 5: (-2.6, -4.2), 6: (0.8, -4.2)})
    dim_chain(A, [0, 0.10, 1.98, 2.10, HEAD, 2.815, 2.86, H], -5.30, "v", size=5.2,
              over={0: (0, 0), 1: (0, 0), 2: (-1.4, 0), 3: (1.4, 0), 5: (-1.6, 0), 6: (1.6, 0)} if False else
              {0: (0, 0), 2: (-1.6, 0), 3: (1.6, 0), 5: (-1.4, 0), 6: (1.4, 0)})
    dim_chain(A, [0, 0.93, 1.32, 1.71, 2.10], -3.40, "v", size=5.0, over={0: (0, 0)})
    view_title(S, 16, 272, "A", "SECTION A–A through walk-in + partition P (y −7.00, looking north)", "1:25   (WA long hang 550 | passage 910 | EA 294 + 6 | P pocket | bedroom)")
    # ---------------- Detail 1 — plan 1:5: pocket mouth / O1 jamb / EA start
    D = S.view((-3.31 + DPX, -2.52 + DPX, -6.69, -6.42), 5, (168, 186))
    # P: skins + steel split studs + cavity (south of mouth) ; liners at mouth
    cut(D, PX0, -6.69, PX0 + SKIN, POCK_MOUTH, "new", lw=0.7); cut(D, PX1 - SKIN, -6.69, PX1, POCK_MOUTH, "new", lw=0.7)
    for x0 in (PX0 + SKIN, PX1 - SKIN - 0.012):
        R(D, x0, POCK_MOUTH - 0.045, x0 + 0.012, POCK_MOUTH, lw=0.6, fc="#bbbbbb")
    R(D, (PX0 + PX1) / 2 - 0.0175, -6.69, (PX0 + PX1) / 2 + 0.0175, POCK_MOUTH, lw=0.6, fc="#d9c3a5")
    R(D, (PX0 + PX1) / 2 - 0.0175, POCK_MOUTH - 0.0001, (PX0 + PX1) / 2 + 0.0175, POCK_MOUTH + 0.012, lw=0.5, fc="#c0a066")
    for x0, x1 in ((PX0, PX0 + SKIN + 0.012), (PX1 - SKIN - 0.012, PX1)):
        R(D, x0, POCK_MOUTH, x1, POCK_MOUTH + LIN, lw=0.6, fc="#d9c3a5")
    # O1 opening north of the mouth (dashed leaf closed position)
    R(D, (PX0 + PX1) / 2 - 0.0175, POCK_MOUTH + LIN + 0.002, (PX0 + PX1) / 2 + 0.0175, -6.42, lw=0.4, fc="none", ls=(0, (3, 1.5)))
    # architrave bedroom face 65 x 20 (A)
    R(D, PX1, POCK_MOUTH - 0.05, PX1 + 0.020, POCK_MOUTH + LIN, lw=0.6, fc="#d9c3a5")
    # EA end panel + back (6 off P) + front
    cut(D, EF, -6.5645, EBK, POCK_MOUTH, "cutj")
    cut(D, EBK - 0.018, -6.69, EBK, -6.5645, "cutj")
    R(D, EF, -6.69, EF + 0.04, -6.5645, lw=0.5, fc="#e8d8c0")
    R(D, EF - 0.002, POCK_MOUTH - 0.002, EF + 0.045, POCK_MOUTH + 0.0, lw=0.0, fc="none")
    D.D.add_patch(Arc((EF + 0.022, POCK_MOUTH), 0.044, 0.044, theta1=0, theta2=180, lw=0.6, zorder=6))
    # lime skim on P faces
    L(D, [PX1 + 0.002, PX1 + 0.002], [-6.69, POCK_MOUTH - 0.05], lw=0.4, c="#999")
    # dims
    dim_chain(D, [EBK - 0.018, EBK, PX0, PX0 + SKIN, (PX0 + PX1) / 2 - 0.0175, (PX0 + PX1) / 2 + 0.0175, PX1 - SKIN, PX1], -6.47, "h",
              size=5.0, over={0: (0, 1.0), 1: (0, 3.8), 2: (0, 1.0), 3: (0, 3.8), 4: (0, 1.0), 5: (0, 3.8), 6: (0, 1.0)})
    dim_chain(D, [-6.5645, POCK_MOUTH, POCK_MOUTH + LIN], -3.20 + DPX, "v", size=5.0, over={0: (0, 0), 1: (0, 0)})
    txt(D, -3.13 + DPX, -6.63, "EA\n(drawers)", size=5.2, bg=True)
    leader(D, (EF + 0.022, POCK_MOUTH + 0.01), (-3.25 + DPX, -6.44), "45 rounded teak nose", size=5.0)
    leader(D, (EBK - 0.009, -6.62), (-2.98 + DPX, -6.66), "18 back, screw-removable\n(track access)", size=5.0, ha="center")
    leader(D, (PX1 - 0.009, -6.67), (-2.70 + DPX, -6.675), "12.5 board + 6 ply skin (both faces)", size=5.0)
    leader(D, ((PX0 + PX1) / 2, -6.63), (-2.70 + DPX, -6.635), "35 teak leaf stowed, 14 clear each side (63 cavity)", size=5.0)
    leader(D, (PX1 - SKIN - 0.006, POCK_MOUTH - 0.02), (-2.70 + DPX, -6.555), "steel split stud (pocket mouth)", size=5.0)
    leader(D, (PX1 + 0.01, POCK_MOUTH - 0.03), (-2.70 + DPX, -6.595), "architrave 65 x 20 (A), bedroom face", size=5.0)
    leader(D, (PX1 - 0.006, POCK_MOUTH + 0.008), (-2.70 + DPX, -6.515), "15 teak liners → O1 899 clear (900 nom.)", size=5.0)
    leader(D, ((PX0 + PX1) / 2, POCK_MOUTH + 0.006), (-2.70 + DPX, -6.475), "brass edge pull", size=5.0)
    txt(D, -2.83 + DPX, -6.43, "O1 ↑ (to landing)", size=5.0, bg=True)
    vt(S, 168, 272, "1", "DETAIL 1 — plan: pocket mouth / run–P junction", "1:5")
    # ---------------- Detail 2 — section 1:5: pocket head at y -7.0
    E = S.view((-2.96 + DPX, -2.72 + DPX, 2.22, 2.97), 5, (172, 22))
    cut(E, -2.96 + DPX, H, -2.72 + DPX, 2.97, "slab", lw=0.8)
    cut(E, PX0, 2.22, PX0 + SKIN, H, "new", lw=0.7); cut(E, PX1 - SKIN, 2.22, PX1, H, "new", lw=0.7)
    # steel header channel 2400-2450, open slot at the bottom; track inside; leaf hung 10 below the soffit
    cx = (PX0 + PX1) / 2
    R(E, PX0 + SKIN, 2.444, PX1 - SKIN, 2.45, lw=0.6, fc="#bbbbbb")
    R(E, PX0 + SKIN, 2.40, cx - 0.008, 2.405, lw=0.6, fc="#bbbbbb"); R(E, cx + 0.008, 2.40, PX1 - SKIN, 2.405, lw=0.6, fc="#bbbbbb")
    R(E, PX0 + SKIN, 2.40, PX0 + SKIN + 0.004, 2.45, lw=0.6, fc="#bbbbbb"); R(E, PX1 - SKIN - 0.004, 2.40, PX1 - SKIN, 2.45, lw=0.6, fc="#bbbbbb")
    R(E, cx - 0.014, 2.418, cx + 0.014, 2.444, lw=0.5, fc="#888888")                 # track + carriage
    R(E, cx - 0.003, 2.39, cx + 0.003, 2.418, lw=0.5, fc="#555555")                  # hanger bolt through the slot
    R(E, cx - 0.0175, 2.22, cx + 0.0175, POCK_TOP, lw=0.6, fc="#d9c3a5")
    R(E, PX0 + SKIN, 2.45, PX1 - SKIN, H, lw=0.3, fc="none", hatch="////")
    R(E, PX0 + SKIN, H - 0.02, PX1 - SKIN, H, lw=0.5, fc="#bbbbbb")
    cut(E, EBK - 0.018, 2.22, EBK, HEAD, "cutj")
    cut(E, -2.96 + DPX, 2.40, EBK, 2.422, "cutj"); cut(E, EBK - 0.018, 2.422, EBK, H, "cutj")
    L(E, [PX1 + 0.002, PX1 + 0.002], [2.22, H], lw=0.4, c="#999")
    dim_chain(E, [POCK_TOP, 2.40, 2.45, H], -2.93 + DPX, "v", size=5.0, over={0: (0, 0), 1: (0, 2.2)})
    leader(E, (cx, 2.43), (-2.70 + DPX, 2.555), "track + carriages INSIDE steel header 2400–2450;\nhead datum 2400 (= D1, O1, W2) at the header soffit", size=5.0)
    leader(E, (cx + 0.002, 2.405), (-2.70 + DPX, 2.48), "hanger through the header slot; 10 shadow gap", size=5.0)
    leader(E, (cx + 0.005, 2.30), (-2.70 + DPX, 2.42), "leaf top 2390 AFF = leaf 2380 + 10 floor gap\n(35 teak leaf; floor guide at the mouth)", size=5.0)
    leader(E, (PX1 - 0.009, 2.70), (-2.70 + DPX, 2.78), "P full height, head track fixed\nto slab soffit 2900 (no deflection gap\nunder 2.40 needed: confirm)", size=5.0)
    leader(E, (EBK - 0.009, 2.27), (-2.70 + DPX, 2.24), "EA back 18, 6 off P", size=5.0)
    leader(E, (-2.94 + DPX, 2.411), (-2.70 + DPX, 2.635), "band bottom board 2400–2422 (A)", size=5.0)
    vt(S, 168, 184 - 6, "2", "DETAIL 2 — section: pocket head at P", "1:5")
    # notes
    notes(S, 300, 160, "NOTES", [
        "1. P (A2c, x −3.039…−2.939): steel pocket frame,",
        "   35 leaf, 12.5 board + 6 ply skins (18.5) →",
        "   63 cavity, 14 clear each side; solid stud",
        "   wall south of the end stud (y −7.5425).",
        "2. Leaf 950 x 2380 x 35, master old teak;",
        "   floor gap 10 → top 2390, 10 under header.",
        "   reeded glass over a fielded teak panel;",
        "   brass pull trays 150 x 40 x 12 both faces.",
        "3. EA (294) stands 6 off P on its own 18 back,",
        "   fixed to floor, band and P's solid zone",
        "   only. Back screw-removable for the track.",
        "4. Head build-up is the FRAME MAKER'S DATA",
        "   (indicative here); 2400 is the head",
        "   datum shared with D1, O1 and W2.",
        "5. Floor guide at the mouth and the soft-",
        "   close are per frame maker (not drawn).",
        "6. (A) = assumed: architrave size, band",
        "   carcass build-up, track profile.",
    ], size=5.3, lh=2.65)
    title_block(S, 6, "Section A–A + pocket details", "1:25 / 1:5 @ A3")
    scale_bar(S, 16, 100, 25, 1, 0.25, label="SCALE 1:25 (section)")
    scale_bar(S, 300, 66, 5, 0.2, 0.05, label="SCALE 1:5 (details)")
    save(S, 6, "sections_details", pdf)


if __name__ == "__main__":
    with PdfPages(os.path.join(HERE, "master_suite_A2c.pdf")) as pdf:
        for f in (sheet1, sheet2, sheet3, sheet4, sheet5, sheet6):
            f(pdf)
        d = pdf.infodict()
        d["Title"] = "Apartment 13C — master suite option A2c — feasibility drawings"
        d["Subject"] = "Not for construction until site checks"
    print("ok")
