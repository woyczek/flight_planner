// V3 fuel — ce que le résultat dit du TOC et du TOD du trait (SOG-1033, l'ergonome, 01/01/2027) : la tuile « TOD avant l'arrivée » montre
// le point du trait (planPoints de frame/lib/vertical_path.js, le même que la Carte, la navlog, le résumé et Atmosphère) ; le devis compte
// encore la montée et la descente de la fiche, sans les contraintes des procédures : une ligne sous la source du résultat le dit, seulement
// quand une contrainte a déplacé le repère (moved). Le carburant qui suit le chemin contraint est SOG-1036.
//
// API :
//   todBeforeNm(plan, q) → le TOD avant l'arrivée du trait, sinon la descente du devis (q.descent.nm)
//   noConsHtml(plan, tt, esc) → '' sans contrainte, sinon la ligne <div class="f-muted fu-nocons"> (un <span data-ctxnocons> par phrase)
//   TX : les phrases, quatre langues.
import {
  planPoints
} from '../../frame/lib/vertical_path.js';

export const TX = {
  climbNoCons: ['montée comptée sans les contraintes du départ', 'climb counted without the departure constraints',
    'Steigflug ohne die Beschränkungen des Abflugs gerechnet', 'ascenso calculado sin las restricciones de la salida'
  ],
  descentNoCons: ['descente comptée sans les contraintes de l’arrivée', 'descent counted without the arrival constraints',
    'Sinkflug ohne die Beschränkungen der Ankunft gerechnet', 'descenso calculado sin las restricciones de la llegada'
  ]
};

/** Le TOD avant l'arrivée à montrer (voir l'en-tête). */
export function todBeforeNm(plan, q) {
  return planPoints(plan).todBeforeNm ?? q?.descent?.nm;
}

/** La ligne « comptée sans les contraintes » (voir l'en-tête). */
export function noConsHtml(plan, tt, esc) {
  const p = planPoints(plan),
    say = [p.climbMoved && TX.climbNoCons, p.descentMoved && TX.descentNoCons].filter(Boolean);
  return say.length ? `<div class="f-muted fu-nocons">${say.map(x => `<span data-ctxnocons>${esc(tt(x))}</span>`).join('<span aria-hidden="true"> · </span>')}</div>` : '';
}
