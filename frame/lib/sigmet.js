// V3 frame/lib — lecture des SIGMET d'aviationweather.gov (Aviation Weather Center, NOAA), publics, sans compte ni clé :
//   • internationaux (le monde, par FIR)  https://aviationweather.gov/api/data/isigmet?format=json
//   • américains (SIGMET et AIRMET, KKCI)  https://aviationweather.gov/api/data/airsigmet?format=json
// Le site n'envoie pas d'en-tête CORS : la lecture passe par le relais du lanceur (modules/atmosphere/SPEC.md). Ce fichier est
// du code pur : ni page, ni stockage, ni réseau ; il ne lit que du JSON déjà reçu et ne fait confiance à aucun champ.
//
// API :
//   readIsigmets(json) / readAirSigmets(json) → [SIGMET] ; readSigmets(json, kind) choisit par kind ('isigmet' | 'airsigmet').
//     Un élément illisible (sans heures valables, sans aléa) est écarté ; un tableau absent donne []. Des heures que la date ne sait pas
//     montrer (|secondes| > MAX_S, 1e11 : l'an 5138 ; un flux qui les donne en microsecondes) sont des heures sans valeur : l'élément est
//     écarté, jamais gardé (toISOString lèverait chez tous les lecteurs et la carte ne se dessinerait plus).
//   readSigmetsCounted(json, kind) → { items, skipped } : la même lecture, avec le NOMBRE d'éléments écartés (`skipped`) : l'écarté ne se perd pas
//     en silence, l'appelant le compte avec les lus (la tête de la carte ne dit pas un total qu'elle ne peut pas tenir).
//     BORNES (LIMITS) : un flux de plus de LIMITS.items éléments, un élément de plus de LIMITS.rings anneaux ou un anneau de plus de
//     LIMITS.points points, ou plus de LIMITS.total points au total, N'EST PAS lu : la fonction LÈVE une erreur `badFeed`
//     (message « unreadable feed ») : un flux démesuré est un flux illisible, jamais une liste rognée ni gardée.
//     SIGMET = { kind, id, icaoId, firId, firName, series, hazard, hazardClass, qualifier, severity,
//       fromS, toS (s, époque UTC), baseFt, topFt (ft ; le flux les donne en pieds, jamais en niveaux de vol), levelText,
//       areas [[{ lat, lon }]] (anneaux, ≥ 3 points ; [] = « zone non tracée » : le SIGMET reste dans la liste avec son firId),
//       moveDir (°), moveSpd (kt), change ('NC' | 'WKN' | 'INTSF' | ''), raw }
//     Niveaux : baseFt 0 = « SFC » (la surface) ; baseFt null = base non donnée ; topFt null = sans sommet (ou non donné) ;
//       une borne null ne borne pas. levelText = les niveaux tels que le message les écrit (« SFC/FL100 », « FL300/450 »,
//       « 2000FT/5000FT »), pris dans le texte brut ; '' quand le texte n'en porte pas de forme sûre : à afficher à la place
//       de baseFt / topFt, qui ne disent pas si l'origine était un niveau de vol ou une altitude.
//   hazardClass(hazard) → 'ts' | 'turb' | 'ice' | 'mtw' | 'va' | 'tc' | 'dust' | 'conv' | 'other'.
//   isActive(s, nowS) : valable à nowS (s) ; isActiveSoon(s, nowS, horizonS) : valable à un instant de [nowS, nowS + horizon].
//   contains(s, lat, lon, altFt) : le point est dans un anneau (l'antiméridien est géré) et, si altFt est donné, dans les
//     niveaux (une base ou un sommet inconnu ne borne pas).
//   crossings(s, a, b, altFt) : le tronçon a → b ({ lat, lon } chacun) traverse la zone ; → [{ t0, t1, fromNm, toNm }], les
//     parties DANS la zone (t = fraction du tronçon 0..1, fromNm / toNm = distance depuis a, orthodromie) ; [] sans entrée ou
//     si altFt est hors des niveaux. Le tronçon est une droite en latitude / longitude : un tronçon de plusieurs centaines de
//     milles se coupe en morceaux chez l'appelant. crosses(s, a, b, altFt) → booléen.
//   bbox(s) → { south, north, west, east } | null (west > east : la zone passe l'antiméridien).

const MAX_RAW = 4000,
  MAX_TEXT = 120;
