// V3 maps — le vol dans le temps (modules/maps/SPEC.md § 13) : heures estimées des points et position prévue, dérivées par
// frame/lib/current_flight.js (jamais lues dans progress) ; pendant un vol démarré, la position réelle du cadre
// (progress.actual), sa trace, l'écart à la position prévue, la ligne de progression des notes, « Suivre ».

import {
  S,
  esc,
  tt,
  setPressed,
  dLon,
  level,
  nmTxt,
  flownPts,
  keep,
  MODULE_MOVE
} from './state.js';
import {
  nearLon,
  rhumbAt,
  rhumbNm,
  R_NM
} from '../../frame/lib/geo.js';
import {
  isStarted,
  etaOf,
  plannedPositionAt,
  routeBase
} from '../../frame/lib/current_flight.js';
import {
  fmtZ,
  fmtZLocal
} from '../../frame/lib/time.js';
import {
  TX
} from './texts.js';
import {
  TRAIL_MAX
} from '../../frame/lib/trail.js';
import {
  schedule,
  sheetOverlap
} from './draw.js';
import {
  header,
  writeNotes,
  noteOnce,
  syncButtons
} from './screen.js';
import {
  viewSave
} from './view_state.js';
import {
  drawCursor
} from './profile_view.js';
import {
  followRender
} from './follow.js';

export {
  isStarted
};
/** Position réelle plus vieille que 2 min : grisée. */
const STALE_MS = 120e3;
/** Vrai si le vol démarré est arrivé (progress.phase « arrived »). */
export const isArrived = f => isStarted(f) && f?.progress?.phase === 'arrived';
/** Même route (points, niveau, départ) : seule la progression a changé. */
export const sameRoute = (a, b) => !!a && !!b && JSON.stringify(sigOf(a)) === JSON.stringify(sigOf(b));
/** Le même trajet, quel que soit le DÉMARRAGE (SOG-0756) : la signature sans `started.at`. Deux copies du même vol, l'une démarrée, l'autre non, sont le même trajet ; seule une vraie différence de route est « une autre route ». */
export const sameCourse = (a, b) => {
  if (!a || !b) return false;
  const [p1, l1, , ...r1] = sigOf(a),
    [p2, l2, , ...r2] = sigOf(b);
  return JSON.stringify([p1, l1, ...r1]) === JSON.stringify([p2, l2, ...r2]);
};
/** Ce qui change la route dessinée : les points, le niveau, le départ, la route et les terrains (le dégagement aussi : SOG-0205, l'écriture du seul dégagement n'était pas vue), les procédures choisies et le
 *  profil prévu par Carburant (profile.path suit les procédures ; ses distances de montée et de descente et les taux de l'aéronef
 *  font la trajectoire verticale de la coupe : un changement de performances la refait, SOG-0006). */
// route.rules : la règle de vol choisit la vue auto (alpha 7) — un vol qui la change est relu en entier, pas en progression seule
const sigOf = f => [f.route?.points, f.level?.ft, f.started?.at, f.route?.dep, f.route?.arr, f.route?.altn, f.route?.procedures, f.route
  ?.rules ?? null, f.profile
  ?.path, f.profile
  ?.tocNm,
  f.profile?.todNm, f.profile?.climbFpm, f.profile?.climbKt, f.profile?.descentFpm, f.profile?.descentKt, f.profile?.declaredCeilingFt,
  f.profile?.climbLimitFt
];
/** Position valide { lat, lon, … } d'un objet, sinon null. */
const posOf = p => p && Number.isFinite(+p.lat) && Number.isFinite(+p.lon) ? {
  ...p,
  lat: +p.lat,
  lon: +p.lon
} : null;
/** Trace volée gardée par le cadre sur cet appareil (ctx.live.trail() : { from: started.at, trail: [[lat, lon, altFt | null, s
 *  depuis started.at], …] }, INTEGRATION § 6 ; jamais dans le vol partagé) en positions { lat, lon, altFt, at } ; [] sans trace
 *  de ce départ ou sans started.at lisible. */
