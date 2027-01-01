// V3 maps — dessin de la carte (modules/maps/SPEC.md § 5, § 6) : la surcouche aéronautique sur son canvas, par-dessus
// MapLibre ou le fond uni, un dessin par tour d'animation ; la projection de la vue (copies du monde, ligne de changement de
// date), la taille du fond MapLibre, le relief ombré, les noms de lieux du fond, TOC / TOD, le curseur commun, les
// procédures. Les données de la vue sont relues (data.js) quand la vue sort de celles chargées.

import {
  magVarCache
} from '../../frame/lib/mag_course.js'; // SOG-0928 : la déclinaison du cadre, une lecture par case de 1°
import {
  drawAlts
} from './alts.js';
import {
  drawProposedAltn
} from './altn.js';
import {
  canvasDpr
} from './canvas_scale.js';
import {
  S,
  got,
  onMission,
  level,
  tileLoader,
  keptRoute,
  greatCircle,
  thinPx,
  tt,
  vfrView,
  layHooks
} from './state.js';
import {
  TX
} from './texts.js';
import {
  nearLon
} from '../../frame/lib/geo.js';
import {
  mapSize as baseSize,
  setBottomInset,
  loadOutlines as baseOutlines,
  plainView,
  drawPlain,
  COVER_ZOOM
} from './lib/map_base.js';
import {
  drawAtc,
  drawAtcBand,
  drawAtcLabels,
  atcSync
} from './atc.js';
import {
  drawPelican,
  pelAvail
} from './pelican.js';
import {
  drawScoop,
  hospCodes,
  paintSiteNames,
  siteNames,
  scoopAvail
} from './fire.js'; // SOG-1026 : les zones d'écopage du groupe « Feu et secours »
import {
  drawSigmetPlan
} from './sigmet_coupe.js'; // les SIGMET du vol en vue de plan
import {
  layersNow,
  adHidden,
  detailShift,
  fillLayers,
  ZOOM_UNDER
} from './layers.js';
import {
  refresh,
  wantBox,
  corridorFor,
  natCheck,
  within,
  fresh,
  widthNm,
  WORLD_NM,
  directTrails
} from './data.js';
import {
  status,
  noteOnce,
  header
} from './screen.js';
import {
  withEta,
  natFlightOf,
  drawProgress,
  isStarted
} from './flight_time.js';
import {
  paintTraceLabels
} from './circuits.js'; // les étiquettes des tracés VFR, aux places de la passe, par-dessus les traits
import {
  drawVfr,
  vfrTags,
  vfrVrpIds,
  vfrViewSync,
  vfrHandRunways,
  vfrStrokes,
  vfrLines
} from './vfr.js';
import {
  drawWinds
} from './tips.js';
import {
  drawDraft,
  DRAFT_FADE
} from './route_draft.js'; // SOG-1029 : la route écrite dans Carburant, pendant la frappe
import {
  groundLayout,
  groundLight,
  groundBtnHide,
  paintRunwayBands,
  runwayStrips
} from './ground.js';
import {
  splitFor,
  splitOff,
  paintChart,
  laidOn
} from './laid_split.js'; // the chart laid between the base and the pilot (the user and the ergonomist, 21 Dec 2026)
import {
  layOpacity
} from './chart_overlay.js';
import {
  closedText
} from './nature.js';
import {
  reserveBands,
  slideVectors
} from './paint_aids.js'; // the runway bands told to the collision pass (B, 21 Dec 2026); the vectors off the beacon symbols (21 Dec 2026)
import {
  legendSync
} from './sheet_view.js'; // la légende de la feuille : le groupe « Procédures » suit les marques de chaque dessin
import {
  layout as procLayout,
  procMarks,
  draw as drawProcs,
  drawLabels as drawProcLabels,
  runwayArrows,
  drawRunways,
  repaintRunwayNumbers,
  reserveRunways,
  wantDrawnRunways,
  routeLines
} from './procs.js';
import {
  covSync,
  covFlush
} from './coverage.js';
import {
  adTitle,
  isCode
} from '../../frame/lib/adnames.js';
import {
  chooseLayout,
  DIM
} from './choose.js';
import {
  consultLayout,
  consultChip
} from './consult.js';
import {
  lightPaths,
  drawLight,
  sameSrc
} from './light.js';

// ---------------------------------------------------------------- l'ordonnanceur : trois états (refonte R-M3)
// (V3 maps, 30 octobre : « déplacement de carte sur la région de Paris : très saccadé », puis « le freeze de refresh est efficace
// pour la fluidité, mais gênant pour se déplacer : un intermédiaire ? ») — rest : un dessin complet par tour d'animation quand il est
// demandé ; move : un geste — les demandes de dessin complet attendent, l'image du dernier dessin complet est copiée au premier
// mouvement, puis au plus un dessin léger toutes les LIGHT_MS (traits seuls, light.js : rien d'étiqueté, aucune collision), la
// copie translatée et mise à l'échelle par ses deux coins géographiques entre deux ; un dessin léger de plus de LIGHT_MAX_MS sur cette
// base rend la main à la copie seule pour le reste du geste ; settle : fin du geste (150 ms sans mouvement), retour à rest et le
// dessin complet (étiquettes, vecteurs, collisions, lectures), les demandes faites pendant le geste comprises
const REST_MS = 150,
  LIGHT_MS = 120,
  LIGHT_MAX_MS = 8;
/** L'état de l'ordonnanceur : state, la case du tour d'animation (raf, kind : 'full' l'emporte sur 'move'), la minuterie du repos,
 *  le dernier dessin léger et s'il reste permis pour ce geste. */
/** Combien de temps (ms) après un changement de position de la feuille ses changements de taille sont attendus, sans qu'une lecture des données soit demandée pour chacun (S.sheetBusyAt, posé par sheet_view.js, remis à zéro à l'arrêt) : la borne
 *  garde la lecture si l'arrêt ne vient jamais. */
const SHEET_BUSY_MS = 600;
const sched = {
  state: 'rest',
  raf: 0,
  kind: null,
  rest: 0,
  lastLight: 0,
  lightOn: false
};
/** Une seule case de tour d'animation pour tous les dessins ; une demande complète l'emporte sur un mouvement déjà demandé. */
function tick(kind) {
  if (sched.raf) {
    if (kind === 'full') sched.kind = 'full';
    return;
  }
  sched.kind = kind;
  sched.raf = requestAnimationFrame(() => {
    const k = sched.kind;
    sched.raf = 0;
    sched.kind = null;
    if (!S) return;
    if (k === 'full' || !S.map || !S.frame?.bmp || !S.lightSrc)
      return draw(); // pas de source du dessin léger (carte de mission, route vide) : le dessin complet
    // le dessin léger reprend les listes du dernier dessin complet, tracées aux seuils de SON zoom : un geste qui change de zoom d'un demi-niveau ou plus (pincer, molette) les
    // ferait paraître à un autre zoom que le fond (SOG-0173 : « comme si le quart haut gauche avait un autre niveau de zoom ») : la copie de l'image seule, jusqu'au repos
    if (sched.lightOn && performance.now() - sched.lastLight >= LIGHT_MS && Math.abs(S.map.getZoom() - (S.lightZoom ?? S.map
        .getZoom())) < .5) light();
    else follow();
  });
}
/** Demande un dessin complet au prochain tour d'animation ; pendant un geste, la demande attend le repos (un survol, une lecture
 *  qui aboutit ne relancent pas tout le dessin au milieu d'un pan). */
export const schedule = () => {
  if (S && sched.state === 'rest') tick('full');
};
layHooks.draw = schedule; // the laid chart asks its drawings through state.js (chart_overlay.js does not import this file: I26)
/** Dessin demandé abandonné (démontage) : l'ordonnanceur revient au repos. */
export function cancelDraw() {
  if (sched.raf) cancelAnimationFrame(sched.raf);
  clearTimeout(sched.rest);
  Object.assign(sched, {
    state: 'rest',
    raf: 0,
    kind: null,
    rest: 0,
    lightOn: false
  });
}
/** La carte bouge (événement « move » de MapLibre) : au premier mouvement d'un geste, l'image du dernier dessin complet est copiée
 *  et le dessin léger permis s'il y a de quoi ; au prochain tour d'animation, un dessin léger s'il est dû, sinon la copie suit ; le
 *  dessin complet attend le repos. Sans dessin complet encore (fond uni, premier dessin), le dessin complet tout de suite. */
export function moving() {
  S?.liveMove?.(); // SOG-0753 : le repère vivant suit la carte (live_view.js)
  clearTimeout(sched.rest);
  sched.rest = setTimeout(settle, REST_MS);
  if (!S?.map || !S.frame?.ok) return tick('full');
  if (sched.state !== 'move') {
    sched.state = 'move';
    copyFrame();
    // a chart laid: the copies of the last full image carry the gesture (the base's, the pilot's) and the chart is painted again at each image — the light
    // drawing paints one canvas, it would put the airspaces over the chart
    sched.lightOn = !!S.lightSrc && !laidOn();
  }
  tick('move');
}
/** Le calque vidé : plus de route, donc plus de tracé, de listes de toucher ni de dessin léger à reprendre (le geste suivant ne ressuscite pas l'ancien). */
function blank() {
  const c = S.canvas,
    g = c.getContext('2d');
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.clearRect(0, 0, c.width, c.height);
  splitOff();
  S.lightSrc = null;
  S.lightPaths = null;
  S.frame = null;
  for (const k of ['awHits', 'zoneHits', 'adHits', 'navHits', 'vrpHits', 'altHits', 'windHits', 'vfrHits', 'atcHits', 'pelHits',
      'scoopHits'
    ]) S[k] = [];
}
/** Sans vol, la carte du terrain habituel (l'ergonome, 24 déc. 2026) : le calque vidé, le fond uni s'il n'y a pas de tuiles, et ce SEUL terrain, dessiné par
 *  le noyau comme tout terrain gardé (son symbole, son nom) et prenable (sa fiche) ; aucune donnée de la base n'est lue pour lui. */