/** Bornes d'un flux lisible (le vrai flux du monde porte quelques centaines d'éléments, des anneaux de quelques dizaines de points). */
export const LIMITS = {
  items: 2000,
  rings: 24,
  points: 400,
  total: 200000
};
/** Le flux est démesuré : erreur `badFeed`, que l'appelant traite comme un flux illisible (repos, jamais une copie). */
const tooBig = () => Object.assign(new Error('unreadable feed'), {
  badFeed: true
});
/** Aléas connus (champ hazard) vers une classe fermée ; le reste est 'other'. */
const CLASSES = {
  TS: 'ts',
  TSGR: 'ts',
  GR: 'ts',
  TURB: 'turb',
  ICE: 'ice',
  FZRA: 'ice',
  MTW: 'mtw',
  VA: 'va',
  TC: 'tc',
  DS: 'dust',
  SS: 'dust',
  CONVECTIVE: 'conv'
};

/** Classe fermée d'un aléa (insensible à la casse) ; 'other' pour un aléa inconnu ou absent. */
export const hazardClass = hazard => CLASSES[String(hazard ?? '').trim().toUpperCase()] || 'other';

/** Texte court sûr : chaîne rognée, sans caractère de contrôle ; '' si ce n'est pas une chaîne. À afficher par esc ou textContent. */
const text = (v, max = MAX_TEXT) => typeof v === 'string' ? v.replace(/[\u0000-\u001f\u007f]/g, ' ').trim().slice(0, max) : '';
/** Nombre fini d'une valeur JSON (nombre ou chaîne numérique), sinon null. */
const num = v => {
  const x = typeof v === 'number' ? v : typeof v === 'string' && v.trim() !== '' ? Number(v) : NaN;
  return Number.isFinite(x) ? x : null;
};
/** Un point { lat, lon } valable (latitude ±90, longitude ±180), sinon null. */
const point = p => {
  const lat = num(p?.lat),
    lon = num(p?.lon);
  return lat != null && lon != null && Math.abs(lat) <= 90 && Math.abs(lon) <= 180 ? {
    lat,
    lon
  } : null;
};
/** Un anneau de points : au moins 3 points valables, sinon null (un seul point faux écarte l'anneau : il serait déformé). */
const ring = arr => {
  if (!Array.isArray(arr)) return null;
  const pts = arr.map(point);
  return pts.length >= 3 && pts.every(Boolean) ? pts : null;
};
/** Les anneaux de coords : un anneau (tableau de points) ou plusieurs (tableau de tableaux, geom AREAS) ; [] sans géométrie. */
const rings = coords => {
  if (!Array.isArray(coords) || !coords.length) return [];
  const many = Array.isArray(coords[0]),
    list = many ? coords : [coords];
  if (list.length > LIMITS.rings || list.some(r => Array.isArray(r) && r.length > LIMITS.points)) throw tooBig();
  return list.map(ring).filter(Boolean);
};
/** Le nombre de points des coords d'un élément (un anneau ou plusieurs), sans rien lire d'autre ; 0 sans tableau. */
const pointsOf = coords => !Array.isArray(coords) ? 0 : Array.isArray(coords[0]) ? coords.reduce((n, r) => n + (Array.isArray(r) ? r
  .length : 0), 0) : coords.length;
/** La liste d'une réponse, bornée : trop d'éléments ou trop de points au total lève `badFeed` (avant toute lecture). */
const boundedList = json => {
  const list = listOf(json);
  if (list.length > LIMITS.items) throw tooBig();
  let total = 0;
  for (const o of list)
    if ((total += pointsOf(o?.coords)) > LIMITS.total) throw tooBig();
  return list;
};
/** Le plus petit et le plus grand des nombres valables de la liste ; null s'il n'y en a aucun. */
const lowOf = list => {
  const v = list.map(num).filter(x => x != null);
  return v.length ? Math.min(...v) : null;
};
const highOf = list => {
  const v = list.map(num).filter(x => x != null);
  return v.length ? Math.max(...v) : null;
};
/** Les niveaux tels que le message les écrit (« SFC/FL100 », « FL300/450 », « 2000FT/5000FT »), pris dans son texte ; '' sinon.
 *  Une forme sans « SFC », « FL » ni unité (« 231500/231900 », des heures) n'est jamais prise. */
const levelText = raw => (/\b(?:SFC|FL\d{2,3}|\d{2,5}(?:FT|M))\/(?:FL\d{2,3}|\d{2,5}(?:FT|M)|\d{2,3})\b/.exec(raw) || [''])[0];
/** Changement d'intensité (chng) : NC, WKN, INTSF ; '' sinon. */
const change = v => /^(NC|WKN|INTSF)$/.test(String(v ?? '').toUpperCase()) ? String(v).toUpperCase() : '';

/** Le tableau d'objets d'une réponse (tableau nu, ou { data } ou { items }) ; [] sans tableau. */
const listOf = json => Array.isArray(json) ? json : Array.isArray(json?.data) ? json.data : Array.isArray(json?.items) ? json.items : [];