const trailOf = (f, t0) => {
  const L = S.ctx?.live?.trail?.(),
    tr = L && L.from === f?.started?.at ? L.trail : null;
  if (!Array.isArray(tr) || !Number.isFinite(t0)) return [];
  // coupée à TRAIL_MAX avant d'être lue, et un point hors des bornes de la Terre n'est jamais tracé
  return tr.slice(-TRAIL_MAX).filter(q => Array.isArray(q) && Number.isFinite(+q[0]) && Math.abs(+q[0]) <= 90 && Number.isFinite(+q[1]) &&
    Math.abs(+q[1]) <= 180 && Number.isFinite(+q[3])).map(q => ({
    lat: +q[0],
    lon: +q[1],
    altFt: q[2] === null || q[2] === undefined ? null : +q[2],
    at: new Date(t0 + q[3] * 1000).toISOString()
  }));
};
/** Position réelle de ce vol : progress.actual, sauf une position d'avant started.at (celle du vol précédent) ; null sinon. */
const actualOf = f => {
  const a = posOf(f?.progress?.actual),
    t0 = Date.parse(f?.started?.at || '');
  return a && !(Number.isFinite(t0) && Date.parse(a.at || '') < t0) ? a : null;
};

/** Le chemin volé pour les heures (SOG-0420) : quand UN point est de position inconnue sur cet appareil, la distance du vol que le trou cache (gapShift : quote.distanceNm moins ce que les tronçons connus totalisent) est ajoutée aux distances
 *  des points qui le suivent, à la vitesse du vol ; une heure calculée sur le direct serait trop tôt, donc fausse. Sans trou, flownPts() tel quel. */
function timedPath() {
  const pts = flownPts();
  let shift = 0;
  return pts.map(p => {
    shift += +p.gapShift > 0 ? +p.gapShift : 0;
    return shift && Number.isFinite(+p.nm) ? {
      ...p,
      nm: +p.nm + shift
    } : p;
  });
}
/** Les minutes du devis couvrent-elles tous les points du chemin (quote.legs, par leur nom) : alors les heures sont celles que Carburant a calculées avec les vraies positions, trou ou pas. */
function legsCover() {
  const legs = S.route.flight?.quote?.legs;
  return Array.isArray(legs) && legs.length > 0 && flownPts().every(p => legs.some(l => l?.id === p.id && Number.isFinite(+l.min)));
}
/** Progression relue seule (même route) : enregistrement, trace, notes, carte, profil et caméra. */
export function progressOnly(f) {
  S.route = {
    ...S.route,
    flight: f,
    updated: f?.updated_at || '',
    base: routeBase(f)
  };
  progressUpdate();
  schedule();
  drawCursor();
}
/** « Suivre » demandé par l'adresse (SOG-0207) : la ligne « Vol en cours › Carte » du cadre ouvre #maps?follow=1. Seule la valeur « 1 » compte,
 *  toute autre est ignorée (une adresse est une entrée comme une autre) ; la clé est CONSOMMÉE à la lecture (ctx.consume : retirée de l'adresse,
 *  un rechargement ou un retour ne la rejoue pas). La demande est posée une seule fois, quand la position est connue (S.followAsk), et
 *  abandonnée si le pilote déplace la carte avant (screen.js, movestart). */
export function followAsked(ctx) {
  const got = ctx.consume ? ctx.consume('follow') : {
    follow: ctx.query?.follow
  };
  return got.follow === '1' && !ctx.query?.mission && !ctx.query?.tune;
}
/** « Pas de position réelle » (SOG-0600, règle de l'ergonome) : une position connue, d'où qu'elle vienne, interdit la notification ; elle ne se lève que si AUCUNE
 *  source ne donne de position. À l'ouverture les sources (le GPS de l'appareil, un simulateur, IVAO, VATSIM) n'ont pas encore répondu : la première lecture sans position
 *  n'est donc pas un constat, la notification attend un court délai (une seule minuterie, annulée dès qu'une position est connue, et seulement si le cadre ne dit pas
 *  « tracking »), puis se lève UNE fois, sous une clé ; quand la position arrive après elle, le cadre la retire (ctx.dismissNote, quand il existe : sinon elle s'efface
 *  seule, comme toute notification) ; le bouton « Activer la position » des notes reste. */
const NOPOS_KEY = 'maps-no-position',
  NOPOS_GRACE = 2500;

