# Apartment 13C: master suite, Option A3 ("a walk-in that is only wardrobe; the dressing table moves into the bedroom")

Date: 2026-12-05, rev A3-1 (review fixes). Status: option study, drawn and checked numerically against the A2b rev 3 geometry; **not built in the 3D model**. Not for construction until the site checks in FEASIBILITY_A3 §9 are done.
Drawings: `master_suite_A3.pdf` (6 × A3 sheets) + `A3-1 … A3-6 *.png` (150 dpi). Source: `draw_a3.py` (all numbers below come from it; `variants.json` holds the raw output).
Start point: `docs/DESIGN_A2B.md` (A2b rev 3). Everything not listed here is unchanged from A2b.

**Client request (5 Dec):** "another option for the walk-in wardrobe: the dressing table is in the main space of the master bedroom and the walk-in is completely filled with just the wardrobe, so the passage can be thinner and the master bedroom feels bigger."

## Client summary (plain English)

- **The walk-in becomes all wardrobe.** Cupboards run down both sides right to the window wall (2.6 m each side), plus the ceiling-high top cupboards as in A2b. The dressing table, its stool, the small mirror and the plant leave the walk-in.
- **The passage is 750 mm** (A2b 950). That is the accepted minimum for a walk-in used by one person at a time. It works here because nothing below 2.40 m opens into the passage except drawers, and those leave 400 mm to stand beside.
- **The bedroom gets 200 mm wider:** 4.00 × 3.65 m = **14.60 m²** (A2b 3.80 m = 13.87 m², +5 %). The partition moves 200 mm towards the walk-in, and the pocket door moves with it.
- **The window in the walk-in (W2) is now completely clear.** The west cupboards stop exactly at the window's edge and the east cupboards 150 mm short of it, so nothing stands in front of the glass. An optional low teak bench (280 mm high, below the 300 mm sill) can sit under it for putting shoes on.
- **More storage:** about 4.5 m of hanging rail (A2b 2.6 m), 6 drawers in the walk-in (A2b 4) plus 2 in the dressing table, 12–18 pairs of shoes, about 10 m of open shelving, and the same top cupboards.
- **Dressing table in the bedroom, by the balcony door (recommended, "position A").** It is an old-teak table, 800 × 400 mm, with a small swing mirror. It stands in front of the half of the balcony slider that does not open, and you sit facing the glass, so daylight falls on your face. Two small brass ceiling spots light your face at night. A socket and a dimmer go on the small wall stub beside it. The full-length mirror on the column stays 1 m away.
- **The bed moves 210 mm west** (axis −1.25 m) so that 750 mm stays free in front of the dressing table. The headboard panel, the painted arch, the sconces, both cane nightstands and the bench all move with the bed and stay symmetrical about it. The west side of the bed is 632 mm (A2b 639). On the east side there is 1.14 m to the column north of the dressing table; alongside the table it is 750 mm, and about 300 mm while someone sits at it, so **the route to the east bedside is blocked while the table is in use** (stated cost).
- **The ceiling is not touched.** The two teak beams and the fan stay exactly as built in A2b (on x −1.04); the bed now sits 210 mm west of them.
- **Alternative ("position B"):** the dressing table goes on the north wall opposite the foot of the bed, in place of the bench. It has better wall light and a socket, and the bed can stay centred on its wall. However, its mirror faces the bed, it gets no daylight, the bench is lost, while someone is sitting there the walk from the entrance door to the walk-in is blocked, and its wall lights and socket would have to be surface-mounted (no chasing). It is shown dashed on the plan for comparison and is not recommended.
- **What you give up:** the 950 mm walk-in passage, the dressing alcove at the window and its daylight table, and 0.7 m² of walk-in floor (6.35 m², A2b 7.05 m²). The bed is no longer centred on the headboard wall (85 mm off). Two people can no longer pass each other in the walk-in.

---

## 1. Fixed conditions (unchanged from A2b §1)

