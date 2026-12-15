"""Build the `places` layer in data/processed/gastro_map.gpkg (prompt 3).

Run inside QGIS after scripts/02_places_osm.py:
    exec(open(r'scripts/03_build_places.py', encoding='utf-8').read())

Inputs
  data/processed/osm_places.csv             OSM extract (02_places_osm.py)
  data/processed/places_public_sources.csv  places collected by hand from public pages
  data/processed/geocode_nominatim.csv      villages not in osm_settlements (Nominatim)
  data/processed/products.csv               product inventory (prompt 1)
  gastro_map.gpkg: osm_settlements, municipalities, osm_coastline

Steps
  1. Clean OSM rows (unnamed shops, non-food "markets").
  2. Locate public places: matching OSM feature (same name nearby or same website),
     else the named settlement/katun in osm_settlements, else Nominatim.
  3. Merge public places with the OSM feature they describe.
  4. Remove duplicates: same normalised name within 200 m.
  5. Add municipality, provisional gastronomic region and linked products.
  6. Write the `places` layer (EPSG:32634) and a list of places that could not be located.
"""

import csv
import math
import re
import unicodedata
from pathlib import Path

from osgeo import ogr, osr

ROOT = Path(r"C:/Users/User/OneDrive/QGIS_projekti/gastro_map_montenegro")
PROC = ROOT / "data/processed"
GPKG = str(PROC / "gastro_map.gpkg")
VERIFIED_DATE = "2026-12-15"

OFFICIAL = {"montenegro.travel", "podgorica.travel", "cetinje.travel", "bar.travel", "montegastro.me"}
NON_FOOD_MARKET = re.compile(r"aluminij|plastik|elektro|dadi|дров|planet", re.I)

REGION_BY_MUNICIPALITY = {
    "Herceg Novi": "Coast and Boka", "Kotor": "Coast and Boka", "Tivat": "Coast and Boka",
    "Budva": "Coast and Boka", "Bar": "Coast and Boka", "Ulcinj": "Coast and Boka",
    "Cetinje": "Katunska nahija and Njeguši",
    "Podgorica": "Central Montenegro", "Danilovgrad": "Central Montenegro",
    "Nikšić": "Central Montenegro", "Zeta": "Central Montenegro", "Tuzi": "Central Montenegro",
}
NORTH = "North"

# Products typical of each region, used when a source does not say what a place offers.
REGION_TYPICAL = {
    "Coast and Boka": ["P019", "P005", "P054"],
    "Skadar Lake and Crmnica": ["P048", "P017", "P018", "P028"],
    "Katunska nahija and Njeguši": ["P004", "P013", "P007"],
    "Central Montenegro": ["P049", "P002", "P030"],
    "North": ["P011", "P012", "P015", "P001", "P021"],
}
# Protected wine designation by municipality/region for wineries.
WINE_BY_AREA = {
    "Skadar Lake and Crmnica": ["P048", "P051"],
    "Central Montenegro": ["P049", "P051"],
    "Katunska nahija and Njeguši": ["P055", "P051"],
    "Coast and Boka": ["P054"],
}
WINE_BY_MUNICIPALITY = {"Danilovgrad": ["P056", "P051"], "Kotor": ["P053", "P054"],
                        "Tivat": ["P053", "P054"], "Herceg Novi": ["P053", "P054"],
                        "Ulcinj": ["P050", "P054"], "Budva": ["P060", "P054"]}
# Keywords in a stated offer -> product ids.
KEYWORDS = [
    (r"leaf cheese|lisnati", ["P012"]), (r"pljevlja cheese", ["P011"]), (r"skorup", ["P015"]),
(r"kačamak", ["P021"]), (r"priganic", ["P024"]), (r"honey|medovača", ["P020"]),
    (r"olive oil", ["P019"]), (r"stelja", ["P003"]), (r"bamija", ["P063"]), (r"bleak", ["P017"]),
    (r"smoked carp", ["P018"]), (r"roast lamb", ["P026"]), (r"buckwheat|heljdija", ["P016"]),
]

