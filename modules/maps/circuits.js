// V3 maps — les tours de piste VFR d'un terrain, tirés de SA carte VAC sur CE poste (plus d'extracteur : la décision de l'utilisateur, 19 déc. 2026 — la Carte ne lit plus,
// ne dessine plus et ne dit plus rien d'un fichier d'extraction, même déposé ; il n'est ni lu ni effacé). Les sources, par terrain, jamais deux : les TRACÉS RELUS de l'auteur
// (SOG-0889 (a), aerodb.vacTraces), sinon les tracés TROUVÉS par le lecteur (SOG-0957, aerodb.vacFound) ; par piste, les MAINS lues sur la VAC (SOG-0855, aerodb.vacCircuits),
// dessinées en flèches. Un terrain sans tracé relu ni trouvé ne montre que ses mains. Un tracé est dessiné tel que publié (sous-chemins ouverts, jamais joints ni fermés ni
// lissés), avec les flèches que l'auteur a posées, aucune inventée ; sa main, son altitude et sa hauteur sont celles qu'AeroDB donne. Jamais un rectangle inventé sur une
// piste. Tout ce que dit le lanceur est une entrée non fiable : bornes, nombres finis, textes nettoyés.

import {
  isCode
} from '../../frame/lib/adnames.js'; // un code de terrain : l'OACI ou celui de la liste du SIA (« LF354 », une hélistation : SOG-0465)
import {
  S,
  esc,
  tt,
  vrpOn,
  circDrawn,
  vfrNear,
  vfrVrpZoom,
  viewOnlyAd
} from './state.js';
import {
  TX
} from './texts.js';
import {
  schedule
} from './draw.js';
import {
  wantRunways
} from './procs.js'; // B2 (a) : la liste des pistes des vecteurs de seuil, relue avec celle des tours
import {
  fold
} from '../../frame/lib/fold.js'; // le pli de la suite (SOG-0719) : jamais un pli écrit à la main
import {
  plural
} from '../../frame/lib/plural.js';
import {
  proceduresOf
} from '../../frame/lib/flight_path.js'; // SOG-0855 : la piste choisie du vol passe en tête
import {
  paint,
  paintLabel,
  LABEL_FONT,
  labelPlaces,
  arrowHeads,
  headBox,
  traceColor,
  traceInk,
  ARROW_W
} from './lib/trace_paint.js';
import {
  labelAstride,
  segsOf,
  ringsOf,
  farEnd,
  DEPART_RATIO,
  SIGN_PAD,
  SIGN_GAP
} from './lib/label_place.js'; // where the label of a circuit sits on its own track: the sign astride, turned along it, the text beside
import {
  vecFrom,
  rwNo
} from './paint_aids.js'; // le vecteur de seuil tel qu'il est dessiné : sa place réservée avant les étiquettes des tracés
import {
  asideOf,
  chartsLinkHtml,
  stemOf
} from './flight_charts.js';
import {
  keptState
} from '../../frame/lib/kept_charts.js';
import {
  svg as iconSvg
} from '../../frame/lib/icons.js'; // the five signs of the aircraft types (ac-helicopter, ac-plane, ac-glider, ac-tug, ac-microlight)
import {
  reasonWords
} from '../../frame/lib/pdf_cause.js'; // LFRN, état (3) : l'état d'une VAC gardée non lue, sa cause et son geste — la fonction de Cartes, la même sur les trois écrans // SOG-0957 : le lien « Maintenance › Cartes » des cartes non superposables, repris par les causes des tracés trouvés // le style d'un tracé : UNE définition, partagée avec Maintenance › Cartes

const num = (v, lo, hi) => Number.isFinite(+v) && +v >= lo && +v <= hi,
  clean = (v, n) => typeof v === 'string' ? v.replace(/[\u0000-\u001f<>]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n) : '';
const numT = (v, lo, hi) => typeof v === 'number' && num(v, lo,
  hi); // une vraie valeur numérique : null, '', [] et true passeraient pour 0 par Number.isFinite(+v)
/** Les natures d'un tracé, fermées : celles des tracés relus (le champ `kind`) et celles que `vacFound` sert (le champ `nature`, AeroDB chart_candidates.js). */
const NATURES = ['circuit', 'report_route', 'helicopter_route'];

/** SOG-0889 (a) : la réponse d'aerodb.vacTraces(), nettoyée (AeroDB l'a déjà revalidée : ici une seconde garde, la Carte ne dessine jamais ce qu'elle n'a pas borné) :
 *  { state, items: [{ id, kind, aircraft, runways, hand: 'left' | 'right' | '', altitude: { ft, ref: 'AMSL' } | null, height: { ft, ref: 'AAL' } | null, segments: [[{ lat, lon }]],
 *  arrows: [{ lat, lon, az }] }] } ; hors de `ok` ou sans tracé utilisable : aucun item. */
export function tracesSanitize(r) {
  const state = typeof r?.state === 'string' ? clean(r.state, 16) : 'unavailable',
    items = [];
  if (r && typeof r === 'object' && r.state === 'ok' && Array.isArray(r.traces)) {
    for (const t of r.traces.slice(0, 64)) {
      if (!NATURES.includes(t?.kind) || !Array.isArray(t.segments)) continue;
      if (t.chart === 'VACH')
        continue; // SOG-0843 (l'ergonome, 14 déc.) : aucun tracé n'est tiré d'une carte d'hélistation (AeroDB n'en lit pas ; la Carte non plus)
      let n = 0;
      const segments = [];
      for (const sg of t.segments.slice(0, 32)) {
        if (!Array.isArray(sg) || sg.length < 2 || (n += sg.length) > 2000) break;
        const pts = sg.filter(q => Array.isArray(q) && numT(q[1], -90, 90) && numT(q[0], -180, 180)).map(q => ({
          lat: +q[1],
          lon: +q[0]
        }));
        if (pts.length === sg.length) segments.push(pts); // un sous-chemin abîmé n'est pas redessiné « réparé » : il est laissé de côté
      }
      if (!segments.length) continue;
      items.push({
        id: clean(t.id, 96),
        kind: t.kind,
        aircraft: t.aircraft === 'rotary' ? 'rotary' : 'fixed',
        runways: (Array.isArray(t.runways) ? t.runways : []).slice(0, 8).map(x => clean(x, 4)).filter(x => /^[0-9]{2}[LRC]?$/.test(x)),
        hand: t.hand === 'MG' ? 'left' : t.hand === 'MD' ? 'right' : '',
        altitude: Number.isInteger(t.altitudeFt) && numT(t.altitudeFt, 0, 60000) ? {
          ft: t.altitudeFt,
          ref: 'AMSL'
        } : null,
        height: Number.isInteger(t.heightFt) && numT(t.heightFt, 0, 60000) ? {
          ft: t.heightFt,
          ref: 'AAL'
        } : null,
        segments,
        arrows: arrowsOf(t.arrows)
      });
    }
  }
  return {
    state,
    items: state === 'ok' ? items : []
  };
}
/** Lit les tracés relus d'UN terrain une fois par montage (AeroDB : le lanceur de CE poste ; sans lui, ou sans tracé, rien n'est dit). La Carte redessine, et rafraîchit la fiche du
 *  terrain épinglé, seulement quand un tracé arrive. */
/** The arrows of a track as AeroDB serves them, reviewed or found (AeroDB c4e0b001f1: the found ones carry the form of the reviewed), an untrusted input:
 *  [{ at: [lon, lat], azimuth 0–360 from the foot to the tip }] → [{ lat, lon, az }], at most 64, a bad one left aside; none (absent key): []. */
export const arrowsOf = a => (Array.isArray(a) ? a : []).slice(0, 64).filter(x => Array.isArray(x?.at) && numT(x.at[1], -90, 90) && numT(x
  .at[0], -180,
  180) && numT(x.azimuth, 0, 360)).map(x => ({
  lat: +x.at[1],
  lon: +x.at[0],
  az: +x.azimuth
}));
export function loadTraces(icao) {
  if (!isCode(icao) || viewOnlyAd(icao)) return; // un terrain de la vue seulement : ses tracés attendent (state.js VIEW_TRACKS)
  S.traces ||= new Map();
  if (S.traces.has(icao)) return;
  S.traces.set(icao, 'loading');
  const me = S,
    m = S.traces, // la Map de CETTE demande : une Map oubliée entre-temps (remise à null, refaite) ne reçoit pas sa réponse (K2009)
    A = S.ctx?.aerodb;
  Promise.resolve().then(() => typeof A?.vacTraces === 'function' ? A.vacTraces(icao) : {
    state: 'unavailable'
  }).catch(() => ({
    state: 'unavailable'
  })).then(r => {
    if (S !== me || S.traces !== m) return;
    const t = tracesSanitize(r);
    m.set(icao, t);
    // même sans tracé relu : le dessin suivant demande les tracés trouvés (SOG-0957 ; avant, ils attendaient qu'on touche la Carte)
    schedule();
    cardAnswered(icao, me, t.items.length > 0); // D396, la noreg du 19/12 : sans tracé, la place réservée restait vide
  });
}
/** Une lecture du tour de piste d'`icao` a répondu (`me` : l'état de SA demande) : la fiche épinglée se relit quand la réponse la change (`changed`), ET, quelle que soit la
 *  réponse, quand sa ligne du tour de piste l'attendait dans sa place réservée (circSlot, un poste lent) — une réponse qui ne change rien n'en relisait aucune, et la
 *  dernière arrivée laissait la place vide sans un mot (LFRS, 20 déc. 2026 : les circuits `not-read`, les tracés trouvés `none` ; l'ergonome : « un refus muet, interdit »).
 *  UNE règle pour toutes les lectures que circuitLine demande (tracés relus et trouvés, mains, tour écrit, état des cartes, seuils, VAC du poste). */
function cardAnswered(icao, me, changed) {
  if (S !== me || S.vfrPin !== icao || !changed && S.circSlot !== icao) return;
  import('./vfr.js').then(v => S === me && v.refreshAdCard());
}
const TXT_REFS = {
    agl: 'AGL',
    aal: 'AAL',
    amsl: 'AMSL',
    asfc: 'ASFC'
  },
  TXT_AMDT = /^(\d{3}\/20\d\d|NEW)$/,
  TXT_BAD = /[\u0000-\u001f\u007f-\u009f\u200b-\u200f\u2028-\u202e\u2060-\u206f\ufeff]/;
/** SOG-0917 (lot 3) : la réponse d'aerodb.circuitText(), nettoyée (AeroDB l'a déjà revalidée : seconde garde, la fiche n'écrit jamais ce qu'elle n'a pas borné) : { verdict: 'text-side' | 'text-only',
 *  side, noTurn, height (les limites ÉCRITES par l'écrivain unique, window.SogVlimit : l'unité publiée est gardée), others, amdt, quotes: [{ text, page, amdt }] } ; null pour tout le reste (« none » est
 *  le silence, jamais une absence de tour de piste). */
export function circuitTextSanitize(r, icao) {
  const W = window.SogVlimit?.limitText,
    d = r?.state === 'ok' ? r.circuit : null;
  if (typeof W !== 'function' || !d || typeof d !== 'object' || d.icao !== icao || !['text-side', 'text-only'].includes(r.verdict) || d
    .state === 'none') return null;
  const f = d.facts && typeof d.facts === 'object' ? d.facts : {},
    lim = v => v && Number.isInteger(v.value) && v.value >= 1 && v.value <= 99999 && ['m', 'ft'].includes(v.unit) && TXT_REFS[v.ref] ? W(
      `${v.value} ${v.unit.toUpperCase()} ${TXT_REFS[v.ref]}`) : '',
    side = ['north', 'south', 'east', 'west'].includes(f.side) ? f.side : '',
    quotes = [],
    noTurn = lim(f.no_turn_below),
    height = lim(f.height);
  // one field out of its form refuses the WHOLE answer (never a line with the rest): a key we do not know, a side out of the list, a limit that cannot be written
  if (Object.keys(f).some(k => !['side', 'no_turn_below', 'height'].includes(k)) || 'side' in f && !side || 'no_turn_below' in f && !
    noTurn || 'height' in f && !height) return null;
  for (const q of (Array.isArray(d.quotes) ? d.quotes : []).slice(0, 6)) {
    if (typeof q?.text !== 'string' || !q.text || q.text.length > 302 || TXT_BAD.test(q.text) || !Number.isInteger(q.page) || q.page < 1 ||
      q.page > 12 || !TXT_AMDT.test(q.amdt)) return null;
    quotes.push({
      text: q.text,
      page: q.page,
      amdt: q.amdt
    });
  }
  if (!TXT_AMDT.test(d.amdt) || !quotes.length) return null;
  return {
    verdict: side ? 'text-side' : 'text-only',
    side,
    noTurn,
    height,
    others: d.others === true,
    amdt: d.amdt,
    quotes
  };
}
/** Lit le tour de piste ÉCRIT d'UN terrain bosnien une fois par montage (AeroDB : le lanceur de CE poste ; sans lui, ou sans fichier, rien n'est dit) ; la fiche du terrain épinglé est rafraîchie quand il arrive. */
export function loadCircuitText(icao) {
  if (!/^LQ[A-Z]{2}$/.test(icao || '')) return;
  S.circuitTexts ||= new Map();
  if (S.circuitTexts.has(icao)) return;
  S.circuitTexts.set(icao, 'loading');
  const me = S,
    m = S.circuitTexts, // comme loadTraces
    A = S.ctx?.aerodb;
  Promise.resolve().then(() => typeof A?.circuitText === 'function' ? A.circuitText(icao) : {
    state: 'unavailable'
  }).catch(() => ({
    state: 'unavailable'
  })).then(r => {
    if (S !== me || S.circuitTexts !== m) return;
    const t = circuitTextSanitize(r, icao);
    m.set(icao, t);
    cardAnswered(icao, me, !!t);
  });
}
const circuitTextOf = icao => {
  const t = S.circuitTexts?.get(icao);
  return t && t !== 'loading' ? t : null;
};
/** La ligne du tour de piste écrit : les faits (vocabulaire fermé : un CÔTÉ, jamais une main), « autres consignes dans le texte publié » quand le vocabulaire n'a pas tout classé, et pour un texte sans
 *  fait « consigne à lire dans le texte publié » avec le pli OUVERT ; la source dite avec l'amendement de la page lue ; le pli « Texte publié » porte les phrases telles qu'imprimées (en anglais, jamais traduites,
 *  jamais entre guillemets), la page et l'amendement de chacune. Tout est écrit par `esc` (du texte, jamais du balisage). */
