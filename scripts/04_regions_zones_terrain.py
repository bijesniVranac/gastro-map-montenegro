"""Gastronomic regions, origin zones and product "terrain" (prompt 4).

Run with the QGIS Python (OSGeo4W shell or the QGIS Python console):
    python scripts\\04_regions_zones_terrain.py

Inputs
  data/raw/osm/montenegro-latest.osm.pbf   settlement boundaries (admin_level 8),
                                            land use, katuns
  data/processed/gastro_map.gpkg            municipalities, osm_settlements, country_land, places
  data/processed/dem_32634.tif              elevation rules of the specifications
  data/processed/origin_zones.csv           zone text from the registers (prompt 1)

Outputs (all EPSG:32634, in gastro_map.gpkg)
  gastro_regions   5 regions built from municipalities; Bar and Cetinje are split
  origin_zones     one polygon per protected product with a territory (22 of 24)
  terrain          vineyards, orchards, olive groves, pastures and meadows
  katuni           summer mountain settlements (katuns) from OSM
  places.region    recomputed from gastro_regions
  data/processed/origin_zones_matching.csv  how every listed place name was matched
  data/processed/terrain_by_region.csv      hectares per class and region

How listed place names become polygons
  The specifications list cadastral municipalities (KO) or villages. There is no open
  cadastral layer, so a KO is approximated by the settlement of the same name:
  - Herceg Novi, Bar, Budva, Tivat and Zeta: OSM settlement boundaries (admin_level 8).
  - Everywhere else: Thiessen (Voronoi) cells around OSM village/town/city points,
    each cell clipped to its own municipality.
  A name found only as a hamlet takes the cell of the village it lies in.

CORINE Land Cover 2018 could not be downloaded (EEA services returned HTTP 503 on
2026-12-11 and 2026-12-15), so `terrain` is built from OSM land use and is
provisional. The CORINE class it stands in for is kept in `clc_equiv`.
"""

import csv
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

from osgeo import gdal, ogr, osr

ogr.UseExceptions()
gdal.UseExceptions()

ROOT = Path(r"C:/Users/User/OneDrive/QGIS_projekti/gastro_map_montenegro")
PROC = ROOT / "data/processed"
GPKG = str(PROC / "gastro_map.gpkg")
PBF = str(ROOT / "data/raw/osm/montenegro-latest.osm.pbf")
DEM = str(PROC / "dem_32634.tif")
TMP = PROC / "tmp"

SRS = osr.SpatialReference(); SRS.ImportFromEPSG(32634)
WGS = osr.SpatialReference(); WGS.ImportFromEPSG(4326); WGS.SetAxisMappingStrategy(0)
TO_UTM = osr.CoordinateTransformation(WGS, SRS)

POLYGON_MUNIS = {"Herceg Novi", "Bar", "Budva", "Tivat", "Zeta"}   # OSM admin_level 8 covers >90 %

# --------------------------------------------------------------------------------------
# Regions
# --------------------------------------------------------------------------------------
REGIONS = [
    # id, name_me, name_en
    ("R1", "Primorje i Boka", "Coast and Boka"),
    ("R2", "Skadarsko jezero i Crmnica", "Skadar Lake and Crmnica"),
    ("R3", "Katunska nahija i Njeguši", "Katunska nahija and Njeguši"),
    ("R4", "Središnja Crna Gora", "Central Montenegro"),
    ("R5", "Sjever", "North"),
]
REGION_OF_MUNI = {
    "Herceg Novi": "R1", "Kotor": "R1", "Tivat": "R1", "Budva": "R1", "Ulcinj": "R1",
    "Bar": "R1",          # split: Crmnica and Krajina go to R2
    "Cetinje": "R3",      # split: Riječka nahija goes to R2
    "Zeta": "R2",
    "Podgorica": "R4", "Danilovgrad": "R4", "Nikšić": "R4", "Tuzi": "R4",
}
NORTH = ["Plužine", "Šavnik", "Žabljak", "Pljevlja", "Bijelo Polje", "Mojkovac", "Kolašin",
         "Berane", "Andrijevica", "Petnjica", "Rožaje", "Plav", "Gusinje"]
for m in NORTH:
    REGION_OF_MUNI[m] = "R5"

REGION_NOTES = {
    "R1": "Opštine Herceg Novi, Kotor, Tivat, Budva i Ulcinj; od Bara samo primorska strana "
          "(naselja koja nijesu u vinogradarskom regionu Basen Skadarskog jezera).",
    "R2": "Opština Zeta; od Bara Crmnica i Krajina (naselja iz specifikacije vina 'Crnogorski basen "
          "Skadarskog jezera'); od Cetinja Riječka nahija (18 KO iz specifikacije vina 'Riječka nahija').",
    "R3": "Prijestonica Cetinje bez Riječke nahije (Njeguši, Cetinje, Cuce, Čevo, Bjelice, Ćeklići).",
    "R4": "Opštine Podgorica, Danilovgrad, Nikšić i Tuzi.",
    "R5": "13 sjevernih opština: " + ", ".join(NORTH) + ".",
}