/** Un élément vraiment à l'écran : montré, dans la fenêtre, et le premier sous son point d'appui (ni sous une feuille réduite, ni sous un panneau). */
function onScreen(el) {
  if (!el || el.hidden || !el.isConnected) return false;
  const r = el.getBoundingClientRect();
  if (r.width < 1 || r.height < 1) return false;
  const x = r.left + Math.min(r.width / 2, 40),
    y = r.top + Math.min(r.height / 2, 12);
  if (x < 0 || y < 0 || x > innerWidth || y > innerHeight) return false;
  const hit = document.elementFromPoint(x, y);
  return !!hit && el.contains(hit);
}
export function noPositionNote(known, f) {
  if (known) {
    clearTimeout(S.noPosTimer);
    S.noPosTimer = 0;
    if (S.noted.gps) S.ctx.dismissNote?.(NOPOS_KEY);
    return;
  }
  if (S.noPosTimer || S.noted.gps || isArrived(f)) return;
  const me = S;
  S.noPosTimer = setTimeout(() => {
    if (S !== me) return;
    S.noPosTimer = 0;
    // P2c (l'ergonome, 22 déc. 2026) : la ligne du suivi « …pas de position réelle. Activer la position » à l'écran (feuille dépliée) le dit
    // déjà, avec son geste : pas de notification qui la redit
    if (!S.hasPos && S.ctx.live?.status !== 'tracking' && !onScreen(S.notesEl?.querySelector('[data-nopos]'))) noteOnce('gps', tt(TX
      .progNoPos), 'warn', {
      key: NOPOS_KEY
    });
  }, NOPOS_GRACE);
}
/** Trace gardée en mémoire, ligne de progression, Suivre ; hors d'un vol démarré, tout s'efface. */
export function progressUpdate() {
  const f = S.route.flight,
    on = isStarted(f),
    t0 = Date.parse(f?.started?.at || '');
  header(); // « vol prévu » devient « vol en cours » dans le titre de la poignée
  // la position réelle de ce vol : sans elle, « Suivre » n'est pas montré du tout (SOG-0207 : ni inactif, ni grisé)
  const had = !!S.hasPos;
  S.hasPos = on && !!actualOf(f);
  // une carte ne bouge jamais seule sous le doigt du pilote : le bouton arrive NON enfoncé ; il ne revient enfoncé que si le suivi
  // était en cours à la perte de la position et que la carte n'a pas été déplacée depuis (S.followBack, effacé par un geste, screen.js)
  if (had && !S.hasPos && S.follow) S.followBack = true;
  if (!on || isArrived(f)) S.followBack = false;
  syncButtons(); // Suivre : seulement pendant un vol démarré, pas arrivé, et de position connue
  if (!on || isArrived(f) || !S.hasPos) {
    if (!on) S.trail = [];
    if (S.follow) setFollow(false); // la position se perd : le suivi s'arrête avec son bouton
    if (on && isArrived(f)) S.followAsk = false; // arrivé : plus rien à suivre
  } else if (S.followAsk || (!had && S.followBack)) {
    // la demande de l'adresse (une fois, à la première position connue) ou la position qui revient : le suivi se pose, la carte n'ayant pas
    // été déplacée entre-temps (un geste efface l'un et l'autre, screen.js)
    S.followAsk = false;
    S.followBack = false;
    if (!S.follow) {
      setFollow(true);
      return;
    }
  }
  if (!on) {
    S.progHtml = '';
    return writeNotes();
  }
  const a = actualOf(f),
    // la trace du cadre, seule source (ctx.live.trail(), frame/lib/trail.js ; refonte R-M6) : tout le vol depuis started.at, relue à
    // chaque lecture (un changement d'onglet ne la perd plus), jointe à la position réelle quand elle est plus récente que son
    // dernier point ; la Carte ne garde aucune position à elle (S.trail se refait à chaque lecture)
    own = trailOf(f, t0),
    end = own.at(-1),
    newer = a?.at && Date.parse(a.at) > (end ? Date.parse(end.at) : -Infinity) && (a.lat !== end?.lat || a.lon !== end?.lon);
  S.trail = newer ? [...own, a] : own;
  const st = progressState();
  S.progHtml = progressHtml(st);
  writeNotes();
  noPositionNote(!!st.actual, f); // une fois par montage, et jamais quand une position est connue ; la ligne et son bouton restent
  followRender(); // le suivi du vol (SOG-0304) : la ligne et ce qu'elle dit se refont avec la progression
  if (S.follow && st.actual && S.map) {
    // un mouvement en cours (le cadrage d'ouverture, un défilement de la feuille) est arrêté AVANT : son « moveend » ne doit pas vider selfMove
    // entre ce point et le « movestart » de l'easeTo, sinon le propre mouvement du suivi passerait pour celui du pilote et relâcherait le suivi
    S.map.stop();
    S.selfMove = true;
    S.map.once('moveend', () => {
      if (S) S.selfMove = false;
    });
    S.map.easeTo({
      center: followCenter(st), // jamais le zoom : « Suivre » recentre (SOG-0633)
      duration: 400
    }, MODULE_MOVE);
  }
}
/** Projection d'une position sur la route : { nm (depuis le départ), xtk (écart latéral, NM, positif à droite), total }. Mesurée sur la loxodromie de chaque tronçon (le
 *  chemin d'un direct, la droite de la carte Mercator : SOG-0243) : l'écart et l'avancement se calculent en coordonnées de Mercator (λ, ψ), où elle est droite, avec l'échelle
 *  locale cos φ ; l'avancement est la fraction de latitude (la distance d'une loxodromie lui est proportionnelle). */
