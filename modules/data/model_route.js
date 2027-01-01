// V3 data — le calcul pur de la ligne « Route (RAD, points FRA) » (SPEC § 5.7, SOG-0125) : la lecture fermée de ce que rend le travail route/import-rad (le plan à blanc, la fin de l'import), les cycles
// présents sur ce poste et l'état de la ligne. Aucun accès à la page, au lanceur ni au dépôt ; tout ce que le lanceur ou un fichier de cache dit est lu comme une entrée non fiable (§ 10.36).
import {
  dayIso
} from './zone_stale.js'; // LE lecteur d'une date de Données (SOG-0927 n° 8) : « AAAA-MM-JJ » ou null, jamais ''

import {
  cycleDateOf,
  pickState,
  staleLevel
} from './model_screen.js';

/** Le travail du lanceur : le jeu « route » et son verbe d'import (tools/regen/route.py, frame/aerodb/INTEGRATION.md « Route computation »). */
export const ROUTE_JOB = Object.freeze({
  set: 'route',
  verb: 'import-rad',
  key: 'route/import-rad'
});
const MAX_FILES = 12;
const BOOK = /^[A-Za-z0-9][A-Za-z0-9._ ()+-]{0,118}\.xlsx$/i;
const CODE = /^[\w-]{1,40}$/;
/** Les motifs de fin de l'import que l'écran dit avec ses mots (TX.route.failWhy) ; tout autre mot du lanceur n'est pas un motif. */
export const ROUTE_WHY = Object.freeze(['no-fra']);
/** Une taille en octets : un entier fini, 0 ou plus ; null sinon. */
const bytes = v => Number.isSafeInteger(v) && v >= 0 ? v : null;
/** Un texte court sans caractère de commande ; '' sinon. */
const short = (v, n = 120) => typeof v === 'string' ? v.replace(/[\p{Cc}\p{Zl}\p{Zp}]/gu, ' ').trim().slice(0, n) : '';
/** Une liste de dates de cycles propres, sans doublon, du plus ancien au plus récent. */
const days = v => [...new Set((Array.isArray(v) ? v : []).map(dayIso).filter(Boolean))].sort();
/** Les classeurs d'un plan ou d'une fin : [{ name, size, kind: 'rad' | 'fra', cycle, title }] ; un nom hors règle (chemin, extension), une taille ou un genre invalides sont écartés. */
function filesOf(list) {
  const out = [];
  for (const f of (Array.isArray(list) ? list : []).slice(0, MAX_FILES * 2)) {
    const name = typeof f?.name === 'string' && BOOK.test(f.name) ? f.name : '',
      size = bytes(f?.size);
    if (!name || size === null || !['rad', 'fra'].includes(f.kind) || out.some(x => x.name === name) || out.length >= MAX_FILES) continue;
    out.push({
      name,
      size,
      kind: f.kind,
      cycle: dayIso(f.cycle),
      title: f.kind === 'rad' ? short(f.title, 80) : ''
    });
  }
  return out;
}
/** Les échecs : [{ name, error }] (le nom court, le code court de l'erreur du lanceur). */
function failedOf(list) {
  return (Array.isArray(list) ? list : []).slice(0, MAX_FILES * 2).map(f => ({
    name: short(f?.name, 120),
    error: typeof f?.error === 'string' && CODE.test(f.error) ? f.error : ''
  })).filter(f => f.name);
}
/** La fin du plan à blanc (la vue finale du travail, `{ state, result }`) : { kind: 'plan' | 'none' | 'failed' | 'cancelled', files, failed }. `none` : rien dans Téléchargements ; `failed` : le travail n'a pas rendu de plan lisible. */
export function planOf(final) {
  if (final?.state === 'cancelled' || final?.cancelled) return {
    kind: 'cancelled',
    files: [],
    failed: []
  };
  const r = final?.state === 'done' && final.result !== null && typeof final.result === 'object' ? final.result : null;
  if (!r || r.ok === false) return {
    kind: 'failed',
    files: [],
    failed: failedOf(r?.failed)
  };
  const files = filesOf(r.files);
  return {
    kind: files.length ? 'plan' : 'none',
    files,
    failed: failedOf(r.failed)
  };
}
/** Les lignes FRA dont l'horaire n'est pas lu (`fraUnread` du lanceur, [{ cycle, rows }], une entrée non fiable) : leur total, compté pour les seuls cycles
 *  que cet import a pris (`fra`), un cycle une fois ; une entrée mal formée ne compte pas ; 0 sans rien (SOG-0532, lot du 20/12). */
