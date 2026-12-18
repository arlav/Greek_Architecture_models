# Museum of Byzantine Culture (Krokos) - generator v3 (v2 + tectonic roof system), corrected against the published sheets

Rebuilds `../Museum_of_Byzantine_Culture_Krokos_v3.ifc` / `.blend`.

    PY=<python with ifcopenshell==0.9.0.post1 shapely scipy pillow pyproj matplotlib> RENDER=1 ./build.sh

`build.sh`: `gen_ifc.py` (IfcOpenShell) -> `bonsai_project.py` (desktop Blender 5.x + Bonsai, headless; saves IFC + .blend with a
relative link, renders) -> `check_openings.py`, `validate.py`, `qa_plan_overlay.py`.

- `drawings/` - sheets SX1 (axo), SX2 (basement), SX3 (ground floor), SX4 (roof plan) and the two masks derived from them
- `plan.py` - zones as pixel rectangles on SX3 `R(x0,y0,x1,y1)`, frame fit (6.904 px/m), basement mask, wall-coverage test. Edit here.
- `gen_ifc.py` - walls, slabs, roofs, courts, spaces, stairs, rooflights; opening registry; doors from gaps in the sheet's thick-wall line

## What changed from v1 (`../one_shot_wrong_model`)
- Rooms, halls, entrance court, sunken court, gate wall: re-read from SX3 (v1: leaflet + OSM only). Basement footprint from SX2.
- No invented upper floor (SX4 is a roof plan). All floors +-0.00 [A] until sections are found.
- Doors are the gaps the sheet draws (26), walls exist only where the sheet draws cut walls; no hand-typed door list.
- Door/window overlaps: 3 in v1 (main entrance, wing entrance, Administration entrance) -> 0, enforced by an occupancy registry and `check_openings.py`.
- Administration building kept (newer than the sheets); its entrance now placed before its windows.
- New: stair to the basement, gate steps, pyramid rooflights (auditorium, room 9, SE pavilion), sunken court at basement level,
  basement perimeter retaining wall, georeferencing retained (EPSG:2100).

## QA
overlapping door/window pairs 0; schema issues 0; plan overlay on SX3: mean 0.43 m, 75 % of wall mid-points within 0.5 m (v1: 0.70 m, 56 %).
`../qa_plan_overlay_gf.png` shows model cuts over the ground-floor sheet; `../Museum_of_Byzantine_Culture_v3_renders.png` the render sheet.

## v3: tectonics (see `.claude/skills/krokos-museum-tectonics`)
v2 matched the plans but was flat (all roofs within 4 m, 5 cm ribs). v3 reads the construction logic from the Google 3-D views (`references/g3d_*.png`)
and the roof plan: volume tiers (`plan.TIER`), hall bars with parapet / cornice / two continuous concrete rims / sawtooth skylight bays
(`plan.HALL_ROOF`), the long gallery as a hall bar, truncated glazed hip lanterns, auditorium lantern tower, court arcade, south canopy.
QA: `check_roof_levels.py` (8 roof levels, hall deck 8.4 m vs links 3.6-3.9 m, rim tops 9.6 m, relief 6.0 m; v2: relief 3.9 m, no rims),
`compare_g3d.py` + `g3d_camera.py` (cameras rebuilt from the Google Maps URL parameters). Overlaps 0, schema issues 0, plan overlay 0.43 m / 73 %.
