#!/usr/bin/env python3
"""Apartment 13C - master suite: comparison sheet A2b rev 3 vs option A3 (one A3 landscape sheet).

Both 1:50 key plans side by side at the same scale + comparison table. Geometry is imported from the
two sets' own generators (a2b/draw_a2b.py and a3/draw_a3.py); nothing is re-derived here except where
marked "derived" (simple arithmetic on numbers both docs state). Wall rendering uses the A2b helpers
(adapted from plans/master-walkin-wardrobe/draw.py) for BOTH plans, so line weights and hatches match.

Run:  python3 draw_compare.py   -> compare_A2b_vs_A3.pdf + compare_A2b_vs_A3.png (150 dpi)
"""
import importlib.util, os, textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon, FancyBboxPatch
from matplotlib.backends.backend_pdf import PdfPages

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


A = load("draw_a2b", os.path.join(HERE, "a2b", "draw_a2b.py"))   # A2b rev 3
B = load("draw_a3", os.path.join(HERE, "a3", "draw_a3.py"))      # A3 (rev A3-1)

K = "black"; PT = 0.3528
DATE = "2026-12-05"
FLAG = "#b02a1a"
VIEW = (-5.25, 1.50, -10.25, -4.95)          # same window for both plans (scene m)
SC = 50


# ------------------------------------------------------------------ plan A2b (as its own key plan)
def plan_a2b(V):
    A.plan_walls(V); A.plan_doors(V)
    A.runs_plan(V, detail=True, tags=True, tagsize=5)
    A.alcove_plan(V, detail=True)
    A.bedroom_furn(V, rug=False)
    A.route(V, [(0.54, -5.55), (0.40, -6.05), (-2.20, -6.12), (-3.744, -6.12), (-4.70, -6.12), (-5.20, -6.12)])
    A.room(V, -1.04, -7.75, "MASTER BEDROOM", "3800 x 3650 = 13.87 m²", size=7.2)
    A.txt(V, -3.744, -7.30, "WALK-IN\n6.83 m² †", size=5.6, weight="bold", bg=True)
    A.txt(V, -3.919, -8.42, "dressing\nalcove", size=5.2, style="italic", bg=True)
    # chains on the same lines as the A3 plan
    A.dim_chain(V, [A.XW, A.JF, A.EF, A.PX0, A.PX1, A.XE], -10.12, "h", ref=-9.85, size=5.8, over={3: (0, 2.2)})
    A.dim_chain(V, [A.PX1, A.BED[0], A.BED[1], A.XC, A.XE], -6.62, "h", size=5.6,
                fmt=lambda a, b: f"{abs(b - a) * 1000:.0f}", over={3: "skip"})
    A.leader(V, (0.45, -6.875), (-0.35, -5.14), "bed foot → mirror (12°) 798: FAILS ≥ 800 by 2\n(10° → 814, flat → 901)", size=5.4, color=FLAG)
    A.leader(V, (-2.82, -6.30), (-2.60, -5.12), "P + pocket O1 899", size=5.4)
    A.txt(V, 1.34, -6.55, "50", size=5.6)
    A.txt(V, -1.04, -7.98, "axis −1040 = beams / fan axis", size=5.0, color="#444", bg=True)


