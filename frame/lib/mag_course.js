// V3 frame — le cap d'un tronçon, vrai et magnétique (SOG-0928, lot 1 ; frame/DECISIONS.md).
// Une seule règle pour la déclinaison d'un point et pour le cap magnétique d'un tronçon : Carte, Carburant et le plan de navigation la lisent ici, jamais une copie locale
// (celles de la Carte prenaient le terrain le plus proche). La déclinaison vient d'aerodb.magVar(lat, lon) (la grille de 1° de la zone, sans trou dans une zone construite
// avec elle) ; aerodb vient de l'appelant (ctx.aerodb), jamais d'une globale. Sans réponse d'aerodb (aucune zone, zone sans grille, erreur, valeur qui n'est pas un nombre) :
// null, et le cap magnétique est null aussi ; l'écran écrit le cap vrai seul. Jamais d'estimation, jamais le terrain le plus proche.
//
// API (asynchrone : aerodb.magVar l'est) :
//   magVarAt(lat, lon, aerodb) → degrés, Est positif, ou null.
//   legCourse(a, b, aerodb) → { trueDeg, magDeg, magVar, at } : le cap vrai constant de la loxodromie de a vers b ([0, 360[), la déclinaison lue au MILIEU du tronçon
//     (at : { lat, lon } de ce point, longitude dans [-180, 180[), le cap magnétique = vrai − déclinaison ([0, 360[). Tronçon de longueur nulle ou extrémité sans position :
//     tout est null.
//   routeCourses(points, aerodb) → [legCourse, …] : un par tronçon (points.length − 1), les lectures d'aerodb lancées ensemble.
//   magVarCache(aerodb) → { load(points), loadLegs(points), at(lat, lon), has(lat, lon), course(a, b), clear() } : pour les endroits qui dessinent de façon SYNCHRONE (la Carte :
//     roses des balises, caps d'une procédure). La valeur d'aerodb est constante par case de 1° (AeroDB, 13 déc. 2026 : la case qui contient le point, floor de la latitude
//     et de la longitude) : une question par case, jamais deux, la clé est floor(lat)|floor(lon), la longitude ramenée dans [-180, 180[. On charge avant de dessiner
//     (load : les points ; loadLegs : le milieu de chaque tronçon d'une route), puis at(lat, lon) → degrés ou null, et course(a, b) → ce que legCourse donne, sans attendre.
//     Une case lue sans réponse (aucune zone, zone sans grille, erreur) reste connue comme « sans réponse » (has) : on ne la redemande pas à chaque image ; clear() oublie tout
//     (une zone installée entre-temps). Sans aerodb : rien n'est connu, rien n'est demandé.
import {
  rhumbAt,
  rhumbCourse,
  rhumbNm,
  wrapLon
} from './geo.js';

const placed = p => p?.lat != null && p.lat !== '' && p?.lon != null && p.lon !== '' && Number.isFinite(+p.lat) && Number.isFinite(+p.lon),
  turn = d => (d % 360 + 360) % 360;

/** La déclinaison magnétique (degrés, Est positif) du point d'après aerodb.magVar ; null sans point valable, sans aerodb, sur une erreur ou une réponse hors d'un nombre
 *  de −90 à 90 (une réponse d'un service est une entrée non fiable). */
export async function magVarAt(lat, lon, aerodb) {
  if (!placed({
      lat,
      lon
    }) || Math.abs(+lat) > 90 || typeof aerodb?.magVar !== 'function') return null;
  let v;
  try {
    v = await aerodb.magVar(+lat, wrapLon(+lon));
  } catch {
    return null;
  }
  return typeof v === 'number' && Number.isFinite(v) && Math.abs(v) <= 90 ? v : null;
}

