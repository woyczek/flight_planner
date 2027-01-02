// V3 frame/lib (propriétaire : frame ; fuel, Atmosphère et la Carte le lisent par ctx.weather) — couche météo unique de
// l'appareil (V3_SPECIFICATION.md § 8, frame/INTEGRATION.md § 14). Écrite à neuf d'après la spécification ; le comportement
// suit la réserve qu'Atmosphère s'était faite (modules/atmosphere/weather_store.js), que celle-ci remplace.
//   · une seule réserve : cache/weather/<modèle>/<case>/<jour UTC>.json (politique cache : jamais synchronisée, hors des
//     sauvegardes de l'appareil) ; case à la résolution du modèle, 0,1° au moins (GFS 0,25°), nommée par son centre ;
//     un fichier tient les heures d'un jour UTC, variable par variable, pour un seul run (remplacé entier quand le run
//     change) ; valable 6 h pour un run connu, 30 min sinon ; jours passés effacés, une fois par jour ;
//   · lecture : la réserve d'abord ; Open-Meteo (net.fetch) seulement pour ce qui manque (cases, jours, variables), groupé
//     en aussi peu de demandes que possible ; deux lectures des mêmes cases s'attendent au lieu de demander deux fois ;
//   · décompte : cache/weather/ledger.json, 24 h glissantes, au poids d'Open-Meteo (un lieu jusqu'à 10 variables = un
//     appel, au prorata au-delà) ; attente avant 600 par minute, arrêt avant 10 000 par jour, marge de 10 % ;
//   · METAR et TAF gardés 30 min (cache/weather/metar|taf/<OACI>.json) : aviationweather.gov par le relais du lanceur,
//     sinon metar.vatsim.net (METAR bruts décodés par frame/lib/metar.js) et avwx.rest (clé de l'appareil, ajoutée par le
//     cadre) ;
//   · SIGMET (ctx.weather.sigmet) : les deux familles du flux d'aviationweather.gov (isigmet, airsigmet), une réserve par famille
//     (cache/weather/sigmet/<famille>.json, la forme unifiée de frame/lib/sigmet.js, jamais le flux brut), gardées 30 min ; lues à la
//     demande d'un module seulement, par le relais du lanceur, une demande à la fois par famille, repos après un 429 ;
//   · synoptique monde : la publication des pages (même origine, <racine>/weather/world/, sinon <racine>/data/weather/world/ que
//     le lanceur sert de data/local/ : celles d'aerodb, jamais synchronisées), index gardé 6 h dans
//     cache/weather/world/ ; l'appareil n'appelle jamais Open-Meteo hors de la grille du vol (aloft et grid seulement).
// Ni page ni stockage propre : la couche de données (data : get, put, remove, cached) et les appels sortants (net.fetch,
// qui ne lève jamais : 503 marqué x-sog-offline / x-sog-unreachable) sont donnés.
// API : weatherStore({ data, net, root, now, onSpend }) → { aloft, grid, cost, metar, taf, sigmet, world, run, spent, spentToday,
//   prune, modelFor, cellOf, QUOTA } ; fonctions pures exportées : modelFor, cellOf, cellSize, callWeight, aloftVars,
//   profilesAt, LEVELS (BASE_LEVELS, HIGH_LEVELS, levelsFor), paFt, hPaOf.

import {
  wrapLon
} from './geo.js';
import {
  decodeMetars,
  fromAvwxTaf
} from './metar.js';

export const PREFIX = 'cache/weather/';
/** Niveaux de pression des vents et températures en altitude (hPa), du sol vers le haut : ceux qu'un vol demande toujours, puis ceux qu'il ne demande que s'il monte
 *  au-dessus (150 et 100 hPa : le fournisseur les donne, ICON ne liste ni 175 ni 125). LEVELS est la liste complète, celle que lisent tous les écrans : un niveau
 *  qui n'a pas de valeur dans la réserve n'est jamais rendu. */
export const BASE_LEVELS = [1000, 975, 950, 925, 900, 850, 800, 700, 600, 500, 400, 300, 250, 200];
export const HIGH_LEVELS = [150, 100];
export const LEVELS = [...BASE_LEVELS, ...HIGH_LEVELS];
// La pression et l'altitude pression : UNE seule paire de fonctions pour tout le dépôt (modules/fuel/winds.js la reprend d'ici), en deux couches de
// l'atmosphère type : la troposphère jusqu'à 36 089,24 ft, puis la couche isotherme (216,65 K, échelle 20 805,7 ft : celles de isaAt, frame/lib/vertical_path.js,
// que le cas K3779 compare). La couche du haut est ancrée sur la pression de la tropopause telle que la troposphère la donne : aucune marche, et l'aller-retour est exact.
const ISA_TROPO_FT = 36089.24,
  ISA_SCALE_FT = 20805.7,
  tropoHPa = ft => 1013.25 * (1 - 6.87559e-6 * ft) ** 5.25588,
  HPA_TROPO = tropoHPa(ISA_TROPO_FT);
/** Pression (hPa) d'une altitude pression (ft), atmosphère type, sans borne : sous le niveau de la mer elle dépasse 1013,25 (l'appelant borne s'il le veut) ; NaN pour NaN ou un texte qui n'est pas
 *  un nombre. Un null se lit 0, comme avant (hPaOf(null) = 1013,25 : Atmosphère s'en sert pour une élévation absente) ; à l'appelant de tester Number.isFinite s'il ne le veut pas. */
export const hPaOf = ft => ft <= ISA_TROPO_FT ? tropoHPa(ft) : HPA_TROPO * Math.exp(-(ft - ISA_TROPO_FT) / ISA_SCALE_FT);
/** Altitude pression (ft) d'une pression (hPa), atmosphère type : l'inverse de hPaOf, des deux côtés de la tropopause (226,32 hPa). Une pression nulle (ou null, lu 0) n'a pas d'altitude : +Infinity
 *  (l'ancienne formule, troposphère seule, rendait 145 442) ; l'appelant qui peut recevoir une case vide teste Number.isFinite en tête. */
export const paFt = hPa => hPa >= HPA_TROPO ? (1 - (hPa / 1013.25) ** 0.190263) / 6.87559e-6 : ISA_TROPO_FT - ISA_SCALE_FT * Math.log(hPa /
  HPA_TROPO);
/** Limites d'Open-Meteo (appels pondérés) et marge gardée : attente au-delà de 540 / min, arrêt au-delà de 9 000 / jour. */
export const QUOTA = {
  minute: 600,
  day: 10000,
  margin: 0.1
};
const MINUTE_CAP = QUOTA.minute * (1 - QUOTA.margin),
  DAY_CAP = QUOTA.day * (1 - QUOTA.margin),
  RUN_TTL = 6 * 36e5,
  BLIND_TTL = 30 * 60e3,
  META_TTL = 10 * 60e3,
  OBS_TTL = 30 * 60e3,
  WORLD_TTL = 6 * 36e5,
  WORLD_RETRY = 10 * 60e3,
  MAX_SAMPLES = 24, // lieux d'une route (fuel en lit 24 au plus)
  MAX_PLACES = 400; // lieux d'une grille (Atmosphère) : au-delà, la demande est refusée, jamais coupée en silence
/** SIGMET : la durée pendant laquelle une lecture sert sans redemander (celle des observations) et l'hôte qui répond. Exportés pour les écrans
 *  qui les DISENT (Réglages › Sites que la suite peut contacter : jamais un « 30 » écrit en dur chez eux). */
export const SIGMET_TTL_MS = OBS_TTL;
export const SIGMET_HOST = 'aviationweather.gov';

/** Modèles : nom, nom court, taille de case (degrés), modèle dont on lit l'heure du run. Un modèle « seamless » n'a pas de
 *  métadonnées : on lit celles du modèle qui porte ses niveaux de pression, celui que le nom court annonce (ARPEGE Europe,
 *  et non AROME HD, relancé toutes les 3 h et sans niveaux de pression ; GFS 0,25°, la grille des niveaux de pression). */
