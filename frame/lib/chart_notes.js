// V3 frame/lib (propriétaire : Features SOG ; relu par V3 Frame) — SOG-0821 (l'ergonome, 4 décembre 2026) : ce que la carte
// publiée d'une approche imprime et qu'aucune donnée ne remplace (chart_data d'AeroDB, SOG-0818 : radar_condition_printed,
// operating_conditions_printed). UN seul écrivain des mots et du test des deux faits, lu par Carburant (la ligne de source de
// l'approche choisie, modules/fuel/procedures.js) et par la Carte (la ligne « Arrivée » de la carte du terrain, modules/maps/procs.js),
// comme frame/lib/route_legend.js. « La carte publiée » : dans ces modules, « la carte » seule désigne l'écran (« Choisir sur la
// carte ») ; ce sont les mots du document (adProcChartTip de la Carte). Pur : ni page, ni stockage, ni réseau.
//
//   TX                 les lignes [fr, en, de, es] : la tête (« {l} » : la liste des faits), puis le mot de chaque fait
//   FACTS              [[champ de chart_data, clé de son mot dans TX]], dans l'ordre d'écriture
//   chartNote(rec, t)  UN segment : la tête une fois, puis la liste (« à lire sur la carte publiée : condition radar, conditions
//                      d'exploitation ») ; un seul fait vrai : la tête et lui ; aucun : ''. Seul `true` dit un fait (chart_data vient
//                      d'un fichier de données : tout autre valeur ne dit rien). t : le traducteur du module (ctx.t : une ligne
//                      [fr, en, de, es] et ses valeurs → son texte).

export const TX = Object.freeze({
  head: ['à lire sur la carte publiée : {l}', 'to read on the published chart: {l}', 'auf der veröffentlichten Karte zu lesen: {l}',
    'leer en la carta publicada: {l}'
  ],
  radar: ['condition radar', 'radar condition', 'Radarbedingung', 'condición radar'],
  operating: ['conditions d’exploitation', 'operating conditions', 'Betriebsbedingungen', 'condiciones de operación']
});

export const FACTS = Object.freeze([
  ['radar_condition_printed', 'radar'],
  ['operating_conditions_printed', 'operating']
]);

/** La note d'une fiche (voir l'en-tête) : '' sans fait vrai. */
export function chartNote(rec, t) {
  const cd = rec?.chart_data,
    items = cd && typeof cd === 'object' ? FACTS.filter(([k]) => cd[k] === true).map(([, w]) => t(TX[w])) : [];
  return items.length ? t(TX.head, {
    l: items.join(', ')
  }) : '';
}
