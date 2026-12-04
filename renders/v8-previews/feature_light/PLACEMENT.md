# Feature light: the client's driftwood lantern, living-room brick corner

Package `feature_light` · mod `scene/mods/v8_feature_light.py` · log `scene/mods/v8_feature_light.json` · reference `references/client/driftwood-pendant-ref.jpg`

**Client's decision (Dec 4, via the coordinator):** the brick corner at the south end of the sofa, against the exposed-brick gallery wall. This replaces the first proposal (the lounge-chair corner).

## How the numbers were measured

Every number below was measured in the blend, using ray casts and mesh-to-mesh distances in the mod's own `check()`. Round 3 integrates the current packages: `v7_dining_ceiling` (apartment-13c @ 2e405dc, the beam ceiling) → `v8_living` (helper O, round 3 @ 024e414) → `v8_cane` → `v8_feature_light`, run on `v5.blend`.

Plan px → m: x = (px − 1051)/100, y = −(py − 1057)/100.

## Spot

| | value |
|---|---|
| Corner | SE corner of the living room: the south end of O's 2.2 m cream sofa (it now ends at y 0.712), in front of the exposed-brick east wall (brick face x 4.467) |
| Hang point | **x 3.940, y 0.800** (plan px 1445, 977) |
| Below it | The sofa's south arm and first seat (0.53 m clear). This is furniture, not a walkway. |
| To the brick | **Paper 0.27 m off the brick** (rule ≥ 0.25). The roots hang toward it and end 0.29 m off it. |

## Support: hung from the beam ceiling

The beam ceiling runs E–W rafters (0.10 × 0.14) at about 0.656 m c/c. The hang point falls between **rafter 09** (y 0.444–0.544) and **rafter 10** (y 1.101–1.201).

- **Why not shift onto a rafter:** shifting onto rafter 09 would put the shade over the slider walkway below 2.0 m. Shifting onto rafter 10 would put it over the middle of the sofa.
- **Noggin:** a **teak noggin** in the rafter section bridges the two rafters at x 3.94.
  - **Fit:** 0.10 × 0.14, `Beam teak aged`, 12 mm bevel. Its length runs along the object's local x and the piece is turned 90°, so the grain runs along it like the rafters'. The top is flush with the rafters (z 2.909), and both ends sit 0.3 mm off the rafter sides.
  - **Hanging:** an antique-brass rose (Ø 64 mm) and eye on its underside (z 2.769), then a 28 mm antique-brass cord grip, then the cord.
- **How the mod decides, at each run:**
  1. A beam or rafter **directly over** the point is used as is. This was tested with a dummy rafter: 0 intersections, 0 floating.
  2. Otherwise, two parallel rafters ≤ 0.75 m apart either side of the point get a noggin (this case).
  3. Otherwise, an antique-brass ceiling canopy (Ø 150 mm) is used.

## Heights

