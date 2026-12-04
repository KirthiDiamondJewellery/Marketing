# v8 beams r2 - pixel samples (one final build; chain v5 -> v8_wallfix -> v7_kitchen (helper-x 1d35c10) -> v7_dining_ceiling -> v7_main_kitchen)

## True albedo (emission-of-Base-Color render, Standard view, no WB). Target old teak #6b4428..#8a5a30, midtone #7a4f2c

```
family_up        teak Dining               albedo median #7a4d2c  (5-95%: #72472a..#81532d)
family_up        teak Family Lounge        albedo median #784d2b  (5-95%: #6e4627..#80542d)
family_up        teak fan blades           albedo median #7a4f2c  (5-95%: #6e4625..#80562e)
dining_up_NE     teak Dining               albedo median #794d2b  (5-95%: #704628..#81542d)
dining_up_NE     teak Kitchen              albedo median #774d2a  (5-95%: #684424..#80562d)
dining_up_NE     teak Living               albedo median #794e2b  (5-95%: #6a4325..#81542d)
living_up        teak Dining               albedo median #794e2b  (5-95%: #704728..#81542d)
living_up        teak Kitchen              albedo median #7a502c  (5-95%: #684224..#82582e)
living_up        teak Living               albedo median #7a4e2b  (5-95%: #714829..#81552d)
kitchen_up       teak Dining               albedo median #794c2b  (5-95%: #714629..#80522d)
kitchen_up       teak Kitchen              albedo median #784e2b  (5-95%: #6e4627..#81552d)
wet_kitchen      teak Wet Kitchen          albedo median #794d2b  (5-95%: #714729..#82542d)
```

## Lit pixels: brighter half of each group in the final previews (1280x800, 64 spp + OIDN); h = hue (deg)

