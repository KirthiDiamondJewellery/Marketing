# Apartment 13C: master walk-in, Option A2c ("dressing table facing the new wall, window on the right, wardrobe opposite runs all the way; bedroom as big as possible")

Date: 2026-12-05. Author: project architect. Status: **geometry spec for drawing** (draw_a2c.py to follow), derived from DESIGN_A2B rev 3 and FEASIBILITY_A2B P1. Not built in the 3-D model yet. Not for construction until the site checks in §12 are done. Sibling options: A2b (`../a2b/`, current) and A3 (`../a3/`, dressing table in the bedroom). Neither is changed by this document.

**Client requests**
- (4/5 Dec) "Another option to explore for the walk in wardrobe is the dressing table is facing the newly build wall with the window on the right side and the wardrobe on the other side extends all the way."
- (5 Dec, governs where it conflicts) "Increase the space in the actual bedroom as much as possible."

Coordinates are scene metres (x east, y north, z up), exactly as DESIGN_A2B. Dimensions in mm to finished faces. "A2b" = DESIGN_A2B rev 3 with the FEASIBILITY_A2B corrections (mirror flat / 10°, stool seat 450).

---

## Client summary (plain English)

- **The dressing table now stands against the new wall P**, at the window end. You sit facing the wall and its mirror, with the window W2 on your right. The table is 950 × 400 teak, the stool tucks fully under, and a 600 × 900 arched teak mirror hangs on P above it.
- **The hanging wardrobe on the ensuite side now runs all the way to the window wall.** The extra 0.96 m bay is long hanging (sarees, lehengas), so long hanging more than doubles (0.77 → 1.73 m) and total rail goes from 2.63 to 3.51 m.
- **The shoe / drawer unit on P stays** north of the table, but slimmer: 300 deep instead of 400. Same four drawers, same shoe levels, same shelves.
- **The bedroom gets 170 mm wider**: P moves 170 west. The bedroom becomes **3.97 × 3.65 m = 14.49 m²** (A2b 13.87, +0.62 m², +4.5 %). The walk-in becomes 1.78 m wide (6.23 m², was 6.83).
- **The bed side next to the walk-in becomes comfortable**: 749 instead of 639 (with the bed re-centred at x −1.10), and the balcony side stays above 1 m.
- **The window is now completely clear** (A2b covered about a third of it with the table and its mirror).
- **What you give up.**
  - The walkway beside the table is 810 with the stool tucked in (A2b: 950). When someone is **seated**, only 310 is left behind them, so a second person cannot walk past the seated person to the last hanging bay without them drawing in. This end of the walk-in leads nowhere else (the route to the ensuite is at the other end), so nothing else is blocked.
  - The drawers and shoe shelves are 100 shallower (drawers about 30 % less volume). The top cupboards hold about 13 % less.
  - Daylight now comes from your right and slightly behind you, not from in front, so the face is lit at night and on dull days by a brass light on top of the mirror plus two ceiling spots.
- **Walking past someone seated?** Making it possible to walk comfortably (800) past someone seated at the table would need a walk-in **2.27 m wide**, so the bedroom would get **smaller** than A2b (3.48 m, 12.70 m²). That contradicts the 5 Dec instruction, so it is not proposed (§2).
- **Bigger still: your choice.** The brief's hard minimum is 750 clear anywhere. Keeping that with 10 mm site tolerance, the walk-in can go down to **1.73 m (A2c-max)**: bedroom **4.02 × 3.65 = 14.67 m² (+0.80 m²)**, walkway 860, table clear 760. That is the brief-compliant maximum. A2c as drawn (1.78 m, 14.49 m²) keeps the 900 comfortable walkway A2b had and 810 at the table, for 0.18 m² less bedroom. Please confirm which you prefer (§2.3).

---

## 1. Fixed conditions (unchanged from DESIGN_A2B §1)

| Item | Coordinates (scene m) |
|---|---|
| Master S / N wall faces | y −9.1125 / −5.4625 |
| Walk-in west wall face (bath wall) | x −4.819 (site check 1) |
| NW RCC block MZ-09 | x −5.019..−3.469, S face −5.6125, skim −5.6175 |
| W2 (south wall) | x −4.219..−3.619 (axis −3.919), sill 0.30, head 2.40 |
| D1 (bath), opens out into the landing | y −6.4125..−5.6125; pivot (−4.804, −5.635), r 0.751, parks 84° |
| O1 (in P) | y −6.5425..−5.6125, 15 teak liners → 899 clear, head 2.40 |
| Pocket zone of P | y −7.5425..−6.5425 (end stud −7.5425..−7.4925); solid zone y −9.1125..−7.5425 |
| East wall / MZ-12 / SE nib | x 1.031 / 0.981 (y −6.95..−5.46) / x 0.64..1.031, y ≤ −9.0125 |
| FD1, door D, ceiling 2.90, head datum 2.40, king bed (2174 posts / 2089 frame × 2206) | as A2b |

