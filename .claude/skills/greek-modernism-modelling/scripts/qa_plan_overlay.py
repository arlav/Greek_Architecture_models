"""QA: slice an IFC at a height, overlay the cut lines on a plan sheet and score how well walls sit on drawn walls.
usage: python qa_plan_overlay.py model.ifc sheet.jpg out.png PXS,PX0,PY0 [z=1.2] [dx dy]
  PXS,PX0,PY0 = sheet pixels per metre and the pixel of model (u,v)=(0,0); (x = PX0 + PXS*v, y = PY0 + PXS*u) - from fit_sheet.py
  dx dy = shift of this sheet onto the registered sheet
score = mean distance (px, capped at 15) from model wall mid-points to the nearest thick ink; lower is better."""
import sys, numpy as np, ifcopenshell, ifcopenshell.geom, multiprocessing
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
ifc, sheet, out = sys.argv[1:4]
class P: pass
P.PXS, P.PX0, P.PY0 = map(float, sys.argv[4].split(","))
z = float(sys.argv[5]) if len(sys.argv) > 5 else 1.2
dx, dy = (int(sys.argv[6]), int(sys.argv[7])) if len(sys.argv) > 7 else (0, 0)
f = ifcopenshell.open(ifc)
st = ifcopenshell.geom.settings(); st.set("use-world-coords", True)
it = ifcopenshell.geom.iterator(st, f, multiprocessing.cpu_count())
segs = {}
if it.initialize():
    while True:
        sh = it.get(); e = f.by_id(sh.id)
        if e.is_a() in ("IfcWall", "IfcColumn", "IfcWindow", "IfcDoor"):
            v = np.array(sh.geometry.verts).reshape(-1, 3); t = np.array(sh.geometry.faces).reshape(-1, 3)
            for tri in v[t]:
                d = tri[:, 2] - z; pts = []
                for a, b in ((0, 1), (1, 2), (2, 0)):
                    if d[a] * d[b] < 0:
                        s = d[a] / (d[a] - d[b]); pts.append(tri[a][:2] + s * (tri[b][:2] - tri[a][:2]))
                if len(pts) == 2: segs.setdefault(e.is_a(), []).append(pts)
        if not it.next(): break
img = Image.open(sheet).convert("RGB"); A = np.array(img.convert("L"))
ink = ndi.binary_dilation(ndi.binary_erosion(A < 120, np.ones((3, 3))), np.ones((3, 3)))
dt = ndi.distance_transform_edt(~ink)
def px(p):   # (x, y) of the model frame = (u, v)
    return P.PX0 + P.PXS * p[1] - dx, P.PY0 + P.PXS * p[0] - dy
d = ImageDraw.Draw(img)
col = {"IfcWall": (255, 0, 0), "IfcWindow": (0, 120, 255), "IfcDoor": (0, 190, 0), "IfcColumn": (255, 0, 255)}
mids = []
for k, l in segs.items():
    for a, b in l:
        d.line([px(a), px(b)], fill=col[k], width=1)
        if k == "IfcWall": mids.append(px((np.array(a) + np.array(b)) / 2))
mids = np.array(mids)
# only wall pieces that fall inside the museum block of the sheet (the Administration building is not drawn)
ok = (mids[:, 0] > 380) & (mids[:, 0] < 1120) & (mids[:, 1] > 150) & (mids[:, 1] < 780)
dd = ndi.map_coordinates(dt, [mids[ok, 1], mids[ok, 0]], order=1)
print(f"wall mid-points: {ok.sum()}   mean distance to drawn wall: {np.minimum(dd, 15).mean():.2f} px = {np.minimum(dd, 15).mean() / P.PXS:.2f} m"
      f"   within 0.5 m: {(dd < 0.5 * P.PXS).mean() * 100:.0f} %")
img.save(out)
