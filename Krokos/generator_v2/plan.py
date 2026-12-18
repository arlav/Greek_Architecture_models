"""
Plan layout for the Museum of Byzantine Culture (Kyriakos Krokos, 1977-1993) - reconstruction.

Frame: local metres, X = u axis (29 deg anticlockwise from East, towards Leoforos Stratou),
       Y = v axis (119 deg, towards 3is Septemvriou).  Origin = 40.6240 N, 22.9550 E.
Sources:
  - footprint + courtyards: OpenStreetMap relation 13080751 (traced from aerial imagery), checked
    against aerial photography
  - room layout: museum's own "Floor plan of the permanent exhibition" (mbp.gr tactile-tour leaflet),
    scaled to the OSM footprint (~9.2 px/m)
  - heights: estimated from photographs (brick + exposed-concrete band rhythm), the route described
    by the architect as an internal "street" rising ~1 m per turn of a spiral
"""
import numpy as np

RES = 0.1
U0, V0 = -42.0, -53.0
NU, NV = 880, 1060          # grid covers u -42..46, v -53..53

GRADE = -1.20               # external ground level (street side), entrance court = +/-0.00

# ---------------------------------------------------------------------------------------------
# v2: zones are read from the published plan sheets (drawings/KROKOS-DHM-KTIRIA-SX2/3/4-1.jpg).
# Pixel -> model frame, fitted so the OSM footprint overlays the ground-floor sheet (SX3):
#   v = (x - PX0) / PXS ,  u = (y - PY0) / PXS      (the sheet is the model frame rotated 90 deg: drawing-down = +u)
# SX4 (roof plan) is shifted (+7,+32) px and SX2 (basement) (-2,-13) px onto the SX3 pixel frame.
# All px rectangles below are (x0, y0, x1, y1) on SX3.  [F] = read from the sheet, [A] = assumed.
# ---------------------------------------------------------------------------------------------
PXS, PX0, PY0 = 6.904, 744.4, 436.8
SX2_SHIFT, SX4_SHIFT = (-2, -13), (7, 32)


def px2uv(x, y):
    return (y - PY0) / PXS, (x - PX0) / PXS


def R(x0, y0, x1, y1):
    """pixel rectangle on SX3 -> (u0, u1, v0, v1) in metres, snapped to 5 cm"""
    ua, va = px2uv(x0, y0)
    ub, vb = px2uv(x1, y1)
    s = lambda q: round(round(q / 0.05) * 0.05, 2)
    return (s(min(ua, ub)), s(max(ua, ub)), s(min(va, vb)), s(max(va, vb)))


HALL, RAMP, LOBBY, CIRC, SERVICE, PORTICO, PAV, WING, COURT, EXT = (
    "HALL", "RAMP", "LOBBY", "CIRC", "SERVICE", "PORTICO", "PAV", "WING", "COURT", "EXT")

# ---- tectonic spec (see .claude/skills/krokos-museum-tectonics): volume tiers, floor to roof soffit, m   [P: Google 3-D views, +-1 m]
TIER = dict(link=3.9, arcade=3.9, gallery=4.8, pavilion=5.0, room9=5.6, room=6.4, oct=6.8, tower=7.6, hall=8.0)
HALL_H = TIER["hall"]
# hall roof system (SX4 roof plan + 3-D views): perimeter parapet, flat deck, two monitor rows on the long sides
HALL_ROOF = dict(parapet_h=0.6, parapet_t=0.30, cornice_out=0.25,
                 rim_w=2.6, rim_h=1.2, glass_margin=0.7,              # two continuous concrete rims along the long sides (SX4 strips; 3-D views)  [F +-0.5 / P]
                 bay=6.0, back_t=0.22, glass_lo=0.15, glass_hi=1.15,   # sawtooth skylight bays between the rims, vertical back wall  [P]
                 clerestory=1.2)
LOW_PARAPET = 0.9     # parapet on terrace / link roofs
CLERESTORY = HALL_ROOF["clerestory"]
GRADE = -1.20     # external ground level on the street side; entrance court = +/-0.00      [A]


def Z(id, name, cls, e, T, rects, **kw):
    d = dict(id=id, name=name, cls=cls, e=e, T=T, rects=rects)
    d.update(kw)
    return d