function unreadOf(v, fra) {
  const seen = new Set();
  let n = 0;
  for (const x of Array.isArray(v) ? v.slice(0, MAX_FILES) : []) {
    const cycle = dayIso(x?.cycle);
    if (!cycle || !fra.includes(cycle) || seen.has(cycle) || !Number.isInteger(x.rows) || x.rows < 1 || x.rows > 1e6) continue;
    seen.add(cycle);
    n += x.rows;
  }
  return n;
}
/** La fin de l'import réel : { kind: 'done' | 'partial' | 'failed' | 'cancelled' | 'not-shown', taken: [noms], failed, rad: [cycles], fra: [cycles], fraUnread: n, commit, message }. `taken` : seulement les noms que le plan avait montrés (`shown`). */
export function importOutcome(final, shown) {
  if (final?.state === 'cancelled' || final?.cancelled) return {
    kind: 'cancelled',
    taken: [],
    failed: [],
    rad: [],
    fra: [],
    fraUnread: 0,
    commit: null,
    why: ''
  };
  const r = final?.result !== null && typeof final?.result === 'object' ? final.result : null,
    names = new Set((shown || []).map(f => f.name)),
    taken = (Array.isArray(r?.taken) ? r.taken : []).filter(n => typeof n === 'string' && names.has(n)),
    reason = typeof r?.reason === 'string' && CODE.test(r.reason) ? r.reason : '',
    kind = !r || final.state !== 'done' ? 'failed' : reason === 'not-shown' ? 'not-shown' : reason === 'cancelled' ? 'cancelled' : r.ok ===
    true ? 'done' : taken.length ? 'partial' : 'failed';
  return {
    kind,
    taken,
    failed: failedOf(r?.failed),
    rad: days(r?.rad),
    fra: days(r?.fra),
    fraUnread: unreadOf(r?.fraUnread, days(r?.fra)),
    commit: typeof r?.commit === 'string' && /^[0-9a-f]{7,40}$/.test(r.commit) ? r.commit : null,
    why: ROUTE_WHY.includes(reason) ? reason : '' // le motif FERMÉ que le lanceur donne ; son texte reste à sa console, jamais à l'écran
  };
}
/** Le travail du lanceur qui dit ce que ce poste tient : `route/rad-state` (lecture seule, aucun réseau, rien d'écrit ; tools/regen/rad.py). L'état de la ligne se lit de SA réponse seule : les noms des fichiers de data/local/rad/. */
export const STATE_JOB = Object.freeze({
  set: 'route',
  verb: 'rad-state',
  key: 'route/rad-state'
});
const MAX_CYCLES = 60;
/** Ce que dit la fin de `route/rad-state` (la vue finale `{ state, result }`, lue comme une entrée non fiable) : { read: true, rad: [dates], fra: [dates] }, du plus ancien au plus récent ; null quand le travail n'a pas rendu une réponse lisible (pas de vue, travail refusé ou en échec) : une lecture qui a échoué n'est jamais « aucun RAD ». */
export function heldOf(final) {
  const r = final?.state === 'done' && final.result !== null && typeof final.result === 'object' ? final.result : null;
  if (!r || r.ok !== true) return null;
  return {
    read: true,
    rad: days(r.held).slice(-MAX_CYCLES),
    fra: days(r.fra).slice(-MAX_CYCLES)
  };
}
/** L'état de la ligne comme celui des autres jeux (pickState, STATE_ORDER) : `absent` sans cycle RAD ; `stale-cycle` (ambre, puis rouge) quand le dernier cycle RAD précède celui en vigueur (le classeur est marqué, jamais purgé) ; `ok` sinon ; sans lecture (`known` null : pas de lanceur, ou la lecture n'a pas abouti) aucun verdict, `state` null. `{ state, level, cycleDate }`. */
export function routeState(known, airac, now) {
  if (!known) return {
    state: null,
    level: null,
    cycleDate: null
  };
  const last = known.rad.length ? known.rad[known.rad.length - 1] : null,
    date = last && airac ? cycleDateOf(airac, last) : null,
    stale = date && airac ? staleLevel(airac, date, now) : null,
    [state, level] = pickState({
      absent: !last,
      stale
    });
  return {
    state,
    level,
    cycleDate: date
  };
}
