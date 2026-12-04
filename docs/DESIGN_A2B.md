# Apartment 13C: master walk-in, Option A2b rev 3 ("lights on top, wardrobe on both sides, dressing table at the end, mirror in the room")

Date: 2026-12-04 (rev 3, same day: second review, feasibility + taste + consistency fixes). Author: project architect. Status: feasibility plus design, built and checked in the model. Not for construction until the site checks in section 12 are done. This supersedes DESIGN_A2.md (kept as the record of A2). Rev 2 of this document is kept at `v8/wardrobe/a2/rev3/DESIGN_A2B_rev2_backup.md`.

**Client request (4 Dec):** "In A2 can we put the lights on top and have wardrobe on either side with it just not being there at the end for a small dressing table, we can add a full length mirror in the room instead of it being inside the walk in".

## Client summary (plain English)

- **Wardrobes on both sides of the walk-in.**
  - West side, full depth (580): long hanging (sarees, lehengas, long kurtas) and double hanging (shirts and blouses over trousers and skirts).
  - East side, a shallower 400 run on the new partition: four drawers, a teak worktop and open shelves, then shoes with a short rail.
  - Both sides have cupboards from 2.40 m to the ceiling, the full length. **Their doors now slide** (nothing swings into the lights).
  - The cupboards read as an old-teak frame around pale ash-coloured interiors, so the walk-in is no longer one brown tone.
- **The end by the window is left open for a small dressing table.**
  - Both runs stop 1.0 m before the south wall. A 950 × 450 teak dressing table sits centred on the window W2.
  - A small arched swing mirror on the table, an upholstered stool that tucks fully under.
  - A top-down / bottom-up linen blind in the window reveal screens the glass below the table and leaves the daylight at face height.
- **Lights on top — only on top.**
  - A slim teak batten down the ceiling carries antique-brass spotlights: one straight down at the entrance, four angled onto the wardrobe fronts, one over the table.
  - **Two more small spots on the ceiling over the front of the table light your face** at night. The wall lights beside the window are now only an option.
  - Hidden warm strips light the inside of each bay; you see the glow, not the strip.
- **The full-length mirror is in the bedroom**, on the column beside the balcony door: old teak with a thin brass edge, 480 × 1800, turned slightly towards the entrance door so that from the walk-in opening and from the pillows it shows the door and the north wall, not the bed.
- **What it costs.** Bedroom 3.80 m wide (A2: 4.05). Bed axis x −1.04, centred on the solid headboard wall; option (a), the bed on the beam / fan axis, is rendered side by side for you to choose.
- **Also changed.** No cane anywhere near the suite (the balcony chair now has a teak slatted back). Fan light dimmed and warm. A lighter-leaved plant in an indigo pot. Entry door D now stops on a small brass stop so its handle no longer hits the column.

---

## 1. Fixed conditions (unchanged from DESIGN_A2.md §1)

