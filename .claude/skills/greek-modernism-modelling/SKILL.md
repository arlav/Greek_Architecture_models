---
name: greek-modernism-modelling
description: Model a Greek modernist building as a Blender (.blend) + IFC4 (Bonsai) pair from published drawings, photos and OSM data. Use when asked to build, correct or QA a building model from plans / axonometrics / sections / photographs, register a drawing to a model, trace walls from a scanned sheet, place doors and windows without overlaps, or run Bonsai headless. Covers the Anavyssos, Zenetos and Krokos models in this repo and the "next five" buildings.
---

# Modelling a Greek modernist building from drawings (Blender + IFC4)

The deliverable is always a pair: `Name.ifc` (IFC4, opens in Bonsai) and `Name.blend` (the same project saved through
Bonsai, IFC link stored relative), plus the generator scripts (zip or folder), a render sheet and a short README.
Every dimension is tagged **[F]** (read from a published figure / sheet) or **[A]** (assumed) - in code comments and
in the IFC psets (`*_Provenance`, `*_ModelNotes`).

## 0. Read the tectonic system BEFORE modelling (new, mandatory)
Before any generator code, load `tectonic-reading` and write the building's tectonic spec: structural logic, module/bay, element hierarchy,
**volume tiers**, **roof as fifth facade**, junctions, materials. For Krokos see `krokos-museum-tectonics`. Gather oblique imagery first (ask the
user for Google Maps 3-D / aerial screenshots if only plans exist) - plans cannot tell you roof forms or heights. Then the generator takes **tiers,
bays and roof functions as parameters**, and you QA with `scripts/check_roof_levels.py` plus camera-matched renders (`scripts/g3d_camera.py`,
`scripts/compare_g3d.py`). A model that is right in plan and flat in section is a failed model (Krokos v2: plans 0.4 m, roofs all within 4 m).

**Sketch-only sources** (no measured drawings): after the tectonic spec go one step further to `tectonic-grammar` (vocabulary, rules, metrics,
kernel `tectonic-grammar/scripts/tgrammar.py`); worked example `kavouri-sketch-tectonics` (Zenetos).

## 0b. Rules that save the most time

1. **A published plan sheet beats everything else. Register it before you model.** The first Krokos model was built from a
   tactile-tour leaflet and OSM only; it looked right in renders and was wrong in plan (halls off by 5-10 m, an invented
   "upper floor", a ramp system that is not on the sheets). Registering the sheets took ~1 hour and exposed all of it.
