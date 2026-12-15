"""Prompt 8: print layout "Gastronomska karta Crne Gore - strana 1" (A1 landscape).

Run inside QGIS after 08_map_symbols.py:
    exec(open(r'<project>/scripts/08_layout_page1.py', encoding='utf-8').read())

Builds layer styles for the print map (place icons, leaders, route
placeholder, region names, town labels) and the layout itself. Re-running
replaces the layout and the layers it adds.
"""
import math
import os
from qgis.core import *
from qgis.PyQt.QtCore import QVariant, QPointF, QSizeF, Qt
from qgis.PyQt.QtGui import QColor, QFont

ROOT = r'C:/Users/User/OneDrive/QGIS_projekti/gastro_map_montenegro'
GPKG = ROOT + '/data/processed/gastro_map.gpkg'
ICONS = ROOT + '/assets/icons'
LAYOUT_NAME = 'Gastronomska karta Crne Gore – strana 1'
SERIF, SANS = 'Georgia', 'Open Sans'
INK = QColor('#2f2a26')
CREAM = QColor('#fbf7ef')

PRJ = QgsProject.instance()
ROOT_NODE = PRJ.layerTreeRoot()

# --- place categories (max 8; 6 used). Okabe-Ito based, darkened for white icons
CATS = [
    ('restaurant', 'Konoba / restoran · Tavern / restaurant', '#c2551a', 'maki_restaurant.svg'),
    ('winery', 'Vinarija · Winery', '#8e3b74', 'temaki_grapes.svg'),
    ('farm', 'Gazdinstvo · Family farm', '#00795c', 'maki_farm.svg'),
    ('market', 'Pijaca · Market', '#0068a5', 'maki_grocery.svg'),
    ('shop', 'Prodavnica domaćih proizvoda|Local food shop', '#6b5644', 'maki_shop.svg'),
    ('festival', 'Festival', '#333333', 'maki_star.svg'),
]
ICON_MM, BADGE_MM = 4.4, 2.6   # same as in 08_map_symbols.py
ON_THIS_MAP = 'coalesce("view" = @map_id, true)'   # true in the legend (no feature)


def layer(name):
    found = PRJ.mapLayersByName(name)
    return found[0] if found else None


def add_gpkg_layer(table, name, group=None):
    """Reuse the layer if it is already in the project (removing layers that a
    layout still points to can crash QGIS), otherwise add it."""
    old = layer(name)
    if old:
        # re-point to the table: picks up a table that another script rewrote
        old.setDataSource(f'{GPKG}|layername={table}', name, 'ogr')
        old.triggerRepaint()
        return old
    lyr = QgsVectorLayer(f'{GPKG}|layername={table}', name, 'ogr')
    PRJ.addMapLayer(lyr, False)
    ROOT_NODE.insertLayer(0, lyr)
    return lyr


def dd(expr):
    return QgsProperty.fromExpression(expr)


# ---------------------------------------------------------------- symbols
def place_symbol(color, svg):
    sym = QgsMarkerSymbol()
    sym.deleteSymbolLayer(0)
    bg = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle, ICON_MM, 0, Qgis.ScaleMethod.ScaleDiameter,
                                    QColor(color), QColor('white'))
    bg.setStrokeWidth(0.35)
    ic = QgsSvgMarkerSymbolLayer(f'{ICONS}/{svg}', ICON_MM * 0.6)
    ic.setFillColor(QColor('white'))
    ic.setStrokeWidth(0)
    # base size 0 and empty character: the legend (no feature) shows no badge
    badge = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle, 0, 0, Qgis.ScaleMethod.ScaleDiameter,
                                       QColor('white'), QColor(color))
    badge.setStrokeWidth(0.3)
    badge.setOffset(QPointF(ICON_MM * 0.42, -ICON_MM * 0.42))
    txt = QgsFontMarkerSymbolLayer(SANS, ' ', BADGE_MM * 0.62, QColor(INK))
    badge.setDataDefinedProperty(QgsSymbolLayer.Property.Size, dd(f'CASE WHEN "n" > 1 THEN {BADGE_MM} ELSE 0 END'))
    txt.setFontStyle('Bold')
    txt.setOffset(QPointF(ICON_MM * 0.42, -ICON_MM * 0.42 + 0.05))
    txt.setDataDefinedProperty(QgsSymbolLayer.Property.Character, dd('to_string("n")'))
    for sl in (bg, ic):
        sl.setDataDefinedProperty(QgsSymbolLayer.Property.LayerEnabled, dd(ON_THIS_MAP))
    for sl in (badge, txt):
        sl.setDataDefinedProperty(QgsSymbolLayer.Property.LayerEnabled, dd(ON_THIS_MAP + ' AND coalesce("n", 0) > 1'))
    for sl in (bg, ic, badge, txt):
        sym.appendSymbolLayer(sl)
    return sym