# --------------------------------------------------------------------------------------
# Origin zones. Names are copied from the specifications (see origin_zones.csv);
# Roman numerals and spelling variants are handled by `name_keys`.
# --------------------------------------------------------------------------------------
NORTH13 = NORTH
KO = {
    "P048": {"Bar": ["Arbnež", "Limljani", "Bobovište", "Livari", "Boljevići", "Martići", "Braćeni",
                     "Orahovo", "Brčeli", "Ostros", "Brijege", "Ovtočići", "Bukovik", "Pinčići", "Ckla",
                     "Popratnice", "Dedići", "Seoca", "Donji Murići", "Sotonići", "Dupilo", "Tejani",
                     "Gluhi Do", "Godinje", "Tomići", "Trnovo", "Komarno", "Utrg", "Koštanjica",
                     "Virpazar", "Krnjice"]},
    "P049": {"Podgorica": ["Beri", "Bijelo Polje", "Bioče", "Blizna", "Brežine", "Budza", "Buronje",
                           "Cerovica", "Cijevna", "Crnci", "Cvilin", "Dajbabe", "Dinoša", "Doljani",
                           "Donja Gorica", "Donji Kokoti", "Donji Zatrijebač", "Draževina", "Đurkovići",
                           "Farmaci", "Fundaci", "Goljemadi", "Golubovci", "Gornji Zatrijebač", "Gostilj",
                           "Gradac", "Grbavci", "Gruda", "Hoti", "Klopot", "Liješnje", "Lutovo", "Mahala",
                           "Masline", "Mataguži", "Mrke", "Prelev Brijeg", "Podgorica", "Progonovići",
                           "Radeća", "Rijeka", "Rogami", "Stanjevića Rupa", "Stari Trabojin", "Tološi",
                           "Trmanje", "Ubli", "Velje Brdo", "Vranj", "Vranjina", "Vrbica", "Vuksanlekići"],
             "Tuzi": "*", "Zeta": "*"},
    "P050": {"Ulcinj": ["Bojke", "Brajša", "Bratica", "Briska Gora", "Darza", "Donji Štoj", "Fraskanjel",
                        "Gornji Štoj", "Klezna", "Kolomza", "Kravari", "Kruče", "Krute Ulcinjske",
                        "Krute Vladimirske", "Leskovac", "Lisna Bori", "Mide", "Pistula", "Rastiš", "Reč",
                        "Salč", "Sukobin", "Sveti Đorđe", "Šas", "Štodra", "Ulcinj", "Ulcinjsko Polje",
                        "Vladimir", "Zoganje"]},
    "P051": {"Podgorica": ["Baloči", "Beri", "Bezjovo", "Bijelo Polje", "Bioče", "Blizna", "Botun",
                           "Brežine", "Budza", "Buronje", "Cerovica", "Cijevna", "Crnci", "Cvilin", "Dajbabe",
                           "Dinoša", "Doljani", "Dolovi", "Donja Gorica", "Donji Kokoti", "Donji Zatrijebac",
                           "Draževina", "Đurkovići", "Farmaci", "Fundina", "Goljemadi", "Golubovci",
                           "Gornji Zatrijebac", "Gostilj", "Gradac", "Grbavci", "Gruda", "Hoti", "Klopot",
                           "Koći", "Kopilje", "Liješnje", "Lutovo", "Mahala", "Masline", "Metaguži", "Medun",
                           "Momče", "Mrke", "Orasi", "Pelev Brijeg", "Podgorica", "Progonovići", "Radeća",
                           "Rijeka", "Rogami", "Stanjevića Rupa", "Stari Trabojin", "Tološi", "Trmanje",
                           "Ubli", "Velje Brdo", "Vranj", "Vranjina", "Vrbica", "Vukovci", "Vuksanlekići"],
             "Tuzi": "*", "Zeta": "*",
             "Danilovgrad": ["Bandići", "Bare", "Brijestovo", "Ćurčići", "Ćurilac", "Danilovgrad",
                             "Donji Zagarač", "Glavica", "Glizice", "Gorica", "Gornji Zagarač", "Grbe", "Grlić",
                             "Jastreb", "Jelenak", "Kosić", "Kujava", "Martinići", "Međeđe", "Novo Selo",
                             "Pažići", "Podglavice", "Podkraj", "Ržišta", "Slap", "Slatina", "Spuž", "Vrela",
                             "Zagorak", "Zagreda"],
             "Bar": ["Arbnež", "Bobovište", "Boljevići", "Braćeni", "Brčeli", "Brijege", "Bukovik", "Ckla",
                     "Dedići", "Donji Murići", "Dupilo", "Gluhi Do", "Godinje", "Komarno", "Koštanjica",
                     "Krnjice", "Limljani", "Livari", "Martići", "Orahovo", "Ostros", "Ovtočići", "Pinčići",
                     "Popratnice", "Sotonići", "Seoca", "Tejani", "Tomići", "Trnovo", "Utrg", "Virpazar"],
             "Nikšić": ["Bogetići", "Drenovštica", "Milojevići", "Povija", "Stubica", "Stubički Kraj"],
             "Cetinje": ["Bobija", "Ceklin", "Čukovići", "Đinovići", "Dobrsko Selo", "Dodoši", "Drušići",
                         "Građani", "Ljubotinj", "Meterizi", "Mihailovići", "Prevlaka", "Riječani",
                         "Rijeka Crnojevića", "Rvaši", "Štitari", "Žabljak Crnojevića"],
             "Kolašin": ["Međuriječje", "Vlahovići", "Bulatovići"]},
    "P052": {"Nikšić": ["Nudo"]},
    "P053": {"Herceg Novi": ["Babunci", "Baošići", "Bijela", "Bijelske Kruševice", "Brguli", "Ćurići",
                             "Đenovići", "Herceg Novi", "Jošice", "Kameno", "Kumbor", "Kuti", "Mojdež", "Mokrine",
                             "Mrkovi", "Podi", "Radanovići", "Ratiševina", "Rose", "Sasovići", "Sutorina", "Topla",
                             "Trebesinj", "Zabrđe"],
             "Kotor": ["Dobrota", "Dub", "Glavati", "Glavatići", "Gorovići", "Kavač", "Kostanjica", "Kotor",
                       "Kovači", "Krimovice", "Kubasi", "Lastva", "Lješevići", "Mirac", "Morinj", "Muo",
                       "Nalježići", "Orahovac", "Pelinovo", "Perast", "Pobrđe", "Prčanj", "Prijeradi", "Risan",
                       "Šišići", "Škaljari", "Špiljari", "Stoliv", "Strp", "Lipci", "Sutvara", "Višnjevo",
                       "Vranovići", "Zagora"],
             "Tivat": ["Bogdašići", "Bogišići", "Donja Lastva", "Đuraševići", "Gornja Lastva", "Gošići",
                       "Krašići", "Lepetane", "Milovići", "Mrčevac", "Nikovići", "Radovići", "Tivat"]},
    "P055": {"Podgorica": ["Baloči", "Dolovi"],
             "Danilovgrad": ["Bandići", "Komani", "Ćurčići", "Donji Zagarač", "Gornji Zagarač", "Glavica",
                             "Kujava", "Novo Selo", "Ržišta", "Zagorak", "Zagreda"],
             "Nikšić": ["Bogetići", "Drenovštica", "Milojevići"]},
    "P056": {"Danilovgrad": ["Bare", "Brijestovo", "Ćurilac", "Danilovgrad", "Donji Zagarač", "Glavica",
                             "Gorica", "Grbe", "Grlić", "Jastreb", "Jelenak", "Kosić", "Kujava", "Martinići",
                             "Međeđe", "Glizice", "Novo Selo", "Pažići", "Podglavice", "Podkraj", "Ržišta",
                             "Slap", "Slatina", "Spuž", "Vrela", "Zagorak", "Zagreda"],
             "Nikšić": ["Bogetići", "Drenovštica", "Milojevići", "Povija", "Stubica"]},
    "P057": {"Cetinje": ["Bobija", "Ceklin", "Čukovići", "Đinovići", "Dobrsko Selo", "Dodoši", "Drušići",
                         "Građani", "Ljubotinj", "Meterizi", "Mihailovići", "Prevlaka", "Riječani",
                         "Rijeka Crnojevića", "Rvaši", "Štitari", "Žabljak Crnojevića", "Kosijeri"]},
    "P058": {"Podgorica": ["Blizna", "Radeća", "Seoca", "Crnci", "Kopilje", "Cerovica"]},
    "P059": {"Podgorica": ["Donji Zatrijebač", "Fundina", "Ubli", "Orahovo", "Koći", "Doljani", "Medun",
                           "Bezjovo", "Budza", "Vrbica", "Momče", "Cvilin"],
             "Tuzi": ["Donji Zatrijebač", "Fundina", "Koći"]},
    "P060": {"Budva": ["Bečići", "Brajići", "Budva", "Buljarica", "Kruševica", "Kuljače", "Maini",
                       "Petrovac", "Pobori", "Prijevor", "Reževići", "Sveti Stefan", "Tudorovići", "Višnjevo"],
             "Bar": ["Bartula", "Dabezići", "Dobra Voda", "Kunje", "Mala Gorana", "Mišići", "Novi Bar",
                     "Pečurice", "Pelinkovići", "Polje", "Stari Bar", "Šušanj", "Sutomore", "Tomba",
                     "Tuđemili", "Turčini", "Velja Gorana", "Velje Selo", "Zaljevo", "Zankovići", "Zupci"]},
    "P061": {"Herceg Novi": ["Babunci", "Bijelske Kruševice", "Hercegnovske Kruševice", "Kameno", "Mrkovi",
                             "Podi", "Radovanići", "Sasovići", "Kuti", "Mojdež", "Mokrine", "Sutorina", "Zabrđe"],
             "Kotor": ["Kavač", "Muo", "Orahovac", "Prčanj", "Krivošije Donje", "Ledenice Donje",
                       "Ledenice Gornje", "Morinj", "Škaljari", "Stoliv"],
             "Tivat": ["Bogdašići", "Gornja Lastva", "Mrčevac", "Krašići", "Lepetane", "Tivat"],
             "Budva": ["Buljarica", "Pobori", "Reževići", "Kruševica", "Maini"],
             "Bar": ["Bartula", "Dabezići", "Dobra Voda", "Pečurice", "Stari Bar", "Tuđemili", "Turčini",
                     "Velje Selo", "Zaljevo", "Zupci"]},
    "P062": {"Podgorica": ["Lješkopolje ili Lješko Polje"]},
}
# Crnogorsko primorje (PGI) = all KO of the coastal subregions plus the extra Kotor/Budva/Bar KO it lists.
KO["P054"] = defaultdict(list)
for pid in ("P050", "P053", "P060", "P061"):
    for m, names in KO[pid].items():
        KO["P054"][m] += [n for n in names if n not in KO["P054"][m]]