```
family_up                    fan Ceiling fan motor                         n=   56 lit-half median #5c3d1a  h32
family_up                    fan fan beam block                            n=   14 lit-half median #482510  h23
family_up                    teak Dining                                   n= 6413 lit-half median #552a19  h17
family_up                    teak Family Lounge                            n= 6782 lit-half median #532e1b  h20
family_up                    teak fan blades                               n=  335 lit-half median #4b2718  h18
wide_family_north            fan Ceiling fan downrod                       n=   23 lit-half median #512b16  h21
wide_family_north            fan Ceiling fan motor                         n=  221 lit-half median #865836  h25
wide_family_north            fan fan beam block                            n=   57 lit-half median #846947  h33
wide_family_north            teak Dining                                   n=13143 lit-half median #542b18  h19
wide_family_north            teak Family Lounge                            n=10928 lit-half median #452112  h18
wide_family_north            teak Kitchen                                  n=   57 lit-half median #6b432a  h23
wide_family_north            teak fan blades                               n=  592 lit-half median #5c3c30  h16
wide_dining_to_living        diffuser Dining                               n=   49 lit-half median #fce9c7  h38
wide_dining_to_living        teak Dining                                   n=24982 lit-half median #643018  h19
wide_dining_to_living        teak Family Lounge                            n= 1635 lit-half median #4f200f  h16
wide_dining_to_living        teak Living                                   n= 2066 lit-half median #693419  h20
wide_dining_to_living        teak fan blades                               n=   13 lit-half median #47261e  h12
wide_living_to_dining        teak Dining                                   n=13646 lit-half median #673319  h20
wide_living_to_dining        teak Kitchen                                  n=  168 lit-half median #572f18  h22
wide_living_to_dining        teak Living                                   n= 8409 lit-half median #7e401f  h21
living_up                    teak Dining                                   n=10603 lit-half median #663319  h20
living_up                    teak Kitchen                                  n=   69 lit-half median #572d14  h22
living_up                    teak Living                                   n= 4433 lit-half median #753c20  h20
dining_up_NE                 diffuser Dining                               n=  172 lit-half median #eee5d6  h38
dining_up_NE                 teak Dining                                   n=13453 lit-half median #522a1f  h13
dining_up_NE                 teak Kitchen                                  n=  753 lit-half median #46291d  h18
dining_up_NE                 teak Living                                   n= 1273 lit-half median #573123  h16
dining_up_SW                 diffuser Dining                               n=   51 lit-half median #efe5d8  h34
dining_up_SW                 fan Ceiling fan motor                         n=    8 lit-half median #4a3023  h20
dining_up_SW                 teak Dining                                   n=16528 lit-half median #49251c  h12
dining_up_SW                 teak Family Lounge                            n= 2104 lit-half median #3e211a  h12
dining_up_SW                 teak fan blades                               n=   28 lit-half median #361f18  h14
kitchen_up                   teak Dining                                   n=  920 lit-half median #3b1e1a  h7
kitchen_up                   teak Kitchen                                  n= 8464 lit-half median #4b312c  h10
family_to_kitchen_arch       teak Dining                                   n=29484 lit-half median #643018  h19
family_to_kitchen_arch       teak Kitchen                                  n=  511 lit-half median #59301a  h21
corner_passage_arch          teak Dining                                   n=12107 lit-half median #442921  h14
corner_passage_arch          teak Family Lounge                            n= 5498 lit-half median #4e3330  h6
junction_arch_from_dining    diffuser Dining                               n= 5439 lit-half median #eee5d6  h38
junction_arch_from_dining    teak Dining                                   n=14922 lit-half median #4c291d  h15
junction_arch_from_dining    teak Kitchen                                  n= 1662 lit-half median #45261a  h17
junction_arch_from_kitchen   teak Dining                                   n= 5545 lit-half median #4b2920  h13
junction_arch_from_kitchen   teak Family Lounge                            n=  811 lit-half median #41251e  h12
junction_arch_from_kitchen   teak Kitchen                                  n=12586 lit-half median #3b1f16  h15
junction_arch_from_kitchen   teak Living                                   n=   86 lit-half median #512b20  h13
junction_arch_from_kitchen   teak fan blades                               n=   21 lit-half median #351f19  h13
wet_kitchen                  brass block canopy Wet Kitchen                n=  125 lit-half median #6a4d37  h26
wet_kitchen                  teak Wet Kitchen                              n= 4972 lit-half median #4c2718  h17
```

## Grade per camera (STYLE 6b23080): WB, median R-B of bright low-saturation pixels, teal-wall hue

```
family_up                    WB 5000 K +0.5 EV (daylight)  R-B +21  teal n/a
wide_family_north            WB 5000 K +0.5 EV (daylight)  R-B +18  teal 174
wide_dining_to_living        WB 5000 K +0.5 EV (daylight)  R-B -17  teal 173   (bright-low-sat mask is mostly sky / sheers)
wide_living_to_dining        WB 5000 K +0.5 EV (daylight)  R-B +31  teal 173
living_up                    WB 5000 K +0.5 EV (daylight)  R-B +25  teal 173
family_to_kitchen_arch       WB 5000 K +0.5 EV (daylight)  R-B +18  teal 174   (lamp test: no WB <=3500 reached +4; 3500 = +3)
dining_up_NE                 WB 3500 K                     R-B +20  teal 188   (3000 already warm, teal 198 -> stepped up; 188 at the 3500 cap)
dining_up_SW                 WB 3500 K                     R-B  +6  teal 176
corner_passage_arch          WB 3500 K                     R-B  -8  teal 182   (no lamp WB reaches +4; 5000 K turns the teal to h97 -> kept 3500)
junction_arch_from_dining    WB 3500 K                     R-B +24  teal 192   (3000 warm enough, teal 197 -> stepped up to the cap)
junction_arch_from_kitchen   WB 3500 K                     R-B -14  teal 180   (25 % test read +7 at 3500; full-res mask reads -14)
wet_kitchen                  WB 3250 K                     R-B  +9  teal n/a
kitchen_up                   WB 3000 K                     R-B +16  teal 193   (only a sliver of teal through the arch)
```
