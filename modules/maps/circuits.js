// V3 maps — les tours de piste VFR de l'extracteur de l'utilisateur (SOG-0253 ; AeroDB 34c24550e, format VfrCircuits : tools/report-vfr/FORMAT-DONNEES.md) :
// le lanceur lit le XML déposé (verbe `vfr/circuits`, lecture seule) et la Carte les dessine EN VUE VFR : trait plein noir pour la voilure fixe, plein vert pour la tournante (le tiret ne dit qu'« alternatif »), une
// flèche dans l'ordre du vol sur chaque branche, l'altitude sur le trait quand elle est donnée. TROIS états, la règle de l'utilisateur (13 nov.) : (1) la carte VAC du terrain n'est pas
// lue : RIEN ; (2) lue, aucun tracé extrait : « Tour de piste non lu pour ce terrain. Consultez la VAC. » (SOG-0855, table A de l'ergonome, 09/12 : l'absence d'un
// tracé extrait ne prouve pas l'absence de tour de piste publié ; « main gauche » attend un verdict d'absence d'AeroDB) ; (3) un tracé extrait : le tracé (et sa
// main, déduite de l'ordre des points). L'état (2) dit sa cause (SOG-0855, table A (b)) : pas de lanceur sur l'appareil, fichier d'extraction pas déposé,
// fichier refusé par le lanceur, terrain périmé (l'empreinte de sa VAC a changé depuis l'extraction : `obsolete`), sinon terrain absent du
// fichier (« non lu pour ce terrain »).
// Jamais un rectangle inventé sur une piste. Tout ce que dit le lanceur est une entrée non fiable : bornes (200 terrains, 20 tours, 64 points), nombres finis, textes nettoyés.
// SOG-0889 (a) : les TRACÉS RELUS de l'auteur sur la VAC de CE poste (aerodb.vacTraces(icao), une lecture par terrain montré, au plus quatre) passent avant le fichier d'extraction :
// relu valide > XML > jamais les deux pour un terrain. Un tracé relu est dessiné tel que publié (sous-chemins ouverts, jamais joints ni fermés ni lissés), avec ses flèches (celles que
// l'auteur a posées, aucune inventée) ; sa main, son altitude et sa hauteur sont celles que l'AeroDB donne (une valeur publiée, sinon rien : jamais déduites de l'ordre des points) ;
// la ligne de la fiche dit sa source (« relu sur la VAC »). L'écart de main entre le relu et le XML n'est pas écrit par la Carte : le journal de la construction le porte.

import {
  isCode
} from '../../frame/lib/adnames.js'; // un code de terrain : l'OACI ou celui de la liste du SIA (« LF354 », une hélistation : SOG-0465)
import {
  S,
  esc,
  tt,
  vrpOn,
  vfrView,
  circOn
} from './state.js';
import {
  TX
} from './texts.js';
import {
  schedule
} from './draw.js';
import {
  fold
} from '../../frame/lib/fold.js'; // le pli de la suite (SOG-0719) : jamais un pli écrit à la main
import {
  proceduresOf
} from '../../frame/lib/flight_path.js'; // SOG-0855 : la piste choisie du vol passe en tête
import {
  paint,
  traceColor
} from './lib/trace_paint.js';
import {
  asideOf,
  chartsLinkHtml,
  stemOf
} from './flight_charts.js';
import {
  keptState
} from '../../frame/lib/kept_charts.js';
import {
  reasonWords
} from '../../frame/lib/pdf_cause.js'; // LFRN, état (3) : l'état d'une VAC gardée non lue, sa cause et son geste — la fonction de Cartes, la même sur les trois écrans // SOG-0957 : le lien « Maintenance › Cartes » des cartes non superposables, repris par les causes des tracés trouvés // le style d'un tracé : UNE définition, partagée avec Maintenance › Cartes

const ICAO = /^[A-Z0-9]{3,5}$/,
  num = (v, lo, hi) => Number.isFinite(+v) && +v >= lo && +v <= hi,
  clean = (v, n) => typeof v === 'string' ? v.replace(/[\u0000-\u001f<>]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n) : '';
