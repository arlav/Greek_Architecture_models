"""
Generate an IFC4 model of the Museum of Byzantine Culture, Thessaloniki (Kyriakos Krokos)
using the IfcOpenShell API (the engine under Bonsai). The file is then opened and saved by
Bonsai inside Blender (see bonsai_project.py).
"""
import math, sys, json
import numpy as np
import ifcopenshell, ifcopenshell.api, ifcopenshell.guid
import ifcopenshell.api.project, ifcopenshell.api.root, ifcopenshell.api.unit, ifcopenshell.api.context
import ifcopenshell.api.material, ifcopenshell.api.style, ifcopenshell.api.geometry, ifcopenshell.api.spatial
import ifcopenshell.api.aggregate, ifcopenshell.api.pset, ifcopenshell.api.feature, ifcopenshell.api.georeference
import ifcopenshell.util.geolocation as geoloc
import plan as P
from plan import HALL, RAMP, LOBBY, CIRC, SERVICE, PORTICO, PAV, WING, COURT, EXT, GRADE

API = ifcopenshell.api
OUT = sys.argv[1] if len(sys.argv) > 1 else "museum_byzantine_culture.ifc"

LAT0, LON0 = 40.6240, 22.9550
ANG_MAIN = 29.0          # local +X (u) = 29 deg anticlockwise from true east
SITE_ELEV = 20.0         # m above sea level (approximate)

f = API.project.create_file(version="IFC4")
project = API.root.create_entity(f, ifc_class="IfcProject", name="Museum of Byzantine Culture")
project.LongName = "Museum of Byzantine Culture, Thessaloniki - reconstruction model"
project.Phase = "As built (1989-1993) - reconstruction from public sources"
units = [API.unit.add_si_unit(f, unit_type="LENGTHUNIT"),
         API.unit.add_si_unit(f, unit_type="AREAUNIT"),
         API.unit.add_si_unit(f, unit_type="VOLUMEUNIT"),
         API.unit.add_si_unit(f, unit_type="PLANEANGLEUNIT")]
API.unit.assign_unit(f, units=units)
model = API.context.add_context(f, context_type="Model")
body = API.context.add_context(f, context_type="Model", context_identifier="Body", target_view="MODEL_VIEW", parent=model)
API.context.add_context(f, context_type="Model", context_identifier="Axis", target_view="GRAPH_VIEW", parent=model)
plan_ctx = API.context.add_context(f, context_type="Plan")
API.context.add_context(f, context_type="Plan", context_identifier="Annotation", target_view="PLAN_VIEW", parent=plan_ctx)

# ---------------------------------------------------------------- materials & styles
MATS = {}
def mat(key, name, category, rgb, transparency=0.0, desc=None):
    m = API.material.add_material(f, name=name, category=category)
    if desc:
        m.Description = desc
    st = API.style.add_style(f, name=name)
    API.style.add_surface_style(f, style=st, ifc_class="IfcSurfaceStyleShading",
                                attributes={"SurfaceColour": {"Name": None, "Red": rgb[0], "Green": rgb[1], "Blue": rgb[2]},
                                            "Transparency": transparency})
    API.style.assign_material_style(f, material=m, style=st, context=body)
    MATS[key] = (m, st)

mat("brick", "Brick - handmade red clay", "brick", (0.66, 0.33, 0.22), desc="Solid handmade red clay brick, fair-faced")
mat("concrete", "Concrete - exposed board-marked", "concrete", (0.66, 0.65, 0.62), desc="Beton brut, board-marked, in-situ")
mat("stone", "Stone - rubble limestone", "stone", (0.74, 0.64, 0.50), desc="Coursed rubble stone plinth / retaining walls")
mat("plaster", "Plaster - fresco-red lime render", "plaster", (0.78, 0.50, 0.44))
mat("glass", "Glass - clear", "glass", (0.45, 0.58, 0.66), transparency=0.55)
mat("skyglass", "Glass - dark skylight", "glass", (0.09, 0.13, 0.17), transparency=0.2)
mat("steel", "Steel - dark painted", "steel", (0.10, 0.10, 0.11))
mat("marble", "Marble - white Thassos/Kavala", "stone", (0.86, 0.85, 0.82))
mat("paving", "Paving - marble flagstones", "stone", (0.80, 0.77, 0.71))
mat("roof", "Roofing - membrane and gravel", "roofing", (0.50, 0.49, 0.47))
mat("timber", "Timber - stained hardwood", "wood", (0.33, 0.21, 0.13))
mat("terrain", "Terrain - soil and planting", "earth", (0.43, 0.49, 0.33))
mat("space", "Space", "space", (0.5, 0.7, 0.9), transparency=0.85)

ASSIGN = {}          # material key -> [elements]
CONTAIN = {}         # storey -> [elements]
AGG = {}             # storey -> [spaces]
STYLED = []

# ---------------------------------------------------------------- geometry helpers
def P3(x, y, z):
    return f.createIfcCartesianPoint((float(x), float(y), float(z)))

def D3(x, y, z):
    return f.createIfcDirection((float(x), float(y), float(z)))

def axis3(loc=(0, 0, 0), z=(0, 0, 1), x=(1, 0, 0)):
    return f.createIfcAxis2Placement3D(P3(*loc), D3(*z), D3(*x))

def placement(M, rel=None):
    M = np.asarray(M, float)
    return f.createIfcLocalPlacement(rel, axis3(M[:3, 3], M[:3, 2], M[:3, 0]))

def Mtrans(x=0, y=0, z=0):
    M = np.eye(4); M[:3, 3] = (x, y, z); return M

def Mrotz(deg):
    a = math.radians(deg); M = np.eye(4)
    M[0, 0], M[0, 1], M[1, 0], M[1, 1] = math.cos(a), -math.sin(a), math.sin(a), math.cos(a)
    return M

def polyline2d(pts):
    pts = [tuple(map(float, p)) for p in pts]
    if pts[0] != pts[-1]:
        pts = pts + [pts[0]]
    return f.createIfcPolyline([f.createIfcCartesianPoint(p) for p in pts])

def profile(outer, holes=()):
    if holes:
        return f.createIfcArbitraryProfileDefWithVoids("AREA", None, polyline2d(outer), [polyline2d(h) for h in holes])
    return f.createIfcArbitraryClosedProfileDef("AREA", None, polyline2d(outer))

def prism(outer, z0, h, holes=(), origin=(0, 0)):
    ox, oy = origin
    o = [(x - ox, y - oy) for x, y in outer]
    hs = [[(x - ox, y - oy) for x, y in hh] for hh in holes]
    return f.createIfcExtrudedAreaSolid(profile(o, hs), axis3((0, 0, z0)), D3(0, 0, 1), float(h))

def box(x0, x1, y0, y1, z0, z1):
    return prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1 - z0)

def faceset(verts, faces):
    pl = f.createIfcCartesianPointList3D([tuple(map(float, v)) for v in verts])
    fs = [f.createIfcIndexedPolygonalFace([i + 1 for i in face]) for face in faces]
    return f.createIfcPolygonalFaceSet(pl, True, fs, None)

def sloped_prism(outer, ztop_fn, thick):
    """closed face set: polygon with planar sloped top z=ztop_fn(x,y), bottom = top - thick"""
    n = len(outer)
    verts = [(x, y, ztop_fn(x, y)) for x, y in outer] + [(x, y, ztop_fn(x, y) - thick) for x, y in outer]
    faces = [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
    for k in range(n):
        k2 = (k + 1) % n
        faces.append([k, n + k, n + k2, k2])
    return faceset(verts, faces)

def pyramid(cx, cy, z0, half, rise, sides=4, rot=45.0):
    verts = []
    for k in range(sides):
        a = math.radians(rot + 360.0 * k / sides)
        verts.append((cx + half * math.cos(a), cy + half * math.sin(a), z0))
    verts.append((cx, cy, z0 + rise))
    faces = [list(range(sides - 1, -1, -1))]
    for k in range(sides):
        faces.append([k, (k + 1) % sides, sides])
    return faceset(verts, faces)

def gable(x0, x1, y0, y1, z0, rise, ridge_along="y"):
    if ridge_along == "y":
        xm = (x0 + x1) / 2
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (xm, y0, z0 + rise), (xm, y1, z0 + rise)]
        faces = [[3, 2, 1, 0], [0, 1, 4], [3, 5, 2], [1, 2, 5, 4], [0, 4, 5, 3]]
    else:
        ym = (y0 + y1) / 2
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, ym, z0 + rise), (x1, ym, z0 + rise)]
        faces = [[3, 2, 1, 0], [0, 4, 3], [1, 2, 5], [0, 1, 5, 4], [3, 4, 5, 2]]
    return faceset(v, faces)

