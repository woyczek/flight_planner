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
  hPaOf,
  BASE_LEVELS
} from '../../frame/lib/weather_store.js';

// Les niveaux de pression (hPa) que TOUT vol demande, du sol à 200 hPa : la liste de base du cadre (1 janv. 2027 : la copie d'ici est retirée), réexportée sous le
// nom que lisent Atmosphère (atmo.js, demo.js) et les bancs — sa coupe demande ce qu'elle demandait, rien de plus. 150 et 100 hPa ne sont pas ici : la couche
// météo les ajoute d'elle-même pour un vol qui monte au-dessus de 200 hPa (levelsFor du cadre, sur le topFt d'askOpts), et ce qui est REÇU se lit dans les profils.
export {
  BASE_LEVELS as LEVELS
};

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

/** Le plus haut niveau que la prévision donne À TOUT VOL (ft, atmosphère type) : le dernier des niveaux toujours demandés (200 hPa). */
export const baseTopFt = () => paFt(BASE_LEVELS.at(-1));
/** Le plus haut niveau REÇU pour une route (ft) : à chaque lieu, le plus haut niveau qui porte des valeurs (profilesAt du cadre écarte les niveaux vides) ; le plus
 *  bas de ces sommets le long de la route — un lieu qui n'a pas reçu 150 hPa borne tout le vol, rien n'est prolongé. null sans profil lu. */
export function receivedTopFt(profiles) {
  const tops = (profiles || []).map(p => Math.min(...(p?.levels || []).map(l => +l.hPa).filter(h => h > 0))).filter(Number.isFinite);
  return tops.length ? paFt(Math.max(...tops)) : null;
}
/** La source du vent se relit d'un vol gardé, entrée non fiable (Features, 1 janv. 2027) : son sommet n'est pris que nombre, positif, au plus celui-ci (ft). */
const TOP_MAX_FT = 60000;
/** Le plus haut niveau de la prévision d'un vol (ft) : celui REÇU, gardé dans la source de son vent (src.topFt, sourceOf) ; sans lui (un vol gardé avant le
 *  1 janv. 2027, un banc), le dernier des niveaux toujours demandés. Au-dessus, atLevel rend la valeur de ce niveau. */
export const topFt = src => typeof src?.topFt === 'number' && src.topFt > 0 && src.topFt <= TOP_MAX_FT ? src.topFt : baseTopFt();
/** Le niveau où la prévision est VRAIMENT lue pour un niveau de vol (ft) : ce niveau, borné au plus haut niveau de la prévision du vol (`src` : la source de
 *  son vent). Une phrase qui nomme le niveau d'une valeur lue (« ISA 0 au FL387 d'après la prévision… », « vent : prévision ARPEGE FL387 ») nomme celui-ci. */
export const readFt = (ft, src) => Math.min(+ft || 0, topFt(src));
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
/** « Au-dessus du FL387 : vent lu au FL387. » (l'ergonome, 1 janv. 2027 : la courbe de décision compare jusqu'au plafond de l'aéronef, et ses points au-dessus du
 *  plus haut niveau reçu gardent le vent de ce niveau — « Auto » choisit alors sur un vent prolongé, et personne ne le savait). */
export const SERIES_TX = ['Au-dessus du {l} : vent lu au {l}.', 'Above {l}: wind read at {l}.', 'Oberhalb von {l}: Wind von {l}.',
  'Por encima de {l}: viento leído a {l}.'
];
/** La phrase sous la courbe de décision `D` (levels.js : D.all, ses niveaux) du vol `f` : seulement quand le vent vient de la prévision en altitude et que la courbe
 *  montre un niveau au-dessus du plus haut niveau reçu, comparés à la centaine de pieds comme l'écran les écrit ; '' sinon (elle disparaît dès que les niveaux
 *  hauts sont reçus). */
export function seriesSaid(D, f, tt, flTxt) {
  return seriesExt(D, f) ? tt(SERIES_TX, {
    l: flTxt(topFt(f?.windSource))
  }) : '';
}
/** SOG-1048 (a) (l'ergonome, 2 janv. 2027 : « une règle voulue doit se dire ») : « Auto » garde le niveau le plus bas à 2 % près du moins gourmand (autoLevel de
 *  levels.js, SOG-0056 : moins de montée), et la courbe dit « Moins de carburant » sur un autre niveau — le champ du niveau est à l'étape 1, la courbe à
 *  l'étape 4 : la raison se dit sous la légende de la courbe. */
