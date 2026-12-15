"""Drive-time accessibility from tourist centres and tourists vs. gastro supply (prompt 6).

Run with the QGIS Python (OSGeo4W shell or python-qgis-ltr.bat):
    python scripts\\06_accessibility.py

Inputs
  data/processed/gastro_map.gpkg     osm_roads, osm_settlements, places, origin_zones,
                                     municipalities, country_land
  data/processed/dem_32634.tif       grade of every road piece
  data/raw/osm/montenegro-latest.osm.pbf   Kamenari-Lepetane ferry
  data/processed/monstat_nights_2025.csv   Monstat release 27/2026 (preliminary 2025)

Outputs
  gastro_map.gpkg: road_speeds (OSM ways with modelled speed and time), tourism_centers,
                   isochrones (30/60/90 min per centre), municipal_tourism
  data/processed/places_travel_times.csv   minutes from every centre to every place
  data/processed/accessibility_by_center.csv
  data/processed/tourism_vs_supply.csv

Speed model
  Base speed by OSM class (km/h): motorway 100, trunk 80, primary 70, secondary 60,
  tertiary 50, unclassified 40, residential 30, living_street 20, track 15;
  *_link roads are slower than their parent class.
  Every road segment is then slowed by
    curvature  f = 1 / (1 + C / 600), C = turning in degrees per km within +-250 m
               (straight road ~50 deg/km -> 0.92; winding coast ~150 -> 0.80;
                Kotor serpentine ~800+ -> 0.43)
    grade      f = 1 - min(3 * (g - 0.05), 0.25) when the grade g over 300 m is above 5 %
  Motorways and trunk roads skip the curvature factor. Speeds never drop below 10 km/h.
  The ferry Kamenari-Lepetane costs 15 min (5 min crossing + 10 min average wait).
  No one-way streets, traffic or summer congestion: times are free-flow estimates.
"""

import csv
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
from osgeo import gdal, ogr, osr
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

ogr.UseExceptions()
gdal.UseExceptions()

ROOT = Path(r"C:/Users/User/OneDrive/QGIS_projekti/gastro_map_montenegro")
PROC = ROOT / "data/processed"
GPKG = str(PROC / "gastro_map.gpkg")
PBF = str(ROOT / "data/raw/osm/montenegro-latest.osm.pbf")
DEM = str(PROC / "dem_32634.tif")

SRS = osr.SpatialReference(); SRS.ImportFromEPSG(32634)
WGS = osr.SpatialReference(); WGS.ImportFromEPSG(4326); WGS.SetAxisMappingStrategy(0)
TO_UTM = osr.CoordinateTransformation(WGS, SRS)

BASE_SPEED = {
    "motorway": 100, "motorway_link": 60, "trunk": 80, "trunk_link": 50,
    "primary": 70, "primary_link": 50, "secondary": 60, "secondary_link": 40,
    "tertiary": 50, "tertiary_link": 40, "unclassified": 40, "residential": 30,
    "living_street": 20, "track": 15,
}
NO_CURVE = {"motorway", "motorway_link", "trunk", "trunk_link"}
CURVE_K = 600.0          # deg/km at which speed halves
MIN_TURN = 3.0           # deg; smaller vertex angles are digitising noise
WIN_CURVE = 250.0        # m each side
WIN_GRADE = 150.0        # m each side
MIN_SPEED = 10.0
FERRY_MIN = 15.0
ACCESS_KMH = 20.0        # place -> nearest network node (places sit on village centres)
GRID = 100.0             # isochrone raster cell (m)
GRID_SNAP = 750.0        # cells farther than this from any road stay empty
GRID_KMH = 10.0          # off-network speed for the isochrone surface
BANDS = (30, 60, 90)

CENTERS = [  # (name, settlement name in osm_settlements, municipality)
    ("Budva", "Budva", "Budva"), ("Kotor", "Kotor", "Kotor"),
    ("Herceg Novi", "Herceg Novi", "Herceg Novi"), ("Bar", "Bar", "Bar"),
    ("Podgorica", "Podgorica", "Podgorica"), ("Žabljak", "Žabljak", "Žabljak"),
    ("Kolašin", "Kolašin", "Kolašin"),
]
CHECK_PAIRS = [("Budva", "Njeguši"), ("Budva", "Cetinje"), ("Budva", "Kotor"),
               ("Kotor", "Njeguši"), ("Podgorica", "Kolašin"), ("Kolašin", "Žabljak"),
               ("Podgorica", "Žabljak"), ("Herceg Novi", "Kotor"), ("Bar", "Podgorica"),
               ("Budva", "Podgorica"), ("Bar", "Virpazar"), ("Herceg Novi", "Budva"),
               ("Podgorica", "Pljevlja"), ("Kolašin", "Pljevlja")]
