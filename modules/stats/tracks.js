// V3 stats — the tracks of the flights measured by the Fuel Phase Monitor (SOG-0993): one track per flight from the journal's 15 s
// windows, as points { lat, lon, alt }, for the map of My flights and the vertical profile of the chosen one. Pure: no DOM, no
// storage, no network. The journal is read by phases.js (parseWindows) and its per-flight figures are flights() of phases.js; this
// file only adds the points. The text is an untrusted input: every bound is a named constant, and what is left out is counted.
//
// API:
//   tracksOf(rows) → { tracks, dropped } : the flights that were airborne, the most recent first, TRACK_LIMITS.flights at most
//     (dropped: how many older ones were left out). A track: { id, reg, key (registration without dash or space, '' unknown), icao,
//     startUtc, endUtc, minutes, topFt (null: no altitude), segments: [[{ lat, lon, alt }]], box: { s, n, w, e }, cut (true when
//     some of its jumps were left out) }. The longitude of a flight is continuous (it may pass 180).
//   filesFor(files, since) → { names, left } : the journals of a folder to read for a period, the newest month first
//     (FuelPhaseMonitor_v0.4_YYYY-MM.csv[.gz]; a name without a month is read), TRACK_LIMITS.files at most.
//   periodStart(period, now) → 'YYYY-MM-DD' | '' : the first day of '7d', '30d', 'year'; '' for 'all'.
//   aircraftOf(tracks) → [{ key, reg, count }] by registration ('' : the flights without a registration, last).
//   selectTracks(tracks, { key, since, bounds }) → tracks : key null every aircraft; since 'YYYY-MM-DD' ('' every date); bounds
//     { s, n, w, e } keeps the tracks with a line across the frame.
//   bandOf(altFt) → 0..3 (ALTITUDE_BANDS), -1 without an altitude.
//   coupeOf(track) → { points: [{ lat, lon }], path: [{ nm, ft }] } | null : what MapsProfile.build takes to draw the measured
//     altitude along the flight (the jumps of a track are joined).
//   A track kept with a mission report (measured.track), so that it is read on every device: a list of PIECES
//   [[[lat, lon, altFt | null]]], with no time per point and no file name.
//   keepTrack(track) → pieces | null : TRACK_LIMITS.kept points in all at most, 4 decimals, the holes, the two ends of the flight
//     and its highest point kept; null when it cannot be kept whole. The closed reader of a report is flightlog's.
//   keptTracks([{ flightId, registration, icao, startUtc, endUtc, minutes, track }]) → tracks of the same shape as tracksOf, with
//     kept: true. `track` is what that reader gave: taken as it is.
//   mergeTracks(journal, kept) → { tracks, dropped } : one track per flight — the journal's, finer, wins; the registration the
//     report names wins over the simulator's.
import {
  flights
} from './phases.js';
import {
  normReg
} from '../aircraft/registry_read.js';
import {
  rhumbNm
} from '../../frame/lib/geo.js';

export const TRACK_LIMITS = Object.freeze({
  flights: 200, // tracks kept, the most recent
  points: 500, // points of one track once simplified
  windows: 4000, // points of one flight given to the simplification (beyond: one in n inside each segment)
  files: 24, // journals read at once (two years of monthly files)
  gapNm: 2, // two windows further apart than this are two segments, never one straight line
  maxKt: 2400, // inside one window the line holds up to this speed (the recorder itself cuts a flight at 1 200 m/s)...
  windowSec: 20, // ...over the duration of the window, this much at most (it writes 15 s ones)
  tolNm: 0.1, // a point closer than this to the line drawn so far adds nothing
  ftPerNm: 2000, // altitude weighed against distance in the simplification (0.1 NM ~ 200 ft)
  kept: 100 // points of one track kept with a mission report (about 3 kB), in 49 pieces at most
});
export const ALTITUDE_BANDS = Object.freeze([3000, 10000, 20000]);
const AIRBORNE = new Set(['TAKEOFF', 'CLIMB', 'CRUISE', 'DESCENT', 'APPROACH']);

