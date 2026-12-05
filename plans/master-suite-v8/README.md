# plans/master-suite-v8: master bedroom + walk-in, feasibility drawing sets (2026-12-05)

All sheets are A3 landscape at true scale, with a PNG preview of each sheet at 150 dpi. **Not for construction until the site checks are done.**

## Top level

| File | What it is |
|---|---|
| `README.md` | This file list |
| `COMPARISON.md` | A2b rev 3 vs A3: the comparison table, pros and cons, the mismatches between the two sets, and the verdict |
| `compare_A2b_vs_A3.pdf` | Sheet CMP-01: both 1:50 key plans side by side, with the comparison table, verdict and flags |
| `compare_A2b_vs_A3.png` | 150 dpi preview of CMP-01 |
| `draw_compare.py` | Generator for CMP-01. It imports geometry from `a2b/draw_a2b.py` and `a3/draw_a3.py`. Run with `python3 draw_compare.py` |

## `a2b/`: A2b rev 3 (current, built design: dressing alcove in the walk-in, passage 950)

| File | What it is |
|---|---|
| `FEASIBILITY_A2B.md` | Feasibility study (issue P1): structural, services, ergonomics, storage, daylight, buildability, risks, cost, verdict |
| `master_suite_A2b.pdf` | Six sheets, A2b-01 … A2b-06 |
| `a2b_sheet1_keyplan.png` | A2b-01 Key plan, 1:50 |
| `a2b_sheet2_walkin_plan.png` | A2b-02 Walk-in enlarged plan, 1:25 |
| `a2b_sheet3_walkin_elevations.png` | A2b-03 Walk-in elevations A / B / C, 1:25 |
| `a2b_sheet4_bedroom_elevations.png` | A2b-04 Bedroom elevations E1 / E2 / E3, 1:25 |
| `a2b_sheet5_rcp_electrical.png` | A2b-05 Reflected ceiling plan + lighting / electrical, 1:25 |
| `a2b_sheet6_sections_details.png` | A2b-06 Section A–A + pocket details, 1:25 / 1:5 |
| `draw_a2b.py` | Generator for the A2b set |

## `a3/`: option A3 (walk-in is wardrobe only, dressing table in the bedroom, passage 750, P moved 200 W)

| File | What it is |
|---|---|
| `DESIGN_A3.md` | Design description (rev A3-1): the variants tested, bed axis, runs, dressing positions A / B / C, lighting, clearances, storage |
| `FEASIBILITY_A3.md` | Feasibility study: structural, services, ergonomics, storage, daylight, buildability, cost, risks, verdict |
| `master_suite_A3.pdf` | Six sheets, A3-1 … A3-6 |
| `A3-1_key_plan.png` | A3-1 Key plan + variants table, 1:50 |
| `A3-2_walkin_plan.png` | A3-2 Walk-in enlarged plan, 1:25 |
| `A3-3_walkin_elevations.png` | A3-3 Walk-in elevations, 1:25 |
| `A3-4_bedroom_elevations.png` | A3-4 Bedroom elevations (dressing table), 1:25 |
| `A3-5_rcp_lighting.png` | A3-5 Reflected ceiling plan + lighting, 1:25 |
| `A3-6_sections_details.png` | A3-6 Sections + details, 1:25 / 1:5 |
| `draw_a3.py` | Generator for the A3 set. It also writes `variants.json` |
| `variants.json` | Raw output of the variant study and the clearance checks |

## `a2c/`: option A2c (in progress, separate workflow)

| File | What it is |
|---|---|
| `DESIGN_A2C.md` | Geometry spec for option A2c: the dressing table faces P and the west run is full length. Its drawings are not produced yet, and it is not part of CMP-01 |

## Not in this folder

- Source design: `docs/DESIGN_A2B.md` (rev 3). It still quotes 801 for the mirror pinch and 17 % for the W2 coverage. See COMPARISON §3.
- The earlier study, options A / B / C: `plans/master-walkin-wardrobe/`.