function alongRoute(p) {
  const pts = flownPts();
  if (pts.length < 2 || !p) return null;
  const cum = MapsRender.distances(pts),
    rad = x => +x * Math.PI / 180,
    psi = lat => Math.log(Math.tan(Math.PI / 4 + Math.max(-89.9, Math.min(89.9, +lat)) * Math.PI / 360)),
    unpsi = y => (2 * Math.atan(Math.exp(y)) - Math.PI / 2) * 180 / Math.PI;
  let best = null;
  for (let i = 0; i < pts.length - 1; i++) {
    const a = pts[i],
      b = pts[i + 1],
      bx = rad(dLon(b.lon, a.lon)), // modulo 360 : la route peut passer la ligne de changement de date
      by = psi(b.lat) - psi(a.lat),
      px = rad(dLon(p.lon, a.lon)),
      py = psi(p.lat) - psi(a.lat),
      L2 = bx * bx + by * by || 1e-18,
      t = Math.max(0, Math.min(1, (px * bx + py * by) / L2)), // fraction le long du segment en (λ, ψ)
      cx = bx * t,
      cy = by * t,
      k = Math.cos(rad((+p.lat + unpsi(psi(a.lat) + cy)) / 2)), // échelle de la projection à la hauteur du point
      d = Math.hypot(px - cx, py - cy) * k * R_NM, // distance sur la sphère : Mercator est conforme, l'échelle locale est cos φ
      latAt = unpsi(psi(a.lat) + cy),
      f = Math.abs(b.lat - a.lat) > 1e-9 ? (latAt - a.lat) / (b.lat - a.lat) :
      t; // avancement : fraction de latitude (ou de longitude sur un parallèle)
    if (!best || d < best.d) best = {
      d,
      s: cum[i] + Math.max(0, Math.min(1, f)) * (cum[i + 1] - cum[i]),
      side: bx * py - by * px < 0 ? 1 : -1 // à droite du sens de vol : produit vectoriel négatif
    };
  }
  return {
    nm: best.s,
    xtk: best.d * best.side,
    total: cum[cum.length - 1]
  };
}
/** État de la progression : position prévue (dérivée), position réelle, écart en distance et en temps, écart latéral,
 *  péremption. */
export function progressState() {
  const f = S.route.flight,
    pl0 = plannedPositionAt(f, Date.now(), {
      path: timedPath()
    }),
    // l'avion prévu est dans le trou (le tronçon qui mène à un point de position inconnue ici) : sa position n'est pas connue, elle n'est pas dessinée
    pl = pl0 && !flownPts()[pl0.legIndex + 1]?.gapBefore?.length ? pl0 : null,
    planned = pl ? {
      ...pl,
      altFt: pl.phase === 'taxi' ? 0 : null
    } : null,
    actual = actualOf(f),
    ageMs = actual?.at ? Date.now() - Date.parse(actual.at) : 0,
    pa = actual ? alongRoute(actual) : null,
    total = pa?.total ?? (flownPts().length > 1 ? MapsRender.distances(flownPts()).pop() : 0),
    pp = planned ? {
      nm: planned.nmFromDep,
      total
    } : null,
    // l'écart en minutes : la vitesse sol réelle, sinon celle du plan de navigation au point prévu (quote.nav, Carburant) ; sans elles, l'écart
    // se dit en NM seulement — plus de 250 kt en silence (l'ergonome, 14 déc. 2026)
    navGs = pp ? (f?.quote?.nav?.rows || []).find(r => +r?.nm >= pp.nm)?.gsKt : null,
    gs = +actual?.gsKt > 30 ? +actual.gsKt : +navGs > 30 ? +navGs : null,
    ahead = pa && pp ? pa.nm - pp.nm : null;
  return {
    planned,
    actual,
    stale: !!actual && ageMs > STALE_MS,
    ageMin: Math.round(ageMs / 60e3),
    pa,
    pp,
    aheadNm: ahead,
    aheadMin: ahead == null || !gs ? null : ahead / gs * 60
  };
}
/** Ligne de progression (la première des notes, SPEC § 13.2) : avance ou retard, écart latéral, altitude réelle et prévue,
 *  source ; sans position réelle, le bouton qui active le GPS (ctx.live.enable) ; arrivé ; déroutement. */