# ------------------------------------------------------------------ plan A3 (geometry from draw_a3.py)
def runs_a3(V):
    R, L = A.R, A.L
    # west run 3 bays (WA long hang, WB / WC double hang)
    R(V, B.JB, B.YS + 0.020, B.JF, B.JY0, lw=A.LW_JOIN, fc=A.JOINC)
    for a, b in B.WP:
        R(V, B.JB, b, B.JF, a, lw=0.4, fc="#e8d8c0")
    xr = (B.JB + B.JF) / 2
    for i, (y0, y1) in enumerate(B.WBAYS):
        L(V, [xr, xr], [y0 - 0.03, y1 + 0.03], lw=0.6, ls="-.")
        if i > 0:
            L(V, [xr + 0.03, xr + 0.03], [y0 - 0.03, y1 + 0.03], lw=0.4, ls="-.")
        n = 8
        for j in range(1, n):
            yy = y0 + (y1 - y0) * j / n
            L(V, [B.JB + 0.07, B.JF - 0.07], [yy + 0.012, yy - 0.012], lw=0.25, c="#777")
    # east run (382 carcass + 12 removable back + 6 to P): EA drawers, EB shoes + end-on rail, EC 2 drawers + shelves
    R(V, B.EF, B.YS + 0.020, B.EBK, B.EY0, lw=A.LW_JOIN, fc=A.JOINC)
    for a, b in B.EP:
        R(V, B.EF, b, B.EBK, a, lw=0.4, fc="#e8d8c0")
    L(V, [B.EBK - 0.012, B.EBK - 0.012], [B.YS + 0.02, B.EY0], lw=0.3, ls=(0, (2, 1)))
    (a0, a1), (b0, b1), (c0, c1) = B.EBAYS
    R(V, B.EF + 0.01, a1, B.EBK - 0.02, a0, lw=0.0, fc="none", hatch="////", ec="#999")
    R(V, B.EF + 0.01, b1, B.EBK - 0.02, b0, lw=0.0, fc="none", hatch="xx", ec="#999")
    R(V, B.EF + 0.01, (c0 + c1) / 2, B.EBK - 0.02, c0, lw=0.0, fc="none", hatch="////", ec="#999")
    yc = (b0 + b1) / 2 + 0.25
    L(V, [B.EF + 0.04, B.EBK - 0.04], [yc, yc], lw=0.6, ls="-.")
    # optional low bench under W2 (dotted)
    R(V, B.JF + 0.01, B.YS, B.EF - 0.01, B.YS + 0.35, lw=0.5, ls=(0, (1, 1)), fc="none", ec="#2f7d6d", z=6)
    for s, (y0, y1), x in list(zip(B.WNAMES, B.WBAYS, [xr] * 3)) + list(zip(B.ENAMES, B.EBAYS, [(B.EF + B.EBK) / 2] * 3)):
        V.D.text(x, (y0 + y1) / 2, s, fontsize=5, ha="center", va="center", zorder=12, fontweight="bold",
                 bbox=dict(fc="white", ec=K, lw=0.4, boxstyle="round,pad=0.2"))


def bedroom_a3(V):
    R, L = A.R, A.L
    BX, POST, RAIL = B.BX, B.POST, B.RAIL
    h0, h1 = B.BEDY
    R(V, BX - B.HB, -9.1035, BX + B.HB, -9.0675, lw=0.4, fc="#e8d8c0")          # headboard panel
    R(V, BX - RAIL, h0, BX + RAIL, h1, lw=0.6, z=4)                              # frame (2082, A3 set)
    R(V, BX - POST, B.NSY[1] + 0.02, BX + POST, h1, lw=0.35, ls=(0, (2.5, 1.5)), fc="none", z=4.3)
    for px in ((BX - 0.92, BX - 0.06), (BX + 0.06, BX + 0.92)):
        V.D.add_patch(FancyBboxPatch((px[0], h0 + 0.10), px[1] - px[0], 0.30, boxstyle="round,pad=0,rounding_size=0.05",
                                     fc="white", ec="#555", lw=0.3, zorder=4.5))
    L(V, [BX - POST + 0.02, BX + POST - 0.02], [-8.30, -8.42], lw=0.3, c="#777", z=4.5)
    for xx in (BX - POST, BX + POST - 0.09):
        R(V, xx, h1, xx + 0.09, h1 + 0.09, lw=0.5, fc="#e8d8c0", z=4.6)
    for a, c in (B.NSW, B.NSE):
        R(V, a, B.NSY[0], c, B.NSY[1], lw=A.LW_FURN, ec="#444")
    R(V, B.BENCH[0], B.BENCH[1], B.BENCH[2], B.BENCH[3], lw=A.LW_FURN, ec="#444")
    V.D.add_patch(Polygon(B.mirror_poly(), closed=True, fc="#8f6a44", ec=K, lw=0.5, zorder=6))
    # FD1 sheer stack, dressing table A, swing mirror, stool, use zone
    R(V, B.SHEER[0], B.SHEER[2], B.SHEER[1], B.SHEER[3], lw=0.3, fc="#f4eee2", ec="#888", hatch="....", z=5.5)
    x0, x1, y0, y1 = B.DT
    R(V, x0, y0, x1, y1, lw=A.LW_FURN + 0.15, fc="#f3e9da", z=6.6)
    ym = (y0 + y1) / 2
    L(V, [x1 - 0.10] * 2, [ym - 0.17, ym + 0.17], lw=1.4, z=6.8)
    V.D.add_patch(Circle(B.STOOL[:2], B.STOOL[2], fc="none", ec=K, lw=A.LW_FURN, ls=(0, (2, 1)), zorder=6.7))
    R(V, BX + RAIL, -8.60, x0, -8.00, lw=0.4, ls=(0, (2, 1.5)), fc="#e7f0e2", ec="#3d6b35", z=6.5, alpha=0.8)
    # ceiling beams + fan (unchanged, overhead) to show the 210 offset
    for bx in B.BEAMS:
        R(V, bx - B.BEAM_W / 2, B.YS, bx + B.BEAM_W / 2, B.YN, lw=0.3, ls=(0, (6, 2)), fc="none", ec="#7a5a3a", z=3.8)


