// V3 frame — le chemin vertical prévu d'un vol : l'altitude le long de la route, calculée UNE fois (SOG-0927, 12 décembre 2026 ; frame/DECISIONS.md).
// Pur : ni page, ni stockage, ni réseau. Le calcul juste est celui du devis de Carburant, tel qu'il COMPTE la descente (q.descent.nm : vitesse × altitude / taux, c'est lui qui fait le chiffre
// du carburant) : la coupe de la Carte et les vents de la route lisent ce qu'il compte, jamais un second calcul. C'est le taux de la fiche qui commande cette descente (Q-0383, l'utilisateur, 12 déc. 2026 : « Calcul carbu. ») ; la pente et la marge de la fiche ne la commandent plus : DECISIONS, 12 déc. 2026.
//
// API :
//   verticalPlan(points, q, { distanceNm, depFt, arrFt }) → { path: [{ nm, ft }], marks: [{ kind: 'toc' | 'step' | 'tod', nm, ft, to?, endNm? }] }
//   verticalPath(path, q) → [{ nm, ft }] : le seul chemin (profile.path), comme avant ; le vol sans profile.path : flightVertical (flight_path.js).
//   stepLevels(points, distanceNm) → [{ nm, ft }] | null : les paliers du devis, d'après l'alt_ft des points de la route.
//   verticalAt(path, nm) → ft | null : l'interpolation du chemin.
//   VERTICAL_DEFAULTS : { climb: { rateFpm, tasKt }, descent: { rateFpm, tasKt } } : les valeurs du modèle quand la fiche n'en donne pas (1 200 ft/min à 220 kt
//     en montée, 1 500 ft/min à 250 kt en descente) : UN seul exemplaire pour Carburant et Atmosphère.
//   isaAt(ft, dT = 0) → { tK, pHpa, sigma, aKt } : l'atmosphère standard (troposphère puis isotherme à 36 089 ft) à ISA + dT : la température est celle de l'atmosphère
//     standard plus dT (°C), la pression ne change pas ; la densité (sigma) et la vitesse du son (aKt) suivent la température.
//   isaDeviation(ft, tempC) → °C | null : l'écart à ISA d'une température (°C) à une altitude-pression : tempC − la température ISA à cette altitude (la tropopause comprise :
//     −56,5 °C à 40 000 ft est un écart de 0) ; l'inverse de isaAt(ft, dT). UNE seule ISA pour tout le dépôt (SOG-0928) ; null pour une altitude ou une température absente
//     ou qui n'est pas un nombre.
//   tasFromIas(iasKt, altFt, dT = 0) → kt | null : la vitesse vraie d'un Badin (vitesse conventionnelle) à une altitude-pression, dans l'atmosphère ISA + dT, avec la
//     compressibilité (250 kt au FL250 : 363 kt, Mach 0,60) ; la même à 0 ft.
//   iasFromTas(tasKt, altFt, dT = 0) → kt | null : l'inverse exact (le Mach = Vv ÷ vitesse du son à cette température, la pression d'impact à cette pression, puis la
//     vitesse conventionnelle au niveau de la mer) ; null pour les mêmes entrées que tasFromIas. UN seul endroit pour les deux sens : la Vi à surveiller se tire de la
//     vitesse vraie du plan de vol, dans l'atmosphère du vol (SOG-0928).
import {
  rhumbNm
} from './geo.js';

const hasNm = p => p?.nm != null && p.nm !== '' && Number.isFinite(+p.nm),
  placed = p => p?.lat != null && p.lat !== '' && p?.lon != null && p.lon !== '' && Number.isFinite(+p.lat) && Number.isFinite(+p.lon);

/** Les points avec leur distance cumulée nm : ceux d'un chemin volé la portent déjà ; sinon (les points de la route) elle se prend de
 *  tronçon en tronçon sur la loxodromie (la distance du devis, SOG-0243). Un point sans nm ni position est écarté. */
function withNm(points) {
  const a = (points || []).filter(p => hasNm(p) || placed(p));
  if (a.every(hasNm)) return a;
  const out = [];
  for (const p of a.filter(placed)) out.push({
    ...p,
    nm: out.length ? out.at(-1).nm + rhumbNm(out.at(-1), p) : 0
  });
  return out;
}

