---
name: tectonic-reading
description: Before modelling any building from drawings or photos, read its construction logic and tectonic system (frame, module, element hierarchy, volume tiers, roof as a fifth facade) and write it down as a tectonic spec; then adapt the generator to that logic instead of extruding plan footprints to one height. Use at the START of every building-modelling task, whenever a model "looks flat", "compacted" or generic, or when aerial / 3-D map imagery shows roof volumes that the model lacks.
---

# Read the tectonics first, then model

**Failure this skill exists for.** Krokos museum v2 matched the plans to 0.4 m and still looked wrong: every volume sat at
4.5-7 m with a 5 cm-thin "roof rib". The building is a family of tall brick bars with raised light monitors stepping up from
low terraced links. Plan-registration tells you *where* walls are; only a tectonic reading tells you *how high, of what, in
which pieces, in which hierarchy*. An LLM that extrudes footprints produces a plausible plan and a wrong building.

## The order of work
1. **Collect every 3-D / oblique source before touching the generator**: aerial 3-D (Google Maps 3D, Apple, Bing), axonometric,
   elevations, sections, photographs, roof plan. Ask the user for screenshots if only plans exist. The roof and the skyline are
   usually only visible there.
2. **Write the tectonic spec** (template below) - a table in the repo (`references/` of the building's skill). No model code yet.
3. **Map spec -> generator parameters**: every row of the spec must become a named parameter / function in the generator
   (tier heights, bay module, monitor row, parapet ...), not a magic number inside a loop.
4. **Model**, then **camera-match** the 3-D reference views (section 4) and compare side by side. Fix the spec, not the picture.
5. **Record numbers** (heights, tiers, bay) with confidence tags: **[F]** read from a drawing figure, **[P]** measured/estimated
   from photo or 3-D imagery (state +- error), **[A]** assumed.

## Tectonic spec template (fill every line, "unknown" is allowed, silence is not)
| # | question | how to answer |
|---|---|---|
| 1 | **Structural system**: frame / bearing wall / shell / slab-and-column? What is exposed vs infill? | bands, piers, openings, ends of walls in photos; roof plan ribs |
| 2 | **Module / bay**: spacing of piers, ribs, fins, window rhythm; span of the principal rooms | count repeats along a known length on the plan or roof plan |
| 3 | **Element hierarchy**: which pieces exist (plinth, panel, band, cornice, fin, parapet, deck, monitor, lantern, tower, canopy) and which is the *primary* one | list them as IFC classes + names |
| 4 | **Volume tiers**: the distinct heights of the building (usually 3-5) and which zones belong to which tier | compare parapet lines in oblique views; ratio first, metres second |
| 5 | **Roof as fifth facade**: parapets, decks, rooflight type and layout, plant, towers | 3-D imagery + roof plan; draw it, do not default to a flat slab |
| 6 | **Junctions**: how tiers meet (step, setback, shared wall, clerestory over lower roof), corners, thresholds | oblique views |
| 7 | **Materials by element**, with the *joint logic* (courses, band thickness, fins, board marks) | photographs |
| 8 | **Ground**: base/plinth, retaining walls, terraces, stairs, level changes | plans, street-level photos |
| 9 | **Construction sequence/logic stated by sources** (architect's text, listing decision) | quote it; if the web says nothing, say so |

## Reading oblique imagery (Google Maps 3D etc.)
* The URL carries the camera: `@lat,lon,{a}a,35y,{h}h,{t}t` = look-at point, distance, vertical FOV, compass heading, tilt from nadir.
  Convert the camera (lat, lon) to model (u, v) with the site georeference and heading to a model-frame direction, then **build a matching
  camera** (`scripts/g3d_camera.py` and `compare_g3d.py` in `greek-modernism-modelling`; NB lat/lon in the URL is the **camera** position, `a` the camera altitude a.s.l.). Compare at same framing; judge massing, tier steps, roof boxes.
* Heights from oblique views: use **ratios between tiers** (parapet-to-parapet), calibrate one tier with a known dimension
  (a hall width from the plan, a storey of windows, a car 4.5 m) and report +-1 m. Do not use 3-D mesh as survey data.
* Repeated roof elements (monitors, lanterns) show the structural module: count them per bar and divide into the plan length.
* Resolution limits: tree cover, mesh smoothing and missing undersides - mark anything you cannot see [A].

## From spec to grammar (when the source is a sketch or the idea matters more than the measurements)
If the building is known by an *idea* (cantilever, fold, blade column) rather than dimensioned drawings, do not hand-model it: encode the spec as a
grammar - vocabulary, rules, parameters with [S]/[P]/[A] tags, expression metrics - see `tectonic-grammar`; worked example `kavouri-sketch-tectonics`.
State which elements carry *meaning* (e.g. columns = verticality, cantilever = floating) and give each a number the checker can test.

## What "adapt the modelling" means in code
* Express height as **tiers** (`TIER = {"link": 3.8, "gallery": 4.6, "room": 6.2, "hall": 8.0, ...}`) assigned per zone, never one global height.
* Express repeating elements as **bays** (`bay = L / round(L / module)`), derived from the plan length, not fixed counts.
* Roof = a function per zone type (`hall_roof`, `terrace_roof`, `lantern`), producing the parapet, deck and rooflight boxes as separate
  IFC elements (IfcWall PARAPET, IfcSlab ROOF, IfcWindow SKYLIGHT, IfcBeam, IfcMember) so Bonsai users can select them.
* Check the profile numerically: `check_roof_levels.py` (distinct roof levels, step heights, monitor counts) and visually with the
  matched camera. A model whose roofs sit within 2 m of each other is a red flag for a building with towers/halls.
* Keep the spec file and the generator in step: when a number changes, change the spec row first.
