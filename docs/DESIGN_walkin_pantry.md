# 13C Wet Kitchen: walk-in pantry partitioned off the NW end (architect's design for the preview)

Coordinates are Blender metres (x east, y north, z up; floor z 0, ceiling z 2.90). Source: out/plan.json and out/v7.blend (read only, not modified).

> **Client change, Dec 5** ("Remove all the wooden ceiling features and remove the teal colour on the wall and replace with a textured wall on a white surface"): the two wet-kitchen teak rafters (and their wall plates) are **cancelled**. The wet-kitchen ceiling is plain flat white lime plaster at 2.90. The two antique-brass cylinder spots stay at the same plan positions (-5.95, 5.25) and (-4.12, 5.25), same aim, 2700 K, but surface-mounted on the plaster ceiling; the copper bell pendant hangs from a ceiling canopy at the same drop (bottom z 2.10). The rafter rows in sections 3 and 6 below are superseded (scene: scene/mods/v8_ceiling_wall.py).


## 0. Verdict (plain)
- A closed walk-in pantry that takes the **full width of one end** of the wet kitchen does **not** fit under the rules. The room is only 2.52 x 2.60 m, and it is the only way into the Utility and, through the Utility, the Maid's Room.
- The **closest variant that does fit** is a **U-shaped step-in pantry in the north-west corner** (internal 1.62 x 0.95 m). This needs **one change outside the wet kitchen**: the Utility door, in the 100 mm wet kitchen/Utility partition, moves 0.371 m south.
- With that, every rule passes: pantry aisle 0.92, shelves 0.30-0.35, U internal width 1.62, arch 0.80, wet kitchen aisle 0.91, sink, hob, hood and the kitchen opening untouched.
- Caveat: the pantry is a step-in, not a stroll-in. The standing pocket is 0.92 wide x 0.65 deep. There is **no room for a 0.6 m appliance counter**. Small appliances go on a 0.35 m terrazzo ledge instead.

## 1. The existing room, as measured
| Element | Coordinates |
|---|---|
| Wet kitchen finished faces | x -6.289 .. -3.769 (2.520), y 4.797 .. 7.397 (2.600), ceiling 2.90 |
| W wall (to Utility), 100 mm | x -6.389 .. -6.289. Door lining y 5.844 .. 6.678 (0.834), head 2.10, hinge at the N jamb, leaf swings into the Utility |
| E wall (to main Kitchen), 300 mm | x -3.769 .. -3.469. Cased opening y 5.792 .. 6.710 (0.918), head 2.10, no leaf |
| N wall (to Maid's Room x<-5.119, Maid's Bath x>-5.019), 100 mm | y 7.397 .. 7.497. No openings in the wet kitchen span |
| S wall (to Bath 1 / Powder), 100 mm | y 4.697 .. 4.797. No openings |
| Windows / shafts | **None.** The wet kitchen has no window and plan.json shows no shaft. The nearest exterior is the Utility W window, x -7.869, y 5.349 .. 7.147, sill 1.0, head 2.3 |
| v7 cooking run (S wall, base kept) | Base door faces y 5.417, worktop edge y 5.437, top z 0.91. Fireclay sink bay x -6.285 .. -5.691 (centre -5.989, 5.10): this is the plumbing point, on the Utility wet wall. Hob centre (-5.029, 5.11), 0.60 x 0.50. The v7 tapered hood (x -5.499 .. -4.559) and wall units (z 1.45 .. 2.90) are **rebuilt** in this design (section 5) |
| v7 built-in pantry dresser (N wall) | x -6.289 .. -3.769, y 6.797 .. 7.397, floor to ceiling. **Replaced by this design** |
| Main kitchen, other side of the E wall | Fridge x -3.424 .. -2.740, y 4.869 .. 5.587, plus an oak tall unit at y 4.131 .. 4.817. Clear of the wall face for y > 5.59 |

