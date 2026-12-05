# v8_cane — r3 fixes, sample table (module 36d134d)

The previews in this folder were rendered from the r3 module:
- 18 room views come from `cane_r7.blend`. That is the shipped chain + v8_cane @00837b6, rendered to linear EXR at 24 spp with OIDN.
- 06_master_headboard comes from `cane_r7b.blend` = 36d134d. That build adds only the teak pocket fill on the master headboard panel, which no other view sees.
- 04b is the studio shot at 48 spp, 5000 K.

07_pendant_living is dropped: the living dome now belongs to v8_living (O), and v8_cane skips it. Lamps are 2700 K blackbody. Albedos are true.
2x proof crops of the r3 fixes are in `crops/`.

## Grade (RENDER GRADE, STYLE 5db0a49 + ee9ea2a + cea2fe1)

Each view takes the lowest ladder step passing every check, otherwise the step with the smallest total miss. The checks:
- plaster R−B ≥ +4
- lit teak ≥ h14
- peacock-teal wall and teal bouclé h165–185
- emerald h148–165
- sage h85–110

Pixels are classified by ray cast per 6 px cell. The B1 and B2 pendant views are at −0.5 EV (review r3: no clipped paper).

| view | ladder WB | EV | plaster R−B | lit teak | peacock-teal wall | teal bouclé | emerald sofa | sage linen | result |
|---|---|---|---|---|---|---|---|---|---|
| 01_living_chairs | 3250 K | +0.00 | +45 | h18 #9c6c57 | h168 #114b3f | h176 #044541 | h166 #17705c | — | emerald h166 |
| 02_chair_detail | 3500 K | +0.00 | +57 | h15 #7f4b3a | h162 #1c5947 | h171 #0e302b | h160 #14825c | — | teal wall h162 |
| 03_dining_storage | 5000 K | +0.00 | +96 | h21 #823b16 | — | — | h165 #1b5949 | — | PASS |
| 04_dining_wide | 3500 K | +0.00 | +56 | h22 #91674e | h162 #1b5544 | h170 #064238 | h179 #08615f | — | teal wall h162, emerald h179 |
| 05_wide_living_to_dining | 3250 K | +0.00 | +46 | h15 #663829 | h171 #0d3d36 | h177 #054643 | h165 #158267 | — | emerald h165 |
| 06_family | 3800 K | +0.00 | +64 | h19 #874627 | — | — | h163 #015f45 | — | PASS |
| 06_bedroom1 | 3000 K | +0.00 | +41 | h14 #633b2f | — | — | — | h50 #6d6954 | sage h50 |
| 06_bedroom1_window | 3000 K | +0.00 | +44 | h14 #64382a | — | — | — | — | PASS |
| 06_bedroom3 | 3000 K | +0.00 | +41 | h16 #7f5242 | — | — | — | — | PASS |
| 06_powder | 3250 K | +0.00 | +8 (frame: no plaster in view) | — | — | — | — | — | PASS |
| 04c_dining_all_seats | 3250 K | +0.00 | +47 | h18 #a77059 | h168 #1b5a4d | h173 #004940 | h164 #136e55 | — | PASS |
| 07_pendant_bedroom1 | 3000 K | -0.50 | +31 | — | — | — | — | — | PASS |
| 07_pendant_bedroom2 | 3000 K | -0.50 | +27 | h15 #5f3527 | — | — | — | — | PASS |
| 07_pendant_bedroom3 | 3000 K | +0.00 | +29 | — | — | — | — | — | PASS |
| 06_west_balcony | 5000 K | +0.50 | -30 | h10 #4e3f3c | — | — | — | — | plaster R-B -30, teak h10 |
| 06_west_balcony_chairs | 5000 K | +0.50 | -10 | h10 #432e2a | — | — | — | — | plaster R-B -10, teak h10 |
| 06_master_headboard | 3250 K | +0.00 | +45 | h14 #a8918a | — | — | — | — | PASS |
| 06_master_balcony | 5000 K | +0.00 | +9 | h17 #512c1d | — | — | — | — | PASS |
| 04b_dining_chair_detail | 5000 K | +0.00 | — (studio) | — | — | — | — | — | studio sweep #75706A |

### Ladder trail (step: failures)

