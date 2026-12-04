# Feature light: the client's driftwood lantern, living-room brick corner

Package `feature_light` · mod `scene/mods/v8_feature_light.py` · log `scene/mods/v8_feature_light.json` · reference `references/client/driftwood-pendant-ref.jpg`

**Client's decision (Dec 4, via the coordinator):** the brick corner at the south end of the sofa, against the exposed-brick gallery wall. Floor lamp #21 by the lounge chair stays. This replaces the first proposal (the lounge-chair corner).

## How the numbers were measured

Every number below was measured in the blend, using ray casts and mesh-to-mesh distances in the mod's own `check()`.

The chain was: `v7_dining_ceiling` (apartment-13c @ 2e405dc, the continuous beam ceiling over dining, family and living) → `v8_living` → `v8_cane` → `v8_feature_light`, run on `v5.blend`.

Plan px → m: x = (px − 1051)/100, y = −(py − 1057)/100.

## Spot

| | value |
|---|---|
| Corner | SE corner of the living room: the south end of the cream sofa, in front of the exposed-brick east wall (brick face x 4.467) |
| Hang point | **x 3.940, y 0.800** (plan px 1445, 977) |
| Below it | This package's own corner plant (top 1.17 m) and the sofa's south end. This is furniture, not a walkway. |
| To the brick | **Paper 0.27 m off the brick** (rule ≥ 0.25). The root tendrils trail back to 4 cm off it. |

## Support: hung from the beam ceiling

The beam ceiling runs E–W rafters (0.10 × 0.14) at about 0.656 m c/c. The hang point falls between **rafter 09** (y 0.444–0.544) and **rafter 10** (y 1.101–1.201).

- **Why not shift onto a rafter:** shifting onto rafter 09 would put the shade over the slider walkway below 2.0 m. Shifting onto rafter 10 is a 0.35 m move and would put the lantern over the sofa seat.
- **What it hangs from instead:** a **teak noggin** in the rafter section bridges the two rafters at x 3.94.
  - **Fit:** 0.10 × 0.14, `Beam teak aged`, 12 mm bevel, top flush with the rafters (z 2.909), both end faces 0.3 mm off the rafter sides.
  - **Fixing:** the lantern hangs from its underside (z 2.769) on an antique-brass rose (Ø 64 mm) and eye.
  - **Beam rule:** this follows the client's beam-ceiling rule (lights fixed to the beams; every member lands on another member).
- **How the mod decides, at each run:**
  1. A beam or rafter **directly over** the point is used as is. A beam counts if its name contains beam, rafter, joist or purlin, or if it uses `Beam teak aged`. This was tested with a dummy rafter: 0 intersections, 0 floating.
  2. Otherwise, two parallel rafters ≤ 0.75 m apart either side of the point get a noggin (this case).
  3. Otherwise, an antique-brass ceiling canopy (Ø 150 mm) is used.

## Heights

| | z (m) |
|---|---|
| Noggin underside / rose | 2.769 |
| Cord: two-ply twisted cream cotton, brass cord grip at the top | 0.20 m visible |
| Shade top (cane collar) | 2.510 |
| **Shade tip (lantern bottom)** | **1.766**, over the corner plant / sofa end (target 1.6–1.9 over furniture) |
| Lowest root tendril | **1.351**, near the brick; 0.34 m of clear air above the plant (top 1.167) |
| Highest point (upper branch tip) | 2.655; **0.122 m below rafter 10**, the nearest timber |
| Light (point, inside) | 2.24, 0.36 of the shade height down from the top |

**Walkways:**
- **Slider walkway:** the 0.9 m strip along the glazing (y −0.38 … 0.52) leads to the open slider half (x 3.0–4.44). Only the branch's upper shoulder reaches over it, and its lowest point there is **2.04 m** (rule ≥ 2.0).
- **Dining/living route:** nothing hangs over it.

## Branch orientation

- **Face:** the branch's photo face looks to **azimuth 190°** (west, into the room). From the dining side and the lounge chairs you see it as in the photo: the knobbed upper tip hooks north toward the sofa end, the shoulder and descending limb fall on the south side, and the limb crosses in front of the lower shade.
- **Roots:** the two root tendrils are drawn back so they **trail along the brick**, ending 4 cm off it.
- **Tip adjustment:** the upswept tip is about 8 cm flatter than in the photo, so it keeps 0.12 m of air under rafter 10.

## The lantern as built (photo-faithful)

