---
name: krokos-museum-tectonics
description: Construction logic and tectonic system of Kyriakos Krokos's Museum of Byzantine Culture, Thessaloniki (1989-93) - brick-and-exposed-concrete frame, hall "bars" with parapet, deck and rows of roof light monitors, stepped volume tiers, lanterns and towers, colonnaded court. Use when modelling, correcting or rendering this building, or as the worked example for tectonic-reading.
---

# Museum of Byzantine Culture (Krokos) - tectonic spec

Evidence (v3 build 2026-12-18): plan sheets SX2/SX3/SX4 and axonometric SX1 (`Krokos/generator_v2/drawings`), six Google Maps 3-D views
(`Krokos/generator_v2/references/g3d_*.png`, camera data in `g3d_cameras.json`), the v2 model's flat-roof failure.
Web/literature search (Dec 2026) found **no** published structural description: only "unplastered concrete and brick articulated in a
sculptural manner" (Athens Voice, 2025), route-and-room sequence with differentiated materials (Krokos, *Architectonika Themata* 23, 1989),
dates (competition 1977, build Mar 1989-Oct 1993, opened 11 Sep 1994). Everything below the line is read from drawings and imagery.

## 1. System in one sentence
A **reinforced-concrete frame left exposed as horizontal bands and pilasters, infilled with fair-faced red brick**, organised as
**long top-lit hall "bars"** (about 12 m span, 6 m bay) that stand proud of a **lower, terraced circulation fabric** wrapped around an
open colonnaded court; light enters through **roof monitors and a clerestory ribbon**, not through the facade. [P/A]

## 2. Tiers (roof levels above the entrance-court floor +-0.00)  - the thing v2 got wrong
| tier | what | roof / parapet | confidence |
|---|---|---|---|
| T5 | rim tops of the hall roofs (+1.2 above deck); auditorium lantern tower; stair/service towers (7.6 m zones) | +9.6 ... +10.5 | [P] +-1 m |
| T4 | **hall bars** (labels 7 and the long gallery 3, 7 in all): brick to +6.8, clerestory ribbon to +8.0, cornice, deck +8.4, parapet 0.6 m | deck +8.4 | [P] +-1 m |
| T3 | mid rooms: auditorium, octagonal room 6.8, rooms 2a/2b, room 5, room 9 (5.6) | +5.6 ... +6.8 | [P] +-1 m |
| T2 | SE pavilion (cafe 'Lesxi') 5.0 + truncated glazed hip lantern (+1.8, flat cap) | +5.0 | [P] |
| T1 | links, passages, arcade, gate wall, court colonnade terrace: 3.9 with a 0.9 m parapet | +3.9 | [P] |
| T0 | courts (entrance court, sunken court at -4.8, small atrium), basement | open | [F] sheets |
Rule: **adjacent tiers differ by 2-4 m**; hall bars are about twice the height of the links; total roof relief ~6 m (v2: 3.9 m, all slabs with
a 5 cm rib). `check_roof_levels.py` enforces >= 5 levels, hall deck >= 1.7 x link roof, >= 3 skylight bays and 2 rims per hall.
The long gallery (3) is NOT a low link: in the 3-D views it is a bar with the same roof system as the halls.

