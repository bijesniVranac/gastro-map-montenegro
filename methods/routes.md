# Thematic one-day routes (prompt 7)

Script: `scripts/07_routes.py` (QGIS Python, about 2 minutes). It reuses the road network and speed model of `06_accessibility.py` (free-flow times, Kamenari–Lepetane ferry 15 min).

## Method

- Stops are taken from `places`; verified places (`multi_source`, `official_source`) first. Where no verified place exists for the theme, an unverified place is used and marked `check = provjeriti` in `routes.csv`.
- Between the fixed start and end the stop order is the fastest of all permutations, so no route takes a detour the network can avoid. The script also prints the time of the order written in the script, for comparison.
- Visit time per stop: winery 75 min, farm 60, restaurant 75 (lunch), market 40, shop 30, village 45.
- A route must fit in 10 hours (drive + visits); all five fit in 6.4–8.8 h.
- Route 3: the Žabljak–Pljevlja variant (Durmitor skorup and Pljevlja cheese, both PDO) needs 228 min of driving; Kolašin–Mojkovac–Pljevlja needs 343 min. The Žabljak variant is used.

## Outputs

- `gastro_map.gpkg`: `routes` (one line per route along the roads; fields route_no, name_me, name_en, drive_min, visit_min, total_h, length_km, best_months_me/en, stops_to_check, stops) and `route_stops` (points with order and minutes from the previous stop).
- `data/processed/routes.csv`: one row per stop with what to taste, "call ahead", verification, phone and source.

## Limits

- Times are free-flow; in July and August coastal legs are longer.
- Route 2 has no producer in Njeguši itself: the data has no verified prosciutto or cheese maker there, so the stop is the village (origin zone of Njeguški pršut).
- Route 4: the market, both seafood taverns and the olive-oil offer come from OSM only and must be checked. Five stops in total need checking (Kalimut, Konoba Njeguška sijela, Markat Kotor, Konoba Ribar, Konoba Portun).