function textLine(icao, t) {
  const facts = [t.side ? tt(TX.circuitTextSide[t.side]) : '', t.noTurn ? tt(TX.circuitTextNoTurn, {
      v: t.noTurn
    }) : '', t.height ? tt(TX.circuitTextHeight, {
      v: t.height
    }) : ''].filter(Boolean),
    said = [...facts, ...(!facts.length ? [tt(TX.circuitTextRead)] : t.others ? [tt(TX.circuitTextOthers)] : [])].join(' · ');
  return `<div class="mp-vfr-ctext"><p class="mp-vfr-circ" data-circuit="text" data-circuit-verdict="${t.verdict}"><b>${esc(tt(TX.circuitTextHead))}</b> : ${esc(said)}</p>` +
    `<p class="f-muted">${esc(/^\d{3}\/20\d\d$/.test(t.amdt) ? tt(TX.circuitTextSource, { a: t.amdt }) : tt(TX.circuitTextSourceOnly))}</p>` +
    fold({
      attrs: {
        'data-keep': `ctext:${icao}`
      },
      open: !facts.length,
      title: tt(TX.circuitTextFold),
      body: t.quotes.map(q => `<blockquote class="mp-vfr-quote" lang="en">${esc(q.text)}</blockquote>` +
        `<p class="f-muted">${esc(q.amdt !== t.amdt && /^\d{3}\/20\d\d$/.test(q.amdt) ? tt(TX.circuitTextPage, { p: q.page, a: q.amdt }) : tt(TX.circuitTextPageOnly, { p: q.page }))}</p>`).join('')
    }) + '</div>';
}
/** Les tracés relus d'un terrain ([] sans, ou pas encore lus). */
export const tracesOf = icao => {
  const t = S.traces?.get(icao);
  return t && t !== 'loading' ? t.items : [];
};
/** SOG-0957 (l'ergonome, 18 déc. 2026) : les tracés que le lecteur a TROUVÉS sur la VAC d'un terrain, non relus (aerodb.vacFound, AeroDB f6f3225598 : les pages courantes
 *  calées seulement, en [lon, lat] par le calage de la page), nettoyés — une entrée non fiable : { state, items: [{ id, segments: [[{ lat, lon }, …], …] }] }. Ni genre,
 *  ni piste, ni main, ni avion : le lecteur n'en donne pas, ils sont tous dessinés pareils. Les bornes sont celles du contrat (256 tracés, 512 sous-chemins par tracé,
 *  20 000 points par tracé) ; un sous-chemin abîmé est laissé de côté, jamais « réparé ». */
const RWY_RE = /^(0[1-9]|[12][0-9]|3[0-6])[LRC]?$/,
  ftOf = v => Number.isInteger(v) && v >= 1 && v <= 99999 ? v : null;
/** La cote d'un tracé trouvé sur la carte, en un mot (l'ergonome, 19 déc. 2026) : « 1100 ft (1000) », l'altitude seule « 1100 ft », la hauteur seule « (1000 ft) » ; rien de lu : null. */
export const foundCote = t => t.altitudeFt && t.heightFt ? `${t.altitudeFt} ft (${t.heightFt})` : t.altitudeFt ? `${t.altitudeFt} ft` : t.heightFt ?
  `(${t.heightFt} ft)` : null;
/** L'étiquette d'un tracé sur la Carte (l'ergonome, 19 déc. 2026, A4) : UNE, dans l'ordre rôle · cote, un élément absent se tait — le rôle toujours écrit quand le
 *  lecteur le donne (« départ », « arrivée ») ; puis la cote. Le TYPE n'est plus un mot : c'est un signe (typeSign, peint avant le texte ; l'ergonome et l'utilisateur,
 *  23 déc. 2026). null sans rien. t : { phase } ; cote : un texte ou ''. */
export const traceLabel = (t, cote) => [t.phase === 'departure' ? tt(TX.ptDep) : t.phase === 'arrival' ? tt(TX.ptArr) : '', cote].filter(
  Boolean).join(' · ') || null;

/** Le signe du type d'aéronef d'un tracé (frame/lib/icons.js), selon les types que le lecteur a lus (AeroDB `aircraftTypes`) : UN seul signe, quand tous les types lus en
 *  disent un seul ; « tous », plusieurs signes ou un type inconnu : aucun (le tracé pour tous reste nu). */
const TYPE_SIGN = {
  helicopter: 'ac-helicopter',
  'powered-aircraft': 'ac-plane',
  jet: 'ac-plane',
  turboprop: 'ac-plane',
  glider: 'ac-glider',
  towing: 'ac-tug',
  ultralight: 'ac-microlight'
};
export const typeSign = types => {
  const signs = new Set((Array.isArray(types) ? types : []).map(x => TYPE_SIGN[x] ?? null));
  return signs.size === 1 ? [...signs][0] : null;
};
/** The HTML of a sign for the legend and the sheet (frame/lib/icons.js svg(), 28 px: the tug, 1 × 1.5, 42), inked by the text it stands in; `turn` degrees clockwise (the legend lays the nose to the right: 90). */
export function signHtml(name, turn = 0) {
  const g = signGlyph(name, SIGN_PX_SHEET); // the size said in the style too: the class of the icons (20 px) would win over the attributes
  return g ? iconSvg(name, {
    size: SIGN_PX_SHEET * (SIGN_SCALE[name] || 1)
  }).replace('<svg ', `<svg style="flex:none;vertical-align:middle;width:${g.w}px;height:${g.h}px${g.edge ? `;stroke:currentColor;stroke-width:${+(g.edge / g.k).toFixed(3)};stroke-linejoin:round` : ''}${turn ? `;transform:rotate(${turn}deg)` : ''}" `) : '';
}
/** The sign of a type as the page draws it: the path of its icon (Path2D, even-odd) and the box of its grid, read once from frame/lib/icons.js svg() — the only drawing of the sign.
 *  `size` is the height in px of the grid of 32, as svg(): 22 gives 22 px, the tug (1 × 1.5) 33. { w, h } in px, null for an unknown sign. */
const GLYPHS = new Map();
/** The helicopter is given the weight of the plane (the ergonomist, 24 Dec 2026): its picture (the user's, from icons.js, never redrawn) is fine, a rotor of blades half a pixel wide in a grid
 *  as tall as the others: it is drawn 41/32 larger (the longer side of its box as long as the plane's) and its path gets an edge of its own ink, so that no blade is thinner than 1.5 px. */
export const SIGN_SCALE = {
    'ac-helicopter': 41 / 32
  },
  SIGN_EDGE_PX = {
    'ac-helicopter': 1.2
  };
export function signGlyph(name, size) {
  size *= SIGN_SCALE[name] || 1;
  if (!GLYPHS.has(name)) {
    const s = iconSvg(name, {
        size: 32
      }),
      vb = /viewBox="0 0 ([\d.]+) ([\d.]+)"/.exec(s),
      d = /<path[^>]* d="([^"]+)"/.exec(s);
    GLYPHS.set(name, vb && d ? {
      path: new Path2D(d[1]),
      vw: +vb[1],
      vh: +vb[2]
    } : null);
  }
  const g = GLYPHS.get(name);
  return g ? {
    path: g.path,
    k: size / 32,
    w: g.vw * size / 32,
    h: g.vh * size / 32,
    edge: SIGN_EDGE_PX[name] || 0
  } : null;
}
export const SIGN_PX = 22,
  SIGN_PX_SHEET = 28; // on the track; in the legend and the sheet

/** Is the cote read on a found track impossible? With both values, altitude minus height is the aerodrome's elevation,
 *  within COTE_TOL because VAC cotes are rounded to the hundred. An altitude alone may not lie under the ground. Without the
 *  elevation, only a height above the altitude is impossible. A height alone is never compared. An impossible cote is
 *  dropped, never corrected by a guess. */
const COTE_TOL = 100;

export const coteImpossible = (alt, hgt, elevFt) => {
  const elev = Number.isFinite(elevFt) ? elevFt : null;
  if (alt && hgt) return elev === null ? alt - hgt < -COTE_TOL : Math.abs(alt - hgt - elev) > COTE_TOL;
  return !!alt && elev !== null && alt < elev - COTE_TOL;
};

/** The record of an aerodrome, from the same sources as its position (vfr.js adPos): drawn, read for the view, kept (S.adRecs), a point of the route; null. */
function adRecOf(icao) {
  const code = x => window.MapsRender?.adCode?.(x) || x?.icao,
    drawn = (S.adHits || []).find(h => code(h.a) === icao)?.a,
    listed = (S.data?.data?.aerodromes || []).find(x => code(x) === icao),
    kept = S.adRecs?.get?.(icao);
  return drawn || listed || kept || (S.route?.points || []).find(p => p.id === icao) || null;
}
/** Une hélistation (type HP) : sans rien de lu, elle n'a pas de ligne de tour de piste (l'ergonome, 22 déc. 2026 : « un état sans objet se tait » ; sa carte, la VACH,
 *  est dite dans la liste des cartes). Ce qui est lu d'elle (un tracé relu ou trouvé, des mains, un tour écrit) garde sa ligne : on ne cache jamais un tracé lu. */
const isHeli = icao => adRecOf(icao)?.type === 'HP';
/** The elevation (ft) of an aerodrome, from the same sources as its position (vfr.js adPos); null when unknown. */
export function adElev(icao) {
  const a = adRecOf(icao);
  return a && a.elev !== null && a.elev !== '' && Number.isFinite(+a.elev) ? +a.elev : null;
}

/** Deux légendes d'un même tracé (verticalObservations, AeroDB), de types d'aéronefs différents, qui portent des cotes différentes (l'ergonome, 22 déc. 2026) : la
 *  cote dépend du type, la fiche ne montre aucun nombre et le dit (circuitAltMulti). Une légende sans altitude ni hauteur ne compte pas ; une valeur hors bornes vaut « pas
 *  dite » (la réponse n'est pas fiable). Montrer la cote DU type du vol : la β1. */
export function coteByType(obs) {
  const seen = new Map(); // type (la liste triée) → la cote « altitude|hauteur »
  for (const o of Array.isArray(obs) ? obs.slice(0, 128) : []) {
    const types = Array.isArray(o?.aircraftTypes) ? o.aircraftTypes.filter(x => typeof x === 'string').slice(0, 8).sort().join(',') : '',
      a = ftOf(o?.altitudeFt),
      h = ftOf(o?.heightFt);
    if (!types || (a === null && h === null)) continue;
    seen.set(types, [...(seen.get(types) || []), `${a}|${h}`]);
  }
  const cotes = [...seen.values()];
  return cotes.length > 1 && cotes.some(c => c.some(x => !cotes[0].includes(x)));
}

/** The found tracks for the Map, read from an untrusted answer. elevFt: the aerodrome's elevation (adElev), null when unknown,
 *  so that an impossible cote is dropped here, the one place where cotes are cleaned. */
export function foundSanitize(r, elevFt = null) {
  const state = typeof r?.state === 'string' ? clean(r.state, 16) : 'unavailable',
    items = [];
  if (r && typeof r === 'object' && r.state === 'ok' && Array.isArray(r.traces))
    for (const t of r.traces.slice(0, 256)) {
      if (!Array.isArray(t?.segments)) continue;
      let n = 0;
      const segments = [];
      for (const sg of t.segments.slice(0, 512)) {
        if (!Array.isArray(sg) || sg.length < 2 || (n += sg.length) > 20000) break;
        const pts = sg.filter(q => Array.isArray(q) && numT(q[1], -90, 90) && numT(q[0], -180, 180)).map(q => ({
          lat: +q[1],
          lon: +q[0]
        }));
        if (pts.length === sg.length) segments.push(pts);
      }
      if (!segments.length) continue;
      // maps.16 (l'ergonome, 19 déc. 2026 ; AeroDB, chart_candidates.js served) : ce que le lecteur a lu du tracé, à valeurs fermées (une autre valeur vaut « pas dit ») :
      // la main SEULEMENT quand il en donne une, la phase, la famille — « all » (toutes) à l'encre des aéronefs, l'hélicoptère seul à la sienne, jamais une troisième
      const hand = t.hand === 'MG' ? 'left' : t.hand === 'MD' ? 'right' : null,
        ordered = hand ? handOrder(segments, hand) : null,
        alt = ftOf(t.altitudeFt),
        hgt = ftOf(t.heightFt),
        multi = coteByType(t.verticalObservations), // des cotes selon le type d'aéronef : aucun nombre (ni sur la Carte, ni dans la fiche)
        bad = Array.isArray(t.verticalObservations) && t.verticalObservations.length > 0 ? false : coteImpossible(alt, hgt,
          elevFt); // Structured observations need their own qualified controls, never a global AD elevation.
      items.push({
        id: clean(t.id, 96),
        page: Number.isInteger(t.page) && t.page >= 1 && t.page <= 999 ? t.page : null,
        // ce que le tracé EST, servi par AeroDB : une valeur hors de la liste ou absente (une réponse plus ancienne) vaut « inconnue », jamais un tour
        nature: NATURES.includes(t.nature) ? t.nature : null,
        segments: ordered || segments,
        hand,
        end: !!ordered, // la flèche au bout du tracé : la main donnée ET un sens qui se lit sur le tracé
        arrows: arrowsOf(t.arrows), // les signes de sens LUS sur la carte (AeroDB c4e0b001f1), la forme des relus
        phase: ['departure', 'arrival'].includes(t.phase) ? t.phase : null, // « mixed », « unknown » : aucun mot de rôle
        family: Array.isArray(t.aircraftTypes) && t.aircraftTypes.length === 1 && t.aircraftTypes[0] === 'helicopter' ? 'rotary' :
          'fixed',
        // le type DIT par un signe (l'ergonome et l'utilisateur, 23 déc. 2026 ; AeroDB, chart_candidates.js : all, glider, helicopter, powered-aircraft, towing, ultralight…)
        sign: typeSign(t.aircraftTypes),
        // SOG-0960 (l'ergonome, 18 déc. 2026) : le verdict du pilote est PAR PAGE — une page jugée bonne sert ses tracés `judged: 'good'` (AeroDB, chart_candidates.js), une
        // page jugée fausse n'en sert aucun ; une autre valeur : non jugé
        good: t.judged === 'good',
        // la cote lue par le lecteur (l'ergonome, 19 déc. 2026) : la piste, l'altitude et la hauteur, chacune SEULEMENT quand il la donne, entière et dans ses bornes ;
        // jamais la valeur d'un autre tracé (deux tracés de la même piste gardent chacun la sienne)
        runways: (Array.isArray(t.runways) ? t.runways.slice(0, 4) : []).filter(r => typeof r === 'string' && RWY_RE.test(r)),
        verticalObservations: Array.isArray(t.verticalObservations) ? t.verticalObservations.slice(0, 128).map(o => structuredClone(
          o)) : [],
        altitudeFt: bad || multi ? null : alt,
        heightFt: bad || multi ? null : hgt,
        coteBad: bad,
        coteMulti: multi
      });
    }
  // `seen` (AeroDB 3d73ae1667) : pourquoi la réponse peut être vide, cinq entiers fermés — gardé seulement entier et cohérent, sinon aucun (la fiche ne dit alors rien)
  const sn = r?.seen,
    int = k => Number.isInteger(sn?.[k]) && sn[k] >= 0 && sn[k] <= 9999,
    // `plan` et `unplaced` (AeroDB d636fafbb2, 673ea0bf1b) : absents d'une réponse plus ancienne, 0
    opt = k => sn?.[k] === undefined || int(k),
    seen = sn && typeof sn === 'object' && ['pages', 'calibrated', 'judgedBad', 'traces', 'outside'].every(int) && ['plan', 'unplaced']
    .every(opt) &&
    sn.outside + (sn.unplaced || 0) <= sn.traces ? {
      pages: sn.pages,
      calibrated: sn.calibrated,
      judgedBad: sn.judgedBad,
      traces: sn.traces,
      outside: sn.outside,
      plan: sn.plan || 0,
      unplaced: sn.unplaced || 0
    } : null,
    // les feuilles en cause (le plan d'une page, sans calage), lues à clés FERMÉES : une entrée d'une autre forme est laissée, jamais réparée
    uncalibrated = (Array.isArray(r?.uncalibrated) ? r.uncalibrated.slice(0, 8) : []).filter(u => u && typeof u === 'object' && Object.keys(
        u)
      .length === 3 && /^[0-9a-f]{64}$/.test(u.sha256) && Number.isInteger(u.page) && u.page >= 1 && u.page <= 999 && u.drawing === 'plan')
    .map(u => ({
      sha256: u.sha256,
      page: u.page,
      drawing: 'plan'
    }));
  return {
    state: items.length ? 'ok' : state === 'ok' ? 'none' : state,
    items,
    seen,
    uncalibrated
  };
}
/** maps.16 (l'ergonome, 19 déc. 2026 : « la flèche au bout du tracé, quand le lecteur donne exactement une main ») : le sens d'un tracé trouvé, tiré de la main que le lecteur
 *  donne, jamais deviné — un tour à gauche se parcourt dans le sens inverse des aiguilles d'une montre vu d'en haut, un tour à droite dans l'autre : l'aire signée du tracé
 *  (ses points dans l'ordre, refermé ; la longitude réduite par le cosinus de la latitude) dit dans quel sens ses points vont ; ils sont remis dans le sens de la main, la
 *  flèche du peintre ('end') se pose au bout. null quand le tracé n'a pas d'aire (moins de 5 % de sa boîte : une droite, un trait seul) : aucun sens à dire, aucune flèche. */
