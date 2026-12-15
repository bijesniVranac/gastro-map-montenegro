# PROGRESS – Gastronomska karta Crne Gore

_Ažurirano: 15. 12. 2026._

**Stanje:** projekat je završen (promptovi 1–12). Aplikacija: https://bijesnivranac.github.io/gastro-map-montenegro/ · repo: https://github.com/bijesniVranac/gastro-map-montenegro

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

- [x] Prompt 3: sloj `places` u `gastro_map.gpkg` (384 mjesta: 277 konoba/restorana, 38 gazdinstava, 33 pijace, 19 vinarija, 11 prodavnica, 6 festivala)
- [x] `scripts/02_places_osm.py` (OSM izvod → `data/processed/osm_places.csv`) i `scripts/03_build_places.py` (spajanje, geokodiranje, duplikati, proizvodi → `places`)
- [x] Ručno prikupljeni javni izvori: `data/processed/places_public_sources.csv`; nepronađena mjesta: `places_unlocated.csv` (7)
- [x] Render `output/phase3_places.png`, stil `data/processed/places.qml`
- [x] `data/processed/tmp` ispražnjen (kraj faze 2)

- [x] Prompt 4: `scripts/04_regions_zones_terrain.py` pravi `gastro_regions` (5), `origin_zones` (22 proizvoda), `terrain` (17.542 poligona iz OSM-a, privremeno umjesto CORINE-a) i `katuni` (357) u `gastro_map.gpkg`
- [x] `places.region` izračunat iz poligona regija (2 mjesta prešla u Skadarsko jezero i Crmnicu)
- [x] Odluke o granicama i pretpostavke za svaku zonu: `methods/regions_zones_terrain.md`; uparivanje imena: `data/processed/origin_zones_matching.csv`; hektari: `data/processed/terrain_by_region.csv`
- [x] Stilovi: `gastro_regions.qml`, `origin_zones.qml`, `terrain.qml`, `katuni.qml` u `data/processed`; renderi `output/phase4_regions_terrain.png` i `output/phase4_njegusi_skadar.png`
- [x] GeoNames (ME) kao dopunski spisak sela, `data/raw/geonames`
- [x] Prompt 5: `scripts/05_calendar.py` pravi `data/processed/calendar.csv` (90 redova: 6 proizvoda iz `season_months`, 7 sezonskih poslova, 39 festivala; svaki red ima izvor) i `output/calendar_page2.svg` + `.png` za stranu 2 karte. Na grafici je 20 ključnih festivala (`on_map=1`)

- [x] Prompt 6: `scripts/06_accessibility.py` pravi mrežu puteva sa brzinama (klasa puta × krivine × nagib, trajekt Kamenari–Lepetane 15 min), slojeve `road_speeds`, `tourism_centers`, `isochrones` (30/60/90 min za 7 centara) i `municipal_tourism` u `gastro_map.gpkg`
- [x] Monstat noćenja 2025 (preliminarno, saopštenje 27/2026): `data/processed/monstat_nights_2025.csv`, PDF u `data/raw/monstat`
- [x] Tabele: `accessibility_by_center.csv`, `tourism_vs_supply.csv`, `places_travel_times.csv` (minuti od svakog centra do svakog mjesta, za rute u promptu 7), `accessibility_checks.csv`; metod i zaključci: `methods/accessibility.md`; renderi `output/phase6_isochrones_panels.png` i `output/phase6_budva_isochrones.png`

