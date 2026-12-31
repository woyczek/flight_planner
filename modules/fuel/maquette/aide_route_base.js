// Prototype (route helper): where the places come from. Two bases with the SAME face, so the page and the route reader never
// know which one they are talking to:
//   - the aeronautical base of the suite, read at run time through its public interface (frame/aerodb), nothing copied here;
//   - an invented base (fictitious aerodromes LFXC and LFXD), used by the checks and when this device has no aeronautical base.
// API:
//   inventedBase() -> a service { aerodromes(q), navaids(q), points(q), vrp(q), airways(q), coords(id, o), coordsAll(id, o),
//     magVar(), state(), find(text), cities({ prefix, n }) }
//   loadBase({ invented }) -> { db, real }
//   poolAround(db, center, radiusNm) -> { places: [{ kind: 'ad'|'navaid'|'point'|'vrp', id, name, sub, lat, lon }], segs }
//   placeOfFound(x) -> a place from one find() answer (null for a town)
//   withNamed(db, pool, query) -> the pool with the places of that name, from the whole base
//   townsNamed(db, query, here) -> the towns whose name begins with the query, as places of kind 'city': those of the area
//     first, the most populous first in each

import {
  gcNm
} from '../../../frame/lib/geo.js';

// ---------------------------------------------------------------- the invented base (nothing here exists)
const AD = [
    ['LFXC', 'Saint-Inventé', 44.70, 1.20],
    ['LFXD', 'Val-Fictif', 46.00, 3.40]
  ],
  NAV = [
    ['XBA', 'Bois-Aline', 44.92, 1.55],
    ['XTO', 'Tour-Ombre', 45.42, 2.30],
    ['XMO', 'Mont-Orme', 45.82, 2.95]
  ],
  PT = [
    ['VALPE', 44.93, 1.40],
    ['VALON', 44.84, 1.78],
    ['VALUR', 45.62, 2.02],
    ['VARAN', 44.58, 1.66],
    ['ROCHE', 45.10, 1.74],
    ['ROMAN', 45.55, 2.62],
    ['ROLUX', 44.98, 2.45],
    ['BELUN', 45.30, 2.14],
    ['BELAX', 45.04, 2.20],
    ['BEMOL', 45.74, 2.38],
    ['CEDRA', 45.52, 2.55],
    ['CERIS', 45.20, 2.80],
    ['TILAC', 45.74, 2.98],
    ['TIVOL', 45.88, 3.14],
    ['MIRAB', 45.50, 1.95],
    ['MIRON', 45.90, 2.60],
    ['PELUN', 44.75, 2.15],
    ['SAPIN', 45.78, 1.80],
    ['ORMEX', 45.36, 3.20],
    ['LUGOR', 46.05, 2.85]
  ],
  VRP = [
    ['XC-N', 'Pont de la Rive', 44.87, 1.19],
    ['XC-E', 'Lac Bleu', 44.71, 1.43],
    ['XD-W', 'Viaduc des Ormes', 46.01, 3.12],
    ['XD-S', 'Clocher de Verval', 45.83, 3.39]
  ],
  TOWNS = [
    ['Pont-Brume', 44.95, 1.05],
    ['Pontignac-le-Haut', 45.60, 3.05],
    ['Lac-des-Songes', 45.10, 2.35]
  ],
  AWY = {
    X10: ['VALPE', 'ROCHE', 'BELUN', 'CEDRA', 'TILAC'],
    X20: ['VALON', 'BELUN', 'MIRAB', 'SAPIN']
  };

const inBox = (p, [w, s, e, n]) => p.lon >= w && p.lon <= e && p.lat >= s && p.lat <= n;

/** The box of a query ({ bbox } or { lat, lon, radiusNm }), the same two forms the real base takes. */
function boxOf(q = {}) {
  if (Array.isArray(q.bbox)) return q.bbox;
  if (Number.isFinite(+q.lat) && Number.isFinite(+q.lon)) {
    const r = (+q.radiusNm || 0) / 60,
      k = Math.max(.1, Math.cos(+q.lat * Math.PI / 180));
    return [+q.lon - r / k, +q.lat - r, +q.lon + r / k, +q.lat + r];
  }
  return [-180, -90, 180, 90];
}

