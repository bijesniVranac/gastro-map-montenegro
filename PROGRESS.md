# PROGRESS – Gastronomska karta Crne Gore

_Ažurirano: 15. 12. 2026._

**Stanje:** prompt 2 je urađen (bez CORINE) i čeka tvoju provjeru rendera. Sljedeći je prompt 3.

## Urađeno

- [x] QGIS MCP veza radi (QGIS 3.44.15)
- [x] Lokalni folder povezan sa GitHub repozitorijumom
- [x] Podfolderi: `data/raw`, `data/processed`, `data/processed/tmp`, `scripts`, `output`, `docs`
- [x] QGIS projekat `gastro_map_montenegro.qgz`, EPSG:32634
- [x] Prazan GeoPackage `data/processed/gastro_map.gpkg`
- [x] Pročitani sistemski prompt, promptovi i FAO Atlas
- [x] `PROGRESS.md` i `SOURCES.md`

- [x] Prompt 1: `data/processed/products.csv` (66 stavki: 49 iz Atlasa, 17 iz registara). 15. 12. dodati Jagnjetina na ražnju i Kajmak, ispravljena 3 opisa, registri ponovo provjereni (bez promjena)
- [x] `data/processed/origin_zones.csv`: zone porijekla za 24 registrovana proizvoda (tekst iz specifikacija)
- [x] Registri i specifikacije sačuvani u `data/raw/registar_oznaka` (ne idu na GitHub)

- [x] Prompt 2: `scripts/01_download_base.py` preuzima OSM, DEM GLO-30, CORINE (kad EEA radi) i geoBoundaries u `data/raw`
- [x] `gastro_map.gpkg` (EPSG:32634): `osm_roads` (road_class 1–6), `osm_settlements`, `osm_waterways`, `osm_water_areas`, `osm_coastline`, `municipalities` (25, iz OSM-a), `country_border`, `country_land`, `country_border_line`, `sea`
- [x] Rasteri u `data/processed`: `dem_32634.tif` (30 m) i `hillshade_32634.tif` (višesmjerno senčenje, blago zaglađen DEM)
- [x] Podloga u QGIS projektu i renderi `output/phase2_montenegro.png` i `output/phase2_njegusi_cetinje.png`

## Sljedeće

- [x] Provjera 5 nasumičnih proizvoda sa Atlasom (Tatlije, maslinovo ulje, heljdino brašno, stelja, kastradina)
- [ ] Djordje: pregledati render podloge
- [ ] CORINE 2018: ponovo pokrenuti skriptu kad EEA proradi ili preuzeti ručno
- [ ] Prompt 3: gastronomska mjesta

| Faza | Promptovi | Status |
|---|---|---|
| 1. Inventar proizvoda i regije | 1 | urađeno, čeka provjeru (granice regija u promptu 4) |
| 2. Podloga i gastronomska mjesta | 2, 3 | podloga urađena (prompt 2), CORINE fali |
| 3. Zone porijekla i teren | 4 | nije počelo |
| 4. Gastronomski kalendar | 5 | nije počelo |
| 5. Dostupnost i prilike | 6 | nije počelo |
| 6. Tematske rute | 7 | nije počelo |
| 7. Karta za štampu | 8, 9 | nije počelo |
| 8. Web aplikacija | 10 | nije počelo |
| 9. GitHub Pages | 11 | nije počelo |
| 10. README i pitch | 12 | nije počelo |
| Dodatak: forma za proizvođače | 13 | po želji |

## Otvorena pitanja

1. **Licenca Atlasa:** CC BY-NC-SA 3.0 IGO (nekomercijalno). Koristimo samo činjenice uz citat.
2. **Zone porijekla:** nedostaju spisak 17 mjesnih zajednica za Kolašinski lisnati sir i tačna granica za Institutovu lozovu rakiju. Linkovi ka specifikacijama za Njeguški pršut, skorup i lisnati sir na gov.me ne rade.
3. **Prazna polja u products.csv:** opštine za 18 i sezona za 58 stavki, jer ih izvori ne navode. Sezona se dopunjava u promptu 5.
4. **Repozitorijum:** zove se `gastro_map_montenegro` (u briefu `gastro-map-montenegro`) i privatan je. Za besplatan GitHub Pages mora biti javan (faza 9).
5. **CORINE 2018:** 11. 12. 2026. svi EEA servisi vraćaju HTTP 503. Skripta ga preuzima sama kad servis proradi. Ručni put preko land.copernicus.eu traži besplatan EU Login.

## Napomene

- `products.csv`: `atlas_page` je štampana stranica crnogorskog teksta. Prazno znači da proizvod nije iz Atlasa. `TSG` je garantovano tradicionalni specijalitet (dodato uz PDO/PGI/none).
- `season_months` je popunjeno samo gdje Atlas navodi zimu ili mjesece (proizvodnja ili posluženje).
- Stranica u PDF-u Atlasa = štampana stranica proizvoda + 20. Citiramo štampanu stranicu.
- `gastro_map.gpkg` nema slojeva, pa ga GDAL otvara samo u režimu za pisanje dok se ne doda prvi sloj.
- Opštine: OSM (admin_level=6) ima svih 25, uključujući Tuzi (2018) i Zetu (2022), pa dopuna nije trebala. geoBoundaries (23 jedinice, 2017) je samo referenca.
- More (`sea`) je izvedeno iz DEM-a (visina <= 0,3 m), jer Geofabrik izvod nema poligon mora. `country_land` je državna granica bez teritorijalnog mora.
- Rasteri ostaju kao GeoTIFF u `data/processed`, a vektori su u `gastro_map.gpkg`.
