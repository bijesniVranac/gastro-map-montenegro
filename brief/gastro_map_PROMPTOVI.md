# Gastronomska karta Crne Gore — promptovi za Claude (QGIS MCP)

Kako se koristi:
- Sistemski prompt (`gastro_map_montenegro_system_prompt.md`) je u **Instructions** projekta u Claude Desktop-u. Ne moraš ga lijepiti.
- U fajlovima projekta su: FAO Atlas tipične hrane (PDF) i ovaj fajl.
- Prije svake sesije: otvori QGIS i klikni **Plugins → QGIS MCP → Start Server**.
- Ovo su promptovi koje lijepiš **jedan po jedan, redom**. Kopiraj samo tekst iza znaka `>`.
- Poslije svakog prompta sačekaj da Claude završi i provjeri ono što piše pod „Provjeri". Tek onda šalji sljedeći.
- **Jedan prompt = jedan novi chat** (za veće faze). Claude na kraju svakog prompta upisuje stanje u `PROGRESS.md`, pa novi chat zna gdje se stalo.
- Ako Claude ne završi sve u jednoj sesiji, pošalji: `Pročitaj PROGRESS.md i nastavi gdje si stao.`
- Kad Claude napiše „📋 Za tebe:", uradi to i javi mu „Gotovo".

Radni folder: `C:\Users\User\OneDrive\QGIS_projekti\gastro_map_montenegro`

---

## 0 — Start, folderi i plan

> Pinguj QGIS. Pročitaj sistemski prompt, ovaj fajl sa promptovima i FAO Atlas tipične hrane iz Crne Gore (PDF u fajlovima projekta i u data\raw). Provjeri da li postoji radni folder C:\Users\User\OneDrive\QGIS_projekti\gastro_map_montenegro sa podfolderima data\raw, data\processed, data\processed\tmp, scripts, output i docs; napravi one koji fale. Napravi novi QGIS projekat gastro_map_montenegro.qgz u radnom folderu, CRS EPSG:32634, i prazan GeoPackage data\processed\gastro_map.gpkg. Napravi PROGRESS.md (urađeno / sljedeće / otvorena pitanja) i SOURCES.md. Zatim mi daj plan projekta po fazama iz sistemskog prompta, sa procjenom trajanja svake faze i listom svega što ću ja morati da uradim ručno (preuzimanja, nalozi, GitHub). Ne počinji rad dok ne odobrim plan.

Provjeri: u QGIS-u je otvoren projekat gastro_map_montenegro; u folderu postoje svi podfolderi, PROGRESS.md i SOURCES.md; plan ti je jasan.

## 1 — Inventar proizvoda iz FAO Atlasa i registra oznaka

> Iz FAO Atlasa tipične hrane iz Crne Gore izvuci SVE proizvode i jela u data\processed\products.csv sa poljima: product_id, name_me, name_en, category (cheese, cured_meat, wine, spirits, olive_oil, honey, fish_seafood, fruit_veg, dish, bakery, other), region, municipalities, protection_status (PDO/PGI/none/in_process), season_months, short_description_en (TVOJIM riječima, najviše 2 rečenice, bez kopiranja teksta iz Atlasa), atlas_page. Zatim na sajtu Vlade (gov.me) pronađi Registar zaštićenih oznaka porijekla i geografskih oznaka i dopuni protection_status; za svaki zaštićeni proizvod zapiši iz specifikacije koje područje obuhvata zona porijekla. Sve izvore upiši u SOURCES.md. Na kraju mi daj tabelu: broj proizvoda po kategoriji i regiji, listu zaštićenih proizvoda i listu stavki koje su ti bile nejasne.

Provjeri: otvori products.csv; nasumično uporedi 5 proizvoda sa Atlasom (stranica se slaže, opis nije prepisan).

## 2 — Osnovni slojevi i podloga u stilu Durmitora

> Napiši skriptu scripts\01_download_base.py koja preuzima u data\raw: OSM izvod za Crnu Goru (Geofabrik, .osm.pbf), Copernicus DEM GLO-30 za Crnu Goru, CORINE Land Cover 2018 isječen na Crnu Goru (ako preuzimanje traži nalog, reci mi tačno gdje da kliknem) i granice 25 opština (ako izvor ima 23, dopuni Zetu i Tuzi i objasni kako). Kad je pokrenem, kroz MCP učitaj sve u gastro_map.gpkg (OSM: putevi, naselja, vode, obala), napravi senčenje reljefa i prigušenu podlogu u stilu karte Durmitora (topli neutralni tonovi, blaga hipsometrija, čitljiva mreža puteva po važnosti). Pokaži mi render cijele Crne Gore i jedan zumirani isječak (Njeguši–Cetinje).

