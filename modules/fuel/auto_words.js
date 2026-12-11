// V3 fuel — les phrases d'« Auto » sur la ligne du niveau : le niveau retenu, sa route (valide, non vérifiée, corrigée, la parité
// demandée au moteur), le lanceur pris, les causes. Sorti de module.js sans changement de comportement (I65, train de midi du
// 11 déc. 2026). Fichier PUR : aucun import, aucune page, aucun réseau.
//
// API : TX, les textes, quatre langues ([fr, en, de, es]) ; module.js les compose (tt) dans levelAuto.

export const TX = {
  // SOG-0529 : « Auto » ne retient qu'un niveau où le moteur de route (route/levels d'AeroDB) trouve une route VALIDE, et dit pourquoi
  // SOG-0908 (l'ergonome, 11/12) : « à l'estimation » — l'ordre est celui du carburant estimé de la série, pas celui des routes
  levelAutoValid: ['{fl} (auto) · {t} — le moins gourmand à l’estimation, avec une route valide',
    '{fl} (auto) · {t} — the lowest estimated burn, with a valid route',
    '{fl} (auto) · {t} — geringster geschätzter Verbrauch, mit gültiger Route',
    '{fl} (auto) · {t} — el de menor consumo estimado, con ruta válida'
  ],
  // SOG-0908 : une route que le moteur n'a pas pu contrôler en entier (verdict « non vérifiable », ou des contrôles non décidés) n'est
  // jamais dite « valide » (l'ergonome : sinon, une route donnée pour bonne puis refusée)
  levelAutoUnsure: ['{fl} (auto) · {t} — le moins gourmand à l’estimation, route non vérifiée en entier',
    '{fl} (auto) · {t} — the lowest estimated burn, route not fully checked',
    '{fl} (auto) · {t} — geringster geschätzter Verbrauch, Route nicht vollständig geprüft',
    '{fl} (auto) · {t} — el de menor consumo estimado, ruta no comprobada por completo'
  ],
  // SOG-0908 (l'ergonome) : la ligne d'état, en teinte d'avertissement, d'un niveau gardé dont la route n'est pas contrôlée en entier —
  // {n} : les points « non vérifiables » de la route (unverifiable_count du moteur : un contrôle non décidé à un endroit, pas une règle)
  levelAutoUnsureWarn: [
    'Route vérifiée, sauf en {n} point(s) que le moteur ne sait pas contrôler : le validateur Eurocontrol peut la refuser.',
    'Route checked, except at {n} point(s) the engine cannot check: the Eurocontrol validator may reject it.',
    'Route geprüft, außer an {n} Stelle(n), die die Engine nicht prüfen kann: Der Eurocontrol-Validator kann sie ablehnen.',
    'Ruta comprobada, salvo en {n} punto(s) que el motor no sabe comprobar: el validador de Eurocontrol puede rechazarla.'
  ],
  levelAutoDirect: [' ; raccord direct (aucune procédure volable à ce niveau)', '; direct connector (no procedure flyable at this level)',
    '; Direktanschluss (kein Verfahren auf dieser Fläche fliegbar)', '; enlace directo (ningún procedimiento volable a este nivel)'
  ],
  // SOG-0530 (l'ergonome, 21/11) : le niveau retenu est hors de la règle semi-circulaire (le moteur le dit : route/levels) — jusqu'au
  // lot C d'AeroDB, ce suffixe ; le choix ne change pas
  levelAutoSemi: [' — hors règle semi-circulaire', ' — outside the semicircular rule', ' — außerhalb der Halbkreisregel',
    ' — fuera de la regla semicircular'
  ],
  // SOG-0530 lot C (l'ergonome) : le moteur dit qu'aucun niveau conforme essayé n'a de route valide (no_conforming_valid) : la phrase
  // claire, au lieu du suffixe
  levelAutoNoConform: [' — aucun niveau conforme à la règle semi-circulaire n’a de route valide',
    ' — no level that follows the semicircular rule has a valid route',
    ' — keine Flugfläche nach der Halbkreisregel hat eine gültige Route',
    ' — ningún nivel conforme a la regla semicircular tiene ruta válida'
  ],
  // le pli de la raison du moteur (le bloc des critères du dégagement) : la phrase reste courte, la raison se déplie au toucher
  levelAutoWhyFold: ['Raison du moteur de route', 'Route engine’s reason', 'Begründung der Routenberechnung',
    'Motivo del motor de rutas'
  ],
  levelAutoPartial: [' ({n} niveaux jugés sur {m} : temps dépassé)', ' ({n} of {m} levels judged: time exceeded)',
    ' ({n} von {m} Flächen bewertet: Zeit überschritten)', ' ({n} de {m} niveles evaluados: tiempo excedido)'
  ],
  levelAutoNone: ['Auto : aucun niveau avec une route valide de {lo} à {hi}', 'Auto: no level with a valid route from {lo} to {hi}',
    'Auto: keine Fläche mit gültiger Route von {lo} bis {hi}', 'Auto: ningún nivel con ruta válida de {lo} a {hi}'
  ],
  // SOG-0563 (l'ergonome) : la recherche d'« Auto » dit où elle en est ; « route valide » n'est jamais affirmé
  // SOG-0908 (l'ergonome, 11/12) : pendant la vérification, le niveau que le moteur vérifie (`blind` déjà écrit dans le champ)
  levelAutoCheck: ['Vérification de la route à {fl}…', 'Checking the route at {fl}…', 'Route wird auf {fl} geprüft…',
    'Comprobando la ruta a {fl}…'
  ],
  // SOG-0908 : la seule correction d'« Auto » sous les yeux du pilote, et sa cause (liste fermée ; la raison du moteur reste dans le pli)
  // SOG-0908 b (l'ergonome, 11/12) : la parité demandée au moteur AVANT la recherche n'est pas une correction — le niveau de la bonne
  // famille et la route magnétique du tracé direct (un entier, aucune direction nommée)
  levelAutoParity: ['{from} → {to} : niveau {p}, route magnétique au {deg}°.', '{from} → {to}: {p} level, magnetic track {deg}°.',
    '{from} → {to}: {p} Flugfläche, missweisender Kurs {deg}°.', '{from} → {to}: nivel {p}, rumbo magnético {deg}°.'
  ],
  levelAutoParityWord: {
    odd: ['impair', 'odd', 'ungerade', 'impar'],
    even: ['pair', 'even', 'gerade', 'par']
  },
  levelAutoFixed: ['Corrigé par le moteur de route : {from} → {to} ({cause})', 'Corrected by the route engine: {from} → {to} ({cause})',
    'Von der Routenberechnung korrigiert: {from} → {to} ({cause})', 'Corregido por el motor de rutas: {from} → {to} ({cause})'
  ],
  // SOG-0916 (l'ergonome, 11/12) : le lanceur refuse la vérification (409 « busy ») : l'état durable de la ligne du niveau ({job} : le
  // nom de l'opération en cours, le seul nom d'un travail sur un écran — celui du cadre, frame/lib/busy.js opName, en attendant la table du
  // panneau « Travaux du lanceur » ; français seul, dette SOG-0680) ; sans opération lisible, sans nom
  levelAutoTaken: ['Route non vérifiée : le lanceur est pris — {job}.', 'Route not checked: the launcher is busy — {job}.',
    'Route nicht geprüft: der Launcher ist belegt — {job}.', 'Ruta no comprobada: el lanzador está ocupado — {job}.'
  ],
  levelAutoTaken0: ['Route non vérifiée : le lanceur est pris.', 'Route not checked: the launcher is busy.',
    'Route nicht geprüft: der Launcher ist belegt.', 'Ruta no comprobada: el lanzador está ocupado.'
  ],
  levelAutoFixCause: {
    noroute: ['pas de route valide à {fl}', 'no valid route at {fl}', 'keine gültige Route auf {fl}', 'sin ruta válida a {fl}'],
    violates: ['règle RAD enfreinte à {fl}', 'RAD rule broken at {fl}', 'RAD-Regel auf {fl} verletzt', 'regla RAD infringida a {fl}'],
    parity: ['parité lue sur la route magnétique', 'parity read on the magnetic track', 'Parität nach dem missweisenden Kurs',
      'paridad leída en la ruta magnética'
    ]
  },
  levelAutoUnchecked: ['{fl} (auto) · {t} — route non vérifiée ({why})', '{fl} (auto) · {t} — route not checked ({why})',
    '{fl} (auto) · {t} — Route nicht geprüft ({why})', '{fl} (auto) · {t} — ruta no comprobada ({why})'
  ],
  levelAutoCause: {
    nolauncher: ['pas de lanceur', 'no launcher', 'kein Launcher', 'sin lanzador'],
    busy: ['poste occupé', 'workstation busy', 'Rechner beschäftigt', 'puesto ocupado'],
    offline: ['lanceur injoignable', 'launcher unreachable', 'Launcher nicht erreichbar', 'lanzador inaccesible'],
    stopped: ['calcul arrêté', 'computation stopped', 'Berechnung abgebrochen', 'cálculo detenido'],
    failed: ['calcul en échec', 'computation failed', 'Berechnung fehlgeschlagen', 'cálculo fallido'],
    'no-rad': ['RAD non importé', 'RAD not imported', 'RAD nicht importiert', 'RAD no importado'],
    invalid: ['demande refusée', 'request refused', 'Anfrage abgelehnt', 'solicitud rechazada']
  },
  levelAutoSaid: ['auto · {t}', 'auto · {t}', 'auto · {t}', 'auto · {t}'], // une ligne sous le champ (le niveau est dans le champ)
};
