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
| Shade top (collar) | 2.360 |
| **Shade tip (lantern bottom)** | **1.616**, over the sofa end (target 1.6–1.9 over furniture; lowered in r4 so the branch clears the wall plate on screen) |
| Lowest root tip | **1.357** (≥ 1.35) |
| Highest point (upper branch) | 2.432; 0.204 m below the nearest timber |
| Light (point, inside) | 2.094 |

**Walkways:**
- **Slider walkway:** the 0.9 m strip along the glazing (y −0.38 … 0.52) leads to the open slider half (x 3.0–4.44). **Nothing hangs over it** (r4). The walkway line is y 0.46, the living package's measured slider approach.
- **Dining/living route:** nothing hangs over it.

## Pose (round 4)

- **Face:** the branch's photo face looks to **azimuth 215°** (turned 15° from r3), so the upper hook angles toward the room.
- **Upper arm:** the tip is lowered about 0.13 m and brought about 0.15 m toward the room, so it hooks over the collar and shows its length rather than its end. It ends in a split, knobbly tip.
- **Height:** the whole lantern hangs 0.15 m lower than in r3 (shade tip 1.62 m). Seen from eye height, a branch passing over the shade top otherwise always reads against the wall plate. The geometry leaves no other way to get ≥ 25 px of brick under the plate.
- **Shoulder:** the branch's south shoulder is pulled in about 0.04 m. It is also turned toward the wall, so nothing hangs over the slider approach.
- **Roots:** each leaves the fork fairly flat, then falls at **52–54°** over its last 60 %, with one kink each.
  - **Root A:** 0.38 m, splayed **+25°**.
  - **Root B:** 0.34 m, splayed **−25°**.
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

- **Position:** the living package places it (O r6: (2.755, 1.85), bottom 2.01 m), and this mod does not move it.
- **What this mod does:** it dims its lamp to **6 W** and closes its underside with a dense warm opal diffuser (diffuse #c9b08a, transmission #4a3a26). The diffuser is parented to the dome, so it follows any re-hang.
- **Previews only:** the dome and its lamp are slid **0.8 m further along the beam**, as the coordinator asked O to do. Nothing is saved; this stands in until O's move lands.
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

## Views (round 4; every camera chosen by projection)

Each camera passes four projection checks:
- 0 lantern vertices over any gallery piece;
- 0 dome vertices in frame (except 04);
- at least 25 px of brick between the wall plate's underside and the nearest driftwood (01 and 03);
- the mirror whole or fully out.

The preview-only dome shift (+0.8 m along its beam, see below) is included.

| file | camera | WB | result |
|---|---|---|---|
| `01_hero.jpg` (dusk) / `02_day.jpg` (lantern at 40 %) | (0.90, 0.75), 1.60 m, 28 mm, level, az +4°, shift 0.03, frontal from the dining edge | 3000 K / 5000 K | lantern centred against plain brick, plate gap **32 px**, O's gallery and mirror whole to the left, curtain 19 % |
| `03_detail.jpg` | (0.60, 0.75), 1.62 m, 45 mm, az 0°, shift 0.15 | 3000 K | the shade, fibres, ribs, branch hook, kinked roots, cord and rose against plain brick, plate gap **57 px** |
| `04_context.jpg` | (2.60, 4.85), 1.5 m, 24 mm, az −84°, foyer route | 3000 K | the lantern on the left thirds line against the brick; the dome whole and about 2 stops under the lantern |

## Render samples (round 4: target albedo → sampled render hex)

All four previews come from **one build**: v5 → v8_wallfix @c56cdeb → v7 → v8_living O r6 @6ee4f79 → v8_cane → this mod (commit 38a0ad4). The stale images were overwritten.

**How sampled:** a 3 × 3 average at a face-on, ray-checked vertex. Raw data: `hex_samples.json`.

**White balance (STYLE 6b23080 neutral test, `grade.json`):**

| view | WB | median R−B of bright, low-saturation pixels (n) |
|---|---|---|
| 01_hero | 3000 K | +34 (1437) |
| 02_day | 5000 K | daylight view |
| 03_detail | 3000 K | +34 (2955) |
| 04_context | 3000 K | +44 (1250) |

| object | target | 01 (3000 K) | 02 (5000 K) | 03 (3000 K) | 04 (3000 K) |
|---|---|---|---|---|---|
| paper hot zone (bulb height) | #f6d2a8 thin, peach | #f6e8d8 | #e6be73 | #f5e8da | #f3e6d6 |
| paper toward tip | #e09a55 thick, amber | #d9ad8c | #ba6f2b | #dbaf8c | #d8aa88 |
| cane rib | #5e4630–#7a5a3a (stained bamboo splines) | #967868 | #865621 | #704d3c | #bea08b |
| driftwood (upper limb, lit top) | #b9b1a3 (ridges #cfc8bb) | #5e2d1e | #4c210d | #572d1d | — |
| driftwood (descending limb) | #b9b1a3 | #8c5d45 | #703e1a | #95684e | hidden/out |
| cord | #e8dcc4 (2-ply, 6.5 mm) | #684439 | #603924 | #7b5643 | #4f3128 |
| noggin underside | Beam teak aged (shared) | #3e150f | #280d03 | #3c140d | #3a140d |
| dome opal diffuser (underside) | #c9b08a, translucent #4a3a26; dome lamp 6 W | hidden/out | hidden/out | hidden/out | #92694d |
| brick beside shade | (not mine) lantern pool | #5c3929 | #482614 | #5e382b | #572b1f |
| brick far (y 0.2, z 1.0) | (not mine) reference | #482a20 | #482714 | hidden/out | #3f271d |

**Notes on the samples:**
- **Dome vs lantern (04):** the dome underside reads #92694d against the lantern hot zone #f3e6d6, about 2 stops lower (target ≥ 1.5).
- **02 daylight:** the lantern runs at 40 %.
- **Driftwood:** it reads warm tan because only the lantern lights it; the albedo is true (accepted by review r3).
- **Cord:** it is only a few pixels wide, so the sample mixes in the dark beam behind it.

## Note for the client

Your driftwood lantern hangs in the brick corner at the end of the sofa. It is fixed to a short teak piece between two of the new ceiling rafters, on an antique-brass rose and a twisted cream cotton cord. The bottom of the paper shade is at about 1.77 m over the sofa end, so nobody walks under it, and the roots hang down toward the brick the way they do in your photo. The paper now glows peach round the bulb and warms to amber at the top and tip, and the lantern throws a warm pool on the brick. We turned down the big paper dome, which also has a soft diffuser underneath now, so the lantern is the statement light in the corner.

## Open points

1. **O's art vs plain brick:** resolved. O round 6 keeps the gallery north of y 1.07, so the lantern hangs against plain brick, with the nearest art 0.198 m away and no on-screen overlap in any view. The cane curl is a tighter loop close to the fork, lifted about 0.1 m, so it crosses neither the kalamkari nor the kantha panel on screen. The detail camera now sits on the hero's sightline (40 mm), where no lantern part projects onto any gallery piece. The mod deletes nothing on O rounds 3–6.
2. **Plant:** it is skipped while the 2.2 m sofa occupies the corner (accepted by the coordinator; the sofa end anchors the corner). No rubber plant and no petrol pot are added.
3. **Skirting:** the brick/floor junction behind the sofa end is not in any preview frame. Skirting belongs to the skirting package.
4. **Previews:** the renders set every interior light, and every plain emissive bulb, lens or LED, to about 2700 K for preview only (a stand-in for v8_lighting). The global render grade is on: camera white balance 3500 K (STYLE.md @0db415c). All albedos are at their true colours, with no pre-compensation.
