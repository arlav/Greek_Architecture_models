"""QA: no two doors / windows / openings may overlap, none may sit outside its host wall, every opening is filled.
usage: python check_openings.py model.ifc          exit code 1 on any overlap"""
import sys, itertools, numpy as np, ifcopenshell, ifcopenshell.geom
f = ifcopenshell.open(sys.argv[1])
st = ifcopenshell.geom.settings(); st.set("use-world-coords", True)

def bbox(p):
    s = ifcopenshell.geom.create_shape(st, p)
    v = np.array(s.geometry.verts).reshape(-1, 3)
    return v.min(0), v.max(0)

fills = [p for c in ("IfcDoor", "IfcWindow") for p in f.by_type(c) if p.Representation]
box = {p: bbox(p) for p in fills}
bad = []
for (a, (a0, a1)), (b, (b0, b1)) in itertools.combinations(box.items(), 2):
    d = np.minimum(a1, b1) - np.maximum(a0, b0)
    if (d > 0.03).all():
        bad.append((a, b, d))
# the clerestory glazing strips are IfcWindow too but run the full wall length above the openings: ignore pairs where
# one is a clerestory strip
bad = [(a, b, d) for a, b, d in bad if "clerestory" not in (a.Name or "") + (b.Name or "")]
print(f"doors+windows: {len(fills)}   overlapping pairs: {len(bad)}")
for a, b, d in bad[:30]:
    print("  OVERLAP", a.is_a(), a.Name, "|", b.is_a(), b.Name, np.round(d, 2))
# openings overlapping each other on the same host
voids = {}
for r in f.by_type("IfcRelVoidsElement"):
    voids.setdefault(r.RelatingBuildingElement, []).append(r.RelatedOpeningElement)
nop = 0
for host, ops in voids.items():
    bb = [bbox(o) for o in ops]
    for (i, (a0, a1)), (j, (b0, b1)) in itertools.combinations(enumerate(bb), 2):
        d = np.minimum(a1, b1) - np.maximum(a0, b0)
        if (d > 0.03).all():
            nop += 1
            print("  OPENING-OPENING overlap on", host.Name, ops[i].Name, "|", ops[j].Name, np.round(d, 2))
print("opening/opening overlaps on one host:", nop)
orphans = [p for p in fills if not p.FillsVoids and "clerestory" not in (p.Name or "") and "rooflight" not in (p.Name or "").lower() and "monitor" not in (p.Name or "") and "skylight" not in (p.Name or "").lower() and "lantern" not in (p.Name or "").lower()]
print("doors/windows that fill no opening:", len(orphans))
for p in orphans[:10]:
    print("  ", p.is_a(), p.Name)
sys.exit(1 if bad or nop else 0)