def plan_a3(V):
    sv = (A.PX0, A.PX1)
    A.PX0, A.PX1 = B.PX0, B.PX1               # partition P 200 W (same build / pocket y)
    try:
        A.plan_walls(V); A.plan_doors(V)
    finally:
        A.PX0, A.PX1 = sv
    runs_a3(V); bedroom_a3(V)
    A.route(V, [(0.54, -5.55), (0.40, -6.05), (-2.20, -6.12), (-3.844, -6.12), (-4.70, -6.12), (-5.20, -6.12)])
    A.room(V, -1.25, -7.75, "MASTER BEDROOM", "4000 x 3650 = 14.60 m²", size=7.2)
    A.txt(V, B.XAX, -7.30, "WALK-IN\n6.35 m² †", size=5.6, weight="bold", bg=True)
    ck = B.CK
    A.dim_chain(V, [B.XW21, B.JF, B.EF, B.PX0, B.PX1, B.XE], -10.12, "h", ref=-9.85, size=5.8, over={3: (0, 2.2)})
    A.dim_chain(V, [B.PX1, B.BX - B.POST, B.BX + B.POST, B.XC, B.XE], -6.62, "h", size=5.6, over={3: "skip"})
    A.dim_chain(V, [B.BX + B.RAIL, B.DT[0]], -7.86, "h", size=5.4, fmt=lambda a, b: f"{ck['dt_front_to_bed_rails']*1000:.0f} free")
    A.dim_chain(V, [B.BX + B.RAIL, B.STOOL[0] - B.STOOL[2]], -8.80, "h", size=5.4,
                fmt=lambda a, b: f"{ck['stool_back_to_bed_rails']*1000:.0f} seated", color=FLAG, over={0: (2.0, 0)})
    A.txt(V, 0.66, -8.30, "DRESSING A", size=5.0, rot=90, weight="bold")
    A.leader(V, (0.86, -6.75), (-0.35, -5.12), f"bed foot → mirror (12°) {ck['bed_foot_to_mirror']*1000:.0f}: passes", size=5.4)
    A.leader(V, (-2.98, -6.30), (-2.60, -5.12), "P moved 200 W, same pocket O1 899", size=5.4)
    A.txt(V, 1.34, -6.55, "50", size=5.6)
    A.txt(V, -1.25, -7.98, "axis −1250: 210 W of beams / fan (dashed)", size=5.0, color="#444", bg=True)


# ------------------------------------------------------------------ paper furniture
def vtitle(S, x, y, tag, title, sub):
    P = S.P
    P.add_patch(Circle((x + 3.2, y), 3.2, fc="white", ec=K, lw=0.7, zorder=15))
    P.text(x + 3.2, y, tag, fontsize=5.8, fontweight="bold", ha="center", va="center", zorder=16)
    P.text(x + 8, y + 0.8, title, fontsize=7.4, fontweight="bold", va="bottom", zorder=16)
    P.text(x + 8, y - 0.6, sub, fontsize=5.8, va="top", color="#333", zorder=16)