function homeDraw() {
  blank();
  mapSize();
  const {
    W,
    H,
    dpr,
    mx,
    my,
    CW,
    CH
  } = sizeCanvas(), {
      toC,
      raw: toRaw,
      shown
    } = view(W, H), raw = S.canvas.getContext('2d'), t = S.theme, ctx = MapsRender.themed(raw, t),
    zReal = MapsRender.zoomOf(W / Math.max(1e-6, shown.e - shown.w));
  raw.setTransform(dpr, 0, 0, dpr, 0, 0);
  if ((S.plain || S.blank) && !window.MAPS_OUTLINES) loadOutlines();
  if (!S.map || S.blank) drawPlain(ctx, shiftTo(toRaw, mx, my), CW, CH, {
    sea: t.page,
    land: t.bg,
    border: t.grid
  });
  const got0 = MapsRender.draw(ctx, {
    toC: shiftTo(toC, mx, my),
    W: CW,
    H: CH,
    view: {
      W,
      H
    },
    frame: frameRef(W, H),
    bbox: widen(shown, mx / W, my / H),
    profile: S.profile,
    data: {},
    theme: t,
    level,
    detail: detailShift(),
    runwayZoom: S.runwayZoom,
    adName: zReal >= S.runwayZoom ? a => adTitle(a, a.icao) : null,
    kept: keptAds([], null)
  }) || {};
  S.adHits = (got0.aerodromes || []).map(o => moved(o, mx, my));
  S.toC = toC;
  markFrame(W, H, mx, my);
}
/** Le dessin léger (light.js) à la vue de la carte, gardé comme image à recopier jusqu'au suivant ; les chemins refaits seulement
 *  quand les listes du dernier dessin complet ont changé (mesure à part : maps:light:paths). */
function light() {
  if (!sameSrc(S.lightPaths?.src, S.lightSrc)) {
    performance.mark('maps:light:paths:start');
    S.lightPaths = lightPaths(S.lightSrc);
    performance.measure('maps:light:paths', 'maps:light:paths:start');
  }
  performance.mark('maps:light:start');
  const t0 = performance.now(),
    {
      W,
      H,
      dpr,
      mx,
      my,
      CW,
      CH
    } = sizeCanvas(),
    c = S.canvas,
    g = c.getContext('2d');
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.clearRect(0, 0, c.width, c.height);
  // tout le canvas, débordement compris : la projection de la vue décalée de (mx, my)
  drawLight(g, S.lightPaths, {
    project: ll => {
      const q = S.map.project(ll);
      return {
        x: q.x + mx,
        y: q.y + my
      };
    },
    zoom: S.map.getZoom(),
    W: CW,
    H: CH,
    dpr,
    pal: MapsRender.palette(!!S.theme.dark),
    paper: S.theme.bg
  });
  groundLight(g, ll => { // les traits du sol seuls (§ 10.40, D68)
    const q = S.map.project(ll);
    return {
      x: q.x + mx,
      y: q.y + my
    };
  }, S.map.getZoom(), dpr);
  markFrame(W, H, mx, my);
  copyFrame();
  sched.lastLight = performance.now();
  performance.measure('maps:light', 'maps:light:start');
  if (sched.lastLight - t0 > LIGHT_MAX_MS) sched.lightOn = false; // trop lourd sur cette base : la copie seule pour le reste du geste
}
/** Repos (fin du geste, ou REST_MS sans mouvement) : retour à rest et le dessin complet, les demandes faites pendant le geste
 *  comprises. */
export function settle() {
  clearTimeout(sched.rest);
  if (!S) return;
  sched.state = 'rest';
  tick('full');
}
/** Recopie la dernière image complète là où ses deux coins géographiques sont maintenant (pan et zoom ; une rotation de la carte
 *  n'existe pas ici). */
function follow() {
  const F = S.frame,
    a = S.map.project(F.g0),
    b = S.map.project(F.g1),
    c = S.canvas,
    g = c.getContext('2d'),
    dpr = c.width / Math.max(1, F.W);
  performance.mark('maps:follow:start');
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.clearRect(0, 0, c.width, c.height);
  g.drawImage(F.bmp, (a.x + (F.mx || 0)) * dpr, (a.y + (F.my || 0)) * dpr, (b.x - a.x) * dpr, (b.y - a.y) * dpr);
  // a chart laid: the base's image follows the same way, the chart is painted at the view of now (laid_split.js)
  if (F.bmpU && laidOn()) {
    const u = S.under.getContext('2d');
    u.setTransform(1, 0, 0, 1, 0, 0);
    u.clearRect(0, 0, S.under.width, S.under.height);
    u.drawImage(F.bmpU, (a.x + (F.mx || 0)) * dpr, (a.y + (F.my || 0)) * dpr, (b.x - a.x) * dpr, (b.y - a.y) * dpr);
    paintChart(F.mx || 0, F.my || 0, dpr, layOpacity());
  }
  performance.measure('maps:follow', 'maps:follow:start');
}
/** Note les deux coins géographiques de l'image qui vient d'être dessinée (le haut gauche et le bas droit de la carte) : deux
 *  unproject, rien n'est copié (l'image l'est au premier mouvement d'un geste, copyFrame). */
function markFrame(W, H, mx = 0, my = 0) {
  if (!S.map) return;
  const F = S.frame ||= {},
    p0 = S.map.unproject([-mx, -my]),
    p1 = S.map.unproject([W + mx, H + my]);
  F.g0 = [p0.lng, p0.lat];
  F.g1 = [p1.lng, p1.lat];
  F.W = W + 2 * mx; // la largeur CSS du canvas (débordement compris)
  F.mx = mx;
  F.my = my;
  F.ok = true;
}
/** Copie l'image de la carte (celle des coins notés par markFrame) pour qu'elle suive le geste. */
function copyFrame() {
  const F = S.frame,
    c = S.canvas;
  if (!F) return;
  const bmp = F.bmp ||= document.createElement('canvas');
  if (bmp.width !== c.width || bmp.height !== c.height) {
    bmp.width = c.width;
    bmp.height = c.height;
  }
  const g = bmp.getContext('2d');
  g.clearRect(0, 0, c.width, c.height);
  g.drawImage(c, 0, 0);
  // a chart laid: the base's canvas copied too (follow)
  if (!laidOn() || !S.under?.width) return void(F.bmpU = null);
  const u = F.bmpU ||= document.createElement('canvas');
  if (u.width !== c.width || u.height !== c.height) {
    u.width = c.width;
    u.height = c.height;
  }
  const h = u.getContext('2d');
  h.clearRect(0, 0, u.width, u.height);
  h.drawImage(S.under, 0, 0);
}

/** Le repère du lieu choisi dans la loupe : une goutte rouge à son bord blanc, la pointe sur le lieu. */
function drawFindPin(ctx, toC) {
  const p = toC(S.find.pin.lat, S.find.pin.lon);
  if (!p || !Number.isFinite(p.x)) return;
  ctx.save();
  ctx.translate(p.x, p.y);
  ctx.beginPath();
  ctx.moveTo(0, 0);
  ctx.bezierCurveTo(-4, -9, -11, -13, -11, -21);
  ctx.arc(0, -21, 11, Math.PI, 0);
  ctx.bezierCurveTo(11, -13, 4, -9, 0, 0);
  ctx.closePath();
  ctx.fillStyle = '#d6173f';
  ctx.strokeStyle = '#fff';
  ctx.lineWidth = 2;
  ctx.fill();
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(0, -21, 4, 0, Math.PI * 2);
  ctx.fillStyle = '#fff';
  ctx.fill();
  ctx.restore();
}

// ---------------------------------------------------------------- terrains gardés
/** Les terrains GARDÉS (l'ergonome, 16 déc. 2026 : « un calque éteint ne cache jamais un terrain que le pilote a choisi ») : le départ et l'arrivée du vol, son
 *  dégagement, le terrain épinglé (sa feuille ouverte, une recherche comprise) et celui d'une consultation ouverte — dessinés et prenables quels que soient leur
 *  genre (une hélistation du SIA, « LF128 ») et l'état des calques. Leur fiche est demandée une fois à aerodb (S.adRecs) ; sans elle, la position connue (le point
 *  de la route, la feuille). Rend [{ icao | id, lat, lon, name, … }]. */
