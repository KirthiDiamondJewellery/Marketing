# Integration report: v5 + every v7/v8 package -> v8.blend
Built 2026-12-04 17:14:54 UTC by tools/integrate.py from tools/integration_manifest.json. Module time 484.2 s, total build 522.3 s. Checks: tools/integration_checks.py (raw data: audit/integration_checks.json).
## Build
| i | module | commit | status | s | created | removed | moved |
|---|---|---|---|---|---|---|---|
| 1 | v8_wallfix | c56cdeb2d | ok | 31.7 | 287 | 238 | 38 |
| 2 | v7_kitchen | ca409ee0e | ok | 16.8 | 147 | 7 | 64 |
| 3 | v7_dining_ceiling | 5029b7264 | ok | 10.8 | 82 | 57 | 18 |
| 4 | v7_main_kitchen | 5029b7264 | ok | 27.7 | 55 | 83 | 0 |
| 5 | v7_deck | 5029b7264 | ok | 4.1 | 215 | 39 | 81 |
| 6 | v8_nursery | 7fd75d107 | ok | 67.8 | 722 | 92 | 0 |
| 7 | v8_baths | e7aafa5b0 | ok | 24.0 | 122 | 156 | 107 |
| 8 | v8_family | 64e5ff8de | ok | 34.9 | 112 | 77 | 19 |
| 9 | v8_living | dcae8667b | ok | 38.4 | 32 | 60 | 33 |
| 10 | v8_diningwall | 905df6aed | ok | 1.9 | 39 | 0 | 51 |
| 11 | v8_linen | 5bd8624e2 | ok | 2.5 | 28 | 33 | 2 |
| 12 | v8_rooms | 4a0911835 | ok | 34.6 | 144 | 63 | 197 |
| 13 | v8_fullheight | e6b41a0e8 | ok | 11.7 | 396 | 56 | 0 |
| 14 | v8_master_walkin_a2 | 5029b7264 | ok | 11.3 | 49 | 75 | 66 |
| 15 | v8_walkin_pantry | ca409ee0e | ok | 35.0 | 259 | 72 | 0 |
| 16 | v8_feature_light | 33c64917a | ok | 1.8 | 10 | 0 | 0 |
| 17 | v8_cane | d6ff5f9b2 | ok | 24.2 | 86 | 61 | 13 |
| 18 | v8_decor | abe4c56a7 | ok | 64.9 | 229 | 161 | 7 |
| 19 | v8_settle | 84dc3fb09 | ok | 31.5 | 2 | 0 | 152 |
| 20 | v8_skirting | 8bbbddee2 | ok | 4.4 | 9 | 0 | 41 |
| 21 | v8_lighting | bcdcb07b7 | ok | 4.2 | 21 | 3 | 8 |

### Global steps
```
{
 "door_teak_retune": {
  "users": [
   "Dining",
   "v8_diningwall cabinet carcass",
   "v8_diningwall cabinet crown 1",
   "v8_diningwall cabinet crown 2",
   "v8_diningwall cabinet door frame",
   "v8_diningwall cabinet shelf",
   "v8_diningwall cabinet shelf lip",
   "v8_diningwall cabinet upper door",
   "v8_diningwall cabinet upper door panel",
   "v8_diningwall door architrave head",
   "v8_diningwall door architrave north",
   "v8_diningwall door architrave south",
   "v8_diningwall door plinth block south",
   "v8_diningwall skirting west wall",
   "v8_walkin_a2 Door Master Bath",
   "v8_wallfix Door Bath 1",
   "v8_wallfix Door Bath 2",
   "v8_wallfix Door Bed 1",
   "v8_wallfix Door Bed 3",
   "v8_wallfix Door Family Lounge",
   "v8_wallfix Door Living",
   "v8_wallfix Door Maid's Room",
   "v8_wallfix Door Passage & Linen",
   "v8_wallfix Door Powder Room"
  ],
  "before": "#734a2a",
  "target": "#7a4f2c",
  "range": [
   "#6b4428",
   "#8a5a30"
  ],
  "method": "multiply node in front of Base Color (texture grain kept)",
  "gain_linear": [
   1.13,
   1.137,
   1.082
  ],
  "after": "#7a4f2c",
  "seconds": 17.3
 }
}
```
## (a) Modules that raised / skipped work
- v7_kitchen (2 flags): log: v7: WARNING passage posts not found; log: v7: WARNING utility door missing
- v8_baths (5 flags): skipped: Vent West Balcony – Bath 2; skipped: Vent Bath 3 – Deck & Terrace Garden; log:   -- skip: Vent West Balcony – Bath 2; log:   -- skip: Vent Bath 3 – Deck & Terrace Garden; log: v8_baths: 122 created, 156 removed, 17 moved, 2 skipped
- v8_linen (2 flags): warnings: ladder lean limited by 'Passage & Linen – Rug #88_body'; warnings: ladder lean limited by 'Passage & Linen – Rug #88_fringe'
- v8_fullheight (28 flags): not_extended: {'unit': 'Floor Passage & Linen', 'reason': 'excluded package / room', 'top': 0.0}; not_extended: {'unit': 'Passage & Linen – brass ceiling cylinder', 'reason': 'excluded package / room', 'top': 2.9}; not_extended: {'unit': 'Passage & Linen – Rug #88', 'reason': 'excluded package / room', 'top': 0.018}; not_extended: {'unit': 'v8_diningwall cabinet brass hinge 1', 'reason': 'excluded package / room', 'top': 1.13}; not_extended: {'unit': 'v8_diningwall cabinet brass hinge 2', 'reason': 'excluded package / room', 'top': 1.75}; not_extended: {'unit': 'v8_diningwall cabinet brass hinge 3', 'reason': 'excluded package / room', 'top': 2.107}; not_extended: {'unit': 'v8_diningwall cabinet brass hinge 4', 'reason': 'excluded package / room', 'top': 2.598}; not_extended: {'unit': 'v8_diningwall cabinet brass knob display', 'reason': 'excluded package / room', 'top': 1.412}; not_extended: {'unit': 'v8_diningwall cabinet brass knob upper', 'reason': 'excluded package / room', 'top': 2.089}; not_extended: {'unit': 'v8_diningwall cabinet brass lota', 'reason': 'excluded package / room', 'top': 1.17}; not_extended: {'unit': 'v8_diningwall cabinet brass surahi', 'reason': 'excluded package / room', 'top': 1.711}; not_extended: {'unit': 'v8_diningwall cabinet carcass', 'reason': 'excluded package / room', 'top': 2.658}
- v8_walkin_pantry (5 flags): log: v8wp: (missing) Wet Kitchen – niche herb pot; log: v8wp: (missing) Wet Kitchen – niche herb plant; log: v8wp: (missing) Wet Kitchen – downlight 0; log: v8wp: (missing) Wet Kitchen – downlight 1; log: v8wp: (missing) Utility door – teak casing
- v8_decor (16 flags): skipped: v8_decor Bedroom 3 rubber plant: still touches ['Bedroom 3 – Nightstand #142 mesh']; skipped: Master Balcony – Plant #216 (missing); skipped: Master Walk-in – basket 2 (missing); skipped: Family Lounge – Table lamp #128 (missing); skipped: Bedroom 2 – Nightstand #97 lamp (missing); skipped: Master Bedroom – Bedside lamp E (missing); skipped: Master Bedroom – Bedside lamp W (missing); skipped: Bedroom 3 – Table lamp #146 (missing); skipped: Family Lounge – Plant #137 (missing); skipped: Living – Plant #22 (missing); skipped: Deck & Terrace Garden – Plant #161 (missing); skipped: Deck & Terrace Garden – Pot plant #168 (missing)