def style_symbols(lyr):
    cats = [QgsRendererCategory(v, place_symbol(c, s), lab) for v, lab, c, s in CATS]
    r = QgsCategorizedSymbolRenderer('type', cats)
    # draw rarer categories on top
    r.setOrderByEnabled(True)
    r.setOrderBy(QgsFeatureRequest.OrderBy([QgsFeatureRequest.OrderByClause('n', False)]))
    lyr.setRenderer(r)


def style_leaders(lyr):
    sym = QgsLineSymbol.createSimple({'color': '#4a4440', 'width': '0.22', 'capstyle': 'round'})
    sym.symbolLayer(0).setDataDefinedProperty(QgsSymbolLayer.Property.LayerEnabled, dd(ON_THIS_MAP))
    dot = QgsMarkerLineSymbolLayer()
    dot.setPlacements(Qgis.MarkerLinePlacement.FirstVertex)
    m = QgsMarkerSymbol.createSimple({'name': 'circle', 'size': '0.9', 'color': '#4a4440',
                                      'outline_color': 'white', 'outline_width': '0.15'})
    dot.setSubSymbol(m)
    dot.setDataDefinedProperty(QgsSymbolLayer.Property.LayerEnabled, dd(ON_THIS_MAP))
    sym.appendSymbolLayer(dot)
    lyr.setRenderer(QgsSingleSymbolRenderer(sym))


def ensure_routes_layer():
    """Empty placeholder until prompt 7 writes the real `routes` table."""
    probe = QgsVectorLayer(f'{GPKG}|layername=routes', 'p', 'ogr')
    if not probe.isValid():
        mem = QgsVectorLayer('LineString?crs=EPSG:32634', 'routes', 'memory')
        mem.dataProvider().addAttributes([QgsField('route_no', QVariant.Int),
                                          QgsField('name_me', QVariant.String),
                                          QgsField('name_en', QVariant.String)])
        mem.updateFields()
        o = QgsVectorFileWriter.SaveVectorOptions()
        o.driverName, o.layerName = 'GPKG', 'routes'
        o.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteLayer
        QgsVectorFileWriter.writeAsVectorFormatV3(mem, GPKG, QgsCoordinateTransformContext(), o)
    lyr = add_gpkg_layer('routes', 'Thematic routes')
    casing = QgsSimpleLineSymbolLayer(QColor('white'), 2.3)
    line = QgsSimpleLineSymbolLayer(QColor('#9e1b32'), 1.3)
    # page-2 mini maps (ids route1..route5) show only their own route
    only_own = ("left(coalesce(@map_id, ''), 5) <> 'route' OR "
                "@map_id = 'route' || to_string(\"route_no\")")
    for sl in (casing, line):
        sl.setPenCapStyle(Qt.RoundCap); sl.setPenJoinStyle(Qt.RoundJoin)
        sl.setDataDefinedProperty(QgsSymbolLayer.Property.LayerEnabled, dd(f'coalesce({only_own}, true)'))
    lyr.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol([casing, line])))
    s = QgsPalLayerSettings()
    s.fieldName = 'route_no'
    s.placement = Qgis.LabelPlacement.Line
    s.repeatDistance = 0
    _p = s.dataDefinedProperties()
    _p.setProperty(QgsPalLayerSettings.Property.Show, dd("left(coalesce(@map_id, ''), 5) <> 'route'"))
    s.setDataDefinedProperties(_p)
    s.priority = 9
    s.placementSettings().setOverlapHandling(Qgis.LabelOverlapHandling.PreventOverlap)
    tf = QgsTextFormat(); tf.setFont(QFont(SANS)); tf.setForcedBold(True)
    tf.setSize(9); tf.setColor(QColor('white'))
    bgs = tf.background(); bgs.setEnabled(True); bgs.setType(QgsTextBackgroundSettings.ShapeCircle)
    bgs.setSizeType(QgsTextBackgroundSettings.SizeBuffer); bgs.setSize(QSizeF(1.2, 1.2))
    bgs.setFillColor(QColor('#9e1b32')); bgs.setStrokeColor(QColor('white')); bgs.setStrokeWidth(0.4)
    tf.setBackground(bgs); s.setFormat(tf)
    lyr.setLabeling(QgsVectorLayerSimpleLabeling(s)); lyr.setLabelsEnabled(True)
    return lyr


