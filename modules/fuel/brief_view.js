// V3 fuel — le brief du vol à l'écran (SPEC § 9.9) : les textes [fr, en, de, es], le style (écran et impression) et le HTML du panneau. Ce
// fichier ne lit ni n'écrit rien : le modèle (brief.js) est donné fait, les phrases des autres écrans (masses, chargement, procédures,
// repères du devis) sont celles de leurs propres fichiers, reprises telles quelles par brief.js.
//
// API : TX ; CSS ; html(model, h) → le HTML du panneau (la barre, puis chaque partie du modèle, dans l'ordre de la maquette
//   modules/fuel/maquette/brief.html) ; h = { tt, esc, lang } (tt : la traduction du module).
//
// Règles : jamais la couleur seule (un rouge ou un orange porte son mot et son signe) ; chaque partie dit l'heure pour laquelle elle vaut ;
// le message brut d'un METAR ou d'un TAF est lisible (encre pleine, chasse fixe), jamais la petite ligne grise ; les sections longues sont
// repliées au téléphone et dépliées à l'impression.

import {
  fold
} from '../../frame/lib/fold.js'; // le pli commun de la suite (règle I66 : aucun <details> écrit ailleurs)

// la fine insécable avant « : » (typographie française, cadre du dépôt)
const NN = '\u202f';