def hall(id, ref, title, rect, T=None):
    return Z(id, f"Hall {ref}", HALL, 0.0, HALL_H if T is None else T, [rect], ref=ref, long=title)


# Painted in order; later zones overwrite earlier ones.  Floor levels: none of the three sheets is a section,
# so every floor is at +-0.00 [A] (the leaflet says the route rises ~1 m per turn - add when sections are found).
ZONES = [
    Z("SRV", "Back-of-house", SERVICE, 0.0, 4.5, [], long="Services / unsurveyed gaps between the drawn rooms"),
    # links and passages between the halls (thin-walled in the sheet)
    Z("W1", "West passage", CIRC, 0.0, TIER["link"], [R(535, 268, 558, 600)], long="Long N-S passage along the west wall of the main block"),
    Z("N1", "North corridor", CIRC, 0.0, TIER["link"], [R(558, 268, 860, 295)], long="E-W corridor between the north hall and Hall 7b"),
    Z("N2", "North-east link", CIRC, 0.0, TIER["link"], [R(860, 268, 885, 382)]),
    Z("LNK1", "West link", CIRC, 0.0, TIER["link"], [R(448, 537, 535, 577)]),
    Z("LNK2", "South-west link", CIRC, 0.0, TIER["link"], [R(492, 640, 517, 700)]),
    Z("LNK3", "Middle link", CIRC, 0.0, TIER["link"], [R(535, 595, 722, 620)]),
    Z("STS", "Stair to basement", SERVICE, 0.0, TIER["tower"], [R(690, 535, 722, 595)], noslab=True,
      long="Stair and service core descending to the basement (hatched in the sheet)"),
    Z("CORW", "Court west passage", CIRC, 0.0, TIER["link"], [R(722, 540, 757, 684)]),
    Z("ARC", "Arcade", CIRC, 0.0, TIER["arcade"], [R(690, 492, 960, 535)], long="Arcade between the long gallery and the entrance court"),
    # exhibition halls = label 7 in the ground-floor sheet (tall boxes, clerestory + rooflight ribs in the roof plan)
    hall("FOY", "3", "Long gallery (3) - top-lit bar with the same roof system as the halls (3-D views, SX4)", R(640, 382, 885, 492)),
    hall("H1", "7a", "Hall 7a (north)", R(640, 183, 805, 268)),
    hall("H2", "7b", "Hall 7b", R(558, 295, 722, 380)),
    hall("H3", "7c", "Hall 7c (long, east)", R(885, 243, 965, 418)),
    hall("H4", "7d", "Hall 7d (west)", R(448, 408, 532, 537)),
    hall("H5", "7e", "Hall 7e (south-west)", R(410, 577, 492, 660)),
    hall("H6", "7f", "Hall 7f (south, big)", R(517, 620, 722, 700)),
    # other rooms
    Z("AUD", "Auditorium (4)", WING, 0.0, TIER["room"], [R(560, 385, 640, 460)], long="Stepped auditorium (label 4), pyramid rooflight in the roof plan"),
    Z("R5", "Room 5", WING, 0.0, TIER["room"] - 0.4, [R(560, 460, 640, 492)]),
    Z("R2A", "Room 2a", WING, 0.0, TIER["room"], [R(722, 295, 860, 382)], long="Room 2 with a small atrium"),
    Z("R2B", "Room 2b", WING, 0.0, TIER["room"], [R(560, 495, 690, 595)], long="Room 2 with an inner enclosure"),
    Z("OCT", "Octagonal room (6)", WING, 0.0, TIER["oct"], [R(885, 418, 962, 520)], long="Octagonal room, label 6"),
    Z("SEC", "Service cluster", SERVICE, 0.0, TIER["tower"], [R(950, 530, 1045, 590)], long="Stairs, lifts and small rooms north of room 9"),
    Z("R9", "Room 9", WING, 0.0, TIER["room9"], [R(950, 590, 1042, 645)], long="Room 9, glazed grid rooflight"),
    Z("PAVSE", "South-east pavilion", PAV, 0.0, TIER["pavilion"], [R(940, 645, 1035, 730)], long="Pavilion with a glazed pyramid grid roof (cafe presumed)"),
    # entrance court, peristyle ring and sunken court
    Z("POR", "Court colonnade", PORTICO, 0.0, 3.2, [R(757, 535, 923, 657)], long="Column ring around the entrance court (dots in the sheet)"),
    Z("GATE", "Gate wall", CIRC, 0.0, TIER["link"], [R(700, 684, 940, 692)], long="Thick wall with the entrance gap and arrow 1"),
]
COURTS = [
    Z("CA", "Entrance court", COURT, 0.0, 0.0, [R(762, 540, 918, 652)], long="Paved entrance court, label 2, with a pool/podium and a circular well"),
    Z("CB", "Sunken court", COURT, 0.0, 0.0, [R(968, 368, 1062, 540)], sunken=True, long="Court open to the sky over basement hall 10 (column dots)"),
    Z("CD", "Small atrium", COURT, 0.0, 0.0, [R(750, 320, 778, 350)], long="Small atrium inside room 2a"),
]

