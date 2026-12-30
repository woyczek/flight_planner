// « Tout réinitialiser sur cet appareil » (alpha 7) : CE QUE le geste efface sur l'appareil, et sur quelle sorte d'origine.
//
// La règle de Sécurisation (21 déc. 2026) : la sorte d'origine se décide par un test FERMÉ sur `location`, et le défaut est PARTAGÉE.
//   · EXCLUSIVE : une origine qui n'est que la suite (http sur la boucle locale, http sur un réseau privé, capacitor://localhost) — tout ce que le navigateur
//     garde pour elle est à la suite : le geste vide TOUT (localStorage, sessionStorage, toutes les bases IndexedDB, tous les caches, tous les service workers).
//   · PARTAGÉE : github.io, le relais, tout autre nom — d'autres sites y écrivent : le geste n'efface que ce que la suite y a écrit, par un REGISTRE de clés
//     exactes ou de préfixes, de noms de bases exacts, du préfixe des caches (sans la famille d'essai) et du service worker de SON périmètre.
// Le registre est ce fichier : le cas K2314 échoue pour toute clé de stockage que le dépôt écrit sans la déclarer ici (les clés calculées, par fichier, sont la
// dette bornée de DEBT : la liste ne s'allonge pas).

/** Boucle locale, réseau privé : les noms que le navigateur ne partage avec personne d'autre. */
const PRIVATE = /^(10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})$/;

/** Les modifications de missions pas encore sauvegardées : `defaLocalStore:pending` (shared/browser_store.js ; SOG-0880 : le navigateur peut tenir la SEULE copie des missions et des brouillons,
 *  et le registre ci-dessous les efface). Lue strictement. Rend null (clé absente, ou 0 : rien à dire), { n } (un entier de 1 à 1 000 000) ou { n: null } (la clé est là mais illisible :
 *  la phrase générique, jamais le silence). */
export const unsavedMissions = (store = globalThis.localStorage) => {
  let v;

  try {
    v = store?.getItem?.('defaLocalStore:pending');
  } catch {
    return null;
  }
  if (v === null || v === undefined || v === '0') return null;
  return /^[1-9]\d{0,6}$/.test(String(v)) && Number(v) <= 1000000 ? {
    n: Number(v)
  } : {
    n: null
  };
};

/** 'exclusive' ou 'shared' pour un `location` (ou un objet de même forme : protocol, hostname) ; tout ce que le test ne reconnaît pas est PARTAGÉ. */
export const originClass = (loc = globalThis.location) => {
  const p = String(loc?.protocol || ''),
    h = String(loc?.hostname || '').toLowerCase();

  if (p === 'capacitor:' && h === 'localhost') return 'exclusive';
  if (p !== 'http:') return 'shared';
  return h === 'localhost' || h === '127.0.0.1' || h === '[::1]' || h === '::1' || h.endsWith('.localhost') || PRIVATE.test(h) ?
    'exclusive' : 'shared';
};

