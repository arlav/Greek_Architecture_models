"""
tgrammar.py - small tectonic-grammar kernel (pure python + numpy, no bpy / ifcopenshell).

A design is a list of Part objects (a triangle mesh + IFC class + grammar metadata).  Rules in a design
script create Parts through the primitives below; emitters (IFC, Blender) only read the Part list.
Orientation of triangles is repaired once, in finish(), so primitives may emit faces in any winding.
"""
import math, json
import numpy as np

# ----------------------------------------------------------------------------- Part
class Part:
    def __init__(self, name, cls, predef, mat, mesh, rule, group, tag="A", **props):
        self.name, self.cls, self.predef, self.mat = name, cls, predef, mat
        self.V, self.F = mesh
        self.rule, self.group, self.tag, self.props = rule, group, tag, props

    def to_json(self):
        return dict(name=self.name, cls=self.cls, predef=self.predef, mat=self.mat, rule=self.rule,
                    group=self.group, tag=self.tag, props=self.props,
                    V=[[round(float(c), 4) for c in v] for v in self.V], F=[list(map(int, f)) for f in self.F])


class Design:
    def __init__(self): self.parts = []; self.metrics = {}
    def add(self, *a, **k):
        p = Part(*a, **k); self.parts.append(p); return p
    def finish(self):
        for p in self.parts:
            if p.cls != "IfcGeographicElement":
                p.F = fix_winding(p.V, p.F)
    def dump(self, path):
        json.dump(dict(parts=[p.to_json() for p in self.parts], metrics=self.metrics), open(path, "w"))

# ----------------------------------------------------------------------------- mesh basics
def merge(*meshes):
    V, F = [], []
    for v, f in meshes:
        o = len(V); V += [list(x) for x in v]; F += [tuple(i + o for i in t) for t in f]
    return V, F

def quad(a, b, c, d): return [(a, b, c), (a, c, d)]

def ear_clip(poly):
    """triangulate a simple 2-D polygon (list of (x,y)); returns index triples (orientation not guaranteed)."""
    n = len(poly)
    idx = list(range(n))
    area = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    if area < 0: idx.reverse()
    def cross(o, a, b): return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
    def inside(p, a, b, c):
        return cross(a, b, p) > 1e-12 and cross(b, c, p) > 1e-12 and cross(c, a, p) > 1e-12
    tris, guard = [], 0
    while len(idx) > 3 and guard < 5000:
        guard += 1
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = poly[i0], poly[i1], poly[i2]
            if cross(a, b, c) <= 1e-12: continue
            if any(inside(poly[j], a, b, c) for j in idx if j not in (i0, i1, i2)): continue
            tris.append((i0, i1, i2)); idx.pop(k); break
        else:
            # only collinear ears left: drop a collinear vertex
            for k in range(len(idx)):
                a, b, c = poly[idx[k-1]], poly[idx[k]], poly[idx[(k+1) % len(idx)]]
                if abs(cross(a, b, c)) <= 1e-12: idx.pop(k); break
            else: break
    if len(idx) == 3: tris.append(tuple(idx))
    return tris

def fix_winding(V, F):
    """make triangle winding consistent (BFS over shared edges) and outward (signed volume > 0)."""
    F = [tuple(f) for f in F if len({*f}) == 3]
    emap = {}
    for fi, f in enumerate(F):
        for k in range(3):
            e = (f[k], f[(k + 1) % 3]); emap.setdefault(frozenset(e), []).append((fi, e))
    seen = [False] * len(F); out = list(F)
    for s in range(len(F)):
        if seen[s]: continue
        seen[s] = True; stack = [s]; comp = [s]
        while stack:
            fi = stack.pop(); f = out[fi]
            for k in range(3):
                e = (f[k], f[(k + 1) % 3])
                for fj, ej in emap[frozenset(e)]:
                    if fj == fi or seen[fj]: continue
                    g = out[fj]
                    # consistent: neighbour must traverse the shared edge in the opposite direction
                    gedges = [(g[m], g[(m + 1) % 3]) for m in range(3)]
                    if e in gedges: out[fj] = (g[0], g[2], g[1])
                    seen[fj] = True; stack.append(fj); comp.append(fj)
        P = np.array(V, float)
        vol = sum(np.dot(P[out[i][0]], np.cross(P[out[i][1]], P[out[i][2]])) for i in comp) / 6.0
        if vol < 0:
            for i in comp: out[i] = (out[i][0], out[i][2], out[i][1])
    return out

