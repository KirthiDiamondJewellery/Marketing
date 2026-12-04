# v8 beams r4 - samples (ONE final build)

Chain: v5 -> v8_wallfix -> v7_kitchen (helper-x 1d35c10) -> v7_dining_ceiling (helper-k 37443bf) -> v7_main_kitchen (helper-y c88109f).
Renders: tools/v8/render_beams.py (camera list = tools/v7/render_dining.py with 2 logged reframes), 1280x800, 32 spp + OIDN.

## Grade per camera (STYLE RENDER GRADE 5db0a49 + ee9ea2a + 20a7bfd: lowest ladder step with lit plaster R-B >= +4 and lit teak >= h14; sage-kitchen views at 3000 K, kitchen teak >= h12; EV only on 4200/5000)

```
family_up                   WB 4200 K EV +0.25 | plaster R-B +25 | lit teak #4b2a1e h17
wide_family_north           WB 4200 K EV +0.25 | plaster R-B +40 | lit teak #492619 h16 | sage #776c4c h45
wide_dining_to_living       WB 3800 K EV +0.00 | plaster R-B +45 | lit teak #4a2519 h15
wide_living_to_dining       WB 3500 K EV +0.00 | plaster R-B +38 | lit teak #573021 h17 | sage #6f715b h65
living_up                   WB 3800 K EV +0.00 | plaster R-B +37 | lit teak #562f21 h16
family_to_kitchen_arch      WB 3500 K EV +0.00 | plaster R-B +47 | lit teak #4e2a1f h14 | sage #66614b h49
dining_up_NE                WB 3800 K EV +0.00 | plaster R-B +39 | lit teak #522a1b h16 | sage #61604a h57
dining_up_SW                WB 3800 K EV +0.00 | plaster R-B +57 | lit teak #4a2519 h15
junction_arch_from_dining   WB 3800 K EV +0.00 | plaster R-B +49 | lit teak #4c2518 h15 | sage #706549 h43
corner_passage_arch         WB 3800 K EV +0.00 | plaster R-B +7 | lit teak #4b2c22 h15
kitchen_up                  WB 3000 K EV +0.00 | plaster R-B +25 | lit teak #3d231a h15 | sage #656d5d h90
wet_kitchen                 WB 3000 K EV +0.00 | plaster R-B +22 | lit teak #46271a h18 | sage #595b4c h68
junction_arch_from_kitchen  WB 3000 K EV +0.00 | plaster R-B +24 | lit teak #361c16 h11 | sage #767d72 h98
```

Notes: the teal in these frames is the alcove / passage teal, under 4 % of every frame. The sage outside the kitchen views is a sliver seen through the arch. Both are outside the hero-hue gate (see report).
junction_arch_from_kitchen h11 is the whole teak group; the kitchen ceiling members on their own sample #2d1811 h15, and the h11 comes from the dining beams seen through the arch at 3000 K.

## True albedo (emission of Base Color, Standard view, no WB). Clamp #6b4428..#8a5a30, midtone #7a4f2c; kitchen members teak_kitchen=1 (#6f4a24..#855a28)

```
family_up        teak Dining               albedo median #7e562d  (5-95%: #744e2a..#855b2e)
family_up        teak Family Lounge        albedo median #7d522c  (5-95%: #714928..#85582e)
family_up        teak fan blades           albedo median #794f2a  (5-95%: #684423..#80542c)
dining_up_NE     teak Dining               albedo median #7e522c  (5-95%: #724829..#855a2e)
dining_up_NE     teak Kitchen              albedo median #7c5126  (5-95%: #69431f..#835828)
dining_up_NE     teak Living               albedo median #7e512c  (5-95%: #6e4526..#84572e)
living_up        teak Dining               albedo median #7e512c  (5-95%: #724829..#855b2e)
living_up        teak Kitchen              albedo median #7f5527  (5-95%: #6f4920..#855929)
living_up        teak Living               albedo median #7e512c  (5-95%: #744a2a..#84572e)
kitchen_up       teak Dining               albedo median #7d4f2c  (5-95%: #714629..#85572e)
kitchen_up       teak Kitchen              albedo median #7c5226  (5-95%: #67421e..#855d28)
wet_kitchen      teak Wet Kitchen          albedo median #7d5427  (5-95%: #734c24..#855928)
junction_arch_from_kitchen teak Dining               albedo median #7d512c  (5-95%: #5b2d0f..#84592e)
junction_arch_from_kitchen teak Family Lounge        albedo median #7d512c  (5-95%: #724927..#84582e)
junction_arch_from_kitchen teak Kitchen              albedo median #7d5326  (5-95%: #6e4720..#865f29)
junction_arch_from_kitchen teak Living               albedo median #7d512c  (5-95%: #290f02..#84572e)
```