/** Les clés EXACTES de localStorage que la suite écrit (lues dans le dépôt : un littéral, ou une constante du fichier). */
export const KEYS = Object.freeze([
  'LandingPerformanceCalibrationV13',
  'LandingPerformanceDashboardPrefsV12',
  'aeroChecked:v1',
  'aeroSources:v1',
  'aeroZoneAuto:v1',
  'aeroZones:v1',
  'benchSnap',
  'cpcoAccess:v1',
  'dataOverride:aircraftDb:v1',
  'dataOverride:callsigns:v1',
  'dataOverride:defaReference:v1',
  'dataOverride:fleet:v1',
  'defaFlightLog:v1',
  'defaLocalStore:pending',
  'defaLocalStore:v1',
  'defaSiteAuto',
  'disposBrush:v1',
  'disposView:v1',
  'fileAccessLayout',
  'fileAccessOtherOk:v1',
  'fleetMapFilters:v1',
  'flightPerfFuelGauge',
  'flightPerfState',
  'flightPerfState.backup',
  'flightPerfVerticalProfile',
  'flightPlanShared:v1',
  'fpClimbGoal',
  'fpClimbX',
  'fpOxygenAltFt:v1',
  'fpPpCollapsed',
  'fpPpSort',
  'fpResultExpanded',
  'fpm.massUnit',
  'landingAnalysisSize',
  'landingLanguageModeV4',
  'machineTranslate:v1',
  'mapPlannerForm:v1',
  'missionAircraftRegistry:v1',
  'missionAirports:v1',
  'missionCoreLastFamily:v1',
  'missionCoreLedger:legacyAbsent:v1',
  'missionCoreLedger:v2',
  'missionEditDraft:v1',
  'missionEstimateRoute:v1',
  'missionFmsFiles:v1',
  'missionGlobalReporting:v1',
  'missionGuide:v1',
  'missionMergeMap:v1',
  'missionRegistry:v1',
  'missionRegistryLastGo:v1',
  'missionRegistryScan:v1',
  'missionRegistryTableHeight:v1',
  'missionRegistryTidy:v1',
  'missionReportingConfig:v1',
  'missionReportingPeriod:v1',
  'missionReportingSource:v1',
  'missionRoutingSettings:v1',
  'missionSendKey:v1',
  'mobilePreview:v1',
  'mtAeroProblems:v1',
  'mtCacheMsg',
  'myAircraftNames:v1',
  'odvPlanning:v1',
  'odvPlanningView:v1',
  'pelicandromes-basemap',
  'pelicandromes-osm-v1',
  'perfAuditRuns',
  'perfNoServer',
  'perfProbe',
  'perfScaleProbe',
  'pilotMissionsView:v1',
  'plAllMsg',
  'plTypesDone',
  'plannerHandoff:v1',
  'repoNotifyOnce:v1',
  'repositoryDecor',
  'repositoryDesign',
  'repositoryLanguageMode',
  'siaAutoPdf:v1',
  'siaBaseInfo:v1',
  'siaDisplayProfiles',
  'siaDisplayProfiles:avant',
  'siaDisplayProfilesBase',
  'siaDuplicated:v1',
  'siaFromRegistry:v1',
  'siaMissionShared:planner',
  'siaMissionToCr:v1',
  'siaOutput',
  'siaZoneAliases',
  'siaZoneAliasesSeeded',
  'skeuoRegression:v1',
  'sog.launcher.seen',
  'sogDefaFlight',
  'sogFrame:relaunch',
  'sogIvao', // sessionStorage : la demande de connexion IVAO notée dans cet onglet avant le départ chez IVAO (app.js takeIvaoReturn) ; le geste vide aussi sessionStorage en entier
  'suiteBackupLog:v1',
  'suiteLevel:v1',
  'suiteSession:v1',
  'suiteSetup:v1',
  'suiteSetupState:v1',
  'suiteSources:v1',
  'suiteSyncDivergence:v1',
  'suiteUpdate:v1',
  'suiteVA:v1'
]);

/** Les préfixes de clés : tout ce qui commence ainsi est à la suite (le cadre et la lecture des données du dépôt). */
export const PREFIXES = Object.freeze(['sogFrame:', 'sogFrame-', 'githubData:', 'sog-frame-']);

/** Les noms EXACTS des bases IndexedDB de la suite. */
export const DATABASES = Object.freeze(['sogFrame', 'sogGithubData', 'defaIndex', 'missionCore', 'sia-map-parser', 'FlightPerfCache',
  'LandingPerformanceDashboardCache'
]);

/** Les caches de la suite (Cache Storage) : ce préfixe, SANS la famille d'essai. */
export const CACHE_PREFIX = 'sog-frame-';
export const CACHE_TEST = 'sog-frame-test-';

/** La dette bornée : les fichiers dont la clé de stockage est calculée (le cas K2314 les compte : la liste ne s'allonge pas). */
export const DEBT = Object.freeze([
  'apps/cpco/map_parser.html',
  'apps/cpco/mission_store.js',
  'apps/cpco/odv_orders.js',
  'apps/planner/map_planner.html',
  'apps/settings/premier_lancement.html',
  'frame/app.js',
  'frame/help/tutorial_start.js',
  'frame/lib/jobs_pill.js',
  'frame/lib/long_tasks.js',
  'frame/settings/backup.js', // la reprise écrit les clés d’un registre fermé (backup_registry.js), toutes effacées par ce reset : cas K3438
  'frame/settings/settings.js',
  'index.html',
  'modules/maps/lib/vertical_profile.js',
  'shared/aircraft_catalog.js',
  'shared/app_framework.js',
  'shared/assignments.js',
  'shared/atc_sessions.js',
  'shared/browser_store.js',
  'shared/carto/vertical_profile.js',
  'shared/column_resize.js',
  'shared/data_admin.js',
  'shared/defa_site.js',
  'shared/github_data.js',
  'shared/kit.js',
  'shared/maintenance_page.js',
  'shared/mission_core/aircraft.js',
  'shared/mission_core/assist.js',
  'shared/mission_core/core.js',
  'shared/mission_core/grid_edit.js',
  'shared/mission_core/ledger.js',
  'shared/mission_core/sheets.js',
  'shared/mission_order.js',
  'shared/mission_registry.js',
  'shared/mission_reporting_config.js',
  'shared/mission_table.js',
  'shared/my_flights.js',
  'shared/network_tracker.js',
  'shared/sia_base.js',
  'shared/suite_update.js',
  'shared/sync.js',
  'shared/table_resize.js'
]);

