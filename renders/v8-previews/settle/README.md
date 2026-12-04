# v8_settle previews

One build: v5 → v8_wallfix (apartment-13c @c56cdeb) → v8_settle (apartment-13c-helper-t). Cycles CPU, 1280×800, 64 spp, OIDN. Lamps 2700 K, albedos true.
Camera WB per view from `settle_preview.py classify2`: bright low-saturation pixels graded at 3500 K and 5000 K. Every view's neutrals went cold at 3500 K (R−B −12 to −37 in 8-bit) → 5000 K, with +0.25 EV where dim (STYLE.md 6b23080: daylight views 5000 K).

```
cam | WB K | EV | whites median RGB | R-B (8-bit)
Chair_33_0 | 5000 | +0.0 | #908b86 | +12
King_0 | 5000 | +0.25 | #8a827e | +12
Maid_doors_0 | 5000 | +0.0 | #b7b0a3 | +21
Plant_136_0 | 5000 | +0.0 | #a39b90 | +19
Plant_160_0 | 5000 | +0.0 | #8d8882 | +13
Plant_161_0 | 5000 | +0.25 | #9c978f | +10
Plant_22_0 | 5000 | +0.0 | #c0b8ad | +19
Pouf_102_0 | 5000 | +0.0 | #beb7aa | +21
Pouf_24_0 | 5000 | +0.0 | #c2baaf | +19
Top_bed2 | 5000 | +0.0 | #c9c1b3 | +19
Top_bed3 | 5000 | +0.0 | #cac1b5 | +21
Top_living | 5000 | +0.0 | #cac4bc | +15
Top_maid | 5000 | +0.0 | #bfbaac | +18
Top_master | 5000 | +0.25 | #b5afaf | +6
--- fringe (authored Col 0.96/0.92/0.84 x soft_fringe #dfd3b8; brightest 8% of tassel pixels, thin strands so floor mixes in)
Dining rug #27 fringe, Chair_33_0: #847875 (h12)
Living rug #11 fringe, Top_living: #ab8d72 (h28)
Bed 3 rug #139 fringe, Top_bed3: #947662 (h24)
```

Batch 1 = 14 round-4 after-frames. Batch 2 (other after-frames + before-frames from v5 → v8_wallfix) follows.
