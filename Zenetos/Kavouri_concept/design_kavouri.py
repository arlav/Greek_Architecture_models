"""Apply the cantilever grammar (see .claude/skills/tectonic-grammar) to the Kavouri sketch.  python design_kavouri.py parts.json"""
import sys, json, math, numpy as np
from shapely.geometry import Polygon, box
from shapely import affinity
import spec as K
from tgrammar import *

D = Design()
fr = Frame(K.SPINE_ORIGIN, K.SPINE_ANG)
fall = np.array([math.cos(math.radians(K.FALL_DEG)), math.sin(math.radians(K.FALL_DEG))])
def ground(x, y):
    d = (np.array([x, y]) - fr.o) @ fall
    lin = K.Z_GROUND_O - K.SLOPE * d
    return softmin(lin, K.Z_PLATFORM, 1.2) + 0.18 * math.sin(0.55 * x + 0.8) * math.cos(0.42 * y - 0.3)

ctx = json.load(open("context_existing.json"))

# =================================================================== R0 Datum : terrain
nx, ny, L = 33, 33, 22.0
V, F = [], []
for i in range(nx):
    for j in range(ny):
        s, t = -L + 2 * L * i / (nx - 1) + 3.0, -L + 2 * L * j / (ny - 1)
        x, y = fr.xy(s, t); V.append((float(x), float(y), float(ground(x, y))))
for i in range(nx - 1):
    for j in range(ny - 1): F += quad(i * ny + j, (i + 1) * ny + j, (i + 1) * ny + j + 1, i * ny + j + 1)
D.add("Terrain (slope)", "IfcGeographicElement", "TERRAIN", "terrain", (V, F), "R0 datum", "00 Datum", "A",
      slope=K.SLOPE, fall_deg=K.FALL_DEG)

# =================================================================== R4 Fold : C1 keel plate
def Dfun(s):
    if s <= K.C1_FULCRUM:
        u = (s - K.C1_S0) / (K.C1_FULCRUM - K.C1_S0); return K.C1_D_ROOT + (K.C1_D_FUL - K.C1_D_ROOT) * smooth(u)
    u = (s - K.C1_FULCRUM) / (K.C1_S1 - K.C1_FULCRUM)
    return K.C1_D_TIP + (K.C1_D_FUL - K.C1_D_TIP) * (1 - u ** 1.5)       # moment-shaped taper
def Wfun(s): return K.C1_W0 + (K.C1_W1 - K.C1_W0) * (s - K.C1_S0) / (K.C1_S1 - K.C1_S0)
S1 = [K.C1_S0, -1.5, 0.5, K.C1_FULCRUM, 3.6, 4.8, 5.8, K.C1_S1]
st1 = [dict(s=s, prof=[(e * Wfun(s), p * Dfun(s)) for e, p in zip(K.KEEL_ETA, K.KEEL_DEPTH)]) for s in S1]
mesh, creases = fold_plate(fr, st1, 0.0, K.TDECK)
D.add("Folded floor plate - keel (C1)", "IfcSlab", "FLOOR", "concrete", mesh, "R4 fold(keel)", "20 Fold plates", "A",
      cantilever=K.C1_S1 - K.C1_FULCRUM, depth_support=K.C1_D_FUL, depth_tip=K.C1_D_TIP)
for j in range(1, len(K.KEEL_ETA) - 1):                       # crease beams: the fold's edges become beams
    pts = creases[j]
    for k, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        D.add(f"Crease beam {j} seg {k} (C1)", "IfcBeam", "BEAM", "concrete_dark", bar(a, b, 0.15, 0.22), "R4b crease->beam", "21 Crease beams", "A")
for j, side in ((0, "SE"), (len(K.KEEL_ETA) - 1, "NW")):
    pts = creases[j]
    for k, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        a2, b2 = (a[0], a[1], a[2] - 0.05), (b[0], b[1], b[2] - 0.05)
        D.add(f"Edge beam {side} seg {k} (C1)", "IfcBeam", "BEAM", "concrete_dark", bar(a2, b2, 0.16, 0.30), "R4c edge beam", "21 Crease beams", "A")