- **Shade.** An inverted teardrop/onion, **0.52 m wide × 0.74 m tall**, widest about 31 % down, with ±2 % hand-made irregularity and a slightly leaning axis.
- **Ribs.** 9 split-cane ribs spiral about 112°. They are **dark cane (#5e4630–#7a5a3a), standing about 3 mm proud** of paper that puffs up to about 9 mm between them. A cane-wrapped collar sits at the top and a bound knot at the tip.
- **Paper.** Hand-made paper, pale peach where thin and deep amber where thick. It thickens with long fibres and cloudy density, and with layered build-up at the collar and toward the tip. So the glow is brightest round the bulb and warms to amber at the rim and tip.
- **Branch.** Bleached silver-beige driftwood (#b9b1a3) with strong lengthwise checks, dark crack recesses, ±14 % radius irregularity and knots, including a knobbly fork joint.
  - **Size:** about 6 cm thick, **1.30 m** from tip to root end.
  - **Route:** it is lashed to the collar with the same cord. Two root tendrils trail below, and one curled cane tendril (30 % thicker than r0) springs from the fork.
- **Light.** One soft point source, r 35 mm, **2700 K**, hidden from camera, 9 W in Blender. It equals a 2700 K, **about 700 lm** frosted globe (60 W-equivalent). The paper glows and washes the brick round it, and no bulb is seen.

## Corner plant (new, owned by this package)

The decor package removes `Living – Plant #22`, so this package owns the floor under the lantern. If #22 is still present, the mod removes it (logged), then adds:

- **Plant:** a **rubber plant (Ficus elastica)** with five canes of glossy dark-green leaves, paler midribs and new leaves standing upright. Height **1.17 m**.
- **Pot:** a **glazed petrol-teal stoneware pot**, Ø 0.37 × 0.345 m, with a rolled rim and bark mulch. The petrol picks up the petrol velvet lounge chairs (v8_cane) and clashes with the rust cushions.
- **Position:** (4.10, 0.70). It stands on the floor (0.5 mm), 0.67 m from the sofa, with 0.34 m of clear air under the roots and no intersections.

## Moved: the living dome pendant (review r1)

| object | from | to | why |
|---|---|---|---|
| `Living – Ceiling pendant` (paper dome Ø 0.68 m) with its light `Living – Light` | (2.755, 1.362), bottom 2.013, cord 0.36 m from the living main beam | **(2.755, 2.15)**, along the **same living main beam**, over the sandook / seating group. Raised 0.30 m to a semi-flush fitting: cord 0.06 m, bottom 2.314. Its canopy stays on the beam underside. | It hung 0.78 m from the lantern at the same height and competed with it. Now it sits 0.81 m away (plan, edge to edge) and higher, and it is out of the hero frame. The lantern is the living zone's only statement pendant. |

The move is idempotent: the original place and cord length are stored on the fitting, and a re-run never stacks the move. The dome clears the beam downlights (y 2.52) in plan and sits below them.

## Clearances (mesh-to-mesh unless noted)

| to | m | |
|---|---|---|
| Exposed brick: paper / roots | 0.27 / 0.04 | ≥ 0.25 for the shade ✔; roots trail along it by design |
| Nearest timber (rafter 10) | 0.122 | ≥ 0.12 ✔ |
| Own corner plant | 0.34 | ✔ clear air, no visual tangle |
| Gallery spot 0 (on rafter 09) | 0.41 | ✔ |
| Sofa | 0.67 | ✔ |
| Curtains (east stack) | 0.82 | ✔ |
| Dome pendant (moved), in plan | 0.81 | ✔ |
| Slider open half, in plan | 0.99, and ≥ 2.04 m high where the branch reaches over the walkway | ✔ |
| Bedroom 3 door (east wall, y ≈ 3.0–4.0), in plan | 1.7 | ✔ |
| Lounge chairs | > 1.0 | ✔ |

`check()`: **0 intersections**, **0 floating parts**. Contact chain: rafters 09/10 → noggin → rose / eye / grip → cord → collar, ribs and paper; the branch is lashed to the cord and rests on the ribs; the cane tendril grows from the branch; the plant pot stands on the floor. **Idempotent:** a second run rebuilds the same 13 objects and removes nothing new.

## Removed (brick left plain behind the lantern; floor under it)

| object | where | why |
|---|---|---|
| `Living – gallery fancy_picture_frame_01` | brick, y 0.24–0.93, z 1.83–2.37 | directly behind the shade |
| `Living – gallery fancy_picture_frame_01.001` | brick, y 0.28–0.89, z 1.19–1.65 | directly behind the shade and roots |
| `Living – gallery fancy_picture_frame_02` (large gilt frame) | brick, y 1.12–2.01, z 1.26–2.30 | it read as behind the lantern in every view |
| `Living – Plant #22` | floor, (4.13, 0.70) | removed by the decor package anyway; replaced by this package's corner plant |

**Kept:** the botanical print (right of the lantern), the arched mirror (left), and floor lamp #21 with its light. There are no sconces on this wall.

## Views

| file | camera | content |
|---|---|---|
| `01_hero.jpg` (evening) / `02_day.jpg` | (1.30, 1.20), eye height 1.6 m, 24 mm, level, looking ESE (az −10°) from behind the lounge chairs | plain brick behind the shade, arched mirror left, botanical print right, beam ceiling above, plant and sofa end below; the dome, floor lamp and table lamp are out of frame (checked by projection) |
| `03_detail.jpg` | (1.75, −0.05), 1.62 m, 35 mm, from the slider side | the shade, branch, noggin, cord and rose against the brick |
| `04_context.jpg` | (2.30, 4.85), 1.5 m, 24 mm, from the foyer route | the whole room: lantern against the brick at the sofa end, dome over the seating |

## Note for the client

Your driftwood lantern now hangs in the brick corner at the end of the sofa, against plain exposed brick, as in your photo. It hangs from a short teak piece fitted between two of the new ceiling rafters, on an antique-brass rose and a twisted cotton cord, so it belongs to the beam ceiling like the other lights. The bottom of the paper shade is at about 1.77 m, over a new rubber plant in a glazed petrol-blue pot at the sofa end, so nobody walks under it, and the branch's roots trail back toward the brick. We took down the framed pictures right behind it so the lantern has the wall to itself; the botanical print and the arched mirror stay either side. The big paper dome light now hangs higher and further along the beam, over the coffee chest, so the lantern is the one statement light in the room, and your floor lamp by the lounge chair stays where it is.

## Open points

1. **Gallery art:** three frames were removed, including the large gilt painting (frame_02). If the client wants it back, it could go on another wall, for example the north wall of the living room. That is for the decor package.
2. **Gallery spots:** spots 0 and 1 (on rafters 09 and 10) still aim at the brick behind the lantern. They light the paper from outside and cast its shadow on the brick. The beams package could re-aim spot 0 or 1, or dim it.
3. **Previews:** the renders set every interior light, and every plain emissive bulb, lens or LED, to about 2700 K for preview only (a stand-in for v8_lighting). The mod only sets its own lantern light.
