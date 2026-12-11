"""Download the base data for the Gastro Map of Montenegro into data/raw.

Run from the project folder:
    python scripts\\01_download_base.py

Only the Python standard library is used. Files that are already complete are
skipped, so the script can be run again after an interruption.

Downloads (about 360 MB in total):
  1. OpenStreetMap extract for Montenegro (Geofabrik, .osm.pbf, ~35 MB)
  2. Copernicus DEM GLO-30 tiles covering Montenegro (AWS open data, ~310 MB)
  3. CORINE Land Cover 2018 clipped to a box around Montenegro (EEA service)
  4. Reference municipality boundaries (geoBoundaries ADM1)

The municipality layer used on the map is built later from the OSM extract,
because it is newer than the reference file (see PROGRESS.md).
"""

import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
USER_AGENT = "gastro-map-montenegro/0.1 (python-urllib)"

# Box around Montenegro with a small margin (lon/lat, WGS84).
BBOX = (18.40, 41.80, 20.40, 43.60)

OSM_URL = "https://download.geofabrik.de/europe/montenegro/montenegro-latest.osm.pbf"
DEM_URL = ("https://copernicus-dem-30m.s3.amazonaws.com/"
           "Copernicus_DSM_COG_10_{t}_00_DEM/Copernicus_DSM_COG_10_{t}_00_DEM.tif")
DEM_TILES = ["N41_00_E019", "N41_00_E020", "N42_00_E018", "N42_00_E019",
             "N42_00_E020", "N43_00_E018", "N43_00_E019", "N43_00_E020"]
GEOBOUNDARIES_API = "https://www.geoboundaries.org/api/current/gbOpen/MNE/ADM1/"
EEA_REST = "https://image.discomap.eea.europa.eu/arcgis/rest/services"
CLMS_PAGE = "https://land.copernicus.eu/en/products/corine-land-cover/clc2018"

log = {"run_date": date.today().isoformat(), "items": []}


def say(msg):
    print(msg, flush=True)


def request(url, data=None, timeout=120):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT})
    return urllib.request.urlopen(req, timeout=timeout)


def get_json(url, params=None, retries=3):
    if params:
        url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    for attempt in range(1, retries + 1):
        try:
            with request(url) as r:
                body = r.read()
            return json.loads(body.decode("utf-8"))
        except (urllib.error.URLError, json.JSONDecodeError, TimeoutError) as e:
            if attempt == retries:
                raise RuntimeError(f"{url} -> {e}") from e
            time.sleep(3 * attempt)