## Lit pixels (brighter half of each group in the final previews); h = hue

```
family_up                    fan Ceiling fan motor                         n=   57 lit-half median #633d22  h25
family_up                    fan fan beam block                            n=   14 lit-half median #452813  h25
family_up                    teak Dining                                   n= 6420 lit-half median #4d2a1e  h15
family_up                    teak Family Lounge                            n= 6862 lit-half median #4a2b1f  h17
family_up                    teak fan blades                               n=  257 lit-half median #41241b  h14
wide_family_north            fan Ceiling fan blade0                        n=   27 lit-half median #3d2419  h18
wide_family_north            fan Ceiling fan blade2                        n=   11 lit-half median #35221c  h14
wide_family_north            fan Ceiling fan downrod                       n=   50 lit-half median #412316  h18
wide_family_north            fan Ceiling fan motor                         n=  228 lit-half median #775139  h23
wide_family_north            fan fan beam block                            n=   61 lit-half median #755942  h27
wide_family_north            teak Dining                                   n=13597 lit-half median #4d291b  h17
wide_family_north            teak Family Lounge                            n= 9587 lit-half median #402116  h16
wide_family_north            teak Kitchen                                  n=  118 lit-half median #402113  h19
wide_family_north            teak fan blades                               n=  538 lit-half median #4e3731  h12
wide_dining_to_living        diffuser Dining                               n=   49 lit-half median #f3e2cd  h33
wide_dining_to_living        teak Dining                                   n=25125 lit-half median #4a2519  h15
wide_dining_to_living        teak Family Lounge                            n= 1648 lit-half median #3e1c12  h14
wide_dining_to_living        teak Living                                   n= 2051 lit-half median #542c1f  h15
wide_dining_to_living        teak fan blades                               n=   10 lit-half median #372322  h3
wide_living_to_dining        teak Dining                                   n=13628 lit-half median #512d20  h16
wide_living_to_dining        teak Kitchen                                  n=  228 lit-half median #2d170f  h16
wide_living_to_dining        teak Living                                   n= 8552 lit-half median #5d3423  h18
living_up                    teak Dining                                   n=10509 lit-half median #512b1e  h15
living_up                    teak Kitchen                                  n=   69 lit-half median #33190c  h20
living_up                    teak Living                                   n= 4433 lit-half median #613629  h14
dining_up_NE                 diffuser Dining                               n=  172 lit-half median #f0e5d1  h39
dining_up_NE                 teak Dining                                   n=13482 lit-half median #522a1b  h16
dining_up_NE                 teak Kitchen                                  n=  753 lit-half median #3a1f10  h21
dining_up_NE                 teak Living                                   n= 1266 lit-half median #5c3121  h16
dining_up_SW                 diffuser Dining                               n=   51 lit-half median #f1e5d2  h37
dining_up_SW                 fan Ceiling fan motor                         n=    9 lit-half median #583a26  h24
dining_up_SW                 teak Dining                                   n=16524 lit-half median #4b2619  h16
dining_up_SW                 teak Family Lounge                            n= 2116 lit-half median #412118  h13
dining_up_SW                 teak fan blades                               n=   19 lit-half median #2d1912  h16
kitchen_up                   teak Dining                                   n=  920 lit-half median #381d19  h8
kitchen_up                   teak Kitchen                                  n= 8963 lit-half median #45271c  h16
family_to_kitchen_arch       teak Dining                                   n=29455 lit-half median #4e2a1f  h14
family_to_kitchen_arch       teak Kitchen                                  n=  515 lit-half median #351c12  h17
corner_passage_arch          teak Dining                                   n=12025 lit-half median #472a20  h15
corner_passage_arch          teak Family Lounge                            n= 5498 lit-half median #53342c  h12
junction_arch_from_dining    diffuser Dining                               n=  664 lit-half median #f0e5d1  h39
junction_arch_from_dining    teak Dining                                   n=22080 lit-half median #4c2618  h16
junction_arch_from_dining    teak Kitchen                                  n= 1053 lit-half median #3c1f11  h20
junction_arch_from_kitchen   fan Ceiling fan motor                         n=    8 lit-half median #5f4d49  h11
junction_arch_from_kitchen   teak Dining                                   n= 5570 lit-half median #462a27  h6
junction_arch_from_kitchen   teak Family Lounge                            n=  810 lit-half median #3e2625  h2
junction_arch_from_kitchen   teak Kitchen                                  n=13189 lit-half median #2d1811  h15
junction_arch_from_kitchen   teak Living                                   n=   86 lit-half median #52312c  h8
wet_kitchen                  brass block canopy Wet Kitchen                n=  125 lit-half median #5e483b  h22
wet_kitchen                  teak Wet Kitchen                              n= 4987 lit-half median #46271a  h18
```
