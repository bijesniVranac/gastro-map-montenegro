"""Gastronomic calendar (prompt 5).

Run with any Python 3 (standard library only):
    python scripts\\05_calendar.py

Inputs
  data/processed/products.csv   season_months filled from the FAO Atlas (prompt 1)

Outputs
  data/processed/calendar.csv   long table: one row per month and item
  output/calendar_page2.svg     12 months x categories, for page 2 of the print map
                                (PNG is made from the SVG with headless Edge, see bottom)

Three kinds of items
  product   products.csv rows with season_months (production or serving season per Atlas)
  activity  seasonal work: grape and olive harvest, katuns, blueberries, fish, rakija
  festival  gastronomic festivals; date_text says "obično u <mjesec>" unless a source
            gives the date of the 2026 edition (none of the 2027 dates are confirmed)

intensity: "glavno" = main months, "rubno" = start or end of the season.
confidence: visoka (official or specification), srednja (one good source or two
            agreeing secondary ones), niska (inferred, see note).
on_map: 1 = shown on the graphic; every row stays in the CSV.
"""

import csv
import os
import subprocess
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRODUCTS = os.path.join(ROOT, "data", "processed", "products.csv")
OUT_CSV = os.path.join(ROOT, "data", "processed", "calendar.csv")
OUT_SVG = os.path.join(ROOT, "output", "calendar_page2.svg")
OUT_PNG = os.path.join(ROOT, "output", "calendar_page2.png")

MONTHS = ["jan", "feb", "mar", "apr", "maj", "jun", "jul", "avg", "sep", "okt", "nov", "dec"]
MONTHS_GEN = ["januaru", "februaru", "martu", "aprilu", "maju", "junu", "julu",
              "avgustu", "septembru", "oktobru", "novembru", "decembru"]
ATLAS_URL = "https://doi.org/10.4060/ca8339b"  # FAO 2021 Atlas tipične hrane iz Crne Gore

# Source URLs used more than once
S_HIP = "https://www.hranaipice.net/dani-hrane-i-pica-u-crnoj-gori.html"
S_TTM = "https://traveltomontenegro.com/en/events"
S_BAR = "https://bar.travel/events-and-festivals/"
S_UCG = "https://upoznajcrnugoru.com/category/festivali-i-manifestacije/"

# --- seasonal activities ---------------------------------------------------
# (id, name, main months, edge months, products, source, source_url, source2_url, confidence, note)
ACTIVITIES = [
    ("A01", "Berba grožđa", [8, 9], [7, 10], "P048-P062",
     "Plantaže 13. jul", "https://stari.plantaze.com/en/?p=425", "", "visoka",
     "Vinske sorte od kraja jula do kraja septembra, nekih godina i u oktobru."),
    ("A02", "Berba maslina", [10, 11], [12], "P019",
     "Olive Oil Times; Maslinijada (Stari Bar)",
     "https://www.oliveoiltimes.com/production/montenegro-harvest-begins-with-ancient-tree-in-mirovica/113108",
     S_BAR, "srednja",
     "Berba počinje u oktobru (Mirovica, 2022); Maslinijada novog ulja je u novembru ili decembru."),
    ("A03", "Katuni: mladi sir i kajmak (skorup)", [6, 7, 8, 9], [], "P011; P012; P014; P015",
     "Mljekarstvo 1986 (skorup na katunima)", "https://hrcak.srce.hr/file/160248",
     "https://www.ruralholiday.me/wp-content/uploads/2020/03/Katuni-EN.pdf", "srednja",
     "Skorup se najviše pravi od juna do septembra, u vrijeme izdiga na katune."),
    ("A04", "Borovnice (Plav, Prokletije)", [7, 8], [], "",
     "montenegro.travel (Dani borovnice 2026)",
     "https://www.montenegro.travel/en/explore-montenegro/events-in-montenegro/128-blueberry-days",
     "https://www.total-montenegro-news.com/travel/635-the-montenegrin-blueberry-the-pride-of-the-plav-region",
     "srednja", "Branje je ljeti; Dani borovnice 2026. trajali su od 12. 7. do 4. 8."),
    ("A05", "Riba: ukljeva sa Skadarskog jezera", [11, 12, 1, 2], [3], "P017; P018",
     "Slow Food Foundation (ukljeva)", "https://www.fondazioneslowfood.com/en/?p=31899",
     "https://nparkovi.me/uploads/2021/12/PDFen.pdf", "srednja",
     "Ukljeva dolazi poslije prvih kiša u oktobru ili novembru; lovostaj je od 15. 3. do 31. 10. "
     "(naredba NP Skadarsko jezero, prema pretrazi; tekst naredbe nije pročitan)."),
    ("A06", "Riba: ribarske večeri na primorju", [7, 8], [6, 9, 10], "P028",
     "kalendar manifestacija (ribarske večeri, Petrovačka noć, Dan širuna)", S_HIP, S_TTM, "niska",
     "Izvedeno iz datuma ribljih fešta, ne iz propisa o ribolovu; propis o lovostaju nije pročitan."),
    ("A07", "Pečenje rakije", [10, 11], [9, 12], "P062",
     "izvedeno: kraj berbe grožđa (Plantaže) i Rakija Fest",
     "https://stari.plantaze.com/en/?p=425", S_TTM, "niska",
     "Lozovača se peče od komine poslije berbe; crnogorski izvor sa mjesecima nije nađen."),
]

