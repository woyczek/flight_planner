/* SiaBase — base SIA analysée, commune au studio cartographique (apps/cpco/map_parser.html) et à
 * Paramètres › Maintenance › Données aéronautiques. Un seul code pour :
 *   - la lecture du dossier SIA (data/sia) : cycle AIRAC le plus récent, AIXM 4.5 (espaces R/D/P/CTR/TMA…, aérodromes,
 *     balises, obstacles), XML_SIA (contours de tous les autres espaces), villes, fond de carte, mora.csv, axes ENR 5.7 ;
 *   - le cache IndexedDB « sia-map-parser » (magasin cache, clé base) : lecture, écriture, mise à jour partielle, purge ;
 *   - le résumé léger siaBaseInfo:v1 (cycle, date, nombres : pastille AIRAC de l'en-tête, Maintenance) ;
 *   - la grille MORA : calcul complet (relief Terrarium + sommets OSM + obstacles) et recalcul simple (obstacles d'un
 *     nouveau cycle, relief du mora.csv existant), notation « 3⁵ », CSV ;
 *   - le bloc d'interface « Base de données SIA » (dossier, relire, purger, messages, inventaire), monté à l'identique
 *     dans les deux pages : SiaBase.panel(host, { onLoaded }) ;
 *   - la base publiée dans le dépôt des données : un poste avec lanceur qui reconstruit la base l'écrit aussi, zone par
 *     zone, dans data/sia/base/<zone>/<cycle>.json (villes : data/sia/base/cities.json), envoyée par « Synchroniser » ;
 *     en mode GitHub (appli sans lanceur), get() lit ces fichiers, les recolle et garde la base dans ce navigateur.
 * Dépendances facultatives : window.SiaAero.parseAixm (shared/carto/aero_symbols.js : aérodromes, balises) ; window.FileAccess
 * (dossiers mémorisés) ; window.Airac (cycles). Valeurs MORA calculées, non certifiées.
 */
