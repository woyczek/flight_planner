// aerodb — les MOTS d'écran que plusieurs blocs de frame/aerodb et le module Données disent de la même façon, écrits UNE fois (l'ergonome, 28 déc. 2026, la proposition de BUGS : « Ouvrir la page de l'éditeur » et « Pas encore de fichier {f} dans vos Téléchargements » existaient en trois copies : base_absent.js, heli_block.js, modules/data/texts.js).
// Quatre langues dans l'ordre [fr, en, de, es] (les mots de `AeroDB.tt`). Sans réseau, sans état, rien d'écrit. Lu par base_absent.js et heli_block.js (chargés après lui par aerodb.js, `OWN_NEEDS`) et par le module Données. Defines window.AeroDBWords = { handPage, noFile(f) }.
(() => {
  'use strict';
  if (window.AeroDBWords) return;
  window.AeroDBWords = Object.freeze({
    handPage: Object.freeze(['Ouvrir la page de l’éditeur', 'Open the publisher’s page', 'Seite des Herausgebers öffnen',
      'Abrir la página del editor'
    ]),
    // « Réessayer » : le geste d'une lecture ou d'un travail qui a échoué, le même partout (base_absent.js, heli_block.js)
    retry: Object.freeze(['Réessayer', 'Try again', 'Erneut versuchen', 'Reintentar']),
    /** `noFile(f)` : la phrase « pas encore de fichier f dans Téléchargements », f étant le nom attendu (un texte). */
    noFile: f => [`Pas encore de fichier ${f} dans vos Téléchargements.`, `No file ${f} in your Downloads yet.`, `Noch keine Datei ${f} in Ihren Downloads.`, `Aún no hay un archivo ${f} en sus Descargas.`]
  });
})();