function handOrder(segments, hand) {
  const pts = segments.flat(),
    o = pts[0],
    k = Math.cos(o.lat * Math.PI / 180),
    xy = pts.map(p => [(p.lon - o.lon) * k, p.lat - o.lat]),
    xs = xy.map(p => p[0]),
    ys = xy.map(p => p[1]);
  let a = 0;
  xy.forEach((p, i) => {
    const q = xy[(i + 1) % xy.length];
    a += p[0] * q[1] - q[0] * p[1];
  });
  const box = (Math.max(...xs) - Math.min(...xs)) * (Math.max(...ys) - Math.min(...ys));
  if (!(Math.abs(a / 2) > .05 * box)) return null;
  return a > 0 === (hand === 'left') ? segments : segments.map(s => [...s].reverse()).reverse();
}
/** Les états de vacFound qui disent que le travail ne s'est pas fait (le lanceur occupé, absent, une erreur) : redemandés comme une lecture des circuits ratée (VAC_RETRY_MS) ;
 *  les autres (ok, none, absent, refused) sont gardés pour le montage. */
const FOUND_RETRY = new Set(['busy', 'unavailable', 'paired', 'no-launcher']);
/** Lit les tracés trouvés d'UN terrain, pour les terrains montrés seulement et seulement quand il n'a aucun tracé relu (la règle de loadTraces ; circuitVerdict l'appelle) ;
 *  la Carte redessinée et la fiche rafraîchie à l'arrivée. */
function loadFound(icao) {
  if (!isCode(icao) || viewOnlyAd(icao)) return;
  S.found ||= new Map();
  S.foundAsk ||= new Set();
  const had = S.found.get(icao);
  if (S.foundAsk.has(icao) || had && (had === 'loading' || !FOUND_RETRY.has(had.state) || performance.now() - had.at < VAC_RETRY_MS))
    return;
  if (!had) S.found.set(icao, 'loading');
  S.foundAsk.add(icao);
  const me = S,
    m = S.found, // comme loadTraces : la réponse va à la Map de sa demande, jamais à une Map oubliée entre-temps
    ask = S.foundAsk,
    A = S.ctx?.aerodb;
  Promise.resolve().then(() => typeof A?.vacFound === 'function' ? A.vacFound(icao) : {
    state: 'unavailable'
  }).catch(() => ({
    state: 'unavailable'
  })).then(r => {
    if (S !== me) return;
    ask.delete(icao); // la demande n'est plus en vol, même pour une Map oubliée : le dessin suivant redemande
    if (S.found !== m) return;
    const f = {
      ...foundSanitize(r, adElev(icao)),
      at: performance.now()
    };
    m.set(icao, f);
    // 'busy' (AeroDB, 19 déc. 2026 : une page encore refusée après ses redemandes, la réponse ENTIÈRE est 'busy', jamais un 'ok' partiel) : redemandé après VAC_RETRY_MS
    // par une minuterie, sans attendre qu'un geste redessine la Carte ; la redemande passe par le dessin (circuitVerdict → loadFound), pour les terrains encore montrés
    if (f.state === 'busy') setTimeout(() => {
      if (S !== me || S.found !== m || m.get(icao) !== f) return;
      schedule();
      cardAnswered(icao, me, true);
    }, VAC_RETRY_MS + 50);
    if (!f.items.length && !foundCause(icao)) return void cardAnswered(icao, me,
      false); // une cause se dit à la fiche : elle est rafraîchie comme pour des tracés
    schedule();
    cardAnswered(icao, me, true);
  });
}
/** SOG-0957 (l'ergonome, 18 déc. 2026 : « un tracé qui ne vient pas doit dire pourquoi ») : la cause d'un terrain dont la lecture des tracés trouvés n'a RIEN donné, la
 *  première qui s'applique : 'judged' (toutes ses pages VAC ont leurs tracés jugés faux par le pilote ; testé avant 'nocal' : une telle page n'est plus comptée calée),
 *  'nocal' (des pages, aucune calée), 'outside' (des tracés lus, tous hors du cadre calé), 'launcher' (refused, unavailable : la réponse n'est pas venue) ; '' sinon
 *  (rien de lu, pas encore lu, none sans cause, absent, busy, paired, no-launcher : rien n'est dit). */
export function foundCause(icao) {
  const f = S.found?.get(icao);
  if (!f || f === 'loading' || f.items.length || tracesOf(icao).length)
    return ''; // un tracé relu : les trouvés ne sont pas en jeu (lus avant lui, ils sont gardés)
  const s = f.seen;
  if (s?.pages > 0 && s.judgedBad === s.pages) return 'judged';
  // pas calée : des tracés lus, sur une page sans calage, ou dans le plan sans calage (AeroDB 673ea0bf1b). Aucun tracé lu (seen.traces = 0 : une page sans calage
  // n'est jamais lue), la ligne « Tracés trouvés… » serait fausse : rien n'est dit (l'ergonome, 19 déc. 2026, LFRN)
  if (s?.unplaced > 0 || s?.traces > 0 && s.calibrated === 0) return 'nocal';
  if (s?.traces > 0 && s.outside === s.traces) return 'outside';
  return ['refused', 'unavailable'].includes(f.state) ? 'launcher' : '';
}
/** La feuille que désigne la cause « pas calée » : la première d'`uncalibrated` (le plan d'une page) quand des tracés sont dans un plan sans calage ; null sinon (la VAC
 *  entière, aucune feuille désignée). Le lien l'ouvre dans Cartes (SOG-0961, charts_link.js chartsHref : &sha=…&page=…&drawing=plan). */
export function foundCauseSheet(icao) {
  const f = S.found?.get(icao);
  return foundCause(icao) === 'nocal' && f.seen?.unplaced > 0 && f.uncalibrated?.length ? f.uncalibrated[0] : null;
}
/** La ligne de la fiche pour foundCause : une seule, « Maintenance › Cartes » en lien, sur la feuille en cause quand elle est désignée, sinon sur le terrain. */
function foundCauseLine(icao) {
  const why = foundCause(icao),
    sheet = foundCauseSheet(icao);
  if (!why) return '';
  return `<p class="mp-vfr-circ" data-circuit="found-cause" data-found-why="${why}">${why === 'launcher' ? esc(tt(TX.foundCause.launcher)) : chartsLinkHtml(TX.foundCause[why], {
    icao,
    ...(sheet ? {
      sha: sheet.sha256,
      page: sheet.page,
      drawing: sheet.drawing // la feuille plan : Cartes l'ouvre (SOG-0961, &drawing=plan)
    } : {})
  })}</p>`;
}
/** SOG-0957 : la fiche du terrain attend encore la lecture qui peut ajouter une ligne au tour de piste (la cause des tracés trouvés, foundCauseLine) — les tracés relus pas
 *  encore lus, ou, sans tracé relu, les tracés trouvés pas encore lus (une redemande d'un état raté n'est pas attendue). La fiche les attend comme sa section (SOG-0945 :
 *  au plus 1 s, rien ne bouge après la première peinture). */
export function foundWaiting(icao) {
  if (S.circForgot?.has(icao))
    return false; // la fiche déjà peinte, ses réponses redemandées après un clic (circuitsForget) : elle ne se replie pas sur sa tête
  const tr = S.traces?.get(icao);
  if (tr === undefined || tr === 'loading') return true;
  if (tracesOf(icao).length) return false;
  const f = S.found?.get(icao);
  return f === undefined || f === 'loading';
}
/** La ligne du tour de piste attend-elle encore une réponse qui peut la changer : les tracés trouvés (foundWaiting), ou une des lectures que circuitLine a demandées (les
 *  mains lues, le tour écrit, l'état des cartes, les seuils, l'état de la VAC sur ce poste, les tours extraits) ? Tant que oui, la tête de la fiche ne la peint pas : une ligne « non lu » peinte puis retirée faisait remonter tout le corps sans geste (Optimisation, LFRS, 19 déc. 2026 :
 *  peinte à 40–65 ms, retirée à 520–570 ms). Après un clic (circuitsForget), jamais : la fiche déjà peinte ne se replie pas sur sa tête. */
export function circuitWaiting(icao) {
  if (S.circForgot?.has(icao)) return false;
  // une lecture DEMANDÉE et pas encore répondue ('loading'), jamais une lecture que circuitLine n'a pas demandée : un terrain aux tracés relus ne lit pas les tracés trouvés
  // (loadFound n'est pas appelé), et « pas demandé » tenait la ligne en attente pour toujours (D396, la noreg du 19/12 : la ligne jamais peinte). Les tracés relus en
  // attente (S.traces) tiennent la place que tenait « trouvés pas encore demandés » (K2054)
  return [S.traces, S.found, S.vacCirc, S.circuitTexts, S.chartStates, S.rwGeo, S.vacDoc].some(m => m?.get
    ?.(icao) ===
    'loading');
}
/** Les tracés trouvés d'un terrain ([] sans). */
export const foundOf = icao => {
  const f = S.found?.get(icao);
  return f && f !== 'loading' ? f.items : [];
};
/** SOG-0855 : la lecture des circuits sur la VAC de CE poste (aerodb.vacCircuits), nettoyée — une entrée non fiable : { runways: [{ runway, verdict: 'mg' | 'md' | 'two-hands' | 'unread',
 *  hands: ['MG' | 'MD'], preferred: 'MG' | 'MD' | null, rotary: les mains lues sur une ligne d'hélicoptères }], validated, newer } ; null pour tout le reste (pas lue, refusée, une forme inconnue : la réponse ENTIÈRE est refusée, jamais une
 *  piste à demi lue). Les trois états d'une époque du lecteur (l'ergonome, 14 déc. 2026 ; AeroDB 2a5fbbcc0) : `validated: true` = une époque validée, la main dite sans réserve ;
 *  `validated` absent ou faux = lisible, non validée, la main dite « lecture en cours, à vérifier sur la VAC » ; `{ state: 'newer-reader' }` = la VAC lue par un lecteur plus récent que la
 *  suite : aucune main, `newer` (la fiche le dit, jamais « non lu »). */
export function vacCircuitsSanitize(r) {
  if (r?.state === 'newer-reader') return {
    runways: [],
    validated: false,
    newer: true
  };
  if (r?.state !== 'ok' || !Array.isArray(r.runways) || r.runways.length > 24) return null;
  const detailOk = d => d && typeof d === 'object' && Object.keys(d).length === 4 && ['aircraftTypes', 'aircraftBasis', 'altitudeFt',
      'heightFt'
    ].every(k => Object.hasOwn(d, k)) &&
    Array.isArray(d.aircraftTypes) && d.aircraftTypes.length >= 1 && d.aircraftTypes.length <= 8 && d.aircraftTypes.every((x, i) => ['all',
      'glider', 'helicopter', 'jet', 'powered-aircraft', 'towing', 'turboprop', 'ultralight'
    ].includes(x) && (!i || d.aircraftTypes[i - 1] < x)) && ['trace', 'heading', 'none'].includes(d.aircraftBasis) && [d.altitudeFt, d
      .heightFt
    ].every(x => x === null || Number.isInteger(x) && x >= 1 && x <= 100000) &&
    (d.altitudeFt === null || d.heightFt === null || d.heightFt <= d.altitudeFt);
  if (Array.isArray(r.rows) && r.rows.length > 384) return null;
  if ((Array.isArray(r.rows) ? r.rows : []).some(x => Object.hasOwn(x, 'details') && (!Array.isArray(x.details) || !x.details.length || x
      .details.length > 8 || !x.details.every(detailOk)))) return null;
  const out = [],
    seen = new Set(),
    // (d) SOG-0957 : les mains d'une piste lues sur une ligne d'hélicoptères (`rows[].family`, AeroDB 55d60d59db) ; une ligne sans famille, ou une famille inconnue : l'avion
    rotary = new Set((Array.isArray(r.rows) && r.rows.length <= 96 ? r.rows : []).filter(x => x?.family === 'rotary' && typeof x.runway ===
      'string' && [
        'MG', 'MD'
      ].includes(x.hand)).map(x => `${x.runway.trim().toUpperCase().replace(/^RW/, '')}:${x.hand}`));
  for (const w of r.runways) {
    const id = typeof w?.runway === 'string' ? w.runway.trim().toUpperCase().replace(/^RW/, '') : '',
      hands = Array.isArray(w?.hands) ? w.hands : null,
      pref = w?.preferred ?? null;
    if (!/^(0[1-9]|[1-2]\d|3[0-6])[LCR]?$/.test(id) || seen.has(id) || !['mg', 'md', 'two-hands', 'unread'].includes(w.verdict) || !hands ||
      hands.some(h => !['MG', 'MD']
        .includes(h)) || ![null, 'MG', 'MD'].includes(pref)) return null;
    // le verdict et ses mains se tiennent, sinon la réponse est refusée : une main seule, les deux, aucune pour une piste non lue
    const want = {
      mg: ['MG'],
      md: ['MD'],
      'two-hands': ['MG', 'MD'],
      unread: []
    } [w.verdict];
    if ([...new Set(hands)].sort().join() !== [...want].sort().join() || pref && w.verdict !== 'two-hands') return null;
    seen.add(id);
    out.push({
      runway: id,
      verdict: w.verdict,
      preferred: pref,
      rotary: hands.filter(h => rotary.has(`${id}:${h}`)),
      entryDetails: (Array.isArray(r.rows) ? r.rows : []).filter(x => x.runway === id && hands.includes(x.hand)).flatMap(x => (Array
        .isArray(x.details) ? x.details : []).slice(0, 8).map(d => ({
        hand: x.hand,
        ...d
      }))),
      // maps.16 (AeroDB, chart_pages.js) : les tracés dessinés de la VAC qui portent UNE main pour cette piste, { hand, id, page } ; une entrée d'une autre forme est
      // laissée (jamais réparée) — handArrows n'en tire qu'une flèche de moins, jamais une main
      onTrace: (Array.isArray(w.onTrace) ? w.onTrace.slice(0, 64) : []).filter(x => x && ['MG', 'MD'].includes(x.hand) && typeof x
        .id === 'string' && x.id
        .length >= 1 && x.id.length <= 96 && Number.isInteger(x.page) && x.page >= 1 && x.page <= 999).map(x => ({
        hand: x.hand === 'MG' ? 'left' : 'right',
        id: x.id,
        page: x.page
      }))
    });
  }
  return {
    runways: out,
    validated: r.validated === true,
    newer: false
  };
}
/** SOG-0957 : le délai avant de redemander une lecture des circuits ratée (refusée, `obsolete`, non lue, une erreur) — une réponse ratée n'est pas gardée pour tout le montage
 *  (elle peut changer : une relecture de l'atlas, une mise à jour du lanceur), mais elle n'est pas redemandée à chaque dessin non plus (la Carte se redessine plusieurs fois par
 *  seconde quand on la déplace) : au plus quatre demandes par minute et par terrain tant qu'elle rate. */
