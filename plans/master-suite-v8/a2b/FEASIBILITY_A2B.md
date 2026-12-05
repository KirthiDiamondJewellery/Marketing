# Apartment 13C: master bedroom and walk-in wardrobe, option A2b rev 3. Feasibility study

Date: 2026-12-05. Issue P1 (revised after two independent drawing reviews; see §12). This study covers the current built design described in `docs/DESIGN_A2B.md` (rev 3). It is a record of that design, not a redesign.
Drawings: `master_suite_A2b.pdf` (6 × A3 landscape, true scale). PNG previews at 150 dpi are `a2b_sheet1…6_*.png`. Generator: `draw_a2b.py`.
**Not for construction until the site checks in §9 are done.**

| Sheet | Title | Scale |
|---|---|---|
| A2b-01 | Key plan: master suite (bedroom, walk-in, ensuite, balcony edge), clearances, routes, areas | 1:50 |
| A2b-02 | Walk-in enlarged plan: runs bay by bay, passage, O1 and pocket, D1 swing, W2 | 1:25 |
| A2b-03 | Walk-in elevations: A west run, B east run (opened out), C end wall with W2 and dressing table | 1:25 |
| A2b-04 | Bedroom elevations: E1 headboard (south) wall, E2 east wall (mirror, FD1), E3 bedroom face of P | 1:25 |
| A2b-05 | Reflected ceiling plan and lighting / electrical layout (assumed points shown in orange) | 1:25 |
| A2b-06 | Section A–A through the walk-in and P, with Detail 1 (pocket mouth and run–P junction, plan) and Detail 2 (pocket head, section) | 1:25 / 1:5 |

---

## 1. In plain English (client summary)

**Verdict: it works and it can be built, with one small fix at the bedroom mirror (see the tight spot below).** One new thin wall is needed, and no existing wall comes down. No plumbing moves and no new recesses are cut.

- **The walk-in.** A 1.95 m wide room sits between the ensuite wall and a new 100 mm wall (P).
  - The west side has a full-depth hanging wardrobe (580 deep): long hanging for sarees and lehengas, and double hanging for shirts.
  - The east side has a shallower unit, 394 deep standing 6 off P (400 off P overall): four drawers, a teak worktop and open shelves, then a shoe section with a short rail.
  - The walkway between the two sides is 950 mm. The usual minimum is 750 and comfortable is 900, so this is comfortable.
  - Cupboards with sliding doors run along both sides from 2.40 m up to the ceiling.
- **The dressing corner.** The last 1.0 m by the small window W2 is a dressing corner: a 950 teak table on the window, a stool that tucks under, a small swing mirror and two ceiling spotlights that light your face.
- **Getting around.** You walk from the bedroom through the 899 mm opening O1 (930 opening less two 15 liners = 900 nominal; 899 measured in the model), which has a teak-and-reeded-glass pocket door that slides into the wall. That brings you into the walk-in landing, and the ensuite door D1 opens from there. D1 now opens outwards into the landing.
- **The bedroom.** The bedroom becomes 3.80 × 3.65 m (13.9 m²). The king bed is centred on the solid south wall.
  - The walk-in side of the bed has 639 mm. That is above the 600 minimum but below the 700 that feels generous.
  - The balcony side has 987 mm, which is a proper route to the balcony door.
  - The one tight spot is between the bed's foot post and the full-length mirror on the column. The mirror's south corner sits about 70 mm alongside the bed's foot, so the real gap is **798 mm over about 70 mm**, 2 mm under the 800 pinch rule. (The earlier 801 was a corner-to-corner diagonal.) **Fix:** turn the mirror 10° instead of 12° (gap 814), or hang it flat on the column as the later model does (gap 901).