ALL = ZONES + COURTS


def _outline():
    from shapely.geometry import box
    from shapely.ops import unary_union
    polys = []
    for z in ALL[1:]:
        for (u0, u1, v0, v1) in z["rects"]:
            polys.append(box(u0, v0, u1, v1))
    g = unary_union(polys).buffer(0.0)
    if g.geom_type != "Polygon":
        g = max(g.geoms, key=lambda x: x.area)
    return [(round(x, 2), round(y, 2)) for x, y in list(g.exterior.coords)[:-1]]


OUTLINE = _outline()

# the basement footprint is the filled wall mask of sheet SX2, rasterised onto the model grid
B1_ELEV = -4.8      # [A]


def b1_mask(inside_shape, res, u0, v0):
    from PIL import Image
    import os
    m = np.array(Image.open(os.path.join(os.path.dirname(__file__), "drawings", "mask_b1_footprint_sx2frame.png"))) > 127
    nu, nv = inside_shape
    uc = u0 + (np.arange(nu) + 0.5) * res
    vc = v0 + (np.arange(nv) + 0.5) * res
    X = PX0 + PXS * vc[None, :] - SX2_SHIFT[0]
    Y = PY0 + PXS * uc[:, None] - SX2_SHIFT[1]
    xi, yi = np.round(X).astype(int), np.round(Y).astype(int)
    ok = (xi >= 0) & (xi < m.shape[1]) & (yi >= 0) & (yi < m.shape[0])
    out = np.zeros(inside_shape, bool)
    xi = np.clip(xi, 0, m.shape[1] - 1)
    yi = np.clip(yi, 0, m.shape[0] - 1)
    out = m[yi, xi] & ok
    return out


_WALLS = None


def wall_coverage(o, c, s0, s1, band=0.45):
    """fraction of the model-frame segment (o='U': line u=c from v=s0..s1; 'V': v=c from u=s0..s1) that is drawn as a
    thick (cut) wall in the ground-floor sheet, and the list of uncovered runs (a, b) in metres along the segment"""
    global _WALLS
    from PIL import Image
    import os
    if _WALLS is None:
        _WALLS = np.array(Image.open(os.path.join(os.path.dirname(__file__), "drawings", "mask_gf_walls.png"))) > 127
    n = max(2, int((s1 - s0) / 0.1))
    ts = s0 + (np.arange(n) + 0.5) * (s1 - s0) / n
    hit = np.zeros(n, bool)
    for off in np.linspace(-band, band, 7):
        if o == "U":
            u, v = c + off, ts
        else:
            u, v = ts, c + off
        x = np.round(PX0 + PXS * v).astype(int)
        y = np.round(PY0 + PXS * u).astype(int)
        ok = (x >= 0) & (x < _WALLS.shape[1]) & (y >= 0) & (y < _WALLS.shape[0])
        hit |= ok & _WALLS[np.clip(y, 0, _WALLS.shape[0] - 1), np.clip(x, 0, _WALLS.shape[1] - 1)]
    cov = hit.mean()
    runs, start = [], None
    for k in range(n + 1):
        gap = k < n and not hit[k]
        if gap and start is None:
            start = k
        if (not gap) and start is not None:
            runs.append((s0 + start * (s1 - s0) / n, s0 + k * (s1 - s0) / n))
            start = None
    return cov, runs