const VAC_RETRY_MS = 15000;
/** Lit la lecture des circuits de la VAC d'UN terrain : une réponse utilisable (lue, ou lue par un lecteur plus récent) est gardée pour le montage ; une réponse ratée est
 *  redemandée au premier dessin après VAC_RETRY_MS (SOG-0957). À l'arrivée d'une réponse utilisable, la Carte est redessinée (les flèches de main en viennent) et la fiche du
 *  terrain épinglé rafraîchie. */
function loadVacCircuits(icao) {
  if (!isCode(icao) || viewOnlyAd(icao)) return;
  S.vacCirc ||= new Map();
  S.vacCircAt ||= new Map(); // l'heure de la dernière réponse ratée, par terrain
  S.vacCircAsk ||= new Set(); // les terrains dont la demande est en vol
  if (S.vacCircAsk.has(icao) || S.vacCirc.has(icao) && (S.vacCirc.get(icao) !== null || performance.now() - (S.vacCircAt.get(icao) ?? 0) <
      VAC_RETRY_MS)) return;
  if (!S.vacCirc.has(icao)) S.vacCirc.set(icao, 'loading'); // une réponse ratée reste dite telle quelle pendant qu'elle est redemandée
  S.vacCircAsk.add(icao);
  const me = S,
    m = S.vacCirc, // comme loadTraces
    ask = S.vacCircAsk,
    at = S.vacCircAt,
    A = S.ctx?.aerodb;
  Promise.resolve().then(() => typeof A?.vacCircuits === 'function' ? A.vacCircuits(icao) : null).catch(() => null).then(r => {
    if (S !== me) return;
    ask.delete(icao);
    if (S.vacCirc !== m) return;
    const v = vacCircuitsSanitize(r);
    m.set(icao, v);
    if (!v) {
      at.set(icao, performance.now());
      (S.vacCircNot ||= new Set())[r?.state === 'not-read' ? 'add' : 'delete'](icao);
      if (r?.state === 'not-read' && AUTO_WANT.has(icao)) vacAutoSend(icao); // the pilot touched it: its VAC is read now
      return void cardAnswered(icao, me, false); // pas lue (LFRS : `not-read`) : la place réservée dit « non lu »
    }
    AUTO_WANT.delete(icao);
    schedule();
    cardAnswered(icao, me, true);
  });
}
/** Les pistes d'UN terrain (aerodb.runways) : [{ id (sans « RW »), lat, lon (le seuil, null sans lui) }] ; une lecture par montage, la Carte redessinée et la fiche rafraîchie à
 *  l'arrivée (la main réglementaire et les flèches de main en dépendent). `again` (B2 (a), runwaysAgain) : relue même déjà connue — la réponse d'avant reste dessinée
 *  jusqu'à la nouvelle, et une lecture partie avant (S.rwGen) ne l'écrase jamais. */
function loadRunways(icao, again = false) {
  if (!isCode(icao)) return;
  S.rwGeo ||= new Map();
  if (S.rwGeo.has(icao) && !again) return;
  if (!Array.isArray(S.rwGeo.get(icao))) S.rwGeo.set(icao, 'loading');
  const me = S,
    m = S.rwGeo, // comme loadTraces
    gen = ((S.rwGen ||= new Map()).get(icao) || 0) + 1,
    A = S.ctx?.aerodb;
  S.rwGen.set(icao, gen);
  Promise.resolve().then(() => typeof A?.runways === 'function' ? A.runways(icao) : null).catch(() => null).then(w => {
    if (S !== me || S.rwGeo !== m || S.rwGen.get(icao) !== gen) return;
    const seen = new Set(),
      out = [];
    for (const x of (Array.isArray(w) ? w : []).slice(0, 24)) {
      const id = typeof x?.id === 'string' ? x.id.trim().toUpperCase().replace(/^RW/, '') : '';
      if (!/^(0[1-9]|[1-2]\d|3[0-6])[LCR]?$/.test(id) || seen.has(id)) continue;
      seen.add(id);
      const ok = num(x.lat, -90, 90) && num(x.lon, -180, 180);
      out.push({
        id,
        lat: ok ? +x.lat : null,
        lon: ok ? +x.lon : null
      });
    }
    m.set(icao, out);
    if (!out.length) return void cardAnswered(icao, me, false);
    schedule();
    cardAnswered(icao, me, true);
  });
}
/** B2 (a) (l'ergonome, 23 déc. 2026) : les procédures d'un terrain sont arrivées (AeroDB annonce { procedures }) : ses pistes déjà demandées sont relues, sans
 *  autre geste — la première réponse (aucune piste, avant toute lecture) n'est plus gardée tout le montage ; un terrain jamais demandé n'est pas lu ici. */
export function runwaysAgain(icao) {
  if (S?.rwGeo?.has(icao)) loadRunways(icao, true);
  wantRunways([icao], true); // la liste des vecteurs de seuil (procs.js), si elle était demandée
}
const rwysOf = icao => {
  const w = S.rwGeo?.get(icao);
  return Array.isArray(w) ? w : [];
};
/** La piste opposée : 28 → 10, 05L → 23R, 18C → 36C. */
const recip = id => {
  const n = +id.slice(0, 2),
    side = id.slice(2);
  return `${String((n + 17) % 36 + 1).padStart(2, '0')}${{ L: 'R', R: 'L', C: 'C' }[side] || ''}`;
};
/** L'état des cartes d'UN terrain sans VAC lue (aerodb.chartState) : { none: vrai seulement quand AeroDB dit « aucune carte » } ; une lecture par montage. */
function loadChartState(icao) {
  if (!isCode(icao) || viewOnlyAd(icao)) return;
  S.chartStates ||= new Map();
  if (S.chartStates.has(icao)) return;
  S.chartStates.set(icao, 'loading');
  const me = S,
    m = S.chartStates, // comme loadTraces
    A = S.ctx?.aerodb,
    ask = f => Promise.resolve().then(f).catch(() => null);
  ask(() => typeof A?.chartState === 'function' ? A.chartState(icao) : null).then(c => {
    if (S !== me || S.chartStates !== m) return;
    const v = {
      none: c?.verdict === 'none'
    };
    m.set(icao, v);
    cardAnswered(icao, me, v.none);
  });
}
/** LFRN (l'ergonome, 19 déc. 2026 : « jamais rien », une ligne qui dit ce qui manque et le geste) : la VAC d'UN terrain sur CE poste, pour la ligne du tour de piste quand
 *  rien n'est dessiné — { local (le lanceur a répondu : la ligne est due), url (l'adresse de la VAC, chartUrl, ou ''), why } ; why : celui de la liste `unread` d'AeroDB
 *  (chart_unread.js : 'reading', 'failed', 'no-library', 'unread'), ou 'absent' (aucune ligne : pas sur ce poste, ou lue). Une lecture par montage, la fiche rafraîchie à
 *  l'arrivée ; circuitsForget la redemande après un clic. null tant qu'elle n'a pas répondu. */
function loadVacDoc(icao) {
  if (!isCode(icao)) return null;
  S.vacDoc ||= new Map();
  if (!S.vacDoc.has(icao)) {
    S.vacDoc.set(icao, 'loading');
    const me = S,
      m = S.vacDoc, // comme loadTraces
      A = S.ctx?.aerodb,
      ask = f => Promise.resolve().then(f).catch(() => null);
    Promise.all([ask(() => typeof A?.chartsLocal === 'function' ? A.chartsLocal() : null), ask(() => typeof A?.chartUrl === 'function' ? A
      .chartUrl({
        icao,
        kind: 'VAC'
      }) : null), ask(() => typeof A?.chartPages === 'function' ? A.chartPages(icao) : null)]).then(async ([l, u, pages]) => {
      const row = l?.state === 'ok' && Array.isArray(l.unread) ? l.unread.find(x => x?.icao === icao && x.kind === 'VAC') : null,
        // la VAC écartée par la page (setAside : données refusées) : lue par le lanceur, refusée ici — « lecture échouée, données refusées », comme sa ligne de « Cartes »
        aside = !row && typeof u === 'string' && asideOf(pages).has(stemOf(u)),
        why = aside ? 'failed' : ['reading', 'failed', 'no-library', 'unread'].includes(row?.why) ? row.why : 'absent',
        // la bibliothèque PDF absente : sa cause (absent | old | new) dit le geste (pdf_cause.js, par keptState)
        pdf = why === 'no-library' ? (await ask(() => typeof A?.pdfReady === 'function' ? A.pdfReady() : null))?.cause ?? null : null;
      if (S !== me || S.vacDoc !== m) return;
      m.set(icao, {
        local: l?.state === 'ok',
        url: typeof u === 'string' && /^https?:\/\//.test(u) ? u : '',
        why,
        reason: aside ? 'refused-data' : typeof row?.reason === 'string' ? row.reason : '',
        pdf
      });
      cardAnswered(icao, me, true);
    });
  }
  const d = S.vacDoc.get(icao);
  return d === 'loading' ? null : d;
}
/** LFRN (l'ergonome, 19 déc. 2026 : les mains et les tracés trouvés se dessinent dès le clic) : une VAC ouverte par le lanceur (gardée, puis lue) — les réponses gardées du
 *  terrain sont oubliées (mains, tracés relus et trouvés, état des cartes, la VAC du poste) : la Carte les redemande, se redessine, et la fiche épinglée se relit. */
export function circuitsForget(icao) {
  if (!S || !isCode(icao)) return;
  for (const m of [S.vacCirc, S.vacCircAt, S.found, S.traces, S.chartStates, S.vacDoc]) m?.delete(icao);
  (S.circForgot ||= new Set()).add(icao);
  schedule();
  const me = S;
  if (S.vfrPin === icao) import('./vfr.js').then(v => S === me && v.refreshAdCard());
}
/** Une ligne du tour de piste dont la fin « Consultez la VAC. » est le LIEN qui ouvre la VAC par le lanceur (le geste du titre de la VAC dans « Cartes » : gardée, lue, calée ;
 *  ad_charts.js le délègue à openTap) ; le texte nu sans adresse. */
function vacOpenLine(key, why, url, icao, circ = 'unread') {
  const text = tt(key),
    check = tt(TX.circuitVacCheck),
    go = check.replace(/\.$/, '');
  const body = url && text.endsWith(check) ? `${esc(text.slice(0, -check.length))}<a class="mp-fl-open" href="${esc(url)}" data-icao="${esc(icao)}" data-circuit-open target="_blank" rel="noopener noreferrer">${esc(go)}</a>.` : esc(text);
  return `<p class="mp-vfr-circ" data-circuit="${circ}" data-circuit-why="${why}">${body}</p>`;
}
/** LFRN, état (3) (l'ergonome, 19 déc. 2026) : la VAC gardée et non lue — lecture échouée, bibliothèque PDF absente, ou pas encore lue : « Tour de piste non lu pour ce
 *  terrain. », puis l'état de keptState (Cartes, kept_charts.js : la même phrase sur les trois écrans), sa cause et son geste (« Réessayer », « Lire cette carte » : le travail
 *  de relecture d'AeroDB, chartsRetry ; circuitEvents) ; null hors de la liste de keptState. doc.reason : l'échec ; doc.pdf : la cause de la bibliothèque (pdfReady). */
function keptLine(icao, doc) {
  const st = keptState({
    why: doc.why,
    icao,
    kind: 'VAC',
    ...(doc.why === 'failed' && doc.reason ? {
      reason: doc.reason
    } : {})
  }, {
    pdf: doc.pdf
  });
  if (!st) return null;
  const unread = tt(TX.circuitUnread),
    check = tt(TX.circuitVacCheck),
    head = unread.endsWith(check) ? unread.slice(0, -check.length).trim() : unread,
    line = tt(st.line).replace('{s}', `VAC ${icao}`),
    // une raison qui a sa phrase longue (données refusées) : UNE phrase, la longue à la place de la courte (l'ergonome, 19 déc. 2026 : « VAC LFXA : lecture échouée, données de
    // lecture refusées par la suite. ») ; la courte reste sur la ligne de la carte. La majuscule de début gardée en allemand (ses noms)
    long = doc.why === 'failed' && st.cause ? tt(st.cause).replace(/\.$/, '') : '',
    said = long ? line.replace(tt(reasonWords(doc.reason)), S.ctx?.lang?.() === 'de' ? long : long.charAt(0).toLowerCase() + long.slice(
      1)) : line,
    // un geste, une place (l'ergonome, 19 déc. 2026) : il vit sur la ligne de la VAC dans « Cartes » ; ici seulement quand la VAC n'y a pas de ligne (pas d'adresse), et il dit
    // « Lire les cartes » (la ligne ne connaît pas le sha256 de la carte : Sécurisation)
    act = st.gesture && !doc.url ? ` <span class="mp-vfr-circ-act"><button type="button" class="f-btn f-link" data-circuit-retry="${esc(icao)}">${esc(tt(TX.flReadAll))}</button></span>` : '';
  return `<p class="mp-vfr-circ" data-circuit="unread" data-circuit-why="${doc.why}">${esc(head)} ${esc(said)}${st.cause && !long ? ` ${esc(tt(st.cause))}` : ''}${act}</p>`;
}
/** La piste choisie pour le vol sur ce terrain (départ ou arrivée, choisie dans Carburant), sans « RW » ; '' sans elle. */
function flightRunway(icao) {
  const f = S.route?.flight,
    r = f?.route || {},
    p = proceduresOf(f),
    side = String(r.dep || '').toUpperCase() === icao ? p.dep : String(r.arr || '').toUpperCase() === icao ? p.arr : null;
  return typeof side?.rwy === 'string' ? side.rwy.trim().toUpperCase().replace(/^RW/, '') : '';
}
/** SOG-0855 (l'ergonome, 14 déc. 2026) : LA fonction du tour de piste d'un terrain, lue par la fiche (circuitLine) ET par le dessin (drawCircuits) — jamais deux règles.
 *  Les sources, par piste : le tracé relu (SOG-0889), sinon les tracés trouvés (SOG-0957), et les mains de la VAC lue (vacCircuits). Plus de fichier d'extraction (19 déc. 2026).
 *  Rend { read: tracés relus, vac: [{ runway, verdict, preferred }] (les pistes de la VAC lue qu'aucun tracé relu ne couvre, la piste du vol en tête ; [] quand aucune n'est
 *  lue), found: tracés trouvés (seulement sans tracé relu), regulatory: pistes en main gauche réglementaire (SEULEMENT quand AeroDB dit qu'aucune carte n'existe, tout aéronef),
 *  draw: 'read' | 'found' | null }.
 *  La VAC lue ne donne aucun tracé : elle n'est jamais dessinée. */