REGION_LABELS = [
    # name_me, name_en, x, y (centre of the Montenegrin name), rotation (deg, clockwise), size pt, colour
    ('Primorje i Boka', 'Coast and Boka', 309000, 4662000, 40, 30, '#1f5f8b'),
    ('Skadarsko jezero i Crmnica', 'Skadar Lake and Crmnica', 357500, 4677000, 42, 16, '#11694f'),
    ('Katunska nahija i Njeguši', 'Katunska nahija and Njeguši', 336000, 4707000, 0, 17, '#8b3f6f'),
    ('Središnja Crna Gora', 'Central Montenegro', 318000, 4760000, 0, 30, '#8a5a00'),
    ('Sjever', 'The North', 393000, 4774000, 0, 50, '#4f4a8c'),
]
MAIN_SCALE = 345000
PT = 0.3528  # mm per point


def pair_rows(me, en, x, y, rot, size, col):
    en_size = round(size * 0.42, 1)
    d_mm = size * PT * 0.62 + en_size * PT * 0.75
    a = math.radians(rot)
    k = MAIN_SCALE / 1000.0
    return [('me', me, x, y, rot, size, col),
            ('en', en, x - math.sin(a) * d_mm * k, y - math.cos(a) * d_mm * k, rot, en_size, col)]


def region_label_rows():
    """One row per text line: Montenegrin name (Georgia italic) and English name below it.
    Each pair is nudged up to 6 km so that it covers no place symbol or place name."""
    rows = []
    steps = range(-6000, 6001, 1500)
    for me, en, x, y, rot, size, col in REGION_LABELS:
        best = None
        for dx in steps:
            for dy in steps:
                cand = pair_rows(me, en, x + dx, y + dy, rot, size, col)
                hits = sum(n for _, n in label_hits(cand))
                key = (hits, abs(dx) + abs(dy))
                if best is None or key < best[0]:
                    best = (key, cand)
        rows += best[1]
    return rows


_OBSTACLES = None


def label_hits(rows):
    """Count print symbols (main view) under each region name's box."""
    global _OBSTACLES
    if _OBSTACLES is None:
        sym = QgsVectorLayer(f'{GPKG}|layername=map_symbols', 's', 'ogr')
        _OBSTACLES = [f.geometry().asPoint() for f in sym.getFeatures() if f['view'] == 'main']
        nm = QgsVectorLayer(f'{GPKG}|layername=map_labels', 'n', 'ogr')
        _OBSTACLES += [f.geometry().asPoint() for f in nm.getFeatures() if f['view'] == 'main']
    pts = _OBSTACLES
    k = MAIN_SCALE / 1000.0
    out = []
    for kind, txt, x, y, rot, size, col in rows:
        w = len(txt) * size * PT * (0.50 if kind == 'me' else 0.55) / 2 + 2.6
        h = size * PT * 0.55 + 2.6
        a = math.radians(rot)
        n = 0
        for p in pts:
            dx, dy = (p.x() - x) / k, (p.y() - y) / k
            # rotate into the label frame (map y up, clockwise rotation)
            u = dx * math.cos(a) - dy * math.sin(a)
            v = dx * math.sin(a) + dy * math.cos(a)
            if abs(u) <= w and abs(v) <= h:
                n += 1
        out.append((txt, n))
    return out


def region_label_layer():
    rows = region_label_rows()
    mem = QgsVectorLayer('Point?crs=EPSG:32634', 'region_labels', 'memory')
    mem.dataProvider().addAttributes([QgsField(n, t) for n, t in [
        ('kind', QVariant.String), ('text', QVariant.String), ('rotation', QVariant.Double),
        ('size_pt', QVariant.Double), ('colour', QVariant.String)]])
    mem.updateFields()
    feats = []
    for kind, txt, x, y, rot, size, col in rows:
        f = QgsFeature(mem.fields())
        f.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(x, y)))
        f.setAttributes([kind, txt, rot, size, col]); feats.append(f)
    mem.dataProvider().addFeatures(feats)
    o = QgsVectorFileWriter.SaveVectorOptions()
    o.driverName, o.layerName = 'GPKG', 'region_labels'
    o.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteLayer
    QgsVectorFileWriter.writeAsVectorFormatV3(mem, GPKG, QgsCoordinateTransformContext(), o)
    lyr = add_gpkg_layer('region_labels', 'Region names (print)')
    lyr.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'size': '0', 'outline_style': 'no'})))
    root = QgsRuleBasedLabeling.Rule(None)
    for kind in ('me', 'en'):
        s = QgsPalLayerSettings()
        s.fieldName = 'text'
        s.placement = Qgis.LabelPlacement.OverPoint
        tf = QgsTextFormat()
        if kind == 'me':
            f = QFont(SERIF); f.setItalic(True); f.setLetterSpacing(QFont.AbsoluteSpacing, 1.5)
            tf.setOpacity(0.85)
        else:
            f = QFont(SANS); f.setLetterSpacing(QFont.AbsoluteSpacing, 0.8)
            tf.setOpacity(0.9)
        tf.setFont(f); tf.setSize(20)
        buf = tf.buffer(); buf.setEnabled(True); buf.setSize(1.2 if kind == 'me' else 0.8)
        buf.setColor(CREAM); buf.setOpacity(0.8)
        tf.setBuffer(buf)
        s.setFormat(tf)
        props = s.dataDefinedProperties()
        props.setProperty(QgsPalLayerSettings.Property.Size, dd('"size_pt"'))
        props.setProperty(QgsPalLayerSettings.Property.Color, dd('"colour"'))
        props.setProperty(QgsPalLayerSettings.Property.LabelRotation, dd('"rotation"'))
        props.setProperty(QgsPalLayerSettings.Property.Show, dd("@map_id = 'main'"))
        s.setDataDefinedProperties(props)
        s.placementSettings().setOverlapHandling(Qgis.LabelOverlapHandling.AllowOverlapIfRequired)
        s.priority = 10
        s.obstacleSettings().setIsObstacle(False)
        r = QgsRuleBasedLabeling.Rule(s)
        r.setFilterExpression(f"\"kind\" = '{kind}'")
        root.appendChild(r)
    lyr.setLabeling(QgsRuleBasedLabeling(root)); lyr.setLabelsEnabled(True)
    print('region names over symbols:', label_hits(rows))
    return lyr


