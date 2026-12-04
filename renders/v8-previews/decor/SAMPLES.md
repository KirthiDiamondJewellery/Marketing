# decor r4: sample table (build v8_r4_final, module md5 13adf22f)

Every image renders from ONE build. The render hex is the median of visible faces of that material, and "lit" is the median of the brightest quartile of those samples.

| WB K | EV | shot | object/claim | target albedo | render hex (median) | lit | n |
|---|---|---|---|---|---|---|---|
| 3250 | +0.25 | family_monstera_close | monstera leaf deep matte green | #2f4a2a-#3f5e33 | #284a45 | #3c5c5a | 493 |
| 5000 | +0.0 | family_monstera | monstera pot aged terracotta | #9c5a3c | #65402e | #6f4c37 | 435 |
| 5000 | +0.5 | wbal_cluster_north | strelitzia leaf | #24452e-#33583a | #0e201c | #1d302c | 601 |
| 5000 | +0.5 | wbal_cluster_north | jade pads | #2f5530-#4a6e38 | #152c22 | #2a463b | 295 |
| 5000 | +0.5 | wbal_cluster_north | ZZ leaflets | #1b361c-#2a4c25 | #12261e | #233735 | 601 |
| 5000 | +0.0 | deck_succulents_a | euphorbia stems | #2b5a2e + #9cc27a chevrons | #447448 | #56835a | 601 |
| 5000 | +0.0 | deck_succulents_a | euphorbia pot satin glaze | #243a7a->#8a6a3a | #765f50 | #9a7d58 | 569 |
| 5000 | +0.0 | bed3_rubber | rubber leaves green->oxblood | #22381f / #4a1c1e | #342622 | #4d423f | 601 |
| 5000 | +0.25 | wbal_cluster_south | W. balcony bed bark mulch | #22160d-#5c4532 | #2c2626 | #443735 | 60 |
| 5000 | +0.25 | deck_wide | deck bed bark mulch | #22160d-#5c4532 | #2d2a2d | #352f38 | 55 |
| 5000 | +0.5 | foyer_console_close | jharokha old teak | #6b4423-#8a5a30 | #3d2a1e | #805b47 | 174 |
| 5000 | +0.25 | family_stool | bajot old teak | #6b4423-#8a5a30 | #3a241d | #4f3228 | 437 |
| 5000 | +0.25 | family_bowl | lota antique brass | #634b2a-#97773f | #3e2314 | #6c4726 | 601 |
| 5000 | +0.25 | family_bowl | book page block | #eee5d2 | #704f5f | #8b7975 | 66 |
| 5000 | +0.0 | bed2_bolster | B2 lamp matte ochre glaze | #b97a24 | #85491d | #bd8e54 | 601 |
| 5000 | +0.0 | bed3_desk_lamp | B3 desk lamp indigo glaze | #243a7a | #29212f | #3e363d | pixel box 70x100 |
| 5000 | +0.0 | bed3_desk_lamp | B3 desk lamp khadi drum (lit) | #ece3cf | #d1ac6f | #fae5ba | 601 |
| 5000 | +0.0 | bed1_lamp | B1 lamp turned old teak | #6b4423-#8a5a30 | #5a331a | #6b4429 | 601 |
| 5000 | +0.0 | bed1_lamp | B1 lamp khadi pleat (lit) | #ece3cf | #ccb085 | #f5e0b5 | 601 |
| 5000 | +0.25 | foyer_palm | dracaena planter antique brass | #634b2a-#97773f | #3e2612 | #65492d | 601 |
| 5000 | +0.0 | dining_table_close | pomegranate skin maroon->ochre | #5e1018-#b9772f | #653118 | #8a5b3d | 173 |
| 5000 | +0.25 | deck_hurricane | hurricane lamp aged brass | #634b2a-#97773f | #513620 | #6e5131 | 461 |
| 5000 | +0.0 | deck_diya | thali antique brass | #634b2a-#97773f | #6f4f34 | #926e49 | 601 |
| 5000 | +0.25 | deck_areca | river stones grey-brown | #5e5548-#8f8574 | #4e4d4e | #59585a | 487 |
| 5000 | +0.0 | family_lamp | family lamp tapered mustard linen | #d49a2a | #cc803f | #efc46e | 601 |