export function circuitVerdict(icao, vac) {
  loadTraces(icao);
  loadVacCircuits(icao);
  const read = tracesOf(icao),
    covered = new Set(read.flatMap(t => t.runways || [])),
    lv = S.vacCirc?.get(icao),
    rows = lv && lv !== 'loading' ? lv.runways.filter(w => !covered.has(w.runway)) : [],
    first = flightRunway(icao),
    vacRows = rows.some(w => w.verdict !== 'unread') ? [...rows.filter(w => w.runway === first), ...rows.filter(w => w.runway !== first)] :
    [],
    // SOG-0957 (l'ergonome, 18 déc. 2026) : on cède PAR TERRAIN, jamais deux — le tracé relu, sinon les tracés trouvés par le lecteur (lus seulement quand aucun relu n'est
    // venu) ; plus de tour du fichier d'extraction (19 déc. 2026)
    tr = S.traces?.get(icao),
    found = read.length || !tr || tr === 'loading' ? [] : (loadFound(icao), foundOf(icao));
  let regulatory = [];
  if (!vac && !read.length && !found.length) {
    loadChartState(icao);
    loadRunways(icao);
    const c = S.chartStates?.get(icao),
      ids = rwysOf(icao).map(w => w.id);
    if (c && c !== 'loading' && c.none) regulatory = [...ids.filter(r => r === first), ...ids.filter(r => r !== first)];
  }
  return {
    read,
    vac: vacRows,
    allVac: lv && lv !== 'loading' ? lv.runways :
  [], // toutes les pistes de la VAC lue (les flèches : un tracé relu garde la flèche de sa piste)
    found,
    regulatory,
    draw: read.length ? 'read' : found.length ? 'found' : null,
    // les trois états de l'époque du lecteur (vacCircuitsSanitize) : la VAC lue validée (sa main sans réserve), lue par un lecteur plus récent que la suite (aucune main)
    validated: !!(lv && lv !== 'loading' && lv.validated),
    newer: !!(lv && lv !== 'loading' && lv.newer)
  };
}
/** SOG-0958 bis (Cartes, 18 déc. 2026) : le verdict des mains pour un écran où la Carte n'est PAS montée (Maintenance › Cartes) — ses réponses déjà lues, relues par les
 *  mêmes gardes que dans la Carte, sans rien lire de l'état de la Carte (S) : given = { vac : la réponse d'aerodb.vacCircuits(icao), read : celle d'aerodb.vacTraces(icao)
 *  (facultative), theme : { bg, dark } }. Rend ce que les flèches lisent de circuitVerdict : { read, allVac }. */
function givenVerdict(given) {
  const lv = vacCircuitsSanitize(given?.vac),
    tr = tracesSanitize(given?.read ?? {
      state: 'none'
    });
  return {
    read: tr.items,
    allVac: lv?.runways || []
  };
}
/** SOG-0855 (l'ergonome, 14 déc. 2026, « la flèche MD/MG » de l'utilisateur) : les flèches de main d'un terrain, un SYMBOLE de la main lue, jamais un tracé. Par piste, la main de la source la
 *  plus haute : le tracé relu qui la nomme (sa main), sinon la VAC lue ; deux mains : deux flèches pleines (la préférence, `preferred`, se lit sur la fiche : le creux ne dit
 *  que « non relu », l'ergonome, 14 déc. 2026) ; « non lu » ou doute et la main réglementaire : aucune flèche. Chacune dessine le dernier virage, toujours VERS la piste (l'utilisateur, 14 déc. 2026) : partie du côté lu,
 *  elle finit sur l'axe prolongé côté approche, pointée vers le seuil du QFU, derrière son numéro ; sa taille est fixe à l'écran (ARROW px) ; rien aux zooms où la Carte ne dessine pas les pistes (sous le seuil de la compagnie,
 *  S.runwayZoom : la règle de procs.js runwayArrows, le zoom lu à l'échelle de la vue comme draw.js, MapsRender.zoomOf), ni quand la Carte ne dessine pas la piste (ses deux seuils dans S.runways : jamais une position devinée). Rend [{ runway, hand: 'left' | 'right', source: 'read' | 'vac', s: { x, y }, c: { x, y }, e: { x, y } }] : le départ, le point de
 *  contrôle et la pointe de la courbe (ARROW : 22 px de côté et 22 px d'approche), et la famille de la main (`family` : 'fixed' | 'rotary', l'avion par défaut ; SOG-0957 (d)).
 *  SOG-0958 (l'ergonome, 18 déc. 2026) : `runways` — les pistes que l'APPELANT dessine ([{ id, lat, lon }], les deux seuils de chaque piste), pour un autre écran que la Carte
 *  (Maintenance › Cartes) : ses seuils, sans le seuil de zoom de la Carte (l'appelant ne passe que des pistes qu'il dessine) ; absent : celles de la Carte (S.runways), au zoom où
 *  elle les trace. Aucun test de vue ici : l'appelant décide (drawVfr, la vue VFR). `given` (SOG-0958 bis) : un écran où la Carte n'est pas montée passe ses réponses
 *  déjà lues (givenVerdict : { vac, read, theme }) avec ses `runways` ; le peintre ne lit alors rien de l'état de la Carte. */
// ARROW : la queue, de côté puis sur l'axe (22 px : l'utilisateur, 18 déc. 2026, « la flèche TDP doit avoir une queue plus longue », l'ergonome a choisi 22 entre 14, 22 et 30) ;
// BACK : la place de la pointe derrière le seuil, inchangée
const ARROW = 22,
  BACK = 28;
/** The hands that a drawn circuit already shows with its own arrow head, as « runway|hand ». One sign per threshold: the head of
 *  the circuit first, then the hand arrow, then the threshold vector — a second sign of the same hand would only cover the track.
 *  Only a circuit counts (its nature, served by AeroDB for a found track); a departure is never one. */
export function tipHands(icao, V = circuitVerdict(icao, true)) {
  const out = new Set();
  if (!circDrawn()) return out;

  const add = t => {
    for (const r of t.runways || []) out.add(`${r}|${t.hand}`);
  };
  if (V.draw === 'read')
    for (const t of V.read)
      if (t.kind === 'circuit' && t.hand && t.arrows?.length) add(t);
  if (V.draw === 'found')
    for (const t of V.found)
      if (foundShown(t) && t.end && t.hand && t.nature === 'circuit' && t.phase !== 'departure') add(t);
  return out;
}

export function handArrows(icao, toC, runways = null, given = null) {
  const own = Array.isArray(runways);
  if (given && !own) return []; // hors de la Carte, aucune piste à soi : aucune flèche
  if (!given && !circDrawn()) return []; // sur la Carte, la case « Tours de piste VFR » éteinte : aucune main (l'ergonome, 18 déc. 2026)
  if (!own) loadRunways(icao);
  const V = given ? givenVerdict(given) : circuitVerdict(icao, true),
    hands = new Map(),
    // maps.16 « une main, un lieu » (l'ergonome, 19 déc. 2026) : une main que la VAC porte SUR un tracé (onTrace) que la Carte dessine avec sa flèche au bout n'a pas de
    // seconde flèche au bout de la piste ; un tracé non dessiné (une page jugée fausse, un tracé relu qui l'emporte) la laisse au bout de la piste
    // only the head of a circuit counts, as in tipHands: an itinerary is not the sign of a threshold
    onTrace = new Set(!given && V.draw === 'found' && circDrawn() ? V.found.filter(t => foundShown(t) && t.end && t.nature ===
      'circuit' && t.phase !== 'departure').map(t => `${t.page}|${t.id}|${t.hand}`) : []),
    tips = given ? new Set() : tipHands(icao, V);
  for (const t of V.read)
    for (const r of t.runways || [])
      if (t.kind === 'circuit' && (t.hand === 'left' || t.hand === 'right') && !hands.has(r) && !tips.has(`${r}|${t.hand}`)) hands.set(r, {
        source: 'read',
        list: [{
          hand: t.hand,
          family: t.aircraft === 'rotary' ? 'rotary' : 'fixed'
        }]
      });
  for (const w of V.allVac) {
    const there = new Set((w.onTrace || []).filter(x => onTrace.has(`${x.page}|${x.id}|${x.hand}`)).map(x => x.hand));
    for (const hand of ['left', 'right'])
      if (tips.has(`${w.runway}|${hand}`)) there.add(hand);
    const
      list = (w.verdict === 'mg' ? ['left'] : w.verdict === 'md' ? ['right'] : ['left', 'right']).filter(hand => !there.has(hand)).map(
        hand => ({
          hand,
          family: (w.rotary || []).includes(hand === 'left' ? 'MG' : 'MD') ? 'rotary' : 'fixed'
        }));
    if (!hands.has(w.runway) && w.verdict !== 'unread' && list.length) hands.set(w.runway, {
      source: 'vac',
      list
    });
  }
  // les pistes que la Carte DESSINE (procs.js runwayArrows lit S.runways) : une flèche de main n'existe qu'à côté de sa piste dessinée (l'utilisateur, 14 déc. 2026 :
  // « À ce niveau de zoom, on n'est pas censé les voir ») — les deux seuils connus de la Carte, au zoom où elle trace les pistes ; sinon rien
  const drawn = new Map((own ? runways : S.runways?.get(String(icao || '').toUpperCase()) || []).filter(r => Number.isFinite(+r?.lat) &&
      Number.isFinite(+r
        ?.lon)).map(r => [
      String(r.id ?? '').trim().toUpperCase().replace(/^RW/, ''), r
    ])),
    out = [];
  for (const [runway, h] of hands) {
    const a = drawn.get(runway),
      b = drawn.get(recip(runway));
    if (!a || !b) continue;
    const p = toC(+a.lat, +a.lon),
      q = toC(+b.lat, +b.lon),
      len = Math.hypot(q.x - p.x, q.y - p.y);
    // la flèche paraît aux mêmes zooms que les pistes (l'ergonome, 14 déc. 2026) : le zoom de la vue, ses pixels par degré de longitude au seuil
    const zoom = window.MapsRender?.zoomOf?.(Math.abs(toC(+a.lat, +a.lon + .01).x - p.x) * 100);
    if (!own && !(zoom >= S.runwayZoom) || !(len > 0)) continue;
    // u : le sens de l'atterrissage sur ce QFU (du seuil de la piste vers celui de la piste opposée) ; la flèche dessine le DERNIER VIRAGE (l'utilisateur, 14 déc. 2026 :
    // « elles sont toujours « vers » la piste ») : partie du côté de la main (la base), elle tourne sur l'axe prolongé, côté approche, et finit pointée vers le seuil,
    // derrière la place du numéro (BACK px : 11 px derrière le seuil, le cartouche et de l'air)
    const u = {
        x: (q.x - p.x) / len,
        y: (q.y - p.y) / len
      },
      e = {
        x: p.x - u.x * BACK,
        y: p.y - u.y * BACK
      },
      c = {
        x: e.x - u.x * ARROW,
        y: e.y - u.y * ARROW
      };
    for (const {
        hand,
        family
      }
      of h.list) {
      const k = hand === 'left' ? 1 : -1, // la gauche du pilote en finale, à l'écran (y vers le bas) : (u.y, -u.x)
        n = {
          x: u.y * k,
          y: -u.x * k
        };
      out.push({
        runway,
        hand,
        family,
        source: h.source,
        s: {
          x: c.x + n.x * ARROW,
          y: c.y + n.y * ARROW
        },
        c,
        e
      });
    }
  }
  return out;
}
/** Les flèches de main (handArrows ; `runways` : les pistes de l'appelant, SOG-0958), sans test de vue (drawVfr ne l'appelle qu'en vue VFR) : la courbe et sa pointe sur un liseré du fond, toujours pleines (le creux ne dit que « non relu »). Leur couleur est
 *  l'encre de la famille de leur main, la MÊME table que les tracés (trace_paint.js traceColor ; l'ergonome, 18 déc. 2026, SOG-0957 (d)) : l'avion par défaut. */
export function drawHandArrows(ctx, toC, icao, runways = null, given = null) {
  const list = handArrows(icao, toC, runways, given),
    theme = given ? given.theme || {} : S.theme || {}; // le fond et le mode sombre : ceux de l'appelant hors de la Carte (SOG-0958 bis)
  if (!list.length) return;
  ctx.save();
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  ctx.setLineDash([]);
  // E (the ergonomist, 21 Dec 2026, her eye on B+E): the hand arrow is the sign of a circuit where no track is drawn — it follows the circuit's rule, grey for
  // another runway than the flight's (byRunway, sameRunway), and the legend says it; only on the Map (`given`: a caller outside it has no flight)
  const chosen = given ? null : flightRunway(String(icao || '').toUpperCase());
  for (const a of list) {
    const other = !!chosen && !sameRunway(chosen, a.runway);
    if (other) S.lgVfrNow?.add('circ:other');
    const col = other ? traceInk({
        other: true,
        otherInk: theme.muted || null
      }, !!theme.dark) : traceColor(a.family, !!theme.dark),
      ang = Math.atan2(a.e.y - a.c.y, a.e.x - a.c.x),
      tip = [
        [a.e.x + 5 * Math.cos(ang), a.e.y + 5 * Math.sin(ang)],
        [a.e.x - 4 * Math.cos(ang) + 5 * Math.sin(ang), a.e.y - 4 * Math.sin(ang) - 5 * Math.cos(ang)],
        [a.e.x - 4 * Math.cos(ang) - 5 * Math.sin(ang), a.e.y - 4 * Math.sin(ang) + 5 * Math.cos(ang)]
      ],
      curve = () => {
        ctx.beginPath();
        ctx.moveTo(a.s.x, a.s.y);
        ctx.quadraticCurveTo(a.c.x, a.c.y, a.e.x, a.e.y);
      },
      head = () => {
        ctx.beginPath();
        tip.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
        ctx.closePath();
      };
    // le liseré du fond, puis la flèche pleine (trait et pointe de la couleur)
    ctx.strokeStyle = theme.bg;
    ctx.lineWidth = ARROW_W.halo;
    curve();
    ctx.stroke();
    head();
    ctx.lineWidth = 3;
    ctx.stroke();
    ctx.strokeStyle = col;
    ctx.lineWidth = ARROW_W.stroke;
    curve();
    ctx.stroke();
    head();
    ctx.fillStyle = col;
    ctx.fill();
    ctx.strokeStyle = col;
    ctx.lineWidth = 1.4;
    ctx.stroke();
  }
  ctx.restore();
}
/** La ligne de la VAC lue (SOG-0855) : chaque piste et sa main, « non lu » pour une piste que la lecture n'a pas trouvée ; « lecture en cours, à vérifier sur la VAC » tant que
 *  l'époque du lecteur n'est pas validée (`ok` faux), la ligne sans réserve quand elle l'est ; « Consultez la VAC. » quand une piste n'est pas lue. */
