// V3 data — le volet de carte de Maintenance › Cartes : la planche (la page du PDF) posée en semi-transparence sur le fond de carte,
// avec la piste et les repères VFR de la base ; une page sans calage se montre seule, sur fond gris. La planche est lue et dessinée par
// les blocs qui existent (AeroDB.chartOriginal, render de la « Superposer » de la Carte, le socle map_base) ; le calage à la main est
// celui du module pur plate_adjust.js.
import {
  loadMapLibre,
  startTiles,
  styleFor
} from '../maps/lib/map_base.js';
import {
  render
} from '../maps/chart_overlay.js';
import './plate_adjust.js';
import {
  paintTraces,
  ensureTracePainter,
  paintFrame,
  vertexLook
} from './planches_traces.js';
import {
  paintAids,
  paintHands,
  shows,
  groundWords
} from './planches_aids.js';
import {
  fill,
  num,
  runwayLines,
  tableKind
} from './planches_model.js';
import {
  esc
} from './state.js';
import {
  opacitySlider,
  START_OPACITY
} from '../../frame/lib/opacity_slider.js';
import {
  TXP
} from './planches_texts.js';

const PLATE = 'sog-plate',
  RWY = 'sog-plate-rwy',
  VFR = 'sog-plate-vfr',
  BUSY_MS = [1000, 2000, 4000, 8000],
  RWY_COLOR = '#7b1fa2',
  VFR_COLOR = '#e8590c';
const sleep = ms => new Promise(r => setTimeout(r, ms));

/** Les octets puis le dessin d'une page : { pic } ou { error: true }. `signal` abandonne ; « busy » est redemandé, ce n'est pas un
 *  échec. AeroDB ne sert que les clés qu'il connaît : celles de la file (chartQueue). La page est dessinée par render de
 *  chart_overlay.js (pdf.js avec isEvalSupported faux, sans script ni requête dehors). */
async function readPlate(A, {
  sha256,
  page,
  box,
  corners
}, signal) {
  if (typeof A?.chartOriginal !== 'function' || !corners) return {
    error: true
  };
  // la carte sans `box` : la page n'a pas été mesurée (une phrase vraie, pas « illisible »)
  if (!Array.isArray(box)) return {
    error: true,
    noBox: true
  };
  try {
    for (let n = 0;; n++) {
      if (signal.aborted) return {
        error: true
      };
      const r = await A.chartOriginal(sha256, page, {
        signal
      });
      if (r?.ok === false && r.error === 'busy') {
        await sleep(BUSY_MS[Math.min(n, BUSY_MS.length - 1)]);
        continue;
      }
      if (r?.ok !== true) return {
        error: true
      };
      const pic = await render(r.bytes, {
        page,
        box,
        corners
      });
      return pic ? {
        pic
      } : {
        error: true
      };
    }
  } catch {
    return {
      error: true
    };
  }
}