PRODUCER_TYPES = {"winery", "farm", "market", "shop"}
VERIFIED = {"multi_source", "official_source"}


# --------------------------------------------------------------------------------------
def load_dem():
    ds = gdal.Open(DEM)
    arr = ds.GetRasterBand(1).ReadAsArray().astype("float32")
    gt = ds.GetGeoTransform()
    nd = ds.GetRasterBand(1).GetNoDataValue()
    if nd is not None:
        arr[arr == nd] = np.nan

    def sample(x, y):
        c = ((x - gt[0]) / gt[1]).astype(int)
        r = ((y - gt[3]) / gt[5]).astype(int)
        ok = (r >= 0) & (r < arr.shape[0]) & (c >= 0) & (c < arr.shape[1])
        out = np.full(len(x), np.nan, dtype="float32")
        out[ok] = arr[r[ok], c[ok]]
        return out
    return sample


def way_speeds(xy, hw, dem_sample):
    """Per-segment speed (km/h) for one way given its vertices (n x 2)."""
    seg = np.diff(xy, axis=0)
    seg_len = np.hypot(seg[:, 0], seg[:, 1])
    s = np.concatenate([[0.0], np.cumsum(seg_len)])
    total = s[-1]
    mid = (s[:-1] + s[1:]) / 2
    base = BASE_SPEED[hw]

    # curvature: cumulative turning at vertices
    if hw in NO_CURVE or len(xy) < 3:
        f_curve = np.ones(len(seg_len))
        curv = np.zeros(len(seg_len))
    else:
        ang = np.arctan2(seg[:, 1], seg[:, 0])
        turn = np.degrees(np.abs((np.diff(ang) + np.pi) % (2 * np.pi) - np.pi))
        turn[turn < MIN_TURN] = 0.0
        T = np.concatenate([[0.0], np.cumsum(turn)])        # at vertices 1..n-2
        sT = s[1:-1]
        a = np.clip(mid - WIN_CURVE, 0, total)
        b = np.clip(mid + WIN_CURVE, 0, total)
        Ta = np.interp(a, np.concatenate([[0.0], sT]), T, left=0.0)
        Tb = np.interp(b, np.concatenate([[0.0], sT]), T)
        span = np.maximum(b - a, 150.0)
        curv = (Tb - Ta) / span * 1000.0                      # deg / km
        f_curve = 1.0 / (1.0 + curv / CURVE_K)

    # grade
    h = dem_sample(xy[:, 0], xy[:, 1])
    if np.isnan(h).all():
        grade = np.zeros(len(seg_len))
    else:
        h = np.where(np.isnan(h), np.nanmean(h), h)
        a = np.clip(mid - WIN_GRADE, 0, total)
        b = np.clip(mid + WIN_GRADE, 0, total)
        span = np.maximum(b - a, 60.0)
        grade = np.abs(np.interp(b, s, h) - np.interp(a, s, h)) / span
    f_grade = 1.0 - np.minimum(3.0 * np.maximum(grade - 0.05, 0.0), 0.25)

    speed = np.maximum(base * f_curve * f_grade, MIN_SPEED)
    return seg_len, speed, curv, grade


