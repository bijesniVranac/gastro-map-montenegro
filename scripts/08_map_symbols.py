"""Prompt 8: place symbols for the print map without overlaps.

Run inside QGIS (Python console or QGIS MCP):
    exec(open(r'<project>/scripts/08_map_symbols.py', encoding='utf-8').read())

For each map view (main map and the two insets) the script works in paper
millimetres at the view's scale:
1. places of the same type that would overlap are merged into one symbol
   with a count (n);
2. all symbols are pushed apart until no two symbols (icon + count badge)
   overlap, while a spring keeps each symbol near its true position;
3. a thin leader line is written where a symbol moved more than LEADER_MM.

Output layers in gastro_map.gpkg: `map_symbols` (points) and
`map_symbol_leaders` (lines), both with a `view` field.
"""
import math
from qgis.core import (QgsVectorLayer, QgsFeature, QgsGeometry, QgsPointXY,
                       QgsFields, QgsField, QgsVectorFileWriter,
                       QgsCoordinateTransformContext, QgsWkbTypes,
                       QgsCoordinateReferenceSystem)
from qgis.PyQt.QtCore import QVariant

ROOT = r'C:/Users/User/OneDrive/QGIS_projekti/gastro_map_montenegro'
GPKG = ROOT + '/data/processed/gastro_map.gpkg'

# view: (scale, icon size mm, extent xmin, ymin, xmax, ymax in EPSG:32634)
VIEWS = {
    'main':   (345000, 4.4, None),   # overview: merge more, insets show detail
    'boka':   (135000, 4.4, (289000, 4677000, 330000, 4712000)),
    'skadar': (150000, 4.4, (330000, 4656000, 362000, 4696000)),
}
GAP_MM = 0.7          # free space between symbols
BADGE_MM = 2.6        # count badge diameter, drawn at the icon's upper right
LEADER_MM = 2.0       # draw a leader when a symbol moved more than this
TYPES = ['restaurant', 'winery', 'farm', 'market', 'shop', 'festival']


def load_places():
    lyr = QgsVectorLayer(GPKG + '|layername=places', 'places', 'ogr')
    out = []
    for f in lyr.getFeatures():
        p = f.geometry().asPoint()
        out.append({'x': p.x(), 'y': p.y(), 'type': f['type'], 'settlement': f['settlement'],
                    'name': f['name'], 'id': f['place_id']})
    return out


def cluster_same_type(pts, thr):
    """Merge the closest same-type pair while closer than thr (mm)."""
    cl = [{'x': p['mx'], 'y': p['my'], 'type': p['type'], 'n': 1,
           'names': [p['name']], 'ids': [p['id']]} for p in pts]
    while True:
        best = None
        for i in range(len(cl)):
            for j in range(i + 1, len(cl)):
                a, b = cl[i], cl[j]
                if a['type'] != b['type']:
                    continue
                d = math.hypot(a['x'] - b['x'], a['y'] - b['y'])
                if d < thr and (best is None or d < best[0]):
                    best = (d, i, j)
        if best is None:
            return cl
        _, i, j = best
        a, b = cl[i], cl[j]
        n = a['n'] + b['n']
        a['x'] = (a['x'] * a['n'] + b['x'] * b['n']) / n
        a['y'] = (a['y'] * a['n'] + b['y'] * b['n']) / n
        a['n'] = n
        a['names'] += b['names']
        a['ids'] += b['ids']
        cl.pop(j)


def footprint(c, icon):
    """Circles (dx, dy, r) in mm that a symbol covers."""
    circ = [(0.0, 0.0, icon / 2)]
    if c['n'] > 1:
        circ.append((icon * 0.42, icon * 0.42, BADGE_MM / 2))
    return circ


def overlaps(a, b, icon):
    for ax, ay, ar in footprint(a, icon):
        for bx, by, br in footprint(b, icon):
            d = math.hypot((a['dx'] + ax) - (b['dx'] + bx),
                           (a['dy'] + ay) - (b['dy'] + by))
            if d < ar + br + GAP_MM - 1e-6:
                return True
    return False


