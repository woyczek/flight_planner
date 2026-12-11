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
  // pourquoi (`why`, liste fermée de BUGS) : [pour vous, pour un autre trigramme] ; '' et 'other' : rien n'est écrit
  const WHY = {
    'flight-plan': [row('pour votre plan de vol', 'for your flight plan', 'für Ihren Flugplan', 'para su plan de vuelo'),
      row('pour son plan de vol', 'for their flight plan', 'für dessen Flugplan', 'para su plan de vuelo')
    ],
    'auto-level': [row('pour le niveau Auto', 'for the Auto level', 'für die Ebene Auto', 'para el nivel Auto')],
    'keep-fresh': [row('pour garder les données à jour', 'to keep the data up to date', 'um die Daten aktuell zu halten',
      'para mantener los datos al día')],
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
      alive: code(ALIVE, r.alive),
      silent: num(r.silent, 4e7),
      cancelling: r.cancelling === true,
      author: trig(r.author),
      screen: has(SCREEN, r.screen) ? r.screen : '',
      why: has(WHY, r.why) ? r.why : '',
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

  const lang = (t, l) => l || String(typeof t === 'function' ? t(['fr', 'en', 'de', 'es']) : 'fr').slice(0, 2) || 'fr';
  /** La durée : « 12 s », « 2 min », « 1 h 05 » (espace insécable). */
  function dur(s, t) {
    s = num(s, 4e9);
    return s >= 86400 ? t(T.overDay) : s < 60 ? `${s} s` : s < 3600 ? `${Math.floor(s / 60)} min` : `${Math.floor(s / 3600)} h ${String(Math.floor(s % 3600 / 60)).padStart(2, '0')}`;
  }
  const fl = n => `FL${String(n).padStart(3, '0')}`;
  /** Le nom d'un travail : « Base · Mettre à jour (fr, gb) », « Route (RAD, FRA) · Calculer la route à FL090 », « Route (RAD, FRA) · Chercher le niveau parmi FL090, FL100… ». */
  function nameOf(j, o) {
    const t = o.t,
      L = lang(t, o.lang),
      at = ['fr', 'en', 'de', 'es'].indexOf(L),
      pick = r => r[at < 0 ? 0 : at],
      route = j.set ===
      'route', // l'ensemble « Route (RAD, FRA) » de busy.js ne sort pas avec sa parenthèse dans le titre d'un travail (l'ergonome, 11 déc. 2026)
      set = has(SETS, j.set) ? route ? pick(SETS[j.set]).replace(/\s*\([^)]*\)\s*$/, '') : pick(SETS[j.set]) : j.set,
      verbRow = has(VERBS, j.verb) ? pick(VERBS[j.verb]) : j.verb;
    let verb = verbRow;
    if (j.args.levels.length > 1) verb = t(T.among);
    else if (j.args.level) verb = `${verbRow} ${t(T.at, { level: fl(j.args.level) })}`;
    const parts = [j.args.icao, ...j.args.zones].filter(Boolean),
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
      whyRows = j.why ? WHY[j.why] : null,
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
      name: nameOf(j, o),
      dur: queue ? t(T.waiting, {
        d: dur(j.age, t)
      }) : dur(j.age, t),
      by: byOf(j, o),
      warn,
      note,
      cancel: stop === 'forbidden' ? 'none' : stop,
      asked: j.cancelling,
      waiting: queue,
      effect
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
  /** L'entrée du rail de Maintenance (APPS.maintenance.links) : la carte « Travaux du lanceur » des Réglages, avec le lanceur du poste seulement. */
  const navLink = Object.freeze({
    id: 'jobs',
    href: '#settings?card=jobs',
    label: T.title,
    icon: 'list',
    level: 3,
    launcher: true
  });
  window.FrameJobsView = Object.freeze({
    navLink,
    accept,
    view,
    cutSay,
    refusal,
    nameOf,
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