/** Les paliers du devis : le niveau (alt_ft) des points intermédiaires de la route (ceux d'une procédure n'y comptent pas) à leur
 *  distance cumulée, ramenée à la distance du devis (distanceNm) ; null sans palier. */
export function stepLevels(points, distanceNm) {
  const pts = withNm(points);
  if (pts.length < 3) return null;
  const total = +pts.at(-1).nm,
    k = total > 0 && +distanceNm > 0 ? +distanceNm / total : 1,
    out = pts.slice(1, -1).filter(p => (p.origin ?? 'route') === 'route' && +p.alt_ft > 0).map(p => ({
      nm: +p.nm * k,
      ft: +p.alt_ft
    }));
  return out.length ? out : null;
}

/** L'altitude (ft) à nm sur un chemin [{ nm, ft }] : interpolée, la première avant le premier point, la dernière après ; null sans deux
 *  points finis. */
export function verticalAt(path, nm) {
  const p = (Array.isArray(path) ? path : []).filter(x => Number.isFinite(+x?.nm) && Number.isFinite(+x?.ft));
  if (p.length < 2) return null;
  if (nm <= +p[0].nm) return +p[0].ft;
  for (let i = 1; i < p.length; i++)
    if (nm <= +p[i].nm) {
      const a = p[i - 1],
        b = p[i],
        d = +b.nm - +a.nm;
      return d > 0 ? +a.ft + (nm - +a.nm) / d * (+b.ft - +a.ft) : +b.ft;
    }
  return +p.at(-1).ft;
}

/** Plafond et plancher (ft) que la contrainte d'un point impose au chemin : { cap, floor }, null pour l'un ou l'autre quand il n'y en a
 *  pas (at → les deux ; max → plafond ; min → plancher ; between → les deux bornes) ; le seuil d'une piste (rwy) vaut son altitude
 *  quand elle est connue. */
function limitsOf(p) {
  const none = {
    cap: null,
    floor: null
  };
  if (!p) return none;
  if (p.rwy && Number.isFinite(+p.elev)) return {
    cap: +p.elev,
    floor: +p.elev
  };
  const a = p.alt;
  if (!a || !Number.isFinite(+a.ft)) return none;
  const ft = +a.ft;
  if (a.type === 'at') return {
    cap: ft,
    floor: ft
  };
  if (a.type === 'max') return {
    cap: ft,
    floor: null
  };
  if (a.type === 'min') return {
    cap: null,
    floor: ft
  };
  if (a.type === 'between' && Number.isFinite(+a.ft2)) return {
    cap: Math.max(ft, +a.ft2),
    floor: Math.min(ft, +a.ft2)
  };
  return none;
}

/** Le chemin vertical prévu du vol { path: [{ nm, ft }], marks } le long de `points` (flownPath, ou les points de la route : leur nm se prend alors sur les tronçons loxodromiques) : la montée, la croisière (et ses paliers) et la descente du devis q
 *  comme le modèle les compte (la base), puis les contraintes d'altitude des points (at, max, min, between), sans jamais de saut
 *  vertical : une contrainte plafond placée dans la descente ne tire le chemin vers le bas qu'à partir de l'endroit où la pente de
 *  descente du modèle, remontée depuis elle, rejoint la base (avant, la croisière est gardée) ; une contrainte plafond placée dans la
 *  montée tient le chemin à plat jusqu'à elle, la montée reprenant à la pente du modèle ensuite (un plafond de SID l'est où qu'il soit : SOG-1044) ; entre deux nœuds le chemin est le plus haut que les bornes permettent : la pente du modèle jusqu'à un plafond puis le palier jusqu'à son point, et après un plafond le palier puis la descente à la pente du modèle. Une fois passé le sommet de
 *  montée, dès que la descente est commencée le chemin ne remonte plus : une contrainte plus haute que le chemin (le plancher d'une
 *  procédure, la remise de gaz d'une approche) ne le relève pas. Le départ et l'arrivée sont à l'altitude du seuil de piste choisie
 *  quand elle est connue, sinon à 0 ft. nm arrondi au dixième, ft à la dizaine, SAUF le départ et l'arrivée qui sortent au pied (le sol d'un terrain à 84 ft reste 84 ft, jamais 80) ; nm strictement croissant ; path [] sans devis chiffré ni
 *  chemin de deux points. `marks` [{ kind: 'toc' | 'step' | 'tod', nm, ft, to?, endNm? }] : le sommet de montée, chaque changement de niveau (nm : où il
 *  commence, ft : le niveau quitté, to : le niveau atteint, endNm : où il l'est) et le sommet de descente ; TOC et TOD lus sur le chemin contraint
 *  (SOG-1033 : là où il atteint et quitte la croisière ; le repère du devis quand il ne l'atteint jamais ; moved: true quand une contrainte
 *  l'a déplacé), les paliers tels que le devis les compte.
 *  opts : distanceNm (la distance du devis, à laquelle les points sont ramenés), depFt et arrFt (l'altitude des terrains, 0 ft sans eux). */
