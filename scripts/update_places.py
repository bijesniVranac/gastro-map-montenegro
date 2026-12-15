"""Add places that owners submit through the Google Form to the map and the app.

Usage:
    python scripts/update_places.py [path/to/form_responses.csv] [--offline]

Without a path it takes the newest CSV in data/raw/forms/ (export it from
Google Forms: Responses -> ⋮ -> Download responses (.csv)). Plain Python, no
QGIS needed. The form itself is described in methods/google_form.md.

What it does, for every response not seen before:
  1. skips it if the consent box is not ticked;
  2. finds the location: coordinates or a Google Maps link from the form,
     else geocodes the address with Nominatim (OpenStreetMap; 1 request per
     second, as its usage policy asks), else the village;
  3. checks for duplicates against all places (similar name within 1 km,
     or the same phone number);
  4. stores it in data/processed/places_submissions.csv with
     verification = 'pending' (a possible duplicate is stored with
     duplicate_of set and is not added as a new place);
  5. rewrites the submitted places in docs/data/places.geojson, so the app
     shows them at once, with the note "submitted by the owner, not yet checked";
  6. writes a report: data/processed/update_report_<date>.md.

To confirm a place after you have checked it, set its verification in
places_submissions.csv to official_source (or delete the row to remove it)
and run the script again. The contact e-mail from the form is never written
to the repository.
"""
import csv
import datetime as dt
import difflib
import json
import math
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORMS_DIR = ROOT / "data" / "raw" / "forms"
SUBMISSIONS = ROOT / "data" / "processed" / "places_submissions.csv"
PLACES = ROOT / "docs" / "data" / "places.geojson"
REGIONS = ROOT / "docs" / "data" / "regions.geojson"
REPORT_DIR = ROOT / "data" / "processed"

MNE_BBOX = (18.40, 41.80, 20.40, 43.60)  # lon/lat box around Montenegro
DUP_KM = 1.0
DUP_NAME = 0.85
USER_AGENT = "gastro-map-montenegro-update/1.0 (+https://github.com/bijesniVranac/gastro-map-montenegro)"
SOURCE = "Prijava vlasnika / owner submission"

FIELDS = ["id", "submitted", "name", "type", "tastes", "offer", "address", "settlement",
          "municipality", "region", "lon", "lat", "approx", "located_by", "hours", "season",
          "phone", "website", "tasting", "call_ahead", "verification", "duplicate_of", "note"]

# form question -> column; matched on the start of the header, case and accents ignored
QUESTIONS = {
    "timestamp": ["timestamp", "vremenska oznaka", "временска ознака", "zeitstempel"],
    "name": ["naziv"], "type": ["vrsta mjesta"], "offer_choice": ["sta nudite"],
    "offer_text": ["opis ponude"], "address": ["adresa"], "settlement": ["mjesto"],
    "municipality": ["opstina"], "location": ["lokacija na mapi"], "hours": ["radno vrijeme"],
    "season": ["sezona"], "phone": ["telefon"], "website": ["web"], "tasting": ["degustacija"],
    "call_ahead": ["potrebna najava"], "email": ["e-mail", "email"], "consent": ["saglasnost"],
}
TYPES = {"vinarija": "winery", "gazdinstvo": "farm", "konoba": "restaurant", "pijaca": "market",
         "prodavnica": "shop", "festival": "festival"}
TASTES = {"vino": "wine", "rakija": "rakija", "sir": "cheese", "prsut": "cured_meat", "med": "honey",
          "maslinovo": "olive_oil", "riba": "fish", "domaca jela": "dishes", "kolaci": "sweets"}
MONTHS = ["januar", "februar", "mart", "april", "maj", "jun", "jul", "avgust", "septembar",
          "oktobar", "novembar", "decembar"]
MONTHS_EN = ["January", "February", "March", "April", "May", "June", "July", "August",
             "September", "October", "November", "December"]


def plain(s):
    s = unicodedata.normalize("NFKD", (s or "").lower().replace("đ", "dj"))
    return "".join(c for c in s if not unicodedata.combining(c)).strip()


def column_map(header):
    cols = {}
    for key, starts in QUESTIONS.items():
        for h in header:
            if any(plain(h).startswith(s) for s in starts) and h not in cols.values():
                # "Mjesto" must not catch "Mjesto ..." of another question: take the first unused
                cols[key] = h
                break
    return cols


def yes(v):
    return plain(v).startswith(("da", "yes"))