def relax(cl, icon, iters=4000):
    for c in cl:
        c['dx'], c['dy'] = c['x'], c['y']
    for it in range(iters):
        moved = False
        for i in range(len(cl)):
            a = cl[i]
            for j in range(i + 1, len(cl)):
                b = cl[j]
                if abs(a['dx'] - b['dx']) > icon * 2 or abs(a['dy'] - b['dy']) > icon * 2:
                    continue
                if not overlaps(a, b, icon):
                    continue
                vx, vy = b['dx'] - a['dx'], b['dy'] - a['dy']
                d = math.hypot(vx, vy)
                if d < 1e-6:  # identical position: split by index
                    ang = (i * 2.399 + j) % (2 * math.pi)
                    vx, vy, d = math.cos(ang), math.sin(ang), 1.0
                need = icon + GAP_MM + (BADGE_MM * 0.7 if a['n'] > 1 or b['n'] > 1 else 0)
                push = max(need - d, 0.1) / 2
                ux, uy = vx / d, vy / d
                a['dx'] -= ux * push; a['dy'] -= uy * push
                b['dx'] += ux * push; b['dy'] += uy * push
                moved = True
        if not moved:
            return it
        # weak spring back to the true position, fading out so the last
        # iterations only separate symbols
        w = 0.03 * max(0.0, 1 - it / 1500)
        for c in cl:
            c['dx'] += (c['x'] - c['dx']) * w
            c['dy'] += (c['y'] - c['dy']) * w
    return iters


PT = 0.3528                # mm per point
FRAMES = {                 # map frame extents in EPSG:32634 (from the layout)
    'main': (283575, 4642185, 452625, 4826415),
    'boka': (288845, 4677018, 330155, 4711982),
    'skadar': (330025, 4655975, 361975, 4696025),
}
TOWN_PT, VILLAGE_PT = 9.5, 7.5


def load_settlements(places):
    from qgis.core import QgsProject
    lyr = QgsProject.instance().mapLayersByName('Settlements')[0]
    with_places = {p['settlement'] for p in places if p.get('settlement')}
    out = []
    for f in lyr.getFeatures():
        kind = f['place']
        if kind in ('city', 'town'):
            out.append((f['name'], f.geometry().asPoint(), 'town', 0 if kind == 'city' else 1))
        elif kind == 'village' and f['name'] in with_places:
            out.append((f['name'], f.geometry().asPoint(), 'village', 2))
    return out


def place_labels(view, cl, icon, settlements, k):
    """Greedy label placement around each settlement point, avoiding symbols,
    other labels and the frame edge. Returns rows and the names that did not fit."""
    fx0, fy0, fx1, fy1 = [v * k for v in FRAMES[view]]
    boxes = []  # placed label boxes (x0, y0, x1, y1) in mm
    circles = []
    for c in cl:
        for ax, ay, r in footprint(c, icon):
            circles.append((c['dx'] + ax, c['dy'] + ay, r + 0.4))

    def free(b):
        if b[0] < fx0 + 1 or b[2] > fx1 - 1 or b[1] < fy0 + 1 or b[3] > fy1 - 1:
            return False
        for o in boxes:
            if b[0] < o[2] + 0.8 and b[2] > o[0] - 0.8 and b[1] < o[3] + 0.5 and b[3] > o[1] - 0.5:
                return False
        for cx, cy, r in circles:
            nx, ny = min(max(cx, b[0]), b[2]), min(max(cy, b[1]), b[3])
            if math.hypot(cx - nx, cy - ny) < r:
                return False
        return True

    rows, missed = [], []
    cand = [s for s in settlements if view != 'main' or s[2] == 'town']
    cand.sort(key=lambda s: s[3])
    for name, pt, kind, rank in cand:
        x, y = pt.x() * k, pt.y() * k
        if not (fx0 < x < fx1 and fy0 < y < fy1):
            continue
        size = TOWN_PT if kind == 'town' else VILLAGE_PT
        w = len(name) * size * PT * (0.60 if kind == 'town' else 0.55) + 1.2
        h = size * PT * 1.05 + 0.6
        done = False
        for g in (1.0, 2.0, 3.5, 5.0, 7.0):
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)):
                cx = x + dx * (g + w / 2) if dx else x
                cy = y + dy * (g + h / 2) if dy else y
                b = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
                if free(b):
                    boxes.append(b)
                    rows.append((view, name, cx / k, cy / k, size, kind == 'town', x / k, y / k))
                    done = True
                    break
            if done:
                break
        if not done:
            missed.append(name)
        else:
            circles.append((x, y, 0.8))  # keep the settlement dot clear of later labels
    return rows, missed