export function verticalPlan(points, q, opts = {}) {
  let pts = withNm(points);
  if (pts.length < 2 || !q || !(q.levelFt > 0)) return {
    path: [],
    marks: []
  };
  const want = +opts.distanceNm,
    last0 = +pts.at(-1).nm;
  if (want > 0 && last0 > 0 && Math.abs(want - last0) > 1e-9) pts = pts.map(p => ({
    ...p,
    nm: +p.nm * want / last0
  }));
  const D = +pts.at(-1).nm,
    th = pts.filter(p => p.rwy && Number.isFinite(+p.elev)),
    depFt = opts.depFt != null && Number.isFinite(+opts.depFt) ? +opts.depFt : th.length && th[0].origin === 'sid' ? +th[0].elev : 0,
    arrFt = opts.arrFt != null && Number.isFinite(+opts.arrFt) ? +opts.arrFt : th.length && th.at(-1).origin !== 'sid' ? +th.at(-1).elev :
    0,
    levels = q.steps?.levels?.length ? q.steps.levels : [{
      nm: 0,
      ft: q.levelFt
    }],
    climbNm = Math.max(0, +q.climb?.nm || 0),
    descNm = Math.max(0, +q.descent?.nm || 0),
    k = climbNm + descNm > D && climbNm + descNm > 0 ? D / (climbNm + descNm) : 1,
    toc = climbNm * k,
    tod = D - descNm * k,
    first = levels[0].ft,
    last = levels.at(-1).ft,
    upGrad = climbNm > 0 ? first / climbNm : 300, // ft par NM de la montée du modèle, pour les changements de niveau
    dnGrad = descNm > 0 ? last / descNm : 300,
    // pentes bornant le chemin : celles du modèle (au besoin raccourcies pour tenir dans la distance)
    up = Math.max(upGrad, toc > 0 ? first / toc : 0),
    dn = Math.max(dnGrad, D - tod > 1e-6 ? last / (D - tod) : 0),
    peak = Math.max(...levels.map(l => l.ft));
  // points de rupture de la base : le sol, le sommet de montée, chaque changement de niveau (rampe à la pente de la montée ou
  // de la descente), le sommet de descente, le sol
  const steps = [], // les paliers de la base : où le niveau change, de quel niveau à quel niveau, où il est atteint
    base = [{
      nm: 0,
      ft: depFt
    }, {
      nm: toc,
      ft: first
    }];
  for (let i = 1; i < levels.length; i++) {
    const a = levels[i - 1].ft,
      b = levels[i].ft,
      len = Math.abs(b - a) / (b > a ? upGrad : dnGrad),
      nm = Math.min(Math.max(+levels[i].nm, toc), tod);
    base.push({
      nm,
      ft: a
    }, {
      nm: Math.min(nm + len, tod),
      ft: b
    });
    if (a !== b) steps.push({
      kind: 'step',
      nm,
      ft: a,
      to: b,
      endNm: Math.min(nm + len, tod)
    });
  }
  base.push({
    nm: tod,
    ft: last
  }, {
    nm: D,
    ft: arrFt
  });
  const baseAt = nm => {
    for (let i = 1; i < base.length; i++)
      if (nm <= base[i].nm + 1e-9) {
        const a = base[i - 1],
          b = base[i];
        return b.nm > a.nm ? a.ft + (b.ft - a.ft) * (nm - a.nm) / (b.nm - a.nm) : b.ft;
      }
    return base.at(-1).ft;
  };
  // nœuds du chemin (clés au dixième de NM, strictement croissantes ; le calcul garde les nm EXACTS et n'arrondit qu'à la sortie : arrondir avant les pentes décalait le nœud du TOD de quelques pieds, SOG-0927) : les ruptures de la base et chaque point du chemin, plus, pour chaque
  // plafond, l'endroit où la pente du modèle le rejoint (descente : remontée depuis lui jusqu'au niveau le plus haut ; montée :
  // reprise de la montée après lui), pour que le chemin y change de pente et non plus loin
  const r1 = nm => Math.round(nm * 10) / 10,
    at = new Map();
  for (const b of base) at.set(r1(b.nm), {
    p: null,
    x: b.nm
  });
  for (const p of pts) at.set(r1(+p.nm), {
    p,
    x: at.get(r1(+p.nm))?.x ?? +p.nm
  });
  for (const p of pts) {
    const c = limitsOf(p).cap;
    if (c === null) continue;
    const x = +p.nm,
      // SOG-1044 : un plafond de SID tient la montée jusqu'à lui, où qu'il soit ; la montée reprend après lui
      climbing = x <= toc || p.origin === 'sid',
      s = climbing ? x + (first - c) / up : x - (peak - c) / dn;
    if (s > 0 && s < D && !at.has(r1(s)) && (climbing ? s > x && s < tod : s > toc)) at.set(r1(s), {
      p: null,
      x: s
    });
  }
  const nodes = [...at.keys()].sort((a, b) => a - b).map(key => ({
      key,
      nm: at.get(key).x,
      p: at.get(key).p,
      b: baseAt(at.get(key).x)
    })),
    n = nodes.length,
    lim = nodes.map(x => limitsOf(x.p)),
    v = nodes.map(x => x.b),
    // plafonds : à plat dans la montée (jusqu'à lui), en pente de descente remontée depuis lui après le sommet de montée
    flat = Array(n).fill(Infinity),
    slope = Array(n).fill(Infinity);
  for (let i = n - 1; i >= 0; i--) {
    const x = nodes[i].nm,
      c = lim[i].cap ?? Infinity,
      // SOG-1044 : le plafond d'une SID est de la montée même passé le sommet du modèle (ni descente, ni « plus de remontée »)
      sid = nodes[i].p?.origin === 'sid';
    flat[i] = x <= toc + 1e-9 || sid ? Math.min(c, i + 1 < n ? flat[i + 1] : Infinity) : i + 1 < n ? flat[i + 1] : Infinity;
    slope[i] = Math.min(x > toc + 1e-9 && !sid ? c : Infinity, i + 1 < n ? slope[i + 1] + dn * (nodes[i + 1].nm - x) : Infinity);
  }
  for (let i = 0; i < n; i++) {
    v[i] = Math.min(v[i], flat[i], slope[i]);
    if (lim[i].floor !== null) v[i] = Math.max(v[i], Math.min(lim[i].floor, lim[i].cap ?? Infinity));
  }
  // la descente est commencée au premier nœud, passé le sommet de montée, que la pente d'un plafond tire sous la base
  let from = nodes.findIndex((x, i) => x.nm >= toc - 1e-9 && slope[i] < x.b - 100);
  if (from < 0) from = n;
  // bornes de pente (descente, montée) et descente qui ne remonte pas, jusqu'à ce que plus rien ne bouge
  for (let pass = 0; pass < 8; pass++) {
    let moved = false;
    const lower = (i, ft) => {
      if (ft < v[i] - 1e-6) {
        v[i] = ft;
        moved = true;
      }
    };
    for (let i = n - 2; i >= 0; i--) lower(i, v[i + 1] + dn * (nodes[i + 1].nm - nodes[i].nm));
    for (let i = 1; i < n; i++) lower(i, v[i - 1] + up * (nodes[i].nm - nodes[i - 1].nm));
    for (let i = from + 1; i < n; i++) lower(i, v[i - 1]);
    if (!moved) break;
  }
  v[n - 1] = Math.max(v[n - 1], arrFt);
  // SOG-1044 (seconde pièce) : entre deux nœuds, le chemin est le plus haut que les bornes permettent — la montée à la pente du modèle jusqu'à un plafond, puis le palier jusqu'à son point ; après un plafond, le
  // palier puis la descente à la pente du modèle jusqu'au suivant : un nœud là où deux des droites se coupent (la montée depuis le nœud de gauche, la descente qui rejoint celui de droite, la base, un plafond tenu à plat,
  // la pente d'un plafond de descente, « ne remonte plus »). Sans contrainte la base est la plus basse de ces droites : aucun nœud de plus.
  const out = [];
  for (let i = 0; i < n; i++) {
    out.push({
      key: nodes[i].key,
      ft: v[i]
    });
    if (i === n - 1) break;
    const xa = nodes[i].nm,
      w = nodes[i + 1].nm - xa,
      rest = [{
        y: v[i + 1] + dn * w,
        s: -dn
      }, {
        y: nodes[i].b,
        s: (nodes[i + 1].b - nodes[i].b) / w
      }, {
        y: flat[i + 1],
        s: 0
      }, {
        y: slope[i + 1] + dn * w,
        s: -dn
      }, ...(i >= from ? [{
        y: v[i],
        s: 0
      }] : [])].filter(l => Number.isFinite(l.y) && Number.isFinite(l.s)),
      at = (l, t) => l.y + l.s * t,
      lowOf = (ls, t) => Math.min(...ls.map(l => at(l, t))),
      // un nœud RELEVÉ au-dessus de ce que les bornes permettent à sa place (le plancher d'un « at » ou d'un « min » de SID plus haut que la croisière, passé le sommet de montée) : le chemin en redescend à
      // la pente du modèle jusqu'à les rejoindre (SOG-1044, K3817), au lieu d'aller en pente douce jusqu'au nœud suivant ; seulement vers un nœud plus bas : un plancher relevé dans la montée ne redescend pas
      lifted = v[i + 1] < v[i] - 1 && rest.length > 0 && lowOf(rest, 0) < v[i] - 1,
      lines = lifted ? rest : [{
        y: v[i],
        s: up
      }, ...rest],
      low = t => lowOf(lines, t);
    if (!(w > 0) || Math.abs(low(w) - v[i + 1]) > 1 || !lifted && Math.abs(low(0) - v[i]) > 1)
      continue; // le chemin des nœuds n'est pas ce que les droites disent : on ne devine pas
    let t = 0;
    if (lifted) {
      if (v[i] - dn * w - low(w) > 1) continue; // la descente ne rejoint jamais les bornes avant le nœud suivant : on ne devine pas
      let lo = 0,
        hi = w;
      for (let k = 0; k < 40; k++) {
        const mid = (lo + hi) / 2;
        if (v[i] - dn * mid - low(mid) > 0) lo = mid;
        else hi = mid;
      }
      t = hi;
      const key = r1(xa + t);
      if (t > 1e-9 && t < w - 1e-9 && key > out.at(-1).key && key < nodes[i + 1].key) out.push({
        key,
        ft: low(t)
      });
    }
    let cur = lines.filter(l => at(l, t) <= low(t) + 1e-6).sort((a, b) => a.s - b.s)[0];
    if (!cur)
      continue; // une valeur démesurée (1e308, l'infini) : aucune droite n'est la plus basse, on ne devine pas (Sécurisation, 2 janv. 2027)
    for (let guard = 0; guard < 8; guard++) {
      const next = lines.filter(l => l.s < cur.s - 1e-9).map(l => ({
        l,
        d: (at(l, t) - at(cur, t)) / (cur.s - l.s)
      })).filter(x => x.d >= -1e-9).sort((a, b) => a.d - b.d || a.l.s - b.l.s)[0];
      if (!next || t + next.d >= w - 1e-9) break;
      t += Math.max(0, next.d);
      cur = next.l;
      const key = r1(xa + t);
      if (key > out.at(-1).key && key < nodes[i + 1].key) out.push({
        key,
        ft: at(cur, t)
      });
    }
  }
  const m = out.length,
    path = out.map((x, i) => ({
      nm: x.key,
      ft: i === 0 || i === m - 1 ? Math.round(x.ft) : Math.round(x.ft / 10) *
        10 // le sol des deux bouts exact (SOG-0927) : l'intérieur à la dizaine
    })),
    // SOG-1033 (le relais et V3 Frame, 01/01/2027 ; frame/DECISIONS.md) : TOC et TOD lus SUR le chemin contraint — le premier nœud qui
    // atteint le premier niveau, le dernier nœud encore au dernier niveau ; une SID qui plafonne la montée, une STAR qui plafonne la descente
    // les déplacent (les losanges de la coupe flottaient à côté du trait). Sans contrainte : les nœuds de la base, les mêmes qu'avant. Un
    // chemin qui n'atteint jamais le niveau : le repère du devis, rien d'inventé. Les paliers (step) et les chiffres du devis ne changent pas.
    reach = path.findIndex(p => p.ft >= first - 1),
    leave = path.findLastIndex(p => p.ft >= last - 1),
    tocNm = reach > 0 && reach < m - 1 ? path[reach].nm : r1(toc),
    todNm = leave > 0 && leave < m - 1 && path[leave].nm >= tocNm ? path[leave].nm : r1(tod),
    // moved : une contrainte a déplacé le repère (le devis compte, lui, la montée et la descente de la base : Carburant le dit, SOG-1033)
    moved = (nm, base) => Math.abs(nm - r1(base)) > .05 ? {
      moved: true
    } : {};
  return {
    path,
    marks: [{
      kind: 'toc',
      nm: tocNm,
      ft: Math.round(first),
      ...moved(tocNm, toc)
    }, ...steps.map(x => ({
      ...x,
      nm: r1(x.nm),
      endNm: r1(x.endNm)
    })), {
      kind: 'tod',
      nm: todNm,
      ft: Math.round(last),
      ...moved(todNm, tod)
    }]
  };
}