const MODELS = {
  meteofrance_seamless: {
    name: 'Météo-France AROME / ARPEGE',
    short: 'ARPEGE',
    cell: 0.1,
    meta: 'meteofrance_arpege_europe'
  },
  icon_seamless: {
    name: 'DWD ICON',
    short: 'ICON',
    cell: 0.1,
    meta: 'dwd_icon'
  },
  gfs_seamless: {
    name: 'NOAA GFS',
    short: 'GFS',
    cell: 0.25,
    meta: 'ncep_gfs025'
  }
};
const infoOf = id => ({
  id,
  name: MODELS[id]?.name || id,
  short: MODELS[id]?.short || id
});
/** Modèle selon le lieu : Météo-France sur la France et ses abords, ICON sur le reste de l'Europe, GFS ailleurs ;
 *  { id (paramètre models d'Open-Meteo), name, short }. */
export function modelFor(lat, lon) {
  const lo = wrapLon(+lon);
  if (lat >= 38 && lat <= 55 && lo >= -10 && lo <= 16) return infoOf('meteofrance_seamless');
  if (lat >= 30 && lat <= 72 && lo >= -30 && lo <= 45) return infoOf('icon_seamless');
  return infoOf('gfs_seamless');
}
/** Taille de case d'un modèle (degrés) : 0,1° au moins. */
export const cellSize = model => Math.max(0.1, MODELS[model]?.cell || 0.1);
/** Case d'un lieu : { id (« 47.15_-1.65 »), lat, lon } (centre ; longitude ramenée dans [-180, 180[ par geo.js). */
export function cellOf(lat, lon, size = 0.1) {
  const c = v => +(Math.floor(+(v / size).toFixed(9)) * size + size / 2).toFixed(3),
    la = c(Math.max(-89.999, Math.min(89.999, +lat))),
    lo = c(wrapLon(+lon));
  return {
    id: `${la}_${lo >= 180 ? +(lo - 360).toFixed(3) : lo}`,
    lat: la,
    lon: lo >= 180 ? +(lo - 360).toFixed(3) : lo
  };
}
/** La PART du quota de 24 h (24 déc. 2026, l'ergonome : les écrans disent la part, jamais un nombre d'appels) : `spent` est le poids dépensé sur 24 h glissantes (`spent()`, la quantité que la limite teste) ;
 *  100 % = DAY_CAP, la marge comprise. → { pct, kind } : `kind` 'zero' (rien dépensé), 'under' (de zéro, exclu, à 1 %, exclu : « moins de 1 % ») ou 'part' ; `pct` entier de 0 à 100 (0 pour 'zero' et 'under'). Aucun texte : chaque écran a ses phrases. */
export function dayShare(spent) {
  const v = Number.isFinite(+spent) && +spent > 0 ? +spent : 0,
    p = Math.min(100, v / DAY_CAP * 100);
  return v === 0 ? {
    pct: 0,
    kind: 'zero'
  } : p < 1 ? {
    pct: 0,
    kind: 'under'
  } : {
    pct: Math.round(p),
    kind: 'part'
  };
}
/** Poids d'une demande dans le décompte d'Open-Meteo : un appel par lieu et par tranche de 10 variables, au prorata. */
export const callWeight = (nPlaces, nVars) => nPlaces * Math.max(1, nVars / 10);
/** Les niveaux à demander pour un vol dont le calcul lit jusqu'à topFt (ft, altitude pression : le plus HAUT niveau que le calcul lira, niveau du vol, niveaux comparés et
 *  niveau de repli compris) : tous seulement si topFt dépasse le dernier niveau d'aujourd'hui (paFt du dernier de BASE_LEVELS), sinon ceux d'hier, à l'identique.
 *  Sans sommet, ou un sommet qui n'est pas un nombre : ceux d'hier (un vol plus bas ne change rien, et ne relit aucune case gardée). */
export const levelsFor = topFt => Number.isFinite(topFt) && topFt > paFt(BASE_LEVELS.at(-1)) ? LEVELS : BASE_LEVELS;
/** Variables des vents et températures en altitude : température, vent (force, direction) à chaque niveau de levelsFor(topFt). */
const varsOf = levels => levels.flatMap(l => [`temperature_${l}hPa`, `wind_speed_${l}hPa`, `wind_direction_${l}hPa`]);
export const aloftVars = topFt => varsOf(levelsFor(topFt));
/** Lieux à la forme d'Open-Meteo → profils à l'heure la plus proche de t (secondes) : [{ lat, lon, time, levels: [{ hPa, ft,
 *  tC, dir, kt }] }] (niveaux sans valeur écartés) — la forme que fuel lisait (modules/fuel/winds.js, profiles). t peut être un
 *  tableau : un instant par lieu, dans l'ordre (SOG-0928 : le vent à l'heure de passage de chaque lieu de la route). */
export function profilesAt(locs, t) {
  return [].concat(locs || []).map((loc, n) => {
    const h = loc?.hourly || {},
      times = h.time || [],
      at = Array.isArray(t) ? t[n] : t;
    let k = 0;
    for (let i = 1; i < times.length; i++)
      if (Math.abs(times[i] - at) < Math.abs(times[k] - at)) k = i;
    return {
      lat: +loc?.latitude,
      lon: +loc?.longitude,
      time: times[k] ?? null,
      levels: LEVELS.map(l => ({
        hPa: l,
        ft: paFt(l),
        tC: h[`temperature_${l}hPa`]?.[k],
        dir: h[`wind_direction_${l}hPa`]?.[k],
        kt: h[`wind_speed_${l}hPa`]?.[k]
      })).filter(x => Number.isFinite(x.tC) && Number.isFinite(x.dir) && Number.isFinite(x.kt))
    };
  });
}

/** Jour UTC (AAAA-MM-JJ) d'un instant en ms. */
const dayOf = ms => new Date(ms).toISOString().slice(0, 10);
/** Instant en secondes : un nombre en secondes ou en ms, une date ISO, une Date ; null : maintenant. */
const secOf = (when, now) => {
  if (when == null) return Math.round(now / 1000);
  const v = when instanceof Date ? when.getTime() : typeof when === 'string' ? Date.parse(when) : +when;
  return Number.isFinite(v) ? Math.round(v > 1e11 ? v / 1000 : v) : Math.round(now / 1000);
};
/** Jours UTC à lire pour un instant : d'aujourd'hui au jour de l'instant (trois heures de plus), deux au moins, seize au
 *  plus (Open-Meteo compte les lieux et les variables, pas les jours). */
const daysFor = (tSec, now, min = 2) => {
  const today = Date.parse(dayOf(now));
  return Math.max(min, Math.min(16, Math.floor((tSec * 1000 + 3 * 36e5 - today) / 864e5) + 1));
};
/** Variables qu'un modèle peut refuser (nébulosité par niveau, surface hors de l'essentiel) : sur un refus (400), la
 *  demande est refaite sans elles, et elles sont notées absentes pour ce jour et cette case. */
const CORE_SURFACE = new Set(['temperature_2m', 'dew_point_2m', 'pressure_msl', 'surface_pressure', 'cloud_cover_low',
  'cloud_cover_mid', 'cloud_cover_high'
]);
const HIGH_VARS = new Set(varsOf(HIGH_LEVELS)); // 150 et 100 hPa : un modèle qui ne les liste pas ne fait pas perdre le vent d'hier
const optional = v => /^cloud_cover_\d+hPa$/.test(v) || HIGH_VARS.has(v) || !/hPa$/.test(v) && !CORE_SURFACE.has(v);
/** Erreur marquée (offline, status, quota, stale, tooMany) : le lecteur dit pourquoi dans ses propres mots. */
const fail = (message, mark) => Object.assign(new Error(message), mark);

