"""Extract plan polygons of the existing reconstruction (Zenetos_Kavouri_House.ifc) as context for the concept model.
usage: python extract_context.py ../Zenetos_Kavouri_House.ifc context_existing.json"""
import sys, json, numpy as np, ifcopenshell, ifcopenshell.geom as g
from shapely.geometry import Polygon, MultiPoint
from shapely.ops import unary_union
f = ifcopenshell.open(sys.argv[1]); st = g.settings(); st.set("use-world-coords", True)
def shape(e):
    s = g.create_shape(st, e); v = np.array(s.geometry.verts).reshape(-1, 3); t = np.array(s.geometry.faces).reshape(-1, 3); return v, t
out = {"slabs": {}, "walls": []}
for e in f.by_type("IfcSlab"):
    if e.Name in ("Main floor slab", "Roof slab"):
        v, t = shape(e); polys = []
        for a, b, c in t:
            n = np.cross(v[b] - v[a], v[c] - v[a])
            if n[2] > 1e-6 and abs(n[2]) > 0.9 * np.linalg.norm(n):
                p = Polygon(v[[a, b, c]][:, :2])
                if p.area > 1e-6: polys.append(p)
        u = unary_union(polys).buffer(0.01).buffer(-0.01)
        if u.geom_type == "MultiPolygon": u = max(u.geoms, key=lambda x: x.area)
        out["slabs"][e.Name] = dict(poly=[list(map(float, p)) for p in u.simplify(0.02).exterior.coords][:-1],
                                    z0=float(v[:, 2].min()), z1=float(v[:, 2].max()))
for e in list(f.by_type("IfcWall")) + list(f.by_type("IfcCurtainWall")):
    if "blade" in e.Name.lower() or "Retaining" in e.Name: continue
    v, _ = shape(e); r = MultiPoint(v[:, :2]).minimum_rotated_rectangle
    out["walls"].append(dict(name=e.Name, cls=e.is_a(), poly=[list(map(float, p)) for p in r.exterior.coords][:-1],
                             z0=float(v[:, 2].min()), z1=float(v[:, 2].max())))
json.dump(out, open(sys.argv[2], "w"), indent=1)
print({k: (list(v) if isinstance(v, dict) else len(v)) for k, v in out.items()})