# =================================================================== R3 Supports : blades + pins + pole
zg = lambda s, t: float(ground(*fr.xy(s, t)))
blade_info = []
for nm, B in (("A", K.BLADE_A), ("B", K.BLADE_B)):
    zfoot = min(zg(B["s"], B["t0"]), zg(B["s"], B["t1"])) - K.EMBED
    m, ztop = blade(fr, B["s"], B["t0"], B["t1"], K.BLADE_T, zfoot, st1, 0.0, K.TDECK, K.BLADE_REVEAL)
    ground_z = max(zg(B["s"], B["t0"]), zg(B["s"], B["t1"]))
    D.add(f"Blade {nm} (support)", "IfcColumn", "USERDEFINED", "concrete_board", m, "R3 blade", "10 Supports", "A",
          height=ztop - zfoot, thickness=K.BLADE_T, width=B["t1"] - B["t0"], reveal=K.BLADE_REVEAL)
    blade_info.append(dict(name=nm, H=ztop - (zfoot + K.EMBED), thick=K.BLADE_T, ztop=ztop, zfoot=zfoot, ground=ground_z))
    for tt in (B["t0"] + 0.25, (B["t0"] + B["t1"]) / 2, B["t1"] - 0.25):          # steel pins across the reveal
        prof = profile_at(st1, B["s"]); zt = hull_z(prof, tt, 0.0, K.TDECK) - K.BLADE_REVEAL
        D.add(f"Pin {nm}@{tt:.2f}", "IfcMember", "USERDEFINED", "steel", bar(fr.p(B["s"], tt, zt - 0.05), fr.p(B["s"], tt, zt + K.BLADE_REVEAL + 0.12), 0.07, 0.07),
              "R3b pin (reveal)", "10 Supports", "A")
pc = fr.xy(K.POLE["s"], K.POLE["t"]); zf = float(ground(*pc)) - K.EMBED
D.add("Thin pole (support)", "IfcColumn", "COLUMN", "steel", cyl(pc, K.POLE["r"], zf, -K.TDECK - 0.15), "R3c pole", "10 Supports", "A",
      height=-K.TDECK - 0.15 - zf)
for k, s in enumerate(K.POSTS_S):                                  # deck -> roof posts
    c = fr.xy(s, -Wfun(s) + 0.35)
    D.add(f"Thin post {k+1} (deck-roof)", "IfcColumn", "COLUMN", "steel", cyl(c, 0.05, 0.0, K.ROOF_TOP - K.TROOF - 0.42), "R3d post", "10 Supports", "P")

# =================================================================== floor plate for the rest of the house
strip1 = Polygon([fr.xy(K.C1_S0, -Wfun(K.C1_S0)), fr.xy(K.C1_S1, -Wfun(K.C1_S1)), fr.xy(K.C1_S1, Wfun(K.C1_S1)), fr.xy(K.C1_S0, Wfun(K.C1_S0))])
fl = Polygon(ctx["slabs"]["Main floor slab"]["poly"]).difference(strip1.buffer(0.0))
for k, g in enumerate(getattr(fl, "geoms", [fl])):
    if g.area > 0.5:
        D.add(f"Floor plate - house {k+1}", "IfcSlab", "FLOOR", "concrete", prism_xy(list(g.exterior.coords)[:-1], -K.TDECK, 0.0), "R4d flat plate", "20 Fold plates", "P")

# =================================================================== R5 RailSeat on C1
def zone1(x, y):
    s, t = fr.st(x, y)
    return box_zone(t, -1.95, 1.95, 1.0) if s > K.C1_S1 - 0.06 else 0.0
Wt = Wfun(K.C1_S1)
path1 = [fr.xy(-0.3, -Wfun(-0.3)), fr.xy(K.C1_S1, -Wt), fr.xy(K.C1_S1, Wt), fr.xy(3.3, Wfun(3.3))]
mesh, samples = rail_seat(path1, fr.xy(2.0, 0.0), 0.0, zone1, step=0.1, **K.RAIL)
D.add("Rail-seat C1 (guard unfolds into seat)", "IfcRailing", "USERDEFINED", "steel_plate", mesh, "R5 rail->seat", "30 Rail-seats", "S",
      seat_zone="tip edge", Hrail=K.RAIL["H"], seat_h=K.RAIL["zs"], seat_depth=K.RAIL["Lp"])
