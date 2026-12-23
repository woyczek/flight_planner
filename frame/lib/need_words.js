// V3 frame/lib (propriétaire : frame) — les phrases « il manque quelque chose avant le geste » qu'un module dit AVANT le clic, sans la notification ni le geste
// (ctx.needLauncherText, ctx.needTrigram) : la raison d'un lanceur absent et la phrase du trigramme, écrites UNE fois, lues par le cadre, par les Réglages et par les
// modules. Code sans stockage ; script classique (window.FrameNeedWords), chargé avant app.js.
//
// API : TRIGRAM (la ligne [fr, en, de, es] de la phrase, lue par `T.syncNeedTrigram` des Réglages) ; launcherKey(state, declared) → la clé de la raison dans T.need du cadre ('none', 'down', 'lan', 'undeclared'), ou '' quand le lanceur peut servir (état 'up'
//   et routes déclarées) ; trigramFor(t) → { text, href } : la phrase « Indiquez votre trigramme : Réglages › Identité » (t résout la ligne [fr, en, de, es]) et le lien de l'écran
//   où on le règle.
(function() {
  'use strict';
  const TRIGRAM = ['Indiquez votre trigramme : Réglages › Identité', 'Enter your trigram: Settings › Identity',
    'Geben Sie Ihr Kürzel an: Einstellungen › Identität',
    'Indique su trigrama: Ajustes › Identidad'
  ];
  window.FrameNeedWords = {
    TRIGRAM,
    launcherKey: (state, declared) => state !== 'up' ? state : declared ? '' : 'undeclared',
    trigramFor: t => ({
      text: t(TRIGRAM),
      href: '#settings?card=identity'
    })
  };
})();
