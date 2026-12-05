# deck r6 previews: pixel samples

One build: v5 -> v8_wallfix -> v7_dining_ceiling -> v8_cane (helper-v @8affc59) -> v7_deck @ this commit (v8_deck_r6), 32 spp. WB per STYLE RENDER GRADE ladder (grade.json). QA strips in qa/.

| view (camera WB) | object | target albedo | sampled render hex (lit pixels) | n px |
|---|---|---|---|---|
| deck_bar_hero (5000 K, R-B +16, teak h 23, teal/emerald h 172) | bar slat wall | V7 deck old teak #6b4428-#8a5a30 | #98684b | 995 |
| deck_bar_hero (5000 K, R-B +16, teak h 23, teal/emerald h 172) | backbar fluted doors | V7 deck old teak #6b4428-#8a5a30 | #9c5a32 | 142 |
| deck_bar_hero (5000 K, R-B +16, teak h 23, teal/emerald h 172) | return fluted faces | V7 deck old teak #6b4428-#8a5a30 | #9d6036 | 715 |
| deck_bar_hero (5000 K, R-B +16, teak h 23, teal/emerald h 172) | return worktop | Terrazzo worktop #e4dccb | #ecdcc3 | 174 |
| deck_bar_hero (5000 K, R-B +16, teak h 23, teal/emerald h 172) | stool seat pads | saffron cotton #e2962a | #f1cd71 | 63 |
| deck_bar_hero (5000 K, R-B +16, teak h 23, teal/emerald h 172) | brass foot rail | Antique brass | #c39356 | 29 |
| deck_bar_hero (5000 K, R-B +16, teak h 23, teal/emerald h 172) | jhoola frame | V7 deck old teak #6b4428-#8a5a30 | (not in frame) | 0 |
| deck_bar (5000 K, R-B +18, teak h 23, teal/emerald h 192) | floating shelves | V7 deck old teak #6b4428-#8a5a30 | #9b6546 | 182 |
| deck_bar (5000 K, R-B +18, teak h 23, teal/emerald h 192) | backbar worktop | Terrazzo worktop #e4dccb | #faeed1 | 199 |
| deck_bar (5000 K, R-B +18, teak h 23, teal/emerald h 192) | slat backer (vent hidden) | black-stained #121010 | #3e1f10 | 470 |
| deck_bar_hero_dusk (3000 K, R-B +37, teak h 17, teal/emerald h 165) | bar slat wall, LED + sconce lit | old teak under 2700 K | #9b5d47 | 986 |
| deck_bar_dusk (3000 K, R-B +15, teak h 15, teal/emerald h 160) | bar slat wall | old teak under 2700 K | #9c5e47 | 2203 |
| deck_outward (5000 K, R-B +11, teak h 21, teal/emerald h 184) | balustrade teak handrail | V7 deck old teak #6b4428-#8a5a30 | #6a4e40 | 53 |
| deck_outward (5000 K, R-B +11, teak h 21, teal/emerald h 184) | planter bed | V7 deck old teak #6b4428-#8a5a30 | #382314 | 198 |
| deck_outward (5000 K, R-B +11, teak h 21, teal/emerald h 184) | armchair seats | teal cotton #1d6b68 | #256e72 | 153 |
| deck_outward (5000 K, R-B +11, teak h 21, teal/emerald h 184) | planting | greens #24331c-#8f8a52 | #7d7959 | 80 |
| deck_outward (5000 K, R-B +11, teak h 21, teal/emerald h 184) | armchair frames | V7 deck old teak #6b4428-#8a5a30 | #7e4f2e | 331 |
| deck_column (5000 K, R-B -20, teak h 16, teal/emerald h 159) | column lime render | V7 deck lime plaster #ece3d3 | #908182 | 1523 |
| deck_column (5000 K, R-B -20, teak h 16, teal/emerald h 159) | column jasmine leaves | #24401f | #322f29 | 146 |
| deck_column (5000 K, R-B -20, teak h 16, teal/emerald h 159) | brass cable trellis | Antique brass | #685b58 | 36 |
| deck_column (5000 K, R-B -20, teak h 16, teal/emerald h 159) | planter bed / coping teak | V7 deck old teak #6b4428-#8a5a30 | #3b190d | 497 |
| deck_outward (5000 K, R-B +11, teak h 21, teal/emerald h 184) | jhoola frame | V7 deck old teak #6b4428-#8a5a30 | #73462e | 532 |
| deck_bar_seat (5000 K, R-B -19, teak h 18, teal/emerald h 169) | return worktop | Terrazzo worktop #e4dccb | #f1e2ce | 631 |
| deck_bar_hero_dusk (3000 K, R-B +37, teak h 17, teal/emerald h 165) | deck boards under the return lip LED | deck timber, 2700 K pool | #bb957d | 2596 |