function vacLine(rows, ok) {
  // une piste dont une main au moins est lue sur une ligne d'hélicoptères (w.rotary) : chaque main dite seule, la famille sur la sienne — « 03 main gauche · main droite
  // (voilure tournante) » (l'ergonome, 19 déc. 2026 : les mots de la fiche suivent les deux flèches, la noire pour l'avion, la verte pour l'hélicoptère) ; la main préférée d'abord
  const hand = (w, h, i) => `${tt(h === 'MG' ? TX.circuitRwMg : TX.circuitRwMd, {
      r: i ? '' : w.runway
    }).trim()}${w.rotary.includes(h) ? ` (${tt(TX.circuitRotary)})` : ''}`,
    // les mains de la piste, de son verdict (vacCircuitsSanitize ne garde pas `hands` : le verdict les tient)
    hands = w => ({
      mg: ['MG'],
      md: ['MD'],
      'two-hands': ['MG', 'MD']
    } [w.verdict] || []),
    fam = w => (w.preferred ? [w.preferred, ...hands(w).filter(h => h !== w.preferred)] : hands(w)).map((h, i) => hand(w, h, i)).join(
      ' · ');
  // the entries read on the VAC (Codex lot, entryDetails): the types, then the cote, entries apart by « · » (« avion à moteur 1100 ft (1000) · ULM 800 ft (700) »)
  const entriesOf = ds => ds.map(d => [d.aircraftBasis === 'none' ? tt(TX.entryAircraftUnread) : d.aircraftTypes.map(t => tt(({
      glider: TX.traceGlider,
      helicopter: TX.circuitRotary,
      'powered-aircraft': TX.entryPowered,
      ultralight: TX.entryUltralight,
      towing: TX.entryTowing,
      jet: TX.entryJet,
      turboprop: TX.entryTurboprop,
      all: TX.entryAll
    })[t])).join(', '), foundCote(d)].filter(Boolean).join(' ')).filter((v, i, a) => a.indexOf(v) === i).join(' \u00b7 '),
    order = w => w.preferred ? [w.preferred, ...hands(w).filter(h => h !== w.preferred)] : hands(w);
  const baseLine = w => Array.isArray(w.rotary) && w.rotary.length && hands(w).length ? fam(w) : tt(w.verdict === 'mg' ? TX.circuitRwMg : w
    .verdict === 'md' ? TX.circuitRwMd : w.verdict === 'unread' ? TX
    .circuitRwUnread : w.preferred === 'MG' ?
    TX.circuitRwPrefMg : w.preferred === 'MD' ? TX.circuitRwPrefMd : TX.circuitRwBoth, {
      r: w.runway
    });
  // the form follows the content (the ergonomist, 29 Dec 2026): no entry read on any runway, the single line of SOG-0855, unchanged to the sign; as soon as ONE runway carries
  // entries, the head « Tour de piste (lecture en cours, à vérifier sur la VAC) » then ONE line per runway, ALL of them, a runway without entries saying only its hand
  // (« 14 non lu ») — never both forms on one card; « Consultez la VAC. » once, at the end, when a runway is not read
  const check = rows.some(w => w.verdict === 'unread') ? ` ${tt(TX.circuitVacCheck)}` : '';
  if (!rows.some(w => (w.entryDetails || []).length)) {
    const line = tt(ok ? TX.circuitVacLineOk : TX.circuitVacLine, {
      l: rows.map(baseLine).join(' \u00b7 ')
    });
    return `<p class="mp-vfr-circ" data-circuit="vac">${esc(check ? `${line}.${check}` : line)}</p>`;
  }
  // the lines of a runway (the ergonomist, 29 Dec 2026): the hand said ONCE — one hand, « 23 main droite : avion à moteur 1100 ft (1000) · ULM 800 ft (700) »; two hands,
  // ONE line per hand, the same grammar (« 23 main gauche : planeur 1500 ft (1400) », then « 23 main droite : avion à moteur 1100 ft (1000) », the preferred hand first
  // and the preference said on each line when it is read; a hand without entries says its hand only, « 05 main droite, possible »); an entry whose hand is not one of the runway's on « 23 : … » (vacCircuitsSanitize keeps none today: the guard of the form)
  const entryLine = (r, ds) => tt(TX.circuitRwEntries, {
      r,
      e: entriesOf(ds)
    }),
    rwLines = w => {
      const ds = w.entryDetails || [],
        hs = order(w),
        stray = ds.filter(d => !hs.includes(d.hand));
      if (!ds.length) return [baseLine(w)];
      // the preference read stays on the line of each hand (« 23 main gauche, de préférence », « 23 main droite, possible »): an order alone is not read
      const head = h => w.preferred ? tt(h === w.preferred ? TX.circuitHandPref : TX.circuitHandPoss, {
          h: hand(w, h, 0)
        }) : hand(w, h, 0),
        own = hs.length === 1 ? [ds.some(d => d.hand === hs[0]) ? entryLine(baseLine(w), ds.filter(d => d.hand === hs[0])) : baseLine(w)] :
        hs
        .map(h => ds.some(d => d.hand === h) ? entryLine(head(h), ds.filter(d => d.hand === h)) : head(h));
      return stray.length ? [...own, entryLine(w.runway, stray)] : own;
    },
    lines = rows.flatMap(rwLines);
  if (check) lines.push(`${lines.pop()}.${check}`);
  return `<p class="mp-vfr-circ" data-circuit="vac"><span class="mp-vfr-cl">${esc(tt(ok ? TX.circuitVacHeadOk : TX.circuitVacHead))}</span>\n${lines.map(l =>
    `<span class="mp-vfr-cl">${esc(l)}</span>`).join('\n')}</p>`;
}
/** Le geste « Signaler » du désaccord (délégué : la fiche est redessinée) : l'écran Signaler du cadre, prérempli avec le terrain (le pilote le lit, rien ne part sans lui). */
/** Le geste de keptState sur la ligne du tour de piste (« Réessayer », « Lire cette carte ») : la relecture des cartes ouvertes par AeroDB (chartsRetry), le bouton éteint
 *  pendant la demande ; la ligne se relit tout de suite (« calage en cours » pendant la lecture), puis à la fin, avec les mains (circuitsForget). */
function retryTap(e, b) {
  const icao = b.dataset.circuitRetry,
    A = S.ctx?.aerodb,
    me = S;
  e.preventDefault();
  if (!isCode(icao) || typeof A?.chartsRetry !== 'function' || b.disabled) return;
  b.disabled = true;
  const p = Promise.resolve().then(() => A.chartsRetry()).catch(() => null);
  setTimeout(() => S === me && circuitsForget(icao), 400);
  p.then(() => S === me && circuitsForget(icao));
}
/** The automatic reads of the VAC sent in this page session, by « ICAO|sha256 »: 'sent' while in flight, then 'done'. A new cycle is a new file, so a new
 *  sha256: one request per aerodrome and per cycle. A busy launcher is not an answer: the key is dropped and the next touch asks again. Module level,
 *  so a new mount of the Map does not ask again. */
const AUTO_SENT = new Map();

/** The aerodromes touched by the pilot whose circuit read has not answered yet: the automatic read starts when it answers « not read ». */
const AUTO_WANT = new Set();

/** The automatic read of the VAC of an aerodrome the pilot touched or clicked (the user, 20 Dec 2026: « Oui, ainsi que ses procédures »; the
 *  ergonomist's table of the same day). Only for a VAC whose sha256 the page knows (a page of the index) and whose circuits the launcher answers
 *  « not read » (K2114): a VAC never read has no sha256 on the page yet. Nothing offline, nothing without a launcher. Nothing is shown while it
 *  waits (its contract gives no sign of progress): the card stays as it was, its gestures active; at its answer the card reads its lines again in
 *  place (circuitsForget), the words the launcher then gives (read, failed with its cause). */
export function vacAutoRead(icao) {
  if (!isCode(icao) || typeof S?.ctx?.aerodb?.chartsRetry !== 'function' || navigator.onLine === false) return;
  const v = S.vacCirc?.get(icao);
  if (v === null && S.vacCircNot?.has(icao)) return void vacAutoSend(icao);
  if (v === undefined || v === 'loading') AUTO_WANT.add(icao);
}

/** Sends the automatic read of the VAC of `icao`, once its sha256 is read from the index of the pages (chartPages, shared with the card). */
function vacAutoSend(icao) {
  AUTO_WANT.delete(icao);
  const me = S,
    A = S.ctx.aerodb;
  Promise.resolve().then(() => typeof A.chartPages === 'function' ? A.chartPages(icao) : null).catch(() => null).then(read => {
    if (S !== me) return;
    const shas = read?.state === 'ok' && Array.isArray(read.pages) ? read.pages.filter(p => p?.aerodrome === icao && Array.isArray(p
          .genres) && p.genres
        .includes('VAC') && typeof p.sha256 === 'string' && /^[0-9a-f]{64}$/.test(p.sha256)).map(p => p.sha256) : [],
      sha = shas[0],
      key = `${icao}|${sha}`;
    if (!sha || AUTO_SENT.has(key)) return;
    AUTO_SENT.set(key, 'sent');
    Promise.resolve().then(() => A.chartsRetry({
      sha256: sha,
      auto: true
    })).catch(() => null).then(r => {
      if (r?.state === 'busy') return void AUTO_SENT.delete(key);
      AUTO_SENT.set(key, 'done');
      if (S === me) circuitsForget(icao);
    });
  });
}

export function circuitEvents() {
  const el = S.dbodyEl,
    click = e => {
      const again = e.target.closest('[data-circuit-retry]');
      if (again) retryTap(e, again);
    };
  el.addEventListener('click', click);
  return () => el.removeEventListener('click', click);
}
/** Les tours d'un terrain, dessinés (vue VFR : le terrain est de ceux que la couche VFR montre), selon circuitVerdict : le tracé relu, sinon les tracés trouvés ; jamais la
 *  VAC lue (elle ne donne pas de tracé, ses mains sont des flèches) ni la main réglementaire (aucun rectangle inventé), ni un tour schématique (plus d'extracteur, 19 déc. 2026). */
/** La case d'un tracé trouvé (l'ergonome, 31 déc. 2026) : un tracé qui a une phase (départ, arrivée), un itinéraire ou une nature inconnue obéit aux « Points de
 *  report VFR » ; seul un tour de piste sans phase obéit aux « Tours de piste VFR ». */
const foundShown = t => t.phase || t.nature !== 'circuit' ? vrpOn() : circDrawn();

/** Les tracés que la Carte dessine pour un terrain montré, chacun { tr, state, clear } (tr : le tracé du peintre, son étiquette « rôle · type · cote » comprise) —
 *  UNE liste pour les traits (drawCircuits) et pour leurs étiquettes (askTraceLabels). L'ergonome, 20 déc. 2026 (« c'est comme les points de report », son mot du 18/12) :
 *  les mêmes TERRAINS que les points de report (l'appelant ne passe que les terrains montrés, vfr.js vfrShown : l'aperçu, l'épinglé, le départ et l'arrivée en vue VFR),
 *  plus de seconde règle de vue ; chaque couche obéit à SA case : « Tours de piste VFR » (circDrawn) les tours, « Points de report VFR » (vrpOn) les itinéraires relus. */
function mapTraces(icao, V = circuitVerdict(icao, true)) {
  return byRunway(icao, byZoom(icao, boxTraces(icao, V)));
}

/** True when a runway of a track is the flight's runway `chosen` (both without « RW »): the same number, and the same letter when both have one —
 *  « 05 » keeps 05L and 05R; 23R, the same band the other way, is another runway (E, the ergonomist, 21 Dec 2026). */
const sameRunway = (chosen, id) => {
  const a = /^(\d+)([A-Z]?)$/.exec(chosen),
    b = /^(\d+)([A-Z]?)$/.exec(rwNo(id));
  return !!a && !!b && +a[1] === +b[1] && (!a[2] || !b[2] || a[2] === b[2]);
};

/** E (the ergonomist, 21 Dec 2026): when the flight has a runway chosen at this aerodrome (flightRunway), each circuit of ANOTHER runway is drawn in grey — the
 *  existing convention « autre piste » of the threshold vectors (K2117), the same muted ink — and under the circuits of the chosen runway; a track without a runway
 *  (glider, helicopter, an itinerary) does not change. The legend says it (vfr.js circLegendSync, « ● tour d’une autre piste »). */
function byRunway(icao, list) {
  const chosen = flightRunway(String(icao || '').toUpperCase());
  if (!chosen) return list;
  const other = tr => isCircuit(tr) && (tr.runways || []).length > 0 && !tr.runways.some(id => sameRunway(chosen, id)),
    marked = list.map(x => other(x.tr) ? {
      ...x,
      tr: {
        ...x.tr,
        other: true,
        otherInk: S.theme?.muted || null
      }
    } : x);

  // the grey ones first: painted under the circuits of the flight's runway
  return [...marked.filter(x => x.tr.other), ...marked.filter(x => !x.tr.other)];
}

/** A circuit as the Map draws it: thick, the circuit of a runway — never a track with a phase (departure, arrival), whatever its nature. */
const isCircuit = tr => tr.kind === 'circuit' && !tr.phase;

/** A departure without a hand from the reader (the ergonomist, 31 Dec 2026): its sense is read from its ends (farEnd at DEPART_RATIO, 1.5:1) against the
 *  reference point of the aerodrome; the segments ordered in the sense of flight, the far end last, or null when the sense is not known (no head, never a guess). */
function outbound(icao, t) {
  const ad = adRecOf(icao);
  if (t.phase !== 'departure' || t.hand || !Number.isFinite(+ad?.lat) || !Number.isFinite(+ad?.lon)) return null;
  const k = Math.cos(+ad.lat * Math.PI / 180),
    m = p => ({
      x: +p.lon * k * 111320,
      y: +p.lat * 111320
    }), // metres: the degenerate test of farEnd reads one unit
    far = farEnd(m(t.segments[0][0]), m(t.segments.at(-1).at(-1)), m(ad), DEPART_RATIO);
  return far === 1 ? t.segments : far === -1 ? [...t.segments].reverse().map(s => [...s].reverse()) : null;
}

/** C (the ergonomist, 20 Dec 2026, « par zoom »): below the threshold of the runway numbers (vfrNear), no circuit, and the
 *  itineraries and the departure that stay are thin strokes only — no head, no label (her rule of 14 Dec: no arrow where the runway
 *  is not drawn; the wide view of 20 Dec was a knot of black boxes); below the threshold of the reporting points (vfrVrpZoom),
 *  no itinerary either. The same list for the strokes, their labels, their heads and the reserved boxes. */
function byZoom(icao, list) {
  if (!vfrVrpZoom(icao)) return []; // the aerodrome pinned or hovered keeps its itineraries under the threshold (21 Dec 2026)
  if (vfrNear()) return list;
  return list.filter(x => !isCircuit(x.tr)).map(x => ({
    ...x,
    tr: {
      ...x.tr,
      arrows: [],
      label: null,
      sign: null
    }
  }));
}