(() => {
  'use strict'; // références partagées gelées par le cadre (802e6856f) : une mutation échoue avec une erreur, jamais en silence
  const DB = 'sia-map-parser',
    STORE = 'cache',
    KEY = 'base',
    // villes (GeoNames, ≈ 70 000 entrées) rangées sous leur propre clé : la base se désérialise sans elles à chaque
    // ouverture de page (≈ 200 ms de moins), les cartes qui en ont besoin les lisent par SiaBase.cities()
    KEY_CITIES = 'cities',
    INFO = 'siaBaseInfo:v1',
    PREV = 'siaBaseInfo:prev',
    INPUTS = 'siaBaseInputs:v1', // empreinte des fichiers et réglages lus par la dernière relecture (inputsOf)
    FOLDER_NAME = 'siaFolderName';
  /** Version du format de la base mémorisée : une base d'une autre version est ignorée (à relire). */
  const COMPAT =
    14; // plus ancien format encore utilisable tel quel (15 n'ajoute que aero.vrp ; 17 à 21 ne changent pas le format : une base 14 à 20 se lit, signalée « outdated »)
  const VERSION =
    38; // 38: write the `nature` of an openAIP aerodrome (closed `ferme`, `planeur`, `ulm`, `hydro`, `piste`, `altiport`: `AeroSources.AERO_NATURE`) in `aerodromes.json` and as the last column of `aeroindex.json`; the SIA publishes none and stays the authority (an aerodrome it publishes lends none to the openAIP twin: `AeroSources.merge`), so the zones built before have none: read again, from the airport layer already on the station. 37: write `magvar.json`, the grid of the magnetic declination of the zone (cells of 1°, the published declination of the aerodromes brought to the date of the cycle, interpolated where there is no aerodrome), and read an aerodrome without `valMagVar` as null, never 0 (SOG-0928; the zones built before have no grid: read again). 36: keep the openAIP polygons published without a kind (OTHER) and classed A to E, without doubling a named controlled airspace of the same outline and floor; rebuild the zones that hold an openAIP airspace file. 35: write the publisher of an airspace when the name of its file designates it (`publisher`, SOG-0789); it arrives with the next cycle. 34: keep the remarks of the GeoJSON airspaces (NAV CANADA, UK Military AIP) and write their published limits like every limit; rebuild the zones that hold those files. 33: preserve official AIXM 5.1 volume designators and join SIA bounds/hours/notes; rebuild affected zones. 32: preserve published GeoJSON airway directions and directional altitude restrictions through build/export; rebuild affected zones. 31 : les espaces SANS surface propre qui prennent la projection horizontale d'un autre (la UIR de Londres, celle de la FIR : un renvoi par identifiant, borné) et les zones de route libre (« EGTT FRA WEST », type FRA) du fichier AIXM d'un État (SOG-0513 lot C : le moteur teste un direct contre l'espace « au-dessus de FL245, hors de la route libre ») ; 30 : les terrains de l'Allemagne à indicatif OACI (AD, HP, LS) et leurs pistes (jeux « ED AirportHeliport » et « ED Runway » de la DFS, lus l'un après l'autre avec une table commune) ; les espaces de l'Allemagne lus dans le jeu « ED Airspace StrokedBorders » de la DFS (CTR, TMA par ses gradins, R, D, RMZ, TMZ, ATZ ; AeroSources.aixm5 avec source « dfs », les gradins d'un même fichier ne se dédoublonnent pas entre eux ; la DFS passe avant openAIP, qui reste le repli) : la zone de est à reconstruire ; 29 : le nom usuel (uname) des espaces R / D / P de France (XML_SIA NomUsuel, joint par territoire + type + nom à l'AIXM), les horaires (hours) et remarques (rem) des fichiers GeoJSON (FAA / NAV CANADA : TIMESOFUSE ; openAIP : ses vrais horaires, jamais le « 00:00-00:00 » par défaut, et ses remarques) ; 28 : les ILS, LOC, GLS et MLS des fichiers AIXM 5.1 (NATS, ENAIRE) comme balises `ILS` (id, name « EGLL 27L », freq, ad, rwy, bearing, dme ; loc / sys quand ce n'est pas un ILS complet), au lieu d'être sautés (avant : la France seule avait des ILS) ; 27 : le genre du terrain (type : AD, AH, HP, MIL) dans l'index léger des terrains, et la plus longue piste en dur (hardLen) des terrains AIXM 5.1 (NATS, ENAIRE : la longueur nominale des pistes à revêtement dur) ; 26 : les FIR et UIR des sources qui les portent (openAIP, AIXM 5.1 ; avant : la France seulement), contours simplifiés à 0,01° ; 25 : longueur de la plus longue piste en dur (hardLen) dans l'index léger des terrains (aeroindex), pour proposer les principaux terrains d'un pays ; 24 : horaires (hours) et remarques (rem) d'AIP des espaces, tels que la source les publie (SIA : txtRmkWorkHr, Timsh, txtRmk ; AIXM 5.1 : notes), les zones construites avant n'en ont pas ; 23 : les extrémités d'un tronçon AIXM 5.1 sans point dans le fichier (DFS) sont nommées par la référence et placées par la courbe du tronçon ; 22 : sens des voies aériennes (dir : F, B ou FB, d'après le SIA, NATS / ENAIRE et X-Plane ; absent : la source ne le dit pas ; les zones construites avant n'ont pas dir) ; 13 : gestionnaire (admin) et mode d'activation (act) des espaces AIXM ; 14 : voies aériennes (aero.airways) ; 15 : points de report VFR (aero.vrp) ; 16 : sources (src) et données d'autres pays (shared/aero_sources.js) ; 17 : un seul point de report VFR par point (le jumeau nu d'openAIP n'est plus ajouté à celui du SIA, AeroSources.merge) ; 18 : limites des espaces OpenAir d'X-Plane en pieds (le M de « MSL » n'est plus des mètres, AeroSources.openair : les zones construites avant sont à reconstruire) ; 19 : secteurs d'une même famille qui se recouvrent avec des planchers différents, signalés (ovl sur les espaces, overlaps dans le meta de la zone ; les zones construites avant n'ont ni l'un ni l'autre) ; 20 : pistes des terrains d'openAIP (bearing, hardLen, water, runways) et magVar, comme le SIA les donne à la France (AeroSources.geojson ; les zones construites avant ne les ont pas) ; 21 : un espace de classe E plafonné au plancher de la classe A de son État (États-Unis, Canada : 17 999 ft AMSL au lieu du « FL 600 » d'openAIP), capped: 'classA'
  const SCRIPT_URL = document.currentScript?.src || location.href;
  /** URL d'un fichier de l'application (chemin depuis la racine : « shared/carto/… »). */
  const appUrl = path => new URL('../' + path, SCRIPT_URL).href;
  /** Lecteurs et réglages des autres sources (shared/aero_sources.js), chargés à la demande ; null s'ils manquent. */
  let aeroLoad = null;
  /** Promesse unique (gardée dans aeroLoad) de window.AeroSources : injecte aero_sources.js au premier appel ; null si échec. */
  const needAero = () => aeroLoad ||= window.AeroSources ? Promise.resolve(window.AeroSources) : new Promise(res => {
    const sc = document.createElement('script');
    sc.src = new URL('aero_sources.js?v=0', SCRIPT_URL).href;
    sc.onload = () => res(window.AeroSources || null);
    sc.onerror = () => res(null);
    document.head.append(sc);
  });
  /** Zones de données (shared/aero_zones.js et leurs contours, shared/carto/aero_zones_geo.js), chargées à la demande ;
   *  null si elles manquent (tout est lu, comme avant les zones). */
  let zonesLoad = null;
  /** Injecte un script (chemin relatif à sia_base.js) ; promesse résolue à vrai une fois chargé, faux en cas d'erreur. */
  const loadScript = src => new Promise(res => {
    const sc = document.createElement('script');
    sc.src = new URL(src, SCRIPT_URL).href;
    sc.onload = () => res(true);
    sc.onerror = () => res(false);
    document.head.append(sc);
  });
  /** Promesse unique (gardée dans zonesLoad) de window.AeroZones : charge si besoin les contours puis aero_zones.js. */
  const needZones = () => zonesLoad ||= (async () => {
    if (!window.AERO_ZONES_GEO) await loadScript('carto/aero_zones_geo.js?v=0');
    if (!window.AeroZones) await loadScript('aero_zones.js?v=0');
    return window.AeroZones || null;
  })();
  /** Sous-dossiers du dossier SIA par source (fichiers d'autres pays rangés à part) ; zones/<zone>/ : fichiers déposés
   *  à la main (NATS…). */
  const SOURCE_DIRS = ['aixm5', 'geojson', 'openaip'];

  // ===================================================================== cache IndexedDB
  /** Base IndexedDB ; create = false : null si elle n'existe pas encore (rien n'est créé). */
  function openDb({
    create = true
  } = {}) {
    return new Promise((resolve, reject) => {
      let r;
      try {
        r = indexedDB.open(DB, 1);
      } catch {
        return resolve(null);
      }
      const guard = setTimeout(() => reject(new Error(
        'La base du navigateur (IndexedDB) ne répond pas : fermer les autres onglets du studio et de Paramètres, puis relancer.'
      )), 15000);
      /** Enveloppe resolve / reject : arrête la minuterie de garde (15 s) avant d'appeler f. */
      const done = f => (...a) => {
        clearTimeout(guard);
        f(...a);
      };
      resolve = done(resolve);
      reject = done(reject);
      r.onblocked = () => reject(new Error(
        'La base du navigateur est bloquée par un autre onglet : fermer les autres onglets du studio et de Paramètres, puis relancer.'
      ));
      /** Base absente : crée le magasin, ou, sans create, annule la création et rend null. */
      r.onupgradeneeded = () => {
        if (create) r.result.createObjectStore(STORE);
        else {
          r.transaction.abort();
          resolve(null);
        }
      };
      /** Rend la base ouverte, ou null (base refermée) si elle n'a pas le magasin cache. */
      r.onsuccess = () => {
        const db = r.result;
        if (!db.objectStoreNames.contains(STORE)) {
          db.close();
          return resolve(null);
        }
        resolve(db);
      };
      r.onerror = () => resolve(null);
    });
  }

  /** Transaction sur le magasin cache : run(magasin) lance la requête ; promesse du résultat de cette requête à la fin
   *  de la transaction. Ferme db dans tous les cas. */
  function tx(db, mode, run) {
    return new Promise((resolve, reject) => {
      const t = db.transaction(STORE, mode),
        q = run(t.objectStore(STORE));
      t.oncomplete = () => {
        db.close();
        resolve(q?.result);
      };
      t.onerror = () => {
        db.close();
        reject(t.error);
      };
    });
  }
  /** Base mémorisée (objet complet) ; null si absente. any = true : même d'une autre version du format. Mode GitHub : la
   *  base publiée dans le dépôt des données est lue d'abord (attendue à la première ouverture, ensuite contrôlée en
   *  arrière-plan : ghSync). */
  async function get(opts = {}) {
    if (ghOn()) await ghReady();
    return getLocal(opts);
  }
  /** Base mémorisée dans ce navigateur, sans lecture du dépôt (voir get). */
  async function getLocal({
    any = false
  } = {}) {
    const db = await openDb({
      create: false
    });
    if (!db) return null;
    const b = await tx(db, 'readonly', s => s.get(KEY)).catch(() => null);
    // base d'avant la séparation des villes (b.cities) : gardée telle quelle pour cette ouverture, villes rangées à part
    // en arrière-plan pour que la prochaine ouverture n'ait plus à les désérialiser
    if (b && Array.isArray(b.cities)) splitCitiesLater(b);
    // format antérieur compatible (COMPAT…VERSION) : utilisable, seules manquent les données ajoutées depuis (b.outdated)
    if (b && !any && b.parserVersion >= COMPAT && b.parserVersion < VERSION) b.outdated = true;
    return b && (any || (b.parserVersion >= COMPAT && b.parserVersion <= VERSION)) ? b : null;
  }
  /** Mémorise la base (et son résumé siaBaseInfo:v1). Une base nouvellement lue (cachedAt différent) garde le résumé de la
   *  précédente (siaBaseInfo:prev) pour la comparaison des deux bases (Maintenance, étape 5), quelle que soit la page qui relit.
   *  inputs : empreinte des entrées (rebuild) ; sans elle, l'empreinte est oubliée (base d'une autre origine : la prochaine
   *  mise en place relira), sauf keepInputs (patch : même base, quelques champs changés). */
  async function put(base, {
    inputs = null,
    keepInputs = false
  } = {}) {
    const old = await getLocal({
      any: true
    });
    if (old && old.cachedAt !== base.cachedAt) {
      try {
        localStorage.setItem(PREV, JSON.stringify({
          ...summarize(old),
          storedAt: new Date().toISOString()
        }));
      } catch {
        /* quota */
      }
    }
    const db = await openDb();
    if (!db) throw new Error('IndexedDB indisponible');
    const {
      cities: villes,
      ...rest
    } = base;
    await tx(db, 'readwrite', s => {
      if (Array.isArray(villes)) s.put(villes, KEY_CITIES);
      return s.put({
        ...rest,
        citiesCount: Array.isArray(villes) ? villes.length : rest.citiesCount || 0,
        parserVersion: VERSION
      }, KEY);
    });
    if (Array.isArray(villes)) citiesCache = villes;
    remember(summarize(base));
    if (!keepInputs) storeInputs(inputs);
    try {
      if (base.folderName) localStorage.setItem(FOLDER_NAME, base.folderName);
    } catch {
      /* quota */
    }
  }
  /** Met à jour des champs de la base mémorisée (ex. moraCells après un recalcul) ; faux si elle est absente. */
  let citiesCache = null, // villes lues une fois par page
    splitting = false; // migration en cours (base d'avant la séparation)
  /** Range à part, en arrière-plan, les villes d'une base d'avant la séparation (une seule fois par page). */
  function splitCitiesLater(b) {
    if (splitting) return;
    splitting = true;
    setTimeout(async () => {
      try {
        const db = await openDb({
          create: false
        });
        if (!db) return;
        const {
          cities: villes,
          ...rest
        } = b;
        await tx(db, 'readwrite', s => {
          s.put(villes, KEY_CITIES);
          return s.put({
            ...rest,
            citiesCount: villes.length
          }, KEY);
        });
        citiesCache = villes;
      } catch {
        /* base relue plus tard : la séparation se refera */
      }
    }, 3000);
  }
  /** Villes de la base (GeoNames), lues à part et une seule fois par page ; [] sans base ni villes. */
  let citiesLoading = null;
  async function cities() {
    if (citiesCache) return citiesCache;
    return citiesLoading ||= (async () => {
      const db = await openDb({
        create: false
      });
      if (!db) return [];
      const c = await tx(db, 'readonly', s => s.get(KEY_CITIES)).catch(() => null);
      if (Array.isArray(c) && c.length) return citiesCache = c;
      // base d'avant la séparation : ses villes
      const b = await getLocal({
        any: true
      });
      if (Array.isArray(b?.cities) && b.cities.length) return citiesCache = b.cities;
      if (!b) return citiesCache = [];
      // base sans villes (villes_geonames.csv introuvable à sa construction : générateur sans villes pour les points
      // tournants, studio sans libellés) : fichier relu et rangé avec la base, sans la reconstruire ; échec : adresse et
      // raison en notification
      let why = '';
      const f = await appAsset('villes_geonames.csv');
      if (f) try {
        const v = parseCities(await f.text());
        if (v.length) {
          await tx(await openDb(), 'readwrite', s => s.put(v, KEY_CITIES)); // tx referme la base : rouverte
          await patch({
            citiesCount: v.length
          }).catch(() => {});
          return citiesCache = v;
        }
        why = L(['fichier vide', 'empty file', 'leere Datei', 'archivo vacío']);
      } catch (e) {
        why = e?.message || String(e);
      }
      window.AppFramework?.notify?.(L([
        'Villes indisponibles (points tournants, libellés des cartes) : villes_geonames.csv non lu — {w}.',
        'Cities unavailable (turning points, map labels): villes_geonames.csv not read — {w}.',
        'Städte nicht verfügbar (Wendepunkte, Kartenbeschriftungen): villes_geonames.csv nicht gelesen — {w}.',
        'Ciudades no disponibles (puntos de viraje, rótulos de los mapas): villes_geonames.csv no leído — {w}.'
      ]).replace('{w}', why || appAssetWhy || '?'), 'warn', {
        once: true
      });
      return citiesCache = [];
    })();
  }
  // touched : fichiers du dossier SIA réécrits avec ce changement (« mora.csv »…) : leur empreinte suit, la base en tient
  // déjà compte (sans cela, la mise en place suivante relirait tout pour rien)
  async function patch(fields, {
    touched = []
  } = {}) {
    const b = await getLocal({
      any: true
    });
    if (!b) return false;
    await put({
      ...b,
      ...fields
    }, {
      keepInputs: true
    });
    if (touched.length) await touchInputs(touched);
    return true;
  }
  /** Purge : vide le magasin (jamais bloqué par un onglet ouvert, contrairement à deleteDatabase) et oublie le résumé. */
  async function purge() {
    const had = !!(await getLocal({
      any: true
    }));
    ghRun = null; // mode GitHub : la base publiée sera relue
    try {
      localStorage.removeItem(GH_MARK);
    } catch {
      /* stockage indisponible */
    }
    const db = await openDb({
      create: false
    });
    if (db) await tx(db, 'readwrite', s => s.clear()).catch(() => {});
    storeInputs(null);
    try {
      localStorage.removeItem(INFO);
    } catch {
      /* stockage indisponible */
    }
    window.dispatchEvent(new CustomEvent('sia-base-change', {
      detail: {
        purged: true
      }
    }));
    return had;
  }

  // ===================================================================== résumé (siaBaseInfo:v1)
  const cycleDate = b => b?.airac || (b?.xmlInventoryData || []).map(x => /(\d{4}-\d{2}-\d{2})/.exec(x.name)?.[1]).filter(Boolean).sort()
    .pop() || '';
  /** Résumé d'une base : cycle, date, fichiers, nombres (par type d'espace), noms d'espaces (comparaison de deux bases). */
  function summarize(b) {
    if (!b) return null;
    const types = {};
    for (const a of b.airspaces || []) types[a.type || '?'] = (types[a.type || '?'] || 0) + 1;
    const aero = b.aero || {},
      count = v => Array.isArray(v) ? v.length : v && typeof v === 'object' ? Object.keys(v).length : 0;
    return {
      parserVersion: b.parserVersion ?? VERSION,
      folderName: b.folderName || '',
      cachedAt: b.cachedAt || 0,
      airac: cycleDate(b),
      mixed: false,
      cycles: cycleDate(b) ? [cycleDate(b)] : [],
      files: (b.xmlInventoryData || []).map(x => ({
        name: x.name,
        role: x.role,
        mb: x.mb
      })),
      counts: {
        airspaces: (b.airspaces || []).length,
        byType: types,
        aerodromes: count(aero.aerodromes),
        navaids: count(aero.navaids || aero.navaid),
        cities: Array.isArray(b.cities) ? b.cities.length : b.citiesCount || 0,
        mora: (b.moraCells || []).length,
        obstacleCells: Object.keys(b.obstacleMax || {}).length
      },
      names: (b.airspaces || []).map(a => `${a.type || '?'}|${a.name || a.key || ''}`)
    };
  }
  /** Résumé léger mémorisé (siaBaseInfo:v1) : { airac, cachedAt, folderName, counts, checkedAt } ; lu par toutes les pages. */
  const info = () => {
    try {
      return JSON.parse(localStorage.getItem(INFO) || 'null');
    } catch {
      return null;
    }
  };
  /** Résumé de la base précédente (gardé à chaque nouvelle lecture) ; null si aucune. */
  const previous = () => {
    try {
      return JSON.parse(localStorage.getItem(PREV) || 'null');
    } catch {
      return null;
    }
  };

  /** Écrit le résumé s (sans byType) dans siaBaseInfo:v1 avec checkedAt, puis émet « sia-base-change » ; rien s'il est
   *  inchangé. */
  function remember(s) {
    if (!s) return;
    const next = {
      airac: s.airac,
      mixed: s.mixed,
      cachedAt: s.cachedAt,
      folderName: s.folderName,
      counts: {
        ...s.counts,
        byType: undefined
      }
    };
    // résumé inchangé : pas de réécriture (chaque écriture réveille les autres onglets, événement storage)
    const cur = info();
    if (cur && JSON.stringify([cur.airac, cur.mixed, cur.cachedAt, cur.folderName, cur.counts]) === JSON.stringify([next.airac, next
        .mixed, next.cachedAt, next.folderName, JSON.parse(JSON.stringify(next.counts))
      ])) return;
    try {
      localStorage.setItem(INFO, JSON.stringify({
        ...next,
        checkedAt: new Date().toISOString()
      }));
    } catch {
      /* quota */
    }
    window.dispatchEvent(new CustomEvent('sia-base-change', {
      detail: {
        summary: s
      }
    }));
  }
  /** Résumé de la base mémorisée (et mise à jour de siaBaseInfo:v1). */
  async function summary() {
    const s = summarize(await get());
    if (s) remember(s);
    return s;
  }

  // ===================================================================== CSV
  /** Lignes d'un CSV (virgule, guillemets doubles, BOM ignoré) ; lignes vides écartées. */
  function csvRows(text) {
    const rows = [];
    let row = [],
      field = '',
      q = false;
    const s = String(text).replace(/^﻿/, '');
    for (let i = 0; i < s.length; i++) {
      const ch = s[i];
      if (q) {
        if (ch === '"') {
          if (s[i + 1] === '"') {
            field += '"';
            i++;
          } else q = false;
        } else field += ch;
        continue;
      }
      if (ch === '"') q = true;
      else if (ch === ',') {
        row.push(field);
        field = '';
      } else if (ch === '\n') {
        row.push(field.replace(/\r$/, ''));
        rows.push(row);
        row = [];
        field = '';
      } else field += ch;
    }
    if (field !== '' || row.length) {
      row.push(field.replace(/\r$/, ''));
      rows.push(row);
    }
    return rows.filter(r => r.some(c => c !== ''));
  }
  /** Champ CSV : entre guillemets (guillemets doublés) s'il contient une virgule, un guillemet ou un saut de ligne. */
  const csvField = v => {
    const s = String(v ?? '');
    return /[",\r\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  };
  /** Villes (name, lat, lon, population). */
  function parseCities(text) {
    const rows = csvRows(text),
      h = (rows.shift() || []).map(x => x.trim().toLowerCase()),
      ix = n => h.indexOf(n);
    if (['name', 'lat', 'lon', 'population'].some(n => ix(n) < 0)) throw new Error(
      'CSV villes : colonnes name,lat,lon,population requises.');
    // cc : pays de GeoNames (colonne country, en minuscules) — range la ville dans la zone de son pays à la publication
    // (tools/check_cities.py : les contours simplifiés en rangent mal près des frontières et sur les îles)
    return rows.filter(c => c.length >= h.length).map(c => ({
        name: c[ix('name')],
        lat: +c[ix('lat')],
        lon: +c[ix('lon')],
        population: +c[ix('population')],
        ...(ix('country') >= 0 && c[ix('country')] ? {
          cc: c[ix('country')].trim().toLowerCase()
        } : {})
      }))
      .filter(c => c.name && Number.isFinite(c.lat) && Number.isFinite(c.lon) && Number.isFinite(c.population));
  }

  // ===================================================================== MORA
  const sup = s => String(s).replace(/[0-9]/g, d => '⁰¹²³⁴⁵⁶⁷⁸⁹' [+d]);
  /** Notation OACI « 3⁵ » (3500 ft). */
  const moraLabel = ft => {
    const h = Math.round(ft / 100);
    return Math.floor(h / 10) + sup(h % 10);
  };
  /** MORA (ft) d'une cellule : point le plus haut + 1000 ft (2000 ft au-delà de 5000 ft), à la centaine supérieure. */
  const moraOf = top => Math.ceil((top + (top > 5000 ? 2000 : 1000)) / 100) * 100;
  /** MORA (ft) d'une cellule lue (moraFt, sinon notation « 3⁵ »). */
  const moraFtOf = c => c.moraFt ?? +String(c.mora).replace(/[⁰¹²³⁴⁵⁶⁷⁸⁹]/g, d => '⁰¹²³⁴⁵⁶⁷⁸⁹'.indexOf(d)) * 100;
  /** Cellules d'un mora.csv (lat, lon, mora, mora_ft, lat_step, lon_step) ; une par position. */
  function parseMora(text) {
    const rows = csvRows(text),
      h = (rows.shift() || []).map(x => x.trim().toLowerCase()),
      ix = n => h.indexOf(n);
    if (['lat', 'lon', 'mora'].some(n => ix(n) < 0)) throw new Error('MORA CSV : colonnes lat,lon,mora requises.');
    const unique = new Map;
    for (const c of rows) {
      const cell = {
        lat: +c[ix('lat')],
        lon: +c[ix('lon')],
        mora: c[ix('mora')],
        moraFt: ix('mora_ft') >= 0 ? +c[ix('mora_ft')] : null,
        latStep: ix('lat_step') >= 0 ? (+c[ix('lat_step')] || 1) : 1,
        lonStep: ix('lon_step') >= 0 ? (+c[ix('lon_step')] || 1) : 1,
        // gardés pour une réécriture (calcul d'une zone, MORA d'X-Plane) : sans eux, les autres cases perdaient leur
        // relief (recalcul simple impossible ensuite) et leur source
        terrainFt: ix('terrain_ft') >= 0 && c[ix('terrain_ft')] !== '' ? +c[ix('terrain_ft')] : null,
        obstacleFt: ix('obstacle_ft') >= 0 && c[ix('obstacle_ft')] !== '' ? +c[ix('obstacle_ft')] : null,
        source: ix('source') >= 0 ? c[ix('source')] || '' : ''
      };
      if (Number.isFinite(cell.lat) && Number.isFinite(cell.lon) && cell.mora && !unique.has(cell.lat + '|' + cell.lon)) unique.set(cell
        .lat + '|' + cell.lon, cell);
    }
    return [...unique.values()];
  }
  /** Cycle des obstacles d'un mora.csv (mention « obstacles AIRAC … » de la colonne source) ; '' si inconnu. */
  const moraCycle = text => /obstacles AIRAC (\d{4}-\d{2}-\d{2})/.exec(String(text || ''))?.[1] || '';
  const MORA_SOURCE = 'Calculée : relief Terrarium (AWS Terrain Tiles) + sommets OSM + obstacles AIXM SIA — non certifiée';
  /** mora.csv d'une grille calculée (computeMoraGrid). */
  function moraCsv(cells, {
    airac = ''
  } = {}) {
    const source = MORA_SOURCE + (cells.peaksOk === false ? ' (sommets OSM indisponibles : relief majoré de 100 m)' : '') + (airac ?
      ` — obstacles AIRAC ${airac}` : '');
    return '﻿' + ['lat,lon,mora,mora_ft,lat_step,lon_step,terrain_ft,obstacle_ft,source',
      // source propre à la case (relue de mora.csv, MORA d'X-Plane) gardée ; sinon celle du calcul
      ...cells.map(m => [m.lat.toFixed(1), m.lon.toFixed(1), m.mora, m.moraFt, 1, 1, m.terrainFt ?? '', m.obstacleFt ?? '', m
        .keepSource && m.source ? m.source : source
      ].map(csvField).join(','))
    ].join('\r\n') + '\r\n';
  }
  /** Recalcul simple : obstacles obstacleMax ({ 'lat|lon' : ft }) d'un nouveau cycle, relief (terrain_ft) du mora.csv existant.
   *  { csv, cells, changes: [{ lat, lon, before, after, obstacleBefore, obstacleAfter }], skipped }. */
  function moraFromObstacles(text, obstacleMax, cycle) {
    const rows = csvRows(text),
      head = (rows.shift() || []).map(h => h.trim().toLowerCase()),
      ix = n => head.indexOf(n);
    if (['lat', 'lon', 'mora_ft', 'terrain_ft'].some(n => ix(n) < 0)) throw new Error(
      'mora.csv : colonnes lat, lon, mora_ft, terrain_ft requises (fichier produit par le calcul complet).');
    if (ix('obstacle_ft') < 0) head.push('obstacle_ft');
    if (ix('source') < 0) head.push('source');
    const changes = [],
      cells = [],
      tag = cycle ? ` — obstacles AIRAC ${cycle} (recalcul simple)` : '';
    let skipped = 0;
    const out = rows.map(r => {
      const lat = +r[ix('lat')],
        lon = +r[ix('lon')],
        terrain = +r[ix('terrain_ft')];
      if (!Number.isFinite(lat) || !Number.isFinite(lon) || !Number.isFinite(terrain)) {
        skipped++;
        return r;
      }
      const key = Math.floor(lat) + '|' + Math.floor(lon),
        obstBefore = Math.round(+(r[ix('obstacle_ft')] || 0) || 0),
        obst = Math.round(obstacleMax?.[key] || 0),
        before = +r[ix('mora_ft')],
        after = moraOf(Math.max(terrain, obst));
      if (after !== before || obst !== obstBefore) changes.push({
        lat,
        lon,
        before,
        after,
        obstacleBefore: obstBefore,
        obstacleAfter: obst
      });
      const line = head.map((h, i) => r[i] ?? '');
      line[head.indexOf('mora')] = moraLabel(after);
      line[head.indexOf('mora_ft')] = after;
      line[head.indexOf('obstacle_ft')] = obst;
      line[head.indexOf('source')] = String(line[head.indexOf('source')] || '').replace(
        / — obstacles AIRAC [\d-]+( \(recalcul simple\))?$/, '') + tag;
      cells.push({
        lat,
        lon,
        mora: moraLabel(after),
        moraFt: after,
        latStep: +r[ix('lat_step')] || 1,
        lonStep: +r[ix('lon_step')] || 1
      });
      return line;
    });
    return {
      csv: '﻿' + [head.join(','), ...out.map(r => r.map(csvField).join(','))].join('\r\n') + '\r\n',
      cells,
      changes,
      skipped
    };
  }
  // Calcul complet : cellule de 1° × 1°, point le plus haut — relief (tuiles Terrarium z9 puis z12, SRTM / GMTED…),
  // sommet OSM ou obstacle de l'AIXM SIA — + 1000 ft (2000 ft au-delà de 5000 ft), centaine supérieure. Réseau requis.
  async function terrariumTile(z, x, y) {
    const r = await fetch(`https://s3.amazonaws.com/elevation-tiles-prod/terrarium/${z}/${x}/${y}.png`);
    if (!r.ok) throw new Error(`Tuile de relief ${z}/${x}/${y} : ${r.status}`);
    const img = await createImageBitmap(await r.blob()),
      c = new OffscreenCanvas(256, 256),
      g = c.getContext('2d');
    g.drawImage(img, 0, 0);
    return despike(g.getImageData(0, 0, 256, 256).data);
  }

  /** Altitudes (m) d'une tuile Terrarium ; pixel parasite → NaN. Les tuiles portent des pixels isolés faux (trous de la
   *  source mal comblés : 5 389 m au bord de mer à La Réunion) : un pixel qui dépasse de plus de SPIKE_M la médiane de ses
   *  voisins est écarté. Relevé : un vrai sommet ne dépasse cette médiane que de 390 m au plus en z9, 70 m en z12
   *  (Mont Blanc, Cervin, Dru, Ossau, Piton des Neiges) ; les parasites, de 2 000 à 5 400 m. */
  const SPIKE_M = 1000;

  /** Décode les pixels RVBA d'une tuile Terrarium en Float32Array de 256 × 256 altitudes (m), pics parasites à NaN. */
  function despike(d) {
    const h = new Float32Array(65536),
      out = new Float32Array(65536),
      nb = [];
    for (let i = 0; i < 65536; i++) h[i] = d[i * 4] * 256 + d[i * 4 + 1] + d[i * 4 + 2] / 256 - 32768;
    for (let py = 0; py < 256; py++)
      for (let px = 0; px < 256; px++) {
        nb.length = 0;
        for (let b = -1; b <= 1; b++)
          for (let a = -1; a <= 1; a++)
            if ((a || b) && px + a >= 0 && px + a < 256 && py + b >= 0 && py + b < 256) nb.push(h[(py + b) * 256 + px + a]);
        nb.sort((u, v) => u - v);
        const i = py * 256 + px;
        out[i] = h[i] - nb[nb.length >> 1] > SPIKE_M ? NaN : h[i];
      }
    return out;
  }

  /** Parcourt les altitudes d de la tuile z/x/y : visit(lat, lon, h) pour chaque pixel valide (non NaN) dont le centre
   *  tombe dans box { s, n, w, e }. */
  function scanTile(d, z, x, y, box, visit) {
    for (let py = 0; py < 256; py++) {
      const k = Math.PI - 2 * Math.PI * (y + (py + .5) / 256) / 2 ** z,
        lat = 180 / Math.PI * Math.atan(Math.sinh(k));
      if (lat < box.s || lat >= box.n) continue;
      for (let px = 0; px < 256; px++) {
        const lon = (x + (px + .5) / 256) / 2 ** z * 360 - 180;
        if (lon < box.w || lon >= box.e) continue;
        const h = d[py * 256 + px];
        if (h === h) visit(lat, lon, h);
      }
    }
  }
  /** Grille MORA complète sur l'emprise { s, n, w, e } ; obstacleMax : obstacles par cellule (base SIA). progress(done, total, étape). */
  /** Théâtres couverts par la grille MORA (cellules de 1° × 1°) : métropole et Corse, puis outre-mer. */
  const MORA_ZONES = [{
    name: 'métropole',
    s: 41,
    n: 51,
    w: -5,
    e: 10
  }, {
    name: 'Antilles',
    s: 14,
    n: 17,
    w: -62,
    e: -60
  }, {
    name: 'Guyane',
    s: 2,
    n: 6,
    w: -55,
    e: -51
  }, {
    name: 'Saint-Pierre-et-Miquelon',
    s: 46,
    n: 48,
    w: -57,
    e: -56
  }, {
    name: 'Réunion',
    s: -22,
    n: -20,
    w: 55,
    e: 56
  }, {
    name: 'Mayotte',
    s: -14,
    n: -12,
    w: 44,
    e: 46
  }, {
    name: 'Nouvelle-Calédonie',
    s: -23,
    n: -19,
    w: 163,
    e: 169
  }, {
    name: 'Polynésie (îles de la Société)',
    s: -18,
    n: -16,
    w: -152,
    e: -148
  }, {
    name: 'Wallis-et-Futuna',
    s: -15,
    n: -13,
    w: -179,
    e: -176
  }];
  /** Emprises MORA des missions situées hors des théâtres couverts (missions du registre : points de leur route
   *  probable) : degrés entiers, marge d'un demi-degré, emprises qui se recouvrent fusionnées ; une emprise de plus de
   *  12° de côté est écartée (mission trop étendue : à calculer par morceaux). [{ name, s, n, w, e }]. */
  function moraZonesOfMissions(missions) {
    const inZone = p => MORA_ZONES.some(z => p.lat >= z.s && p.lat < z.n && p.lon >= z.w && p.lon < z.e);
    let boxes = [];
    for (const m of missions || []) {
      const pts = (m.estimate?.points || []).filter(p => Number.isFinite(+p.lat) && Number.isFinite(+p.lon) && !inZone(p));
      if (!pts.length) continue;
      const la = pts.map(p => +p.lat),
        lo = pts.map(p => +p.lon);
      boxes.push({
        name: String(m.id || m.title || 'mission'),
        s: Math.floor(Math.min(...la) - .5),
        n: Math.ceil(Math.max(...la) + .5),
        w: Math.floor(Math.min(...lo) - .5),
        e: Math.ceil(Math.max(...lo) + .5)
      });
    }
    for (let merged = true; merged;) {
      merged = false;
      for (let i = 0; i < boxes.length && !merged; i++)
        for (let j = i + 1; j < boxes.length; j++) {
          const a = boxes[i],
            b = boxes[j];
          if (a.s <= b.n && b.s <= a.n && a.w <= b.e && b.w <= a.e) {
            boxes[i] = {
              name: `${a.name}, ${b.name}`,
              s: Math.min(a.s, b.s),
              n: Math.max(a.n, b.n),
              w: Math.min(a.w, b.w),
              e: Math.max(a.e, b.e)
            };
            boxes.splice(j, 1);
            merged = true;
            break;
          }
        }
    }
    return boxes.filter(b => b.n - b.s <= 12 && b.e - b.w <= 12).map(b => ({
      ...b,
      name: `missions ${b.name}`
    }));
  }
  /** Grille MORA : une emprise (box : s, n, w, e) ou, sans emprise, tous les théâtres (MORA_ZONES) et les emprises
   *  supplémentaires (extra : missions hors théâtres, moraZonesOfMissions), cellules réunies. */
  async function computeMoraGrid(obstacleMax = {}, box = {}, progress, extra = []) {
    if (Number.isFinite(box?.s)) return computeMoraBox(obstacleMax, box, progress);
    const all = [];
    let peaksOk = true;
    const zones = [...MORA_ZONES, ...extra];
    for (const [zi, zone] of zones.entries()) {
      // progression : étape de l'emprise (d / n) et rang de l'emprise (zi / nombre) pour une jauge à deux niveaux
      const cells = await computeMoraBox(obstacleMax, zone, (d, n, step) => progress?.(d, n, `${zone.name} — ${step}`, zi, zones.length));
      peaksOk = peaksOk && cells.peaksOk;
      all.push(...cells);
    }
    all.peaksOk = peaksOk;
    return all;
  }
  // peaks : sommets OSM (Overpass, une requête par emprise) ; false pour les grandes zones calculées par blocs (relief
  // seul, majoré de 100 m : pas de charge sur les serveurs publics d'OpenStreetMap). fineMax : tuiles fines relues par case.
  async function computeMoraBox(obstacleMax = {}, {
    s = 41,
    n = 51,
    w = -5,
    e = 10,
    z = 9,
    fine = 12,
    peaks: withPeaks = true,
    fineMax = 8
  } = {}, progress) {
    const cell = {},
      spots = {},
      tiles = [];
    /** Colonne et ligne de la tuile (projection Web Mercator) qui contient une longitude ou une latitude au niveau zz. */
    const tileX = (lon, zz) => Math.floor((lon + 180) / 360 * 2 ** zz),
      tileY = (lat, zz) => {
        const r = lat * Math.PI / 180;
        return Math.floor((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2 * 2 ** zz);
      };
    for (let x = tileX(w, z); x <= tileX(e - 1e-9, z); x++)
      for (let y = tileY(n - 1e-9, z); y <= tileY(s, z); y++) tiles.push([x, y]);
    /** Exécute run(job) sur chaque job, huit à la fois au plus ; promesse résolue quand tout est fait. */
    const pool = async (jobs, run) => {
      const queue = [...jobs];
      await Promise.all(Array.from({
        length: 8
      }, async () => {
        while (queue.length) await run(queue.shift());
      }));
    };
    let done = 0;
    await pool(tiles, async ([x, y]) => {
      scanTile(await terrariumTile(z, x, y), z, x, y, {
        s,
        n,
        w,
        e
      }, (lat, lon, h) => {
        const key = Math.floor(lat) + '|' + Math.floor(lon),
          t = tileX(lon, fine) + '/' + tileY(lat, fine),
          sp = spots[key] ??= {};
        if (!(h <= cell[key])) cell[key] = h;
        if (!(h <= sp[t])) sp[t] = h;
      });
      progress?.(++done, tiles.length, 'relief');
    });
    // Sommets lissés à ~200 m : relecture à ~25 m (z12) des tuiles proches du maximum de chaque cellule (8 au plus).
    const jobs = Object.entries(spots).flatMap(([key, sp]) => Object.entries(sp).filter(([, h]) => h >= cell[key] - 100).sort((a, b) =>
      b[1] - a[1]).slice(0, fineMax).map(([t]) => [key, t]));
    const cache = {};
    let fineDone = 0;
    await pool(jobs, async ([key, t]) => {
      const [x, y] = t.split('/').map(Number), [cl, co] = key.split('|').map(Number), d = await (cache[t] ??= terrariumTile(fine,
        x, y));
      scanTile(d, fine, x, y, {
        s: cl,
        n: cl + 1,
        w: co,
        e: co + 1
      }, (a, b, h) => {
        if (h > cell[key]) cell[key] = h;
      });
      progress?.(++fineDone, jobs.length, 'sommets');
    });
    // Le relief Terrarium (~90 m à la source) écrête les sommets de 20 à 90 m : altitudes des sommets OSM (natural=peak).
    const peak = {};
    let peaksOk = withPeaks;
    if (withPeaks) try {
      progress?.(0, 1, 'sommets OSM');
      const q = `[out:json][timeout:90];node["natural"="peak"]["ele"~"^[1-4][0-9]{3}([.,][0-9]+)?$"](${s},${w},${n},${e});out;`;
      const r = await fetch('https://overpass-api.de/api/interpreter', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded'
        },
        body: 'data=' + encodeURIComponent(q),
        signal: AbortSignal.timeout(25000)
      });
      if (!r.ok) throw new Error(r.status);
      for (const node of (await r.json()).elements || []) {
        const m = /^\s*(-?\d+(?:[.,]\d+)?)\s*(m|ft)?/i.exec(node.tags?.ele || '');
        if (!m) continue;
        const h = +m[1].replace(',', '.') * (/ft/i.test(m[2] || '') ? .3048 : 1),
          key = Math.floor(node.lat) + '|' + Math.floor(node.lon);
        if (h < 9000 && !(h <= peak[key])) peak[key] = h;
      }
    } catch {
      peaksOk = false;
    }
    const cells = Object.entries(cell).map(([key, m]) => {
      const [lat, lon] = key.split('|').map(Number), terrainFt = Math.max(0, m > 0 && !peaksOk ? m + 100 : m, peak[key] || 0) *
        3.28084,
        obstacleFt = obstacleMax[key] || 0, moraFt = moraOf(Math.max(terrainFt, obstacleFt));
      return {
        lat,
        lon,
        mora: moraLabel(moraFt),
        moraFt,
        terrainFt: Math.round(terrainFt),
        obstacleFt: Math.round(obstacleFt),
        latStep: 1,
        lonStep: 1
      };
    }).sort((a, b) => b.lat - a.lat || a.lon - b.lon);
    cells.peaksOk = peaksOk;
    return cells;
  }

  // ===================================================================== parseurs SIA
  const txt = (node, local) => {
    const e = node.getElementsByTagNameNS('*', local)[0];
    return e ? e.textContent.trim() : '';
  };
  /** Coordonnée AIXM « 471530N » / « 0023015E » / décimale → degrés décimaux. */
  function aixmDms(value, isLat) {
    value = (value || '').trim();
    if (!value) return NaN;
    const hemi = value.slice(-1).toUpperCase(),
      parts = value.slice(0, -1).split('.'),
      digits = parts[0],
      degLen = isLat ? 2 : 3;
    if (digits.length < degLen + 4) return NaN;
    const deg = +digits.slice(0, degLen),
      min = +digits.slice(degLen, degLen + 2),
      sec = +digits.slice(degLen + 2, degLen + 4) + (parts[1] ? +('0.' + parts[1]) : 0);
    return (hemi === 'S' || hemi === 'W' ? -1 : 1) * (deg + min / 60 + sec / 3600);
  }
  /** Arc AIXM (CWA / CCA) entre deux sommets autour d'un centre → suite de points. */
  function expandAixmArc(start, end, center, clockwise) {
    const cos = Math.cos(center[0] * Math.PI / 180),
      angle = p => Math.atan2(p[0] - center[0], (p[1] - center[1]) * cos);
    const a = angle(start);
    let delta = angle(end) - a;
    if (clockwise) {
      while (delta >= 0) delta -= Math.PI * 2;
    } else
      while (delta <= 0) delta += Math.PI * 2;
    const steps = Math.max(3, Math.ceil(Math.abs(delta) * 12)),
      r = Math.hypot((start[1] - center[1]) * cos, start[0] - center[0]),
      out = [];
    for (let i = 1; i < steps; i++) {
      const q = a + delta * i / steps;
      out.push([center[0] + Math.sin(q) * r, center[1] + Math.cos(q) * r / cos]);
    }
    out.push(end);
    return out;
  }
  const AIXM_TYPES = new Set(['R', 'D', 'P', 'CTR', 'TMA', 'CTA', 'TRA', 'SUR', 'PRN']);
  /** AIXM 4.5 : espaces R, D, P, CTR, TMA, CTA, TRA, survol interdit (SUR) et parcs (PRN), avec classes, limites verticales,
   *  zones AZBA, arcs et cercles ; SUR et PRN réduits à un point gardés (symbole seul). Remplacent ceux de XML_SIA pour ces types. */
  /** Gestionnaire et activation d'un espace d'après sa remarque AIXM (« Administrator : CDPGE Athis-Mons.# … AZBA charts »). */
  function activationOf(rmk) {
    // remarque sans séparateur (« Administrator : CCER Bordeaux Airspace defined… ») : nom arrêté au début de la phrase suivante
    const r = String(rmk || ''),
      admin = (/(?:Administrator|Gestionnaire)\s*:\s*([^#\n\r.]+)/i.exec(r)?.[1] || '').split(
        /\s+(?=(?:Airspace|Area|Zone|Activ\w*|Avoidance|Espace|Except\w*|Excluding|When|Lorsque)\b)/)[0].trim(),
      info = /(?:Activity known on|Actual activity provided by|Renseignements?\s*(?:sur l'activité)?)\s*:?\s*#?\s*-?\s*([^#\n\r]+)/i.exec(
        r)?.[1]?.trim().replace(/[.,;:]+$/, '') || '',
      act = /AZBA/i.test(r) ? 'AZBA' : /NOTAM/i.test(r) ? 'NOTAM' : /without notice|sans préavis/i.test(r) ? 'sans préavis' : '';
    return {
      admin,
      act,
      info
    };
  }

  /** Les lignes d'un texte d'AIP (séparateur « # » ou saut de ligne), espaces réduits, vides écartées : 12 lignes de 400 signes au plus (SOG-0163 : horaires et remarques publiés d'un espace, tels quels). */
  const aipLines = s => String(s || '').split(/#|\r?\n/).map(x => x.replace(/\s+/g, ' ').trim()).filter(Boolean).slice(0, 12).map(x => x
    .slice(0, 400));
  /** Les horaires d'activité publiés d'un Ase (SOG-0163) : le texte de txtRmkWorkHr, puis chaque <Timsh> de son <Att> (« MON-FRI 0800-1700 UTC (du 01-10 au 31-03) »), à défaut le code d'horaire s'il en dit plus que « HX ». */
  function aixmHours(ase) {
    const out = aipLines(txt(ase, 'txtRmkWorkHr'));
    for (const t of ase.getElementsByTagName('Timsh')) {
      const days = [txt(t, 'codeDay'), txt(t, 'codeDayTil')].filter(Boolean).join('-'),
        times = [txt(t, 'timeWef'), txt(t, 'timeTil')].filter(Boolean).join('-'),
        dates = [txt(t, 'dateValidWef'), txt(t, 'dateValidTil')].filter(Boolean).join(' → '),
        line = [days, times, txt(t, 'codeTimeRef'), dates && `(${dates})`].filter(Boolean).join(' ');
      if (line) out.push(line.slice(0, 400));
    }
    const code = txt(ase, 'codeWorkHr').toUpperCase();
    if (!out.length && /^(H24|HJ|HN|HO)$/.test(code)) out.push(code);
    return out.slice(0, 12);
  }
  /** Espaces d'un document AIXM 4.5 (DOM) : métadonnées des Ase, contours des Abd (sommets, arcs, cercles) groupés par
   *  espace ; types hors AIXM_TYPES écartés. [{ type, cls, name, key, lower, upper, azba, admin, act, info, rings }]. */
  function parseAixmAirspaces(doc) {
    const meta = new Map;
    for (const ase of doc.getElementsByTagName('Ase')) {
      const uid = ase.getElementsByTagName('AseUid')[0];
      if (!uid) continue;
      const mid = uid.getAttribute('mid'),
        raw = txt(uid, 'codeType').toUpperCase(),
        local = txt(ase, 'txtLocalType').toUpperCase(),
        type = raw === 'D-OTHER' && /SIV|FIS/.test(local) ? 'SIV' : raw === 'D-OTHER' && /^(SUR|PRN)$/.test(local) ? local : raw;
      /** Limite verticale de l'Ase (balises code, valeur, unité) : « FL 115 », « SFC », « 1500 ft AMSL », « 300 m ASFC ». */
      const lim = (c, v, u) => {
        const code = txt(ase, c).toUpperCase(),
          val = txt(ase, v),
          uom = txt(ase, u).toUpperCase();
        if (!val && !code) return '';
        if (uom === 'FL' || code === 'STD') return 'FL ' + val;
        if (code === 'HEI' && +val === 0) return 'SFC';
        return `${val} ${uom === 'M' ? 'm' : 'ft'} ${code === 'HEI' ? 'ASFC' : 'AMSL'}`;
      };
      const hours = aixmHours(ase),
        rem = aipLines(txt(ase, 'txtRmk'));
      meta.set(mid, {
        type,
        cls: txt(ase, 'codeClass').toUpperCase(),
        name: txt(ase, 'txtName') || txt(uid, 'codeId'),
        key: txt(uid, 'codeId') || mid,
        lower: lim('codeDistVerLower', 'valDistVerLower', 'uomDistVerLower'),
        upper: lim('codeDistVerUpper', 'valDistVerUpper', 'uomDistVerUpper'),
        azba: /AZBA/i.test(txt(ase, 'txtRmk')),
        ...activationOf(txt(ase, 'txtRmk')),
        ...(hours.length ? {
          hours
        } : {}),
        ...(rem.length ? {
          rem
        } : {})
      });
    }
    const grouped = new Map;
    for (const abd of doc.getElementsByTagName('Abd')) {
      const uid = abd.getElementsByTagName('AseUid')[0];
      if (!uid) continue;
      const mid = uid.getAttribute('mid'),
        meta1 = meta.get(mid) || {
          type: txt(uid, 'codeType').toUpperCase(),
          name: txt(uid, 'codeId'),
          key: txt(uid, 'codeId') || mid
        };
      if (!AIXM_TYPES.has(meta1.type)) continue;
      const ring = [],
        vx = [];
      for (const avx of abd.getElementsByTagName('Avx')) {
        const pt = [aixmDms(txt(avx, 'geoLat'), true), aixmDms(txt(avx, 'geoLong'), false)];
        if (Number.isFinite(pt[0]) && Number.isFinite(pt[1])) vx.push({
          pt,
          kind: txt(avx, 'codeType').toUpperCase(),
          center: [aixmDms(txt(avx, 'geoLatArc'), true), aixmDms(txt(avx, 'geoLongArc'), false)]
        });
      }
      vx.forEach((v, i) => {
        ring.push(v.pt);
        const next = vx[(i + 1) % vx.length];
        if ((v.kind === 'CWA' || v.kind === 'CCA') && vx.length > 1 && Number.isFinite(v.center[0]) && Number.isFinite(v.center[1]))
          ring.push(...expandAixmArc(v.pt, next.pt, v.center, v.kind === 'CWA').slice(0, -1));
      });
      const circle = abd.getElementsByTagName('Circle')[0];
      if (circle && !vx.length) {
        const c = [aixmDms(txt(circle, 'geoLatCen'), true), aixmDms(txt(circle, 'geoLongCen'), false)],
          km = +txt(circle, 'valRadius') * ({
            NM: 1.852,
            KM: 1,
            M: .001,
            FT: .0003048
          } [txt(circle, 'uomRadius').toUpperCase()] || 1.852);
        if (Number.isFinite(c[0]) && Number.isFinite(c[1]) && km > 0)
          for (let k = 0; k < 72; k++) {
            const t = k / 72 * 2 * Math.PI;
            ring.push([c[0] + km / 111.32 * Math.cos(t), c[1] + km / (111.32 * Math.cos(c[0] * Math.PI / 180)) * Math.sin(t)]);
          }
      }
      if (ring.length < 3 && !(/^(SUR|PRN)$/.test(meta1.type) && ring.length)) continue;
      const key = meta1.type + '|' + mid;
      if (!grouped.has(key)) grouped.set(key, {
        ...meta1,
        rings: []
      });
      grouped.get(key).rings.push(ring);
    }
    return [...grouped.values()];
  }
  /** Exact AIXM 4.5 FIR/UIR/FRA identity plus optional published vertical/activity metadata. No default bounds or hours. */
  function parseAixmCodes(doc) {
    const out = [];
    for (const ase of doc.getElementsByTagName('Ase')) {
      const uid = ase.getElementsByTagName('AseUid')[0];
      if (!uid) continue;
      const raw = txt(uid, 'codeType').toUpperCase(),
        type = raw === 'RAS' && txt(ase, 'txtLocalType').toUpperCase() === 'FRA' ? 'FRA' : raw,
        code = txt(uid, 'codeId').trim();
      if (!/^(FIR|UIR|FRA)$/.test(type) || !/^[A-Z0-9]{2,12}$/.test(code)) continue;
      // Same published units as parseAixmAirspaces; no guessed vertical range.
      const limit = suffix => {
        const ref = txt(ase, 'codeDistVer' + suffix).toUpperCase(),
          value = txt(ase, 'valDistVer' + suffix),
          unit = txt(ase, 'uomDistVer' + suffix).toUpperCase();
        if (!/^\d+(?:\.\d+)?$/.test(value) || !Number.isFinite(+value)) return '';
        if (unit === 'FL' && (!ref || ref === 'STD')) return 'FL ' + value;
        if (!/^(FT|M)$/.test(unit) || !/^(ALT|HEI)$/.test(ref)) return '';
        if (ref === 'HEI' && +value === 0) return 'SFC';
        return `${value} ${unit === 'M' ? 'm' : 'ft'} ${ref === 'HEI' ? 'ASFC' : 'AMSL'}`;
      };
      const volume = {
        lower: limit('Lower'),
        upper: limit('Upper'),
        hours: aixmHours(ase),
        act: activationOf(txt(ase, 'txtRmk')).act,
        rem: aipLines(txt(ase, 'txtRmk'))
      };
      const hasVolume = volume.lower || volume.upper || volume.hours.length || volume.act || volume.rem.length;
      out.push({
        type,
        name: txt(ase, 'txtName').replace(/\s+/g, ' ').trim().toUpperCase(),
        code,
        ...(hasVolume ? {
          volume
        } : {})
      });
    }
    return out;
  }
  /** Exact type/name join. Keep existing codes and metadata; conflicting source records do not create a blended volume. Rings are untouched. Returns the number of codes assigned. */
  function joinCodes(airspaces, codes) {
    const by = new Map,
      signature = c => JSON.stringify([c.code, c.volume || null]);
    for (const c of codes || []) {
      const k = c.type + '|' + c.name;
      if (!by.has(k)) by.set(k, c);
      else if (!by.get(k) || signature(by.get(k)) !== signature(c)) by.set(k, null);
    }
    let n = 0;
    for (const a of airspaces || []) {
      if (!/^(FIR|UIR|FRA)$/.test(a.type)) continue;
      const record = by.get(a.type + '|' + String(a.name || '').replace(/\s+/g, ' ').trim().toUpperCase());
      if (!record || (a.code && a.code !== record.code)) continue;
      if (!a.code) {
        a.code = record.code;
        n++;
      }
      if (!record.volume) continue;
      // Existing metadata is preserved. Conflicts never create a blended volume.
      const keys = ['lower', 'upper', 'hours', 'act', 'rem'];
      const present = v => v !== undefined && v !== null && v !== '' && (!Array.isArray(v) || v.length);
      if (keys.some(k => present(a[k]) && JSON.stringify(a[k]) !== JSON.stringify(record.volume[k]))) continue;
      for (const k of keys)
        if (!present(a[k])) {
          const value = record.volume[k];
          a[k] = Array.isArray(value) ? value.slice() : value;
        }
    }
    return n;
  }
  /** Obstacles de l'AIXM : hauteur maximale (ft) par cellule de 1° ({ 'lat|lon': ft }). */
  function parseAixmObstacles(text) {
    const out = {};
    for (const chunk of text.split('<Obs>').slice(1)) {
      const b = chunk.slice(0, chunk.indexOf('</Obs>')),
        la = /<geoLat>([^<]+)<\/geoLat>/.exec(b),
        lo = /<geoLong>([^<]+)<\/geoLong>/.exec(b),
        el = /<valElev>([\d.]+)<\/valElev>/.exec(b),
        uom = /<uomDistVer>(\w+)<\/uomDistVer>/.exec(b);
      if (!la || !lo || !el) continue;
      const lat = aixmDms(la[1], true),
        lon = aixmDms(lo[1], false),
        ft = +el[1] * (uom && /^M$/i.test(uom[1]) ? 3.28084 : 1);
      if (!Number.isFinite(lat) || !Number.isFinite(lon)) continue;
      const k = Math.floor(lat) + '|' + Math.floor(lon);
      if (!(ft <= out[k])) out[k] = ft;
    }
    return out;
  }
  /** XML_SIA_<date>.xml (ISO-8859-1) : contours de tous les espaces (SIV, RMZ/TMZ, AP, FIR…) — <EspaceS> (type, nom) et
   *  <PartieS> (<Geometrie> « lat,lon » par ligne, arcs déjà densifiés). Découpage de chaînes, sans DOM : ≈ 40 ms pour 27 Mo. */
  function parseXmlSiaAirspaces(text) {
    /** Texte du premier bloc <tag>…</tag> (balise fermante exclue) ; '' s'il manque. */
    const section = tag => {
      const a = text.indexOf(`<${tag}>`),
        b = a < 0 ? -1 : text.indexOf(`</${tag}>`, a);
      return a < 0 || b < 0 ? '' : text.slice(a, b);
    };
    /** Contenu (sans espaces autour) de la première balise <t> du bloc b, jusqu'au chevron suivant ; '' si absente. */
    const val = (b, t) => {
      const i = b.indexOf(`<${t}>`);
      if (i < 0) return '';
      return b.slice(i + t.length + 2, b.indexOf('<', i + t.length + 2)).trim();
    };
    const esp = new Map,
      out = new Map;
    for (const chunk of section('EspaceS').split('</Espace>')) {
      const m = /<Espace pk="(\d+)" lk="([^"]*)">/.exec(chunk);
      if (m) esp.set(m[1], {
        type: val(chunk, 'TypeEspace').toUpperCase(),
        name: val(chunk, 'Nom'),
        key: m[2]
      });
    }
    for (const chunk of section('PartieS').split('</Partie>')) {
      const i = chunk.indexOf('<Espace pk="');
      if (i < 0) continue;
      const pk = chunk.slice(i + 12, chunk.indexOf('"', i + 12)),
        e = esp.get(pk),
        g = val(chunk, 'Geometrie');
      if (!e || !g) continue;
      const ring = [];
      for (const p of g.split(/\s+/)) {
        const k = p.indexOf(','),
          lat = +p.slice(0, k),
          lon = +p.slice(k + 1);
        if (k > 0 && Number.isFinite(lat) && Number.isFinite(lon)) ring.push([lat, lon]);
      }
      if (ring.length < 2) continue;
      const o = out.get(pk) || out.set(pk, {
          ...e,
          rings: []
        }).get(pk),
        usual = val(chunk, 'NomUsuel');
      if (usual && !o.uname) o.uname = usual.slice(0,
        80); // SOG-0462 : le nom usuel de la première partie qui en a un (R 12 : « MONT SAINT MICHEL »)
      o.rings.push(ring);
    }
    return [...out.values()];
  }
  /** SOG-0462 : la clé d'un espace de l'XML_SIA (« [LF][R 12] ») ramenée à celle de l'AIXM (« LFR12 ») : territoire, type, nom sans espaces ; null si elle n'a pas cette forme. */
  const xmlSiaKey = k => {
    const m = /^\[(\w+)\]\[(\w+) ([^\]]*)\]$/.exec(String(k || ''));
    return m ? m[1] + m[2] + m[3].replace(/\s+/g, '') : null;
  };
  /** SOG-0462 : le nom usuel des R / D / P (l'AIXM n'en a pas) vient de l'XML_SIA, joint par territoire + type + nom (« [LF][R 12] » ↔ « LFR12 ») ; rend le nombre d'espaces AIXM qui en ont reçu un. */
  function joinUsualNames(xmlSia, aixm) {
    const usual = new Map;
    for (const a of xmlSia || [])
      if (a.uname && /^(R|D|P)$/.test(a.type) && xmlSiaKey(a.key)) usual.set(xmlSiaKey(a.key), a.uname);
    let n = 0;
    for (const a of aixm || []) {
      const k = String(a.key || '').replace(/\s+/g, '');
      if (/^(R|D|P)$/.test(a.type) && usual.has(k)) {
        a.uname = usual.get(k);
        n++;
      }
    }
    return n;
  }
  /** SOG-0462 (lot B) : l'ENR 5.1 de l'AIP de France lu par le lanceur (tools/sia_enr51.py : zones/fr/enr51_fr_<cycle>.json) est jointe aux R / D / P par la clé (territoire + type + nom sans espaces) : `nat` = la NATURE DU DANGER (colonne « type de restriction » : « Activités spécifiques Défense. Tirs et explosifs. Defence specific activities. Live firing and explosives. »), `auth` = l'organisme et les conditions de pénétration, tels que l'AIP les écrit (jamais traduits) ; `hours` seulement quand l'AIXM n'en a pas, `uname` seulement quand l'XML_SIA n'en a pas ; `ed` = le cycle du texte. Rend le nombre d'espaces complétés. */
  function joinEnr51(airspaces, enr) {
    const zones = enr && typeof enr === 'object' && enr.zones && typeof enr.zones === 'object' && !Array.isArray(enr.zones) ? new Map(
      Object.entries(enr.zones)) : null;
    if (!zones) return 0;
    const txt = (v, max) => typeof v === 'string' ? v.replace(/\s+/g, ' ').trim().slice(0, max) : '',
      ed = typeof enr.cycle === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(enr.cycle) ? enr.cycle : '';
    let n = 0;
    for (const a of airspaces || []) {
      if (!/^(R|D|P)$/.test(a.type)) continue;
      const z = zones.get(String(a.key || '').replace(/\s+/g, ''));
      if (!z || typeof z !== 'object') continue;
      const nat = txt(z.nat, 800),
        auth = txt(z.auth, 800),
        hours = txt(z.hours, 800),
        name = txt(z.name, 80);
      if (nat) a.nat = nat;
      if (auth) a.auth = auth;
      if (hours && !(Array.isArray(a.hours) && a.hours.length)) a.hours = [hours];
      if (name && !a.uname) a.uname = name;
      if (nat || auth) {
        if (ed) a.ed = ed;
        n++;
      }
    }
    return n;
  }
  /** SOG-0462 (recette refusée : « le gestionnaire n'est pas récupéré, ni les conditions d'entrée ») : ce que l'AIP écrit dans les REMARQUES d'un espace R / D / P — « Managers: » puis les noms à la ligne suivante (ou sur la même),
   *  « CDC … », « Entry conditions: » et ses tirets jusqu'à « Authorities to be contacted », une ligne d'évitement obligatoire (« avoidance mandatory … ») — passe dans `auth` quand l'ENR 5.1 ne l'a pas donné ; le texte reste TEL QUE PUBLIÉ
   *  (rien n'est traduit) ; les lignes reprises quittent `rem` (elles ne sont pas dites deux fois), sauf si le texte a dû être coupé à AUTH_MAX. Rend le nombre d'espaces complétés. */
  const AUTH_MAX = 1200,
    AUTH_LINE = 2000,
    AUTH_MGR = /^(?:Managers?|Managing authorit(?:y|ies)|Gestionnaires?|Organismes? gestionnaires?)\s*:\s*(.*)$/i,
    AUTH_COND = /^(?:Entry conditions?|Conditions? d['’]entrée|Conditions? de pénétration)\s*:\s*(.*)$/i,
    AUTH_CDC = /^CDC\s+\S/,
    AUTH_STOP =
    /^(?:Authorities to be contacted|Activity known|Actual activity|Activation (?:known|timetable)|Administrators?|TEL\b|Contact\b|Throughout activation|https?:|Services? provided|Autorités? à contacter)/i;

  function authFromRemarks(airspaces) {
    let n = 0;
    for (const a of airspaces || []) {
      if (!/^(R|D|P)$/.test(a.type) || a.auth || !Array.isArray(a.rem) || !a.rem.length) continue;
      const rem = a.rem.map(x => typeof x === 'string' ? x.slice(0, AUTH_LINE) : ''),
        take = new Set,
        pieces = [],
        stops = l => AUTH_STOP.test(l) || AUTH_MGR.test(l) || AUTH_COND.test(l) || AUTH_CDC.test(l),
        /** L'étiquette à la ligne i, sa valeur sur la ligne ou, si elle est vide, sur les lignes qui suivent jusqu'à une autre étiquette ; `all` : l'étiquette des conditions, dont les lignes à tiret ne sont pas des étiquettes. */
        block = (i, rest, all) => {
          take.add(i);
          const parts = [rest.trim()].filter(Boolean);
          if (all || !parts.length)
            for (let j = i + 1; j < rem.length; j++) {
              const l = rem[j];
              if (stops(l) || (!all && /^[^:]{2,40}:\s*$/.test(l) && !/^\s*-/.test(l))) break;
              take.add(j);
              parts.push(l.trim());
            }
          return parts.join(' ');
        };
      for (let i = 0; i < rem.length; i++) {
        if (take.has(i)) continue;
        const l = rem[i].trim();
        let m;
        if ((m = AUTH_MGR.exec(l))) {
          const v = block(i, m[1], false);
          if (v) pieces.push(`${l.slice(0, l.indexOf(':') + 1)} ${v}`);
        } else if ((m = AUTH_COND.exec(l))) {
          const v = block(i, m[1], true);
          if (v) pieces.push(`${l.slice(0, l.indexOf(':') + 1)} ${v}`);
        } else if (AUTH_CDC.test(l)) {
          take.add(i);
          pieces.push(l);
        } else if (/avoidance|évitement/i.test(l) && /mandatory|compulsory|obligatoire/i.test(l)) {
          take.add(i);
          pieces.push(l);
        }
      }
      const text = pieces.join(' ').replace(/\s+/g, ' ').trim();
      if (!text) continue;
      a.auth = text.slice(0, AUTH_MAX);
      if (text.length <= AUTH_MAX) {
        a.rem = a.rem.filter((_, i) => !take.has(i));
        if (!a.rem.length) delete a.rem;
      }
      n++;
    }
    return n;
  }
  /** Ancien fichier dérivé sia-airspaces-<date>.xml : lu seulement en l'absence de XML_SIA du même cycle. */
  function parseLegacyAirspaces(text) {
    const doc = new DOMParser().parseFromString(text, 'application/xml');
    if (doc.querySelector('parsererror')) throw new Error('XML sia-airspaces invalide.');
    return [...doc.getElementsByTagNameNS('*', 'Airspace')].map(a => ({
      type: txt(a, 'type').toUpperCase(),
      name: txt(a, 'name'),
      key: txt(a, 'sourceKey'),
      rings: [...a.getElementsByTagNameNS('*', 'posList')].map(p => {
        const v = p.textContent.trim().split(/\s+/).map(Number),
          r = [];
        for (let i = 0; i + 1 < v.length; i += 2) r.push([v[i], v[i + 1]]);
        return r;
      }).filter(r => r.length > 1)
    }));
  }
  /** Rôle d'un XML du dossier, d'après son nom et son début (sans le charger entièrement). */
  async function inspectXml(file) {
    const head = await file.slice(0, 131072).text(),
      root = (head.match(/<([\w.-]+:)?([\w.-]+)(?:\s|>)/) || [])[2] || 'XML';
    let role = 'XML SIA annexe';
    if (/AirspaceDataset/i.test(root + head)) role = 'Contours dérivés (ancien format) — ignorés quand XML_SIA est présent';
    else if (/AIXM-Snapshot|AIXMBasicMessage/i.test(root + head) || /AIXM4\.5/i.test(file.name)) role =
      'AIXM complet — espaces, aérodromes, balises, obstacles';
    else if (/CoordinateDataset|miam/i.test(root + head)) role = 'Coordonnées ENR / MIAM';
    else if (/XML_SIA/i.test(file.name)) role = 'Export XML-SIA complet — contours d’espaces (SIV, RMZ/TMZ, AP…)';
    return {
      file,
      root,
      role
    };
  }
  /** Vrai si le point (lat, lon) est dans l'anneau [[lat, lon]…] (règle pair-impair, en degrés). */
  const inRing = (ring, lat, lon) => {
    let inside = false;
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const [yi, xi] = ring[i], [yj, xj] = ring[j];
      if ((yi > lat) !== (yj > lat) && lon < (xj - xi) * (lat - yi) / (yj - yi) + xi) inside = !inside;
    }
    return inside;
  };
  /** Aérodrome contrôlé : unité TWR dans l'AIXM, ou situé dans une CTR. */
  /** Points de report VFR du XML_SIA (NavFix de type VFR) : [{ id (« MM-CV »), name (« VRP-Cavaillon (…) »), lat, lon }]. */
  function parseXmlSiaVfrPoints(text) {
    const out = [];
    for (const m of String(text).matchAll(/<NavFix\b[^>]*>([\s\S]*?)<\/NavFix>/g)) {
      const b = m[1];
      if (!/<NavType>\s*VFR\s*<\/NavType>/.test(b)) continue;
      const tag = n => (new RegExp(`<${n}>([^<]*)</${n}>`).exec(b) || [])[1] || '';
      const lat = parseFloat(tag('Latitude')),
        lon = parseFloat(tag('Longitude'));
      if (Number.isFinite(lat) && Number.isFinite(lon)) out.push({
        id: tag('Ident').trim(),
        name: tag('Description').trim().replace(/^VRP-\s*/i, ''),
        lat,
        lon
      });
    }
    return out;
  }

  /** Marque controlled = vrai les aérodromes de aero situés dans une CTR (ceux déjà marqués ne sont pas revus). */
  function markControlledAerodromes(aero, airspaces) {
    const ctr = airspaces.filter(a => a.type === 'CTR');
    for (const ad of aero?.aerodromes || [])
      if (!ad.controlled) ad.controlled = ctr.some(c => c.rings.some(r => inRing(r, ad.lat, ad.lon)));
  }

  // ===================================================================== lecture du dossier
  /** Laisse le navigateur respirer (affichage de la jauge) sans minuterie : MessageChannel n'est pas ralenti dans un
   *  onglet en arrière-plan, contrairement à setTimeout / requestAnimationFrame. */
  const breathe = () => new Promise(r => {
    const c = new MessageChannel();
    c.port1.onmessage = () => r();
    c.port2.postMessage(0);
  });
  /** Texte d'un fichier lu en flux (octets lus → onBytes) ; signal : annulation. */
  async function readText(file, {
    encoding = 'utf-8',
    onBytes,
    signal
  } = {}) {
    const dec = new TextDecoder(encoding),
      reader = file.stream().getReader(),
      parts = [];
    let n = 0;
    for (;;) {
      if (signal?.aborted) {
        reader.cancel().catch(() => {});
        throw new DOMException('Relecture annulée', 'AbortError');
      }
      const {
        done,
        value
      } = await reader.read();
      if (done) break;
      n += value.byteLength;
      parts.push(dec.decode(value, {
        stream: true
      }));
      onBytes?.(n);
    }
    parts.push(dec.decode());
    return parts.join('');
  }
  const mb = n => (n / 1048576).toFixed(1).replace('.', ',') + ' Mo';
  /** Fichiers (File) d'un dossier autorisé, sans les sous-dossiers. */
  async function filesOf(dir) {
    const out = [];
    for await (const h of dir.values()) if (h.kind === 'file') try {
      out.push(await h.getFile());
    } catch {
      /* verrouillé */
    }
    return out;
  }
  /** Sous-dossier d'un dossier (null s'il n'existe pas). */
  const subDir = async (dir, ...names) => {
    try {
      for (const n of names) dir = await dir.getDirectoryHandle(n);
      return dir;
    } catch {
      return null;
    }
  };
  const X_FILES = ['earth_nav.dat', 'earth_fix.dat', 'earth_awy.dat', 'earth_mora.dat'];
  /** Fichiers X-Plane d'un dossier du simulateur (racine, « Custom Data » prioritaire sur « Resources/default data »,
   *  ou dossier qui contient lui-même les earth_*.dat) et ses espaces OpenAir (dossier « airspace(s) » des données). */
  async function xplaneFiles(root) {
    const out = [],
      seen = new Set;
    for (const d of [root, await subDir(root, 'Custom Data'), await subDir(root, 'Resources', 'default data')].filter(Boolean)) {
      for (const n of X_FILES)
        if (!seen.has(n)) try {
          out.push(await (await d.getFileHandle(n)).getFile());
          seen.add(n);
        } catch {
          /* absent */
        }
      for (const a of ['airspace', 'airspaces']) {
        const sd = await subDir(d, a);
        // espaces OpenAir (airspace.txt ; pas borders.txt) : ceux de « Custom Data » d'abord, un seul de chaque nom
        if (sd)
          for (const f of await filesOf(sd))
            if (/airspace.*\.(txt|air)$/i.test(f.name) && !seen.has(f.name)) {
              out.push(f);
              seen.add(f.name);
            }
      }
    }
    return out;
  }
  /** Fichiers des autres sources : sous-dossiers aixm5/, geojson/, openaip/ du dossier SIA ; dossier X-Plane mémorisé
   *  (__xpnav), seulement si la source est active (demande d'accès seulement si request, depuis un clic). */
  async function extraFiles(dir, {
    request = false
  } = {}) {
    const AS = await needAero(),
      Z = await needZones();
    if (!AS) return {};
    const out = {},
      ok = f => /\.(xml|geojson|json|txt|air)$/i.test(f.name);
    // chemin relatif au dossier SIA gardé sur chaque fichier (zone et source : AeroZones.fileSource)
    for (const id of SOURCE_DIRS) {
      const sd = await subDir(dir, id);
      if (sd) out[id] = (await filesOf(sd)).filter(ok).map(f => Object.assign(f, {
        __rel: `${id}/${f.name}`
      }));
    }
    const zd = await subDir(dir, 'zones');
    if (zd)
      for await (const h of zd.values())
    if (h.kind === 'directory')
      for (const f of (await filesOf(h)).filter(ok))(out.aixm5 ||= []).push(Object.assign(f, {
        __rel: `zones/${h.name}/${f.name}`
      })); // lecteur choisi par l'extension
    const s = Z?.settings(),
      xp = !Z || Object.keys(s.on).some(id => Z.isOn(id, s) && Z.srcOn(id, 'xplane', s));
    if (xp) {
      const st = await window.FileAccess?.status?.('__xpnav');
      let ok = st?.handle && st.permission === 'granted';
      if (st?.handle && !ok && request) ok = await st.handle.requestPermission({
        mode: 'read'
      }) === 'granted';
      if (ok) out.xplane = await xplaneFiles(st.handle);
    }
    return out;
  }
  // ---- empreinte des entrées : rien de changé depuis la dernière relecture → pas de nouvelle relecture (mise en place
  // des zones idempotente : seuls un fichier ajouté, retiré ou modifié, une zone ou une source changée, ou un nouveau
  // lecteur font refaire la base)
  /** Empreinte des entrées d'une relecture du dossier dir : chaque fichier qu'elle verrait (dossier SIA, sous-dossiers
   *  des sources, dossier X-Plane) avec sa taille et sa date, zones actives et sources cochées, version du lecteur.
   *  root, extra : listes déjà faites (rebuild). { key, files: { chemin: 'taille|date' } }. */
  async function inputsOf(dir, {
    root = null,
    extra = null
  } = {}) {
    const Z = await needZones(),
      s = Z?.settings();
    root ||= await filesOf(dir);
    extra ||= await extraFiles(dir);
    const files = {};
    for (const f of root) files[f.name] = `${f.size}|${f.lastModified}`;
    for (const [k, l] of Object.entries(extra))
      for (const f of l) files[f.__rel || `${k}/${f.name}`] = `${f.size}|${f.lastModified}`;
    const zones = Z ? Object.keys(s.on).filter(id => Z.isOn(id, s)).sort().map(id => [id, (Z.byId(id)?.sources || []).filter(x => Z
      .srcOn(id, x, s))]) : null;
    return {
      key: JSON.stringify([VERSION, zones]),
      files
    };
  }
  /** Empreinte gardée (null si aucune : base jamais relue depuis le dossier, purgée, ou d'une autre origine). */
  const storedInputs = () => {
    try {
      return JSON.parse(localStorage.getItem(INPUTS) || 'null');
    } catch {
      return null;
    }
  };
  /** Garde l'empreinte v (null : l'oublie). */
  function storeInputs(v) {
    try {
      if (v) localStorage.setItem(INPUTS, JSON.stringify(v));
      else localStorage.removeItem(INPUTS);
    } catch {
      /* quota : la prochaine mise en place relira */
    }
  }
  /** Fichiers du dossier SIA (noms à sa racine) réécrits par la suite avec la base : leur empreinte remise à jour. */
  async function touchInputs(names) {
    const was = storedInputs(),
      st = await window.FileAccess?.status?.('__sia');
    if (!was || !st?.handle || st.permission !== 'granted') return;
    for (const n of names) try {
      const f = await (await st.handle.getFileHandle(n)).getFile();
      was.files[n] = `${f.size}|${f.lastModified}`;
    } catch {
      delete was.files[n];
    }
    storeInputs(was);
  }
  /** Vrai si la base mémorisée vient des fichiers et réglages actuels : une relecture referait la même base. Faux sans
   *  base, sans empreinte ou sans dossier SIA autorisé (pas de demande d'accès ici). */
  async function upToDate() {
    const was = storedInputs();
    if (!was || !info()) return false;
    const st = await window.FileAccess?.status?.('__sia');
    if (!st?.handle || st.permission !== 'granted') return false;
    try {
      const cur = await inputsOf(st.handle),
        a = Object.keys(cur.files);
      return cur.key === was.key && a.length === Object.keys(was.files || {}).length && a.every(k => cur.files[k] === was.files[k]);
    } catch {
      return false; // dossier déplacé ou illisible : relire
    }
  }
  /** Fichier livré avec l'application (shared/carto/) : fetch (page servie en http), sinon dossier de l'application
   *  mémorisé (__repo) s'il est déjà autorisé — jamais d'invite en pleine lecture (en file://, fetch est refusé). */
  // raison du dernier échec d'appAsset (code HTTP, erreur réseau, dossier) : montrée dans le compte rendu de la relecture
  let appAssetWhy = '';
  async function appAsset(name) {
    const why = [];
    // deux essais : un lanceur occupé (téléchargement en cours) peut refuser ou couper une requête
    for (let i = 0; i < 2; i++) {
      try {
        const r = await fetch(appUrl('shared/carto/' + encodeURIComponent(name)), {
          cache: i ? 'reload' : 'default'
        });
        if (r.ok) return new File([await r.blob()], name);
        why.push(`HTTP ${r.status}`);
      } catch (e) {
        why.push(e?.message || String(e)); // file://, réseau
      }
      if (!i) await new Promise(res => setTimeout(res, 800));
    }
    try {
      const st = await window.FileAccess?.status?.('__repo');
      if (st?.handle && st.permission === 'granted') {
        let d = st.handle;
        for (const part of ['shared', 'carto']) d = await d.getDirectoryHandle(part);
        return await (await d.getFileHandle(name)).getFile();
      }
      why.push(L(['dossier de l’application non autorisé', 'application folder not authorised', 'Anwendungsordner nicht erlaubt',
        'carpeta de la aplicación no autorizada'
      ]));
    } catch (e) {
      why.push(L(['absent du dossier de l’application', 'missing from the application folder', 'fehlt im Anwendungsordner',
        'ausente de la carpeta de la aplicación'
      ]));
    }
    appAssetWhy = `${appUrl('shared/carto/' + name)} : ${[...new Set(why)].join(' ; ')}`;
    return null;
  }
  /** Contours (premier anneau) des FIR françaises du SIA parmi des espaces : la France y a la priorité (une construction qui
   *  lit d'autres sources écarte leurs espaces dont le centre y tombe). */
  const FR_FIR = /^(PARIS|REIMS|BREST|BORDEAUX|MARSEILLE|CAYENNE)$/i;
  const frenchFirRings = airspaces => (airspaces || []).filter(a => a.type === 'FIR' && a.src === 'sia' && FR_FIR.test(a.name)).map(a =>
    a.rings[0]).filter(Boolean);
  /** Contours prioritaires (FIR françaises) d'un export XML_SIA (texte) : ce que build en retient quand il le lit lui-même. */
  function priorityRingsFromXmlSia(text) {
    const list = parseXmlSiaAirspaces(text);
    for (const a of list) a.src ||= a.azba ? 'dircam' : 'sia';
    return frenchFirRings(list);
  }
  const AIRAC_NAME = /^(?:AIXM4\.5_all_FR_OM_|XML_SIA_|sia-airspaces-)(\d{4}-\d{2}-\d{2})\.xml$/i;
  // zone d'origine de chaque élément de la base (espace, aérodrome, point…), d'après le fichier lu : notée par build, lue
  // par la publication par zone (splitZones) ; rien n'est ajouté à la base mémorisée
  const ZONE_OF = new WeakMap();
  /** Note la zone z (fichier d'une zone) des espaces et des éléments aéronautiques de part ; sans zone : rien. */
  function tagZone(part, z) {
    if (!z || z === '*') return;
    for (const a of part.airspaces || []) ZONE_OF.set(a, z);
    for (const v of Object.values(part.aero || {}))
      if (Array.isArray(v))
        for (const x of v)
          if (x && typeof x === 'object') ZONE_OF.set(x, z);
  }
  /** Analyse d'un dossier SIA (liste de File) → base (non mémorisée) + compte rendu.
   *  Un seul cycle : le plus récent des fichiers datés (les autres sont écartés, sinon contours mélangés).
   *  progress(texte) : étape en cours. Résultat : { base, report: { airac, skipped, xmlCount, aixmAirspaces, noCities } }. */
  async function build(files, {
    folderName = 'Dossier SIA',
    progress = () => {},
    signal,
    extra = {},
    settings = null,
    priorityRings = null
  } = {}) {
    const t0 = performance.now(),
      timings = [];
    const AS = await needAero(),
      Z = await needZones(),
      // réglages des zones : ceux de ce navigateur, sauf donnés (la construction sur le poste, buildZones, lit
      // seulement les zones demandées, sans toucher aux réglages de l'utilisateur)
      zs = settings || Z?.settings(),
      // zones actives et sources cochées (Paramètres › Maintenance › Données aéronautiques) ; sans zones : tout est lu
      wanted = rel => !Z || Z.fileWanted(rel, zs),
      xpZones = Z ? Object.keys(zs.on).filter(id => Z.isOn(id, zs) && Z.srcOn(id, 'xplane', zs)) : null;
    // dossier choisi par le sélecteur natif (chemins relatifs) : fichiers des sous-dossiers des sources rangés à part
    extra = {
      ...extra
    };
    files = files.filter(f => {
      const parts = (f.webkitRelativePath || '').split('/'),
        dir = parts.slice(-2, -1)[0];
      if (parts[parts.length - 3] === 'zones') {
        f.__rel = `zones/${dir}/${f.name}`;
        (extra.aixm5 ||= []).push(f);
        return false;
      }
      if (!SOURCE_DIRS.includes(dir)) return true;
      f.__rel = `${dir}/${f.name}`;
      (extra[dir] ||= []).push(f);
      return false;
    });
    const extraOk = (id, f) => id === 'xplane' ? !xpZones || xpZones.length > 0 : wanted(f.__rel || `${id}/${f.name}`);
    let xmlFiles = files.filter(f => /\.xml$/i.test(f.name) && !/^miam-enr-5-7-/i.test(f.name) && wanted(f.name));
    const extraCount = Object.entries(extra).reduce((n, [id, l]) => n + l.filter(f => extraOk(id, f)).length, 0);
    if (!xmlFiles.length && !extraCount) throw new Error(Z && !Object.values(zs.on).some(Boolean) ?
      'Aucune zone active : Paramètres › Maintenance › Données aéronautiques, cliquer les zones voulues sur la carte.' :
      'Aucun fichier pour les zones actives et leurs sources cochées : Paramètres › Maintenance › Données aéronautiques.');
    const airacOf = f => AIRAC_NAME.exec(f.name)?.[1] || '',
      dates = [...new Set(xmlFiles.map(airacOf).filter(Boolean))].sort(),
      airac = dates[dates.length - 1] || '';
    const skipped = xmlFiles.filter(f => airacOf(f) && airacOf(f) !== airac);
    xmlFiles = xmlFiles.filter(f => !skipped.includes(f));
    const hasXmlSia = xmlFiles.some(f => /^XML_SIA_/i.test(f.name));
    const isAixm = f => /AIXM4\.5_all/i.test(f.name),
      isSia = f => /^XML_SIA_/i.test(f.name);
    // Jauge : chaque octet lu compte 1 ; analyse de l'AIXM (DOM) ≈ 0,8 × sa taille ; enregistrement ≈ 15 % du total lu.
    const moraFile = wanted('mora.csv') ? files.find(f => /^mora\.csv$/i.test(f.name)) : null,
      tracks = wanted('miam-enr-5-7-tracks.xml') ? files.find(f => /^miam-enr-5-7-tracks\.xml$/i.test(f.name)) : null;
    const extraSize = Object.entries(extra).reduce((n, [id, l]) => n + l.filter(f => extraOk(id, f)).reduce((m, f) => m + f.size, 0),
      0);
    const readSize = xmlFiles.reduce((n, f) => n + f.size, 0) + (moraFile?.size || 0) + (tracks?.size || 0) + 2.5e6 + 1.5 * extraSize;
    const total = readSize + 0.8 * xmlFiles.filter(isAixm).reduce((n, f) => n + f.size, 0) + 0.15 * readSize;
    let doneUnits = 0,
      phase = '',
      phaseAt = t0;
    /** Nouvelle étape : clôt le chronométrage de la précédente, ajoute units à la jauge, annonce label, vérifie l'annulation
     *  et laisse le navigateur afficher. */
    const step = async (label, units = 0) => {
      if (phase) timings.push([phase, performance.now() - phaseAt]);
      phase = label;
      phaseAt = performance.now();
      doneUnits += units;
      progress(label, Math.min(1, doneUnits / total));
      if (signal?.aborted) throw new DOMException('Relecture annulée', 'AbortError');
      await breathe();
    };
    /** Rappel onBytes de la lecture de file : affiche « label — x Mo / y Mo » et avance la jauge des octets lus. */
    const reading = (label, file) => {
      const base = doneUnits;
      return n => progress(`${label} — ${mb(n)} / ${mb(file.size)}`, Math.min(1, (base + n) / total));
    };
    /** Texte de file lu en flux sous l'étape label (jauge suivie octet par octet, encoding au besoin : iso-8859-1). */
    const text = async (label, file, encoding) => {
      await step(label);
      const t = await readText(file, {
        encoding,
        signal,
        onBytes: reading(label, file)
      });
      doneUnits += file.size;
      return t;
    };

    await step('Villes (livrées avec l’application)…');
    const city = files.find(f => /^villes_geonames\.csv$/i.test(f.name)) || await appAsset('villes_geonames.csv');
    let airspaces = [],
      aixmAirspaces = [],
      aixmCodes = [],
      obstacleMax = {},
      aero = null,
      vfrPoints = [];
    const inventory = [];
    for (const f of xmlFiles) {
      const x = await inspectXml(f);
      inventory.push(x);
      if (/AirspaceDataset/i.test(x.root + x.role)) {
        if (!hasXmlSia) airspaces.push(...parseLegacyAirspaces(await text(`Lecture de ${f.name}`, f)));
        else doneUnits += f.size;
      } else if (isSia(f)) {
        const t = await text(`Lecture de ${f.name}`, f, 'iso-8859-1');
        await step('Contours d’espaces (XML_SIA)…');
        airspaces.push(...parseXmlSiaAirspaces(t));
        vfrPoints = parseXmlSiaVfrPoints(t);
      } else if (isAixm(f) || /AIXM-Snapshot|AIXMBasicMessage/i.test(x.root)) {
        const t = await text(`Lecture de ${f.name}`, f);
        await step('Analyse de l’AIXM : espaces R / D / P / CTR / TMA…');
        const doc = new DOMParser().parseFromString(t, 'application/xml');
        if (doc.querySelector('parsererror')) throw new Error(`AIXM 4.5 invalide : ${f.name}`);
        aixmAirspaces = parseAixmAirspaces(doc);
        aixmCodes = parseAixmCodes(doc); // SOG-0749 (lot 1)
        await step('Analyse de l’AIXM : obstacles…', 0.3 * f.size);
        obstacleMax = parseAixmObstacles(t);
        await step('Analyse de l’AIXM : aérodromes et balises…', 0.2 * f.size);
        aero = window.SiaAero?.parseAixm ? window.SiaAero.parseAixm(t) : null;
        doneUnits += 0.3 * f.size;
      } else doneUnits += f.size;
    }
    joinCodes(airspaces, aixmCodes);
    if (aixmAirspaces.length) {
      joinUsualNames(airspaces, aixmAirspaces);
      airspaces = airspaces.filter(a => !AIXM_TYPES.has(a.type)).concat(aixmAirspaces);
    }
    const seen = new Set;
    airspaces = airspaces.filter(a => {
      const k = a.type + '|' + a.name + '|' + a.key;
      if (seen.has(k)) return false;
      seen.add(k);
      return true;
    });
    // sources : SIA (zones AZBA / RTBA : DIRCAM), désactivables ; SOG-0789 : tous sont lus dans les fichiers du SIA, son nom pour éditeur
    for (const a of airspaces) {
      a.src ||= a.azba ? 'dircam' : 'sia';
      if (Z?.SOURCES?.sia?.publisher) a.publisher = Z.SOURCES.sia.publisher;
    }
    if (aero) {
      await step('Aérodromes contrôlés (CTR)…');
      markControlledAerodromes(aero, airspaces);
      aero.vrp = vfrPoints;
    }
    // fichiers SIA et DIRCAM : zone France
    if (Z) tagZone({
      airspaces,
      aero
    }, 'fr');
    const cities = city ? parseCities(await text('Villes (villes_geonames.csv)', city)) : [];
    const moraCells = moraFile ? parseMora(await text('Grille MORA (mora.csv)', moraFile)) : [];
    const aarXml = tracks ? await text('Axes de ravitaillement (ENR 5.7)', tracks) : '';
    await step('Enregistrement dans le navigateur…');
    // axes de ravitaillement d'autres pays (zones/<zone>/…-tracks.xml, format de la MILAIP française : UK Mil AIP AARA),
    // déclarés avant la base qui les référence ; aarZones : zone de chacun (publication par zone)
    const aarExtra = [],
      aarZones = [];
    let natZone = '';
    const base = {
      parserVersion: VERSION,
      airac,
      skippedXml: skipped.map(f => f.name),
      folderName,
      airspaces,
      cities,
      moraCells,
      obstacleMax,
      aarXml,
      aarXmlExtra: aarExtra,
      aero,
      xmlInventoryData: inventory.map(i => ({
        name: i.file.name,
        role: i.role,
        mb: (i.file.size / 1048576).toFixed(1)
      })),
      cachedAt: Date.now()
    };
    // autres sources (shared/aero_sources.js) : ajoutées sans doublon après le SIA, dans l'ordre des réglages ; dans les
    // FIR françaises (contours XML_SIA), le SIA seul : un espace d'une autre source dont le centre y tombe est écarté
    // (les autres sources découpent et nomment les mêmes espaces autrement)
    const bySource = {},
      airwayLog = {}; // le compte des voies unies (AS.merge, log.airways) : segments ajoutés, retrouvés, écartés, et écarts d'attribut entre sources
    // priorityRings : contours des FIR françaises lus à part (frenchFirRings) quand le SIA n'est pas lu dans cette construction
    // (zones construites sans la France, buildZones) : la règle est la même, un seul calcul
    const cover = [...frenchFirRings(base.airspaces), ...(priorityRings || [])];
    /** Vrai si le centre du cadre du premier anneau de l'espace a tombe dans une FIR française du SIA (cover). */
    const inFrance = a => {
      let la0 = 90,
        la1 = -90,
        lo0 = 180,
        lo1 = -180;
      for (const [la, lo] of a.rings?.[0] || []) {
        la0 = Math.min(la0, la);
        la1 = Math.max(la1, la);
        lo0 = Math.min(lo0, lo);
        lo1 = Math.max(lo1, lo);
      }
      return la0 <= la1 && cover.some(r => inRing(r, (la0 + la1) / 2, (lo0 + lo1) / 2));
    };
    // axes de ravitaillement d'autres pays : remplis plus bas (même tableau que base.aarXmlExtra) ; tracks NAT du jour
    // (zones/nat/nat_tracks.json, tools/aero_fetch.py nat) gardés tels quels dans base.natTracks : leurs points nommés
    // sont placés au tracé, d'après les points de la base
    if (AS)
      for (const src of AS.SOURCES.filter(x => x.dir || x.id === 'xplane')) {
        const list = (extra[src.id] || []).filter(f => extraOk(src.id, f));
        if (!list.length) continue;
        const parts = [],
          dfsShared = {}; // DFS lot 3 : les terrains lus dans AirportHeliport servent aux pistes de Runway (fichier suivant, ordre alphabétique)
        for (const f of list) {
          const t = await text(`${src.id} : lecture de ${f.name}`, f);
          await step(`${src.id} : analyse de ${f.name}…`, 0.5 * f.size);
          // zone du fichier (X-Plane, données mondiales : aucune, rangées par leur position à la publication)
          const fz = f.__rel ? Z?.fileSource?.(f.__rel)?.zone || '' : '',
            // SOG-0789 : l'éditeur, si le nom du fichier le désigne (X-Plane : les fichiers de son dossier, reconnus par leur lecteur)
            by = src.id === 'xplane' ? Z?.SOURCES?.xplane?.publisher || '' : f.__rel ? Z?.publisherOf?.(f.__rel) || '' : '';
          let part = null,
            role = '';
          try {
            if (src.id === 'xplane' && /^earth_\w+\.dat$/i.test(f.name)) {
              part = AS.xplane(f.name, t);
              role = 'X-Plane — ' + f.name;
            } else if (/^nat_tracks\.json$/i.test(f.name)) {
              const n = JSON.parse(t);
              base.natTracks = {
                tracks: Array.isArray(n.tracks) ? n.tracks : [],
                messages: n.messages || [],
                source: n.source || ''
              };
              natZone = fz;
              role = `tracks NAT (${base.natTracks.tracks.length})`;
            } else if (/^enr51_[a-z]{2}_\d{4}-\d{2}-\d{2}\.json$/i.test(f.name)) {
              base.enr51 = JSON.parse(t); // SOG-0462 lot B : l'ENR 5.1 de France, jointe aux R / D / P plus bas (joinEnr51)
              role = 'ENR 5.1 (AIP de France)';
            } else if (/\.(geo)?json$/i.test(f.name)) {
              part = AS.geojson(JSON.parse(t), f.name);
              role = 'GeoJSON';
            } else if (/\.(txt|air|openair)$/i.test(f.name)) {
              part = {
                airspaces: AS.openair(t, src.id)
              };
              role = 'OpenAir';
            } else if (/-tracks\.xml$/i.test(f.name)) {
              aarExtra.push(t);
              aarZones.push(fz);
              role = 'axes de ravitaillement';
            } else if (/\.xml$/i.test(f.name)) {
              part = AS.aixm5(t, {
                source: f.__rel ? Z?.fileSource?.(f.__rel)?.source || '' : '',
                shared: dfsShared
              }); // DFS lot 2 : le fichier d'espaces de la DFS (dfs_ED_Airspace.xml) a sa table de types
              role = 'AIXM 5.1';
            }
          } catch (e) {
            role = `illisible (${e.message})`;
          }
          inventory.push({
            file: f,
            role: `${src.id} — ${role || 'format inconnu, ignoré'}`
          });
          if (part) {
            tagZone(part, fz);
            if (by)
              for (const a of part.airspaces || []) a.publisher = by;
            parts.push(part);
          }
        }
        if (src.id === 'xplane') {
          // voies : extrémités prises dans les points et balises lus ; points : seulement ceux de la route (ENRT)
          const pts = parts.flatMap(p => p.aero?.points || []),
            navs = parts.flatMap(p => p.aero?.navaids || []);
          for (const p of parts)
            if (p.aero?.airways?.length) p.aero.airways = AS.resolveAirways(p.aero.airways, pts, navs);
          for (const p of parts)
            if (p.aero?.points) p.aero.points = p.aero.points.filter(x => x.type === 'ICAO');
          // données mondiales : découpées aux contours des zones actives qui ont coché X-Plane (marge d'un demi-degré)
          if (xpZones) {
            /** inZ(lat, lon) : point dans une zone active ; mid(a) : barycentre des sommets du premier anneau de a dans une zone. */
            const inZ = Z.inZones(xpZones),
              mid = a => {
                const r = a.rings?.[0] || [];
                let la = 0,
                  lo = 0;
                for (const [y, x] of r) {
                  la += y;
                  lo += x;
                }
                return r.length ? inZ(la / r.length, lo / r.length) : false;
              };
            for (const p of parts) {
              if (p.airspaces) p.airspaces = p.airspaces.filter(mid);
              if (p.aero) {
                for (const k of ['navaids', 'points', 'vrp'])
                  if (p.aero[k]) p.aero[k] = p.aero[k].filter(x => inZ(x.lat, x.lon));
                if (p.aero.airways) p.aero.airways = p.aero.airways.filter(w => inZ(w.a.lat, w.a.lon) || inZ(w.b.lat, w.b.lon));
              }
              if (p.moraCells) p.moraCells = p.moraCells.filter(c => inZ(c.lat, c.lon));
            }
          }
        }
        const before = base.airspaces.length;
        for (const p of parts) {
          for (const a of p.airspaces || []) a.src ||= src.id;
          if (cover.length && p.airspaces) p.airspaces = p.airspaces.filter(a => !inFrance(a));
          AS.merge(base, p, {
            src: src.id,
            zoneOf: x => ZONE_OF.get(x),
            log: airwayLog
          });
        }
        bySource[src.id] = {
          files: list.length,
          airspaces: base.airspaces.length - before
        };
      }
    let enr51Joined = 0;
    if (base
      .enr51
    ) { // SOG-0462 lot B : l'ENR 5.1 complète les R / D / P (nature du danger, organisme et conditions) ; la table brute n'est pas gardée dans la base
      enr51Joined = joinEnr51(base.airspaces, base.enr51);
      delete base.enr51;
    }
    authFromRemarks(base
      .airspaces
    ); // SOG-0462 (recette refusée) : le gestionnaire et les conditions d'entrée des remarques, quand l'ENR 5.1 n'a rien donné
    base.sources = Z ? {
      zones: Object.keys(zs.on).filter(id => Z.isOn(id, zs))
    } : {};
    base.xmlInventoryData = inventory.map(i => ({
      name: i.file.name,
      role: i.role,
      mb: (i.file.size / 1048576).toFixed(1)
    }));
    const report = {
      airac,
      skipped: base.skippedXml,
      xmlCount: inventory.length,
      aixmAirspaces: aixmAirspaces.length,
      noCities: !city,
      citiesWhy: city ? '' : appAssetWhy,
      noMora: !moraFile,
      bySource,
      airways: airwayLog.airways || null,
      enr51: enr51Joined,
      timings,
      zones: {
        aar: aarZones,
        nat: natZone
      }
    };
    /** À appeler après l'enregistrement : clôt la dernière étape, fixe report.total (ms) et annonce « Terminé ». */
    report.finish = () => {
      timings.push([phase, performance.now() - phaseAt]);
      report.total = performance.now() - t0;
      progress('Terminé', 1);
    };
    return {
      base,
      report
    };
  }
  /** Relit le dossier SIA mémorisé (__sia, ou dir) et mémorise la base. request : demander l'autorisation si besoin
   *  (à appeler depuis un clic). Résultat de build(). */
  async function rebuild({
    dir = null,
    request = true,
    progress,
    signal
  } = {}) {
    if (!dir) {
      const st = await window.FileAccess?.status?.('__sia');
      if (!st?.handle) throw new Error(
        'Dossier SIA non choisi : Paramètres › Installation › Sources et dossiers (dossier des données).');
      dir = st.handle;
      if (st.permission !== 'granted') {
        if (!request || await dir.requestPermission({
            mode: 'readwrite'
          }) !== 'granted') throw new Error('Accès au dossier SIA refusé.');
      }
    }
    // dossier des données (publication de la base par zone) : autorisation demandée maintenant, pendant le clic
    const pub = await pubDir(request);
    progress?.(`Liste des fichiers du dossier « ${dir.name} »…`, 0);
    const extra = await extraFiles(dir, {
        request
      }),
      root = await filesOf(dir),
      inputs = await inputsOf(dir, {
        root,
        extra
      }); // avant la lecture : ce que la base va contenir
    const r = await build(root, {
      folderName: dir.name,
      progress,
      signal,
      extra
    });
    await put(r.base, {
      inputs
    });
    progress?.(L(T.publishing), 1);
    r.report.published = await publish(pub, r.base, r.report).catch(e => ({
      error: e?.message || String(e)
    }));
    r.report.finish();
    return r;
  }

  // ===================================================================== base publiée dans le dépôt des données
  // Poste avec lanceur : à chaque reconstruction, la base est aussi écrite zone par zone dans le dossier des données,
  // data/sia/base/<zone>/<cycle>.json (une zone, JSON en clair, sans les villes ; un fichier changé seulement si son
  // contenu change) et data/sia/base/cities.json, envoyés par « Synchroniser » (tools/data_sync.py, POOL). Mode GitHub :
  // get() lit les fichiers publiés (fetch des adresses data/… détourné vers le dépôt : requêtes conditionnelles), recolle
  // les zones (joinZones) et garde la base dans ce navigateur ; contrôle au plus toutes les 10 minutes, relecture
  // seulement si un fichier a changé (siaBaseGh:v1 : fichiers lus et leur ETag).
  const PUB = 'sia/base/',
    PUB_FILE = /^sia\/base\/([a-z0-9_-]+)\/(\d{4}-\d{2}-\d{2})\.json$/,
    GH_MARK = 'siaBaseGh:v1',
    GH_EVERY = 10 * 60e3;
  const ghOn = () => !!window.GitHubData?.on?.();
  /** Dossier des données autorisé en écriture { dir } (demande d'accès si request, pendant un clic), sinon { why }. */
  async function pubDir(request) {
    const FA = window.FileAccess,
      st = await FA?.status?.('__data').catch(() => null);
    if (!st?.handle) return {
      why: L(T.pubNoDir)
    };
    let ok = st.permission === 'granted';
    if (!ok && request) try {
      ok = await st.handle.requestPermission({
        mode: 'readwrite'
      }) === 'granted';
    } catch {
      ok = false; // plus de geste de l'utilisateur en cours
    }
    if (!ok) return {
      why: L(T.pubNoDir)
    };
    if (await FA.sameAsServed?.('__data', st.handle) === false) return {
      why: L(T.pubOther)
    };
    return {
      dir: st.handle
    };
  }
  // ---- secteurs d'une même famille qui se recouvrent avec des planchers différents (statistique de construction)
  // openAIP code certains secteurs de l'AIP en disques qui contiennent l'aérodrome (Dublin CTA 3 à 6 : les secteurs annulaires
  // de l'AIP sans leur frontière intérieure) ; la base reproduit la source et ne coupe rien. Cette vérification le SIGNALE
  // seulement : une statistique par zone (meta.overlaps) et un drapeau sur chaque espace concerné (ovl, la famille), que la
  // fiche de point de la Carte lit pour sa note. Des couches verticales d'une même structure peuvent aussi se recouvrir
  // légitimement : rien n'est retiré ni modifié dans les contours.
  /** Famille d'un espace : le nom sans son numéro ou sa lettre de secteur (« DUBLIN CTA 3 » → « DUBLIN CTA »), la même règle
   *  que la note de la fiche de point (modules/maps/lv.js). */
  const familyName = a => String(a.name || '').toUpperCase().replace(/(\s+(\d+[A-Z]?|[A-Z]))+$/, '').trim();
  const OVL_TOL = .005, // degrés (≈ 0,3 NM) : un recouvrement plus mince qu'un tracé approché des frontières communes n'en est pas un
    OVL_FLOOR_FT = 20, // deux planchers à moins de 20 ft l'un de l'autre sont le même (mètres arrondis)
    OVL_MAX = 50; // familles détaillées dans la statistique (le total est toujours donné)
  /** Vrai si les deux anneaux (suites de x, y à plat) se recouvrent d'une surface réelle : un sommet de l'un à plus de OVL_TOL
   *  à l'intérieur de l'autre, ou deux côtés qui se croisent franchement (extrémités à plus de OVL_TOL de la droite de l'autre,
   *  de part et d'autre). Deux secteurs voisins qui partagent une frontière, même un peu différente, ne se recouvrent pas ;
   *  deux contours identiques (couches verticales) non plus. */
  function ringsOverlap(p, q) {
    const np = p.length / 2,
      nq = q.length / 2;
    /** Position de (x, y) par rapport à l'anneau r de n sommets : dedans (pair-impair) et distance à sa frontière. */
    const probe = (x, y, r, n) => {
      let inside = false,
        d2 = Infinity;
      for (let i = 0, j = n - 1; i < n; j = i++) {
        const x0 = r[2 * j],
          y0 = r[2 * j + 1],
          x1 = r[2 * i],
          y1 = r[2 * i + 1];
        if ((y1 > y) !== (y0 > y) && x < (x0 - x1) * (y - y1) / (y0 - y1) + x1) inside = !inside;
        const dx = x1 - x0,
          dy = y1 - y0,
          l2 = dx * dx + dy * dy,
          t = l2 ? Math.max(0, Math.min(1, ((x - x0) * dx + (y - y0) * dy) / l2)) : 0;
        d2 = Math.min(d2, (x - x0 - t * dx) ** 2 + (y - y0 - t * dy) ** 2);
      }
      return {
        inside,
        d: Math.sqrt(d2)
      };
    };
    for (const [a, na, b, nb] of [
        [p, np, q, nq],
        [q, nq, p, np]
      ])
      for (let i = 0; i < na; i++) {
        const r = probe(a[2 * i], a[2 * i + 1], b, nb);
        if (r.inside && r.d > OVL_TOL) return true;
      }
    /** Côté franc de (x, y) par rapport à la droite (x0, y0)-(x1, y1) de longueur len : -1, 1, ou 0 à moins de OVL_TOL. */
    const side = (x0, y0, x1, y1, x, y, len) => {
      const d = ((x1 - x0) * (y - y0) - (y1 - y0) * (x - x0)) / len;
      return Math.abs(d) <= OVL_TOL ? 0 : d > 0 ? 1 : -1;
    };
    for (let i = 0, j = np - 1; i < np; j = i++) {
      const ax = p[2 * j],
        ay = p[2 * j + 1],
        bx = p[2 * i],
        by = p[2 * i + 1],
        la = Math.hypot(bx - ax, by - ay);
      if (!la) continue;
      for (let k = 0, m = nq - 1; k < nq; m = k++) {
        const cx = q[2 * m],
          cy = q[2 * m + 1],
          dx = q[2 * k],
          dy = q[2 * k + 1],
          lb = Math.hypot(dx - cx, dy - cy);
        if (!lb || Math.max(ax, bx) < Math.min(cx, dx) || Math.min(ax, bx) > Math.max(cx, dx) || Math.max(ay, by) < Math.min(cy, dy) ||
          Math.min(ay, by) > Math.max(cy, dy)) continue;
        if (side(cx, cy, dx, dy, ax, ay, lb) * side(cx, cy, dx, dy, bx, by, lb) < 0 && side(ax, ay, bx, by, cx, cy, la) * side(ax,
            ay, bx, by, dx, dy, la) < 0) return true;
      }
    }
    return false;
  }
  /** Vérifie, parmi les espaces d'une zone finie, les secteurs d'une même famille (type, classe, nom sans son numéro ou sa
   *  lettre de secteur, source) qui se recouvrent avec des planchers différents et un volume commun (le plafond de l'un
   *  n'est pas le plancher de l'autre : des couches superposées ne sont pas signalées). read : la lecture des limites de la
   *  base (SiaAero.limitRead : SFC = 0, FL × 100, mètres convertis ; un plancher ASFC et un plancher AMSL de même valeur sont
   *  différents). Rend { airspaces, overlaps } : airspaces, la liste où chaque espace concerné porte ovl (le nom de sa famille ;
   *  copie de surface, la liste donnée n'est pas modifiée ; un ovl périmé est retiré des autres) et overlaps, la statistique
   *  { count (familles), airspaces (espaces concernés), families: [{ family, type, cls, src, members: [noms], floors: [planchers
   *  tels qu'écrits, dans l'ordre des membres] }] } limitée à OVL_MAX familles, les plus grandes d'abord. Sans lecteur de
   *  limites : null (rien n'est vérifié, la zone garde ses espaces). */
  function sameFamilyOverlaps(airspaces, read) {
    if (typeof read !== 'function') return null;
    const groups = new Map();
    for (const a of airspaces || []) {
      const rings = (a.rings || []).filter(r => r?.length > 2);
      if (!rings.length) continue;
      const f = familyName(a),
        k = [a.type, a.cls, f, a.src].join('|');
      (groups.get(k) || groups.set(k, {
        family: f,
        type: a.type || '',
        cls: a.cls || '',
        src: a.src || '',
        list: []
      }).get(k)).list.push({
        a,
        rings
      });
    }
    const flagged = new Map(), // espace → famille
      families = [];
    for (const g of groups.values()) {
      if (g.list.length < 2) continue;
      const items = [];
      for (const {
          a,
          rings
        }
        of g.list) {
        const r = read(a.lower, false),
          u = read(a.upper, true);
        if (r?.ok && Number.isFinite(r.ft)) items.push({ // plancher illisible : on ne dit rien
          a,
          rings,
          ft: r.ft,
          rel: !!r.rel,
          up: u?.ok && Number.isFinite(u.ft) && !u.unl ? u.ft : Infinity // plafond illisible ou sans limite : jusqu'en haut
        });
      }
      if (items.length < 2) continue;
      // projection plane commune au groupe (degrés de longitude réduits à la latitude moyenne)
      const kx = Math.cos(items.reduce((s, it) => s + it.rings[0][0][0], 0) / items.length * Math.PI / 180);
      for (const it of items) {
        let s = 90,
          w = 180,
          n = -90,
          e = -180;
        it.flat = it.rings.map(r => {
          const f = new Float64Array(2 * r.length);
          r.forEach(([y, x], i) => {
            f[2 * i] = x * kx;
            f[2 * i + 1] = y;
            s = Math.min(s, y);
            n = Math.max(n, y);
            w = Math.min(w, x * kx);
            e = Math.max(e, x * kx);
          });
          return f;
        });
        it.box = [s, w, n, e];
      }
      const hit = new Set();
      for (let i = 0; i < items.length; i++)
        for (let j = i + 1; j < items.length; j++) {
          const A = items[i],
            B = items[j];
          if (A.rel === B.rel && Math.abs(A.ft - B.ft) <= OVL_FLOOR_FT) continue;
          // couches l'une sur l'autre (le plafond de l'une est le plancher de l'autre) : pas de volume commun
          if (A.up - B.ft <= OVL_FLOOR_FT || B.up - A.ft <= OVL_FLOOR_FT) continue;
          if (A.box[0] > B.box[2] || B.box[0] > A.box[2] || A.box[1] > B.box[3] || B.box[1] > A.box[3]) continue;
          if (A.flat.some(p => B.flat.some(q => ringsOverlap(p, q)))) {
            hit.add(A);
            hit.add(B);
          }
        }
      if (!hit.size) continue;
      const members = items.filter(it => hit.has(it));
      for (const it of members) flagged.set(it.a, g.family);
      families.push({
        family: g.family,
        type: g.type,
        cls: g.cls,
        src: g.src,
        members: members.map(it => it.a.name),
        floors: members.map(it => it.a.lower ?? '')
      });
    }
    families.sort((x, y) => y.members.length - x.members.length || (x.family < y.family ? -1 : 1));
    return {
      airspaces: (airspaces || []).map(a => {
        if (flagged.has(a)) return {
          ...a,
          ovl: flagged.get(a)
        };
        if (!('ovl' in a)) return a;
        const {
          ovl,
          ...rest
        } = a;
        return rest;
      }),
      overlaps: {
        count: families.length,
        airspaces: flagged.size,
        families: families.slice(0, OVL_MAX)
      }
    };
  }

  /** Base découpée par zone : { zone: morceau }. Chaque élément va à la zone de son fichier (ZONE_OF), sinon à la zone
   *  qui contient sa position (X-Plane, MORA, obstacles), sinon à la zone principale (France si active) ; les autres
   *  champs (cycle, axes ENR 5.7, fichiers analysés…) vont à la zone principale. meta : report.zones de build. mainZone :
   *  la zone principale si ce n'est pas la France (ou la première). */
  function splitZones(b, zones, Z, meta = {}, mainZone = null) {
    const home = mainZone || (zones.includes('fr') ? 'fr' : zones[0]),
      parts = Object.fromEntries(zones.map(z => [z, {
        airspaces: [],
        aero: {},
        obstacleMax: {},
        moraCells: [],
        aarXmlExtra: []
      }])),
      tests = m => Z ? zones.map(z => [z, Z.inZones([z], m)]) : [],
      near = tests(0),
      wide = tests(.5);
    /** Zone qui contient la position (contour, puis contour élargi d'un demi-degré) ; '' si aucune. */
    const geoOf = (lat, lon) => Number.isFinite(lat) && Number.isFinite(lon) ? (near.find(([, f]) => f(lat, lon)) || wide.find(([, f]) =>
      f(lat, lon)))?.[0] || '' : '';
    const zoneOf = (x, lat, lon) => {
      const z = ZONE_OF.get(x);
      return parts[z] ? z : geoOf(lat, lon) || home;
    };
    /** Barycentre des sommets [lat, lon] du premier anneau d'un espace. */
    const mid = a => {
      const r = a.rings?.[0] || [];
      let la = 0,
        lo = 0;
      for (const [y, x] of r) {
        la += y;
        lo += x;
      }
      return r.length ? [la / r.length, lo / r.length] : [NaN, NaN];
    };
    for (const a of b.airspaces || []) parts[zoneOf(a, ...mid(a))].airspaces.push(a);
    for (const [k, v] of Object.entries(b.aero || {})) {
      if (!Array.isArray(v)) {
        parts[home].aero[k] = v;
        continue;
      }
      for (const x of v) {
        const at = x?.a || x || {}; // voie aérienne : son extrémité a
        (parts[zoneOf(x, at.lat, at.lon)].aero[k] ||= []).push(x);
      }
    }
    for (const [k, v] of Object.entries(b.obstacleMax || {})) {
      const [la, lo] = k.split('|').map(Number);
      parts[geoOf(la + .5, lo + .5) || home].obstacleMax[k] = v;
    }
    for (const c of b.moraCells || []) parts[geoOf(c.lat + (c.latStep || 1) / 2, c.lon + (c.lonStep || 1) / 2) || home].moraCells.push(c);
    (b.aarXmlExtra || []).forEach((t, i) => parts[parts[meta.aar?.[i]] ? meta.aar[i] : home].aarXmlExtra.push(t));
    if (b.natTracks) parts[parts[meta.nat] ? meta.nat : parts.nat ? 'nat' : home].natTracks = b.natTracks;
    const SPLIT = new Set(['airspaces', 'aero', 'obstacleMax', 'moraCells', 'aarXmlExtra', 'natTracks', 'cities', 'citiesCount',
      'sources', 'cachedAt', 'parserVersion', 'outdated', 'overlaps'
    ]);
    for (const [k, v] of Object.entries(b))
      if (!SPLIT.has(k)) parts[home][k] = v;
    // les espaces de chaque zone sont définitifs : secteurs d'une même famille qui se recouvrent avec des planchers différents,
    // signalés (drapeau ovl sur les espaces, statistique overlaps de la zone) et jamais corrigés ; sans lecteur de limites
    // (SiaAero.limitRead), rien n'est vérifié et la zone n'a pas de statistique
    for (const p of Object.values(parts)) {
      const o = sameFamilyOverlaps(p.airspaces, window.SiaAero?.limitRead);
      if (o) {
        p.airspaces = o.airspaces;
        p.overlaps = o.overlaps;
      }
    }
    return parts;
  }
  /** Base recollée à partir des morceaux publiés (un par zone) : la France d'abord, puis les autres zones. */
  function joinZones(list) {
    const b = {
      airspaces: [],
      aero: {},
      obstacleMax: {},
      moraCells: [],
      aarXmlExtra: [],
      sources: {
        zones: []
      },
      cachedAt: 0
    };
    let version = VERSION;
    for (const p of [...list].sort((x, y) => (y.zone === 'fr') - (x.zone === 'fr'))) {
      const {
        airspaces,
        aero,
        obstacleMax,
        moraCells,
        aarXmlExtra,
        natTracks,
        overlaps, // statistique de la zone : se recalcule à la publication
        zone,
        cycle,
        schema,
        updated_at,
        cachedAt,
        parserVersion,
        ...rest
      } = p;
      b.airspaces.push(...(airspaces || []));
      for (const [k, v] of Object.entries(aero || {})) {
        if (Array.isArray(v))(b.aero[k] ||= []).push(...v);
        else b.aero[k] = v;
      }
      Object.assign(b.obstacleMax, obstacleMax || {});
      b.moraCells.push(...(moraCells || []));
      b.aarXmlExtra.push(...(aarXmlExtra || []));
      if (natTracks) b.natTracks = natTracks;
      for (const [k, v] of Object.entries(rest))
        if (!(k in b)) b[k] = v;
      b.sources.zones.push(zone);
      b.cachedAt = Math.max(b.cachedAt, +cachedAt || 0);
      version = Math.min(version, +parserVersion || VERSION);
    }
    b.parserVersion = version;
    return b;
  }
  /** Texte d'un fichier d'un dossier (handle) ; null s'il est absent. */
  const fileText = async (d, name) => {
    try {
      return await (await (await d.getFileHandle(name)).getFile()).text();
    } catch {
      return null;
    }
  };
  /** Écrit (remplace) un fichier texte dans un dossier (handle). */
  async function writeText(d, name, text) {
    const w = await (await d.getFileHandle(name, {
      create: true
    })).createWritable();
    await w.write(text);
    await w.close();
  }
  /** Publie la base b dans le dossier des données (pub : pubDir) : un fichier par zone active, cycle du nom = cycle de la
   *  base (sinon le cycle AIRAC en vigueur) ; un fichier n'est réécrit que si son contenu change (hors dates), les
   *  cycles plus anciens de la zone sont retirés ; villes à part. Retour : { cycle, zones, unchanged, mb, cities } ou
   *  { skipped: raison }. */
  async function publish(pub, b, report = {}) {
    if (!pub?.dir) return {
      skipped: pub?.why || ''
    };
    const Z = await needZones(),
      zones = b.sources?.zones?.length ? b.sources.zones : ['fr'],
      cycle = b.airac || window.Airac?.cycle?.()?.date || new Date().toISOString().slice(0, 10),
      parts = splitZones(b, zones, Z, report.zones),
      at = new Date().toISOString(),
      name = `${cycle}.json`,
      out = {
        cycle,
        zones: [],
        unchanged: [],
        mb: 0,
        cities: false
      };
    let d = pub.dir;
    for (const n of ['sia', 'base']) d = await d.getDirectoryHandle(n, {
      create: true
    });
    for (const [z, p] of Object.entries(parts)) {
      const zd = await d.getDirectoryHandle(z, {
          create: true
        }),
        body = {
          schema: 1,
          zone: z,
          cycle,
          parserVersion: VERSION,
          ...p
        },
        old = await fileText(zd, name);
      let same = false;
      if (old) try {
        const o = JSON.parse(old);
        delete o.updated_at;
        delete o.cachedAt;
        same = JSON.stringify(o) === JSON.stringify(body);
      } catch {
        same = false;
      }
      if (same) out.unchanged.push(z);
      else {
        const text = JSON.stringify({
          ...body,
          cachedAt: b.cachedAt || Date.now(),
          updated_at: at
        });
        await writeText(zd, name, text);
        out.zones.push(z);
        out.mb += text.length / 1048576;
      }
      for await (const h of zd.values())
      if (h.kind === 'file' && /^\d{4}-\d{2}-\d{2}\.json$/.test(h.name) && h.name !== name) await zd.removeEntry(h.name).catch(
        () => {});
    }
    const villes = Array.isArray(b.cities) ? b.cities : await cities();
    if (villes.length) {
      const text = JSON.stringify({
        schema: 1,
        cities: villes.map(plainCity)
      });
      if (await fileText(d, 'cities.json') !== text) {
        await writeText(d, 'cities.json', text);
        out.cities = true;
        out.mb += text.length / 1048576;
      }
    }
    // format découpé (V3, frame/aerodb : une sorte par fichier, villes par zone), écrit à côté de l'ancien pendant la
    // transition
    out.split = await publishSplit(d, parts, {
      cycle,
      at,
      villes,
      zones: Object.keys(parts),
      Z
    });
    out.mb += out.split.mb;
    return out;
  }
  // ---- format découpé (V3) : sia/base/<zone>/<cycle>/<sorte>.json — airspaces, aerodromes, navaids, points, vrp,
  // airways, obstacles, mora (cases MORA), obstaclemax (maximum par case), cities (villes de la zone), meta (cycle,
  // axes AAR, tracks NAT, fichiers analysés…) — ; sia/base/cities_major.json (grandes villes du monde, recherche hors
  // emprise) ; sia/base/index.json (manifeste : cycle, préfixes OACI des aérodromes et tailles par zone, zones des
  // autres postes gardées). Un fichier n'est réécrit que si son contenu change (hors date) ; les cycles plus anciens
  // d'une zone publiée sont retirés.
  const SPLIT_KINDS = ['aerodromes', 'navaids', 'points', 'vrp', 'airways', 'obstacles'],
    MAJOR_POP = 100000; // habitants : seuil de l'index des grandes villes
  /** Réglages (forme de AeroZones.settings) d'une construction de zones données : elles seules actives, leurs sources sous licence
   *  d'usage personnel et X-Plane décochées sauf celles de `personal` (déclaration du propriétaire, SPEC du module Données § 10.1). */
  const zoneSettings = (Z, zones, personal = []) => {
    const list = [].concat(zones),
      off = Object.fromEntries(Object.entries(Z.SOURCES).filter(([id, s]) => s.personal && !personal.includes(id)).map(([id]) => [id,
        false
      ]));
    return {
      on: Object.fromEntries(list.map(z => [z, true])),
      src: Object.fromEntries(list.map(z => [z, {
        ...off
      }]))
    };
  };
  /** Zones dans l'ordre du découpage : la France d'abord (zone principale, jamais absente du découpage), puis les autres par ordre
   *  alphabétique ; l'ordre départage les éléments qui touchent la marge de deux zones, quel que soit l'ordre demandé. */
  const splitOrder = zones => ['fr', ...[...new Set(zones)].filter(z => z !== 'fr').sort()];
  /** Textes prêts à écrire d'une zone : ses 12 fichiers (updated_at = at), son entrée du manifeste et les grandes villes. */
  function zoneTexts(zone, part, cities, base, cycle, at) {
    const bodies = zoneBodies(zone, part, {
        cycle,
        cities
      }),
      texts = {},
      sizes = {};
    for (const [kind, body] of Object.entries(bodies)) sizes[kind] = (texts[`${kind}.json`] = JSON.stringify({
      ...body,
      updated_at: at
    })).length;
    texts['manifest.json'] = JSON.stringify(zoneEntry(cycle, part, sizes));
    texts['cities_major.json'] = JSON.stringify({
      ...majorCities(base.cities),
      updated_at: at
    });
    return texts;
  }
  /** Construit PLUSIEURS zones d'un coup, comme la page V2 (build de toutes, puis splitZones et zoneBodies / zoneEntry, les mêmes
   *  fonctions que publishSplit) sans toucher aux réglages de l'utilisateur ni à la base mémorisée : la sortie de chaque zone est
   *  celle de la page, octet pour octet (updated_at mis à part). onZone(zone, textes) est appelée pour chaque zone dans l'ordre du
   *  découpage, dès que son texte est prêt (le lanceur la remet zone après zone : tools/regen/base.py, frame/aerodb/build/headless.js).
   *  La zone principale est la France même si elle n'est pas construite (priorityRings : ses contours, priorityRingsFromXmlSia).
   *  cycles : { zone: cycle } — le cycle sous lequel une zone est écrite quand ce n'est pas celui du SIA (sa propre source datée, ou le
   *  cycle en vigueur pour une zone sans AIRAC : tools/aero_cycles.py) ; absent, toutes prennent cycle. Rend { base, report, cycle }. */
  async function buildZones(files, {
    zones,
    cycle = '',
    cycles = {},
    at = new Date().toISOString(),
    personal = [],
    extra = {},
    priorityRings = null,
    folderName = 'Dossier SIA',
    progress,
    signal,
    onZone
  }) {
    const Z = await needZones();
    if (!Z) throw new Error('Zones de données absentes (aero_zones.js)');
    const together = splitOrder(zones),
      r = await build(files, {
        folderName,
        progress,
        signal,
        extra,
        settings: zoneSettings(Z, together.filter(z => zones.includes(z)), personal),
        priorityRings
      });
    if (cycle && r.base.airac && r.base.airac !== cycle) throw new Error(`Cycle ${r.base.airac} des fichiers du SIA, ${cycle} demandé`);
    cycle ||= r.base.airac;
    if (!cycle) throw new Error('Cycle inconnu : aucun fichier du SIA daté');
    const parts = splitZones(r.base, together, Z, r.report.zones, 'fr'),
      cities = citiesByZone(r.base.cities, together, Z);
    for (const zone of together.filter(z => zones.includes(z))) await onZone(zone, zoneTexts(zone, parts[zone], cities[zone], r.base,
      Object.hasOwn(cycles, zone) ? cycles[zone] : cycle, at));
    return {
      base: r.base,
      report: r.report,
      cycle
    };
  }
  /** Écrit name dans le dossier d (handle) si son contenu (hors updated_at) change ; rend la taille écrite (0 : inchangé). */
  async function writeIfChanged(d, name, body, at) {
    const old = await fileText(d, name);
    if (old) try {
      const o = JSON.parse(old);
      delete o.updated_at;
      if (JSON.stringify(o) === JSON.stringify(body)) return 0;
    } catch {
      /* illisible : réécrit */
    }
    const text = JSON.stringify({
      ...body,
      updated_at: at
    });
    await writeText(d, name, text);
    return text.length;
  }
  /** Index léger des terrains d'une zone (V3 : frame/aerodb SPEC § 2) : les terrains à code OACI seulement, en lignes
   *  compactes { fields, rows } — code, nom, position, altitude, axe de piste, déclinaison —, lu par l'appli Pilote
   *  pour trouver un terrain ou ceux d'une route sans lire aerodromes.json (dix fois plus lourd). */
  const AEROINDEX_FIELDS = ['icao', 'name', 'lat', 'lon', 'elev', 'bearing', 'magVar',
    'hardLen', 'type', 'nature'
  ]; // hardLen : la plus longue piste en dur en mètres (SOG-0158 : les terrains principaux d'un pays), null si la source ne la dit pas ; type : AD, AH, HP (hélistation) ou MIL, pour mettre les civils d'abord ; nature : le code de la liste fermée d'AeroSources.AERO_NATURE (« ferme »…), null pour un terrain ordinaire ; colonne ajoutée à la fin, un index d'avant elle ne l'a pas : aucun lecteur ne l'exige

  function aeroIndex(list) {
    const n = (v, d) => {
      const x = parseFloat(v);
      return Number.isFinite(x) ? Math.round(x * 10 ** d) / 10 ** d : null;
    };
    const natures = Object.values(window.AeroSources?.AERO_NATURE ||
    {}); // la liste fermée du lecteur ; un enregistrement hors liste (donnée non fiable) n'a pas de nature
    return {
      fields: AEROINDEX_FIELDS,
      // SOG-0466 : une hélistation du SIA sans code OACI entre sous son CODE DE LISTE (« LF418 ») : la complétion des champs de terrain la propose par ce code et par son nom ; la fiche garde `icao` vide (« OACI ou rien »)
      rows: (list || []).filter(a => /^[A-Z]{4}$/.test(String(a?.icao || '').toUpperCase()) || a?.type === 'HP' && /^[A-Z]{2}\d{3}$/.test(
        String(a?.id || ''))).map(a => [String(a.icao || a.id).toUpperCase(),
        String(a.name || ''), n(a.lat, 5), n(a.lon, 5), n(a.elev, 0), n(a.bearing, 0), n(a.magVar, 2), n(a.hardLen, 0),
        /^(AD|AH|HP|MIL)$/.test(String(a.type || '').toUpperCase()) ? String(a.type).toUpperCase() : 'AD',
        natures.includes(a.nature) ? a.nature : null
      ])
    };
  }
  // ===================================================================== DÉCLINAISON MAGNÉTIQUE (SOG-0928)
  // Une grille de cases d'un degré par zone, sur le modèle de la MORA (le même bloc de la construction, la même lecture : frame/aerodb, `magvar.json`). La valeur d'une case est la déclinaison PUBLIÉE des terrains, ramenée à
  // la date du cycle ; une case sans terrain est interpolée ; la grille couvre toute l'emprise des données de la zone, sans trou (l'utilisateur ne veut pas d'« inconnu » à l'écran). Ni modèle (pas de WMM), ni téléchargement.
  /** Nombre d'une valeur lue ; null si elle manque, est vide ou n'est pas un nombre (jamais 0 par défaut). */
  const numOrNull = x => x == null || x === '' ? null : Number.isFinite(+x) ? +x : null;
  /** Année décimale d'une date AAAA-MM-JJ (2026-10-29 → 2026,82) ; null si ce n'est pas une date. */
  function yearOfDate(d) {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(d || ''));
    if (!m) return null;
    const y = +m[1],
      t0 = Date.UTC(y, 0, 1),
      t1 = Date.UTC(y + 1, 0, 1),
      t = Date.UTC(y, +m[2] - 1, +m[3]);
    return Number.isFinite(t) ? y + (t - t0) / (t1 - t0) : null;
  }
  /** Déclinaison publiée d'un terrain (degrés, Est positif) ramenée à la date du cycle : valMagVar + valMagVarChg × (année du cycle − dateMagVar) ; sans année ou sans variation annuelle, la valeur publiée telle quelle ; null
   *  quand le terrain n'en publie pas. */
  function magVarAtCycle(a, cycle) {
    const v = numOrNull(a?.magVar);
    if (v == null) return null;
    const year = yearOfDate(cycle),
      y0 = numOrNull(a.magVarYear),
      g = numOrNull(a.magVarChg);
    return year != null && y0 != null && g != null ? v + g * (year - y0) : v;
  }
  const MAGVAR_NEAR = 6, // terrains les plus proches qui comptent pour une case sans terrain
    MAGVAR_FLOOR = 1e-4; // carré (en degrés²) en deçà duquel deux points sont confondus : le poids d'un terrain tout proche reste fini
  /** Grille de la déclinaison d'une zone : [{ lat, lon, magVar }] (lat, lon : coin sud-ouest de la case, degrés entiers ; magVar : degrés Est positif, deux décimales), rangée par latitude puis longitude comme les cases MORA.
   *  aerodromes : ceux de la zone ; cycle : sa date ; cells : les cases de la zone ('lat|lon'). Une case qui a des terrains qui publient la valeur de leur moyenne ; une autre, la moyenne pondérée par l'inverse du carré de la distance des
   *  MAGVAR_NEAR terrains les plus proches (jamais hors des valeurs publiées). Sans aucun terrain qui publie : [] (aucune valeur inventée, le lecteur dit « inconnue »). */
  function magVarGrid(aerodromes, cycle, cells) {
    const pts = [],
      own = new Map();
    for (const a of aerodromes || []) {
      const v = magVarAtCycle(a, cycle),
        la = numOrNull(a?.lat),
        lo = numOrNull(a?.lon);
      if (v == null || la == null || lo == null) continue;
      pts.push([la, lo, v]);
      const k = `${Math.floor(la)}|${Math.floor(lo)}`;
      (own.get(k) || own.set(k, []).get(k)).push(v);
    }
    if (!pts.length) return [];
    const keys = [...new Set(cells)].map(k => k.split('|').map(Number)).filter(([la, lo]) => Number.isFinite(la) && Number.isFinite(lo))
      .sort((p, q) => p[0] - q[0] || p[1] - q[1]);
    return keys.map(([la0, lo0]) => {
      const here = own.get(`${la0}|${lo0}`);
      if (here) return {
        lat: la0,
        lon: lo0,
        magVar: Math.round(here.reduce((s, v) => s + v, 0) / here.length * 100) / 100
      };
      const la = la0 + .5,
        lo = lo0 + .5,
        kx = Math.cos(la * Math.PI / 180),
        best = []; // [d², valeur] des plus proches, du plus proche au plus loin
      for (const [pla, plo, v] of pts) {
        let dx = Math.abs(plo - lo);
        if (dx > 180) dx = 360 - dx;
        const d2 = (dx * kx) ** 2 + (pla - la) ** 2;
        if (best.length < MAGVAR_NEAR || d2 < best[best.length - 1][0]) {
          let i = best.length;
          while (i && best[i - 1][0] > d2) i--;
          best.splice(i, 0, [d2, v]);
          if (best.length > MAGVAR_NEAR) best.pop();
        }
      }
      let sw = 0,
        s = 0;
      for (const [d2, v] of best) {
        const w = 1 / Math.max(d2, MAGVAR_FLOOR);
        sw += w;
        s += w * v;
      }
      return {
        lat: la0,
        lon: lo0,
        magVar: Math.round(s / sw * 100) / 100
      };
    });
  }
  /** Les cases d'un degré d'une zone : celles de son contour (centre dans le contour), celles que couvrent ses données (coverage : espaces, voies, points…, donc la mer des FIR) ; 'lat|lon'. */
  function magVarCells(zone, part) {
    const out = new Set(window.AeroZones?.cellsOf?.(zone) || []);
    for (const [la, ranges] of Object.entries(coverage(part)))
      for (const [x0, x1] of ranges)
        for (let x = x0; x <= x1; x++) out.add(`${la}|${x}`);
    return out;
  }
  /** Ville publiée : sans son pays (cc ne sert qu'à la ranger ; les fichiers publiés gardent leur taille). */
  const plainCity = ({
    cc,
    ...c
  }) => c;
  /** Zone d'une position parmi zones (contour, puis contour élargi d'un demi-degré) ; '' si aucune. */
  function zoneLocator(zones, Z) {
    const tests = m => Z ? zones.map(z => [z, Z.inZones([z], m)]) : [],
      near = tests(0),
      wide = tests(.5);
    return (lat, lon) => Number.isFinite(lat) && Number.isFinite(lon) ? (near.find(([, f]) => f(lat, lon)) || wide.find(([, f]) => f(lat,
      lon)))?.[0] || '' : '';
  }
  /** Cases d'un degré couvertes par les données d'une zone, pour que la V3 (frame/aerodb) ne lise une zone que si ses
   *  données touchent l'emprise demandée (les cadres des pays débordent : celui de l'Espagne couvre le sud de la France) :
   *  points (aérodromes, balises, points, VRP, obstacles), cases MORA, voies (échantillonnées tous les 0,25°), espaces
   *  (cases traversées par leurs contours, et celles dont le centre est dedans). Rend { "lat": [[lon0, lon1], …] }
   *  (plages de longitudes par ligne de latitude). */
  function coverage({
    airspaces = [],
    aero = {},
    moraCells = []
  } = {}) {
    const set = new Set(),
      // la longitude d'une case ramenée dans [-180, 180[ (un anneau ramené d'un seul tenant de part et d'autre de l'antiméridien dépasse 180)
      wrapX = x => ((x + 180) % 360 + 360) % 360 - 180,
      add = (lat, lon) => {
        if (Number.isFinite(lat) && Number.isFinite(lon)) set.add(`${Math.floor(lat)}|${wrapX(Math.floor(lon))}`);
      },
      // un anneau qui passe l'antiméridien (un saut de plus de 180° entre deux sommets) : ses longitudes négatives sont portées de +360 (SOG-0356 : les Aléoutiennes ; sans cela le contour ordinaire couvrait toute la largeur et la zone des États-Unis était « touchée » par Paris)
      unwrap = r => r.some((p, i) => i && Math.abs(p[1] - r[i - 1][1]) > 180) ? r.map(([la, lo]) => [la, lo < 0 ? lo + 360 : lo]) : r,
      line = (a, b0) => {
        const b = Math.abs(b0[1] - a[1]) > 180 ? [b0[0], b0[1] + (b0[1] < a[1] ? 360 : -360)] : b0;
        const n = Math.max(1, Math.ceil(Math.max(Math.abs(b[0] - a[0]), Math.abs(b[1] - a[1])) / .25));
        for (let k = 0; k <= n; k++) add(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n);
      };
    for (const k of ['aerodromes', 'navaids', 'points', 'vrp', 'obstacles'])
      for (const x of aero[k] || []) add(+x.lat, +x.lon);
    for (const w of aero.airways || [])
      if (Number.isFinite(+w?.a?.lat) && Number.isFinite(+w?.b?.lat)) line([+w.a.lat, +w.a.lon], [+w.b.lat, +w.b.lon]);
    for (const c of moraCells) add(+c.lat + .5, +c.lon + .5);
    for (const a of airspaces) {
      const rings = (a.rings || []).filter(r => r?.length > 2).map(unwrap);
      if (!rings.length) continue;
      let s = 90,
        n = -90,
        w = 180,
        e = -180;
      for (const r of rings)
        for (let i = 0; i < r.length; i++) {
          const [la, lo] = r[i];
          s = Math.min(s, la);
          n = Math.max(n, la);
          w = Math.min(w, lo);
          e = Math.max(e, lo);
          if (i) line(r[i - 1], r[i]);
        }
      // intérieur : cases dont le centre est dans un anneau (règle pair-impair)
      for (let y = Math.floor(s); y <= Math.floor(n); y++)
        for (let x = Math.floor(w); x <= Math.floor(e); x++) {
          const la = y + .5,
            lo = x + .5;
          if (rings.some(r => {
              let c = false;
              for (let i = 0, j = r.length - 1; i < r.length; j = i++)
                if ((r[i][0] > la) !== (r[j][0] > la) && lo < (r[j][1] - r[i][1]) * (la - r[i][0]) / (r[j][0] - r[i][0]) + r[i][1])
                  c = !c;
              return c;
            })) set.add(`${y}|${wrapX(x)}`);
        }
    }
    const rows = {};
    for (const k of set) {
      const [y, x] = k.split('|').map(Number);
      (rows[y] ||= []).push(x);
    }
    const out = {};
    for (const y of Object.keys(rows).sort((a, b) => a - b)) {
      const xs = rows[y].sort((a, b) => a - b),
        ranges = [];
      for (const x of xs) {
        const last = ranges[ranges.length - 1];
        if (last && x === last[1] + 1) last[1] = x;
        else ranges.push([x, x]);
      }
      out[y] = ranges;
    }
    return out;
  }
  /** Villes rangées par zone : dans la zone de leur pays (GeoNames) quand ce pays a une zone, publiée ici ou non ; sinon (pays
   *  sans zone : outre-mer, micro-États ; ville sans pays, base d'avant cette règle) dans la zone dont le contour la contient.
   *  zones : les zones publiées ensemble ; { zone: [ville…] } (une ville dont la zone n'est pas publiée est écartée). */
  function citiesByZone(villes, zones, Z) {
    const locate = zoneLocator(zones, Z),
      byZone = Object.fromEntries(zones.map(z => [z, []]));
    for (const c of villes || []) {
      const z = c.cc && Z?.ringsOf?.(c.cc)?.length ? c.cc : locate(+c.lat, +c.lon);
      if (byZone[z]) byZone[z].push(plainCity(c));
    }
    return byZone;
  }
  /** Corps (avant sérialisation, sans updated_at) des fichiers d'UNE zone du format découpé : { sorte: { schema, zone, cycle,
   *  kind, parserVersion, data } } ; p : le morceau de la zone (splitZones), cities : ses villes (citiesByZone). Un seul
   *  calcul pour la publication par le navigateur (publishSplit) et pour la construction sur le poste (buildZones). */
  function zoneBodies(z, p, {
    cycle,
    cities
  }) {
    const {
      airspaces,
      aero = {},
      moraCells,
      obstacleMax,
      ...rest
    } = p,
    other = Object.fromEntries(Object.entries(aero).filter(([k]) => !SPLIT_KINDS.includes(k))),
      files = {
        airspaces: airspaces || [],
        ...Object.fromEntries(SPLIT_KINDS.map(k => [k, aero[k] || []])),
        aeroindex: aeroIndex(aero.aerodromes),
        mora: moraCells || [],
        magvar: magVarGrid(aero.aerodromes, cycle, magVarCells(z,
          p)), // SOG-0928 : la déclinaison, une valeur par case d'un degré de la zone
        obstaclemax: obstacleMax || {},
        cities: cities || [],
        meta: {
          ...rest,
          ...(Object.keys(other).length ? {
            aero: other
          } : {})
        }
      };
    return Object.fromEntries(Object.entries(files).map(([kind, data]) => [kind, {
      schema: 2,
      zone: z,
      cycle,
      kind,
      parserVersion: VERSION,
      data
    }]));
  }
  /** Entrée de la zone dans le manifeste (index.json) : cycle, préfixes OACI des aérodromes, tailles (Ko) de ses fichiers,
   *  cases couvertes ; sizes : { sorte: octets }. */
  function zoneEntry(cycle, p, sizes) {
    return {
      cycle,
      prefixes: [...new Set(((p.aero || {}).aerodromes || []).map(a => String(a.icao || '').slice(0, 2).toUpperCase()).filter(x =>
        /^[A-Z]{2}$/.test(x)))].sort(),
      kb: Object.fromEntries(Object.entries(sizes).map(([k, n]) => [k, Math.ceil(n / 1024)])),
      cells: coverage(p)
    };
  }
  /** Grandes villes du monde (index de recherche hors emprise), corps de cities_major.json. */
  const majorCities = villes => ({
    schema: 2,
    kind: 'cities_major',
    minPopulation: MAJOR_POP,
    data: (villes || []).filter(c => (+c.population || 0) >= MAJOR_POP).map(plainCity)
  });
  async function publishSplit(d, parts, {
    cycle,
    at,
    villes,
    zones,
    Z
  }) {
    const res = {
        files: 0,
        unchanged: 0,
        mb: 0
      },
      byZone = citiesByZone(villes, zones, Z),
      count = n => {
        if (n) {
          res.files++;
          res.mb += n / 1048576;
        } else res.unchanged++;
        return n;
      };
    const manifest = {};
    for (const [z, p] of Object.entries(parts)) {
      const zd = await d.getDirectoryHandle(z, {
          create: true
        }),
        cd = await zd.getDirectoryHandle(cycle, {
          create: true
        }),
        bodies = zoneBodies(z, p, {
          cycle,
          cities: byZone[z]
        }),
        sizes = {};
      for (const [kind, body] of Object.entries(bodies)) sizes[kind] = count(await writeIfChanged(cd, `${kind}.json`, body, at)) || (
        await fileText(cd, `${kind}.json`) || '').length;
      for await (const h of zd.values())
      if (h.kind === 'directory' && /^\d{4}-\d{2}-\d{2}$/.test(h.name) && h.name !== cycle) await zd.removeEntry(h.name, {
        recursive: true
      }).catch(() => {});
      manifest[z] = zoneEntry(cycle, p, sizes);
    }
    count(await writeIfChanged(d, 'cities_major.json', majorCities(villes), at));
    // manifeste : zones de ce poste remplacées, celles des autres postes gardées
    let prev = {};
    try {
      prev = JSON.parse(await fileText(d, 'index.json') || '{}').zones || {};
    } catch {
      prev = {};
    }
    count(await writeIfChanged(d, 'index.json', {
      schema: 2,
      kind: 'index',
      zones: {
        ...prev,
        ...manifest
      }
    }, at));
    return res;
  }
  /** État de la base publiée lue en mode GitHub (siaBaseGh:v1) : { published, zones, cycle, files, cities, checkedAt }. */
  const ghMark = () => {
    try {
      return JSON.parse(localStorage.getItem(GH_MARK) || 'null');
    } catch {
      return null;
    }
  };
  const ghSave = m => {
    try {
      localStorage.setItem(GH_MARK, JSON.stringify(m));
    } catch {
      /* quota : nouveau contrôle à la prochaine page */
    }
    return m;
  };
  let ghRun = null;
  /** Mode GitHub : lit la base publiée si un de ses fichiers a changé (au plus un contrôle toutes les 10 minutes, sauf
   *  force) ; une fois par page. Retour : état (ghMark) ; hors ligne : dernier état connu. */
  function ghSync({
    force = false
  } = {}) {
    if (ghRun && !force) return ghRun;
    return ghRun = (async () => {
      const G = window.GitHubData,
        mark = ghMark(),
        have = await getLocal({
          any: true
        });
      if (!force && have && mark?.checkedAt && Date.now() - mark.checkedAt < GH_EVERY) return mark;
      const paths = await G.list(PUB);
      if (!paths) return mark; // arbre illisible (hors ligne) : la base du navigateur reste
      const latest = {};
      for (const x of paths) {
        const m = PUB_FILE.exec(x);
        if (m && !(latest[m[1]] >= m[2])) latest[m[1]] = m[2];
      }
      const zones = Object.keys(latest).sort();
      if (!zones.length) return ghSave({
        published: false,
        checkedAt: Date.now()
      });
      const files = {},
        answers = [];
      let changed = !have;
      for (const z of zones) {
        const rel = `${PUB}${z}/${latest[z]}.json`,
          r = await fetch(appUrl('data/' + rel), {
            cache: 'no-store'
          });
        if (!r.ok) continue;
        files[rel] = r.headers.get('x-gh-etag') || '';
        if (!files[rel] || mark?.files?.[rel] !== files[rel]) changed = true;
        answers.push(r);
      }
      if (Object.keys(mark?.files || {}).sort().join() !== Object.keys(files).sort().join()) changed = true;
      const rc = paths.includes(`${PUB}cities.json`) ? await fetch(appUrl(`data/${PUB}cities.json`), {
          cache: 'no-store'
        }) : null,
        citiesTag = rc?.ok ? rc.headers.get('x-gh-etag') || '' : '';
      const next = {
        published: true,
        zones: Object.keys(files).map(rel => PUB_FILE.exec(rel)[1]),
        cycle: Object.values(latest).sort().pop(),
        files,
        cities: citiesTag,
        checkedAt: Date.now()
      };
      if (!changed && citiesTag === (mark?.cities || '')) return ghSave(next);
      const parts = (await Promise.all(answers.map(r => r.json().catch(() => null)))).filter(p => p && +p.parserVersion >= COMPAT);
      if (!parts.length) return ghSave({
        ...next,
        published: false
      });
      const base = joinZones(parts);
      base.folderName = L(T.pubFolder);
      if (rc?.ok && (citiesTag !== mark?.cities || !have)) base.cities = (await rc.json().catch(() => null))?.cities || [];
      else base.citiesCount = have?.citiesCount || 0; // villes inchangées : celles du navigateur restent
      await put(base);
      return ghSave(next);
    })().catch(() => ghMark());
  }
  /** Mode GitHub : base publiée attendue s'il n'y a encore rien dans ce navigateur, sinon contrôlée en arrière-plan. */
  async function ghReady() {
    const p = ghSync();
    if (!(await getLocal({
        any: true
      }))) await p;
  }
  /** Mode GitHub : vrai si une base est publiée dans le dépôt des données ; null hors mode GitHub. */
  const published = async () => ghOn() ? !!(await ghSync())?.published : null;

  // ===================================================================== bloc d'interface commun
  const L = row => row[Math.max(0, ['fr', 'en', 'de', 'es'].indexOf(window.RepositoryNav?.getLanguage?.() || 'fr'))] || row[0];
  const esc = (...a) => window.RepositoryKit.esc(...
    a); // échappement HTML commun (shared/kit.js), lu à l'appel : la construction sans fenêtre (frame/aerodb/build) n'a pas de kit
  const T = {
    folder: ['Dossier SIA', 'SIA folder', 'SIA-Ordner', 'Carpeta SIA'],
    // mode GitHub (appli sans lanceur) : ni dossier SIA ni relecture
    reread: ['Reconstruire la base aéronautique', 'Rebuild the aeronautical database', 'Luftfahrtdatenbank neu aufbauen',
      'Reconstruir la base aeronáutica'
    ],
    purge: ['Purger le cache', 'Purge the cache', 'Cache leeren', 'Vaciar la caché'],
    pick: ['Choisir le dossier SIA…', 'Choose the SIA folder…', 'SIA-Ordner wählen…', 'Elegir la carpeta SIA…'],
    none: ['Aucune base mémorisée.', 'No stored base.', 'Keine gespeicherte Basis.', 'Ninguna base guardada.'],
    reading: ['Relecture en cours…', 'Re-reading…', 'Wird eingelesen…', 'Releyendo…'],
    confirmPurge: ['Purger la base aéronautique mémorisée dans ce navigateur ? Elle sera reconstruite à la prochaine reconstruction.',
      'Purge the aeronautical database stored in this browser? It is rebuilt at the next rebuild.',
      'Die in diesem Browser gespeicherte Luftfahrtdatenbank leeren? Sie wird beim nächsten Neuaufbau wiederhergestellt.',
      '¿Vaciar la base aeronáutica guardada en este navegador? Se reconstruirá en la próxima reconstrucción.'
    ],
    purged: ['Cache purgé : reconstruire la base aéronautique.', 'Cache purged: rebuild the aeronautical database.',
      'Cache geleert: Luftfahrtdatenbank neu aufbauen.', 'Caché vaciada: reconstruir la base aeronáutica.'
    ],
    empty: ['Cache déjà vide.', 'Cache already empty.'],
    old: ['Base mémorisée d’une version précédente : reconstruire la base aéronautique.',
      'Stored base from an earlier version: rebuild the aeronautical database.',
      'Gespeicherte Basis einer früheren Version: Luftfahrtdatenbank neu aufbauen.',
      'Base guardada de una versión anterior: reconstruir la base aeronáutica.'
    ],
    files: ['Fichiers analysés', 'Analysed files', 'Analysierte Dateien', 'Archivos analizados'],
    cancel: ['Annuler', 'Cancel', 'Abbrechen', 'Cancelar'],
    cancelled: ['Relecture annulée : la base mémorisée n’a pas changé.', 'Re-read cancelled: the stored base is unchanged.'],
    stall: [
      'Aucun avancement depuis {s} s sur « {p} ». Causes possibles : onglet en arrière-plan (le laisser au premier plan), fichier en cours de téléchargement par Synology Drive (fichier « à la demande » : le rendre disponible hors ligne), autre onglet du studio ou de Paramètres ouvert. Annuler puis relancer si cela persiste.',
      'No progress for {s} s on “{p}”. Possible causes: background tab, file being downloaded by the sync client (on-demand file), another studio / Settings tab open. Cancel and retry if it persists.'
    ],
    durations: ['Durées', 'Durations', 'Dauer', 'Duraciones'],
    // base publiée dans le dépôt des données
    publishing: ['Publication dans le dépôt des données…', 'Publishing to the data repository…', 'Veröffentlichung im Datenrepository…',
      'Publicación en el repositorio de datos…'
    ],
    pubDone: ['Publiée dans le dépôt des données (data/sia/base/, cycle {c}, {m} Mo) : {z} — à envoyer par « Synchroniser ».',
      'Published to the data repository (data/sia/base/, cycle {c}, {m} MB): {z} — send it with “Synchronise”.',
      'Im Datenrepository veröffentlicht (data/sia/base/, Zyklus {c}, {m} MB): {z} — mit „Synchronisieren“ senden.',
      'Publicada en el repositorio de datos (data/sia/base/, ciclo {c}, {m} MB): {z} — enviarla con «Sincronizar».'
    ],
    pubSame: ['Base publiée dans le dépôt des données inchangée (cycle {c}) : {z}.',
      'Base published to the data repository unchanged (cycle {c}): {z}.',
      'Im Datenrepository veröffentlichte Basis unverändert (Zyklus {c}): {z}.',
      'Base publicada en el repositorio de datos sin cambios (ciclo {c}): {z}.'
    ],
    pubNot: ['Base non publiée dans le dépôt des données (téléphones, site) : {w}.',
      'Base not published to the data repository (phones, website): {w}.',
      'Basis nicht im Datenrepository veröffentlicht (Telefone, Website): {w}.',
      'Base no publicada en el repositorio de datos (teléfonos, sitio): {w}.'
    ],
    pubNoDir: ['dossier des données non autorisé (Paramètres › Installation › Sources et dossiers)',
      'data folder not authorised (Settings › Installation › Sources and folders)',
      'Datenordner nicht freigegeben (Einstellungen › Installation › Quellen und Ordner)',
      'carpeta de datos no autorizada (Ajustes › Instalación › Fuentes y carpetas)'
    ],
    pubOther: ['le dossier des données autorisé n’est pas celui de la suite servie',
      'the authorised data folder is not the one of the served suite',
      'der freigegebene Datenordner ist nicht der der bereitgestellten Suite',
      'la carpeta de datos autorizada no es la de la suite servida'
    ],
    pubFolder: ['dépôt des données', 'data repository', 'Datenrepository', 'repositorio de datos'],
    ghRead: ['Base aéronautique lue dans le dépôt des données : {z} — cycle {c} (publiée par un poste avec lanceur).',
      'Aeronautical database read from the data repository: {z} — cycle {c} (published by a workstation with the launcher).',
      'Luftfahrtdatenbank aus dem Datenrepository gelesen: {z} — Zyklus {c} (von einem Arbeitsplatz mit Starter veröffentlicht).',
      'Base aeronáutica leída del repositorio de datos: {z} — ciclo {c} (publicada por un puesto con lanzador).'
    ],
    ghNone: [
      'Aucune base aéronautique publiée dans le dépôt des données : elle se publie depuis un poste avec lanceur (Paramètres › Maintenance › Données aéronautiques, « Reconstruire la base aéronautique », puis « Synchroniser »).',
      'No aeronautical database published to the data repository: it is published from a workstation with the launcher (Settings › Maintenance › Aeronautical data, “Rebuild the aeronautical database”, then “Synchronise”).',
      'Keine Luftfahrtdatenbank im Datenrepository veröffentlicht: Sie wird von einem Arbeitsplatz mit Starter veröffentlicht (Einstellungen › Wartung › Luftfahrtdaten, „Luftfahrtdatenbank neu aufbauen“, dann „Synchronisieren“).',
      'Ninguna base aeronáutica publicada en el repositorio de datos: se publica desde un puesto con lanzador (Ajustes › Mantenimiento › Datos aeronáuticos, «Reconstruir la base aeronáutica», luego «Sincronizar»).'
    ],
    ghReread: ['Relire la base publiée', 'Re-read the published base', 'Veröffentlichte Basis neu lesen', 'Releer la base publicada'],
    ghOffline: ['Dépôt des données injoignable : base de ce navigateur gardée.',
      'Data repository unreachable: this browser’s base is kept.',
      'Datenrepository nicht erreichbar: Die Basis dieses Browsers bleibt.',
      'Repositorio de datos inaccesible: se conserva la base de este navegador.'
    ]
  };
  /** Ligne d'état de la base mémorisée (cycle, date, périmé ?). */
  function stateLine(b) {
    if (!b) return esc(L(T.none));
    const cur = window.Airac?.cycle?.(),
      date = b.cachedAt ? new Date(b.cachedAt).toLocaleString() : '';
    const late = cur && b.airac && b.airac < cur.date;
    return `${esc(L(['Base mémorisée', 'Stored base', 'Gespeicherte Basis', 'Base guardada']))} : <b>${esc(b.folderName || '?')}</b>${b.airac ? ` — AIRAC <b>${esc(b.airac)}</b>` : ''}${date ? ` — ${esc(date)}` : ''}${late ? ` <span class="err">${esc(L([`cycle périmé (en vigueur : ${cur.label} du ${cur.date})`, `outdated cycle (in force: ${cur.label} since ${cur.date})`]))}</span>` : ''}`;
  }
  /** Compte rendu d'une relecture (message de succès et avertissements). */
  function reportHtml(base, r) {
    const warn = [];
    if (r.skipped.length) warn.push(L([`Autre(s) cycle(s) écarté(s) : ${r.skipped.join(', ')} — à archiver (Paramètres › Maintenance).`, `Other cycle(s) skipped: ${r.skipped.join(', ')} — archive them.`]));
    if (r.airways?.conflicts) warn.push(L([`${r.airways.conflicts} segment(s) de voie ont un attribut différent entre deux sources : la source XML l'emporte.`,
      `${r.airways.conflicts} airway segment(s) have a different attribute between two sources: the XML source wins.`,
      `${r.airways.conflicts} Streckenabschnitt(e) haben ein unterschiedliches Attribut zwischen zwei Quellen: die XML-Quelle gewinnt.`,
      `${r.airways.conflicts} segmento(s) de ruta tienen un atributo distinto entre dos fuentes: gana la fuente XML.`
    ]));
    const pub = r.published || {};
    if (pub.skipped || pub.error) warn.push(L(T.pubNot).replace('{w}', pub.skipped || pub.error));
    if (r.noCities) warn.push(L(['villes_geonames.csv introuvable (shared/carto/) : noms de villes indisponibles.',
      'villes_geonames.csv not found: no city names.', 'villes_geonames.csv nicht gefunden (shared/carto/): keine Städtenamen.',
      'villes_geonames.csv no encontrado (shared/carto/): sin nombres de ciudades.'
    ]) + (r.citiesWhy ? ` (${r.citiesWhy})` : ''));
    return `<span class="ok">✓ ${esc(L(['Base chargée et mémorisée', 'Base loaded and stored', 'Basis geladen und gespeichert', 'Base cargada y guardada']))}${r.airac ? ` (AIRAC ${esc(r.airac)})` : ''} : ${r.xmlCount} XML, ${base.airspaces.length} ${esc(L(['espaces', 'airspaces']))}, ${(base.aero?.aerodromes || []).length} ${esc(L(['aérodromes', 'aerodromes']))}, ${Object.keys(base.obstacleMax || {}).length} ${esc(L(['cellules d’obstacles', 'obstacle cells']))}, ${base.cities.length} ${esc(L(['villes', 'cities']))}.</span>${Object.keys(r.bySource || {}).length ? `<br><span class="small">${esc(L(['Autres sources', 'Other sources', 'Weitere Quellen', 'Otras fuentes']))} : ${Object.entries(r.bySource).map(([k, v]) => `${esc(k)} ${v.files} ${esc(L(['fichier(s)', 'file(s)', 'Datei(en)', 'archivo(s)']))}, +${v.airspaces} ${esc(L(['espaces', 'airspaces', 'Lufträume', 'espacios']))}`).join(' · ')}</span>` : ''}${pub.zones ? `<br><span class="small">${esc(L(pub.zones.length || pub.cities ? T.pubDone : T.pubSame).replace('{c}', pub.cycle).replace('{z}', (pub.zones.length ? pub.zones : pub.unchanged).join(', ')).replace('{m}', pub.mb.toFixed(1).replace('.', ',')))}</span>` : ''}${warn.map(w => `<br><span class="err">${esc(w)}</span>`).join('')}`;
  }
  /** Bloc « Base de données SIA » : dossier (bouton FileAccess), Relire, Purger, état, compte rendu, fichiers analysés.
   *  opts.onLoaded(base, report) après une relecture ; opts.onCached(base) quand la base mémorisée est affichée ;
   *  opts.onPurged(). Renvoie { reread(request), refresh(), setMessage(html), el }. Sans File System Access (Firefox) :
   *  sélecteur de dossier natif. */
  function panel(host, opts = {}) {
    host.classList.add('sia-base-panel');
    // mode GitHub : base produite et publiée par un poste avec lanceur ; ici, son état et sa relecture seulement
    if (ghOn()) return ghPanel(host, opts);
    host.innerHTML = `<div class="sia-base-actions"><span class="sia-base-folder"></span><button type="button" class="primary sia-base-reread" data-icon="refresh">${esc(L(opts.rereadLabel || T.reread))}</button><button type="button" class="secondary sia-base-purge" data-icon="trash">${esc(L(T.purge))}</button><label class="secondary sia-base-native" hidden>${esc(L(T.pick))}<input type="file" webkitdirectory directory multiple hidden></label></div>
      <p class="sia-base-state small"></p><div class="sia-base-progress" hidden><progress max="1" value="0"></progress><span class="sia-base-pct"></span><button type="button" class="secondary sia-base-cancel">${esc(L(T.cancel))}</button><div class="sia-base-step small"></div><div class="sia-base-stall small err" hidden></div></div><div class="sia-base-msg" aria-live="polite" data-status></div><details class="sia-base-files small" hidden><summary>${esc(L(T.files))}</summary><ul></ul></details>`;
    // libellés des boutons repris une fois la langue de la page réglée (le bloc peut être créé avant : ils restaient en
    // français), puis à chaque changement de langue ; l'icône du bouton est gardée (seul le nœud texte change)
    const relabel = () => [
      ['.sia-base-reread', opts.rereadLabel || T.reread],
      ['.sia-base-purge', T.purge]
    ].forEach(([sel, row]) => {
      const b = host.querySelector(sel),
        tn = b && [...b.childNodes].find(n => n.nodeType === 3 && n.textContent.trim());
      if (tn) tn.textContent = L(row);
    });
    setTimeout(relabel);
    window.addEventListener('repository-language-change', relabel);
    const $ = s => host.querySelector(s),
      msg = $('.sia-base-msg'),
      state = $('.sia-base-state');
    /** Remplace le contenu de la zone de message du bloc (HTML) ; vide si html est absent. */
    const setMessage = html => {
      msg.innerHTML = html || '';
    };
    window.AppFramework?.watchStatus?.(host); // erreurs de lecture → notification
    /** Liste « Fichiers analysés » de la base b (nom, rôle, taille) ; repliée et cachée si elle est vide. */
    const showFiles = b => {
      const list = b?.xmlInventoryData || [];
      $('.sia-base-files').hidden = !list.length;
      $('.sia-base-files ul').innerHTML = list.map(i => `<li><code>${esc(i.name)}</code> — ${esc(i.role)} (${esc(i.mb)} Mo)</li>`).join('');
    };
    let busy = false,
      controller = null;
    /** Affiche l'état de la base mémorisée (avertissement si elle n'est pas de la version VERSION) et ses fichiers ;
     *  appelle opts.onCached et renvoie la base, ou null. */
    async function refresh() {
      const any = await get({
          any: true
        }),
        b = any?.parserVersion === VERSION ? any : null;
      state.innerHTML = any && !b ? `<span class="err">${esc(L(T.old))}</span>` : stateLine(b);
      showFiles(b);
      if (b) opts.onCached?.(b);
      return b;
    }
    const gauge = $('.sia-base-progress'),
      bar = gauge.querySelector('progress'),
      pct = gauge.querySelector('.sia-base-pct'),
      stepEl = gauge.querySelector('.sia-base-step'),
      stall = gauge.querySelector('.sia-base-stall');
    const secs = ms => (ms / 1000).toFixed(1).replace('.', ',') + ' s';
    /** Lance task(onProgress, signal) (une seule à la fois) : boutons grisés, jauge, alerte d'inactivité après 15 s,
     *  compte rendu et durées à la fin, message d'erreur ou d'annulation sinon. */
    async function run(task) {
      if (busy) return;
      busy = true;
      controller = new AbortController();
      host.querySelectorAll('button:not(.sia-base-cancel)').forEach(x => {
        x.disabled = true;
      });
      state.textContent = L(T.reading);
      setMessage('');
      // tâche déclarée au socle (sa jauge reste celle du panneau) : avertissement avant de quitter la page
      const job = window.AppFramework?.task?.(L(T.reading), {
        quiet: true
      });
      const t0 = Date.now();
      let last = {
        label: L(T.reading),
        at: t0
      };
      /** Rafraîchit l'étape et le temps écoulé ; montre l'alerte de blocage après 15 s sans changement. */
      const paint = () => {
        const el = Math.round((Date.now() - t0) / 1000),
          idle = Math.round((Date.now() - last.at) / 1000);
        stepEl.textContent = `${last.label} · ${el} s`;
        stall.hidden = idle < 15;
        if (!stall.hidden) stall.textContent = L(T.stall).replace('{s}', idle).replace('{p}', last.label);
      };
      /** Rappel de progression (étape, fraction de 0 à 1 ou null) : met à jour la jauge et la console. */
      const onProgress = (label, fraction) => {
        if (label !== last.label || fraction !== last.fraction) last = {
          label,
          fraction,
          at: Date.now()
        };
        if (fraction != null) {
          bar.value = fraction;
          pct.textContent = Math.round(fraction * 100) + ' %';
        }
        paint();
        console.info('[SiaBase]', secs(Date.now() - t0), label, fraction != null ? Math.round(fraction * 100) + ' %' : '');
      };
      bar.value = 0;
      pct.textContent = '0 %';
      gauge.hidden = false;
      stall.hidden = true;
      const ticker = setInterval(paint, 1000);
      try {
        const r = await task(onProgress, controller.signal);
        const times = (r.report.timings || []).filter(([, ms]) => ms >= 50).map(([k, ms]) => `${esc(k.replace(/…$/, ''))} ${secs(ms)}`).join(' · ');
        setMessage(reportHtml(r.base, r.report) + `<details class="small"><summary>${esc(L(T.durations))} : ${secs(r.report.total || (Date.now() - t0))}</summary>${times}</details>`);
        state.innerHTML = stateLine(r.base);
        showFiles(r.base);
        opts.onLoaded?.(r.base, r.report);
      } catch (e) {
        setMessage(e?.name === 'AbortError' ? `<span class="small">${esc(L(T.cancelled))}</span>` : `<span class="err">${esc(e.message)}</span>`);
        console.warn('[SiaBase]', e);
        await refresh();
      } finally {
        job?.end();
        clearInterval(ticker);
        gauge.hidden = true;
        busy = false;
        controller = null;
        host.querySelectorAll('button').forEach(x => {
          x.disabled = false;
        });
      }
    }
    $('.sia-base-cancel').onclick = () => controller?.abort();
    /** Reconstruit la base depuis le dossier mémorisé (rebuild) dans le bloc ; request : demander l'accès si besoin. */
    const reread = (request = true) => run((progress, signal) => rebuild({
      request,
      progress,
      signal
    }));
    $('.sia-base-reread').onclick = () => reread(true);
    /** Purger : après confirmation, vide le cache, dit s'il y avait une base, rafraîchit l'état et appelle opts.onPurged. */
    $('.sia-base-purge').onclick = async () => {
      if (!await window.AppFramework.ask(L(T.confirmPurge), {
          danger: true
        })) return;
      const had = await purge();
      setMessage(`<span class="${had ? 'ok' : 'small'}">${esc(L(had ? T.purged : T.empty))}</span>`);
      await refresh();
      opts.onPurged?.();
    };
    const input = $('.sia-base-native input');
    /** Sélecteur natif : construit et mémorise la base à partir des fichiers choisis (nom du dossier = début du chemin). */
    input.onchange = () => {
      const files = [...input.files];
      input.value = '';
      if (files.length) run(async (progress, signal) => {
        const r = await build(files, {
          folderName: (files[0].webkitRelativePath || '').split('/')[0] || 'SIA',
          progress,
          signal
        });
        await put(r.base);
        r.report.finish();
        return r;
      });
    };
    // Bouton du dossier mémorisé (FileAccess) ; sinon sélecteur natif.
    (function folderButton(tries = 0) {
      if (!window.FileAccess) {
        if (tries < 50) setTimeout(() => folderButton(tries + 1), 100);
        else {
          $('.sia-base-native').hidden = false;
          $('.sia-base-reread').hidden = true;
        }
        return;
      }
      if (!window.showDirectoryPicker) {
        $('.sia-base-native').hidden = false;
        $('.sia-base-reread').hidden = true;
        return;
      }
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'secondary';
      b.textContent = L(T.folder) + ' : …';
      /** Choix du dossier SIA (__sia) puis reconstruction sans nouvelle demande d'accès ; abandon du choix ignoré. */
      b.onclick = async () => {
        try {
          await window.FileAccess.pickFolder('__sia');
          await reread(false);
        } catch (e) {
          if (e?.name !== 'AbortError') setMessage(`<span class="err">${esc(e.message)}</span>`);
        }
      };
      window.FileAccess.decorate?.(b, '__sia');
      $('.sia-base-folder').replaceChildren(b);
    })();
    refresh();
    return {
      el: host,
      reread,
      refresh,
      setMessage
    };
  }
  /** Bloc de la base en mode GitHub : base publiée (zones, cycle) ou mode d'emploi pour la publier, bouton de relecture. */
  function ghPanel(host, opts = {}) {
    host.innerHTML = `<p class="sia-base-state small"></p><div class="sia-base-actions"><button type="button" class="secondary sia-base-gh" data-icon="refresh" hidden>${esc(L(T.ghReread))}</button></div><div class="sia-base-msg small" aria-live="polite"></div>`;
    const state = host.querySelector('.sia-base-state'),
      btn = host.querySelector('.sia-base-gh'),
      msg = host.querySelector('.sia-base-msg');
    /** Écrit l'état (texte changé seulement) d'après l'état m de la base publiée. */
    const show = m => {
      const text = m?.published ? L(T.ghRead).replace('{z}', (m.zones || []).join(', ')).replace('{c}', m.cycle || '?') : m ? L(T
          .ghNone) :
        L(T.ghOffline);
      if (state.textContent !== text) state.textContent = text;
      btn.hidden = !m;
    };
    /** Relit la base publiée (force : sans attendre les 10 minutes) ; prévient la page (onLoaded) si une base est là. */
    async function refresh(force = false) {
      const m = await ghSync({
        force
      });
      show(m);
      const b = await getLocal();
      if (b) opts.onCached?.(b);
      return b;
    }
    btn.addEventListener('click', async () => {
      btn.disabled = true;
      msg.textContent = '';
      try {
        const b = await refresh(true);
        if (b) opts.onLoaded?.(b, null);
      } finally {
        btn.disabled = false;
      }
    });
    refresh();
    return {
      el: host,
      reread: () => refresh(true),
      refresh: () => refresh(),
      setMessage: html => {
        msg.innerHTML = html || '';
      }
    };
  }
  if (!document.getElementById('siaBaseStyle')) document.head.insertAdjacentHTML('beforeend',
    '<style id="siaBaseStyle">.sia-base-actions{display:flex;flex-wrap:wrap;gap:.5rem;align-items:center}.sia-base-msg{margin:.4rem 0}.sia-base-state{margin:.4rem 0}.sia-base-progress{margin:.5rem 0;display:flex;flex-wrap:wrap;gap:.3rem .6rem;align-items:center}.sia-base-progress progress{flex:1 1 240px;height:14px}.sia-base-progress .sia-base-step,.sia-base-progress .sia-base-stall{flex-basis:100%}</style>'
  );

  window.SiaBase = {
    VERSION,
    aero: needAero,
    zones: needZones,
    extraFiles,
    get,
    cities,
    put,
    published,
    ghSync,
    publish,
    splitZones,
    buildZones,
    zoneSettings,
    zoneBodies,
    zoneEntry,
    citiesByZone,
    majorCities,
    frenchFirRings,
    priorityRingsFromXmlSia,
    parseAixmCodes,
    joinCodes,
    sameFamilyOverlaps,
    joinZones,
    patch,
    purge,
    upToDate,
    summarize,
    summary,
    info,
    previous,
    remember,
    filesOf,
    build,
    rebuild,
    appAsset,
    inspectXml,
    parseXmlSiaAirspaces,
    joinUsualNames,
    joinEnr51,
    authFromRemarks,
    parseXmlSiaVfrPoints,
    parseAixmAirspaces,
    aeroIndex,
    parseAixmObstacles,
    parseLegacyAirspaces,
    aixmDms,
    expandAixmArc,
    markControlledAerodromes,
    inRing,
    csvRows,
    csvField,
    parseCities,
    parseMora,
    moraLabel,
    moraOf,
    moraFtOf,
    moraCycle,
    moraCsv,
    moraFromObstacles,
    computeMoraGrid,
    moraZonesOfMissions,
    MORA_ZONES,
    MORA_SOURCE,
    panel
  };
})();
