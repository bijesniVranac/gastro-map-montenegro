# PROGRESS – Gastronomska karta Crne Gore

_Ažurirano: 11. 12. 2026._

**Stanje:** priprema je završena, plan čeka odobrenje. Rad na fazama nije počeo.

## Urađeno

- [x] QGIS MCP veza radi (QGIS 3.44.15)
- [x] Lokalni folder povezan sa GitHub repozitorijumom
- [x] Podfolderi: `data/raw`, `data/processed`, `data/processed/tmp`, `scripts`, `output`, `docs`
- [x] QGIS projekat `gastro_map_montenegro.qgz`, EPSG:32634
- [x] Prazan GeoPackage `data/processed/gastro_map.gpkg`
- [x] Pročitani sistemski prompt, promptovi i FAO Atlas
- [x] `PROGRESS.md` i `SOURCES.md`

## Sljedeće

- [ ] Odobrenje plana
- [ ] Faza 1: inventar proizvoda (prompt 1)

| Faza | Promptovi | Status |
|---|---|---|
| 1. Inventar proizvoda i regije | 1 | nije počelo |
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

1. **Vino i rakija:** Atlas ima 28 poglavlja, ali nijedno o vinu ili rakiji. Za njih trebaju drugi izvori (registar za vino, Udruženje vinara).
2. **Licenca Atlasa:** CC BY-NC-SA 3.0 IGO (nekomercijalno). Koristimo samo činjenice uz citat.
3. **Status zaštite:** Atlas navodi stanje iz 2021. Provjeriti u registru; direktan link ka registru hrane na gov.me još nije pronađen.
4. **Repozitorijum:** zove se `gastro_map_montenegro` (u briefu `gastro-map-montenegro`) i privatan je. Za besplatan GitHub Pages mora biti javan (faza 9).
5. **CORINE 2018:** nije potvrđeno da li preuzimanje traži nalog (faza 2).

## Napomene

- Stranica u PDF-u Atlasa = štampana stranica proizvoda + 20. Citiramo štampanu stranicu.
- `gastro_map.gpkg` nema slojeva, pa ga GDAL otvara samo u režimu za pisanje dok se ne doda prvi sloj.
