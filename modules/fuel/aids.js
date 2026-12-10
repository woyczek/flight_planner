// Fuel and Map — the block « Aides radio », ONE component (SOG-0200 at the Départ step of Fuel; SOG-0843 L1 in the flight panel of the
// Map, the ergonomist's decision of 7 Dec 2026: « le bloc de l'étape Départ, UN composant partagé »). What an aid is (its kinds, its
// frequency, its position), which aids serve the route, which ones are nearest, and the ILS of the chosen approach: read here once, for
// both screens. Reads aerodb only through the functions it is given (navaids, navaidsOf); writes nothing. The base is untrusted input:
// every field is checked, nothing is invented (an aid without a readable frequency or position is left out).
import {
  gcNm,
  rhumbCourse
} from '../../frame/lib/geo.js';
import {
  arincApp,
  rwNum
} from '../../frame/lib/procedures.js';

/** The kinds of the guiding aids (VOR / DME family; an NDB gives its frequency in kHz and is not in the block). */
export const AID_KINDS = /^(VOR|VORDME|VOR-DME|DME|TACAN|VORTAC)$/i;
const FREQ = /^\d{3}\.\d{1,3}$/,
  ID = /^[A-Z0-9]{1,5}$/;
/** Nearest aids: at most NEAR_MAX, within NEAR_NM of the position (the ergonomist: « cinq aides proches au plus »). */
export const NEAR_MAX = 5,
  NEAR_NM = 100;

/** SOG-0906 : the words of the blocks of Fuel's « Aides radio » (the ergonomist, 10 Dec: each block says its rule; the Map's own phrase,
 *  « Les plus proches du prochain point. », is the same words). */
export const TX = {
  nearDep: ['Les plus proches du départ.', 'The nearest to the departure.', 'Die nächsten zum Abflugort.',
    'Las más cercanas a la salida.'
  ],
  nearNext: ['Les plus proches du prochain point.', 'The nearest to the next point.', 'Die nächsten zum nächsten Punkt.',
    'Las más cercanas al próximo punto.'
  ],
  onRoute: ['Sur la route ({n})', 'On the route ({n})', 'Auf der Route ({n})', 'En la ruta ({n})'],
  leg: ['{a} → {b}', '{a} → {b}', '{a} → {b}', '{a} → {b}']
};

/** The kind of an aid as a line shows it: VORDME of the base written « VOR-DME » (the validated mock-up of SOG-0843), the others as they are. */
export const kindText = k => String(k || '').toUpperCase() === 'VORDME' ? 'VOR-DME' : String(k || '');

/** A position { lat, lon } in the globe, or null. */
const posOf = p => p && Number.isFinite(+p.lat) && Number.isFinite(+p.lon) && Math.abs(+p.lat) <= 90 && Math.abs(+p.lon) <= 180 ? {
  lat: +p.lat,
  lon: +p.lon
} : null;

/** A guiding aid of the base, checked: { id, kind, freq, lat, lon } (id in capitals, 5 signs at most; kind 8), or null. */
export function aidOf(x) {
  const id = String(x?.id ?? '').trim().toUpperCase(),
    kind = String(x?.kind ?? '').trim().toUpperCase(),
    freq = String(x?.freq ?? '').trim(),
    p = posOf(x);
  return ID.test(id) && AID_KINDS.test(kind) && FREQ.test(freq) && p ? {
    id,
    kind: kind.slice(0, 8),
    freq,
    ...p
  } : null;
}

/** The VOR / DME of the route, in the order of the flight (SOG-0200): for each point between the two ends, the aid of the same name at
 *  1.5 NM at most (a namesake further away is not the aid of this point); { ...aid, a, b } where a and b are the ids of the points around
 *  it (the leg where it serves). navaids: aerodb's navaids(q). [] without the function or with fewer than three placed points. */