| | z (m) |
|---|---|
| Noggin underside / rose | 2.769 |
| Cord: two-ply twisted cream (#e8dcc4) cotton, about 6.5 mm | 0.20 m visible |
| Shade top (cane collar) | 2.510 |
| **Shade tip (lantern bottom)** | **1.766**, over the sofa end (target 1.6–1.9 over furniture) |
| Lowest root tip | **1.424** (≥ 1.35) |
| Highest point (upper branch) | 2.618; **0.159 m** below the nearest timber (rafter 10; the east wall plate is further away) |
| Light (point, inside) | 2.244 |

**Walkways:**
- **Slider walkway:** the 0.9 m strip along the glazing (y −0.38 … 0.52) leads to the open slider half (x 3.0–4.44). Only the upper shoulder reaches over it, and its lowest point there is **2.04 m** (rule ≥ 2.0).
- **Dining/living route:** nothing hangs over it.

## Pose (review r2)

- **Face:** the branch's photo face looks to **azimuth 200°** (west-south-west, into the room and toward the hero camera).
- **Upper limb:** it now rises only about 6 cm over the shade top, so it reads as a hook, not a stick pointing at the ceiling. It ends in a **split, knobbly tip** (two short diverging stubs), with extra knots along the upper arm.
- **Roots:** they now **hang under gravity**.
  - **Root A:** 0.30 m, 28° below horizontal.
  - **Root B:** 0.42 m, 35° below horizontal.
  - **Shape:** both splay apart (+18° / −14° about the brick normal), with a gentle S-curve and a taper from 25 mm to 15 mm, ±15 % rough.
  - **Distance to the brick:** they end **0.29 m** off it. The fork sits 0.63 m in front of the brick, so 0.30 / 0.42 m roots can only reach 0.10–0.15 m from it by running nearly horizontal, which was exactly the round-2 complaint. The asked lengths and the gravity pose took priority. This also keeps them about 0.25 m clear of O's gallery frames.

## The lantern as built (photo-faithful)

- **Shade.** An inverted teardrop/onion, **0.52 m wide × 0.74 m tall**, widest about 31 % down, with ±2 % hand-made irregularity. Nine dark cane ribs (#5e4630–#7a5a3a) spiral about 112° and stand about 3 mm proud of the paper, which puffs up to about 9 mm between them.
- **Paper (review r2).**
  - **Fibre:** long kozo strands (anisotropic noise, strands about 1 cm wide and 4–8 cm long along the height) plus 2–3 large cloudy density patches, instead of crinkle noise.
  - **Falloff:** thin areas transmit pale peach (#f6d2a8) and thick areas amber (#e09a55). A strong layered build-up at the collar and over the lowest 0.32 m gives a bright peach zone round the bulb that falls about 1–1.5 stops to amber at the collar and tip.
- **Driftwood.** Bleached silver-beige with lengthwise checks. A curvature (pointiness) mask lightens the ridges to silver #cfc8bb and darkens the recesses to #8d8273. Dark crack recesses, ±14 % radius irregularity, a knobbly fork, a thicker cane curl, and **1.20 m** from tip to root end.
- **Light.** One soft point source, r 35 mm, **2700 K**, hidden from camera, **12 W in Blender**. That equals a 2700 K, **about 800 lm** frosted globe (75 W-equivalent). It lights a warm pool on the brick behind and below the shade.

## Other lights in the lantern's view (review r2)

| light | from | to | why |
|---|---|---|---|
| `Living – gallery spot 0 lamp` (rafter 09) | 160 W | **80 W** | washes the brick right behind the lantern and flattened its pool |
| `Living – gallery spot 1 lamp` (rafter 10) | 160 W | **80 W** | same |
| `Living – Light` (the dome's lamp) | 70 W | **28 W** (40 %) | the dome is ambient fill now, not a second statement light |

Original energies are stored on each light object, so a re-run never compounds the factor. The spots belong to the beams package. They were dimmed here because they light the lantern's own backdrop; nothing else of theirs is changed.

## Living dome pendant (moved in round 1, softened in round 2)

- **Position:** it moved along its own living main beam to **(2.755, 2.15)**, over the sandook / seating group. It was raised 0.30 m to a semi-flush fitting (cord 0.06 m, bottom 2.314). Its canopy stays on the beam underside.
- **Diffuser (round 2):** a warm **opal diffuser disc** (Ø 0.65 m, `v8_feature_light dome opal diffuser`) closes its open underside 1.5 mm inside the shell rim, so it no longer reads as a flat white disc.
- **Distance:** 0.80 m from the lantern in plan.

## Corner plant

Plant #22 is removed by O, and the decor package removes it too. My rubber plant only goes in when its footprint is free. With O round 3 the 2.2 m sofa occupies it (0.19 m remains to the walkway), so the plant is **skipped** and logged, and the sofa end anchors the corner. In the chains without the long sofa, it builds the improved plant:
- broad 25 × 12 cm glossy ovals with red-bronze sheaths;
- a #0b4a63 petrol glaze pooling darker.

## Clearances (mesh-to-mesh unless noted)

| to | m | |
|---|---|---|
| Brick: paper / roots | 0.27 / 0.29 | ✔ |
| Nearest timber (rafter 10, wall plate further) | 0.159 | ✔ |
| Gallery spot 1 (rafter 10) / spot 0 | 0.36 / 0.41 | ✔ |
| O's art (kantha panel / Company School botanical, y 0.874–1.334) | ≈ 0.25 | ✔ (see open point 1) |
| Pichwai (frame_02, re-hung by O) | 0.26 | ✔ |
| Sofa (cushion) | 0.53 | ✔ |
| Curtains | 0.84 | ✔ |
| Dome pendant, in plan | 0.80 | ✔ |
| Lounge chairs | 1.79 | ✔ |

`check()`: **0 intersections**, **0 floating parts**. Contact chain: rafters 09/10 → noggin → rose / eye / grip → cord → collar, ribs and paper; the branch is lashed to the cord and rests on the ribs; the cane tendril grows from the branch; the diffuser sits on the dome shell. **Idempotent:** a second run rebuilds the same 10 objects, removes nothing new and re-applies the same dimming.

## Deletions (round-2 integration check)

The mod deletes art only when all three hold:
- it is within **0.6 m (plan) of the hang point**;
- its name does not start with `v8_`;
- it is not listed as created, moved or kept in `v8_living.json`.

**On O round 3 the mod deletes nothing.** Frame_01, frame_01.001, the old ornate mirror, Plant #22 and floor lamp #21 are all removed by O. Everything O placed or moved is protected and untouched: the Pichwai (frame_02), the kantha panel, the Company School botanical, the arched mirror, and all v8_living objects.

## Views

| file | camera | content |
|---|---|---|
| `01_hero.jpg` (dusk) / `02_day.jpg` | (0.60, 1.85), eye height 1.6 m, 24 mm, level, looking ESE (az −5°), shift 0.03 | the lantern on the right thirds line against the brick, the rose and noggin in frame with the beam ceiling above, O's gallery and arched mirror to the left, the sofa below, the curtain under 20 % of the width; the dimmed dome sits whole at the top-left; 01 has a dusk sky (sun off, sky ×0.04) |
| `03_detail.jpg` | (1.75, −0.05), 1.62 m, 35 mm | the shade, fibres, ribs, split tip, hanging roots, noggin, cord and grip against the brick |
| `04_context.jpg` | (2.30, 4.85), 1.5 m, 24 mm, foyer route | the whole room: lantern against the brick, the dome softened and dimmed over the seating |

## Note for the client

Your driftwood lantern hangs in the brick corner at the end of the sofa. It is fixed to a short teak piece between two of the new ceiling rafters, on an antique-brass rose and a twisted cream cotton cord. The bottom of the paper shade is at about 1.77 m over the sofa end, so nobody walks under it, and the roots hang down toward the brick the way they do in your photo. The paper now glows peach round the bulb and warms to amber at the top and tip, and the lantern throws a warm pool on the brick. We turned down the two picture lights beside it and the big paper dome, which also has a soft diffuser underneath now, so the lantern is the brightest thing in the corner.

## Open points

1. **O's art vs plain brick:** O's kantha panel and Company School botanical (y 0.874–1.334) hang on the brick directly behind the lantern, so its backdrop is not plain brick. The roots now hang about 0.25 m clear of them. Waiting for the coordinator's decision: (A) O moves that column north (south edge at y ≥ 1.30), or (B) keep it as it is.
2. **Plant:** it is skipped while the 2.2 m sofa occupies the corner (logged). Decor max-2 count: no rubber plant and no petrol pot are added in this configuration.
3. **Skirting:** the brick/floor junction behind the sofa end is not in any preview frame. Skirting belongs to the skirting package.
4. **Previews:** the renders set every interior light, and every plain emissive bulb, lens or LED, to about 2700 K for preview only (a stand-in for v8_lighting).