## 2. Why this end (the options tried)
1. **North end, full width** (single-sided, shelves along the N wall). The N-S stack needs run 0.62 + aisle 0.90 + partition 0.10 + pantry 1.25 = 2.87 m, but only 2.60 m exists. Even at the absolute minimums (0.30 + 0.75) it needs 2.67 m. It would also cut both doors. **Rejected.**
2. **West end, full depth.** It swallows the Utility door, which is the only access to the Utility and the Maid's Room, so the pantry would become a corridor. **Rejected.**
3. **East end, full depth.** It swallows the kitchen opening, and the remaining wet kitchen would be only 1.17 m wide. **Rejected.**
4. **South end.** This is the cooking wall (sink plumbing, hood). **Rejected.**
5. **North-east corner.** The 300 mm E wall opening would have to move south to y ≤ 5.45. The main-kitchen fridge stands against that wall up to y 5.587, which caps the pantry at 0.88 m internal and needs a cut in the thick wall. **Rejected.**
6. **North-west corner (CHOSEN).** The pantry takes the NW 1.82 x 1.05 m. The E kitchen opening stays exactly as it is. Only the light 100 mm Utility partition changes: the door moves south. The sink plumbing, hob and hood stay as built in v7.

## 3. Construction changes
| Item | Exact geometry |
|---|---|
| Remove | v7 N-wall pantry dresser (x -6.289 .. -3.769, y 6.797 .. 7.397) and its pantry/niche glow lights |
| **Front partition** (new, 100 mm block or brick, soft white lime plaster both faces, 30 mm rounded arrises at the arch) | x -6.289 .. -4.569, y 6.347 .. 6.447, z 0 .. 2.90 (full height). Wet-side face at y 6.347 |
| **East partition** (new, same build) | x -4.669 .. -4.569, y 6.347 .. 7.397, z 0 .. 2.90 |
| **Pantry entrance: soft round lime-plaster arch**, open, no leaf | In the front partition. Clear x -5.879 .. -5.079 (**0.80**), centre x -5.479, through y 6.347 .. 6.447. Straight jambs z 0 .. 1.85, semicircular head R 0.40, crown z 2.25. Lime plaster wraps the reveals, 30 mm arris. Matches the house arches. Alternative: a sage inset-panel door, 0.80 leaf, in the same opening (squared head at 2.10), swinging into the wet kitchen against the partition |
| **Utility door relocation** (in the 100 mm W wall, x -6.389 .. -6.289) | New lining y 5.473 .. 6.307 (0.834, same leaf and frame re-used), head 2.10. Hinge stays at the N jamb (y 6.307) and the leaf still swings into the Utility. Cut wall y 5.473 .. 5.844 and infill y 6.307 .. 6.678 (plastered both sides). 36 mm nib to the sink apron (y 5.437) and 40 mm nib to the pantry partition (y 6.347). **Plaster reveal, no architrave:** slim lining set flush with both wall faces (x -6.389 .. -6.289) and finished in the wall lime plaster; 100 mm terracotta skirting stops at the jambs. **Check: the Utility fit-out must keep the leaf swing clear: x -6.389 .. -7.223, y 5.473 .. 6.307** |
| Floor | v7 terracotta tile ('PBR Floor terra') runs on into the pantry with no threshold. Terracotta 100 mm tile skirting on the new wet-side faces, stopped at the arch jambs |
| Ceiling | Flat, at 2.90, plus **two teak rafters** ('Beam teak aged', same 120 x 160 section and line as the Kitchen rafters, z 2.74 .. 2.90) over the wet kitchen at y 5.19 .. 5.31 and 6.04 .. 6.16, spanning x -6.289 .. -3.769 and landing on the W and E walls. They clear the wall-unit crown (y <= 5.179) and the partition (6.347). The pantry and the NE nook keep a flat lime ceiling |

