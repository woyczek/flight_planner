// V3 stats — les touchers d'un fichier d'atterrissage (SOG-0894 L1, « Analyses » : le débriefing d'un vol et l'activité d'un pilote),
// en calcul pur : ni DOM, ni stockage, ni réseau. Le format est celui que lisait le tableau des atterrissages de la V2
// (apps/landing, `ingestRich` et `ingestLegacy`) ; le texte arrive déjà lu (frame/lib/csv.js, `readTextFile`), d'où qu'il vienne :
// la source des fichiers est la question Q-0376 (choisi à la main, ou dossier du poste).
// Le texte est une entrée NON FIABLE : lu par le lecteur commun (bornes de frame/lib/csv.js), 20 000 touchers gardés au plus, chaque
// nombre borné par les règles de plausibilité de la V2, AUCUN champ libre rendu (l'appréciation d'arrondi devient un code fermé, le
// type un code OACI de 2 à 4 signes).
// Vocabulaire de l'utilisateur (10/12/2026) : chaque atterrissage est un « toucher » ; le dernier d'un vol est le « complet » ;
// l'ensemble est un « exercice ».
//
// API :
//   parseLandings(text) → { rows, skipped, format } : les touchers d'un fichier, du plus ancien au plus récent ; format 'rich' (en-tête
//     nommé : Timestamp, Aircraft, Score, TouchdownFPM, PeakG…) ou 'legacy' (journal Landing Rate for Lua v1.83, colonnes par
//     position) ; skipped : les lignes écartées (sans heure ni type) ; lève l'Error de parseCsv pour un texte illisible.
//     Un toucher : { at, stamp, icao, fpm, g, floatS, noseDegS, gsKt, score, flare, aggressive, estimated, suspect } —
//       at : l'heure en ms, lue comme l'heure du POSTE (le fichier n'a pas de fuseau ; la V2 la lisait ainsi) ; stamp « AAAA-MM-JJ hh:mm:ss » ;
//       fpm : le taux au toucher en ft/min, POSITIF (la source l'écrit négatif) ; g : le pic de G ; floatS : le flottement (s) ;
//       noseDegS : la rotation du nez (°/s) ; gsKt : la vitesse sol MESURÉE par la source (null si absente ou estimée : jamais
//       estimée ici) ; score : 0 à 100 ; flare : 'veryGood' | 'good' | 'goodEarly' | 'goodLate' | 'average' | 'poor' |
//       'poorEarly' | 'poorLate' | null ; aggressive : vrai pour un arrondi dit agressif ;
//       estimated : les champs que la SOURCE dit estimés, parmi 'score', 'g', 'fpm', 'floatS', 'noseDegS' ;
//       suspect : vrai hors des règles de plausibilité de la V2 (|FPM| > 5000 ou absent, G mesuré hors 0,1–12, vitesse sol hors
//       25–250 kt, |assiette| > 40°, |inclinaison| > 45°) — un toucher suspect n'entre dans aucun calcul.
//   touchesOf(rows, { start, end, icao }, { beforeMin = 5, afterMin = 15 }) → les touchers d'un vol, du premier au dernier : même type
//     (code OACI), heure entre start − beforeMin et end + afterMin (start, end : ms ou date ISO), suspects écartés.
//   exerciseOf(touches) → { kind, touches, complete, rates } | null : kind 'landing' (un seul toucher) ou 'exercise' (plusieurs, le
//     dernier est le complet) ; rates : les taux dans l'ordre (la progression) ; null sans toucher.
//   slopeDeg(fpm, gsKt) → la pente au toucher en degrés, atan(taux ÷ vitesse sol) (proposition de l'ergonome, 10/12) ; null sans
//     vitesse sol mesurée.
//   typeMedian(rows, icao, { before, min = 4 }) → { fpm, n } | null : la médiane des taux des touchers de ce type (avant `before`, ms ou
//     ISO, quand il est donné), suspects et taux estimés écartés ; null sous `min` touchers.
//   compareRate(fpm, median, tol = 0.10) → 'softer' | 'firmer' | 'close' | null : un taux face à la médiane, proche à ±10 %.
//   mostFlown(rows, { from, to }) → le code OACI du type le plus touché sur la période (le plus récent en cas d'égalité) ou null.
//   trendOf(rows, icao, { from, to, min = 4 }) → { first, second, n } | null : les médianes des taux de la première et de la seconde
//     moitié des touchers du type sur la période (la phrase de l'activité : « vos touchers passent de 280 à 210 ft/min… ») ; null
//     sous `min` touchers.

