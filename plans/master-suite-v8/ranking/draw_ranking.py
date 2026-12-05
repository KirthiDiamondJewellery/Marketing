#!/usr/bin/env python3
"""Apartment 13C - master suite: ranking of every walk-in wardrobe option (v5 ... A2d), one A3 landscape sheet.

Four ranked lists (storage, convenience, least disruptive, bedroom space), the combined judge-score table
(weights: bedroom 35 %, convenience 25 %, storage 25 %, least disruptive 15 %) and the recommendation box.
Sheet, title block and table helpers are reused from ../draw_compare.py (and through it a2b/draw_a2b.py).
Numbers are the normalised option facts and the three judges' scores (daily-use designer, site architect,
client advocate); see RANKING.md in this folder.

Run:  python3 draw_ranking.py   -> ranking_sheet.pdf + ranking_sheet.png (150 dpi)
"""
import importlib.util, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.backends.backend_pdf import PdfPages

HERE = os.path.dirname(os.path.abspath(__file__))
V8 = os.path.dirname(HERE)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


C = load("draw_compare", os.path.join(V8, "draw_compare.py"))   # title-block / table helpers
A = C.A                                                         # a2b/draw_a2b.py (Sheet)
K = "black"; FLAG = C.FLAG; GOOD = "#2f6b2a"; DATE = "2026-12-05"

# ------------------------------------------------------------------ judge scores (storage, convenience, least disruptive, bedroom)
JUDGES = {   # designer, architect, client advocate
    "v5":      [(3, 2, 7, 8), (2, 2, 8, 9), (3, 2, 8, 9)],   # R2: disrupt re-based (v5 walls exist only in the 3-D scene; they still have to be built)
    "A":       [(4, 3, 7, 8), (4, 3, 7, 9), (5, 4, 8, 9)],   # R2: bedroom re-based (sheet 2: 4081 wide, ≈ 15.4 m², not ≈ 14.2)
    "B":       [(6, 6, 2, 9), (6.5, 7, 2, 9.5), (6, 7, 2, 9)],
    "C":       [(7, 4, 7, 3), (8.5, 5, 7, 5), (8, 6, 7, 3)],
    "D":       [(8, 7, 7, 3), (9, 7, 7, 5), (8, 7, 7, 3)],
    "A2":      [(5, 7, 7, 8), (5, 7.5, 8, 9), (5, 6, 7, 9)],
    "A2b":     [(7, 6, 8, 4), (7, 7, 9, 6), (7, 6, 7, 4)],
    "A3":      [(9, 4, 6, 6), (9, 5, 6, 8), (9, 4, 6, 6)],
    "A2c":     [(8, 7, 6, 6), (8, 7, 7, 8), (8, 7, 6, 7)],
    "A2c-max": [(8, 6, 6, 7), (8, 6, 7, 8.5), (7, 6, 6, 8)],
    "A2c-S":   [(6, 7, 6, 6), (6, 7, 7, 8), (6, 7, 6, 7)],
    "A2d":     [(8, 7, 6, 7), (8.5, 7, 7, 8.5), (8, 7, 6, 8)],
}
W = {"storage": 0.25, "convenience": 0.25, "disrupt": 0.15, "bedroom": 0.35}

# options that break a standing client decision (struck through on the sheet) and why
BREAKS = {
    "v5": "bed head on N wall (+ bed side 581 < 600 rule)",
    "A": "bed head on N wall; band not to ceiling (+ aisle 669 < 750)",
    "B": "bed head on N wall; band not to ceiling (+ wet-area rebuild)",
    "C": "bed turned to face E (rejected); bay window void",
}
NOTE = {"A2": "cane door panel must become teak", "A2d": "niche = client's granted recess exception"}


def averages():
    out = {}
    for k, js in JUDGES.items():
        a = [sum(j[i] for j in js) / 3 for i in range(4)]
        w = W["storage"] * a[0] + W["convenience"] * a[1] + W["disrupt"] * a[2] + W["bedroom"] * a[3]
        out[k] = (a, w)
    return out