def rep(items, kind=None):
    if kind is None:
        kind = "Tessellation" if all(i.is_a("IfcTessellatedFaceSet") for i in items) else "SweptSolid"
    return f.createIfcShapeRepresentation(body, "Body", kind, items)

def make(ifc_class, name, storey, items, M, matkey, predefined=None, desc=None, tag=None, longname=None):
    el = API.root.create_entity(f, ifc_class=ifc_class, name=name, predefined_type=predefined)
    if desc:
        el.Description = desc
    if tag and hasattr(el, "Tag"):
        el.Tag = tag
    if longname and hasattr(el, "LongName"):
        el.LongName = longname
    if items:
        API.geometry.assign_representation(f, product=el, representation=rep(items))
        st = MATS[matkey][1]
        for it in items:
            f.createIfcStyledItem(it, [st], None)
    el.ObjectPlacement = placement(M)
    if storey is not None:
        (AGG if ifc_class == "IfcSpace" else CONTAIN).setdefault(storey, []).append(el)
    if matkey and matkey != "space":
        ASSIGN.setdefault(matkey, []).append(el)
    return el

from shapely.geometry import Polygon as _SPoly
def offset_poly(outer, holes, d):
    g = _SPoly(outer, holes).buffer(d, join_style="mitre")
    if g.geom_type != "Polygon":
        g = max(g.geoms, key=lambda x: x.area)
    o = list(g.exterior.coords)[:-1]
    hs = [list(h.coords)[:-1] for h in g.interiors]
    return o, hs

def add_pset(el, name, props):
    ps = API.pset.add_pset(f, product=el, name=name)
    API.pset.edit_pset(f, pset=ps, properties=props)

# ---------------------------------------------------------------- spatial structure
site = API.root.create_entity(f, ifc_class="IfcSite", name="Museum plot, Leoforos Stratou 2")
site.LongName = "Museum of Byzantine Culture plot (15,439 m2)"
def dms(dd):
    d = int(dd); m = int((dd - d) * 60); sec = (dd - d - m / 60) * 3600
    return [d, m, int(sec), int(round((sec - int(sec)) * 1e6))]
site.RefLatitude = dms(LAT0)
site.RefLongitude = dms(LON0)
site.RefElevation = SITE_ELEV
site.ObjectPlacement = placement(np.eye(4))
API.aggregate.assign_object(f, relating_object=project, products=[site])

def make_building(name, longname, storeys, M):
    b = API.root.create_entity(f, ifc_class="IfcBuilding", name=name)
    b.LongName = longname
    b.ObjectPlacement = placement(M)
    API.aggregate.assign_object(f, relating_object=site, products=[b])
    out = {}
    for key, (sname, elev, desc) in storeys.items():
        s = API.root.create_entity(f, ifc_class="IfcBuildingStorey", name=sname)
        s.Elevation = elev
        s.Description = desc
        s.ObjectPlacement = placement(M @ Mtrans(0, 0, elev))
        API.aggregate.assign_object(f, relating_object=b, products=[s])
        out[key] = s
    return b, out

bldA, SA = make_building("Museum of Byzantine Culture", "Main museum building (Kyriakos Krokos, 1977/1989-1993)", {
    "B1": ("B1 - Storerooms and conservation", -4.80, "Archaeological storerooms and conservation laboratories (layout not surveyed)"),
    "00": ("00 - Entrance and exhibition", 0.00, "Entrance court, entrance hall and the rising route through the 11 permanent-exhibition rooms"),
    "01": ("01 - Upper floor", 4.20, "Offices and terraces above the entrance hall and the north-west wing"),
    "RF": ("RF - Roofs", 7.10, "Roofs, clerestories and rooflights"),
}, np.eye(4))
addr = f.createIfcPostalAddress(None, None, None, None, ["Leoforos Stratou 2"], None, "Thessaloniki", "Central Macedonia", "546 40", "Greece")
bldA.BuildingAddress = addr

# ---------------------------------------------------------------- building generator
SLAB = 0.35
ROOF_T = 0.40
EXT_T, COURT_T, INT_T, PART_T, WING_T, GLZ_T = 0.45, 0.40, 0.30, 0.15, 0.25, 0.15
SEG_ELEMS = {}

def zstack(z, face):
    """vertical decomposition of an envelope wall for zone z. face: 'ext' or 'court'"""
    e, T = z["e"], z["T"]
    parts = []
    if face == "ext":
        top = min(max(e, 0.0) + 0.9, 1.6)
        parts.append(("plinth", GRADE, top))
        base = top
    else:
        base = -SLAB
    if z["cls"] == HALL:
        top_wall = T - P.CLERESTORY                      # brick panels + 3 concrete bands, then the clerestory ribbon
        bands = [(e + 2.5, e + 2.8), (e + 4.5, e + 4.8), (top_wall - 0.45, top_wall)]
    else:
        bands = []
        if T >= 6.4:
            bands.append((3.85, 4.15))
        bands.append((T - 0.35, T))
        top_wall = T
    cur = base
    for b0, b1 in bands:
        if b0 <= cur + 0.25:
            continue
        parts.append(("brick", cur, b0))
        parts.append(("band", b0, b1))
        cur = b1
    if cur < top_wall - 0.05:
        parts.append(("brick", cur, top_wall))
    if z["cls"] == HALL:
        parts.append(("clerestory", top_wall, T))
    return parts

class Ctx:
    pass

