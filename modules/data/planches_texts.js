// V3 data — textes de Maintenance › Cartes, volet « Planches » : [fr, en, de, es] (CLAUDE.md : quatre langues, à l'écriture).
// {clé} est remplacée par planches_model.fill ; les accords sont écrits en deux textes (un / plusieurs).
import {
  UNCAL,
  VISUAL_WORD
} from '../../frame/lib/kept_charts.js'; // les causes d'une carte lue sans calage et les mots d'une carte à vue : une seule table, lue aussi par la Carte
export const TXP = {
  title: ['Cartes', 'Charts', 'Karten', 'Cartas'],
  // la file
  chips: {
    pending: ['À vérifier', 'To check', 'Zu prüfen', 'Por comprobar'],
    uncalibrated: ['Non calées', 'Not calibrated', 'Nicht kalibriert', 'Sin calibrar'],
    verified: ['Vérifiées', 'Checked', 'Geprüft', 'Comprobadas'],
    refused: ['Refusées', 'Refused', 'Abgelehnt', 'Rechazadas'],
    reissued: ['Rééditées', 'Reissued', 'Neu aufgelegt', 'Reeditadas'],
    // le tour des tracés (second groupe) : « jugé » est le mot du pilote, jamais « relu » (celui du lot de l'atelier)
    'tracks-todo': ['À juger', 'To judge', 'Zu beurteilen', 'Por juzgar'],
    'tracks-good': ['Bons', 'Good', 'Gut', 'Correctos'],
    'tracks-bad': ['Faux', 'Wrong', 'Falsch', 'Erróneos']
  },
  chipsLabel: ['État du calage', 'Calibration status', 'Kalibrierstatus', 'Estado de la calibración'],
  tracksChipsLabel: ['État des tracés', 'Tracks status', 'Status der Verläufe', 'Estado de los trazados'],
  // le mot visible du groupe (une seule ligne de puces dans la file étroite) ; son nom complet est celui du lecteur d'écran
  tracksChipsWord: ['Tracés', 'Tracks', 'Verläufe', 'Trazados'],
  // la lecture des tracés trouvés, pendant que le lanceur les lit (le nombre baisse à chaque réponse) ; la cause des trois puces éteintes, jamais un compte ni un zéro pendant l'attente
  tracksPendingOne: ['Lecture des tracés : encore {n} carte.', 'Reading the tracks: {n} chart to go.',
    'Verläufe werden gelesen: noch {n} Karte.', 'Leyendo los trazados: aún {n} carta.'
  ],
  tracksPendingMany: ['Lecture des tracés : encore {n} cartes.', 'Reading the tracks: {n} charts to go.',
    'Verläufe werden gelesen: noch {n} Karten.', 'Leyendo los trazados: aún {n} cartas.'
  ],
  // le nombre ne baisse plus (deux réponses de suite) : l'écran ne redemande plus, « Réessayer » relance
  tracksStuckOne: ['La lecture des tracés n’avance plus : encore {n} carte.', 'Reading the tracks is no longer moving: {n} chart to go.',
    'Das Lesen der Verläufe kommt nicht mehr voran: noch {n} Karte.',
    'La lectura de los trazados ya no avanza: aún {n} carta.'
  ],
  tracksStuckMany: ['La lecture des tracés n’avance plus : encore {n} cartes.',
    'Reading the tracks is no longer moving: {n} charts to go.', 'Das Lesen der Verläufe kommt nicht mehr voran: noch {n} Karten.',
    'La lectura de los trazados ya no avanza: aún {n} cartas.'
  ],
  nextTrack: ['Suivante à juger', 'Next to judge', 'Nächste zu beurteilen', 'Siguiente por juzgar'],
  types: {
    all: ['Tous les types', 'All types', 'Alle Typen', 'Todos los tipos'],
    vac: ['Cartes à vue', 'Visual charts', 'Sichtflugkarten', 'Cartas visuales'],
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
  // les pages lues dont aucun titre de carte n'est reconnu, dans le même pli (SOG-1051) : seules, ou après le nombre des pages sans grille
  noTitle1: ['1 page sans titre de carte', '1 page without a chart title', '1 Seite ohne Kartentitel', '1 página sin título de carta'],
  noTitleN: ['{n} pages sans titre de carte', '{n} pages without a chart title', '{n} Seiten ohne Kartentitel',
    '{n} páginas sin título de carta'
  ],
  alsoNoTitle: ['{n} sans titre de carte', '{n} without a chart title', '{n} ohne Kartentitel', '{n} sin título de carta'],
  // le titre d'une carte : la sorte, le nom, la piste, la page
  kinds: {
    VAC: VISUAL_WORD[''].VAC, // la page ne dit rien ; ce qu'elle dit (`sight`) passe par visualWords (planches_model.titleOf)
    VACH: VISUAL_WORD[''].VACH,
    IAC: ['Approche', 'Approach', 'Anflug', 'Aproximación'],
    SID: ['Départ', 'Departure', 'Abflug', 'Salida'],
    STAR: ['Arrivée', 'Arrival', 'Ankunft', 'Llegada'],
    ADC: ['Aérodrome', 'Aerodrome', 'Flugplatzkarte', 'Aeródromo'],
    APDC: ['Aire de stationnement', 'Parking apron', 'Vorfeld', 'Plataforma'],
    GMC: ['Circulation au sol', 'Ground movement', 'Rollkarte', 'Movimiento en tierra'],
    OTHER: ['Carte', 'Chart', 'Karte', 'Carta']
  },
  runway: ['RWY {r}', 'RWY {r}', 'RWY {r}', 'RWY {r}'],
  titleUnread: ['titre non lu', 'title not read', 'Titel nicht gelesen', 'título no leído'], // une carte de procédure sans titre ni piste
  // le mot court d'une ligne
  methods: {
    grid: ['grille', 'grid', 'Gitter', 'cuadrícula'],
    publisher: ['éditeur', 'publisher', 'Herausgeber', 'editor'],
    points: ['points nommés', 'named points', 'benannte Punkte', 'puntos nombrados'],
    manual: ['à la main', 'by hand', 'von Hand', 'a mano'],
    // le calage du plan du terrain (AeroDB, SPEC § 5 octies) : deux extrémités de piste de la base appariées à celles du trait de piste du plan
    runway: ['extrémités de piste', 'runway ends', 'Pistenenden', 'extremos de pista']
  },
  causesShort: UNCAL.short,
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
  pointsGap: ['Calage automatique sur {n} points nommés, écart maximal {x} pt',
    'Automatic calibration on {n} named points, maximum gap {x} pt',
    'Automatische Kalibrierung an {n} benannten Punkten, größte Abweichung {x} pt',
    'Calibración automática con {n} puntos nombrados, desviación máxima {x} pt'
  ],
  pointsOpen: ['Calage automatique sur {n} points nommés, non contrôlé', 'Automatic calibration on {n} named points, not controlled',
    'Automatische Kalibrierung an {n} benannten Punkten, nicht kontrolliert',
    'Calibración automática con {n} puntos nombrados, sin control'
  ],
  runwayGap: ['Calage automatique sur les extrémités de piste, écart de {x} pt au contrôle (seconde piste ou échelle graphique)',
    'Automatic calibration on the runway ends, gap of {x} pt at the check (second runway or scale bar)',
    'Automatische Kalibrierung an den Pistenenden, Abweichung von {x} pt bei der Kontrolle (zweite Piste oder Maßstabsleiste)',
    'Calibración automática con los extremos de pista, desviación de {x} pt en el control (segunda pista o barra de escala)'
  ],
  runwayOpen: ['Calage automatique sur les extrémités de piste, non contrôlé',
    'Automatic calibration on the runway ends, not controlled',
    'Automatische Kalibrierung an den Pistenenden, nicht kontrolliert',
    'Calibración automática con los extremos de pista, sin control'
  ],
  // les symboles que le calage par points a écartés (SOG-0963) ; {l} : leurs noms, séparés par une virgule
  pointsLeftOne: ['Point écarté\u202f: {l}', 'Point left out: {l}', 'Ausgelassener Punkt: {l}', 'Punto descartado: {l}'],
  pointsLeftMany: ['Points écartés\u202f: {l}', 'Points left out: {l}', 'Ausgelassene Punkte: {l}', 'Puntos descartados: {l}'],
  // la raison de chaque point écarté, entre parenthèses après les noms (SOG-0963, les mots de l'ergonome du 18/12) ; les groupes se séparent par un point-virgule
  pointReasonScale: ['au-delà d’une rupture d’échelle', 'beyond a scale break', 'hinter einer Maßstabsunterbrechung',
    'más allá de una ruptura de escala'
  ],
  pointReasonOdd: ['en désaccord avec les autres', 'at odds with the others', 'im Widerspruch zu den anderen',
    'en desacuerdo con los demás'
  ],
  pointsLeftSep: ['\u202f; ', '; ', '; ', '; '],
  // l'écart restant au sol d'un calage par points nommés
  remaining: ['Écart restant : {n} m', 'Remaining gap: {n} m', 'Verbleibende Abweichung: {n} m', 'Desviación restante: {n} m'],
  dataPage: ['Données', 'Data', 'Daten', 'Datos'],
  pointsOpenWhy: ['Aucun écart n’est mesuré : jugez à l’œil.', 'No gap is measured: judge by eye.',
    'Keine Abweichung wird gemessen: Urteilen Sie nach Augenmaß.',
    'No se mide ninguna desviación: júzguelo a ojo.'
  ],
  publisher: ['Calage de l’éditeur, lu dans le PDF', 'Publisher’s calibration, read in the PDF',
    'Kalibrierung des Herausgebers, aus dem PDF gelesen',
    'Calibración del editor, leída en el PDF'
  ],
  publisherGap: ['Calage de l’éditeur, lu dans le PDF ; le calage automatique s’en écarte de {x} pt',
    'Publisher’s calibration, read in the PDF; the automatic calibration is {x} pt away from it',
    'Kalibrierung des Herausgebers, aus dem PDF gelesen; die automatische Kalibrierung weicht um {x} pt davon ab',
    'Calibración del editor, leída en el PDF; la calibración automática se desvía {x} pt de ella'
  ],
  publisherApart: ['Calage de l’éditeur, lu dans le PDF ; le calage automatique place la carte ailleurs',
    'Publisher’s calibration, read in the PDF; the automatic calibration places the chart elsewhere',
    'Kalibrierung des Herausgebers, aus dem PDF gelesen; die automatische Kalibrierung legt die Karte an eine andere Stelle',
    'Calibración del editor, leída en el PDF; la calibración automática sitúa la carta en otro lugar'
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
  // la sous-ligne d'une carte non calée, quelle que soit la cause : la Carte montre la ligne et son lien, mais ne la superpose pas
  notOverlaid: ['La Carte ne la superpose pas tant qu’elle n’est pas calée.', 'The Map does not overlay it until it is calibrated.',
    'Die Karte legt sie erst auf, wenn sie kalibriert ist.', 'El Mapa no la superpone hasta que esté calibrada.'
  ],
  notOffered: ['La Carte ne la propose pas.', 'The Map does not offer it.', 'Die Karte bietet sie nicht an.', 'El Mapa no la ofrece.'],
  notMap: ['Page écartée : ce n’est pas un plan.', 'Page set aside: not a map.', 'Seite beiseitegelegt: kein Plan.',
    'Página apartada: no es un plano.'
  ],
  uncalibrated: ['Non calée : {why}.', 'Not calibrated: {why}.', 'Nicht kalibriert: {why}.', 'Sin calibrar: {why}.'],
  // les points nommés ont été essayés à côté de la grille (`card.tried` : n reconnus, need exigés, close = assez nombreux mais trop rapprochés) : UNE phrase pour les deux essais (l'ergonome, 19 déc. 2026)
  triedFew: [
    ['Non calée\u202f: {why}, et {n} point nommé reconnu sur la carte (il en faut {need}).',
      'Not calibrated: {why}, and {n} named point recognised on the chart ({need} are needed).',
      'Nicht kalibriert: {why}, und {n} benannter Punkt auf der Karte erkannt ({need} nötig).',
      'Sin calibrar: {why}, y {n} punto nombrado reconocido en la carta (se necesitan {need}).'
    ],
    ['Non calée\u202f: {why}, et {n} points nommés reconnus sur la carte (il en faut {need}).',
      'Not calibrated: {why}, and {n} named points recognised on the chart ({need} are needed).',
      'Nicht kalibriert: {why}, und {n} benannte Punkte auf der Karte erkannt ({need} nötig).',
      'Sin calibrar: {why}, y {n} puntos nombrados reconocidos en la carta (se necesitan {need}).'
    ]
  ],
  triedClose: ['Non calée\u202f: {why}, et les {n} points nommés reconnus sont trop rapprochés.',
    'Not calibrated: {why}, and the {n} named points recognised are too close together.',
    'Nicht kalibriert: {why}, und die {n} erkannten benannten Punkte liegen zu dicht beieinander.',
    'Sin calibrar: {why}, y los {n} puntos nombrados reconocidos están demasiado juntos.'
  ],
  causes: UNCAL.long,
  nogrid: ['Sans grille : à caler à la main si c’est un plan.', 'No grid: calibrate by hand if it is a map.',
    'Ohne Gitter: Von Hand kalibrieren, wenn es ein Plan ist.', 'Sin cuadrícula: calibre a mano si es un plano.'
  ],
  // la même page quand « Caler à la main » n'est pas dessiné
  nogridBare: ['Sans grille.', 'No grid.', 'Ohne Gitter.', 'Sin cuadrícula.'],
  noTitle: ['Titre de carte non reconnu\u202f: à caler à la main si c’est un plan.',
    'Chart title not recognised: calibrate by hand if it is a map.',
    'Kartentitel nicht erkannt: Von Hand kalibrieren, wenn es ein Plan ist.',
    'Título de carta no reconocido: calibre a mano si es un plano.'
  ],
  noTitleBare: ['Titre de carte non reconnu.', 'Chart title not recognised.', 'Kartentitel nicht erkannt.',
    'Título de carta no reconocido.'
  ],
  dated: ['Carte du {d}', 'Chart of {d}', 'Karte vom {d}', 'Carta del {d}'],
  // « Livrer mes verdicts », d'abord « Livrer mes calages » (maquette modules/data/maquette/livrer_v2_*, bon de l'ergonome du 15/12/2026)
  ship: {
    waiting1: ['{n} calage relu attend d’être livré.', '{n} proofread calibration is waiting to be delivered.',
      '{n} geprüfte Kalibrierung wartet auf die Lieferung.', '{n} calibración revisada espera ser entregada.'
    ],
    waitingN: ['{n} calages relus attendent d’être livrés.', '{n} proofread calibrations are waiting to be delivered.',
      '{n} geprüfte Kalibrierungen warten auf die Lieferung.', '{n} calibraciones revisadas esperan ser entregadas.'
    ],
    deliveredAbsent: ['Les calages livrés avec la suite ne sont pas lus sur ce poste.',
      'The calibrations delivered with the suite are not read on this computer.',
      'Die mit der Suite gelieferten Kalibrierungen werden auf diesem Rechner nicht gelesen.',
      'Las calibraciones entregadas con la suite no se leen en este equipo.'
    ],
    withdrawalWaiting1: ['{m} retrait attend d’être livré.', '{m} withdrawal is waiting to be delivered.',
      '{m} Rücknahme wartet auf die Lieferung.', '{m} retirada espera ser entregada.'
    ],
    withdrawalWaitingN: ['{m} retraits attendent d’être livrés.', '{m} withdrawals are waiting to be delivered.',
      '{m} Rücknahmen warten auf die Lieferung.', '{m} retiradas esperan ser entregadas.'
    ],
    proofread1: ['{n} calage relu', '{n} proofread calibration', '{n} geprüfte Kalibrierung', '{n} calibración revisada'],
    proofreadN: ['{n} calages relus', '{n} proofread calibrations', '{n} geprüfte Kalibrierungen', '{n} calibraciones revisadas'],
    calibration1: ['{n} calage', '{n} calibration', '{n} Kalibrierung', '{n} calibración'],
    calibrationN: ['{n} calages', '{n} calibrations', '{n} Kalibrierungen', '{n} calibraciones'],
    withdrawal1: ['{m} retrait', '{m} withdrawal', '{m} Rücknahme', '{m} retirada'],
    withdrawalN: ['{m} retraits', '{m} withdrawals', '{m} Rücknahmen', '{m} retiradas'],
    waitingBoth: ['{a} et {b} attendent d’être livrés.', '{a} and {b} are waiting to be delivered.',
      '{a} und {b} warten auf die Lieferung.', '{a} y {b} esperan ser entregadas.'
    ],
    withdrawalInExport1: ['{m} retrait dans l’export : il partira avec une prochaine mise à jour, une fois contrôlé et intégré.',
      '{m} withdrawal in the export: it will leave with a later update, once checked and integrated.',
      '{m} Rücknahme im Export: Sie geht mit einem späteren Update hinaus, sobald sie kontrolliert und integriert ist.',
      '{m} retirada en la exportación: saldrá con una próxima actualización, una vez controlada e integrada.'
    ],
    withdrawalInExportN: ['{m} retraits dans l’export : ils partiront avec une prochaine mise à jour, une fois contrôlés et intégrés.',
      '{m} withdrawals in the export: they will leave with a later update, once checked and integrated.',
      '{m} Rücknahmen im Export: Sie gehen mit einem späteren Update hinaus, sobald sie kontrolliert und integriert sind.',
      '{m} retiradas en la exportación: saldrán con una próxima actualización, una vez controladas e integradas.'
    ],
    inExportBoth: ['{a} et {b} dans l’export : ils partiront avec une prochaine mise à jour, une fois contrôlés et intégrés.',
      '{a} and {b} in the export: they will leave with a later update, once checked and integrated.',
      '{a} und {b} im Export: Sie gehen mit einem späteren Update hinaus, sobald sie kontrolliert und integriert sind.',
      '{a} y {b} en la exportación: saldrán con una próxima actualización, una vez controladas e integradas.'
    ],
    inExport1: ['{n} calage dans l’export : il partira avec une prochaine mise à jour, une fois contrôlé et intégré.',
      '{n} calibration in the export: it will leave with a later update, once checked and integrated.',
      '{n} Kalibrierung im Export: Sie geht mit einem späteren Update hinaus, sobald sie kontrolliert und integriert ist.',
      '{n} calibración en la exportación: saldrá con una próxima actualización, una vez controlada e integrada.'
    ],
    inExportN: ['{n} calages dans l’export : ils partiront avec une prochaine mise à jour, une fois contrôlés et intégrés.',
      '{n} calibrations in the export: they will leave with a later update, once checked and integrated.',
      '{n} Kalibrierungen im Export: Sie gehen mit einem späteren Update hinaus, sobald sie kontrolliert und integriert sind.',
      '{n} calibraciones en la exportación: saldrán con una próxima actualización, una vez controladas e integradas.'
    ],
    // les verdicts de tracés (SOG-0960, tranche B) : ils partent avec l'export, dans un fichier à part ; UN seul compte « reste à enregistrer » ; UN seul mot, « verdict »
    tracksWaiting1: ['{n} verdict de tracés attend d’être livré.', '{n} track verdict is waiting to be delivered.',
      '{n} Urteil zu Verläufen wartet auf die Lieferung.', '{n} veredicto de trazados espera ser entregado.'
    ],
    tracksWaitingN: ['{n} verdicts de tracés attendent d’être livrés.', '{n} track verdicts are waiting to be delivered.',
      '{n} Urteile zu Verläufen warten auf die Lieferung.', '{n} veredictos de trazados esperan ser entregados.'
    ],
    tracks1: ['{n} verdict de tracés', '{n} track verdict', '{n} Urteil zu Verläufen', '{n} veredicto de trazados'],
    tracksN: ['{n} verdicts de tracés', '{n} track verdicts', '{n} Urteile zu Verläufen', '{n} veredictos de trazados'],
    // avec un verdict de tracés (masculin en espagnol) : l'accord de la phrase suit, le reste est la phrase des calages
    waitingBothTracks: ['{a} et {b} attendent d’être livrés.', '{a} and {b} are waiting to be delivered.',
      '{a} und {b} warten auf die Lieferung.', '{a} y {b} esperan ser entregados.'
    ],
    inExportBothTracks: ['{a} et {b} dans l’export : ils partiront avec une prochaine mise à jour, une fois contrôlés et intégrés.',
      '{a} and {b} in the export: they will leave with a later update, once checked and integrated.',
      '{a} und {b} im Export: Sie gehen mit einem späteren Update hinaus, sobald sie kontrolliert und integriert sind.',
      '{a} y {b} en la exportación: saldrán con una próxima actualización, una vez controlados e integrados.'
    ],
    tracksInExport1: ['{n} verdict de tracés dans l’export : il partira avec une prochaine mise à jour, une fois contrôlé et intégré.',
      '{n} track verdict in the export: it will leave with a later update, once checked and integrated.',
      '{n} Urteil zu Verläufen im Export: Es geht mit einem späteren Update hinaus, sobald es kontrolliert und integriert ist.',
      '{n} veredicto de trazados en la exportación: saldrá con una próxima actualización, una vez controlado e integrado.'
    ],
    tracksInExportN: [
      '{n} verdicts de tracés dans l’export : ils partiront avec une prochaine mise à jour, une fois contrôlés et intégrés.',
      '{n} track verdicts in the export: they will leave with a later update, once checked and integrated.',
      '{n} Urteile zu Verläufen im Export: Sie gehen mit einem späteren Update hinaus, sobald sie kontrolliert und integriert sind.',
      '{n} veredictos de trazados en la exportación: saldrán con una próxima actualización, una vez controlados e integrados.'
    ],
    listTracks: ['Verdicts de tracés\u202f: {n}', 'Track verdicts: {n}', 'Urteile zu Verläufen: {n}', 'Veredictos de trazados: {n}'],
    // UN seul libellé, stable, quel que soit le contenu : une phrase ou l'aide peuvent le citer
    deliver: ['Livrer mes verdicts', 'Deliver my verdicts', 'Meine Urteile liefern', 'Entregar mis veredictos'],
    listTitle: ['Ce qui sera enregistré dans l’export', 'What will be saved in the export', 'Was im Export gespeichert wird',
      'Lo que se guardará en la exportación'
    ],
    write: ['Enregistrer l’export ({n})', 'Save the export ({n})', 'Export speichern ({n})', 'Guardar la exportación ({n})'],
    listNote: ['L’export est enregistré sur ce poste. Il entre dans la suite après relecture ; rien ne part d’ici.',
      'The export is saved on this computer. It enters the suite after proofreading; nothing leaves from here.',
      'Der Export wird auf diesem Rechner gespeichert. Er gelangt nach der Prüfung in die Suite; von hier geht nichts ab.',
      'La exportación se guarda en este equipo. Entra en la suite tras la revisión; de aquí no sale nada.'
    ],
    saved: ['Export enregistré.', 'Export saved.', 'Export gespeichert.', 'Exportación guardada.'],
    // l'export bloqué par des entrées illisibles ou en double (les mots de l'ergonome, 16/12/2026) : une phrase par fichier en cause
    blockedHead: ['L’export n’a pas été enregistré. Vos calages restent sur ce poste. Signalez-le.',
      'The export was not saved. Your calibrations stay on this computer. Report it.',
      'Der Export wurde nicht gespeichert. Ihre Kalibrierungen bleiben auf diesem Rechner. Melden Sie es.',
      'La exportación no se ha guardado. Sus calibraciones quedan en este equipo. Comuníquelo.'
    ],
    // le plan de livraison qui ne se lit pas : la même forme, le même bloc (les mots de l'ergonome, 16/12/2026)
    planHead: ['Les calages à livrer n’ont pas pu être lus. Vos calages restent sur ce poste. Signalez-le.',
      'The calibrations to deliver could not be read. Your calibrations stay on this computer. Report it.',
      'Die zu liefernden Kalibrierungen konnten nicht gelesen werden. Ihre Kalibrierungen bleiben auf diesem Rechner. Melden Sie es.',
      'Las calibraciones por entregar no se pudieron leer. Sus calibraciones quedan en este equipo. Comuníquelo.'
    ],
    blocked1: ['Dans {where} : {n} entrée illisible ou en double{end}.', 'In {where}: {n} unreadable or duplicate entry{end}.',
      'In {where}: {n} unlesbarer oder doppelter Eintrag{end}.', 'En {where}: {n} entrada ilegible o duplicada{end}.'
    ],
    blockedN: ['Dans {where} : {n} entrées illisibles ou en double{end}.', 'In {where}: {n} unreadable or duplicate entries{end}.',
      'In {where}: {n} unlesbare oder doppelte Einträge{end}.', 'En {where}: {n} entradas ilegibles o duplicadas{end}.'
    ],
    // un fichier non lu : la même forme de ligne que les entrées en cause, le pourquoi à la place du compte
    unreadLine: ['Dans {where} : {why}{end}.', 'In {where}: {why}{end}.', 'In {where}: {why}{end}.', 'En {where}: {why}{end}.'],
    why: {
      absent: ['fichier absent', 'file missing', 'Datei fehlt', 'archivo ausente'],
      unreadable: ['fichier illisible', 'unreadable file', 'Datei nicht lesbar', 'archivo ilegible'],
      'bad-file': ['ce n’est pas un fichier ordinaire', 'not an ordinary file', 'keine gewöhnliche Datei', 'no es un archivo normal'],
      'too-large': ['fichier trop volumineux', 'file too large', 'Datei zu groß', 'archivo demasiado grande']
    },
    blockedWhere: {
      index: ['l’index des cartes', 'the chart index', 'dem Kartenindex', 'el índice de las cartas'],
      verdicts: ['vos verdicts', 'your verdicts', 'Ihren Urteilen', 'sus veredictos'],
      export: ['l’export précédent', 'the previous export', 'dem vorherigen Export', 'la exportación anterior'],
      delivered: ['les calages livrés avec la suite', 'the calibrations delivered with the suite',
        'den mit der Suite gelieferten Kalibrierungen', 'las calibraciones entregadas con la suite'
      ]
    },
    blockedSuite: [' — défaut de la suite', ' — a defect of the suite', ' — ein Fehler der Suite', ' — defecto de la suite'],
    more1: ['et {n} autre', 'and {n} other', 'und {n} weitere', 'y {n} más'],
    moreN: ['et {n} autres', 'and {n} others', 'und {n} weitere', 'y {n} más'],
    // la cause d'un plan qui ne se lit pas est celle du CADRE (ctx.launcher.state : injoignable, occupé, refus, illisible) ; ceci n'est dit que sans aucune réponse du lanceur à lui passer
    bug: ['Les calages à livrer n’ont pas pu être lus : défaut de la page, à signaler.',
      'The calibrations to deliver could not be read: a defect of the page, to be reported.',
      'Die zu liefernden Kalibrierungen konnten nicht gelesen werden: Fehler der Seite, bitte melden.',
      'Las calibraciones por entregar no se pudieron leer: defecto de la página, a comunicar.'
    ],
    failed: ['L’export n’a pas été enregistré.', 'The export was not saved.', 'Der Export wurde nicht gespeichert.',
      'La exportación no se ha guardado.'
    ],
    busy: ['Le lanceur fait un autre travail : l’export n’a pas été enregistré. Recommencez ensuite.',
      'The launcher is doing another job: the export was not saved. Try again afterwards.',
      'Der Launcher erledigt gerade eine andere Aufgabe: Der Export wurde nicht gespeichert. Versuchen Sie es danach erneut.',
      'El lanzador está haciendo otro trabajo: la exportación no se ha guardado. Vuelva a intentarlo después.'
    ],
    // une phrase par raison de refus de l'écriture (liste fermée d'AeroDB : busy est plus haut)
    reasons: {
      'no-repo': ['Ce poste n’a pas le dépôt de la suite : l’export n’a pas été enregistré.',
        'This computer does not hold the suite repository: the export was not saved.',
        'Dieser Rechner hat das Repository der Suite nicht: Der Export wurde nicht gespeichert.',
        'Este equipo no tiene el repositorio de la suite: la exportación no se ha guardado.'
      ],
      'too-large': ['L’export dépasserait la taille permise : il n’a pas été enregistré.',
        'The export would exceed the allowed size: it was not saved.',
        'Der Export würde die zulässige Größe überschreiten: Er wurde nicht gespeichert.',
        'La exportación superaría el tamaño permitido: no se ha guardado.'
      ],
      'bad-file': ['Le fichier de l’export est invalide : il n’a pas été enregistré.', 'The export file is not valid: it was not saved.',
        'Die Exportdatei ist ungültig: Sie wurde nicht gespeichert.', 'El archivo de la exportación no es válido: no se ha guardado.'
      ],
      unwritable: ['Le fichier de l’export ne peut pas être enregistré sur ce poste.',
        'The export file cannot be saved on this computer.',
        'Die Exportdatei kann auf diesem Rechner nicht gespeichert werden.',
        'El archivo de la exportación no se puede guardar en este equipo.'
      ],
      'too-many': ['L’export aurait trop d’entrées : il n’a pas été enregistré.',
        'The export would have too many entries: it was not saved.',
        'Der Export hätte zu viele Einträge: Er wurde nicht gespeichert.',
        'La exportación tendría demasiadas entradas: no se ha guardado.'
      ],
      invalid: ['Une entrée de l’export est invalide : il n’a pas été enregistré.',
        'An entry of the export is not valid: it was not saved.',
        'Ein Eintrag des Exports ist ungültig: Er wurde nicht gespeichert.',
        'Una entrada de la exportación no es válida: no se ha guardado.'
      ],
      unavailable: ['Le lanceur ne répond pas : l’export n’a pas été enregistré.',
        'The launcher does not answer: the export was not saved.',
        'Der Launcher antwortet nicht: Der Export wurde nicht gespeichert.',
        'El lanzador no responde: la exportación no se ha guardado.'
      ],
      nothing: ['Rien à enregistrer : tout ce qui est relu est déjà dans l’export.',
        'Nothing to save: everything proofread is already in the export.',
        'Nichts zu speichern: Alles Geprüfte ist bereits im Export.', 'Nada que guardar: todo lo revisado ya está en la exportación.'
      ]
    },
    // l'action d'une ligne de la liste, en minuscules (« page 2 · calage faux »)
    act: {
      good: ['calage bon', 'good calibration', 'Kalibrierung gut', 'calibración correcta'],
      bad: ['calage faux', 'wrong calibration', 'Kalibrierung falsch', 'calibración errónea'],
      manual: ['calage à la main', 'calibration by hand', 'von Hand kalibriert', 'calibración a mano'],
      'not-a-map': ['page écartée', 'page set aside', 'Seite ausgesondert', 'página descartada']
    },
    // mots d'après le retrait : valables pour un verdict livré comme pour un verdict seulement enregistré (la carte ne dit plus lequel)
    withdraw: ['retrait du verdict ({was})', 'withdrawal of the verdict ({was})', 'Rücknahme des Urteils ({was})',
      'retirada del veredicto ({was})'
    ],
    // une seule clé : {was} est « (verdict remplacé) » quand la carte le nomme, vide sinon
    replace: ['{what}, remplace le verdict livré{was}', '{what}, replaces the delivered verdict{was}',
      '{what}, ersetzt das gelieferte Urteil{was}', '{what}, sustituye al veredicto entregado{was}'
    ]
  },
  // le verdict d'une carte : le mot court de la ligne, le titre de la ligne de fait et sa suite
  delivery: {
    todo: ['à exporter', 'to export', 'zu exportieren', 'por exportar'],
    exported: ['dans l’export', 'in the export', 'im Export', 'en la exportación'],
    delivered: ['livré', 'delivered', 'geliefert', 'entregado'],
    'local-only': ['ce poste seulement', 'this computer only', 'nur dieser Rechner', 'solo este equipo']
  },
  deliveryFact: {
    todo: ['À exporter', 'To export', 'Zu exportieren', 'Por exportar'],
    exported: ['Dans l’export, pas encore dans la suite', 'In the export, not yet in the suite', 'Im Export, noch nicht in der Suite',
      'En la exportación, aún no en la suite'
    ],
    delivered: ['{v} · verdict livré', '{v} · delivered verdict', '{v} · geliefertes Urteil', '{v} · veredicto entregado']
  },
  verdicts: {
    good: ['Calage bon', 'Good calibration', 'Kalibrierung gut', 'Calibración correcta'],
    bad: ['Calage faux', 'Wrong calibration', 'Kalibrierung falsch', 'Calibración errónea'],
    manual: ['Calage à la main', 'Calibration by hand', 'Kalibrierung von Hand', 'Calibración a mano'],
    'not-a-map': ['Page écartée', 'Page set aside', 'Seite ausgesondert', 'Página descartada']
  },
  // le verdict livré : ce qu'il est, puis (seulement si « Caler à la main » est dessiné) ce que le pilote peut faire
  deliveredWhy: ['Livré avec la suite.', 'Delivered with the suite.', 'Mit der Suite geliefert.', 'Entregado con la suite.'],
  deliveredHand: ['Si vous jugez ou calez vous-même, votre verdict passe devant.',
    'If you judge or calibrate it yourself, your verdict comes first.',
    'Wenn Sie selbst urteilen oder kalibrieren, hat Ihr Urteil Vorrang.',
    'Si usted juzga o calibra, su veredicto tiene prioridad.'
  ],
  deliveredAsideWhy: ['Verdict livré avec la suite : ce n’est pas un plan.', 'Verdict delivered with the suite: it is not a map.',
    'Mit der Suite geliefertes Urteil: Es ist kein Plan.', 'Veredicto entregado con la suite: no es un plano.'
  ],
  deliveredAsideHand: ['Si vous la calez vous-même, votre calage passe devant.',
    'If you calibrate it yourself, your calibration comes first.',
    'Wenn Sie sie selbst kalibrieren, hat Ihre Kalibrierung Vorrang.',
    'Si la calibra usted, su calibración tiene prioridad.'
  ],
  // « Retirer le verdict livré » (poste qui livre seulement) : le geste, sa conséquence, l'état du retrait
  withdraw: ['Retirer ce verdict', 'Withdraw this verdict', 'Dieses Urteil zurücknehmen', 'Retirar este veredicto'],
  // un verdict enregistré dans l'export, pas encore livré (SOG-0938)
  withdrawSavedWhy: ['Retiré, il n’entrera pas dans la suite.', 'Once withdrawn, it will not enter the suite.',
    'Zurückgenommen, kommt es nicht in die Suite.', 'Retirado, no entrará en la suite.'
  ],
  withdrawUndo: ['Annuler le retrait', 'Cancel the withdrawal', 'Rücknahme abbrechen', 'Cancelar la retirada'],
  withdrawWhy: ['Au prochain export : chez les testeurs, la carte reviendra à leur propre calage.',
    'With the next export: for the testers, the chart will go back to their own calibration.',
    'Mit dem nächsten Export: Bei den Testern kehrt die Karte zu ihrer eigenen Kalibrierung zurück.',
    'Con la próxima exportación: para los probadores, la carta volverá a su propia calibración.'
  ],
  withdrawRefused: {
    'no-delivered': ['Il n’y a pas de verdict à retirer sur cette carte.', 'There is no verdict to withdraw on this chart.',
      'Auf dieser Karte gibt es kein Urteil zurückzunehmen.', 'No hay ningún veredicto que retirar en esta carta.'
    ],
    'local-verdict': ['Ce verdict remplace un verdict livré : pour en changer, donnez un autre verdict.',
      'This verdict replaces a delivered one: to change it, give another verdict.',
      'Dieses Urteil ersetzt ein geliefertes: Um es zu ändern, geben Sie ein anderes Urteil ab.',
      'Este veredicto sustituye a uno entregado: para cambiarlo, dé otro veredicto.'
    ],
    'export-unread': ['Le verdict n’a pas été retiré : l’export enregistré n’est pas lu sur ce poste. Signalez-le.',
      'The verdict was not withdrawn: the saved export is not read on this computer. Report it.',
      'Das Urteil wurde nicht zurückgenommen: Der gespeicherte Export wird auf diesem Rechner nicht gelesen. Melden Sie es.',
      'El veredicto no se ha retirado: la exportación guardada no se lee en este equipo. Señálelo.'
    ],
    exported: ['Le retrait est déjà dans l’export : on le défait en posant un verdict.',
      'The withdrawal is already in the export: it is undone by giving a verdict.',
      'Die Rücknahme ist bereits im Export: Sie wird durch ein Urteil aufgehoben.',
      'La retirada ya está en la exportación: se deshace poniendo un veredicto.'
    ]
  },
  withdrawWord: {
    todo: ['retrait à exporter', 'withdrawal to export', 'Rücknahme zu exportieren', 'retirada por exportar'],
    exported: ['retrait dans l’export', 'withdrawal in the export', 'Rücknahme im Export', 'retirada en la exportación']
  },
  withdrawFact: {
    todo: ['Retrait à exporter', 'Withdrawal to export', 'Rücknahme zu exportieren', 'Retirada por exportar'],
    exported: ['Retrait dans l’export, pas encore dans la suite', 'Withdrawal in the export, not yet in the suite',
      'Rücknahme im Export, noch nicht in der Suite', 'Retirada en la exportación, aún no en la suite'
    ]
  },
  withdrawSub: ['Verdict retiré : {v}', 'Verdict withdrawn: {v}', 'Urteil zurückgenommen: {v}', 'Veredicto retirado: {v}'],
  // la page demandée par l'adresse n'est pas dans la file de ce poste
  notInQueue: ['La carte demandée n’est pas dans la file de ce poste : voici les cartes de {a}.',
    'The requested chart is not in the queue of this computer: here are the charts of {a}.',
    'Die gewünschte Karte ist nicht in der Warteschlange dieses Rechners: hier sind die Karten von {a}.',
    'La carta pedida no está en la cola de este equipo: estas son las cartas de {a}.'
  ],
  notInQueueNone: ['La carte demandée n’est pas dans la file de ce poste, ni aucune autre carte de {a}.',
    'The requested chart is not in the queue of this computer, nor is any other chart of {a}.',
    'Die gewünschte Karte ist nicht in der Warteschlange dieses Rechners, und auch keine andere Karte von {a}.',
    'La carta pedida no está en la cola de este equipo, ni ninguna otra carta de {a}.'
  ],
  deliveredBehind: ['Un calage livré existe aussi : le vôtre passe devant.', 'A delivered calibration exists too: yours comes first.',
    'Es gibt auch eine gelieferte Kalibrierung: Ihre hat Vorrang.', 'También existe una calibración entregada: la suya tiene prioridad.'
  ],
  notAppliedPrintWhy: ['Votre calage automatique diffère de celui qui a été jugé : le verdict livré n’est pas appliqué.',
    'Your automatic calibration differs from the one that was judged: the delivered verdict is not applied.',
    'Ihre automatische Kalibrierung weicht von der beurteilten ab: Das gelieferte Urteil wird nicht angewendet.',
    'Su calibración automática difiere de la que se juzgó: el veredicto entregado no se aplica.'
  ],
  noAirportWhy: ['Le calage livré n’a pas pu être vérifié : ce terrain n’est pas dans la base de ce poste. Il n’est pas appliqué.',
    'The delivered calibration could not be checked: this airfield is not in the database of this computer. It is not applied.',
    'Die gelieferte Kalibrierung konnte nicht geprüft werden: Dieser Flugplatz ist nicht in der Datenbank dieses Rechners. Sie wird nicht angewendet.',
    'La calibración entregada no se pudo comprobar: este aeródromo no está en la base de este equipo. No se aplica.'
  ],
  tooFarWhy: ['Le calage livré place la carte trop loin de son terrain : il n’est pas appliqué.',
    'The delivered calibration places the chart too far from its airfield: it is not applied.',
    'Die gelieferte Kalibrierung legt die Karte zu weit von ihrem Flugplatz: Sie wird nicht angewendet.',
    'La calibración entregada sitúa la carta demasiado lejos de su aeródromo: no se aplica.'
  ],
  // un verdict du pilote qui reste sur ce poste : une phrase par cause (`localOnly` de la carte), le verdict en paramètre
  localOnlyFact: {
    'not-exportable': [
      '{v}, sur ce poste seulement : ce calage ne peut pas être livré tel quel. Pour le livrer, calez la carte à la main.',
      '{v}, on this computer only: this calibration cannot be delivered as it is. To deliver it, calibrate the chart by hand.',
      '{v}, nur auf diesem Rechner: Diese Kalibrierung kann nicht so geliefert werden. Kalibrieren Sie die Karte von Hand, um sie zu liefern.',
      '{v}, solo en este equipo: esta calibración no se puede entregar tal cual. Para entregarla, calibre la carta a mano.'
    ],
    'no-airport': [
      '{v}, sur ce poste seulement : ce terrain n’est pas dans la base de ce poste, le calage n’a pas pu être vérifié. Il n’est pas livré.',
      '{v}, on this computer only: this airfield is not in the database of this computer, the calibration could not be checked. It is not delivered.',
      '{v}, nur auf diesem Rechner: Dieser Flugplatz ist nicht in der Datenbank dieses Rechners, die Kalibrierung konnte nicht geprüft werden. Sie wird nicht geliefert.',
      '{v}, solo en este equipo: este aeródromo no está en la base de este equipo, la calibración no se pudo comprobar. No se entrega.'
    ],
    'too-far': ['{v}, sur ce poste seulement : ce calage place la carte trop loin de son terrain. Il n’est pas livré.',
      '{v}, on this computer only: this calibration places the chart too far from its airfield. It is not delivered.',
      '{v}, nur auf diesem Rechner: Diese Kalibrierung legt die Karte zu weit von ihrem Flugplatz. Sie wird nicht geliefert.',
      '{v}, solo en este equipo: esta calibración sitúa la carta demasiado lejos de su aeródromo. No se entrega.'
    ]
  },
  otherEditionWhy: ['Votre carte n’est pas de la même édition : le calage livré n’est pas appliqué.',
    'Your chart is not the same edition: the delivered calibration is not applied.',
    'Ihre Karte ist nicht dieselbe Ausgabe: Die gelieferte Kalibrierung wird nicht angewendet.',
    'Su carta no es de la misma edición: la calibración entregada no se aplica.'
  ],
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
  adjustTouch: ['Ajuster la planche : un doigt sur la planche la déplace ; hors d’elle, ou à deux doigts, vous déplacez la vue.',
    'Adjust the chart: one finger on the chart moves it; off it, or with two fingers, you move the view.',
    'Blatt anpassen: ein Finger auf dem Blatt verschiebt es; daneben oder mit zwei Fingern verschieben Sie die Ansicht.',
    'Ajustar la carta: un dedo sobre la carta la mueve; fuera de ella, o con dos dedos, mueve la vista.'
  ],
  adjustHelp: ['Sur la planche : vos gestes la déplacent. Hors de la planche : ils déplacent la vue.',
    'On the chart: your gestures move it. Off the chart: they move the view.',
    'Auf dem Blatt: Ihre Gesten verschieben es. Neben dem Blatt: Sie verschieben die Ansicht.',
    'Sobre la carta: sus gestos la mueven. Fuera de la carta: mueven la vista.'
  ],
  groupMove: ['Déplacer', 'Move', 'Verschieben', 'Mover'],
  groupScale: ['Échelle', 'Scale', 'Maßstab', 'Escala'],
  groupTurn: ['Rotation', 'Rotation', 'Drehung', 'Giro'],
  scaleTurn: ['Échelle 1/{s}, rotation {r}°', 'Scale 1:{s}, rotation {r}°', 'Maßstab 1:{s}, Drehung {r}°', 'Escala 1:{s}, giro {r}°'],
  fromAuto: ['Position initiale : le calage automatique', 'Starting position: the automatic calibration',
    'Ausgangsposition: die automatische Kalibrierung',
    'Posición inicial: la calibración automática'
  ],
  fromPublisher: ['Position initiale : le calage de l’éditeur', 'Starting position: the publisher’s calibration',
    'Ausgangsposition: die Kalibrierung des Herausgebers',
    'Posición inicial: la calibración del editor'
  ],
  fromManual: ['Position initiale : le calage à la main', 'Starting position: the calibration by hand',
    'Ausgangsposition: die Kalibrierung von Hand',
    'Posición inicial: la calibración a mano'
  ],
  fromNothing: ['Position initiale : la planche au centre du terrain', 'Starting position: the chart at the centre of the airfield',
    'Ausgangsposition: das Blatt in der Mitte des Flugplatzes',
    'Posición inicial: la carta en el centro del aeródromo'
  ],
  // le terrain n'est pas dans la base mais les procédures donnent sa piste (la légende dit d'où elle vient)
  fromRunway: ['Position initiale : la planche sur la piste du terrain', 'Starting position: the chart on the runway of the airfield',
    'Ausgangsposition: das Blatt auf der Piste des Flugplatzes',
    'Posición inicial: la carta sobre la pista del aeródromo'
  ],
  // le terrain n'a pas de position dans la base (une hélistation…) : la planche est posée au centre de la vue, que le pilote a amenée sur le terrain
  fromView: ['Position initiale : le centre de la vue. Ce terrain n’a pas de position dans la base.',
    'Starting position: the centre of the view. This airfield has no position in the base.',
    'Ausgangsposition: die Mitte der Ansicht. Dieser Flugplatz hat keine Position in der Datenbasis.',
    'Posición inicial: el centro de la vista. Este aeródromo no tiene posición en la base.'
  ],
  save: ['Enregistrer ce calage', 'Save this calibration', 'Diese Kalibrierung speichern', 'Guardar esta calibración'],
  cancel: ['Annuler', 'Cancel', 'Abbrechen', 'Cancelar'],
  steps: {
    left: ['Déplacer la planche vers la gauche', 'Move the chart left', 'Blatt nach links verschieben',
      'Mover la carta hacia la izquierda'
    ],
    up: ['Déplacer la planche vers le haut', 'Move the chart up', 'Blatt nach oben verschieben', 'Mover la carta hacia arriba'],
    down: ['Déplacer la planche vers le bas', 'Move the chart down', 'Blatt nach unten verschieben', 'Mover la carta hacia abajo'],
    right: ['Déplacer la planche vers la droite', 'Move the chart right', 'Blatt nach rechts verschieben',
      'Mover la carta hacia la derecha'
    ],
    smaller: ['Réduire la planche', 'Shrink the chart', 'Blatt verkleinern', 'Reducir la carta'],
    bigger: ['Agrandir la planche', 'Enlarge the chart', 'Blatt vergrößern', 'Ampliar la carta'],
    ccw: ['Tourner la planche vers la gauche', 'Rotate the chart left', 'Blatt nach links drehen', 'Girar la carta hacia la izquierda'],
    cw: ['Tourner la planche vers la droite', 'Rotate the chart right', 'Blatt nach rechts drehen', 'Girar la carta hacia la derecha']
  },
  // le bouton « i » de la carte (MapLibre le nomme en anglais)
  mapMentions: ['Mentions du fond de carte', 'Base map credits', 'Quellenangaben der Hintergrundkarte', 'Créditos del mapa de fondo'],
  // la légende sous les gestes
  legendRunway: ['Piste', 'Runway', 'Piste', 'Pista'],
  legendHeli: ['Hélistation', 'Heliport', 'Hubschrauberlandeplatz', 'Helipuerto'],
  legendVfr: ['Repères VFR', 'VFR points', 'VFR-Punkte', 'Puntos VFR'],
  // la flèche de la main du tour de piste lue sur la VAC (SOG-0958) : les mots de la Carte (« main du tour de piste », « circuit hand »)
  legendHands: ['Main du tour de piste', 'Circuit hand', 'Platzrundenrichtung', 'Mano del circuito'],
  legendFrame: ['Cadre de la planche : calage refusé', 'Frame of the chart: calibration refused',
    'Rahmen des Blatts: Kalibrierung abgelehnt',
    'Marco de la carta: calibración rechazada'
  ],
  legendPlate: ['La planche, en transparence', 'The chart, see-through', 'Das Blatt, durchscheinend', 'La carta, transparente'],
  // la note après un verdict
  noteGood: ['{t} : vérifiée', '{t}: checked', '{t}: geprüft', '{t}: comprobada'],
  noteBad: ['{t} : calage refusé', '{t}: calibration refused', '{t}: Kalibrierung abgelehnt', '{t}: calibración rechazada'],
  noteManual: ['{t} : calage enregistré', '{t}: calibration saved', '{t}: Kalibrierung gespeichert', '{t}: calibración guardada'],
  noteNotMap: ['{t} : écartée, ce n’est pas un plan', '{t}: set aside, not a map', '{t}: beiseitegelegt, kein Plan',
    '{t}: apartada, no es un plano'
  ],
  undo: ['Annuler', 'Undo', 'Rückgängig', 'Deshacer'],
  // « Retirer ce verdict » quand un verdict plus ancien est dessous : la ligne grise d'avant le geste, puis la note ({v} : le mot court du verdict)
  withdrawBack: {
    export: ['Revient au verdict déjà dans l’export : {v}.', 'Goes back to the verdict already in the export: {v}.',
      'Zurück zum Urteil, das schon im Export steht: {v}.', 'Vuelve al veredicto que ya está en la exportación: {v}.'
    ],
    delivered: ['Revient au verdict livré avec la suite : {v}.', 'Goes back to the verdict shipped with the suite: {v}.',
      'Zurück zum mit der Suite gelieferten Urteil: {v}.', 'Vuelve al veredicto entregado con la suite: {v}.'
    ]
  },
  noteBack: {
    export: ['{t} : revenu au verdict déjà dans l’export, {v}.', '{t}: back to the verdict already in the export, {v}.',
      '{t}: zurück zum Urteil, das schon im Export steht, {v}.', '{t}: de vuelta al veredicto que ya está en la exportación, {v}.'
    ],
    delivered: ['{t} : revenu au verdict livré avec la suite, {v}.', '{t}: back to the verdict shipped with the suite, {v}.',
      '{t}: zurück zum mit der Suite gelieferten Urteil, {v}.', '{t}: de vuelta al veredicto entregado con la suite, {v}.'
    ]
  },
  // le verdict sur les tracés trouvés par le lecteur (SOG-0960) : deux gestes, la phrase quand leur calque est décoché, la note de ce qui est écrit
  // le titre du bloc, le même dans tous les états ; le calque de la légende garde son libellé à lui (legendFound)
  tracksTitle: ['Tracés trouvés par le lecteur', 'Tracks found by the reader', 'Vom Leser gefundene Verläufe',
    'Trazados encontrados por el lector'
  ],
  // le verdict des tracés qui ne vaut plus pour les tracés d'aujourd'hui (`tracksWhy` de la carte : `changed` = d'autres tracés, `old` = un mot d'avant l'empreinte) ; {w} = ce qu'il disait
  tracksChanged: ['Les tracés ont changé depuis votre verdict ({w}) : jugez de nouveau.',
    'The tracks have changed since your verdict ({w}): judge again.',
    'Die Verläufe haben sich seit Ihrem Urteil geändert ({w}): Urteilen Sie erneut.',
    'Los trazados han cambiado desde su veredicto ({w}): juzgue de nuevo.'
  ],
  tracksOld: ['Verdict ancien ({w}) : jugez de nouveau.', 'Old verdict ({w}): judge again.', 'Altes Urteil ({w}): Urteilen Sie erneut.',
    'Veredicto antiguo ({w}): juzgue de nuevo.'
  ],
  tracksWasGood: ['tracés bons', 'tracks good', 'Verläufe gut', 'trazados correctos'],
  tracksWasBad: ['tracés faux', 'tracks wrong', 'Verläufe falsch', 'trazados erróneos'],
  tracksGood: ['Tracés bons', 'Tracks good', 'Verläufe gut', 'Trazados correctos'],
  tracksBad: ['Tracés faux', 'Tracks wrong', 'Verläufe falsch', 'Trazados erróneos'],
  tracksNeedLayer: ['Cochez « {l} » pour juger les tracés.', 'Tick “{l}” to judge the tracks.',
    'Aktivieren Sie „{l}“, um die Verläufe zu beurteilen.',
    'Marque «{l}» para juzgar los trazados.'
  ],
  noteTracksGood: ['{t} : tracés bons', '{t}: tracks good', '{t}: Verläufe gut', '{t}: trazados correctos'],
  noteTracksBad: ['{t} : tracés faux', '{t}: tracks wrong', '{t}: Verläufe falsch', '{t}: trazados erróneos'],
  noteWithdrawn: ['{t} : verdict retiré', '{t}: verdict withdrawn', '{t}: Urteil entfernt', '{t}: veredicto retirado'],
  undone: ['{t} : verdict annulé', '{t}: verdict undone', '{t}: Urteil zurückgenommen', '{t}: veredicto anulado'],
  // refus et états : jamais muets
  reading: ['Lecture des cartes…', 'Reading the charts…', 'Karten werden gelesen…', 'Leyendo las cartas…'],
  // « Lire les cartes » : le geste de Données › Procédures ; {go} est le lien vers ce panneau (?app=maintenance#data?source=charts), jamais une parenthèse
  // les cartes gardées sur ce poste et pas encore lues (l'ergonome, 19 déc. 2026) : jamais « lancez Lire les cartes » pour une carte cliquée, elle est lue tout de suite
  kept: {
    one: ['{n} carte sur ce poste, pas encore lue.', '{n} chart on this computer, not read yet.',
      '{n} Karte auf diesem Rechner, noch nicht gelesen.',
      '{n} carta en este equipo, aún sin leer.'
    ],
    many: ['{n} cartes sur ce poste ; aucune n’est encore lue.', '{n} charts on this computer; none has been read yet.',
      '{n} Karten auf diesem Rechner; keine wurde bisher gelesen.', '{n} cartas en este equipo; ninguna se ha leído aún.'
    ],
    moreOne: ['{n} autre carte du poste pas encore lue.', '{n} other chart of this computer not read yet.',
      '{n} weitere Karte dieses Rechners noch nicht gelesen.', '{n} otra carta de este equipo aún sin leer.'
    ],
    moreMany: ['{n} autres cartes du poste pas encore lues.', '{n} other charts of this computer not read yet.',
      '{n} weitere Karten dieses Rechners noch nicht gelesen.', '{n} otras cartas de este equipo aún sin leer.'
    ],
    none: ['Aucune carte sur ce poste. Ouvrez-en une depuis la Carte : elle est gardée et lue tout de suite.',
      'No chart on this computer. Open one from the Map: it is kept and read right away.',
      'Keine Karte auf diesem Rechner. Öffnen Sie eine in der Karte: Sie wird sofort gespeichert und gelesen.',
      'Ninguna carta en este equipo. Abra una desde el Mapa: se guarda y se lee enseguida.'
    ],
    // la relecture d'une carte sans boîte quand le lanceur finit un autre travail (l'ergonome, 19 déc. 2026 : ses mots)
    waiting: ['Le lanceur finit un autre travail\u202f: cette carte sera lue ensuite.',
      'The launcher is finishing another job: this chart will be read afterwards.',
      'Der Launcher beendet noch eine andere Aufgabe: Diese Karte wird danach gelesen.',
      'El lanzador está terminando otro trabajo: esta carta se leerá después.'
    ],
    // la relecture de l'ouverture quand le lanceur est pris : elle ne l'attend pas (mots à valider par l'ergonome)
    busy: ['Le lanceur fait un autre travail\u202f: cette carte n’a pas été relue.',
      'The launcher is busy with another job: this chart has not been read again.',
      'Der Launcher ist mit einer anderen Aufgabe beschäftigt: Diese Karte wurde nicht erneut gelesen.',
      'El lanzador está ocupado con otro trabajo: esta carta no se ha vuelto a leer.'
    ],
    openMap: ['Ouvrir la Carte', 'Open the Map', 'Karte öffnen', 'Abrir el Mapa'],
    cut: ['et {n} autres', 'and {n} more', 'und {n} weitere', 'y {n} más']
  },
  // la lecture des cartes de ce poste tourne (AeroDB.chartsLocal().reading) : les mots de la Carte (TX.adChReading de modules/maps/texts.js), recopiés (cas L1423)
  absentReading: ['Lecture des cartes de ce poste en cours.', 'The charts of this workstation are being read.',
    'Die Karten dieses Rechners werden gelesen.',
    'Lectura de las cartas de este equipo en curso.'
  ],
  goProcedures: ['Données › Procédures', 'Data › Procedures', 'Daten › Verfahren', 'Datos › Procedimientos'],
  // une page dont la lecture a échoué : UN état, un mot (la phrase de la zone du dessin, celle de la ligne et celle du bloc disent « lecture échouée ») ; la cause est dite dans la zone du dessin
  readFailedWord: ['lecture échouée', 'reading failed', 'Lesen fehlgeschlagen', 'lectura fallida'],
  readFailedWhy: ['lecture échouée', 'reading failed', 'Lesen fehlgeschlagen', 'lectura fallida'],
  busy: ['Le lanceur fait un autre travail. La liste des cartes se lira ensuite.',
    'The launcher is doing another job. The chart list will be read afterwards.',
    'Der Launcher erledigt gerade eine andere Aufgabe. Die Kartenliste wird danach gelesen.',
    'El lanzador está haciendo otro trabajo. La lista de cartas se leerá después.'
  ],
  unavailable: ['La liste des cartes n’a pas pu être lue.', 'The chart list could not be read.',
    'Die Kartenliste konnte nicht gelesen werden.',
    'No se ha podido leer la lista de cartas.'
  ],
  // l'API chargée n'a pas la file : des versions mêlées (mots de l'ergonome, 16/12/2026) ; la phrase, « Recharger » (le mot du cartouche du cadre), puis en gris
  versionMismatch: ['Cette page est plus récente que le reste de l’application chargée sur ce poste.',
    'This page is newer than the rest of the application loaded on this computer.',
    'Diese Seite ist neuer als der Rest der auf diesem Rechner geladenen Anwendung.',
    'Esta página es más reciente que el resto de la aplicación cargada en este equipo.'
  ],
  reload: ['Recharger', 'Reload', 'Neu laden', 'Recargar'],
  reloadStill: ['Si ce message reste après le rechargement, signalez-le.', 'If this message stays after reloading, report it.',
    'Bleibt diese Meldung nach dem Neuladen, melden Sie sie.', 'Si este mensaje sigue después de recargar, comuníquelo.'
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
    noPainter: ['Les tracés de cette carte ne peuvent pas encore être dessinés.', 'The tracks of this chart cannot be drawn yet.',
      'Die Verläufe dieser Karte können noch nicht gezeichnet werden.', 'Los trazados de esta carta aún no se pueden dibujar.'
    ]
  },
  // le calque des tracés lus du dessin, et sa ligne grise (mots de l'ergonome, 16/12/2026)
  legendTraces: ['Tracés relus de cette carte', 'Reviewed tracks of this chart', 'Geprüfte Verläufe dieses Blatts',
    'Trazados revisados de esta carta'
  ],
  legendNoTraces: ['Tracés relus de cette carte : aucun.', 'Reviewed tracks of this chart: none.',
    'Geprüfte Verläufe dieses Blatts: keine.',
    'Trazados revisados de esta carta: ninguno.'
  ],
  legendTracesLost: ['Tracés relus de cette carte : pas reçus du lanceur.',
    'Reviewed tracks of this chart: not received from the launcher.', 'Geprüfte Verläufe dieses Blatts: nicht vom Launcher erhalten.',
    'Trazados revisados de esta carta: no recibidos del lanzador.'
  ],
  tracesOrigin: ['Placés avec le calage d’origine de la carte, pas avec le vôtre.',
    'Placed with the original calibration of the chart, not with yours.',
    'Mit der ursprünglichen Kalibrierung der Karte platziert, nicht mit Ihrer.',
    'Situados con la calibración original de la carta, no con la suya.'
  ],
  legendNoRunway: ['Piste : aucun seuil dans la base pour ce terrain.', 'Runway: no threshold in the database for this airfield.',
    'Piste: keine Schwelle in der Datenbasis für diesen Flugplatz.', 'Pista: ningún umbral en la base para este aeródromo.'
  ],
  legendNoGround: ['Sol : pas lu pour ce terrain. Sur la {map}, ouvrez la fiche du terrain, puis « Sol ».',
    'Ground: not read for this airfield. On the {map}, open the aerodrome sheet, then “Ground”.',
    'Boden: für diesen Flugplatz nicht gelesen. Öffnen Sie auf der {map} das Flugplatzblatt, dann „Boden“.',
    'Suelo: no leído para este aeródromo. En el {map}, abra la ficha del aeródromo y luego «Suelo».'
  ],
  mapWord: ['Carte', 'Map', 'Karte', 'Mapa'],
  legendNoProcs: ['Procédures du terrain : aucune lue pour ce terrain.', 'Procedures of the airfield: none read for this airfield.',
    'Verfahren des Flugplatzes: für diesen Flugplatz keine gelesen.', 'Procedimientos del aeródromo: ninguno leído para este aeródromo.'
  ],
  // les tracés que le lecteur a trouvés et que personne n'a relus (mots de l'ergonome, 16/12/2026)
  // « relu » est le mot du lot de l'atelier, « jugé » celui du pilote (l'ergonome, 21 déc. 2026) : l'état se dit sur la ligne, un état par ligne
  legendFound: ['Tracés trouvés par le lecteur, à juger', 'Tracks found by the reader, to judge',
    'Vom Leser gefundene Verläufe, zu beurteilen', 'Trazados encontrados por el lector, por juzgar'
  ],
  legendFoundGood: ['Tracés trouvés par le lecteur, jugés bons', 'Tracks found by the reader, judged good',
    'Vom Leser gefundene Verläufe, als gut beurteilt', 'Trazados encontrados por el lector, juzgados correctos'
  ],
  legendFoundBad: ['Tracés trouvés par le lecteur, jugés faux', 'Tracks found by the reader, judged wrong',
    'Vom Leser gefundene Verläufe, als falsch beurteilt', 'Trazados encontrados por el lector, juzgados erróneos'
  ],
  legendNoFound: ['Tracés trouvés par le lecteur : aucun.', 'Tracks found by the reader: none.',
    'Vom Leser gefundene Verläufe: keine.', 'Trazados encontrados por el lector: ninguno.'
  ],
  legendFoundNotKept: ['Tracés trouvés par le lecteur : pas gardés pour cette carte.',
    'Tracks found by the reader: not kept for this chart.', 'Vom Leser gefundene Verläufe: für diese Karte nicht aufbewahrt.',
    'Trazados encontrados por el lector: no conservados para esta carta.'
  ],
  legendFoundLost: ['Tracés trouvés par le lecteur : pas reçus du lanceur.',
    'Tracks found by the reader: not received from the launcher.', 'Vom Leser gefundene Verläufe: nicht vom Launcher erhalten.',
    'Trazados encontrados por el lector: no recibidos del lanzador.'
  ],
  foundFollows: ['Ils suivent la planche : ils montrent la lecture, pas le calage.',
    'They follow the chart: they show the reading, not the calibration.',
    'Sie folgen dem Blatt: Sie zeigen das Gelesene, nicht die Kalibrierung.',
    'Siguen a la carta: muestran la lectura, no la calibración.'
  ],
  plateReading: ['Lecture de la planche…', 'Reading the chart…', 'Blatt wird gelesen…', 'Leyendo la carta…'],
  // des cartes que le contrôle de la file a écartées (`cardsDropped` d'AeroDB) : leur calage est illisible
  droppedOne: ['{n} carte écartée de la file : son calage est illisible.',
    '{n} chart left out of the queue: its calibration is unreadable.',
    '{n} Karte aus der Liste ausgeschlossen: Ihre Kalibrierung ist unlesbar.',
    '{n} carta excluida de la lista: su calibración es ilegible.'
  ],
  droppedMany: ['{n} cartes écartées de la file : leur calage est illisible.',
    '{n} charts left out of the queue: their calibration is unreadable.',
    '{n} Karten aus der Liste ausgeschlossen: Ihre Kalibrierung ist unlesbar.',
    '{n} cartas excluidas de la lista: su calibración es ilegible.'
  ],
  // l'aide de calage : les points de la base sous la planche (SID, STAR, approches) ; les mots de la légende et les phrases vraies quand rien n'est montré
  legendAids: ['Aides radio et points', 'Radio aids and points', 'Funknavigationshilfen und Punkte', 'Ayudas radio y puntos'],
  legendProcs: ['Procédures du terrain', 'Procedures of the airfield', 'Verfahren des Flugplatzes', 'Procedimientos del aeródromo'],
  // le choix sous la case « Procédures du terrain » (mots de l'ergonome, 18/12/2026) : celles de la page que l'index relie, ou toutes
  procMode: {
    label: ['Procédures à montrer', 'Procedures to show', 'Anzuzeigende Verfahren', 'Procedimientos que mostrar'],
    card: ['De cette carte', 'Of this chart', 'Dieser Karte', 'De esta carta'],
    all: ['Toutes', 'All', 'Alle', 'Todas']
  },
  legendProcsNone: ['Aucune procédure reliée à cette carte : le calque les montre toutes.',
    'No procedure linked to this chart: the layer shows them all.',
    'Kein Verfahren mit dieser Karte verknüpft: Die Ebene zeigt alle.',
    'Ningún procedimiento vinculado a esta carta: la capa los muestra todos.'
  ],
  legendAirspaces: ['Espaces aériens', 'Airspaces', 'Lufträume', 'Espacios aéreos'],
  legendRoutes: ['Routes', 'Routes', 'Flugstrecken', 'Rutas'],
  aidsNotes: {
    noAirfield: ['Ce terrain n’est pas dans la base de ce poste : pas de points de la base pour aider à caler.',
      'This airfield is not in the database of this computer: no points of the base to help calibrate.',
      'Dieser Flugplatz ist nicht in der Datenbank dieses Rechners: keine Punkte der Datenbasis als Hilfe beim Kalibrieren.',
      'Este aeródromo no está en la base de este equipo: no hay puntos de la base que ayuden a calibrar.'
    ],
    // la piste ne se lit pas au même endroit que les points : la table des pistes des procédures (aerodb runways), pas la base des terrains
    noAirfieldRunway: [
      'Ce terrain n’est pas dans la base de ce poste : pas de points de la base pour aider à caler. La piste dessinée vient des procédures du terrain.',
      'This airfield is not in the database of this computer: no points of the base to help calibrate. The runway drawn comes from the procedures of the airfield.',
      'Dieser Flugplatz ist nicht in der Datenbank dieses Rechners: keine Punkte der Datenbasis als Hilfe beim Kalibrieren. Die gezeichnete Piste stammt aus den Verfahren des Flugplatzes.',
      'Este aeródromo no está en la base de este equipo: no hay puntos de la base que ayuden a calibrar. La pista dibujada procede de los procedimientos del aeródromo.'
    ],
    noPainter: ['Les points de la base ne peuvent pas encore être dessinés sous la planche.',
      'The points of the base cannot yet be drawn under the chart.',
      'Die Punkte der Datenbasis können noch nicht unter dem Blatt gezeichnet werden.',
      'Los puntos de la base aún no se pueden dibujar bajo la carta.'
    ],
    none: ['La base n’a ni aide radio, ni point, ni procédure à montrer ici.',
      'The base has no radio aid, point or procedure to show here.',
      'Die Datenbasis hat hier keine Funkhilfe, keinen Punkt und kein Verfahren zu zeigen.',
      'La base no tiene aquí ninguna ayuda radio, punto ni procedimiento que mostrar.'
    ],
    unread: ['Les points de la base ne se lisent pas pour l’instant.', 'The points of the base cannot be read for now.',
      'Die Punkte der Datenbasis lassen sich im Moment nicht lesen.', 'Los puntos de la base no se pueden leer por ahora.'
    ]
  },
  // la liste vide sous la puce choisie, un filtre posé : où sont les cartes (le nom de la puce y mène)
  // (le nom de la puce est un lien dans la phrase : sans guillemets)
  emptyQ: ['Aucune carte de {q} sous {chip}.', 'No chart of {q} under {chip}.', 'Keine Karte von {q} unter {chip}.',
    'Ninguna carta de {q} en {chip}.'
  ],
  emptyType: ['Aucune carte de ce type sous {chip}.', 'No chart of this type under {chip}.', 'Keine Karte dieses Typs unter {chip}.',
    'Ninguna carta de este tipo en {chip}.'
  ],
  emptyAny: ['Aucune carte sous {chip}.', 'No chart under {chip}.', 'Keine Karte unter {chip}.', 'Ninguna carta en {chip}.'],
  emptyElsewhere: ['{n} sous {chip}.', '{n} under {chip}.', '{n} unter {chip}.', '{n} en {chip}.'],
  // sans position du terrain dans la base ni vue ouverte : pas d'ajustement
  noPosition: ['Position du terrain inconnue de la base.', 'The position of the airfield is unknown to the base.',
    'Die Position des Flugplatzes ist der Datenbasis unbekannt.', 'La posición del aeródromo es desconocida en la base.'
  ],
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
  // un verdict refusé pour une cause que le lanceur a dite (le code du refus) ; la cause d'un lanceur occupé, injoignable… est celle du CADRE (ctx.launcher.state)
  verdictRefused: {
    'too-many': ['Le fichier des verdicts de ce poste est plein : le verdict n’a pas été enregistré.',
      'The verdict file of this computer is full: the verdict was not saved.',
      'Die Urteilsdatei dieses Rechners ist voll: Das Urteil wurde nicht gespeichert.',
      'El archivo de veredictos de este equipo está lleno: el veredicto no se ha guardado.'
    ],
    'too-large': ['Le fichier des verdicts de ce poste est trop gros : le verdict n’a pas été enregistré.',
      'The verdict file of this computer is too large: the verdict was not saved.',
      'Die Urteilsdatei dieses Rechners ist zu groß: Das Urteil wurde nicht gespeichert.',
      'El archivo de veredictos de este equipo es demasiado grande: el veredicto no se ha guardado.'
    ],
    'bad-file': ['Le fichier des verdicts de ce poste est refusé (un lien, ou un contenu illisible) : le verdict n’a pas été enregistré.',
      'The verdict file of this computer is refused (a link, or unreadable content): the verdict was not saved.',
      'Die Urteilsdatei dieses Rechners wird abgelehnt (ein Link oder unlesbarer Inhalt): Das Urteil wurde nicht gespeichert.',
      'El archivo de veredictos de este equipo se rechaza (un enlace o un contenido ilegible): el veredicto no se ha guardado.'
    ],
    unwritable: ['Le fichier des verdicts de ce poste ne peut pas être écrit : le verdict n’a pas été enregistré.',
      'The verdict file of this computer cannot be written: the verdict was not saved.',
      'Die Urteilsdatei dieses Rechners kann nicht geschrieben werden: Das Urteil wurde nicht gespeichert.',
      'El archivo de veredictos de este equipo no se puede escribir: el veredicto no se ha guardado.'
    ],
    // le verdict des tracés qui vient avec la suite ne se retire pas (charts_tracks.py : `delivered`) ; on en change en donnant l'autre verdict
    delivered: ['Ce verdict est livré avec la suite : il ne se retire pas. Pour en changer, donnez l’autre verdict.',
      'This verdict comes with the suite: it cannot be withdrawn. To change it, give the other verdict.',
      'Dieses Urteil wird mit der Suite geliefert: Es lässt sich nicht zurücknehmen. Um es zu ändern, geben Sie das andere Urteil ab.',
      'Este veredicto viene con la suite: no se puede retirar. Para cambiarlo, dé el otro veredicto.'
    ],
    unreadable: [
      'Le lanceur a répondu, mais sa réponse n’a pas pu être lue : le verdict a peut-être été enregistré. La liste est à relire.',
      'The launcher answered, but its answer could not be read: the verdict may have been saved. The list is to be read again.',
      'Der Launcher hat geantwortet, aber seine Antwort konnte nicht gelesen werden: Das Urteil wurde möglicherweise gespeichert. Die Liste ist neu zu lesen.',
      'El lanzador respondió, pero su respuesta no se pudo leer: es posible que el veredicto se haya guardado. La lista debe leerse de nuevo.'
    ]
  },
  // sans réponse du lanceur à lire (et sans code de refus) : ce n'est pas le lanceur, c'est un défaut de la page
  verdictBug: ['Le verdict n’a pas été enregistré : défaut de la page, à signaler.',
    'The verdict was not saved: a defect of the page, to be reported.',
    'Das Urteil wurde nicht gespeichert: Fehler der Seite, bitte melden.',
    'El veredicto no se ha guardado: defecto de la página, a comunicar.'
  ],
  // le nom de la demande en attente (« En attente : … ») quand plusieurs verdicts attendent le lanceur
  heldMany: ['{n} verdicts', '{n} verdicts', '{n} Urteile', '{n} veredictos'],
  writeBusy: ['Le lanceur fait un autre travail : le verdict n’a pas été enregistré. Recommencez ensuite.',
    'The launcher is doing another job: the verdict was not saved. Try again afterwards.',
    'Der Launcher erledigt gerade eine andere Aufgabe: Das Urteil wurde nicht gespeichert. Versuchen Sie es danach erneut.',
    'El lanzador está haciendo otro trabajo: el veredicto no se ha guardado. Vuelva a intentarlo después.'
  ]
};