KO["P054"]["Bar"].append("Arbnež")
KO["P054"] = dict(KO["P054"])

NJEGUSI = ["Dugi Do", "Erakovići", "Raićevići", "Kopito", "Vrba", "Mali Zalazi", "Velji Zalazi",
           "Zalazi", "Žanjev Do", "Mirac", "Majstori", "Bukovica", "Podi", "Velji Kraj", "Čavori",
           "Krstac", "Njeguši"]

ZONES = {
    # pid: (method, settings, confidence, assumptions_me)
    "P001": ("munis", {"munis": NORTH13, "elev": (550, 2000)}, "medium",
             "Cijela teritorija 13 opština između 550 i 2.000 m (DEM 100 m). Specifikacija kaže "
             "'cijela teritorija ili dio', pa je zona gornja granica."),
    "P003": ("munis", {"munis": NORTH13, "elev": (550, 2000)}, "medium",
             "Isto kao goveđa pršuta: 13 opština, 550–2.000 m."),
    "P002": ("p002", {"elev": (500, None)}, "medium",
             "Naselja sa spiska specifikacije, nađena u opštinama Cetinje, Nikšić, Danilovgrad, Podgorica i Bar; "
             "kad isto ime postoji u više opština, uzeto je ono najbliže Cetinju, a naselja dalja od 35 km od "
             "Cetinja nijesu uzeta (Stara Crna Gora, četiri nahije). "
             "Samo iznad 500 m; zona Njeguškog pršuta je isključena."),
    "P004": ("njegusi", {"elev": (500, None)}, "medium",
             "Sela i zaseoci Njeguša sa spiska. Granica naselja je Thiessen ćelija oko tačke "
             "sela iz OSM-a ili GeoNames-a, jer granice katastarskih opština nijesu javno dostupne. Zalazi, "
             "Mirac i Čavori su po OSM granici u opštini Kotor (Majstori, Mirac i Čavori su na južnim padinama "
             "Lovćena); uključeni su jer ih spisak navodi. Naselja istog imena dalja od 12 km od Njeguša su "
             "druga sela i nijesu uzeta (npr. Podi u Krivošijama). Ćelije sela iznad Kotora se spuštaju do "
             "obale Boke, pa je zona ograničena na > 500 m: sva navedena sela su na Lovćenu i Njeguškoj "
             "visoravni (najniže, Mirac, na 620–670 m prema specifikaciji vina Jadransko zaleđe)."),
    "P011": ("munis", {"munis": ["Pljevlja"]}, "high", "Cijela opština Pljevlja (OSM granica)."),
    "P012": ("munis", {"munis": ["Kolašin", "Mojkovac"]}, "low",
             "Cijele opštine Kolašin i Mojkovac. Specifikacija ograničava zonu na 17 mjesnih zajednica čija "
             "imena nijesmo našli, pa je zona veća od stvarne."),
    "P015": ("munis", {"munis": ["Žabljak", "Plužine", "Šavnik"]}, "high",
             "Cijele opštine Žabljak, Plužine i Šavnik."),
    "P048": ("ko", {}, "medium", "KO iz specifikacije; 'Bar' na spisku je ime opštine, nije uzeto. "
             "Granice su OSM granice naselja Bara."),
    "P049": ("ko", {}, "medium", "KO iz specifikacije u Podgorici + cijele opštine Tuzi i Zeta. "
             "'Podgorica I–III' su spojene u naselje Podgorica."),
    "P050": ("ko", {}, "medium", "KO iz specifikacije, Thiessen ćelije naselja u Ulcinju."),
    "P051": ("ko", {}, "medium", "KO iz specifikacije u 6 opština + cijele opštine Tuzi i Zeta. "
             "Oaze (Vranjina, ostrva...) su unutar navedenih KO."),
    "P052": ("ko", {}, "low", "Specifikacija imenuje četiri oaze, ali ne daje granicu; uzeta je Thiessen "
             "ćelija sela Nudo (opština Nikšić)."),
    "P053": ("ko", {}, "medium", "KO iz specifikacije; 'Kotor I/II', 'Risan I/II' itd. spojeni u jedno naselje. "
             "'Strp-Lipci' razdvojeno na Strp i Lipci."),
    "P054": ("ko", {}, "medium", "Unija KO subregiona Boka, Budva-Bar, Ulcinj i Jadransko zaleđe (svi su "
             "na spisku regiona Crnogorsko primorje)."),
    "P055": ("ko", {}, "medium", "15 KO iz specifikacije u Podgorici, Danilovgradu i Nikšiću."),
    "P056": ("ko", {}, "medium", "KO iz specifikacije. Isključenje gornjeg i srednjeg toka Zete nije "
             "digitalizovano (granica nije opisana dovoljno precizno)."),
    "P057": ("ko", {}, "medium", "18 KO iz specifikacije + oaza Kosijeri (KO Đinovići)."),
    "P058": ("ko", {}, "medium", "6 KO iz specifikacije u Podgorici; 'Cerovca' = Cerovica."),
    "P059": ("ko", {}, "medium", "12 KO iz specifikacije; dio je od 2018. u opštini Tuzi, pa se traži u obje."),
    "P060": ("ko", {}, "medium", "KO iz specifikacije u Budvi i Baru; ostrva nijesu posebno dodata."),
    "P061": ("ko", {}, "low", "KO iz specifikacije. Subregion čine oaze na višim visinama, ali zona ovdje "
             "obuhvata cijele KO, pa je mnogo veća od stvarnih vinograda."),
    "P062": ("ko", {}, "low", "Specifikacija nije javno dostupna; 'dio Lješkopolja' je predstavljen Thiessen "
             "ćelijom naselja Lješkopolje (Podgorica)."),
}

