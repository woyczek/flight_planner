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
/** Les tours d'un terrain, dessinés (vue VFR : le terrain est de ceux que la couche VFR montre). */
export function drawCircuits(ctx, toC, icao) {
  loadCircuits();
  loadTraces(icao);
  const read = tracesOf(icao);
  if (read.length) return void drawTraces(ctx, toC, read); // relu valide > XML : jamais les deux
  const list = circuitsOf(icao);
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
/** La ligne du tour de piste dans le contenu du terrain, selon les trois états : la carte VAC du terrain (`vac`) n'est pas lue : rien ; lue sans tracé : « non lu », sa cause
 *  (pas de lanceur, pas de fichier, VAC changée, sinon terrain absent du fichier) et la VAC à consulter ; un tracé extrait : sa main et son altitude. */
export function circuitLine(icao, vac) {
  loadTraces(icao);
  loadCircuitText(icao);
  const read = tracesOf(icao);
  if (read.length) return readLines(read); // relu valide > XML : jamais les deux
  const written = circuitTextOf(icao);
  if (written) return textLine(icao, written); // SOG-0917 : le tour ÉCRIT (terrain bosnien), même sans carte VAC lue
  if (!vac) return '';
  const list = circuitsOf(icao);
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
  return list.map(c => `<p class="mp-vfr-circ" data-circuit="extracted">${esc(tt(TX.circuitHand, {
    h: c.hand === 'right' ? tt(TX.circuitRight) : tt(TX.circuitLeft)
  }))}${c.altitude ? ` · ${esc(tt(TX.circuitAlt, { a: `${c.altitude.ft}${c.altitude.ref ? ` ${c.altitude.ref}` : ''}` }))}` : ''}${c.aircraft === 'rotary' ? ` · ${esc(tt(TX.circuitRotary))}` : ''}</p>`).join('');
}