function keptAds(route, altn) {
  const codes = new Map(),
    add = (k, p) => {
      k = String(k || '').trim().toUpperCase();
      if (!isCode(k) || codes.has(k)) return;
      codes.set(k, p && Number.isFinite(+p.lat) && Number.isFinite(+p.lon) ? {
        icao: k,
        lat: +p.lat,
        lon: +p.lon,
        name: p.name || ''
      } : null);
    };
  if (route.length) {
    add(route[0].id, route[0]);
    add(route.at(-1).id, route.at(-1));
  }
  if (altn) add(altn.id, altn);
  if (!route.length && S.home) add(S.home.icao, S.home); // sans vol, le terrain habituel (homeDraw)
  if (S.vfrPin) add(S.vfrPin, S.vfrCard);
  for (const k of S.vfrKept || []) add(k, null); // les terrains touchés de l'écran restent dessinés (vfr.js vfrShown)
  if (S.consult?.icao) add(S.consult.icao, null);
  // les terrains du milieu de la route : leur fiche aussi (pas dessinés pour autant), pour dire « fermé » sur leur ligne (nature.js)
  wantAdRecs([...codes.keys(), ...route.slice(1, -1).map(p => String(p.id || '').trim().toUpperCase()).filter(isCode)]);
  // un terrain fermé gardé (sa fiche ouverte, le vol qui le nomme) : son étiquette porte le mot, « XXFE fermé » (l'ergonome, 24 déc. 2026 ; nature.js)
  return [...codes].map(([k, f]) => (a => a && closedText(k) ? {
    ...a,
    label: `${k} ${closedText(k)}`
  } : a)(S.adRecs?.get(k) || f)).filter(Boolean);
}
/** Les fiches des terrains gardés : une demande à aerodb par code (S.adRecs : undefined demandée, null introuvable), le dessin refait à l'arrivée. */
function wantAdRecs(codes) {
  const A = S?.ctx?.aerodb;
  if (!A?.aerodromes) return;
  const M = S.adRecs ||= new Map(),
    ask = codes.filter(k => !M.has(k));
  if (!ask.length) return;
  for (const k of ask) M.set(k, undefined);
  Promise.all(ask.map(k => Promise.resolve().then(() => A.aerodromes({
    icao: k
  })).then(r => [k, (Array.isArray(r) ? r : []).find(a => MapsRender.adCode(a) === k && Number.isFinite(+a.lat)) || null], () => [k,
    null
  ]))).then(got => {
    if (!S || S.adRecs !== M) return;
    for (const [k, a] of got) M.set(k, a);
    if (!got.some(([, a]) => a)) return;
    schedule();
    header(); // le titre de la feuille nomme les terrains du vol (« fermé », nature.js)
    if (S.dpanel === 'nav' && S.dkey === 'nav') S.navRedraw?.(); // le plan ouvert : la ligne d'un terrain fermé
  });
}

// ---------------------------------------------------------------- fond uni : contours des pays
let outlinesP = null;
/** Contours des pays du fond uni (aerodb.zoneOutlines() du cadre), chargés au premier dessin sans tuiles ; la carte est redessinée
 *  quand ils arrivent (mer seule en attendant). */
const loadOutlines = () => outlinesP ||= baseOutlines(S.ctx.aerodb).then(() => S && schedule(), () => {
  outlinesP = null; // hors ligne sans copie : redemandé au dessin suivant
});

// ---------------------------------------------------------------- projection et taille
/** Débordement du dessin de chaque côté de la vue, en part de sa largeur et de sa hauteur : 0 depuis le 6 novembre 2026 (la règle de coût prime sur
 *  un confort non demandé : à 5 % le dessin au repos coûtait environ 1 ms de plus, à 10 % 2 à 5 ms, SPEC § 5). Le mécanisme reste (le canvas de la vue plus OVER de
 *  chaque côté, les étiquettes dans la vue seulement) : une valeur de .05 rend le déplacement sans « mur » vide (retour de l'utilisateur du 1/11). */
const OVER = 0;
/** Taille du canvas de surcouche (pixels de l'écran) : la vue W × H et son débordement mx, my de chaque côté → { W, H, dpr, mx, my, CW,
 *  CH } ; le canvas a CW × CH (W + 2 mx, H + 2 my) et commence à (−mx, −my) de la vue (le cadre le rogne). Il a la taille de son
 *  bitmap, jamais « 100 % » du cadre : pendant qu'un doigt tient la feuille, le cadre change de taille sans redessin et un bitmap
 *  étiré déformerait la route. */
function sizeCanvas() {
  const c = S.canvas,
    r = S.box.getBoundingClientRect(),
    W = Math.max(1, Math.round(r.width)),
    H = Math.max(1, Math.round(r.height)),
    mx = Math.round(W * OVER),
    my = Math.round(H * OVER),
    CW = W + 2 * mx,
    CH = H + 2 * my,
    dpr = canvasDpr(CW, CH); // bornée par la surface (SOG-0067)
  if (c.width !== Math.round(CW * dpr) || c.height !== Math.round(CH * dpr)) {
    c.width = Math.round(CW * dpr);
    c.height = Math.round(CH * dpr);
  }
  for (const [k, v] of [
      ['width', `${CW}px`],
      ['height', `${CH}px`],
      ['left', `${-mx}px`],
      ['top', `${-my}px`]
    ])
    if (c.style[k] !== v) c.style[k] = v;
  return {
    W,
    H,
    dpr,
    mx,
    my,
    CW,
    CH
  };
}
/** Le débordement (mx, my) ajouté à une projection de la vue : la projection du canvas. */
const shiftTo = (f, mx, my) => (lat, lon) => {
  const p = f(lat, lon);
  return {
    x: p.x + mx,
    y: p.y + my
  };
};
/** Rectangle ou point du canvas ramené à la vue (−mx, −my), ou l'inverse (k = −1) : x, y, x0, x1, y0, y1 quand ils y sont. */
const moved = (o, mx, my, k = 1) => {
  if (!o || typeof o !== 'object') return o;
  const out = {
    ...o
  };
  for (const a of ['x', 'x0', 'x1'])
    if (Number.isFinite(out[a])) out[a] -= k * mx;
  for (const a of ['y', 'y0', 'y1'])
    if (Number.isFinite(out[a])) out[a] -= k * my;
  return out;
};
/** Le placeur de la passe vu en coordonnées de la vue (les dessins de l'écran : procédures, choix, pistes) : leurs demandes
 *  décalées dans le canvas, les places rendues ramenées à la vue. */
const viewPlacer = (pl, mx, my) => !pl || !(mx || my) ? pl : {
  ask: req => {
    const got = pl.ask({
      ...req,
      boxes: (req.boxes || []).map(r => moved(r, mx, my, -1)),
      // its places kept for the route, in the canvas as its boxes
      around: req.around && req.around.map(r => r && moved(r, mx, my, -1)),
      paint: req.paint && (r => req.paint(moved(r, mx, my)))
    });
    return got && moved(got, mx, my);
  },
  add: (r, rank) => pl.add(moved(r, mx, my, -1), rank),
  band: b => pl.band?.({
    hits: r => b.hits(moved(r, mx, my)) // the box of the pass brought back to the view, where the band was measured
  }),
  free: r => pl.free(moved(r, mx, my, -1)),
  take: r => pl.take(moved(r, mx, my, -1))
};
/** Les boutons qui flottent sur la Carte (la colonne de la couche de superposition du cadre, les contrôles de la bibliothèque de carte), en px de la vue (la boîte de
 *  la Carte), élargis de CTL_AIR : réservés dans la passe avant toute étiquette (l'ergonome, 20 déc. 2026, K2116 : « arrivée » à moitié sous le bouton plein écran).
 *  Lus du DOM à chaque dessin complet : la colonne suit la feuille et le plein écran. */
const CTL_AIR = 3;
/** Un trait de tracé VFR qui finit à moins de LANDS_PX (px) d'un seuil y arrive : il ne chasse pas le numéro de cette piste (numPlaces, w.avoid). */
const LANDS_PX = 6;

/** The boxes of the runway numbers written by this drawing (px of the view; paint_aids.js paintRunways w.numAt). */
const numberBoxes = rwys => rwys.flatMap(w => w.numAt ? [{
  x0: w.numAt.nx - w.numAt.bw / 2,
  y0: w.numAt.ny - 8,
  x1: w.numAt.nx + w.numAt.bw / 2,
  y1: w.numAt.ny + 8
}] : []);

function controlBoxes() {
  const m = S.mapEl?.getBoundingClientRect();
  if (!m || !(m.width > 0)) return [];
  return [...document.querySelectorAll('.f-overlay:not([hidden]) .f-ov-btn'), ...S.mapEl.querySelectorAll('.maplibregl-ctrl')]
    .map(e => e.getBoundingClientRect())
    .filter(r => r.width > 0 && r.height > 0 && r.right > m.left && r.left < m.right && r.bottom > m.top && r.top < m.bottom)
    .map(r => ({
      x0: r.left - m.left - CTL_AIR,
      y0: r.top - m.top - CTL_AIR,
      x1: r.right - m.left + CTL_AIR,
      y1: r.bottom - m.top + CTL_AIR
    }));
}
/** Emprise d'une vue élargie de sa part de débordement de chaque côté (le canvas). */
const widen = (b, fx, fy) => ({
  w: b.w - (b.e - b.w) * fx,
  e: b.e + (b.e - b.w) * fx,
  s: Math.max(-85, b.s - (b.n - b.s) * fy),
  n: Math.min(85, b.n + (b.n - b.s) * fy)
});
/** Étendue en longitude de la route déroulée (points et dégagement) : { w, e } ; null sans route. Gardée tant que les points
 *  ne changent pas. */
function routeSpan() {
  const r = S.route;
  if (!r?.points?.length) return null;
  if (r.span?.of !== r.points || r.span.altn !== r.altn || r.span.path !== r.path) {
    // les points des procédures choisies comptent aussi : une SID peut sortir de la route d'un degré ou deux
    const lons = [...r.points, ...(r.altn ? [r.altn] : []), ...(r.path || []).filter(p => p.lon != null && Number.isFinite(+p.lon))].map(
      p => +p.lon);
    r.span = {
      of: r.points,
      altn: r.altn,
      path: r.path,
      w: Math.min(...lons),
      e: Math.max(...lons)
    };
  }
  return r.span;
}
/** Projection ramenée à la copie du monde de la vue (centre c) : une longitude d'aerodb va à la copie la plus proche du centre,
 *  la route (déroulée) est décalée d'un même nombre de tours, jamais coupée en deux (SPEC § 6.9). raw : la projection brute. */
function wrapTo(raw, c) {
  const sp = routeSpan(),
    ro = sp ? 360 * Math.round((c - (sp.w + sp.e) / 2) / 360) : 0;
  return (lat, lon) => raw(lat, sp && lon >= sp.w && lon <= sp.e ? lon + ro : nearLon(lon, c));
}
/** Vue courante : { toC (projection de la vue), raw (projection brute : le fond uni dessine ses copies), shown (emprise
 *  affichée, continue autour du centre ; fond uni : Mercator sur l'emprise de la route) }. */