ROMAN = re.compile(r"\b(i{1,3}|l{1,3}|iv)\b")
# Cyrillic letters that look Latin, as found in some OSM names ("Zоganje", "Аmbula")
LOOKALIKE = str.maketrans("аеорсхукмтнвАЕОРСХУКМТНВ", "aeopcxykmthbAEOPCXYKMTHB")
PREFIX = re.compile(r"^(donji|donja|donje|gornji|gornja|gornje|velji|velja|veliki|velika|mali|mala)\s+")


def strip_acc(s):
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c)).replace("đ", "dj")


def name_keys(name):
    """Normalised keys for a place name: exact (with diacritics) and without diacritics."""
    s = (name or "").translate(LOOKALIKE).lower().replace("„", "").replace("“", "").replace('"', "")
    s = re.sub(r"\(.*?\)", " ", s)
    s = ROMAN.sub(" ", s)
    s = re.sub(r"[^\w ]", " ", s)
    s = " ".join(s.split())
    return s, strip_acc(s)


def variants_of(name):
    """'A ili B' and bilingual OSM names 'Darza - Darzë' give several variants."""
    return [v.strip() for v in re.split(r"\bili\b| - ", name) if v.strip()]


# --------------------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------------------
def read_layer(name, fields):
    ds = ogr.Open(GPKG)
    out = []
    for f in ds.GetLayerByName(name):
        out.append(({k: f.GetField(k) for k in fields}, f.GetGeometryRef().Clone()))
    return out


def union(geoms):
    geoms = [g for g in geoms if g is not None and not g.IsEmpty()]
    if not geoms:
        return None
    coll = ogr.Geometry(ogr.wkbGeometryCollection)
    for g in geoms:
        coll.AddGeometry(g)
    return coll.UnaryUnion()


def polys_only(g):
    """Keep polygon parts only (intersections can return lines/points)."""
    if g is None or g.IsEmpty():
        return None
    t = ogr.GT_Flatten(g.GetGeometryType())
    if t == ogr.wkbPolygon:
        return ogr.ForceToMultiPolygon(g)
    if t == ogr.wkbMultiPolygon:
        return g
    if t == ogr.wkbGeometryCollection:
        mp = ogr.Geometry(ogr.wkbMultiPolygon)
        for i in range(g.GetGeometryCount()):
            p = polys_only(g.GetGeometryRef(i))
            if p:
                for j in range(p.GetGeometryCount()):
                    mp.AddGeometry(p.GetGeometryRef(j))
        return mp if mp.GetGeometryCount() else None
    return None


def clean(g, tol=0):
    g = polys_only(g)
    if g is None:
        return None
    g = g.Buffer(0)
    if tol:
        g = g.SimplifyPreserveTopology(tol)
    return polys_only(g)


def write_layer(name, geom_type, fields, rows):
    ds = ogr.Open(GPKG, 1)
    if ds.GetLayerByName(name) is not None:
        ds.DeleteLayer(name)
    lyr = ds.CreateLayer(name, SRS, geom_type, options=["GEOMETRY_NAME=geom", "FID=fid"])
    for fname, ftype in fields:
        lyr.CreateField(ogr.FieldDefn(fname, ftype))
    lyr.StartTransaction()
    for attrs, geom in rows:
        f = ogr.Feature(lyr.GetLayerDefn())
        for k, v in attrs.items():
            if v is not None:
                f.SetField(k, v)
        if geom is not None:
            if geom_type == ogr.wkbMultiPolygon:
                geom = ogr.ForceToMultiPolygon(geom)
            f.SetGeometry(geom)
        lyr.CreateFeature(f)
    lyr.CommitTransaction()
    ds = None


def tags_of(other):
    return dict(re.findall(r'"((?:[^"\\]|\\.)*)"=>"((?:[^"\\]|\\.)*)"', other or ""))