# --- festivals -------------------------------------------------------------
# (id, name, settlement, municipality, months, date_2026, products, place_id,
#  official_url, source_url, source2_url, on_map, note)
FESTIVALS = [
    ("F01", "Praznik mimoze", "Herceg Novi", "Herceg Novi", [2], "", "", "",
     "https://hercegnovi.me/en/o-gradu/cfhn", S_TTM, "https://villagly.com/me/event/praznik-mimoze-herceg-novi-2027/", 1,
     "Fešta od mimoze, ribe i vina u Baošićima i Salon vina su dio programa. Za 2027. izvori daju 12–27. 2. i 13–28. 2."),
    ("F02", "Dan raštana", "Podgorica (Velika pijaca)", "Podgorica", [2], "", "P022", "",
     "", S_HIP, "", 1, "Jedan izvor."),
    ("F03", "Dan pčelara", "Andrijevica", "Andrijevica", [5], "", "P020", "",
     "", S_HIP, "", 1, "Jedan izvor, 12. maj."),
    ("F04", "Žućenica fest", "Tivat", "Tivat", [6], "20. 6. 2026.", "", "",
     "", S_TTM, S_HIP, 1, "Festival jestivih trava."),
    ("F05", "Pašticada fest", "Petrovac", "Budva", [6], "", "", "",
     "", S_HIP, "https://upoznajcrnugoru.com/pasticada-fest-petrovac/", 1, ""),
    ("F06", "Fešta od ruštula", "Sveti Stefan", "Budva", [6], "", "", "",
     "", S_HIP, "", 0, ""),
    ("F07", "Risanski makaruli", "Risan", "Kotor", [6], "", "", "",
     "", S_HIP, "", 0, ""),
    ("F08", "Brodet fest", "Pržno", "Budva", [6], "", "", "",
     "", "https://upoznajcrnugoru.com/brodet-fest-przno/", "", 0, "Jedan izvor."),
    ("F09", "Dani maline", "Knjaževac", "Andrijevica", [7], "", "", "",
     "", "https://upoznajcrnugoru.com/dani-maline-andrijevica/", S_HIP, 1, ""),
    ("F10", "Dani borovnice", "Plav", "Plav", [7, 8], "12. 7. – 4. 8. 2026.", "P020", "",
     "https://www.montenegro.travel/en/explore-montenegro/events-in-montenegro/128-blueberry-days",
     "https://www.montenegro.travel/en/explore-montenegro/events-in-montenegro/128-blueberry-days", S_HIP, 1,
     "Uz borovnicu i izložba meda."),
    ("F11", "Dani pastrmke", "Šavnik", "Šavnik", [7], "", "", "",
     "", S_HIP, "", 0, "Dan opštine Šavnik."),
    ("F12", "Dani gljiva i ljekovitog bilja", "Rožaje", "Rožaje", [7], "25. 7. 2026.", "", "",
     "", "https://villagly.com/me/event/dani-gljiva-i-ljekovitog-bilja-rozaje-2026/",
     "https://upoznajcrnugoru.com/dani-gljiva-i-ljekovitog-bilja-rozaje/", 0, ""),
    ("F13", "Čorbijada", "Mojkovac", "Mojkovac", [7], "", "", "",
     "", "https://upoznajcrnugoru.com/corbijada-mojkovac/", S_HIP, 0, "Obično 25. jula."),
    ("F14", "Dani Mrkojevića", "Mrkojevići", "Bar", [7], "", "", "",
     "", S_HIP, "https://www.visit-montenegro.com/?p=132497", 0, "Posljednja nedjelja jula."),
    ("F15", "Priganica fest", "Virpazar", "Bar", [7, 8], "", "P024; P020", "PL0043",
     "https://bar.travel/events-and-festivals/", S_BAR, "", 1, ""),
    ("F16", "Dani pamidore, maslina i meda", "Grbalj", "Kotor", [7, 8], "", "P019; P020", "",
     "", S_HIP, "", 0, ""),
    ("F17", "Fešta od ribe i vina", "Tivat", "Tivat", [7, 8], "25. 7. – 7. 8. 2026.", "", "",
     "", S_TTM, "", 0, ""),
    ("F18", "Durmitorski sajam sira i skorupa", "Žabljak", "Žabljak", [8], "1. 8. 2026.", "P015; P009; P020", "",
     "", "https://villagly.com/me/event/durmitorski-sajam-sira-i-skorupa-zabljak-2026/",
     "https://villagly.com/me/event/sajam-sira-skorupa-jagnjetine-i-meda-durmitora-zabljak-2026/", 1,
     "Isti izvor ga vodi i kao sajam sira, skorupa, jagnjetine i meda."),
    ("F19", "Dani meda", "Mojkovac", "Mojkovac", [8], "", "P020", "",
     "", S_HIP, "", 0, "Početak avgusta."),
    ("F20", "Petrovačka noć", "Petrovac", "Budva", [8], "", "P028", "",
     "", "https://villagly.com/me/event/petrovacka-noc-petrovac-na-moru-2026/", S_TTM, 1,
     "Fešta od ribe i vina. Za 2026. izvori daju 21. 8. i 28–30. 8., pa datum nije potvrđen."),
    ("F21", "Mušuljada", "Prčanj", "Kotor", [8], "", "", "",
     "", S_HIP, "", 0, ""),
    ("F22", "Fešta od rogača", "Donja Lastva", "Tivat", [8], "", "", "",
     "", S_HIP, "", 0, ""),
    ("F23", "Bostanijada", "Plav", "Plav", [8], "", "", "",
     "", "https://upoznajcrnugoru.com/bostanijada-plav/", "", 0, ""),
    ("F24", "Festival grožđa", "Virpazar", "Bar", [9], "", "P048; P051", "PL0040",
     "https://bar.travel/events-and-festivals/", S_BAR, "", 1, ""),
    ("F25", "Fešta od smokava", "Reževići", "Budva", [9], "", "", "",
     "", "https://upoznajcrnugoru.com/festa-od-smokava-rezevici/", "", 0, "Jedan izvor."),
    ("F26", "Sač fest", "Danilovgrad", "Danilovgrad", [9], "6. 9. 2026.", "P026", "",
     "", S_TTM, "", 1, ""),
    ("F27", "Dani meda", "Nikšić", "Nikšić", [9], "19. 9. 2026.", "P020", "",
     "", S_TTM, "", 0, ""),
    ("F28", "Dani drenjina", "Nikšić", "Nikšić", [9], "", "", "",
     "", S_HIP, "", 0, ""),
    ("F29", "Sajam njeguških pršuta", "Njeguši", "Cetinje", [10], "3. 10. 2026.", "P004; P013", "",
     "", "https://villagly.com/me/event/sajam-njeguskih-prsuta-njegusi-2026/", "", 1, "Jedan izvor."),
    ("F30", "Dani pljevaljskog sira", "Pljevlja", "Pljevlja", [10], "16–18. 10. 2026.", "P011", "",
     "", "https://villagly.com/me/event/dani-pljevaljskog-sira-pljevlja-2026/",
     "https://upoznajcrnugoru.com/dani-pljevaljskog-sira-pljevlja/", 1, ""),
    ("F31", "Dan širuna", "Budva", "Budva", [10], "18. 10. 2026.", "", "",
     "", S_TTM, S_HIP, 1, "Fešta od ribe; ranije i u septembru (Dani širuna)."),
    ("F32", "Lignjada", "Ulcinj", "Ulcinj", [10], "24. 10. 2026.", "", "",
     "", S_TTM, "", 0, ""),
    ("F33", "Dani divljeg nara", "Danilovgrad", "Danilovgrad", [11], "7. 11. 2026.", "", "",
     "", S_TTM, "", 0, ""),
    ("F34", "Kostanjada", "Stoliv", "Kotor", [11], "1–14. 11. 2026.", "", "",
     "", "https://villagly.com/me/event/kostanijada-stoliv-2026/", S_HIP, 1, "Kesten, zdrava hrana i vino."),
    ("F35", "Kestenijada", "Ostros", "Bar", [11], "", "", "PL0041",
     "https://bar.travel/events-and-festivals/", S_BAR, S_HIP, 0, ""),
    ("F36", "Maslinijada", "Stari Bar", "Bar", [11, 12], "", "P019", "PL0042",
     "https://bar.travel/events-and-festivals/", S_BAR, S_TTM, 1,
     "Za 2026. izvori daju 20. 11. (Sajam maslina Starog Bara, villagly) i 4–6. 12. (traveltomontenegro)."),
    ("F37", "Rakija Fest", "Podgorica", "Podgorica", [11, 12], "12. 12. 2026.", "P062", "",
     "", S_TTM, S_HIP, 1, "Raniji kalendar ga stavlja u početak novembra."),
    ("F38", "Dani vina i ukljeve", "Virpazar", "Bar", [12], "", "P017; P018; P048; P051", "PL0039",
     "https://bar.travel/events-and-festivals/", S_BAR, S_TTM, 1,
     "Obično u decembru (bar.travel, hranaipice); izdanje 2026. održano 28. 2. – 1. 3."),
    ("F39", "Miris lipe i meda", "Cetinje", "Cetinje", [], "", "P020", "PL0044",
     "", "https://www.montenegro.travel/en/explore-montenegro/food-wine/food-routes", "", 0,
     "Mjesec nije nađen, pa nije u kalendaru po mjesecima."),
]