def km(a, b):
    lon1, lat1, lon2, lat2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def in_mne(lon, lat):
    return MNE_BBOX[0] <= lon <= MNE_BBOX[2] and MNE_BBOX[1] <= lat <= MNE_BBOX[3]


# ------------------------------------------------------------------ location
COORD_PATTERNS = [
    r"!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)",        # place links: lat, lon
    r"@(-?\d+\.\d+),(-?\d+\.\d+)",             # map view: lat, lon
    r"[?&](?:q|query|ll|destination)=(-?\d+\.\d+),\s*(-?\d+\.\d+)",
    r"^\s*(-?\d{1,2}\.\d+)\s*[,; ]\s*(-?\d{1,2}\.\d+)\s*$",  # "42.4247, 18.7712"
]


def coords_from_text(text, offline):
    text = (text or "").strip()
    if not text:
        return None
    if re.match(r"https?://(maps\.app\.goo\.gl|goo\.gl)/", text) and not offline:
        try:  # short link: follow the redirect to the full Google Maps URL
            req = urllib.request.Request(text, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=15) as r:
                text = r.geturl()
        except Exception:
            return None
    text = urllib.parse.unquote(text)
    for pat in COORD_PATTERNS:
        m = re.search(pat, text)
        if m:
            lat, lon = float(m.group(1)), float(m.group(2))
            if not in_mne(lon, lat) and in_mne(lat, lon):
                lat, lon = lon, lat  # pasted as lon, lat
            return (lon, lat) if in_mne(lon, lat) else None
    return None


_last_call = [0.0]


def nominatim(query, offline):
    if offline or not query.strip():
        return None
    wait = 1.05 - (time.time() - _last_call[0])
    if wait > 0:
        time.sleep(wait)
    _last_call[0] = time.time()
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(
        {"q": query, "format": "jsonv2", "countrycodes": "me", "limit": 1})
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=20) as r:
            hits = json.load(r)
    except Exception as e:
        print("  geocoder error:", e)
        return None
    if hits:
        lon, lat = float(hits[0]["lon"]), float(hits[0]["lat"])
        return (lon, lat) if in_mne(lon, lat) else None
    return None


def locate(row, offline):
    """Return (lon, lat, approx, how) or None."""
    xy = coords_from_text(row["location"], offline)
    if xy:
        return (*xy, False, "map location from the form")
    full = ", ".join(x for x in (row["address"], row["settlement"], row["municipality"]) if x)
    xy = nominatim(full + ", Montenegro", offline)
    if xy:
        return (*xy, False, "address (Nominatim)")
    village = ", ".join(x for x in (row["settlement"], row["municipality"]) if x)
    xy = nominatim(village + ", Montenegro", offline)
    if xy:
        return (*xy, True, "village (Nominatim), approximate")
    return None


# ------------------------------------------------------------------ regions
def point_in_ring(x, y, ring):
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i][:2]
        xj, yj = ring[j][:2]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def region_of(lon, lat, regions):
    for f in regions:
        polys = f["geometry"]["coordinates"]
        if f["geometry"]["type"] == "Polygon":
            polys = [polys]
        for poly in polys:
            if point_in_ring(lon, lat, poly[0]) and not any(point_in_ring(lon, lat, h) for h in poly[1:]):
                return f["properties"]["name_en"]
    return ""


# ------------------------------------------------------------------ parsing
def parse_row(raw, cols):
    g = lambda k: (raw.get(cols.get(k, ""), "") or "").strip()
    row = {k: g(k) for k in QUESTIONS}
    t = plain(row["type"])
    row["type"] = next((v for k, v in TYPES.items() if t.startswith(k)), "")
    chosen = [c.strip() for c in row["offer_choice"].split(";") if c.strip()]
    if len(chosen) <= 1:  # Google exports checkboxes joined by ", "
        chosen = [c.strip() for c in re.split(r",\s*(?=[A-ZČĆŠŽĐ])", row["offer_choice"]) if c.strip()]
    tastes, other = [], []
    for c in chosen:
        hit = next((v for k, v in TASTES.items() if plain(c).startswith(k)), None)
        (tastes if hit else other).append(hit or c)
    if row["type"] == "winery" and "wine" not in tastes:
        tastes.insert(0, "wine")
    row["tastes"] = sorted(set(tastes), key=tastes.index)
    offer = [o.strip() for o in re.split(r"[,;\n]", row["offer_text"]) if o.strip()] + other
    row["offer"] = offer[:10]
    s = plain(row["season"])
    months = [i for i, m in enumerate(MONTHS) if re.search(r"\b" + m, s)]
    if "cijele godine" in s or "all year" in s or len(months) == 12:
        row["season"] = "All year"
    elif months:
        runs, start = [], months[0]
        for a, b in zip(months, months[1:] + [None]):
            if b != a + 1:
                runs.append(MONTHS_EN[start] if start == a else f"{MONTHS_EN[start]}–{MONTHS_EN[a]}")
                start = b
        row["season"] = ", ".join(runs)
    else:
        row["season"] = ""
    if row["website"] and not row["website"].startswith("http"):
        row["website"] = "https://" + row["website"]
    row["tasting"] = yes(row["tasting"])
    row["call_ahead"] = yes(row["call_ahead"])
    row["consent"] = bool(row["consent"])
    return row