/** Chemin vertical prévu [{ nm, ft }] le long de flownPath (profile.path) : verticalPlan sans ses repères. */
export const verticalPath = (path, q) => verticalPlan(path, q).path;

/** Les valeurs du modèle quand la fiche de l'aéronef n'en donne pas (SOG-0927) : ce que Carburant (model.js) et Atmosphère (atmo.js, flight.js)
 *  recopiaient chacun ; la montée, la descente : taux (ft/min) et vitesse vraie (kt). */
export const VERTICAL_DEFAULTS = Object.freeze({
  climb: Object.freeze({
    rateFpm: 1200,
    tasKt: 220
  }),
  descent: Object.freeze({
    rateFpm: 1500,
    tasKt: 250
  })
});

const ISA_T0 = 288.15, // K, au niveau de la mer
  ISA_P0 = 1013.25, // hPa
  ISA_A0 = 661.4786, // kt, vitesse du son au niveau de la mer
  ISA_TROPO = 36089.24; // ft, la tropopause

/** L'écart de température (°C) à ISA : absent (null, '') = 0 ; une valeur qui n'est pas un nombre : null (l'appelant rend null, jamais un NaN). */
const dTOf = dT => dT == null || dT === '' ? 0 : Number.isFinite(+dT) ? +dT : null;