FIELDS = ["month", "month_name", "category", "item_id", "name", "intensity", "settlement",
          "municipality", "date_text", "products", "place_id", "official_url", "source",
          "source_url", "source2_url", "confidence", "on_map", "note"]


def months_label(ms):
    return " i ".join(MONTHS_GEN[m - 1] for m in ms)


def build_rows():
    rows = []
    with open(PRODUCTS, encoding="utf-8-sig") as f:
        for p in csv.DictReader(f):
            ms = [int(x) for x in p["season_months"].replace(" ", "").split(";") if x]
            for m in ms:
                rows.append(dict(month=m, category="product", item_id=p["product_id"],
                                 name=p["name_me"], intensity="glavno",
                                 products=p["product_id"],
                                 source=f"FAO Atlas tipične hrane iz Crne Gore, str. {p['atlas_page']}",
                                 source_url=ATLAS_URL, confidence="visoka", on_map=1,
                                 note="season_months iz products.csv (sezona proizvodnje ili posluženja)"))
    for aid, name, main, edge, prods, src, url, url2, conf, note in ACTIVITIES:
        for m in main + edge:
            rows.append(dict(month=m, category="activity", item_id=aid, name=name,
                             intensity="glavno" if m in main else "rubno", products=prods,
                             source=src, source_url=url, source2_url=url2,
                             confidence=conf, on_map=1, note=note))
    for (fid, name, sett, mun, ms, d26, prods, pid, off, url, url2, on_map, note) in FESTIVALS:
        n_src = 1 + bool(url2)
        conf = "srednja" if (off or n_src > 1) else "niska"
        for m in ms:
            rows.append(dict(month=m, category="festival", item_id=fid, name=name,
                             intensity="glavno", settlement=sett, municipality=mun,
                             date_text=(f"2026: {d26}; obično u {months_label(ms)}" if d26
                                        else f"obično u {months_label(ms)}"),
                             products=prods, place_id=pid, official_url=off,
                             source="zvanična stranica" if off and url == off else "kalendar manifestacija",
                             source_url=url, source2_url=url2, confidence=conf,
                             on_map=on_map, note=note))
        if not ms:
            rows.append(dict(month="", category="festival", item_id=fid, name=name,
                             settlement=sett, municipality=mun, date_text="mjesec nije nađen",
                             products=prods, place_id=pid, source="montenegro.travel",
                             source_url=url, confidence="niska", on_map=0, note=note))
    order = {"product": 0, "activity": 1, "festival": 2}
    rows.sort(key=lambda r: (r["month"] == "", r["month"] or 0, order[r["category"]], r["item_id"]))
    for r in rows:
        r["month_name"] = MONTHS[r["month"] - 1] if r["month"] else ""
    return rows


