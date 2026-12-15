# Sources

_Last updated: 2026-12-15. A copy is kept in `data/raw/SOURCES.md`._

## In use

| Source | Used for | Licence / terms | Accessed |
|---|---|---|---|
| FAO. 2021. *Atlas tipične hrane iz Crne Gore / Atlas of typical food from Montenegro*. Rome. https://doi.org/10.4060/ca8339b | Traditional products, origin, regions (cited by printed page) | CC BY-NC-SA 3.0 IGO. Facts only: no text or photos reproduced. The PDF stays local. | 2026-12-11 |
| Ministry of Agriculture, Forestry and Water Management (Montenegro). *Registar šema kvaliteta* (quality schemes register), published 2026-12-11. [Public registers page](https://www.gov.me/clanak/javni-registri-i-javne-evidencije-4), [xlsx](https://wapi.gov.me/download/4cb124ed-bfbd-47ed-9d62-b5771d855e81?version=1.0) | Protection status of food products (5 PDO, 2 PGI, 2 TSG). Also lists one "Viši kvalitet" label (honey "Cvjetni med"), which is not a PDO/PGI and is not used. | Official public register; reuse terms not stated | 2026-12-11, re-checked 2026-12-15 (no change) |
| Ministry of Agriculture, Forestry and Water Management (Montenegro). *Register of protected designations of origin and geographical indications of wine*, published 2026-12-08, and 14 [wine specifications](https://www.gov.me/clanak/zastita-geografskog-porijekla-vina) | Wine protection status (12 PDO, 2 PGI) and zones | Official public register; reuse terms not stated | 2026-12-11, re-checked 2026-12-15 (no change) |
| Product specifications on gov.me: [beef prosciutto](https://wapi.gov.me/download/70882c3f-de2b-4088-86af-392716288c49?version=1.0), [stelja](https://wapi.gov.me/download/17f3aec6-6586-46e8-a037-9b003f79a918?version=1.0), [Crnogorski pršut](https://wapi.gov.me/download/cf9b0cde-bd0f-4557-bc2f-fcd0593c48d8?version=1.0), [Pljevlja cheese](https://wapi.gov.me/download/5696bc83-ed60-47eb-b193-3fb661afd8c0?version=1.0) | Origin zones | Official documents; reuse terms not stated | 2026-12-11 |
| Ministry announcements on gov.me: [Njeguški pršut](https://www.gov.me/clanak/167818--zasticena-geografska-oznaka-njeguski-prsut) (2016), [Durmitorski skorup](https://www.gov.me/clanak/197422--durmitorski-skorup-sesti-zasticeni-proizvod-u-crnoj-gori) (2019), [Kolašinski lisnati sir](https://www.gov.me/clanak/198986--kolasinski-lisnati-sir-sedmi-po-redu-zasticeni-proizvod-u-crnoj-gori) (2019) | Origin zones where the specification link on gov.me no longer works | Official announcements | 2026-12-11 |
| [Biznis CG](https://bizniscg.me/zasticena-geografska-oznaka-jakog-alkoholnog-pica-institutova-lozova-rakija/), 2026-09-04, and [Montenegro Business](https://monte.business/montenegro-seeks-new-food-labels-after-registering-10-products/), both quoting the Ministry | PGI status of Institutova lozova rakija (the published spirits register lists producers only, not the GI). Monte Business (2026-11-19) also confirms the full list of 10 registered food/spirit names and that no new applications were announced, so no product is marked `in_process`. | Media; facts only | 2026-12-11, re-checked 2026-12-15 |
| © OpenStreetMap contributors. Geofabrik extract `montenegro-latest.osm.pbf` (file date 2026-12-11). https://download.geofabrik.de/europe/montenegro.html | Roads, settlements, rivers, lakes, coastline, 25 municipalities, state border | ODbL 1.0; attribution "© OpenStreetMap contributors" required | 2026-12-11 |
| Copernicus DEM GLO-30, 8 tiles from the AWS open data bucket `copernicus-dem-30m` | Elevation, hillshade, sea mask | © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA; free use with attribution | 2026-12-11 |
| geoBoundaries gbOpen MNE ADM1 (2017, 23 units). https://www.geoboundaries.org | Reference only; the map uses the newer OSM boundaries | ODbL 1.0 | 2026-12-11 |
| Places (prompt 3), read 2026-12-15: [montenegro.travel wine roads](https://montenegro.travel/en/explore-montenegro/food-wine/wine-roads) and [food routes](https://www.montenegro.travel/en/explore-montenegro/food-wine/food-routes) (National Tourism Organisation); [podgorica.travel wine tourism](https://podgorica.travel/en/category/wine-tourism/); [cetinje.travel gastro routes](https://www.cetinje.travel/gastroroutes); [bar.travel events](https://bar.travel/events-and-festivals/) and [olive trails](https://bar.travel/olive-honey-trails/); [Gorska trpeza gastro route](https://www.montegastro.me/gastro-ruta/) (44 pages); [ruralholiday.me](https://www.ruralholiday.me); [WineTourism.com](https://www.winetourism.com/wine-regions/montenegro/wineries/) winery pages; [Luštica Bay magazine](https://lusticabay.com/for-the-love-of-wine/) | Wineries, farms, festivals, offers, phones and hours where the page states them. Each place keeps its own `source_url`. | Facts only; no text or photos copied | 2026-12-15 |
| OpenStreetMap places from the same Geofabrik extract (craft=winery; shop=wine/cheese/farm/deli; amenity=marketplace; restaurants with local cuisine or "konoba" in the name) | `places` layer | ODbL 1.0, "© OpenStreetMap contributors" | 2026-12-15 |
| Nominatim (OpenStreetMap geocoder), for village names not found in `osm_settlements` | Village-level coordinates | ODbL 1.0; usage policy max 1 request/s, followed | 2026-12-15 |
| GeoNames, country dump `ME.zip` (populated places). https://download.geonames.org/export/dump/ | Village locations missing from OSM, to place listed cadastral municipalities and villages of origin zones | CC BY 4.0, "GeoNames" | 2026-12-15 |
| Statistical Office of Montenegro (MONSTAT). *Crop production 2024*, release 63/2024, preliminary, 29 April 2025. https://monstat.org/uploads/files/Biljna/2024/Crop%20production_2024.pdf | Check of vineyard area (2,672.7 ha plantation vineyards in 2024) | "Data source: Statistical Office - MONSTAT" | 2026-12-15 |
| OpenStreetMap land use from the same Geofabrik extract (landuse=vineyard/orchard/meadow, natural=grassland), settlement boundaries (admin_level 8) and katuns | Provisional product terrain while CORINE is unavailable; origin zones; katuni | ODbL 1.0, "© OpenStreetMap contributors" | 2026-12-15 |
| Wine specifications (14) and product specifications listed above | Cadastral municipalities and villages digitised into `origin_zones` | as above | 2026-12-15 |

| Statistical Office of Montenegro (MONSTAT). *Dolasci i noćenja turista, ukupno, 2025. godina*, release 27/2026, preliminary, 5 March 2026. https://monstat.org/uploads/files/TURIZAM/ukupno/2025/Dolasci%20i%20no%C4%87enja%20turista%20ukupno%202025.%20godina.pdf | Overnight stays by municipality (Table 2), `monstat_nights_2025.csv` | "Data source: Statistical Office - MONSTAT" | 2026-12-15 |
| Maki icons (Mapbox), https://github.com/mapbox/maki: `restaurant`, `farm`, `grocery`, `shop`, `star`; Temaki icons (iD editor), https://github.com/ideditor/temaki: `grapes`. Copies in `assets/icons/` (fill set to `param(fill)` so QGIS can colour them) | Place symbols on the print map (6 categories) | CC0 1.0 Universal (public domain dedication); no attribution required, credited on the map anyway | 2026-12-15 |
| Natural Earth countries, as shipped with QGIS 3.44 (`resources/data/world_map.gpkg`) | Locator map | Public domain | 2026-12-15 |

## Web app

| Source | Use | Licence | Date |
|---|---|---|---|
| OpenFreeMap (positron style), tiles.openfreemap.org | Web basemap, no API key | Free to use; © OpenMapTiles, data © OpenStreetMap contributors (ODbL), attribution shown on the map | 2026-12-15 |
| MapLibre GL JS 5.6, unpkg.com | Map library | BSD-3-Clause | 2026-12-15 |

## Files and how they use the sources

- `data/processed/products.csv`: 66 rows. P001–P047, P065 and P066 come from the FAO Atlas (`atlas_page` = printed page of the Montenegrin text; the PDF page is that number + 20). P048–P064 come only from the registers above (`atlas_page` empty). `short_description_en` is written from scratch, not translated or copied; it was checked automatically for any 5-word overlap with the Atlas text (none found).
- `protection_status`: `PDO`, `PGI`, `none`, plus `TSG` for the two guaranteed traditional specialities. `in_process` is allowed but currently unused.
- `data/processed/origin_zones.csv`: origin zone of each of the 24 protected names, in Montenegrin as written in the specification (or the Ministry summary where the specification link is dead).

## Planned (not downloaded yet)

Licences and dates will be confirmed when each source is downloaded.

| Source | Planned use |
|---|---|
| CORINE Land Cover 2018 (EEA services returned HTTP 503 on 2026-12-11 and 2026-12-15; OSM land use is used meanwhile) | Vineyards, olive groves, orchards, pastures |