def u2i(u):
    return int(round((u - U0) / RES))


def v2j(v):
    return int(round((v - V0) / RES))


def poly_mask(poly):
    """even-odd fill of a rectilinear polygon on the grid (cell centres)"""
    uc = U0 + (np.arange(NU) + 0.5) * RES
    vc = V0 + (np.arange(NV) + 0.5) * RES
    inside = np.zeros((NU, NV), bool)
    n = len(poly)
    for k in range(n):
        (u1, v1), (u2, v2) = poly[k], poly[(k + 1) % n]
        if abs(u1 - u2) < 1e-9:       # vertical edge in u -> toggles cells with u < edge for v in range
            lo, hi = sorted((v1, v2))
            jm = (vc > lo) & (vc < hi)
            im = uc < u1
            inside[np.ix_(im, jm)] ^= True
    return inside


def set_grid(u0, v0, nu, nv):
    global U0, V0, NU, NV
    U0, V0, NU, NV = u0, v0, nu, nv


def build_labels(outline=None, zones=None, from_rects=False):
    outline = outline or OUTLINE
    zones = zones or ALL
    lab = np.zeros((NU, NV), np.int16)       # 0 = outside
    if from_rects:       # footprint = union of the room rectangles (keeps enclosed open slots, e.g. between court and gate wall)
        inside = np.zeros((NU, NV), bool)
        for z in zones[1:]:
            for (a, b, c, d) in z["rects"]:
                inside[u2i(a):u2i(b), v2j(c):v2j(d)] = True
    else:
        inside = poly_mask(outline)
    lab[inside] = 1                           # first zone = default fill
    for idx, z in enumerate(zones):
        if idx == 0:
            continue
        for (a, b, c, d) in z["rects"]:
            sl = (slice(u2i(a), u2i(b)), slice(v2j(c), v2j(d)))
            sub = lab[sl]
            sub[inside[sl]] = idx + 1
    # sliver clean-up: default-fill cells thinner than ~0.7 m (gaps between hand-read rectangles) go to the nearest room
    from scipy import ndimage as ndi
    dflt = lab == 1
    keep = ndi.binary_opening(dflt, np.ones((7, 7)))
    thin = dflt & ~keep
    if thin.any():
        other = (lab > 1)
        idx_ = ndi.distance_transform_edt(~other, return_distances=False, return_indices=True)
        lab[thin] = lab[idx_[0][thin], idx_[1][thin]]
    return lab, inside


def loops_from_mask(mask):
    """Closed rectilinear loops of a boolean grid mask, interior on the left
    (outer loops CCW, holes CW), in (u, v) metres."""
    m = np.pad(mask, 1)
    edges = {}
    d = m[1:, :] != m[:-1, :]            # vertical grid lines x = i
    for i, j in zip(*np.nonzero(d)):
        x, y0, y1 = int(i), int(j) - 1, int(j)
        if m[i, j]:                       # interior at -u side -> run +v
            edges.setdefault((x, y0), []).append((x, y1))
        else:
            edges.setdefault((x, y1), []).append((x, y0))
    d = m[:, 1:] != m[:, :-1]            # horizontal grid lines y = j
    for i, j in zip(*np.nonzero(d)):
        y, x0, x1 = int(j), int(i) - 1, int(i)
        if m[i, j]:                       # interior at -v side -> run -u
            edges.setdefault((x1, y), []).append((x0, y))
        else:
            edges.setdefault((x0, y), []).append((x1, y))
    loops = []
    while edges:
        start = next(iter(edges))
        loop, cur, prev = [start], start, None
        while True:
            nxts = edges[cur]
            if len(nxts) > 1 and prev is not None:   # pinch vertex: keep turning left
                nxts.sort(key=lambda n: -(prev[0] * (n[1] - cur[1]) - prev[1] * (n[0] - cur[0])))
            nxt = nxts.pop(0)
            if not nxts:
                del edges[cur]
            prev = (nxt[0] - cur[0], nxt[1] - cur[1])
            cur = nxt
            if cur == start:
                break
            loop.append(cur)
        simp = []
        n = len(loop)
        for k in range(n):
            a, b, c = loop[k - 1], loop[k], loop[(k + 1) % n]
            if (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) != 0:
                simp.append(b)
        loops.append([(round(U0 + x * RES, 3), round(V0 + y * RES, 3)) for x, y in simp])
    return loops


