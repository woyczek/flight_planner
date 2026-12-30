// Le registre de la sauvegarde complète de l'appareil (Q-0450, bêta 1 ; frame/settings/SPEC.md § 9) : UNE classe pour chaque clé de localStorage, chaque base IndexedDB et chaque préfixe que le
// « Tout réinitialiser » (frame/lib/device_reset.js) efface. Une liste, aucune logique ; le cas K2530 échoue pour une clé ou une base du « Tout réinitialiser » que ce registre ne nomme pas.
//   work       : le travail de l'utilisateur qu'aucun dépôt ne tient (sauvegardé)        preference : un réglage ou une vue (sauvegardé)
//   derived    : se reconstruit, jamais sauvegardé                                      secret     : un jeton, une clé, ou ce qui peut en porter, jamais sauvegardé
//   session    : l'état d'une session ou d'un passage entre pages, jamais sauvegardé     place      : ce qui nomme un lieu de CET ordinateur, jamais sauvegardé
//   unsorted   : l'écrivain n'a pas pu être lu avec certitude, jamais sauvegardé (une tâche ; un cas en borne le nombre)
// PAR DÉFAUT, tout ce que ce registre ne nomme pas n'est pas sauvegardé. Le doute est un secret ou un lieu, jamais du travail. Classes lues dans l'écrivain de chaque clé (23 déc. 2026).
(() => {
  'use strict';

  const CLASSES = Object.freeze(['work', 'preference', 'derived', 'secret', 'session', 'place', 'unsorted']);
  const SAVED = Object.freeze(['work', 'preference']);

  /** Les clés EXACTES de localStorage (celles de device_reset.js KEYS), une classe chacune. */
  const KEYS = Object.freeze({
    // work
    'dataOverride:aircraftDb:v1': 'work',
    'dataOverride:callsigns:v1': 'work',
    'dataOverride:defaReference:v1': 'work',
    'dataOverride:fleet:v1': 'work',
    'flightPerfState': 'work',
    'flightPerfVerticalProfile': 'work',
    'flightPlanShared:v1': 'work',
    'mapPlannerForm:v1': 'work',
    'missionAircraftRegistry:v1': 'work',
    'missionCoreLedger:v2': 'work',
    'missionEditDraft:v1': 'work',
    'missionFmsFiles:v1': 'work',
    'missionMergeMap:v1': 'work',
    'missionRegistry:v1': 'work',
    'myAircraftNames:v1': 'work',
    'pelicandromes-osm-v1': 'work',
    'siaMissionShared:planner': 'work',
    'siaZoneAliases': 'work',
    // preference
    'LandingPerformanceDashboardPrefsV12': 'preference',
    'aeroSources:v1': 'preference',
    'aeroZones:v1': 'preference',
    'disposBrush:v1': 'preference',
    'disposView:v1': 'preference',
    'fleetMapFilters:v1': 'preference',
    'flightPerfFuelGauge': 'preference',
    'fpClimbGoal': 'preference',
    'fpClimbX': 'preference',
    'fpOxygenAltFt:v1': 'preference',
    'fpPpCollapsed': 'preference',
    'fpPpSort': 'preference',
    'fpResultExpanded': 'preference',
    'fpm.massUnit': 'preference',
    'landingAnalysisSize': 'preference',
    'landingLanguageModeV4': 'preference',
    'missionCoreLastFamily:v1': 'preference',
    'missionEstimateRoute:v1': 'preference',
    'missionGlobalReporting:v1': 'preference',
    'missionRegistryTableHeight:v1': 'preference',
    'missionReportingConfig:v1': 'preference',
    'missionReportingPeriod:v1': 'preference',
    'missionReportingSource:v1': 'preference',
    'missionRoutingSettings:v1': 'preference',
    'mtAeroProblems:v1': 'preference',
    'odvPlanning:v1': 'preference',
    'odvPlanningView:v1': 'preference',
    'pelicandromes-basemap': 'preference',
    'pilotMissionsView:v1': 'preference',
    'repositoryDecor': 'preference',
    'repositoryDesign': 'preference',
    'repositoryLanguageMode': 'preference',
    'siaDisplayProfiles': 'preference',
    'siaOutput': 'preference',
    'suiteLevel:v1': 'preference',
    'suiteUpdate:v1': 'preference',
    'suiteVA:v1': 'preference',
    // derived
    'LandingPerformanceCalibrationV13': 'derived',
    'aeroChecked:v1': 'derived',
    'aeroZoneAuto:v1': 'derived',
    'benchSnap': 'derived',
    'defaFlightLog:v1': 'derived',
    'defaLocalStore:pending': 'derived',
    'defaLocalStore:v1': 'derived',
    'fileAccessLayout': 'derived',
    'flightPerfState.backup': 'derived',
    'machineTranslate:v1': 'derived',
    'missionAirports:v1': 'derived',
    'missionCoreLedger:legacyAbsent:v1': 'derived',
    'missionRegistryLastGo:v1': 'derived',
    'missionRegistryScan:v1': 'derived',
    'missionRegistryTidy:v1': 'derived',
    'mobilePreview:v1': 'derived',
    'perfAuditRuns': 'derived',
    'perfNoServer': 'derived',
    'perfProbe': 'derived',
    'perfScaleProbe': 'derived',
    'siaBaseInfo:v1': 'derived',
    'siaDisplayProfiles:avant': 'derived',
    'siaDisplayProfilesBase': 'derived',
    'siaZoneAliasesSeeded': 'derived',
    'skeuoRegression:v1': 'derived',
    'suiteBackupLog:v1': 'derived',
    'suiteSetupState:v1': 'derived',
    // secret
    'missionSendKey:v1': 'secret',
    // session
    'cpcoAccess:v1': 'session',
    'defaSiteAuto': 'session',
    'missionGuide:v1': 'session',
    'mtCacheMsg': 'session',
    'plAllMsg': 'session',
    'plTypesDone': 'session',
    'plannerHandoff:v1': 'session',
    'repoNotifyOnce:v1': 'session',
    'siaAutoPdf:v1': 'session',
    'siaDuplicated:v1': 'session',
    'siaFromRegistry:v1': 'session',
    'sogIvao': 'session', // sessionStorage : la demande de connexion IVAO notée avant le départ chez IVAO (le geste vide aussi sessionStorage)
    'siaMissionToCr:v1': 'session',
    'sogDefaFlight': 'session',
    'suiteSession:v1': 'session',
    'suiteSyncDivergence:v1': 'session',
    // place
    'fileAccessOtherOk:v1': 'place',
    'sog.launcher.seen': 'place',
    'suiteSetup:v1': 'place',
    'suiteSources:v1': 'place',
    // les deux seules clés d'un préfixe qui sont des réglages sûrs (les autres clés `sogFrame:` sont à classer une à une)
    'sogFrame:relaunch': 'place', // la forme du lanceur de CET ordinateur (windows, deb, rpm… : une valeur de la liste), elle ne suit pas une sauvegarde sur un autre poste
    'sogFrame:lang': 'preference',
    'sogFrame:design': 'preference'
  });

  /** Les champs ôtés de la valeur d'une clé sauvegardée (une valeur qui peut porter un identifiant ou un lieu) : `missionEditDraft:v1.returnUrl` est l'adresse complète de la page (nom d'hôte
   *  et port du poste), `missionReportingConfig:v1.trigram` n'est jamais repris d'un fichier (SPEC § 9, point 7). */
  const STRIP = Object.freeze({
    'missionEditDraft:v1': Object.freeze(['returnUrl']),
    'missionReportingConfig:v1': Object.freeze(['trigram'])
  });

  /** Les préfixes de device_reset.js PREFIXES : jamais sauvegardés en bloc. */
  const PREFIXES = Object.freeze({
    'sogFrame:': 'place', // `appUrl` (l'adresse de l'application) et d'autres états : clé par clé (KEYS ci-dessus)
    'sogFrame-': 'derived', // bases et clés d'essai
    'githubData:': 'secret', // `githubData:v1` porte le jeton GitHub
    'sog-frame-': 'derived' // sessionStorage, caches, canaux
  });

  /** Les bases IndexedDB de device_reset.js DATABASES. `sogFrame` : le cadre la sauvegarde par `FrameData.dump()` (section `frame`), qui écarte les clés, la piste, la météo, la portée et les archives. */
  const DATABASES = Object.freeze({
    sogFrame: 'secret', // `device/keys.json` y est : jamais lue directement, seulement par dump()
    sogGithubData: 'derived',
    defaIndex: 'work', // LOT 2 : SEULS ses magasins `missions`, `reports` et `meta` (les lignes « missions » et « reports ») entrent dans le fichier, par un schéma fermé (backup.js) ; la reprise n'écrit que `missions` (les CR : la fusion est celle du registre des CR) ; `availability` (le motif d'une indisponibilité), `assignments`, `files`, `readMarks` JAMAIS. Avant : // les registres des missions et des CR (MissionIndex, ReportIndex) : schéma fermé et bornes à écrire avant de la sauvegarder ; ses miroirs missionRegistry:v1 et missionCoreLedger:v2 sont sauvegardés (absents au-delà de 2 Mo)
    missionCore: 'place', // des poignées de dossiers du poste (non exportables), pas de contenu de mission
    'sia-map-parser': 'derived',
    FlightPerfCache: 'derived',
    LandingPerformanceDashboardCache: 'derived'
  });

  /** La classe d'une clé : l'exacte, sinon celle de son préfixe, sinon `unsorted` (jamais sauvegardée). */
  const classOf = key => {
    if (Object.hasOwn(KEYS, key)) return KEYS[key];
    const p = Object.keys(PREFIXES).find(x => String(key).startsWith(x));

    return p ? PREFIXES[p] : 'unsorted';
  };

  /** Une clé est-elle sauvegardée ? Seules `work` et `preference`. */
  const saved = key => SAVED.includes(classOf(key));

  window.SogBackupRegistry = Object.freeze({
    CLASSES,
    KEYS,
    STRIP,
    PREFIXES,
    DATABASES,
    classOf,
    saved
  });
})();
