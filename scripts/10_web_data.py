"""Prompt 10: data for the web app (docs/data), EPSG:4326, simplified.

Run with the QGIS Python (needs GDAL, numpy, scipy):
    & "C:\\Program Files\\QGIS 3.44.15\\bin\\python-qgis-ltr.bat" scripts\\10_web_data.py

Writes
  docs/data/places.geojson        384 places, only the fields the app shows
  docs/data/routes.geojson        5 day routes (lines, simplified 25 m) with their stops
  docs/data/regions.geojson       5 food regions (simplified 150 m)
  docs/data/origin_zones.geojson  22 origin zones of protected products (simplified 150 m)
  docs/data/products.json         64 products with short descriptions in our own words
  docs/data/calendar.json         seasonal work and festivals by month (from prompt 5)
  docs/data/day_plans.json        "Plan a day": per start town, half day and full day

Day plans: a full day from a town where one of the 5 routes starts uses that route.
Otherwise the plan is built on the same road network as prompt 7 (06_accessibility.py):
nearby places with a confirmed source (multi_source or official_source), at most one
restaurant, varied types, cheapest insertion, then the fastest order of all permutations.
"""
import csv
import importlib.util
import itertools
import json
from pathlib import Path

import numpy as np
from osgeo import ogr, osr
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "docs" / "data"


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, HERE / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


acc = load("acc", "06_accessibility.py")
cal = load("cal", "05_calendar.py")
blurbs = load("blurbs", "product_blurbs.py").BLURBS
GPKG = acc.GPKG

src = osr.SpatialReference(); src.ImportFromEPSG(32634)
dst = osr.SpatialReference(); dst.ImportFromEPSG(4326)
dst.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
TO_WGS = osr.CoordinateTransformation(src, dst)


def rnd(c, nd=5):
    if isinstance(c, (list, tuple)):
        return [rnd(v, nd) for v in c]
    return round(c, nd)


def geom_json(g, tol=0.0):
    g = g.Clone()
    if tol:
        g = g.SimplifyPreserveTopology(tol)
    g.Transform(TO_WGS)
    j = json.loads(g.ExportToJson())
    j["coordinates"] = rnd(j["coordinates"])
    return j


def write(name, obj):
    p = OUT / name
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, separators=(",", ":"))
    return p.stat().st_size


def fc(features):
    return {"type": "FeatureCollection", "features": features}


def split(s):
    return [v.strip() for v in (s or "").split(";") if v.strip()]


# ----------------------------------------------------------------------- products
TASTE = {  # product category -> filter group of the app
    "wine": "wine", "spirits": "rakija", "cheese": "cheese", "cured_meat": "cured_meat",
    "honey": "honey", "olive_oil": "olive_oil", "fish_seafood": "fish", "dish": "dishes",
    "bakery": "sweets", "other": "dishes",
}
products = []
with open(ROOT / "data" / "processed" / "products.csv", encoding="utf-8-sig") as fh:
    for r in csv.DictReader(fh):
        me, en = blurbs[r["product_id"]]
        products.append(dict(
            id=r["product_id"], name_me=r["name_me"], name_en=r["name_en"], category=r["category"],
            taste=TASTE[r["category"]], regions=split(r["region"]),
            protection="" if r["protection_status"] == "none" else r["protection_status"],
            months=[int(m) for m in split(r["season_months"])], text_me=me, text_en=en,
            atlas_page=int(r["atlas_page"]) if r["atlas_page"].strip().isdigit() else None))
PROD = {p["id"]: p for p in products}

# ----------------------------------------------------------------------- places
ds = ogr.Open(str(GPKG))
TYPE_TASTE = {"winery": ["wine"]}
places, place_xy = [], {}
for f in ds.GetLayerByName("places"):
    g = f.GetGeometryRef()
    pid = f.GetField("place_id")
    place_xy[pid] = (g.GetX(), g.GetY())
    prods = split(f.GetField("products"))
    tastes = sorted(set(TYPE_TASTE.get(f.GetField("type"), []) + [PROD[p]["taste"] for p in prods if p in PROD]))
    offer = [o.replace("_", " ") for o in split(f.GetField("offer"))]
    props = dict(
        id=pid, name=f.GetField("name"), name_en=f.GetField("name_en") or "", type=f.GetField("type"),
        products=prods, basis=f.GetField("products_basis"), tastes=tastes, offer=offer,
        address=f.GetField("address") or "", settlement=f.GetField("settlement") or "",
        municipality=f.GetField("municipality") or "", region=f.GetField("region") or "",
        hours=f.GetField("opening_hours") or "", season=f.GetField("season") or "",
        phone=f.GetField("phone") or "", website=f.GetField("website") or "",
        tasting=f.GetField("tasting") == "yes", verification=f.GetField("verification"),
        checked=f.GetField("verified_date") or "", source=f.GetField("source") or "",
        source_url=f.GetField("source_url") or "",
        approx=f.GetField("geocode_method") == "settlement")
    props = {k: v for k, v in props.items() if v not in ("", [], False, None) or k in ("id", "name", "type")}
    places.append({"type": "Feature", "geometry": geom_json(g), "properties": props})