/** The tracks of an aerodrome that their boxes draw (mapTraces before the zoom). */
function boxTraces(icao, V) {
  const shown = t => t.kind === 'report_route' || t.kind === 'helicopter_route' ? vrpOn() : circDrawn();
  if (V.draw === 'read') // le relu l'emporte sur les trouvés : jamais les deux
    return V.read.filter(shown).map(t => {
      const v = t.altitude || t.height;
      return {
        tr: {
          id: t.id,
          aircraft: t.aircraft,
          kind: t.kind,
          runways: t.runways || [],
          segments: t.segments,
          arrows: t.arrows,
          label: traceLabel({
            aircraft: t.aircraft
          }, t.kind === 'circuit' && v ? `${v.ft} ${v.ref}` : '')
        },
        state: 'reviewed',
        clear: false
      };
    });
  // SOG-0957, SOG-0960 (l'ergonome, 18 déc. 2026) : les tracés trouvés par le lecteur, sans tracé relu ; le verdict PAR PAGE (une page jugée bonne « relu », une page
  // non jugée « à vérifier », une page jugée fausse : rien, AeroDB ne la sert pas) ; le trait PLEIN quel que soit l'état (A1, A5 : l'étiquette du terrain le dit) ;
  // maps.16 : la main du lecteur, une flèche au bout du tracé
  if (V.draw === 'found') return V.found.filter(foundShown).map(t => [t, outbound(icao, t)]).map(([t, out]) => ({
    tr: {
      id: t.id,
      aircraft: t.family,
      kind: t.nature, // la nature servie par AeroDB ; inconnue (null) : jamais le trait épais d'un tour
      phase: t.phase,
      sign: t.nature === 'circuit' ? t.sign : null, // the aircraft-type sign: a traffic pattern only, never an itinerary
      runways: t.runways,
      segments: out || t.segments,
      // the arrows READ on the chart, drawn as those of a reviewed track; none read: the head at the end (the hand, or the departure's sense). Never both: the
      // head 'end' is inferred, it gives way to what the chart prints (the ergonomist, 31 Dec 2026)
      arrows: t.arrows?.length ? t.arrows : t.end || out ? 'end' : [],
      label: traceLabel(t, foundCote(t) || '')
    },
    state: t.good ? 'reviewed' : 'unreviewed',
    clear: true // l'ergonome, 18 déc. 2026 : la pointe recule, entière et dégagée des numéros de piste (draw.js S.rwClear)
  }));
  return [];
}
export function drawCircuits(ctx, toC, icao, under = false, part = 'all') {
  const V = circuitVerdict(icao, true),
    theme = {
      bg: S.theme?.bg,
      dark: !!S.theme?.dark
    },
    // la légende des tracés VFR (vfr.js circLegendSync) : ce que CE tracé met à l'écran — son épaisseur, son encre, son type écrit, son état
    lg = (t, state) => {
      const L = S.lgVfrNow;
      if (!L) return;

      // each line of the legend goes under the box that draws its mark: circuits under « Tours de piste VFR », itineraries and
      // the tracks with a phase (departure, arrival) under « Points de report VFR » (vfr.js circLegendSync)
      const g = isCircuit(t) ? 'circ' : 'vrp';
      L.add(`${g}:${isCircuit(t) ? 'circuit' : t.phase === 'departure' ? '' : 'itinerary'}`);
      L.add(`${g}:ink:${t.phase === 'departure' ? 'departure' : t.aircraft === 'rotary' ? 'rotary' : 'fixed'}`);
      if (t.sign) L.add(`${g}:sign:${t.sign}`);
      L.add(`${g}:state:${state}`);
      if (t.other) L.add(`${g}:other`);
      L.delete(`${g}:`);
    };
  // les tracés trouvés (draw : found) sont peints DESSOUS, et rien d'autre à ce tour (under : drawVfr appelle avant les séquences) : une séquence lue qui en double un reste
  // dessus (le trié l'emporte ; aucun identifiant commun n'est servi, AeroDB, 18 déc. 2026 — la limite est écrite dans la SPEC, § 16)
  if (under !== (V.draw === 'found')) return;
  for (const {
      tr,
      state,
      clear
    }
    of mapTraces(icao, V)) {
    lg(tr, state);
    // l'étiquette n'est pas peinte ici : demandée à la passe de collision (askTraceLabels), peinte par-dessus tous les traits (paintTraceLabels)
    paint(ctx, toC, {
      ...tr,
      label: null
    }, {
      state,
      theme,
      clear: traceClear(S.trkCuts?.get(icao) || [], clear),
      part // D (the ergonomist, 20 Dec 2026): the strokes under the runways and the route, the heads above (vfr.js drawVfr)
    });
  }
}
/** The line a track is measured from to place its label (trace_paint.js labelPlaces): the axis of its runway as the Map draws it (both
 *  thresholds known, S.runways), else a line through the aerodrome `ad` (px) along the longest branch of the track; null without either. */
function traceAxis(toC, icao, tr, ad) {
  const list = S.runways?.get(String(icao || '').toUpperCase()) || [],
    end = id => list.find(r => String(r?.id ?? '').trim().toUpperCase().replace(/^RW/, '') === id && Number.isFinite(+r.lat) && Number
      .isFinite(+r.lon));
  for (const id of tr.runways || []) {
    const a = end(id),
      b = end(recip(id));
    if (!a || !b) continue;
    const p = toC(+a.lat, +a.lon),
      q = toC(+b.lat, +b.lon),
      len = Math.hypot(q.x - p.x, q.y - p.y);
    if (len > 0) return {
      x: p.x,
      y: p.y,
      ux: (q.x - p.x) / len,
      uy: (q.y - p.y) / len
    };
  }
  return ad ? {
    x: ad.x,
    y: ad.y,
    ux: null,
    uy: null
  } : null;
}

/** Les étiquettes des tracés d'un terrain montré, demandées à LA passe de collision de la Carte (l'ergonome, 20 déc. 2026 : « la cote doit se lire » ; vfr.js vfrTags,
 *  le crochet adTags de render.js, rang « runway » : après les noms des terrains et les numéros de piste, qui gardent leur place) : la première place libre autour
 *  de la branche la plus longue (trace_paint.js labelPlaces) ; aucune place : l'étiquette se tait (la fiche dit la cote). Les places prises sont gardées
 *  (S.trkLab) et peintes après tous les traits (paintTraceLabels). */
export function askTraceLabels(ctx, toC, icao, pl, ad = null) {
  const shown = mapTraces(icao);
  for (const {
      tr
    }
    of shown) {
    const sg = tr.sign ? signGlyph(tr.sign, SIGN_PX) : null,
      at = (tr.label || sg) && labelPlaces(ctx, toC, tr, tr.label || ' ', traceAxis(toC, icao, tr, ad));
    if (!at) continue;
    const circuit = tr.kind === 'circuit';
    if (circuit) labelAstride(ctx, toC, tr, at, sg, shown.filter(o => o.tr !== tr).map(o => ({
      segs: segsOf(toC, o.tr),
      rings: ringsOf(toC, o.tr)
    })), ad);
    if (!at.boxes.length) continue; // no place on the visible part of its track: nothing
    const spec = at.boxes;
    MapsRender.kit.ask(pl, {
      layer: 'points',
      rank: 'runway',
      key: `trklab:${icao}:${tr.id}`,
      offBands: true, // never on a runway band, whatever the runway (B, the ergonomist, 21 Dec 2026; the pass: aero_symbols.js)
      anchor: at.anchor,
      boxes: at.boxes,
      paint: r => (S.trkLab ||= []).push({
        r,
        // which place the pass kept: the sign alone, or the text on the left
        spec: spec.reduce((m, b) => !m || Math.abs(b.x0 - r.x0) + Math.abs(b.y0 - r.y0) < Math.abs(m.x0 - r.x0) + Math.abs(m.y0 - r
          .y0) ? b : m, null),
        text: tr.label || '',
        tr
      })
    });
  }
}
/** Peint une étiquette à signe dans sa place : le fond de la carte, le signe à gauche (22 px de haut, droit : jamais tourné avec le tracé), puis le texte, à l'encre du tracé. */
function paintSigned(ctx, r, text, tr, theme, spec = null) {
  const sg = signGlyph(tr.sign, SIGN_PX),
    ink = traceInk(tr, !!theme.dark),
    cy = (r.y0 + r.y1) / 2;
  if (!sg) return paintLabel(ctx, r, text, tr, theme);
  const left = !!spec?.left,
    bare = !!spec?.bare,
    rot = spec?.rot || 0,
    sw = spec?.sgw ?? sg.w, // the width of the box of the sign, turned
    sx = left ? r.x1 - SIGN_PAD - sw : r.x0 + SIGN_PAD,
    px = sx + sw / 2;
  ctx.save();
  // the TEXT keeps its background to stay readable; the SIGN has none (the user and the ergonomist, 23 Dec 2026: « en transparence, les symboles »): it sits right on its
  // track, seen on both sides, in its ink only (no plate, no pale edge)
  if (text && !bare) {
    ctx.globalAlpha = .88;
    ctx.fillStyle = theme.bg || '#ffffff';
    const x0 = left ? r.x0 : sx + sw + 1,
      x1 = left ? sx - 1 : r.x1;
    ctx.fillRect(x0, cy - 7.5, x1 - x0, 15);
    ctx.globalAlpha = 1;
  }
  ctx.save();
  ctx.translate(px, cy);
  ctx.rotate(rot);
  ctx.translate(-sg.w / 2, -sg.h / 2);
  ctx.scale(sg.k, sg.k);
  ctx.fillStyle = ink;
  ctx.fill(sg.path, 'evenodd');
  if (sg.edge) {
    // the full weight of a fine picture: an edge of its own ink (never a pale one)
    ctx.lineJoin = 'round';
    ctx.lineWidth = sg.edge / sg.k;
    ctx.strokeStyle = ink;
    ctx.stroke(sg.path);
  }
  ctx.restore();
  if (text && !bare) {
    ctx.fillStyle = ink;
    ctx.font = LABEL_FONT;
    ctx.textAlign = left ? 'right' : 'left';
    ctx.textBaseline = 'middle';
    ctx.fillText(text, left ? sx - SIGN_GAP : sx + sw + SIGN_GAP, cy + .5);
  }
  ctx.restore();
}
/** Les traits des tracés VFR dessinés d'un terrain, en segments de la vue [{ a, b }] : un numéro de piste ne se pose jamais dessus (paint_aids.js numPlaces, w.avoid ;
 *  l'ergonome, 20 déc. 2026, K2116). Les mêmes tracés que le dessin (mapTraces). */
export function traceStrokes(toC, icao) {
  const out = [];
  for (const {
      tr
    }
    of mapTraces(icao))
    for (const sg of tr.segments || []) {
      const q = (Array.isArray(sg) ? sg : []).map(p => toC(p.lat, p.lon)).filter(p => p && Number.isFinite(p.x) && Number.isFinite(p.y));
      for (let i = 1; i < q.length; i++) out.push({
        a: q[i - 1],
        b: q[i]
      });
    }
  return out;
}
/** Les flèches d'un terrain montré, réservées dans LA passe AVANT les étiquettes des tracés (vfr.js vfrTags ; l'ergonome, 20 déc. 2026 : « la main est l'information
 *  première du tour de piste : les flèches des mains sont des boîtes réservées dans la passe, comme les cartouches ; une étiquette cède devant une flèche, jamais
 *  l'inverse ») : chaque vecteur de seuil de ses pistes (S.rwNow, draw.js ; paint_aids.js vecFrom : la flèche verte de la piste de départ choisie en est un), chaque
 *  flèche de main (handArrows : sa courbe et sa pointe), chaque pointe posée sur un tracé dessiné (trace_paint.js arrowHeads, la pointe 'end' reculée devant les
 *  numéros de piste comme au dessin : S.rwClear). Rien n'est peint ici : la place est prise (force 'reserve'). Rend les boîtes réservées. */
const ptsBox = (pts, pad) => ({
  x0: Math.min(...pts.map(p => p.x)) - pad,
  x1: Math.max(...pts.map(p => p.x)) + pad,
  y0: Math.min(...pts.map(p => p.y)) - pad,
  y1: Math.max(...pts.map(p => p.y)) + pad
});

/** The box of each threshold vector still drawn for an aerodrome, as painted (head, tail, wings) with 2 px of air. */
function vectorBoxes(ctx, icao) {
  const boxes = [];
  ctx.save();
  ctx.font = '700 11px Arial,sans-serif';
  for (const w of (S.rwNow || []).filter(w => w.icao === icao && !w.noVec)) {
    // le vecteur tel qu'il est peint (paint_aids.js paintRunways : la pointe et ses ailes, le liseré), 2 px d'air : la boîte ne mord plus sur la place du numéro de SA piste,
    // juste devant la pointe (élargie de 7 px, elle la prenait : « 23 » chassé de son seuil, K2116)
    const v = vecFrom(w, Math.max(16, ctx.measureText(w.name).width + 8)),
      h = 5 + (w.lw || 2),
      base = {
        x: v.head.x - v.ux * h,
        y: v.head.y - v.uy * h
      },
      wing = h * .55 + 1.5;
    boxes.push(ptsBox([v.head, v.tail, {
      x: base.x - v.uy * wing,
      y: base.y + v.ux * wing
    }, {
      x: base.x + v.uy * wing,
      y: base.y - v.ux * wing
    }], 2));
  }
  ctx.restore();
  return boxes;
}

/** Where the tracks of an aerodrome are interrupted: around each hand arrow and each threshold vector still drawn, so that an
 *  arrow and a track never cover each other (the circuit of the arrow's own runway already took its place: tipHands). The
 *  rectangles carry `cut`: the painter does not stroke inside them, and a head never falls there (trace_paint.js headAt). */
export function signCuts(ctx, toC, icao) {
  const hands = handArrows(icao, toC).map(a => ptsBox([a.s, a.c, a.e], 3));
  return [...vectorBoxes(ctx, icao), ...hands].map(r => ({
    ...r,
    cut: true
  }));
}

/** The rectangles a track of the aerodrome keeps clear of: the runway numbers for a found track's head (`numbers`), and the
 *  cuts around the arrows for every track. */
const traceClear = (cuts, numbers) => [...(numbers ? S.rwClear || [] : []), ...cuts];

