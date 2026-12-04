# Feature light: the client's driftwood lantern, living-room brick corner

Package `feature_light` · mod `scene/mods/v8_feature_light.py` · log `scene/mods/v8_feature_light.json` · reference `references/client/driftwood-pendant-ref.jpg`

**Client's decision (Dec 4, via the coordinator):** the brick corner at the south end of the sofa, against the exposed-brick gallery wall. This replaces the first proposal (the lounge-chair corner). Floor lamp #21 by the lounge chair stays.

All numbers below were measured in the blend after running `v7_dining_ceiling` → `v8_living` → `v8_cane` → `v8_feature_light` on `v5.blend`. They come from the mod's own `check()`, using ray casts and mesh-to-mesh distances. Plan px → m: x = (px − 1051)/100, y = −(py − 1057)/100.

## Spot

| | value |
|---|---|
| Corner | SE corner of the living room: the south end of the cream sofa, in front of the exposed-brick east wall (brick face x 4.467) |
| Hang point | **x 3.940, y 0.770** (plan px 1445, 980) |
| Below it | The package's own corner plant (top 1.25 m; Plant #22 goes, see below) and the sofa's south end (y 0.94). This is furniture, not a walkway. |
| To the brick | Shade centre 0.53 m from the brick face; **paper 0.27 m off the brick** (rule ≥ 0.25) |

## Support

There is **no beam or rafter over the hang point** today: the teak beam system has not reached the living room yet. So the lantern hangs from an **antique-brass ceiling canopy**:
- a turned dish, **Ø 150 mm × 39 mm**, flat back on the soffit (z 2.909, 0.3 mm off it);
- a softly domed underside with a brass finial ring;
- a brass cord grip below it.

The mod decides the support **each time it runs**. If any beam or rafter is directly over the hang point, the lantern hangs from that beam's underside instead, with an antique-brass rose and eye, and no canopy is built. A beam counts if its name contains beam, rafter, joist or purlin, or if it uses the `Beam teak aged` material. This was tested with a dummy living rafter: the lantern hung from it with 0 intersections and 0 floating parts. **Re-run the mod after the beams package** so it picks up the beam.

## Heights

| | z (m) |
|---|---|
| Canopy (ceiling soffit) | 2.909 |
| Cord: two-ply twisted cotton, brass cord grip at the top | 0.26 m visible |
| Canopy underside | 2.870 |
| Shade top (cane collar) | 2.590 |
| **Shade tip (lantern bottom)** | **1.846**, over the corner plant / sofa end (target 1.6–1.9 over furniture) |
| Lowest root tendril | 1.431, near the brick; **0.34 m of clear air** above the corner plant's top leaves (1.247) |
| Highest point (upper branch tip) | 2.811 |
| Light (point, inside) | 2.324, 0.36 of the shade height down from the top |
| Nearest beam | none: the teak beams stop at the dining header (x ≤ 1.03), 2.9 m west, so nothing touches the branch |

**Walkways:** the slider walkway is the 0.9 m strip along the glazing (y −0.38 … 0.52). Its open half (x 3.0–4.44) leads to the deck. Only the branch's upper shoulder reaches over that strip, and its lowest point there is **2.07 m** (rule ≥ 2.0). Nothing hangs over the dining/living route.

## Branch orientation

- **Face:** the branch's photo face looks to **azimuth 190°** (west, into the room). From the dining side, the lounge chair and the slider you see it as in the photo: the knobbed upper tip hooks to the north over the sofa end, the shoulder and the descending limb fall on the south side, and the limb crosses in front of the lower shade.
- **Roots:** the two root tendrils are drawn back toward the wall, so they **trail along the brick**. Their ends stop **4 cm off the brick** and never touch it.

## The lantern as built (photo-faithful)

- **Shade.** An inverted teardrop/onion, **0.52 m wide × 0.74 m tall**, widest about 31 % down.
  - **Ribs:** 9 split-cane ribs spiral about 112°, with a cane-wrapped top collar and a bound tip knot.
  - **Paper:** warm hand-made paper puffs slightly between the ribs, with cloudy thickness and long fibre strands. It is translucent, so it glows from inside and the ribs read as dark spirals, as in the photo.
  - **Hand-made feel:** the radius varies ±2 % and the axis leans slightly.
- **Branch.** Bleached silver-grey driftwood with lengthwise checks, darker cracks and knots.
  - **Size:** about 6 cm thick. It is **1.38 m** from the upper tip to the end of the longest root (path 1.76 m along the main limb).
  - **Route:** it hooks over the top, is lashed to the collar with the same cord, runs down one side and crosses in front. Two root tendrils trail below, and one curled cane tendril springs from the fork.