def build():
    places = load_places()
    settlements = load_settlements(places)
    sym_rows, lead_rows, lab_rows, report = [], [], [], {}
    for view, (scale, icon, ext) in VIEWS.items():
        k = 1000.0 / scale  # metres -> mm
        pts = []
        for p in places:
            if ext and not (ext[0] - 3000 <= p['x'] <= ext[2] + 3000 and
                            ext[1] - 3000 <= p['y'] <= ext[3] + 3000):
                continue
            q = dict(p); q['mx'] = p['x'] * k; q['my'] = p['y'] * k
            pts.append(q)
        cl = cluster_same_type(pts, icon * (2.0 if view == 'main' else 1.0))
        it = relax(cl, icon)
        n_over = sum(1 for i in range(len(cl)) for j in range(i + 1, len(cl))
                     if overlaps(cl[i], cl[j], icon))
        shifts = [math.hypot(c['dx'] - c['x'], c['dy'] - c['y']) for c in cl]
        report[view] = {'places': len(pts), 'symbols': len(cl),
                        'overlaps': n_over, 'iterations': it,
                        'max_shift_mm': round(max(shifts), 1) if shifts else 0,
                        'leaders': sum(1 for s in shifts if s > LEADER_MM)}
        for c, s in zip(cl, shifts):
            sym_rows.append((view, c, s, k))
            if s > LEADER_MM:
                lead_rows.append((view, c, k))
        rows, missed = place_labels(view, cl, icon, settlements, k)
        lab_rows += rows
        report[view]['labels'] = len(rows)
        report[view]['labels_not_placed'] = missed
    write(sym_rows, lead_rows)
    write_labels(lab_rows)
    return report


def write(sym_rows, lead_rows):
    crs = QgsCoordinateReferenceSystem('EPSG:32634')
    opts = QgsVectorFileWriter.SaveVectorOptions()
    opts.driverName = 'GPKG'
    opts.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteLayer
    ctx = QgsCoordinateTransformContext()

    f1 = QgsFields()
    for n, t in [('view', QVariant.String), ('type', QVariant.String),
                 ('n', QVariant.Int), ('names', QVariant.String),
                 ('place_ids', QVariant.String), ('shift_mm', QVariant.Double)]:
        f1.append(QgsField(n, t))
    mem = QgsVectorLayer('Point?crs=EPSG:32634', 'map_symbols', 'memory')
    mem.dataProvider().addAttributes(f1.toList()); mem.updateFields()
    feats = []
    for view, c, s, k in sym_rows:
        f = QgsFeature(mem.fields())
        f.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(c['dx'] / k, c['dy'] / k)))
        f.setAttributes([view, c['type'], c['n'], '; '.join(c['names']),
                         ';'.join(c['ids']), round(s, 2)])
        feats.append(f)
    mem.dataProvider().addFeatures(feats)
    opts.layerName = 'map_symbols'
    QgsVectorFileWriter.writeAsVectorFormatV3(mem, GPKG, ctx, opts)

    mem2 = QgsVectorLayer('LineString?crs=EPSG:32634', 'map_symbol_leaders', 'memory')
    mem2.dataProvider().addAttributes([QgsField('view', QVariant.String),
                                       QgsField('type', QVariant.String)])
    mem2.updateFields()
    feats = []
    for view, c, k in lead_rows:
        f = QgsFeature(mem2.fields())
        f.setGeometry(QgsGeometry.fromPolylineXY([
            QgsPointXY(c['x'] / k, c['y'] / k), QgsPointXY(c['dx'] / k, c['dy'] / k)]))
        f.setAttributes([view, c['type']])
        feats.append(f)
    mem2.dataProvider().addFeatures(feats)
    opts.layerName = 'map_symbol_leaders'
    QgsVectorFileWriter.writeAsVectorFormatV3(mem2, GPKG, ctx, opts)


def write_labels(rows):
    mem = QgsVectorLayer('Point?crs=EPSG:32634', 'map_labels', 'memory')
    mem.dataProvider().addAttributes([QgsField('view', QVariant.String), QgsField('text', QVariant.String),
                                      QgsField('size_pt', QVariant.Double), QgsField('bold', QVariant.Bool),
                                      QgsField('anchor_x', QVariant.Double), QgsField('anchor_y', QVariant.Double)])
    mem.updateFields()
    feats = []
    for view, name, x, y, size, bold, ax, ay in rows:
        f = QgsFeature(mem.fields())
        f.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(x, y)))
        f.setAttributes([view, name, size, bold, ax, ay]); feats.append(f)
    mem.dataProvider().addFeatures(feats)
    opts = QgsVectorFileWriter.SaveVectorOptions()
    opts.driverName, opts.layerName = 'GPKG', 'map_labels'
    opts.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteLayer
    QgsVectorFileWriter.writeAsVectorFormatV3(mem, GPKG, QgsCoordinateTransformContext(), opts)


REPORT = build()
print(REPORT)
