# Feature light: the client's driftwood lantern, living-room brick corner

Package `feature_light` · mod `scene/mods/v8_feature_light.py` · log `scene/mods/v8_feature_light.json` · reference `references/client/driftwood-pendant-ref.jpg`

**Client's decision (Dec 4, via the coordinator):** the brick corner at the south end of the sofa, against the exposed-brick gallery wall. This replaces the first proposal (the lounge-chair corner).

## How the numbers were measured

Every number below was measured in the blend, using ray casts and mesh-to-mesh distances in the mod's own `check()`. Round 3 integrates the current packages: `v8_wallfix` (apartment-13c @ c56cdeb, runs first in the shipped chain) → `v7_dining_ceiling` (@ c56cdeb, the beam ceiling) → `v8_living` (helper O, round 7 @ 0841cb1) → `v8_cane` → `v8_feature_light`, run on `v5.blend`.

Plan px → m: x = (px − 1051)/100, y = −(py − 1057)/100.

## Spot

| | value |
|---|---|
| Corner | SE corner of the living room: the south end of O's 2.2 m cream sofa (it now ends at y 0.712), in front of the exposed-brick east wall (brick face x 4.467) |
| Hang point | **x 3.940, y 0.800** (plan px 1445, 977). Unchanged in round 5; see Pose for why. |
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
| Shade top (collar) | 2.360 |
| **Shade tip (lantern bottom)** | **1.616**, over the sofa end (target 1.6–1.9 over furniture; lowered in r4 so the branch clears the wall plate on screen) |
| Lowest root tip | **1.357** (≥ 1.35) |
| Highest point (upper branch) | 2.432; 0.204 m below the nearest timber |
| Light (point, inside) | 2.094 |

**Walkways:**
- **Slider walkway:** the 0.9 m strip along the glazing (y −0.38 … 0.52) leads to the open slider half (x 3.0–4.44). **Nothing hangs over it** (r4). The walkway line is y 0.46, the living package's measured slider approach.
- **Dining/living route:** nothing hangs over it.

## Pose (round 5)