export async function routeAids(points, navaids) {
  const pts = (points || []).filter(p => posOf(p));
  if (typeof navaids !== 'function' || pts.length < 3) return [];
  const list = await Promise.all(pts.slice(1, -1).map((p, i) => Promise.resolve().then(() => navaids({
    lat: +p.lat,
    lon: +p.lon,
    radiusNm: 5
  })).then(l => {
    const k = String(p.id || '').toUpperCase(),
      n = (Array.isArray(l) ? l : []).map(aidOf).find(x => x && x.id === k && gcNm(p, x) <= 1.5);
    return n ? {
      ...n,
      a: String(pts[i].id || ''),
      b: String(pts[i + 2].id || '')
    } : null;
  }, () => null)));
  return list.filter(Boolean);
}

/** The guiding aids of the base around a position, checked (aidOf), within radiusNm (NEAR_NM by default): read once for a place, then
 *  sorted at each drawing by nearestOf. [] without a position or without the function. */
export async function aidsAround(from, navaids, radiusNm = NEAR_NM) {
  const o = posOf(from);
  if (!o || typeof navaids !== 'function') return [];
  const l = await Promise.resolve().then(() => navaids({
    ...o,
    radiusNm
  })).catch(() => []);
  return (Array.isArray(l) ? l : []).map(aidOf).filter(Boolean);
}

/** The nearest of these aids to a position (SOG-0843: the real position, else the next point): at most NEAR_MAX within NEAR_NM, nearest
 *  first, each once (same id and frequency); { ...aid, nm, brg } — distance (NM, great circle) and bearing (true, whole degrees, 0 to 359)
 *  from the position to the aid. [] without a position. */
export function nearestOf(from, aids) {
  const o = posOf(from),
    seen = new Set();
  if (!o) return [];
  return (aids || []).map(a => ({
      ...a,
      nm: gcNm(o, a)
    })).filter(a => Number.isFinite(a.nm) && a.nm <= NEAR_NM).sort((a, b) => a.nm - b.nm || (a.id < b.id ? -1 : 1))
    .filter(a => !seen.has(`${a.id}|${a.freq}`) && seen.add(`${a.id}|${a.freq}`)).slice(0, NEAR_MAX).map(a => ({
      ...a,
      brg: Math.round(rhumbCourse(o, a)) % 360
    }));
}

/** SOG-0906 (the ergonomist, 10 Dec: « même fonction que la Carte, pas une seconde ») : the aids around a position and the ILS of the
 *  chosen approach, read together — the one reading of the Map's follow-up and of Fuel's step Departure. A : aerodb (navaids, navaidsOf);
 *  arr, kind : approachIls (none: ils null). The radius read passes the one of the sort: a position moving in the same tenth of a degree
 *  keeps the aids of the edge. → { list, ils }. */
export async function aidsAt(from, A, arr = '', kind = null) {
  const [list, ils] = await Promise.all([aidsAround(from, A?.navaids?.bind(A), NEAR_NM + 15), approachIls(arr, kind, A?.navaidsOf?.bind(
    A))]);
  return {
    list,
    ils
  };
}

/** SOG-0906 : a reader of the nearest aids that reads the base again only when the place changes by a tenth of a degree: read(from) →
 *  nearestOf(from) once the base has answered, null while it reads (then ready() is called), [] without a position. */
export function nearReader(A, ready) {
  let key = '',
    list = null;
  return from => {
    const o = posOf(from);
    if (!o) return [];
    const k = `${o.lat.toFixed(1)},${o.lon.toFixed(1)}`;
    if (k !== key) {
      key = k;
      list = null;
      aidsAt(o, A).then(r => {
        if (key !== k) return;
        list = r.list;
        ready();
      }, () => {});
    }
    return list ? nearestOf(o, list) : null;
  };
}

/** SOG-0906 : the VOR / DME of the route (routeAids), read once per route — a key of the ids and positions of its points — then ready()
 *  is called: read(points) → the list, null while it reads. */
export function routeReader(A, ready) {
  let key = null,
    list = null;
  return points => {
    const pts = (points || []).filter(p => posOf(p)),
      k = pts.map(p => `${p.id}@${(+p.lat).toFixed(3)},${(+p.lon).toFixed(3)}`).join(' ');
    if (k !== key) {
      key = k;
      list = null;
      routeAids(pts, A?.navaids?.bind(A)).then(l => {
        if (key !== k) return;
        list = l;
        ready();
      }, () => {});
    }
    return list;
  };
}

