// V3 fuel — vents et températures en altitude en calcul pur (modules/fuel/SPEC.md § 11) : prévision par niveaux de
// pression lue par la couche météo du cadre (ctx.weather.aloft, frame/lib/weather_store.js) aux points de la route ; vent et température
// au niveau planifié (un niveau de vol est une pression : interpolation en logarithme de la pression), vent moyen le
// long de la route pondéré par la longueur des tronçons, et profil de l'atmosphère au départ (température par
// niveau, inversions, altitude-densité). Ni page, ni stockage, ni réseau : module.js appelle et garde.

import {
  gcNm,
  wrapLon,
  unwrapLons,
  rhumbAt
} from '../../frame/lib/geo.js'; // gcNm : la distance orthodromique, une seule fonction du cadre (SOG-0468 (2))
import {
  isaAt,
  isaDeviation
} from '../../frame/lib/vertical_path.js'; // SOG-0928 : l'atmosphère type du cadre, la seule (tropopause comprise)
import {
  paFt,
  hPaOf
} from '../../frame/lib/weather_store.js';

/** Niveaux de pression demandés (hPa), du sol vers le haut. */
export const LEVELS = [1000, 975, 950, 925, 900, 850, 800, 700, 600, 500, 400, 300, 250, 200];

// Altitude pression (ft) d'une pression (hPa) et pression d'une altitude pression, atmosphère type : la paire du cadre, la seule, en deux couches
// (1 janv. 2027 : la copie d'ici était la formule de la troposphère seule — au-dessus de la tropopause, 36 089 ft / 226,3 hPa, elle plaçait 200 hPa à
// 38 631 ft au lieu de 38 662). Réexportée : atmo.js et les bancs la prennent ici.
export {
  paFt,
  hPaOf
};
/** La courbe de l'atmosphère type à dessiner, du sol à top (ft) : [[°C, ft], …], la température de isaAt du cadre (SOG-0928 : la copie isaC,
 *  une droite sans tropopause, est retirée), un nœud tous les 500 ft et à top, pour que le coude de la tropopause (36 089 ft) se dessine. */
export function isaCurve(top) {
  const out = [];
  for (let ft = 0; ft < top; ft += 500) out.push([isaAt(ft).tK - 273.15, ft]);
  out.push([isaAt(top).tK - 273.15, top]);
  return out;
}

/** Vent et température d'un profil à une altitude pression ft : interpolation en ln(p) entre les deux niveaux qui
 *  l'encadrent, le vent en vecteur ; au-delà des niveaux, le plus proche. { dirDeg, kt, tC, isaDev } ou null. */
export function atLevel(profile, ft) {
  const L = profile?.levels || [];
  if (!L.length) return null;
  const p = Math.log(hPaOf(Math.max(0, ft)));
  let a = L[0],
    b = L[0];
  if (p >= Math.log(L[0].hPa)) a = b = L[0];
  else if (p <= Math.log(L.at(-1).hPa)) a = b = L.at(-1);
  else
    for (let i = 1; i < L.length; i++)
      if (p >= Math.log(L[i].hPa)) {
        a = L[i - 1];
        b = L[i];
        break;
      }
  const k = a === b ? 0 : (Math.log(a.hPa) - p) / (Math.log(a.hPa) - Math.log(b.hPa)),
    vec = x => {
      const r = x.dir * Math.PI / 180;
      return [x.kt * Math.sin(r), x.kt * Math.cos(r)];
    },
    va = vec(a),
    vb = vec(b),
    x = va[0] + (vb[0] - va[0]) * k,
    y = va[1] + (vb[1] - va[1]) * k,
    tC = a.tC + (b.tC - a.tC) * k;
  return {
    dirDeg: Math.round((Math.atan2(x, y) * 180 / Math.PI + 360) % 360),
    kt: Math.round(Math.hypot(x, y)),
    tC: Math.round(tC * 10) / 10,
    isaDev: Math.round(isaDeviation(ft, tC))
  };
}

/** Lieux de lecture le long de la route : chaque point, plus des points intermédiaires tous les stepNm environ ;
 *  au plus max lieux (le pas grandit). [{ lat, lon, nm (depuis le départ), point (indice du point de route ou -1) }].
 *  Les longitudes sont interpolées sur la route déroulée (frame/lib/geo.js : une route qui passe la ligne de changement de
 *  date, 177° puis −165°, va de 177° à 195° : sans cela, les lieux intermédiaires feraient le tour du monde) ; les lieux
 *  rendus sont enroulés dans [-180, 180[ (une longitude déjà dans cet intervalle est rendue telle quelle).
 *  Les lieux intermédiaires sont sur la LOXODROMIE du tronçon (rhumbAt de frame/lib/geo.js, SOG-0243) : un direct se vole au compas, c'est la droite de la carte Mercator ;
 *  la droite en degrés lat/lon (l'interpolation d'avant) s'en écartait de dizaines de milles sur un tronçon transatlantique. nm reste la distance orthodromique des tronçons
 *  (celle du devis : l'utilisateur n'a pas encore décidé de la changer). */