export const AUTO_KEEPS_TX = ['Auto garde {p} : {b} brûle {d} de moins, soit moins de 2 %.',
  'Auto keeps {p}: {b} burns {d} less, under 2%.',
  'Auto behält {p}: {b} verbraucht {d} weniger, unter 2 %.', 'Auto mantiene {p}: {b} consume {d} menos, menos del 2 %.'
];
/** « Auto garde FL350 : FL380 est hors de la règle semi-circulaire sur cette route. » (l'ergonome, 2 janv. 2027, sur une remarque de Features : la légende prend le
 *  meilleur de TOUS les niveaux, « Auto » seulement ceux de la parité de la route — une fois sur deux le meilleur est de l'autre parité, et c'est alors CETTE
 *  raison qui l'écarte, pas les 2 %). */
export const AUTO_PARITY_TX = ['Auto garde {p} : {b} est hors de la règle semi-circulaire sur cette route.',
  'Auto keeps {p}: {b} is outside the semicircular rule on this route.',
  'Auto behält {p}: {b} liegt auf dieser Route außerhalb der Halbkreisregel.',
  'Auto mantiene {p}: {b} queda fuera de la regla semicircular en esta ruta.'
];
/** La phrase d'« Auto » sous la courbe `D` (D.plan, le niveau du plan ; D.best, celui de « Moins de carburant » ; carburant dans l'unité de la fiche) du vol
 *  `f`, ou '' : seulement quand « Auto » est coché et que les deux niveaux diffèrent. « Hors de la règle semi-circulaire » est un FAIT : l'écran ne le dit que
 *  s'il le sait (le relais, 2 janv. 2027 ; SOG-0529, SOG-0908 : seul le moteur de route juge la parité — route magnétique, tableau de l'État ; semiTrue de
 *  levels.js rend `near` pour tout niveau au-dessus du FL195 : « l'écran ne sait pas »).
 *   - le moteur de route a jugé le niveau de « Moins de carburant » (h.judged : la réponse de la recherche d'« Auto », S.autoLv de module.js — finie, ok, avec
 *     ce niveau) : `semicircular: 'warning'` → AUTO_PARITY_TX, quel que soit l'écart, plus haut ou plus bas ; sinon la phrase des 2 % ci-dessous ;
 *   - ce niveau n'est pas dans la réponse, mais le moteur a DÉCIDÉ la parité de sa tranche avant de chercher (Features, 2 janv. 2027 : depuis SOG-0908 b la
 *     recherche ne prend que la famille du moteur, l'autre n'est donc presque jamais dans la réponse) : h.judged.par, clé « niveau ≥ FL195 », valeur
 *     { ok, parity: 'odd' | 'even' | 'undecided', trackMag } — les champs que lit autoJudge pour « parité lue sur la route magnétique ». Décidée, et un millier
 *     rond : hors règle quand oddSeries du moteur ne vaut pas cette parité → AUTO_PARITY_TX ; dans la règle → la phrase des 2 %. La série et la coupe du
 *     FL195 sont PASSÉES (h.oddSeries de route_engine.js, h.upperFt de current_flight.js) : ce fichier, que lisent aussi Atmosphère et la Carte, ne les
 *     importe pas (leurs listes hors ligne, I26) ; sans elles, pas de verdict ;
 *   - le moteur ne l'a pas jugé (pas de lanceur, recherche en cours sans parité rendue, parité « undecided », niveau non cherché) : la parité est celle qu'« Auto » applique alors lui-même, semiTrue
 *     sur le cap vrai (la seule fonction de l'écran ; h.semi, window.FuelLevels.semiTrue par défaut). Si le niveau du plan ou celui de « Moins de carburant »
 *     n'en est pas, RIEN n'est écrit : ni un fait que l'écran ne sait pas, ni les 2 %, qui ne seraient pas la raison ; sinon la phrase des 2 % ;
 *   - la phrase des 2 % (AUTO_KEEPS_TX) : seulement si ce niveau est PLUS HAUT que le plan et brûle moins, de 2 % au plus (la borne d'autoLevel, sur les
 *     valeurs non arrondies) ; un écart plus grand vient d'ailleurs (relief, plafond, moteur de route). Son chiffre est celui de la LÉGENDE : la différence
 *     des deux quantités telles qu'elle les écrit (h.fuelTxt : arrondies, dans l'unité du vol) ; une différence nulle à l'affichage ne dit rien. */
