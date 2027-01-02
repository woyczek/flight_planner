// V3 fuel — l'ÉTAT DU RAD que la ligne noRad dit (lot n° 10 de « RAD automatique », cadrage du 23 déc. 2026, D1, D6 ; chemin unique du 29 déc. 2026,
// accord AeroDB ↔ Features) : Carburant ne DEMANDE plus le RAD. La prise part du besoin du vol (frame/lib/need_flight.js → reference.need rend la
// ligne { layer: 'fra-rad', wait, dep, arr, fl, rules, date } → take appelle aerodb.radEnsure, seul appelant) ; AeroDB suit la prise (un seul
// sondeur, chez lui) et émet aerodb.on('rad') sans charge à chaque changement d'état. Ici : à ce signal (et à l'ouverture), radState() est relu
// et réduit aux listes fermées du cadrage § 3 n° 9 ; la ligne que l'écran en tire est dans route_refused.js (UN seul endroit : celle de noRad).
// D1 : rien de ce qui est affiché (la liste, la route prise, le niveau Auto) ne change ; seule la ligne change, sur place, et le geste
// « Recalculer avec le RAD » refait le calcul. La règle de l'ergonome (29 déc. 2026) : un vol IFR au FL195 ou plus ATTEND le RAD qui court
// (mustWait, le geste gardé par auto_wait.js, relancé à la fin de la prise : onEnd) ; plus bas, le calcul part aussitôt ; VFR ou sans niveau : rien.
// Ce fichier ne dépend que des codes de fault_text.js et de la bande de niveau du cadre (route_refused.js et module.js l'importent).

import {
  FAULT_CODES
} from '../../frame/lib/fault_text.js'; // les codes fermés des fautes du lanceur
import {
  bandOfFlight
} from '../../frame/lib/need_flight.js'; // la bande du vol, comme le besoin la dit à AeroDB
import {
  levelBand
} from '../../frame/lib/current_flight.js';

/** Les états et les raisons que le lanceur peut dire (listes fermées) : un autre mot n'est pas dit. */
const STATES = ['held', 'read', 'unchanged', 'queued', 'running', 'refused', 'failed', 'not-needed', 'out-of-range'],
  UNREAD = ['format', 'archive', 'shape', 'too-large'], // le fichier est là, il ne se lit pas
  LATER = ['network', 'too-slow', 'child', 'write', 'no-book',
    'cycle'
  ]; // les autres causes d'un échec dites : une faute fermée du lanceur, sinon « n'a pas abouti »

let painter = null, // la fonction qui récrit la ligne sur place (route_refused.js)
  cur = null; // l'écran (S de module.js) qui suit la prise

/** Pose la fonction qui redessine la ligne quand l'état change (route_refused.js, à son chargement) ; elle reçoit l'écran et ce que dit view(). */
export const onChange = fn => {
  painter = fn;
};

/** Ce que la prise PREND (AeroDB c64ebf4c5c, les clés du lanceur de BUGS 3c3dc326b7 ; le relais, 31 déc. 2026 : ne pas écrire « RAD » quand seuls les points FRA sont
 *  pris) : `taking` pendant le travail ('rad' | 'fra'), `took` à sa fin ('rad' | 'fra' | 'both'). Un autre mot, ou rien (un lanceur plus ancien) : '' — la ligne dit le RAD,
 *  comme avant. */
const PARTS = ['rad', 'fra'],
  TOOK = ['rad', 'fra', 'both'],
  FRA_STATES = ['held', 'read', 'refused', 'failed'];

/** Un état fermé du lanceur (le haut de la réponse, ou son `fra`) : la cause, le code d'une faute fermée, le code HTTP, et `counted` (true : aucune autre demande
 *  automatique avant le prochain cycle ; false : rien de gardé, hors ligne par exemple ; null : pas dit). */
const closed = r => ({
  state: r.state,
  reason: typeof r.reason === 'string' ? r.reason : '',
  code: FAULT_CODES.includes(r.code) ? r.code : '', // le code d'une faute fermée du lanceur (frame/lib/fault_text.js), s'il en porte un
  status: Number.isInteger(+r.status) && +r.status > 0 ? +r.status : 0,
  counted: typeof r.counted === 'boolean' ? r.counted : null
});

