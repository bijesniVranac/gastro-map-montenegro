# Taste Montenegro: a gastro map of Montenegro

**Where to taste and buy Montenegro's traditional food and drink.** 66 traditional and protected products, 384 places to taste or buy them, five day routes and a seasonal calendar, as a two-sided print map (A1) and a mobile web app in English and Montenegrin.

**[Open the web app →](https://bijesnivranac.github.io/gastro-map-montenegro/)** · Print map: [side 1 (PDF)](output/gastro_map_side1.pdf) · [side 2 (PDF)](output/gastro_map_side2.pdf)

[![Print map, side 1: places, food regions and day routes](assets/readme_hero.jpg)](output/gastro_map_side1.pdf)

<p align="center">
  <img src="output/web_screens/phone_1_map.jpg" width="200" alt="Web app on a phone: map with clustered places">
  <img src="output/web_screens/phone_2_place_card.jpg" width="200" alt="Place card with Call, Navigate and Share buttons">
  <img src="output/web_screens/phone_3_near_me.jpg" width="200" alt="Near me: closest places to taste local food">
</p>

## Problem

Montenegro has 24 registered protected food, wine and spirit names and dozens more traditional products, but a visitor has no single place to find out what to taste, where it comes from, and who sells or serves it. Most visitors stay on the coast, while most producers are inland. In 2025 the five coastal municipalities of Budva, Herceg Novi, Ulcinj, Tivat and Kotor had 78% of all tourist nights, but only 5% of the places we could confirm from an official or second source.

## Data

| Data | What it gives | Source |
|---|---|---|
| Product inventory, 66 products | name (ME/EN), category, region, protection, season, Atlas page | FAO Atlas (49 products), national registers (17) |
| Protection status | 17 PDO, 5 PGI, 2 TSG | Ministry of Agriculture registers of quality schemes and of wine GIs |
| Places, 384 | 277 taverns and restaurants, 38 farms, 33 markets, 19 wineries, 11 shops, 6 festival venues | OpenStreetMap, national and local tourism sites, producer pages |
| Origin zones, 22 products | areas from product and wine specifications | gov.me specifications |
| Calendar, 90 entries | 18 product seasons, 27 farm activities, 45 festival dates | Atlas, festival and tourism pages |
| Road network, terrain, boundaries | travel times, relief, regions | OpenStreetMap, Copernicus DEM GLO-30 |
| Tourist nights 2025 by municipality | demand | MONSTAT, release 27/2026 |

Every source, its licence and access date is in [SOURCES.md](SOURCES.md).

## Methods

1. **Inventory.** Products were taken from the FAO Atlas and the registers, with the Atlas page for each fact. Descriptions are written from scratch and checked automatically for any five-word overlap with the Atlas (none found).
2. **Places.** OSM features (wineries, farm shops, markets, restaurants with local cuisine) were merged with places listed on public tourism and producer pages, geocoded to the village, and de-duplicated. Each place has a `verification` level: `official_source`, `multi_source` or `unverified`.
3. **Regions and origin zones.** Five food regions were drawn from settlement boundaries. Origin zones were digitised from the cadastral municipalities and villages named in the specifications ([method](methods/regions_zones_terrain.md)).
4. **Travel times.** A road graph with speeds by road class, curvature and slope, plus the Kamenari–Lepetane ferry, gives 30/60/90-minute drive-time areas from seven tourist centres ([method](methods/accessibility.md)).
5. **Routes.** Five one-day car routes. Stops were picked from confirmed places on a theme, and the stop order is the fastest of all permutations ([method](methods/routes.md)).
6. **Map and app.** The print map was laid out in QGIS (A1, two sides, two typefaces, colour-blind-safe palette, no overlapping labels). The web app is plain HTML/JS with MapLibre GL JS and OpenFreeMap tiles. All of its data is simplified GeoJSON in EPSG:4326, 0.85 MB in total.

## Results

- **66 products** on one list, **24 protected** (17 PDO, 5 PGI, 2 TSG), each with its origin region, season and a short bilingual description.
- **384 places**, of which **58 are confirmed** (28 from an official source, 30 from two or more sources). 132 have a phone number.
- **Coast vs inland:** Budva had 32% of all tourist nights in 2025 but no confirmed place inside the municipality. Within a 60-minute drive it reaches 13 confirmed places and 11 of the 22 origin zones.
- **Within 60 minutes** of Podgorica and Bar there are 18 and 15 confirmed places and 17 and 14 origin zones. These two are the best bases for food day trips.
- **Five day routes**, 6.4 to 8.8 hours, 59 to 156 km: Crmnica wine route, Njeguši and Cetinje, the northern cheese route, Kotor Bay seafood and olive oil, and wines around Podgorica.
- **Web app:** Near me, What to taste (filter by product), In season now, Plan a day (11 starting towns, half or full day), place cards with Call, Navigate and Share, a product list and an about page.

## Limitations

- 326 of the 384 places are **unverified**: they come from OSM or a single page. The app and map label them, and for restaurants they show what is typical of the area rather than a confirmed menu.
- 44 places are placed at the village, not the building, and are marked "approximate location".
- Opening hours and phone numbers are shown only where a source states them, and they change. Visitors are asked to call ahead.
- Product terrain uses OSM land use because CORINE Land Cover 2018 was unavailable (EEA service down) during the project.
- Drive times are free-flow model times. On the coast in summer they are longer.
- Festival dates are the usual month, not a confirmed date for the coming year.

## How it was made

QGIS 3.44 LTR, driven step by step through the QGIS MCP server with Claude (Anthropic), following the brief and twelve prompts in [`brief/`](brief/). Analysis is in Python and PyQGIS (`scripts/`, numbered in run order). The work log in Montenegrin is in [PROGRESS.md](PROGRESS.md).

To rebuild:

1. Install QGIS 3.44 LTR.
2. Run `scripts/01_download_base.py` to `scripts/11_qr_code.py` in order (`update_places.py` is for later updates, see below). The FAO Atlas PDF and registers go in `data/raw/`, which is not in this repository.
3. Serve the app locally: `python -m http.server` in `docs/`.

## Updating places

Producers add themselves through a Google Form ("Add your business" button in the app). The form's questions and settings are in [methods/google_form.md](methods/google_form.md).

1. **Download the answers.** In Google Forms: Responses → ⋮ → Download responses (.csv). Save the file in `data/raw/forms/` (kept out of the repository, because it holds contact e-mails).
2. **Run the script.** `python scripts/update_places.py` (plain Python 3, no QGIS needed). For each new answer with consent it finds the location (map link or coordinates from the form, else the address through Nominatim), checks for duplicates (similar name within 1 km, or the same phone), and adds the place to `docs/data/places.geojson` with `verification = pending`. The app shows these as "submitted by the owner, not yet checked".
3. **Check.** Read the report in `data/processed/update_report_<date>.md`: new places, possible duplicates (not added, compare by hand) and answers without a location. After a call or a visit, set the place's `verification` in `data/processed/places_submissions.csv` to `official_source` (or delete the row) and run the script again.
4. **Publish.** Commit `docs/data/places.geojson`, `data/processed/places_submissions.csv` and the report, and push to `main`. GitHub Pages updates the app in a minute or two.

A test file with four sample answers is in [methods/google_form_test.csv](methods/google_form_test.csv): `python scripts/update_places.py methods/google_form_test.csv` adds two pending places, flags one duplicate and skips one without consent. Remove the test rows from `places_submissions.csv` afterwards.

Submitted places go to the app only; the printed map shows them from its next edition. `scripts/10_web_data.py` keeps them when it rebuilds the app data, because it merges `places_submissions.csv`.

## Key sources

- FAO. 2021. *Atlas tipične hrane iz Crne Gore / Atlas of typical food from Montenegro*. Rome. ISBN 978-92-5-132324-3. https://doi.org/10.4060/ca8339b. Licence CC BY-NC-SA 3.0 IGO. Facts are cited by page; no text or photos are reproduced.
- Ministry of Agriculture, Forestry and Water Management of Montenegro. *Registar šema kvaliteta* (register of quality schemes: protected designations of origin, geographical indications and traditional specialities guaranteed), version of 11 December 2026, and *Registar zaštićenih oznaka porijekla i geografskih oznaka vina* (register of wine designations of origin and geographical indications), version of 8 December 2026. https://www.gov.me/clanak/javni-registri-i-javne-evidencije-4
- © OpenStreetMap contributors, ODbL 1.0 (roads, settlements, boundaries, places).
- Copernicus DEM GLO-30, © DLR e.V. and © Airbus Defence and Space GmbH, provided under COPERNICUS by the European Union and ESA.
- MONSTAT. *Dolasci i noćenja turista, ukupno, 2025*, release 27/2026.
- Basemap of the web app: OpenFreeMap, © OpenMapTiles, data © OpenStreetMap contributors.

## Credits

Map, app and analysis: **Djordje** · djordje.dajkovic@gmail.com

Icons: Maki (Mapbox) and Temaki (iD editor), CC0. Map library: MapLibre GL JS (BSD-3-Clause).

Licence: code MIT, maps and texts CC BY 4.0, OSM-derived data ODbL ([LICENSE](LICENSE)).

Producers who are missing or listed wrongly: please write to the e-mail above.

---

## Sažetak (crnogorski)

**Okusi Crnu Goru** je gastronomska karta Crne Gore. Na njoj je 66 tradicionalnih i zaštićenih proizvoda, 384 mjesta gdje se mogu probati ili kupiti, pet jednodnevnih ruta i kalendar sezone. Rezultat je dvostrana karta za štampu (A1) i web aplikacija na engleskom i crnogorskom: [bijesnivranac.github.io/gastro-map-montenegro](https://bijesnivranac.github.io/gastro-map-montenegro/).

Glavni izvor je FAO Atlas tipične hrane iz Crne Gore (2021), uz registre zaštićenih oznaka Ministarstva poljoprivrede. Činjenice se citiraju sa brojem stranice, a tekst i fotografije iz Atlasa nisu preneseni. Mjesta bez potvrde iz zvaničnog ili drugog izvora su označena kao neprovjerena. Ispravke i prijave proizvođača: djordje.dajkovic@gmail.com.
