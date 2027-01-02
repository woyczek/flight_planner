// V3 fuel — le calcul du devis d'une entrée donnée : le devis du plan, la série des niveaux (la décision) et le guide de montée, gardés
// pour une signature inchangée (SOG-0435). Sorti de module.js sans changement de comportement (SOG-0750, :recycle:) : module.js rassemble
// les entrées (l'état de l'écran) ; ici, rien d'autre que les arguments — ni l'écran, ni l'heure, ni la page. Aucune écriture.
//
// API :
//   quoteCalc(a, memo) → { out, memo } : a = { M (FuelModel), L (FuelLevels), qIn, goal, o, perf, sheet, source, levelFt, distanceNm,
//     sig (la signature des entrées, null si elles ne se sérialisent pas : le calcul est alors refait), altn(q) (le dégagement ajouté au
//     devis, fonction de l'appelant : altnAdd), windAt(h) (le vent prévu au niveau h, ou null), points (SOG-1036 : ceux du trait de
//     vPlanOf ; le contrat de Pré-vol : les paliers de leurs contraintes, levelOffsOf lu sur le trait du devis sans palier q0, refont le devis
//     du plan avec eux ; null sans contrainte, le devis reste q0 ; la série des niveaux et qIn n'en ont jamais) } ; memo : la mémoire précédente
//     ({ sig, out }) ou null. out = { sheet, source, perf, q, D, G, goal, levelFt, nm, qIn, overCeil } ; memo : la mémoire à garder.
//   consKey(points) → la part des points qui fait les paliers des contraintes (leurs contraintes d'altitude, les seuils), pour la signature :
//     une contrainte changée seule refait le devis (les paliers de la route sont déjà dans qIn.steps).
//   L'ergonome (23 déc. 2026, point c) : un niveau au-dessus du plafond DÉCLARÉ de l'aéronef (ceiling.js ceilingsOf : la fiche, sinon le plafond
//   EUROCONTROL du type ; jamais la seule limite de montée calculée, SOG-0674) n'est JAMAIS chiffré : q et G sont null, overCeil vaut le plafond (pieds) ; la décision reste tracée (vent du devis au plafond), sans le plan.
import {
  ceilingsOf
} from './ceiling.js';
import {
  verticalPlan
} from '../../frame/lib/vertical_path.js';
import {
  levelOffsOf
} from './level_offs.js'; // SOG-1036 : les paliers que les contraintes des procédures imposent, lus sur le trait (Pré-vol)

/** Les contraintes des points, pour la signature (voir l'en-tête). */
export const consKey = points => (Array.isArray(points) ? points : []).map(p => [p?.alt?.type || '', +p?.alt?.ft || 0, +p?.alt?.ft2 || 0, p
  ?.rwy ? +p.elev || 0 : '', p?.origin || ''
]);

/** Le devis, la décision du niveau et le guide de montée (voir l'en-tête). */
export function quoteCalc(a, memo) {
  const {
    M,
    L,
    qIn,
    goal,
    o,
    perf,
    sheet,
    source,
    levelFt,
    distanceNm,
    sig,
    altn,
    windAt,
    points
  } = a;
  if (sig && memo?.sig === sig) return {
    out: memo.out,
    memo
  };
  const cap = ceilingsOf({
      sheet,
      perf
    }).declared,
    overCeil = cap > 0 && levelFt > cap ? cap : 0,
    q0 = distanceNm > 0 && !overCeil ? M.quote(qIn) : null,
    lo = q0 && points ? levelOffsOf(verticalPlan(points, q0, {
      distanceNm
    }), q0, distanceNm) : null, // sans contrainte : null, le devis est q0 au kilo près
    q = q0 ? altn(lo ? M.quote({
      ...qIn,
      levelOffs: lo
    }) : q0) : null,
    // au-dessus du plafond, la composante de vent de la décision vient d'un devis au plafond, jamais montré
    qw = overCeil && distanceNm > 0 ? M.quote({
      ...qIn,
      levelFt: Math.floor(cap / 100) * 100,
      steps: null
    }) : q,
    D = perf && qw ? L.requoteSeries(L.decisionSeries(perf, {
      distanceNm,
      wc: qw.windKnown ? qw.wc : 0
    }, goal, cap > 0 ? {
      ...o,
      topFt: cap
    } : o), h => M.quote({ // K2859 : la série va jusqu'au plafond déclaré
      ...qIn,
      levelFt: h,
      // une seule base pour tous les points de la courbe, le niveau du plan compris : vol à plat à ce niveau, avec le vent
      // de la prévision à ce niveau quand la météo réelle le donne, sans les paliers de la route (un point calculé
      // autrement que ses voisins fait un pic) ; le devis réel du plan est le repère à part (D.plan)
      wind: windAt(h) || qIn.wind,
      steps: null,
      massExtra: 0, // le dégagement n'est pas dans la série des niveaux : il n'est pas non plus compté à bord
      perfAt: null // un seul écart ISA par niveau (celui du modèle du vol) : la courbe ne multiplie pas son coût par les tronçons
    }), q ? {
      h: levelFt,
      quote: q
    } : null) : null,
    G = perf && levelFt > 0 && !overCeil ? L.climbGuide(perf, levelFt, goal, o) : null,
    out = {
      sheet,
      source,
      perf,
      q,
      D,
      G,
      goal,
      levelFt,
      nm: distanceNm, // la distance du devis (quote.distanceNm)
      qIn, // SOG-0545 : les entrées du devis, la base du chiffrage de chaque route proposée (routeFigures)
      overCeil
    };
  return {
    out,
    memo: {
      sig,
      out
    }
  };
}