Master S / N wall faces y −9.1125 / −5.4625; walk-in west face x −4.919 (N of y −7.8125) / −4.819 (S); MZ-09 RCC block x −5.019..−3.469, south face y −5.6125; W2 x −4.219..−3.619, sill 0.30, head 2.40; D1 800 (y −6.4125..−5.6125) opens OUT into the landing and parks at 84° on a brass stop; east wall / FD1 x 1.031 (FD1 y −8.9625..−6.9625; north half −7.848..−6.963 is the way out); column MZ-12 face x 0.981 (y −6.95..−5.4625); SE nib x 0.64..1.031, y ≤ −9.0125; door D (entry) x 0.101..0.977, parks at 84°; ceiling 2.90; head datum 2.40. King bed 2174 over the foot posts, 2082 over the frame rails, 2206 long, headboard to the south.

## 2. The decision: variants tested and the bed axis

Fixed in every variant: the west run is 580 deep with its front at x −4.219 (as A2b), and P is 100. The passage is measured between carcass fronts (pulls are flush). "East run" is from the run front to P's face, including the 12 removable back and a 6 gap. The dressing table is in position A (§5): its front is at x 0.541, and it needs 750 clear to the bed rails. **That fixes the bed axis at −1.250 whatever the passage is**, so the west bed side (posts → P) decides each variant.

| Passage | East run | P bedroom face | Bedroom W / area | vs A2b | East run use | Hanging rail m | Dressing A: bed W side (posts) | Bed centred on headboard wall: W / E | Result |
|---|---|---|---|---|---|---|---|---|---|
| **750** | **400** | **−2.969** | **4.000 / 14.60** | **+200** | drawers / shelves / shoes | **4.49** | **632 ✓** | 718 / 1108 | **CHOSEN** |
| 750 | 450 | −2.919 | 3.950 / 14.42 | +150 | drawers / shelves / shoes | 4.49 | 582 ✗ | 693 / 1084 | dressing A fails |
| 750 | 500 | −2.869 | 3.900 / 14.24 | +100 | shelves + end-on hang | 4.49 | 532 ✗ | 668 / 1058 | fails |
| 750 | 600 | −2.769 | 3.800 / 13.87 | 0 | second full hanging run (no drawers / shoes) | 8.26 | 432 ✗ | 618 / 1008 | no bedroom gain |
| 800 | 400 | −2.919 | 3.950 / 14.42 | +150 | drawers / shelves / shoes | 4.49 | 582 ✗ | 693 / 1084 | fails (B only) |
| 800 | 450 | −2.869 | 3.900 / 14.24 | +100 | drawers / shelves / shoes | 4.49 | 532 ✗ | 668 / 1058 | fails |
| 800 | 500 | −2.819 | 3.850 / 14.05 | +50 | shelves + end-on hang | 4.49 | 482 ✗ | 643 / 1034 | fails |
| 800 | 600 | −2.719 | 3.750 / 13.69 | −50 | second full hanging run | 8.26 | 382 ✗ | 593 / 984 | worse than A2b |
| 850 | 400 | −2.869 | 3.900 / 14.24 | +100 | drawers / shelves / shoes | 4.49 | 532 ✗ | 668 / 1058 | fails (B only) |
| 850 | 450 | −2.819 | 3.850 / 14.05 | +50 | drawers / shelves / shoes | 4.49 | 482 ✗ | 643 / 1033 | fails |
| 850 | 500 | −2.769 | 3.800 / 13.87 | 0 | shelves + end-on hang | 4.49 | 432 ✗ | 618 / 1008 | no gain |
| 850 | 600 | −2.669 | 3.700 / 13.51 | −100 | second full hanging run | 8.26 | 332 ✗ | 568 / 958 | worse than A2b |
| A2b: 950 | 400 | −2.769 | 3.800 / 13.87 | — | drawers / shelves / shoes | 2.63 | — (alcove) | 639 / 987 | reference |

How to read it:
- **Only 750 + 400 gives a dressing place by the daylight and a legal bed side at the same time** (632 ≥ 600).
- 800 + 400 (bedroom 3.95 m) and 850 + 400 (3.90 m) only work with the dressing table in position B, which has the drawbacks listed in §5.
- A 600 east run would give a second full hanging run (+3.8 m of rail) but no bedroom gain, which is the opposite of the request.

