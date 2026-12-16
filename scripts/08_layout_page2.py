"""Prompt 9: print layout "Gastronomska karta Crne Gore – strana 2" (A1 landscape).

Run inside QGIS after 08_layout_page1.py (it styles the routes layer):
    exec(open(r'<project>/scripts/08_layout_page2.py', encoding='utf-8').read())

Content: (1) food calendar from prompt 5 (output/calendar_page2_print.svg, made by
05_calendar.py), (2) the five day routes from prompt 7 with mini maps, stops and times,
(3) "Products of Montenegro" from products.csv with short descriptions in our own words
(scripts/product_blurbs.py), protected products highlighted, (4) QR and contact.
Same paper, fonts (Georgia + Open Sans), colours and footer as page 1.
"""
import csv
import importlib.util
from html import escape
from qgis.core import *
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QColor, QFont

ROOT = r'C:/Users/User/OneDrive/QGIS_projekti/gastro_map_montenegro'
GPKG = ROOT + '/data/processed/gastro_map.gpkg'
LAYOUT_NAME = 'Gastronomska karta Crne Gore – strana 2'
SERIF, SANS = 'Georgia', 'Open Sans'
INK, CREAM, WINE, ROUTE = '#2f2a26', '#fbf7ef', '#7a2a1e', '#9e1b32'
MM = QgsUnitTypes.LayoutMillimeters
PRJ = QgsProject.instance()

spec = importlib.util.spec_from_file_location('blurbs', ROOT + '/scripts/product_blurbs.py')
_b = importlib.util.module_from_spec(spec); spec.loader.exec_module(_b)
BLURBS = _b.BLURBS


def layer(name):
    found = PRJ.mapLayersByName(name)
    return found[0] if found else None


def dd(expr):
    return QgsProperty.fromExpression(expr)


# ---------------------------------------------------------------- route stops layer
def stops_layer():
    lyr = layer('Route stops (print)')
    src = f'{GPKG}|layername=route_stops'
    if lyr is None:
        lyr = QgsVectorLayer(src, 'Route stops (print)', 'ogr')
        PRJ.addMapLayer(lyr, False)
        PRJ.layerTreeRoot().insertLayer(0, lyr)
    else:
        lyr.setDataSource(src, 'Route stops (print)', 'ogr')
    own = "@map_id = 'route' || to_string(\"route_no\")"
    end = "\"stop_kind\" IN ('start', 'end')"
    sym = QgsMarkerSymbol()
    sym.deleteSymbolLayer(0)
    c = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle, 4.2, 0, Qgis.ScaleMethod.ScaleDiameter,
                                   QColor('white'), QColor(ROUTE))
    c.setStrokeWidth(0.45)
    c.setDataDefinedProperty(QgsSymbolLayer.Property.LayerEnabled, dd(f'{own} AND NOT {end}'))
    t = QgsFontMarkerSymbolLayer(SANS, ' ', 2.9, QColor(ROUTE))
    t.setFontStyle('Bold')
    t.setDataDefinedProperty(QgsSymbolLayer.Property.Character, dd('to_string("seq")'))
    t.setDataDefinedProperty(QgsSymbolLayer.Property.LayerEnabled, dd(f'{own} AND NOT {end}'))
    s = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Square, 3.6, 0, Qgis.ScaleMethod.ScaleDiameter,
                                   QColor(ROUTE), QColor('white'))
    s.setStrokeWidth(0.4)
    s.setDataDefinedProperty(QgsSymbolLayer.Property.LayerEnabled, dd(f'{own} AND {end}'))
    for sl in (s, c, t):
        sym.appendSymbolLayer(sl)
    lyr.setRenderer(QgsSingleSymbolRenderer(sym))
    lyr.setLabelsEnabled(False)
    return lyr


# ---------------------------------------------------------------- layout helpers
lm = PRJ.layoutManager()
old = lm.layoutByName(LAYOUT_NAME)
if old:
    lm.removeLayout(old)
