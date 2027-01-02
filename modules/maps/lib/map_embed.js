// V3 maps — la carte d'un vol dessinée HORS ÉCRAN, pour l'imprimer (SOG-1024 lot 1 ; l'ergonome, 2 janv. 2027, « A, validé ») : la route cadrée en
// entier sur le fond de la Carte, avec les couches du pilote, TOC et TOD, la barre d'échelle et le nord en haut ; une image (un canvas) et le crédit du
// fond lu dans son style. Sans que la Carte soit ouverte ni affichée : un fond MapLibre dans un cadre caché de taille fixe, attendu jusqu'à ce que ses
// tuiles soient là, relu, puis retiré aussitôt (rien n'est gardé que l'image) ; passé le délai, le fond uni (contours des pays, aucun réseau) et `plain`.
// Le dessin aéronautique est celui de la Carte (render.js), la lecture d'AeroDB celle de la Carte (aero_read.js), le profil d'affichage celui de la
// Carte (profile_of.js) : rien n'est recopié. Une carte posée (« Superposer ») n'y entre jamais : ce fichier ne la connaît pas.
// La même fonction servira la fiche de mission en PDF (lot 2) : `mission` { points, zones } au lieu d'une route, l'image dans doc.addImage.
// Aucun texte d'interface : les libellés sont ceux des données (codes, niveaux), « TOC », « TOD », « N » et « NM ». Aucun hôte n'est ajouté ici : le
// style est celui que l'appelant choisit (map_base.styleFor, les hôtes de la Carte, que son module déclare dans son `net`).
//   import { loadEmbed, embedProfile, routeImage, PAPER } from '../maps/lib/map_embed.js';
//   await loadEmbed() → vrai si les bibliothèques sont là ;
//   embedProfile({ ui, repo, flight, heli }) → { profile, layers, mode } : le profil que la Carte dessinerait pour ce vol (profile_of.js printProfile) ;
//   await routeImage({ route, marks, distanceNm, mission, profile, aerodb, data, style, level, width, height, pixelRatio, wait, padding })
//     → { canvas, credit, plain, scaleNm, sources } ; null sans rien à cadrer.

import {
  loadMapLibre,
  startTiles,
  TILE_WAIT,
  reliefLayer,
  placeLayerIds,
  loadOutlines,
  drawPlain
} from './map_base.js';
import {
  readAero,
  corridorOf
} from './aero_read.js';
import {
  printProfile
} from './profile_of.js';

/** Les bibliothèques de la Carte dont la brique a besoin (scripts classiques, une fois par page), dans l'ordre de screen.js LIBS. */
const LIBS = [
  ['SogVlimit', '../../../frame/lib/vlimit.js'],
  ['SiaAero', 'aero_symbols.js'],
  ['MapsRender', '../render.js'],
  ['MapsRender.parts.airspace', '../render_airspace.js'],
  ['MapsRender.parts.route', '../render_route.js'],
  ['MAPS_PROFILES', 'profiles.js']
];
const has = glob => !!glob.split('.').reduce((o, k) => o?.[k], window);
let libsP = null;
/** Charge les bibliothèques (une fois ; la demande suivante réessaie après un échec) ; MapLibre à part, à la prise de l'image. */
export function loadEmbed() {
  return libsP ||= (async () => {
    try {
      for (const [glob, file] of LIBS)
        if (!has(glob)) await import(new URL(`${file}?v=0`, import.meta.url).href);
      return LIBS.every(([g]) => has(g));
    } catch {
      return false;
    } finally {
      if (!LIBS.every(([g]) => has(g))) libsP = null;
    }
  })();
}

/** Le papier : un dessin à imprimer est clair, quel que soit le ton de l'écran (render.js tokens, ses valeurs de repli). */
export const PAPER = Object.freeze({
  bg: '#fff',
  page: '#eef2f6', // la mer du fond uni (la Carte : drawPlain, sea = page)
  fg: '#17202a',
  muted: '#5b6670',
  grid: '#d9dee4',
  accent: '#1d6fd8',
  ok: '#1e7d32',
  warn: '#9a5b00',
  err: '#b3261e',
  map: {
    sid: '',
    star: '',
    app: '',
    proc: ['', '', '', '', '', '', '', '']
  },
  dark: false
});

/** Le profil que la Carte dessinerait pour ce vol : ui (cache/maps/ui.json de l'appareil), repo (profils de la compagnie), flight (le vol : règles et niveau),
 *  heli (l'aéronef est un hélicoptère). Les bibliothèques sont chargées (loadEmbed). */