def write_csv(rows):
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})


# --- graphic ---------------------------------------------------------------
W, LABEL_W, COL_W = 1600, 300, 105
X0 = LABEL_W + 10
BAR_H, ROW_H = 22, 34
COLORS = {  # category -> (main, edge, text)
    "product": ("#8c4a2f", "#d9b3a2", "#5e2f1c"),
    "activity": ("#5b7f3a", "#c4d6b0", "#3c5626"),
    "festival": ("#2f5f8c", "#bfd2e4", "#1f3f5e"),
}
FONT = "Segoe UI, Helvetica, Arial, sans-serif"
# Print variant for page 2 of the map: same fonts and paper colour as the layout, bilingual
PRINT = False
PRINT_FONT = "Open Sans"  # one family only: Qt SVG falls back to MS Shell Dlg on a list
PRINT_BG = "#fbf7ef"
OUT_SVG_PRINT = os.path.join(ROOT, "output", "calendar_page2_print.svg")
ACTIVITY_EN = {
    "Berba grožđa": "Grape harvest",
    "Berba maslina": "Olive harvest",
    "Katuni: mladi sir i kajmak (skorup)": "Summer dairies: fresh cheese and kajmak",
    "Borovnice (Plav, Prokletije)": "Blueberries (Plav, Prokletije)",
    "Riba: ukljeva sa Skadarskog jezera": "Fish: Skadar Lake bleak",
    "Riba: ribarske večeri na primorju": "Fish: fishermen's nights on the coast",
    "Pečenje rakije": "Rakija distilling",
}
MONTH_EN = {5: "May", 8: "Aug", 10: "Oct"}