STOPS = stops_layer()
L = QgsPrintLayout(PRJ)
L.initializeDefaults()
L.setName(LAYOUT_NAME)
lm.addLayout(L)
L.pageCollection().page(0).setPageSize(QgsLayoutSize(841, 594, MM))
L.pageCollection().setPageStyleSymbol(QgsFillSymbol.createSimple({'color': CREAM, 'outline_style': 'no'}))


def place(item, x, y, w, h):
    item.attemptMove(QgsLayoutPoint(x, y, MM))
    item.attemptResize(QgsLayoutSize(w, h, MM))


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


def box(x, y, w, h, fill=CREAM, opacity=1.0, stroke='#6d625a', sw='0.3', shape=QgsLayoutItemShape.Rectangle):
    s = QgsLayoutItemShape(L)
    s.setShapeType(shape)
    s.setSymbol(QgsFillSymbol.createSimple({'color': fill, 'outline_color': stroke, 'outline_width': sw,
                                            'outline_style': 'solid' if sw != '0' else 'no'}))
    s.setItemOpacity(opacity)
    L.addLayoutItem(s)
    place(s, x, y, w, h)
    return s


def section_title(n, me, en, x, y, w):
    box(x, y + 1, 8.5, 8.5, fill=WINE, stroke=WINE, sw='0', shape=QgsLayoutItemShape.Ellipse)
    label(f'<b>{n}</b>', x, y + 1.2, 8.5, 8.5, 13, font=SERIF, color='white', html=True,
          align=Qt.AlignHCenter, valign=Qt.AlignVCenter)
    label(f'<b>{me}</b> <span style="color:#7a2a1e">·</span> <i>{en}</i>', x + 11, y, w - 11, 11, 18,
          font=SERIF, html=True, color=WINE)
    line = QgsLayoutItemShape(L)
    line.setShapeType(QgsLayoutItemShape.Rectangle)
    line.setSymbol(QgsFillSymbol.createSimple({'color': WINE, 'outline_style': 'no'}))
    L.addLayoutItem(line)
    place(line, x, y + 11.5, w, 0.4)


# ---------------------------------------------------------------- header
label('Okusi Crnu Goru', 15, 12, 200, 18, 30, font=SERIF, bold=True, color=WINE)
label('Taste Montenegro', 128, 16.5, 120, 12, 20, font=SERIF, italic=True, color=WINE)
label('Strana 2: kada, kuda i šta probati · <i>Page 2: when, where to go and what to taste</i>',
      250, 18.5, 576, 10, 13, html=True, color='#5a514b', align=Qt.AlignRight)

# ---------------------------------------------------------------- (1) calendar
COL1_X, COL1_W = 15, 405
section_title(1, 'Gastronomski kalendar', 'Food calendar', COL1_X, 34, COL1_W)
cal = QgsLayoutItemPicture(L)
cal.setPicturePath(ROOT + '/output/calendar_page2_print.svg')
cal.setResizeMode(QgsLayoutItemPicture.Zoom)
L.addLayoutItem(cal)
place(cal, COL1_X, 48, COL1_W, COL1_W * 940 / 1600)
CAL_BOTTOM = 48 + COL1_W * 940 / 1600

# ---------------------------------------------------------------- (2) routes
RY = CAL_BOTTOM + 6
section_title(2, 'Pet jednodnevnih ruta', 'Five day trips by car', COL1_X, RY, COL1_W)
routes = layer('Thematic routes')
rinfo = {f['route_no']: f for f in routes.getFeatures()}
stops = {}
with open(ROOT + '/data/processed/routes.csv', encoding='utf-8-sig') as fh:
    for r in csv.DictReader(fh):
        stops.setdefault(int(r['route_no']), []).append(r)