- **Lighting.** Lighting is from the ceiling only: brass spotlights on a slim teak batten, plus hidden warm strips inside the shelves. Everything is 2700 K and dimmable.
- **What you give up.**
  - The bedroom is about 250 mm narrower than in A2.
  - The walk-in side of the bed is snug.
  - The window seat is gone.
  - The table, its modesty panel and the swing mirror cover about a third of the small window (≈ 0.41 m² of 1.26, 32 %). The glass below table height is screened by the blind anyway, so the daylight you actually keep is about two-thirds (≈ 0.85 m², 68 %).
  - The stool is snug under the table: 173 mm thigh room at the drawn 467 seat. Use a 450 seat (190 mm), as the later model already does.
  - The top rails (1980) and the top cupboards (2404–2815) are above easy reach: keep a teak step stool in the walk-in, or fit a pull-down rail in WA.
  - From the entrance door the bedroom mirror shows part of the bed. The cheval-mirror fallback in DESIGN_A2B (against P at y −7.0) **does not work**: it stands beside the bed and would leave less than 250 mm on the walk-in side. If this matters to you (vastu), the options are a flat column mirror or a cloth/teak shutter over it. Both are to be agreed.
- **Cost and time.** Overall this is a **medium-high** cost item. Most of the cost is in the teak joinery to the ceiling and the brass fittings, not in building work. Allow roughly 10–12 weeks from sign-off: the teak joinery has the longest lead time, and work on site takes about 3–4 weeks.

---

## 2. Basis and method

- Geometry is taken from `docs/DESIGN_A2B.md` rev 3, in scene metres (x east, y north). The base plan is `plans/corrected/plan_corrected.json`, which holds the WD-04 corrections MZ-01…MZ-12.
- Measured clearances come from the doc §8, which records the built model's `checks()`. Where the doc gives no number, the assumption is listed in Appendix A and marked "(A)" on the sheets.
- Ensuite fixtures are drawn as built in `scene/mods/v5_baths.py` and are unchanged.
- Dimensions are in mm to finished faces. Ceiling 2900 (probed 2903). Head datum 2400, shared by D1, O1, W2 and the band underside.

## 3. Structural

| Item | Finding | Risk |
|---|---|---|
| Partition P (x −2.869…−2.769, 100 thick, full height) | **Non-structural.** A proprietary steel pocket frame for a 35 leaf, with a 12.5 board + 6 ply skin each side (18.5), gives a 63 cavity. South of the end stud (y −7.5425) it is a solid stud wall. The head track is fixed to the slab soffit. | Low |
| Notch fill (x −3.469…−2.869, y −5.6125…−5.4625) | A non-structural infill that continues the face of RCC block MZ-09, with a 5 lime skim. | Low |
| Loads on the slab | P weighs about 30–35 kg/m² of wall, which is about 0.9–1.0 kN per metre run over 2.9 m. The loaded wardrobe runs are about 1.0–1.5 kN/m² over their footprint. Both are inside normal residential allowances (IS 875: 2.0 kN/m² imposed plus a partition allowance). No transfer structure is needed. | Low |
| Existing RCC | Nothing is cut or cored. MZ-09 (150 proud), MZ-12 (50 proud) and the SE nib (100 proud) all stay. Fixings into RCC are short anchors only: the D1 stop, the door D stop on MZ-12, and the mirror cleats on MZ-12. Scan for rebar before drilling. | Low–med |
| Beams | WD-04 gives every door head as "240 to beam bottom", so lintel beams sit on the wall lines at 2.40. If any of them is wider than its wall, or there is a downstand along the batten line, it clashes with the 2.40–2.90 band or the batten (§9). | **Medium** |
| Walls removed | None. No new recesses (client rule). All joinery is surface-mounted. The pocket is inside the new P only. | — |

## 4. Services

- **Plumbing:** no change. The ensuite layout is unchanged. Rehanging D1 to open out is joinery work only.
- **Electrical: new points.** Positions are on A2b-05. Switch and socket positions are **assumed**, because the doc does not give them.
  - Walk-in lighting: 8 spots (S1–S8), the C1 batten strips, the L1/L2 lip and stile LED strips (7 bays), the L3 toe-kick on a PIR, and a 1 W mirror-top LED.
  - Drivers sit in the west band over the landing (A).
  - Switch plates: SW1 at door D; SW2 on the landing (S1–S5 dimmer); SW3 in the alcove (dressing dimmer); SW4 two-way at each nightstand.
  - Sockets: SO1 at the nightstands, SO2 in the alcove (dryer), SO3 general.
  - A magnetic contact on the pocket leaf switches L1/L2 (A).
