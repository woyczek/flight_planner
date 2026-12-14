// The satellite view (frame/SPEC.md, « Satellite view »): runs INSIDE the sandboxed frame only (opaque origin, its own policy), inlined by tools/satview_page.py.
// It draws what the suite sends through ONE port and says back what was moved; it reads nothing, keeps nothing, writes nothing.
(() => {
  const SCOPE = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/';
  const ATTRIBUTION = 'Imagery © Esri, Maxar, Earthstar Geographics and the GIS User Community';
  const P = globalThis.SogSatProtocol;
  const COLORS = {
    check: '#e8890c',
    ok: '#1d6fd8',
    refused: '#c62f2f',
    stale: '#7b3fc4'
  };
  // MapLibre drops every message of its worker whose data.origin differs from location.origin: here the page says the origin of its address and the worker « null »,
  // and no GeoJSON source would ever load, without an error (measured by the security session, 14 Dec 2026). Here ONLY, and before any map is made.
  const Real = self.Worker,
    here = location.origin,
    to = (m, a, b) => (m && m.origin === a ? {
      ...m,
      origin: b
    } : m);
  self.Worker = class extends Real {
    postMessage(m, o) {
      super.postMessage(to(m, here, 'null'), o);
    }
    addEventListener(type, fn, o) {
      super.addEventListener(type, type === 'message' ? e => fn.call(this, {
        data: to(e.data, 'null', here),
        target: this
      }) : fn, o);
    }
  };

  let port = null,
    map = null,
    ready = false,
    failed = false,
    items = new Map(), // id -> { kind, data, markers: [] }
    sheet = null, // { id, corners, edit, markers: [] }
    opacity = 0.7;
  const say = m => port.postMessage(m);
  const el = (cls, parent) => {
    const e = document.createElement('div');
    e.className = cls;
    if (parent) parent.append(e);
    return e;
  };
  const lngLat = p => [p[1], p[0]];
  const latLon = ll => [Math.max(-85, Math.min(85, Math.round(ll.lat * 1e6) / 1e6)), Math.round(ll.wrap().lng * 1e6) / 1e6];
  // « Ajuster la planche » (the pure module of the screen « Planches »): until it is inlined here, a corner moves alone
  const adjust = globalThis.SogSheetAdjust?.move || ((corners, i, at) => corners.map((c, k) => (k === i ? at : c)));

  addEventListener('message', e => {
    if (port || window.parent === window || e.source !== window.parent || e.origin !== location.origin || e.data !== 'sog-satview' ||
      e.ports.length !== 1) return;
    port = e.ports[0];
    port.onmessage = m => take(m.data);
    start();
  });

  function start() {
    el('sat-attr', document.body).textContent = ATTRIBUTION;
    map = new maplibregl.Map({
      container: 'map',
      attributionControl: false,
      center: [2.5, 46.5],
      zoom: 5,
      minZoom: 3,
      maxZoom: 19,
      dragRotate: false,
      pitchWithRotate: false,
      touchPitch: false,
      style: {
        version: 8,
        sources: {
          imagery: {
            type: 'raster',
            tiles: [SCOPE + 'MapServer/tile/{z}/{y}/{x}'],
            tileSize: 256,
            maxzoom: 19
          }
        },
        layers: [{
          id: 'imagery',
          type: 'raster',
          source: 'imagery'
        }]
      }
    });
    map.touchZoomRotate.disableRotation();
    map.on('error', e => {
      if (e.sourceId !== 'imagery' || failed) return;
      failed = true;
      say({
        t: 'tiles-failed'
      });
    });
    map.once('style.load', () => {
      map.addSource('axes', {
        type: 'geojson',
        data: axesData()
      });
      for (const [id, width, color] of [
          ['axes-halo', 8, '#fff'],
          ['axes-line', 4, ['get', 'color']]
        ]) map.addLayer({
        id,
        type: 'line',
        source: 'axes',
        paint: {
          'line-width': width,
          'line-color': color
        }
      });
      ready = true;
      say({
        t: 'ready'
      });
    });
  }

  function take(msg) {
    const m = P.toView(msg);
    if (!m || !ready) return;
    if (m.t === 'theme') document.documentElement.dataset.theme = m.night ? 'night' : 'day';
    else if (m.t === 'view') map.jumpTo({
      center: lngLat(m.at),
      zoom: m.zoom
    });
    else if (m.t === 'items') draw(m);
    else if (m.t === 'sheet') lay(m);
    else if (m.t === 'opacity') {
      opacity = m.value;
      if (map.getLayer('sheet')) map.setPaintProperty('sheet', 'raster-opacity', opacity);
    }
  }

  // ---- marks and axes
  function draw({
    markers,
    axes
  }) {
    for (const it of items.values())
      for (const m of it.markers) m.remove();
    items = new Map();
    for (const d of markers) items.set('m:' + d.id, {
      kind: 'marker',
      data: d,
      markers: [point(d)]
    });
    for (const d of axes) items.set('a:' + d.id, {
      kind: 'axis',
      data: d,
      markers: [end(d, 0), end(d, 1)]
    });
    redrawAxes();
  }
  const add = (element, at, draggable) => new maplibregl.Marker({
    element,
    draggable
  }).setLngLat(lngLat(at)).addTo(map);
  const sendMarker = d => say({
    t: 'marker',
    id: d.id,
    lat: d.lat,
    lon: d.lon,
    cap: d.cap
  });

  function point(d) {
    const box = el('sat-pt');
    box.dataset.state = d.state;
    box.dataset.id = d.id;
    if (d.cap !== null) arm(d, box); // under the disc
    el('sat-dot', box);
    el('sat-label', box).textContent = d.label;
    const m = add(box, [d.lat, d.lon], d.edit);
    m.on('dragend', () => {
      [d.lat, d.lon] = latLon(m.getLngLat());
      sendMarker(d);
    });
    return m;
  }

  function arm(d, box) {
    const bar = el('sat-arm', box),
      knob = el('sat-knob', bar);
    const turn = () => (bar.style.transform = `rotate(${d.cap - 90}deg)`);
    turn();
    knob.dataset.edit = String(d.edit);
    if (!d.edit) return;
    // the gesture on the knob is neither a drag of the mark nor of the map
    for (const t of ['mousedown', 'touchstart']) knob.addEventListener(t, e => e.stopPropagation(), {
      passive: true
    });
    knob.addEventListener('pointerdown', e => {
      e.stopPropagation();
      e.preventDefault();
      knob.setPointerCapture(e.pointerId);
      const move = ev => {
        const r = box.getBoundingClientRect(),
          a = Math.atan2(ev.clientX - (r.left + r.width / 2), r.top + r.height / 2 - ev.clientY) * 180 / Math.PI;
        d.cap = Math.round(a + 360) % 360;
        turn();
      };
      const up = () => {
        knob.removeEventListener('pointermove', move);
        knob.removeEventListener('pointerup', up);
        knob.removeEventListener('pointercancel', up);
        sendMarker(d);
      };
      knob.addEventListener('pointermove', move);
      knob.addEventListener('pointerup', up);
      knob.addEventListener('pointercancel', up);
    });
  }

  function end(d, i) {
    const box = el('sat-end');
    box.dataset.id = d.id;
    el('sat-tip', box);
    if (i === 1) el('sat-label', box).textContent = d.label;
    const m = add(box, d.points[i], d.edit);
    m.on('drag', () => {
      d.points[i] = latLon(m.getLngLat());
      redrawAxes();
    });
    m.on('dragend', () => say({
      t: 'axis',
      id: d.id,
      points: d.points
    }));
    return m;
  }

  // each end shows an arrow that points outwards, along the line as drawn (Web Mercator, no rotation: the angle holds at every zoom)
  function redrawAxes() {
    for (const it of items.values()) {
      if (it.kind !== 'axis') continue;
      const [a, b] = it.data.points.map(p => maplibregl.MercatorCoordinate.fromLngLat(lngLat(p))),
        deg = Math.atan2(b.y - a.y, b.x - a.x) * 180 / Math.PI;
      it.markers.forEach((m, i) => (m.getElement().firstChild.style.transform = `rotate(${i ? deg : deg + 180}deg)`));
    }
    map.getSource('axes').setData(axesData());
  }

  function axesData() {
    return {
      type: 'FeatureCollection',
      features: [...items.values()].filter(it => it.kind === 'axis').map(it => ({
        type: 'Feature',
        properties: {
          id: it.data.id,
          color: COLORS[it.data.state]
        },
        geometry: {
          type: 'LineString',
          coordinates: it.data.points.map(lngLat)
        }
      }))
    };
  }

  // ---- the sheet laid on the imagery: a canvas source, so no address is ever fetched for it
  function lay(m) {
    if (sheet) {
      for (const k of sheet.markers) k.remove();
      map.removeLayer('sheet');
      map.removeSource('sheet');
      sheet = null;
    }
    if (m.id === null) return;
    const canvas = document.createElement('canvas');
    canvas.width = m.image.width;
    canvas.height = m.image.height;
    canvas.getContext('2d').drawImage(m.image, 0, 0);
    m.image.close();
    map.addSource('sheet', {
      type: 'canvas',
      canvas,
      animate: false,
      coordinates: m.corners.map(lngLat)
    });
    map.addLayer({
      id: 'sheet',
      type: 'raster',
      source: 'sheet',
      paint: {
        'raster-opacity': opacity,
        'raster-fade-duration': 0
      }
    }, 'axes-halo');
    sheet = {
      id: m.id,
      corners: m.corners,
      markers: []
    };
    if (!m.edit) return;
    sheet.markers = m.corners.map((c, i) => {
      const box = el('sat-corner');
      box.dataset.corner = String(i);
      const k = add(box, c, true);
      k.on('drag', () => {
        sheet.corners = adjust(sheet.corners, i, latLon(k.getLngLat()));
        map.getSource('sheet').setCoordinates(sheet.corners.map(lngLat));
        sheet.markers.forEach((o, n) => n !== i && o.setLngLat(lngLat(sheet.corners[n])));
      });
      k.on('dragend', () => {
        k.setLngLat(lngLat(sheet.corners[i]));
        say({
          t: 'sheet',
          id: sheet.id,
          corners: sheet.corners
        });
      });
      return k;
    });
  }
})();