# --------------------------------------------------------------------------------------
# 1. Read base data and OSM
# --------------------------------------------------------------------------------------
print("1. Reading base data and OSM ...")
land = read_layer("country_land", ["name"])[0][1]
munis = {a["name_me"]: g.Intersection(land) for a, g in read_layer("municipalities", ["name_me"])}
settl = [(a["name"], a["place"], g) for a, g in read_layer("osm_settlements", ["name", "place"]) if a["name"]]


def muni_of(pt):
    for m, g in munis.items():
        if pt.Within(g):
            return m
    return None


gdal.SetConfigOption("OGR_INTERLEAVED_READING", "YES")
src = gdal.OpenEx(PBF)
adm8, landuse, katun_raw, other_places = [], [], [], []
settl_ids = set()
LU_CLASS = {"vineyard": ("221", "vinogradi", "vineyards")}
while True:
    f, l = src.GetNextFeature()
    if f is None:
        break
    ln = l.GetName()
    if ln == "multipolygons":
        b, lu, nat = f.GetField("boundary"), f.GetField("landuse"), f.GetField("natural")
        t = None
        if b == "administrative" and f.GetField("admin_level") == "8":
            t = "adm8"
        elif lu in ("vineyard", "orchard", "meadow") or nat == "grassland":
            t = "lu"
        name = f.GetField("name") or ""
        if t is None and "katun" not in name.lower():
            continue
        g = f.GetGeometryRef().Clone(); g.Transform(TO_UTM)
        tags = tags_of(f.GetField("other_tags"))
        if t == "adm8":
            adm8.append((name, g))
        elif t == "lu":
            if lu == "vineyard":
                cls = ("221", "Vinogradi", "Vineyards")
            elif lu == "orchard":
                crop = (tags.get("trees", "") + tags.get("crop", "") + tags.get("produce", "")).lower()
                cls = ("223", "Maslinjaci", "Olive groves") if "oliv" in crop else ("222", "Voćnjaci", "Orchards")
            else:
                if nat in ("bare_rock", "scree", "scrub", "wetland", "heath", "wood"):
                    continue
                cls = ("231/321", "Pašnjaci i planinske livade", "Pastures and mountain meadows")
            landuse.append((cls, lu or "", nat or "", f.GetField("osm_id") or f.GetField("osm_way_id"), g))
        if "katun" in name.lower():
            katun_raw.append((name, f.GetField("osm_id") or f.GetField("osm_way_id"), "polygon",
                              tags.get("place", ""), g.Centroid()))
    elif ln == "points":
        name = f.GetField("name") or ""
        place = f.GetField("place") or ""
        tags = tags_of(f.GetField("other_tags"))
        if name and place in ("locality", "isolated_dwelling", "neighbourhood", "suburb", "quarter", "square"):
            gp = f.GetGeometryRef().Clone(); gp.Transform(TO_UTM)
            other_places.append((name, place, gp))
        if "katun" in name.lower() or tags.get("katun") or (
                place in ("hamlet", "isolated_dwelling", "locality") and tags.get("seasonal") in ("yes", "summer")):
            g = f.GetGeometryRef().Clone(); g.Transform(TO_UTM)
            katun_raw.append((name, f.GetField("osm_id"), "point", place, g))
src = None

# GeoNames populated places: second gazetteer for villages that OSM maps poorly (e.g. Danilovgrad)
geonames = []
GEONAMES = ROOT / "data/raw/geonames/ME.txt"
if GEONAMES.exists():
    for line in open(GEONAMES, encoding="utf-8"):
        c = line.rstrip("\n").split("\t")
        if c[6] == "P" or (c[6] == "L" and c[7] in ("AREA", "LCTY")):
            g = ogr.Geometry(ogr.wkbPoint); g.AddPoint_2D(float(c[5]), float(c[4])); g.Transform(TO_UTM)
            geonames.append((c[1], "geonames_" + c[7].lower(), g))
print(f"   GeoNames points: {len(geonames)}")
print(f"   admin_level 8: {len(adm8)}, land use polygons: {len(landuse)}, katun candidates: {len(katun_raw)}")

# --------------------------------------------------------------------------------------
# 2. Settlement units: OSM boundaries where they exist, Thiessen cells elsewhere
# --------------------------------------------------------------------------------------
print("2. Settlement units ...")
units = defaultdict(list)          # muni -> [(name, place, geom, method)]
for name, g in adm8:
    c = g.PointOnSurface()
    m = muni_of(c)
    if m in POLYGON_MUNIS:
        gi = clean(g.Intersection(munis[m]))
        if gi:
            units[m].append((name, "boundary", gi, "osm_boundary"))

# Generators: villages, towns and cities, plus hamlets whose name is listed in a zone
# (many listed KO are mapped only as hamlets, e.g. most of Danilovgrad).
listed = defaultdict(set)
for pid, per_muni in KO.items():
    for m, names in per_muni.items():
        if names != "*":
            for n in names:
                for v in variants_of(n):
                    listed[m].update(name_keys(v))
for n in NJEGUSI:
    listed["Cetinje"].update(name_keys(n)); listed["Kotor"].update(name_keys(n))
_p002 = [n.strip(" .\u201e\u201c\"") for n in
         next(r for r in csv.DictReader(open(PROC / "origin_zones.csv", encoding="utf-8-sig"))
              if r["product_id"] == "P002")["zone_description_me"].split("Naselja:")[1].split(",")]
for n in _p002:
    for v in re.split(r"\bili\b", n):
        for m in ("Cetinje", "Nikšić", "Danilovgrad", "Podgorica", "Bar"):
            listed[m].update(name_keys(v))
for m in ("Tuzi", "Zeta"):
    listed[m] |= listed["Podgorica"]
gens = []
osm_keys = defaultdict(set)
for n, p, g in settl + other_places:
    osm_keys[muni_of(g)].update(k for v in variants_of(n) for k in name_keys(v))
# GeoNames points are used only for listed names that OSM does not have in that municipality
gn_extra = []
for n, p, g in geonames:
    m = muni_of(g)
    keys = set(name_keys(n))
    if m and keys & listed[m] and not keys & osm_keys[m]:
        gn_extra.append((n, p, g))
print(f"   GeoNames points added for listed names: {len(gn_extra)}")
for n, p, g in settl + other_places + gn_extra:
    if p in ("village", "town", "city"):
        gens.append((n, p, g))
    else:
        m = muni_of(g)
        keys = {k for v in variants_of(n) for k in name_keys(v)}
        keys |= {PREFIX.sub("", k) for k in keys}          # "Donja Klezna" counts for "Klezna"
        if m and m not in POLYGON_MUNIS and keys & listed[m]:
            gens.append((n, p, g))
