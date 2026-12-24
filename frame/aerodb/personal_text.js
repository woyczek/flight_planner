// V3 aerodb — LA phrase « usage personnel non coché » (l'ergonome, 24 déc. 2026 : un même motif fermé, `not-personal`, une même phrase, UNE constante, lue par les procédures du Royaume-Uni
// (modules/fuel/procedures.js) et par le besoin d'un vol (la phrase d'un pays dont la sortie est la coche) : jamais de copie). Aucun réseau, aucune écriture, aucun minuteur.
// `AeroDBPersonalText.line(names, lang)` → « {a}, {b} et {c} : usage personnel non coché. » : `names` = les noms de terrains ou de pays (une liste de textes, 20 au plus lus), la langue 'fr' | 'en' | 'de' | 'es' ('fr' par défaut) ;
// jusqu'à trois noms, tous ; au-delà, deux noms et « n autres ». Une liste vide ou sans texte : ''. Pas d'infobulle ni de lien : le lien « Ouvrir Données » est écrit par l'écran (Fuel), qui le tire de la navigation.
(() => {
  'use strict';
  if (window.AeroDBPersonalText) return;
  const LANGS = ['fr', 'en', 'de', 'es'],
    MAX = 20, // noms lus : une liste plus longue est tronquée, jamais refusée
    SAID = Object.freeze(['{names} : usage personnel non coché.', '{names}: personal use not ticked.',
      '{names}: persönliche Nutzung nicht angekreuzt.', '{names}: uso personal no marcado.'
    ]),
    AND = Object.freeze(['et', 'and', 'und', 'y']),
    OTHERS = Object.freeze(['{n} autres', '{n} others', '{n} weitere', '{n} más']);
  const names = list => (Array.isArray(list) ? list : []).filter(x => typeof x === 'string' && x.trim()).map(x => x.trim()).slice(0, MAX);
  /** La liste des noms dans la langue : « A », « A et B », « A, B et C », au-delà « A, B et 3 autres ». */
  function join(list, i) {
    if (list.length <= 1) return list[0] || '';
    if (list.length <= 3) return `${list.slice(0, -1).join(', ')} ${AND[i]} ${list.at(-1)}`;
    return `${list[0]}, ${list[1]} ${AND[i]} ${OTHERS[i].replace('{n}', list.length - 2)}`;
  }
  window.AeroDBPersonalText = Object.freeze({
    texts: Object.freeze({
      said: SAID,
      and: AND,
      others: OTHERS
    }),
    line: (list, lang = 'fr') => {
      const i = Math.max(0, LANGS.indexOf(lang)),
        l = names(list);
      return l.length ? SAID[i].replace('{names}', join(l, i)) : '';
    }
  });
})();