function view(W, H) {
  if (S.map) {
    const bb = S.map.getBounds(),
      raw = (lat, lon) => S.map.project([lon, lat]);
    return {
      toC: wrapTo(raw, S.map.getCenter().lng),
      raw,
      shown: {
        w: bb.getWest(),
        e: bb.getEast(),
        s: bb.getSouth(),
        n: bb.getNorth()
      }
    };
  }
  const v = plainView(S.fit, W, H, 12);
  return {
    ...v,
    raw: v.toC,
    toC: wrapTo(v.toC, (S.fit.w + S.fit.e) / 2)
  };
}
/** La route orthodromique (SOG-0145) : le grand cercle du départ à l'arrivée, dès que les deux terrains sont connus (les extrémités de la
 *  route, de ces codes), en points de la vue ; S.gc garde de quoi la montrer à l'infobulle (la longueur, les extrémités). Rien sur une
 *  carte de mission ni pendant le choix sur la carte. */
function gcScreen(mission, pick, toC) {
  S.gc = null;
  const r = S.route?.flight?.route,
    pts = S.route?.points || [],
    a = pts[0],
    b = pts.at(-1);
  if (mission || pick || pts.length < 2 || !r?.dep || !r?.arr || String(a.id || '').toUpperCase() !== String(r.dep).toUpperCase() ||
    String(b.id || '').toUpperCase() !== String(r.arr).toUpperCase()) return null;
  const g = greatCircle(a, b);
  if (!g) return null;
  const q = thinPx(g.pts.map(p => toC(p.lat, p.lon)));
  S.gc = {
    dep: r.dep,
    arr: r.arr,
    nm: g.nm,
    q
  };
  return q;
}
/** Projection courante pour un geste (toucher, survol), sans repasser par draw(). */
export function projNow() {
  return S.map ? wrapTo((lat, lon) => S.map.project([lon, lat]), S.map.getCenter().lng) : S.toC;
}
/** Part du bas du cadre de la carte que la feuille recouvre (px) : le sommet de la feuille contre le bas du cadre quand elle
 *  s'étend sur toute sa largeur (portrait) ; 0 quand la carte est au-dessus d'elle ou à côté (colonne paysage). */
export function sheetOverlap() {
  const p = S?.dataEl,
    m = S?.mapEl;
  if (!p || !m || p.hidden) return 0;
  const a = p.getBoundingClientRect(),
    b = m.getBoundingClientRect();
  if (!(a.width && b.width) || a.left > b.left + 1 || a.right < b.right - 1) return 0;
  return Math.min(b.height, Math.max(0, b.bottom - a.top));
}
/** Fond MapLibre ramené à la taille du cadre s'il ne l'a plus (resize seulement dans ce cas, reconnu par isOwnResize), et
 *  marge du bas pour ses contrôles (au-dessus de la feuille) ; jamais pendant qu'un doigt tient la feuille (rien n'a changé
 *  de taille). Appelé à onSettle, au chargement et au changement de style, au retour de la page et à chaque dessin. */
export function mapSize() {
  const map = S?.map || S?.mapNew,
    r = baseSize(map, S?.mapEl);
  if (map) setBottomInset(map, sheetOverlap());
  return r;
}
/** Couleur de fond du style de la carte, posée sur son cadre (--mp-base) : la bande que le cadre montre quand la feuille
 *  descend, avant le redessin, est de la couleur de la carte. Écrite seulement si elle change. */
export function mapBase(map) {
  const bg = map.getStyle?.()?.layers?.find(l => l.type === 'background')?.paint?.['background-color'],
    v = typeof bg === 'string' ? bg : '';
  if (S.box.style.getPropertyValue('--mp-base') === v) return;
  if (v) S.box.style.setProperty('--mp-base', v);
  else S.box.style.removeProperty('--mp-base');
}

// ---------------------------------------------------------------- fond MapLibre : relief et noms de lieux
/** Tuiles d'altitude Terrarium (hôte de meta.net). */
const DEM = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png';
/** Le point de la route surligné (S.hlPoint, l'identifiant) et ses deux tronçons : un trait large et clair sous la route, un anneau autour du point. */
function drawPointHl(ctx, toC) {
  const pts = S.route.points || [],
    i = pts.findIndex(p => String(p.id || '').toUpperCase() === S.hlPoint);
  if (i < 0) return drawAidHl(ctx, toC);
  const at = p => toC(+p.lat, nearLon(+p.lon, +pts[0].lon)),
    q = at(pts[i]);
  ctx.save();
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  ctx.strokeStyle = S.theme.accent;
  ctx.globalAlpha = .35;
  ctx.lineWidth = 9;
  ctx.beginPath();
  if (i > 0) {
    const a = at(pts[i - 1]);
    ctx.moveTo(a.x, a.y);
    ctx.lineTo(q.x, q.y);
  } else ctx.moveTo(q.x, q.y);
  if (i < pts.length - 1) {
    const b = at(pts[i + 1]);
    ctx.lineTo(b.x, b.y);
  }
  ctx.stroke();
  ctx.globalAlpha = 1;
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.arc(q.x, q.y, 11, 0, Math.PI * 2);
  ctx.stroke();
  ctx.restore();
}
/** SOG-0843 L1 : une aide radio du suivi, survolée ou touchée, qui n'est pas un point de la route (S.hlAt, posé par follow.js) : un anneau ambré autour
 *  d'elle et son indicatif (la maquette validée) ; rien quand la mise en évidence est passée à un autre point. */
function drawAidHl(ctx, toC) {
  const a = S.hlAt;
  if (!a || a.id !== S.hlPoint || !Number.isFinite(a.lat) || !Number.isFinite(a.lon)) return;
  const q = toC(a.lat, nearLon(a.lon, Number.isFinite(+S.route.points?.[0]?.lon) ? +S.route.points[0].lon : a.lon));
  if (!q || !Number.isFinite(q.x) || !Number.isFinite(q.y)) return;
  ctx.save();
  ctx.strokeStyle = '#e8a100';
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.arc(q.x, q.y, 16, 0, Math.PI * 2);
  ctx.stroke();
  ctx.font = '700 15px system-ui, sans-serif';
  ctx.lineJoin = 'round';
  ctx.lineWidth = 4;
  ctx.strokeStyle = S.theme.dark ? '#111' : '#fff';
  ctx.strokeText(a.id, q.x + 21, q.y + 5);
  ctx.fillStyle = S.theme.dark ? '#ffcf5c' : '#7a4f00';
  ctx.fillText(a.id, q.x + 21, q.y + 5);
  ctx.restore();
}
/** Relief ombré (mode Topo, profil hillshade) : couche hillshade posée sous les libellés du fond, retirée hors du mode ; rien
 *  tant que le style n'est pas prêt (posée au chargement du style). */
export function relief() {
  const m = S?.map;
  if (!m) return;
  try {
    // pas isStyleLoaded() : faux tant que les sources du style se chargent, donc au « style.load » d'un setStyle (SOG-0171 rouvert : le relief ne venait pas
    // après un changement de vue) ; un style qui n'est pas encore posé refuse (getLayer, addSource) et la pose est reprise à son chargement
    const want = !!S.profile
      ?.hillshade, // la case « Relief ombré » (SOG-0300 T4) ; le fond de repli de la vue topographique la reprend (layerDefaults)
      has = !!m.getLayer('mp-hillshade');
    if (want === has) return;
    if (!want) return m.removeLayer('mp-hillshade');
    if (!m.getSource('mp-dem')) m.addSource('mp-dem', {
      type: 'raster-dem',
      tiles: [DEM],
      tileSize: 256,
      encoding: 'terrarium',
      maxzoom: 12
    });
    m.addLayer({
      id: 'mp-hillshade',
      type: 'hillshade',
      source: 'mp-dem',
      paint: {
        'hillshade-exaggeration': .45
      }
    }, m.getStyle().layers.find(l => l.type === 'symbol')?.id);
  } catch {
    /* style sans place pour la couche : fond sans relief */
  }
}
/** Noms de lieux du fond (couches de symboles dont la source-layer est « place » ou « place_labels ») masqués quand nos villes
 *  sont dessinées, rendus sinon (SPEC § 5) ; seules les couches visibles dans le style sont touchées, au changement
 *  seulement ; la liste est relevée de nouveau à chaque style chargé (placeIds remis à null). */
export function baseNames(off) {
  const m = S?.map;
  if (!S || off == null) return;
  S.placeWant = off;
  if (!m || S.placeOff === off) return;
  try {
    S.placeIds ||= (m.getStyle()?.layers || []).filter(l => l.type === 'symbol' && /^place(_labels)?$/.test(l['source-layer'] || '') &&
      l.layout?.visibility !== 'none').map(l => l.id);
    for (const id of S.placeIds)
      if (m.getLayer(id)) m.setLayoutProperty(id, 'visibility', off ? 'none' : 'visible');
    S.placeOff = off;
  } catch {
    S.placeIds = null; // style pas encore chargé : réglé au chargement (style.load)
  }
}