# ------------------------------------------------------------------ the four ranked lists (best -> worst)
STORAGE = [
    ("A3", "rail 4.49 m, long hang 0.83, shelf ≈ 9.9 m, 6 drawers, band 1.41 m³; shoes only 12–18"),
    ("A2d", "rail 3.54, long hang 1.73, shelf ≈ 7.9, 7 drawers, shoes 26–28, band 1.30 m³ both sides"),
    ("D", "rail 4.15, long hang 1.05, one 2.60 m drawer/shelf run (6 drawers), band to ceiling"),
    ("C", "rail 4.74, long hang 1.0, 2.60 m shelf run, band to ceiling"),
    ("A2c", "rail 3.51, long hang 1.73, shelf 6.24, 4 drawers (300 deep), shoes 28–33, band 1.23"),
    ("A2c-max", "as A2c (presumed, not stated separately)"),
    ("B", "rail 3.54, long hang 0.9, 1.40 m drawers + 0.63 shelf, band partial"),
    ("A2b", "rail 2.63, long hang 0.77, shelf ≈ 5.3, 4 drawers, shoes 18–23, band 1.42 (largest)"),
    ("A2c-S", "rail ≈ 2.55 (derived), long hang 0.77; other figures not stated"),
    ("A", "rail 3.07, long hang 0.6, 10 drawers but west side 320 deep, band partial"),
    ("A2", "rail 2.50, long hang 0.9, 6 drawers, ≈ 20 shoes, band 0.87 m³ west only"),
    ("v5", "not documented"),
]
CONVENIENCE = [
    ("A2", "passage 1000, bed sides 1029 / 1031, window seat; but no dressing table"),
    ("A2c-S", "passage 910, bed W side 749, 510–560 squeeze past a seated user"),
    ("A2c", "passage 910 (comfortable), bed W 749; 310 behind seated user (dead-end bay)"),
    ("A2d", "passage 800 (one at a time), bed W 869, niche 0 floor; W nightstand blocked if seated"),
    ("D", "aisle 989, bed 780 / 911; D1 swings into bath and clashes with shower"),
    ("A2b", "passage 950; bed W 639 (snug); mirror pinch 798 < 800; steam onto clothes"),
    ("A2c-max", "passage 860, table clear 760 (10 tolerance), 260 behind seated, bed W 799"),
    ("B", "aisle 1000, 550-deep drawers; galley has no window"),
    ("A3", "passage 750 (minimum); 300 when seated: E bedside route blocked"),
    ("C", "aisle 950, but ensuite route runs through the clothes"),
    ("A", "aisle 779, only 669 at the saree tower; route through the clothes"),
    ("v5", "bed side 581 (< 600); D1 leaf lands in the shower"),
]
DISRUPT = [
    ("A2b", "current documented design: no redesign; one 100 partition; 10–12 wk"),
    ("v5", "no redesign, but its walls exist only in the 3-D model and must be built; does not work"),
    ("A", "build the v5 walls with the arch wall 150 E, rehang D1, bed 170 E; no plumbing"),
    ("A2", "one partition + D1 rehang, no plumbing; superseded, needs re-documenting"),
    ("D", "one partition with arch; no D1 rehang"),
    ("C", "one partition + D1 rehang"),
    ("A2d", "P set 230 W + niche framing, joinery rebuilt; bed set unmoved; ≈ A2b + 5 %"),
    ("A2c", "P set 170 W, joinery rebuilt, bed set 60 W; A2b + 5–10 %"),
    ("A2c-S", "as A2c; not drawn"),
    ("A2c-max", "as A2c, P 220 W; not drawn; ±10 site tolerance"),
    ("A3", "P 200 W, bed axis 210 W off beams / fan, bedside electrics moved"),
    ("B", "wet-area rebuild: shower + WC moved, waterproofing, beam check; bath 6.7 → 5.4 m²"),
]
BEDROOM = [
    ("B", "≈ 15.9 m² (derived: 4261 x 3650 + 0.35 S strip); taken from the master bath"),
    ("v5", "≈ 15.6 m² (derived: 4081 x 3650 + 0.69 S strip); bed in the wrong place"),
    ("A", "≈ 15.4 m² (derived: 4081 x 3650 + 0.51 S strip; sheet 2)"),
    ("A2", "14.97 m², 4100 wide"),
    ("A2d", "14.71 m², 4030 wide"),
    ("A2c-max", "14.67 m², 4020 wide"),
    ("A3", "14.60 m², 4000 wide"),
    ("A2c", "14.49 m², 3970 wide"),
    ("A2c-S", "14.49 m², 3970 wide"),
    ("A2b", "13.87 m², 3800 wide (current design)"),
    ("C", "13.7 m², 3750 wide (sheet 4)"),
    ("D", "13.6 m², 3731 wide"),
]