What A2c keeps from A2b without change: P's build-up (steel pocket frame, 63 cavity, 35 leaf, 18.5 skins each side, full height, head track to soffit), O1 and its pocket leaf (950 × 2380 × 35, old teak, reeded glass, brass pull trays), the pocket zone y range, D1 and its stop, the landing depths, door D and its stop, the batten timber and spot type, plinth / panel / shelf / band datums, finishes and colour split.

## 2. The decision: how far west P can go

### 2.1 Width equation

The walk-in clear width W (bath-wall face → P's walk-in face) has to satisfy two cross-sections:

- **North zone** (landing to the table): W = 20 batten gap + west run + **passage** + east run (incl. 6 gap to P).
- **Table zone** (the south ~0.95 m): W = 20 + west run (WC) + **table-front clear** + table depth.

### 2.2 Numbers chosen and why (anthropometrics)

| Quantity | Chosen | Basis |
|---|---|---|
| West run depth (hanging) | **550** (A2b 580) | Hanger width 430–450 (Indian shirts, kurtas, blouses; saree bar hangers 400–450) centred in 532 clear behind an 18 back → 40–50 each side. Acceptable because the walk-in has **no doors on the hanging zone** (door-fronted wardrobes need 580–600). Bulky lehenga covers to be ≤ 500 wide. Gains 30 for the bedroom. |
| East run depth | **300** off P (294 carcass + 6) (A2b 400) | Shoes: women's ≤ 270 long, men's up to UK 10–11 ≈ 300–310 (heel rods let 10–20 overhang). Drawers ≈ 250 internal. Folded shelves 280. 300 is the trade minimum for shoes. |
| Table depth | **400** (A2b 450) | Wall-hung mirror on P → no swing mirror on the top, so 400 is enough for a cosmetic tray + elbows. Knee room 400 with the back at P (no modesty panel needed). |
| North passage | **≥ 750 min / 900 comfortable (A2b target)** → 910 | Brief: ≥ 750 absolute minimum anywhere; A2b's rule was 750 min / 900 comfortable (FEASIBILITY_A2B §5) and A2b achieved 950. A2c keeps the 900 comfort target; A2c-max (§2.3) uses the 750 minimum + tolerance. Frontal walking width = shoulder breadth P95 ≈ 470–510 + sway and arms 2 × 100–150 → ≈ 700–760 bare minimum; 900 lets you walk with an armful of garments and turn to face a run (body depth P95 ≈ 280–300 + hanger 450 held out). This zone is on the daily route to the drawers and shoes. |
| Table-front clear (stool tucked) | **≥ 750** → 810 | = A2b's stool pull-out rule (≥ 750 behind the table front) and the absolute 750 minimum anywhere. To rise from a stool you need the seat + knee swing ≈ 600–750 behind the table edge. |
| Seated envelope | **500** behind the table front (P95) | Buttock–knee length 540–600 (Indian adult P50–P95) minus knee insertion under the apron 80–100 → 450–520; **500 at P95**. (Buttock–popliteal length is the seat-depth measure, not the body's horizontal extent.) Elbows go sideways (along y), not back. |
| Passage beside a seated user | aim ≥ 800; achieved **310** | 810 − 500. See 2.3: the aim is incompatible with enlarging the bedroom. |

### 2.3 Variants tested (W = walk-in clear width; all with west run 550, table 400, east run 300)

| Variant | W | P (walk-in face → bedroom face) | North passage | Table clear, stool tucked | Past a seated user | Bedroom W × 3.65 | vs A2b | Result |
|---|---|---|---|---|---|---|---|---|
| L800: literal "≥ 800 beside a seated user" | 2.270 | −2.549 / −2.449 | 1.400 | 1.300 | 0.800 | 3.480 = 12.70 m² | **−1.17** | Bedroom shrinks: contradicts the 5 Dec instruction. Rejected |
| L750: "≥ 750 beside a seated user" | 2.220 | −2.599 / −2.499 | 1.350 | 1.250 | 0.750 | 3.530 = 12.88 m² | −0.99 | Rejected, same reason |
| Break-even (P where A2b has it) | 1.950 | −2.869 / −2.769 | 1.080 | 0.980 | 0.480 | 3.800 = 13.87 m² | 0 | No gain: the table costs exactly what it frees |
| **A2c (drawn)** | **1.780** | **−3.039 / −2.939** | **0.910** | **0.810** | 0.310 | **3.970 = 14.49 m²** | **+0.62** | Brief minima met **and** A2b's 900 comfort target and the 800 aim at the table front (stool tucked); seated pass not available |
| **A2c-max (brief-compliant maximum, 10 tolerance)** | **1.730** | **−3.089 / −2.989** | **0.860** | **0.760** | 0.260 | **4.020 = 14.67 m²** | **+0.80** | Meets every hard rule of the brief (≥ 750 anywhere, with 10 tolerance); below the A2b 900 comfort target and the 800 aim. **Client to choose vs A2c** |
| A2c-min (zero tolerance) | 1.720 | −3.099 / −2.999 | 0.850 | 0.750 | 0.250 | 4.030 = 14.71 m² | +0.84 | Meets the brief minima exactly; 750 table clear has **no** setting-out tolerance, so not offered for construction (use A2c-max) |
| A2c-S (WC as a 350 shoe / drawer bay) | 1.780 | same as A2c | 0.910 | 1.010 | 0.510 | 14.49 m² | +0.62 | Sideways squeeze past a sitter possible; long hang back to 0.77 m. Offered only |
| No east run | 1.720 | same as A2c-min | 1.150 | 0.750 | 0.250 | 14.71 m² | +0.84 | Loses 4 drawers + 10–15 pairs; 1.15 m passage wasted. Rejected |

**Why the literal reading fails.** In A2b the stool sits in the end alcove, beyond the end of the passage. With the table against P the seated user sits *in* the passage, so a full passage past them adds 500 (their body, P95) + 800 = 1300 of table-zone width. No arrangement that keeps the client's layout (table on P, wardrobe opposite running to the south wall) can both let a person walk past a seated user at ≥ 750 and make the walk-in narrower than A2b's 1.95 m. The closest compliant variant is A2c: the seated pass is dropped (the table zone is a dead end: O1 → landing → D1 is entirely at the north end, and the only thing behind the sitter is the long-hang bay WC, which is the least-used bay).

**Minimum W.** With the brief's 750 absolute minimum the **table zone** governs: 20 + 550 + 750 + 400 = **1.720** (north zone 20 + 550 + 750 + 300 = 1.620), so **1.730** with 10 tolerance (A2c-max) is the largest bedroom the brief allows. With A2b's 900 comfort target the north zone governs: 20 + 550 + 900 + 300 = 1.770, so **1.780** with 10 tolerance (A2c, as drawn). The 900 is a project comfort target carried over from A2b, not a hard rule of the A2c brief; **the client is asked to confirm A2c (1.780, 14.49 m²) or A2c-max (1.730, 14.67 m²)**. The drawings show A2c; A2c-max moves P, O1, the east run, table, mirror, S7/S8 and the batten 50 further west (bed axis can stay −1.10: W side 799 / 845). Set P out from the **measured** bath-wall face + the chosen W, not from coordinates.

**Each further 10 mm off W = +0.0365 m² of bedroom.**

## 3. Architecture (new work)

- **Partition P (moved 170 west).** **x −3.039..−2.939**, 100 thick, full height, y −5.6125 (block line) → −9.1125. Build-up identical to A2b. Pocket y −7.5425..−6.5425; solid zone y −9.1125..−7.5425.
- **Notch fill** on the block line from MZ-09's east face to P: **x −3.469..−3.039** (430 long; A2b 600), y −5.6125..−5.4625, 5 lime skim.
- **O1**: same y, same 899 clear, same leaf; jambs now at x −3.039 / −2.939. Bedroom-face architrave 65 × 20 as A2b.
- **D1, door D**: unchanged.
- **No new recesses.** The mirror, the mirror light and the dressing switch / socket are surface-mounted or boxed in the **new P's solid zone** (allowed in A2b; never in the pocket zone).

## 4. Walk-in joinery, bay by bay

Datums as A2b: plinth 100 (recessed 50), panels 22, shelf line 2.10, rails 1.98 (long hang) / 1.98 + 1.03 (double hang), band 2.404–2.815 bypass sliding doors + 40 fascia + 45 crown to 2.90. Old-teak frame, pale ash liner.

### 4.1 West run (bath wall): **x −4.799..−4.249 (550)**, y −6.510 → −9.0925 + 20 scribe to the S wall

| Bay / panel | y | Clear | Depth | Contents | vs A2b |
|---|---|---|---|---|---|
| start panel | −6.510..−6.532 | — | 550 | | front 30 back |
| **WA** | −6.532..−7.300 | 768 | 550 | Long hang, brass oval rail 1.98 (drop 1.858); 2.10 shelf; mojari row on the base (≈ 8 pairs) | kept, 30 shallower |
| panel | −7.300..−7.322 | | | | |
| **WB** | −7.322..−8.0905 | 768 | 550 | Double hang 1.98 / 1.03; 2.10 shelf | kept, 30 shallower |
| panel | −8.0905..−8.1125 | | | (was the run end panel with the 45 return: now a mid panel) | changed |
| **WC (new)** | −8.1125..−9.0705 | **958** | 550 | Long hang, brass oval rail 1.98 **with a centre drop bracket** from the 2.10 shelf (span > 900); 2.10 shelf; mojari row on the base (≈ 10 pairs) | **new: the run "extends all the way"** |
| end panel | −9.0705..−9.0925 | | | 20 scribe filler to the S wall | |

- Run front **x −4.249 is 30 west of W2's west jamb (−4.219)**: nothing overlaps the reveal; the lime-washed reveal returns cleanly beside the end of the run. Band likewise (x ≤ −4.249).
- West band: full length (block skim → S wall, 70 scribe filler at the S wall as A2b), 550 deep; underside 2.420 over the D1 landing (D1 leaf top 2.375 → 45) as FEASIBILITY_A2B.

### 4.2 East run (on P): **back x −3.045 (6 off P), front x −3.339 (294 carcass incl. 12 screw-removable back)**, y −6.5425 → −8.1125

| Bay / panel | y | Clear | Depth | Contents | vs A2b |
|---|---|---|---|---|---|
| start panel | −6.5425..−6.5645 | | 294 | | |
| **EA** | −6.5645..−7.300 | 736 | 294 | 4 flush drawers 4 × 200 (z 0.10–0.90), ≈ 250 internal; teak worktop 0.93–0.96 (valet tray); open shelves 1.32 / 1.71 / 2.10 (two stacks of folded pieces + lidded box). **Back screw-removable for pocket-track access (stands in front of the pocket zone)** | 100 shallower |
| panel | −7.300..−7.322 | | | | |
| **EB** | −7.322..−8.0905 | 768 | 294 | Shoes on 5 levels (0.122 / 0.29 / 0.46 / 0.63 / 0.80) on brass heel rods: 3 women's / 2 men's pairs per level, **10–15 pairs** (men's > UK 10 overhang the rod ≤ 20); shelf 1.00 (dupattas); **end-on short rail 1.98, 0.25 long** (was 0.33); shelf 2.10 | 100 shallower |
| end panel | −8.0905..−8.1125 | | | 22 + 45 rounded-nose teak return | kept |

- Fixed to the floor, the band and **P's solid zone only** (as A2b).
- East band: full length (block skim → S wall, incl. **over the table**), 294 deep, sliding doors. Over the table its underside is 2.404: 504 above the mirror top.

### 4.3 Removed from A2b

Dressing alcove as a room-width zone; table on the W2 axis (−4.394..−3.444); its modesty panel; the arched swing mirror and its 1 W mirror-top LED; S6's teak spur over the W2 axis; the plant (pachira in the indigo pot at −3.125, −8.85: that spot is now the table) — move it to the bedroom by FD1 or drop it; SW3 on the S wall at x −4.55 (now behind WC).

## 5. Dressing place (table zone y −9.0975..−8.1475)

| Element | Geometry | Notes |
|---|---|---|
| **Table DT** | top **x −3.439..−3.039 (400)**, **y −9.0975..−8.1475 (950)**, top 0.76 (30 old teak, brass inlay line) | Back scribed to P (rear legs notched over the 15 teak skirting); 15 off the S wall; **35 gap** to EB's end panel (−8.1125). Cusped apron 80 (underside **0.65**) with 2 drawers (≈ 50 internal) and ring pulls; turned legs on brass sabots, front legs 25 in from the top edge (x −3.414). No modesty panel (P is behind). |
| **Stool** | 380 (y) × 320 (x), seat **0.450**; **tucked:** x −3.409..−3.089, y −8.8125..−8.4325 | Thigh room seat → apron **200** (FEASIBILITY asks 190–200; A2b 173). Turned teak legs, brass sabots, indigo block-print cushion. |
| Stool in use | stool x −3.889..−3.569 (front 130 behind the table front); seated envelope (P95) to x −3.939 (500) | Eye ≈ 220 behind the table front: (x −3.66, y −8.62, z 1.15–1.22) → eye-to-mirror ≈ 0.59 (makeup 0.45–0.60). |
| **Mirror MR (new)** | on P's walk-in face, frame **x −3.067..−3.039 (28 deep)**, **y −8.9225..−8.3225 (600)**, **z 1.00–1.90**, arched head (r 300, springing 1.60) | Old teak 45 stiles / rails + 8 antique-brass fillet (matches the bedroom mirror); glass ≈ 510 × 810. Fixed on a French cleat into ply noggings in **P's solid zone**: its north edge is **780 south of the pocket end stud** (−7.5425). Covers seated eye (1.15–1.22) and standing eye (1.50–1.65). Bottom 240 above the top (room for a tray / bottles). |
| **ML1 mirror light (new)** | antique-brass picture-light bar 450 long, on the mirror's top rail, projecting 120 from the mirror face (x −3.067 → tip x −3.187; centre (−3.127, −8.6225, 1.93)), shade aimed ≈ 45° down-out; tip 252 short of the table front (−3.439) | 2700 K, CRI ≥ 95, 5 W, dimmable. The main face light: from in front and above at ≈ 50° elevation (no deep brow shadows). Feed in P's solid zone. Mounted "on top" of the mirror, consistent with the client's "lights on top". |
| Daylight | W2 to the seated user's right, slightly behind (window centre x −3.919 is 260 west of the eye) | Side-back light: good for hair and silhouette, not for the face front (ML1 + S7/S8 do that). |
| W2 | **0 % of the glass blocked** (A2b 32 %) | TDBU ivory linen blind kept for privacy; the middle rail can now park on the sill. Reveal lime-washed. |
| Switch / socket | **SW3** (dressing dimmer: S7, S8, ML1) surface brass box on the S wall above the table's south end (x −3.33, z 1050; 290 above the top), reachable seated; **SO2** (dryer) in P's solid zone at (P face, y −8.25, z 0.90) above the table top | Positions assumed (A). |
| Elbows | seated centre y −8.6225 → S wall 490, → EB return 510 | elbow half-breadth P95 ≈ 240 → ≥ 250 each side |

## 6. Passage and clearance widths in the walk-in (as designed)

| Section | z 0.11 | z 1.00 | z 1.80 | Governing |
|---|---|---|---|---|
| Landing (O1 / D1) | 1.780 wall → P; depth W 0.893 (skim → WA start −6.510) / E 0.925 (→ EA start −6.5425) | same | same | as A2b (width was 1.950) |
| North passage, WA/WB ↔ EA/EB (x −4.249 ↔ −3.339) | **0.910** (1.010 under the 50 plinth recess) | **0.910** | **0.910** | ≥ 0.90 ✓ |
| Table zone, WC ↔ table, stool tucked | **0.835** (to the front legs / tucked stool, x −3.414) | **1.182** (to the mirror face −3.067) | **1.182** | min **0.810** at z 0.65–0.79 (apron / top edge −3.439) |
| Table zone, seated (stool out) | **0.310** (seated envelope −3.939 → WC −4.249) | 0.310 | ≈ 0.40 (head) | no pass; WC only |
| Batten axis | north passage centre **x −3.794** (A2b −3.744) | | | |

## 7. Lighting ("lights on top"; all 2700 K, CRI ≥ 95, dimmable, antique brass)

| Tag | A2c position | Change vs A2b |
|---|---|---|
| Batten 90 × 40, u/s 2.86, C1 strips | x **−3.794**, block skim → S wall | moved 50 west (new passage axis); same length |
| S1 | (−3.794, −6.10) straight down | x only |
| S2–S5 | (−3.794, −6.80 / −7.10 / −7.55 / −7.85), aimed 25° W / E / W / E | x only. Batten → band door planes now **0.455** each side (A2b 0.475): door plane → spot body ≥ **0.050** (A2b 0.070; rule ≥ 0.040 ✓) |
| **S6 (re-assigned)** | on the batten (−3.794, −8.60), aimed **25° W onto WC** | A2b S6 (spur on the W2 axis, onto the table) removed; WC had no spot |
| **S7 / S8 (moved)** | ceiling (−3.48, −8.4225) / (−3.48, −8.8225): 40 W of the table front, mirror axis ± 200; aimed ≈ 8° W + 7° inward onto the seated face (−3.66, z 1.2) | from (−4.139 / −3.699, −8.97). Fill / top light for the face; ML1 is the key |
| **ML1 (new)** | mirror-top brass picture light, §5 | replaces the swing mirror's 1 W LED |
| L1 / L2 | lip strips + stile LEDs: WA, WB, **WC (new: lip 2.10 + 2 stiles)**; EA 2.10 / 1.71 / 1.32; EB 2.10 / 1.00 | + WC |
| L3 | EA toe-kick PIR 5 % | unchanged |
| Control | SW2 landing (S1–S6), SW3 dressing (S7, S8, ML1), door contact on the pocket leaf (L1/L2) | SW3 moved (§5) |

Count: 8 spots (=) + ML1. Load ≈ 5 × 7 + 7 + 2 × 5 + 5 + strips ≈ 65 W.

## 8. Bedroom

- **Size: x −2.939 (P bedroom face) → 1.031 (east wall) = 3.970 × 3.650 = 14.49 m²** (A2b 3.800 × 3.650 = 13.87 m²: **+0.62 m², +4.5 %**). Same measuring rule as A2b (excludes MZ-12 / nib ≈ 0.11 m²).
- Solid headboard wall now x −2.939..0.640, centre **−1.150**; room centre (P → E wall) **−0.954**.
- **Bed axis.** Three positions (bed widest 2174 posts / 2089 frame, y −9.046..−6.840 as A2b):

| Bed axis | W side → P (posts / frame) | E side → E wall (posts / frame); → MZ-12 | Bed foot → bedroom mirror, flat / 10° turn | Off headboard-wall centre | Rework |
|---|---|---|---|---|---|
| −1.04 (A2b, unchanged) | 0.809 / 0.855 | 0.987 / 1.026; 0.937 | 0.901 / 0.814 | 110 | none in the bedroom |
| **−1.10 (recommended)** | **0.749 / 0.795** | **1.047 / 1.086; 0.997** | **0.961 / 0.874** | 50 | bed set, beams, fan, rug, bench, panel shift 60 W |
| −1.15 (centred on the headboard wall) | 0.699 / 0.745 | 1.097 / 1.136; 1.047 | 1.011 / 0.924 | 0 | shift 110 W; W side 1 under the 700 "comfortable" |

  −1.10 balances the two sides best while both stay comfortable (≥ 700 walk-in side, ≥ 900 route side) and keeps the bed within 50 of the headboard-wall centre (A2b: 25).
- At −1.10: bed posts x −2.190..−0.016, frame −2.144..−0.055; nightstands W x −2.554..−2.154 (→ P **0.385**), E x −0.045..0.355 (→ SE nib **0.285**); bench x −1.804..−0.395, y −6.806..−6.392 (→ N wall 0.929, unchanged; P → bench end 1.135); beams x −2.10 / −0.10 (150 wide, soffit 2.71); fan (−1.10, −7.55); rug centred x −1.10; sconces x −2.38 / 0.18.
- **Bedroom full-length mirror kept** on MZ-12, **hung flat** (FEASIBILITY_A2B remedy; the later model): pinch 0.961 with the bed at −1.10.
- Route O1 → bedroom → door D and → FD1 unchanged in form; O1 now opens 170 further west into a wider room.

## 9. Storage totals

| | A2b rev 3 | A2c | Change |
|---|---|---|---|
| Hanging rail | 2.63 m (WA 0.768 LH + WB 2 × 0.768 DH + EB 0.33) | **3.51 m** (WA 0.768 LH + WB 1.536 DH + **WC 0.958 LH** + EB 0.25) | **+0.88 m, +34 %** |
| Long hang | 0.768 m | **1.726 m** | **+125 %** |
| Double / short hang | 1.866 m | 1.786 m | −4 % |
| Hanging depth | 580 | 550 | −30 |
| Drawers | 4 full (EA, ≈ 350 internal) + 2 table trays | 4 full (EA, ≈ 250 internal) + 2 table trays | count =, full-drawer volume ≈ −29 % |
| Open shelf run | ≈ 5.3 m (≈ 2.28 m² of shelf) | ≈ 6.24 m: EA 3 × 0.736 + EB 2 × 0.768 at 294, WA/WB/WC 2.10 shelf 2.494 at 550 (≈ 2.37 m²) | +0.94 m, area +4 % |
| Shoes | 10–15 (EB) + mojari row WA ≈ 8 → 18–23 pairs | 10–15 (EB, 300 deep) + mojari WA ≈ 8 + WC ≈ 10 → **28–33 pairs** | +10 |
| Top bands (net) | ≈ 1.42 m³ (580 + 394 deep) | ≈ **1.23 m³** (550 + 294 deep, both full length) | −13 % |
| Dressing table | 950 × 450, swing mirror 280 × 420 | 950 × 400, wall mirror 600 × 900 (glass ≈ 510 × 810) | bigger mirror |
| Joinery front length | W 1.60 + E 1.57 m | W **2.58** + E 1.57 m | +0.98 m |

## 10. Clearances vs the A2b rules

| Check | Rule (A2b / brief) | A2b | **A2c** | Status |
|---|---|---|---|---|
| North passage z 0.11 / 1.00 / 1.80 | ≥ 0.75 min / 0.90 comfortable (A2b target) | 0.950 ×3 | **0.910 ×3** | ✓ comfortable (10 tolerance) |
| Table zone, stool tucked (abs. min anywhere) | ≥ 0.75 | — | **0.810** (0.835 / 1.182 / 1.182 at z 0.11 / 1.00 / 1.80) | ✓ |
| Stool pull-out zone behind the table front | ≥ 0.75 | 0.535 to the run ends at the sides (950 behind) | **0.810** (full width of the table) | ✓ |
| Passage beside a seated user | aim ≥ 0.80 | n/a (alcove) | **0.310** (envelope 500) | ✗ by design: dead end, WC only (§2.3) |
| Thigh room (seat → apron) | 0.19–0.20 | 0.173 (467 seat) | **0.200** (450 seat) | ✓ |
| O1 clear, leaf / cavity | ≥ 0.80 (900 target) | 0.899; 35 in 63 | **0.899**; 35 in 63 | ✓ |
| Landing depth W / E | ≥ 0.85 | 0.893 / 0.925 | **0.893 / 0.925** (width 1.78) | ✓ |
| D1 arc → west run start; → EA | > 0 | 0.124; — | **0.124; ≥ 0.71** (arc max x −4.053) | ✓ |
| Mirror MR in P's solid zone | not in y −7.5425..−6.5425 | — | north edge −8.3225: **0.780** S of the end stud | ✓ |
| P → W2 east jamb; run front → W jamb; table → E jamb | ≥ 0.10; > 0; > 0 | 0.750; 0; table on W2 | **0.580; 0.030; 0.180** | ✓ W2 fully inside the walk-in |
| W2 glass blocked | — | 32 % (as drawn) | **0 %** | better |
| Band door plane → spot body; door top → batten | ≥ 0.040 | 0.070; 0.045 | **≥ 0.050**; 0.045 | ✓ |
| Bed W side → P, posts / frame (axis −1.10) | ≥ 0.60 (0.70 comf.) | 0.639 / 0.685 | **0.749 / 0.795** | ✓ comfortable |
| Bed E side → E wall, posts / frame | ≥ 0.90 | 0.987 / 1.026 | **1.047 / 1.086** (MZ-12 0.997) | ✓ |
| Bed foot → bedroom mirror (flat) | ≥ 0.80 pinch | 0.901 (flat) / 0.798 (12°) | **0.961** | ✓ |
| Bench → N wall | ≥ 0.90 | 0.929 | **0.929** | ✓ |
| Nightstand W → P / E → nib | > 0 | 0.289 / 0.240 | **0.385 / 0.285** | ✓ |
| Door D lever, leaf tip | > 0 | 0.025; 0.142 | unchanged | ✓ (tight, as A2b) |
| Elbows seated → S wall / EB return | ≥ 0.24 | — | 0.490 / 0.510 | ✓ |
| Cane scan; no new recesses; king bed; route bedroom → walk-in → ensuite | client rules | ✓ | ✓ (cane: none; mirror and boxes surface / in new P) | ✓ |

## 11. Drawing instructions for draw_a2c.py (do not edit a2b/ or a3/)

Constants (replace in a copy of draw_a2b.py):
```
PX0, PX1 = -3.039, -2.939                   # P (A2b -2.869/-2.769, draw dashed on the key plan)
JB, JF = -4.799, -4.249                     # west run 550
EBK, EF = -3.045, -3.339                    # east run 294 + 6
JY0, EY0, YE = -6.510, -6.5425, -8.1125     # YE = east run end; west run end -9.0925
W_PANELS = [(-6.510,-6.532), (-7.300,-7.322), (-8.0905,-8.1125), (-9.0705,-9.0925)]
E_PANELS = [(-6.5425,-6.5645), (-7.300,-7.322), (-8.0905,-8.1125)]
XAX = -3.794
SPOTS = [("S1",-6.10,"down"),("S2",-6.80,"W"),("S3",-7.10,"E"),("S4",-7.55,"W"),("S5",-7.85,"E"),("S6",-8.60,"W")]
S78 = [(-3.48,-8.4225),(-3.48,-8.8225)]      # aimed W + inward
DT = (-3.439, -3.039, -9.0975, -8.1475); DT_H = 0.76
STOOL = (-3.409, -3.089, -8.8125, -8.4325)   # tucked; in use x -3.889..-3.569
MR = (-3.067, -3.039, -8.9225, -8.3225, 1.00, 1.90)  # wall mirror on P, arched r 0.30
ML1 = (-3.127, -8.6225, 1.93)                 # centre; bar mirror face -3.067 -> tip -3.187 (120)
BX = -1.10   # bed set, beams, fan, rug, bench, sconces shift -0.06 from A2b
```
- **Key plan (A2c-01):** P at A2b **dashed** (x −2.869..−2.769, labelled "P A2b") and A2c **solid**, with a 170 dimension between them and the note "bedroom +170 → 3970 × 3650 = 14.49 m² (A2b 13.87)"; walk-in "1780 × 3500 = 6.23 m²"; bed sides 749 / 1047 (posts) and 795 / 1086 (frame); pinch 961 (mirror flat).
- Walk-in plan: show the seated envelope (500, to x −3.939) hatched light, the 0.310 behind it, 0.810 / 0.910 passages, MR and ML1, W2 clear.
- Elevations: A west run (WA, WB, WC to the S wall), B east run on P (EA, EB, table, mirror, ML1, S7/S8 beyond), C south wall (W2 fully clear between the run end and the table end), plus a new D: P's walk-in face at the table (mirror in the solid zone, pocket zone dashed).

## 12. Site checks (in addition to FEASIBILITY_A2B §9)

1. Bath-wall face at x −4.819: **set P out from the measured face + 1780 (A2c) or + 1730 (A2c-max)**; if the face is further east than drawn, P moves east with it (the passage governs, not the bedroom figure).
2. No slab beam / downstand / services on the **new P line x −3.039..−2.939** (head track to the soffit); A2b's line is no longer used.
3. Ply noggings in P's solid zone for the mirror cleat (y −8.92..−8.32, z 1.0–1.9), the ML1 box (z 1.95) and SO2.
4. Confirm the client's hangers / lehenga covers are ≤ 500 wide (550 run).
5. Confirm the largest shoe length for the 300 east run.
6. Flooring: the A2b P line becomes bedroom floor (170 strip): continuous oak/teak floor, no threshold joint at the old line.

## 13. Verdict

**TIGHT, but feasible: A2c (W 1.780, drawn) or A2c-max (W 1.730), client to choose.** P moves **170 west** (x −3.039..−2.939); the bedroom becomes **3.97 × 3.65 = 14.49 m² (+0.62 m² on A2b's 13.87)** and its walk-in-side bedside goes from 639 to 749; the walk-in becomes 1.78 × 3.50 = 6.23 m². The client's layout works: table 950 × 400 on P's solid zone facing east, W2 on the user's right and fully clear, WC long hang running to the south wall (rail +34 %, long hang +125 %), east run kept at 300 deep. Every brief and A2b rule is met (passage 910 ≥ 750 min and the 900 comfort target, table clear / stool pull-out 810 ≥ 750, O1 899, landing 893 / 925, thigh room 200, mirror out of the pocket zone, bed sides 749 / 1047, pinch 961).

**Not met, and why:** the brief's aim of ≥ 800 (or even 750) past a **seated** user. With the table against P the sitter is in the passage, so that aim needs W ≥ 2.22–2.27 m (seated envelope 500, P95), which makes the bedroom **smaller** than A2b (−0.99 to −1.17 m²) and contradicts the client's 5 Dec instruction. A2c accepts a dead-end dressing zone (0.31 behind the sitter, WC only). If passing a sitter matters, A2c-S (WC as a 350 shoe/drawer bay, 0.56 sideways pass, long hang back to 0.77 m) keeps the same bedroom gain. **A2c-max (W 1.730, P x −3.089..−2.989)** is the brief-compliant maximum: bedroom 4.020 × 3.65 = **14.67 m² (+0.80)**, north passage 860, table clear 760 (both ≥ 750 with 10 tolerance), 260 behind a sitter; it is below A2b's 900 comfort target and the 800 aim at the table front. A2c costs 0.18 m² of bedroom to keep those. (A2c-min, W 1.720, 14.71 m², meets the minima with zero tolerance.)

Open for the client: **A2c (1.780) vs A2c-max (1.730)**; bed axis −1.10 (vs −1.04 / −1.15); A2c vs A2c-S; plant moved to the bedroom or dropped; switch and socket positions (A).