import {
  parseCsv
} from '../../frame/lib/csv.js';

const MAX_TOUCHES = 20000;
const ICAO = /^[A-Z][A-Z0-9]{1,3}$/;
const STAMP = /^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2}):(\d{2})/;
// les noms de champs estimés que la source écrit (EstimatedFields, « ; ») → les noms de ce module ; tout autre nom est ignoré
const EST = {
  Score: 'score',
  PeakG: 'g',
  TouchdownFPM: 'fpm',
  FloatSeconds: 'floatS',
  NoseRateDegSec: 'noseDegS'
};

/** Un nombre lu dans une cellule ; null pour vide, « inf », « nan » ou un texte qui n'est pas un nombre (la V2 : `num`). */
const num = v => {
  const s = String(v ?? '').trim();
  if (!s || /^[+-]?(inf|nan)$/i.test(s)) return null;
  const n = Number(s);
  return Number.isFinite(n) ? n : null;
};
/** Une valeur gardée seulement dans [lo, hi] (sinon null). */
const within = (v, lo, hi) => v !== null && v >= lo && v <= hi ? v : null;
/** Une heure en ms : un nombre tel quel, sinon une date lue (ISO) ; null si illisible. */
const ms = v => typeof v === 'number' ? (Number.isFinite(v) ? v : null) : (Number.isFinite(Date.parse(String(v ?? ''))) ? Date.parse(String(
  v)) : null);

/** L'horodatage d'une ligne : { at, stamp } (l'heure du poste, comme la V2 : `parseTimestamp`) ou null. */
function stampOf(s) {
  const m = STAMP.exec(String(s ?? '').trim());
  if (!m) return null;
  const [y, mo, d, h, mi, se] = m.slice(1).map(Number);
  if (mo < 1 || mo > 12 || d < 1 || d > 31 || h > 23 || mi > 59 || se > 59) return null;
  const at = new Date(y, mo - 1, d, h, mi, se).getTime();
  return Number.isFinite(at) ? {
    at,
    stamp: `${m[1]}-${m[2]}-${m[3]} ${m[4]}:${m[5]}:${m[6]}`
  } : null;
}

/** L'appréciation d'arrondi de la source ramenée à un code fermé (la V2 : `translateFlare`, `normalizeLogFlare`) : { flare, aggressive }.
 *  Le texte de la source n'est jamais rendu. */
export function flareCode(s) {
  const l = String(s ?? '').toLowerCase().slice(0, 80),
    early = l.includes('early'),
    late = l.includes('late');
  let flare = null;
  if (l.includes('very good')) flare = 'veryGood';
  else if (l.includes('good') && !l.includes('poor')) flare = early ? 'goodEarly' : late ? 'goodLate' : 'good';
  else if (l.includes('poor')) flare = early ? 'poorEarly' : late ? 'poorLate' : 'poor';
  else if (l.includes('average')) flare = 'average';
  return {
    flare,
    aggressive: l.includes('aggressive')
  };
}

/** Le code OACI d'un type (2 à 4 signes, une lettre en tête), en majuscules ; '' sinon. */
const icaoOf = s => {
  const v = String(s ?? '').trim().toUpperCase().slice(0, 8);
  return ICAO.test(v) ? v : '';
};

