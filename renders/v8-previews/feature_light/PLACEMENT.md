# Feature light: the client's driftwood lantern, living-room lounge-chair corner

Package `feature_light` · mod `scene/mods/v8_feature_light.py` · log `scene/mods/v8_feature_light.json` · reference `references/client/driftwood-pendant-ref.jpg`

All numbers below were measured in the blend after running `v7_dining_ceiling` → `v8_living` → `v8_feature_light` on `v5.blend`, by ray casts and mesh distances (the mod's `check()`). They were not estimated. Plan px → m: x = (px − 1051)/100, y = −(py − 1057)/100.

## Spot

| | value |
|---|---|
| Corner | SW corner of the living room, in the pocket behind the lounge chair's raked back, on the spot where floor lamp #21 stood |
| Hang point | **x 1.270, y 0.800** (plan px 1178, 977) |
| Room edges | 1.29 m from the slider wall (y −0.493), 0.24 m east of the open dining/living line (x 1.031) |

**Brick, as found in the model:** the corner by the lounge chair has no brick. Its south side is the glazed slider with sheer curtains, and its west side opens to the dining room. The only exposed brick in the living room is the east gallery wall (x 4.467, behind the sofa). From the lantern, that wall is 2.79 m away. The mod keeps a second spot, `'brick'` (x 4.00, y 0.05, 0.45 m off the brick and the slider wall), in case the client meant that wall. That spot is not built, not checked and not previewed. See *Open points*.

## Support: the beam it hangs from

No beam crosses the living room yet. The only living-side teak member is the v7 dining **east header** (0.22 × 0.28, outer face x 1.031, underside z 2.627). It runs along the open dining/living edge right beside the corner. Dining **rafter 02** lies on the line y 0.800.

- **Stub:** a teak stub in the rafter section (**0.10 × 0.14**, material `Beam teak aged`, 12 mm bevel, the same section as the dining rafters). It carries the rafter 02 line through the header into the living room. In plan it runs from the header's east face (x 1.031) to **x 1.490**, and ends in a cut rafter tail: the underside rises to 55 % depth over the last 0.11 m.
- **Fit:** the underside is level with rafter 02 at **z 2.767**. The top follows the ceiling soffit, which steps 6 mm at x 1.24 (2.903 → 2.909). The bearing faces sit 0.3 mm off the header and the soffit.
- **Fixing:** an antique-brass ceiling rose (Ø 64 mm) with a brass eye on the stub underside, 0.22 m short of the tail.
- **Later beam package:** if a living-room beam already passes over the hang point when the mod runs, the stub is skipped and the lantern hangs from that beam. A living beam system that continues the dining rafter lines would absorb the stub.

## Heights

| | z (m) |
|---|---|
| Hook (stub underside) | 2.767 |
| Cord: two-ply twisted cotton, brass cord grip at the top | 0.16 m visible |
| Shade top (cane collar) | 2.540 |
| **Shade tip (lantern bottom)** | **1.796**, over the chair-side corner, not a walkway (target 1.6–1.9) |
| Lowest root tendril | 1.382, in the pocket behind the chair; 0.35 m above the chair's top rail |
| Highest point (upper branch tip) | 2.761 |
| Light (point, inside) | 2.274, 0.36 of the shade height down from the top |

**Over walkways:** nothing hangs over the 0.9 m strip along the slider (y −0.38 … 0.52). Over the dining-to-living route (x −0.24 … 1.031), the lowest part is 2.10 m (only the upper branch shoulder reaches over it). Both are within the ≥ 2.0 m rule.

## The lantern as built (photo-faithful)

- **Shade.** Inverted teardrop/onion, **0.52 m wide × 0.74 m tall**, widest about 31 % down.
  - **Ribs:** 9 split-cane ribs spiral about 112° from the top to the bottom tip, gathered by a cane-wrapped top collar and a bound tip knot.
  - **Paper:** warm hand-made paper puffs out slightly between the ribs. It has cloudy thickness and long fibre strands. It is translucent (Translucent + diffuse), so it glows from inside and the ribs read as dark spiral lines, as in the photo.
  - **Hand-made feel:** the radius varies ±2 % and the axis leans slightly.
- **Branch.** Bleached silver-grey driftwood with lengthwise checks, darker cracks and knots.
  - **Size:** about 6 cm thick. It is 1.38 m from the upper tip to the end of the longest root (path length 1.76 m along the main limb).
  - **Route (as in the photo):** it hooks over the top, is lashed to the collar with the same cord, runs down the right side and crosses in front of the lower shade. Two root tendrils trail below.
  - **Cane tendril:** one curled cane tendril springs from the fork.
- **Hanging.** The stub carries a brass rose, eye and cord grip, then the twisted cord runs to the collar.
- **Light.** One soft point source, r 35 mm, **2700 K** blackbody, hidden from camera. It is about 40 W-equivalent in brightness: a 2700 K, about 470 lm filament or LED globe with a frosted lamp. The paper glows and no bulb is seen.

## Orientation

The branch's photo face looks toward **azimuth 66°** (north-east, into the living room and the lounge chair / sofa group). So from the seating and from the foyer route you see it as in the photo: the knobbed upper tip to the left (east), the shoulder and root fall on the right (west).

## Clearances (measured mesh-to-mesh)

| to | m | rule |
|---|---|---|
| Exposed brick (east wall, x 4.467) | 2.79 | ≥ 0.25 ✔ |
| Curtains (sheer stack, rod at y −0.45) | 0.94 | clear ✔ |
| Walls | 1.04 | ✔ |
| Lounge chair (v8_living; v8_cane uses the same footprint) | 0.36 | ✔ |
| Table lamp #20 shade | 0.68 | ✔ |
| Living cane ceiling pendant (plan, edge to edge) | 0.74 | clear ✔ (see open points) |
| Dining pendants #38–40 (plan) | 2.03 | ✔ |
| Ceiling fans (family lounge, nearest) | 3.52 | ✔ |
| Slider open half (x 3.0–4.44), in plan | 1.33 | ✔ |
| Bedroom 3 door (east wall, y ≈ 3.0–4.0), in plan | 2.79 | ✔ |
| Dining east header (nearest teak, not the stub) | 0.045 | clear, no contact ✔ |

`check()` result: **0 intersections** with the scene, **0 floating parts**. Contact chain: header + soffit → stub → rose / eye / grip → cord → collar + ribs → paper; branch lashed to the cord and resting on the ribs; cane tendril grows from the branch.

## Removed

- `Living – Floor lamp #21`, the reading lamp behind the lounge chair, at (1.27, 0.80).
- Its point light `Lamp 3`.

The lantern is now the corner's single light moment. Table lamp #20 on the side table between the two chairs (1.33, 1.55) stays, because it serves the cane armchair.

## Note for the client

Your driftwood lantern hangs in the cosy corner behind the lounge chair, where the floor lamp used to stand. The floor lamp has gone, so the lantern is the one light in that corner. It hangs from a short teak beam that continues one of the dining-room rafters across into the living room, fixed with an antique-brass rose and a twisted cotton cord. The bottom of the paper shade sits at about 1.8 m, so it glows at eye level from the sofa and the dining table, and nobody walks under it. The branch faces into the living room so you see it the way it looks in your photo. One honest point: the brick wall is on the other side of the room, behind the sofa. If you would rather see the lantern against the brick, we can hang it in that corner instead, but it would then no longer be by the lounge chair.

## Open points

1. **Brick vs lounge-chair corner.** The brief said "by the lounge chair, against the exposed-brick wall". In the current layout those are opposite corners. This package delivers the lounge-chair corner. The `'brick'` alternative is set up in the mod as `SPOTS['brick']` but not built, checked or previewed.
2. **Two pendants in the living room.** The existing cane dome `Living – Ceiling pendant` hangs at (2.75, 1.36), 0.74 m edge to edge from the lantern. It is fully clear, but both are pendants seen side by side. Recommendation for the beam / lighting package: re-hang the dome over the sandook group (about 2.8, 2.0), or swap it for beam-mounted spots, so the lantern stays the corner's only pendant.
3. **Living beam package (not built yet).** If it adds rafters over the living room, it should keep the line y 0.80 (dining rafter 02). The stub then becomes part of that rafter, or this mod hangs from it automatically on the next run.
4. **Preview lights.** The renders set every interior light to 2700 K for preview only, as v8_lighting will. The mod itself only sets its own lantern light (2700 K).