- [x] Prompt 7: `scripts/07_routes.py` pravi 5 jednodnevnih ruta (`routes`, `route_stops` u `gastro_map.gpkg`, `data/processed/routes.csv`), trajanje 6,4–8,8 h, redoslijed stanica najbrži od svih permutacija. Metod: `methods/routes.md`. 5 stanica treba provjeriti
- [x] Prompt 8: layout „Gastronomska karta Crne Gore – strana 1", A1 položeno, glavna karta 1:345 000, isječci A Boka i Budva (1:135 000) i B Skadarsko jezero, Crmnica i Bar (1:150 000). `scripts/08_map_symbols.py` pravi `map_symbols`, `map_symbol_leaders` i `map_labels` (grupisanje + razmicanje, 0 preklapanja), `scripts/08_layout_page1.py` pravi stilove i layout. Prazan sloj `routes` čeka prompt 7. Ikone Maki/Temaki (CC0) u `assets/icons`. Pregled `output/page1_preview.png` (120 dpi)
- [x] Prompt 9: layout „Gastronomska karta Crne Gore – strana 2" (`scripts/08_layout_page2.py`): dvojezični kalendar (`05_calendar.py` pravi `output/calendar_page2_print.svg`), 5 kartica ruta sa malim mapama, „Proizvodi Crne Gore" sa opisima svojim riječima (`scripts/product_blurbs.py`), QR i kontakt. Pregled `output/page2_preview.png`
- [x] Strane 1 i 2 odobrene 15. 12. i izvezene: `output/gastro_map_side1.pdf` i `gastro_map_side2.pdf` (300 dpi, tekst vektorski, fontovi ugrađeni), PNG 150 dpi i `_web.png` (2400 px). Autor Djordje, kontakt djordje.dajkovic@gmail.com
- [x] Prompt 10: web aplikacija u `docs/` (HTML + JS + CSS, MapLibre GL JS 5, OpenFreeMap positron). Podatke pravi `scripts/10_web_data.py` (EPSG:4326, uprošćeno, ukupno 0,85 MB): `places`, `routes`, `regions`, `origin_zones` (GeoJSON), `products.json`, `calendar.json`, `day_plans.json` (11 polazišta × pola/cijeli dan; cijeli dan iz grada gdje počinje ruta = ta ruta, ostalo obližnje stanice sa potvrđenim izvorom na mreži puteva iz faze 6). Svi tekstovi u `docs/i18n.json` (en podrazumijevano, me, prazan `de`). Testirano na 375 px i 1280 px; konzola bez grešaka (3 upozorenja dolaze iz stila OpenFreeMap na zumu 15). Screenshotovi u `output/web_screens/`

- [x] Prompt 11: repo preimenovan u `gastro-map-montenegro`, javan, GitHub Pages iz `main` /docs. LICENSE (kod MIT, karte i tekstovi CC BY 4.0, OSM podaci ODbL), README kostur, `.gitignore` (data/raw, tmp, fajlovi > 50 MB). QR kod pravi `scripts/11_qr_code.py` → `assets/qr_web_app.svg`, na obje strane karte. Jagnjetina na ražnju i Kajmak (P065, P066) dodati na stranu 2 i u web aplikaciju
- [x] Prompt 12: README na engleskom (hero slika, rezultati sa brojkama, ograničenja, puni citati), `output/pitch_one_pager.pdf` (A4, crnogorski; izvor `scripts/12_pitch.html`). Na strani 1 dodata napomena da 326 od 384 mjesta nije potvrđeno. Dva opisa (P022, P031) preformulisana jer su imala 5 riječi zaredom kao u Atlasu

- [x] Prompt 13: prijava mjesta. Forma: `methods/google_form.md` (16 pitanja, podešavanja). `scripts/update_places.py` čita CSV iz forme, geokodira (link ili koordinate, pa Nominatim), traži duplikate (slično ime u krugu 1 km ili isti telefon), upisuje `data/processed/places_submissions.csv` i `docs/data/places.geojson` sa `verification = pending` i pravi izvještaj. Dugme „Dodajte svoje gazdinstvo" u aplikaciji (karta i O projektu); dok link forme nije upisan u `docs/i18n.json` (`form_url`), dugme otvara e-mail. Probni unos (`methods/google_form_test.csv`): 2 nova mjesta kao pending, 1 duplikat, 1 bez saglasnosti preskočen; u aplikaciji piše „Prijavio vlasnik …, još nije provjereno"

## Završna kontrola (15. 12. 2026)

- [x] Licence i atribucije: svi izvori u `SOURCES.md`; karta (footer obje strane) navodi FAO Atlas sa DOI, registre, OSM (ODbL), Copernicus DEM, Monstat i ikone; aplikacija prikazuje OSM, OpenFreeMap/OpenMapTiles, FAO i registre; `LICENSE` razdvaja kod (MIT), karte i tekstove (CC BY 4.0) i OSM podatke (ODbL)
- [x] Nema prepisanog teksta ni fotografija iz Atlasa: automatska provjera svih opisa, `i18n.json`, README-a i pitcha naspram teksta Atlasa (5 riječi zaredom); jedina poklapanja su naslov Atlasa u citatu i nazivi jela. Fotografije se ne koriste nigdje
- [x] Nema izmišljenih podataka: svih 384 mjesta ima izvor (`source` / `source_url`); radno vrijeme i telefon samo gdje ih izvor navodi; datumi festivala označeni kao „uobičajeni mjesec"
- [x] Neprovjerena mjesta su označena: 326 `unverified` u podacima i na kartici u aplikaciji, napomena na strani 1, zvjezdica uz stanice ruta na strani 2
- [x] PDF-ovi i aplikacija su ažurni: 66 proizvoda, QR kod ka objavljenoj adresi, kontakt i autor
- [ ] Novi PDF-ovi i README su na grani `claude/project-thread-933buy`; da bi se vidjeli na GitHub-u treba ih spojiti u `main`

## Sljedeće