- 01_living_chairs: 3000:emerald h171; 3250:emerald h166; 3500:teal wall h160; 3800:teal wall h150,teal boucle h164; 4200:teal wall h138,teal boucle h154,emerald h146; 5000:teal wall h110,teal boucle h136,emerald h112
- 02_chair_detail: 3000:teak h8,emerald h169; 3250:teak h12,emerald h166; 3500:teal wall h162; 3800:teal wall h152,teal boucle h161; 4200:teal wall h140,teal boucle h149,emerald h145; 5000:teal wall h117,teal boucle h126,emerald h126
- 03_dining_storage: 3000:emerald h190; 3250:emerald h186; 3500:emerald h183; 3800:emerald h179; 4200:emerald h175; 5000:ok
- 04_dining_wide: 3000:emerald h187; 3250:emerald h184; 3500:teal wall h162,emerald h179; 3800:teal wall h155,teal boucle h163,emerald h174; 4200:teal wall h142,teal boucle h154,emerald h169; 5000:teal wall h120,teal boucle h134
- 05_wide_living_to_dining: 3000:teak h12,emerald h171; 3250:emerald h165; 3500:teal wall h165; 3800:teal wall h156,teal boucle h164; 4200:teal wall h143,teal boucle h154,emerald h144; 5000:teal wall h115,teal boucle h131,emerald h108
- 06_family: 3000:emerald h174; 3250:emerald h171; 3500:emerald h167; 3800:ok; 4200:ok; 5000:emerald h144
- 06_bedroom1: 3000:sage h50; 3250:sage h43; 3500:sage h42; 3800:sage h41; 4200:sage h40; 5000:sage h38
- 06_bedroom1_window: 3000:ok; 3250:ok; 3500:ok; 3800:ok; 4200:ok; 5000:ok
- 06_bedroom3: 3000:ok; 3250:ok; 3500:ok; 3800:ok; 4200:ok; 5000:ok
- 06_powder: 3000:plaster R-B -6; 3250:ok; 3500:ok; 3800:ok; 4200:ok; 5000:ok
- 04c_dining_all_seats: 3000:emerald h167; 3250:ok; 3500:teal wall h160; 3800:teal wall h149; 4200:teal wall h134,teal boucle h157,emerald h143; 5000:teal wall h107,teal boucle h143,emerald h118
- 07_pendant_bedroom1: 3000:ok; 3250:ok; 3500:ok; 3800:ok; 4200:ok; 5000:ok
- 07_pendant_bedroom2: 3000:ok; 3250:ok; 3500:ok; 3800:ok; 4200:ok; 5000:ok
- 07_pendant_bedroom3: 3000:ok; 3250:ok; 3500:ok; 3800:ok; 4200:ok; 5000:ok
- 06_west_balcony: 3000:plaster R-B -108; 3250:plaster R-B -89; 3500:plaster R-B -75; 3800:plaster R-B -62; 4200:plaster R-B -52,teak h-33; 5000:plaster R-B -30,teak h10
- 06_west_balcony_chairs: 3000:plaster R-B -78; 3250:plaster R-B -63; 3500:plaster R-B -50; 3800:plaster R-B -39,teak h-27; 4200:plaster R-B -29,teak h-8; 5000:plaster R-B -10,teak h10
- 06_master_headboard: 3000:teak h0; 3250:ok; 3500:ok; 3800:ok; 4200:ok; 5000:ok
- 06_master_balcony: 3000:plaster R-B -65,teak h-18; 3250:plaster R-B -49,teak h-5; 3500:plaster R-B -37,teak h4; 3800:plaster R-B -25,teak h10; 4200:plaster R-B -11,teak h13; 5000:ok


Smallest-miss views:
- 01, 02, 04 and 05 are cases where teak, the teal wall and the emerald sofa want different steps.
- 06_bedroom1: the sage headboard is lit by 2700 K lamps beside amber wallpaper (albedo true #9CAF94).
- West Balcony ×2: a sky-lit exterior, with the parapet R−B negative at every step.

## Object: target albedo → sampled render hex (at the picked WB)

| view | camera WB | object / material | target albedo | sampled render (lit median) | visible samples |
|---|---|---|---|---|---|
| 04_dining_wide | 3500 K | dining chair frame (walnut) | #64402A | #694437 | 277 |
| 04_dining_wide | 3500 K | dining seat rust boucle | #9E3B1E | #6f231b | 326 |
| 04_dining_wide | 3500 K | dining seat teal boucle | #0B6670 | #0e4137 | 452 |
| 04_dining_wide | 3500 K | dining seat mustard boucle | #C9961C | #a06531 | 148 |
| 04_dining_wide | 3500 K | dining rug field (flatweave) | #D9CCB4 | #ac9280 | 130 |
| 04c_dining_all_seats | 3250 K | Dining – Console #41 (old teak) | #7A4F2C | #8a6861 | 131 |
| 01_living_chairs | 3250 K | lounge chair velvet (petrol) | #0B3550 | #1d4c5c | 557 |
| 01_living_chairs | 3250 K | lounge piping (rust velvet) | #A3401F | #904640 | 124 |
| 06_west_balcony_chairs | 5000 K | balcony chair old teak | #7A4F2C | #503a35 | 240 |
| 06_west_balcony_chairs | 5000 K | balcony pad mustard canvas | #C9961C | #7e651e | 396 |
| 06_bedroom1_window | 3000 K | West Balcony chairs via B1 slider (old teak) | #7A4F2C | #303248 | 44 |
| 06_bedroom1 | 3000 K | B1 armchair #84 back cushion (boucle) | #EDE4D3 | #846e6c | 43 |
| 06_bedroom1 | 3000 K | B1 headboard (sage linen) | #9CAF94 | #696652 | 86 |
| 06_bedroom3 | 3000 K | B3 headboard (terracotta linen) | #B4622D | #945340 | 71 |
| 06_powder | 3250 K | powder pot (unglazed terracotta) | #B5603A | #904e45 | 103 |
| 03_dining_storage | 5000 K | family console #127 reeded teak | #64402A | #793a17 | 3787 |
| 07_pendant_living |  K | pendant canopy + stem (Antique brass) | #9A7A3C | n/a (no image) | 0 |
| 07_pendant_bedroom1 | 3000 K | B1 drum shade (khadi paper) | #F3EAD8 | #f7f2ea | 114 |
| 07_pendant_bedroom3 | 3000 K | B3 lantern (khadi paper) | #F3EAD8 | #fefcf8 | 142 |
| 06_master_headboard | 3250 K | headboard inset block print (ground) | #E8DCC4 | #907068 | 27 |