def download(url, dest, expected_size=None, retries=4):
    """Download url to dest, resuming partial files. Returns final size or None on 404."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")
    for attempt in range(1, retries + 1):
        try:
            if expected_size is None:
                head = urllib.request.Request(url, method="HEAD", headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(head, timeout=60) as r:
                    expected_size = int(r.headers.get("Content-Length") or 0) or None
            if dest.exists() and expected_size and dest.stat().st_size == expected_size:
                say(f"   already complete: {dest.name}")
                return expected_size
            start = part.stat().st_size if part.exists() else 0
            headers = {"User-Agent": USER_AGENT}
            if start:
                headers["Range"] = f"bytes={start}-"
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120) as r:
                if start and r.status != 206:
                    start = 0  # server ignored the range: start again
                mode = "ab" if start else "wb"
                done = start
                last = time.time()
                with open(part, mode) as f:
                    while True:
                        chunk = r.read(1024 * 1024)
                        if not chunk:
                            break
                        f.write(chunk)
                        done += len(chunk)
                        if time.time() - last > 2:
                            total = f"/{expected_size / 1e6:.0f}" if expected_size else ""
                            say(f"   {dest.name}: {done / 1e6:.0f}{total} MB")
                            last = time.time()
            if expected_size and part.stat().st_size != expected_size:
                raise IOError(f"incomplete file ({part.stat().st_size} of {expected_size} bytes)")
            part.replace(dest)
            return dest.stat().st_size
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if attempt == retries:
                raise
        except (urllib.error.URLError, IOError, TimeoutError) as e:
            if attempt == retries:
                raise
            say(f"   retry {attempt} after error: {e}")
        time.sleep(5 * attempt)


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def record(name, status, path=None, source=None, note=""):
    log["items"].append({"name": name, "status": status,
                         "path": str(path.relative_to(ROOT)) if path else None,
                         "source": source, "note": note})


# 1. OpenStreetMap ---------------------------------------------------------------
def get_osm():
    say("\n[1/4] OpenStreetMap extract (Geofabrik)")
    dest = RAW / "osm" / "montenegro-latest.osm.pbf"
    download(OSM_URL, dest)
    with request(OSM_URL + ".md5") as r:
        expected = r.read().decode().split()[0]
    if md5(dest) != expected:
        dest.unlink()
        raise RuntimeError("OSM checksum does not match; the file was deleted, run the script again")
    stamp = None
    try:
        head = urllib.request.Request(OSM_URL, method="HEAD", headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(head, timeout=60) as r:
            stamp = r.headers.get("Last-Modified")
    except Exception:
        pass
    say(f"   OK, checksum verified ({dest.stat().st_size / 1e6:.1f} MB)")
    record("OpenStreetMap Montenegro", "ok", dest, OSM_URL, f"Geofabrik file date: {stamp}")


# 2. Copernicus DEM GLO-30 ---------------------------------------------------------
def get_dem():
    say("\n[2/4] Copernicus DEM GLO-30 tiles (AWS open data)")
    got = 0
    for t in DEM_TILES:
        dest = RAW / "dem" / f"Copernicus_DSM_COG_10_{t}_00_DEM.tif"
        size = download(DEM_URL.format(t=t), dest)
        if size is None:
            say(f"   {t}: no tile (sea only), skipped")
        else:
            got += 1
            say(f"   {t}: OK ({size / 1e6:.0f} MB)")
    record("Copernicus DEM GLO-30", "ok", RAW / "dem", DEM_URL.format(t="<tile>"), f"{got} tiles")


# 3. CORINE Land Cover 2018 -----------------------------------------------------------
def esri_layers():
    """Yield (service_url, layer_json) for CLC 2018 layers published by the EEA."""
    folder = get_json(f"{EEA_REST}/Corine", {"f": "json"})
    for s in folder.get("services", []):
        name = s["name"]
        if "2018" not in name or "CHA" in name.upper():
            continue
        url = f"{EEA_REST}/{name}/{s['type']}"
        info = get_json(url, {"f": "json"})
        if s["type"] in ("MapServer", "FeatureServer"):
            for lyr in info.get("layers", []):
                yield url, s["type"], get_json(f"{url}/{lyr['id']}", {"f": "json"})
        elif s["type"] == "ImageServer":
            yield url, s["type"], info


def corine_vector(url, layer):
    fields = [f["name"] for f in layer.get("fields", [])]
    code = next((f for f in fields if f.lower() in ("code_18", "clc_code", "code")), None)
    if layer.get("type") != "Feature Layer" or "Query" not in layer.get("capabilities", "Query") or not code:
        return None
    qurl = f"{url}/{layer['id']}/query"
    geom = {"xmin": BBOX[0], "ymin": BBOX[1], "xmax": BBOX[2], "ymax": BBOX[3],
            "spatialReference": {"wkid": 4326}}
    base = {"geometry": json.dumps(geom), "geometryType": "esriGeometryEnvelope", "inSR": 4326,
            "spatialRel": "esriSpatialRelIntersects", "outSR": 4326, "where": "1=1"}
    ids = get_json(qurl, dict(base, returnIdsOnly="true", f="json")).get("objectIds") or []
    say(f"   {len(ids)} polygons in the box")
    if not ids:
        return None
    feats = []
    step = min(int(layer.get("maxRecordCount") or 1000), 500)
    for i in range(0, len(ids), step):
        chunk = ids[i:i + step]
        data = urllib.parse.urlencode({"objectIds": ",".join(map(str, chunk)), "outFields": code,
                                       "outSR": 4326, "f": "geojson"}).encode()
        for attempt in range(1, 4):
            try:
                with request(qurl, data=data, timeout=300) as r:
                    feats += json.loads(r.read().decode("utf-8"))["features"]
                break
            except Exception as e:
                if attempt == 3:
                    raise
                say(f"   retry {attempt}: {e}")
                time.sleep(5 * attempt)
        say(f"   {len(feats)}/{len(ids)} polygons")
    for f in feats:
        f["properties"] = {"code_18": str(f["properties"].get(code))}
    return {"type": "FeatureCollection", "features": feats}


def corine_raster(url, info):
    # Export a GeoTIFF of the box in the service's own projection at 100 m.
    sr = info.get("extent", {}).get("spatialReference", {})
    params = {"bbox": ",".join(map(str, BBOX)), "bboxSR": 4326, "imageSR": sr.get("latestWkid") or sr.get("wkid"),
              "size": "1700,2100", "format": "tiff", "pixelType": "U8", "interpolation": "RSP_NearestNeighbor",
              "f": "json"}
    res = get_json(f"{url}/exportImage", params)
    return res.get("href")


def get_corine():
    say("\n[3/4] CORINE Land Cover 2018 (EEA web service)")
    out = RAW / "corine"
    out.mkdir(parents=True, exist_ok=True)
    vec = out / "clc2018_montenegro_bbox.geojson"
    tif = out / "clc2018_montenegro_bbox.tif"
    manual = list(out.glob("*.zip")) + list(out.glob("*.gpkg")) + [p for p in out.glob("*.tif") if p != tif]
    if vec.exists() or tif.exists() or manual:
        say("   already present, skipped")
        record("CORINE Land Cover 2018", "ok", out, EEA_REST, "already present")
        return True
    try:
        for url, kind, meta in esri_layers():
            if kind == "ImageServer":
                href = corine_raster(url, meta)
                if href and download(href, tif):
                    say(f"   OK: {tif.name}")
                    record("CORINE Land Cover 2018", "ok", tif, url, "raster export, 100 m")
                    return True
            else:
                fc = corine_vector(url, meta)
                if fc:
                    vec.write_text(json.dumps(fc), encoding="utf-8")
                    say(f"   OK: {vec.name} ({len(fc['features'])} polygons)")
                    record("CORINE Land Cover 2018", "ok", vec, f"{url}/{meta['id']}", "vector query")
                    return True
        raise RuntimeError("no CLC 2018 layer with data was found")
    except Exception as e:
        say(f"   NOT DOWNLOADED: {e}")
        say("   The EEA service does not answer. Either run the script again later, or download it by hand:")
        say(f"     1. Open {CLMS_PAGE}")
        say("     2. Sign in at the top right (free EU Login account).")
        say("     3. Open the 'Download' tab, choose 'Download by area', select the country Montenegro.")
        say("     4. Choose raster 100 m (GeoTIFF), add to cart, then start the download from 'Downloads'.")
        say(f"     5. When the link arrives, save the .zip into {out}")
        record("CORINE Land Cover 2018", "missing", out, EEA_REST, str(e))
        return False


# 4. Municipality boundaries (reference) --------------------------------------------
def get_boundaries():
    say("\n[4/4] Municipality boundaries, reference file (geoBoundaries ADM1)")
    meta = get_json(GEOBOUNDARIES_API)
    dest = RAW / "boundaries" / "geoBoundaries-MNE-ADM1.geojson"
    download(meta["gjDownloadURL"], dest)
    n = meta.get("admUnitCount")
    say(f"   OK: {n} units, year {meta.get('boundaryYear')} (the map uses the newer OSM boundaries)")
    record("geoBoundaries MNE ADM1", "ok", dest, meta["gjDownloadURL"],
           f"{n} units, {meta.get('boundaryYear')}, licence {meta.get('boundaryLicense')}")


def main():
    say(f"Project folder: {ROOT}")
    failed = []
    for name, step in (("OSM", get_osm), ("DEM", get_dem), ("CORINE", get_corine), ("Boundaries", get_boundaries)):
        try:
            if step() is False:
                failed.append(name)
        except Exception as e:
            say(f"   ERROR in {name}: {e}")
            record(name, "error", None, None, str(e))
            failed.append(name)
    (RAW / "download_log.json").write_text(json.dumps(log, indent=2, ensure_ascii=False), encoding="utf-8")
    say("\nSummary:")
    for item in log["items"]:
        say(f"  {item['status']:8} {item['name']}  {item['note']}")
    if failed:
        say(f"\nNot finished: {', '.join(failed)}. Send this output to Claude.")
        sys.exit(1)
    say("\nAll done. Tell Claude: Gotovo.")


if __name__ == "__main__":
    main()
