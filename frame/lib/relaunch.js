// V3 frame/lib (propriétaire : frame) — ce qu'il faut relancer quand le lanceur ne répond plus (SOG-0984, cas K3243 à K3249). Script classique (window.FrameRelaunch), chargé
// avant app.js ; une seule table de fragments, une seule lecture du code.
//
// Le lanceur donne deux codes de liste fermée dans GET /__setup/status : `form` (windows, deb, rpm, macos : une suite installée par un paquet, sans script, qu'on relance par son
// menu ; null pour le ZIP) et `script` (lancer.cmd, lancer.command, lancer.sh : le script de la racine d'un ZIP). Le transport (frame/store/transport_launcher.js) en tire UN code
// (windows, deb, rpm, macos, cmd, command, sh) ; le cadre le garde sur l'appareil (localStorage `sogFrame:relaunch`, une valeur de la liste, rien de sensible) puisqu'il sert justement
// quand le lanceur ne répond plus. Une autre valeur, ou rien de lu : le fragment neutre « la suite » (jamais lancer.cmd par défaut). Une suite installée ne se met pas à jour en se relançant.
// Aucune phrase du cadre n'écrit un nom de script : elle prend {quoi} d'ici (cas K3248 ; Réglages lira le même fragment dans un second temps).
//
// API : create({ t }) → { note(code), what(), loadDown(m, stopped), screenOld() } ; `t` : la fonction de traduction du cadre ({jeton} remplacés, langue de l'appli).
//   note(code) retient le code lu par la détection du lanceur (une écriture seulement si la valeur change) ; what() : le fragment, dans la langue ; loadDown(m, stopped) : la phrase
//   d'un écran `m` qui ne se charge pas (stopped : l'arrêt est voulu dans cet onglet) ; screenOld() : la phrase d'un écran plus récent que le lanceur.
(function() {
  'use strict';
  const CODES = ['cmd', 'command', 'sh', 'windows', 'deb', 'rpm', 'macos'],
    INSTALLED = ['windows', 'deb', 'rpm', 'macos'];
  const KEY = 'sogFrame:relaunch';
  const TX = {
    what: {
      cmd: ['lancer.cmd', 'lancer.cmd', 'lancer.cmd', 'lancer.cmd'],
      command: ['lancer.command', 'lancer.command', 'lancer.command', 'lancer.command'],
      sh: ['lancer.sh', 'lancer.sh', 'lancer.sh', 'lancer.sh'],
      windows: ['la suite depuis le menu Démarrer', 'the suite from the Start menu', 'die Suite über das Startmenü',
        'la suite desde el menú Inicio'
      ],
      deb: ['la suite depuis le menu des applications', 'the suite from the applications menu', 'die Suite über das Anwendungsmenü',
        'la suite desde el menú de aplicaciones'
      ],
      rpm: ['la suite depuis le menu des applications', 'the suite from the applications menu', 'die Suite über das Anwendungsmenü',
        'la suite desde el menú de aplicaciones'
      ],
      macos: ['la suite depuis le dossier Applications', 'the suite from the Applications folder',
        'die Suite aus dem Ordner „Programme“',
        'la suite desde la carpeta Aplicaciones'
      ],
      none: ['la suite', 'the suite', 'die Suite', 'la suite']
    },
    loadDown: ['Le lanceur de ce poste ne répond plus : relancez {quoi}. L’écran « {m} » se chargera de lui-même à son retour.',
      'This computer’s launcher is no longer answering: start {quoi} again. The “{m}” screen will load by itself when it is back.',
      'Der Starter dieses Rechners antwortet nicht mehr: Starten Sie {quoi} neu. Der Bildschirm „{m}“ lädt sich von selbst, sobald er wieder da ist.',
      'El lanzador de este equipo ya no responde: vuelva a iniciar {quoi}. La pantalla «{m}» se cargará sola cuando vuelva.'
    ],
    loadStopped: ['La suite est arrêtée sur ce poste : l’écran « {m} » se chargera de lui-même quand vous aurez relancé {quoi}.',
      'The suite is stopped on this computer: the “{m}” screen will load by itself once you have started {quoi} again.',
      'Die Suite ist auf diesem Rechner beendet: Der Bildschirm „{m}“ lädt sich von selbst, sobald Sie {quoi} neu gestartet haben.',
      'La suite está detenida en este equipo: la pantalla «{m}» se cargará sola cuando haya vuelto a iniciar {quoi}.'
    ],
    // trois phrases : un script nommé ({quoi} dans la parenthèse) ; rien de lu (la parenthèse disparaît) ; une suite installée (installer la version à jour, puis la relancer)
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
    screenOldInstalled: ['Le lanceur de ce poste est plus ancien que cet écran : installez la version à jour, puis relancez {quoi}.',
      'This computer’s launcher is older than this screen: install the up-to-date version, then start {quoi} again.',
      'Der Starter dieses Rechners ist älter als dieser Bildschirm: Installieren Sie die aktuelle Version und starten Sie dann {quoi} neu.',
      'El lanzador de este equipo es más antiguo que esta pantalla: instale la versión actualizada y vuelva a iniciar {quoi}.'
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
        screenOld: () => INSTALLED.includes(code) ? t(TX.screenOldInstalled, {
          quoi: what()
        }) : code ? t(TX.screenOld, {
          quoi: what()
        }) : t(TX.screenOldBare)
      };
    }
  };
})();
