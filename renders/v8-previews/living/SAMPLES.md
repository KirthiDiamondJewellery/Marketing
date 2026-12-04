# v8_living r7 — samples
One build: v5 → v8_wallfix → v7_dining_ceiling → v8_living → v8_cane. 64 spp, 1280x800, lamps 2700 K.
Lamp-lit views use the lowest of 3000/3250/3500 K with neutral R−B ≥ +4 (sofa 17/29/38, door_lamp 17/29/37 → 3000 K).

Crops (5000 K, 2x): crop_teal_pouf, crop_madder_pouf, crop_sandook_lid, crop_gallery, crop_kantha_cushion.

| object | target albedo | view (WB) | px | hit | sampled render hex |
|---|---|---|---|---|---|
| Sandook lid (old teak) | #7a4a2a | top (5000 K) | (614, 292) | v8_living Antique sandook (carved teak | #703d2a |
| Sandook carved front | #7a4a2a | antique_chest (5000 K) | (834, 544) | v8_living Antique sandook (carved teak | #54200c |
| Madder drum pouf | #8a2e1a | top (5000 K) | (665, 133) | drum (ray passes the pendant, which the top view hides from render) | #9c2c18 |
| Peacock round pouf | #0e5f6a | top (5000 K) | (680, 615) | v8_living Pouf round teal velvet | #01474f |
| Kantha cushion (rust) | #a8441f | sofa (3000 K) | (858, 608) | v8_living Sofa | #984c3d |
| Dabu cushion (peacock) | #0e6b72 | sofa (3000 K) | (730, 624) | v8_living Sofa | #036067 |
| Mustard bagru lumbar | #d6a31c | sofa (3000 K) | (406, 622) | v8_living Sofa | #c19964 |
| Sofa boucle seat | #e9e1d3 | top (5000 K) | (901, 389) | v8_living Sofa | #b89d7e |
| Throw (peacock handloom) | #0f6f74 | top (5000 K) | (883, 645) | v8_living Sofa | #3c4c40 |
| Kantha panel (cream ground) | #eae0c8 | sofa (3000 K) | (875, 177) | v8_living Art kantha panel | #736157 |
| Kalamkari (cotton ground) | #e8dcc4 | sofa (3000 K) | (870, 265) | v8_living Art kalamkari tree of life | #705e55 |
| Table lamp khadi shade | #efe4cf | from_dining (5000 K) | (851, 426) | Living – Table lamp #20 | #f7d27a |
| Rug jute field | #9c8360 | top (5000 K) | (765, 325) | Living – Rug #11 | #9e7350 |
| Drum pouf vs kantha (distinct) | - | from_foyer (5000 K) | (679, 611) | v8_living Pouf drum madder velvet | #ac3218 |
| camera | WB | neutral test R-B (bright, low-sat px) |
|---|---|---|
| top | 5000 K | 24 |
| from_foyer | 5000 K | 13 |
| from_dining | 5000 K | 11 |
| sofa | 3000 K | 17 |
| antique_chest | 5000 K | 22 |
| lounge_chair | 5000 K | 18 |
| slider_plant | 5000 K | 22 |
| door_lamp | 3000 K | 18 |
