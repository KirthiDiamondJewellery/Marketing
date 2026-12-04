#!/usr/bin/env python3
"""Master walk-in wardrobe feasibility drawings (A3 landscape, true scale).
World units: Blender metres (x east, y north). Geometry from plan.json walls,
v5.blend partitions and WD-04 (working drawing) where noted."""
import json, math, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, Arc, FancyBboxPatch, Circle
from matplotlib.backends.backend_pdf import PdfPages

SP = "/tmp/claude-0/-home-user-Kirthi/faf36dbd-5653-5766-9b53-830c112cca9f/scratchpad"
OUT = SP + "/v8/wardrobe"
PLAN = json.load(open(SP + "/out/plan.json"))
WALLS = PLAN["walls"]
H = PLAN["H"]

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["hatch.linewidth"] = 0.35
PT = 0.3528  # mm per point
A3 = (420, 297)
DATE = "2026-12-04"
TITLE = "Apartment 13C — Master walk-in wardrobe feasibility"

K = "black"
COL = {"A": "#1f4e9e", "B": "#b02a1a", "C": "#1d7a3a"}


class Sheet:
    def __init__(self, view, scale, origin):
        """view=(x0,x1,y0,y1) metres, origin=(left,bottom) mm on paper."""
        self.fig = plt.figure(figsize=(A3[0] / 25.4, A3[1] / 25.4))
        self.P = self.fig.add_axes([0, 0, 1, 1])
        self.P.set_xlim(0, A3[0]); self.P.set_ylim(0, A3[1]); self.P.axis("off")
        x0, x1, y0, y1 = view
        self.scale = scale
        wmm = (x1 - x0) * 1000 / scale
        hmm = (y1 - y0) * 1000 / scale
        self.box = (origin[0], origin[1], wmm, hmm)
        self.D = self.fig.add_axes([origin[0] / A3[0], origin[1] / A3[1], wmm / A3[0], hmm / A3[1]])
        self.D.set_xlim(x0, x1); self.D.set_ylim(y0, y1); self.D.axis("off")
        self.D.set_zorder(2)
        self.m = scale / 1000.0  # metres per paper mm
        # frame
        self.P.add_patch(Rectangle((10, 10), 400, 277, fill=False, lw=1.0, ec=K))

    def w2p(self, x, y):
        x0, x1 = self.D.get_xlim(); y0, y1 = self.D.get_ylim()
        return (self.box[0] + (x - x0) * 1000 / self.scale, self.box[1] + (y - y0) * 1000 / self.scale)


# ---------------------------------------------------------------- primitives
def wall(S, rect, kind="part", openings=(), axis=None, z=3):
    """rect=[x0,y0,x1,y1]; kind struct|part|new|demo|v5. openings: dicts
    {t:'door'|'win'|'arch'|'open', a, b, hinge (coord along axis), swing (+1/-1 perpendicular)}"""
    x0, y0, x1, y1 = rect
    if axis is None:
        axis = "x" if (x1 - x0) >= (y1 - y0) else "y"
    lo, hi = (x0, x1) if axis == "x" else (y0, y1)
    cuts = sorted([(min(o["a"], o["b"]), max(o["a"], o["b"])) for o in openings])
    pieces, cur = [], lo
    for a, b in cuts:
        if a > cur: pieces.append((cur, a))
        cur = max(cur, b)
    if cur < hi: pieces.append((cur, hi))
    for a, b in pieces:
        r = (a, y0, b - a, y1 - y0) if axis == "x" else (x0, a, x1 - x0, b - a)
        if kind == "struct":
            S.D.add_patch(Rectangle(r[:2], r[2], r[3], fc="white", ec=K, lw=0.9, hatch="////", zorder=z))
        elif kind == "part":
            S.D.add_patch(Rectangle(r[:2], r[2], r[3], fc="#b8b8b8", ec=K, lw=0.7, zorder=z))
        elif kind == "v5":
            S.D.add_patch(Rectangle(r[:2], r[2], r[3], fc="#dcdcdc", ec=K, lw=0.6, zorder=z))
        elif kind == "new":
            S.D.add_patch(Rectangle(r[:2], r[2], r[3], fc="#202020", ec=K, lw=0.7, zorder=z))
        elif kind == "demo":
            S.D.add_patch(Rectangle(r[:2], r[2], r[3], fill=False, ec=K, lw=0.6, ls=(0, (3, 2)), zorder=z))
        elif kind == "wd":  # per working drawing only
            S.D.add_patch(Rectangle(r[:2], r[2], r[3], fc="white", ec=K, lw=0.6, hatch="\\\\\\\\", ls=(0, (4, 1.5)), zorder=z))
    for o in openings:
        a, b = min(o["a"], o["b"]), max(o["a"], o["b"])
        c0, c1 = (y0, y1) if axis == "x" else (x0, x1)
        t = o["t"]
        if t == "win":
            if axis == "x":
                S.D.add_patch(Rectangle((a, c0), b - a, c1 - c0, fc="white", ec=K, lw=0.5, zorder=z))
                S.D.plot([a, b], [(c0 + c1) / 2] * 2, color=K, lw=0.5, zorder=z)
                S.D.plot([a, b], [(c0 + c1) / 2 + 0.012] * 2, color=K, lw=0.3, zorder=z)
            else:
                S.D.add_patch(Rectangle((c0, a), c1 - c0, b - a, fc="white", ec=K, lw=0.5, zorder=z))
                S.D.plot([(c0 + c1) / 2] * 2, [a, b], color=K, lw=0.5, zorder=z)
                S.D.plot([(c0 + c1) / 2 + 0.012] * 2, [a, b], color=K, lw=0.3, zorder=z)
        elif t == "slide":
            if axis == "y":
                cm = (c0 + c1) / 2
                mid = (a + b) / 2
                S.D.plot([cm - 0.02] * 2, [a, mid + 0.05], color=K, lw=0.8, zorder=z)
                S.D.plot([cm + 0.02] * 2, [mid - 0.05, b], color=K, lw=0.8, zorder=z)
                S.D.plot([c0, c1], [a, a], color=K, lw=0.5, zorder=z); S.D.plot([c0, c1], [b, b], color=K, lw=0.5, zorder=z)
        elif t in ("arch", "open"):
            ls = (0, (4, 2))
            if axis == "x":
                S.D.plot([a, b], [c0, c0], color=K, lw=0.4, ls=ls, zorder=z)
                S.D.plot([a, b], [c1, c1], color=K, lw=0.4, ls=ls, zorder=z)
            else:
                S.D.plot([c0, c0], [a, b], color=K, lw=0.4, ls=ls, zorder=z)
                S.D.plot([c1, c1], [a, b], color=K, lw=0.4, ls=ls, zorder=z)
        elif t == "door":
            door(S, axis, a, b, c0, c1, o["hinge"], o["swing"], z)


def door(S, axis, a, b, c0, c1, hinge, swing, z=4):
    w = b - a
    other = b if abs(hinge - a) < 1e-6 else a
    face = c1 if swing > 0 else c0
    if axis == "x":
        hx, hy = hinge, face
        lx, ly = hinge, face + swing * w
        ox, oy = other, face
    else:
        hx, hy = face, hinge
        lx, ly = face + swing * w, hinge
        ox, oy = face, other
    S.D.plot([hx, lx], [hy, ly], color=K, lw=1.0, zorder=z)
    a1 = math.degrees(math.atan2(ly - hy, lx - hx))
    a2 = math.degrees(math.atan2(oy - hy, ox - hx))
    lo_, hi_ = sorted([a1, a2])
    if hi_ - lo_ > 180: lo_, hi_ = hi_, lo_ + 360
    S.D.add_patch(Arc((hx, hy), 2 * w, 2 * w, theta1=lo_, theta2=hi_, color=K, lw=0.4, ls=(0, (3, 1.5)), zorder=z))
    # jamb lines
    if axis == "x":
        for p in (a, b): S.D.plot([p, p], [c0, c1], color=K, lw=0.5, zorder=z)
    else:
        for p in (a, b): S.D.plot([c0, c1], [p, p], color=K, lw=0.5, zorder=z)


def txt(S, x, y, s, size=7, ha="center", va="center", rot=0, weight="normal", color=K, style="normal", z=8, bg=False, ax=None):
    ax = ax or S.D
    kw = {}
    if bg:
        kw["bbox"] = dict(fc="white", ec="none", pad=0.6)
    ax.text(x, y, s, fontsize=size, ha=ha, va=va, rotation=rot, fontweight=weight, color=color,
            style=style, zorder=z, **kw)


