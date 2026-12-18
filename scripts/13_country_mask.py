"""Country outline and outside mask for the web app.

The app shows only Montenegro: everything outside the border is covered by one
opaque polygon (the world with Montenegro cut out as a hole).

Reads   docs/data/regions.geojson   (5 food regions, which together cover the country)
Writes  docs/data/country.geojson   Montenegro outline (the 5 regions merged)
        docs/data/mask.geojson      world minus Montenegro

Plain Python with shapely (pip install shapely); no QGIS needed.
"""
import json
from pathlib import Path

from shapely.geometry import MultiPolygon, Polygon, box, mapping, shape
from shapely.ops import unary_union

DATA = Path(__file__).resolve().parent.parent / "docs" / "data"
GAP = 0.002  # degrees (~200 m): closes slivers left between the simplified regions


def rounded(geom):
    def ring(coords):
        return [[round(x, 5), round(y, 5)] for x, y in coords]
    polys = [geom] if isinstance(geom, Polygon) else list(geom.geoms)
    return MultiPolygon([Polygon(ring(p.exterior.coords), [ring(i.coords) for i in p.interiors]) for p in polys])


regions = json.loads((DATA / "regions.geojson").read_text(encoding="utf-8"))
country = unary_union([shape(f["geometry"]).buffer(0) for f in regions["features"]])
country = country.buffer(GAP, join_style="mitre").buffer(-GAP, join_style="mitre")
# drop holes left inside the country (gaps between regions), keep islands
polys = [country] if isinstance(country, Polygon) else list(country.geoms)
country = unary_union([Polygon(p.exterior) for p in polys if p.area > 1e-6])
country = rounded(country)
mask = rounded(box(-180, -85, 180, 85).difference(country))


def write(name, geom, props):
    fc = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": props, "geometry": mapping(geom)}]}
    (DATA / name).write_text(json.dumps(fc, separators=(",", ":")), encoding="utf-8")
    print(name, len(country.geoms) if name == "country.geojson" else "", (DATA / name).stat().st_size, "bytes")


write("country.geojson", country, {"name_me": "Crna Gora", "name_en": "Montenegro"})
write("mask.geojson", mask, {})
