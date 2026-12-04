# Cane audit: Apartment 13C (v5.blend + v8 living / diningwall / family packages)

Client, Dec 4: *"Make the chair more interesting the image shows all cane and thatched even in the dining room storage."*

**Method.** `scene/mods/v8_cane.py` was not used for this list. A separate scan opened `v5.blend` and the chained blend (v5 → v7_dining_ceiling → v8_living → v8_diningwall → v8_family). It matched object, material, node and image names against `cane|rattan|wicker|woven|weave|thatch|seagrass|bamboo|jute|basket|rush|straw|chik`. Every hit was then checked in a render or by its material.
- `weave_plain / weave_slub / weave_pile / weave_rib / weave_boucle` are generic fabric normal maps on curtains, rugs, poufs and cushions. They are not cane and are left out of the list below.
- Jute rugs and mats are woven textiles that DESIGN.md asks for ("at least one terracotta or jute element"). They are listed separately and kept.

## Cane, rattan, wicker, seagrass and bamboo found

| # | Object (root) | Room | Source (material / image / object) | Seen in | Verdict |
|---|---|---|---|---|---|
| 1 | Dining – Chair #29, #30, #31 (side) | Dining | `seat_cane` on `*_cane` back panel, v5 | 04_dining_wide (before: helper-o `lounge_chair.jpg`) | **Replace**: client's chair ×8 |
| 2 | Dining – Chair #33, #34 (ends) | Dining | `seat_cane`, v5 (v8_diningwall only slid them) | same | **Replace**: client's chair |
| 3 | Dining – Bench #32 | Dining | linen + walnut (not cane), but part of the same set | – | **Replace**: 3 client chairs on that side |
| 4 | Family Lounge – Console #127 (sofa-back sideboard that faces the dining room: the client's "dining room storage") | Family / Dining edge | `cg_cane_d9b77e` + `cane_web_v2(_h).png` on 4 door panels | 03_dining_storage | **Re-face**: reeded teak + brass bead |
| 5 | Living – Armchair #13 | Living | `seat_cane`, v5 | 01_living_chairs | **Replace**: petrol velvet barrel chair |
| 6 | v8_living Lounge chair (teak + cane) (replaced Armchair #14) | Living | `seat_cane`, from the v8_living package | 01_living_chairs | **Replace**: petrol velvet barrel chair |
| 7 | Living – Ceiling pendant | Living | `Lamp cane weave`, `Lamp cane rim` | 05_wide (top left) | **Replace**: khadi-paper shade + antique-brass rim |
| 8 | Family Lounge – TV unit #125 | Family | `Lamp cane weave` door fronts, v5 | – | Already replaced by v8_family (carved teak console). Swapped to paper only if v8_family has not run |
| 9 | Family Lounge – Armchair #133 | Family | `seat_cane` | 06_family | **Replace panel**: rust velvet. The cane is modelled as a lattice, so the lattice is hidden and a solid upholstered panel is built in its place |
| 10 | Bedroom 1 – Bed #77 | Bedroom 1 (nursery) | `bed cane webbing`, `cane_webbing_rgba/height.png` | 06_bedroom1 | **Replace panel**: upholstered sage linen |
| 11 | Bedroom 1 – Armchair #84 | Bedroom 1 | `seat_cane` (modelled lattice) | 06_bedroom1 | **Replace panel**: solid cream bouclé panel. The chair also moves 30 cm south, because in the base scene its arm ran into Nightstand #78 |
| 12 | Bedroom 1 / 2 / 3 – Ceiling pendant | Bedrooms | `Lamp cane weave`, `Lamp cane rim` | 06_bedroom1 / 3 | **Replace**: khadi paper + antique brass |
| 13 | Bedroom 3 – Bed #140 | Bedroom 3 | `bed cane webbing` | 06_bedroom3 | **Replace panel**: upholstered terracotta linen |
| 14 | Master Bedroom – Nightstand E, W | Master | `cg_cane_d9b77e` door fronts | – | **KEEP** (cane place 1) |
| 15 | Master Bedroom – chik blinds | Master | `Master chik cane` (split-cane chik) | – | **KEEP** (cane place 1). Note: v8_wallfix makes the south wall solid and removes the window and its chik, so after wallfix the master's cane is the two nightstands only |
| 16 | Master Walk-in – cane pendant | Walk-in | `Lamp cane weave`, `Lamp cane rim` | 06_master_walkin | **Replace**: khadi paper + antique brass |
| 17 | Master Walk-in – basket 1, 2, 3 | Walk-in | `wicker_basket_01/02` (+ diff, nor, rough images) | 06_master_walkin | **Replace**: the weave is modelled (22k polys), so the baskets are hidden and replaced by sewn indigo linen bins #33466B, with the lid closed on its bin. Note: v8_wallfix rebuilds the walk-in, and its new walk-in has no baskets; its pendant is now a brass globe, which v8_wallfix handles itself |
| 18 | Master Balcony – Chair #215 | Master balcony | `seat_cane` | 06_master_balcony | **Replace panel**: solid oiled teak panel (modelled lattice hidden) |
| 19 | West Balcony – Chair #186, #187, #188, #189 | West balcony | `seat_cane` (modelled lattice backs) | 06_west_balcony, 06_west_balcony_chairs, 06_bedroom1 | **Replace** (client, Dec 4: "Change the balcony chairs to teak"). Each is rebuilt as an **old-teak outdoor armchair**, #7A4F2C oiled satin: slatted seat, raked back of three slats under a capping crest rail, softly rounded arms, 2.5 mm arrises, a solid mustard #C9961C canvas pad, and no cane, wicker or rattan. They keep the same positions and facing (settle placed them 5 cm past each slider). |
| 20 | Powder Room – marble vanity (basket) | Powder | `Decor seagrass` | 06_powder | **Replace**: unglazed terracotta pot |
| 21 | Master Bedroom – full-width teak headboard panel with woven-cane insets: `v8_wallfix Master Bedroom – teak and cane headboard panel`, one mesh with slots [teak, teak_dark, cane]; in the real file the cane slot carries the scene material `Lamp cane weave` (from **v8_wallfix**, apartment-13c @ 86b6079) | Master | the `cane` slot. The matcher takes any `Master Bedroom*` object, with or without the `v8_wallfix ` prefix, whose material name matches `cane / rattan / wicker / woven / weave / webbing / thatch / seagrass` | 06_master_headboard (chain v5 → v7_dining_ceiling → living / diningwall / family → **v8_wallfix** → v8_cane) | **Re-face**: every inset becomes **madder + indigo block-print cotton** (dabu/bagru butta, 15 cm half-drop repeat, box-projected so it needs no UVs). On a mixed-material mesh only the cane slot is swapped (object-level link), and teak and teak_dark stay. A single-material modelled lattice is hidden and rebuilt as a solid panel. This is the master bedroom's one print accent. The teak frame stays. **The king bed itself is left alone** (`Master Bedroom – Bed*` and `– King*`, e.g. `Master Bedroom – King bed (antique teak)`, are skipped). The `v8_wallfix Master Walk-in – cane pendant` is swapped to antique brass inside v8_wallfix by the coordinator |

## Natural-fibre textiles (not cane, kept)
Living – Rug #11 (`Living jute`, jute fringe), Bathroom 2 and 3 – jute mat (`Baths jute braid`). These are the DESIGN.md jute thread.

## Result
Before this change, cane appeared in **11 rooms**. After it, cane survives in **1 place**:
1. **Master Bedroom**: cane-front nightstands and chik blinds. DESIGN.md names cane as the master suite's shared thread. The v8_wallfix headboard insets are *not* kept: the nightstands and chik already carry the cane, so the headboard carries the room's print instead.

Every other item above is replaced or re-faced by `scene/mods/v8_cane.py`. The full per-object list of swaps is in `scene/mods/v8_cane.json`.
