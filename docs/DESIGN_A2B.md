# Apartment 13C: master walk-in, Option A2b ("lights on top, wardrobe on both sides, dressing table at the end, mirror in the room")

Date: 2026-12-04. Author: project architect. Status: feasibility plus design, built and checked in the model. Not for construction until the site checks in section 12 are done. This supersedes DESIGN_A2.md, which is kept as the record of A2.

**Client request (4 Dec):** "In A2 can we put the lights on top and have wardrobe on either side with it just not being there at the end for a small dressing table, we can add a full length mirror in the room instead of it being inside the walk in".

## Client summary (plain English)

- **Wardrobes on both sides of the walk-in.**
  - The west side stays full depth (580) and holds the long hanging (sarees, lehengas) and the double hanging.
  - A new, shallower 400 run on the east side, against the new partition, holds four drawers, a teak worktop and open shelves, plus a shoe section with a short rail.
  - Both sides have closed cupboards from 2.40 m up to the ceiling.
- **The end by the window is left open for a small dressing table.**
  - Both wardrobe runs stop 1.0 m before the south wall.
  - That last metre becomes a dressing alcove: a 950 × 450 teak dressing table sitting right under the window W2, so daylight falls on your face.
  - It has a swing mirror on the table and an upholstered stool that slides under it.
  - The overhead cupboards still bridge over the alcove, so you lose no top storage.
- **Lights on top.**
  - A teak batten runs down the middle of the ceiling with four antique-brass spotlights (warm 2700 K).
  - The last spotlight sits over the dressing table and is angled slightly towards the person sitting there.
  - Soft hidden strip lights sit inside the wardrobes.
  - All wall lamps and lanterns are removed from the walk-in.
- **The full-length arched mirror moves into the bedroom.**
  - It goes on the bedroom side of the new wall, beside the bed on the west, facing the balcony door FD1, so you see yourself in daylight.
  - It sits on the solid part of the wall, clear of the pocket door.
- **What it costs in space.**
  - The bedroom is 0.25 m narrower than in A2: 3.80 m instead of 4.05 m usable width east of the partition.
  - Measured on the real bed (2.17 m wide over the posts), you get 0.72 m beside the bed on the mirror side and 0.90 m on the balcony side, which is the walking route.
  - The passage is 0.95 m (A2: 1.00).
- **Other changes that come with it.**
  - The cane is removed everywhere in the suite joinery: the headboard panel becomes olive linen and the bedside drawer fronts become teak.
  - The block-print textile moves to the north wall, where door D no longer hits it.
  - The corner plant moves into the dressing alcove beside the window.
- **Overall, you gain storage:**
  - more hanging (2.63 m against 2.50 m in A2);
  - about 50 % more closed top storage;
  - a dedicated shoe section.

---

## 1. Fixed conditions (unchanged from DESIGN_A2.md §1)

| Item | Coordinates (scene m) |
|---|---|
| Master south / north wall faces | y −9.1125 / −5.4625 |
| Walk-in west wall face (scene probe, shaft and bath wall) | x −4.819 |
| NW RCC block (MZ-09) | x −5.019..−3.469, south face y −5.6125 |
| W2 | x −4.219..−3.619, sill 0.30, head 2.40 |
| D1 (bath), rehung to open OUT | y −6.4125..−5.6125, parks on the block |
| East wall / column / SE nib | x 1.031 / 0.981 (y −6.95..−5.46) / x 0.64..1.031, y ≤ −9.0125 |
| Door D (entry) | x 0.101..0.977 on the north wall |
| Ceiling | 2.90 (probe 2.903). Head datum 2.40 |
| King bed (as built, measured) | 2.174 over the posts × 2.206, headboard to the south |

## 2. The decision: variants tested

The second run has to live on the partition side, so the partition P moves east. The bedroom width is the price. Every variant keeps:

- the west run at 580;
- the west front at x −4.219, which is W2's west jamb, so the table sits under the window.

| Variant | West | Passage | East run | P | P faces (x) | Bedroom | Bed sides W / E | Nightstand gaps | Result |
|---|---|---|---|---|---|---|---|---|---|
| V0 | 580 | 900 | 580 | 150 | −2.739 / −2.589 | 3.62 | 0.72 / 0.72 | E nightstand overlaps the SE nib by 21 | **fails** (E side < 0.90 route, nib clash) |
| V1 | 580 | 900 | 400 | 150 | −2.919 / −2.769 | 3.80 | 0.813 / 0.813 | E→nib 69 | passage at the 0.90 minimum; 150 stud wasted |
| V2 | 580 | 950 | 400 | 150 | −2.869 / −2.719 | 3.75 | 0.788 / 0.788 | E→nib 44 | **fails** E route (0.79 < 0.90) |
| V3c | 580 | 950 | 400 | 100 | −2.869 / −2.769 | 3.80 | 0.813 / 0.813 (bed centred) | — | **fails** E route (0.81 < 0.90) |
| **V3 (chosen)** | 580 | **950** | **400** | **100** | **−2.869 / −2.769** | **3.80 (13.87 m²)** | **0.72 / 0.90** (axis −0.96) | W→P 369, E→nib 160 | **all rules met** |
| V4 | 580 | 950 | 350 | 100 | — | 3.85 | 0.838 sym. | — | 350 too shallow for drawers or shoes |
| A2 (reference) | 580 | 1000 | — | 150 | −3.219 / −3.069 | 4.05 | 0.962 / 0.964 (bed drawn 2.04) | — | one side only |

