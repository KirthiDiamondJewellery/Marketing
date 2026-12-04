# v8_cane — sample table, regraded (final build r6, module 8affc59)

All 20 previews in this folder come from one build, `cane_r6.blend`. That is the shipped chain `v5 → v8_wallfix @c56cdeb → v7_dining_ceiling → v8_diningwall → v8_living → v8_family → v8_cane @8affc59`.
Lamps are 2700 K blackbody. Albedos are true and never pre-compensated.

## Grade: RENDER GRADE, STYLE.md 5db0a49 + ee9ea2a + cea2fe1

Each view was rendered once to linear EXR (48 spp; 04b at 64 spp straight to JPEG at 5000 K). `ladder.py` then graded it with the scene view transform at every ladder step (3000 / 3250 / 3500 / 3800 / 4200 / 5000 K). It keeps the **lowest step that passes all checks**. If no step does, it keeps the step with the **smallest total miss** (R−B shortfall + degrees outside each band).

Pixels are classified by ray casting one ray per 6 × 6 px cell from the preview camera; the material of the hit face decides the group. Each value is the median of the lit pixels in that group.

Checks:
- cream plaster R−B ≥ +4 (8-bit; clipped glow excluded)
- lit teak ≥ h14 (h12 in sage views)
- peacock-teal limewash and teal bouclé h165–185
- emerald family sofa h148–165
- sage linen h85–110

`—` means the material is not in frame.

| view | ladder WB | EV | plaster R−B | lit teak | peacock-teal wall | teal bouclé | emerald sofa | sage linen | result |
|---|---|---|---|---|---|---|---|---|---|
| 01_living_chairs | 3250 K | +0.00 | +46 | h10 #774a40 | h168 #114a3f | h176 #02443f | h158 #296c54 | — | teak h10 |
| 02_chair_detail | 3250 K | +0.00 | +45 | h13 #7b4a3c | h169 #115b4d | h177 #083634 | h164 #0a8162 | — | teak h13 |
| 03_dining_storage | 5000 K | +0.00 | +97 | h21 #803a15 | — | — | h163 #1c5948 | — | PASS |
| 04_dining_wide | 3500 K | +0.00 | +56 | h23 #90674e | h162 #1c5544 | h169 #034539 | h179 #095f5d | — | teal wall h162, emerald h179 |
| 05_wide_living_to_dining | 3250 K | +0.00 | +45 | h14 #613527 | h171 #0c3d36 | h176 #044642 | h162 #177c5d | — | PASS |
| 06_family | 3800 K | +0.00 | +66 | h20 #874727 | — | — | h163 #015f44 | — | PASS |
| 06_bedroom1 | 3000 K | +0.00 | +43 | h15 #663d2f | — | — | — | h48 #6f6951 | sage h48 |
| 06_bedroom1_window | 3000 K | +0.00 | +44 | h16 #64392a | — | — | — | — | PASS |
| 06_bedroom3 | 3000 K | +0.00 | +42 | h16 #7c5040 | — | — | — | — | PASS |
| 06_powder | 3250 K | +0.00 | +8 (frame: no plaster in view) | — | — | — | — | — | PASS |
| 04c_dining_all_seats | 3250 K | +0.00 | +47 | h18 #a56f58 | h167 #1a5a4c | h173 #004b42 | h161 #137355 | — | PASS |
| 07_pendant_living | 3250 K | +0.00 | +46 | h16 #663726 | h169 #0e332c | — | — | — | PASS |
| 07_pendant_bedroom1 | 3000 K | +0.00 | +31 | — | — | — | — | — | PASS |
| 07_pendant_bedroom2 | 3000 K | +0.00 | +24 | h15 #734333 | — | — | — | — | PASS |
| 07_pendant_bedroom3 | 3000 K | +0.00 | +29 | — | — | — | — | — | PASS |
| 06_west_balcony | 5000 K | +0.50 | -27 | h0 #644b4b | — | — | — | — | plaster R-B -27, teak h0 |
| 06_west_balcony_chairs | 5000 K | +0.50 | -12 | h8 #563a36 | — | — | — | — | plaster R-B -12, teak h8 |
| 06_master_headboard | 3250 K | +0.00 | +45 | h16 #a8928a | — | — | — | — | PASS |
| 06_master_balcony | 5000 K | +0.00 | +9 | h17 #522c1d | — | — | — | — | PASS |
| 04b_dining_chair_detail | 5000 K | +0.00 | — (studio) | — | — | — | — | — | studio sweep #75706A reads #7d7b7c |