## 4. Walk-in pantry (U-shape)
- **Internal:** x -6.289 .. -4.669 (**1.620**) by y 6.447 .. 7.397 (**0.950**), about 1.54 m².
- **West run:** shelves 0.35 deep. x -6.289 .. -5.939, y 6.447 .. 7.397.
- **East run:** shelves 0.35 deep. x -5.019 .. -4.669, y 6.447 .. 7.397. This run holds the **small-appliance ledge**: honed cream terrazzo ('Terrazzo worktop') at z 0.88 .. 0.91, full 0.95 length, with 0.50 clear above (next shelf at z 1.41). Twin antique-brass switched sockets on the east partition at **z 1.20, y 6.78 and 7.06** (above the toaster, kettle and bread bin, below the 1.41 shelf), for the mixie, toaster and kettle. A 0.6 m appliance counter is not possible: it would cut the aisle to 0.67.
- **Back (N) run:** shelves 0.30 deep. x -5.939 .. -5.019, y 7.097 .. 7.397.
- **Aisle between the side runs:** x -5.939 .. -5.019 = **0.920**. Standing depth y 6.447 .. 7.097 = 0.650. The arch jambs sit 0.06 inside the side-shelf fronts (returns x -5.939 .. -5.879 and -5.079 .. -5.019).
- **Shelf tops:** z 0.12 (on a 0.10 sage plinth, for floor-level atta/rice drums), 0.50, 0.90 (ledge on the east run, oak shelf on the W and N runs), 1.25 (W and N only), 1.41 (east), 1.60, 1.90.
- **Top band:** z 2.15 .. 2.90 on all three sides. Sage inset-shaker doors ('Sage paint'), the same 0.35 / 0.30 depths, crown scribed to the ceiling, no dust tops. Antique-brass knobs.
- **Finishes:** shelf boards are 25 mm honey oiled oak (natural, low saturation, roughness about 0.5, grain along the board) with 2.5 mm bevels, and a separate 20 mm high x 12 mm oak upstand lip set 3 mm back from the board edge, on sage-painted uprights. Antique-brass gallery rails (75 mm above the board, posts on the lip) on the 1.60 and 1.90 shelves. No shelf-edge label plates: the jars carry small antique-brass labels only.
- **Lighting (2700 K):**
  - One antique-brass flush globe ceiling light at (-5.479, 6.922, 2.90), on a PIR at the arch.
  - Concealed 2700 K LED strips in brass channels under the front lip of the 1.60 and 1.90 shelves and under the top band (z 2.14), on all three runs.
- **Ventilation:**
  - The arch is open (no leaf), so the pantry shares the wet kitchen air.
  - Add a teak or antique-brass jaali transfer grille, 0.40 x 0.15, in the front partition above the arch: x -5.679 .. -5.279, z 2.55 .. 2.70.
  - No fridge or heat source inside the pantry.
  - The N wall backs onto the Maid's Bath for x > -5.019. Keep shelving on that wall 20 mm off the wall on battens, and specify a damp-check (waterproofing to the bathroom face).

## 5. The wet kitchen that remains (re-planned)
- **Cooking run (S wall): base run unchanged from v7, uppers tidied.**
  - Fireclay apron sink, centre (-5.989, 5.10), on the existing plumbing at the Utility wet wall.
  - Black-enamel hob, centre (-5.029, 5.11).
  - Two identical sage wall units, x -6.289 .. -5.534 and -4.524 .. -3.769 (0.755 each), z 1.45 to one continuous crown scribed to the ceiling, 0.35 deep. Two tiers of inset-shaker doors (split at 2.47), brass knobs, the same 28 mm LED lip on both. No oak niche or oak bands.
  - Sage hood filling the 1.01 m gap between them, flush: flat sides on the unit ends, front 0.52 deep at the brass band (z 1.58 .. 1.63) curving back to the door plane at z 2.30, then flush to the crown. Recessed filter in the underside and two hood spots. Hood bottom 0.67 above the hob.
  - One-piece terrazzo splash from the worktop to the unit undersides, running up behind the hood into it (no liner box, no joint).
- **NE nook:** x -4.569 .. -3.769 (0.80), open to the room. New **full-height sage tall unit** at x -4.569 .. -3.769, y 6.797 .. 7.397, z 0 .. 2.90: broom/mop bay plus a larder pull-out, inset shaker, brass knobs, crown to the ceiling.
- **Lights:** the v7 copper bell pendant moves to the aisle centre (-5.029, 5.892, bottom z 2.10), between the rafters. The flat ceiling downlights are replaced by two antique-brass cylinder spots (r 42 mm, 100 mm long) under the south rafter at (-5.95, 5.25) and (-4.12, 5.25), z 2.64 .. 2.74. Keep the hood lights and the under-unit glow.
  - Delete the v7 pantry glow lights (y 6.917) and the niche glow (y 6.847). They would sit inside the new walls.
  - Brass sconce on the E wall at (WX1, 5.62, 1.72): keep it. It is clear of the kitchen opening at 5.792.