mp = ogr.Geometry(ogr.wkbMultiPoint)
for _, _, g in gens:
    mp.AddGeometry(g)
env = land.Buffer(20000)
import shapely
from shapely import wkb as swkb
vor = shapely.voronoi_polygons(swkb.loads(bytes(mp.ExportToWkb())),
                               extend_to=swkb.loads(bytes(env.ExportToWkb())))
cells = [ogr.CreateGeometryFromWkb(c.wkb) for c in vor.geoms]
for n, p, g in gens:
    m = muni_of(g)
    if m is None or m in POLYGON_MUNIS:
        continue
    gx, gy = g.GetX(), g.GetY()
    for c in cells:
        e = c.GetEnvelope()
        if e[0] <= gx <= e[1] and e[2] <= gy <= e[3] and g.Within(c):
            gi = clean(c.Intersection(munis[m]))
            if gi:
                units[m].append((n, p, gi, "thiessen"))
            break
for m in munis:
    if m not in POLYGON_MUNIS:
        # Parts of a municipality not reached by any cell (cells clipped away) are ignored.
        pass
print("   units per municipality:", {m: len(v) for m, v in units.items()})

unit_index = defaultdict(list)     # (muni, key) -> unit
for m, us in units.items():
    for u in us:
        for k in {k for v in variants_of(u[0]) for k in name_keys(v)}:
            unit_index[(m, k)].append(u)
point_index = defaultdict(list)    # (muni, key) -> settlement points (any place type)
for n, p, g in settl + other_places + gn_extra:
    m = muni_of(g)
    for k in {k for v in variants_of(n) for k in name_keys(v)}:
        point_index[(m, k)].append((n, p, g))


# Some specifications predate the new municipalities Tuzi (2018) and Zeta (2022).
MUNI_FALLBACK = {"Podgorica": ["Tuzi", "Zeta"], "Tuzi": ["Podgorica"]}
base_index = defaultdict(list)     # (muni, base key) -> units ("Donja Klezna" -> "klezna")
prefix_index = defaultdict(list)   # (muni, first word(s)) -> units ("Petrovac na Moru")
for m, us in units.items():
    for u in us:
        for v in variants_of(u[0]):
            k = name_keys(v)[0]
            b = PREFIX.sub("", k)
            if b != k:
                base_index[(m, b)].append(u)
            for i in range(1, len(k.split())):
                prefix_index[(m, " ".join(k.split()[:i]))].append(u)


def _find_in(name, muni):
    variants = variants_of(name)
    for v in variants:
        for k in name_keys(v):
            if unit_index.get((muni, k)):
                u = unit_index[(muni, k)][0]
                return u[2], f"{u[3]}:{u[0]}"
    for v in variants:
        for k in name_keys(v):
            pts = point_index.get((muni, k))
            if pts:
                rank = {"city": 0, "town": 1, "village": 2, "hamlet": 3}
                n, p, g = sorted(pts, key=lambda x: rank.get(x[1], 4))[0]
                for u in units.get(muni, []):
                    if g.Within(u[2]):
                        return u[2], f"{p} '{n}' in {u[3]}:{u[0]}"
    for v in variants:
        k = name_keys(v)[0]
        if base_index.get((muni, k)):          # "Klezna" -> Donja + Gornja Klezna
            us = base_index[(muni, k)]
            return union([u[2] for u in us]), "all of: " + ", ".join(u[0] for u in us)
        if prefix_index.get((muni, k)):        # "Petrovac" -> "Petrovac na Moru"
            u = prefix_index[(muni, k)][0]
            return u[2], f"longer name: {u[0]}"
    return None, "not found"


def find_unit(name, muni):
    """Return (unit geometry, how) for a listed name inside one municipality, or (None, 'not found')."""
    for m in [muni] + MUNI_FALLBACK.get(muni, []):
        g, how = _find_in(name, m)
        if g is None:
            base = PREFIX.sub("", name.strip().lower())    # "Donji Zagarač" -> "Zagarač"
            if base != name.strip().lower():
                g, how = _find_in(base, m)
                how = "base name: " + how
        if g is not None:
            return g, how + ("" if m == muni else f" (opština {m})")
    return None, "not found"


# --------------------------------------------------------------------------------------
# 3. DEM masks (100 m)
# --------------------------------------------------------------------------------------
print("3. Elevation masks ...")
TMP.mkdir(exist_ok=True)
dem100 = str(TMP / "dem_100m.tif")
gdal.Warp(dem100, DEM, xRes=100, yRes=100, resampleAlg="average", dstNodata=-9999)
_mask_cache = {}


def elev_mask(lo, hi):
    key = (lo, hi)
    if key in _mask_cache:
        return _mask_cache[key]
    d = gdal.Open(dem100)
    arr = d.GetRasterBand(1).ReadAsArray()
    ok = (arr >= lo) if lo is not None else (arr > -1000)
    if hi is not None:
        ok &= arr <= hi
    mem = gdal.GetDriverByName("MEM").Create("", d.RasterXSize, d.RasterYSize, 1, gdal.GDT_Byte)
    mem.SetGeoTransform(d.GetGeoTransform()); mem.SetProjection(d.GetProjection())
    b = mem.GetRasterBand(1); b.WriteArray(ok.astype("uint8"))
    gdal.SieveFilter(b, None, b, 25, 8)
    vds = ogr.GetDriverByName("Memory").CreateDataSource("m")
    vl = vds.CreateLayer("m", SRS, ogr.wkbPolygon)
    vl.CreateField(ogr.FieldDefn("v", ogr.OFTInteger))
    gdal.Polygonize(b, b, vl, 0)
    g = clean(union([f.GetGeometryRef().Clone() for f in vl]), 50)
    _mask_cache[key] = g
    return g