export const TX = {
  title: ['Brief du vol', 'Flight brief', 'Flugbriefing', 'Briefing del vuelo'],
  open: ['Brief', 'Brief', 'Briefing', 'Brief'],
  // la ligne qui y mène à la fin de l'étape Résultat
  openLink: ['Voir le brief du vol', 'See the flight brief', 'Flugbriefing ansehen', 'Ver el brief del vuelo'],
  print: ['Imprimer', 'Print', 'Drucken', 'Imprimir'],
  copy: ['Copier', 'Copy', 'Kopieren', 'Copiar'], // le brief en texte (brief_text.js)
  copied: ['Brief copié.', 'Brief copied.', 'Flugbriefing kopiert.',
    'Briefing copiado.'
  ], // dans chaque langue, le mot du titre de la barre
  close: ['Fermer le brief', 'Close the brief', 'Briefing schließen', 'Cerrar el brief'],
  // ce que le brief ne lit pas : dit en tête, jamais passé sous silence (liste fermée)
  unread: [`Non lus pour ce vol${NN}: {l}. À vérifier ailleurs avant de partir.`, 'Not read for this flight: {l}. Check elsewhere before leaving.',
    'Für diesen Flug nicht gelesen: {l}. Vor dem Abflug anderswo prüfen.',
    'No leído para este vuelo: {l}. Verifíquelo en otro sitio antes de salir.'
  ],
  unreadNames: {
    notam: ['NOTAM', 'NOTAM', 'NOTAM', 'NOTAM'],
    sigmet: ['SIGMET', 'SIGMET', 'SIGMET', 'SIGMET'],
    trend: ['tendance des METAR', 'METAR trend', 'METAR-Trend', 'tendencia de los METAR'],
    rvr: ['RVR des METAR', 'METAR RVR', 'METAR-RVR', 'RVR de los METAR'],
    trendRvr: ['tendance et RVR des METAR', 'METAR trend and RVR', 'METAR-Trend und -RVR', 'tendencia y RVR de los METAR'],
    zones: ['activité réelle des zones', 'real activity of the zones', 'tatsächliche Aktivität der Zonen', 'actividad real de las zonas'],
    terrain: ['relief de la route', 'terrain along the route', 'Gelände der Route', 'relieve de la ruta'],
    terrainPart: ['relief d’une partie de la route', 'terrain along part of the route', 'Gelände eines Teils der Route',
      'relieve de una parte de la ruta'
    ]
  },
  // la tête
  noDate: ['départ maintenant', 'leaving now', 'Abflug jetzt', 'salida ahora'],
  blockOff: ['bloc {t}', 'off-block {t}', 'Off-Block {t}', 'bloques {t}'],
  arrives: ['arrivée {t}', 'arrival {t}', 'Ankunft {t}', 'llegada {t}'],
  levelOf: ['{fl}', '{fl}', '{fl}', '{fl}'],
  altnOf: ['dégagement {id}', 'alternate {id}', 'Ausweichflugplatz {id}', 'alternativo {id}'],
  // les points d'attention
  points: ['Points d’attention', 'Points of attention', 'Hinweise', 'Puntos de atención'],
  pointsNone: ['Rien à signaler dans ce que le brief lit.', 'Nothing to report in what the brief reads.',
    'Nichts zu melden in dem, was das Briefing liest.', 'Nada que señalar en lo que lee el brief.'
  ],
  lvRed: ['À corriger', 'To fix', 'Zu beheben', 'A corregir'],
  lvAmber: ['À surveiller', 'To watch', 'Beachten', 'A vigilar'],
  srcFuelCarried: ['Carburant · emport {kg}', 'Fuel · fuel carried {kg}', 'Kraftstoff · mitgeführt {kg}', 'Combustible · embarcado {kg}'],
  srcFuelQuote: ['Carburant · devis {kg}', 'Fuel · quote {kg}', 'Kraftstoff · Berechnung {kg}', 'Combustible · cálculo {kg}'],
  srcMasses: ['Masses · limites {s}', 'Masses · limits {s}', 'Massen · Grenzwerte {s}', 'Masas · límites {s}'],
  srcMassesNoSrc: ['Masses', 'Masses', 'Massen', 'Masas'],
  srcAltn: ['Dégagement {id}', 'Alternate {id}', 'Ausweichflugplatz {id}', 'Alternativo {id}'],
  srcRwy: ['{id} · piste {r} · {src}', '{id} · runway {r} · {src}', '{id} · Piste {r} · {src}', '{id} · pista {r} · {src}'],
  // l'arrivée ou le dégagement en IFR ou LIFR à son heure (la catégorie de la carte météo, plafond et visibilité en mots)
  ptCat: [`{id} {where}${NN}: {cat}{mode} (plafond {c}, visibilité {v}).`, '{id} {where}: {cat}{mode} (ceiling {c}, visibility {v}).',
    '{id} {where}: {cat}{mode} (Wolkenuntergrenze {c}, Sicht {v}).', '{id} {where}: {cat}{mode} (techo {c}, visibilidad {v}).'
  ],
  whereArr: ['à l’arrivée', 'at arrival', 'bei der Ankunft', 'a la llegada'],
  whereAlt: ['au dégagement', 'at the alternate', 'am Ausweichflugplatz', 'en el alternativo'],
  whereDep: ['au départ', 'at departure', 'beim Abflug', 'a la salida'],
  modeBecmg: [' à venir', ' expected', ' erwartet', ' previsto'],
  // la RVR et la tendance du METAR en clair, sous le METAR brut (brief_trend.js) ; « visibilité » et « plafond » : les mots du point de catégorie
  trRvr: [`RVR piste {r}${NN}: {v}`, 'RVR runway {r}: {v}', 'RVR Piste {r}: {v}', 'RVR pista {r}: {v}'],
  trRange: ['de {a} à {b}', '{a} to {b}', '{a} bis {b}', 'de {a} a {b}'],
  trLess: ['moins de {v}', 'less than {v}', 'weniger als {v}', 'menos de {v}'],
  trMore: ['plus de {v}', 'more than {v}', 'mehr als {v}', 'más de {v}'],
  trUp: ['en hausse', 'increasing', 'zunehmend', 'en aumento'],
  trDown: ['en baisse', 'decreasing', 'abnehmend', 'en disminución'],
  trSame: ['sans changement', 'no change', 'gleichbleibend', 'sin cambios'],
  trTrend: [`Tendance${NN}: {t}`, 'Trend: {t}', 'Trend: {t}', 'Tendencia: {t}'],
  trBecmg: ['devenant', 'becoming', 'Änderung', 'cambiando'],
  trFromTo: ['de {a} à {b} Z', '{a} to {b} Z', '{a} bis {b} Z', 'de {a} a {b} Z'],
  trFrom: ['à partir de {a} Z', 'from {a} Z', 'ab {a} Z', 'desde las {a} Z'],
  trUntil: ['jusqu’à {b} Z', 'until {b} Z', 'bis {b} Z', 'hasta las {b} Z'],
  trAt: ['à {a} Z', 'at {a} Z', 'um {a} Z', 'a las {a} Z'],
  trRest: [`non lu${NN}: {raw}`, 'not read: {raw}', 'nicht gelesen: {raw}', 'no leído: {raw}'],
  trVis: ['visibilité {v}', 'visibility {v}', 'Sicht {v}', 'visibilidad {v}'],
  trCeil: ['plafond {c}', 'ceiling {c}', 'Wolkenuntergrenze {c}', 'techo {c}'],
  modeTempo: [' par moments', ' at times', ' zeitweise', ' por momentos'],
  // la probabilité du groupe PROB, en chiffre (la fine insécable avant « % » en français)
  modeProb: [` probabilité {n}${NN}%`, ' probability {n}%', ' Wahrscheinlichkeit {n} %', ' probabilidad {n} %'],
  modeProbNone: [' probabilité non donnée', ' probability not given', ' Wahrscheinlichkeit nicht angegeben', ' probabilidad no indicada'],
  ceilFt: ['{n} ft', '{n} ft', '{n} ft', '{n} ft'],
  ceilNone: ['aucun', 'none', 'keine', 'ninguno'],
  visKm: ['{v} km', '{v} km', '{v} km', '{v} km'],
  visFar: ['≥ 10 km', '≥ 10 km', '≥ 10 km', '≥ 10 km'],
  visNone: ['inconnue', 'unknown', 'unbekannt', 'desconocida'],
  // le vent sur la piste choisie, au-delà des seuils de la carte des procédures (ses raisons, ses mots)
  ptRwy: [`{id} piste {r}${NN}: {why}.`, '{id} runway {r}: {why}.', '{id} Piste {r}: {why}.', '{id} pista {r}: {why}.'],
  // la météo plus ancienne que sa validité
  ptOldMetar: [`{id}${NN}: METAR de {t}, plus ancien que sa validité (une heure).`, '{id}: METAR of {t}, older than its validity (one hour).',
    '{id}: METAR von {t}, älter als seine Gültigkeit (eine Stunde).', '{id}: METAR de las {t}, más antiguo que su validez (una hora).'
  ],
  ptOldTaf: [`{id}${NN}: TAF valable depuis {t}, plus ancien que sa validité (7 h).`, '{id}: TAF valid since {t}, older than its validity (7 h).',
    '{id}: TAF gültig seit {t}, älter als seine Gültigkeit (7 h).', '{id}: TAF válido desde las {t}, más antiguo que su validez (7 h).'
  ],
  ptNoWx: ['Météo non lue.', 'Weather not read.', 'Wetter nicht gelesen.', 'Meteorología no leída.'],
  // carburant
  fuel: ['Carburant', 'Fuel', 'Kraftstoff', 'Combustible'],
  quote: ['Devis', 'Quote', 'Berechnung', 'Cálculo'],
  carried: ['Emport', 'Fuel carried', 'Mitgeführt', 'Embarcado'],
  // masses
  mass: ['Masses', 'Masses', 'Massen', 'Masas'],
  // météo
  wx: ['Météo', 'Weather', 'Wetter', 'Meteorología'],
  wxRead: ['lue à {t}', 'read at {t}', 'gelesen um {t}', 'leída a las {t}'],
  roleDep: ['départ', 'departure', 'Abflug', 'salida'],
  roleArr: ['arrivée', 'arrival', 'Ankunft', 'llegada'],
  roleAlt: ['dégagement', 'alternate', 'Ausweichflugplatz', 'alternativo'],
  rwyWind: [`Piste {r}${NN}: {t}`, 'Runway {r}: {t}', 'Piste {r}: {t}', 'Pista {r}: {t}'],
  wxNoData: ['ni METAR ni TAF lu', 'neither METAR nor TAF read', 'weder METAR noch TAF gelesen', 'ni METAR ni TAF leídos'],
  metar: ['METAR {t}', 'METAR {t}', 'METAR {t}', 'METAR {t}'],
  tafValid: [`TAF valable de {a} à {b}`, 'TAF valid {a} to {b}', 'TAF gültig {a} bis {b}', 'TAF válido de {a} a {b}'],
  enroute: ['En route', 'En route', 'Unterwegs', 'En ruta'],
  meanWind: ['vent moyen {d}° / {kt} kt, {c}', 'mean wind {d}° / {kt} kt, {c}', 'mittlerer Wind {d}° / {kt} kt, {c}',
    'viento medio {d}° / {kt} kt, {c}'
  ],
  isaOne: ['ISA {a} °C', 'ISA {a} °C', 'ISA {a} °C', 'ISA {a} °C'],
  windRun: ['calcul de {t}', 'run of {t}', 'Lauf von {t}', 'pasada de {t}'],
  passing: ['à l’heure de passage {a} → {b}', 'at the hour of passage {a} → {b}', 'zur Durchflugzeit {a} → {b}',
    'a la hora de paso {a} → {b}'
  ],
  windUnknown: ['vent inconnu', 'wind unknown', 'Wind unbekannt', 'viento desconocido'],
  // route
  route: ['Route', 'Route', 'Route', 'Ruta'],
  dep: ['Départ', 'Departure', 'Abflug', 'Salida'],
  arr: ['Arrivée', 'Arrival', 'Ankunft', 'Llegada'],
  rwyOf: ['piste {r}', 'runway {r}', 'Piste {r}', 'pista {r}'],
  ils: ['ILS', 'ILS', 'ILS', 'ILS'],
  tocTod: ['TOC / TOD', 'TOC / TOD', 'TOC / TOD', 'TOC / TOD'],
  tocTodVal: ['{a} après le départ · {b} avant l’arrivée', '{a} after departure · {b} before arrival',
    '{a} nach dem Abflug · {b} vor der Ankunft',
    '{a} tras la salida · {b} antes de la llegada'
  ],
  // le relief de la route (R1 de PREFLIGHT_GAPS.md) : les mots de « Relief de la route (MORA … ft) » d'auto_limits.js
  terrain: ['Relief de la route', 'Terrain along the route', 'Gelände der Route', 'Relieve de la ruta'],
  moraVal: ['MORA {n} ft', 'MORA {n} ft', 'MORA {n} ft', 'MORA {n} ft'],
  moraMin: ['MORA ≥ {n} ft', 'MORA ≥ {n} ft', 'MORA ≥ {n} ft', 'MORA ≥ {n} ft'], // lue en partie : un minimum connu
  moraPart: ['lue en partie', 'read in part', 'teilweise gelesen',
    'leída en parte'
  ], // court : une moitié insécable doit tenir dans la cellule de 210 px à 1280
  moraNone: ['MORA non lue', 'MORA not read', 'MORA nicht gelesen', 'MORA no leída'],
  ptUnderTerrain: ['Niveau du vol sous la MORA de la route : {fl}, {m}.', 'Flight level below the route MORA: {fl}, {m}.',
    'Flugfläche unter der MORA der Route: {fl}, {m}.', 'Nivel de vuelo por debajo de la MORA de la ruta: {fl}, {m}.'
  ],
  ptOxygen: ['Croisière au {fl}\u202f: oxygène à prévoir si la cabine n’est pas pressurisée.',
    'Cruise at {fl}: plan for oxygen if the cabin is not pressurised.',
    'Reiseflug auf {fl}: Sauerstoff einplanen, falls keine Druckkabine vorhanden ist.',
    'Crucero a {fl}: prever oxígeno si la cabina no está presurizada.'
  ],
  srcSheet: ['Fiche de l’aéronef', 'Aircraft sheet', 'Datenblatt des Luftfahrzeugs', 'Ficha de la aeronave'],
  srcMora: ['Carte : cases MORA', 'Map: MORA cells', 'Karte: MORA-Felder', 'Mapa: casillas MORA'],
  noProc: ['aucune procédure choisie', 'no procedure chosen', 'keine Verfahren gewählt', 'ningún procedimiento elegido'],
  // heures
  hours: ['Heures', 'Times', 'Zeiten', 'Horas'],
  utc: ['UTC', 'UTC', 'UTC', 'UTC'],
  hBlock: ['Départ du bloc', 'Off-block', 'Off-Block', 'Salida de bloques'],
  hTakeoff: ['Décollage', 'Take-off', 'Start', 'Despegue'],
  hLanding: ['Atterrissage', 'Landing', 'Landung', 'Aterrizaje'],
  // l'autonomie (endurance.js) : la durée, puis l'heure jusqu'à laquelle le carburant tient
  hEndurance: ['Autonomie', 'Endurance', 'Höchstflugdauer',
    'Autonomía'
  ], // les mots de la case 19 E/ du plan de vol, dans chaque langue (l'ergonome, 29/12)
  hUntil: ['{d} · jusqu’à {t}', '{d} · until {t}', '{d} · bis {t}', '{d} · hasta las {t}'],
  // le jour et la nuit (daylight.js) : le soleil à un terrain, puis le vol
  sunAt: ['Soleil à {id}', 'Sun at {id}', 'Sonne in {id}', 'Sol en {id}'],
  sunDawn: ['aube {t}', 'dawn {t}', 'Dämmerung {t}', 'alba {t}'],
  sunRise: ['lever {t}', 'sunrise {t}', 'Aufgang {t}', 'salida {t}'],
  sunSet: ['coucher {t}', 'sunset {t}', 'Untergang {t}', 'puesta {t}'],
  sunDusk: ['nuit {t}', 'night {t}', 'Nacht {t}', 'noche {t}'],
  sunNever: ['le soleil ne se lève pas', 'the sun does not rise', 'die Sonne geht nicht auf', 'el sol no sale'],
  sunAlways: ['le soleil ne se couche pas', 'the sun does not set', 'die Sonne geht nicht unter', 'el sol no se pone'],
  nightNone: ['pas de nuit', 'no night', 'keine Nacht', 'sin noche'],
  nightAll: ['nuit toute la journée', 'night all day', 'den ganzen Tag Nacht', 'noche todo el día'],
  dayNight: ['Jour et nuit du vol', 'Day and night of the flight', 'Tag und Nacht des Flugs', 'Día y noche del vuelo'],
  allDay: ['de jour', 'by day', 'bei Tag', 'de día'],
  allNight: ['de nuit', 'by night', 'bei Nacht', 'de noche'],
  toNight: ['la nuit tombe à {t}', 'night falls at {t}', 'die Nacht beginnt um {t}', 'anochece a las {t}'],
  toDay: ['le jour se lève à {t}', 'day breaks at {t}', 'der Tag beginnt um {t}', 'amanece a las {t}'],
  nightTime: ['{d} de nuit', '{d} by night', '{d} bei Nacht', '{d} de noche'],
  // plan de navigation
  nav: ['Plan de navigation', 'Navigation log', 'Navigationsplan', 'Plan de navegación'],
  navLines: ['{n} lignes', '{n} lines', '{n} Zeilen', '{n} líneas'],
  navSee: ['Voir les {n} lignes', 'Show the {n} lines', 'Die {n} Zeilen zeigen', 'Ver las {n} líneas'],
  navCols: [
    ['Point', 'Point', 'Punkt', 'Punto'],
    ['Rm', 'MC', 'MK', 'Rm'],
    ['NM', 'NM', 'NM', 'NM'],
    ['Heure', 'Time', 'Zeit', 'Hora'],
    ['Carb.', 'Fuel', 'Kraftst.', 'Comb.'],
    ['À bord', 'On board', 'An Bord', 'A bordo'],
    ['MORA ft', 'MORA ft', 'MORA ft',
      'MORA ft'
    ] // l'altitude minimale du tronçon (R1) : la plus haute case traversée, « ≥ » lue en partie
  ],
  // cartes et aides
  charts: ['Cartes et aides', 'Charts and aids', 'Karten und Hilfen', 'Cartas y ayudas'],
  chartKinds: {
    SID: ['SID', 'SID', 'SID', 'SID'],
    STAR: ['STAR', 'STAR', 'STAR', 'STAR'],
    APP: ['Approche', 'Approach', 'Anflug', 'Aproximación'],
    RWY: ['Piste', 'Runway', 'Piste', 'Pista'],
    ALL: ['Toutes les cartes', 'All the charts', 'Alle Karten', 'Todas las cartas']
  },
  aids: [`Aides sur la route${NN}: {l}`, 'Aids on the route: {l}', 'Hilfen auf der Route: {l}', 'Ayudas en la ruta: {l}'],
  noCharts: ['Aucune carte à ouvrir : celles de la carte des procédures apparaissent quand elles sont lues.',
    'No chart to open: those of the procedure card appear once read.',
    'Keine Karte zum Öffnen: die der Verfahrenskarte erscheinen, sobald sie gelesen sind.',
    'Ninguna carta que abrir: las de la tarjeta de procedimientos aparecen al leerlas.'
  ],
  // le pied
  foot: [`Brief établi à {t} par Carburant. Ce n’est pas un dossier météo officiel. Chaque partie dit l’heure pour laquelle elle vaut${NN}; ce qui n’est pas lu est dit en tête.`,
    'Brief made at {t} by Fuel. It is not an official weather briefing. Each part says the hour it is valid for; what is not read is said at the top.',
    'Briefing erstellt um {t} von Kraftstoff. Es ist keine amtliche Wetterberatung. Jeder Teil nennt die Zeit, für die er gilt; was nicht gelesen wird, steht oben.',
    'Brief hecho a las {t} por Combustible. No es un informe meteorológico oficial. Cada parte dice la hora para la que vale; lo que no se lee se dice arriba.'
  ]
};

