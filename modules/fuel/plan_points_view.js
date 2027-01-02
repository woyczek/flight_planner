// V3 fuel — ce que le résultat dit du TOC et du TOD du trait (SOG-1033, l'ergonome, 01/01/2027) : la tuile « TOD avant l'arrivée » montre
// le point du trait (planPoints de frame/lib/vertical_path.js, le même que la Carte, la navlog, le résumé et Atmosphère) ; le devis compte
// encore la montée et la descente de la fiche, sans les contraintes des procédures : une ligne sous la source du résultat le dit, seulement
// quand une contrainte a déplacé le repère (moved). SOG-1036 : le devis compte désormais les paliers des contraintes (q.levelOffs) ; la
// ligne dit alors comment, quand il le faut (les mots de l'ergonome, 1er janv. 2027), et « comptée sans les contraintes » reste pour un côté
// qui n'en compte aucun (des paliers qui ne tiennent pas dans la croisière : q.offShort).
//
// API :
//   todBeforeNm(plan, q) → le TOD avant l'arrivée du trait, sinon la descente du devis (q.descent.nm)
//   todTile(arr, q, long, short) → { label, low } : le libellé de la tuile et celui de la barre basse (voir la fonction)
//   noConsHtml(plan, tt, esc, q) → '' sans contrainte, sinon la ligne <div class="f-muted fu-nocons"> (un <span data-ctxnocons> par phrase) ;
//     q, le devis : son palier de départ compté au débit de montée de la fiche, son palier d'arrivée (toujours compté à un débit de croisière) le disent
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
  ],
  // SOG-1036 : un palier compté (l'ergonome, ses mots, de et es compris ; « Reiseverbrauch », le mot en place du débit de croisière, module.js)
  depClimbFlow: ['palier du départ compté au débit de montée', 'departure level-off counted at climb fuel flow',
    'Horizontalflug im Abflug mit Steigflugverbrauch gerechnet', 'tramo nivelado de la salida calculado con el consumo de ascenso'
  ],
  arrCruiseFlow: ['palier de l’arrivée compté au débit de croisière', 'arrival level-off counted at cruise fuel flow',
    'Horizontalflug im Anflug mit Reiseverbrauch gerechnet', 'tramo nivelado de la llegada calculado con el consumo de crucero'
  ]
};

/** Le TOD avant l'arrivée à montrer (voir l'en-tête). */
export function todBeforeNm(plan, q) {
  return planPoints(plan).todBeforeNm ?? q?.descent?.nm;
}

/** La ligne « comptée sans les contraintes » (voir l'en-tête). */
export function noConsHtml(plan, tt, esc, q) {
  const p = planPoints(plan),
    lo = q?.offShort ? null : q?.levelOffs, // des paliers qui ne tenaient pas : aucun n'est compté, les deux lignes de SOG-1033 restent
    dep = lo?.dep?.rows?.length ? lo.dep.rows : null,
    arr = lo?.arr?.rows?.length ? lo.arr.rows : null,
    say = [p.climbMoved && (dep ? dep.some(r => r?.by === 'climbFlow') && TX.depClimbFlow : TX.climbNoCons),
      p.descentMoved && (arr ? TX.arrCruiseFlow : TX.descentNoCons)
    ].filter(Boolean);
  return say.length ? `<div class="f-muted fu-nocons">${say.map(x => `<span data-ctxnocons>${esc(tt(x))}</span>`).join('<span aria-hidden="true"> · </span>')}</div>` : '';
}

/** Le libellé de la tuile du TOD (l'ergonome, 01/01/2027) : « TOD → LFXD », le code du terrain d'arrivée — UNE forme, la même dans les quatre langues, qui dit
 *  de quoi à quoi va la distance (la Carte et la coupe écrivent le TOD depuis le départ : chaque nombre dit son origine). « TOD avant l'arrivée » était coupé à 390
 *  en espagnol (26 px) et à 360 en français (11 px). `arr` vient du vol, une entrée non fiable : mis en majuscules, puis gardé seulement si c'est un code de 3 ou 4
 *  lettres ou chiffres (l'appelant échappe le libellé) ; sinon la phrase d'avant (`long`). `low` est le libellé de la barre basse du téléphone en paysage
 *  (data-short) : le même, sauf sans code ou quand le délestage peut s'écrire en fourchette, où il reste `short` (« TOD ») — « TOD → LFMM » y serait coupé de 42 à
 *  86 px à 568 de large (mesuré). La fourchette se lit dans la DONNÉE du devis `q` (vent inconnu, deux bornes finies et différentes), jamais dans le texte rendu :
 *  c'est la condition de tripTile de module.js, au plus large (deux bornes qui s'écrivent pareil comptent ici pour une fourchette : « TOD » seul, sans dommage).
 *  Connu, non traité : à 568 en paysage, une très grande fourchette coupe déjà « TOD » de 18 à 36 px. */
export function todTile(arr, q, long, short) {
  const code = String(arr ?? '').trim().toUpperCase(),
    label = /^[A-Z0-9]{3,4}$/.test(code) ? `TOD → ${code}` : long,
    range = !!q && !q.windKnown && Number.isFinite(q.tripLow) && Number.isFinite(q.tripHigh) && q.tripLow !== q.tripHigh;
  return {
    label,
    low: range || label === long ? short : label
  };
}