function progressHtml(st) {
  const f = S.route.flight,
    div = f?.started?.diverted ? `<p>${esc(tt(TX.progDiverted, { a: f.route?.arr || '?' }))}</p>` : '';
  if (isArrived(f)) return `<p><b>${esc(tt(TX.progArrived))}</b></p>${div}`;
  if (!st.actual) return `<p class="f-muted" data-nopos>${esc(tt(TX.progNoPos))}${S.ctx.live?.enable ? ` <button type="button" class="f-btn" data-live>${esc(tt(TX.progEnable))}</button>` : ''}</p>${div}`;
  const parts = [];
  if (st.aheadMin == null && st.aheadNm != null && Math.abs(st.aheadNm) >= .5) parts.push(tt(st.aheadNm > 0 ? TX.progAheadNm : TX
    .progLateNm, {
      d: nmTxt(Math.abs(st.aheadNm))
    }));
  if (st.aheadMin != null) {
    const m = Math.round(Math.abs(st.aheadMin)),
      d = nmTxt(Math.abs(st.aheadNm));
    parts.push(m < 1 ? tt(TX.progOnTime) : tt(st.aheadMin > 0 ? TX.progAhead : TX.progLate, {
      m,
      d
    }));
  }
  if (st.pa) {
    const x = Math.abs(st.pa.xtk);
    parts.push(x < .5 ? tt(TX.progOnRoute) : tt(TX.progSide, {
      d: nmTxt(x),
      s: tt(st.pa.xtk > 0 ? TX.progRight : TX.progLeft)
    }));
  }
  if (+st.actual.altFt > 0 && st.pa && S.prof) {
    const pl = MapsProfile.at(S.prof, st.pa.nm * (S.prof.total / (st.pa.total || 1))).alt;
    if (pl != null) parts.push(tt(TX.progAlt, {
      a: level(+st.actual.altFt),
      p: level(pl)
    }));
  }
  const stale = st.stale ? ` <span class="mp-stale">(${esc(tt(TX.progStale, { m: st.ageMin }))})</span>` : '',
    // source de la position (progress.actual.source, posée par le cadre) ; une valeur inconnue : rien
    src = Object.hasOwn(TX.progSources, st.actual.source) ? ` <span class="f-muted">· ${esc(tt(TX.progFrom, {
      s: tt(TX.progSources[st.actual.source])
    }))}</span>` : '';
  return `<p><b>${esc(parts[0] || '')}</b>${parts.length > 1 ? ` · ${esc(parts.slice(1).join(' · '))}` : ''}${stale}${src}</p>${div}`;
}
/** Le rayon de l'avion de la carte (SOG-0309 : « pas assez visible ») : 16, soit 29 px de long, plus de 28 ; la position réelle et le fantôme ont la même silhouette. */
export const PLANE_R = 16;
const rgbCache = new Map();
/** [r, g, b] d'une couleur CSS (lue une fois par couleur). */
function rgbOf(col) {
  let v = rgbCache.get(col);
  if (!v) {
    const k = document.createElement('canvas').getContext('2d');
    k.fillStyle = '#000';
    k.fillStyle = col;
    k.fillRect(0, 0, 1, 1);
    v = [...k.getImageData(0, 0, 1, 1).data].slice(0, 3);
    rgbCache.set(col, v);
  }
  return v;
}
const lumOf = ([r, g, b]) => {
  const f = v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4;
  return .2126 * f(r) + .7152 * f(g) + .0722 * f(b);
};
/** La couleur de l'avion assombrie jusqu'à un contraste de 4,5 avec le liseré blanc (le design de nuit a des teintes claires) : lisible sur n'importe quel fond. */
export function planeInk(col) {
  let rgb = rgbOf(col),
    n = 0;
  while ((1.05) / (lumOf(rgb) + .05) < 4.5 && n++ < 12) rgb = rgb.map(v => Math.round(v * .88));
  return `rgb(${rgb.join(',')})`;
}
/** Avion vu de dessus orienté au cap (degrés vrais), plein ou creux, liseré clair de 6 px (celui du fond, sombre la nuit, ne le détachait pas du plus chargé des fonds) ; la POINTE
 *  de la flèche est sur la position (utilisateur, 29 octobre : « c'est la pointe de la flèche qui doit indiquer la position, pas son centre »). Écrit sur le contexte brut : le
 *  contexte thématique de la Carte remplace un blanc écrit par valeur par un jeton du design (SOG-0297). */
