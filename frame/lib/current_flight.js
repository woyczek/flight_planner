// V3 frame/lib (propriétaire : fuel ; report, maps et le cadre s'en servent) — écriture du vol courant
// (pilot/<trigramme>/current_flight.json) à plusieurs mains, en calcul pur : chaque module relit l'enregistrement et n'y
// remplace que ses propres champs ; progress est partagé, chacun n'y remplace que ses clés (progress.actual appartient
// au cadre). Ni page, ni stockage, ni réseau.
//
// Le temps (flight_time.js) et la route et ses procédures (flight_path.js) sont dans deux fichiers depuis le 29 octobre 2026
// (§ 10.29 b) ; ce fichier les ré-exporte pendant la transition : importer de préférence depuis eux.
// API :
//   FUEL_FIELDS : champs de premier niveau écrits par fuel ; FUEL_PROGRESS : clés de progress écrites par fuel.
//   arrInfoOf(f) : les données d'arrivée gardées par Carburant (SOG-0325), relues bornées (le suivi du vol, le compte rendu).
//   MISSION_AS, missionAsOf(f) : à quel titre le vol suit sa mission (SOG-0442), liste fermée ; écrit par Carburant seul.
//   flightIcaos(f) : les terrains d'un vol, dans l'ordre [départ, arrivée, dégagement], en majuscules, sans doublon : la liste dont la veille du cadre (need_watch.js) demande le pays à aerodb ;
//   rewrite(data, path, fn, { tries }) : lire, calculer, écrire SANS écraser l'écriture d'un autre entre-temps (put conditionnel, relu si refusé) ;
//   routeBase(rec), changesOf(base, mine), applyChanges(stored, ch), setRoute(data, path, ch, { by }) : un seul écrivain de la route et
//     du niveau (R-F4, voir plus bas) ; Carburant ne passe plus route ni level par merge.
//   merge(stored, mine, { fields, progressKeys, by }) → l'enregistrement à écrire : stored (relu juste avant), avec les
//     champs fields de mine (un champ absent de mine n'est pas touché ; null efface) et, dans progress, les clés
//     progressKeys de mine.progress ; progress: null de mine n'efface que ces clés-là (la position réelle du cadre,
//     progress.actual, reste ; progress devient null s'il ne reste rien) ; schema, by et updated_at posés.
//   isStarted(f), refTime(f), legTimes(f, { path }), etaOf(f, now, { path }), plannedPositionAt(f, now, { path }), TAXI_MIN :
//     le vol dans le temps, dérivé de started.at / planned_at, quote et profile (voir plus bas ; modules/maps/SPEC.md § 13).
//   proceduresOf(f), loadProcedures(aerodb, f) (sans doublon : dedupProcs), expandedPath(f, procs), flownPath(path) : la route et ses procédures choisies
//     (SID, STAR, approche : V3_SPECIFICATION § 10.20), un seul chemin pour le profil, les marques, les heures et le devis.
//   altitudeAt(f, nm, { cruiseFt, flown, total }), routeNmToFlown(f, flown, points) : l'altitude prévue le long du chemin volé
//     (profile.path, sinon montée / croisière / descente), et les distances de la route ramenées sur ce chemin ;
//   flightVertical(f, { cruiseFt, flown, total, depFt, arrFt }) : { path, marks, levelFt, distanceNm } du vol SANS profile.path (le calcul du devis,
//     d'après tocNm / todNm du profil ; SOG-0927), null sans niveau ni distance : la Carte le lit, aucun second calcul.
//   UPPER_BAND_FT, levelBand(ft) : la coupe du FL195 (pieds), une seule valeur pour Carburant, la Carte et flightNeeds d'AeroDB (sa part « fra-rad ») ;
//     levelBand → 'high' au FL195 ou plus, 'low' pour un niveau lu dessous (un nombre fini > 0), null sans niveau. K3339 la vérifie.