def run_building(C):
    """C: Ctx with zones, outline, grid, M (frame->project), storeys S, prefix"""
    P.set_grid(*C.grid)
    lab, inside = P.build_labels(C.outline, C.zones, from_rects=getattr(C, 'from_rects', False))
    polys = P.zone_polygons(lab, len(C.zones))
    segs = P.boundaries(lab)
    C.lab, C.polys, C.segs = lab, polys, segs
    M0 = C.M
    S = C.S

    def lab_at(u, v):
        i = int(math.floor((u - P.U0) / P.RES)); j = int(math.floor((v - P.V0) / P.RES))
        if 0 <= i < P.NU and 0 <= j < P.NV:
            return int(lab[i, j])
        return 0

    def zl(label):
        return None if label == 0 else C.zones[label - 1]

    def cls(label):
        z = zl(label)
        return EXT if z is None else z["cls"]

    def boxwall_M(o, c, s0, z0=0.0):
        if o == "V":
            return M0 @ Mtrans(s0, c, z0)
        return M0 @ Mtrans(c, s0, z0) @ Mrotz(90)

    def wall_items_local(o, L, w0, w1, z0, z1, x0=0.0):
        # local frame: x along the wall from 0..L, y across; for 'U' walls local y = -(normal offset)
        if o == "V":
            return box(x0, L, w0, w1, z0, z1)
        return box(x0, L, -w1, -w0, z0, z1)

    def seg_piece(o, c, s0, s1, w0, w1, z0, z1, ifc_class, name, storey, matkey, predefined=None, ext0=0.0, ext1=0.0, **kw):
        L = (s1 - s0) + ext0 + ext1
        M = boxwall_M(o, c, s0 - ext0, z0)
        it = wall_items_local(o, L, w0, w1, 0.0, z1 - z0)
        return make(ifc_class, name, storey, [it], M, matkey, predefined=predefined, **kw)

    # ------------------------------------------------ envelope / partitions
    for si, sg in enumerate(segs):
        a, b = sg["minus"], sg["plus"]
        ca, cb = cls(a), cls(b)
        za, zb = zl(a), zl(b)
        o, c, s0, s1 = sg["o"], sg["c"], sg["s0"], sg["s1"]
        L = s1 - s0
        if L < 0.35:                       # raster slivers between hand-read rectangles
            continue
        elems = []
        pair = {ca, cb}

        def normal_dir_out(outside_is_plus):
            return 1 if outside_is_plus else -1

        other = (pair - {EXT, COURT, PORTICO})
        envelope = len(other) == 1 and len(pair) == 2 and (
            EXT in pair or (COURT in pair and other <= {HALL, WING, PAV, SERVICE})
            or (PORTICO in pair and other <= {HALL, WING, PAV, SERVICE, LOBBY, CIRC}))
        if envelope:
            # envelope wall of the interior zone
            if ca in (EXT, COURT, PORTICO) and cb not in (EXT, COURT, PORTICO):
                zin, outside_plus, outcls = zb, False, ca
            elif cb in (EXT, COURT, PORTICO) and ca not in (EXT, COURT, PORTICO):
                zin, outside_plus, outcls = za, True, cb
            else:
                continue
            face = "ext" if outcls == EXT else "court"
            t = EXT_T if face == "ext" else COURT_T
            w0, w1 = (-t, 0.0) if outside_plus else (0.0, t)
            n = 1 if outside_plus else -1
            # corners: walls along u ('V') run through every corner, walls along v ('U') stop short
            # of them - avoids coplanar overlapping faces (render artefacts) and leaves no gaps
            ext = []
            for end, sgn in ((s0, -1), (s1, 1)):
                pu = end + sgn * 0.05
                pin = c - n * t / 2
                pout = c + n * 0.05
                if o == "V":
                    li, lo_ = lab_at(pu, pin), lab_at(pu, pout)
                else:
                    li, lo_ = lab_at(pin, pu), lab_at(pout, pu)
                outside = (EXT, COURT, PORTICO)
                if cls(li) in outside:                                  # convex corner
                    ext.append(-t if o == "U" else 0.0)
                elif cls(lo_) not in outside:                           # re-entrant corner
                    ext.append(t if o == "V" else 0.0)
                else:                                                   # facade continues
                    ext.append(0.0)
            if (s1 - s0) + ext[0] + ext[1] < 0.05:
                continue
            for kind, z0, z1 in zstack(zin, face):
                nm = f"{zin['name']} - {'external' if face == 'ext' else 'court'} wall"
                if kind == "plinth":
                    el = seg_piece(o, c, s0, s1, w0, w1, z0, z1, "IfcWall", nm + " - stone plinth", S["00"], "stone",
                                   "SOLIDWALL", ext[0], ext[1])
                elif kind == "brick":
                    el = seg_piece(o, c, s0, s1, w0, w1, z0, z1, "IfcWall", nm + " - brick", S["00"], "brick",
                                   "SOLIDWALL", ext[0], ext[1])
                elif kind == "band":
                    el = seg_piece(o, c, s0, s1, w0, w1, z0, z1, "IfcBeam", nm + " - concrete band", S["00"], "concrete",
                                   "BEAM", ext[0], ext[1], desc="Exposed reinforced-concrete ring beam (horizontal band)")
                elif kind == "clerestory":
                    # glazing set back + vertical concrete louvre fins on the wall line
                    gw = (-0.30, -0.26) if outside_plus else (0.26, 0.30)
                    el = seg_piece(o, c, s0, s1, gw[0], gw[1], z0, z1, "IfcWindow", f"{zin['name']} - clerestory glazing",
                                   S["00"], "glass", "WINDOW", ext[0] - 0.02, ext[1] - 0.02, desc="Continuous clerestory glazing")
                    elems.append((el, z0, z1, kind, gw[0], gw[1]))
                    Lf = L + ext[0] + ext[1]
                    nf = max(2, int(Lf / 0.45))
                    items = []
                    for k in range(nf):
                        x = (k + 0.5) * Lf / nf
                        if o == "V":
                            items.append(box(x - 0.04, x + 0.04, w0 + 0.05, w1, 0.0, z1 - z0))
                        else:
                            items.append(box(x - 0.04, x + 0.04, -w1, -(w0 + 0.05), 0.0, z1 - z0))
                    el2 = make("IfcShadingDevice", f"{zin['name']} - clerestory louvres", S["00"], items,
                               boxwall_M(o, c, s0 - ext[0], z0), "concrete", predefined="JALOUSIE",
                               desc="Vertical exposed-concrete louvre fins shading the clerestory")
                    elems.append((el2, z0, z1, "fins", w0, w1))
                    continue
                if face == "ext" or kind != "plinth":
                    add_pset(el, "Pset_WallCommon" if el.is_a("IfcWall") else "Pset_BeamCommon",
                             {"IsExternal": True, "LoadBearing": kind == "band"})
                elems.append((el, z0, z1, kind, w0, w1))
            # pilasters on external hall facades
            if zin["cls"] == HALL and face == "ext" and L > 3.0:
                nb = max(1, round(L / 6.0))
                for k in range(nb + 1):
                    x = s0 + k * L / nb
                    x = min(max(x, s0 + 0.3), s1 - 0.3)
                    pw = (0.0, 0.12) if outside_plus else (-0.12, 0.0)
                    zb0 = zstack(zin, face)[0][2]
                    it = wall_items_local(o, 0.6, pw[0], pw[1], 0.0, zin["T"] - zb0)
                    colm = make("IfcColumn", f"{zin['name']} - pilaster", S["00"], [it],
                                boxwall_M(o, c, x - 0.3, zb0), "concrete", predefined="PILASTER",
                                desc="Exposed concrete pilaster")
            # basement retaining wall under envelope
            zb_top = GRADE if face == "ext" else -SLAB
            if False and C.basement and outcls != PORTICO:
              el = seg_piece(o, c, s0, s1, w0, w1, -4.80 - 0.40, zb_top, "IfcWall", f"{zin['name']} - basement retaining wall",
                           S["B1"], "concrete", "SOLIDWALL", ext[0], ext[1])
              add_pset(el, "Pset_WallCommon", {"IsExternal": True, "LoadBearing": True})
            SEG_ELEMS[(C.prefix, si)] = elems
            continue

        if COURT in pair and PORTICO in pair:
            # colonnade: columns on the court edge, beam above, railing on the portico roof
            court_plus = cb == COURT
            n = 1 if court_plus else -1
            nc = max(1, math.ceil(L / 3.8))
            for k in range(nc + 1):
                x = s0 + k * L / nc
                x = min(max(x, s0 + 0.225), s1 - 0.225)
                wc0, wc1 = (-0.45, 0.0) if court_plus else (0.0, 0.45)
                it = wall_items_local(o, 0.45, wc0, wc1, 0.0, 3.1)
                colm = make("IfcColumn", "Peristyle column", S["00"], [it], boxwall_M(o, c, x - 0.225, 0.0),
                            "concrete", predefined="COLUMN", desc="Square exposed-concrete column of the peristyle")
                add_pset(colm, "Pset_ColumnCommon", {"IsExternal": True, "LoadBearing": True})
            wc0, wc1 = (-0.45, 0.0) if court_plus else (0.0, 0.45)
            bm = seg_piece(o, c, s0, s1, wc0, wc1, 3.1, 3.6, "IfcBeam", "Peristyle edge beam", S["00"], "concrete", "BEAM")
            r0, r1 = (-0.35, -0.10) if court_plus else (0.10, 0.35)
            rl = seg_piece(o, c, s0, s1, r0, r1, 3.6 + ROOF_T, 3.6 + ROOF_T + 1.0, "IfcRailing", "Terrace balustrade - perforated brick",
                           S["01"], "brick", "BALUSTRADE")
            if False:
                seg_piece(o, c, s0, s1, wc0, wc1, -5.2, -0.30, "IfcWall", "Basement retaining wall (court edge)", S["B1"], "concrete", "SOLIDWALL")
            continue

        if COURT in pair and pair & {RAMP, LOBBY, CIRC}:
            zin = zb if ca == COURT else za
            court_plus = cb == COURT
            w0, w1 = (-GLZ_T, 0.0) if court_plus else (0.0, GLZ_T)
            z0, z1 = 0.0, zin["T"]
            cw = API.root.create_entity(f, ifc_class="IfcCurtainWall", name=f"{zin['name']} - glazed screen to atrium")
            cw.ObjectPlacement = placement(boxwall_M(o, c, s0, 0.0))
            CONTAIN.setdefault(S["00"], []).append(cw)
            glass = seg_piece(o, c, s0, s1, w0 + 0.05, w1 - 0.05, z0, z1, "IfcPlate", "Glazing", None, "glass", "CURTAIN_PANEL")
            items = []
            nm = max(1, round(L / 1.6))
            for k in range(nm + 1):
                x = k * L / nm
                x = min(max(x, 0.05), L - 0.05)
                items.append(wall_items_local(o, x + 0.05, w0, w1, 0.0, z1 - z0, x - 0.05))
            for zz in (0.0, 2.6, z1 - z0 - 0.1):
                items.append(wall_items_local(o, L, w0, w1, zz, zz + 0.1))
            frame = make("IfcMember", "Mullions and transoms", None, items, boxwall_M(o, c, s0, 0.0), "steel", predefined="MULLION")
            API.aggregate.assign_object(f, relating_object=cw, products=[glass, frame])
            SEG_ELEMS[(C.prefix, si)] = [(glass, z0, z1, "glazing", w0, w1)]
            if False:
                seg_piece(o, c, s0, s1, w0, w1, -5.2, -0.30, "IfcWall", "Basement retaining wall (court edge)", S["B1"], "concrete", "SOLIDWALL")
            continue

        # interior partitions - only where the ground-floor sheet draws a cut (thick) wall
        if pair <= {RAMP, LOBBY, CIRC} or pair & {COURT, PORTICO, EXT}:
            continue
        if C.prefix == "A":
            cov, _runs = P.wall_coverage(o, c, s0, s1)
            if cov < 0.30:
                continue
        if HALL in pair or PAV in pair:
            t, matkey = INT_T, "brick"
        elif WING in pair:
            t, matkey = WING_T, "brick"
        elif SERVICE in pair:
            t, matkey = PART_T, "plaster"
        else:
            t, matkey = INT_T, "brick"
        zbase = min(za["e"], zb["e"]) - SLAB
        ztop = max(za["T"], zb["T"])
        el = seg_piece(o, c, s0, s1, -t / 2, t / 2, zbase, ztop, "IfcWall", f"Wall {za['name']} / {zb['name']}", S["00"], matkey,
                       "SOLIDWALL", 0.07, 0.07)
        add_pset(el, "Pset_WallCommon", {"IsExternal": False, "LoadBearing": True})
        SEG_ELEMS[(C.prefix, si)] = [(el, zbase, ztop, "interior", -t / 2, t / 2)]

    # ------------------------------------------------ slabs, roofs, spaces
    for idx, pl in polys.items():
        z = C.zones[idx - 1]
        for k, (outer, holes) in enumerate(pl):
            ox, oy = outer[0]
            Mz = M0 @ Mtrans(ox, oy, 0)
            nm = z["name"] + (f" ({k + 1})" if len(pl) > 1 else "")
            if z["cls"] == COURT:
                po, ph = offset_poly(outer, holes, 0.03)
                zf = P.B1_ELEV if z.get("sunken") else 0.0          # sunken court: floor at basement level (hall 10 in SX2)
                sl = make("IfcSlab", f"{nm} - paving", S["B1"] if z.get("sunken") else S["00"], [prism(po, zf - 0.30, 0.30, ph, (ox, oy))],
                          Mz, "paving", "FLOOR", desc="Marble flagstone paving, external")
                sp = make("IfcSpace", z["name"], S["00"], [prism(outer, zf, 3.0 - zf, holes, (ox, oy))], Mz, "space", "EXTERNAL",
                          longname=z.get("long", z["name"]))
                add_pset(sp, "Pset_SpaceCommon", {"IsExternal": True, "PubliclyAccessible": True, "Reference": z["id"]})
                continue
            e, T = z["e"], z["T"]
            if z["cls"] == RAMP:
                axis = z["axis"]
                e0, e1 = z["e"], z["e_end"]
                coords = [p[1] if axis[0] == "v" else p[0] for p in outer]
                lo, hi = min(coords), max(coords)
                if axis[1] == "-":
                    fn = lambda x, y, lo=lo, hi=hi: e0 + (e1 - e0) * (hi - (y + oy if axis[0] == "v" else x + ox)) / (hi - lo)
                else:
                    fn = lambda x, y, lo=lo, hi=hi: e0 + (e1 - e0) * ((y + oy if axis[0] == "v" else x + ox) - lo) / (hi - lo)
                ramp = API.root.create_entity(f, ifc_class="IfcRamp", name=f"{nm}", predefined_type="STRAIGHT_RUN_RAMP")
                ramp.ObjectPlacement = placement(Mz)
                ramp.Description = z.get("long")
                CONTAIN.setdefault(S["00"], []).append(ramp)
                po, _ = offset_poly(outer, [], -0.03)
                loc = [(x - ox, y - oy) for x, y in po]
                fl = make("IfcRampFlight", f"{nm} - flight", None, [sloped_prism(loc, fn, SLAB)], Mz, "marble", "STRAIGHT",
                          desc=f"Gentle ramp {e0:+.2f} to {e1:+.2f} (slope {100 * abs(e1 - e0) / (hi - lo):.1f}%)")
                API.aggregate.assign_object(f, relating_object=ramp, products=[fl])
                floor_z = e0
            else:
                po, ph = offset_poly(outer, holes, -0.03)
                if not z.get("noslab"):
                    sl = make("IfcSlab", f"{nm} - floor slab", S["00"], [prism(po, e - SLAB, SLAB, ph, (ox, oy))], Mz,
                              "marble", "FLOOR", desc="RC slab with polished marble floor")
                floor_z = e
            # roof
            rt = 0.35 if z["cls"] == PORTICO else ROOF_T
            ro, rh = (offset_poly(outer, holes, P.HALL_ROOF["cornice_out"]) if z["cls"] == HALL else (outer, holes))
            roof = make("IfcSlab", f"{nm} - roof", S["RF"], [prism(ro, T, rt, rh, (ox, oy))], Mz,
                        "roof" if z["cls"] != PORTICO else "concrete", "ROOF",
                        desc="Flat RC roof" + (" (terrace over the peristyle)" if z["cls"] == PORTICO else ""))
            add_pset(roof, "Pset_SlabCommon", {"IsExternal": True})
            C.roofs[z["id"]] = roof
            # space
            sp = make("IfcSpace", z.get("ref", z["id"]) if z["cls"] == HALL else z["name"], S["00"],
                      [prism(outer, floor_z, T - floor_z, holes, (ox, oy))], Mz, "space", "INTERNAL",
                      longname=z.get("long", z["name"]))
            props = {"IsExternal": False, "PubliclyAccessible": z["cls"] in (HALL, RAMP, LOBBY, CIRC, PORTICO, PAV),
                     "Reference": z["name"]}
            add_pset(sp, "Pset_SpaceCommon", props)
            if z["cls"] == HALL:
                add_pset(sp, "MBC_Exhibition", {"RoomNumber": z["ref"], "Title": z["long"],
                                                "FloorLevel": float(e), "ClearHeightToRoofSoffit": float(T - e)})
            C.spaces[z["id"]] = sp
            a_net = P.area(outer) + sum(P.area(h) for h in holes)
            q = API.pset.add_qto(f, product=sp, name="Qto_SpaceBaseQuantities")
            API.pset.edit_qto(f, qto=q, properties={"NetFloorArea": round(a_net, 2), "Height": round(T - floor_z, 2)})

    # ------------------------------------------------ roof system (tectonic spec: parapets, hall decks, light-monitor rows)
    from shapely.geometry import Polygon as SPoly2
    from shapely.ops import unary_union as _union
    HR = P.HALL_ROOF
    part_polys = []
    for idx, pl in polys.items():
        z = C.zones[idx - 1]
        if z["cls"] in (COURT,) or z["T"] <= 0:
            continue
        for outer, holes in pl:
            part_polys.append((z, SPoly2(outer, holes)))
    n_par = 0
    for z, pg in part_polys:
        ishall = z["cls"] == HALL
        ph = HR["parapet_h"] if ishall else P.LOW_PARAPET
        pt = HR["parapet_t"] if ishall else 0.25
        rt = 0.35 if z["cls"] == PORTICO else ROOF_T
        same_or_higher = [q for z2, q in part_polys if z2 is not z and z2["T"] >= z["T"] - 0.05]
        band = pg.difference(pg.buffer(-pt))
        if same_or_higher:
            band = band.difference(_union(same_or_higher).buffer(0.12))
        geoms = [band] if band.geom_type == "Polygon" else list(getattr(band, "geoms", []))
        for g in geoms:
            if g.geom_type != "Polygon" or g.area < 0.08:
                continue
            o = list(g.exterior.coords)[:-1]
            hs = [list(h.coords)[:-1] for h in g.interiors]
            ox, oy = o[0]
            el = make("IfcWall", f"{z['name']} - roof parapet", S["RF"], [prism(o, z["T"] + rt, ph, hs, (ox, oy))],
                      M0 @ Mtrans(ox, oy, 0), "concrete" if ishall else "brick", "PARAPET")
            n_par += 1
    C.n_parapets = n_par
    n_mon = 0
    for z in C.zones:
        if z["cls"] != HALL:
            continue
        u0, u1, v0, v1 = z["rects"][0]
        along_u = (u1 - u0) >= (v1 - v0)
        a0, a1, c0, c1 = (u0, u1, v0, v1) if along_u else (v0, v1, u0, u1)
        pt = HR["parapet_t"] + 0.05
        deck = z["T"] + ROOF_T
        def bx(s0_, s1_, k0, k1, z0_, z1_):         # box given along-axis range s and cross range k
            return box(s0_, s1_, k0, k1, z0_, z1_) if along_u else box(k0, k1, s0_, s1_, z0_, z1_)
        rims = ((c0 + pt, c0 + pt + HR["rim_w"]), (c1 - pt - HR["rim_w"], c1 - pt))
        for k0, k1 in rims:                          # two continuous concrete rims on the long sides
            make("IfcBeam", f"{z['name']} - roof rim beam", S["RF"], [bx(a0 + pt, a1 - pt, k0, k1, deck, deck + HR["rim_h"])], M0,
                 "concrete", "BEAM", desc="Continuous raised concrete rim along the hall roof (SX4 strip, 3-D views) [P]")
        ck0, ck1 = rims[0][1] + HR["glass_margin"], rims[1][0] - HR["glass_margin"]            # central skylight run between the rims
        Lm = (a1 - a0) - 2 * (pt + 0.3)
        nb = max(2, round(Lm / HR["bay"]))
        bay = Lm / nb
        for k in range(nb):                          # sawtooth: sloped glass rising to a vertical concrete back wall
            s0_ = a0 + pt + 0.3 + k * bay
            s1_ = s0_ + bay
            make("IfcWall", f"{z['name']} - roof sawtooth back wall", S["RF"], [bx(s1_ - HR["back_t"], s1_, ck0, ck1, deck, deck + HR["rim_h"])],
                 M0, "concrete", "ELEMENTEDWALL", desc="Vertical back wall of a roof skylight bay [P]")
            pts = [(s0_, ck0), (s1_ - HR["back_t"], ck0), (s1_ - HR["back_t"], ck1), (s0_, ck1)] if along_u else \
                  [(ck0, s0_), (ck1, s0_), (ck1, s1_ - HR["back_t"]), (ck0, s1_ - HR["back_t"])]
            span = bay - HR["back_t"]
            if along_u:
                fn = lambda x, y, s0_=s0_, span=span: deck + HR["glass_lo"] + (HR["glass_hi"] - HR["glass_lo"]) * (x - s0_) / span
            else:
                fn = lambda x, y, s0_=s0_, span=span: deck + HR["glass_lo"] + (HR["glass_hi"] - HR["glass_lo"]) * (y - s0_) / span
            make("IfcWindow", f"{z['name']} - roof skylight (sawtooth bay)", S["RF"], [sloped_prism(pts, fn, 0.06)], M0, "skyglass", "SKYLIGHT")
            n_mon += 1
    C.n_monitors = n_mon

    # ------------------------------------------------ basement
    if C.basement:
        bmask = P.b1_mask(inside.shape, P.RES, P.U0, P.V0)   # footprint filled from sheet SX2; the sunken court (10) is a void in it
        from scipy import ndimage as _ndi
        bmask = _ndi.binary_opening(bmask, np.ones((5, 5)))
        loops = P.loops_from_mask(bmask)
        outers = [l for l in loops if P.area(l) > 0]
        holes = [l for l in loops if P.area(l) < 0]
        for k, o in enumerate(outers):
            hs = [h for h in holes if P.point_in(o, h[0])]
            ox, oy = o[0]
            Mz = M0 @ Mtrans(ox, oy, 0)
            make("IfcSlab", "Basement slab", S["B1"], [prism(o, P.B1_ELEV - 0.40, 0.40, hs, (ox, oy))], Mz, "concrete", "BASESLAB")
            # perimeter retaining wall of the basement (the sheet's footprint reaches beyond the ground-floor building)
            try:
                inn, _ = offset_poly(o, [], -0.45)
                rw = make("IfcWall", "Basement perimeter retaining wall", S["B1"],
                          [prism(o, P.B1_ELEV, -0.30 - P.B1_ELEV, [inn] + [h2 for h2 in hs], (ox, oy))], Mz, "concrete", "SOLIDWALL")
                add_pset(rw, "Pset_WallCommon", {"IsExternal": True, "LoadBearing": True})
            except Exception as ex:
                print("  retaining wall skipped", ex)
            sp = make("IfcSpace", "B1", S["B1"], [prism(o, P.B1_ELEV, 4.45, hs, (ox, oy))], Mz, "space", "INTERNAL",
                      longname="Basement (sheet SX2): storerooms 4, halls 5 and 9, sunken-court hall 10 - rooms not subdivided")
            add_pset(sp, "Pset_SpaceCommon", {"IsExternal": False, "PubliclyAccessible": False, "Reference": "B1"})
    return C

