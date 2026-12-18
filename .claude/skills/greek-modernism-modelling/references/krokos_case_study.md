# Krokos - Museum of Byzantine Culture, Thessaloniki: calibration notes

First building where the architect's own sheets were available (KROKOS-DHM-KTHRIA-SX1 axonometric, SX2 basement, SX3 ground floor,
SX4 roof plan). v1 was a "one-shot" model from OSM + the museum's visitor leaflet; v2 is corrected against the sheets.

## What the sheets showed that v1 got wrong

| v1 | sheets |
|---|---|
| route zones R1-R11 from the visitor leaflet, rising floors 0 to +3.2 m | six tall top-lit halls (label 7) at different places; no section -> all floors +-0.00 [A] |
| "01 - Upper floor" with offices, first-floor slabs | SX4 is a **roof plan** (rooflight grids, hipped roofs), there is no upper-floor sheet |
| ramps, a "ramp gallery", a boiler chimney, a second cafe pavilion | none visible on the sheets (removed) |
| basement = copy of the ground-floor footprint at -4.8 | basement footprint is much larger, reaches under the west lawn and south slope, has a void (sunken court, hall 10) |
| entrance court 24 x 24 m at the wrong offset (+2.2 m in v) | 24.0 x 17.7 m court, column ring, gate wall with 3 m gap, arrow 1 |
| doors typed by hand by zone pair | doors = gaps in the thick-wall line weight (26 found) |
| 3 doors on top of windows (main entrance, wing entrance, Administration entrance) | 0 overlaps, enforced by registry + `check_openings.py` |

Kept: the **Administration building** (OSM, newer than the sheets, in the car park at the top-left of the sheets) - only its door/window overlap was fixed.

## Numbers

* Sheet frame: 6.904 px/m, drawing-down = +u, drawing-right = +v, pixel (744.4, 436.8) = (u,v)=(0,0), rotation -0.004 rad.
  SX4 -> SX3: (+7,+32) px; SX2 -> SX3: (-2,-13) px.
* Plan overlay score (mean distance of model wall mid-points to drawn thick walls): v1 0.70 m, 56 % within 0.5 m;
  v2 0.43 m, 75 % within 0.5 m.
* Opening overlaps: v1 3 pairs (+3 opening/opening on the same host), v2 0.
* Hall (7) area modelled 1,602 m2 (the official 2,727 m2 is the whole permanent exhibition incl. gallery, rooms 2, 4-6, 9).

## Still open (needs sections / elevations)

* Floor levels and the "street rising ~1 m per turn"; wall heights are photo estimates +-1.5 m.
* Curved and diagonal walls (octagonal room 6, apse of room 2a, spiral stair, auditorium rake) are rectangles.
* Interior partitions of the basement (storerooms 4, halls 5, 9, ...) - one space per footprint.
* Roof forms outside the halls and lanterns (axo has the roofs removed).
* North-east terraces / exposed remains (x 1000-1090, y 100-360 on SX3) are not modelled.