export const FUEL_FIELDS = ['aircraft', 'route', 'level', 'wind', 'windSource', 'isaDev', 'profile', 'quote', 'weather', 'ofp',
  'started', 'planned_at', 'mission', // mission : l'id de la mission d'où vient le vol (modules/missions SPEC § 4)
  'missionAs', // SOG-0442 : à quel titre le vol la suit (MISSION_AS), écrit dans le geste qui écrit `mission` ; lu par missionAsOf
  'missionCategory', // sa catégorie (SOG-0041, § 10.38), lue par la migration de mission_themes.js (fromCategory)
  'airline', // le code de la compagnie où le vol est préparé (SOG-0041) : le compte rendu en propose les familles
  'theme',
  'series', // le thème et le sous-thème du vol (SOG-0202 T2, § 10.48) : choisis à l'étape Vol, remplis par la mission ; le compte rendu les reprend
  'fpl', // le plan de vol OACI du vol : { sts }, le motif de traitement spécial (STS/), code de la liste fermée (modules/fuel/fpl_sts.js)
  'arr_info', // SOG-0325 : les données d'arrivée (altitude, QNH, ATIS) avec leur heure et leur source ; lues bornées par arrInfoOf
  'example' // le vol d'exemple de « Voir la démo » (frame/lib/demo_flight.js) : vrai tant que le pilote ne l'a pas changé ; Carburant l'écrit à false (jamais un delete : merge garde ce que S.flight n'a pas) ; un vol exemple n'est jamais envoyé
];
export const FUEL_PROGRESS = ['at', 'plannedPos', 'eta', 'fuelRemainingKg', 'remainingNm', 'phase'];

/** La coupe du FL195, en pieds : voies basses et hautes, la parité de niveau de Carburant, la part « fra-rad » de flightNeeds (AeroDB). Les scripts
 *  qui ne peuvent pas l'importer en gardent une copie, égale (K3339). */
export const UPPER_BAND_FT = 19500;
/** La bande d'un niveau (pieds) : 'high' au FL195 ou plus, 'low' pour un niveau lu dessous, null sans niveau (absent, 0, négatif, non fini). */
export const levelBand = ft => typeof ft !== 'number' || !Number.isFinite(ft) || ft <= 0 ? null : ft >= UPPER_BAND_FT ? 'high' : 'low';

/** Enregistrement à écrire (voir l'en-tête). */
export function merge(stored, mine, {
  fields = [],
  progressKeys = [],
  by = ''
} = {}) {
  const cur = stored && typeof stored === 'object' ? stored : {},
    out = {
      ...cur
    };
  for (const k of fields)
    if (mine && Object.prototype.hasOwnProperty.call(mine, k)) out[k] = mine[k];
  if (mine && Object.prototype.hasOwnProperty.call(mine, 'progress') && progressKeys.length) {
    const p = {
      ...(cur.progress && typeof cur.progress === 'object' ? cur.progress : {})
    };
    if (mine.progress === null) {
      for (const k of progressKeys) delete p[k];
      out.progress = Object.keys(p).length ? p : null;
    } else if (mine.progress && typeof mine.progress === 'object') {
      for (const k of progressKeys)
        if (Object.prototype.hasOwnProperty.call(mine.progress, k)) p[k] = mine.progress[k];
      out.progress = p;
    }
  }
  out.schema = 1;
  if (by) out.by = by;
  out.updated_at = new Date().toISOString();
  return out;
}

// ---------------------------------------------------------------- un seul écrivain de la route et du niveau (refonte R-F4, 5 nov. 2026)
// Deux modules écrivent la route et le niveau du vol courant (Carburant, la Carte). Chacun en garde une copie ; écrire la copie entière
// ramenait l'état d'avant un geste de l'autre (SOG-0013 : un vieux plan revient entre les écrans). La règle : un module n'écrit que ce
// qu'il a changé depuis sa dernière lecture de l'enregistrement (sa base), clé par clé de route, et le niveau ; ce qu'un autre a écrit
// entre-temps reste. Pur sauf setRoute, qui lit et écrit par la couche de données qu'on lui donne (aucun DOM).