/** Ce que le lanceur a dit, réduit aux listes fermées ; null si ce n'est pas un état connu. */
const readState = r => STATES.includes(r?.state) ? {
  ...closed(r),
  taking: PARTS.includes(r.taking) ? r.taking : '',
  took: TOOK.includes(r.took) ? r.took : '',
  fra: r.fra && typeof r.fra === 'object' && FRA_STATES.includes(r.fra.state) ? closed(r.fra) : null
} : null;

const running = st => st === 'running' || st === 'queued';

/** Retient l'état dit et redessine la ligne s'il a changé ; la prise finie (elle courait), le geste qui l'attendait part (s.onRadEnd, module.js).
 *  Le PREMIER état connu, qu'un geste a pu attendre (mustWait, K3326) : une prise qui ne court pas le lâche aussitôt ; une prise qui court le garde jusqu'à
 *  sa fin (s.onRadTaking : la borne du suivi d'AeroDB). `first` : la réponse de la première lecture — illisible, elle lâche le geste aussi. */
function apply(s, r, first = false) {
  const n = s.radNeed,
    got = readState(r);
  if (!n || !got) return void(first && s.onRadEnd?.());
  const fresh = !n.rad; // le premier état connu, de quelque lecture qu'il vienne
  if (fresh && !running(got.state)) queueMicrotask(() => s.onRadEnd?.());
  const before = n.rad?.state,
    was = n.rad?.taking,
    same = JSON.stringify(n.rad || null) === JSON.stringify(
      got); // tout ce que la ligne dit (cause, compté, ce qui est pris), pas l'état seul
  if (running(before) || running(got.state)) n.wasRunning = true;
  if (got.state === 'running' && before !== 'running') n.since = Date
    .now(); // la prise vue tourner : le suivi d'AeroDB court depuis ce moment, à peu près
  n.rad = got;
  if (same) return;
  if (before === got.state) { // le même état dit autrement (du RAD aux points FRA, une autre cause) : la ligne, et la phrase de l'attente
    painter?.(s, view());
    if (was !== got.taking) s.onRadTaking?.();
    return;
  }
  painter?.(s, view());
  if (running(before) && !running(got.state)) s.onRadEnd?.();
  else if (fresh && running(got.state)) s.onRadTaking?.();
}

/** Relit l'état de la prise (aerodb.radState) : à l'ouverture et à chaque signal 'rad' d'AeroDB. Sans radState : rien, et rien n'est dit. */
export function read(s) {
  const A = s?.ctx?.aerodb;
  if (typeof A?.radState !== 'function') return;
  const n = s.radNeed ||= {},
    first = !n.rad && !n.asking; // la première lecture : un geste touché avant sa réponse l'attend (mustWait)
  cur = s;
  if (first) n.asking = Date.now();
  const done = () => first && (n.asking = 0);
  Promise.resolve().then(() => A.radState()).then(r => (done(), apply(s, r, first)), () => (done(), first && s.onRadEnd?.()));
}

/** Le vol écrit ou repris : retient son trajet (les notes flottantes : une fois par sorte et par trajet ; la ligne d'arrivée : une fois par
 *  trajet). Rien n'est demandé au lanceur. */
export function track(s) {
  if (!s || typeof s.ctx?.aerodb?.radState !== 'function') return;
  cur = s;
  const r = s.flight?.route || {},
    n = s.radNeed ||= {},
    leg = `${String(r.dep || '').trim().toUpperCase()}>${String(r.arr || '').trim().toUpperCase()}`;
  if (!n.click) { // le geste « Recalculer avec le RAD » : la ligne d'arrivée s'efface (un calcul encore sans RAD reprend sa phrase)
    n.click = e => {
      if (e.target?.closest?.('[data-radredo]')) n.redone = true;
    };
    document.addEventListener('click', n.click, true);
    s.stops?.push(() => document.removeEventListener('click', n.click, true));
  }
  if (n.leg !== leg) { // un autre trajet : ses notes et sa ligne d'arrivée à lui, même si le niveau change en route
    n.leg = leg;
    n.said = {};
    n.wasRunning = running(n.rad?.state);
    n.redone = false;
  }
  if (!n.rad) read(s);
}