/** Un toucher complet à partir de ses valeurs lues, bornées ; suspect selon les règles de plausibilité de la V2. */
function touch(t, icao, v, estimated, flareText) {
  const est = new Set(estimated);
  const fpmRaw = v.fpm,
    gRaw = v.g,
    gsRaw = v.gs;
  const suspect = fpmRaw === null || Math.abs(fpmRaw) > 5000 ||
    (gRaw !== null && !est.has('g') && (gRaw < .1 || gRaw > 12)) ||
    (gsRaw !== null && (gsRaw < 25 || gsRaw > 250)) ||
    (v.pitch !== null && Math.abs(v.pitch) > 40) || (v.bank !== null && Math.abs(v.bank) > 45);
  return {
    at: t.at,
    stamp: t.stamp,
    icao,
    fpm: fpmRaw === null ? null : Math.min(5000, Math.abs(fpmRaw)),
    g: within(gRaw, 0, 12),
    floatS: within(v.float, 0, 600),
    noseDegS: within(v.nose, -200, 200),
    gsKt: within(gsRaw, 0, 400),
    score: within(v.score, 0, 100),
    ...flareCode(flareText),
    estimated: [...est],
    suspect
  };
}

/** Les touchers d'un fichier d'atterrissage (voir l'en-tête). */
export function parseLandings(text) {
  const {
    records
  } = parseCsv(String(text ?? ''));
  const head = (records[0] || []).map(s => String(s).trim().replace(/^﻿/, ''));
  const has = k => head.includes(k);
  const rich = has('Timestamp') && has('Aircraft') && has('Score') && has('TouchdownFPM') && has('PeakG');
  const header = has('Timestamp') && has('Aircraft');
  const rows = [];
  let skipped = 0;
  const body = rich || header ? records.slice(1) : records;
  for (const r of body) {
    if (rows.length >= MAX_TOUCHES) {
      skipped++;
      continue;
    }
    let t, icao, made;
    if (rich) {
      const o = {};
      head.forEach((k, i) => o[k] = r[i] ?? '');
      t = stampOf(o.Timestamp);
      icao = icaoOf(o.PLANE_ICAO || o.ICAO || o.Aircraft);
      if (t && icao) {
        const estimated = String(o.EstimatedFields ?? '').slice(0, 200).split(';').map(x => EST[x.trim()]).filter(Boolean);
        const gsEstimated = String(o.EstimatedFields ?? '').split(';').some(x => x.trim() === 'GroundspeedKts');
        made = touch(t, icao, {
          fpm: num(o.TouchdownFPM),
          g: num(o.PeakG),
          float: num(o.FloatSeconds),
          nose: num(o.NoseRateDegSec),
          gs: gsEstimated ? null : num(o.GroundspeedKts), // une vitesse sol estimée n'est jamais montrée comme mesurée
          score: num(o.Score),
          pitch: num(o.PitchDeg),
          bank: num(o.BankDeg)
        }, estimated, o.Flare);
      }
    } else { // le journal Landing Rate for Lua v1.83 : Timestamp, PLANE_ICAO, Landing Rate, Landing G-Force, Nose Rate, Floating Time, Flare
      t = stampOf(r[0]);
      icao = icaoOf(r[1]);
      if (t && icao) made = touch(t, icao, {
        fpm: num(r[2]),
        g: num(r[3]),
        float: num(r[5]),
        nose: num(r[4]),
        gs: null,
        score: null,
        pitch: null,
        bank: null
      }, [], r[6]);
    }
    if (made) rows.push(made);
    else skipped++;
  }
  rows.sort((a, b) => a.at - b.at);
  return {
    rows,
    skipped,
    format: rich ? 'rich' : 'legacy'
  };
}

/** Les touchers d'un vol (voir l'en-tête) : même type, dans la fenêtre du vol élargie, suspects écartés, du premier au dernier. */
export function touchesOf(rows, w, o) {
  const {
    start,
    end,
    icao
  } = w || {}, {
    beforeMin = 5,
    afterMin = 15
  } = o || {}; // null compris : aucune fonction ne lève
  const s = ms(start),
    e = ms(end) ?? s,
    k = icaoOf(icao);
  if (s === null || e === null || !k || !Array.isArray(rows)) return [];
  const lo = s - beforeMin * 60000,
    hi = e + afterMin * 60000;
  return rows.filter(r => r && !r.suspect && r.icao === k && r.at >= lo && r.at <= hi).sort((a, b) => a.at - b.at);
}

