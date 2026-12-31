// V3 fuel — SOG-1005, the route helper: what a route can name around a point, from the aeronautical base of the device (the
// AeroDB service of the screen; nothing else is asked, no network of its own). Read on a gesture and kept in memory: typing
// only filters these lists.
// Interface:
//   createNear(aerodb) -> {
//     around(center)          -> { places: [{ kind: 'ad'|'navaid'|'point'|'vrp', id, name, sub, lat, lon }], segs }
//     withNamed(pool, query, live) -> the pool with the places of that name, from the whole base; one reading at a time,
//                                and none for a word already typed over (`live()` false: the pool as it is)
//     withTowns(pool, query, here, live) -> the pool with `towns`: the communes whose name begins so (the town point of the
//                                base, GeoNames), those around `here` first, then the most populous; in turn with the above
//     magVar(point)           -> degrees, 0 when the base does not say
//   }
import {
  gcNm
} from '../../frame/lib/geo.js';

/** How far around the previous point the places are read. */
export const RADIUS_NM = 250;
const NAV_KINDS = ['VOR', 'TACAN', 'DME', 'NDB']; // an ILS or a localiser is never a route point
/** A commune this close to the point before comes before a larger one farther away. */
const TOWNS_NM = 600;
/** Lists kept: the last points a route went through. */
const KEPT = 8;

const coded = x => Number.isFinite(+x.lat) && Number.isFinite(+x.lon);
const place = (kind, id, name, sub, x) => ({
  kind,
  id: String(id),
  name: name && name !== id ? String(name) : '',
  sub: sub || '',
  lat: +x.lat,
  lon: +x.lon
});

/** A find() answer as a place (a town is not one). */
function placeOfFound(x) {
  const kind = x?.kind === 'aerodrome' ? 'ad' : ['navaid', 'point', 'vrp'].includes(x?.kind) ? x.kind : null;
  if (!kind || !x.code || !coded(x) || kind === 'ad' && !/^[A-Z]{4}$/.test(x.code)) return null;
  return place(kind, x.code, x.name, '', x);
}

/** The places of the five kinds, each published place once. */
function placesOf(ads, navs, pts, vrps) {
  const places = ads.filter(x => /^[A-Z]{4}$/.test(x.icao || '') && coded(x)).map(x => place('ad', x.icao, x.name, 'AD', x));
  // one beacon per identifier and place: a VOR before the DME or the TACAN that shares its name
  for (const k of NAV_KINDS)
    for (const x of navs)
      if (x.kind === k && x.id && coded(x) && !places.some(p => p.kind === 'navaid' && p.id === x.id && gcNm(p, x) < 3))
        places.push(place('navaid', x.id, x.name, k, x));
  for (const x of pts)
    if (x.id && coded(x)) places.push(place('point', x.id, '', x.type, x));
  for (const x of vrps)
    if ((x.id || x.code) && coded(x)) places.push(place('vrp', x.id || x.code, x.name, '', x));
  // two zones may publish the same place
  const seen = new Set();
  return places.filter(p => {
    const key = `${p.kind}|${p.id}|${p.lat.toFixed(2)}|${p.lon.toFixed(2)}`;
    return !seen.has(key) && seen.add(key);
  });
}

export function createNear(aerodb) {
  const kept = new Map();
  // a kind the base cannot give (no base on the device, a zone not read) is an empty list, never an error on a keystroke
  const ask = (name, ...args) => Promise.resolve().then(() => aerodb?.[name]?.(...args)).then(r => r || []).catch(() => []);

  // the readings by name wait for one another: a zone still arriving would otherwise pile one up per keystroke
  let reading = Promise.resolve();
  const inTurn = (live, run) => {
    const mine = reading.then(() => live() ? run() : []);
    reading = mine.catch(() => {});
    return mine;
  };

  async function read(center) {
    const q = {
        lat: center.lat,
        lon: center.lon,
        radiusNm: RADIUS_NM
      },
      [ads, navs, pts, vrps, segs] = await Promise.all(['aerodromes', 'navaids', 'points', 'vrp', 'airways'].map(k => ask(k, q)));
    return {
      places: placesOf(ads, navs, pts, vrps),
      segs
    };
  }

  return {
    around(center) {
      if (!center) return Promise.resolve({
        places: [],
        segs: []
      });
      const key = `${Math.round(center.lat * 2)},${Math.round(center.lon * 2)}`;
      let got = kept.get(key);
      if (!got) {
        got = read(center);
        kept.set(key, got);
        if (kept.size > KEPT) kept.delete(kept.keys().next().value);
        // an empty answer is not kept: the base may still be arriving
        got.then(p => p.places.length || kept.delete(key));
      }
      return got;
    },
    async withNamed(pool, query, live = () => true) {
      const forms = [...new Set([query, query.replace(/ /g, '-')])],
        found = await inTurn(live, () => Promise.all(forms.map(x => ask('find', x, 30)))),
        more = found.flat().map(placeOfFound).filter(x => x && !pool.places.some(p => p.kind === x.kind && p.id === x.id));
      return {
        ...pool,
        places: [...pool.places, ...new Map(more.map(x => [`${x.kind}|${x.id}`, x])).values()]
      };
    },
    async withTowns(pool, query, here, live = () => true) {
      const forms = [...new Set([query, query.replace(/ /g, '-')])],
        lists = await inTurn(live, () => Promise.all(forms.map(prefix => ask('cities', {
          prefix,
          n: 200
        })))),
        away = c => here && gcNm(here, {
          lat: +c.lat,
          lon: +c.lon
        }) < TOWNS_NM ? 0 : 1,
        towns = [...new Set(lists.flat())].filter(c => c.name && coded(c))
        .sort((a, b) => away(a) - away(b) || (b.population || 0) - (a.population || 0))
        .slice(0, 60).map(c => place('city', c.name, '', '', c));
      return {
        ...pool,
        towns
      };
    },
    async magVar(point) {
      if (!point) return 0;
      return await Promise.resolve().then(() => aerodb?.magVar?.(point.lat, point.lon)).catch(() => 0) || 0;
    }
  };
}