/** Le geste de calcul attend-il le RAD ? Un vol IFR (pas VFR) dans la bande haute (FL195 ou plus) pendant que la prise TOURNE ; sinon il part
 *  aussitôt (le relais, 29 déc. 2026 : aucun frein au premier calcul) : interrupteur éteint, lanceur sans le verbe ou absent (not-needed), échec,
 *  RAD pas publié (out-of-range), lanceur occupé par un autre travail (queued). */
export function mustWait(s) {
  const n = s?.radNeed,
    rules = String(s?.flight?.route?.rules || '').trim().toUpperCase();
  return !!n && (n.rad?.state === 'running' || !n.rad && !!n.asking) && rules !== 'V' && bandOfFlight(s.flight, levelBand) === 'high' &&
    left(s) > 0;
}

/** Ce qui reste du suivi d'AeroDB (20 relectures au pas de 3 s : une minute depuis la prise vue tourner) ; au-delà plus aucun signal ne vient :
 *  l'attente finit d'elle-même et le calcul part sans le RAD (le relais, 29 déc. 2026). En millisecondes, 0 quand il est fini. */
export const FOLLOW_MS = 60000;
/** K3326 (le relais, 2 janv. 2027 : sous charge, « Calculer » partait avant la première lecture de l'état et le vol IFR haut était calculé sans le RAD qui
 *  courait) : un geste touché avant la réponse de la PREMIÈRE lecture l'attend, au plus ASK_MS ; elle dit qu'aucune prise ne court : il part aussitôt. */
export const ASK_MS = 5000;
export const left = s => {
  const n = s?.radNeed;
  return Math.max(0, n?.rad?.state === 'running' || !n?.asking ? (n?.since || 0) + FOLLOW_MS - Date.now() : n.asking + ASK_MS - Date
    .now());
};

/** L'échec d'une partie (le haut de la réponse, ou son `fra`) : { kind: 'refused' | 'unread' | 'fault' | 'general', what, code, counted } ; null : rien à dire. */
function failOf(r, what) {
  if (r.state === 'refused') return r.reason === 'http' && r.status ? {
    kind: 'refused',
    what
  } : null; // le code HTTP ne s'affiche pas, mais il faut qu'il y soit
  if (r.state !== 'failed') return null;
  if (UNREAD.includes(r.reason)) return {
    kind: 'unread',
    what
  };
  if (!LATER.includes(r.reason)) return null; // un code qu'AeroDB n'a pas nommé : pas de texte autour
  const code = r.code || (r.reason === 'network' ? 'network' : ''), // une faute fermée du lanceur : sa phrase commune
    counted = r.counted === true; // « aucune autre demande avant le prochain cycle » : seulement quand le lanceur le dit
  return code ? {
    kind: 'fault',
    what,
    code,
    counted
  } : {
    kind: 'general',
    what,
    counted
  };
}

/** Ce que la ligne dit : { kind: 'running' | 'landed' | 'refused' | 'unread' | 'fault' | 'general', what: 'rad' | 'fra' | 'both', code, counted, then } ;
 *  null : la ligne ordinaire de noRad. `what` nomme ce qui est pris (taking pendant, took à la fin ; jamais l'état seul) ; `then` : l'échec des points FRA quand
 *  le RAD, pris avec eux, est arrivé.
 *  - refused : le site d'Eurocontrol a refusé (le code HTTP ne s'affiche pas).
 *  - unread : le fichier est là, il ne se lit pas.
 *  - fault : une cause fermée du lanceur, dite par la fonction commune des fautes (code : denied, missing, network, invalid, failed).
 *  - general : le dernier recours, une cause sans mots propres. */
export function view() {
  const n = cur?.radNeed,
    r = n?.rad;
  if (!r) return null;
  if (running(r.state)) return {
    kind: 'running',
    what: r.taking || 'rad'
  };
  const top = r.took === 'fra' ? 'fra' : 'rad', // le haut de la réponse : le RAD quand il était pris, sinon les points FRA
    fraFail = r.took === 'both' && r.fra ? failOf(r.fra, 'fra') : null;
  if (['read', 'unchanged', 'held'].includes(r.state)) {
    if (!n.wasRunning || n.redone) return null;
    return {
      kind: 'landed',
      what: fraFail ? 'rad' : r.took || 'rad',
      then: fraFail
    };
  }
  return failOf(r, top);
}

export const screen = () => cur;
