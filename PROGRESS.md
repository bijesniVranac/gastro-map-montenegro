# PROGRESS – Gastronomska karta Crne Gore

_Ažurirano: 11. 12. 2026._

**Stanje:** prompt 1 je urađen i čeka tvoju provjeru. Sljedeći je prompt 2.

## Urađeno

- [x] QGIS MCP veza radi (QGIS 3.44.15)
- [x] Lokalni folder povezan sa GitHub repozitorijumom
- [x] Podfolderi: `data/raw`, `data/processed`, `data/processed/tmp`, `scripts`, `output`, `docs`
- [x] QGIS projekat `gastro_map_montenegro.qgz`, EPSG:32634
- [x] Prazan GeoPackage `data/processed/gastro_map.gpkg`
- [x] Pročitani sistemski prompt, promptovi i FAO Atlas
- [x] `PROGRESS.md` i `SOURCES.md`

- [x] Prompt 1: `data/processed/products.csv` (64 stavke: 47 iz Atlasa, 17 iz registara)
- [x] `data/processed/origin_zones.csv`: zone porijekla za 24 registrovana proizvoda (tekst iz specifikacija)
- [x] Registri i specifikacije sačuvani u `data/raw/registar_oznaka` (ne idu na GitHub)

## Sljedeće

- [ ] Djordje: uporediti 5 proizvoda sa Atlasom
- [ ] Prompt 2: osnovni slojevi i podloga

| Faza | Promptovi | Status |
|---|---|---|
| 1. Inventar proizvoda i regije | 1 | urađeno, čeka provjeru (granice regija u promptu 4) |
| 2. Podloga i gastronomska mjesta | 2, 3 | nije počelo |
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
5. **CORINE 2018:** nije potvrđeno da li preuzimanje traži nalog (faza 2).

## Napomene

- `products.csv`: `atlas_page` je štampana stranica crnogorskog teksta. Prazno znači da proizvod nije iz Atlasa. `TSG` je garantovano tradicionalni specijalitet (dodato uz PDO/PGI/none).
- `season_months` je popunjeno samo gdje Atlas navodi zimu ili mjesece (proizvodnja ili posluženje).
- Stranica u PDF-u Atlasa = štampana stranica proizvoda + 20. Citiramo štampanu stranicu.
- `gastro_map.gpkg` nema slojeva, pa ga GDAL otvara samo u režimu za pisanje dok se ne doda prvi sloj.