# ------------------------------------------------------------------ drawing helpers
def strike(S, t, color=FLAG):
    """Draw a line through a text artist (matplotlib has no strike-through)."""
    r = S.fig.canvas.get_renderer()
    bb = t.get_window_extent(renderer=r).transformed(S.P.transData.inverted())
    ym = (bb.y0 + bb.y1) / 2
    S.P.plot([bb.x0 - 0.3, bb.x1 + 0.3], [ym, ym], color=color, lw=0.9, zorder=12)


def ranked_column(S, x, y, w, title, sub, items):
    P = S.P
    P.add_patch(Rectangle((x, y - 7.6), w, 7.6, fc="#2b2b2b", ec=K, lw=0.5))
    P.text(x + 1.5, y - 2.2, title, fontsize=7.4, fontweight="bold", color="white", va="center")
    P.text(x + 1.5, y - 5.6, sub, fontsize=4.9, color="#e8e0d0", va="center")
    yy = y - 7.6
    rh = 7.9
    for i, (oid, txt) in enumerate(items):
        bad = oid in BREAKS
        fc = "#fbecea" if bad else ("#eef5ea" if oid == "A2d" else ("white" if i % 2 else "#f7f3ec"))
        P.add_patch(Rectangle((x, yy - rh), w, rh, fc=fc, ec=K, lw=0.35))
        P.text(x + 1.4, yy - 2.6, f"{i + 1}", fontsize=7.0, fontweight="bold", va="center", color="#666")
        t = P.text(x + 6.5, yy - 2.6, oid, fontsize=7.0, fontweight="bold", va="center",
                   color=FLAG if bad else (GOOD if oid == "A2d" else K))
        if bad:
            strike(S, t)
            P.text(x + w - 1.0, yy - 2.6, "✗ " + BREAKS[oid], fontsize=4.6, va="center", ha="right", color=FLAG,
                   style="italic")
        elif oid in NOTE:
            P.text(x + w - 1.0, yy - 2.6, NOTE[oid], fontsize=4.6, va="center", ha="right", color="#7a5a00",
                   style="italic")
        P.text(x + 6.5, yy - 4.4, C.wrap(txt, w - 8, 5.0), fontsize=5.0, va="top", linespacing=1.08, color="#222")
        yy -= rh
    return yy


def title_block(S):
    P = S.P
    x0, y0, w, h = 262, 10, 148, 46
    P.add_patch(Rectangle((x0, y0), w, h, fc="white", lw=1.0, ec=K, zorder=20))
    for yy in (32, 20, 9):
        P.plot([x0, x0 + w], [y0 + yy, y0 + yy], color=K, lw=0.5, zorder=21)
    for xx in (37, 74, 111):
        P.plot([x0 + xx, x0 + xx], [y0 + 9, y0 + 20], color=K, lw=0.5, zorder=21)
    P.text(x0 + 2.5, y0 + 40.5, "Apartment 13C — Master suite: walk-in wardrobe options ranked", fontsize=7.6,
           fontweight="bold", va="center", zorder=22)
    P.text(x0 + 2.5, y0 + 35.3, "Rustic modern Indian · teak, antique brass, 2700 K · v5, A–D, A2, A2b, A3, A2c (+max, S), A2d",
           fontsize=4.9, va="center", color="#333", zorder=22)
    P.text(x0 + 2.5, y0 + 26, "RNK-01  Ranking + recommendation", fontsize=8.4, fontweight="bold", va="center", zorder=22)
    for i, (k, v) in enumerate((("SCALE", "n.t.s."), ("DATE", DATE), ("SHEET", "RNK-01 of 01"), ("REVISION", "R2"))):
        P.text(x0 + 2 + 37 * i, y0 + 17.6, k, fontsize=5.0, color="#444", va="center", zorder=22)
        P.text(x0 + 2 + 37 * i, y0 + 12.6, v, fontsize=7.2, fontweight="bold", va="center", zorder=22)
    P.add_patch(Rectangle((x0, y0), w, 9, fc="#f2e3c9", lw=0.5, ec=K, zorder=21))
    P.text(x0 + w / 2, y0 + 4.5, "Decision aid only. A2d still needs site checks + 3-D model. mm, m².",
           fontsize=5.4, fontweight="bold", va="center", ha="center", zorder=22)