/** La réponse du verbe (`result`), nettoyée : Map OACI → [{ id, aircraft, altitude: { ft, ref } | null, closed, hand, points: [{ lat, lon }] }] ; les terrains dont la carte a changé
 *  (`obsolete`) ne rendent rien ; null sans réponse utilisable. */
export function circuitsSanitize(r) {
  if (!r || typeof r !== 'object' || r.ok === false || !r.aerodromes || typeof r.aerodromes !== 'object') return null;
  const out = new Map();
  for (const [icao, a] of Object.entries(r.aerodromes).slice(0, 200)) {
    if (!ICAO.test(icao) || !a || typeof a !== 'object' || a.state === 'obsolete' || !Array.isArray(a.circuits)) continue;
    const list = [];
    for (const c of a.circuits.slice(0, 20)) {
      const points = (Array.isArray(c?.points) ? c.points : []).slice(0, 64).filter(p => num(p?.lat, -90, 90) && num(p?.lon, -180, 180))
        .map(p => ({
          lat: +p.lat,
          lon: +p.lon
        }));
      if (points.length < 2) continue;
      list.push({
        id: clean(c.id, 24),
        aircraft: ['fixed', 'rotary', 'both'].includes(c.aircraft) ? c.aircraft : 'unknown',
        altitude: c.altitude && num(c.altitude.ft, 0, 60000) ? {
          ft: Math.round(+c.altitude.ft),
          ref: ['AAL', 'AMSL'].includes(c.altitude.ref) ? c.altitude.ref : ''
        } : null,
        closed: c.closed !== false,
        hand: c.hand === 'left' || c.hand === 'right' ? c.hand : '',
        points
      });
    }
    if (list.length) out.set(icao, list);
  }
  return out;
}
/** SOG-0855 : les terrains dont la VAC a changé depuis l'extraction (`obsolete`) : Set OACI (vide sans réponse utilisable). */
export function circuitsStale(r) {
  const out = new Set();
  if (!r || typeof r !== 'object' || !r.aerodromes || typeof r.aerodromes !== 'object') return out;
  for (const [icao, a] of Object.entries(r.aerodromes).slice(0, 200))
    if (ICAO.test(icao) && a?.state === 'obsolete') out.add(icao);
  return out;
}
/** Lit les tours une fois par montage (le lanceur seul : sans lui, ou sans fichier déposé, rien ; la Carte ne dessine jamais un tour par défaut).
 *  S.circuitsWhy (SOG-0855) : 'nolauncher' sans lanceur, 'refused' fichier refusé, 'failed' travail en échec ; sans fichier déposé, rien (l'ergonome, 19 déc. 2026 : un
 *  fichier que seul l'utilisateur sait fabriquer n'est jamais demandé au pilote)
 *  (lecture relancée à la prochaine ouverture), '' sinon ; S.circuitsStale :
 *  les terrains périmés. */
export function loadCircuits() {
  if (S.circuitsState) return;
  S.circuitsState = 'loading';
  const me = S,
    L = S.ctx?.launcher;
  S.circuitsWhy = '';
  S.circuitsStale = new Set();
  if (!L?.job) return void(S.circuitsState = 'none', S.circuitsWhy = 'nolauncher');
  Promise.resolve().then(() => L.job('regen/job', {
    set: 'vfr',
    verb: 'circuits',
    args: {},
    why: 'screen-open' // SOG-0916 b (c) : la Carte s'ouvre : les circuits d'aérodrome se lisent (la liste des travaux du lanceur le dit)
  }, {
    onProgress: () => {},
    signal: new AbortController().signal
  })).then(fin => {
    if (S !== me) return;
    S.circuits = fin?.state === 'done' ? circuitsSanitize(fin.result) : null;
    const no = fin?.state === 'done' && fin.result?.ok === false ? fin.result.reason : '';
    S.circuitsWhy = no === 'refused' ? 'refused' : fin?.state === 'done' ? '' : 'failed';
    S.circuitsStale = fin?.state === 'done' ? circuitsStale(fin.result) : new Set();
    S.circuitsState = 'done';
    schedule();
    if (S.vfrPin) import('./vfr.js').then(m => S === me && m
      .refreshAdCard()); // le contenu du terrain épinglé dit le tour de piste dès qu'il est lu
  }, () => {
    if (S !== me) return;
    S.circuitsState = 'none';
    S.circuitsWhy = 'failed'; // SOG-0855 : le travail du lanceur en échec (relancé à la prochaine ouverture de la Carte)
  });
}
const numT = (v, lo, hi) => typeof v === 'number' && num(v, lo,
  hi); // une vraie valeur numérique : null, '', [] et true passeraient pour 0 par Number.isFinite(+v)