- **Routing:**
  - Feeds run in surface conduit inside the batten and the bands. The RCC soffit is not chased.
  - P is new, so boxes may go in its **solid zone only**, never in the pocket zone y −7.5425…−6.5425.
  - Existing walls take surface boxes or boxes inside the headboard panel.
- **Ventilation:** see §7.

## 5. Ergonomics against norms

| Check | Norm | A2b rev 3 | Result |
|---|---|---|---|
| Walk-in passage | ≥ 750 min, 900 comfortable | 950 (at z 0.11 / 1.00 / 1.80) | **Pass**, comfortable |
| Hanging depth (west run) | 580–600 | 580 | **Pass** (lower bound) |
| Folded / shoe depth (east run) | 350–450 | carcass 394 + 6 gap = 400 off P | **Pass**. It is not used for front hanging; the short rail is end-on. |
| Long hang drop | ≥ 1600 for sarees / lehengas | 1858 (rail 1980) | **Pass** |
| O1 opening | ≥ 800 clear | 899 measured (900 nominal = 930 − 2 × 15 liners), pocket leaf stowed | **Pass** |
| Landing in front of D1 | ≥ 850 deep | 893 (W) / 925 (E) × 1950 | **Pass** |
| D1 swing | clear of joinery | arc → west run start 124; no clash with MZ-09 | **Pass** |
| Door D swing | clear | lever 25 off MZ-12 (parks 84° on a stop); leaf tip 142 N of the mirror | **Pass** (tight) |
| Bed side, walk-in side | ≥ 600, 700 comfortable | 639 to the duvet / foot posts (2174) / 685 to the frame (2089) | **Pass**, below comfortable |
| Bed side, balcony side (route) | ≥ 900 | 987 (duvet / posts) / 1026 (frame) | **Pass** |
| Bed foot post → mirror | ≥ 800 pinch (≥ 900 run) | **798**, perpendicular, over ≈ 70 (mirror's south front corner at (0.842, −6.909) is 69 south of the bed-foot line; bed east edge 0.044). 801 was only the corner diagonal | **Fail by 2.** Remedy: turn 10° (814; the north edge stays clear of door D's arc because the north pivot does not move) or flat (901, later model). Moving the mirror north does not help: the gap is perpendicular |
| Route door D → O1 past the bench | ≥ 900 | 929 | **Pass** |
| FD1 way out | ≥ 800 | 885 (north half, sheer stacked south) | **Pass** |
| Dressing table height / stool | 720–760 / seat about 450 | 760 / 467 | Pass on height; seat high |
| Thigh room (stool top → apron underside 640) | about 190–200 is the usual working figure for a seated worktop (thigh thickness plus movement room); the earlier 170 was this study's own figure, with no source | 173 at seat 467 | **Tight, not a pass.** Remedy: seat 450 → 190 to the apron cusp tips / 202 to the drawer box (later model log), or cut the apron to 70–80 |
| Clearance behind the seated user | ≥ 750 | 535 to the run end panels at the sides, but directly behind the stool the 950 passage is open for > 2 m | **Pass, with a caveat**: a wide elbow sweep meets the west end panel if the stool is pulled more than about 500 back |
| Reach (rails, band) | comfortable reach about 1750–1850 for an average user | top rails 1980; band 2404–2815 | **Needs a step stool or a pull-down rail (WA)**: (A), add to the joinery brief |
| D1 leaf → west band over the landing | ≥ 40 (same rule as the band doors) | band underside raised to 2420 over the landing; leaf top 2375 → **45** (model log) | **Pass** if the band is built at 2420 there (A2b-03 note 5). At 2400 it would be 25: fail |
| Spots vs sliding band doors | ≥ 40 | door plane → spot body 70; door top → batten 45 (48 built) | **Pass** |

## 6. Storage quantities (doc §9)

