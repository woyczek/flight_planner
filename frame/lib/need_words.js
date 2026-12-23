// V3 frame/lib (propriétaire : frame) — les phrases « il manque quelque chose avant le geste » qu'un module dit AVANT le clic, sans la notification ni le geste
// (ctx.needLauncherText, ctx.needTrigram) : la raison d'un lanceur absent et la phrase du trigramme, écrites UNE fois, lues par le cadre, par les Réglages et par les
// modules. Code sans stockage ; script classique (window.FrameNeedWords), chargé avant app.js.
//
// API : TRIGRAM (la ligne [fr, en, de, es] de la phrase, lue par `T.syncNeedTrigram` des Réglages) ; launcherKey(state, declared) → la clé de la raison dans `need` ci-dessous (T.need du cadre) ('none', 'down', 'lan', 'undeclared'), ou '' quand le lanceur peut servir (état 'up'
//   et routes déclarées) ; trigramFor(t) → { text, href } : la phrase « Indiquez votre trigramme : Réglages › Identité » (t résout la ligne [fr, en, de, es]) et le lien de l'écran
//   où on le règle.
(function() {
  'use strict';
  const TRIGRAM = ['Indiquez votre trigramme : Réglages › Identité', 'Enter your trigram: Settings › Identity',
    'Geben Sie Ihr Kürzel an: Einstellungen › Identität',
    'Indique su trigrama: Ajustes › Identidad'
  ];
  // les raisons pour lesquelles un geste qui passe par le lanceur ne part pas (ctx.needLauncher, SOG-0208) : [fr, en, de, es], lues par le cadre (T.need) et par ctx.needLauncherText
  const NEED = {
    none: [
      'Cette fonction passe par le lanceur du poste, et aucun lanceur ne sert cette page : ouvrez la suite par le lanceur de votre ordinateur.',
      'This function goes through the workstation’s launcher, and no launcher serves this page: open the suite through your computer’s launcher.',
      'Diese Funktion läuft über den Starter des Arbeitsplatzes, und diese Seite wird von keinem Starter ausgeliefert: Öffnen Sie die Suite über den Starter Ihres Rechners.',
      'Esta función pasa por el lanzador del puesto y ningún lanzador sirve esta página: abra la suite desde el lanzador de su ordenador.'
    ],
    down: ['Le lanceur du poste ne répond pas : relancez-le, puis réessayez.',
      'The workstation’s launcher is not answering: start it again, then retry.',
      'Der Starter des Arbeitsplatzes antwortet nicht: Starten Sie ihn neu und versuchen Sie es erneut.',
      'El lanzador del puesto no responde: vuelva a iniciarlo y reintente.'
    ],
    undeclared: ['Ce module n’a pas déclaré les routes du lanceur dont il a besoin (meta.launcher).',
      'This module has not declared the launcher routes it needs (meta.launcher).',
      'Dieses Modul hat die benötigten Starter-Routen nicht deklariert (meta.launcher).',
      'Este módulo no ha declarado las rutas del lanzador que necesita (meta.launcher).'
    ],
    // la suite a été arrêtée voulument depuis cet onglet : une seule voix, sans « Réessayer » (le geste en attente s'oublie)
    stopped: ['La suite est arrêtée sur ce poste. Pour la retrouver, relancez {quoi}.',
      'The suite is stopped on this computer. To get it back, start {quoi} again.',
      'Die Suite ist auf diesem Rechner beendet. Um sie wieder zu nutzen, starten Sie {quoi} neu.',
      'La suite está detenida en este equipo. Para recuperarla, vuelva a iniciar {quoi}.'
    ],
    // l'ordre d'arrêt a été donné mais le lanceur répond toujours (l'armement de 30 s tombe) : jamais en silence
    notStopped: ['La suite ne s’est pas arrêtée. Réessayez.', 'The suite did not stop. Try again.',
      'Die Suite wurde nicht beendet. Versuchen Sie es erneut.',
      'La suite no se ha detenido. Inténtelo de nuevo.'
    ],
    retry: ['Réessayer', 'Retry', 'Erneut versuchen', 'Reintentar'],
    back: ['Le lanceur répond de nouveau.', 'The launcher is answering again.', 'Der Starter antwortet wieder.',
      'El lanzador responde de nuevo.'
    ],
    still: ['Le lanceur ne répond toujours pas.', 'The launcher is still not answering.', 'Der Starter antwortet weiterhin nicht.',
      'El lanzador sigue sin responder.'
    ]
  };
  // le site de la compagnie est à confirmer (le relais a refusé son hôte : 403, X-SOG-Reason: unconfirmed) : UNE phrase, ici, que lisent la note du cadre, les modules (ctx.needSiteConfirm)
  // et les Réglages ; elle cite le geste qui confirme, le bouton « Enregistrer et confirmer le site » du module Site (modules/website/module.js, clé saveConfirm), et son chemin
  // (menu « Site », écran « Site de la compagnie ») ; la forme est celle de l'ergonome (23 déc. 2026). Sur un appareil relié ou du réseau local, le geste est refusé : la phrase renvoie à l'ordinateur
  const SITE_HERE = [
    'Le site de la compagnie est à confirmer sur ce poste : vérifiez son adresse, puis « Enregistrer et confirmer le site »',
    'The airline’s website is to be confirmed on this workstation: check its address, then “Save and confirm the website”',
    'Die Website der Fluggesellschaft muss auf diesem Rechner noch bestätigt werden: Prüfen Sie ihre Adresse und wählen Sie dann „Speichern und Website bestätigen“',
    'El sitio de la aerolínea está pendiente de confirmar en este puesto: compruebe su dirección y elija después «Guardar y confirmar el sitio»'
  ];
  const SITE_PAIRED = ['Le site de la compagnie est à confirmer : faites-le sur l’ordinateur',
    'The airline’s website is to be confirmed: do it on the computer',
    'Die Website der Fluggesellschaft muss noch bestätigt werden: Tun Sie das am Computer',
    'El sitio de la aerolínea está pendiente de confirmar: hágalo en el ordenador'
  ];
  const SITE_WHERE = ['(Site › Site de la compagnie)', '(Website › Airline website)', '(Website › Website der Fluggesellschaft)',
    '(Sitio › Sitio de la aerolínea)'
  ];
  const SITE_OPEN = ['Ouvrir Site de la compagnie', 'Open Airline website', 'Website der Fluggesellschaft öffnen',
    'Abrir Sitio de la aerolínea'
  ];
  window.FrameNeedWords = {
    TRIGRAM,
    need: NEED,
    // { text, here, note, open } : `text` la phrase complète avec le chemin ; `here` faux sur un appareil relié (`lan`) : la phrase renvoie à l'ordinateur ; `note` la phrase de la note du
    // cadre (sans le chemin : le bouton `open`, « Ouvrir Site de la compagnie », y mène) ; `open` vide quand `here` est faux
    siteConfirmFor: (t, lan) => {
      const text = `${t(lan ? SITE_PAIRED : SITE_HERE)} ${t(SITE_WHERE)}.`;
      return {
        text,
        here: !lan,
        note: lan ? text : `${t(SITE_HERE)}.`,
        open: lan ? '' : t(SITE_OPEN)
      };
    },
    launcherKey: (state, declared) => state !== 'up' ? state : declared ? '' : 'undeclared',
    trigramFor: t => ({
      text: t(TRIGRAM),
      href: '#settings?card=identity'
    })
  };
})();
