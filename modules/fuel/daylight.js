// V3 fuel — le jour et la nuit du vol (SPEC § 9.10) : le lever et le coucher du soleil, l'aube et la nuit (crépuscule civil) à un terrain, et
// la part du vol volée de nuit. Calcul pur (ni page, ni stockage, ni réseau, ni source) : la position du soleil se calcule de la date, de la
// latitude et de la longitude. Le brief (brief.js) le lit ; rien d'autre ne l'écrit.
//
// Les deux seuils, ceux de l'aviation :
//   - lever et coucher : le bord supérieur du soleil à l'horizon, réfraction comprise — le centre à −0,833° ;
//   - nuit aéronautique : entre la fin du crépuscule civil du soir et le début de celui du matin — le centre du soleil sous −6°.
// La précision du calcul (formules courtes de l'almanach : ~0,01° sur la position du soleil) donne l'heure à la minute près aux latitudes
// habitées ; près des cercles polaires, quand le soleil rase le seuil, une minute d'écart devient possible. Le relief et l'altitude de vol ne
// comptent pas : les heures sont celles du sol, à l'horizon de la mer (un avion en croisière voit le soleil plus longtemps ; la règle, elle,
// se lit au sol).
//
// API (toutes les heures en secondes UTC, comme wx_hours.js) :
//   sunElevation(lat, lon, t) → la hauteur du centre du soleil en degrés (négative sous l'horizon).
//   solarNoon(lon, t) → le midi solaire le plus proche de t à cette longitude.
//   sunDay(lat, lon, t) → la journée solaire qui contient t (de midi − 12 h à midi + 12 h) :
//     { noon, dawn, rise, set, dusk, sun ('day' | 'night' | null), light ('day' | 'night' | null) }
//     dawn / dusk : le début et la fin du jour aéronautique (−6°) ; rise / set : lever et coucher (−0,833°) ; une heure absente est null et
//     sun (pour le lever et le coucher) ou light (pour l'aube et la nuit) dit pourquoi : 'day' le soleil ne passe pas sous le seuil ce
//     jour-là, 'night' il ne passe pas au-dessus. null sans coordonnées ou sans heure.
//   isNight(lat, lon, t) → true quand le centre du soleil est sous −6°.
//   flightLight(points, t0, t1) → le jour et la nuit du vol entre le décollage t0 et l'atterrissage t1, sur le chemin points ({ lat, lon }) :
//     { depNight, arrNight, nightMin, totalMin, changes: [{ t, to: 'night' | 'day' }] } ; null sans deux points placés ou sans heures.
//     La position à une heure est prise à la même FRACTION de la distance que du temps (vitesse sol constante) : le brief n'a que les heures
//     des deux bouts ; l'écart sur l'heure du changement reste sous la minute tant que le vol ne longe pas la limite du jour.
import {
  rhumbNm
} from '../../frame/lib/geo.js';

const RAD = Math.PI / 180,
  DAY = 86400,
  SUN_DEG = -0.833, // le bord supérieur à l'horizon, réfraction moyenne comprise
  CIVIL_DEG = -6, // la fin du crépuscule civil : la nuit aéronautique
  num = v => typeof v === 'number' && Number.isFinite(v),
  wrap180 = d => ((d + 180) % 360 + 360) % 360 - 180;

/** L'ascension droite et la déclinaison du soleil (degrés) et le temps sidéral de Greenwich (degrés) à l'heure t (s UTC). */
function sunAt(t) {
  const n = t / DAY + 2440587.5 - 2451545.0, // jours depuis J2000.0
    L = 280.460 + 0.9856474 * n, // la longitude moyenne
    g = (357.528 + 0.9856003 * n) * RAD, // l'anomalie moyenne
    lam = (L + 1.915 * Math.sin(g) + 0.020 * Math.sin(2 * g)) * RAD, // la longitude écliptique
    eps = (23.439 - 0.0000004 * n) * RAD; // l'obliquité
  return {
    ra: Math.atan2(Math.cos(eps) * Math.sin(lam), Math.cos(lam)) / RAD,
    dec: Math.asin(Math.sin(eps) * Math.sin(lam)) / RAD,
    gmst: (18.697374558 + 24.06570982441908 * n) * 15
  };
}

/** L'angle horaire du soleil à cette longitude (degrés, de −180 à 180 ; 0 : le soleil au méridien). */
function hourAngle(lon, t) {
  const s = sunAt(t);
  return wrap180(s.gmst + lon - s.ra);
}

/** La hauteur du centre du soleil (degrés). */
export function sunElevation(lat, lon, t) {
  if (!num(lat) || !num(lon) || !num(t)) return null;
  const s = sunAt(t),
    H = wrap180(s.gmst + lon - s.ra) * RAD,
    f = lat * RAD,
    d = s.dec * RAD;
  return Math.asin(Math.sin(f) * Math.sin(d) + Math.cos(f) * Math.cos(d) * Math.cos(H)) / RAD;
}

