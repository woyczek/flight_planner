// V3 data — textes de Maintenance › Cartes, volet « Planches » : [fr, en, de, es] (CLAUDE.md : quatre langues, à l'écriture).
// {clé} est remplacée par planches_model.fill ; les accords sont écrits en deux textes (un / plusieurs).
export const TXP = {
  title: ['Cartes', 'Charts', 'Karten', 'Cartas'],
  // la file
  chips: {
    pending: ['À vérifier', 'To check', 'Zu prüfen', 'Por comprobar'],
    uncalibrated: ['Non calées', 'Not calibrated', 'Nicht kalibriert', 'Sin calibrar'],
    verified: ['Vérifiées', 'Checked', 'Geprüft', 'Comprobadas'],
    refused: ['Refusées', 'Refused', 'Abgelehnt', 'Rechazadas'],
    reissued: ['Rééditées', 'Reissued', 'Neu aufgelegt', 'Reeditadas']
  },
  chipsLabel: ['État du calage', 'Calibration status', 'Kalibrierstatus', 'Estado de la calibración'],
  types: {
    all: ['Tous les types', 'All types', 'Alle Typen', 'Todos los tipos'],
    vac: ['Approches à vue', 'Visual approaches', 'Sichtanflüge', 'Aproximaciones visuales'],
    iac: ['Approches aux instruments', 'Instrument approaches', 'Instrumentenanflüge', 'Aproximaciones por instrumentos'],
    sid: ['Départs', 'Departures', 'Abflüge', 'Salidas'],
    star: ['Arrivées', 'Arrivals', 'Ankünfte', 'Llegadas'],
    ground: ['Cartes de sol', 'Ground charts', 'Bodenkarten', 'Cartas de tierra'],
    other: ['Autres cartes', 'Other charts', 'Andere Karten', 'Otras cartas']
  },
  typeLabel: ['Type de carte', 'Chart type', 'Kartentyp', 'Tipo de carta'],
  search: ['Terrain', 'Airfield', 'Flugplatz', 'Aeródromo'],
  nextOne: ['Suivante à vérifier', 'Next to check', 'Nächste zu prüfen', 'Siguiente por comprobar'],
  flightDep: ['vol en cours · départ', 'current flight · departure', 'laufender Flug · Abflug', 'vuelo en curso · salida'],
  flightArr: ['vol en cours · arrivée', 'current flight · arrival', 'laufender Flug · Ankunft', 'vuelo en curso · llegada'],
  noGrid1: ['1 page sans grille', '1 page without a grid', '1 Seite ohne Gitter', '1 página sin cuadrícula'],
  noGridN: ['{n} pages sans grille', '{n} pages without a grid', '{n} Seiten ohne Gitter', '{n} páginas sin cuadrícula'],
  // le titre d'une carte : la sorte, le nom, la piste, la page
  kinds: {
    VAC: ['Approche à vue', 'Visual approach', 'Sichtanflug', 'Aproximación visual'],
    VACH: ['Approche à vue (hélistation)', 'Visual approach (heliport)', 'Sichtanflug (Heliport)', 'Aproximación visual (helipuerto)'],
    IAC: ['Approche', 'Approach', 'Anflug', 'Aproximación'],
    SID: ['Départ', 'Departure', 'Abflug', 'Salida'],
    STAR: ['Arrivée', 'Arrival', 'Ankunft', 'Llegada'],
    ADC: ['Aérodrome', 'Aerodrome', 'Flugplatzkarte', 'Aeródromo'],
    APDC: ['Aire de stationnement', 'Parking apron', 'Vorfeld', 'Plataforma'],
    GMC: ['Circulation au sol', 'Ground movement', 'Rollkarte', 'Movimiento en tierra'],
    OTHER: ['Carte', 'Chart', 'Karte', 'Carta']
  },
  runway: ['RWY {r}', 'RWY {r}', 'RWY {r}', 'RWY {r}'],
  part: ['page {n}', 'page {n}', 'Seite {n}', 'página {n}'],
  // le mot court d'une ligne
  methods: {
    grid: ['grille', 'grid', 'Gitter', 'cuadrícula'],
    publisher: ['éditeur', 'publisher', 'Herausgeber', 'editor'],
    points: ['points publiés', 'published points', 'veröffentlichte Punkte', 'puntos publicados'],
    manual: ['à la main', 'by hand', 'von Hand', 'a mano']
  },
  causesShort: {
    'no-publisher': ['pas de calage de l’éditeur', 'no publisher calibration', 'keine Kalibrierung des Herausgebers',
      'sin calibración del editor'
    ],
    'no-reference': ['pas de point de référence', 'no reference point', 'kein Referenzpunkt', 'sin punto de referencia'],
    'few-graduations': ['graduations insuffisantes', 'not enough graduations', 'zu wenige Gradmarken', 'graduaciones insuficientes'],
    'skewed-graduations': ['graduations non alignées', 'graduations not aligned', 'Gradmarken nicht ausgerichtet',
      'graduaciones no alineadas'
    ],
    'no-frame': ['cadre non trouvé', 'frame not found', 'Rahmen nicht gefunden', 'marco no encontrado'],
    unreadable: ['page illisible', 'unreadable page', 'Seite nicht lesbar', 'página ilegible']
  },
  wordReissued: ['rééditée', 'reissued', 'neu aufgelegt', 'reeditada'],
  wordNotMap: ['pas un plan', 'not a map', 'kein Plan', 'no es un plano'],
  // la pastille d'état à côté du titre
  badges: {
    pending: ['à vérifier', 'to check', 'zu prüfen', 'por comprobar'],
    uncalibrated: ['non calée', 'not calibrated', 'nicht kalibriert', 'sin calibrar'],
    verified: ['vérifiée', 'checked', 'geprüft', 'comprobada'],
    refused: ['refusée', 'refused', 'abgelehnt', 'rechazada'],
    reissued: ['rééditée', 'reissued', 'neu aufgelegt', 'reeditada'],
    nogrid: ['sans grille', 'no grid', 'ohne Gitter', 'sin cuadrícula'],
    'not-a-map': ['pas un plan', 'not a map', 'kein Plan', 'no es un plano'],
    adjusting: ['ajustement', 'adjusting', 'Anpassung', 'ajuste']
  },
  // la ligne de fait
  gridGap: ['Calage automatique sur la grille, écart maximal {x} pt', 'Automatic calibration on the grid, maximum gap {x} pt',
    'Automatische Kalibrierung am Gitter, größte Abweichung {x} pt',
    'Calibración automática con la cuadrícula, desviación máxima {x} pt'
  ],
  gridOpen: ['Calage automatique sur la grille, non contrôlé', 'Automatic calibration on the grid, not controlled',
    'Automatische Kalibrierung am Gitter, nicht kontrolliert', 'Calibración automática con la cuadrícula, sin control'
  ],
  gridOpenWhy: ['Deux graduations par sens placent la planche mais ne mesurent aucun écart : jugez à l’œil.',
    'Two graduations in each direction place the chart but measure no gap: judge by eye.',
    'Zwei Gradmarken je Richtung legen das Blatt auf, messen aber keine Abweichung: Urteilen Sie nach Augenmaß.',
    'Dos graduaciones en cada sentido colocan la carta, pero no miden ninguna desviación: júzguelo a ojo.'
  ],
  pointsGap: ['Calage automatique sur {n} points publiés, écart maximal {x} pt',
    'Automatic calibration on {n} published points, maximum gap {x} pt',
    'Automatische Kalibrierung an {n} veröffentlichten Punkten, größte Abweichung {x} pt',
    'Calibración automática con {n} puntos publicados, desviación máxima {x} pt'
  ],
  pointsOpen: ['Calage automatique sur {n} points publiés, non contrôlé', 'Automatic calibration on {n} published points, not controlled',
    'Automatische Kalibrierung an {n} veröffentlichten Punkten, nicht kontrolliert',
    'Calibración automática con {n} puntos publicados, sin control'
  ],
  pointsOpenWhy: ['Aucun écart n’est mesuré : jugez à l’œil.', 'No gap is measured: judge by eye.',
    'Keine Abweichung wird gemessen: Urteilen Sie nach Augenmaß.',
    'No se mide ninguna desviación: júzguelo a ojo.'
  ],
  publisher: ['Calage de l’éditeur, lu dans le PDF', 'Publisher’s calibration, read in the PDF',
    'Kalibrierung des Herausgebers, aus dem PDF gelesen',
    'Calibración del editor, leída en el PDF'
  ],
  manual: ['Calée à la main le {d}', 'Calibrated by hand on {d}', 'Von Hand kalibriert am {d}', 'Calibrada a mano el {d}'],
  manualNoDate: ['Calée à la main', 'Calibrated by hand', 'Von Hand kalibriert', 'Calibrada a mano'],
  reissued: ['Carte rééditée, calage à vérifier', 'Reissued chart, calibration to check', 'Neu aufgelegte Karte, Kalibrierung zu prüfen',
    'Carta reeditada, calibración por comprobar'
  ],
  reissuedWhy: ['La page a changé : l’ancien calage est posé sur la nouvelle. La Carte la propose avec cette réserve.',
    'The page has changed: the old calibration is laid on the new one. The Map offers it with this reservation.',
    'Die Seite hat sich geändert: Die alte Kalibrierung liegt auf der neuen. Die Karte bietet sie mit diesem Vorbehalt an.',
    'La página ha cambiado: la calibración antigua está puesta sobre la nueva. El Mapa la ofrece con esta reserva.'
  ],
  refused: ['Calage refusé', 'Calibration refused', 'Kalibrierung abgelehnt', 'Calibración rechazada'],
  notOffered: ['La Carte ne la propose pas.', 'The Map does not offer it.', 'Die Karte bietet sie nicht an.', 'El Mapa no la ofrece.'],
  notMap: ['Page écartée : ce n’est pas un plan.', 'Page set aside: not a map.', 'Seite beiseitegelegt: kein Plan.',
    'Página apartada: no es un plano.'
  ],
  uncalibrated: ['Non calée : {why}.', 'Not calibrated: {why}.', 'Nicht kalibriert: {why}.', 'Sin calibrar: {why}.'],
  causes: {
    'no-publisher': ['le PDF n’a pas de calage de l’éditeur ; le calage par les points publiés n’est pas encore livré',
      'the PDF carries no publisher calibration; calibration from the published points is not delivered yet',
      'das PDF enthält keine Kalibrierung des Herausgebers; die Kalibrierung an veröffentlichten Punkten ist noch nicht geliefert',
      'el PDF no tiene calibración del editor; la calibración por los puntos publicados aún no está disponible'
    ],
    'no-reference': ['aucun point de référence publié n’a été retrouvé sur la page', 'no published reference point was found on the page',
      'auf der Seite wurde kein veröffentlichter Referenzpunkt gefunden',
      'no se ha encontrado en la página ningún punto de referencia publicado'
    ],
    'few-graduations': ['la grille n’a pas assez de graduations lisibles', 'the grid does not have enough readable graduations',
      'das Gitter hat nicht genug lesbare Gradmarken', 'la cuadrícula no tiene suficientes graduaciones legibles'
    ],
    'skewed-graduations': ['les graduations de la grille ne sont pas alignées', 'the grid graduations are not aligned',
      'die Gradmarken des Gitters sind nicht ausgerichtet', 'las graduaciones de la cuadrícula no están alineadas'
    ],
    'no-frame': ['le cadre de la carte n’a pas été trouvé', 'the chart frame was not found', 'der Kartenrahmen wurde nicht gefunden',
      'no se ha encontrado el marco de la carta'
    ],
    unreadable: ['la page n’a pas pu être lue', 'the page could not be read', 'die Seite konnte nicht gelesen werden',
      'no se ha podido leer la página'
    ]
  },
  nogrid: ['Sans grille : à caler à la main si c’est un plan.', 'No grid: calibrate by hand if it is a map.',
    'Ohne Gitter: Von Hand kalibrieren, wenn es ein Plan ist.', 'Sin cuadrícula: calibre a mano si es un plano.'
  ],
  dated: ['Carte du {d}', 'Chart of {d}', 'Karte vom {d}', 'Carta del {d}'],
  // les gestes
  good: ['Calage bon', 'Calibration good', 'Kalibrierung gut', 'Calibración correcta'],
  bad: ['Calage faux', 'Calibration wrong', 'Kalibrierung falsch', 'Calibración errónea'],
  byHand: ['Caler à la main', 'Calibrate by hand', 'Von Hand kalibrieren', 'Calibrar a mano'],
  notAMap: ['Ce n’est pas un plan', 'This is not a map', 'Das ist kein Plan', 'No es un plano'],
  pass: ['Passer', 'Skip', 'Überspringen', 'Saltar'],
  gestures: ['Verdict sur le calage', 'Calibration verdict', 'Urteil zur Kalibrierung', 'Veredicto sobre la calibración'],
  oldPage: ['Ancienne page', 'Old page', 'Alte Seite', 'Página antigua'],
  newPage: ['Nouvelle page', 'New page', 'Neue Seite', 'Página nueva'],
  plate: ['Planche', 'Chart', 'Blatt', 'Carta'],
  opacity: ['Opacité de la planche', 'Chart opacity', 'Deckkraft des Blatts', 'Opacidad de la carta'],
  // « Ajuster la planche »
  adjustMouse: ['Ajuster la planche : la planche bouge, la carte reste.', 'Adjust the chart: the chart moves, the map stays.',
    'Blatt anpassen: Das Blatt bewegt sich, die Karte bleibt.', 'Ajustar la carta: la carta se mueve, el mapa no.'
  ],
  adjustTouch: ['Ajuster la planche : deux doigts, la planche ; un doigt, la carte.',
    'Adjust the chart: two fingers, the chart; one finger, the map.',
    'Blatt anpassen: zwei Finger, das Blatt; ein Finger, die Karte.', 'Ajustar la carta: dos dedos, la carta; un dedo, el mapa.'
  ],
  adjustHelp: ['Glisser : déplacer · molette : échelle · poignée ronde : tourner', 'Drag: move · wheel: scale · round handle: rotate',
    'Ziehen: verschieben · Rad: Maßstab · runder Griff: drehen', 'Arrastrar: mover · rueda: escala · asa redonda: girar'
  ],
  scaleTurn: ['Échelle 1/{s}, rotation {r}°', 'Scale 1:{s}, rotation {r}°', 'Maßstab 1:{s}, Drehung {r}°', 'Escala 1:{s}, giro {r}°'],
  fromAuto: ['Départ : le calage automatique', 'Start: the automatic calibration', 'Ausgangspunkt: die automatische Kalibrierung',
    'Punto de partida: la calibración automática'
  ],
  fromPublisher: ['Départ : le calage de l’éditeur', 'Start: the publisher’s calibration',
    'Ausgangspunkt: die Kalibrierung des Herausgebers',
    'Punto de partida: la calibración del editor'
  ],
  fromManual: ['Départ : le calage à la main', 'Start: the calibration by hand', 'Ausgangspunkt: die Kalibrierung von Hand',
    'Punto de partida: la calibración a mano'
  ],
  fromNothing: ['Départ : la planche au centre du terrain', 'Start: the chart at the centre of the airfield',
    'Ausgangspunkt: das Blatt in der Mitte des Flugplatzes',
    'Punto de partida: la carta en el centro del aeródromo'
  ],
  save: ['Enregistrer ce calage', 'Save this calibration', 'Diese Kalibrierung speichern', 'Guardar esta calibración'],
  cancel: ['Annuler', 'Cancel', 'Abbrechen', 'Cancelar'],
  steps: {
    left: ['Déplacer la planche d’un pixel vers la gauche', 'Move the chart one pixel left', 'Blatt um ein Pixel nach links verschieben',
      'Mover la carta un píxel a la izquierda'
    ],
    up: ['Déplacer la planche d’un pixel vers le haut', 'Move the chart one pixel up', 'Blatt um ein Pixel nach oben verschieben',
      'Mover la carta un píxel hacia arriba'
    ],
    down: ['Déplacer la planche d’un pixel vers le bas', 'Move the chart one pixel down', 'Blatt um ein Pixel nach unten verschieben',
      'Mover la carta un píxel hacia abajo'
    ],
    right: ['Déplacer la planche d’un pixel vers la droite', 'Move the chart one pixel right',
      'Blatt um ein Pixel nach rechts verschieben',
      'Mover la carta un píxel a la derecha'
    ],
    smaller: ['Réduire la planche de 0,5 %', 'Shrink the chart by 0.5%', 'Blatt um 0,5 % verkleinern', 'Reducir la carta un 0,5 %'],
    bigger: ['Agrandir la planche de 0,5 %', 'Enlarge the chart by 0.5%', 'Blatt um 0,5 % vergrößern', 'Ampliar la carta un 0,5 %'],
    ccw: ['Tourner la planche de 0,1° vers la gauche', 'Rotate the chart 0.1° left', 'Blatt um 0,1° nach links drehen',
      'Girar la carta 0,1° a la izquierda'
    ],
    cw: ['Tourner la planche de 0,1° vers la droite', 'Rotate the chart 0.1° right', 'Blatt um 0,1° nach rechts drehen',
      'Girar la carta 0,1° a la derecha'
    ]
  },
  // le bouton « i » de la carte (MapLibre le nomme en anglais)
  mapMentions: ['Mentions du fond de carte', 'Base map credits', 'Quellenangaben der Hintergrundkarte', 'Créditos del mapa de fondo'],
  // la légende sous les gestes
  legendRunway: ['Piste (base)', 'Runway (base)', 'Piste (Datenbasis)', 'Pista (base)'],
  legendVfr: ['Repères VFR (base)', 'VFR points (base)', 'VFR-Punkte (Datenbasis)', 'Puntos VFR (base)'],
  legendPlate: ['La planche, en transparence', 'The chart, see-through', 'Das Blatt, durchscheinend', 'La carta, transparente'],
  // la note après un verdict
  noteGood: ['{t} : vérifiée', '{t}: checked', '{t}: geprüft', '{t}: comprobada'],
  noteBad: ['{t} : calage refusé', '{t}: calibration refused', '{t}: Kalibrierung abgelehnt', '{t}: calibración rechazada'],
  noteManual: ['{t} : calage enregistré', '{t}: calibration saved', '{t}: Kalibrierung gespeichert', '{t}: calibración guardada'],
  noteNotMap: ['{t} : écartée, ce n’est pas un plan', '{t}: set aside, not a map', '{t}: beiseitegelegt, kein Plan',
    '{t}: apartada, no es un plano'
  ],
  undo: ['Annuler', 'Undo', 'Rückgängig', 'Deshacer'],
  undone: ['{t} : verdict annulé', '{t}: verdict undone', '{t}: Urteil zurückgenommen', '{t}: veredicto anulado'],
  // refus et états : jamais muets
  reading: ['Lecture des cartes…', 'Reading the charts…', 'Karten werden gelesen…', 'Leyendo las cartas…'],
  absent: ['Aucune carte lue sur ce poste. Construisez-les dans Données, pli Procédures.',
    'No chart read on this computer. Build them in Data, Procedures fold.',
    'Auf diesem Rechner wurde keine Karte gelesen. Erstellen Sie sie in Daten, Abschnitt Verfahren.',
    'No se ha leído ninguna carta en este ordenador. Constrúyalas en Datos, apartado Procedimientos.'
  ],
  busy: ['Le lanceur fait un autre travail. La liste des cartes se lira ensuite.',
    'The launcher is doing another job. The chart list will be read afterwards.',
    'Der Launcher erledigt gerade eine andere Aufgabe. Die Kartenliste wird danach gelesen.',
    'El lanzador está haciendo otro trabajo. La lista de cartas se leerá después.'
  ],
  unavailable: ['La liste des cartes n’a pas pu être lue.', 'The chart list could not be read.',
    'Die Kartenliste konnte nicht gelesen werden.',
    'No se ha podido leer la lista de cartas.'
  ],
  notYet: ['Les calages des cartes ne sont pas encore servis par la suite : cette page se remplira avec une prochaine mise à jour.',
    'The suite does not serve the chart calibrations yet: this page will fill up with a future update.',
    'Die Suite liefert die Kartenkalibrierungen noch nicht: Diese Seite füllt sich mit einer der nächsten Aktualisierungen.',
    'La suite aún no sirve las calibraciones de las cartas: esta página se llenará con una próxima actualización.'
  ],
  noVerdict: ['La suite n’enregistre pas encore les verdicts : cette page le fera avec une prochaine mise à jour.',
    'The suite does not save verdicts yet: this page will do so with a future update.',
    'Die Suite speichert noch keine Urteile: Diese Seite wird es mit einer der nächsten Aktualisierungen tun.',
    'La suite aún no guarda los veredictos: esta página lo hará con una próxima actualización.'
  ],
  launcherOnly: ['Les cartes se vérifient sur le poste du lanceur.', 'Charts are checked on the launcher computer.',
    'Karten werden auf dem Rechner mit dem Launcher geprüft.', 'Las cartas se comprueban en el ordenador del lanzador.'
  ],
  retry: ['Réessayer', 'Try again', 'Erneut versuchen', 'Reintentar'],
  none: ['Aucune carte sous ce choix.', 'No chart under this choice.', 'Keine Karte unter dieser Auswahl.',
    'Ninguna carta con esta selección.'
  ],
  // les tracés : ceux relus, les candidats du lecteur, et ce qui est dit quand il n'y en a pas à montrer
  traceNotes: {
    notComputed: ['Tracés du lecteur : pas encore calculés pour cette carte.', 'Reader tracks: not computed yet for this chart.',
      'Verläufe des Lesers: für diese Karte noch nicht berechnet.', 'Trazados del lector: aún no calculados para esta carta.'
    ],
    none: ['Le lecteur n’a trouvé aucun tracé sur cette carte.', 'The reader found no track on this chart.',
      'Der Leser hat auf dieser Karte keinen Verlauf gefunden.', 'El lector no ha encontrado ningún trazado en esta carta.'
    ],
    noPainter: ['Les tracés de cette carte ne peuvent pas encore être dessinés.', 'The tracks of this chart cannot be drawn yet.',
      'Die Verläufe dieser Karte können noch nicht gezeichnet werden.', 'Los trazados de esta carta aún no se pueden dibujar.'
    ],
    unread: ['Les tracés de cette carte n’ont pas pu être lus.', 'The tracks of this chart could not be read.',
      'Die Verläufe dieser Karte konnten nicht gelesen werden.', 'No se han podido leer los trazados de esta carta.'
    ]
  },
  traceKinds: {
    circuit: ['Tour de piste', 'Traffic circuit', 'Platzrunde', 'Circuito de tránsito'],
    report_route: ['Itinéraire', 'Route', 'Strecke', 'Itinerario'],
    helicopter_route: ['Itinéraire hélicoptère', 'Helicopter route', 'Hubschrauberstrecke', 'Ruta de helicóptero'],
    other: ['Tracé', 'Track', 'Verlauf', 'Trazado']
  },
  legendReviewed: ['Tracé relu', 'Reviewed track', 'Geprüfter Verlauf', 'Trazado revisado'],
  legendUnreviewed: ['Tracé non relu (lecteur)', 'Unreviewed track (reader)', 'Ungeprüfter Verlauf (Leser)',
    'Trazado sin revisar (lector)'
  ],
  refuseTrace: ['Refuser ce tracé', 'Reject this track', 'Diesen Verlauf ablehnen', 'Rechazar este trazado'],
  noteTrace: ['{t} : tracé refusé', '{t}: track rejected', '{t}: Verlauf abgelehnt', '{t}: trazado rechazado'],
  traceUndone: ['{t} : tracé rétabli', '{t}: track restored', '{t}: Verlauf wiederhergestellt', '{t}: trazado restablecido'],
  plateReading: ['Lecture de la planche…', 'Reading the chart…', 'Blatt wird gelesen…', 'Leyendo la carta…'],
  plateBad: ['Planche illisible : elle n’est pas affichée.', 'Unreadable chart: it is not shown.',
    'Blatt nicht lesbar: Es wird nicht angezeigt.',
    'Carta ilegible: no se muestra.'
  ],
  mapBad: ['Le fond de carte ne vient pas : la planche ne peut pas être posée.',
    'The base map does not come: the chart cannot be laid on it.',
    'Die Grundkarte wird nicht geladen: Das Blatt kann nicht aufgelegt werden.',
    'El mapa de fondo no llega: la carta no puede colocarse.'
  ],
  changed: ['La carte a changé depuis sa lecture. La liste est relue : jugez de nouveau.',
    'The chart has changed since it was read. The list is read again: judge again.',
    'Die Karte hat sich seit dem Lesen geändert. Die Liste wird neu gelesen: Urteilen Sie erneut.',
    'La carta ha cambiado desde que se leyó. La lista se vuelve a leer: juzgue de nuevo.'
  ],
  writeBad: ['Le verdict n’a pas été enregistré.', 'The verdict was not saved.', 'Das Urteil wurde nicht gespeichert.',
    'El veredicto no se ha guardado.'
  ],
  writeBusy: ['Le lanceur fait un autre travail : le verdict n’a pas été enregistré. Recommencez ensuite.',
    'The launcher is doing another job: the verdict was not saved. Try again afterwards.',
    'Der Launcher erledigt gerade eine andere Aufgabe: Das Urteil wurde nicht gespeichert. Versuchen Sie es danach erneut.',
    'El lanzador está haciendo otro trabajo: el veredicto no se ha guardado. Vuelva a intentarlo después.'
  ]
};
