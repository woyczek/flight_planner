// V3 data — textes du pli « Moteur de route » du groupe des procédures (le module compilé du moteur de route, forme archive ; l'ergonome, 31 déc. 2026) : [fr, en, de, es] (CLAUDE.md : quatre langues, à l'écriture).
// Les mots sont ceux de l'ergonome ; l'état sous le nom reprend la phrase du Diagnostic (Réglages › À propos) de la même cause, sans le préfixe « Moteur de route : » (le nom du pli le dit) ni le remède « script ».
// Aucun texte ne porte un chemin de ce poste : le fichier attendu est nommé, jamais son dossier.
export const TXE = {
  title: ['Moteur de route', 'Route engine', 'Routenmotor', 'Motor de rutas'],
  // l'état, sous le nom : une phrase par état du verbe engine/plan
  state: {
    absent: ['Python (pas de module compilé sur ce poste). Les calculs de route sont plus lents.',
      'Python (no compiled module on this computer). Route calculations are slower.',
      'Python (kein kompiliertes Modul auf diesem Rechner). Routenberechnungen sind langsamer.',
      'Python (sin módulo compilado en este equipo). Los cálculos de ruta son más lentos.'
    ],
    unrecognised: ['Python. Le module compilé livré n’est pas reconnu : il n’est pas chargé. Reprenez-le sur la page de l’éditeur.',
      'Python. The delivered compiled module is not recognised: it is not loaded. Take it again from the publisher’s page.',
      'Python. Das mitgelieferte kompilierte Modul wird nicht erkannt: es wird nicht geladen. Holen Sie es erneut auf der Seite des Herausgebers.',
      'Python. El módulo compilado entregado no se reconoce: no se carga. Vuelva a tomarlo en la página del editor.'
    ],
    placed: ['Module compilé en place. Il servira au prochain démarrage du lanceur.',
      'Compiled module in place. It will be used at the next start of the launcher.',
      'Kompiliertes Modul vorhanden. Es wird beim nächsten Start des Launchers verwendet.',
      'Módulo compilado en su sitio. Se usará en el próximo arranque del lanzador.'
    ],
    loaded: ['Module compilé (Rust).', 'Compiled module (Rust).', 'Kompiliertes Modul (Rust).', 'Módulo compilado (Rust).']
  },
  what: [
    'Un module compilé pour votre système rend le calcul des routes plus rapide. Prenez-le sur la page de l’éditeur, puis donnez-le ici.',
    'A module compiled for your system makes route calculation faster. Take it from the publisher’s page, then give it here.',
    'Ein für Ihr System kompiliertes Modul beschleunigt die Routenberechnung. Holen Sie es auf der Seite des Herausgebers und geben Sie es hier ab.',
    'Un módulo compilado para su sistema acelera el cálculo de rutas. Tómelo en la página del editor y entréguelo aquí.'
  ],
  file: ['Fichier attendu : « {f} ».', 'Expected file: “{f}”.', 'Erwartete Datei: „{f}“.', 'Archivo esperado: «{f}».'],
  // un refus, une cause chacun, par notification : le code fermé du verbe (le détail va au journal du lanceur)
  reason: {
    'other-system': ['Ce fichier est fait pour un autre système que ce poste.',
      'This file is made for another system than this computer.',
      'Diese Datei ist für ein anderes System als diesen Rechner gemacht.', 'Este archivo es para otro sistema distinto de este equipo.'
    ],
    'other-version': ['Ce fichier est fait pour une autre version de la suite.', 'This file is made for another version of the suite.',
      'Diese Datei ist für eine andere Version der Suite gemacht.', 'Este archivo es para otra versión del conjunto.'
    ],
    invalid: ['Ce fichier n’est pas le module attendu, ou il est abîmé : rien n’a été changé.',
      'This file is not the expected module, or it is damaged: nothing was changed.',
      'Diese Datei ist nicht das erwartete Modul oder sie ist beschädigt: nichts wurde geändert.',
      'Este archivo no es el módulo esperado, o está dañado: no se ha cambiado nada.'
    ],
    'no-file': ['Aucun fichier « {f} » dans Téléchargements.', 'No file “{f}” in Downloads.', 'Keine Datei „{f}“ im Ordner Downloads.',
      'Ningún archivo «{f}» en Descargas.'
    ],
    'write-failed': ['Le module n’a pas pu être écrit : rien n’a été changé.', 'The module could not be written: nothing was changed.',
      'Das Modul konnte nicht geschrieben werden: nichts wurde geändert.', 'No se pudo escribir el módulo: no se ha cambiado nada.'
    ]
  }
};