- [ ] Djordje: napraviti Google formu po `methods/google_form.md` i poslati link (upisuje se u `docs/i18n.json`, polje `form_url`)

- [ ] Djordje: skenirati QR kod sa štampane karte i otvoriti link preko mobilnog interneta

- [ ] Link ka formi za proizvođače, za stranicu „O projektu" i stranu 2
- [x] Provjera 5 nasumičnih proizvoda sa Atlasom (Tatlije, maslinovo ulje, heljdino brašno, stelja, kastradina)
- [ ] Djordje: provjeriti izohrone (render faze 6) i vremena u `accessibility_checks.csv`
- [ ] Djordje: pregledati render podloge
- [ ] CORINE 2018: ponovo pokrenuti skriptu kad EEA proradi ili preuzeti ručno
- [ ] Djordje: provjeriti 10 mjesta iz `places_check_sample.csv` na Google Maps
- [ ] Djordje: pregledati regije i zone porijekla (render faze 4), posebno podjelu Bara i Cetinja i zonu Njeguškog pršuta
- [ ] CORINE 2018: kad EEA proradi, zamijeniti OSM teren u `04_regions_zones_terrain.py` i ponovo izračunati hektare
- [ ] Djordje: pregledati kalendar (`output/calendar_page2.png`), posebno mjesece za pečenje rakije i ribarske večeri

| Faza | Promptovi | Status |
|---|---|---|
| 1. Inventar proizvoda i regije | 1 | urađeno, čeka provjeru (granice regija u promptu 4) |
| 2. Podloga i gastronomska mjesta | 2, 3 | urađeno, čeka provjeru (CORINE fali) |
| 3. Zone porijekla i teren | 4 | urađeno, čeka provjeru (teren privremen, CORINE fali) |
| 4. Gastronomski kalendar | 5 | urađeno, čeka provjeru |
| 5. Dostupnost i prilike | 6 | urađeno, čeka provjeru |
| 6. Tematske rute | 7 | urađeno, čeka provjeru (5 stanica) |
| 7. Karta za štampu | 8, 9 | urađeno, PDF sa QR kodom izvezen |
| 8. Web aplikacija | 10 | prva verzija u `docs/`, čeka pregled |
| 9. GitHub Pages | 11 | objavljeno: https://bijesnivranac.github.io/gastro-map-montenegro/ |
| 10. README i pitch | 12 | urađeno |
| Dodatak: forma za proizvođače | 13 | po želji |

## Otvorena pitanja

1. **Licenca Atlasa:** CC BY-NC-SA 3.0 IGO (nekomercijalno). Koristimo samo činjenice uz citat.
2. **Zone porijekla:** nedostaju spisak 17 mjesnih zajednica za Kolašinski lisnati sir i tačna granica za Institutovu lozovu rakiju. Linkovi ka specifikacijama za Njeguški pršut, skorup i lisnati sir na gov.me ne rade.
3. **Prazna polja u products.csv:** opštine za 18 i sezona za 58 stavki, jer ih izvori ne navode. Sezona se dopunjava u promptu 5.
4. **Repozitorijum:** zove se `gastro_map_montenegro` (u briefu `gastro-map-montenegro`) i privatan je. Za besplatan GitHub Pages mora biti javan (faza 9).
5. **CORINE 2018:** 11. 12. i ponovo 15. 12. 2026. svi EEA servisi (discomap, sdi katalog, land.copernicus.eu) vraćaju HTTP 503 („Temporary disruption“). Javnu kopiju CLC 2018 van EEA nisam našao. Skripta ga preuzima sama kad servis proradi. Ručni put preko land.copernicus.eu traži besplatan EU Login.

6. **Mjesta bez lokacije (7):** Radević Estate i Bogojević (izvor ne navodi selo), gazdinstva Feratović (Budoviće), Gardašević (Podkuk, Vrmac), Kovači (Draginje), Sukalić (Ymer) i Pavićević (Kovačica, Žabljak) – naselja nisu nađena ni u OSM-u ni u Nominatimu. Treba tačna lokacija.
7. **Atlas ne imenuje proizvođače:** FAO Atlas ne navodi nijednog proizvođača, samo organizacije (montegastro.me, ruralholiday.me, katunroads.me), pa su gazdinstva uzeta iz Gorske trpeze.
8. **ruralholiday.me** ima 100+ domaćinstava, ali bez podataka o hrani; uzeta su samo kao potvrda za gazdinstva Gorske trpeze.
9. **Zone porijekla bez tačne granice:** Kolašinski lisnati sir (17 mjesnih zajednica nepoznato, uzete cijele opštine), Vino Nudo (oaze bez granice), Institutova lozova rakija (samo „dio Lješkopolja“), Jadransko zaleđe (cijele KO umjesto oaza). Za 1–31 ime po zoni nije nađeno naselje (spisak u `methods/regions_zones_terrain.md`).
10. **Maslinjaci:** OSM ima samo 364 ha ucrtanih maslinjaka, što je sigurno manje od stvarnog; vinogradi u OSM-u (oko 2.950 ha) su blizu Monstata za 2024. (2.673 ha), ali raspored po regijama nije pouzdan.

