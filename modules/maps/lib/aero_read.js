// V3 maps — la lecture d'AeroDB autour d'une route, PURE (SOG-1024 lot 1, l'ergonome, 2 janv. 2027 : « OUI à l'extraction, NON à la copie ») : les
// emprises du couloir, la réunion sans doublons des réponses, la sélection des espaces selon le profil, les routes NAT nettoyées. Sortie de data.js, qui
// l'appelle avec sa mémoire de la page et l'état de la Carte : mêmes lectures, dans le même ordre, la Carte ne change ni d'un pixel ni d'une requête ; la
// carte imprimée (lib/map_embed.js) l'appelle sans la Carte. Aucun état à soi ; window.MapsRender et window.SiaAero sont chargés avant tout appel.
//   import { readAero, corridorBoxes, keyOf, many, union, FAILED, withOtherZones, cleanNat, groupOf } from './lib/aero_read.js';

import {
  wrapLon
} from '../../../frame/lib/geo.js';

/** Famille de couches d'un type d'espace (SiaAero.LAYER_GROUPS ; layers.js la reprend d'ici). */
export const groupOf = t => Object.entries(window.SiaAero.LAYER_GROUPS).find(([, l]) => l.includes(String(t || '').toUpperCase()))?.[0] ||
  'asOther';

/** Les routes NAT du jour telles qu'AeroDB les donne (fichier du réseau : entrée non fiable), bornées et nettoyées : au plus 40 routes de 60 points placés, un code de quatre signes au
 *  plus, des niveaux entiers de 0 à 999 (30 au plus par sens), et la fenêtre de validité (fromMs, toMs : ms UTC) seulement quand `from` et `to` sont deux dates ISO en Z lisibles, `to`
 *  après `from` d'au plus 48 h ; sans fenêtre lisible la route n'a pas fromMs ni toMs (elle garde son trait, SOG-0391 c). */
export function cleanNat(raw) {
  const lv = a => (Array.isArray(a) ? a : []).slice(0, 30).map(Number).filter(v => Number.isInteger(v) && v >= 0 && v <= 999),
    iso = v => {
      const t = String(v ?? '').slice(0, 32);
      return /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d{1,3})?)?Z$/.test(t) ? Date.parse(t) : NaN;
    };
  return (Array.isArray(raw) ? raw : []).slice(0, 40).filter(t => t && typeof t === 'object').map(t => {
    const fromMs = iso(t.from),
      toMs = iso(t.to),
      win = Number.isFinite(fromMs) && Number.isFinite(toMs) && toMs > fromMs && toMs - fromMs <= 48 * 3600e3;
    return {
      id: String(t.id ?? '').replace(/[^A-Za-z0-9]/g, '').slice(0, 4),
      // une coordonnée est un NOMBRE (SOG-0470 : null, '' et [] se lisaient 0 par +p.lat, un point (0, 0) injectable ; un texte numérique n'est pas une coordonnée non plus)
      points: (Array.isArray(t.points) ? t.points : []).slice(0, 60).filter(p => p && typeof p.lat === 'number' && Number.isFinite(p
            .lat) && Math.abs(p.lat) <= 90 &&
          typeof p.lon === 'number' && Number.isFinite(p.lon) && Math.abs(p.lon) <= 180)
        .map(p => ({
          id: String(p.id ?? '').slice(0, 12),
          lat: p.lat,
          lon: p.lon
        })),
      west: lv(t.west),
      east: lv(t.east),
      ...(win ? {
        fromMs,
        toMs
      } : {})
    };
  });
}
/** Emprise box ramenée au même tour du monde que la route (la vue peut être sur une autre copie du monde). */
export function alignBox(box, route) {
  if (!route?.length) return box;
  const lons = route.map(p => +p.lon),
    k = 360 * Math.round(((Math.min(...lons) + Math.max(...lons)) / 2 - (box.w + box.e) / 2) / 360);
  return k ? {
    ...box,
    w: box.w + k,
    e: box.e + k
  } : box;
}
/** Emprise aux longitudes continues → emprises [ouest, sud, est, nord] dans [-180, 180] : une, ou deux si elle passe la ligne
 *  de changement de date ; le monde entier au-delà de 360°. */