**Targets a package expected (from its committed log) that an earlier module had already removed:**

| module | name | removed_earlier_by |
|---|---|---|
| v8_baths | Vent Bath 3 – Deck & Terrace Garden | v8_wallfix |
| v8_baths | Vent West Balcony – Bath 2 | v8_wallfix |
| v8_linen | Door Bed 1 – Passage & Linen lining | v8_wallfix |
| v8_linen | Door Passage & Linen – Bed 2 lining | v8_wallfix |
| v8_linen | Passage & Linen – Light fixture | v7_kitchen |
| v8_cane | Bedroom 1 – Armchair #84 | v8_nursery |
| v8_decor | Bedroom 2 – Nightstand #97 lamp | v8_rooms |
| v8_decor | Bedroom 2 – Nightstand #97 lamp base | v8_rooms |
| v8_decor | Bedroom 2 – Nightstand #97 lamp bulb | v8_rooms |
| v8_decor | Bedroom 2 – Nightstand #97 lamp shade | v8_rooms |
| v8_decor | Bedroom 2 – Nightstand #97 lamp stem | v8_rooms |
| v8_decor | Bedroom 3 – Table lamp #146 | v8_rooms |
| v8_decor | Bedroom 3 – Table lamp #146 base | v8_rooms |
| v8_decor | Bedroom 3 – Table lamp #146 bulb | v8_rooms |
| v8_decor | Bedroom 3 – Table lamp #146 shade | v8_rooms |
| v8_decor | Bedroom 3 – Table lamp #146 stem | v8_rooms |
| v8_decor | Deck & Terrace Garden – Plant #161 | v7_deck |
| v8_decor | Deck & Terrace Garden – Pot plant #168 | v7_deck |
| v8_decor | Deck & Terrace Garden – Pot plant #183 | v7_deck |
| v8_decor | Deck & Terrace Garden – Pot plant #184 | v7_deck |
| v8_decor | Deck & Terrace Garden – Pot plant #185 | v7_deck |
| v8_decor | Deck & Terrace Garden – Shrub #179 | v7_deck |
| v8_decor | Deck & Terrace Garden – Shrub #180 | v7_deck |
| v8_decor | Deck & Terrace Garden – Shrub #181 | v7_deck |
| v8_decor | Deck & Terrace Garden – Shrub #182 | v7_deck |
| v8_decor | Family Lounge – Plant #137 | v8_family |
| v8_decor | Family Lounge – Pouf #134 | v8_family |
| v8_decor | Family Lounge – Pouf #134_body | v8_family |
| v8_decor | Family Lounge – Pouf #134_button | v8_family |
| v8_decor | Family Lounge – Pouf #134_seam0 | v8_family |
| v8_decor | Family Lounge – Pouf #134_seam1 | v8_family |
| v8_decor | Family Lounge – Pouf #134_seam2 | v8_family |
| v8_decor | Family Lounge – Pouf #134_seam3 | v8_family |
| v8_decor | Family Lounge – Pouf #134_seam4 | v8_family |
| v8_decor | Family Lounge – Pouf #134_seam5 | v8_family |
| v8_decor | Family Lounge – Pouf #134_seam6 | v8_family |
| v8_decor | Family Lounge – Pouf #134_seam7 | v8_family |
| v8_decor | Family Lounge – Table lamp #128 | v8_family |
| v8_decor | Family Lounge – Table lamp #128 base | v8_family |
| v8_decor | Family Lounge – Table lamp #128 bulb | v8_family |
| v8_decor | Family Lounge – Table lamp #128 shade | v8_family |
| v8_decor | Family Lounge – Table lamp #128 stem | v8_family |
| v8_decor | Living – Plant #22 | v8_living |
| v8_decor | Master Balcony – Plant #216 | v8_rooms |
| v8_decor | Master Bedroom – Bedside lamp E | v8_wallfix |
| v8_decor | Master Bedroom – Bedside lamp E base | v8_wallfix |
| v8_decor | Master Bedroom – Bedside lamp E bulb | v8_wallfix |
| v8_decor | Master Bedroom – Bedside lamp E shade | v8_wallfix |
| v8_decor | Master Bedroom – Bedside lamp E stem | v8_wallfix |
| v8_decor | Master Bedroom – Bedside lamp W | v8_wallfix |
| v8_decor | Master Bedroom – Bedside lamp W base | v8_wallfix |
| v8_decor | Master Bedroom – Bedside lamp W bulb | v8_wallfix |
| v8_decor | Master Bedroom – Bedside lamp W shade | v8_wallfix |
| v8_decor | Master Bedroom – Bedside lamp W stem | v8_wallfix |
| v8_decor | Master Walk-in – basket 2 | v8_wallfix |
| v8_decor | fern_02_b.008 | v7_deck |
| v8_decor | fern_02_b.009 | v7_deck |
| v8_decor | fern_02_b.010 | v7_deck |
| v8_decor | fern_02_b.011 | v7_deck |
| v8_decor | potted_plant_01_leaves.002 | v8_living |

... 97 more in audit/integration_checks.json

## (b) Objects created by one package and removed / moved / re-materialled by a later one