def title_block(S):
    P = S.P
    x0, y0, w, h = 262, 10, 148, 46
    P.add_patch(Rectangle((x0, y0), w, h, fc="white", lw=1.0, ec=K, zorder=20))
    for yy in (32, 20, 9):
        P.plot([x0, x0 + w], [y0 + yy, y0 + yy], color=K, lw=0.5, zorder=21)
    for xx in (37, 74, 111):
        P.plot([x0 + xx, x0 + xx], [y0 + 9, y0 + 20], color=K, lw=0.5, zorder=21)
    P.text(x0 + 2.5, y0 + 40.5, "Apartment 13C — Master suite: A2b rev 3 vs option A3", fontsize=7.6, fontweight="bold", va="center", zorder=22)
    P.text(x0 + 2.5, y0 + 35.3, "Rustic modern Indian · teak, antique brass #c0a066, 2700 K · from FEASIBILITY_A2B / DESIGN_A3 / FEASIBILITY_A3",
           fontsize=4.9, va="center", color="#333", zorder=22)
    P.text(x0 + 2.5, y0 + 26, "CMP-01  Comparison: key plans + table", fontsize=8.4, fontweight="bold", va="center", zorder=22)
    for i, (k, v) in enumerate((("SCALE", "1:50 @ A3"), ("DATE", DATE), ("SHEET", "CMP-01 of 01"), ("REVISION", "C1"))):
        P.text(x0 + 2 + 37 * i, y0 + 17.6, k, fontsize=5.0, color="#444", va="center", zorder=22)
        P.text(x0 + 2 + 37 * i, y0 + 12.6, v, fontsize=7.2, fontweight="bold", va="center", zorder=22)
    P.add_patch(Rectangle((x0, y0), w, 9, fc="#f2e3c9", lw=0.5, ec=K, zorder=21))
    P.text(x0 + w / 2, y0 + 4.5, "Not for construction until site checks (both feasibility studies §9). mm, finished faces.",
           fontsize=5.4, fontweight="bold", va="center", ha="center", zorder=22)


def wrap(s, width_mm, size):
    n = max(8, int(width_mm / (size * 0.56 * PT * 1.0)) - 1)
    return "\n".join(textwrap.fill(p, n) for p in s.split("\n"))


def table(S, x, y, cols, rows, widths, size=5.5, rowh=3.3, lh=2.25, colors=None):
    P = S.P
    allrows = [cols] + rows
    yy = y
    for ri, row in enumerate(allrows):
        cells = [wrap(str(c), widths[ci] - 1.6, size) for ci, c in enumerate(row)]
        nl = max(c.count("\n") + 1 for c in cells)
        rh = rowh + (nl - 1) * lh
        P.add_patch(Rectangle((x, yy - rh), sum(widths), rh, fc="#e6e6e6" if ri == 0 else ("#f7f3ec" if ri % 2 == 0 else "white"),
                              ec=K, lw=0.35))
        xx = x
        for ci, c in enumerate(cells):
            col = K
            if colors and ri > 0 and (ri - 1, ci) in colors:
                col = colors[(ri - 1, ci)]
            P.text(xx + 0.8, yy - 0.75, c, fontsize=size, va="top", color=col,
                   fontweight="bold" if (ri == 0 or ci == 0) else "normal", linespacing=1.12)
            xx += widths[ci]
        yy -= rh
    xx = x
    for wdt in widths[:-1]:
        xx += wdt
        P.plot([xx, xx], [y, yy], color=K, lw=0.35)
    return yy


def notes(S, x, y, title, lines, size=5.6, lh=2.6, color=K):
    P = S.P
    P.text(x, y, title, fontsize=6.8, fontweight="bold", va="top", color=color)
    y -= 4.2
    for s in lines:
        P.text(x, y, s, fontsize=size, va="top", linespacing=1.12)
        y -= lh * (s.count("\n") + 1) + 0.4
    return y


