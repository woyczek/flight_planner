/* aerodb — les noms des PARTIES d'une zone (`AeroCatalogue.partNamesOf`), déplacés de catalogue.js pour tenir le plafond I65 ; le corps est inchangé. Chargé APRÈS catalogue.js (aerodb.sources() et test/catalogue.html le font) : il ajoute
   `partNamesOf` à AeroCatalogue, donc à ce que rend aerodb.sources() ; l'écran « Sources » (sources.js) ne s'en sert pas et ne le charge pas. */
(() => {
  'use strict';
  const G = typeof window !== 'undefined' ? window : self;
  if (G.AeroCataloguePartNames) return;
  /** Les PARTIES d'une zone dont le territoire n'est pas d'un seul tenant (SOG-0273 / Réglages : « PT · 3 zones : continent, Madère, Açores »), ou null : [[fr, en, de, es], …] dans l'ordre d'affichage. Seules les zones dont les parties sont SUES (contours de shared/carto/aero_zones_geo.js regroupés par proximité, nommés
   *  d'après leurs coordonnées) sont dans la table ; une zone d'un seul tenant, ou dont les parties ne sont pas nommées, rend null : jamais de nom deviné. */
  const PART_NAMES = {
    pt: [
      ['continent', 'mainland', 'Festland', 'continente'],
      ['Madère', 'Madeira', 'Madeira', 'Madeira'],
      ['Açores', 'Azores', 'Azoren', 'Azores']
    ],
    es: [
      ['péninsule et Baléares', 'peninsula and Balearic Islands', 'Festland und Balearen', 'península y Baleares'],
      ['Canaries', 'Canary Islands', 'Kanarische Inseln', 'Canarias']
    ],
    nl: [
      ['Pays-Bas européens', 'European Netherlands', 'Europäische Niederlande', 'Países Bajos europeos'],
      ['Bonaire', 'Bonaire', 'Bonaire', 'Bonaire']
    ],
    dk: [
      ['Danemark (continent et îles)', 'Denmark (mainland and islands)', 'Dänemark (Festland und Inseln)',
        'Dinamarca (continente e islas)'
      ],
      ['Bornholm', 'Bornholm', 'Bornholm', 'Bornholm']
    ],
    no: [
      ['Norvège continentale', 'mainland Norway', 'Festlandnorwegen', 'Noruega continental'],
      ['Jan Mayen', 'Jan Mayen', 'Jan Mayen', 'Jan Mayen'],
      ['Bjørnøya (île aux Ours)', 'Bjørnøya (Bear Island)', 'Bjørnøya (Bäreninsel)', 'Bjørnøya (isla de los Osos)'],
      ['Svalbard', 'Svalbard', 'Svalbard', 'Svalbard']
    ],
    us: [
      ['États-Unis continentaux', 'contiguous United States', 'zusammenhängende USA', 'Estados Unidos continentales'],
      ['Alaska (et Aléoutiennes)', 'Alaska (and Aleutian Islands)', 'Alaska (und Aleuten)', 'Alaska (y Aleutianas)'],
      ['Hawaï', 'Hawaii', 'Hawaii', 'Hawái']
    ]
  };
  const partNamesOf = zone => (PART_NAMES[String(zone || '').toLowerCase()] || null) && PART_NAMES[String(zone).toLowerCase()].map(n => n
    .slice());
  G.AeroCataloguePartNames = {
    partNamesOf
  };
  if (G.AeroCatalogue) G.AeroCatalogue.partNamesOf = partNamesOf;
})();
