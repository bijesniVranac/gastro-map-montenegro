# Accessibility from tourist centres (prompt 6)

Script: `scripts/06_accessibility.py` (runs in about 2 minutes with the QGIS Python).

## Road network and speeds

- 47,794 OSM ways from `osm_roads` (classes 1–6), split at every shared vertex: 1.26 million nodes, 1.27 million edges. The main connected component holds 98 % of the nodes.
- Base speed (km/h): motorway 100, trunk 80, primary 70, secondary 60, tertiary 50, unclassified 40, residential 30, living_street 20, track 15. Links are slower than their parent class.
- Curvature: for every segment, the turning in degrees per km within ±250 m along the way; speed × 1 / (1 + C/600). A straight road keeps ~92 %, the winding coast road ~80 %, the Kotor serpentine ~43 %. Motorway and trunk skip this.
- Grade from the DEM over 300 m: above 5 % speed × (1 − 3 × (g − 0.05)), at most −25 %.
- Floor 10 km/h. Kamenari–Lepetane ferry: 15 min (5 min crossing from OSM `duration` + 10 min average wait).
- Not modelled: one-way streets, traffic lights, summer congestion, border crossings. Times are free-flow; in July and August coastal times are longer.

## Check against known trips (model minutes)

| Trip | Model | Typical (Google/OSRM) |
|---|---|---|
| Budva → Njeguši | 53 | 50–60 (OSRM 61) |
| Budva → Cetinje | 32 | 35–40 (OSRM 40) |
| Budva → Kotor | 24 | 25–30 (OSRM 28) |
| Kotor → Njeguši (serpentine) | 48 | 40–45 (OSRM 28, too fast) |
| Podgorica → Kolašin (motorway) | 48 | ~50 (OSRM 57) |
| Kolašin → Žabljak | 103 | ~100 (OSRM 102) |
| Podgorica → Žabljak | 120 | 130–150 (OSRM 147) |
| Herceg Novi → Kotor | 47 | 45 (OSRM 48) |
| Bar → Podgorica | 49 | 45–50 (OSRM 65) |
| Budva → Podgorica | 64 | 60–70 (OSRM 79) |
| Herceg Novi → Budva | 61 | ~60 (OSRM 63) |

All pairs are in `data/processed/accessibility_checks.csv`.

## Isochrones

Travel time to every node by Dijkstra; a 100 m raster takes the time of the nearest of 8 nodes within 750 m plus the off-road distance at 10 km/h. Bands ≤30, ≤60 and ≤90 min are polygonised (nested, not rings), specks under 0.5 km² dropped, holes under 1 km² filled. Layer `isochrones` (21 polygons).

## Counting what a tourist can reach

- Places: travel time from each centre to the node nearest the place, plus the distance at 20 km/h (places often sit on a village centre). `data/processed/places_travel_times.csv`.
- "Verified" = `multi_source` or `official_source` (58 of 384 places). Producers = winery, farm, market, shop.
- Protected products: an origin zone counts as reachable when at least 0.5 km² (or half of a small zone) lies inside the isochrone. A second count uses the protected products listed at reachable places.
- Tourists of a centre = Monstat overnight stays 2025 of its municipality (collective + individual accommodation, preliminary, release 27/2026).

## Results by centre (60 / 90 min)

| Centre | Nights 2025 | All places | Wineries + farms | Verified places | Protected zones (of 22) | Nights per verified place ≤60 min |
|---|---:|---:|---:|---:|---:|---:|
| Budva | 4,970,193 | 189 / 273 | 11 / 22 | 13 / 21 | 11 / 16 | 382,000 |
| Herceg Novi | 2,752,428 | 72 / 159 | 2 / 3 | 2 / 3 | 4 / 9 | 1,376,000 |
| Bar | 2,217,381 | 184 / 253 | 15 / 20 | 15 / 20 | 14 / 19 | 148,000 |
| Kotor | 1,350,610 | 172 / 256 | 2 / 16 | 3 / 16 | 9 / 13 | 450,000 |
| Podgorica | 409,960 | 147 / 256 | 19 / 28 | 18 / 28 | 17 / 20 | 23,000 |
| Kolašin | 172,343 | 76 / 131 | 20 / 41 | 19 / 40 | 10 / 17 | 9,000 |
| Žabljak | 149,983 | 18 / 42 | 4 / 7 | 4 / 7 | 5 / 8 | 37,000 |

Full table: `data/processed/accessibility_by_center.csv`; by municipality: `data/processed/tourism_vs_supply.csv` and layer `municipal_tourism`.

## Limits

- 276 of 384 places are restaurants from OSM only (`unverified`); verified supply reflects what prompt 3 could confirm, not everything that exists.
- Tourists are counted where they sleep. Day trips from Tivat and Ulcinj are not modelled as separate centres (Tivat is inside Kotor's and Budva's 30 min, Ulcinj inside Bar's 60 min).
- Monstat 2025 data are preliminary; Petnjica has no separate figure.
