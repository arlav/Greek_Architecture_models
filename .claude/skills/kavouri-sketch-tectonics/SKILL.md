---
name: kavouri-sketch-tectonics
description: Tectonic reading of Takis Zenetos's Kavouri house sketch (1959) - staggered blade columns for verticality, a folded keel plate that cantilevers to create the floating effect, railings that unfold into seats over the void, a ribbed roof plate with slatted end box - as a concrete instance of the tectonic-grammar. Use when modelling, extending or restyling the Kavouri house, or as the worked example for building a grammar from a sketch.
---

# Kavouri house (Zenetos) - tectonics of the sketch

> **Status: AI-generated concept.** Always call the result that in reports, file names' metadata and captions; it is not a reconstruction.

Source: `references/sketch_preview.jpeg` (196 x 170 px pen sketch, view from below on a slope) + the plan reconstruction
`Zenetos/plan_kavouri.png` / `Zenetos_Kavouri_House.ifc`. Result: `Zenetos/Zenetos_Kavouri_Sketch_Concept.{blend,ifc}`;
code in `Zenetos/Kavouri_concept/` (copies in `references/`). General method: `tectonic-reading`, `tectonic-grammar`.
Confidence tags: **[S]** read from the sketch, **[P]** from the published plan (+-10 %), **[A]** assumed.

## 1. What the sketch says, element by element
| sketch element | reading | model element |
|---|---|---|
| two plate-like uprights at the left and right, one narrow with fine vertical hatching, one broad with a thin pole beside it | **blade columns** (wall-piers, not round columns), staggered, parallel to each other [S]; the hatching = vertical board-marked flutes | `Blade A/B` (IfcColumn USERDEFINED), 0.30 thick, 1.2 / 2.0 wide, 3.6 / 4.4 m high, 5 flutes per face |
| thin pole next to the right blade | a second, lighter vertical voice [S] | `Thin pole` Ø0.11 from ground to the deck edge |
| big dark underside plus a hanging "bowl" with converging lines | **folded plate**: flat deck, soffit folds down into a keel; the fold lines are beams [S] | `Folded floor plate - keel (C1)` + 4 crease beams + 2 edge beams |
| plate thin at the far end, deep over the uprights | depth follows the bending moment: `D(s)`, max over the fulcrum blade, zero at the tip [S/A] | stations 0.55 / 1.70 / 0 m; taper index 7.7 |
| parallel striped beams at upper left | second, upper plate with **ribs** (shallow corrugated fold) [S] | `Folded roof plate - ribs (C2)` + 5 rib beams, 0.97 m pitch |
| upper plate longer than the lower, ending in a slatted box at the right | roof cantilever overshoots the terrace by 2.1 m, ends in a slat box [S] | roof strip to s=8.9 m, `Slatted box (C2 tip)` 1.75 x 1.9 x 0.85 |
| diagonal strokes under the right end | knee struts under a projecting seat [S/A] | `Knee strut` 0.05 x 0.07 steel, 0.9 m pitch |
| contour strokes | steep hillside; the supports are long because the ground falls away [S] | `ground(x,y)`: slope 0.50 (27 deg), softened platform |
| (user) railing = flat surface that develops into a chair over the void; same for the second railing | **rail->seat**: one sheet, flap rotating 0 -> 90 deg | `Rail-seat C1` at the tip edge, `Rail-seat C2` along the SE edge |

## 2. Meaning: why verticality and floating
* **Columns carry the vertical argument.** Everything horizontal is thin and tapering; everything vertical is tall, thin, flat-faced
  and *unadorned except for vertical lines*. They do not "hold up a roof", they **pin a plate to a slope**. Hence: blades not
  circles; heights set by the terrain (3.6 vs 4.4 m, never equal); fluted faces (vertical lines are the only ornament);
  a 0.15 m **reveal** between blade head and soffit bridged by three steel pins - the plate visibly floats on points; a thin
  pole as counter-voice. Metric: `V = H/t >= 8` (model 13.3).
* **Cantilevers carry the horizontal argument.** The plate is a hull: heavy where it is supported, a knife edge where it
  meets the void; length 4.4 m beyond the fulcrum vs 3.0 m back-span (ratio 1.47), ground 7.9 m below the tip, roof plate 2.1 m
  beyond that. The structure is shown honestly (depth where moment is) so the floating is *earned*, not a render trick.
* **The edge is the meeting place.** The guard, the bench and the end box are the only places the body touches the void, so
  they are made of the same sheet as the guard (rail->seat) and held by visible struts.

## 3. Grammar instance (rules from `tectonic-grammar`)
R0 datum: spine 45 deg (the published tip edge (13.04,8.49)-(15.75,5.60) is perpendicular to 45 deg [P]), origin so that the tip centre is (14.40,7.05) at s=6.8 m;
ground falls 35 deg off the spine (ESE) at slope 0.50, floor cap -3.4 m.
R1 stations: back-span blade A s=-0.6, fulcrum blade B s=2.4 (35 % of the way), tip s=6.8; roof strip s -1..8.9.
R4 keel profile: eta = (-1,-.6,-.25,.25,.6,1), depth = (0,.55,1,1,.55,0) x D(s); half-width 1.45 -> 2.00 m; deck 0.22 m.
R4 corrugated profile: trapezoid ribs, 0.12 m wide at the web, 0.42 m deep, 0.97 m pitch, depth fades to 28 % at the tip.
R5 rail->seat: H 1.05, hinge (seat height) 0.45, flap/seat depth 0.55, plate 0.05; C1 zone = tip edge +-1.95 m (1.0 m ramps), C2 zone = SE edge s 3.4..8.4 (1.3 m ramps).
R7 box: slats 0.085 high, 0.125 pitch, on a 0.05 lid, brackets back to the roof plate.

## 4. Known limits (state them in every report)
* One 196 px sketch: proportions and relations are read, **no dimension is documented**; heights/widths are [A] sized to
  the plan (terrace length and tip edge are [P]). The house walls/glazing/roof outline are the existing plan
  reconstruction, shown as *context*, not redesigned.
* The sketch's second cantilever is read as the roof deck; the user's "second railing" is therefore on the roof plate.
  Access to the roof (stair/ladder) is not designed.
* Terrain is invented (slope, fall direction); the 1959 house stood on a different, unknown slope.
* Facets of the soffit are triangulated, not planar plates; creases are straight per segment.

## 5. Rebuild
`Zenetos/Kavouri_concept/build.sh` (`PY` = python with shapely+ifcopenshell, `RENDER=1` for the 7 cameras). Edit numbers only in `spec.py`; thresholds
for verticality / floating live there too. `check_grammar.py` must print GRAMMAR OK.