REC = [
    ("RECOMMENDED: A2d", 8.4, "bold", GOOD),
    ("Unanimous pick of all three judges; top weighted score 7.48.", 5.6, "normal", K),
    ("WHY", 6.2, "bold", K),
    ("• Bedroom 14.71 m² (4030 wide): +0.84 m² on the current A2b; the largest option that keeps a full "
     "wardrobe AND a dressing table and breaks no client decision.", 5.4, "normal", K),
    ("• Walk-in side of the bed 639 → 869; bed foot to mirror 901; bed, beams and fan not moved.", 5.4, "normal", K),
    ("• Storage up on A2b: rail 3.54 m (2.63), long hang 1.73 (0.77), 7 drawers, 26–28 shoes; band to the "
     "ceiling both sides; W2 0 % blocked; dressing niche takes no floor.", 5.4, "normal", K),
    ("WHAT THE CLIENT GIVES UP", 6.2, "bold", FLAG),
    ("• Passage 950 → 800: one person at a time.  • No daylight on the face at the mirror.  • Top band ≈ 8 % "
     "smaller than A2b.  • W nightstand out of reach while someone sits at the niche.  • Niche mirror faces the "
     "bed (S1 teak shutters).  • ≈ A2b + 5 % cost, 10–12 weeks, redesign of the current set.", 5.4, "normal", K),
    ("CONFIRM BEFORE SIGN-OFF", 6.2, "bold", K),
    ("1 Site-measure bath-wall face; set P at face + 1720.  2 Scan new P line + niche header for beams, "
     "downstands, services.  3 Floor tape mock-up: 800 passage and a seated user at the niche.  4 S1 shutters / "
     "vastu sign-off.  5 Hangers + lehenga covers ≤ 500, largest shoe ≤ 330.  6 Build A2d in the 3-D model to "
     "check hand-calculated clearances.", 5.4, "normal", K),
    ("FALLBACK: A2c — 910 passage (comfortable), 14.49 m², same 1.73 long hang, 28–33 shoes; if the 800 "
     "mock-up feels too tight.", 5.6, "bold", "#7a5a00"),
]


def rec_box(S, x, y, w, h):
    P = S.P
    P.add_patch(Rectangle((x, y - h), w, h, fc="#f4f8f1", ec=GOOD, lw=1.2))
    yy = y - 2.0
    for s, size, wt, col in REC:
        size = size * 1.38
        t = C.wrap(s, w - (16 if wt == "bold" else 9), size)
        P.text(x + 2, yy, t, fontsize=size, fontweight=wt, va="top", color=col, linespacing=1.12)
        yy -= (t.count("\n") + 1) * size * C.PT * 1.32 + (1.6 if wt == "bold" else 1.0)
    return yy