/** Copie profonde de données JSON (undefined → null pour les valeurs isolées). */
const jclone = v => v === undefined ? null : JSON.parse(JSON.stringify(v));
/** La base d'une copie : la route et le niveau de l'enregistrement tels qu'ils ont été lus ou écrits. */
export const routeBase = rec => ({
  route: jclone(rec?.route ?? null),
  level: jclone(rec?.level ?? null)
});
/** Ce qu'une copie a changé depuis sa base : { route: { clé: valeur }, removed: [clés retirées], level? } ; null sans changement. */
export function changesOf(base, mine) {
  const b = base?.route && typeof base.route === 'object' ? base.route : {},
    m = mine?.route && typeof mine.route === 'object' ? mine.route : {},
    route = {},
    removed = [];
  for (const k of Object.keys(m))
    if (JSON.stringify(m[k]) !== JSON.stringify(b[k])) route[k] = jclone(m[k]);
  for (const k of Object.keys(b))
    if (!Object.prototype.hasOwnProperty.call(m, k)) removed.push(k);
  const out = {
    route,
    removed
  };
  if (JSON.stringify(mine?.level ?? null) !== JSON.stringify(base?.level ?? null)) out.level = jclone(mine?.level ?? null);
  return Object.keys(route).length || removed.length || 'level' in out ? out : null;
}
/** L'enregistrement stored avec ces changements : les clés de route changées remplacées, les retirées ôtées, le niveau s'il a changé ;
 *  le reste tel qu'il est. Pur. */
export function applyChanges(stored, ch) {
  const out = {
    ...(stored && typeof stored === 'object' ? stored : {})
  };
  if (!ch) return out;
  const route = {
    ...(out.route && typeof out.route === 'object' ? out.route : {}),
    ...jclone(ch.route || {})
  };
  for (const k of ch.removed || []) delete route[k];
  out.route = route;
  if ('level' in ch) out.level = jclone(ch.level);
  return out;
}
/** La date d'une fiche lue (updated_at, updatedAt) : ce que put attend en `expect` ('' pour un fichier absent ; la même règle que frame_data.js). */
const stampOf = rec => rec && typeof rec === 'object' ? String(rec.updated_at || rec.updatedAt || '') : '';
/** Lire, calculer, écrire un fichier que d'autres écrivent aussi (le vol en cours : la Carte, Carburant, Pré-vol, Missions) sans écraser ce qu'ils ont écrit
 *  entre-temps : get, fn(cur) (cur : l'enregistrement lu, null s'il est absent ; fn rend le nouvel enregistrement, ou null pour ne rien écrire), puis put
 *  CONDITIONNEL (`expect` : la date de ce qui a été lu). Refusé (un autre a écrit entre-temps), elle relit et recalcule, `tries` fois au plus (trois) ;
 *  après le dernier refus elle le dit, jamais d'écriture forcée. Rend { ok: true, value } (value : l'enregistrement écrit, null si fn n'a rien voulu écrire)
 *  ou { ok: false, stale: true, tries }. Une couche de données qui ignore `expect` écrit comme avant (put ne rend alors pas { stale: true }). */
export async function rewrite(data, path, fn, {
  tries = 3,
  ...opts
} = {}) {
  for (let i = 0; i < tries; i++) {
    const cur = (await data.get(path)) ?? null,
      next = await fn(cur);
    if (next === null || next === undefined) return {
      ok: true,
      value: null
    };
    const r = await data.put(path, next, {
      ...opts,
      expect: stampOf(cur)
    });
    if (!r?.stale) return {
      ok: true,
      value: next
    };
  }
  return {
    ok: false,
    stale: true,
    tries
  };
}
/** Le seul écrivain de la route et du niveau : relit l'enregistrement (rewrite : data.get, puis data.put conditionnel, relu si un autre a écrit entre-temps),
 *  applique les changements (changesOf ou { route, removed, level }), pose by et updated_at ; rend l'enregistrement écrit. La Carte s'en sert pour ses
 *  gestes, Carburant pour sa sauvegarde. Refusé trois fois de suite (un autre écrit sans cesse), elle lève une erreur `stale: true` : l'appelant garde son
 *  édition, comme pour une écriture refusée par le stockage. */
export async function setRoute(data, path, ch, {
  by = ''
} = {}) {
  const r = await rewrite(data, path, cur => {
    const next = applyChanges(cur || {}, ch);
    next.schema = 1;
    if (by) next.by = by;
    next.updated_at = new Date().toISOString();
    return next;
  });
  if (!r.ok) throw Object.assign(new Error('the current flight changed under the write, three times'), {
    stale: true
  });
  return r.value;
}

// le vol dans le temps et la route et ses procédures : deux fichiers (§ 10.29 b), ré-exportés ici pendant la transition
export * from './flight_time.js';
export * from './flight_path.js';

/** SOG-0442 (l'ergonome, 4 déc. 2026) : à quel titre le vol suit sa mission. Liste fermée ; le champ ne sort jamais de la suite (ni plan
 *  de vol, ni export). */
