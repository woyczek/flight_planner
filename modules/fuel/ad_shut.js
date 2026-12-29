/** K2927 : un terrain que la base dit fermé est dit tel dans la liste des points de la Route de Carburant, avec le mot d'AeroDB
 *  (natureWord('ferme'), [fr, en, de, es], jamais recopié ici). Sorti de module.js (plafond I65) sans rien changer à la règle. */

/**
 * Les mots « fermé » quand le code `id` est un terrain dont la fiche dit la nature 'ferme' (natureOf) ; null pour tout autre point, et
 * avec une base sans ces deux fonctions. La fiche est demandée une fois par code (coords) et gardée dans `S.adShut` ; à la réponse,
 * `redraw` est appelé (il vérifie lui-même que le montage est le même et que le pilote ne tape pas dans la liste). Aucune autre nature n'est dite ici.
 * @param {object} S l'état du module (S.ctx.aerodb, S.AD.isCode)
 * @param {string} id le code du point
 * @param {() => void} redraw le nouveau dessin de la liste
 * @returns {string[] | null}
 */
export function adShut(S, id, redraw) {
  const A = S.ctx?.aerodb,
    code = String(id || '').trim().toUpperCase(),
    seen = S.adShut ||= new Map();
  if (typeof A?.natureOf !== 'function' || typeof A?.natureWord !== 'function' || !S.AD?.isCode?.(code)) return null;
  if (!seen.has(code)) {
    seen.set(code, null);
    Promise.resolve().then(() => A.coords(code)).then(place => {
      if (A.natureOf(place) !== 'ferme') return;
      seen.set(code, A.natureWord('ferme'));
      redraw();
    }, () => seen.delete(code)); // une base qui n'a pas répondu : redemandé au prochain dessin
  }
  return seen.get(code);
}