def sheet(pdf_path, png_path):
    S = A.Sheet()
    P = S.P
    P.text(14, 283.5, "WALK-IN WARDROBE OPTIONS — RANKED BEST → WORST ON EACH CRITERION", fontsize=9.6,
           fontweight="bold", va="top")
    P.text(14, 278.6, "Struck through in red = breaks a standing client decision (bed head on S wall facing door D, "
           "storage to ceiling, no new recesses, no cane near the walk-in, route bedroom → walk-in → ensuite, teak + brass 2700 K). "
           "Green = recommended. Ranks use the measured figures shown.", fontsize=5.6, va="top", color="#333")
    cw, gap, x0, ytop = 96.5, 1.8, 14, 274.5
    cols = [("1  MOST SHELF / STORAGE SPACE", "hanging rail, long hang, shelf, drawers, shoes, top band", STORAGE),
            ("2  MOST CONVENIENT", "passage, bed clearances, seated / route conflicts", CONVENIENCE),
            ("3  LEAST DISRUPTIVE", "scope of works, trades, redesign, cost", DISRUPT),
            ("4  MOST BEDROOM SPACE", "measured bedroom m² and clear width (x 3650 deep)", BEDROOM)]
    ybot = ytop
    for i, (t, s, items) in enumerate(cols):
        ybot = min(ybot, ranked_column(S, x0 + i * (cw + gap), ytop, cw, t, s, items))

    # combined score table
    av = averages()
    order = sorted(av, key=lambda k: -av[k][1])
    y = ybot - 4.0
    P.text(14, y, "COMBINED SCORE — average of 3 judges (daily-use designer, site architect, client advocate), 0–10",
           fontsize=6.8, fontweight="bold", va="top")
    P.text(14, y - 3.4, f"Weighted = bedroom {W['bedroom']:.0%} + convenience {W['convenience']:.0%} + storage "
           f"{W['storage']:.0%} + least disruptive {W['disrupt']:.0%}  (bedroom weighted highest: 5 Dec instruction "
           "'increase the space in the actual bedroom as much as possible')", fontsize=5.3, va="top", color="#333")
    rows, colors = [], {}
    for r, k in enumerate(order):
        a, w = av[k]
        rows.append([f"{r + 1}", k, f"{a[0]:.1f}", f"{a[1]:.1f}", f"{a[2]:.1f}", f"{a[3]:.1f}", f"{w:.2f}",
                     ("BREAKS: " + BREAKS[k]) if k in BREAKS else ("OK — " + NOTE[k] if k in NOTE else "OK")])
        if k in BREAKS:
            for c in (1, 7):
                colors[(r, c)] = FLAG
        if k == "A2d":
            for c in range(7):
                colors[(r, c)] = GOOD
    widths = [9, 19, 19, 23, 21, 19, 20, 114]
    head = ["#", "Option", "Storage 25%", "Convenience 25%", "Least disr. 15%", "Bedroom 35%", "WEIGHTED",
            "Client decisions"]
    end = C.table(S, 14, y - 7.2, head, rows, widths, size=6.0, rowh=3.7, lh=2.5, colors=colors)

    # judges' disagreements (bottom left)
    yy = end - 2.6
    P.text(14, yy, "WHERE THE JUDGES DISAGREED", fontsize=7.0, fontweight="bold", va="top")
    for s in [
        "• Overall pick: all three chose A2d. Fallback: designer and client advocate named A2c; the architect named "
        "A2d-900 or A2c.",
        "• A2 (14.97 m², largest compliant bedroom): client advocate marked it down for having no dressing table (convenience 6 vs 7–7.5).",
        "• A2c-max vs A2c: architect ranked A2c-max 2nd (bedroom); designer + advocate preferred A2c's 910 passage over "
        "860 and a 10 mm table tolerance.",
        "• Scores ignore rule breaks: B (5th) and v5 score well on bedroom m² but break hard decisions, so they "
        "are excluded from the recommendation.",
        "• R2 re-based two scores after a source check: A bedroom (5/7/6 → 8/9/9: it is 4081 wide, ≈ 15.4 m², not ≈ 14.2); "
        "v5 least-disruptive (9 → 8 for architect + advocate: its walls exist only in the 3-D scene).",
    ]:
        t = C.wrap(s, 244, 6.0)
        P.text(14, yy - 4.2, t, fontsize=6.0, va="top", linespacing=1.1)
        yy -= 2.7 * (t.count("\n") + 1) + 0.4

    rec_box(S, 262, ybot - 4.0, 148, ybot - 4.0 - 59.0)
    title_block(S)
    S.fig.savefig(png_path, dpi=150)
    with PdfPages(pdf_path) as pdf:
        pdf.savefig(S.fig)
    plt.close(S.fig)
    return av, order


if __name__ == "__main__":
    av, order = sheet(os.path.join(HERE, "ranking_sheet.pdf"), os.path.join(HERE, "ranking_sheet.png"))
    for k in order:
        print(f"{k:8s}", " ".join(f"{v:4.1f}" for v in av[k][0]), f"{av[k][1]:.2f}")
