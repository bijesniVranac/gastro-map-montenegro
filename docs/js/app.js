/* Taste Montenegro / Okusi Crnu Goru – web app.
   Plain JS + MapLibre GL JS + OpenFreeMap. All texts come from i18n.json. */
(() => {
  'use strict';

  const TYPES = {
    restaurant: { color: '#c2551a', icon: 'maki_restaurant' },
    winery: { color: '#8e3b74', icon: 'temaki_grapes' },
    farm: { color: '#00795c', icon: 'maki_farm' },
    market: { color: '#0068a5', icon: 'maki_grocery' },
    shop: { color: '#6b5644', icon: 'maki_shop' },
    festival: { color: '#333333', icon: 'maki_star' },
  };
  const TASTES = [
    ['wine', '🍷'], ['cheese', '🧀'], ['cured_meat', '🥓'], ['olive_oil', '🫒'], ['honey', '🍯'],
    ['fish', '🐟'], ['rakija', '🥃'], ['dishes', '🍲'], ['sweets', '🍰'],
  ];
  const ACTIVITY_TASTE = { A01: 'wine', A02: 'olive_oil', A03: 'cheese', A05: 'fish', A06: 'fish', A07: 'rakija' };
  const CALL_AHEAD = new Set(['winery', 'farm']);
  // Add your business: the Google Form, or an e-mail while the form link is not set
  function addBusinessUrl() {
    if (S.i18n.form_url) return S.i18n.form_url;
    return `mailto:${t('about_email')}?subject=${encodeURIComponent(t('add_business_mail_subject'))}`;
  }
  const MNE_BOUNDS = [[18.43, 41.85], [20.36, 43.56]];
  // colourful OpenFreeMap style (green forests, blue water); everything outside Montenegro is masked
  const STYLE = 'https://tiles.openfreemap.org/styles/liberty';
  const OUTSIDE = '#1d4e6b'; // deep Adriatic blue around the country
  const REGION_COLORS = ['match', ['get', 'id'], 'R1', '#1f8fc2', 'R2', '#2e9e5b', 'R3', '#d08a1e', 'R4', '#c2551a', 'R5', '#5f8f2a', '#999999'];

  const S = {
    lang: 'en', i18n: null, places: [], byId: {}, products: [], prodById: {}, routes: [], regions: null,
    zones: null, calendar: null, plans: null, filter: null, onlyStated: false, map: null, mapReady: false,
    sheetStack: [], seasonMonth: new Date().getMonth() + 1, userPos: null, planStart: null, planMode: 'full',
    prodFilter: 'all', pendingMap: [],
  };

  // ------------------------------------------------------------------ i18n
  function t(key, vars) {
    const d = S.i18n;
    let s = (d[S.lang] && d[S.lang][key] !== undefined) ? d[S.lang][key] : d.en[key];
    if (s === undefined) return key;
    if (vars && typeof s === 'string') s = s.replace(/\{(\w+)\}/g, (_, k) => (vars[k] !== undefined ? vars[k] : ''));
    return s;
  }
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const pName = (p) => (S.lang === 'me' ? p.name_me : p.name_en);
  const pOther = (p) => (S.lang === 'me' ? p.name_en : p.name_me);
  const pText = (p) => (S.lang === 'me' ? p.text_me : p.text_en);
  function regionName(en) {
    if (S.lang !== 'me' || !S.regions) return en;
    const r = S.regions.features.find((f) => f.properties.name_en === en);
    return r ? r.properties.name_me : en;
  }
  function splitEmoji(label) {
    const m = label.match(/^(\S+)\s+(.*)$/);
    return m && /\p{Extended_Pictographic}/u.test(m[1]) ? [m[1], m[2]] : ['', label];
  }

  function applyI18n() {
    document.documentElement.lang = S.lang === 'me' ? 'sr-Latn-ME' : S.lang;
    document.querySelectorAll('[data-i18n]').forEach((el) => {
      const v = t(el.dataset.i18n);
      if (el.classList.contains('act')) {
        const [e, txt] = splitEmoji(v);
        el.innerHTML = `<span class="emoji" aria-hidden="true">${e}</span><span>${esc(txt)}</span>`;
      } else el.textContent = v;
    });
    document.getElementById('add-business').href = addBusinessUrl();
    document.querySelectorAll('[data-i18n-aria]').forEach((el) => el.setAttribute('aria-label', t(el.dataset.i18nAria)));
    const next = S.i18n.enabled.find((l) => l !== S.lang) || 'en';
    const btn = document.getElementById('lang');
    btn.textContent = S.i18n.languages[next];
    btn.dataset.next = next;
    btn.setAttribute('lang', next === 'me' ? 'sr-Latn-ME' : next);
    document.title = `${t('app_title')} · ${S.lang === 'me' ? 'Taste Montenegro' : 'Okusi Crnu Goru'}`;
  }

  function setLang(l) {
    S.lang = l;
    try { localStorage.setItem('lang', l); } catch (e) { /* private mode */ }
    applyI18n();
    renderFilterBar();
    if (S.sheetStack.length) renderSheet(S.sheetStack[S.sheetStack.length - 1]);
    renderPlanStarts(); renderPlan(); renderProducts(); renderAbout();
    if (S.mapReady) setMapLabels();
  }

  // ------------------------------------------------------------------ helpers
  function toast(msg) {
    const el = document.getElementById('toast');
    el.textContent = msg; el.hidden = false;
    clearTimeout(toast.tm); toast.tm = setTimeout(() => { el.hidden = true; }, 2200);
  }
  function km(a, b) {
    const R = 6371, r = Math.PI / 180;
    const dLat = (b[1] - a[1]) * r, dLon = (b[0] - a[0]) * r;
    const h = Math.sin(dLat / 2) ** 2 + Math.cos(a[1] * r) * Math.cos(b[1] * r) * Math.sin(dLon / 2) ** 2;
    return 2 * R * Math.asin(Math.sqrt(h));
  }
  function hm(min) {
    const h = Math.floor(min / 60), m = Math.round(min % 60);
    return h ? `${h} h ${String(m).padStart(2, '0')} min` : `${m} min`;
  }
  const isApple = () => /iPhone|iPad|iPod|Macintosh/.test(navigator.userAgent) && (navigator.maxTouchPoints > 1 || /iPhone|iPod/.test(navigator.userAgent));
  function navUrl(lonlat) {
    const [lon, lat] = lonlat;
    return isApple() ? `https://maps.apple.com/?daddr=${lat},${lon}&dirflg=d`
      : `https://www.google.com/maps/dir/?api=1&destination=${lat},${lon}&travelmode=driving`;
  }
  function joinPlaces(parts) { // drop parts already contained in an earlier one
    const out = [];
    parts.filter(Boolean).forEach((x) => { if (!out.some((o) => o.includes(x))) out.push(x); });
    return out.join(', ');
  }
  function typeDot(type, size) {
    const ty = TYPES[type] || TYPES.restaurant;
    return `<span class="dot" style="background:${ty.color}${size ? `;width:${size}px;height:${size}px` : ''}" aria-hidden="true"><img src="icons/${ty.icon}.svg" alt=""></span>`;
  }
  const protBadge = (st) => (st ? `<span class="badge ${st}" title="${esc(t('prot_' + st))}">${esc(t('prot_short_' + st))}</span>` : '');
  function monthsBar(ms) {
    const short = t('months_short');
    return `<div class="months" aria-hidden="true">${short.map((m, i) => `<span class="${ms.includes(i + 1) ? 'on' : ''}">${esc(m)}</span>`).join('')}</div>`;
  }

  // ------------------------------------------------------------------ data
  async function getJSON(url) {
    const r = await fetch(url, { cache: 'no-cache' }); // revalidate, so updated data shows at once
    if (!r.ok) throw new Error(`${url}: ${r.status}`);
    return r.json();
  }
  async function loadData() {
    const [places, products, routes, regions, zones, calendar, plans, mask, country] = await Promise.all([
      getJSON('data/places.geojson'), getJSON('data/products.json'), getJSON('data/routes.geojson'),
      getJSON('data/regions.geojson'), getJSON('data/origin_zones.geojson'), getJSON('data/calendar.json'),
      getJSON('data/day_plans.json'), getJSON('data/mask.geojson'), getJSON('data/country.geojson')]);
    S.mask = mask; S.country = country;
    S.places = places.features;
    S.places.forEach((f) => { S.byId[f.properties.id] = f; });
    S.products = products;
    products.forEach((p) => { S.prodById[p.id] = p; });
    S.routes = routes.features; S.regions = regions; S.zones = zones; S.calendar = calendar; S.plans = plans;
  }

  // ------------------------------------------------------------------ filters
  function matches(f) {
    const p = f.properties;
    if (!S.filter) return true;
    if (S.filter.kind === 'taste') {
      if (!(p.tastes || []).includes(S.filter.value)) return false;
      if (S.onlyStated) {
        const typeImplied = S.filter.value === 'wine' && p.type === 'winery';
        return typeImplied || p.basis === 'stated';
      }
      return true;
    }
    if (S.filter.kind === 'product') return (p.products || []).includes(S.filter.value);
    if (S.filter.kind === 'ids') return S.filter.value.includes(p.id);
    return true;
  }
  function filtered() { return S.places.filter(matches); }
  function setFilter(f) {
    S.filter = f;
    renderFilterBar();
    if (S.mapReady) {
      S.map.getSource('places').setData({ type: 'FeatureCollection', features: filtered() });
      showZones(f && f.kind === 'product' ? f.value : null);
      if (f && f.kind !== 'ids') fitTo(filtered().map((x) => x.geometry.coordinates));
    }
  }
  function filterLabel() {
    if (!S.filter) return '';
    if (S.filter.kind === 'taste') return t('taste_' + S.filter.value);
    if (S.filter.kind === 'product') return pName(S.prodById[S.filter.value]);
    return S.filter.label || '';
  }
  function renderFilterBar() {
    const bar = document.getElementById('filter-bar');
    bar.hidden = !S.filter;
    if (S.filter) document.getElementById('filter-label').textContent = `${filterLabel()} · ${t('places_count', { n: filtered().length })}`;
  }

  // ------------------------------------------------------------------ map
  function iconImage(type) {
    return new Promise((resolve) => {
      const px = 2, R = 15 * px, size = R * 2 + 4 * px;
      const c = document.createElement('canvas'); c.width = c.height = size;
      const g = c.getContext('2d');
      g.beginPath(); g.arc(size / 2, size / 2, R, 0, Math.PI * 2);
      g.fillStyle = TYPES[type].color; g.fill();
      g.lineWidth = 2.5 * px; g.strokeStyle = '#ffffff'; g.stroke();
      const img = new Image();
      img.onload = () => {
        const s = 17 * px; g.drawImage(img, (size - s) / 2, (size - s) / 2, s, s);
        resolve({ data: g.getImageData(0, 0, size, size), px });
      };
      img.onerror = () => resolve({ data: g.getImageData(0, 0, size, size), px });
      img.src = `icons/${TYPES[type].icon}.svg`;
    });
  }

  function initMap() {
    const map = new maplibregl.Map({
      container: 'map', style: STYLE, bounds: MNE_BOUNDS, fitBoundsOptions: { padding: 20 },
      maxBounds: [[17.6, 41.3], [21.2, 44.1]], minZoom: 6.5, attributionControl: false, dragRotate: false,
      pitchWithRotate: false, touchPitch: false,
    });
    S.map = map;
    window.tasteMap = map; // handy for debugging in the console
    map.on('error', (e) => console.error('map:', e.error ? e.error.message : e));
    map.touchZoomRotate.disableRotation();
    map.addControl(new maplibregl.AttributionControl({
      compact: true,
      customAttribution: 'Data: FAO Atlas 2021 (facts) · gov.me registers · © OpenStreetMap contributors · Icons Maki/Temaki CC0',
    }));
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right');
    map.on('load', async () => {
      for (const ty of Object.keys(TYPES)) {
        const { data, px } = await iconImage(ty);
        map.addImage('pin-' + ty, data, { pixelRatio: px });
      }
      map.addSource('regions', { type: 'geojson', data: S.regions });
      // a light colour wash per food region, under the mask and our symbols
      map.addLayer({ id: 'regions-fill', type: 'fill', source: 'regions',
        paint: { 'fill-color': REGION_COLORS, 'fill-opacity': ['interpolate', ['linear'], ['zoom'], 7, 0.22, 12, 0.08] } });
      // only Montenegro: an opaque cover over the rest of the world (neighbours, sea, their labels)
      map.addSource('mask', { type: 'geojson', data: S.mask });
      map.addLayer({ id: 'mask', type: 'fill', source: 'mask', paint: { 'fill-color': OUTSIDE, 'fill-opacity': 1 } });
      map.addSource('country', { type: 'geojson', data: S.country });
      map.addLayer({ id: 'country-glow', type: 'line', source: 'country',
        paint: { 'line-color': '#ffffff', 'line-width': 6, 'line-opacity': 0.35, 'line-blur': 3 } });
      map.addLayer({ id: 'country-line', type: 'line', source: 'country',
        paint: { 'line-color': '#f2c14e', 'line-width': 2 } });
      map.addLayer({ id: 'regions-line', type: 'line', source: 'regions',
        paint: { 'line-color': '#7a2a1e', 'line-opacity': 0.45, 'line-width': 1.4, 'line-dasharray': [3, 2] } });
      map.addSource('zones', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } });
      map.addLayer({ id: 'zones-fill', type: 'fill', source: 'zones', paint: { 'fill-color': '#b2662a', 'fill-opacity': 0.18 } });
      map.addLayer({ id: 'zones-line', type: 'line', source: 'zones', paint: { 'line-color': '#7a2a1e', 'line-width': 1.2 } });
      map.addSource('plan', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } });
      map.addLayer({ id: 'plan-casing', type: 'line', source: 'plan', filter: ['==', '$type', 'LineString'],
        layout: { 'line-join': 'round', 'line-cap': 'round' }, paint: { 'line-color': '#fff', 'line-width': 7 } });
      map.addLayer({ id: 'plan-line', type: 'line', source: 'plan', filter: ['==', '$type', 'LineString'],
        layout: { 'line-join': 'round', 'line-cap': 'round' }, paint: { 'line-color': '#9e1b32', 'line-width': 4 } });
      map.addSource('places', { type: 'geojson', data: { type: 'FeatureCollection', features: filtered() },
        cluster: true, clusterMaxZoom: 10, clusterRadius: 36 });
      map.addLayer({ id: 'clusters', type: 'circle', source: 'places', filter: ['has', 'point_count'],
        paint: { 'circle-color': '#fbf7ef', 'circle-stroke-color': '#7a2a1e', 'circle-stroke-width': 2,
          'circle-radius': ['step', ['get', 'point_count'], 16, 10, 20, 40, 25] } });
      map.addLayer({ id: 'cluster-count', type: 'symbol', source: 'places', filter: ['has', 'point_count'],
        layout: { 'text-field': ['get', 'point_count_abbreviated'], 'text-font': ['Noto Sans Bold'], 'text-size': 14 },
        paint: { 'text-color': '#7a2a1e' } });
      map.addLayer({ id: 'places', type: 'symbol', source: 'places', filter: ['!', ['has', 'point_count']],
        layout: { 'icon-image': ['concat', 'pin-', ['get', 'type']], 'icon-size': ['interpolate', ['linear'], ['zoom'], 8, 0.8, 13, 1.05],
          'icon-allow-overlap': true, 'symbol-sort-key': ['match', ['get', 'verification'], ['unverified', 'pending'], 2, 1],
          'text-field': ['step', ['zoom'], '', 12.5, ['get', 'name']], 'text-font': ['Noto Sans Regular'], 'text-size': 13,
          'text-offset': [0, 1.5], 'text-anchor': 'top', 'text-optional': true, 'text-max-width': 9 },
        paint: { 'text-color': '#2f2a26', 'text-halo-color': '#fff', 'text-halo-width': 1.5 } });
      map.addLayer({ id: 'plan-stops', type: 'circle', source: 'plan', filter: ['==', '$type', 'Point'],
        paint: { 'circle-radius': 13, 'circle-color': ['case', ['get', 'end'], '#9e1b32', '#ffffff'],
          'circle-stroke-color': '#9e1b32', 'circle-stroke-width': 2.5 } });
      map.addLayer({ id: 'plan-num', type: 'symbol', source: 'plan', filter: ['==', '$type', 'Point'],
        layout: { 'text-field': ['get', 'label'], 'text-font': ['Noto Sans Bold'], 'text-size': 14, 'text-allow-overlap': true },
        paint: { 'text-color': ['case', ['get', 'end'], '#ffffff', '#9e1b32'] } });
      map.addSource('me', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } });
      map.addLayer({ id: 'me', type: 'circle', source: 'me',
        paint: { 'circle-radius': 9, 'circle-color': '#0068a5', 'circle-stroke-color': '#fff', 'circle-stroke-width': 3 } });
      setMapLabels();
      S.mapReady = true;
      if (!location.hash) map.fitBounds(MNE_BOUNDS, { padding: mapPadding(), duration: 0 });
      S.pendingMap.splice(0).forEach((fn) => fn());
    });

    // thumb-friendly picking: search a box around the tap
    map.on('click', (e) => {
      const pad = 14;
      const box = [[e.point.x - pad, e.point.y - pad], [e.point.x + pad, e.point.y + pad]];
      const cl = map.queryRenderedFeatures(box, { layers: ['clusters'] });
      const pl = map.queryRenderedFeatures(box, { layers: ['places'] });
      if (pl.length) {
        pl.sort((a, b) => km(a.geometry.coordinates, [e.lngLat.lng, e.lngLat.lat]) - km(b.geometry.coordinates, [e.lngLat.lng, e.lngLat.lat]));
        openPlace(pl[0].properties.id);
      } else if (cl.length) {
        map.getSource('places').getClusterExpansionZoom(cl[0].properties.cluster_id)
          .then((z) => map.easeTo({ center: cl[0].geometry.coordinates, zoom: z + 0.3 }));
      }
    });
    ['places', 'clusters'].forEach((l) => {
      map.on('mouseenter', l, () => { map.getCanvas().style.cursor = 'pointer'; });
      map.on('mouseleave', l, () => { map.getCanvas().style.cursor = ''; });
    });
  }
  function whenMap(fn) { if (S.mapReady) fn(); else S.pendingMap.push(fn); }

  function setMapLabels() {
    // basemap labels: prefer the local Latin name for Montenegrin, English otherwise
    const field = S.lang === 'me' ? ['coalesce', ['get', 'name:sr-Latn'], ['get', 'name:latin'], ['get', 'name']]
      : ['coalesce', ['get', 'name:en'], ['get', 'name:latin'], ['get', 'name']];
    S.map.getStyle().layers.forEach((l) => {
      if (l.type === 'symbol' && l.source === 'openmaptiles' && l.layout && /"name/.test(JSON.stringify(l.layout['text-field'] || ''))) {
        try { S.map.setLayoutProperty(l.id, 'text-field', field); } catch (e) { /* layer without names */ }
      }
    });
  }
  function fitTo(coords, maxZoom = 13) {
    if (!S.mapReady || !coords.length) return;
    const b = new maplibregl.LngLatBounds(coords[0], coords[0]);
    coords.forEach((c) => b.extend(c));
    S.map.fitBounds(b, { padding: mapPadding(), maxZoom, duration: 600 });
  }
  function mapPadding() {
    const panel = document.getElementById('panel');
    if (window.innerWidth >= 800) return { top: 50, bottom: 60, right: 60, left: panel.offsetWidth + 50 };
    return { top: 30, left: 30, right: 30, bottom: Math.min(panel.offsetHeight, window.innerHeight * 0.6) + 20 };
  }
  function showZones(productId) {
    if (!S.mapReady) return;
    const feats = productId ? S.zones.features.filter((f) => f.properties.product === productId) : [];
    S.map.getSource('zones').setData({ type: 'FeatureCollection', features: feats });
  }

  // ------------------------------------------------------------------ sheet (panel content)
  function openSheet(state, push = true) {
    if (push) S.sheetStack.push(state); else S.sheetStack = [state];
    renderSheet(state);
  }
  function closeSheet() {
    S.sheetStack = [];
    document.getElementById('sheet').hidden = true;
    document.getElementById('panel').classList.remove('open');
    document.querySelectorAll('.act').forEach((b) => b.setAttribute('aria-pressed', 'false'));
  }
  function backSheet() {
    S.sheetStack.pop();
    if (S.sheetStack.length) renderSheet(S.sheetStack[S.sheetStack.length - 1]); else closeSheet();
  }
  function renderSheet(state) {
    const sheet = document.getElementById('sheet');
    const body = document.getElementById('sheet-body');
    sheet.hidden = false;
    document.getElementById('panel').classList.add('open');
    document.getElementById('sheet-back').hidden = S.sheetStack.length < 2;
    document.querySelectorAll('.act').forEach((b) => b.setAttribute('aria-pressed', String(b.id === 'act-' + state.view)));
    const R = { near: renderNear, taste: renderTaste, season: renderSeason, place: renderPlace, list: renderList };
    const { title, html, after } = R[state.view](state);
    document.getElementById('sheet-title').textContent = title;
    body.innerHTML = html;
    body.scrollTop = 0;
    if (after) after(body);
  }

  function placeRow(f, extra) {
    const p = f.properties;
    const where = joinPlaces([p.settlement, p.municipality]);
    return `<li><button class="row" data-place="${p.id}">${typeDot(p.type)}<span class="txt"><span class="t1">${esc(p.name)}</span>
      <span class="t2">${esc(t('type_' + p.type))}${where ? ' · ' + esc(where) : ''}${extra ? ' · ' + esc(extra) : ''}</span></span>
      <span class="chev" aria-hidden="true">›</span></button></li>`;
  }
  function bindRows(body) {
    body.querySelectorAll('[data-place]').forEach((b) => b.addEventListener('click', () => openPlace(b.dataset.place)));
  }

  // ---- near me
  function startNear() {
    openSheet({ view: 'near', status: 'asking' }, false);
    if (!('geolocation' in navigator)) { openSheet({ view: 'near', status: 'unsupported' }, false); return; }
    navigator.geolocation.getCurrentPosition((pos) => {
      S.userPos = [pos.coords.longitude, pos.coords.latitude];
      openSheet({ view: 'near', status: 'ok' }, false);
    }, () => openSheet({ view: 'near', status: 'denied' }, false), { enableHighAccuracy: false, timeout: 15000, maximumAge: 300000 });
  }
  function renderNear(st) {
    const title = t('near_title');
    if (st.status !== 'ok') {
      const msg = { asking: 'near_asking', denied: 'near_denied', unsupported: 'near_unsupported' }[st.status];
      return { title, html: `<p class="${st.status === 'asking' ? 'muted' : 'note warn'}">${esc(t(msg))}</p>` };
    }
    const pos = S.userPos;
    const list = filtered().map((f) => [f, km(pos, f.geometry.coordinates)]).sort((a, b) => a[1] - b[1]).slice(0, 20);
    const far = list.length && list[0][1] > 60;
    const html = (far ? `<p class="note warn">${esc(t('near_far'))}</p>` : '') +
      `<ul class="list">${list.map(([f, d]) => placeRow(f, t('km_away', { d: d < 10 ? d.toFixed(1) : Math.round(d) }))).join('')}</ul>`;
    return { title, html, after: (body) => {
      bindRows(body);
      whenMap(() => {
        S.map.getSource('me').setData({ type: 'Feature', geometry: { type: 'Point', coordinates: pos }, properties: {} });
        fitTo([pos, ...list.slice(0, 6).map(([f]) => f.geometry.coordinates)], 14);
      });
    } };
  }

  // ---- what to taste
  function renderTaste() {
    const cur = S.filter && S.filter.kind === 'taste' ? S.filter.value : null;
    const counts = {};
    S.places.forEach((f) => (f.properties.tastes || []).forEach((x) => { counts[x] = (counts[x] || 0) + 1; }));
    const html = `<p class="muted small">${esc(t('taste_hint'))}</p>
      <div class="taste-grid">${TASTES.filter(([k]) => counts[k]).map(([k, e]) => `<button class="chip" data-taste="${k}" aria-pressed="${cur === k}">
        <span aria-hidden="true">${e}</span> ${esc(t('taste_' + k))} <span class="muted">(${counts[k] || 0})</span></button>`).join('')}</div>
      <label class="check"><input type="checkbox" id="only-stated" ${S.onlyStated ? 'checked' : ''}> ${esc(t('only_stated'))}</label>
      ${cur ? `<h3 class="small" style="margin-top:12px">${esc(t('places_count', { n: filtered().length }))}</h3><ul class="list">${filtered().slice(0, 60).map((f) => placeRow(f)).join('')}</ul>` : ''}`;
    return { title: t('taste_title'), html, after: (body) => {
      body.querySelectorAll('[data-taste]').forEach((b) => b.addEventListener('click', () => {
        setFilter(cur === b.dataset.taste ? null : { kind: 'taste', value: b.dataset.taste });
        if (S.filter && window.innerWidth < 800) { closeSheet(); return; } // phone: show the map
        renderSheet(S.sheetStack[S.sheetStack.length - 1]);
      }));
      body.querySelector('#only-stated').addEventListener('change', (e) => {
        S.onlyStated = e.target.checked;
        if (S.filter) setFilter(S.filter);
        renderSheet(S.sheetStack[S.sheetStack.length - 1]);
      });
      bindRows(body);
    } };
  }

  // ---- in season
  function renderSeason() {
    const m = S.seasonMonth;
    const prods = S.products.filter((p) => p.months.includes(m));
    const acts = S.calendar.activities.filter((a) => a.main.includes(m) || a.edge.includes(m));
    const fests = S.calendar.festivals.filter((f) => f.months.includes(m));
    const count = (id) => S.places.filter((f) => (f.properties.products || []).includes(id)).length;
    const sec = (h, inner) => `<h3 class="small" style="margin:14px 0 4px;font-family:var(--sans);color:var(--muted);text-transform:uppercase;letter-spacing:.05em">${esc(h)}</h3>${inner}`;
    const prodHtml = prods.length ? `<ul class="list">${prods.map((p) => `<li><button class="row" data-prod="${p.id}">
      <span class="txt"><span class="t1">${esc(pName(p))} ${protBadge(p.protection)}</span><span class="t2">${esc(pText(p))}</span></span>
      <span class="muted small">${count(p.id)}</span><span class="chev" aria-hidden="true">›</span></button></li>`).join('')}</ul>` : `<p class="muted">${esc(t('season_none'))}</p>`;
    const actHtml = acts.length ? `<ul class="list">${acts.map((a) => {
      const tk = ACTIVITY_TASTE[a.id];
      const lbl = S.lang === 'me' ? a.name_me : a.name_en;
      return `<li>${tk ? `<button class="row" data-taste="${tk}">` : '<div class="row">'}<span class="txt"><span class="t1">${esc(lbl)}</span>
        ${tk ? `<span class="t2">${esc(t('show_places'))}: ${esc(t('taste_' + tk))}</span>` : ''}</span>${tk ? '<span class="chev" aria-hidden="true">›</span></button>' : '</div>'}</li>`;
    }).join('')}</ul>` : `<p class="muted">${esc(t('season_none'))}</p>`;
    const festHtml = fests.length ? `<ul class="list">${fests.map((f) => `<li><div class="row">${typeDot('festival')}<span class="txt">
      <span class="t1">${f.url ? `<a href="${esc(f.url)}" target="_blank" rel="noopener">${esc(f.name)}</a>` : esc(f.name)}</span>
      <span class="t2">${esc(f.place)}${f.date ? ' · ' + esc(f.date) : ''}</span></span></div></li>`).join('')}</ul>
      <p class="muted small">${esc(t('season_fest_note'))}</p>` : `<p class="muted">${esc(t('season_none'))}</p>`;
    const months = t('months');
    const html = `<div class="chips" style="justify-content:space-between;align-items:center">
        <button class="icon-btn" id="m-prev" aria-label="${esc(t('prev_month'))}">‹</button>
        <strong>${esc(months[m - 1])}</strong>
        <button class="icon-btn" id="m-next" aria-label="${esc(t('next_month'))}">›</button></div>
      ${sec(t('season_products'), prodHtml)}${sec(t('season_work'), actHtml)}${sec(t('season_fest'), festHtml)}`;
    return { title: t('season_title', { month: months[m - 1] }), html, after: (body) => {
      body.querySelector('#m-prev').addEventListener('click', () => { S.seasonMonth = (m + 10) % 12 + 1; renderSheet(S.sheetStack[S.sheetStack.length - 1]); });
      body.querySelector('#m-next').addEventListener('click', () => { S.seasonMonth = m % 12 + 1; renderSheet(S.sheetStack[S.sheetStack.length - 1]); });
      body.querySelectorAll('[data-prod]').forEach((b) => b.addEventListener('click', () => showProductPlaces(b.dataset.prod)));
      body.querySelectorAll('[data-taste]').forEach((b) => b.addEventListener('click', () => {
        setFilter({ kind: 'taste', value: b.dataset.taste });
        openSheet({ view: 'list' });
      }));
    } };
  }

  function showProductPlaces(id) {
    goView('map');
    setFilter({ kind: 'product', value: id });
    openSheet({ view: 'list', product: id }, S.sheetStack.length > 0);
  }

  // ---- filtered list
  function renderList(st) {
    const list = filtered();
    const p = st.product ? S.prodById[st.product] : null;
    const head = p ? `<p>${protBadge(p.protection)} ${esc(pText(p))}</p>` : '';
    const html = head + (list.length ? `<p class="muted small">${esc(t('places_count', { n: list.length }))}</p>
      <ul class="list">${list.slice(0, 80).map((f) => placeRow(f)).join('')}</ul>` : `<p class="note">${esc(t('no_places'))}</p>`);
    return { title: filterLabel() || t('app_title'), html, after: bindRows };
  }

  // ---- place card
  function openPlace(id, push = true) {
    goView('map');
    openSheet({ view: 'place', id }, push && S.sheetStack.length > 0);
    const f = S.byId[id];
    whenMap(() => {
      const z = Math.max(S.map.getZoom(), 12);
      S.map.easeTo({ center: f.geometry.coordinates, zoom: z, padding: mapPadding(), duration: 500 });
    });
    try { history.replaceState(null, '', '#place=' + id); } catch (e) { /* file:// */ }
  }
  function renderPlace(st) {
    const f = S.byId[st.id];
    const p = f.properties;
    const lonlat = f.geometry.coordinates;
    const where = joinPlaces([p.address, p.settlement, p.municipality]);
    const prods = (p.products || []).map((id) => S.prodById[id]).filter(Boolean);
    const prodHtml = prods.length ? `<div class="kv"><b>${esc(t('card_taste'))}</b>
      ${prods.map((x) => `<div class="prod-line">${esc(pName(x))} ${protBadge(x.protection)}</div>`).join('')}
      ${p.basis !== 'stated' ? `<div class="muted small">${esc(t('card_typical'))}</div>` : ''}</div>` : '';
    const offerHtml = (p.offer || []).length ? `<div class="kv"><b>${esc(t('card_offer'))}</b><div class="tags">${p.offer.slice(0, 10).map((o) => `<span class="tag">${esc(o)}</span>`).join('')}</div></div>` : '';
    const hours = p.hours ? `<div class="kv"><b>${esc(t('card_hours'))}</b>${esc(p.hours)}</div>` : `<div class="kv muted">${esc(t('card_hours_unknown'))}</div>`;
    const season = p.season ? `<div class="kv"><b>${esc(t('card_season'))}</b>${esc(p.season)}</div>` : '';
    const callAhead = (CALL_AHEAD.has(p.type) || p.call_ahead) ? `<p class="note">📞 ${esc(t('card_call_ahead'))}</p>` : '';
    const tasting = p.tasting ? `<p>🍷 ${esc(t('card_tasting'))}</p>` : '';
    const src = p.source_url ? `<a href="${esc(p.source_url)}" target="_blank" rel="noopener">${esc(p.source || 'link')}</a>` : esc(p.source || '');
    const ver = p.verification === 'unverified'
      ? `<p class="note warn small">${t('card_unverified', { src })}</p>`
      : p.verification === 'pending'
      ? `<p class="note warn small">${t('card_pending', { date: esc(p.checked || '') })}</p>`
      : `<p class="muted small">✓ ${t('card_verified', { date: esc(p.checked || ''), src })}</p>`;
    const tel = p.phone ? p.phone.split(/[;,]/)[0].replace(/[^\d+]/g, '') : '';
    const html = `<div class="place-type">${typeDot(p.type)} ${esc(t('type_' + p.type))}</div>
      ${where ? `<div class="place-where">${esc(where)}</div>` : ''}
      <div class="btns">
        <a class="btn primary" ${tel ? `href="tel:${tel}"` : 'aria-disabled="true" role="link"'} aria-label="${esc(t('btn_call'))}${tel ? ' ' + esc(p.phone) : ': ' + esc(t('no_phone'))}">${esc(t('btn_call'))}</a>
        <a class="btn" href="${navUrl(lonlat)}" target="_blank" rel="noopener">${esc(t('btn_nav'))}</a>
        <button class="btn" id="share">${esc(t('btn_share'))}</button>
      </div>
      ${p.phone ? `<p class="small">📞 ${esc(p.phone)}</p>` : `<p class="muted small">${esc(t('no_phone'))}</p>`}
      ${callAhead}${tasting}${prodHtml}${offerHtml}${hours}${season}
      ${p.website ? `<p><a href="${esc(p.website)}" target="_blank" rel="noopener">${esc(t('btn_web'))} ↗</a></p>` : ''}
      ${p.approx ? `<p class="muted small">${esc(t('card_approx'))}</p>` : ''}${ver}`;
    return { title: p.name, html, after: (body) => {
      body.querySelector('#share').addEventListener('click', () => share(p));
    } };
  }
  async function share(p) {
    const url = location.href.split('#')[0] + '#place=' + p.id;
    const data = { title: p.name, text: t('share_text', { name: p.name }), url };
    try {
      if (navigator.share) { await navigator.share(data); return; }
    } catch (e) { if (e.name === 'AbortError') return; }
    try { await navigator.clipboard.writeText(url); toast(t('share_copied')); } catch (e) { prompt('URL', url); }
  }

  // ------------------------------------------------------------------ plan a day
  function renderPlanStarts() {
    if (!S.plans) return;
    const box = document.getElementById('plan-starts');
    box.innerHTML = `<button class="chip" data-start="__me" aria-pressed="false">${esc(t('plan_my_location'))}</button>` +
      S.plans.starts.map((s) => `<button class="chip" data-start="${esc(s)}" aria-pressed="${S.planStart === s}">${esc(s)}</button>`).join('');
    box.querySelectorAll('[data-start]').forEach((b) => b.addEventListener('click', () => {
      if (b.dataset.start === '__me') return planFromLocation();
      S.planStart = b.dataset.start; S.planFromLoc = false; renderPlanStarts(); renderPlan();
    }));
    document.querySelectorAll('#plan-modes [data-mode]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.mode === S.planMode)));
  }
  function planFromLocation() {
    const res = document.getElementById('plan-result');
    if (!('geolocation' in navigator)) { res.innerHTML = `<p class="note warn">${esc(t('near_unsupported'))}</p>`; return; }
    res.innerHTML = `<p class="muted">${esc(t('near_asking'))}</p>`;
    navigator.geolocation.getCurrentPosition((pos) => {
      S.userPos = [pos.coords.longitude, pos.coords.latitude];
      const best = S.plans.plans.map((p) => [p.start, km(S.userPos, p.lonlat)]).sort((a, b) => a[1] - b[1])[0];
      S.planStart = best[0]; S.planFromLoc = true; renderPlanStarts(); renderPlan();
    }, () => { res.innerHTML = `<p class="note warn">${esc(t('near_denied'))}</p>`; }, { timeout: 15000, maximumAge: 300000 });
  }
  function currentPlan() {
    if (!S.planStart) return null;
    const entry = S.plans.plans.find((p) => p.start === S.planStart);
    const pl = entry[S.planMode];
    if (!pl) return { entry, none: true };
    if (pl.source === 'route') {
      const r = S.routes.find((x) => x.properties.no === pl.route);
      const rp = r.properties;
      return { entry, route: rp, line: r.geometry, drive: rp.drive_min, total: rp.total_h,
        stops: rp.stops.map((s) => ({ name: s.name, place: s.place, kind: s.kind, drive: s.drive_min, lonlat: s.lonlat, check: s.check,
          taste: S.lang === 'me' ? s.taste_me : s.taste_en })) };
    }
    return { entry, line: pl.line, drive: pl.drive_min, total: pl.total_h,
      stops: [{ name: entry.start, kind: 'start', drive: 0, lonlat: entry.lonlat }].concat(pl.stops.map((s) => ({
        name: s.name, place: s.place, kind: s.kind, drive: s.drive_min, lonlat: s.lonlat }))) };
  }
  function renderPlan() {
    const res = document.getElementById('plan-result');
    if (!S.plans || !res) return;
    const P = currentPlan();
    if (!P) { res.innerHTML = ''; return; }
    if (P.none) { res.innerHTML = `<p class="note warn">${esc(t('plan_none'))}</p>`; return; }
    let n = 0;
    const items = P.stops.map((s) => {
      const isEnd = s.kind === 'start' || s.kind === 'end';
      const label = isEnd ? '■' : String(++n);
      const title = s.kind === 'start' ? `${t('plan_start')}: ${s.name}` : s.kind === 'end' ? t('plan_back_to', { name: s.name }) : s.name;
      const f = s.place && S.byId[s.place];
      const sub = [s.kind === 'start' ? '' : t('plan_min', { m: s.drive }),
        !isEnd ? t('type_' + s.kind) : '', s.taste && !isEnd ? s.taste : '', s.check ? t('plan_check') : ''].filter(Boolean).join(' · ');
      return `<li><span class="num ${isEnd ? 'end' : ''}" aria-hidden="true">${label}</span><div>
        ${f ? `<button class="stop-btn" data-place="${s.place}">${esc(title)}</button>` : `<strong>${esc(title)}</strong>`}
        ${sub ? `<div class="muted small">${esc(sub)}</div>` : ''}</div></li>`;
    }).join('');
    const head = P.route ? t('plan_route', { no: P.route.no, name: S.lang === 'me' ? P.route.name_me : P.route.name_en }) : t('plan_nearby');
    res.innerHTML = `<div class="plan-card">
      ${S.planFromLoc ? `<p class="muted small">${esc(t('plan_from_loc', { name: S.planStart }))}</p>` : ''}
      <h3>${esc(head)}</h3>
      <p><strong>${esc(t('plan_total', { h: String(P.total).replace('.', S.lang === 'me' ? ',' : '.') }))}</strong> · ${esc(t('plan_drive', { t: hm(P.drive) }))}
      ${P.route ? `<br>${esc(t('plan_best', { months: S.lang === 'me' ? P.route.months_me : P.route.months_en }))}` : ''}</p>
      <ol class="stops">${items}</ol>
      <button class="btn primary" id="plan-map" style="width:100%">${esc(t('plan_show_map'))}</button>
      <p class="muted small">${esc(t('plan_note'))}</p></div>`;
    res.querySelector('#plan-map').addEventListener('click', () => showPlanOnMap(P));
    res.querySelectorAll('[data-place]').forEach((b) => b.addEventListener('click', () => { showPlanOnMap(P, true); openPlace(b.dataset.place, false); }));
  }
  function showPlanOnMap(P, quiet) {
    goView('map');
    let n = 0;
    const pts = P.stops.filter((s) => s.kind !== 'end').map((s) => ({ type: 'Feature', geometry: { type: 'Point', coordinates: s.lonlat },
      properties: { label: s.kind === 'start' ? '' : String(++n), end: s.kind === 'start' } }));
    const ids = P.stops.map((s) => s.place).filter(Boolean);
    setFilter({ kind: 'ids', value: ids, label: P.route ? `${P.route.no}. ${S.lang === 'me' ? P.route.name_me : P.route.name_en}` : `${t('nav_plan')}: ${P.entry.start}` });
    whenMap(() => {
      S.map.getSource('plan').setData({ type: 'FeatureCollection', features: [{ type: 'Feature', geometry: P.line, properties: {} }, ...pts] });
      fitTo(P.line.coordinates, 12);
    });
    if (!quiet) closeSheet();
  }

  // ------------------------------------------------------------------ products page
  function renderProducts() {
    if (!S.products.length) return;
    const fbox = document.getElementById('prod-filters');
    const opts = [['all', t('products_all')], ['protected', t('products_protected')], ...TASTES.map(([k, e]) => [k, `${e} ${t('taste_' + k)}`])];
    fbox.innerHTML = opts.map(([k, l]) => `<button class="chip" data-pf="${k}" aria-pressed="${S.prodFilter === k}">${esc(l)}</button>`).join('');
    fbox.querySelectorAll('[data-pf]').forEach((b) => b.addEventListener('click', () => { S.prodFilter = b.dataset.pf; renderProducts(); }));
    let list = S.products.slice();
    if (S.prodFilter === 'protected') list = list.filter((p) => p.protection);
    else if (S.prodFilter !== 'all') list = list.filter((p) => p.taste === S.prodFilter);
    list.sort((a, b) => (b.protection ? 1 : 0) - (a.protection ? 1 : 0));
    const count = (id) => S.places.filter((f) => (f.properties.products || []).includes(id)).length;
    document.getElementById('prod-list').innerHTML = list.map((p) => {
      const n = count(p.id);
      return `<article class="card ${p.protection ? 'prot' : ''}">
        <h3>${esc(pName(p))} ${protBadge(p.protection)}</h3>
        <div class="en" lang="${S.lang === 'me' ? 'en' : 'sr-Latn-ME'}">${esc(pOther(p))}</div>
        ${p.protection ? `<div class="meta">${esc(t('prot_' + p.protection))}</div>` : ''}
        <p style="margin:4px 0">${esc(pText(p))}</p>
        <div class="meta"><strong>${esc(t('products_region'))}:</strong> ${esc(p.regions.map(regionName).join(', '))}</div>
        ${p.months.length ? `<div class="meta"><strong>${esc(t('products_season'))}:</strong></div>${monthsBar(p.months)}` : ''}
        ${p.atlas_page ? `<div class="meta">${esc(t('atlas_page', { p: p.atlas_page }))}</div>` : ''}
        ${n ? `<button class="btn" data-prodmap="${p.id}">${esc(t('show_places'))} (${n})</button>` : ''}
      </article>`;
    }).join('');
    document.querySelectorAll('[data-prodmap]').forEach((b) => b.addEventListener('click', () => showProductPlaces(b.dataset.prodmap)));
  }

  // ------------------------------------------------------------------ about page
  function renderAbout() {
    if (!S.products.length) return;
    const el = document.getElementById('about');
    el.innerHTML = `<h2>${esc(t('about_title'))}</h2>
      <p>${esc(t('about_text', { places: S.places.length, products: S.products.length, routes: S.routes.length }))}</p>
      <h3>${esc(t('about_sources'))}</h3>
      <p class="cite">${esc(t('about_fao_cite'))}</p>
      <p>${esc(t('about_fao_use'))}</p>
      <p>${esc(t('about_register'))}</p>
      <p>${esc(t('about_other'))}</p>
      <h3>${esc(t('about_limits'))}</h3>
      <ul>${t('about_limits_list').map((x) => `<li>${esc(x)}</li>`).join('')}</ul>
      <h3>${esc(t('about_producers'))}</h3>
      <p>${esc(t('about_producers_text'))}</p>
      <p class="note">${esc(t('about_form_soon'))}</p>
      <p><a class="btn primary" style="display:inline-flex;padding:0 18px" href="${esc(addBusinessUrl())}" target="_blank" rel="noopener">${esc(t('add_business'))}</a></p>
      <h3>${esc(t('about_contact'))}</h3>
      <p>${esc(t('about_contact_text'))}</p>
      <p><a class="btn" style="display:inline-flex;padding:0 18px" href="mailto:${esc(t('about_email'))}">✉ ${esc(t('about_email'))}</a></p>
      <p>${esc(t('about_author'))}</p>
      <p class="muted small">${esc(t('about_code'))}</p>`;
  }

  // ------------------------------------------------------------------ views
  function goView(v) {
    document.querySelectorAll('.view').forEach((s) => s.classList.toggle('active', s.id === 'view-' + v));
    document.querySelectorAll('.tab').forEach((b) => {
      const on = b.dataset.view === v;
      b.classList.toggle('active', on);
      if (on) b.setAttribute('aria-current', 'page'); else b.removeAttribute('aria-current');
    });
    if (v === 'map' && S.mapReady) S.map.resize();
  }

  // ------------------------------------------------------------------ start
  async function start() {
    try {
      S.i18n = await getJSON('i18n.json');
      const q = new URLSearchParams(location.search).get('lang');
      let saved = null;
      try { saved = localStorage.getItem('lang'); } catch (e) { /* ignore */ }
      const want = q || saved || 'en';
      S.lang = S.i18n.enabled.includes(want) ? want : 'en';
      applyI18n();
      await loadData();
    } catch (e) {
      console.error(e);
      document.getElementById('panel').insertAdjacentHTML('beforeend', `<p class="note warn">${esc(S.i18n ? t('error_data') : 'Error loading data.')}</p>`);
      return;
    }
    document.getElementById('lang').addEventListener('click', (e) => setLang(e.currentTarget.dataset.next));
    document.querySelectorAll('.tab').forEach((b) => b.addEventListener('click', () => goView(b.dataset.view)));
    document.getElementById('act-near').addEventListener('click', startNear);
    document.getElementById('act-taste').addEventListener('click', () => openSheet({ view: 'taste' }, false));
    document.getElementById('act-season').addEventListener('click', () => { S.seasonMonth = new Date().getMonth() + 1; openSheet({ view: 'season' }, false); });
    document.getElementById('sheet-close').addEventListener('click', closeSheet);
    document.getElementById('sheet-back').addEventListener('click', backSheet);
    document.getElementById('filter-label').addEventListener('click', () => openSheet({ view: 'list' }, false));
    document.getElementById('filter-clear').addEventListener('click', () => {
      setFilter(null);
      if (S.mapReady) { S.map.getSource('plan').setData({ type: 'FeatureCollection', features: [] }); S.map.fitBounds(MNE_BOUNDS, { padding: mapPadding() }); }
    });
    document.querySelectorAll('#plan-modes [data-mode]').forEach((b) => b.addEventListener('click', () => {
      S.planMode = b.dataset.mode; renderPlanStarts(); renderPlan();
    }));
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && S.sheetStack.length) closeSheet(); });
    renderPlanStarts(); renderProducts(); renderAbout();
    initMap();
    const m = location.hash.match(/place=(P[LS]\d+)/);
    if (m && S.byId[m[1]]) openPlace(m[1], false);
  }
  start();
})();