/** L'atmosphère à une altitude-pression (ft) et un écart de température dT (°C, 0 : standard) : { tK, pHpa, sigma (le rapport de densité), aKt (la vitesse du son, kt) } ;
 *  null si l'altitude ou l'écart n'est pas un nombre (ou si la température tomberait à zéro kelvin). Jusqu'à 36 089 ft : −1,9812 K par 1 000 ft ; au-delà : isotherme à
 *  216,65 K. L'écart s'ajoute à la température, la pression est celle de l'atmosphère standard : la densité et la vitesse du son suivent la température. */
export function isaAt(ft, dT = 0) {
  const h = +ft,
    d = dTOf(dT);
  if (ft == null || ft === '' || !Number.isFinite(h) || d == null) return null;
  const tIsa = h <= ISA_TROPO ? ISA_T0 - 0.0019812 * h : 216.65,
    pHpa = h <= ISA_TROPO ? ISA_P0 * (tIsa / ISA_T0) ** 5.255876 : 226.3206 * Math.exp(-(h - ISA_TROPO) / 20805.7),
    tK = tIsa + d;
  if (!(tK > 0)) return null;
  return {
    tK,
    pHpa,
    sigma: pHpa / ISA_P0 / (tK / ISA_T0),
    aKt: ISA_A0 * Math.sqrt(tK / ISA_T0)
  };
}