THEME = {
    1: ('vranac i kratošija sa kamenih terasa Crmnice', 'Vranac and Kratošija from Crmnica terraces'),
    2: ('Njeguški pršut i sir, med, vino Riječke nahije', 'Njeguši ham and cheese, honey, Riječka wine'),
    3: ('Durmitorski skorup i Pljevaljski sir na gazdinstvima', 'Durmitor skorup and Pljevlja cheese on farms'),
    4: ('pijaca, riba i plodovi mora, vino Boke', 'market, fish and seafood, Bay of Kotor wine'),
    5: ('Plantaže i porodične vinarije Podgoričkog subregiona', 'Plantaže and family wineries near Podgorica'),
}
BASE = ['Route stops (print)', 'Thematic routes', 'Settlements', 'Country border', 'Outside Montenegro (mask)',
        'Roads', 'Coastline', 'Sea', 'Rivers and streams', 'Lakes and reservoirs', 'Hillshade', 'Hypsometry (DEM)']
mini_layers = [layer(n) for n in BASE if layer(n)]
CARD_Y = RY + 15
CARD_W, GAP = 78.2, 3.5
CARD_H = 549 - CARD_Y
MAP_H = 100


def hm(minutes):
    m = int(round(float(minutes)))
    return f'{m // 60} h {m % 60:02d} min' if m >= 60 else f'{m} min'


for i, no in enumerate(sorted(rinfo)):
    f = rinfo[no]
    x = COL1_X + i * (CARD_W + GAP)
    box(x, CARD_Y, CARD_W, CARD_H, fill='#fffdf8')
    # header
    box(x + 2.5, CARD_Y + 2.5, 8, 8, fill=ROUTE, stroke='white', sw='0.4', shape=QgsLayoutItemShape.Ellipse)
    label(f'<b>{no}</b>', x + 2.5, CARD_Y + 2.6, 8, 8, 12, html=True, color='white',
          align=Qt.AlignHCenter, valign=Qt.AlignVCenter)
    label(f'<b>{escape(f["name_me"])}</b><br><i>{escape(f["name_en"])}</i>', x + 12, CARD_Y + 2, CARD_W - 13,
          11, 9.5, html=True, font=SANS)
    # mini map
    m = QgsLayoutItemMap(L)
    m.setId(f'route{no}')
    L.addLayoutItem(m)
    place(m, x + 2.5, CARD_Y + 14, CARD_W - 5, MAP_H)
    m.setLayers(mini_layers); m.setKeepLayerSet(True)
    m.setBackgroundColor(QColor('#dfe9ee'))
    ext = f.geometry().boundingBox()
    ext.grow(max(ext.width(), ext.height()) * 0.12 + 1500)
    m.zoomToExtent(ext)
    m.setFrameEnabled(True); m.setFrameStrokeWidth(QgsLayoutMeasurement(0.25, MM))
    m.setFrameStrokeColor(QColor('#6d625a'))
    sb = QgsLayoutItemScaleBar(L)
    sb.setLinkedMap(m); sb.setStyle('Line Ticks Up')
    sb.setUnits(QgsUnitTypes.DistanceKilometers); sb.setUnitLabel('km')
    sb.setNumberOfSegments(1); sb.setNumberOfSegmentsLeft(0)
    sb.setUnitsPerSegment(5 if m.scale() < 400000 else 10)
    sb.setHeight(1.2)
    tf = QgsTextFormat(); tf.setFont(QFont(SANS)); tf.setSize(6.5); tf.setColor(QColor(INK)); sb.setTextFormat(tf)
    L.addLayoutItem(sb)
    sb.attemptMove(QgsLayoutPoint(x + 4, CARD_Y + 14 + MAP_H - 7, MM))
    # stops
    th_me, th_en = THEME[no]
    rows = stops[no]
    lines = [f'<span style="color:#5a514b">{th_me}<br><i>{th_en}</i></span><br>']
    for r in rows:
        if r['stop_kind'] == 'start':
            lines.append(f'<b style="color:{ROUTE}">Polazak · Start:</b> {escape(r["name"])}')
            continue
        if r['stop_kind'] == 'end':
            lines.append(f'<b style="color:{ROUTE}">Povratak · Return:</b> {escape(r["name"])} · {r["drive_from_prev_min"]} min')
            continue
        star = '*' if r['check'] else ''
        where = r['settlement'] if r['settlement'] and r['settlement'] not in r['name'] else ''
        where = f', {escape(where)}' if where else ''
        lines.append(f'<b style="color:{ROUTE}">{r["seq"]}</b> {escape(r["name"])}{star}{where} · '
                     f'{r["drive_from_prev_min"]} min')
    total = str(f['total_h']).replace('.', ',')
    lines.append('<br><b>Ukupno · Total: ' + total + ' h</b> (vožnja · driving ' + hm(f['drive_min']) + ')')
    lines.append('<b>Najbolje · Best:</b> ' + escape(f['best_months_me'].split(' (')[0]) + ' · <i>'
                 + escape(f['best_months_en'].split(' (')[0]) + '</i>')
    lines.append('<span style="color:#7a2a1e">Najavite posjetu · Call ahead</span>')
    label('<br>'.join(lines), x + 3, CARD_Y + 16 + MAP_H, CARD_W - 6, CARD_H - MAP_H - 18, 8.8, html=True)