# ------------------------------------------------------------------ content (numbers from the two sets' docs)
ROWS = [
    ["Bedroom clear width × depth, area", "3800 × 3650 = 13.87 m² (P bedroom face x −2769 → E wall)",
     "4000 × 3650 = 14.60 m² (P bedroom face x −2969)", "+200 mm, +0.73 m² (+5 %)"],
    ["Walk-in passage (carcass fronts)", "950: comfortable (rule ≥ 750 min, 900 comf.); 600 beside an open EA drawer",
     "750: at the minimum, one person at a time; 400 beside an open drawer", "−200; two people can no longer pass"],
    ["Walk-in floor; landing (D1 / O1)", "6.83 m² (1950 × 3500); landing 893 / 925 deep × 1950",
     "6.35 m²; landing 893 / 925 deep × 1850", "† west face differs: A2b −4819, A3 −4919 N of y −7813. Δ −0.70 m² / −200 on either basis"],
    ["Hanging rail / long hang", "2.63 m total: WA 0.77 long (drop 1858) + WB 1.54 double + 0.33 end-on",
     "4.49 m total: WA 0.83 long (drop 1880) + WB/WC 3.33 double + 0.33 end-on", "+1.86 m (+71 %); long hang +0.06"],
    ["Drawers; drawer-front run", "4 full (EA, 736 bay) + 2 apron trays in the table; ≈ 2.94 m (derived 4 × 0.736)",
     "6 in the walk-in (4 EA + 2 EC, 821 bays) + 2 in the table; ≈ 4.93 m (derived 6 × 0.821)", "+2 drawers, ≈ +2.0 m (derived)"],
    ["Shelving; shoes; top band", "≈ 5.3 m open shelf; 18–23 pairs (EB 10–15 + mojari row ≈ 8); band 1.42 m³",
     "≈ 9.9 m open shelf; 12–18 pairs (+ ≈ 3 on optional W2 bench); band 1.41 m³",
     "shelf +85 %; shoes ≈ equal or fewer † (A3 docs' +20 % omits A2b's mojari row)"],
    ["Dressing arrangement", "In the walk-in alcove at W2: 950 teak table on the window, stool, swing mirror, face spots S7/S8; daylit; covers ≈ 32 % of W2 †",
     "In the bedroom at FD1's fixed half: 800 × 400 table, sitter faces the glass, swing mirror tilts away from bed, DL1/DL2 + nib socket; W2 0 % covered",
     "A3: walk-in wardrobe only, as the client asked"],
    ["Seated user", "thigh 173 at 467 seat (tight) → 190 / 202 at 450; passage open behind",
     "thigh 190 at 450; table front → bed rails 750; seated, stool back → rails 300 (< 600)", "A3: E bedside route blocked while table in use"],
    ["Bed axis", "−1040: centred on headboard wall and on the ceiling beams / fan",
     "−1250: 85 W of headboard-wall centre, 210 W of the unchanged beams / fan", "A3: visual / vastu sign-off"],
    ["Bed clearances W / E", "W 639 posts / 685 frame; E posts → MZ-12 937 (987 to E wall) / frame 1026",
     "W 632 posts / 678 rails; E posts → MZ-12 1144 / rails → E wall 1240", "W both ≥ 600 but < 700 comf.; A3 E side wider"],
    ["Bed foot post → column mirror (12°)", "798: FAILS ≥ 800 by 2 → turn 10° (814) or hang flat (901)",
     "1013: passes", "† A3 docs still quote A2b as 801 (superseded)"],
    ["Route bedroom → walk-in → ensuite", "kept: O1 899 pocket, landing, D1 opens out; D1 arc → W run 124",
     "kept: same O1 / D1; D1 arc → W run 104 (geometric)", "† 104 vs 124: different D1 hinge / radius assumptions, W run does not move"],
    ["Works needed", "New P + steel pocket at x −2869, notch fill, D1 rehang, 2 teak runs + alcove table, 8 walk-in spots, bands to ceiling",
     "As A2b but P 200 W, 400 notch fill, 3 + 3 bays, table in bedroom, 6 spots + DL1/DL2, surface socket trunking, bedside points 210 W; floor patch if A2b P built",
     "Neither: structure, plumbing or new recesses"],
    ["Relative cost; programme", "Medium-high (≈ ⅔ teak joinery + brass lighting); 10–12 weeks",
     "Medium, \"about A2b, possibly slightly more\" (extra joinery); 7–9 weeks",
     "† band labels and lead times disagree for the same kit: treat cost and time as similar, A3 ≥ A2b"],
    ["Pros", "950 passage; daylit dressing alcove; bed centred on wall, beams and fan; route and storage proven in the 3-D model",
     "Bedroom +200 / +0.73 m²; rail +71 %, shelf +85 %, +2 drawers; W2 fully clear; dressing by daylight at FD1; mirror pinch solved",
     ""],
    ["Cons", "Bedroom 3.80; mirror pinch fails until re-set; dressing table covers ≈ 32 % of W2; tight 173 thigh room at 467 seat",
     "750 passage (one person); E bedside blocked while seated; bed off beams/fan by 210; swing mirror vastu; W2 must not open inward; not yet in the 3-D model",
     ""],
]
# rows / cells to show in red (fails, blocked, flags)
RED = {(10, 1), (7, 2)}

FLAGS = [
    "† Mismatches between the two sets (not resolved here; see COMPARISON.md):",
    "1 Walk-in area / landing width: A2b uses bath-wall face −4819 (scene, 200 wall), A3 uses −4919 N of y −7813",
    "   (WD-04, 100 wall). A3 docs therefore quote A2b as 7.05 m² / 2050; A2b docs say 6.83 / 1950. Site check 1.",
    "2 Bed foot → mirror: A2b study 798 (12°, perpendicular); A3 docs quote A2b 801 (old diagonal).",
    "3 W2 covered in A2b: 32 % as drawn (A2b study); A3 docs quote 17–22 % (doc / model figures).",
    "4 Shoes: A3 claims ≈ +20 % against A2b 10–15; A2b study counts 18–23 incl. the mojari row.",
    "5 D1 arc: 124 (A2b, pivot −4804, r 751) vs 104 (A3, hinge −4904, r 800). The west run is the same in both.",
    "6 Bed frame: A2b 2089, A3 2082 (rails); A3 frame clearances may read ≈ 3–4 mm generous.",
    "7 Cost band: A2b 'medium-high', A3 'medium, about A2b'. Programme: 10–12 vs 7–9 wk for the same kit.",
    "8 Nightstands: A2b drawn teak (rev 3), A3 drawn cane (client allows cane on master nightstands).",
]


