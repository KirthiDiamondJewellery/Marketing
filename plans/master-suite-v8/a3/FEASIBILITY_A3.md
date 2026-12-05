# Feasibility study: master suite, Option A3 (wardrobe-only walk-in, dressing table in the bedroom)

Apartment 13C · 5 December 2026 · Drawings: `master_suite_A3.pdf`, sheets A3-1 to A3-6 · Design: `DESIGN_A3.md` · Compared with A2b rev 3.
**Status: option study, rev A3-1 (review fixes, 5 Dec 2026). Not for construction until the site checks in §9 are done.**

## 1. For the client: can it be done, and what will it be like?

**Yes, it can be done.** Nothing structural is touched. The work is to:
- move the light partition wall between the bedroom and the walk-in 200 mm towards the walk-in;
- rebuild the wardrobe joinery inside the walk-in;
- add a dressing table, two small ceiling lights and a socket in the bedroom.

No plumbing changes, no new wall recesses, and no concrete is cut.

**What you get:**
- **A bedroom 4.00 m wide instead of 3.80 m (14.6 m², about 5 % larger).** Most of the gain is felt on the balcony side: north of the dressing table there is now 1.14 m between the bed and the column. Alongside the table (about 800 mm of the bed's length) the gap is 750 mm when the table is free, and only about 300 mm while someone is sitting at it.
- **A walk-in that is all wardrobe:** cupboards on both sides from the door to the window, and closed top cupboards to the ceiling all round. Storage goes up a lot: about 4.5 m of hanging rail instead of 2.6 m, 6 drawers in the walk-in instead of 4 (plus the 2 in the dressing table, as before), more shoe space, and nearly double the open shelving.
- **The walk-in window is completely clear.** No table or cupboard stands in front of it, so it lets in more light and is easier to open and clean.
- **A dressing table by the balcony door,** where you sit facing the daylight. It has two warm ceiling spots for the evening, a dimmer and a socket beside it, and the full-length mirror is 1 m away.

**What it costs you (in comfort, not money):**
- **The walk-in passage is 750 mm wide** (A2b was 950). That is enough for one person to dress and open drawers comfortably. Two people cannot pass each other inside, and it will feel snugger.
- **The bed shifts about 20 cm towards the walk-in wall** and is no longer exactly centred on the headboard wall. The headboard, the painted arch, the lamps and the bedside tables move with it, so the bed itself still looks centred within its own setting.
- **The dressing table's small mirror could reflect the bed.** We have detailed it to tilt away when not in use. Please confirm this is acceptable from a vastu point of view.
- **While someone sits at the dressing table, the way to the east side of the bed is blocked** (about 300 mm left behind the stool, where 600 is the minimum). The person sleeping on that side has to wait, or the sitter tucks the stool in. We cannot widen this without losing the 600 mm on the bed's west side.
- **The bed is no longer centred under the ceiling beams and the fan.** These stay exactly where they are (no ceiling work), so the bed sits 210 mm west of them.
- **The walk-in loses its daylit dressing alcove.**

**Price:** about the same as A2b, possibly slightly more, because there is more joinery and a new dressing table. It sits in the middle of the cost range (§7).
**Time:** about 7–9 weeks from approval to handover, mostly joinery workshop time. Site work is about 3–4 weeks.

**Our recommendation:** A3 is feasible and gives what you asked for: more storage and a bigger-feeling bedroom. Choose it if you are happy with a single-person walk-in. If 750 mm feels too narrow when we mark it out on the floor, the fallback is 800 mm. The bedroom then gains 150 mm instead of 200, and the dressing table has to go on the north wall (option B), which we do not prefer. Its wall lights and socket would then be surface-mounted in a teak frame or trunking (no chasing), which also needs your approval.

---

## 2. Structural

| Item | Assessment |
|---|---|
| Partition P (moved 200 W) | Non-structural lightweight stud wall: 100 total, 2 × 12.5 board on 75 studs + mineral wool, head track fixed to the slab soffit with deflection head. Built on the finished floor (tiles cut / patched where the old P line is lifted). No load from the slab is taken. |
| Pocket-door kit | Steel pocket frame (63 cavity) as A2b. Self-supporting within P. Leaf ≈ 35 kg on a top track rated ≥ 80 kg. |
| Notch fill MZ-09 → P (400 long) | Stud + board infill, bonded to the RCC face with resin anchors (no cutting, no chasing). Carries the SW-W switch + socket surface box (30 deep inside the stud zone). |
| RCC MZ-09 block, MZ-12 column, beams | **Not touched.** No anchors within 50 of the RCC edges; joinery fixes into the masonry / RCC with ≤ 8 mm plugs only (normal fixing, not a recess). |
| Joinery loads | Full-height runs ≈ 1.5 kN per bay (fully loaded), on the floor via plinths; wall fixings only for restraint. Top band shelves ≤ 0.5 kN/m. Within normal floor imposed load (2 kN/m²). |
| Ceiling | Walk-in batten + 6 spots on the existing ceiling. Bedroom: 2 spots DL1 / DL2 need a 70 cut-out in the false-ceiling / board, **or**, if the bedroom ceiling is bare RCC, surface brass can-lights (no coring). **The teak beams (150 × 190, soffit 2710, x −2.04 / −0.04) and the fan (Ø1320 on x −1.04) stay exactly as built in A2b: they are not taken down, moved or rewired.** Positions are from the v8 model and draw_a2b.py, to be confirmed on site. |

**Conclusion:** no structural engineer's design needed. A site engineer's check of the partition head fixing and of any RCC drilling (cover meter scan before drilling) is enough.

## 3. Services

**Electrical (new or changed points)** — all concealed in P / the notch fill / joinery, or in surface trunking, with **no wall chases or recesses**:

| Point | Where | Feed |
|---|---|---|
| SW-W (walk-in lighting, 2-gang) + 6/16 A socket | notch-fill south face inside O1 | from the existing A2b walk-in circuit, re-routed in P |
| Walk-in spots S1–S6 (7 W each), C1 wash, L1 / L2 strips, L3 PIR toe-kick | batten / joinery | 24 V drivers in the EA top band (ventilated) |
| Pocket-door contact (lights on / off) | P head | low voltage |
| DL1 / DL2 face spots (2 × 5 W) + mirror LED (1 W) | bedroom ceiling over the table / table top | dimmer on the SE nib |
| Twin 6/16 A + USB-C, DL dimmer | SE nib N face, 450 AFF | teak skirting trunking from the E bedside point (≈ 1.4 m) |
| Bedside 2-way switches + sockets | headboard panel, moved 210 W | surface-mounted on the headboard; existing points extended in the panel |
| Fan | **unchanged**: stays at its A2b point on x −1.04, y −7.55, between the two beams | no work. (Re-centring it on the new bed axis would be a 210 W move off the beam line in surface conduit across the ceiling; not proposed.) |
| Deleted | A2b S6 spur, S7 / S8 face lights, dressing circuit, WL option | made safe at the source |

Load: lighting adds well under 100 W, and there is no new power circuit. All work to the current wiring code, with RCD protection and a test certificate.

**Plumbing / HVAC:** none. The bedroom AC (if any) is unaffected. Keep the indoor unit clear of the shifted headboard — **check on site**.

## 4. Ergonomics (computed in `draw_a3.py`)

| Check | Norm / rule of thumb | A3 | Status |
|---|---|---|---|
| Walk-in passage (between carcass fronts) | 750 min single-user; 900 comfortable; 1100+ two people | 750 | **PASS (min)**; below comfort |
| Standing beside an open drawer (EA at full travel → W run) | ≥ 400 | 400 | PASS (min) |
| Pocket door O1 clear | ≥ 800 | 899 | PASS |
| Landing in front of D1 / O1 (to the 5 lime skim) | ≥ 850 deep | 893 / 925 × 1850 | PASS (same depths as A2b; only the width changes) |
| D1 swing clear of the joinery (nearest corner of the west run / east run front) | > 0 | 104 / 635 (geometric; A2b as-built 124) | PASS (tight: re-measure on site) |
| Hanging-rail height (long / double) | 1.70–1.90 long; 1.0 + 1.9 double | 1.98 (1.88 drop) / 1.98 + 1.03 | PASS |
| Reach to the 2.10 shelf | ≤ 1.90 without a step | 2.10 + band to 2.815 | step stool needed (as A2b; folding teak step in EA) |
| Bed side W (posts / rails → P) | ≥ 600 min, 700 comfortable | 632 / 678 | **PASS (min)**; below comfort |
| Bed side E (posts → MZ-12 / rails → E wall) | ≥ 900 (route to FD1) | 1144 / 1240 | PASS |
| Bed foot → bench / full-length mirror | ≥ 800 | 929 (bench → N wall) / 1013 | PASS |
| Route D → O1 (across the bed foot) | ≥ 900 | 929 | PASS |
| Dressing table: table front to the bed rails | ≥ 750 | 750 | PASS (min) |
| Dressing table in use: stool back to the bed rails (route to the E bedside) | ≥ 600 | 300 | **BELOW MIN while seated**: the E bedside route is blocked while the table is in use (stated cost, client to accept) |
| Dressing seat height / knee room | 450 seat, ≥ 180 thigh | 450 / 190 | PASS |
| Table → FD1 way-out half | not blocked | 52 clear; table in front of the fixed half only | PASS |
| Seat zone → E nightstand | > 0 | 41 | PASS (tight) |
| W2 window access | reachable | 750 clear floor, 0 % blocked | PASS |
| **Alternative B (N wall), seated** | route D → O1 ≥ 900 | blocked (−228) | **FAIL**: reason B is not recommended |
| **Alternative C (P face)** | bed E ≥ 900 | 672 / 722, nightstand clash with nib | **FAIL**: rejected |

One item is below the minimum, and only while the table is in use: 300 behind the seated user, against 600, so the east bedside is unreachable until the sitter tucks in. It cannot be fixed by moving the table or stool (the table back is already 9 from the FD1 sheer, and moving the bed west breaks the 600 on the west side). Three items are at the minimum (passage 750, bed W side 632, table front 750), and there is one tight gap (41 to the nightstand).

## 5. Storage quantities

| | A2b rev 3 | A3 |
|---|---|---|
| Hanging rail | 2.63 m | **4.49 m** |
| of which long hang | 0.77 m | 0.83 m |
| Drawers | 4 in the walk-in + 2 in the table | **6 in the walk-in** (4 EA + 2 EC) + 2 in the table |
| Shoes | 10–15 pairs + mojari row | 12–18 pairs (+ ≈ 3 on the optional W2 bench) |
| Open shelving (board run) | ≈ 5.3 m | ≈ 9.9 m |
| Top band to the ceiling (net) | ≈ 1.42 m³ | ≈ 1.41 m³ |
| Walk-in floor | 7.05 m² | 6.35 m² |
| Bedroom floor | 13.87 m² | **14.60 m²** |

All storage runs to the ceiling (client rule).

## 6. Daylight and ventilation

- **Walk-in, W2 (600 × 2100, sill 300).** 0 % of the glass is blocked (A2b alcove: 17–22 %). Light falls straight down the 750 passage; the pale ash interiors help.
  - **Opening:** an *inward* opening sash would hit the runs (only 750 free). Confirm W2 is a slider or outward casement, or re-hang it (**site check**).
  - **Ventilation:** W2 + the door undercut / pocket gap. Keep a 10 mm shadow gap at the top band crown, or vent grilles in the band doors, so clothes do not get musty. Ventilated plinths are recommended (monsoon humidity).
- **Bedroom.** FD1 is unchanged. The dressing table stands in front of the fixed south half only, so the opening half (way out) stays clear and the sheer stacks behind the table.
  - The sitter faces east into the daylight, which is ideal for make-up.
  - The bedroom feels larger mainly because the floor beside FD1 is wider.

## 7. Buildability

**Sequence:**
1. Survey and site checks (§9).
2. Strip the A2b-stage joinery / old partition if already built; protect the floor.
3. Set out P at x −3.069..−2.969. **Mark the 750 passage on the floor and let the client stand in it before anything is fixed.**
4. Fix the P tracks and pocket kit; first-fix electrics in P / the notch; board P; tape and paint.
5. Floor make-good along the old P line.
6. Ceiling work: walk-in batten, DL1 / DL2 cut-outs. The bedroom beams and fan are not touched.
7. Install the joinery: plinths, carcasses, bands, sliders; then the pocket leaf.
8. Second-fix electrics, drivers, PIR; test.
9. Dressing table, stool, mirror, soft furnishings; bed / headboard re-set on the axis −1.25.
10. Snag.

**Trades:** drywall / partition fitter; electrician; carpenter / joinery workshop (teak + ash); painter; tiler (floor patch); upholsterer (stool cushion); brass hardware supplier.

**Rough lead times:**
- Pocket kit + brass hardware: 1–2 weeks.
- Joinery (both runs, bands, dressing table): 6–8 weeks in the workshop.
- Site: P + electrics ≈ 1 week, joinery install ≈ 1–1.5 weeks, finishing / snag ≈ 1 week.
- **Total ≈ 7–9 weeks** from drawing approval, overlapping workshop time with the site prep.

## 8. Relative cost band

| Element | vs A2b |
|---|---|
| Partition + pocket kit | same (moved, same length) |
| Wardrobe joinery | **higher**: +1 hanging bay each side, +EC drawer / shelf bay |
| Dressing table + stool + mirror | similar (moved from the walk-in into the bedroom; new design) |
| Electrics | slightly lower in the walk-in (S7 / S8 / spur deleted), slightly higher in the bedroom (DL1 / DL2, nib socket). No fan or beam work |
| Structure / plumbing | none |

**Overall band: MEDIUM.** About the same as A2b, possibly slightly above it, driven by the extra joinery.

## 9. Risks and site checks (must be done before construction)

1. **Bedroom ceiling beams and fan as built.** Taken from the v8 model (beams N–S at x −2.04 / −0.04, 150 × 190, soffit 2710; fan on x −1.04), not surveyed. A3 leaves them untouched; confirm that DL1 / DL2 at x 0.62 are clear of the east beam (660 apart on plan).
2. **W2 sash type / swing.** It must not open inward into the 750 passage.
3. **The distribution board / switch SW-D at door D** (taken from the model) must be clear of the re-set bedside wiring.
4. **The as-built pocket gap and the D1 stop.** The D1 arc clears the nearest (back) corner of the west run by 104 geometrically (A2b as-built measured 124 to the end panel). The west run does not move in A3, so this is unchanged, but re-measure after the joinery is installed.
5. **Full-scale floor mock-up of the 750 passage with the client.** If rejected, go to 800 + dressing position B (bedroom 3.95 m). B's wall lights and socket must then be surface-mounted (teak frame / trunking): chasing the existing 100 partition would break the no-new-recess rule, so it is not offered.
5a. **Mock up the dressing corner too:** a chair at the table and the client walking to the east bedside, to accept the 300 seated gap.
6. **Vastu sign-off** on the swing mirror (it can reflect the bed) and on the bed axis off-centre by 85 mm.
7. **AC indoor unit / curtain track positions** relative to the shifted bed and the dressing table.
8. **Floor finish under the old partition line.** Spare matching tiles or a planned threshold strip.
9. **Humidity in a closed full-height walk-in.** Provide vents as in §6.
10. **Tight gap of 41 mm** between the dressing seat zone and the E nightstand. Use a stool, not a chair with arms.

## 10. Verdict

**FEASIBLE, with conditions.** A3 meets the request: the walk-in is wardrobe only, the passage is thinner (750), the bedroom is bigger (+200 mm, 14.60 m²) and the dressing table is in the bedroom. It keeps every standing decision:
- route bedroom → walk-in → ensuite through D1;
- no new recesses;
- storage to the ceiling;
- teak and antique brass, 2700 K;
- king bed;
- cane only on the master nightstands.

The conditions are the site checks above, especially the floor mock-up of the 750 passage and the ceiling-beam / fan survey. If the client rejects 750 in the mock-up, the fallback is 800 + dressing position B (feasible, but the route D → O1 is blocked while someone is sitting at the table, and B's lights and socket have to be surface-mounted, not chased). In A3 itself the east bedside route is blocked while the table is in use (300 behind the stool); this is a stated cost for the client to accept.