- **Paper falloff (review r1).** The paper is pale peach where it is thin and deep amber where it is thick. It thickens with long fibres and cloudy density, and with layered build-up at the collar and toward the tip. So the glow is brightest round the bulb and warms to amber at the rim and tip.
- **Ribs (review r1).** The ribs are dark cane (#5e4630–#7a5a3a), standing about 3 mm proud of paper that puffs up to about 9 mm between them.
- **Branch (review r1).** The driftwood is warmed to bleached silver-beige (#b9b1a3). It has stronger lengthwise checks and dark crack recesses, ±14 % radius irregularity and a knobbly joint at the fork.
- **Cane curl and cord (review r1).** The cane curl is 30 % thicker. The cord is two 4.4 mm cream cotton strands with a twisted fabric relief.
- **Light.** One soft point source, r 35 mm, **2700 K**, hidden from camera, 9 W in Blender. It equals a 2700 K, **about 700 lm** frosted globe (60 W-equivalent). It washes the brick and ceiling around the shade with a warm pool, and no bulb is seen.

## Clearances (measured mesh-to-mesh unless noted)

| to | m | |
|---|---|---|
| Exposed brick: paper / roots | 0.27 / 0.04 | ≥ 0.25 for the shade ✔; roots trail along it by design |
| Own corner plant (mesh to mesh) | 0.34 | ✔ clear air, no visual tangle |
| Sofa (v8_living) | 0.75 | ✔ |
| Curtains (east stack, cloth0) | 0.79 | ✔ |
| Living dome fitting (moved, see below) | 1.02 | ✔ |
| Track spots (lens) | 0.43 | ✔ |
| Ceiling | 0.062 | ✔ (branch tip below the soffit) |
| Slider open half, in plan | 0.96 | ✔, and ≥ 2.07 m high where the branch reaches over the walkway |
| Bedroom 3 door (east wall, y ≈ 3.0–4.0), in plan | 1.8 | ✔ |
| Ceiling fans (family lounge, nearest) | 5.3 | ✔ |
| Lounge chairs | > 1.0 | ✔ |

`check()`: **0 intersections**, **0 floating parts**. Contact chain: ceiling → canopy + grip → cord → collar, ribs and paper; the branch is lashed to the cord and rests on the ribs; the cane tendril grows from the branch. **Idempotent:** a second run rebuilds the same 8 objects and removes nothing new.

## Removed (brick left plain behind the lantern)

| object | where | why |
|---|---|---|
| `Living – gallery fancy_picture_frame_01` | brick, y 0.24–0.93, z 1.83–2.37 | directly behind the shade |
| `Living – gallery fancy_picture_frame_01.001` | brick, y 0.28–0.89, z 1.19–1.65 | directly behind the shade and roots |
| `Living – gallery fancy_picture_frame_02` (large gilt frame) | brick, y 1.12–2.01, z 1.26–2.30 | its edge was 9 cm from the shade's north edge and 0.17 m from the branch, so it read as behind the lantern in every view |
| `Living – Plant #22` | floor, (4.13, 0.70) | removed by the decor package anyway; replaced by this package's corner plant |

**Kept:**
- the botanical print (y −0.27 … 0.15, 0.49 m away);
- the arched mirror (y 2.18–2.67);
- floor lamp #21 and its light (the lounge-chair corner is out of scope);
- no sconces exist on this wall section.

## Corner plant (new, owned by this package)

The decor package removes `Living – Plant #22`, so this package owns the floor under the lantern. If #22 is still present, the mod removes it (logged), then adds:

- **Plant:** a **rubber plant (Ficus elastica)** with five canes of glossy dark-green leaves, paler midribs and new leaves standing upright. Total height **1.25 m**, under the 1.3 m limit.
- **Pot:** a **glazed petrol-teal stoneware pot**, Ø 0.37 × 0.345 m, with a rolled rim and bark mulch. The petrol picks up the living room's petrol velvet chairs (v8_cane) and clashes with the rust cushions.
- **Position:** (4.10, 0.70), between the sofa's south end and the brick. In plan it spans x 3.82–4.38 and y 0.45–0.96. It sits on the floor (0.5 mm), with no intersections, 0.75 m from the sofa upholstery and 0.34 m below the roots.

## Moved: the living dome pendant (review r1)

| object | from | to | why |
|---|---|---|---|
| `Living – Ceiling pendant` (paper dome Ø 0.68 m) and its light `Living – Light` | (2.755, 1.362), dome bottom 2.013 | **(2.80, 2.00)**, over the sandook and seating group; raised 0.55 m to a near-flush fitting (dome bottom 2.563, cord shortened to 0.08 m) | it hung 0.78 m from the lantern at the same height and competed with it. The lantern is now the only statement pendant in the living zone |

The move is idempotent: the original place is stored on the fitting and never stacked.

## Note for the client

Your driftwood lantern now hangs in the brick corner at the end of the sofa, against plain exposed brick, so the brick is the backdrop just as in your photo. It hangs from a small antique-brass ceiling canopy on a twisted cotton cord. When the teak ceiling beams are extended into the living room, it will hang from the beam above instead. The bottom of the paper shade is at about 1.85 m, above the plant and the sofa end, so nobody walks under it, and the branch's roots trail back toward the brick. We took down the framed pictures right behind it so the lantern has the wall to itself, and below it a rubber plant in a glazed petrol-blue pot anchors the corner. The botanical print and the arched mirror stay either side. The big paper dome light has moved over the coffee chest and up close to the ceiling, so the lantern is the one hanging light in the living room. Your floor lamp by the lounge chair stays where it is.

## Open points

1. **Beams:** the living beam system is not in the scene yet. After the beams package runs, re-run this mod; it then hangs from the beam/rafter over (3.94, 0.77) automatically. A rafter on or within 3 cm of that point keeps the lantern exactly here.
2. **Gallery art:** three frames were removed, including the large gilt painting (frame_02). If the client wants it back, it could go on another wall, for example the north wall of the living room. That is for the decor package.
3. **Dome fitting:** done in this package (see *Moved*). If the beams package later brings rafters over the sandook, the dome could become beam-mounted spots instead.
4. **Previews:** the renders set every interior light, and every plain emissive bulb, lens or LED, to about 2700 K for preview only (a stand-in for v8_lighting). The mod only sets its own lantern light.
5. **Views:** 01/02 look ESE into the corner from (0.90, 2.00), at eye height 1.6 m, 28 mm, level. They show plain brick behind the shade, the arched mirror left, the botanical print right, and the corner plant and sofa end below. The dome fitting is overhead and out of frame. 03 looks ENE from the slider side (35 mm). 04 is the foyer route. Floor lamp #21 stays, just outside the hero frame.
