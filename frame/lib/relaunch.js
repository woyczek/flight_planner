// V3 frame/lib (propriétaire : frame) — ce qu'il faut relancer quand le lanceur ne répond plus (SOG-0984, cas K3243 à K3249). Script classique (window.FrameRelaunch), chargé
// avant app.js ; une seule table de fragments, une seule lecture du code.
//
// Le lanceur donne un code de liste fermée (cmd, command, sh, menu) dans GET /__setup/status (`relaunch`) pendant qu'il répond ; le cadre le garde sur l'appareil (localStorage
// `sogFrame:relaunch`, une valeur de la liste, rien de sensible) puisqu'il sert justement quand le lanceur ne répond plus. Une autre valeur, ou rien de lu : le fragment neutre.
//   cmd, command, sh : le script de la racine ; menu : une suite installée par un paquet (pas de script ; elle ne se met pas à jour en se relançant).
// Aucune phrase du cadre n'écrit un nom de script : elle prend {quoi} d'ici (cas K3248 ; Réglages lira le même fragment dans un second temps).
//
// API : create({ t }) → { note(code), what(), loadDown(m, stopped), screenOld() } ; `t` : la fonction de traduction du cadre ({jeton} remplacés, langue de l'appli).
//   note(code) retient le code lu par la détection du lanceur (une écriture seulement si la valeur change) ; what() : le fragment, dans la langue ; loadDown(m, stopped) : la phrase
//   d'un écran `m` qui ne se charge pas (stopped : l'arrêt est voulu dans cet onglet) ; screenOld() : la phrase d'un écran plus récent que le lanceur.
(function() {
  'use strict';
  const CODES = ['cmd', 'command', 'sh', 'menu'],
    KEY = 'sogFrame:relaunch';
  const TX = {
    what: {
      cmd: ['lancer.cmd', 'lancer.cmd', 'lancer.cmd', 'lancer.cmd'],
      command: ['lancer.command', 'lancer.command', 'lancer.command', 'lancer.command'],
      sh: ['lancer.sh', 'lancer.sh', 'lancer.sh', 'lancer.sh'],
      menu: ['la suite depuis le menu de votre ordinateur', 'the suite from your computer’s menu',
        'die Suite über das Menü Ihres Rechners',
        'la suite desde el menú de su equipo'
      ],
      none: ['le lanceur', 'the launcher', 'den Starter', 'el lanzador']
    },
    loadDown: ['Le lanceur de ce poste ne répond plus : relancez {quoi}. L’écran « {m} » se chargera de lui-même à son retour.',
      'This computer’s launcher is no longer answering: start {quoi} again. The “{m}” screen will load by itself when it is back.',
      'Der Starter dieses Rechners antwortet nicht mehr: Starten Sie {quoi} neu. Der Bildschirm „{m}“ lädt sich von selbst, sobald er wieder da ist.',
      'El lanzador de este equipo ya no responde: vuelva a iniciar {quoi}. La pantalla «{m}» se cargará sola cuando vuelva.'
    ],
    loadStopped: ['La suite est arrêtée sur ce poste : relancez {quoi}. L’écran « {m} » se chargera de lui-même à son retour.',
      'The suite is stopped on this computer: start {quoi} again. The “{m}” screen will load by itself when it is back.',
      'Die Suite ist auf diesem Rechner beendet: Starten Sie {quoi} neu. Der Bildschirm „{m}“ lädt sich von selbst, sobald er wieder da ist.',
      'La suite está detenida en este equipo: vuelva a iniciar {quoi}. La pantalla «{m}» se cargará sola cuando vuelva.'
    ],
    // trois phrases : un script nommé ({quoi} dans la parenthèse) ; rien de lu (la parenthèse disparaît) ; une suite installée (elle ne se met pas à jour en se relançant)
    screenOld: ['Le lanceur de ce poste est plus ancien que cet écran : relancez-le à jour ({quoi}).',
      'This computer’s launcher is older than this screen: restart it up to date ({quoi}).',
      'Der Starter dieses Rechners ist älter als dieser Bildschirm: Starten Sie ihn aktuell neu ({quoi}).',
      'El lanzador de este equipo es más antiguo que esta pantalla: reinícielo actualizado ({quoi}).'
    ],
    screenOldBare: ['Le lanceur de ce poste est plus ancien que cet écran : relancez-le à jour.',
      'This computer’s launcher is older than this screen: restart it up to date.',
      'Der Starter dieses Rechners ist älter als dieser Bildschirm: Starten Sie ihn aktuell neu.',
      'El lanzador de este equipo es más antiguo que esta pantalla: reinícielo actualizado.'
    ],
    screenOldMenu: [
      'Le lanceur de ce poste est plus ancien que cet écran : installez la version à jour de la suite, puis relancez-la depuis le menu de votre ordinateur.',
      'This computer’s launcher is older than this screen: install the up-to-date version of the suite, then start it again from your computer’s menu.',
      'Der Starter dieses Rechners ist älter als dieser Bildschirm: Installieren Sie die aktuelle Version der Suite und starten Sie sie dann über das Menü Ihres Rechners neu.',
      'El lanzador de este equipo es más antiguo que esta pantalla: instale la versión actualizada de la suite y vuelva a iniciarla desde el menú de su equipo.'
    ],
  };
  window.FrameRelaunch = {
    create({
      t
    }) {
      let code = '';
      try {
        const v = localStorage.getItem(KEY);
        code = CODES.includes(v) ? v : '';
      } catch (e) {
        code = ''; // stockage fermé : le code vit le temps de la page
      }
      const what = () => t(TX.what[code || 'none']);
      return {
        note(c) {
          c = CODES.includes(c) ? c : '';
          if (c === code) return;
          code = c;
          try {
            if (c) localStorage.setItem(KEY, c);
            else localStorage.removeItem(KEY);
          } catch (e) {
            // stockage fermé : la valeur reste en mémoire
          }
        },
        what,
        loadDown: (m, stopped) => t(stopped ? TX.loadStopped : TX.loadDown, {
          m,
          quoi: what()
        }),
        screenOld: () => code === 'menu' ? t(TX.screenOldMenu) : code ? t(TX.screenOld, {
          quoi: what()
        }) : t(TX.screenOldBare)
      };
    }
  };
})();
