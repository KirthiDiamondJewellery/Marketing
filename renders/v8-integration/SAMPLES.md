# Integration colour changes: target albedo -> sampled render (median sRGB of the pixels showing that material, 3500 K grade)

Sampled = median of the LIT half of the pixels showing that material (ray-cast grid). Teal limewash must sit at hue 165-185.

| material | target | sampled render | hue | view | camera WB (rule) | pixels |
|---|---|---|---|---|---|---|
| v8_nursery old teak | #7a4f2c | #91614e | 17.0 | 01_bedroom_1.jpg | 3800 K +0.00 EV (lowest warm step) | 40 |
| Door teak | #7a4f2c | #986d58 | 19.7 | 01_bedroom_1.jpg | 3800 K +0.00 EV (lowest warm step) | 632 |
| Brass door hardware | #a88a55-#c2a46e (lit) | #c79d6d | 32.0 | 01_bedroom_1.jpg | 3800 K +0.00 EV (lowest warm step) | 6 |
