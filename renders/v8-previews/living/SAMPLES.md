# v8_living r8 — samples (one build: v5 → v8_wallfix ad87e9d → v7_dining_ceiling → v8_living → v8_cane)

Albedos are TRUE colour (no pre-compensation). Lamps 2700 K. 24 spp, 1280x800, OIDN. Each view's WB is the lowest STYLE ladder step (3000/3250/3500/3800/4200/5000 K) passing lit plaster R−B ≥ +4, lit teak ≥ h14 and teal limewash h165–185; all steps tested (v8_living_grade.py). Crops: seating at the from_foyer step, sofa/gallery at the sofa step.

## WB per camera
| camera | WB (lowest passing step) | lit plaster R-B | lit teak hue | teal limewash hue | steps tried (R-B / teak h / teal h) |
|---|---|---|---|---|---|
| top | 5000 K | - | 17 | - | 3000: - / -36 / - x; 3250: - / -16 / - x; 3500: - / -4 / - x; 3800: - / 5 / - x; 4200: - / 12 / - x; 5000: - / 17 / - |
| from_foyer | 4200 K | +27 | 16 | 184 | 3000: -8 / 0 / 199 x; 3250: +2 / 7 / 195 x; 3500: +11 / 13 / 192 x; 3800: +20 / 15 / 189 x; 4200: +27 / 16 / 184; 5000: +29 / 18 / 172 |
| from_dining | 4200 K | +28 | 16 | 184 | 3000: -10 / -6 / 199 x; 3250: +2 / 7 / 195 x; 3500: +11 / 11 / 193 x; 3800: +19 / 15 / 189 x; 4200: +28 / 16 / 184; 5000: +36 / 17 / 172 |
| sofa | 3800 K | +22 | 15 | - | 3000: -11 / 3 / - x; 3250: +2 / 11 / - x; 3500: +12 / 13 / - x; 3800: +22 / 15 / -; 4200: +31 / 18 / -; 5000: +51 / 19 / - |
| antique_chest | 5000 K | +14 | 18 | - | 3000: -51 / 5 / - x; 3250: -36 / 12 / - x; 3500: -25 / 13 / - x; 3800: -14 / 16 / - x; 4200: -3 / 17 / - x; 5000: +14 / 18 / - |
| lounge_chair | 3800 K | +43 | 17 | - | 3000: +10 / -3 / - x; 3250: +22 / 9 / - x; 3500: +33 / 13 / - x; 3800: +43 / 17 / -; 4200: +52 / 17 / -; 5000: +41 / 20 / - |
| slider_plant | 3800 K | +17 | 16 | - | 3000: -12 / 3 / - x; 3250: +0 / 9 / - x; 3500: +8 / 14 / - x; 3800: +17 / 16 / -; 4200: +27 / 18 / -; 5000: +36 / 19 / - |
| door_lamp | 4200 K | +27 | 15 | 185 | 3000: -12 / 0 / 198 x; 3250: -1 / 9 / 196 x; 3500: +9 / 11 / 195 x; 3800: +18 / 14 / 189 x; 4200: +27 / 15 / 185; 5000: +41 / 17 / 167 |

## Object samples (ray-verified)
| object | target albedo | view (WB) | px | hit | sampled render hex | hue deg |
|---|---|---|---|---|---|---|
| Sandook lid (old teak) | #7a4a2a | top (5000 K) | (614, 292) | v8_living Antique sandook (carved teak | #663d2e | 16 |
| Sandook carved front | #7a4a2a | antique_chest (5000 K) | (834, 544) | v8_living Antique sandook (carved teak | #5d210d | 15 |
| Madder drum pouf | #7e2818 | top (5000 K) | (665, 133) | v8_living Pouf drum madder velvet | #4f140e | 6 |
| Peacock round pouf | #0e5f6a | top (5000 K) | (680, 615) | v8_living Pouf round teal velvet | #003a4d | 195 |
| Kantha cushion (rust) | #a8441f | sofa (3800 K) | (800, 605) | v8_living Sofa | #521d18 | 5 |
| Dabu cushion (peacock) | #0e6b72 | sofa (3800 K) | (672, 622) | v8_living Sofa | #01313d | 192 |
| Mustard bagru lumbar | #d6a31c | sofa (3800 K) | (406, 622) | v8_living Sofa | #755421 | 36 |
| Throw (peacock handloom) | #0f6f74 | top (5000 K) | (906, 632) | v8_living Sofa | #003a47 | 191 |
| Kantha panel (cream ground) | #eae0c8 | sofa (3800 K) | (875, 177) | v8_living Art kantha panel | #594839 | 28 |
| Kalamkari (cotton ground) | #e8dcc4 | sofa (3800 K) | (870, 265) | v8_living Art kalamkari tree of life | #554334 | 27 |
| Table lamp khadi shade | #efe4cf | from_dining (4200 K) | (851, 426) | Living – Table lamp #20 | #f7d392 | 39 |
| Rug jute field | #9c8360 | top (5000 K) | (765, 325) | Living – Rug #11 | #564d44 | 30 |
| Drum pouf vs kantha (distinct) | - | from_foyer (4200 K) | (683, 649) | v8_living Pouf drum madder velvet | #51140f | 5 |
| Sandook lid, same view as front | #7a4a2a | antique_chest (5000 K) | (614, 481) | v8_living Antique sandook (carved teak | #402419 | 17 |
| Madder drum, same view | #7e2818 | antique_chest (5000 K) | (470, 739) | v8_living Pouf drum madder velvet | #55120a | 6 |
