"""IFC4 emitter (IfcOpenShell >= 0.8):  python emit_ifc.py parts.json out.ifc
Every Part becomes a typed IfcElement with a tessellated body, a surface style, a material and a pset 'ZK_Grammar' (rule, group, confidence, parameters)."""
import sys, json
import ifcopenshell, ifcopenshell.api as api

data = json.load(open(sys.argv[1]))
f = api.run("project.create_file", version="IFC4")
proj = api.run("root.create_entity", f, ifc_class="IfcProject", name="Kavouri house - concept from the Zenetos sketch [AI-generated concept]")
proj.Description = "AI-generated concept (Claude) interpreting a 1959 Zenetos sketch; not a documented design, dimensions assumed."
api.run("unit.assign_unit", f)
ctx = api.run("context.add_context", f, context_type="Model")
body = api.run("context.add_context", f, context_type="Model", context_identifier="Body", target_view="MODEL_VIEW", parent=ctx)
pp = api.run("pset.add_pset", f, product=proj, name="ZK_Status")
api.run("pset.edit_pset", f, pset=pp, properties={"Status": "AI-generated concept", "Generator": "Claude (Anthropic) via tectonic-grammar", "Note": "AI-generated concept (Claude) interpreting a 1959 Zenetos sketch; not a documented design, dimensions assumed."})
site = api.run("root.create_entity", f, ifc_class="IfcSite", name="Kavouri hillside (local frame, X east, Y north)")
bld = api.run("root.create_entity", f, ifc_class="IfcBuilding", name="House at Kavouri - concept")
api.run("aggregate.assign_object", f, products=[site], relating_object=proj)
api.run("aggregate.assign_object", f, products=[bld], relating_object=site)
stor = {}
for name, z in (("Supports and ground", -9.0), ("Main floor", 0.0), ("Roof", 3.05)):
    st = api.run("root.create_entity", f, ifc_class="IfcBuildingStorey", name=name); st.Elevation = z
    api.run("aggregate.assign_object", f, products=[st], relating_object=bld); stor[name] = st

COL = {"concrete": (.62, .61, .58), "concrete_dark": (.40, .39, .37), "concrete_board": (.70, .69, .65), "steel": (.07, .08, .09),
       "steel_plate": (.46, .48, .47), "timber": (.55, .36, .20), "glass": (.55, .75, .85), "wall_white": (.86, .85, .80), "terrain": (.45, .45, .34)}
MATNAME = {"concrete": "Concrete, exposed", "concrete_dark": "Concrete, exposed (beam)", "concrete_board": "Board-marked concrete", "steel": "Steel, dark painted",
           "steel_plate": "Steel plate, painted", "timber": "Timber slats", "glass": "Glass", "wall_white": "Plaster, white", "terrain": "Earth"}
mats, styles = {}, {}
for k in COL:
    mats[k] = api.run("material.add_material", f, name=MATNAME[k], category="concrete" if k.startswith("concrete") else "steel" if k.startswith("steel") else "wood" if k == "timber" else "glass" if k == "glass" else "plaster" if k == "wall_white" else "undefined")
    st = api.run("style.add_style", f, name=MATNAME[k])
    api.run("style.add_surface_style", f, style=st, ifc_class="IfcSurfaceStyleShading",
            attributes={"SurfaceColour": {"Name": None, "Red": COL[k][0], "Green": COL[k][1], "Blue": COL[k][2]}, "Transparency": 0.7 if k == "glass" else 0.0})
    styles[k] = st

def storey_of(p):
    n = p["name"]
    if p["group"] in ("00 Datum", "10 Supports") and "post" not in n.lower(): return None if p["group"] == "00 Datum" else stor["Supports and ground"]
    if any(k in n for k in ("(C2)", "Roof", "Slatted", "Box bracket", "C2")): return stor["Roof"]
    return stor["Main floor"]

counts = {}
for p in data["parts"]:
    el = api.run("root.create_entity", f, ifc_class=p["cls"], name=p["name"], predefined_type=p["predef"]) if p["predef"] else api.run("root.create_entity", f, ifc_class=p["cls"], name=p["name"])
    if p["predef"] == "USERDEFINED": el.ObjectType = p["name"].split(" (")[0]
    pts = f.createIfcCartesianPointList3D([tuple(float(c) for c in v) for v in p["V"]])
    fs = f.createIfcTriangulatedFaceSet(pts, None, p["cls"] != "IfcGeographicElement", [tuple(i + 1 for i in t) for t in p["F"]], None)
    rep = f.createIfcShapeRepresentation(body, "Body", "Tessellation", [fs])
    api.run("geometry.assign_representation", f, product=el, representation=rep)
    api.run("geometry.edit_object_placement", f, product=el)
    api.run("style.assign_representation_styles", f, shape_representation=rep, styles=[styles[p["mat"]]])
    api.run("material.assign_material", f, products=[el], material=mats[p["mat"]])
    sp = storey_of(p)
    api.run("spatial.assign_container", f, products=[el], relating_structure=sp if sp else site)
    ps = api.run("pset.add_pset", f, product=el, name="ZK_Grammar")
    props = {"Status": "AI-generated concept", "Rule": p["rule"], "Group": p["group"], "Confidence": {"S": "sketch", "P": "published plan", "A": "assumed"}.get(p["tag"], p["tag"])}
    for k, v in p["props"].items():
        if isinstance(v, (int, float)): props[k] = float(v)
        elif isinstance(v, str): props[k] = v
    api.run("pset.edit_pset", f, pset=ps, properties=props)
    counts[p["cls"]] = counts.get(p["cls"], 0) + 1
f.write(sys.argv[2]); print("wrote", sys.argv[2], counts)