11. **Kalendar, slabi izvori:** pečenje rakije i ribarske večeri na primorju su izvedeni (crnogorski izvor sa mjesecima nije nađen, propis o lovostaju za more nije pročitan). Lovostaj ukljeve (15. 3.–31. 10.) je iz pretrage, tekst naredbe NP nije pročitan. Za 2027. nijedan datum festivala nije potvrđen; Praznik mimoze ima dva različita datuma, Petrovačka noć i Maslinijada po dva za 2026. Dani vina i ukljeve: obično decembar, ali izdanje 2026. bilo je 28. 2.–1. 3. „Miris lipe i meda“ (Cetinje) nema mjesec.
12. **Sezona za 58 proizvoda** i dalje je prazna u `products.csv`; kalendar ih pokriva preko sezonskih poslova (katuni → sirevi i skorup, berba → vino, maslina → ulje, ukljeva), ali `season_months` nije mijenjano.

13. **Dostupnost:** vremena su bez gužvi (ljeti na primorju duže), bez jednosmjernih ulica i čekanja na granici. „Provjereno“ mjesto je samo `multi_source` ili `official_source` (58 od 384), pa ponuda restorana na primorju izgleda manja nego što jeste. Monstat 2025 je preliminaran; Petnjica nema poseban podatak.

## Napomene

- `products.csv`: `atlas_page` je štampana stranica crnogorskog teksta. Prazno znači da proizvod nije iz Atlasa. `TSG` je garantovano tradicionalni specijalitet (dodato uz PDO/PGI/none).
- `season_months` je popunjeno samo gdje Atlas navodi zimu ili mjesece (proizvodnja ili posluženje).
- Stranica u PDF-u Atlasa = štampana stranica proizvoda + 20. Citiramo štampanu stranicu.
- `gastro_map.gpkg` nema slojeva, pa ga GDAL otvara samo u režimu za pisanje dok se ne doda prvi sloj.
- Opštine: OSM (admin_level=6) ima svih 25, uključujući Tuzi (2018) i Zetu (2022), pa dopuna nije trebala. geoBoundaries (23 jedinice, 2017) je samo referenca.
- More (`sea`) je izvedeno iz DEM-a (visina <= 0,3 m), jer Geofabrik izvod nema poligon mora. `country_land` je državna granica bez teritorijalnog mora.
- Rasteri ostaju kao GeoTIFF u `data/processed`, a vektori su u `gastro_map.gpkg`.
- `places.verification`: `multi_source` (2+ izvora), `official_source` (samo turistička organizacija ili Gorska trpeza), `unverified` (samo OSM ili jedan neslužbeni sajt).
- `places.geocode_method`: `osm_feature` (tačka iz OSM-a), `settlement` (centar sela ili katuna iz `osm_settlements`), `nominatim` (centar sela iz Nominatima). Za `settlement` i `nominatim` tačka je selo, ne kuća.
- `places.products_basis`: `stated` (izvor navodi ponudu) ili `regional_typical` (tipični proizvodi regije, jer izvor ne navodi ponudu). Vino je vezano za zaštićenu oznaku po opštini; tačno u promptu 4.
- `calendar.csv`: `date_text` je „obično u <mjesec>“, a datum 2026. stoji samo gdje ga izvor daje. `intensity` glavno/rubno, `confidence` visoka/srednja/niska, `official_url` samo kad je nađena zvanična stranica (7 od 39).
- `places.region` se računa iz `gastro_regions` (prompt 4).
- `isochrones` su ugniježđene (≤30 je dio ≤60); u QGIS-u je filter `center = 'Budva'`, mijenja se u Layer Properties → Source → Query Builder.
- Granica katastarske opštine je približna: naselje istog imena (OSM granica u HN, Baru, Budvi, Tivtu i Zeti; drugdje Thiessen ćelija oko tačke sela).
- Na pozadinskoj karti su uključene zone Njeguškog pršuta, Pljevaljskog sira, Durmitorskog skorupa i Kolašinskog lisnatog sira; Crnogorski pršut, goveđa pršuta i stelja i vina su u legendi, ali isključeni (prevelike površine, prekrivaju regije).
- Radno vrijeme i telefoni su samo iz izvora; prazno znači da izvor ne navodi. Dva telefona su izostavljena (nepotpuni na izvoru), dva zbog istog broja kod dva gazdinstva.
