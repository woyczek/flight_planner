// V3 fuel — le temps sur zone par point (CONCEPTION 11/11 § 1 bis, § 1 ter) : la lecture pour le devis et la pose d'un temps. Bloc sorti tel quel
// de module.js (règle I65 : un fichier passe sous son plafond en sortant un bloc nommé, jamais en se serrant). Le vol garde route.holds
// { mot du point → { min, max, count } } (posé par la mission, modifiable sur tout point) ; le devis compte `count` et le dit, une ligne par point.
// L'écran (« ⏱ + », la ligne du champ) reste dans module.js : il lit l'état du module.

/** Les temps sur zone de la route pour le devis : [{ id, min, max, count, ft }] (le niveau du point, sinon celui du vol). */
export function holdsOf(r, levelFt) {
  const H = r?.holds && typeof r.holds === 'object' ? r.holds : {},
    pts = r?.points || [];
  return Object.entries(H).slice(0, 40).map(([id, h]) => {
    const p = pts.find(x => String(x?.id || '').toUpperCase() === id);
    return p && +h?.count > 0 ? {
      id: String(h.name || p.mission || id).slice(0, 40),
      min: +h.min > 0 ? Math.min(600, +h.min) : +h.count,
      max: +h.max > 0 ? Math.min(600, +h.max) : +h.count,
      count: Math.min(600, Math.round(+h.count)),
      ft: +p.alt_ft > 0 ? +p.alt_ft : levelFt
    } : null;
  }).filter(Boolean);
}
/** Pose (ou retire, sans valeur) le temps sur zone compté d'un point ; la fourchette de la mission est gardée. */
export function setHold(r, id, minutes) {
  const k = String(id || '').toUpperCase();
  if (!k) return;
  const H = r.holds && typeof r.holds === 'object' ? {
      ...r.holds
    } : {},
    was = H[k] || null,
    n = Number.isFinite(minutes) && minutes > 0 ? Math.min(600, Math.round(minutes)) : 0;
  if (!n) delete H[k];
  else H[k] = {
    min: was?.min ?? n,
    max: was?.max ?? n,
    count: n,
    ...(was?.name ? {
      name: was.name
    } : {})
  };
  r.holds = H;
}
