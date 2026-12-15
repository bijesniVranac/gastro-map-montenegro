# Regije, zone porijekla i teren (prompt 4)

_15. 12. 2026. Skripta: `scripts/04_regions_zones_terrain.py`. Slojevi su u `data/processed/gastro_map.gpkg` (EPSG:32634)._

## Gastronomske regije (`gastro_regions`)

Regije su sastavljene od 25 opština (OSM). Dvije opštine su podijeljene, jer regija tu ne prati opštinu:

| Regija | Sastav | Odluka |
|---|---|---|
| Primorje i Boka | Herceg Novi, Kotor, Tivat, Budva, Ulcinj, primorski dio Bara | Bar je podijeljen po OSM granicama naselja. Naselja sa spiska KO Budvansko-barskog subregiona i Jadranskog zaleđa idu ovdje. |
| Skadarsko jezero i Crmnica | Zeta, Crmnica i Krajina (Bar), Riječka nahija (Cetinje) | Bar: naselja sa spiska KO vinskog regiona „Crnogorski basen Skadarskog jezera“ i subregiona Crmnica. Naselja koja nijesu ni na jednom spisku idu ovdje ako su dalje od 5,5 km od obale (iza Sutormana i Rumije). Cetinje: 18 KO Riječke nahije iz specifikacije vina (Thiessen ćelije sela). Zeta je cijela ovdje jer izlazi na jezero (Vranjina, Plavnica) i leži u ravnici basena. |
| Katunska nahija i Njeguši | Cetinje bez Riječke nahije | Istorijska Katunska nahija zahvata i Pješivce, Zagarač i Komane (Nikšić, Danilovgrad), a i vinski subregion „Katunska nahija“ je tamo. Ti krajevi su ostavljeni u Središnjoj Crnoj Gori da regija ostane kompaktna; lako se mijenja. |
| Središnja Crna Gora | Podgorica, Danilovgrad, Nikšić, Tuzi | Tuzi su ovdje (Malesija, Cijevna), iako mali dio izlazi na jezero. |
| Sjever | 13 sjevernih opština | Bez podjele. |

`places.region` je sada izračunat iz ovih poligona (prije je bio privremen, po opštini).

## Zone porijekla (`origin_zones`)

Specifikacije navode katastarske opštine (KO) ili sela. Otvoreni sloj KO ne postoji, pa je KO predstavljena naseljem istog imena:

- Herceg Novi, Bar, Budva, Tivat i Zeta: OSM granice naselja (admin_level 8).
- Ostale opštine: Thiessen (Voronoi) ćelija oko tačke sela iz OSM-a, odsječena granicom opštine. Za sela kojih nema u OSM-u (najviše u Danilovgradu) korišćen je GeoNames.
- „Podgorica I–III“, „Kotor I/II“ i slično su spojeni u jedno naselje. Imena koja su sada u Tuzima ili Zeti (opštine od 2018. i 2022.) traže se i tamo.
- Visinska pravila iz specifikacija primijenjena su na DEM (100 m).
- Bamija na ulcinjski način i Peraška torta (TSG) nemaju zonu.

Kolona `confidence`: high = cijela opština po specifikaciji; medium = spisak KO ili sela; low = granica nije poznata ili je zona mnogo šira od stvarne. Kako je svako ime nađeno: `data/processed/origin_zones_matching.csv`.