def settlement_labels():
    """Town and village names come from `map_labels` (placed by 08_map_symbols.py
    so they never touch a symbol). The ordinary Settlements labels stay for other maps."""
    st = layer('Settlements')
    if st.labeling():
        lab = st.labeling().clone()
        if isinstance(lab, QgsRuleBasedLabeling):
            for r in lab.rootRule().children():
                if '@map_id' in (r.filterExpression() or ''):
                    continue
                r.setFilterExpression(f"({r.filterExpression() or 'TRUE'}) AND "
                                      "coalesce(@map_id, '') NOT IN ('main','boka','skadar')")
        st.setLabeling(lab)
    lyr = add_gpkg_layer('map_labels', 'Place names (print)')
    lyr.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'size': '0', 'outline_style': 'no'})))
    s = QgsPalLayerSettings()
    s.fieldName = 'text'
    s.placement = Qgis.LabelPlacement.OverPoint
    tf = QgsTextFormat(); tf.setFont(QFont(SANS)); tf.setSize(9); tf.setColor(INK)
    b = tf.buffer(); b.setEnabled(True); b.setSize(0.8); b.setColor(QColor('white')); b.setOpacity(0.85)
    tf.setBuffer(b); s.setFormat(tf)
    props = s.dataDefinedProperties()
    props.setProperty(QgsPalLayerSettings.Property.Size, dd('"size_pt"'))
    props.setProperty(QgsPalLayerSettings.Property.Bold, dd('"bold"'))
    props.setProperty(QgsPalLayerSettings.Property.Show, dd(ON_THIS_MAP))
    s.setDataDefinedProperties(props)
    s.placementSettings().setOverlapHandling(Qgis.LabelOverlapHandling.AllowOverlapIfRequired)
    s.obstacleSettings().setIsObstacle(False)
    lyr.setLabeling(QgsVectorLayerSimpleLabeling(s)); lyr.setLabelsEnabled(True)
    return lyr


def bilingual_labels():
    reg = layer('Gastro regions')
    names = {'R1': 'Primorje i Boka|Coast and Boka', 'R2': 'Skadarsko jezero i Crmnica|Skadar Lake and Crmnica',
             'R3': 'Katunska nahija i Njeguši|Katunska nahija and Njeguši',
             'R4': 'Središnja Crna Gora|Central Montenegro', 'R5': 'Sjever|The North'}
    r = reg.renderer()
    for i, c in enumerate(r.categories()):
        r.updateCategoryLabel(i, names.get(c.value(), c.label()))
        col = QColor(c.symbol().color())
        fill = QgsSimpleFillSymbolLayer(QColor(col.red(), col.green(), col.blue(), 24), Qt.SolidPattern,
                                        QColor(col.red(), col.green(), col.blue(), 190), Qt.DashLine, 0.55)
        r.updateCategorySymbol(i, QgsFillSymbol([fill]))
    reg.setLabelsEnabled(False)
    ter = layer('Terrain')
    tn = {'221': 'Vinogradi · Vineyards', '223': 'Maslinjaci · Olive groves', '222': 'Voćnjaci · Orchards',
          '231/321': 'Pašnjaci i planinske livade|Pastures and mountain meadows'}
    r = ter.renderer()
    for i, c in enumerate(r.categories()):
        r.updateCategoryLabel(i, tn.get(c.value(), c.label()))


# ---------------------------------------------------------------- layers
_old_layout = PRJ.layoutManager().layoutByName(LAYOUT_NAME)
if _old_layout:
    PRJ.layoutManager().removeLayout(_old_layout)