export function inventedBase() {
  const ads = AD.map(([icao, name, lat, lon]) => ({
      id: icao,
      icao,
      name,
      type: 'AD',
      lat,
      lon
    })),
    navs = NAV.map(([id, name, lat, lon]) => ({
      id,
      name,
      kind: 'VOR',
      lat,
      lon
    })),
    pts = PT.map(([id, lat, lon]) => ({
      id,
      type: 'ICAO',
      lat,
      lon
    })),
    vrps = VRP.map(([id, name, lat, lon]) => ({
      id,
      name,
      lat,
      lon
    })),
    at = id => {
      const p = pts.find(x => x.id === id);
      return {
        id,
        lat: p.lat,
        lon: p.lon
      };
    },
    segs = Object.entries(AWY).flatMap(([route, ids]) => ids.slice(1).map((b, i) => ({
      route,
      a: at(ids[i]),
      b: at(b),
      dir: 'FB'
    }))),
    kinds = [
      ['aerodrome', ads],
      ['navaid', navs],
      ['point', pts],
      ['vrp', vrps]
    ],
    select = list => async q => list.filter(p => inBox(p, boxOf(q))),
      db = {
        aerodromes: select(ads),
        navaids: select(navs),
        points: select(pts),
        vrp: select(vrps),
        airways: async q => segs.filter(s => inBox(s.a, boxOf(q)) || inBox(s.b, boxOf(q))),
        coordsAll: async id => kinds.flatMap(([kind, list]) => list.filter(x => x.id === String(id).toUpperCase()).map(item => ({
          kind,
          item
        }))),
        coords: async id => {
          const x = (await db.coordsAll(id))[0];
          return x ? {
            lat: x.item.lat,
            lon: x.item.lon,
            name: x.item.name || x.item.id,
            kind: x.kind
          } : null;
        },
        magVar: async () => 2,
        cities: async ({
          prefix = ''
        } = {}) => TOWNS.filter(([name]) => name.toUpperCase().startsWith(prefix.toUpperCase())).map(([name, lat, lon]) => ({
          name,
          lat,
          lon
        })),
        state: () => ({
          state: 'ready'
        }),
        find: async text => {
          const q = String(text || '').toUpperCase();
          return kinds.flatMap(([kind, list]) => list.filter(x => x.id.startsWith(q) || String(x.name || '').toUpperCase().includes(q))
            .map(x => ({
              kind,
              code: x.id,
              name: x.name || x.id,
              lat: x.lat,
              lon: x.lon
            })));
        }
      };
  return db;
}

// ---------------------------------------------------------------- the real base, through the public interface of the suite
/** Where the first aerodromes are read from, before any departure is known (the same box as mainland France). */
export const HOME_BOX = [-5.5, 41, 10, 51.5];

/** The real base when this device has one (its scripts loaded by the page), else the invented one. */
export async function loadBase({
  invented = false
} = {}) {
  if (!invented && window.AeroDB) {
    try {
      const db = window.AeroDB.create({
        // the folder that holds data/: given from here, the default would be worked out from the page's own depth
        reader: window.AeroDB.fetchReader({
          root: new URL('../../../', import.meta.url).href
        })
      });
      if ((await db.aerodromes({
          bbox: HOME_BOX
        })).length) return {
        db,
        real: true
      };
    } catch (e) {
      console.warn('route helper: aeronautical base not readable', e);
    }
  }
  return {
    db: inventedBase(),
    real: false
  };
}

// ---------------------------------------------------------------- what is near a point, in memory
const NAV_KINDS = ['VOR', 'TACAN', 'DME', 'NDB']; // an ILS or a localiser is never a route point

/** Everything a route can name around `center` (null: the aerodromes of the home box only). Read once per gesture, then the
 *  typing only filters these lists. */