export function reserveTraceArrows(ctx, toC, icao, pl) {
  const boxes = vectorBoxes(ctx, icao),
    cuts = signCuts(ctx, toC, icao);
  for (const a of handArrows(icao, toC)) boxes.push(ptsBox([a.s, a.c, a.e], 7));
  for (const {
      tr,
      clear
    }
    of mapTraces(icao))
    for (const h of arrowHeads(toC, tr, traceClear(cuts, clear))) boxes.push(headBox(h.x, h.y));
  boxes.forEach((b, i) => MapsRender.kit.ask(pl, {
    layer: 'points',
    rank: 'runway',
    key: `trkarrow:${icao}:${i}`,
    anchor: {
      x: (b.x0 + b.x1) / 2,
      y: (b.y0 + b.y1) / 2
    },
    boxes: [b],
    force: 'reserve'
  }));
  return boxes;
}
/** Les étiquettes des tracés, aux places que la passe leur a données, PAR-DESSUS tous les traits (draw.js, après drawVfr). */
export function paintTraceLabels(ctx) {
  const theme = {
    bg: S.theme?.bg,
    dark: !!S.theme?.dark
  };
  for (const L of S.trkLab || []) L.tr.sign ? paintSigned(ctx, L.r, L.text, L.tr, theme, L.spec) : paintLabel(ctx, L.r, L.text, L.tr,
    theme);
}
/** Les lignes de la fiche pour les tracés relus : la source (« relu sur la VAC »), la main, la piste, l'altitude et la hauteur publiées ; une ligne par tracé, les lignes identiques une seule fois. */
function readLines(items) {
  const lines = new Set();
  for (const t of items.slice(0, 16)) {
    const head = t.kind === 'report_route' ? tt(TX.circuitReadRoute) : t.kind === 'helicopter_route' ? tt(TX.circuitReadHeli) : t.hand ? tt(
      TX
      .circuitReadHand, {
        h: t.hand === 'right' ? tt(TX.circuitRight) : tt(TX.circuitLeft)
      }) : tt(TX.circuitReadNoHand);
    lines.add(`<p class="mp-vfr-circ" data-circuit="read" data-circuit-kind="${t.kind}">${esc(head)}${t.runways.length ? ` · ${esc(tt(TX.circuitRunways, { r: t.runways.join(', ') }))}` : ''}${t.kind === 'circuit' && t.altitude ? ` · ${esc(tt(TX.circuitAlt, { a: `${t.altitude.ft} ${t.altitude.ref}` }))}` : ''}${t.kind === 'circuit' && t.height ? ` · ${esc(tt(TX.circuitHeight, { a: `${t.height.ft} ${t.height.ref}` }))}` : ''}${t.aircraft === 'rotary' && t.kind === 'circuit' ? ` · ${esc(tt(TX.circuitRotary))}` : ''}</p>`);
  }
  return [...lines].join('');
}
/** Les lignes de la fiche pour les tracés TROUVÉS (l'ergonome, 19 déc. 2026) : le modèle exact de la ligne d'un tracé relu (mêmes champs, même ordre), « lu » au lieu de
 *  « relu » ; la main et la piste seulement si le lecteur les donne ; l'altitude et la hauteur lues, en pieds, sans référence ; le type : un signe de 28 px (signHtml), jamais un mot ;
 *  « à vérifier » n'est pas répété (l'étiquette du terrain le dit). Une ligne par tracé, les lignes identiques une seule fois.
 *  A track whose cote was impossible says none; the first such line ends with « Consultez la VAC. », once per aerodrome,
 *  a link to the VAC when it has an address (as vacOpenLine), so the pilot reads the cote on the chart itself. */
function foundLines(icao, items) {
  const check = tt(TX.circuitVacCheck);
  const url = items.some(t => t.coteBad) ? loadVacDoc(icao)?.url : null;
  const link = `<a class="mp-fl-open" href="${esc(url)}" data-icao="${esc(icao)}" data-circuit-open target="_blank" rel="noopener noreferrer">`;
  const vac = url ? `${link}${esc(check.replace(/\.$/, ''))}</a>.` : esc(check);

  // the lines grouped by their sort and what they say: the same line said once, the number before it when it stands
  // for several tracks with nothing of their own (the ergonomist, 20 Dec 2026, F: « une ligne qui n'a rien à dire de plus qu'une autre
  // n'est pas écrite deux fois »)
  const groups = new Map();
  let toSay = items.some(t => t.coteBad);
  for (const t of items.slice(0, 16)) {
    const route = t.nature === 'report_route' || t.nature === 'helicopter_route',
      kind = route ? (t.nature === 'helicopter_route' ? 'heli' : 'route') : t.hand ? `hand:${t.hand}` : 'circuit',
      parts = [
        t.runways.length ? tt(TX.circuitRunways, {
          r: t.runways.join(', ')
        }) : '',
        t.altitudeFt ? tt(TX.circuitAlt, {
          a: `${t.altitudeFt} ft`
        }) : '',
        t.heightFt ? tt(TX.circuitHeight, {
          a: `${t.heightFt} ft`
        }) : '',
        // the role only as the reader READ it, never a default one (the ergonomist, 20 Dec 2026, F)
        t.phase === 'departure' ? tt(TX.ptDep) : t.phase === 'arrival' ? tt(TX.ptArr) : '',
      ].filter(Boolean).map(esc),
      sign = !route && t.nature === 'circuit' ? t.sign :
      null, // the type of the track is a sign, 28 px, after the words of the line (no word of a type)
      bad = t.coteBad && toSay;
    if (t.coteBad) toSay = false;
    const key = `${kind}|${parts.join('|')}${sign ? `|${sign}` : ''}${bad ? '|vac' : ''}`,
      g = groups.get(key) || groups.set(key, {
        kind,
        hand: t.hand,
        parts: bad ? [...parts, vac] : parts,
        sign,
        n: 0
      }).get(key);
    g.n++;
  }
  const lang = S.ctx.lang?.() || 'fr',
    HEAD = {
      circuit: [TX.circuitFoundNoHand, TX.circuitFoundNoHandN],
      route: [TX.circuitFoundRoute, TX.circuitFoundRouteN],
      heli: [TX.circuitFoundHeli, TX.circuitFoundHeliN]
    };
  // the bare pieces of a circuit's line (nothing read: no hand, runway, cote, role or type) are no circuits (the ergonomist, 20 Dec 2026, F amended: « ce ne sont
  // pas des tours »): ONE line in the singular whatever their number, and none when another line of a circuit of the aerodrome says something read; the number
  // stays for tracks that say the same thing READ
  const bare = g => g.kind === 'circuit' && !g.parts.length && !g.sign,
    said = [...groups.values()].some(g => g.kind.startsWith('hand:') || g.kind === 'circuit' && g.parts.length);
  return [...groups.values()].filter(g => !bare(g) || !said).map(g => {
    const n = bare(g) ? 1 : g.n,
      head = g.kind.startsWith('hand:') ? tt(TX.circuitFoundHand, {
        h: g.hand === 'right' ? tt(TX.circuitRight) : tt(TX.circuitLeft)
      }) : tt(n > 1 ? plural(lang, n, HEAD[g.kind]) : HEAD[g.kind][0], {
        n
      });
    return `<p class="mp-vfr-circ" data-circuit="found">${esc(head)}${g.parts.map(p => ` · ${p}`).join('')}${g.sign ? ` ${signHtml(g.sign)}` : ''}</p>`;
  }).join('');
}

/** « Altitude du tour de piste non lue. Consultez la VAC. » (l'ergonome, 19 déc. 2026) : UNE fois par terrain, quand un tour de piste y est montré (des mains lues ou un tracé)
 *  et qu'aucune cote ne lui est connue (ni d'un tracé relu, ni d'un tracé trouvé) ; jamais une fois par piste, jamais sous la main réglementaire (aucune carte à consulter). */
function altUnreadLine(icao, V, said) {
  const circ = V.read.filter(t => t.kind === 'circuit');
  if (!circ.length && !V.found.length && !V.vac.length) return '';
  // an impossible cote was read, and its track's line already sends the pilot to the VAC: « non lue » would be false
  // des cotes selon le type d'aéronef (coteByType) : la cote a été lue, elle n'est pas une ; jamais « non lue », jamais un nombre (l'ergonome, 22 déc. 2026)
  if (V.found.some(t => t.coteMulti)) return `<p class="mp-vfr-circ" data-circuit="alt" data-circuit-alt="multi">${esc(tt(TX.circuitAltMulti))}</p>`;
  // a cote read on an entry of the VAC (entryDetails of the rows of V.vac) is a cote known too: « non lue » under it would contradict the line (the relay, 29 Dec 2026)
  if (circ.some(t => t.altitude || t.height) || V.found.some(t => t.altitudeFt || t.heightFt || t.coteBad) || V.vac.some(w => (w
      .entryDetails || []).some(d =>
      d.altitudeFt || d.heightFt))) return '';
  // « Consultez la VAC. » une fois par terrain (l'ergonome, 20 déc. 2026) : déjà dit par une ligne au-dessus (les mains lues, une piste « non lu »), la phrase s'arrête avant
  const check = tt(TX.circuitVacCheck),
    alt = tt(TX.circuitAltUnread);
  if (said.includes(esc(check.replace(/\.$/, ''))) && alt.endsWith(check))
    return `<p class="mp-vfr-circ" data-circuit="alt">${esc(alt.slice(0, -check.length).trim())}</p>`;
  return vacOpenLine(TX.circuitAltUnread, 'alt', loadVacDoc(icao)?.url, icao, 'alt');
}
/** La ligne du tour de piste dans le contenu du terrain, lue dans circuitVerdict (SOG-0855) : une ligne par source — les tracés relus, la VAC lue (les pistes qu'ils ne couvrent
 *  pas) ; sans rien de tout cela : la carte VAC du terrain (`vac`) n'est pas lue : la main gauche réglementaire si AeroDB dit qu'aucune carte n'existe, sinon rien ; lue : son
 *  état (« non lu », lue par un lecteur plus récent, gardée et non lue). Plus rien d'un fichier d'extraction (19 déc. 2026). */
export function circuitLine(icao, vac) {
  // SOG-0957 : les tracés trouvés non dessinés disent pourquoi, sous les lignes du tour de piste (seulement sans tracé relu : la lecture n'est faite que dans ce cas)
  const said = circuitLines(icao, vac);
  return said + altUnreadLine(icao, circuitVerdict(icao, vac), said) + foundCauseLine(icao);
}
/** La phrase de la place réservée selon ce qui est SU (l'ergonome, 20 déc. 2026) : la question des circuits posée au lanceur et sans réponse passé le délai de la place
 *  (vfr.js circLate) — « Tracés de la VAC : pas reçus du lanceur. » (foundCause.launcher), jamais « non lu », un fait que la fiche ne connaît pas ; sans bouton : la question se
 *  repose seule (VAC_RETRY_MS). Elle ne se dit que du terrain dont la place a passé son délai : après un clic (circuitsForget), des lectures en vol ne disent rien. */
const circuitMute = icao => S.circLate === icao && S.vacCirc?.get(icao) === 'loading',
  launcherLine = () => `<p class="mp-vfr-circ" data-circuit="unread" data-circuit-why="launcher">${esc(tt(TX.foundCause.launcher))}</p>`,
  // « non lu » : un fait seulement quand le lanceur a répondu (`not-read`, ou rien de lu) ; la question muette dit qu'elle n'a pas reçu
  unreadOr = (icao, html) => circuitMute(icao) ? launcherLine() : html;
/** La place réservée de la ligne du tour de piste (vfr.js circSlot) quand sa ligne ne dit rien (jamais une place vide, l'ergonome, 20 déc. 2026 : « passé le délai, la place
 *  dit son état par une phrase existante… Jamais rien ») : une lecture encore muette, « pas reçus du lanceur » ; toutes répondues, « Tour de piste non lu pour ce terrain.
 *  Consultez la VAC. », la fin en lien sur la VAC quand son adresse est connue. */
export function circuitSlotLine(icao) {
  if (isHeli(icao) && !circuitWaiting(icao)) return ''; // une hélistation : rien de lu, rien à dire (circuitLines)
  return circuitWaiting(icao) ? launcherLine() : vacOpenLine(TX.circuitUnread, 'unread', loadVacDoc(icao)?.url || '', icao);
}

function circuitLines(icao, vac) {
  loadCircuitText(icao);
  const V = circuitVerdict(icao, vac),
    read = V.read;
  if (read.length) return readLines(read) + (V.vac.length ? vacLine(V.vac, V.validated) :
    ''); // le relu, puis la VAC lue pour les autres pistes
  const written = circuitTextOf(icao);
  if (written) return textLine(icao, written); // SOG-0917 : le tour ÉCRIT (terrain bosnien), même sans carte VAC lue
  // SOG-0957 (l'ergonome, 18 déc. 2026) : des tracés trouvés par le lecteur (sans tracé relu) : la main lue de la VAC s'il y en a une, jamais « non lu » ; d'où viennent les
  // tracés, la phrase de la VAC le dit déjà (vfrLabel, « à vérifier ») : pas de seconde phrase
  if (V.found.length) return (V.vac.length ? vacLine(V.vac, V.validated) : '') + foundLines(icao, V
    .found); // la ligne des mains par piste reste au-dessus
  // une hélistation dont rien n'est lu (ni main, ni VAC lue par un lecteur plus récent) : aucune ligne, ni « non lu », ni la main réglementaire (l'ergonome, 22 déc. 2026)
  if (isHeli(icao) && !V.vac.length && !V.newer) return '';
  if (V.regulatory.length) return `<p class="mp-vfr-circ" data-circuit="regulatory">${esc(tt(TX.circuitRegulatory, { l: V.regulatory.map(r => tt(TX.circuitRwMg, { r })).join(' · ') }))}</p>`;
  // LFRN (l'ergonome, 19 déc. 2026) : la ligne est due dès que le lanceur répond, même sans la compilation VFR de la carte (vfrOf) ; sinon la VAC lue par un lecteur plus récent
  // se dit seule
  const doc = loadVacDoc(icao),
    lv = S.vacCirc?.get(icao);
  if (!vac && !V.vac.length && !V.newer && !doc?.local) return '';
  if (V.vac.length) return vacLine(V.vac, V.validated);
  if (!V.newer && doc?.local) {
    // des tracés trouvés non dessinés ont leur ligne (foundCauseLine) : une seule ligne par état
    if (['judged', 'nocal', 'outside'].includes(foundCause(icao))) return '';
    // la VAC lue, aucune main trouvée (toutes ses pistes « non lu », ou une mise en page du tour non reconnue : unsupported-circuit-layout) : le constat et la VAC
    if (lv && lv !== 'loading') return vacOpenLine(TX.circuitNoHand, 'nohand', doc.url, icao);
    // gardée, lue en ce moment par le lanceur
    if (doc.why === 'reading') return `<p class="mp-vfr-circ" data-circuit="unread" data-circuit-why="reading">${esc(tt(TX.circuitVacReading))}</p>`;
    // gardée et non lue (échouée, bibliothèque PDF absente, pas encore lue) : son état, sa cause et son geste (keptState)
    if (doc.why !== 'absent') return keptLine(icao, doc) || unreadOr(icao, vacOpenLine(TX.circuitUnread, 'unread', doc.url, icao));
    // pas sur ce poste : l'ouvrir la garde, la lit et la cale
    return unreadOr(icao, vacOpenLine(TX.circuitUnread, 'unread', doc.url, icao));
  }
  // la VAC lue par un lecteur plus récent que la suite : dit tel quel, jamais « non lu » (l'ergonome, 14 déc. 2026)
  const why = V.newer ? 'newer' : 'unread';
  // SOG-0957 (l'ergonome, 18 déc. 2026) : « non lu » seulement quand RIEN n'a été trouvé sur la VAC, ni main ni tracé — des tracés trouvés non dessinés ont leur propre
  // ligne (foundCauseLine : jugés faux, pas calée, hors du cadre)
  if (why === 'unread' && ['judged', 'nocal', 'outside'].includes(foundCause(icao))) return '';
  return why === 'unread' ? unreadOr(icao, `<p class="mp-vfr-circ" data-circuit="unread" data-circuit-why="unread">${esc(tt(TX.circuitUnread))}</p>`) :
    `<p class="mp-vfr-circ" data-circuit="unread" data-circuit-why="newer">${esc(tt(TX.circuitNewer))}</p>`;
}