def build_network(dem_sample):
    ds = ogr.Open(GPKG)
    lyr = ds.GetLayerByName("osm_roads")
    node_id = {}
    coords = []
    eu, ev, ew = [], [], []
    ways = []
    for f in lyr:
        hw = f.GetField("highway")
        if hw not in BASE_SPEED:
            continue
        g = f.GetGeometryRef()
        if g is None:
            continue
        geoms = [g.GetGeometryRef(i) for i in range(g.GetGeometryCount())] if g.GetGeometryCount() else [g]
        for gg in geoms:
            pts = np.array(gg.GetPoints())[:, :2]
            if len(pts) < 2:
                continue
            seg_len, speed, curv, grade = way_speeds(pts, hw, dem_sample)
            minutes = seg_len / 1000.0 / speed * 60.0
            ids = []
            for x, y in pts:
                k = (round(x, 1), round(y, 1))
                i = node_id.get(k)
                if i is None:
                    i = len(coords); node_id[k] = i; coords.append(k)
                ids.append(i)
            for j in range(len(ids) - 1):
                if ids[j] != ids[j + 1]:
                    eu.append(ids[j]); ev.append(ids[j + 1]); ew.append(max(minutes[j], 1e-4))
            L = seg_len.sum()
            ways.append(dict(geom=gg.Clone(), osm_id=f.GetField("osm_id"), name=f.GetField("name"),
                             highway=hw, road_class=f.GetField("road_class"),
                             length_m=L, time_min=minutes.sum(),
                             speed_kmh=L / 1000 / (minutes.sum() / 60) if minutes.sum() else 0,
                             base_kmh=BASE_SPEED[hw],
                             curv_deg_km=float(np.average(curv, weights=seg_len)) if L else 0,
                             grade_pct=float(np.average(grade, weights=seg_len) * 100) if L else 0))
    coords = np.array(coords)
    return coords, eu, ev, ew, ways


def add_ferry(coords, eu, ev, ew):
    tree = cKDTree(coords)
    src = ogr.Open(PBF)
    lyr = src.GetLayerByName("lines")
    lyr.SetAttributeFilter("name LIKE 'Trajekt Kamenari%'")
    n = 0
    for f in lyr:
        g = f.GetGeometryRef()
        ends = []
        for p in (g.GetPoint(0), g.GetPoint(g.GetPointCount() - 1)):
            x, y, _ = TO_UTM.TransformPoint(p[0], p[1])
            d, i = tree.query((x, y))
            if d < 400:
                ends.append(i)
        if len(ends) == 2 and ends[0] != ends[1]:
            eu.append(ends[0]); ev.append(ends[1]); ew.append(FERRY_MIN); n += 1
    return n


def read_points(layer, name_field, where=None):
    ds = ogr.Open(GPKG)
    lyr = ds.GetLayerByName(layer)
    if where:
        lyr.SetAttributeFilter(where)
    out = []
    for f in lyr:
        g = f.GetGeometryRef()
        out.append((f, g.GetX(), g.GetY()))
    return ds, out


def settlement_xy(name):
    ds = ogr.Open(GPKG)
    lyr = ds.GetLayerByName("osm_settlements")
    lyr.SetAttributeFilter(f"name = '{name}'")
    rank = {"city": 0, "town": 1, "village": 2, "hamlet": 3}
    best = None
    for f in lyr:
        r = rank.get(f.GetField("place"), 9)
        if best is None or r < best[0]:
            g = f.GetGeometryRef(); best = (r, g.GetX(), g.GetY())
    return best[1:] if best else None


def write_layer(name, geom_type, fields, rows):
    ds = ogr.Open(GPKG, 1)
    if ds.GetLayerByName(name) is not None:
        ds.DeleteLayer(name)
    lyr = ds.CreateLayer(name, SRS, geom_type, options=["GEOMETRY_NAME=geom", "FID=fid"])
    for fname, ftype in fields:
        lyr.CreateField(ogr.FieldDefn(fname, ftype))
    lyr.StartTransaction()
    for geom, attrs in rows:
        f = ogr.Feature(lyr.GetLayerDefn())
        for k, v in attrs.items():
            if v is not None:
                f.SetField(k, v)
        if geom is not None:
            f.SetGeometry(geom)
        lyr.CreateFeature(f)
    lyr.CommitTransaction()
    ds = None