TYPE_LABEL_ME = {"winery": "vinarija", "restaurant": "konoba/restoran", "farm": "gazdinstvo",
                 "market": "pijaca", "shop": "prodavnica", "festival": "festival"}


def norm(s):
    s = unicodedata.normalize("NFKD", (s or "").lower())
    s = "".join(c for c in s if not unicodedata.combining(c)).replace("đ", "dj")
    s = re.sub(r"\b(vinarija|winery|wine|estate|konoba|restoran|restaurant|domacinstvo|podrum|& )\b", " ", s)
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return " ".join(s.split())


def domain(url):
    m = re.match(r"https?://(www\.)?([^/]+)", (url or "").strip().lower())
    return m.group(2) if m else ""


def read_csv(path):
    with open(path, encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


# --- coordinate helpers -------------------------------------------------------
wgs = osr.SpatialReference(); wgs.ImportFromEPSG(4326); wgs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
utm = osr.SpatialReference(); utm.ImportFromEPSG(32634); utm.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
to_utm = osr.CoordinateTransformation(wgs, utm)


def project(lon, lat):
    x, y, _ = to_utm.TransformPoint(float(lon), float(lat))
    return x, y


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def build():
    ds = ogr.Open(GPKG, 1)

    # Settlements (already EPSG:32634) indexed by normalised name.
    settlements = {}
    for f in ds.GetLayerByName("osm_settlements"):
        g = f.GetGeometryRef()
        settlements.setdefault(norm(f.GetField("name")), []).append(
            (f.GetField("name"), f.GetField("place"), (g.GetX(), g.GetY())))
    all_settl = [(v[0], v[1], v[2]) for vs in settlements.values() for v in vs]

    munis = []
    for f in ds.GetLayerByName("municipalities"):
        munis.append((f.GetField("name_me"), f.GetGeometryRef().Clone()))

    coast = ogr.Geometry(ogr.wkbMultiLineString)
    for f in ds.GetLayerByName("osm_coastline"):
        g = f.GetGeometryRef()
        if g.GetGeometryType() in (ogr.wkbLineString, ogr.wkbLineString25D):
            coast.AddGeometry(g)
        else:
            for i in range(g.GetGeometryCount()):
                coast.AddGeometry(g.GetGeometryRef(i))

    def municipality_of(xy):
        p = ogr.Geometry(ogr.wkbPoint); p.AddPoint_2D(*xy)
        for name, geom in munis:
            if geom.Contains(p):
                return name
        return ""

    def region_of(xy, muni):
        region = REGION_BY_MUNICIPALITY.get(muni, NORTH if muni else "")
        p = ogr.Geometry(ogr.wkbPoint); p.AddPoint_2D(*xy)
        if muni == "Bar" and p.Distance(coast) > 5500:
            region = "Skadar Lake and Crmnica"      # Crmnica and Krajina behind the coastal ridge
        if muni == "Cetinje" and xy[0] > project(19.0, 42.36)[0]:
            region = "Skadar Lake and Crmnica"      # Riječka nahija (east of 19.0° E)
        return region

    def nearest_settlement(xy, max_m=3000):
        best = min(all_settl, key=lambda s: dist(s[2], xy))
        return best[0] if dist(best[2], xy) <= max_m else ""

    def find_settlement(name, muni):
        cands = settlements.get(norm(name), [])
        pool = [c for c in cands if municipality_of(c[2]) == muni]   # same name elsewhere is a different village
        rank = {"city": 0, "town": 1, "village": 2, "hamlet": 3}
        pool = sorted(pool, key=lambda c: rank.get(c[1], 4))
        return pool[0][2] if pool else None

    nominatim = {(r["settlement"], r["municipality"]): project(r["lon"], r["lat"])
                 for r in read_csv(PROC / "geocode_nominatim.csv")}

    # --- 1. OSM places --------------------------------------------------------
    places = []
    for r in read_csv(PROC / "osm_places.csv"):
        name = r["name"].strip()
        if r["amenity"] == "parking":
            continue
        if r["type"] == "market" and NON_FOOD_MARKET.search(name):
            continue
        if not name and r["type"] != "market":
            continue          # an unnamed shop or winery cannot be checked by a visitor
        xy = project(r["lon"], r["lat"])
        street = " ".join(x for x in (r["addr:street"], r["addr:housenumber"]) if x)
        city = r["addr:city"] or r["addr:place"]
        places.append({
            "name": name, "name_en": r["name:en"],
            "type": {"konoba_restaurant": "restaurant"}.get(r["type"], r["type"]),
            "xy": xy, "address": ", ".join(x for x in (street, city) if x), "settlement": city,
            "opening_hours": r["opening_hours"],
            "phone": r["phone"] or r["contact:phone"] or r["mobile"] or r["contact:mobile"],
            "email": r["email"] or r["contact:email"],
            "website": r["website"] or r["contact:website"],
            "offer": r["cuisine"].replace(";", "; ") if r["cuisine"] else "",
            "tasting": "", "booking_required": "", "season": "",
            "sources": [("OpenStreetMap", "https://www.openstreetmap.org/" + r["osm_ref"])],
            "osm_ref": r["osm_ref"], "geocode": "osm_feature", "notes": "", "stated_offer": False,
        })

    # --- 2./3. public places --------------------------------------------------
    unlocated = []
    for r in read_csv(PROC / "places_public_sources.csv"):
        srcs = [(r["source"], r["source_url"])]
        if r["source2"]:
            srcs.append((r["source2"], r["source2_url"]))
        guess = None
        if r["settlement"]:
            guess = find_settlement(r["settlement"], r["municipality"]) or nominatim.get((r["settlement"], r["municipality"]))
            if guess and municipality_of(guess) != r["municipality"]:
                guess = None
        # Same place already in OSM? Same website, or same name within 5 km of the village.
        match = None
        for p in places:
            if p["type"] not in (r["type"], "shop", "restaurant") or "osm_ref" not in p or not p["osm_ref"]:
                continue
            same_web = domain(r["website"]) and domain(r["website"]) == domain(p["website"])
            same_name = norm(p["name"]) and norm(p["name"]) == norm(r["name"].split("–")[0])
            near = guess is None or dist(guess, p["xy"]) < 5000
            if (same_web or same_name) and near:
                match = p
                break
        if match:
            match.update({"name": r["name"], "type": r["type"]})
            for k in ("phone", "website", "opening_hours", "tasting", "booking_required"):
                if r[k] and not match[k]:
                    match[k] = r[k]
            match["offer"] = r["offer"] or match["offer"]
            match["stated_offer"] = bool(r["offer"])
            match["sources"] = srcs + match["sources"]
            match["notes"] = r["notes"]
            continue
        if guess is None:
            unlocated.append(r)
            continue
        method = ("settlement" if find_settlement(r["settlement"], r["municipality"]) else "nominatim")
        places.append({
            "name": r["name"], "name_en": "", "type": r["type"], "xy": guess, "address": "",
            "settlement": r["settlement"], "opening_hours": r["opening_hours"] if r["type"] != "festival" else "",
            "season": r["opening_hours"] if r["type"] == "festival" else "",
            "phone": r["phone"], "email": "", "website": r["website"], "offer": r["offer"],
            "tasting": r["tasting"], "booking_required": r["booking_required"],
            "sources": srcs, "osm_ref": "", "geocode": method, "notes": r["notes"], "stated_offer": bool(r["offer"]),
        })

    # --- 4. duplicates: same normalised name within 200 m --------------------
    kept = []
    for p in places:
        dup = next((k for k in kept if p["name"] and norm(k["name"]) == norm(p["name"])
                    and dist(k["xy"], p["xy"]) <= 200), None)
        if dup:
            dup["sources"] += [s for s in p["sources"] if s not in dup["sources"]]
            for k in ("phone", "website", "opening_hours", "address"):
                dup[k] = dup[k] or p[k]
        else:
            kept.append(p)
    n_dups = len(places) - len(kept)

    # --- 5. attributes --------------------------------------------------------
    for p in kept:
        p["municipality"] = municipality_of(p["xy"])
        p["region"] = region_of(p["xy"], p["municipality"])
        if not p["settlement"]:
            p["settlement"] = nearest_settlement(p["xy"])
        if not p["name"]:
            p["name"] = "Pijaca" + (f" ({p['settlement']})" if p["settlement"] else "")
        prods, basis = [], "regional_typical"
        text = (p["offer"] or "").lower()
        for pat, ids in KEYWORDS:
            if re.search(pat, text):
                prods += ids
        if "cheese" in text and p["region"] == "North" and not any(i in prods for i in ("P011", "P012")):
            prods.append({"Pljevlja": "P011", "Kolašin": "P012"}.get(p["municipality"], "P014"))
        if re.search(r"pr[sš]ut", text):
            prods.append("P001" if p["region"] == "North" else "P002")
        if p["type"] == "winery" or "wine" in text:
            prods += WINE_BY_MUNICIPALITY.get(p["municipality"], WINE_BY_AREA.get(p["region"], []))
        if prods and p["stated_offer"]:
            basis = "stated"
        if not prods:
            prods = REGION_TYPICAL.get(p["region"], [])
        p["products"] = "; ".join(dict.fromkeys(prods))
        p["products_basis"] = basis
        names = {s[0] for s in p["sources"]}
        if len(names) >= 2:
            p["verification"] = "multi_source"
        elif names & OFFICIAL:
            p["verification"] = "official_source"
        else:
            p["verification"] = "unverified"

    # --- 6. write -------------------------------------------------------------
    if ds.GetLayerByName("places") is not None:
        ds.DeleteLayer("places")
    lyr = ds.CreateLayer("places", utm, ogr.wkbPoint, options=["FID=fid", "GEOMETRY_NAME=geom"])
    fields = ["place_id", "name", "name_en", "type", "type_me", "products", "products_basis", "offer",
              "address", "settlement", "municipality", "region", "opening_hours", "season", "phone",
              "email", "website", "tasting", "booking_required", "source", "source_url", "source2",
              "source2_url", "source3", "source3_url", "verification", "verified_date", "geocode_method",
              "osm_ref", "lon", "lat", "notes"]
    for fld in fields:
        lyr.CreateField(ogr.FieldDefn(fld, ogr.OFTReal if fld in ("lon", "lat") else ogr.OFTString))
    to_wgs = osr.CoordinateTransformation(utm, wgs)
    kept.sort(key=lambda p: (p["type"], p["municipality"], p["name"]))
    ds.StartTransaction()
    for i, p in enumerate(kept, 1):
        f = ogr.Feature(lyr.GetLayerDefn())
        lon, lat, _ = to_wgs.TransformPoint(*p["xy"])
        src = p["sources"] + [("", "")] * 3
        vals = {
            "place_id": f"PL{i:04d}", "name": p["name"], "name_en": p["name_en"], "type": p["type"],
            "type_me": TYPE_LABEL_ME[p["type"]], "products": p["products"],
            "products_basis": p["products_basis"], "offer": p["offer"], "address": p["address"],
            "settlement": p["settlement"], "municipality": p["municipality"], "region": p["region"],
            "opening_hours": p["opening_hours"], "season": p["season"], "phone": p["phone"],
            "email": p["email"], "website": p["website"], "tasting": p["tasting"],
            "booking_required": p["booking_required"],
            "source": src[0][0], "source_url": src[0][1], "source2": src[1][0], "source2_url": src[1][1],
            "source3": src[2][0], "source3_url": src[2][1],
            "verification": p["verification"], "verified_date": VERIFIED_DATE,
            "geocode_method": p["geocode"], "osm_ref": p["osm_ref"],
            "lon": round(lon, 6), "lat": round(lat, 6), "notes": p["notes"],
        }
        for k, v in vals.items():
            f.SetField(k, v)
        g = ogr.Geometry(ogr.wkbPoint); g.AddPoint_2D(*p["xy"])
        f.SetGeometry(g)
        lyr.CreateFeature(f)
    ds.CommitTransaction()
    ds = None

    with open(PROC / "places_unlocated.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(unlocated[0].keys()) if unlocated else ["name"])
        w.writeheader(); w.writerows(unlocated)
    print(f"places: {len(kept)} written, {n_dups} duplicates merged, {len(unlocated)} could not be located")
    return kept, unlocated


places, unlocated = build()