const num = v => v === undefined || v === null || String(v).trim() === '' ? null : Number.isFinite(Number(v)) ? Number(v) : null;
const altOf = v => {
  const n = num(v);
  return n !== null && n > -2000 && n < 100000 ? Math.round(n) : null;
};

/** A position of a window, or null: both numbers, in range, and not the (0, 0) of a simulator that has no position yet. */
function posOf(lat, lon, alt) {
  const a = num(lat),
    o = num(lon);
  if (a === null || o === null || Math.abs(a) > 90 || Math.abs(o) > 180 || a === 0 && o === 0) return null;
  return {
    lat: a,
    lon: o,
    alt: altOf(alt)
  };
}

/** A longitude continuous with the one before (it may pass 180), to 0.1 m. */
const after = (last, lon) => Math.round((last + ((lon - last) % 360 + 540) % 360 - 180) * 1e6) / 1e6;

/** The distance in NM between two positions whose longitudes are continuous (flat earth: enough for a gap of a few NM). */
const nearNm = (a, b) => Math.hypot((b.lat - a.lat) * 60, (b.lon - a.lon) * 60 * Math.cos((a.lat + b.lat) / 2 * Math.PI / 180));

/** The segments of one flight's windows, in time order: start and end of each, a new segment after a hole. Two windows that follow
 *  each other share their position; a fast aircraft covers more than gapNm INSIDE one window, which is no hole. */
function segmentsOf(list) {
  const segs = [];
  let cur = null,
    last = null;
  const add = (p, reach) => {
    if (last) p.lon = after(last.lon, p.lon);
    if (!last || nearNm(last, p) > reach) segs.push(cur = [p]);
    else if (p.lat !== last.lat || p.lon !== last.lon || p.alt !== last.alt) cur.push(p);
    last = p;
  };
  for (const r of list) {
    const a = posOf(r.start_lat, r.start_lon, r.start_altitude_msl_ft),
      b = posOf(r.end_lat, r.end_lon, r.end_altitude_msl_ft),
      sec = Math.min(TRACK_LIMITS.windowSec, Math.max(0, num(r.duration_sec) ?? 0));
    if (a) add(a, TRACK_LIMITS.gapNm);
    if (b) add(b, a ? Math.max(TRACK_LIMITS.gapNm, TRACK_LIMITS.maxKt * sec / 3600) : TRACK_LIMITS.gapNm);
  }
  return segs.filter(s => s.length > 1);
}

/** A very long flight: one point in n inside each segment, its two ends kept — after the holes are found, never before. */
function sample(segs) {
  const n = Math.ceil(segs.reduce((sum, s) => sum + s.length, 0) / TRACK_LIMITS.windows);
  return n > 1 ? segs.map(s => s.filter((_, i) => i % n === 0 || i === s.length - 1)) : segs;
}

/** The altitudes a journal did not write are taken from the neighbour, within a segment then within the flight. */
function fillAlt(segs) {
  let known = null;
  for (const s of segs)
    for (const p of s) {
      if (p.alt === null) p.alt = known;
      else known = p.alt;
    }
  known = null;
  for (let i = segs.length - 1; i >= 0; i--)
    for (let j = segs[i].length - 1; j >= 0; j--) {
      const p = segs[i][j];
      if (p.alt === null) p.alt = known;
      else known = p.alt;
    }
}

/** A piece as (east, north, weighed altitude) in NM. */
function cube(seg) {
  const k = Math.cos(seg[0].lat * Math.PI / 180);
  return seg.map(p => [p.lon * 60 * k, p.lat * 60, (p.alt || 0) / TRACK_LIMITS.ftPerNm]);
}

