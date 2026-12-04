# decor r5: sample table

Build: v5 -> v8_diningwall (helper P @a242fa4) -> v8_decor @4fb3326 (md5 48bd54dc, strict). Previews are raw EXR renders graded per camera (WB and EV are view transforms).
28 shots. 6 of them (dining_console, dining_table, foyer_console_close, foyer_palm, wbal_areca, wbal_row) were rendered from the identical build before the family-ownership guard. A ray-cast proves that none of the 37 objects the guard changed is visible in them; the rest come from the guarded build r5c.
Dropped (they now show only v8_family-owned objects): family_monstera, family_monstera_close, family_bowl, family_stool, family_lamp. CUT in r5: strelitzia, B3 rubber plant, euphorbia, river stones.
"lit" = the median of the brightest quartile of the visible samples. lit R-B = R minus B of the lit hex, in 8-bit.

| WB K | EV | shot | claim | target albedo | render (median) | lit | lit R-B | n |
|---|---|---|---|---|---|---|---|---|
| 5000 | +0.5 | wbal_cluster_north | jade pads | #2f5530-#4a6e38 | #162d24 | #2c473d | -17 | 295 |
| 5000 | +0.5 | wbal_cluster_north | ZZ leaflets | #1b361c-#2a4c25 | #192d28 | #283d3d | -21 | 601 |
| 5000 | +0.25 | wbal_cluster_south | W. balcony band bark mulch (R-B >= +15) | #2a1a0f-#6b4a30, base #4a3322 | #2b2220 | #372c2a | 13 | 11 |
| 5000 | +0.25 | wbal_row | W. balcony band bark mulch (R-B >= +15) | #2a1a0f-#6b4a30, base #4a3322 | #2a2222 | #3a2f2d | 13 | 17 |
| 5000 | +0.25 | deck_wide | deck band bark mulch (R-B >= +15) | #2a1a0f-#6b4a30, base #4a3322 | #21191a | #261b19 | 13 | 2 |
| 5000 | +0.25 | deck_ground | deck band bark mulch (R-B >= +15) | #2a1a0f-#6b4a30, base #4a3322 | #201a1c | #262022 | 4 | 4 |
| 5000 | +0.25 | deck_ground | returned decking (matches deck boards) | PBR Floor deck | #4a413f | #594845 | 20 | 21 |
| 5000 | +0.5 | foyer_console_close | jharokha old teak (all parts) | #6b4423-#8a5a30 | #3a281c | #765948 | 46 | 174 |
| 5000 | +0.5 | foyer_console | jharokha old teak (all parts) | #6b4423-#8a5a30 | #483022 | #7a5d4a | 48 | 601 |
| 5000 | +0.25 | foyer_palm | dracaena planter antique brass (outside band #a88a55-#c2a46e) | #8a6a35-#a8853f | #4b2c14 | #725233 | 63 | 601 |
| 5000 | +0.25 | deck_hurricane | hurricane lamp aged brass (outside band #a88a55-#c2a46e) | #8a6a35-#a8853f | #563f23 | #7a5f39 | 65 | 529 |
| 5000 | +0.25 | deck_hurricane | hurricane chimney clear glass (sees the candle) | transmission 1, #f4efe4 tint | #625043 | #867673 | 19 | 601 |
| 5000 | +0.0 | deck_diya | thali antique brass (outside band #a88a55-#c2a46e) | #8a6a35-#a8853f | #795734 | #9f723d | 98 | 601 |
| 3250 | +0.0 | bed2_bolster | B2 lamp matte ochre glaze | #b97a24 | #7a4e36 | #b4937c | 56 | 601 |
| 4200 | +0.0 | bed3_desk_lamp | B3 desk lamp indigo glaze | #243a7a | #3f3539 | #625350 | 18 | 547 |
| 4200 | +0.0 | bed3_desk_lamp | B3 desk lamp khadi drum (lit) | #ece3cf | #cdad7f | #f8e7c8 | 48 | 601 |
| 3500 | +0.0 | bed1_lamp | B1 lamp turned old teak | #6b4423-#8a5a30 | #4a3227 | #5b4339 | 34 | 601 |
| 3500 | +0.0 | bed1_lamp | B1 lamp khadi pleat (lit) | #ece3cf | #c4b5a2 | #f1e3d2 | 31 | 601 |
| 4200 | +0.25 | dining_table_close | pomegranate skin maroon->ochre | #5e1018-#b9772f | #451e11 | #663c2c | 58 | 176 |

## Per-camera WB (ladder 3000/3250/3500/3800/4200/5000; STYLE c3ca23e, 5db0a49, ee9ea2a, cea2fe1)

Rule: the lowest step where lit plaster R-B >= +4, teal is h165-185 (checked only where the teal share is above 2%), lit teak is >= h14 and the emerald sofa is h148-165. If no step passes, the smallest total miss. EV is added only at 4200/5000.

| shot | WB K | EV | plaster R-B | teal h | teak h | sofa h | rule / notes |
|---|---|---|---|---|---|---|---|
| bed1_lamp | 3500 | +0.0 | 4.0 | None | 14 | None | lowest step passing plaster R-B, teal, teak, sofa |
| bed2_bolster | 3250 | +0.0 | 12.0 | None | 17 | None | lowest step passing plaster R-B, teal, teak, sofa |
| bed3_cushions | 3800 | +0.0 | 40.0 | 184 | 17 | None | lowest step passing plaster R-B, teal, teak, sofa |
| bed3_desk_lamp | 4200 | +0.0 | 49.0 | None | 17 | None | lowest step passing plaster R-B, teal, teak, sofa |
| deck_areca | 5000 | +0.25 | 16.0 | None | 20 | None | lowest step passing plaster R-B, teal, teak, sofa; teal check off: teal share 0.8% (< 2%: wall shadow / glass, no teal wall) |
| deck_cushion | 5000 | +0.0 | 18.0 | None | 23 | 18 | lowest step passing plaster R-B, teal, teak, sofa; family sofa renders tan (h18 at 5000 K) at every step: not emerald, other package, check not satisfiable; family sofa through the glass, <1% of frame (other package) |
| deck_diya | 5000 | +0.0 | 17.0 | None | None | None | lowest step passing plaster R-B, teal, teak, sofa |
| deck_ground | 5000 | +0.25 | 7.0 | None | None | None | lowest step passing plaster R-B, teal, teak, sofa |
| deck_hurricane | 5000 | +0.25 | 19.0 | None | 23 | None | lowest step passing plaster R-B, teal, teak, sofa |
| deck_succulents_a | 5000 | +0.0 | 19.0 | None | None | None | lowest step passing plaster R-B, teal, teak, sofa |
| deck_succulents_b | 5000 | +0.5 | 5.0 | None | None | None | lowest step passing plaster R-B, teal, teak, sofa; teal check off: teal share 0.5% (< 2%: wall shadow / glass, no teal wall) |
| deck_wide | 5000 | +0.25 | 8.0 | None | 18 | None | lowest step passing plaster R-B, teal, teak, sofa |
| dining_console | 4200 | +0.5 | None | 184 | 23 | None | lowest step passing plaster R-B, teal, teak, sofa; ; rendered from the pre-guard build (no changed object visible) |
| dining_table | 5000 | +0.25 | 20.0 | 173 | 26 | None | lowest step passing plaster R-B, teal, teak, sofa; ; rendered from the pre-guard build (no changed object visible) |
| dining_table_close | 4200 | +0.25 | 15.0 | 177 | 21 | 16 | lowest step passing plaster R-B, teal, teak, sofa; family sofa renders tan (h16 at 4200 K) at every step: not emerald, other package, check not satisfiable; family sofa sliver <1% (other package) |
| foyer_console | 5000 | +0.5 | 30.0 | 172 | 23 | None | lowest step passing plaster R-B, teal, teak, sofa; ; family sofa sliver <1% (other package) |
| foyer_console_close | 5000 | +0.5 | 25.5 | 171 | 23 | None | lowest step passing plaster R-B, teal, teak, sofa; ; rendered from the pre-guard build (no changed object visible) |
| foyer_palm | 5000 | +0.25 | 9.5 | 167 | 19 | None | lowest step passing plaster R-B, teal, teak, sofa; ; rendered from the pre-guard build (no changed object visible) |
| living_books | 4200 | +0.0 | 5.0 | None | 19 | None | lowest step passing plaster R-B, teal, teak, sofa; ; family sofa sliver <1% (other package) |
| living_lamp | 5000 | +0.0 | 8.0 | None | 20 | None | lowest step passing plaster R-B, teal, teak, sofa |
| master_balcony | 5000 | +0.0 | 8.0 | None | None | None | lowest step passing plaster R-B, teal, teak, sofa |
| master_lamps | 3500 | +0.0 | 55.0 | None | 15 | None | lowest step passing plaster R-B, teal, teak, sofa |
| master_snake | 3800 | +0.0 | 45.0 | None | 14 | None | lowest step passing plaster R-B, teal, teak, sofa |
| walkin_box | 3500 | +0.0 | 69.0 | None | 15 | None | lowest step passing plaster R-B, teal, teak, sofa |
| wbal_areca | 5000 | +0.25 | 7.0 | None | None | None | lowest step passing plaster R-B, teal, teak, sofa; ; rendered from the pre-guard build (no changed object visible) |
| wbal_cluster_north | 5000 | +0.5 | -2.0 | None | None | None | no step passes all checks: smallest total miss (6.0); teal check off: teal share 0.6% (< 2%: wall shadow / glass, no teal wall) |
| wbal_cluster_south | 5000 | +0.25 | 4.0 | None | None | None | lowest step passing plaster R-B, teal, teak, sofa; teal check off: teal share 0.3% (< 2%: wall shadow / glass, no teal wall) |
| wbal_row | 5000 | +0.25 | -7.0 | None | None | None | no step passes all checks: smallest total miss (11.0); teal check off: teal share 0.3% (< 2%: wall shadow / glass, no teal wall); rendered from the pre-guard build (no changed object visible) |