def tw(s, size):  # approx text width in mm
    return len(s) * size * 0.56 * PT


def dim_chain(S, pts, at, axis="h", ref=None, size=6.3, over=None, color=K, z=6):
    """Chained dimension. axis 'h': pts are x values, dim line at y=at; ref = y where extension starts.
    axis 'v': pts are y values, dim line at x=at. over: {i: (dx_mm, dy_mm)} text offsets."""
    over = over or {}
    m = S.m
    tick = 1.2 * m
    lw = 0.35
    pts = list(pts)
    for p in pts:
        if ref is not None:
            if axis == "h":
                sgn = 1 if at > ref else -1
                S.D.plot([p, p], [ref + sgn * 0.8 * m, at + sgn * 1.5 * m], color=color, lw=0.3, zorder=z)
            else:
                sgn = 1 if at > ref else -1
                S.D.plot([ref + sgn * 0.8 * m, at + sgn * 1.5 * m], [p, p], color=color, lw=0.3, zorder=z)
        if axis == "h":
            S.D.plot([p - tick, p + tick], [at - tick, at + tick], color=color, lw=0.9, zorder=z)
        else:
            S.D.plot([at - tick, at + tick], [p - tick, p + tick], color=color, lw=0.9, zorder=z)
    if axis == "h":
        S.D.plot([min(pts) - 1.5 * m, max(pts) + 1.5 * m], [at, at], color=color, lw=lw, zorder=z)
    else:
        S.D.plot([at, at], [min(pts) - 1.5 * m, max(pts) + 1.5 * m], color=color, lw=lw, zorder=z)
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        v = abs(b - a) * 1000
        s = f"{v:.0f}"
        dx, dy = over.get(i, (0, 0))
        if dx == "skip": continue
        fits = tw(s, size) + 1.0 < abs(b - a) / m
        if not fits and i not in over:
            dy = 2.6  # stagger above
        if axis == "h":
            S.D.text((a + b) / 2 + dx * m, at + (0.7 + dy) * m, s, fontsize=size, ha="center", va="bottom", zorder=z + 1,
                     color=color, bbox=dict(fc="white", ec="none", pad=0.2))
        else:
            S.D.text(at - (0.7 + dy) * m, (a + b) / 2 + dx * m, s, fontsize=size, ha="right", va="center", rotation=90,
                     rotation_mode="anchor" if False else "default", zorder=z + 1, color=color,
                     bbox=dict(fc="white", ec="none", pad=0.2))


def unit(S, r, kind, tag=None, tagsize=6, rot=None, z=5):
    """Joinery in plan. r=[x0,y0,x1,y1]. kind: hang|dhang|long|drawer|shelf|shoe|tall|bench|n1"""
    x0, y0, x1, y1 = r
    w, h = x1 - x0, y1 - y0
    hatch = {"drawer": "////", "shelf": "....", "shoe": "xxx", "tall": "////", "bench": None, "saree": "|||"}.get(kind)
    S.D.add_patch(Rectangle((x0, y0), w, h, fc="white", ec=K, lw=0.7, hatch=hatch, zorder=z))
    if kind in ("hang", "dhang", "long"):
        vert = h > w
        if vert:
            xc = (x0 + x1) / 2
            S.D.plot([xc, xc], [y0 + 0.03, y1 - 0.03], color=K, lw=0.6, ls="-.", zorder=z + 1)
            if kind == "dhang":
                S.D.plot([xc + 0.03, xc + 0.03], [y0 + 0.03, y1 - 0.03], color=K, lw=0.4, ls="-.", zorder=z + 1)
            n = int(h / 0.09)
            for i in range(1, n):
                yy = y0 + i * h / n
                S.D.plot([x0 + 0.06, x1 - 0.06], [yy + 0.012, yy - 0.012], color="#555", lw=0.3, zorder=z + 1)
        else:
            yc = (y0 + y1) / 2
            S.D.plot([x0 + 0.03, x1 - 0.03], [yc, yc], color=K, lw=0.6, ls="-.", zorder=z + 1)
            if kind == "dhang":
                S.D.plot([x0 + 0.03, x1 - 0.03], [yc + 0.03, yc + 0.03], color=K, lw=0.4, ls="-.", zorder=z + 1)
            n = int(w / 0.09)
            for i in range(1, n):
                xx = x0 + i * w / n
                S.D.plot([xx + 0.012, xx - 0.012], [y0 + 0.06, y1 - 0.06], color="#555", lw=0.3, zorder=z + 1)
    if tag:
        if rot is None: rot = 90 if h > w * 1.3 else 0
        S.D.text((x0 + x1) / 2, (y0 + y1) / 2, tag, fontsize=tagsize, ha="center", va="center", rotation=rot,
                 zorder=z + 3, bbox=dict(fc="white", ec=K, lw=0.4, pad=0.5, boxstyle="round,pad=0.25"))


def leader(S, xy, xytext, s, size=6, ha="left", z=9):
    S.D.annotate(s, xy=xy, xytext=xytext, fontsize=size, ha=ha, va="center", zorder=z,
                 arrowprops=dict(arrowstyle="-", lw=0.4, color=K, shrinkA=0, shrinkB=0),
                 bbox=dict(fc="white", ec="none", pad=0.3))


def hatch_zone(S, r, label=None, size=6, ls=(0, (2, 2)), rot=0):
    x0, y0, x1, y1 = r
    S.D.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec="#444", lw=0.4, ls=ls, zorder=4))
    if label:
        txt(S, (x0 + x1) / 2, (y0 + y1) / 2, label, size=size, rot=rot, color="#333", style="italic", bg=True)


def outline(S, pts, color, ls, lw=1.6, label=None, lpos=None, z=5.5):
    S.D.add_patch(Polygon(pts, closed=True, fill=False, ec=color, lw=lw, ls=ls, zorder=z))
    if label:
        S.D.text(lpos[0], lpos[1], label, fontsize=9, fontweight="bold", color="white", ha="center", va="center", zorder=z + 2,
                 bbox=dict(boxstyle="circle,pad=0.25", fc=color, ec=color))


def room(S, x, y, name, sub=None, size=8.5):
    S.D.text(x, y, name, fontsize=size, fontweight="bold", ha="center", va="bottom", zorder=8,
             bbox=dict(fc="white", ec="none", pad=0.3))
    if sub:
        S.D.text(x, y - 0.6 * S.m, sub, fontsize=size - 2, ha="center", va="top", zorder=8,
                 bbox=dict(fc="white", ec="none", pad=0.3))


def bed(S, r, head="N", z=4):
    x0, y0, x1, y1 = r
    S.D.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="white", ec=K, lw=0.6, zorder=z))
    i = 0.06
    S.D.add_patch(Rectangle((x0 + i, y0 + i), x1 - x0 - 2 * i, y1 - y0 - 2 * i, fill=False, ec="#666", lw=0.3, zorder=z))
    if head == "N":
        for px in ((x0 + 0.12, (x0 + x1) / 2 - 0.05), ((x0 + x1) / 2 + 0.05, x1 - 0.12)):
            S.D.add_patch(FancyBboxPatch((px[0], y1 - 0.42), px[1] - px[0], 0.28, boxstyle="round,pad=0.0,rounding_size=0.05",
                                         fc="white", ec="#555", lw=0.35, zorder=z + 0.5))
        S.D.plot([x0, x1], [y1 - 0.75, y1 - 0.95], color="#777", lw=0.3, zorder=z)
    elif head == "W":
        for py in ((y0 + 0.12, (y0 + y1) / 2 - 0.05), ((y0 + y1) / 2 + 0.05, y1 - 0.12)):
            S.D.add_patch(FancyBboxPatch((x0 + 0.14, py[0]), 0.28, py[1] - py[0], boxstyle="round,pad=0.0,rounding_size=0.05",
                                         fc="white", ec="#555", lw=0.35, zorder=z + 0.5))
        S.D.plot([x0 + 0.75, x0 + 0.95], [y0, y1], color="#777", lw=0.3, zorder=z)