/** Between a and b, the point farthest from the line a-b: [its index, the squared distance]. */
function farthest(x, a, b) {
  const d = [x[b][0] - x[a][0], x[b][1] - x[a][1], x[b][2] - x[a][2]],
    len = d[0] ** 2 + d[1] ** 2 + d[2] ** 2;
  let far = -1,
    best = 0;
  for (let i = a + 1; i < b; i++) {
    const v = [x[i][0] - x[a][0], x[i][1] - x[a][1], x[i][2] - x[a][2]],
      t = len ? Math.max(0, Math.min(1, (v[0] * d[0] + v[1] * d[1] + v[2] * d[2]) / len)) : 0,
      e = (v[0] - t * d[0]) ** 2 + (v[1] - t * d[1]) ** 2 + (v[2] - t * d[2]) ** 2;
    if (e > best) {
      best = e;
      far = i;
    }
  }
  return [far, best];
}

/** As many pieces as `max` points can hold: two ends each, and the highest point. */
const piecesFor = max => Math.floor((max - 1) / 2);

/** The pieces brought to `max` points: the two ends of each and the highest point of all, then, one at a time, the point farthest
 *  from the line drawn so far, while one is further than TRACK_LIMITS.tolNm. */
function reduce(segs, max) {
  const xs = segs.map(cube),
    keep = segs.map(s => new Set([0, s.length - 1])),
    open = [],
    look = (j, a, b) => {
      const [i, e] = farthest(xs[j], a, b);
      if (e > TRACK_LIMITS.tolNm ** 2) open.push({
        j,
        a,
        b,
        i,
        e
      });
    };
  let top = null;
  segs.forEach((s, j) => s.forEach((p, i) => {
    if (p.alt !== null && (!top || p.alt > top.alt)) top = {
      alt: p.alt,
      j,
      i
    };
  }));
  if (top) keep[top.j].add(top.i);
  keep.forEach((k, j) => {
    const at = [...k].sort((a, b) => a - b);
    at.slice(1).forEach((b, n) => look(j, at[n], b));
  });
  for (let count = keep.reduce((n, k) => n + k.size, 0); count < max && open.length; count++) {
    let m = 0;
    for (let n = 1; n < open.length; n++)
      if (open[n].e > open[m].e) m = n;
    const {
      j,
      a,
      b,
      i
    } = open[m], last = open.pop();
    if (m < open.length) open[m] = last;
    keep[j].add(i);
    look(j, a, i);
    look(j, i, b);
  }
  return segs.map((s, j) => s.filter((_, i) => keep[j].has(i)));
}

/** The segments brought under TRACK_LIMITS.points; too many jumps are left out (cut). */
function fit(segs) {
  const cut = segs.length > piecesFor(TRACK_LIMITS.points);
  return {
    segments: reduce(cut ? segs.slice(0, piecesFor(TRACK_LIMITS.points)) : segs, TRACK_LIMITS.points),
    cut
  };
}

/** One track from the windows of one flight; null when it never flew or has no line to draw. */
function trackOf(list) {
  const segs = sample(segmentsOf(list));
  if (!segs.length) return null;
  const f = flights(list)[0];
  if (!f) return null;
  fillAlt(segs);
  return {
    id: f.flightId,
    reg: f.registration,
    key: normReg(f.registration),
    icao: f.icao,
    startUtc: f.startUtc,
    endUtc: f.endUtc,
    minutes: f.minutes,
    ...figures(segs),
    ...fit(segs)
  };
}

/** The highest altitude and the frame of a track's segments. */
function figures(segs) {
  let topFt = null;
  const box = {
    s: Infinity,
    n: -Infinity,
    w: Infinity,
    e: -Infinity
  };
  for (const s of segs)
    for (const p of s) {
      if (p.alt !== null && (topFt === null || p.alt > topFt)) topFt = p.alt;
      box.s = Math.min(box.s, p.lat);
      box.n = Math.max(box.n, p.lat);
      box.w = Math.min(box.w, p.lon);
      box.e = Math.max(box.e, p.lon);
    }
  return {
    topFt,
    box
  };
}

export function keepTrack(track) {
  const all = track?.segments || [];
  if (!all.length || track.cut || all.length > piecesFor(TRACK_LIMITS.kept)) return null; // never a part kept as the whole
  const four = v => Math.round(v * 1e4) / 1e4;
  return reduce(all, TRACK_LIMITS.kept).map(s => s.map(p => [four(p.lat), four((p.lon % 360 + 540) % 360 - 180), p.alt]));
}