### Ladder trail (step: failures)

- 01_living_chairs: 3000:teak h5,emerald h167; 3250:teak h10; 3500:teal wall h160; 3800:teal wall h150,teal boucle h164,emerald h146; 4200:teal wall h137,teal boucle h156,emerald h124; 5000:teal wall h110,teal boucle h138,emerald h86
- 02_chair_detail: 3000:teak h8,emerald h170; 3250:teak h13; 3500:teak h14,teal wall h160; 3800:teal wall h152,teal boucle h161; 4200:teal wall h137,teal boucle h154,emerald h146; 5000:teal wall h112,teal boucle h128,emerald h127
- 03_dining_storage: 3000:emerald h190; 3250:emerald h186; 3500:emerald h184; 3800:emerald h179; 4200:emerald h174; 5000:ok
- 04_dining_wide: 3000:emerald h188; 3250:emerald h183; 3500:teal wall h162,emerald h179; 3800:teal wall h154,teal boucle h164,emerald h176; 4200:teal wall h142,teal boucle h154,emerald h168; 5000:teal wall h118,teal boucle h139
- 05_wide_living_to_dining: 3000:teak h12,emerald h168; 3250:ok; 3500:teal wall h164; 3800:teal wall h156,teal boucle h164; 4200:teal wall h143,teal boucle h155,emerald h144; 5000:teal wall h117,teal boucle h136,emerald h109
- 06_family: 3000:emerald h174; 3250:emerald h169; 3500:emerald h167; 3800:ok; 4200:ok; 5000:emerald h143
- 06_bedroom1: 3000:sage h48; 3250:sage h44; 3500:sage h42; 3800:sage h40; 4200:sage h39; 5000:sage h38
- 06_bedroom1_window: 3000:ok; 3250:ok; 3500:ok; 3800:ok; 4200:ok; 5000:ok
- 06_bedroom3: 3000:ok; 3250:ok; 3500:ok; 3800:ok; 4200:ok; 5000:ok
- 06_powder: 3000:plaster R-B -6; 3250:ok; 3500:ok; 3800:ok; 4200:ok; 5000:ok
- 04c_dining_all_seats: 3000:emerald h167; 3250:ok; 3500:teal wall h159; 3800:teal wall h149,teal boucle h164; 4200:teal wall h135,teal boucle h158,emerald h147; 5000:teal wall h107,teal boucle h144,emerald h115
- 07_pendant_living: 3000:teak h14; 3250:ok; 3500:teal wall h162; 3800:teal wall h149; 4200:teal wall h135; 5000:teal wall h109
- 07_pendant_bedroom1: 3000:ok; 3250:ok; 3500:ok; 3800:ok; 4200:ok; 5000:ok
- 07_pendant_bedroom2: 3000:ok; 3250:ok; 3500:ok; 3800:ok; 4200:ok; 5000:ok
- 07_pendant_bedroom3: 3000:ok; 3250:ok; 3500:ok; 3800:ok; 4200:ok; 5000:ok
- 06_west_balcony: 3000:plaster R-B -105; 3250:plaster R-B -87; 3500:plaster R-B -73; 3800:plaster R-B -60; 4200:plaster R-B -49,teak h-33; 5000:plaster R-B -27,teak h0
- 06_west_balcony_chairs: 3000:plaster R-B -81; 3250:plaster R-B -66; 3500:plaster R-B -54; 3800:plaster R-B -43,teak h-30; 4200:plaster R-B -33,teak h-11; 5000:plaster R-B -12,teak h8
- 06_master_headboard: 3000:teak h0; 3250:ok; 3500:ok; 3800:ok; 4200:ok; 5000:ok
- 06_master_balcony: 3000:plaster R-B -64,teak h-14; 3250:plaster R-B -49,teak h-2; 3500:plaster R-B -37,teak h6; 3800:plaster R-B -24,teak h11; 4200:plaster R-B -11,teak h14; 5000:ok


### Views with no passing step (smallest-miss pick), and why

