# Main kitchen r3: WB ladder + sample table (one build: v5 -> v8_wallfix @ad87e9d -> v7_kitchen (helper-x 1d35c10) -> v7_dining_ceiling (helper-k 997304a) -> v7_main_kitchen; shared Sage paint #9caf94)

```
WB ladder (one render per view, graded at each step): wall R-B / lit sage hue / lit skirting-teak hue / lit beam-teak hue
01_entrance: CHOSEN 3800 K, EV +0.25
   3000 K: wall R-B +6, lit sage #768e8a h170, skirting teak h7, beam teak h0
   3250 K: wall R-B +15, lit sage #7e8c81 h133, skirting teak h16, beam teak h8
   3500 K: wall R-B +24, lit sage #838b79 h87, skirting teak h16, beam teak h13
   3800 K: wall R-B +31, lit sage #878a71 h67, skirting teak h15, beam teak h14
   4200 K: wall R-B +39, lit sage #8c8968 h55, skirting teak h20, beam teak h17
   5000 K: wall R-B +50, lit sage #92885b h49, skirting teak h21, beam teak h20
02_window_back: CHOSEN 3800 K, EV +0.25
   3000 K: wall R-B +6, lit sage #3e4943 h147, skirting teak h13, beam teak h2
   3250 K: wall R-B +15, lit sage #42483c h90, skirting teak h15, beam teak h8
   3500 K: wall R-B +24, lit sage #454737 h68, skirting teak h18, beam teak h10
   3800 K: wall R-B +31, lit sage #494632 h52, skirting teak h17, beam teak h14
   4200 K: wall R-B +39, lit sage #4c452c h47, skirting teak h19, beam teak h16
   5000 K: wall R-B +50, lit sage #524425 h41, skirting teak h19, beam teak h18
03_range_wall: CHOSEN 3800 K, EV +0.25
   3000 K: wall R-B +4, lit sage #393d37 h100, skirting teak h-, beam teak h357
   3250 K: wall R-B +13, lit sage #3c3c31 h60, skirting teak h-, beam teak h10
   3500 K: wall R-B +23, lit sage #3f3c2d h50, skirting teak h-, beam teak h13
   3800 K: wall R-B +31, lit sage #423b28 h44, skirting teak h-, beam teak h18
   4200 K: wall R-B +39, lit sage #453a24 h40, skirting teak h-, beam teak h21
   5000 K: wall R-B +51, lit sage #49391d h38, skirting teak h-, beam teak h22
04_dresser_island: CHOSEN 3800 K, EV +0.0
   3000 K: wall R-B -17, lit sage #7a8678 h111, skirting teak h341, beam teak h357
   3250 K: wall R-B -5, lit sage #81856f h71, skirting teak h8, beam teak h7
   3500 K: wall R-B +6, lit sage #868367 h54, skirting teak h15, beam teak h13
   3800 K: wall R-B +17, lit sage #8a8360 h50, skirting teak h20, beam teak h15
   4200 K: wall R-B +27, lit sage #8d8257 h48, skirting teak h24, beam teak h17
   5000 K: wall R-B +45, lit sage #93804b h44, skirting teak h26, beam teak h20
05_wide: CHOSEN 3800 K, EV +0.25
   3000 K: wall R-B +6, lit sage #748b94 h197, skirting teak h11, beam teak h6
   3250 K: wall R-B +15, lit sage #7c898c h191, skirting teak h16, beam teak h14
   3500 K: wall R-B +24, lit sage #818884 h146, skirting teak h17, beam teak h16
   3800 K: wall R-B +31, lit sage #86887c h70, skirting teak h19, beam teak h17
   4200 K: wall R-B +39, lit sage #8b8774 h50, skirting teak h19, beam teak h19
   5000 K: wall R-B +50, lit sage #928567 h42, skirting teak h21, beam teak h21

sage: #9caf94 -> lit #909379 / median #5f5841 / shaded #3c3623 (01_entrance, WB 3800, n=6581)
sage: #9caf94 -> lit #504d38 / median #414033 / shaded #3a3729 (02_window_back, WB 3800, n=2052)
sage: #9caf94 -> lit #48412d / median #413a27 / shaded #342c1b (03_range_wall, WB 3800, n=5332)
sage: #9caf94 -> lit #8a8360 / median #57523f / shaded #3d3728 (04_dresser_island, WB 3800, n=5823)
sage: #9caf94 -> lit #8f9085 / median #564d3a / shaded #413a28 (05_wide, WB 3800, n=6162)
terrazzo: #e8e2d6 -> lit #baa58c / median #876e5a / shaded #5c4734 (01_entrance, WB 3800, n=1891)
terrazzo: #e8e2d6 -> lit #977f6a / median #7c6555 / shaded #675548 (02_window_back, WB 3800, n=1785)
terrazzo: #e8e2d6 -> lit #baa58d / median #7d6856 / shaded #5a4431 (03_range_wall, WB 3800, n=5064)
terrazzo: #e8e2d6 -> lit #a88e6e / median #755c47 / shaded #604b3a (04_dresser_island, WB 3800, n=2913)
terrazzo: #e8e2d6 -> lit #baa795 / median #876d58 / shaded #5d4835 (05_wide, WB 3800, n=1999)
teak skirting: #7a5232 -> lit #321c12 / median #2a150c / shaded #241109 (01_entrance, WB 3800, n=252)
teak skirting: #7a5232 -> lit #331b11 / median #29150c / shaded #26120a (02_window_back, WB 3800, n=311)
teak skirting: #7a5232 -> lit #674c3e / median #482818 / shaded #331d0f (04_dresser_island, WB 3800, n=485)
teak skirting: #7a5232 -> lit #2f1a10 / median #2a140c / shaded #211009 (05_wide, WB 3800, n=317)
beam teak: #7a4f2c (K, mean) -> lit #533226 / median #34190e / shaded #2b1209 (01_entrance, WB 3800, n=2872)
beam teak: #7a4f2c (K, mean) -> lit #593125 / median #411e13 / shaded #2e150c (02_window_back, WB 3800, n=3547)
beam teak: #7a4f2c (K, mean) -> lit #6a483a / median #46271b / shaded #3d2014 (03_range_wall, WB 3800, n=485)
beam teak: #7a4f2c (K, mean) -> lit #472a20 / median #391f15 / shaded #2a140c (04_dresser_island, WB 3800, n=1772)
beam teak: #7a4f2c (K, mean) -> lit #543021 / median #361b0f / shaded #2d1309 (05_wide, WB 3800, n=2429)
brass: #957c55-#c7ac7a (patina ramp) -> lit #6a472b / median #3d2614 / shaded #30180a (01_entrance, WB 3800, n=414)
brass: #957c55-#c7ac7a (patina ramp) -> lit #4c2e1d / median #3a2110 / shaded #2f180b (02_window_back, WB 3800, n=293)
brass: #957c55-#c7ac7a (patina ramp) -> lit #8a623d / median #3f2413 / shaded #2e190b (03_range_wall, WB 3800, n=386)
brass: #957c55-#c7ac7a (patina ramp) -> lit #603d24 / median #442715 / shaded #2f1c0c (04_dresser_island, WB 3800, n=296)
brass: #957c55-#c7ac7a (patina ramp) -> lit #714f32 / median #422916 / shaded #311a0c (05_wide, WB 3800, n=418)
copper: #b88a6e-#eeb592 (ramp) -> lit #6e4432 / median #592f20 / shaded #4b2417 (01_entrance, WB 3800, n=385)
copper: #b88a6e-#eeb592 (ramp) -> lit #6d3e2c / median #5d3122 / shaded #4d2618 (02_window_back, WB 3800, n=582)
copper: #b88a6e-#eeb592 (ramp) -> lit #693b27 / median #52291a / shaded #431f12 (03_range_wall, WB 3800, n=716)
copper: #b88a6e-#eeb592 (ramp) -> lit #633829 / median #522a1b / shaded #411e11 (04_dresser_island, WB 3800, n=796)
copper: #b88a6e-#eeb592 (ramp) -> lit #673c2d / median #582f1f / shaded #4e2617 (05_wide, WB 3800, n=371)
runner: #ece5d5 -> lit #968068 / median #7a6c60 / shaded #695646 (01_entrance, WB 3800, n=367)
runner: #ece5d5 -> lit #918b89 / median #766b5f / shaded #6d6357 (04_dresser_island, WB 3800, n=234)
runner: #ece5d5 -> lit #948069 / median #7c6d5f / shaded #6e6155 (05_wide, WB 3800, n=576)
range enamel: #e9e0cc -> lit #644838 / median #564030 / shaded #483828 (01_entrance, WB 3800, n=198)
range enamel: #e9e0cc -> lit #654b37 / median #584230 / shaded #503b2a (03_range_wall, WB 3800, n=1223)
range enamel: #e9e0cc -> lit #6b4f3b / median #564232 / shaded #4d3929 (05_wide, WB 3800, n=140)
mustard velvet: #b3821f -> lit #bda082 / median #a57647 / shaded #8b6434 (01_entrance, WB 3800, n=280)
mustard velvet: #b3821f -> lit #a06d40 / median #634837 / shaded #643e1d (02_window_back, WB 3800, n=9)
mustard velvet: #b3821f -> lit #986436 / median #91592c / shaded #451f0a (04_dresser_island, WB 3800, n=77)
mustard velvet: #b3821f -> lit #b9977d / median #a5744a / shaded #784522 (05_wide, WB 3800, n=275)
```