export const embedProfile = ({
  ui,
  repo,
  flight,
  heli = false
} = {}) => printProfile({
  ui,
  repo,
  rules: flight?.route?.rules,
  levelFt: +flight?.level?.ft || 0, // le niveau du vol, lu comme la Carte le lit (data.js)
  heli
});

const num = v => typeof v === 'number' && Number.isFinite(v);
const placed = p => p && num(p.lat) && num(p.lon) && Math.abs(p.lat) <= 90 && Math.abs(p.lon) <= 540;
const rad = d => d * Math.PI / 180;
const psi = la => Math.log(Math.tan(Math.PI / 4 + rad(Math.max(-85, Math.min(85, la))) / 2));
const unpsi = p => (2 * Math.atan(Math.exp(p)) - Math.PI / 2) * 180 / Math.PI;
/** Longueur (NM) d'un tronçon le long de la loxodromie, le trait de la carte (droit en Mercator). */
const legNm = (a, b) => Math.hypot((b.lat - a.lat) * 60, (b.lon - a.lon) * 60 * Math.cos(rad((a.lat + b.lat) / 2)));

/** Les repères TOC et TOD du vol posés sur la route : marks (flight.profile.marks, nm le long des points ramenés à distanceNm, vertical_path.js) → [{ kind,
 *  name, lat, lon }] ; un repère hors de la route, ou une route sans longueur, n'est pas posé. */
export function marksOn(route, marks, distanceNm) {
  const pts = (route || []).filter(placed),
    cum = [0];
  for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + legNm(pts[i - 1], pts[i]));
  const total = cum.at(-1) || 0,
    k = distanceNm > 0 && total > 0 ? total / distanceNm : 1,
    out = [];
  for (const m of Array.isArray(marks) ? marks : []) {
    if (!m || (m.kind !== 'toc' && m.kind !== 'tod') || !num(m.nm) || total <= 0) continue;
    const d0 = m.nm * k;
    if (d0 < 0 || d0 > total + 1e-6) continue;
    // au bout de la route à un arrondi près : sur la dernière branche, jamais sur la première (Sécurisation, 2 janv. 2027)
    const d = Math.min(d0, total);
    const i = Math.max(1, cum.findIndex(c => c >= d)),
      a = pts[i - 1],
      b = pts[i],
      t = cum[i] > cum[i - 1] ? (d - cum[i - 1]) / (cum[i] - cum[i - 1]) : 0;
    out.push({
      kind: m.kind,
      name: m.kind === 'toc' ? 'TOC' : 'TOD',
      lat: unpsi(psi(a.lat) + (psi(b.lat) - psi(a.lat)) * t),
      lon: a.lon + (b.lon - a.lon) * t
    });
  }
  return out;
}

/** La longueur ronde de la barre d'échelle (NM) : 1, 2 ou 5 × 10^n, la plus grande qui tient dans maxNm. */
export function niceNm(maxNm) {
  if (!(maxNm > 0)) return 0;
  const e = Math.pow(10, Math.floor(Math.log10(maxNm)));
  return [5, 2, 1].map(f => f * e).find(v => v <= maxNm) || e;
}

/** Le crédit du fond lu dans son style : l'attribution de chaque source, sans balise, une fois chacune, jointes par « · ». */
function creditOf(map) {
  const seen = new Set();
  for (const id of Object.keys(map.getStyle()?.sources || {})) {
    const a = String(map.getSource(id)?.attribution || '').replace(/<[^>]*>/g, ' ').replace(/&copy;/g, '©').replace(/&amp;/g, '&').replace(
      /\s+/g,
      ' ').trim();
    if (a) a.split(/\s*[|·]\s*/).filter(Boolean).forEach(x => seen.add(x));
  }
  return [...seen].join(' · ');
}

/** La carte MapLibre prête : toutes ses tuiles chargées (« idle »), au plus ms ; faux passé le délai. */
const idle = (map, ms) => new Promise(ok => {
  const t = setTimeout(() => ok(false), Math.max(0, ms));
  if (map.loaded?.() && map.areTilesLoaded?.()) {
    clearTimeout(t);
    return ok(true);
  }
  map.once('idle', () => {
    clearTimeout(t);
    ok(true);
  });
});