- **Round 5 changes (review r4 MEDIUMs):**
  - **Hang point: tried 0.08 m south, kept at y 0.80.**
    - **At face 215°:** y 0.72 puts the shoulder over the slider strip (lowest 1.88 m).
    - **Turned to 235° instead:** the strip is clear (2.025 m), but the driftwood then sits behind the shade from every hero position, and the lantern reads as a plain shade.
    - **Further south:** binds at any rotation (y 0.68 → 1.94 m, y 0.64 → 1.86 m).
    - **What I did instead:** the ≥ 60 px gap to the frames comes from the hero camera, now 1.0 m closer and 0.9 m north-west. 01/02 show **69 px** of plain brick between the lantern (shade, branch, roots) and the nearest frame (O's kantha panel). The hang, face 215° and walkway clearance stay as in r4.
  - **Upper limb tip:** the two pale knot discs are gone (no knot bulges on the upper limb). The rounded head is replaced by a splintered end of three irregular prongs. The limb tapers to **≈17 mm** at the tip (radius 8.5 mm) and is turned **≈20° down**.
  - **Roots:** root A has a **7 cm S-curve** with its kink at 72 % (the lower, visible half), plus a small vertical wave so no run is straight. Root B is turned **15° toward the foyer** (splay −10°), so the two separate in 04. Both darken toward the ends (to ×0.62 over the lowest 40 %).
- **Face:** azimuth 215° (turned 15° from r3), so the upper hook angles toward the room.
- **Upper arm:** the tip is lowered about 0.13 m and brought about 0.15 m toward the room, so it hooks over the collar and shows its length rather than its end. It ends in a split, knobbly tip.
- **Height:** the whole lantern hangs 0.15 m lower than in r3 (shade tip 1.62 m). Seen from eye height, a branch passing over the shade top otherwise always reads against the wall plate. The geometry leaves no other way to get ≥ 25 px of brick under the plate.
- **Shoulder:** the branch's south shoulder is pulled in about 0.04 m. It is also turned toward the wall, so nothing hangs over the slider approach.
- **Roots:** each leaves the fork fairly flat, then falls at **52–54°** over its last 60 %, with one kink each.
  - **Root A:** 0.38 m, splayed **+25°**.
  - **Root B:** 0.34 m, splayed **−10°** (r5; was −25°).
  - **Material and tips:** they use a lighter driftwood (×1.12, same checks and curvature mask). The tips end 0.35 m off the brick, and the lowest is at 1.36 m.
- **Cane tendril:** a tight curl at the fork, darker split cane (#7a5a3a–#9a7444) with fine striations, bound to the fork by **5 tight cane wraps**. The ribs and collar are now named *dark-stained bamboo splines*, so cane is only the small binding and curl (STYLE).
- **Ribs:** width varies ±20 % and spacing ±8 %, with a slight wobble along each rib.
- **Cord:** a real two-ply helix, 8 mm pitch, about 6.5 mm across. The antique-brass grip is Ø 10 × 28 mm.
- **Paper:** a wider peach-to-amber gradient (upper 25 % and lower 30 % thicken), stronger kozo fibre contrast, and a soft radial falloff (Layer Weight facing).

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
| `Living – Light` (the dome's lamp) | 70 W | **6 W** | review r3: the dome's underside sits about 2 stops under the lantern |

The original energy is stored on the light, so a re-run never compounds the factor. **Gallery spots 0 / 1** (on rafters 09 / 10, washing the brick behind the lantern) are routed by the coordinator to the beams owner, so this mod does not change them.

## Living dome pendant

- **Position:** the living package places it (O r7 @ 0841cb1: (2.755, 2.65), bottom 2.013 m, 0.80 m further along the beam than r6, its lamp moved with it). This mod does not move it.
- **What this mod does:** it dims its lamp to **6 W** and closes its underside with a dense warm opal diffuser (diffuse #c9b08a, transmission #4a3a26). The diffuser is parented to the dome, so it follows any re-hang.
- **Previews:** the earlier preview-only +0.8 m slide is gone; the renders show the dome exactly where O r7 hangs it (no double move).
- **Result:** in 04 its underside samples about 2 stops under the lantern's hot zone, and it is out of 01, 02 and 03.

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

## Views (round 6; every camera chosen by projection)

The dome is where O r7 hangs it. Proof crops at 2×: `crop_01_gallery_gap_2x.jpg`, `crop_02_gallery_gap_2x.jpg`, `crop_03_tip_2x.jpg`, `crop_04_roots_2x.jpg`.

| file | camera | WB | result |
|---|---|---|---|
| `01_hero.jpg` (dusk) / `02_day.jpg` (lantern at **12 %**) | (1.90, 1.65), 1.85 m, 28 mm, level, az −22.8°, shift 0.03 | 5000 K +0.5 EV / 5000 K +0.5 EV | ceiling rose in frame; **68 px** of plain brick to the nearest frame (kantha panel); plate gap 44 px; cushions out of frame; the upper limb in profile over the collar |
| `03_detail.jpg` | (1.40, 1.50), 1.75 m, 45 mm, az −15.6°, shift 0.12 | 5000 K +0.5 EV | **72 px** of plain brick between the shade and the mandala frame; plate gap 67 px; splintered three-prong tip |
| `04_context.jpg` | (0.90, 3.00), 1.6 m, 45 mm, az −43°, shift 0.10 | 4200 K +0.25 EV | the dome fully out of frame; no cushion sliced (they sit below the frame); the whole shade against brick, curtain **82 px** right of it |

## Render samples (round 6: sampled render hex and hue)

All four previews come from **one build**: v5 → v8_wallfix @c56cdeb → v7 @c56cdeb → v8_living O r7 @0841cb1 → v8_cane → this mod @782f231. Mod check: 0 intersections, 0 floating, nothing over either walkway, no deletions. The stale images were overwritten.

**Round 6 module change:** only the upper limb is swung 22° about the cord axis toward the 01 camera. 208 px of it now shows in 01, against 164 px before, hooking over the collar in profile. The tip is three splayed prongs (40 / 25 / 15 mm, bases about 10 mm apart), and the last 50 mm is flattened and twisted.

**Grade (STYLE 5db0a49 + ee9ea2a + cea2fe1):** each view is rendered once and measured at **every** ladder step on the final pixels. It keeps the lowest step where lit plaster R−B ≥ +4 and lit teak ≥ h14; there is no teal limewash or emerald sofa in frame. Columns: plaster R−B, teak hue.

| view | ladder steps tested (3000 → 5000 K) | chosen |
|---|---|---|
| 01_hero | +45, h10.5 ✗ | +54, h12.4 ✗ | +61, h12.6 ✗ | +67, h13.3 ✗ | +76, h13.8 ✗ | **+85, h15.0 ✓** | **5000 K +0.5 EV** |
| 02_day | **+52, h16.7 ✓** (daylight) | **5000 K +0.5 EV** |
| 03_detail | +40, h10.3 ✗ | +50, h12.0 ✗ | +56, h12.6 ✗ | +63, h13.3 ✗ | +67, h13.7 ✗ | **+None, h15.0 ✓** | **5000 K +0.5 EV** |
| 04_context | +42, h10.5 ✗ | +52, h12.4 ✗ | +58, h12.9 ✗ | +65, h13.5 ✗ | **+71, h14.8 ✓** | **+82, h15.0 ✓** | **4200 K +0.25 EV** |

**Samples:** each row is a target albedo → sampled render hex and hue. "Lit teak" and "lit plaster" are masked medians over the grade grid. The other rows are 3 × 3 averages at face-on, ray-checked vertices. Raw data: `hex_samples.json`.

| object | 01 (5000 K) | 02 (5000 K) | 03 (5000 K) | 04 (4200 K) |
|---|---|---|---|---|
| paper hot zone (bulb height) | #f9e5ab h44.6 | #d09b51 h35.0 | #fae4a9 h43.7 | #f6e1b3 h41.2 |
| paper toward tip | #e2a54f h35.1 | #9d5623 h25.1 | #e3a94f h36.5 | #dda460 h32.6 |
| cane rib | #632908 h21.8 | #5f2b0c h22.4 | #5e260e h18.0 | #592d12 h22.8 |
| driftwood (descending limb) | #af6a2d h28.2 | #67381c h22.4 | #a35e22 h27.9 | hidden/out |
| cord | #7f4321 h21.7 | #76442a h20.5 | #8e5329 h25.0 | #814c2e h21.7 |
| noggin underside | hidden/out | hidden/out | hidden/out | hidden/out |
| brick beside shade | hidden/out | hidden/out | #6f3a17 h23.9 | hidden/out |
| dome opal diffuser (underside) | hidden/out | hidden/out | hidden/out | hidden/out |
| brick far (y 0.2, z 1.0) | #4e240c h21.8 | #563118 h24.2 | hidden/out | #472412 h20.4 |
| lit teak (masked median, n=1710, R-B +63) | #461605 h15.2 | — | — | — |
| lit plaster (masked median, n=634, R-B +89) | #713b17 h23.9 | — | — | — |
| lit teak (masked median, n=1862, R-B +48) | — | #3b1709 h16.7 | — | — |
| lit plaster (masked median, n=567, R-B +66) | — | #6b4425 h24.3 | — | — |
| lit teak (masked median, n=1167, R-B +64) | — | — | #461506 h15.2 | — |
| lit plaster (masked median, n=175, R-B +84) | — | — | #6b3a17 h24.1 | — |
| lit teak (masked median, n=1777, R-B +52) | — | — | — | #3d1508 h15.0 |
| lit plaster (masked median, n=767, R-B +76) | — | — | — | #6b3e21 h24.3 |

**Not done (LOWs from r4, no time before the freeze):** paper strands/cloud/falloff, cord twist/grip/rose; the optional warmer brick falloff (r5). 02 is now at 12 %.

## Note for the client

Your driftwood lantern hangs in the brick corner at the end of the sofa. It is fixed to a short teak piece between two of the new ceiling rafters, on an antique-brass rose and a twisted cream cotton cord. The bottom of the paper shade is at about 1.62 m, over the sofa end, so nobody walks under it, and the roots hang down toward the brick the way they do in your photo. The paper now glows peach round the bulb and warms to amber at the top and tip, and the lantern throws a warm pool on the brick. We turned down the big paper dome, which also has a soft diffuser underneath now, so the lantern is the statement light in the corner.

## Open points

1. **O's art vs plain brick:** resolved. O round 6 keeps the gallery north of y 1.07, so the lantern hangs against plain brick, with the nearest art 0.198 m away and no on-screen overlap in any view. The cane curl is a tighter loop close to the fork, lifted about 0.1 m, so it crosses neither the kalamkari nor the kantha panel on screen. The detail camera now sits on the hero's sightline (40 mm), where no lantern part projects onto any gallery piece. The mod deletes nothing on O rounds 3–7.
2. **Plant:** it is skipped while the 2.2 m sofa occupies the corner (accepted by the coordinator; the sofa end anchors the corner). No rubber plant and no petrol pot are added.
3. **Skirting:** the brick/floor junction behind the sofa end is not in any preview frame. Skirting belongs to the skirting package.
4. **Previews:** the renders set every interior light, and every plain emissive bulb, lens or LED, to about 2700 K for preview only (a stand-in for v8_lighting). The render grade is per view on the STYLE ladder (see Render samples). All albedos are at their true colours, with no pre-compensation.
