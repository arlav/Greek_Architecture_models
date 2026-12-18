#!/bin/sh
# Rebuild the museum: IFC (IfcOpenShell) -> Bonsai in desktop Blender -> .blend + renders, then QA.
# env: PY = python with ifcopenshell==0.9.0.post1 shapely scipy pillow pyproj matplotlib ; BLENDER = Blender 5.x with the Bonsai extension
set -e
cd "$(dirname "$0")"
PY=${PY:-python3}
BLENDER=${BLENDER:-"/Applications/Blender 5.2.app/Contents/MacOS/Blender"}
OUT=${OUT:-..}
RAW=$(mktemp -d)/krokos_raw.ifc
$PY gen_ifc.py "$RAW"
"$BLENDER" -b --python bonsai_project.py -- "$RAW" "$OUT/Museum_of_Byzantine_Culture_Krokos_v3.ifc" "$OUT/Museum_of_Byzantine_Culture_Krokos_v3.blend" ${RENDER:+--render "$OUT/renders"}
$PY check_roof_levels.py "$OUT/Museum_of_Byzantine_Culture_Krokos_v3.ifc"
$PY check_openings.py "$OUT/Museum_of_Byzantine_Culture_Krokos_v3.ifc"
$PY validate.py "$OUT/Museum_of_Byzantine_Culture_Krokos_v3.ifc"
$PY qa_plan_overlay.py "$OUT/Museum_of_Byzantine_Culture_Krokos_v3.ifc" drawings/KROKOS-DHM-KTIRIA-SX3-1.jpg "$OUT/qa_plan_overlay_gf.png"