/** TOC et TOD (losanges de la Carte, draw.js drawPlanOnMap) et leur nom à droite, avec son halo. */
function drawMarks(ctx, toC, pts) {
  const col = window.MapsRender.palette(false).plan;
  ctx.save();
  ctx.font = '700 11px Arial,sans-serif';
  ctx.textBaseline = 'middle';
  ctx.lineJoin = 'round';
  for (const m of pts) {
    const q = toC(m.lat, m.lon),
      k = 7;
    ctx.beginPath();
    ctx.moveTo(q.x, q.y - k);
    ctx.lineTo(q.x + k, q.y);
    ctx.lineTo(q.x, q.y + k);
    ctx.lineTo(q.x - k, q.y);
    ctx.closePath();
    ctx.fillStyle = col;
    ctx.fill();
    ctx.strokeStyle = PAPER.bg;
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.lineWidth = 3;
    ctx.strokeText(m.name, q.x + k + 4, q.y - k - 2);
    ctx.fillStyle = PAPER.fg;
    ctx.fillText(m.name, q.x + k + 4, q.y - k - 2);
  }
  ctx.restore();
}

/** La barre d'échelle (en bas à gauche, mesurée au centre de la carte) et le nord en haut (en haut à droite) ; rend la longueur de la barre (NM). */
function drawFrameMarks(ctx, toC, W, H, centerLat, centerLon) {
  const a = toC(centerLat, centerLon),
    b = toC(centerLat, centerLon + 1),
    pxDeg = Math.abs(b.x - a.x),
    nmPx = pxDeg > 0 ? 60 * Math.cos(rad(centerLat)) / pxDeg : 0,
    nm = niceNm(nmPx > 0 ? W / 4 * nmPx : 0),
    len = nm > 0 ? nm / nmPx : 0,
    x0 = 66, // après les latitudes du cadre gradué, écrites au bord gauche
    y0 = H - 26;
  ctx.save();
  ctx.font = '11px Arial,sans-serif';
  ctx.lineJoin = 'round';
  ctx.textBaseline = 'bottom';
  const label = (t, x, align) => {
    ctx.textAlign = align;
    ctx.strokeStyle = PAPER.bg;
    ctx.lineWidth = 3;
    ctx.strokeText(t, x, y0 - 3);
    ctx.fillStyle = PAPER.fg;
    ctx.fillText(t, x, y0 - 3);
  };
  if (len > 0) {
    // deux moitiés, noire puis blanche, dans un cadre noir (la maquette validée de Pré-vol)
    ctx.fillStyle = PAPER.fg;
    ctx.fillRect(x0, y0, len / 2, 5);
    ctx.fillStyle = PAPER.bg;
    ctx.fillRect(x0 + len / 2, y0, len / 2, 5);
    ctx.strokeStyle = PAPER.fg;
    ctx.lineWidth = 1;
    ctx.strokeRect(x0 + .5, y0 + .5, len - 1, 4);
    label('0', x0, 'center');
    label(String(nm / 2), x0 + len / 2, 'center');
    label(`${nm} NM`, x0 + len, 'left');
  }
  // le nord : une flèche et « N », la carte est en Mercator sans rotation
  const nx = W - 34,
    ny = 22;
  ctx.beginPath();
  ctx.moveTo(nx, ny);
  ctx.lineTo(nx + 7, ny + 22);
  ctx.lineTo(nx, ny + 17);
  ctx.lineTo(nx - 7, ny + 22);
  ctx.closePath();
  ctx.fillStyle = PAPER.fg;
  ctx.strokeStyle = PAPER.bg;
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.fill();
  ctx.font = '700 12px Arial,sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'top';
  ctx.lineWidth = 3;
  ctx.strokeText('N', nx, ny + 25);
  ctx.fillText('N', nx, ny + 25);
  ctx.restore();
  return nm;
}

/** La carte du vol, hors écran (voir l'en-tête). route : les points dessinés ([{ id, lat, lon, … }], ceux du trait du vol) ; mission : { points, zones } (lot 2) ;
 *  marks et distanceNm : TOC et TOD (flight.profile) ; profile : embedProfile(…).profile ; data : les éléments d'AeroDB (sinon lus par aerodb : readAero,
 *  sans mémoire) ; style : le style du fond (map_base.styleFor) ; level (ft) → le texte d'un niveau ; width, height : la taille de l'image en px CSS ;
 *  pixelRatio : sa netteté ; wait : le délai total des tuiles (ms) ; padding : la marge du cadrage (px). Rend null sans rien à cadrer. */