export function weatherStore({
  data,
  net,
  root = '',
  now = () => Date.now(),
  onSpend = () => {},
  callTimeoutMs = 20e3
}) {
  const runs = new Map(), // modèle → { at, run } (heure du run, relue toutes les 10 min)
    pending = new Map(); // fichier → lecture en cours qui l'écrira
  let lock = Promise.resolve();
  /** Une planification à la fois (fichiers relus, manques calculés, demandes lancées et marquées « en cours ») : deux
   *  lectures simultanées des mêmes cases ne demandent pas deux fois ; les demandes, elles, courent ensemble. */
  const exclusive = fn => {
    const p = lock.then(fn, fn);
    lock = p.catch(() => {});
    return p;
  };
  const path = (model, cell, day) => `${PREFIX}${model}/${cell}/${day}.json`;
  // SOG-0874 : une même adresse (lecture GET, mêmes en-têtes, sans signal d'abandon) n'est demandée qu'une fois à la fois, et un échec est rendu tel quel aux demandeurs
  // des SHARE_FAIL_MS suivantes au lieu de repartir (METAR et prévisions demandés 4 fois chacun à l'ouverture de Préparer, hors ligne ou injoignable). Chaque demandeur
  // lit sa propre copie de la réponse (clone) ; le temps est le vrai (Date.now), jamais l'horloge injectée.
  const inflight = new Map(),
    failed = new Map(),
    SHARE_FAIL_MS = 3000;
  /** Réponse d'un appel sortant, partagée entre demandeurs de la même adresse (voir ci-dessus). */
  async function call(url, init) {
    if (init?.signal || init?.body || init?.method && String(init.method).toUpperCase() !== 'GET') return callRun(url, init);
    const key = `${url}
${JSON.stringify(init?.headers || {})}`,
      f = failed.get(key);
    if (f) {
      if (Date.now() - f.at < SHARE_FAIL_MS) throw f.err;
      failed.delete(key);
    }
    let p = inflight.get(key);
    if (!p) {
      p = callRun(url, init).catch(err => {
        failed.set(key, {
          at: Date.now(),
          err
        });
        throw err;
      });
      inflight.set(key, p);
      const done = () => {
        if (inflight.get(key) === p) inflight.delete(key);
      };
      p.then(done, done);
    }
    const r = await p;
    return typeof r?.clone === 'function' ? r.clone() : r;
  }
  /** Réponse d'un appel sortant ; hors ligne, injoignable ou refusé : erreur marquée. */
  async function callRun(url, init) {
    // sans lanceur, l'appel direct n'a aucun délai : à défaut de signal du demandeur, 20 s au plus (l'échec n'a pas de statut : rien n'est compté, la file suivante part)
    const r = await net.fetch(url, init?.signal || typeof AbortSignal?.timeout !== 'function' ? init : {
        ...init,
        signal: AbortSignal.timeout(callTimeoutMs)
      }),
      why = r.headers?.get?.('x-sog-reason') ||
      ''; // la raison du lanceur (busy, timeout, reset, refused, unreachable, http-<code>), rendue telle quelle
    if (r.headers?.get?.('x-sog-offline')) throw fail('offline', {
      offline: true,
      reason: why
    });
    if (r.headers?.get?.('x-sog-unreachable')) throw fail('unreachable', {
      unreachable: true
    });
    if (!r.ok) {
      let reason = '';
      try {
        reason = (await r.clone().json()).reason || '';
      } catch {
        /* corps illisible */
      }
      const ra = +r.headers?.get?.('retry-after');
      throw fail(reason || why || `HTTP ${r.status}`, {
        status: r.status,
        reason: why,
        ...(Number.isFinite(ra) && ra > 0 ? {
          retryAfter: Math.min(Math.ceil(ra), 3600)
        } : {})
      });
    }
    return r;
  }
  // SOG-0266 : UN seul appel Open-Meteo à la fois, pour tous les demandeurs de la page (Carburant jusqu'à 24 lieux, la coupe de la route, la grille de la carte Météo jusqu'à 48 lieux partaient ensemble au
  // changement de route : quatorze délais dépassés puis six 429 du relais le 12 novembre 2026). `spend()` borne le POIDS par minute et par jour, jamais la concurrence. Un 429 (ou un Retry-After) met la file en PAUSE
  // (une minute, ou ce que le serveur dit, dix au plus) : pendant elle aucun appel ne part — le demandeur reçoit tout de suite une erreur 429 marquée `paused`, que les lecteurs disent déjà (« limite atteinte »),
  // et sert sa réserve (les cases déjà gardées) ; jamais une relance. Un délai dépassé est un échec de la file comme un autre : le suivant part après lui, pas en parallèle.
  let omChain = Promise.resolve(),
    omPausedUntil = 0;
  const OM_PAUSE_MS = 60e3,
    OM_PAUSE_MAX_MS = 600e3;
  /** L'erreur « en pause » tant qu'une pause court (sinon null) : aussi levée AVANT de réserver du poids, pour qu'une pause ne dépense rien. */
  const omPaused = () => now() < omPausedUntil ? fail('rate limited: paused', {
    status: 429,
    paused: true,
    wait: Math.max(1, Math.ceil((omPausedUntil - now()) / 1e3))
  }) : null;
  const omCall = (url, init) => {
    const go = async () => {
      const paused = omPaused();
      if (paused) throw paused;
      try {
        return await call(url, init);
      } catch (e) {
        if (e?.status === 429) omPausedUntil = now() + Math.min(OM_PAUSE_MAX_MS, Math.max(OM_PAUSE_MS, (e.retryAfter || 0) * 1e3));
        throw e;
      }
    };
    const p = omChain.then(go, go);
    omChain = p.catch(() => {});
    return p;
  };

  // ---------------------------------------------------------------- décompte
  const LEDGER = `${PREFIX}ledger.json`;
  // Le registre est PAR APPAREIL (la limite d'Open-Meteo est par adresse réseau : un téléphone et un ordinateur de la même maison cumulent) ; une entrée tordue (pas un couple de nombres finis, poids négatif) est ignorée : jamais de NaN dans la somme
  const ledger = async () => {
    const e = (await data.get(LEDGER).catch(() => null))?.entries;
    return (Array.isArray(e) ? e : []).filter(x => Array.isArray(x) && Number.isFinite(x[0]) && Number.isFinite(x[1]) && x[1] >= 0 &&
      now() - x[0] < 864e5);
  };
  /** Appels pondérés dépensés sur cet appareil depuis ms (24 h par défaut). */
  async function spent(ms = 864e5) {
    return Math.round((await ledger()).filter(([t]) => now() - t < ms).reduce((s, [, w]) => s + w, 0) * 10) / 10;
  }
  /** L'instant exact (ms, sans arrondi) où une demande de poids `w` pourrait partir : le premier moment où le registre, ses entrées sortant au fil de leurs 24 h, laisse `spent + w ≤ DAY_CAP` (la limite que `spend`
   *  teste ; une demande à cet instant part, une entrée sort à t + 24 h exactement). null : rien à attendre (la demande passe déjà) ou jamais (w seul dépasse DAY_CAP). Les appels en vol (mémoire) ne comptent pas. */
  async function resumeAt(w = 0) {
    const es = (await ledger()).slice().sort((x, y) => x[0] - y[0]);
    let left = es.reduce((s, [, x]) => s + x, 0);
    if (w > DAY_CAP || Math.round(left * 10) / 10 + w <= DAY_CAP) return null;
    for (const [t, x] of es) {
      left -= x;
      if (Math.round(left * 10) / 10 + w <= DAY_CAP) return t + 864e5;
    }
    return null;
  }
  /** Appels pondérés du jour UTC. */
  async function spentToday() {
    const start = Date.parse(dayOf(now()));
    return Math.round((await ledger()).filter(([t]) => t >= start).reduce((s, [, w]) => s + w, 0) * 10) / 10;
  }
  /** Admission d'un appel de poids w : attend sous la limite par minute (onWait(secondes) à chaque attente), refuse au-delà de la limite du jour (24 h glissantes), marges comprises ; les appels en vol (admis, sans réponse
   *  encore) comptent dans les deux limites, en mémoire seulement. Rend `done(answered)` : seule une RÉPONSE du fournisseur (même un refus : 400, 429…) écrit le poids au décompte ; un appel sans réponse (réseau refusé,
   *  hors ligne, injoignable, pause) ne laisse rien (24 déc. 2026, BUGS ; l'ergonome). `done` est appelé une fois, toujours (finally). */
  const held = new Set(); // les appels admis et sans réponse encore : { t, w }
  let writing = Promise.resolve(); // les écritures du registre, une à la fois : deux réponses simultanées ne s'écrasent pas
  async function spend(w, {
    stale = () => false,
    onWait = () => {}
  } = {}) {
    for (;;) {
      // UNE lecture du registre sert le jour, la minute ET l'admission (`held.add`) : aucun await entre la lecture et l'admission, donc deux demandes simultanées ne passent jamais la même lecture (SOG, Sécurisation F1)
      const es = await ledger();
      for (const x of held)
        if (now() - x.t >= 864e5) held.delete(x);
      const day = Math.round(es.reduce((s, [, x]) => s + x, 0) * 10) / 10 + [...held].reduce((s, x) => s + x.w, 0);
      if (day + w > DAY_CAP) throw fail('day quota', {
        quota: true,
        spent: day,
        weight: w,
        resumeAt: await resumeAt(
          w) // l'instant où cette demande pourrait partir (null : jamais) : l'écran le dit, il ne le calcule pas
      });
      const minute = [...es.filter(([t]) => now() - t < 6e4), ...[...held].filter(x => now() - x.t < 6e4).map(x => [x.t, x.w])].sort((x,
          y) => x[0] - y[
          0]),
        used = minute.reduce((s, [, x]) => s + x, 0);
      if (used + w <= MINUTE_CAP || w > MINUTE_CAP || !minute.length) break;
      if (stale()) throw fail('stale', {
        stale: true
      });
      onWait(Math.max(1, Math.ceil((minute[0][0] + 6e4 - now()) / 1e3)));
      await new Promise(r => setTimeout(r, 2000));
    }
    const h = {
      t: now(),
      w: Math.round(w * 10) / 10
    };
    held.add(h);
    let closed = false;
    return async answered => {
      if (closed) return;
      closed = true;
      if (!answered) {
        held.delete(h);
        return;
      }
      // une réponse reçue est toujours rendue à l'appelant : si le registre ne s'écrit pas, l'appel reste compté en mémoire (`held`) au lieu d'échouer
      const p = writing.then(async () => {
        await data.put(LEDGER, {
          entries: [...(await ledger()), [h.t, h.w]]
        });
        held.delete(h);
      });
      writing = p.catch(() => {});
      try {
        await p;
        onSpend(await spentToday());
      } catch {
        /* registre ou lecteur du compteur en panne */
      }
    };
  }
  /** Un appel sans réponse du fournisseur (aucun statut HTTP : réseau refusé, hors ligne, injoignable, ou la pause avant le départ). */
  const unanswered = e => !(e?.status > 0) || e?.paused === true;

  // ---------------------------------------------------------------- jours passés
  let pruned = '';
  /** Efface les prévisions des jours avant aujourd'hui (UTC) et les METAR / TAF de plus d'un jour ; une fois par jour au
   *  plus (repère cache/weather/pruned.json). Rend le nombre effacé. */
  async function prune() {
    const today = dayOf(now());
    if (pruned === today || !data.cached || !data.remove) return 0;
    pruned = today;
    const mark = `${PREFIX}pruned.json`;
    if ((await data.get(mark).catch(() => null))?.day === today) return 0;
    let n = 0;
    for (const d of await data.cached(PREFIX).catch(() => [])) {
      const day = /\/(\d{4}-\d{2}-\d{2})\.json$/.exec(d.path)?.[1],
        obs = /^cache\/weather\/(metar|taf)\//.test(d.path);
      if (day && day < today && !d.path.startsWith(`${PREFIX}world/`) || obs && now() - (+d.at || 0) > 864e5) {
        await data.remove(d.path).catch(() => {});
        n++;
      }
    }
    await data.put(mark, {
      day: today,
      removed: n
    });
    return n;
  }

  // ---------------------------------------------------------------- run du modèle
  /** Heure du dernier run d'un modèle (secondes Unix ; métadonnées statiques d'Open-Meteo, comptée 1 quand le fournisseur répond), gardée 10 min ;
   *  null sans réponse. */
  async function run(model) {
    const k = MODELS[model]?.meta || model,
      m = runs.get(k);
    if (m && now() - m.at < META_TTL) return m.run;
    const file = `${PREFIX}${model}/meta.json`,
      c = await data.get(file).then(x => x?.meta === k ? x : null, () => null); // l'heure d'un autre modèle : ignorée
    if (c && now() - c.at < META_TTL) {
      runs.set(k, c);
      return c.run;
    }
    try {
      if (omPaused()) throw omPaused();
      // l'heure du run est UN appel au fournisseur : comptée (poids 1), rendue si le réseau refuse
      const done = await spend(1);
      let answered = false,
        r;
      try {
        r = await omCall(`https://api.open-meteo.com/data/${k}/static/meta.json`);
        answered = true;
      } catch (e) {
        answered = !unanswered(e);
        throw e;
      } finally {
        await done(answered);
      }
      const j = await r.json(),
        v = {
          at: now(),
          meta: k,
          run: Number.isFinite(+j?.last_run_initialisation_time) ? +j.last_run_initialisation_time : null
        };
      runs.set(k, v);
      await data.put(file, v);
      return v.run;
    } catch {
      return c?.run ?? null;
    }
  }
  /** Heure du run déjà connue (mémoire, puis réserve), sans rien demander ; null si elle ne l'est pas. */
  async function knownRun(model) {
    const k = MODELS[model]?.meta || model,
      m = runs.get(k);
    if (m) return m.run;
    const c = await data.get(`${PREFIX}${model}/meta.json`).then(x => x?.meta === k ? x : null, () => null);
    return c?.run ?? null;
  }
  /** Un fichier vaut pour le run où il a été lu (6 h au plus) ; 30 min si l'un des deux runs est inconnu. */
  const fresh = (f, curRun) => !!f && (curRun && f.run ? f.run === curRun && now() - f.at < RUN_TTL : now() - f.at < BLIND_TTL);

  // ---------------------------------------------------------------- prévision (cœur)
  /** Jours UTC d'une demande : days jours depuis from (un vol daté d'avant aujourd'hui, 92 jours passés au plus), sinon
   *  depuis aujourd'hui. */
  const dayListOf = (days, from) => {
    const today = Date.parse(dayOf(now())),
      first = Number.isFinite(from) ? Math.max(today - 92 * 864e5, Math.min(today, Date.parse(dayOf(from)))) : today;
    return Array.from({
      length: days
    }, (_, k) => dayOf(first + k * 864e5));
  };
  /** Cases (à la résolution du modèle) des lieux : Map id → case. */
  const cellsOf = (places, size) => {
    const cells = new Map();
    for (const p of places) {
      const c = cellOf(p.lat, p.lon, size);
      cells.set(c.id, c);
    }
    return cells;
  };
  /** Ce qui manque à la réserve pour ces cases, ces jours et ces variables au run curRun : par case, les jours et les
   *  variables absents, groupés par (premier jour, dernier jour, variables) — une demande à Open-Meteo par groupe. Les
   *  fichiers gardés (frais, sinon null) sont posés dans files. Lit la réserve seule, ne demande rien. */
  async function missingGroups(model, cells, dayList, vars, curRun, files = new Map()) {
    const keyOf = (cell, day) => path(model, cell, day);
    await Promise.all([...cells.keys()].flatMap(c => dayList.map(async d => {
      const f = await data.get(keyOf(c, d)).catch(() => null);
      files.set(keyOf(c, d), fresh(f, curRun) ? f : null);
    })));
    const groups = new Map();
    for (const c of cells.values()) {
      const need = dayList.map(d => {
        const f = files.get(keyOf(c.id, d)),
          have = new Set([...Object.keys(f?.vars || {}), ...(f?.refused || [])]);
        return [d, vars.filter(v => !have.has(v))];
      }).filter(([, m]) => m.length);
      if (!need.length) continue;
      const missing = [...new Set(need.flatMap(([, m]) => m))].sort(),
        ds = need.map(([d]) => d),
        g = `${ds[0]}|${ds.at(-1)}|${missing.join(',')}`;
      if (!groups.has(g)) groups.set(g, {
        from: ds[0],
        to: ds.at(-1),
        vars: missing,
        cells: []
      });
      groups.get(g).cells.push(c);
    }
    return [...groups.values()];
  }
  /** Prévision de lieux [{ lat, lon }] pour des variables horaires, depuis la réserve, Open-Meteo pour ce qui manque.
   *  opts : model (requis), days, from (ms : premier jour quand il est passé — un vol daté d'avant aujourd'hui ; Open-Meteo
   *  sert jusqu'à 92 jours passés), cacheOnly (rien demandé : null s'il manque quelque chose), stale, onWait. Rend { locs
   *  (un par lieu, à la forme d'Open-Meteo), run, weight, requests, cells }. */
  async function forecast(places, vars, {
    model,
    days = 2,
    from = null,
    cacheOnly = false,
    stale = () => false,
    onWait
  }) {
    prune().catch(() => {});
    // SOG-0092 : cacheOnly ne sort JAMAIS — l'heure du run n'est pas demandée à Open-Meteo (meta.json) : celle qui est connue (mémoire, puis réserve), sinon inconnue → la validité « aveugle » de 30 min de fresh()
    const curRun = cacheOnly ? await knownRun(model) : await run(model),
      size = cellSize(model),
      dayList = dayListOf(days, from),
      cells = cellsOf(places, size),
      files = new Map();
    const keyOf = (cell, day) => path(model, cell, day);
    let weight = 0,
      requests = 0;
    const jobs = await exclusive(plan);
    if (!jobs) return null;
    try {
      await Promise.all(jobs);
    } finally {
      for (const [k, j] of [...pending])
        if (jobs.includes(j)) pending.delete(k);
    }

    async function plan() {
      // lectures en cours des mêmes fichiers : attendues d'abord
      for (;;) {
        const busy = [...cells.keys()].flatMap(c => dayList.map(d => pending.get(keyOf(c, d)))).filter(Boolean);
        if (!busy.length) break;
        await Promise.allSettled(busy);
      }
      const gs = await missingGroups(model, cells, dayList, vars, curRun, files);
      // la réserve seule : il manque quelque chose de la base (refusée : null) ; il ne manque QUE 150 et 100 hPa (une addition d'un vol haut) : la réserve est servie, sans eux, et rien n'est demandé
      if (cacheOnly) return gs.some(g => g.vars.some(v => !HIGH_VARS.has(v))) ? null : [];
      // un groupe qui ne porte QUE 150 et 100 hPa est une addition d'un vol haut : son échec, quelle qu'en soit la raison (réseau refusé, 5xx, délai, quota, pause), ne fait pas perdre la
      // prévision gardée — la réserve est servie sans eux, rien n'est noté refusé (la lecture suivante réessaie) ; un groupe qui porte une variable de base échoue comme avant
      const started = gs.map(g => g.vars.every(v => HIGH_VARS.has(v)) ? fetchGroup(g).catch(() => {}) : fetchGroup(g));
      started.forEach((j, k) => {
        j.catch(() => {});
        for (const c of gs[k].cells)
          for (const d of dayList) pending.set(keyOf(c.id, d), j);
      });
      return started;
    }

    async function fetchGroup(g) {
      // `again` : la relance d'un 400 (sans la variable refusée) ne réserve PAS une seconde fois : la demande du groupe compte une fois
      const ask = async (list, again = false) => {
        const w = callWeight(g.cells.length, list.length);
        if (omPaused()) throw omPaused(); // une pause ne dépense rien
        const done = again ? async () => {}: await spend(w, {
          stale,
          onWait
        });
        const f = v => (+v).toFixed(3);
        let r,
          answered = false;
        try {
          r = await omCall('https://api.open-meteo.com/v1/forecast' +
            `?latitude=${g.cells.map(c => f(c.lat)).join(',')}&longitude=${g.cells.map(c => f(c.lon)).join(',')}` +
            `&hourly=${list.join(',')}&wind_speed_unit=kn&timeformat=unixtime&start_date=${g.from}&end_date=${g.to}` +
            `&models=${encodeURIComponent(model)}`, {
              headers: {
                accept: 'application/json'
              }
            });
          answered = true;
        } catch (e) {
          answered = !unanswered(e);
          throw e;
        } finally {
          await done(answered); // seule une réponse du fournisseur compte
          if (answered && !again) {
            weight += w;
            requests++;
          }
        }
        return [].concat(await r.json());
      };
      let list = g.vars,
        refused = [],
        out;
      try {
        out = await ask(list);
      } catch (e) {
        if (e.status !== 400 || !list.some(optional)) throw e;
        refused = list.filter(optional);
        list = list.filter(v => !optional(v));
        out = list.length ? await ask(list, true) : g.cells.map(() => ({
          hourly: {
            time: []
          }
        }));
      }
      if (out.length !== g.cells.length) throw fail('incomplete', {
        incomplete: true
      });
      // une réponse par case, découpée par jour UTC, fusionnée avec ce qui était gardé pour le même run
      await Promise.all(g.cells.map(async (c, i) => {
        const loc = out[i],
          time = loc?.hourly?.time || [];
        for (const d of dayList) {
          const k = keyOf(c.id, d),
            idx = time.map((t, n) => dayOf(t * 1000) === d ? n : -1).filter(n => n >= 0),
            old = files.get(k);
          if (!idx.length && (!refused.length || !old)) continue;
          const vs = {
            ...(old?.vars || {})
          };
          for (const v of list)
            if (loc.hourly?.[v]) vs[v] = idx.map(n => loc.hourly[v][n] ?? null);
          const f = {
            schema: 1,
            model,
            cell: c.id,
            size,
            lat: c.lat,
            lon: c.lon,
            elevation: Number.isFinite(+loc?.elevation) ? +loc.elevation : old?.elevation ?? null,
            day: d,
            times: idx.length ? idx.map(n => time[n]) : old?.times || [],
            vars: vs,
            refused: [...new Set([...(old?.refused || []), ...refused])],
            run: old ? old.run : curRun,
            at: old ? old.at : now()
          };
          files.set(k, f);
          await data.put(k, f);
        }
      }));
    }

    const locs = places.map(p => {
      const c = cellOf(p.lat, p.lon, size),
        fs = dayList.map(d => files.get(keyOf(c.id, d))).filter(Boolean),
        hourly = {
          time: fs.flatMap(f => f.times)
        };
      for (const v of vars)
        if (fs.some(f => f.vars[v])) hourly[v] = fs.flatMap(f => f.vars[v] || f.times.map(() => null));
      return {
        latitude: c.lat,
        longitude: c.lon,
        elevation: fs.find(f => f.elevation != null)?.elevation ?? null,
        hourly
      };
    });
    return {
      locs,
      run: curRun,
      weight: Math.round(weight * 10) / 10,
      requests,
      cells: cells.size
    };
  }

  const placeOk = p => Number.isFinite(+p?.lat) && Number.isFinite(+p?.lon);
  // ---------------------------------------------------------------- lecteurs
  /** Demande d'aloft (lieux, modèle, instant, variables, jours) ; null sans lieu. */
  function aloftRequest(samples, when, model, topFt) {
    // when : un instant pour tout le vol, ou un tableau (un instant par lieu : l'heure de passage, SOG-0928) ; un instant absent ou invalide
    // prend maintenant, jamais un trou ; les jours demandés vont jusqu'au dernier passage, la demande reste UNE (même grille, mêmes variables)
    const at = (samples || []).map((p, i) => [p, secOf(Array.isArray(when) ? when[i] : when, now())]).filter(([p]) => placeOk(p)).slice(0,
        MAX_SAMPLES),
      pts = at.map(x => x[0]),
      ts = at.map(x => x[1]);
    if (!pts.length) return null;
    const mid = pts[Math.floor(pts.length / 2)],
      t = ts[0];
    return {
      pts,
      m: model ? infoOf(model) : modelFor(+mid.lat, +mid.lon),
      t,
      ts,
      vars: aloftVars(topFt),
      days: daysFor(Math.max(...ts), now()),
      from: null
    };
  }
  /** Demande de grid (lieux, modèle, variables, jours, premier jour) ; null sans lieu ni variable ; plus de 400 lieux :
   *  refusé (tooMany). */
  function gridRequest(places, when, vars, {
    model,
    days,
    from = null
  } = {}) {
    const pts = (places || []).filter(placeOk);
    if (!pts.length || !vars?.length) return null;
    if (pts.length > MAX_PLACES) throw fail('too many places', {
      tooMany: true,
      max: MAX_PLACES
    });
    const lat = pts.reduce((s, p) => s + +p.lat, 0) / pts.length,
      lon = pts[Math.floor(pts.length / 2)].lon;
    return {
      pts,
      m: model ? infoOf(model) : modelFor(lat, +lon),
      vars: [...new Set(vars)],
      days: days || daysFor(secOf(when, now()), now()),
      from
    };
  }
  /** Vents et températures en altitude aux lieux d'une route (samples, 24 au plus) à l'instant when (un tableau : un instant par
   *  lieu, l'heure de passage) : le modèle selon le
   *  lieu du milieu (ou opts.model) ; opts.topFt : le plus HAUT niveau (ft, altitude pression) que le calcul lira, niveaux comparés compris : au-dessus du dernier niveau
   *  d'hier (200 hPa) la demande ajoute 150 et 100 hPa, sinon elle est celle d'hier à l'identique (levelsFor) ; { model { id, name, short }, run, time (celui du premier lieu), times (un par lieu), profiles (un par lieu, dans l'ordre), weight,
   *  requests, cells } ; null (cacheOnly) s'il manque quelque chose. */
  async function aloft(samples, when, {
    model,
    cacheOnly = false,
    stale,
    onWait,
    topFt
  } = {}) {
    const q = aloftRequest(samples, when, model, topFt);
    if (!q) return null;
    const {
      pts,
      m,
      ts
    } = q,
    r = await forecast(pts, q.vars, {
      model: m.id,
      days: q.days,
      cacheOnly,
      stale,
      onWait
    });
    if (!r) return null;
    const profiles = profilesAt(r.locs, ts);
    return {
      model: m,
      run: r.run,
      time: profiles[0]?.time ?? ts[0],
      times: profiles.map((p, i) => p.time ?? ts[i]),
      profiles,
      weight: r.weight,
      requests: r.requests,
      cells: r.cells
    };
  }
  /** Prévision d'une grille de lieux (Atmosphère) pour des variables horaires, jusqu'à when (jours compris) ; modèle selon
   *  le centre (ou opts.model) ; plus de 400 lieux : refusé (tooMany). { locs, model, run, weight, requests, cells } ; null
   *  (cacheOnly) s'il manque quelque chose. */
  async function grid(places, when, vars, {
    model,
    days,
    from = null,
    cacheOnly = false,
    stale,
    onWait
  } = {}) {
    const q = gridRequest(places, when, vars, {
      model,
      days,
      from
    });
    if (!q) return null;
    const r = await forecast(q.pts, q.vars, {
      model: q.m.id,
      days: q.days,
      from: q.from,
      cacheOnly,
      stale,
      onWait
    });
    return r && {
      ...r,
      model: q.m
    };
  }
  /** Ce que coûterait une demande, sans rien demander (Atmosphère : « ≈ n appels » avant « Charger ») : la réserve seule et
   *  le run déjà connu (jamais les métadonnées d'Open-Meteo). request : { kind: 'aloft', samples, when, model?, topFt? } (topFt : voir levelsFor) ou
   *  { kind: 'grid', places, when, vars, model?, days?, from? }. Rend { model, weight (appels pondérés de ce qui manque),
   *  requests, cells, cached (true : rien ne manque) } ; null sans lieu. Une estimation : un run plus récent, ou une
   *  variable refusée par le modèle, change le compte au chargement. */
  async function cost(request = {}) {
    const q = request.kind === 'aloft' ? aloftRequest(request.samples, request.when, request.model, request.topFt) : gridRequest(request
      .places,
      request.when, request.vars, request);
    if (!q) return null;
    const cells = cellsOf(q.pts, cellSize(q.m.id)),
      gs = await missingGroups(q.m.id, cells, dayListOf(q.days, q.from), q.vars, await knownRun(q.m.id)),
      weight = gs.reduce((s, g) => s + callWeight(g.cells.length, g.vars.length), 0);
    return {
      model: q.m,
      weight: Math.round(weight * 10) / 10,
      requests: gs.length,
      cells: cells.size,
      cached: !gs.length
    };
  }

  // ---------------------------------------------------------------- METAR et TAF
  /** Observations (kind metar | taf) de terrains, gardées 30 min : { items { OACI: forme JSON d'aviationweather }, source
   *  (launcher | direct | cache), noTaf (TAF sans lanceur ni clé météo), offline } ; cacheOnly : seulement la réserve. */
  async function obs(kind, ids, {
    cacheOnly = false
  } = {}) {
    const list = [...new Set([].concat(ids || []).map(x => String(x || '').trim().toUpperCase()).filter(x => /^[A-Z0-9]{3,4}$/.test(x)))],
      items = {},
      file = id => `${PREFIX}${kind}/${id}.json`;
    let missing = [];
    for (const id of list) {
      const f = await data.get(file(id)).catch(() => null);
      if (f?.data) items[id] = f.data;
      if (!f || now() - f.at > OBS_TTL) missing.push(id);
    }
    const out = {
      items,
      source: 'cache',
      noTaf: false,
      offline: false
    };
    if (!missing.length || cacheOnly) return out;
    const keep = async (x, source) => {
      if (!x?.icaoId) return;
      items[x.icaoId] = x;
      await data.put(file(x.icaoId), {
        at: now(),
        source,
        data: x
      });
    };
    try {
      // 1. aviationweather.gov (forme JSON décodée), relayé par le lanceur quand la page est servie par un
      for (let i = 0; i < missing.length; i += 40) {
        const r = await call(`https://aviationweather.gov/api/data/${kind}?ids=${encodeURIComponent(missing.slice(i, i + 40).join(','))}&format=json`);
        for (const x of r.status === 204 ? [] : await r.json()) await keep(x, 'launcher');
      }
      out.source = 'launcher';
      return out;
    } catch (e) {
      if (e.offline) return {
        ...out,
        offline: true
      };
      if (!e.unreachable) throw e;
    }
    // 2. sans lanceur : METAR bruts de metar.vatsim.net ; TAF d'avwx.rest avec la clé de l'appareil, terrain par terrain
    try {
      if (kind === 'metar') {
        for (let i = 0; i < missing.length; i += 40) {
          const r = await call(`https://metar.vatsim.net/metar.php?id=${encodeURIComponent(missing.slice(i, i + 40).join(','))}`, {
            headers: {
              accept: 'text/plain'
            }
          });
          for (const x of decodeMetars(await r.text(), now())) await keep(x, 'direct');
        }
      } else
        for (const id of missing.slice(0, 12)) {
          try {
            await keep(fromAvwxTaf(await (await call(`https://avwx.rest/api/taf/${encodeURIComponent(id)}`)).json()), 'direct');
          } catch (e) {
            if (e.unreachable) { // pas de clé météo sur l'appareil : inutile d'insister
              out.noTaf = true;
              break;
            }
            if (e.offline) throw e;
          }
        }
      out.source = 'direct';
    } catch (e) {
      if (!e.offline) throw e;
      out.offline = true;
    }
    return out;
  }

  // ---------------------------------------------------------------- SIGMET
  // Les deux familles du flux public d'aviationweather.gov, lues par le relais du lanceur (pas de CORS) : { items, at, source, cacheOnly, missing? }.
  // Une famille lue dans les 30 min est servie de la réserve ; sinon elle est relue, UNE demande à la fois par famille ; un échec de lecture sert la copie gardée
  // si elle a moins de SIG_KEEP_MAX_MS (au-delà, ce qu'un SIGMET dit n'est plus à montrer : la famille est « manquante »). La décision d'hôte (l'ergonome, 24 déc. 2026) :
  // au plus une lecture par 30 min et par flux, la réponse gardée et réutilisée Y COMPRIS après une erreur : une erreur de l'hôte (un code HTTP, un flux illisible) met CE flux
  // au repos 30 min, un 429 met les DEUX flux au repos (30 min, ou son Retry-After s'il est plus long, une heure au plus) ; pendant le repos AUCUNE demande ne part, la copie gardée
  // sert selon la règle ci-dessus, et sans copie l'appel lève `paused` (+ `wait`, en secondes ; `status` : le code de l'hôte) : « le site demande d'attendre ». Un flux démesuré (le lecteur borne les éléments, anneaux et points : `badFeed`, S4) est un flux illisible : au repos, rien gardé. Ni hors ligne
  // ni injoignable ne mettent au repos : aucune demande n'a atteint l'hôte ; un « occupé » du RELAIS (503, `X-SOG-Reason: busy`) n'est pas l'hôte : traité comme hors ligne (`offline`, `busy`), ni repos ni échec compté,
  // la copie gardée sert et une nouvelle tentative part au geste suivant. Le repos SE GARDE (cache/weather/sigmet/rest.json, lu à la première lecture) : une page rechargée ne renvoie pas de demande pendant le repos. `families` (défaut ['isigmet'] SEUL :
  // la décision de l'ergonome, 24 déc. 2026) nomme les familles voulues ; `airsigmet` ne se lit que si l'appelant le demande. Une lecture PARTIELLE ne passe jamais pour
  // « aucun SIGMET » : `missing` nomme la famille sans réponse ni copie (absent quand toutes sont là). Ne lève que si aucune famille n'a rien donné, et sans jamais
  // rendre le texte du flux. Le lecteur (sigmet.js) n'est chargé qu'à la première lecture : les modules qui n'ont pas besoin des SIGMET ne le portent pas.
  const SIG_FAMILIES = ['isigmet', 'airsigmet'],
    SIG_TTL_MS = SIGMET_TTL_MS,
    // 3 h : valeur de DÉPART (l'ergonome, 24 déc. 2026), à réviser. Au-delà, des SIGMET émis depuis cette lecture sont inconnus : servir la copie comme courante serait pire que dire « non lus ».
    SIG_KEEP_MAX_MS = 3 * 3600e3,
    SIG_REST_MS = SIG_TTL_MS, // le repos d'un flux après une erreur de l'hôte : sa borne de lecture
    SIG_REST_MAX_MS = 3600e3, // un Retry-After plus long n'est pas suivi au-delà (callRun le borne déjà à 3600 s)
    SIG_SOURCE = SIGMET_HOST,
    // les raisons du relais pour une panne APRÈS l'envoi (tools/launch.py, marquées hors ligne) : une panne de l'hôte, au repos comme un code ; `busy`, injoignable et hors ligne sans ces raisons : jamais
    SIG_REST_REASONS = ['timeout', 'reset', 'refused'],
    sigFlight = new Map(), // famille → lecture en cours
    sigRest = new Map(), // famille → { until (ms), status } : avant `until`, aucune demande ne part pour ce flux
    SIG_DEFAULT = ['isigmet'];
  let sigLib = null;
  const sigFile = fam => `${PREFIX}sigmet/${fam}.json`,
    sigRestFile = `${PREFIX}sigmet/rest.json`,
    /** Le repos gardé, RELU à chaque lecture d'une famille (SOG-1003, K3669 : le refus d'une autre page du poste vaut pour celle-ci, jamais un repos lu une fois par page) et fusionné sans jamais raccourcir
     *  un repos déjà connu ; un repos fini, absurde (plus loin que la borne) ou d'une famille inconnue est ignoré. */
    sigRestLoad = () => data.get(sigRestFile).then(f => {
      for (const fam of SIG_FAMILIES) {
        const r = f && typeof f === 'object' ? f[fam] : null,
          left = r && Number.isFinite(r.until) ? r.until - now() : 0;
        if (left > 0 && left <= SIG_REST_MAX_MS && !(sigRest.get(fam)?.until >= r.until)) sigRest.set(fam, {
          until: r.until,
          status: Number.isInteger(r.status) && r.status >= 0 && r.status < 600 ? r.status : 0
        });
      }
    }).catch(() => {}),
    /** La copie gardée d'une famille si elle est utilisable (forme, heure, moins de SIG_KEEP_MAX_MS), sinon null. */
    sigKept = f => f && Array.isArray(f.data) && Number.isFinite(f.at) && now() - f.at >= 0 && now() - f.at <= SIG_KEEP_MAX_MS ? f : null,
    /** Un verrou ENTRE les pages du même poste (Web Locks), tenu le temps d'une lecture : la lecture en cours d'une page est celle des autres, qui relisent ensuite la copie gardée (fraîche : aucune demande) ;
     *  les familles d'une même lecture partent ensemble sous ce verrou, comme avant ; sans l'API, chaque page lit pour elle (comme avant). */
    sigLock = fn => {
      const L = typeof navigator !== 'undefined' ? navigator.locks : null;
      if (!L?.request) return fn();
      let ran = false;
      // un verrou refusé avant d'avoir couru (une origine opaque : SecurityError) : la lecture part sans verrou, comme sans l'API
      return L.request('sog-sigmet', () => (ran = true, fn())).catch(e => {
        if (ran) throw e;
        return fn();
      });
    },
    // l'écriture FUSIONNE : le repos qu'une autre page a posé depuis la lecture n'est pas perdu
    sigRestSave = async () => {
        await sigRestLoad();
        await data.put(sigRestFile, Object.fromEntries([...sigRest].filter(([, r]) => r.until > now()))).catch(() => {});
      },
      sigTriedFile = `${PREFIX}sigmet/tried.json`,
      sigTried = new Map(), // famille → ms : l'heure du dernier essai (mémoire de la page, fusionnée avec celle du magasin)
      /** Les heures des derniers essais par famille ({ famille: ms }) : le magasin fusionné à la mémoire (la plus récente gagne) ; une valeur qui n'est pas un nombre fini, ou dans le futur, est ignorée. */
      sigTriedRead = async () => {
          const f = await data.get(sigTriedFile).catch(() => null);
          for (const fam of SIG_FAMILIES) {
            const v = f && typeof f === 'object' ? f[fam] : null;
            if (Number.isFinite(v) && v <= now() && !(sigTried.get(fam) >= v)) sigTried.set(fam, v);
          }
          return Object.fromEntries(sigTried);
        },
        sigTriedWrite = () => data.put(sigTriedFile, Object.fromEntries(sigTried)).catch(() => {}),
        /** L'essai est horodaté AVANT la demande (une page fermée en route perd l'écriture de la réponse : l'heure, elle, reste). */
        sigTriedMark = async fam => {
            await sigTriedRead();
            sigTried.set(fam, now());
            await sigTriedWrite();
          },
          /** Un essai qui n'a pas atteint l'hôte (relais occupé, injoignable, hors ligne sans raison de panne) rend son heure : la lecture d'office n'attend pas 30 min pour rien. */
          sigTriedBack = async (fam, prev) => {
              if (prev === undefined) sigTried.delete(fam);
              else sigTried.set(fam, prev);
              await sigTriedWrite();
            },
            sigReader = () => sigLib ||= import(new URL('./sigmet.js?v=0', import.meta.url).href).catch(e => {
              sigLib = null;
              throw e;
            });
  /** Lit une famille au flux, la garde et rend { items, at } ; lève (jamais le texte du flux) sur tout échec ; au repos : lève `paused` sans demande. */
  async function sigmetRead(fam, auto = false) {
    await sigRestLoad();
    const rest = sigRest.get(fam);
    if (rest && now() < rest.until) throw fail('resting after an error of the host', {
      paused: true,
      wait: Math.max(1, Math.ceil((rest.until - now()) / 1e3)),
      ...(rest.status ? {
        status: rest.status
      } : {})
    });
    // la lecture d'OFFICE (jamais un geste du pilote : celui-là part) attend 30 min après le dernier essai, même sans copie ni repos écrits (une page fermée en route)
    const at = (await sigTriedRead())[fam];
    if (auto) {
      if (at !== undefined && now() - at < SIG_REST_MS) throw fail('tried less than 30 min ago', {
        paused: true,
        wait: Math.max(1, Math.ceil((SIG_REST_MS - (now() - at)) / 1e3))
      });
    }
    await sigTriedMark(fam);
    try {
      return await sigmetGet(fam);
    } catch (e) {
      if (e?.reason === 'busy' || e?.unreachable || e?.offline && !SIG_REST_REASONS.includes(e.reason)) await sigTriedBack(fam, at);
      if (e?.reason === 'busy') throw fail(
        'launcher busy', { // le relais n'a pas de place : l'hôte n'a pas été interrogé (ni repos, ni échec compté), la prochaine tentative part au geste suivant
          offline: true,
          busy: true,
          reason: 'busy',
          ...(e.retryAfter ? {
            retryAfter: e.retryAfter
          } : {})
        });
      if (e?.status === 429) {
        const until = now() + Math.min(SIG_REST_MAX_MS, Math.max(SIG_REST_MS, (e.retryAfter || 0) * 1e3));
        for (const x of SIG_FAMILIES) sigRest.set(x, {
          until,
          status: 429
        });
      } else if (e?.status || e?.badFeed || e?.noCode || SIG_REST_REASONS.includes(e?.reason)) sigRest.set(fam, {
        until: now() + SIG_REST_MS,
        status: e.status || 0
      });
      if (e?.status === 429 || e?.status || e?.badFeed || e?.noCode || SIG_REST_REASONS.includes(e?.reason)) await sigRestSave();
      throw e;
    }
  }
  async function sigmetGet(fam) {
    // une panne SANS code HTTP ni marque du relais (délai dépassé, connexion coupée : l'exception nue du réseau) a pu atteindre l'hôte : elle pose le repos comme un code ; hors ligne et injoignable, jamais
    const r = await call(`https://aviationweather.gov/api/data/${fam}?format=json`).catch(e => {
      throw e && typeof e === 'object' && !e.offline && !e.unreachable && !e.status && !e.badFeed ? Object.assign(e, {
        noCode: true
      }) : e;
    });
    let json;
    try {
      json = r.status === 204 ? [] : await r.json();
    } catch {
      throw fail('unreadable feed', {
        badFeed: true
      });
    }
    if (!Array.isArray(json)) throw fail('unreadable feed', {
      badFeed: true
    });
    const {
      items,
      skipped
    } = (await sigReader()).readSigmetsCounted(json,
        fam), // skipped : les éléments que le lecteur a écartés (illisibles, heures aberrantes), comptés pour la tête de la carte
      at = now(),
      lost = skipped ? {
        skipped
      } : {};
    await data.put(sigFile(fam), {
      at,
      source: SIG_SOURCE,
      data: items,
      ...lost
    }).catch(() => {});
    return {
      items,
      at,
      ...lost
    };
  }
  /** Une famille : { fam, items | null, at, err? } ; items null = rien d'utilisable (ni lu ni gardé). */
  async function sigmetFamily(fam, cacheOnly, auto = false) {
    const f = await data.get(sigFile(fam)).catch(() => null),
      kept = sigKept(f),
      keep = err => ({
        fam,
        items: kept ? kept.data : null,
        at: kept ? kept.at : 0,
        ...(kept?.skipped > 0 ? {
          skipped: Math.floor(kept.skipped)
        } : {}),
        ...(err ? {
          err
        } : {})
      });
    if (kept && now() - kept.at <= SIG_TTL_MS || cacheOnly) return keep();
    const fk = auto ? `${fam}|auto` : fam; // un geste ne rejoint pas la lecture d'office que son attente aurait refusée
    let p = sigFlight.get(fk);
    if (!p) {
      p = sigmetRead(fam, auto).finally(() => sigFlight.delete(fk));
      sigFlight.set(fk, p);
    }
    try {
      return {
        fam,
        ...(await p)
      };
    } catch (e) {
      return keep(e);
    }
  }
  /** Les SIGMET des familles voulues (`families`, défaut ['isigmet'] ; 'airsigmet' seulement si demandé), en une forme (frame/lib/sigmet.js) : { items, at (ms, la plus ancienne famille servie ; 0 sans rien), source, cacheOnly, missing? } ;
   *  cacheOnly : seulement la réserve (rien de gardé : items [], at 0, sans lever). */
  async function sigmet({
    cacheOnly = false,
    families,
    auto = false
  } = {}) {
    const want = (Array.isArray(families) ? SIG_FAMILIES.filter(x => families.includes(x)) : []),
      list = want.length ? want : SIG_DEFAULT,
      read = () => Promise.all(list.map(fam => sigmetFamily(fam, !!cacheOnly, auto === true))),
      // sous le verrou des pages : une autre page qui lisait a posé sa copie ; chaque famille la relit en entrant (sigmetFamily) et ne demande rien si elle est fraîche
      res = await (cacheOnly ? read() : sigLock(read)),
      got = res.filter(x => x.items),
      missing = res.filter(x => !x.items).map(x => x.fam);
    if (!got.length) {
      if (cacheOnly) return {
        items: [],
        at: 0,
        source: SIG_SOURCE,
        cacheOnly: true,
        missing
      };
      throw res.find(x => x.err?.offline)?.err || res.find(x => x.err)?.err || fail('sigmet unavailable', {});
    }
    const skipped = got.reduce((n, x) => n + (x.skipped || 0), 0); // les écartés de toutes les familles servies
    return {
      items: got.flatMap(x => x.items),
      at: Math.min(...got.map(x => x.at)),
      source: SIG_SOURCE,
      ...(skipped ? {
        skipped
      } : {}),
      cacheOnly: !!cacheOnly,
      ...(missing.length ? {
        missing
      } : {})
    };
  }

  // ---------------------------------------------------------------- synoptique monde
  const WORLD_DIR = `${PREFIX}world/`,
    // où sont les pages : la publication (<racine>/weather/world/), sinon ce que le lanceur sert de data/local/ (aerodb les y écrit,
    // jamais synchronisées, 17 Mo toutes les six heures) ; dans cet ordre, rien d'autre (SOG-0138)
    WORLD_BASES = ['weather/world/', 'data/weather/world/'];
  let worldIdx = null,
    worldTried = 0,
    worldFrom = 0; // la base qui a répondu en dernier : les échéances d'un index y sont d'abord cherchées
  /** JSON d'un fichier des pages : la base indiquée d'abord (0 : la publication), puis l'autre ; absent des deux ou en échec : null. */
  async function worldJson(f, init, first = 0) {
    for (const i of first === 0 ? [0, 1] : [1, 0]) {
      try {
        const j = await (await call(new URL(WORLD_BASES[i] + f, root || 'http://invalid/').href, init)).json();
        worldFrom = i;
        return j;
      } catch {
        /* absent de cette base : la suivante */
      }
    }
    return null;
  }
  const worldSteps = new Map();
  const validIndex = w => !!(w && w.schema === 1 && w.lats?.length && w.lons?.length && Array.isArray(w.times) && w.times
    .length && w.files?.length === w.times.length);
  /** Index du synoptique : celui de l'appareil s'il a moins de 6 h, sinon celui des pages (gardé à son tour ; pas de nouvel
   *  essai avant 10 min), sinon le plus ancien tant que sa dernière échéance est à venir ; null sans publication. */
  async function worldIndex(fresh = false) {
    const mine = await data.get(`${WORLD_DIR}index.json`).catch(() => null),
      ok = validIndex(mine) ? mine : null;
    if (ok && !fresh && now() - ok.built * 1000 < WORLD_TTL) return ok;
    let got = null;
    if (root && (fresh || now() - worldTried >
        WORLD_RETRY)) { // fresh : une publication vient d'être faite (le lanceur l'a construite), rien n'attend
      worldTried = now();
      got = await worldJson('index.json', {
        cache: 'no-cache'
      });
    }
    if (validIndex(got) && (!ok || got.built > ok.built)) {
      await data.put(`${WORLD_DIR}index.json`, got).catch(() => {});
      worldSteps.clear();
      // échéances d'un index précédent : retirées de l'appareil
      const keep = new Set([...got.files, ...(got.altFiles || [])].map(f => WORLD_DIR + f));
      for (const d of await data.cached?.(WORLD_DIR).catch(() => []) || [])
        if (!d.path.endsWith('/index.json') && !keep.has(d.path)) await data.remove?.(d.path).catch(() => {});
      return got;
    }
    return ok && ok.times.at(-1) * 1000 > now() ? ok : null;
  }
  /** Synoptique monde : sans k, l'index (ou null) ; avec k, l'échéance k de l'index courant (alt : son fichier des niveaux
   *  de pression), de l'appareil d'abord ; null si elle manque. */
  async function world(k = null, {
    alt = false,
    fresh = false // l'index relu tout de suite (après la construction du lanceur), sans le délai de 10 min ni la garde de 6 h
  } = {}) {
    if (!worldIdx || fresh) {
      worldIdx = worldIndex(fresh);
      worldIdx.finally(() => setTimeout(() => worldIdx = null, WORLD_RETRY)).catch(() => {});
    }
    const w = await worldIdx;
    if (k == null || !w) return w;
    const f = alt ? w.altFiles?.[k] : w.files[k];
    if (!f) return null;
    const key = `${w.built}:${f}`;
    if (!worldSteps.has(key)) worldSteps.set(key, (async () => {
      const p = WORLD_DIR + f,
        mine = await data.get(p).catch(() => null);
      if (mine?.vars) return mine;
      const s = await worldJson(f, undefined, worldFrom);
      if (s?.vars) await data.put(p, s).catch(() => {});
      return s?.vars ? s : null;
    })());
    return worldSteps.get(key);
  }

  return {
    aloft,
    grid,
    cost,
    metar: (ids, opts) => obs('metar', ids, opts),
    taf: (ids, opts) => obs('taf', ids, opts),
    sigmet,
    world,
    run,
    spent,
    spentToday,
    share: async () => dayShare(await spent()),
    shareOf: async weight => dayShare(
      weight
    ), // la même règle pour un poids quelconque (le devis d'une demande, un total) : « {p} % du quota de 24 h », affiché à partir de 1 % (kind 'part')
    resumeAt,
    prune,
    modelFor,
    cellOf: (lat, lon, model) => cellOf(lat, lon, cellSize(model)),
    QUOTA
  };
}