def box(S, r, label=None, z=4, size=5.5):
    x0, y0, x1, y1 = r
    S.D.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="white", ec=K, lw=0.5, zorder=z))
    S.D.plot([x0, x1], [y0, y1], color="#888", lw=0.25, zorder=z); S.D.plot([x0, x1], [y1, y0], color="#888", lw=0.25, zorder=z)
    if label: txt(S, (x0 + x1) / 2, (y0 + y1) / 2, label, size=size, bg=True)


# ------------------------------------------------------------- paper furniture
def title_block(S, sheet_name, scale_txt, no, of=4):
    P = S.P
    x0, y0, w, h = 262, 10, 148, 46
    P.add_patch(Rectangle((x0, y0), w, h, fill=False, lw=1.0, ec=K))
    P.plot([x0, x0 + w], [y0 + 32, y0 + 32], color=K, lw=0.5)
    P.plot([x0, x0 + w], [y0 + 20, y0 + 20], color=K, lw=0.5)
    P.plot([x0, x0 + w], [y0 + 9, y0 + 9], color=K, lw=0.5)
    P.plot([x0 + 50, x0 + 50], [y0, y0 + 20], color=K, lw=0.5)
    P.plot([x0 + 100, x0 + 100], [y0, y0 + 20], color=K, lw=0.5)
    P.text(x0 + 3, y0 + 39, TITLE, fontsize=10.5, fontweight="bold", va="center")
    P.text(x0 + 3, y0 + 34.3, "Feasibility study — not for construction. Verify all dimensions on site.", fontsize=6, va="center", color="#333")
    P.text(x0 + 3, y0 + 26, sheet_name, fontsize=9.5, fontweight="bold", va="center")
    for i, (k, v) in enumerate((("SCALE", scale_txt), ("DATE", DATE), ("SHEET", f"{no} of {of}"))):
        P.text(x0 + 2 + 50 * i, y0 + 17.5, k, fontsize=5.5, color="#444", va="center")
        P.text(x0 + 2 + 50 * i, y0 + 12.5, v, fontsize=8.5, fontweight="bold", va="center")
    P.text(x0 + 3, y0 + 4.5, "Units: millimetres. Plan geometry: plan.json (1 px = 10 mm), v5 scene, WD-04 working drawing.",
           fontsize=5.6, va="center")


def north_arrow(S, x, y, r=7):
    P = S.P
    P.add_patch(Circle((x, y), r, fill=False, lw=0.7, ec=K))
    P.add_patch(Polygon([(x, y + r * 0.95), (x - r * 0.35, y - r * 0.6), (x, y - r * 0.3)], closed=True, fc=K, ec=K, lw=0.5))
    P.add_patch(Polygon([(x, y + r * 0.95), (x + r * 0.35, y - r * 0.6), (x, y - r * 0.3)], closed=True, fc="white", ec=K, lw=0.5))
    P.text(x, y + r + 2.2, "N", fontsize=10, fontweight="bold", ha="center", va="center")


def scale_bar(S, x, y, metres=5, step=1):
    P = S.P
    unit_mm = 1000 / S.scale
    for i in range(int(metres / step)):
        P.add_patch(Rectangle((x + i * step * unit_mm, y), step * unit_mm, 1.6, fc=K if i % 2 == 0 else "white", ec=K, lw=0.5))
        P.text(x + i * step * unit_mm, y - 1.2, f"{int(i * step * 1000)}", fontsize=5.5, ha="center", va="top")
    P.text(x + metres * unit_mm, y - 1.2, f"{int(metres * 1000)} mm", fontsize=5.5, ha="center", va="top")
    P.text(x, y + 3.2, f"SCALE 1:{S.scale} @ A3", fontsize=6.5, fontweight="bold", va="bottom")


def legend(S, x, y, items, title="LEGEND", w=62, rowh=5.2):
    P = S.P
    P.text(x, y, title, fontsize=7.5, fontweight="bold", va="top")
    yy = y - 6
    for kind, lab in items:
        sx, sy, sw, sh = x, yy - 1.6, 9, 3.2
        if kind == "struct":
            P.add_patch(Rectangle((sx, sy), sw, sh, fc="white", ec=K, lw=0.8, hatch="////"))
        elif kind == "part":
            P.add_patch(Rectangle((sx, sy), sw, sh, fc="#b8b8b8", ec=K, lw=0.6))
        elif kind == "v5":
            P.add_patch(Rectangle((sx, sy), sw, sh, fc="#dcdcdc", ec=K, lw=0.5))
        elif kind == "new":
            P.add_patch(Rectangle((sx, sy), sw, sh, fc="#202020", ec=K, lw=0.6))
        elif kind == "demo":
            P.add_patch(Rectangle((sx, sy), sw, sh, fill=False, ec=K, lw=0.6, ls=(0, (3, 2))))
        elif kind == "wd":
            P.add_patch(Rectangle((sx, sy), sw, sh, fc="white", ec=K, lw=0.5, hatch="\\\\\\\\", ls=(0, (4, 1.5))))
        elif kind == "win":
            P.add_patch(Rectangle((sx, sy + 0.8), sw, 1.6, fc="white", ec=K, lw=0.5)); P.plot([sx, sx + sw], [yy, yy], color=K, lw=0.5)
        elif kind == "door":
            P.plot([sx + 1, sx + 1], [sy - 0.5, sy + sh + 0.6], color=K, lw=1.0)
            P.add_patch(Arc((sx + 1, sy - 0.5), 2 * (sh + 1.1), 2 * (sh + 1.1), theta1=0, theta2=90, lw=0.4, ls=(0, (3, 1.5))))
        elif kind == "arch":
            P.plot([sx, sx + sw], [sy, sy], color=K, lw=0.4, ls=(0, (4, 2))); P.plot([sx, sx + sw], [sy + sh, sy + sh], color=K, lw=0.4, ls=(0, (4, 2)))
        elif kind in ("hang", "dhang"):
            P.add_patch(Rectangle((sx, sy), sw, sh, fc="white", ec=K, lw=0.6))
            P.plot([sx + 0.5, sx + sw - 0.5], [yy, yy], color=K, lw=0.6, ls="-.")
            if kind == "dhang": P.plot([sx + 0.5, sx + sw - 0.5], [yy + 0.7, yy + 0.7], color=K, lw=0.4, ls="-.")
        elif kind in ("drawer", "shelf", "shoe", "saree"):
            h = {"drawer": "////", "shelf": "....", "shoe": "xxx", "saree": "|||"}[kind]
            P.add_patch(Rectangle((sx, sy), sw, sh, fc="white", ec=K, lw=0.6, hatch=h))
        elif kind == "zone":
            P.add_patch(Rectangle((sx, sy), sw, sh, fill=False, ec="#444", lw=0.4, ls=(0, (2, 2))))
        elif kind == "mirror":
            P.plot([sx, sx + sw], [yy, yy], color=K, lw=2.0)
        elif kind in ("A", "B", "C"):
            ls = {"A": "-", "B": (0, (6, 2)), "C": (0, (1.5, 1.2))}[kind]
            P.plot([sx, sx + sw], [yy, yy], color=COL[kind], lw=1.8, ls=ls)
        elif kind == "furn":
            P.add_patch(Rectangle((sx, sy), sw, sh, fc="white", ec=K, lw=0.5)); P.plot([sx, sx + sw], [sy, sy + sh], color="#888", lw=0.25)
        P.text(x + 12, yy, lab, fontsize=6, va="center")
        yy -= rowh
    return yy


def verdict(S, x, y, w, h, verdict_txt, color, reasons):
    P = S.P
    P.add_patch(Rectangle((x, y), w, h, fill=False, lw=1.0, ec=K))
    P.text(x + 2.5, y + h - 3.5, "FEASIBILITY VERDICT", fontsize=7, fontweight="bold", va="center")
    P.add_patch(Rectangle((x + 2.5, y + h - 13.5), w - 5, 7.5, fc=color, ec=K, lw=0.6))
    P.text(x + w / 2, y + h - 9.75, verdict_txt, fontsize=11, fontweight="bold", ha="center", va="center", color="white")
    yy = y + h - 17.5
    for r in reasons:
        mark, s = r
        P.text(x + 3, yy, mark, fontsize=6.2, fontweight="bold", va="top", color={"+": "#1d7a3a", "-": "#b02a1a", "!": "#9a6a00"}[mark])
        P.text(x + 7, yy, s, fontsize=6.2, va="top", linespacing=1.15)
        yy -= 3.4 * (s.count("\n") + 1) + 0.6


