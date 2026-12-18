"""QA for the roof profile ("is the model flat?"): distinct roof levels, step heights between tiers, sawtooth-bay / lantern counts.
usage: python check_roof_levels.py model.ifc [building-name-fragment]      exit 1 when the profile is too flat
A building with halls, towers or lanterns should show >= 5 distinct roof levels and hall deck >= 1.7x the link-roof height."""
import sys, numpy as np, ifcopenshell, ifcopenshell.geom, collections
f = ifcopenshell.open(sys.argv[1]); frag = sys.argv[2] if len(sys.argv) > 2 else "Museum"
st = ifcopenshell.geom.settings(); st.set("use-world-coords", True)
def top(p):
    v = np.array(ifcopenshell.geom.create_shape(st, p).geometry.verts).reshape(-1, 3); return v[:, 2].max()
def in_building(p):
    c = p
    while c is not None:
        for r in (getattr(c, "ContainedInStructure", None) or []):
            c = r.RelatingStructure; break
        else:
            for r in (getattr(c, "Decomposes", None) or []): c = r.RelatingObject; break
            else: return False
        if c.is_a("IfcBuilding"): return frag.lower() in (c.Name or "").lower()
        if c.is_a("IfcSite"): return False
    return False
roofs = {}
for s in f.by_type("IfcSlab"):
    if s.PredefinedType == "ROOF" and s.Representation and in_building(s) and "canopy" not in (s.Name or "").lower():
        roofs[s.Name] = top(s)
levels = sorted(set(round(z * 2) / 2 for z in roofs.values()))
print("roof slab top levels (0.5 m clusters):", levels)
hall = [z for n, z in roofs.items() if n.startswith("Hall")]; low = [z for n, z in roofs.items() if any(k in n for k in ("link", "passage", "Arcade", "corridor", "colonnade"))]
mon = [p for p in f.by_type("IfcWall") if "sawtooth back wall" in (p.Name or "")]
rims = [p for p in f.by_type("IfcBeam") if "roof rim beam" in (p.Name or "")]
lan = [p for p in f.by_type("IfcWall") if "lantern tower" in (p.Name or "")]
par = [p for p in f.by_type("IfcWall") if "roof parapet" in (p.Name or "") and in_building(p)]
print(f"halls: {len(hall)}  rim beams: {len(rims)}  sawtooth skylight bays: {len(mon)}  lantern towers/kerbs: {len(lan)}  parapet pieces: {len(par)}")
top_all = max([top(p) for p in rims] + list(roofs.values())) if roofs else 0
print(f"lowest roof {min(roofs.values()):.1f}  hall deck {np.mean(hall) if hall else 0:.1f}  rim tops {top_all:.1f}  total relief {top_all - min(roofs.values()):.1f} m")
ok = len(levels) >= 5 and hall and low and np.mean(hall) >= 1.7 * np.mean(low) and len(mon) >= 3 * len(hall) and len(rims) >= 2 * len(hall)
print("PROFILE OK" if ok else "PROFILE TOO FLAT"); sys.exit(0 if ok else 1)