export function keptTracks(entries) {
  const text = (v, n) => typeof v === 'string' ? v.replace(/[\u0000-\u001f\u007f]/g, ' ').trim().slice(0, n) : '',
    iso = v => typeof v === 'string' && v.length <= 40 && Number.isFinite(Date.parse(v)) ? new Date(Date.parse(v)).toISOString() : null,
    seen = new Set(),
    out = [];
  for (const e of entries || []) {
    const id = text(e?.flightId, 80),
      pieces = e?.track;
    if (!id || !pieces?.length) continue;
    const reg = text(e.registration, 12).toUpperCase(),
      key = normReg(reg);
    if (seen.has(`${id}|${key}`)) continue; // one report met twice
    seen.add(`${id}|${key}`);
    let last = null;
    const segments = pieces.map(line => line.map(([lat, lon, alt]) => ({
      lat,
      lon: last = last === null ? lon : after(last, lon),
      alt
    })));
    out.push({
      id,
      reg,
      key,
      icao: text(e.icao, 8).toUpperCase(),
      by: text(e.by, 8).toUpperCase(), // the trigram of who wrote the report
      startUtc: iso(e.startUtc),
      endUtc: iso(e.endUtc),
      minutes: Number.isFinite(e.minutes) && e.minutes >= 0 && e.minutes <= 1e5 ? Math.round(e.minutes) : 0,
      ...figures(segments),
      segments,
      cut: false,
      kept: true
    });
  }
  return out;
}

const recentFirst = (a, b) => String(b.startUtc || '').localeCompare(String(a.startUtc || ''));

export function mergeTracks(journal, kept) {
  const mine = new Map((kept || []).map(t => [t.id, t])),
    read = new Set((journal || []).map(t => t.id)),
    all = [
      ...(journal || []).map(t => {
        const k = mine.get(t.id);
        return k?.reg ? {
          ...t,
          reg: k.reg,
          key: k.key
        } : t;
      }),
      ...(kept || []).filter(t => !read.has(t.id))
    ].sort(recentFirst);
  return {
    tracks: all.slice(0, TRACK_LIMITS.flights),
    dropped: Math.max(0, all.length - TRACK_LIMITS.flights)
  };
}

export function tracksOf(rows) {
  const by = new Map();
  for (const r of rows || []) {
    if (!r?.flight_id) continue;
    let g = by.get(r.flight_id);
    if (!g) by.set(r.flight_id, g = {
      list: [],
      when: 0,
      airborne: false
    });
    const t = Date.parse(r.start_utc);
    if (t > g.when) g.when = t;
    if (AIRBORNE.has(String(r.phase).toUpperCase())) g.airborne = true;
    g.list.push(r);
  }
  const flown = [...by.values()].filter(g => g.airborne).sort((a, b) => b.when - a.when),
    tracks = [];
  let dropped = 0;
  for (const g of flown) {
    if (tracks.length >= TRACK_LIMITS.flights) {
      dropped++;
      continue;
    }
    g.list.sort((a, b) => (Date.parse(a.start_utc) || 0) - (Date.parse(b.start_utc) || 0));
    const t = trackOf(g.list);
    if (t) tracks.push(t);
  }
  tracks.sort(recentFirst);
  return {
    tracks,
    dropped
  };
}

export function filesFor(files, since = '') {
  const month = name => /(\d{4}-\d{2})(?:\.csv(?:\.gz)?)$/i.exec(name)?.[1] || '',
    wanted = (files || []).filter(f => /\.csv(\.gz)?$/i.test(f?.name || '')).filter(f => !since || !month(f.name) || month(f.name) >= since
      .slice(0, 7)).sort((a, b) => month(b.name).localeCompare(month(a.name)) || (b.mtime || 0) - (a.mtime || 0));
  return {
    names: wanted.slice(0, TRACK_LIMITS.files).map(f => f.name),
    left: Math.max(0, wanted.length - TRACK_LIMITS.files)
  };
}