/** L'écart à ISA (°C) d'une température (°C) à une altitude-pression (ft) : tempC − la température de isaAt(ft), la tropopause comprise ; null si l'altitude ou la
 *  température est absente (null, '') ou n'est pas un nombre (0 °C est une valeur). L'inverse de isaAt(ft, dT) : isaAt(ft, isaDeviation(ft, t)).tK = t + 273,15. */
export function isaDeviation(ft, tempC) {
  const t = +tempC,
    a = isaAt(ft);
  if (tempC == null || tempC === '' || !Number.isFinite(t) || !a) return null;
  return t - (a.tK - 273.15);
}

/** La vitesse vraie (kt) d'un Badin (vitesse conventionnelle, kt) à une altitude-pression (ft), atmosphère ISA + dT : la pression d'impact de la
 *  vitesse conventionnelle, le Mach qu'elle donne à cette pression, puis la vitesse du son à cette température ; null si l'une des valeurs
 *  n'est pas un nombre (ou si le Badin est négatif). Au niveau de la mer, atmosphère standard, elle rend le Badin. */
export function tasFromIas(iasKt, altFt, dT = 0) {
  const v = +iasKt,
    a = isaAt(altFt, dT);
  if (iasKt == null || iasKt === '' || !Number.isFinite(v) || v < 0 || !a) return null;
  const qc = ISA_P0 * ((1 + 0.2 * (v / ISA_A0) ** 2) ** 3.5 - 1),
    mach = Math.sqrt(5 * ((qc / a.pHpa + 1) ** (2 / 7) - 1));
  return mach * a.aKt;
}