| kind | name | created_by | by | d |
|---|---|---|---|---|
| moved | Wet Kitchen – copper bell pendant | v7_kitchen | v7_dining_ceiling | 0.1367 |
| removed | Kitchen – beam spot 0 | v7_dining_ceiling | v7_main_kitchen |  |
| removed | Kitchen – beam spot 0 lamp | v7_dining_ceiling | v7_main_kitchen |  |
| removed | Kitchen – beam spot 1 | v7_dining_ceiling | v7_main_kitchen |  |
| removed | Kitchen – beam spot 1 lamp | v7_dining_ceiling | v7_main_kitchen |  |
| removed | Kitchen – beam spot 2 | v7_dining_ceiling | v7_main_kitchen |  |
| removed | Kitchen – beam spot 2 lamp | v7_dining_ceiling | v7_main_kitchen |  |
| removed | Kitchen – beam spot 3 | v7_dining_ceiling | v7_main_kitchen |  |
| removed | Kitchen – beam spot 3 lamp | v7_dining_ceiling | v7_main_kitchen |  |
| moved | v8_wallfix Door Powder Room – Dining handle | v8_wallfix | v8_diningwall | 0.5929 |
| moved | v8_wallfix Door Powder Room – Dining leaf | v8_wallfix | v8_diningwall | 0.0252 |
| re-materialled | Passage arch wall | v7_kitchen | v8_diningwall |  |
| removed | Passage & Linen – Wardrobe #87 crown | v7_kitchen | v8_linen |  |
| removed | Passage & Linen – Wardrobe #87 frieze | v7_kitchen | v8_linen |  |
| removed | Passage & Linen – Wardrobe #87 scribe | v7_kitchen | v8_linen |  |
| removed | Passage & Linen – Wardrobe #87 shaker 0b | v7_kitchen | v8_linen |  |
| removed | Passage & Linen – Wardrobe #87 shaker 0l | v7_kitchen | v8_linen |  |
| removed | Passage & Linen – Wardrobe #87 shaker 0m | v7_kitchen | v8_linen |  |
| removed | Passage & Linen – Wardrobe #87 shaker 0r | v7_kitchen | v8_linen |  |
| removed | Passage & Linen – Wardrobe #87 shaker 0t | v7_kitchen | v8_linen |  |
| removed | Passage & Linen – Wardrobe #87 shaker 1b | v7_kitchen | v8_linen |  |
| removed | Passage & Linen – Wardrobe #87 shaker 1l | v7_kitchen | v8_linen |  |
| removed | Passage & Linen – Wardrobe #87 shaker 1m | v7_kitchen | v8_linen |  |
| removed | Passage & Linen – Wardrobe #87 shaker 1r | v7_kitchen | v8_linen |  |
| removed | Passage & Linen – Wardrobe #87 shaker 1t | v7_kitchen | v8_linen |  |
| removed | Passage & Linen – Wardrobe #87 shaker 2b | v7_kitchen | v8_linen |  |
| removed | Passage & Linen – Wardrobe #87 shaker 2l | v7_kitchen | v8_linen |  |
| removed | Passage & Linen – Wardrobe #87 shaker 2m | v7_kitchen | v8_linen |  |
| removed | Passage & Linen – Wardrobe #87 shaker 2r | v7_kitchen | v8_linen |  |
| removed | Passage & Linen – Wardrobe #87 shaker 2t | v7_kitchen | v8_linen |  |
| removed | v8_wallfix Door Master Bath – Master Bed | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Door Master Bath – Master Bed handle | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Door Master Bath – Master Bed hinge 1 | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Door Master Bath – Master Bed hinge 2 | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Door Master Bath – Master Bed hinge 3 | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Door Master Bath – Master Bed leaf | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Door Master Bath – Master Bed lining | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Door Master Bath – Master Bed threshold | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Bedroom – teak skirting | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – aisle runner | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – aisle runner_body | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – aisle runner_fringe | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – arch architrave bedroom face | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – arch architrave walk-in face | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – arch lining | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – arch spandrel | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – brass globe pendant | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – brass globe pendant bulb | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – brass globe pendant canopy | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – brass globe pendant gallery | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – brass globe pendant globe | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – brass globe pendant rod | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – brass lota | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – brass lota vase | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – drawers and shelves run | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – dressing mirror frame | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – dressing mirror glass | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – dressing mirror rail | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – fill | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – flush light | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – hanging run | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – landing light | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – LED channel hanging | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – LED channel shelf 1.62 | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – LED channel shelf 1.98 | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – LED strip hanging | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – LED strip shelf 1.62 | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – LED strip shelf 1.98 | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – mirror sconce 1 | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – mirror sconce 1 arm | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – mirror sconce 1 bulb | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – mirror sconce 1 cup | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – mirror sconce 1 light | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – mirror sconce 1 plate | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – mirror sconce 1 shade | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – mirror sconce 2 | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – mirror sconce 2 arm | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – mirror sconce 2 bulb | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – mirror sconce 2 cup | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – mirror sconce 2 light | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – mirror sconce 2 plate | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – mirror sconce 2 shade | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – partition north nib | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – partition south | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – pendant light | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – shoes | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – teak skirting | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – W2 sheer | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – W2 sheer_bracket0_arm | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – W2 sheer_bracket0_cup | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – W2 sheer_bracket0_plate | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – W2 sheer_bracket1_arm | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – W2 sheer_bracket1_cup | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – W2 sheer_bracket1_plate | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – W2 sheer_cloth0 | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – W2 sheer_cloth1 | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – W2 sheer_finial-1 | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – W2 sheer_finial1 | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – W2 sheer_rings | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – W2 sheer_rod | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – window bench | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – window bench_brass | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – window bench_buttons | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – window bench_pad | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Master Walk-in – window bench_wood | v8_wallfix | v8_master_walkin_a2 |  |
| moved | v8_wallfix Master Bedroom – bedside sconce E | v8_wallfix | v8_master_walkin_a2 | 0.06 |
| moved | v8_wallfix Master Bedroom – bedside sconce E light | v8_wallfix | v8_master_walkin_a2 | 0.06 |
| moved | v8_wallfix Master Bedroom – bedside sconce W | v8_wallfix | v8_master_walkin_a2 | 0.06 |
| moved | v8_wallfix Master Bedroom – bedside sconce W light | v8_wallfix | v8_master_walkin_a2 | 0.06 |
| moved | v8_wallfix Master Bedroom – brass ceiling spot | v8_wallfix | v8_master_walkin_a2 | 0.06 |
| moved | v8_wallfix Master Bedroom – carving spot | v8_wallfix | v8_master_walkin_a2 | 0.06 |
| moved | v8_wallfix Master Bedroom – end-of-bed bench | v8_wallfix | v8_master_walkin_a2 | 0.06 |
| moved | v8_wallfix Master Bedroom – teak and cane headboard panel | v8_wallfix | v8_master_walkin_a2 | 0.06 |
| moved | v8_wallfix Master Bedroom – terracotta arch panel (south wall) | v8_wallfix | v8_master_walkin_a2 | 0.06 |
| re-materialled | v8_wallfix Master Bedroom – teak and cane headboard panel | v8_wallfix | v8_master_walkin_a2 |  |
| removed | v8_wallfix Door Utility / Drying – Wet Kitchen | v8_wallfix | v8_walkin_pantry |  |
| removed | v8_wallfix Door Utility / Drying – Wet Kitchen handle | v8_wallfix | v8_walkin_pantry |  |
| removed | v8_wallfix Door Utility / Drying – Wet Kitchen hinge 1 | v8_wallfix | v8_walkin_pantry |  |
| removed | v8_wallfix Door Utility / Drying – Wet Kitchen hinge 2 | v8_wallfix | v8_walkin_pantry |  |
| removed | v8_wallfix Door Utility / Drying – Wet Kitchen hinge 3 | v8_wallfix | v8_walkin_pantry |  |

... 124 more in audit/integration_checks.json

**Base objects moved by more than one package** (125):