def find_seg(C, za, zb, at=None, near_c=None):
    ids = [i + 1 for i, z in enumerate(C.zones) if z["id"] == za], \
          [0] if zb == "EXT" else [i + 1 for i, z in enumerate(C.zones) if z["id"] == zb]
    best = None
    for si, s in enumerate(C.segs):
        if (s["minus"] in ids[0] and s["plus"] in ids[1]) or (s["plus"] in ids[0] and s["minus"] in ids[1]):
            L = s["s1"] - s["s0"]
            if at is not None and not (s["s0"] + 0.5 <= at <= s["s1"] - 0.5):
                continue
            key = abs(s["c"] - near_c) if near_c is not None else -L
            if best is None or key < best[2]:
                best = (si, s, key)
    return best and best[:2]

# ---- occupancy registry: every opening / window on a wall segment is recorded so nothing can overlap
OCC = {}
MARGIN = 0.35            # minimum clear wall between two openings, and between an opening and a wall end (m)

def occupied(C, si, a, b, z0, z1, margin=MARGIN):
    for (a2, b2, z02, z12) in OCC.get((C.prefix, si), []):
        if a - margin < b2 and b + margin > a2 and z0 < z12 and z1 > z02:
            return True
    return False

def door_geom(o, L, w0, w1, h, double=False):
    t0, t1 = (w0 + w1) / 2 - 0.03, (w0 + w1) / 2 + 0.03
    items = []
    for a, b2 in ((0, 0.08), (L - 0.08, L)):
        items.append((a, b2, w0, w1, 0, h))
    items.append((0, L, w0, w1, h - 0.08, h))
    if double:
        items.append((0.08, L / 2 - 0.005, t0, t1, 0, h - 0.08))
        items.append((L / 2 + 0.005, L - 0.08, t0, t1, 0, h - 0.08))
    else:
        items.append((0.08, L - 0.08, t0, t1, 0, h - 0.08))
    return items