| Type | Quantity |
|---|---|
| Hanging rail, total | **2.63 m**: WA 0.768 long hang + WB 2 × 0.768 double hang + EB 0.33 end-on |
| Long hang | 0.768 m (drop 1858) |
| Double / short hang | 1.536 m (WB) + 0.33 m (EB) |
| Drawers | 4 full drawers (EA, about 200 high) + 2 shallow apron trays in the table (about 50 internal), counted separately |
| Open shelf run | about 5.3 m: EA 3 × 0.736 at 400 deep, EB 2 × 0.768, WA/WB 2.10 shelf 2 × 0.768 at 580 deep |
| Shoes | 10–15 pairs on EB (3 women's / 2 men's per level, 5 levels) + a mojari row on the WA base ≈ 8 (768 clear), so **about 18–23 pairs** |
| Closed top band (2.40–2.90) | about 1.42 m³ net, both sides, full length |
| Reach | rails at 1980 and the band at 2404–2815 need a step stool (or a WA pull-down rail) |
| Compared with A2 | rail +5 %, long hang −15 %, full drawers fewer (the 2 apron trays are not equal to full drawers), top band +63 %, window seat lost |

## 7. Daylight and ventilation

- **Walk-in.**
  - W2 is 600 × 2100 (sill 300, head 2400), about 1.26 m² of opening for 6.83 m². That ratio (≈ 18 %) is well above the 1/10 habitable-room rule, even though the walk-in is not a habitable room.
  - **Obstruction, recomputed from what A2b-03 elevation C draws:** modesty panel 300–640 across the W2 width (0.6 × 0.34 = 0.204 m², height assumed (A)), apron and top 640–760 (0.072), the arched swing mirror (≈ 0.109) and its posts (≈ 0.02): **≈ 0.41 m² of 1.26 = 32 %**. The doc's 17 % (0.215 m²) and the model log's 22 % (0.274 m²) count a smaller footprint.
  - The top-down/bottom-up linen blind screens everything below 760 by design. **Daylight actually kept** = glass above 760 less the mirror and posts: 0.6 × 1.64 − 0.13 ≈ **0.85 m², about 68 %** of W2.
  - If more low light is wanted: keep the modesty panel below the sill (≤ 300) or make it an open fret. It is a 3-D-model item only and its height is not in the doc.
  - O1 normally stands open, so the walk-in shares air with the bedroom.
- **Ventilation risk.** D1 now opens into the walk-in, so shower steam can reach the clothes. Keep the ensuite extract fan in good order, on a timer (about 15 min overrun), and keep D1's concealed closer (already in the design). Rehanging D1 does not change the ensuite vent V3.
- **Bedroom.** FD1 (2000 × 2400) gives about 4.8 m² of glazing to 13.87 m² (≈ 35 %). The south "bay window" was never real (WD-04: MZ-01, solid wall), so no daylight is lost to this option.

## 8. Buildability

**Sequence**
1. Site survey and the checks in §9. Agree the switch and socket positions.
2. First-fix electrics in existing walls (surface or inside the joinery zones). Lay the conduit for the batten and band feeds.
3. Set out P. Fix the steel pocket frame with its head track to the soffit. Build the solid stud zone. Run cables in P's solid zone. Board the bedroom face, then the passage face. Do the notch fill and skim.
4. Rehang D1 to open out (hinge on the north jamb, 15 packer, concealed closer, brass stop at x −4.12). Fit the door D brass stop on MZ-12.
5. Lime-wash the walls and the W2 reveal.
6. Joinery:
   - West carcass on 20 battens.
   - East run stands free on its own removable back, fixed to the floor, the band and P's solid zone only.
   - Top bands with bypass sliding gear, then fascia, crown and scribe fillers.
7. Fit the teak batten, spots, LED channels and drivers. Second-fix electrics.
8. Hang the pocket leaf (reeded glass panel) and fit the pulls. Fit the bedroom mirror on cleats, the dressing table, stool, blind and plant.
9. Snag. Test clearances against A2b-01 and A2b-02.