export async function poolAround(db, center, radiusNm = 250) {
  const q = center ? {
      lat: center.lat,
      lon: center.lon,
      radiusNm
    } : {
      bbox: HOME_BOX
    },
    [ads, navs, pts, vrps, segs] = await Promise.all([db.aerodromes(q), center ? db.navaids(q) : [], center ? db.points(q) : [],
      center ? db.vrp(q) : [], center ? db.airways(q) : []
    ]),
    places = [];
  for (const x of ads)
    if (/^[A-Z]{4}$/.test(x.icao || '')) places.push({
      kind: 'ad',
      id: x.icao,
      name: x.name || '',
      sub: 'AD',
      lat: +x.lat,
      lon: +x.lon
    });
  // one beacon per identifier and place: a VOR before the DME or the TACAN that shares its name
  for (const k of NAV_KINDS)
    for (const x of navs)
      if (x.kind === k && x.id && !places.some(p => p.kind === 'navaid' && p.id === x.id && gcNm(p, x) < 3)) places.push({
        kind: 'navaid',
        id: x.id,
        name: x.name || '',
        sub: k,
        lat: +x.lat,
        lon: +x.lon
      });
  for (const x of pts)
    if (x.id) places.push({
      kind: 'point',
      id: x.id,
      name: '',
      sub: x.type || '',
      lat: +x.lat,
      lon: +x.lon
    });
  for (const x of vrps)
    if (x.id) places.push({
      kind: 'vrp',
      id: x.id,
      name: x.name || '',
      sub: '',
      lat: +x.lat,
      lon: +x.lon
    });
  // two zones may publish the same place: listed once
  const seen = new Set();
  return {
    places: places.filter(p => {
      const key = `${p.kind}|${p.id}|${p.lat.toFixed(2)}|${p.lon.toFixed(2)}`;
      return !seen.has(key) && seen.add(key);
    }),
    segs
  };
}

/** The towns of that name (hyphens typed or not), as places: those within 600 NM of the last point (else of the middle of the
 *  home box) first, the most populous first: the letters give the large town of that name, not the nearest hamlet. */
export async function townsNamed(db, query, here) {
  const q = String(query || '').trim(),
    forms = [...new Set([q, q.replace(/\s+/g, '-'), q.replace(/-/g, ' ')])],
    lists = await Promise.all(forms.map(prefix => db.cities({
      prefix,
      n: 300
    }))),
    from = here || {
      lat: (HOME_BOX[1] + HOME_BOX[3]) / 2,
      lon: (HOME_BOX[0] + HOME_BOX[2]) / 2
    };
  const near = c => gcNm(from, {
    lat: +c.lat,
    lon: +c.lon
  }) < 600 ? 0 : 1;
  return [...new Set(lists.flat())].sort((a, b) => near(a) - near(b) || (b.population || 0) - (a.population || 0)).map(c => ({
    kind: 'city',
    id: String(c.name),
    name: String(c.name),
    sub: '',
    lat: +c.lat,
    lon: +c.lon
  })).slice(0, 60);
}

/** The pool with every place of a quoted name: the whole base is asked, hyphens typed or not. */
export async function withNamed(db, pool, q) {
  const found = await Promise.all([...new Set([q, q.replace(/ /g, '-')])].map(x => db.find(x, 30))),
    more = found.flat().map(placeOfFound).filter(x => x && !pool.places.some(y => y.id === x.id));
  return {
    ...pool,
    places: [...pool.places, ...new Map(more.map(x => [`${x.kind}|${x.id}`, x])).values()]
  };
}

/** A find() answer as a place (a town is not one). */
export function placeOfFound(x) {
  const kind = x?.kind === 'aerodrome' ? 'ad' : ['navaid', 'point', 'vrp'].includes(x?.kind) ? x.kind : null;
  if (!kind || !x.code || !Number.isFinite(+x.lat)) return null;
  if (kind === 'ad' && !/^[A-Z]{4}$/.test(x.code)) return null;
  return {
    kind,
    id: String(x.code),
    name: x.name && x.name !== x.code ? String(x.name) : '',
    sub: '',
    lat: +x.lat,
    lon: +x.lon
  };
}