| Item | Coordinates (scene m) |
|---|---|
| Master south / north wall faces | y −9.1125 / −5.4625 |
| Walk-in west wall face (scene probe) | x −4.819 |
| NW RCC block (MZ-09) | x −5.019..−3.469, south face y −5.6125 (5 mm lime skim to −5.6175, stopped at D1's frame / architrave) |
| W2 | x −4.219..−3.619 (axis −3.919), sill 0.30, head 2.40 |
| D1 (bath), opens OUT into the landing | y −6.4125..−5.6125 |
| East wall / column MZ-12 / SE nib | x 1.031 / 0.981 (y −6.95..−5.46) / x 0.64..1.031, y ≤ −9.0125 |
| FD1 (sliding) | east wall, y −8.9625..−6.9625; the north half (y −7.848..−6.963) is the way out |
| Door D (entry) | x 0.101..0.977 on the north wall; arc to y −6.339; parks at 84° on a brass stop (rev 3) |
| Ceiling | 2.90 (probe 2.903). Head datum 2.40 |
| King bed (as built, measured) | 2.174 over the foot posts; frame / head rail 2.04; length 2.206, headboard to the south |

## 2. The decision: variants tested (unchanged from rev 2) and the bed axis

The east run lives on the partition side, so P moves east and the bedroom narrows. Every variant keeps the west run at 580 with its front at x −4.219.

| Variant | Passage | East run | P | Bedroom | Bed axis | Bed sides W / E (posts) | Result |
|---|---|---|---|---|---|---|---|
| V0 | 900 | 580 | 150 | 3.62 | centred | 0.72 / 0.72 | fails (E nightstand on the SE nib) |
| V1 | 900 | 400 | 150 | 3.80 | centred | 0.813 / 0.813 | passage at the minimum; 150 stud wasted |
| V3a = option (a) | 950 | 400 | 100 | 3.80 | −0.869 (beam / fan axis) | 0.813 / 0.813 | route past the bed foot 0.81 for ~0.55 m |
| **V3 (chosen)** | **950** | **400** | **100** | **3.80 (13.87 m²)** | **−1.04** | **0.639 / 0.987** (frame rails 0.685 / 1.026) | all rules met |

**Why −1.04: the headboard-wall argument (now on sheet A2b-1).** The bed's head is on the south wall, and the solid part of that wall runs from P's bedroom face (x −2.769) to the SE nib (x 0.64): its centre is **−1.065**. The bed at −1.04 is centred (25 mm off) on the wall it stands against, with its headboard panel and nightstands symmetric on that wall. The room's centre −0.869 (P → east wall, used by the beams and the fan) sits 171 east because the room continues past the nib to the column. **Option (a)** puts the bed on the beam / fan axis −0.869: it is rendered as `06b` and shown side by side with the base as `06c_bed_axis_base_vs_option_a.jpg`. In (a) the route past the bed foot to FD1 drops to ~0.81 and the bed foot to the mirror to ~0.63, so it is offered, not drawn.

## 3. Architecture (new work)

- **Partition P.** x −2.869..−2.769, 100 thick, full height. **Rev 3 pocket:** a proprietary **steel pocket frame** with 12.5 board + 6 ply skins each side (18.5) → **63 mm cavity** for a **35 mm leaf** (14 clear each side; rev 2 had a 44 leaf in a 54 cavity, 5 mm a side, not buildable). Solid south of the pocket end stud (y −9.1125..−7.5425); pocket y −7.5425..−6.5425.
- **Opening O1.** y −6.5425..−5.6125, 15 teak liners → **899 clear**, head 2.40.
- **Pocket leaf (rev 3).** 950 × 2380 × **35**, in the **master (old) teak** of the bedroom doors (was the walk-in teak). **Neutral reeded glass** above the lock rail (clear, IOR 1.5, roughness 0.05, 8 mm reeds, faint green edge), a **solid fielded teak** lower panel (no cane), **antique-brass pull trays 150 × 40 × 12 deep** on both faces + an edge pull.
- **EA back is screw-removable** (the run stands 6 off P on its own back): access to the pocket track without opening P. The east run is fixed to the floor, the band and P's solid zone only.
- **Notch fill** from the RCC block face to P on the block line; 5 mm lime skim.
- **D1** (unchanged from rev 2): opens out, 15 jamb packer, flush pulls, parks at 84° on a brass wall stop (x −4.12, z 0.12), concealed closer; no overlap with MZ-09 or the skim; arc 0.124 clear of the west run.
- **Door D (entry, rev 3).** Parked at 90° its outside lever sat **25 mm inside column MZ-12**. An **antique-brass skirting door stop on the column face at y −6.20, z 0.10** (rose + stem + rubber buffer, 87 projection) now parks the leaf at **84°**. Measured: lever max x 0.956 vs the column face 0.981 (**25 clear**); leaf tip (0.880, −6.298), **142 north of the mirror's north edge**.

## 4. Storage runs, bay by bay

Plinth 100 (recessed 50), panels 22, shelf line 2.10, band 2.40–2.90.

**Rev 3 colour split.** Carcass fronts, panels' front edges, lips, nosings, band doors and crown: **old teak** (grain now at real scale: the UV → mapping link was missing in rev 2, so the texture sampled one flat colour; now 1.20 m along the grain / 0.55 across, value range 0.90–1.12, value ×1.0). Backs, shelf boards and base boards: a **pale ash liner (#E6DCC8 range, matt 0.8)**. Walls: ivory lime-wash (#e3dccd → #f4eee2, stronger mottle).

**Open shelves (rev 3).** 22 liner board + **40 teak lip** flush with the run front. The LED channel is on the **back face of the lip** (22–34 behind the nose), its opal diffuser is **non-emissive**, and the strip faces the back panel **40° down**: from the passage only the lip's front and underside can be seen, never the emitting face. (The review asked for a channel 60 behind a 45 nose; turning the strip to face away gives the same result inside the 40 lip, and it is proved in the renders with the strip lights left camera-visible.) Plus **vertical stile LEDs** in 10 × 6 grooves routed flush into the inside of each bay's side panels (dark lip, no lit line from the passage), 30 behind the front, facing diagonally into the bay, so the hanging and the lower shelves are lit from the front, not only from above.

**West run** (x −4.799..−4.219, 580), y −6.510 → −8.1125:

| Bay | y | Clear / c-c | Contents |
|---|---|---|---|
| WA | −6.532..−7.300 | 768 / 790 | Long hang, brass oval rail 1.98: 2 muslin lehenga covers, an indigo and an olive long kurta, 4 sarees folded over saree-hanger bars (madder, ivory, indigo, olive, zari borders). Bag on the 2.10 shelf. |
| WB | −7.322..−8.0905 | 768 / 790 | Double hang 1.98 / 1.03: shirts, blouses and short tunics above (8, three silhouettes); trousers folded over bar hangers, two skirts and a shirt below (8). |

**East run** (x −3.269..−2.875, 400, own removable back), y −6.5425 → −8.1125:

| Bay | y | Clear / c-c | Contents |
|---|---|---|---|
| EA | −6.5645..−7.300 | 736 / 758 | 4 flush drawers, recessed brass pulls; teak worktop 0.93–0.96 (valet tray); open shelves 1.32, 1.71, 2.10: **two stacks of 4 folded pieces + a lidded teak box**. |
| EB | −7.322..−8.0905 | 768 / 790 | Shoes on 5 levels (0.122 … 0.80) on brass heel rods: **3 women's or 2 men's pairs per level, 10–15 pairs** (13 shown). Shelf 1.00 (a stack of 4 dupattas). End-on short rail 1.98, 4 blouses. Shelf 2.10. |

**Garments (rev 3).** At least three silhouettes per rail; hems varied ±80; seated 6 mm flat teak hangers inside the shoulders with brass hooks sitting on the rail; fabric shader with sheen 0.3 and weave normal 0.15 (silk roughness 0.35, cotton 0.55); palette about 40 % ivory / ecru / oat, 25 % indigo, 20 % olive, 15 % madder.

**Top bands (rev 3: sliding).** Closed cupboards both sides, full length, **two bypass sliding teak leaves per section on two tracks (20 overlap)**, 2.404 → **2.815**, then a 40 scribed fascia and a 45 crown to the ceiling; flush brass pulls. Nothing swings, so the doors can never touch a spot or the batten: **door top → batten underside 45**, **door planes → nearest spot body 70** (both ≥ 40). A 70 teak scribe filler closes each band at the south wall. Run ends at the alcove: 22 end panels with a 45 rounded-nose teak return.

## 5. Dressing alcove (the end 1.000 m: y −9.1125..−8.1125)

- **Dressing table**, old teak, 950 × 450 × 760, centred on W2 (x −4.394..−3.444, y −9.0975..−8.6475). 30 top with a brass inlay line; **cusped apron 90** (was 110) with 2 drawers and ring pulls; a teak **modesty panel** at the back between the legs; legs on brass sabots.
- **Thigh room:** apron underside 0.64; stool top 0.467 → **173 clear** with the stool tucked (stool at y −9.003..−8.687, fully under the table front −8.648). Render 01 shows the stool pulled 150 forward; 05 and the sheets show it tucked.
- **Swing mirror (rev 3).** **280 × 420 arched**, teak frame, on posts **380 apart** (x W2 ± 190), brass pivots at **z 1.10** (face height for a seated user), tilted 8°. A **1 W mirror-top LED** (2700 K) in the top rail adds catch-light. W2 glass covered by table + mirror: **0.215 m² of 1.26 (17 %)**.
- **Face light at night (rev 3): S7 / S8**, two of the same brass spots on the **ceiling over the table front** (x W2 ± 220, y −8.97), aimed about 12° north and inward onto the sitter's face (z 1.2–1.5). This keeps the client's "lights on top". **Option:** the rev 2 wall lights WL1 / WL2 (opal, z 1.45, ±150 off the jambs) if the client prefers wall light; not built or rendered.
- **W2 blind (rev 3): top-down / bottom-up pleated ivory linen** inside the reveal, frame-fixed: the bottom rail parks on the sill (probed 0.45), the **middle rail at 0.76** (table-top height), so the glass below the table is screened and the face-height daylight above stays open. Antique-brass head rail. Fallback: frosted film on the lower pane.
- **W2 reveal** finished in the ivory lime-wash (jambs, head, sill), so the black frame reads thinner.
- **Stool** 440 × 320, seat 467, turned teak legs on brass sabots, indigo block-print cushion (the walk-in's one print).
- **Plant (rev 3).** A **lighter-leaved pachira ~900 high overall**, its base sitting on the soil of a **Ø300 × 280 indigo-glazed pot (#2B3A55, roughness 0.15, clear-coat 0.6)** in the east recess at (−3.125, −8.85): 160 off the table end, 97 off P.

## 6. Bedroom: full-length mirror and knock-on moves

- **Mirror (rev 3).** **Rectangular**, frame **480 × 1800** in the **old teak** of the bedroom doors (45 stiles and rails, 28 deep) with an **8 mm antique-brass fillet** round the glass (390 × 1710), z **0.20–2.00**, centred y **−6.68** on the MZ-12 column face. Two hidden teak **wedge cleats turn it 12° north** (normal W12°N).
  - Box x 0.844..0.981, y −6.914..−6.440. North edge **101 south of door D's arc**; door D's parked leaf tip 142 north of it.
  - Bed foot corner → mirror's south front edge **0.801** (a point pinch, not a run; rule for a pinch ≥ 0.80).
  - **What it shows** (15 rays per eye, reflected off the glass, `checks()`): from the **O1 threshold** and from a step into the bedroom: the floor, rug, bench, the north wall with the kalamkari, O1's liners — **no bed**. From the **pillows**: the frame edge and out through door D — **no bed**. From the **door D threshold** and the **middle of the route to FD1** the bed **is** in it (4 and 2 of 15 rays). The rev 2 text ("reflects the opening, not the bed") was only true for O1 and the pillows; it is corrected here. A wider turn (15°) would push the north edge into door D's arc and was not adopted.
  - The review's 3° forward tilt was not adopted: on an 1800 mirror it adds ~94 mm at the foot, which the 0.80 pinch cannot take.
  - **Fallback (vastu / client sign-off):** a freestanding teak **cheval mirror** 560 × 1800 with brass pivots against P at y −7.0, angled 20° north: from the pillows and from door D the bed is then out of the reflection.
- **Bed axis** −1.04 (section 2). The bed set, beams, fan, lights, rug, bench, headboard panel and textile follow it. The wall-fix **brass ceiling cylinder** over the carved panel (off every axis, read as a stray object) and its spot are removed.
- **Bedroom photography and styling (rev 3).** Fan opal now **2700 K blackbody at 30 %** (its point light 6 W, 2700 K). Pillows have a 10 % centre sag; a soft **turned-back duvet roll** sits below them. Bedroom renders use white balance 3600 K and the sun 20° higher so the floor patch is capped.
- **No cane (rev 3 scan widened).** The headboard insets → olive linen, nightstand cane panels → teak (rev 2). The **balcony chair #215 (1.2 m from FD1, seen in every bedroom view) had a cane back**: replaced by **5 vertical oiled-teak slats 40 × 15 at 25 gaps** in the plane and rake of the old panel. `checks()` now scans every mesh within 1.5 m of FD1 including the balcony (76 meshes) as well as the suite and walk-in: **no cane, wicker, rattan or straw**.
- Unchanged from rev 2: kalamkari tree of life on the north wall (2 mm off the probed plaster face); FD1 sheer one-way, stacked south, north half 0.885 clear; arch panel above the skirting; buried decor removed; bed, bench and nightstands 8 mm up on the rug.

## 7. Lighting schedule ("lights on top"; all 2700 K, CRI ≥ 95, dimmable, antique brass only)

| Tag | Fitting | Position | W | Control |
|---|---|---|---|---|
| Batten | Reclaimed teak **90 × 40** (the bedroom beams' timber), 6 mm arris, 20 mm rebate each side | passage axis x −3.744, block skim → south wall, underside 2.86 | — | — |
| S1–S5 | Antique-brass cylinder Ø62 × 135 on a Ø68 canopy, **deep snoot: lens 25 behind a dark-brass honeycomb louvre**, **36° optics** | S1 y −6.10 straight down (landing); S2–S5 y −6.80 / −7.10 / −7.55 / −7.85 **aimed 25°** W / E / W / E onto the run fronts (beam centres ~z 1.7, cones reach the base) | 5 × 7 | door switch, dimmer |
| S6 | Same, on a short teak spur at the W2 axis over the alcove mid-line, tilted 8° S onto the table (fill) | (−3.919, −8.5775) | 7 | dressing dimmer |
| S7–S8 | Same, ceiling-mounted, aimed ~12° N + inward onto the face | (−4.139 / −3.699, −8.97) | 2 × 5 | dressing dimmer |
| C1 | 0.5 W strip in each batten rebate, thrown 60° outwards across the ceiling | batten sides | 2 × 0.5 | with S1–S5 |
| L1 / L2 | Strips on the back face of the 40 teak lips facing the back panel 40° down (non-emissive opal); vertical stile LEDs inside each bay | WA/WB 2.10; EA 2.10 / 1.71 / 1.32; EB 2.10 / 1.00; stiles 0.15–2.05 | 7 × 2–5 | door contact |
| L3 | Night route: EA toe-kick, PIR 5 %; mirror-top 1 W LED on the swing mirror | — | 3 + 1 | PIR / dressing |
| — | **Removed:** passage sconces, A2 lanterns, C1 at the rev 2 output, WL1 / WL2 (now an option) | — | — | — |

Targets checked on the renders: ceiling along the batten ≤ 2.5 × the band-door luminance, nothing clipped above 0.95 except the window sky; front illuminance on the hanging at z 0.5 at least half that at z 1.5 (the stile LEDs carry the lower half). Renders: AgX Medium High Contrast, exposure +0.3, **white balance 3400 K in the walk-in, 3600 K in the bedroom** (rev 2's 3900 K bleached the teak).

## 8. Clearances (measured on the built model, `checks()` in the mod)

| Check | Rule | A2b rev 3 |
|---|---|---|
| Passage clear at z 0.11 / 1.00 / 1.80 | ≥ 0.90 | 0.950 / 0.950 / 0.950 |
| O1 clear (pocket leaf stowed); leaf / cavity | ≥ 0.80 | 0.899; 35 in 63 |
| Landing depth W / E × width | ≥ 0.85 | 0.893 / 0.925 × 2.05 |
| Table front → run ends; stool top → apron underside | —; thigh room | 0.535; 0.173 |
| Bed W side → P, widest / frame rails | ≥ 0.60 | 0.639 / 0.685 |
| Bed E side → E wall, widest / frame rails | ≥ 0.90 | 0.987 / 1.026 |
| Bed foot corner → mirror (point pinch) | ≥ 0.80 | 0.801 |
| Mirror north edge → door D arc; door D leaf tip → mirror | > 0 | 0.101; 0.142 |
| Door D lever (parked 84°) → MZ-12 face | > 0 | 0.025 |
| Bench → north wall (D → O1) | ≥ 0.90 | 0.929 |
| Nightstand W → P / E → SE nib | > 0 | 0.289 / 0.240 |
| D1 arc → west run start; D1 vs MZ-09 / skim | > 0; none | 0.124; none |
| Sliding band doors: door planes → spot bodies; door top → batten | ≥ 0.040 | 0.070; 0.048 (as built 2.815 → 2.86 underside; 45 nominal) |
| Plant → table end / P | > 0 | 0.160 / 0.097 |
| W2 glass blocked | — | 17 % |
| Mirror shows the bed from | — | door D threshold, mid-route; **not** from O1 or the pillows |
| Cane scan (suite + walk-in + 1.5 m round FD1) | none | none |
| Collisions (triangle BVH, 1.5 mm), floating, wall / P penetration | none | none |

## 9. Storage totals vs A2

| | A2 | A2b | Change |
|---|---|---|---|
| Hanging rail | 2.50 m | 2.63 m (0.768 LH + 2 × 0.768 DH + 0.33 end-on) | +5 % |
| Long hang | 0.90 | 0.768 (1.858 drop) | −15 % |
| Drawers | 6 | 6 (EA 4 + 2 in the dressing table) | = |
| Shoes | ≈ 20 pairs | 10–15 pairs on EB (3 women's / 2 men's per level) + mojari row ≈ 9 | ≈ = |
| Top band (net) | ≈ 0.87 m³ | ≈ 1.42 m³ (after the 70 fillers) | +63 % |
| Window seat | yes | no (replaced by the dressing table) | — |

## 10. Comparison and deviations

- **Gains:** storage on both sides; a dressing place on the daylight with face light from the ceiling; lights only on top; sliding band doors that cannot clash with the lights; the mirror in the room; FD1 fully open; D1 self-closing; door D no longer hits the column.
- **Costs:** bedroom 3.80 wide; bed sides uneven (0.64 / 0.99; option (a) rendered); passage 0.95; window seat gone; W2 17 % covered; the bedroom mirror shows the bed from the entrance door (cheval fallback offered).
- **Deviations from the review:** strips face the back panel inside a 40 lip instead of a 60-deep channel behind a 45 lip (same result, proved in render 02); no 3° mirror tilt (pinch); mirror turned 12° rather than 15° (door D arc); 96 spp previews with OIDN (shared render queue).

## 11. Taste and consistency pre-check

- Antique brass only (rails, rods, pulls, sabots, pivots, spots, stops, blind rail), all 2700 K. No visible LED tape. All storage to the ceiling. Teak skirting throughout.
- Hero colours: old teak, olive, indigo, with madder as the clash; teak frame vs pale ash liner inside the walk-in; ivory lime-wash walls.
- Prints only as accents: the stool cushion, the dhurrie runner, the kalamkari panel.
- **No cane, wicker, rattan or straw** in the suite, the walk-in or within 1.5 m of FD1 (balcony chair now slatted teak). At most 2 of any decor piece. The king bed stays.

## 12. Implementation notes and site checks

- **Model:** `mods/v8_master_walkin_a2.py` builds A2b rev 3 on `out/v8_wallfix_test.blend`. Idempotent. Logs to `mods/v8_master_walkin_a2.json`.
- **Build + previews:** `v8/wardrobe/a2/run_a2.py build --spp 96` always starts from `out/v8_wallfix_test.blend`; 10 cameras + the 06 / 06b composite in `v8/wardrobe/a2/previews/` (rev 2 previews in `prev_a2_old/`). 07 is shot with the pocket leaf fully stowed; 09 with the leaf half drawn (caption "leaf drawn").
- **Site checks:** bath-wall face; no beam below 2.40 along the batten; floor level for the east run; steel pocket frame make and 63 cavity; W2 reveal depth for the TDBU blind (probed frame 55 behind the wall face); MZ-12 face true for the mirror cleats; door D stop fixing into the column.
- **Client / vastu sign-off:** the column mirror (renders 06, 07; cheval fallback); bed axis −1.04 vs option (a) (render 06c); S7 / S8 vs the WL option.
- **Drawings:** `sheet_a2b_plan.png`, `sheet_a2b_elev.png`, `walkin_wardrobe_A2b.pdf` (rev A2b-3).

## 13. Verdict

**FEASIBLE: V3 rev 3 recommended.** Wardrobes on both sides with sliding top cupboards; a 950 passage lit only from the ceiling; a 1.0 m dressing alcove centred on W2 with ceiling face lights; a teak-and-brass full-length mirror on the bedroom column, turned towards the entrance. Every walkway is ≥ 0.90 except the 0.80 point pinch at the bed foot by the mirror. Open for the client: bed axis (a), mirror position (cheval fallback), and wall lights as an option.