/** Le style du panneau (jetons du cadre : --sog-*). Le panneau est posé sur le Plan, pleine hauteur ; à l'impression il est la seule chose
 *  imprimée : même mécanisme que la feuille du compte rendu (modules/report) — tout ce qui ne le contient pas disparaît, ses ancêtres sont
 *  libérés de toute hauteur et de tout défilement, noir sur blanc, deux colonnes pour les parties courtes, aucune hauteur fixe (A4 portrait). */
export const CSS = `
[data-module="fuel"] .fu-brief{background:var(--sog-bg,var(--sog-surface));padding:0 0 16px;margin:0;border:0;border-radius:0}
[data-module="fuel"] .fu-brief[hidden]{display:none}
[data-module="fuel"] .fu-brief textarea[data-brcopybox]{display:block;width:100%;box-sizing:border-box;margin:6px 0;font:inherit;font-size:var(--sog-size-s);resize:none} /* le brief en texte, montré quand la copie est refusée */
[data-module="fuel"] .fu-brief textarea[data-brcopybox][hidden]{display:none}
/* ouvert, le brief prend la place du Plan dans la colonne du module : le Plan garde sa largeur (ses dessins se mesurent) mais n'a plus de hauteur ni de focus */
[data-module="fuel"]:has(> .fu-brief:not([hidden])) > :not(.fu-brief):not(style){visibility:hidden;height:0;overflow:hidden;margin:0;padding:0;border:0}
[data-module="fuel"] .fu-brbar{position:sticky;top:0;z-index:2;display:flex;align-items:center;justify-content:space-between;gap:8px;padding:8px 12px;background:var(--sog-surface);border-bottom:1px solid var(--sog-border)}
[data-module="fuel"] .fu-brbar b{font-size:var(--sog-size-l,17px)}
[data-module="fuel"] .fu-brbar .f-row{gap:6px;flex-wrap:nowrap}
[data-module="fuel"] .fu-brpage{max-width:760px;margin:0 auto}
[data-module="fuel"] .fu-brhead{margin:10px 12px 0}
[data-module="fuel"] .fu-brhead h2{font-size:var(--sog-size-xl,20px);margin:0}
[data-module="fuel"] .fu-brhead p{margin:2px 0 0;color:var(--sog-muted);font-size:var(--sog-size-s)}
/* ce que le brief ne lit pas : le style des avertissements du cadre, en tête */
[data-module="fuel"] .fu-brlater{margin:6px 12px 0;font-size:var(--sog-size-s);color:var(--sog-fg)}
[data-module="fuel"] .fu-brunread{margin:8px 12px 0;border-left:3px solid var(--sog-warn);background:color-mix(in srgb,var(--sog-warn) 10%,var(--sog-surface));color:var(--sog-fg);padding:6px 10px;font-size:var(--sog-size-s)}
[data-module="fuel"] .fu-brsec{margin:10px 12px 0;padding:10px 12px;background:var(--sog-surface);border:1px solid var(--sog-border)}
[data-module="fuel"] .fu-brsec h3{margin:0 0 6px;font-size:var(--sog-size-xs);letter-spacing:.06em;text-transform:uppercase;color:var(--sog-muted);font-weight:600;display:flex;justify-content:space-between;gap:8px}
[data-module="fuel"] .fu-brsec h3 span{text-transform:none;letter-spacing:0;font-weight:400}
[data-module="fuel"] .fu-brpts{margin:0;padding:0;list-style:none}
[data-module="fuel"] .fu-brpts li{padding:4px 0 4px 0;border-top:1px solid var(--sog-border)}
[data-module="fuel"] .fu-brpts li:first-child{border-top:0}
[data-module="fuel"] .fu-brlv{display:inline-block;margin-right:6px;padding:0 6px;font-size:var(--sog-size-xs);font-weight:700;border:1px solid currentColor}
[data-module="fuel"] .fu-brpts li[data-level="red"] .fu-brlv{color:var(--sog-err)}
[data-module="fuel"] .fu-brpts li[data-level="amber"] .fu-brlv{color:var(--sog-warn)}
[data-module="fuel"] .fu-brsrc{display:block;color:var(--sog-muted);font-size:var(--sog-size-xs)}
[data-module="fuel"] .fu-brnone{margin:0}
[data-module="fuel"] .fu-brtab{width:100%;border-collapse:collapse;font-size:var(--sog-size-s)}
[data-module="fuel"] .fu-brtab td,[data-module="fuel"] .fu-brtab th{padding:3px 0;text-align:left;vertical-align:top;font-weight:400}
[data-module="fuel"] .fu-brtab .n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
[data-module="fuel"] .fu-brtab tr.tot td{border-top:1px solid var(--sog-border);font-weight:700}
[data-module="fuel"] .fu-brtab tr[data-bad] td{color:var(--sog-err);font-weight:700}
[data-module="fuel"] .fu-brtab small{color:var(--sog-muted)}
[data-module="fuel"] .fu-brkv{display:grid;grid-template-columns:auto 1fr;gap:2px 12px;margin:6px 0 0;font-size:var(--sog-size-s)}
[data-module="fuel"] .fu-brkv dt{color:var(--sog-muted)}
[data-module="fuel"] .fu-brkv dd{margin:0}
[data-module="fuel"] .fu-brrep{grid-template-columns:1fr auto} /* les repères : la quantité garde sa cellule, à droite comme celles du tableau */
[data-module="fuel"] .fu-brrep dd{text-align:right;white-space:nowrap;align-self:start}
[data-module="fuel"] .fu-brrep dd.fu-brwhy{grid-column:1/-1;text-align:left;white-space:normal;color:var(--sog-muted);margin-top:-2px} /* la raison SOUS le libellé, sur la largeur, dans le gris des précisions : une ligne au lieu de trois dans une cellule étroite */
[data-module="fuel"] .fu-brkv dt.fu-brhalfk,[data-module="fuel"] .fu-brhalves{grid-column:1/-1} /* le libellé puis la valeur SOUS lui, sur toute la largeur : à côté du libellé, la cellule d'une carte étroite (deux colonnes à 1280) est plus étroite qu'une moitié, qui serait coupée */
[data-module="fuel"] .fu-brhalves{overflow:hidden} /* une valeur en moitiés insécables : sur une ligne ou sur deux, le point médian seulement ENTRE deux moitiés d'une même ligne */
[data-module="fuel"] .fu-brhalves>span{display:flex;flex-wrap:wrap;margin-left:-1em}
[data-module="fuel"] .fu-brhalves>span>span{white-space:nowrap;padding-left:1em;position:relative}
[data-module="fuel"] .fu-brhalves>span>span::before{content:'·';position:absolute;left:.35em} /* celui de la première moitié d'une ligne tombe hors du cadre, coupé */
[data-module="fuel"] .fu-brwx{padding:6px 0;border-top:1px solid var(--sog-border)}
[data-module="fuel"] .fu-brwx:first-of-type{border-top:0}
[data-module="fuel"] .fu-brwx>div{margin:2px 0}
/* le message brut : encre pleine et chasse fixe du cadre, une ligne par message (METAR, TAF) ; il passe à la ligne, jamais coupé */
[data-module="fuel"] .fu-brraw{display:block;margin:2px 0;color:var(--sog-fg);font-family:var(--sog-font-mono);font-size:var(--sog-size-s);overflow-wrap:anywhere;white-space:pre-wrap}
[data-module="fuel"] .fu-brraw b{font-family:inherit;font-weight:700}
[data-module="fuel"] .fu-brsay{display:block;color:var(--sog-muted);font-size:var(--sog-size-s)}
[data-module="fuel"] .fu-brnav{font-size:var(--sog-size-xs)}
[data-module="fuel"] .fu-brnav th{color:var(--sog-muted);border-bottom:1px solid var(--sog-border)}
[data-module="fuel"] .fu-brscroll{overflow-x:auto}
[data-module="fuel"] .fu-brsec details>summary{cursor:pointer;color:var(--sog-accent);min-height:var(--sog-touch,44px);display:flex;align-items:center}
[data-module="fuel"] .fu-brlinks a{display:inline-block;margin:0 12px 4px 0;color:var(--sog-accent)}
[data-module="fuel"] .fu-brfoot{margin:10px 12px 0;color:var(--sog-muted);font-size:var(--sog-size-xs)}
@media (min-width:600px){
  [data-module="fuel"] .fu-brpage{display:grid;grid-template-columns:1fr 1fr;gap:0 12px;align-items:start}
  [data-module="fuel"] .fu-brpage>.fu-brhead,[data-module="fuel"] .fu-brpage>.fu-brunread,[data-module="fuel"] .fu-brpage>.fu-brlater,[data-module="fuel"] .fu-brpage>.fu-brwide,[data-module="fuel"] .fu-brpage>.fu-brfoot{grid-column:1 / -1}
  [data-module="fuel"] .fu-brpage>.fu-brsec{margin-left:12px;margin-right:0}
  [data-module="fuel"] .fu-brpage>.fu-brsec:nth-child(odd):not(.fu-brwide){margin-right:0}
}
/* l'impression : le brief seul (la règle de la feuille du compte rendu), noir sur blanc, tout déplié, deux colonnes pour les parties courtes */
@media print{
  @page{size:A4 portrait;margin:12mm}
  body:has(.fu-brief:not([hidden])) *:not(:has(.fu-brief)):not(.fu-brief):not(.fu-brief *){display:none!important}
  html:has(.fu-brief:not([hidden])),html body:has(.fu-brief:not([hidden])),html body:has(.fu-brief:not([hidden])) :has(.fu-brief:not([hidden])){display:block!important;position:static!important;
    width:auto!important;height:auto!important;min-height:0!important;max-height:none!important;overflow:visible!important;margin:0!important;padding:0!important;
    border:0!important;box-shadow:none!important;transform:none!important;filter:none!important;background:#fff!important;container-type:normal!important}
  html body [data-module="fuel"] .fu-brief{display:block!important;overflow:visible!important;height:auto!important;line-height:1.3}
  html body [data-module="fuel"] .fu-brief,html body [data-module="fuel"] .fu-brief *{color:#000!important;background:#fff!important;border-color:#000!important;
    text-shadow:none!important;box-shadow:none!important;filter:none!important;opacity:1!important}
  [data-module="fuel"] .fu-brbar,[data-module="fuel"] .fu-brief textarea,[data-module="fuel"] .fu-brief button,[data-module="fuel"] .fu-brsec summary{display:none!important}
  [data-module="fuel"] .fu-brpage{display:grid!important;grid-template-columns:1fr 1fr;gap:0 10pt;max-width:none}
  [data-module="fuel"] .fu-brpage>.fu-brhead,[data-module="fuel"] .fu-brpage>.fu-brunread,[data-module="fuel"] .fu-brpage>.fu-brlater,[data-module="fuel"] .fu-brpage>.fu-brwide,[data-module="fuel"] .fu-brpage>.fu-brfoot{grid-column:1 / -1}
  [data-module="fuel"] .fu-brsec{margin:6pt 0 0!important;break-inside:avoid;padding:4pt 6pt}
  [data-module="fuel"] .fu-brhead,[data-module="fuel"] .fu-brunread,[data-module="fuel"] .fu-brlater,[data-module="fuel"] .fu-brfoot{margin-left:0!important;margin-right:0!important}
  [data-module="fuel"] .fu-brsec h3{break-after:avoid}
  [data-module="fuel"] .fu-brsec details>:not(summary){display:block!important} /* un pli resté fermé s'imprime ouvert quand même */
  [data-module="fuel"] .fu-brsec table{display:table!important}
  [data-module="fuel"] .fu-brlv{border:1pt solid #000}
}
`;

