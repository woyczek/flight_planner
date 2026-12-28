// V3 fuel — textes [fr, en, de, es] de l'étape Météo (déplacés tels quels de la table TX de module.js, plafond I65) : la date du vol, la
// météo des terrains (catégorie, vent, piste, plafond, visibilité, source), les vents en altitude et leur heure de passage, l'écart ISA et son altitude-densité.
// Ce fichier ne porte que des rangées ; module.js les verse dans TX à la place où elles étaient (`...WTX.TEXTS`), la langue est choisie
// par ctx.t (cadre). Aucun accès à l'écran.
export const TEXTS = {
  wxDate: ['Date du vol (heure locale de l’appareil)', 'Flight date (device’s local time)', 'Flugdatum (Ortszeit des Geräts)',
    'Fecha del vuelo (hora local del dispositivo)'
  ],
  // date du vol passée (V3 § 10.28) : un avertissement, jamais un blocage
  pastDate: ['Vol daté du {d}, dans le passé : météo et NOTAM ne valent plus.',
    'Flight dated {d}, in the past: weather and NOTAMs no longer apply.',
    'Flug datiert auf {d}, in der Vergangenheit: Wetter und NOTAM gelten nicht mehr.',
    'Vuelo fechado el {d}, en el pasado: la meteorología y los NOTAM ya no valen.'
  ],
  // export du plan de vol vers les simulateurs (V3 § 10.28) : trois boutons à l'étape Départ
  fmsTitle: ['Plan de vol pour le simulateur', 'Flight plan for the simulator', 'Flugplan für den Simulator',
    'Plan de vuelo para el simulador'
  ],
  fmsHint: ['La route et les procédures choisies, écrites pour X-Plane ou Microsoft Flight Simulator ; le fichier est téléchargé.',
    'The route and the chosen procedures, written for X-Plane or Microsoft Flight Simulator; the file is downloaded.',
    'Die Route und die gewählten Verfahren, geschrieben für X-Plane oder Microsoft Flight Simulator; die Datei wird heruntergeladen.',
    'La ruta y los procedimientos elegidos, escritos para X-Plane o Microsoft Flight Simulator; se descarga el archivo.'
  ],
  fmsXp11: ['.fms (XP 11/12)', '.fms (XP 11/12)', '.fms (XP 11/12)', '.fms (XP 11/12)'],
  fmsXp10: ['.fms (XP 10)', '.fms (XP 10)', '.fms (XP 10)', '.fms (XP 10)'],
  fmsPln: ['.pln (MSFS)', '.pln (MSFS)', '.pln (MSFS)', '.pln (MSFS)'],
  fmsNeed: ['Il faut une route d’au moins deux points placés.', 'The route needs at least two placed points.',
    'Die Route braucht mindestens zwei gesetzte Punkte.', 'La ruta necesita al menos dos puntos situados.'
  ],
  fmsFailed: ['Le plan de vol n’a pas pu être écrit.', 'The flight plan could not be written.',
    'Der Flugplan konnte nicht geschrieben werden.',
    'No se pudo escribir el plan de vuelo.'
  ],
  wxDateHint: ['La météo du devis (TAF, vents en altitude) et la Carte sont lues à cette date ; vide : maintenant.',
    'The quote’s weather (TAF, winds aloft) and the Map are read at this date; empty: now.',
    'Das Wetter der Kalkulation (TAF, Höhenwinde) und die Karte werden für dieses Datum gelesen; leer: jetzt.',
    'La meteorología del cálculo (TAF, vientos en altura) y el mapa se leen a esta fecha; vacío: ahora.'
  ],
  when30: ['Dans 30 min (30 min de plus à chaque appui)', 'In 30 min (30 min more at each press)',
    'In 30 Min. (bei jedem Tippen 30 Min. mehr)', 'Dentro de 30 min (30 min más en cada pulsación)'
  ],
  whenNow: ['Maintenant', 'Now', 'Jetzt', 'Ahora'], // l'ergonome, 15/12 : en entier, jamais abrégé (« Maint. » = Maintenance ?) (K1781)
  whenNowLong: ['Maintenant (météo observée)', 'Now (observed weather)', 'Jetzt (beobachtetes Wetter)',
    'Ahora (tiempo observado)'
  ],
  wxMids: ['{n} terrains le long de la route', '{n} aerodromes along the route', '{n} Flugplätze entlang der Route',
    '{n} aeródromos a lo largo de la ruta'
  ],
  wxAlong: ['à {d} du départ', '{d} from departure', '{d} nach dem Abflug', 'a {d} de la salida'],
  wxAltnAt: ['dégagement, à {d} de l’arrivée', 'alternate, {d} from arrival', 'Ausweichflugplatz, {d} von der Ankunft',
    'alternativo, a {d} de la llegada'
  ],
  wxRadius: ['Couloir météo (NM de part et d’autre)', 'Weather corridor (NM each side)', 'Wetterkorridor (NM je Seite)',
    'Corredor meteorológico (NM a cada lado)'
  ],
  wxReal: ['Météo réelle : vent le long de la route', 'Real weather: wind along the route', 'Echtes Wetter: Wind entlang der Route',
    'Meteorología real: viento a lo largo de la ruta'
  ],
  wxRead: ['Lire la météo des terrains', 'Read the aerodromes’ weather', 'Flugplatzwetter lesen',
    'Leer la meteorología de los aeródromos'
  ],
  wxTitle: ['Météo des terrains', 'Aerodrome weather', 'Flugplatzwetter', 'Meteorología de los aeródromos'],
  wxNone: ['Départ et arrivée en codes OACI, puis « Lire la météo des terrains ».',
    'Departure and arrival as ICAO codes, then “Read the aerodromes’ weather”.',
    'Abflug und Ankunft als ICAO-Codes, dann „Flugplatzwetter lesen“.',
    'Salida y llegada en códigos OACI, luego «Leer la meteorología de los aeródromos».'
  ],
  wxCached: ['Hors réseau : dernières valeurs lues le {t}.', 'No network: last values read on {t}.',
    'Kein Netz: zuletzt gelesene Werte am {t}.',
    'Sin red: últimos valores leídos el {t}.'
  ],
  aloftTitle: ['Vents et températures en altitude', 'Winds and temperatures aloft', 'Höhenwinde und -temperaturen',
    'Vientos y temperaturas en altura'
  ],
  aloftNone: ['Pas encore de prévision en altitude : « Lire la météo des terrains » la lit aussi, une fois la route et le niveau donnés.',
    'No forecast aloft yet: “Read the aerodromes’ weather” reads it too, once the route and the level are given.',
    'Noch keine Höhenvorhersage: „Flugplatzwetter lesen“ liest sie mit, sobald Route und Flugfläche angegeben sind.',
    'Aún no hay previsión en altura: «Leer la meteorología» también la lee, una vez dadas la ruta y el nivel.'
  ],
  aloftAt: ['Prévision {m} pour {t}{run}, lue le {r}.', '{m} forecast for {t}{run}, read on {r}.',
    '{m}-Vorhersage für {t}{run}, gelesen am {r}.', 'Previsión {m} para las {t}{run}, leída el {r}.'
  ],
  aloftRun: [' (run de {r})', ' ({r} run)', ' (Lauf {r})', ' (pasada de las {r})'],
  // SOG-0527 (3) : l'âge de toute donnée de vent ou de météo affichée, en alerte au-delà de 12 h
  ageAgo: ['il y a {d}', '{d} ago', 'vor {d}', 'hace {d}'],
  ageOld: ['plus de 12 h', 'over 12 h', 'über 12 h', 'más de 12 h'],
  aloftCols: [
    ['Point', 'Point', 'Punkt', 'Punto'],
    ['Heure', 'Time', 'Zeit', 'Hora'], // l'heure à laquelle le vol passe ce point (la prévision y est lue)
    ['Niveau', 'Level', 'Fläche', 'Nivel'],
    ['Vent', 'Wind', 'Wind', 'Viento'],
    ['Temp.', 'Temp.', 'Temp.', 'Temp.'],
    ['ISA ±', 'ISA ±', 'ISA ±', 'ISA ±']
  ],
  aloftSrcPass: ['Vent : moyenne au niveau planifié le long de la route, prévision {m}, à l’heure de passage.',
    'Wind: average at the planned level along the route, {m} forecast, at the hour of passage.',
    'Wind: Mittel auf der geplanten Fläche entlang der Route, {m}-Vorhersage, zur Passagezeit.',
    'Viento: media al nivel planificado a lo largo de la ruta, previsión {m}, a la hora de paso.'
  ],
  wxFor: ['pour {t}', 'for {t}', 'für {t}', 'para las {t}'], // la ligne d'un terrain dit l'heure pour laquelle elle se lit
  isaSpan: ['ISA {a} °C au départ, {b} °C à l’arrivée', 'ISA {a} °C at departure, {b} °C at arrival',
    'ISA {a} °C beim Abflug, {b} °C bei der Ankunft',
    'ISA {a} °C a la salida, {b} °C a la llegada'
  ],
  aloftSrc: ['Vent : moyenne au niveau planifié le long de la route, prévision {m}.',
    'Wind: average at the planned level along the route, {m} forecast.',
    'Wind: Mittel auf der geplanten Fläche entlang der Route, {m}-Vorhersage.',
    'Viento: media al nivel planificado a lo largo de la ruta, previsión {m}.'
  ],
  realTitle: ['Atmosphère réelle au départ ({m})', 'Real atmosphere at departure ({m})', 'Echte Atmosphäre am Abflug ({m})',
    'Atmósfera real en la salida ({m})'
  ],
  realAxis: ['température (°C) · tirets : atmosphère type', 'temperature (°C) · dashed: standard atmosphere',
    'Temperatur (°C) · gestrichelt: Standardatmosphäre', 'temperatura (°C) · discontinua: atmósfera tipo'
  ],
  realLevel: ['Au {l} : {t} °C (ISA {d}), altitude-densité {da} ft.', 'At {l}: {t} °C (ISA {d}), density altitude {da} ft.',
    'Auf {l}: {t} °C (ISA {d}), Dichtehöhe {da} ft.', 'A {l}: {t} °C (ISA {d}), altitud de densidad {da} ft.'
  ],
  realInv: ['Inversion de {a} à {b} ft (+{d} °C).', 'Inversion from {a} to {b} ft (+{d} °C).', 'Inversion von {a} bis {b} ft (+{d} °C).',
    'Inversión de {a} a {b} ft (+{d} °C).'
  ],
  realNoInv: ['Pas d’inversion au départ.', 'No inversion at departure.', 'Keine Inversion am Abflug.', 'Sin inversión en la salida.'],
  wxDirect: ['Sans lanceur : METAR de metar.vatsim.net, TAF d’avwx.rest.',
    'Without a launcher: METAR from metar.vatsim.net, TAF from avwx.rest.',
    'Ohne Starter: METAR von metar.vatsim.net, TAF von avwx.rest.', 'Sin lanzador: METAR de metar.vatsim.net, TAF de avwx.rest.'
  ],
  wxNoTaf: ['TAF indisponible sans lanceur ni clé météo (Réglages › Clé météo (TAF, avwx.rest)) : le METAR répond à la place.',
    'TAF unavailable without a launcher or a weather key (Settings › Weather key (TAF, avwx.rest)): the METAR answers instead.',
    'TAF ohne Starter oder Wetterschlüssel nicht verfügbar (Einstellungen › Wetterschlüssel (TAF, avwx.rest)): das METAR antwortet stattdessen.',
    'TAF no disponible sin lanzador ni clave meteorológica (Ajustes › Clave meteorológica (TAF, avwx.rest)): responde el METAR.'
  ],
  wxRelay: ['La météo n’est joignable que par le lanceur d’un poste.', 'Weather can only be reached through a workstation’s launcher.',
    'Das Wetter ist nur über den Starter eines Arbeitsplatzes erreichbar.',
    'La meteorología solo es accesible a través del lanzador de un puesto.'
  ],
  wxNoData: ['pas de METAR ni de TAF', 'no METAR or TAF', 'kein METAR oder TAF', 'sin METAR ni TAF'],
  wxWind: ['Vent', 'Wind', 'Wind', 'Viento'],
  wxRwy: ['Piste {r}', 'Runway {r}', 'Piste {r}', 'Pista {r}'],
  wxComp: ['{h} kt de {hw}, {c} kt de travers {s}', '{h} kt {hw}, {c} kt crosswind from the {s}',
    '{h} kt {hw}, {c} kt Seitenwind von {s}',
    '{h} kt {hw}, {c} kt de través desde la {s}'
  ],
  wxHead: ['face', 'headwind', 'Gegenwind', 'cara'],
  wxTail: ['dos', 'tailwind', 'Rückenwind', 'cola'],
  wxLeft: ['gauche', 'left', 'links', 'izquierda'],
  wxRight: ['droite', 'right', 'rechts', 'derecha'],
  wxRwyHint: ['piste principale, sens le plus proche du vent', 'main runway, the end closest to the wind',
    'Hauptpiste, Richtung am nächsten zum Wind',
    'pista principal, sentido más cercano al viento'
  ],
  wxCeil: ['Plafond', 'Ceiling', 'Wolkenuntergrenze', 'Techo'],
  wxNoCeil: ['aucun', 'none', 'keine', 'ninguno'],
  wxVis: ['Visibilité', 'Visibility', 'Sicht', 'Visibilidad'],
  wxTemp: ['Température, QNH', 'Temperature, QNH', 'Temperatur, QNH', 'Temperatura, QNH'],
  wxCb: ['CB / TCU annoncés : orages possibles sur la route.', 'CB / TCU reported: thunderstorms possible on the route.',
    'CB / TCU gemeldet: Gewitter auf der Route möglich.', 'CB / TCU anunciados: posibles tormentas en la ruta.'
  ],
  wxRaw: ['Message brut', 'Raw message', 'Rohmeldung', 'Mensaje bruto'],
  wxSrc: ['Vent : moyenne de {l} le long de la route (vent au sol, approximation).',
    'Wind: average of {l} along the route (surface wind, approximation).',
    'Wind: Mittel von {l} entlang der Route (Bodenwind, Näherung).',
    'Viento: media de {l} a lo largo de la ruta (viento en superficie, aproximación).'
  ],
  wxMissing: ['Vent non calculé : il faut le vent d’au moins deux terrains de la route.',
    'Wind not computed: it needs the wind of at least two aerodromes on the route.',
    'Wind nicht berechnet: es braucht den Wind von mindestens zwei Flugplätzen der Route.',
    'Viento no calculado: hace falta el viento de al menos dos aeródromos de la ruta.'
  ],
  isaHint: ['ISA {d} d’après le METAR {id} ({t} °C à {e} ft).', 'ISA {d} from the {id} METAR ({t} °C at {e} ft).',
    'ISA {d} laut METAR {id} ({t} °C auf {e} ft).', 'ISA {d} según el METAR {id} ({t} °C a {e} ft).'
  ],
  isaUse: ['Utiliser ISA {d}', 'Use ISA {d}', 'ISA {d} verwenden', 'Usar ISA {d}'],
  isaAloft: ['ISA {d} au {l} d’après la prévision {m}.', 'ISA {d} at {l} from the {m} forecast.', 'ISA {d} auf {l} laut {m}-Vorhersage.',
    'ISA {d} a {l} según la previsión {m}.'
  ],
  aloftDown: ['prévision en altitude indisponible', 'forecast aloft unavailable', 'Höhenvorhersage nicht verfügbar',
    'previsión en altura no disponible'
  ],
  aloftPending: ['prévision en cours…', 'forecast loading…', 'Vorhersage wird geladen…', 'previsión en curso…'],
  aloftFailed: ['Prévision en altitude indisponible : vent au sol des METAR.', 'Forecast aloft unavailable: METAR surface wind.',
    'Höhenvorhersage nicht verfügbar: Bodenwind der METAR.', 'Previsión en altura no disponible: viento en superficie de los METAR.'
  ],
  windBy: {
    weather: ['vent : {l}', 'wind: {l}', 'Wind: {l}', 'viento: {l}'],
    aloft: ['vent : prévision {m} {l}', 'wind: {m} forecast {l}', 'Wind: {m}-Vorhersage {l}', 'viento: previsión {m} {l}'],
    typed: ['vent saisi', 'wind typed', 'Wind eingegeben', 'viento introducido']
  },
  windByS: { // la même source, en court (ligne de contexte du résultat) ; « saisi » ne change pas
    weather: ['vent {l}', 'wind {l}', 'Wind {l}', 'viento {l}'],
    aloft: ['vent {m} {l}', 'wind {m} {l}', 'Wind {m} {l}', 'viento {m} {l}']
  },
  wxReading: ['Lecture…', 'Reading…', 'Wird gelesen…', 'Leyendo…'],
  // l'altitude-densité de l'écart ISA (déplacées telles quelles de TX, plafond I65)
  da: ['Altitude-densité', 'Density altitude', 'Dichtehöhe', 'Altitud de densidad'],
  daAxisX: ['écart ISA (°C)', 'ISA deviation (°C)', 'ISA-Abweichung (°C)', 'desviación ISA (°C)'],
  daAxisY: ['altitude-densité (ft)', 'density altitude (ft)', 'Dichtehöhe (ft)', 'altitud de densidad (ft)'],
  daLines: ['Une droite par altitude pression (en milliers de ft) ; trait vertical : l’écart du vol.',
    'One line per pressure altitude (thousands of ft); vertical line: the flight’s deviation.',
    'Eine Gerade je Druckhöhe (in Tausend ft); senkrechte Linie: die Abweichung des Flugs.',
    'Una recta por altitud de presión (en miles de ft); línea vertical: la desviación del vuelo.'
  ],
  daDep: ['Au départ ({id}, {t} °C, QNH {q} hPa) : altitude pression {p} ft, altitude-densité {d} ft.',
    'At departure ({id}, {t} °C, QNH {q} hPa): pressure altitude {p} ft, density altitude {d} ft.',
    'Beim Abflug ({id}, {t} °C, QNH {q} hPa): Druckhöhe {p} ft, Dichtehöhe {d} ft.',
    'En la salida ({id}, {t} °C, QNH {q} hPa): altitud de presión {p} ft, altitud de densidad {d} ft.'
  ],
  daCeil: ['Plafond de la fiche {c} ft : à ISA {d}, il est atteint vers {p} ft d’altitude pression.',
    'Sheet ceiling {c} ft: at ISA {d} it is reached around {p} ft pressure altitude.',
    'Gipfelhöhe des Datenblatts {c} ft: bei ISA {d} wird sie bei etwa {p} ft Druckhöhe erreicht.',
    'Techo de la ficha {c} ft: a ISA {d} se alcanza hacia {p} ft de altitud de presión.'
  ],
  daCeilEst: ['Plafond estimé {c} ft : à ISA {d}, il est atteint vers {p} ft d’altitude pression.',
    'Estimated ceiling {c} ft: at ISA {d} it is reached around {p} ft pressure altitude.',
    'Geschätzte Gipfelhöhe {c} ft: bei ISA {d} wird sie bei etwa {p} ft Druckhöhe erreicht.',
    'Techo estimado {c} ft: a ISA {d} se alcanza hacia {p} ft de altitud de presión.'
  ],
  daNoCeil: ['La fiche ne donne pas de plafond.', 'The sheet gives no ceiling.', 'Das Datenblatt nennt keine Gipfelhöhe.',
    'La ficha no da techo.'
  ],
};