# --------------------------------------------------------------------------------------
# 4. Regions
# --------------------------------------------------------------------------------------
print("4. Regions ...")
bar_lake = set(name_keys(n)[0] for n in KO["P051"]["Bar"] + KO["P048"]["Bar"])
bar_coast = set(name_keys(n)[0] for n in KO["P060"]["Bar"] + KO["P061"]["Bar"]) - bar_lake
coast = union([g for _, g in read_layer("osm_coastline", ["osm_id"])])
bar_r2 = []
region_log = []
for name, _, g, _ in units["Bar"]:
    if name_keys(name)[0] in bar_lake:
        bar_r2.append(g); region_log.append(("Bar", name, "R2", "u spisku KO Basena Skadarskog jezera"))
    elif name_keys(name)[0] in bar_coast:
        region_log.append(("Bar", name, "R1", "u spisku KO Budvansko-barskog subregiona / Jadranskog zaleđa"))
    else:
        # Settlements not named in the wine lists: behind the coastal ridge -> lake side.
        far = g.PointOnSurface().Distance(coast) > 5500
        if far:
            bar_r2.append(g)
        region_log.append(("Bar", name, "R2" if far else "R1",
                           "nije na spisku; " + ("> 5,5 km od obale" if far else "uz obalu")))
cet_r2 = []
for n in KO["P057"]["Cetinje"]:
    g, how = find_unit(n, "Cetinje")
    if g:
        cet_r2.append(g)
    region_log.append(("Cetinje", n, "R2" if g else "?", how))

bar_r2g = clean(union(bar_r2).Intersection(munis["Bar"]))
cet_r2g = clean(union(cet_r2).Intersection(munis["Cetinje"]))
parts = defaultdict(list)
for m, g in munis.items():
    r = REGION_OF_MUNI[m]
    if m == "Bar":
        parts["R2"].append(bar_r2g); parts["R1"].append(munis[m].Difference(bar_r2g))
    elif m == "Cetinje":
        parts["R2"].append(cet_r2g); parts["R3"].append(munis[m].Difference(cet_r2g))
    else:
        parts[r].append(g)
region_geom = {}
rows = []
for rid, me, en in REGIONS:
    g = clean(union(parts[rid]))
    # drop slivers left by the splits
    mp2 = ogr.Geometry(ogr.wkbMultiPolygon)
    for i in range(g.GetGeometryCount()):
        p = g.GetGeometryRef(i)
        if p.GetArea() > 5e5:
            mp2.AddGeometry(p)
    g = clean(mp2)
    region_geom[rid] = g
    ms = sorted(m for m, r in REGION_OF_MUNI.items() if r == rid)
    if rid == "R2":
        ms = sorted(set(ms) | {"Bar (dio)", "Cetinje (dio)"})
    if rid == "R1":
        ms = [m if m != "Bar" else "Bar (dio)" for m in ms]
    if rid == "R3":
        ms = ["Cetinje (dio)"]
    rows.append(({"region_id": rid, "name_me": me, "name_en": en, "municipalities": "; ".join(ms),
                  "boundary_note_me": REGION_NOTES[rid], "area_km2": round(g.GetArea() / 1e6, 1)}, g))
write_layer("gastro_regions", ogr.wkbMultiPolygon,
            [("region_id", ogr.OFTString), ("name_me", ogr.OFTString), ("name_en", ogr.OFTString),
             ("municipalities", ogr.OFTString), ("boundary_note_me", ogr.OFTString),
             ("area_km2", ogr.OFTReal)], rows)
for a, _ in rows:
    print(f"   {a['region_id']} {a['name_me']}: {a['area_km2']} km²")

# --------------------------------------------------------------------------------------
# 5. Origin zones
# --------------------------------------------------------------------------------------
print("5. Origin zones ...")
zone_text = {r["product_id"]: r for r in csv.DictReader(open(PROC / "origin_zones.csv", encoding="utf-8-sig"))}
match_rows = []
zone_geom = {}


def ko_zone(pid):
    geoms, found, missing = [], [], []
    for m, names in KO[pid].items():
        if names == "*":
            geoms.append(munis[m]); found.append(f"{m} (cijela opština)")
            match_rows.append((pid, m, "*", "cijela opština"))
            continue
        for n in names:
            g, how = find_unit(n, m)
            match_rows.append((pid, m, n, how))
            if g:
                geoms.append(g); found.append(n)
            else:
                missing.append(f"{n} ({m})")
    return clean(union(geoms)), found, missing


cetinje_pt = [g for n, p, g in settl if n == "Cetinje" and p in ("town", "city")][0]
njegusi_pt = ogr.Geometry(ogr.wkbPoint); njegusi_pt.AddPoint_2D(18.8102, 42.4339); njegusi_pt.Transform(TO_UTM)
for pid in sorted(ZONES, key=lambda p: (p != "P004", p)):        # P004 first (P002 excludes it)
    method, cfg, conf, note = ZONES[pid]
    found, missing = [], []
    if method == "munis":
        g = clean(union([munis[m] for m in cfg["munis"]]))
        found = cfg["munis"]
    elif method == "ko":
        g, found, missing = ko_zone(pid)
    elif method == "njegusi":
        geoms = []
        for n in NJEGUSI:
            gg, how = find_unit(n, "Cetinje")
            mm = "Cetinje"
            if gg is None:          # Zalazi, Mirac and Čavori lie across the line, in Kotor
                gg, how = find_unit(n, "Kotor"); mm = "Kotor"
            if gg is not None and gg.Distance(njegusi_pt) > 12000:
                gg, how = None, f"not found (homonym {how} is > 12 km from Njeguši)"
            match_rows.append((pid, mm if gg else "Cetinje", n, how))
            (geoms.append(gg), found.append(n)) if gg else missing.append(n)
        g = clean(union(geoms))
    elif method == "p002":
        names = zone_text["P002"]["zone_description_me"].split("Naselja:")[1]
        names = [n.strip(" .\u201e\u201c\"") for n in names.split(",") if n.strip()]
        geoms = []
        for n in names:
            best = None
            for m in ("Cetinje", "Nikšić", "Danilovgrad", "Podgorica", "Bar"):
                gg, how = find_unit(n, m)
                if gg and gg.Centroid().Distance(cetinje_pt) > 35000:
                    gg = None          # same name far from Old Montenegro: a different village
                if gg:
                    d = gg.Centroid().Distance(cetinje_pt)
                    if best is None or d < best[0]:
                        best = (d, gg, m, how)
            if best:
                geoms.append(best[1]); found.append(n)
                match_rows.append((pid, best[2], n, best[3]))
            else:
                missing.append(n); match_rows.append((pid, "", n, "not found"))
        g = clean(union(geoms))
        g = clean(g.Difference(zone_geom["P004"]))
    if g is None:
        print(f"   {pid}: no geometry (nothing matched)")
        ZONES[pid] = (method, cfg, conf, note, found, missing)
        continue
    if "elev" in cfg:
        g = clean(g.Intersection(elev_mask(*cfg["elev"])))
    zone_geom[pid] = clean(g.Intersection(land), 25)
    print(f"   {pid}: {len(found)} found, {len(missing)} missing, {zone_geom[pid].GetArea() / 1e6:.0f} km²")
    ZONES[pid] = (method, cfg, conf, note, found, missing)