Provjeri: podloga izgleda mirno i lijepo, reljef se vidi, putevi su čitljivi, ništa ne „vrišti".

## 3 — Gastronomska mjesta (vinarije, konobe, gazdinstva, pijace)

> Napravi sloj places u gastro_map.gpkg prema modelu podataka iz sistemskog prompta. Izvori: (1) OSM – craft=winery, shop=wine, shop=cheese, shop=farm, shop=deli, amenity=marketplace, restorani i konobe sa cuisine=regional/local/balkan/montenegrin ili sa nazivom koji sadrži „konoba"; (2) javni izvori: montenegro.travel (vinski putevi i gastro ponuda), sajtovi turističkih organizacija opština, Udruženje vinara, zvanični sajtovi vinarija i gazdinstava, kao i proizvođači pomenuti u FAO Atlasu. Ukloni duplikate (isto ime u krugu 200 m), geokodiraj mjesta bez koordinata, poveži svako mjesto sa proizvodima iz products.csv. Svako mjesto mora imati source, source_url i verified_date; mjesta iz samo jednog nepotvrđenog izvora označi verification='unverified'. NE izmišljaj radno vrijeme ni kontakte – ostavi prazno ako nema podatka. Na kraju mi daj broj mjesta po tipu i regiji, i izdvoji 10 nasumičnih mjesta sa linkom na Google Maps da ih ručno provjerim.

Provjeri: provjeri tih 10 mjesta na Google Maps; javi Claude-u šta je pogrešno.

## 4 — Gastronomske regije, zone porijekla i „teren" proizvoda

> Napravi sloj gastro_regions sa 5 regija (Primorje i Boka; Skadarsko jezero i Crmnica; Katunska nahija i Njeguši; Središnja Crna Gora; Sjever) – granice izvedi iz opština, a gdje regija ne prati opštine, objasni mi odluku. Napravi origin_zones za svaki zaštićeni proizvod prema specifikaciji iz registra (ako je opis zone tekstualan, digitalizuj ga što preciznije i zapiši pretpostavke). Iz CORINE-a izdvoji „teren" proizvoda: vinogradi (221), maslinjaci (223), voćnjaci (222), pašnjaci i planinske livade (231, 321); iz OSM-a dodaj katune ako postoje. Stilizuj sve kao blage pozadinske površine ispod tačaka. Pokaži mi render i reci koliko hektara vinograda i maslinjaka je po regiji.

Provjeri: regije imaju smisla na karti; zone porijekla (npr. Njeguši, Pljevlja) su na pravom mjestu.

## 5 — Gastronomski kalendar

