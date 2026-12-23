// V3 fuel — les mentions des routes proposées (SOG-0545), extraites de module.js (plafond I65, aucun changement de comportement) : pures.
//   figCmp(x, y) comparer deux nombres ou fourchettes ; figMarks(list) → Map clé → { fast, eco }
/** Comparer deux nombres ou fourchettes : par le haut, puis par le bas ; un absent passe après. */
export function figCmp(x, y) {
  const hi = v => Array.isArray(v) ? v[1] : v,
    lo = v => Array.isArray(v) ? v[0] : v;
  if (x == null || y == null) return (x == null) - (y == null);
  return hi(x) - hi(y) || lo(x) - lo(y);
}
/** Les mentions (l'ergonome) : au meilleur temps et au moindre carburant d'étape parmi les routes chiffrées données (jamais une route qui
 *  enfreint : l'appelant les écarte), s'il y en a deux au moins ; une route peut avoir les deux. SOG-0545 (l'ergonome, 23/11) : la valeur
 *  SANS VENT est comparée (min0, trip0 : la même hypothèse pour toutes les lignes), arrondie comme l'écran l'écrit ; la meilleure à égalité
 *  avec une autre : pas de mention. list : [[clé, { min0, trip0 }]] → Map clé → { fast, eco }. */
export function figMarks(list) {
  const ok = list.filter(([, g]) => g && Number.isFinite(g.min0) && Number.isFinite(g.trip0)),
    out = new Map();
  if (ok.length < 2) return out;
  for (const [k, w] of [
      ['min0', 'fast'],
      ['trip0', 'eco']
    ]) {
    const v = g => Math.round(g[k]),
      sorted = [...ok].sort(([, a], [, b]) => v(a) - v(b));
    if (v(sorted[0][1]) < v(sorted[1][1])) out.set(sorted[0][0], {
      ...out.get(sorted[0][0]),
      [w]: true
    });
  }
  return out;
}