def area(loop):
    a = 0.0
    for k in range(len(loop)):
        x1, y1 = loop[k]
        x2, y2 = loop[(k + 1) % len(loop)]
        a += x1 * y2 - x2 * y1
    return a / 2


def zone_polygons(lab, nzones=None):
    """label -> list of (outer, [holes]) polygons"""
    out = {}
    for idx in range(1, (nzones or len(ALL)) + 1):
        mask = lab == idx
        if not mask.any():
            continue
        loops = loops_from_mask(mask)
        outers = [l for l in loops if area(l) > 0]
        holes = [l for l in loops if area(l) < 0]
        polys = []
        for o in outers:
            hs = [h for h in holes if point_in(o, h[0]) and abs(area(h)) < area(o)]
            polys.append((o, hs))
        out[idx] = polys
    return out


def point_in(poly, p):
    x, y = p
    c = False
    n = len(poly)
    for k in range(n):
        x1, y1 = poly[k]
        x2, y2 = poly[(k + 1) % n]
        if (y1 > y) != (y2 > y):
            xi = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if xi > x:
                c = not c
    return c


def boundaries(lab):
    """Axis-aligned boundary segments between different labels.
    returns list of dict(o='U'|'V', c=coord, s0, s1, minus=label, plus=label)
    o='U': line u=c, running along v from s0 to s1; 'minus' is the label at smaller u.
    """
    segs = []
    # lines u = const
    a, b = lab[:-1, :], lab[1:, :]
    diff = a != b
    for i in range(NU - 1):
        js = np.nonzero(diff[i])[0]
        if len(js) == 0:
            continue
        la, lb = a[i, js], b[i, js]
        start = 0
        for k in range(1, len(js) + 1):
            if k == len(js) or js[k] != js[k - 1] + 1 or la[k] != la[k - 1] or lb[k] != lb[k - 1]:
                segs.append(dict(o="U", c=round(U0 + (i + 1) * RES, 3), s0=round(V0 + js[start] * RES, 3),
                                 s1=round(V0 + (js[k - 1] + 1) * RES, 3), minus=int(la[start]), plus=int(lb[start])))
                start = k
    a, b = lab[:, :-1], lab[:, 1:]
    diff = a != b
    for j in range(NV - 1):
        is_ = np.nonzero(diff[:, j])[0]
        if len(is_) == 0:
            continue
        la, lb = a[is_, j], b[is_, j]
        start = 0
        for k in range(1, len(is_) + 1):
            if k == len(is_) or is_[k] != is_[k - 1] + 1 or la[k] != la[k - 1] or lb[k] != lb[k - 1]:
                segs.append(dict(o="V", c=round(V0 + (j + 1) * RES, 3), s0=round(U0 + is_[start] * RES, 3),
                                 s1=round(U0 + (is_[k - 1] + 1) * RES, 3), minus=int(la[start]), plus=int(lb[start])))
                start = k
    return segs


def zone_of(label):
    return None if label == 0 else ALL[label - 1]


if __name__ == "__main__":
    lab, inside = build_labels()
    polys = zone_polygons(lab)
    tot = 0
    for idx, pl in polys.items():
        z = ALL[idx - 1]
        a = sum(area(o) + sum(area(h) for h in hs) for o, hs in pl)
        tot += a if z["cls"] != COURT else 0
        print(f"{z['id']:6s} {z['cls']:8s} parts={len(pl)} area={a:8.1f}  verts={[len(o) for o,_ in pl]}")
    print("covered (excl courts)", round(tot, 1), "outline", round(area(OUTLINE), 1))
    segs = boundaries(lab)
    print("boundary segments", len(segs))
    # small slivers check
    short = [s for s in segs if s["s1"] - s["s0"] < 0.5]
    print("short segs", len(short), short[:10])
    from PIL import Image
    rng = np.random.default_rng(3)
    cols = rng.integers(60, 255, (len(ALL) + 2, 3))
    cols[0] = (255, 255, 255)
    img = cols[lab].astype(np.uint8)
    img = np.flipud(np.transpose(img, (1, 0, 2)))
    Image.fromarray(img).save("plan_labels.png")