def open_seg(C, si, at, w=2.6, h=3.2, door=None, name="Passage", sill=None, storey="00", check=True):
    """cut an opening of width w centred at `at` along boundary segment si; optionally fill it with a door"""
    s = C.segs[si]
    elems = SEG_ELEMS.get((C.prefix, si))
    if not elems:
        return False
    o, c = s["o"], s["c"]
    zl_ = lambda lab_: None if lab_ == 0 else C.zones[lab_ - 1]
    lv = [z["e"] for z in (zl_(s["minus"]), zl_(s["plus"])) if z]
    z0 = max(lv) if sill is None else sill
    z1 = z0 + h
    if at - w / 2 < s["s0"] + 0.2 or at + w / 2 > s["s1"] - 0.2:
        return False
    if check and occupied(C, si, at - w / 2, at + w / 2, z0, z1):
        return False
    filled = False
    cut = False
    for el, e0, e1, kind, ww0, ww1 in elems:
        if kind in ("fins",):
            continue
        if e1 <= z0 + 0.01 or e0 >= z1 - 0.01:
            continue
        op = API.root.create_entity(f, ifc_class="IfcOpeningElement", name=f"Opening - {name}", predefined_type="OPENING")
        if o == "V":
            M = C.M @ Mtrans(at - w / 2, c, max(z0, e0) - 0.01)
        else:
            M = C.M @ Mtrans(c, at - w / 2, max(z0, e0) - 0.01) @ Mrotz(90)
        it = box(0, w, -0.8, 0.8, 0, min(z1, e1) - max(z0, e0) + 0.02)
        API.geometry.assign_representation(f, product=op, representation=rep([it]))
        op.ObjectPlacement = placement(M)
        API.feature.add_feature(f, feature=op, element=el)
        cut = True
        if door and not filled and e0 <= z0 + 0.6:
            dcls, dtype, dname = door
            wc = (ww0 + ww1) / 2
            thick_rng = (wc - 0.12, wc + 0.12) if o == "V" else (-wc - 0.12, -wc + 0.12)
            if o == "V":
                Md = C.M @ Mtrans(at - w / 2, c, z0)
            else:
                Md = C.M @ Mtrans(c, at - w / 2, z0) @ Mrotz(90)
            its = [box(a, b2, y0, y1, zz0, zz1) for a, b2, y0, y1, zz0, zz1 in door_geom(o, w, *thick_rng, h, w > 1.6)]
            d = make(dcls, dname, C.S[storey], its, Md, "timber" if dcls == "IfcDoor" else "glass", dtype)
            d.OverallWidth, d.OverallHeight = float(w), float(h)
            API.feature.add_filling(f, opening=op, element=d)
            filled = True
    if cut:
        OCC.setdefault((C.prefix, si), []).append((at - w / 2, at + w / 2, z0, z1))
    return cut