export function autoKeepsSaid(D, f, h) {
  const p = D?.plan,
    b = D?.best;
  if (!f?.level?.auto || !(p?.h > 0) || !(b?.h > 0) || b.h === p.h) return '';
  const L = h.judged,
    x = L && !L.busy && L.res?.ok && Array.isArray(L.res.levels) ? L.res.levels.find(v => v && v.fl === Math.round(b.h / 100)) : null;
  const band = !x && b.h % 1000 === 0 && typeof h.oddSeries === 'function' && h.upperFt > 0 && typeof L?.par?.get === 'function' ? L.par
    .get(b.h >= h.upperFt) : null,
    decided = !!band && band.ok === true && (band.parity === 'odd' || band.parity === 'even');
  if (x?.semicircular === 'warning' || decided && h.oddSeries(Math.round(b.h / 100)) !== (band.parity === 'odd')) return h.tt(
    AUTO_PARITY_TX, {
      p: h.flTxt(p.h),
      b: h.flTxt(b.h)
    });
  if (!x && !decided) {
    const semi = h.semi || globalThis.FuelLevels?.semiTrue,
      ok = v => !!semi && v % 1000 === 0 && !!semi(v, +f.route?.trackDeg || 0).ok;
    if (!ok(p.h) || !ok(b.h)) return '';
  }
  if (!(b.h > p.h) || !(b.fuel < p.fuel) || !(p.fuel <= b.fuel * 1.02)) return '';
  const tp = h.fuelTxt(p.fuel),
    num = t => +String(t).replace(/\D/g, ''),
    d = num(tp) - num(h.fuelTxt(b.fuel));
  return d > 0 ? h.tt(AUTO_KEEPS_TX, {
    p: h.flTxt(p.h),
    b: h.flTxt(b.h),
    d: `${d.toLocaleString(h.lang)} ${String(tp).replace(/^[\d\s.,'’]+/, '')}`
  }) : '';
}
/** Les phrases grises sous la légende de la courbe de décision (module.js n'a qu'un appel : son plafond de lignes), chacune sur sa ligne : celle d'« Auto »
 *  ([data-autokeeps]) puis celle du vent haut ([data-seriestop]) ; '' sans aucune. `h` : { tt, flTxt, esc, fuelTxt (une quantité → le texte de la légende), lang }. */
export const underCurve = (D, f, h) => [
  ['data-autokeeps', autoKeepsSaid(D, f, h)],
  ['data-seriestop', seriesSaid(D, f, h.tt, h.flTxt)]
].map(([k, t]) => t ? `<p class="f-muted" ${k}>${h.esc(t)}</p>` : '').join('');
/** La courbe `D` du vol `f` compare-t-elle des niveaux sur un vent PROLONGÉ (au-dessus du plus haut niveau reçu de la prévision en altitude) : la condition de
 *  seriesSaid, pure. */
export function seriesExt(D, f) {
  const hi = Math.max(0, ...(D?.all || []).map(r => +r?.h || 0));
  return f?.windSource?.kind === 'aloft' && Math.round(hi / 100) > Math.round(topFt(f?.windSource) / 100);
}
/** SOG-1048 (b) (l'ergonome, 2 janv. 2027 : « des vents LUS qui remplacent des vents prolongés valent UNE pose de plus d'« Auto », une seule ») : la recherche
 *  d'« Auto » `L` (S.autoLv de module.js) a été faite sur des vents prolongés (L.ext), ceux de la courbe sont maintenant lus (`ext` faux), pour la même clé, et
 *  elle n'est pas déjà la recherche refaite pour cela : elle se refait UNE fois (SOG-0908 reste : sinon, plus aucun changement de lui-même). Rend ce que la
 *  recherche refaite reprend (sans `blind` reposé ; la parité du moteur de l'ancienne, même route : rien ne clignote — l'ergonome, 2 janv. 2027 ; autoRun n'en
 *  garde que les tranches rendues `ok`), ou null. Pur. */
export const autoReread = (L, key, ext) => L && L.key === key && L.ext && !ext && !L.reread ? {
  reread: true,
  blindSet: true,
  par: L.par
} : null;
/** Ce que Carburant demande à la couche météo pour le vol `f` (ctx.weather.aloft) : les options `o` de l'appelant, plus `topFt`, le plus haut niveau où le
 *  devis lira le vent (highestFt). La couche n'ajoute 150 et 100 hPa que s'il dépasse 200 hPa : un vol plus bas garde exactement la demande d'avant. La série
 *  des niveaux comparés (jusqu'au plafond de l'aéronef) n'y entre pas — sauf sous « Auto », qui choisit dessus (autoTopFt) : ses points au-dessus de 200 hPa gardent la valeur de 200 hPa comme avant, et un niveau
 *  choisi là-haut devient le niveau du vol, qui demande (needsHigh : la lecture suivante, ou l'automatique dans l'heure). */
export const askOpts = (f, o = {}) => ({
  ...o,
  topFt: askTopFt(f)
});
/** SOG-1045 (l'ergonome, 1 janv. 2027, voie c) : « Auto » coché (level.auto), le niveau du vol sera CHOISI sur la courbe des niveaux, qui compare jusqu'à la
 *  limite de l'aéronef : cette limite entre dans le sommet demandé, pour que le choix compare des vents lus et non prolongés. La limite est celle que le vol
 *  porte dans son profil (profile.declaredCeilingFt, profile.climbLimitFt de ceiling.js : la plus basse des deux, celle où la courbe s'arrête) ; sans profil,
 *  ou hors « Auto », rien ne s'ajoute. Entrée d'un vol gardé : un nombre, > 0, ≤ 60 000 ft, sinon ignorée. */