symbols = add_gpkg_layer('map_symbols', 'Places (print symbols)')
style_symbols(symbols)
leaders = add_gpkg_layer('map_symbol_leaders', 'Place leaders (print)')
style_leaders(leaders)
routes = ensure_routes_layer()
regions_lbl = region_label_layer()
place_names = settlement_labels()
bilingual_labels()
# symbols are obstacles for town labels
for l in (symbols,):
    l.setLabelsEnabled(False)

BASE = ['Hypsometry (DEM)', 'Hillshade', 'Terrain', 'Gastro regions', 'Lakes and reservoirs',
        'Rivers and streams', 'Sea', 'Coastline', 'Roads', 'Outside Montenegro (mask)', 'Country border',
        'Settlements']
TOP = [regions_lbl, place_names, symbols, leaders, routes]


def map_layers():
    # top to bottom
    return TOP + [layer(n) for n in reversed(BASE)]


# symbols must also block settlement labels: make the symbol layer an obstacle via dummy labeling
obst = QgsPalLayerSettings(); obst.fieldName = "''"; obst.isExpression = True
obst.obstacleSettings().setIsObstacle(True)
obst.obstacleSettings().setFactor(2.0)
obst_props = obst.dataDefinedProperties()
obst_props.setProperty(QgsPalLayerSettings.Property.IsObstacle, dd(ON_THIS_MAP))
obst.setDataDefinedProperties(obst_props)
symbols.setLabeling(QgsVectorLayerSimpleLabeling(obst)); symbols.setLabelsEnabled(True)

# ---------------------------------------------------------------- layout
lm = PRJ.layoutManager()
old = lm.layoutByName(LAYOUT_NAME)
if old:
    lm.removeLayout(old)
L = QgsPrintLayout(PRJ)
L.initializeDefaults()
L.setName(LAYOUT_NAME)
lm.addLayout(L)
page = L.pageCollection().page(0)
page.setPageSize(QgsLayoutSize(841, 594, QgsUnitTypes.LayoutMillimeters))
psym = QgsFillSymbol.createSimple({'color': CREAM.name(), 'outline_style': 'no'})
L.pageCollection().setPageStyleSymbol(psym)
MM = QgsUnitTypes.LayoutMillimeters


def place(item, x, y, w, h):
    item.attemptMove(QgsLayoutPoint(x, y, MM))
    item.attemptResize(QgsLayoutSize(w, h, MM))


def frame(item, width=0.35, color='#6d625a'):
    item.setFrameEnabled(True)
    item.setFrameStrokeWidth(QgsLayoutMeasurement(width, MM))
    item.setFrameStrokeColor(QColor(color))


def add_map(id_, x, y, w, h, center, scale, layers):
    m = QgsLayoutItemMap(L)
    m.setId(id_)
    L.addLayoutItem(m)
    place(m, x, y, w, h)
    m.setLayers(layers); m.setKeepLayerSet(True)
    m.setBackgroundColor(QColor('#dfe9ee'))
    m.zoomToExtent(QgsRectangle(center[0] - 1, center[1] - 1, center[0] + 1, center[1] + 1))
    m.setScale(scale)
    frame(m)
    return m


def label(text, x, y, w, h, size, font=SANS, bold=False, italic=False, color=INK,
          align=Qt.AlignLeft, valign=Qt.AlignTop, html=False):
    lab = QgsLayoutItemLabel(L)
    lab.setText(text)
    tf = QgsTextFormat(); f = QFont(font); f.setItalic(italic); tf.setFont(f)
    tf.setSize(size); tf.setColor(QColor(color)); tf.setForcedBold(bold)
    if html:
        lab.setMode(QgsLayoutItemLabel.ModeHtml)
    lab.setTextFormat(tf)
    lab.setHAlign(align); lab.setVAlign(valign)
    L.addLayoutItem(lab)
    place(lab, x, y, w, h)
    return lab


def box(x, y, w, h, fill=CREAM.name(), opacity=0.92, stroke='#6d625a', sw='0.3'):
    s = QgsLayoutItemShape(L)
    s.setShapeType(QgsLayoutItemShape.Rectangle)
    s.setSymbol(QgsFillSymbol.createSimple({'color': fill, 'outline_color': stroke, 'outline_width': sw}))
    s.setItemOpacity(opacity)
    L.addLayoutItem(s)
    place(s, x, y, w, h)
    return s


LAYERS = map_layers()
# main map: A1 landscape, 1:345 000
main = add_map('main', 15, 15, 490, 534, (368100, 4734300), 345000, LAYERS)
# insets A (Boka + Budva) and B (Skadar Lake, Crmnica, Bar)
boka_ext = QgsRectangle(289000, 4677000, 330000, 4712000)
skad_ext = QgsRectangle(330000, 4656000, 362000, 4696000)
boka = add_map('boka', 520, 15, 306, 259, (boka_ext.center().x(), boka_ext.center().y()), 135000, LAYERS)
skad = add_map('skadar', 520, 282, 213, 267, (skad_ext.center().x(), skad_ext.center().y()), 150000, LAYERS)
for m in (boka, skad):
    m.setBackgroundColor(QColor('#dfe9ee'))

