// V3 fuel — textes [fr, en, de, es] de la route et de ce qui s'y rattache (déplacés tels quels de la table TX de module.js, plafond I65) :
// l'étape Route (calcul, contrôle, itinéraires proposés, voies d'« Auto »), les routes NAT, le plan de vol OACI, le dégagement (critères,
// météo, proposition), le carburant de dégagement, l'heure de passage des routes libres. Ce fichier ne porte que des rangées ; module.js
// les verse dans TX à la place où elles étaient (`...RTX.TEXTS`), la langue est choisie par ctx.t (cadre). Aucun accès à l'écran.
export const TEXTS = {
  route: ['Route', 'Route', 'Route', 'Ruta'],
  dep: ['Départ', 'Departure', 'Abflug', 'Salida'],
  arr: ['Arrivée', 'Arrival', 'Ankunft', 'Llegada'],
  altn: ['Dégagement', 'Alternate', 'Ausweichziel', 'Alternativo'],
  routeText: ['Route (points, voies, niveaux : LFBO/32L TOU UN460 NTS/F280 LFRN/28)',
    'Route (points, airways, levels: LFBO/32L TOU UN460 NTS/F280 LFRN/28)',
    'Route (Punkte, Luftstraßen, Flugflächen: LFBO/32L TOU UN460 NTS/F280 LFRN/28)',
    'Ruta (puntos, aerovías, niveles: LFBO/32L TOU UN460 NTS/F280 LFRN/28)'
  ],
  rinfo: ['{d} · route vraie {t}° · {s}', '{d} · true track {t}° · {s}', '{d} · rechtweisender Kurs {t}° · {s}',
    '{d} · derrota verdadera {t}° · {s}'
  ],
  rsrc: {
    route: ['d’après la route', 'from the route', 'aus der Route', 'según la ruta'],
    // la distance du chemin étendu, celle du devis et de la coupe (§ 10.20) : le dire
    procs: ['d’après la route, procédures comprises', 'from the route, procedures included', 'aus der Route, Verfahren inbegriffen',
      'según la ruta, procedimientos incluidos'
    ],
    ofp: ['d’après l’OFP SimBrief', 'from the SimBrief OFP', 'aus dem SimBrief-OFP', 'según el OFP de SimBrief'],
    manual: ['saisies à la main', 'typed by hand', 'von Hand eingegeben', 'introducidas a mano']
  },
  rnone: ['Distance et route vraie : la route ne se résout pas encore.', 'Distance and true track: the route does not resolve yet.',
    'Entfernung und Kurs: die Route lässt sich noch nicht auflösen.', 'Distancia y derrota: la ruta aún no se resuelve.'
  ],
  rmanual: ['Saisir à la main', 'Type them by hand', 'Von Hand eingeben', 'Introducir a mano'],
  rauto: ['Auto', 'Auto', 'Auto', 'Auto'],
  // « Auto » (ou « Calculer A → B ») touché pendant que les données du pays manquent : la cause écrite contre le bouton éteint, dans l'étape Route (les mots de l'ergonome, 29 déc. 2026 ; auto_wait.js)
  autoWait: ['La route se calculera dès que les données de {c} seront sur ce poste.',
    'The route will be computed as soon as the data of {c} are on this computer.',
    'Die Route wird berechnet, sobald die Daten von {c} auf diesem Rechner sind.',
    'La ruta se calculará en cuanto los datos de {c} estén en este equipo.'
  ],
  // un vol IFR au FL195 ou plus touché pendant que la prise du RAD court : le geste attend le RAD (l'ergonome, 29 déc. 2026 ; auto_wait.js, rad_need.js)
  radWait: ['La route se calculera dès que les restrictions du RAD seront sur ce poste.',
    'The route will be computed as soon as the RAD restrictions are on this computer.',
    'Die Route wird berechnet, sobald die RAD-Beschränkungen auf diesem Rechner sind.',
    'La ruta se calculará en cuanto las restricciones del RAD estén en este equipo.'
  ],
  // la même attente quand la prise prend les points FRA (rad_need.js taking : 'fra' ; l'ergonome, 31 déc. 2026, mot pour mot)
  fraWait: ['La route se calculera dès que les points FRA seront sur ce poste.',
    'The route will be computed as soon as the FRA points are on this computer.',
    'Die Route wird berechnet, sobald die FRA-Punkte auf diesem Rechner sind.',
    'La ruta se calculará en cuanto los puntos FRA estén en este equipo.'
  ],
  // le moteur de route du lanceur (SOG-0080) : calculer la route d'un terrain à l'autre (les points saisis imposés), contrôler la saisie
  rCompute: ['Calculer A → B', 'Compute A → B', 'A → B berechnen', 'Calcular A → B'],
  rCheck: ['Contrôler', 'Check', 'Prüfen', 'Comprobar'],
  rBusy: ['Calcul en cours…', 'Computing…', 'Berechnung läuft…', 'Calculando…'],
  // SOG-0134 : la durée d'un calcul de route, dite au-delà de 3 s, et où elle est passée
  // SOG-0354 (L2b 3) : la preuve de chaque section de l'itinéraire calculé (view.sections d'AeroDB)
  rProofPub: ['{a}–{b} : publiée, route NAT {t} du {d}', '{a}–{b}: published, NAT track {t} of {d}',
    '{a}–{b}: veröffentlicht, NAT-Route {t} vom {d}',
    '{a}–{b}: publicada, ruta NAT {t} del {d}'
  ],
  rProofPubNoDay: ['{a}–{b} : publiée, route NAT {t}', '{a}–{b}: published, NAT track {t}', '{a}–{b}: veröffentlicht, NAT-Route {t}',
    '{a}–{b}: publicada, ruta NAT {t}'
  ],
  rProofComp: ['{a}–{b} : calculée', '{a}–{b}: computed', '{a}–{b}: berechnet', '{a}–{b}: calculada'],
  // la route libre créée quand aucune route NAT du jour ne convient ; les routes écartées ; le départ pris maintenant (suite du moteur)
  rProofFree: ['{a}–{b} : route libre, créée', '{a}–{b}: free route, created', '{a}–{b}: freie Route, erstellt',
    '{a}–{b}: ruta libre, creada'
  ],
  rProofRejected: ['Route NAT {t} écartée : {w}', 'NAT track {t} set aside: {w}', 'NAT-Route {t} verworfen: {w}',
    'Ruta NAT {t} descartada: {w}'
  ],
  // SOG-0411 (E) : écartée pour l'heure à une heure près — de combien, et l'heure de départ limite
  rProofNear: {
    late: ['à {m} min près : partir au plus tard à {t}', 'by {m} min: leave at or before {t}', 'um {m} min: spätestens um {t} abfliegen',
      'por {m} min: salir a más tardar a las {t}'
    ],
    early: ['à {m} min près : partir au plus tôt à {t}', 'by {m} min: leave at or after {t}', 'um {m} min: frühestens um {t} abfliegen',
      'por {m} min: salir no antes de las {t}'
    ]
  },
  // un pli fermé (l'utilisateur : « trop d'infos tue l'info ») : « 6 routes NAT du jour écartées », une raison par route une fois ouvert
  rProofRejN: ['{n} routes NAT du jour écartées', '{n} NAT tracks of the day set aside', '{n} NAT-Routen des Tages verworfen',
    '{n} rutas NAT del día descartadas'
  ],
  rProofRej1: ['1 route NAT du jour écartée', '1 NAT track of the day set aside', '1 NAT-Route des Tages verworfen',
    '1 ruta NAT del día descartada'
  ],
  // décision du 16/11 au soir (la règle de l'utilisateur du 13/11) : sans heure de départ, la validité horaire n'est pas vérifiée — dit
  rProofNoTime: ['Heure de départ non donnée : validité horaire des routes NAT non vérifiée',
    'Departure time not given: time validity of the NAT tracks not checked',
    'Abflugzeit nicht angegeben: zeitliche Gültigkeit der NAT-Routen nicht geprüft',
    'Hora de salida no indicada: validez horaria de las rutas NAT no comprobada'
  ],
  rBusyOcean: ['Vol transocéanique : la recherche peut prendre jusqu’à 20 secondes',
    'Transoceanic flight: the search can take up to 20 seconds', 'Transozeanischer Flug: die Suche kann bis zu 20 Sekunden dauern',
    'Vuelo transoceánico: la búsqueda puede tardar hasta 20 segundos'
  ],
  rBusyS: ['Calcul en cours… {s} s', 'Computing… {s} s', 'Berechnung läuft… {s} s', 'Calculando… {s} s'],
  // SOG-0514 : sans devis, la route est calculée et contrôlée avec les vitesses par défaut du moteur
  rDefaultPerf: [
    'Vitesses par défaut du moteur (450 kt, 2 000 ft/min) : aucune performance connue pour cet aéronef, ses niveaux sont jugés comme ceux d’un avion rapide.',
    'Engine default speeds (450 kt, 2,000 ft/min): no performance known for this aircraft, its levels are judged as those of a fast aeroplane.',
    'Standardgeschwindigkeiten der Engine (450 kt, 2 000 ft/min): keine Leistung für dieses Luftfahrzeug bekannt, seine Höhen werden wie die eines schnellen Flugzeugs beurteilt.',
    'Velocidades por defecto del motor (450 kt, 2 000 ft/min): ninguna prestación conocida para esta aeronave, sus niveles se juzgan como los de un avión rápido.'
  ],
  // SOG-0468 (1) : la copie n'a pu que MONTRER le texte (ni presse-papiers ni copie de secours : une tablette hors contexte sûr)
  copyManual: ['Copie impossible ici : le texte est affiché, copiez-le à la main.',
    'Copying is not possible here: the text is shown, copy it by hand.',
    'Kopieren ist hier nicht möglich: Der Text wird angezeigt, kopieren Sie ihn von Hand.',
    'No se puede copiar aquí: el texto se muestra, cópielo a mano.'
  ],
  // SOG-0208 : un bouton qui ne fait rien sans le dire est un défaut ; le lanceur est vérifié à l'appui
  // SOG-0322 : le site publié (sans lanceur) dit pourquoi il n'y a pas de calcul d'itinéraire, au lieu de ne rien proposer
  rNeedLauncher: ['Le calcul d’itinéraire demande le lanceur du poste.', 'Route computation needs the workstation’s launcher.',
    'Die Routenberechnung braucht den Launcher des Arbeitsplatzes.', 'El cálculo de ruta necesita el lanzador del puesto.'
  ],
  // SOG-0352 : les routes NAT d'un vol qui traverse l'Atlantique nord, dites à l'étape Route avant le calcul
  natValid: ['Routes NAT du {d}, valides jusqu’à {t}', 'NAT tracks of {d}, valid until {t}', 'NAT-Tracks vom {d}, gültig bis {t}',
    'Rutas NAT del {d}, válidas hasta las {t}'
  ],
  natNone: ['Routes NAT pas lues aujourd’hui', 'NAT tracks not read today', 'NAT-Tracks heute nicht gelesen', 'Rutas NAT no leídas hoy'],
  natStale: ['Routes NAT du {d} : périmées', 'NAT tracks of {d}: stale', 'NAT-Tracks vom {d}: veraltet', 'Rutas NAT del {d}: caducadas'],
  natStaleCopy: ['Routes NAT du {d}, publiées depuis le poste : périmées', 'NAT tracks of {d}, published from the workstation: stale',
    'NAT-Tracks vom {d}, vom Arbeitsplatz veröffentlicht: veraltet', 'Rutas NAT del {d}, publicadas desde el puesto: caducadas'
  ],
  natNoCopy: ['Routes NAT : aucune copie publiée depuis le poste', 'NAT tracks: no copy published from the workstation',
    'NAT-Tracks: keine vom Arbeitsplatz veröffentlichte Kopie', 'Rutas NAT: ninguna copia publicada desde el puesto'
  ],
  natRead: ['Lire les routes NAT du jour', 'Read the day’s NAT tracks', 'NAT-Tracks des Tages lesen', 'Leer las rutas NAT del día'],
  // SOG-0413 : les sens présents et leur fenêtre ; la relecture forcée et ce qu'elle a apporté
  natReread: ['Relire les routes NAT', 'Read the NAT tracks again', 'NAT-Tracks erneut lesen', 'Releer las rutas NAT'],
  natDirs: ['Routes NAT du {d} : {w} ; {e}', 'NAT tracks of {d}: {w}; {e}', 'NAT-Tracks vom {d}: {w}; {e}',
    'Rutas NAT del {d}: {w}; {e}'
  ],
  natW: ['vers l’ouest {t}', 'westbound {t}', 'nach Westen {t}', 'hacia el oeste {t}'],
  natE: ['vers l’est {t}', 'eastbound {t}', 'nach Osten {t}', 'hacia el este {t}'],
  natW0: ['aucune vers l’ouest', 'none westbound', 'keine nach Westen', 'ninguna hacia el oeste'],
  natE0: ['aucune vers l’est', 'none eastbound', 'keine nach Osten', 'ninguna hacia el este'],
  natAddedW: ['{n} route(s) ajoutée(s) vers l’ouest', '{n} westbound track(s) added', '{n} Track(s) nach Westen hinzugefügt',
    '{n} ruta(s) añadida(s) hacia el oeste'
  ],
  natAddedE: ['{n} route(s) ajoutée(s) vers l’est', '{n} eastbound track(s) added', '{n} Track(s) nach Osten hinzugefügt',
    '{n} ruta(s) añadida(s) hacia el este'
  ],
  natAdded: ['Relu à {t} : {l}.', 'Read again at {t}: {l}.', 'Erneut gelesen um {t}: {l}.', 'Releído a las {t}: {l}.'],
  natNothing: ['Relu : rien de nouveau à la source.', 'Read again: nothing new at the source.',
    'Erneut gelesen: nichts Neues an der Quelle.',
    'Releído: nada nuevo en la fuente.'
  ],
  natSoon: ['Relu à {t} : nouvelle relecture possible dans une minute.', 'Read again at {t}: next reread possible in one minute.',
    'Erneut gelesen um {t}: nächstes Lesen in einer Minute möglich.', 'Releído a las {t}: nueva relectura posible dentro de un minuto.'
  ],
  natUnchanged: ['Relu à {t} : message du {d} inchangé.', 'Read again at {t}: message of {d} unchanged.',
    'Erneut gelesen um {t}: Meldung vom {d} unverändert.', 'Releído a las {t}: mensaje del {d} sin cambios.'
  ],
  natRenewed: ['Relu à {t} : message du {d}.', 'Read again at {t}: message of {d}.', 'Erneut gelesen um {t}: Meldung vom {d}.',
    'Releído a las {t}: mensaje del {d}.'
  ],
  natReadAt: ['lues à {t}', 'read at {t}', 'gelesen um {t}', 'leídas a las {t}'],
  natReading: ['Lecture des routes NAT…', 'Reading the NAT tracks…', 'NAT-Tracks werden gelesen…', 'Leyendo las rutas NAT…'],
  natBusyL: ['Le poste fait une autre opération : réessayez dans un instant.',
    'The workstation is busy with another operation: try again in a moment.',
    'Der Arbeitsplatz führt einen anderen Vorgang aus: gleich noch einmal versuchen.',
    'El puesto está ocupado con otra operación: vuelva a intentarlo en un momento.'
  ],
  natFail: ['Les routes NAT n’ont pas pu être lues.', 'The NAT tracks could not be read.', 'Die NAT-Tracks konnten nicht gelesen werden.',
    'No se pudieron leer las rutas NAT.'
  ],
  // SOG-0372 : ce que dit la ligne quand la lecture n'a pas rendu des routes valides (jamais l'ancienne phrase seule)
  natRetry: ['La dernière lecture a échoué : nouvel essai possible à {t}.', 'The last read failed: next try possible at {t}.',
    'Das letzte Lesen ist fehlgeschlagen: neuer Versuch ab {t} möglich.', 'La última lectura falló: nuevo intento posible a las {t}.'
  ],
  natSame: ['Lu, mais le message ne porte pas de routes plus récentes que celles du {d}.',
    'Read, but the message carries no tracks newer than those of {d}.',
    'Gelesen, aber die Meldung enthält keine neueren Tracks als die vom {d}.',
    'Leído, pero el mensaje no trae rutas más recientes que las del {d}.'
  ],
  natUnread: ['Route NAT {l} : routes du jour non lues, traversée tracée en direct',
    'NAT track {l}: the day\'s tracks not read, the crossing drawn direct',
    'NAT-Route {l}: Tagesrouten nicht gelesen, Überquerung direkt gezeichnet',
    'Ruta NAT {l}: rutas del día no leídas, travesía trazada en directo'
  ],
  natEnds: ['Route NAT {l} : entrée ou sortie hors de la route du {d}, traversée tracée en direct',
    'NAT track {l}: entry or exit not on the track of {d}, the crossing drawn direct',
    'NAT-Route {l}: Ein- oder Austritt nicht auf der Route vom {d}, Überquerung direkt gezeichnet',
    'Ruta NAT {l}: entrada o salida fuera de la ruta del {d}, travesía trazada en directo'
  ],
  natTrackGone: ['Route NAT {l} : absente des routes du {d}', 'NAT track {l}: not in the tracks of {d}',
    'NAT-Track {l}: nicht in den Tracks vom {d}',
    'Ruta NAT {l}: ausente de las rutas del {d}'
  ],
  natDropped: ['Routes NAT du {d} lues : les propositions par des routes NAT d’un autre jour sont retirées.',
    'NAT tracks of {d} read: the proposals through NAT tracks of another day are removed.',
    'NAT-Tracks vom {d} gelesen: die Vorschläge über NAT-Tracks eines anderen Tages sind entfernt.',
    'Rutas NAT del {d} leídas: se retiran las propuestas por rutas NAT de otro día.'
  ],
  rNoLauncher: ['Disponible avec le lanceur du poste (il ne répond pas).',
    'Available with the workstation’s launcher (it does not answer).',
    'Mit dem Launcher des Arbeitsplatzes verfügbar (er antwortet nicht).', 'Disponible con el lanzador del puesto (no responde).'
  ],
  rNeedAds: ['Renseignez le départ et l’arrivée.', 'Fill in the departure and the arrival.', 'Abflug und Ankunft eingeben.',
    'Indique la salida y la llegada.'
  ],
  rNone: ['Aucun itinéraire proposé.', 'No route proposed.', 'Keine Route vorgeschlagen.', 'Ningún itinerario propuesto.'],
  rPrimary: ['Route calculée', 'Computed route', 'Berechnete Route', 'Ruta calculada'],
  rVariant: ['Variante {n}', 'Alternative {n}', 'Variante {n}', 'Variante {n}'],
  rLimits: ['Ce que le contrôle ne couvre pas', 'What the check does not cover', 'Was die Prüfung nicht abdeckt',
    'Lo que la comprobación no cubre'
  ],
  rFail: ['Le calcul de route n’a pas répondu.', 'The route computation did not answer.', 'Die Routenberechnung hat nicht geantwortet.',
    'El cálculo de ruta no ha respondido.'
  ],
  rRetry: ['Réessayer', 'Try again', 'Erneut versuchen', 'Reintentar'],
  rTake: ['Choisir', 'Choose', 'Auswählen', 'Elegir'], // SOG-0134 : un appui montre, « Choisir » prend
  // SOG-0224 : après « Choisir », les autres itinéraires disparaissent ; cette ligne dit celui qui a été pris
  // SOG-0545 (l'ergonome) : « choisi », le mot du bouton « Choisir » (plus « pris »)
  rTakenLine: ['Itinéraire choisi : {name}. La route est modifiée.', 'Route chosen: {name}. The route is changed.',
    'Route gewählt: {name}. Die Route ist geändert.', 'Itinerario elegido: {name}. La ruta se ha cambiado.'
  ],
  rTakenLine0: ['Itinéraire choisi. La route est modifiée.', 'Route chosen. The route is changed.',
    'Route gewählt. Die Route ist geändert.',
    'Itinerario elegido. La ruta se ha cambiado.'
  ],
  // le bloc « Aides radio » de l'étape Départ (SOG-0200)
  aidsTitle: ['Aides radio', 'Radio aids', 'Funknavigationshilfen', 'Radioayudas'],
  // le temps sur zone par point (CONCEPTION 11/11 § 1 bis)
  holdField: ['Sur zone à {id} (min)', 'Time on area at {id} (min)', 'Zeit im Gebiet bei {id} (min)', 'Tiempo en zona en {id} (min)'],
  holdLabel: ['Sur zone', 'On area', 'Im Gebiet', 'En zona'],
  holdMission: ['mission : {min} à {max}', 'mission: {min} to {max}', 'Einsatz: {min} bis {max}', 'misión: {min} a {max}'],
  holdAdd: ['Ajouter un temps sur zone à {id}', 'Add a time on area at {id}', 'Zeit im Gebiet bei {id} hinzufügen',
    'Añadir un tiempo en zona en {id}'
  ],
  holdLine: ['Sur zone · {id} · {n} min', 'On area · {id} · {n} min', 'Im Gebiet · {id} · {n} min', 'En zona · {id} · {n} min'],
  holdLineRange: ['Sur zone · {id} · {min} à {max} min, {n} comptées', 'On area · {id} · {min} to {max} min, {n} counted',
    'Im Gebiet · {id} · {min} bis {max} min, {n} gezählt', 'En zona · {id} · {min} a {max} min, {n} contados'
  ],
  holdUnread: ['Mission : durée non lue — {l}.', 'Mission: duration not read — {l}.', 'Mission: Dauer nicht gelesen — {l}.',
    'Misión: duración no leída — {l}.'
  ],
  // Q-0019 : un direct au compas plus long de 2 % que son grand cercle
  rhumbLong: ['{a} → {b} : {r} NM au compas, {g} par le grand cercle (+{p} %) : ajoutez des points intermédiaires.',
    '{a} → {b}: {r} NM by compass, {g} by the great circle (+{p} %): add intermediate points.',
    '{a} → {b}: {r} NM nach Kompass, {g} über den Großkreis (+{p} %): fügen Sie Zwischenpunkte hinzu.',
    '{a} → {b}: {r} NM a rumbo, {g} por el círculo máximo (+{p} %): añada puntos intermedios.'
  ],
  aidsNone: ['Aucune aide radio en base pour ce vol.', 'No radio aid in the base for this flight.',
    'Keine Funknavigationshilfe in der Basis für diesen Flug.',
    'Ninguna radioayuda en la base para este vuelo.'
  ],
  // le carburant de dégagement (SOG-0225)
  // SOG-0399 : le total du dégagement, puis ses trois parts au-dessus de lui (remise des gaz, trajet, approche)
  altnLine: ['Dégagement {id}', 'Alternate {id}', 'Ausweichflugplatz {id}', 'Alternativo {id}'],
  altnLeg: ['Trajet {a} → {id} · {nm} NM{fl} · {src} · {w}', 'Leg {a} → {id} · {nm} NM{fl} · {src} · {w}',
    'Strecke {a} → {id} · {nm} NM{fl} · {src} · {w}', 'Trayecto {a} → {id} · {nm} NM{fl} · {src} · {w}'
  ],
  altnGoAround: ['Remise des gaz à {a} : {m} min au débit de montée, {k}', 'Go-around at {a}: {m} min at the climb flow, {k}',
    'Durchstarten in {a}: {m} min mit dem Steigflugverbrauch, {k}', 'Motor y al aire en {a}: {m} min al consumo de subida, {k}'
  ],
  altnApproach: ['Approche à {id} : {m} min au débit d’attente, {k}', 'Approach at {id}: {m} min at the holding flow, {k}',
    'Anflug in {id}: {m} min mit dem Warteverbrauch, {k}', 'Aproximación en {id}: {m} min al consumo de espera, {k}'
  ],
  altnFlat: ['forfait', 'flat allowance', 'Pauschale', 'tanto alzado'],
  altnFlatSheet: ['forfait de la fiche', 'flat allowance of the sheet', 'Pauschale des Datenblatts', 'tanto alzado de la ficha'],
  altnNone: ['Dégagement : aucun terrain saisi', 'Alternate: no aerodrome entered', 'Ausweichflugplatz: keiner eingegeben',
    'Alternativo: ningún aeródromo introducido'
  ],
  altnUnknown: ['Dégagement {id} : position inconnue, non compté', 'Alternate {id}: position unknown, not counted',
    'Ausweichflugplatz {id}: Position unbekannt, nicht gezählt',
    'Alternativo {id}: posición desconocida, no contado'
  ],
  altnPending: ['Dégagement {id} : position en lecture…', 'Alternate {id}: reading its position…',
    'Ausweichflugplatz {id}: Position wird gelesen…', 'Alternativo {id}: leyendo su posición…'
  ],
  altnSheet: ['moyenne de la fiche', 'average of the sheet', 'Mittelwert des Datenblatts', 'media de la ficha'],
  altnModel: ['montée, croisière, descente calculées', 'climb, cruise, descent computed', 'Steigflug, Reiseflug, Sinkflug berechnet',
    'subida, crucero, descenso calculados'
  ],
  altnWind: ['vent {d}/{s} kt', 'wind {d}/{s} kt', 'Wind {d}/{s} kt', 'viento {d}/{s} kt'],
  altnNoWind: ['vent inconnu', 'wind unknown', 'Wind unbekannt', 'viento desconocido'],
  // la famille et la série du vol (SOG-0202 T2) ; les mots du compte rendu (l'utilisateur, 10 nov. : « famille / série »)
  theme: ['Famille', 'Family', 'Familie', 'Familia'],
  series: ['Série', 'Series', 'Serie', 'Serie'],
  themeNone: ['— aucune —', '— none —', '— keine —', '— ninguna —'],
  // SOG-0545 (l'ergonome, maquette v2) : « choisie », puisque le bouton dit « Choisir »
  rTaken: ['choisie', 'chosen', 'gewählt', 'elegida'],
  // SOG-0545 : les deux mentions (au meilleur temps, au moindre carburant d'étape) ; SOG-0552 (l'ergonome, 23/11) : le verdict
  // `conform` du moteur dit « Aucune infraction trouvée » (« conforme » affirmait ce que le moteur ne sait pas)
  rFastest: ['la plus rapide', 'fastest', 'die schnellste', 'la más rápida'],
  rCheapest: ['la plus économe', 'most economical', 'die sparsamste', 'la más económica'],
  rConformShort: ['Aucune infraction trouvée', 'No violation found', 'Keine Verstöße gefunden', 'No se encontró ninguna infracción'],
  // SOG-0554 (l'ergonome) : le pli « Non vérifiable » d'une carte dit ce qu'il ouvre (le verdict est déjà dit en gras au-dessus)
  rSeeWhy: ['Voir pourquoi', 'See why', 'Gründe anzeigen', 'Ver por qué'],
  // SOG-0548 (l'ergonome) : sur la ligne « enfreint » d'un raccord au-delà de sa limite, ce qui manque pour le terrain
  // SOG-0638 (l'ergonome, 25/11) : dès que la route est demandée, un terrain du vol au catalogue de procédures VIDE, dit contre « Calculer » —
  // un geste de lecture existe (son bouton suit), ou l'État n'a pas de lecteur
  noProcRead: ['Aucune procédure de {ad} n’est dans la base : sans elles, la route est refusée à son raccordement.',
    'No procedure of {ad} is in the database: without them, the route is refused at its connection.',
    'Keine Verfahren von {ad} sind in der Datenbank: ohne sie wird die Route bei ihrer Anbindung abgelehnt.',
    'Ningún procedimiento de {ad} está en la base: sin ellos, la ruta se rechaza en su enlace.'
  ],
  noProcNone: [
    'Aucune procédure de {ad} n’est dans la base, et la suite n’a pas de lecteur de procédures pour cet État : la route sera refusée à son raccordement.',
    'No procedure of {ad} is in the database, and the suite has no procedure reader for this State: the route will be refused at its connection.',
    'Keine Verfahren von {ad} sind in der Datenbank, und die Suite hat keinen Verfahrensleser für diesen Staat: die Route wird bei ihrer Anbindung abgelehnt.',
    'Ningún procedimiento de {ad} está en la base, y la suite no tiene lector de procedimientos para este Estado: la ruta será rechazada en su enlace.'
  ],
  rNoArrRead: ['aucune arrivée lue pour {ad}', 'no arrival read for {ad}', 'keine Ankunft für {ad} gelesen',
    'ninguna llegada leída para {ad}'
  ],
  rNoDepRead: ['aucun départ lu pour {ad}', 'no departure read for {ad}', 'kein Abflug für {ad} gelesen',
    'ninguna salida leída para {ad}'
  ],
  // insécable : jamais « 0 » en fin de ligne et « écart » sur la suivante (capture F241 à 390 px)
  rFaults: ['{n} écart(s)', '{n} deviation(s)', '{n} Abweichung(en)', '{n} desviación(es)'],
  // le genre d'un écart (SOG-0134), quand le moteur ne donne pas l'identifiant de la règle
  rKinds: {
    RAD: ['RAD', 'RAD', 'RAD', 'RAD'],
    FRA: ['FRA', 'FRA', 'FRA', 'FRA'],
    direction: ['sens', 'direction', 'Richtung', 'sentido'],
    floor: ['plancher', 'floor', 'Untergrenze', 'suelo'],
    ceiling: ['plafond', 'ceiling', 'Obergrenze', 'techo'],
    continuity: ['continuité', 'continuity', 'Kontinuität', 'continuidad'],
    altitude: ['altitude', 'altitude', 'Höhe', 'altitud']
  },
  rMore: ['{n} autre(s)', '{n} more', '{n} weitere', '{n} más'], // SOG-0468 : accordé par le cadre (« 1 autre », jamais « 1 autres »)
  // le contrôle par tronçon (SOG-0161) : trois mots et trois nombres, jamais « contrôlé » seul avant 100 %
  // SOG-0532 (l'ergonome) : le partage sous un itinéraire, chaque nombre avec son mot, les parts nulles omises ; montré sous 100 %
  rShare: {
    controlled: ['distance contrôlée : {v} %', 'distance checked: {v} %', 'geprüfte Strecke: {v} %', 'distancia controlada: {v} %'],
    incomplete: ['données incomplètes : {v} %', 'incomplete data: {v} %', 'unvollständige Daten: {v} %', 'datos incompletos: {v} %'],
    fallback: ['sans réseau : {v} %', 'no network: {v} %', 'ohne Netz: {v} %', 'sin red: {v} %'],
    error: ['en infraction : {v} %', 'in breach: {v} %', 'regelwidrig: {v} %',
      'en infracción: {v} %'
    ] // le mot de l'ergonome (20/11), en premier sur la ligne
  },
  rCtrl: {
    controlled: ['contrôlé', 'checked', 'geprüft', 'controlado'],
    incomplete: ['incomplet', 'incomplete', 'unvollständig', 'incompleto'],
    fallback: ['repli', 'fallback', 'Ersatz', 'respaldo'],
    error: ['erreur', 'error', 'Fehler', 'error']
  },
  rSections: ['Tronçons ({n})', 'Sections ({n})', 'Abschnitte ({n})', 'Tramos ({n})'],
  rLegend: ['Légende', 'Legend', 'Legende', 'Leyenda'], // les natures des tronçons, mêmes mots et mêmes traits que la Carte (SOG-0134)
  rTakenShare: ['Itinéraire pris — {share}.', 'Route taken — {share}.', 'Route übernommen — {share}.', 'Itinerario tomado: {share}.'],
  // un plan impossible : les propositions de repli du moteur, à part (AeroDB 9a7f1dde3), jamais dites contrôlées
  // SOG-0224 : l'objet « propositions en cours » dit son âge, se dit périmé, se ferme
  rAge: ['Calculé à {t}', 'Computed at {t}', 'Berechnet um {t}', 'Calculado a las {t}'],
  // the ONE cause that played (RA.staleCause; the ergonomist, 21 Dec 2026): the former sentence cut in its three parts, no new word — it listed the three
  // causes whatever the one; a procedure read since the computation (procStale) is a change of the base
  rStale: {
    base: ['Périmé (calculé à {t}) : base changée', 'Stale (computed at {t}): database changed',
      'Veraltet (berechnet um {t}): Datenbank geändert',
      'Caducado (calculado a las {t}): base cambiada'
    ],
    nat: ['Périmé (calculé à {t}) : routes NAT d’un autre jour', 'Stale (computed at {t}): NAT tracks of another day',
      'Veraltet (berechnet um {t}): NAT-Tracks eines anderen Tages', 'Caducado (calculado a las {t}): rutas NAT de otro día'
    ],
    airac: ['Périmé (calculé à {t}) : nouvel AIRAC', 'Stale (computed at {t}): new AIRAC', 'Veraltet (berechnet um {t}): neuer AIRAC',
      'Caducado (calculado a las {t}): nuevo AIRAC'
    ],
    // the cycle in force not published yet (status().outdated): the hour of the computation teaches nothing, the cause is the base; no gesture — there is
    // nothing to do but wait (the ergonomist, 21 Dec 2026, (A))
    unpublished: ['Base d’un cycle passé : le cycle en vigueur n’est pas encore publié.',
      'Base of a past cycle: the cycle in force is not published yet.',
      'Basis eines früheren Zyklus: Der gültige Zyklus ist noch nicht veröffentlicht.',
      'Base de un ciclo pasado: el ciclo vigente aún no está publicado.'
    ]
  },
  rRecompute: ['Recalculer', 'Compute again', 'Neu berechnen', 'Recalcular'],
  // SOG-0389 (b) : un vol sans niveau — le moteur calcule à son niveau par défaut ; dit en tête de la route, avec le chemin du champ Niveau
  rNoLevel: ['Niveau non donné : route calculée à FL{fl} par défaut', 'Level not given: route computed at FL{fl} by default',
    'Flugfläche nicht angegeben: Route standardmäßig auf FL{fl} berechnet', 'Nivel no indicado: ruta calculada a FL{fl} por defecto'
  ],
  rNoLevel0: ['Niveau non donné : route calculée au niveau par défaut du moteur',
    'Level not given: route computed at the engine’s default level',
    'Flugfläche nicht angegeben: Route auf der Standardflugfläche des Rechners berechnet',
    'Nivel no indicado: ruta calculada al nivel por defecto del motor'
  ],
  rNoLevelGo: ['Donner le niveau', 'Give the level', 'Flugfläche angeben', 'Indicar el nivel'],
  // SOG-0391 (b) : la route libre créée, dite en tête avec sa cause (celle des routes NAT du sens du vol : l'heure, le niveau, les deux)
  rFreeTime: ['Route libre : aucune route NAT valable à l’entrée de l’océan vers {at}{dw}',
    'Free route: no NAT track valid at the ocean entry about {at}{dw}',
    'Freie Route: keine NAT-Route gültig am Ozeaneintritt gegen {at}{dw}',
    'Ruta libre: ninguna ruta NAT válida en la entrada al océano hacia las {at}{dw}'
  ],
  rFreeTime0: ['Route libre : aucune route NAT valable à l’heure du passage{dw}',
    'Free route: no NAT track valid at the time of passage{dw}',
    'Freie Route: keine NAT-Route gültig zur Durchflugzeit{dw}', 'Ruta libre: ninguna ruta NAT válida a la hora del paso{dw}'
  ],
  rFreeLevel: ['Route libre : aucune route NAT n’offre le FL{fl}{dir}', 'Free route: no NAT track offers FL{fl}{dir}',
    'Freie Route: keine NAT-Route bietet FL{fl}{dir}', 'Ruta libre: ninguna ruta NAT ofrece el FL{fl}{dir}'
  ],
  rFreeLevel0: ['Route libre : aucune route NAT n’offre le niveau du calcul{dir}',
    'Free route: no NAT track offers the level computed{dir}',
    'Freie Route: keine NAT-Route bietet die berechnete Flugfläche{dir}',
    'Ruta libre: ninguna ruta NAT ofrece el nivel calculado{dir}'
  ],
  rFreeBoth: ['Route libre : {dir} écartées, {nt} pour l’heure{tp}, {nl} pour le niveau (FL{fl} non offert)',
    'Free route: {dir} set aside, {nt} for the time{tp}, {nl} for the level (FL{fl} not offered)',
    'Freie Route: {dir} verworfen, {nt} wegen der Zeit{tp}, {nl} wegen der Flugfläche (FL{fl} nicht angeboten)',
    'Ruta libre: {dir} descartadas, {nt} por la hora{tp}, {nl} por el nivel (FL{fl} no ofrecido)'
  ],
  rFree0: ['Route libre : aucune route NAT du jour ne convient', 'Free route: no NAT track of the day suits',
    'Freie Route: keine NAT-Route des Tages passt', 'Ruta libre: ninguna ruta NAT del día conviene'
  ],
  rFreeDir: {
    east: ['routes vers l’est', 'eastbound tracks', 'Routen nach Osten', 'rutas hacia el este'],
    west: ['routes vers l’ouest', 'westbound tracks', 'Routen nach Westen', 'rutas hacia el oeste'],
    none: ['routes NAT', 'NAT tracks', 'NAT-Routen', 'rutas NAT'] // le sens non dit par le moteur : rien n'est deviné
  },
  rFreeWin: ['{dir} : {win}', '{dir}: {win}', '{dir}: {win}', '{dir}: {win}'],
  rFreeAt: ['entrée de l’océan vers {at}', 'ocean entry about {at}', 'Ozeaneintritt gegen {at}', 'entrada al océano hacia las {at}'],
  // SOG-0403 R1 : l'heure jugée au 30° ouest (NAT Doc 007 § 2.1.3)
  rFreeTime30: ['Route libre : aucune route NAT valable au 30° ouest vers {at}{dw}',
    'Free route: no NAT track valid at 30° west about {at}{dw}',
    'Freie Route: keine NAT-Route gültig bei 30° West gegen {at}{dw}',
    'Ruta libre: ninguna ruta NAT válida a 30° oeste hacia las {at}{dw}'
  ],
  rFreeAt30: ['passage au 30° ouest vers {at}', 'crossing 30° west about {at}', 'Überflug von 30° West gegen {at}',
    'paso por 30° oeste hacia las {at}'
  ],
  // SOG-0401 : ce qui a été vérifié, et ce qui ne l'a pas été, en tête des itinéraires ; le détail dans le pli
  // insécables : « 0 écart contrôlé » d'un bloc (l'ergonome, capture F250 : coupé après « écart »)
  rFaults0: ['0 écart contrôlé', '0 checked deviations', '0 geprüfte Abweichungen', '0 desviaciones controladas'],
  // SOG-0532 (3), (4) : une route qui enfreint une règle connue — sur sa ligne, à sa prise, et avant « Copier pour Eurocontrol »
  rFaulty: ['enfreint {n} règle(s) connue(s)', 'breaks {n} known rule(s)', 'verletzt {n} bekannte Regel(n)',
    'infringe {n} regla(s) conocida(s)'
  ],
  rTakenFaulty: ['Itinéraire pris — il enfreint {n} règle(s) connue(s) : Eurocontrol refusera ce plan.',
    'Route taken — it breaks {n} known rule(s): Eurocontrol will refuse this plan.',
    'Route übernommen — sie verletzt {n} bekannte Regel(n): Eurocontrol wird diesen Plan ablehnen.',
    'Itinerario tomado: infringe {n} regla(s) conocida(s); Eurocontrol rechazará este plan.'
  ],
  fplViolations: ['{n} règle(s) connue(s) enfreinte(s) — Eurocontrol refusera ce plan',
    '{n} known rule(s) broken — Eurocontrol will refuse this plan',
    '{n} bekannte Regel(n) verletzt — Eurocontrol wird diesen Plan ablehnen',
    '{n} regla(s) conocida(s) infringida(s): Eurocontrol rechazará este plan'
  ],
  rRadSpaces: ['Espaces inconnus de la base : leurs règles RAD ne sont pas vérifiées',
    'Spaces unknown to the base: their RAD rules are not checked',
    'Der Basis unbekannte Lufträume: ihre RAD-Regeln werden nicht geprüft',
    'Espacios desconocidos de la base: sus reglas RAD no se comprueban'
  ],
  rRadReview: ['Conditions RAD laissées à examiner', 'RAD conditions left to examine', 'Zu prüfende RAD-Bedingungen',
    'Condiciones RAD por examinar'
  ],
  rRadCut: ['liste bornée : {n} sur {t}', 'list bounded: {n} of {t}', 'Liste begrenzt: {n} von {t}', 'lista limitada: {n} de {t}'],
  rFreeValid: ['valables {win}', 'valid {win}', 'gültig {win}', 'válidas {win}'],
  // SOG-0402 : « Copier pour Eurocontrol » et son pli de relecture
  fplCopy: ['Copier pour Eurocontrol', 'Copy for Eurocontrol', 'Für Eurocontrol kopieren', 'Copiar para Eurocontrol'],
  // SOG-0533 : le niveau changé après le calcul de la route prise — sous la route, puis au-dessus de « Copier pour Eurocontrol » ;
  // SOG-0548 : son propre nom (« rStale » deux fois : celle-ci écrasait la ligne de la liste périmée, « Périmé (calculé à {t}) … »)
  // SOG-0572 (l'ergonome) : à la place de « Copier pour Eurocontrol » sur une route périmée — une ligne, sans bouton (le « Recalculer »
  // de l'étape est sous la route)
  fplStaleCopy: ['La copie pour Eurocontrol revient après le recalcul de la route.',
    'The copy for Eurocontrol comes back once the route is computed again.',
    'Die Kopie für Eurocontrol kommt nach der Neuberechnung der Route zurück.',
    'La copia para Eurocontrol vuelve tras recalcular la ruta.'
  ],
  // SOG-0572 (l'ergonome) : à la place de « Copier pour Eurocontrol », l'état d'une route prise périmée (puis « Recalculer »)
  fplStale: ['Route calculée pour le FL{c}, {type} : le vol a changé.', 'Route computed for FL{c}, {type}: the flight has changed.',
    'Route für FL{c}, {type} berechnet: der Flug hat sich geändert.', 'Ruta calculada para el FL{c}, {type}: el vuelo ha cambiado.'
  ],
  fplStaleLevel: ['Route calculée pour le FL{c} : le vol est au FL{f}.', 'Route computed for FL{c}: the flight is at FL{f}.',
    'Route für FL{c} berechnet: der Flug ist auf FL{f}.', 'Ruta calculada para el FL{c}: el vuelo está en el FL{f}.'
  ],
  // SOG-0529 (2) : une route qui n'est qu'un direct — la route vide porte déjà départ → arrivée : le devis, la Carte et le plan de vol (« DCT »)
  // la comptent en ligne droite ; la phrase le dit, puis sa longueur (l'ergonome, 22 déc. 2026 : pas de bouton « Route directe », ni « case 15 » ni « DCT »)
  // sa longueur seulement, sans prédiction (le relais : rien d'inventé) ; le jugement, s'il existe, est celui du contrôle de route
  fplFold: ['Plan de vol OACI (relecture)', 'ICAO flight plan (review)', 'ICAO-Flugplan (Durchsicht)', 'Plan de vuelo OACI (revisión)'],
  fplId: ['Identifiant', 'Identification', 'Kennung', 'Identificación'],
  fplNeutral: [
    'Identifiant neutre par défaut ({id}) ; l’immatriculation, exigée par Eurocontrol, est en case 18 (REG/) ; rien ne part sans votre geste.',
    'Neutral identification by default ({id}); the registration, required by Eurocontrol, is in item 18 (REG/); nothing leaves without your gesture.',
    'Standardmäßig neutrale Kennung ({id}); das von Eurocontrol verlangte Kennzeichen steht in Feld 18 (REG/); nichts geht ohne Ihr Zutun hinaus.',
    'Identificación neutra por defecto ({id}); la matrícula, exigida por Eurocontrol, va en la casilla 18 (REG/); nada sale sin su gesto.'
  ],
  fplEquip: [
    'Équipement supposé, pour ne contrôler que la route : {e} et PBN/{p} ; sans liaison de données, une erreur CPDLC peut rester.',
    'Equipment assumed, to check the route only: {e} and PBN/{p}; without data link, a CPDLC error may remain.',
    'Angenommene Ausrüstung, nur um die Route zu prüfen: {e} und PBN/{p}; ohne Datenlink kann ein CPDLC-Fehler bleiben.',
    'Equipo supuesto, para comprobar solo la ruta: {e} y PBN/{p}; sin enlace de datos, puede quedar un error CPDLC.'
  ],
  fplNow: ['Départ : maintenant, arrondi aux cinq minutes suivantes ({t}).', 'Departure: now, rounded up to the next five minutes ({t}).',
    'Abflug: jetzt, auf die nächsten fünf Minuten aufgerundet ({t}).', 'Salida: ahora, redondeada a los cinco minutos siguientes ({t}).'
  ],
  fplAt: ['Départ : l’heure du vol ({t}).', 'Departure: the flight’s time ({t}).', 'Abflug: die Zeit des Flugs ({t}).',
    'Salida: la hora del vuelo ({t}).'
  ],
  fplNoSid: ['Aucune SID écrite : le raccord direct depuis {ad} est jugé par Eurocontrol.',
    'No SID written: the direct connection from {ad} is judged by Eurocontrol.',
    'Keine SID geschrieben: die Direktverbindung ab {ad} beurteilt Eurocontrol.',
    'Ninguna SID escrita: la conexión directa desde {ad} la juzga Eurocontrol.'
  ],
  fplNoStar: ['Aucune STAR écrite : le raccord direct vers {ad} est jugé par Eurocontrol.',
    'No STAR written: the direct connection to {ad} is judged by Eurocontrol.',
    'Keine STAR geschrieben: die Direktverbindung nach {ad} beurteilt Eurocontrol.',
    'Ninguna STAR escrita: la conexión directa hacia {ad} la juzga Eurocontrol.'
  ],
  fplOceanic: ['Routes NAT, voies nord-américaines et points de l’Atlantique Nord : non contrôlés par Eurocontrol.',
    'NAT tracks, North American routes and North Atlantic points: not checked by Eurocontrol.',
    'NAT-Routen, nordamerikanische Strecken und Punkte des Nordatlantiks: von Eurocontrol nicht geprüft.',
    'Rutas NAT, rutas norteamericanas y puntos del Atlántico Norte: no comprobados por Eurocontrol.'
  ],
  fplBad: ['Le message ne peut pas être copié : {l}.', 'The message cannot be copied: {l}.',
    'Die Nachricht kann nicht kopiert werden: {l}.',
    'El mensaje no puede copiarse: {l}.'
  ],
  // SOG-0398 : la ligne sous les terrains — l'état du dégagement (SOG-0690 b : altn_wx.js chosenSay), ses critères dans un pli ; la tête
  // de la ligne (le relais, 28/11 : « Dégagement XQAL : », puis le verdict en mots)
  altnHead: ['Dégagement {id} :', 'Alternate {id}:', 'Ausweichflugplatz {id}:', 'Alternativo {id}:'],
  altnFold: ['Critères du dégagement', 'Alternate criteria', 'Kriterien des Ausweichflugplatzes', 'Criterios del alternativo'],
  // SOG-0559 (l'ergonome, 23/11) : la météo du dégagement non jugée — la cause sur la ligne, toujours visible ; puis l'observation du METAR
  // (jamais un jugement : un METAR est une observation) ; le repli garde la règle
  altnWxNoTaf: ['{ad} : pas de TAF.', '{ad}: no TAF.', '{ad}: kein TAF.', '{ad}: sin TAF.'],
  altnWxNone: ['{ad} : ni TAF ni METAR.', '{ad}: neither TAF nor METAR.', '{ad}: weder TAF noch METAR.', '{ad}: ni TAF ni METAR.'],
  altnWxNoTime: ['Sans date de vol, la météo du dégagement n’est pas jugée.',
    'Without a flight date, the alternate’s weather is not judged.',
    'Ohne Flugdatum wird das Wetter des Ausweichflugplatzes nicht beurteilt.',
    'Sin fecha de vuelo, la meteorología del alternativo no se evalúa.'
  ],
  altnWxOutside: ['{ad} : l’arrivée ({at}) est hors de la validité du TAF.', '{ad}: the arrival ({at}) is outside the TAF’s validity.',
    '{ad}: die Ankunft ({at}) liegt außerhalb der Gültigkeit des TAF.', '{ad}: la llegada ({at}) está fuera de la validez del TAF.'
  ],
  altnWxNoCat: ['{ad} : le TAF ne donne pas de catégorie à l’heure d’arrivée.', '{ad}: the TAF gives no category at the arrival time.',
    '{ad}: der TAF gibt zur Ankunftszeit keine Kategorie an.', '{ad}: el TAF no da categoría a la hora de llegada.'
  ],
  altnWxObs: ['METAR de {t} : {c}.', 'METAR of {t}: {c}.', 'METAR von {t}: {c}.', 'METAR de las {t}: {c}.'],
  altnWxRule: ['Météo : jugée sur le TAF, une heure avant et après l’arrivée.',
    'Weather: judged on the TAF, one hour either side of the arrival.',
    'Wetter: nach dem TAF beurteilt, eine Stunde vor und nach der Ankunft.',
    'Meteorología: evaluada con el TAF, una hora antes y después de la llegada.'
  ],
  altnHard: ['en dur', 'hard', 'befestigte', 'pavimentada'],
  altnAny: ['hors plan d’eau', 'other than water', 'außer Wasser', 'fuera de lámina de agua'],
  altnWhy: {
    rwyOk: ['Piste : la plus longue piste {s} fait {l} ft ; la fiche demande {m} ft.',
      'Runway: the longest {s} runway is {l} ft; the sheet asks for {m} ft.',
      'Piste: die längste {s} Piste misst {l} ft; das Blatt verlangt {m} ft.',
      'Pista: la pista {s} más larga mide {l} ft; la ficha pide {m} ft.'
    ],
    rwyShort: ['Piste : la plus longue piste {s} fait {l} ft, sous les {m} ft de la fiche.',
      'Runway: the longest {s} runway is {l} ft, below the sheet’s {m} ft.',
      'Piste: die längste {s} Piste misst {l} ft, unter den {m} ft des Blatts.',
      'Pista: la pista {s} más larga mide {l} ft, por debajo de los {m} ft de la ficha.'
    ],
    rwyNoHard: ['Piste : aucune piste en dur ; la fiche en demande une de {m} ft.',
      'Runway: no hard runway; the sheet asks for one of {m} ft.',
      'Piste: keine befestigte Piste; das Blatt verlangt eine von {m} ft.',
      'Pista: ninguna pista pavimentada; la ficha pide una de {m} ft.'
    ],
    rwyNoSheet: ['Piste : non vérifiée — la fiche de l’aéronef ne donne pas de longueur de piste mini.',
      'Runway: not checked — the aircraft sheet gives no minimum runway length.',
      'Piste: nicht geprüft — das Luftfahrzeugblatt nennt keine Mindestpistenlänge.',
      'Pista: no comprobada — la ficha de la aeronave no da longitud mínima de pista.'
    ],
    rwyUnread: ['Piste : non vérifiée — base aéronautique indisponible.', 'Runway: not checked — aeronautical database unavailable.',
      'Piste: nicht geprüft — Luftfahrtdatenbank nicht verfügbar.', 'Pista: no comprobada — base aeronáutica no disponible.'
    ],
    rwyNoAd: ['Piste : non vérifiée — terrain inconnu de la base.', 'Runway: not checked — aerodrome unknown to the base.',
      'Piste: nicht geprüft — Flugplatz der Datenbank unbekannt.', 'Pista: no comprobada — aeródromo desconocido en la base.'
    ],
    rwyNoData: ['Piste : non vérifiée — la base ne donne pas la longueur des pistes de ce terrain.',
      'Runway: not checked — the base does not give this aerodrome’s runway lengths.',
      'Piste: nicht geprüft — die Datenbank nennt die Pistenlängen dieses Flugplatzes nicht.',
      'Pista: no comprobada — la base no da la longitud de las pistas de este aeródromo.'
    ],
    rwyType: ['Piste : non vérifiée — revêtement de la fiche ({t}) non lu dans la base.',
      'Runway: not checked — the sheet’s surface ({t}) is not read from the base.',
      'Piste: nicht geprüft — der Belag des Blatts ({t}) wird aus der Datenbank nicht gelesen.',
      'Pista: no comprobada — la superficie de la ficha ({t}) no se lee en la base.'
    ],
    aidsApp: ['Moyens : {n} approche(s) aux instruments dans la base.', 'Aids: {n} instrument approach(es) in the base.',
      'Navigationshilfen: {n} Instrumentenanflug/-anflüge in der Datenbank.',
      'Medios: {n} aproximación(es) instrumental(es) en la base.'
    ],
    aidsVisual: ['Moyens : aucune approche aux instruments dans la base — à vue seulement.',
      'Aids: no instrument approach in the base — visual only.',
      'Navigationshilfen: kein Instrumentenanflug in der Datenbank — nur Sichtanflug.',
      'Medios: ninguna aproximación instrumental en la base — solo visual.'
    ],
    aidsPartial: ['Moyens : non vérifiés — procédures du terrain lues en partie, sans approche parmi les pages lues.',
      'Aids: not checked — the aerodrome’s procedures partly read, no approach among the pages read.',
      'Navigationshilfen: nicht geprüft — Verfahren des Flugplatzes teilweise gelesen, kein Anflug in den gelesenen Seiten.',
      'Medios: no comprobados — procedimientos del aeródromo leídos en parte, sin aproximación en las páginas leídas.'
    ],
    // SOG-0528 : la distance de l'arrivée, la règle de la proposition (30 à 300 NM)
    distFar: ['Distance : {d} NM de l’arrivée, au-delà des {max} NM d’un dégagement.',
      'Distance: {d} NM from the arrival, beyond the {max} NM of an alternate.',
      'Entfernung: {d} NM vom Zielflugplatz, über den {max} NM eines Ausweichflugplatzes.',
      'Distancia: {d} NM de la llegada, más allá de los {max} NM de un alternativo.'
    ],
    distNear: ['Distance : {d} NM de l’arrivée, en deçà de {min} NM (même météo probable).',
      'Distance: {d} NM from the arrival, under {min} NM (likely the same weather).',
      'Entfernung: {d} NM vom Zielflugplatz, unter {min} NM (wahrscheinlich dasselbe Wetter).',
      'Distancia: {d} NM de la llegada, por debajo de {min} NM (probablemente el mismo tiempo).'
    ],
    aidsNoBase: ['Moyens : non vérifiés — la base ne tient pas les procédures de ce terrain.',
      'Aids: not checked — the base does not hold this aerodrome’s procedures.',
      'Navigationshilfen: nicht geprüft — die Datenbank hat die Verfahren dieses Flugplatzes nicht.',
      'Medios: no comprobados — la base no tiene los procedimientos de este aeródromo.'
    ],
    wxCat: ['Météo (indicateur) : {c} au pire entre {a} et {b}, d’après le TAF (TEMPO et PROB compris).',
      'Weather (indicator): {c} at worst between {a} and {b}, from the TAF (TEMPO and PROB included).',
      'Wetter (Indikator): schlimmstenfalls {c} zwischen {a} und {b}, laut TAF (TEMPO und PROB eingeschlossen).',
      'Meteorología (indicador): {c} en el peor caso entre {a} y {b}, según el TAF (TEMPO y PROB incluidos).'
    ],
    wxNoTime: ['Météo : non vérifiée — la date du vol ou sa durée manque (l’heure d’arrivée au dégagement est inconnue).',
      'Weather: not checked — the flight’s date or duration is missing (the time of arrival at the alternate is unknown).',
      'Wetter: nicht geprüft — Datum oder Dauer des Flugs fehlt (Ankunftszeit am Ausweichflugplatz unbekannt).',
      'Meteorología: no comprobada — falta la fecha o la duración del vuelo (hora de llegada al alternativo desconocida).'
    ],
    wxNotRead: ['Météo : non vérifiée — la météo des terrains n’est pas encore lue.',
      'Weather: not checked — the aerodromes’ weather is not read yet.',
      'Wetter: nicht geprüft — das Flugplatzwetter ist noch nicht gelesen.',
      'Meteorología: no comprobada — la meteorología de los aeródromos aún no se ha leído.'
    ],
    // SOG-0527 (2) : la page lit d'elle-même ce qui manque ; pendant la lecture, et quand elle échoue (sa cause)
    wxReading: ['Météo : lecture de la météo des terrains…', 'Weather: reading the aerodromes’ weather…',
      'Wetter: Flugplatzwetter wird gelesen…', 'Meteorología: leyendo la meteorología de los aeródromos…'
    ],
    wxUnreachable: ['source météo injoignable', 'weather source unreachable', 'Wetterquelle nicht erreichbar',
      'fuente meteorológica inaccesible'
    ],
    wxFailed: ['Météo : non vérifiée — lecture impossible ({why})', 'Weather: not checked — could not be read ({why})',
      'Wetter: nicht geprüft — konnte nicht gelesen werden ({why})', 'Meteorología: no comprobada — no se pudo leer ({why})'
    ],
    wxFailedPlain: ['Météo : non vérifiée — lecture impossible.', 'Weather: not checked — could not be read.',
      'Wetter: nicht geprüft — konnte nicht gelesen werden.', 'Meteorología: no comprobada — no se pudo leer.'
    ],
    wxNoTaf: ['Météo : non vérifiée — aucun TAF lu pour ce terrain.', 'Weather: not checked — no TAF read for this aerodrome.',
      'Wetter: nicht geprüft — kein TAF für diesen Flugplatz gelesen.',
      'Meteorología: no comprobada — ningún TAF leído para este aeródromo.'
    ],
    wxNoKey: ['Météo : non vérifiée — TAF indisponible sur cet appareil (ni lanceur ni clé météo).',
      'Weather: not checked — TAF unavailable on this device (no launcher nor weather key).',
      'Wetter: nicht geprüft — TAF auf diesem Gerät nicht verfügbar (weder Starter noch Wetterschlüssel).',
      'Meteorología: no comprobada — TAF no disponible en este dispositivo (ni lanzador ni clave meteorológica).'
    ],
    wxOutside: ['Météo : non vérifiée — l’arrivée au dégagement ({at}) sort de la validité du TAF.',
      'Weather: not checked — the arrival at the alternate ({at}) is outside the TAF’s validity.',
      'Wetter: nicht geprüft — die Ankunft am Ausweichflugplatz ({at}) liegt außerhalb der Gültigkeit des TAF.',
      'Meteorología: no comprobada — la llegada al alternativo ({at}) queda fuera de la validez del TAF.'
    ],
    wxNoCat: ['Météo : non vérifiée — le TAF ne donne ni plafond ni visibilité entre {a} et {b}.',
      'Weather: not checked — the TAF gives neither ceiling nor visibility between {a} and {b}.',
      'Wetter: nicht geprüft — das TAF nennt weder Wolkenuntergrenze noch Sicht zwischen {a} und {b}.',
      'Meteorología: no comprobada — el TAF no da techo ni visibilidad entre {a} y {b}.'
    ]
  },
  // SOG-0398 lot 2 : « Proposer un dégagement »
  altnPropose: ['Proposer un dégagement', 'Suggest an alternate', 'Ausweichflugplatz vorschlagen', 'Proponer un alternativo'],
  // SOG-0566 (l'ergonome) : la proposition d'un vol qui a changé depuis — dite, avec « Recalculer » (rRecompute), comme les routes
  altnPropOld: ['Périmé (calculé à {t})', 'Stale (computed at {t})', 'Veraltet (berechnet um {t})', 'Caducado (calculado a las {t})'],
  // SOG-0858 (2)+(b) (l'ergonome, 09/12) : un avion sans longueur de piste mini — les dégagements proposés quand même, la cause et le geste
  // en tête, dans l'écran (l'état dure) ; français seul, dette de traduction
  altnNoLen: ['Longueur de piste minimale absente de la fiche {type} : dégagements proposés sans vérifier la piste.',
    'Minimum runway length missing from the {type} sheet: alternates suggested without checking the runway.',
    'Mindestpistenlänge fehlt im Datenblatt {type}: Ausweichflugplätze ohne Pistenprüfung vorgeschlagen.',
    'Longitud mínima de pista ausente de la ficha {type}: alternativos propuestos sin comprobar la pista.'
  ],
  altnFillSheet: ['Compléter la fiche', 'Complete the sheet', 'Datenblatt ergänzen', 'Completar la ficha'],
  altnPropBusy: ['Recherche des terrains de dégagement…', 'Looking for alternates…', 'Suche nach Ausweichflugplätzen…',
    'Buscando aeródromos alternativos…'
  ],
  altnPropMsg: {
    noArr: ['Pas de proposition : la position de l’arrivée est inconnue.', 'No suggestion: the arrival’s position is unknown.',
      'Kein Vorschlag: die Position des Zielflugplatzes ist unbekannt.', 'Sin propuesta: la posición de la llegada es desconocida.'
    ],
    // SOG-0494 : seule une piste trop courte (ou sans le bon revêtement) écarte encore un terrain
    none: ['Aucun terrain entre 30 et 300 NM de l’arrivée n’a de piste assez longue.',
      'No aerodrome between 30 and 300 NM from the arrival has a long enough runway.',
      'Kein Flugplatz zwischen 30 und 300 NM vom Ziel hat eine ausreichend lange Piste.',
      'Ningún aeródromo entre 30 y 300 NM de la llegada tiene una pista lo bastante larga.'
    ]
  },
  // SOG-0559 (l'ergonome) : tous les dégagements proposés non jugés faute de date de vol — la cause une fois, au-dessus de la liste
  altnPropNoTime: ['Sans date de vol, la météo des dégagements n’est pas jugée.',
    'Without a flight date, the weather of the alternates is not judged.',
    'Ohne Flugdatum wird das Wetter der Ausweichflugplätze nicht beurteilt.',
    'Sin fecha de vuelo, la meteorología de los alternativos no se evalúa.'
  ],
  // SOG-0690 (b) point 4 (l'ergonome, 28/11) : les meilleurs d'abord ; français seul (SOG-0680)
  altnPropHead: ['Les plus proches de {arr}, les meilleurs d’abord', 'Closest to {arr} (runway and aids checked first)',
    'Am nächsten zu {arr} (geprüfte Piste und Navigationshilfen zuerst)',
    'Los más cercanos a {arr} (pista y medios comprobados primero)'
  ],
  altnPropWhy: {
    'rwy-unread': ['piste non vérifiée', 'runway not checked', 'Piste nicht geprüft', 'pista no comprobada'], // SOG-0494
    'aids-unread': ['moyens non vérifiés', 'aids not checked', 'Navigationshilfen nicht geprüft', 'medios no comprobados'],
    'aids-visual': ['à vue seulement', 'visual only', 'nur Sichtanflug', 'solo visual'],
    'wx-ifr': ['météo IFR', 'IFR weather', 'IFR-Wetter', 'meteorología IFR'],
    'wx-lifr': ['météo LIFR', 'LIFR weather', 'LIFR-Wetter', 'meteorología LIFR'],
    'wx-unread': ['météo non lue', 'weather not read', 'Wetter nicht gelesen', 'meteorología no leída']
  },
  altnPropMore: ['{n} autre(s) sur la Carte.', '{n} more on the Map.', '{n} weitere auf der Karte.', '{n} más en el mapa.'],
  // SOG-0702 (l'ergonome) : une phrase, ses mots du signe en suivent une seconde ; SOG-0690 (b) : « Proposé » disparaît (français seul)
  altnProposed: ['Désigné sur la Carte : {icao}.', 'Suggested: {icao}.', 'Vorgeschlagen: {icao}.', 'Propuesto: {icao}.'],
  altnTake: ['Prendre', 'Take', 'Übernehmen', 'Tomar'],
  altnWxNote: ['La météo est un indicateur (catégories VFR, MVFR, IFR, LIFR de la FAA), jamais une conformité aux minima du terrain.',
    'The weather is an indicator (the FAA’s VFR, MVFR, IFR, LIFR categories), never compliance with the aerodrome’s minima.',
    'Das Wetter ist ein Indikator (FAA-Kategorien VFR, MVFR, IFR, LIFR), nie die Einhaltung der Minima des Flugplatzes.',
    'La meteorología es un indicador (categorías VFR, MVFR, IFR, LIFR de la FAA), nunca la conformidad con los mínimos del aeródromo.'
  ],
  fplJoined: ['Deux indicatifs pour le même tracé ({v}) : le premier est écrit.',
    'Two designators for the same track ({v}): the first is written.',
    'Zwei Bezeichner für dieselbe Strecke ({v}): der erste wird geschrieben.',
    'Dos designadores para el mismo trazado ({v}): se escribe el primero.'
  ],
  fplLevelTens: ['Niveau {a} écrit {b} : un niveau de croisière va de dix en dix.',
    'Level {a} written {b}: a cruise level goes in steps of ten.',
    'Flugfläche {a} als {b} geschrieben: eine Reiseflugfläche geht in Zehnerschritten.',
    'Nivel {a} escrito {b}: un nivel de crucero va de diez en diez.'
  ],
  fplRegNeutral: ['Immatriculation neutre ({r}) : la fiche de l’aéronef n’en donne pas.',
    'Neutral registration ({r}): the aircraft sheet gives none.',
    'Neutrales Kennzeichen ({r}): das Luftfahrzeugblatt nennt keines.',
    'Matrícula neutra ({r}): la ficha de la aeronave no da ninguna.'
  ],
  fplCopiedHf: ['Plan de vol copié. Attention : traversée océanique, radio HF exigée — l’équipement supposé ne la porte pas.',
    'Flight plan copied. Caution: oceanic crossing, HF radio required — the assumed equipment does not carry it.',
    'Flugplan kopiert. Achtung: Ozeanüberquerung, HF-Funk vorgeschrieben — die angenommene Ausrüstung hat ihn nicht.',
    'Plan de vuelo copiado. Atención: travesía oceánica, radio HF obligatoria; el equipo supuesto no la lleva.'
  ],
  fplNoHf: ['Route océanique : la radio HF y est exigée, et l’équipement supposé ne la porte pas — Eurocontrol refusera sans elle.',
    'Oceanic route: HF radio is required there, and the assumed equipment does not carry it — Eurocontrol will refuse without it.',
    'Ozeanische Route: dort ist HF-Funk vorgeschrieben, und die angenommene Ausrüstung hat ihn nicht — Eurocontrol lehnt ohne ihn ab.',
    'Ruta oceánica: la radio HF es obligatoria y el equipo supuesto no la lleva; Eurocontrol rechazará sin ella.'
  ],
  fplWake: ['Catégorie de turbulence de sillage inconnue du catalogue : « M » supposée.',
    'Wake turbulence category unknown to the catalogue: « M » assumed.',
    'Wirbelschleppenkategorie im Katalog unbekannt: „M“ angenommen.',
    'Categoría de estela turbulenta desconocida en el catálogo: «M» supuesta.'
  ],
  fplCopied: ['Plan de vol copié : collez-le dans la validation d’Eurocontrol.',
    'Flight plan copied: paste it into Eurocontrol’s validation.',
    'Flugplan kopiert: fügen Sie ihn in die Validierung von Eurocontrol ein.',
    'Plan de vuelo copiado: péguelo en la validación de Eurocontrol.'
  ],
  rFreeRecalc: ['Recalculer à FL{fl}', 'Recompute at FL{fl}', 'Neu berechnen auf FL{fl}', 'Recalcular a FL{fl}'],
  rFreeNow: ['Départ pris à {t} (maintenant).', 'Departure taken at {t} (now).', 'Abflug angenommen um {t} (jetzt).',
    'Salida tomada a las {t} (ahora).'
  ],
  // le FL gris de la ligne de route, quand c'est le niveau par défaut du moteur (jamais pris pour celui du vol)
  rFlDefault: ['FL{fl} par défaut', 'FL{fl} by default', 'FL{fl} (Standard)', 'FL{fl} por defecto'],
  // SOG-0517 : les passages que « Calculer A → B » doit passer : ceux que le pilote a tapés et ceux de la mission
  rViaImposed: ['Passages imposés au calcul : {list} — effacez-les du champ Route pour laisser le calcul libre.',
    'Passages imposed on the computation: {list} — erase them from the Route field to leave the computation free.',
    'Dem Rechner vorgegebene Durchgänge: {list} — löschen Sie sie aus dem Feld Route, um die Berechnung frei zu lassen.',
    'Pasos impuestos al cálculo: {list} — bórrelos del campo Ruta para dejar el cálculo libre.'
  ],
  // SOG-0517 : le vol sans niveau prend celui du calcul
  rLevelSet: ['Niveau du vol fixé à FL{fl}, celui du calcul de la route : le devis et le plan de vol le portent.',
    'Flight level set to FL{fl}, the one of the route computation: the quote and the flight plan carry it.',
    'Flughöhe auf FL{fl} gesetzt, die der Routenberechnung: Angebot und Flugplan übernehmen sie.',
    'Nivel del vuelo fijado en FL{fl}, el del cálculo de la ruta: el presupuesto y el plan de vuelo lo llevan.'
  ],
  rClose: ['Fermer les propositions', 'Close the proposals', 'Vorschläge schließen', 'Cerrar las propuestas'],
  // SOG-0545 : le pendant de « Fermer les propositions », sur la ligne « Itinéraire choisi » (la même liste, sans recalcul)
  rReview: ['Revoir les propositions', 'Review the proposals', 'Vorschläge erneut ansehen', 'Volver a ver las propuestas'],
  // SOG-0545 (l'ergonome) : sur la ligne d'un niveau d'« Auto » dont l'arrivée (ou le départ) se fait par un raccord direct
  rDirect: ['raccord direct', 'direct connector', 'Direktanschluss', 'enlace directo'],
  // SOG-0296 : deux demandes — la route de tête tout de suite, les variantes ensuite ; le cache du poste dit
  rMoreBusy: ['Variantes en recherche…', 'Searching for variants…', 'Varianten werden gesucht…', 'Buscando variantes…'],
  rMoreNone: ['Pas d’autre variante trouvée.', 'No other variant found.', 'Keine andere Variante gefunden.',
    'No se encontró otra variante.'
  ],
  rMoreFail: ['Variantes non trouvées : la route de tête reste.', 'Variants not found: the head route stays.',
    'Varianten nicht gefunden: die Hauptroute bleibt.', 'Variantes no encontradas: la ruta principal se queda.'
  ],
  rMoreStop: ['Recherche des variantes arrêtée : la route de tête reste.', 'Search for variants stopped: the head route stays.',
    'Variantensuche abgebrochen: die Hauptroute bleibt.', 'Búsqueda de variantes detenida: la ruta principal se queda.'
  ],
  rMoreCache: ['Variantes du cache, calculées à {t}', 'Variants from the cache, computed at {t}',
    'Varianten aus dem Cache, berechnet um {t}',
    'Variantes de la caché, calculadas a las {t}'
  ],
  rCache: ['Du cache, calculé à {t}', 'From the cache, computed at {t}', 'Aus dem Cache, berechnet um {t}',
    'De la caché, calculado a las {t}'
  ],
  rProposals: ['Propositions non validées', 'Unvalidated proposals', 'Nicht bestätigte Vorschläge', 'Propuestas no validadas'],
  // SOG-0161 (restes) : une réponse sans route calculée le dit en titre ; une proposition se prend comme telle
  rNoRoute: ['Pas de route calculée', 'No route computed', 'Keine Route berechnet', 'Ninguna ruta calculada'],
  rTakeProposal: ['Prendre cette proposition', 'Take this proposal', 'Diesen Vorschlag übernehmen', 'Tomar esta propuesta'],
  rProposal: ['Proposition {n}', 'Proposal {n}', 'Vorschlag {n}', 'Propuesta {n}'],
  rTakenProposal: ['Proposition non validée prise : à vérifier — {share}.', 'Unvalidated proposal taken: to be checked — {share}.',
    'Nicht bestätigter Vorschlag übernommen: zu prüfen — {share}.', 'Propuesta no validada tomada: a verificar — {share}.'
  ],
  // un itinéraire dont le contrôle est incomplet faute de données (SOG-0081, RouteSim du 9 nov. 17 h 05) : jamais présenté comme contrôlé
  // SOG-0263 : un itinéraire qui emprunte les routes NAT du jour le dit, et dit si elles sont périmées
  rNat: ['via NAT {t}', 'via NAT {t}', 'über NAT {t}', 'vía NAT {t}'],
  rNatStale: ['périmée : routes NAT du {d}', 'stale: NAT tracks of {d}', 'veraltet: NAT-Tracks vom {d}', 'caducada: rutas NAT del {d}'],
  rIncomplete: ['contrôle incomplet', 'incomplete check', 'unvollständige Prüfung', 'control incompleto'],
  rIncompleteWhy: ['Contrôle incomplet faute de données : ce qui n’a pas pu être vérifié n’est pas un écart, ni une route validée.',
    'Incomplete check for missing data: what could not be checked is neither a deviation nor a validated route.',
    'Unvollständige Prüfung mangels Daten: Was nicht geprüft werden konnte, ist weder eine Abweichung noch eine bestätigte Route.',
    'Control incompleto por falta de datos: lo que no pudo comprobarse no es una desviación ni una ruta validada.'
  ],
  rTakenIncomplete: ['Itinéraire pris — son contrôle est incomplet faute de données : à vérifier.',
    'Route taken — its check is incomplete for missing data: to be verified.',
    'Route übernommen — ihre Prüfung ist mangels Daten unvollständig: zu prüfen.',
    'Itinerario tomado: su control está incompleto por falta de datos, a comprobar.'
  ],
  rCheckOk: ['Contrôle : aucun écart détecté (précontrôle de simulation)', 'Check: no deviation found (simulation pre-check)',
    'Prüfung: keine Abweichung gefunden (Simulations-Vorprüfung)', 'Comprobación: ninguna desviación (precontrol de simulación)'
  ],
  rCheckN: ['{n} écart(s) aux règles', '{n} rule deviation(s)', '{n} Regelabweichung(en)', '{n} desviación(es) de las reglas'],
  rautoHint: ['Inscrire les voies aériennes entre les points au niveau prévu',
    'Write the airways between the points at the planned level',
    'Luftstraßen zwischen den Punkten auf der geplanten Flugfläche eintragen',
    'Inscribir las aerovías entre los puntos al nivel previsto'
  ],
  autoOne: ['1 voie inscrite, {d}', '1 airway written, {d}', '1 Luftstraße eingetragen, {d}', '1 aerovía inscrita, {d}'],
  autoMany: ['{n} voies inscrites, {d}', '{n} airways written, {d}', '{n} Luftstraßen eingetragen, {d}', '{n} aerovías inscritas, {d}'],
  autoNone: ['Aucune voie utile entre {a} et {b} ({why}){more}', 'No useful airway between {a} and {b} ({why}){more}',
    'Keine nutzbare Luftstraße zwischen {a} und {b} ({why}){more}', 'Ninguna aerovía útil entre {a} y {b} ({why}){more}'
  ],
  // la raison d'un tronçon resté direct (§ 10.31 : « route non trouvée » est un fait que le pilote lit, jamais un silence)
  autoWhyNone: ['pas de voie près de {a}', 'no airway near {a}', 'keine Luftstraße nahe {a}', 'ninguna aerovía cerca de {a}'],
  autoWhyFar: ['trop loin des voies', 'too far from the airways', 'zu weit von den Luftstraßen', 'demasiado lejos de las aerovías'],
  autoWhyDetour: ['détour de plus de {p} %', 'detour of more than {p} %', 'Umweg von mehr als {p} %', 'desvío de más del {p} %'],
  // une voie relie bien les deux points mais n'est pas ouverte au niveau du tronçon (§ 10.31 : la plage ouverte, le pilote décide)
  autoWhyClosed: ['{w} relie {a} à {b}, fermée au {lvl} (ouverte de {lo} au {hi}) : tronçon direct',
    '{w} joins {a} to {b}, closed at {lvl} (open from {lo} to {hi}): direct leg',
    '{w} verbindet {a} mit {b}, gesperrt auf {lvl} (offen von {lo} bis {hi}): direkter Abschnitt',
    '{w} une {a} con {b}, cerrada a {lvl} (abierta de {lo} a {hi}): tramo directo'
  ],
  autoWhyLoop: ['la route repasserait par un point', 'the route would pass a point twice',
    'die Route würde einen Punkt zweimal überfliegen',
    'la ruta pasaría dos veces por un punto'
  ],
  // « A VOIE B » où la voie ne relie pas A à B dans le couloir du tronçon (§ 10.31) : le tronçon reste direct
  awyBad: ['Voie {w} : non reliée dans la base, tronçon tracé en direct', 'Airway {w}: not joined in the base, leg drawn direct',
    'Luftstraße {w}: in der Basis nicht verbunden, Abschnitt direkt gezeichnet',
    'Aerovía {w}: no unida en la base, tramo trazado en directo'
  ],
  // la SID choisie rejoint la route tapée par un direct depuis sa sortie (§ 10.31)
  procExitDct: ['{sid} sort à {exit} : {exit} DCT {next}', '{sid} exits at {exit}: {exit} DCT {next}',
    '{sid} endet bei {exit}: {exit} DCT {next}',
    '{sid} sale por {exit}: {exit} DCT {next}'
  ],
  autoNoLeg: ['Aucun tronçon sans voie à compléter.', 'No leg without an airway to fill in.',
    'Kein Abschnitt ohne Luftstraße zu ergänzen.',
    'Ningún tramo sin aerovía por completar.'
  ],
  autoNoBase: ['Base aéronautique indisponible : voies non lues.', 'Aeronautical base unavailable: airways not read.',
    'Luftfahrtdatenbank nicht verfügbar: Luftstraßen nicht gelesen.', 'Base aeronáutica no disponible: aerovías sin leer.'
  ],
  autoNoLevel: ['Pas de niveau prévu : voies cherchées à {l}.', 'No planned level: airways looked up at {l}.',
    'Keine geplante Flugfläche: Luftstraßen auf {l} gesucht.', 'Sin nivel previsto: aerovías buscadas a {l}.'
  ],
  ptsN: ['Points ({n})', 'Points ({n})', 'Punkte ({n})', 'Puntos ({n})'],
  // une procédure choisie dans la liste des points : une ligne de groupe, ses repères dépliés au toucher (§ 10.31)
  ptsGroupN: ['{n} points', '{n} points', '{n} Punkte', '{n} puntos'],
  ptsGroup1: ['1 point', '1 point', '1 Punkt', '1 punto'],
};