# --------------------------------------------------------------------------------------
def main():
    dem_sample = load_dem()
    print("network ...")
    coords, eu, ev, ew, ways = build_network(dem_sample)
    nf = add_ferry(coords, eu, ev, ew)
    n = len(coords)
    G = coo_matrix((ew, (eu, ev)), shape=(n, n)).tocsr()
    ncomp, lab = connected_components(G, directed=False)
    main_lab = np.bincount(lab).argmax()
    main_nodes = np.where(lab == main_lab)[0]
    print(f"  {n} nodes, {len(ew)} edges, ferry edges {nf}, main component {len(main_nodes)}")
    tree = cKDTree(coords[main_nodes])

    def snap(x, y):
        d, i = tree.query((x, y))
        return main_nodes[i], d

    # centres
    centers = []
    for cname, sname, muni in CENTERS:
        x, y = settlement_xy(sname)
        node, d = snap(x, y)
        centers.append(dict(name=cname, muni=muni, x=x, y=y, node=node, snap=d))
    T = dijkstra(G, directed=False, indices=[c["node"] for c in centers], limit=240)

    def time_to(ci, x, y):
        node, d = snap(x, y)
        return T[ci, node] + d / 1000 / ACCESS_KMH * 60, d

    # sanity pairs
    print("check pairs (min):")
    names = {c["name"]: i for i, c in enumerate(centers)}
    checks = []
    for a, b in CHECK_PAIRS:
        if a not in names:
            continue
        xy = settlement_xy(b)
        t, _ = time_to(names[a], *xy)
        checks.append((a, b, t)); print(f"  {a} -> {b}: {t:.0f}")
    with open(PROC / "accessibility_checks.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(["from", "to", "model_min"])
        for a, b, t in checks:
            w.writerow([a, b, round(t)])

    # places
    _, places = read_points("places", "name")
    protected = set()
    zds = ogr.Open(GPKG)
    zl = zds.GetLayerByName("origin_zones")
    zones = []
    for f in zl:
        protected.add(f.GetField("product_id"))
        zones.append((f.GetField("product_id"), f.GetField("name_me"), f.GetGeometryRef().Clone()))
    place_rows = []
    for f, x, y in places:
        rec = dict(place_id=f.GetField("place_id"), name=f.GetField("name"), type=f.GetField("type"),
                   municipality=f.GetField("municipality"), region=f.GetField("region"),
                   verification=f.GetField("verification"),
                   products=[p.strip() for p in (f.GetField("products") or "").split(";") if p.strip()],
                   x=x, y=y)
        for ci, c in enumerate(centers):
            t, d = time_to(ci, x, y)
            rec[c["name"]] = t
        rec["snap_m"] = d
        place_rows.append(rec)
    with open(PROC / "places_travel_times.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["place_id", "name", "type", "municipality", "verification", "snap_m"]
                   + [f"min_{c['name']}" for c in centers])
        for r in place_rows:
            w.writerow([r["place_id"], r["name"], r["type"], r["municipality"], r["verification"],
                        round(r["snap_m"])] + [round(r[c["name"]]) if np.isfinite(r[c["name"]]) else ""
                                               for c in centers])

    # isochrone surface
    print("isochrones ...")
    lds = ogr.Open(GPKG)
    land = lds.GetLayerByName("country_land")
    xmin, xmax, ymin, ymax = land.GetExtent()
    xmin, ymin = math.floor(xmin / GRID) * GRID, math.floor(ymin / GRID) * GRID
    nx = int(math.ceil((xmax - xmin) / GRID)); ny = int(math.ceil((ymax - ymin) / GRID))
    drv = gdal.GetDriverByName("MEM")
    mask_ds = drv.Create("", nx, ny, 1, gdal.GDT_Byte)
    gt = (xmin, GRID, 0, ymin + ny * GRID, 0, -GRID)
    mask_ds.SetGeoTransform(gt); mask_ds.SetProjection(SRS.ExportToWkt())
    gdal.RasterizeLayer(mask_ds, [1], land, burn_values=[1])
    mask = mask_ds.GetRasterBand(1).ReadAsArray().astype(bool)
    rr, cc = np.nonzero(mask)
    cx = gt[0] + (cc + 0.5) * GRID; cy = gt[3] - (rr + 0.5) * GRID
    full_tree = cKDTree(coords)
    dist, idx = full_tree.query(np.column_stack([cx, cy]), k=8, distance_upper_bound=GRID_SNAP)
    valid = np.isfinite(dist)
    idx_safe = np.where(valid, idx, 0)
    walk = dist / 1000 / GRID_KMH * 60

    iso_rows = []
    zone_reach = {}
    for ci, c in enumerate(centers):
        tt = T[ci][idx_safe] + walk
        tt[~valid] = np.inf
        cell_t = tt.min(axis=1)
        grid = np.full((ny, nx), 255, dtype="uint8")
        for band in sorted(BANDS, reverse=True):
            sel = cell_t <= band
            grid[rr[sel], cc[sel]] = band
        for band in BANDS:
            b_ds = drv.Create("", nx, ny, 1, gdal.GDT_Byte)
            b_ds.SetGeoTransform(gt); b_ds.SetProjection(SRS.ExportToWkt())
            b_ds.GetRasterBand(1).WriteArray((grid <= band).astype("uint8"))
            b_ds.GetRasterBand(1).SetNoDataValue(0)
            vds = ogr.GetDriverByName("Memory").CreateDataSource("")
            vl = vds.CreateLayer("p", SRS, ogr.wkbPolygon)
            vl.CreateField(ogr.FieldDefn("v", ogr.OFTInteger))
            gdal.Polygonize(b_ds.GetRasterBand(1), b_ds.GetRasterBand(1), vl, 0)
            mp = ogr.Geometry(ogr.wkbMultiPolygon)
            for pf in vl:
                pg = pf.GetGeometryRef()
                if pg.GetArea() < 0.5e6:          # drop specks < 0.5 km2
                    continue
                clean = ogr.Geometry(ogr.wkbPolygon)
                clean.AddGeometry(pg.GetGeometryRef(0))
                for k in range(1, pg.GetGeometryCount()):
                    ring = pg.GetGeometryRef(k)
                    hole = ogr.Geometry(ogr.wkbPolygon); hole.AddGeometry(ring)
                    if hole.GetArea() >= 1e6:     # keep holes >= 1 km2
                        clean.AddGeometry(ring)
                mp.AddGeometry(clean)
            geom = mp.SimplifyPreserveTopology(GRID * 0.7).MakeValid()
            if geom.GetGeometryType() != ogr.wkbMultiPolygon:
                geom = ogr.ForceToMultiPolygon(geom)
            for pid, pname, zg in zones:
                inter = zg.Intersection(geom)
                a = inter.GetArea() if inter is not None else 0
                zone_reach[(c["name"], band, pid)] = a >= 0.5e6 or (a > 0 and a >= 0.5 * zg.GetArea())
            iso_rows.append((geom, dict(center=c["name"], minutes=band,
                                        area_km2=round(geom.GetArea() / 1e6, 1))))
    write_layer("isochrones", ogr.wkbMultiPolygon,
                [("center", ogr.OFTString), ("minutes", ogr.OFTInteger), ("area_km2", ogr.OFTReal)],
                iso_rows)

    # municipalities: nights and supply
    nights = {}
    with open(PROC / "monstat_nights_2025.csv", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            nights[r["municipality"]] = int(r["nights_total"])
    mds = ogr.Open(GPKG)
    ml = mds.GetLayerByName("municipalities")
    munis = [(f.GetField("name_me"), f.GetGeometryRef().Clone()) for f in ml]

    def muni_of(x, y):
        p = ogr.Geometry(ogr.wkbPoint); p.AddPoint_2D(x, y)
        for nm, g in munis:
            if g.Contains(p):
                return nm
        return None
    for r in place_rows:
        r["muni_geo"] = muni_of(r["x"], r["y"]) or r["municipality"]

    # accessibility table per centre
    acc = []
    for ci, c in enumerate(centers):
        row = dict(center=c["name"], nights_2025=nights.get(c["muni"]))
        for band in (30, 60, 90):
            pr = [r for r in place_rows if r[c["name"]] <= band]
            row[f"places_{band}"] = len(pr)
            row[f"producers_{band}"] = sum(r["type"] in PRODUCER_TYPES for r in pr)
            row[f"wineries_{band}"] = sum(r["type"] == "winery" for r in pr)
            row[f"farms_{band}"] = sum(r["type"] == "farm" for r in pr)
            row[f"verified_{band}"] = sum(r["verification"] in VERIFIED for r in pr)
            row[f"protected_zones_{band}"] = sum(zone_reach[(c["name"], band, pid)] for pid, _, _ in zones)
            row[f"protected_at_places_{band}"] = len({p for r in pr for p in r["products"] if p in protected})
        row["local_places"] = sum(r["muni_geo"] == c["muni"] for r in place_rows)
        row["nights_per_place_60"] = round(row["nights_2025"] / row["places_60"]) if row["places_60"] else None
        row["nights_per_verified_60"] = round(row["nights_2025"] / row["verified_60"]) if row["verified_60"] else None
        acc.append(row)
    keys = list(acc[0].keys())
    with open(PROC / "accessibility_by_center.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(acc)

    # tourists vs supply by municipality
    tot_n = sum(nights.values())
    tot_p = len(place_rows)
    tot_v = sum(r["verification"] in VERIFIED for r in place_rows)
    mrows = []
    for nm, g in munis:
        pr = [r for r in place_rows if r["muni_geo"] == nm]
        nn = nights.get(nm)
        v = sum(r["verification"] in VERIFIED for r in pr)
        prod = sum(r["type"] in PRODUCER_TYPES for r in pr)
        m = dict(municipality=nm, nights_2025=nn, places=len(pr), verified=v, producers=prod,
                 wineries=sum(r["type"] == "winery" for r in pr),
                 farms=sum(r["type"] == "farm" for r in pr),
                 restaurants=sum(r["type"] == "restaurant" for r in pr),
                 nights_share=round(nn / tot_n * 100, 2) if nn is not None else None,
                 places_share=round(len(pr) / tot_p * 100, 2),
                 verified_share=round(v / tot_v * 100, 2),
                 nights_per_place=round(nn / len(pr)) if nn and pr else None,
                 nights_per_verified=round(nn / v) if nn and v else None)
        # gap: share of tourists minus share of verified supply (percentage points)
        m["gap_pp"] = round(m["nights_share"] - m["verified_share"], 2) if nn is not None else None
        mrows.append((g, m))
    mrows.sort(key=lambda t: -(t[1]["gap_pp"] or -999))
    fields = [("municipality", ogr.OFTString), ("nights_2025", ogr.OFTInteger64),
              ("places", ogr.OFTInteger), ("verified", ogr.OFTInteger), ("producers", ogr.OFTInteger),
              ("wineries", ogr.OFTInteger), ("farms", ogr.OFTInteger), ("restaurants", ogr.OFTInteger),
              ("nights_share", ogr.OFTReal), ("places_share", ogr.OFTReal),
              ("verified_share", ogr.OFTReal), ("nights_per_place", ogr.OFTInteger64),
              ("nights_per_verified", ogr.OFTInteger64), ("gap_pp", ogr.OFTReal)]
    write_layer("municipal_tourism", ogr.wkbMultiPolygon, fields,
                [(ogr.ForceToMultiPolygon(g), m) for g, m in mrows])
    with open(PROC / "tourism_vs_supply.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, [f for f, _ in fields]); w.writeheader(); w.writerows(m for _, m in mrows)

    # centres and road speeds
    crow = []
    for c in centers:
        p = ogr.Geometry(ogr.wkbPoint); p.AddPoint_2D(c["x"], c["y"])
        crow.append((p, dict(name=c["name"], municipality=c["muni"], nights_2025=nights.get(c["muni"]),
                             snap_m=round(c["snap"], 1))))
    write_layer("tourism_centers", ogr.wkbPoint,
                [("name", ogr.OFTString), ("municipality", ogr.OFTString),
                 ("nights_2025", ogr.OFTInteger64), ("snap_m", ogr.OFTReal)], crow)
    write_layer("road_speeds", ogr.wkbLineString,
                [("osm_id", ogr.OFTString), ("name", ogr.OFTString), ("highway", ogr.OFTString),
                 ("road_class", ogr.OFTInteger), ("length_m", ogr.OFTReal), ("time_min", ogr.OFTReal),
                 ("speed_kmh", ogr.OFTReal), ("base_kmh", ogr.OFTInteger),
                 ("curv_deg_km", ogr.OFTReal), ("grade_pct", ogr.OFTReal)],
                [(w.pop("geom"), {k: (round(v, 2) if isinstance(v, float) else v) for k, v in w.items()})
                 for w in ways])

    print("\naccessibility_by_center:")
    for r in acc:
        print(" ", r)
    print("\ntourism_vs_supply (top gaps):")
    for _, m in mrows[:8]:
        print(" ", m)


if __name__ == "__main__":
    main()
