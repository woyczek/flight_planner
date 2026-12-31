// V3 fuel — SOG-1005, the route helper of the route field: its texts [fr, en, de, es], in the form of the rows of route_texts.js.
// Rows only: the language is chosen by ctx.t, the caller's. Departure, arrival, towns and places without a code are not here:
// the departure and the arrival have their own fields, and the plain reading of the route is the module's already.
export const TEXTS = {
  // titles of the list
  hAfter: ['Après {p}, les plus proches d’abord', 'After {p}, nearest first', 'Nach {p}, die nächsten zuerst',
    'Después de {p}, los más cercanos primero'
  ],
  hNext: ['La suite de la route', 'Next in the route', 'Weiter auf der Route', 'Continuación de la ruta'],
  hSpeed: ['Vitesse', 'Speed', 'Geschwindigkeit', 'Velocidad'],
  hLevel: ['Niveau', 'Level', 'Flugfläche', 'Nivel'],
  hGroup: ['Vitesse et niveau', 'Speed and level', 'Geschwindigkeit und Flugfläche', 'Velocidad y nivel'],
  hRadial: ['Depuis {b} : la radiale, puis la distance', 'From {b}: radial, then distance', 'Ab {b}: erst Radial, dann Entfernung',
    'Desde {b}: radial y luego distancia'
  ],
  hDist: ['Depuis {b} : la distance', 'From {b}: distance', 'Ab {b}: Entfernung', 'Desde {b}: distancia'],
  hExits: ['Sorties de {w} depuis {p}', 'Exits of {w} from {p}', 'Ausstiege der {w} ab {p}', 'Salidas de {w} desde {p}'],
  hByName: ['Recherche par nom', 'Search by name', 'Suche nach Namen', 'Búsqueda por nombre'],
  // lines that say, and are not taken
  speedFirst: ['La vitesse d’abord : N0120, K0220 ou M078', 'Speed first: N0120, K0220 or M078',
    'Zuerst die Geschwindigkeit: N0120, K0220 oder M078',
    'Primero la velocidad: N0120, K0220 o M078'
  ],
  radialRange: ['La radiale s’écrit de 000 à 360', 'A radial runs from 000 to 360', 'Ein Radial geht von 000 bis 360',
    'El radial va de 000 a 360'
  ],
  twoLetters: ['Tapez au moins deux lettres du nom.', 'Type at least two letters of the name.',
    'Mindestens zwei Buchstaben des Namens eingeben.',
    'Escriba al menos dos letras del nombre.'
  ],
  noPlace: ['Aucun lieu de ce nom dans la base.', 'No place of that name in the database.', 'Kein Ort dieses Namens in der Datenbank.',
    'No hay ningún lugar con ese nombre en la base.'
  ],
  // to remove when SOG-1004 reads a group after a radial point
  radialSlash: ['Sur un point par radiale, la lecture ne comprend pas encore « / » : écrivez-le sur un point nommé.',
    'On a radial point, “/” is not read yet: write it on a named point.',
    'An einem Radialpunkt wird „/“ noch nicht gelesen: an einem benannten Punkt schreiben.',
    'En un punto por radial, «/» aún no se lee: escríbalo en un punto con nombre.'
  ],
  // actions
  aIfrGroup: ['IFR + vitesse et niveau', 'IFR + speed and level', 'IFR + Geschwindigkeit und Flugfläche', 'IFR + velocidad y nivel'],
  aIfrFrom: ['aux instruments à partir de {p}', 'instrument rules from {p}', 'Instrumentenflug ab {p}', 'instrumental a partir de {p}'],
  aIfrOnly: ['IFR seul', 'IFR only', 'Nur IFR', 'Solo IFR'],
  aIfrRest: ['la suite aux instruments', 'instrument rules from here', 'ab hier Instrumentenflug', 'instrumental desde aquí'],
  aVfrRest: ['la suite à vue', 'visual rules from here', 'ab hier Sichtflug', 'visual desde aquí'],
  aLevelHere: ['/ vitesse et niveau', '/ speed and level', '/ Geschwindigkeit und Flugfläche', '/ velocidad y nivel'],
  aChangeAt: ['changer à {p}', 'change at {p}', 'Wechsel bei {p}', 'cambiar en {p}'],
  aDct: ['en direct vers le point suivant', 'direct to the next point', 'direkt zum nächsten Punkt', 'directo al punto siguiente'],
  aHead: ['Vitesse et niveau', 'Speed and level', 'Geschwindigkeit und Flugfläche', 'Velocidad y nivel'],
  aRadial: ['{b} + radiale et distance', '{b} + radial and distance', '{b} + Radial und Entfernung', '{b} + radial y distancia'],
  aRadialWhat: ['un point à partir de cette balise', 'a point from this navaid', 'ein Punkt ab diesem Funkfeuer',
    'un punto desde esta radioayuda'
  ],
  aDrop: ['Retirer ce trou', 'Remove this blank', 'Diese Lücke entfernen', 'Quitar este hueco'],
  // kind of a place
  kAd: ['terrain', 'aerodrome', 'Flugplatz', 'aeródromo'],
  kNavaid: ['balise {t}', '{t} navaid', 'Funkfeuer {t}', 'radioayuda {t}'],
  kPoint: ['point', 'point', 'Punkt', 'punto'],
  kVrp: ['point à vue', 'VFR reporting point', 'VFR-Meldepunkt', 'punto de notificación visual'],
  kTown: ['commune', 'town', 'Ort', 'localidad'],
  kProc: ['point de procédure', 'procedure point', 'Verfahrenspunkt', 'punto de procedimiento'],
  asCoords: ['s’écrit en coordonnées : {c}', 'written as coordinates: {c}', 'wird als Koordinaten geschrieben: {c}',
    'se escribe en coordenadas: {c}'
  ],
  // airways and radials
  airway: ['voie', 'airway', 'Luftstraße', 'aerovía'],
  airwayTo: ['vers {l}', 'to {l}', 'nach {l}', 'hacia {l}'],
  or: [' ou ', ' or ', ' oder ', ' o '],
  exitNext: ['point suivant vers {w}', 'next point towards {w}', 'nächster Punkt Richtung {w}', 'punto siguiente hacia {w}'],
  exitRank: ['point n° {n} vers {w}', 'point {n} towards {w}', 'Punkt {n} Richtung {w}', 'punto n.º {n} hacia {w}'],
  exitAlong: ['{n} NM par la voie', '{n} NM along the airway', '{n} NM auf der Luftstraße', '{n} NM por la aerovía'],
  radial: ['radiale {b}°', 'radial {b}°', 'Radial {b}°', 'radial {b}°'],
  radialDist: ['{b}° et {d} NM de {p}', '{b}° and {d} NM from {p}', '{b}° und {d} NM von {p}', '{b}° y {d} NM de {p}'],
  // what a speed and level group means
  sLevelV: ['à vue', 'visual', 'nach Sicht', 'visual'],
  sFl: ['niveau de vol {n}', 'flight level {n}', 'Flugfläche {n}', 'nivel de vuelo {n}'],
  sAlt: ['altitude {n} ft', 'altitude {n} ft', 'Höhe {n} ft', 'altitud {n} ft'],
  // skeletons; the word of a blank follows the language
  tplY: ['Vol Y : IFR puis VFR', 'Y flight: IFR then VFR', 'Y-Flug: IFR, dann VFR', 'Vuelo Y: IFR y luego VFR'],
  tplZ: ['Vol Z : VFR puis IFR', 'Z flight: VFR then IFR', 'Z-Flug: VFR, dann IFR', 'Vuelo Z: VFR y luego IFR'],
  tplUndo: ['Rétablir mon texte', 'Restore my text', 'Meinen Text wiederherstellen', 'Restaurar mi texto'],
  holeSpeed: ['vitesse', 'speed', 'Geschwindigkeit', 'velocidad'],
  holeSpeedVfr: ['vitesse-à-vue', 'visual-speed', 'Sichtflug-Geschwindigkeit', 'velocidad-visual'],
  holePoint: ['point', 'point', 'Punkt', 'punto'],
  // the band (the little map)
  mLabel: ['La route dessinée : touchez un point pour l’écrire', 'The route drawn: touch a point to write it',
    'Die gezeichnete Route: Punkt antippen, um ihn einzutragen',
    'La ruta dibujada: toque un punto para escribirlo'
  ],
  mEmpty: ['La route se dessine ici.', 'The route is drawn here.', 'Hier wird die Route gezeichnet.', 'Aquí se dibuja la ruta.'],
  mIfr: ['aux instruments', 'instrument', 'Instrumentenflug', 'instrumental'],
  mVfr: ['à vue', 'visual', 'Sichtflug', 'visual'],
  mRadial: ['radiale et distance', 'radial and distance', 'Radial und Entfernung', 'radial y distancia'],
  mIn: ['Agrandir la carte', 'Zoom in', 'Karte vergrößern', 'Ampliar el mapa'],
  mOut: ['Réduire la carte', 'Zoom out', 'Karte verkleinern', 'Reducir el mapa'],
  mFold: ['Replier la carte', 'Fold the map', 'Karte einklappen', 'Plegar el mapa'],
  mUnfold: ['Montrer la carte', 'Show the map', 'Karte anzeigen', 'Mostrar el mapa'],
  // the SIDs of the departure, one line at the very start of the route
  sidRow: ['SID du départ ({n})', 'Departure SIDs ({n})', 'SIDs des Abflugs ({n})', 'SID de salida ({n})'],
  sidOpen: ['voir la liste', 'show the list', 'Liste anzeigen', 'ver la lista'],
  hSid: ['SID du départ', 'Departure SIDs', 'SIDs des Abflugs', 'SID de salida'],
  // blanks of a skeleton still to fill when the field is left
  toFill: ['À remplir : {l}.', 'Still to fill in: {l}.', 'Noch auszufüllen: {l}.', 'Por rellenar: {l}.']
};