/** La vitesse conventionnelle (le Badin, kt) d'une vitesse vraie (kt) à une altitude-pression (ft), atmosphère ISA + dT : l'inverse exact de tasFromIas (le Mach = Vv ÷ la
 *  vitesse du son à cette température, la pression d'impact à cette pression, puis la vitesse conventionnelle au niveau de la mer) ; null pour les mêmes entrées. */
export function iasFromTas(tasKt, altFt, dT = 0) {
  const v = +tasKt,
    a = isaAt(altFt, dT);
  if (tasKt == null || tasKt === '' || !Number.isFinite(v) || v < 0 || !a) return null;
  const qc = a.pHpa * ((1 + 0.2 * (v / a.aKt) ** 2) ** 3.5 - 1);
  return ISA_A0 * Math.sqrt(5 * ((qc / ISA_P0 + 1) ** (2 / 7) - 1));
}

/** Le TOC depuis le départ et le TOD avant l'arrivée d'un chemin de verticalPlan, ceux que tout écran affiche (SOG-1033 : la Carte, la
 *  navlog, Atmosphère, la tuile et le résumé de Carburant) : { tocNm, todBeforeNm, climbMoved, descentMoved } ; null sans repère. */
export function planPoints(plan) {
  const m = kind => (plan?.marks || []).find(x => x?.kind === kind && Number.isFinite(+x.nm)),
    toc = m('toc'),
    tod = m('tod'),
    D = +plan?.path?.at(-1)?.nm;
  return {
    tocNm: toc ? +toc.nm : null,
    todBeforeNm: tod && Number.isFinite(D) ? Math.round((D - +tod.nm) * 10) / 10 : null,
    climbMoved: !!toc?.moved,
    descentMoved: !!tod?.moved
  };
}
