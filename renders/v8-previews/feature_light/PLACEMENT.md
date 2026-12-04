# Feature light: the client's driftwood lantern, living-room brick corner

Package `feature_light` · mod `scene/mods/v8_feature_light.py` · log `scene/mods/v8_feature_light.json` · reference `references/client/driftwood-pendant-ref.jpg`

**Client's decision (Dec 4, via the coordinator):** the brick corner at the south end of the sofa, against the exposed-brick gallery wall. This replaces the first proposal (the lounge-chair corner).

## How the numbers were measured

Every number below was measured in the blend, using ray casts and mesh-to-mesh distances in the mod's own `check()`. Round 3 integrates the current packages: `v8_wallfix` (apartment-13c @ c56cdeb, runs first in the shipped chain) → `v7_dining_ceiling` (@ c56cdeb, the beam ceiling) → `v8_living` (helper O, round 6 @ 6ee4f79) → `v8_cane` → `v8_feature_light`, run on `v5.blend`.

Plan px → m: x = (px − 1051)/100, y = −(py − 1057)/100.

## Spot

| | value |
|---|---|
| Corner | SE corner of the living room: the south end of O's 2.2 m cream sofa (it now ends at y 0.712), in front of the exposed-brick east wall (brick face x 4.467) |
| Hang point | **x 3.940, y 0.800** (plan px 1445, 977) |
| Below it | The sofa's south arm and first seat (0.53 m clear). This is furniture, not a walkway. |
| To the brick | **Paper 0.27 m off the brick** (rule ≥ 0.25). The roots drape toward it and end **0.12 m** off it. |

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
| Lowest root tip | **1.402** (≥ 1.35) |
| Highest point (upper branch) | 2.618; **0.159 m** below the nearest timber (rafter 10; the east wall plate is further away) |
| Light (point, inside) | 2.244 |

**Walkways:**
- **Slider walkway:** the 0.9 m strip along the glazing (y −0.38 … 0.52) leads to the open slider half (x 3.0–4.44). Only the upper shoulder reaches over it, and its lowest point there is **2.04 m** (rule ≥ 2.0).
- **Dining/living route:** nothing hangs over it.

## Pose (review r2)

- **Face:** the branch's photo face looks to **azimuth 200°** (west-south-west, into the room and toward the hero camera).
- **Upper limb:** it now rises only about 6 cm over the shade top, so it reads as a hook, not a stick pointing at the ceiling. It ends in a **split, knobbly tip** (two short diverging stubs), with extra knots along the upper arm.
- **Roots (review r2 + coordinator):** they **drape under gravity**. Each leaves the fork fairly flat toward the brick and steepens to its tip, with a gentle S-curve and a taper from 25 mm to 15 mm, ±15 % rough.
  - **Root A:** 0.54 m, 12° → 42° below horizontal, splayed +12°.
  - **Root B:** 0.60 m, 14° → 44°, splayed −12°.
  - **Tips:** they end **0.12 m off the brick** (0.10–0.15 asked) and the lowest is at 1.40 m. They are longer than the photo's 0.30 / 0.42 m because the fork sits 0.63 m in front of the brick.

## The lantern as built (photo-faithful)