export function wrapBoxes(b) {
  if (b.w >= -180 && b.e <= 180) return [
    [b.w, b.s, b.e, b.n]
  ];
  if (b.e - b.w >= 360) return [
    [-180, b.s, 180, b.n]
  ];
  const w = wrapLon(b.w),
    e = w + (b.e - b.w);
  return e <= 180 ? [
    [w, b.s, e, b.n]
  ] : [
    [w, b.s, 180, b.n],
    [-180, b.s, e - 360, b.n]
  ];
}
/** Les points d'un tronçon a → b à la suite, en pas d'au plus stepNm NM le long de la loxodromie (le trait de la carte : droit en Mercator, longitude et
 *  latitude croissante interpolées linéairement) ; a et b compris. */
function legPieces(a, b, stepNm) {
  const rad = Math.PI / 180,
    psi = la => Math.log(Math.tan(Math.PI / 4 + Math.max(-85, Math.min(85, la)) * rad / 2)),
    unpsi = p => (2 * Math.atan(Math.exp(p)) - Math.PI / 2) / rad,
    dLat = (b.lat - a.lat) * 60,
    dLon = (b.lon - a.lon) * 60 * Math.cos((a.lat + b.lat) / 2 * rad),
    k = Math.max(1, Math.ceil(Math.hypot(dLat, dLon) / stepNm)),
    out = [];
  for (let i = 0; i <= k; i++) {
    const t = i / k;
    out.push(i === 0 ? a : i === k ? b : {
      lat: unpsi(psi(a.lat) + (psi(b.lat) - psi(a.lat)) * t),
      lon: a.lon + (b.lon - a.lon) * t
    });
  }
  return out;
}
/** Emprises du couloir de la route (marge nm NM), coupées à box puis ramenées à [-180, 180] : UN rectangle PAR MORCEAU de tronçon, jamais celui de la route ni d'un long
 *  tronçon entier (SOG-0246 : « un rectangle de 4500nm de côté, ça donne deux pays de hauteur » — le rectangle d'un tronçon de l'Atlantique couvre le Maroc et le Canada) ;
 *  un tronçon est coupé en morceaux d'au plus max(100 NM, la route / 48), le même couloir pour toutes les couches (aerodb : espaces, terrains, balises, voies, MORA, obstacles,
 *  villes, points). */
export function corridorBoxes(route, nm, box) {
  const out = [],
    legs = [];
  let total = 0;
  for (let i = 1; i < route.length; i++) {
    const a = route[i - 1],
      b = route[i];
    if (!Number.isFinite(a?.lat) || !Number.isFinite(b?.lat)) continue;
    legs.push([a, b]);
    total += Math.hypot((b.lat - a.lat) * 60, (b.lon - a.lon) * 60 * Math.cos((a.lat + b.lat) / 2 * Math.PI / 180));
  }
  const step = Math.max(100, total / 48);
  for (const [a, b] of legs) {
    const pts = legPieces(a, b, step);
    for (let i = 1; i < pts.length; i++) {
      const bb = window.MapsRender.bboxOf([pts[i - 1], pts[i]], nm),
        c = box ? {
          w: Math.max(box.w, bb.w),
          s: Math.max(box.s, bb.s),
          e: Math.min(box.e, bb.e),
          n: Math.min(box.n, bb.n)
        } : bb;
      if (c.w <= c.e && c.s <= c.n) out.push(...wrapBoxes(c));
    }
  }
  return out;
}
/** La clé d'une réponse d'aerodb (refonte R-M2) : deux copies gelées d'une même chose (lue par deux emprises du couloir) ont la même ;
 *  l'espace par son type, sa clé, son nom, ses limites et son premier point, le tronçon de voie par sa route et ses bouts, le terrain par son code, un point par son identifiant et sa
 *  place, une ville par son nom et sa place ; à défaut, l'objet lui-même. */
