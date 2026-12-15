"""Thematic one-day routes (prompt 7).

Run with the QGIS Python:
    "C:\\Program Files\\QGIS 3.44.15\\bin\\python-qgis-ltr.bat" scripts\\07_routes.py

Uses the road network and speed model of 06_accessibility.py (same speeds, ferry,
free-flow times). For every route the stop order between the fixed start and end is
the fastest of all permutations, so a route never makes a detour the network can avoid.

Outputs
  gastro_map.gpkg: routes       one line per route along the real road network
                   route_stops  one point per stop (order, minutes from the previous stop)
  data/processed/routes.csv     one row per stop, with what to taste and the checks needed
"""
import csv
import importlib.util
import itertools
from pathlib import Path

import numpy as np
from osgeo import ogr
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("acc", HERE / "06_accessibility.py")
acc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(acc)

GPKG, PROC = acc.GPKG, acc.PROC
VISIT_MIN = {"winery": 75, "farm": 60, "restaurant": 75, "market": 40, "shop": 30, "village": 45}
DAY_LIMIT_H = 10.0   # a day trip must fit in this, drive + visits

# Stops: ("place", place_id, taste_me, taste_en) or ("village", settlement, taste_me, taste_en).
# What to taste comes from the place's products (protected names from the registers) or,
# for a village stop, from the origin zone it lies in. No producer is invented.
ROUTES = [
    dict(no=1, name_me="Crmnička vinska ruta", name_en="Crmnica wine route", start="Bar", end="Bar",
         months_me="maj–oktobar (berba i Festival grožđa u septembru)",
         months_en="May–October (harvest and Grape Festival in September)",
         stops=[
             ("place", "PL0368", "vranac i kratošija, Vino Crmnica (ZOP)", "Vranac and Kratošija, Crmnica wine (PDO)"),
             ("place", "PL0370", "vino Crmnica (ZOP), degustacija u podrumu", "Crmnica wine (PDO), cellar tasting"),
             ("place", "PL0366", "vino Crmnica (ZOP)", "Crmnica wine (PDO)"),
             ("place", "PL0369", "vino Crmnica (ZOP)", "Crmnica wine (PDO)"),
         ]),
    dict(no=2, name_me="Njeguši – Cetinje", name_en="Njeguši – Cetinje", start="Kotor", end="Kotor",
         months_me="april–oktobar (serpentine bez snijega; pršut se suši zimi, prodaje cijele godine)",
         months_en="April–October (serpentine free of snow; prosciutto is dried in winter, sold all year)",
         stops=[
             ("village", "Njeguši", "Njeguški pršut (ZGO) i Njeguški sir u selu; proizvođači još nijesu u bazi",
              "Njeguški pršut (PGI) and Njeguši cheese in the village; producers not yet in the data"),
             ("place", "PL0177", "ručak: pršut, sir, kačamak (ponuda iz OSM-a, provjeriti)",
              "lunch: prosciutto, cheese, kačamak (offer from OSM, to be checked)"),
             ("village", "Cetinje", "prijestonica; festival „Miris lipe i meda“ (crnogorski med)",
              "old royal capital; 'Scent of linden and honey' festival (Montenegrin honey)"),
             ("place", "PL0374", "vino Riječka nahija (ZOP)", "Riječka nahija wine (PDO)"),
         ]),
    dict(no=3, name_me="Sjeverna sirarska ruta", name_en="Northern cheese route", start="Žabljak", end="Žabljak",
         months_me="jun–septembar (katuni rade, mladi sir i skorup)",
         months_en="June–September (summer dairies open, fresh cheese and skorup)",
         stops=[
             ("place", "PL0038", "Durmitorski skorup (ZOP), sir, kajmak", "Durmitor skorup (PDO), cheese, kajmak"),
             ("place", "PL0036", "Durmitorski skorup (ZOP), sir", "Durmitor skorup (PDO), cheese"),
             ("place", "PL0037", "prljo sir", "prljo cheese"),
             ("place", "PL0032", "Pljevaljski sir (ZOP)", "Pljevlja cheese (PDO)"),
             ("place", "PL0033", "Pljevaljski sir (ZOP)", "Pljevlja cheese (PDO)"),
         ]),
    dict(no=4, name_me="Boka: plodovi mora i ulje", name_en="Kotor Bay: seafood, oil",
         start="Kotor", end="Kotor",
         months_me="april–jun i septembar–oktobar (ljeti gužve na putu oko zaliva)",
         months_en="April–June and September–October (summer traffic around the bay)",
         stops=[
             ("place", "PL0063", "jutarnja pijaca: riba, maslinovo ulje, sir (ponudu provjeriti)",
              "morning market: fish, olive oil, cheese (offer to be checked)"),
             ("place", "PL0237", "riba i plodovi mora (OSM, provjeriti)", "fish and seafood (OSM, to be checked)"),
             ("place", "PL0238", "riba (OSM, provjeriti)", "fish (OSM, to be checked)"),
             ("place", "PL0377", "vino Boka kotorska (ZOP)", "Bay of Kotor wine (PDO)"),
         ]),
    dict(no=5, name_me="Vina oko Podgorice", name_en="Wines around Podgorica", start="Podgorica", end="Podgorica",
         months_me="april–jun i septembar–oktobar (ljeti preko 35 °C)",
         months_en="April–June and September–October (over 35 °C in summer)",
         stops=[
             ("place", "PL0384", "Plantaže, podrum Šipčanik: vranac, Podgorički subregion (ZOP)",
              "Plantaže, Šipčanik cellar: Vranac, Podgorica subregion (PDO)"),
             ("place", "PL0380", "porodična vinarija, Podgorički subregion (ZOP)", "family winery, Podgorica subregion (PDO)"),
             ("place", "PL0381", "porodična vinarija, Podgorički subregion (ZOP)", "family winery, Podgorica subregion (PDO)"),
             ("place", "PL0382", "porodična vinarija, Podgorički subregion (ZOP)", "family winery, Podgorica subregion (PDO)"),
             ("place", "PL0035", "priganice, med, domaće vino", "priganice, honey, home wine"),
         ]),
]
# A second variant of route 3, compared in the report (prompt: "or a better variant")
ALT_ROUTE3 = dict(no=3, name_me="Sjeverna sirarska ruta (Kolašin–Mojkovac–Pljevlja)", start="Kolašin", end="Kolašin",
                  stops=[("place", p, "", "") for p in ("PL0023", "PL0022", "PL0025", "PL0255", "PL0032")])