export async function routeImage({
  route = [],
  marks = null,
  distanceNm = 0,
  mission = null,
  profile,
  aerodb = null,
  data = null,
  style,
  level = null,
  width = 700,
  height = 535,
  pixelRatio = 2,
  wait = TILE_WAIT,
  padding = 36
} = {}) {
  if (!await loadEmbed()) return null;
  const R = window.MapsRender,
    pts = (route || []).filter(placed),
    fitPts = [...pts, ...(mission?.points || []).filter(placed)];
  if (!fitPts.length || !profile) return null;
  const W = Math.round(width),
    H = Math.round(height),
    pr = pixelRatio > 0 ? pixelRatio : 1,
    fit = R.bboxOf(fitPts, fitPts.length > 1 ? 2 : 10),
    t0 = Date.now();
  // le fond MapLibre dans un cadre caché de taille fixe (jamais display:none : MapLibre a besoin d'une taille), retiré dès la prise
  let map = null,
    box = null;
  const ml = style ? await loadMapLibre().catch(() => null) : null;
  if (ml) {
    box = document.createElement('div');
    box.setAttribute('aria-hidden', 'true');
    box.style.cssText = `position:fixed;left:-${W + 100}px;top:0;width:${W}px;height:${H}px;pointer-events:none;opacity:0`;
    document.body.append(box);
    map = await startTiles(box, {
      style,
      bounds: [
        [fit.w, fit.s],
        [fit.e, fit.n]
      ],
      padding,
      wait,
      pixelRatio: pr,
      contextAttributes: {
        preserveDrawingBuffer: true
      }
    }).catch(() => null);
  }
  try {
    if (map) {
      reliefLayer(map, !!profile.hillshade);
      // nos villes dessinées : les noms de lieux du fond s'effacent (la Carte, draw.js baseNames)
      if (profile.cities && profile.elements?.agglos !== false) try {
        for (const id of placeLayerIds(map)) map.setLayoutProperty(id, 'visibility', 'none');
      } catch {
        /* style sans noms de lieux */
      }
      if (!await idle(map, wait - (Date.now() - t0))) {
        map.remove();
        map = null;
      }
    }
    const bb = map?.getBounds?.(),
      shown = bb ? {
        w: bb.getWest(),
        s: bb.getSouth(),
        e: bb.getEast(),
        n: bb.getNorth()
      } : null,
      plainProj = map ? null : R.mercator(fit, W, H, padding),
      toC = map ? (lat, lon) => map.project([lon, lat]) : plainProj.toC,
      view = shown || plainProj.shown || fit;
    // les éléments de la vue : l'appelant les donne, sinon AeroDB, lus comme la Carte les lit (le couloir du profil)
    const got = data || (aerodb ? (await readAero(aerodb, {
      route: pts,
      box: view,
      profile,
      corridor: corridorOf(+profile.corridorNm || 0, view, W, !mission && pts.length > 1)
    }).catch(() => null))?.data : null) || {};
    const canvas = document.createElement('canvas');
    canvas.width = Math.round(W * pr);
    canvas.height = Math.round(H * pr);
    const raw = canvas.getContext('2d');
    raw.fillStyle = PAPER.bg;
    raw.fillRect(0, 0, canvas.width, canvas.height);
    if (map) raw.drawImage(map.getCanvas(), 0, 0, canvas.width, canvas.height);
    raw.setTransform(pr, 0, 0, pr, 0, 0);
    const ctx = R.themed(raw, PAPER);
    if (!map) {
      await loadOutlines(aerodb).catch(() => null); // sans contours : la mer seule, jamais d'erreur
      drawPlain(ctx, toC, W, H, { // les couleurs du fond uni de la Carte (draw.js), sur le papier
        sea: PAPER.page,
        land: PAPER.bg,
        border: PAPER.grid
      });
    }
    R.draw(ctx, {
      toC,
      W,
      H,
      scale: 1,
      bbox: view,
      profile,
      data: got,
      route: pts,
      mission,
      theme: PAPER,
      level
    });
    drawMarks(ctx, toC, marksOn(pts, marks, distanceNm));
    const scaleNm = drawFrameMarks(ctx, toC, W, H, (view.s + view.n) / 2, (view.w + view.e) / 2);
    return {
      canvas,
      credit: map ? creditOf(map) : '',
      plain: !map,
      scaleNm,
      // les sources du fond au moment de la prise, leur type (un cas dit qu'aucune carte posée n'y entre)
      sources: map ? Object.entries(map.getStyle()?.sources || {}).map(([id, s]) => ({
        id,
        type: s?.type || ''
      })) : []
    };
  } finally {
    try {
      map?.remove();
    } catch {
      /* déjà retirée */
    }
    box?.remove();
  }
}