| name | modules |
|---|---|
| Bedroom 3 – Curtains #148_bracket0_arm | v8_rooms, v8_skirting |
| Bedroom 3 – Curtains #148_bracket0_cup | v8_rooms, v8_skirting |
| Bedroom 3 – Curtains #148_bracket0_plate | v8_rooms, v8_skirting |
| Bedroom 3 – Curtains #148_finial-1 | v8_rooms, v8_skirting |
| Deck & Terrace Garden – Armchair #155 | v7_deck, v8_settle |
| Deck & Terrace Garden – Armchair #155_cushion | v7_deck, v8_settle |
| Deck & Terrace Garden – Armchair #155_wood | v7_deck, v8_settle |
| Deck & Terrace Garden – Armchair #156 | v7_deck, v8_settle |
| Deck & Terrace Garden – Armchair #156_cushion | v7_deck, v8_settle |
| Deck & Terrace Garden – Armchair #156_wood | v7_deck, v8_settle |
| Deck & Terrace Garden – Lantern #162 | v7_deck, v8_settle |
| Deck & Terrace Garden – Lantern #162 frame | v7_deck, v8_settle |
| Deck & Terrace Garden – Lantern #162 glass | v7_deck, v8_settle |
| Deck & Terrace Garden – Lantern #165 | v7_deck, v8_settle |
| Deck & Terrace Garden – Lantern #165 frame | v7_deck, v8_settle |
| Deck & Terrace Garden – Lantern #165 glass | v7_deck, v8_settle |
| Deck & Terrace Garden – Urli #158 | v7_deck, v8_decor |
| Deck & Terrace Garden – Urli #158 bowl | v7_deck, v8_decor |
| Deck & Terrace Garden – Urli #158 floats | v7_deck, v8_decor |
| Dining – Rug #27 | v8_diningwall, v8_cane |
| Dining – Rug #27_body | v8_diningwall, v8_cane |
| Dining – Rug #27_fringe | v8_diningwall, v8_cane |
| Family Lounge – Light | v7_dining_ceiling, v8_lighting |
| Family Lounge – Plant #136 | v7_kitchen, v8_family |
| Lamp 17 | v7_kitchen, v8_linen |
| Lamp 2 | v8_living, v8_decor |
| Living – Ceiling pendant canopy | v7_dining_ceiling, v8_living |
| Living – Round table #19 | v8_living, v8_cane |
| Living – Round table #19 mesh | v8_living, v8_cane |
| Living – Rug #11 | v8_living, v8_settle |
| Living – Rug #11_body | v8_living, v8_settle |
| Living – Rug #11_fringe | v8_living, v8_settle |
| Living – Table lamp #20 | v8_living, v8_cane |
| Living – Table lamp #20 base | v8_living, v8_cane |
| Living – Table lamp #20 bulb | v8_living, v8_cane |
| Living – Table lamp #20 shade | v8_living, v8_cane |
| Living – Table lamp #20 stem | v8_living, v8_cane |
| Maid's Bathroom – brass towel shelf | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf bar | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf bracket | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf bracket.001 | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf bracket.002 | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf bracket.003 | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf frame | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf frame.001 | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf glass shelf | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf glass shelf.001 | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf jar | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf jar collar | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf lattice box | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf lattice box bottom | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf lattice box knob | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf lattice box lid | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf lattice box rim | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf lattice box side | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf lattice box side.001 | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf lattice box side.002 | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf lattice box side.003 | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf pothos | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf pump | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf pump collar | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf rose | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf rose.001 | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf soap | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf towel | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf tray | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf tray.001 | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf tray.002 | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf tray.003 | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf tray.004 | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf tray.005 | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf tray.006 | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf tray.007 | v8_rooms, v8_settle |
| Maid's Bathroom – brass towel shelf water | v8_rooms, v8_settle |
| Maid's Room – Bed #61 | v8_rooms, v8_settle, v8_skirting |
| Maid's Room – Bed #61 duvet | v8_rooms, v8_settle, v8_skirting |
| Maid's Room – Bed #61 mattress | v8_rooms, v8_settle, v8_skirting |
| Maid's Room – Bed #61 pillow 1 | v8_rooms, v8_settle, v8_skirting |
| Maid's Room – Bed #61 sheet | v8_rooms, v8_settle, v8_skirting |
| Maid's Room – Bed #61 wood X | v8_rooms, v8_settle, v8_skirting |

... 45 more in audit/integration_checks.json

## (c) Intersections

### Between packages (77; depth = deepest vertex of one inside the other)