2. **Read what each sheet is.** Greek plan titles: ΥΠΟΓΕΙΟ basement, ΙΣΟΓΕΙΟ ground floor, ΟΡΟΦΟΣ *roof/ceiling* plan (not "upper
   floor"), ΤΟΜΗ section, ΟΨΗ elevation, ΑΞΟΝΟΜΕΤΡΙΚΟ axonometric. No section supplied => floor levels are [A]; say so.
3. **Never remove a building because the drawings do not show it.** Drawings are older than the OSM footprint. Krokos: the
   Administration building (in the car park at the top-left of the sheets) was built after the publication - it stays, with an
   "OSM, newer than the sheets" note. Only the museum itself is corrected against the sheets.
4. **Every door/window goes through an occupancy registry** (see 5). Never place windows first and doors after.
5. **Do not trust a render.** Run the numeric checks (section 6) after every rebuild; look at the plan overlay, not only at 3-D views.

## 1. Source order

1. Published plans / sections / axonometric of the architect (monograph, journal, museum site) - ground truth.
2. OSM building relation (outline, levels) + Esri aerial for the footprint and for buildings newer than the drawings.
3. Official areas (museum / ministry): sanity-check the modelled areas (Krokos exhibition area matched to ~1 %).
4. Photographs for heights, materials, band rhythm, facade openings ([A] unless a scale is visible).
5. Press text for dates, levels, climate, structure.

## 2. Registering a sheet to the model frame

Model frame: metres, X = u, Y = v, grid rotated to the building (`ANG_MAIN` from true east), origin at a surveyed lat/lon.
Sheets are usually rotated 90/180 deg and sometimes mirrored against that frame - find out which:

1. `scripts/slice_ifc.py model.ifc 1.2 out.png` - cut the existing model at 1.2 m, saves `out.png.pkl` (cut segments).
2. `scripts/fit_sheet.py sheet.jpg out.png.pkl fit.npy` - Nelder-Mead on scale / offset / small rotation, minimising the
   distance of wall mid-points to thick ink. Seed scale from building width / pixel width. Handedness check: drawing-down = +u
   and drawing-right = +v is a pure rotation; a mirror needs an explicit flip - test both.
3. `scripts/overlay_slice.py sheet.jpg out.png.pkl fit.npy overlay.png` - eyeball it. Mean error 0.5-0.7 m against an OSM
   footprint is normal (Krokos: 6.904 px/m, rotation -0.004 rad).
4. Other sheets of the same set (basement, roof plan): `scripts/sheet_shift.py ref.jpg other.jpg` gives a pure pixel shift
   (they are separate scans). Verify the sign with an overlay.
5. Write the frame into the generator once: `PXS, PX0, PY0`, `v = (x-PX0)/PXS`, `u = (y-PY0)/PXS`, and a helper `R(x0,y0,x1,y1)`
   that converts pixel rectangles to model rectangles, snapped to 5 cm.

## 3. Getting geometry out of a scanned sheet

* **Line weight is the best classifier.** Cut walls are drawn thick (>= 3 px at ~1280 px wide), everything else (site, furniture,
  paving, roof lines) is 1 px. `ink = gray < 120; thick = dilate(erode(ink, 3x3), 3x3)` leaves the building. Save this mask
  as a PNG next to the generator (`drawings/mask_*_walls.png`).
* `scripts/trace_walls.py` extracts axis-aligned wall rectangles (opening with 1xL / Lx1 kernels, label, bounding boxes). Good for
  *checking* a hand-built plan, too noisy to feed the generator directly (text, site items).
* **Basement / unlabelled rooms:** close the thick mask (15x15), fill holes, open (9x9), keep large components. Gave the full SX2
  footprint in one step - use it as the footprint mask instead of tracing the outline by hand.
* **Rooms:** read them by eye on zoomed crops with a pixel grid (`scripts/crop_grid.py sheet x0 y0 x1 y1 scale out.png`, grid every
  25 px) and write them as `R(x0,y0,x1,y1)` rectangles. Reuse the same pixel number for shared edges (otherwise slivers).
  The generator removes default-fill slivers thinner than 0.7 m.
* **Doors = gaps.** For every boundary segment compute the fraction covered by thick ink (`wall_coverage`): below 30 % the
  partition is open plan (no wall); uncovered runs of 0.9-5 m inside a built wall become openings (door leaf if <= 2.4 m or on the
  envelope, open passage otherwise). This replaced a hand-typed door list and found every passage the sheet draws.
* Sheet legends mean different things on different sheets (Krokos label 7 = tall exhibition halls on SX3 but "ceiling" on SX4).
  Name zones by what you can see, keep the sheet label in the name or `long` description, flag interpretations [A].
* The axonometric is for *form*, not measurement: use it to confirm massing, which masses are tall, where courts/colonnades
  are, stairs and lanterns. Match a camera to it (`Cam - axo match`) and compare side by side.

## 4. Generating the IFC (IfcOpenShell, no GUI)

Pin `ifcopenshell==0.9.0.post1` (0.8 lacks `api.feature`). Pattern used by all models: spatial tree (Project > Site > Building >
Storeys), materials + styles, then elements by class; `make()` wrapper assigns representation, placement, containment, material.
Krokos-specific engine (reusable): paint rectangular zones on a 0.1 m grid in drawing order -> label raster -> boundary segments
between labels -> walls (envelope stack: plinth / brick / concrete band / clerestory; interior partitions), slabs, roofs, spaces.

Rules that stop render artefacts:
* walls along one axis run through corners, walls along the other stop short (no coplanar overlapping faces / black streaks);
* slab and roof polygons are inset 3 cm from the walls; slabs at `e - SLAB .. e`, roofs at `T .. T+ROOF_T`;
* IfcSpace goes in with `aggregate` to its storey, not `spatial.assign_container`;
* open courts: paving slab + IfcSpace EXTERNAL, no roof; sunken courts: floor at the lower storey, retaining walls from the lower
  footprint mask;
* footprint = union of the zone rectangles, **not** a single outline polygon - an outline silently fills enclosed open slots
  (Krokos: the strip between the court and the gate wall became a fake "back-of-house" room);
* georeference with EPSG:2100 (Greek Grid): `pyproj` for E/N, grid rotation from a 100 m step along the local X axis.

## 5. Doors and windows without overlaps

* Keep a registry `OCC[(building, segment)] = [(a, b, z0, z1)]` of every opening along a wall segment. `open_seg()` and
  `add_window()` refuse anything within `MARGIN` (0.35 m) of an existing opening and anything within 0.2 / 0.6 m of a wall end.
* **Order: gate and doors first, windows last.** v1 of Krokos and the Administration building placed windows first, then doors at a
  fixed offset: 3 doors landed on windows.
* A thick wall made of two leaves (the Krokos gate wall) has two envelope faces: cut both, put the door in one only.
* A wall stacked from plinth / brick / band pieces needs one opening per piece but only one filling - the others are legal
  unfilled voids; check *fillings without voids* instead.
* Each IfcDoor/IfcWindow must fill an IfcOpeningElement (`add_filling`), and each opening must void its host (`add_feature`).

## 6. QA - run after every rebuild (`build.sh` does all of it)

| check | tool | pass |
|---|---|---|
| schema + all shapes tessellate | `validate.py` | 0 issues |
| no overlapping doors / windows / openings, no orphan fillings | `scripts/check_openings.py model.ifc` | 0 / 0 / 0 |
| walls sit on drawn walls | `scripts/qa_plan_overlay.py model.ifc sheet.jpg out.png PXS,PX0,PY0` | mean < 0.5 m, >= 70 % within 0.5 m |
| roof profile not flat | `scripts/check_roof_levels.py model.ifc` | >= 5 levels, hall deck >= 1.7 x link, skylight bays present |
| areas vs official figures | print from generator | within ~2 % |
| model vs axonometric / 3-D map views | camera-matched renders (`g3d_camera.py`, `compare_g3d.py`) next to the reference | same massing, tier steps, roof boxes, lanterns |

Krokos calibration: v1 (leaflet + OSM) 0.70 m mean / 56 % within 0.5 m; v2 (sheets) 0.43 m / 75 %. The remaining 25 % is mostly
thin partitions and curved/diagonal walls that the rectangle zones cannot represent.

## 7. Bonsai headless (Blender 5.x with the Bonsai extension installed)

```
Blender -b --python scripts/bonsai_project.py -- raw.ifc out.ifc out.blend [--render dir camera-name-fragment ...]
```
* The script loads the IFC through `bpy.ops.bim.load_project`, saves through `bpy.ops.bim.save_project` and stores the IFC path
  **relative** (`use_relative_project_path`, `tool.Ifc.set_path(basename)`) so the pair can be moved together.
* Save the empty `.blend` first, otherwise the relative link cannot be written.
* Presentation objects (cameras, sun, world) live in a plain collection "Presentation (not IFC)"; hide IfcSpace and
  IfcOpeningElement for renders.
* With the pip `bpy` module instead of the desktop app use `bonsai_boot.py` (enables Bonsai under `RestrictBlend`; needs Bonsai
  source on the add-on path) - fiddly, prefer the desktop app.
* Cycles CPU 16-24 samples at 60 % is enough for a check sheet (3 s per frame on an Apple-silicon laptop).

## 8. Deliverable checklist

- [ ] `.ifc`, `.blend` (relative link), generator folder/zip with README (what is [F], what is [A], sources, how to rebuild)
- [ ] render sheet (aerial x2, axo-matched, a court/interior, a facade) and the plan overlay PNG
- [ ] QA numbers in the README (overlap pairs, overlay error, areas)
- [ ] list of known gaps (no sections, interpreted legends, unmodelled partitions)

See `references/krokos_case_study.md` for the numbers and mistakes of the first calibration, and
`references/krokos_gen_ifc.py.txt` / `krokos_plan.py.txt` for the full working generator (zone engine, opening registry, gap detection).
