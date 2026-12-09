// V3 fuel — SOG-0858 (2)+(b) : « Proposer un dégagement » sans longueur de piste mini dans la fiche (l'ergonome, 09/12). La longueur de
// piste est un critère d'AVION : pour un avion, les dégagements sont proposés quand même (chacun « piste non vérifiée », SOG-0494) sous une
// ligne de tête en couleur d'avertissement, avec « Compléter la fiche » ; pour un hélicoptère, rien n'est dit ni vérifié. Les mots sont dans
// le bloc TX de module.js (altnNoLen, altnFillSheet) ; ce fichier dessine et mène, sans état.
//
// API :
//   isHeliOf(A, sheet) → vrai quand la fiche est celle d'un hélicoptère (A : le catalogue d'aerodb, A.classify(code).category === 'helico').
//   noLenLine(sheet, A, h) → la ligne de tête (HTML) : la cause, puis EN LIGNE à sa suite « Compléter la fiche » (l'ergonome, 09/12 ; l'écart
//     des blocs voisins de la proposition, .fu-altnprop) — le lien de l'éditeur de la fiche dans
//     Maintenance (h.link(id) ; sans champ visé : l'éditeur n'en sait pas viser), ou, pour un type seul (fiche TYPE_…), un bouton
//     data-do="altnfillsheet" data-type. h : { esc, tt, TX, link }.
//   fillSheetIn(body, type, search) → sur l'onglet Fiches dessiné dans body : la ligne « à créer » du type (la flotte de la compagnie)
//     montrée et son lien focalisé ; sans cette ligne, la recherche d'appareil remplie du type (search(texte) : la recherche de l'onglet).

/** Le code du type d'une fiche (celui d'une fiche TYPE_<type> compris). */
const codeOf = sheet => String(sheet?.icao || sheet?.type || String(sheet?.id || '').replace(/^TYPE_/, '') || '');

/** La fiche est-elle celle d'un hélicoptère (voir l'en-tête) ? */
export const isHeliOf = (A, sheet) => !!sheet && A?.classify?.(codeOf(sheet))?.category === 'helico';

/** La ligne de tête d'une proposition faite sans longueur de piste mini (voir l'en-tête). */
export function noLenLine(sheet, A, h) {
  const id = String(sheet?.id || ''),
    real = !!id && !id.startsWith('TYPE_'),
    type = codeOf(sheet),
    name = real && sheet?.name ? String(sheet.name) : A?.label?.(type) || type,
    word = h.esc(h.tt(h.TX.altnFillSheet)),
    act = real ? `<a class="fu-linkbtn" data-fillsheet href="${h.esc(h.link(id))}">${word}</a>` :
    `<button type="button" class="fu-linkbtn" data-fillsheet data-do="altnfillsheet" data-type="${h.esc(type)}">${word}</button>`;
  // le nom du type d'un seul tenant (« C-130J » jamais coupé à son trait d'union)
  const [before, after = ''] = h.tt(h.TX.altnNoLen, {
    type: '\u0000'
  }).split('\u0000');
  return `<p class="fu-altnprop f-warn" data-altnnolen><span>${h.esc(before)}<span class="fu-nowrap">${h.esc(name)}</span>${h.esc(after)}</span> ${act}</p>`;
}

/** « Compléter la fiche » d'un type seul, l'onglet Fiches dessiné (voir l'en-tête). */
export function fillSheetIn(body, type, search) {
  const row = type && body ? [...body.querySelectorAll('[data-sheets] [data-type]')].find(x => x.dataset.type === type) : null;
  if (row) {
    row.closest('details')?.setAttribute('open', '');
    row.scrollIntoView({
      block: 'center'
    });
    return row.querySelector('a')?.focus();
  }
  const q = body?.querySelector('input[data-k="acsearch"]');
  if (!q || !type) return;
  q.value = type;
  q.focus();
  search(type);
}