/** SOG-0889 (a) : la réponse d'aerodb.vacTraces(), nettoyée (AeroDB l'a déjà revalidée : ici une seconde garde, la Carte ne dessine jamais ce qu'elle n'a pas borné) :
 *  { state, items: [{ id, kind, aircraft, runways, hand: 'left' | 'right' | '', altitude: { ft, ref: 'AMSL' } | null, height: { ft, ref: 'AAL' } | null, segments: [[{ lat, lon }]],
 *  arrows: [{ lat, lon, az }] }] } ; hors de `ok` ou sans tracé utilisable : aucun item. */
export function tracesSanitize(r) {
  const state = typeof r?.state === 'string' ? clean(r.state, 16) : 'unavailable',
    items = [];
  if (r && typeof r === 'object' && r.state === 'ok' && Array.isArray(r.traces)) {
    for (const t of r.traces.slice(0, 64)) {
      if (!['circuit', 'report_route', 'helicopter_route'].includes(t?.kind) || !Array.isArray(t.segments)) continue;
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
        arrows: (Array.isArray(t.arrows) ? t.arrows : []).slice(0, 64).filter(a => Array.isArray(a?.at) && numT(a.at[1], -90, 90) &&
          numT(
            a.at[0], -180,
            180) && numT(a.azimuth, 0, 360)).map(a => ({
          lat: +a.at[1],
          lon: +a.at[0],
          az: +a.azimuth
        }))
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
export function loadTraces(icao) {
  if (!isCode(icao)) return;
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
    // la fiche épinglée se relit quand un tracé arrive, ou quand sa ligne du tour de piste attendait cette réponse (sa place réservée, circSlot) : sans tracé, rien
    // d'autre ne la relisait et la ligne restait vide (D396, la noreg du 19/12)
    if (!t.items.length && S.circSlot !== icao) return;
    if (S.vfrPin === icao) import('./vfr.js').then(m => S === me && m.refreshAdCard());
  });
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
    if (t && S.vfrPin === icao) import('./vfr.js').then(m => S === me && m.refreshAdCard());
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
export function foundSanitize(r) {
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
        ordered = hand ? handOrder(segments, hand) : null;
      items.push({
        id: clean(t.id, 96),
        page: Number.isInteger(t.page) && t.page >= 1 && t.page <= 999 ? t.page : null,
        segments: ordered || segments,
        hand,
        end: !!ordered, // la flèche au bout du tracé : la main donnée ET un sens qui se lit sur le tracé
        phase: ['departure', 'arrival'].includes(t.phase) ? t.phase : null, // « mixed », « unknown » : aucun mot de rôle
        family: Array.isArray(t.aircraftTypes) && t.aircraftTypes.length === 1 && t.aircraftTypes[0] === 'helicopter' ? 'rotary' :
          'fixed',
        // SOG-0960 (l'ergonome, 18 déc. 2026) : le verdict du pilote est PAR PAGE — une page jugée bonne sert ses tracés `judged: 'good'` (AeroDB, chart_candidates.js), une
        // page jugée fausse n'en sert aucun ; une autre valeur : non jugé
        good: t.judged === 'good'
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
  if (!isCode(icao)) return;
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
      ...foundSanitize(r),
      at: performance.now()
    };
    m.set(icao, f);
    if (!f.items.length && !foundCause(icao)) return; // une cause se dit à la fiche : elle est rafraîchie comme pour des tracés
    schedule();
    if (S.vfrPin === icao) import('./vfr.js').then(m => S === me && m.refreshAdCard());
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
  return S.circuitsState === 'loading' || [S.traces, S.found, S.vacCirc, S.circuitTexts, S.chartStates, S.rwGeo, S.vacDoc].some(m => m?.get
    ?.(icao) ===
    'loading');
}
/** Les tracés trouvés d'un terrain ([] sans). */
export const foundOf = icao => {
  const f = S.found?.get(icao);
  return f && f !== 'loading' ? f.items : [];
};
/** Les tours extraits d'un terrain ([] sans). */
export const circuitsOf = icao => S.circuits?.get(icao) || [];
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
  if (!isCode(icao)) return;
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
    if (!v) return void at.set(icao, performance.now());
    schedule();
    if (S.vfrPin === icao) import('./vfr.js').then(m => S === me && m.refreshAdCard());
  });
}
/** Les pistes d'UN terrain (aerodb.runways) : [{ id (sans « RW »), lat, lon (le seuil, null sans lui) }] ; une lecture par montage, la Carte redessinée et la fiche rafraîchie à
 *  l'arrivée (la main réglementaire et les flèches de main en dépendent). */
