#!/usr/bin/env python3
"""Apartment 13C - master suite, walk-in Option A3 ("wardrobe-only walk-in, dressing table in the bedroom").

Drawing set (A3 landscape, true scale) + variant numbers for DESIGN_A3.md / FEASIBILITY_A3.md.
World units: scene metres (x east, y north, z up from finished floor). Sheet helpers (Sheet, wall, door,
dim_chain, unit, leader, legend, table, title block) are adapted from plans/master-walkin-wardrobe/draw.py.
Fixed geometry: plans/corrected/plan_corrected.json (WD-04 corrected, MZ-01..12) and docs/DESIGN_A2B.md (A2b rev 3).

Run:  python3 draw_a3.py            -> master_suite_A3.pdf + A3-1..A3-6 PNG (150 dpi) + variants.json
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
plt.rcParams["hatch.linewidth"] = 0.35
PT = 0.3528
A3 = (420, 297)
DATE = "2026-12-05"
REV = "A3-1 (review fixes 2026-12-05)"
PROJECT = "Apartment 13C — Master suite, walk-in option A3"
K = "black"
AMB = "#c98a00"      # 2700 K light symbols
BRASS = "#c0a066"    # antique brass (client)
TEAK = "#efe2cf"     # teak, light tone for print
TEAKD = "#b98a5a"
TEAKM = "#c99b68"   # teak fronts / sliding leaves (mid tone)
OPT = "#2f7d6d"     # optional items (W2 bench)
MINPT = 6.5         # minimum annotation size (2.3 mm text)
MINDIM = 6.2        # minimum dimension text
fs = lambda s: max(s, MINPT)
NEWC = "#202020"
DPI = 150

# =============================================================== fixed geometry (scene m)
YS, YN, XE = -9.1125, -5.4625, 1.031          # master S / N wall faces, E wall face (FD1 line)
XC = 0.981                                     # MZ-12 column face, y -6.95..YN
COLY = -6.95
NIB = (0.64, YS, 1.031, -9.0125)               # SE nib
XW19, XW21 = -4.919, -4.819                    # walk-in west face N of -7.8125 (bath partition) / S (shaft wall)
BLK = (-5.019, -3.469, -5.6125)                # MZ-09 RCC block x0, x1, south face
W2 = (-4.219, -3.619); W2C = -3.919            # W2 600, sill 300, head 2400
D1 = (-6.4125, -5.6125)                        # D1 800, hinge N jamb, opens OUT (A2b)
ENTRY = (0.1014, 0.9767)                       # door D 876, hinge E jamb, swings S
FD1 = (-8.9625, -6.9625); FD1N = (-7.848, -6.963)  # FD1 slider; north half = the way out
CLG, ZB, SHELF, DOOR_TOP, BATZ = 2.90, 2.40, 2.10, 2.815, 2.86

# =============================================================== A2b (as built, for comparison)
A2B = dict(PX1=-2.769, bedroom=3.80, area=13.87, passage=0.95, east=0.40, bx=-1.04, bedW=0.639, bedE=0.987,
           rail=2.63, longhang=0.768, drawers=6, shoes="10-15 + mojari row ~9", walkin=7.05)

# =============================================================== A3 (chosen) parameters
PASS = 0.750                     # passage clear between carcass fronts
EDEP = 0.400                     # east run: front -> P face (incl. 12 removable back + 6 gap)
JB, JF = -4.799, -4.219          # west carcass back / front (580, unchanged from A2b)
EF = JF + PASS                   # -3.469 east run front (= MZ-09 block east face line)
PX0 = EF + EDEP                  # -3.069 partition P walk-in face
PX1 = PX0 + 0.100                # -2.969 partition P bedroom face
EBK = PX0 - 0.006                # east carcass back face (6 off P)
XAX = (JF + EF) / 2              # -3.844 passage / batten axis
SK = 0.0185                      # pocket skins 12.5 board + 6 ply (63 cavity)
O1 = (-6.5425, -5.6125)          # opening (899 clear between 15 liners), head 2400
POCK = (-6.5425, -7.4925, -7.5425)
JY0, EY0 = -6.510, -6.5425       # west / east run north ends


def bays(y0, n, end=YS + 0.020, pan=0.022):
    """equal bays from y0 southwards to `end` (20 scribe at the S wall); returns panels, bays"""
    clear = (y0 - end - (n + 1) * pan) / n
    P, B = [], []
    y = y0
    for i in range(n):
        P.append((y, y - pan)); y -= pan
        B.append((y, y - clear)); y -= clear
    P.append((y, y - pan))
    return P, B


WP, WBAYS = bays(JY0, 3)
EP, EBAYS = bays(EY0, 3)
WNAMES, ENAMES = ("WA", "WB", "WC"), ("EA", "EB", "EC")

# bedroom
BX = -1.250                      # bed axis (dressing zone governs, see DESIGN_A3 §2)
POST, RAIL = 1.087, 1.041        # half widths over foot posts / over frame rails (as built, measured)
BEDY = (-9.046, -6.840)          # head / foot (posts at foot only)
HB = 1.435                       # headboard panel half width
NSW, NSE = (BX - 1.44, BX - 1.04), (BX + 1.04, BX + 1.44)
NSY = (-9.040, -8.641)
BENCH = (BX - 0.704, -6.806, BX + 0.704, -6.392)
MIR = dict(n=(0.975, -6.440), L=0.48, d=0.028, turn=12.0)     # full-length mirror, MZ-12 (A2b rev 3)
DSTOP_Y = -6.20
# dressing table, position A (chosen): in front of FD1's parked (south) half, sitter faces the glass (E)
DT = (0.541, 0.941, -8.700, -7.900)          # x0 x1 y0 y1; 800 x 400, top 760
DT_TOP, DT_APRON = 0.760, 0.090
STOOL = (0.291, -8.300, 0.200)               # in-use centre x, y, radius (Ø400, seat 450)
DL = ((0.62, -8.10), (0.62, -8.50))          # DL1 / DL2 ceiling face lights
SOCK = (0.835, -9.0125)                      # twin socket + dimmer on the SE nib N face
SHEER = (0.950, 1.030, -8.990, -7.950)       # FD1 sheer stack (south, one-way draw)
# position B (alternative): north wall, bench removed
DTB = (-1.70, -0.80, -5.8625, -5.4625)
# bedroom ceiling set AS BUILT in A2b (scene/mods/v5_master.py + v8_master_walkin_a2.py, draw_a2b.py):
# two reclaimed teak beams 150 x 190, soffit 2710, at the A2b bed axis -1.04 +- 1.00; fan Ø1320 on that axis.
# A3 leaves the whole ceiling set where it is (no beam or fan work): the bed axis -1.25 sits 210 W of it.
BAX = -1.040                                 # A2b bed / beam / fan axis (as built)
BEAMS = (BAX - 1.00, BAX + 1.00)             # -2.040 / -0.040, 150 wide
BEAM_W, BEAM_SOFF = 0.15, 2.71
FAN = (BAX, -7.55)                           # existing fan, unchanged (A2b)
FAN_R = 0.66
SPOTS = (-6.10, -6.85, -7.35, -7.85, -8.35, -8.85)   # walk-in batten spots S1..S6
AIM = ("0", "W", "E", "W", "E", "0")


# =============================================================== variant study
def variant(w, d):
    px1 = JF + w + d + 0.100
    width = XE - px1
    area = width * (YN - YS)
    # position A: bed axis fixed by the dressing zone (table front 541 - 750 use zone = rails E -209)
    bxA = DT[0] - 0.750 - RAIL
    wA = (bxA - POST) - px1
    okA = wA >= 0.600 - 1e-6
    # bed centred on the headboard wall (P bedroom face -> SE nib), as A2b
    bxC = (px1 + NIB[0]) / 2
    wC = (bxC - POST) - px1
    eC = XE - (bxC + POST)
    run = "drawers / shelves / shoes" if d < 0.50 else ("shelves + end-on hang" if d < 0.55 else "full hanging (2nd hang run)")
    wb = (JY0 - (YS + 0.020) - 4 * 0.022) / 3
    rail = 5 * wb + (0.33 if d < 0.55 else 5 * (EY0 - (YS + 0.020) - 4 * 0.022) / 3)   # E600: LH + 2 DH, no drawers / shoes
    wk = (px1 - 0.1 - XW19) * 2.20 + (px1 - 0.1 - XW21) * 1.30
    return dict(w=w, d=d, px1=px1, width=width, area=area, bxA=bxA, wA=wA, okA=okA, bxC=bxC, wC=wC, eC=eC,
                run=run, rail=rail, walkin=wk)


VARIANTS = [variant(w, d) for w in (0.75, 0.80, 0.85) for d in (0.40, 0.45, 0.50, 0.60)]


# =============================================================== storage + checks for the chosen A3
def storage():
    wl = [b[0] - b[1] for b in WBAYS]; el = [b[0] - b[1] for b in EBAYS]
    hang = wl[0] + 2 * wl[1] + 2 * wl[2] + 0.33
    shelves = sum(wl) + el[0] * 3 + el[1] * 2 + el[2] * 4   # open boards excl. drawers (2.10 line incl.)
    band_v = (JF - JB) * (YS - (BLK[2] - 0.005)) * -1 * (CLG - ZB - 0.085) + (EBK - EF) * (YS - (BLK[2] - 0.005)) * -1 * (CLG - ZB - 0.085)
    return dict(bays_w=wl, bays_e=el, hang=hang, longhang=wl[0], drawers=4 + 2 + 2, shoes="12-18 (6 levels) + 3 on the W2 bench",
                shelves=shelves, band=band_v)


ST = storage()


def checks():
    c = {}
    c["passage"] = EF - JF
    c["o1"] = 0.899
    SKIM = BLK[2] - 0.005                                       # 5 lime skim on MZ-09 (A2b §1)
    c["landing_depth_W"] = SKIM - JY0; c["landing_depth_E"] = SKIM - EY0; c["landing_width"] = PX0 - XW19
    # D1 (800, hinge N jamb + 15 packer) arc vs the NEAREST point of the west run (its back corner JB at the
    # north end panel), and vs the east run front
    hx, hy = XW19 + 0.015, D1[1]
    c["d1_arc_to_W_run"] = math.hypot(JB - hx, JY0 - hy) - 0.800
    c["d1_arc_maxx"] = hx + 0.800
    c["d1_arc_to_E_run"] = EF - (hx + 0.800)
    c["bedW_posts"] = (BX - POST) - PX1; c["bedW_rails"] = (BX - RAIL) - PX1
    c["bedE_posts_to_column"] = XC - (BX + POST); c["bedE_rails_to_E_wall"] = XE - (BX + RAIL)
    c["dt_front_to_bed_rails"] = DT[0] - (BX + RAIL)
    c["stool_back_to_bed_rails"] = (STOOL[0] - STOOL[2]) - (BX + RAIL)      # seated: free strip behind the stool
    c["bed_axis_vs_ceiling_axis"] = BX - BAX
    c["seat_zone_to_NSE"] = (STOOL[1] - 0.30) - NSY[1]
    c["dt_to_FD1_opening"] = FD1N[0] - DT[3]
    c["route_bed_to_column"] = XC - (BX + POST)
    # mirror south front corner (rev 3: turned 12 deg)
    t = math.radians(MIR["turn"]); nx, ny = MIR["n"]
    sx, sy = nx - MIR["L"] * math.sin(t), ny - MIR["L"] * math.cos(t)
    fx, fy = sx - MIR["d"] * math.cos(t), sy + MIR["d"] * math.sin(t)
    c["bed_foot_to_mirror"] = math.hypot(fx - (BX + POST), fy - BEDY[1])
    c["bench_to_N_wall"] = YN - BENCH[3]
    c["NSW_to_P"] = NSW[0] - PX1; c["NSE_to_nib"] = NIB[0] - NSE[1]
    c["bed_axis_vs_headboard_wall_centre"] = BX - (PX1 + NIB[0]) / 2
    c["bed_axis_vs_room_centre"] = BX - (PX1 + XE) / 2
    c["W2_free_E"] = EF - W2[1]; c["W2_free_W"] = W2[0] - JF
    c["pocket_P_length_needed"] = (O1[1] - O1[0]) + (POCK[0] - POCK[2])
    c["P_length"] = YN - YS
    c["bedroom_width"] = XE - PX1; c["bedroom_area"] = (XE - PX1) * (YN - YS)
    c["walkin_area"] = (PX0 - XW19) * 2.20 + (PX0 - XW21) * 1.30
    c["walkin_area_r"] = math.floor(c["walkin_area"] * 100 + 0.5 + 1e-9) / 100     # 6.345 -> 6.35 (half up)
    c["W2_glass_blocked"] = 0.0
    # alternative B (north wall)
    c["B_seated_route"] = (BEDY[1]) - (DTB[2] - 0.750)
    c["B_tucked_route"] = DTB[2] - BEDY[1]
    return c


CK = checks()


# =============================================================== sheet + primitives (from draw.py)
class Sheet:
    def __init__(self, view, scale, origin):
        self.fig = plt.figure(figsize=(A3[0] / 25.4, A3[1] / 25.4))
        self.P = self.fig.add_axes([0, 0, 1, 1])
        self.P.set_xlim(0, A3[0]); self.P.set_ylim(0, A3[1]); self.P.axis("off")
        self.P.add_patch(Rectangle((10, 10), 400, 277, fill=False, lw=1.0, ec=K))
        self.scale = scale; self.m = scale / 1000.0
        if view is not None:
            v = sub(self, view, origin, scale)
            self.D, self.box = v.D, v.box


def sub(S, view, origin, scale):
    class _V: pass
    o = _V(); o.fig = S.fig; o.P = S.P; o.scale = scale; o.m = scale / 1000.0
    x0, x1, y0, y1 = view
    wmm = (x1 - x0) * 1000 / scale; hmm = (y1 - y0) * 1000 / scale
    o.box = (origin[0], origin[1], wmm, hmm)
    o.D = S.fig.add_axes([origin[0] / A3[0], origin[1] / A3[1], wmm / A3[0], hmm / A3[1]])
    o.D.set_xlim(x0, x1); o.D.set_ylim(y0, y1); o.D.axis("off"); o.D.set_zorder(2)
    return o


def R(S, x0, y0, x1, y1, z=4, **kw):
    kw.setdefault("lw", 0.5); kw.setdefault("ec", K)
    if "fc" not in kw and "fill" not in kw: kw["fill"] = False
    S.D.add_patch(Rectangle((min(x0, x1), min(y0, y1)), abs(x1 - x0), abs(y1 - y0), zorder=z, **kw))


def L(S, xs, ys, z=5, **kw):
    kw.setdefault("lw", 0.5); kw.setdefault("color", K)
    S.D.plot(xs, ys, zorder=z, **kw)


def wall(S, rect, kind="part", openings=(), axis=None, z=3):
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
            S.D.add_patch(Rectangle(r[:2], r[2], r[3], fc="#b8b8b8", ec=K, lw=0.8, zorder=z))
        elif kind == "new":
            S.D.add_patch(Rectangle(r[:2], r[2], r[3], fc=NEWC, ec=K, lw=0.8, zorder=z))
    for o in openings:
        a, b = min(o["a"], o["b"]), max(o["a"], o["b"])
        c0, c1 = (y0, y1) if axis == "x" else (x0, x1)
        t = o["t"]
        if t == "win":
            if axis == "x":
                S.D.add_patch(Rectangle((a, c0), b - a, c1 - c0, fc="white", ec=K, lw=0.5, zorder=z))
                S.D.plot([a, b], [(c0 + c1) / 2] * 2, color=K, lw=0.5, zorder=z)
                S.D.plot([a, b], [(c0 + c1) / 2 + 0.012] * 2, color=K, lw=0.3, zorder=z)
        elif t == "slide":
            cm = (c0 + c1) / 2; mid = (a + b) / 2
            S.D.plot([cm - 0.02] * 2, [a, mid + 0.05], color=K, lw=0.9, zorder=z)
            S.D.plot([cm + 0.02] * 2, [mid - 0.05, b], color=K, lw=0.9, zorder=z)
            S.D.plot([c0, c1], [a, a], color=K, lw=0.5, zorder=z); S.D.plot([c0, c1], [b, b], color=K, lw=0.5, zorder=z)
        elif t == "door":
            door(S, axis, a, b, c0, c1, o["hinge"], o["swing"], z, o.get("park"))


def door(S, axis, a, b, c0, c1, hinge, swing, z=4, park=None):
    w = b - a
    other = b if abs(hinge - a) < 1e-6 else a
    face = c1 if swing > 0 else c0
    if axis == "x":
        hx, hy = hinge, face; ox, oy = other, face
        lx, ly = hinge, face + swing * w
    else:
        hx, hy = face, hinge; ox, oy = face, other
        lx, ly = face + swing * w, hinge
    a1 = math.degrees(math.atan2(ly - hy, lx - hx)); a2 = math.degrees(math.atan2(oy - hy, ox - hx))
    lo_, hi_ = sorted([a1, a2])
    if hi_ - lo_ > 180: lo_, hi_ = hi_, lo_ + 360
    S.D.add_patch(Arc((hx, hy), 2 * w, 2 * w, theta1=lo_, theta2=hi_, color=K, lw=0.4, ls=(0, (3, 1.5)), zorder=z))
    if park is not None:   # leaf drawn at the parked angle (deg from closed)
        ang0 = math.radians(a2); sgn = 1 if (a1 - a2 + 360) % 360 < 180 else -1
        ang = ang0 + sgn * math.radians(park)
        lx, ly = hx + w * math.cos(ang), hy + w * math.sin(ang)
    S.D.plot([hx, lx], [hy, ly], color=K, lw=1.1, zorder=z + 0.1)
    if axis == "x":
        for p in (a, b): S.D.plot([p, p], [c0, c1], color=K, lw=0.5, zorder=z)
    else:
        for p in (a, b): S.D.plot([c0, c1], [p, p], color=K, lw=0.5, zorder=z)


def txt(S, x, y, s, size=6, ha="center", va="center", rot=0, weight="normal", color=K, style="normal", z=8, bg=False):
    kw = {}
    size = fs(size)
    if bg: kw["bbox"] = dict(fc="white", ec="none", pad=0.5)
    S.D.text(x, y, s, fontsize=size, ha=ha, va=va, rotation=rot, fontweight=weight, color=color, style=style, zorder=z,
             linespacing=1.1, **kw)


def tw(s, size):
    return max(len(l) for l in s.split("\n")) * size * 0.56 * PT


def dim_chain(S, pts, at, axis="h", ref=None, size=5.6, over=None, color=K, z=6, fmt=None, below=False):
    """below=True: (h only) text under the dimension line, for chains set below a floor slab"""
    over = over or {}
    size = max(size, MINDIM)
    m = S.m; tick = 1.1 * m
    pts = list(pts)
    for p in pts:
        if ref is not None:
            sgn = 1 if at > ref else -1
            if axis == "h": S.D.plot([p, p], [ref + sgn * 0.8 * m, at + sgn * 1.5 * m], color=color, lw=0.3, zorder=z, clip_on=False)
            else: S.D.plot([ref + sgn * 0.8 * m, at + sgn * 1.5 * m], [p, p], color=color, lw=0.3, zorder=z, clip_on=False)
        if axis == "h": S.D.plot([p - tick, p + tick], [at - tick, at + tick], color=color, lw=0.9, zorder=z, clip_on=False)
        else: S.D.plot([at - tick, at + tick], [p - tick, p + tick], color=color, lw=0.9, zorder=z, clip_on=False)
    if axis == "h": S.D.plot([min(pts) - 1.5 * m, max(pts) + 1.5 * m], [at, at], color=color, lw=0.35, zorder=z, clip_on=False)
    else: S.D.plot([at, at], [min(pts) - 1.5 * m, max(pts) + 1.5 * m], color=color, lw=0.35, zorder=z, clip_on=False)
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        s = fmt(a, b) if fmt else f"{abs(b - a) * 1000:.0f}"
        dx, dy = over.get(i, (0, 0))
        if dx == "skip": continue
        if not (tw(s, size) + 1.0 < abs(b - a) / m) and i not in over:
            dy = 2.6
        if axis == "h" and below:
            S.D.text((a + b) / 2 + dx * m, at - (0.6 + dy) * m, s, fontsize=size, ha="center", va="top", zorder=z + 1,
                     color=color, bbox=dict(fc="white", ec="none", pad=0.15), clip_on=False)
        elif axis == "h":
            S.D.text((a + b) / 2 + dx * m, at + (0.6 + dy) * m, s, fontsize=size, ha="center", va="bottom", zorder=z + 1,
                     color=color, bbox=dict(fc="white", ec="none", pad=0.15), clip_on=False)
        else:
            S.D.text(at - (0.6 + dy) * m, (a + b) / 2 + dx * m, s, fontsize=size, ha="right", va="center", rotation=90,
                     zorder=z + 1, color=color, bbox=dict(fc="white", ec="none", pad=0.15), clip_on=False)


def level(S, u, z, s, size=5.2, side="left"):
    """level datum marker at (u, z) with label"""
    m = S.m; size = max(size, MINDIM)
    S.D.add_patch(Polygon([(u, z), (u - 1.2 * m, z + 1.6 * m), (u + 1.2 * m, z + 1.6 * m)], closed=True, fc="white", ec=K, lw=0.4, zorder=8))
    S.D.plot([u - 3 * m, u + 3 * m], [z, z], color=K, lw=0.4, zorder=8)
    S.D.text(u + (-3.5 * m if side == "left" else 3.5 * m), z + 0.8 * m, s, fontsize=size, ha="right" if side == "left" else "left",
             va="center", zorder=8, bbox=dict(fc="white", ec="none", pad=0.15))


def leader(S, xy, xytext, s, size=5.4, ha="left", z=9, color=K):
    size = fs(size)
    S.D.annotate(s, xy=xy, xytext=xytext, fontsize=size, ha=ha, va="center", zorder=z, color=color, linespacing=1.1,
                 arrowprops=dict(arrowstyle="-", lw=0.4, color=color, shrinkA=0, shrinkB=0),
                 bbox=dict(fc="white", ec="none", pad=0.3))


def unit(S, r, kind, tag=None, tagsize=5.0, z=5):
    x0, y0, x1, y1 = r
    w, h = x1 - x0, y1 - y0
    hatch = {"drawer": "////", "shelf": "....", "shoe": "xxx"}.get(kind)
    S.D.add_patch(Rectangle((x0, y0), w, h, fc="white", ec=K, lw=0.6, hatch=hatch, zorder=z))
    if kind in ("hang", "dhang", "long"):
        xc = (x0 + x1) / 2
        S.D.plot([xc, xc], [y0 + 0.03, y1 - 0.03], color=K, lw=0.6, ls="-.", zorder=z + 1)
        if kind == "dhang":
            S.D.plot([xc + 0.03, xc + 0.03], [y0 + 0.03, y1 - 0.03], color=K, lw=0.4, ls="-.", zorder=z + 1)
        n = int(h / 0.09)
        for i in range(1, n):
            yy = y0 + i * h / n
            S.D.plot([x0 + 0.06, x1 - 0.06], [yy + 0.012, yy - 0.012], color="#555", lw=0.3, zorder=z + 1)
    if tag:
        S.D.text((x0 + x1) / 2, (y0 + y1) / 2, tag, fontsize=fs(tagsize), ha="center", va="center", rotation=90 if h > w * 1.3 else 0,
                 zorder=z + 3, bbox=dict(fc="white", ec=K, lw=0.4, boxstyle="round,pad=0.25"))


def room(S, x, y, name, sub=None, size=8):
    size = max(size, MINPT + 2)
    S.D.text(x, y, name, fontsize=size, fontweight="bold", ha="center", va="bottom", zorder=8, bbox=dict(fc="white", ec="none", pad=0.3))
    if sub:
        S.D.text(x, y - 0.6 * S.m, sub, fontsize=size - 2, ha="center", va="top", zorder=8, bbox=dict(fc="white", ec="none", pad=0.3), linespacing=1.1)


def box(S, r, label=None, z=4, size=5.0, fc="white"):
    x0, y0, x1, y1 = r
    S.D.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=fc, ec=K, lw=0.5, zorder=z))
    S.D.plot([x0, x1], [y0, y1], color="#888", lw=0.25, zorder=z); S.D.plot([x0, x1], [y1, y0], color="#888", lw=0.25, zorder=z)
    if label: txt(S, (x0 + x1) / 2, (y0 + y1) / 2, label, size=size, bg=True)


def lamp(S, x, y, r=0.06, tag=None, dx=0.0, dy=0.0, size=5.0, fc="white"):
    S.D.add_patch(Circle((x, y), r, fc=fc, ec=AMB, lw=0.8, zorder=7))
    k = r * 0.7
    S.D.plot([x - k, x + k], [y - k, y + k], color=AMB, lw=0.5, zorder=7.1); S.D.plot([x - k, x + k], [y + k, y - k], color=AMB, lw=0.5, zorder=7.1)
    if tag: txt(S, x + dx, y + dy, tag, size=size, color=AMB, weight="bold", bg=True, z=9)


def cut_mark(S, x0, x1, y0, y1, label, look):
    """section line from (x0,y0) to (x1,y1); look=(dx,dy) direction of view"""
    S.D.plot([x0, x1], [y0, y1], color=K, lw=0.35, ls=(0, (8, 2, 1, 2)), zorder=6.9)
    for (x, y) in ((x0, y0), (x1, y1)):
        S.D.annotate("", xy=(x + look[0] * 0.25, y + look[1] * 0.25), xytext=(x, y), arrowprops=dict(arrowstyle="-|>", lw=0.9, color=K), zorder=9)
        S.D.text(x - look[0] * 0.13, y - look[1] * 0.13, label, fontsize=6.5, fontweight="bold", ha="center", va="center", zorder=9,
                 bbox=dict(boxstyle="circle,pad=0.2", fc="white", ec=K, lw=0.6))


def brk(S, a, b0, b1, axis="v", side=1, depth=3.0, z=8.5):
    """break line at x=a (axis 'v') or y=a ('h') from b0 to b1; content on `side` (+1 / -1) of it is masked out
    for `depth` m. Zig-zag in the middle, as drawing convention for a cropped view."""
    m = S.m; zz = 1.6 * m
    bm = (b0 + b1) / 2
    seq = [b0, bm - zz, bm - zz / 2, bm + zz / 2, bm + zz, b1]
    off = [0, 0, zz, -zz, 0, 0]
    if axis == "v":
        lo = a if side > 0 else a - depth
        S.D.add_patch(Rectangle((lo, b0), depth, b1 - b0, fc="white", ec="none", zorder=z))
        S.D.plot([a + o for o in off], seq, color=K, lw=0.5, zorder=z + 0.1)
    else:
        lo = a if side > 0 else a - depth
        S.D.add_patch(Rectangle((b0, lo), b1 - b0, depth, fc="white", ec="none", zorder=z))
        S.D.plot(seq, [a + o for o in off], color=K, lw=0.5, zorder=z + 0.1)


# ------------------------------------------------------------- paper furniture
def title_block(S, sheet_title, scale_txt, no, of=6):
    P = S.P
    x0, y0, w, h = 262, 10, 148, 48
    P.add_patch(Rectangle((x0, y0), w, h, fc="white", lw=1.0, ec=K, zorder=20))
    for yy in (34, 22, 9):
        P.plot([x0, x0 + w], [y0 + yy, y0 + yy], color=K, lw=0.5, zorder=21)
    for xx in (40, 80, 112):
        P.plot([x0 + xx, x0 + xx], [y0 + 9, y0 + 22], color=K, lw=0.5, zorder=21)
    P.text(x0 + 3, y0 + 43.5, PROJECT, fontsize=8.6, fontweight="bold", va="center", zorder=22)
    P.text(x0 + 3, y0 + 37.5, "Rustic modern Indian · antique brass #c0a066 · 2700 K · teak", fontsize=6.5, va="center", color="#333", zorder=22)
    P.text(x0 + 3, y0 + 28.5, sheet_title, fontsize=7.6, fontweight="bold", va="center", zorder=22)
    for i, (k, v) in enumerate((("SCALE", scale_txt), ("DATE", DATE), ("SHEET", f"{no}"), ("OF", f"{of}"))):
        xx = x0 + 2 + (0, 40, 80, 112)[i]
        P.text(xx, y0 + 19.5, k, fontsize=6.0, color="#444", va="center", zorder=22)
        P.text(xx, y0 + 13.5, v, fontsize=7.4, fontweight="bold", va="center", zorder=22)
    P.text(x0 + 3, y0 + 6.2, f"REV {REV}", fontsize=6.5, va="center", color="#8a1f11", fontweight="bold", zorder=22)
    P.text(x0 + 3, y0 + 2.6, "NOT FOR CONSTRUCTION UNTIL SITE CHECKS (FEASIBILITY_A3 §9). mm to finished faces.", fontsize=5.8,
           va="center", zorder=22)


def north_arrow(S, x, y, r=6):
    P = S.P
    P.add_patch(Circle((x, y), r, fill=False, lw=0.7, ec=K))
    P.add_patch(Polygon([(x, y + r * 0.95), (x - r * 0.35, y - r * 0.6), (x, y - r * 0.3)], closed=True, fc=K, ec=K, lw=0.5))
    P.add_patch(Polygon([(x, y + r * 0.95), (x + r * 0.35, y - r * 0.6), (x, y - r * 0.3)], closed=True, fc="white", ec=K, lw=0.5))
    P.text(x, y + r + 2.4, "N", fontsize=9, fontweight="bold", ha="center", va="center")


def scale_bar(S, x, y, scale, metres=2, step=0.5, label=None):
    P = S.P
    u = 1000 / scale
    n = int(round(metres / step))
    for i in range(n):
        P.add_patch(Rectangle((x + i * step * u, y), step * u, 1.5, fc=K if i % 2 == 0 else "white", ec=K, lw=0.5))
        P.text(x + i * step * u, y - 1.0, f"{int(round(i * step * 1000))}", fontsize=6.0, ha="center", va="top")
    P.text(x + metres * u, y - 1.0, f"{int(metres * 1000)} mm", fontsize=6.0, ha="center", va="top")
    P.text(x, y + 2.8, label or f"SCALE 1:{scale} @ A3", fontsize=6, fontweight="bold", va="bottom")


def legend(S, x, y, items, title="LEGEND", rowh=4.6, size=5.6):
    P = S.P
    size = fs(size)
    P.text(x, y, title, fontsize=7, fontweight="bold", va="top")
    yy = y - 6
    for kind, lab in items:
        sx, sy, sw, sh = x, yy - 1.5, 9, 3.0
        if kind == "struct": P.add_patch(Rectangle((sx, sy), sw, sh, fc="white", ec=K, lw=0.8, hatch="////"))
        elif kind == "part": P.add_patch(Rectangle((sx, sy), sw, sh, fc="#b8b8b8", ec=K, lw=0.6))
        elif kind == "new": P.add_patch(Rectangle((sx, sy), sw, sh, fc=NEWC, ec=K, lw=0.6))
        elif kind == "win":
            P.add_patch(Rectangle((sx, sy + 0.8), sw, 1.4, fc="white", ec=K, lw=0.5)); P.plot([sx, sx + sw], [yy, yy], color=K, lw=0.5)
        elif kind == "door":
            P.plot([sx + 1, sx + 1], [sy - 0.5, sy + sh + 0.6], color=K, lw=1.0)
            P.add_patch(Arc((sx + 1, sy - 0.5), 2 * (sh + 1.1), 2 * (sh + 1.1), theta1=0, theta2=90, lw=0.4, ls=(0, (3, 1.5))))
        elif kind in ("hang", "dhang"):
            P.add_patch(Rectangle((sx, sy), sw, sh, fc="white", ec=K, lw=0.6))
            P.plot([sx + 0.5, sx + sw - 0.5], [yy, yy], color=K, lw=0.6, ls="-.")
        elif kind in ("drawer", "shelf", "shoe"):
            P.add_patch(Rectangle((sx, sy), sw, sh, fc="white", ec=K, lw=0.6, hatch={"drawer": "////", "shelf": "....", "shoe": "xxx"}[kind]))
        elif kind == "zone":
            P.add_patch(Rectangle((sx, sy), sw, sh, fc="#e7f0e2", ec="#3d6b35", lw=0.5, ls=(0, (2, 1.5))))
        elif kind == "over":
            P.add_patch(Rectangle((sx, sy), sw, sh, fill=False, ec=K, lw=0.6, ls=(0, (5, 1.5, 1, 1.5))))
        elif kind == "strip":
            P.plot([sx, sx + sw], [yy, yy], color=AMB, lw=1.0, ls=(0, (3, 1)))
        elif kind == "lamp":
            P.add_patch(Circle((sx + 4.5, yy), 1.4, fc="white", ec=AMB, lw=0.8))
            P.plot([sx + 3.5, sx + 5.5], [yy - 1, yy + 1], color=AMB, lw=0.5); P.plot([sx + 3.5, sx + 5.5], [yy + 1, yy - 1], color=AMB, lw=0.5)
        elif kind == "mirror": P.plot([sx, sx + sw], [yy, yy], color=K, lw=2.0)
        elif kind == "furn":
            P.add_patch(Rectangle((sx, sy), sw, sh, fc="white", ec=K, lw=0.5)); P.plot([sx, sx + sw], [sy, sy + sh], color="#888", lw=0.25)
        elif kind == "assumed":
            P.add_patch(Rectangle((sx, sy), sw, sh, fill=False, ec="#7a3d97", lw=0.7, ls=(0, (1.5, 1.2))))
        elif kind == "opt":
            P.add_patch(Rectangle((sx, sy), sw, sh, fill=False, ec=OPT, lw=0.8, ls=(0, (1, 1))))
        elif kind == "alt":
            P.add_patch(Rectangle((sx, sy), sw, sh, fill=False, ec="#1f4e9e", lw=0.8, ls=(0, (4, 1.5))))
        elif kind == "sock":
            P.add_patch(Circle((sx + 4.5, yy), 1.3, fc="white", ec=K, lw=0.6)); P.plot([sx + 3.2, sx + 5.8], [yy, yy], color=K, lw=0.6)
        elif kind == "sw":
            P.text(sx + 4.5, yy, "S", fontsize=6, ha="center", va="center", fontweight="bold")
        P.text(x + 12, yy, lab, fontsize=size, va="center")
        yy -= rowh
    return yy


def notes(S, x, y, title, lines, size=5.6, lh=3.0, width=None):
    P = S.P
    size = fs(size); lh = max(lh, size * 0.3528 * 1.35)
    P.text(x, y, title, fontsize=7, fontweight="bold", va="top")
    yy = y - 5
    for s in lines:
        P.text(x, yy, s, fontsize=size, va="top", linespacing=1.15)
        yy -= lh * (s.count("\n") + 1) + 0.6
    return yy


def table(S, x, y, cols, rows, widths, size=5.4, rowh=4.0, head=True, hl=None):
    P = S.P
    size = fs(size); rowh = max(rowh, size * 0.3528 * 1.75)
    tw_ = sum(widths); yy = y
    allrows = ([cols] if head else []) + rows
    for ri, row in enumerate(allrows):
        nlines = max(str(c).count("\n") + 1 for c in row)
        rh = rowh + (nlines - 1) * size * 0.3528 * 1.2
        fc = "#e6e6e6" if (ri == 0 and head) else ("#fff4c8" if hl is not None and ri - (1 if head else 0) in hl else "white")
        P.add_patch(Rectangle((x, yy - rh), tw_, rh, fc=fc, ec=K, lw=0.35))
        xx = x
        for ci, c in enumerate(row):
            P.text(xx + 1.0, yy - rh / 2, str(c), fontsize=size, va="center", linespacing=1.05,
                   fontweight="bold" if (ri == 0 and head) else "normal")
            xx += widths[ci]
        yy -= rh
    xx = x
    for wdt in widths[:-1]:
        xx += wdt
        P.plot([xx, xx], [y, yy], color=K, lw=0.35)
    return yy


def view_title(S, x, y, n, title, scale_txt):
    P = S.P
    P.add_patch(Circle((x + 3.2, y + 1.2), 3.2, fill=False, ec=K, lw=0.7))
    P.text(x + 3.2, y + 1.2, str(n), fontsize=7, fontweight="bold", ha="center", va="center")
    P.text(x + 8.5, y + 1.2, title, fontsize=7.2, fontweight="bold", va="center")
    wt = len(title) * 7.2 * 0.68 * PT
    P.plot([x + 8.5, x + 8.5 + wt], [y - 1.4, y - 1.4], color=K, lw=0.6)
    P.text(x + 10.5 + wt, y + 1.0, scale_txt, fontsize=MINPT, va="center", color="#333")


def view_title2(S, x, y, n, l1, l2, scale_txt):
    """compact view title in 3 lines (for narrow gaps beside a view)"""
    P = S.P
    P.add_patch(Circle((x + 3.2, y), 3.2, fill=False, ec=K, lw=0.7))
    P.text(x + 3.2, y, str(n), fontsize=7, fontweight="bold", ha="center", va="center")
    P.text(x + 8.5, y + 1.6, l1, fontsize=7.2, fontweight="bold", va="center")
    P.text(x + 8.5, y - 1.8, l2, fontsize=7.2, fontweight="bold", va="center")
    P.plot([x + 8.5, x + 8.5 + len(max(l1, l2, key=len)) * 7.2 * 0.62 * PT], [y - 3.9, y - 3.9], color=K, lw=0.6)
    P.text(x + 8.5, y - 6.2, scale_txt, fontsize=MINPT, va="center", color="#333")


def save(S, name, pdf):
    S.fig.savefig(os.path.join(HERE, f"{name}.png"), dpi=DPI)
    pdf.savefig(S.fig)
    plt.close(S.fig)


# =============================================================== plan building blocks
def shell(S, bath=True, family=False, outside=True):
    wall(S, WALLS[18]["rect"], "part", [dict(t="door", a=ENTRY[0], b=ENTRY[1], hinge=ENTRY[1], swing=-1, park=84)], axis="x")
    wall(S, WALLS[19]["rect"], "part", [dict(t="door", a=D1[0], b=D1[1], hinge=D1[1], swing=1, park=84)], axis="y")
    wall(S, WALLS[21]["rect"], "struct", axis="y")
    wall(S, WALLS[22]["rect"], "struct", [dict(t="win", a=W2[0], b=W2[1])], axis="x")
    wall(S, WALLS[23]["rect"], "struct", [dict(t="slide", a=FD1[0], b=FD1[1])], axis="y")
    wall(S, [BLK[0], BLK[2], BLK[1], -5.3625], "struct", axis="x", z=3.5)     # MZ-09
    wall(S, [XC, COLY, XE, YN], "struct", axis="y", z=3.5)                     # MZ-12
    wall(S, list(NIB), "struct", axis="x", z=3.5)                              # SE nib
    if bath:
        wall(S, WALLS[20]["rect"], "struct", [dict(t="win", a=-7.869, b=-6.969)], axis="x")
        wall(S, WALLS[1]["rect"][:3] + [-5.3625], "struct", axis="y")
        wall(S, WALLS[38]["rect"], "part", axis="x")
    if family:
        wall(S, [WALLS[17]["rect"][0], -5.3625, WALLS[17]["rect"][2], -4.6], "part", axis="y")
        wall(S, [1.031, -5.3625, 1.231, -4.6], "struct", axis="y")
    if outside:
        D = S.D
        D.add_patch(Rectangle((-5.119, -9.8325), 0.90, 0.61, fc="white", ec=K, lw=0.5, zorder=3))
        D.add_patch(Rectangle((-5.009, -9.7225), 0.68, 0.50, fill=False, ec=K, lw=0.4, zorder=3))
        D.plot([-5.009, -4.329], [-9.7225, -9.2225], color="#777", lw=0.3, zorder=3); D.plot([-5.009, -4.329], [-9.2225, -9.7225], color="#777", lw=0.3, zorder=3)
        D.add_patch(Rectangle((-3.619, -9.8325), 4.65, 0.61, fc="white", ec=K, lw=0.5, zorder=3))
        D.add_patch(Rectangle((-3.509, -9.7225), 4.43, 0.50, fill=False, ec=K, lw=0.4, zorder=3))
        D.plot([-3.509, 0.921], [-9.7225, -9.2225], color="#777", lw=0.3, zorder=3); D.plot([-3.509, 0.921], [-9.2225, -9.7225], color="#777", lw=0.3, zorder=3)
        for i in (34, 35):
            wall(S, WALLS[i]["rect"], "part")


def partition(S):
    """partition P (new 100) with the steel pocket (63 cavity, 35 leaf stowed), O1 liners, notch fill."""
    D = S.D
    wall(S, [PX0, YS, PX1, POCK[2]], "new", axis="y", z=4)
    wall(S, [PX0, O1[1], PX1, YN], "new", axis="y", z=4)
    for xa in (PX0, PX1 - SK):
        D.add_patch(Rectangle((xa, POCK[2]), SK, O1[0] - POCK[2], fc=NEWC, ec=K, lw=0.4, zorder=4))
    D.add_patch(Rectangle((PX0 + SK, POCK[2]), PX1 - PX0 - 2 * SK, POCK[2] - POCK[1], fc=NEWC, ec=K, lw=0.3, zorder=4))
    D.add_patch(Rectangle((PX0 + SK, POCK[1]), PX1 - PX0 - 2 * SK, O1[0] - POCK[1], fc="white", ec=K, lw=0.3, zorder=4))
    D.plot([(PX0 + PX1) / 2] * 2, [POCK[1] + 0.02, O1[0] + 0.005], color=K, lw=1.3, ls=(0, (3, 1)), zorder=5)
    for x in (PX0, PX1):
        D.plot([x, x], [O1[0], O1[1]], color=K, lw=0.4, ls=(0, (4, 2)), zorder=4)
    for y in O1:
        D.plot([PX0, PX1], [y, y], color=K, lw=0.5, zorder=4)
    wall(S, [BLK[1], BLK[2], PX0, YN], "new", axis="x", z=4)       # notch fill (block face line)


def walkin(S, labels=True, overhead=True, lights=True):
    D = S.D
    # west: cavity / battens behind the run (N of the bath wall step) and 20 scribe at S wall
    D.add_patch(Rectangle((XW19, -7.8125), JB - XW19, JY0 + 7.8125, fill=False, ec="#666", lw=0.3, hatch="..", zorder=3.5))
    D.add_patch(Rectangle((XW21, YS), JB - XW21, -7.8125 - YS, fc="#d8c2a0", ec=K, lw=0.3, zorder=4.5))
    for y0, y1 in WP:
        D.add_patch(Rectangle((JB, y1), JF - JB, y0 - y1, fc=NEWC, ec=K, lw=0.3, zorder=6))
    kinds = ("long", "dhang", "dhang")
    for (y0, y1), k, nm in zip(WBAYS, kinds, WNAMES):
        unit(S, [JB, y1, JF, y0], k, None)
        if labels:
            lab = {"long": "LONG HANG", "dhang": "DOUBLE HANG"}[k]
            D.text((JB + JF) / 2, (y0 + y1) / 2, f"{nm} · {abs(y0 - y1) * 1000:.0f} · {lab}", fontsize=MINPT, ha="center", va="center",
                   rotation=90, zorder=8, bbox=dict(fc="white", ec=K, lw=0.4, boxstyle="round,pad=0.2"))
    # east run (400 to P, own 12 removable back 6 off P)
    D.add_patch(Rectangle((EBK - 0.012, YS + 0.020), 0.012, EY0 - YS - 0.020, fc="#d8c2a0", ec=K, lw=0.3, zorder=6))
    for y0, y1 in EP:
        D.add_patch(Rectangle((EF, y1), EBK - 0.012 - EF, y0 - y1, fc=NEWC, ec=K, lw=0.3, zorder=6))
    D.add_patch(Rectangle((EF, YS), PX0 - EF, 0.020, fc="#d8c2a0", ec=K, lw=0.3, zorder=4.5))
    ek = ("drawer", "shoe", "shelf")
    elab = ("4 DRAWERS", "SHOES + RAIL", "2 DRAWERS")
    for (y0, y1), k, nm, lb in zip(EBAYS, ek, ENAMES, elab):
        unit(S, [EF, y1, EBK - 0.012, y0], k, None)
        if labels:
            D.text((EF + EBK) / 2, (y0 + y1) / 2, f"{nm} · {abs(y0 - y1) * 1000:.0f} · {lb}", fontsize=MINPT, ha="center", va="center",
                   rotation=90, zorder=8, bbox=dict(fc="white", ec=K, lw=0.4, boxstyle="round,pad=0.2"))
    yc = (EBAYS[1][0] + EBAYS[1][1]) / 2 + 0.25
    D.plot([EF + 0.03, EBK - 0.037], [yc, yc], color=K, lw=0.8, ls="-.", zorder=6.5)   # end-on rail
    # plinth recess
    D.plot([JF - 0.05] * 2, [YS + 0.022, JY0 - 0.022], color="#888", lw=0.3, ls=(0, (2, 2)), zorder=6.5)
    D.plot([EF + 0.05] * 2, [YS + 0.022, EY0 - 0.022], color="#888", lw=0.3, ls=(0, (2, 2)), zorder=6.5)
    # optional low bench under W2 (top 280, below the 300 sill)
    D.add_patch(Rectangle((JF + 0.01, YS), EF - JF - 0.02, 0.35, fc="white", ec=OPT, lw=0.7, ls=(0, (1, 1)), zorder=6.4))
    if overhead:
        for x0, x1 in ((JB, JF), (EF, EBK)):
            D.add_patch(Rectangle((x0, YS), x1 - x0, BLK[2] - 0.005 - YS, fill=False, ec=K, lw=0.6, ls=(0, (5, 1.5, 1, 1.5)), zorder=6.2))
        D.add_patch(Rectangle((XAX - 0.045, YS + 0.05), 0.09, BLK[2] - 0.055 - YS - 0.05, fill=False, ec="#7a5a3a", lw=0.5, ls=(0, (6, 2)), zorder=6.3))
    if lights:
        for y in SPOTS:
            D.add_patch(Circle((XAX, y), 0.031, fill=False, ec=AMB, lw=0.6, ls=(0, (2, 1.2)), zorder=7))
        D.plot([JF - 0.02] * 2, [YS + 0.03, JY0 - 0.03], color=AMB, lw=1.0, ls=(0, (3, 1)), zorder=6.6)
        D.plot([EF + 0.02] * 2, [YS + 0.03, EY0 - 0.03], color=AMB, lw=1.0, ls=(0, (3, 1)), zorder=6.6)
    # D1 brass wall stop
    D.add_patch(Rectangle((-4.12 - 0.011, BLK[2] - 0.08), 0.022, 0.075, fc=BRASS, ec=K, lw=0.3, zorder=6.1))


def bed_s(S, x0, y0, x1, y1, z=4):
    D = S.D
    D.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="white", ec=K, lw=0.6, zorder=z))
    i = 0.06
    D.add_patch(Rectangle((x0 + i, y0 + i), x1 - x0 - 2 * i, y1 - y0 - 2 * i, fill=False, ec="#666", lw=0.3, zorder=z))
    xc = (x0 + x1) / 2
    for px in ((x0 + 0.12, xc - 0.05), (xc + 0.05, x1 - 0.12)):
        D.add_patch(FancyBboxPatch((px[0], y0 + 0.14), px[1] - px[0], 0.28, boxstyle="round,pad=0.0,rounding_size=0.05",
                                   fc="white", ec="#555", lw=0.35, zorder=z + 0.5))
    D.plot([x0, x1], [y0 + 0.75, y0 + 0.95], color="#777", lw=0.3, zorder=z)


def mirror_poly():
    t = math.radians(MIR["turn"]); nx, ny = MIR["n"]
    sx, sy = nx - MIR["L"] * math.sin(t), ny - MIR["L"] * math.cos(t)
    n = (-math.cos(t), math.sin(t))
    d = MIR["d"]
    return [(nx, ny), (sx, sy), (sx + d * n[0], sy + d * n[1]), (nx + d * n[0], ny + d * n[1])]


def bedroom(S, labels=True, posB=True, zones=True):
    D = S.D
    D.add_patch(Rectangle((BX - HB, YS), 2 * HB, BEDY[0] - YS, fc="#d9d3b8", ec=K, lw=0.4, zorder=4))   # headboard panel
    bed_s(S, BX - RAIL, BEDY[0], BX + RAIL, BEDY[1])
    for xp in (BX - POST, BX + POST - 0.067):
        D.add_patch(Rectangle((xp, BEDY[1] - 0.067), 0.067, 0.067, fc="#8a5a30", ec=K, lw=0.4, zorder=5))
    for (a, c) in (NSW, NSE):
        box(S, [a, NSY[0], c, NSY[1]], "NS" if labels else None)
    D.add_patch(Rectangle((BENCH[0], BENCH[1]), BENCH[2] - BENCH[0], BENCH[3] - BENCH[1], fc="white", ec=K, lw=0.5, zorder=4))
    if labels: txt(S, BX, (BENCH[1] + BENCH[3]) / 2, "bench", size=5.0)
    # full-length mirror on MZ-12 (A2b rev 3) + door D brass stop
    D.add_patch(Polygon(mirror_poly(), closed=True, fc="#cfdde6", ec=K, lw=0.7, zorder=6))
    D.add_patch(Rectangle((XC - 0.087, DSTOP_Y - 0.01), 0.087, 0.02, fc=BRASS, ec=K, lw=0.3, zorder=6))
    # FD1 sheer stacked S
    D.add_patch(Rectangle((SHEER[0], SHEER[2]), SHEER[1] - SHEER[0], SHEER[3] - SHEER[2], fc="#f4eee2", ec="#888", lw=0.4, hatch="....", zorder=5.5))
    # dressing table A
    x0, x1, y0, y1 = DT
    D.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=TEAK, ec=K, lw=0.8, zorder=6.6))
    ym = (y0 + y1) / 2
    D.plot([x1 - 0.10] * 2, [ym - 0.17, ym + 0.17], color=K, lw=1.8, zorder=6.8)           # swing mirror 340
    D.add_patch(Circle((STOOL[0], STOOL[1]), STOOL[2], fc="#e9c7b8", ec=K, lw=0.6, ls=(0, (3, 1)), zorder=6.7))
    if zones:
        D.add_patch(Rectangle((BX + RAIL, -8.60), x0 - (BX + RAIL), 0.60, fc="#e7f0e2", ec="#3d6b35", lw=0.5, ls=(0, (2, 1.5)), alpha=0.8, zorder=6.5))
    # socket on the SE nib N face
    D.add_patch(Circle((SOCK[0], SOCK[1] + 0.035), 0.03, fc="white", ec=K, lw=0.6, zorder=7))
    D.plot([SOCK[0] - 0.03, SOCK[0] + 0.03], [SOCK[1] + 0.035] * 2, color=K, lw=0.6, zorder=7.1)
    if posB:
        bx0, bx1, by0, by1 = DTB
        D.add_patch(Rectangle((bx0, by0), bx1 - bx0, by1 - by0, fill=False, ec="#1f4e9e", lw=0.8, ls=(0, (4, 1.5)), zorder=6.6))
        D.add_patch(Circle(((bx0 + bx1) / 2, by0 - 0.25), 0.20, fill=False, ec="#1f4e9e", lw=0.6, ls=(0, (4, 1.5)), zorder=6.6))


# =============================================================== SHEET 1: key plan 1:50 + variants
def sheet1(pdf):
    S = Sheet(view=(-8.25, 2.65, -10.05, -4.95), scale=50, origin=(16, 170))
    D = S.D
    shell(S, bath=True, family=True)
    partition(S); walkin(S, labels=False, overhead=False, lights=False); bedroom(S, labels=True)
    # bath (unchanged) - fixtures not redrawn
    room(S, -6.45, -6.45, "MASTER BATH", "unchanged · 2850 x 2350 = 6.70 m²", size=7)
    room(S, -1.25, -6.12, "MASTER BEDROOM", f"{CK['bedroom_width']*1000:.0f} x 3650 = {CK['bedroom_area']:.2f} m²\n(A2b: 3800 x 3650 = 13.87 m²)", size=7.5)
    txt(S, XAX, -7.02, f"WALK-IN\nwardrobe\nonly\n{CK['walkin_area_r']:.2f} m²", size=6.5, weight="bold", bg=True)
    txt(S, 1.83, -8.10, "MASTER\nBALCONY", size=5.4, weight="bold")
    txt(S, -1.3, -5.10, "FAMILY LOUNGE (part)", size=5.6, weight="bold")
    txt(S, -6.6, -5.10, "BEDROOM 2 (part)", size=5.6, weight="bold")
    txt(S, -1.25, -7.50, "KING BED  axis −1250", size=6.5, bg=True)
    # dimensions (clearances)
    dim_chain(S, [PX1, BX - POST, BX + POST, XC, XE], -7.12, "h", size=5.2, over={3: (1.6, 2.6)})
    xm = (BX + RAIL + STOOL[0] - STOOL[2]) / 2
    dim_chain(S, [BX + RAIL, DT[0]], -8.06, "h", size=5.0, over={0: ((xm - (BX + RAIL + DT[0]) / 2) / S.m, 0)})
    dim_chain(S, [BX + RAIL, STOOL[0] - STOOL[2]], -8.52, "h", size=5.0, over={0: (0, 0)})
    dim_chain(S, [BENCH[3], YN], -2.35, "v", size=5.0, over={0: (0, 0)})
    dim_chain(S, [BEDY[1], YN], 0.02, "v", size=5.0, over={0: (0, 0)})
    dim_chain(S, [JF, EF], -7.75, "h", size=5.0, over={0: (0, 0)})
    dim_chain(S, [XW21, PX0, PX1, XE], -10.00, "h", ref=-9.8325, size=5.2, over={1: (0, 2.6)})
    dim_chain(S, [YS, YN], 2.55, "v", ref=1.231, size=5.2)
    # route arrows
    for pts, lab in (([(0.55, -5.60), (0.40, -6.55), (0.40, -7.40), (0.95, -7.40)], "→ FD1"),
                     ([(0.30, -5.75), (-2.0, -5.98), (-3.2, -5.98), (-4.6, -5.98), (-4.85, -5.94)], "→ walk-in → D1")):
        xs, ys = zip(*pts)
        D.plot(xs, ys, color="#1d7a3a", lw=0.9, ls=(0, (1, 1.2)), zorder=8)
        D.annotate("", xy=pts[-1], xytext=pts[-2], arrowprops=dict(arrowstyle="-|>", color="#1d7a3a", lw=0.9), zorder=8)
    txt(S, -3.98, -6.25, "route bedroom → walk-in\n→ ensuite (D1)", size=6.5, color="#1d7a3a", bg=True)
    leader(S, (DT[0] + 0.05, DT[2] + 0.05), (1.25, -9.62),
           "A: dressing table 800 x 400 at FD1 (chosen)\ntable front → bed rails 750; seated: 300 behind\nthe stool, so the E bedside route is blocked in use", size=6.5)
    leader(S, (DTB[0] + 0.3, DTB[3]), (-2.2, -4.78), "B: alternative on N wall (bench removed)", size=6.5, color="#1f4e9e")
    leader(S, ((PX0 + PX1) / 2, -8.4), (-7.95, -8.45), "partition P moved 200 W\n(pocket door kept)", size=6.5)
    leader(S, (-2.6, -9.40), (-7.95, -9.25), "external ledge + solid 110 wall\n(WD-04), unchanged", size=6.5)
    cut_mark(S, -5.15, -1.25, -7.80, -7.80, "A", (0, 1))
    cut_mark(S, XAX, XAX, -9.45, -5.15, "B", (-1, 0))
    north_arrow(S, 398, 270)
    scale_bar(S, 300, 176, 50, metres=4, step=1)
    legend(S, 300, 278, [("struct", "Existing RCC / external wall"), ("part", "Existing partition"),
                         ("new", "New partition P 100 / notch fill"), ("door", "Door + swing"), ("win", "Window W2"),
                         ("hang", "Hanging"), ("drawer", "Drawers"), ("shoe", "Shoes"), ("shelf", "Shelves"),
                         ("zone", "Dressing use zone 750"), ("alt", "Alternative B (not chosen)"),
                         ("opt", "Optional bench under W2"),
                         ("mirror", "Full-length mirror (MZ-12)")], rowh=4.3, size=5.2)
    # variants table
    rows, hl = [], []
    for i, v in enumerate(VARIANTS):
        chosen = abs(v["w"] - PASS) < 1e-6 and abs(v["d"] - EDEP) < 1e-6
        if chosen: hl.append(i)
        rows.append([f"{v['w']*1000:.0f}", f"{v['d']*1000:.0f}", f"{v['px1']*1000:.0f}", f"{v['width']*1000:.0f} / {v['area']:.2f}",
                     f"{(v['width'] - A2B['bedroom'])*1000:+.0f}", v["run"], f"{v['rail']:.2f}",
                     f"{v['wA']*1000:.0f} " + ("✓" if v["okA"] else "✗ (<600)"),
                     f"{v['wC']*1000:.0f} / {v['eC']*1000:.0f}", "CHOSEN" if chosen else ("dressing A fails" if not v["okA"] else "")])
    rows.append(["950", "400", "−2769", "3800 / 13.87", "A2b", "drawers / shelves / shoes", "2.63", "— (alcove)", "639 / 987", "A2b rev 3"])
    S.P.text(16, 163, "VARIANTS TESTED (west run 580 fixed, front x −4219; P 100; bed 2174 over posts)", fontsize=7, fontweight="bold", va="top")
    table(S, 16, 158, ["Passage", "E run", "P bed face x", "Bedroom W / m²", "vs A2b", "East run use", "Rail m",
                       "Dressing A: bed W side", "Bed on wall centre W / E", "Result"],
          rows, [15, 13, 21, 27, 14, 40, 14, 38, 40, 28], size=5.0, rowh=3.85, hl=hl)
    notes(S, 16, 98, "HOW TO READ THE TABLE", [
        "Dressing A needs 750 clear from the table front (x 541) to the bed rails, so the bed axis is fixed at −1250 whatever the passage;",
        "the west bed side (posts → P) must then stay ≥ 600. Only passage 750 + east run 400 achieves this (632). Every other",
        "combination puts P further east and fails the west side, or (east run 600) gives no bedroom gain over A2b at all.",
        "'Bed on wall centre' = the A2b rule (bed centred between P and the SE nib) if the dressing table goes to position B instead.",
    ], size=5.2, lh=2.7)
    notes(S, 16, 76, "KEY NUMBERS (A3 chosen)", [
        f"Bedroom {CK['bedroom_width']*1000:.0f} x 3650 = {CK['bedroom_area']:.2f} m² (+{(CK['bedroom_width']-3.8)*1000:.0f} mm, +{CK['bedroom_area']-13.87:.2f} m² vs A2b). Walk-in {CK['walkin_area_r']:.2f} m² (A2b 7.05).",
        f"Passage {CK['passage']*1000:.0f} clear, runs on both sides for the full 2.6 m to the south wall; W2 free: {CK['W2_free_W']*1000:.0f} W / {CK['W2_free_E']*1000:.0f} E.",
        f"Bed sides: W {CK['bedW_posts']*1000:.0f} (posts) / {CK['bedW_rails']*1000:.0f} (rails); E posts → column {CK['bedE_posts_to_column']*1000:.0f}. Bed foot → mirror {CK['bed_foot_to_mirror']*1000:.0f}.",
        f"Dressing A: table front → bed rails {CK['dt_front_to_bed_rails']*1000:.0f} (≥ 750); seated, stool back → rails only {CK['stool_back_to_bed_rails']*1000:.0f}: E bedside route blocked while in use.",
        f"Table → FD1 way-out {CK['dt_to_FD1_opening']*1000:.0f}; seat zone → E nightstand {CK['seat_zone_to_NSE']*1000:.0f}. Ceiling beams + fan stay as built on −1040 (bed 210 W of them).",
        f"Hanging rail {ST['hang']:.2f} m (A2b 2.63); drawers 6 in the walk-in + 2 in the dressing table (A2b 4 + 2); shoes {ST['shoes']}; open shelf {ST['shelves']:.1f} m.",
        f"Route bedroom → O1 → landing → D1 unchanged (landing 1850 x {CK['landing_depth_W']*1000:.0f} to the skim); D1 swing clears the west run by {CK['d1_arc_to_W_run']*1000:.0f} (A2b built 124).",
    ], size=5.2, lh=2.7)
    title_block(S, "A3-1  Key plan: master suite + variants", "1:50", "A3-1")
    save(S, "A3-1_key_plan", pdf)


# =============================================================== SHEET 2: walk-in enlarged plan 1:25
def sheet2(pdf):
    S = Sheet(view=(-5.30, -2.30, -10.25, -5.15), scale=25, origin=(18, 58))
    D = S.D
    shell(S, bath=False, outside=True)
    wall(S, [-6.2, -7.9625, -5.019, -7.8125], "struct", axis="x")
    wall(S, [-5.30, -5.4625, -5.019, -5.3625], "part", axis="x")
    partition(S); walkin(S, labels=True)
    # bedroom edge (nightstand W, bed rail)
    box(S, [NSW[0], NSY[0], NSW[1], NSY[1]], "NS")
    D.plot([BX - POST] * 2, [BEDY[0], BEDY[1]], color=K, lw=0.6, zorder=4)
    D.add_patch(Rectangle((BX - HB, YS), PX1 - (BX - HB) + 1.2, BEDY[0] - YS, fc="#d9d3b8", ec=K, lw=0.4, zorder=3.8))
    txt(S, -2.62, -8.20, "BEDROOM", size=6.0, weight="bold", bg=True)
    txt(S, -2.62, -8.36, "bed beyond", size=4.8, color="#555", bg=True)
    txt(S, -3.95, -5.82, f"LANDING  1850 x {CK['landing_depth_W']*1000:.0f}", size=5.4, style="italic", color="#333", bg=True)
    txt(S, -4.67, -9.53, "external ledge\n(WD-04)", size=6.5, color="#555", bg=True)
    txt(S, -2.85, -9.53, "external ledge\n(WD-04)", size=6.5, color="#555", bg=True)
    brk(S, -2.36, -10.3, -5.1, "v", side=1, depth=0.2)
    txt(S, XAX, -7.62, "PASSAGE\n750 clear", size=5.2, style="italic", color="#333", bg=True)
    leader(S, (XAX + 0.15, YS + 0.17), (-3.35, -10.12), "optional low bench under W2:\ntop 280 (below 300 sill), 350 deep", size=4.6, color=OPT)
    leader(S, (W2C - 0.1, YS - 0.06), (-4.45, -10.12), "W2 600 · sill 300 · head 2400\nTDBU blind kept; runs clear of jambs", size=4.6, ha="center")
    leader(S, (-4.95, -6.1), (-5.25, -5.02), "D1 800 opens OUT, parks 84° on brass stop", size=4.6)
    leader(S, (EF + 0.05, EY0 - 0.08), (-2.48, -6.95), "EA end: 22 panel + 45 teak return\nto the O1 liner (pocket mouth)", size=4.5)
    leader(S, ((PX0 + PX1) / 2, -7.0), (-2.48, -7.38), "P 100: steel pocket kit, 63 cavity,\n35 teak leaf (stowed); EA back\nscrew-removable for track access", size=4.5)
    leader(S, (-3.30, -5.56), (-3.55, -4.98), "notch fill 400 (block line): walk-in switch + socket on its S face", size=4.5)
    leader(S, (EF + 0.03, -7.55), (-2.48, -8.55), "end-on rail 330 in EB (short hang)", size=4.5)
    # dims
    dim_chain(S, [XW21, JB, JF, EF, PX0, PX1], -9.35, "h", size=5.2, over={0: (-2.0, 2.6)})
    dim_chain(S, [XW21, W2[0], W2[1], EF, PX0], -9.68, "h", ref=-9.8325, size=5.2)
    dim_chain(S, [XW19, PX0], -6.15, "h", size=5.0)
    wy = [YS, YS + 0.02] + sorted([v for b in WBAYS for v in b]) + [JY0, D1[0], D1[1], YN]
    dim_chain(S, sorted(set([YS] + [b[1] for b in WBAYS] + [b[0] for b in WBAYS] + [JY0, D1[0], D1[1], BLK[2]])), -5.12, "v", size=4.8,
              over={0: ("skip", 0), 2: ("skip", 0), 4: ("skip", 0), 6: ("skip", 0), 7: (0, 2.6)})
    ey = sorted(set([b[1] for b in EBAYS] + [b[0] for b in EBAYS] + [EY0, O1[0], O1[1], BLK[2], YS, POCK[2]]))
    dim_chain(S, sorted(set([YS, POCK[2], O1[0], O1[1], YN])), -2.78, "v", size=4.8, over={3: (0, 2.6)})
    dim_chain(S, [JY0, BLK[2] - 0.005], -4.45, "v", size=4.8, over={0: (0, 0)})
    cut_mark(S, -5.20, -2.55, -7.80, -7.80, "A", (0, 1))
    cut_mark(S, XAX, XAX, -9.90, -5.25, "B", (-1, 0))
    D.text(-4.95, -8.70, "C", fontsize=6.5, fontweight="bold", ha="center", va="center", zorder=9, bbox=dict(boxstyle="circle,pad=0.2", fc="white", ec=K, lw=0.6))
    D.plot([-4.80, -3.07], [-8.70, -8.70], color=K, lw=0.35, ls=(0, (8, 2, 1, 2)), zorder=6.9)
    D.annotate("", xy=(-4.95, -8.95), xytext=(-4.95, -8.78), arrowprops=dict(arrowstyle="-|>", lw=0.9, color=K), zorder=9)
    north_arrow(S, 398, 270)
    scale_bar(S, 300, 72, 25, metres=1, step=0.25)
    # bay schedule
    rows = []
    cont = {"WA": "long hang, brass oval rail 1.98 (drop 1.88): lehengas, long kurtas, sarees on saree bars; bag shelf 2.10",
            "WB": "double hang 1.98 / 1.03: shirts, blouses, tunics over trousers, skirts; shelf 2.10",
            "WC": "double hang 1.98 / 1.03 (2nd person / seasonal); shelf 2.10",
            "EA": "4 flush drawers 0.10–0.90, teak worktop 0.93 (valet tray), shelves 1.32 / 1.71 / 2.10",
            "EB": "shoes on 6 levels 0.12–0.97 (brass heel rods), shelf 1.14, end-on rail 1.98, shelf 2.10",
            "EC": "2 deep drawers 0.10–0.50, open shelves 0.90 / 1.30 / 1.70 / 2.10 (folded sarees, knits)"}
    for nm, (y0, y1), dep in list(zip(WNAMES, WBAYS, ["580"] * 3)) + list(zip(ENAMES, EBAYS, ["382"] * 3)):
        rows.append([nm, f"{abs(y0 - y1)*1000:.0f}", dep, cont[nm]])
    S.P.text(178, 278, "BAYS (clear width / carcass depth, mm)", fontsize=7, fontweight="bold", va="top")
    yy = table(S, 178, 273, ["Bay", "Clear", "Depth", "Contents (z above floor, m)"], rows, [10, 11, 11, 158], size=5.0, rowh=4.0)
    S.P.text(178, yy - 4, "CLEARANCES", fontsize=7, fontweight="bold", va="top")
    yy = table(S, 178, yy - 9, ["Check", "Rule", "A3", "A2b"], [
        ["Passage clear (carcass fronts, flush pulls)", "≥ 750 (900 comf.)", f"{CK['passage']*1000:.0f} ✓", "950"],
        ["Drawer EA pulled (350 travel) → west run", "≥ 400 stand", f"{(CK['passage']-0.35)*1000:.0f} ✓", "600"],
        ["O1 clear, pocket leaf stowed", "≥ 800", "899 ✓", "899"],
        ["Landing depth W / E x width", "≥ 850", f"{CK['landing_depth_W']*1000:.0f} / {CK['landing_depth_E']*1000:.0f} x {CK['landing_width']*1000:.0f} ✓", "893 / 925 x 2050"],
        ["D1 arc → W run (nearest corner) / → E run front", "> 0", f"{CK['d1_arc_to_W_run']*1000:.0f} / {CK['d1_arc_to_E_run']*1000:.0f} ✓", "124 (built) / —"],
        ["W2 jambs → run fronts W / E", "≥ 0 (unblocked)", f"{CK['W2_free_W']*1000:.0f} / {CK['W2_free_E']*1000:.0f} ✓", "alcove"],
        ["Pocket: P length needed / available", "≤", f"{CK['pocket_P_length_needed']*1000:.0f} / {CK['P_length']*1000:.0f} ✓", "same"],
        ["Band doors sliding: plane → spot body / top → batten", "≥ 40", "70 / 45 ✓ (as A2b)", "70 / 48"],
    ], [72, 30, 48, 40], size=5.0, rowh=4.0)
    yy = notes(S, 178, yy - 4, "NOTES", [
        "1. West run (580) is the A2b run extended south by bay WC to the wall: same carcass, rails, panels 22, plinth 100 (50 recess).",
        "2. East run 400 (382 carcass + 12 removable back + 6 gap to P): no hanging except the short end-on rail; flush recessed pulls,",
        "    nothing projects into the 750 passage below 2.40. Bands 2.40–2.90 both sides, two bypass sliding teak leaves per section.",
        "3. Front of the east run lines up with the MZ-09 block's east face (x −3469): one clean line from the landing to W2.",
        "4. The dressing alcove and its lights (A2b S7/S8, table, swing mirror, plant) are removed; the dressing table moves to the bedroom.",
        "5. Ceiling batten moves 100 W onto the new passage axis x −3844; S1–S6 (see A3-5).",
    ], size=5.0, lh=2.55)
    legend(S, 178, yy - 3, [("new", "New P / notch fill"), ("hang", "Hanging"), ("drawer", "Drawers"), ("shoe", "Shoes"), ("shelf", "Open shelves")],
           rowh=4.2, size=5.2)
    legend(S, 225, yy - 3, [("over", "Band 2400–2900 (overhead)"), ("strip", "Hidden LED 2700 K"), ("lamp", "Spot on batten (overhead)"),
                       ("opt", "Optional bench under W2")], title=" ", rowh=4.2, size=5.2)
    title_block(S, "A3-2  Walk-in enlarged plan", "1:25", "A3-2")
    save(S, "A3-2_walkin_plan", pdf)


# =============================================================== elevation helpers
def slab(V, u0, u1):
    V.D.add_patch(Rectangle((u0, -0.10), u1 - u0, 0.10, fc="white", ec=K, lw=0.6, hatch="////", zorder=3))
    V.D.add_patch(Rectangle((u0, CLG), u1 - u0, 0.10, fc="white", ec=K, lw=0.6, hatch="////", zorder=3))
    V.D.plot([u0, u1], [0, 0], color=K, lw=1.0, zorder=3.5); V.D.plot([u0, u1], [CLG, CLG], color=K, lw=1.0, zorder=3.5)


def cutwall(V, u0, u1, z0=-0.10, z1=CLG + 0.10, kind="struct"):
    if kind == "struct":
        V.D.add_patch(Rectangle((min(u0, u1), z0), abs(u1 - u0), z1 - z0, fc="white", ec=K, lw=1.0, hatch="////", zorder=4))
    else:
        V.D.add_patch(Rectangle((min(u0, u1), z0), abs(u1 - u0), z1 - z0, fc=NEWC, ec=K, lw=0.9, zorder=4))


def band_elev(V, ua, ub, secs):
    D = V.D
    D.add_patch(Rectangle((ua, ZB), ub - ua, CLG - ZB, fc=TEAKM, ec=K, lw=0.7, zorder=5))
    D.add_patch(Rectangle((ua, DOOR_TOP), ub - ua, CLG - DOOR_TOP, fc=TEAKD, ec=K, lw=0.4, zorder=5.1))
    edges = [ua] + sorted(secs) + [ub]
    for a, c in zip(edges, edges[1:]):
        half = (c - a) / 2
        for k in range(2):
            ya = a + k * half + 0.004; yb = a + (k + 1) * half - 0.004
            D.add_patch(Rectangle((ya, ZB + 0.006), yb - ya, DOOR_TOP - ZB - 0.006, fill=False, ec=K, lw=0.4, zorder=5.2))
            kx = yb - 0.035 if k == 0 else ya + 0.035
            D.add_patch(Rectangle((kx - 0.008, ZB + 0.05), 0.016, 0.07, fc=BRASS, ec=K, lw=0.3, zorder=5.3))


def garments(V, u0, u1, ztop, zbot, z=5.2, n=None):
    D = V.D
    w = u1 - u0
    n = n or max(3, int(w / 0.075))
    for i in range(n):
        uc = u0 + (i + 0.5) * w / n
        zb = zbot + (0.06 if i % 3 == 1 else (-0.04 if i % 3 == 2 else 0.0))
        D.add_patch(Polygon([(uc - 0.022, ztop - 0.03), (uc + 0.022, ztop - 0.03), (uc + 0.028, zb), (uc - 0.028, zb)],
                            closed=True, fc="#f4f0e8", ec="#9a9a9a", lw=0.25, zorder=z))
        D.plot([uc, uc], [ztop - 0.03, ztop], color="#9a9a9a", lw=0.3, zorder=z)


def run_elev(V, panels, bays_, kinds, names, umap, top_end, band_to):
    """generic run elevation; umap converts y -> u"""
    D = V.D
    us = lambda y: umap(y)
    allp = [us(v) for p in panels for v in p]
    ua, ub = min(allp), max(allp)
    # plinth
    D.add_patch(Rectangle((ua, 0), ub - ua, 0.10, fc="#7a5a3a", ec=K, lw=0.4, zorder=5))
    for p in panels:
        a, b = sorted((us(p[0]), us(p[1])))
        D.add_patch(Rectangle((a, 0.10), b - a, ZB - 0.10, fc=TEAKD, ec=K, lw=0.5, zorder=5.5))
    for (y0, y1), k, nm in zip(bays_, kinds, names):
        a, b = sorted((us(y0), us(y1)))
        D.add_patch(Rectangle((a, 0.10), b - a, ZB - 0.10, fc="#f6f1e6", ec=K, lw=0.4, zorder=4.8))  # ash liner back
        D.add_patch(Rectangle((a, SHELF), b - a, 0.022, fc=TEAK, ec=K, lw=0.4, zorder=5.4))           # shelf line 2.10 + lip
        if k == "long":
            D.plot([a + 0.02, b - 0.02], [1.98] * 2, color=BRASS, lw=1.6, zorder=5.6)
            garments(V, a + 0.03, b - 0.03, 1.98, 0.22)
        elif k == "dhang":
            for zr, zb in ((1.98, 1.12), (1.03, 0.30)):
                D.plot([a + 0.02, b - 0.02], [zr] * 2, color=BRASS, lw=1.6, zorder=5.6)
                garments(V, a + 0.03, b - 0.03, zr, zb)
        elif k == "drawer":
            for z0 in (0.10, 0.30, 0.50, 0.70):
                D.add_patch(Rectangle((a + 0.003, z0 + 0.003), b - a - 0.006, 0.194, fc=TEAKM, ec=K, lw=0.4, zorder=5.4))
                D.add_patch(Rectangle(((a + b) / 2 - 0.05, z0 + 0.15), 0.10, 0.02, fc=BRASS, ec=K, lw=0.3, zorder=5.5))
            D.add_patch(Rectangle((a, 0.90), b - a, 0.03, fc=TEAKD, ec=K, lw=0.4, zorder=5.4))
            for zs in (1.32, 1.71):
                D.add_patch(Rectangle((a, zs), b - a, 0.022, fc=TEAK, ec=K, lw=0.4, zorder=5.4))
        elif k == "shoe":
            for zs in (0.12, 0.29, 0.46, 0.63, 0.80, 0.97):
                D.plot([a + 0.01, b - 0.01], [zs, zs], color=K, lw=0.5, zorder=5.4)
                D.plot([a + 0.01, b - 0.01], [zs + 0.05] * 2, color=BRASS, lw=0.8, zorder=5.4)
            D.add_patch(Rectangle((a, 1.14), b - a, 0.022, fc=TEAK, ec=K, lw=0.4, zorder=5.4))
            uc = (a + b) / 2
            D.plot([uc - 0.15, uc + 0.15], [1.98, 1.98], color=BRASS, lw=1.6, zorder=5.6)
            garments(V, uc - 0.15, uc + 0.15, 1.98, 1.30, n=4)
        elif k == "shelf":
            for z0 in (0.10, 0.30):
                D.add_patch(Rectangle((a + 0.003, z0 + 0.003), b - a - 0.006, 0.194, fc=TEAKM, ec=K, lw=0.4, zorder=5.4))
                D.add_patch(Rectangle(((a + b) / 2 - 0.05, z0 + 0.15), 0.10, 0.02, fc=BRASS, ec=K, lw=0.3, zorder=5.5))
            for zs in (0.50, 0.90, 1.30, 1.70):
                D.add_patch(Rectangle((a, zs), b - a, 0.022, fc=TEAK, ec=K, lw=0.4, zorder=5.4))
        # hidden strip under the 2.10 lip
        D.plot([a + 0.03, b - 0.03], [SHELF - 0.012] * 2, color=AMB, lw=0.9, ls=(0, (3, 1)), zorder=5.7)
        txt(V, (a + b) / 2, 2.25, nm, size=5.6, weight="bold", bg=True, z=9)
    lo, hi = sorted((umap(top_end), umap(band_to)))
    band_elev(V, lo, hi, [umap(p[0]) for p in panels[1:-1]])


def batten_elev(V, ua, ub, spot_us):
    D = V.D
    lo_, hi_ = min(ua, ub) + 0.05, max(ua, ub) - 0.05
    D.add_patch(Polygon([(lo_, CLG), (hi_, CLG), (hi_ - 0.04, BATZ), (lo_ + 0.04, BATZ)], closed=True, fill=False, ec="#7a5a3a", lw=0.5,
                        ls=(0, (4, 1.5)), zorder=7))
    for k, u in enumerate(spot_us):
        D.add_patch(Rectangle((u - 0.031, BATZ - 0.135), 0.062, 0.135, fill=False, ec=AMB, lw=0.6, ls=(0, (2, 1)), zorder=7.2))


def height_chain(V, u, levels, side="left"):
    dim_chain(V, levels, u, "v", size=4.8, over={i: (0, 0) for i in range(len(levels))} if False else None)


# =============================================================== SHEET 3: walk-in elevations 1:25
def sheet3(pdf):
    S = Sheet(view=None, scale=25, origin=None)
    # --- 1 west run, looking W (u = y; S left, N right)
    V = sub(S, (-9.45, -5.25, -0.12, 3.02), (22, 158), 25)
    slab(V, -9.40, -5.3625)
    cutwall(V, -9.2225, YS)                  # S wall (cut)
    cutwall(V, BLK[2], -5.3625)              # MZ-09 (cut)
    # D1 in the west wall beyond (bath partition), north of the run
    V.D.add_patch(Rectangle((D1[0], 0), D1[1] - D1[0], 2.40, fc="white", ec=K, lw=0.7, zorder=4.5))
    V.D.add_patch(Rectangle((D1[0] + 0.03, 0.0), D1[1] - D1[0] - 0.06, 2.37, fill=False, ec="#777", lw=0.4, ls=(0, (3, 1.5)), zorder=4.6))
    txt(V, (D1[0] + D1[1]) / 2, 1.20, "D1 800 x 2400\nto ensuite\n(opens out,\nleaf parked\nagainst MZ-09)", size=4.8, bg=True)
    run_elev(V, WP, WBAYS, ("long", "dhang", "dhang"), WNAMES, lambda y: y, YS, BLK[2] - 0.005)
    V.D.add_patch(Rectangle((BLK[2] - 0.005 - 0.001, ZB + 0.02), -(BLK[2] - 0.005 - JY0), 0.0, fill=False, zorder=1))
    batten_elev(V, YS, BLK[2] - 0.005, SPOTS)
    dim_chain(V, [0, 0.10, 1.03, 1.98, SHELF, ZB, DOOR_TOP, CLG], -9.42, "v", size=4.6, over={0: (0, 2.6), 1: (0, 0), 4: (0, 2.6), 6: (0, 2.6)})
    pts = [YS]
    for (y0, y1) in WBAYS[::-1]: pts += [y1, y0]
    pts += [JY0, D1[0], D1[1]]
    dim_chain(V, pts, -0.17, "h", ref=-0.10, size=4.6, below=True,
              over={0: ("skip", 0), 2: ("skip", 0), 4: ("skip", 0), 6: ("skip", 0), 7: ("skip", 0)})
    for z, s in ((1.98, "rail 1980"), (1.03, "rail 1030"), (SHELF, "shelf 2100"), (ZB, "head datum 2400"), (CLG, "CLG 2900")):
        pass
    leader(V, (-5.75, 2.60), (-5.08, 2.55), "band 2400–2900:\nsliding teak leaves,\nfascia + crown to\nceiling; floor 2420\nover the landing", size=4.3)
    leader(V, (-5.75, BATZ - 0.06), (-5.08, 2.93), "batten + S1–S6\n(beyond, A3-5)", size=4.3, color=AMB)
    view_title2(S, 193, 176, 1, "WEST RUN, looking W", "(WA · WB · WC)", "1:25 · S left, N right")
    # --- 2 east run, looking E (u = -y; N left, S right)
    V2 = sub(S, (5.25, 9.45, -0.12, 3.02), (22, 25), 25)
    slab(V2, 5.3625, 9.40)
    cutwall(V2, -YS, 9.2225)
    cutwall(V2, -BLK[2], 5.3625)
    # O1 opening in P (beyond), pocket leaf stowed (dashed in the pocket)
    V2.D.add_patch(Rectangle((-O1[1], 0), O1[1] - O1[0], 2.40, fc="white", ec=K, lw=0.8, zorder=4.5))
    V2.D.add_patch(Rectangle((-O1[0], 0.01), -(POCK[1] - O1[0]) + 0.0, 2.37, fill=False, ec="#555", lw=0.5, ls=(0, (3, 1.5)), zorder=6.5))
    txt(V2, (-O1[0] - O1[1]) / 2, 1.25, "O1 899 x 2400\nto bedroom\n(15 teak liners)", size=4.8, bg=True)
    txt(V2, 6.08, 2.12, "pocket leaf\n(stowed, dashed\nbehind EA)", size=4.2, color="#555", bg=True)
    run_elev(V2, EP, EBAYS, ("drawer", "shoe", "shelf"), ENAMES, lambda y: -y, YS, BLK[2] - 0.005)
    batten_elev(V2, -YS, -(BLK[2] - 0.005), [-y for y in SPOTS])
    dim_chain(V2, [0, 0.10, 0.90, 1.32, 1.71, SHELF, ZB, DOOR_TOP, CLG], 9.42, "v", size=4.6, over={0: (0, 2.6), 1: (0, 0), 5: (0, 2.6), 7: (0, 2.6)})
    pts = [-O1[1], -O1[0]]
    for (y0, y1) in EBAYS: pts += [-y0, -y1]
    pts += [-YS]
    dim_chain(V2, pts, -0.17, "h", ref=-0.10, size=4.6, below=True, over={1: ("skip", 0), 3: ("skip", 0), 5: ("skip", 0), 7: ("skip", 0)})
    view_title(S, 22, 14.5, 2, "EAST RUN — elevation looking east, opened out (EA · EB · EC)", "1:25 · N left, S right")
    # --- 3 section C-C looking S at the end wall (u = -x; E left, W right)
    V3 = sub(S, (2.85, 5.15, -0.12, 3.02), (244, 158), 25)
    slab(V3, 2.95, 5.12)
    cutwall(V3, -PX1, -PX0, kind="new")
    cutwall(V3, -XW21, 5.12)
    D = V3.D
    # end wall with W2
    D.add_patch(Rectangle((-PX0, 0), -XW21 + PX0, CLG, fc="#f4eee2", ec="none", zorder=3.2))
    D.add_patch(Rectangle((-W2[1], 0.30), 0.60, 2.10, fc="#dde8ee", ec=K, lw=0.9, zorder=4.5))
    D.plot([-W2C, -W2C], [0.30, 2.40], color=K, lw=0.5, zorder=4.6)
    D.add_patch(Rectangle((-W2[1] + 0.02, 0.32), 0.56, 0.60, fc="#f7f1e3", ec="#888", lw=0.4, hatch="||||", zorder=4.7))  # TDBU blind lower
    txt(V3, -W2C, 1.60, "W2\n600 x 2100\nsill 300\nhead 2400", size=4.6, bg=True)
    # runs cut at y -8.70 (WC west, EC east)
    D.add_patch(Rectangle((-JF, 0.0), JF - JB, 0.10, fc="#7a5a3a", ec=K, lw=0.4, zorder=5))
    D.add_patch(Rectangle((-JF, 0.10), JF - JB, ZB - 0.10, fill=False, ec=K, lw=1.0, zorder=5.5))
    D.add_patch(Rectangle((-JB, 0.10), 0.018, ZB - 0.10, fc=K, zorder=5.6))
    for zr in (1.98, 1.03):
        D.add_patch(Circle(((-JF - JB) / 2, zr), 0.012, fc=BRASS, ec=K, lw=0.3, zorder=5.7))
        D.add_patch(Polygon([(-JF - 0.03, zr - 0.05), (-JB + 0.03, zr - 0.05), ((-JF - JB) / 2, zr)], closed=True, fill=False, ec="#888", lw=0.3, zorder=5.6))
    D.add_patch(Rectangle((-JF, SHELF), JF - JB, 0.022, fc=K, zorder=5.6))
    D.add_patch(Rectangle((-EF - EDEP + 0.006, 0.0), EDEP - 0.006, 0.10, fc="#7a5a3a", ec=K, lw=0.4, zorder=5))
    D.add_patch(Rectangle((-EBK, 0.10), EBK - EF, ZB - 0.10, fill=False, ec=K, lw=1.0, zorder=5.5))
    for zs in (0.10, 0.30, 0.50, 0.90, 1.30, 1.70, SHELF):
        D.add_patch(Rectangle((-EBK, zs), EBK - EF, 0.022, fc=K, zorder=5.6))
    for x0, x1 in ((JB, JF), (EF, EBK)):
        D.add_patch(Rectangle((-x1, ZB), x1 - x0, CLG - ZB, fc=TEAKM, ec=K, lw=1.0, zorder=5.5))
        D.add_patch(Rectangle((-x1, ZB), x1 - x0, 0.022, fc=K, zorder=5.6))
    D.add_patch(Polygon([(-XAX - 0.045, CLG), (-XAX + 0.045, CLG), (-XAX + 0.045, BATZ), (-XAX - 0.045, BATZ)], closed=True, fc=TEAKD, ec=K, lw=0.6, zorder=6))
    D.add_patch(Rectangle((-XAX - 0.031, BATZ - 0.135), 0.062, 0.135, fill=False, ec=AMB, lw=0.6, zorder=6))
    D.add_patch(Rectangle((-EF + 0.01, 0), EF - JF - 0.02, 0.28, fill=False, ec=OPT, lw=0.8, ls=(0, (1, 1)), zorder=6))
    txt(V3, -XAX, 0.14, "opt. bench", size=4.2, color=OPT, bg=True)
    dim_chain(V3, [-PX1, -PX0, -EF, -W2[1], -W2[0], -JB, -XW21], -0.17, "h", ref=-0.10, size=4.4, below=True,
              over={0: (-3.2, 0), 2: (0, 0), 5: (3.0, 0)})
    dim_chain(V3, [0, 0.28, 0.30, ZB, DOOR_TOP, CLG], 5.30, "v", ref=5.12, size=4.4, over={0: ("skip", 0), 1: ("skip", 0)})
    txt(V3, 4.30, 0.13, "100 cut wall", size=6.5) if False else None
    txt(V3, 3.27, 2.25, "EC", size=5, weight="bold", bg=True); txt(V3, 4.51, 2.25, "WC", size=5, weight="bold", bg=True)
    view_title(S, 244, 148, 3, "SECTION C–C — end wall, looking S", "1:25 · cut y −8700")
    # notes
    notes(S, 205, 140, "HEIGHTS (all runs)", [
        "plinth 0–100 (50 recess) · panels 22 · rails 1980 / 1030 (long hang 1980)",
        "shelf line 2100 (22 board + 40 teak lip, hidden 2700 K strip on its back)",
        "head datum 2400 = band floor = O1, D1, W2 heads · band doors 2404–2815",
        "40 fascia + 45 crown scribed to the ceiling 2900 (probe 2903)",
        "west band floor over the landing 2420 (D1 leaf top 45 clear)",
        "W2: runs stop at the jambs (west run front = jamb line, east run 150 off),",
        "     window, blind and reveal untouched; optional bench top 280 < sill 300",
    ], size=5.0, lh=2.55)
    scale_bar(S, 205, 75, 25, metres=1, step=0.25)
    title_block(S, "A3-3  Walk-in elevations + end section", "1:25", "A3-3")
    save(S, "A3-3_walkin_elevations", pdf)


# =============================================================== SHEET 4: bedroom elevations 1:25
def bed_side(V, u_head, u_foot, z=5):
    """bed in side view between u_head and u_foot (paper u)"""
    D = V.D
    a, b = sorted((u_head, u_foot))
    D.add_patch(Rectangle((a, 0.10), b - a, 0.25, fc=TEAK, ec=K, lw=0.5, zorder=z))
    D.add_patch(Rectangle((a + 0.02, 0.35), b - a - 0.04, 0.25, fc="white", ec=K, lw=0.5, zorder=z))
    for u in (a + 0.03, b - 0.03):
        D.add_patch(Rectangle((u - 0.033, 0), 0.067, 0.10 if u != (u_foot if u_foot < u_head else b - 0.03) else 0.75, fc=TEAKD, ec=K, lw=0.4, zorder=z))


def sheet4(pdf):
    S = Sheet(view=None, scale=25, origin=None)
    # --- 1 headboard (S) wall looking S, u = -x (E left, W right)
    V = sub(S, (-1.25, 3.20, -0.12, 3.02), (20, 158), 25)
    D = V.D
    slab(V, -1.10, 3.10)
    cutwall(V, -1.231, -XE); cutwall(V, -PX1, -PX0, kind="new")
    D.add_patch(Rectangle((-XE, 0), XE - NIB[0], CLG, fc="white", ec=K, lw=0.6, hatch="////", zorder=3.4))   # SE nib (projecting)
    txt(V, -0.835, 1.6, "SE\nnib", size=4.6, bg=True)
    D.add_patch(Rectangle((-XE + 0.39, 0), 0, 0, zorder=1))
    # painted madder arch centred on the bed axis (apex 150 below ceiling)
    ar = 1.10; spring = 1.55
    u_ax = -BX
    th = [math.pi * i / 40 for i in range(41)]
    pts = [(u_ax - ar, 0.10)] + [(u_ax - ar * math.cos(t), spring + ar * math.sin(t)) for t in th] + [(u_ax + ar, 0.10)]
    D.add_patch(Polygon(pts, closed=True, fc="#e9c2ad", ec="#a8452c", lw=0.6, zorder=4))
    # headboard panel: teak frame + olive linen, 2870 x 1200
    D.add_patch(Rectangle((u_ax - HB, 0.10), 2 * HB, 1.10, fc=TEAKD, ec=K, lw=0.6, zorder=4.5))
    for k in range(3):
        a = u_ax - HB + 0.06 + k * (2 * HB - 0.12) / 3
        D.add_patch(Rectangle((a + 0.02, 0.62), (2 * HB - 0.12) / 3 - 0.04, 0.52, fc="#9aa06b", ec=K, lw=0.4, zorder=4.6))
    # bed (head on), nightstands with cane panel, sconces
    D.add_patch(Rectangle((u_ax - RAIL, 0.10), 2 * RAIL, 0.25, fc=TEAK, ec=K, lw=0.5, zorder=5))
    D.add_patch(Rectangle((u_ax - RAIL + 0.03, 0.35), 2 * RAIL - 0.06, 0.25, fc="white", ec=K, lw=0.5, zorder=5))
    for s in (-1, 1):
        D.add_patch(FancyBboxPatch((u_ax + s * 0.5 - 0.40, 0.60), 0.80, 0.22, boxstyle="round,pad=0,rounding_size=0.06", fc="white", ec="#555", lw=0.4, zorder=5.1))
    for (a, c) in (NSW, NSE):
        D.add_patch(Rectangle((-c, 0.0), c - a, 0.55, fc=TEAK, ec=K, lw=0.5, zorder=5.2))
        D.add_patch(Rectangle((-c + 0.05, 0.12), c - a - 0.10, 0.30, fc="#e8d6a8", ec=K, lw=0.3, hatch="++", zorder=5.3))
        uc = -(a + c) / 2
        D.add_patch(Circle((uc, 0.75), 0.02, fc="white", ec=K, lw=0.5, zorder=5.4))     # bedside socket/switch on panel
    for s in (-1, 1):
        u = u_ax + s * (ar - 0.15)
        D.add_patch(Polygon([(u - 0.06, 1.45), (u + 0.06, 1.45), (u + 0.04, 1.62), (u - 0.04, 1.62)], closed=True, fc="#f6e6c4", ec=BRASS, lw=0.8, zorder=5.5))
    # dressing table beyond (side view, at FD1, x 541..941)
    D.add_patch(Rectangle((-DT[1], 0), DT[1] - DT[0], DT_TOP, fill=False, ec="#555", lw=0.5, ls=(0, (3, 1.5)), zorder=5.0))
    D.plot([-DT[1] + 0.10] * 2, [DT_TOP, 1.36], color="#555", lw=0.8, zorder=5)
    leader(V, (-0.70, 0.60), (-0.55, 1.95), "dressing table\n(beyond, at FD1)", size=6.5, color="#555")
    for bx in BEAMS:     # as-built teak beams (A2b), cut
        D.add_patch(Rectangle((-bx - BEAM_W / 2, BEAM_SOFF), BEAM_W, CLG - BEAM_SOFF, fc=TEAKD, ec=K, lw=0.8, hatch="xx", zorder=4.8))
    leader(V, (-BEAMS[1], BEAM_SOFF + 0.05), (0.35, 2.45) if False else (-0.55, 2.62), "teak beams as built (A2b),\nsoffit 2710, unchanged", size=6.5)
    dim_chain(V, [-XE, -NIB[0], -NSE[1], -NSE[0], -(BX + RAIL), -(BX - RAIL), -NSW[1], -NSW[0], -PX1], -0.17, "h", ref=-0.10, size=4.4,
              below=True, over={3: ("skip", 0), 5: ("skip", 0), 7: (0, 0)})
    dim_chain(V, [0, 0.55, 1.20, 1.45, spring + ar, CLG], 3.24, "v", size=4.4, over={0: (0, 0)})
    leader(V, (u_ax, spring + ar - 0.05), (0.2, 2.80), f"madder lime-wash arch R {ar*1000:.0f} on the bed axis −1250, apex {(CLG-spring-ar)*1000:.0f} below CLG", size=4.3)
    leader(V, (u_ax + HB - 0.1, 0.9), (3.33, 0.95), "headboard panel\n2870 x 1200: teak\nframe, olive linen;\nswitches + sockets\nsurface (no chase)", size=4.2)
    leader(V, (-NSE[1] + 0.2, 0.3), (-0.55, 1.35), "cane nightstands\n(the only cane)", size=6.5)
    view_title(S, 20, 149, 1, "HEADBOARD (SOUTH) WALL — looking south", "1:25 · E left, W right")
    # --- 2 east wall (FD1, MZ-12, dressing A) looking E, u = -y (N left, S right) - cut at x -0.10
    V2 = sub(S, (5.25, 9.40, -0.12, 3.02), (236, 158), 25)
    D = V2.D
    slab(V2, 5.3625, 9.30)
    cutwall(V2, 5.3625, -YN + 0.0 - 0.0001 + 0.0, kind="struct") if False else cutwall(V2, -YN, 5.3625 + 0.0, kind="struct")
    cutwall(V2, -YS, 9.30)
    D.add_patch(Rectangle((-YN, 0), YN - COLY, CLG, fc="#ececec", ec=K, lw=0.6, zorder=3.3))   # MZ-12 face (elevation)
    txt(V2, 6.2, 2.45, "MZ-12 column face", size=4.3, bg=True)
    D.add_patch(Rectangle((-NIB[3], 0), NIB[3] - YS, CLG, fc="white", ec=K, lw=0.6, hatch="////", zorder=3.3))
    # FD1
    D.add_patch(Rectangle((-FD1[1], 0), FD1[1] - FD1[0], 2.40, fc="#e7eff3", ec=K, lw=0.9, zorder=3.6))
    D.plot([-(FD1[0] + FD1[1]) / 2] * 2, [0, 2.40], color=K, lw=0.6, zorder=3.7)
    txt(V2, 7.40, 2.18, "FD1 north half\n= way out (885 clear)", size=4.4, bg=True)
    D.add_patch(Rectangle((-SHEER[3], 0.02), SHEER[3] - SHEER[2], 2.36, fc="#f7f1e3", ec="#999", lw=0.3, hatch="||", alpha=0.6, zorder=3.8))
    D.plot([-FD1[1] + 0.07, -SHEER[2] + 0.01], [2.45, 2.45], color=BRASS, lw=1.2, zorder=4)
    # mirror on column (rev 3)
    D.add_patch(Rectangle((-MIR["n"][1], 0.20), 0.48 * math.cos(math.radians(12)), 1.80, fc="#cfdde6", ec=K, lw=0.7, zorder=4.2))
    D.add_patch(Rectangle((-MIR["n"][1] + 0.045, 0.245), 0.48 * math.cos(math.radians(12)) - 0.09, 1.71, fill=False, ec=BRASS, lw=0.8, zorder=4.3))
    txt(V2, 6.67, 1.10, "full-length\nmirror\n480 x 1800\n(A2b)", size=4.3, bg=True)
    D.add_patch(Circle((-DSTOP_Y, 0.10), 0.025, fc=BRASS, ec=K, lw=0.4, zorder=4.3))
    # dressing table front, swing mirror, stool, DL1/DL2
    u0, u1 = -DT[3], -DT[2]
    D.add_patch(Rectangle((u0, DT_TOP - 0.03), u1 - u0, 0.03, fc=TEAKD, ec=K, lw=0.6, zorder=5))
    D.add_patch(Rectangle((u0 + 0.02, DT_TOP - 0.03 - DT_APRON), u1 - u0 - 0.04, DT_APRON, fc=TEAK, ec=K, lw=0.5, zorder=5))
    for k in range(2):
        a = u0 + 0.05 + k * (u1 - u0 - 0.10) / 2
        D.add_patch(Rectangle((a + 0.01, DT_TOP - 0.03 - DT_APRON + 0.012), (u1 - u0 - 0.10) / 2 - 0.02, DT_APRON - 0.024, fill=False, ec=K, lw=0.3, zorder=5.1))
        D.add_patch(Circle((a + (u1 - u0 - 0.10) / 4, DT_TOP - 0.075), 0.010, fc=BRASS, ec=K, lw=0.3, zorder=5.2))
    for u in (u0 + 0.03, u1 - 0.06):
        D.add_patch(Rectangle((u, 0), 0.03, DT_TOP - 0.12, fc=TEAKD, ec=K, lw=0.4, zorder=5))
    um = (u0 + u1) / 2
    for s in (-1, 1):
        D.plot([um + s * 0.19] * 2, [DT_TOP, 1.25], color=TEAKD, lw=1.4, zorder=5.2)
    D.add_patch(FancyBboxPatch((um - 0.17, 0.84), 0.34, 0.52, boxstyle="round,pad=0,rounding_size=0.12", fc="#cfdde6", ec=K, lw=0.7, zorder=5.3))
    D.add_patch(Ellipse((-STOOL[1], 0.45), 0.40, 0.06, fc="#b54a3a", ec=K, lw=0.4, zorder=5.6))
    for s in (-1, 1):
        D.plot([-STOOL[1] + s * 0.15, -STOOL[1] + s * 0.17], [0.42, 0.0], color=TEAKD, lw=1.2, zorder=5.5)
    for k, (x, y) in enumerate(DL):
        D.add_patch(Rectangle((-y - 0.031, CLG - 0.135), 0.062, 0.135, fc=BRASS, ec=K, lw=0.5, zorder=5.5))
        D.plot([-y, -y + (0.08 if k == 0 else -0.08)], [CLG - 0.135, 1.5], color=AMB, lw=0.4, ls=(0, (2, 1.5)), zorder=5.4)
        txt(V2, -y + (-0.13 if k == 0 else 0.13), 2.62, f"DL{k + 1}", size=4.6, color=AMB, weight="bold", bg=True)
    dim_chain(V2, [-YN, -COLY, -FD1[1], -FD1N[0], -DT[3], -DT[2], -FD1[0], -YS], -0.17, "h", ref=-0.10, size=4.4, below=True,
              over={1: ("skip", 0), 3: (0, 2.6), 5: (0, 0), 6: ("skip", 0)})
    dim_chain(V2, [0, 0.45, DT_TOP, 1.36, 2.00, 2.40, CLG], 9.36, "v", size=4.4, over={0: (0, 0), 1: (0, 0)})
    leader(V2, (um - 0.1, 1.25), (7.02, 1.62), "swing mirror 340 x 520,\nbrass pivots, 1 W 2700 K\nmirror-top LED", size=6.5)
    leader(V2, (-STOOL[1] - 0.15, 0.45), (7.02, 0.30), "stool Ø400, seat 450", size=6.5)
    leader(V2, (-NIB[3] + 0.02, 0.85), (7.02, 1.00), "socket + dimmer on\nSE nib N face (plan)", size=6.5)
    view_title(S, 236, 149, 2, "EAST WALL — FD1, mirror, dressing A", "1:25 · looking E")
    # --- 3 partition P bedroom face looking W, u = y (S left, N right), cut at x -2.30
    V3 = sub(S, (-9.45, -5.20, -0.12, 3.02), (20, 20.5), 25)
    D = V3.D
    slab(V3, -9.40, -5.15)
    cutwall(V3, -9.2225, YS); cutwall(V3, YN, -5.3625, kind="struct")
    D.add_patch(Rectangle((YS, 0), YN - YS, CLG, fc="#f4eee2", ec="none", zorder=3.2))
    D.add_patch(Rectangle((YS, 0), YN - YS, 0.10, fc=TEAKD, ec=K, lw=0.4, zorder=3.5))               # teak skirting
    D.add_patch(Rectangle((O1[0] - 0.06, 0), O1[1] - O1[0] + 0.12, 2.46, fc=TEAKD, ec=K, lw=0.6, zorder=4))   # 60 architrave
    D.add_patch(Rectangle((O1[0], 0), O1[1] - O1[0], 2.40, fc="white", ec=K, lw=0.7, zorder=4.1))
    D.add_patch(Rectangle((O1[0] + 0.015, 0), O1[1] - O1[0] - 0.03, 2.385, fill=False, ec="#999", lw=0.3, zorder=4.2))
    txt(V3, (O1[0] + O1[1]) / 2, 1.3, "O1\n899 x 2400\nto the walk-in\n(leaf stowed)", size=4.6, bg=True)
    D.add_patch(Rectangle((POCK[1], 0.01), POCK[0] - POCK[1], 2.38, fill=False, ec="#555", lw=0.5, ls=(0, (3, 1.5)), zorder=4.3))
    txt(V3, (POCK[0] + POCK[1]) / 2, 2.00, "pocket (leaf\nstowed, dashed):\nno fixings here", size=4.2, color="#555", bg=True)
    # headboard panel return + nightstand W in front, bed side beyond-cut
    D.add_patch(Rectangle((YS, 0.10), BEDY[0] - YS, 1.10, fc=TEAKD, ec=K, lw=0.5, zorder=4.5))
    D.add_patch(Rectangle((NSY[0], 0), NSY[1] - NSY[0], 0.55, fc=TEAK, ec=K, lw=0.5, zorder=5))
    D.add_patch(Rectangle((NSY[0] + 0.05, 0.12), NSY[1] - NSY[0] - 0.10, 0.30, fc="#e8d6a8", ec=K, lw=0.3, hatch="++", zorder=5.1))
    D.add_patch(Rectangle((BEDY[0], 0.10), BEDY[1] - BEDY[0], 0.25, fill=False, ec="#777", lw=0.4, ls=(0, (3, 1.5)), zorder=4.4))
    D.add_patch(Rectangle((BEDY[0] + 0.02, 0.35), BEDY[1] - BEDY[0] - 0.04, 0.25, fill=False, ec="#777", lw=0.4, ls=(0, (3, 1.5)), zorder=4.4))
    txt(V3, -7.9, 0.48, "bed (behind the cut, dashed)", size=4.2, color="#555", bg=True)
    # walk-in switch is inside O1; P bedroom face: plain lime-wash, optional cheval mirror position
    D.add_patch(Rectangle((-8.60, 1.30), 0.90, 0.60, fill=False, ec="#7a3d97", lw=0.5, ls=(0, (1.5, 1.2)), zorder=4.6))
    txt(V3, -8.15, 1.60, "art (optional,\nhung on P solid zone)", size=4.2, color="#7a3d97", bg=True)
    dim_chain(V3, [YS, NSY[0], NSY[1], POCK[2], O1[0], O1[1], YN], -0.17, "h", ref=-0.10, size=4.4, below=True, over={0: ("skip", 0)})
    dim_chain(V3, [0, 0.10, 0.55, 1.20, 2.40, CLG], -9.37, "v", size=4.4, over={0: (0, 0), 1: (0, 2.6)})
    view_title2(S, 196, 34, 3, "PARTITION P, bedroom face,", "looking W (cut x −2300)", "1:25 · S left, N right")
    notes(S, 215, 140, "BEDROOM NOTES", [
        "1. P moves 200 W (bedroom face x −2969): bedroom 4000 x 3650 = 14.60 m².",
        "2. Bed axis −1250 (was −1040): set by the dressing zone (table front 541",
        "    − 750 − rails 1041). Headboard panel, arch, sconces, nightstands",
        "    and the bench all re-centre on it (A2b §2 logic: everything on the",
        "    headboard wall is symmetric about the bed, not about the room).",
        "3. Dressing A at FD1: old teak 800 x 400 x 760, 2 drawers, cusped 90",
        "    apron, swing mirror; the sitter faces the glass (daylight on the face,",
        "    not behind it). FD1's north half (the way out) stays clear.",
        "4. Task light DL1/DL2 (2 x 5 W, 2700 K, antique brass, aimed 10° W",
        "    onto the face) + 1 W mirror-top LED; dimmer + socket on the nib.",
        "5. No cane near the walk-in: cane only on the two nightstands.",
        "6. Ceiling beams + fan stay exactly as built in A2b (axis −1040);",
        "    the bed axis sits 210 W of them (no ceiling work, see A3-5).",
        "7. Seated at the table, 300 is left behind the stool to the bed",
        "    rails: the E bedside route is blocked while the table is used.",
    ], size=5.0, lh=2.5)
    scale_bar(S, 215, 70, 25, metres=1, step=0.25)
    title_block(S, "A3-4  Bedroom elevations", "1:25", "A3-4")
    save(S, "A3-4_bedroom_elevations", pdf)


# =============================================================== SHEET 5: RCP + lighting / electrical 1:25
def sheet5(pdf):
    S = Sheet(view=(-5.25, 1.35, -9.40, -5.20), scale=25, origin=(16, 86))
    D = S.D
    # walls (plan, light)
    shell(S, bath=False, outside=False)
    wall(S, [-5.25, -5.4625, -5.019, -5.3625], "part", axis="x")
    wall(S, [PX0, YS, PX1, YN], "new", [dict(t="win", a=O1[0], b=O1[1])], axis="y", z=4)
    D.add_patch(Rectangle((PX0, O1[0]), 0.1, O1[1] - O1[0], fc="white", ec=K, lw=0.4, ls=(0, (3, 1.5)), zorder=4.2))
    wall(S, [BLK[1], BLK[2], PX0, YN], "new", axis="x", z=4)
    # walk-in bands (ceiling-high cupboards)
    for x0, x1, tag in ((JB, JF, "WEST BAND 2400–2900\nsliding doors"), (EF, EBK, "EAST BAND\n2400–2900")):
        D.add_patch(Rectangle((x0, YS), x1 - x0, BLK[2] - 0.005 - YS, fc=TEAK, ec=K, lw=0.6, hatch="\\\\\\", zorder=4))
        txt(S, (x0 + x1) / 2, -8.45, tag, size=4.4, rot=90, bg=True)
    # batten + spots
    D.add_patch(Rectangle((XAX - 0.045, YS + 0.05), 0.09, BLK[2] - 0.055 - YS - 0.05, fc="#c9a27a", ec=K, lw=0.5, zorder=5))
    for sx in (-1, 1):
        D.plot([XAX + sx * 0.057] * 2, [YS + 0.05, BLK[2] - 0.055], color=AMB, lw=0.6, ls=(0, (1, 1.2)), zorder=5.2)
    for k, (y, aim) in enumerate(zip(SPOTS, AIM)):
        D.add_patch(Circle((XAX, y), 0.031, fc=BRASS, ec=K, lw=0.4, zorder=6))
        if aim != "0":
            D.annotate("", xy=(XAX + (0.18 if aim == "E" else -0.18), y), xytext=(XAX, y), arrowprops=dict(arrowstyle="-|>", lw=0.6, color=AMB), zorder=8)
        txt(S, XAX + (0.17 if aim == "W" else -0.17), y + 0.09, f"S{k + 1}", size=4.8, color=AMB, weight="bold", bg=True, z=9)
    # walk-in strips, PIR, switch, socket
    D.plot([JF - 0.02] * 2, [YS + 0.03, JY0 - 0.03], color=AMB, lw=1.0, ls=(0, (3, 1)), zorder=6.6)
    D.plot([EF + 0.02] * 2, [YS + 0.03, EY0 - 0.03], color=AMB, lw=1.0, ls=(0, (3, 1)), zorder=6.6)
    D.plot([EF + 0.04] * 2, [-7.30, -6.60], color=AMB, lw=1.6, ls=(0, (1, 1)), zorder=6.7)
    txt(S, -4.55, -7.0, "L1 / L2 hidden\nstrips (lips +\nstiles)", size=4.2, color=AMB, bg=True)
    leader(S, (EF + 0.04, -6.95), (-2.75, -6.95), "L3 PIR toe-kick EA 5 %", size=4.3, color=AMB)
    sw = lambda x, y, s, dx=0.0, dy=0.0: (D.text(x, y, "S", fontsize=6.5, fontweight="bold", ha="center", va="center", zorder=9,
                                                  bbox=dict(boxstyle="round,pad=0.15", fc="white", ec=K, lw=0.5)),
                                           txt(S, x + dx, y + dy, s, size=4.2, bg=True))
    def sock(x, y, s, dx=0.0, dy=0.0, c=K):
        D.add_patch(Circle((x, y), 0.035, fc="white", ec=c, lw=0.7, zorder=9))
        D.plot([x - 0.035, x + 0.035], [y, y], color=c, lw=0.7, zorder=9.1)
        txt(S, x + dx, y + dy, s, size=4.2, bg=True, color=c)
    sw(-3.30, -5.68, "SW-W: S1–S6 dimmer\n+ strips (inside O1)", dx=0.0, dy=-0.16)
    sock(-3.15, -5.66, "", 0, 0)
    # bedroom: ceiling set AS BUILT (A2b): 2 teak beams on -1040 +- 1000 and the fan on -1040, all unchanged
    for bx in BEAMS:
        D.add_patch(Rectangle((bx - BEAM_W / 2, YS), BEAM_W, YN - YS, fc="#e6d3b8", ec=K, lw=0.6, zorder=4.5))
    leader(S, (BEAMS[0], -6.62), (-2.85, -6.62) if False else (-1.92, -6.62),
           "teak beams 150 x 190, soffit 2710,\nx −2040 / −40: AS BUILT (A2b),\nunchanged, no work", size=6.5)
    D.add_patch(Circle(FAN, FAN_R, fill=False, ec=K, lw=0.5, ls=(0, (4, 2)), zorder=5))
    D.add_patch(Circle(FAN, 0.13, fc="white", ec=K, lw=0.7, zorder=5.1))
    txt(S, FAN[0] - 0.15, FAN[1] - 0.87, "existing FAN Ø1320 (A2b), unchanged:\nstays on −1040, 210 E of the bed axis\n(opal 30 %, 2700 K)", size=6.5, bg=True)
    L(S, [BX, BX], [-9.05, -6.84], lw=0.4, color="#555", ls=(0, (8, 2, 1, 2)))
    txt(S, BX - 0.35, -8.80, "bed axis −1250", size=6.5, color="#555", bg=True)
    for (x, y) in ((BEAMS[0], -7.20), (BEAMS[1], -7.20), (BEAMS[0], -6.10), (BEAMS[1], -6.10)):
        lamp(S, x, y, r=0.05)
    leader(S, (BEAMS[1] + 0.05, -6.10), (0.12, -6.32), "B1–B4 brass spots\non the beams, 7 W", size=6.5, color=AMB)
    for x in (BX - 0.95, BX + 0.95):
        D.add_patch(Rectangle((x - 0.06, YS), 0.12, 0.06, fc=BRASS, ec=K, lw=0.4, zorder=6))
    txt(S, -1.25, -9.27, "sconces WL-B (bed panel, z 1450) · bedside 2-way switches + sockets on the panel", size=6.5, color=AMB, bg=True)
    for k, (x, y) in enumerate(DL):
        lamp(S, x, y, r=0.05, fc=BRASS)
        D.annotate("", xy=(x - 0.20, y), xytext=(x, y), arrowprops=dict(arrowstyle="-|>", lw=0.6, color=AMB), zorder=8)
    txt(S, 0.86, -6.55, "FD1 2000\n(N half =\nway out)", size=6.5, bg=True)
    txt(S, 0.62, -7.70, "DL1 / DL2 face\nlights, aimed 10° W", size=6.5, color=AMB, weight="bold", bg=True)
    D.add_patch(Rectangle((DT[0], DT[2]), DT[1] - DT[0], DT[3] - DT[2], fill=False, ec="#777", lw=0.4, ls=(0, (2, 1.5)), zorder=4.5))
    sock(SOCK[0], SOCK[1] + 0.05, "", 0, 0)
    leader(S, (SOCK[0], SOCK[1] + 0.05), (-0.25, -8.74), "nib N face: twin 6/16 A\n+ USB-C z 850, DL dimmer\nz 1100 (skirting trunking)", size=6.5)
    sock(NSW[0] + 0.2, NSY[0] + 0.06, ""); sock(NSE[0] + 0.2, NSY[0] + 0.06, "")
    sw(0.00, -5.62, "SW-D: fan, B1–B4, master off\n(existing board, ASSUMED)", dx=-0.45, dy=-0.27)
    D.plot([0.0, 0.0], [-5.47, -5.55], color=K, lw=0.5, zorder=8)
    # dims
    dim_chain(S, [XW21, JF, XAX, EF, PX0], -9.32, "h", size=4.8, over={0: (0, 0)})
    dim_chain(S, [YS] + list(SPOTS)[::-1] + [BLK[2]], -5.13, "v", size=4.6, over={6: (0, 0)})
    dim_chain(S, [PX1, BEAMS[0], BEAMS[1], DL[0][0], XE], -5.32, "h", size=4.6)
    dim_chain(S, [YS, DL[1][1], DL[0][1], FD1N[0]], 1.25, "v", size=4.6)
    north_arrow(S, 398, 270)
    scale_bar(S, 300, 92, 25, metres=1, step=0.25)
    legend(S, 300, 255, [("lamp", "Antique-brass spot / downlight 2700 K"), ("strip", "Hidden LED strip 2700 K (CRI ≥ 95)"),
                         ("sock", "Socket 6/16 A (+ USB-C)"), ("sw", "Switch / dimmer plate (brass)"),
                         ("over", "Walk-in band (ceiling-high)"), ("assumed", "ASSUMED / to verify on site"),
                         ("new", "New P / notch fill")], rowh=4.4, size=5.2)
    table(S, 16, 80, ["Tag", "Fitting (all antique brass, 2700 K, CRI ≥ 95, dimmable)", "Position", "W", "Control"], [
        ["S1", "brass cylinder Ø62, honeycomb louvre, 36°, straight down", "landing, batten y −6100", "7", "SW-W dimmer"],
        ["S2–S5", "same, aimed 20° alternately W / E onto the run fronts", "batten y −6850 … −8350", "4 x 7", "SW-W dimmer"],
        ["S6", "same, straight down (W2 end; replaces A2b S6–S8)", "batten y −8850", "7", "SW-W dimmer"],
        ["C1, L1/L2, L3", "batten rebate wash; lip + stile strips; PIR toe-kick", "walk-in", "1 + 14 + 3", "with S / door contact / PIR"],
        ["DL1 / DL2", "brass adjustable spot (same family), aimed at the face", "x 620, y −8100 / −8500", "2 x 5", "nib dimmer"],
        ["mirror LED", "1 W strip in the swing-mirror top rail", "dressing table", "1", "nib dimmer"],
        ["FAN (existing)", "A2b fan Ø1320, opal 30 %: unchanged, on −1040 (no work)", "bedroom", "—", "SW-D"],
        ["B1–B4, WL-B", "brass spots on the as-built beams; bed sconces on the panel", "bedroom", "4 x 7 / —", "SW-D / bedside 2-way"],
    ], [24, 108, 54, 18, 40], size=4.9, rowh=3.9)
    notes(S, 296, 212, "ELECTRICAL NOTES", [
        "1. New wiring only in new work: P, notch fill, run carcasses,",
        "    headboard panel, batten. No chasing of RCC (MZ-09, MZ-12,",
        "    SE nib): the nib socket is fed in a teak skirting trunking",
        "    from the E bedside point (surface, no new recess).",
        "2. A2b S7/S8, S6 spur and the dressing-alcove circuit are",
        "    deleted; the walk-in circuit is unchanged in load.",
        "3. Bedroom beams + fan stay exactly as built in A2b (on −1040):",
        "    no ceiling work except DL1 / DL2. SW-D board position is",
        "    taken from the v8 model, not a survey: ASSUMED (purple).",
        "4. No plumbing changes anywhere.",
        "5. CLG 2900 flat; walk-in batten underside 2860.",
    ], size=5.0, lh=2.55)
    title_block(S, "A3-5  Reflected ceiling + lighting / electrical", "1:25", "A3-5")
    save(S, "A3-5_rcp_lighting", pdf)


# =============================================================== SHEET 6: sections 1:25 + details 1:5
def sheet6(pdf):
    S = Sheet(view=None, scale=25, origin=None)
    # --- section A-A at y -7.80 looking N (u = x)
    V = sub(S, (-5.35, -1.30, -0.30, 3.02), (22, 152), 25)
    D = V.D
    slab(V, -5.25, -1.40)
    cutwall(V, -5.019, XW19, kind="part") if False else None
    D.add_patch(Rectangle((-5.019, -0.15), 0.10, CLG + 0.30, fc="#b8b8b8", ec=K, lw=1.0, zorder=4))     # bath partition (cut)
    D.add_patch(Rectangle((-5.25, -0.15), 0.231, CLG + 0.30, fc="#f2f2f2", ec="none", zorder=3.1))
    txt(V, -5.13, 1.3, "BATH", size=4.6, rot=90, bg=True)
    cutwall(V, PX0, PX1, kind="new")
    # west run cut (WB): battens, carcass, rails
    D.add_patch(Rectangle((XW19, 0.10), JB - XW19, ZB - 0.10, fill=False, ec="#666", lw=0.3, hatch="..", zorder=4.5))
    D.add_patch(Rectangle((JB, 0), JF - JB, 0.10, fc="#7a5a3a", ec=K, lw=0.4, zorder=5))
    D.add_patch(Rectangle((JB, 0.10), JF - JB, ZB - 0.10, fill=False, ec=K, lw=1.0, zorder=5.5))
    D.add_patch(Rectangle((JB, 0.10), 0.018, ZB - 0.10, fc=K, zorder=5.6))
    D.add_patch(Rectangle((JB, SHELF), JF - JB, 0.022, fc=K, zorder=5.6))
    for zr in (1.98, 1.03):
        D.add_patch(Circle(((JB + JF) / 2, zr), 0.013, fc=BRASS, ec=K, lw=0.3, zorder=5.7))
        D.add_patch(Polygon([(JB + 0.05, zr - 0.06), (JF - 0.05, zr - 0.06), ((JB + JF) / 2, zr)], closed=True, fill=False, ec="#888", lw=0.3, zorder=5.6))
        D.add_patch(Rectangle((JB + 0.07, zr - 0.06 - 0.75 if zr > 1.5 else 0.28), JF - JB - 0.14, 0.75 if zr > 1.5 else zr - 0.34, fill=False, ec="#aaa", lw=0.3, zorder=5.5))
    # east run cut (EB shoes)
    D.add_patch(Rectangle((EF, 0), EBK - EF, 0.10, fc="#7a5a3a", ec=K, lw=0.4, zorder=5))
    D.add_patch(Rectangle((EF, 0.10), EBK - EF, ZB - 0.10, fill=False, ec=K, lw=1.0, zorder=5.5))
    D.add_patch(Rectangle((EBK - 0.012, 0.10), 0.012, ZB - 0.10, fc="#d8c2a0", ec=K, lw=0.4, zorder=5.6))
    for zs in (0.12, 0.29, 0.46, 0.63, 0.80, 0.97):
        D.plot([EF + 0.02, EBK - 0.02], [zs + 0.03, zs - 0.03], color=K, lw=0.8, zorder=5.6)   # tilted shoe shelves
    for zs in (1.14, SHELF):
        D.add_patch(Rectangle((EF, zs), EBK - EF, 0.022, fc=K, zorder=5.6))
    D.add_patch(Circle((EF + 0.12, 1.98), 0.013, fc=BRASS, ec=K, lw=0.3, zorder=5.7))
    for x0, x1 in ((JB, JF), (EF, EBK)):
        D.add_patch(Rectangle((x0, ZB), x1 - x0, CLG - ZB, fc=TEAKM, ec=K, lw=1.0, zorder=5.5))
        D.add_patch(Rectangle((x0, ZB), x1 - x0, 0.022, fc=K, zorder=5.6))
        D.plot([x0 + 0.02, x0 + 0.02], [ZB + 0.01, DOOR_TOP], color=K, lw=0.4, zorder=5.7)
        D.plot([x0 + 0.045, x0 + 0.045], [ZB + 0.01, DOOR_TOP], color=K, lw=0.4, zorder=5.7) if x0 == EF else None
    D.add_patch(Polygon([(XAX - 0.045, CLG), (XAX + 0.045, CLG), (XAX + 0.045, BATZ), (XAX - 0.045, BATZ)], closed=True, fc=TEAKD, ec=K, lw=0.6, zorder=6))
    D.add_patch(Rectangle((XAX - 0.031, BATZ - 0.135), 0.062, 0.135, fc=BRASS, ec=K, lw=0.4, zorder=6))
    for s in (-1, 1):
        D.plot([XAX, XAX + s * 0.55], [BATZ - 0.135, 1.2], color=AMB, lw=0.4, ls=(0, (2, 1.5)), zorder=5.9)
    # person in the passage (scale figure)
    D.add_patch(Ellipse((XAX, 1.62), 0.18, 0.22, fill=False, ec="#777", lw=0.5, zorder=5.8))
    D.add_patch(Polygon([(XAX - 0.23, 1.45), (XAX + 0.23, 1.45), (XAX + 0.16, 0.85), (XAX + 0.10, 0.0), (XAX - 0.10, 0.0), (XAX - 0.16, 0.85)],
                        closed=True, fill=False, ec="#777", lw=0.5, zorder=5.8))
    txt(V, XAX, 0.55, "shoulder\n≈ 460–520", size=4.0, color="#555", bg=True)
    # bedroom: nightstand / bed side, P bedroom face
    D.add_patch(Rectangle((BX - RAIL, 0.10), -1.30 - (BX - RAIL), 0.25, fc=TEAK, ec=K, lw=0.5, zorder=5))
    D.add_patch(Rectangle((BX - RAIL + 0.02, 0.35), -1.30 - (BX - RAIL), 0.25, fc="white", ec=K, lw=0.5, zorder=5))
    D.add_patch(Rectangle((BX - POST, 0), 0.067, 0.75, fill=False, ec="#777", lw=0.4, ls=(0, (3, 1.5)), zorder=5))
    txt(V, -1.75, 0.80, "bed (rail)", size=4.4, bg=True)
    D.add_patch(Rectangle((PX1, 0), 0.0, 0.0, zorder=1))
    dim_chain(V, [XW19, JB, JF, EF, PX0, PX1, BX - POST], -0.17, "h", ref=-0.10, size=4.4, below=True, over={0: (0, 2.6), 4: (0, 0)})
    brk(V, -1.36, -0.30, 3.02, "v", side=1, depth=0.2)
    dim_chain(V, [0, 0.10, 1.03, 1.98, SHELF, ZB, DOOR_TOP, CLG], -5.20, "v", size=4.2,
              over={0: (0, 2.6), 1: (0, 0), 4: (0, 2.6), 6: (0, 2.6)})
    leader(V, ((PX0 + PX1) / 2, 2.65), (-2.75, 2.60), "P 100 full height to slab\n(2 x 12.5 board + mineral wool)", size=4.3)
    leader(V, (EBK - 0.006, 1.6), (-2.75, 1.80), "EB back 12 (removable)\n6 gap to P", size=4.2)
    view_title(S, 22, 145, "A", "SECTION A–A — WB / EB, P, bed (looking N)", "1:25 · cut y −7800")
    # --- section B-B at x = XAX looking W (u = y)
    V2 = sub(S, (-9.60, -5.15, -0.30, 3.02), (214, 152), 25)
    D = V2.D
    slab(V2, -9.50, -5.25)
    cutwall(V2, -9.2225, YS)
    cutwall(V2, BLK[2], -5.3625)
    D.add_patch(Rectangle((-9.70, 0.30), 0.0, 0.0, zorder=1))
    D.add_patch(Rectangle((-9.2225, 0.30), 0.11, 2.10, fc="#dde8ee", ec=K, lw=0.8, zorder=4.5))      # W2 in the cut wall
    txt(V2, -9.30, 1.35, "W2", size=4.6, rot=90, bg=True)
    # west run elevation beyond (simplified: panels + rails)
    for y0, y1 in WP:
        D.add_patch(Rectangle((y1, 0.10), y0 - y1, ZB - 0.10, fc=TEAKD, ec=K, lw=0.4, zorder=5))
    D.add_patch(Rectangle((YS, 0), JY0 - YS, 0.10, fc="#7a5a3a", ec=K, lw=0.4, zorder=5))
    for (y0, y1), k in zip(WBAYS, ("long", "dhang", "dhang")):
        D.add_patch(Rectangle((y1, 0.10), y0 - y1, ZB - 0.10, fc="#f6f1e6", ec=K, lw=0.4, zorder=4.8))
        D.add_patch(Rectangle((y1, SHELF), y0 - y1, 0.022, fc=TEAK, ec=K, lw=0.4, zorder=5.2))
        for zr in ((1.98,) if k == "long" else (1.98, 1.03)):
            D.plot([y1 + 0.02, y0 - 0.02], [zr, zr], color=BRASS, lw=1.4, zorder=5.3)
    band_elev(V2, YS, BLK[2] - 0.005, [p[0] for p in WP[1:-1]])
    D.add_patch(Rectangle((D1[0], 0), D1[1] - D1[0], 2.40, fc="white", ec=K, lw=0.7, zorder=4.5))
    txt(V2, (D1[0] + D1[1]) / 2, 1.2, "D1\n(beyond)", size=4.6, bg=True)
    D.add_patch(Polygon([(YS + 0.05, CLG), (BLK[2] - 0.055, CLG), (BLK[2] - 0.095, BATZ), (YS + 0.09, BATZ)], closed=True, fc=TEAKD, ec=K, lw=0.6, zorder=6))
    for y in SPOTS:
        D.add_patch(Rectangle((y - 0.031, BATZ - 0.135), 0.062, 0.135, fc=BRASS, ec=K, lw=0.4, zorder=6.1))
    D.add_patch(Rectangle((YS, 0), 0.35, 0.28, fc="white", ec=OPT, lw=0.8, ls=(0, (1, 1)), zorder=6))
    dim_chain(V2, [YS, JY0, D1[0], D1[1]], -0.17, "h", ref=-0.10, size=4.4, below=True, over={1: (0, 2.6)})
    dim_chain(V2, [0, 0.30, ZB, DOOR_TOP, CLG], -9.56, "v", size=4.2, over={0: (0, 0), 3: (0, 0)})
    leader(V2, (-7.6, BATZ + 0.02), (-7.9, 2.30), "batten 90 x 40 on the passage axis,\n50 off both ends, S1–S6 (36°, 2700 K)", size=4.3, color="#7a5a3a")
    view_title(S, 214, 145, "B", "SECTION B–B — passage axis, looking W", "1:25 · cut x −3844")
    # --- Detail 1 (1:5): head of P at the pocket (E-W section at y -7.0)
    V3 = sub(S, (-3.24, -2.84, 2.32, 2.93), (20, 44), 10)
    D = V3.D
    D.add_patch(Rectangle((-3.24, CLG), 0.40, 0.03, fc="white", ec=K, lw=0.9, hatch="////", zorder=3))
    txt(V3, -3.04, 2.915, "RCC slab", size=5.0, bg=True)
    D.add_patch(Rectangle((PX0, 2.40), 0.10, CLG - 2.40, fc="white", ec=K, lw=0.8, zorder=4))                 # head (studs + board)
    D.add_patch(Rectangle((PX0 + SK, 2.40), 0.10 - 2 * SK, CLG - 2.40, fc="#dcdcdc", ec=K, lw=0.4, hatch="xx", zorder=4.1))
    D.add_patch(Rectangle((PX0, 2.40), SK, CLG - 2.40, fc="white", ec=K, lw=0.5, zorder=4.2))
    D.add_patch(Rectangle((PX1 - SK, 2.40), SK, CLG - 2.40, fc="white", ec=K, lw=0.5, zorder=4.2))
    D.add_patch(Rectangle((PX0, 2.34), SK, 0.06, fc="white", ec=K, lw=0.5, zorder=4.2))
    D.add_patch(Rectangle((PX1 - SK, 2.34), SK, 0.06, fc="white", ec=K, lw=0.5, zorder=4.2))
    D.add_patch(Rectangle((PX0 + SK + 0.005, 2.375), 0.10 - 2 * SK - 0.01, 0.025, fc="#888", ec=K, lw=0.5, zorder=4.3))  # steel head track
    D.add_patch(Rectangle(((PX0 + PX1) / 2 - 0.0175, 2.33), 0.035, 0.032, fc=TEAK, ec=K, lw=0.6, zorder=4.2))  # leaf top (2380)
    D.add_patch(Rectangle(((PX0 + PX1) / 2 - 0.004, 2.362), 0.008, 0.013, fc="#555", zorder=4.3))
    # east band (walk-in side) against P
    D.add_patch(Rectangle((-3.24, ZB), PX0 - 0.006 + 3.24, 0.022, fc=TEAK, ec=K, lw=0.6, zorder=4))
    D.add_patch(Rectangle((PX0 - 0.006 - 0.012, ZB + 0.022), 0.012, CLG - ZB - 0.067, fc="#d8c2a0", ec=K, lw=0.4, zorder=4))
    D.add_patch(Rectangle((-3.24, CLG - 0.045), PX0 - 0.006 + 3.24, 0.045, fc=TEAKD, ec=K, lw=0.5, zorder=4))
    txt(V3, -3.12, 2.62, "east band\n(cupboard)", size=5.0, bg=True)
    D.add_patch(Rectangle((PX1, 2.40), 0.004, CLG - 2.40, fc="#f4eee2", ec=K, lw=0.3, zorder=4))
    D.add_patch(Rectangle((PX1, 2.34), 0.0, 0.0, zorder=1))
    for (xy, xt, s) in (((PX0 + 0.05, 2.388), (-2.835, 2.465), "steel pocket head track\n(kit, 100 wall) at 2400"),
                        (((PX0 + PX1) / 2, 2.345), (-2.835, 2.36), "35 teak leaf, top 2380\n(14 clear each side)"),
                        ((PX1 - 0.009, 2.60), (-2.835, 2.62), "12.5 board + 6 ply skin\n(18.5), screw-fixed to\nthe kit only"),
                        ((PX1 + 0.002, 2.76), (-2.835, 2.765), "lime skim, bedroom face"),
                        ((PX0 + 0.05, 2.70), (-2.835, 2.865), "head: steel studs +\nmineral wool to slab")):
        leader(V3, xy, (-2.80, xt[1]), s, size=4.4)
    dim_chain(V3, [PX0, PX1], 2.31, "h", size=4.4, over={0: (0, 0)})
    brk(V3, -3.225, ZB - 0.03, CLG, "v", side=-1, depth=0.03)
    view_title(S, 20, 128, 1, "DETAIL 1 — head of P at the pocket", "1:10 · section at y −7000")
    # --- Detail 2 (1:5): plan junction EA end / O1 jamb / pocket mouth / P
    V4 = sub(S, (-3.50, -2.90, -6.70, -6.44), (132, 46), 5)
    D = V4.D
    # P with pocket skins south of mouth
    D.add_patch(Rectangle((PX0, -6.70), SK, O1[0] + 6.70, fc=NEWC, ec=K, lw=0.5, zorder=4))
    D.add_patch(Rectangle((PX1 - SK, -6.70), SK, O1[0] + 6.70, fc=NEWC, ec=K, lw=0.5, zorder=4))
    D.add_patch(Rectangle(((PX0 + PX1) / 2 - 0.0175, -6.70), 0.035, 0.155, fc=TEAK, ec=K, lw=0.7, zorder=4.1))   # leaf stowed
    txt(V4, (PX0 + PX1) / 2 + 0.002, -6.66, "leaf", size=4.2, rot=90, bg=True)
    # O1 teak liners 15 + architraves 60 bedroom side
    D.add_patch(Rectangle((PX0, O1[0]), 0.10, 0.015, fc=TEAKD, ec=K, lw=0.5, zorder=4.2))
    D.add_patch(Rectangle((PX1, O1[0] - 0.045), 0.015, 0.105, fc=TEAKD, ec=K, lw=0.5, zorder=4.2))
    D.add_patch(Rectangle((PX0 + SK, O1[0] - 0.006), 0.10 - 2 * SK, 0.006, fc="#888", zorder=4.2))   # pocket edge stop
    # EA end panel 22 + 45 teak return, back 12 + 6 gap
    D.add_patch(Rectangle((EF, EP[0][1]), EBK - 0.012 - EF, 0.022, fc=TEAKD, ec=K, lw=0.6, zorder=4.3))
    D.add_patch(Rectangle((EBK - 0.012, -6.70), 0.012, EY0 - 0.022 + 6.70 + 0.022, fc="#d8c2a0", ec=K, lw=0.5, zorder=4.3))
    D.add_patch(Rectangle((EF, EP[0][1] - 0.13), 0.022, 0.13, fc=TEAKD, ec=K, lw=0.6, zorder=4.3))          # front stile
    D.add_patch(FancyBboxPatch((EF - 0.002, EY0 - 0.002), 0.045, 0.012, boxstyle="round,pad=0,rounding_size=0.005", fc=TEAKD, ec=K, lw=0.5, zorder=4.4))
    for yy in (-6.60, -6.68):
        D.add_patch(Circle((EBK - 0.006, yy), 0.004, fc="white", ec=K, lw=0.4, zorder=4.5))
    D.add_patch(Rectangle((EF + 0.03, -6.70), EBK - EF - 0.06, 0.10, fill=False, ec="#777", lw=0.4, hatch="////", zorder=4.2))
    txt(V4, -3.30, -6.65, "EA drawers", size=4.6, bg=True)
    txt(V4, -3.42, -6.48, "LANDING", size=5.0, style="italic", bg=True)
    txt(V4, -2.92, -6.50, "BEDROOM", size=5.0, style="italic", bg=True)
    leader(V4, (EBK - 0.006, -6.68), (-3.45, -6.735), "EA back 12 on screws (●), removable: pocket-track access", size=4.4)
    leader(V4, (EF + 0.02, EY0 - 0.004), (-3.49, -6.415), "22 end panel + 45 rounded teak return", size=4.4)
    leader(V4, (PX1 + 0.008, O1[0] + 0.03), (-2.89, -6.47), "15 liner +\n60 architrave", size=4.4)
    leader(V4, (PX0 + 0.05, O1[0] - 0.003), (-2.89, -6.56), "pocket edge\nstop", size=4.4)
    dim_chain(V4, [EF, EBK, PX0, PX1], -6.555, "h", size=4.2, over={1: (0, 2.6)})
    brk(V4, -6.692, -3.50, -2.90, "h", side=-1, depth=0.02)
    brk(V4, -3.485, -6.70, -6.44, "v", side=-1, depth=0.02)
    view_title(S, 132, 128, 2, "DETAIL 2 — run / P / O1 junction", "1:5 · plan at y −6543")
    notes(S, 132, 36, "", [
        "EA stands on its own back: no fixings into the pocket zone; the run is fixed to the floor, the band",
        "and P's solid zone south of the pocket end stud (y −7543) only. 6 gap = shadow line + tolerance.",
    ], size=4.5, lh=2.2)
    scale_bar(S, 300, 122, 25, metres=1, step=0.25, label="SCALE 1:25 (sections)")
    scale_bar(S, 300, 102, 10, metres=0.4, step=0.1, label="SCALE 1:10 (detail 1)")
    scale_bar(S, 300, 82, 5, metres=0.2, step=0.05, label="SCALE 1:5 (detail 2)")
    title_block(S, "A3-6  Sections + partition / pocket details", "1:25 / 1:10 / 1:5", "A3-6")
    save(S, "A3-6_sections_details", pdf)


if __name__ == "__main__":
    out = dict(variants=VARIANTS, checks=CK, storage=ST)
    json.dump(out, open(os.path.join(HERE, "variants.json"), "w"), indent=1, default=float)
    with PdfPages(os.path.join(HERE, "master_suite_A3.pdf")) as pdf:
        for f in (sheet1, sheet2, sheet3, sheet4, sheet5, sheet6):
            f(pdf)
    for k, v in CK.items(): print(f"{k:38s} {v:.3f}")
    print(json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in ST.items()}, default=str))
    for v in VARIANTS: print({k: (round(x, 3) if isinstance(x, float) else x) for k, x in v.items()})