/** Les quatre sommets de l'avion de rayon r, pointe en (0, 0), cap 0° vers le haut : la forme du repère écrit (canvas, drawPlane) ET du repère vivant (SVG, live_view.js, SOG-0753) — une seule forme, une seule taille. */
export const planePts = r => [
  [0, 0],
  [r * .75, r * 1.8],
  [0, r * 1.35],
  [-r * .75, r * 1.8]
];
export function drawPlane(ctx, c, hdg, col, filled, r = 9) {
  ctx = ctx.canvas?.getContext?.('2d') || ctx;
  ctx.save();
  ctx.translate(c.x, c.y);
  ctx.rotate((+hdg || 0) * Math.PI / 180);
  ctx.beginPath();
  planePts(r).forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
  ctx.closePath();
  ctx.lineJoin = 'round';
  ctx.lineWidth = 6;
  ctx.strokeStyle = '#ffffff';
  ctx.stroke();
  const ink = planeInk(col);
  ctx.lineWidth = 2.5;
  ctx.strokeStyle = ink;
  ctx.fillStyle = ink;
  if (filled) ctx.fill();
  ctx.stroke();
  ctx.restore();
}
/** Texte avec liseré du fond. */
function haloText(ctx, t, x, y, col) {
  ctx.save();
  ctx.font = '700 12px Arial,sans-serif';
  ctx.textBaseline = 'middle';
  ctx.lineJoin = 'round';
  ctx.strokeStyle = S.theme.bg;
  ctx.lineWidth = 3;
  ctx.strokeText(t, x, y);
  ctx.fillStyle = col;
  ctx.fillText(t, x, y);
  ctx.restore();
}
/** Le vol vu des routes NAT (SOG-0391 c) : { dir, at(points), follows(points) } ou null sans vol (moins de deux points placés). dir : 1 vers l'est, -1 vers l'ouest, 0 quand le vol change de
 *  moins de 10° de longitude (pas de sens). at(points) : l'heure (ms UTC) à laquelle le vol passe au plus près de ces points (la Carte donne l'entrée d'une route NAT), estimée par etaOf
 *  sur le chemin volé, interpolée le long de chaque tronçon ; null sans heure de référence ni devis, ou quand le vol ne passe pas à moins de 400 NM. follows(points) : vrai quand
 *  l'itinéraire passe par au moins deux de ces points (à 15 NM près : il SUIT la route). */
export function natFlightOf() {
  // SOG-0470 : le vol vu des routes NAT est refait à chaque dessin (ses échantillons sont rebâtis à chaque `at` / `follows`) ; le même objet est rendu tant que la route, le vol,
  // le départ du calcul, les routes écartées et la minute (les heures estimées avancent avec l'horloge) sont les mêmes
  const key = [S.route?.points, S.route?.flown, S.route?.flight, S.alts?.depart?.ms, S.alts?.rejected, S.missionId, Math.floor(Date.now() /
      6e4)],
    memo = S.natMemo;
  if (memo && memo.key.length === key.length && memo.key.every((v, i) => v === key[i])) return memo.val;
  const val = natFlightBuild();
  S.natMemo = {
    key,
    val
  };
  return val;
}