last = -9
for (p, nv, al) in samples:
    if al > math.radians(80):
        d = float(np.linalg.norm(np.array(p) - (np.array(samples[0][0]))))
        if d - last >= K.KNEE_PITCH:
            last = d; zs = K.RAIL["zs"]; Lp = K.RAIL["Lp"]
            a = (p[0] + nv[0] * (Lp - 0.04), p[1] + nv[1] * (Lp - 0.04), zs - 0.07)
            b = (p[0] - nv[0] * 0.02, p[1] - nv[1] * 0.02, zs - 0.62)
            D.add(f"Knee strut C1 {len(D.parts)}", "IfcMember", "BRACE", "steel", bar(a, b, 0.05, 0.07), "R6 knee", "31 Knees", "A")

# =================================================================== C2 : roof fold (corrugated) + rail-seat + slat box
def d2(s): return 1.0 if s <= 3.0 else 1.0 - 0.72 * smooth((s - 3.0) / (K.C2_S1 - 3.0))
def prof2(f):
    pts = [(-K.C2_W, 0.0)]
    n = int(round(2 * K.C2_W / K.RIB_PITCH)); pitch = 2 * K.C2_W / n
    for k in range(n):
        c = -K.C2_W + pitch * (k + 0.5)
        pts += [(c - K.RIB_W, 0.0), (c - K.RIB_W / 2, K.RIB_D * f), (c + K.RIB_W / 2, K.RIB_D * f), (c + K.RIB_W, 0.0)]
    return pts + [(K.C2_W, 0.0)]
