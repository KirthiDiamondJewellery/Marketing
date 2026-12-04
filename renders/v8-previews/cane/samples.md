# v8_cane — round 3 sample table (final build r6, module 8affc59)

All 20 previews in this folder were rendered from one build, `cane_r6.blend`. That is the shipped chain at `v5 → v8_wallfix @c56cdeb → v7_dining_ceiling → v8_diningwall → v8_living → v8_family → v8_cane @8affc59`, rendered at 64 spp with 1280×800 output and OIDN. No stale images remain.
Lamps are 2700 K blackbody throughout (37 point lights). Albedos are true and never pre-compensated. The render hex therefore includes the lamp/daylight colour and the camera grade.

## Per-camera grade

R−B is the median R−B (8-bit) of bright (top 30 % luminance), low-saturation (< 0.25) pixels.

| view | lighting | camera WB | EV | R−B | note |
|---|---|---|---|---|---|
| 01_living_chairs | daylight-led | 5000 K | 0 | +11 | |
| 02_chair_detail | daylight-led | 5000 K | 0 | +32 | |
| 03_dining_storage | daylight-led | 5000 K | 0 | +27 | |
| 04_dining_wide | daylight-led | 5000 K | 0 | +16 | |
| 04b_dining_chair_detail | studio | 5300 K | 0 | +8 | warm-grey sweep (#75706A) reads #7F7A77 |
| 04c_dining_all_seats | daylight-led | 5000 K | 0 | +27 | |
| 05_wide_living_to_dining | daylight-led | 5000 K | 0 | +13 | |
| 06_bedroom1 | daylight-led | 5000 K | 0 | −21 (sky) / **+27 interior** | the whole-frame figure is the sky through the slider; the room (walls, linen) excluding sky is +27 |
| 06_bedroom1_window | daylight-led | 5000 K | 0 | −20 (sky) / **+20 interior** | the same: sky through the slider |
| 06_bedroom3 | daylight-led | 5000 K | 0 | +45 | |
| 06_family | daylight-led | 5000 K | 0 | +43 | |
| 06_master_balcony | daylight-led | 5000 K | 0 | +17 | |
| 06_master_headboard | lamp-lit | 3000 K | 0 | +20 | lowest step passing |
| 06_powder | lamp-lit | 3250 K | 0 | +8 | sweep r6: 3000 −5 ✗, 3250 +8 ✓, 3500 +17 |
| 06_west_balcony | daylight-led | 5000 K | +0.5 | −22 (sky) / **+13 non-sky** | outdoor; the sky fills the bright pixels |
| 06_west_balcony_chairs | daylight-led | 5000 K | +0.5 | +22 | |
| 07_pendant_bedroom1 | lamp-lit | 3000 K | 0 | +19 | lowest step passing |
| 07_pendant_bedroom2 | lamp-lit | 3000 K | 0 | +18 | lowest step passing |
| 07_pendant_bedroom3 | daylight-led | 5000 K | 0 | +8 | window in frame |
| 07_pendant_living | lamp-lit | 3000 K | 0 | +34 | lowest step passing |

## Object: target albedo → sampled render hex

These are lit-area samples. Faces carrying the material are ray-cast from the preview camera (visible hits on that object only). Each value is the median of the 70–95th luminance percentile of those pixels. Tool: `sample.py`. 04b is sampled by hand from fixed pixel boxes (50–90th percentile).

| view | camera WB | object / material | target albedo | sampled render | n |
|---|---|---|---|---|---|
| 04_dining_wide | 5000 K | dining chair frame (walnut) | #64402A | #6d4023 | 273 |
| 04_dining_wide | 5000 K | dining seat rust boucle | #9E3B1E | #78210e | 323 |
| 04_dining_wide | 5000 K | dining seat teal boucle | #0B6670 | #223f28 | 450 |
| 04_dining_wide | 5000 K | dining seat mustard boucle | #C9961C | #ae6818 | 149 |
| 04_dining_wide | 5000 K | dining rug field (flatweave) | #D9CCB4 | #b08a5a | 125 |
| 04c_dining_all_seats | 5000 K | Dining – Console #41 (old teak) | #7A4F2C | #98623d | 133 |
| 01_living_chairs | 5000 K | lounge chair velvet (petrol) | #0B3550 | #2b3531 | 561 |
| 01_living_chairs | 5000 K | lounge piping (rust velvet) | #A3401F | #6e2418 | 124 |
| 06_west_balcony_chairs | 5000 K | balcony chair old teak | #7A4F2C | #593e39 | 209 |
| 06_west_balcony_chairs | 5000 K | balcony pad mustard canvas | #C9961C | #855f1c | 231 |
| 06_bedroom1_window | 5000 K | West Balcony chairs via B1 slider (old teak) | #7A4F2C | #4f3631 | 46 |
| 06_bedroom1 | 5000 K | B1 armchair #84 back cushion (boucle) | #EDE4D3 | #9a6f46 | 41 |
| 06_bedroom1 | 5000 K | B1 headboard (sage linen) | #9CAF94 | #7d5e29 | 70 |
| 06_bedroom3 | 5000 K | B3 headboard (terracotta linen) | #B4622D | #9e4a1c | 66 |
| 06_powder | 3250 K | powder pot (unglazed terracotta) | #B5603A | #8e4e44 | 99 |
| 03_dining_storage | 5000 K | family console #127 reeded teak | #64402A | #783a18 | 3779 |
| 07_pendant_living | 3000 K | pendant canopy + stem (Antique brass) | #9A7A3C | #8a5f4b | 749 |
| 07_pendant_bedroom1 | 3000 K | B1 drum shade (khadi paper) | #F3EAD8 | #fbf8f1 | 115 |
| 07_pendant_bedroom3 | 5000 K | B3 lantern (khadi paper) | #F3EAD8 | #fffbe5 | 143 |
| 06_master_headboard | 3000 K | headboard inset block print (ground) | #E8DCC4 | #887474 | 49 |
| 04b_dining_chair_detail | 5300 K | dining chair front leg (walnut) | #64402A | #936b56 | box |
| 04b_dining_chair_detail | 5300 K | dining chair side rail (walnut) | #64402A | #8c634d | box |
| 04b_dining_chair_detail | 5300 K | dining seat rust bouclé (chair N) | #9E3B1E | #ba644c | box |
| 04b_dining_chair_detail | 5300 K | jacquard back pad, cream ground | #EDE4D3-ish cream | #d1b987 | box |
| 04b_dining_chair_detail | 5300 K | studio sweep (reference grey) | #75706A | #7f7a77 | box |

### Reading the shifts

- **Warm-lit cool colours move toward green/olive.** Under 2700 K lamps plus warm bounce from the teak floor:
  - teal bouclé #0B6670 → #224028
  - petrol velvet #0B3550 → #2c3632
  - sage linen #9CAF94 → #7d5e2a (B1 headboard is lit mainly by its 2700 K bedside lamps)

  The albedos are true, per the STYLE.md rule. In the studio (04b) the same chair materials read close to target. The rust seat reads #ba644c under the 5300 K grade.
- **Dining-wide samples run darker than target** (rust #772210, mustard #ac6719). The 70–95th band of the seats falls in the shade under the table top and pendants. The 04b studio values are the clean read.
- **Antique brass canopy** (#875d4a in 07_pendant_living) is sampled against a 3000 K grade with the canopy back-lit by its own shade.
- **Master headboard block print** (#6e5a5e, n = 47) samples the shaded print between the bedside lamps. Only 47 visible points land on the ground colour.