def volume(V, F):
    P = np.array(V, float)
    return sum(np.dot(P[a], np.cross(P[b], P[c])) for a, b, c in F) / 6.0

def is_closed(V, F):
    cnt = {}
    for f in F:
        for k in range(3):
            e = frozenset((f[k], f[(k + 1) % 3])); cnt[e] = cnt.get(e, 0) + 1
    return all(c == 2 for c in cnt.values())

# ----------------------------------------------------------------------------- primitives
def prism_xy(poly, z0, z1):
    n = len(poly); V = [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]
    F = []
    for a, b, c in ear_clip(poly): F += [(a, b, c), (a + n, c + n, b + n)]
    for i in range(n): j = (i + 1) % n; F += quad(i, j, j + n, i + n)
    return V, F

def prism_plane(poly_uv, org, eu, ev, ew, w0, w1):
    """polygon in the (eu,ev) plane through org, extruded along ew from w0 to w1."""
    org, eu, ev, ew = (np.array(x, float) for x in (org, eu, ev, ew))
    n = len(poly_uv)
    V = [org + eu*u + ev*v + ew*w0 for u, v in poly_uv] + [org + eu*u + ev*v + ew*w1 for u, v in poly_uv]
    F = []
    for a, b, c in ear_clip(poly_uv): F += [(a, b, c), (a + n, c + n, b + n)]
    for i in range(n): j = (i + 1) % n; F += quad(i, j, j + n, i + n)
    return [list(v) for v in V], F