def add_opening(C, za, zb, at=None, near_c=None, **kw):
    r = find_seg(C, za, zb, at, near_c)
    if r is None:
        print("  !! no boundary", za, zb, at); return False
    si, s = r
    at = (s["s0"] + s["s1"]) / 2 if at is None else at
    ok = open_seg(C, si, at, **kw)
    if not ok:
        print("  !! opening not placed", za, zb, at, kw.get("name"))
    return ok

def add_window(C, si, at, w, sill, h, name):
    s = C.segs[si]
    elems = SEG_ELEMS.get((C.prefix, si))
    if not elems:
        return False
    o, c = s["o"], s["c"]
    if at - w / 2 < s["s0"] + 0.6 or at + w / 2 > s["s1"] - 0.6:     # keep clear of corners
        return False
    if occupied(C, si, at - w / 2, at + w / 2, sill, sill + h):
        return False
    for el, e0, e1, kind, ww0, ww1 in elems:
        if kind != "brick" or not (e0 <= sill and sill + h <= e1):
            continue
        op = API.root.create_entity(f, ifc_class="IfcOpeningElement", name="Opening - window", predefined_type="OPENING")
        if o == "V":
            M = C.M @ Mtrans(at - w / 2, c, sill)
        else:
            M = C.M @ Mtrans(c, at - w / 2, sill) @ Mrotz(90)
        API.geometry.assign_representation(f, product=op, representation=rep([box(0, w, -0.8, 0.8, 0, h)]))
        op.ObjectPlacement = placement(M)
        API.feature.add_feature(f, feature=op, element=el)
        wc = (ww0 + ww1) / 2 if o == "V" else -(ww0 + ww1) / 2
        fr = [box(0, 0.07, wc - 0.1, wc + 0.1, 0, h), box(w - 0.07, w, wc - 0.1, wc + 0.1, 0, h), box(0, w, wc - 0.1, wc + 0.1, 0, 0.07),
              box(0, w, wc - 0.1, wc + 0.1, h - 0.07, h)]
        win = make("IfcWindow", name, C.S["00"] if sill < 4 else C.S["01"], fr, M, "steel", "WINDOW")
        gl = box(0.07, w - 0.07, wc - 0.015, wc + 0.015, 0.07, h - 0.07)
        win.Representation.Representations[0].Items = list(win.Representation.Representations[0].Items) + [gl]
        f.createIfcStyledItem(gl, [MATS["glass"][1]], None)
        win.OverallWidth, win.OverallHeight = float(w), float(h)
        API.feature.add_filling(f, opening=op, element=win)
        OCC.setdefault((C.prefix, si), []).append((at - w / 2, at + w / 2, sill, sill + h))
        return True
    return False