label('* stanicu treba provjeriti (samo OSM izvor) · * stop to be checked (OSM only). '
      'Vrijeme vožnje bez gužvi; ljeti na primorju duže · Free-flow driving times; longer on the coast in summer.',
      COL1_X, 550.2, COL1_W, 5, 7, color='#5a514b')

# ---------------------------------------------------------------- (3) products
PX, PW = 432, 394
section_title(3, 'Proizvodi Crne Gore', 'Products of Montenegro', PX, 34, PW)
with open(ROOT + '/data/processed/products.csv', encoding='utf-8-sig') as fh:
    PRODUCTS = list(csv.DictReader(fh))
BADGE = {'PDO': ('ZOP', 'PDO', '#7a2a1e'), 'PGI': ('ZGO', 'PGI', '#b2662a'), 'TSG': ('GTS', 'TSG', '#4f6a3a')}


def badge(status):
    me, en, col = BADGE[status]
    return (f'<span style="background-color:{col}; color:white; font-size:6.5pt"><b>&nbsp;{me} · {en}&nbsp;</b></span>')


def item(p, protected):
    me, en = BLURBS[p['product_id']]
    head = f'<b>{escape(p["name_me"])}</b>'
    if protected:
        head += ' ' + badge(p['protection_status'])
    return (f'{head} <span style="color:#5a514b"><i>{escape(p["name_en"])}</i></span><br>'
            f'{escape(me)} · <i>{escape(en)}</i>')


food_prot = [p for p in PRODUCTS if p['protection_status'] != 'none' and p['category'] != 'wine']
wines = [p for p in PRODUCTS if p['category'] == 'wine']
CATS = [('cured_meat', 'Suvo meso', 'Cured meat'), ('cheese', 'Sirevi i kajmak', 'Cheese and kajmak'),
        ('fish_seafood', 'Riba', 'Fish'), ('olive_oil', 'Ulje i med', 'Oil and honey'),
        ('honey', None, None), ('other', 'Meso i brašno', 'Meat and flour'),
        ('dish', 'Jela', 'Dishes'), ('bakery', 'Kolači i slatkiši', 'Cakes and sweets')]

# column A: protected food, then wines
colA = ['<span style="font-family:Georgia; font-size:12pt; color:#7a2a1e"><b>Zaštićeni proizvodi</b> · '
        '<i>Protected products</i></span><br><span style="color:#5a514b">ZOP zaštićena oznaka porijekla · PDO; '
        'ZGO zaštićena geografska oznaka · PGI; GTS garantovano tradicionalni specijalitet · TSG</span>']
colA += [item(p, True) for p in food_prot]
colA.append('<span style="font-family:Georgia; font-size:12pt; color:#7a2a1e"><b>Vina sa oznakom</b> · '
            '<i>Protected wines</i></span>')
colA += [item(p, True) for p in wines]
MOVE_TO_A = 'bakery'   # balances the two columns
# column B: the rest by category
colB = []
for cat, me, en in CATS:
    items = [p for p in PRODUCTS if p['category'] == cat and p['protection_status'] == 'none']
    if not items:
        continue
    target = colA if cat == MOVE_TO_A else colB
    if me:
        target.append(f'<span style="font-family:Georgia; font-size:12pt; color:#7a2a1e"><b>{me}</b> · <i>{en}</i></span>')
    target += [item(p, False) for p in items]