> Napravi data\processed\calendar.csv: za svaki mjesec (1–12) šta je u sezoni – proizvodi iz products.csv (polje season_months), sezonske aktivnosti (berba grožđa, berba maslina, katuni i mladi sir/kajmak, borovnice, sezona ribe, pečenje rakije) i gastronomski festivali u Crnoj Gori (pretraži web: naziv, mjesto, uobičajeni mjesec, zvanični link; ako datum nije potvrđen za ovu godinu, napiši „obično u [mjesec]"). Svaka stavka sa izvorom. Napravi i grafički kalendar (12 kolona × kategorije) kao SVG/PNG u output\ za stranu 2 karte. Pokaži mi ga.

Provjeri: kalendar je čitljiv na prvi pogled; festivali imaju izvore.

## 6 — Dostupnost iz turističkih centara i analiza prilika

> Iz OSM puteva napravi mrežu sa brzinama po kategoriji puta (motorway 100, trunk 80, primary 70, secondary 60, tertiary 50, ostalo 30–40 km/h; sporije za serpentine ako se može izvesti iz nagiba). Napravi izohrone 30/60/90 minuta vožnje od Budve, Kotora, Herceg Novog, Bara, Podgorice, Žabljaka i Kolašina. Iz Monstata uzmi noćenja turista po opštinama za posljednju dostupnu godinu. Izračunaj: koliko gastro mjesta i zaštićenih proizvoda turista iz svakog centra može da posjeti za 60 i 90 minuta, i gdje je najveći nesklad između broja turista i gastro ponude (prilike za nove ponude ili rute). Daj mi tabelu i 3 najvažnija zaključka sa brojevima.

Provjeri: izohrone izgledaju realno (npr. Budva → Njeguši ispod sat vremena); zaključci su konkretni.

## 7 — Tematske jednodnevne rute

> Na osnovu izohrona i mjesta predloži 5 tematskih jednodnevnih ruta: Crmnička vinska ruta (Virpazar i okolina), Njeguši–Cetinje (pršut, sir, med), Sjeverna sirarska ruta (Kolašin–Mojkovac–Pljevlja ili bolja varijanta), Boka – plodovi mora i ulje, i ruta oko Podgorice (Plantaže / Ćemovsko polje i porodične vinarije). Za svaku: polazište, 3–6 stanica redom, šta se proba na kojoj stanici, vrijeme vožnje između stanica, ukupno trajanje, najbolji mjeseci, napomena „najavite posjetu" gdje treba. Koristi samo mjesta sa verification='verified' ili mi označi koja treba provjeriti. Sačuvaj kao sloj routes (linije po stvarnoj mreži puteva) i routes.csv.

Provjeri: svaka ruta je izvodljiva za jedan dan i ne vodi kroz besmislene zaobilaznice.

## 8 — Karta za štampu, strana 1

> Napravi layout „Gastronomska karta Crne Gore – strana 1" (format B2 landscape, ili A1 ako procijeniš da je čitljivije – objasni izbor): podloga iz faze 2, regije i teren iz faze 4, mjesta kao ikone po kategoriji (najviše 8 kategorija; koristi ikone sa slobodnom licencom, npr. Maki/Temaki, i upiši licencu u SOURCES.md), rute iz faze 7 kao naglašene linije sa brojevima, imena regija kao veliki ilustrativni natpisi. Naslov dvojezično, npr. „Okusi Crnu Goru / Taste Montenegro", podnaslov, legenda (cg + en), razmjera, lokator mapa, mjesto za QR kod (za sada placeholder), footer sa izvorima (FAO Atlas, registar oznaka, OSM, Copernicus), datumom, autorom i napomenom „Provjerite radno vrijeme i najavite posjetu / Check opening hours and call ahead". Prođi kontrolnu listu iz sistemskog prompta i pokaži mi PNG pregled. Ne izvozi PDF dok ne odobrim.

Provjeri: karta je pregledna sa 1 m udaljenosti i čitljiva izbliza; ikone se ne preklapaju; gustina u Boki i oko Skadarskog jezera je riješena (isječak ili uvećanje).

## 9 — Karta za štampu, strana 2

> Napravi stranu 2 u istom stilu: (1) gastronomski kalendar iz faze 5; (2) 5 ruta sa malim mapama, stanicama i trajanjem; (3) „Proizvodi Crne Gore" – zaštićeni proizvodi istaknuti, ostali grupisani po kategoriji, sa kratkim opisom tvojim riječima (cg + en); (4) mjesto za QR kod i kontakt. Pokaži mi PNG. Kad odobrim obje strane, izvezi output\gastro_map_side1.pdf i output\gastro_map_side2.pdf (300 dpi) i PNG verzije za web.

Provjeri: obje strane imaju isti vizuelni jezik; tekst nije prepisan iz Atlasa; PDF-ovi se otvaraju i oštri su pri zumu.

## 10 — Web aplikacija

> Napravi web aplikaciju u folderu docs\ prema zahtjevima iz sistemskog prompta. Izvezi podatke za web (EPSG:4326): places, products, routes, regions, origin_zones kao uprošćen GeoJSON (ukupno ispod 2 MB). Napravi i18n fajl sa svim tekstovima (en podrazumijevano, me drugi jezik, spremno za de). Funkcije: „📍 Blizu mene", filter „🍷 Šta želim da probam", „📅 Šta je u sezoni sada", kartica mjesta sa dugmadima Pozovi / Navigacija / Podijeli, „Isplaniraj dan" (polazište + pola dana/cijeli dan → predložena ruta iz routes ili najbliže stanice), stranice „Proizvodi Crne Gore" i „O projektu" (izvori, citat FAO Atlasa, ograničenja, poziv proizvođačima). Ikone i boje kao na štampanoj karti. Otvori aplikaciju u pregledaču, testiraj širinu telefona (375 px) i računara, provjeri konzolu i pokaži mi screenshotove oba prikaza.

Provjeri: na telefonu sve radi palcem; „Blizu mene" traži dozvolu za lokaciju; navigacija otvara Google/Apple mape; nema grešaka.

## 11 — GitHub repozitorijum i GitHub Pages

> Pripremi repozitorijum gastro-map-montenegro prema sistemskom promptu: README.md (kostur), LICENSE, SOURCES.md, .gitignore (data\raw sa FAO PDF-om, data\processed\tmp, fajlovi veći od 50 MB), scripts\, docs\, output\ (PNG pregledi i PDF karte). Provjeri da u repozitorijumu NEMA PDF-a FAO Atlasa ni drugih izvornih fajlova. Ako nemaš alat za GitHub, daj mi „📋 Za tebe:" uputstvo korak po korak za GitHub Desktop (Add local repository → Publish repository kao javni → na github.com Settings → Pages → Branch: main, folder /docs). Kad javim da je objavljeno, provjeri da li adresa https://<moj-username>.github.io/gastro-map-montenegro/ radi, ubaci pravi QR kod na obje strane karte i ponovo izvezi PDF-ove.

Provjeri: link radi na telefonu (i preko mobilnog interneta, ne samo WiFi); QR kod sa karte otvara aplikaciju.

## 12 — README, pitch i završna kontrola

> Završi README.md na engleskom prema sistemskom promptu (hero slika, link ka aplikaciji, Problem → Data → Methods → Results sa brojevima → Limitations → How it was made → Key sources sa punim citatom FAO Atlasa i registra oznaka → Credits → sažetak na crnogorskom). Napravi output\pitch_one_pager.pdf na crnogorskom za turističke organizacije, Udruženje vinara i proizvođače: problem, šta karta i aplikacija rješavaju, brojke iz projekta, šta nudimo (karta za štampu, aplikacija, istaknuto mjesto za proizvođače, gotove gastro rute za agencije) i kontakt. Zatim prođi završnu kontrolnu listu i napiši mi je: licence i atribucije svih izvora, nema prepisanog teksta ni fotografija iz Atlasa, nema izmišljenih podataka, sva unverified mjesta su označena, PDF-ovi i aplikacija su ažurni, PROGRESS.md je završen.

Provjeri: README izgleda profesionalno na GitHub-u; pitch staje na jednu stranu i jasno kaže šta prodaješ.

## 13 — Forma za proizvođače i ažuriranje (kad budeš spreman za prodaju)

> Napravi sistem za dodavanje i ažuriranje mjesta: (1) predložak Google forme (polja: naziv, tip, proizvodi, adresa ili lokacija na mapi, radno vrijeme/sezona, telefon, web, degustacija, potrebna najava, saglasnost za objavu) – daj mi tačan spisak pitanja i podešavanja da je napravim; (2) scripts\update_places.py koji čita izvezeni CSV iz forme, geokodira, provjerava duplikate, označava nove unose kao verification='pending' i pravi izvještaj šta je novo; (3) uputstvo u README-u kako se ažurira karta i aplikacija (pokreni skriptu → provjeri → objavi na GitHub-u). Dodaj u aplikaciju dugme „Dodajte svoje gazdinstvo / Add your business" ka formi.

Provjeri: probni unos kroz formu prođe kroz skriptu i pojavi se kao „pending".

---

## Korisni kratki promptovi

- Nastavak u novom chatu: `Pinguj QGIS, pročitaj PROGRESS.md i nastavi gdje si stao. Prvo mi u jednoj rečenici reci šta je ostalo.`
- QGIS se zamrznuo ili ne odgovara: `QGIS ne reaguje. Reci mi da li da ga ugasim, šta ćemo izgubiti i kako da nastavimo od posljednjeg checkpointa.`
- Ispravka podatka: `Mjesto „…" je pogrešno: [šta nije tačno]. Ispravi u gastro_map.gpkg, zapiši izvor ispravke, osvježi kartu i web podatke.`
- Novo mjesto: `Dodaj mjesto „…", [adresa ili link na Google Maps], nudi [proizvodi]. Provjeri na webu i označi verified ako nađeš potvrdu.`
- Izmjena teksta na karti ili u aplikaciji: `Promijeni „…" u „…" na karti i u i18n fajlu, izvezi ponovo i reci mi šta da objavim.`
- Provjera stanja: `Pročitaj PROGRESS.md i reci mi u tri rečenice u kakvom je stanju projekat i koji je sljedeći prompt.`
- Objava izmjena: `Pripremi izmjene za GitHub i reci mi tačno šta da commit-ujem i push-ujem u GitHub Desktop-u, pa provjeri da li je sajt ažuriran.`