const at4 = x => `${(+x.lat).toFixed(4)},${(+x.lon).toFixed(4)}`;
export function keyOf(x) {
  if (!x || typeof x !== 'object') return x;
  if (x.route && x.a && x.b) return `aw:${x.route}|${x.a.id ?? at4(x.a)}|${x.b.id ?? at4(x.b)}`;
  // la clé du SIA n'est pas unique (« LF600 » : une zone SUR et une PRN) : avec le type, les limites et le premier point
  if (x.rings) return `as:${x.type}|${x.key ?? ''}|${x.name ?? ''}|${x.lower}|${x.upper}|${x.rings[0]?.[0]?.join(',') ?? ''}`;
  if (x.icao && Number.isFinite(+x.lat)) return `ad:${x.icao}`;
  if (x.id && Number.isFinite(+x.lat)) return `pt:${x.id}@${at4(x)}`;
  if (x.name && Number.isFinite(+x.lat)) return `nm:${x.name}@${at4(x)}`;
  return x;
}
/** Réunion sans doublons (par keyOf) des réponses d'une requête aerodb sur plusieurs emprises ; extra : les autres champs de la
 *  requête. */
export async function many(f, boxes, extra = {}) {
  const seen = new Set(),
    out = [];
  for (const bbox of boxes)
    for (const x of await f({
        bbox,
        ...extra
      })) {
      const k = keyOf(x);
      if (!seen.has(k)) {
        seen.add(k);
        out.push(x);
      }
    }
  return out;
}
/** Au-delà, la vue est « le monde » (SOG-0156) : les barbules de vent ne se dessinent pas (illisibles à cette échelle, et une route de
 *  plusieurs milliers de NM ferait lire et calculer toute une grille pour rien) ; le coût d'une image ne dépend pas de la longueur de la route. */
export const WORLD_NM = 3000;
const FORCED_NM = 10;
/** Largeur d'une emprise en NM, à sa latitude moyenne. */
export const widthNm = b => (b.e - b.w) * 60 * Math.cos((b.s + b.n) / 2 * Math.PI / 180);
/** Couloir de lecture (NM ; 0 : toute l'emprise) pour la vue shown de W px de large : « Autour du vol seulement » cochée (nm, le couloir du profil), hors vue
 *  rapprochée (300 px par degré et plus : toute l'emprise est lue) ; décochée, toute la vue, sauf au-delà de WORLD_NM de large pour un vol (flight : une
 *  route d'au moins deux points, jamais une carte de mission) : couloir imposé (data.js corridorFor, la carte imprimée). */
export const corridorOf = (nm, shown, W, flight) => {
  if (nm > 0) return W / Math.max(1e-6, shown.e - shown.w) < 300 ? nm : 0;
  return flight && widthNm(shown) > WORLD_NM ? FORCED_NM :
    0; // le dernier garde-fou : l'échelle du monde (SOG-0246) ; la case décochée lit toute la vue sinon
};
/** Une lecture d'aerodb en échec : jamais gardée ni prise pour « rien » ; l'appelant garde ce qu'il montrait. */
export const FAILED = Symbol('failed');
/** Réunion sans doublons (keyOf) : ce qui est déjà montré et la part qui arrive. */
export const union = (a, b) => {
  const seen = new Set(),
    out = [];
  for (const x of [...(a || []), ...(b || [])]) {
    const k = keyOf(x);
    if (!seen.has(k)) {
      seen.add(k);
      out.push(x);
    }
  }
  return out;
};
/** Couche « Autres espaces » (p.otherZones) : les types présents hors des trois familles, ajoutés au choix du profil p ; éteinte,
 *  p tel quel. Le seul calcul : la carte (loadData) et la coupe (profile_view.js buildProfile) le partagent (l'ergonome, 03/12). */
export const withOtherZones = (p, airspaces) => p?.otherZones ? {
  ...p,
  zones: [...(p.zones || []), ...new Set(airspaces.map(a => a.type).filter(t => groupOf(t) === 'asOther'))]
} : p;
/** La lecture simple d'une couche (sans mémoire) : la réunion de ses emprises, FAILED si elle lève. */
const plainRead = (name, f, boxes, extra) => many(f, boxes, extra).catch(() => FAILED);
/** Éléments de l'emprise box selon le profil p0 : { box, corridor, data, empty, failed }. Espaces et voies lus pour le couloir de la route (route : ses
 *  points, le dégagement compris), tronçon par tronçon, quand corridor (NM) n'est pas nul (SPEC § 5). A : aerodb (ctx.aerodb). opts : read(name, f, boxes,
 *  extra) → la liste, ou FAILED (par défaut : une lecture simple, sans mémoire — la Carte passe sa mémoire de la page, data.js readOnce) ; prev : ce qui
 *  était montré, gardé couche par couche quand sa lecture échoue ; xp(boxes) → les points et voies X-Plane du poste (la Carte seulement), ou null. */
