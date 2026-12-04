# 13C apartment — design and placement audit (v5.blend)

Scope: all 16 panoramas (foyer, living, dining, kitchen, family, deck, master, walk-in, master bath, powder, bed1-3, bath1-3). We looked at all pre-cut views and made tighter crops. We also ran read-only bpy queries on v5.blend: bounds, BVH overlap tests, wall-face materials and light settings. v5.blend was not modified. Each finding below was checked by a second reviewer, and severities are the reviewer's.

Contact sheet of evidence for high and medium findings: `/tmp/claude-0/-home-user-Kirthi/faf36dbd-5653-5766-9b53-830c112cca9f/scratchpad/audit/audit_sheet.jpg`. Its tile numbers match the finding numbers here.
Paths below are relative to `/tmp/claude-0/-home-user-Kirthi/faf36dbd-5653-5766-9b53-830c112cca9f/scratchpad/audit/`. `views/…` are the pre-cut views and `tmp/…` are the auditors' crops.

Note: the panoramas were rendered before `mods/v6_doors.py` existed. Findings #16 and #27 are already patched in v6 at render time, but they are still wrong in v5.blend and in the panoramas.

---

## 1. Summary

**45 confirmed findings: 6 high, 20 medium, 19 low.** 7 findings were rejected.

| Room | High | Medium | Low |
|---|---|---|---|
| Dining / Kitchen / Foyer (shared) | 2 (#1, #2) | – | 3 (#28, #31, #39) |
| Kitchen | 1 (#3) | 1 (#13) | 3 (#32, #38, #44) |
| Living | – | 3 (#20, #22, #24) | 2 (#29, #41) |
| Family Lounge | – | 1 (#23) | – |
| All shared rooms | – | 1 (#9) | – |
| Whole flat | 1 (#6, lighting) | 1 (#25) | 1 (#43 curtains) |
| Master Bedroom / balcony | – | 2 (#7, #21) | 1 (#36) |
| Master Bathroom | – | 1 (#26) | 1 (#37) |
| Powder Room | – | 2 (#10, #11) | 1 (#33) |
| Bedroom 1 | 1 (#4) | 2 (#12, #18) | 1 (#27) |
| Bathroom 1 | – | 1 (#15) | – |
| Bedroom 2 | – | 2 (#16, #19) | – |
| Bathroom 2 | – | 1 (#8) | 1 (#34) |
| Bedroom 3 | – | 1 (#17) | – |
| Bathroom 3 | 1 (#5) | 1 (#14) | 1 (#35) |
| Bedrooms 1-3 (shared) | – | – | 2 (#40, #45) |
| Passage & Linen | – | – | 1 (#30) |
| Maid's room / bath (no panorama) | – | – | 1 (#42) |

By category:

| Category | Findings |
|---|---|
| placement | 19 |
| design-rule | 8 |
| abrupt-end | 6 |
| geometry | 4 |
| material | 3 |
| lighting | 2 |
| other | 3 |

---

## 2. Confirmed findings

### HIGH

**#1 Dining / Kitchen / Foyer — White ceiling disc lights clash with the timber beams**
- **What is wrong:** Each room has a flat white "saucer" ceiling light from the plan.
  - In the dining room the main beam runs straight through the disc. About 9 cm of disc sticks out on each side.
  - In the kitchen the disc is half-buried in a rafter, by about 6 cm.
  - The foyer disc sits on top of Pendant #10.
  - All three rooms already have pendants, so the discs are redundant and add a generic modern note.
- **Evidence:**
  - Crops: `tmp/me/dining_y242_p30_f30.jpg`, `tmp/me/kitchen_y60_p80_f60.jpg`, `tmp/me/family_y97_p13_f20.jpg`.
  - Views: `views/dining_y270_p0.jpg` (top right), `views/kitchen_y090_ceil.jpg`.
  - 'Dining – Light fixture' spans x −1.42..−1.015 at z 2.83–2.895. 'Dining – beam main' spans x −1.33..−1.11 at z 2.62–2.90.
  - 'Kitchen – Light fixture' spans y 5.694..6.099. 'Kitchen – rafter.001' spans y 6.04..6.16.
- **Cause:** build_v3.py lines 386-392 add the plan fixture to `replaced_keys` only when the room's pendant comes from `lamps.make_pendant`. These rooms got their pendants later, in restyle.py section 6, so the discs survived.
- **Fix:**
  - In restyle.py section 6, delete 'Dining – Light fixture', 'Kitchen – Light fixture' and 'Foyer – Light fixture'.
  - Keep the point lights but move them out of the timber: 'Dining – Light' to (−2.3, 1.31, 2.55), and 'Kitchen – Light' to y ≈ 5.65.
  - Long term: in build_v3.py (~line 389), add `(room, 'Light fixture')` to `replaced_keys` for every room that gets a pendant in restyle.
- **Re-render:**
  - Panoramas: dining, kitchen, family, living, foyer.
  - Bakes: dining, kitchen, foyer.
  - Video: about 6–25 s and 140–160 s.
- Confidence: 0.95.

**#2 Dining / Living — Dining rafters and beam plates stop in mid-air**
- **What is wrong:** Five rafters and both beam plates end with square cut ends at x ≈ 0.98, in flat ceiling above the open living area. Nothing supports them there.
- **Evidence:**
  - Crop: `tmp/me/dining_y300_p30_f50.jpg`.
  - Views: `views/dining_y315_p0.jpg`, `views/living_y090_p0.jpg` (top left), `views/dining_y000_ceil.jpg`.
  - All 'Dining – rafter*' and 'beam plate*' objects span x −3.419..0.981. There is no wall or beam at x ≈ 1.
- **Fix:** In the restyle.py dining beams section, add 'Dining – beam plate E'. Use the same section as the main beam (0.22 × 0.28 m, z 2.62–2.90), spanning x 0.87–1.09 and y −0.433..4.008, so the rafters frame into it.
  - Alternative: run the rafters and plates through to the living east wall (x ≈ 4.47). This must be checked against the living track spots.
- **Re-render:**
  - Panoramas: dining, living, foyer, family.
  - Bakes: dining, living.
  - Video: about 3–25 s and 140–160 s.
- Confidence: 0.95.

**#3 Kitchen — Stainless sink, steel handles, free-standing fridge and exposed black-glass oven**
- **What is wrong:** DESIGN.md asks for a stone sink, no stainless or chrome, and appliances hidden behind timber panels. Instead the kitchen has:
  - a brushed-steel undermount sink;
  - a fridge that stands proud of the pantry, with a graphite side panel, a black display, a long steel bar handle and a top lower than the pantry;
  - a black-glass oven with a "12:45" clock on show;
  - steel trim on the hood and under the wall units.
- **Evidence:**
  - Views: `views/kitchen_y135_p0.jpg` (sink), `views/kitchen_y180_p0.jpg` and `views/kitchen_y225_p0.jpg` (fridge), `views/kitchen_y000_p0.jpg` (oven), `views/kitchen_y045_p0.jpg` (hood).
  - Materials: 'Kitchen satin steel' (metallic 1.0) and 'Kitchen graphite panel'.
- **Fix (mods/kitchen.py):**
  1. Make `_sink_bowl` honed stone ('Kitchen calacatta', or soapstone with metallic 0 and roughness 0.6).
  2. In `_fridge`: make it flush and full height with the pantry, give it walnut side and top panels, remove the display, and use brass cup pulls instead of `_bar_handle`.
  3. Put the oven behind a walnut lift-up flap, or move it into the tall pantry unit. Delete 'Kitchen oven clock'.
  4. Change the remaining `hwkey='steel_satin'` parts to brass or walnut.
  5. Check that the restyle.py "stainless faces -> walnut panels" step does not undo these changes.
- **Re-render:**
  - Panoramas: kitchen, dining.
  - Bake: kitchen.
  - Video: about 14–25 s and 143–150 s.
- Confidence: 0.9.

**#4 Bedroom 1 — Armchair is jammed into the nightstand and blocks the en-suite door**
- **What is wrong:** The cane armchair and the lamp nightstand stand directly in front of the Bathroom 1 door, so you cannot get into the bathroom. The chair also passes through the nightstand.
- **Evidence:**
  - Crop: `tmp/pv/b1a.jpg`. Views: `views/bed1_y090_p0.jpg`, `views/bed1_y135_p0.jpg`.
  - 'Armchair #84' spans x −7.706..−6.951, y 2.243..3.007.
  - 'Nightstand #78' spans x −7.175..−6.746.
  - Their bounding boxes overlap at x −7.175..−6.951, z 0.05..0.57. BVH finds about 1600 triangle pairs.
  - The door opening is x −7.84..−7.07.
- **Fix:** In the build_v3.py Bedroom 1 placements, or a Bedroom 1 override mod:
  - Move Armchair #84 to the window/desk corner at about (−7.3, 1.0), facing the room, or remove it.
  - Move Nightstand #78 to x ≥ −6.95 or use a 0.35 m model.
  - Keep a clear zone in front of the door at x −7.84..−7.07, y 2.2..3.07.
  - Combine this with #18.
- **Re-render:**
  - Panoramas: bed1 (and bath1).
  - Bake: bed1.
  - Video: Bedroom 1 segment, about 105–117 s.
- Confidence: 0.95.

**#5 Bathroom 3 — Rain shower head and arm are mounted over the louvred vent**
- **What is wrong:** The brass rain head, its arm and the wall rose sit on the head of the louvre opening. The mixer plate is directly under the vent.
- **Evidence:**
  - Crop: `tmp/pv/cc1.jpg`. View: `views/bath3_y270_p0.jpg`.
  - The arm rose is at x 5.33–5.39, z 2.18–2.24.
  - The vent louvres span x 5.13–5.64, z 1.85–2.30.
- **Fix:** In mods/v5_baths.py, Bathroom 3 rain-shower set, move the root 'Bathroom 3 – rain shower' from x 5.36 to x ≈ 4.85, keeping the mixer under the arm.
  - Alternative: use a ceiling drop arm at (5.36, −0.15, 2.9) and move the mixer plate to the west wall.
- **Re-render:**
  - Panorama: bath3.
  - Bake: bath3.
  - Video: about 155–166 s, if the route enters Bathroom 3.
- Confidence: 0.95.

**#6 All rooms except the master suite — Most lights are about 4700–5300 K instead of 2700 K warm white**
- **What is wrong:** Almost every light uses an RGB tint with `use_temperature=False`:
  - room point lights (1, 0.84, 0.64), set in build_v3.py:593;
  - track spots (1, 0.84, 0.68), set in restyle.py:103;
  - table lamps (1, 0.79, 0.60), set in restyle.py:453;
  - bathroom lights WARM = (1, 0.76, 0.54), set in mods/v5_baths.py:36.

  In linear colour these tints come out at roughly 4700–5300 K. Only the Master Bedroom and Walk-in use blackbody 2700 K. The result is that the master reads amber while the other rooms read neutral grey. DESIGN.md lines 73-74 say everything should be warm white (about 2700 K).
- **Evidence:** Compare `views/master_y090_p0.jpg` (amber) with `views/bed2_y045_p0.jpg` and `views/bed3_y090_p0.jpg` (grey). Light dump: `tmp/dr/mats.json`.
- **Fix:**
  - Add a "light temperature" pass at the end of restyle.py. For every LIGHT except 'Sun golden', set `use_temperature=True`, `temperature=2700` (2400 for diyas and candles), and `color=(1,1,1)`.
  - Set the same properties at source in build_v3.py:593, restyle.py:103 and restyle.py:453.
  - In v5_baths.py, replace WARM with a helper that sets temperature the same way v5_master.py does.
  - Blackbody 2700 K is dimmer, so raise energies by about 10–20%. Check with a ≤640 px, 16 spp still of bed2 and living. Leave the view white balance (WB 6600) as it is.
- **Re-render:**
  - Panoramas: 13 of 16 (all except master, walk-in and deck).
  - Bakes: every room except Master Bedroom and Walk-in.
  - Video: about 0–35 s and 75–185 s.
- Confidence: 0.9.

### MEDIUM

**#7 Family Lounge / Master Bedroom — Master-bedroom doorway has no door leaf**
- **What is wrong:** The doorway has a teak lining and a threshold, but no leaf, hinges or handle. Every other bedroom has a door, so the main bedroom has no privacy.
- **Cause:** This was deliberate for the camera path. restyle.py section 6b (~line 216) deletes the leaf.
- **Evidence:** Views: `views/master_y045_p0.jpg`, `views/family_y270_p0.jpg`, `views/family_y315_p0.jpg`.
- **Fix:**
  - Remove the deletion in restyle.py section 6b.
  - In mods/v6_doors.py, swing 'Door Family Lounge – Master Bed leaf' (with its hinges and handle) 90° open into the master, about the hinge at x ≈ 0.10, as already done for the Bathroom 1 door.
  - Check that it clears Nightstand E and the camera path at x ≈ 0.6.
- **Re-render:**
  - Panoramas: master, family.
  - Bakes: master, family.
  - Video: about 30–42 s and 65–72 s.
- Confidence: 0.9.

**#8 Bathroom 2 — Right vanity sconce clips the shower glass and its brass channel**
- **What is wrong:** The right globe sconce sits on the shower-screen line.
- **Evidence:**
  - Crop: `tmp/pv/bb1.jpg`. View: `views/bath2_y045_p0.jpg`.
  - 'sconce 1 globe' spans x −6.33..−6.19 and crosses the glass at x −6.204..−6.196.
  - The sconce plate touches the screen channel. BVH finds 250 triangle pairs.
- **Fix:** In mods/v5_baths.py (Bathroom 2 mirror/sconce block), move the sconces to x −7.00 and −6.36, giving about 8 cm clearance from the glass.
  - Alternative: shift the mirror, sconces and vanity 0.12 m west.
  - Optional: give the Bathroom 1 sconce 3–5 cm more clearance.
- **Re-render:**
  - Panorama: bath2.
  - Bake: bath2.
  - Video: about 88–100 s, if the route enters Bathroom 2.
- Confidence: 0.9.

**#9 Foyer / Living / Dining / Kitchen / Family / Passage / Bedrooms 1-3 — No skirting boards**
- **What is wrong:** Plaster walls run straight into the oak floor. Skirting exists only in the master, the powder room and Bathroom 1. The junction looks unfinished and inconsistent with the master's teak skirting.
- **Evidence:** Views: `views/family_y180_p0.jpg`, `views/living_y045_p0.jpg`, `views/dining_y180_p0.jpg`, `views/foyer_y090_floor.jpg`. Object scan: `tmp/v7/q.json`.
- **Fix:**
  - Turn mods/v5_master.py `_skirting` (line 386; 90 × 12 mm teak) into a function that takes a room rectangle and its openings.
  - Call it from a new restyle.py section for each room above, using the rectangles in tour/rooms.json.
  - Break the runs at door linings and sliders, and stop them at the kitchen plinth.
  - On brick walls, skip the skirting and leave a 10 mm shadow gap.
- **Re-render:**
  - Panoramas: foyer, living, dining, kitchen, family, bed1, bed2, bed3.
  - Bakes: the same rooms plus Passage & Linen.
  - Video: about 0–30 s, 79–123 s and 125–175 s.
- Confidence: 0.9.

**#10 Powder Room — Skirting runs straight across the doorway**
- **What is wrong:** An 8 cm high olive skirting strip crosses the doorway threshold.
- **Evidence:**
  - View: `views/powder_y000_floor.jpg` (centre, y ≈ 435).
  - 'Powder Room – skirting E' spans y 3.168..4.698 at x −3.58. The door opening is y 3.199..3.943.
  - Note: the stone threshold does exist. Only the skirting is wrong.
- **Fix:** In mods/v5_baths.py `powder()` (~lines 1256-1260), fix the `_openings()` tolerance for the E wall: the door lining sits in the same plane as x1 = −3.569. Alternatively pass the hole explicitly as `holes=[(3.199, 3.943, …)]`.
- **Re-render:**
  - Panorama: powder.
  - Bake: powder.
  - Video: about 133–145 s.
- Confidence: 0.9.

**#11 Powder Room — Palm mural skips a 20 cm pier in the NE corner**
- **What is wrong:** A plain plaster strip runs from floor to ceiling beside the mirror, breaking the full-room mural.
- **Evidence:**
  - Crop: `tmp/pv/pw3.jpg` (x ≈ 385–435). View: `views/powder_y000_p0.jpg` (far left).
  - The 'Walls' face at y 4.697, x −3.769..−3.469 is 'Plaster neutral'. The mural swap (`_wall_slot`) only replaces the 'Wallpaper powder_palm' and 'Plaster Paint Powder Room' slots, so this face was missed.
- **Fix:** In mods/v5_baths.py `powder()`, after `_wall_slot`:
  - bisect that face at x = −3.569;
  - assign 'Baths palm panorama' to every vertical Walls polygon inside the powder rectangle that faces into the room;
  - extend the mural's perimeter mapping so the pattern continues into the corner.
- **Re-render:**
  - Panorama: powder.
  - Bake: powder.
  - Video: minimal.
- Confidence: 0.85.

**#12 Bedroom 1 — Feature wallpaper stops at the bathroom door jamb**
- **What is wrong:** The floral paper ends at the jamb. The strip above the door head (2.1–2.9 m) and the strip to the west corner are plain paint on the same wall plane.
- **Evidence:** Crop: `tmp/pv/b1a.jpg`. View: `views/bed1_y135_p0.jpg`.
- **Fix:** In mods/wallpapers.py, entry 'buta_ochre' (bed1), paper the full north wall (x −7.869..−3.469, z skirting top..2.9). Cut a hole only for the door (x −7.84..−7.07, z 0..2.1), using the same hole logic as `wall_panel(holes=…)`.
- **Re-render:**
  - Panorama: bed1 (and bath1).
  - Bake: bed1.
  - Video: about 106–115 s.
- Confidence: 0.8.

**#13 Kitchen (view into Utility) — Cartoon green blob tree through the utility window**
- **What is wrong:** A smooth, saturated placeholder tree outside the window clashes with the photoreal backdrop. It is visible from the main kitchen.
- **Evidence:**
  - Crop: `tmp/me/kitchen_y180_p5_f40.jpg`. View: `views/kitchen_y135_p0.jpg`.
  - Source: 'West Balcony – Decor' (materials leaf, leaf2 and 'Wood trunk', x −9.28..−8.2).
- **Fix:** In the West Balcony decor generator (restyle.py or mods/decor.py), remove the blob tree and replace it with the potted_plant_01 or fern asset, no taller than 1.2 m. Alternatively set `hide_render` on those parts. The fix must survive the v7_kitchen.py rebuild.
- **Re-render:**
  - Panorama: kitchen.
  - Bake: kitchen.
  - Video: check about 132–142 s.
- Confidence: 0.9.

**#14 Bathroom 3 — Brick-slip courses jump at the window/vent cut-out**
- **What is wrong:** Brick rows below the opening do not line up with those in the pier beside it, and there is a vertical seam at the jamb. Each sub-panel created by `wall_panel(holes=…)` gets its own UV origin.
- **Evidence:** Crop: `tmp/pv/cc1.jpg`. Views: `views/bath3_y225_p0.jpg`, `views/bath3_y315_p0.jpg`.
- **Fix:** In mods/v5_baths.py, `m_brick()` or the 'brick accent' `wall_panel` call (~line 1412), drive the texture in world space. Either use Object coordinates or a box projection, or rewrite the UVs as (along-wall distance, z) / tile. Apply the same fix to the Bathroom 1 and Bathroom 2 brick.
- **Re-render:**
  - Panorama: bath3 (plus bath1 and bath2).
  - Bakes: the same rooms.
  - Video: about 153–160 s.
- Confidence: 0.85.

**#15 Bathroom 1 — Shower walls are plain matte plaster**
- **What is wrong:** The relief finish stops at the screen line (x −6.279). Behind the screen the wet bay (x −6.26..−5.44) is flat 'Baths sand plaster', which reads as painted drywall in a shower.
- **Evidence:** Crop: `tmp/pv/ba1.jpg`. View: `views/bath1_y000_p0.jpg`.
- **Fix:** In mods/v5_baths.py `bath1()`, after the screen block:
  - add a full-height `wall_panel` cladding on the N, S and E faces of the bay, with t = 0.012, in honed black or sand stone tile, or tadelakt;
  - optionally add a 0.3 × 0.6 m niche on the E wall;
  - move the shower set and drain 0.012 m out so they sit on the new face.
- **Re-render:**
  - Panorama: bath1.
  - Bake: bath1.
  - Video: new bathrooms section only.
- Confidence: 0.85.

**#16 Bedroom 2 — Desk chair is pinned between the desk and the bed footboard**
- **What is wrong:** The desk front is 0.70 m from the footboard, which leaves only 0.26 m behind the chair. v6_doors tucks the chair in only at render time.
- **Evidence:** Views: `views/bed2_y000_p0.jpg`, `views/bed2_y000_floor.jpg`.
- **Fix:**
  - In out/plan.json (Bedroom 2), change the Table bbox from [400,1260,540,1310] to [400,1260,540,1298].
  - Move the Chair from (470,1332) to (470,1318).
  - Bake the chair tuck into restyle.py instead of applying it at render time.
  - Note: moving the desk to the west wall does not work, because that wall holds the window.
- **Re-render:**
  - Panorama: bed2.
  - Bake: bed2.
  - Video: new Bedroom 2 segment.
- Confidence: 0.85.

**#17 Bedroom 3 — Floor plant stands in the open half of the balcony slider**
- **What is wrong:** The open gap of the slider is x 8.66–9.50. The pot (x 9.12–9.50) and the parked curtain stand inside it, leaving only about 0.33 m clear.
- **Evidence:** Crop: `tmp/pv/c2.jpg`. View: `views/bed3_y270_p0.jpg`.
- **Fix:** In out/plan.json, move the Bedroom 3 Plant from px (1972,1062) to (1765,1062), which is about (7.14, −0.05) in Blender metres. Optionally tie back the east curtain.
- **Re-render:**
  - Panoramas: bed3 (and deck).
  - Bake: bed3.
  - Video: new Bedroom 3 segment.
- Confidence: 0.85.

**#18 Bedroom 1 — Wardrobe is only 0.28–0.43 m from the bed**
- **What is wrong:** The duvet is 0.28 m and the bed frame 0.43 m from the wardrobe front, along the full bed length. The lower drawers cannot be pulled out, and no one can stand at the wardrobe.
- **Evidence:** Crop: `tmp/v28/bed1_gap.jpg`. View: `views/bed1_y045_p0.jpg`.
- **Fix:** Add a furniture-nudge section (in mods/v6_doors.py or a new v7 mod) that moves the roots 'Bed #77', 'Nightstand #78', 'Nightstand #79' and 'Rug #76' by dx = −0.30. This leaves 0.73 m clear. Re-centre the bed-wall pendant or art if needed. Combine this with #4.
- **Re-render:**
  - Panorama: bed1.
  - Bake: bed1.
  - Video: Bedroom 1 segment.
- Confidence: 0.85.

**#19 Bedroom 2 — Wardrobe is 0.37 m from the bed, and a nightstand blocks its lowest drawer**
- **What is wrong:**
  - The duvet is 0.37 m from the wardrobe.
  - 'Nightstand #97' stands directly in front of 'Wardrobe #98 drawer3 / door3', touching the front plane, so that drawer cannot open.
- **Evidence:** View: `views/bed2_y315_p0.jpg`.
- **Fix:** In the same nudge section as #18, move 'Bed #95', 'Nightstand #96', 'Nightstand #97' and 'Rug #94' by dx = −0.30. Then re-check that Chair #100 and Pouf #102 stay clear.
- **Re-render:**
  - Panorama: bed2.
  - Bake: bed2.
  - Video: Bedroom 2 segment.
- Confidence: 0.85.

**#20 Living — Plant pot sits on the open slider track, tangled in the curtain and sunk into the brick**
- **What is wrong:** A large terracotta urn stands in the open half of the deck slider. The sheer curtain falls through it, and the pot reaches into the brick wall.
- **Evidence:**
  - Views: `views/deck_y090_p0.jpg`, `views/living_y315_p0.jpg` (bottom left).
  - The root 'Living – Plant #22' is at (4.237, −0.305). The pot reaches x 4.56, past the wall face at 4.467. BVH finds about 4500 pairs against the curtain.
- **Fix:** In restyle.py, add `('Living – Plant #22', (4.15, 0.40))` to the relocation loop (~line 315). Check it against Side table #19 and move #19 to x ≈ 3.6 if they collide.
  - Alternative: move the plant onto the deck at (4.25, −0.95).
- **Re-render:**
  - Panoramas: living, deck.
  - Bakes: living, deck.
  - Video: living segment and final deck segment.
- Confidence: 0.85.

**#21 Master Bedroom (balcony) — Balustrade has a bright brushed-steel handrail and standoffs**
- **What is wrong:** DESIGN.md says no stainless or chrome, and that frames are black steel. The silver rail and standoffs also clash with the black slider frames next to them.
- **Evidence:** Views: `views/master_y000_p0.jpg`, `views/master_y315_p0.jpg`. The material is 'Steel brushed', from mods/doors.py:227 `_steel()`.
- **Fix:** In mods/doors.py:227, change `_steel()` to `mat('Steel blackened', '#1b1a19', rough=0.45, metallic=0.65)`. Also add 'Steel brushed' to the restyle.py section 2 recolour loop. Do not touch `cg_steel`.
- **Re-render:**
  - Panorama: master.
  - Bake: master.
  - Video: about 35–42 s and 69–75 s.
- Confidence: 0.9.

**#22 Living — No antique focal piece**
- **What is wrong:** DESIGN.md asks for 1–2 antique focal pieces in each main room. All living-room furniture is new: a boucle sofa, cane chairs, a marble coffee table and brass side tables.
- **Evidence:** Views: `views/living_y135_p0.jpg`, `views/living_y000_p0.jpg`. Root list: `tmp/geo/inv.json`.
- **Fix:** Replace 'Living – Round table #16' with a carved teak sandook or brass-bound trunk used as the coffee table (about 1.0 × 0.55 × 0.42 m), kept on Rug #11. Make it a new casegoods builder called from restyle.py, or change the type of item #16 in the build_v3 placement table. Do not put a console on the brick wall, because the sofa is there.
- **Re-render:**
  - Panoramas: living, foyer, dining, family.
  - Bake: living.
  - Video: about 2–16 s, 128–133 s and 170–177 s.
- Confidence: 0.8.

**#23 Family Lounge — Petrol/indigo palette is missing, there is no antique, and the SW wall is bare**
- **What is wrong:** The walls are ivory and the only blue is in the kilim. The west wall holds a single cane chair, and none of the furniture is antique.
- **Evidence:** Views: `views/family_y225_p0.jpg`, `views/family_y135_p0.jpg`.
- **Fix:**
  1. Paint the west wall (x ≈ −3.47, y −5.36..−2.4) in petrol limewash (#0b4a63) in the restyle.py room-paint table. Paint does not count against the one-wallpaper rule.
  2. In mods/soft.py, use indigo or petrol cushions and throw.
  3. Put a carved teak almirah (1.0 × 0.5 × 1.9 m) or a brass-bound trunk against that wall, with Armchair #133 angled beside it or replaced by an indigo velvet chair. Keep it against the wall, not as a divider.
- **Re-render:**
  - Panoramas: family (dining and kitchen glimpses).
  - Bake: family.
  - Video: about 23–35 s and 170–181 s.
- Confidence: 0.8.

**#24 Living — The specified tan-leather lounge chair is missing**
- **What is wrong:** DESIGN.md specifies a tan-leather Eames-style lounge chair. Instead both living chairs are the same cane Jeanneret model, which is also used in Family #133 and Bedroom 1 #84.
- **Evidence:** Views: `views/living_y135_p0.jpg`, `views/dining_y000_p0.jpg`.
- **Fix:** Add a new builder `mods/seating.py make_lounge_chair` (walnut shell, 'Leather tan', 5-star base, about 0.84 × 0.85 × 0.84 m, plus an ottoman). Use it in place of 'Living – Armchair #14', angled about 30° toward the brick wall. Keep #13 as the single cane chair.
- **Re-render:**
  - Panoramas: living, dining, foyer.
  - Bake: living.
  - Video: about 2–16 s, 128–133 s and 170–177 s.
- Confidence: 0.85.

**#25 Whole flat — Identical decor repeated so often it looks copy-pasted**
- **What is wrong:**
  - The same urli appears 6 times. Two are in one frame in dining.
  - The same round brass mirror is used in the foyer, dining and powder room. The first two are in one frame in `views/living_y135_p0.jpg`.
  - The same fiddle-leaf urn appears twice in `views/master_y315_p0.jpg`.
  - All three bedrooms and the passage have the same wardrobe.
  - The same cane chair appears four times.
- **Evidence:** Views: `views/dining_y225_p0.jpg`, `views/living_y135_p0.jpg`, `views/master_y315_p0.jpg`. Root list: `tmp/geo/inv.json`.
- **Fix:** In the build_v3 placement table and decor.py:
  - Keep Foyer Urli #5 only. Replace Dining #45 with brass candle stands, Living #17 with books and a brass bowl, and Family #132 with a terracotta bowl.
  - Make Dining Mirror #42 an arched or sunburst teak frame.
  - Vary plant species and pots, e.g. Master #122 as a snake plant in jute, and #216 as a bougainvillea.
  - Give each bedroom wardrobe different fronts (cane, fluted teak, sage paint).
- **Re-render:**
  - Panoramas: depends on the swaps; up to foyer, living, dining, family, deck, master, bed1–3 and powder.
  - Bakes: the same rooms.
  - Video: most of the route.
- Confidence: 0.75.

**#26 Master Bathroom — Deep-green marble ensuite is underexposed; the shower and WC read almost black**
- **What is wrong:** The rain head, mixer and glass are barely legible, and the wall below the mosaic falls off to near black.
- **Evidence:** Views: `views/master_bath_y270_p0.jpg`, `views/master_bath_y090_p0.jpg`. Downlights are 48 / 14 / 36 W, and 'Baths verde marble' covers about 28 m².
- **Fix:** In mods/v5_baths.py:
  - (~line 1330) raise the downlights to 60 / 40 / 70 W and widen the shower spot to 75°;
  - add a 2700 K LED strip in the shower niche or along the bench edge;
  - in m_tiles 'verde' (~line 163), raise the albedo by about 20% and the roughness from 0.12 to 0.2.
- **Re-render:**
  - Panorama: master_bath.
  - Bake: master_bath.
  - Video: master bath segment.
- Confidence: 0.8.

### LOW

**#27 Bedroom 1 — Floor plant stands in the door opening and inside the door swing**
- **What is wrong:** The pot at x −4.823..−4.442 sits in the opening (x −4.569..−3.769) and 0.68 m from the hinge, inside the 0.8 m swing. v6_doors.py:59 moves it, but only in v6.
- **Evidence:** Crop: `tmp/pv/b1b.jpg`. View: `views/bed1_y315_p0.jpg`.
- **Fix:** Make the move canonical by applying dx = −0.85 to 'Bedroom 1 – Plant #85' in the base placement, then remove the one-off from v6_doors.
- **Re-render:** panorama bed1; bake bed1.

**#28 Dining — Palm wallpaper stops about 13 cm short of the powder-room door frame**
- **What is wrong:** Cream slivers are left at y 3.067–3.199 and over the door head.
- **Evidence:** Crop: `tmp/me/dining_y180_p10_f30.jpg`. View: `views/dining_y180_p0.jpg`.
- **Fix:** In the palm_dark panel (build_v3.py ~line 461 WALLKEYS, or mods/wallpapers.py):
  - extend the panel to y 3.199;
  - add a head piece over the door at y 3.199..3.943, z 2.10..2.898, with the same UV scale (repeat_m 1.9);
  - optionally add a 12 mm teak architrave.
- **Re-render:** panorama dining; bake dining; video about 14–23 s and 133–145 s.

**#29 Living — Floor lamp shade overlaps the Bedroom 3 door jamb by 8 cm**
- **Evidence:** Crop: `tmp/me/living_y60_p5_f40.jpg`. View: `views/living_y045_p0.jpg`.
- **Fix:** Move 'Living – Floor lamp #21' from (4.237, 2.906) to (4.20, 2.40) in the living placement.
- **Re-render:** panorama living; bake living.

**#30 Passage & Linen — Pale pine-look slab wardrobe clashes with the teak and walnut**
- **Evidence:** Crop: `tmp/me/family_y130_p10_f40.jpg`. Material 'Wood #c7a274'.
- **Fix:** In mods/storage.py, Wardrobe #87: use walnut or 'Door teak' with `style='shaker'` and aged-brass pulls.
- **Re-render:** panoramas family, deck; family/passage bake; video about 82–88 s and 118–123 s.

**#31 Foyer / Living — Thin seam lines across the ceiling**
- **What is wrong:** Overlapping 'Ceilings' slabs have different undersides (z 2.903 vs 2.909) along x ≈ 1.03–1.23.
- **Evidence:** Crop: `tmp/me/foyer_y200_p50_f60.jpg`. View: `views/dining_y000_p0.jpg`.
- **Fix:** In the build_v3.py ceiling generator, use one underside z, union the slabs, merge by distance (1 mm), and recalculate normals.
- **Re-render:** panoramas foyer, living, dining.

**#32 Kitchen — Stock pyramid chimney hood with a black control strip**
- **Evidence:** Views: `views/kitchen_y090_p0.jpg`, `views/kitchen_y045_p0.jpg`.
- **Fix:** In mods/kitchen.py `_hood()`, use a limewash mantel hood with a teak lintel shelf; reuse the v7_kitchen rounded hood if possible. Drop the glass strip and buttons.
- **Re-render:** panorama kitchen; video about 16–23 s.

**#33 Powder Room — Towel shelf squeezed beside the vanity end; the towel hangs half behind the marble**
- **Evidence:** Crop: `tmp/pv/pw1.jpg`.
- **Fix:** In mods/v5_baths.py `powder()`, change to `_put(sh, rect, 'S', -4.85, z=0.98)`, on the south wall, west of the door swing. The east wall at y 3.2–3.94 is the doorway, so it cannot go there.
- **Re-render:** panorama powder.

**#34 Bathroom 2 — Open door leaf covers the lower corner of the louvre vent**
- **What is wrong:** About 0.28 × 0.22 m of the vent is hidden behind the leaf.
- **Evidence:** View: `views/bath2_y180_p0.jpg`.
- **Fix:** In out/plan.json, raise the vent sills for Bath 2 and Bath 1 from 1.85 to 2.15 m (top at 2.60), then rebuild the cut.
- **Re-render:** panoramas bath2, bath1.

**#35 Bathroom 3 — Vanity reed grain runs across the flutes (faint waffle look)**
- **What is wrong:** The "stretched side" part of the original claim was not confirmed. Only the grain direction on the reeds is off.
- **Evidence:** Crop: `tmp/pv/cc2.jpg`.
- **Fix:** In mods/v5_baths.py (~line 1083), give the reeds a 'Baths teak vertical' copy with its mapping rotated 90°.
- **Re-render:** optional.

**#36 Master Bedroom — Plant pot pushed about 15 cm into the south wall and window seat**
- **Evidence:** Crop: `tmp/v28/master_plant.jpg`. View: `views/master_y270_p0.jpg`. Root at (0.71, −9.063); wall face at −9.113.
- **Fix:** Move the root to (0.72, −8.80) in v5_master.py.
- **Re-render:** panorama master.

**#37 Master Bathroom — Basin mixer lever is buried in the bottom rail of the bronze mirror**
- **What is wrong:** The lever rose (z 1.216–1.264) sits inside the mirror rail (z 1.23–1.248). The basin looks as if it has no handle.
- **Evidence:** View: `views/master_bath_y180_p0.jpg`.
- **Fix:** In mods/v5_baths.py:1304, change to `_put(mi, rect, 'W', vy-0.12, z=1.75)`, which puts the bottom rail at 1.30.
- **Re-render:** panorama master_bath.

**#38 Kitchen — Hidden duplicate floor pot inside the base cabinets**
- **What is wrong:** 'Kitchen – Pot plant #57' is buried in the cabinets. A worktop herb already replaces it, so this is invisible stray geometry.
- **Fix:** Delete it in mods/kitchen.py, using the v7_main_kitchen.cleanup pattern.
- **Re-render:** none.

**#39 Dining — End armchair arms run about 9.5 cm into the table footprint**
- **Evidence:** View: `views/dining_y225_p0.jpg` (bottom right).
- **Fix:** In restyle.py, set the root y of Chair #34 to −0.100 and of Chair #33 to 2.723.
- **Re-render:** panorama dining; bake dining; video about 7–30 s.

**#40 Bedrooms 1-3 — All six nightstands float 5 cm above the floor**
- **Evidence:** Crop: `tmp/geo/bed2_ns.jpg`. Root z = 0.050 for all six.
- **Fix:** In build_v3.py (~line 552), drop the 0.05 offset and lower the lamps from 0.57 to 0.52.
- **Re-render:** panoramas bed1–3; bakes bed1–3.

**#41 Living — Pouf #24 touches Armchair #13 (1–2 cm)**
- **Fix:** In restyle.py, change the pouf root y from 2.45 to 2.51.
- **Re-render:** none needed on its own.

**#42 Maid's Room / Bath — WC 12 cm into the wall and touching the shower; table covers 13 cm of the utility door; bed 4.6 cm into the wall**
- These rooms are not covered by any panorama or the video.
- **Fix:** In the build_v3 placements, move the WC −0.12 in y and +0.03 in x, the table −0.13 in x, and the bed −0.05 in y.
- **Re-render:** maid bakes only.

**#43 Living / Family / Bedroom 3 / Master — Curtain stacks and rod ends run 1–12 cm into side walls**
- **Fix:** In soft.py, clamp the rod extents to the wall faces minus 0.03 m (Living xmax 4.46; Bedroom 3 xmax 9.52; Family ymin −5.33; Master ymin −9.08).
- **Re-render:** barely visible.

**#44 Kitchen — Cabinets read as honey oak, not warm walnut**
- **Evidence:** Views: `views/kitchen_y000_p0.jpg`, `views/kitchen_y045_p0.jpg`.
- **Fix:** In restyle.py:115, use `pbr_material('Kitchen walnut','walnut_veneer', tile=1.2, value=0.55, saturation=1.1)`.
- **Re-render:** panorama kitchen (and the kitchen seen from dining and family); bake kitchen; video kitchen segment.

**#45 Bedrooms 1-3 — Desks and desk chairs are pale blonde oak against the teak furniture**
- **Evidence:** Views: `views/bed3_y180_p0.jpg`, `views/bed1_y180_p0.jpg`.
- **Fix:** In build_v3.py:
  - lines 343-345: when `style == 'desk'`, use `wood='#8f5d36'`;
  - line 340: change the chair wood to `#8f5d36`;
  - line 353: change Bedroom 1 nightstands from 'oak' to 'teak'.
- **Re-render:** panoramas bed1–3; bakes bed1–3.

---

## 3. Fix plan (grouped by script)

| Script / section | Findings |
|---|---|
| **build_v3.py** | ceiling slab union (#31) · `replaced_keys` for Light fixtures (#1) · light colour → blackbody, line 593 (#6) · nightstand z offset, line ~552 (#40) · desk/chair/nightstand wood, lines 340-353 (#45) · Bedroom 1 placements: armchair and plant (#4, #27) · maid placements (#42) · palm_dark extent (#28, if not done in wallpapers.py) |
| **out/plan.json** | Bed 2 desk and chair (#16) · Bed 3 plant (#17) · vent sills Bath 1/2 (#34) |
| **restyle.py** | §2 'Steel brushed' recolour (#21) · beams: dining plate E (#2) · §6 delete disc fixtures and move point lights (#1) · walnut value, line 115 (#44) · track spots line 103 and lamps line 453 temperature, plus a final light-temperature pass (#6) · relocation loop ~315: Living Plant #22, Floor lamp #21, Pouf #24, dining end chairs (#20, #29, #41, #39) · new skirting section (#9) · family petrol wall (#23) · §6b keep the master door leaf (#7) |
| **mods/v6_doors.py** (or a new v7 nudge mod) | master door opened 90° (#7) · Bed 1 / Bed 2 bed groups dx −0.30 (#18, #19) · drop the plant one-off once canonical (#27) |
| **mods/kitchen.py** | sink, fridge, oven, steel parts (#3) · hood (#32) · delete Pot plant #57 (#38) |
| **mods/v5_baths.py** | WARM → 2700 K (#6) · Bath 3 shower move (#5), brick world UVs (#14), reed grain (#35) · Bath 2 sconces (#8) · Bath 1 shower cladding (#15) · powder: E skirting hole (#10), NE pier mural (#11), towel shelf (#33) · master bath: lights and verde (#26), mirror z (#37) |
| **mods/wallpapers.py** | Bed 1 full north wall (#12) · dining palm extent and door head (#28) |
| **mods/v5_master.py** | generalised `_skirting` (#9) · Plant #122 (#36) |
| **mods/doors.py** | `_steel()` → blackened (#21) |
| **mods/soft.py** | curtain clamps (#43) · family indigo soft furnishings (#23) |
| **mods/storage.py** | passage wardrobe (#30) · varied bedroom wardrobe fronts (#25) |
| **casegoods / seating / decor** (new builders) | living trunk (#22) · family almirah (#23) · lounge chair (#24) · decor de-duplication (#25) · West Balcony tree (#13) |

**Suggested order:**
1. All placement and geometry fixes.
2. Material and finish fixes.
3. The light-temperature pass (#6) last, followed by energy re-balancing with ≤640 px, 16 spp test stills of bed2, living and master.

**What must be re-rendered.** The global lighting fix (#6) together with the master items (#7, #21, #26, #36, #37) touches every panorama, so plan for a full re-render.

| Output | Scope | Rough cost (4 cores) |
|---|---|---|
| Panoramas | all 16: foyer, living, dining, kitchen, family, deck, master, walkin, master_bath, powder, bed1, bath1, bed2, bath2, bed3, bath3 | 16 × ~7 min ≈ **1.9 h** |
| 3D bakes | Foyer, Living, Dining, Kitchen, Family Lounge, Passage & Linen, Deck, Master Bedroom, Master Bath, Powder, Bed 1–3, Bath 1–3 (14–16 rooms; Walk-in only if the door or balustrade show) | 15 × 10–25 min ≈ **2.5–6 h** |
| Video | nearly the whole route, about 0–185 s; only the master section (about 42–65 s) is largely unaffected | at 24 fps ≈ 4,400 frames × 22 s ≈ **27 h** (about 8.8 min per second of video). Without #6, only about 0–35 s plus the bedrooms/baths and return sections (~120 s) ≈ 18 h. |

**If you need to save time:**
- High findings only, without the lighting fix: re-render panoramas dining, kitchen, family, living, foyer, bed1 and bath3 (≈ 50 min), bakes Dining, Kitchen, Foyer, Living, Bed 1 and Bath 3 (≈ 1–2.5 h), and video at about 3–25 s, 105–117 s and 140–166 s (≈ 60 s of video, about 9 h).
- Not worth a re-render on their own: #35, #38, #41, #42, #43.

---

## 4. Rejected findings

| Finding | Reason for rejection |
|---|---|
| No ceiling fans in Bedrooms 1-3 or Living | DESIGN.md asks for fans in "the lounge and bedroom", and the Family Lounge and Master have them. This is a suggestion, not a defect. |
| Powder pendants off-centre to the mirror | This is a deliberate asymmetric pair (from reference c2b3657d). It reads as intentional. |
| Bathroom 3 copies Bathroom 2 | DESIGN.md specifies this exact recipe for the "other bathrooms", and the vanity and layout already differ. |
| Jhoola post blocks the living slider | Only the last ~0.4 m of the 3.2 m opening is affected. The swing is already at the deck edge, so the proposed move would put it off the deck. |
| Passage sconce wider than its wall end | Wrong premise. The pier is 30 cm wide, not 10 cm, and the sconce fits with 14 cm to spare. |
| Duplicate coplanar accent-wall slabs (z-fighting) | The faces were misread. They are the front and back of thin slabs, 2–4 cm apart with opposite normals. No flicker is visible. |
| Mandir on the dining/family seam acts as a divider | It stands flush against the west wall and does not block the sightline or the walkway. DESIGN.md wants a mandir. |

**Not covered by any panorama:** the maid's room, wet kitchen, utility and West Balcony (checked by measurement only). Also unchecked: the 'Deck – Tulsi planter #171 pedestal' empty material slot, and the single-storey roofline seen from the deck of a "13C" flat.
