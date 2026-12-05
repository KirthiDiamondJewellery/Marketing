# v8_cane — r8 previews, sample table (module 2ad4dbb, frozen 00:17 UTC Dec 5)

All 19 previews come from ONE build, `cane_r8.blend` = the shipped chain + v8_cane @2ad4dbb, rendered after the freeze.
- The 18 room views are linear EXR at 32 spp with OIDN, ladder-graded.
- 04b is the studio shot at 48 spp, 5000 K.

07_pendant_living is not in this folder: the living dome belongs to v8_living (O). Lamps are 2700 K blackbody. Albedos are true.
2x proof crops are in `crops/`:
- armchair #84 teak back
- master balcony brass + pad + offset
- armchair #133 rust velvet
- flat dining rug
- balcony tables out of the walkway
- jacquard / bouclé, pendant pleats, headboard, balcony crest

## Grade (RENDER GRADE, STYLE 5db0a49 + ee9ea2a + cea2fe1)

Each view takes the lowest ladder step passing all checks, else the smallest total miss. The checks:
- plaster R−B ≥ +4
- lit teak ≥ h14
- peacock-teal wall and teal bouclé h165–185
- emerald h148–165
- sage h85–110

The B1 and B2 pendant views are at −0.5 EV.

| view | ladder WB | EV | plaster R−B | lit teak | peacock-teal wall | teal bouclé | emerald sofa | sage linen | result |
|---|---|---|---|---|---|---|---|---|---|
| 01_living_chairs | 3250 K | +0.00 | +46 | h19 #9c6d57 | h167 #124c3f | h174 #064942 | h166 #166c58 | — | emerald h166 |
| 02_chair_detail | 3250 K | +0.00 | +46 | h11 #7d4e44 | h169 #135c4e | h177 #0b302e | h164 #0b8666 | — | teak h11 |
| 03_dining_storage | 5000 K | +0.00 | +97 | h21 #823b16 | — | — | h164 #1b5948 | — | PASS |
| 04_dining_wide | 3500 K | +0.00 | +57 | h23 #91684f | h163 #1c5544 | h169 #064338 | h181 #066162 | — | teal wall h163, emerald h181 |
| 05_wide_living_to_dining | 3250 K | +0.00 | +46 | h16 #663929 | h171 #0d3e37 | h175 #044742 | h162 #118260 | — | PASS |
| 06_family | 3800 K | +0.00 | +64 | h19 #874627 | — | — | h163 #015f45 | — | PASS |
| 06_bedroom1 | 3000 K | +0.00 | +43 | h14 #623a2e | — | — | — | h47 #706a54 | sage h47 |
| 06_bedroom1_window | 3000 K | +0.00 | +44 | h16 #633829 | — | — | — | — | PASS |
| 06_bedroom3 | 3000 K | +0.00 | +42 | h16 #7c5142 | — | — | — | — | PASS |
| 06_powder | 3250 K | +0.00 | +8 (frame: no plaster in view) | — | — | — | — | — | PASS |
| 04c_dining_all_seats | 3250 K | +0.00 | +48 | h18 #a67059 | h168 #1b584c | h173 #004840 | h164 #147259 | — | PASS |
| 07_pendant_bedroom1 | 3000 K | -0.50 | +31 | — | — | — | — | — | PASS |
| 07_pendant_bedroom2 | 3000 K | -0.50 | +28 | h14 #5f3528 | — | — | — | — | PASS |
| 07_pendant_bedroom3 | 3000 K | +0.00 | +29 | — | — | — | — | — | PASS |
| 06_west_balcony | 5000 K | +0.50 | -29 | h13 #4e403c | — | — | — | — | plaster R-B -29, teak h13 |
| 06_west_balcony_chairs | 5000 K | +0.50 | -8 | h11 #452f2a | — | — | — | — | plaster R-B -8, teak h11 |
| 06_master_headboard | 3250 K | +0.00 | +45 | h16 #a8928a | — | — | — | — | PASS |
| 06_master_balcony | 5000 K | +0.00 | +11 | h17 #552d1d | — | — | — | — | PASS |
| 04b_dining_chair_detail | 5000 K | +0.00 | — (studio) | — | — | — | — | — | studio sweep #75706A |

### Ladder trail (step: failures)