def bar(p0, p1, w, h, up=(0, 0, 1)):
    """rectangular bar from p0 to p1, section w (across) x h (along 'up'), axis centred on the line."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    ax = p1 - p0; ax /= np.linalg.norm(ax)
    up = np.array(up, float)
    if abs(np.dot(ax, up)) > 0.98: up = np.array([1.0, 0, 0])
    side = np.cross(ax, up); side /= np.linalg.norm(side)
    vup = np.cross(side, ax)
    V = []
    for p in (p0, p1):
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            V.append(p + side * sx * w / 2 + vup * sy * h / 2)
    F = quad(0, 1, 2, 3) + quad(4, 5, 6, 7)
    for i in range(4): j = (i + 1) % 4; F += quad(i, j, j + 4, i + 4)
    return [list(v) for v in V], F

def cyl(c, r, z0, z1, n=12):
    pts = [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    return prism_xy(pts, z0, z1)

def smooth(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

def box_zone(x, a, b, ramp):
    """1 inside [a,b], smooth ramps of length 'ramp' inside the interval ends, 0 outside."""
    if x < a or x > b: return 0.0
    return min(smooth((x - a) / ramp), smooth((b - x) / ramp))

# ----------------------------------------------------------------------------- frame
class Frame:
    """spine frame: origin (x,y), angle deg; s along spine, t to the left, z up."""
    def __init__(self, origin, ang):
        self.o = np.array(origin, float); a = math.radians(ang)
        self.es = np.array([math.cos(a), math.sin(a)]); self.et = np.array([-math.sin(a), math.cos(a)])
    def xy(self, s, t): return self.o + self.es * s + self.et * t
    def p(self, s, t, z): q = self.xy(s, t); return (float(q[0]), float(q[1]), float(z))
    def st(self, x, y):
        d = np.array([x, y]) - self.o; return float(d @ self.es), float(d @ self.et)
    def v3(self, v):   # direction vectors
        return (float(v[0]), float(v[1]), 0.0)

# ----------------------------------------------------------------------------- FOLD (folded plate -> beams)
def fold_plate(fr, stations, top_z, tdeck):
    """
    stations: [{'s':..., 'prof':[(t, depth), ...]}...]; all profiles have the same number of points, t ascending,
    first/last point = deck edges with depth 0.  Deck top flat at top_z, thickness tdeck; soffit = top_z - tdeck - depth.
    returns (mesh, creases) ; creases[j] = list of 3-D points along profile line j (for the crease beams).
    """
    N = len(stations[0]["prof"]); M = len(stations)
    V, F = [], []
    TL, TR, B = [], [], []
    for st in stations:
        s, prof = st["s"], st["prof"]
        TL.append(len(V)); V.append(fr.p(s, prof[0][0], top_z))
        TR.append(len(V)); V.append(fr.p(s, prof[-1][0], top_z))
        row = []
        for t, d in prof:
            row.append(len(V)); V.append(fr.p(s, t, top_z - tdeck - d))
        B.append(row)
    for i in range(M - 1):
        F += quad(TL[i], TR[i], TR[i + 1], TL[i + 1])                       # deck top
        for j in range(N - 1): F += quad(B[i][j], B[i + 1][j], B[i + 1][j + 1], B[i][j + 1])   # folded soffit
        F += quad(TL[i], TL[i + 1], B[i + 1][0], B[i][0])                    # fascia left
        F += quad(TR[i], TR[i + 1], B[i + 1][N - 1], B[i][N - 1])            # fascia right
    for i in (0, M - 1):                                                     # end caps in the (t,z) plane
        poly = [(stations[i]["prof"][j][0], top_z - tdeck - stations[i]["prof"][j][1]) for j in range(N)]
        poly += [(stations[i]["prof"][-1][0], top_z), (stations[i]["prof"][0][0], top_z)]
        ids = B[i] + [TR[i], TL[i]]
        for a, b, c in ear_clip(poly): F.append((ids[a], ids[b], ids[c]))
    creases = [[fr.p(st["s"], st["prof"][j][0], top_z - tdeck - st["prof"][j][1]) for st in stations] for j in range(N)]
    return (V, F), creases

def profile_at(stations, s):
    """interpolate the fold profile at spine coordinate s."""
    ss = [st["s"] for st in stations]
    s = min(max(s, ss[0]), ss[-1])
    for i in range(len(ss) - 1):
        if ss[i] <= s <= ss[i + 1]:
            u = (s - ss[i]) / (ss[i + 1] - ss[i]) if ss[i + 1] > ss[i] else 0
            return [(a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
                    for a, b in zip(stations[i]["prof"], stations[i + 1]["prof"])]
    return stations[-1]["prof"]

def hull_z(prof, t, top_z, tdeck):
    for (t0, d0), (t1, d1) in zip(prof[:-1], prof[1:]):
        if t0 <= t <= t1:
            u = (t - t0) / (t1 - t0) if t1 > t0 else 0
            return top_z - tdeck - (d0 + (d1 - d0) * u)
    return top_z - tdeck

# ----------------------------------------------------------------------------- BLADE (vertical support that receives the fold)
def blade(fr, s_c, t0, t1, thick, z_foot, stations, top_z, tdeck, reveal, flutes=5):
    prof = profile_at(stations, s_c)
    ts = [t0] + [t for t, d in prof if t0 < t < t1] + [t1]
    top = [(t, hull_z(prof, t, top_z, tdeck) - reveal) for t in ts]
    poly = [(t0, z_foot), (t1, z_foot)] + [(t, z) for t, z in reversed(top)]
    org = fr.p(s_c, 0, 0)
    eu, ev, ew = fr.v3(fr.et), (0, 0, 1), fr.v3(fr.es)
    body = prism_plane(poly, org, eu, ev, ew, -thick / 2, thick / 2)
    meshes = [body]
    zt_min = min(z for _, z in top)
    for k in range(flutes):                                  # vertical flutes = the verticality accent
        t = t0 + (t1 - t0) * (k + 1) / (flutes + 1)
        for side in (-1, 1):
            a = fr.p(s_c + side * (thick / 2 + 0.015), t, z_foot + 0.25)
            b = fr.p(s_c + side * (thick / 2 + 0.015), t, zt_min - 0.30)
            meshes.append(bar(a, b, 0.07, 0.03, up=fr.v3(fr.es)))
    return merge(*meshes), zt_min

# ----------------------------------------------------------------------------- RAIL -> SEAT (one sheet that unfolds)
def thicken(pts, t):
    pts = [np.array(p, float) for p in pts]; n = len(pts); sn = []
    for i in range(n - 1):
        d = pts[i + 1] - pts[i]; d /= np.linalg.norm(d); sn.append(np.array([-d[1], d[0]]))
    off = []
    for i in range(n):
        if i == 0: v = sn[0]
        elif i == n - 1: v = sn[-1]
        else: v = (sn[i - 1] + sn[i]) / (1 + float(sn[i - 1] @ sn[i]))
        off.append(pts[i] + v * t)
    return [tuple(p) for p in pts] + [tuple(p) for p in reversed(off)]

def resample(path, step):
    out = [np.array(path[0], float)]
    for a, b in zip(path[:-1], path[1:]):
        a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a)
        k = max(1, int(math.ceil(L / step)))
        for i in range(1, k + 1): out.append(a + (b - a) * i / k)
    return out

def rail_seat(path_xy, interior_xy, z0, zone_fn, H=1.05, zs=0.45, Lp=0.55, tp=0.05, step=0.2):
    """
    A guard plate along an open plan path.  Cross-section = sheet E-Hinge-T :  T (top, z0+H) down to the hinge at z0+zs,
    then the lower flap E.  Flap angle alpha(u) in [0,90deg]: 0 = flap hangs down as edge fascia, 90 = flap folded
    outward into a horizontal seat over the void.  zone_fn(x,y) -> 0..1 decides alpha along the path.
    returns mesh, list of (point, outward normal, alpha) samples for knee struts.
    """
    P = resample(path_xy, step); n = len(P); I = np.array(interior_xy, float)
    segn = []
    for a, b in zip(P[:-1], P[1:]):
        d = b - a; d /= np.linalg.norm(d); nv = np.array([d[1], -d[0]])
        if (nv @ ((a + b) / 2 - I)) < 0: nv = -nv
        segn.append(nv)
    V, rows, samples = [], [], []
    for i in range(n):
        nv = segn[0] if i == 0 else segn[-1] if i == n - 1 else (segn[i - 1] + segn[i]) / (1 + float(segn[i - 1] @ segn[i]))
        al = math.radians(90.0) * zone_fn(P[i][0], P[i][1])
        E = (Lp * math.sin(al), z0 + zs - Lp * math.cos(al)); Hh = (0.0, z0 + zs); T = (0.0, z0 + H)
        sec = thicken([E, Hh, T], tp)
        row = []
        for nn, z in sec:
            q = P[i] + nv * nn; row.append(len(V)); V.append((float(q[0]), float(q[1]), float(z)))
        rows.append(row); samples.append(((float(P[i][0]), float(P[i][1])), nv, al))
    F = []
    for i in range(n - 1):
        for k in range(6): F += quad(rows[i][k], rows[i][(k + 1) % 6], rows[i + 1][(k + 1) % 6], rows[i + 1][k])
    for i in (0, n - 1):
        sec2d = [(0, 0)] * 6
        # cap polygon in the local (n,z) plane of that section
        loc = [(float(np.dot(np.array(V[r][:2]) - P[i], segn[0] if i == 0 else segn[-1])), V[r][2]) for r in rows[i]]
        for a, b, c in ear_clip(loc): F.append((rows[i][a], rows[i][b], rows[i][c]))
    return (V, F), samples

# ----------------------------------------------------------------------------- slatted box
def slat_box(fr, s0, s1, t0, t1, z0, z1, slat_h=0.085, pitch=0.125, th=0.05):
    meshes = []
    z = z0
    while z + slat_h <= z1 + 1e-6:
        for (a, b, c, d) in (((s0, t0), (s1, t0), (s1, t1), (s0, t1)),):
            ring = [fr.xy(*q) for q in ((s0, t0), (s1, t0), (s1, t1), (s0, t1))]
            for k in range(4):
                p, q = ring[k], ring[(k + 1) % 4]
                meshes.append(bar((p[0], p[1], z + slat_h / 2), (q[0], q[1], z + slat_h / 2), th, slat_h, up=(0, 0, 1)))
        z += pitch
    lid = prism_xy([tuple(fr.xy(*q)) for q in ((s0, t0), (s1, t0), (s1, t1), (s0, t1))], z1, z1 + 0.05)
    meshes.append(lid)
    return merge(*meshes)

def softmin(a, b, k=1.6):
    return -math.log(math.exp(-k * a) + math.exp(-k * b)) / k
