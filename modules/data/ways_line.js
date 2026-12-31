// V3 data — la LIGNE des voies d'une source, dessinée (ways.js dit lesquelles et pourquoi ; ici les mots de l'écran et le pli). L'ergonome, 26 déc. 2026 : les quatre voies sont le MODÈLE de la ligne, pas son état de repos :
// la ligne fermée ne change pas ; les voies se lisent dans la source OUVERTE, dans l'ordre, sous le pli de la suite (frame/lib/fold.js) dont le TITRE est la ligne du régime qui existe déjà (« Prise par le lanceur, repli à la main », « À la main »),
// mot pour mot, le chevron sur cette ligne : le bloc fermé garde sa hauteur. Les deux phrases de la voie 1 (TX.ways) ne servent qu'à une source qui n'a AUCUNE ligne de régime ; un livré garde « Livré avec la suite. » (et sa note) pour titre.
// Aucun mot n'est écrit ici : « Télécharger » (TX.download), « Prendre le fichier téléchargé » (TX.pickup), « Choisir le fichier… » (TX.up.choose), « Livré avec la suite. » (planches_texts.js, deliveredWhy) sont ceux de l'écran ;
// les deux phrases de la voie 1, « Ouvrir la page de l'éditeur » et la cause de la voie 3 sont dans TX.ways. La famille de la source (fiche d'un pays, route, plans d'eau…) donne ce que fait chaque geste (`gestures`) :
// ses attributs `data-*` sont ceux qu'elle a déjà, pour que ses cas et ses écouteurs ne changent pas.
//
//   waysWords() → les mots de l'écran, dans la langue (ce que waysParts attend) ;
//   waysHeader(sid, { h4, regime, regimeAttrs, rest, page, gestures, hand, pageUrl, access, note, open }) → l'EN-TÊTE de la source (`.d-srch`, ses enfants dans le même ordre : le nom, la ligne du régime, `rest`) :
//     quand il y a des voies 2 à 4 à dessiner, le pli de la suite (`fold`, classe `d-wf`) dont le titre (`d-srch`) est l'en-tête lui-même (la ligne du régime porte le chevron) et dont le corps est le bloc des voies ;
//     sinon le même en-tête en `<div class="d-srch">`, sans chevron. `h4` : le nom déjà en HTML ; `page` : la phrase existante de la page de l'éditeur (voie 2 : première ligne du corps ; sans pli, elle suit la ligne du régime) ; `hand` : le HTML des voies 3 et 4 que la famille de la source dessine déjà (leurs attributs `data-*` ne bougent pas), posé après la voie 2 ; `regime` : le TEXTE de la ligne du régime ('' : aucune) ; `regimeAttrs` : ses attributs (`data-regime-line`) ; `rest` : le HTML qui suit
//     la ligne du régime (la mention personnelle, la ligne de la page). `open` : l'état du pli (celui de l'écran, retenu par wireFolds : clé `ways:<source>`).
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

// Les deux mots que frame/aerodb dit déjà (la page de l'éditeur, le fichier manquant de Téléchargements) y sont écrits UNE fois (words.js) : l'écran les lit de `aerodb.words()`, résolu au montage (module.js) et posé ici ; jamais de copie.
let aerodbWords = null;
/** Pose les mots d'AeroDB (`await aerodb.words()` : { handPage: [fr,en,de,es], noFile: f => [fr,en,de,es] }) ; null : ils ne sont pas là, la page de l'éditeur et la cause de la voie 3 ne se dessinent pas. */
export const setAerodbWords = w => {
  aerodbWords = w && Array.isArray(w.handPage) && typeof w.noFile === 'function' ? w : null;
};
/** Les mots de l'écran de la ligne des voies, dans la langue. */
export const waysWords = () => ({
  autoOn: tt(TX.ways.autoOn),
  autoOff: tt(TX.ways.autoOff),
  delivered: tt(TXP.deliveredWhy),
  page: aerodbWords ? tt(aerodbWords.handPage) : ''
});
/** La cause de la voie 3 éteinte (le fichier attendu manque dans Téléchargements) : la phrase de l'écran, à poser en `why` du geste ; '' sans les mots d'AeroDB. */
export const noFileWhy = file => aerodbWords ? `<span class="f-muted" data-ways-why="no-file">${esc(tt(aerodbWords.noFile(String(file ?? '').replace(/[\p{Cc}]/gu, ' ').slice(0, 80))))}</span>` : '';
/** La même cause en TEXTE (une notification, un message) : « Aucun fichier « export.csv » dans Téléchargements. » ; '' sans les mots d'AeroDB. */
export const noFileText = file => aerodbWords ? tt(aerodbWords.noFile(String(file ?? '').replace(/[\p{Cc}]/gu, ' ').slice(0, 80))) : '';
/** Le titre du pli : le texte de la ligne du régime qui existe ; à défaut (aucune ligne de régime) la phrase de la voie 1 ; un livré garde « Livré avec la suite. » (+ la note). '' sans rien. */
const titleOf = (regime, p, delivered) => delivered ? p.head : regime || p.head;
/** L'en-tête de la source `sid` (voir plus haut). */
export function waysHeader(sid, o = {}) {
  const ways = waysFor(sid, catSource(sid)),
    p = waysParts(sid, ways, {
      esc,
      words: waysWords(),
      gestures: o.gestures,
      pageUrl: o.pageUrl,
      access: o.access,
      note: o.note
    }),
    title = titleOf(o.regime ? esc(o.regime) : '', p, ways.auto === 'delivered'),
    // le chevron ne reste jamais seul à la ligne : le dernier mot du titre et lui vont ensemble
    line = chev => {
      if (!title) return '';
      const cut = chev ? title.lastIndexOf(' ') + 1 : 0;
      return `<p class="f-muted d-regbadge"${o.regimeAttrs ? ` ${o.regimeAttrs}` : ''}>${chev ? `${title.slice(0, cut)}<span class="d-nw">${title.slice(cut)}${chev}</span>` : title}</p>`;
    },
    inner = (chev, page = '') => `${o.h4 || ''}${title ? line(chev) : chev}${o.rest || ''}${page}`;
  // la phrase de la page de l'éditeur (o.page) EST la voie 2 d'une source à prendre soi-même : première ligne du corps du pli ; sans pli, elle reste sous la ligne du régime
  const body = `${o.page || ''}${p.body}${o.hand || ''}`;
  if (!p.body && !o.hand) return `<div class="d-srch">${inner('', o.page || '')}</div>`;
  return fold({
    cls: 'd-wf',
    key: `ways:${sid}`,
    open: o.open === true,
    attrs: {
      'data-ways-fold': sid
    },
    sumCls: 'd-srch',
    head: inner('<i class="d-chev" aria-hidden="true"></i>'),
    body: `<div class="d-wb">${body}</div>`
  });
}