## Per-camera WB (neutral test from ed642d2, teal rule from 5ca94fa, lamp ladder from 6b23080)

| shot | WB K | EV | R-B@3500 (8-bit) | R-B@5000 | teal share | rule |
|---|---|---|---|---|---|---|
| bed1_lamp | 5000 | +0.0 | -42 | 3 | 0.0 | neutral |
| bed2_bolster | 5000 | +0.0 | -10 | 31 | 0.0 | neutral |
| bed3_cushions | 5000 | +0.25 | -14 | 22 | 0.32 | teal paisley wall: hue 167 at 5000 K (in 165-185), 191 at 3500 K (out) -> 5000 K |
| bed3_desk_lamp | 5000 | +0.0 | 20 | 42 | 0.0 | lamp ladder 6b23080: neutral R-B < +4 at 3000/3250/3500 K -> 5000 K |
| bed3_rubber | 5000 | +0.0 | -25 | 16 | 0.002 | neutral |
| deck_areca | 5000 | +0.25 | -30 | 10 | 0.036 | neutral |
| deck_cushion | 5000 | +0.0 | -24 | 17 | 0.02 | neutral |
| deck_diya | 5000 | +0.0 | -24 | 18 | 0.0 | neutral |
| deck_ground | 5000 | +0.5 | -42 | 2 | 0.053 | neutral |
| deck_hurricane | 5000 | +0.25 | -24 | 17 | 0.019 | neutral |
| deck_succulents_a | 5000 | +0.0 | -26 | 16 | 0.032 | neutral |
| deck_succulents_b | 5000 | +0.5 | -41 | 0 | 0.16 | neutral (teal_frac 0.16 = dark foliage/mulch false positive, no teal wall in view) |
| deck_wide | 5000 | +0.25 | -45 | -13 | 0.03 | neutral |
| dining_console | 3500 | +0.25 | -17 | 12 | 0.609 | teal wall: hue 184 at 3500 K (in), 152 at 5000 K (green) -> 3500 K |
| dining_table | 5000 | +0.0 | -27 | 17 | 0.131 | neutral |
| dining_table_close | 5000 | +0.0 | -25 | 16 | 0.087 | neutral |
| family_bowl | 5000 | +0.25 | -22 | 22 | 0.011 | neutral |
| family_lamp | 5000 | +0.0 | -15 | 18 | 0.047 | neutral |
| family_monstera | 5000 | +0.0 | -9 | 24 | 0.103 | neutral |
| family_monstera_close | 3250 | +0.25 | -18 | 26 | 0.378 | teal wall: hue 163 at 3500 K (just out), 174 at 3250 K (in) -> 3250 K |
| family_stool | 5000 | +0.25 | -30 | 16 | 0.001 | neutral |
| foyer_console | 5000 | +0.5 | -12 | 20 | 0.299 | teal wall: hue 172 at 5000 K (in 165-185), 193 at 3500 K (out) -> 5000 K |
| foyer_console_close | 5000 | +0.5 | -14 | 18 | 0.266 | teal wall: hue 171 at 5000 K (in 165-185), 194 at 3500 K (out) -> 5000 K |
| foyer_palm | 5000 | +0.25 | -24 | 15 | 0.062 | neutral |
| living_books | 5000 | +0.0 | -23 | 15 | 0.055 | neutral |
| living_lamp | 5000 | +0.0 | -19 | 20 | 0.002 | neutral |
| master_balcony | 5000 | +0.0 | -31 | 15 | 0.018 | neutral |
| master_lamps | 5000 | +0.0 | -11 | 20 | 0.001 | neutral |
| master_snake | 5000 | +0.0 | -29 | 17 | 0.001 | neutral |
| walkin_box | 5000 | +0.25 | -12 | 23 | 0.0 | neutral |
| wbal_areca | 5000 | +0.25 | -25 | 17 | 0.026 | neutral |
| wbal_cluster_north | 5000 | +0.5 | -28 | 18 | 0.13 | neutral |
| wbal_cluster_south | 5000 | +0.25 | -30 | 16 | 0.043 | neutral |
| wbal_row | 5000 | +0.25 | -32 | 14 | 0.033 | neutral |