**Why 750 is acceptable here.**
- 750 is the usual minimum for a one-person walk-in, and 900 is comfortable.
- Nothing projects into the passage below 2.40: the hanging is open and the pulls are flush recessed.
- The only moving parts are the 4 + 2 drawers on the east side. A 350 drawer at full travel leaves 400 to stand beside it, and you work at a drawer from the side anyway.
- The passage is a dead-end spur 2.6 m long. The through-route bedroom → ensuite never enters it (it crosses the landing, §4), so nobody has to pass anybody in the passage.
- Shoulder width is 460–520, so one person turns comfortably. Two people cannot pass, and this is stated as a cost.

**Bed axis −1.250 (the A2b §2 logic, restated).**
- In A2b the bed was centred on the solid headboard wall (P → SE nib).
- In A3 that wall runs from x −2.969 to 0.640, so its centre is −1.165, and the room centre (P → east wall) is −0.969.
- A bed centred at −1.165 would leave only 665 in front of the dressing table (rule 750). So the axis moves another 85 west, to **−1.250**: the furthest east the bed can sit with 750 in front of the table.
- That still leaves 632 at the west posts (678 at the rails) and 279 between the west nightstand and P.
- Everything that belongs to the headboard wall is drawn symmetric about the bed, not about the wall: the headboard panel (2870), the madder arch (R 1100, apex 250 below the ceiling), the sconces (150 inside the arch), both cane nightstands and the bench.
- The 85 offset from the wall centre lands as 279 (west, beside P) against 450 (east, to the nib). It reads as the bed making room for the dressing corner, not as an error.

## 3. Architecture (new work)

- **Partition P** moves **200 west**: x −3.069..−2.969, 100 thick, full height to the slab (2 × 12.5 board + mineral wool, head studs to the slab). It is the same build and the same length as A2b.
- **Pocket door: unchanged.** The steel pocket kit has a 63 cavity and takes a 950 × 2380 × 35 master-teak leaf with reeded glass over a fielded panel. The pocket runs y −6.5425..−7.5425 (end stud included). O1 is 899 clear between 15 teak liners, head 2.40, with a 60 old-teak architrave on the bedroom face.
  - P needs 1930 for O1 + pocket and is 3650 long, so the pocket still fits.
  - A narrower pocket was considered and rejected: the opening onto the landing is not limited by the thinner passage, and 899 keeps the A2b door and kit.
- **Notch fill** from the MZ-09 block's east face (x −3.469) to P is now 400 long. Its south face, inside O1, carries the walk-in switch SW-W and a socket. This is the only new wall face available for them, since P is a pocket at that point.
- **The east-run front lines up with the block's east face (x −3.469).** One straight line runs from the landing to the window wall.
- **D1 and door D: unchanged** (A2b rev 3).

## 4. Walk-in: wardrobe only (A3-2, A3-3)

Common to both runs:
- Plinth 100 (recessed 50); panels 22 (old teak edges); pale ash liner backs and boards.
- Shelf line 2.10: 22 board + 40 teak lip, with the hidden 2700 K strip on the back face of the lip facing the back panel, plus stile LEDs, as A2b.
- Bands 2.40–2.90, closed, full length (over the landing too; west band floor 2.42 for D1): two bypass sliding teak leaves per section, 2.404–2.815, then a 40 fascia and a 45 crown scribed to the ceiling.
- Both runs end against the south wall with a 22 end panel + 20 scribe.

**West run** (x −4.799..−4.219, 580), y −6.510 → −9.1125, 3 equal bays of 832 clear:

| Bay | Contents |
|---|---|
| WA | long hang, brass oval rail 1.98 (1.88 drop): lehengas, long kurtas, sarees on saree bars; bag shelf 2.10 |
| WB | double hang 1.98 / 1.03: shirts, blouses, tunics / trousers, skirts; shelf 2.10 |
| WC (new) | double hang 1.98 / 1.03 (second person / seasonal); shelf 2.10 |

**East run** (front x −3.469, 382 carcass + 12 screw-removable back + 6 to P), y −6.5425 → −9.1125, 3 bays of 821 clear:

| Bay | Contents |
|---|---|
| EA | 4 flush drawers 0.10–0.90, teak worktop 0.93 (valet tray), shelves 1.32 / 1.71 / 2.10. Stands in front of the pocket; its back is removable for track access (A2b detail) |
| EB | shoes on 6 levels 0.12–0.97 on brass heel rods (3 women's / 2 men's pairs per level), shelf 1.14, end-on short rail 1.98 (blouses / dupattas), shelf 2.10 |
| EC (new) | 2 deep drawers 0.10–0.50, open shelves 0.90 / 1.30 / 1.70 / 2.10 (folded sarees, knits) |

**Window end.**
- The passage simply ends at W2: 750 of clear floor in front of a 600 window.
- The west run's front is on W2's west jamb line (0 off) and the east run is 150 off the east jamb. No joinery is in front of the glass, the reveal or the blind.
- The A2b top-down / bottom-up linen blind stays, for privacy.
- **Optional:** a low teak bench 750 × 350 × 280 under the sill. It is drawn dashed and needs the client's choice.

**Removed from A2b:** the dressing table, stool, swing mirror, plant + pot, the S6 spur, S7 / S8 face lights, the WL option and the dressing circuit.

## 5. Bedroom: dressing positions (A3-1, A3-4)

| | **A: at FD1, facing the glass (chosen)** | B: north wall, opposite the bed foot | C: on P's bedroom face (rejected) |
|---|---|---|---|
| Where | 800 × 400 × 760 old-teak table, x 0.541..0.941, y −8.700..−7.900, in front of FD1's parked south half (sheer stacked behind it, 9 clear) | 900 × 400 table on the N wall x −1.70..−0.80, mirror over, bench removed, kalamkari moves | table against P beside the bed's W side |
| Daylight | from FD1, on the face (sitter faces E) | none direct (back to FD1, 3 m) | none |
| Clearance in use | table front → bed rails **750 ✓**; seated: stool back → bed rails **300 ✗ (< 600): E bedside route blocked while in use**; seat zone → E nightstand 41; table → FD1 way-out 52 (FD1 north half untouched) | tucked stool: route D → O1 **978 ✓**; seated: **route blocked ✗** (−228) | needs 1150 between P and the bed → E side 672 to the column / 722 to FD1 ✗, E nightstand hits the nib ✗ |
| Mirror | swing mirror 340 × 520 on the table + the full-length mirror on MZ-12, 1.0 m away | wall mirror on the N wall: **faces the bed** (vastu) | pocket zone: no fixings possible |
| Light / power | DL1 / DL2 ceiling spots (2 × 5 W, 2700 K, aimed 10° W onto the face) + 1 W mirror-top LED; twin 6/16 A + USB-C and the DL dimmer on the SE nib N face, fed in a teak skirting trunking from the E bedside point (no chase) | wall lights either side of the mirror and a socket at the table, all **surface-mounted** on a built-out teak frame / brass-capped trunking fed from the nearest existing point (no chases: the no-new-recess rule holds). Any chasing would be a deviation needing client approval and is not proposed | — |
| Bed | axis −1.250 (W 632 / E 1144 to the column) | can stay centred on the headboard wall (−1.165: W 718 / E 1108) | — |
| Verdict | **recommended** | alternative, only if the client prefers wall light, or a wider passage (800 / 850 then also work) | fails |

**Dressing table A details.**
- Old teak, 30 top with a brass inlay line, cusped 90 apron (underside 0.64) with 2 drawers and ring pulls, legs on brass sabots.
- Stool Ø400, seat 450 (190 thigh room), solid madder linen. The bedroom's print stays the kalamkari panel, so there are no two prints in one sightline.
- Swing mirror 340 × 520 arched, brass pivots at 1.10. When not in use it tilts face-down / face-to-glass so that it does not face the bed.
- No cane: cane stays only on the two master nightstands.

## 6. Lighting and power (A3-5) — all antique brass #c0a066, 2700 K, CRI ≥ 95, dimmable

- **Walk-in.** The batten (90 × 40 teak, 50 off both ends) moves 100 W onto the new passage axis x −3.844.
  - S1 at y −6.10 points straight down (landing). S2–S5 at −6.85 / −7.35 / −7.85 / −8.35 are aimed 20° (was 25°, the passage is narrower) alternately W / E onto the run fronts.
  - S6 at −8.85 points straight down at the W2 end.
  - C1 rebate wash, L1 / L2 lip + stile strips, L3 PIR toe-kick in EA: as A2b. All on SW-W (inside O1) plus the pocket-door contact.