**Why V3.**
- **The east side is the real walking route** (door D → foot of the bed → FD1), so it must be at least 0.90. With a 2.174 bed in a 3.80 room, that leaves 0.72 on the west side. The west side is a dead-end aisle used only to get into bed and to use the mirror, and 0.60 is enough there.
- **The 100 partition is what makes 0.95 + 0.40 possible.**
  - It is a 75 stud, or a pocket cassette with a 54 slot, plus 12.5 board each side.
  - Going from 150 to 100 recovers the 50 that V2 lacked.
- **Requirement not met:** the client also wanted "the bed sides about the same". That cannot be done with the ≥0.90 route:
  - 3.80 − 2.174 = 1.626, so the most a symmetric layout gives is 0.813 per side.
  - Getting to 0.90 on the route side means 0.72 on the other.
- **Only two ways to restore symmetry:**
  - a narrower bed (a 1.98 frame gives 0.91 / 0.91);
  - giving up the east run (back to A2).

## 3. Architecture (new work)

- **Partition P.**
  - x −2.869..−2.769, 100 thick, full height to 2.90.
  - Solid south of the pocket end stud (y −9.1125..−7.5425).
  - Pocket y −7.5425..−6.5425, made of 23 skins each side.
- **Opening O1.**
  - y −6.5425..−5.6125. With 15 teak liners it gives **899 clear**, head 2.40.
  - The pocket door is 950 × 2380 teak: reeded glass over a **solid teak fielded lower panel**. **No cane.**
- **Notch fill:** from the RCC block face (x −3.469) to P on the block line. Lime skim 5.
- **D1** stays rehung to open OUT and parks on the block (A2 detail).
- **The east run fixes only to:**
  - the floor;
  - a batten in the band;
  - P's solid zone south of the pocket.

  It stands 6 mm off P on its own 12 mm back. Nothing is screwed into the pocket skins.

## 4. Storage runs, bay by bay

All levels are above finished floor:
- plinth 100, recessed 50;
- panels 22;
- common shelf line 2.10, with a 25 teak lip that hides the strip;
- band 2.40–2.90.

**West run** (x −4.799..−4.219, 580, on battens): from y −6.510 to −8.1125.

| Bay | y | Width | Contents |
|---|---|---|---|
| WA | −6.532..−7.300 | 768 | Long hang. Brass oval rail at 1.98 (1.858 drop): sarees, lehengas, covers. Jutti row on the base. Bag shelf at 2.10 (one structured leather bag). |
| WB | −7.322..−8.0905 | 768 | Double hang. Rails at 1.98 and 1.03: shirts, kurtas, blouses. Shelf at 2.10 (lidded canvas box). |

