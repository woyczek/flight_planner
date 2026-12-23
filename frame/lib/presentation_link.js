/* Le lien « Présentation de Pilote » : UNE constante, dans UN fichier du cadre (l'ergonome, 23 déc. 2026). La ligne du menu d'aide « ? » (frame/help/help.js) et la carte « À propos » des Réglages
 * (frame/settings/diagnostic.js, qui importe ce fichier : window.FramePresentation) la lisent ; aucune adresse n'est copiée ailleurs.
 *
 * Où mène-t-il ? Sur le SITE PUBLIÉ (GitHub Pages : la V2 à la racine, la V3 sous /v3/, la présentation sous /site/ : .github/workflows/pages.yml), le lien est RELATIF, calculé depuis la racine de la
 * suite (ROOT = …/v3/) : `../site/?presentation`, même onglet. AUCUNE adresse absolue n'est écrite ici : elle porterait le compte du propriétaire du dépôt, et l'éditeur est l'association ASR, dont l'adresse
 * du site peut changer. Dans la suite INSTALLÉE (servie par un lanceur) et partout où la page n'est pas sous /v3/ en https : PAS de lien (href rend '') — l'adresse de la présentation d'une suite installée est
 * à décider (l'ergonome) ; c'est ICI qu'elle se posera, une place vide jusque-là.
 *
 * Code pur : ni DOM, ni réseau, ni stockage. Script classique : window.FramePresentation. */
(() => {
  'use strict';

  /** Le chemin de la présentation, relatif à la racine de la suite publiée (…/v3/) : le site est un dossier frère de /v3/. */
  const PATH = '../site/?presentation';

  /** Le libellé de la ligne, [fr, en, de, es] ; « Pilote » est le nom de l'application. */
  const LABEL = ['Présentation de Pilote', 'Presentation of Pilote', 'Präsentation von Pilote', 'Presentación de Pilote'];

  /** L'adresse du lien, ou '' (pas de lien). `root` : la racine de la suite (une adresse) ; `launcher` : vrai si la page est servie par un lanceur ; `protocol` : celui de la page. Seul le site publié
   *  (https, sans lanceur, racine sous « /v3/ ») a un lien. */
  function href({
    root,
    launcher,
    protocol
  } = {}) {
    if (launcher || protocol !== 'https:') return '';

    try {
      const base = new URL(root);

      return base.protocol === 'https:' && /\/v3\/$/.test(base.pathname) ? new URL(PATH, base).href : '';
    } catch {
      return '';
    }
  }

  /** « Ici, la présentation est joignable » : LA fonction que lisent les deux entrées (le menu « ? » et la carte « À propos » des Réglages), jamais un test recopié. Vrai seulement sur le site publié. */
  const reachable = where => href(where) !== '';

  window.FramePresentation = Object.freeze({
    PATH,
    LABEL,
    href,
    reachable
  });
})();
