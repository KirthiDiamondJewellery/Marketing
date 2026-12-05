# Main kitchen r5 (evening, all views 3000 K). One build: v5 -> v8_wallfix @ad87e9d -> v7_kitchen (helper-x dbb5fa9) -> v7_dining_ceiling (helper-k 37443bf) -> v7_main_kitchen @4fcd36e. 2x crops in crops/.

```
Evening set, STYLE 20a7bfd: every view at 3000 K. Hue rows at 3000 K.
01_entrance: WB 3000 K, EV +0.0; plaster R-B +34; lit sage #7e7e67 h60; skirting teak h-; beam teak h16; teal h-
02_window_back: WB 3000 K, EV +0.0; plaster R-B +36; lit sage #85826b h53; skirting teak h-; beam teak h8; teal h-
03_range_wall: WB 3000 K, EV +0.0; plaster R-B +34; lit sage #6a6d57 h68; skirting teak h-; beam teak h-; teal h-
04_dresser_island: WB 3000 K, EV +0.0; plaster R-B +33; lit sage #7e7f67 h62; skirting teak h8; beam teak h5; teal h193
05_wide: WB 3000 K, EV +0.0; plaster R-B +34; lit sage #878972 h65; skirting teak h-; beam teak h18; teal h-

sage: #9caf94 -> lit #7e7e67 / median #646550 / shaded #4d4937 (01_entrance, WB 3000, n=8907)
sage: #9caf94 -> lit #85826b / median #3b3c2a / shaded #383826 (02_window_back, WB 3000, n=2786)
sage: #9caf94 -> lit #6a6d57 / median #626550 / shaded #545642 (03_range_wall, WB 3000, n=10269)
sage: #9caf94 -> lit #7e7f67 / median #61624f / shaded #413e2d (04_dresser_island, WB 3000, n=7122)
sage: #9caf94 -> lit #878972 / median #656752 / shaded #4e4b39 (05_wide, WB 3000, n=6968)
terrazzo: #e8e2d6 -> lit #bfb0a3 / median #998979 / shaded #7d6f5e (01_entrance, WB 3000, n=1829)
terrazzo: #e8e2d6 -> lit #bcae9f / median #a09080 / shaded #635344 (02_window_back, WB 3000, n=1903)
terrazzo: #e8e2d6 -> lit #ad9f8f / median #8e7e6e / shaded #726253 (03_range_wall, WB 3000, n=5699)
terrazzo: #e8e2d6 -> lit #bfb2a4 / median #9d8d7d / shaded #7d6555 (04_dresser_island, WB 3000, n=2987)
terrazzo: #e8e2d6 -> lit #beafa2 / median #948473 / shaded #7a6a5a (05_wide, WB 3000, n=1933)
teak skirting: #8a5a30 -> lit #472927 / median #2f1a14 / shaded #29150f (02_window_back, WB 3000, n=16)
teak skirting: #8a5a30 -> lit #5e3e39 / median #42291f / shaded #332018 (04_dresser_island, WB 3000, n=370)
brass: #a88a55-#c2a46e -> lit #77583f / median #4f3825 / shaded #432818 (01_entrance, WB 3000, n=378)
brass: #a88a55-#c2a46e -> lit #735238 / median #563623 / shaded #432a1b (02_window_back, WB 3000, n=342)
brass: #a88a55-#c2a46e -> lit #917154 / median #583c29 / shaded #3f2717 (03_range_wall, WB 3000, n=383)
brass: #a88a55-#c2a46e -> lit #7d5d45 / median #5f422d / shaded #432c1c (04_dresser_island, WB 3000, n=298)
brass: #a88a55-#c2a46e -> lit #7f624b / median #533b28 / shaded #432919 (05_wide, WB 3000, n=397)
copper: #b88a6e-#eeb592 -> lit #714334 / median #5c3324 / shaded #4e2b1d (01_entrance, WB 3000, n=385)
copper: #b88a6e-#eeb592 -> lit #764436 / median #623426 / shaded #512a1d (02_window_back, WB 3000, n=621)
copper: #b88a6e-#eeb592 -> lit #764534 / median #623526 / shaded #53291c (03_range_wall, WB 3000, n=754)
copper: #b88a6e-#eeb592 -> lit #724233 / median #623325 / shaded #51291c (04_dresser_island, WB 3000, n=796)
copper: #b88a6e-#eeb592 -> lit #704335 / median #5f3325 / shaded #512a1c (05_wide, WB 3000, n=371)
range enamel: #e9e0cc -> lit #927e6c / median #8a7966 / shaded #766757 (01_entrance, WB 3000, n=201)
range enamel: #e9e0cc -> lit #907e6c / median #8d7b68 / shaded #776556 (03_range_wall, WB 3000, n=1216)
range enamel: #e9e0cc -> lit #927f6d / median #8c7a68 / shaded #736154 (05_wide, WB 3000, n=140)
```

## r6 (00:12 UTC): 01, 03, 05 re-rendered at 3000 K with module @31ba46b on the final chain (helper-x dbb5fa9, helper-k 598f5dc: rafters 4.818..6.618, pendants on 5.418). 02 and 04 are still the r5 images (@4fcd36e on helper-k 37443bf). grade_r6_01_03_05.json has the 3000 K rows for the new images.

## r7 (post-freeze, preview only): all 5 views re-rendered at 3000 K from ONE build, module @035571e on the final chain (helper-x dbb5fa9, helper-k 598f5dc). grade.json / samples.json are for these images.

## 03 dusk fix (post-freeze, preview only): 03_range_wall re-rendered on the same build at 3000 K with the dusk sky at 0.10 and a deeper dusk tint (0.85, 0.55, 0.45). Its window faces a brighter part of the environment map, so this makes the backplate read as the same dusk as 01/05. grade.json rows for 03 are from the 0.22 render.
