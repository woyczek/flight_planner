// V3 data — la LIGNE des voies d'une source, dessinée (ways.js dit lesquelles et pourquoi ; ici les mots de l'écran et le pli). L'ergonome, 26 déc. 2026 : les quatre voies sont le MODÈLE de la ligne, pas son état de repos :
// la ligne fermée ne change pas ; les voies se lisent dans la source OUVERTE, dans l'ordre, sous le pli le plus léger de `modules/data` (`details.d-lc` du pli de la suite, frame/lib/fold.js) dont le titre est la phrase de la voie 1.
// Aucun mot n'est écrit ici : « Télécharger » (TX.download), « Prendre le fichier téléchargé » (TX.pickup), « Choisir le fichier… » (TX.up.choose), « Livré avec la suite. » (planches_texts.js, deliveredWhy) sont ceux de l'écran ;
// les deux phrases de la voie 1, « Ouvrir la page de l'éditeur » et la cause de la voie 3 sont dans TX.ways. La famille de la source (fiche d'un pays, route, plans d'eau…) donne ce que fait chaque geste (`gestures`) :
// ses attributs `data-*` sont ceux qu'elle a déjà, pour que ses cas et ses écouteurs ne changent pas.
//
//   waysWords() → les mots de l'écran, dans la langue (ce que waysParts attend) ;
//   waysBlock(sid, { gestures, pageUrl, access, note, open }) → le HTML de la ligne : le pli (phrase de la voie 1, voies 2 à 4), ou la seule phrase quand il n'y a pas de voie 2 à 4, ou '' sans rien à dessiner.
//     `open` : le pli est ouvert (l'état est celui de l'écran, il le lit de wireFolds : clé `ways:<source>`).
import {
  fold
} from '../../frame/lib/fold.js';
import {
  catSource,
  esc,
  tt
} from './state.js';
import {
  TX
} from './texts.js';
import {
  TXP
} from './planches_texts.js';
import {
  waysFor,
  waysParts
} from './ways.js';

/** Les mots de l'écran de la ligne des voies, dans la langue. */
export const waysWords = () => ({
  autoOn: tt(TX.ways.autoOn),
  autoOff: tt(TX.ways.autoOff),
  delivered: tt(TXP.deliveredWhy),
  page: tt(TX.ways.page)
});
/** La cause de la voie 3 éteinte (le fichier attendu manque dans Téléchargements) : la phrase de l'écran, à poser en `why` du geste. */
export const noFileWhy = file => `<span class="f-muted" data-ways-why="no-file">${esc(tt(TX.ways.noFile, {
  f: String(file ?? '').replace(/[\p{Cc}]/gu, ' ').slice(0, 80)
}))}</span>`;
/** La ligne des voies de la source `sid` : le pli, la phrase seule, ou ''. */
export function waysBlock(sid, o = {}) {
  const p = waysParts(sid, waysFor(sid, catSource(sid)), {
    esc,
    words: waysWords(),
    gestures: o.gestures,
    pageUrl: o.pageUrl,
    access: o.access,
    note: o.note
  });
  if (!p.body) return p.head ? `<p class="f-muted" data-ways-line="${esc(sid)}">${p.head}</p>` : '';
  if (!p.head) return p.body;
  return fold({
    cls: 'd-lc',
    key: `ways:${sid}`,
    open: o.open === true,
    attrs: {
      'data-ways-fold': sid
    },
    head: `<span class="d-lct">${p.head}</span><i class="d-chev" aria-hidden="true"></i>`,
    body: p.body
  });
}
