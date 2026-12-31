// V3 frame/lib (propriétaire : frame) — « Travaux du lanceur » (SOG-0916, l'ergonome, 11 déc. 2026) : ce que le lanceur fait, lu du contrat de BUGS (GET /__setup/regen/list), dit en phrases de pilote. Calcul PUR (aucune page,
// aucun réseau) : `accept(body)` revalide la liste (une entrée non fiable : des codes d'une liste fermée, des nombres bornés, des identifiants courts ; le reste est jeté), `view(list, o)` en fait des lignes de TEXTE
// (jamais de balise : l'écran échappe toujours, esc()), `cutSay(view, o)` dit à la page dont le travail a été coupé qui l'a coupé et pourquoi.
// Script classique (window.FrameJobsView), chargé avant app.js. `o` = { t (la traduction du cadre : t([fr, en, de, es], {jetons})), lang (fr, en, de, es : sinon celle de `t`), me (le trigramme de cet appareil) }.
// Les mots d'un travail (le jeu, le verbe) sont ceux de frame/lib/busy.js (SETS, VERBS : le cas A512 compare le français), dits dans les quatre langues ici ; busy.js reste en français seul (dette SOG-0680).
// La forme d'une ligne : 1) quoi et durée « Base · Mettre à jour (fr) — 2 min » ; 2) qui · pourquoi « Vous (ABC), Carburant · pour le niveau Auto » ; 3) SEULEMENT pour une anomalie (`warn` : arrêt demandé, sans
// réponse, en orange) ou une explication (`note` : « ne se coupe pas… », « Mis de côté… », en gris).
(function() {
  'use strict';
  const row = (...r) => Object.freeze(r);
  const SETS = {
    aircraft: row('Aéronefs', 'Aircraft', 'Luftfahrzeuge', 'Aeronaves'),
    airline: row('Compagnie', 'Airline', 'Gesellschaft', 'Compañía'),
    base: row('Base', 'Base', 'Basis', 'Base'),
    dfsproc: row('Procédures DFS', 'DFS procedures', 'DFS-Verfahren', 'Procedimientos DFS'),
    ground: row('Plan de sol', 'Ground plan', 'Bodenplan', 'Plano de tierra'),
    pdf: row('PDF', 'PDF', 'PDF', 'PDF'),
    pelican: row('Pelican', 'Pelican', 'Pelican', 'Pelican'),
    proc: row('Procédures', 'Procedures', 'Verfahren', 'Procedimientos'),
    recette: row('Recette', 'Acceptance', 'Abnahme', 'Aceptación'),
    roadmap: row('Feuille de route', 'Roadmap', 'Fahrplan', 'Hoja de ruta'),
    route: row('Route (RAD, FRA)', 'Route (RAD, FRA)', 'Route (RAD, FRA)', 'Ruta (RAD, FRA)'),
    signalement: row('Signalements', 'Reports', 'Meldungen', 'Notificaciones'),
    state: row('État du poste', 'Workstation state', 'Zustand des Rechners', 'Estado del equipo'),
    stats: row('Statistiques', 'Statistics', 'Statistiken', 'Estadísticas'),
    vfr: row('Cartes VFR', 'VFR charts', 'VFR-Karten', 'Cartas VFR'),
    weather: row('Météo', 'Weather', 'Wetter', 'Meteorología'),
    xplane: row('X-Plane', 'X-Plane', 'X-Plane', 'X-Plane')
  };
  const IMPORT = row('Importer', 'Import', 'Importieren', 'Importar'),
    STATE = row('Relever l’état', 'Read the state', 'Zustand lesen', 'Leer el estado');
  const VERBS = {
    build: row('Construire', 'Build', 'Erstellen', 'Construir'),
    'charts-build': row('Lire', 'Read', 'Lesen', 'Leer'),
    compute: row('Calculer la route', 'Compute the route', 'Route berechnen', 'Calcular la ruta'),
    coverage: row('Relever la couverture', 'Read the coverage', 'Abdeckung lesen', 'Leer la cobertura'),
    cycle: row('Relever le cycle', 'Read the cycle', 'Zyklus lesen', 'Leer el ciclo'),
    'ead-fetch': row('Télécharger (EAD)', 'Download (EAD)', 'Herunterladen (EAD)', 'Descargar (EAD)'),
    'eaip-fetch': row('Télécharger (eAIP)', 'Download (eAIP)', 'Herunterladen (eAIP)', 'Descargar (eAIP)'),
    fetch: row('Télécharger', 'Download', 'Herunterladen', 'Descargar'),
    'fra-points': row('Lire les points FRA', 'Read the FRA points', 'FRA-Punkte lesen', 'Leer los puntos FRA'),
    'import-rad': IMPORT,
    import: IMPORT,
    levels: row('Lire les niveaux', 'Read the levels', 'Ebenen lesen', 'Leer los niveles'),
    lnm: row('Lire Little Navmap', 'Read Little Navmap', 'Little Navmap lesen', 'Leer Little Navmap'),
    migrate: row('Migrer', 'Migrate', 'Migrieren', 'Migrar'),
    'move-sources': row('Déplacer les sources', 'Move the sources', 'Quellen verschieben', 'Mover las fuentes'),
    pickup: row('Prendre le fichier', 'Take the file', 'Datei übernehmen', 'Tomar el archivo'),
    priorities: row('Écrire les priorités', 'Write the priorities', 'Prioritäten schreiben', 'Escribir las prioridades'),
    publish: row('Publier', 'Publish', 'Veröffentlichen', 'Publicar'),
    purge: row('Purger', 'Purge', 'Bereinigen', 'Purgar'),
    'rad-take': row('Télécharger le RAD', 'Download the RAD', 'RAD herunterladen', 'Descargar el RAD'),
    regions: row('Lire les régions', 'Read the regions', 'Regionen lesen', 'Leer las regiones'),
    registry: row('Lire le registre', 'Read the registry', 'Register lesen', 'Leer el registro'),
    scan: row('Parcourir', 'Scan', 'Durchsuchen', 'Examinar'),
    state: STATE,
    status: STATE,
    'ukpkg-fetch': row('Télécharger (Royaume-Uni)', 'Download (United Kingdom)', 'Herunterladen (Vereinigtes Königreich)',
      'Descargar (Reino Unido)'),
    update: row('Mettre à jour', 'Update', 'Aktualisieren', 'Actualizar'),
    world: row('Prévision mondiale', 'World forecast', 'Weltvorhersage', 'Pronóstico mundial')
  };
  const T = {
    title: row('Travaux du lanceur', 'Launcher jobs', 'Starter-Aufgaben', 'Trabajos del lanzador'),
    none: row('Lanceur : aucun travail en cours', 'Launcher: no job running', 'Starter: keine Aufgabe läuft',
      'Lanzador: ningún trabajo en curso'),
    nRun: row('{n} en cours', '{n} running', '{n} laufen', '{n} en curso'),
    nWait: row('{n} en attente', '{n} waiting', '{n} wartend', '{n} en espera'),
    all: row('Tout annuler', 'Cancel all', 'Alle abbrechen', 'Cancelar todo'),
    cancelOne: row('Annuler : {name}', 'Cancel: {name}', 'Abbrechen: {name}', 'Cancelar: {name}'),
    cancelAsked: row('Arrêt déjà demandé : {name}', 'Stop already requested: {name}', 'Stopp bereits angefordert: {name}',
      'Parada ya solicitada: {name}'),
    askOne: row('Annuler ce travail ?', 'Cancel this job?', 'Diese Aufgabe abbrechen?', '¿Cancelar este trabajo?'),
    askAll: row('Annuler {n} travaux ?', 'Cancel {n} jobs?', '{n} Aufgaben abbrechen?', '¿Cancelar {n} trabajos?'),
    okOne: row('Annuler le travail', 'Cancel the job', 'Aufgabe abbrechen', 'Cancelar el trabajo'),
    keep: row('Laisser tourner', 'Let it run', 'Weiterlaufen lassen', 'Dejar que siga'),
    rest: row('Reste : {list}.', 'Stays: {list}.', 'Bleibt: {list}.', 'Sigue: {list}.'),
    failed: row('Le lanceur n’a pas répondu.', 'The launcher did not answer.', 'Der Starter hat nicht geantwortet.',
      'El lanzador no ha respondido.'),
    gone: row('Ce travail est déjà fini.', 'This job is already over.', 'Diese Aufgabe ist schon beendet.',
      'Este trabajo ya ha terminado.'),
    // les mots de la ligne
    dur: row('{d}', '{d}', '{d}', '{d}'),
    waiting: row('en attente, {d}', 'waiting, {d}', 'wartet, {d}', 'en espera, {d}'),
    you: row('Vous ({a})', 'You ({a})', 'Sie ({a})', 'Usted ({a})'),
    other: row('{a}', '{a}', '{a}', '{a}'),
    paired: row('{who}, depuis un autre appareil', '{who}, from another device', '{who}, von einem anderen Gerät',
      '{who}, desde otro dispositivo'),
    pairedNone: row('depuis un autre appareil', 'from another device', 'von einem anderen Gerät', 'desde otro dispositivo'),
    at: row('à {level}', 'at {level}', 'bei {level}', 'a {level}'),
    // la liste des niveaux ne s'écrit pas dans le titre (l'ergonome, 11 déc. 2026) : « Route · Chercher le niveau »
    among: row('Chercher le niveau', 'Find the level', 'Ebene suchen', 'Buscar el nivel'),
    // la fin d'une liste de zones trop longue pour la ligne : « France, Royaume-Uni et 3 autres » (toujours deux restants au moins : un seul reste se dit par son nom)
    more: row('et {n} autres', 'and {n} more', 'und {n} weitere', 'y {n} más'),
    overDay: row('plus de 24 h', 'more than 24 h', 'mehr als 24 h', 'más de 24 h'),
    // le lanceur ne donne pas la liste (plus ancien que la liste, ou 404) : jamais « aucun travail en cours », et la carte ne s'ouvre pas
    noList: row('Travaux du lanceur : liste non disponible avec ce lanceur.', 'Launcher jobs: list not available with this launcher.',
      'Starter-Aufgaben: Liste mit diesem Starter nicht verfügbar.', 'Trabajos del lanzador: lista no disponible con este lanzador.'),
    syncName: row('Synchronisation', 'Synchronisation', 'Synchronisierung', 'Sincronización'),
    aeroName: row('Données aéronautiques', 'Aeronautical data', 'Aeronautische Daten', 'Datos aeronáuticos'),
    acName: row('Types d’aéronefs', 'Aircraft types', 'Flugzeugtypen', 'Tipos de aeronave'),
    acQueued: row('{n} codes en attente', '{n} codes waiting', '{n} Kürzel warten', '{n} códigos en espera'),
    acQueued1: row('1 code en attente', '1 code waiting', '1 Kürzel wartet', '1 código en espera'),
    syncWait: row('en attente de la synchronisation en cours, partira ensuite',
      'waiting for the synchronisation in progress, will go next',
      'wartet auf die laufende Synchronisierung, startet danach', 'a la espera de la sincronización en curso, saldrá después'),
    aside: row('Mis de côté : il repartira dès que la place est libre.', 'Set aside: it will restart as soon as the place is free.',
      'Zurückgestellt: er startet neu, sobald der Platz frei ist.', 'Aparcado: volverá a arrancar en cuanto el puesto esté libre.'),
    asked: row('Arrêt demandé.', 'Stop requested.', 'Stopp angefordert.', 'Parada solicitada.'),
    silent: row('Sans réponse depuis {d}.', 'No answer for {d}.', 'Keine Antwort seit {d}.', 'Sin respuesta desde hace {d}.'),
    // 15 déc. 2026 (maquette de la pastille, BON de l'ergonome) : le compte d'un travail, sa sorte et son rang. Les deux formes de la lecture des cartes : la ligne (« Cartes VAC — 120 sur 420 · étape 2 sur 3 ») et la forme courte de la pastille
    // (« Cartes VAC · 120 sur 420 (2 sur 3) ») ; une clé chacune, trois jetons (la sorte, le compte, le rang), le mot « étape ».
    cnt: row('{done} sur {total}', '{done} of {total}', '{done} von {total}', '{done} de {total}'),
    cntUnit: row('{done} {unit} sur {total}', '{done} of {total} {unit}', '{done} von {total} {unit}', '{done} {unit} de {total}'),
    chartsLine: row('{kind} — {done} sur {total} · étape {r} sur {n}', '{kind} — {done} of {total} · step {r} of {n}',
      '{kind} — {done} von {total} · Schritt {r} von {n}',
      '{kind} — {done} de {total} · paso {r} de {n}'),
    chartsPill: row('{kind} · {done} sur {total} ({r} sur {n})', '{kind} · {done} of {total} ({r} of {n})',
      '{kind} · {done} von {total} ({r} von {n})', '{kind} · {done} de {total} ({r} de {n})'),
    chartsPillAgain: row('{kind} · reprise — {done} sur {total} ({r} sur {n})', '{kind} · resumed — {done} of {total} ({r} of {n})',
      '{kind} · fortgesetzt — {done} von {total} ({r} von {n})',
      '{kind} · reanudada — {done} de {total} ({r} de {n})'),
    chartsName: row('Cartes', 'Charts', 'Karten', 'Cartas'),
    pillCount: row('{name} — {c}', '{name} — {c}', '{name} — {c}', '{name} — {c}'),
    pillAgain: row('{name} · reprise — {c}', '{name} · resumed — {c}', '{name} · fortgesetzt — {c}', '{name} · reanudado — {c}'),
    pillMore: row('{p} · + {n}', '{p} · + {n}', '{p} · + {n}', '{p} · + {n}'),
    pillFail: row('{name} a échoué — Détail', '{name} failed — Details', '{name} fehlgeschlagen — Details',
      '{name} ha fallado — Detalles'),
    failLine: row('{name} a échoué{why}', '{name} failed{why}', '{name} ist fehlgeschlagen{why}', '{name} ha fallado{why}'),
    stop: row('Arrêter', 'Stop', 'Anhalten', 'Detener'),
    endDone: row('{name} : terminé — {c}.', '{name}: finished — {c}.', '{name}: beendet — {c}.', '{name}: terminado — {c}.'),
    endRead: [row('{n} lue', '{n} read', '{n} gelesen', '{n} leída'), row('{n} lues', '{n} read', '{n} gelesen', '{n} leídas')],
    endFailed: window.JobCauseWords?.row(
      'internal'
    ), // la phrase d'avant, `internal`, composée du fragment : UNE copie, frame/lib/job_cause_words.js (chargé avant ce fichier)
    endUnread: [row('{n} non lue', '{n} unread', '{n} nicht gelesen', '{n} sin leer'), row('{n} non lues', '{n} unread',
      '{n} nicht gelesen', '{n} sin leer')],
    // les pages d'une carte que la lecture a laissées de côté (`result.unreadPages` de base/charts-build { kept: true }) :
    // dites en dernier, après « non lues »
    endUnreadPages: [row('{n} page non lue', '{n} page unread', '{n} Seite nicht gelesen', '{n} página sin leer'), row(
      '{n} pages non lues',
      '{n} pages unread', '{n} Seiten nicht gelesen', '{n} páginas sin leer')],
    endCut: row('{name} : arrêté — {c}.', '{name}: stopped — {c}.', '{name}: angehalten — {c}.', '{name}: detenido — {c}.'),
    // un travail qui n'a rendu AUCUN compte (ni fait ni à faire) ne dit pas « — 0 » : un chiffre sans origine
    endDoneNone: row('{name} : terminé.', '{name}: finished.', '{name}: beendet.', '{name}: terminado.'),
    endCutNone: row('{name} : arrêté.', '{name}: stopped.', '{name}: angehalten.', '{name}: detenido.'),
    // les phrases du refus d'une coupure
    cannot: row('Ne se coupe pas : {why}.', 'Cannot be cut: {why}.', 'Lässt sich nicht abbrechen: {why}.',
      'No se puede cortar: {why}.'),
    // ce que la coupure d'une page dit à celle dont le travail a été coupé
    cutPilot: row('Annulé depuis les travaux du lanceur.', 'Cancelled from the launcher jobs.', 'Aus den Starter-Aufgaben abgebrochen.',
      'Cancelado desde los trabajos del lanzador.'),
    cutYield: row('Mis de côté : il repartira dès que la place est libre.', 'Set aside: it will restart as soon as the place is free.',
      'Zurückgestellt: er startet neu, sobald der Platz frei ist.', 'Aparcado: volverá a arrancar en cuanto el puesto esté libre.'),
    cutRelease: row('Place rendue par {a}.', 'Place given back by {a}.', 'Platz zurückgegeben von {a}.', 'Puesto devuelto por {a}.'),
    cutReleaseNone: row('Place rendue.', 'Place given back.', 'Platz zurückgegeben.', 'Puesto devuelto.'),
    cutGuard: row('Arrêté par le lanceur : sans réponse depuis {d}.', 'Stopped by the launcher: no answer for {d}.',
      'Vom Starter angehalten: keine Antwort seit {d}.', 'Detenido por el lanzador: sin respuesta desde hace {d}.'),
    cutGuardIgnored: row('Arrêté par le lanceur : l’arrêt demandé n’a pas été suivi.',
      'Stopped by the launcher: the stop request was not followed.',
      'Vom Starter angehalten: der angeforderte Stopp wurde nicht befolgt.',
      'Detenido por el lanzador: la parada solicitada no se siguió.'),
    cutGuardOrphan: row('Arrêté par le lanceur : la page qui l’avait demandé n’est plus là.',
      'Stopped by the launcher: the page that asked for it is gone.',
      'Vom Starter angehalten: die anfragende Seite ist nicht mehr da.',
      'Detenido por el lanzador: la página que lo pidió ya no está.')
  };
  // le nom de ce que le travail compte (`unit` de la vue du travail : liste fermée) : [un, plusieurs] ; une unité inconnue : le nombre seul
  const UNIT = {
    steps: [row('étape', 'step', 'Schritt', 'paso'), row('étapes', 'steps', 'Schritte', 'pasos')],
    aerodromes: [row('terrain', 'aerodrome', 'Flugplatz', 'aeródromo'), row('terrains', 'aerodromes', 'Flugplätze', 'aeródromos')],
    files: [row('fichier', 'file', 'Datei', 'archivo'), row('fichiers', 'files', 'Dateien', 'archivos')],
    types: [row('type', 'type', 'Typ', 'tipo'), row('types', 'types', 'Typen', 'tipos')],
    states: [row('état', 'state', 'Land', 'estado'), row('états', 'states', 'Länder', 'estados')],
    zones: [row('zone', 'zone', 'Zone', 'zona'), row('zones', 'zones', 'Zonen', 'zonas')],
    cycles: [row('cycle', 'cycle', 'Zyklus', 'ciclo'), row('cycles', 'cycles', 'Zyklen', 'ciclos')],
    sheets: [row('fiche', 'sheet', 'Blatt', 'ficha'), row('fiches', 'sheets', 'Blätter', 'fichas')],
    charts: [row('carte', 'chart', 'Karte', 'carta'), row('cartes', 'charts', 'Karten', 'cartas')]
  };
  // l'étape de la lecture des cartes (`step_code` de la vue du travail, liste fermée de BUGS jobs_view.STEP) : le NOM de ce qui est lu (« Lire » est déjà dans « Cartes · Lire ») ; le texte `step` reçu ne s'affiche
  // jamais (il est en français) : un code absent (lanceur plus ancien) ou hors liste ne dit aucun mot, la progression reste
  const STEP = {
    package: row('Paquet de l’eAIP', 'eAIP package', 'eAIP-Paket', 'Paquete del eAIP'),
    pages: row('Pages des cartes', 'Chart pages', 'Kartenseiten', 'Páginas de las cartas'),
    eaip: row('Cartes de l’eAIP', 'eAIP charts', 'eAIP-Karten', 'Cartas del eAIP'),
    vac: row('Cartes VAC', 'VAC charts', 'VAC-Karten', 'Cartas VAC'),
    procedures: row('Cartes des procédures', 'Procedure charts', 'Verfahrenskarten', 'Cartas de procedimientos') // IAC, SID et STAR
  };
  // pourquoi (`why`, liste fermée de BUGS) : [pour vous, pour un autre trigramme] ; '' et 'other' : rien n'est écrit
  const WHY = {
    'flight-plan': [row('pour votre plan de vol', 'for your flight plan', 'für Ihren Flugplan', 'para su plan de vuelo'),
      row('pour son plan de vol', 'for their flight plan', 'für dessen Flugplan', 'para su plan de vuelo')
    ],
    'auto-level': [row('pour le niveau Auto', 'for the Auto level', 'für die Ebene Auto', 'para el nivel Auto')],
    'keep-fresh': [row('pour garder les données à jour', 'to keep the data up to date', 'um die Daten aktuell zu halten',
      'para mantener los datos al día')],
    'readers-changed': [row('les lecteurs ont été mis à jour', 'the readers have been updated', 'die Leser wurden aktualisiert',
      'los lectores se han actualizado')],
    'screen-open': [row('à l’ouverture d’un écran', 'when a screen opens', 'beim Öffnen eines Bildschirms', 'al abrir una pantalla')],
    'update-data': [row('à votre demande', 'at your request', 'auf Ihre Anfrage', 'a petición suya'),
      row('à sa demande', 'at their request', 'auf dessen Anfrage', 'a petición de esa persona')
    ],
    'build-base': [row('construction de la base', 'building the base', 'Aufbau der Basis', 'construcción de la base')],
    'import-files': [row('import de fichiers', 'importing files', 'Import von Dateien', 'importación de archivos')],
    'check-state': [row('relevé de l’état du poste', 'reading the workstation state', 'Zustand des Rechners wird gelesen',
      'lectura del estado del equipo')],
    'report-issue': [row('pour un signalement', 'for a report', 'für eine Meldung', 'para una notificación')]
  };
  // « downloaded » (SOG-0941, les mots de l'ergonome) et « vac-arrived » (SOG-0953, les mots de l'ergonome, 18 déc. 2026) : le titre et la cause dépendent du compte `n` publié avec elle ([un, plusieurs]) ; sans compte, rien
  const COUNTED = {
    downloaded: {
      name: [row('Lire 1 carte', 'Reading 1 chart', '1 Karte lesen', 'Leer 1 carta'), row('Lire {n} cartes', 'Reading {n} charts',
        '{n} Karten lesen', 'Leer {n} cartas')],
      why: [row('une carte vient d’être téléchargée', 'a chart has just been downloaded', 'gerade wurde eine Karte heruntergeladen',
          'se acaba de descargar una carta'),
        row('des cartes viennent d’être téléchargées', 'charts have just been downloaded', 'es wurden gerade Karten heruntergeladen',
          'se acaban de descargar cartas')
      ]
    },
    'vac-arrived': {
      name: [row('Construire les points VFR de 1 terrain', 'Build the VFR points of 1 aerodrome', 'VFR-Punkte von 1 Flugplatz aufbauen',
          'Construir los puntos VFR de 1 aeródromo'),
        row('Construire les points VFR de {n} terrains', 'Build the VFR points of {n} aerodromes',
          'VFR-Punkte von {n} Flugplätzen aufbauen',
          'Construir los puntos VFR de {n} aeródromos')
      ],
      why: [row('sa VAC vient d’arriver', 'its VAC has just arrived', 'seine VAC ist gerade eingetroffen', 'su VAC acaba de llegar'),
        row('leur VAC vient d’arriver', 'their VAC has just arrived', 'ihre VAC ist gerade eingetroffen', 'su VAC acaba de llegar')
      ]
    }
  };
  // demandé depuis (`screen`, liste fermée de BUGS) ; 'frame' : le cadre lui-même, aucun écran : rien n'est écrit
  const SCREEN = {
    fuel: row('Carburant', 'Fuel', 'Kraftstoff', 'Combustible'),
    maps: row('Carte', 'Map', 'Karte', 'Mapa'),
    report: row('Compte rendu', 'Report', 'Bericht', 'Informe'),
    data: row('Données', 'Data', 'Daten', 'Datos'),
    flightlog: row('Mes vols', 'My flights', 'Meine Flüge', 'Mis vuelos'),
    website: row('Site', 'Website', 'Website', 'Sitio'),
    settings: row('Réglages', 'Settings', 'Einstellungen', 'Ajustes'),
    help: row('Aide', 'Help', 'Hilfe', 'Ayuda'),
    missions: row('Missions', 'Missions', 'Missionen', 'Misiones')
  };
  // ce que l'arrêt fait (`effect`, `also`) ; les deux arrêts d'un travail « tardif » sont dits après la demande
  const EFFECT = {
    'nothing-undone': row('Rien n’est défait.', 'Nothing is undone.', 'Nichts wird rückgängig gemacht.', 'No se deshace nada.'),
    'taken-stays': row('Ce qui est déjà pris reste.', 'What has already been taken stays.', 'Was schon übernommen wurde, bleibt.',
      'Lo ya tomado se conserva.'),
    'done-stays': row('Ce qui est déjà fait reste.', 'What is already done stays.', 'Was schon erledigt ist, bleibt.',
      'Lo ya hecho se conserva.'),
    'zone-not-installed': row('La zone ne sera pas installée.', 'The zone will not be installed.', 'Die Zone wird nicht installiert.',
      'La zona no se instalará.'),
    'attempt-consumed': row('La tentative est déjà comptée.', 'The attempt is already counted.', 'Der Versuch ist bereits gezählt.',
      'El intento ya está contado.'),
    'runs-to-end': row('Arrêt demandé : la place se libère à la fin du calcul en cours.',
      'Stop requested: the place is freed when the current computation ends.',
      'Stopp angefordert: der Platz wird frei, wenn die laufende Berechnung endet.',
      'Parada solicitada: el puesto queda libre al terminar el cálculo en curso.'),
    'stops-between-levels': row('Arrêt demandé : la recherche s’arrête entre deux niveaux.',
      'Stop requested: the search stops between two levels.',
      'Stopp angefordert: die Suche hält zwischen zwei Ebenen an.', 'Parada solicitada: la búsqueda se detiene entre dos niveles.')
  };
  // pourquoi un travail ne se coupe pas (`cause`) : la raison seule, sans point ; `T.cannot` la met en phrase
  const REPAIR = row('une coupure laisserait le dépôt de données à réparer', 'a cut would leave the data repository to repair',
    'ein Abbruch ließe das Datenrepository reparaturbedürftig zurück', 'un corte dejaría el repositorio de datos por reparar');
  const CAUSE = {
    sync: REPAIR,
    commit: REPAIR,
    report: row('une coupure perdrait le compte rendu en route', 'a cut would lose the report on its way',
      'ein Abbruch würde den Bericht unterwegs verlieren', 'un corte perdería el informe en camino'),
    'zone-install': row('une coupure laisserait la zone à moitié installée', 'a cut would leave the zone half installed',
      'ein Abbruch ließe die Zone halb installiert zurück',
      'un corte dejaría la zona a medio instalar'),
    'rad-write': row('une coupure laisserait le fichier de route (RAD) à moitié écrit',
      'a cut would leave the route file (RAD) half written',
      'ein Abbruch ließe die Routendatei (RAD) halb geschrieben zurück', 'un corte dejaría el archivo de ruta (RAD) a medio escribir'
    ),
    'no-stop': row('ce travail n’a pas d’arrêt', 'this job has no stop', 'diese Aufgabe hat keinen Stopp',
      'este trabajo no tiene parada'),
    unproven: row('son arrêt n’est pas encore éprouvé', 'its stop is not yet proven', 'sein Stopp ist noch nicht erprobt',
      'su parada aún no está probada')
  };
  const STOPS = ['clean', 'late', 'forbidden'],
    ALIVE = ['alive', 'quiet', 'stuck', 'gone'],
    KINDS = ['sync', 'aero-fetch', 'aircraft-pass'],
    CUT_BY = ['pilot', 'yield', 'release', 'guard'],
    CUT_WHY = ['silent', 'cancel-ignored', 'orphan'];
  const has = (o, k) => typeof k === 'string' && Object.hasOwn(o, k);
  const num = (v, max = 1e9) => Number.isFinite(v) && v >= 0 ? Math.min(max, Math.trunc(v)) : 0;
  const word = (v, rx = /^[a-z0-9][a-z0-9/_-]{0,39}$/i) => typeof v === 'string' && rx.test(v) ? v : '';
  const code = (list, v) => typeof v === 'string' && list.includes(v) ? v : '';
  const trig = v => typeof v === 'string' && /^[A-Z0-9]{2,5}$/i.test(v) ? v.toUpperCase() : '';
  const MAX_LIST = 40;

  /** Un travail du contrat, revalidé : { id, set, verb, args { zones, icao, level, levels }, age, alive, silent, cancelling, author, screen, why, stop, effect, also, cause, tries } ; null sans id ni verbe lisibles. */
  function job(r, kind) {
    if (!r || typeof r !== 'object') return null;
    const id = word(r.id, /^[A-Za-z0-9]{1,40}$/),
      a = r.args && typeof r.args === 'object' ? r.args : {};
    if (!id || !word(r.verb)) return null;
    const lvl = v => Number.isInteger(v) && v >= 10 && v <= 660 ? v : 0;
    return {
      kind,
      id,
      set: word(r.set),
      verb: word(r.verb),
      args: {
        zones: Array.isArray(a.zones) ? a.zones.slice(0, 12).map(z => word(z, /^[A-Za-z0-9_-]{1,12}$/)).filter(Boolean) : [],
        icao: word(a.icao, /^[A-Za-z0-9]{1,8}$/),
        level: lvl(a.level),
        levels: Array.isArray(a.levels) ? a.levels.slice(0, 12).map(lvl).filter(Boolean) : []
      },
      age: num(r.age, 4e9),
      tries: num(r.tries, 1e6),
      // l'avancement (la liste de BUGS le porte sur chaque entrée) : des nombres bornés, une unité d'une liste fermée, l'étape en texte court sans caractère de commande ; le rang et le nombre de sortes (1 ≤ rank ≤ ranks ≤ 20), seulement s'ils sont tous deux posés
      done: num(r.done, 1e9),
      total: num(r.total, 1e9),
      unit: has(UNIT, r.unit) ? r.unit : '',
      step: typeof r.step === 'string' ? r.step.replace(/[\u0000-\u001f\u007f]/g, ' ').trim().slice(0, 120) : '',
      rank: Number.isInteger(r.rank) && Number.isInteger(r.ranks) && r.rank >= 1 && r.rank <= r.ranks && r.ranks <= 20 ? r.rank : 0,
      ranks: Number.isInteger(r.rank) && Number.isInteger(r.ranks) && r.rank >= 1 && r.rank <= r.ranks && r.ranks <= 20 ? r.ranks : 0,
      stepCode: has(STEP, r.step_code) ? r.step_code : '',
      // la relecture des cartes : le verbe (le lanceur ne pose plus `phase: 'charts'` depuis SOG-0929 lot 4 : c'est un travail à part), ou l'ancienne phase
      charts: r.verb === 'charts-build' || r.phase === 'charts',
      background: r.background === true,
      alive: code(ALIVE, r.alive),
      silent: num(r.silent, 4e7),
      cancelling: r.cancelling === true,
      // une relecture lancée par le lanceur lui-même ou par une page sans geste du pilote (`auto` de la liste, un booléen) :
      // le cadre lit le drapeau, il ne recopie aucune liste ; sa fin ne notifie jamais
      auto: r.auto === true,
      read: r.read ===
        true, // une QUESTION du lanceur (un verbe de tools/regen_jobs.py PARALLEL : une lecture pure, qui n'écrit rien) : le lanceur la dit, le cadre ne recopie aucune liste
      author: trig(r.author),
      screen: has(SCREEN, r.screen) ? r.screen : '',
      why: has(WHY, r.why) || (has(COUNTED, r.why) && num(r.n, 100000) > 0) ? r.why : '',
      n: num(r.n, 100000),
      stop: code(STOPS, r.stop) || 'forbidden',
      effect: has(EFFECT, r.effect) ? r.effect : '',
      also: has(EFFECT, r.also) ? r.also : '',
      cause: has(CAUSE, r.cause) ? r.cause : 'unproven'
    };
  }

  function lock(r) {
    if (!r || typeof r !== 'object' || !KINDS.includes(r.kind)) return null;
    return {
      kind: 'lock',
      lock: r.kind,
      state: r.state === 'waiting' ? 'waiting' : 'running',
      age: num(r.age, 4e9),
      author: trig(r.author),
      screen: has(SCREEN, r.screen) ? r.screen : '',
      paired: r.paired === true,
      queued: num(r.queued, 1e6),
      stop: 'forbidden',
      cause: has(CAUSE, r.cause) ? r.cause : r.kind === 'sync' ? 'sync' : 'unproven'
    };
  }
  /** La liste du lanceur revalidée : { held, place, side, reads[], queue[], locks[] } ; null si ce n'est pas la forme du contrat (ok: true). */
  function accept(b) {
    if (!b || typeof b !== 'object' || b.ok !== true) return null;
    const many = (x, f) => Array.isArray(x) ? x.slice(0, MAX_LIST).map(f).filter(Boolean) : [];
    return {
      held: typeof b.held === 'string' && b.held.length > 0,
      place: job(b.place, 'job'),
      side: job(b.side, 'job'),
      reads: many(b.reads, r => job(r, 'job')),
      queue: many(b.queue, r => job(r, 'queue')),
      queueN: Array.isArray(b.queue) ? Math.min(b.queue.length, 1e6) : 0, // le compte AVANT la coupe à MAX_LIST : 500 demandes disent 500
      locks: many(b.locks, lock)
    };
  }

  // L'accord d'un nom avec son nombre : la règle de frame/lib/plural.js (fr : 0 et 1 au singulier ; en, de, es : n = 1 seulement).
  // Un script classique ne peut pas importer ce module ES : la règle est écrite ici, et un cas compare les deux sur une suite de nombres.
  const one = (l, n) => Number.isFinite(n) && (l === 'fr' ? n >= 0 && n < 2 : n === 1);

  const lang = (t, l) => l || String(typeof t === 'function' ? t(['fr', 'en', 'de', 'es']) : 'fr').slice(0, 2) || 'fr';
  /** La durée : « 12 s », « 2 min », « 1 h 05 » (espace insécable). */
  function dur(s, t) {
    s = num(s, 4e9);
    return s >= 86400 ? t(T.overDay) : s < 60 ? `${s} s` : s < 3600 ? `${Math.floor(s / 60)} min` : `${Math.floor(s / 3600)} h ${String(Math.floor(s % 3600 / 60)).padStart(2, '0')}`;
  }
  const fl = n => `FL${String(n).padStart(3, '0')}`;
  // le nombre de noms de zones dits dans le nom d'un travail avant « et n autres » : MESURÉ à 390 (ligne du panneau, noms les plus longs des quatre langues : deux noms tiennent sur deux lignes, trois en font trois)
  const ZONES_SAID = 2;
  /** Les zones d'un travail, DITES, pour la parenthèse de son nom : « France », « France, Royaume-Uni », « France, Royaume-Uni et 3 autres » ; la CHAÎNE FINALE, la même sur la pastille, le panneau, la phrase d'un refus et l'écran Données.
   *  Chaque nom est le nom COURT que l'AeroDB du cadre donne (aerodb.zoneName(id, langue) : quatre langues, null pour une zone inconnue), jamais le code d'une zone : une zone sans nom connu n'est pas dite ; sans doublon ;
   *  deux noms (ZONES_SAID), puis « et n autres » (n ≥ 2 : un seul reste se dit par son nom, donc jusqu'à trois noms tels quels) ; ce qui est coupé se lit en entier, une zone par ligne, sous le travail (zoneList, lineHtml) ; '' sans nom connu ou sans AeroDB (l'appelant se passe alors de parenthèse). */
  function zoneList(ids, t, l) {
    const A = window.SogFrame?.aerodb,
      L = lang(t, l),
      names = [];
    for (const z of Array.isArray(ids) ? ids : []) {
      let n = null;
      try {
        n = A?.zoneName?.(z, L);
      } catch {
        n = null;
      }
      if (typeof n === 'string' && n && !names.includes(n)) names.push(n);
    }
    return names;
  }
  /** La chaîne dite des zones : voir ci-dessus. */
  function zoneWords(ids, t, l) {
    const names = zoneList(ids, t, l);
    return names.length > ZONES_SAID + 1 ? `${names.slice(0, ZONES_SAID).join(', ')} ${t(T.more, { n: names.length - ZONES_SAID })}` : names.join(', ');
  }
  /** Le nom d'un travail : « Base · Mettre à jour (fr, gb) », « Route (RAD, FRA) · Calculer la route à FL090 », « Route (RAD, FRA) · Chercher le niveau parmi FL090, FL100… ». */
  function nameOf(j, o) {
    const t = o.t,
      L = lang(t, o.lang),
      at = ['fr', 'en', 'de', 'es'].indexOf(L),
      pick = r => r[at < 0 ? 0 : at],
      route = j.set ===
      'route', // l'ensemble « Route (RAD, FRA) » de busy.js ne sort pas avec sa parenthèse dans le titre d'un travail (l'ergonome, 11 déc. 2026)
      set = j.charts ? t(T.chartsName) : has(SETS, j.set) ? route ? pick(SETS[j.set]).replace(/\s*\([^)]*\)\s*$/, '') : pick(SETS[j
        .set]) : j.set,
      verbRow = has(VERBS, j.verb) ? pick(VERBS[j.verb]) : j.verb;
    let verb = verbRow;
    if (j.args.levels.length > 1) verb = t(T.among);
    else if (j.args.level) verb = `${verbRow} ${t(T.at, { level: fl(j.args.level) })}`;
    const parts = [j.args.icao, zoneWords(j.args.zones, t, o.lang)].filter(Boolean),
      what = parts.length && !route ? ` (${parts.join(', ')})` : '';
    return `${[set, verb].filter(Boolean).join(' · ')}${what}`;
  }
  /** Qui · pourquoi : « Vous (ABC), Carburant · pour le niveau Auto » ; '' quand rien n'est donné. */
  function byOf(j, o) {
    const t = o.t,
      mine = !!(o.me && j.author && j.author === String(o.me).toUpperCase()),
      who = j.author ? t(mine ? T.you : T.other, {
        a: j.author
      }) : '',
      at = ['fr', 'en', 'de', 'es'].indexOf(lang(t, o.lang)),
      screen = j.screen ? SCREEN[j.screen][at < 0 ? 0 : at] : '',
      whyRows = has(COUNTED, j.why) ? [COUNTED[j.why].why[j.n === 1 ? 0 : 1]] : j.why ? WHY[j.why] : null,
      why = whyRows ? whyRows[mine || whyRows.length < 2 ? 0 : 1][at < 0 ? 0 : at] : '';
    return [
      [who, screen].filter(Boolean).join(', '), why
    ].filter(Boolean).join(' · ');
  }
  const causeLine = (cause, o) => o.t(T.cannot, {
    why: CAUSE[cause][Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(lang(o.t, o.lang)))]
  });
  const pickBy = (r, o) => r[Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(lang(o.t, o.lang)))];
  const lower = s => s.charAt(0).toLowerCase() + s.slice(1);

  /** Une ligne de l'écran, en texte : { id, kind, name, dur, by, warn, note, cancel ('clean' | 'late' | 'none'), asked, waiting, effect } ; `cancel` : ce que le « × » ferait. */
  function lineOf(j, o) {
    const t = o.t;
    if (j.kind === 'lock') {
      const waiting = j.state === 'waiting';
      const name = t(j.lock === 'sync' ? T.syncName : j.lock === 'aero-fetch' ? T.aeroName : T.acName);
      let by = '';
      if (j.lock === 'sync') {
        const mine = !!(o.me && j.author && j.author === String(o.me).toUpperCase()),
          who = j.author ? t(mine ? T.you : T.other, {
            a: j.author
          }) : '';
        by = j.paired ? j.author ? t(T.paired, {
          who
        }) : t(T.pairedNone) : [who, j.screen ? pickBy(SCREEN[j.screen], o) : ''].filter(Boolean).join(', ');
        if (waiting) by = [by, t(T.syncWait)].filter(Boolean).join(' · ');
      } else if (j.lock === 'aircraft-pass' && j.queued) by = t(j.queued === 1 ? T.acQueued1 : T.acQueued, {
        n: j.queued
      });
      return {
        zones: [],
        id: `lock:${j.lock}:${j.state}`,
        kind: 'lock',
        name,
        dur: waiting ? t(T.waiting, {
          d: dur(j.age, t)
        }) : dur(j.age, t),
        by,
        warn: '',
        note: waiting ? '' : causeLine(j.cause, o),
        cancel: 'none',
        asked: false,
        waiting,
        effect: ''
      };
    }
    const queue = j.kind === 'queue',
      stop = j.stop,
      effect = [j.effect, j.also].filter(Boolean).map(e => pickBy(EFFECT[e], o)).join(' ');
    let warn = '',
      note = '';
    if (j.cancelling) warn = j.effect === 'runs-to-end' || j.effect === 'stops-between-levels' ? pickBy(EFFECT[j.effect], o) : t(T.asked);
    else if (j.alive === 'stuck' || j.alive === 'gone') warn = t(T.silent, {
      d: dur(j.silent, t)
    });
    if (!warn) {
      if (queue) note = t(T.aside);
      else if (stop === 'forbidden') note = causeLine(j.cause, o);
    }
    return {
      id: j.id,
      kind: j.kind,
      name: has(COUNTED, j.why) ? t(COUNTED[j.why].name[j.n === 1 ? 0 : 1], {
        n: j.n.toLocaleString(lang(t, o.lang))
      }) : nameOf(j, o),
      dur: queue ? t(T.waiting, {
        d: dur(j.age, t)
      }) : dur(j.age, t),
      by: byOf(j, o),
      warn,
      note,
      cancel: stop === 'forbidden' ? 'none' : stop,
      asked: j.cancelling,
      waiting: queue,
      effect,
      zones: !has(COUNTED, j.why) && zoneList(j.args.zones, t, o.lang).length > ZONES_SAID + 1 ? zoneList(j.args.zones, t, o.lang) : [],
      ...progress(j, o)
    };
  }
  /** L'avancement d'un travail qui court, dit en phrases : { count, el, fil, done, total, again } — `count` : « 117 terrains sur 141 » (la lecture des cartes : « Cartes VAC — 120 sur 420 · étape 2 sur 3 ») ; `el` : l'élément en cours
   *  (LFXA), SEULEMENT s'il n'y en a qu'un seul (un travail de fond ou à plusieurs sortes n'en dit aucun) ; `fil` : 0 à 100, null sans total (jamais un pourcentage inventé : pas de total, pas de fil mesuré). */
  function progress(j, o) {
    const t = o.t,
      total = j.total,
      done = total > 0 ? Math.min(j.done, total) : j.done,
      at = Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(lang(t, o.lang))),
      u = has(UNIT, j.unit) ? UNIT[j.unit][done === 1 ? 0 : 1][at] : '',
      stepWord = j.stepCode ? t(STEP[j.stepCode]) : '',
      who = j.charts && j.rank && stepWord ? 'charts' : '',
      count = !(total > 0) ? '' : who ? t(T.chartsLine, {
        kind: stepWord,
        done,
        total,
        r: j.rank,
        n: j.ranks
      }) : t(u ? T.cntUnit : T.cnt, {
        done,
        total,
        unit: u
      });
    return {
      count,
      word: stepWord,
      el: j.background || j.rank ? '' : j.charts ? stepWord : j.step,
      fil: total > 0 ? Math.min(100, Math.round(done / total * 100)) : null,
      done,
      total,
      again: j.tries > 0
    };
  }
  /** Tout ce que l'écran montre : { lines[], running, waiting, sum (« 4 en cours · 2 en attente » ou la phrase du vide), cancellable (nombre de « × » actifs), empty }. */
  function view(list, o) {
    const t = o.t,
      L = list || {
        place: null,
        side: null,
        reads: [],
        queue: [],
        locks: []
      },
      jobs = [L.place, L.side, ...L.reads].filter(Boolean),
      locksRun = L.locks.filter(k => k.state !== 'waiting'),
      locksWait = L.locks.filter(k => k.state === 'waiting'),
      lines = [...jobs, ...locksRun, ...L.queue, ...locksWait].map(j => lineOf(j, o)),
      running = jobs.length + locksRun.length,
      waiting = Math.max(L.queue.length, L.queueN || 0) + locksWait.length;
    return {
      lines,
      running,
      waiting,
      empty: !lines.length,
      sum: lines.length ? [running ? t(T.nRun, {
        n: running
      }) : '', waiting ? t(T.nWait, {
        n: waiting
      }) : ''].filter(Boolean).join(' · ') : t(T.none),
      cancellable: lines.filter(l => l.cancel !== 'none' && !l.asked).length
    };
  }
  /** Une ligne dessinée (HTML, tout texte échappé par `esc`) : la carte « Travaux du lanceur » (« × », `o.x` : le symbole) et le bloc d'état de Réglages (`o.stop` : « Arrêter » et la conséquence déjà écrite) sont DESSINÉS PAR CE CODE : quoi et
   *  durée, qui · pourquoi, anomalie ou explication, puis, pour un travail qui court, le compte, l'élément en cours (s'il n'y en a qu'un), la barre (sans total : un filet sans mesure) et le geste. */
  function lineHtml(l, t, esc, o = {}) {
    const cancel = l.cancel !== 'none',
      label = t(l.asked ? T.cancelAsked : T.cancelOne, {
        name: l.name
      }),
      run = l.fil !== undefined && !l.waiting,
      prog = l.fil !== undefined && (l.count || l.el) ? `<div class="f-job-prog">${l.count ? `<b>${esc(l.count)}</b>` : ''}${l.el ? `<span>${esc(l.el)}</span>` : ''}</div>` : '',
      bar = run ? `<div class="f-pbar" role="progressbar"${l.fil === null ? ' data-none' : ` aria-valuemin="0" aria-valuemax="100" aria-valuenow="${l.fil}"`}><i style="--w:${l.fil || 0}%"></i></div>` : '',
      btn = !cancel ? '' : o.stop ? `<div class="f-job-stop"><button type="button" data-jobs-act="one" data-job="${esc(l.id)}"${l.asked ? ' disabled' : ''}>${esc(t(T.stop))}</button>${l.effect && !l.asked ? `<small>${esc(l.effect)}</small>` : ''}</div>` : '';
    return `<li class="f-job" data-id="${esc(l.id)}" data-cancel="${l.cancel}"><div class="f-job-txt"><span>${esc(l.name)}<span class="f-job-dur"> — ${esc(l.dur)}</span></span>${l.zones?.length ? `<small class="f-job-zones">${l.zones.map(esc).join('<br>')}</small>` : ''}${l.by ? `<small>${esc(l.by)}</small>` : ''}${l.warn ? `<small class="f-job-warn">${esc(l.warn)}</small>` : ''}${l.note ? `<small>${esc(l.note)}</small>` : ''}${prog}${bar}${btn}</div>${cancel && !o.stop ? `<button type="button" class="f-job-x" data-jobs-act="one" data-job="${esc(l.id)}" aria-label="${esc(label)}" title="${esc(label)}"${l.asked ? ' disabled' : ''}>${o.x || ''}</button>` : ''}</li>`;
  }
  /** La pastille de l'en-tête (maquette BON de l'ergonome, 15 déc. 2026) : { label, fil, more, again, id } pour le premier travail qui court (celui qui tient la place, puis les autres), null sans travail ; `o.again` : l'identifiant d'un travail
   *  dont le compte n'a pas encore avancé depuis sa reprise (le mot « reprise » s'efface dès que le compte avance). « Procédures · Construire — 117 sur 141 », « … — 4 min » sans total (jamais de « temps restant »), « Cartes VAC · 120 sur 420 (2 sur 3) »,
   *  « · + 1 » quand il y en a d'autres. */
  function work(list, o) {
    const t = o.t,
      jobs = list ? [list.place, list.side, ...list.reads].filter(j => j && !j.read) :
    []; // une question du lanceur (read) ne se dit pas « en cours » dans la pastille : elle est brève
    if (!jobs.length) return null;
    const j = jobs[0],
      p = progress(j, o),
      again = j.tries > 0 && o.again === j.id,
      name = nameOf(j, o),
      charts = !!(j.charts && j.rank && p.word && p.total > 0),
      c = p.total > 0 ? t(T.cnt, {
        done: p.done,
        total: p.total
      }) : dur(j.age, t),
      head = charts ? t(again ? T.chartsPillAgain : T.chartsPill, {
        kind: p.word,
        done: p.done,
        total: p.total,
        r: j.rank,
        n: j.ranks
      }) : t(again ? T.pillAgain : T.pillCount, {
        name,
        c
      });
    return {
      id: j.id,
      label: jobs.length > 1 ? t(T.pillMore, {
        p: head,
        n: jobs.length - 1
      }) : head,
      fil: p.fil,
      more: jobs.length - 1,
      again,
      done: p.done,
      name
    };
  }
  /** La phrase de fin d'un travail (la vue `regen/job?id=` : state, done, total, unit) : « Cartes · Lire : terminé — 1 062 cartes lues, 12 non lues. » (le compte constaté, toutes étapes confondues, et ce qui n'a pas été lu) ; '' sans nom. */
  function endSay(v, name, o) {
    if (!v || typeof v !== 'object' || !name) return '';
    const t = o.t,
      done = num(v.done),
      L = lang(t, o.lang),
      at = Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(L)),
      fmt = n => n.toLocaleString(['fr', 'en', 'de', 'es'][at]),
      read = v.unit === 'charts' || v.unit === 'sheets',
      nb = n => has(UNIT, v.unit) ? `${fmt(n)} ${UNIT[v.unit][one(L, n) ? 0 : 1][at]}` : fmt(n),
      miss = num(v
        .failed
      ), // « non lues » : SEULEMENT le compte que le travail publie lui-même (`failed`) ; jamais total − done (un travail arrêté ou cédé n'a pas « échoué » sur le reste)
      // le compte de pages que le travail publie lui-même (un entier positif, absent quand il n'y en a pas) ; jamais déduit
      pages = Number.isInteger(v.result?.unreadPages) && v.result.unreadPages > 0 ? Math.min(v.result.unreadPages, 1e6) : 0,
      c = [read ? t(T.endRead[one(L, done) ? 0 : 1], {
        n: nb(done)
      }) : nb(done), miss && read ? t(T.endUnread[one(L, miss) ? 0 : 1], {
        n: fmt(miss)
      }) : '', pages && read ? t(T.endUnreadPages[one(L, pages) ? 0 : 1], {
        n: fmt(pages)
      }) : ''].filter(Boolean).join(', ');
    // le travail n'a rendu aucun compte, ou un compte SANS unité (le lanceur envoie `done` nu pour un travail qui parcourt des documents : « terminé — 5. » ne dit pas quoi ; SOG-1002, 31 déc. 2026) : la phrase n'en dit pas
    if (!read && !has(UNIT, v.unit) || !done && !num(v.total)) return t(v.state === 'cancelled' ? T.endCutNone : T.endDoneNone, {
      name
    });
    return t(v.state === 'cancelled' ? T.endCut : T.endDone, {
      name,
      c
    });
  }
  /** Ce que la page dont le travail a été coupé dit (la vue GET regen/job?id= : cut_by, cut_why, cut_silent, cut_author) ; '' si le travail n'a pas été coupé par une autre main. */
  function cutSay(v, o) {
    if (!v || typeof v !== 'object') return '';
    const by = code(CUT_BY, v.cut_by),
      t = o.t,
      who = trig(v.cut_author);
    if (by === 'pilot') return t(T.cutPilot);
    if (by === 'yield') return t(T.cutYield);
    if (by === 'release') return who ? t(T.cutRelease, {
      a: who
    }) : t(T.cutReleaseNone);
    if (by === 'guard') {
      const why = code(CUT_WHY, v.cut_why);
      return why === 'cancel-ignored' ? t(T.cutGuardIgnored) : why === 'orphan' ? t(T.cutGuardOrphan) : t(T.cutGuard, {
        d: dur(v.cut_silent, t)
      });
    }
    return '';
  }
  /** La phrase d'un refus 409 `forbidden` (la cause) ; '' si la cause n'est pas dans la liste. */
  const refusal = (cause, o) => has(CAUSE, cause) ? causeLine(cause, o) : '';
  /** La CAUSE d'un échec que le lanceur pose à la fin du travail (tools/job_cause.py, `view().cause` : UN mot d'une liste fermée de six, '' quand le travail n'a pas échoué) : le mot, ou '' (tout autre texte). */
  const FAIL_CAUSES = ['internal', 'unreadable', 'refused', 'unreachable', 'offline', 'input'],
    failCause = c => typeof c === 'string' && FAIL_CAUSES.includes(c) ? c : '';
  /** Ce que le cadre dit d'un travail échoué, par cause (les mots : frame/lib/job_cause_words.js) : { cause, row, common, again, silent }. `row` : la phrase (quatre langues, `{name}`), null quand le cadre n'a rien à dire ;
   *  `common` : la cause a sa phrase commune (hors `internal`, hors cause absente) ; `again` : « Réessayer » a un sens (pas pour `unreadable`, reprendre le même fichier ne change rien et charge le site) ; `silent` : `input`,
   *  le module qui a reçu le geste le dit déjà. `internal` et une cause absente gardent la phrase d'avant, avec « Réessayer ». */
  function failSay(cause) {
    const c = failCause(cause),
      W = window.JobCauseWords,
      row = c === 'input' ? null : W?.row?.(c || 'internal') ?? null;
    return {
      cause: c,
      row,
      common: !!row && c !== '' && c !== 'internal',
      again: c !== 'unreadable' && c !== 'input',
      silent: c === 'input'
    };
  }
  /** Les entrées du rail de Maintenance ajoutées au démarrage (APPS.maintenance.links, dans cet ordre). La carte « Travaux du lanceur » des Réglages, avec le lanceur du poste seulement (« Cartes » n'est plus ici : c'est une entrée du module Données, rangée contre lui, 21 déc. 2026). */
  const navLink = Object.freeze({
    id: 'jobs',
    href: '#settings?card=jobs',
    label: T.title,
    icon: 'list',
    level: 3,
    launcher: true
  });
  window.FrameJobsView = Object.freeze({
    railLinks: Object.freeze([navLink]),
    accept,
    view,
    cutSay,
    refusal,
    work,
    endSay,
    lineHtml,
    nameOf,
    failCause,
    failSay,
    zoneWords,
    dur,
    lower,
    T,
    SETS,
    VERBS,
    WHY,
    SCREEN,
    EFFECT,
    CAUSE
  });
})();