**Trades:** drylining / partition installer (pocket frame), joiner (main trade: teak carcasses, bands, leaf, batten, table), electrician, painter (lime-wash), glazier (reeded glass in the leaf), brass hardware supplier (spots, rails, pulls, stops), blind maker.

**Rough lead times:**
| Item | Time |
|---|---|
| Teak joinery fabrication | 6–8 weeks |
| Steel pocket frame | 2–4 weeks (if imported) |
| Antique-brass spots and rails | 3–6 weeks |
| Linen TDBU blind | 2–3 weeks |
| Work on site | 3–4 weeks |
| **Total from sign-off** | **about 10–12 weeks** |

## 9. Risks and site checks (before construction)

| # | Check | Why | If it fails |
|---|---|---|---|
| 1 | Bath-wall face at x −4.819 (WD-04 shows a 100 wall, the scene has 200) | sets the west run and the landing | +100 wall: more landing. If the face is further east, the passage drops below 950: re-check against the 900 rule |
| 2 | No beam or downstand below 2.40 along the batten line, the band zones and the P head | bands and batten run 2.40–2.90 | scribe the band around the beam, or drop the band locally (it must still finish at the ceiling) |
| 2b | West band over the D1 landing: underside 2420 (leaf top 2375 → 45). The band back is scribed around D1's walk-in-face head architrave (20 × 65, above 2400, 20 off the wall, the same zone as the band's 20 batten gap) | joiner detail (A) | omit the architrave head on the walk-in face and finish with a 10 shadow bead |
| 3 | Floor level along the east run | the freestanding run and the pocket floor guide | packers / plinth scribe |
| 4 | Steel pocket frame make, 63 cavity for a 35 leaf, header height. Drawn build-up (A2b-06 Detail 2): leaf 2380, floor gap 10 → leaf top 2390; 10 shadow under the header soffit 2400; track and carriages inside the 2400–2450 header; hanger bolt through the header slot | the leaf must run in the frame (rev 2 was not buildable). The earlier drawing put the leaf top at 2375 (5 below the floor for a 2380 leaf) and the track below the header | change frame model or leaf thickness; keep 14 clear each side. If the maker's header is deeper, cut the leaf (e.g. 2360 for a 2375 top) and keep the 10 floor gap. **Frame maker's data governs** |
| 5 | W2 reveal depth for the TDBU blind (frame about 55 behind the face) | blind inside the reveal | fallback: frosted film on the lower pane |
| 6 | MZ-12 face true and flat for the mirror cleats; rebar scan. **Set the turn to 10° (pinch 814), not 12° (798)** | mirror turned on wedge cleats | flat on French cleats (901). The cheval fallback against P at y −7.0 is **withdrawn**: a 560-wide cheval with about a 450 base, angled 20°, takes about 400–600 of the 639 walk-in bedside |
| 7 | Door D stop fixing into MZ-12 (rebar scan) | the lever has only 25 clearance at 84° | wall-mounted magnetic stop at a different height |
| 8 | Ensuite extract fan capacity | D1 now opens onto the clothes | upgrade or add a timer |
| 9 | Electrical circuit capacity / RCD; confirm the assumed switch and socket positions | points are not in the doc | revise A2b-05 |
| 10 | Client / vastu sign-off: column mirror (shows the bed from door D), bed axis −1.04 vs option (a), S7/S8 vs wall lights, teak (not cane) nightstands | open decisions | cheval mirror; option (a); WL1/WL2; cane panels on the nightstands only |

**Residual design risks.**
- The bed-foot pinch: **798 at a 12° turn, a 2 mm fail**. Build it at 10° (814) or flat (901).
- The 639 bed side on the walk-in side (passes, below comfortable).
- The 173 thigh room at a 467 seat (tight). Use a 450 seat (190 / 202).
- The 25 lever clearance at door D (passes, tight).
- D1 leaf → west band: 45 only if the band underside is 2420 over the landing.

Hold ±10 mm on site and do not upsize the bed, the mirror frame or the stool.

## 10. Indicative cost band (relative, no currency)