export function periodStart(period, now = new Date()) {
  const days = {
    '7d': 7,
    '30d': 30
  } [period];
  if (days) return new Date(now.getTime() - days * 864e5).toISOString().slice(0, 10);
  return period === 'year' ? `${now.getUTCFullYear()}-01-01` : '';
}

export function aircraftOf(tracks) {
  const by = new Map();
  for (const t of tracks || []) {
    const a = by.get(t.key) || {
      key: t.key,
      reg: t.reg,
      count: 0
    };
    a.count++;
    by.set(t.key, a);
  }
  return [...by.values()].sort((a, b) => (a.key ? 0 : 1) - (b.key ? 0 : 1) || a.key.localeCompare(b.key));
}

/** Liang-Barsky: does the line a-b cross the frame? */
function crosses(a, b, box) {
  let t0 = 0,
    t1 = 1;
  const dx = b.lon - a.lon,
    dy = b.lat - a.lat;
  for (const [p, q] of [
      [-dx, a.lon - box.w],
      [dx, box.e - a.lon],
      [-dy, a.lat - box.s],
      [dy, box.n - a.lat]
    ]) {
    if (!p) {
      if (q < 0) return false;
      continue;
    }
    const t = q / p;
    if (p < 0) t0 = Math.max(t0, t);
    else t1 = Math.min(t1, t);
    if (t0 > t1) return false;
  }
  return true;
}

/** A track across the frame, the frame or the track written past 180 included. */
function inFrame(track, bounds) {
  return [-360, 0, 360].some(k => {
    const box = {
      ...bounds,
      w: bounds.w + k,
      e: bounds.e + k
    };
    if (track.box.n < box.s || track.box.s > box.n || track.box.e < box.w || track.box.w > box.e) return false;
    return track.segments.some(s => s.some((p, i) => i && crosses(s[i - 1], p, box)));
  });
}

export function selectTracks(tracks, {
  key = null,
  since = '',
  bounds = null
} = {}) {
  return (tracks || []).filter(t => (key === null || t.key === key) && (!since || String(t.startUtc || '').slice(0, 10) >= since) && (!
    bounds || inFrame(t, bounds)));
}

export const bandOf = ft => ft === null || ft === undefined ? -1 : ALTITUDE_BANDS.filter(b => ft >= b).length;

/** The pieces of the segment a-b, cut where the altitude crosses a band: [{ band, a, b }] ; an unknown end: one piece. */
export function bandPieces(a, b) {
  if (a.alt === null || b.alt === null) return [{
    band: bandOf(a.alt ?? b.alt),
    a,
    b
  }];
  const at = k => ({
      lat: a.lat + (b.lat - a.lat) * k,
      lon: a.lon + (b.lon - a.lon) * k,
      alt: a.alt + (b.alt - a.alt) * k
    }),
    cuts = ALTITUDE_BANDS.filter(ft => ft > Math.min(a.alt, b.alt) && ft < Math.max(a.alt, b.alt)).map(ft => (ft - a.alt) / (b.alt - a.alt))
    .sort((x, y) => x - y),
    pts = [a, ...cuts.map(at), b];
  return pts.slice(1).map((q, i) => ({
    band: bandOf((pts[i].alt + q.alt) / 2),
    a: pts[i],
    b: q
  }));
}

// The tilted view: a fixed camera (no perspective, straight lines stay straight), the heights magnified by a WHOLE factor of this list.
export const TILT = Object.freeze({
  pitch: 60, // degrees from the vertical
  rise: .33, // the share of the map height the highest point of the listed flights may rise
  floorFt: 1000, // a flight on the ground is not magnified without end
  factors: Object.freeze([1, 2, 3, 5, 8, 10, 15, 20, 30, 50, 80, 100])
});
const RAD = Math.PI / 180;
/** The compass bearing the tilted view looks to: across the longest track (a curtain seen end on is invisible), as near north up as
 *  that allows. */