def iso_time(ts):
    """Google Forms timestamps depend on the form's locale; store them as ISO."""
    ts = re.sub(r"\s*GMT[+-]?\d*$", "", (ts or "").strip())
    for f in ("%Y/%m/%d %I:%M:%S %p", "%d.%m.%Y. %H:%M:%S", "%d. %m. %Y %H:%M:%S", "%m/%d/%Y %H:%M:%S", "%d/%m/%Y %H:%M:%S", "%d.%m.%Y %H:%M:%S",
              "%d. %m. %Y. %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S"):
        try:
            return dt.datetime.strptime(ts, f).strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            pass
    return ts or dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def phone_digits(p):
    d = re.sub(r"\D", "", p or "")
    return d[-8:] if len(d) >= 8 else ""


def norm_name(n):
    n = plain(n)
    n = re.sub(r"\b(konoba|restoran|vinarija|winery|domacinstvo|gazdinstvo|farma|vina|podrum|etno selo)\b", " ", n)
    return re.sub(r"[^a-z0-9]+", " ", n).strip()


def find_duplicate(row, lonlat, features):
    nm, ph = norm_name(row["name"]), phone_digits(row["phone"])
    for f in features:
        p = f["properties"]
        if ph and ph == phone_digits(p.get("phone")):
            return p["id"], "same phone"
        if lonlat and km(lonlat, f["geometry"]["coordinates"]) <= DUP_KM:
            r = difflib.SequenceMatcher(None, nm, norm_name(p["name"])).ratio()
            if r >= DUP_NAME:
                return p["id"], f"similar name ({r:.2f}) within {DUP_KM:g} km"
    return "", ""