def t(x, y, s, size=15, weight="normal", fill="#2b2b2b", anchor="start", style=""):
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}" font-family="{PRINT_FONT if PRINT else FONT}" {style}>{escape(s)}</text>')


def month_runs(ms):
    """Split a set of months into consecutive runs (Dec->Jan wraps as two runs)."""
    ms = sorted(set(ms))
    runs, cur = [], []
    for m in ms:
        if cur and m == cur[-1] + 1:
            cur.append(m)
        else:
            if cur:
                runs.append(cur)
            cur = [m]
    if cur:
        runs.append(cur)
    return runs


def bar_row(y, label, main, edge, cat, sub=""):
    c_main, c_edge, c_text = COLORS[cat]
    out = [t(LABEL_W, y + 16, label, 15, "600", c_text, "end")]
    if sub:
        out.append(t(LABEL_W, y + 30, sub, 11, "normal", "#777", "end"))
    for ms, col in ((edge, c_edge), (main, c_main)):
        for run in month_runs(ms):
            x = X0 + (run[0] - 1) * COL_W + 3
            w = len(run) * COL_W - 6
            out.append(f'<rect x="{x}" y="{y + 4}" width="{w}" height="{BAR_H - 4}" rx="9" fill="{col}"/>')
    return out


def build_svg(rows):
    prod_rows = {}
    for r in rows:
        if r["category"] == "product":
            prod_rows.setdefault(r["name"], []).append(r["month"])
    fest_by_month = {m: [] for m in range(1, 13)}
    for f in FESTIVALS:
        if f[11]:
            fest_by_month[f[4][0]].append(f)  # once, in its first month

    parts = []
    y = 40
    if not PRINT:
        parts.append(t(40, y + 10, "Gastronomski kalendar Crne Gore", 30, "700", "#2b2b2b"))
        parts.append(t(40, y + 38, "Šta je u sezoni i kada se slavi – po mjesecima", 16, "normal", "#666"))
    y = 120 if not PRINT else 56
    # month header and column bands
    n_prod = len(prod_rows)
    body_top = y + 18
    fest_lines = max(len(v) for v in fest_by_month.values())
    fest_h = 18 + fest_lines * 46
    rh0 = ROW_H + (8 if PRINT else 0)
    body_h = 30 + n_prod * rh0 + 30 + len(ACTIVITIES) * rh0 + 30 + fest_h
    for i in range(12):
        x = X0 + i * COL_W
        if i % 2 == 0:
            parts.append(f'<rect x="{x}" y="{body_top}" width="{COL_W}" height="{body_h}" fill="#f3efe7"/>')
        parts.append(t(x + COL_W / 2, y + 8, MONTHS[i].upper(), 16, "700", "#444", "middle"))
        if PRINT and (i + 1) in MONTH_EN:
            parts.append(t(x + COL_W / 2 + 26, y + 8, MONTH_EN[i + 1], 11, "normal", "#888", "start"))
    # season brackets
    seasons = [(12, 2, "zima"), (3, 5, "proljeće"), (6, 8, "ljeto"), (9, 11, "jesen")]
    if PRINT:
        seasons = [(12, 2, "zima · winter"), (3, 5, "proljeće · spring"), (6, 8, "ljeto · summer"),
                   (9, 11, "jesen · autumn")]
    for a, b, name in seasons:
        if a > b:  # winter wraps: show Jan–Feb and Dec separately
            spans = [(1, 2), (12, 12)]
        else:
            spans = [(a, b)]
        for s, e in spans:
            x1, x2 = X0 + (s - 1) * COL_W + 6, X0 + e * COL_W - 6
            parts.append(f'<line x1="{x1}" y1="{y - 22}" x2="{x2}" y2="{y - 22}" stroke="#bbb" stroke-width="1"/>')
            parts.append(t((x1 + x2) / 2, y - 27, name, 11, "normal", "#999", "middle"))

    y = body_top + 6

    def section(title, cat):
        nonlocal y
        parts.append(t(40, y + 18, title.upper(), 13, "700", COLORS[cat][0], "start", 'letter-spacing="1.5"'))
        parts.append(f'<line x1="40" y1="{y + 24}" x2="{X0 + 12 * COL_W}" y2="{y + 24}" stroke="{COLORS[cat][0]}" stroke-width="1.2"/>')
        y += 30

    en_names = {}
    if PRINT:
        with open(os.path.join(ROOT, "data", "processed", "products.csv"), encoding="utf-8-sig") as fh:
            en_names = {r["name_me"]: r["name_en"] for r in csv.DictReader(fh)}
    rh = ROW_H + (8 if PRINT else 0)
    section("Proizvodi (sezona po Atlasu FAO)" + (" · Products (season per FAO Atlas)" if PRINT else ""), "product")
    for name, ms in prod_rows.items():
        parts += bar_row(y, name, ms, [], "product", en_names.get(name, ""))
        y += rh
    section("Sezonski poslovi i priroda" + (" · Seasonal work and nature" if PRINT else ""), "activity")
    for a in ACTIVITIES:
        parts += bar_row(y, a[1], a[2], a[3], "activity", ACTIVITY_EN.get(a[1], "") if PRINT else "")
        y += rh
    section("Festivali" + (" · Festivals" if PRINT else ""), "festival")
    c_main, _, c_text = COLORS["festival"]
    for m in range(1, 13):
        x = X0 + (m - 1) * COL_W + 8
        yy = y + 14
        for f in fest_by_month[m]:
            name, place = f[1], f[2].split(" (")[0]
            if len(f[4]) > 1:
                place += f" · {MONTHS[f[4][0] - 1]}–{MONTHS[f[4][-1] - 1]}"
            words, lines, cur = name.split(), [], ""
            for wd in words:  # wrap at ~13 characters
                if cur and len(cur) + 1 + len(wd) > 13:
                    lines.append(cur)
                    cur = wd
                else:
                    cur = (cur + " " + wd).strip()
            lines.append(cur)
            parts.append(f'<circle cx="{x + 3}" cy="{yy - 4}" r="3.5" fill="{c_main}"/>')
            for k, ln in enumerate(lines):
                parts.append(t(x + 11, yy + k * 14, ln, 12.5, "600", c_text))
            parts.append(t(x + 11, yy + len(lines) * 14, place, 11, "normal", "#777"))
            yy += len(lines) * 14 + 20
    y += fest_h
    # legend + notes
    y += 10
    lx = 40
    leg = (("glavna sezona · main season", "početak ili kraj · start or end") if PRINT
           else ("glavna sezona", "početak ili kraj sezone"))
    for col, label in ((COLORS["activity"][0], leg[0]), (COLORS["activity"][1], leg[1])):
        parts.append(f'<rect x="{lx}" y="{y}" width="34" height="14" rx="7" fill="{col}"/>')
        parts.append(t(lx + 42, y + 12, label, 13, "normal", "#444"))
        lx += 220
    if PRINT:
        lx += 60
        parts.append(t(lx, y + 12, "Festivali: uobičajeni mjesec, datum provjerite kod organizatora · "
                       "Festivals: usual month, check the date with the organiser", 13, "normal", "#444"))
    else:
      parts.append(t(lx, y + 12, "Festivali: uobičajeni mjesec; tačan datum provjeriti kod organizatora. "
                   "Izvor za svaku stavku je u tabeli kalendara (calendar.csv).", 13, "normal", "#444"))
    y += 34
    parts.append(t(40, y, "Izvori: FAO Atlas tipične hrane iz Crne Gore (2021); Plantaže; NP Skadarsko jezero; "
                   "Slow Food; turističke organizacije (bar.travel, montenegro.travel, hercegnovi.me); "
                   "kalendari manifestacija.", 11.5, "normal", "#888"))
    H = y + 24
    bg = PRINT_BG if PRINT else "#fbf8f2"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<rect width="{W}" height="{H}" fill="{bg}"/>' + "".join(parts) + "</svg>"), H