export const MISSION_AS = Object.freeze(['mission', 'convoyage', 'ferry']);
/** `flight.missionAs` relu : une des valeurs de MISSION_AS ; absent ou hors liste (le vol est une entrée non fiable) : 'mission'. */
export const missionAsOf = f => MISSION_AS.includes(f?.missionAs) ? f.missionAs : 'mission';

/** SOG-0325 (contrat de l'ergonome, 13/11 à 23 h 00) : les données d'arrivée gardées par Carburant (`arr_info`), relues bornées — le vol
 *  est écrit par n'importe quel appareil, c'est une entrée non fiable. { icao, elev_ft, elev_src ('base' | null), qnh: [{ hpa, src
 *  ('atis' | 'metar'), net?, letter?, at }] (l'ATIS d'abord), atis: { net, letter, rwy, qnh, wind: { dir, kt } | null, at } | null,
 *  updated_at } ; null sans terrain lisible. hPa de 850 à 1090, vent de 0 à 360° et de 0 à 150 kt (dir null : calme), lettre A à Z,
 *  piste par son motif, heures ISO ; tout autre champ (un texte d'ATIS, un nom) est laissé. */
export function arrInfoOf(f) {
  const a = f?.arr_info;
  if (!a || typeof a !== 'object' || Array.isArray(a)) return null;
  const icao = String(a.icao ?? '').toUpperCase();
  if (!/^[A-Z0-9]{4}$/.test(icao)) return null;
  const iso = v => {
      const t = Date.parse(typeof v === 'string' ? v : '');
      return Number.isFinite(t) ? new Date(t).toISOString() : null;
    },
    hpa = v => v !== null && v !== '' && Number.isInteger(+v) && +v >= 850 && +v <= 1090 ? +v : null,
    net = v => v === 'ivao' || v === 'vatsim' ? v : null,
    letter = v => typeof v === 'string' && /^[A-Z]$/.test(v) ? v : '',
    rwy = v => typeof v === 'string' && /^(0[1-9]|[12]\d|3[0-6])[LRC]?$/.test(v) ? v : null,
    wind = w => w && typeof w === 'object' && w.kt !== null && Number.isFinite(+w.kt) && +w.kt >= 0 && +w.kt <= 150 && (w.dir === null || w
      .dir !== '' && Number.isFinite(+w.dir) && +w.dir >= 0 && +w.dir <= 360) ? {
      dir: w.dir === null ? null : Math.round(+w.dir),
      kt: Math.round(+w.kt)
    } : null,
    e = a.elev_ft !== null && a.elev_ft !== '' && Number.isFinite(+a.elev_ft) && +a.elev_ft > -1500 && +a.elev_ft < 30000 ? Math.round(+a
      .elev_ft) : null,
    qnh = (Array.isArray(a.qnh) ? a.qnh : []).slice(0, 4).map(q => q?.src === 'atis' && net(q.net) ? {
      hpa: hpa(q.hpa),
      src: 'atis',
      net: net(q.net),
      letter: letter(q.letter),
      at: iso(q.at)
    } : q?.src === 'metar' ? {
      hpa: hpa(q.hpa),
      src: 'metar',
      at: iso(q.at)
    } : null).filter(q => q && q.hpa !== null),
    t = a.atis && typeof a.atis === 'object' && !Array.isArray(a.atis) && net(a.atis.net) ? a.atis : null;
  return {
    icao,
    elev_ft: e,
    elev_src: e === null ? null : 'base',
    qnh,
    atis: t ? {
      net: net(t.net),
      letter: letter(t.letter),
      rwy: rwy(t.rwy),
      qnh: hpa(t.qnh),
      wind: wind(t.wind),
      at: iso(t.at)
    } : null,
    updated_at: iso(a.updated_at)
  };
}

/** Les terrains d'un vol : [route.dep, route.arr, route.altn], en majuscules, quatre lettres, sans doublon, dans cet ordre ; [] sans route. Une fonction pure : la reconnaissance
 *  « ce terrain existe » est celle d'aerodb (reference.need), jamais d'ici. */
export function flightIcaos(f) {
  const r = f && typeof f === 'object' && f.route && typeof f.route === 'object' ? f.route : {};
  return [...new Set([r.dep, r.arr, r.altn].map(x => typeof x === 'string' ? x.trim().toUpperCase() : '').filter(x => /^[A-Z]{4}$/.test(
    x)))];
}
