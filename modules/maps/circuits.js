// V3 maps — les tours de piste VFR de l'extracteur de l'utilisateur (SOG-0253 ; AeroDB 34c24550e, format VfrCircuits : tools/report-vfr/FORMAT-DONNEES.md) :
// le lanceur lit le XML déposé (verbe `vfr/circuits`, lecture seule) et la Carte les dessine EN VUE VFR : trait plein noir pour la voilure fixe, pointillé vert pour la tournante, une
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
  S,
  esc,
  tt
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
 *  S.circuitsWhy (SOG-0855) : 'nolauncher' sans lanceur, 'nofile' sans fichier déposé, 'refused' fichier refusé, 'failed' travail en échec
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
    S.circuitsWhy = no === 'no-file' ? 'nofile' : no === 'refused' ? 'refused' : fin?.state === 'done' ? '' : 'failed';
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
  if (!/^[A-Z0-9]{4}$/.test(icao || '')) return;
  S.traces ||= new Map();
  if (S.traces.has(icao)) return;
  S.traces.set(icao, 'loading');
  const me = S,
    A = S.ctx?.aerodb;
  Promise.resolve().then(() => typeof A?.vacTraces === 'function' ? A.vacTraces(icao) : {
    state: 'unavailable'
  }).catch(() => ({
    state: 'unavailable'
  })).then(r => {
    if (S !== me) return;
    const t = tracesSanitize(r);
    S.traces.set(icao, t);
    if (!t.items.length) return;
    schedule();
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
    A = S.ctx?.aerodb;
  Promise.resolve().then(() => typeof A?.circuitText === 'function' ? A.circuitText(icao) : {
    state: 'unavailable'
  }).catch(() => ({
    state: 'unavailable'
  })).then(r => {
    if (S !== me) return;
    const t = circuitTextSanitize(r, icao);
    S.circuitTexts.set(icao, t);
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
/** Les tours extraits d'un terrain ([] sans). */
export const circuitsOf = icao => S.circuits?.get(icao) || [];
/** SOG-0855 : la lecture des circuits sur la VAC de CE poste (aerodb.vacCircuits), nettoyée — une entrée non fiable : { runways: [{ runway, verdict: 'mg' | 'md' | 'two-hands' | 'unread',
 *  hands: ['MG' | 'MD'], preferred: 'MG' | 'MD' | null }] } ; null pour tout le reste (pas lue, refusée, une forme inconnue : la réponse ENTIÈRE est refusée, jamais une piste à demi lue). */
export function vacCircuitsSanitize(r) {
  if (r?.state !== 'ok' || !Array.isArray(r.runways) || r.runways.length > 24) return null;
  const out = [],
    seen = new Set();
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
      preferred: pref
    });
  }
  return {
    runways: out
  };
}
/** Lit la lecture des circuits de la VAC d'UN terrain une fois par montage ; la fiche du terrain épinglé est rafraîchie quand elle arrive (la VAC lue ne trace rien : rien à redessiner). */
function loadVacCircuits(icao) {
  if (!/^[A-Z0-9]{4}$/.test(icao || '')) return;
  S.vacCirc ||= new Map();
  if (S.vacCirc.has(icao)) return;
  S.vacCirc.set(icao, 'loading');
  const me = S,
    A = S.ctx?.aerodb;
  Promise.resolve().then(() => typeof A?.vacCircuits === 'function' ? A.vacCircuits(icao) : null).catch(() => null).then(r => {
    if (S !== me) return;
    const v = vacCircuitsSanitize(r);
    S.vacCirc.set(icao, v);
    if (v && S.vfrPin === icao) import('./vfr.js').then(m => S === me && m.refreshAdCard());
  });
}
/** Les pistes d'UN terrain (aerodb.runways) : [{ id (sans « RW »), lat, lon (le seuil, null sans lui) }] ; une lecture par montage, la Carte redessinée et la fiche rafraîchie à
 *  l'arrivée (la main réglementaire et les flèches de main en dépendent). */
function loadRunways(icao) {
  if (!/^[A-Z0-9]{4}$/.test(icao || '')) return;
  S.rwGeo ||= new Map();
  if (S.rwGeo.has(icao)) return;
  S.rwGeo.set(icao, 'loading');
  const me = S,
    A = S.ctx?.aerodb;
  Promise.resolve().then(() => typeof A?.runways === 'function' ? A.runways(icao) : null).catch(() => null).then(w => {
    if (S !== me) return;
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
    S.rwGeo.set(icao, out);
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
  if (!/^[A-Z0-9]{4}$/.test(icao || '')) return;
  S.chartStates ||= new Map();
  if (S.chartStates.has(icao)) return;
  S.chartStates.set(icao, 'loading');
  const me = S,
    A = S.ctx?.aerodb,
    ask = f => Promise.resolve().then(f).catch(() => null);
  ask(() => typeof A?.chartState === 'function' ? A.chartState(icao) : null).then(c => {
    if (S !== me) return;
    const v = {
      none: c?.verdict === 'none'
    };
    S.chartStates.set(icao, v);
    if (v.none && S.vfrPin === icao) import('./vfr.js').then(m => S === me && m.refreshAdCard());
  });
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
    xml = read.length ? [] : circuitsOf(icao),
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
    disagree: vacHands.size > 0 && xmlHands.size > 0 && ![...vacHands].some(h => xmlHands.has(h)),
    regulatory,
    draw: read.length ? 'read' : xml.length ? 'xml' : null
  };
}
/** SOG-0855 (l'ergonome, 14 déc. 2026, « la flèche MD/MG » de l'utilisateur) : les flèches de main d'un terrain, un SYMBOLE de la main lue, jamais un tracé. Par piste, la main de la source la
 *  plus haute : le tracé relu qui la nomme (sa main), sinon la VAC lue ; deux mains : deux flèches, la préférée pleine et l'autre en contour (`preferred`), toutes deux pleines sans
 *  préférence ; « non lu » ou doute, le XML (il n'a pas de piste) et la main réglementaire : aucune flèche. Chacune est au bout de la piste dans le sens du décollage (le seuil de la piste
 *  opposée) et tourne du côté lu ; sa taille est fixe à l'écran (ARROW px) ; rien aux zooms où la Carte ne dessine pas les pistes (sous le seuil de la compagnie,
 *  S.runwayZoom : la règle de procs.js runwayArrows, le zoom lu à l'échelle de la vue comme draw.js, MapsRender.zoomOf), ni quand l'un des deux seuils manque (jamais une position devinée). Rend [{ runway, hand: 'left' | 'right', filled, source: 'read' | 'vac', s: { x, y }, c: { x, y }, e: { x, y } }] : le départ, le point de
 *  contrôle et la pointe de la courbe. */
const ARROW = 14;
export function handArrows(icao, toC) {
  loadRunways(icao);
  const V = circuitVerdict(icao, true),
    geo = new Map(rwysOf(icao).filter(w => w.lat !== null).map(w => [w.id, w])),
    hands = new Map();
  for (const t of V.read)
    for (const r of t.runways || [])
      if (t.kind === 'circuit' && (t.hand === 'left' || t.hand === 'right') && !hands.has(r)) hands.set(r, {
        source: 'read',
        list: [
          [t.hand, true]
        ]
      });
  for (const w of V.allVac)
    if (!hands.has(w.runway) && w.verdict !== 'unread') hands.set(w.runway, {
      source: 'vac',
      list: w.verdict === 'mg' ? [
        ['left', true]
      ] : w.verdict === 'md' ? [
        ['right', true]
      ] : [
        ['left', w.preferred !== 'MD'],
        ['right', w.preferred !== 'MG']
      ]
    });
  const out = [];
  for (const [runway, h] of hands) {
    const a = geo.get(runway),
      b = geo.get(recip(runway));
    if (!a || !b) continue;
    const p = toC(a.lat, a.lon),
      q = toC(b.lat, b.lon),
      len = Math.hypot(q.x - p.x, q.y - p.y);
    // la flèche paraît aux mêmes zooms que les pistes (l'ergonome, 14 déc. 2026) : le zoom de la vue, ses pixels par degré de longitude au seuil
    const zoom = window.MapsRender?.zoomOf?.(Math.abs(toC(a.lat, a.lon + .01).x - p.x) * 100);
    if (!(zoom >= S.runwayZoom) || !(len > 0)) continue;
    const u = {
        x: (q.x - p.x) / len,
        y: (q.y - p.y) / len
      },
      s = {
        x: q.x + u.x * 4,
        y: q.y + u.y * 4
      };
    for (const [hand, filled] of h.list) {
      const k = hand === 'left' ? 1 : -1, // la gauche du pilote qui décolle, à l'écran (y vers le bas) : (u.y, -u.x)
        n = {
          x: u.y * k,
          y: -u.x * k
        },
        c = {
          x: s.x + u.x * ARROW,
          y: s.y + u.y * ARROW
        };
      out.push({
        runway,
        hand,
        filled,
        source: h.source,
        s,
        c,
        e: {
          x: c.x + n.x * ARROW,
          y: c.y + n.y * ARROW
        }
      });
    }
  }
  return out;
}
/** Les flèches de main (handArrows), dans la couleur des éléments VFR, en vue VFR seulement : la courbe et sa pointe sur un liseré du fond ; pleine, ou en contour (la préférence va à l'autre). */
export function drawHandArrows(ctx, toC, icao, col) {
  if (S.preset !== 'vfr') return;
  const list = handArrows(icao, toC);
  if (!list.length) return;
  ctx.save();
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  ctx.setLineDash([]);
  for (const a of list) {
    const ang = Math.atan2(a.e.y - a.c.y, a.e.x - a.c.x),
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
    // le liseré du fond, puis la flèche : pleine (trait et pointe de la couleur), ou en contour (un double trait, la pointe vide)
    ctx.strokeStyle = S.theme.bg;
    ctx.lineWidth = a.filled ? 5.6 : 6.4;
    curve();
    ctx.stroke();
    head();
    ctx.lineWidth = 3;
    ctx.stroke();
    ctx.strokeStyle = col;
    ctx.lineWidth = a.filled ? 2.6 : 3.4;
    curve();
    ctx.stroke();
    if (!a.filled) {
      ctx.strokeStyle = S.theme.bg;
      ctx.lineWidth = 1.2;
      curve();
      ctx.stroke();
    }
    head();
    ctx.fillStyle = a.filled ? col : S.theme.bg;
    ctx.fill();
    ctx.strokeStyle = col;
    ctx.lineWidth = 1.4;
    ctx.stroke();
  }
  ctx.restore();
}
/** La ligne de la VAC lue (SOG-0855) : chaque piste et sa main, « non lu » pour une piste que la lecture n'a pas trouvée ; « lecture en cours, à vérifier sur la VAC » toujours, et
 *  « Consultez la VAC. » quand une piste n'est pas lue. */
function vacLine(rows) {
  const one = w => tt(w.verdict === 'mg' ? TX.circuitRwMg : w.verdict === 'md' ? TX.circuitRwMd : w.verdict === 'unread' ? TX
    .circuitRwUnread : w.preferred === 'MG' ?
    TX.circuitRwPrefMg : w.preferred === 'MD' ? TX.circuitRwPrefMd : TX.circuitRwBoth, {
      r: w.runway
    });
  const line = tt(TX.circuitVacLine, {
    l: rows.map(one).join(' · ')
  });
  return `<p class="mp-vfr-circ" data-circuit="vac">${esc(rows.some(w => w.verdict === 'unread') ? `${line}. ${tt(TX.circuitVacCheck)}` : line)}</p>`;
}
/** Le geste « Signaler » du désaccord (délégué : la fiche est redessinée) : l'écran Signaler du cadre, prérempli avec le terrain (le pilote le lit, rien ne part sans lui). */
export function circuitEvents() {
  const el = S.dbodyEl,
    click = e => {
      const b = e.target.closest('[data-circuit-report]');
      if (!b) return;
      const icao = b.dataset.circuitReport;
      if (!/^[A-Z0-9]{4}$/.test(icao)) return;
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
export function drawCircuits(ctx, toC, icao) {
  const V = circuitVerdict(icao, true);
  if (V.draw === 'read') return void drawTraces(ctx, toC, V.read); // relu valide > XML : jamais les deux
  const list = V.xml;
  if (!list.length) return;
  const dark = !!S.theme?.dark;
  ctx.save();
  ctx.lineJoin = 'round';
  ctx.lineCap = 'round';
  for (const c of list) {
    const rotary = c.aircraft === 'rotary',
      col = rotary ? dark ? '#81c784' : '#2e7d32' : dark ? '#f2f2f2' : '#111111',
      q = c.points.map(p => toC(p.lat, p.lon)),
      pts = c.closed ? [...q, q[0]] : q;
    ctx.strokeStyle = S.theme.bg; // le liseré du fond
    ctx.lineWidth = 5;
    ctx.setLineDash([]);
    ctx.beginPath();
    pts.forEach((p, i) => i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y));
    ctx.stroke();
    ctx.strokeStyle = col;
    ctx.lineWidth = 2.4;
    ctx.setLineDash(rotary ? [7, 5] : []);
    ctx.beginPath();
    pts.forEach((p, i) => i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y));
    ctx.stroke();
    ctx.setLineDash([]);
    // une flèche dans l'ordre du vol au milieu de chaque branche assez longue
    ctx.fillStyle = col;
    let longest = null;
    for (let i = 1; i < pts.length; i++) {
      const a = pts[i - 1],
        b = pts[i],
        len = Math.hypot(b.x - a.x, b.y - a.y);
      if (len > 24) {
        const ang = Math.atan2(b.y - a.y, b.x - a.x),
          mx = (a.x + b.x) / 2,
          my = (a.y + b.y) / 2;
        ctx.beginPath();
        ctx.moveTo(mx + 6 * Math.cos(ang), my + 6 * Math.sin(ang));
        ctx.lineTo(mx - 5 * Math.cos(ang) + 5 * Math.sin(ang), my - 5 * Math.sin(ang) - 5 * Math.cos(ang));
        ctx.lineTo(mx - 5 * Math.cos(ang) - 5 * Math.sin(ang), my - 5 * Math.sin(ang) + 5 * Math.cos(ang));
        ctx.closePath();
        ctx.fill();
        if (!longest || len > longest.len) longest = {
          len,
          mx,
          my
        };
      }
    }
    if (c.altitude && longest) { // l'altitude du tour sur le trait (la branche la plus longue), jamais inventée
      ctx.font = '700 11px Arial,sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      const t = `${c.altitude.ft}${c.altitude.ref ? ` ${c.altitude.ref}` : ''}`;
      ctx.lineWidth = 3;
      ctx.strokeStyle = S.theme.bg;
      ctx.strokeText(t, longest.mx, longest.my - 11);
      ctx.fillText(t, longest.mx, longest.my - 11);
      ctx.textAlign = 'left';
    }
  }
  ctx.restore();
}
/** Les tracés relus, tels que publiés : chaque sous-chemin en trait ouvert (aucune fermeture, aucune jonction), noir plein pour la voilure fixe, pointillé vert pour la tournante ; les flèches
 *  sont celles de l'auteur (leur direction suit la projection de la Carte) ; l'altitude (sinon la hauteur) sur la branche la plus longue d'un tour de piste. */
function drawTraces(ctx, toC, items) {
  const dark = !!S.theme?.dark;
  ctx.save();
  ctx.lineJoin = 'round';
  ctx.lineCap = 'round';
  for (const t of items) {
    const rotary = t.aircraft === 'rotary',
      col = rotary ? dark ? '#81c784' : '#2e7d32' : dark ? '#f2f2f2' : '#111111',
      w = t.kind === 'circuit' ? 2.4 : 1.8;
    let longest = null;
    for (const sg of t.segments) {
      const q = sg.map(p => toC(p.lat, p.lon));
      for (const [lw, ink, dash] of [
          [w + 2.6, S.theme.bg, []],
          [w, col, rotary ? [7, 5] : []]
        ]) {
        ctx.strokeStyle = ink;
        ctx.lineWidth = lw;
        ctx.setLineDash(dash);
        ctx.beginPath();
        q.forEach((p, i) => i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y));
        ctx.stroke();
      }
      ctx.setLineDash([]);
      for (let i = 1; i < q.length; i++) {
        const len = Math.hypot(q[i].x - q[i - 1].x, q[i].y - q[i - 1].y);
        if (len > 24 && (!longest || len > longest.len)) longest = {
          len,
          mx: (q[i].x + q[i - 1].x) / 2,
          my: (q[i].y + q[i - 1].y) / 2
        };
      }
    }
    ctx.fillStyle = col;
    for (const a of t.arrows) {
      const p = toC(a.lat, a.lon),
        r = a.az * Math.PI / 180,
        k = toC(a.lat + .0005 * Math.cos(r), a.lon + .0005 * Math.sin(r) / Math.max(.2, Math.cos(a.lat * Math.PI / 180))),
        ang = Math.atan2(k.y - p.y, k.x - p.x);
      if (!Number.isFinite(ang)) continue;
      ctx.beginPath();
      ctx.moveTo(p.x + 6 * Math.cos(ang), p.y + 6 * Math.sin(ang));
      ctx.lineTo(p.x - 5 * Math.cos(ang) + 5 * Math.sin(ang), p.y - 5 * Math.sin(ang) - 5 * Math.cos(ang));
      ctx.lineTo(p.x - 5 * Math.cos(ang) - 5 * Math.sin(ang), p.y - 5 * Math.sin(ang) + 5 * Math.cos(ang));
      ctx.closePath();
      ctx.fill();
    }
    const v = t.altitude || t.height;
    if (t.kind === 'circuit' && v && longest) {
      ctx.font = '700 11px Arial,sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.lineWidth = 3;
      ctx.strokeStyle = S.theme.bg;
      ctx.strokeText(`${v.ft} ${v.ref}`, longest.mx, longest.my - 11);
      ctx.fillText(`${v.ft} ${v.ref}`, longest.mx, longest.my - 11);
      ctx.textAlign = 'left';
    }
  }
  ctx.restore();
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
  loadCircuitText(icao);
  const V = circuitVerdict(icao, vac),
    read = V.read;
  if (read.length) return readLines(read) + (V.vac.length ? vacLine(V.vac) :
    ''); // relu valide > XML : jamais les deux ; la VAC lue pour les autres pistes
  const written = circuitTextOf(icao);
  if (written) return textLine(icao, written); // SOG-0917 : le tour ÉCRIT (terrain bosnien), même sans carte VAC lue
  if (V.regulatory.length) return `<p class="mp-vfr-circ" data-circuit="regulatory">${esc(tt(TX.circuitRegulatory, { l: V.regulatory.map(r => tt(TX.circuitRwMg, { r })).join(' · ') }))}</p>`;
  if (!vac && !V.vac.length) return '';
  const list = V.xml;
  if (!list.length && V.vac.length) return vacLine(V.vac);
  if (!list.length) {
    const why = ['nolauncher', 'nofile', 'refused', 'failed'].includes(S.circuitsWhy) ? S.circuitsWhy : S.circuitsStale?.has(icao) ?
      'stale' :
      'unread';
    return `<p class="mp-vfr-circ" data-circuit="unread" data-circuit-why="${why}">${esc(tt({
      nolauncher: TX.circuitNoLauncher,
      nofile: TX.circuitNoFile,
      refused: TX.circuitRefused,
      failed: TX.circuitFailed,
      stale: TX.circuitStale,
      unread: TX.circuitUnread
    }[why]))}</p>`;
  }
  return (V.vac.length ? vacLine(V.vac) : '') + list.map(c => `<p class="mp-vfr-circ" data-circuit="extracted">${esc(tt(TX.circuitHand, {
    h: c.hand === 'right' ? tt(TX.circuitRight) : tt(TX.circuitLeft)
  }))}${c.altitude ? ` · ${esc(tt(TX.circuitAlt, { a: `${c.altitude.ft}${c.altitude.ref ? ` ${c.altitude.ref}` : ''}` }))}` : ''}${c.aircraft === 'rotary' ? ` · ${esc(tt(TX.circuitRotary))}` : ''}</p>`).join('') +
    // « Signaler » SOUS la phrase, jamais dans la ligne (l'ergonome, 14 déc. 2026 : un bouton au milieu du texte casse l'interligne)
    (V.disagree ? `<p class="mp-vfr-circ" data-circuit="disagree">${esc(tt(TX.circuitDisagree))} <span class="mp-vfr-circ-act"><button type="button" class="f-btn f-link" data-circuit-report="${esc(icao)}">${esc(tt(TX.circuitReport))}</button></span></p>` : '');
}
