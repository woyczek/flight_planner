// V3 aerodb — LA phrase de l'offre d'un pays entier (l'ergonome, 28 déc. 2026 : « Plusieurs de vos vols restent dans le même pays. Voulez-vous toutes les données de {c} sur ce poste ? »).
// Une seule constante, lue par l'écran (le cadre n'a aucun texte de l'offre chez lui). Aucun réseau, aucune écriture, aucun minuteur.
// `AeroDBOfferText.line(name, lang)` → la phrase avec le nom du pays à la place de `{c}` ; la langue 'fr' | 'en' | 'de' | 'es' ('fr' par défaut) ; un nom vide ou sans texte : ''.
// Le français porte l'espace fine insécable (U+202F) avant « ? » ; « Télécharger » (oui) et la croix (non) sont ceux de la note flottante, écrits par l'écran.
(() => {
  'use strict';
  if (window.AeroDBOfferText) return;
  const LANGS = ['fr', 'en', 'de', 'es'],
    SAID = Object.freeze(['Plusieurs de vos vols restent dans le même pays. Voulez-vous toutes les données de {c} sur ce poste\u202f?',
      'Several of your flights stay in the same country. Do you want all the data of {c} on this computer?',
      'Mehrere Ihrer Flüge bleiben im selben Land. Möchten Sie alle Daten von {c} auf diesem Rechner?',
      'Varios de sus vuelos se quedan en el mismo país. ¿Quiere todos los datos de {c} en este equipo?'
    ]);
  window.AeroDBOfferText = Object.freeze({
    texts: SAID,
    line: (name, lang = 'fr') => {
      const n = typeof name === 'string' ? name.trim() : '';
      return n ? SAID[Math.max(0, LANGS.indexOf(lang))].replace('{c}', () => n) : '';
    }
  });
})();
