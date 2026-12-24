// V3 frame/lib (propriétaire : le cadre) — la règle de la frappe, UNE constante (l'ergonome, 24 déc. 2026, mot de l'utilisateur).
//
// La règle de l'utilisateur : « Jamais rien « pendant la frappe » !!! En sortant du champ. » Un champ n'agit jamais à la touche : aucun effet (requête, écriture, calcul,
// téléchargement, message, déplacement de l'affichage) sur un évènement de frappe ; il part à la sortie du champ ou à la validation. Un délai de repos n'est pas une conformité.
// La liste des exceptions est CLOSE (mot de l'utilisateur) :
//   1. l'autocomplétion locale : une liste qui filtre ce qui est déjà sur l'appareil, sans réseau, sans écriture, sans rien déplacer d'autre ;
//   2. le BROUILLON d'un texte long (compte rendu, signalement, notes de suivi, atelier de Missions) : il se sauvegarde pendant la saisie, UNE seconde après la dernière touche,
//      sur l'appareil seulement, sans rien montrer ni rien recalculer, sans réseau ni lanceur ;
//   + les curseurs : l'aperçu suit le geste (doigt, souris, flèches), l'écriture part au relâcher ou à `change`.
// Un champ court (un code, un nombre, une date) n'a pas de brouillon : il écrit à la sortie.
//
// API : `FrameTyping.DRAFT_REST_MS` — le repos du brouillon d'un texte long (1000 ms), la SEULE valeur ; aucun module n'en déclare une autre.
// Un seul fichier pour les deux mondes (comme esc.js) : pas d'`export`, il pose `FrameTyping` sur la page ; un module ES le charge par `import '../../frame/lib/typing.js'`
// puis lit `globalThis.FrameTyping`.
(function() {
  'use strict';
  globalThis.FrameTyping ||= Object.freeze({
    DRAFT_REST_MS: 1000
  });
})();