def notes(S, x, y, title, lines, size=6.2, lh=3.35):
    P = S.P
    P.text(x, y, title, fontsize=7.5, fontweight="bold", va="top")
    yy = y - 5
    for s in lines:
        P.text(x, yy, s, fontsize=size, va="top", linespacing=1.15)
        yy -= lh * (s.count("\n") + 1) + 0.5
    return yy


def table(S, x, y, cols, rows, widths, size=6, rowh=4.2, head=True):
    P = S.P
    tw_ = sum(widths)
    yy = y
    allrows = ([cols] if head else []) + rows
    for ri, row in enumerate(allrows):
        nlines = max(str(c).count("\n") + 1 for c in row)
        rh = rowh + (nlines - 1) * 2.6
        if ri == 0 and head:
            P.add_patch(Rectangle((x, yy - rh), tw_, rh, fc="#e6e6e6", ec=K, lw=0.5))
        else:
            P.add_patch(Rectangle((x, yy - rh), tw_, rh, fill=False, ec=K, lw=0.35))
        xx = x
        for ci, c in enumerate(row):
            P.text(xx + 1.2, yy - rh / 2, str(c), fontsize=size, va="center",
                   fontweight="bold" if (ri == 0 and head) or ci == 0 else "normal", linespacing=1.05)
            xx += widths[ci]
        yy -= rh
    xx = x
    for wdt in widths[:-1]:
        xx += wdt
        P.plot([xx, xx], [y, yy], color=K, lw=0.35)
    return yy


# ------------------------------------------------------------- base geometry
W2 = (-4.219, -3.619)           # WD-04 window, 600 wide, sill 300, head 2400
MAINWIN = (-3.5255, 0.6086)     # plan.json wall 22
D1 = (-6.3625, -5.6625)         # plan.json wall 19 door
ENTRY = (0.1014, 0.9767)        # plan.json wall 18 door
FD1 = (-8.9625, -6.9625)        # plan.json wall 23 slider


def base_shell(S, south_w2=True, bath_wall=True, bath_wall_kind="struct", d1=True, family=True, bath=True, rcc="wd", d1_out=False):
    # north wall 18 (10 cm partition) - master/family/bed2
    wall(S, WALLS[18]["rect"], "part", [dict(t="door", a=ENTRY[0], b=ENTRY[1], hinge=ENTRY[1], swing=-1)], axis="x")
    # family west wall 17 and east wall 24 (parts)
    if family:
        wall(S, WALLS[17]["rect"], "part", axis="y")
        wall(S, WALLS[24]["rect"], "struct", [dict(t="slide", a=-5.2616, b=-0.8125)], axis="y")
    # 19 bath wall
    if bath_wall:
        wall(S, WALLS[19]["rect"], bath_wall_kind,
             ([dict(t="door", a=D1[0], b=D1[1], hinge=D1[1], swing=1)] if d1_out else [dict(t="door", a=D1[0], b=D1[1], hinge=D1[0], swing=-1)]) if d1 else [], axis="y")
    if bath:
        wall(S, WALLS[20]["rect"], "struct", [dict(t="win", a=-7.7873, b=-6.9708)], axis="x")
        wall(S, WALLS[1]["rect"], "struct", axis="y")  # west external (long; clipped by view)
    wall(S, WALLS[21]["rect"], "struct", axis="y")
    ops = [dict(t="win", a=MAINWIN[0], b=MAINWIN[1])]
    if south_w2: ops.append(dict(t="win", a=W2[0], b=W2[1]))
    wall(S, WALLS[22]["rect"], "struct", ops, axis="x")
    wall(S, WALLS[23]["rect"], "struct", [dict(t="slide", a=FD1[0], b=FD1[1])], axis="y")
    # outside: shaft + ledge per WD-04 (approx.)
    sx0, sx1 = -5.03, -4.24
    S.D.add_patch(Rectangle((sx0, -9.97), sx1 - sx0, 0.6075, fc="white", ec=K, lw=0.5, zorder=3))
    S.D.plot([sx0 + 0.11, sx1 - 0.11], [-9.86, -9.3625], color="#666", lw=0.3, zorder=3)
    S.D.plot([sx0 + 0.11, sx1 - 0.11], [-9.3625, -9.86], color="#666", lw=0.3, zorder=3)
    S.D.add_patch(Rectangle((sx0 + 0.11, -9.86), sx1 - sx0 - 0.22, 0.4975, fill=False, ec=K, lw=0.4, zorder=3))
    lx0, lx1 = -3.62, 0.74
    S.D.add_patch(Rectangle((lx0, -9.97), lx1 - lx0, 0.6075, fc="white", ec=K, lw=0.5, zorder=3))
    S.D.add_patch(Rectangle((lx0 + 0.11, -9.86), lx1 - lx0 - 0.22, 0.4975, fill=False, ec=K, lw=0.4, zorder=3))
    # balcony (WD-04: 1200 clear x 2400, 100 parapet) approx
    bx0, bx1, by0, by1 = 1.231, 2.431, -9.3625, -6.9625
    S.D.plot([bx0, bx1 + 0.1, bx1 + 0.1, bx0], [by1, by1, by0, by0], color=K, lw=0.7, zorder=3)
    S.D.plot([bx0, bx1, bx1, bx0], [by1 - 0.0, by1 - 0.0, by0, by0], color=K, lw=0.3, zorder=3)
    S.D.add_patch(Rectangle((bx1, by0), 0.1, by1 - by0, fc="#b8b8b8", ec=K, lw=0.5, zorder=3))


def v5_walkin(S, kind="v5"):
    """v5.blend walk-in partitions (not in plan.json / WD)."""
    wall(S, [-3.150, -7.750, -3.050, -5.4625], kind, axis="y")
    wall(S, [-3.602, -7.850, -3.050, -7.750], kind, axis="x")
    wall(S, [-3.700, -9.1125, -3.600, -7.750], kind, [dict(t="arch", a=-8.950, b=-7.950)], axis="y")


def rcc_block(S, kind="wd"):
    wall(S, [-5.026, -5.6125, -3.452, -5.4625], kind, axis="x", z=3.5)


def ceiling_note(S, x, y, ha="left"):
    S.D.text(x, y, f"CLG +{H*1000:.0f} AFF (clear 2900; v5 ceiling beams in bedroom only)", fontsize=5.8, ha=ha, va="center",
             style="italic", zorder=9, bbox=dict(fc="white", ec="none", pad=0.3))


def save(S, n, pdf):
    S.fig.savefig(f"{OUT}/sheet{n}.png", dpi=200)
    pdf.savefig(S.fig)
    plt.close(S.fig)