- **Runner:** hand-block indigo + saffron dhurrie (replaces the v7 cream one), 1.75 x 0.66, centred (-5.029, 5.892). It spans y 5.562 .. 6.222, clear of the partition.
- **Colour clash (hero colours indigo #2b3a6b + saffron #e39a2b):** the runner; two hand-block-print tea towels (saffron ground with indigo buti, indigo ground with cream buti) on the brass rail beside the arch; in the pantry a saffron enamel tin on the E and N top shelves, an indigo enamel tin on the W 1.60 shelf, and the indigo-glaze crock on the N 1.25 shelf. The architecture stays calm: walls and partition in soft white lime (#f1ece2), sage joinery, terracotta floor, teak rafters.
- **Ventilation:** the wet kitchen has no window. Duct the hood (150 mm) through a ceiling bulkhead in the Utility to the Utility W façade above the window head (z > 2.30). Fit a quiet inline exhaust fan on the same duct run. The Utility door is undercut 15 mm for make-up air.

## 6. Clearance check
| Check | Rule | Value | |
|---|---|---|---|
| Pantry aisle (between W and E shelf fronts) | ≥ 0.90 | 0.920 (x -5.939 .. -5.019) | PASS |
| Pantry shelf depths | 0.30 – 0.40 | 0.35 W/E, 0.30 N | PASS |
| U-shape internal width | ≥ 1.60 | 1.620 | PASS |
| Pantry entrance clear | 0.75 – 0.80 | 0.800 arch (x -5.879 .. -5.079) | PASS |
| Appliance zone 0.6 deep | if space | not possible (aisle would be 0.67). 0.35 terrazzo ledge instead | VARIANT |
| Wet kitchen work aisle (worktop edge to pantry partition) | ≥ 0.90 | 0.910 (y 5.437 .. 6.347, x -6.289 .. -4.569) | PASS |
| Aisle, worktop to NE tall unit | ≥ 0.90 | 1.360 (y 5.437 .. 6.797) | PASS |
| Sink kept | required | unchanged, (-5.989, 5.10) | PASS |
| Hob kept | required | unchanged, (-5.029, 5.11) | PASS |
| Connection to the main kitchen | kept | unchanged opening y 5.792 .. 6.710 (0.918). Route to the Utility runs along the 0.91 aisle | PASS |
| Utility / Maid's Room access | kept | door y 5.473 .. 6.307, about 0.77 clear leaf. Swings into the Utility | PASS (door moved) |
| Hob front edge (y 5.36) to new partition | – | 0.99 | OK |
| Sink apron to Utility door jamb | – | 0.036 nib on the W wall | OK (tight, plaster reveal) |
| Windows blocked | none | the wet kitchen has none. The Utility window is untouched | PASS |
| Arch crown below the rafter soffit | – | 2.25 < 2.74 | OK |
| Rafters clear of joinery | – | S rafter y 5.19 vs unit crown 5.179; N rafter 6.16 vs partition 6.347 | OK |
| Hood bottom above hob | >= 0.65 | 0.67 (1.58 - 0.91) | PASS |

## 7. Storage versus v7
- **v7 dresser:** 2.40 m wide x 0.60 deep, about 1.44 m² of shelf per level, behind doors.
- **New design:** pantry shelves at about 0.94 m² per level (0.33 + 0.33 + 0.28), plus the NE tall unit at about 0.48 m². Total about 1.42 m² per level, roughly the same.
- **Gain:** a real step-in pantry with everything visible at 0.30-0.35 m depth, plus an appliance ledge.
- **Cost:** a cosier wet kitchen, and the Utility door moves 0.37 m south.
