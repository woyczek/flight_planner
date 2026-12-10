// V3 frame/lib (propriétaire : frame ; tout module s'en sert) — heures de l'appli Pilote : toutes en UTC avec le suffixe Z
// (« 16:30Z ») ; l'heure locale de l'appareil, entre parenthèses, seulement à côté du départ, de l'arrivée prévue et de
// la mise en route (fmtZLocal). Code pur : ni page, ni stockage, ni réseau.
//
// API (iso : date ISO, nombre de millisecondes ou Date ; illisible ou vide → '') :
//   fmtZ(iso) → « 16:30Z » ;
//   fmtZLocal(iso) → « 16:30Z (18:30) », l'heure locale de l'appareil entre parenthèses (« 16:30Z » seul si elle est
//     la même, appareil réglé en UTC) ;
//   fmtDateZ(iso, lang) → « 23/10/2026 16:30Z » : la date UTC dans l'écriture de la langue (fr, en, de, es ; fr par
//     défaut), puis l'heure UTC.
//   fmtDayZ(iso) → « 29/10 16:53Z » : le jour et le mois UTC (jj/mm, sans année, la même écriture dans toutes les langues), puis
//     l'heure UTC : « lu le … » de la ligne des procédures de Carburant.
//   SOG-0468 (4), ajoutés par Features SOG (accord de V3 Frame) — des durées, aucun mot d'une langue (les unités sont des options) :
//   two(n) → « 05 » : deux chiffres ;
//   fmtHm(min, { positive, none }) → « 1:05 » : heures et minutes d'une durée en minutes (arrondie à la minute ; négative ou illisible :
//     « 0:00 ») ; positive : une durée nulle, négative ou illisible rend `none` ('' par défaut) ;
//   fmtDur(min, { h, min, wholeHour }) → « 45 min », « 1 h 05 » : en dessous d'une heure les minutes seules, sinon heures et minutes à
//     deux chiffres ; wholeHour : « 2 h » pour une heure ronde (sinon « 2 h 00 ») ; h et min : les unités (« h », « min » par défaut).

const two = n => String(n).padStart(2, '0');
/** Date lue, ou null. */
function dateOf(iso) {
  if (iso === null || iso === undefined || iso === '') return null;
  const d = iso instanceof Date ? iso : new Date(iso);
  return Number.isFinite(d.getTime()) ? d : null;
}
/** « 16:30Z ». */
export function fmtZ(iso) {
  const d = dateOf(iso);
  return d ? `${two(d.getUTCHours())}:${two(d.getUTCMinutes())}Z` : '';
}
/** « 16:30Z (18:30) » : l'heure UTC, puis l'heure locale de l'appareil. */
export function fmtZLocal(iso) {
  const d = dateOf(iso);
  if (!d) return '';
  const z = fmtZ(d),
    local = `${two(d.getHours())}:${two(d.getMinutes())}`;
  return local === z.slice(0, 5) ? z : `${z} (${local})`;
}
const LOCALES = {
  fr: 'fr-FR',
  en: 'en-GB',
  de: 'de-DE',
  es: 'es-ES'
};
/** « 23/10/2026 16:30Z » : la date UTC dans l'écriture de la langue, puis l'heure UTC. */
export function fmtDateZ(iso, lang = 'fr') {
  const d = dateOf(iso);
  if (!d) return '';
  const day = d.toLocaleDateString(LOCALES[lang] || LOCALES.fr, {
    timeZone: 'UTC',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit'
  });
  return `${day} ${fmtZ(d)}`;
}
/** « 29/10 16:53Z » : jour et mois UTC (jj/mm), puis l'heure UTC ; '' si la date est illisible ou vide. */
export function fmtDayZ(iso) {
  const d = dateOf(iso);
  return d ? `${two(d.getUTCDate())}/${two(d.getUTCMonth() + 1)} ${fmtZ(d)}` : '';
}

/** « 14/11 à 12 h 10 » (fr), « aujourd’hui à 12 h 10 » le jour même : l'instant à l'heure de l'APPAREIL (l'utilisateur lit sa montre), dans l'écriture de la langue ; '' si la date est illisible. Un appelant mince de FrameDayText.moment (frame/lib/day_text.js, chargé avant : un classique du cadre) : les mots de l'heure ne s'écrivent qu'à cet endroit. now : l'instant d'« aujourd'hui »
 *  (la date locale de l'appareil). L'instant UTC reste celui des tris : seule la lecture change. */
export function fmtMoment(iso, lang = 'fr', now = Date.now()) {
  const d = dateOf(iso);
  if (!d) return '';
  return window.FrameDayText.moment(d, a => a[Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(lang))], {
    relative: true,
    now
  });
}

// ---- SOG-0468 (4) : durées (ajout seul, Features SOG, accord de V3 Frame)
export {
  two
};
/** « 1:05 » : une durée en minutes en heures et minutes (voir l'en-tête). */
export function fmtHm(min, o = {}) {
  const v = Number(min),
    x = Math.round(Number.isFinite(v) ? v : 0);
  if (o.positive && !(x > 0)) return o.none ?? '';
  const t = Math.max(0, x);
  return `${Math.floor(t / 60)}:${two(t % 60)}`;
}
/** « 45 min », « 1 h 05 », « 2 h » : une durée en minutes en mots d'unités (voir l'en-tête). */
export function fmtDur(min, o = {}) {
  const v = Number(min),
    t = Math.max(0, Math.round(Number.isFinite(v) ? v : 0)),
    h = Math.floor(t / 60),
    m = t % 60,
    H = o.h ?? 'h',
    M = o.min ?? 'min';
  return !h ? `${m} ${M}` : o.wholeHour && !m ? `${h} ${H}` : `${h} ${H} ${two(m)}`;
}