zrows = []
for pid in sorted(ZONES):
    method, cfg, conf, note, found, missing = ZONES[pid]
    if pid not in zone_geom:
        continue
    zt = zone_text[pid]
    elev = cfg.get("elev")
    zrows.append(({
        "product_id": pid, "name_me": zt["name_me"], "protection_status": zt["protection_status"],
        "zone_type": {"munis": "opštine", "ko": "katastarske opštine ≈ naselja",
                      "njegusi": "sela", "p002": "naselja"}[method],
        "elevation_rule": (f"{elev[0]}–{elev[1]} m" if elev and elev[1] else f"> {elev[0]} m") if elev else None,
        "confidence": conf, "assumptions_me": note,
        "n_listed": len(found) + len(missing), "n_matched": len(found),
        "unmatched": "; ".join(missing) if missing else None,
        "basis": zt["basis"], "source_url": zt["source_url"],
        "area_km2": round(zone_geom[pid].GetArea() / 1e6, 1),
    }, zone_geom[pid]))
write_layer("origin_zones", ogr.wkbMultiPolygon,
            [("product_id", ogr.OFTString), ("name_me", ogr.OFTString), ("protection_status", ogr.OFTString),
             ("zone_type", ogr.OFTString), ("elevation_rule", ogr.OFTString), ("confidence", ogr.OFTString),
             ("assumptions_me", ogr.OFTString), ("n_listed", ogr.OFTInteger), ("n_matched", ogr.OFTInteger),
             ("unmatched", ogr.OFTString), ("basis", ogr.OFTString), ("source_url", ogr.OFTString),
             ("area_km2", ogr.OFTReal)], zrows)
with open(PROC / "origin_zones_matching.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["product_id", "municipality", "listed_name", "matched_as"])
    w.writerows(match_rows)
    for r in region_log:
        w.writerow(["REGION", r[0], r[1], f"{r[2]}: {r[3]}"])

# --------------------------------------------------------------------------------------
# 6. Terrain (OSM stand-in for CORINE) and hectares per region
# --------------------------------------------------------------------------------------
print("6. Terrain ...")
trows = []
stats = defaultdict(float)
for (code, me, en), lu, nat, oid, g in landuse:
    g = clean(g)
    if g is None:
        continue
    g = clean(g.Intersection(land))
    if g is None:
        continue
    reg = None
    for rid, rg in region_geom.items():
        if g.Intersects(rg):
            inter = g.Intersection(rg)
            stats[(code, rid)] += inter.GetArea() / 1e4
            if reg is None or inter.GetArea() > g.GetArea() / 2:
                reg = rid
    trows.append(({"clc_equiv": code, "class_me": me, "class_en": en, "osm_tag": f"landuse={lu}" if lu else f"natural={nat}",
                   "osm_id": oid, "region_id": reg, "area_ha": round(g.GetArea() / 1e4, 2),
                   "source": "OSM (provizorno, umjesto CORINE 2018)"}, g))
write_layer("terrain", ogr.wkbMultiPolygon,
            [("clc_equiv", ogr.OFTString), ("class_me", ogr.OFTString), ("class_en", ogr.OFTString),
             ("osm_tag", ogr.OFTString), ("osm_id", ogr.OFTString), ("region_id", ogr.OFTString),
             ("area_ha", ogr.OFTReal), ("source", ogr.OFTString)], trows)
with open(PROC / "terrain_by_region.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["region_id", "region_me", "vineyards_ha", "olive_groves_ha", "orchards_ha", "pastures_meadows_ha"])
    for rid, me, _ in REGIONS:
        vals = [round(stats[(c, rid)]) for c in ("221", "223", "222", "231/321")]
        w.writerow([rid, me] + vals)
        print(f"   {me}: vinogradi {vals[0]} ha, maslinjaci {vals[1]} ha, voćnjaci {vals[2]} ha, pašnjaci {vals[3]} ha")

# --------------------------------------------------------------------------------------
# 7. Katuns
# --------------------------------------------------------------------------------------
print("7. Katuns ...")
krows, seen = [], []
for name, oid, kind, place, g in katun_raw:
    if not land.Contains(g):
        continue
    if any(n == name and g.Distance(s) < 500 for n, s in seen):
        continue
    seen.append((name, g))
    eco = bool(re.search(r"eko|etno|eco", name, re.I))
    krows.append(({"name": name, "osm_id": str(oid), "osm_place": place, "katun_type": "eko-katun (turistički)" if eco else "katun",
                   "municipality": muni_of(g), "region_id": next((r for r, rg in region_geom.items() if g.Within(rg)), None),
                   "source": "OSM"}, g))
write_layer("katuni", ogr.wkbPoint,
            [("name", ogr.OFTString), ("osm_id", ogr.OFTString), ("osm_place", ogr.OFTString),
             ("katun_type", ogr.OFTString), ("municipality", ogr.OFTString), ("region_id", ogr.OFTString),
             ("source", ogr.OFTString)], krows)
print(f"   {len(krows)} katuns")

# --------------------------------------------------------------------------------------
# 8. places.region from the region polygons
# --------------------------------------------------------------------------------------
print("8. places.region ...")
en_of = {rid: en for rid, _, en in REGIONS}
ds = ogr.Open(GPKG, 1)
pl = ds.GetLayerByName("places")
changed = defaultdict(int)
pl.StartTransaction()
for f in pl:
    g = f.GetGeometryRef()
    rid = next((r for r, rg in region_geom.items() if g.Within(rg)), None)
    if rid is None:   # points on the shoreline: nearest region
        rid = min(region_geom, key=lambda r: region_geom[r].Distance(g))
    new = en_of[rid]
    if f.GetField("region") != new:
        changed[(f.GetField("region"), new)] += 1
        f.SetField("region", new)
        pl.SetFeature(f)
pl.CommitTransaction()
ds = None
for k, v in changed.items():
    print(f"   {k[0]} -> {k[1]}: {v}")
print("Done.")