/** Les heures au-delà de cette borne (en secondes, l'an 5138) ne sont pas des heures : un flux qui les donne en microsecondes. Date en porte 8,64e12. */
const MAX_S = 1e11;

/** Les champs communs : heures valables (from ≤ to, de valeur représentable) et aléa ; null si l'un manque. */
function common(o, kind) {
  const fromS = num(o.validTimeFrom),
    toS = num(o.validTimeTo),
    hazard = text(o.hazard, 24).toUpperCase();
  if (fromS == null || toS == null || toS < fromS || Math.abs(fromS) > MAX_S || Math.abs(toS) > MAX_S || !hazard) return null;
  return {
    kind,
    icaoId: text(o.icaoId, 8).toUpperCase(),
    hazard,
    hazardClass: hazardClass(hazard),
    fromS,
    toS
  };
}

/** Un SIGMET international décodé (isigmet) ; null s'il est illisible. */
export function readIsigmet(o) {
  if (!o || typeof o !== 'object') return null;
  const c = common(o, 'isigmet');
  if (!c) return null;
  const series = text(o.seriesId, 24),
    raw = text(o.rawSigmet, MAX_RAW);
  return {
    ...c,
    id: `${c.icaoId}:${series}:${c.fromS}`,
    firId: text(o.firId, 8).toUpperCase(),
    firName: text(o.firName),
    series,
    qualifier: text(o.qualifier),
    severity: null,
    baseFt: num(o.base),
    topFt: num(o.top),
    areas: rings(o.coords),
    moveDir: num(o.dir),
    moveSpd: num(o.spd),
    change: change(o.chng),
    levelText: levelText(raw),
    raw
  };
}

/** Un SIGMET américain (airsigmet : SIGMET ou AIRMET de KKCI) décodé ; null s'il est illisible. */
export function readAirSigmet(o) {
  if (!o || typeof o !== 'object') return null;
  const c = common(o, 'airsigmet');
  if (!c) return null;
  const series = text(o.seriesId, 24),
    raw = text(o.rawAirSigmet, MAX_RAW);
  return {
    ...c,
    id: `${c.icaoId}:${series}:${c.fromS}`,
    firId: '',
    firName: '',
    series,
    qualifier: text(o.airSigmetType, 12).toUpperCase(),
    severity: num(o.severity),
    baseFt: lowOf([o.altitudeLow1, o.altitudeLow2]),
    topFt: highOf([o.altitudeHi1, o.altitudeHi2]),
    areas: rings(o.coords),
    moveDir: num(o.movementDir),
    moveSpd: num(o.movementSpd),
    change: '',
    levelText: levelText(raw),
    raw
  };
}

/** Les SIGMET internationaux d'une réponse isigmet ; lève `badFeed` pour un flux démesuré (LIMITS). */
export const readIsigmets = json => boundedList(json).map(readIsigmet).filter(Boolean);
/** Les SIGMET américains d'une réponse airsigmet ; lève `badFeed` pour un flux démesuré (LIMITS). */
export const readAirSigmets = json => boundedList(json).map(readAirSigmet).filter(Boolean);
/** Les SIGMET d'une réponse selon sa famille ('isigmet' | 'airsigmet') ; [] pour une famille inconnue ; lève `badFeed` pour un flux démesuré. */
export const readSigmets = (json, kind) => readSigmetsCounted(json, kind).items;
/** Les SIGMET d'une réponse selon sa famille et le nombre d'éléments écartés : { items, skipped } ; famille inconnue : rien, rien d'écarté. */
export function readSigmetsCounted(json, kind) {
  const read = kind === 'isigmet' ? readIsigmet : kind === 'airsigmet' ? readAirSigmet : null;
  if (!read) return {
    items: [],
    skipped: 0
  };
  const all = boundedList(json),
    items = all.map(read).filter(Boolean);
  return {
    items,
    skipped: all.length - items.length
  };
}

/** Vrai si le SIGMET est valable à nowS (s, époque UTC). */
export const isActive = (s, nowS) => s.fromS <= nowS && nowS <= s.toS;
/** Vrai s'il est valable à un instant de [nowS, nowS + horizonS]. */
export const isActiveSoon = (s, nowS, horizonS) => s.fromS <= nowS + horizonS && s.toS >= nowS;