| ID | Proizvod | Status | Zona | Nađeno | km² | Pouzdanost | Pretpostavke |
|---|---|---|---|---|---|---|---|
| P001 | Crnogorska goveđa pršuta | PDO | opštine , 550–2000 m | 13/13 | 7109 | medium | Cijela teritorija 13 opština između 550 i 2.000 m (DEM 100 m). Specifikacija kaže 'cijela teritorija ili dio', pa je zona gornja granica. |
| P002 | Crnogorski pršut | PGI | naselja , > 500 m | 130/161 | 537 | medium | Naselja sa spiska specifikacije, nađena u opštinama Cetinje, Nikšić, Danilovgrad, Podgorica i Bar; kad isto ime postoji u više opština, uzeto je ono najbliže Cetinju, a naselja dalja od 35 km od Cetinja nijesu uzeta (Stara Crna Gora, četiri nahije). Samo iznad 500 m; zona Njeguškog pršuta je isključena. Nije nađeno: Baloča ili Baloče; Buronje; Dubova; Đeđeza; Gađe; Gnjevin Do; Gornji Kokoti sa Lekićima; Grepca; Kčevo (Čevo); Kruševice; Lješev Stup; Mijogost; Milate Bandićske; Milate „Komanske; Mokanje; Ora'ovica; Papratnica; Podnopoljine ili Podnopolje; Poljane (sa Sedlom); Povija; Prvopoljina ili Prvopolje; Riječka okolina; Stanisaljići; Ugne (Ugnji); Vir; Vitasovići; Vrljerog; Zeleni Dolovi; Župa Bandićska; Župa Bezdanska; Župa Gradačka. |
| P003 | Crnogorska stelja | PDO | opštine , 550–2000 m | 13/13 | 7109 | medium | Isto kao goveđa pršuta: 13 opština, 550–2.000 m. |
| P004 | Njeguški pršut | PGI | sela , > 500 m | 16/17 | 51 | medium | Sela i zaseoci Njeguša sa spiska. Granica naselja je Thiessen ćelija oko tačke sela iz OSM-a ili GeoNames-a, jer granice katastarskih opština nijesu javno dostupne. Zalazi, Mirac i Čavori su po OSM granici u opštini Kotor (Majstori, Mirac i Čavori su na južnim padinama Lovćena); uključeni su jer ih spisak navodi. Naselja istog imena dalja od 12 km od Njeguša su druga sela i nijesu uzeta (npr. Podi u Krivošijama). Ćelije sela iznad Kotora se spuštaju do obale Boke, pa je zona ograničena na > 500 m: sva navedena sela su na Lovćenu i Njeguškoj visoravni (najniže, Mirac, na 620–670 m prema specifikaciji vina Jadransko zaleđe). Nije nađeno: Podi. |
| P011 | Pljevaljski sir | PDO | opštine | 1/1 | 1340 | high | Cijela opština Pljevlja (OSM granica). |
| P012 | Kolašinski lisnati sir | PDO | opštine | 2/2 | 1264 | low | Cijele opštine Kolašin i Mojkovac. Specifikacija ograničava zonu na 17 mjesnih zajednica čija imena nijesmo našli, pa je zona veća od stvarne. |
| P015 | Durmitorski skorup | PDO | opštine | 3/3 | 1852 | high | Cijele opštine Žabljak, Plužine i Šavnik. |
| P048 | Vino Crmnica | PDO | katastarske opštine ≈ naselja | 31/31 | 260 | medium | KO iz specifikacije; 'Bar' na spisku je ime opštine, nije uzeto. Granice su OSM granice naselja Bara. |
| P049 | Vino Podgorički subregion | PDO | katastarske opštine ≈ naselja | 45/54 | 674 | medium | KO iz specifikacije u Podgorici + cijele opštine Tuzi i Zeta. 'Podgorica I–III' su spojene u naselje Podgorica. Nije nađeno: Buronje (Podgorica); Cerovica (Podgorica); Fundaci (Podgorica); Gruda (Podgorica); Hoti (Podgorica); Prelev Brijeg (Podgorica); Rijeka (Podgorica); Stanjevića Rupa (Podgorica); Stari Trabojin (Podgorica). |
| P050 | Vino Ulcinjski subregion | PDO | katastarske opštine ≈ naselja | 26/29 | 196 | medium | KO iz specifikacije, Thiessen ćelije naselja u Ulcinju. Nije nađeno: Brajša (Ulcinj); Kolomza (Ulcinj); Krute Vladimirske (Ulcinj). |
| P051 | Vino Crnogorski basen Skadarskog jezera | PGI | katastarske opštine ≈ naselja | 133/151 | 1400 | medium | KO iz specifikacije u 6 opština + cijele opštine Tuzi i Zeta. Oaze (Vranjina, ostrva...) su unutar navedenih KO. Nije nađeno: Buronje (Podgorica); Cerovica (Podgorica); Gruda (Podgorica); Hoti (Podgorica); Metaguži (Podgorica); Rijeka (Podgorica); Stanjevića Rupa (Podgorica); Stari Trabojin (Podgorica); Bare (Danilovgrad); Glizice (Danilovgrad); Martinići (Danilovgrad); Međeđe (Danilovgrad); Podglavice (Danilovgrad); Podkraj (Danilovgrad); Vrela (Danilovgrad); Povija (Nikšić); Mihailovići (Cetinje); Bulatovići (Kolašin). |
| P052 | Vino Nudo | PDO | katastarske opštine ≈ naselja | 1/1 | 19 | low | Specifikacija imenuje četiri oaze, ali ne daje granicu; uzeta je Thiessen ćelija sela Nudo (opština Nikšić). |
| P053 | Vino Boka kotorska | PDO | katastarske opštine ≈ naselja | 67/71 | 277 | medium | KO iz specifikacije; 'Kotor I/II', 'Risan I/II' itd. spojeni u jedno naselje. 'Strp-Lipci' razdvojeno na Strp i Lipci. Nije nađeno: Ćurići (Herceg Novi); Glavatići (Kotor); Đuraševići (Tivat); Nikovići (Tivat). |
| P054 | Vino Crnogorsko primorje | PGI | katastarske opštine ≈ naselja | 128/141 | 648 | medium | Unija KO subregiona Boka, Budva-Bar, Ulcinj i Jadransko zaleđe (svi su na spisku regiona Crnogorsko primorje). Nije nađeno: Brajša (Ulcinj); Kolomza (Ulcinj); Krute Vladimirske (Ulcinj); Ćurići (Herceg Novi); Hercegnovske Kruševice (Herceg Novi); Glavatići (Kotor); Krivošije Donje (Kotor); Ledenice Donje (Kotor); Ledenice Gornje (Kotor); Đuraševići (Tivat); Nikovići (Tivat); Višnjevo (Budva); Novi Bar (Bar). |
| P055 | Vino Katunska nahija | PDO | katastarske opštine ≈ naselja | 15/16 | 142 | medium | 15 KO iz specifikacije u Podgorici, Danilovgradu i Nikšiću. Nije nađeno: Komani (Danilovgrad). |
| P056 | Vino Bjelopavlići | PDO | katastarske opštine ≈ naselja | 24/32 | 254 | medium | KO iz specifikacije. Isključenje gornjeg i srednjeg toka Zete nije digitalizovano (granica nije opisana dovoljno precizno). Nije nađeno: Bare (Danilovgrad); Martinići (Danilovgrad); Međeđe (Danilovgrad); Glizice (Danilovgrad); Podglavice (Danilovgrad); Podkraj (Danilovgrad); Vrela (Danilovgrad); Povija (Nikšić). |
| P057 | Vino Riječka nahija | PDO | katastarske opštine ≈ naselja | 17/18 | 67 | medium | 18 KO iz specifikacije + oaza Kosijeri (KO Đinovići). Nije nađeno: Mihailovići (Cetinje). |
| P058 | Vino Piperi | PDO | katastarske opštine ≈ naselja | 5/6 | 52 | medium | 6 KO iz specifikacije u Podgorici; 'Cerovca' = Cerovica. Nije nađeno: Cerovica (Podgorica). |
| P059 | Vino Kuči | PDO | katastarske opštine ≈ naselja | 15/15 | 101 | medium | 12 KO iz specifikacije; dio je od 2018. u opštini Tuzi, pa se traži u obje. |
| P060 | Vino Budvansko-barski subregion | PDO | katastarske opštine ≈ naselja | 33/35 | 167 | medium | KO iz specifikacije u Budvi i Baru; ostrva nijesu posebno dodata. Nije nađeno: Višnjevo (Budva); Novi Bar (Bar). |
| P061 | Vino Jadransko zaleđe | PDO | katastarske opštine ≈ naselja | 40/44 | 239 | low | KO iz specifikacije. Subregion čine oaze na višim visinama, ali zona ovdje obuhvata cijele KO, pa je mnogo veća od stvarnih vinograda. Nije nađeno: Hercegnovske Kruševice (Herceg Novi); Krivošije Donje (Kotor); Ledenice Donje (Kotor); Ledenice Gornje (Kotor). |
| P062 | Institutova lozova rakija | PGI | katastarske opštine ≈ naselja | 1/1 | 6 | low | Specifikacija nije javno dostupna; 'dio Lješkopolja' je predstavljen Thiessen ćelijom naselja Lješkopolje (Podgorica). |