# places owners submitted through the form (scripts/update_places.py), status pending until checked
places = load("update_places", "update_places.py").merge_into_places(places)

# ----------------------------------------------------------------------- regions, zones
regions = []
for f in ds.GetLayerByName("gastro_regions"):
    regions.append({"type": "Feature", "geometry": geom_json(f.GetGeometryRef(), 150),
                    "properties": dict(id=f.GetField("region_id"), name_me=f.GetField("name_me"),
                                       name_en=f.GetField("name_en"))})
zones = []
for f in ds.GetLayerByName("origin_zones"):
    pid = f.GetField("product_id")
    zones.append({"type": "Feature", "geometry": geom_json(f.GetGeometryRef(), 150),
                  "properties": dict(product=pid, name_me=f.GetField("name_me"),
                                     name_en=PROD[pid]["name_en"] if pid in PROD else "",
                                     protection=f.GetField("protection_status"),
                                     confidence=f.GetField("confidence"))})

# ----------------------------------------------------------------------- routes
stops_by_route = {}
for f in ds.GetLayerByName("route_stops"):
    g = f.GetGeometryRef()
    lon_lat = rnd(geom_json(g)["coordinates"])
    stops_by_route.setdefault(f.GetField("route_no"), []).append(dict(
        seq=f.GetField("seq"), kind=f.GetField("stop_kind"), place=f.GetField("place_id") or "",
        name=f.GetField("name"), drive_min=f.GetField("drive_from_prev_min"),
        taste_me=f.GetField("taste_me"), taste_en=f.GetField("taste_en"),
        check=bool(f.GetField("check")), lonlat=lon_lat))
routes = []
for f in ds.GetLayerByName("routes"):
    no = f.GetField("route_no")
    routes.append({"type": "Feature", "geometry": geom_json(f.GetGeometryRef(), 25), "properties": dict(
        no=no, name_me=f.GetField("name_me"), name_en=f.GetField("name_en"), start=f.GetField("start"),
        drive_min=f.GetField("drive_min"), visit_min=f.GetField("visit_min"), total_h=f.GetField("total_h"),
        km=f.GetField("length_km"), months_me=f.GetField("best_months_me"),
        months_en=f.GetField("best_months_en"),
        stops=sorted(stops_by_route[no], key=lambda s: s["seq"]))})

# ----------------------------------------------------------------------- calendar
calendar = dict(
    activities=[dict(id=a[0], name_me=a[1], name_en=cal.ACTIVITY_EN.get(a[1], a[1]), main=a[2], edge=a[3],
                     products=a[4], source_url=a[6]) for a in cal.ACTIVITIES],
    festivals=[dict(id=f[0], name=f[1], place=f[2].split(" (")[0], months=f[4], date=f[5],
                    url=f[8] or f[9]) for f in cal.FESTIVALS])

# ----------------------------------------------------------------------- day plans
STARTS = ["Budva", "Kotor", "Tivat", "Herceg Novi", "Bar", "Ulcinj", "Cetinje", "Podgorica",
          "Nikšić", "Kolašin", "Žabljak"]
MODES = {"half": dict(limit=270, stops=3, reach=75), "full": dict(limit=540, stops=5, reach=120)}
CONFIRMED = ("multi_source", "official_source")
POOL_TYPES = ("winery", "farm", "market", "shop", "restaurant")

print("network ...")
coords, eu, ev, ew, _ = acc.build_network(acc.load_dem())
acc.add_ferry(coords, eu, ev, ew)
n = len(coords)
G = coo_matrix((ew, (eu, ev)), shape=(n, n)).tocsr()
_, lab = connected_components(G, directed=False)
main_nodes = np.where(lab == np.bincount(lab).argmax())[0]
tree = cKDTree(coords[main_nodes])


def snap(x, y):
    d, i = tree.query((x, y))
    return int(main_nodes[i]), d / 1000 / acc.ACCESS_KMH * 60


pool = [p["properties"] for p in places
        if p["properties"]["type"] in POOL_TYPES and p["properties"]["verification"] in CONFIRMED]
OSM_NAME = {"Ulcinj": "Ulcinj - Ulqin"}
pts = [dict(kind="start", name=s, xy=acc.settlement_xy(OSM_NAME.get(s, s))) for s in STARTS]
pts += [dict(kind=p["type"], name=p["name"], id=p["id"], xy=place_xy[p["id"]]) for p in pool]
for p in pts:
    p["node"], p["acc"] = snap(*p["xy"])
