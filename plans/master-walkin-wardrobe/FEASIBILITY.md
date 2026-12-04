# Apartment 13C — Master walk-in wardrobe feasibility (2026-12-04)

Drawings: `walkin_wardrobe_feasibility.pdf` (A3 landscape, 4 sheets). Sheet 1 is the key plan at 1:50 and sheets 2–4 show options A, B and C at 1:25.
All dimensions are in mm, taken to finished wall faces from plan.json, the v5 scene partitions and the WD-04 working drawing.

| | A — Rework v5 walk-in | B — Enlarge into bathroom | C — Headboard wall + walk-through |
|---|---|---|---|
| Walk-in clear | 1669 x 2287 galley + 1269 x 1363 alcove | 2150 x 2200 galley + 1214 x 1300 bay | 2000 x 3650 galley |
| Area | 5.55 m² | ≈ 6.3 m² | 7.30 m² |
| Aisle | 779 (min 750 ✓, comfortable 900 ✗; 669 in front of SW tower ✗) | 1000 | 950 |
| Layout | 570 hang E / 320 shelves W | 600 hang E / 550 drawers W / 350 N | 600 hang E / 450 drawers W |
| Hanging rail | 3.07 m | 3.54 m | 4.74 m |
| Drawer / shelf run | 1.85 m | 2.03 m (W1 1.40 + N1 0.63; +2.2 m top shelf) | 2.60 m (+0.60 m optional) |
| Bed side clearance | 751 (bed moves 170 E) | 761 (bed unchanged) | 796 / 796, foot 1394 (bed turns to face E) |
| Wall works | Slide the new 100 arch wall 150 E to clear W2 | Demolish the bath partition, build a new 100 wall 560 W, rebuild D1, move shower and WC, infill the sunk slab | One new 100 partition, full height |
| Structural / plumbing | None | Wet-area rebuild; structural check for a beam over the removed wall | None |
| Daylight | W2 in the alcove | W2 in the bay only | W2 plus 0.71 m of the bay window |
| Verdict | **TIGHT** | **FEASIBLE, high cost** | **FEASIBLE** |

## Recommendation
**Option C (headboard wall + walk-through galley).** It is the only option that meets the 2.0 m galley rule without touching the bathroom. It has the most storage (7.30 m², 4.74 m of hanging rail, 2.60 m of drawers and shelves). It needs a single non-structural 100 mm partition and no plumbing work. It also fixes the bed clearance, which fails in v5 (581 mm).

The route stays bedroom → walk-in → ensuite, as DESIGN.md requires, and W2 lights the dressing bay. D1 is rehung to open out onto the walk-in landing (see open items). What the client gives up:
- The bed turns to face the balcony slider.
- The window side of the bed has a headboard ledge and sconces instead of a floor nightstand.
- The 780 opening has no door; a curtain track is optional.

Fallbacks:
- **Option B** if the bed has to keep its current orientation and the client accepts a smaller master bath (6.7 → 5.4 m²) and wet-area rebuilding.
- **Option A** as the lowest-cost fix. It passes the aisle minimum only just (779), has only 320 mm of shelf depth, and leaves only 669 mm in front of the saree tower.

## Open items to verify on site
- D1 (bath door) swings into the bath, and its open leaf lands inside the v5 shower (plan.json shower x −6006..−5039, y −6362..−5482; D1 arc radius 700 from the south jamb). In options A and C, D1 is drawn rehung to open out into the walk-in (hinge on the north jamb). The arc fits the 1099 x 1037 lobby (A) and the 1400 x 1050 landing (C). Option B rebuilds D1 as an 800 door in W1, swinging into the bath, clear of the relocated WC and shower.
- W2 (600 x 2100, sill 300) appears only on WD-04; it is missing from plan.json and v5.blend. It is drawn on every sheet.
- WD-04 shows a 150 mm RCC projection on the north wall (x −5026..−3452). If it is real, A and C lose 150 of depth along that stretch of the north wall.
- WD-04 shows the bath/bedroom wall as a 100 partition; plan.json and the scene have it as 200.
- Entry door D: plan.json puts the hinge at the west jamb and WD-04 at the east jamb. The drawings follow WD-04.
