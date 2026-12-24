// V3 fuel — la fiche d'un vol prise au registre d'AeroDB (K2862, l'ergonome, 23 déc. 2026) : un vol d'exemple (« Voir la démo ») prend
// TOUJOURS la fiche d'exemple livrée qu'il nomme (C172-EXEMPLE), même quand le pilote a la sienne du même type — le registre la cache
// alors de sa liste. UN endroit décide, AeroDB : `sheets.get(id, { example })`, la valeur du vol passée telle quelle. La fiche est lue
// une fois, à l'adoption du vol, et gardée sous sa clé (fiche nommée, exemple) ; dès que le pilote change l'aéronef ou fait le vol sien
// (example false), la clé ne vaut plus et la règle ordinaire revient (la liste des fiches : la sienne). Aucune écriture.
//
// API (appelée par module.js) :
//   keptFor(kept, f) → la fiche gardée quand elle vaut pour le vol f, sinon null.
//   read(A, f, kept) → { key, sheet } lu au registre A quand la clé du vol a changé ; null s'il n'y a rien à lire.

/** La clé d'un vol : la fiche qu'il nomme et sa marque d'exemple. */
const keyOf = f => `${f?.aircraft?.sheetId || ''}|${f?.example === true}`;

/** La fiche gardée quand elle vaut pour ce vol (voir l'en-tête) ; jamais pour un vol à soi : sa fiche est celle de la liste, relue à chaque changement
 *  (F264), et rien n'est relu ni recalculé à l'ouverture d'un vol ordinaire (F369, la règle des deux calculs). */
export const keptFor = (kept, f) => kept && f?.example === true && kept.key === keyOf(f) ? kept.sheet : null;

/** La fiche du vol lue au registre (voir l'en-tête). */
export async function read(A, f, kept) {
  const id = f?.aircraft?.sheetId,
    key = keyOf(f);
  if (!id || f?.example !== true || kept?.key === key || typeof A?.sheets?.get !== 'function') return null;
  return {
    key,
    sheet: await A.sheets.get(id, {
      example: f.example === true
    }).catch(() => null)
  };
}