function loadRunways(icao) {
  if (!isCode(icao)) return;
  S.rwGeo ||= new Map();
  if (S.rwGeo.has(icao)) return;
  S.rwGeo.set(icao, 'loading');
  const me = S,
    m = S.rwGeo, // comme loadTraces
    A = S.ctx?.aerodb;
  Promise.resolve().then(() => typeof A?.runways === 'function' ? A.runways(icao) : null).catch(() => null).then(w => {
    if (S !== me || S.rwGeo !== m) return;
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
    if (!out.length) return;
    schedule();
    if (S.vfrPin === icao) import('./vfr.js').then(m => S === me && m.refreshAdCard());
  });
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
  if (!isCode(icao)) return;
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
    if (v.none && S.vfrPin === icao) import('./vfr.js').then(m => S === me && m.refreshAdCard());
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
      if (S.vfrPin === icao) import('./vfr.js').then(v => S === me && v.refreshAdCard());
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
function vacOpenLine(key, why, url, icao) {
  const text = tt(key),
    check = tt(TX.circuitVacCheck),
    go = check.replace(/\.$/, '');
  const body = url && text.endsWith(check) ? `${esc(text.slice(0, -check.length))}<a class="mp-fl-open" href="${esc(url)}" data-icao="${esc(icao)}" data-circuit-open target="_blank" rel="noopener noreferrer">${esc(go)}</a>.` : esc(text);
  return `<p class="mp-vfr-circ" data-circuit="unread" data-circuit-why="${why}">${body}</p>`;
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
 *  Les sources, par piste : le tracé relu (SOG-0889), puis la VAC lue (vacCircuits), puis le fichier d'extraction (XML : il n'a pas de piste, il se juge au niveau du terrain).
 *  Rend { read: tracés relus, vac: [{ runway, verdict, preferred }] (les pistes de la VAC lue qu'aucun tracé relu ne couvre, la piste du vol en tête ; [] quand aucune n'est
 *  lue), xml: tours extraits (seulement sans tracé relu), disagree (la VAC lue et le XML ne disent aucune main commune : dit à la fiche, le XML RESTE dessiné tant que la lecture
 *  est « en cours »), regulatory: pistes en main gauche réglementaire (SEULEMENT quand AeroDB dit qu'aucune carte n'existe, tout aéronef), draw: 'read' | 'xml' | null }.
 *  La VAC lue ne donne aucun tracé : elle n'est jamais dessinée. */
export function circuitVerdict(icao, vac) {
  loadCircuits();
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
    // venu), sinon le tour du fichier d'extraction
    tr = S.traces?.get(icao),
    found = read.length || !tr || tr === 'loading' ? [] : (loadFound(icao), foundOf(icao)),
    xml = read.length || found.length ? [] : circuitsOf(icao),
    side = w => w.verdict === 'two-hands' ? ['left', 'right'] : w.verdict === 'mg' ? ['left'] : w.verdict === 'md' ? ['right'] : [],
    vacHands = new Set(vacRows.flatMap(side)),
    xmlHands = new Set(xml.map(c => c.hand === 'right' ? 'right' : 'left'));
  let regulatory = [];
  if (!vac && !read.length && !xml.length) {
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
    xml,
    found,
    disagree: vacHands.size > 0 && xmlHands.size > 0 && ![...vacHands].some(h => xmlHands.has(h)),
    regulatory,
    draw: read.length ? 'read' : found.length ? 'found' : xml.length ? 'xml' : null,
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
 *  que « non relu », l'ergonome, 14 déc. 2026) ; « non lu » ou doute, le XML (il n'a pas de piste) et la main réglementaire : aucune flèche. Chacune dessine le dernier virage, toujours VERS la piste (l'utilisateur, 14 déc. 2026) : partie du côté lu,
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
export function handArrows(icao, toC, runways = null, given = null) {
  const own = Array.isArray(runways);
  if (given && !own) return []; // hors de la Carte, aucune piste à soi : aucune flèche
  if (!given && !circOn()) return []; // sur la Carte, la case « Tours de piste VFR » éteinte : aucune main (l'ergonome, 18 déc. 2026)
  if (!own) loadRunways(icao);
  const V = given ? givenVerdict(given) : circuitVerdict(icao, true),
    hands = new Map(),
    // maps.16 « une main, un lieu » (l'ergonome, 19 déc. 2026) : une main que la VAC porte SUR un tracé (onTrace) que la Carte dessine avec sa flèche au bout n'a pas de
    // seconde flèche au bout de la piste ; un tracé non dessiné (une page jugée fausse, un tracé relu qui l'emporte) la laisse au bout de la piste
    onTrace = new Set(!given && V.draw === 'found' && vfrView() ? V.found.filter(t => t.end).map(t => `${t.page}|${t.id}|${t.hand}`) : []);
  for (const t of V.read)
    for (const r of t.runways || [])
      if (t.kind === 'circuit' && (t.hand === 'left' || t.hand === 'right') && !hands.has(r)) hands.set(r, {
        source: 'read',
        list: [{
          hand: t.hand,
          family: t.aircraft === 'rotary' ? 'rotary' : 'fixed'
        }]
      });
  for (const w of V.allVac) {
    const there = new Set((w.onTrace || []).filter(x => onTrace.has(`${x.page}|${x.id}|${x.hand}`)).map(x => x.hand)),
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
  for (const a of list) {
    const col = traceColor(a.family, !!theme.dark),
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
    ctx.lineWidth = 5.6;
    curve();
    ctx.stroke();
    head();
    ctx.lineWidth = 3;
    ctx.stroke();
    ctx.strokeStyle = col;
    ctx.lineWidth = 2.6;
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
  const one = w => Array.isArray(w.rotary) && w.rotary.length && hands(w).length ? fam(w) : tt(w.verdict === 'mg' ? TX.circuitRwMg : w
    .verdict === 'md' ? TX.circuitRwMd : w.verdict === 'unread' ? TX
    .circuitRwUnread : w.preferred === 'MG' ?
    TX.circuitRwPrefMg : w.preferred === 'MD' ? TX.circuitRwPrefMd : TX.circuitRwBoth, {
      r: w.runway
    });
  const line = tt(ok ? TX.circuitVacLineOk : TX.circuitVacLine, {
    l: rows.map(one).join(' · ')
  });
  return `<p class="mp-vfr-circ" data-circuit="vac">${esc(rows.some(w => w.verdict === 'unread') ? `${line}. ${tt(TX.circuitVacCheck)}` : line)}</p>`;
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
export function circuitEvents() {
  const el = S.dbodyEl,
    click = e => {
      const again = e.target.closest('[data-circuit-retry]');
      if (again) return retryTap(e, again);
      const b = e.target.closest('[data-circuit-report]');
      if (!b) return;
      const icao = b.dataset.circuitReport;
      if (!isCode(icao)) return;
      e.preventDefault();
      S.ctx?.reportProblem?.({
        kind: 'bug',
        title: tt(TX.circuitReportTitle, {
          icao
        }),
        text: tt(TX.circuitReportText, {
          icao
        }),
        screen: 'maps',
        airfield: icao
      });
    };
  el.addEventListener('click', click);
  return () => el.removeEventListener('click', click);
}
/** Les tours d'un terrain, dessinés (vue VFR : le terrain est de ceux que la couche VFR montre), selon circuitVerdict : le tracé relu, sinon le XML (même en désaccord avec la VAC
 *  lue : la lecture est « en cours »), jamais la VAC lue (elle ne donne pas de tracé) ni la main réglementaire (aucun rectangle inventé). */
export function drawCircuits(ctx, toC, icao, under = false) {
  const V = circuitVerdict(icao, true),
    theme = {
      bg: S.theme?.bg,
      dark: !!S.theme?.dark
    };
  // SOG-0946 (l'ergonome, 18/12) : un tour de piste se dessine en vue VFR seulement (§ 16) ; un itinéraire entre points de report suit la case « Points de
  // report VFR » (vrpOn)
  // la case « Tours de piste VFR » (circOn, l'ergonome, 18 déc. 2026) commande les traits des tours, comme « Points de report VFR » les itinéraires
  const shown = t => t.kind === 'report_route' || t.kind === 'helicopter_route' ? vrpOn() : vfrView() && circOn(),
    lg = st => S.lgVfrNow?.add(st); // la légende des tracés VFR : l'état dessiné (vfr.js circLegendSync)
  // les tracés trouvés (draw : found) sont peints DESSOUS, et rien d’autre à ce tour (under : drawVfr appelle avant les séquences) : une séquence lue qui en double un reste dessus, même état creux (l'ergonome, 18 déc. 2026 :
  // le trié l'emporte ; aucun identifiant commun n'est servi, AeroDB, 18 déc. 2026 — la limite est écrite dans la SPEC, § 16)
  if (under !== (V.draw === 'found')) return;
  if (V.draw === 'read') { // relu valide > XML : jamais les deux
    for (const t of V.read.filter(shown)) {
      const v = t.altitude || t.height;
      lg('reviewed');
      paint(ctx, toC, {
        aircraft: t.aircraft,
        kind: t.kind,
        segments: t.segments,
        arrows: t.arrows,
        label: t.kind === 'circuit' && v ? `${v.ft} ${v.ref}` : null
      }, {
        state: 'reviewed',
        theme
      });
    }
    return;
  }
  // SOG-0957 (l'ergonome, 18 déc. 2026) : les tracés trouvés par le lecteur, sans tracé relu : en CREUX (« non relu », l'état du peintre commun), à l'encre générale (celle
  // de l'avion), sans main ni flèche ni altitude (le lecteur n'en donne pas) ; ils suivent la vue VFR comme les tours de piste. SOG-0960 (l'ergonome, 18 déc. 2026) : le
  // verdict est PAR PAGE — les tracés d'une page jugée bonne PLEINS (« relu »), ceux d'une page non jugée creux, chacun dans son état sur le même terrain (un geste de
  // validation ne retire jamais d'information) ; une page jugée fausse : rien (AeroDB ne la sert pas)
  if (V.draw === 'found') {
    for (const t of vfrView() && circOn() ? V.found : []) {
      lg(t.good ? 'reviewed' : 'unreviewed');
      // maps.16 : la main du lecteur, une flèche au bout du tracé, dans l'état de son trait (creux : « à vérifier », pleine sur une page jugée bonne) ; le mot de rôle
      // (« arrivée », « départ ») seulement quand le lecteur le donne
      paint(ctx, toC, {
        aircraft: t.family,
        kind: 'circuit',
        segments: t.segments,
        arrows: t.end ? 'end' : [],
        label: t.phase ? tt(t.phase === 'departure' ? TX.ptDep : TX.ptArr) : null
      }, {
        state: t.good ? 'reviewed' : 'unreviewed',
        theme,
        clear: S.rwClear // l'ergonome, 18 déc. 2026 : la pointe recule, entière et dégagée des numéros de piste (draw.js)
      });
    }
    return;
  }
  // le tour du fichier d'extraction : un schéma, sa ligne de légende « Tour de piste schématique : forme non publiée » (l'ergonome, 18 déc. 2026)
  for (const c of vfrView() && circOn() ? V.xml : []) {
    lg('schema');
    paint(ctx, toC, {
      aircraft: c.aircraft,
      kind: 'circuit',
      segments: [c.closed && c.points.length ? [...c.points, c.points[0]] : c.points],
      arrows: 'branch',
      label: c.altitude ? `${c.altitude.ft}${c.altitude.ref ? ` ${c.altitude.ref}` : ''}` : null
    }, {
      state: 'schema', // un tour du fichier d'extraction est un schéma, pas un tracé lu (l'ergonome, 14 déc. 2026)
      theme
    });
  }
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
/** La ligne du tour de piste dans le contenu du terrain, lue dans circuitVerdict (SOG-0855) : une ligne par source — les tracés relus, la VAC lue (les pistes qu'ils ne couvrent
 *  pas), le XML (sans tracé relu) — puis le désaccord VAC / XML avec « Signaler » ; sans rien de tout cela : la carte VAC du terrain (`vac`) n'est pas lue : la main gauche
 *  réglementaire si AeroDB dit qu'aucune carte n'existe, sinon rien ; lue : « non lu » et sa cause (pas de lanceur, pas de fichier, VAC changée, sinon terrain absent du fichier). */
export function circuitLine(icao, vac) {
  // SOG-0957 : les tracés trouvés non dessinés disent pourquoi, sous les lignes du tour de piste (seulement sans tracé relu : la lecture n'est faite que dans ce cas)
  return circuitLines(icao, vac) + foundCauseLine(icao);
}

function circuitLines(icao, vac) {
  loadCircuitText(icao);
  const V = circuitVerdict(icao, vac),
    read = V.read;
  if (read.length) return readLines(read) + (V.vac.length ? vacLine(V.vac, V.validated) :
    ''); // relu valide > XML : jamais les deux ; la VAC lue pour les autres pistes
  const written = circuitTextOf(icao);
  if (written) return textLine(icao, written); // SOG-0917 : le tour ÉCRIT (terrain bosnien), même sans carte VAC lue
  // SOG-0957 (l'ergonome, 18 déc. 2026) : des tracés trouvés par le lecteur (sans tracé relu) : la main lue de la VAC s'il y en a une, jamais « non lu » ; d'où viennent les
  // tracés, la phrase de la VAC le dit déjà (vfrLabel, « à vérifier ») : pas de seconde phrase
  if (V.found.length) return V.vac.length ? vacLine(V.vac, V.validated) : '';
  if (V.regulatory.length) return `<p class="mp-vfr-circ" data-circuit="regulatory">${esc(tt(TX.circuitRegulatory, { l: V.regulatory.map(r => tt(TX.circuitRwMg, { r })).join(' · ') }))}</p>`;
  // LFRN (l'ergonome, 19 déc. 2026) : la ligne est due dès que le lanceur répond, même sans la compilation VFR de la carte (vfrOf) ; sinon la VAC lue par un lecteur plus récent
  // se dit seule
  const doc = loadVacDoc(icao),
    lv = S.vacCirc?.get(icao);
  if (!vac && !V.vac.length && !V.newer && !doc?.local) return '';
  const list = V.xml;
  if (!list.length && V.vac.length) return vacLine(V.vac, V.validated);
  if (!list.length && !V.newer && doc?.local) {
    // des tracés trouvés non dessinés ont leur ligne (foundCauseLine) : une seule ligne par état
    if (['judged', 'nocal', 'outside'].includes(foundCause(icao))) return '';
    // la VAC lue, aucune main trouvée (toutes ses pistes « non lu », ou une mise en page du tour non reconnue : unsupported-circuit-layout) : le constat et la VAC
    if (lv && lv !== 'loading') return vacOpenLine(TX.circuitNoHand, 'nohand', doc.url, icao);
    // gardée, lue en ce moment par le lanceur
    if (doc.why === 'reading') return `<p class="mp-vfr-circ" data-circuit="unread" data-circuit-why="reading">${esc(tt(TX.circuitVacReading))}</p>`;
    // gardée et non lue (échouée, bibliothèque PDF absente, pas encore lue) : son état, sa cause et son geste (keptState)
    if (doc.why !== 'absent') return keptLine(icao, doc) || vacOpenLine(TX.circuitUnread, 'unread', doc.url, icao);
    // pas sur ce poste : l'ouvrir la garde, la lit et la cale
    return vacOpenLine(TX.circuitUnread, 'unread', doc.url, icao);
  }
  if (!list.length) {
    // la VAC lue par un lecteur plus récent que la suite : dit tel quel, avant les causes du fichier d'extraction, jamais « non lu » (l'ergonome, 14 déc. 2026)
    const why = V.newer ? 'newer' : ['nolauncher', 'refused', 'failed'].includes(S.circuitsWhy) ? S.circuitsWhy : S.circuitsStale
      ?.has(icao) ?
      'stale' :
      'unread';
    // SOG-0957 (l'ergonome, 18 déc. 2026) : « non lu » seulement quand RIEN n'a été trouvé sur la VAC, ni main ni tracé — des tracés trouvés non dessinés ont leur propre
    // ligne (foundCauseLine : jugés faux, pas calée, hors du cadre) ; « pas reçus du lanceur » ne dit rien de la VAC : « non lu » reste
    if (why === 'unread' && ['judged', 'nocal', 'outside'].includes(foundCause(icao))) return '';
    return `<p class="mp-vfr-circ" data-circuit="unread" data-circuit-why="${why}">${esc(tt({
      newer: TX.circuitNewer,
      nolauncher: TX.circuitNoLauncher,
      refused: TX.circuitRefused,
      failed: TX.circuitFailed,
      stale: TX.circuitStale,
      unread: TX.circuitUnread
    }[why]))}</p>`;
  }
  return (V.vac.length ? vacLine(V.vac, V.validated) : '') + list.map(c => `<p class="mp-vfr-circ" data-circuit="extracted">${esc(tt(TX.circuitHand, {
    h: c.hand === 'right' ? tt(TX.circuitRight) : tt(TX.circuitLeft)
  }))}${c.altitude ? ` · ${esc(tt(TX.circuitAlt, { a: `${c.altitude.ft}${c.altitude.ref ? ` ${c.altitude.ref}` : ''}` }))}` : ''}${c.aircraft === 'rotary' ? ` · ${esc(tt(TX.circuitRotary))}` : ''}</p>`).join('') +
    // « Signaler » SOUS la phrase, jamais dans la ligne (l'ergonome, 14 déc. 2026 : un bouton au milieu du texte casse l'interligne)
    (V.disagree ? `<p class="mp-vfr-circ" data-circuit="disagree">${esc(tt(TX.circuitDisagree))} <span class="mp-vfr-circ-act"><button type="button" class="f-btn f-link" data-circuit-report="${esc(icao)}">${esc(tt(TX.circuitReport))}</button></span></p>` : '');
}
