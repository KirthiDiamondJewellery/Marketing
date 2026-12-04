# deck r4 previews: pixel samples

One build: v5 -> v8_wallfix -> v7_dining_ceiling -> v8_cane (helper-v @8affc59) -> v7_deck @ this commit. Lit pixels of camera rays whose first hit matches object AND material (tools/v7/deck_sample.py). WB per STYLE 6b23080: daylight 5000 K; dusk = lowest of 3000/3250/3500 K with neutral R-B >= +4 (grade.json).

Teak albedo: graded teak_veneer scan average #82582c (hue 30.7, sat 0.66).

| view (camera WB) | object | target albedo | sampled render hex (lit pixels) | n px |
|---|---|---|---|---|
| deck_bar_hero (5000 K, R-B +15) | bar slat wall | V7 deck old teak #6b4428-#8a5a30 | #92684f | 1040 |
| deck_bar_hero (5000 K, R-B +15) | backbar fluted doors | V7 deck old teak #6b4428-#8a5a30 | #9a4a1d | 146 |
| deck_bar_hero (5000 K, R-B +15) | return fluted faces | V7 deck old teak #6b4428-#8a5a30 | #9e5120 | 691 |
| deck_bar_hero (5000 K, R-B +15) | return worktop | Terrazzo worktop #e4dccb | #abaaac | 163 |
| deck_bar_hero (5000 K, R-B +15) | stool seat pads | saffron cotton #e2962a | #e6b65d | 92 |
| deck_bar_hero (5000 K, R-B +15) | brass foot rail | Antique brass | #a06733 | 28 |
| deck_bar_hero (5000 K, R-B +15) | jhoola frame | V7 deck old teak #6b4428-#8a5a30 | (not in frame) | 0 |
| deck_bar (5000 K, R-B +15) | floating shelves | V7 deck old teak #6b4428-#8a5a30 | #946549 | 179 |
| deck_bar (5000 K, R-B +15) | backbar worktop | Terrazzo worktop #e4dccb | #f8ebcd | 195 |
| deck_bar (5000 K, R-B +15) | slat backer (vent hidden) | black-stained #121010 | #432415 | 408 |
| deck_bar_hero_dusk (3000 K, R-B +37) | bar slat wall, LED + sconce lit | old teak under 2700 K | #965d4a | 1027 |
| deck_bar_dusk (3000 K, R-B +28) | bar slat wall | old teak under 2700 K | #a06652 | 2386 |
| deck_outward (5000 K, R-B -18) | balustrade teak handrail | V7 deck old teak #6b4428-#8a5a30 | #50352c | 94 |
| deck_outward (5000 K, R-B -18) | planter bed | V7 deck old teak #6b4428-#8a5a30 | #38190d | 648 |
| deck_outward (5000 K, R-B -18) | armchair seats | teal cotton #1d6b68 | #266873 | 117 |
| deck_outward (5000 K, R-B -18) | planting | greens #24331c-#8f8a52 | #424139 | 146 |
| deck_outward (5000 K, R-B -18) | armchair frames | V7 deck old teak #6b4428-#8a5a30 | #533123 | 644 |
| deck_outward (5000 K, R-B -18) | column jasmine leaves | #24401f | (not in frame) | 0 |
| deck_bar_seat (5000 K, R-B -22) | return worktop | Terrazzo worktop #e4dccb | #b5b7be | 631 |
| deck_bar_hero_dusk (3000 K, R-B +37) | deck boards under the return lip LED | deck timber, 2700 K pool | #a17a66 | 2477 |