# ------------------------------------------------------------------ store
def read_submissions():
    if not SUBMISSIONS.exists():
        return []
    with open(SUBMISSIONS, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def write_submissions(rows):
    with open(SUBMISSIONS, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)


def submission_features(rows):
    """Submitted places as GeoJSON features for the app (duplicates and unlocated are left out)."""
    out = []
    for r in rows:
        if r.get("duplicate_of") or not r.get("lon") or r.get("verification") in ("rejected", ""):
            continue
        props = {
            "id": r["id"], "name": r["name"], "type": r["type"], "products": [], "basis": "stated",
            "tastes": [t for t in r["tastes"].split("|") if t],
            "offer": [o for o in r["offer"].split("|") if o],
            "address": r["address"], "settlement": r["settlement"], "municipality": r["municipality"],
            "region": r["region"], "hours": r["hours"], "season": r["season"], "phone": r["phone"],
            "website": r["website"], "tasting": r["tasting"] == "yes", "call_ahead": r["call_ahead"] == "yes",
            "verification": r["verification"], "checked": r["submitted"][:10], "source": SOURCE,
            "approx": r["approx"] == "yes",
        }
        props = {k: v for k, v in props.items() if v not in ("", [], None, False) or k in ("products",)}
        out.append({"type": "Feature",
                    "geometry": {"type": "Point", "coordinates": [round(float(r["lon"]), 5), round(float(r["lat"]), 5)]},
                    "properties": props})
    return out


def merge_into_places(features):
    """Used by 10_web_data.py too: base places plus current submissions."""
    base = [f for f in features if not f["properties"]["id"].startswith("PS")]
    return base + submission_features(read_submissions())


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    offline = "--offline" in sys.argv
    src = Path(args[0]) if args else max(FORMS_DIR.glob("*.csv"), key=lambda p: p.stat().st_mtime, default=None)
    if not src or not src.exists():
        sys.exit(f"No form CSV found. Put the export in {FORMS_DIR} or give its path.")
    with open(src, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        cols = column_map(reader.fieldnames)
        raw_rows = list(reader)
    missing = [k for k in ("name", "type", "consent") if k not in cols]
    if missing:
        sys.exit(f"The CSV has no column for: {missing}. Check the question titles (methods/google_form.md).")

    places = json.load(open(PLACES, encoding="utf-8"))
    regions = json.load(open(REGIONS, encoding="utf-8"))["features"]
    subs = read_submissions()
    seen = {(r["submitted"], plain(r["name"])) for r in subs}
    next_no = max([int(r["id"][2:]) for r in subs] + [0]) + 1
    base = [f for f in places["features"] if not f["properties"]["id"].startswith("PS")]

    report = {"added": [], "duplicate": [], "unlocated": [], "no_consent": [], "invalid": [], "already": 0}
    for raw in raw_rows:
        row = parse_row(raw, cols)
        row["timestamp"] = iso_time(row["timestamp"])
        key = (row["timestamp"], plain(row["name"]))
        if key in seen:
            report["already"] += 1
            continue
        if not row["consent"]:
            report["no_consent"].append(row["name"] or "(no name)")
            continue
        if not row["name"] or not row["type"]:
            report["invalid"].append(row["name"] or "(no name)")
            continue
        print("•", row["name"])
        loc = locate(row, offline)
        lonlat = loc[:2] if loc else None
        dup, why = find_duplicate(row, lonlat, base + submission_features(subs))
        rec = {
            "id": f"PS{next_no:04d}", "submitted": row["timestamp"],
            "name": row["name"], "type": row["type"], "tastes": "|".join(row["tastes"]),
            "offer": "|".join(row["offer"]), "address": row["address"], "settlement": row["settlement"],
            "municipality": row["municipality"], "region": region_of(*lonlat, regions) if lonlat else "",
            "lon": f"{lonlat[0]:.5f}" if lonlat else "", "lat": f"{lonlat[1]:.5f}" if lonlat else "",
            "approx": "yes" if loc and loc[2] else "no", "located_by": loc[3] if loc else "not found",
            "hours": row["hours"], "season": row["season"], "phone": row["phone"], "website": row["website"],
            "tasting": "yes" if row["tasting"] else "no", "call_ahead": "yes" if row["call_ahead"] else "no",
            "verification": "pending", "duplicate_of": dup, "note": why,
        }
        next_no += 1
        subs.append(rec)
        seen.add(key)
        if dup:
            report["duplicate"].append(rec)
        elif not loc:
            report["unlocated"].append(rec)
        else:
            report["added"].append(rec)

    write_submissions(subs)
    places["features"] = merge_into_places(places["features"])
    with open(PLACES, "w", encoding="utf-8") as fh:
        json.dump(places, fh, ensure_ascii=False, separators=(",", ":"))

    today = dt.datetime.now().strftime("%Y-%m-%d_%H%M")
    lines = [f"# Ažuriranje mjesta {today}", "",
             f"Izvor: `{src.name}`, {len(raw_rows)} odgovora; ranije obrađeno: {report['already']}.", "",
             f"## Novo na karti ({len(report['added'])}, status pending)", ""]
    lines += [f"- **{r['name']}** ({r['type']}), {r['settlement']}, {r['municipality']} · {r['located_by']}"
              f" · `{r['id']}`" for r in report["added"]] or ["- nema"]
    lines += ["", f"## Moguće dopune postojećih mjesta ({len(report['duplicate'])}): nisu dodate, provjeri ručno", ""]
    lines += [f"- **{r['name']}** → postojeće `{r['duplicate_of']}` ({r['note']})" for r in report["duplicate"]] or ["- nema"]
    lines += ["", f"## Bez lokacije ({len(report['unlocated'])}): dopiši lon/lat u places_submissions.csv", ""]
    lines += [f"- **{r['name']}**, {r['address']}, {r['settlement']} · `{r['id']}`" for r in report["unlocated"]] or ["- nema"]
    lines += ["", f"## Preskočeno: bez saglasnosti {len(report['no_consent'])}, nepotpuno {len(report['invalid'])}", ""]
    lines += [f"- {n}" for n in report["no_consent"] + report["invalid"]] or ["- nema"]
    lines += ["", "Sljedeći korak: pozovi ili posjeti nova mjesta, pa im u `data/processed/places_submissions.csv` "
              "upiši `official_source` (ili obriši red) i ponovo pokreni skriptu."]
    rep = REPORT_DIR / f"update_report_{today}.md"
    rep.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nadded {len(report['added'])}, possible duplicates {len(report['duplicate'])}, "
          f"no location {len(report['unlocated'])}, skipped {len(report['no_consent']) + len(report['invalid'])}")
    print("report:", rep.relative_to(ROOT))


if __name__ == "__main__":
    main()