# =================================================================== SHEET 1
def sheet1(pdf):
    S = Sheet(view=(-8.9, 3.4, -11.25, -4.35), scale=50, origin=(18, 128))
    D = S.D
    # rooms (context)
    base_shell(S)
    wall(S, WALLS[18]["rect"], "part", [dict(t="door", a=ENTRY[0], b=ENTRY[1], hinge=ENTRY[1], swing=-1)], axis="x")
    # Bedroom-2 door in wall 16 is outside view; west balcony edge
    D.add_patch(Rectangle((-9.069, -5.4625), 1.0, 1.2, fill=False, ec=K, lw=0.4, ls=(0, (2, 2)), zorder=2))
    v5_walkin(S)
    rcc_block(S)
    # existing v5 furniture
    bed(S, [-2.469, -7.699, -0.411, -5.493])
    box(S, [-2.88, -5.90, -2.48, -5.50]); box(S, [-0.40, -5.90, 0.00, -5.50])
    # bathroom fixtures (existing, from WD/scene approx) light
    # option outlines
    A_poly = [(-4.819, -5.4625), (-3.150, -5.4625), (-3.150, -7.750), (-3.550, -7.750), (-3.550, -9.1125), (-4.819, -9.1125)]
    B_poly = [(-5.48, -5.6125), (-3.33, -5.6125), (-3.33, -7.833), (-3.605, -7.833), (-3.605, -9.1125), (-4.819, -9.1125),
              (-4.819, -7.8125), (-5.48, -7.8125)]
    C_poly = [(-4.819, -5.4625), (-2.819, -5.4625), (-2.819, -9.1125), (-4.819, -9.1125)]
    def inset(poly, d):
        xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        return [(x + (d if x < cx else -d), y + (d if y < cy else -d)) for x, y in poly]
    outline(S, inset(C_poly, 0.03), COL["C"], (0, (1.5, 1.2)), label="C", lpos=(-2.98, -5.85))
    outline(S, inset(B_poly, 0.07), COL["B"], (0, (6, 2)), label="B", lpos=(-5.30, -7.45))
    outline(S, inset(A_poly, 0.11), COL["A"], "-", label="A", lpos=(-3.42, -6.30))
    # room names
    room(S, -1.0, -8.35, "MASTER BEDROOM", "5850 x 3650 (21.4 m²) incl. v5 walk-in")
    room(S, -6.75, -6.45, "MASTER BATHROOM", "2850 x 2350 (6.7 m²)")
    room(S, -3.98, -6.75, "EXISTING\nWALK-IN (v5)", None, size=6.5)
    txt(S, -3.98, -7.15, "1669 x 2287\n+ alcove 1119 x 1363", size=5.3, bg=True)
    room(S, -1.2, -4.75, "FAMILY LOUNGE (part)", None, size=7.5)
    room(S, -6.6, -4.75, "BEDROOM 2 (part)", None, size=7.5)
    room(S, 1.83, -8.0, "MASTER\nBALCONY", None, size=6.5)
    txt(S, 1.83, -8.45, "1200 x 2400\n(WD-04)", size=5.3)
    txt(S, -8.57, -4.80, "W. BALCONY\n(part)", size=5.3)
    # labels for doors/windows
    leader(S, (-4.95, -6.2), (-6.80, -7.40), "D1 700 (plan) / 800 (WD-04)\nswings into bath; leaf hits\nv5 shower: rehang out (A, C)", size=5.6, ha="center")
    leader(S, (0.55, -5.55), (0.1, -6.55), "D 875 entry\n(hinge per WD-04)", size=5.6, ha="center")
    leader(S, (-3.92, -9.24), (-6.3, -9.55), "W2 600, sill 300, head 2400\n(WD-04 only, not in plan.json)", size=5.3, ha="center")
    txt(S, -1.46, -9.66, "LEDGE / PLANTER 500 (WD-04)", size=5.3, bg=True)
    txt(S, -4.635, -9.66, "SHAFT\n79x50", size=5.0, bg=True)
    txt(S, -1.46, -9.24, "BAY WINDOW 4134  sill 450 head 2300", size=5.3, bg=True)
    txt(S, 1.16, -7.96, "FD1 2000 slider", size=5.3, rot=90, bg=True)
    leader(S, (-4.30, -5.54), (-4.4, -4.75), "RCC projection 150\n(WD-04, not in plan.json)", size=5.3, ha="center")
    txt(S, -7.45, -7.88, "V3", size=5.3, bg=True)
    # dimensions (mm) ---------------------------------------------------
    # south chains
    dim_chain(S, [-8.069, -7.869, -5.019, -4.819, 1.031, 1.231, 2.531], -10.45, "h", ref=-9.97,
              over={0: (-3, 0), 2: (-2, 0), 4: (0, 0), 5: (3, 0)})
    dim_chain(S, [-8.069, 1.231], -10.95, "h", ref=-10.45)
    dim_chain(S, [-4.819, -4.219, -3.619, -3.5255, 0.6086, 1.031], -10.08, "h", ref=-9.97, over={2: (0, 2.6)})
    # right vertical
    dim_chain(S, [-9.3625, -9.1125, -5.4625, -5.3625], 3.05, "v", ref=2.53, over={0: (-3, 0), 2: (3, 0)})
    dim_chain(S, [-9.3625, -8.9625, -6.9625, -5.4625], 2.72, "v", ref=2.53)
    # left (bathroom) vertical
    dim_chain(S, [-7.9625, -7.8125, -5.4625, -5.3625], -8.25, "v", ref=-8.069, over={0: (-3.5, 0), 2: (3, 0)})
    dim_chain(S, [-7.8125, -6.3625, -5.6625, -5.4625], -5.15, "v", ref=-5.019, over={2: (0, 0)})
    dim_chain(S, [-9.1125, -7.750, -5.4625], -4.45, "v", ref=None)
    D.add_patch(Rectangle((-6.006, -6.362), 0.967, 0.88, fill=False, ec="#777", lw=0.4, ls=(0, (2, 1.5)), zorder=3))
    txt(S, -5.62, -5.62, "v5 shower", size=4.8, color="#555")
    # top chain along north wall (interior)
    dim_chain(S, [-7.869, -5.019, -4.819, -3.150, -3.050, 0.1014, 0.9767, 1.031], -5.75, "h", ref=-5.4625,
              over={1: (0, 0), 3: (0, 2.6), 6: (2.5, 2.6)})
    # existing walk-in widths
    dim_chain(S, [-3.05, -2.469], -6.95, "h", ref=None)
    txt(S, -2.76, -7.10, "<750", size=5.5, color="#b02a1a", bg=True)
    ceiling_note(S, -1.0, -8.85, ha="center")
    # paper elements
    north_arrow(S, 395, 268)
    scale_bar(S, 300, 140, metres=5)
    yy = legend(S, 268, 262, [("struct", "Existing structural wall (≥ 200 / external)"),
                              ("part", "Existing partition 100 (plan.json)"),
                              ("v5", "v5 scene walk-in partitions (not on WD-04)"),
                              ("wd", "On WD-04 only (verify on site)"),
                              ("win", "Window / vent"), ("door", "Door with swing"), ("arch", "Opening / arch over (dashed)"),
                              ("furn", "Furniture (v5 scene)"),
                              ("A", "Option A – rework existing v5 walk-in"),
                              ("B", "Option B – enlarge walk-in into bathroom"),
                              ("C", "Option C – headboard wall + walk-through")])
    # comparison table
    cols = ["Option", "Walk-in clear (mm)", "Aisle", "Area", "Hanging rail", "Other run", "Wall works", "Verdict"]
    rows = [["A  Rework v5 walk-in", "1669 x 2287 + 1269 x 1363", "779", "5.55 m²", "3.07 m", "1.85 m (320 deep)",
             "Slide 100 arch wall 150 E (clears W2)", "TIGHT"],
            ["B  Enlarge into bath", "2150 x 2200 + 1214 x 1300", "1000", "6.3 m²", "3.54 m", "2.03 m (550 deep)",
             "Demolish bath partition, new 100 wall 560 W,\nbath 6.7 → 5.4 m², shower moves", "FEASIBLE, high cost"],
            ["C  Headboard wall", "2000 x 3650", "950", "7.30 m²", "4.74 m", "2.60 m (450 deep)",
             "One new 100 partition, no plumbing", "FEASIBLE"]]
    table(S, 18, 118, cols, rows, [32, 38, 11, 14, 18, 24, 62, 26], size=5.9, rowh=5.2)
    notes(S, 18, 92, "NOTES", [
        "1. Walls, doors and windows from plan.json (px → m: x = (px−1051)/100, y = −(py−1057)/100). Dimensions in mm, to finished wall faces.",
        "2. W2 (600 x 2100, sill 300), the 150 RCC projection on the north wall, the shaft, ledge and balcony are taken from WD-04 and are NOT in plan.json — verify on site.",
        "3. The v5 walk-in partitions (light grey) exist only in the v5 scene. WD-04 shows the bath/bedroom wall as a 100 partition at x −5022..−4920 (plan.json: 200).",
        "4. Entry door D: plan.json records hinge at the west jamb; WD-04 shows hinge at the east jamb. WD-04 is drawn here.",
        "5. Clear ceiling height 2900 throughout. Walk-in rules: hanging 600, folded 450–600, aisle ≥ 750 (900 comfortable, 1200 with drawers), galley ≥ 2000–2100.",
        "6. Option sheets 2–4 at 1:25 show each proposal with joinery, clearances and verdict.",
    ], size=6.0)
    title_block(S, "Sheet 1 — Key plan: master suite, existing + options A/B/C", "1:50 @ A3", 1)
    save(S, 1, pdf)