- **Shade.** An inverted teardrop/onion, **0.52 m wide × 0.74 m tall**, widest about 31 % down, with ±2 % hand-made irregularity. Nine dark cane ribs (#5e4630–#7a5a3a) spiral about 112° and stand about 3 mm proud of the paper, which puffs up to about 9 mm between them.
- **Paper (review r2).**
  - **Fibre:** long kozo strands (anisotropic noise, strands about 1 cm wide and 4–8 cm long along the height) plus 2–3 large cloudy density patches, instead of crinkle noise.
  - **Falloff:** thin areas transmit pale peach (#f6d2a8) and thick areas amber (#e09a55). A strong layered build-up at the collar and over the lowest 0.32 m gives a bright peach zone round the bulb that falls about 1–1.5 stops to amber at the collar and tip.
- **Driftwood.** Bleached silver-beige with lengthwise checks. A curvature (pointiness) mask lightens the ridges to silver #cfc8bb and darkens the recesses to #8d8273. Dark crack recesses, ±14 % radius irregularity, a knobbly fork, a thicker cane curl, and **1.22 m** from tip to root end.
- **Light.** One soft point source, r 35 mm, **2700 K**, hidden from camera, **12 W in Blender**. That equals a 2700 K, **about 800 lm** frosted globe (75 W-equivalent). It lights a warm pool on the brick behind and below the shade.

## Other lights in the lantern's view (review r2)

| light | from | to | why |
|---|---|---|---|
| `Living – Light` (the dome's lamp) | 70 W | **28 W** (40 %) | the dome is ambient fill now, not a second statement light |

The original energy is stored on the light, so a re-run never compounds the factor. **Gallery spots 0 / 1** (on rafters 09 / 10, washing the brick behind the lantern) are routed by the coordinator to the beams owner, so this mod does not change them.

## Living dome pendant

- **Position:** from O round 5 the pendant's place belongs to the living package. O slides it along the living beam to **(2.755, 1.85)**, over the sandook, bottom 2.01 m. Because `v8_living.json` lists it as moved, this mod leaves its position and height alone (logged).
- **What this mod still does:**
  - adds a warm **opal diffuser disc** (Ø 0.65 m, `v8_feature_light dome opal diffuser`) across the open underside, 1.5 mm inside the rim, so it no longer reads as a white disc (review r2);
  - dims its light `Living – Light` to 40 % (70 → 28 W). The original is stored, so a re-run never compounds the factor.
- **Framing:** it is kept out of the hero (01/02). In the context view (04) it sits whole over the seating.

## Corner plant

Plant #22 is removed by O, and the decor package removes it too. My rubber plant only goes in when its footprint is free. With O round 3 the 2.2 m sofa occupies it (0.19 m remains to the walkway), so the plant is **skipped** and logged, and the sofa end anchors the corner. In the chains without the long sofa, it builds the improved plant:
- broad 25 × 12 cm glossy ovals with red-bronze sheaths;
- a #0b4a63 petrol glaze pooling darker.

## Clearances (mesh-to-mesh unless noted)

| to | m | |
|---|---|---|
| Brick: paper / roots | 0.27 / 0.29 | ✔ |
| Nearest timber (rafter 10, wall plate further) | 0.159 | ✔ |
| Gallery spot 1 (rafter 10) / spot 0 | 0.36 / 0.41 | ✔ (dimming routed to the beams owner) |
| O's gallery (round 6: kalamkari y 1.07–1.43, z 1.12–1.62; kantha panel same column, z 1.68–2.00; Pichwai; arched mirror) | kalamkari **0.198** (3D) | ✔ ≥ 0.12; the shade (y 0.54–1.06) has plain brick behind it. **Image check:** in every camera, 0 lantern vertices project onto any gallery piece (kalamkari, kantha panel, Pichwai, mirror) |
| Sofa | 0.63 | ✔ |
| Curtains | 0.84 | ✔ |
| Dome pendant, in plan | 0.80 | ✔ |
| Lounge chairs | 1.79 | ✔ |

`check()`: **0 intersections**, **0 floating parts**. Contact chain: rafters 09/10 → noggin → rose / eye / grip → cord → collar, ribs and paper; the branch is lashed to the cord and rests on the ribs; the cane tendril grows from the branch; the diffuser sits on the dome shell. **Idempotent:** a second run rebuilds the same 10 objects, removes nothing new and re-applies the same dimming.

## Deletions (round-2 integration check)

The mod deletes art only when all three hold:
- it is within **0.6 m (plan) of the hang point**;
- its name does not start with `v8_`;
- it is not listed as created, moved or kept in `v8_living.json`.

**On O rounds 3, 4 and 5 the mod deletes nothing.** Frame_01, frame_01.001, the old ornate mirror, Plant #22 and floor lamp #21 are all removed by O. Everything O placed or moved is protected and untouched: the Pichwai (frame_02), the kantha panel, the Company School botanical, the arched mirror, and all v8_living objects.

## Views

| file | camera | content |
|---|---|---|
| `01_hero.jpg` (dusk, WB 3500 K) / `02_day.jpg` (daylight, WB 5000 K) | (1.20, 0.20), eye height 1.6 m, 28 mm, level, looking east (az +2°), shift 0.06, from the slider side | the lantern on the left thirds line against plain brick, the noggin and rose in frame, O's gallery to the left, the sofa end below; **the dome is out of frame**: O round 5 hangs it at bottom 2.01 m beside the lantern, and every dining-side frame showed two pendants side by side (checked by projection); 01 has a dusk sky |
| `03_detail.jpg` | (1.40, 0.30), 1.62 m, 40 mm, shift 0.20, along the hero sightline (az +8.1°), WB 3500 K | the shade, fibres, ribs, branch hook, draped roots, cord and rose against plain brick. Chosen by projection so that no lantern vertex falls on any gallery piece and the dome is out of frame |
| `04_context.jpg` | (2.30, 4.85), 1.5 m, 24 mm, foyer route, WB 3500 K | the whole room: lantern against the brick, the dome softened and dimmed over the seating |

## Render samples (coordinator rule: target albedo → sampled render hex)

All four previews come from **one build**: v5 → v8_wallfix @c56cdeb → v7 → v8_living O r6 @6ee4f79 → v8_cane → this mod (commit af595a1). The stale images were replaced.

**How sampled:** a 3 × 3 pixel average at a face-on, camera-visible vertex (ray-checked), at 1280 × 800. Raw data: `hex_samples.json`.

**Per-camera WB:** 01_hero 3500 K, 02_day 5000 K, 03_detail 3500 K, 04_context 3500 K.

| object (material) | target albedo / colour | 01_hero (3500 K) | 02_day (5000 K) | 03_detail (3500 K) | 04_context (3500 K) | note |
|---|---|---|---|---|---|---|
| paper, hot zone at bulb height | thin transmission #f6d2a8 | #f8e9d0 | #f6de9f | #f8ead0 | #f8e7cb | glowing; bright peach-cream |
| paper toward the tip | thick transmission #e09a55 | #cc9767 | #c78238 | #dca46c | #daa26f | ✔ falls off about 1–1.5 stops to amber |
| cane rib | #5e4630–#7a5a3a | #5e3d22 | #683c0e | #623217 | #c7a582 | ✔ dark spirals. In 04 the sample sits where the rib is lit from inside / seen against the glow |
| driftwood, upper limb (lit top) | #b9b1a3 (ridges #cfc8bb, recesses #8d8273) | #743e24 | #6d3414 | #763e21 (peak #af673f on the lit band) | #563023 | lit only by the lantern's own 2700 K glow from a few cm away and seen under WB 3500 K, so it reads warm tan; the albedo is the true silver-beige, not compensated (STYLE rule) |
| driftwood, descending limb (side facing away from the lantern) | same | #7a4428 | #733b17 | #6d3f21 | — | shadow side |
| twisted cotton cord (6.5 mm) | #e8dcc4 | #9c5d3a | #905126 | #97613e | — | only 3–4 px wide; the 3 × 3 sample mixes in the teak beam behind it |
| teak noggin underside (`Beam teak aged`, shared) | the rafters' material | #541e10 | #421303 | #4e1b0e | #572210 | matches the rafters (same shared material, grain along the length) |
| dome opal diffuser | #d8c6a6 (translucent, lamp at 40 %) | out of frame | out of frame | out of frame | #f7e4c3 | lit from inside; a soft warm glow, not a white disc |
| brick beside the shade vs brick far (not mine; shows the lantern's pool) | — | #663b26 vs #462412 | #653316 vs #49230f | #6e4229 | #662e1a vs #412216 | ✔ the warm pool on the brick round the lantern is visible |

## Note for the client

Your driftwood lantern hangs in the brick corner at the end of the sofa. It is fixed to a short teak piece between two of the new ceiling rafters, on an antique-brass rose and a twisted cream cotton cord. The bottom of the paper shade is at about 1.77 m over the sofa end, so nobody walks under it, and the roots hang down toward the brick the way they do in your photo. The paper now glows peach round the bulb and warms to amber at the top and tip, and the lantern throws a warm pool on the brick. We turned down the big paper dome, which also has a soft diffuser underneath now, so the lantern is the statement light in the corner.

## Open points

1. **O's art vs plain brick:** resolved. O round 6 keeps the gallery north of y 1.07, so the lantern hangs against plain brick, with the nearest art 0.198 m away and no on-screen overlap in any view. The cane curl is a tighter loop close to the fork, lifted about 0.1 m, so it crosses neither the kalamkari nor the kantha panel on screen. The detail camera now sits on the hero's sightline (40 mm), where no lantern part projects onto any gallery piece. The mod deletes nothing on O rounds 3–6.
2. **Plant:** it is skipped while the 2.2 m sofa occupies the corner (accepted by the coordinator; the sofa end anchors the corner). No rubber plant and no petrol pot are added.
3. **Skirting:** the brick/floor junction behind the sofa end is not in any preview frame. Skirting belongs to the skirting package.
4. **Previews:** the renders set every interior light, and every plain emissive bulb, lens or LED, to about 2700 K for preview only (a stand-in for v8_lighting). The global render grade is on: camera white balance 3500 K (STYLE.md @0db415c). All albedos are at their true colours, with no pre-compensation.