function natFlightBuild() {
  const f0 = S.route?.flight,
    dep = S.alts
    ?.depart, // le départ que le CALCUL a pris, rendu avec l'itinéraire affiché (Carburant le garde dans les sections de la réponse) : il passe avant l'heure du vol, qui passe avant le sens seul
    // un vol démarré garde son heure réelle ; sinon le départ du calcul remplace l'heure prévue
    f = dep && f0 && !isStarted(f0) ? {
      ...f0,
      planned_at: new Date(dep.ms).toISOString()
    } : f0,
    ok = p => Number.isFinite(+p?.lat) && Number.isFinite(+p?.lon),
    pts = (S.route?.points || []).filter(ok);
  if (S.missionId || !f || pts.length < 2) return null;
  const d = nearLon(+pts.at(-1).lon, +pts[0].lon) - +pts[0].lon,
    dir = Math.abs(d) < 10 ? 0 : d > 0 ? 1 : -1;
  let samples = null;
  const build = () => {
    const path = flownPts().filter(ok),
      eta = etaOf(f, Date.now(), {
        path: timedPath()
      });
    const timed = !!eta && eta.length === flownPts().length && path.length === eta
      .length, // sans heure, les positions restent (follows) et t est null
      out = [];
    for (let i = 0; i < path.length - 1; i++) {
      const a = path[i],
        b = path[i + 1],
        t0 = timed ? Date.parse(eta[i].at) : NaN,
        t1 = timed ? Date.parse(eta[i + 1].at) : NaN,
        n = Math.max(2, Math.min(400, Math.ceil(rhumbNm(a, b) / 25)));
      for (let k = 0; k <= n; k++) {
        const g = rhumbAt(a, b, k / n);
        out.push({
          lat: g.lat,
          lon: g.lon,
          t: Number.isFinite(t0) && Number.isFinite(t1) ? t0 + (t1 - t0) * k / n : null
        });
      }
    }
    return out;
  };
  return {
    dir,
    rejected: S.alts?.rejected ||
      null, // les routes que le calcul a écartées (leurs lettres), quand l'itinéraire affiché les porte : la Carte ne rejuge pas
    follows(points) {
      samples ||= build();
      return (points || []).filter(q => samples.some(s => rhumbNm(s, {
        lat: q.lat,
        lon: nearLon(q.lon, s.lon)
      }) <= 15)).length >= 2;
    },
    at(points) {
      samples ||= build();
      let best = null,
        bd = 400;
      for (const q of points || [])
        for (const s of samples) {
          const nm = rhumbNm(s, {
            lat: q.lat,
            lon: nearLon(q.lon, s.lon)
          });
          if (nm < bd && s.t != null) {
            bd = nm;
            best = s.t;
          }
        }
      return best;
    }
  };
}
/** Points de la route pour le dessin, avec leur heure estimée de près (300 px par degré et plus) : « ETA 14:52Z », l'heure
 *  locale de l'appareil en plus au départ et à l'arrivée ; placées par render.js avec les libellés de la route (SPEC § 13.2). */
export function withEta(route, pxDeg) {
  if (S.missionId || pxDeg < 300) return route;
  const eta = etaOf(S.route.flight, Date.now(), {
    path: timedPath()
  });
  if (!eta) return route;
  const last = route.length - 1,
    // après un point de position inconnue (SOG-0420) : une heure seulement si elle est exacte (les minutes du devis couvrent tout le chemin) ou décalée de la durée du trou (un seul point inconnu, distance du vol déposée) ; sinon aucune, jamais une heure fausse
    exact = legsCover() || flownPts().some(p => +p.gapShift > 0);
  let hole = false;
  return route.map((p, i) => {
    if (p.gapBefore?.length) hole = true;
    if (hole && !exact) return p;
    const at = (eta[i]?.id === p.id ? eta[i] : eta.find(e => e.id === p.id))?.at;
    return at ? {
      ...p,
      eta: `ETA ${i === 0 || i === last ? fmtZLocal(at) : fmtZ(at)}`
    } : p;
  });
}
/** Route vraie de la route au point à nm du départ (pour orienter la position prévue). */
function trackAt(nm) {
  const pts = flownPts(),
    cum = MapsRender.distances(pts);
  for (let i = 0; i < pts.length - 1; i++)
    if (nm <= cum[i + 1] || i === pts.length - 2) return MapsRender.trackOf(pts[i], pts[i + 1]);
  return 0;
}
/** Progression sur la carte : trace pointillée, position prévue (avion creux, « prévu 14:32Z »), position réelle (pleine). */
export function drawProgress(ctx, toC) {
  const st = progressState(),
    acc = S.theme.accent,
    real = st.stale ? S.theme.muted : MapsRender.palette(!!S.theme.dark).actual,
    ref = S.route.points[0]?.lon ?? 0;
  if (S.trail?.length > 1) {
    ctx.save();
    ctx.strokeStyle = real;
    ctx.lineWidth = 2;
    ctx.setLineDash([2, 4]);
    ctx.beginPath();
    S.trail.forEach((p, i) => {
      const q = toC(p.lat, nearLon(p.lon, ref));
      i ? ctx.lineTo(q.x, q.y) : ctx.moveTo(q.x, q.y);
    });
    ctx.stroke();
    ctx.restore();
  }
  if (st.planned && st.planned.phase !== 'arrived') {
    const q = toC(st.planned.lat, nearLon(st.planned.lon, ref));
    drawPlane(ctx, q, st.pp ? trackAt(st.pp.nm) : 0, acc, false, PLANE_R);
    haloText(ctx, tt(TX.progPlanned, {
      t: fmtZ(new Date().toISOString())
    }), q.x + 12, q.y - 12, acc);
  }
  if (st.actual && !S.live?.on) { // SOG-0753 : un relevé vivant montré (live_view.js) tient lieu du repère écrit dans le vol
    const q = toC(st.actual.lat, nearLon(st.actual.lon, ref)),
      tr = S.trail || [],
      prev = tr.length > 1 ? tr[tr.length - 2] : null,
      hdg = Number.isFinite(+st.actual.trackDeg) ? +st.actual.trackDeg : prev ? MapsRender.trackOf(prev, st.actual) : 0;
    drawPlane(ctx, q, hdg, real, true, PLANE_R);
  }
}
/** Profil : position prévue (cercle) à la distance et à l'altitude prévues, position réelle (point plein). */
export function drawProgressProfile(ctx) {
  const st = progressState(),
    g = S.geo;
  if (!g || !S.prof) return;
  const k = st.pa?.total ? S.prof.total / st.pa.total : st.pp?.total ? S.prof.total / st.pp.total : 0,
    y = ft => g.padT + (g.H - g.padT - g.padB) * (1 - (Math.min(Math.max(ft, g.bottom), g.top) - g.bottom) / (g.top - g.bottom));
  ctx.save();
  if (st.pp && k && st.planned.phase !== 'arrived') {
    const s = st.pp.nm * k,
      alt = st.planned.altFt === 0 ? MapsProfile.at(S.prof, 0).terrain ?? 0 : MapsProfile.at(S.prof, s).alt;
    if (alt != null) {
      ctx.beginPath();
      ctx.arc(MapsProfile.xOf(g, s), y(alt), 6, 0, Math.PI * 2);
      ctx.lineWidth = 2;
      ctx.strokeStyle = S.theme.accent;
      ctx.stroke();
    }
  }
  if (st.pa && k && +st.actual.altFt > 0) {
    ctx.beginPath();
    ctx.arc(MapsProfile.xOf(g, st.pa.nm * k), y(+st.actual.altFt), 6, 0, Math.PI * 2);
    ctx.fillStyle = st.stale ? S.theme.muted : MapsRender.palette(!!S.theme.dark).actual;
    ctx.fill();
  }
  ctx.restore();
}
/** Une marge entre les deux avions et le bord de la vue (px) : le rayon de l'avion, deux fois, et un peu d'air pour le mot « prévu ». */
const FOLLOW_PAD = 2 * PLANE_R + 8;
/** Où « Suivre » centre la carte (SOG-0633, règle de l'ergonome) : le ZOOM ne change jamais ; si l'appareil réel et sa position prévue (le fantôme, « prévu 14:32Z ») tiennent ENSEMBLE dans la vue
 *  au zoom courant, avec une marge, le centre est leur MILIEU ; sinon c'est l'appareil réel, qui a toujours la priorité. [lng, lat], la copie du monde de la vue. */
