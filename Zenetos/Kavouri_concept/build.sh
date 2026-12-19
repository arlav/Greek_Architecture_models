#!/bin/bash
# python with shapely + ifcopenshell(>=0.8) + numpy  /  Blender 4.x or 5.x
PY=${PY:-python3}; BLENDER=${BLENDER:-"/Applications/Blender 5.2.app/Contents/MacOS/Blender"}; OUT=${OUT:-..}
cd "$(dirname "$0")"; TMP=$(mktemp -d)
$PY extract_context.py "$OUT/Zenetos_Kavouri_House.ifc" context_existing.json
$PY design_kavouri.py $TMP/parts.json && $PY check_grammar.py $TMP/parts.json || exit 1
$PY emit_ifc.py $TMP/parts.json "$OUT/Zenetos_Kavouri_Sketch_Concept.ifc"
$PY -c "import ifcopenshell,ifcopenshell.validate as v,logging;f=ifcopenshell.open('$OUT/Zenetos_Kavouri_Sketch_Concept.ifc');l=v.json_logger();v.validate(f,l);print('IFC schema issues:',len(l.statements))"
SAMPLES=${SAMPLES:-48} "$BLENDER" -b --python emit_blend.py -- $TMP/parts.json "$OUT/Zenetos_Kavouri_Sketch_Concept.blend" ${RENDER:+renders}