src_nodes = [p["node"] for p in pts]
T, P = dijkstra(G, directed=False, indices=src_nodes, return_predecessors=True, limit=300)
NODE_T = T[:, src_nodes] + np.array([p["acc"] for p in pts])[:, None] + np.array([p["acc"] for p in pts])[None, :]


def tour_time(order):
    return sum(NODE_T[a, b] for a, b in zip(order, order[1:]))


VISIT_MIN = {"winery": 75, "farm": 60, "restaurant": 75, "market": 40, "shop": 30}  # as in 07_routes.py


def visit(i):
    return VISIT_MIN.get(pts[i]["kind"], 45)


def path_line(order):
    line = []
    for a, b in zip(order, order[1:]):
        seg, cur = [], pts[b]["node"]
        while cur != pts[a]["node"] and cur >= 0:
            seg.append(cur); cur = P[a, cur]
        seg.append(pts[a]["node"]); seg.reverse()
        line += [tuple(coords[k]) for k in seg]
    g = ogr.Geometry(ogr.wkbLineString)
    for x, y in line:
        g.AddPoint_2D(float(x), float(y))
    return geom_json(g, 25)


def best_order(s, chosen):
    best = None
    for perm in itertools.permutations(chosen):
        order = [s] + list(perm) + [s]
        t = tour_time(order)
        if best is None or t < best[0]:
            best = (t, order)
    return best


def build_plan(s, mode):
    m = MODES[mode]
    cands = [i for i in range(len(STARTS), len(pts)) if NODE_T[s, i] <= m["reach"]]
    chosen = []
    while len(chosen) < m["stops"]:
        best = None
        for c in cands:
            if c in chosen:
                continue
            kinds = [pts[i]["kind"] for i in chosen]
            if pts[c]["kind"] == "restaurant" and "restaurant" in kinds:
                continue
            t, order = best_order(s, chosen + [c]) if len(chosen) < 4 else \
                (tour_time([s] + chosen + [c, s]), [s] + chosen + [c, s])
            total = t + sum(visit(i) for i in chosen + [c])
            if total > m["limit"]:
                continue
            score = t + 40 * kinds.count(pts[c]["kind"])  # prefer variety
            if best is None or score < best[0]:
                best = (score, c)
        if best is None:
            break
        chosen.append(best[1])
    if not chosen:
        return None
    drive, order = best_order(s, chosen)
    stops = []
    for a, b in zip(order, order[1:]):
        p = pts[b]
        stops.append(dict(place=p.get("id", ""), name=p["name"], kind=p["kind"] if b != s else "end",
                          drive_min=int(round(NODE_T[a, b])),
                          lonlat=rnd(geom_json(_pt(*p["xy"]))["coordinates"])))
    visits = sum(visit(i) for i in chosen)
    return dict(source="nearby", drive_min=int(round(drive)), visit_min=visits,
                total_h=round((drive + visits) / 60, 1), stops=stops, line=path_line(order))


def _pt(x, y):
    g = ogr.Geometry(ogr.wkbPoint); g.AddPoint_2D(x, y); return g


route_by_start = {}
for r in routes:
    route_by_start.setdefault(r["properties"]["start"], r["properties"]["no"])
plans = []
for s, name in enumerate(STARTS):
    entry = dict(start=name, lonlat=rnd(geom_json(_pt(*pts[s]["xy"]))["coordinates"]))
    for mode in MODES:
        if mode == "full" and name in route_by_start:
            entry[mode] = dict(source="route", route=route_by_start[name])
        else:
            entry[mode] = build_plan(s, mode)
        pl = entry[mode]
        desc = f"route {pl['route']}" if pl and pl["source"] == "route" else \
            (f"{len(pl['stops']) - 1} stops, {pl['total_h']} h" if pl else "none")
        print(f"  {name:12s} {mode}: {desc}")
    plans.append(entry)

# ----------------------------------------------------------------------- write
OUT.mkdir(parents=True, exist_ok=True)
sizes = dict(
    places=write("places.geojson", fc(places)), routes=write("routes.geojson", fc(routes)),
    regions=write("regions.geojson", fc(regions)), origin_zones=write("origin_zones.geojson", fc(zones)),
    products=write("products.json", products), calendar=write("calendar.json", calendar),
    day_plans=write("day_plans.json", dict(starts=STARTS, modes=MODES, plans=plans)))
for k, v in sizes.items():
    print(f"{k:14s} {v / 1024:7.1f} KB")
print(f"total          {sum(sizes.values()) / 1024:7.1f} KB")
