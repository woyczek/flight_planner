// V3 maps — la nature d'un terrain d'openAIP sur la Carte (l'ergonome, 23 et 24 déc. 2026) : lue par AeroDB seulement (natureOf), dite par ses mots seulement
// (natureWord, dans la langue de l'écran), jamais un mot ni un signe à nous. Le terrain est cherché par son code dans ce que la Carte a déjà lu : ce qui a
// ouvert sa fiche (S.vfrCard), la fiche d'un terrain gardé (S.adRecs : les bouts du vol, le dégagement, la fiche ouverte), les terrains dessinés, puis ceux
// lus pour la vue.
//
// API :
//   natureOfCode(code) → 'ulm' | 'planeur' | 'piste' | 'altiport' | 'hydro' | 'ferme' | null
//   natureText(nature) → le mot de cette nature dans la langue de l'écran, '' sans nature
//   closedText(code) → « fermé » (le mot de natureWord('ferme')) si AeroDB dit ce terrain fermé, '' sinon
//   withClosed(code) → le code, suivi de « fermé » pour un terrain fermé (« XXFE fermé ») : partout où le vol nomme un terrain
//   isWater(a) → vrai pour un plan d'eau : la nature « hydro » d'AeroDB, ou une piste sur l'eau (a.water) — le signe et la case « Plan d'eau »
import {
  S,
  tt
} from './state.js';

/** La nature d'AeroDB du terrain de ce code, lue sur ce que la Carte a déjà lu ; null sans fiche ou sans nature. */
export function natureOfCode(code) {
  const A = S?.ctx?.aerodb,
    k = String(code || '').trim().toUpperCase();
  if (!k || typeof A?.natureOf !== 'function') return null;
  if (S.vfrPin === k && S.vfrCard?.nature) return S.vfrCard.nature; // la fiche ouverte : la nature de ce qui l'a ouverte (vfr.js pinAd)
  const R = window.MapsRender,
    rec = S.adRecs?.get(k) || [...(S.adHits || []).map(h => h.a), ...(S.data?.data?.aerodromes || [])].find(a => R.adCode(a) === k);
  return rec ? A.natureOf(rec) : null;
}
/** Le mot d'une nature dans la langue de l'écran ; '' pour null ou une valeur hors de la table d'AeroDB. */
export function natureText(nature) {
  const w = nature ? S?.ctx?.aerodb?.natureWord?.(nature) : null;
  return w ? tt(w) : '';
}
/** SOG-1049 (l'ergonome ; le lac du Der, l'utilisateur, 31 déc. 2026) : un plan d'eau est la nature « hydro » d'AeroDB OU une piste sur l'eau (`water`, lu de la
 *  surface d'une piste, shared/aero_sources.js) — une hydrosurface sans piste décrite n'a pas `water`. La même règle pour le signe (draw.js → render.js) et pour
 *  la case de « Terrains » (layers.js adKind). */
export const isWater = a => !!a?.water || S?.ctx?.aerodb?.natureOf?.(a) === 'hydro';
/** « fermé » à côté du code d'un terrain qu'AeroDB dit fermé, '' sinon. */
export const closedText = code => natureOfCode(code) === 'ferme' ? natureText('ferme') : '';
/** Le code tel que le vol le nomme : suivi de « fermé » pour un terrain fermé, jamais une alerte ni une question (l'ergonome, 24 déc. 2026). */
export const withClosed = code => [code, closedText(code)].filter(Boolean).join(' ');
