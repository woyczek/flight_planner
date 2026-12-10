// V3 stats — la forme écrite d'un carburant mesuré (SOG-0896, l'ergonome, 10 déc. 2026) : UNE fonction, appelée par chaque écran qui
// dit un carburant des journaux Fuel Phase Monitor (le pli « Mesures » du compte rendu : la liste des vols lus et le vol gardé ; la
// fiche du compte rendu ; plus tard le débriefing d'un vol). Un total de fenêtres dont une part n'a pas de carburant connu est un
// MINIMUM et le dit : « au moins 34,5 kg », puis « mesures de carburant incomplètes : 3 min sans débit connu ». Rien de connu : « — ».
// Calcul pur : ni DOM, ni stockage, ni réseau ; les mots des quatre langues sont ici (fr, en, de, es).
//
// API :
//   fuelText(kg, unknownMin, lang) → { kg, gap } : kg = « — » (kg non fini), « 34,5 kg », ou « au moins 34,5 kg » quand unknownMin > 0 ;
//     gap = « mesures de carburant incomplètes : N min sans débit connu » quand unknownMin > 0, sinon ''. Le nombre suit la langue
//     (virgule en français), une décimale au plus. Entrées non fiables (un compte rendu enregistré) : bornées, jamais d'exception.

const LANGS = ['fr', 'en', 'de', 'es'];
const W = {
  atLeast: ['au moins {f}', 'at least {f}', 'mindestens {f}', 'al menos {f}'],
  gap: ['mesures de carburant incomplètes : {m} min sans débit connu', 'incomplete fuel measurements: {m} min without a known flow',
    'unvollständige Kraftstoffmessungen: {m} min ohne bekannten Durchfluss',
    'mediciones de combustible incompletas: {m} min sin caudal conocido'
  ]
};

/** Les mots d'une ligne de W dans la langue (le français si elle n'est pas connue), {x} remplacés. */
function say(row, lang, vals) {
  const i = Math.max(0, LANGS.indexOf(lang));
  return row[i].replace(/\{(\w+)\}/g, (m, k) => k in vals ? String(vals[k]) : m);
}

/** La forme écrite d'un carburant mesuré (voir l'en-tête). */
export function fuelText(kg, unknownMin, lang = 'fr') {
  const n = typeof kg === 'number' && Number.isFinite(kg) && kg >= 0 && kg < 1e7 ? kg : null,
    gapMin = typeof unknownMin === 'number' && Number.isFinite(unknownMin) && unknownMin > 0 ? Math.min(Math.ceil(unknownMin), 1e6) : 0,
    loc = LANGS.includes(lang) ? lang : 'fr',
    num = n === null ? '' : `${n.toLocaleString(loc, { maximumFractionDigits: 1 })} kg`;
  return {
    kg: n === null ? '—' : gapMin ? say(W.atLeast, loc, {
      f: num
    }) : num,
    gap: gapMin ? say(W.gap, loc, {
      m: gapMin
    }) : ''
  };
}