- **06_west_balcony, 06_west_balcony_chairs** (5000 K, +0.5 EV): an open-sky shade view.
  - The "plaster" is the exterior parapet under blue sky. It reads −27 / −12 even at the top step (−105 / −81 at 3000 K).
  - The teak chairs (#7A4F2C, true) read h0–h8, mauve, under sky fill.
  - 5000 K is the closest step. No camera WB on the ladder can warm a sky-lit exterior further.
- **06_bedroom1** (3000 K): the sage linen headboard (#9CAF94, h105, true) reads h38–48 at every step. It sits between two 2700 K bedside lamps against amber wallpaper. Plaster and teak pass at 3000 K.
- **01_living_chairs, 02_chair_detail** (3250 K): lit teak is h10 / h13 at 3250 K. 3500 K raises teak but pushes the peacock-teal wall to h160, so 3250 K has the smallest total miss.
- **04_dining_wide** (3500 K): no step keeps both the teal wall (≥ h165 needs ≤ 3250 K) and the emerald sofa (≤ h165 needs ≥ 4200 K) in band. 3500 K misses least (teal wall h162, emerald h179).

## Object: target albedo → sampled render hex (at the picked WB)

The sampler casts rays from the preview camera to faces carrying the material, keeping visible hits on that object. Each value is the median of the 70–95th luminance percentile. 04b is sampled by hand from fixed pixel boxes (50–90th percentile).

| view | camera WB | object / material | target albedo | sampled render (lit median) | visible samples |
|---|---|---|---|---|---|
| 04_dining_wide | 3500 K | dining chair frame (walnut) | #64402A | #5f3d32 | 285 |
| 04_dining_wide | 3500 K | dining seat rust boucle | #9E3B1E | #70261b | 322 |
| 04_dining_wide | 3500 K | dining seat teal boucle | #0B6670 | #074139 | 451 |
| 04_dining_wide | 3500 K | dining seat mustard boucle | #C9961C | #a46c35 | 154 |
| 04_dining_wide | 3500 K | dining rug field (flatweave) | #D9CCB4 | #a68c78 | 123 |
| 04c_dining_all_seats | 3250 K | Dining – Console #41 (old teak) | #7A4F2C | #89675d | 133 |
| 01_living_chairs | 3250 K | lounge chair velvet (petrol) | #0B3550 | #18384a | 555 |
| 01_living_chairs | 3250 K | lounge piping (rust velvet) | #A3401F | #682c2a | 121 |
| 06_west_balcony_chairs | 5000 K | balcony chair old teak | #7A4F2C | #563d3a | 208 |
| 06_west_balcony_chairs | 5000 K | balcony pad mustard canvas | #C9961C | #86601c | 234 |
| 06_bedroom1_window | 3000 K | West Balcony chairs via B1 slider (old teak) | #7A4F2C | #4b4054 | 50 |
| 06_bedroom1 | 3000 K | B1 armchair #84 back cushion (boucle) | #EDE4D3 | #8a7371 | 39 |
| 06_bedroom1 | 3000 K | B1 headboard (sage linen) | #9CAF94 | #69644f | 77 |
| 06_bedroom3 | 3000 K | B3 headboard (terracotta linen) | #B4622D | #95523f | 81 |
| 06_powder | 3250 K | powder pot (unglazed terracotta) | #B5603A | #8a4a3e | 105 |
| 03_dining_storage | 5000 K | family console #127 reeded teak | #64402A | #793a18 | 3781 |
| 07_pendant_living | 3250 K | pendant canopy + stem (Antique brass) | #9A7A3C | #8d5c41 | 742 |
| 07_pendant_bedroom1 | 3000 K | B1 drum shade (khadi paper) | #F3EAD8 | #fbf8f1 | 117 |
| 07_pendant_bedroom3 | 3000 K | B3 lantern (khadi paper) | #F3EAD8 | #fdfcf8 | 144 |
| 06_master_headboard | 3250 K | headboard inset block print (ground) | #E8DCC4 | #886958 | 48 |
| 04b_dining_chair_detail | 5000 K | dining chair front leg (walnut) | #64402A | #926b59 | box |
| 04b_dining_chair_detail | 5000 K | dining chair side rail (walnut) | #64402A | #89624f | box |
| 04b_dining_chair_detail | 5000 K | dining seat rust bouclé (chair N) | #9E3B1E | #ba6450 | box |
| 04b_dining_chair_detail | 5000 K | studio sweep (reference grey) | #75706A | #7d7b7c | box |