S2 = [K.C2_S0, 3.0, 6.0, K.C2_S1]
st2 = [dict(s=s, prof=prof2(d2(s))) for s in S2]
mesh, cr2 = fold_plate(fr, st2, K.ROOF_TOP, K.TROOF)
D.add("Folded roof plate - ribs (C2)", "IfcSlab", "ROOF", "concrete", mesh, "R4 fold(corrugated)", "20 Fold plates", "S", ribs=(len(st2[0]["prof"]) - 2) // 4)
for j in range(len(st2[0]["prof"])):
    if st2[0]["prof"][j][1] > 0 and st2[0]["prof"][j][1] == max(p[1] for p in st2[0]["prof"][max(0, j-1):j+2]) and st2[0]["prof"][j+1][1] > 0 and False:
        pass
rib_cols = [j for j in range(1, len(st2[0]["prof"]) - 1) if st2[0]["prof"][j][1] > 0 and st2[0]["prof"][j + 1][1] > 0]
for j in rib_cols:                                       # beam = rib bottom (two points j, j+1) -> one beam per rib
    pa, pb = cr2[j], cr2[j + 1]
    mid = [tuple((np.array(a) + np.array(b)) / 2) for a, b in zip(pa, pb)]
    for k, (a, b) in enumerate(zip(mid[:-1], mid[1:])):
        D.add(f"Roof rib beam {j} seg {k}", "IfcBeam", "JOIST", "concrete_dark", bar(a, b, K.RIB_W, 0.10), "R4b crease->beam", "21 Crease beams", "S")
roof = Polygon(ctx["slabs"]["Roof slab"]["poly"])
strip2 = Polygon([fr.xy(K.C2_S0, -K.C2_W), fr.xy(K.C2_S1, -K.C2_W), fr.xy(K.C2_S1, K.C2_W), fr.xy(K.C2_S0, K.C2_W)])
rf = roof.difference(strip2)
for k, g in enumerate(getattr(rf, "geoms", [rf])):
    if g.area > 0.5:
        D.add(f"Roof plate - house {k+1}", "IfcSlab", "ROOF", "concrete", prism_xy(list(g.exterior.coords)[:-1], K.ROOF_TOP - K.TROOF, K.ROOF_TOP), "R4d flat plate", "20 Fold plates", "P")

def zone2(x, y):
    s, t = fr.st(x, y)
    return box_zone(s, 3.4, 8.4, 1.3) if t < -K.C2_W + 0.08 else 0.0
path2 = [fr.xy(1.0, -K.C2_W), fr.xy(K.C2_S1, -K.C2_W), fr.xy(K.C2_S1, K.C2_W), fr.xy(5.5, K.C2_W)]
mesh, samples2 = rail_seat(path2, fr.xy(3.0, 0.0), K.ROOF_TOP, zone2, step=0.1, **K.RAIL)
D.add("Rail-seat C2 (guard unfolds into seat)", "IfcRailing", "USERDEFINED", "steel_plate", mesh, "R5 rail->seat", "30 Rail-seats", "S",
      seat_zone="SE edge", Hrail=K.RAIL["H"], seat_h=K.RAIL["zs"], seat_depth=K.RAIL["Lp"])
last = -9
for (p, nv, al) in samples2:
    if al > math.radians(80):
        d = float(np.linalg.norm(np.array(p) - np.array(samples2[0][0])))
        if d - last >= K.KNEE_PITCH:
            last = d; zs = K.RAIL["zs"]; Lp = K.RAIL["Lp"]; z0 = K.ROOF_TOP
            a = (p[0] + nv[0] * (Lp - 0.04), p[1] + nv[1] * (Lp - 0.04), z0 + zs - 0.07)
            b = (p[0] - nv[0] * 0.02, p[1] - nv[1] * 0.02, z0 + zs - 0.62)
            D.add(f"Knee strut C2 {len(D.parts)}", "IfcMember", "BRACE", "steel", bar(a, b, 0.05, 0.07), "R6 knee", "31 Knees", "A")

B = K.BOX
D.add("Slatted box (C2 tip)", "IfcBuildingElementProxy", "USERDEFINED", "timber", slat_box(fr, B["s0"], B["s1"], B["t0"], B["t1"], K.ROOF_TOP - 0.30, K.ROOF_TOP - 0.30 + B["h"]),
      "R7 end box", "40 End boxes", "S")
for t in (-0.6, 0.6):                                                 # brackets tying the box to the roof plate
    D.add(f"Box bracket {t:+.1f}", "IfcMember", "BRACE", "steel", bar(fr.p(K.C2_S1 - 0.8, t, K.ROOF_TOP - 0.36), fr.p(B["s0"] + 0.8, t, K.ROOF_TOP - 0.36), 0.06, 0.10), "R7b bracket", "40 End boxes", "A")

# =================================================================== context (existing reconstruction, not part of the design)
for w in ctx["walls"]:
    z0, z1 = max(w["z0"], 0.0), min(w["z1"], 2.8)
    if w["cls"] == "IfcCurtainWall": cls, mat = "IfcCurtainWall", "glass"
    else: cls, mat = "IfcWall", "wall_white"
    D.add(f"Context: {w['name']}", cls, None, mat, prism_xy([tuple(p) for p in w["poly"]], z0, z1), "context", "50 Context", "P")

# =================================================================== metrics
Lc, Lb = K.C1_S1 - K.C1_FULCRUM, K.C1_FULCRUM - K.BLADE_A["s"]
tipc = fr.xy(K.C1_S1, 0)
m = dict(verticality=float(np.mean([b["H"] / b["thick"] for b in blade_info])),
         blade_heights=[round(b["H"], 2) for b in blade_info],
         cantilever_ratio=Lc / Lb, cantilever_len=Lc, backspan=Lb,
         taper=K.C1_D_FUL / K.TDECK, reveal=K.BLADE_REVEAL,
         void_under_tip=-K.TDECK - float(ground(*tipc)), roof_overshoot=K.C2_S1 - K.C1_S1,
         creases_c1=len(K.KEEL_ETA) - 2, ribs_c2=(len(st2[0]["prof"]) - 2) // 4,
         seat_zone_c1=sum(1 for p in samples if p[2] > 1.5) * 0.1, seat_zone_c2=sum(1 for p in samples2 if p[2] > 1.5) * 0.1)
D.metrics = m
D.finish()
D.dump(sys.argv[1])
print("parts", len(D.parts)); print(json.dumps(m, indent=1))