/** Cette clé de localStorage est-elle à la suite (registre) ? */
export const owned = key => KEYS.includes(key) || PREFIXES.some(p => String(key).startsWith(p));

/** Le cache est-il à la suite ? */
export const ownedCache = name => String(name).startsWith(CACHE_PREFIX) && !String(name).startsWith(CACHE_TEST);

const names = store => {
  const out = [];

  try {
    for (let i = 0; i < store.length; i++) out.push(store.key(i));
  } catch {
    /* un stockage fermé : rien à lire */
  }
  return out;
};

const deleteDb = (idb, name) => new Promise(res => {
  let r;

  try {
    r = idb.deleteDatabase(name);
  } catch {
    return res(false);
  }
  r.onsuccess = () => res(true);
  r.onerror = () => res(false);
  r.onblocked = () => res(false); // une connexion ouverte (un autre onglet) : pas effacée, le dire
});

/** Efface, pour la sorte `cls`, ce que le geste doit effacer. `env` : { localStorage, sessionStorage, indexedDB, caches, serviceWorker, root } (des doublures pour un cas).
 *  Rend { ok, ls, ss, dbs, caches, sw, failed: [noms] } : `ok` est faux si une partie n'a pas pu être effacée ; rien ne lève. */
export async function wipe(env, cls) {
  const all = cls === 'exclusive',
    res = {
      ok: true,
      ls: 0,
      ss: 0,
      dbs: [],
      caches: [],
      sw: 0,
      failed: []
    },
    fail = what => {
      res.ok = false;
      res.failed.push(what);
    };

  for (const [what, store] of [
      ['ls', env.localStorage],
      ['ss', env.sessionStorage]
    ]) {
    if (!store) continue;
    try {
      const ks = all ? names(store) : names(store).filter(owned);

      for (const k of ks) store.removeItem(k);
      res[what] = ks.length;
    } catch {
      fail(what === 'ls' ? 'localStorage' : 'sessionStorage');
    }
  }
  if (env.indexedDB) {
    let dbs = DATABASES;

    if (all && typeof env.indexedDB.databases === 'function') {
      const listed = await Promise.resolve(env.indexedDB.databases()).catch(() => null);

      dbs = listed ? [...new Set([...listed.map(d => d.name).filter(Boolean), ...DATABASES])] : DATABASES;
    }
    for (const n of dbs) {
      if (await deleteDb(env.indexedDB, n)) res.dbs.push(n);
      else fail('indexedDB:' + n);
    }
  }
  if (env.caches) {
    try {
      for (const n of (await env.caches.keys()).filter(n => all || ownedCache(n))) {
        if (await env.caches.delete(n)) res.caches.push(n);
        else fail('cache:' + n);
      }
    } catch {
      fail('caches');
    }
  }
  if (env.serviceWorker?.getRegistrations) {
    try {
      const scope = env.root ? new URL('frame/', env.root).href : '';

      for (const r of await env.serviceWorker.getRegistrations()) {
        // partagée : seulement le service worker de SON périmètre (…/frame/), jamais celui d'un autre site de la même origine
        if (all || (scope && r.scope === scope)) {
          if (await r.unregister()) res.sw++;
          else fail('serviceWorker');
        }
      }
    } catch {
      fail('serviceWorker');
    }
  }
  return res;
}

/** Le geste, dans l'ordre : refus hors ligne ou avec des envois en attente (rien n'est touché) ; fermeture des connexions ; effacement local ; l'oubli par le poste
 *  (seulement pour un appareil appairé) ; le rechargement SEULEMENT si les deux ont réussi.
 *  `o` : { env, loc, online, pending, paired, closeDb(), forget() → Promise<bool>, reload() }. Rend { state, ...détail } avec state :
 *  'offline' | 'pending' | 'blocked' (une base n'a pas pu être effacée) | 'forget-failed' (l'appareil est vidé, le poste n'a pas été joint) | 'done'. */
export async function resetDevice(o) {
  if (o.online === false) return {
    state: 'offline'
  };
  const pending = Number(await Promise.resolve(o.pending?.()).catch(() => 0)) || 0;

  if (pending > 0) return {
    state: 'pending',
    n: pending
  };
  const cls = originClass(o.loc);

  await Promise.resolve(o.closeDb?.()).catch(() => null);
  const w = await wipe(o.env, cls);

  if (!w.ok) return {
    state: 'blocked',
    cls,
    ...w
  };
  if (o.paired) {
    const sent = await Promise.resolve(o.forget?.()).catch(() => false);

    if (sent !== true) return {
      state: 'forget-failed',
      cls,
      ...w
    };
  }
  o.reload?.();
  return {
    state: 'done',
    cls,
    ...w
  };
}
