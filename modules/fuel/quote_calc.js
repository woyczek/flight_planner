// V3 fuel — le calcul du devis d'une entrée donnée : le devis du plan, la série des niveaux (la décision) et le guide de montée, gardés
// pour une signature inchangée (SOG-0435). Sorti de module.js sans changement de comportement (SOG-0750, :recycle:) : module.js rassemble
// les entrées (l'état de l'écran) ; ici, rien d'autre que les arguments — ni l'écran, ni l'heure, ni la page. Aucune écriture.
//
// API :
//   quoteCalc(a, memo) → { out, memo } : a = { M (FuelModel), L (FuelLevels), qIn, goal, o, perf, sheet, source, levelFt, distanceNm,
//     sig (la signature des entrées, null si elles ne se sérialisent pas : le calcul est alors refait), altn(q) (le dégagement ajouté au
//     devis, fonction de l'appelant : altnAdd), windAt(h) (le vent prévu au niveau h, ou null) } ; memo : la mémoire précédente
//     ({ sig, out }) ou null. out = { sheet, source, perf, q, D, G, goal, levelFt, nm, qIn } ; memo : la mémoire à garder.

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
    windAt
  } = a;
  if (sig && memo?.sig === sig) return {
    out: memo.out,
    memo
  };
  const q = distanceNm > 0 ? altn(M.quote(qIn)) : null,
    D = perf && q ? L.requoteSeries(L.decisionSeries(perf, {
      distanceNm,
      wc: q.windKnown ? q.wc : 0
    }, goal, o), h => M.quote({
      ...qIn,
      levelFt: h,
      // une seule base pour tous les points de la courbe, le niveau du plan compris : vol à plat à ce niveau, avec le vent
      // de la prévision à ce niveau quand la météo réelle le donne, sans les paliers de la route (un point calculé
      // autrement que ses voisins fait un pic) ; le devis réel du plan est le repère à part (D.plan)
      wind: windAt(h) || qIn.wind,
      steps: null,
      perfAt: null, // un seul écart ISA par niveau (celui du modèle du vol) : la courbe ne multiplie pas son coût par les tronçons
      massExtra: 0 // le dégagement n'est pas dans la série des niveaux : il n'est pas non plus compté à bord
    }), {
      h: levelFt,
      quote: q
    }) : null,
    G = perf && levelFt > 0 ? L.climbGuide(perf, levelFt, goal, o) : null,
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
      qIn // SOG-0545 : les entrées du devis, la base du chiffrage de chaque route proposée (routeFigures)
    };
  return {
    out,
    memo: {
      sig,
      out
    }
  };
}
