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

/** Le cap vrai et le cap magnétique du tronçon de a vers b (loxodromie : un cap constant) ; voir l'en-tête. */
export async function legCourse(a, b, aerodb) {
  const empty = {
    trueDeg: null,
    magDeg: null,
    magVar: null,
    at: null
  };
  if (!placed(a) || !placed(b) || !(rhumbNm(a, b) > 1e-6)) return empty;
  const trueDeg = rhumbCourse(a, b),
    m = rhumbAt(a, b, 0.5),
    at = {
      lat: m.lat,
      lon: wrapLon(m.lon)
    },
    mv = await magVarAt(at.lat, at.lon, aerodb);
  return {
    trueDeg,
    magDeg: mv == null ? null : turn(trueDeg - mv),
    magVar: mv,
    at
  };
}

/** Les caps de tous les tronçons d'une route (points : [{ lat, lon }]) : un résultat par tronçon, dans l'ordre. */
export function routeCourses(points, aerodb) {
  const pts = points || [];
  return Promise.all(pts.slice(1).map((p, i) => legCourse(pts[i], p, aerodb)));
}