export function tiltBearing(tracks) {
  let best = 0,
    az = 0;
  for (const t of tracks || [])
    for (const seg of t.segments)
      for (const p of seg) {
        const a = seg[0],
          dx = (p.lon - a.lon) * Math.cos(a.lat * RAD),
          dy = p.lat - a.lat,
          d = dx * dx + dy * dy;
        if (d > best) {
          best = d;
          az = Math.atan2(dx, dy) / RAD;
        }
      }
  const turn = a => ((a + 540) % 360) - 180;
  return [turn(az - 60), turn(az + 60), turn(az - 120), turn(az + 120)].sort((a, b) => Math.abs(a) - Math.abs(b))[0];
}

/** The geometry of the tilted view of `tracks` in a W × H frame. `plane(lat, lon)` is a north-up Mercator ({ x, y }, y down). It depends
 *  on the listed flights and on the frame, never on the chosen one (a tap does not move the view).
 *  → { bearing, times (whole), xy(lat, lon, ft) → { x, y, depth (the smaller, the farther) }, north: [x, y] unit } or null. */
export function tiltView(tracks, {
  W,
  H,
  plane,
  pad = {
    top: 56,
    bottom: 30,
    side: 34
  }
}) {
  const pts = (tracks || []).flatMap(t => t.segments.flat());
  if (!pts.length || !(W > 2 * pad.side) || !(H > pad.top + pad.bottom)) return null;
  const bearing = tiltBearing(tracks),
    cos = Math.cos(-bearing * RAD),
    sin = Math.sin(-bearing * RAD),
    flat = Math.cos(TILT.pitch * RAD),
    rise = Math.sin(TILT.pitch * RAD),
    lat0 = pts[0].lat,
    perM = Math.abs(plane(lat0 - .5, pts[0].lon).y - plane(lat0 + .5, pts[0].lon).y) / 111320,
    ftM = .3048;
  let times = 0;
  const turned = (lat, lon, ft) => {
      const p = plane(lat, lon),
        depth = p.x * sin + p.y * cos;
      return {
        x: p.x * cos - p.y * sin,
        y: depth * flat - Math.max(0, ft || 0) * ftM * times * perM * rise,
        depth
      };
    },
    fit = () => {
      const b = [Infinity, Infinity, -Infinity, -Infinity];
      for (const p of pts)
        for (const v of times ? [turned(p.lat, p.lon, 0), turned(p.lat, p.lon, p.alt)] : [turned(p.lat, p.lon, 0)]) {
          b[0] = Math.min(b[0], v.x);
          b[1] = Math.min(b[1], v.y);
          b[2] = Math.max(b[2], v.x);
          b[3] = Math.max(b[3], v.y);
        }
      const km = 1000 * perM; // never closer than about a kilometre
      return {
        b,
        k: Math.min((W - 2 * pad.side) / Math.max(km, b[2] - b[0]), (H - pad.top - pad.bottom) / Math.max(km, b[3] - b[1]))
      };
    },
    top = Math.max(TILT.floorFt, ...tracks.map(t => t.topFt || 0)) * ftM,
    wanted = TILT.rise * H / (top * perM * rise * fit().k);
  times = TILT.factors.reduce((a, f) => f <= wanted ? f : a, 1);
  const {
    b,
    k
  } = fit(), cx = (b[0] + b[2]) / 2, cy = (b[1] + b[3]) / 2, midY = (pad.top + H - pad.bottom) / 2, north = [sin, -cos * flat],
    len = Math.hypot(...north);
  return {
    bearing,
    times,
    north: [north[0] / len, north[1] / len],
    xy(lat, lon, ft = 0) {
      const v = turned(lat, lon, ft);
      return {
        x: (v.x - cx) * k + W / 2,
        y: (v.y - cy) * k + midY,
        depth: v.depth
      };
    }
  };
}

export function coupeOf(track) {
  const pts = (track?.segments || []).flat();
  if (pts.length < 2 || pts.some(p => p.alt === null)) return null;
  let nm = 0;
  const path = pts.map((p, i) => {
    if (i) nm += rhumbNm(pts[i - 1], p);
    return {
      nm,
      ft: p.alt
    };
  });
  return nm > 0 ? {
    points: pts.map(p => ({
      lat: p.lat,
      lon: p.lon
    })),
    path
  } : null;
}
