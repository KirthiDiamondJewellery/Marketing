# v8_living r9 — samples (one build: v5 → v8_wallfix ad87e9d → v7_dining_ceiling → v8_living f974cb8 → v8_diningwall 3806da5 → v8_cane)

Albedos are TRUE colour (no pre-compensation). Lamps 2700 K. 40 spp (crops 32), 1280x800, OIDN. Each view's WB is the lowest STYLE ladder step (3000/3250/3500/3800/4200/5000 K) passing lit plaster R−B ≥ +4, lit teak ≥ h14 and teal limewash h165–185; all steps tested (v8_living_grade.py). Crops: seating at the from_foyer step, sofa/gallery at the sofa step.

## WB per camera
| camera | WB (lowest passing step) | lit plaster R-B | lit teak hue | teal limewash hue | steps tried (R-B / teak h / teal h) |
|---|---|---|---|---|---|
| top | 3800 K | - | 15 | - | 3000: - / 0 / - x; 3250: - / 8 / - x; 3500: - / 12 / - x; 3800: - / 15 / -; 4200: - / 17 / -; 5000: - / 21 / - |
| from_foyer | 3800 K | +39 | 17 | 185 | 3000: +12 / 9 / 195 x; 3250: +22 / 11 / 192 x; 3500: +31 / 14 / 189 x; 3800: +39 / 17 / 185; 4200: +45 / 18 / 177; 5000: +27 / 19 / 160 x |
| from_dining | 4200 K | +36 | 18 | 179 | 3000: +9 / 8 / 195 x; 3250: +18 / 12 / 193 x; 3500: +27 / 15 / 190 x; 3800: +33 / 16 / 187 x; 4200: +36 / 18 / 179; 5000: +45 / 19 / 168 |
| sofa | 3500 K | +20 | 15 | - | 3000: -1 / 9 / - x; 3250: +11 / 14 / - x; 3500: +20 / 15 / -; 3800: +29 / 17 / -; 4200: +39 / 18 / -; 5000: +56 / 20 / - |
| antique_chest | 4200 K | +6 | 15 | - | 3000: -43 / 9 / - x; 3250: -28 / 12 / - x; 3500: -17 / 13 / - x; 3800: -6 / 15 / - x; 4200: +6 / 15 / -; 5000: +22 / 16 / - |
| lounge_chair | 3500 K | +39 | 16 | 176 | 3000: +15 / 10 / 184 x; 3250: +28 / 13 / 179 x; 3500: +39 / 16 / 176; 3800: +50 / 19 / 169; 4200: +60 / 21 / 163 x; 5000: +63 / 22 / 153 x |
| slider_plant | 4200 K | +9 | 23 | - | 3000: -38 / 15 / - x; 3250: -25 / 18 / - x; 3500: -13 / 20 / - x; 3800: -2 / 21 / - x; 4200: +9 / 23 / -; 5000: +23 / 24 / - |
| door_lamp | 4200 K | +67 | 14 | 173 | 3000: +21 / 3 / 196 x; 3250: +34 / 7 / 193 x; 3500: +46 / 10 / 189 x; 3800: +56 / 12 / 184 x; 4200: +67 / 14 / 173; 5000: +58 / 15 / 159 x |

## Object samples (ray-verified)
| object | target albedo | view (WB) | px | hit | sampled render hex | hue deg |
|---|---|---|---|---|---|---|
| Sandook lid (old teak) | #7a4a2a | top (3800 K) | (614, 292) | v8_living Antique sandook (carved teak | #915744 | 15 |
| Sandook carved front | #7a4a2a | antique_chest (4200 K) | (834, 544) | v8_living Antique sandook (carved teak | #6e2a15 | 14 |
| Madder drum pouf | #7e2818 | top (3800 K) | (665, 133) | v8_living Pouf drum madder velvet | #80231c | 4 |
| Peacock round pouf | #0e5f6a | top (3800 K) | (680, 615) | v8_living Pouf round teal velvet | #015265 | 191 |
| Kantha cushion (rust) | #a8441f | sofa (3500 K) | (800, 605) | v8_living Sofa | #b24f3a | 11 |
| Dabu cushion (peacock) | #0e6b72 | sofa (3500 K) | (672, 622) | v8_living Sofa | #016f65 | 175 |
| Mustard bagru lumbar | #d6a31c | sofa (3500 K) | (406, 622) | v8_living Sofa | #c5964f | 36 |
| Sofa boucle seat | #e9e1d3 | top (3800 K) | (906, 223) | v8_living Sofa | #a2753a | 34 |
| Throw (peacock handloom) | #0f6f74 | top (3800 K) | (906, 632) | v8_living Sofa | #005b63 | 185 |
| Kantha panel (cream ground) | #eae0c8 | sofa (3500 K) | (875, 177) | v8_living Art kantha panel | #8d7155 | 30 |
| Kalamkari (cotton ground) | #e8dcc4 | sofa (3500 K) | (870, 265) | v8_living Art kalamkari tree of life | #9f7d5a | 30 |
| Table lamp khadi shade | #efe4cf | from_dining (4200 K) | (851, 426) | Living – Table lamp #20 | #f6d18d | 39 |
| Rug jute field | #9c8360 | top (3800 K) | (765, 325) | Living – Rug #11 | #9a7a65 | 24 |
| Drum pouf vs kantha (distinct) | - | from_foyer (3800 K) | (683, 649) | v8_living Pouf drum madder velvet | #90281e | 5 |
| Sandook lid, same view as front | #7a4a2a | antique_chest (4200 K) | (614, 481) | v8_living Antique sandook (carved teak | #703d23 | 20 |
| Madder drum, same view | #7e2818 | antique_chest (4200 K) | (470, 739) | v8_living Pouf drum madder velvet | #992919 | 8 |
| Kantha cushion, same view as drum | #a8441f | from_foyer (3800 K) | (524, 421) | v8_living Sofa | #4b7e68 | 154 |