export async function readAero(A, {
  route,
  box,
  profile: p0,
  corridor = 0
}, {
  read: once = plainRead,
  prev = {},
  xp: xpOf = null
} = {}) {
  const bboxes = wrapBoxes(alignBox(box, route)),
    p = +p0.corridorNm === corridor ? p0 : {
      ...p0,
      corridorNm: corridor
    },
    E = p.elements,
    boxes = +p.corridorNm > 0 ? corridorBoxes(route, +p.corridorNm + 2, alignBox(box, route)) : bboxes;
  const failed = []; // les couches dont la lecture a échoué : ce qui était montré reste
  const read = async (name, on, f, extra) => {
    if (!on) return [];
    const v = await once(name, f, boxes, extra);
    if (v === FAILED) {
      failed.push(name);
      return prev[name] || []; // ce qui était montré reste : un échec ne vide jamais la carte (SOG-0349)
    }
    return v;
  };
  const [airspaces, aerodromes, navaids, airways, moraCells, obstacles, cities, vrp0, points] = await Promise.all([
    read('airspaces', true, A.airspaces),
    // « Autour du vol seulement » cochée : TOUT ce qui est lu autour du plan l'est dans le couloir de la route (SOG-0246 : les terrains, balises, MORA, obstacles, villes, VRP et points RNAV se lisaient sur toute
    // la vue) ; décochée, toute la vue (boxes vaut bboxes sans couloir)
    read('aerodromes', E.aerodromes, A.aerodromes),
    read('navaids', E.navaids, A.navaids),
    read('airways', E.airwaysLow || E.airwaysHigh, A.airways),
    read('moraCells', E.mora, A.moraCells),
    read('obstacles', E.obstacles, A.obstacles, {
      minHgt: +E.obstacleMin || 300
    }),
    read('cities', p.cities || E.agglos, A.cities, {
      n: 400
    }),
    read('vrp', E.vrpPoints, A.vrp),
    read('points', E.rnavPoints, A.points)
  ]);
  // une zone SANS réseau officiel : ses points et ses voies lus dans X-Plane, ajoutés sous les mêmes cases (balises, points RNAV, voies), marqués `xp`
  // (l'ergonome, 29 déc. 2026) ; les deux ne se mêlent jamais dans une zone (le lanceur ne sert pas une zone qui a un réseau officiel)
  const xp = xpOf ? await Promise.resolve().then(() => xpOf(boxes)).catch(() => null) : null;
  // un point par code et par lieu (la base SIA le publie deux fois)
  const vrp = E.vrpPoints && failed.indexOf('vrp') < 0 ? window.MapsRender.dedupeVrp(vrp0) : vrp0;
  // axes de ravitaillement et tracks NAT : lus après les zones de la vue (SPEC § 6.3)
  const [aar, nat] = await Promise.all([E.aarTracks && A.aarTracks ? A.aarTracks() : [], E.natTracks && A.natTracks ? A.natTracks() : []]
    .map(x => Promise.resolve(x).catch(() => [])));
  const pz = withOtherZones(p, airspaces);
  return {
    box,
    corridor,
    data: {
      airspaces: window.MapsRender.selectAirspaces(airspaces, pz, route),
      // les espaces de la surface au plafond (FIR, SIV…) : écartés de la coupe et de la liste, nommés dans « Aussi ici »
      flat: airspaces.filter(a => window.SiaAero?.surfaceToCeiling?.(a)),
      aerodromes,
      navaids: xp && E.navaids ? [...navaids, ...xp.navaids] : navaids,
      airways: xp && (E.airwaysLow || E.airwaysHigh) ? [...airways, ...xp.airways] : airways,
      moraCells,
      obstacles,
      cities,
      vrp,
      points: xp && E.rnavPoints ? [...points, ...xp.points] : points,
      // les zones X-Plane lues pour cette emprise : la ligne de légende des Couches (layers.js) n'est là qu'avec elles
      xpZones: xp && (E.navaids || E.rnavPoints || E.airwaysLow || E.airwaysHigh) ? xp.zones : [],
      aar,
      nat: cleanNat(nat)
    },
    empty: !airspaces.length && !aerodromes.length && !navaids.length,
    failed
  };
}