/** Le midi solaire le plus proche de t à cette longitude (le soleil au méridien). */
export function solarNoon(lon, t) {
  if (!num(lon) || !num(t)) return null;
  let n = t;
  for (let k = 0; k < 3; k++) n -= hourAngle(lon, n) / 360 * DAY; // l'angle horaire tourne de 360° par jour : trois pas suffisent
  return n;
}

/** L'heure où le soleil passe le seuil entre a et b (la hauteur y change de côté une seule fois), à la seconde. */
function crossing(lat, lon, a, b, deg) {
  const up = sunElevation(lat, lon, b) > deg; // le sens : le soleil monte de a vers b
  let lo = a,
    hi = b;
  while (hi - lo > 1) {
    const mid = (lo + hi) / 2;
    if ((sunElevation(lat, lon, mid) > deg) === up) hi = mid;
    else lo = mid;
  }
  return Math.round(hi);
}

/** Le matin et le soir d'un seuil sur la journée solaire de midi : { am, pm, why } (why : 'day' jamais dessous, 'night' jamais dessus). */
function pair(lat, lon, noon, deg) {
  const top = sunElevation(lat, lon, noon) > deg,
    m0 = noon - DAY / 2,
    m1 = noon + DAY / 2;
  if (!top) return {
    am: null,
    pm: null,
    why: 'night'
  };
  const am = sunElevation(lat, lon, m0) > deg ? null : crossing(lat, lon, m0, noon, deg),
    pm = sunElevation(lat, lon, m1) > deg ? null : crossing(lat, lon, noon, m1, deg);
  return {
    am,
    pm,
    why: am == null && pm == null ? 'day' : null
  };
}

/** La journée solaire qui contient t à ce lieu (voir l'en-tête). */
export function sunDay(lat, lon, t) {
  if (!num(lat) || !num(lon) || !num(t) || Math.abs(lat) > 90) return null;
  const noon = solarNoon(lon, t),
    s = pair(lat, lon, noon, SUN_DEG),
    c = pair(lat, lon, noon, CIVIL_DEG);
  return {
    noon: Math.round(noon),
    dawn: c.am,
    rise: s.am,
    set: s.pm,
    dusk: c.pm,
    sun: s.why,
    light: c.why
  };
}

/** La nuit aéronautique à ce lieu et à cette heure : le centre du soleil sous −6°. */
export function isNight(lat, lon, t) {
  const e = sunElevation(lat, lon, t);
  return e == null ? null : e < CIVIL_DEG;
}

/** Le jour et la nuit du vol (voir l'en-tête). */
export function flightLight(points, t0, t1) {
  const pts = (points || []).filter(p => num(+p?.lat) && num(+p?.lon)).map(p => ({
    lat: +p.lat,
    lon: +p.lon
  }));
  if (pts.length < 2 || !num(t0) || !num(t1) || t1 <= t0) return null;
  const cum = [0];
  for (let k = 1; k < pts.length; k++) cum.push(cum[k - 1] + rhumbNm(pts[k - 1], pts[k]));
  const total = cum[cum.length - 1],
    at = t => { // la position à l'heure t : la même fraction de la distance que du temps
      const d = total * (t - t0) / (t1 - t0);
      let k = 1;
      while (k < pts.length - 1 && cum[k] < d) k++;
      const span = cum[k] - cum[k - 1],
        f = span > 0 ? Math.min(1, Math.max(0, (d - cum[k - 1]) / span)) : 0,
        a = pts[k - 1],
        b = pts[k];
      return {
        lat: a.lat + (b.lat - a.lat) * f,
        lon: a.lon + wrap180(b.lon - a.lon) * f // le plus court en longitude : un tronçon qui passe l'antiméridien ne fait pas le tour
      };
    },
    night = t => {
      const p = at(t);
      return sunElevation(p.lat, p.lon, t) < CIVIL_DEG;
    },
    changes = [];
  let was = night(t0),
    nightS = 0,
    last = t0;
  const depNight = was;
  for (let t = Math.min(t0 + 60, t1);; t = Math.min(t + 60, t1)) { // pas d'une minute, puis l'heure du changement à la seconde
    const is = night(t);
    if (is !== was) {
      let lo = t - Math.min(60, t - last),
        hi = t;
      while (hi - lo > 1) {
        const mid = (lo + hi) / 2;
        if (night(mid) === is) hi = mid;
        else lo = mid;
      }
      const tc = Math.round(hi);
      if (was) nightS += tc - last;
      changes.push({
        t: tc,
        to: is ? 'night' : 'day'
      });
      last = tc;
      was = is;
    }
    if (t >= t1) break;
  }
  if (was) nightS += t1 - last;
  return {
    depNight,
    arrNight: was,
    nightMin: Math.round(nightS / 60),
    totalMin: Math.round((t1 - t0) / 60),
    changes
  };
}