/** Un point est-il dans l'anneau ? Tir de rayon, les longitudes ramenées à ±180° autour du point (antiméridien). */
function inRing(pts, lat, lon) {
  const wrap = x => {
    let d = x - lon;
    while (d > 180) d -= 360;
    while (d < -180) d += 360;
    return d;
  };
  let inside = false;
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
    const xi = wrap(pts[i].lon),
      xj = wrap(pts[j].lon),
      yi = pts[i].lat,
      yj = pts[j].lat;
    if (yi > lat !== yj > lat && 0 < (xj - xi) * (lat - yi) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

/** Le point (lat, lon) est-il dans la zone du SIGMET ? altFt (ft, facultatif) doit aussi être dans les niveaux ; une base ou
 *  un sommet inconnu ne borne pas. */
export function contains(s, lat, lon, altFt) {
  if (!s || num(lat) == null || num(lon) == null) return false;
  if (altFt != null && (s.baseFt != null && altFt < s.baseFt || s.topFt != null && altFt > s.topFt)) return false;
  return s.areas.some(r => inRing(r, Number(lat), Number(lon)));
}

/** Les paramètres t (0..1) où le tronçon a → b coupe un côté de l'anneau, les longitudes ramenées autour de a (antiméridien). */
function cuts(pts, a, b) {
  const wrap = x => {
    let d = x - a.lon;
    while (d > 180) d -= 360;
    while (d < -180) d += 360;
    return d;
  };
  const bx = wrap(b.lon),
    by = b.lat - a.lat,
    out = [];
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
    const x1 = wrap(pts[j].lon),
      y1 = pts[j].lat - a.lat,
      x2 = wrap(pts[i].lon),
      y2 = pts[i].lat - a.lat,
      dx = x2 - x1,
      dy = y2 - y1,
      den = bx * dy - by * dx;
    if (Math.abs(den) < 1e-12) continue; // parallèles
    const t = (x1 * dy - y1 * dx) / den, // sur le tronçon
      u = (x1 * by - y1 * bx) / den; // sur le côté
    if (t >= 0 && t <= 1 && u >= 0 && u <= 1) out.push(t);
  }
  return out;
}
/** Distance orthodromique en milles marins entre deux points. */
function nm(a, b) {
  const r = x => x * Math.PI / 180,
    h = Math.sin(r(b.lat - a.lat) / 2) ** 2 + Math.cos(r(a.lat)) * Math.cos(r(b.lat)) * Math.sin(r(b.lon - a.lon) / 2) ** 2;
  return 2 * 3440.065 * Math.asin(Math.min(1, Math.sqrt(h)));
}
/** Les parties du tronçon a → b dans la zone du SIGMET : [{ t0, t1, fromNm, toNm }] ; [] si le tronçon ne la touche pas ou si
 *  altFt (facultatif) est hors des niveaux. Un point de départ ou d'arrivée dans la zone compte (t0 = 0 ou t1 = 1). */
export function crossings(s, a, b, altFt) {
  const p = point(a),
    q = point(b);
  if (!s || !p || !q || altFt != null && (s.baseFt != null && altFt < s.baseFt || s.topFt != null && altFt > s.topFt)) return [];
  const total = nm(p, q),
    spans = [];
  for (const r of s.areas) {
    const ts = [0, ...cuts(r, p, q), 1].sort((x, y) => x - y);
    for (let i = 0; i + 1 < ts.length; i++) {
      const m = (ts[i] + ts[i + 1]) / 2;
      if (ts[i + 1] > ts[i] && inRing(r, p.lat + (q.lat - p.lat) * m, p.lon + (q.lon - p.lon) * m)) spans.push([ts[i], ts[i + 1]]);
    }
  }
  spans.sort((x, y) => x[0] - y[0]);
  const merged = [];
  for (const sp of spans) {
    const last = merged[merged.length - 1];
    if (last && sp[0] <= last[1] + 1e-9) last[1] = Math.max(last[1], sp[1]);
    else merged.push([...sp]);
  }
  return merged.map(([t0, t1]) => ({
    t0,
    t1,
    fromNm: t0 * total,
    toNm: t1 * total
  }));
}
/** Le tronçon a → b touche-t-il la zone (aux niveaux altFt s'il est donné) ? */
export const crosses = (s, a, b, altFt) => crossings(s, a, b, altFt).length > 0;

/** Rectangle englobant { south, north, west, east } ; west > east quand la zone passe l'antiméridien ; null sans zone. */
export function bbox(s) {
  const pts = (s?.areas || []).flat();
  if (!pts.length) return null;
  const lats = pts.map(p => p.lat),
    lons = pts.map(p => p.lon);
  let west = Math.min(...lons),
    east = Math.max(...lons);
  if (east - west > 180) { // la zone passe l'antiméridien : l'ouest est la plus petite longitude positive, l'est la plus grande négative
    west = Math.min(...lons.filter(x => x >= 0));
    east = Math.max(...lons.filter(x => x < 0));
  }
  return {
    south: Math.min(...lats),
    north: Math.max(...lats),
    west,
    east
  };
}