PCOL_W = (PW - 6) / 2
TOP_P = 48
label('<br>'.join(colA).replace('<br><span style="font-family:Georgia', '<br><br><span style="font-family:Georgia'),
      PX, TOP_P, PCOL_W, 468 - TOP_P, 8.6, html=True)
label('<br>'.join(colB).replace('<br><span style="font-family:Georgia', '<br><br><span style="font-family:Georgia'),
      PX + PCOL_W + 6, TOP_P, PCOL_W, 468 - TOP_P, 8.6, html=True)
label('Opisi su naši, prema činjenicama iz FAO Atlasa (stranice u products.csv) i registara oznaka. '
      '<i>Descriptions in our own words, based on facts from the FAO Atlas and the registers.</i>',
      PX, 469, PW, 7, 7, color='#5a514b', html=True)

# ---------------------------------------------------------------- (4) QR and contact
QY = 479
section_title(4, 'Web karta i kontakt', 'Web map and contact', PX, QY, PW)
qr = QgsLayoutItemPicture(L)  # made by scripts/11_qr_code.py
qr.setPicturePath(ROOT + '/assets/qr_web_app.svg')
qr.setResizeMode(QgsLayoutItemPicture.Zoom)
L.addLayoutItem(qr)
place(qr, PX, QY + 14, 52, 52)
label('<b>Web karta · Web map:</b> bijesnivranac.github.io/gastro-map-montenegro<br>'
      'Blizu mene, šta da probam, šta je u sezoni, isplaniraj dan.<br>'
      '<i>Near me, what to taste, what is in season, plan your day.</i><br><br>'
      '<b>Proizvođači · Producers</b><br>Niste na karti ili je podatak netačan? Javite nam se.<br>'
      '<i>Not on the map, or something is wrong? Get in touch.</i><br><br>'
      '<b>Kontakt · Contact:</b> djordje.dajkovic@gmail.com',
      PX + 58, QY + 14, PW - 58, 52, 9, html=True)

# ---------------------------------------------------------------- footer (same as page 1)
FY = 555
box(15, FY, 811, 24)
label('<b>Provjerite radno vrijeme i najavite posjetu · <i>Check opening hours and call ahead</i></b>',
      15, FY + 2, 811, 8, 13, align=Qt.AlignHCenter, color=WINE, html=True)
label('<b>Izvori · Sources:</b> FAO. 2021. <i>Atlas tipične hrane iz Crne Gore / Atlas of typical food from Montenegro</i>. '
      'FAO–EBRD, Rim. doi:10.4060/ca8339b (CC BY-NC-SA 3.0 IGO; korišćene samo činjenice, tekst i fotografije nijesu preneseni). '
      'Ministarstvo poljoprivrede, šumarstva i vodoprivrede: <i>Registar šema kvaliteta</i> i <i>Registar oznaka porijekla '
      'i geografskih oznaka vina</i>, gov.me (decembar 2026). © OpenStreetMap contributors (ODbL 1.0). '
      'Copernicus DEM GLO-30 © DLR e.V. 2010–2014 i © Airbus 2014–2018, EU i ESA. Monstat, turističke organizacije, '
      'Gorska trpeza, kalendari manifestacija. Rute: model vožnje po OSM putevima (faza 6).',
      20, FY + 10, 640, 13.5, 8, html=True)
label('Podaci provjereni / Data checked: 11–15. 12. 2026<br>Karta / Map: decembar 2026 · December 2026<br>'
      'Autor / Author: Djordje',
      665, FY + 9.5, 158, 14, 8, align=Qt.AlignRight, html=True)

L.refresh()
print('page 2 items:', len(L.items()), 'calendar bottom', round(CAL_BOTTOM, 1), 'cards from', round(CARD_Y, 1))
for i in L.items():
    if isinstance(i, QgsLayoutItemMap):
        print(i.id(), round(i.scale()))