- 01_living_chairs: 3000:emerald h171; 3250:emerald h166; 3500:teal wall h161; 3800:teal wall h149,teal boucle h162; 4200:teal wall h137,teal boucle h151,emerald h135; 5000:teal wall h111,teal boucle h131,emerald h93
- 02_chair_detail: 3000:teak h7,teal boucle h185,emerald h170; 3250:teak h11; 3500:teak h14,teal wall h161; 3800:teal wall h152,teal boucle h157; 4200:teal wall h139,teal boucle h140,emerald h146; 5000:teal wall h115,teal boucle h110,emerald h128
- 03_dining_storage: 3000:emerald h189; 3250:emerald h186; 3500:emerald h183; 3800:emerald h179; 4200:emerald h174; 5000:ok
- 04_dining_wide: 3000:emerald h187; 3250:emerald h183; 3500:teal wall h163,emerald h181; 3800:teal wall h153,teal boucle h163,emerald h178; 4200:teal wall h141,teal boucle h154,emerald h169; 5000:teal wall h118,teal boucle h137
- 05_wide_living_to_dining: 3000:teak h13,emerald h167; 3250:ok; 3500:teal wall h163; 3800:teal wall h156,teal boucle h163; 4200:teal wall h144,teal boucle h153,emerald h143; 5000:teal wall h113,teal boucle h135,emerald h118
- 06_family: 3000:emerald h174; 3250:emerald h171; 3500:emerald h167; 3800:ok; 4200:ok; 5000:emerald h144
- 06_bedroom1: 3000:sage h47; 3250:sage h43; 3500:sage h41; 3800:sage h40; 4200:sage h39; 5000:sage h38
- 06_bedroom1_window: 3000:ok; 3250:ok; 3500:ok; 3800:ok; 4200:ok; 5000:ok
- 06_bedroom3: 3000:ok; 3250:ok; 3500:ok; 3800:ok; 4200:ok; 5000:ok
- 06_powder: 3000:plaster R-B -6; 3250:ok; 3500:ok; 3800:ok; 4200:ok; 5000:ok
- 04c_dining_all_seats: 3000:emerald h168; 3250:ok; 3500:teal wall h160; 3800:teal wall h149,teal boucle h164; 4200:teal wall h136,teal boucle h157,emerald h141; 5000:teal wall h108,teal boucle h143,emerald h122
- 07_pendant_bedroom1: 3000:ok; 3250:ok; 3500:ok; 3800:ok; 4200:ok; 5000:ok
- 07_pendant_bedroom2: 3000:ok; 3250:ok; 3500:ok; 3800:ok; 4200:ok; 5000:ok
- 07_pendant_bedroom3: 3000:ok; 3250:ok; 3500:ok; 3800:ok; 4200:ok; 5000:ok
- 06_west_balcony: 3000:plaster R-B -106; 3250:plaster R-B -87; 3500:plaster R-B -75; 3800:plaster R-B -60; 4200:plaster R-B -49,teak h-30; 5000:plaster R-B -29,teak h13
- 06_west_balcony_chairs: 3000:plaster R-B -75; 3250:plaster R-B -61; 3500:plaster R-B -48,teak h-54; 3800:plaster R-B -36,teak h-25; 4200:plaster R-B -26,teak h-7; 5000:plaster R-B -8,teak h11
- 06_master_headboard: 3000:teak h3; 3250:ok; 3500:ok; 3800:ok; 4200:ok; 5000:ok
- 06_master_balcony: 3000:plaster R-B -62,teak h-12; 3250:plaster R-B -46,teak h2; 3500:plaster R-B -33,teak h9; 3800:plaster R-B -22,teak h12; 4200:plaster R-B -8; 5000:ok


## Object: target albedo → sampled render hex (at the picked WB)

| view | camera WB | object / material | target albedo | sampled render (lit median) | visible samples |
|---|---|---|---|---|---|
| 04_dining_wide | 3500 K | dining chair frame (walnut) | #64402A | #6a483a | 279 |
| 04_dining_wide | 3500 K | dining seat rust boucle | #9E3B1E | #6f231a | 329 |
| 04_dining_wide | 3500 K | dining seat teal boucle | #0B6670 | #0c4037 | 462 |
| 04_dining_wide | 3500 K | dining seat mustard boucle | #C9961C | #9c6432 | 156 |
| 04_dining_wide | 3500 K | dining rug field (flatweave) | #D9CCB4 | #ac9380 | 130 |
| 04c_dining_all_seats | 3250 K | Dining – Console #41 (old teak) | #7A4F2C | #8a675d | 126 |
| 01_living_chairs | 3250 K | lounge chair velvet (petrol) | #0B3550 | #1e4b5c | 561 |
| 01_living_chairs | 3250 K | lounge piping (rust velvet) | #A3401F | #914943 | 126 |
| 06_west_balcony_chairs | 5000 K | balcony chair old teak | #7A4F2C | #574035 | 241 |
| 06_west_balcony_chairs | 5000 K | balcony pad mustard canvas | #C9961C | #7d641c | 396 |
| 06_bedroom1_window | 3000 K | West Balcony chairs via B1 slider (old teak) | #7A4F2C | #343148 | 49 |
| 06_bedroom1 | 3000 K | B1 armchair #84 back cushion (boucle) | #EDE4D3 | not visible | 0 |
| 06_bedroom1 | 3000 K | B1 headboard (sage linen) | #9CAF94 | #6a6553 | 79 |
| 06_bedroom3 | 3000 K | B3 headboard (terracotta linen) | #B4622D | #975240 | 76 |
| 06_powder | 3250 K | powder pot (unglazed terracotta) | #B5603A | #894a43 | 109 |
| 03_dining_storage | 5000 K | family console #127 reeded teak | #64402A | #773917 | 3766 |
| 07_pendant_living |  K | pendant canopy + stem (Antique brass) | #9A7A3C | n/a (no image) | 0 |
| 07_pendant_bedroom1 | 3000 K | B1 drum shade (khadi paper) | #F3EAD8 | #f6f2e9 | 108 |
| 07_pendant_bedroom3 | 3000 K | B3 lantern (khadi paper) | #F3EAD8 | #fdfcf8 | 147 |
| 06_master_headboard | 3250 K | headboard inset block print (ground) | #E8DCC4 | #836761 | 30 |
