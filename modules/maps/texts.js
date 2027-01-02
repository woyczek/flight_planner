// Carte V3 — textes de l'interface, quatre langues [fr, en, de, es] (modules/maps/SPEC.md § 4 : tout texte passe par
// ctx.t ; les libellés de données — codes, noms, niveaux — ne se traduisent pas). Lignes lues par clé dans tous les
// fichiers du module ; aucune n'est composée ailleurs.
import {
  VISUAL_WORD
} from '../../frame/lib/kept_charts.js';
export const TX = {
  title: ['Carte', 'Map', 'Karte', 'Mapa'],
  edit: ['Modifier la route', 'Edit the route', 'Route bearbeiten', 'Editar la ruta'],
  fit: ['Recentrer', 'Recentre', 'Zentrieren', 'Recentrar'],
  // un vol de Carburant sans points de route (en ligne la route ne se calcule jamais) : la Carte trace la ligne droite départ → arrivée et le dit ;
  // sans départ ou sans arrivée (devis sur une distance seule) : pas de carte du vol, et elle le dit
  direct: ['Route en ligne droite.', 'Straight-line route.', 'Route in gerader Linie.', 'Ruta en línea recta.'],
  directGo: ['Calculer la route dans Carburant', 'Calculate the route in Fuel', 'Route in Kraftstoff berechnen',
    'Calcular la ruta en Combustible'
  ],
  posUnknown: ['Position de {c} inconnue\u202f: la route ne peut pas être dessinée.',
    'Position of {c} unknown: the route cannot be drawn.', 'Position von {c} unbekannt: Die Route kann nicht gezeichnet werden.',
    'Posición de {c} desconocida: no se puede dibujar la ruta.'
  ],
  noEnds: ['Départ ou arrivée manquant\u202f: indiquez-les dans Carburant.', 'Departure or arrival missing: enter them in Fuel.',
    'Abflug oder Ankunft fehlt: in Kraftstoff angeben.', 'Falta la salida o la llegada: indíquelas en Combustible.'
  ],
  noFlight: ['Aucun vol prévu : préparez-le dans Carburant.', 'No planned flight: prepare it in Fuel.',
    'Kein geplanter Flug: im Kraftstoff vorbereiten.', 'Ningún vuelo previsto: prepárelo en Combustible.'
  ],
  toFuel: ['Ouvrir Carburant', 'Open Fuel', 'Kraftstoff öffnen', 'Abrir Combustible'],
  // sous le bloc de la base absente (aerodb.baseAbsent), sa conséquence sur la Carte
  routeOnly: ['La carte ne montre que la route.', 'The map shows the route only.', 'Die Karte zeigt nur die Route.',
    'El mapa solo muestra la ruta.'
  ],
  // trois états de la base, jamais confondus : en cours de chargement, accès aux données non réglé sur cet appareil (elle n'est
  // pas accessible d’ici), aucune base (le bloc commun d’AeroDB, baseAbsent : screen.js)
  reading: ['Lecture de {n} zone(s)…', 'Reading {n} zone(s)…', '{n} Zone(n) werden gelesen…', 'Leyendo {n} zona(s)…'],
  readFailed: ['{n} zone(s) n’ont pas pu être lues : nouvelle tentative dans {s} s',
    '{n} zone(s) could not be read: trying again in {s} s', '{n} Zone(n) konnten nicht gelesen werden: neuer Versuch in {s} s',
    '{n} zona(s) no se pudieron leer: nuevo intento en {s} s'
  ],
  loading: ['Base aéronautique en cours de chargement{z}…', 'Aeronautical database loading{z}…',
    'Luftfahrtdatenbank wird geladen{z}…', 'Base aeronáutica cargándose{z}…'
  ],
  noAccess: ['Accès aux données non réglé sur cet appareil : la carte ne montre que la route.',
    'Data access not set on this device: the map shows the route only.',
    'Datenzugriff auf diesem Gerät nicht eingerichtet: die Karte zeigt nur die Route.',
    'Acceso a los datos no configurado en este dispositivo: el mapa solo muestra la ruta.'
  ],
  toAccess: ['Réglages', 'Settings', 'Einstellungen', 'Ajustes'],
  noZone: ['Hors ligne, sans les données de cette zone : gardez-la dans Réglages › Données hors ligne.',
    'Offline, without this zone’s data: keep it in Settings › Offline data.',
    'Offline, ohne die Daten dieser Zone: unter Einstellungen › Offline-Daten behalten.',
    'Sin conexión y sin los datos de esta zona: guárdela en Ajustes › Datos sin conexión.'
  ],
  toSettings: ['Données hors ligne', 'Offline data', 'Offline-Daten', 'Datos sin conexión'],
  plain: ['Fond de carte indisponible : fond uni.', 'Base map unavailable: plain background.',
    'Hintergrundkarte nicht verfügbar: einfarbiger Hintergrund.', 'Mapa de fondo no disponible: fondo liso.'
  ],
  ttlProfile: ['Profil', 'Profile', 'Profil', 'Perfil'],
  ttlCorr: ['autour du vol', 'around the flight', 'rund um den Flug', 'alrededor del vuelo'],
  corrSub: ['sinon toute la vue', 'otherwise the whole view', 'sonst die ganze Ansicht', 'si no, toda la vista'],
  lgCorr: ['Autour du vol seulement : hors du couloir du vol, rien n’est lu — zoomez ou décochez-la dans Couches',
    'Around the flight only: outside the flight’s corridor nothing is read — zoom in or untick it in Layers',
    'Nur rund um den Flug: außerhalb des Flugkorridors wird nichts gelesen — zoomen Sie oder entfernen Sie den Haken unter Ebenen',
    'Solo alrededor del vuelo: fuera del corredor del vuelo no se lee nada — acérquese o desmárquela en Capas'
  ],
  lgCorrWide: ['Vue de plus de 3 000 NM : seulement autour du vol — zoomez pour tout voir',
    'View wider than 3,000 NM: around the flight only — zoom in to see everything',
    'Ansicht breiter als 3 000 NM: nur rund um den Flug — zoomen Sie, um alles zu sehen',
    'Vista de más de 3 000 NM: solo alrededor del vuelo — acérquese para verlo todo'
  ],
  ttlWeather: ['Météo', 'Weather', 'Wetter', 'Meteo'],
  stPlanned: ['vol prévu', 'planned flight', 'geplanter Flug', 'vuelo previsto'],
  stFlying: ['vol en cours', 'flight in progress', 'Flug läuft', 'vuelo en curso'],
  summary: ['{dep} → {arr}', '{dep} → {arr}', '{dep} → {arr}', '{dep} → {arr}'],
  altn: ['dégagement {a}', 'alternate {a}', 'Ausweichflugplatz {a}', 'alternativa {a}'],
  dist: ['{d} NM', '{d} NM', '{d} NM', '{d} NM'],
  // SOG-0928 : le plan de navigation sous le profil (nav_view.js) ; maquette 6 validée par l'utilisateur le 13 déc. 2026
  navTitle: ['Plan de navigation', 'Navigation log', 'Navigationsplan', 'Plan de navegación'],
  // l'ergonome, 14 déc. 2026 : une puce grisée dit pourquoi (sheet_view.js offWhy)
  navPhaseWind: ['Montée et descente : vent non appliqué aux temps ni à la vitesse sol.',
    'Climb and descent: wind not applied to the times nor to the ground speed.',
    'Steig- und Sinkflug: Wind weder auf die Zeiten noch auf die Grundgeschwindigkeit angewendet.',
    'Ascenso y descenso: viento no aplicado a los tiempos ni a la velocidad respecto al suelo.'
  ],
  navOff: ['Plan de navigation : calculez d’abord le devis dans Carburant.', 'Navigation log: compute the quote in Fuel first.',
    'Navigationsplan: zuerst die Kalkulation in Kraftstoff berechnen.',
    'Plan de navegación: calcule primero el presupuesto en Combustible.'
  ],
  navTo: ['Vers', 'To', 'Nach', 'Hacia'],
  navCapMag: ['Cap mag.', 'Mag. hdg', 'MH', 'Rumbo mag.'],
  navCapTrue: ['Cap vrai', 'True hdg', 'RH', 'Rumbo verd.'],
  navVi: ['Vi', 'IAS', 'IAS', 'VI'],
  navTime: ['Temps', 'Time', 'Zeit', 'Tiempo'],
  navTotal: ['Total', 'Total', 'Gesamt', 'Total'],
  // la dernière colonne du plan, celle du brief de Carburant (« MORA ft », brief_view.js navCols)
  navMoraCol: ['MORA ft', 'MORA ft', 'MORA ft', 'MORA ft'],
  navRv: ['Rv', 'TT', 'rwK', 'Rv'],
  navRm: ['Rm', 'MT', 'mwK', 'Rm'],
  navVv: ['Vv', 'TAS', 'TAS', 'Vv'],
  navVs: ['Vs', 'GS', 'GS', 'Vs'],
  navCum: ['cumul', 'total', 'kumuliert', 'acumulado'],
  navFact: ['Cap corrigé du vent prévu à l’heure de passage. Vi calculée de la vitesse vraie du plan de vol.',
    'Heading corrected for the wind forecast at the time of passage. IAS computed from the flight plan’s true airspeed.',
    'Steuerkurs mit dem für die Überflugzeit vorhergesagten Wind korrigiert. IAS aus der wahren Eigengeschwindigkeit des Flugplans berechnet.',
    'Rumbo corregido del viento previsto a la hora de paso. VI calculada a partir de la velocidad verdadera del plan de vuelo.'
  ],
  navViFact: ['Vi calculée de la vitesse vraie du plan de vol.', 'IAS computed from the flight plan’s true airspeed.',
    'IAS aus der wahren Eigengeschwindigkeit des Flugplans berechnet.',
    'VI calculada a partir de la velocidad verdadera del plan de vuelo.'
  ],
  navNoWind: ['Vent inconnu : le cap est la route magnétique, sans correction ; la vitesse sol est la vitesse vraie.',
    'Wind unknown: the heading is the magnetic track, uncorrected; the ground speed is the true airspeed.',
    'Wind unbekannt: der Steuerkurs ist der missweisende Kurs, ohne Korrektur; die Grundgeschwindigkeit ist die wahre Eigengeschwindigkeit.',
    'Viento desconocido: el rumbo es la ruta magnética, sin corrección; la velocidad respecto al suelo es la velocidad verdadera.'
  ],
  navNoMag: ['Déclinaison inconnue ici : caps et routes vrais, sans correction de la déclinaison.',
    'Magnetic variation unknown here: true headings and tracks, without variation.',
    'Missweisung hier unbekannt: rechtweisende Steuerkurse und Kurse, ohne Missweisung.',
    'Declinación desconocida aquí: rumbos y rutas verdaderos, sin corrección de la declinación.'
  ],
  navWhyClimb: ['Vi de montée : absente de la fiche de l’aéronef ; temps calculé à {v} kt, {src}.',
    'Climb IAS: not in the aircraft sheet; time computed at {v} kt, {src}.',
    'Steig-IAS: nicht im Luftfahrzeugblatt; Zeit mit {v} kt berechnet, {src}.',
    'VI de ascenso: ausente de la ficha de la aeronave; tiempo calculado a {v} kt, {src}.'
  ],
  navWhyDescent: ['Vi de descente : absente de la fiche de l’aéronef ; temps calculé à {v} kt, {src}.',
    'Descent IAS: not in the aircraft sheet; time computed at {v} kt, {src}.',
    'Sink-IAS: nicht im Luftfahrzeugblatt; Zeit mit {v} kt berechnet, {src}.',
    'VI de descenso: ausente de la ficha de la aeronave; tiempo calculado a {v} kt, {src}.'
  ],
  navSrcDefault: ['vitesse par défaut', 'default speed', 'Standardgeschwindigkeit', 'velocidad por defecto'],
  navSrcSheet: ['vitesse vraie de la fiche', 'true airspeed of the sheet', 'wahre Eigengeschwindigkeit des Blatts',
    'velocidad verdadera de la ficha'
  ],
  navSrcModel: ['vitesse du modèle de performances', 'speed of the performance model', 'Geschwindigkeit des Leistungsmodells',
    'velocidad del modelo de rendimiento'
  ],
  navLgVi: ['vitesse indiquée, celle à tenir', 'indicated airspeed, the one to hold', 'angezeigte Fluggeschwindigkeit, die zu haltende',
    'velocidad indicada, la que hay que mantener'
  ],
  navLgR: ['route vraie · magnétique', 'true · magnetic track', 'rechtweisender · missweisender Kurs', 'ruta verdadera · magnética'],
  navLgV: ['vitesse vraie · sol', 'true airspeed · ground speed', 'wahre Eigengeschwindigkeit · Grundgeschwindigkeit',
    'velocidad verdadera · respecto al suelo'
  ],
  // fenêtre du profil et de la coupe (règle 20) : l'affordance « vol entier » de la ligne d'en-tête, visible seulement quand on a zoomé
  winWhole: ['Vol entier', 'Whole flight', 'Ganzer Flug', 'Vuelo entero'],
  winWholeHelp: ['Revenir au vol entier (double toucher ou double clic sur le profil ou la coupe)',
    'Back to the whole flight (double tap or double click on the profile or the cut)',
    'Zurück zum ganzen Flug (Doppeltipp oder Doppelklick auf Profil oder Schnitt)',
    'Volver al vuelo entero (doble toque o doble clic en el perfil o el corte)'
  ],
  profileLabel: ['Profil vertical de la route', 'Vertical profile of the route', 'Vertikalprofil der Route',
    'Perfil vertical de la ruta'
  ],
  planned: ['prévu {a}', 'planned {a}', 'geplant {a}', 'previsto {a}'],
  terrain: ['relief {h} AMSL', 'terrain {h} AMSL', 'Gelände {h} AMSL', 'relieve {h} AMSL'],
  // la hauteur au-dessus du sol (SOG-0002) : l'altitude prévue moins le relief, au curseur
  agl: ['hauteur sol {h}', 'height above ground {h}', 'Höhe über Grund {h}', 'altura sobre el suelo {h}'],
  mora: ['MORA {h}', 'MORA {h}', 'MORA {h}', 'MORA {h}'],
  noZoneHere: ['hors espace choisi', 'outside the airspaces shown', 'außerhalb der gezeigten Lufträume',
    'fuera de los espacios mostrados'
  ],
  noTerrain: ['Relief indisponible : MORA des cases traversées.',
    'Terrain unavailable: MORA of the cells crossed.',
    'Gelände nicht verfügbar: MORA der überflogenen Felder.',
    'Relieve no disponible: MORA de las celdas atravesadas.'
  ],
  pick: ['Carte à montrer', 'Map to show', 'Anzuzeigende Karte', 'Mapa que mostrar'],
  flight: ['Vol prévu', 'Planned flight', 'Geplanter Flug', 'Vuelo previsto'],
  missionsGroup: ['Missions', 'Missions', 'Missionen', 'Misiones'],
  mapOf: ['Carte de la mission', 'Mission map', 'Karte der Mission', 'Mapa de la misión'],
  missionMissing: ['Mission introuvable dans le dépôt des données : {m}.', 'Mission not found in the data repository: {m}.',
    'Mission im Datenrepository nicht gefunden: {m}.', 'Misión no encontrada en el repositorio de datos: {m}.'
  ],
  missionBad: ['Mission illisible ({e}).', 'Unreadable mission ({e}).', 'Mission nicht lesbar ({e}).', 'Misión ilegible ({e}).'],
  noMaps: ['Cette mission ne déclare aucune carte : son cheminement seul est montré.',
    'This mission declares no map: only its route is shown.',
    'Diese Mission deklariert keine Karte: nur ihre Route wird gezeigt.',
    'Esta misión no declara ningún mapa: solo se muestra su ruta.'
  ],
  builtin: ['Profil d’affichage intégré « {p} » : la mission n’en porte pas encore la copie.',
    'Built-in display profile “{p}”: the mission does not carry its copy yet.',
    'Integriertes Anzeigeprofil „{p}“: die Mission enthält noch keine Kopie davon.',
    'Perfil de visualización integrado «{p}»: la misión aún no lleva su copia.'
  ],
  cycleDiff: ['Carte faite sur le cycle {a} ; base aéronautique du cycle {b}.',
    'Map made on cycle {a}; aeronautical database of cycle {b}.',
    'Karte mit Zyklus {a} erstellt; Luftfahrtdatenbank des Zyklus {b}.', 'Mapa hecho con el ciclo {a}; base aeronáutica del ciclo {b}.'
  ],
  preset: ['Préréglage de la carte', 'Map preset', 'Kartenvoreinstellung', 'Preajuste del mapa'],
  presets: {
    auto: ['Auto', 'Auto', 'Auto', 'Auto'],
    low: ['IFR bas', 'Low IFR', 'IFR unten', 'IFR bajo'],
    high: ['IFR haut', 'High IFR', 'IFR oben', 'IFR alto'],
    vfr: ['VFR', 'VFR', 'VFR', 'VFR'],
    topo: ['Topo', 'Topo', 'Topo', 'Topo'],
    cam: ['CAM', 'OAT', 'OAT', 'CAM']
  },
  modes: ['Modes de carte', 'Map modes', 'Kartenmodi', 'Modos de mapa'],
  pair: ['{a} : {b}', '{a}: {b}', '{a}: {b}', '{a}: {b}'],
  modeHelp: {
    // alpha 7 : un vol qui a une partie VFR s'ouvre en VFR (viewMode)
    auto: ['Automatique selon le vol : VFR s’il a une partie VFR, sinon selon son niveau',
      'Automatic, from the flight: VFR if it has a VFR part, otherwise from its level',
      'Automatisch nach dem Flug: VFR, wenn er einen VFR-Teil hat, sonst nach seiner Flugfläche',
      'Automático según el vuelo: VFR si tiene una parte VFR, si no según su nivel'
    ],
    low: ['IFR bas : sous le plafond 195', 'Low IFR: below FL195', 'IFR unten: unter FL195', 'IFR bajo: por debajo del FL195'],
    high: ['IFR haut : au-dessus du plancher 195', 'High IFR: above FL195', 'IFR oben: über FL195',
      'IFR alto: por encima del FL195'
    ],
    vfr: ['VFR : espaces, points de report, obstacles', 'VFR: airspaces, reporting points, obstacles',
      'VFR: Lufträume, Meldepunkte, Hindernisse', 'VFR: espacios, puntos de notificación, obstáculos'
    ],
    topo: ['Topographique : relief, surcouche minimale', 'Topographic: relief, minimal overlay',
      'Topografisch: Relief, minimale Überlagerung', 'Topográfico: relieve, superposición mínima'
    ],
    cam: ['CAM : vol militaire (zones R / D / P, TSA / TRA / CBA, RTBA, à tous les niveaux)',
      'OAT: military flight (R / D / P, TSA / TRA / CBA areas, low-flying network, at all levels)',
      'OAT: Militärflug (Gebiete R / D / P, TSA / TRA / CBA, Tiefflugnetz, in allen Höhen)',
      'CAM: vuelo militar (zonas R / D / P, TSA / TRA / CBA, red de vuelo bajo, a todos los niveles)'
    ]
  },
  howTo: ['Comment faire', 'How to', 'So geht es', 'Cómo hacerlo'],
  editMode: ['Modifier', 'Edit', 'Bearbeiten', 'Editar'],
  editDone: ['Terminer', 'Done', 'Fertig', 'Terminar'],
  editHelp: ['Modifier la route sur la carte', 'Edit the route on the map', 'Route auf der Karte bearbeiten',
    'Editar la ruta en el mapa'
  ],
  undo: ['Annuler', 'Undo', 'Rückgängig', 'Deshacer'],
  addPoint: ['Ajouter un point', 'Add a point', 'Punkt hinzufügen', 'Añadir un punto'],
  addHint: ['Touchez là où ajouter le point : sur un fixe, une balise ou un terrain il s\'y pose, ailleurs c\'est un point libre.',
    'Tap where to add the point: on a fix, a beacon or an airfield it settles there, elsewhere it is a free point.',
    'Tippen Sie, wo der Punkt hinzukommt: auf einem Fix, Funkfeuer oder Flugplatz setzt er sich dort, anderswo ist es ein freier Punkt.',
    'Toque donde añadir el punto: sobre un fijo, una radioayuda o un aeródromo se coloca allí, en otro lugar es un punto libre.'
  ],
  undoHelp: ['Annuler le dernier geste', 'Undo the last gesture', 'Letzte Geste rückgängig', 'Deshacer el último gesto'],
  editHint: [
    'Glissez un point : sur un fixe, une balise ou un terrain il s\'y pose, ailleurs il devient un point libre ; « + » puis un toucher (ou un appui long) ajoute un point ; touchez un point de la route pour le retirer. Sur le profil, glissez un palier vers le haut ou le bas.',
    'Drag a point: onto a fix, a beacon or an airfield it settles there, elsewhere it becomes a free point; “+” then a tap (or a long press) adds a point; tap a route point to remove it. On the profile, drag a level up or down.',
    'Ziehen Sie einen Punkt: auf einem Fix, Funkfeuer oder Flugplatz setzt er sich dort, anderswo wird er ein freier Punkt; „+“ und dann ein Tippen (oder langes Drücken) fügt einen Punkt hinzu; tippen Sie einen Routenpunkt an, um ihn zu entfernen. Auf dem Profil ziehen Sie eine Flughöhe nach oben oder unten.',
    'Arrastre un punto: sobre un fijo, una radioayuda o un aeródromo se coloca allí, en otro lugar se vuelve un punto libre; «+» y luego un toque (o una pulsación larga) añade un punto; toque un punto de la ruta para quitarlo. En el perfil, arrastre un nivel hacia arriba o hacia abajo.'
  ],
  lvlDown: ['Niveau plus bas (−FL10)', 'Lower level (−FL10)', 'Niedrigere Flughöhe (−FL10)', 'Nivel más bajo (−FL10)'],
  lvlUp: ['Niveau plus haut (+FL10)', 'Higher level (+FL10)', 'Höhere Flughöhe (+FL10)', 'Nivel más alto (+FL10)'],
  remove: ['Retirer', 'Remove', 'Entfernen', 'Quitar'],
  ptLocked: ['Imposé par la mission : ni déplacé, ni retiré', 'Set by the mission: neither moved nor removed',
    'Von der Mission vorgegeben: weder verschoben noch entfernt',
    'Impuesto por la misión: no se mueve ni se quita'
  ],
  ptDep: ['départ', 'departure', 'Abflug', 'salida'],
  ptArr: ['arrivée', 'arrival', 'Ankunft', 'llegada'],
  ptLevel: ['{l} à partir de ce point', '{l} from this point', '{l} ab diesem Punkt', '{l} desde este punto'],
  ptSame: ['niveau précédent conservé', 'previous level kept', 'vorherige Flughöhe bleibt', 'se mantiene el nivel anterior'],
  gapPoint: ['Position de {id} inconnue sur cet appareil : le tronçon qui y mène est en pointillé gris',
    'Position of {id} unknown on this device: the leg that leads to it is dotted grey',
    'Position von {id} auf diesem Gerät unbekannt: der Abschnitt dorthin ist grau gepunktet',
    'Posición de {id} desconocida en este dispositivo: el tramo que lleva a él va en punteado gris'
  ],
  gapProfile: ['Indisponible sur cet appareil : position de {id} inconnue', 'Unavailable on this device: position of {id} unknown',
    'Auf diesem Gerät nicht verfügbar: Position von {id} unbekannt', 'No disponible en este dispositivo: posición de {id} desconocida'
  ],
  saveFailed: ['Route non enregistrée : {m}', 'Route not saved: {m}', 'Route nicht gespeichert: {m}', 'Ruta no guardada: {m}'],
  // SOG-0608 : la TÊTE d'une écriture refusée (le cadre écrit la cause : ctx.writeFailText) et ce que la Carte tient en mémoire seulement (ctx.memoryOnly)
  // SOG-0707 : les mots du signe du cadre (frame/app.js unsavedPill), repris tels quels : aucune phrase nouvelle
  unsaved: ['Non gardé', 'Not kept', 'Nicht gesichert', 'No guardado'],
  saveHead: ['Route non enregistrée', 'Route not saved', 'Route nicht gespeichert', 'Ruta no guardada'],
  memRoute: ['route de la carte', 'map route', 'Kartenroute', 'ruta del mapa'],
  memLeave: ['carte du vol', 'flight map', 'Flugkarte', 'mapa del vuelo'],
  layers: ['Couches', 'Layers', 'Ebenen', 'Capas'],
  follow: ['Suivre', 'Follow', 'Folgen', 'Seguir'],
  followHelp: ['Garder la carte centrée sur la position réelle', 'Keep the map centred on the actual position',
    'Karte auf der tatsächlichen Position halten', 'Mantener el mapa centrado en la posición real'
  ],
  progPlanned: ['prévu {t}', 'planned {t}', 'geplant {t}', 'previsto {t}'],
  progAhead: ['En avance de {m} min ({d} NM)', '{m} min ahead ({d} NM)', '{m} min voraus ({d} NM)', 'Adelantado {m} min ({d} NM)'],
  progLate: ['En retard de {m} min ({d} NM)', '{m} min late ({d} NM)', '{m} min Verspätung ({d} NM)', 'Retrasado {m} min ({d} NM)'],
  // sans vitesse sol (ni réelle, ni du plan) : l'écart en NM seulement, aucun temps inventé
  progAheadNm: ['En avance de {d} NM', '{d} NM ahead', '{d} NM voraus', 'Adelantado {d} NM'],
  progLateNm: ['En retard de {d} NM', '{d} NM late', '{d} NM zurück', 'Retrasado {d} NM'],
  progOnTime: ['À l\'heure', 'On time', 'Pünktlich', 'A la hora'],
  progSide: ['{d} NM à {s} de la route', '{d} NM {s} of the route', '{d} NM {s} der Route', '{d} NM a la {s} de la ruta'],
  progLeft: ['gauche', 'left', 'links', 'izquierda'],
  progRight: ['droite', 'right', 'rechts', 'derecha'],
  progOnRoute: ['sur la route', 'on the route', 'auf der Route', 'en la ruta'],
  progAlt: ['altitude {a} (prévue {p})', 'altitude {a} (planned {p})', 'Höhe {a} (geplant {p})', 'altitud {a} (prevista {p})'],
  progStale: ['Position d\'il y a {m} min', 'Position from {m} min ago', 'Position von vor {m} min', 'Posición de hace {m} min'],
  progNoPos: ['GPS ou réseau non activés : pas de position réelle.', 'GPS or network not enabled: no actual position.',
    'GPS oder Netz nicht aktiviert: keine tatsächliche Position.', 'GPS o red no activados: sin posición real.'
  ],
  altnOk: ['Adapté', 'Suitable', 'Geeignet', 'Adecuado'],
  altnWarn: ['À vérifier', 'To check', 'Zu prüfen', 'A comprobar'],
  // SOG-0702 : le « ? » de la liste de Carburant (un terrain, un juge) ; français seul (dette de traduction SOG-0680)
  altnGrey: ['Non jugé', 'Not assessed', 'Nicht bewertet', 'Sin evaluar'],
  altnLgGrey: ['Dégagement proposé : non jugé',
    'Suggested alternate: not assessed',
    'Vorgeschlagener Ausweichflugplatz: nicht bewertet',
    'Alternativo propuesto: sin evaluar'
  ],
  altnDist: ['à {n} NM de l’arrivée', '{n} NM from the arrival', '{n} NM vom Ziel', 'a {n} NM del destino'],
  altnWhy: {
    'rwy-unread': ['piste non vérifiée', 'runway not checked', 'Piste nicht geprüft', 'pista no comprobada'],
    'aids-unread': ['moyens non vérifiés', 'aids not checked', 'Navigationshilfen nicht geprüft', 'medios no comprobados'],
    'aids-visual': ['approche à vue seulement', 'visual approach only', 'nur Sichtanflug', 'solo aproximación visual'],
    'wx-ifr': ['TAF en IFR autour de l’arrivée', 'TAF in IFR around the arrival', 'TAF in IFR um die Ankunft',
      'TAF en IFR en torno a la llegada'
    ],
    'wx-unread': ['météo non lue', 'weather not read', 'Wetter nicht gelesen', 'meteorología no leída'],
    // SOG-0544 : les phrases entières de Carburant (TX.altnWhy), mot pour mot ; leurs heures viennent de wxv (HH:MMZ)
    'wx-notaf': ['Météo : non vérifiée — aucun TAF lu pour ce terrain.', 'Weather: not checked — no TAF read for this aerodrome.',
      'Wetter: nicht geprüft — kein TAF für diesen Flugplatz gelesen.',
      'Meteorología: no comprobada — ningún TAF leído para este aeródromo.'
    ],
    'wx-notime': ['Météo : non vérifiée — la date du vol ou sa durée manque (l’heure d’arrivée au dégagement est inconnue).',
      'Weather: not checked — the flight’s date or duration is missing (the time of arrival at the alternate is unknown).',
      'Wetter: nicht geprüft — Datum oder Dauer des Flugs fehlt (Ankunftszeit am Ausweichflugplatz unbekannt).',
      'Meteorología: no comprobada — falta la fecha o la duración del vuelo (hora de llegada al alternativo desconocida).'
    ],
    'wx-outside': ['Météo : non vérifiée — l’arrivée au dégagement ({at}) sort de la validité du TAF.',
      'Weather: not checked — the arrival at the alternate ({at}) is outside the TAF’s validity.',
      'Wetter: nicht geprüft — die Ankunft am Ausweichflugplatz ({at}) liegt außerhalb der Gültigkeit des TAF.',
      'Meteorología: no comprobada — la llegada al alternativo ({at}) queda fuera de la validez del TAF.'
    ],
    'wx-nocat': ['Météo : non vérifiée — le TAF ne donne ni plafond ni visibilité entre {a} et {b}.',
      'Weather: not checked — the TAF gives neither ceiling nor visibility between {a} and {b}.',
      'Wetter: nicht geprüft — das TAF nennt weder Wolkenuntergrenze noch Sicht zwischen {a} und {b}.',
      'Meteorología: no comprobada — el TAF no da techo ni visibilidad entre {a} y {b}.'
    ]
  },
  altnFuel: ['Carburant de dégagement : {a} {u} · {m} min', 'Alternate fuel: {a} {u} · {m} min', 'Ausweichkraftstoff: {a} {u} · {m} min',
    'Combustible de alternativa: {a} {u} · {m} min'
  ],
  altnPick: ['Proposer à Carburant', 'Propose to Fuel', 'Kraftstoff vorschlagen', 'Proponer a Combustible'],
  altnLgOk: ['Dégagement proposé : adapté', 'Proposed alternate: suitable', 'Vorgeschlagener Ausweichflugplatz: geeignet',
    'Alternativa propuesta: adecuada'
  ],
  altnLgWarn: ['Dégagement proposé : à vérifier', 'Proposed alternate: to check', 'Vorgeschlagener Ausweichflugplatz: zu prüfen',
    'Alternativa propuesta: a comprobar'
  ],
  progFrom: ['source : {s}', 'source: {s}', 'Quelle: {s}', 'fuente: {s}'],
  progSources: {
    gps: ['GPS', 'GPS', 'GPS', 'GPS'],
    network: ['réseau', 'network', 'Netz', 'red'],
    ivao: ['IVAO', 'IVAO', 'IVAO', 'IVAO'],
    vatsim: ['VATSIM', 'VATSIM', 'VATSIM', 'VATSIM'],
    xplane: ['X-Plane', 'X-Plane', 'X-Plane', 'X-Plane'],
    lnm: ['Little Navmap', 'Little Navmap', 'Little Navmap', 'Little Navmap']
  },
  progSettings: ['Ouvrir les réglages', 'Open the settings', 'Einstellungen öffnen', 'Abrir los ajustes'],
  progEnable: ['Activer la position', 'Enable the position', 'Position aktivieren', 'Activar la posición'],
  progArrived: ['Arrivé', 'Arrived', 'Angekommen', 'Llegado'],
  progDiverted: ['Déroutement vers {a}', 'Diverted to {a}', 'Ausweichlandung in {a}', 'Desviado a {a}'],
  // la fiche d'un espace (SOG-0163)
  spBtn: ['Fiche', 'Sheet', 'Blatt', 'Ficha'],
  spOpen: ['voir la fiche', 'see the sheet', 'Blatt anzeigen', 'ver la ficha'],
  spTypes: {
    R: ['zone réglementée', 'restricted area', 'Beschränkungsgebiet', 'zona restringida'],
    D: ['zone dangereuse', 'danger area', 'Gefahrengebiet', 'zona peligrosa'],
    P: ['zone interdite', 'prohibited area', 'Sperrgebiet', 'zona prohibida'],
    TSA: ['zone temporaire ségréguée', 'temporary segregated area', 'temporär abgetrenntes Gebiet', 'zona segregada temporal'],
    TRA: ['zone temporaire réservée', 'temporary reserved area', 'temporär reserviertes Gebiet', 'zona reservada temporal'],
    other: ['espace aérien', 'airspace', 'Luftraum', 'espacio aéreo']
  },
  spProhibited: ['interdit', 'prohibited', 'verboten', 'prohibido'],
  // SOG-0680 : les lignes à étiquette de la fiche d'un espace sont des phrases entières, le deux-points écrit selon la langue (comme spSource,
  // SOG-0798) ; {v} la valeur
  spLimits: ['Limites : {v}', 'Limits: {v}', 'Grenzen: {v}', 'Límites: {v}'],
  spClass: ['classe {c}', 'class {c}', 'Klasse {c}', 'clase {c}'],
  spActAzba: ['Activation publiée par l’AZBA', 'Activation published by the AZBA', 'Aktivierung von der AZBA veröffentlicht',
    'Activación publicada por la AZBA'
  ],
  spActNotam: ['Activation publiée par NOTAM', 'Activation published by NOTAM', 'Aktivierung per NOTAM veröffentlicht',
    'Activación publicada por NOTAM'
  ],
  spActivity: ['Activité publiée : {v}', 'Published activity: {v}', 'Veröffentlichte Aktivität: {v}', 'Actividad publicada: {v}'],
  spHours: ['Horaires publiés', 'Published hours', 'Veröffentlichte Zeiten', 'Horarios publicados'],
  // un seul titre, vrai pour toute source (SIA, NAV CANADA, UK Mil, openAIP) ; la ligne « Source : … » dit d'où vient le texte (l'ergonome, 03/12)
  spRemarks: ['Conditions et remarques publiées', 'Published conditions and remarks', 'Veröffentlichte Bedingungen und Hinweise',
    'Condiciones y observaciones publicadas'
  ],
  spWho: ['Organisme et fréquence', 'Unit and frequency', 'Stelle und Frequenz', 'Organismo y frecuencia'],
  // la ligne de source d'une fiche (SOG-0789, SOG-0798) : la phrase entière, le deux-points écrit selon la langue ; {p} l'éditeur
  spSource: ['Source : {p}', 'Source: {p}', 'Quelle: {p}', 'Fuente: {p}'],
  // la loupe de la Carte (SOG-0491)
  findHelp: ['Chercher un lieu', 'Find a place', 'Ort suchen', 'Buscar un lugar'],
  findHolder: ['Terrain, balise, point, ville…', 'Aerodrome, navaid, point, town…', 'Flugplatz, Funkfeuer, Punkt, Stadt…',
    'Aeródromo, radioayuda, punto, ciudad…'
  ],
  findClose: ['Fermer la recherche', 'Close the search', 'Suche schließen', 'Cerrar la búsqueda'],
  findNone: ['Aucun lieu trouvé', 'No place found', 'Kein Ort gefunden', 'Ningún lugar encontrado'],
  findSheet: ['Fiche du terrain', 'Aerodrome sheet', 'Flugplatzblatt', 'Ficha del aeródromo'],
  findAdd: ['Ajouter à la route', 'Add to the route', 'Zur Route hinzufügen', 'Añadir a la ruta'],
  findAdded: ['{c} ajouté à la route', '{c} added to the route', '{c} zur Route hinzugefügt', '{c} añadido a la ruta'],
  // « Ajouter à la route » éteint, sa raison dessous (edit.js addRefusal) ; les trois phrases : les mots de l'ergonome (l'arrivée : relecture de Carte 01, 23 déc. 2026, cas I141 ; le départ et un point de la route : son OUI, relayé par Features)
  findAddWhy: {
    dep: ['{c} est déjà le départ du vol.', '{c} is already the departure of the flight.',
      '{c} ist bereits der Startflugplatz des Flugs.',
      '{c} ya es la salida del vuelo.'
    ],
    arr: ['{c} est déjà l’arrivée du vol.', '{c} is already the arrival of the flight.', '{c} ist bereits der Zielflugplatz des Flugs.',
      '{c} ya es la llegada del vuelo.'
    ],
    in: ['{c} est déjà un point de la route.', '{c} is already a point of the route.', '{c} ist bereits ein Punkt der Route.',
      '{c} ya es un punto de la ruta.'
    ]
  },
  findKinds: {
    aerodrome: ['aérodrome', 'aerodrome', 'Flugplatz', 'aeródromo'],
    navaid: ['balise', 'navaid', 'Funkfeuer', 'radioayuda'],
    point: ['point', 'point', 'Punkt', 'punto'],
    vrp: ['point VFR', 'VFR point', 'VFR-Punkt', 'punto VFR'],
    city: ['ville', 'town', 'Stadt', 'ciudad']
  },
  // la fenêtre d'une zone (SOG-0462) : la nature du danger, l'organisme et les conditions (ENR 5.1 du SIA, dits tels qu'ils sont publiés), la source communautaire, le cycle du texte
  spNature: ['Nature du danger', 'Nature of the hazard', 'Art der Gefahr', 'Naturaleza del peligro'],
  spAuth: ['Organisme et conditions de pénétration', 'Authority and conditions of penetration', 'Stelle und Einflugbedingungen',
    'Organismo y condiciones de penetración'
  ],
  spFreq: ['Fréquence ou contact : {v}', 'Frequency or contact: {v}', 'Frequenz oder Kontakt: {v}',
    'Frecuencia o contacto: {v}'
  ],
  // SOG-0798 (l'ergonome) : openAIP, le qualificatif dans le libellé, sans parenthèse avant la date
  spCommunity: ['Source communautaire : {p}', 'Community source: {p}', 'Gemeinschaftsquelle: {p}', 'Fuente comunitaria: {p}'],
  // SOG-0789 (temps 2) : un espace sans éditeur nommé par AeroDB (`publisher` absent) — les mots de l'ergonome, jamais `src`
  spUnnamed: ['Source non nommée', 'Unnamed source', 'Quelle ohne Namen', 'Fuente sin nombre'],
  spEd: ['texte du cycle {c}', 'text of cycle {c}', 'Text des Zyklus {c}', 'texto del ciclo {c}'],
  spActual: ['Activité réelle non connue : horaires publiés seulement (ni NOTAM ni AZBA lus).',
    'Actual activity not known: published hours only (neither NOTAM nor AZBA read).',
    'Tatsächliche Aktivität unbekannt: nur veröffentlichte Zeiten (weder NOTAM noch AZBA gelesen).',
    'Actividad real no conocida: solo horarios publicados (ni NOTAM ni AZBA leídos).'
  ],
  spMore: ['{n} autre(s)', '{n} more', '{n} weitere', '{n} más'],
  altAge: ['Calculé à {t}', 'Computed at {t}', 'Berechnet um {t}', 'Calculado a las {t}'],
  altStale: ['Périmé : nouvel AIRAC, base changée ou routes NAT d’un autre jour',
    'Stale: new AIRAC, database changed, or NAT tracks of another day',
    'Veraltet: neuer AIRAC, Datenbank geändert oder NAT-Routen eines anderen Tages',
    'Caducado: nuevo AIRAC, base cambiada o rutas NAT de otro día'
  ],
  altRedo: ['Recalculer', 'Recompute', 'Neu berechnen', 'Recalcular'],
  altFaultN: ['{n} tronçon(s) en écart', '{n} segment(s) with a deviation', '{n} Abschnitt(e) mit Abweichung',
    '{n} tramo(s) con desviación'
  ],
  altIncomplete: ['contrôle incomplet', 'check incomplete', 'Prüfung unvollständig', 'control incompleto'],
  altTake: ['Choisir cet itinéraire', 'Choose this route', 'Diese Route wählen', 'Elegir esta ruta'],
  altTitle: ['Itinéraires proposés', 'Proposed routes', 'Vorgeschlagene Routen', 'Rutas propuestas'],
  altCheck: ['Route contrôlée', 'Checked route', 'Geprüfte Route', 'Ruta comprobada'],
  altKey: ['plein : contrôlé · tireté : incomplet · pointillé : repli · rouge : erreur',
    'solid: checked · dashed: incomplete · dotted: fallback · red: error',
    'durchgezogen: geprüft · gestrichelt: unvollständig · gepunktet: Ersatz · rot: Fehler',
    'continuo: comprobado · rayas: incompleto · puntos: sustituto · rojo: error'
  ],
  altLegend: ['Légende', 'Key', 'Legende', 'Leyenda'],
  altLgThin: ['Trait fin : non contrôlé en entier (incomplet ou repli)', 'Thin line: not fully checked (incomplete or fallback)',
    'Dünne Linie: nicht vollständig geprüft (unvollständig oder Ersatz)',
    'Trazo fino: no comprobado por completo (incompleto o sustituto)'
  ],
  altChosen: ['prise', 'taken', 'gewählt', 'elegida'],
  altFaulty: ['écart', 'deviation', 'Abweichung', 'desviación'],
  corrNote: [
    'Espaces R, D, P et autres hors du couloir de {n} NM autour du vol masqués à ce zoom : zoomez, montez la complexité ou décochez « Autour du vol seulement ».',
    'R, D, P and other spaces outside the {n} NM corridor around the flight hidden at this zoom: zoom in, raise the complexity or untick “Around the flight only”.',
    'R-, D-, P- und andere Lufträume außerhalb des {n}-NM-Korridors um den Flug bei diesem Zoom ausgeblendet: hineinzoomen, die Komplexität erhöhen oder „Nur rund um den Flug“ abwählen.',
    'Espacios R, D, P y otros fuera del corredor de {n} NM alrededor del vuelo ocultos a este zoom: acerque, suba la complejidad o desmarque «Solo alrededor del vuelo».'
  ],
  // la ligne d'une couche cochée que le zoom coupe (le relais, 23 déc. 2026 ; l'ergonome, la même phrase pour toutes les couches : la ligne est sous sa couche, elle ne redit pas son nom),
  // les mots de corrNote ; layers.js fillLayers
  zoomUnder: ['Couche masquée à ce zoom\u202f: zoomez.', 'Layer hidden at this zoom: zoom in.',
    'Ebene bei diesem Zoom ausgeblendet: hineinzoomen.',
    'Capa oculta a este zoom: acerque.'
  ],
  corrForced: ['Vue de plus de 3 000 NM de large : seulement autour du vol — zoomez pour décocher',
    'View more than 3,000 NM wide: around the flight only — zoom in to untick',
    'Ansicht von mehr als 3 000 NM Breite: nur rund um den Flug — hineinzoomen zum Abwählen',
    'Vista de más de 3 000 NM de ancho: solo alrededor del vuelo — acerque para desmarcar'
  ],
  cxReduced: ['Complexité réduite pour montrer toute la vue', 'Complexity lowered to show the whole view',
    'Komplexität gesenkt, um die ganze Ansicht zu zeigen',
    'Complejidad reducida para mostrar toda la vista'
  ],
  corrEmpty: ['Rien autour du vol dans cette vue : décochez « Autour du vol seulement » pour tout voir.',
    'Nothing around the flight in this view: untick “Around the flight only” to see everything.',
    'Nichts rund um den Flug in dieser Ansicht: „Nur rund um den Flug“ abwählen, um alles zu sehen.',
    'Nada alrededor del vuelo en esta vista: desmarque «Solo alrededor del vuelo» para verlo todo.'
  ],
  directTo: ['Direct vers ce point', 'Direct to this point', 'Direkt zu diesem Punkt', 'Directo a este punto'],
  atcMore: ['+ {n} autre(s)', '+ {n} more', '+ {n} weitere', '+ {n} más'],
  atcTitle: ['{a} : contrôleurs en ligne', '{a}: online controllers', '{a}: Lotsen online', '{a}: controladores en línea'],
  // SOG-0381 lot 1 (la maquette 0d333bc5e validée par l'ergonome le 10/12/2026) : le périmètre tenu, l'entrée qui vient ; {t} est insécable (« 2 min », « 5 NM »)
  atcSoon: ['Bientôt : {c} · {t}', 'Soon: {c} · {t}', 'Bald: {c} · {t}', 'Pronto: {c} · {t}'],
  atcIn: ['Dans : {c}', 'Inside: {c}', 'Im Bereich: {c}', 'Dentro: {c}'],
  atcNoPerimeter: ['Périmètre non connu de la base.', 'Perimeter not known to the database.', 'Bereich der Datenbank nicht bekannt.',
    'Perímetro no conocido en la base.'
  ],
  natValid: ['Routes NAT : valides jusqu’au {d}.', 'NAT tracks: valid until {d}.', 'NAT-Tracks: gültig bis {d}.',
    'Rutas NAT: válidas hasta el {d}.'
  ],
  natExpired: ['Routes NAT : périmées (le lanceur les relit dès qu’il le peut).',
    'NAT tracks: out of date (the launcher reads them again as soon as it can).',
    'NAT-Tracks: veraltet (der Launcher liest sie neu, sobald er kann).',
    'Rutas NAT: caducadas (el lanzador las vuelve a leer en cuanto pueda).'
  ],
  worldNote: [
    'Vue de plus de 3 000 NM de large : les barbules de vent sont masquées (illisibles à cette échelle) ; zoomez pour les voir.',
    'View more than 3,000 NM wide: the wind barbs are hidden (unreadable at this scale); zoom in to see them.',
    'Ansicht von mehr als 3 000 NM Breite: die Windfiedern sind ausgeblendet (in diesem Maßstab unlesbar); zoomen Sie hinein, um sie zu sehen.',
    'Vista de más de 3 000 NM de ancho: las barbas de viento están ocultas (ilegibles a esta escala); acerque para verlas.'
  ],
  gcTip: ['Route orthodromique {a} → {b}', 'Great-circle route {a} → {b}', 'Orthodrome {a} → {b}', 'Ruta ortodrómica {a} → {b}'],
  gcLen: ['{n} NM en ligne droite sur la sphère, la plus courte', '{n} NM straight on the sphere, the shortest',
    '{n} NM geradeaus auf der Kugel, die kürzeste',
    '{n} NM en línea recta sobre la esfera, la más corta'
  ],
  windGap: ['Pas de vent ici (hors {m})', 'No wind here (outside {m})', 'Hier kein Wind (außerhalb {m})',
    'Sin viento aquí (fuera de {m})'
  ],
  windGapRepeat: ['Pas de vent ici (la lecture répétait la même valeur)', 'No wind here (the reading repeated the same value)',
    'Hier kein Wind (die Lesung wiederholte denselben Wert)', 'Sin viento aquí (la lectura repetía el mismo valor)'
  ],
  windTip: ['Vent {d}° / {k} kt', 'Wind {d}° / {k} kt', 'Wind {d}° / {k} kt', 'Viento {d}° / {k} kt'],
  windSub: ['{t} · {l} · prévision {h}', '{t} · {l} · forecast {h}', '{t} · {l} · Vorhersage {h}', '{t} · {l} · previsión {h}'],
  layerNames: {
    corridor: ['Autour du vol seulement (plus rapide)', 'Around the flight only (faster)', 'Nur rund um den Flug (schneller)',
      'Solo alrededor del vuelo (más rápido)'
    ],
    asTma: ['Espaces TMA / CTR', 'TMA / CTR airspaces', 'Lufträume TMA / CTR', 'Espacios TMA / CTR'],
    asDrp: ['Zones D / R / P', 'D / R / P areas', 'Gebiete D / R / P', 'Zonas D / R / P'],
    asFir: ['FIR', 'FIR', 'FIR', 'FIR'],
    asOther: ['Autres espaces', 'Other airspaces', 'Andere Lufträume', 'Otros espacios'],
    awLow: ['Voies basses', 'Lower airways', 'Untere Flugwege', 'Aerovías inferiores'],
    awHigh: ['Voies hautes', 'Upper airways', 'Obere Flugwege', 'Aerovías superiores'],
    navaids: ['Balises', 'Beacons', 'Funkfeuer', 'Radioayudas'],
    fixes: ['Points des voies', 'Airway points', 'Flugwegpunkte', 'Puntos de aerovía'],
    vrp: ['Points de report VFR', 'VFR reporting points', 'VFR-Meldepunkte', 'Puntos de notificación VFR'],
    circ: ['Tours de piste VFR', 'VFR circuits', 'VFR-Platzrunden', 'Circuitos VFR'],
    obstacles: ['Obstacles', 'Obstacles', 'Hindernisse', 'Obstáculos'],
    mora: ['Altitudes minimales (MORA)', 'Minimum altitudes (MORA)', 'Mindesthöhen (MORA)', 'Altitudes mínimas (MORA)'],
    cities: ['Villes', 'Towns', 'Städte', 'Ciudades'],
    graticule: ['Canevas', 'Graticule', 'Gradnetz', 'Retícula'],
    altn: ['Dégagement', 'Alternate', 'Ausweichflugplatz', 'Alternativo'],
    altnProp: ['Terrains de dégagement proposés', 'Proposed alternates', 'Vorgeschlagene Ausweichflugplätze', 'Alternativas propuestas'],
    aar: ['Axes de ravitaillement (AAR)', 'Air refuelling tracks (AAR)', 'Luftbetankungsstrecken (AAR)',
      'Pistas de reabastecimiento (AAR)'
    ],
    // les mots de frame/legacy.js (« Canadair et pélicandromes »)
    pelican: ['Pélicandromes', 'Pelican sites', 'Löschwasserstellen', 'Puntos de carga de agua'],
    // SOG-1026 : les mots de Données (modules/data/texts.js, scoop.name), les mêmes ; « Hôpitaux » tout court (l'ergonome, 01/01/2027)
    scoop: ['Zones d’écopage', 'Scooping areas', 'Wasserentnahmestellen', 'Zonas de toma de agua'],
    hosp: ['Hôpitaux', 'Hospitals', 'Krankenhäuser', 'Hospitales'],
    nat: ['Tracks NAT', 'NAT tracks', 'NAT-Tracks', 'Tracks NAT'],
    wind: ['Vents en altitude', 'Winds aloft', 'Höhenwinde', 'Vientos en altura'],
    atc: ['Contrôleurs en ligne (IVAO / VATSIM)', 'Online controllers (IVAO / VATSIM)', 'Online-Lotsen (IVAO / VATSIM)',
      'Controladores en línea (IVAO / VATSIM)'
    ],
    contours: ['Courbes de niveau', 'Contour lines', 'Höhenlinien', 'Curvas de nivel'],
    relief: ['Relief ombré', 'Shaded relief', 'Geländeschattierung', 'Relieve sombreado'],
    cov: ['Couverture', 'Coverage', 'Abdeckung', 'Cobertura'],
    zoneLabels: ['Noms des espaces', 'Airspace names', 'Namen der Lufträume', 'Nombres de los espacios'],
    awLabels: ['Noms des voies (distance, routes)', 'Airway names (length, tracks)', 'Namen der Flugwege (Länge, Kurse)',
      'Nombres de las aerovías (distancia, rumbos)'
    ]
  },
  layersReset: ['Tout remettre', 'Reset all', 'Alles zurücksetzen', 'Restablecer todo'],
  // le groupe de Couches dont chaque case est cochée d'origine par un fait du vol, la famille de la mission ou l'appareil (l'ergonome, 7 déc. 2026 ;
  // titre « Selon le vol » le 8 déc., la clé inchangée)
  byMission: ['Selon le vol', 'By flight', 'Je nach Flug', 'Según el vuelo'],
  // SOG-1026 (l'ergonome, 01/01/2027) : le groupe « Feu et secours » de Couches, une case par famille ; une famille sans donnée garde sa case, éteinte,
  // avec « pas encore sur ce poste » (le mot de la Carte, TX.flCause.absent) et le lien vers Données (TX.flDataWhere)
  fireGroup: ['Feu et secours', 'Fire and rescue', 'Brand und Rettung', 'Incendios y rescate'],
  // les deux signes d'un site d'écopage : plein (listé), creux (« (à tester) » écrit par l'ordre d'opérations après le nom du site)
  scoopLg: ['Plan d’eau', 'Water area', 'Gewässer', 'Superficie de agua'],
  scoopLgTest: ['Plan d’eau à tester', 'Water area to be tested', 'Gewässer, zu prüfen', 'Superficie de agua por probar'],
  scoopTest: ['à tester', 'to be tested', 'zu prüfen', 'por probar'],
  // la phrase de Données (modules/data/texts.js, scoop.remind), la même, dans la fiche d'un site
  scoopRemind: ['Liste à vérifier avant le vol : l’ordre d’opérations fait foi.',
    'List to check before the flight: the operations order prevails.',
    'Liste vor dem Flug prüfen: maßgeblich ist die Einsatzanordnung.',
    'Lista por verificar antes del vuelo: prevalece la orden de operaciones.'
  ],
  // la ligne de légende de « Hôpitaux » : leur signe est celui d'une hélistation, dit une fois
  hospLg: ['Hélistation d’hôpital', 'Hospital heliport', 'Krankenhaus-Hubschrauberlandeplatz', 'Helipuerto de hospital'],
  // la fiche d'un pélicandrome : la position du fichier est une position de chargement (la note du fichier, SOG-0521)
  pelWarn: ['Position de chargement à vérifier\u202f; pas pour la navigation réelle.',
    'Loading position to be checked; not for real navigation.',
    'Ladeposition zu prüfen; nicht für die echte Navigation.', 'Posición de carga por verificar; no apta para la navegación real.'
  ],
  detail: ['Complexité', 'Complexity', 'Komplexität', 'Complejidad'],
  // les deux bouts du curseur de Complexité, sans chiffre : un décalage de zoom de −4 à +4 ne dit rien à un pilote (l'ergonome, 29 déc. 2026)
  cxLess: ['moins', 'less', 'weniger', 'menos'],
  cxMore: ['plus', 'more', 'mehr', 'más'],
  zoomNames: {
    asFir: ['FIR / UIR', 'FIR / UIR', 'FIR / UIR', 'FIR / UIR'],
    asTma: ['TMA', 'TMA', 'TMA', 'TMA'],
    asCta: ['CTA', 'CTA', 'CTA', 'CTA'],
    asCtr: ['CTR', 'CTR', 'CTR', 'CTR'],
    asR: ['Zones R', 'R areas', 'Gebiete R', 'Zonas R'],
    asD: ['Zones D', 'D areas', 'Gebiete D', 'Zonas D'],
    asP: ['Zones P', 'P areas', 'Gebiete P', 'Zonas P'],
    asTsa: ['TSA / TRA / CBA', 'TSA / TRA / CBA', 'TSA / TRA / CBA', 'TSA / TRA / CBA'],
    asOther: ['Autres espaces', 'Other airspaces', 'Andere Lufträume', 'Otros espacios'],
    zoneLabels: ['Noms des espaces', 'Airspace names', 'Luftraumnamen', 'Nombres de espacios'],
    awLow: ['Voies basses', 'Lower airways', 'Untere Flugwege', 'Aerovías inferiores'],
    awHigh: ['Voies hautes', 'Upper airways', 'Obere Flugwege', 'Aerovías superiores'],
    awLabels: ['Noms des voies (distance, routes)', 'Airway names (length, tracks)', 'Namen der Flugwege (Länge, Kurse)',
      'Nombres de las aerovías (distancia, rumbos)'
    ],
    procNames: ['Noms des procédures', 'Procedure names', 'Namen der Verfahren', 'Nombres de los procedimientos'],
    procCons: ['Points et contraintes des procédures', 'Procedure fixes and constraints', 'Punkte und Beschränkungen der Verfahren',
      'Puntos y restricciones de los procedimientos'
    ],
    navaids: ['Balises', 'Beacons', 'Funkfeuer', 'Radioayudas'],
    fixes: ['Points des voies', 'Airway points', 'Flugwegpunkte', 'Puntos de aerovía'],
    vrp: ['Points de report VFR', 'VFR reporting points', 'VFR-Meldepunkte', 'Puntos de notificación VFR'],
    obstacles: ['Obstacles', 'Obstacles', 'Hindernisse', 'Obstáculos'],
    mora: ['Altitudes minimales (MORA)', 'Minimum altitudes (MORA)', 'Mindesthöhen (MORA)', 'Altitudes mínimas (MORA)'],
    citiesBig: ['Grandes villes (200 000 hab. et plus)', 'Large towns (200,000 and more)', 'Großstädte (ab 200 000 Einw.)',
      'Ciudades grandes (200 000 hab. o más)'
    ],
    citiesMid: ['Villes moyennes (30 000 hab. et plus)', 'Medium towns (30,000 and more)', 'Mittelstädte (ab 30 000 Einw.)',
      'Ciudades medianas (30 000 hab. o más)'
    ],
    citiesSmall: ['Petites villes', 'Small towns', 'Kleinstädte', 'Ciudades pequeñas'],
    // la page des seuils (tune.js) : zoom_table.js adMinor
    adMinor: ['Plates-formes ULM, terrains restreints', 'ULM platforms, restricted aerodromes',
      'UL-Plätze, Flugplätze mit beschränkter Nutzung',
      'Plataformas ULM, aeródromos restringidos'
    ],
    graticule: ['Canevas', 'Graticule', 'Gradnetz', 'Retícula'],
    aar: ['Axes de ravitaillement (AAR)', 'Air refuelling tracks (AAR)', 'Luftbetankungsstrecken (AAR)',
      'Pistas de reabastecimiento (AAR)'
    ],
    pelican: ['Pélicandromes', 'Pelican sites', 'Löschwasserstellen', 'Puntos de carga de agua'],
    pelicanNames: ['Noms des pélicandromes', 'Pelican site names', 'Namen der Löschwasserstellen',
      'Nombres de los puntos de carga de agua'
    ],
    nat: ['Tracks NAT', 'NAT tracks', 'NAT-Tracks', 'Tracks NAT'],
    wind: ['Barbules de vent', 'Wind barbs', 'Windfiedern', 'Barbas de viento'],
    contours: ['Courbes de niveau', 'Contour lines', 'Höhenlinien', 'Curvas de nivel'],
    relief: ['Relief ombré', 'Shaded relief', 'Geländeschattierung', 'Relieve sombreado']
  },
  tuneTitle: ['Réglage de la carte : seuils de zoom', 'Map tuning: zoom thresholds', 'Kartenabstimmung: Zoomschwellen',
    'Ajuste del mapa: umbrales de zoom'
  ],
  tuneHint: [
    'Chaque élément est dessiné entre ses deux seuils de zoom, réglés par mode ; la carte suit en direct. Le trait marque le zoom courant. Case décochée : jamais dessiné, quels que soient les seuils (la même case que dans le panneau Couches, gardée aussitôt sur cet appareil).',
    'Each element is drawn between its two zoom thresholds, set per mode; the map follows live. The mark shows the current zoom. An unticked box: never drawn, whatever the thresholds (the same box as in the Layers panel, kept at once on this device).',
    'Jedes Element wird zwischen seinen zwei Zoomschwellen gezeichnet, je Modus eingestellt; die Karte folgt sofort. Die Marke zeigt den aktuellen Zoom. Kästchen nicht angekreuzt: nie gezeichnet, unabhängig von den Schwellen (dasselbe Kästchen wie im Bereich Ebenen, sofort auf diesem Gerät behalten).',
    'Cada elemento se dibuja entre sus dos umbrales de zoom, ajustados por modo; el mapa sigue en directo. La marca indica el zoom actual. Casilla sin marcar: nunca se dibuja, sean cuales sean los umbrales (la misma casilla que en el panel Capas, guardada enseguida en este dispositivo).'
  ],
  tuneNow: ['Zoom courant : {z} · effectif {e} (cadre de {m} px en moyenne) · {s} NM par cm d\'écran',
    'Current zoom: {z} · effective {e} (frame of {m} px on average) · {s} NM per cm of screen',
    'Aktueller Zoom: {z} · wirksam {e} (Rahmen von durchschnittlich {m} px) · {s} NM pro cm Bildschirm',
    'Zoom actual: {z} · efectivo {e} (marco de {m} px de media) · {s} NM por cm de pantalla'
  ],
  dataProfile: ['Profil vertical', 'Vertical profile', 'Vertikalprofil', 'Perfil vertical'],
  segLabel: ['Profil, météo ou plan de navigation', 'Profile, weather or navigation log', 'Profil, Wetter oder Navigationsplan',
    'Perfil, meteo o plan de navegación'
  ],
  legend: ['Légende', 'Legend', 'Legende', 'Leyenda'],
  // le bouton des notes de la feuille et leur nombre (le mot « Notes » des autres modules, missions et aircraft ; l'ergonome, 24 déc. 2026)
  notesN: ['Notes : {n}', 'Notes: {n}', 'Hinweise: {n}', 'Notas: {n}'],
  lgPlan: ['Trajectoire prévue (niveau de croisière)', 'Planned flight path (cruise level)', 'Geplante Flugbahn (Reiseflughöhe)',
    'Trayectoria prevista (nivel de crucero)'
  ],
  lgToc: ['TOC / TOD : début et fin du palier', 'TOC / TOD: start and end of the level segment',
    'TOC / TOD: Beginn und Ende des Reiseflugs',
    'TOC / TOD: inicio y fin del tramo en crucero'
  ],
  lgTerrain: ['Relief le long de la route (maximum du couloir)', 'Terrain along the route (corridor maximum)',
    'Gelände entlang der Route (Maximum des Korridors)', 'Relieve a lo largo de la ruta (máximo del corredor)'
  ],
  lgMora: ['MORA : altitude minimale de sécurité des cases traversées', 'MORA: minimum safe altitude of the squares crossed',
    'MORA: Mindestsicherheitshöhe der durchflogenen Felder', 'MORA: altitud mínima de seguridad de las casillas atravesadas'
  ],
  // SOG-0797 (l'ergonome) : la ligne de légende d'un espace contrôlé sans type, couleur d'une CTA, jamais le mot « CTA »
  lgControlled: ['espace contrôlé', 'controlled airspace', 'kontrollierter Luftraum', 'espacio controlado'],
  lgZone: ['espace traversé (plancher – plafond)', 'airspace crossed (floor – ceiling)',
    'durchflogener Luftraum (Untergrenze – Obergrenze)',
    'espacio atravesado (suelo – techo)'
  ],
  lgPoints: ['Points de la route : nom et distance depuis le départ', 'Route points: name and distance from departure',
    'Routenpunkte: Name und Entfernung vom Abflug', 'Puntos de la ruta: nombre y distancia desde la salida'
  ],
  lgFixes: ['Points des voies et balises à moins de 3 NM de la route', 'Airway points and beacons within 3 NM of the route',
    'Streckenpunkte und Funkfeuer innerhalb von 3 NM der Route', 'Puntos de aerovías y radioayudas a menos de 3 NM de la ruta'
  ],
  lgCons: [
    'Contraintes des procédures : flèche haute = au moins, flèche basse = au plus, point = exactement, barre = entre deux altitudes',
    'Procedure constraints: up arrow = at or above, down arrow = at or below, dot = exactly, bar = between two altitudes',
    'Verfahrensbeschränkungen: Pfeil nach oben = mindestens, nach unten = höchstens, Punkt = genau, Balken = zwischen zwei Höhen',
    'Restricciones de los procedimientos: flecha arriba = como mínimo, abajo = como máximo, punto = exactamente, barra = entre dos altitudes'
  ],
  // le groupe « Procédures » de la légende (l'ergonome, 20 déc. 2026, table validée) : le titre est gToProcs, le trait plein dit chFam (SID · STAR · Approche),
  // l'approche interrompue procMissed (sa majuscule posée par la légende) ; trois lignes à elles, « guidage radar » repris de CR, « direct » de « Direct vers… »
  lgProcDash: ['Tiretés : transition, guidage radar, direct', 'Dashes: transition, radar vectoring, direct',
    'Gestrichelt: Übergang, Radarführung, direkt',
    'Discontinuas: transición, guiado radar, directo'
  ],
  lgRwChosen: ['Flèche au seuil : piste choisie', 'Threshold arrow: chosen runway', 'Pfeil an der Schwelle: gewählte Piste',
    'Flecha en el umbral: pista elegida'
  ],
  lgRwOther: ['Flèche au seuil : autre piste', 'Threshold arrow: other runway', 'Pfeil an der Schwelle: andere Piste',
    'Flecha en el umbral: otra pista'
  ],
  // procédures choisies (V3_SPECIFICATION § 10.20) : état de la source ajouté au libellé du tracé, carte du terrain
  procDoubt: ['à vérifier', 'to be checked', 'zu prüfen', 'por verificar'],
  // l'approche interrompue (le seul mot, partout : SOG-0569), écrite sur son tracé quand la carte est assez proche (avec les noms de points)
  // UN mot, pas un signe, pour une donnée gardée après son cycle (« ⌛ » se lit « calcul en cours ») : le mot de Données, REPRIS tel quel (modules/data/texts.js, dsWhyOld), pas retraduit (SOG-0569)
  procStale: ['périmé', 'out of date', 'veraltet', 'caducado'],
  procMissed: ['approche interrompue', 'missed approach', 'Fehlanflug', 'aproximación frustrada'],
  // le tracé troué d'une procédure choisie, dit sous sa ligne (l'ergonome, 14 décembre 2026)
  procUnplaced: {
    one: ['tracé incomplet : {n} point non placé', 'incomplete track: {n} point not placed',
      'Verlauf unvollständig: {n} Punkt ohne Position', 'trazado incompleto: {n} punto sin situar'
    ],
    many: ['tracé incomplet : {n} points non placés', 'incomplete track: {n} points not placed',
      'Verlauf unvollständig: {n} Punkte ohne Position', 'trazado incompleto: {n} puntos sin situar'
    ]
  },
  // la phrase du trou entre la fin d'une arrivée et le début d'une approche non rattachée ; la même, mot pour mot, que celle de Carburant et
  // du choix de l'approche (SOG-0569, arbitrage du 23 nov.) : {fin} et {debut} les points, {arrivee} le nom de l'arrivée
  procNoLink: ['Aucune liaison publiée entre {fin} (fin de {arrivee}) et {debut} (début de l\'approche).',
    'No published link between {fin} (end of {arrivee}) and {debut} (start of the approach).',
    'Keine veröffentlichte Verbindung zwischen {fin} (Ende von {arrivee}) und {debut} (Beginn des Anflugs).',
    'Ningún enlace publicado entre {fin} (final de {arrivee}) y {debut} (inicio de la aproximación).'
  ],
  // un point, une balise ou une voie d'une zone sans réseau officiel, lus dans X-Plane (l'ergonome, 29 déc. 2026 : « X-Plane · non officiel, à vérifier », mots existants
  // assemblés : progSources.xplane, « Source non officielle » de Données, procDoubt) : dans sa fiche, sa bulle et la ligne de légende des Couches
  xpSource: ['X-Plane · non officiel, à vérifier', 'X-Plane · unofficial, to be checked', 'X-Plane · nicht amtlich, zu prüfen',
    'X-Plane · no oficial, por verificar'
  ],
  procX: ['X-Plane, local', 'X-Plane, local', 'X-Plane, lokal', 'X-Plane, local'],
  procLnmWarn: ['Une procédure de la liste est lue de Little Navmap : source locale, usage personnel.',
    'A procedure of the list is read from Little Navmap: local source, personal use.',
    'Ein Verfahren der Liste wird aus Little Navmap gelesen: lokale Quelle, persönliche Nutzung.',
    'Un procedimiento de la lista se lee de Little Navmap: fuente local, uso personal.'
  ],
  procLnm: ['Little Navmap, local', 'Little Navmap, local', 'Little Navmap, lokal', 'Little Navmap, local'],
  // procédure périmée : le MOT (procStale, SOG-0602 : « ⌛ » se lit « calcul en cours ») ; ce texte-ci en est le sens, dans l'infobulle
  procOutdated: ['Lue sous un cycle antérieur', 'Read under an earlier cycle', 'Unter einem früheren Zyklus gelesen',
    'Leída bajo un ciclo anterior'
  ],
  // SOG-0954 (l'ergonome, 18/12) : la marque à côté de la route du vol calculée sans classeur RAD, tant qu'elle est affichée
  rNoRad: ['sans contrôle RAD', 'without RAD check', 'ohne RAD-Prüfung', 'sin control RAD'],
  adProcDep: ['Départ', 'Departure', 'Abflug', 'Salida'],
  adProcArr: ['Arrivée', 'Arrival', 'Ankunft', 'Llegada'],
  adProcRwy: ['piste {r}', 'runway {r}', 'Piste {r}', 'pista {r}'],
  adProcTrans: ['transition {t}', 'transition {t}', 'Übergang {t}', 'transición {t}'],
  adProcNone: ['aucune procédure', 'no procedure', 'kein Verfahren', 'sin procedimiento'],
  adProcUnset: ['pas encore choisi', 'not chosen yet', 'noch nicht gewählt', 'aún sin elegir'],
  // maps.20, alpha 7 (l'ergonome, 18 déc. 2026) : une procédure choisie sans fiche parce que les procédures du terrain ne sont pas lues (lisibles à la demande : « Lire les
  // procédures de {icao} » est sur la même fiche) ; une piste choisie sans la procédure que le terrain détient
  adProcUnread: ['{id} (procédures de {icao} {n})', '{id} (procedures of {icao} {n})', '{id} (Verfahren von {icao} {n})',
    '{id} (procedimientos de {icao} {n})'
  ],
  // les mots du lien vers « Lire les procédures de {icao} » (même fiche)
  adProcUnreadLink: ['non lues', 'not read', 'nicht gelesen', 'no leídos'],
  adProcNoPick: {
    SID: ['aucune SID choisie', 'no SID chosen', 'keine SID gewählt', 'ninguna SID elegida'],
    STAR: ['aucune STAR choisie', 'no STAR chosen', 'keine STAR gewählt', 'ninguna STAR elegida'],
    APP: ['aucune approche choisie', 'no approach chosen', 'kein Anflug gewählt', 'ninguna aproximación elegida'],
    both: ['aucune STAR ni approche choisie', 'no STAR or approach chosen', 'weder STAR noch Anflug gewählt',
      'ni STAR ni aproximación elegidas'
    ]
  },
  adProcLost: ['{id} (introuvable dans les données)', '{id} (not found in the data)', '{id} (in den Daten nicht gefunden)',
    '{id} (no encontrado en los datos)'
  ],
  adProcChange: ['Changer', 'Change', 'Ändern', 'Cambiar'],
  adProcSource: ['Source', 'Source', 'Quelle', 'Fuente'],
  adProcSourceTip: ['La page publiée de la procédure (nouvel onglet)', 'The published page of the procedure (new tab)',
    'Die veröffentlichte Seite des Verfahrens (neuer Tab)', 'La página publicada del procedimiento (nueva pestaña)'
  ],
  // SOG-0760 : le lien de la carte de la SID dans la fiche du terrain ; le mot est celui de Carburant (procChartOne)
  adProcChart: ['Carte', 'Chart', 'Karte', 'Carta'],
  adProcChartTip: ['La carte publiée de la procédure, pour vérifier le tracé (PDF, nouvel onglet)',
    'The published chart of the procedure, to check the track (PDF, new tab)',
    'Die veröffentlichte Karte des Verfahrens, zur Prüfung der Bahn (PDF, neuer Tab)',
    'La carta publicada del procedimiento, para comprobar la traza (PDF, nueva pestaña)'
  ],
  adProcChoose: ['Choisir sur la carte', 'Choose on the map', 'Auf der Karte wählen', 'Elegir en el mapa'],
  adProcChooseTip: ['Les procédures de ce côté tracées sur la carte : un toucher choisit, Carburant l’écrit',
    'The procedures of this side drawn on the map: one tap chooses, Fuel writes it',
    'Die Verfahren dieser Seite auf der Karte: ein Tippen wählt, Kraftstoff schreibt es',
    'Los procedimientos de este lado en el mapa: un toque elige, Combustible lo escribe'
  ],
  // la consultation (l'utilisateur, 15/12 : « on ne peut pas lire les procédures d'approche, ni le sol, si ce n'est pas un AD de la route, ou un AD de dégagement ? corriger. » ;
  // l'ergonome, 15/12 : (A)) : un terrain où rien ne s'écrit dans le vol montre ses procédures sans les choisir ; une seule à la fois, rendue à personne
  adProcSee: ['Voir sur la carte', 'See on the map', 'Auf der Karte ansehen', 'Ver en el mapa'],
  adProcSeeTip: ['Les procédures de ce terrain tracées sur la carte, pour les lire : rien n’est écrit dans le vol',
    'The procedures of this aerodrome drawn on the map, to read them: nothing is written into the flight',
    'Die Verfahren dieses Flugplatzes auf der Karte, zum Lesen: nichts wird in den Flug geschrieben',
    'Los procedimientos de este aeródromo en el mapa, para leerlos: no se escribe nada en el vuelo'
  ],
  adProcOff: ['Consultation', 'Viewing', 'Ansicht',
    'Consulta'
  ], // le mot de la bannière ; « Procédures » est celui de la ligne de couverture, juste dessous
  adProcAltn: ['Dégagement', 'Alternate', 'Ausweichflugplatz', 'Alternativo'],
  chSideSee: ['Consultation · {icao}', 'Viewing · {icao}', 'Ansicht · {icao}', 'Consulta · {icao}'],
  chHintSee: [
    'Touchez une procédure, sur la carte ou dans la liste : elle est affichée, rien n’est écrit dans le vol. Une seule à la fois.',
    'Tap a procedure, on the map or in the list: it is shown, nothing is written into the flight. One at a time.',
    'Tippen Sie auf ein Verfahren, auf der Karte oder in der Liste: es wird angezeigt, nichts wird in den Flug geschrieben. Immer nur eines.',
    'Toque un procedimiento, en el mapa o en la lista: se muestra, no se escribe nada en el vuelo. Uno a la vez.'
  ],
  chSeen: ['affichée', 'shown', 'angezeigt', 'mostrado'],
  csBanner: ['Consultation\u202f: {ad} · {p} — {role}', 'Viewing: {ad} · {p} — {role}', 'Ansicht: {ad} · {p} — {role}',
    'Consulta: {ad} · {p} — {role}'
  ],
  csOff: ['hors de votre vol', 'not in your flight', 'nicht in Ihrem Flug', 'fuera de su vuelo'],
  csAltn: ['dégagement', 'alternate', 'Ausweichflugplatz', 'alternativo'],
  csRemove: ['Retirer la procédure consultée', 'Remove the viewed procedure', 'Angezeigtes Verfahren entfernen',
    'Quitar el procedimiento consultado'
  ],
  adProcChangeTip: ['Changer la piste et les procédures dans Carburant', 'Change the runway and procedures in Fuel',
    'Piste und Verfahren im Kraftstoff ändern', 'Cambiar la pista y los procedimientos en Combustible'
  ],
  // mode « choisir sur la carte » (V3_SPECIFICATION § 10.23, choose.js) : le titre de la famille montrée (une par ouverture), la
  // consigne, « Aucune », les puces de piste, les lignes, les marques ⚠ en infobulle, les cas vides
  // mode choix (V3 § 10.30) : titre du volet par côté, titre de chaque groupe, « Terminer », lignes de correction, vent d'une piste
  chSide: {
    dep: ['Départ · {icao}', 'Departure · {icao}', 'Abflug · {icao}', 'Salida · {icao}'],
    arr: ['Arrivée · {icao}', 'Arrival · {icao}', 'Ankunft · {icao}', 'Llegada · {icao}']
  },
  chFam: {
    rwy: ['Piste', 'Runway', 'Piste', 'Pista'],
    sid: ['SID', 'SID', 'SID', 'SID'],
    star: ['STAR', 'STAR', 'STAR', 'STAR'],
    app: ['Approche', 'Approach', 'Anflug', 'Aproximación'],
    appTrans: ['Transition de l’approche', 'Approach transition', 'Anflugübergang', 'Transición de la aproximación']
  },
  // SOG-0654 (troisième version) : un toucher choisit ; français seul (dette de traduction SOG-0680 : chHint, chRwyBy, chDropped)
  chHint: [
    'Touchez une procédure, sur la carte ou dans la liste : elle est choisie pour le vol. Une piste choisie ne laisse que les procédures qui la desservent. « Terminer » rend le choix à Carburant.',
    'Tap a procedure, on the map or in the list: it is chosen for the flight. A chosen runway leaves only the procedures that serve it. “Done” hands the choice back to Fuel.',
    'Tippen Sie auf ein Verfahren, auf der Karte oder in der Liste: es wird für den Flug gewählt. Eine gewählte Piste lässt nur die Verfahren übrig, die sie bedienen. „Fertig“ gibt die Wahl an Kraftstoff zurück.',
    'Toque un procedimiento, en el mapa o en la lista: se elige para el vuelo. Una pista elegida solo deja los procedimientos que la sirven. «Terminar» devuelve la elección a Combustible.'
  ],
  chAll: ['Toutes', 'All', 'Alle', 'Todas'],
  chRwyBy: ['celle de {p}', 'that of {p}', 'die von {p}', 'la de {p}'],
  chDropped: ['{p} ne dessert pas la piste {r} : choix retiré.',
    '{p} does not serve runway {r}: choice removed.',
    '{p} bedient die Piste {r} nicht: Wahl entfernt.',
    '{p} no sirve a la pista {r}: elección retirada.'
  ],
  // titres de groupe, état de la ligne choisie
  chGrp: {
    sid: ['Départs', 'Departures', 'Abflüge', 'Salidas'],
    star: ['Arrivées', 'Arrivals', 'Ankünfte', 'Llegadas'],
    app: ['Approches', 'Approaches', 'Anflüge', 'Aproximaciones']
  },
  chChosen: ['choisie pour le vol', 'chosen for the flight', 'für den Flug gewählt', 'elegida para el vuelo'],
  // couche « sol » (§ 10.40, ground.js) : voies, postes et points d'attente du départ et de l'arrivée
  gTitle: ['Sol · {icao}', 'Ground · {icao}', 'Boden · {icao}', 'Suelo · {icao}'],
  gBtn: ['Sol', 'Ground', 'Boden', 'Suelo'],
  gSearch: ['Sol : chercher une voie de circulation, un poste, une attente', 'Ground: search a taxiway, a stand, a holding point',
    'Boden: Rollweg, Standplatz oder Wartepunkt suchen',
    'Suelo: buscar una calle de rodaje, un puesto, un punto de espera'
  ],
  gBtnTip: ['Voies de circulation, postes et points d’attente de ce terrain : une liste qui surligne sur la carte',
    'Taxiways, stands and holding points of this aerodrome: a list that highlights on the map',
    'Rollwege, Standplätze und Wartepunkte dieses Flugplatzes: eine Liste, die auf der Karte hervorhebt',
    'Calles de rodaje, puestos y puntos de espera de este aeródromo: una lista que resalta en el mapa'
  ],
  gKinds: {
    twy: ['Voies', 'Taxiways', 'Rollwege', 'Calles'],
    apron: ['Aires', 'Aprons', 'Vorfelder', 'Plataformas'],
    park: ['Postes', 'Stands', 'Standplätze', 'Puestos'],
    hold: ['Attentes', 'Holds', 'Wartepunkte', 'Esperas']
  },
  gRunway: ['Piste', 'Runway', 'Piste', 'Pista'],
  gFilter: ['Filtrer par nom', 'Filter by name', 'Nach Namen filtern', 'Filtrar por nombre'],
  gUnnamed: ['{n} voies sur {m} n’ont pas de nom dans la source (OpenStreetMap) : elles sont tracées, pas nommées.',
    '{n} of {m} taxiways have no name in the source (OpenStreetMap): they are drawn, not named.',
    '{n} von {m} Rollwegen haben in der Quelle keinen Namen (OpenStreetMap): sie sind gezeichnet, nicht benannt.',
    '{n} de {m} calles no tienen nombre en la fuente (OpenStreetMap): se dibujan, sin nombre.'
  ],
  gNotDrawn: ['non dessiné', 'not drawn', 'nicht gezeichnet', 'no dibujado'],
  gLoading: ['Lecture des données du sol…', 'Reading the ground data…', 'Bodendaten werden gelesen…', 'Leyendo los datos del suelo…'],
  gNone: ['Lisez les procédures du terrain pour avoir le sol', 'Read the aerodrome’s procedures to get the ground',
    'Lesen Sie die Verfahren des Flugplatzes, um den Boden zu erhalten', 'Lea los procedimientos del aeródromo para tener el suelo'
  ],
  gToProcs: ['Procédures', 'Procedures', 'Verfahren', 'Procedimientos'],
  gReading: ['Lecture du sol en cours…', 'Reading the ground…', 'Boden wird gelesen…', 'Leyendo el suelo…'],
  gFailed: ['Sol non lu : {r}', 'Ground not read: {r}', 'Boden nicht gelesen: {r}', 'Suelo no leído: {r}'],
  gRetry: ['Réessayer', 'Try again', 'Erneut versuchen', 'Reintentar'],
  // alpha 7 : ce que l'écran faisait, nommé dans la phrase d'une faute du lanceur (faultWords) ; {icao} posé par ground.js
  gAction: ['La lecture du sol de {icao}', 'The ground reading of {icao}', 'Das Lesen des Bodens von {icao}',
    'La lectura del suelo de {icao}'
  ],
  // SOG-0841 (2a, l'ergonome) : les procédures du terrain lues, son sol jamais tenté (groundStatus { state: none, procs: true }) ; le
  // bouton lit le sol par un geste exprès (fetchGround, jamais la lecture sans geste)
  gNotYet: ['Sol pas encore lu', 'Ground not read yet', 'Boden noch nicht gelesen', 'Suelo aún no leído'],
  gRead: ['Lire le sol', 'Read the ground', 'Boden lesen', 'Leer el suelo'],
  gWhy: {
    busy: ['le service ou le lanceur est occupé', 'the service or the launcher is busy', 'der Dienst oder der Launcher ist beschäftigt',
      'el servicio o el lanzador está ocupado'
    ],
    'too-soon': ['lecture trop rapprochée, réessayez dans un instant', 'reading too soon after another, try again in a moment',
      'Lesen zu kurz nach einem anderen, gleich erneut versuchen',
      'lectura demasiado seguida de otra, inténtelo en un momento'
    ],
    failed: ['la lecture a échoué', 'the reading failed', 'das Lesen ist fehlgeschlagen', 'la lectura ha fallado'],
    'no-data': ['OpenStreetMap ne décrit rien sur ce terrain', 'OpenStreetMap describes nothing on this aerodrome',
      'OpenStreetMap beschreibt auf diesem Flugplatz nichts',
      'OpenStreetMap no describe nada en este aeródromo'
    ]
  },
  gSrc: ['Sol lu avec les procédures du {d}', 'Ground read with the procedures of {d}', 'Boden mit den Verfahren vom {d} gelesen',
    'Suelo leído con los procedimientos del {d}'
  ],
  gNoMatch: ['Aucun nom ne correspond', 'No name matches', 'Kein Name passt', 'Ningún nombre coincide'],
  gMore: ['{n} autre(s) : affinez le filtre', '{n} more: narrow the filter', '{n} weitere: Filter eingrenzen',
    '{n} más: afine el filtro'
  ],
  gDone: ['Terminer', 'Done', 'Fertig', 'Terminar'],
  chDone: ['Terminer', 'Done', 'Fertig', 'Terminar'],
  chServes: ['{p} sert la {r} —', '{p} serves {r} —', '{p} bedient {r} —', '{p} sirve a la {r} —'],
  chUseRwy: ['Passer en {r}', 'Switch to {r}', 'Auf {r} wechseln', 'Pasar a la {r}'],
  chNotServes: ['{p} ne sert pas la {r} —', '{p} does not serve {r} —', '{p} bedient {r} nicht —', '{p} no sirve a la {r} —'],
  chUseProc: ['Choisir {p}', 'Choose {p}', '{p} wählen', 'Elegir {p}'],
  chWindTip: ['METAR {id} : vent {d}° {kt} kt — face {h} kt (négatif : arrière), travers {x} kt',
    'METAR {id}: wind {d}° {kt} kt — head {h} kt (negative: tail), cross {x} kt',
    'METAR {id}: Wind {d}° {kt} kt — Gegenwind {h} kt (negativ: Rückenwind), Seitenwind {x} kt',
    'METAR {id}: viento {d}° {kt} kt — de cara {h} kt (negativo: de cola), cruzado {x} kt'
  ],
  chHead: ['face {n} kt', 'head {n} kt', 'Gegenwind {n} kt', 'de cara {n} kt'],
  chTail: ['arrière {n} kt', 'tail {n} kt', 'Rückenwind {n} kt', 'de cola {n} kt'],
  chCross: ['travers {n} kt', 'cross {n} kt', 'Seitenwind {n} kt', 'cruzado {n} kt'],
  chNone: ['Aucune', 'None', 'Keine', 'Ninguna'],
  chFold: ['{n} autre(s) · Toutes', '{n} more · All', '{n} weitere · Alle', '{n} más · Todas'],
  chFoldLess: ['Compatibles seulement', 'Compatible only', 'Nur passende', 'Solo compatibles'],
  chNotFit: ['Ne va pas avec le choix', 'Does not fit the choice', 'Passt nicht zur Wahl', 'No encaja con la elección'],
  chToRoute: ['Vers votre route', 'Towards your route', 'Zu Ihrer Route', 'Hacia su ruta'],
  chToward: ['Vers {icao}', 'Towards {icao}', 'Richtung {icao}', 'Hacia {icao}'],
  chDir: ['cap {c}°', 'heading {c}°', 'Kurs {c}°', 'rumbo {c}°'],
  chExit: ['sortie {p}', 'exit {p}', 'Ausgang {p}', 'salida {p}'],
  chEntry: ['entrée {p}', 'entry {p}', 'Eintritt {p}', 'entrada {p}'],
  chGoto: ['Aller au groupe {f}', 'Go to the {f} group', 'Zur Gruppe {f}', 'Ir al grupo {f}'],
  chSev: {
    ok: ['vent dans les limites', 'wind within limits', 'Wind innerhalb der Grenzen', 'viento dentro de los límites'],
    warn: ['vent à surveiller (arrière ou travers)', 'wind to watch (tail or cross)', 'Wind beachten (Rücken- oder Seitenwind)',
      'viento a vigilar (de cola o cruzado)'
    ],
    alert: ['vent hors limites (arrière ou travers)', 'wind beyond limits (tail or cross)',
      'Wind außerhalb der Grenzen (Rücken- oder Seitenwind)',
      'viento fuera de límites (de cola o cruzado)'
    ]
  },
  chRwyNotServed: ['Pas desservie par {p}', 'Not served by {p}', 'Nicht bedient von {p}', 'No servida por {p}'],
  chVia: ['{p} via {t}', '{p} via {t}', '{p} über {t}', '{p} vía {t}'],
  chTrans: ['Transitions de l’approche', 'Approach transitions', 'Anflugübergänge', 'Transiciones de la aproximación'],
  chNoTrans: ['Sans transition', 'No transition', 'Ohne Übergang', 'Sin transición'],
  chRwy: ['Piste {r}', 'Runway {r}', 'Piste {r}', 'Pista {r}'],
  chEmpty: ['Rien de publié à choisir pour {icao}.', 'Nothing published to choose for {icao}.',
    'Für {icao} ist nichts zur Auswahl veröffentlicht.', 'No hay nada publicado para elegir en {icao}.'
  ],
  chConflictRwy: ['Ne dessert pas la piste {rwy}', 'Does not serve runway {rwy}', 'Bedient Piste {rwy} nicht',
    'No sirve a la pista {rwy}'
  ],
  chConflictStarApp: ['Ne dessert aucune piste de {app}', 'Serves no runway of {app}', 'Bedient keine Piste von {app}',
    'No sirve a ninguna pista de {app}'
  ],
  chNoData: ['Ni piste ni procédure connue pour {icao} : la carte reste telle quelle.',
    'No runway or procedure known for {icao}: the map stays as it is.',
    'Keine Piste und kein Verfahren für {icao} bekannt: die Karte bleibt unverändert.',
    'Ninguna pista ni procedimiento conocidos para {icao}: el mapa queda como está.'
  ],
  // couche « Procédures » (V3_SPECIFICATION § 10.22) : légende (une ligne par niveau), ligne de la carte du terrain (le niveau, puis la
  // raison d'AeroCatalogue.COVERAGE quand le catalogue du cadre la donne, « périmé », et les procédures détenues)
  // la légende des tracés VFR, sous « Tours de piste VFR » (l'ergonome, 19 déc. 2026, B) : au plus sept lignes, chacune seulement quand sa marque est à l'écran —
  // l'épais, le fin, la droite d'un itinéraire non lu, les encres (une ligne, les parties présentes), les types écrits sur le trait, l'état (« à vérifier », « relu »)
  lgVfr: {
    circuit: ['Tour de piste', 'Traffic circuit', 'Platzrunde', 'Circuito de tránsito'],
    itinerary: ['Itinéraire VFR', 'VFR route', 'VFR-Route', 'Itinerario VFR'],
    // les encres : une pastille et son mot par encre dessinée, SANS nom de couleur (l'ergonome, 24 déc. 2026 : de nuit la voilure fixe est blanche,
    // une légende ne nomme pas une couleur que le thème change ; la pastille dit l'encre)
    inks: {
      fixed: ['voilure fixe', 'fixed wing', 'Starrflügler', 'ala fija'],
      rotary: ['hélicoptères', 'helicopters', 'Hubschrauber', 'helicópteros'],
      departure: ['départ', 'departure', 'Abflug', 'salida']
    },
    // E (the ergonomist, 21 Dec 2026): the circuits of another runway than the flight's, in the grey of « Flèche au seuil : autre piste »; its dot then its words, no colour named (the ergonomist, 24 Dec 2026, K2996)
    other: ['tour d’une autre piste', 'circuit of another runway', 'Platzrunde einer anderen Piste',
      'circuito de otra pista'
    ],
    // le mot sous le signe de chaque type d'aéronef, dans la légende (l'ergonome, 23 déc. 2026)
    typeNames: {
      'ac-helicopter': ['hélicoptère', 'helicopter', 'Hubschrauber', 'helicóptero'],
      'ac-plane': ['avion', 'plane', 'Flugzeug', 'avión'],
      'ac-glider': ['planeur', 'glider', 'Segelflugzeug', 'planeador'],
      'ac-tug': ['remorqueur', 'tug', 'Schleppflugzeug', 'remolcador'],
      'ac-microlight': ['ULM', 'microlight', 'Ultraleichtflugzeug', 'ULM']
    },
    toCheck: ['À vérifier : lu sur la carte VAC, pas encore relu', 'To be checked: read on the VAC chart, not yet reviewed',
      'Zu prüfen: von der VAC-Karte gelesen, noch nicht geprüft', 'Por verificar: leído en la carta VAC, aún no revisado'
    ],
    reviewed: ['Relu sur la carte VAC', 'Reviewed on the VAC chart', 'Auf der VAC-Karte geprüft', 'Revisado en la carta VAC'],
    // SOG-1030 : le cercle en tirets d'un symbole d'avion sans sens lu, seulement quand la vue en montre un (ac_symbols.js)
    doubt: ['sens non lu', 'direction not read', 'Richtung nicht gelesen', 'sentido no leído'],
    route: ['Itinéraire VFR, tracé non lu : droite entre les points de report',
      'VFR route, track not read: straight line between the reporting points',
      'VFR-Route, Strecke nicht gelesen: Gerade zwischen den Meldepunkten',
      'Itinerario VFR, trazado no leído: recta entre los puntos de notificación'
    ]
  },
  lgCov: {
    green: ['Terrain dont les procédures sont détenues', 'Aerodrome whose procedures are held',
      'Flugplatz, dessen Verfahren vorliegen', 'Aeródromo cuyos procedimientos se tienen'
    ],
    orange: ['Terrain dont les procédures sont lues en partie ou se lisent à la demande',
      'Aerodrome whose procedures are partly read or read on demand',
      'Flugplatz, dessen Verfahren teilweise gelesen sind oder auf Anfrage gelesen werden',
      'Aeródromo cuyos procedimientos están leídos en parte o se leen a petición'
    ],
    red: ['Terrain sans procédure lisible', 'Aerodrome with no readable procedure', 'Flugplatz ohne lesbares Verfahren',
      'Aeródromo sin procedimiento legible'
    ]
  },
  covLevel: {
    green: ['Procédures : détenues', 'Procedures: held', 'Verfahren: vorhanden', 'Procedimientos: disponibles'],
    orange: ['Procédures : lisibles à la demande', 'Procedures: readable on demand', 'Verfahren: auf Anfrage lesbar',
      'Procedimientos: legibles a petición'
    ],
    red: ['Procédures : aucune', 'Procedures: none', 'Verfahren: keine', 'Procedimientos: ninguno'],
    // orange de la raison `partial` (V3 § 10.26) : les procédures sont détenues, une partie n'est pas lue
    partial: ['Procédures : détenues en partie', 'Procedures: partly held', 'Verfahren: teilweise vorhanden',
      'Procedimientos: disponibles en parte'
    ]
  },
  // un terrain orange lisible à la demande (raisons sia, ead) : le niveau et sa source en UNE ligne, dite une fois (l'ergonome, 16/12 : « Procédures : lisibles à la
  // demande » suivi de « · Lisible à la demande (eAIP du SIA) » disait deux fois la même chose)
  covOnDemand: {
    sia: ['Procédures : lisibles à la demande (eAIP du SIA)', 'Procedures: readable on demand (SIA eAIP)',
      'Verfahren: auf Anfrage lesbar (eAIP des SIA)',
      'Procedimientos: legibles a petición (eAIP del SIA)'
    ],
    ead: ['Procédures : lisibles à la demande (EAD Basic)', 'Procedures: readable on demand (EAD Basic)',
      'Verfahren: auf Anfrage lesbar (EAD Basic)',
      'Procedimientos: legibles a petición (EAD Basic)'
    ]
  },
  // ce qui manque d'un terrain lu en partie (aerodb.coverage : partial { pages, doubt }), au singulier et au pluriel
  covPages: {
    one: ['{n} page non lue', '{n} page not read', '{n} Seite nicht gelesen', '{n} página sin leer'],
    many: ['{n} pages non lues', '{n} pages not read', '{n} Seiten nicht gelesen', '{n} páginas sin leer']
  },
  covDoubt: {
    one: ['{n} fiche à vérifier', '{n} record to check', '{n} Verfahren zu prüfen', '{n} ficha por revisar'],
    many: ['{n} fiches à vérifier', '{n} records to check', '{n} Verfahren zu prüfen', '{n} fichas por revisar']
  },
  // one kind of procedures held and its number (« SID 3 »), joined by « · » ; a kind at zero is silent (coverage.js covCard, SOG-1002)
  covCount: ['{k} {n}', '{k} {n}', '{k} {n}', '{k} {n}'],
  // la carte de mission (SOG-0137) : le bandeau, les rôles des points, les sortes de zones
  mbRemove: ['Retirer le bandeau de mission : revenir au vol et à ses couches',
    'Remove the mission banner: back to the flight and its layers',
    'Missionsleiste entfernen: zurück zum Flug und seinen Ebenen', 'Quitar la banda de misión: volver al vuelo y a sus capas'
  ],
  // la fenêtre d'une mission en préparation (SOG-0311) : replier, rouvrir, et la confirmation de l'abandon
  mbFold: ['Replier la fenêtre de la mission (un bouton de la colonne la rouvre)',
    'Fold the mission window (a button of the column opens it again)',
    'Missionsfenster einklappen (eine Schaltfläche der Spalte öffnet es wieder)',
    'Plegar la ventana de la misión (un botón de la columna la vuelve a abrir)'
  ],
  mbOpen: ['Rouvrir la fenêtre de la mission : carte fournie, vue', 'Open the mission window again: provided map, view',
    'Missionsfenster wieder öffnen: bereitgestellte Karte, Ansicht', 'Volver a abrir la ventana de la misión: mapa facilitado, vista'
  ],
  mbAbandonAsk: [
    'Abandonner la préparation de la mission {id} ? La fenêtre, la carte choisie et les points que la mission impose sont retirés (vos autres points restent).',
    'Abandon the preparation of mission {id}? The window, the chosen map and the points the mission imposes are removed (your other points stay).',
    'Die Vorbereitung der Mission {id} abbrechen? Das Fenster, die gewählte Karte und die von der Mission vorgegebenen Punkte werden entfernt (Ihre anderen Punkte bleiben).',
    '¿Abandonar la preparación de la misión {id}? Se quitan la ventana, el mapa elegido y los puntos que impone la misión (sus otros puntos se quedan).'
  ],
  // le sol d'un terrain sans fichier (SOG-0319)
  gAbsent: ['Voies de circulation de {icao} : pas de données du sol (le bouton « Sol » de la fiche du terrain les lit)',
    'Taxiways of {icao}: no ground data (the « Ground » button of the aerodrome card reads them)',
    'Rollwege von {icao}: keine Bodendaten (die Schaltfläche „Boden“ der Flugplatzkarte liest sie)',
    'Calles de rodaje de {icao}: sin datos del suelo (el botón «Suelo» de la ficha del aeródromo los lee)'
  ],
  // le fond topographique (SOG-0300)
  topoDown: ['Fond topographique indisponible : fond de repli', 'Topographic base unavailable: fallback base',
    'Topografischer Hintergrund nicht verfügbar: Ersatzhintergrund', 'Fondo topográfico no disponible: fondo de reserva'
  ],
  reliefOwn: ['Ce fond porte son relief ombré', 'This base carries its own shaded relief',
    'Dieser Hintergrund trägt seine eigene Geländeschattierung', 'Este fondo lleva su propio relieve sombreado'
  ],
  contoursOwn: ['Ce fond porte ses propres courbes de niveau', 'This base carries its own contour lines',
    'Dieser Hintergrund trägt seine eigenen Höhenlinien', 'Este fondo lleva sus propias curvas de nivel'
  ],
  contoursFar: ['Courbes de niveau : visibles à partir du zoom {z}, rapprochez la carte', 'Contour lines: visible from zoom {z}, zoom in',
    'Höhenlinien: sichtbar ab Zoom {z}, näher heranzoomen', 'Curvas de nivel: visibles desde el zoom {z}, acerque el mapa'
  ],
  mbLoading: ['Chargement de la mission…', 'Loading the mission…', 'Mission wird geladen …', 'Cargando la misión…'],
  mbAbandonOk: ['Abandonner', 'Abandon', 'Abbrechen', 'Abandonar'],
  mbKeep: ['Garder la mission', 'Keep the mission', 'Mission behalten', 'Conservar la misión'],
  mbTheme: ['Vue', 'View', 'Ansicht', 'Vista'],
  mbThemes: {
    vfr: ['VFR', 'VFR', 'VFR', 'VFR'],
    topo: ['Topographique', 'Topographic', 'Topografisch', 'Topográfica'],
    ifr: ['IFR', 'IFR', 'IFR', 'IFR'],
    ifrlow: ['IFR bas', 'Low IFR', 'IFR niedrig', 'IFR bajo'],
    ifrhigh: ['IFR haut', 'High IFR', 'IFR hoch', 'IFR alto'],
    transit: ['Transit basse altitude', 'Low-level transit', 'Tiefflug-Transit', 'Tránsito a baja altitud'],
    base: ['Fond seul', 'Base map only', 'Nur Hintergrund', 'Solo fondo'],
    yaml: ['Profil de la carte', 'The map’s own profile', 'Profil der Karte', 'Perfil del mapa']
  },
  libsFailed: ['Carte : un fichier du module n’a pas pu être chargé ({m}). Rechargez la page.',
    'Map: a file of the module could not be loaded ({m}). Reload the page.',
    'Karte: eine Datei des Moduls konnte nicht geladen werden ({m}). Seite neu laden.',
    'Mapa: no se pudo cargar un archivo del módulo ({m}). Recargue la página.'
  ],
  mbFlight: ['Vol', 'Flight', 'Flug', 'Vuelo'],
  mbMap: ['Carte fournie', 'Provided map', 'Mitgelieferte Karte', 'Mapa suministrado'],
  mRoles: {
    ORIGIN: ['départ', 'departure', 'Abflug', 'salida'],
    DESTINATION: ['arrivée', 'arrival', 'Ankunft', 'llegada'],
    TARGET: ['cible', 'target', 'Ziel', 'objetivo'],
    ALTERNATE: ['dégagement', 'alternate', 'Ausweichflugplatz', 'alternativo'],
    RDV: ['rendez-vous', 'rendezvous', 'Treffpunkt', 'encuentro']
  },
  mKinds: {
    search: ['Zone de recherche', 'Search zone', 'Suchzone', 'Zona de búsqueda'],
    exclusion: ['Zone d’exclusion', 'Exclusion zone', 'Sperrzone', 'Zona de exclusión'],
    mission: ['Zone de mission', 'Mission zone', 'Missionszone', 'Zona de misión']
  },
  lgMRoute: ['Route de la mission', 'Mission route', 'Missionsroute', 'Ruta de la misión'],
  wxTitle: ['Météo de la route', 'Route weather', 'Streckenwetter', 'Meteo de la ruta'],
  wxOffNone: ['Météo de la route : aucune prévision n’est disponible sur cette page.',
    'Route weather: no forecast is available on this page.',
    'Streckenwetter: auf dieser Seite ist keine Vorhersage verfügbar.', 'Meteo de la ruta: no hay previsión disponible en esta página.'
  ],
  wxOffShort: ['Météo de la route : la route a moins de deux points.', 'Route weather: the route has fewer than two points.',
    'Streckenwetter: die Route hat weniger als zwei Punkte.', 'Meteo de la ruta: la ruta tiene menos de dos puntos.'
  ],
  // SOG-0715 : le run de plus de 12 h dit son jour, son heure UTC et son âge en mots (modules/maps/wx_run.js) ; {h} porte déjà « h » (« 12 h »)
  wxRunOld: ['{m}, run du {d} à {h} UTC (il y a {a})', '{m}, run of {d} at {h} UTC ({a} ago)', '{m}, Lauf vom {d} um {h} UTC (vor {a})',
    '{m}, pasada del {d} a las {h} UTC (hace {a})'
  ],
  wxGetHint: ['lit la prévision et montre la coupe', 'reads the forecast and shows the cross-section',
    'liest die Vorhersage und zeigt den Schnitt',
    'lee la previsión y muestra el corte'
  ],
  wxRetry: ['Réessayer', 'Try again', 'Erneut versuchen', 'Reintentar'],
  wxEOffline: ['Hors ligne : la prévision ne peut pas être lue.', 'Offline: the forecast cannot be read.',
    'Offline: die Vorhersage kann nicht gelesen werden.',
    'Sin conexión: no se puede leer la previsión.'
  ],
  wxEBusy: ['Le lanceur est occupé (trop d’appels à la fois) : réessayez dans un instant.',
    'The launcher is busy (too many calls at once): try again in a moment.',
    'Der Starter ist ausgelastet (zu viele Aufrufe gleichzeitig): gleich erneut versuchen.',
    'El lanzador está ocupado (demasiadas llamadas a la vez): inténtelo en un momento.'
  ],
  wxERelay: ['La source n’a pas répondu à temps (délai de 15 s).', 'The source did not answer in time (15 s limit).',
    'Die Quelle hat nicht rechtzeitig geantwortet (Limit 15 s).', 'La fuente no respondió a tiempo (límite de 15 s).'
  ],
  wxEConn: ['La connexion a été coupée ou refusée par la source.', 'The connection was cut or refused by the source.',
    'Die Verbindung wurde von der Quelle getrennt oder abgelehnt.', 'La fuente cortó o rechazó la conexión.'
  ],
  wxEQuota: ['Limite du jour de la source atteinte : réessayez plus tard.', 'The source’s daily limit is reached: try again later.',
    'Das Tageslimit der Quelle ist erreicht: später erneut versuchen.', 'Se alcanzó el límite diario de la fuente: inténtelo más tarde.'
  ],
  wxEFail2: ['La prévision n’a pas pu être lue.', 'The forecast could not be read.', 'Die Vorhersage konnte nicht gelesen werden.',
    'No se pudo leer la previsión.'
  ],
  wxLabel: ['Coupe météo le long de la route', 'Weather cross-section along the route', 'Wetterschnitt entlang der Route',
    'Corte meteorológico a lo largo de la ruta'
  ],
  wxGetting: ['Lecture de la météo de la route…', 'Reading the route weather…', 'Streckenwetter wird gelesen…',
    'Leyendo el tiempo de la ruta…'
  ],
  wxWait: ['limite par minute de la source : reprise dans {n} s', 'the source’s per-minute limit: resuming in {n} s',
    'Minutenlimit der Quelle: weiter in {n} s',
    'límite por minuto de la fuente: se reanuda en {n} s'
  ],
  wxETimeout: ['La lecture a dépassé 20 s (la source ou le lanceur est lent ou occupé).',
    'The reading took over 20 s (the source or the launcher is slow or busy).',
    'Das Lesen dauerte über 20 s (die Quelle oder der Launcher ist langsam oder beschäftigt).',
    'La lectura superó los 20 s (la fuente o el lanzador está lento u ocupado).'
  ],
  wxELevel: ['Ce vol n’a pas de niveau de croisière : la coupe ne peut pas être calculée.',
    'This flight has no cruise level: the cross-section cannot be computed.',
    'Dieser Flug hat keine Reiseflughöhe: der Schnitt kann nicht berechnet werden.',
    'Este vuelo no tiene nivel de crucero: no se puede calcular el corte.'
  ],
  wxEPoints: ['La route a moins de deux points : il n’y a rien à couper.', 'The route has fewer than two points: nothing to cut.',
    'Die Route hat weniger als zwei Punkte: nichts zu schneiden.', 'La ruta tiene menos de dos puntos: nada que cortar.'
  ],
  wxEEmpty: ['La source n’a rien rendu pour cette route.', 'The source returned nothing for this route.',
    'Die Quelle lieferte nichts für diese Route.',
    'La fuente no devolvió nada para esta ruta.'
  ],
  wxReading: ['Lecture de la prévision gardée…', 'Reading the stored forecast…', 'Gespeicherte Vorhersage wird gelesen…',
    'Leyendo la previsión guardada…'
  ],
  wxNone: ['Pas de prévision chargée :', 'No forecast loaded:', 'Keine Vorhersage geladen:', 'Sin previsión cargada:'],
  // le message nomme le vol (Atmosphère garde une prévision par vol : laquelle manque ?)
  wxNoneFor: ['Pas de prévision pour {f} :', 'No forecast for {f}:', 'Keine Vorhersage für {f}:', 'Sin previsión para {f}:'],
  wxOpen: ['ouvrir Météo', 'open Weather', 'Wetter öffnen', 'abrir Meteo'],
  wxFail: ['Coupe météo indisponible (module non chargé hors ligne)', 'Weather cross-section unavailable (module not loaded offline)',
    'Wetterschnitt nicht verfügbar (Modul offline nicht geladen)', 'Corte meteorológico no disponible (módulo no cargado sin conexión)'
  ],
  wxStrips: [
    ['Nébul. basse', 'Low cloud', 'Tiefe Bew.', 'Nub. baja'],
    ['moyenne', 'mid', 'mittel', 'media'],
    ['haute', 'high', 'hoch', 'alta'],
    ['Précip.', 'Precip.', 'Niederschl.', 'Precip.'],
    ['Visi < 8 km', 'Vis < 8 km', 'Sicht < 8 km', 'Visib. < 8 km']
  ],
  sheetSize: ['Hauteur du bloc de données : toucher ou glisser', 'Data block height: tap or drag',
    'Höhe des Datenblocks: antippen oder ziehen', 'Altura del bloque de datos: tocar o arrastrar'
  ],
  sheetNames: [
    ['réduit', 'collapsed', 'eingeklappt', 'reducido'],
    ['normal', 'default', 'normal', 'normal'],
    ['agrandi', 'expanded', 'erweitert', 'ampliado']
  ],
  tuneRange: ['de {a} à {b}', 'from {a} to {b}', 'von {a} bis {b}', 'de {a} a {b}'],
  tuneNoLimit: ['sans limite', 'no limit', 'ohne Grenze', 'sin límite'],
  tuneFrom: ['à partir de {a}', 'from {a}', 'ab {a}', 'desde {a}'],
  tuneMin: ['Seuil bas de {e}', 'Lower threshold of {e}', 'Untere Schwelle von {e}', 'Umbral inferior de {e}'],
  tuneMax: ['Seuil haut de {e}', 'Upper threshold of {e}', 'Obere Schwelle von {e}', 'Umbral superior de {e}'],
  tuneSaveCo: ['Enregistrer pour la compagnie', 'Save for the airline', 'Für die Fluggesellschaft speichern',
    'Guardar para la aerolínea'
  ],
  tuneVis: ['{e} : dessiné (case « {l} » du panneau Couches)', '{e}: drawn ({l} box of the Layers panel)',
    '{e}: gezeichnet (Kästchen „{l}“ im Bereich Ebenen)', '{e}: dibujado (casilla «{l}» del panel Capas)'
  ],
  tuneResetVis: ['Remettre les cases', 'Reset the boxes', 'Kästchen zurücksetzen', 'Restablecer las casillas'],
  tuneResetZoom: ['Remettre les curseurs', 'Reset the sliders', 'Regler zurücksetzen', 'Restablecer los cursores'],
  tuneSaveDev: ['Garder sur cet appareil', 'Keep on this device', 'Auf diesem Gerät behalten', 'Guardar en este dispositivo'],
  // d'où viennent les seuils du mode montré : propres à la compagnie, repris d'un autre mode, ou intégrés
  tuneSrc: {
    own: ['Seuils du mode {m} : réglés pour la compagnie.', 'Thresholds of the {m} mode: set for the airline.',
      'Schwellen des Modus {m}: für die Fluggesellschaft eingestellt.', 'Umbrales del modo {m}: ajustados para la aerolínea.'
    ],
    from: [
      'Seuils du mode {m} : jamais réglés pour la compagnie, repris du mode {f} ; « Enregistrer pour la compagnie » en fait les siens.',
      'Thresholds of the {m} mode: never set for the airline, taken from the {f} mode; “Save for the airline” makes them its own.',
      'Schwellen des Modus {m}: nie für die Fluggesellschaft eingestellt, aus dem Modus {f} übernommen; „Für die Fluggesellschaft speichern“ macht sie zu eigenen.',
      'Umbrales del modo {m}: nunca ajustados para la aerolínea, tomados del modo {f}; «Guardar para la aerolínea» los hace propios.'
    ],
    none: ['Seuils du mode {m} : valeurs intégrées, rien n\'est réglé pour la compagnie.',
      'Thresholds of the {m} mode: built-in values, nothing is set for the airline.',
      'Schwellen des Modus {m}: eingebaute Werte, für die Fluggesellschaft ist nichts eingestellt.',
      'Umbrales del modo {m}: valores integrados, nada ajustado para la aerolínea.'
    ]
  },
  tuneCoLevel: ['Enregistrer pour la compagnie demande le niveau Complet (Réglages) : les seuils restent sur cet appareil.',
    'Saving for the airline needs the Full level (Settings): the thresholds stay on this device.',
    'Für die Fluggesellschaft speichern erfordert die Stufe Vollständig (Einstellungen): die Schwellen bleiben auf diesem Gerät.',
    'Guardar para la aerolínea requiere el nivel Completo (Ajustes): los umbrales quedan en este dispositivo.'
  ],
  tuneSavedCo: ['Seuils du mode {m} enregistrés pour la compagnie.', 'Thresholds of the {m} mode saved for the airline.',
    'Schwellen des Modus {m} für die Fluggesellschaft gespeichert.', 'Umbrales del modo {m} guardados para la aerolínea.'
  ],
  tuneSavedDev: ['Seuils du mode {m} gardés sur cet appareil.', 'Thresholds of the {m} mode kept on this device.',
    'Schwellen des Modus {m} auf diesem Gerät behalten.', 'Umbrales del modo {m} guardados en este dispositivo.'
  ],
  tuneRO: ['Lecture seule sur un téléphone : réglez les seuils sur un écran ou une tablette.',
    'Read only on a phone: set the thresholds on a screen or a tablet.',
    'Auf dem Telefon nur lesbar: stellen Sie die Schwellen auf einem Bildschirm oder Tablet ein.',
    'Solo lectura en un teléfono: ajuste los umbrales en una pantalla o una tableta.'
  ],
  detailHelp: [
    'Agit comme si le zoom était différent : un cran = un niveau de zoom, moins de détails à gauche, plus à droite. Ce que chaque zoom montre est réglé par l\'administrateur.',
    'Acts as if the zoom were different: one step = one zoom level, fewer details to the left, more to the right. What each zoom shows is set by the administrator.',
    'Wirkt, als wäre der Zoom ein anderer: eine Stufe = eine Zoomstufe, links weniger Details, rechts mehr. Was jeder Zoom zeigt, legt der Administrator fest.',
    'Actúa como si el zoom fuera otro: un paso = un nivel de zoom, menos detalles a la izquierda, más a la derecha. Lo que muestra cada zoom lo fija el administrador.'
  ],
  tipMore: ['+{n} autre(s)', '+{n} more', '+{n} weitere', '+{n} más'],
  close: ['Fermer', 'Close', 'Schließen', 'Cerrar'],
  // SOG-0850 (l'ergonome, 09/12) : le titre de la fiche d'un terrain, son code et son nom (le code seul sans nom) ; « Points de report VFR » en intertitre
  adCardTitle: ['{ad} · {n}', '{ad} · {n}', '{ad} · {n}', '{ad} · {n}'],
  // le genre d'une hélistation sans code, en tête de sa fiche (ad_bare.js : son nom pour titre, ce mot et sa position)
  adHeliKind: ['Hélistation', 'Heliport', 'Hubschrauberlandeplatz', 'Helipuerto'],
  // SOG-0846, lot 2 (the ergonomist, 8 Dec 2026 and 2 Jan 2027): the sheet of a site of BASULM — its status in OUR words (the closed table of AeroDB, basulm.js;
  // never BASULM's label), the date of the export, the reminder; en, de, es proposed by Features, corrected by the ergonomist on 2 Jan 2027 (« CAP » is the public air traffic)
  hydroStatus: {
    HROO: ['Restreinte, sur autorisation', 'Restricted, prior permission required', 'Eingeschränkt, nur mit Genehmigung',
      'Restringida, con autorización'
    ],
    HPOO: ['Privée, sur autorisation', 'Private, by permission', 'Privat, mit Genehmigung', 'Privada, con autorización'],
    HOOO: ['Ouverte aux ULM, sur autorisation', 'Open to microlights, by permission', 'Für UL offen, mit Genehmigung',
      'Abierta a los ULM, con autorización'
    ],
    HAOV: ['Réglementée, ouverte aux ULM, usage occasionnel', 'Regulated, open to microlights, occasional use',
      'Reglementiert, für UL offen, gelegentliche Nutzung',
      'Regulada, abierta a los ULM, uso ocasional'
    ],
    HCOF: ['Hydrobase ouverte à la CAP et aux ULM', 'Water aerodrome open to public air traffic and microlights',
      'Wasserflugplatz, offen für den öffentlichen Luftverkehr und UL',
      'Hidrobase abierta a la circulación aérea pública y a los ultraligeros'
    ]
  },
  hydroExport: ['Export BASULM du {date}.', 'BASULM export of {date}.', 'BASULM-Export vom {date}.', 'Exportación de BASULM del {date}.'],
  hydroWarn: ['Source non officielle (BASULM)\u202f: à vérifier avant le vol.', 'Unofficial source (BASULM): check before the flight.',
    'Keine amtliche Quelle (BASULM): vor dem Flug prüfen.', 'Fuente no oficial (BASULM): verificar antes del vuelo.'
  ],
  // K2857 (l'ergonome, 23 déc. 2026) : la ligne « Terrains » en tête de Couches, sans case, et les mots de sa légende que la base ne donne pas (surfaceWord d'AeroDB donne
  // « piste revêtue » et « plan d'eau ») : le rond sans barre ne dit que l'absence d'une piste revêtue connue ; sans crans, militaire ou privé
  adLayer: ['Terrains', 'Aerodromes', 'Flugplätze', 'Aeródromos'],
  // les terrains fermés ne sont pas dessinés (f7b86c96cd) : la ligne le dit, jamais un silence (l'ergonome, 29 déc. 2026, ses mots)
  adShutNote: ['Les terrains fermés ne sont pas dessinés\u202f; la recherche les trouve.',
    'Closed airfields are not drawn; search finds them.',
    'Geschlossene Plätze werden nicht gezeichnet; die Suche findet sie.',
    'Los aeródromos cerrados no se dibujan; la búsqueda los encuentra.'
  ],
  adLgNoPaved: ['sans piste revêtue connue', 'no known paved runway', 'keine bekannte befestigte Piste',
    'sin pista pavimentada conocida'
  ],
  adLgMilPriv: ['militaire ou privé', 'military or private', 'militärisch oder privat', 'militar o privado'],
  vfrSub: ['Points de report VFR', 'VFR reporting points', 'VFR-Meldepunkte', 'Puntos de notificación VFR'],
  // SOG-0946 (l'ergonome, 18/12) : la case « Points de report VFR » décochée, la fiche liste toujours les points et dit pourquoi la carte ne les dessine pas ;
  // la forme de lgCorr, le nom de la case lu dans sa clé (layerNames.vrp), jamais recopié
  vfrOffMap: ['Non dessinés sur la carte : cochez « {l} » dans {c}.', 'Not drawn on the map: tick "{l}" in {c}.',
    'Nicht auf der Karte gezeichnet: Setzen Sie den Haken bei „{l}“ unter {c}.', 'No dibujados en el mapa: marque «{l}» en {c}.'
  ],
  // SOG-0850 (la maquette validée, ebdc7a472) : la section « Cartes » de la fiche ; les plis portent les mots des groupes du choix (chGrp)
  adCharts: ['Cartes', 'Charts', 'Karten', 'Cartas'],
  // SOG-0850 (l'ergonome, 09/12) : ni lanceur sur l'appareil, ni lecteur des originaux : le silence devient cette phrase ; français seul, dette SOG-0680
  adChNoLauncher: ['Pas de lanceur sur cet appareil.', 'No launcher on this device.', 'Kein Starter auf diesem Gerät.',
    'No hay lanzador en este dispositivo.'
  ],
  // un appareil sur le lanceur d'un autre poste (`paired`) : il y a un lanceur, ailleurs (l'ergonome, 09/12) ; français seul, dette SOG-0680
  adChPaired: ['Les cartes se superposent seulement sur le poste du lanceur.',
    'The charts overlay only on the launcher’s workstation.',
    'Die Karten werden nur auf dem Rechner des Launchers überlagert.',
    'Las cartas se superponen solo en el equipo del lanzador.'
  ],
  // SOG-0843 (14 déc., l'ergonome) : « rien à superposer » disparaît ; UNE ligne de cause par genre, la première qui tient ; une feuille calée se nomme par son titre, sinon
  // les autres pages d'une VAC dont des feuilles sont calées, lues et pas calées (sauf celles jugées « pas un plan ») : UNE ligne groupée sous ses feuilles, en lien vers
  // cette VAC dans Maintenance › Cartes (l'ergonome, 23 déc. 2026) ; [singulier, pluriel], l'accord par frame/lib/plural.js
  flPagesUncal: [
    ['{n} autre page de cette VAC n’est pas calée.', '{n} other page of this VAC is not georeferenced.',
      '{n} weitere Seite dieser VAC ist nicht georeferenziert.', '{n} página más de esta VAC no está georreferenciada.'
    ],
    ['{n} autres pages de cette VAC ne sont pas calées.', '{n} other pages of this VAC are not georeferenced.',
      '{n} weitere Seiten dieser VAC sind nicht georeferenziert.', '{n} páginas más de esta VAC no están georreferenciadas.'
    ]
  ],
  // UNE phrase pour toute carte dont le calage automatique a échoué, le sigle en paramètre (l'ergonome, 14 déc. : pas de textes jumeaux) : VAC, VACH, IAC
  // le relais, 15 déc. (l'ergonome : une cause sans sortie est refusée) : la phrase mène à Maintenance › Cartes (#data?view=planches, l'entrée du cadre 2cd6ded40b) ;
  // elle n'est dite que sur le poste du lanceur (l'index des pages lu ici : `known`), là où l'entrée existe ; {link} : le lien (flNoCalWhere)
  flCauseNoCal: ['{s} non superposable : son calage automatique a échoué.',
    '{s} chart cannot be overlaid: its automatic georeferencing failed.',
    '{s}-Karte nicht überlagerbar: die automatische Georeferenzierung ist fehlgeschlagen.',
    '{s} no superponible: su georreferenciación automática ha fallado.'
  ],
  // le calage de la carte jugé « faux » (f32aa1d4b4 ; l'ergonome, 17/12) : vrai pour un verdict de l'utilisateur comme pour un verdict livré, sans dire qui a jugé
  flCauseBad: ['{s} non superposable : son calage a été jugé faux.',
    '{s} chart cannot be overlaid: its georeferencing was judged wrong.',
    '{s}-Karte nicht überlagerbar: ihre Georeferenzierung wurde als falsch beurteilt.',
    '{s} no superponible: su georreferenciación se juzgó errónea.'
  ],
  flNoCalWhere: ['Maintenance › Cartes', 'Maintenance › Charts', 'Wartung › Karten', 'Mantenimiento › Cartas'],
  adChUnread: ['Cartes pas encore lues.', 'Charts not read yet.', 'Karten noch nicht gelesen.', 'Cartas aún no leídas.'],
  // la phrase a (le relais et l'ergonome, 15/12 : une phrase par cause RÉELLE, « ouvrez-la » seulement si l'ouvrir suffit ; AeroDB 929f535928) : la quatrième cause, au niveau du terrain
  // (AeroDB.chartReadCause : 'reading', la lecture des cartes tourne : elles le seront sans rien faire)
  adChReading: ['Lecture des cartes de ce poste en cours.', 'The charts of this workstation are being read.',
    'Die Karten dieses Rechners werden gelesen.',
    'Lectura de las cartas de este equipo en curso.'
  ],
  // une carte d'un cycle passé, absente du poste : le lanceur ne garde pas une carte d'un cycle purgé, l'ouvrir ne suffit pas
  // l'ergonome, 15/12 : un geste n'a qu'un nom — le bouton de Données est « Lire les cartes » (Données › Procédures › Cartes du poste) ; {link} : le chemin, en lien
  // le cycle passé (l'ergonome, 16/12, d'après les faits d'AeroDB) : le POSTE est resté à l'ancien cycle — « Lire les cartes » ne lit que ce qui est sur le poste et ne
  // ramène pas une carte absente ; le geste est la mise à jour de la base, en tête de Données
  flCauseOld: ['Carte {s} d’un cycle passé : ce poste n’a pas le cycle en vigueur. Mettez la base à jour dans {link}.',
    '{s} chart of a past cycle: this workstation does not have the cycle in force. Update the base in {link}.',
    '{s}-Karte eines früheren Zyklus: Dieser Rechner hat nicht den gültigen Zyklus. Aktualisieren Sie die Basis unter {link}.',
    'Carta {s} de un ciclo pasado: este equipo no tiene el ciclo vigente. Actualice la base en {link}.'
  ],
  // {link} : « Données », en lien vers la tête de la page, où est le bouton — sans le nommer : il s'appelle « Mettre à jour » ou « Tout mettre à jour » selon ce
  // qu'il y a à refaire (l'ergonome, 16/12 : écrit en dur, un nom désignerait une fois sur deux un bouton absent)
  flDataWhere: ['Données', 'Data', 'Daten', 'Datos'],
  // « Données » sous le niveau Complet (sur place, flight_charts.js dataTap) : la base de ce poste n'a rien à mettre à jour
  flDataNothing: ['La base de ce poste est à jour.', 'The database of this computer is up to date.',
    'Die Datenbank dieses Rechners ist aktuell.',
    'La base de este equipo está al día.'
  ],
  // le VOL cite une carte d'un cycle ancien, le poste à jour : elle n'est plus publiée — sans geste ni promesse
  flCauseGone: ['Carte {s} citée par le vol : elle n’est plus publiée dans le cycle en vigueur.',
    '{s} chart cited by the flight: it is no longer published in the cycle in force.',
    '{s}-Karte vom Flug genannt: Sie wird im gültigen Zyklus nicht mehr veröffentlicht.',
    'Carta {s} citada por el vuelo: ya no se publica en el ciclo vigente.'
  ],
  // la cause 1 (l'ergonome, 15/12 : la phrase VRAIE jusqu'au bout du geste) : la carte ouverte est lue tout de suite par le lanceur, toujours (AeroDB e7245973e0)
  flCauseAbsent: ['Carte {s} pas encore sur ce poste : ouvrez-la, le lanceur la garde et la lit.',
    '{s} chart not yet on this workstation: open it and the launcher keeps it and reads it.',
    '{s}-Karte noch nicht auf diesem Rechner: Öffnen Sie sie, der Launcher behält und liest sie.',
    'Carta {s} aún no en este equipo: ábrala y el lanzador la guarda y la lee.'
  ],
  // K1787 (l'ergonome, 15/12) : une carte lue sur ce poste et pas calée, d'un genre que le lecteur ne tente pas (cause no-auto ; les SID et STAR sont tentées depuis AeroDB dcad890aac, K2997). {cause} : la cause de la table commune
  // (frame/lib/kept_charts.js, no-auto ; l'ergonome, 22 déc. 2026 : plus de phrase jumelle ici), suivie du geste « Caler à la main » (flight_charts.js noAutoHtml)
  flCauseNoAuto: ['{s} non superposable : {cause}.', '{s} chart cannot be overlaid: {cause}.', '{s}-Karte nicht überlagerbar: {cause}.',
    '{s} no superponible: {cause}.'
  ],
  // les causes répétées (l'ergonome, 15/12) : quand deux cartes ou plus d'un même groupe ont la même cause, chaque ligne dit la cause courte, en gris, et la phrase
  // et son geste viennent UNE fois au pied du groupe, au pluriel ; une carte seule garde la phrase entière
  flCauseShort: {
    absent: ['pas encore sur ce poste', 'not yet on this workstation', 'noch nicht auf diesem Rechner', 'aún no en este equipo'],
    old: ['cycle passé, poste pas à jour', 'past cycle, workstation not up to date', 'früherer Zyklus, Rechner nicht aktuell',
      'ciclo pasado, equipo no actualizado'
    ],
    gone: ['plus publiée', 'no longer published', 'nicht mehr veröffentlicht', 'ya no publicada'],
    failed: ['calage automatique échoué', 'automatic georeferencing failed', 'automatische Georeferenzierung fehlgeschlagen',
      'georreferenciación automática fallida'
    ],
    noauto: ['pas de calage automatique', 'no automatic georeferencing', 'keine automatische Georeferenzierung',
      'sin georreferenciación automática'
    ],
    bad: ['calage jugé faux', 'georeferencing judged wrong', 'Georeferenzierung als falsch beurteilt',
      'georreferenciación juzgada errónea'
    ]
  },
  flCauseMany: {
    absent: ['Cartes {s} pas encore sur ce poste : ouvrez-les, le lanceur les garde et les lit.',
      '{s} charts not yet on this workstation: open them and the launcher keeps them and reads them.',
      '{s}-Karten noch nicht auf diesem Rechner: Öffnen Sie sie, der Launcher behält und liest sie.',
      'Cartas {s} aún no en este equipo: ábralas y el lanzador las guarda y las lee.'
    ],
    old: ['Cartes {s} d’un cycle passé : ce poste n’a pas le cycle en vigueur. Mettez la base à jour dans {link}.',
      '{s} charts of a past cycle: this workstation does not have the cycle in force. Update the base in {link}.',
      '{s}-Karten eines früheren Zyklus: Dieser Rechner hat nicht den gültigen Zyklus. Aktualisieren Sie die Basis unter {link}.',
      'Cartas {s} de un ciclo pasado: este equipo no tiene el ciclo vigente. Actualice la base en {link}.'
    ],
    gone: ['Cartes {s} citées par le vol : elles ne sont plus publiées dans le cycle en vigueur.',
      '{s} charts cited by the flight: they are no longer published in the cycle in force.',
      '{s}-Karten vom Flug genannt: Sie werden im gültigen Zyklus nicht mehr veröffentlicht.',
      'Cartas {s} citadas por el vuelo: ya no se publican en el ciclo vigente.'
    ],
    failed: ['Cartes {s} non superposables : leur calage automatique a échoué.',
      '{s} charts cannot be overlaid: their automatic georeferencing failed.',
      '{s}-Karten nicht überlagerbar: die automatische Georeferenzierung ist fehlgeschlagen.',
      'Cartas {s} no superponibles: su georreferenciación automática ha fallado.'
    ],
    noauto: ['Cartes {s} non superposables : {cause}.', '{s} charts cannot be overlaid: {cause}.',
      '{s}-Karten nicht überlagerbar: {cause}.',
      'Cartas {s} no superponibles: {cause}.'
    ],
    bad: ['Cartes {s} non superposables : leur calage a été jugé faux.',
      '{s} charts cannot be overlaid: their georeferencing was judged wrong.',
      '{s}-Karten nicht überlagerbar: ihre Georeferenzierung wurde als falsch beurteilt.',
      'Cartas {s} no superponibles: su georreferenciación se juzgó errónea.'
    ]
  },
  // SOG-0850 (la maquette ebdc7a472) : le sous-pli d'une sorte dont une procédure est choisie pour le vol (elle reste une ligne directe)
  flOther: {
    app: ['Autres approches', 'Other approaches', 'Weitere Anflüge', 'Otras aproximaciones'],
    sid: ['Autres départs', 'Other departures', 'Weitere Abflüge', 'Otras salidas'],
    star: ['Autres arrivées', 'Other arrivals', 'Weitere Ankünfte', 'Otras llegadas']
  },
  vfrLabel: ['Extrait des cartes VAC, à vérifier : ce n\'est pas l\'itinéraire publié, la carte VAC fait foi.',
    'Extracted from the VAC charts, to be checked: this is not the published route, the VAC chart prevails.',
    'Aus den VAC-Karten entnommen, zu prüfen: dies ist nicht die veröffentlichte Route, maßgeblich ist die VAC-Karte.',
    'Extraído de las cartas VAC, a verificar: no es el itinerario publicado, la carta VAC es la que vale.'
  ],
  // l'ergonome, 14/12 : l'étiquette nomme l'OBJET (« VFR » : points de report, séquences, tour de piste), pas sa source — « VAC » faisait
  // croire à une carte VAC affichée ; la source (« lu de la VAC ») reste dans la fiche
  vfrMap: ['VFR, à vérifier', 'VFR, to be checked', 'VFR, zu prüfen', 'VFR, a verificar'],
  // SOG-0889 (a), l'ergonome 10/12 : l'avertissement parle de ce qui est dessiné ; seuls des tracés relus montrés : la phrase courte et l'étiquette « relu » (« relu » et « à vérifier » côte à côte se contredisent)
  vfrLabelRead: ['La carte VAC fait foi.', 'The VAC chart prevails.', 'Maßgeblich ist die VAC-Karte.', 'La carta VAC es la que vale.'],
  // SOG-0957 (l'ergonome, 18/12) : seuls des tracés TROUVÉS par le lecteur sont à vérifier (vacTone 'found') : la phrase dit ce qui est dessiné
  vfrLabelFound: ['Tracés extraits de la carte VAC, à vérifier : la carte VAC fait foi.',
    'Tracks extracted from the VAC chart, to be checked: the VAC chart prevails.',
    'Aus der VAC-Karte entnommene Verläufe, zu prüfen: maßgeblich ist die VAC-Karte.',
    'Trazados extraídos de la carta VAC, a verificar: la carta VAC es la que vale.'
  ],
  // SOG-0957 (l'ergonome, 18/12) : des tracés trouvés par le lecteur, rien de dessiné — la première cause qui s'applique, une ligne (circuits.js foundCause) ; {link} :
  // « Maintenance › Cartes » en lien (flNoCalWhere). 'judged' : les TRACÉS jugés faux par le pilote (seen.judgedBad, SOG-0960), les mots du bouton « Tracés faux » de Cartes
  // (planches_texts.js tracksBad : faux, wrong, falsch, erróneos ; « Verläufe » comme lui)
  foundCause: {
    judged: ['Tracés trouvés sur la VAC, non dessinés : vous les avez jugés faux dans {link}.',
      'Tracks found on the VAC, not drawn: you judged them wrong in {link}.',
      'Auf der VAC gefundene Verläufe, nicht gezeichnet: Sie haben sie unter {link} als falsch beurteilt.',
      'Trazados encontrados en la VAC, no dibujados: los juzgó erróneos en {link}.'
    ],
    nocal: ['Tracés trouvés sur la VAC, non dessinés : leur feuille n’est pas calée. Calez-la dans {link}.',
      'Tracks found on the VAC, not drawn: their sheet is not georeferenced. Georeference it in {link}.',
      'Auf der VAC gefundene Verläufe, nicht gezeichnet: ihr Blatt ist nicht georeferenziert. Georeferenzieren Sie es unter {link}.',
      'Trazados encontrados en la VAC, no dibujados: su hoja no está georreferenciada. Georreferénciela en {link}.'
    ],
    outside: ['Tracés trouvés sur la VAC, non dessinés : ils sortent du cadre calé. Voyez la carte dans {link}.',
      'Tracks found on the VAC, not drawn: they fall outside the georeferenced frame. See the chart in {link}.',
      'Auf der VAC gefundene Verläufe, nicht gezeichnet: sie liegen außerhalb des georeferenzierten Rahmens. Sehen Sie sich die Karte unter {link} an.',
      'Trazados encontrados en la VAC, no dibujados: salen del marco georreferenciado. Vea la carta en {link}.'
    ],
    launcher: ['Tracés de la VAC : pas reçus du lanceur.', 'VAC tracks: not received from the launcher.',
      'Verläufe der VAC: nicht vom Starter erhalten.',
      'Trazados de la VAC: no recibidos del lanzador.'
    ]
  },
  vfrMapRead: ['VFR, relu', 'VFR, reviewed', 'VFR, geprüft', 'VFR, revisado'],
  vfrNone: ['Aucun point de report VFR importé pour ce terrain.', 'No VFR reporting point imported for this aerodrome.',
    'Für diesen Flugplatz sind keine VFR-Meldepunkte importiert.', 'Ningún punto de notificación VFR importado para este aeródromo.'
  ],
  vfrHover: ['{c} : toucher pour les voir', '{c}: tap to see them', '{c}: zum Ansehen antippen', '{c}: toque para verlos'],
  navAlso: ['aussi ici : {l}', 'also here: {l}', 'auch hier: {l}', 'también aquí: {l}'],
  vfrVacOff: ['position VAC à {n} NM', 'VAC position {n} NM away', 'VAC-Position {n} NM entfernt', 'posición VAC a {n} NM'],
  vfrVacCode: ['code VAC : {c}', 'VAC code: {c}', 'VAC-Code: {c}', 'código VAC: {c}'],
  vfrPoints: ['Points de report ({n})', 'Reporting points ({n})', 'Meldepunkte ({n})', 'Puntos de notificación ({n})'],
  vfrBaseCount: ['{n} points de report', '{n} reporting points', '{n} Meldepunkte', '{n} puntos de notificación'],
  vfrSeqCount: ['{r} séquences VAC', '{r} VAC sequences', '{r} VAC-Sequenzen', '{r} secuencias VAC'],
  followLine: ['{id} {t}', '{id} {t}', '{id} {t}', '{id} {t}'],
  // sans vitesse (ni sol réelle, ni du plan) : la distance seule, aucun temps (l'ergonome, 14/12 : « NEPIX 62 NM → 125° »)
  followLineNm: ['{id} {d} NM', '{id} {d} NM', '{id} {d} NM', '{id} {d} NM'],
  followPointNm: ['{id} · {d} NM', '{id} · {d} NM', '{id} · {d} NM', '{id} · {d} NM'],
  followNext: ['Prochain point', 'Next point', 'Nächster Punkt', 'Próximo punto'],
  followPoint: ['{id} · {t} ({d} NM)', '{id} · {t} ({d} NM)', '{id} · {t} ({d} NM)', '{id} · {t} ({d} NM)'],
  // la route du plan, jamais un « cap » : ni vent ni dérive ne sont comptés (l'ergonome, 14 déc.)
  followThen: ['ensuite route {h}° vers {id}', 'then track {h}° to {id}', 'danach Kurs {h}° nach {id}', 'luego derrota {h}° a {id}'],
  followDescent: ['Descente', 'Descent', 'Sinkflug', 'Descenso'],
  followDescending: ['en descente', 'descending', 'im Sinkflug', 'en descenso'],
  followPlanned: ['Prévu au point', 'Planned at the point', 'Geplant am Punkt', 'Previsto en el punto'],
  followSafety: ['Sécurité', 'Safety', 'Sicherheit', 'Seguridad'],
  // SOG-0843 L1 (la maquette validée) : « Direct vers… » (le libellé du champ du direct de Carburant) et « Aides radio » (le titre du bloc de Carburant) ; « Aucune aide… » : sa phrase
  followDirect: ['Direct vers…', 'Direct to…', 'Direkt zu…', 'Directo a…'],
  followAids: ['Aides radio', 'Radio aids', 'Funknavigationshilfen', 'Radioayudas'],
  // SOG-0843 L2 (la maquette validée) : « Cartes du vol », le pli du dégagement (« Départ », « Arrivée » : adProcDep, adProcArr ; « Carte » : adProcChart) ; les
  // titres quand l'index des pages n'en donne pas : la sorte, ou la procédure choisie par son nom ({r} : « RWY 21  » ou rien)
  flCharts: ['Cartes du vol', 'Flight charts', 'Karten des Flugs', 'Cartas del vuelo'],
  flFoldAltn: ['Dégagement', 'Alternate', 'Ausweichflugplatz', 'Alternativo'],
  // les mots d'une VAC (VACH) sont ceux de frame/lib/kept_charts.js (VISUAL_WORD, SOG-1043), lus aussi par Maintenance › Cartes : « Carte à vue », et
  // « Approche à vue » ou « Atterrissage à vue » seulement quand AeroDB marque la page (`sight`, SOG-1030)
  flChartKind: {
    VAC: VISUAL_WORD[''].VAC,
    VACH: VISUAL_WORD[''].VACH,
    ADC: ['Carte d’aérodrome (ADC)', 'Aerodrome chart (ADC)', 'Flugplatzkarte (ADC)', 'Plano de aeródromo (ADC)'],
    GMC: ['Mouvements au sol (GMC)', 'Ground movement (GMC)', 'Rollverkehr (GMC)', 'Movimiento en tierra (GMC)'],
    APDC: ['Stationnement (APDC)', 'Parking (APDC)', 'Abstellflächen (APDC)', 'Estacionamiento (APDC)']
  },
  // lus par sheetParts seul (chart_overlay.js) : une page marquée « approche à vue » ou « atterrissage à vue »
  flChartApproach: VISUAL_WORD.approach,
  flChartLanding: VISUAL_WORD.landing,
  flChartSid: ['SID {r}— {n}', 'SID {r}— {n}', 'SID {r}— {n}', 'SID {r}— {n}'],
  flChartStar: ['STAR — {n}', 'STAR — {n}', 'STAR — {n}', 'STAR — {n}'],
  // SOG-0843 « périmé » : une carte d'un cycle ancien, montrée et marquée ({w} : le mot procStale, {c} : la date du cycle) ; le sens dans l'infobulle
  flChartCycle: ['{w} · cycle du {c}', '{w} · cycle of {c}', '{w} · Zyklus vom {c}', '{w} · ciclo del {c}'],
  // SOG-0850 (l'ergonome, 09/12) : « périmé » dit une fois au niveau le plus haut entièrement périmé d'un même cycle ({c} : la date du cycle) ;
  // français seul, dette de traduction
  flOldAll: ['Cartes périmées : cycle du {c}.',
    'Charts out of date: cycle of {c}.',
    'Karten veraltet: Zyklus vom {c}.',
    'Cartas caducadas: ciclo del {c}.'
  ],
  flOldAll0: ['Cartes périmées.', 'Charts out of date.', 'Karten veraltet.', 'Cartas caducadas.'],
  flOldSub: ['périmées', 'out of date', 'veraltet', 'caducadas'],
  flOldCyc: ['cycle du {c}', 'cycle of {c}', 'Zyklus vom {c}', 'ciclo del {c}'],
  flChartOld: ['Carte d’un cycle antérieur au cycle en vigueur', 'Chart of a cycle earlier than the current one',
    'Karte eines früheren Zyklus als des gültigen', 'Carta de un ciclo anterior al vigente'
  ],
  // SOG-0843 lot 4 : « Superposer » (la maquette), la pastille de la carte posée, l'échec (les mots de l'ergonome)
  flLay: ['Superposer', 'Overlay', 'Überlagern', 'Superponer'],
  flLayOff: ['Retirer la carte posée', 'Remove the overlaid chart', 'Überlagerte Karte entfernen', 'Quitar la carta superpuesta'],
  layOpacity: ['Opacité de la carte', 'Chart opacity', 'Deckkraft der Karte',
    'Opacidad de la carta'
  ], // le nom du curseur de la pastille pour le lecteur d'écran (aucun libellé écrit)
  flLayAuto: ['calage automatique, à vérifier', 'automatic georeferencing, to be checked', 'automatische Georeferenzierung, zu prüfen',
    'georreferenciación automática, por verificar'
  ],
  // la suite du lot 4 (le relais, 09/12) : la carte posée hors de l'écran, l'action qui y amène la vue, l'infobulle du titre de la pastille
  flLayAway: ['Carte posée hors de l’écran.', 'Chart laid off the screen.', 'Überlagerte Karte außerhalb des Bildschirms.',
    'Carta superpuesta fuera de la pantalla.'
  ],
  flLaySee: ['Voir', 'Show', 'Anzeigen', 'Ver'],
  flLaySeeTip: ['Amener la vue sur la carte posée', 'Bring the view onto the laid chart', 'Ansicht zur überlagerten Karte bringen',
    'Llevar la vista a la carta superpuesta'
  ],
  // SOG-0851, SOG-0903 lot 2 : la ligne d'un terrain dont aucune VAC n'est sur ce poste (AeroDB.chartsLocal : vacAt), au pluriel s'il en a plusieurs ; « …All » :
  // aucune VAC du tout sur le poste (vac 0), « Données » : le nom du module
  // le sigle en paramètre (VAC, IAC : l'ergonome, 14 déc., une approche absente du poste dit la phrase de la VAC)
  flVacAbsentOne: ['Carte {s} pas encore sur ce poste : ouvrez-la, le lanceur la garde.',
    '{s} chart not yet on this workstation: open it and the launcher keeps it.',
    '{s}-Karte noch nicht auf diesem Rechner: Öffnen Sie sie, der Launcher behält sie.',
    'Carta {s} aún no en este equipo: ábrala y el lanzador la guarda.'
  ],
  flVacAbsent: ['Cartes VAC pas encore sur ce poste : ouvrez-en une, le lanceur la garde.',
    'VAC charts not yet on this workstation: open one and the launcher keeps it.',
    'VAC-Karten noch nicht auf diesem Rechner: Öffnen Sie eine, der Launcher behält sie.',
    'Cartas VAC aún no en este equipo: abra una y el lanzador la guarda.'
  ],
  flVacAbsentOneAll: ['Carte VAC pas encore sur ce poste : ouvrez-la, le lanceur la garde ; ou téléchargez-les toutes dans Données.',
    'VAC chart not yet on this workstation: open it and the launcher keeps it; or download them all in Data.',
    'VAC-Karte noch nicht auf diesem Rechner: Öffnen Sie sie, der Launcher behält sie; oder laden Sie alle unter Daten herunter.',
    'Carta VAC aún no en este equipo: ábrala y el lanzador la guarda; o descárguelas todas en Datos.'
  ],
  flVacAbsentAll: ['Cartes VAC pas encore sur ce poste : ouvrez-en une, le lanceur la garde ; ou téléchargez-les toutes dans Données.',
    'VAC charts not yet on this workstation: open one and the launcher keeps it; or download them all in Data.',
    'VAC-Karten noch nicht auf diesem Rechner: Öffnen Sie eine, der Launcher behält sie; oder laden Sie alle unter Daten herunter.',
    'Cartas VAC aún no en este equipo: abra una y el lanzador la guarda; o descárguelas todas en Datos.'
  ],
  // le geste d'une ligne qui ne connaît pas le sha256 de sa carte (Sécurisation, 19 déc. 2026) : la relecture de TOUTES les cartes ouvertes non lues, dite comme telle —
  // jamais « Réessayer » ni « Lire cette carte » (les mots de Données › « Lire les cartes »). Un libellé de BOUTON, hors de la tranche
  // des marques de ligne (flChartReadingRead … flLayBad) que lit K2024 : aucune marque ne nomme « Lire les cartes »
  flReadAll: ['Lire les cartes', 'Read the charts', 'Karten lesen', 'Leer las cartas'],
  // SOG-0903 : l'onglet vide qu'ouvre le clic sur une carte pendant que le lanceur la garde, et la ligne d'une carte gardée par le lanceur mais pas encore calée
  flChartWait: ['Préparation de la carte…', 'Preparing the chart…', 'Karte wird vorbereitet…', 'Preparando la carta…'],
  // une SID ou une STAR que le lanceur lit : « lecture en cours » (le mot de K1787 ; son calage par graduations se fait dans la même lecture, AeroDB dcad890aac)
  flChartReadingRead: ['gardée sur ce poste, lecture en cours', 'kept on this workstation, being read',
    'auf diesem Rechner gespeichert, wird gelesen',
    'guardada en este equipo, leyéndose'
  ],
  flChartReading: ['gardée sur ce poste, calage en cours', 'kept on this workstation, calibration under way',
    'auf diesem Rechner gespeichert, Einpassung läuft', 'guardada en este equipo, calibrando'
  ],
  // une carte lue et sans calage n'attend plus rien du lanceur (l'ergonome, 17/12) : « non calée », sans « pas encore » ; toutes ses pages écartées (« pas un
  // plan ») : « gardée sur ce poste » seul
  flChartKept: ['gardée sur ce poste, non calée', 'kept on this workstation, not calibrated',
    'auf diesem Rechner gespeichert, nicht kalibriert',
    'guardada en este equipo, sin calibrar'
  ],
  flChartKeptOnly: ['gardée sur ce poste', 'kept on this workstation', 'auf diesem Rechner gespeichert', 'guardada en este equipo'],
  flLayBad: ['Carte illisible : elle n’est pas superposée.', 'Unreadable chart: it is not overlaid.',
    'Karte nicht lesbar: Sie wird nicht überlagert.',
    'Carta ilegible: no se superpone.'
  ],
  // l'ergonome, 19 déc. 2026 : « Carte illisible » coupée en échecs. L'original absent de ce poste, sur la ligne de la carte ({a}…{/a} : le lien qui la rouvre)
  // SOG-0999 (l'ergonome, 31 déc. 2026, mot pour mot) : l'original repris d'office une fois au geste « Superposer » ; la ligne pendant la reprise, puis celle d'un échec
  flLayRefetch: ['original absent de ce poste : reprise en cours…', 'original missing from this workstation: fetching it again…',
    'Original fehlt auf diesem Rechner: wird erneut geholt…', 'original ausente de este equipo: se está recuperando…'
  ],
  flLayAbsent: ['original absent de ce poste et pas repris : {a}ouvrez la carte{/a} sur le site de l’éditeur',
    'original missing from this workstation and not fetched: {a}open the chart{/a} on the publisher’s site',
    'Original fehlt auf diesem Rechner und wurde nicht geholt: {a}Karte öffnen{/a} auf der Seite des Herausgebers',
    'original ausente de este equipo y no recuperado: {a}abra la carta{/a} en el sitio del editor'
  ],
  flChartApp: ['Approche {n}', 'Approach {n}', 'Anflug {n}', 'Aproximación {n}'],
  followAidsPos: ['Les plus proches de votre position.', 'The nearest to your position.', 'Die nächsten zu Ihrer Position.',
    'Las más cercanas a su posición.'
  ],
  followAidsNext: ['Les plus proches du prochain point.', 'The nearest to the next point.', 'Die nächsten zum nächsten Punkt.',
    'Las más cercanas al próximo punto.'
  ],
  followAidsTap: ['Touchez une ligne pour la voir sur la carte.', 'Tap a line to see it on the map.',
    'Tippen Sie auf eine Zeile, um sie auf der Karte zu sehen.', 'Toque una línea para verla en el mapa.'
  ],
  followAidsNone: ['Aucune aide radio en base pour ce vol.', 'No radio aid in the base for this flight.',
    'Keine Funknavigationshilfe in der Basis für diesen Flug.', 'Ninguna radioayuda en la base para este vuelo.'
  ],
  // SOG-0756 : pourquoi le suivi d'un vol démarré n'a rien à dire (jamais une disparition muette) ; {r} : la raison
  followWhy: ['Suivi du vol indisponible : {r}.', 'Flight follow-up unavailable: {r}.', 'Flugverfolgung nicht verfügbar: {r}.',
    'Seguimiento del vuelo no disponible: {r}.'
  ],
  followWhyOf: {
    mission: ['une carte de mission est affichée', 'a mission map is shown', 'eine Missionskarte wird angezeigt',
      'se muestra un mapa de misión'
    ],
    arrived: ['le vol est arrivé', 'the flight has arrived', 'der Flug ist angekommen', 'el vuelo ha llegado'],
    short: ['la route a moins de deux points', 'the route has fewer than two points', 'die Route hat weniger als zwei Punkte',
      'la ruta tiene menos de dos puntos'
    ],
    // SOG-0756 : aucun devis de Carburant n'est écrit dans le vol (le suivi n'a ni position réelle ni position prévue) ; « position inconnue » reste pour un devis écrit qui ne donne rien
    noquote: ['ni position, ni devis de Carburant', 'no position, no quote from Fuel', 'weder Position noch Kalkulation aus Kraftstoff',
      'ni posición ni presupuesto de Combustible'
    ],
    position: ['position inconnue', 'position unknown', 'Position unbekannt', 'posición desconocida']
  },
  followOther: ['Vol en cours : {a} → {b}. La Carte affiche une autre route.',
    'Flight in progress: {a} → {b}. The Map shows another route.',
    'Flug läuft: {a} → {b}. Die Karte zeigt eine andere Route.', 'Vuelo en curso: {a} → {b}. El mapa muestra otra ruta.'
  ],
  followPlan: ['D’après le plan — GPS ou réseau non activé', 'From the plan — GPS or network not enabled',
    'Nach dem Plan — GPS oder Netz nicht aktiviert', 'Según el plan — GPS o red no activados'
  ],
  // SOG-0855 (table A, l'ergonome 09/12) : la VAC lue sans tracé extrait ne prouve pas l'absence de tour de piste publié : « non lu », jamais
  // « main gauche » tant qu'aucun verdict d'absence (époque 8 d'AeroDB) n'est servi
  circuitUnread: ['Tour de piste non lu pour ce terrain. Consultez la VAC.',
    'Traffic circuit not read for this aerodrome. Check the VAC.',
    'Platzrunde für diesen Flugplatz nicht gelesen. Sehen Sie in der VAC nach.',
    'Circuito de tránsito no leído para este aeródromo. Consulte la VAC.'
  ],
  // LFRN (l'ergonome, 19 déc. 2026) : la VAC gardée sur ce poste, que le lanceur lit en ce moment (circuitUnread et flChartReading) ; la VAC lue sans main trouvée (ou une mise
  // en page du tour non reconnue) — le mot de la main est celui de l'écran (circuitReadNoHand), « Consultez la VAC » en lien
  circuitVacReading: ['Tour de piste non lu pour ce terrain : VAC gardée sur ce poste, calage en cours.',
    'Traffic circuit not read for this aerodrome: VAC kept on this workstation, calibration under way.',
    'Platzrunde für diesen Flugplatz nicht gelesen: VAC auf diesem Rechner gespeichert, Einpassung läuft.',
    'Circuito de tránsito no leído para este aeródromo: VAC guardada en este equipo, calibrando.'
  ],
  circuitNoHand: ['Main du tour de piste non trouvée sur la VAC de ce terrain. Consultez la VAC.',
    'Traffic circuit hand not found on the VAC of this aerodrome. Check the VAC.',
    'Richtung der Platzrunde auf der VAC dieses Flugplatzes nicht gefunden. Sehen Sie in der VAC nach.',
    'Mano del circuito de tránsito no encontrada en la VAC de este aeródromo. Consulte la VAC.'
  ],
  // SOG-0855 (table A (b), mots de l'ergonome 09/12) : la cause dite quand le tour n'est pas lu (traduite le 14/12, sur son accord)
  // SOG-0855 (mots de l'ergonome, 14 déc. 2026) : la VAC lue par un lecteur plus récent que la suite (AeroDB : `newer-reader`) — jamais « non lu », qui ne se dit plus que d'un terrain
  // que le lecteur n'a vraiment pas lu
  circuitNewer: ['Tour de piste non affiché\u202f: la VAC est lue par un lecteur plus récent que la suite. Consultez la VAC.',
    'Traffic circuit not shown: the VAC is read by a reader newer than the suite. Check the VAC.',
    'Platzrunde nicht angezeigt: Die VAC wurde von einem neueren Leser als die Suite gelesen. Sehen Sie in der VAC nach.',
    'Circuito de tránsito no mostrado: la VAC la leyó un lector más reciente que la suite. Consulte la VAC.'
  ],
  // la lecture du fichier par le lanceur a échoué : relancée à la prochaine ouverture de la Carte (l'ergonome, 09/12 (a)) ; français seul, dette SOG-0680
  circuitLeft: ['gauche', 'left', 'Linksrunde', 'izquierda'],
  circuitRight: ['droite', 'right', 'Rechtsrunde', 'derecha'],
  circuitRotary: ['voilure tournante', 'rotary wing', 'Drehflügler', 'ala rotatoria'],
  // le type écrit sur le trait d'un tracé (l'ergonome, 19 déc. 2026, A4) : le seul que le lecteur lise aujourd'hui
  entryAircraftUnread: ['catégorie non lue', 'category unread', 'Kategorie nicht gelesen', 'categoría sin leer'],
  entryPowered: ['avion à moteur', 'powered aircraft', 'Motorflugzeug', 'avión con motor'],
  entryUltralight: ['ULM', 'microlight', 'Ultraleichtflugzeug', 'ultraligero'],
  entryTowing: ['remorqueur', 'towing aircraft', 'Schleppflugzeug', 'remolcador'],
  entryJet: ['réacteur', 'jet', 'Strahlflugzeug', 'reactor'],
  entryTurboprop: ['turbopropulseur', 'turboprop', 'Turboprop', 'turbohélice'],
  entryAll: ['tous aéronefs', 'all aircraft', 'alle Luftfahrzeuge', 'todas las aeronaves'],
  traceGlider: ['planeur', 'glider', 'Segelflugzeug', 'planeador'],
  // SOG-0917 (lot 3) : le tour de piste ÉCRIT dans la fiche AD 4 d'un terrain bosnien (AeroDB, circuitText) : un côté publié n'est JAMAIS une main ; une ligne de faits (vocabulaire fermé), la source
  // dite avec l'amendement de la PAGE lue, un pli « Texte publié » portant la phrase telle qu'imprimée (en anglais, jamais traduite)
  circuitTextHead: ['Tour de piste', 'Traffic circuit', 'Platzrunde', 'Circuito de tránsito'],
  circuitTextSide: {
    north: ['côté nord', 'north side', 'Nordseite', 'lado norte'],
    south: ['côté sud', 'south side', 'Südseite', 'lado sur'],
    east: ['côté est', 'east side', 'Ostseite', 'lado este'],
    west: ['côté ouest', 'west side', 'Westseite', 'lado oeste']
  },
  circuitTextNoTurn: ['pas de virage sous {v}', 'no turn below {v}', 'keine Kurve unter {v}', 'sin viraje por debajo de {v}'],
  circuitTextHeight: ['hauteur {v}', 'height {v}', 'Höhe {v}', 'altura {v}'],
  circuitTextOthers: ['autres consignes dans le texte publié', 'other instructions in the published text',
    'weitere Anweisungen im veröffentlichten Text',
    'otras instrucciones en el texto publicado'
  ],
  circuitTextRead: ['consigne à lire dans le texte publié.', 'instruction to read in the published text.',
    'Anweisung im veröffentlichten Text nachlesen.',
    'instrucción que leer en el texto publicado.'
  ],
  circuitTextSource: ['lu dans le texte de l’AIP Bosnie-Herzégovine, AD 4, amendement {a}',
    'read in the text of the AIP Bosnia and Herzegovina, AD 4, amendment {a}',
    'gelesen im Text des AIP Bosnien und Herzegowina, AD 4, Änderung {a}',
    'leído en el texto del AIP de Bosnia y Herzegovina, AD 4, enmienda {a}'
  ],
  // une page dont l'amendement n'est pas un numéro (« NEW ») ne le dit jamais tel quel ; l'amendement d'une citation n'est dit que s'il diffère de celui de la source
  circuitTextSourceOnly: ['lu dans le texte de l’AIP Bosnie-Herzégovine, AD 4',
    'read in the text of the AIP Bosnia and Herzegovina, AD 4', 'gelesen im Text des AIP Bosnien und Herzegowina, AD 4',
    'leído en el texto del AIP de Bosnia y Herzegovina, AD 4'
  ],
  circuitTextPageOnly: ['page {p}', 'page {p}', 'Seite {p}', 'página {p}'],
  circuitTextFold: ['Texte publié', 'Published text', 'Veröffentlichter Text', 'Texto publicado'],
  circuitTextPage: ['page {p}, amendement {a}', 'page {p}, amendment {a}', 'Seite {p}, Änderung {a}', 'página {p}, enmienda {a}'],
  // SOG-0889 (a) : les tracés relus de l'auteur sur la VAC de ce poste (AeroDB, vacTraces) : la source est dite sur la ligne
  circuitReadHand: ['Tour de piste\u202f: main {h} (tracé relu sur la VAC)', 'Traffic circuit: {h}-hand (track reviewed on the VAC)',
    'Platzrunde: {h} (auf der VAC geprüfter Verlauf)', 'Circuito de tránsito: mano {h} (trazado revisado en la VAC)'
  ],
  circuitReadNoHand: ['Tour de piste tracé (relu sur la VAC) : main non lue, consultez la VAC',
    'Traffic circuit drawn (reviewed on the VAC): hand not read, check the VAC',
    'Platzrunde eingezeichnet (auf der VAC geprüft): Richtung nicht gelesen, sehen Sie in der VAC nach',
    'Circuito de tránsito trazado (revisado en la VAC): mano no leída, consulte la VAC'
  ],
  // une fois par terrain, quand un tour est montré sans aucune cote connue ; « Consultez la VAC » en lien (circuitVacCheck, la fin exacte)
  circuitAltUnread: ['Altitude du tour de piste non lue. Consultez la VAC.', 'Traffic circuit altitude not read. Check the VAC.',
    'Höhe der Platzrunde nicht gelesen. Sehen Sie in der VAC nach.', 'Altitud del circuito de tránsito no leída. Consulte la VAC.'
  ],
  // deux légendes d'un même tracé, de types d'aéronefs différents, aux cotes différentes (circuits.js coteByType ; l'ergonome, 22 déc. 2026) : aucun nombre
  circuitAltMulti: ['Altitude du tour de piste\u202f: plusieurs valeurs selon le type d’aéronef, lisez la carte.',
    'Traffic circuit altitude: several values depending on the aircraft type, read the chart.',
    'Höhe der Platzrunde: mehrere Werte je nach Luftfahrzeugmuster, lesen Sie die Karte.',
    'Altitud del circuito de tránsito: varios valores según el tipo de aeronave, lea la carta.'
  ],
  circuitReadRoute: ['Itinéraire VFR tracé (relu sur la VAC)', 'VFR route drawn (reviewed on the VAC)',
    'VFR-Strecke eingezeichnet (auf der VAC geprüft)', 'Ruta VFR trazada (revisada en la VAC)'
  ],
  circuitReadHeli: ['Itinéraire hélicoptère tracé (relu sur la VAC)', 'Helicopter route drawn (reviewed on the VAC)',
    'Hubschrauberstrecke eingezeichnet (auf der VAC geprüft)', 'Ruta de helicópteros trazada (revisada en la VAC)'
  ],
  circuitAlt: ['altitude {a}', 'altitude {a}', 'Höhe {a}', 'altitud {a}'],
  circuitHeight: ['hauteur {a}', 'height {a}', 'Höhe über Grund {a}', 'altura {a}'],
  circuitRunways: ['piste {r}', 'runway {r}', 'Piste {r}', 'pista {r}'],
  // SOG-0855 (l'ergonome, 14 déc. 2026) : la VAC lue, « en cours, à vérifier » ; une piste et sa main, la main préférée quand AeroDB la donne ; le désaccord avec le tracé extrait,
  // dit au niveau du terrain avec « Signaler » ; la main gauche réglementaire seulement sans aucune carte
  circuitVacLine: ['Tour de piste\u202f: {l} (lecture en cours, à vérifier sur la VAC)',
    'Traffic circuit: {l} (reading in progress, to be checked on the VAC)',
    'Platzrunde: {l} (Lesung läuft, auf der VAC zu prüfen)', 'Circuito de tránsito: {l} (lectura en curso, a verificar en la VAC)'
  ],
  // SOG-0855 (l'ergonome, 14 déc. 2026) : la VAC lue à une époque VALIDÉE du lecteur, sans réserve
  circuitVacLineOk: ['Tour de piste\u202f: {l}', 'Traffic circuit: {l}', 'Platzrunde: {l}', 'Circuito de tránsito: {l}'],
  // as soon as one runway carries entries read (Codex lot): this head, then one line per runway (the ergonomist, 29 Dec 2026: the words of SOG-0855, on several lines)
  circuitVacHead: ['Tour de piste (lecture en cours, à vérifier sur la VAC)',
    'Traffic circuit (reading in progress, to be checked on the VAC)',
    'Platzrunde (Lesung läuft, auf der VAC zu prüfen)', 'Circuito de tránsito (lectura en curso, a verificar en la VAC)'
  ],
  // the head at a VALIDATED epoch of the reader, without reserve
  circuitVacHeadOk: ['Tour de piste', 'Traffic circuit', 'Platzrunde', 'Circuito de tránsito'],
  // the block of the circuits of the aerodrome sheet (circuits.js circuitBlock; the ergonomist, 31 Dec 2026, LFRN): the title at the weakest state of the block (a found
  // track is always to be checked), the words of « tour de piste », « main », « lu sur la VAC » aligned on the existing ones (circuitVacHead, circuitRwMg, circuitReadNoHand)
  circuitBlockHead: ['Tours de piste (lus sur la VAC, à vérifier)', 'Traffic circuits (read on the VAC, to be checked)',
    'Platzrunden (auf der VAC gelesen, zu prüfen)', 'Circuitos de tránsito (leídos en la VAC, por comprobar)'
  ],
  circuitBlockHeadOk: ['Tours de piste (lus sur la VAC)', 'Traffic circuits (read on the VAC)', 'Platzrunden (auf der VAC gelesen)',
    'Circuitos de tránsito (leídos en la VAC)'
  ],
  // two readers, two hands for one runway: never a choice
  circuitBlockTwo: ['{r} main\u202f: deux lectures différentes', '{r} hand: two different readings',
    '{r} Richtung: zwei verschiedene Lesungen',
    '{r} mano: dos lecturas distintas'
  ],
  circuitBlockNoRwy: ['Sans piste lue\u202f: {c}', 'No runway read: {c}', 'Ohne gelesene Piste: {c}', 'Sin pista leída: {c}'],
  circuitBlockUnread: ['Non lu\u202f: {r}.', 'Not read: {r}.', 'Nicht gelesen: {r}.', 'Sin leer: {r}.'],
  // the counts of the block, [singular, plural] (frame/lib/plural.js)
  circuitBlockRoutes: [
    ['{n} itinéraire VFR tracé', '{n} VFR route drawn', '{n} VFR-Strecke gezeichnet', '{n} ruta VFR trazada'],
    ['{n} itinéraires VFR tracés', '{n} VFR routes drawn', '{n} VFR-Strecken gezeichnet', '{n} rutas VFR trazadas']
  ],
  circuitBlockHelis: [
    ['{n} itinéraire hélicoptère tracé', '{n} helicopter route drawn', '{n} Hubschrauberstrecke gezeichnet',
      '{n} ruta de helicópteros trazada'
    ],
    ['{n} itinéraires hélicoptère tracés', '{n} helicopter routes drawn', '{n} Hubschrauberstrecken gezeichnet',
      '{n} rutas de helicópteros trazadas'
    ]
  ],
  circuitBlockDeps: [
    ['{n} départ tracé', '{n} departure drawn', '{n} Abflug gezeichnet', '{n} salida trazada'],
    ['{n} départs tracés', '{n} departures drawn', '{n} Abflüge gezeichnet', '{n} salidas trazadas']
  ],
  circuitBlockArrs: [
    ['{n} arrivée tracée', '{n} arrival drawn', '{n} Anflug gezeichnet', '{n} llegada trazada'],
    ['{n} arrivées tracées', '{n} arrivals drawn', '{n} Anflüge gezeichnet', '{n} llegadas trazadas']
  ],
  // a runway and the entries read on its circuit (Codex lot): « 23 main droite : avion à moteur 1100 ft (1000) · ULM 800 ft (700) »
  circuitRwEntries: ['{r}\u202f: {e}', '{r}: {e}', '{r}: {e}', '{r}: {e}'],
  circuitVacCheck: ['Consultez la VAC.', 'Check the VAC.', 'Sehen Sie in der VAC nach.', 'Consulte la VAC.'],
  // SOG-1030 (l'ergonome, 1er janv. 2027) : un symbole d'avion dont le sens n'est pas lu (AeroDB `doubt`), au toucher et dans la ligne du volet (ac_symbols.js) ;
  // {type} : le mot de la légende (lgVfr.typeNames), « Aéronef » quand le type n'est pas lu
  acDoubt: ['{type}\u202f: sens non lu sur la carte, consultez la VAC.', '{type}: direction not read on the chart, check the VAC.',
    '{type}: Richtung auf der Karte nicht gelesen, sehen Sie in der VAC nach.', '{type}: sentido no leído en la carta, consulte la VAC.'
  ],
  acAircraft: ['aéronef', 'aircraft', 'Luftfahrzeug', 'aeronave'],
  circuitRwMg: ['{r} main gauche', '{r} left-hand', '{r} Linksplatzrunde', '{r} por la izquierda'],
  circuitRwMd: ['{r} main droite', '{r} right-hand', '{r} Rechtsplatzrunde', '{r} por la derecha'],
  circuitRwBoth: ['{r} main gauche et main droite', '{r} left-hand and right-hand', '{r} Links- und Rechtsplatzrunde',
    '{r} por la izquierda y por la derecha'
  ],
  circuitRwPrefMg: ['{r} main gauche de préférence, main droite possible', '{r} left-hand preferred, right-hand possible',
    '{r} bevorzugt Linksplatzrunde, Rechtsplatzrunde möglich', '{r} preferentemente por la izquierda, por la derecha posible'
  ],
  circuitRwPrefMd: ['{r} main droite de préférence, main gauche possible', '{r} right-hand preferred, left-hand possible',
    '{r} bevorzugt Rechtsplatzrunde, Linksplatzrunde möglich', '{r} preferentemente por la derecha, por la izquierda posible'
  ],
  // the preference of circuitRwPrefMg / circuitRwPrefMd cut by hand, for the line of ONE hand of a runway with two (the ergonomist, 29 Dec 2026): « 23 main gauche, de préférence »
  circuitHandPref: ['{h}, de préférence', '{h}, preferred', '{h}, bevorzugt', '{h}, preferente'],
  circuitHandPoss: ['{h}, possible', '{h}, possible', '{h}, möglich', '{h}, posible'],
  circuitRwUnread: ['{r} non lu', '{r} not read', '{r} nicht gelesen', '{r} no leído'],
  circuitRegulatory: ['Tour de piste\u202f: {l} (réglementaire, rien de publié)', 'Traffic circuit: {l} (regulatory, nothing published)',
    'Platzrunde: {l} (vorgeschrieben, nichts veröffentlicht)', 'Circuito de tránsito: {l} (reglamentario, nada publicado)'
  ],
  vfrNoVac: ['séquences VAC : non importées', 'VAC sequences: not imported', 'VAC-Sequenzen: nicht importiert',
    'secuencias VAC: no importadas'
  ],
  vfrLegend: ['(noir : avions ; vert : hélicoptères)', '(black: aeroplanes; green: helicopters)',
    '(schwarz: Flugzeuge; grün: Hubschrauber)',
    '(negro: aviones; verde: helicópteros)'
  ],
  vfrStatus: {
    'interprété': ['Analyse manuelle de la VAC ({s})', 'Manual analysis of the VAC ({s})', 'Manuelle Auswertung der VAC ({s})',
      'Análisis manual de la VAC ({s})'
    ],
    'calculé': ['Extraction automatique, non relue', 'Automatic extraction, not reviewed', 'Automatische Entnahme, nicht geprüft',
      'Extracción automática, no revisada'
    ],
    'obsolète': ['Analyse périmée (la VAC a changé) : extraction automatique seule',
      'Analysis out of date (the VAC changed): automatic extraction only',
      'Auswertung veraltet (die VAC hat sich geändert): nur automatische Entnahme',
      'Análisis caducado (la VAC cambió): solo extracción automática'
    ],
    'sans relations': ['VAC relue : pas de séquence publiée', 'VAC reviewed: no published sequence',
      'VAC geprüft: keine veröffentlichte Sequenz',
      'VAC revisada: ninguna secuencia publicada'
    ]
  },
  vfrScope: {
    partial: ['partielle', 'partial', 'teilweise', 'parcial'],
    complete: ['complète', 'complete', 'vollständig', 'completo']
  },
  vfrRunways: ['pistes {r}', 'runways {r}', 'Pisten {r}', 'pistas {r}'],
  vfrAlt: ['{a} par défaut', '{a} by default', 'standardmäßig {a}', '{a} por defecto'],
  vfrVis: ['visibilité {v} m au moins', 'visibility {v} m at least', 'Sicht mindestens {v} m', 'visibilidad de {v} m como mínimo'],
  vfrOneWay: ['sens unique', 'one way', 'Einbahn', 'sentido único'],
  vfrPages: ['pages {p}', 'pages {p}', 'Seiten {p}', 'páginas {p}'],
  vfrManual: ['{n} sommets de tracé placés à la main sur la carte VAC, précision non garantie.',
    '{n} track vertices placed by hand on the VAC chart, accuracy not guaranteed.',
    '{n} Verlaufspunkte von Hand auf der VAC-Karte gesetzt, Genauigkeit nicht garantiert.',
    '{n} vértices de trazado colocados a mano sobre la carta VAC, precisión no garantizada.'
  ],
  vfrAccuracy: ['{n} sommets de tracé placés à la main sur la carte VAC, à {m} m près.',
    '{n} track vertices placed by hand on the VAC chart, within {m} m.',
    '{n} Verlaufspunkte von Hand auf der VAC-Karte gesetzt, auf {m} m genau.',
    '{n} vértices de trazado colocados a mano sobre la carta VAC, con {m} m de precisión.'
  ],
  vfrNotes: ['Consignes (texte des VAC)', 'Instructions (text of the VAC)', 'Hinweise (Text der VAC)', 'Consignas (texto de las VAC)'],
  vfrPage: ['page {p}', 'page {p}', 'Seite {p}', 'página {p}'],
  vfrPart: ['(certaines peuvent n\'être qu\'une partie d\'un itinéraire)', '(some may be only part of a route)',
    '(manche sind möglicherweise nur ein Teil einer Route)', '(algunas pueden ser solo una parte de un itinerario)'
  ],
  // la trajectoire verticale (SOG-0006) : ce qui manque quand elle n'est pas tracée, ce qui est estimé quand elle l'est
  planNoLevel: ['Trajectoire verticale non tracée : aucun niveau de croisière.', 'Vertical path not drawn: no cruise level.',
    'Vertikalprofil nicht gezeichnet: keine Reiseflughöhe.', 'Trayectoria vertical no trazada: sin nivel de crucero.'
  ],
  planEstimated: [
    'Trajectoire verticale estimée, aux taux standard.',
    'Vertical path estimated, at standard rates.',
    'Vertikalprofil geschätzt, mit Standardraten.',
    'Trayectoria vertical estimada, a tasas estándar.'
  ],
  // le détail des deux phrases ci-dessus, dans la légende « i » de la coupe (une ligne par note, l'ergonome, 23 déc. 2026)
  lgPlanStd: ['Taux standard : les performances de l’aéronef ne sont pas lues dans Carburant.',
    'Standard rates: the aircraft’s performance is not read from Fuel.',
    'Standardraten: die Leistungsdaten des Flugzeugs werden nicht aus Carburant gelesen.',
    'Tasas estándar: el rendimiento de la aeronave no se lee en Carburant.'
  ],
  lgPlanRates: ['Taux de l’aéronef : le devis n’est pas encore calculé dans Carburant.',
    'The aircraft’s rates: the quote is not yet calculated in Fuel.',
    'Raten des Flugzeugs: die Berechnung in Carburant ist noch nicht erfolgt.',
    'Tasas de la aeronave: el presupuesto aún no está calculado en Carburant.'
  ],
  planRates: [
    'Trajectoire verticale estimée, aux taux de l’aéronef.',
    'Vertical path estimated, at the aircraft’s rates.',
    'Vertikalprofil geschätzt, mit den Raten des Flugzeugs.',
    'Trayectoria vertical estimada, a las tasas de la aeronave.'
  ],
  lgDirect: ['Route en ligne droite', 'Straight-line route', 'Route in gerader Linie', 'Ruta en línea recta'],
  // AeroDB plafonne un espace de classe E sous le plancher de la classe A (capped: 'classA') : le plafond est déduit, pas publié
  ceilingDeduced: ['plafond déduit (classe A au-dessus de FL180)', 'ceiling deduced (class A above FL180)',
    'Obergrenze abgeleitet (Klasse A über FL180)', 'techo deducido (clase A por encima de FL180)'
  ],
  levelsFamily: ['Secteurs d’une même famille qui se recouvrent : donnée de la source',
    'Overlapping sectors of one family: as given by the source',
    'Sich überlappende Sektoren einer Familie: Angabe der Quelle', 'Sectores de una misma familia que se solapan: dato de la fuente'
  ],
  levelsTitle: ['{n} espaces sur ce point', '{n} airspaces at this point', '{n} Lufträume an diesem Punkt',
    '{n} espacios en este punto'
  ],
  // ligne repliée de la feuille et ligne grisée de l'infobulle : les espaces écartés (FIR, UIR, SIV, secteurs, surface au plafond), par leur nom
  levelsAlso: ['Aussi ici ({n})', 'Also here ({n})', 'Auch hier ({n})', 'También aquí ({n})'],
  tipAlso: ['Aussi ici : {l}', 'Also here: {l}', 'Auch hier: {l}', 'También aquí: {l}'],
  levelsTitle1: ['1 espace sur ce point', '1 airspace at this point', '1 Luftraum an diesem Punkt', '1 espacio en este punto'],
  levelsAxis: ['Plancher et plafond de chaque espace, du plus bas au plus haut',
    'Floor and ceiling of each airspace, from the lowest to the highest',
    'Untergrenze und Obergrenze jedes Luftraums, vom niedrigsten zum höchsten',
    'Límite inferior y superior de cada espacio, del más bajo al más alto'
  ],
  awHigh: ['voie haute', 'upper airway', 'oberer Flugweg', 'aerovía superior'],
  awLow: ['voie basse', 'lower airway', 'unterer Flugweg', 'aerovía inferior'],
  // SOG-0814 : un tronçon à cheval sur le FL195 (plancher dessous, plafond dessus) est des deux bandes
  awLowHigh: ['voie basse et haute', 'lower and upper airway', 'unterer und oberer Flugweg', 'aerovía inferior y superior'],
  awOne: ['sens unique {a} → {b}', 'one way {a} → {b}', 'Einbahn {a} → {b}', 'sentido único {a} → {b}'],
  awBoth: ['double sens', 'both ways', 'beide Richtungen', 'doble sentido'],
  credit: ['SIA : base publiée, non certifiée', 'SIA: published database, not certified',
    'SIA: veröffentlichte Datenbank, nicht zertifiziert', 'SIA: base publicada, no certificada'
  ]
};
