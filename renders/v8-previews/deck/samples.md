# deck r5 previews: pixel samples

One build: v5 -> v8_wallfix -> v7_dining_ceiling -> v8_cane (helper-v @8affc59) -> v7_deck @ this commit (v8_deck_r5b). Lit pixels of camera rays whose first hit matches object AND material (tools/v7/deck_sample.py). WB per STYLE RENDER GRADE (apartment-13c 5db0a49 + ee9ea2a): ladder 3000/3250/3500/3800/4200/5000, lowest step with lit-plaster R-B >= +4, lit teak >= h14, teal/emerald (>2 % of frame) h148-185; per-view WB, R-B, teak h, teal/emerald h in the first column and in grade.json. QA strips: qa/qa_*.jpg; bar clearance plan: qa/qa_bar_plan.png.

| view (camera WB) | object | target albedo | sampled render hex (lit pixels) | n px |
|---|---|---|---|---|
| deck_bar_hero (5000 K, R-B +15, teak h 22, teal/emerald h 161) | bar slat wall | V7 deck old teak #6b4428-#8a5a30 | #926952 | 995 |
| deck_bar_hero (5000 K, R-B +15, teak h 22, teal/emerald h 161) | backbar fluted doors | V7 deck old teak #6b4428-#8a5a30 | #98481c | 142 |
| deck_bar_hero (5000 K, R-B +15, teak h 22, teal/emerald h 161) | return fluted faces | V7 deck old teak #6b4428-#8a5a30 | #9e5020 | 715 |
| deck_bar_hero (5000 K, R-B +15, teak h 22, teal/emerald h 161) | return worktop | Terrazzo worktop #e4dccb | #abaaaf | 174 |
| deck_bar_hero (5000 K, R-B +15, teak h 22, teal/emerald h 161) | stool seat pads | saffron cotton #e2962a | #eac065 | 63 |
| deck_bar_hero (5000 K, R-B +15, teak h 22, teal/emerald h 161) | brass foot rail | Antique brass | #bf8f53 | 29 |
| deck_bar_hero (5000 K, R-B +15, teak h 22, teal/emerald h 161) | jhoola frame | V7 deck old teak #6b4428-#8a5a30 | (not in frame) | 0 |
| deck_bar (5000 K, R-B +15, teak h 22, teal/emerald h 191) | floating shelves | V7 deck old teak #6b4428-#8a5a30 | #905f43 | 182 |
| deck_bar (5000 K, R-B +15, teak h 22, teal/emerald h 191) | backbar worktop | Terrazzo worktop #e4dccb | #f8ecce | 199 |
| deck_bar (5000 K, R-B +15, teak h 22, teal/emerald h 191) | slat backer (vent hidden) | black-stained #121010 | #371e12 | 470 |
| deck_bar_hero_dusk (3000 K, R-B +38, teak h 16, teal/emerald h 165) | bar slat wall, LED + sconce lit | old teak under 2700 K | #975e4b | 986 |
| deck_bar_dusk (3000 K, R-B +25, teak h 15, teal/emerald h 180) | bar slat wall | old teak under 2700 K | #9c624e | 2203 |
| deck_outward (5000 K, R-B +11, teak h 22, teal/emerald h 184) | balustrade teak handrail | V7 deck old teak #6b4428-#8a5a30 | #694d3e | 53 |
| deck_outward (5000 K, R-B +11, teak h 22, teal/emerald h 184) | planter bed | V7 deck old teak #6b4428-#8a5a30 | #372315 | 198 |
| deck_outward (5000 K, R-B +11, teak h 22, teal/emerald h 184) | armchair seats | teal cotton #1d6b68 | #246d72 | 153 |
| deck_outward (5000 K, R-B +11, teak h 22, teal/emerald h 184) | planting | greens #24331c-#8f8a52 | #7d7a5a | 80 |
| deck_outward (5000 K, R-B +11, teak h 22, teal/emerald h 184) | armchair frames | V7 deck old teak #6b4428-#8a5a30 | #7d4f2e | 331 |
| deck_column (5000 K, R-B -22, teak h 14, teal/emerald h 160) | column lime render | V7 deck lime plaster #ece3d3 | #87797a | 2178 |
| deck_column (5000 K, R-B -22, teak h 14, teal/emerald h 160) | column jasmine leaves | #24401f | #31322d | 653 |
| deck_column (5000 K, R-B -22, teak h 14, teal/emerald h 160) | brass cable trellis | Antique brass | #7c7173 | 38 |
| deck_column (5000 K, R-B -22, teak h 14, teal/emerald h 160) | planter bed / coping teak | V7 deck old teak #6b4428-#8a5a30 | #301811 | 386 |
| deck_outward (5000 K, R-B +11, teak h 22, teal/emerald h 184) | jhoola frame | V7 deck old teak #6b4428-#8a5a30 | #71462e | 532 |
| deck_bar_seat (5000 K, R-B -22, teak h 18, teal/emerald h 160) | return worktop | Terrazzo worktop #e4dccb | #b5b8be | 631 |
| deck_bar_hero_dusk (3000 K, R-B +38, teak h 16, teal/emerald h 165) | deck boards under the return lip LED | deck timber, 2700 K pool | #a47e69 | 2595 |