# =================================================================== SHEET 2 (A)
def sheet2(pdf):
    S = Sheet(view=(-5.75, 1.45, -10.75, -5.15), scale=25, origin=(14, 62))
    base_shell(S, bath=False, family=False, d1_out=True)
    wall(S, [-5.6, -7.9625, -5.019, -7.8125], "struct", axis="x")  # bath south wall stub
    # walls: v5 retained east partition + return part; demolished v5 arch wall; new arch wall
    wall(S, [-3.150, -7.750, -3.050, -5.4625], "v5", axis="y")
    wall(S, [-3.450, -7.850, -3.050, -7.750], "v5", axis="x")
    wall(S, [-3.602, -7.850, -3.450, -7.750], "demo", axis="x")
    wall(S, [-3.700, -9.1125, -3.600, -7.750], "demo", [dict(t="arch", a=-8.950, b=-7.950)], axis="y")
    wall(S, [-3.550, -9.1125, -3.450, -7.750], "new", [dict(t="arch", a=-8.950, b=-7.950)], axis="y", z=4)
    D = S.D
    # joinery
    unit(S, [-3.72, -6.363, -3.15, -5.4625], "drawer", "E1")
    D.plot([-3.435, -3.435], [-6.33, -5.50], color=K, lw=0.6, ls="-.", zorder=6)
    unit(S, [-3.72, -7.150, -3.15, -6.363], "dhang", "E2")
    unit(S, [-3.72, -7.750, -3.15, -7.150], "long", "E3")
    unit(S, [-4.819, -7.100, -4.499, -6.500], "drawer", "W-a")
    unit(S, [-4.819, -7.750, -4.499, -7.100], "shoe", "W-b")
    unit(S, [-4.819, -9.1125, -4.219, -8.513], "saree", "SW")
    D.plot([-4.80, -4.80], [-8.48, -7.80], color=K, lw=2.2, zorder=7)  # mirror
    D.plot([-4.40, -3.80], [-5.50, -5.50], color=K, lw=1.2, zorder=7)  # valet rail
    D.add_patch(Circle((-3.90, -8.80), 0.20, fill=False, ec=K, lw=0.5, zorder=5))
    D.add_patch(Circle((-4.10, -6.55), 0.10, fill=False, ec=K, lw=0.4, ls=":", zorder=5))
    D.add_patch(Circle((-4.35, -8.15), 0.06, fill=False, ec=K, lw=0.4, ls=":", zorder=5))
    hatch_zone(S, [-4.499, -7.75, -3.72, -6.50], None)
    hatch_zone(S, [-4.819, -6.50, -3.72, -5.4625], None)
    txt(S, -4.11, -7.42, "AISLE", size=6, style="italic", color="#333")
    txt(S, -4.27, -6.12, "BATH LOBBY 1099 x 1037\n(D1 700 to ensuite)", size=5.5, style="italic", color="#333", bg=True)
    # bedroom: bed shifted 170 E
    bed(S, [-2.299, -7.699, -0.241, -5.493])
    S.D.add_patch(Rectangle((-2.469, -7.699), 2.058, 2.206, fill=False, ec="#999", lw=0.4, ls=(0, (2, 2)), zorder=3))
    box(S, [-2.71, -5.90, -2.31, -5.50], "NS"); box(S, [-0.23, -5.90, 0.17, -5.50], "NS")
    room(S, -1.27, -6.75, "KING BED", "2058 x 2206, moved 170 E", size=7)
    room(S, -1.0, -8.55, "MASTER BEDROOM", "clear 4081 x 3650", size=8.5)
    room(S, -4.10, -8.15, "ALCOVE", None, size=6.5)
    # leaders / tags
    leader(S, (-3.50, -8.45), (-2.75, -8.25), "1000 open arch, spring 2050\n(new 100 wall, 150 E of v5)", size=5.6)
    leader(S, (-3.65, -9.00), (-2.75, -9.55), "v5 arch wall demolished\n(pier landed 81 on W2)", size=5.6)
    leader(S, (-4.80, -8.14), (-5.45, -9.80), "Mirror 680 wide\nz 250–2150", size=5.6, ha="center")
    txt(S, -3.90, -8.80, "pouf\nØ400", size=5.3)
    ceiling_note(S, -1.0, -9.0, ha="center")
    # dimensions
    dim_chain(S, [-4.819, -4.499, -3.720, -3.150, -3.050], -6.42, "h", ref=None, over={3: (2.2, 0)})
    dim_chain(S, [-4.819, -3.150], -5.72, "h", ref=None)
    dim_chain(S, [-4.819, -4.219, -3.550], -8.40, "h", ref=None)
    # south chain under ledge
    dim_chain(S, [-5.019, -4.819, -4.219, -3.619, -3.550, -3.450, -3.050, 1.031], -10.20, "h", ref=-9.97,
              over={0: (-2.5, 0), 3: (-2.5, 2.6), 4: (2.5, 2.6)})
    dim_chain(S, [-4.819, -3.550, 1.031], -10.55, "h", ref=-10.20)
    # bedroom clearances
    dim_chain(S, [-3.050, -2.299, -0.241, 1.031], -7.95, "h", ref=None)
    dim_chain(S, [-9.1125, -7.699], -1.60, "v", ref=None)
    # left vertical chains (in bathroom strip)
    dim_chain(S, [-9.1125, -7.750, -5.4625], -5.55, "v", ref=-5.25)
    dim_chain(S, [-7.750, -7.100, -6.500, -6.3625, -5.6625, -5.4625], -5.25, "v", ref=-5.019, over={2: (0, 0), 4: (0, 0)})
    # east run chain (bedroom side of partition)
    dim_chain(S, [-9.1125, -8.950, -7.950, -7.750, -7.150, -6.363, -5.4625], -2.88, "v", ref=-3.05,
              over={0: (-2.5, 0), 2: (0, 0)})
    txt(S, -1.5, -10.95, "", size=5)
    # paper
    north_arrow(S, 396, 270)
    scale_bar(S, 312, 70, metres=2, step=0.5)
    yy = legend(S, 312, 268, [("struct", "Existing structural wall"), ("part", "Existing partition"),
                              ("v5", "v5 partition retained"), ("new", "New 100 partition"), ("demo", "Demolish"),
                              ("win", "Window"), ("door", "Door + swing"), ("arch", "Arch / opening over"),
                              ("hang", "Hanging, single rail"), ("dhang", "Double hang"), ("drawer", "Drawers"),
                              ("shoe", "Shoe shelves (tilted)"), ("saree", "Saree pull-out tower"), ("mirror", "Mirror"),
                              ("zone", "Clear zone"), ("furn", "Furniture")], rowh=4.6)
    table(S, 312, yy - 1, ["Unit", "Depth", "Contents (z AFF)"],
          [["E1", "570", "4 drawers 100–850,\nrail 1950, shelf 2100"],
           ["E2", "570", "double hang 1000/2000"],
           ["E3", "570", "long hang rail 1800"],
           ["W-a", "320", "4 drawers, 5 shelves"],
           ["W-b", "320", "8 shoe shelves, bags"],
           ["SW", "600", "2 drawers, saree\npull-out 750–2350"],
           ["VR", "–", "valet rail + hooks, N wall z 1600"]],
          [11, 10, 62], size=5.6, rowh=3.9)
    verdict(S, 150, 10, 110, 46, "TIGHT", "#c98a00", [
        ("-", "Galley 1669 wide < 2000–2100 rule: west side only 320 deep"),
        ("!", "Aisle 779 ≥ 750 min but < 900; drawers open into it"),
        ("!", "Arch wall must slide 150 E to clear W2 (WD-04)"),
        ("!", "Bed moves 170 E for 751 side clearance"),
        ("+", "No structural / plumbing work; 3.07 m rail, 10 drawers"),
        ("+", "W2 gives daylight and air to the alcove"),
        ("-", "Only 669 clear in front of SW tower (< 750)"),
    ])
    notes(S, 14, 56, "OPTION A — REWORK EXISTING v5 WALK-IN", [
        "Galley 1669 x 2287 + dressing alcove 1269 x 1363 (after arch shift) = 5.55 m². Clear ceiling 2900.",
        "Hanging rail 3.07 m (E1 900 + E2 2 x 787 + E3 600). Folded/shoe run 1.85 m (W tower 1250 + SW 600).",
        "Island not feasible (needs ≥ 2600 width). No doors on hanging — aisle too narrow for leaves.",
        "West tower backs onto the shower: BWP ply carcass on 20 ventilated cavity, no fixings through.",
        "D1 rehung to open out into the 1099 x 1037 bath lobby (hinge N jamb): an inward leaf lands in the v5 shower.",
        "SW pull-out leaves 669 clear (< 750); stand in the arch to use it.",
        "Verify W2 on site; if absent, no arch shift is needed.",
    ], size=5.9, lh=3.2)
    title_block(S, "Sheet 2 — Option A: rework existing walk-in (galley + alcove)", "1:25 @ A3", 2)
    return S