/** Une ligne de tableau « libellé (note) · valeur » ; bad : la ligne en rouge (le mot est dans la phrase, jamais la couleur seule). */
const row = (h, r) => `<tr${r.bad ? ' data-bad' : ''}${r.k ? ` data-brrow="${h.esc(r.k)}"` : ''}><td>${h.esc(r.label)}${r.note ? ` <small>${h.esc(r.note)}</small>` : ''}</td><td class="n">${h.esc(r.value ?? '')}</td></tr>`;

/** Une paire libellé / valeur de la liste « kv ». */
const kv = (h, k, v) => v ? `<dt>${h.esc(k)}</dt><dd>${h.esc(v)}</dd>` : '';

const section = (h, key, title, side, body, wide) => `<section class="fu-brsec${wide ? ' fu-brwide' : ''}" data-brpart="${key}"><h3><span style="font-weight:600;text-transform:uppercase;letter-spacing:.06em">${h.esc(title)}</span>${side ? `<span>${h.esc(side)}</span>` : ''}</h3>${body}</section>`;

/** Le panneau entier d'après le modèle de buildBrief (brief.js) ; voir l'en-tête. */
export function html(m, h) {
  const {
    tt,
    esc
  } = h,
  out = [];
  out.push(`<div class="fu-brbar"><b>${esc(tt(TX.title))}</b><span class="f-row"><button type="button" data-do="brcopy">${esc(tt(TX.copy))}</button><button type="button" data-do="brprint">${esc(tt(TX.print))}</button><button type="button" data-do="brclose" aria-label="${esc(tt(TX.close))}" title="${esc(tt(TX.close))}">✕</button></span></div><textarea data-brcopybox readonly hidden rows="8" aria-label="${esc(tt(TX.title))}"></textarea><div class="fu-brpage">`);
  const hd = m.head;
  out.push(`<div class="fu-brhead" data-brpart="head"><h2>${esc(hd.title)}</h2><p>${esc(hd.line)}</p></div>`);
  out.push(`<div class="fu-brunread" data-brpart="unread">${esc(m.unread.text)}</div>`);
  // ce qui se lira plus tard (SIGMET d'un vol trop loin) : encre ordinaire, ni manque ni avertissement
  if (m.unread.later) out.push(`<p class="fu-brlater" data-brpart="later">${esc(m.unread.later)}</p>`);
  out.push(section(h, 'points', tt(TX.points), '', m.points.length ? `<ul class="fu-brpts">${m.points.map(p => `<li data-level="${p.level}"><span class="fu-brlv">${esc(tt(p.level === 'red' ? TX.lvRed : TX.lvAmber))}</span>${esc(p.text)}<span class="fu-brsrc">${esc(p.source)}</span></li>`).join('')}</ul>` : `<p class="fu-brnone" data-brnone>${esc(tt(TX.pointsNone))}</p>`, true));
  if (m.fuel) {
    const f = m.fuel;
    out.push(section(h, 'fuel', tt(TX.fuel), f.unit, `<table class="fu-brtab">${f.rows.map(r => row(h, r)).join('')}<tr class="tot"><td>${esc(f.total.label)}${f.total.note ? ` <small>${esc(f.total.note)}</small>` : ''}</td><td class="n">${esc(f.total.value)}</td></tr>${row(h, f.carried)}</table>${f.carried.say ? `<span class="fu-brsay" data-brcarried>${esc(f.carried.say)}</span>` : ''}<dl class="fu-brkv fu-brrep">${f.reperes.map(r => `<dt data-brrep="${esc(r.k)}">${esc(r.label)}</dt><dd>${esc(r.value)}</dd>${r.why ? `<dd class="fu-brwhy">${esc(r.why)}</dd>` : ''}`).join('')}</dl>`));
  }
  if (m.mass) {
    const ms = m.mass;
    out.push(section(h, 'mass', tt(TX.mass), ms.side, ms.absent ? `<p class="fu-brsay" data-brmassabsent>${esc(ms.absent)}</p>` : `<table class="fu-brtab">${ms.rows.map(r => row(h, r)).join('')}</table>${ms.notes.map(n => `<span class="fu-brsay">${esc(n)}</span>`).join('')}`));
  }
  const wx = m.wx;
  out.push(section(h, 'wx', tt(TX.wx), wx.side, (wx.none ? `<p class="fu-brsay" data-brwxnone>${esc(wx.none)}</p>` : '') + wx.stations.map(s => `<div class="fu-brwx" data-brwx="${esc(s.id)}"><div><b>${esc(s.id)}</b> ${esc(s.role)}${s.cat ? ` · <span class="f-badge" data-kind="${esc(s.kind)}">${esc(s.cat)}</span>` : ''}${s.forText ? ` · ${esc(s.forText)}` : ''}</div>${s.lines.map(l => `<span class="fu-brraw" data-brraw="${esc(l.k)}"><b>${esc(l.label)}</b> ${esc(l.raw)}</span>`).join('')}${(s.says || []).map(l => `<span class="fu-brsay" data-brtrend>${esc(l)}</span>`).join('')}${s.say ? `<span class="fu-brsay">${esc(s.say)}</span>` : ''}</div>`).join('') + (wx.enroute ?
    `<div class="fu-brwx" data-brwx="enroute"><div><b>${esc(tt(TX.enroute))}</b> ${esc(wx.enroute.head)}</div>${wx.enroute.lines.map(l => `<span class="fu-brsay">${esc(l)}</span>`).join('')}</div>` : ''), true));
  const rt = m.route;
  out.push(section(h, 'route', tt(TX.route), rt.side, `<p style="margin:0"><code>${esc(rt.text)}</code></p><dl class="fu-brkv">${rt.rows.map(r => r.html ? `<dt>${esc(r.k)}</dt><dd>${r.html}</dd>` : r.halves ? `<dt class="fu-brhalfk">${esc(r.k)}</dt><dd class="fu-brhalves"><span>${r.halves.map(x => `<span>${esc(x)}</span>`).join(' ')}</span></dd>` : kv(h, r.k, r.v)).join('')}</dl>`));
  if (m.hours) out.push(section(h, 'hours', tt(TX.hours), tt(TX.utc), `<dl class="fu-brkv">${m.hours.rows.map(r => r.halves ? `<dt class="fu-brhalfk">${esc(r.k)}</dt><dd class="fu-brhalves"><span>${r.halves.map(x => `<span>${esc(x)}</span>`).join(' ')}</span></dd>` : kv(h, r.k, r.v)).join('')}</dl>`));
  if (m.nav) {
    const n = m.nav;
    out.push(section(h, 'nav', tt(TX.nav), tt(TX.navLines, {
      n: n.rows.length
    }), fold({
      attrs: {
        'data-brnav': true
      },
      title: tt(TX.navSee, {
        n: n.rows.length
      }),
      body: `<div class="fu-brscroll"><table class="fu-brtab fu-brnav"><tr>${TX.navCols.map((c, i) => `<th${i ? ' class="n"' : ''}>${esc(tt(c))}</th>`).join('')}</tr>${n.rows.map(r => `<tr><td>${esc(r.to)}</td>${r.cells.map(c => `<td class="n">${esc(c)}</td>`).join('')}</tr>`).join('')}</table></div>`
    }), true));
  }
  const ch = m.charts;
  out.push(section(h, 'charts', tt(TX.charts), '', `${ch.links.length ? `<div class="fu-brlinks">${ch.links.map(l => `<a href="${esc(l.url)}" target="_blank" rel="noopener noreferrer">${esc(l.label)}</a>`).join('')}</div>` : `<span class="fu-brsay">${esc(tt(TX.noCharts))}</span>`}${ch.aids ? `<span class="fu-brsay" data-braids>${esc(ch.aids)}</span>` : ''}`, true));
  out.push(`<p class="fu-brfoot" data-brpart="foot">${esc(m.foot)}</p></div>`);
  return out.join('');
}