| a | a_pkg | b | b_pkg | depth_mm | tri_pairs | at |
|---|---|---|---|---|---|---|
| Deck & Terrace Garden – Planter bed grasses | v7_deck | v8_wallfix M6d structural column 74 x 74 in the terrace 1 | v8_wallfix | 253.1 | 22 | [5.95, -5.71, 0.56] |
| v8_decor Deck drift anthurium 3 c | v8_decor | v8_wallfix M6d structural column 74 x 74 in the terrace 1 | v8_wallfix | 215.9 | 20 | [6.18, -5.71, 0.28] |
| Deck & Terrace Garden – Planter bed | v7_deck | v8_decor Deck drift anthurium 1 f | v8_decor | 194.0 | 40 | [5.95, -5.46, 0.11] |
| Deck & Terrace Garden – Planter bed | v7_deck | v8_decor Deck drift anthurium 5 a | v8_decor | 192.6 | 155 | [7.39, -5.41, 0.2] |
| Deck & Terrace Garden – Planter bed | v7_deck | v8_decor Deck drift anthurium 3 c | v8_decor | 191.3 | 60 | [6.55, -5.5, 0.2] |
| v8_decor Deck drift anthurium 1 f | v8_decor | v8_wallfix M6d structural column 74 x 74 in the terrace 1 | v8_wallfix | 185.0 | 44 | [5.95, -5.57, 0.11] |
| Deck & Terrace Garden – Planter bed | v7_deck | v8_decor Deck drift anthurium 2 d | v8_decor | 121.4 | 24 | [6.27, -5.31, 0.2] |
| Deck & Terrace Garden – Planter bed | v7_deck | v8_decor Deck drift anthurium 4 e | v8_decor | 103.9 | 10 | [7.0, -5.29, 0.12] |
| v8_nursery Crown moulding | v8_nursery | v8_wallfix NW-1 RCC section of the dining/bed1 wall, 250 1 | v8_wallfix | 71.9 | 136 | [-3.64, 0.54, 2.82] |
| v8_nursery side frame b | v8_nursery | v8_wallfix NW-1 RCC section of the dining/bed1 wall, 250 1 | v8_wallfix | 70.0 | 24 | [-3.68, 0.56, 0.31] |
| v8_nursery side frame t | v8_nursery | v8_wallfix NW-1 RCC section of the dining/bed1 wall, 250 1 | v8_wallfix | 70.0 | 24 | [-3.68, 0.56, 2.46] |
| v8_decor Deck drift anthurium 2 d | v8_decor | v8_wallfix M6d structural column 74 x 74 in the terrace 3 | v8_wallfix | 65.5 | 57 | [6.17, -5.3, 0.22] |
| v8_decor Deck drift anthurium 1 f | v8_decor | v8_wallfix M6d structural column 74 x 74 in the terrace 3 | v8_wallfix | 65.0 | 18 | [5.95, -5.3, 0.11] |
| Kitchen arch wall | v7_kitchen | v8_skirting Kitchen – teak skirting | v8_skirting | 62.3 | 38 | [-1.34, 4.07, 0.06] |
| Deck & Terrace Garden – Planter bed | v7_deck | v8_decor Deck drift sorrel 1 f | v8_decor | 61.8 | 26 | [3.12, -5.42, 0.02] |
| v8_decor W. Balcony drift lantana pink 5 | v8_decor | v8_rooms West Balcony frangipani pot pot | v8_rooms | 51.2 | 16 | [-9.04, 6.77, 0.15] |
| v8_decor Deck drift anthurium 1 f | v8_decor | v8_wallfix M6d structural column 74 x 74 in the terrace 2 | v8_wallfix | 49.4 | 62 | [5.95, -5.41, 0.11] |
| v8_decor Deck drift anthurium 2 d | v8_decor | v8_wallfix M6d structural column 74 x 74 in the terrace 2 | v8_wallfix | 49.2 | 32 | [6.17, -5.41, 0.22] |
| v8_decor Deck drift anthurium 2 d | v8_decor | v8_wallfix M6d structural column 74 x 74 in the terrace 1 | v8_wallfix | 48.2 | 22 | [6.17, -5.56, 0.22] |
| v8_walkin_a2 Door Master Bath – Master Bed handle | v8_master_walkin_a2 | v8_wallfix MZ-09 RCC block 240 deep at the bedroom NW (15 1 | v8_wallfix | 46.7 | 72 | [-4.14, -5.59, 0.98] |
| v8_decor Deck drift anthurium 3 c | v8_decor | v8_wallfix M6d structural column 74 x 74 in the terrace 2 | v8_wallfix | 40.9 | 27 | [6.18, -5.41, 0.28] |
| v8_nursery Wainscot ogee cap E0 | v8_nursery | v8_wallfix NW-1 RCC section of the dining/bed1 wall, 250 1 | v8_wallfix | 40.0 | 22 | [-3.59, 0.15, 0.93] |
| v8_nursery Wainscot ogee cap S1 | v8_nursery | v8_wallfix NW-1 RCC section of the dining/bed1 wall, 250 1 | v8_wallfix | 39.5 | 22 | [-3.63, -0.26, 0.93] |
| Deck & Terrace Garden – Planter bed | v7_deck | v8_decor Deck drift sorrel 6 h | v8_decor | 36.2 | 4 | [4.24, -5.41, 0.02] |
| Deck & Terrace Garden – Planter bed | v7_deck | v8_decor Deck drift sorrel 1 e | v8_decor | 34.8 | 25 | [3.39, -5.34, 0.05] |
| Deck & Terrace Garden – Planter bed | v7_deck | v8_decor Deck drift stones 1 | v8_decor | 31.3 | 304 | [2.64, -5.29, 0.0] |
| Deck & Terrace Garden – Planter bed | v7_deck | v8_decor Deck mulch anthurium | v8_decor | 28.0 | 20 | [6.63, -5.37, 0.0] |
| Deck & Terrace Garden – Planter bed | v7_deck | v8_wallfix M6d structural column 74 x 74 in the terrace 1 | v8_wallfix | 24.0 | 52 | [5.95, -5.71, 0.2] |
| Deck & Terrace Garden – Planter bed | v7_deck | v8_wallfix M6d structural column 74 x 74 in the terrace 2 | v8_wallfix | 24.0 | 48 | [5.95, -5.41, 0.2] |
| v8_nursery Wainscot base rail E0 | v8_nursery | v8_wallfix NW-1 RCC section of the dining/bed1 wall, 250 1 | v8_wallfix | 24.0 | 30 | [-3.58, 0.15, 0.05] |
| v8_nursery Wainscot base rail S1 | v8_nursery | v8_wallfix NW-1 RCC section of the dining/bed1 wall, 250 1 | v8_wallfix | 23.5 | 21 | [-3.63, -0.27, 0.05] |
| Deck & Terrace Garden – Planter bed grasses | v7_deck | v8_decor Deck drift anthurium 3 c | v8_decor | 23.2 | 158 | [6.55, -5.59, 0.46] |
| v8_decor Deck drift anthurium 3 c | v8_decor | v8_wallfix M6d structural column 74 x 74 in the terrace 3 | v8_wallfix | 23.0 | 17 | [6.18, -5.3, 0.28] |
| v8_nursery Passage architrave R | v8_nursery | v8_wallfix NW-1 RCC section of the dining/bed1 wall, 250 1 | v8_wallfix | 18.6 | 49 | [-3.71, -0.27, 1.09] |
| v8_rooms Master balcony shoe channel 0 | v8_rooms | v8_wallfix MZ-03 SE RCC block; 100 mm nib into the bedroo 1 | v8_wallfix | 18.5 | 40 | [1.54, -9.24, 0.05] |
| v8_diningwall pilaster south plinth | v8_diningwall | v8_family Skirting teak | v8_family | 17.0 | 86 | [-3.42, -2.0, 0.05] |
| Kitchen arch wall | v7_kitchen | v8_wallfix Z4-2 kitchen/dining stub E 60 1 | v8_wallfix | 14.0 | 94 | [0.47, 4.07, 1.45] |
| Kitchen arch wall | v7_kitchen | v8_wallfix Z4-2 kitchen/dining stub W 70 1 | v8_wallfix | 14.0 | 60 | [-3.1, 4.07, 1.45] |
| v8_nursery Wainscot panel E0 | v8_nursery | v8_wallfix NW-1 RCC section of the dining/bed1 wall, 250 1 | v8_wallfix | 14.0 | 20 | [-3.58, 0.15, 0.51] |
| v8_nursery Wainscot panel S1 | v8_nursery | v8_wallfix NW-1 RCC section of the dining/bed1 wall, 250 1 | v8_wallfix | 13.5 | 21 | [-3.63, -0.28, 0.51] |
| Dining – ceiling plate west | v7_dining_ceiling | Passage arch wall | v7_kitchen | 13.0 | 78 | [-3.46, -1.15, 2.82] |
| Passage arch wall | v7_kitchen | v8_family Skirting teak | v8_family | 12.3 | 56 | [-3.46, -1.96, 0.05] |
| v8_baths Powder Room – skirting E | v8_baths | v8_wallfix Z4-4 290 hatched block above D2 3 | v8_wallfix | 12.0 | 61 | [-3.58, 4.45, 0.05] |
| v8_nursery Passage architrave R | v8_nursery | v8_wallfix Door Bed 1 – Passage & Linen hinge 3 | v8_wallfix | 9.9 | 60 | [-3.74, -0.27, 2.13] |
| Deck & Terrace Garden – Planter bed | v7_deck | v8_decor Deck drift sorrel 5 b | v8_decor | 8.8 | 4 | [4.26, -5.34, 0.04] |
| Deck & Terrace Garden – Planter bed | v7_deck | v8_decor Deck drift sorrel 2 c | v8_decor | 8.1 | 12 | [3.33, -5.37, 0.09] |
| Deck & Terrace Garden – Planter bed | v7_deck | v8_decor Deck mulch sorrel | v8_decor | 8.0 | 36 | [3.92, -5.42, -0.02] |
| v8_decor Deck mulch anthurium | v8_decor | v8_wallfix M6d structural column 74 x 74 in the terrace 1 | v8_wallfix | 8.0 | 35 | [6.03, -5.52, 0.0] |
| v8_walkin_pantry tall unit.sage | v8_walkin_pantry | Wet Kitchen – ceiling plate east | v7_dining_ceiling | 8.0 | 94 | [-3.84, 6.78, 2.82] |
| v8_nursery niche back | v8_nursery | v8_wallfix NW-1 RCC section of the dining/bed1 wall, 250 1 | v8_wallfix | 7.5 | 20 | [-3.59, 1.36, 1.74] |
| v8_nursery niche ceiling | v8_nursery | v8_wallfix NW-1 RCC section of the dining/bed1 wall, 250 1 | v8_wallfix | 7.5 | 17 | [-3.67, 1.36, 2.61] |
| v8_nursery niche side L | v8_nursery | v8_wallfix NW-1 RCC section of the dining/bed1 wall, 250 1 | v8_wallfix | 7.5 | 19 | [-3.67, 1.36, 1.74] |
| Kitchen arch – teak skirting W | v7_kitchen | v8_wallfix Door Powder Room – Dining lining | v8_wallfix | 7.1 | 46 | [-3.49, 3.94, 0.05] |
| v8_skirting Foyer – entrance architrave | v8_skirting | v8_wallfix Door Foyer – outside hinge 1 | v8_wallfix | 6.7 | 70 | [3.37, 5.4, 0.24] |
| v8_skirting Foyer – entrance architrave | v8_skirting | v8_wallfix Door Foyer – outside hinge 2 | v8_wallfix | 6.7 | 72 | [3.37, 5.4, 1.19] |
| v8_skirting Foyer – entrance architrave | v8_skirting | v8_wallfix Door Foyer – outside hinge 3 | v8_wallfix | 6.7 | 74 | [3.37, 5.4, 2.14] |
| v8_walkin_a2 Master Bedroom – teak skirting | v8_master_walkin_a2 | v8_wallfix Door Family Lounge – Master Bed lining | v8_wallfix | 6.0 | 28 | [0.54, -5.47, 0.05] |
| v8_walkin_pantry wet uppers.terrazzo | v8_walkin_pantry | Wet Kitchen – v7.bronze | v7_kitchen | 6.0 | 29 | [-4.92, 4.81, 1.15] |
| v8_decor Deck mulch anthurium | v8_decor | v8_wallfix M6d structural column 74 x 74 in the terrace 2 | v8_wallfix | 5.7 | 40 | [6.03, -5.41, 0.0] |
| v8_decor Deck mulch anthurium | v8_decor | v8_wallfix M6d structural column 74 x 74 in the terrace 3 | v8_wallfix | 5.7 | 36 | [6.03, -5.3, 0.0] |
| v8_nursery North backing over door | v8_nursery | v8_wallfix Door Bath 1 – Bed 1 lining | v8_wallfix | 5.5 | 41 | [-7.46, 3.06, 2.25] |
| v8_walkin_a2 Door Master Bath – Master Bed hinge 1 | v8_master_walkin_a2 | v8_wallfix MZ-09 RCC block 240 deep at the bedroom NW (15 1 | v8_wallfix | 5.5 | 64 | [-4.81, -5.61, 0.24] |
| v8_walkin_a2 Door Master Bath – Master Bed hinge 2 | v8_master_walkin_a2 | v8_wallfix MZ-09 RCC block 240 deep at the bedroom NW (15 1 | v8_wallfix | 5.5 | 64 | [-4.81, -5.61, 1.19] |
| v8_walkin_a2 Door Master Bath – Master Bed hinge 3 | v8_master_walkin_a2 | v8_wallfix MZ-09 RCC block 240 deep at the bedroom NW (15 1 | v8_wallfix | 5.5 | 64 | [-4.81, -5.61, 2.14] |
| v8_nursery Passage architrave R | v8_nursery | v8_wallfix Door Bed 1 – Passage & Linen leaf | v8_wallfix | 5.0 | 58 | [-3.75, -0.27, 1.09] |
| v8_baths Powder Room – skirting E | v8_baths | v8_wallfix Z4-4 290 hatched block above D2 1 | v8_wallfix | 4.0 | 79 | [-3.58, 3.98, 0.05] |
| v8_baths Powder Room – skirting E | v8_baths | v8_wallfix Z4-4 290 hatched block above D2 2 | v8_wallfix | 4.0 | 75 | [-3.58, 4.12, 0.05] |
| v8_nursery carcass B top | v8_nursery | v8_wallfix NW-1 RCC section of the dining/bed1 wall, 250 1 | v8_wallfix | 4.0 | 59 | [-3.64, 1.36, 2.76] |
| v8_rooms Bedroom 3 paisley build-out | v8_rooms | v8_wallfix M11 RCC pier 300, projects 190 into bed3 1 | v8_wallfix | 3.5 | 54 | [6.34, -0.31, 2.01] |
| v8_rooms Bedroom 3 paisley build-out | v8_rooms | v8_wallfix M11 RCC pier 300, projects 190 into bed3 2 | v8_wallfix | 3.5 | 55 | [6.34, 0.33, 2.01] |
| v8_walkin_a2 Master Bedroom – teak skirting | v8_master_walkin_a2 | v8_wallfix Master Bedroom – terracotta arch panel (south wall) | v8_wallfix | 3.0 | 81 | [-0.96, -9.11, 0.05] |
| v8_nursery carcass A | v8_nursery | v8_wallfix NW-1 RCC section of the dining/bed1 wall, 250 1 | v8_wallfix | 2.5 | 61 | [-3.64, 0.97, 1.5] |
| v8_nursery side panel | v8_nursery | v8_wallfix NW-1 RCC section of the dining/bed1 wall, 250 1 | v8_wallfix | 2.5 | 59 | [-3.64, 0.57, 1.5] |
| v8_nursery carcass A | v8_nursery | v8_wallfix Door Bed 1 – Passage & Linen leaf | v8_wallfix | 2.0 | 54 | [-3.75, 0.58, 1.23] |
| v8_nursery side panel | v8_nursery | v8_wallfix Door Bed 1 – Passage & Linen leaf | v8_wallfix | 0.5 | 91 | [-3.75, 0.57, 1.23] |
| v8_linen passage skirting | v8_linen | v8_wallfix Door Passage & Linen – Bed 2 lining | v8_wallfix | 0.0 | 72 | [-4.17, -1.91, 0.05] |
| v8_nursery Herringbone planks | v8_nursery | v8_wallfix NW-1 RCC section of the dining/bed1 wall, 250 1 | v8_wallfix | 0.0 | 83 | [-3.64, 0.54, 0.0] |

### Package meshes into Walls (31, depth >= 4 mm)

| obj | pkg | depth_mm | tri_pairs | at |
|---|---|---|---|---|
| v8_nursery Herringbone planks | v8_nursery | 187.7 | 222 | [-5.72, 1.39, 0.0] |
| v8_nursery Crown moulding | v8_nursery | 124.2 | 283 | [-5.72, 1.38, 2.82] |
| Kitchen v7 – window sill | v7_main_kitchen | 60.0 | 84 | [-2.22, 7.64, 1.09] |
| v8_decor Deck drift anthurium 5 a | v8_decor | 53.1 | 9 | [7.39, -5.31, 0.45] |
| v8_wallfix Vent West Balcony – Bath 2 louvres | v8_wallfix | 48.7 | 308 | [-7.97, -1.61, 1.7] |
| v8_wallfix Door Bed 1 – Passage & Linen lining | v8_wallfix | 40.0 | 59 | [-4.17, -0.36, 1.2] |
| v8_wallfix Door Passage & Linen – Bed 2 lining | v8_wallfix | 40.0 | 58 | [-4.17, -1.96, 1.2] |
| v8_wallfix Sliding door West Balcony – Bed 2 sill | v8_wallfix | 26.1 | 11 | [-7.98, -4.0, -0.01] |
| Deck & Terrace Garden – Balustrade teak handrail 0 | v7_deck | 25.0 | 32 | [4.88, -6.02, 1.08] |
| Deck & Terrace Garden – Balustrade post 0.0 | v7_deck | 20.0 | 43 | [1.23, -6.02, 0.68] |
| v8_decor W. Balcony drift stones 1 | v8_decor | 16.6 | 130 | [-9.37, -6.55, -0.02] |
| v8_wallfix Door Bath 1 – Bed 1 handle | v8_wallfix | 16.2 | 44 | [-7.81, 3.81, 0.98] |
| v8_wallfix Door Bath 2 – Bed 2 handle | v8_wallfix | 15.8 | 78 | [-7.81, -1.27, 0.98] |
| v8_wallfix Door Maid's Room – Maid's Bath handle | v8_wallfix | 14.2 | 44 | [-5.62, 7.56, 0.98] |
| Deck & Terrace Garden – Balustrade rail channel 0 | v7_deck | 10.0 | 32 | [4.88, -6.02, 1.05] |
| Deck & Terrace Garden – Balustrade shoe 0 | v7_deck | 10.0 | 58 | [4.88, -6.02, 0.32] |
| v8_baths Master Bathroom – smalti panel 0 | v8_baths | 10.0 | 84 | [-6.44, -5.47, 2.08] |
| v8_baths Master Bathroom – smalti trim W 0 | v8_baths | 10.0 | 42 | [-7.86, -5.47, 2.08] |
| Deck & Terrace Garden – Bar counter recess filler | v7_deck | 9.6 | 44 | [6.28, -0.61, 0.52] |
| v8_baths Master Bathroom – smalti trim E 0 | v8_baths | 9.5 | 18 | [-5.02, -5.47, 2.08] |
| v8_wallfix M6d structural column 74 x 74 in the terrace 1 | v8_wallfix | 7.5 | 26 | [5.95, -5.72, 1.45] |
| v8_decor W. Balcony drift lantana orange 2 | v8_decor | 7.1 | 29 | [-9.35, 1.66, 0.19] |
| v8_decor W. Balcony drift lantana orange 1 | v8_decor | 6.7 | 17 | [-9.2, 1.13, 0.23] |
| v8_decor W. Balcony drift lantana orange 4 | v8_decor | 6.6 | 34 | [-9.31, 2.52, 0.17] |
| v8_wallfix Door Passage & Linen – Bed 2 threshold | v8_wallfix | 5.4 | 22 | [-4.17, -1.96, -0.01] |
| v8_wallfix Door Bed 3 – Bath 3 handle | v8_wallfix | 5.0 | 60 | [6.09, 1.98, 0.98] |
| v8_decor W. Balcony drift lantana orange 3 | v8_decor | 4.6 | 7 | [-9.25, 2.04, 0.17] |
| v8_wallfix Door Bath 1 – Bed 1 lining | v8_wallfix | 4.5 | 59 | [-7.46, 3.12, 1.2] |
| v8_wallfix Door Powder Room – Dining lining | v8_wallfix | 4.5 | 63 | [-3.52, 3.57, 1.2] |
| v8_wallfix Door Living – Bed 3 handle | v8_wallfix | 4.3 | 34 | [5.41, 3.95, 0.98] |
| v8_wallfix M6/M3z 250 RCC column beside the bed2 door, fam 1 | v8_wallfix | 4.0 | 26 | [-3.64, -2.57, 1.45] |

## (d) Floating objects (16: no other geometry within 10 mm)

| root | pkg | nearest_mm | z_min | at |
|---|---|---|---|---|
| Deck & Terrace Garden – Bar stool 1 | v7_deck | 16 | -0.004 | [5.47, -2.2, 0.38] |
| Deck & Terrace Garden – Bar stool 2 | v7_deck | 16 | -0.004 | [5.47, -2.78, 0.38] |
| Deck & Terrace Garden – Bar stool 3 | v7_deck | 16 | -0.004 | [5.47, -3.36, 0.38] |
| Deck & Terrace Garden – Glazed planter | v7_deck | 20 | 0.0 | [6.86, -1.78, 0.21] |
| v8_decor Dining pomegranate 2 crown | v8_decor | 11 | 0.887 | [-1.16, 0.96, 0.9] |
| v8_decor W. Balcony drift periwinkle 1 | v8_decor | 36 | 0.002 | [-9.23, -0.3, 0.19] |
| v8_decor W. Balcony drift periwinkle 2 | v8_decor | 68 | 0.003 | [-9.3, 0.04, 0.19] |
| v8_lighting Foyer – lantern globe bulb | v8_lighting | 88 | 2.191 | [2.22, 4.78, 2.2] |
| v8_nursery Daybed | v8_nursery | 46 | 0.234 | [-5.92, 2.59, 0.54] |
| v8_rooms Maid's Room lamp | v8_rooms | 107 | 0.72 | [-7.66, 7.72, 0.93] |
| Deck & Terrace Garden – Shrub #176 | v5 | 19 | 0.387 | [7.74, -5.7, 0.5] |
| Deck & Terrace Garden – Tree #169 planter | v5 | 25 | 0.009 | [8.86, -4.42, 1.25] |
| Deck & Terrace Garden – Tulsi planter #171 | v5 | 354 | 0.226 | [7.47, -3.83, 0.83] |
| Master Bedroom – King bed (antique teak) | v5 | 35 | 0.085 | [-0.96, -7.94, 0.76] |
| West Balcony – Decor | v5 | 20 | 0.0 | [-8.48, -1.27, 0.22] |
| West Balcony – Shrub #204 | v5 | 17 | -0.014 | [-9.3, -3.44, 0.06] |

## (e) Duplicates in the same spot (2)

| a | a_pkg | b | b_pkg | centre_dist_mm | size_a | size_b | at |
|---|---|---|---|---|---|---|---|
| v8_baths Bathroom 2 – wall washer lip | v8_baths | v8_lighting Bathroom 2 – cove lip | v8_lighting | 36 | [0.01, 1.53, 0.08] | [0.01, 1.49, 0.08] | [-5.51, -1.15, 2.86] |
| v8_baths Bathroom 3 – wall washer lip | v8_baths | v8_lighting Bathroom 3 – cove lip | v8_lighting | 36 | [1.53, 0.01, 0.08] | [1.49, 0.01, 0.08] | [5.36, -0.43, 2.86] |

## (f) Walls horizontal faces z 1.90-2.39 inside a door-lining footprint (9)

| lining | z | facing | at | area_cm2 |
|---|---|---|---|---|
| Door Utility / Drying – Wet Kitchen lining | 2.1 | down | [-6.339, 5.89] | 834.0 |
| v8_walkin_a2 Door Master Bath – Master Bed lining | 2.1 | down | [-4.897, -5.943] | 700.0 |
| v8_walkin_a2 Door Master Bath – Master Bed lining | 2.1 | down | [-4.824, -6.363] | 0.2 |
| v8_walkin_a2 Door Master Bath – Master Bed lining | 2.1 | down | [-4.901, -6.363] | 0.1 |
| v8_walkin_a2 Door Master Bath – Master Bed lining | 2.1 | down | [-4.819, -6.363] | 0.0 |
| v8_walkin_a2 Door Master Bath – Master Bed lining | 2.1 | down | [-4.889, -6.38] | 99.8 |
| v8_walkin_a2 Door Master Bath – Master Bed lining | 2.1 | up | [-4.837, -5.663] | 0.0 |
| v8_walkin_a2 Door Master Bath – Master Bed lining | 2.1 | up | [-4.824, -6.363] | 0.2 |
| v8_walkin_a2 Door Master Bath – Master Bed lining | 2.1 | up | [-4.889, -6.38] | 99.8 |

## (g) Lights / emissives not at 2700 K

### Lights (8)

| light | kelvin | how | candle | energy |
|---|---|---|---|---|
| Deck & Terrace Garden – Bar shelf glow 0 | 2000.0 | light temperature | False | 4.2 |
| Deck & Terrace Garden – Bar shelf glow 1 | 2000.0 | light temperature | False | 4.2 |
| Sun golden | 6550 | flat colour (nearest blackbody 6550 K, err 0.055) x tint (1.0, 0.74, 0.5) | False | 4.5 |
| v8_baths Master Bathroom – bench glow | 2000.0 | light temperature | False | 9.5 |
| v8_feature_light glow | 2000.0 | light temperature | False | 10.08 |
| v8_nursery window fill | 6550 | flat colour (nearest blackbody 6550 K, err 0.055) x tint (1.0, 0.94, 0.86) | False | 200.0 |
| Wet Kitchen – under-unit glow 0 | 2000.0 | light temperature | False | 4.92 |
| Wet Kitchen – under-unit glow 1 | 2000.0 | light temperature | False | 4.92 |

### Emissive materials (4; unverified = textured colour)

| material | kelvin | how | candle | strength | unverified | used_by |
|---|---|---|---|---|---|---|
| Decor flame | None | textured/linked colour | True | None | True | ['Deck & Terrace Garden – Lantern #162 frame', 'Deck & Terrace Garden – Lantern #165 frame', 'Deck & Terrace Garden – Tulsi planter #171 details'] |
| Decor wax lit | 2000.0 | blackbody node | False | None | False | ['Deck & Terrace Garden – Lantern #162 frame', 'Deck & Terrace Garden – Lantern #165 frame'] |
| v8_family oil flame | None | textured/linked colour | True | None | True | ['v8_family Kuthuvilakku lamp small flames', 'v8_family Kuthuvilakku lamp tall flames'] |
| v8_lighting frosted globe | 2400.0 | blackbody node | False | 6.0 | False | ['v8_lighting Foyer – lantern globe bulb'] |

## (h) Same-name materials with different colours (0)

_none_

### Finish families across packages (different names, same finish; STYLE.md: one shared material per family)

- **antique brass**: 17 materials, median #ad8649, spread 86/255; outliers (> 24 from median):
  - `Decor brass bright` #dfbd73 (dev 55) used by v5, v8_rooms
  - `Decor brass aged` #d3b26e (dev 44) used by v5, v7_dining_ceiling, v8_decor, v8_family
  - `Decor brass hammered` #d3b26e (dev 44) used by v8_family
  - `Beam spot brass patina` #896d49 (dev 36) used by v7_dining_ceiling
  - `Antique brass` #8e6d3d (dev 31) used by v5, v7_deck, v7_kitchen, v7_main_kitchen
  - `v8_decor hammered brass` #907130 (dev 29) used by v8_decor
  - `v8_decor lota antique brass` #907130 (dev 29) used by v8_decor
- **old teak**: 36 materials, median #714b2c, spread 116/255; outliers (> 24 from median):
  - `Wood teak` #ad8055 (dev 60) used by v5
  - `Baths teak` #ac8055 (dev 59) used by v5, v8_baths
  - `v8_baths teak vertical` #ac7f54 (dev 59) used by v5
  - `v8_living teak plinth ebonised` #392314 (dev 56) used by v8_living
  - `Master Bedroom – King bed (antique teak) accent` #a7512e (dev 54) used by v5
  - `Master teak dark` #45291a (dev 44) used by v8_wallfix
  - `Door teak antique` #492918 (dev 40) used by v8_wallfix
  - `v8_skirting Door teak antique` #492918 (dev 40) used by v8_skirting
  - `v8_skirting teak` #946e50 (dev 36) used by v8_skirting
  - `Master antique teak carved` #4f3020 (dev 34) used by v5
  - `Door teak` #905e35 (dev 31) used by v5, v8_diningwall, v8_master_walkin_a2, v8_wallfix
  - `v8_family weathered teak Z` #77634b (dev 31) used by v8_family
  - `v8 old teak` #8a5534 (dev 25) used by v5, v8_fullheight
  - `v8_nursery old teak` #603213 (dev 25) used by v8_nursery
- **sage paint**: 5 materials, median #9dad94, spread 71/255; outliers (> 24 from median):
  - `Plaster Paint Passage & Linen` #cdc1b3 (dev 48) used by v5, v7_kitchen, v8_wallfix
  - `Kitchen glaze sage` #869274 (dev 32) used by v7_main_kitchen
- **oak**: 9 materials, median #9f7951, spread 72/255; outliers (> 24 from median):
  - `Kitchen v7 dark oak` #6e553a (dev 49) used by v7_main_kitchen
  - `v8wp oiled oak X` #b2997d (dev 44) used by v8_walkin_pantry
  - `v8wp oiled oak Y` #b2997d (dev 44) used by v8_walkin_pantry
- **lime plaster**: 6 materials, median #ce978d, spread 217/255; outliers (> 24 from median):
  - `v8_diningwall peacock-teal limewash` #135f6b (dev 187) used by v5, v7_kitchen, v8_diningwall
  - `v8_diningwall burnt-orange lime` #c16637 (dev 86) used by v8_diningwall
  - `Lime plaster` #ece5db (dev 77) used by v7_kitchen, v8_walkin_pantry
  - `Master limewash terracotta` #a7654a (dev 67) used by v8_wallfix
  - `Warm limewash v8` #e3d8c3 (dev 64) used by v5
  - `Master limewash sand` #dbc9b0 (dev 49) used by v5, v8_master_walkin_a2, v8_wallfix

## (i) Utility door after v8_walkin_pantry moved it 0.371 m south (wallfix SWING_FLIP, C utility tall cupboard)

### Door swing

- {"door": "Door Utility / Drying – Wet Kitchen", "owner": "v8_walkin_pantry", "lining": [[-6.389, 5.473], [-6.289, 6.307]], "hinge": [-6.404, 6.279], "leaf_radius": 0.784, "leaf_angle_deg": 180.0, "swings_into": "west (Utility)", "swing_sweep_obstacles": [{"root": "v8_wallfix Door Maid's Room – Utility / Drying", "verts": 478, "pkg": "v8_wallfix"}, {"root": "v8_walkin_pantry Walk-in pantry (root)", "verts": 96, "pkg": "v8_walkin_pantry"}], "ok": false}

### Washer front clearance (0.9 m zone)

- {"appliance": "Utility / Drying – Decor appliance 1 (V7 appliance enamel)", "box": [[-7.838, 5.281, 0.0], [-7.206, 5.897, 0.86]], "front": "+y", "front_face": 5.897, "obstacles_within_0_9m": [], "front_clear_m": 0.9}
- {"appliance": "Utility / Drying – Decor appliance 2 (V7 appliance enamel)", "box": [[-7.736, 6.824, 0.0], [-7.077, 7.22, 1.615]], "front": "-y", "front_face": 6.824, "obstacles_within_0_9m": [{"root": "Door Utility / Drying – Wet Kitchen", "pkg": "v8_walkin_pantry", "clear_m": 0.462}], "front_clear_m": 0.462}
- {"appliance": "Utility / Drying – Decor appliance 3 (V7 appliance enamel)", "box": [[-7.098, 6.824, 0.0], [-7.077, 7.22, 1.6]], "front": "-y", "front_face": 6.824, "obstacles_within_0_9m": [{"root": "Door Utility / Drying – Wet Kitchen", "pkg": "v8_walkin_pantry", "clear_m": 0.463}], "front_clear_m": 0.463}

### Maid's door: 0.9 m clear approach each side

- {"door": "v8_wallfix Door Maid's Room – Utility / Drying", "side": "-y", "zone": [-7.052, 6.492, -6.389, 7.392], "obstacles": [], "clear_0_9m": true}
- {"door": "v8_wallfix Door Maid's Room – Utility / Drying", "side": "+y", "zone": [-7.052, 7.504, -6.389, 8.404], "obstacles": [{"root": "Maid's Room – Bed #61", "verts": 648, "pkg": "v5"}], "clear_0_9m": false}