/** SOG-0906 (A, the ergonomist, 10 Dec) : the block « Aides radio » of Fuel's step Departure — the ILS of the chosen approach first
 *  (ils : its HTML, made by the procedures), then the nearest under the sentence of their rule (`next` : from the next point of a started
 *  flight, else from the departure), then the VOR / DME of the route folded under « Sur la route ». « Aucune aide radio en base » only when
 *  the base has none at all there (none : its row of words); '' while a reading is pending (near or route null). The rows of the nearest
 *  carry data-aidnear, those of the route data-aid. h : { tt, esc, fold }. */
export function fuelHtml({
  ils,
  near,
  next,
  route,
  none
}, h) {
  const {
    tt,
    esc,
    fold
  } = h,
  nearH = near?.length ? `<p class="f-muted" data-aidsrule>${esc(tt(next ? TX.nearNext : TX.nearDep))}</p><ul class="fu-aidlist" data-aidsnear>${near.map(x => `<li data-aidnear="${esc(x.id)}"><b>${esc(x.id)}</b> ${esc(kindText(x.kind))} ${esc(x.freq)} <span class="f-muted">${String(x.brg).padStart(3, '0')}° · ${Math.round(x.nm)} NM</span></li>`).join('')}</ul>` : '',
    routeH = route?.length ? fold({
      cls: 'fu-aidsroute',
      attrs: {
        'data-aidsroute': true
      },
      title: tt(TX.onRoute, {
        n: route.length
      }),
      body: `<ul class="fu-aidlist">${route.map(v => `<li data-aid="${esc(v.id)}"><b>${esc(v.id)}</b> ${esc(v.kind)} ${esc(v.freq)} <span class="f-muted">${esc(tt(TX.leg, v))}</span></li>`).join('')}</ul>`
    }) : '';
  if (ils || nearH || routeH) return `${ils ? `<p class="fu-aidils" data-aidils><b>${ils}</b></p>` : ''}${nearH}${routeH}`;
  return near === null || route === null ? '' : `<p class="f-muted" data-aidsnone>${esc(tt(none))}</p>`;
}

/** The type and the runway of the chosen approach when it is an ILS or a LOC: its ARINC name (I31R, L13) or, chosen by its chart, the
 *  title of the chart (« ILS … ») and its runway; null otherwise (an RNAV, a VOR approach: no ILS line). */
export function ilsKindOf(app, appChart) {
  const t = app ? /^([IL])(\d{2}[LRC]?)/.exec(arincApp(app)) : null;
  if (t) return {
    kind: t[1] === 'I' ? 'ILS' : 'LOC',
    rwy: t[2]
  };
  const c = appChart && typeof appChart === 'object' && typeof appChart.name === 'string' ? /^(ILS|LOC)\b/i.exec(appChart.name.trim()) :
    null,
    rwy = c ? rwNum(appChart.runway) : '';
  return c && rwy ? {
    kind: c[1].toUpperCase(),
    rwy
  } : null;
}

/** The ILS (or LOC) of the chosen approach at the arrival, read in the base of its zone (aerodb's navaidsOf): { id, kind, rwy, freq, ad,
 *  lat, lon }, or null — no ILS / LOC approach, or no such aid in the base for this runway (nothing invented). */
export async function approachIls(icao, kind, navaidsOf) {
  const ad = String(icao || '').trim().toUpperCase();
  if (!kind || !/^[A-Z0-9]{4}$/.test(ad) || typeof navaidsOf !== 'function') return null;
  const l = await Promise.resolve().then(() => navaidsOf(ad)).catch(() => []),
    x = (Array.isArray(l) ? l : []).find(n => n && String(n.rwy || '') === kind.rwy && ID.test(String(n.id || '')) && FREQ.test(String(n
      .freq || '')) && posOf(n));
  return x ? {
    id: String(x.id),
    kind: kind.kind,
    rwy: kind.rwy,
    freq: String(x.freq),
    ad,
    lat: +x.lat,
    lon: +x.lon
  } : null;
}