export function samples(points, stepNm = 50, max = 24) {
  const raw = (points || []).filter(p => Number.isFinite(+p?.lat) && Number.isFinite(+p?.lon)),
    pts = unwrapLons(raw);
  if (!pts.length) return [];
  const wrap = lon => lon >= -180 && lon < 180 ? lon : wrapLon(lon),
    total = pts.slice(1).reduce((s, p, i) => s + gcNm(pts[i], p), 0);
  let step = Math.max(stepNm, total / Math.max(1, max - pts.length));
  const out = [];
  let cum = 0;
  pts.forEach((p, i) => {
    if (i) {
      const a = pts[i - 1],
        len = gcNm(a, p),
        n = Math.floor(len / step);
      for (let k = 1; k <= n; k++) {
        const f = k / (n + 1),
          g = rhumbAt(a, p, f);
        out.push({
          lat: g.lat,
          lon: wrap(g.lon),
          nm: cum + len * f,
          point: -1
        });
      }
      cum += len;
    }
    out.push({
      lat: +p.lat,
      lon: wrap(+raw[i].lon), // le point tel qu'il est écrit (sans le bruit d'un aller-retour par la route déroulée)
      nm: cum,
      point: i
    });
  });
  return out;
}

/** Niveau en vigueur à une distance du départ (ft) : niveau du plan, puis ceux des points (alt_ft) à partir d'eux. */
export function levelAt(points, nmOf, planFt, nm) {
  let ft = planFt;
  (points || []).forEach((p, i) => {
    if (i > 0 && i < points.length - 1 && p.alt_ft > 0 && nmOf[i] <= nm + 1e-6) ft = p.alt_ft;
  });
  return ft;
}

/** Vent moyen le long de la route : vents [{ dirDeg, kt }] aux lieux, distances des lieux (NM) ; chaque tronçon prend
 *  la moyenne vectorielle de ses deux bouts, pondérée par sa longueur. { dirDeg, speedKt } ou null. */
export function meanWind(winds, nms) {
  const vec = w => {
    const r = w.dirDeg * Math.PI / 180;
    return [w.kt * Math.sin(r), w.kt * Math.cos(r)];
  };
  let x = 0,
    y = 0,
    total = 0;
  for (let i = 1; i < winds.length; i++) {
    if (!winds[i] || !winds[i - 1]) continue;
    const len = Math.max(0, nms[i] - nms[i - 1]) || 0;
    if (!len) continue;
    const a = vec(winds[i - 1]),
      b = vec(winds[i]);
    x += (a[0] + b[0]) / 2 * len;
    y += (a[1] + b[1]) / 2 * len;
    total += len;
  }
  if (!total) return null;
  return {
    dirDeg: Math.round((Math.atan2(x / total, y / total) * 180 / Math.PI + 360) % 360),
    speedKt: Math.round(Math.hypot(x / total, y / total))
  };
}

/** Le vent de chaque tronçon : moyenne vectorielle des vents prévus à ses deux bouts (prévision en altitude, points[].wind), sinon null
 *  (le tronçon prend le vent du vol). `flight` : si son vent est saisi (windSource vide, vitesse et direction remplies), la prévision des points est laissée de côté. Lu par le devis et par le plan (SOG-0281), et par le plan de navigation (SOG-0928) ; venu de module.js (I65). */
export function legWindsOf(pts, flight = null) {
  const typed = flight && !flight.windSource ? flight.wind : null; // le vent saisi : le devis dit « vent saisi » (windSource vide)
  // le vent saisi par le pilote (direction et vitesse remplies, sans météo réelle) gagne sur la prévision des points : tous les tronçons le prennent
  if (typed && Number.isFinite(+typed.speedKt) && Number.isFinite(+typed.dirDeg)) return pts.slice(1).map(() => null);
  const vec = w => [w.kt * Math.sin(w.dirDeg * Math.PI / 180), w.kt * Math.cos(w.dirDeg * Math.PI / 180)],
    ok = w => w && Number.isFinite(+w.kt) && Number.isFinite(+w.dirDeg);
  return pts.slice(1).map((p, i) => {
    const a = pts[i].wind,
      b = p.wind;
    if (!ok(a) || !ok(b)) return null;
    const x = (vec(a)[0] + vec(b)[0]) / 2,
      y = (vec(a)[1] + vec(b)[1]) / 2;
    return {
      dirDeg: (Math.atan2(x, y) * 180 / Math.PI + 360) % 360,
      kt: Math.hypot(x, y)
    };
  });
}