for ins, tag in ((boka, 'A'), (skad, 'B')):
    ov = QgsLayoutItemMapOverview(f'inset {tag}', main)
    ov.setLinkedMap(ins)
    ov.setFrameSymbol(QgsFillSymbol.createSimple({'color': '0,0,0,0', 'outline_color': '#2f2a26',
                                                  'outline_width': '0.5', 'outline_style': 'dash'}))
    main.overviews().addOverview(ov)

# inset titles (tab in the upper left corner of each inset)
box(522, 17, 150, 14, opacity=0.95)
label('<b style="font-family:Georgia">A</b>&nbsp; Boka Kotorska i Budva'
      '<br><span style="font-size:9pt">Bay of Kotor and Budva · 1:135 000</span>',
      525, 18, 146, 13, 13, html=True)
box(522, 284, 150, 14, opacity=0.95)
label('<b style="font-family:Georgia">B</b>&nbsp; Skadarsko jezero, Crmnica i Bar'
      '<br><span style="font-size:9pt">Skadar Lake, Crmnica and Bar · 1:150 000</span>',
      525, 285, 146, 13, 13, html=True)


# overview letters on the main map
def map_point_to_layout(m, x, y):
    e = m.extent()
    px = m.pos().x() + (x - e.xMinimum()) / e.width() * m.rect().width()
    py = m.pos().y() + (e.yMaximum() - y) / e.height() * m.rect().height()
    return px, py


for ext, tag in ((boka_ext, 'A'), (skad_ext, 'B')):
    px, py = map_point_to_layout(main, ext.xMinimum(), ext.yMinimum())  # inside, bottom left (sea)
    box(px + 0.6, py - 8.0, 8, 7.4, opacity=0.95, sw='0.3')
    label(f'<b>{tag}</b>', px + 0.6, py - 7.8, 8, 7.4, 14, font=SERIF, html=True, align=Qt.AlignHCenter)

# title block (over Bosnia and Herzegovina, outside the country)
box(22, 22, 178, 74, opacity=0.93)
label('Okusi Crnu Goru', 28, 25, 170, 20, 44, font=SERIF, bold=True, color='#7a2a1e')
label('Taste Montenegro', 28, 46, 170, 15, 30, font=SERIF, italic=True, color='#7a2a1e')
label('Gastronomska karta: od Boke do Pljevalja, od konobe do katuna<br>'
      '<i>A food map: from the Bay of Kotor to Pljevlja, from tavern to mountain dairy</i>',
      28, 64, 170, 14, 12.5, html=True)
label('384 mjesta · 5 gastronomskih regija · zaštićeni proizvodi i teren<br>'
      '<i>384 places · 5 food regions · protected products and their terrain</i>',
      28, 80, 170, 14, 10, color='#5a514b', html=True)

# legend (over Albania, bottom right of the main map)
LEG_X, LEG_Y, LEG_W, LEG_H = 314, 372, 184, 170
box(LEG_X, LEG_Y, LEG_W, LEG_H, opacity=0.95)
label('Legenda · Legend', LEG_X + 4, LEG_Y + 3, 100, 9, 15, font=SERIF, bold=True)
leg = QgsLayoutItemLegend(L)
L.addLayoutItem(leg)
leg.setLinkedMap(main)
leg.setAutoUpdateModel(False)
leg.setTitle('')
lroot = leg.model().rootGroup()
lroot.clear()
for lyr, title in ((symbols, 'Mjesta · Places'), (routes, 'Tematske rute · Thematic routes'),
                   (layer('Gastro regions'), 'Gastronomske regije · Food regions'),
                   (layer('Terrain'), 'Teren proizvoda · Product terrain')):
    n = lroot.addLayer(lyr)
    n.setCustomProperty('legend/title-label', title)
    QgsLegendRenderer.setNodeLegendStyle(n, QgsLegendStyle.Subgroup)
rnode = lroot.findLayer(routes.id())
rnode.setCustomProperty('legend/label-0', 'Jednodnevna ruta (broj)|One-day route (number)')
leg.model().refreshLayerLegend(rnode)
leg.setColumnCount(2)
leg.setSplitLayer(False)
leg.setEqualColumnWidth(False)
leg.setSymbolWidth(6); leg.setSymbolHeight(4.8)
leg.setColumnSpace(6)
for st, size, bold in ((QgsLegendStyle.Subgroup, 11, True), (QgsLegendStyle.SymbolLabel, 9.5, False)):
    tf = QgsTextFormat(); tf.setFont(QFont(SANS)); tf.setSize(size); tf.setForcedBold(bold); tf.setColor(INK)
    leg.rstyle(st).setTextFormat(tf)