const autoTopFt = f => {
  if (!f?.level?.auto) return 0;
  const ok = v => typeof v === 'number' && v > 0 && v <= TOP_MAX_FT,
    ls = [f.profile?.declaredCeilingFt, f.profile?.climbLimitFt].filter(ok);
  return ls.length ? Math.min(...ls) : 0;
};
/** Le sommet (ft) que le vol demande à la prévision : le plus haut niveau où le devis lira le vent (highestFt), et sous « Auto » la limite de l'aéronef. */
export const askTopFt = f => Math.max(highestFt(f?.route?.points, f?.level?.ft), autoTopFt(f));
/** Le vol demande-t-il les niveaux au-dessus de 200 hPa (son niveau prévu, un palier, ou sous « Auto » la limite de l'aéronef, les dépasse). */
export const asksHigh = f => askTopFt(f) > baseTopFt();
/** La prévision gardée en page `A` (S.aloft de module.js) manque-t-elle des niveaux hauts que le vol `f` demande : il monte au-dessus de 200 hPa et aucun lieu
 *  n'a reçu plus haut. Pur. */
export const lacksHigh = (f, A) => asksHigh(f) && !!A?.profiles?.length && !(receivedTopFt(A.profiles) > baseTopFt() + 1);
/** Les demandes déjà faites : la clé de la prévision gardée (ses lieux, son heure) → l'heure d'horloge de la demande. Borné. */
const highAsked = new Map();
/** aloftFetch de module.js relit-il au lieu de resservir ce qu'il a (sa clé — les lieux et l'heure — ne dit pas le niveau : un vol qui change de niveau GARDE sa
 *  prévision, comme avant) ? Oui quand les niveaux hauts manquent (lacksHigh), UNE fois par heure d'horloge et par prévision gardée : un modèle qui les refuse, ou
 *  un réseau qui échoue, laisse le manque en place — toute lecture suivante de la même prévision (un terrain changé, un geste) la ressert alors sans rien
 *  demander, jusqu'à l'heure suivante (Features, Sécurisation et l'ergonome, 2 janv. 2027 : « au plus UNE lecture de la prévision va au réseau »). Répondre oui
 *  NOTE la demande : à n'appeler que là où la lecture suit. */
export const needsHigh = (f, A, now = Date.now()) => {
  if (!lacksHigh(f, A)) return false;
  const k = String(A.key),
    h = Math.floor(now / 3600e3);
  if (highAsked.get(k) === h) return false;
  if (highAsked.size > 50) highAsked.clear();
  highAsked.set(k, h);
  return true;
};
/** Le même besoin pour la lecture automatique (wxAuto de module.js : une fois par heure au plus, en ligne, jamais en boucle) : [{ id, kind: 'high' }] quand le
 *  vol est en météo réelle avec la prévision en altitude et qu'il vient de monter au-dessus de 200 hPa ; [] sinon. Seule la prévision est alors relue (les six
 *  variables qui manquent aux cases gardées : un appel), pas les METAR. */
export const aloftNeed = (f, A) => f?.weather?.real && f?.windSource?.kind === 'aloft' && lacksHigh(f, A) ? [{
  id: 'aloft',
  kind: 'high'
}] : [];
/** Ce que la source du vent d'un vol garde de la prévision `A` lue (S.aloft de module.js) : `passing` quand les heures sont celles du passage, et le plus haut
 *  niveau reçu (topFt), que les phrases lisent. */
export const sourceOf = (A, passing) => ({
  ...(A?.basis ? passing : {}),
  ...(receivedTopFt(A?.profiles) ? {
    topFt: receivedTopFt(A.profiles)
  } : {})
});
/** La phrase du plus haut niveau lu, pour le vol `f` : seulement quand son vent vient de la prévision en altitude (f.windSource) et que le plus
 *  haut niveau où le devis lit ce vent (niveau prévu, paliers) dépasse le plus haut niveau de la prévision, comparés comme l'écran les écrit (à
 *  la centaine de pieds) ; '' sinon. `flTxt` : l'écriture d'un niveau ; `lead` : ce qui la sépare de la ligne qu'elle suit (une espace ; ''
 *  pour une ligne à elle). Le niveau est le plus haut REÇU pour ce vol (topFt), jamais en dur : un vol au FL430 qui a reçu 150 hPa (44 647 ft) ne dit rien. */
export function topSaid(f, tt, flTxt, lead = ' ') {
  const top = topFt(f?.windSource);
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
    l: flTxt(readFt(src.levelFt, src)) // le niveau réellement lu, jamais un niveau que la prévision n'atteint pas
  }) + (src.pending ? ` · ${tt(pending)}` : '');
  return Number.isFinite(+f.wind?.speedKt) ? tt(by.typed) : '';
}
