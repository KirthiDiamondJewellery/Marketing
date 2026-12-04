# Integration conflicts by package (build 4, Dec 4)

Build: `tools/integrate.py` with `tools/integration_manifest.json`. Order: v8_wallfix first (pinned to c56cdeb), then the four v7 modules, then the v8 packages.
- **Result:** 21 of 21 modules ran with no exceptions.
- **Time:** 484 s of module time, 522 s in total. The river panorama renders once (about 6 minutes) and is then served from the cache.
- **Old order (build 3):** 469 s of module time, 503 s in total.
- **Raw data:** `audit/integration_report.md` and `audit/integration_checks.json`.
- **Stills:** `renders/v8-integration/`.

## Old order compared with the new order
**v7_kitchen.** It now logs "utility door missing" and "passage posts not found".
- The sage shaker leaf and teak casing for the Utility door are no longer built (16 objects).
- It deletes 0 passage-post faces but still builds the passage arch.

**v8_walkin_pantry.** It now re-creates `Door Utility / Drying – Wet Kitchen` at the moved position, so the 0.371 m move survives.

**v8_diningwall.** It loses its kitchen-arch skirting returns and one plinth block; v8_skirting builds `Kitchen – teak skirting` instead.

**v8_decor.** It is not deterministic: two builds of the same input produce different plant drifts.

## Helper X (v7_kitchen, v8_walkin_pantry)
1. **Utility door styling.** v7_kitchen skips the shaker leaf and casing because wallfix has already rebuilt the door. Decide whether the pantry's plaster-lined door is the intent.
2. **Passage arch.** Check it against the wallfix wall at x -3.57; there are 2 BVH intersections between v7_kitchen and v8_wallfix.
3. **Open Utility door.** Hinge (-6.404, 6.279), radius 0.78 m, opens 90° into the Utility room.
   - The sweep clips the maid's-door assembly (478 vertices) and the pantry joinery corner (96 vertices).
   - The tall appliance pair at y 6.824 has only 0.46 m to the open leaf.
   - The washer (y 5.28–5.90) has 0.9 m clear.
   - The maid's door has a clear 0.9 m approach.
4. **Leftover soffit.** A 2.10 m soffit face of 834 cm² remains inside the moved Utility door lining at (-6.34, 5.89).

## v8_wallfix (apartment-13c)
1. **Renamed doors and vents.** Rebuilt pieces are named `v8_wallfix Door …` / `v8_wallfix Vent …`, so packages that look them up by the v5 name miss them.
   - v8_baths skipped `Vent West Balcony – Bath 2` and `Vent Bath 3 – Deck & Terrace Garden`, so its #34 vent raise is not applied.
   - v8_linen's LININGS lookups miss.
2. **Leftover soffits.** 2.10 m soffits remain inside `v8_walkin_a2 Door Master Bath – Master Bed lining` (700 cm²).
3. **Pieces into Walls.**

   | Piece | Depth |
   |---|---|
   | Door linings, Bed 1 / Bed 2 to Passage & Linen | 40 mm |
   | Bath 2 vent louvres | 49 mm |
   | Balcony slider sill | 26 mm |
   | Door handles | 14–16 mm |

4. **M6d terrace column.** It meets the v7 deck planter bed (253 mm) and the v8_decor drifts.

## Helper Z (v7_deck)
- **Floating:** bar stools 1–3 float 16 mm; the glazed planter floats 20 mm.
- **Into the parapet / Walls:** balustrade handrail, posts and shoe, 10–25 mm.
- **Planter bed:** it meets the M6d column.

## Helper S (v8_decor)
- **Determinism:** the package is not deterministic; seed it.
- **Already-removed targets:** 33 were removed by v7_deck, 21 by v8_family, 15 by v8_rooms and 12 by v8_wallfix.
- **Deck anthurium drifts:** they sit 100–190 mm into the planter bed.
- **Floating:** the pomegranate crown floats 11 mm.

## Helper L (v8_nursery)
- **Into Walls:** the herringbone planks run 188 mm into Walls and the crown moulding 124 mm (around x -5.72, y 1.38).
- **Overlaps:** 10 intersections with v8_wallfix pieces.

## Helpers M and B (v8_baths, v8_lighting)
- **Duplicate cove:** both packages build the Bathroom 2 and Bathroom 3 cove lip, 36 mm apart.

## Helper Y (v7_main_kitchen)
- **Window sill:** 60 mm into Walls at (-2.22, 7.64).

## Light colour (g)
These are not at 2700 K:

| Light | Package | Temperature |
|---|---|---|
| Deck bar shelf glows | v7_deck | 2000 K |
| Wet-kitchen under-unit glows | v7_kitchen | 2000 K |
| Master bath bench glow | v8_baths | 2000 K |
| Feature light glow | v8_feature_light | 2000 K |
| Nursery window fill (daylight fill) | v8_nursery | ~6500 K |
| Foyer frosted-globe emissive | v8_lighting | 2400 K |

The flames use a texture, so their colour was not checked.

## Finish families (j)
These finishes are built as separate materials by each package and do not match:

| Family | Material | Colour | Used by |
|---|---|---|---|
| Teak (spread 116/255) | `Wood teak`, `Baths teak` | #ad8055 | v5, v8_baths |
| | `Master teak dark` | #45291a | v8_wallfix |
| | `Door teak antique` | #492918 | v8_wallfix |
| | median | #714b2c | |
| Brass | `Decor brass bright` | #dfbd73 | v8_rooms |
| | median | #ad8649 | |
| Oak | `Kitchen v7 dark oak` | #6e553a | v7_main_kitchen |
| | pantry oiled oak | #b2997d | v8_walkin_pantry |

## Global step
- **Door teak retune:** mean albedo #734a2a → #7a4f2c across 24 object groups, applied as a multiply node so the grain is kept.