**East run** (x −3.269..−2.875, 400 deep, own back): from y −6.5425 (O1's south jamb line) to −8.1125.

| Bay | y | Width | Contents |
|---|---|---|---|
| EA | −6.5645..−7.300 | 736 | 4 flush drawers: 125–385, 388–648, 651–789, 792–927. Recessed brass pulls, so nothing snags in the 950 passage. Teak worktop 930–960 (valet tray, scarf, brass bowl). Open shelves at 1.32, 1.71 and 2.10 (knit stacks, a brass-bound teak box). |
| EB | −7.322..−8.0905 | 768 | Shoes on 5 levels (base 0.122, then 0.29, 0.46, 0.63, 0.80), each with a brass heel rod. Shelf at 1.00 (folded dupattas in the clash colours). End-on short-hang rail at 1.98, about 0.33 long (5 blouses facing the passage). Shelf at 2.10. |

**Top bands.**
- Closed cupboards 2.40–2.90 on both sides.
- Each band runs the **full length**, from the block line (y −5.6175) to the south wall: over D1 / O1, the runs and the dressing alcove.
- 4 sections × 2 doors per side = 16 doors.
- Brass knobs, 45 crown scribed to the ceiling.

The sides end in plain end panels at y −8.1125 and run down to teak skirting in the alcove.

## 5. Dressing alcove (the end 1.000 m: y −9.1125..−8.1125)

- **Dressing table.**
  - Old teak, 950 × 450 × 760, x −4.219..−3.269 (its ends line up with both run fronts), y −9.0975..−8.6475, 15 off the wall so it clears the skirting.
  - 30 top with a softened nose; 110 apron with 2 drawers and brass knobs; 620 knee clearance.
  - Tapered legs on antique-brass sabots.
  - Styling: a brass tray with 2 amber bottles, and an indigo-glazed lidded pot.
- **Swing mirror.**
  - 324 × 480 arched glass in a teak frame on turned posts (x −3.906..−3.582) with brass pivots, tilted 8°.
  - Glass z 0.816..1.299.
  - It is the only thing in front of W2: table plus mirror block 0.29 m² of the 1.26 m² of glass (23 %).
- **Stool.**
  - 440 × 320, seat 0.46.
  - Madder block-print cushion (the walk-in's one print accent).
  - Tucks 148 under the apron.
- **W2.** Ivory linen roman blind on a teak cassette at 2.42–2.475, shown raised.
- **Plant.** Moved here from the bedroom's SE corner (it clashed with the nib and the south wall). It stands in the west recess at (−4.555, −8.829), beside the daylight.
- **Space around the table.** The table front to the run ends is 0.535: the stool and the sitter fit in the alcove and the 950 passage is not obstructed.

## 6. Bedroom: full-length mirror and knock-on moves

- **Mirror.**
  - Arched full-length mirror: frame 560 × 1905, glass 470 × 1815, Master teak, 28 proud.
  - On the **bedroom face of P**, y −8.18..−7.62, z 0.155..2.06.
  - Wholly in P's solid zone, south of the pocket end stud at −7.5425, so no fixings go into the pocket.
  - It faces FD1, so the user stands in frontal daylight.
  - It sits in the dead-end west bedside aisle: no route and no door swing. Gap to the W nightstand is 461.
  - **Alternative position:** the north wall, west of door D by O1. The client should choose if vastu advice prefers a mirror that does not face the bed side. The chosen position does not reflect the bed from the pillow.
- **Bed axis.**
  - x −0.96 (wall-fix −0.90; A2 −1.02).
  - The bed set, beams, fan, lights, rug and bench follow it.
  - The headboard panel spans the axis ± 1.435.
- **Cane removed.**
  - The headboard panel's cane insets become olive linen (`seat_linen_5f6b3e`, the bench's colour repeated).
  - The nightstands' cane drawer panels become their own teak.
  - A scan of the whole suite and walk-in finds no cane, wicker, rattan or straw.
- **Textile.** The block-print textile moves from the column face, where door D's parked leaf hit it, to the north wall at x −2.27..−1.65, z 1.11..1.93.

## 7. Lighting schedule ("lights on top"; all 2700 K, CRI ≥ 95, dimmable, antique brass only)

| Tag | Fitting | Position | W | Control |
|---|---|---|---|---|
| Batten | Reclaimed teak 120 × 50 (the bedroom beams' timber), carries the wiring | Passage axis x −3.744, block skim → south wall, underside 2.853 | — | — |
| S1–S3 | Brass cylinder spot Ø62, 40° beam, straight down | y −6.06 (landing), −6.90, −7.70 | 3 × 7 | Door switch, dimmer |
| S4 | Same, **tilted 15° back** towards the sitter's face | y −8.82 (over the dressing table) | 7 | Own dimmer |
| L1 | Hidden strip behind the 25 lip under the 2.10 shelf, WA + WB | West front | 2 × 8 | Door contact |
| L2 | Hidden strips: EA under 2.10 / 1.71 / 1.32, EB under 2.10 / 1.00 | East front | 5 × 3–5 | Door contact |
| L3 | Night route: EA toe-kick strip, PIR, 5 % | East plinth | 3 | PIR |
| — | **Removed:** both passage wall sconces, both L3 lanterns of A2, any lamp in the walk-in | — | — | — |

The band doors, swung open, reach 2.834 at the top edge, so they clear the batten by 16. The spots hang to 2.683.

## 8. Clearances (measured on the built model, `checks()` in the mod)

| Check | Rule | A2b | A2 |
|---|---|---|---|
| Passage clear at z 0.11 / 1.00 / 1.80 (ray cast, y −6.62..−8.05) | ≥ 0.90 | 0.950 / 0.950 / 0.950 | 1.000 |
| O1 clear (pocket leaf stowed) | ≥ 0.80 | 0.899 | 0.900 |
| Landing depth W / E × width | ≥ 0.85 | 0.893 / 0.925 × 2.05 | 0.898 × 1.70 |
| Alcove depth / table front → run ends | — | 1.000 / 0.535 | — |
| Bed W side → P (dead-end aisle) | ≥ 0.60 | 0.719 | 1.029 (drawing) |
| Bed E side → E wall (FD1 route) | ≥ 0.90 | 0.907 (to the sheer curtain face 0.829, soft) | 1.031 |
| Bench → north wall (D → O1 route) | ≥ 0.90 | 0.929 | 0.936 |
| Nightstand W → P / nightstand E → SE nib | > 0 | 0.369 / 0.160 | 0.609 / — |
| Mirror ↔ nightstand W (y gap) | > 0 | 0.461 | — |
| D1 arc → west run start / D1 leaf top → band | > 0 | 0.098 / 0.025 | 0.098 |
| Band door (open) → batten | > 0 | 0.016 | — |
| Door D swing clear of bed, bench, textile | clear | yes | yes |
| W2 glass blocked | — | 23 % (table + swing mirror) | seat cushion only |
| Collisions (triangle BVH, 1.5 mm tolerance), floating, wall / P penetration | none | none | — |

## 9. Storage totals vs A2

| | A2 | A2b | Change |
|---|---|---|---|
| Hanging rail | 2.50 m (0.90 LH + 2 × 0.80 DH) | 2.63 m (0.768 LH + 2 × 0.768 DH + 0.33 end-on) | +5 % |
| Long hang (sarees) | 0.90 | 0.768 | −15 % (more height: 1.858 drop) |
| Drawers | 6 (B1 4 + 2 seat) | 6 (EA 4 + 2 in the dressing table) | = |
| Shoes | ≈ 20 pairs (2 drawers + seat) | ≈ 20 pairs (EB 5 levels × 4) + jutti row ≈ 9 | ≈ +45 % |
| Open shelf (front length) | 4.14 m × 560 | 1.54 m × 580 (W) + 2.94 m × 400 (E, incl. worktop) | similar length, shallower |
| Top band (net) | ≈ 0.87 m³ | ≈ 0.87 (W) + 0.59 (E) = 1.46 m³ | +68 % |
| Window seat | yes | no (replaced by the dressing table) | — |

## 10. Comparison and deviations

- **Gains:**
  - storage on both sides;
  - a real dressing place on the daylight;
  - lights on top;
  - mirror in the room;
  - more hanging, shoes and closed storage.
- **Costs:**
  - The bedroom is 3.80 instead of 4.05 wide.
  - The bed sides are uneven (0.72 / 0.90, because the measured bed is 2.174 over its posts).
  - The passage is 0.95 instead of 1.00.
  - The window seat is gone.
  - The FD1 sheer curtain face is 0.83 from the bed, but the curtain is soft and pushes back.
  - W2 is 23 % covered.
  - The band doors clear the batten by only 16 mm.

## 11. Taste and consistency pre-check

- **Materials and finishes.**
  - Antique brass only (rails, rods, pulls, knobs, sabots, pivots, spots), all 2700 K.
  - No visible LED tape.
  - All storage runs to the ceiling.
  - Teak skirting throughout.
- **Colours.**
  - Hero colours: old teak, olive linen, madder, against an indigo / dark-teal clash.
  - Prints only as accents: the stool cushion, the dhurrie runner and the north-wall textile.
- **Restrictions.**
  - **No cane, wicker, rattan or straw** in the suite joinery or the walk-in, including the pocket door, headboard and nightstands.
  - At most 2 of any decor piece.
  - The king bed stays.

## 12. Implementation notes and site checks

- **Model and test.**
  - `mods/v8_master_walkin_a2.py` builds A2b. Run it after v8_wallfix.
  - It is idempotent: a second `apply()` gives identical objects (49), the same bed x and the same checks.
  - It logs to `mods/v8_master_walkin_a2.json`.
  - It was test-applied on a fresh load of `out/v8_wallfix_test.blend`, not saved.
- **Site checks.**
  - Confirm the bath-wall face (scene −4.819 against plan 120 cavity line −4.919).
  - Confirm the ceiling has no beam below 2.40 along the batten line.
  - Confirm the floor is level for the freestanding east run.
  - Confirm vastu acceptance of the bedroom mirror position.
- **Drawings.**
  - `sheet_a2b_plan.png`: plan 1:25 plus RCP 1:40.
  - `sheet_a2b_elev.png`: elevations W and E at 1:30, alcove section S at 1:30, bay and lighting schedules.
  - `walkin_wardrobe_A2b.pdf`: both sheets.

## 13. Verdict

**FEASIBLE: V3 recommended.**
- Wardrobes on both sides: west 580, east 400.
- A 950 passage under four brass spots on a teak batten.
- A 1.0 m dressing alcove with a teak dressing table on W2's daylight.
- The arched full-length mirror in the bedroom on P's solid zone.

Every walkway is ≥ 0.90. The one requirement not met is bed sides "about the same": 0.72 / 0.90, forced by the 2.174 bed and the ≥0.90 FD1 route.