function followCenter(st) {
  const m = S.map,
    o =
    sheetOverlap(), // SOG-0708 : la part du bas de la carte que la feuille recouvre ne compte pas comme visible : on y centre, on n'y range rien
    at = p => {
      const q = m.unproject([p.x, p.y + o / 2]); // le centre de la part visible (le milieu du cadre, remonté de la moitié de la feuille)
      return [q.lng, q.lat];
    },
    a = {
      lng: nearLon(st.actual.lon, m.getCenter().lng),
      lat: st.actual.lat
    },
    g = st.planned && st.planned.phase !== 'arrived' ? {
      lng: nearLon(st.planned.lon, a.lng),
      lat: st.planned.lat
    } : null;
  if (g) {
    const box = m.getContainer(),
      pa = m.project([a.lng, a.lat]),
      pg = m.project([g.lng, g.lat]);
    if (Math.abs(pa.x - pg.x) <= box.clientWidth - 2 * FOLLOW_PAD && Math.abs(pa.y - pg.y) <= box.clientHeight - o - 2 * FOLLOW_PAD)
      return at({
        x: (pa.x + pg.x) / 2,
        y: (pa.y + pg.y) / 2
      });
  }
  return at(m.project([a.lng, a.lat]));
}
/** « Suivre » : la carte reste centrée sur la position réelle (ou sur le milieu de l'appareil et de son fantôme quand ils tiennent ensemble dans la vue : followCenter) à chaque mise à jour ; un mouvement de
 *  l'utilisateur l'arrête. */
export function setFollow(on) {
  S.follow = on;
  setPressed(S.followBtn, on);
  if (on) {
    S.userMoved = false;
    keep.cam = null; // « Suivre » : le cadrage gardé est oublié
    viewSave();
    progressUpdate();
  }
}
