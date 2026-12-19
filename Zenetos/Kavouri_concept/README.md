# Kavouri house - concept built from the Zenetos sketch (grammar-generated)

> **Status: AI-generated concept.** AI-generated concept (Claude) interpreting a 1959 Zenetos sketch; not a documented design, dimensions assumed.

`../Zenetos_Kavouri_Sketch_Concept.blend` and `.ifc` (IFC4, 90 typed elements, pset `ZK_Grammar` = rule / group / confidence / parameters).
Renders: `../Zenetos_Kavouri_Sketch_Concept_renders.png`, `..._elevation_plan.png`. Method and reading: `.claude/skills/kavouri-sketch-tectonics`,
`.claude/skills/tectonic-grammar`.

Blender collections = grammar classes: `00 Datum` (terrain), `10 Supports` (blades, pins, pole, posts), `20 Fold plates`, `21 Crease beams`,
`30 Rail-seats`, `31 Knees`, `40 End boxes`, `50 Context` (walls/glazing of the earlier plan reconstruction, not redesigned). Each object has `zk_rule`, `zk_confidence`
([S] sketch / [P] plan / [A] assumed) and its parameters as custom properties; scene properties `zk_metric_*` hold the expression metrics.

| file | role |
|---|---|
| `spec.py` | every number with its tag; thresholds for verticality / floating |
| `tgrammar.py` | kernel: mesh primitives, fold plate, blade, rail->seat, slat box, winding repair |
| `design_kavouri.py` | the rules applied (R0 datum ... R8 level-up) -> `parts.json` |
| `check_grammar.py` | closed solids, positive volumes, verticality 13.3, cantilever ratio 1.47, taper 7.7, reveal 0.15, void 7.9 m, rule coverage |
| `emit_ifc.py`, `emit_blend.py`, `spec_cams.py` | emitters and 7 cameras (sketch viewpoint, tip, aerial, 2 seat close-ups, side elevation, plan) |
| `extract_context.py` | pulls floor/roof outlines and walls from `Zenetos_Kavouri_House.ifc` into `context_existing.json` |
| `build.sh` | `PY=<python with shapely+ifcopenshell> RENDER=1 ./build.sh` |

Not documented anywhere: all dimensions except the terrace length/tip edge/roof level (read from the plan, +-10 %) are assumptions sized to the sketch's proportions.