// ---------------------------------------------------------------- dessin
/** Dégagement : tireté gris de l'arrivée au terrain (sous la surcouche), puis rond gris et code (par-dessus). */
function drawAltn(ctx, toC, altn, on, named = true) {
  const route = S.route.points,
    a = toC(route[route.length - 1].lat, route[route.length - 1].lon),
    b = toC(altn.lat, altn.lon);
  ctx.save();
  ctx.strokeStyle = MapsRender.palette(!!S.theme.dark).altn;
  ctx.lineWidth = 2;
  if (!on) {
    ctx.setLineDash([6, 5]);
    ctx.beginPath();
    ctx.moveTo(a.x, a.y);
    ctx.lineTo(b.x, b.y);
    ctx.stroke();
    return ctx.restore();
  }
  ctx.beginPath();
  ctx.arc(b.x, b.y, 5, 0, Math.PI * 2);
  ctx.fillStyle = S.theme.bg;
  ctx.fill();
  ctx.stroke();
  // le code, sauf si la carte dessine ce terrain : son nom y est déjà, la seule boîte du point (SPEC § 3)
  if (!named) return ctx.restore();
  ctx.font = '700 12px Arial,sans-serif';
  ctx.textBaseline = 'middle';
  ctx.lineJoin = 'round';
  ctx.strokeStyle = S.theme.bg;
  ctx.lineWidth = 3;
  ctx.strokeText(altn.id, b.x + 8, b.y);
  ctx.fillStyle = MapsRender.palette(!!S.theme.dark).altnText;
  ctx.fillText(altn.id, b.x + 8, b.y);
  ctx.restore();
}
/** Redessine la surcouche (et le fond uni sans tuiles) ; données relues si la vue sort de celles chargées. */
function draw() {
  if (S?.canvas && !S.route.points.length)
    // plus de route (« Nouveau vol ») : la carte se vide à l'instant, rien de l'ancien tracé ne reste (SOG-0194) ; seul le terrain habituel reste, sans vol
    return S.home && S.homeBox && !onMission() ? homeDraw() : blank();
  if (!S?.canvas || !S.fit) return;
  if (!S.map && S.tilesWait) return; // le fond se charge : pas d'image d'un autre cadrage avant la sienne (SPEC § 5)
  performance.mark('maps:draw:start');
  clearTimeout(sched.rest); // ce dessin complet tient lieu de celui du repos (un nouveau mouvement le redemande)
  mapSize();
  const {
    W,
    H,
    dpr,
    mx,
    my,
    CW,
    CH
  } = sizeCanvas(), {
      toC,
      raw: toRaw,
      shown
    } = view(W, H), raw = S.canvas.getContext('2d'), t = S.theme,
    // a chart laid: the base's canvas, the chart's, the pilot's, and the one context that paints the first and the last (laid_split.js)
    sp = splitFor(mx, my, dpr),
    ctx = MapsRender.themed(sp ? sp.sw : raw, t), mission = onMission(), L = layersNow(),
    // le canvas déborde de la vue (OVER de chaque côté) : le noyau dessine en coordonnées du canvas (toCs, CW × CH, wide) ; ce que
    // l'écran dessine lui-même (procédures, choix, pistes, TOC / TOD, vents, position) reste en coordonnées de la vue, le contexte
    // décalé (inView), comme les listes de toucher
    toCs = shiftTo(toC, mx, my),
    wide = widen(shown, mx / W, my / H),
    raws = sp ? [raw, sp.base] : [raw],
    inView = () => raws.forEach(r => r.setTransform(dpr, 0, 0, dpr, dpr * mx, dpr * my)),
    onCanvas = () => raws.forEach(r => r.setTransform(dpr, 0, 0, dpr, 0, 0)),
    // painted on both canvases, clipped by the frame of the chart (the base's inside, the pilot's outside); without a chart, as is
    tee = fn => sp ? sp.tee(fn, sp.quad) : fn(),
    screen = fn => fn && ((c, pl) => {
      c.save();
      c.translate(mx, my);
      try {
        return fn(c, viewPlacer(pl, mx, my));
      } finally {
        c.restore();
      }
    });
  onCanvas();
  raw.clearRect(0, 0, CW, CH);
  sp?.to('base'); // the plain background, under the chart
  if ((S.plain || S.blank) && !window.MAPS_OUTLINES) loadOutlines(); // fond uni confirmé (pas de tuiles) : pas pendant leur chargement
  if (!S.map || S.blank) drawPlain(ctx, shiftTo(toRaw, mx, my), CW, CH, {
    sea: t.page,
    land: t.bg,
    border: t.grid
  });
  inView();
  // la route que le chemin garde (une STAR raccordée sur un de ses points court-circuite les suivants)
  const route = mission ? S.route.points : keptRoute(S.route.points),
    altn = mission || L.altn ? S.route.altn : null;
  sp?.to('over'); // the alternate of the flight: over the chart
  if (altn) drawAltn(ctx, toC, altn, false);
  // zoom réel, décalé par le curseur de Complexité, corrigé par la taille du cadre : le zoom effectif comparé aux seuils (§ 6.6)
  const pxDeg = W / Math.max(1e-6, shown.e - shown.w),
    zReal = MapsRender.zoomOf(pxDeg),
    FR = frameRef(W, H),
    zv = MapsRender.effectiveZoom(zReal + MapsRender.detailZoom(detailShift()), FR.W, FR.H),
    zoomOn = k => MapsRender.visibleAt(S.profile, k, zv),
    // procédures choisies (SID, STAR, approche) : mise en page à l'écran ; leurs libellés se réservent dans le placeur de la
    // carte, après ceux de la route
    // mode « choisir sur la carte » (V3 § 10.23) : les procédures du terrain à choisir, tracées par choose.js à la place de celles du vol,
    // sur les couches de la Carte éteintes ; null hors du mode
    pick = mission ? null : chooseLayout(ctx, toC, W, H),
    procs = mission || pick ? null : procLayout(ctx, toC, pxDeg, zoomOn),
    rwys = mission || pick ? [] : runwayArrows(toC, zReal), // vecteurs de seuil au-dessus du réglage de la compagnie (runwayZoom)
    // vue VFR : pas de vecteur de seuil pour une piste dont la main du tour de piste est connue (sa flèche de main le dit), son numéro reste
    handRw = rwys.length ? vfrHandRunways(toC) : null,
    // couche « Procédures » : le niveau de couverture des terrains visibles (null : couche cachée ou absente)
    cov = mission || pick ? null : covSync(),
    // couche « sol » (§ 10.40) : voies, postes et attentes du départ et de l'arrivée, de près ; les pistes surlignées sont celles déjà tracées
    gnd = mission || pick ? groundBtnHide() : groundLayout(toC, zReal, W, H),
    // la procédure consultée d'un terrain où rien ne s'écrit dans le vol (consult.js) : sur les procédures du vol, hors de tout calcul
    cs = mission || pick ? null : consultLayout(toC);
  consultChip();

  // C (the ergonomist, 20 Dec 2026): the zooms of THIS drawing that the VFR layer obeys (state.js vfrNear, vfrVrpZoom) — the runway numbers' threshold of
  // the company (runwayArrows: the real zoom of the view) and the reporting points' threshold of the profile (the effective zoom, as every element)
  S.vfrZoom = mission || pick ? null : {
    near: zReal >= S.runwayZoom,
    vrp: zoomOn('vrp')
  };
  const strokes = new Map();
  for (const w of rwys) {
    w.noVec = !!handRw?.has(`${w.icao}|${w.name}`);
    // les traits des tracés VFR de son terrain : jamais sous son numéro (paint_aids.js numPlaces) — sauf le trait qui ARRIVE à ce seuil (une finale dans l'axe : le
    // numéro reste à sa place, peint par-dessus, l'ergonome, 18 déc. 2026, K2007 « le 23 est à moitié caché » ; il ne se lit pas comme le nom d'un autre tracé)
    if (!strokes.has(w.icao)) strokes.set(w.icao, mission || pick ? [] : vfrStrokes(toC, w.icao));
    const at = p => Math.hypot(p.x - w.a.x, p.y - w.a.y) <= LANDS_PX;
    w.avoid = strokes.get(w.icao).filter(s => !at(s.a) && !at(s.b));
  }
  // la légende ne dit que ce qui est dessiné : les marques de procédures de CE dessin (le groupe « Procédures », sheet_view.js procLegend), réécrite si elles changent
  const lgp = procMarks(procs, rwys, W, H),
    lgk = [...lgp].sort().join();
  if (lgk !== S.lgProcKey) {
    S.lgProc = lgp;
    S.lgProcKey = lgk;
    legendSync();
  }
  S.rwNow =
    rwys; // les vecteurs de seuil de CE dessin (px de la vue) : leur place réservée avant les étiquettes des tracés VFR (circuits.js reserveTraceArrows)
  if (S.tuneEl) got('tune')?.markTune(zReal, zv, (shown.n + shown.s) / 2, W, H);
  // nos villes dessinées à ce zoom : les noms de lieux du fond s'effacent (sinon « Mérignac » en double)
  baseNames(!!S.profile?.cities && !!S.data?.data?.cities?.length && ['citiesBig', 'citiesMid', 'citiesSmall'].some(zoomOn));
  // courbes de niveau (VFR, Topo), de près, sous la surcouche aéronautique : les maîtresses seules d'abord, les intermédiaires 1,5 niveau de zoom plus près
  // (le curseur de Complexité décale ce zoom : peu de complexité, les maîtresses seules) ; sur une carte de mission, la vue qui les veut (VFR topo, ou un profil
  // du studio qui coche les courbes) les allume — l'IFR et le fond seul non (SOG-0184)
  if (!mission && S.profile?.elements?.natTracks)
    natCheck(); // la couche NAT est affichée : sa validité est dite, périmée elle est relue (SOG-0266)
  const ownContours = S.profile?.base !== 'otm-topo' || !!S
    .topoDown; // le fond OpenTopoMap porte ses courbes dans ses tuiles : les nôtres n'y sont pas dessinées (SOG-0300)
  const contoursWanted = !!L.contours &&
    ownContours; // la case « Courbes de niveau » seule décide (SOG-0300 : « sans effet ») ; d'origine cochée dans les vues à densité VFR
  // la case vient d'être cochée mais la vue est trop loin : l'écran le dit une fois (SOG-0300 : « la raison la plus probable est le seuil de zoom ») ; jamais de lui-même pour une case cochée d'origine
  // (il couvrait « Tout remettre » au pied de Couches sur un téléphone : D35)
  sp?.to('base'); // the contours, the pelican sites, the band of the controllers: under the chart (the ergonomist, 21 Dec 2026)
  if (contoursWanted && S.contoursAsked && !mission && !zoomOn('contours')) noteOnce('contoursFar', tt(TX.contoursFar, {
    z: Math.round((S.profile?.elements?.zoom?.contours || [9])[0])
  }), 'warn');
  if (contoursWanted && zoomOn('contours') && window.MapsContours && navigator.onLine !== false) MapsContours.draw(ctx, {
    minor: MapsRender.visibleAt(S.profile, 'contours', zv - 1.5),
    toC,
    bbox: shown,
    pxPerDeg: pxDeg,
    W,
    H,
    unit: S.altUnit,
    onReady: schedule,
    load: S.tileLoad ||= tileLoader(S.ctx)
  });
  // les pélicandromes (la case du groupe « Selon le vol ») : sur la carte d'un vol comme sur celle d'une mission, AVANT la passe du noyau :
  // une couche d'appoint passe sous les objets de la mission (l'ergonome, 08/12 ; D379)
  S.pelHits = !pick && L.pelican && pelAvail() ? drawPelican(ctx, toC, W, H, zoomOn) : [];
  S.scoopHits = !pick && L.scoop && scoopAvail() ? drawScoop(ctx, toC, W, H, zoomOn) : []; // à la même place (SOG-1026)
  // les SIGMET du vol (la case « SIGMET » du même groupe, l'ergonome, 29 déc. 2026) : à la même place, sous la route et les noms des terrains
  S.sigHits = !mission && !pick && L.sigmet ? drawSigmetPlan(ctx, toC) : [];
  // la case « Contrôleurs en ligne » est la couche du veilleur du cadre ; la Carte qui la dessine se déclare (SOG-0381)
  atcSync(mission, L.atc);
  if (!mission && !pick && L.atc) drawAtcBand(ctx,
    toC); // SOG-0381 : la bande des périmètres tenus, sous les objets de la carte (plus légère que la route)
  onCanvas();
  S.trkLab = []; // les places des étiquettes des tracés VFR de CE dessin (vfr.js vfrTags) : rien d'un dessin précédent
  S.acSyms = []; // SOG-1030 (b) : les symboles d'avion de CE dessin et leurs cercles (ac_symbols.js)
  S.acHits = [];
  const typing = !mission && !pick && !!S.draft; // Carburant écrit une route dans son champ (SOG-1029, route_draft.js)
  S.ctlBoxes = controlBoxes(); // les boutons flottants de CE dessin (px de la vue) : leur place réservée avant toute étiquette
  const got0 = MapsRender.draw(ctx, {
    toC: toCs,
    W: CW,
    H: CH,
    keepOut: pl => {
      const v = viewPlacer(pl, mx, my);
      // 'keepOut' : la passe sait que ce sont des boutons, qu'aucune étiquette, même forcée, ne couvre (K2699)
      for (const b of S.ctlBoxes) v.add(b, 'keepOut');
    },
    view: {
      W,
      H
    },
    frame: FR,
    scale: 1,
    bbox: wide,
    profile: S.profile,
    data: S.data?.data || {},
    // choix sur la carte : le terrain du choix porte son code par-dessus le voile (choose.js) ; la route estompée ne le répète pas
    route: withEta(pick ? route.map(p => p.id === S.choose?.icao ? {
      ...p,
      id: '',
      name: ''
    } : p) : route, pxDeg),
    theme: S.theme,
    level,
    detail: detailShift(),
    hideVrp: mission ? null : vfrVrpIds(),
    lines: mission || pick ? null : routeLines(),
    directs: mission || pick ? null : directTrails(S.route),
    // K2937 (the ergonomist, 23 Dec 2026): the other lines drawn on the Map — the alternate's dashed line, the VFR lines — in the canvas's pixels: the code of a
    // minor aerodrome keeps off them (render.js offLines)
    strokes: mission || pick ? null : [...(altn ? [{
      a: toCs(S.route.points.at(-1).lat, S.route.points.at(-1).lon), // from the arrival, as drawAltn draws it
      b: toCs(altn.lat, altn.lon)
    }] : []), ...vfrLines(toCs)],
    cov,
    coverZoom: COVER_ZOOM,
    runwayZoom: S.runwayZoom,
    reserve: pick ? pl => pick.reserve(viewPlacer(pl, mx, my)) : pl => {
      const v = viewPlacer(pl, mx, my);
      procs?.reserve(v);
      siteNames(v); // SOG-1026 : les noms des plans d'eau et des pélicandromes, à leur rang dans la passe
    },
    legs: mission || pick ? null : S.route?.path || null,
    dim: pick ? DIM : 0,
    routeFade: typing ? DRAFT_FADE : 0, // SOG-1029 : la route d'avant estompée derrière celle que Carburant écrit
    natFlight: mission || pick || !S.profile?.elements?.natTracks ? null : natFlightOf(),
    // SOG-0954 (l'ergonome, 18/12) : la route prise d'un calcul sans classeur RAD (Carburant : route.noRad, vrai seulement si vrai — une
    // entrée de data/) porte sa marque à côté d'elle, jusqu'à ce qu'elle soit recalculée
    routeMark: mission || pick || S.route?.flight?.route?.from !== 'engine' || S.route.flight.route.noRad !== true ? '' : tt(TX.rNoRad),
    // « XXFE fermé » sur l'étiquette d'un point de la route (l'ergonome, 24 déc. 2026 ; nature.js)
    closedWord: mission ? null : closedText,
    overRoute: screen(pick ? (c, pl) => pick.paint(c, pl) : procs || gnd || cs ? (c, pl) => {
      // the ground is the base's (under the chart), painted at the level of the route: inside the frame of a chart under it, outside as before
      tee(() => {
        gnd?.paint(c, pl); // la couche sol (§ 10.40) sous les procédures
        if (gnd && rwys.length) repaintRunwayNumbers(c,
          rwys); // SOG-0388 : les numéros de piste au-dessus du sol (surlignage, attentes)
      });
      if (procs) drawProcs(c, procs);
      cs?.paint(c);
    } : null),
    // les pistes (vecteurs de seuil et numéros) dans la couche des terrains, priorité « terrains » de la passe de collision
    // SOG-0957 : la bande de chaque piste dont le numéro, le vecteur ou la flèche de main est dessiné, derrière ce qui est posé (ground.js paintRunwayBands)
    runways: rwys.length ? screen((c, pl) => {
      paintRunwayBands(c, toC, new Set([...rwys.map(w => w.icao), ...[...(handRw || [])].map(k => k.split('|')[0])]), gnd);
      // no label of a track nor box of a beacon on a band (B, 21 Dec 2026; aero_symbols.js pass, offBands): these, and those an aerodrome's own ground paints
      reserveBands(pl, [...(S.rwBands || []), ...runwayStrips(new Set((gnd?.shown || []).map(s => s.it.icao)), toC)]);
      // a threshold vector never on a beacon symbol (the ergonomist, 21 Dec 2026): the symbols just drawn in this layer (drawPoints) — not in the VFR view, where
      // the hand arrows have their own rule and no ILS is drawn
      // the symbols are in the canvas's frame, the vectors in the view's (screen: translated by mx, my)
      const A = window.SiaAero,
        marks = vfrView() || !A?.axisSteps ? [] : A.beaconSymbols().map(r => ({
          x0: r.x0 - mx,
          y0: r.y0 - my,
          x1: r.x1 - mx,
          y1: r.y1 - my
        }));
      slideVectors(c, rwys, marks, A?.axisSteps ? A.axisSteps(0) : [0]);
      // a chart laid: the vector and number of the flight's runway are the flight's, over the chart (the ergonomist, 21 Dec 2026), the others the base's
      if (sp) {
        drawRunways(c, rwys.filter(w => !w.flight), pl);
        sp.to('over');
        drawRunways(c, rwys.filter(w => w.flight), pl);
        sp.to('base');
      } else drawRunways(c, rwys, pl);
    }) : null,
    // l'étiquette « VFR, à vérifier » d'un terrain, demandée à la passe de collision (jamais sur le nom du terrain)
    adTags: mission || pick ? null : screen((c, pl) => vfrTags(c, toC, pl)),
    // D (the ergonomist, 20 Dec 2026): the VFR tracks under the aerodromes, the runways, the beacons and the route; their heads, the hand arrows and the
    // reporting points over the route, before every text (vfr.js drawVfr)
    under: mission || pick ? null : screen(c => drawVfr(c, toC, 'strokes')),
    signs: mission || pick ? null : screen(c => {
      S.rwClear = numberBoxes(
        rwys); // the runway numbers written by THIS pass: a head of a found track recedes before them (trace_paint.js headAt)
      drawVfr(c, toC, 'signs');
    }),
    runwayLabels: rwys.length ? screen((c, pl) => reserveRunways(c, rwys, pl)) : null,
    adName: !mission && !pick && zReal >= S.runwayZoom ? a => adTitle(a, a.icao) : null,
    top: screen(pick ? c => pick.top(c) : procs ? c => drawProcLabels(c, procs) : null),
    // TOC et TOD : leurs noms dans la passe (rang route), glissés le long de la trace ; pas pendant le choix sur la carte
    plan: pick || typing ? null : planMarks(ctx, toCs), // ni TOC ni TOD sur une route estompée (SOG-1029)
    // les terrains de la route et le dégagement : leur nom est la seule boîte de leur point (SPEC § 3)
    onRoute: [...route.map(p => p.id), altn?.id],
    // les terrains gardés : dessinés et prenables quels que soient leur genre et les calques (l'ergonome, 16 déc. 2026)
    kept: mission ? null : keptAds(route, S.route.altn),
    // un terrain fermé (la nature « ferme » d'AeroDB) n'est pas dessiné, sur toute carte (l'ergonome, 23 déc. 2026)
    // ... nor is one the boxes of « Terrains » hide (layers.js adHidden)
    closed: (off => a => S.ctx.aerodb?.natureOf?.(a) === 'ferme' || off(a))(adHidden()),
    hosp: hospCodes(), // une hélistation d'hôpital : la croix, son signe (SOG-1026)
    gc: gcScreen(mission, pick, toC),
    // un vol qui nomme une mission : la vue vol, la mission en surimpression (zones en aplat léger, points à rôle ; SOG-0193 L1)
    aside: !mission && S.missionAside && S.mission ? {
      points: S.missionPts || [],
      zones: S.mission.zones,
      flat: true
    } : null,
    mission: mission && S.mission ? {
      points: S.missionPts || S.mission.points, // avec leur rôle dit dans la langue (missionUi)
      zones: S.mission.zones,
      flat: true // zones en aplat léger (SOG-0137)
    } : null,
    magVarAt: magAtView, // SOG-0928 : la rose des balises VOR tournée de la déclinaison du cadre
    split: sp && {
      to: sp.to,
      tee,
      all: sp.all
    }
  }) || {};
  covFlush(); // les terrains demandés pendant ce dessin partent ensemble ; redessin une fois à l'arrivée du lot
  // ce que le dessin léger d'un geste reprendra (pas sur une carte de mission ni pendant le choix sur la carte) ; la route est le
  // chemin volé (SID, STAR et approche choisies à la place des tronçons de route qu'elles remplacent, SPEC § 5), sinon la route
  S.lightZoom = S.map ? S.map.getZoom() : null; // le zoom de ce dessin complet : ses listes ne valent que près de lui pour le dessin léger
  S.lightSrc = mission || pick || !got0.light ? null : {
    ...got0.light,
    route: S.route.flown?.length > 1 ? S.route.flown : route,
    directs: directTrails(S.route)
  };
  // les listes de toucher ramenées du canvas à la vue
  const back = l => (l || []).map(o => moved(o, mx, my));
  S.awHits = back(got0.airways);
  stat(got0.zoom);
  S.zoneHits = back(got0.zoneLabels);
  // la place des libellés du canevas dans la vue (0 : aucun) : le bas de la rangée du haut, la droite de la colonne de gauche (la bulle d'un SIGMET les évite)
  S.gridRow = Math.max(0, (got0.grid?.row || my) - my);
  S.gridCol = Math.max(0, (got0.grid?.col || mx) - mx);
  S.adHits = back(got0.aerodromes);
  if (!mission && !pick) wantDrawnRunways(zReal), vfrViewSync(W,
    H); // les pistes des terrains dessinés, de près ; les terrains VFR de la vue (vfr.js)
  S.navHits = back([...(got0.navaids || []), ...(got0.xpPoints ||
[])]); // les points lus dans X-Plane : leur fiche comme celle d'une balise (tips.js navTap)
  S.vrpHits = back(got0.vrps);
  inView();
  // mode choix : rien par-dessus les procédures à choisir (ni dégagement, ni TOC / TOD, ni points de report, ni vents, ni position)
  if (altn && !pick) drawAltn(ctx, toC, altn, true, !S.adHits.some(h => h.a.icao === altn.id));
  if (!pick) paintSiteNames(ctx); // les noms des plans d'eau et des pélicandromes là où la passe les a posés (SOG-1026)
  if (!pick && !typing) drawPlanOnMap(ctx, toC, (got0.plan || []).map(p => ({
    ...p,
    r: p.r && moved(p.r, mx, my)
  }))); // TOC / TOD : leurs noms là où la passe les a posés
  else if (typing) S.planNames = []; // une route estompée : ni TOC ni TOD (SOG-1029)
  // les cartouches des numéros de piste écrits à ce tour (px de la vue) : la pointe d'un tracé trouvé n'y tombe pas (circuits.js, trace_paint.js headAt)
  S.rwClear = numberBoxes(rwys);
  // l'ergonome, 18 déc. 2026 (K2007_real, K2011) : un tour de piste finit toujours près d'un seuil — les numéros de piste repeints au-dessus des tracés VFR, à la place
  // où la passe les a écrits (SOG-0388, le même peintre que pour la couche sol)
  if (!mission && !pick && rwys.length) {
    tee(() => screen(c => repaintRunwayNumbers(c, sp ? rwys.filter(w => !w.flight) : rwys))(ctx));
    if (sp) screen(c => repaintRunwayNumbers(c, rwys.filter(w => w.flight)))(ctx); // the flight's: over the chart
  }
  // l'ergonome, 20 déc. 2026 (« la cote doit se lire ») : les étiquettes des tracés VFR, aux places que la passe leur a données, par-dessus tous les traits
  if (!mission && !pick) tee(() => paintTraceLabels(ctx));
  // une vue de plus de WORLD_NM : pas de barbules (SOG-0156), et le dit dans les notes (écrit seulement quand cela change)
  const world = !mission && widthNm(shown) > WORLD_NM;
  if (world !== !!S.worldView) {
    S.worldView = world;
    status();
  }
  // les étiquettes de la route du vol (rectangles, du canvas à la vue) : les barbules (SOG-0383) et les itinéraires proposés ne les barrent pas et ne nomment pas un point déjà nommé
  S.routeLabelRects = [...(got0.routeLabels || []), ...(got0.plan || []).map(p => p.r).filter(Boolean)].map(r =>
    ({ // y compris les noms de TOC et de TOD
      x0: r.x0 - mx - 2,
      x1: r.x1 - mx + 2,
      y0: r.y0 - my - 2,
      y1: r.y1 - my + 2
    }));
  S.windHits = !mission && !pick && !world && L.wind && zoomOn('wind') ? drawWinds(ctx, toC) : [];
  S.atcHits = !mission && !pick && L.atc ? drawAtc(ctx, toC) : []; // les contrôleurs en ligne, une teinte par réseau (SOG-0094)
  S.atcLabels = !mission && !pick && L.atc ? drawAtcLabels(ctx, toC) : []; // SOG-0381 : la ligne du contrôleur sous le nom de son espace
  if (S.windHits
    .length && !typing) { // les libellés de la route se lisent : redessinés par-dessus les barbules, avec leur halo (SOG-0243)
    const col = MapsRender.palette(!!S.theme?.dark).route;
    ctx.save();
    for (const l of got0.routeLabelDraws || []) MapsRender.kit.halo(ctx, l.text, l.x, l.y, l.size, l.color || col, l.align);
    ctx.restore();
  }
  if (S.find?.pin) drawFindPin(ctx, toC); // le repère du lieu choisi dans la loupe (SOG-0491)
  S.altHits = drawAlts(ctx, toC, S.routeLabelRects); // les itinéraires proposés par Carburant, sur la route (SOG-0134 a)
  S.altnHits = drawProposedAltn(ctx, toC, S.routeLabelRects, altn && !pick ? altn :
    null); // les terrains de dégagement proposés (SOG-0398, lot 2)
  if (altn && !pick && S.altnHits.length) drawAltn(ctx, toC, altn, true, !S.adHits.some(h => h.a.icao === altn
    .id)); // le dégagement actuel reste AU-DESSUS de la couche proposée, avec son code : c'est lui que le pilote compare
  if (S.alts?.list.length && S.altHits.length && S.altsSeq !== S
    .altsDrawnSeq
  ) { // les tracés d'une publication non vide sont DESSINÉS : une fois par publication, Carburant en mesure le délai (SOG-0134)
    S.altsDrawnSeq = S.altsSeq;
    window.dispatchEvent(new CustomEvent('maps-route-alts-drawn', {
      detail: {
        at: Date.now(),
        n: S.alts.list.length
      }
    }));
  }
  if (!mission && !pick && S.hlPoint) drawPointHl(ctx,
    toC); // un point de la route survolé ailleurs : lui et ses tronçons, sans recadrer (SOG-0321)
  if (typing) drawDraft(ctx, toC, S.draft, t, W, H, new Set(route.map(p => String(p.id || '').toUpperCase())));
  // ↑ la route que Carburant écrit, sans recadrer (SOG-1029) ; les noms que le vol écrit déjà (estompés) ne le sont pas deux fois
  if (!mission && !pick && isStarted(S.route.flight)) drawProgress(ctx, toC);
  S.toC = toC;
  S.liveMove?.();
  if (S.edit.on) got('edit')?.drawEdit(ctx, toC);
  if (sp) paintChart(mx, my, dpr, layOpacity()); // the chart at the view of this drawing
  if (S.data && !S.drawn) {
    S.drawn = true;
    performance.mark('maps:first-draw'); // premier dessin avec les données (mesures : DECISIONS.md)
  }
  // les données couvrent le débordement aussi (le couloir autour du vol dans sa limite)
  const corr = corridorFor(shown, W),
    want = wantBox(wide);
  // une couche changée ou une lecture arrivée alors que la vue tient dans ce qui est lu : la MÊME emprise est relue (ses lectures déjà gardées par couche ne sont pas redemandées, SOG-0349)
  // la feuille glisse : la carte change de taille à chaque image du glissement (mapSize, plus haut) et chaque dessin relirait pour l'emprise de CETTE image (D146 : 509, 436, 363 px en 135 ms, deux lectures et
  // deux dessins de plus) ; les données déjà lues restent montrées, la lecture se fait à l'arrêt (onSheetSettled redessine)
  const gliding = !!S.data && (performance.now() - (S.sheetBusyAt || 0) < SHEET_BUSY_MS || !!S.dataEl?.getAnimations?.().some(a => a
    .playState === 'running'));
  // la VUE (avec son débordement) est-elle dans ce qui est lu ? La marge de 15 % de `want` est l'hystérésis : elle ne sert qu'à l'emprise À LIRE (SOG-0364 : comparée à une emprise lue qui était elle-même une vue + 15 %, toute croissance de la vue, de 4 px même, relisait)
  const inside = within(wide, S.data?.box),
    sameCorr = corr === S.data?.corridor;
  if (!gliding && (!inside || !sameCorr || !fresh())) {
    refresh(inside && sameCorr ? S.data.box : want, corr);
  }
  // la lecture limitée au couloir du vol masque des espaces : la Carte le dit (SOG-0169), écrit seulement quand cela change
  const forced = corr > 0 && !(+S.profile?.corridorNm > 0) && !
    mission; // la case décochée, mais la vue est à l'échelle du monde : le dernier garde-fou la force (SOG-0246)
  if (forced !== !!S.corrForced) {
    S.corrForced = forced;
    fillLayers();
    status();
  }
  // les couches cochées que le zoom effectif de CE dessin coupe (sous leur seuil) : leur ligne dans Couches le dit, réécrite quand cela change (le relais, 23 déc. 2026)
  const under = mission ? '' : Object.keys(ZOOM_UNDER).filter(k => !!L[k] && !zoomOn(ZOOM_UNDER[k])).join(',');
  if (under !== (S.zoomUnder || '')) {
    S.zoomUnder = under;
    fillLayers();
  }
  // les SIGMET du vol lus ou non : la case « SIGMET » de « Selon le vol » paraît ou part, réécrite quand cela change
  // une zone X-Plane dans l'emprise lue (ses points ou ses voies sous une case cochée) : la ligne de légende des Couches paraît ou part (l'ergonome, 29 déc. 2026)
  const xpOn = !mission && !!S.data?.data?.xpZones?.length;
  if (xpOn !== !!S.xpShown) {
    S.xpShown = xpOn;
    fillLayers();
  }
  const sigRead = S.sig?.state === 'ok';
  if (sigRead !== !!S.sigRead) {
    S.sigRead = sigRead;
    fillLayers();
  }
  const dd = S.data?.data,
    empty = corr > 0 && !!dd && fresh() && !(dd.airspaces || []).length && !(dd.aerodromes || []).length && !(dd.navaids || []).length && !
    mission;
  if (empty !== !!S.corrEmpty) {
    S.corrEmpty = empty;
    status();
  }
  if (corr !== (S.corrNote || 0) && !mission) {
    S.corrNote = corr;
    status();
  }
  markFrame(W, H, mx, my);
  performance.measure('maps:draw', 'maps:draw:start');
}
/** La taille que le zoom effectif compare aux seuils (SOG-0169) : celle du module (la page ou le volet), qui ne change qu'avec la fenêtre,
 *  jamais celle de la seule carte, que la feuille fait varier (un même zoom ne montrait pas les mêmes espaces feuille ouverte ou repliée) ;
 *  0,85 la remet à l'échelle de l'ancienne moyenne (la carte occupe environ 85 % du module). */
