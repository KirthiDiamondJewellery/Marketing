# Dining chair fit check: the client's chair (references/client/dining-chair-ref.jpg) in Apartment 13C

Measured in the chained blend (v5 → v7_dining_ceiling → v8_living → v8_diningwall → v8_family → v8_cane), metres, Blender plan coordinates (x east, y north). The checks were run with `v8_cane.check()`.

## The chair as modelled
| | Client chair (brief) | Modelled |
|---|---|---|
| Overall W x D x H | ~52 x 52 x 78 cm | 47 x 52.5 x 78 cm. The 47 cm is the leg splay; the seat and back are 46 cm. |
| Seat height | 46 cm | 46.7 cm at the crown of the bouclé: a round 46 cm Ø seat, an **8.6 cm crowned cushion** with a 3.5 cm rounded edge and self piping, and loop bump at a 4–5 mm scale. Each of the 8 cushions sits ±3 mm differently. The frame is 2 cm lower than in round 1, so the seat height is unchanged. |
| Back pad | ~45 x 22 cm, horizontal oval, rolled ends, wraps round | **One continuous sweep**: 47 x 22 x 7.5 cm, an oval section on the 24 cm plan radius. Over the last 11 cm each end curls further back, swells by at most 1.8 cm and closes as a rounded stadium end; it is not a separate roll. A 4 mm cream welt runs along the top and bottom seams. The UVs run continuously round the ends, with no flat caps. |
| Back fabric | cream jacquard/chenille, abstract black + ochre-gold | seamless 32 cm repeat: crisp ochre-gold motifs (#946319 → #C69440), 4–9 cm and drawn out along the pad. Each has a broken black brush outline (#17130E, 2.6–3.8 mm, with a 5–6 mm loaded-brush side) and short black veins inside the larger motifs. The ground is warm cream #EEE7D6 with 3.5 mm chenille ribs running along the pad. Coverage is about 12 % gold and 15 % black. The gold carries a pile bump so it reads as woven. Checked at 3 m: the outlines still register (04_dining_wide). |
| Frame | walnut / teak tone, round tapered splayed legs, slim apron | walnut-teak **#64402A, satin** (roughness 0.35–0.45 with a thin coat; walnut figure re-coloured so its mean is #64402A; ±7 % per chair); legs Ø33 → 23 mm, splayed 6–7°; rear posts rake back into the pad; 40 x 20 mm apron; antique-brass foot ferrules |

## Measurements
| Check | Requirement | Measured | Pass |
|---|---|---|---|
| Table | – | 1.01 x 2.22 m teak, top 0.773 m, 4 corner legs inset 7 cm | – |
| Seats | ≥ 60 cm per diner | **8 seats**: 3 per long side at **74 cm** each, 1 at each end with **101 cm** | ✅ |
| Chair-to-chair gap (sides) | – | 74 cm centres, 47 cm chairs: **27 cm** between legs, 28 cm between pads | ✅ |
| End chairs between table legs | chair fits | gap between legs at the ends ≈ 82 cm vs a 47 cm chair | ✅ |
| Knee room | – | seat crown 0.479 m (on rug) to table underside 0.725 m: **24.6 cm** | ✅ |
| Back pad vs table, pushed in | pad must not hit or scrape | Pushed in, the seat front sits 4.6 cm under the edge and the pad is **≥ 20 cm** behind it (40 cm at the centre). The pad's top is 0.787 m, 1.4 cm above the 0.773 m tabletop, so the pad can never slide under the top. Pushed all the way in, the soft pad meets the edge first and protects it. | ✅ |
| Pull-out, **east** (circulation to living / kitchen) | ≥ 90 cm | table edge x −0.71 → dining/living line 1.03: **1.74 m**, and **≈ 2.1 m** to the lounge chairs | ✅ |
| Pull-out, **north** (circulation from the kitchen arch) | ≥ 90 cm | table edge y 2.42 → kitchen stools y 3.83: **1.41 m** | ✅ |
| Pull-out, **south** (circulation to the family lounge) | ≥ 90 cm | table edge y 0.20 → sofa-back console y −2.13: **2.34 m** | ✅ |
| Pull-out, **west** (console / mandir wall, not a through route) | ≥ 75 cm | table edge x −1.72 → console front x −2.96: **1.24 m** | ✅ |
| Rug | 0.65–0.75 m past the table on every side, all legs on it when a chair is pulled out | old dhurrie 2.39 x 3.63 m (0.69 / 0.71 past). **New: 2.50 x 3.70 m, re-woven as a near-solid oatmeal #D8CAAE flatweave with one 4 cm rust #A3401F border 8 cm in from the edge, so the chair backs are the room's one pattern; → 0.74 m past the long sides, 0.74 m past the ends.** All 32 legs on the rug: pushed in ≥ 31 cm from the rug edge; pulled out 30 cm ≥ 1.4 cm (≥ 6 cm at a normal 25 cm pull-out). | ✅ (after resize) |
| Rug vs neighbours | – | rug x −2.47…0.03, y −0.54…3.16: 0.50 m clear of the console, clear of the mandir, inside the dining zone apart from 13 cm crossing into the open family edge | ✅ |
| Physical check | 0 intersections, nothing floating | `v8_cane.check()`: **0 intersections, 0 floating, 0 legs off the rug** | ✅ |

## Alternating seat colours (client: "they can alternate colour of the cushion")
Three clashing bouclés, placed so that **every chair differs from both its neighbours** and **every chair matches the chair opposite it**:

```
                 N  RUST #9E3B1E   (kitchen arch: rust against the sage kitchen)
  W1 TEAL #0B6670 |            | E1 TEAL
  W2 MUSTARD #C9961C |  table  | E2 MUSTARD
  W3 TEAL         |            | E3 TEAL
                 S  RUST        (faces the emerald family sofa)
```
Why these colours:
- **Peacock teal** is the strongest clash with the terracotta clay wall behind the west chairs, and it echoes the niche's palm green.
- **Mustard** sits in the middle of each side and picks up the ochre-gold in the back pads. It is also the colour of the seat in the client's photo.
- **Rust** at the two ends ties to the teak table and to the rust in the living room, so the host chairs read as a pair.
- The order is symmetrical across the table, so the set looks deliberate and balanced, not random.

## Verdict
**The chair works with the plan.** The 1.01 x 2.22 m table seats **8** of these chairs comfortably (74 cm per diner, 27 cm between chairs). Every side keeps more than the required pull-out room: 1.24 m on the wall side and 1.41 m or more on the three circulation sides. The back pad clears the table edge.

**Two things change:**
1. The dining set goes from 5 chairs + a bench to **8 matching chairs**. The bench and the cane chairs are gone.
2. The dhurrie grows from 2.39 x 3.63 m to **2.50 x 3.70 m** and becomes a calm oatmeal flatweave with a narrow rust border, so the rug runs 0.74 m past the table on every side and all four legs stay on the rug when a chair is pulled out.

Note: with a diner seated on the west (wall) side, about 46 cm is left behind them to the console. That is fine for reaching the console, but it is not a walkway. The walking routes are the east, north and south sides, which all have 1.4 m or more.