leg.rstyle(QgsLegendStyle.Subgroup).setMargin(QgsLegendStyle.Top, 3)
leg.setWrapString('|')
leg.setBackgroundEnabled(False)
leg.setResizeToContents(False)
place(leg, LEG_X + 3, LEG_Y + 13, LEG_W - 6, LEG_H - 62)
leg.adjustBoxSize()
# list of routes (from the routes table written by 07_routes.py)
_rl = []
for f in sorted(routes.getFeatures(), key=lambda f: f['route_no']):
    _rl.append(f"<b>{f['route_no']}</b>&nbsp; {f['name_me']} · <i>{f['name_en']}</i> "
               f"<span style=\"color:#5a514b\">({str(f['total_h']).replace('.', ',')} h)</span>")
if _rl:
    label('<br>'.join(_rl), LEG_X + 4, LEG_Y + 88, 88, 34, 8, html=True)
badge_demo = QgsLayoutItemShape(L)
badge_demo.setShapeType(QgsLayoutItemShape.Ellipse)
badge_demo.setSymbol(QgsFillSymbol.createSimple({'color': 'white', 'outline_color': '#c2551a', 'outline_width': '0.3'}))
L.addLayoutItem(badge_demo)
place(badge_demo, LEG_X + 4, LEG_Y + LEG_H - 46.6, BADGE_MM + 0.4, BADGE_MM + 0.4)
label('<b>3</b>', LEG_X + 4, LEG_Y + LEG_H - 46.75, BADGE_MM + 0.4, BADGE_MM + 0.4, 5.5, html=True,
      align=Qt.AlignHCenter, valign=Qt.AlignVCenter)
label('&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Broj mjesta u grupi · Number of places in the group<br>'
      'Tanka linija vodi do tačne lokacije · A thin line leads to the exact location<br>'
      'Vožnja bez gužvi; stanice i vremena na strani 2 · Free-flow driving; stops and times on page 2<br>'
      '<span style="color:#5a514b">Teren: OSM, privremeno umjesto CORINE 2018 · Terrain: OSM, '
      'provisional until CORINE 2018</span>',
      LEG_X + 4, LEG_Y + LEG_H - 47, LEG_W - 8, 22, 8.5, html=True)

# scale bars
def scalebar(m, x, y, units, segs, size_seg, label_text):
    sb = QgsLayoutItemScaleBar(L)
    sb.setLinkedMap(m)
    sb.setStyle('Single Box')
    sb.setUnits(QgsUnitTypes.DistanceKilometers)
    sb.setUnitLabel('km')
    sb.setNumberOfSegments(segs); sb.setNumberOfSegmentsLeft(0)
    sb.setUnitsPerSegment(size_seg)
    sb.setHeight(2.2)
    tf = QgsTextFormat(); tf.setFont(QFont(SANS)); tf.setSize(9); tf.setColor(INK)
    sb.setTextFormat(tf)
    L.addLayoutItem(sb)
    sb.attemptMove(QgsLayoutPoint(x, y, MM))
    sb.update()
    return sb


scalebar(main, LEG_X + 40, LEG_Y + LEG_H - 18, 'km', 4, 5, '')
label('1 : 345 000', LEG_X + 4, LEG_Y + LEG_H - 14, 36, 7, 11, bold=True)
scalebar(boka, 690, 262, 'km', 2, 2, '')
scalebar(skad, 524, 538, 'km', 2, 2, '')

# north arrow (simple, from QGIS SVG library)
na = QgsLayoutItemPicture(L)
na.setPicturePath(QgsApplication.svgPaths()[0] + 'arrows/NorthArrow_02.svg')
L.addLayoutItem(na)
place(na, LEG_X + LEG_W - 14, LEG_Y + LEG_H - 21, 10, 17)

# locator map (Balkans) in the Adriatic, bottom left
wm = QgsApplication.pkgDataPath() + '/resources/data/world_map.gpkg'
loc_lyr = layer('Locator countries')
if loc_lyr is None:
    loc_lyr = QgsVectorLayer(wm + '|layername=countries', 'Locator countries', 'ogr')
    PRJ.addMapLayer(loc_lyr, False)
    ROOT_NODE.addLayer(loc_lyr).setItemVisibilityChecked(False)
loc_lyr.setRenderer(QgsRuleBasedRenderer(QgsFillSymbol.createSimple({})))
rr = QgsRuleBasedRenderer.Rule(None)
r1 = QgsRuleBasedRenderer.Rule(QgsFillSymbol.createSimple({'color': '#9e1b32', 'outline_color': 'white',
                                                         'outline_width': '0.2'}), filterExp="\"ISO_A3\" = 'MNE'")
