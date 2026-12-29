// V3 frame/lib (propriétaire : frame) — l'état du profil de la page tant que frame/lib/long_tasks.js n'est pas chargé (SOG-0430), sorti de frame/app.js (29 déc. 2026, plafond I65).
// Jamais `undefined` : un lecteur qui lit `.state` ne plante pas (le test A284 attendait « running » et se terminait en erreur). Script classique : window.FrameProfilerWait, chargé avant app.js ;
// objet gelé, sans stockage ni DOM.
(function() {
  'use strict';
  window.FrameProfilerWait = Object.freeze({
    state: 'idle',
    everyMs: 0,
    list: Object.freeze([])
  });
})();
