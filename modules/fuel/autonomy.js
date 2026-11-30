// V3 fuel — l'autonomie (SOG-0737, préparé sans ses mots) : le carburant au bloc du devis comparé au « Carburant utilisable » de la fiche
// (usableFuel, frame/aerodb/sheets.js). Aucune phrase ici : les mots de l'écran viennent de l'ergonome, par le relais.
//
// API :
//   autonomy(quote, sheet) → null | { usable, block, blockHigh, over, overHigh, short }
//     quote : la sortie de FuelModel.quote (carburants dans l'unité de la fiche) ; sheet : la fiche normalisée.
//     null quand rien ne se compare : pas de carburant utilisable connu (> 0), pas de consommation dans la fiche (hasFuel), pas de bloc.
//     over : le bloc nominal dépasse le carburant utilisable ; overHigh : le haut de la fourchette du vent le dépasse ;
//     short : ce qui manque au bloc nominal (0 s'il tient). Rien n'est arrondi ici : l'écran arrondit en disant.

/** SOG-0737 : le bloc comparé au carburant utilisable de la fiche (voir l'en-tête). Les deux sont dans l'unité de la fiche. */
export function autonomy(quote, sheet) {
  const usable = +sheet?.usableFuel,
    block = +quote?.block;
  if (!(usable > 0) || !quote?.hasFuel || !(block > 0)) return null;
  const high = +quote.blockHigh > 0 ? +quote.blockHigh : block;
  return {
    usable,
    block,
    blockHigh: high,
    over: block > usable,
    overHigh: high > usable,
    short: Math.max(0, block - usable)
  };
}