r2 = QgsRuleBasedRenderer.Rule(QgsFillSymbol.createSimple({'color': '#e8dfcf', 'outline_color': '#a89a88',
                                                         'outline_width': '0.15'}), filterExp='ELSE')
rr.appendChild(r1); rr.appendChild(r2)
loc_lyr.setRenderer(QgsRuleBasedRenderer(rr))
box(22, 101, 62, 66, opacity=0.95)
loc = QgsLayoutItemMap(L)
loc.setId('locator')
L.addLayoutItem(loc)
place(loc, 24, 103, 58, 54)
loc.setCrs(QgsCoordinateReferenceSystem('EPSG:3035'))
loc.setLayers([loc_lyr]); loc.setKeepLayerSet(True)
loc.setBackgroundColor(QColor('#dfe9ee'))
tr = QgsCoordinateTransform(QgsCoordinateReferenceSystem('EPSG:4326'),
                            QgsCoordinateReferenceSystem('EPSG:3035'), PRJ)
loc.zoomToExtent(tr.transformBoundingBox(QgsRectangle(10.0, 38.5, 28.0, 48.5)))
frame(loc, 0.25)
label('Crna Gora u Evropi<br><i>Montenegro in Europe</i>', 24, 157.5, 58, 9, 8, align=Qt.AlignHCenter, html=True)

# QR placeholder and web note (right column, beside inset B)
box(741, 282, 85, 267, opacity=1)
qr = QgsLayoutItemPicture(L)  # made by scripts/11_qr_code.py
qr.setPicturePath(ROOT + '/assets/qr_web_app.svg')
qr.setResizeMode(QgsLayoutItemPicture.Zoom)
L.addLayoutItem(qr)
place(qr, 748.5, 292, 70, 70)
label('<b>Web karta · Web map</b><br>bijesnivranac.github.io/<br>gastro-map-montenegro<br>Blizu mene, šta da probam, šta je u sezoni.<br>'
      '<i>Near me, what to taste, what is in season.</i><br><br>'
      '<b>Kako čitati kartu</b><br>Boja i ikona = vrsta mjesta. Pastelne površine su '
      'gastronomske regije, zeleno, ljubičasto i maslinasto je teren proizvoda.<br>'
      '<i>How to read the map: colour and icon = type of place. Pastel areas are food regions; '
      'green, purple and olive patches show where products grow.</i><br><br>'
      '<b>Strana 2 · Page 2</b><br>Kalendar, rute i proizvodi<br><i>Calendar, routes and products</i>',
      746, 368, 76, 176, 9.5, html=True)

# footer
L_FOOT_Y = 555
box(15, L_FOOT_Y, 811, 24, opacity=1, stroke='#6d625a')
label('<b>Provjerite radno vrijeme i najavite posjetu · <i>Check opening hours and call ahead</i></b> · '
      '326 od 384 mjesta nije potvrđeno iz zvaničnog ili drugog izvora; status svakog mjesta je u web aplikaciji · '
      '<i>326 of 384 places are unverified; the web app shows the status of each</i>',
      15, L_FOOT_Y + 2, 811, 8, 10, align=Qt.AlignHCenter, color='#7a2a1e', html=True)
label('<b>Izvori · Sources:</b> FAO. 2021. <i>Atlas tipične hrane iz Crne Gore / Atlas of typical food from Montenegro</i>. '
      'FAO–EBRD, Rim. doi:10.4060/ca8339b (CC BY-NC-SA 3.0 IGO; korišćene samo činjenice, uz navođenje stranica). '
      'Ministarstvo poljoprivrede, šumarstva i vodoprivrede: <i>Registar šema kvaliteta</i> i <i>Registar oznaka porijekla '
      'i geografskih oznaka vina</i>, gov.me (decembar 2026). © OpenStreetMap contributors (ODbL 1.0). '
      'Copernicus DEM GLO-30 © DLR e.V. 2010–2014 i © Airbus 2014–2018, EU i ESA. Monstat, turističke organizacije, '
      'Gorska trpeza. Teren: OSM, privremeno umjesto CORINE 2018. Ikone: Maki (Mapbox) i Temaki, CC0.',
      20, L_FOOT_Y + 10, 640, 13.5, 8, html=True)
label('Podaci provjereni / Data checked: 11–15. 12. 2026<br>Karta / Map: decembar 2026 · December 2026<br>'
      'Autor / Author: Djordje · UTM 34N (EPSG:32634)',
      665, L_FOOT_Y + 9.5, 158, 14, 8, align=Qt.AlignRight, html=True)

L.refresh()
print('layout items:', len(L.items()))
print('main extent', main.extent().toString(0), 'scale', round(main.scale()))
print('boka', boka.extent().toString(0), 'skadar', skad.extent().toString(0))
print('legend size', leg.rect().width(), leg.rect().height())