/** Le volet : `host` reçoit la carte. `t` traduit un texte [fr, en, de, es], `lang` la langue. */
export function createPane(host, {
  aerodb,
  t,
  lang,
  onAidsFailed = () => {}
}) {
  host.innerHTML = `<div class="pl-gl" data-gl></div><canvas class="pl-traces" data-traces aria-hidden="true"></canvas><div class="pl-page" data-page hidden></div><div class="pl-banner" data-banner hidden></div><div class="pl-attrib" data-attrib hidden></div>
<div class="pl-pages" data-pages data-pa-ignore hidden></div><p class="pl-msg" data-msg role="status" hidden></p>`;
  const gl = host.querySelector('[data-gl]'),
    pageBox = host.querySelector('[data-page]'),
    banner = host.querySelector('[data-banner]'),
    msg = host.querySelector('[data-msg]'),
    // le curseur d'opacité est le composant commun du cadre (la Carte l'appelle aussi) : « Planche » ici, aucun libellé sur la Carte
    op = opacitySlider(host, {
      label: t(TXP.plate),
      name: t(TXP.opacity),
      lang,
      value: START_OPACITY,
      className: 'pl-opacity',
      onChange: () => {
        if (map?.getLayer(PLATE)) map.setPaintProperty(PLATE, 'raster-opacity', op.value());
      }
    }),
    slider = op.el;
  slider.hidden = true;
  slider.setAttribute('data-pa-ignore', '');
  let map = null,
    mapP = null,
    pic = null, // le dessin posé : { canvas, coordinates }
    markers = [],
    rwy = [], // les lignes de la piste de la base ([lon, lat]), retracées au-dessus du sol
    adjust = null,
    seen = null, // la planche posée : { georef, aircraft, wrong } (`wrong` : son calage est jugé faux : son cadre est rouge)
    traces = null, // les tracés lus pour elle (planches_traces.js)
    aids = null, // l'aide de calage lue pour elle (planches_aids.js) : les points de la base sous la planche
    seq = 0,
    ctrl = null,
    gone = false;

  const say = text => {
    msg.textContent = text || '';
    msg.hidden = !text;
  };
  const opacity = () => op.value();

  /** Les tracés par-dessus la carte, redessinés à chaque mouvement de la carte ou de la planche : le peintre est celui de Features. */
  function repaint() {
    const cv = host.querySelector('[data-traces]'),
      w = cv.clientWidth,
      h = cv.clientHeight,
      dpr = window.devicePixelRatio || 1;
    if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) {
      cv.width = Math.round(w * dpr);
      cv.height = Math.round(h * dpr);
    }
    const ctx = cv.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    if (!map || !seen) return;
    // l'attribution d'OpenStreetMap, au coin de la carte tant que le sol est dessiné
    const attrib = host.querySelector('[data-attrib]');
    attrib.hidden = !(aids && !aids.note && aids.ground?.items?.length && shows('ground'));
    attrib.textContent = attrib.hidden ? '' : groundWords()?.attribution || '';
    // le cadre de la planche : rouge, en tirets, quand son calage est jugé faux (un calage bon se tait) ; sous l'aide et les tracés
    if (seen.wrong) paintFrame(ctx, (adjust ? adjust.current() : seen.georef.corners).map(([lon, lat]) => map.project([lon, lat])));
    // l'aide de calage d'abord (elle est SOUS les tracés), puis les tracés
    const view = map.getBounds();
    paintAids(ctx, (lat, lon) => map.project([lon, lat]), aids, {
      w,
      h
    }, false, [view.getWest(), view.getSouth(), view.getEast(), view.getNorth()]);
    // la piste de la base est l'aide de référence : le sol ne la recouvre jamais
    if (!attrib.hidden) strokeRunway(ctx);
    // la main du tour de piste (SOG-0958), sur l'aide et sous les tracés : le peintre de la Carte, à côté des pistes que cet écran dessine
    paintHands(ctx, (lat, lon) => map.project([lon, lat]), aids, {
      bg: '#ffffff',
      dark: false
    });
    // le peintre de la Carte a échoué : l'aide s'est retirée (note « noPainter »), l'écran le dit une fois
    if (aids?.note && !aids.told) {
      aids.told = true;
      onAidsFailed();
    }
    if (!traces) return;
    // chaque calque a sa case : les tracés relus, puis ceux que le lecteur a trouvés
    paintTraces(ctx, (lat, lon) => map.project([lon, lat]), {
      ...traces,
      reviewed: shows('traces') ? traces.reviewed : [],
      // les tracés trouvés ont leur case, jugés ou non (« à juger », « jugés bons », « jugés faux » : une ligne de légende chacun)
      candidates: shows('unreviewed') ? traces.candidates : []
    }, {
      box: seen.georef.box,
      corners: adjust ? adjust.current() : seen.georef.corners
    }, seen.aircraft, {
      bg: '#ffffff',
      dark: false
    });
  }

  /** La piste de la base sur la toile (celle du fond de carte passe sous le sol peint) : sa couleur, bordée de blanc pour se lire sur la bande de piste. */
  function strokeRunway(ctx) {
    ctx.save();
    ctx.lineCap = 'round';
    for (const [color, width] of [
        ['#ffffff', 5],
        [RWY_COLOR, 3]
      ]) {
      ctx.strokeStyle = color;
      ctx.lineWidth = width;
      for (const line of rwy) {
        ctx.beginPath();
        for (const p of line.map(q => map.project(q))) ctx.lineTo(p.x, p.y);
        ctx.stroke();
      }
    }
    ctx.restore();
  }

  /** La carte, créée une fois ; null si le fond ne vient pas. */
  function ensureMap(bounds) {
    if (map) return Promise.resolve(map);
    return mapP ||= loadMapLibre().then(() => startTiles(gl, {
      style: styleFor(),
      bounds,
      padding: 30,
      attributionControl: {
        compact: true
      },
      alive: () => !gone,
      onLoad: m => m.on('move', () => {
        adjust?.redraw();
        repaint();
      })
    })).then(m => {
      map = m;
      mapP = null;
      // le bouton des mentions du fond, nommé dans la langue de l'écran
      const mentions = gl.querySelector('.maplibregl-ctrl-attrib-button');
      mentions?.setAttribute('aria-label', t(TXP.mapMentions));
      mentions?.setAttribute('title', t(TXP.mapMentions));
      return m;
    });
  }

  /** Retirer la planche posée et ce que la base dessine. */
  function clearLayers() {
    for (const mk of markers) mk.remove();
    markers = [];
    rwy = [];
    if (!map) return;
    for (const id of [VFR, RWY, PLATE]) {
      if (map.getLayer(id)) map.removeLayer(id);
      if (map.getSource(id)) map.removeSource(id);
    }
  }

  function drop() {
    if (pic) pic.canvas.width = 0;
    pic = null;
  }

  /** Poser la planche : une source « canvas » de MapLibre (aucune URL, aucune image écrite) et sa couche. La Carte a le même geste dans
   *  chart_overlay.put(), qui lit son propre état ; l'entrée pure demandée à son propriétaire (layCanvas) le remplacera ici. */
  function lay() {
    map.addSource(PLATE, {
      type: 'canvas',
      canvas: pic.canvas,
      coordinates: pic.coordinates,
      animate: false
    });
    map.addLayer({
      id: PLATE,
      type: 'raster',
      source: PLATE,
      paint: {
        'raster-opacity': opacity(),
        'raster-fade-duration': 0
      }
    });
  }

  /** La piste (les seuils de la base joints) et, sur une carte à vue, les repères VFR avec leur code ; rend ce qui est dessiné. */
  async function baseLayers(card, me) {
    const vfrKind = tableKind(card) === 'VAC' || tableKind(card) === 'VACH',
      [rwys, vfr] = await Promise.all([
        Promise.resolve().then(() => aerodb?.runways?.(card.icao)).catch(() => null),
        vfrKind ? Promise.resolve().then(() => aerodb?.vfrRoutes?.(card.icao)).catch(() => null) : null
      ]),
      drawn = {
        runway: false,
        vfr: false
      };
    if (me !== seq || !map) return drawn;
    // la base a répondu et n'a aucun seuil placé pour ce terrain (une lecture qui échoue n'affirme rien) : la légende le dit
    drawn.noThreshold = Array.isArray(rwys) && !rwys.some(r => Number.isFinite(r?.lat) && Number.isFinite(r?.lon));
    const lines = runwayLines(rwys);
    if (lines.length) {
      map.addSource(RWY, {
        type: 'geojson',
        data: {
          type: 'Feature',
          geometry: {
            type: 'MultiLineString',
            coordinates: lines
          },
          properties: {}
        }
      });
      map.addLayer({
        id: RWY,
        type: 'line',
        source: RWY,
        paint: {
          'line-color': RWY_COLOR,
          'line-width': 3
        }
      });
      drawn.runway = true;
      rwy = lines;
      repaint();
    }
    // une hélistation : la base n'a pas de seuils de FATO, seulement la position du terrain : un « H » l'y marque ; sans position, rien (et l'aide le dit)
    else if (card.kind === 'VACH') {
      const ad = await Promise.resolve().then(() => aerodb?.aerodromes?.({
        icao: card.icao
      })).then(list => list?.[0]).catch(() => null);
      if (me !== seq || !map) return drawn;
      if (Number.isFinite(ad?.lat) && Number.isFinite(ad?.lon)) {
        const el = document.createElement('span');
        el.className = 'pl-fato';
        el.textContent = 'H';
        markers.push(new window.maplibregl.Marker({
          element: el
        }).setLngLat([ad.lon, ad.lat]).addTo(map));
        drawn.runway = true;
        drawn.heli = true; // la légende dit « Hélistation » en face du « H »
      }
    }
    // le tri des repères par leur ORIGINE : un point aux coordonnées publiées est une aide (« Repères VFR ») ; un sommet posé à la main sur le dessin
    // va avec les tracés lus de la carte (son calque, sa case)
    const all = (vfr?.points || []).filter(p => Number.isFinite(p?.lat) && Number.isFinite(p?.lon)),
      pts = all.filter(p => p.origin === 'published'),
      placed = all.filter(p => p.origin !== 'published');
    for (const p of placed) {
      const el = document.createElement('span');
      el.className = 'pl-drawn';
      const name = document.createElement('span');
      name.textContent = String(p.code || p.vrp || '').slice(0, 12);
      el.append(name);
      el.style.display = shows('traces') ? '' : 'none';
      markers.push(new window.maplibregl.Marker({
        element: el
      }).setLngLat([p.lon, p.lat]).addTo(map));
    }
    drawn.placed = placed.length > 0;
    if (placed.length) ensureTracePainter().then(styleVertices);
    if (pts.length) {
      map.addSource(VFR, {
        type: 'geojson',
        data: {
          type: 'FeatureCollection',
          features: pts.map(p => ({
            type: 'Feature',
            geometry: {
              type: 'Point',
              coordinates: [p.lon, p.lat]
            },
            properties: {}
          }))
        }
      });
      map.addLayer({
        id: VFR,
        type: 'circle',
        source: VFR,
        paint: {
          'circle-color': VFR_COLOR,
          'circle-radius': 6,
          'circle-stroke-color': '#fff',
          'circle-stroke-width': 1
        }
      });
      // les codes en marqueurs de page (le style du fond n'a pas forcément de polices pour une couche de texte)
      const ml = window.maplibregl;
      for (const p of pts) {
        const el = document.createElement('span');
        el.className = 'pl-vfr';
        el.textContent = String(p.code || p.vrp || '').slice(0, 12);
        markers.push(new ml.Marker({
          element: el,
          anchor: 'bottom-right',
          offset: [-4, -4]
        }).setLngLat([p.lon, p.lat]).addTo(map));
      }
      drawn.vfr = true;
    }
    return drawn;
  }

  /** Les sommets posés à la main prennent le style des tracés relus (teinte, anneau, taille : ceux du peintre, jamais une couleur d'ici). */
  function styleVertices() {
    const v = vertexLook();
    if (!v) return;
    host.style.setProperty('--pl-ink', v.ink);
    host.style.setProperty('--pl-ring', v.ring);
    host.style.setProperty('--pl-dot', `${2 * v.r}px`);
  }

  /** La case « Repères VFR » : le calque et les codes des repères, montrés ou cachés ; les sommets posés à la main suivent la case des tracés lus. */
  function showVfr() {
    for (const mk of markers)
      if (mk.getElement().classList.contains('pl-drawn')) mk.getElement().style.display = shows('traces') ? '' : 'none';
    if (!map?.getLayer?.(VFR)) return;
    const on = shows('vfr');
    map.setLayoutProperty(VFR, 'visibility', on ? 'visible' : 'none');
    for (const mk of markers)
      if (mk.getElement().classList.contains('pl-vfr')) mk.getElement().style.display = on ? '' : 'none';
  }

  function endAdjust() {
    adjust?.stop();
    adjust = null;
    banner.hidden = true;
    host.classList.remove('adjusting');
  }

  /** Montrer une carte. `georef` null : la page seule. Rend { ok, onMap, runway, vfr } (ok faux : la planche n'est pas affichée, la
   *  raison est écrite dans le volet). `keepView` : la vue reste (bascule ancienne / nouvelle page). */
  async function show(card, {
    sha256 = card.sha256,
    page = card.page,
    georef = card.georef,
    keepView = false
  } = {}) {
    const me = ++seq;
    ctrl?.abort();
    ctrl = new AbortController();
    endAdjust();
    clearLayers();
    drop();
    seen = null;
    traces = null;
    aids = null;
    repaint();
    slider.hidden = true;
    pageBox.hidden = true;
    pageBox.replaceChildren();
    say(t(TXP.plateReading));
    const box = georef?.box || card.box,
      corners = georef?.corners || [
        [0, 0],
        [1, 0],
        [1, 1],
        [0, 1]
      ],
      r = await readPlate(aerodb, {
        sha256,
        page,
        box,
        corners
      }, ctrl.signal);
    if (me !== seq || gone) {
      if (r.pic) r.pic.canvas.width = 0;
      return {
        ok: false,
        stale: true
      };
    }
    if (r.error) {
      say(r.noBox ? '' : t(TXP.plateBad)); // une page sans boîte est relue à son ouverture : l'écran dit la lecture, pas une phrase ici
      gl.hidden = true;
      return {
        ok: false,
        noBox: !!r.noBox
      };
    }
    pic = r.pic;
    say('');
    if (!georef) {
      gl.hidden = true;
      pageBox.hidden = false;
      pageBox.append(pic.canvas);
      return {
        ok: true,
        onMap: false
      };
    }
    gl.hidden = false;
    const lons = pic.coordinates.map(c => c[0]),
      lats = pic.coordinates.map(c => c[1]),
      bounds = [
        [Math.min(...lons), Math.min(...lats)],
        [Math.max(...lons), Math.max(...lats)]
      ],
      m = await ensureMap(bounds);
    if (me !== seq || gone) return {
      ok: false,
      stale: true
    };
    if (!m) {
      say(t(TXP.mapBad));
      return {
        ok: false
      };
    }
    m.resize();
    clearLayers();
    // toujours cadrer : une carte choisie pendant que le fond venait trouve la carte créée aux bornes de la précédente
    if (!keepView) m.fitBounds(bounds, {
      padding: 30,
      animate: false
    });
    lay();
    seen = {
      georef,
      aircraft: card.kind === 'VACH' ? 'rotary' : 'fixed',
      wrong: card.status === 'refused'
    };
    slider.hidden = false;
    const drawn = await baseLayers(card, me);
    return {
      ok: true,
      onMap: true,
      ...drawn
    };
  }

  /** Commencer l'ajustement de la planche posée, partie de `georef` (le calage montré). `onChange(corners)` à chaque mouvement. */
  function startAdjust(georef, onChange) {
    if (!map || !pic) return null;
    endAdjust();
    const startPic = pic.coordinates.map(c => c.slice()),
      coarse = matchMedia('(pointer: coarse)').matches;
    banner.textContent = t(coarse ? TXP.adjustTouch : TXP.adjustMouse);
    banner.hidden = false;
    host.classList.add('adjusting');
    // la planche entière à l'écran, avec la place du bandeau et de la poignée ronde au-dessus d'elle, de la réglette dessous
    map.resize();
    const lons = georef.corners.map(c => c[0]),
      lats = georef.corners.map(c => c[1]);
    map.fitBounds([
      [Math.min(...lons), Math.min(...lats)],
      [Math.max(...lons), Math.max(...lats)]
    ], {
      padding: {
        top: banner.offsetHeight + 48,
        bottom: 64,
        left: 28,
        right: 28
      },
      animate: false
    });
    adjust = globalThis.PlateAdjust.attach(host, {
      corners: georef.corners,
      coarse,
      project: ll => map.project(ll),
      unproject: xy => map.unproject(xy).toArray(),
      onChange: () => {
        map.getSource(PLATE)?.setCoordinates(adjust.apply(startPic));
        onChange(adjust.current());
        repaint();
      },
      // un doigt sur la planche la déplace : la carte suspend son déplacement le temps de ce geste ; deux doigts restent à la carte
      onGesture: active => map.dragPan[active ? 'disable' : 'enable']()
    });
    return {
      corners: () => adjust.current(),
      step: (kind, big) => adjust?.step(kind, big),
      /** Abandonner : la planche revient où elle était. */
      cancel() {
        map.getSource(PLATE)?.setCoordinates(startPic);
        endAdjust();
        repaint();
      }
    };
  }

  return {
    show,
    startAdjust,
    endAdjust,
    /** Les tracés de la planche posée (null : aucun). */
    traces(data) {
      traces = data;
      repaint();
    },
    /** L'aide de calage de la planche posée (null : aucune). */
    aids(data) {
      aids = data;
      showVfr();
      repaint();
    },
    /** Le centre de la vue ouverte, { lat, lon }, ou null tant qu'aucune carte n'est affichée (une carte jamais calée n'a pas encore de fond). */
    center() {
      const c = map?.getCenter?.();
      return c && Number.isFinite(c.lat) && Number.isFinite(c.lng) ? {
        lat: c.lat,
        lon: c.lng
      } : null;
    },
    /** La bascule « Ancienne page / Nouvelle page » (l'écran la remplit), ou rien. */
    pages: () => host.querySelector('[data-pages]'),
    resize: () => {
      map?.resize();
      adjust?.redraw();
      repaint();
    },
    destroy() {
      gone = true;
      seq++;
      ctrl?.abort();
      endAdjust();
      clearLayers();
      drop();
      map?.remove();
      map = null;
    }
  };
}

/** La ligne « Échelle 1/248 600, rotation 2,9° » des coins donnés, pour un cadre de `box` (points). */
export function adjustLine(corners, box, t, lang) {
  const r = globalThis.PlateAdjust.read(corners, box[2] - box[0]);
  return fill(t(TXP.scaleTurn), {
    s: num(Math.round(r.scale / 100) * 100, lang, 0),
    r: num(r.rotation, lang, 1)
  });
}
