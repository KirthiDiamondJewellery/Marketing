# Main kitchen r3 (evening): WB ladder + sample table (one build: v5 -> v8_wallfix @ad87e9d -> v7_kitchen (helper-x 1d35c10) -> v7_dining_ceiling (helper-k 077afa6) -> v7_main_kitchen @c88109f; Sage paint #9caf94)

```
Evening set. WB ladder (one render per view, graded at each step): wall R-B / lit sage hue / lit skirting-teak hue / lit beam-teak hue
01_entrance: CHOSEN 3000 K, EV +0.5
   3000 K: wall R-B +23, lit sage #636550 h66, skirting teak h16, beam teak h15
   3250 K: wall R-B +31, lit sage #686448 h53, skirting teak h17, beam teak h17
   3500 K: wall R-B +37, lit sage #6b6342 h48, skirting teak h19, beam teak h19
   3800 K: wall R-B +43, lit sage #6f623c h45, skirting teak h19, beam teak h18
   4200 K: wall R-B +49, lit sage #736135 h43, skirting teak h21, beam teak h20
   5000 K: wall R-B +59, lit sage #78602b h41, skirting teak h21, beam teak h20
02_window_back: CHOSEN 3800 K, EV +0.25
   3000 K: wall R-B +23, lit sage #5e5948 h46, skirting teak h17, beam teak h7
   3250 K: wall R-B +30, lit sage #625741 h40, skirting teak h19, beam teak h11
   3500 K: wall R-B +36, lit sage #66563b h38, skirting teak h18, beam teak h13
   3800 K: wall R-B +43, lit sage #695535 h37, skirting teak h19, beam teak h16
   4200 K: wall R-B +49, lit sage #6c542f h36, skirting teak h19, beam teak h17
   5000 K: wall R-B +57, lit sage #715327 h36, skirting teak h20, beam teak h19
03_range_wall: CHOSEN 3000 K, EV +0.5
   3000 K: wall R-B +23, lit sage #696d57 h71, skirting teak h-, beam teak h-
   3250 K: wall R-B +33, lit sage #6e6c4e h56, skirting teak h-, beam teak h-
   3500 K: wall R-B +39, lit sage #726b47 h50, skirting teak h-, beam teak h-
   3800 K: wall R-B +47, lit sage #756a41 h47, skirting teak h-, beam teak h-
   4200 K: wall R-B +52, lit sage #796939 h45, skirting teak h-, beam teak h-
   5000 K: wall R-B +62, lit sage #7f672f h42, skirting teak h-, beam teak h-
04_dresser_island: CHOSEN 3800 K, EV +0.25
   3000 K: wall R-B +23, lit sage #6c705a h71, skirting teak h8, beam teak h357
   3250 K: wall R-B +32, lit sage #716e52 h54, skirting teak h13, beam teak h9
   3500 K: wall R-B +38, lit sage #756e4b h50, skirting teak h14, beam teak h11
   3800 K: wall R-B +43, lit sage #796c45 h45, skirting teak h16, beam teak h16
   4200 K: wall R-B +49, lit sage #7c6b3d h44, skirting teak h19, beam teak h17
   5000 K: wall R-B +58, lit sage #826a33 h42, skirting teak h21, beam teak h19
05_wide: CHOSEN 3000 K, EV +0.5
   3000 K: wall R-B +23, lit sage #5e5e4b h60, skirting teak h19, beam teak h17
   3250 K: wall R-B +30, lit sage #635d43 h49, skirting teak h19, beam teak h18
   3500 K: wall R-B +36, lit sage #665c3d h45, skirting teak h20, beam teak h19
   3800 K: wall R-B +43, lit sage #6a5b38 h42, skirting teak h19, beam teak h20
   4200 K: wall R-B +49, lit sage #6d5a31 h41, skirting teak h19, beam teak h20
   5000 K: wall R-B +59, lit sage #725929 h39, skirting teak h22, beam teak h20

sage: #9caf94 -> lit #737660 / median #494638 / shaded #333024 (01_entrance, WB 3000, n=8604)
sage: #9caf94 -> lit #725d3b / median #3a301b / shaded #362c17 (02_window_back, WB 3800, n=2787)
sage: #9caf94 -> lit #7a7e66 / median #3e3d2e / shaded #333123 (03_range_wall, WB 3000, n=8555)
sage: #9caf94 -> lit #81754b / median #4d3e25 / shaded #3a2d18 (04_dresser_island, WB 3800, n=7591)
sage: #9caf94 -> lit #6e6e59 / median #484536 / shaded #3a372a (05_wide, WB 3000, n=6936)
terrazzo: #e8e2d6 -> lit #b1a293 / median #7e6c5e / shaded #5b4c3f (01_entrance, WB 3000, n=1883)
terrazzo: #e8e2d6 -> lit #977a59 / median #795b3d / shaded #5c432b (02_window_back, WB 3800, n=1875)
terrazzo: #e8e2d6 -> lit #b6a898 / median #776656 / shaded #594a3d (03_range_wall, WB 3000, n=5959)
terrazzo: #e8e2d6 -> lit #af9671 / median #7b5e3f / shaded #62462d (04_dresser_island, WB 3800, n=2913)
terrazzo: #e8e2d6 -> lit #b4a495 / median #7d6c5c / shaded #5e4e41 (05_wide, WB 3000, n=1985)
teak skirting: #7a5232 -> lit #2c1912 / median #26150e / shaded #21120b (01_entrance, WB 3000, n=219)
teak skirting: #7a5232 -> lit #2b150b / median #261108 / shaded #200e06 (02_window_back, WB 3800, n=188)
teak skirting: #7a5232 -> lit #6f4231 / median #4d2a17 / shaded #220f08 (04_dresser_island, WB 3800, n=451)
teak skirting: #7a5232 -> lit #2b1911 / median #26150e / shaded #1e100b (05_wide, WB 3000, n=317)
beam teak: #7a4f2c (K, mean) -> lit #48291e / median #311810 / shaded #28120c (01_entrance, WB 3000, n=2839)
beam teak: #7a4f2c (K, mean) -> lit #542c1e / median #401c10 / shaded #281007 (02_window_back, WB 3800, n=3425)
beam teak: #7a4f2c (K, mean) -> lit #492b21 / median #30150a / shaded #260f06 (04_dresser_island, WB 3800, n=1683)
beam teak: #7a4f2c (K, mean) -> lit #46291d / median #321810 / shaded #29130c (05_wide, WB 3000, n=2423)
brass: #a88a55-#c2a46e (shared, re-authored) -> lit #7a5b43 / median #442e1f / shaded #392417 (01_entrance, WB 3000, n=415)
brass: #a88a55-#c2a46e (shared, re-authored) -> lit #61391c / median #472712 / shaded #381d0d (02_window_back, WB 3800, n=341)
brass: #a88a55-#c2a46e (shared, re-authored) -> lit #967458 / median #4f3423 / shaded #382416 (03_range_wall, WB 3000, n=404)
brass: #a88a55-#c2a46e (shared, re-authored) -> lit #765029 / median #543015 / shaded #3c210f (04_dresser_island, WB 3800, n=299)
brass: #a88a55-#c2a46e (shared, re-authored) -> lit #816249 / median #493222 / shaded #392418 (05_wide, WB 3000, n=422)
copper: #b88a6e-#eeb592 (ramp) -> lit #613c2e / median #4d2a1e / shaded #402217 (01_entrance, WB 3000, n=385)
copper: #b88a6e-#eeb592 (ramp) -> lit #67341e / median #542715 / shaded #461f0f (02_window_back, WB 3800, n=621)
copper: #b88a6e-#eeb592 (ramp) -> lit #6f4132 / median #512a1f / shaded #3f1e15 (03_range_wall, WB 3000, n=754)
copper: #b88a6e-#eeb592 (ramp) -> lit #69371e / median #532614 / shaded #411c0d (04_dresser_island, WB 3800, n=796)
copper: #b88a6e-#eeb592 (ramp) -> lit #603a2e / median #502a1f / shaded #442318 (05_wide, WB 3000, n=371)
runner: #ece5d5 (mustard border) -> lit #908477 / median #736a66 / shaded #675952 (01_entrance, WB 3000, n=367)
runner: #ece5d5 (mustard border) -> lit #876f55 / median #78624b / shaded #725a44 (04_dresser_island, WB 3800, n=234)
runner: #ece5d5 (mustard border) -> lit #8e8378 / median #726964 / shaded #655d57 (05_wide, WB 3000, n=576)
range enamel: #e9e0cc -> lit #654d3e / median #544336 / shaded #463b2f (01_entrance, WB 3000, n=196)
range enamel: #e9e0cc -> lit #5b493d / median #544235 / shaded #4d3c30 (03_range_wall, WB 3000, n=1216)
range enamel: #e9e0cc -> lit #615145 / median #534135 / shaded #4b3a30 (05_wide, WB 3000, n=140)
mustard velvet: #b3821f -> lit #a5774d / median #a1724a / shaded #6e4026 (01_entrance, WB 3000, n=280)
mustard velvet: #b3821f -> lit #98642b / median #512a12 / shaded #4c260f (02_window_back, WB 3800, n=7)
mustard velvet: #b3821f -> lit #9e652e / median #985f2a / shaded #471d09 (04_dresser_island, WB 3800, n=77)
mustard velvet: #b3821f -> lit #a4764c / median #a07249 / shaded #683c23 (05_wide, WB 3000, n=275)
```
