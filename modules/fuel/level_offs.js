// V3 fuel — les paliers que les contraintes des procédures imposent au vol, lus sur le trait (SOG-1036, l'ergonome, 1 janv. 2027 : « je ne veux pas d'un
// devis et d'un trait qui racontent deux vols »). Code pur : ni DOM, ni stockage, ni texte d'écran, ni réseau.
//
// Le trait est le chemin vertical de frame/lib/vertical_path.js (verticalPlan), le seul : sous un plafond de SID il monte en pente douce jusqu'au point du
// plafond puis reprend la pente du modèle ; sous une contrainte de STAR il quitte la croisière plus tôt, à la pente du modèle, puis finit en pente douce. Il
// déplace ainsi le TOC et le TOD (marks, moved). Le devis compte, lui, une montée et une descente à la pente du modèle : ce que le trait ajoute est donc un
// PALIER, de la longueur dont le repère est déplacé, tenu à l'altitude de la contrainte (monter puis tenir le plafond ; tenir la contrainte puis descendre —
// le côté qui consomme le plus). FuelModel.quote le compte (son entrée levelOffs) et rend le TOC et le TOD du trait.
//
// Rôle :
//   levelOffsOf(plan, q, distanceNm) → { dep: [{ ft, nm }], arr: [{ ft, nm }] } pour FuelModel.quote, ou null sans repère déplacé (aucune contrainte : le
//     devis reste celui d'avant, au kilo et à la minute). `plan` : verticalPlan du devis SANS palier `q` (sa montée et sa descente de base, que le devis garde).

const EPS = .05; // NM : le seuil de verticalPlan pour « déplacé »

/** Les tronçons du trait plus doux que la pente du modèle (`slope`, ft par NM), entre `from` et `to` NM : ce que chacun a de trop long, et l'altitude de la
 *  contrainte (le bout haut du tronçon en montée : `up` ; le bout haut aussi en descente, son début). */
function gentle(path, from, to, slope, up) {
  const out = [];
  for (let i = 1; i < path.length; i++) {
    const a = path[i - 1],
      b = path[i];
    if (!(a.nm >= from - EPS && b.nm <= to + EPS)) continue;
    const over = b.nm - a.nm - Math.abs(b.ft - a.ft) / slope;
    if (over > EPS) out.push({
      ft: up ? b.ft : a.ft,
      over
    });
  }
  return out;
}
/** `total` NM de palier répartis sur ces tronçons (la longueur vient du REPÈRE du trait, la seule qui fasse foi ; les tronçons disent à quelles altitudes). */
function share(rows, total) {
  const sum = rows.reduce((t, r) => t + r.over, 0),
    by = new Map();
  if (!(sum > 0)) return [];
  for (const r of rows) by.set(r.ft, (by.get(r.ft) || 0) + r.over * total / sum);
  return [...by].filter(([ft, nm]) => ft > 0 && nm > EPS).map(([ft, nm]) => ({
    ft,
    nm
  }));
}

export function levelOffsOf(plan, q, distanceNm) {
  const path = Array.isArray(plan?.path) ? plan.path.filter(p => Number.isFinite(+p?.nm) && Number.isFinite(+p?.ft)) : [],
    marks = Array.isArray(plan?.marks) ? plan.marks : [],
    toc = marks.find(m => m?.kind === 'toc'),
    tod = marks.find(m => m?.kind === 'tod'),
    D = +distanceNm > 0 ? +distanceNm : +path.at(-1)?.nm || 0,
    level = +q?.levelFt,
    endFt = +q?.endFt > 0 ? +q.endFt : level,
    cn = +q?.climb?.nm,
    dn = +q?.descent?.nm;
  if (path.length < 2 || !(D > 0) || !(level > 0) || !(cn > 0) || !(dn > 0)) return null;
  // la longueur de chaque palier : ce dont le repère du trait est déplacé par rapport à la montée et à la descente de base du devis
  const depNm = toc?.moved && Number.isFinite(+toc.nm) ? +toc.nm - cn : 0,
    arrNm = tod?.moved && Number.isFinite(+tod.nm) ? D - dn - +tod.nm : 0,
    dep = depNm > EPS ? share(gentle(path, 0, +toc.nm, level / cn, true), depNm) : [],
    arr = arrNm > EPS ? share(gentle(path, +tod.nm, D, endFt / dn, false), arrNm) : [];
  return dep.length || arr.length ? {
    dep,
    arr
  } : null;
}
