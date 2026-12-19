---
name: tectonic-grammar
description: Turn a tectonic reading into a reusable shape grammar - a vocabulary of structural elements (blade, post, fold plate, crease beam, rail-seat, knee, end box), rules that derive one from another, parameters with confidence tags, and numeric expression metrics (verticality, floating) - and generate Blender + IFC from it with a pure-python kernel. Use when a sketch, perspective or photo shows a structural IDEA (cantilever, folded slab, blade columns) rather than measured drawings, when you must build several buildings with the same structural language, or when asked for "a grammar".
---

# Tectonic grammar - from "what the building means" to rules you can re-run

`tectonic-reading` tells you to write a spec. This skill is the next step: **make the spec executable and reusable**.
A *grammar* is not a script that draws one building; it is (1) a small vocabulary of structural elements, (2) rules that say
which element is derived from which, (3) parameters, and (4) tests that check the *intent* (verticality, floating), not
only geometry. Worked example: `kavouri-sketch-tectonics` (Zenetos, Kavouri house). Kernel: `scripts/tgrammar.py`.

## 1. The five layers (always in this order)
1. **Datum** - terrain, slope vector, the one spine direction the design obeys. Everything else is expressed in the spine
   frame `(s along, t across, z up)`; plan angles live in ONE parameter. Terrain is a *function* `ground(x,y)`, not a mesh,
   so supports can ask it for their own heights (this is what makes columns of different length stand on a slope).
2. **Supports (verticality)** - vertical elements: blade (plate pier), post, pole. Their meaning is *vertical thrust and
   contrast with the plate*: tall, thin, no capitals, a visible reveal where they meet the horizontal.
3. **Plates (horizontality / floating)** - the folded plate (floor, roof). Meaning: a thin plane that hangs in the air; its
   depth is concentrated where the moment is (over the support) and vanishes at the free edge.
4. **Derived members** - beams that are *outputs* of the plate's folds (crease beams, edge beams, ribs), never placed freehand.
5. **Edge devices and terminals** - rail->seat, knee struts, slatted end box: the places where the building meets the body
   and the void.

## 2. Vocabulary and rules (G-C, the cantilever grammar)
| id | rule | in -> out | what it encodes |
|---|---|---|---|
| R0 | datum | site -> ground(x,y), fall vector, spine | one orientation, slope as function |
| R1 | spine | datum -> s-range, stations (back-span, fulcrum, tip) | cantilever ratio L_c / L_b >= 1.3 |
| R3 | blade | station + plate profile -> vertical plate whose HEAD COPIES THE FOLD PROFILE minus a reveal | verticality H/t >= 8; shadow gap |
| R3b | pin | blade head -> 3 steel pins across the reveal | the plate floats on points |
| R3c | pole/post | station -> thin cylinder to ground / to roof | a second, lighter vertical voice |
| R4 | fold | stations x profile -> folded plate: flat top, soffit = top - t - depth(s)*p(t) | `keel`: few deep creases; `corrugated`: many shallow ribs |
| R4b | crease -> beam | each crease line -> a beam (bar sweep) | "the slab is folded to create the beams" |
| R4c | edge beam | plate edge -> downstand | free edge reads as a line |
| R5 | rail -> seat | edge path + zone(x,y) -> ONE sheet, flap angle 0..90 deg: fascia / guard -> seat over the void | guard and chair are the same surface |
| R6 | knee | seat flap -> diagonal struts back to the plate edge | the seat is held, not glued |
| R7 | end box | tip -> slatted box + brackets | the plate ends in an inhabited object |
| R8 | level-up | repeat R4-R7 on the roof with another profile | second cantilever, overshoots the first |
Rule order matters: R4 needs the stations of R1; R3 needs R4's profile; R4b/R4c need R4's crease lines; R6 needs R5's samples.

## 3. The two expressive ideas as numbers (so an agent can't "forget" them)
* **Verticality index** `V = blade height / blade thickness` >= 8 (Kavouri: 13). Also vary blade heights with the ground;
  equal heights read as a table, unequal as a hillside.
* **Floating** is a *bundle*: cantilever ratio >= 1.3; taper `depth_over_support / tip_thickness` >= 4 (depth follows the
  moment: `D(s)=D0*(1-u^1.5)`); reveal >= 0.10 m under every support head; clear void under the tip >= 3.5 m;
  upper plate overshoots the lower. `check_grammar.py` in the example tests every one - copy it.
Expression metrics belong in the generator output (`Design.metrics`) and in a PASS/FAIL checker, like door-overlap checks.

## 4. Kernel (scripts/tgrammar.py, no bpy, no ifcopenshell)
`Part` (mesh + IFC class + predefined type + material + rule + group + confidence + params); `Design.finish()` repairs
triangle winding by BFS over shared edges and flips by signed volume, so primitives never worry about orientation.
Primitives: `prism_xy`, `prism_plane` (polygon in any plane, extruded), `bar` (oriented rectangular bar), `cyl`, `ear_clip`,
`fold_plate` (stations x profile -> mesh + crease polylines), `profile_at`/`hull_z` (query the fold), `blade`, `thicken`,
`rail_seat`, `slat_box`, `box_zone`/`smooth` (zones with ramps), `Frame` (spine frame).
Emitters are separate and dumb: JSON `parts.json` -> `emit_ifc.py` (IfcTriangulatedFaceSet, typed elements, pset `ZK_Grammar`
with rule/group/confidence, styles, materials, storeys) and `emit_blend.py` (one collection per group, custom props `zk_*`).
Keeping geometry out of the emitters is what lets the same design feed Blender, IFC and later Rhino/Speckle.

## 5. How to apply to a new building
1. Fill the `tectonic-reading` spec from the sketch/photos; mark each number [S]ketch / [P]lan / [A]ssumed.
2. Pick which rules apply; add a new rule only when the building has a new structural idea (write it as in -> out).
3. Put every number in `spec.py` with its tag; put thresholds for the expressive metrics beside them.
4. Write `design_<building>.py` that only calls rules; no geometry inline except context.
5. QA: `check_grammar.py` (closed solids, positive volume, metrics, rule coverage) + IFC validate + camera renders of
   (a) the sketch viewpoint, (b) a side elevation (taper reads there), (c) a close-up of each edge device.
6. Compare with the sketch honestly in the report: what is read, what is invented.

## 6. Pitfalls found while building it
* Soffit facets between non-parallel crease lines are not planar: triangulate and say so; use piecewise-linear depth so crease beams are straight.
* A blade under a sloped soffit needs a *notched head* (copy the profile) - a flat-topped blade leaves wedge gaps or pokes through.
* Flap rotation needs a ramp >= 1 m sampled at <= 0.1 m, otherwise the fold shows as spikes; thicken the sheet with a mitred offset, same vertex count in every section so lofting works.
* A plan-orientation guess can be tested: edges of the published plan that are perpendicular/parallel to the spine confirm the angle (Kavouri: tip edge -> 45 deg).
* Ground heights: let the platform under the house be a soft-min of the slope and a cap, otherwise the slope rises above the floor on the uphill side.