def to_png(svg_path, png_path, w, h):
    """Render the SVG with headless Edge (no extra Python packages needed)."""
    edge = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    if not os.path.exists(edge):
        print("Edge not found; PNG not made")
        return
    html = os.path.join(os.path.dirname(png_path), "_calendar_tmp.html")
    with open(svg_path, encoding="utf-8") as f:
        svg = f.read()
    with open(html, "w", encoding="utf-8") as f:
        f.write('<html><body style="margin:0">' + svg + "</body></html>")
    subprocess.run([edge, "--headless", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=2", f"--window-size={w},{h}",
                    f"--screenshot={png_path}", "file:///" + html.replace("\\", "/")],
                   check=False, capture_output=True, timeout=60)
    os.remove(html)


def main():
    rows = build_rows()
    write_csv(rows)
    svg, h = build_svg(rows)
    os.makedirs(os.path.dirname(OUT_SVG), exist_ok=True)
    with open(OUT_SVG, "w", encoding="utf-8") as f:
        f.write(svg)
    to_png(OUT_SVG, OUT_PNG, W, int(h))
    # bilingual print variant for page 2 of the map
    global PRINT
    PRINT = True
    svg_p, _ = build_svg(rows)
    PRINT = False
    with open(OUT_SVG_PRINT, "w", encoding="utf-8") as f:
        f.write(svg_p)
    by_cat = {}
    for r in rows:
        by_cat[r["category"]] = by_cat.get(r["category"], 0) + 1
    print(f"calendar.csv: {len(rows)} rows {by_cat}")
    print("svg:", OUT_SVG, "png:", os.path.exists(OUT_PNG))


if __name__ == "__main__":
    main()