## Teren proizvoda (`terrain`) i katuni (`katuni`)

CORINE Land Cover 2018 nije preuzet: EEA servisi vraćaju HTTP 503 (11. i 15. 12. 2026). Teren je zato **privremeno** iz OSM-a, a kolona `clc_equiv` čuva CORINE klasu koju zamjenjuje:

| CORINE | OSM oznaka |
|---|---|
| 221 vinogradi | landuse=vineyard |
| 222 voćnjaci | landuse=orchard (bez maslina) |
| 223 maslinjaci | landuse=orchard + trees/crop = olive |
| 231 i 321 pašnjaci i planinske livade | landuse=meadow, natural=grassland |

Provjera: OSM ima ukupno oko 2.950 ha vinograda, a Monstat za 2024. navodi 2.673 ha vinograda na plantažama (Biljna proizvodnja 2024, preliminarno), pa je ukupan iznos blizu. Raspored nije: u Crmnici i na primorju OSM ima malo ucrtanih vinograda. Maslinjaci (364 ha) su sigurno potcijenjeni; Monstat ne daje posebnu površinu maslinjaka. Kad CORINE bude dostupan, skripta se ponovo pokreće sa CORINE-om.

Katuni: 357 tačaka iz OSM-a (ime sadrži „katun“ ili place=hamlet/locality sa seasonal=yes). Eko-katuni (turistički) su označeni u `katun_type`.
