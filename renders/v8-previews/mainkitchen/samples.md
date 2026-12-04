# Main kitchen r2 previews: grade + sample table (one build: v5 -> v8_wallfix @ad87e9d -> v7_kitchen (helper-x 1d35c10) -> v7_dining_ceiling -> v7_main_kitchen)

```
01_entrance: WB 5000 K, EV +0.0; wall plaster R-B at 3000 K = -2, at 5000 K = +48
02_window_back: WB 5000 K, EV +0.25; wall plaster R-B at 3000 K = -1, at 5000 K = +48
03_range_wall: WB 5000 K, EV +0.0; wall plaster R-B at 3000 K = +0, at 5000 K = +52
04_dresser_island: WB 5000 K, EV +0.0; wall plaster R-B at 3000 K = -18, at 5000 K = +45
05_wide: WB 5000 K, EV +0.0; wall plaster R-B at 3000 K = -1, at 5000 K = +48

sage: #9eac96 -> lit #91875f / median #665533 / shaded #45361e (01_entrance, WB 5000, n=6608)
sage: #9eac96 -> lit #5b4c2c / median #50442a / shaded #4a3c22 (02_window_back, WB 5000, n=2028)
sage: #9eac96 -> lit #66522c / median #503f21 / shaded #40331d (03_range_wall, WB 5000, n=5314)
sage: #9eac96 -> lit #8e7c4c / median #655331 / shaded #45371f (04_dresser_island, WB 5000, n=5804)
sage: #9eac96 -> lit #908569 / median #635131 / shaded #4e3d21 (05_wide, WB 5000, n=6193)
terrazzo: #e8e2d6 -> lit #bc9e70 / median #91704c / shaded #694a2c (01_entrance, WB 5000, n=1885)
terrazzo: #e8e2d6 -> lit #9e7c59 / median #876647 / shaded #74573b (02_window_back, WB 5000, n=1798)
terrazzo: #e8e2d6 -> lit #be9e71 / median #866645 / shaded #67482b (03_range_wall, WB 5000, n=5075)
terrazzo: #e8e2d6 -> lit #ac8a57 / median #7f5d39 / shaded #6c4d2f (04_dresser_island, WB 5000, n=2914)
terrazzo: #e8e2d6 -> lit #bfa27a / median #93714a / shaded #6a4b2c (05_wide, WB 5000, n=2001)
teak skirting: #7a5232 -> lit #331a0d / median #281408 / shaded #241105 (01_entrance, WB 5000, n=252)
teak skirting: #7a5232 -> lit #341b0d / median #2c1609 / shaded #271307 (02_window_back, WB 5000, n=311)
teak skirting: #7a5232 -> lit #6b4931 / median #522810 / shaded #371c0a (04_dresser_island, WB 5000, n=480)
teak skirting: #7a5232 -> lit #2e180b / median #261308 / shaded #1f0e05 (05_wide, WB 5000, n=317)
brass: #957c55-#c7ac7a (patina ramp) -> lit #6c421f / median #45250d / shaded #331805 (01_entrance, WB 5000, n=415)
brass: #957c55-#c7ac7a (patina ramp) -> lit #532d13 / median #3f210c / shaded #321706 (02_window_back, WB 5000, n=316)
brass: #957c55-#c7ac7a (patina ramp) -> lit #976331 / median #4d280d / shaded #351a07 (03_range_wall, WB 5000, n=308)
brass: #957c55-#c7ac7a (patina ramp) -> lit #603919 / median #4b260c / shaded #351b08 (04_dresser_island, WB 5000, n=321)
brass: #957c55-#c7ac7a (patina ramp) -> lit #764c26 / median #46250c / shaded #341a06 (05_wide, WB 5000, n=394)
copper: #b88a6e-#eeb592 (ramp) -> lit #764226 / median #5d2f18 / shaded #4a210e (01_entrance, WB 5000, n=387)
copper: #b88a6e-#eeb592 (ramp) -> lit #784123 / median #5e2e17 / shaded #4c220f (02_window_back, WB 5000, n=585)
copper: #b88a6e-#eeb592 (ramp) -> lit #703c1c / median #502410 / shaded #401b0a (03_range_wall, WB 5000, n=709)
copper: #b88a6e-#eeb592 (ramp) -> lit #713d21 / median #5a2a14 / shaded #431d0c (04_dresser_island, WB 5000, n=795)
copper: #b88a6e-#eeb592 (ramp) -> lit #6c3d22 / median #582b15 / shaded #49210e (05_wide, WB 5000, n=369)
runner: #ece5d5 -> lit #8c6d52 / median #7e6549 / shaded #664c33 (01_entrance, WB 5000, n=367)
runner: #ece5d5 -> lit #a08e76 / median #866d50 / shaded #7b6346 (04_dresser_island, WB 5000, n=234)
runner: #ece5d5 -> lit #866d51 / median #7d6447 / shaded #70573b (05_wide, WB 5000, n=576)
range enamel: #e9e0cc -> lit #88653e / median #7b5935 / shaded #644428 (01_entrance, WB 5000, n=199)
range enamel: #e9e0cc -> lit #856138 / median #73512e / shaded #5d3f23 (03_range_wall, WB 5000, n=1223)
range enamel: #e9e0cc -> lit #8f6a41 / median #7d5834 / shaded #5e3e23 (05_wide, WB 5000, n=149)
mustard velvet: #b3821f -> lit #bd966a / median #a46d33 / shaded #8d5e21 (01_entrance, WB 5000, n=282)
mustard velvet: #b3821f -> lit #a5794a / median #6c4331 / shaded #67381d (02_window_back, WB 5000, n=8)
mustard velvet: #b3821f -> lit #a0642e / median #985820 / shaded #502305 (04_dresser_island, WB 5000, n=78)
mustard velvet: #b3821f -> lit #b39061 / median #a26c34 / shaded #754316 (05_wide, WB 5000, n=273)
wall plaster: (existing v5 plaster) -> lit #75573d / median #5e432d / shaded #563c28 (01_entrance, WB 5000, n=7419)
wall plaster: (existing v5 plaster) -> lit #6e4f35 / median #624731 / shaded #5a3f29 (02_window_back, WB 5000, n=7781)
wall plaster: (existing v5 plaster) -> lit #7c593b / median #664a30 / shaded #5d422c (03_range_wall, WB 5000, n=9779)
wall plaster: (existing v5 plaster) -> lit #816955 / median #765d48 / shaded #614733 (04_dresser_island, WB 5000, n=4345)
wall plaster: (existing v5 plaster) -> lit #71553b / median #5a402c / shaded #533824 (05_wide, WB 5000, n=7485)
```
