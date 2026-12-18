"""Google Maps 3-D URL camera -> camera in the model frame (X = u, Y = v, Z up).
URL fragment  @lat,lon,{a}a,35y,{h}h,{t}t :  lat/lon = CAMERA ground position, a = camera altitude a.s.l. (m), 35y = vertical FOV, h = compass heading, t = tilt from nadir.
Pure python (no bpy) so it can be tested; bonsai_project.py turns the result into Blender cameras."""
import math, json, os
LAT0, LON0, ANG = 40.6240, 22.9550, 29.0          # model origin and grid rotation (see gen_ifc.py)
KY, KX = 111046.6, 84622.9                          # metres per degree at this latitude

def ll_to_uv(lat, lon):
    dE, dN = (lon - LON0) * KX, (lat - LAT0) * KY
    a = math.radians(ANG)
    return dE * math.cos(a) + dN * math.sin(a), -dE * math.sin(a) + dN * math.cos(a)

SITE_ELEV = 20.0        # m a.s.l. of the entrance-court floor (model Z = 0)  [A]

def cam_from_g3d(e, site_elev=SITE_ELEV):
    """lat/lon = camera ground position, a = camera altitude a.s.l., h = compass heading, t = tilt from nadir (0 = straight down)"""
    u, v = ll_to_uv(e["lat"], e["lon"])
    h, t = math.radians(e["h"]), math.radians(e["t"])
    dE, dN = math.sin(h), math.cos(h)
    a = math.radians(ANG)
    du, dv = dE * math.cos(a) + dN * math.sin(a), -dE * math.sin(a) + dN * math.cos(a)
    H = e["a"] - site_elev
    ground = H * math.tan(t)                                   # horizontal distance from camera to where the optical axis hits Z = 0
    return (u, v, H), (u + du * ground, v + dv * ground, 0.0), 12.0 / math.tan(math.radians(17.5))

def load(path=None):
    path = path or os.path.join(os.path.dirname(__file__), "references", "g3d_cameras.json")
    return {k: v for k, v in json.load(open(path)).items() if not k.startswith("_")}

if __name__ == "__main__":
    for k, e in load().items():
        loc, tgt, lens = cam_from_g3d(e)
        print(k, "cam", tuple(round(x, 1) for x in loc), "target", tuple(round(x, 1) for x in tgt), "lens", round(lens, 1))