/** Couches d'inversion d'un profil : tronçons entre deux niveaux où la température monte avec l'altitude.
 *  [{ fromFt, toFt, dT }]. */
export function inversions(profile) {
  const L = profile?.levels || [],
    out = [];
  for (let i = 1; i < L.length; i++)
    if (L[i].tC > L[i - 1].tC) out.push({
      fromFt: Math.round(L[i - 1].ft),
      toFt: Math.round(L[i].ft),
      dT: Math.round((L[i].tC - L[i - 1].tC) * 10) / 10
    });
  return out;
}

/** Le plus haut niveau de la prévision (ft, atmosphère type) : celui du dernier des niveaux demandés. Au-dessus, atLevel rend SA valeur. */
export const topFt = () => paFt(LEVELS.at(-1));
/** Le niveau où la prévision est VRAIMENT lue pour un niveau de vol (ft) : ce niveau, borné au plus haut niveau de la prévision. Une phrase
 *  qui nomme le niveau d'une valeur lue (« ISA 0 au FL387 d'après la prévision… », « vent : prévision ARPEGE FL387 ») nomme celui-ci. */
export const readFt = ft => Math.min(+ft || 0, topFt());
/** « Vent et température lus au FL387, le plus haut niveau de la prévision. » (l'ergonome, 31 déc. 2026 : une valeur d'un autre niveau ne se
 *  donne pas sans le dire). */
export const TOP_TX = ['Vent et température lus au {l}, le plus haut niveau de la prévision.',
  'Wind and temperature read at {l}, the highest level of the forecast.',
  'Wind und Temperatur von {l}, der höchsten Fläche der Vorhersage.',
  'Viento y temperatura leídos a {l}, el nivel más alto de la previsión.'
];
/** Le plus haut niveau auquel le devis lit le vent pendant le vol (ft) : le niveau prévu et les paliers des points de la route — les mêmes
 *  points que levelAt (ni le départ ni l'arrivée). */
export const highestFt = (points, planFt) => Math.max(+planFt || 0, ...(points || []).slice(1, -1).map(p => +p?.alt_ft > 0 ? +p.alt_ft :
  0));
/** La phrase du plus haut niveau lu, pour le vol `f` : seulement quand son vent vient de la prévision en altitude (f.windSource) et que le plus
 *  haut niveau où le devis lit ce vent (niveau prévu, paliers) dépasse le plus haut niveau de la prévision, comparés comme l'écran les écrit (à
 *  la centaine de pieds) ; '' sinon. `flTxt` : l'écriture d'un niveau ; `lead` : ce qui la sépare de la ligne qu'elle suit (une espace ; ''
 *  pour une ligne à elle). Le niveau vient des niveaux demandés, jamais en dur. */
export function topSaid(f, tt, flTxt, lead = ' ') {
  const top = topFt();
  if (f?.windSource?.kind !== 'aloft' || !(Math.round(highestFt(f.route?.points, f.level?.ft) / 100) > Math.round(top / 100))) return '';
  return lead + tt(TOP_TX, {
    l: flTxt(top)
  });
}

/** Source du vent d'un vol en court (extrait de module.js, I65) : `by` les phrases (weather, aloft, typed), `tt` la traduction, `flTxt` l'écriture d'un niveau,
 *  `[down, pending]` les mots « prévision indisponible » et « en cours » ; vide sans vent. */
export function windSourceText(f, by, tt, flTxt, [down, pending]) {
  const src = f.windSource;
  if (src?.kind === 'weather') return tt(by.weather, {
    l: (src.ids || []).map(x => {
      const m = /^(\S+) \((\w+)\)$/.exec(x);
      return m ? `${m[2]} ${m[1]}` : x;
    }).join(', ')
  }) + (src.aloftFailed ? ` · ${tt(down)}` : '');
  if (src?.kind === 'aloft') return tt(by.aloft, {
    m: src.short || src.model || '',
    l: flTxt(readFt(src.levelFt)) // le niveau réellement lu, jamais un niveau que la prévision n'atteint pas
  }) + (src.pending ? ` · ${tt(pending)}` : '');
  return Number.isFinite(+f.wind?.speedKt) ? tt(by.typed) : '';
}