# =================================================================== SHEET 3 (B)
def sheet3(pdf):
    S = Sheet(view=(-8.45, 1.30, -10.75, -5.15), scale=25, origin=(12, 62))
    D = S.D
    base_shell(S, bath_wall=True, bath_wall_kind="demo", d1=False, family=False)
    rcc_block(S, "struct")
    # demolish v5 partitions
    v5_walkin(S, "demo")
    # new walls
    wall(S, [-5.58, -7.8125, -5.48, -5.4625], "new", [dict(t="door", a=-6.3625, b=-5.5625, hinge=-6.3625, swing=-1)], axis="y", z=4)
    wall(S, [-3.33, -7.833, -3.23, -5.4625], "new", axis="y", z=4)
    wall(S, [-3.605, -7.933, -3.23, -7.833], "new", axis="x", z=4)
    wall(S, [-3.605, -9.1125, -3.530, -7.933], "new", [dict(t="arch", a=-8.883, b=-8.033)], axis="y", z=4)
    # bathroom fixtures (after)
    box(S, [-7.849, -7.072, -7.318, -5.572], "VANITY", size=5)
    D.add_patch(FancyBboxPatch((-6.80, -6.15), 0.38, 0.62, boxstyle="round,pad=0,rounding_size=0.15", fc="white", ec=K, lw=0.5, zorder=5))
    D.add_patch(Rectangle((-6.844, -5.66), 0.465, 0.20, fc="white", ec=K, lw=0.5, zorder=5))
    txt(S, -6.61, -5.95, "WC", size=5.5)
    D.add_patch(Rectangle((-6.78, -7.8125), 1.20, 0.88, fc="white", ec=K, lw=0.5, zorder=4))
    D.plot([-6.78, -5.58], [-7.8125, -6.933], color="#888", lw=0.3, zorder=4); D.plot([-6.78, -5.58], [-6.933, -7.8125], color="#888", lw=0.3, zorder=4)
    D.plot([-6.78, -5.58], [-6.933, -6.933], color=K, lw=1.2, zorder=5)
    txt(S, -6.18, -7.37, "SHOWER\n1200 x 900", size=5.3, bg=True)
    room(S, -6.75, -6.55, "MASTER BATH (after)", "2289 x 2350 = 5.4 m²", size=7)
    # joinery
    unit(S, [-3.93, -6.513, -3.33, -5.6125], "long", "E1 LH")
    unit(S, [-3.93, -7.833, -3.33, -6.513], "dhang", "E1 DH")
    unit(S, [-5.48, -7.8125, -4.93, -6.4125], "drawer", "W1")
    unit(S, [-4.56, -5.963, -3.93, -5.6125], "shelf", "N1", rot=0)
    D.plot([-4.53, -3.96], [-5.975, -5.975], color=K, lw=2.0, zorder=7)
    unit(S, [-4.819, -8.86, -4.439, -8.06], "bench", "BENCH", tagsize=5)
    D.plot([-4.80, -4.80], [-8.85, -8.07], color=K, lw=2.2, zorder=7)
    hatch_zone(S, [-4.93, -7.8125, -3.93, -5.963], None)
    hatch_zone(S, [-5.48, -6.4125, -4.56, -5.6125], None)
    txt(S, -4.43, -7.05, "AISLE", size=6, style="italic", color="#333")
    txt(S, -5.02, -6.05, "D1\napproach", size=5.3, style="italic", color="#333", bg=True)
    room(S, -4.20, -8.30, "DRESSING\nBAY", None, size=6.3)
    D.add_patch(Circle((-4.43, -6.70), 0.10, fill=False, ec=K, lw=0.4, ls=":", zorder=5))
    # bedroom (bed unchanged)
    bed(S, [-2.469, -7.699, -0.411, -5.493])
    box(S, [-2.88, -5.90, -2.48, -5.50], "NS"); box(S, [-0.40, -5.90, 0.00, -5.50], "NS")
    room(S, -1.44, -6.75, "KING BED", "unchanged", size=7)
    room(S, -0.9, -8.55, "MASTER BEDROOM", "clear 4261 x 3650", size=8.5)
    # leaders
    leader(S, (-5.53, -7.3), (-6.9, -8.35), "W1 new 100 bath wall (560 W of WD wall),\nfull waterproofing, D1 800 rebuilt", size=5.5, ha="center")
    leader(S, (-4.97, -7.0), (-6.9, -8.95), "existing bath partition\ndemolished (structural check)", size=5.5, ha="center")
    leader(S, (-3.57, -8.45), (-2.75, -8.25), "850 arch in new 75 wall A1\n(lands on 84 pier W2/bay)", size=5.5)
    leader(S, (-4.80, -8.40), (-6.9, -9.45), "bench 800 x 380, arched mirror", size=5.5, ha="center")
    txt(S, -3.95, -5.54, "RCC block (WD-04)", size=5.0, bg=True)
    ceiling_note(S, -1.0, -9.0, ha="center")
    # dims
    dim_chain(S, [-5.48, -4.93, -3.93, -3.33], -7.55, "h", ref=None)
    dim_chain(S, [-5.48, -3.33], -6.25, "h", ref=None)
    dim_chain(S, [-4.819, -3.605], -9.00, "h", ref=None)
    dim_chain(S, [-7.869, -5.580, -5.480, -5.019, -4.819, -3.605, -3.530, -3.330, -3.230, 1.031], -10.20, "h", ref=-9.97,
              over={1: (-2.5, 2.6), 3: (0, 2.6), 5: (-2.2, 2.6), 6: (0, 5.2), 7: (2.4, 2.6)})
    dim_chain(S, [-7.869, -3.330, 1.031], -10.60, "h", ref=-10.20)
    dim_chain(S, [-3.230, -2.469], -7.20, "h", ref=None)
    dim_chain(S, [-9.1125, -7.699, -5.493], -1.60, "v", ref=None)
    dim_chain(S, [-9.1125, -8.883, -8.033, -7.833, -6.513, -5.6125, -5.4625], -2.95, "v", ref=-3.23,
              over={0: (-2.5, 0), 2: (0, 0), 5: (3, 0)})
    dim_chain(S, [-7.8125, -6.4125, -6.3625, -5.5625, -5.4625], -5.72, "v", ref=None, over={1: (-2.5, 2.6), 3: (2.5, 0)})
    dim_chain(S, [-7.8125, -6.933, -5.4625], -8.20, "v", ref=-7.869)
    dim_chain(S, [-7.8125, -5.6125], -4.70, "v", ref=None)
    # paper
    north_arrow(S, 401, 76, r=5.5)
    scale_bar(S, 14, 66, metres=2, step=0.5)
    legend_items = [("struct", "Existing structural wall"), ("part", "Existing partition"), ("new", "New partition"),
                    ("demo", "Demolish"), ("door", "Door + swing"), ("arch", "Arch / opening over"),
                    ("hang", "Long hang (LH)"), ("dhang", "Double hang (DH)"), ("drawer", "Drawers + shelves"),
                    ("shelf", "Shelves / shoes"), ("mirror", "Mirror"), ("zone", "Clear zone")]
    # legend in 2 columns in bottom strip
    legend(S, 14, 56, legend_items[:6], title="LEGEND", rowh=4.4)
    legend(S, 64, 56, legend_items[6:], title=" ", rowh=4.4)
    notes(S, 108, 56, "OPTION B NOTES", [
        "Galley 2150 x 2200 + bay 1214 x 1300,",
        "area ≈ 6.3 m². Rail 3.54 m (LH 900",
        "+ DH 2 x 1320).",
        "W1 drawers 1400 x 550; N1 630 x 350.",
        "Aisle 1000 (< 1200 drawer rule).",
        "Bath 6.7 → 5.4 m²: WC 100 W,",
        "shower to SE corner, sunk-slab infill.",
        "Engineer to confirm no beam on the",
        "removed partition. W2 not in plan.json.",
    ], size=5.6, lh=2.9)
    verdict(S, 152, 10, 108, 46, "FEASIBLE — HIGH COST", "#2f7d3c", [
        ("+", "True galley 2150: 600 hang + 550 drawers, aisle 1000"),
        ("+", "Bed unchanged, side clearance 761 (was 581)"),
        ("-", "Master bath shrinks 6.7 → 5.4 m², wet-area rebuild"),
        ("-", "Shower, WC waste, D1 and waterproofing all redone"),
        ("!", "Structural check: possible beam over old partition"),
        ("!", "Galley has no window; vent via arch, W2, D1 grille"),
    ])
    title_block(S, "Sheet 3 — Option B: enlarge walk-in into master bathroom", "1:25 @ A3", 3)
    return S