function frameRef(W, H) {
  const w = S.el?.clientWidth,
    h = S.el?.clientHeight;
  return w > 0 && h > 0 ? {
    W: w * .85,
    H: h * .85
  } : {
    W,
    H
  };
}
/** Zoom effectif et éléments gardés par les seuils, posés sur l'élément de la carte (data-zoom-eff, data-kept : § 18) ; écrits
 *  seulement s'ils changent. */
function stat(z) {
  if (!z?.kept) return;
  const eff = z.effective.toFixed(2),
    kept = JSON.stringify(z.kept),
    d = S.mapEl.dataset;
  if (d.zoomEff !== eff) d.zoomEff = eff;
  if (d.kept !== kept) d.kept = kept;
}
/** TOC et TOD de la coupe à leur place sur la carte, pour la passe unique : [{ name, s, q, w, along(d) }] — q le point à l'écran, w
 *  la largeur de son nom, along(d) le point de la trace à d px (signé) de q en suivant la coupe (null au-delà de ses bouts) ; null
 *  sans coupe. */
function planMarks(ctx, toC) {
  const pr = S.prof;
  if (!pr?.plan) return null;
  ctx.save();
  ctx.font = '700 11px Arial,sans-serif';
  const out = [],
    est = MapsProfile.planEstimated(
      pr
    ); // trajectoire estimée (taux de l'aéronef ou standard) : « ≈ TOC » (le signe devant ce qui est approximatif), calculée par Carburant : « TOC »
  // TOC, TOD, puis les transitions intermédiaires (le niveau atteint pour nom, rien pour le début d'un palier) : SOG-0008
  const marks = [
    [pr.plan.toc, est ? '≈\u202fTOC' : 'TOC', 'toc'],
    [pr.plan.tod, est ? '≈\u202fTOD' : 'TOD', 'tod'], ...(pr.plan.steps || []).map((m, i) => [m, m.kind === 'reach' ? level(m.alt) : '',
      `step:${i}`
    ])
  ];
  for (const [m, name, id] of marks) {
    if (!m || (name.endsWith('TOD') && pr.plan.toc && Math.abs(pr.plan.tod.s - pr.plan.toc.s) < pr.total * .005)) continue;
    const at = s => {
        const g = MapsProfile.posAt(pr, s);
        return toC(g.lat, g.lon);
      },
      q = at(m.s),
      ds = Math.max(1, pr.total * .001),
      q1 = at(Math.min(pr.total, m.s + ds)),
      k = Math.hypot(q1.x - q.x, q1.y - q.y) / ds; // px par mètre de trace, près du repère
    out.push({
      name,
      id,
      step: id.startsWith('step:'),
      s: m.s,
      q,
      w: ctx.measureText(name).width,
      along: d => {
        const s = m.s + d / (k || Infinity);
        return k > 0 && s >= 0 && s <= pr.total ? at(s) : null;
      }
    });
  }
  ctx.restore();
  return out;
}
/** TOC et TOD (losanges violets) et curseur commun (rond bleu) sur la carte, aux distances de la coupe ; le nom de TOC / TOD à la
 *  place que la passe unique lui a donnée (planned : [{ name, r }], r null sans place : le losange seul). */