## 3. Element hierarchy of a hall bar (the primary tectonic unit)
bottom to top, each its own IFC element so Bonsai can select it:
1. stone plinth, street side only (IfcWall, 0.9-1.6 m)
2. brick panels (IfcWall) between **three concrete bands** (IfcBeam, 0.3 m, ~+2.5, +4.5, below the clerestory) and **pilasters every ~6 m** (IfcColumn PILASTER)
3. **clerestory ribbon** at +6.8..+8.0: continuous glazing set back 0.3 m behind **vertical concrete fins every 0.45 m** (IfcWindow + IfcShadingDevice) - the dense tick pattern under the cornice in the 3-D views
4. concrete cornice (roof slab projects 0.25 m) and a **perimeter parapet** (IfcWall PARAPET, 0.6 x 0.3 m)
5. **roof = three longitudinal zones** (SX4 + 3-D views z1/z2 crops):
   * two **continuous raised concrete rims** on the long sides, 2.6 m wide, +1.2 m above the deck (IfcBeam) - the grey bands in the 3-D views (SX4 strips 2.0-2.9 m)
   * between them, 0.7 m of flat deck on each side, then a **central run of sawtooth skylights**: per 6.0 m bay a vertical concrete back wall (0.22 m, +1.2) and a
     dark glazed plate sloping from +0.15 to +1.15 along the bar axis (IfcWall + IfcWindow SKYLIGHT). Bays = hall length / 6 (the frame module; SX4 cross-ribs)
   * the glass run is only ~40 % of the bar width: do not make it a glazed field (first attempt did and looked wrong)

## 4. Other tectonic types
## 4. Other tectonic types
* **Link / terrace roofs (T1-T2):** flat slab, brick parapet 0.9 m, occasional skylight upstand; walls brick with one band at the slab edge.
* **Court colonnade:** free-standing square concrete columns (0.35-0.45 m, ~3.6 m centres, dots on SX3) carrying a concrete edge beam; roof terrace with perforated-brick balustrade.
* **Lanterns:** **truncated** glazed hip lanterns with a small flat cap (cafe pavilion, room 9) on a 0.6 m kerb, ~6 m across at the base (z2 crop - not sharp pyramids);
  auditorium roof = square brick tower (+2.6) carrying the lantern (diamond on SX4); stair/service cores (7.6 m zones) stand above the surrounding roofs.
* **Entrance-court arcade:** the north side of the court is an arcade of tall narrow openings (~1.5 m wide, 3.1 m centres), 7 modelled (3-D view f) [P].
* **Gate wall:** 1.2 m thick brick mass with a 3 m gap (arrow 1 on SX3), 3.8 m high, steps down to the street (-1.2 m).
* **South canopy:** long slanted lightweight roof on slim posts south of hall 7f (grey-green sheet roof in 3-D views) [A].
* **Sunken court:** open to the sky, floor at basement level, retaining walls from the basement footprint mask (SX2).
* **Basement:** much larger than the ground floor (reaches under the west lawn and south slope), one space per footprint.

## 5. Mapping to the generator (`Krokos/generator_v2`)
| spec | code |
|---|---|
| tiers | `plan.TIER`, `Z(... T=TIER[...])` |
| hall bar, bands, clerestory | `zstack()` + `hall_roof()` in `gen_ifc.py` |
| bay 6.0 m, rim 2.6 x 1.2 m, glass margin 0.7 m, back wall 0.22 m | `plan.HALL_ROOF`, `hall_roof` block in `run_building` |
| towers / lanterns / canopy | `pyr_light(zone, name, half, rise, kerb)` (frustum), south canopy block |
| matched cameras | `g3d_camera.py` + `references/g3d_cameras.json`, `compare_g3d.py` (side-by-side sheet) |
| roof-level QA | `check_roof_levels.py` (>= 5 distinct levels, hall deck >= 2x link height) |

## 6. Open points (ask / look for)
Sections (true heights, floor levels - the "street rising 1 m per turn"), roof plan legend, whether hall roofs are fully flat or have a fall to
the monitor slots, the exact monitor orientation (glazing faces deck or outside), canopy structure, stair-tower heights.

## 7. Camera-match results (v3)
Matched cameras reproduce the reference framing well enough to compare tiers and roof layout (look-at errors of 10-20 m come from the assumed georeference
origin and site elevation 20 m). Remaining differences: the real NW cluster has more, narrower bars than the six halls read from SX3; hall long facades
are shown grey between brick end walls (shadow or concrete panels, unresolved); skylight runs are recessed rather than raised.