# =================================================================== SHEET 4 (C)
def sheet4(pdf):
    S = Sheet(view=(-5.75, 1.45, -10.75, -5.15), scale=25, origin=(14, 62))
    D = S.D
    base_shell(S, bath=False, family=False, d1_out=True)
    wall(S, [-5.6, -7.9625, -5.019, -7.8125], "struct", axis="x")
    v5_walkin(S, "demo")
    wall(S, [-2.819, -8.333, -2.719, -5.4625], "new", axis="y", z=4)
    D.plot([-2.769, -2.769], [-9.1125, -8.333], color=K, lw=0.4, ls=(0, (4, 2)), zorder=4)
    # joinery
    unit(S, [-3.419, -6.463, -2.819, -5.4625], "long", "LH")
    unit(S, [-3.419, -8.333, -2.819, -6.463], "dhang", "DH")
    D.plot([-3.40, -2.84], [-8.35, -8.35], color=K, lw=2.2, zorder=7)
    unit(S, [-4.819, -7.112, -4.369, -6.512], "shelf", "SH")
    unit(S, [-4.819, -8.312, -4.369, -7.112], "drawer", "DR")
    D.plot([-4.819, -4.369], [-7.712, -7.712], color=K, lw=0.5, zorder=6)
    unit(S, [-4.819, -9.1125, -4.369, -8.312], "shoe", "SHOE")
    unit(S, [-4.019, -5.763, -3.419, -5.4625], "shelf", "N (opt.)", tagsize=5, rot=0)
    hatch_zone(S, [-4.369, -8.333, -3.419, -6.512], None)
    hatch_zone(S, [-4.819, -6.512, -3.419, -5.4625], None)
    txt(S, -3.894, -7.55, "AISLE", size=6, style="italic", color="#333")
    txt(S, -4.40, -6.15, "D1 LANDING 1400 x 1050\n(D1 700 to ensuite)", size=5.5, style="italic", color="#333", bg=True)
    room(S, -4.05, -8.98, "DRESSING BAY", None, size=6.3)
    D.add_patch(Circle((-3.894, -7.29), 0.10, fill=False, ec=K, lw=0.4, ls=":", zorder=5))
    # bedroom
    D.add_patch(Rectangle((-2.719, -8.317), 0.15, 2.058, fc="white", ec=K, lw=0.5, zorder=4))
    bed(S, [-2.569, -8.317, -0.363, -6.259], head="W")
    box(S, [-2.569, -6.209, -2.169, -5.759], "NS")
    D.add_patch(Circle((-0.844, -7.288), 0.25, fill=False, ec=K, lw=0.4, ls=":", zorder=5))
    room(S, -1.40, -7.45, "KING BED", "headboard W", size=7)
    room(S, -0.75, -5.80, "MASTER BEDROOM", "clear 3750 x 3650 (13.7 m²)", size=8.5)
    # leaders
    leader(S, (-2.769, -8.72), (-1.2, -9.62), "780 opening, no head\n(curtain track optional)", size=5.6)
    leader(S, (-2.64, -7.9), (-1.95, -8.92), "headboard ledge 150, z 950\n+ swing-arm sconces", size=5.6)
    leader(S, (-3.12, -8.35), (-3.0, -9.55), "mirror on end panel", size=5.6, ha="center")
    leader(S, (-0.844, -7.05), (0.3, -6.70), "fan moved to\nbedroom centre", size=5.4)
    ceiling_note(S, -0.75, -6.08, ha="center")
    # dims
    dim_chain(S, [-4.819, -4.369, -3.419, -2.819, -2.719], -8.02, "h", ref=None, over={3: (2.8, 2.6)})
    dim_chain(S, [-4.819, -2.819], -6.85, "h", ref=None)
    dim_chain(S, [-2.719, -2.569, -0.363, 1.031], -8.62, "h", ref=None, over={0: (-2.5, 0)})
    dim_chain(S, [-5.019, -4.819, -4.219, -3.619, -3.5255, -2.819, -2.719, 1.031], -10.20, "h", ref=-9.97,
              over={0: (-2.5, 0), 3: (0, 2.6), 5: (2.5, 2.6)})
    dim_chain(S, [-4.819, -2.819, 1.031], -10.55, "h", ref=-10.20)
    dim_chain(S, [-9.1125, -8.333, -6.463, -5.4625], -3.55, "v", ref=None)
    dim_chain(S, [-9.1125, -8.317, -6.259, -5.4625], -0.15, "v", ref=None)
    dim_chain(S, [-9.1125, -8.312, -7.112, -6.512, -6.3625, -5.6625, -5.4625], -5.25, "v", ref=-5.019,
              over={3: (0, 0), 5: (0, 0)})
    dim_chain(S, [-9.1125, -5.4625], -5.55, "v", ref=-5.25)
    # paper
    north_arrow(S, 396, 270)
    scale_bar(S, 312, 70, metres=2, step=0.5)
    yy = legend(S, 312, 268, [("struct", "Existing structural wall"), ("part", "Existing partition"),
                              ("new", "New 100 partition"), ("demo", "Demolish (v5 walk-in)"),
                              ("win", "Window"), ("door", "Door + swing"), ("arch", "Opening (no door)"),
                              ("hang", "Long hang (LH)"), ("dhang", "Double hang (DH)"), ("drawer", "Drawers (DR)"),
                              ("shelf", "Shelves (SH)"), ("shoe", "Shoe tower"), ("mirror", "Mirror"),
                              ("zone", "Clear zone"), ("furn", "Furniture")], rowh=4.6)
    table(S, 312, yy - 1, ["Unit", "Depth", "Contents (z AFF)"],
          [["LH", "600", "1000 run, rail 1800"],
           ["DH", "600", "1870 run, rails\n1050 + 2050"],
           ["top", "600", "shelf 2150–2400"],
           ["SH", "450", "open shelves 600"],
           ["DR", "450", "2 x 600 bays,\ndrawers 0–900"],
           ["SHOE", "450", "801 floor-ceiling"],
           ["N", "300", "optional ties/belts"]],
          [11, 10, 62], size=5.6, rowh=3.9)
    verdict(S, 150, 10, 110, 46, "FEASIBLE", "#2f7d3c", [
        ("+", "Galley 2000 (meets rule), aisle 950, 7.30 m²"),
        ("+", "Most storage: 4.74 m rail + 2.60 m drawers/shelves"),
        ("+", "One non-structural wall; no plumbing; W2 daylight"),
        ("+", "Bed clearances 796 / 796 / 1394 (foot)"),
        ("-", "Bed turns to face E; no S nightstand (ledge instead)"),
        ("!", "Ensuite route via walk-in; opening has no door"),
    ])
    notes(S, 14, 56, "OPTION C — HEADBOARD WALL + WALK-THROUGH", [
        "New 100 partition x −2819..−2719 stops 780 short of the glazed south wall (no new mullion in the bay window).",
        "Walk-in 2000 x 3650 = 7.30 m²; bedroom 3750 x 3650 = 13.7 m². Clear ceiling 2900, wall full height for acoustics.",
        "Route bedroom → dressing → ensuite. D1 rehung to open out onto the landing (inward leaf hits v5 shower). 950 aisle: one user.",
        "West run backs onto bath wet wall / external wall: moisture-resistant carcass, 25 ventilated gap.",
        "Shoe tower back removable if the 79x50 shaft needs room-side access. Add W2 to plan.json/scene.",
        "Bedroom door D and FD1 slider unaffected; fan moves to (−844, −7288).",
    ], size=5.9, lh=3.2)
    title_block(S, "Sheet 4 — Option C: headboard wall + walk-through galley", "1:25 @ A3", 4)
    return S


if __name__ == "__main__":
    with PdfPages(f"{OUT}/walkin_wardrobe_feasibility.pdf") as pdf:
        sheet1(pdf)
        for n, f in ((2, sheet2), (3, sheet3), (4, sheet4)):
            S = f(pdf)
            save(S, n, pdf)
    print("ok")
