"""Extract gastronomic places from the Geofabrik OSM extract (prompt 3, source 1).

Run inside QGIS (Python console or QGIS MCP):
    exec(open(r'scripts/02_places_osm.py', encoding='utf-8').read())

Reads data/raw/osm/montenegro-latest.osm.pbf and writes
data/processed/osm_places.csv (WGS84 lon/lat, one row per place).

Selected tags:
  craft=winery, shop=wine, shop=cheese, shop=farm, shop=deli, amenity=marketplace,
  amenity=restaurant with cuisine regional/local/balkan/montenegrin,
  any feature whose name contains "konoba".
"""

import csv
import re
from pathlib import Path

from osgeo import gdal, ogr, osr

ROOT = Path(r"C:/Users/User/OneDrive/QGIS_projekti/gastro_map_montenegro")
PBF = ROOT / "data/raw/osm/montenegro-latest.osm.pbf"
OUT = ROOT / "data/processed/osm_places.csv"

LOCAL_CUISINE = {"regional", "local", "balkan", "montenegrin"}
KEEP_TAGS = ["name:en", "addr:street", "addr:housenumber", "addr:city", "addr:place",
             "addr:postcode", "opening_hours", "phone", "contact:phone", "mobile",
             "contact:mobile", "website", "contact:website", "email", "contact:email",
             "cuisine", "craft", "shop", "amenity", "tourism", "check_date"]

TAG_RE = re.compile(r'"((?:[^"\\]|\\.)*)"=>"((?:[^"\\]|\\.)*)"')


def parse_tags(other):
    return {k: v for k, v in TAG_RE.findall(other or "")}


def place_type(t, name):
    """Return the data-model type or None if the feature is not wanted."""
    lname = (name or "").lower()
    if t.get("craft") == "winery":
        return "winery"
    if t.get("shop") in ("wine", "cheese", "farm", "deli"):
        return "shop"
    if t.get("amenity") == "marketplace":
        return "market"
    cuisines = {c.strip().lower() for c in t.get("cuisine", "").split(";")}
    if t.get("amenity") == "restaurant" and cuisines & LOCAL_CUISINE:
        return "konoba_restaurant"
    if "konoba" in lname and (t.get("amenity") in ("restaurant", "cafe", "bar", "pub", "fast_food")
                              or t.get("tourism") in (None, "guest_house", "hotel")):
        return "konoba_restaurant"
    return None


def run():
    gdal.SetConfigOption("OSM_USE_CUSTOM_INDEXING", "NO")
    wgs = osr.SpatialReference()
    wgs.ImportFromEPSG(4326)
    wgs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    rows = []
    gdal.SetConfigOption("OGR_INTERLEAVED_READING", "YES")
    ds = gdal.OpenEx(str(PBF), gdal.OF_VECTOR)
    fields_by_layer = {}
    while True:
        # Interleaved reading: the OSM driver hands out features of all layers in turn.
        f, lyr = ds.GetNextFeature()
        if f is None:
            break
        lname = lyr.GetName()
        if lname not in ("points", "multipolygons"):
            continue
        if lname not in fields_by_layer:
            defn = lyr.GetLayerDefn()
            fields_by_layer[lname] = [defn.GetFieldDefn(i).GetName() for i in range(defn.GetFieldCount())]
        fields = fields_by_layer[lname]
        t = parse_tags(f.GetField("other_tags"))
        for fld in ("amenity", "shop", "craft", "tourism"):
            if fld in fields and f.GetField(fld):
                t[fld] = f.GetField(fld)
        name = f.GetField("name")
        ptype = place_type(t, name)
        if not ptype:
            continue
        g = f.GetGeometryRef()
        if g is None:
            continue
        c = g.Centroid() if lname == "multipolygons" else g
        if lname == "points":
            osm_ref = "node/" + str(f.GetField("osm_id"))
        elif f.GetField("osm_way_id"):
            osm_ref = "way/" + str(f.GetField("osm_way_id"))
        else:
            osm_ref = "relation/" + str(f.GetField("osm_id"))
        row = {"osm_ref": osm_ref, "name": name or "", "type": ptype,
               "lon": round(c.GetX(), 6), "lat": round(c.GetY(), 6)}
        for k in KEEP_TAGS:
            row[k] = t.get(k, "")
        rows.append(row)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["osm_ref", "name", "type", "lon", "lat"] + KEEP_TAGS)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} OSM places -> {OUT}")
    return rows


rows = run()
