# Integration colour changes: target albedo -> sampled render (median sRGB of the pixels showing that material, 3500 K grade)

Sampled = median of the LIT half of the pixels showing that material (ray-cast grid). Teal limewash must sit at hue 165-185.

| material | target | sampled render | hue | view | camera WB (rule) | pixels |
|---|---|---|---|---|---|---|
| v8_nursery old teak | #7a4f2c | #91614e | 17.0 | 01_bedroom_1.jpg | 3800 K +0.00 EV (lowest warm step) | 40 |
| Door teak | #7a4f2c | #986d58 | 19.7 | 01_bedroom_1.jpg | 3800 K +0.00 EV (lowest warm step) | 632 |
| Brass door hardware | #a88a55-#c2a46e (lit) | #c79d6d | 32.0 | 01_bedroom_1.jpg | 3800 K +0.00 EV (lowest warm step) | 6 |
| V7 deck old teak | #7a4f2c | #9b5f3d | 21.7 | 02_deck_terrace_garden.jpg | 3800 K +0.00 EV (lowest warm step) | 836 |
| Antique brass | #a88a55-#c2a46e (lit) | #a19477 FLAG off-range | 41.4 | 02_deck_terrace_garden.jpg | 3800 K +0.00 EV (lowest warm step) | 42 |
| Brass door hardware | #a88a55-#c2a46e (lit) | #593621 FLAG dark bronze | 22.5 | 02_deck_terrace_garden.jpg | 3800 K +0.00 EV (lowest warm step) | 22 |
| Decor brass aged | #ad8649 | #6b5a52 | 19.2 | 02_deck_terrace_garden.jpg | 3800 K +0.00 EV (lowest warm step) | 5 |
| Antique brass | #a88a55-#c2a46e (lit) | #653e29 FLAG dark bronze | 21.0 | 03_dining.jpg | 3500 K +0.00 EV (lowest warm step (stepped up for hero hues: teal / teak / emerald / sage)) | 48 |
| Decor brass aged | #ad8649 | #a06a3c | 27.6 | 03_dining.jpg | 3500 K +0.00 EV (lowest warm step (stepped up for hero hues: teal / teak / emerald / sage)) | 7 |
| Beam spot brass patina | #a88a55-#c2a46e (lit) | #6c391e FLAG copper / red | 20.8 | 03_dining.jpg | 3500 K +0.00 EV (lowest warm step (stepped up for hero hues: teal / teak / emerald / sage)) | 4 |
| soft_brass | #a88a55-#c2a46e (lit) | #52291b FLAG copper / red | 15.3 | 03_dining.jpg | 3500 K +0.00 EV (lowest warm step (stepped up for hero hues: teal / teak / emerald / sage)) | 7 |
| Door teak | #7a4f2c | #4f281b | 15.0 | 03_dining.jpg | 3500 K +0.00 EV (lowest warm step (stepped up for hero hues: teal / teak / emerald / sage)) | 62 |
| v8_family weathered teak Z | #7a4f2c | #341b13 | 14.5 | 03_dining.jpg | 3500 K +0.00 EV (lowest warm step (stepped up for hero hues: teal / teak / emerald / sage)) | 12 |
| V7 deck old teak | #7a4f2c | #a5674c | 18.2 | 03_dining.jpg | 3500 K +0.00 EV (lowest warm step (stepped up for hero hues: teal / teak / emerald / sage)) | 32 |
| v8_skirting teak | #7a4f2c (dining skirting) | #1f0d08 | 13.0 | 03_dining.jpg | 3500 K +0.00 EV (lowest warm step (stepped up for hero hues: teal / teak / emerald / sage)) | 3 |
| v8_cane old teak oiled satin | #7a4f2c | #9a6248 | 19.0 | 03_dining.jpg | 3500 K +0.00 EV (lowest warm step (stepped up for hero hues: teal / teak / emerald / sage)) | 118 |
| Decor brass aged | #ad8649 | #72401f | 23.9 | 04_family_lounge.jpg | 5000 K +0.50 EV (no step warm -> top step) | 29 |
| Beam spot brass patina | #a88a55-#c2a46e (lit) | #945a2e FLAG copper / red | 25.9 | 04_family_lounge.jpg | 5000 K +0.50 EV (no step warm -> top step) | 5 |
| Antique brass | #a88a55-#c2a46e (lit) | #936a39 FLAG copper / red | 32.7 | 04_family_lounge.jpg | 5000 K +0.50 EV (no step warm -> top step) | 46 |
| v8_diningwall old teak | #7a4f2c | #804421 | 22.1 | 04_family_lounge.jpg | 5000 K +0.50 EV (no step warm -> top step) | 136 |
| Door teak | #7a4f2c | #b88456 | 28.2 | 04_family_lounge.jpg | 5000 K +0.50 EV (no step warm -> top step) | 17 |
| v8_cane old teak oiled satin | #7a4f2c | #ab713f | 27.8 | 04_family_lounge.jpg | 5000 K +0.50 EV (no step warm -> top step) | 44 |
| Decor brass aged | #ad8649 | #5c3822 | 22.8 | 09_family_lounge.jpg | 3800 K +0.00 EV (no step warm (tinted plaster) -> highest step with every hero hue in range) | 29 |
| Beam spot brass patina | #a88a55-#c2a46e (lit) | #9e5e3a FLAG copper / red | 21.6 | 09_family_lounge.jpg | 3800 K +0.00 EV (no step warm (tinted plaster) -> highest step with every hero hue in range) | 5 |
| Antique brass | #a88a55-#c2a46e (lit) | #7e583a FLAG dark bronze | 26.5 | 09_family_lounge.jpg | 3800 K +0.00 EV (no step warm (tinted plaster) -> highest step with every hero hue in range) | 46 |
| v8_diningwall old teak | #7a4f2c | #6b3b25 | 18.9 | 09_family_lounge.jpg | 3800 K +0.00 EV (no step warm (tinted plaster) -> highest step with every hero hue in range) | 136 |
| Door teak | #7a4f2c | #a4765d | 21.1 | 09_family_lounge.jpg | 3800 K +0.00 EV (no step warm (tinted plaster) -> highest step with every hero hue in range) | 17 |
| v8_cane old teak oiled satin | #7a4f2c | #946645 | 25.1 | 09_family_lounge.jpg | 3800 K +0.00 EV (no step warm (tinted plaster) -> highest step with every hero hue in range) | 44 |
| Antique brass | #a88a55-#c2a46e (lit) | #75523c FLAG dark bronze | 23.2 | 11_kitchen.jpg | 3000 K +0.00 EV (sage kitchen fixed 3000 K (lit sage h68.6: ok)) | 71 |
| Kitchen v7 old teak | #7a4f2c | #5b3931 | 11.4 | 11_kitchen.jpg | 3000 K +0.00 EV (sage kitchen fixed 3000 K (lit sage h68.6: ok)) | 14 |
| v8_living lamp brass gourd | #a88a55-#c2a46e (lit) | #52312a FLAG dark bronze | 10.5 | 12_living.jpg | 3000 K +0.00 EV (lowest warm step) | 11 |
| Antique brass | #a88a55-#c2a46e (lit) | #603826 FLAG dark bronze | 18.6 | 12_living.jpg | 3000 K +0.00 EV (lowest warm step) | 44 |
| Door teak | #7a4f2c | #713f2e | 15.2 | 12_living.jpg | 3000 K +0.00 EV (lowest warm step) | 96 |
| v8_diningwall old teak | #7a4f2c | #784b3c | 15.0 | 12_living.jpg | 3000 K +0.00 EV (lowest warm step) | 53 |
| v8_lighting antique brass | #a88a55-#c2a46e (lit) | #977c67 FLAG dark bronze | 26.2 | 12_living.jpg | 3000 K +0.00 EV (lowest warm step) | 8 |
| Door teak antique | #7a4f2c | #925847 | 13.6 | 12_living.jpg | 3000 K +0.00 EV (lowest warm step) | 136 |
| Brass door hardware | #a88a55-#c2a46e (lit) | #814c3c FLAG copper / red | 13.9 | 12_living.jpg | 3000 K +0.00 EV (lowest warm step) | 5 |
| v8_decor old teak r5 | #7a4f2c | #81513f | 16.4 | 12_living.jpg | 3000 K +0.00 EV (lowest warm step) | 21 |
| v8_cane old teak oiled satin | #7a4f2c | #936f61 | 16.8 | 12_living.jpg | 3000 K +0.00 EV (lowest warm step) | 28 |
| Kitchen v7 old teak | #7a4f2c | #725653 | 5.8 | 12_living.jpg | 3000 K +0.00 EV (lowest warm step) | 4 |
| v8_skirting teak | #7a4f2c (dining skirting) | #1c1014 | 340.0 | 12_living.jpg | 3000 K +0.00 EV (lowest warm step) | 7 |
| v8_decor Antique brass | #a88a55-#c2a46e (lit) | #56352a FLAG dark bronze | 15.0 | 12_living.jpg | 3000 K +0.00 EV (lowest warm step) | 13 |
| Antique brass | #a88a55-#c2a46e (lit) | #7d5f42 FLAG dark bronze | 29.5 | view_dining_wall.jpg | 3250 K +0.00 EV (lowest warm step (stepped up for hero hues: teal / teak / emerald / sage)) | 50 |
| Beam spot brass patina | #a88a55-#c2a46e (lit) | #8c6956 FLAG dark bronze | 21.1 | view_dining_wall.jpg | 3250 K +0.00 EV (lowest warm step (stepped up for hero hues: teal / teak / emerald / sage)) | 4 |
| Decor brass aged | #ad8649 | #a0775b | 24.3 | view_dining_wall.jpg | 3250 K +0.00 EV (lowest warm step (stepped up for hero hues: teal / teak / emerald / sage)) | 13 |
| v8_diningwall old teak | #7a4f2c | #7f4631 | 16.2 | view_dining_wall.jpg | 3250 K +0.00 EV (lowest warm step (stepped up for hero hues: teal / teak / emerald / sage)) | 327 |
| Door teak | #7a4f2c | #77412c | 16.8 | view_dining_wall.jpg | 3250 K +0.00 EV (lowest warm step (stepped up for hero hues: teal / teak / emerald / sage)) | 175 |
| v8_linen old teak door S | #7a4f2c | #5a2a1c | 13.5 | view_dining_wall.jpg | 3250 K +0.00 EV (lowest warm step (stepped up for hero hues: teal / teak / emerald / sage)) | 20 |
| v8_cane old teak oiled satin | #7a4f2c | #946d5e | 16.7 | view_dining_wall.jpg | 3250 K +0.00 EV (lowest warm step (stepped up for hero hues: teal / teak / emerald / sage)) | 139 |
| V7 old teak | #7a4f2c | #6a4a35 | 23.8 | view_dining_wall.jpg | 3250 K +0.00 EV (lowest warm step (stepped up for hero hues: teal / teak / emerald / sage)) | 4 |
