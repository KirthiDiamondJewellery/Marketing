#!/usr/bin/env python3
"""Apartment 13C - master suite, option A2d: feasibility drawing set.

A2d = wardrobe-only walk-in; dressing table INSET into the new partition P as a niche open to the
BEDROOM (top flush with P's bedroom face, stool tucks fully under and pulls out into the room).
Geometry: plans/master-suite-v8/a2d/DESIGN_A2D.md (derived from docs/DESIGN_A2B.md rev 3).
A3 landscape (420 x 297 mm), true scale. World units: scene metres (x east, y north, z up).
Walls from plans/corrected/plan_corrected.json. Copied and adapted from ../a2b/draw_a2b.py
(that file and ../a3/ are not edited).

Run:  python3 draw_a2d.py      -> master_suite_A2d.pdf + a2d_sheetN_*.png (150 dpi) in this folder.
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
REV = "A2d / issue P1"
PROJECT = "Apartment 13C — Master suite: bedroom + walk-in, option A2d"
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

# ------------------------------------------------------------------ A2d geometry (DESIGN_A2D.md; fixed items as DESIGN_A2B rev 3)
H = 2.90; HEAD = 2.40
XW = -4.819                     # walk-in west wall face
YN, YS = -5.4625, -9.1125       # master north / south wall faces
XE, XC = 1.031, 0.981           # east wall face / column MZ-12 face
NIB = (0.64, 1.031, YS, -9.0125)
BLK = (-5.019, -3.469, -5.6125, -5.3625)   # MZ-09
SKIM = -5.6175
PX0, PX1 = -3.099, -2.999       # partition P (A2d: 230 W of A2b)
PX0_B, PX1_B = -2.869, -2.769   # A2b position (dashed on the key plan)
SKIN = 0.0185
POCK_MOUTH, POCK_END, POCK_STUD = -6.5425, -7.4925, -7.5425
O1 = (-6.5425, -5.6125); LIN = 0.015
W2 = (-4.219, -3.619); W2C = -3.919
D1 = (-6.4125, -5.6125); D1_PIV = (-4.804, -5.635); D1_R = 0.751
DD = (0.101, 0.977); DD_HINGE = (0.977, YN); DD_R = 0.8765; DD_TIP = (0.880, -6.298)
FD1 = (-8.9625, -6.9625); FD1_OPEN = (-7.848, -6.963)
JB, JF = -4.799, -4.249         # west run back / front (550)
EBK, EF = -3.105, -3.449        # east run back / front (344 carcass, 6 off P)
JY0, EY0, YE = -6.510, -6.5425, -9.0925
W_PANELS = [(-6.510, -6.532), (-7.300, -7.322), (-8.0905, -8.1125), (-9.0705, -9.0925)]
E_PANELS = [(-6.5425, -6.5645), (-7.0815, -7.1035), (-7.6205, -7.6425), (-8.5785, -8.6005), (-9.0705, -9.0925)]
XAX = -3.849                    # passage / batten axis
SPOTS = [("S1", -6.10, "↓"), ("S2", -6.80, "W"), ("S3", -7.10, "E"), ("S4", -7.40, "E"), ("S5", -7.80, "W"),
         ("S6", -8.35, "W"), ("S7", -8.85, "E")]
# dressing niche in P (open to the bedroom)
NICHE_BOX = (-3.449, -2.999, -8.5785, -7.6425, 0.0, 2.06)   # outer incl. linings
NICHE_CLR = (-3.423, -2.999, -8.5605, -7.6605, 0.0, 2.00)   # mirror face -> P bedroom face
NICHE_TRIM = [(-7.5925, -7.6425), (-8.5785, -8.6285)]       # steel-stud trimmers in P
NBACK = (-3.449, -3.431)                                     # 18 ply box back (= EN panel, teak to the walk-in)
TOP = (-3.423, -2.999, -8.5605, -7.6605, 0.73, 0.76)
DRAWERS_N = [(-8.5605, -8.1205), (-8.1005, -7.6605)]        # z 0.65-0.73, boxes 380 deep
MIRROR_N = (-3.423, -8.5405, -7.6805, 0.80, 1.90)           # glass 860 x 1100
ARCHI = [(-7.5955, -7.6605), (-8.5605, -8.6255)]            # bedroom-face architrave 65, head z 2.000-2.065
STOOL_TUCK = (-3.339, -3.019, -8.3305, -7.8905)              # 320 (x) x 440 (y), seat 0.450
STOOL_USE = (-3.089, -2.769, -8.3305, -7.8905)
STOOL_USE_ENV = -2.549                                       # seated envelope 450 behind the table front
NY_C = -8.1105                                               # niche centre line
# recommended seat (client asked for a CHAIR): low-back teak chair, 480 (y) x 400 (x), seat 0.450, back top 0.620 (< apron 0.650)
CHAIR_TUCK = (-3.419, -3.019, -8.3505, -7.8705)              # tucked 20 inside the front, 12 to the box back
CHAIR_BACK_TOP = 0.62
SO3_Y = -8.97                                                # SO3 on P bedroom face: solid zone, clear of the S1 S pack (-8.883)
SHUT_N = (-7.596, -7.338); SHUT_S = (-8.626, -8.883)        # S1 bi-fold packs folded open on P's face
BX = -1.04
BED = (-2.130, 0.044, -9.046, -6.840)      # widest: duvet / foot posts 2174 (model log)
BEDF = (-2.084, 0.005)                     # frame 2089 (model log "bed frame x")
# nightstands 400 wide (model x -2.48..-2.08 / 0.0..0.40 overlap the frame by 4-5): drawn set 10 off the frame
NS_W = (-2.494, -2.094); NS_E = (0.015, 0.415); NS_Y = (-9.046, -8.646)  # NS depth 400 assumed
POCK_TOP = 2.39                            # pocket leaf 2380 + 10 floor gap; 10 shadow under the 2400 header
BENCH = (-1.744, -0.335, -6.806, -6.392)
RUG = (BX - 1.31, BX + 1.31, -7.50 - 1.175, -7.50 + 1.175)
FAN = (BX, -7.55, 0.66)
BEAMS = [BX - 1.0, BX + 1.0]; BEAM_W = 0.15; BEAM_SOFF = 2.71
SCONCE_X = [-2.32, 0.24]
HB = (BX - 1.42, BX + 1.42, 1.36)
ARCH = (BX, 1.641, 1.78, 2.60)
# bedroom column mirror: 480 x 1800 frame, 28 deep, HUNG FLAT on MZ-12 (FEASIBILITY_A2B remedy), centre y -6.685
MIRROR = [(XC, -6.445), (XC, -6.925), (XC - 0.028, -6.925), (XC - 0.028, -6.445)]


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
    P.text(x0 + 2.5, y0 + 35.3, "Rustic modern Indian · teak, antique brass #c0a066, 2700 K · drawn from a2d/DESIGN_A2D.md (on DESIGN_A2B rev 3)",
           fontsize=5.0, va="center", color="#333", zorder=22)
    P.text(x0 + 2.5, y0 + 26, f"A2d-0{no}  {title}", fontsize=8.4, fontweight="bold", va="center", zorder=22)
    for i, (k, v) in enumerate((("SCALE", scale_txt), ("DATE", DATE), ("SHEET", f"A2d-0{no} of 0{NSHEETS}"), ("REVISION", "A2d / P1"))):
        P.text(x0 + 2 + 37 * i, y0 + 17.6, k, fontsize=5.0, color="#444", va="center", zorder=22)
        P.text(x0 + 2 + 37 * i, y0 + 12.6, v, fontsize=7.2, fontweight="bold", va="center", zorder=22)
    P.add_patch(Rectangle((x0, y0), w, 9, fc="#f2e3c9", lw=0.5, ec=K, zorder=21))
    P.text(x0 + w / 2, y0 + 4.5, "NOT FOR CONSTRUCTION UNTIL SITE CHECKS (FEASIBILITY_A2D.md §9). Units mm, to finished faces.",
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
    S.fig.savefig(os.path.join(HERE, f"a2d_sheet{n}_{slug}.png"), dpi=150)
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
    # solid zone with the niche opening (y -8.5785..-7.6425, the only recess, in the NEW P)
    cut(V, PX0, YS, PX1, NICHE_BOX[2], "new"); cut(V, PX0, NICHE_BOX[3], PX1, POCK_STUD, "new")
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
    # west run carcass + bays (full length to the S wall)
    R(V, JB, YE, JF, JY0, lw=LW_JOIN, fc=JOINC)
    for a, b in W_PANELS:
        R(V, JB, b, JF, a, lw=0.4, fc="#e8d8c0")
    # east run (split around the niche box EN)
    R(V, EF, YE, EBK, EY0, lw=LW_JOIN, fc=JOINC)
    for a, b in E_PANELS:
        R(V, EF, b, EBK, a, lw=0.4, fc="#e8d8c0")
    for y0, y1 in ((EY0, NICHE_BOX[3]), (NICHE_BOX[2], YE)):
        L(V, [EBK - 0.018, EBK - 0.018], [y1, y0], lw=0.3, ls=(0, (2, 1)))   # removable back
    if detail:
        xr = (JB + JF) / 2
        L(V, [xr, xr], [-6.55, -7.28], lw=0.6, ls="-.")                                       # WA long
        L(V, [xr, xr], [-7.34, -8.07], lw=0.6, ls="-."); L(V, [xr + 0.03, xr + 0.03], [-7.34, -8.07], lw=0.4, ls="-.")  # WB double
        L(V, [xr, xr], [-8.13, -9.05], lw=0.6, ls="-.")                                       # WC long
        for y0, y1 in ((-6.532, -7.300), (-7.322, -8.0905), (-8.1125, -9.0705)):
            n = int(round(abs(y1 - y0) / 0.096))
            for k in range(1, n):
                yy = y0 + (y1 - y0) * k / n
                L(V, [JB + 0.07, JF - 0.07], [yy + 0.012, yy - 0.012], lw=0.25, c="#777")
        R(V, EF + 0.01, -7.0815, EBK - 0.02, -6.5645, lw=0.0, fc="none", hatch="////", ec="#999")   # EA drawers
        R(V, EF + 0.01, -7.6205, EBK - 0.02, -7.1035, lw=0.0, fc="none", hatch="xx", ec="#999")     # EB shoes
        R(V, EF + 0.01, -9.0705, EBK - 0.02, -8.6005, lw=0.0, fc="none", hatch="////", ec="#999")   # EC drawers
        L(V, [EF + 0.04, EBK - 0.04], [-7.36, -7.36], lw=0.6, ls="-.")                         # EB end-on rail
    if tags:
        for s_, x, y in (("WA", (JB + JF) / 2, -6.916), ("WB", (JB + JF) / 2, -7.706), ("WC", (JB + JF) / 2, -8.59),
                         ("EA", (EF + EBK) / 2, -6.82), ("EB", (EF + EBK) / 2, -7.36), ("EC", (EF + EBK) / 2, -8.84)):
            V.D.text(x, y, s_, fontsize=tagsize, ha="center", va="center", zorder=12, fontweight="bold",
                     bbox=dict(fc="white", ec=K, lw=0.4, boxstyle="round,pad=0.2"))


def niche_plan(V, detail=True, stool_use=True, tag=True, tagsize=6):
    """dressing niche in P (plan cut at 1.00: above the top, so the top / drawers / stool are seen below)."""
    bx0, bx1, by0, by1 = NICHE_BOX[:4]
    # box back (EN panel) + side linings (18 teak) running from the box back to P's bedroom face
    cut(V, NBACK[0], by0, NBACK[1], by1, "cutj")
    cut(V, NBACK[1], by0, PX1, NICHE_CLR[2], "cutj"); cut(V, NBACK[1], NICHE_CLR[3], PX1, by1, "cutj")
    # mirror on the back (bonded)
    R(V, NBACK[1], MIRROR_N[1], MIRROR_N[0], MIRROR_N[2], lw=0.4, fc="#dfe7ea", z=6)
    # table top seen below the cut (front flush with P bedroom face)
    R(V, TOP[0], TOP[2], TOP[1], TOP[3], lw=0.55, fc="#efe2cf", z=4.2)
    if detail:
        L(V, [TOP[0] + 0.04, TOP[0] + 0.04], [TOP[2], TOP[3]], lw=0.3, c="#777", z=4.4)   # 40 ledge
        L(V, [PX1 - 0.01, PX1 - 0.01], [TOP[2] + 0.02, TOP[3] - 0.02], lw=0.6, c="#c0a066", z=4.4)  # brass inlay line
    # stool tucked (hidden under the top: dashed)
    R(V, STOOL_TUCK[0], STOOL_TUCK[2], STOOL_TUCK[1], STOOL_TUCK[3], lw=0.4, ls=(0, (2, 1)), fc="none", z=4.6)
    if stool_use:
        R(V, STOOL_USE[0], STOOL_USE[2], STOOL_USE[1], STOOL_USE[3], lw=LW_FURN, fc="none", ec="#7a5a20", ls=(0, (4, 1.5)), z=4.7)
    # bedroom-face architrave 65 (old teak + brass fillet)
    for a, b in ARCHI:
        R(V, PX1, b, PX1 + 0.020, a, lw=0.45, fc="#d9c3a5", z=6)
    # P trimmers (steel studs) shown as thin lines in the cut wall
    for a, b in NICHE_TRIM:
        L(V, [PX0, PX1], [a, a], lw=0.3, c="#bbbbbb", z=3.5); L(V, [PX0, PX1], [b, b], lw=0.3, c="#bbbbbb", z=3.5)
    if tag:
        V.D.text((bx0 + EBK) / 2 - 0.005, NY_C + 0.20, "EN", fontsize=tagsize, ha="center", va="center", zorder=12, fontweight="bold",
                 bbox=dict(fc="white", ec=K, lw=0.4, boxstyle="round,pad=0.2"))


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

def stat(s):
    if s.startswith("OK") and "<" not in s and "brief" not in s:
        return "#2f7d45"
    if s.startswith("OK"):
        return "#9a6a00"
    return "#b02a1a"


def pocket_zone_plan(V, label=None, size=5.0):
    """pocket zone of P: hatched, no fixings"""
    R(V, PX0 - 0.002, POCK_STUD, PX1 + 0.002, POCK_MOUTH, lw=0.0, fc="none", hatch="////", ec="#b07a1a", z=6.4)


def pullout_zone(V):
    """stool pull-out zone (P face -> bed posts) x niche width, + seated envelope line"""
    R(V, PX1 + 0.02, NICHE_CLR[2], BED[0], NICHE_CLR[3], lw=0.4, fc="#dbeee0", ec="#2f7d45", z=3.6, alpha=0.9)
    L(V, [STOOL_USE_ENV, STOOL_USE_ENV], [NICHE_CLR[2], NICHE_CLR[3]], lw=0.6, ls=(0, (3, 1.5)), c="#7a5a20", z=4.8)


# =================================================================== SHEET 1 — key plan 1:50
def sheet1(pdf):
    S = Sheet()
    V = S.view((-8.40, 3.10, -10.75, -4.65), 50, (16, 156))
    pullout_zone(V)
    plan_walls(V); plan_doors(V); runs_plan(V, detail=True, tags=True, tagsize=4.6); niche_plan(V, detail=False, stool_use=False, tag=False)
    bedroom_furn(V); bath_fixtures(V); pocket_zone_plan(V)
    # A2b position of P (dashed)
    R(V, PX0_B, YS, PX1_B, YN, lw=0.4, ls=(0, (3, 2)), fc="none", ec="#777", z=3.4)
    # batten overhead
    L(V, [XAX, XAX], [SKIM, YS], lw=0.35, ls=(0, (6, 2)))
    # balcony
    L(V, [1.231, 2.33], [-8.96, -8.96], lw=0.35, ls=(0, (4, 2)))
    R(V, 1.55, -8.35, 2.05, -7.85, lw=0.35)
    txt(V, 1.80, -8.10, "teak\nchair", size=4.8)
    room(V, -1.55, -4.95, "FAMILY LOUNGE", None, size=6.5)
    room(V, -6.4, -4.95, "BEDROOM 2", None, size=6.5)
    room(V, -0.90, -7.75, "MASTER BEDROOM", "4030 x 3650 = 14.71 m²\n(A2b 13.87 · A3 14.60)", size=7.5)
    room(V, XAX, -6.15, "WALK-IN", None, size=6)
    txt(V, XAX, -8.10, "1720 x\n3500\n6.02 m²\npass.\n800", size=4.4, bg=True)
    room(V, -6.45, -6.25, "ENSUITE", "2850 x 2350 = 6.70 m²\n(unchanged)", size=7)
    room(V, 1.78, -7.30, "BALCONY", "1100 x 2000\n= 2.20 m²", size=6)
    txt(V, -7.60, -6.08, "vanity", size=4.8, rot=90); txt(V, -6.55, -5.80, "WC", size=4.8)
    txt(V, -6.40, -7.30, "shower", size=4.8, style="italic")
    route(V, [(0.54, -5.55), (0.40, -6.05), (-2.20, -6.12), (XAX, -6.12), (-4.60, -6.12), (-5.30, -6.12)])
    route(V, [(0.54, -5.55), (0.62, -6.40), (0.56, -7.20), (0.75, -7.40), (1.35, -7.40)])
    # clearance dimensions (bed sides) above the pull-out zone
    dim_chain(V, [PX1, BED[0]], -7.30, "h", size=5.2, fmt=lambda a, b: "869 posts")
    dim_chain(V, [BED[1], XE], -8.05, "h", size=5.6, fmt=lambda a, b: "987 posts")
    dim_chain(V, [PX1, BEDF[0]], -7.05, "h", size=5.0, fmt=lambda a, b: "915 frame")
    dim_chain(V, [BEDF[1], XE], -8.32, "h", size=5.2, fmt=lambda a, b: "1026 frame")
    dim_chain(V, [PX1, PX1_B], -8.85, "h", size=4.8, over={0: (0, 0)}, fmt=lambda a, b: "230")
    txt(V, -1.70, -6.95, "rug 2620 x 2350\n(dotted)", size=4.6, color=GREY, style="italic", bg=True)
    leader(V, (-4.64, -9.55), (-6.30, -10.25), "duct / shaft (outside, unchanged)", size=5.0, ha="center")
    leader(V, (-0.20, -9.78), (-0.20, -10.29), "ledge / chajja outside S wall (MZ-03)", size=4.8, ha="center")
    dim_chain(V, [BENCH[3], YN], -0.70, "v", size=5.6, over={0: (0, -0.2)})
    dim_chain(V, [JF, EF], -6.80, "h", size=5.0, over={0: (0, 0.2)})
    leader(V, (0.95, -6.80), (1.45, -6.45), "column mirror HUNG FLAT:\nbed foot post → mirror 901", size=5.2)
    leader(V, (1.06, -7.40), (1.30, -9.55), "FD1 2000 slider; north\nhalf clear 885 (way out)", size=5.2)
    leader(V, (-3.05, -6.08), (-2.55, -5.18), "O1 899 clear (900 nom.), pocket leaf", size=5.2)
    leader(V, (-4.45, -5.69), (-5.85, -5.10), "D1 opens OUT, parks 84°", size=5.2, ha="center")
    leader(V, (0.92, -6.25), (1.60, -5.40), "door D parks 84° on\nbrass stop (lever 25 clear)", size=5.2)
    leader(V, (W2C, -9.20), (-4.95, -10.08), "W2 600 (0 % blocked)", size=5.0)
    leader(V, (0.84, -9.06), (0.45, -10.08), "SE nib 100", size=5.2, ha="center")
    leader(V, (-4.2, -5.50), (-4.30, -4.85), "MZ-09 RCC block (150 proud)", size=5.2, ha="center")
    leader(V, (1.006, -6.0), (1.55, -5.85), "MZ-12 (50 proud)", size=5.0)
    leader(V, ((PX0 + PX1) / 2, -6.80), (-2.62, -6.62), "P pocket zone: no fixings (hatched)", size=4.6)
    leader(V, (-3.20, -8.30), (-2.62, -10.03), "dressing NICHE in P 900 x 424, flush with P;\nchair / stool tucks under; green = pull-out 869 x 900;\ndashed = seated user 450 behind the front", size=4.6)
    leader(V, ((PX0_B + PX1_B) / 2, -5.95), (-2.05, -5.62), "P in A2b (dashed)", size=4.8)
    # overall chains
    dim_chain(V, [-7.869, -5.019, XW, PX0, PX1, XE], -10.50, "h", ref=-9.85, size=5.6, over={1: (0, 2.2), 3: (0, 2.2)})
    dim_chain(V, [YS, FD1[0], FD1[1], YN], 2.95, "v", ref=2.43, size=5.6, over={0: (0, 1.8)})
    dim_chain(V, [-7.8125, YN], -8.20, "v", ref=-8.069, size=5.6)
    # paper
    north_arrow(S, 396, 270)
    scale_bar(S, 252, 268, 50, 4, 1)
    yy = legend(S, 252, 258, [("rcc", "RCC (MZ-09, MZ-12, nib, columns)"), ("mas", "Existing masonry / partition (cut)"),
                              ("new", "New partition P + notch fill"), ("join", "Built-in joinery (teak, toned)"),
                              ("furn", "Loose furniture (white, thin)"), ("duvet", "Duvet / post overhang, rug; P in A2b (dashed)"),
                              ("over", "Overhead: top band 2.40–2.90, batten"), ("clear", "Stool pull-out zone (bedroom)"),
                              ("door", "Door + swing"), ("route", "Route: bedroom → walk-in → ensuite / FD1")], rowh=4.2)
    notes(S, 252, yy - 1, "NOTES", [
        "1. Geometry: a2d/DESIGN_A2D.md (on DESIGN_A2B rev 3, scene metres,",
        "   plan_corrected.json / WD-04). Dimensions mm to finished faces.",
        "2. P (100) moves 230 W to x −3.099 / −2.999: set out from the MEASURED",
        "   bath-wall face + 1720. No wall removed, no plumbing change.",
        "3. NO NEW RECESSES — stated exception for A2d only: the dressing niche",
        "   is a framed opening in the NEW P (client's explicit request, 5 Dec).",
        "   Nothing is cut into existing masonry / RCC; nothing in the pocket zone.",
        "4. Bed axis x −1.04 unchanged; whole bedroom set as A2b. Column mirror",
        "   hung flat (FEASIBILITY_A2B remedy).",
        "5. Bedroom area excludes MZ-12 / nib and the 0.38 m² under the niche top.",
        "6. Bed: frame 2089 solid, duvet / foot posts 2174 dashed (model log).",
    ], size=5.4, lh=2.85)
    rows = [["Passage, walk-in (z 0.11/1.00/1.80)", "≥ 750 brief (pref. 800)", "800", "OK brief; < A2b 900"],
            ["Passage behind the niche box", "≥ 750", "800 (no pinch)", "OK"],
            ["O1 clear (leaf stowed)", "≥ 800 (pref. 900)", "899", "OK"],
            ["Landing depth W / E (width 1720)", "≥ 850", "893 / 925", "OK"],
            ["Bed W side → P (posts / frame)", "≥ 600 (700 comf.)", "869 / 915", "OK"],
            ["Stool pull-out zone (P face → posts)", "≥ 750", "869", "OK"],
            ["Seated user (450) → bed posts", "≥ 600 to pass", "419", "W nightstand blocked in use"],
            ["Bed E side → E wall (posts / frame)", "≥ 900 (route)", "987 / 1026", "OK"],
            ["Bed foot post → mirror (hung flat)", "≥ 800 pinch", "901", "OK"],
            ["Bench → N wall (D → O1)", "≥ 900", "929", "OK"],
            ["FD1 north half (way out)", "≥ 800", "885", "OK"],
            ["D1 arc → west run start", "> 0", "124", "OK"],
            ["Anything in P's pocket zone", "none", "none (niche 118 S)", "OK"],
            ["Bedroom floor taken by the table", "0", "0 m² (stool tucked)", "OK"]]
    yy = table(S, 16, 150, ["Clearance (A2d, hand-calc.)", "Rule", "A2d", "Status"], rows, [50, 32, 27, 34], size=5.2, rowh=3.5,
               colors={3: stat})
    rows2 = [["Master bedroom", "4030 x 3650", "14.71"], ["Walk-in (wardrobe only)", "1720 x 3500", "6.02"],
             ["  niche in P (not counted)", "900 x 424", "(0.38)"], ["Ensuite (unchanged)", "2850 x 2350", "6.70"],
             ["Balcony", "1100 x 2000", "2.20"], ["Suite total (excl. balcony)", "", "27.43"]]
    y2 = table(S, 164, 150, ["Room", "Clear (mm)", "m²"], rows2, [40, 24, 16], size=5.2, rowh=3.5)
    rows3 = [["Bedroom m²", "13.87", "14.71", "14.60"], ["Walk-in passage", "950", "800", "750"],
             ["Bed W side (posts)", "639", "869", "632"], ["Hanging rail", "2.63 m", "3.54 m", "4.49 m"],
             ["Full drawers", "4 (+2 trays)", "7 (+2 small)", "6"], ["Shoes (pairs)", "18–23", "26–28", "12–18"],
             ["W2 glass blocked", "32 %", "0 %", "0 %"], ["Dressing", "at W2", "niche in P", "bedroom, FD1"]]
    table(S, 164, y2 - 4, ["Compare", "A2b", "A2d", "A3"], rows3, [26, 18, 18, 18], size=5.2, rowh=3.5)
    notes(S, 16, yy - 4, "WHAT THIS PLAN SHOWS (plain English)", [
        "• The walk-in is now wardrobe only: a full-length 550 hanging run on the ensuite side, an 800 walkway, and a 350 drawer / shoe unit on P.",
        "• The dressing table is a 900-wide teak niche built into the new wall P, open to the BEDROOM, beside the bed. Its top is flush with the wall,",
        "  so with the stool pushed in it takes no bedroom floor. Pull the stool out into the 869 strip beside the bed to use it (green).",
        "• P moves 230 mm west: the bedroom grows to 4.03 x 3.65 = 14.71 m² (A2b 13.87, A3 14.60). The bed and the bedroom furniture do not move.",
        "• Route bedroom → O1 (899, pocket door) → landing → ensuite D1 is unchanged. The pocket zone of P stays clear (hatched).",
    ], size=5.4, lh=2.8)
    title_block(S, 1, "Key plan — master suite", "1:50 @ A3")
    save(S, 1, "keyplan", pdf)


# =================================================================== SHEET 2 — walk-in enlarged plan 1:25
def sheet2(pdf):
    S = Sheet()
    V = S.view((-6.15, -1.80, -9.95, -5.15), 25, (14, 62))
    pullout_zone(V)
    plan_walls(V, ctx=False); plan_doors(V, dd=False)
    cut(V, -6.15, -7.9625, -5.019, -7.8125, "mas"); cut(V, -6.15, YN, -5.019, -5.3625, "mas")
    txt(V, -5.60, -6.60, "ENSUITE", size=6.5, weight="bold", bg=True)
    runs_plan(V, detail=True, tags=True, tagsize=6.5); niche_plan(V, detail=True, stool_use=True, tagsize=6.5); bands_over(V)
    pocket_zone_plan(V)
    R(V, NS_W[0], NS_Y[0], NS_W[1], NS_Y[1], lw=0.45)
    R(V, PX1, -6.5925, PX1 + 0.020, -6.5275, lw=0.4, fc="#d9c3a5", z=6); R(V, PX1, -5.6275, PX1 + 0.020, -5.5625, lw=0.4, fc="#d9c3a5", z=6)
    L(V, [BED[0], BED[0]], [NS_Y[1] + 0.02, -6.84], lw=0.5, ls=(0, (2.5, 1.5))); L(V, [BED[0], -1.80], [-6.84, -6.84], lw=0.5)
    L(V, [BEDF[0], BEDF[0]], [BED[2], -6.84], lw=0.6)
    R(V, HB[0], -9.1035, -1.80, -9.0675, lw=0.4, fc="#e8d8c0")
    # batten + spots (overhead, dashed)
    R(V, XAX - 0.045, YS, XAX + 0.045, SKIM, lw=0.35, ls=(0, (4, 2)), fc="none", z=7)
    for tag, y, a in SPOTS:
        aim = None if a == "↓" else ((-0.10, 0) if a == "W" else (0.10, 0))
        spot_sym(V, XAX, y, r=0.03, aim=aim, label=None)
        txt(V, XAX + (0.10 if a != "E" else -0.10), y + 0.055, tag, size=5.2, color=GREY, bg=True)
    # labels
    room(V, XAX, -5.98, "LANDING", None, size=6.5)
    txt(V, XAX + 0.05, -7.60, "PASSAGE\n800", size=6.5, weight="bold", bg=True)
    txt(V, XAX + 0.05, -9.00, "800 at W2", size=5.2, bg=True)
    txt(V, -2.42, -7.20, "BEDROOM", size=6.5, weight="bold", bg=True)
    txt(V, -2.58, -8.95, "NS W", size=5.0, bg=True)
    leader(V, (-4.45, -5.72), (-6.10, -5.95), "D1 (ensuite) 800, opens OUT,\nhinge N jamb r 751, parks 84°\non brass stop x −4.12; closer", size=5.2)
    leader(V, (-4.799, -6.40), (-6.10, -6.95), "D1 arc → run start 124", size=5.2)
    leader(V, ((PX0 + PX1) / 2, -7.05), (-2.62, -6.75), "pocket zone: 35 leaf in 63\ncavity — NO fixings (hatched)", size=5.0)
    leader(V, (-3.02, -6.10), (-2.62, -6.20), "O1 899 clear\n(15 teak liners)", size=5.2)
    leader(V, (-3.30, -5.55), (-3.30, -5.25), "notch fill 370 + 5 lime skim", size=5.2)
    leader(V, (-4.40, -5.50), (-5.60, -5.28), "MZ-09 RCC block", size=5.2, ha="center")
    leader(V, (JB + 0.02, -7.4), (-6.10, -7.55), "west run 550 on 20\nbattens off wall,\nfull length to S wall", size=5.2)
    leader(V, (MIRROR_N[0] + 0.004, -8.50), (-2.95, -9.40), "mirror 860 x 1100 on box back;\ntop 900 x 424 flush with P face", size=5.0)
    leader(V, (STOOL_USE[1] - 0.05, STOOL_USE[3] - 0.02), (-2.75, -7.46), "stool pulled out (in use)", size=5.0, color="#7a5a20")
    leader(V, (STOOL_USE_ENV, -7.75), (-2.75, -7.58), "seated envelope 450", size=5.0, color="#7a5a20")
    leader(V, (-3.18, -8.32), (-2.95, -9.68), "stool tucked (dashed), 20 inside the front", size=5.0)
    leader(V, (W2C - 0.25, -9.20), (-5.30, -9.88), "W2 600, sill 300, head 2400; 0 % blocked;\nTDBU linen blind in reveal", size=5.0)
    leader(V, (-4.50, -9.07), (-6.10, -9.45), "band filler 70\n(both sides)", size=5.2)
    # dimensions
    dim_chain(V, [XW, JB, JF, EF, EBK, PX0, PX1], -6.70, "h", size=5.6, over={0: (-2.2, 2.2), 3: (0, 0), 4: (2.0, 2.2)})
    dim_chain(V, [JF, EF, PX1, BED[0]], -8.47, "h", size=5.6)
    dim_chain(V, [XW, W2[0], W2[1], PX0], -9.75, "h", ref=-9.2225, size=5.6)
    dim_chain(V, [XW, PX0], -5.32, "h", size=5.6, over={0: (6, 0)})
    sk = "skip"
    dim_chain(V, [YE, -9.0705, -8.1125, -8.0905, -7.322, -7.300, -6.532, JY0], -4.10, "v", size=5.4,
              over={0: sk, 2: sk, 3: ("txt", "768"), 4: sk, 6: sk})
    dim_chain(V, [YS, YE, JY0, SKIM], -5.30, "v", ref=-5.119, size=5.6, over={0: (0, 0)})
    dim_chain(V, [YE, -9.0705, -8.6005, -8.5785, -7.6425, -7.6205, -7.1035, -7.0815, -6.5645, EY0], -3.56, "v", size=5.4,
              over={0: sk, 2: sk, 4: sk, 6: sk, 8: sk})
    dim_chain(V, [EY0, SKIM], -3.30, "v", size=5.4)
    dim_chain(V, [YS, NICHE_BOX[2], NICHE_BOX[3], POCK_STUD, POCK_MOUTH, O1[1], YN], -1.92, "v", size=5.4)
    dim_chain(V, [NICHE_CLR[2], NICHE_CLR[3]], -2.22, "v", size=5.4, fmt=lambda a, b: "900 clear")
    # paper
    north_arrow(S, 392, 262)
    scale_bar(S, 200, 70, 25, 1, 0.25)
    view_title(S, 18, 272, "2", "WALK-IN + DRESSING NICHE — ENLARGED PLAN", "1:25 @ A3   (plan cut at 1.00 m; dashed = overhead / hidden)")
    rows = [["WA", "550", "768", "Long hang, brass oval rail 1980 (drop 1858); 2.10 shelf; mojari ≈ 8 pairs"],
            ["WB", "550", "768", "Double hang 1980 / 1030; 2.10 shelf"],
            ["WC", "550", "958", "Long hang 1980 + centre drop bracket; 2.10 shelf; mojari ≈ 10"],
            ["EA", "344+6", "517", "4 drawers 100–900; worktop 930–960; shelves 1320/1710/2100;\nback screw-removable (in front of the pocket)"],
            ["EB", "344+6", "517", "Shoes 5 levels 122…800 (8–10 pairs); shelf 1000;\nend-on rail 1980 (280); shelf 2100; back removable"],
            ["EN", "344+6", "936", "Niche box, walk-in face: closed teak panel 0–2060 (flush kick);\nopen 2.10 shelf on the box top (lip LED)"],
            ["EC", "344+6", "470", "3 drawers 100–700; shelves 1000 / 1400 / 1750 / 2100"],
            ["Band", "550 / 344", "full", "Closed cupboards 2404–2815, bypass sliding teak leaves,\n40 fascia + 45 crown; u/s 2420 over the landing"],
            ["Niche", "424 top", "900", "Bedroom side: top 730–760, 2 drawers 650–730, mirror\n860 x 1100 (800–1900); low-back chair 480 x 400 (rec.)\nor stool 440 x 320, seat 450, tucks"]]
    yy = table(S, 200, 272, ["Bay", "Depth", "Clear", "Contents (heights AFF)"], rows, [12, 15, 12, 100], size=5.3, rowh=3.6)
    rows = [["Passage (z 0.11 / 1.00 / 1.80)", "≥ 750 (pref. 800)", "800 x 3 (900 at plinth)"],
            ["Passage behind the niche box", "≥ 750", "800 (850 at floor; EN on run line)"],
            ["O1 clear; leaf / cavity", "≥ 800 (pref. 900)", "899; 35 in 63"],
            ["Landing depth W / E x width", "≥ 850", "893 / 925 x 1720"],
            ["D1 arc → west run start / → P", "> 0", "124 / 954"],
            ["EA / EC drawer open 300: beside", "≥ 400", "500"],
            ["Band door plane → spot body", "≥ 40", "≥ 45 (short spurs; verify)"],
            ["Run fronts → W2 jambs W / E", "W2 clear", "30 / 170 (0 % blocked)"],
            ["Niche N lining → pocket zone", "nothing in zone", "118 (100 solid P + 18)"]]
    yy = table(S, 200, yy - 4, ["Check", "Rule", "A2d"], rows, [44, 28, 38], size=5.2, rowh=3.4)
    yy = legend(S, 200, yy - 4, [("rcc", "RCC"), ("mas", "Existing wall"), ("new", "New partition P (steel pocket frame)"),
                                 ("join", "Teak carcass / panels (22)"), ("rail", "Hanging rail"), ("over", "Overhead band / batten; hidden"),
                                 ("clear", "Stool pull-out zone 869 x 900"), ("spot", "Brass spot (ceiling / batten)")], rowh=3.7)
    notes(S, 312, 150, "NOTES", [
        "1. Both runs reach the S wall (20 scribe).",
        "2. Bay panels 22; plinth 100 recessed 50;",
        "   shelf line 2100.",
        "3. East run fixed to floor, band, niche box",
        "   and P's SOLID zone only — never into the",
        "   pocket zone (y −7.5425…−6.5425).",
        "4. Niche box 450 deep incl. P; stands 350",
        "   into the walk-in on the east-run front",
        "   line, so the 800 passage is straight.",
        "5. S2–S7 on spurs 50 shorter (reach ≤ 355).",
        "6. Set P out from the MEASURED bath-wall",
        "   face + 1720 (site check 1).",
    ], size=5.2, lh=2.7)
    title_block(S, 2, "Walk-in + niche enlarged plan", "1:25 @ A3")
    save(S, 2, "walkin_plan", pdf)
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
# =================================================================== SHEET 3 — walk-in elevations
def garments_long(V, y0, y1, step=0.10):
    n = int(abs(y1 - y0) / step)
    for i in range(n):
        y = y0 - 0.05 - i * step
        hem = 0.15 + (i % 3) * 0.08
        R(V, y - 0.07, hem, y, 1.96, lw=0.25, fc="none", ec="#999")


def sheet3(pdf):
    S = Sheet()
    # ---------------- A: west run (looking west): h = y
    A = S.view((-9.40, -5.00, -0.36, 2.97), 25, (16, 150))
    slab(A, -9.40, -5.00); floor_line(A, -9.40, -5.00)
    cut(A, -9.2225, 0, YS, 0.30, "mas"); cut(A, -9.2225, 2.40, YS, H, "mas")
    R(A, -9.2225, 0.30, YS, 2.40, lw=0.4); L(A, [-9.168, -9.168], [0.30, 2.40], lw=0.5)
    cut(A, BLK[2], 0, BLK[3], H, "rcc"); cut(A, BLK[3], 0, -5.00, H, "mas")
    L(A, [SKIM, SKIM], [0, H], lw=0.4)
    R(A, D1[0], 0, D1[1], HEAD, lw=0.7, fc="#f4f4f4")
    R(A, -5.754, 0.01, -5.635, 2.375, lw=0.5, fc="#d9c3a5")
    txt(A, (D1[0] + D1[1]) / 2 - 0.12, 1.20, "D1 to ensuite\n800 x 2400\n(leaf parked\nopen 84°)", size=5.3, bg=True)
    R(A, YE, 0.05, JY0, 0.10, lw=0.3, fc="#cccccc"); L(A, [YE, JY0], [0.10, 0.10], lw=0.5)
    for a, b in W_PANELS:
        R(A, b, 0, a, HEAD, lw=0.5, fc="#e8d8c0")
    bays = ((-6.532, -7.300), (-7.322, -8.0905), (-8.1125, -9.0705))
    for y0, y1 in bays:
        R(A, y1, 2.078, y0, 2.10, lw=0.4, fc="#f3ece0")
        L(A, [y1, y0], [2.072, 2.072], lw=1.2, c="#c0a066")
        for yy in (y0 - 0.03, y1 + 0.03):
            L(A, [yy, yy], [0.15, 2.05], lw=0.7, c="#c0a066", ls=(0, (1, 1)))
    L(A, [-7.300, -6.532], [1.98, 1.98], lw=1.0, c=K)
    for zz in (1.98, 1.03):
        L(A, [-8.0905, -7.322], [zz, zz], lw=1.0, c=K)
    L(A, [-9.0705, -8.1125], [1.98, 1.98], lw=1.0, c=K)
    R(A, -8.598, 1.98, -8.586, 2.078, lw=0.4, fc="#c0a066")       # WC centre drop bracket
    garments_long(A, -6.532, -7.300)
    for i in range(8):
        y = -7.36 - i * 0.09
        R(A, y - 0.06, 1.25 + (i % 3) * 0.06, y, 1.96, lw=0.25, fc="none", ec="#999")
        R(A, y - 0.06, 0.45 + (i % 2) * 0.08, y, 1.01, lw=0.25, fc="none", ec="#999")
    garments_long(A, -8.1125, -9.0705)
    for y0, n in ((-6.56, 9), (-8.14, 11)):
        for i in range(n):
            R(A, y0 - i * 0.08, 0.10, y0 - i * 0.08 - 0.06, 0.16, lw=0.25, fc="none", ec="#999")
    band_elev(A, -9.0425, SKIM, sections=[(-9.0425, -8.1125), (-8.1125, -7.311), (-7.311, JY0), (JY0, SKIM)])
    R(A, YS, 2.40, -9.0425, H, lw=0.5, fc="#d9c3a5")
    R(A, JY0, 2.40, SKIM, 2.42, lw=0, fc="white", ec="none", z=4.5)
    R(A, JY0, 2.42, SKIM, 2.424, lw=0.4, z=4.6)
    L(A, [JY0, SKIM], [2.42, 2.42], lw=0.5, z=4.7)
    R(A, YS, 2.86, SKIM, H, lw=0.5, fc="#a07850")
    for tag, y, _ in SPOTS:
        spot_elev(A, y)
    for s_, y in (("WA  long hang", -6.916), ("WB  double hang", -7.706), ("WC  long hang", -8.59)):
        txt(A, y, 2.25, s_, size=5.6, weight="bold", bg=True)
    txt(A, -8.59, 0.75, "mojari row ≈ 10", size=4.8, bg=True)
    txt(A, -6.916, 0.75, "mojari ≈ 8", size=4.8, bg=True)
    txt(A, -5.85, 2.62, "band over landing\nu/s 2420", size=4.8, bg=True)
    leader(A, (-8.592, 2.03), (-8.25, 1.55), "centre drop\nbracket (span 958)", size=4.8)
    dim_chain(A, [0, 0.10, 1.03, 1.98, 2.10, HEAD, 2.815, H], -5.06, "v", ref=None, size=5.6,
              over={0: (0, 0), 3: (-1.2, 0), 4: (1.0, 0)})
    dim_chain(A, [0, 0.30, HEAD, H], -9.40, "v", size=5.6)
    dim_chain(A, [YS, YE, -9.0705, -8.1125, -8.0905, -7.322, -7.300, -6.532, JY0, SKIM], -0.17, "h", size=5.6,
              over={0: "skip", 1: "skip", 3: "skip", 4: ("txt", "768"), 5: "skip", 7: "skip"})
    vt(S, 16, 153, "A", "WEST RUN — full length, looking west (cut on passage axis x −3.849)", "1:25")
    # ---------------- B: east run on P (looking east): h = -y
    B = S.view((5.00, 9.40, -0.36, 2.97), 25, (16, 13))
    slab(B, 5.00, 9.40); floor_line(B, 5.00, 9.40)
    cut(B, 5.00, 0, 5.3625, H, "mas"); cut(B, 5.3625, 0, 5.6125, H, "rcc")
    cut(B, -YS, 0, 9.2225, 0.30, "mas"); cut(B, -YS, 2.40, 9.2225, H, "mas"); R(B, -YS, 0.30, 9.2225, 2.40, lw=0.4)
    L(B, [-SKIM, -SKIM], [0, H], lw=0.4)
    R(B, -O1[1], 0, -O1[0], HEAD, lw=0.8, fc="#f4f4f4")
    R(B, -O1[1], 0, -O1[1] + LIN, HEAD, lw=0.4, fc="#d9c3a5"); R(B, -O1[0] - LIN, 0, -O1[0], HEAD, lw=0.4, fc="#d9c3a5")
    R(B, -POCK_MOUTH, 0.01, -POCK_END, POCK_TOP, lw=0.35, fc="none", ls=(0, (2, 1.5)))
    txt(B, 6.08, 1.25, "O1  899 clear\nx 2400\n(pocket leaf\nstowed)", size=5.3, bg=True)
    L(B, [-EY0, -YE], [0.10, 0.10], lw=0.5); R(B, -EY0, 0.05, -YE, 0.10, lw=0.3, fc="#cccccc")
    for a, b in E_PANELS:
        R(B, -a, 0, -b, HEAD, lw=0.5, fc="#e8d8c0")
    # EA 6.5645..7.0815
    ea = (6.5645, 7.0815)
    for z0, z1 in ((0.10, 0.30), (0.30, 0.50), (0.50, 0.70), (0.70, 0.90)):
        R(B, ea[0], z0 + 0.003, ea[1], z1 - 0.003, lw=0.45, fc="#efe2cf")
        R(B, sum(ea) / 2 - 0.02, (z0 + z1) / 2 - 0.006, sum(ea) / 2 + 0.02, (z0 + z1) / 2 + 0.006, lw=0.3, fc="#c0a066")
    R(B, ea[0], 0.93, ea[1], 0.96, lw=0.5, fc="#d9c3a5")
    for zz in (1.32, 1.71, 2.10):
        R(B, ea[0], zz - 0.04, ea[1], zz, lw=0.4, fc="#f3ece0"); L(B, list(ea), [zz - 0.046, zz - 0.046], lw=1.2, c="#c0a066")
    # EB 7.1035..7.6205
    eb = (7.1035, 7.6205)
    for zz in (0.122, 0.29, 0.46, 0.63, 0.80):
        L(B, list(eb), [zz, zz], lw=0.4); L(B, list(eb), [zz + 0.035, zz + 0.035], lw=0.6, c="#c0a066")
        for k in range(2):
            R(B, eb[0] + 0.04 + k * 0.24, zz + 0.01, eb[0] + 0.04 + k * 0.24 + 0.20, zz + 0.09, lw=0.25, fc="none", ec="#999")
    for zz in (1.00, 2.10):
        R(B, eb[0], zz - 0.04, eb[1], zz, lw=0.4, fc="#f3ece0"); L(B, list(eb), [zz - 0.046, zz - 0.046], lw=1.2, c="#c0a066")
    B.D.add_patch(Circle((7.36, 1.98), 0.016, fc=K, zorder=6))
    for k in range(4):
        R(B, 7.27 + k * 0.06 - 0.02, 1.40, 7.27 + k * 0.06 + 0.02, 1.96, lw=0.25, fc="none", ec="#999")
    # EN niche box face 7.6425..8.5785: fielded teak panel 0.10-2.06, 2.10 shelf above
    en = (-NICHE_BOX[3], -NICHE_BOX[2])
    R(B, en[0], 0.0, en[1], 2.06, lw=0.6, fc="#d9c3a5", z=4.5)                  # box back to the floor (no plinth recess)
    L(B, list(en), [0.10, 0.10], lw=0.4, c="#6b4423", z=4.55)                     # flush teak kick strip 0-100
    R(B, en[0] + 0.07, 0.17, en[1] - 0.07, 1.99, lw=0.4, fc="#e3cfb2", z=4.6)
    R(B, en[0] + 0.11, 0.21, en[1] - 0.11, 1.95, lw=0.3, fc="none", z=4.7)
    R(B, en[0], 2.06, en[1], 2.10, lw=0.4, fc="#f3ece0", z=4.6); L(B, list(en), [2.054, 2.054], lw=1.2, c="#c0a066", z=4.7)
    # niche behind (bedroom side), dashed
    R(B, -NICHE_CLR[3], 0.0, -NICHE_CLR[2], 2.00, lw=0.4, ls=(0, (3, 1.5)), fc="none", z=4.8)
    R(B, -NICHE_CLR[3], 0.73, -NICHE_CLR[2], 0.76, lw=0.4, ls=(0, (3, 1.5)), fc="none", z=4.8)
    R(B, -MIRROR_N[2], MIRROR_N[3], -MIRROR_N[1], MIRROR_N[4], lw=0.4, ls=(0, (1, 1.2)), fc="none", z=4.8)
    txt(B, -NY_C, 1.35, "EN — closed teak panel\n(back of the niche box,\nto the floor: flush kick)\n\ndashed: niche on the\nbedroom side behind —\ntop 730–760, mirror\n800–1900 (A2d-04 E3)", size=4.8, bg=True, z=9)
    # EC 8.6005..9.0705
    ec = (8.6005, 9.0705)
    for z0, z1 in ((0.10, 0.30), (0.30, 0.50), (0.50, 0.70)):
        R(B, ec[0], z0 + 0.003, ec[1], z1 - 0.003, lw=0.45, fc="#efe2cf")
        R(B, sum(ec) / 2 - 0.02, (z0 + z1) / 2 - 0.006, sum(ec) / 2 + 0.02, (z0 + z1) / 2 + 0.006, lw=0.3, fc="#c0a066")
    for zz in (1.00, 1.40, 1.75, 2.10):
        R(B, ec[0], zz - 0.04, ec[1], zz, lw=0.4, fc="#f3ece0"); L(B, list(ec), [zz - 0.046, zz - 0.046], lw=1.2, c="#c0a066")
    band_elev(B, -SKIM, 9.0425, sections=[(-SKIM, -EY0), (-EY0, 7.6205), (7.6205, 8.6005), (8.6005, 9.0425)])
    R(B, 9.0425, 2.40, -YS, H, lw=0.5, fc="#d9c3a5")
    R(B, -SKIM, 2.86, -YS, H, lw=0.5, fc="#a07850")
    for tag, y, _ in SPOTS:
        spot_elev(B, -y)
    for s_, h in (("EA", 6.823), ("EB", 7.362), ("EN", -NY_C), ("EC", 8.8355)):
        txt(B, h, 2.25, s_, size=5.6, weight="bold", bg=True)
    txt(B, 6.823, 1.50, "drawers\n+ shelves", size=4.8, bg=True)
    txt(B, 8.8355, 1.20, "drawers\n+ shelves", size=4.8, bg=True)
    txt(B, 7.36, 1.20, "shoes +\nend-on rail", size=4.8, bg=True)
    dim_chain(B, [0, 0.10, 0.93, 1.32, 1.71, 2.10, HEAD, 2.815, H], 9.40, "v", ref=None, size=5.6,
              over={0: (0, -1.8), 6: (0, 0)})
    dim_chain(B, [-SKIM, -EY0, 6.5645, 7.0815, 7.1035, 7.6205, 7.6425, 8.5785, 8.6005, 9.0705, 9.0925, -YS], -0.17, "h", size=5.4,
              over={1: "skip", 3: "skip", 5: "skip", 7: "skip", 9: "skip", 10: "skip"})
    vt(S, 16, 16, "B", "EAST RUN on P — walk-in face, looking east (opened out)", "1:25")
    # ---------------- C: end wall (looking south), cut y −8.90: h = -x
    C = S.view((2.70, 5.45, -0.36, 2.97), 25, (204, 150))
    slab(C, 2.70, 5.12); floor_line(C, 2.70, 5.12)
    cut(C, -XW, 0, 5.119, H, "rcc"); cut(C, -PX1, 0, -PX0, H, "new")
    # W2 with reveal + TDBU blind — fully clear
    R(C, -W2[1], 0.30, -W2[0], HEAD, lw=0.9, fc="#eef3f6")
    R(C, -W2[1] + 0.03, 0.33, -W2[0] - 0.03, HEAD - 0.03, lw=0.4, fc="none")
    R(C, -W2[1] + 0.03, 0.33, -W2[0] - 0.03, 0.62, lw=0.3, fc="#f1ead9", hatch="----")
    R(C, -W2[1] + 0.02, 2.33, -W2[0] - 0.02, 2.37, lw=0.4, fc="#c0a066")
    L(C, [-JF, -EF], [0.09, 0.09], lw=0.5)
    # west run WC cut: back, base, shelf, rail, band
    cut(C, -JB - 0.018, 0.10, -JB, HEAD, "cutj"); cut(C, -JB, 0.10, -JF, 0.122, "cutj"); R(C, -JB, 0, -JF + 0.05, 0.10, lw=0.4, fc="#e8d8c0")
    cut(C, -JB, 2.078, -JF, 2.10, "cutj"); cut(C, -JF - 0.04, 2.04, -JF, 2.10, "cutj")
    C.D.add_patch(Ellipse((-(JB + JF) / 2, 1.98), 0.030, 0.015, fc="#c0a066", ec=K, lw=0.4, zorder=6))
    R(C, -(JB + JF) / 2 - 0.22, 0.22, -(JB + JF) / 2 + 0.22, 1.96, lw=0.3, fc="none", ec="#999")
    cut(C, -JF, 2.40, -JB, H, "cutj")
    # east run EC cut: back, drawers, shelves, band
    cut(C, -EBK, 0.10, -EBK + 0.018, HEAD, "cutj"); R(C, -EF - 0.0, 0, -EBK, 0.10, lw=0.4, fc="#e8d8c0")
    for z0, z1 in ((0.10, 0.30), (0.30, 0.50), (0.50, 0.70)):
        R(C, -EF, z0 + 0.003, -EBK + 0.03, z1 - 0.003, lw=0.4, fc="#efe2cf")
    for zz in (1.00, 1.40, 1.75, 2.10):
        cut(C, -EBK + 0.018, zz - 0.022, -EF - 0.04, zz, "cutj"); cut(C, -EF - 0.04, zz - 0.04, -EF, zz, "cutj")
        L(C, [-EF - 0.045, -EF - 0.045], [zz - 0.04, zz - 0.022], lw=1.5, c="#c0a066")
    cut(C, -EBK, 2.40, -EF, H, "cutj")
    cut(C, -(XAX + 0.045), 2.86, -(XAX - 0.045), H, "cutj")
    spot_elev(C, -XAX)
    leader(C, (-W2C, 1.80), (3.92, 1.62), "W2 (black steel),\nlime-washed\nreveal — 0 %\nblocked", size=4.8, ha="center")
    leader(C, (-W2C + 0.2, 0.50), (3.92, 0.95), "TDBU blind", size=4.8, ha="center")
    txt(C, -(JB + JF) / 2, 1.10, "WC\n(cut)", size=5.0, bg=True)
    txt(C, -(EF + EBK) / 2, 1.20, "EC\n(cut)", size=5.0, bg=True)
    txt(C, -(JB + JF) / 2, 2.62, "band\n550", size=5.0, bg=True); txt(C, -(EF + EBK) / 2, 2.62, "band\n350", size=4.6, bg=True)
    dim_chain(C, [0, 0.30, HEAD, H], 5.36, "v", ref=5.119, size=5.4)
    dim_chain(C, [-XW, -JF, -W2[0], -W2[1], -EF, -PX0, -PX1], -0.17, "h", size=5.2, over={1: (0, 0), 5: (0, 0)})
    vt(S, 204, 153, "C", "END WALL — W2, looking south (cut y −8.90)", "1:25")
    yy = legend(S, 316, 280, [("rcc", "RCC (wall 21)"), ("mas", "Masonry (cut)"), ("new", "Partition P (cut)"),
                              ("cutj", "Joinery / batten in section"), ("join", "Joinery seen (old teak)"),
                              ("led", "LED: lip strip / stile LED (2700 K)"), ("spot", "Brass spot (S1–S7)")], rowh=4.1)
    notes(S, 316, yy - 2, "HEIGHT DATUMS (mm AFF)", [
        "Plinth 0–100, recessed 50", "Lower rail (WB) 1030", "Top rails 1980 (WA, WB, WC, EB short)",
        "Shelf line 2100 (40 teak lip, LED on", "  its back face, 40° down)", "Head datum 2400: doors, O1, W2, band u/s",
        "Sliding band doors 2404–2815", "Fascia 40 + crown 45 → ceiling 2900", "Batten underside 2860 (90 x 40 teak)",
        "Niche box (EN) panel 0–2060, flush kick", "Niche top (bedroom side) 730–760",
    ], size=5.4, lh=2.7)
    notes(S, 204, 140, "NOTES", [
        "1. A and B are cut on the passage axis (x −3.849): the batten is seen full length and W2 is cut at the south wall.",
        "2. Wardrobe only: no table, mirror or stool in the walk-in. The dressing niche opens to the BEDROOM (A2d-04 E3, A2d-06).",
        "3. EN is the walk-in face of the niche box: a closed fielded teak panel on the east-run front line, so the passage stays 800.",
        "4. Band doors slide on 2 tracks; spots on spurs 50 shorter → door plane → spot body ≥ 45 (rule ≥ 40; verify in model).",
        "5. West band over the D1 landing: underside 2420 (D1 leaf top 2375 → 45), as A2b.",
        "6. No fixings into P's pocket zone (B, y −7.5425…−6.5425); EA / EB backs are screw-removable for track access.",
        "7. W2 (1.26 m²): run fronts 30 W / 170 E of the jambs → 0 % of the glass blocked. Blind screens the lower pane only.",
        "8. Garment, shoe outlines indicative. EA 4 x 200 and EC 3 x 200 drawer splits per DESIGN_A2D §4.2.",
    ], size=5.3, lh=2.7)
    scale_bar(S, 204, 24, 25, 1, 0.25)
    title_block(S, 3, "Walk-in elevations", "1:25 @ A3")
    save(S, 3, "walkin_elevations", pdf)
def bed_side(V, h0, h1, cut_=False):
    """bed seen from the side / end (indicative heights, A)"""
    R(V, h0, 0.25, h1, 0.42, lw=0.5, fc="#d9c3a5", z=5.2)
    R(V, h0 + 0.02, 0.42, h1 - 0.02, 0.64, lw=0.4, fc="#f6f1e7", z=5.2)




def niche_face(G, labels=True):
    """bedroom face of P at the niche (looking west, h = y)"""
    y0, y1 = NICHE_CLR[2], NICHE_CLR[3]
    # niche interior: box back panel (below top) + side linings seen in perspective-free elevation
    R(G, y0, 0.0, y1, 2.00, lw=0.6, fc="#cdb08a", z=4.2)
    R(G, y0, 0.0, y1, 0.65, lw=0.3, fc="#a88a64", z=4.25)                       # knee hole (shadowed box back)
    # mirror in teak bead + brass fillet
    R(G, MIRROR_N[1] - 0.020, MIRROR_N[3] - 0.0, MIRROR_N[2] + 0.020, MIRROR_N[4] + 0.020, lw=0.5, fc="#8f6a44", z=4.4)
    R(G, MIRROR_N[1] - 0.008, MIRROR_N[3], MIRROR_N[2] + 0.008, MIRROR_N[4] + 0.008, lw=0.3, fc="#c0a066", z=4.45)
    R(G, MIRROR_N[1], MIRROR_N[3] + 0.0, MIRROR_N[2], MIRROR_N[4], lw=0.4, fc="#dfe7ea", z=4.5)
    for k in range(3):
        yy = MIRROR_N[1] + 0.15 + k * 0.08
        L(G, [yy, yy + 0.18], [1.20 + k * 0.05, 1.55 + k * 0.05], lw=0.3, c="#ffffff", z=4.55)
    # ledge 40 at the back edge of the top (seen as a strip above the top)
    R(G, y0, 0.76, y1, 0.80, lw=0.3, fc="#d9c3a5", z=4.6)
    # top + apron drawers
    R(G, y0, 0.73, y1, 0.76, lw=0.6, fc="#a07850", z=4.7)
    L(G, [y0 + 0.01, y1 - 0.01], [0.745, 0.745], lw=0.5, c="#c0a066", z=4.75)
    for a, b in DRAWERS_N:
        R(G, a, 0.652, b, 0.728, lw=0.45, fc="#efe2cf", z=4.7)
        R(G, (a + b) / 2 - 0.04, 0.70, (a + b) / 2 + 0.04, 0.715, lw=0.3, fc="#c0a066", z=4.8)
    R(G, -8.1205, 0.65, -8.1005, 0.73, lw=0.3, fc="#d9c3a5", z=4.7)
    # stool tucked: seat 450, turned legs
    sy0, sy1 = STOOL_TUCK[2], STOOL_TUCK[3]
    R(G, sy0, 0.40, sy1, 0.45, lw=0.5, fc="#a07850", z=4.9)
    R(G, sy0 + 0.02, 0.45, sy1 - 0.02, 0.49, lw=0.3, fc="#2b3a6b", z=4.9)       # indigo cushion
    for yy in (sy0 + 0.03, sy1 - 0.06):
        R(G, yy, 0.0, yy + 0.03, 0.40, lw=0.3, fc="#a07850", z=4.9)
    L(G, [sy0 + 0.05, sy1 - 0.05], [0.16, 0.16], lw=0.5, c="#a07850", z=4.9)
    # recommended low-back teak chair, tucked (dashed): back posts + top rail facing the room, back top 620 < apron 650
    cy0, cy1 = CHAIR_TUCK[2], CHAIR_TUCK[3]
    cdash = dict(ls=(0, (2.5, 1.2)), fc="none", ec="#7a3a10", z=5.35)
    for yy in (cy0, cy1 - 0.035):
        R(G, yy, 0.0, yy + 0.035, CHAIR_BACK_TOP, lw=0.55, **cdash)
    R(G, cy0, CHAIR_BACK_TOP - 0.08, cy1, CHAIR_BACK_TOP, lw=0.55, **cdash)
    R(G, cy0, 0.42, cy1, 0.45, lw=0.55, **cdash)
    # LN1 jamb strips + LN2 head strip (2700 K)
    for yy in (y0 + 0.008, y1 - 0.008):
        L(G, [yy, yy], [0.80, 1.90], lw=1.8, c="#c0a066", z=5)
    L(G, [y0 + 0.02, y1 - 0.02], [1.99, 1.99], lw=1.8, c="#c0a066", z=5)
    # architrave 65 + brass fillet (sides + head)
    for a, b in ARCHI:
        R(G, b, 0.0, a, 2.065, lw=0.6, fc="#d9c3a5", z=5.1)
    R(G, ARCHI[1][1], 2.000, ARCHI[0][0], 2.065, lw=0.6, fc="#d9c3a5", z=5.1)
    for yy in (y0 - 0.004, y1 + 0.004):
        L(G, [yy, yy], [0.0, 2.0], lw=0.9, c="#c0a066", z=5.2)
    L(G, [y0, y1], [2.004, 2.004], lw=0.9, c="#c0a066", z=5.2)
    # SWN / SON plates on the south lining (seen edge-on: marked)
    R(G, y0 + 0.002, 0.86, y0 + 0.018, 0.94, lw=0.4, fc=ASSUME, z=5.3)
    # S1 bi-fold shutters folded open on P's face (dashed)
    for a, b in (SHUT_N, SHUT_S):
        R(G, b, 0.03, a, 2.03, lw=0.45, ls=(0, (3, 1.5)), fc="none", ec="#6b4423", z=5.4)
        m = (a + b) / 2
        L(G, [m, m], [0.03, 2.03], lw=0.3, ls=(0, (3, 1.5)), c="#6b4423", z=5.4)


def sheet4(pdf):
    S = Sheet()
    # ---------------- E1: headboard (south) wall, looking south, h = -x
    E = S.view((-1.30, 3.25, -0.36, 2.97), 25, (14, 150))
    slab(E, -1.231, 3.20); floor_line(E, -1.231, 3.20)
    cut(E, -1.231, 0, -XE, H, "mas")
    cut(E, -PX1, 0, -PX0, H, "new")
    R(E, -PX1 - 0.020, 0, -PX1, 2.065, lw=0.5, fc="#d9c3a5", z=4)            # niche N architrave seen edge-on
    for bx in BEAMS:
        cut(E, -(bx + BEAM_W / 2), BEAM_SOFF, -(bx - BEAM_W / 2), H, "cutj")
    L(E, [-NIB[0], -NIB[0]], [0, H], lw=0.6)
    txt(E, -0.835, 1.55, "SE nib\n(100\nproud)", size=4.8, bg=True)
    xc, a, zs, zt = ARCH
    pts = [(-(xc + a), 0.09), (-(xc + a), zs)]
    pts += [(-(xc + a * math.cos(math.radians(t))), zs + (zt - zs) * math.sin(math.radians(t))) for t in range(0, 181, 5)]
    pts += [(-(xc - a), 0.09)]
    E.D.add_patch(Polygon(pts, closed=True, fc="#e7b79a", ec="#8a4a2a", lw=0.6, zorder=3.2))
    E.D.plot([q[0] for q in pts], [q[1] for q in pts], color="#6b4423", lw=2.2, zorder=3.3, solid_capstyle="butt")
    R(E, -HB[1], 0, -HB[0], HB[2], lw=0.6, fc="#d9c3a5", z=4)
    n = 5; st = 0.07; bw = (HB[1] - HB[0] - (n + 1) * st) / n
    for k in range(n):
        xa = HB[0] + st + k * (bw + st)
        R(E, -(xa + bw), 0.18, -xa, HB[2] - 0.12, lw=0.35, fc="#8c9466", z=4.1)
    for a_, b_ in (NS_W, NS_E):
        R(E, -b_, 0, -a_, 0.55, lw=0.5, fc="#efe2cf", z=5)
    for sx in SCONCE_X:
        E.D.add_patch(Polygon([(-sx - 0.09, 1.50), (-sx + 0.09, 1.50), (-sx + 0.06, 1.66), (-sx - 0.06, 1.66)],
                              closed=True, fc="#f3e6c8", ec=K, lw=0.4, zorder=5))
        L(E, [-sx, -sx], [1.42, 1.50], lw=0.8, c="#c0a066")
    for xa, xb in ((BEDF[0], BEDF[0] + 0.04), (BEDF[1] - 0.04, BEDF[1])):
        cut(E, -xb, 0.25, -xa, 0.42, "cutj", z=5.3)
    R(E, -BEDF[1] + 0.04, 0.25, -BEDF[0] - 0.04, 0.42, lw=0.3, fc="#efe2cf", z=5.2)
    R(E, -BED[1], 0.42, -BED[0], 0.64, lw=0.6, fc="#f6f1e7", hatch="....", z=5.3)
    L(E, [-FAN[0], -FAN[0]], [2.62, H], lw=0.8)
    R(E, -FAN[0] - FAN[2], 2.535, -FAN[0] + FAN[2], 2.555, lw=0.5, fc="#a07850")
    E.D.add_patch(Ellipse((-FAN[0], 2.50), 0.26, 0.07, fc="#f6e9c8", ec=K, lw=0.4, zorder=6))
    L(E, [-XE + 0.0, -PX1], [0.09, 0.09], lw=0.4)
    # pull-out zone on the floor (W side) + seated user envelope (indicative)
    R(E, -BED[0], 0.0, -PX1, 0.012, lw=0.0, fc="#7fbf8f", z=5.5)
    txt(E, -BX, 2.20, "terracotta lime-wash arch\n(spring 1780, apex 2600)", size=5.2, bg=True)
    txt(E, -BX, 1.00, "headboard panel: teak, olive-linen insets (no cane)", size=5.0, bg=True)
    txt(E, -BX, 0.53, "KING BED cut at y −7.60 (duvet 2174, frame 2089)", size=5.0, bg=True)
    txt(E, 2.56, 1.20, "strip beside\nthe bed 869:\nstool pull-out\nzone (niche\nbeyond, S)", size=4.8, bg=True)
    leader(E, (-(ARCH[0] + ARCH[1]) + 0.005, 1.20), (-0.45, 1.95), "25 teak half-round bead =\npaint stop (STYLE: PAINT EDGES)", size=4.8, ha="center")
    leader(E, (-SCONCE_X[0], 1.62), (2.20, 2.05), "brass shade\nsconce 1550", size=5.0, ha="center")
    leader(E, (-BEAMS[0], 2.75), (2.40, 2.55), "teak beam\n150 x 190", size=5.0, ha="center")
    leader(E, (-FAN[0] + 0.40, 2.545), (0.15, 2.30), "fan Ø1320,\nopal 2700 K", size=5.0, ha="center")
    leader(E, (-PX0 + 0.03, 1.60), (2.75, 1.80), "P (cut, 100\nsolid zone)", size=4.6, ha="center")
    txt(E, -1.13, 1.20, "FD1\n(cut)", size=4.8, bg=True)
    dim_chain(E, [-XE, -NIB[0], -NS_E[1], -NS_E[0], -BX, -NS_W[1], -NS_W[0], -PX1], -0.17, "h", size=5.2,
              over={0: (0, 0), 1: (0, 0), 2: (0, 0), 5: (0, 0)})
    dim_chain(E, [-BED[0], -PX1], 0.90, "h", size=5.0, fmt=lambda a, b: "869")
    dim_chain(E, [0, 0.55, HB[2], 1.55, ARCH[2], ARCH[3], BEAM_SOFF, H], 3.22, "v", size=5.2,
              over={0: (0, 0), 6: (-1.2, 0)})
    vt(S, 14, 153, "E1", "HEADBOARD (SOUTH) WALL — looking south", "1:25, cut y −7.60 (through the bed)")
    # ---------------- E2: east wall (mirror), looking east, h = -y  (unchanged from A2b; mirror hung flat)
    F = S.view((5.20, 9.45, -0.36, 2.97), 25, (220, 150))
    slab(F, 5.25, 9.40); floor_line(F, 5.25, 9.40)
    cut(F, 5.25, 0, -YN, H, "mas"); cut(F, -YS, 0, 9.2225, H, "mas")
    R(F, -YN, BEAM_SOFF, -YS, H, lw=0.5, fc="#a07850")
    L(F, [6.95, 6.95], [0, BEAM_SOFF], lw=0.8)
    R(F, -FD1[1], 0, -FD1[0], HEAD, lw=0.9, fc="#eef3f6")
    R(F, 7.9625, 0.02, -FD1[0], HEAD - 0.02, lw=0.5, fc="none"); R(F, 7.9125, 0.02, -FD1[0] - 0.05, HEAD - 0.02, lw=0.35, fc="none", ls=(0, (2, 1)))
    R(F, 7.95, 0.05, 8.99, 2.44, lw=0.3, fc="#f6f1e7", hatch="||", alpha=0.9)
    L(F, [7.035, 8.927], [2.46, 2.46], lw=1.0, c="#c0a066")
    txt(F, 7.40, 1.20, "FD1 north half\n885 clear\n(way out)", size=5.2, bg=True)
    txt(F, 8.47, 1.65, "sheer stacked\nsouth", size=4.8, bg=True)
    R(F, 6.445, 0.20, 6.925, 2.00, lw=0.8, fc="#8f6a44", z=6)
    R(F, 6.445 + 0.045, 0.245, 6.925 - 0.045, 1.955, lw=0.5, fc="#dfe7ea", z=6.1)
    R(F, 5.4625, 0.0, 6.298, HEAD - 0.01, lw=0.5, fc="none", ls=(0, (3, 1.5)), z=5)
    R(F, 6.18, 0.08, 6.22, 0.12, lw=0.4, fc="#c0a066", z=6)
    txt(F, 5.88, 1.55, "door D\nparked 84°\n(dashed)", size=4.8, bg=True)
    R(F, -NS_Y[1], 0, -NS_Y[0], 0.55, lw=0.5, fc="#efe2cf", z=4)
    bed_side(F, -BED[3], -BED[2])
    R(F, -BED[3] - 0.09, 0, -BED[3], 0.95, lw=0.5, fc="#d9c3a5", z=5.5)
    L(F, [5.4625, -YS], [0.09, 0.09], lw=0.4)
    txt(F, 6.685, 1.10, "mirror\n480 x\n1800\n(flat)", size=5.0, bg=True, z=7)
    leader(F, (6.20, 0.10), (5.80, 0.85), "brass stop\ny −6.20", size=4.8, ha="center")
    dim_chain(F, [-YN, 6.445, 6.925, -FD1[1], -FD1[0], -YS], -0.17, "h", size=5.2, over={2: ("txt", "38"), 4: (0, 0)})
    F.D.text(5.42, -0.17 + 0.6 * F.m, "Σ 3650", fontsize=5.0, ha="right", va="bottom", zorder=8, bbox=dict(fc="white", ec="none", pad=0.15))
    dim_chain(F, [-BED[3], -BED[2]], 0.80, "h", size=5.0, fmt=lambda a, b: "bed 2206")
    dim_chain(F, [0, 0.20, 2.00, HEAD, BEAM_SOFF, H], 9.37, "v", size=5.2, over={0: (0, 0)})
    vt(S, 220, 153, "E2", "EAST WALL — mirror (hung flat) + FD1", "1:25, cut x −0.50 (as A2b)")
    # ---------------- E3: P bedroom face with the dressing niche, looking west, h = y
    G = S.view((-9.45, -5.20, -0.36, 2.97), 25, (14, 13))
    slab(G, -9.40, -5.25); floor_line(G, -9.40, -5.25)
    cut(G, -9.2225, 0, YS, H, "mas"); cut(G, YN, 0, -5.25, H, "mas")
    R(G, POCK_STUD, 0, POCK_MOUTH, H, lw=0.0, fc="#f4ead8", z=2.5)
    R(G, POCK_STUD, 0, POCK_MOUTH, H, lw=0.0, fc="none", hatch="//", ec="#e0c9a0", z=2.6)
    R(G, O1[0] - 0.065, 0, O1[1] + 0.065, HEAD + 0.065, lw=0.6, fc="#d9c3a5", z=4)
    R(G, O1[0], 0, O1[1], HEAD, lw=0.8, fc="#f4f4f4", z=4.1)
    R(G, O1[0] + LIN, 0.0, O1[1] - LIN, HEAD - 0.0, lw=0.3, fc="none", z=4.2)
    R(G, POCK_END, 0.01, POCK_MOUTH, POCK_TOP, lw=0.35, fc="none", ls=(0, (2, 1.5)), z=4)
    R(G, -6.5645, 0.10, O1[0], HEAD, lw=0.3, fc="none", ec="#999", z=4.3)
    niche_face(G)
    cut(G, -9.1035, 0, -9.0675, HB[2], "cutj")
    cut(G, NS_Y[0], 0, NS_Y[1], 0.55, "cutj")
    L(G, [YS + 0.009, YS + 0.009], [0.09, 2.6], lw=0.6, c="#8a4a2a")
    L(G, [-5.49, -5.49], [1.11, 1.93], lw=1.2)
    L(G, [YS, YN], [0.09, 0.09], lw=0.4)
    txt(G, -6.08, 1.30, "O1\n899 clear\nx 2400\n(view to\nlanding)", size=5.0, bg=True)
    txt(G, -7.04, 2.62, "POCKET ZONE: no fixings\n(leaf inside; S1 N pack\nrests on the face)", size=4.6, bg=True, color="#7a5a20")
    txt(G, -8.80, 1.55, "plain lime-\nwash; S1 S\npack folds\nhere", size=4.8, bg=True)
    txt(G, NY_C, 2.42, "DRESSING NICHE in P  900 clear x 2000", size=5.4, weight="bold", bg=True)
    txt(G, -8.78, 0.12, "NS W (cut)", size=4.4, bg=True)
    lx = -7.50
    leader(G, (-7.64, 2.03), (lx, 2.05), "architrave 65 + brass fillet; LN2 head strip", size=4.5)
    leader(G, (NY_C + 0.30, 1.70), (lx, 1.72), "mirror 860 x 1100 (800–1900),\nteak bead + brass fillet", size=4.5)
    leader(G, (-7.67, 1.25), (lx, 1.25), "LN1 jamb LED strips\n2700 K, both sides", size=4.5)
    leader(G, (-7.80, 0.745), (lx, 0.86), "old-teak top 900 x 424, z 760,\nflush with P (0 m² of floor)", size=4.5)
    leader(G, (-7.85, 0.69), (lx, 0.55), "2 drawers, 80 fronts", size=4.5)
    leader(G, (-8.00, 0.44), (lx, 0.25), "stool tucked, seat 450", size=4.5)
    leader(G, (CHAIR_TUCK[3] + 0.01, 0.60), (lx, 0.40), "CHAIR (recommended, dashed): low back\n≤ 620, 480 x 400, seat 450, tucks", size=4.5,
           color="#7a3a10")
    leader(G, (-7.57, 1.50), (lx, 1.50), "100 solid P + 18 lining\nto the pocket zone", size=4.5)
    # SO3 general socket on P's bedroom face, solid zone, S of the S1 S pack (seen past the NS W cut)
    R(G, SO3_Y - 0.040, 0.26, SO3_Y + 0.040, 0.34, lw=0.5, fc=ASSUME, ec=K, z=9)
    leader(G, (SO3_Y, 0.34), (-8.97, 0.78), "SO3 z 300\n(y −8.97)", size=4.4, ha="center", color=ASSUME)
    leader(G, (NICHE_CLR[2] + 0.01, 0.90), (-8.80, 1.00), "SWN / SON\n(S lining)", size=4.6, ha="center", color=ASSUME)
    dim_chain(G, [YS, ARCHI[1][1], NICHE_CLR[2], NICHE_CLR[3], ARCHI[0][0], POCK_STUD, POCK_MOUTH, O1[1], YN], -0.17, "h", size=5.0,
              over={1: (0, -3.4), 3: (-1.7, -3.4), 4: (1.7, -3.4), 7: (0, 0)})
    G.D.text(YN + 0.03, -0.17 - 3.0 * G.m, "Σ 3650", fontsize=5.0, ha="center", va="top", zorder=8, bbox=dict(fc="white", ec="none", pad=0.15))
    dim_chain(G, [O1[0] + LIN, O1[1] - LIN], 2.75, "h", size=5.2)
    dim_chain(G, [0, 0.65, 0.76, 1.90, 2.065, HEAD, H], -9.33, "v", size=5.0, over={1: (0, 0), 3: (0, 0)})
    vt(S, 14, 16, "E3", "PARTITION P — bedroom face with the dressing niche, looking west", "1:25, cut x −2.20")
    yy = legend(S, 196, 136, [("mas", "Existing wall (cut)"), ("new", "Partition P (cut)"), ("cutj", "Joinery / beam cut"),
                              ("join", "Joinery / furniture seen"), ("over", "Hidden / parked / S1 open (dashed)"),
                              ("led", "Niche LED LN1 / LN2 (2700 K)")], rowh=4.0)
    notes(S, 196, yy - 2, "NOTES", [
        "1. Bed axis x −1.04 and the whole bedroom set are",
        "   unchanged from A2b. P is 230 further W, so the",
        "   W side is 869 (posts) / 915 (frame), NS W → P 505.",
        "2. Column mirror hung flat (FEASIBILITY_A2B remedy):",
        "   bed foot post → mirror 901.",
        "3. NICHE (E3) = the stated A2d-only exception to",
        "   'no new recesses': a framed opening in the NEW P",
        "   (trimmers, box header 2060–2120). Nothing cut",
        "   into existing masonry / RCC.",
        "4. Niche mirror faces the bed (vastu): S1 bi-fold",
        "   teak shutters, 2 x 2 x 257, hinged on the",
        "   architrave (solid zone); open, the loose N pack",
        "   rests against the pocket-zone face: no fixing,",
        "   box or penetration in the zone (client sign-off).",
        "   Fallback S2: linen roller blind.",
        "5. CHAIR (recommended, client's ask): low-back",
        "   teak, 480 x 400, seat 450, back ≤ 620 (under the",
        "   650 apron); tucks 20 inside the front. Or the",
        "   backless stool 440 x 320. No cane.",
        "6. SWN dimmer + SON 6/16 A + USB-C on the S lining",
        "   z 900 (orange = assumed plate size).",
        "7. Bed / nightstand heights indicative (A).",
    ], size=5.2, lh=2.65)
    scale_bar(S, 196, 24, 25, 1, 0.25)
    title_block(S, 4, "Bedroom elevations + niche", "1:25 @ A3")
    save(S, 4, "bedroom_elevations", pdf)


# =================================================================== SHEET 5 — RCP + lighting / electrical
def sheet5(pdf):
    S = Sheet()
    V = S.view((-5.30, 1.45, -9.70, -5.10), 25, (14, 70))
    plan_walls(V, ctx=False); plan_doors(V, d1=True, dd=True, pocket=False)
    R(V, JB, -9.0425, JF, SKIM, lw=0.5, fc="#f1e6d5", z=3.5); R(V, EF, -9.0425, EBK, SKIM, lw=0.5, fc="#f1e6d5", z=3.5)
    R(V, JB, YS, JF, -9.0425, lw=0.4, fc="#d9c3a5", z=3.6); R(V, EF, YS, EBK, -9.0425, lw=0.4, fc="#d9c3a5", z=3.6)
    R(V, XAX - 0.045, YS, XAX + 0.045, SKIM, lw=0.6, fc="#a07850", z=4)
    for sgn in (-1, 1):
        L(V, [XAX + sgn * 0.075, XAX + sgn * 0.075], [YS + 0.05, SKIM - 0.05], lw=1.5, c="#c0a066", z=4.1)
    for x, y1 in ((JF - 0.03, JY0), (EF + 0.03, EY0)):
        L(V, [x, x], [YE + 0.03, y1 - 0.03], lw=1.0, c="#c0a066", ls=(0, (1, 1)), z=4.2)
    L(V, [EF + 0.02, EF + 0.02], [-7.08, -6.57], lw=1.4, c="#2b6cb0", ls=(0, (3, 1)), z=4.3)   # L3 toe-kick
    for tag, y, a in SPOTS:
        aim = None if a == "↓" else ((-0.13, 0) if a == "W" else (0.13, 0))
        spot_sym(V, XAX, y, r=0.035, aim=aim)
        txt(V, XAX + (0.17 if a != "E" else -0.17), y + 0.07, tag, size=5.4, bg=True)
    # niche (bedroom side): box outline, LN1 jamb strips + LN2 head strip
    R(V, NICHE_BOX[0], NICHE_BOX[2], PX1, NICHE_BOX[3], lw=0.5, fc="#efe2cf", z=4.4)
    R(V, NICHE_CLR[0], NICHE_CLR[2], PX1, NICHE_CLR[3], lw=0.4, fc="#f8f2e8", z=4.45)
    L(V, [PX1 - 0.03, PX1 - 0.03], [NICHE_CLR[2] + 0.01, NICHE_CLR[3] - 0.01], lw=1.8, c="#c0a066", z=4.6)
    for yy in (NICHE_CLR[2] + 0.004, NICHE_CLR[3] - 0.004):
        V.D.add_patch(Circle((PX1 - 0.03, yy), 0.018, fc="#c0a066", ec=K, lw=0.3, zorder=4.7))
    txt(V, -3.22, NY_C, "NICHE\nclg 2000", size=4.8, weight="bold", bg=True, z=9)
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
    L(V, [XE - 0.07, XE - 0.07], [-8.927, -7.035], lw=1.0, c="#c0a066")
    # switches / sockets (ASSUMED)
    switch_sym(V, -0.05, YN - 0.04, ang=-90, label="SW1", loff=(0.0, -0.16))
    switch_sym(V, -3.62, SKIM - 0.04, ang=-90, label="SW2", loff=(0.10, -0.16))
    switch_sym(V, NS_W[0] - 0.06, YS + 0.04, ang=90, label="SW4", loff=(-0.14, 0.16))
    switch_sym(V, NS_E[1] + 0.06, YS + 0.04, ang=90, label="SW4", loff=(0.14, 0.16))
    socket_sym(V, -2.25, YS + 0.06, ang=90, label="SO1", loff=(-0.04, 0.33))
    socket_sym(V, 0.17, YS + 0.06, ang=90, label="SO1", loff=(0.04, 0.33))
    socket_sym(V, 0.30, YN - 0.05, ang=-90, label="SO3", loff=(0.0, -0.17))
    socket_sym(V, PX1 + 0.05, SO3_Y, ang=0, label="SO3", loff=(0.12, 0.26))
    # niche controls on the south lining
    switch_sym(V, PX1 - 0.15, NICHE_CLR[2] + 0.03, ang=90, s=0.04)
    socket_sym(V, PX1 - 0.32, NICHE_CLR[2] + 0.04, ang=90, s=0.045)
    txt(V, -2.55, -8.45, "SWN + SON\n(S lining, z 900)", size=4.8, color=ASSUME, bg=True)
    L(V, [-3.05, -2.80], [-8.53, -8.48], lw=0.35, c=ASSUME)
    V.D.add_patch(Rectangle(((PX0 + PX1) / 2 - 0.03, -6.48), 0.06, 0.06, fc=ASSUME, ec=K, lw=0.3, zorder=9))
    txt(V, -2.80, -6.40, "DC", size=5, color=ASSUME, bg=True)
    V.D.add_patch(Rectangle((EF + 0.01, -6.62), 0.05, 0.05, fc=ASSUME, ec=K, lw=0.3, zorder=9))
    txt(V, -3.30, -6.75, "PIR", size=5, color=ASSUME, bg=True)
    R(V, JB + 0.05, -6.20, JB + 0.30, -5.80, lw=0.5, fc="none", ec=ASSUME, ls=(0, (2, 1)), z=8)
    txt(V, JB + 0.175, -6.00, "DRV", size=4.8, color=ASSUME, bg=True)
    R(V, EF + 0.04, NY_C + 0.12, EBK - 0.04, NY_C + 0.35, lw=0.5, fc="none", ec=ASSUME, ls=(0, (2, 1)), z=8)
    txt(V, (EF + EBK) / 2, NY_C + 0.235, "DRV\nN", size=4.4, color=ASSUME, bg=True, z=9)
    leader(V, (XAX + 0.045, -6.35), (-3.42, -6.35), "batten 90 x 40\nu/s 2860; C1\nstrips both sides", size=5.0)
    leader(V, (BEAMS[0], -6.20), (-2.30, -5.80), "teak beams 150 x 190,\nsoffit 2710, at x −2.04 / −0.04", size=5.0)
    leader(V, (FAN[0] + 0.13, FAN[1]), (-0.30, -8.40), "fan Ø1320 + opal,\n2700 K 30 %, 6 W\n(on bed axis −1.04)", size=5.0)
    leader(V, (SCONCE_X[0], YS + 0.10), (-1.95, -8.70), "bedside sconces W / E\n(z 1550)", size=5.0)
    leader(V, (JB + 0.05, -8.30), (-5.25, -9.50), "bands seen from below", size=5.0)
    leader(V, (EF + 0.03, -8.95), (-3.20, -9.50), "L1/L2 lip + stile LEDs", size=5.0)
    leader(V, (EF + 0.02, -6.90), (-3.33, -7.30), "L3 toe-kick\n(PIR 5 %)", size=5.0, color="#2b6cb0")
    leader(V, (PX1 - 0.03, -7.90), (-2.62, -7.45), "LN2 head strip + LN1 jamb\nstrips (dots), 2700 K", size=5.0)
    txt(V, -1.04, -6.60, "MASTER BEDROOM — CLG 2900", size=6, weight="bold", bg=True)
    txt(V, -4.52, -6.60, "WALK-IN\nCLG 2900", size=5.0, weight="bold", bg=True)
    # setting-out dimensions (batten axis, spots, beams, fan)
    dim_chain(V, [XW, XAX], -9.36, "h", size=5.0, fmt=lambda a, b: "970 batten axis")
    dim_chain(V, [PX1, BEAMS[0], FAN[0], BEAMS[1]], -9.36, "h", size=5.0)
    txt(V, -1.04, -9.56, "from P bedroom face: beam 959 · fan 1959 · beam 2959", size=4.6, bg=True)
    sp = [SKIM] + sorted([y for _, y, _ in SPOTS], reverse=True)
    dim_chain(V, sp, -4.20, "v", size=4.6)
    run = [f"{math.floor((SKIM - y) * 1000 + 0.5 + 1e-6):.0f}" for y in sp[1:]]
    txt(V, -4.52, -8.98, "S1–S7 from block skim:\n" + " / ".join(run[:4]) + " /\n" + " / ".join(run[4:]), size=4.3, bg=True)
    dim_chain(V, [FAN[1], YN], -1.36, "v", size=5.0, fmt=lambda a, b: "2088")
    txt(V, -1.36, -5.85, "fan y\nfrom N wall", size=4.4, bg=True)
    north_arrow(S, 262, 270)
    scale_bar(S, 14, 64, 25, 2, 0.5)
    view_title(S, 14, 282, "5", "REFLECTED CEILING + LIGHTING / ELECTRICAL PLAN", "1:25 @ A3   (looking up; walls cut at 1.00 m; orange = assumed)")
    rows = [["S1", "1", "Brass cyl. Ø62 x 135, snoot+louvre, 36°; down, landing", "7", "SW2 dim"],
            ["S2–S5", "4", "same, on batten x −3.849, aimed ≈ 27° W/E/E/W (WA/EA/EB/WB)", "4 x 7", "SW2 dim"],
            ["S6 / S7", "2", "same, on batten: S6 W onto WC, S7 E onto EC", "2 x 7", "SW2 dim"],
            ["C1", "2", "0.5 W strips in batten rebates, 60° out", "2 x 0.5", "with S1–S7"],
            ["L1/L2", "—", "lip strips + stile LEDs: WA WB WC EA EB EC EN", "≈ 9 x 2–5", "DC (A)"],
            ["L3", "1", "EA toe-kick night route", "3", "PIR"],
            ["LN1", "2", "niche jamb strips, 30 behind front, z 800–1900, opal", "2 x 4", "SWN dim"],
            ["LN2", "1", "niche head strip, 30 behind front, down-out", "4", "SWN dim"],
            ["Fan", "1", "ceiling fan + opal light, 2700 K 30 %", "6 + fan", "SW1 / SW4"],
            ["Sconce", "2", "bedside brass shade sconces, z 1550", "2 x ~5", "SW4 2-way"],
            ["deleted", "—", "A2b S6 spur, S7/S8 face lights, S8, swing-mirror LED", "—", "SW3 del."]]
    yy = table(S, 284, 280, ["Tag", "No", "Fitting (all 2700 K, CRI ≥ 95, dim., antique brass)", "W", "Control"], rows,
               [11, 6, 72, 12, 15], size=5.0, rowh=3.5)
    rows = [["SW1", "door D latch side, z 1050: fan light, fan reg., sconces (2-way)"],
            ["SW2", "landing N face (notch fill) x −3.62: S1–S7 dimmer + C1"],
            ["SWN", "niche S lining z 900, 150 behind front: LN1 + LN2 dimmer"],
            ["SON", "niche S lining: twin 6/16 A + USB-C (dryer, phone); from SO1 circuit"],
            ["SW4", "each nightstand, z 700 on the headboard panel: sconce, fan light"],
            ["SO1", "2 x twin 6 A + USB, z 300 behind nightstands (panel cut-out)"],
            ["SO3", "general 6 A: N wall by D; P solid zone y −8.97 (z 300), S of S1 pack"],
            ["DC/PIR", "pocket-leaf contact for L1/L2; PIR in EA toe-kick for L3"],
            ["DRV", "walk-in drivers in W band over the landing; niche driver\nin the E band above the niche (walk-in side, accessible)"]]
    yy = table(S, 284, yy - 3, ["Tag", "ASSUMED position / function (not in the doc)"], rows, [12, 104], size=5.0, rowh=3.4,
               colors={0: lambda s: ASSUME})
    yy = legend(S, 284, yy - 3, [("spot", "Brass spot (arrow = aim)"), ("led", "LED strip (C1, L1/L2, LN1/LN2)"),
                                 ("over", "Fan sweep Ø1320"), ("assume", "Assumed item (orange)")], rowh=3.8)
    notes(S, 14, 56, "NOTES", [
        "1. Walk-in: 'lights on top' only — 7 spots on the batten (A2b 8). Batten axis moves 105 W to x −3.849 (passage centre). Spots S2–S7 on spurs 50 shorter: door plane → spot ≥ 45 (rule 40; VERIFY in model).",
        "2. Niche: LN1 jamb strips are the key light (≈ 45° from both sides, no brow / nose shadow); LN2 head strip is the fill. No bedroom ceiling spot added.",
        "3. Feeds to batten and spots drop in surface conduit inside the batten / band — no chasing of the RCC soffit. Niche cable runs down the S trimmer in P's SOLID zone.",
        "4. No point in P's pocket zone (y −7.5425…−6.5425). Switch / socket boxes only in P's solid zone or in the niche lining. Electrician to confirm circuits and RCD.",
    ], size=5.1, lh=2.6)
    title_block(S, 5, "Reflected ceiling + lighting / electrical", "1:25 @ A3")
    save(S, 5, "rcp_electrical", pdf)


# =================================================================== SHEET 6 — section through the niche + details
def sheet6(pdf):
    S = Sheet()
    # ---------------- Section B-B at y -8.30 looking north, h = x
    A = S.view((-5.40, -1.85, -0.40, 3.20), 25, (16, 108))
    cut(A, -5.35, -0.20, -1.90, 0.0, "slab", lw=0.8)
    cut(A, -5.35, H, -1.90, H + 0.15, "slab", lw=0.8)
    L(A, [-5.35, -1.90], [0, 0], lw=1.2)
    cut(A, -5.119, 0, XW, H, "rcc")
    # west run WC cut
    cut(A, JB, 0.10, JB + 0.018, HEAD, "cutj"); R(A, XW, 0.10, JB, HEAD, lw=0.3, fc="none", hatch="..")
    cut(A, JB, 0.10, JF, 0.122, "cutj"); R(A, JB, 0, JF - 0.05, 0.10, lw=0.4, fc="#e8d8c0")
    cut(A, JB, 2.078, JF, 2.10, "cutj"); cut(A, JF - 0.04, 2.04, JF, 2.10, "cutj")
    A.D.add_patch(Ellipse(((JB + JF) / 2, 1.98), 0.030, 0.015, fc="#c0a066", ec=K, lw=0.4, zorder=6))
    L(A, [JF - 0.03, JF - 0.03], [2.04, 2.07], lw=1.5, c="#c0a066")
    cut(A, JB, 2.40, JF, 2.422, "cutj"); cut(A, JB, 2.404, JB + 0.018, H, "cutj")
    cut(A, JF - 0.04, 2.404, JF, 2.815, "cutj"); cut(A, JF - 0.064, 2.404, JF - 0.044, 2.815, "cutj")
    cut(A, JF - 0.04, 2.815, JF, H, "cutj")
    R(A, -4.75, 0.22, -4.30, 1.96, lw=0.3, fc="none", ec="#999")
    # niche interior seen beyond (north lining face)
    R(A, NICHE_CLR[0], 0.0, PX1, 2.00, lw=0.3, fc="#f1e6d5", z=2.8)
    L(A, [PX1 - 0.03, PX1 - 0.03], [0.80, 1.90], lw=1.8, c="#c0a066", z=3.0)            # LN1 beyond
    # niche box back = EN panel (cut) down to the floor (flush teak kick strip, no plinth recess), mirror bonded
    cut(A, NBACK[0], 0.0, NBACK[1], 2.06, "cutj")
    R(A, NBACK[1], MIRROR_N[3], MIRROR_N[0], MIRROR_N[4], lw=0.5, fc="#dfe7ea", z=4.2)
    # box top / 2.10 shelf on EN, east band
    cut(A, NBACK[0], 2.06, EBK, 2.078, "cutj"); cut(A, EF, 2.078, EBK, 2.10, "cutj")
    L(A, [EF + 0.005, EF + 0.005], [2.06, 2.10], lw=1.5, c="#c0a066")
    cut(A, EBK - 0.018, 2.10, EBK, HEAD, "cutj")
    cut(A, EF, 2.40, EBK, 2.422, "cutj"); cut(A, EF, 2.404, EF + 0.04, 2.815, "cutj"); cut(A, EF + 0.044, 2.404, EF + 0.064, 2.815, "cutj")
    cut(A, EF, 2.815, EF + 0.04, H, "cutj")
    # top, ledge, drawer, head lining
    cut(A, NICHE_CLR[0], 0.73, PX1, 0.76, "cutj")
    cut(A, NICHE_CLR[0], 0.76, NICHE_CLR[0] + 0.04, 0.80, "cutj")
    cut(A, PX1 - 0.020, 0.652, PX1, 0.728, "cutj")
    R(A, -3.379, 0.665, PX1 - 0.020, 0.72, lw=0.4, fc="none")
    R(A, PX1 - 0.010, 0.68, PX1 + 0.006, 0.70, lw=0.3, fc="#c0a066")
    cut(A, NBACK[1], 2.000, PX1, 2.018, "cutj")
    L(A, [NBACK[1] + 0.02, PX1 - 0.02], [1.996, 1.996], lw=1.6, c="#c0a066", z=6)       # LN2
    # P above the niche: box header 2.06-2.12 then skins / studs to the slab
    R(A, PX0, 2.06, PX1, 2.12, lw=0.6, fc="#999999", z=4)
    cut(A, PX0, 2.12, PX1, H, "new")
    cut(A, PX1, 2.000, PX1 + 0.020, 2.065, "cutj")                                    # architrave head
    # stool tucked (dashed) + pulled out (solid) + seated envelope
    tx0, tx1 = STOOL_TUCK[0], STOOL_TUCK[1]
    R(A, tx0, 0.40, tx1, 0.45, lw=0.4, ls=(0, (2, 1)), fc="none", z=5)
    for xx in (tx0 + 0.02, tx1 - 0.05):
        R(A, xx, 0.0, xx + 0.03, 0.40, lw=0.3, ls=(0, (2, 1)), fc="none", z=5)
    ux0, ux1 = STOOL_USE[0], STOOL_USE[1]
    R(A, ux0, 0.40, ux1, 0.45, lw=0.5, fc="#a07850", z=5.2)
    R(A, ux0 + 0.02, 0.45, ux1 - 0.02, 0.49, lw=0.3, fc="#2b3a6b", z=5.2)
    for xx in (ux0 + 0.02, ux1 - 0.05):
        R(A, xx, 0.0, xx + 0.03, 0.40, lw=0.3, fc="#a07850", z=5.2)
    R(A, PX1, 0.0, STOOL_USE_ENV, 1.30, lw=0.5, ls=(0, (4, 2)), fc="none", ec="#7a5a20", z=5.3)
    # recommended low-back chair, tucked (dashed): seat 420-450, back on the room side, top 620 under the 650 apron
    cx0, cx1 = CHAIR_TUCK[0], CHAIR_TUCK[1]
    cd = dict(ls=(0, (2.5, 1.2)), fc="none", ec="#7a3a10", z=5.35)
    R(A, cx0, 0.42, cx1, 0.45, lw=0.55, **cd)
    R(A, cx0, 0.0, cx0 + 0.025, 0.42, lw=0.5, **cd)
    R(A, cx1 - 0.030, 0.0, cx1, CHAIR_BACK_TOP, lw=0.55, **cd)
    R(A, cx1 - 0.045, CHAIR_BACK_TOP - 0.08, cx1, CHAIR_BACK_TOP, lw=0.5, **cd)
    A.D.add_patch(Circle((-2.78, 1.19), 0.02, fc="#7a5a20", ec="none", zorder=6))
    L(A, [-2.78, MIRROR_N[0]], [1.19, 1.19], lw=0.5, ls=(0, (1, 1)), c="#7a5a20", z=6)
    # batten + S6 beyond
    cut(A, XAX - 0.045, 2.86, XAX + 0.045, H, "cutj")
    R(A, XAX - 0.031, 2.725, XAX + 0.031, 2.86, lw=0.5, fc="#c0a066")
    # bedroom: beam, rug, bed edge cut, nightstand W beyond
    cut(A, BEAMS[0] - BEAM_W / 2, BEAM_SOFF, BEAMS[0] + BEAM_W / 2, H, "cutj")
    R(A, PX1 + 0.02, 0, -1.90, 0.012, lw=0.4, fc="#c98a5a")
    R(A, BED[0], 0.25, -1.97, 0.64, lw=0.5, fc="#f6f1e7", hatch="....", z=4)
    # labels + dims
    txt(A, -5.25, 1.30, "ENSUITE", size=5.2, rot=90)
    txt(A, -3.849, 1.45, "PASSAGE\n800", size=6, weight="bold", bg=True)
    txt(A, (JB + JF) / 2, 1.10, "WC\nlong hang", size=5.2, bg=True)
    txt(A, -2.02, 1.70, "BEDROOM", size=6, weight="bold", bg=True)
    txt(A, -2.77, 1.48, "seated\nuser\n450", size=4.6, color="#7a5a20", bg=True)
    leader(A, (-3.10, 1.19), (-3.85, 0.95), "eye → mirror 640", size=4.8, color="#7a5a20")
    leader(A, (NBACK[0], 1.00), (-3.95, 0.30), "EN panel = box back\n(teak to walk-in)", size=4.8)
    leader(A, (MIRROR_N[0] - 0.004, 1.65), (-3.90, 1.90), "mirror 860 x 1100\non box back", size=4.8)
    leader(A, (PX0 + 0.05, 2.09), (-2.30, 2.55), "box header 2060–2120\nin P; P to slab", size=4.8)
    leader(A, (-3.20, 1.996), (-2.75, 2.25), "LN2 head strip", size=4.8)
    leader(A, (PX1 - 0.03, 1.10), (-2.40, 0.95), "LN1 jamb\nstrip (beyond)", size=4.6)
    leader(A, (-3.10, 0.745), (-2.40, 0.62), "top 730–760\n+ drawer 650–730", size=4.6)
    leader(A, (-3.18, 0.43), (-2.40, 0.30), "stool tucked\n(dashed)", size=4.6)
    leader(A, (CHAIR_TUCK[1] - 0.015, 0.60), (-2.40, 0.12), "CHAIR (rec.) tucked, back 620", size=4.4, color="#7a3a10")
    dim_chain(A, [-5.119, XW, JB, JF, EF, PX0, PX1, STOOL_USE_ENV, BED[0]], -0.30, "h", size=5.0,
              over={0: (0, 0), 1: (-1.5, -4.2), 2: (0, 0), 3: (0, 0), 4: (0, 0), 5: (0, -4.2), 6: (0, 0), 7: (0, 0)})
    dim_chain(A, [EF, PX1, BED[0]], 3.08, "h", size=5.0, fmt=lambda a, b: "450 niche" if abs(b - a) < 0.5 else "869 pull-out")
    dim_chain(A, [0, 0.10, 1.98, 2.10, HEAD, 2.815, 2.86, H], -5.30, "v", size=5.0,
              over={0: (0, 0), 2: (-1.6, 0), 3: (1.6, 0), 5: (-1.4, 0), 6: (1.4, 0)})
    dim_chain(A, [0, 0.45, 0.65, 0.76, 1.90, 2.00, 2.12, HEAD, H], -1.88, "v", size=4.8,
              over={0: (0, 0), 1: (0, 0), 2: (0, 0), 3: (0, 0), 4: (0, 0), 5: (0, 2.2), 7: (0, 0)})
    txt(A, -2.70, 0.56, "thigh 200", size=4.4, color="#7a5a20", bg=True)
    view_title(S, 16, 272, "B", "SECTION B–B through the dressing niche (y −8.30, looking north)",
               "1:25   (WC long hang | passage 800 | niche box EN + P | chair / stool pull-out | bed); eye / mirror on niche centre y −8.11, projected")
    # ---------------- Detail 1 — plan 1:5: pocket mouth / O1 jamb / EA start (as A2b, P 230 W)
    D = S.view((-3.54, -2.75, -6.69, -6.42), 5, (168, 186))
    cut(D, PX0, -6.69, PX0 + SKIN, POCK_MOUTH, "new", lw=0.7); cut(D, PX1 - SKIN, -6.69, PX1, POCK_MOUTH, "new", lw=0.7)
    for x0 in (PX0 + SKIN, PX1 - SKIN - 0.012):
        R(D, x0, POCK_MOUTH - 0.045, x0 + 0.012, POCK_MOUTH, lw=0.6, fc="#bbbbbb")
    R(D, (PX0 + PX1) / 2 - 0.0175, -6.69, (PX0 + PX1) / 2 + 0.0175, POCK_MOUTH, lw=0.6, fc="#d9c3a5")
    R(D, (PX0 + PX1) / 2 - 0.0175, POCK_MOUTH - 0.0001, (PX0 + PX1) / 2 + 0.0175, POCK_MOUTH + 0.012, lw=0.5, fc="#c0a066")
    for x0, x1 in ((PX0, PX0 + SKIN + 0.012), (PX1 - SKIN - 0.012, PX1)):
        R(D, x0, POCK_MOUTH, x1, POCK_MOUTH + LIN, lw=0.6, fc="#d9c3a5")
    R(D, (PX0 + PX1) / 2 - 0.0175, POCK_MOUTH + LIN + 0.002, (PX0 + PX1) / 2 + 0.0175, -6.42, lw=0.4, fc="none", ls=(0, (3, 1.5)))
    R(D, PX1, POCK_MOUTH - 0.05, PX1 + 0.020, POCK_MOUTH + LIN, lw=0.6, fc="#d9c3a5")
    cut(D, EF, -6.5645, EBK, POCK_MOUTH, "cutj")
    cut(D, EBK - 0.018, -6.69, EBK, -6.5645, "cutj")
    R(D, EF, -6.69, EF + 0.04, -6.5645, lw=0.5, fc="#e8d8c0")
    D.D.add_patch(Arc((EF + 0.022, POCK_MOUTH), 0.044, 0.044, theta1=0, theta2=180, lw=0.6, zorder=6))
    L(D, [PX1 + 0.002, PX1 + 0.002], [-6.69, POCK_MOUTH - 0.05], lw=0.4, c="#999")
    dim_chain(D, [EBK - 0.018, EBK, PX0, PX0 + SKIN, (PX0 + PX1) / 2 - 0.0175, (PX0 + PX1) / 2 + 0.0175, PX1 - SKIN, PX1], -6.47, "h",
              size=5.0, over={0: (0, 1.0), 1: (0, 3.8), 2: (0, 1.0), 3: (0, 3.8), 4: (0, 1.0), 5: (0, 3.8), 6: (0, 1.0)})
    dim_chain(D, [-6.5645, POCK_MOUTH, POCK_MOUTH + LIN], -3.43, "v", size=5.0, over={0: (0, 0), 1: (0, 0)})
    txt(D, -3.36, -6.63, "EA\n(drawers)", size=5.2, bg=True)
    leader(D, (EF + 0.022, POCK_MOUTH + 0.01), (-3.48, -6.44), "45 rounded teak nose", size=5.0)
    leader(D, (EBK - 0.009, -6.62), (-3.21, -6.66), "18 back, screw-removable\n(track access)", size=5.0, ha="center")
    leader(D, (PX1 - 0.009, -6.67), (-2.93, -6.675), "12.5 board + 6 ply skin (both faces)", size=5.0)
    leader(D, ((PX0 + PX1) / 2, -6.63), (-2.93, -6.635), "35 teak leaf stowed, 14 clear each side (63 cavity)", size=5.0)
    leader(D, (PX1 - SKIN - 0.006, POCK_MOUTH - 0.02), (-2.93, -6.555), "steel split stud (pocket mouth)", size=5.0)
    leader(D, (PX1 + 0.01, POCK_MOUTH - 0.03), (-2.93, -6.595), "architrave 65 x 20 (A), bedroom face", size=5.0)
    leader(D, (PX1 - 0.006, POCK_MOUTH + 0.008), (-2.93, -6.515), "15 teak liners → O1 899 clear (900 nom.)", size=5.0)
    leader(D, ((PX0 + PX1) / 2, POCK_MOUTH + 0.006), (-2.93, -6.475), "brass edge pull", size=5.0)
    txt(D, -3.06, -6.43, "O1 ↑ (to landing)", size=5.0, bg=True)
    vt(S, 168, 272, "1", "DETAIL 1 — plan: pocket mouth / run–P junction (as A2b, moved 230 W)", "1:5")
    # ---------------- Detail 2 — plan 1:5: niche north jamb vs pocket end stud (z 1.00)
    N = S.view((-3.50, -2.88, -7.73, -7.31), 5, (168, 92))
    # P skins north of the end stud (pocket) + leaf end
    cut(N, PX0, POCK_END, PX0 + SKIN, -7.31, "new", lw=0.7); cut(N, PX1 - SKIN, POCK_END, PX1, -7.31, "new", lw=0.7)
    R(N, (PX0 + PX1) / 2 - 0.0175, POCK_END + 0.012, (PX0 + PX1) / 2 + 0.0175, -7.31, lw=0.5, fc="#d9c3a5")
    R(N, PX0 + SKIN, POCK_STUD, PX1 - SKIN, POCK_END, lw=0.6, fc="#bbbbbb")                  # pocket end stud
    R(N, PX0 - 0.001, POCK_STUD, PX1 + 0.001, -7.31, lw=0.0, fc="none", hatch="////", ec="#b07a1a", z=6)
    # solid P between end stud and the north trimmer, trimmer
    cut(N, PX0, NICHE_TRIM[0][0], PX0 + SKIN, POCK_STUD, "new", lw=0.7); cut(N, PX1 - SKIN, NICHE_TRIM[0][0], PX1, POCK_STUD, "new", lw=0.7)
    R(N, PX0 + SKIN, NICHE_TRIM[0][0], PX1 - SKIN, POCK_STUD, lw=0.3, fc="#eeeeee", hatch="..")
    R(N, PX0, NICHE_TRIM[0][1], PX1, NICHE_TRIM[0][0], lw=0.6, fc="#bbbbbb")
    # lining 18 (from box back to P bedroom face), box back, EN north panel, EB
    cut(N, NBACK[1], NICHE_CLR[3], PX1, NICHE_BOX[3], "cutj")
    cut(N, NBACK[0], -7.73, NBACK[1], NICHE_BOX[3], "cutj")
    cut(N, EF, NICHE_BOX[3], EBK, -7.6205, "cutj")
    R(N, EF, -7.6205, EBK - 0.018, -7.31, lw=0.5, fc=JOINC)
    R(N, EF + 0.01, -7.6205, EBK - 0.03, -7.31, lw=0.0, fc="none", hatch="xx", ec="#bbb")
    cut(N, EBK - 0.018, -7.6205, EBK, -7.31, "cutj")
    # mirror, top seen below, LN1 groove
    R(N, NBACK[1], -7.73, MIRROR_N[0], MIRROR_N[2], lw=0.4, fc="#dfe7ea")
    R(N, MIRROR_N[0], -7.73, PX1, NICHE_CLR[3], lw=0.4, fc="#efe2cf", z=3.8)
    R(N, PX1 - 0.035, NICHE_CLR[3] - 0.002, PX1 - 0.025, NICHE_CLR[3] + 0.006, lw=0.4, fc="#c0a066", z=6)
    # architrave + brass fillet, S1 north pack folded open on P face
    R(N, PX1, ARCHI[0][1], PX1 + 0.020, ARCHI[0][0], lw=0.6, fc="#d9c3a5", z=6)
    R(N, PX1, NICHE_CLR[3] - 0.0, PX1 + 0.020, NICHE_CLR[3] + 0.008, lw=0.4, fc="#c0a066", z=6.1)
    R(N, PX1 + 0.020, SHUT_N[0], PX1 + 0.064, SHUT_N[1], lw=0.5, ls=(0, (3, 1.5)), fc="none", ec="#6b4423", z=6)
    N.D.add_patch(Circle((PX1 + 0.022, SHUT_N[0]), 0.004, fc="#c0a066", ec=K, lw=0.3, zorder=7))
    dim_chain(N, [NICHE_CLR[3], NICHE_BOX[3], NICHE_TRIM[0][0], POCK_STUD, POCK_END], -2.91, "v", size=5.0,
              over={0: (0, 0), 1: (0, 0), 2: (0, 0), 3: (0, 0)})
    dim_chain(N, [EF, NBACK[1], MIRROR_N[0], PX0, PX1], -7.70, "h", size=5.0, over={0: (0, 2.4), 1: (0, 0), 2: (0, 0)})
    leader(N, ((PX0 + PX1) / 2, POCK_END + 0.01), (-3.30, -7.38), "pocket end stud — POCKET ZONE\nstarts (hatched): no fixings", size=4.8)
    leader(N, ((PX0 + PX1) / 2, -7.57), (-3.30, -7.47), "infill 50 + trimmer 50 = 100 solid P", size=4.8)
    leader(N, ((PX0 + PX1) / 2, -7.62), (-3.30, -7.545), "N trimmer (steel stud)", size=4.8)
    leader(N, (-3.25, NICHE_CLR[3] + 0.009), (-3.47, -7.64), "18 teak lining", size=4.6)
    leader(N, (PX1 - 0.03, NICHE_CLR[3] + 0.002), (-3.18, -7.70), "LN1 groove 10 x 6", size=4.6)
    leader(N, (PX1 + 0.042, -7.40), (-2.90, -7.34), "S1 N pack open\n(rests, no fixing)", size=4.4, ha="right")
    txt(N, -3.30, -7.33, "EB (shoes)", size=4.8, bg=True)
    vt(S, 168, 88, "2", "DETAIL 2 — plan: niche N jamb / pocket end stud", "1:5 (z 1.00)")
    notes(S, 300, 176, "NOTES", [
        "1. NICHE = the A2d-only exception to 'no new",
        "   recesses': a framed opening in the NEW P",
        "   (steel-stud trimmers y −7.5925…−7.6425 /",
        "   −8.5785…−8.6285; box header 2060–2120",
        "   carries ≈ 0.8 m of board P above). Nothing",
        "   cut into existing masonry / RCC.",
        "2. 100 solid P + 18 lining between the pocket",
        "   zone and the niche (118). Confirm the pocket",
        "   kit's end-stud position before framing.",
        "3. Box: 18 ply back (teak to the walk-in =",
        "   EN), 18 teak linings + head, top 30 housed",
        "   into the linings (no legs), 2 drawers 380",
        "   deep, mirror 6 + 2 bonded to the back.",
        "4. Pocket head build-up unchanged from A2b",
        "   (A2b-06 Detail 2; frame maker's data).",
        "5. Section B–B: chair (rec., dashed) / stool",
        "   tucked 20 inside the front; pulled out ≈ 250",
        "   in use; cut y −8.30 (clear of the WB/WC",
        "   panel and the drawer muntin); seated",
        "   envelope 450 → bed posts 419 (blocks the",
        "   W nightstand while in use only).",
        "6. (A) = assumed: architrave size, band build-",
        "   up, trimmer / header sizes, plate positions.",
    ], size=5.1, lh=2.6)
    title_block(S, 6, "Section B–B + niche / pocket details", "1:25 / 1:5 @ A3")
    scale_bar(S, 16, 100, 25, 1, 0.25, label="SCALE 1:25 (section)")
    scale_bar(S, 300, 66, 5, 0.2, 0.05, label="SCALE 1:5 (details)")
    save(S, 6, "sections_details", pdf)


if __name__ == "__main__":
    with PdfPages(os.path.join(HERE, "master_suite_A2d.pdf")) as pdf:
        for f in (sheet1, sheet2, sheet3, sheet4, sheet5, sheet6):
            f(pdf)
        d = pdf.infodict()
        d["Title"] = "Apartment 13C — master suite option A2d — feasibility drawings"
        d["Subject"] = "Not for construction until site checks"
    print("ok")