function drawPlanOnMap(ctx, toC, planned = []) {
  const pr = S.prof,
    col = MapsRender.palette(!!S.theme.dark).plan;
  if (!pr) return;
  ctx.save();
  ctx.font = '700 11px Arial,sans-serif';
  ctx.textBaseline = 'middle';
  ctx.lineJoin = 'round';
  const marks = planMarks(ctx, toC) || [];
  S.planNames = marks.filter(m => !m.step).map(m => m.name); // les noms de TOC / TOD écrits sur la carte (les cas)
  for (const m of marks) {
    const q = m.q,
      r = planned.find(p => p.id === m.id)?.r,
      k = m.step ? 4.5 : 7; // un losange creux, plus petit, pour une transition intermédiaire
    ctx.beginPath();
    ctx.moveTo(q.x, q.y - k);
    ctx.lineTo(q.x + k, q.y);
    ctx.lineTo(q.x, q.y + k);
    ctx.lineTo(q.x - k, q.y);
    ctx.closePath();
    ctx.fillStyle = m.step ? S.theme.bg : col;
    ctx.fill();
    ctx.strokeStyle = m.step ? col : S.theme.bg;
    ctx.lineWidth = m.step ? 1.8 : 2;
    ctx.stroke();
    // SOG-0723 : un point de la route que le losange couvre garde son cercle : les symboles ne bougent pas et ne sont jamais retirés ; sur le losange (le point exactement dessous) le cercle l'entoure, sinon c'est le cercle du point, en
    // anneau, par-dessus le bord du losange (son trait seul : le losange reste lisible à sa place)
    if (!m.step)
      for (const p of S.route.points || []) {
        if (!Number.isFinite(p?.lat) || !Number.isFinite(p?.lon)) continue;
        const c = toC(p.lat, p.lon),
          d = Math.hypot(c.x - q.x, c.y - q.y);
        if (d >= k + 5.5) continue;
        const on = d < 2,
          cx = on ? q.x : c.x,
          cy = on ? q.y : c.y,
          rr = on ? k + 3 : 4.5;
        ctx.beginPath();
        ctx.arc(cx, cy, rr, 0, Math.PI * 2);
        if (on) { // le point exactement sous le losange : l'anneau l'entoure, sur le fond de la carte, avec son halo
          ctx.strokeStyle = S.theme.bg;
          ctx.lineWidth = 4.5;
          ctx.stroke();
        } // le point à côté : son trait seul, jamais de halo sur le losange (qui reste lisible à sa place)
        ctx.strokeStyle = MapsRender.palette(!!S.theme.dark).route;
        ctx.lineWidth = 2;
        ctx.stroke();
      }
    if (!r) continue;
    ctx.textAlign = r.align;
    ctx.lineWidth = 3;
    ctx.strokeStyle = S.theme.bg;
    ctx.strokeText(m.name, r.x, r.y);
    ctx.fillText(m.name, r.x, r.y);
    ctx.textAlign = 'left';
  }
  if (S.cursor != null) {
    const g = MapsProfile.posAt(pr, S.cursor),
      q = toC(g.lat, g.lon);
    ctx.beginPath();
    ctx.arc(q.x, q.y, 8, 0, Math.PI * 2);
    ctx.fillStyle = MapsRender.withAlpha(S.theme.accent, .25);
    ctx.fill();
    ctx.lineWidth = 2.5;
    ctx.strokeStyle = S.theme.accent;
    ctx.stroke();
  }
  ctx.restore();
}

/** SOG-0928 : la déclinaison du cadre au point, pour le dessin (magVarCache, une lecture par case de 1°) ; une case pas encore lue est
 *  demandée et la carte redessinée à son arrivée : d'ici là null (la rose n'est pas dessinée, jamais une estimation). */
function magAtView(lat, lon) {
  const mc = S.magC || (S.magC = magVarCache(S.ctx.aerodb));
  if (!mc.has(lat, lon) && typeof S.ctx.aerodb?.magVar === 'function') mc.load([{
    lat,
    lon
  }]).then(() => S && schedule());
  return mc.at(lat, lon);
}
