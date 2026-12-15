# Gastro Map of Montenegro · Gastronomska karta Crne Gore

Where to taste and buy Montenegro's traditional food and drink: protected and typical products (cheese, cured meat, wine, rakija, olive oil, honey and more), where they come from, when they are in season, and day routes to the places that make or serve them.

- **Web app:** https://bijesnivranac.github.io/gastro-map-montenegro/ _(link goes live after publishing)_
- **Print map (A1, two sides):** [side 1](output/gastro_map_side1.pdf) · [side 2](output/gastro_map_side2.pdf)

<!-- TODO (prompt 12): screenshots of the map and the app -->

## What is inside

| Path | Contents |
|---|---|
| `docs/` | Web app for GitHub Pages: MapLibre GL JS + OpenFreeMap, English and Montenegrin (`docs/i18n.json`) |
| `output/` | Exported maps (PDF 300 dpi, PNG), render previews of each phase, app screenshots |
| `scripts/` | PyQGIS and Python scripts, numbered in the order they run |
| `methods/` | How regions, origin zones, travel times and routes were made |
| `data/processed/` | Small derived tables (CSV) and QGIS styles (QML) |
| `assets/icons/` | Map icons (Maki, Temaki, CC0) |
| `brief/` | Project brief and the step-by-step prompts |
| `PROGRESS.md` | Work log (in Montenegrin) |
| `SOURCES.md` | Every source with its licence and access date |

Not in the repository: source documents (the FAO Atlas PDF, registers, OSM extract, DEM tiles in `data/raw/`) and large files over 50 MB (`gastro_map.gpkg`, DEM rasters). The scripts download or rebuild them.

## How to rebuild

<!-- TODO (prompt 12): short step list -->

1. QGIS 3.44 LTR with Python.
2. Run the scripts in `scripts/` in number order.
3. Serve `docs/` locally: `python -m http.server` in that folder.

## Method in brief

<!-- TODO (prompt 12) -->

## Limitations

<!-- TODO (prompt 12): unverified places, CORINE replaced by OSM land use, approximate locations -->

## Sources and credits

Main reference: FAO. 2021. *Atlas of typical food from Montenegro*. Rome. https://doi.org/10.4060/ca8339b. Facts are cited with page numbers; no text or photos from the Atlas are reproduced. Map data © OpenStreetMap contributors. Basemap of the web app: OpenFreeMap, © OpenMapTiles. Full list with licences: [SOURCES.md](SOURCES.md).

## Licence

Code: MIT. Maps and texts: CC BY 4.0. OSM-derived data: ODbL. Details in [LICENSE](LICENSE).

## Author

Djordje · djordje.dajkovic@gmail.com

---

## Ukratko (crnogorski)

Gastronomska karta Crne Gore: tradicionalni i zaštićeni proizvodi, njihovo porijeklo, sezona i mjesta gdje se mogu probati ili kupiti. Rezultat je dvojezična karta za štampu (A1, dvije strane) i web aplikacija. Glavni izvor je FAO Atlas tipične hrane iz Crne Gore; podaci se citiraju sa brojem stranice, a izvorni PDF se ne čuva u repozitorijumu.
