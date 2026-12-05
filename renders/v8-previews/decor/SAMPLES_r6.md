# decor r6: touched-shot previews (module 530be49, md5 889f83f1)

These six JPGs are re-rendered from build v8_r6 (v5 -> v8_diningwall -> v8_decor @530be49, strict): bed1_lamp, deck_ground, deck_hurricane, deck_wide, foyer_console_close, wbal_cluster_south.
The other 22 previews in this folder are from r5 (@4fb3326 / build r5c; see SAMPLES.md). They do not show any r6 change except the old-teak re-author: foyer_console and deck_cushion show r5 teak. WB / EV per camera are unchanged (wb_per_shot.json).

| WB K | shot | claim | target | render median | lit | lit R-B | n |
|---|---|---|---|---|---|---|---|
| 5000 | wbal_cluster_south | bark mulch r6, pixel box on the visible band (wall shadow) | ~#6e4c33, R-B >= +15 | #18110f | #241b17 | +13 | 110x160 px |
| 5000 | wbal_cluster_south | bark mulch r6, face sampler (the band is now almost fully planted over) | ~#6e4c33 | #171111 | #171111 | +6 | 1 |
| 5000 | deck_wide | bark mulch r6, face sampler | ~#6e4c33 | #1d1410 | #201614 | +12 | 2 |
| 5000 | deck_ground | bark mulch r6, face sampler | ~#6e4c33 | #231917 | #27221f | +8 | 7 |
| 5000 | deck_ground | returned decking | PBR Floor deck | #524541 | #574f4d | | 21 |
| 5000 | foyer_console_close | jharokha old teak (re-authored) | #6b4428-#8a5a30, ~#7a4e2c | #4d3323 | #8b654c | | 174 |
| 3500 | bed1_lamp | B1 lamp turned old teak (re-authored) | #6b4428-#8a5a30 | #5a3b2d | #67483f | | 601 |
| 5000 | deck_hurricane | hurricane brass | #8a6a35-#a8853f | #563e23 | #7a5f39 | | 529 |
| 5000 | deck_hurricane | chimney clear glass, IOR 1.5 (the candle is visible through it) | transmission 1 | #645145 | #887673 | | 601 |

The B1 lamp shade is now a plain tapered drum (the 'khadi pleat' claim row has n=0 because that material no longer exists). Mulch: it reads warm brown in the image, not violet or charcoal, but where it shows it is in shade, and lit R-B is +13, just under +15.