/** L'exercice d'un vol (voir l'en-tête) : un toucher seul est un atterrissage ; plusieurs, le dernier est le complet. */
export function exerciseOf(touches) {
  const list = Array.isArray(touches) ? touches.filter(Boolean) : [];
  if (!list.length) return null;
  return {
    kind: list.length > 1 ? 'exercise' : 'landing',
    touches: list,
    complete: list.at(-1),
    rates: list.map(x => x.fpm)
  };
}

/** La pente au toucher (degrés) : atan(taux ÷ vitesse sol), la vitesse sol en ft/min (1 kt = 6076,12 ft/h) ; null sans vitesse sol. */
export function slopeDeg(fpm, gsKt) {
  if (!Number.isFinite(fpm) || !Number.isFinite(gsKt) || gsKt <= 0) return null;
  return Math.atan(Math.abs(fpm) / (gsKt * 6076.12 / 60)) * 180 / Math.PI;
}

/** La médiane d'une liste de nombres (non vide). */
const median = a => {
  const s = [...a].sort((x, y) => x - y),
    m = s.length >> 1;
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
};
/** Les taux exploitables d'une liste de touchers : mesurés (jamais estimés), touchers non suspects. */
const rates = list => list.filter(r => r && !r.suspect && r.fpm !== null && !r.estimated.includes('fpm')).map(r => r.fpm);

/** La médiane des taux d'un type (voir l'en-tête). */
export function typeMedian(rows, icao, o) {
  const {
    before,
    min = 4
  } = o || {};
  const k = icaoOf(icao),
    b = before === undefined ? null : ms(before);
  if (!k || !Array.isArray(rows)) return null;
  const v = rates(rows.filter(r => r?.icao === k && (b === null || r.at < b)));
  return v.length >= min ? {
    fpm: median(v),
    n: v.length
  } : null;
}

/** Un taux face à une médiane (voir l'en-tête) : plus doux, plus ferme, ou proche à ±tol. */
export function compareRate(fpm, median, tol = .10) {
  if (!Number.isFinite(fpm) || !Number.isFinite(median) || median <= 0) return null;
  const d = (fpm - median) / median;
  return Math.abs(d) <= tol ? 'close' : d < 0 ? 'softer' : 'firmer';
}

/** Les touchers non suspects d'une période (from, to : ms ou ISO ; absents = sans borne). */
const period = (rows, from, to) => {
  const f = from === undefined ? -Infinity : ms(from) ?? -Infinity,
    t = to === undefined ? Infinity : ms(to) ?? Infinity;
  return (Array.isArray(rows) ? rows : []).filter(r => r && !r.suspect && r.at >= f && r.at <= t);
};

/** Le type le plus touché sur une période (voir l'en-tête). */
export function mostFlown(rows, o) {
  const {
    from,
    to
  } = o || {};
  const n = new Map(),
    last = new Map();
  for (const r of period(rows, from, to)) {
    n.set(r.icao, (n.get(r.icao) || 0) + 1);
    last.set(r.icao, Math.max(last.get(r.icao) ?? -Infinity, r.at));
  }
  let best = null;
  for (const [k, c] of n)
    if (best === null || c > n.get(best) || (c === n.get(best) && last.get(k) > last.get(best))) best = k;
  return best;
}

/** La tendance d'un type sur une période (voir l'en-tête) : médiane de la première moitié des touchers, puis de la seconde. */
export function trendOf(rows, icao, o) {
  const {
    from,
    to,
    min = 4
  } = o || {};
  const k = icaoOf(icao);
  if (!k) return null;
  const v = rates(period(rows, from, to).filter(r => r.icao === k).sort((a, b) => a.at - b.at));
  if (v.length < min) return null;
  const h = v.length >> 1;
  return {
    first: median(v.slice(0, h)),
    second: median(v.slice(v.length - h)),
    n: v.length
  };
}