- **Bedroom.** DL1 / DL2 and the mirror LED on the nib dimmer.
  - The bedside 2-way switches and sockets move 210 W with the bed. They are surface-fixed on the headboard panel (no chase).
  - **Beams and fan: unchanged.** The two reclaimed teak beams (150 × 190, soffit 2710, at x −2.04 / −0.04 = A2b bed axis −1.04 ± 1.00) and the fan (Ø1320, on x −1.04, y −7.55) stay exactly as built in A2b (scene/mods/v5_master.py, v8_master_walkin_a2.py, draw_a2b.py). No take-down, re-fixing or conduit. The bed axis −1.25 sits 210 W of them; re-setting the whole ceiling set on −1.25 (2 beams + fan) is possible but is extra work and cost and is not proposed.
  - B1–B4 brass spots go on the existing beams (wired along the beam tops); the earlier B5 is dropped.

## 7. Clearances (computed in `draw_a3.py`, `checks()`)

| Check | Rule | A3 | A2b |
|---|---|---|---|
| Passage clear (carcass fronts) | ≥ 750 (900 comfortable) | 750 | 950 |
| EA drawer at full travel → west run | stand beside | 400 | 600 |
| O1 clear (leaf stowed) | ≥ 800 | 899 | 899 |
| Landing depth W / E × width (to the 5 lime skim) | ≥ 850 | 893 / 925 × 1850 | 893 / 925 × 2050 |
| D1 arc → nearest corner of the west run / east run front | > 0 | 104 / 635 (geometric; as-built A2b measured 124 to the end panel) | 124 |
| W2 jambs → run fronts W / E | ≥ 0 | 0 / 150 | alcove |
| Bed W side → P (posts / rails) | ≥ 600 (700 comf.) | 632 / 678 | 639 / 685 |
| Bed E posts → MZ-12 / rails → E wall | ≥ 900 (FD1 route) | 1144 / 1240 | 937 / 1026 |
| Bed foot posts → full-length mirror | ≥ 800 | 1013 | 801 |
| Bench → N wall (D → O1 route) | ≥ 900 | 929 | 929 |
| Dressing table front → bed rails | ≥ 750 | 750 | — |
| Seated: stool back → bed rails (E bedside route) | ≥ 600 | **300: blocked while in use** | — |
| Bed axis → ceiling beam / fan axis | — | 210 W (beams + fan unchanged) | 0 |
| Seat zone → E nightstand / table → FD1 way-out | > 0 | 41 / 52 | — |
| W nightstand → P / E nightstand → SE nib | > 0 | 279 / 450 | 289 / 240 |
| W2 glass blocked | — | 0 % | 17–22 % |

## 8. Storage totals

| | A2b | A3 | Change |
|---|---|---|---|
| Hanging rail | 2.63 m | **4.49 m** (832 LH + 4 × 832 DH + 0.33 end-on) | +71 % |
| Long hang | 0.77 m | 0.83 m | +8 % |
| Drawers | 4 in the walk-in + 2 in the table | **6 in the walk-in** (4 EA + 2 EC) + 2 in the table | +2 in the walk-in |
| Shoes | 10–15 + mojari row | 12–18 (6 levels) + ≈ 3 on the optional bench | ≈ +20 % |
| Open shelf (board run, excl. drawers) | ≈ 5.3 m | ≈ 9.9 m | +85 % |
| Top band (net) | ≈ 1.42 m³ | ≈ 1.41 m³ | = |
| Walk-in floor | 7.05 m² | 6.35 m² | −0.70 |
| Bedroom floor | 13.87 m² | 14.60 m² | +0.73 |

## 9. Open for the client

1. The 750 passage. If it feels too tight, ask for 800 + 400 with dressing position B (bedroom 3.95 m).
2. The bed axis −1.25, 85 off the headboard-wall centre, or bed centred + position B.
3. The swing-mirror behaviour (tilt away from the bed) or vastu sign-off.
4. The optional W2 bench.
5. Accept the bed 210 W of the (unchanged) ceiling beams and fan, or pay for re-setting them on −1.25.
6. Accept that the east bedside is unreachable while someone sits at the dressing table (300 behind the stool).