def windows_on(C, zone_ids, faces=("ext", "court"), spacing=3.6, w=1.2, sill_off=1.0, h=2.1, upper=True):
    idmap = {i + 1: z for i, z in enumerate(C.zones)}
    n_placed = 0
    for si, s in enumerate(C.segs):
        a, b = s["minus"], s["plus"]
        za, zb = idmap.get(a), idmap.get(b)
        zin = None
        if za and za["id"] in zone_ids and (b == 0 or (zb and zb["cls"] in (COURT, PORTICO))):
            zin = za
        if zb and zb["id"] in zone_ids and (a == 0 or (za and za["cls"] in (COURT, PORTICO))):
            zin = zb
        if zin is None:
            continue
        L = s["s1"] - s["s0"]
        n = int((L - 1.0) // spacing)
        if n < 1:
            continue
        for k in range(n):
            at = s["s0"] + (L - (n - 1) * spacing) / 2 + k * spacing
            n_placed += add_window(C, si, at, w, zin["e"] + sill_off, h, f"{zin['name']} - window GF")
            if upper and zin["T"] >= 6.4:
                n_placed += add_window(C, si, at, w, 4.6, 2.0, f"{zin['name']} - window FF")
    return n_placed

def doors_from_gaps(C, min_w=0.9, max_w=5.0):
    """Every cut wall that the plan sheet breaks (thin line / no thick line) gets an opening - passages wider than
    2.4 m stay open, narrower ones get a door leaf.  Walls that are skipped by the sheet-coverage rule have none."""
    n = 0
    for si, s in enumerate(C.segs):
        if not SEG_ELEMS.get((C.prefix, si)):
            continue
        cov, runs = P.wall_coverage(s["o"], s["c"], s["s0"], s["s1"], band=0.6)
        for a, b in runs:
            wlen = b - a
            if wlen < min_w or wlen > max_w:
                continue
            w = min(wlen - 0.1, 3.0)
            ext = 0 in (s["minus"], s["plus"])
            idm = {i + 1: z for i, z in enumerate(C.zones)}
            nm = " / ".join(idm[l]["name"] if l else "outside" for l in (s["minus"], s["plus"]))
            door = None
            if w <= 2.4 or ext:
                door = ("IfcDoor", "DOOR", f"Door {nm}")
            if open_seg(C, si, (a + b) / 2, w=w, h=2.4 if w <= 2.4 else 3.2, door=door, name=f"Passage {nm}"):
                n += 1
    return n

# ================================================================ building A: the museum
CA = Ctx()
CA.zones, CA.outline, CA.grid, CA.M, CA.S, CA.prefix = P.ALL, P.OUTLINE, (P.U0, P.V0, P.NU, P.NV), np.eye(4), SA, "A"
CA.roofs, CA.spaces, CA.basement, CA.from_rects = {}, {}, True, True
print("building A ...")
run_building(CA)
ZA = {z["id"]: z for z in CA.zones}

# 1. the gate (arrow 1 in sheet SX3): a 3 m gap in the thick gate wall, both faces
gate_z = ZA["GATE"]
# the gate wall is 1.2 m thick (two leaves with a gap): street leaf carries the gate, court-side leaf is an open passage
for near_c, dr in ((P.R(0, 684, 1, 692)[0], None), (P.R(0, 684, 1, 692)[1], ("IfcDoor", "GATE", "Main gate"))):
    add_opening(CA, "GATE", "EXT", at=P.px2uv(832, 0)[1], near_c=near_c, w=3.0, h=3.4,
                door=dr, name="Main gate" if dr else "Main gate passage")
# 2. all other gaps drawn in the sheet
print("  openings from sheet gaps:", doors_from_gaps(CA))
# 3. a few windows on the pavilion and rooms facing the courts; placed AFTER the openings, never overlapping them
print("  windows:", windows_on(CA, {"R9", "PAVSE", "R2B", "AUD", "R2A"}))
# arcade along the north side of the entrance court: row of tall narrow openings (3-D view f, z2 crop) [P]
print("  arcade openings:", windows_on(CA, {"ARC"}, spacing=3.1, w=1.5, sill_off=0.25, h=2.9, upper=False))

# stair from the stair core down to the basement
stair = API.root.create_entity(f, ifc_class="IfcStair", name="Stair - ground floor to basement", predefined_type="STRAIGHT_RUN_STAIR")
stair.ObjectPlacement = placement(np.eye(4))
CONTAIN.setdefault(SA["00"], []).append(stair)
su0, su1, sv0, sv1 = ZA["STS"]["rects"][0]
rise_total = -P.B1_ELEV
nR = 28
rise, going = rise_total / nR, 0.28
prof = [(0.0, 0.0)]
for k in range(nR):
    x = k * going
    prof += [(x, (k + 1) * rise), (x + going, (k + 1) * rise)]
prof += [(prof[-1][0], nR * rise + 0.4), (0.0, 0.4)]   # local +Y points DOWN here
loc = axis3((su0 + 0.3, (sv0 + sv1) / 2 - 1.1, 0.0), (0, 1, 0), (1, 0, 0))   # local X = +u, local Y = +z, extrude along +v
solid = f.createIfcExtrudedAreaSolid(profile(prof), loc, D3(0, 0, 1), 2.2)
fl = make("IfcStairFlight", "Stair flight", None, [solid], np.eye(4), "concrete", "STRAIGHT",
          desc=f"{nR} risers x {rise * 1000:.0f} mm, going {going * 1000:.0f} mm [A: sheet shows a hatched stair at this spot]")
fl.NumberOfRisers, fl.NumberOfTreads, fl.RiserHeight, fl.TreadLength = nR, nR - 1, rise, going
API.aggregate.assign_object(f, relating_object=stair, products=[fl])

# gate steps outside the gate (street level -1.20 -> court level 0.00)
gs = API.root.create_entity(f, ifc_class="IfcStair", name="Gate steps - street", predefined_type="STRAIGHT_RUN_STAIR")
gs.ObjectPlacement = placement(np.eye(4))
CONTAIN.setdefault(SA["00"], []).append(gs)
g_u1 = ZA["GATE"]["rects"][0][1]
gvc = P.px2uv(832, 0)[1]
gprof = [(0.0, 0.0)]
for k in range(4):
    gprof += [(k * 0.4, 0.3 * (k + 1)), ((k + 1) * 0.4, 0.3 * (k + 1))]
gprof[-1] = (4 * 0.4 + 0.25, 1.2)
gprof += [(4 * 0.4 + 0.25, 0.0)]
gloc = axis3((g_u1 + 4 * 0.4 + 0.25 + 0.03, gvc - 2.5, GRADE), (0, 1, 0), (-1, 0, 0))
gfl = make("IfcStairFlight", "Gate steps flight", None, [f.createIfcExtrudedAreaSolid(profile([(x, y) for x, y in gprof]), gloc, D3(0, 0, 1), 5.0)],
           np.eye(4), "marble", "STRAIGHT", desc="4 risers x 300 mm, street level to court level [A]")
API.aggregate.assign_object(f, relating_object=gs, products=[gfl])

# rooflights read from the roof plan (SX4): pyramid over the auditorium, grid lanterns over room 9 and the pavilion
def rooflight(name, zone, items_fn, hole_poly, predefined="SKYLIGHT"):
    roof = CA.roofs[zone]
    z = ZA[zone]
    op = API.root.create_entity(f, ifc_class="IfcOpeningElement", name=f"Opening - {name}", predefined_type="OPENING")
    API.geometry.assign_representation(f, product=op, representation=rep([prism(hole_poly, z["T"] - 0.1, ROOF_T + 0.2)]))
    op.ObjectPlacement = placement(np.eye(4))
    API.feature.add_feature(f, feature=op, element=roof)
    it = items_fn(z["T"] + ROOF_T)
    w = make("IfcWindow", name, SA["RF"], it, np.eye(4), "glass", predefined)
    API.feature.add_filling(f, opening=op, element=w)
    return w

def pyr_light(zone, name, half, rise, kerb=0.0):
    """glazed pyramid rooflight on a brick kerb / lantern tower of height `kerb`"""
    (u0, u1, v0, v1) = ZA[zone]["rects"][0]
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    sq = lambda h: [(cu - h, cv - h), (cu + h, cv - h), (cu + h, cv + h), (cu - h, cv + h)]
    top = 0.45
    def frustum(z):
        zb, zt, hb, ht = z + kerb, z + kerb + rise, half + 0.25, top
        v = [(cu - hb, cv - hb, zb), (cu + hb, cv - hb, zb), (cu + hb, cv + hb, zb), (cu - hb, cv + hb, zb),
             (cu - ht, cv - ht, zt), (cu + ht, cv - ht, zt), (cu + ht, cv + ht, zt), (cu - ht, cv + ht, zt)]
        fc = [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
        return [faceset(v, fc)]
    rooflight(name, zone, frustum, sq(half))
    if kerb > 0:
        zz = ZA[zone]["T"] + ROOF_T
        ring = make("IfcWall", f"{name} - lantern tower walls", SA["RF"], [prism(sq(half + 0.3), zz, kerb, [sq(half)], (cu, cv))],
                    Mtrans(cu, cv, 0), "brick", "SOLIDWALL", desc="Brick kerb / tower carrying the glazed pyramid [P]")
pyr_light("AUD", "Auditorium - lantern tower", 2.4, 1.8, kerb=2.6)
pyr_light("PAVSE", "South-east pavilion - glazed hip lantern", 3.3, 1.8, kerb=0.6)
pyr_light("R9", "Room 9 - glazed hip lantern", 3.0, 1.7, kerb=0.6)

# south canopy: slim lightweight roof on posts south of hall 7f (grey-green sheet roof in the 3-D views) [A]
cu0, cu1, cv0, cv1 = P.R(578, 718, 708, 735)
cano = make("IfcSlab", "South canopy roof", SA["00"],
            [sloped_prism([(cu0, cv0), (cu1, cv0), (cu1, cv1), (cu0, cv1)], lambda x, y: 3.9 - 0.9 * (x - cu0) / (cu1 - cu0), 0.18)],
            np.eye(4), "steel", "ROOF", desc="Lightweight canopy roof, mono-pitch [A: from Google 3-D views]")
for xs in (cu0 + 0.2, cu1 - 0.2):
    for k in range(6):
        yv = cv0 + 0.2 + k * ((cv1 - cv0 - 0.4) / 5)
        zt = 3.9 - 0.9 * (xs - cu0) / (cu1 - cu0) - 0.18
        make("IfcColumn", "Canopy post", SA["00"], [box(xs - 0.1, xs + 0.1, yv - 0.1, yv + 0.1, 0.0, zt)], np.eye(4), "steel", "COLUMN")

# terrain
terr = make("IfcGeographicElement", "Terrain (simplified)", None,
            [box(-75, 85, -120, 90, GRADE - 0.5, GRADE)], np.eye(4), "terrain", "TERRAIN")
API.spatial.assign_container(f, relating_structure=site, products=[terr])

# ================================================================ building B (south wing)
ADM_OUT = [(-24.1, -51.0), (-19.0, -62.6), (-8.5, -58.1), (-5.1, -65.8), (-13.2, -69.3), (-4.2, -89.7), (9.3, -83.8),
           (7.7, -80.2), (8.9, -79.6), (10.7, -78.8), (13.2, -84.4), (20.5, -81.3), (9.3, -55.8), (-1.0, -60.3),
           (-2.9, -56.0), (-1.7, -55.4), (-6.9, -43.5)]
ADM_IN = [(-4.0, -69.4), (5.9, -65.4), (9.6, -74.4), (-0.3, -78.5)]
# its own grid angle: fit edge directions
angs = []
for k in range(len(ADM_OUT)):
    (x1, y1), (x2, y2) = ADM_OUT[k], ADM_OUT[(k + 1) % len(ADM_OUT)]
    L = math.hypot(x2 - x1, y2 - y1)
    if L > 4:
        angs.append((math.degrees(math.atan2(y2 - y1, x2 - x1)) % 90, L))
angB = sum(a * L for a, L in angs) / sum(L for a, L in angs)
def to_frame(p, ang):
    x, y = p; a = math.radians(ang)
    return (x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a))
outB = [tuple(round(c, 1) for c in to_frame(p, angB)) for p in ADM_OUT]
inB = [tuple(round(c, 1) for c in to_frame(p, angB)) for p in ADM_IN]
def rectify(poly):
    out = [list(p) for p in poly]
    n = len(out)
    for k in range(n):
        a, b = out[k], out[(k + 1) % n]
        if abs(a[0] - b[0]) < abs(a[1] - b[1]):
            m = round((a[0] + b[0]) / 2, 1); a[0] = b[0] = m
        else:
            m = round((a[1] + b[1]) / 2, 1); a[1] = b[1] = m
    return [tuple(p) for p in out]
outB, inB = rectify(outB), rectify(inB)
uB = [p[0] for p in outB]; vB = [p[1] for p in outB]
MB = Mrotz(angB - ANG_MAIN)          # B frame -> project frame (project frame = main u,v)
bldB, SB = make_building("Administration building", "Administration building with the 'Stephanos Dragoumis' auditorium (function presumed)", {
    "00": ("00 - Ground floor", 0.0, "Offices, auditorium"), "01": ("01 - First floor", 3.6, "Offices"), "RF": ("RF - Roof", 7.2, "Roof"),
}, MB)
bldB.BuildingAddress = addr
iu, iv = [p[0] for p in inB], [p[1] for p in inB]
zonesB = [P.Z("ADM", "Administration", WING, 0.0, 7.2, [], long="Administration offices and auditorium (presumed)"),
          P.Z("CE", "Administration court", COURT, 0.0, 0.0, [(min(iu), max(iu), min(iv), max(iv))], long="Internal courtyard")]
CB_ = Ctx()
gu0, gv0 = math.floor(min(uB)) - 2, math.floor(min(vB)) - 2
CB_.zones, CB_.outline = zonesB, outB
CB_.grid = (gu0, gv0, int((max(uB) - gu0 + 2) / P.RES), int((max(vB) - gv0 + 2) / P.RES))
CB_.M, CB_.S, CB_.prefix, CB_.roofs, CB_.spaces, CB_.basement = MB, SB, "B", {}, {}, False
print("building B ... angle", round(angB, 2))
run_building(CB_)
# door first, then windows: windows are placed around it (v1 put the window first and the door landed on it)
best = max(((si, s) for si, s in enumerate(CB_.segs) if 0 in (s["minus"], s["plus"])), key=lambda t: t[1]["s1"] - t[1]["s0"])
add_opening(CB_, "ADM", "EXT", (best[1]["s0"] + best[1]["s1"]) / 2 + 2.5, w=2.0, h=2.8,
            door=("IfcDoor", "DOOR", "Administration entrance"), name="Administration entrance", sill=0.0)
print("  admin windows:", windows_on(CB_, {"ADM"}))
ffB = make("IfcSlab", "Administration - first floor slab", SB["01"],
           [prism(outB, 3.6 - SLAB, SLAB, [inB], outB[0])], MB @ Mtrans(outB[0][0], outB[0][1], 0), "marble", "FLOOR")

# zones / groups
import ifcopenshell.api.group
halls = [k for k in ("FOY", "H1", "H2", "H3", "H4", "H5", "H6")]
exh = API.root.create_entity(f, ifc_class="IfcZone", name="Exhibition halls (label 7 in the plan sheet)")
exh.LongName = "Tall top-lit exhibition halls, label 7 on sheet SX3"
API.group.assign_group(f, products=[CA.spaces[k] for k in halls], group=exh)
route = API.root.create_entity(f, ifc_class="IfcZone", name="Circulation (passages, long gallery, arcade)")
API.group.assign_group(f, products=[CA.spaces[k] for k in ("W1", "N1", "N2", "LNK1", "LNK2", "LNK3", "CORW", "ARC", "GATE") if k in CA.spaces], group=route)
hall_area = sum(P.area(o) + sum(P.area(h) for h in hs) for k in halls
                for o, hs in CA.polys[[i for i, z in enumerate(CA.zones) if z["id"] == k][0] + 1])
print(f"modelled hall (7) area: {hall_area:.1f} m2")

# ================================================================ batch assignments
for st, els in CONTAIN.items():
    API.spatial.assign_container(f, relating_structure=st, products=els)
for st, els in AGG.items():
    API.aggregate.assign_object(f, relating_object=st, products=els)
for key, els in ASSIGN.items():
    API.material.assign_material(f, products=els, material=MATS[key][0])

# ================================================================ properties / documentation
add_pset(bldA, "Pset_BuildingCommon", {"YearOfConstruction": "1993", "IsLandmarked": f.createIfcLogical(True), "NumberOfStoreys": 3,
                                       "ConstructionMethod": "In-situ RC frame with exposed concrete bands, solid handmade brick infill, stone plinth",
                                       "GrossPlannedArea": 11500.0})
add_pset(bldA, "MBC_History", {
    "Architect": "Kyriakos Krokos (1941-1998)",
    "Competition": "Panhellenic architectural competition 1977 - first prize",
    "Construction": "March 1989 - October 1993",
    "Opened": "11 September 1994",
    "Listing": "Declared a listed historic monument by the Ministry of Culture (2001)",
    "Awards": "Special distinction, Greek Institute of Architecture Awards 2000; Council of Europe Museum Prize 2005",
    "OfficialAreas": "Plot 15,439 m2; building footprint 5,371 m2; total 11,500 m2; permanent exhibition 2,727 m2",
})
add_pset(project, "MBC_ModelNotes", {
    "Status": "v2 - walls, rooms, gaps and basement traced from the published plan sheets SX2 (basement), SX3 (ground floor), SX4 (roof plan)",
    "LevelOfDevelopment": "LOD 200 (massing, envelope, rooms, route) with LOD 300 envelope articulation",
    "FootprintSource": "Ground-floor sheet SX3 (rooms as rectangles read at 6.9 px/m, +/-0.4 m), registered to the OSM footprint (relation 13080751, mean misfit 0.7 m); Administration building: OSM, newer than the sheets",
    "LayoutSource": "Plan sheets KROKOS-DHM-KTIRIA-SX2/SX3/SX4 and axonometric SX1 (Krokos publication); doors = gaps in the cut-wall line weight of SX3",
    "HeightSource": "No section supplied: all floors at +/-0.00, heights estimated from photographs and the axonometric (+/- 1.5 m); basement floor -4.8 [A]",
    "BasementAndOffices": "Storerooms, laboratories and offices are massing only - internal layout unknown",
    "Generator": "IfcOpenShell API scripts, assembled and saved with Bonsai (Blender)",
})

# georeferencing (Greek Grid EPSG:2100)
try:
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:2100", always_xy=True)
    E0, N0 = tr.transform(LON0, LAT0)
    ky, kx = 111046.6, 84622.9
    a = math.radians(ANG_MAIN)
    E1, N1 = tr.transform(LON0 + 100 * math.cos(a) / kx, LAT0 + 100 * math.sin(a) / ky)
    gx, gy = (E1 - E0) / 100.0, (N1 - N0) / 100.0
    nrm = math.hypot(gx, gy)
    API.georeference.add_georeferencing(f)
    API.georeference.edit_georeferencing(f, projected_crs={"Name": "EPSG:2100", "Description": "GGRS87 / Greek Grid",
                                                           "GeodeticDatum": "GGRS87", "VerticalDatum": "Hellenic (approx.)"},
                                         coordinate_operation={"Eastings": E0, "Northings": N0, "OrthogonalHeight": SITE_ELEV,
                                                               "XAxisAbscissa": gx / nrm, "XAxisOrdinate": gy / nrm, "Scale": 1.0})
    API.georeference.edit_true_north(f, true_north=[math.sin(a), math.cos(a)])
    print(f"georef: E={E0:.2f} N={N0:.2f} xaxis=({gx / nrm:.5f},{gy / nrm:.5f}) grid rot={math.degrees(math.atan2(gy, gx)):.3f}")
except Exception as ex:
    print("georef failed:", ex)

f.write(OUT)
print("wrote", OUT, "products:", len(f.by_type("IfcProduct")))
for k in ["IfcWall", "IfcBeam", "IfcColumn", "IfcSlab", "IfcSpace", "IfcWindow", "IfcDoor", "IfcOpeningElement",
          "IfcShadingDevice", "IfcCurtainWall", "IfcRamp", "IfcStair", "IfcRailing"]:
    print(f"  {k:20s} {len(f.by_type(k))}")