def sheet(pdf_path, png_path):
    S = A.Sheet()
    w = (VIEW[1] - VIEW[0]) * 1000 / SC
    V1 = S.view(VIEW, SC, (14, 178))
    V2 = S.view(VIEW, SC, (14 + w + 8, 178))
    plan_a2b(V1); plan_a3(V2)
    vtitle(S, 14, 174.5, "1", "A2b rev 3 (current, built design): key plan", "1:50 · dressing alcove in the walk-in · passage 950")
    vtitle(S, 14 + w + 8, 174.5, "2", "A3 option: wardrobe-only walk-in, dressing table in bedroom", "1:50 · passage 750 · P moved 200 W")
    xr = 14 + 2 * w + 8 + 6
    A.north_arrow(S, 401, 274, r=5)
    A.scale_bar(S, xr, 276, SC, 2, 0.5)
    yy = A.legend(S, xr, 268, [("rcc", "RCC"), ("mas", "Existing masonry (cut)"), ("new", "New partition P / notch"),
                                ("join", "Built-in joinery"), ("furn", "Loose furniture"), ("duvet", "Duvet / posts; beams (A3)"),
                                ("door", "Door + swing"), ("route", "Route bedroom → walk-in → ensuite"),
                                ("clear", "A3 dressing use zone 750")], title="LEGEND", rowh=3.9)
    notes(S, xr, yy - 1.0, "SOURCES", ["a2b/FEASIBILITY_A2B.md (rev 3, P1)", "a3/DESIGN_A3.md, a3/FEASIBILITY_A3.md (A3-1)",
                                       "Plans drawn from draw_a2b.py / draw_a3.py", "geometry; same window, same 1:50."], size=5.2, lh=2.4)
    # table
    S.P.text(14, 168.5, "COMPARISON (mm, finished faces; figures as stated in each set's own docs; 'derived' = simple arithmetic on stated figures)",
             fontsize=6.8, fontweight="bold", va="top")
    widths = [44, 128, 128, 94]
    colors = {k: FLAG for k in RED}
    for i, r in enumerate(ROWS):
        if "†" in r[3]:
            colors[(i, 3)] = FLAG
    end = table(S, 14, 164.5, ["Item", "A2b rev 3", "A3", "Difference / note"], ROWS, widths, size=5.5, colors=colors)
    # verdict (bottom left) + flags
    notes(S, 14, end - 2.0, "VERDICT / RECOMMENDATION", [
        "Both options are feasible: one non-structural partition, no demolition, no plumbing change, no new recesses; route bedroom → walk-in → ensuite kept.",
        "A3 delivers what the client asked for (bigger bedroom, wardrobe-only walk-in, more storage) and also clears the A2b mirror pinch and the W2 window.",
        "Recommend A3, on two conditions: the client accepts the 750 passage AND the dressing-corner trade-off (E bedside blocked while seated) in full-size floor",
        "mock-ups (A3 site checks 5 / 5a), and signs off the bed 210 W of the beams / fan. If either mock-up is rejected, keep A2b, with the mirror at 10° or flat.",
    ], size=5.5, lh=2.45)
    y = end - 2.0 - 4.6 * 2.45 - 8.0
    S.P.text(14, y, FLAGS[0], fontsize=6.4, fontweight="bold", va="top", color=FLAG)
    y -= 3.8
    for f in FLAGS[1:]:
        S.P.text(14, y, f, fontsize=5.4, va="top")
        y -= 2.75
    title_block(S)
    S.fig.savefig(png_path, dpi=150)
    with PdfPages(pdf_path) as pdf:
        pdf.savefig(S.fig)
    plt.close(S.fig)


if __name__ == "__main__":
    sheet(os.path.join(HERE, "compare_A2b_vs_A3.pdf"), os.path.join(HERE, "compare_A2b_vs_A3.png"))
    print("ok")