| Package | Band | Driver |
|---|---|---|
| Partition P + steel pocket frame + notch fill | Low–medium | proprietary frame, two-skin board |
| D1 rehang, stops, closer | Low | hardware |
| Teak joinery: two runs, full-length sliding bands, end returns, dressing table, batten | **High** | solid / old teak, everything to the ceiling, sliding gear |
| Pocket leaf (teak + reeded glass, brass pull trays) | Medium | one-off leaf |
| Lighting: 8 brass spots with snoots, LED channels, drivers, dimmers | Medium–high | specification fittings, many small circuits |
| Electrical points + making good | Low | |
| Mirror (old teak + brass fillet), blind, stool, plant | Medium | |
| **Overall** | **Medium-high** | about two-thirds of the spend is the teak joinery and the brass lighting |

## 11. Verdict

**FEASIBLE: A2b rev 3 can be built as documented.**
- It needs one non-structural partition, no demolition, no plumbing change and no new recesses.
- Every route is ≥ 900, except the pinch at the bed foot. As documented (mirror turned 12°) that pinch is **798, which fails the 800 rule by 2**. Turning the mirror 10° (814) or hanging it flat (901) fixes it. This is a cleat change only.
- The passage is 950, comfortable and above the 900 target. The wardrobe depths meet the norms.
- Conditions:
  - Clear the site checks in §9, especially beams along the band and batten zone, and the bath-wall face.
  - Get client sign-off on the open decisions: mirror turn (10° or flat) and the vastu fallback (the cheval at P is withdrawn), bed axis, stool seat 450, a step stool or pull-down rail, and switch and socket positions.
  - STYLE compliance: the terracotta arch panel needs a teak half-round bead as its paint stop (PAINT EDGES). It is drawn on A2b-04 E1 as an added item.

---

## Appendix A. Assumptions (marked (A) on the drawings)

1. Nightstand depth is 400, y −9.046…−8.646. Bed, mattress and nightstand heights (rails 250–420, mattress to 640, posts 950, nightstand 550) are indicative only. The doc gives plan sizes only.
2. Bed y extent −9.046…−6.840 is from the model log. The doc gives the length (2.206) and the clearances.
3. D1 is hinged on the north jamb (pivot −4.804, −5.635), leaf radius 0.751, parked 84°. Source: the model log, consistent with "arc 124 clear of the west run".
4. Both top bands run the full length, from the block skim to the south wall with 70 fillers. The west band over the D1 landing is confirmed by the doc (D1 leaf top → band 45). Its underside is therefore **2420** there (model log), not 2400, and it is drawn so on A2b-03 A. The **east band over O1 is assumed**.
5. EA drawer split is 4 × 200 (100–900). Shoe levels 0.122 / 0.29 / 0.46 / 0.63 / 0.80 (doc: "5 levels 0.122 … 0.80").
6. O1 architrave on the bedroom face is 65 × 20. The model creates one but the doc does not size it.
7. Switches, sockets, the door contact, the PIR position and the driver location are all assumed (A2b-05, orange).
8. Beams: two reclaimed teak beams, 150 × 190 (soffit 2710), at x −2.04 / −0.04, running N–S. Fan Ø1320 at (−1.04, −7.55). Source: `v5_master.py` and the model log. The doc §6 says beams and fan follow the bed axis −1.04, while §2 calls −0.869 the "beam / fan axis". **The drawings follow §6 (−1.04).**
9. Walk-in width is 1950 wall to wall. The doc's "landing width 2.05" is measured to P's bedroom face.
10. The ensuite wall is drawn 200 thick, as in the scene (WD-04: 100, data only). Ensuite fixtures are from `v5_baths.py`.
11. Pocket head build-up is indicative, to be taken from the frame maker's data: leaf 2380 + 10 floor gap → top 2390; 10 shadow; header 2400–2450 with the track inside.
12. Nightstands are drawn in teak: rev 3 changed their cane panels to teak ("no cane in the suite"). The standing client decision allows cane on the master nightstands only, so this is listed as a sign-off item.
13. The dressing-table modesty panel is drawn 300–640 high (the doc gives no height). It drives the W2 obstruction figure in §7.
14. Bed: frame 2089 (x −2.084…0.005) drawn solid; duvet / foot posts 2174 drawn dashed (model log). Nightstands are drawn 10 off the frame (x −2.494…−2.094 / 0.015…0.415). The model has them 4–5 into the frame line, so set them out on site 0–10 clear.
15. The teak half-round bead (25) round the arch panel is an added STYLE item, not in DESIGN_A2B.