def load_places():
    ds = ogr.Open(GPKG)
    lyr = ds.GetLayerByName("places")
    out = {}
    for f in lyr:
        g = f.GetGeometryRef()
        out[f.GetField("place_id")] = dict(
            x=g.GetX(), y=g.GetY(), name=f.GetField("name"), type=f.GetField("type"),
            settlement=f.GetField("settlement"), verification=f.GetField("verification"),
            phone=f.GetField("phone"), hours=f.GetField("opening_hours"), booking=f.GetField("booking_required"),
            source_url=f.GetField("source_url"))
    return out


def main():
    dem_sample = acc.load_dem()
    print("network ...")
    coords, eu, ev, ew, _ = acc.build_network(dem_sample)
    acc.add_ferry(coords, eu, ev, ew)
    n = len(coords)
    G = coo_matrix((ew, (eu, ev)), shape=(n, n)).tocsr()
    _, lab = connected_components(G, directed=False)
    main_nodes = np.where(lab == np.bincount(lab).argmax())[0]
    tree = cKDTree(coords[main_nodes])

    def snap(x, y):
        d, i = tree.query((x, y))
        return int(main_nodes[i]), float(d)

    places = load_places()

    def resolve(stop):
        kind, key, t_me, t_en = stop
        if kind == "place":
            p = places[key]
            return dict(kind=p["type"], id=key, name=p["name"], settlement=p["settlement"], x=p["x"], y=p["y"],
                        verification=p["verification"], phone=p["phone"], hours=p["hours"],
                        source_url=p["source_url"], taste_me=t_me, taste_en=t_en)
        x, y = acc.settlement_xy(key)
        return dict(kind="village", id="", name=key, settlement=key, x=x, y=y, verification="settlement",
                    phone=None, hours=None, source_url=None, taste_me=t_me, taste_en=t_en)

    def plan(route):
        start = dict(kind="start", id="", name=route["start"], settlement=route["start"],
                     verification="", taste_me="polazište", taste_en="start")
        start["x"], start["y"] = acc.settlement_xy(route["start"])
        end = dict(start); end["name"] = route["end"]; end["kind"] = "end"
        end["x"], end["y"] = acc.settlement_xy(route["end"])
        end["taste_me"], end["taste_en"] = "povratak", "return"
        stops = [resolve(s) for s in route["stops"]]
        pts = [start] + stops + [end]
        for p in pts:
            p["node"], p["snap"] = snap(p["x"], p["y"])
        src = [p["node"] for p in pts]
        T, P = dijkstra(G, directed=False, indices=src, return_predecessors=True, limit=400)
        access = [p["snap"] / 1000 / acc.ACCESS_KMH * 60 for p in pts]

        def leg(i, j):
            return T[i, pts[j]["node"]] + access[i] + access[j]

        mids = list(range(1, len(pts) - 1))
        best = None
        for perm in itertools.permutations(mids):
            order = [0] + list(perm) + [len(pts) - 1]
            t = sum(leg(a, b) for a, b in zip(order, order[1:]))
            if best is None or t < best[0]:
                best = (t, order)
        given = [0] + mids + [len(pts) - 1]
        t_given = sum(leg(a, b) for a, b in zip(given, given[1:]))
        drive, order = best
        # geometry: concatenate node paths of the legs
        line = ogr.Geometry(ogr.wkbLineString)
        legs = []
        for a, b in zip(order, order[1:]):
            path, cur = [], pts[b]["node"]
            while cur != pts[a]["node"] and cur >= 0:
                path.append(cur); cur = P[a, cur]
            path.append(pts[a]["node"]); path.reverse()
            for k in path:
                line.AddPoint_2D(float(coords[k][0]), float(coords[k][1]))
            legs.append(leg(a, b))
        visits = sum(VISIT_MIN.get(pts[i]["kind"], 45) for i in order[1:-1])
        return dict(pts=pts, order=order, drive=drive, given=t_given, visits=visits, line=line, legs=legs,
                    km=line.Length() / 1000)

    results = [(r, plan(r)) for r in ROUTES]
    alt = plan(ALT_ROUTE3)
    print(f"route 3 variants: Žabljak–Pljevlja drive {results[2][1]['drive']:.0f} min, "
          f"visits {results[2][1]['visits']}; Kolašin–Mojkovac–Pljevlja drive {alt['drive']:.0f} min, "
          f"visits {alt['visits']}")

    route_rows, stop_rows, csv_rows = [], [], []
    for r, res in results:
        total_h = (res["drive"] + res["visits"]) / 60
        n_check = sum(1 for i in res["order"][1:-1]
                      if res["pts"][i]["verification"] not in ("multi_source", "official_source", "settlement"))
        stops_txt = " → ".join(res["pts"][i]["name"] for i in res["order"])
        print(f"{r['no']} {r['name_me']}: drive {res['drive']:.0f} min ({res['km']:.0f} km), visits {res['visits']} min, "
              f"total {total_h:.1f} h, given order {res['given']:.0f} min, to check {n_check}\n   {stops_txt}")
        assert total_h <= DAY_LIMIT_H, f"route {r['no']} does not fit in a day"
        route_rows.append((res["line"], dict(
            route_no=r["no"], name_me=r["name_me"], name_en=r["name_en"], start=r["start"], end_=r["end"],
            n_stops=len(res["order"]) - 2, drive_min=round(res["drive"]), visit_min=res["visits"],
            total_h=round(total_h, 1), length_km=round(res["km"], 1), best_months_me=r["months_me"],
            best_months_en=r["months_en"], stops_to_check=n_check, stops=stops_txt)))
        for seq, (i, legmin) in enumerate(zip(res["order"], [0] + res["legs"])):
            p = res["pts"][i]
            needs_call = p["kind"] in ("winery", "farm", "village") or (p["kind"] == "restaurant")
            check = "" if p["verification"] in ("multi_source", "official_source", "settlement", "") else "provjeriti"
            row = dict(route_no=r["no"], route_me=r["name_me"], seq=seq, stop_kind=p["kind"], place_id=p["id"],
                       name=p["name"], settlement=p["settlement"], drive_from_prev_min=round(legmin),
                       visit_min=VISIT_MIN.get(p["kind"], 0) if p["kind"] not in ("start", "end") else 0,
                       taste_me=p["taste_me"], taste_en=p["taste_en"],
                       call_ahead="najavite posjetu / call ahead" if needs_call and p["kind"] != "village" else "",
                       verification=p["verification"], check=check, phone=p.get("phone") or "",
                       opening_hours=p.get("hours") or "", source_url=p.get("source_url") or "")
            csv_rows.append(row)
            pt = ogr.Geometry(ogr.wkbPoint); pt.AddPoint_2D(p["x"], p["y"])
            stop_rows.append((pt, {k: row[k] for k in ("route_no", "seq", "stop_kind", "place_id", "name",
                                                         "drive_from_prev_min", "taste_me", "taste_en",
                                                         "call_ahead", "check")}))

    S, I, R = ogr.OFTString, ogr.OFTInteger, ogr.OFTReal
    acc.write_layer("routes", ogr.wkbLineString, [
        ("route_no", I), ("name_me", S), ("name_en", S), ("start", S), ("end_", S), ("n_stops", I),
        ("drive_min", I), ("visit_min", I), ("total_h", R), ("length_km", R), ("best_months_me", S),
        ("best_months_en", S), ("stops_to_check", I), ("stops", S)], route_rows)
    acc.write_layer("route_stops", ogr.wkbPoint, [
        ("route_no", I), ("seq", I), ("stop_kind", S), ("place_id", S), ("name", S),
        ("drive_from_prev_min", I), ("taste_me", S), ("taste_en", S), ("call_ahead", S), ("check", S)], stop_rows)
    with open(PROC / "routes.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(csv_rows[0].keys()))
        w.writeheader(); w.writerows(csv_rows)
    print("written routes, route_stops, routes.csv")


if __name__ == "__main__":
    main()