/** Le tronçon de a vers b sans la déclinaison : { trueDeg, at } (at : le milieu, longitude dans [-180, 180[), ou null (extrémité sans position, longueur nulle). */
function legGeometry(a, b) {
  if (!placed(a) || !placed(b) || !(rhumbNm(a, b) > 1e-6)) return null;
  const m = rhumbAt(a, b, 0.5);
  return {
    trueDeg: rhumbCourse(a, b),
    at: {
      lat: m.lat,
      lon: wrapLon(m.lon)
    }
  };
}
/** Le résultat d'un tronçon d'après sa géométrie et la déclinaison (null : inconnue). */
const courseOf = (g, mv) => g ? {
  trueDeg: g.trueDeg,
  magDeg: mv == null ? null : turn(g.trueDeg - mv),
  magVar: mv,
  at: g.at
} : {
  trueDeg: null,
  magDeg: null,
  magVar: null,
  at: null
};

/** Le cap vrai et le cap magnétique du tronçon de a vers b (loxodromie : un cap constant) ; voir l'en-tête. */
export async function legCourse(a, b, aerodb) {
  const g = legGeometry(a, b);
  return courseOf(g, g ? await magVarAt(g.at.lat, g.at.lon, aerodb) : null);
}

/** Les caps de tous les tronçons d'une route (points : [{ lat, lon }]) : un résultat par tronçon, dans l'ordre. */
export function routeCourses(points, aerodb) {
  const pts = points || [];
  return Promise.all(pts.slice(1).map((p, i) => legCourse(pts[i], p, aerodb)));
}

/** La case de 1° du point : la clé du cache (floor de la latitude et de la longitude ramenée dans [-180, 180[). */
const cellKey = (lat, lon) => `${Math.floor(+lat)}|${Math.floor(wrapLon(+lon))}`,
  inRange = p => placed(p) && Math.abs(+p.lat) <= 90;

/** Le cache de la déclinaison par case de 1° ; voir l'en-tête. */
export function magVarCache(aerodb) {
  const cells = new Map(), // case → degrés, ou null : lue sans réponse
    pending = new Map(); // case → la lecture en cours (deux chargements de la même case la partagent)
  let gen = 0;
  const readCell = p => {
    const k = cellKey(p.lat, p.lon);
    if (cells.has(k)) return null;
    if (pending.has(k)) return pending.get(k);
    const mine = gen,
      job = magVarAt(+p.lat, +p.lon, aerodb).then(v => {
        if (mine === gen) cells.set(k, v);
        pending.delete(k);
      });
    pending.set(k, job);
    return job;
  };
  const cache = {
    /** Lit les cases des points ({ lat, lon }) qui ne le sont pas encore ; un point sans position est écarté. Ne lève jamais. */
    async load(points) {
      if (typeof aerodb?.magVar !== 'function') return;
      await Promise.all((points || []).filter(inRange).map(readCell));
    },
    /** Lit la case du milieu de chaque tronçon de la route (celle où legCourse et course() demandent la déclinaison). */
    loadLegs(points) {
      const pts = points || [];
      return cache.load(pts.slice(1).map((p, i) => legGeometry(pts[i], p)?.at).filter(Boolean));
    },
    /** La déclinaison (degrés, Est positif) de la case du point : null si elle n'est pas lue ou n'a pas de réponse. */
    at: (lat, lon) => inRange({
      lat,
      lon
    }) ? cells.get(cellKey(lat, lon)) ?? null : null,
    /** La case du point est-elle lue (avec ou sans réponse) ? */
    has: (lat, lon) => inRange({
      lat,
      lon
    }) && cells.has(cellKey(lat, lon)),
    /** Ce que legCourse donne, sans attendre : la déclinaison de la case du milieu (null tant qu'elle n'est pas chargée). */
    course(a, b) {
      const g = legGeometry(a, b);
      return courseOf(g, g ? cache.at(g.at.lat, g.at.lon) : null);
    },
    /** Oublie toutes les cases (une zone installée entre-temps) ; une lecture en cours ne revient pas dans le cache. */
    clear() {
      gen++;
      cells.clear();
      pending.clear();
    }
  };
  return cache;
}