## Appendix B. Doc (rev 3) vs the model's later log: for information

`scene/mods/v8_master_walkin_a2.py` and its log `v8_master_walkin_a2.json` already contain values marked rev 4 and rev 5 that differ from DESIGN_A2B rev 3. The drawings follow the **doc**, as instructed. If the 3-D model or the walk-through is regenerated from the current script, it will show the later values below.

| Item | DESIGN_A2B rev 3 (drawn) | Model script / log (later) |
|---|---|---|
| Bedroom mirror | turned 12° N on wedge cleats; box x 0.844…0.981 | flat on 8 mm French cleats; glass face x 0.945 |
| Bed foot → mirror | doc 0.801 (diagonal); true perpendicular **0.798** at 12° | 0.901 (flat) |
| S7/S8 face lights | x W2 ± 220, y −8.97 | W2 ± 170, flush 50 mm recessed downlights |
| Swing mirror | 280 × 420 arched, pivots 1.10 | 340 × 520 overall (glass 290 × 470) |
| Stool seat | 0.467; thigh room 173 | 0.450; thigh room 202 |
| W2 glass blocked | doc 17 %; as drawn incl. modesty panel ≈ 32 % (0.41 m²); daylight kept above 760 ≈ 68 % | 22 % (0.274 m²) |
| Band door plane → spot | 0.070 | 0.12 |

## 12. Review log (drawing reviews, 2026-12-05)

Fixed on the sheets and in this report:
- Pocket head (A2b-06 Detail 2, §9 check 4): one consistent build-up. Leaf 2380 + 10 floor gap → top 2390, 10 shadow, track inside the 2400–2450 header. Marked as the frame maker's data.
- Bed-foot pinch (A2b-01, §1, §5, §9, §11): 798 perpendicular, a fail by 2. Remedy: a 10° turn (814) or flat (901).
- W2 obstruction (A2b-03 C note 7, §1, §7): ≈ 32 % covered as drawn. Daylight kept ≈ 68 %. The modesty panel height (300–640) is now labelled (A).
- Thigh room (§5): 173 is now reported as tight, not a pass. Remedy: seat 450.
- D1 leaf → west band (A2b-02 note 4, A2b-03 A + note 5, §5, §9 2b): band underside 2420 over the landing. The architrave scribe is flagged for the joiner.
- Bed outline (A2b-01/02/04): frame 2089 solid, duvet / posts 2174 dashed. Nightstands are clear of the frame. Labels read "duvet" / "frame".
- East run depth and O1 (all sheets): carcass 394 + 6 = 400 off P. O1 is 899 measured (900 nominal) everywhere.
- Storage and reach (§5, §6, A2b-02): the apron trays are counted separately, shoes are 18–23 pairs, and a reach check is added.
- E1 (A2b-04): the foot posts are removed (they are behind the cut). The bed is shown cut at y −7.60.
- Cheval fallback (A2b-04 E3 + note 2, §1, §9): withdrawn, because it blocks the west bedside. The E3 label no longer puts y −7.0 in the solid zone.
- Arch paint edge (A2b-04 E1 + note 7): a teak bead is added (STYLE PAINT EDGES).
- Scale bars are added to A2b-03 and A2b-04.
- Dimension and label clashes are fixed: A2b-06 (section chain, Detail 1 string), A2b-05 (room labels moved off the batten, leaders rerouted), A2b-03 C (chain moved outside the RCC wall).
- The passage rule reads "≥ 750 min / 900 comf." everywhere.
- A2b-01: the rug, the shaft and the ledge are labelled. The joinery and loose-furniture legend swatches are now distinct.
- A2b-04 E2: the 48 segment is shown and the chain totals 3650.
