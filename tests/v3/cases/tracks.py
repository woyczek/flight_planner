"""Area K - the tracks of the flights measured by the Fuel Phase Monitor (SOG-0993, modules/stats/tracks.js), on INVENTED journals
(registrations F-XQ.., no file of the user is read).

Rules covered
  * K3520 one track per airborne flight from the 15 s windows (start of the first, then the end of each), MSL altitude, a jump of
    more than 2 NM splits the line, the longitude is continuous across 180, the selector (aircraft, period, frame) and the path of
    the vertical profile.
  * K3521 every bound is met by its own input: flights, points, windows, jumps, files; hostile cells do not get through.
  * K3522 the track kept with a mission report: 100 points, pieces, merged with the journal's.
  * K3523 the screen: Mes vols, with the journals of a FAKE launcher, with chosen files and without any journal; nothing in Flotte.
  * K3524 the geometry of the tilted view: whole factor of a fixed list, everything inside the frame, orientation, colour pieces cut
    at the bands.
  * K3525 the screen of the tilted view: a toggle, our own drawing with or without the tiles, no gesture, out-and-back and circuit.
  * K3526 to K3528 Compagnie › Flotte: which kept tracks the open company may show, the screen, and none in the period.
"""
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from cases.aircraft import _FS_AERO, _FS_TODAY, _fs_docs, _fs_marks, _fs_report, no_examples
from cases.flightlog import _db_launcher
from lib import case, norm, tx

HEAD = r"""
const COLS = ['flight_id', 'phase', 'aircraft_icao', 'registration', 'start_utc', 'end_utc', 'duration_sec', 'fuel_kg',
  'start_altitude_msl_ft', 'end_altitude_msl_ft', 'start_lat', 'start_lon', 'end_lat', 'end_lon'];
const win = (id, i, a, b, extra = {}) => ({ flight_id: id, phase: 'CRUISE', aircraft_icao: 'BE20', registration: 'F-XQ12',
  start_utc: new Date(Date.parse(extra.day || '2031-06-12T08:00:00Z') + i * 15000).toISOString(),
  end_utc: new Date(Date.parse(extra.day || '2031-06-12T08:00:00Z') + (i + 1) * 15000).toISOString(), duration_sec: '15', fuel_kg: '2',
  start_altitude_msl_ft: String(a[2]), end_altitude_msl_ft: String(b[2]), start_lat: String(a[0]), start_lon: String(a[1]),
  end_lat: String(b[0]), end_lon: String(b[1]), ...extra.over });
const line = (id, n, from, to, alt, extra) => Array.from({ length: n }, (_, i) => win(id, i,
  [from[0] + (to[0] - from[0]) * i / n, from[1] + (to[1] - from[1]) * i / n, alt],
  [from[0] + (to[0] - from[0]) * (i + 1) / n, from[1] + (to[1] - from[1]) * (i + 1) / n, alt], extra));
const csv = rows => [COLS.join(','), ...rows.map(r => COLS.map(c => r[c]).join(','))].join('\n') + '\n';
"""

SCRIPT = HEAD + r"""
const [T, P] = await Promise.all([import(process.argv[2]), import(process.argv[3])]);
const o = {};
const read = rows => T.tracksOf(P.parseWindows(csv(rows)).rows);
const one = line('A', 8, [46, 0], [46, 0.2], 9000, {});
const two = line('B', 4, [45, 0], [45, 0.05], 2500, { day: '2031-06-10T09:00:00Z', over: { registration: '' } });
const gap = [...line('C', 3, [44, 0], [44, 0.05], 12000, { day: '2031-05-01T09:00:00Z' }),
  ...line('C', 3, [44, 1], [44, 1.05], 12000, { day: '2031-05-01T09:10:00Z' })];
const taxi = line('D', 4, [46, 0], [46, 0.01], 100, { day: '2031-06-13T09:00:00Z', over: { phase: 'TAXI' } });
const bad = [...line('E', 2, [43, 0], [43, 0.02], 3000, { day: '2031-04-01T09:00:00Z' }),
  win('E', 2, [95, 0, 1], [43, 0.02, 3000], { day: '2031-04-01T09:00:00Z' }),
  win('E', 3, [0, 0, 1], [43, 0.03, ''], { day: '2031-04-01T09:00:00Z' })];
const dl = line('F', 6, [10, 179.97], [10, 180.03], 30000, { day: '2031-03-01T09:00:00Z' }).map(r => ({ ...r,
  start_lon: String(r.start_lon > 180 ? r.start_lon - 360 : r.start_lon), end_lon: String(r.end_lon > 180 ? r.end_lon - 360 : r.end_lon) }));
const got = read([...one, ...two, ...gap, ...taxi, ...bad, ...dl]);
o.ids = got.tracks.map(t => t.id);
o.dropped = got.dropped;
const by = Object.fromEntries(got.tracks.map(t => [t.id, t]));
o.a = [by.A.reg, by.A.key, by.A.icao, by.A.minutes, by.A.topFt, by.A.segments.length, by.A.segments[0][0].lon, by.A.segments[0].at(-1).lon, by.A.cut];
o.straight = by.A.segments[0].length;
o.gap = by.C.segments.map(s => [s[0].lon, s.at(-1).lon]);
o.bad = by.E.segments.flat().every(p => p.lat > 42 && p.lat < 44 && p.alt === 3000);
o.dateline = [by.F.segments.length, Math.round(by.F.segments[0][0].lon * 100) / 100, Math.round(by.F.segments[0].at(-1).lon * 100) / 100];
o.aircraft = T.aircraftOf(got.tracks).map(a => [a.key, a.count]);
const ids = l => l.map(t => t.id);
o.byKey = [ids(T.selectTracks(got.tracks, { key: 'FXQ12' })), ids(T.selectTracks(got.tracks, { key: '' }))];
o.since = ids(T.selectTracks(got.tracks, { since: '2031-05-01' }));
o.frame = [ids(T.selectTracks(got.tracks, { bounds: { s: 45.9, n: 46.1, w: 0.09, e: 0.11 } })),
  ids(T.selectTracks(got.tracks, { bounds: { s: 9, n: 11, w: -180, e: -179.99 } })),
  ids(T.selectTracks(got.tracks, { bounds: { s: 50, n: 51, w: 0, e: 1 } }))];
o.period = ['7d', '30d', 'year', 'all'].map(p => T.periodStart(p, new Date('2031-06-15T12:00:00Z')));
const files = ['FuelPhaseMonitor_v0.4_2031-04.csv', 'FuelPhaseMonitor_v0.4_2031-06.csv.gz', 'FuelPhaseMonitor_v0.4_2031-05.csv',
  'notes.txt', 'other.csv'].map(name => ({ name, mtime: 1 }));
o.files = [T.filesFor(files, '2031-05-16').names, T.filesFor(files, '').names.length];
o.bands = [null, 0, 2999, 3000, 9999, 10000, 20000].map(T.bandOf);
const c = T.coupeOf(by.C);
o.coupe = [c.points.length === c.path.length, c.path.every((p, i) => !i || p.nm >= c.path[i - 1].nm), c.path[0].nm, Math.round(c.path.at(-1).nm)];
o.nocoupe = T.coupeOf({ segments: [[{ lat: 1, lon: 1, alt: null }, { lat: 1, lon: 1.1, alt: null }]] });
process.stdout.write(JSON.stringify(o));
"""

LIMITS = HEAD + r"""
const [T, P] = await Promise.all([import(process.argv[2]), import(process.argv[3])]);
const o = { limits: T.TRACK_LIMITS };
const north = (id, n, step, extra) => line(id, n, [40, 0], [40 + n * step, 0], 35000, extra);
const shape = rows => T.tracksOf(rows).tracks.map(t => [t.segments.length, t.segments[0][0].lat, Math.round(t.segments.at(-1).at(-1).lat * 1000) / 1000, t.cut]);
o.fast = [shape(north('R', 8, 0.036, {})), shape(north('M', 8, 0.0834, {}))];
o.hole = shape(north('N', 9, 0.036, {}).filter((_, i) => i !== 4))[0][0];
o.long = shape(north('G', 6000, 0.005, {}))[0];
const east = T.tracksOf(line('K', 4100, [1, 0], [1, 4100 * 0.036], 35000, {})).tracks[0];
o.longFast = [east.segments.length, east.segments[0][0].lon, Math.round(east.segments.at(-1).at(-1).lon * 10) / 10, east.cut];
o.stretched = shape(north('Q', 4, 1, { over: { duration_sec: '86400' } })).length;
const many = Array.from({ length: 201 }, (_, k) => line('F' + k, 2, [46, 0], [46, 0.02], 1000,
  { day: new Date(Date.parse('2031-01-01T00:00:00Z') + k * 36e5).toISOString() })).flat();
const a = T.tracksOf(many);
o.flights = [a.tracks.length, a.dropped, a.tracks[0].id, a.tracks.at(-1).id];
const zig = Array.from({ length: 6000 }, (_, i) => win('Z', i, [46 + (i % 2) * .01, i * .001, 1000 + (i % 2) * 500], [46 + ((i + 1) % 2) * .01, (i + 1) * .001, 1000 + ((i + 1) % 2) * 500]));
const z = T.tracksOf(zig).tracks[0];
o.points = [z.segments.flat().length <= 500, z.segments.flat().length > 1, z.segments[0][0].lon, Math.round(z.segments.at(-1).at(-1).lon)];
const jumps = Array.from({ length: 600 }, (_, i) => win('J', i, [46, i * .1, 1000], [46, i * .1 + .001, 1000]));
const j = T.tracksOf(jumps).tracks[0];
o.jumps = [j.cut, j.segments.length, j.segments.flat().length];
const f = T.filesFor(Array.from({ length: 30 }, (_, i) => ({ name: `FuelPhaseMonitor_v0.4_20${29 + Math.floor(i / 12)}-${String(i % 12 + 1).padStart(2, '0')}.csv` })));
o.files = [f.names.length, f.left, f.names[0]];
const h = T.tracksOf(line('H', 2, [46, 0], [46, 0.02], 1000, { over: { registration: 'F-XQ12<img src=x onerror=alert(1)>\u0007', start_lat: 'abc' } })).tracks;
o.hostile = [h.length, h[0].reg, h[0].key];
o.empty = [T.tracksOf([]).tracks.length, T.tracksOf(null).tracks.length, T.selectTracks(null).length, T.aircraftOf(null).length];
process.stdout.write(JSON.stringify(o));
"""


KEPT = HEAD + r"""
const [T, P] = await Promise.all([import(process.argv[2]), import(process.argv[3])]);
const o = {};
const tracks = rows => T.tracksOf(P.parseWindows(csv(rows)).rows).tracks;
// a zigzag flight with one high point in the middle and a hole (a missing minute) after it
const zig = Array.from({ length: 900 }, (_, i) => win('A', i, [46 + (i % 2) * .01, i * .002, i === 400 ? 30000 : 5000 + (i % 3) * 400],
  [46 + ((i + 1) % 2) * .01, (i + 1) * .002, i === 399 ? 30000 : 5000 + ((i + 1) % 3) * 400])).filter((_, i) => i < 600 || i >= 640);
const t = tracks(zig)[0];
const k = T.keepTrack(t);
const flat = k.flat();
o.kept = [flat.length <= 100, flat.length > 20, k.length, Math.max(...flat.map(p => p[2])), flat.every(p => p.length === 3)];
o.ends = [flat[0], flat.at(-1)];
o.size = JSON.stringify(k).length < 3000;
const fine = T.keepTrack({ segments: [[{ lat: 46.123456, lon: -1.987654, alt: null }, { lat: 46.2, lon: -1.9, alt: 900 }]] });
o.fine = fine[0][0];
const hops = n => tracks(Array.from({ length: n }, (_, i) => win('J', i, [46, i * .1, i === 20 ? 9000 : 1000], [46, i * .1 + .001, 1000])))[0];
const full = T.keepTrack(hops(49));
o.pieces = [full.length, full.flat().length <= 100, Math.max(...full.flat().map(p => p[2])), full.at(-1)[0][1]];
o.none = [T.keepTrack(hops(50)), T.keepTrack({ segments: hops(49).segments, cut: true }), T.keepTrack(null), T.keepTrack({ segments: [] })];
const pt = [46, 1, 1000], ok = [[pt, pt]];
const dl = T.keptTracks([{ flightId: 'F', registration: 'f-xq9', startUtc: '2031-03-01T09:00:00Z', minutes: 12,
  track: [[[10, 179.9, 100], [10, -179.9, 200]]] }])[0];
o.dateline = [dl.segments[0].map(p => p.lon), dl.box.w, dl.box.e, dl.topFt, dl.reg, dl.key, dl.kept, T.keepTrack(dl)[0][1][1]];
const journal = tracks([...line('B', 6, [45, 0], [45, 0.1], 4000, { day: '2031-06-11T09:00:00Z' })]);
const entry = (id, reg, day) => ({ flightId: id, registration: reg, startUtc: day, track: ok });
const kept = T.keptTracks([entry('B', 'F-XQ77', '2031-06-11T09:00:00Z'), entry('R', 'F-XQ78', '2031-06-12T09:00:00Z'),
  entry('R', 'F-XQ78', '2031-06-12T09:00:00Z'), entry('', 'F-XQ79', ''), { flightId: 'X' }]);
const m = T.mergeTracks(journal, kept);
o.merge = m.tracks.map(x => [x.id, x.reg, !!x.kept, x.segments[0][0].lat]);
o.alone = [T.mergeTracks(journal, []).tracks[0].reg, T.mergeTracks(null, kept).tracks.length, T.keptTracks(null).length];
o.coupe = T.coupeOf(dl).path.map(p => p.ft);
process.stdout.write(JSON.stringify(o));
"""


TILTS = HEAD + r"""
const [T, P] = await Promise.all([import(process.argv[2]), import(process.argv[3])]);
const o = {};
const tracks = rows => T.tracksOf(P.parseWindows(csv(rows)).rows).tracks;
const p = (lat, lon, alt) => ({ lat, lon, alt });
o.pieces = T.bandPieces(p(46, 0, 500), p(46, 1, 12000)).map(x => [x.band, Math.round(x.a.alt), Math.round(x.b.alt)]);
o.down = T.bandPieces(p(46, 0, 12000), p(46, 1, 500)).map(x => x.band);
o.same = [T.bandPieces(p(46, 0, 3000), p(46, 1, 3000)).length, T.bandPieces(p(46, 0, null), p(46, 1, 4000)).map(x => x.band),
  T.bandPieces(p(46, 0, null), p(46, 1, null)).map(x => x.band)];
o.joined = T.bandPieces(p(46, 0, 500), p(47, 1, 25000)).every((x, i, l) => !i || (l[i - 1].b.lat === x.a.lat && l[i - 1].b.lon === x.a.lon));
// a north-up Mercator, y down
const plane = (lat, lon) => ({ x: lon * Math.PI / 180 * 1000, y: -Math.log(Math.tan(Math.PI / 4 + lat * Math.PI / 360)) * 1000 });
const east = tracks(line('A', 60, [46, 0], [46, 1], 12000, {}));
const small = tracks(line('B', 8, [46, 0], [46, 0.05], 12000, {}));
const low = tracks(line('C', 60, [46, 0], [46, 1], 0, {}));
const view = (l, W = 336, H = 278) => T.tiltView(l, { W, H, plane });
const v = view(east);
const all = east.flatMap(t => t.segments.flat()).flatMap(q => [v.xy(q.lat, q.lon), v.xy(q.lat, q.lon, q.alt)]);
o.inside = all.every(q => q.x >= 0 && q.x <= 336 && q.y >= 0 && q.y <= 278);
o.rise = (v.xy(46, 0).y - v.xy(46, 0, 12000).y) / 278;
o.factors = [v.times, view(small).times, view(low).times, view(east, 900, 300).times, T.TILT.factors];
o.whole = [v.times, view(small).times, view(low).times].every(n => Number.isInteger(n) && T.TILT.factors.includes(n));
o.bearing = [T.tiltBearing(east), T.tiltBearing([]), v.bearing];
o.north = [Math.round(Math.hypot(...v.north) * 1000), v.north[1] < 0];
o.depth = v.xy(46.5, 0).depth < v.xy(45.5, 0).depth;
o.none = [view([]), view(east, 40, 278), view(east, 336, 60), T.tiltView(null, { W: 336, H: 278, plane })];
process.stdout.write(JSON.stringify(o));
"""


def _node(c, script):
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    args = [(c.root / 'modules' / 'stats' / n).as_uri() for n in ('tracks.js', 'phases.js')]
    with tempfile.TemporaryDirectory() as td:
        js = Path(td) / 'run.mjs'
        js.write_text(script, encoding='utf-8')
        out = subprocess.run([node, str(js), *args], capture_output=True, encoding='utf-8', timeout=120)
    c.ok(out.returncode == 0, out.stderr[-600:], 'the module runs in node', what='node')
    return json.loads(out.stdout)


@case('K3520', 'SOG-0993 the tracks of the measured flights (modules/stats/tracks.js): one track per airborne flight, the selector (aircraft, period, frame) and the path of the vertical profile, on an invented journal',
      'K', tags=('aircraft',), static=True,
      rule='the user, 30 Dec 2026: the detailed GPS log of the aircraft (position, altitude) as the entry point of the map, with tracks and a selector: aircraft, period, zone; the ergonomist: the zone is the frame of the map')
def k3520(c):
    g = _node(c, SCRIPT)
    c.eq(g['ids'], ['A', 'B', 'C', 'E', 'F'], 'the airborne flights, the most recent first; a flight that only taxied (D) is no track', what='flights')
    c.eq(g['dropped'], 0, 'nothing left out', what='dropped')
    c.eq(g['a'], ['F-XQ12', 'FXQ12', 'BE20', 2, 9000, 1, 0, 0.2, False], 'registration, key, type, measured minutes, highest altitude, one segment from end to end, nothing cut', what='track')
    c.eq(g['straight'], 2, 'eight windows on one straight line at one altitude come down to their two ends', what='simplified')
    c.eq(g['gap'], [[0, 0.05], [1, 1.05]], 'a jump of some 40 NM splits the line in two: never drawn across', what='gap')
    c.ok(g['bad'], g['bad'], 'a latitude of 95, a position (0, 0) and an empty altitude do not reach the track: the altitude comes from the neighbour', what='bad cells')
    c.eq(g['dateline'], [1, 179.97, 180.03], 'across 180 the longitude goes on: one segment', what='antimeridian')
    c.eq(g['aircraft'], [['FXQ12', 4], ['', 1]], 'the aircraft of the selector, the flights without a registration last', what='aircraft')
    c.eq(g['byKey'], [['A', 'C', 'E', 'F'], ['B']], 'by aircraft', what='by aircraft')
    c.eq(g['since'], ['A', 'B', 'C'], 'from a day, that day included', what='since')
    c.eq(g['frame'], [['A'], ['F'], []], 'the frame keeps a line that crosses it without a point inside, and the same place written past 180', what='zone')
    c.eq(g['period'], ['2031-06-08', '2031-05-16', '2031-01-01', ''], '7 days, 30 days, this year, all', what='periods')
    c.eq(g['files'], [['FuelPhaseMonitor_v0.4_2031-06.csv.gz', 'FuelPhaseMonitor_v0.4_2031-05.csv', 'other.csv'], 4],
         'only the months of the period, the newest first; a name without a month is read; a file that is no journal by its name is not', what='journals')
    c.eq(g['bands'], [-1, 0, 0, 1, 1, 2, 3], 'the four altitude bands', what='bands')
    c.eq(g['coupe'], [True, True, 0, 45], 'the profile takes the measured altitude: one point per point, distance never going back', what='profile')
    c.eq(g['nocoupe'], None, 'without any altitude: no profile', what='no altitude')


@case('K3521', 'SOG-0993 the bounds of the tracks, each met by its own input, and hostile cells', 'K', tags=('aircraft',), static=True,
      rule='a journal is an untrusted input (CLAUDE.md); BUGS, 30 Dec 2026: the bounds are named constants with a case that passes each one; never a partial drawing said complete')
def k3521(c):
    g = _node(c, LIMITS)
    c.eq([g['limits'][k] for k in ('flights', 'points', 'windows', 'files', 'gapNm', 'maxKt', 'windowSec')], [200, 500, 4000, 24, 2, 2400, 20],
         'the named bounds', what='bounds')
    c.eq(g['fast'], [[[1, 40, 40.288, False]], [[1, 40, 40.667, False]]], 'at 520 kt and at 1 200 kt a window covers more than 2 NM: one line from end to end, not an empty map', what='fast')
    c.eq(g['hole'], 2, 'at 520 kt a window that is missing is still a hole: two pieces', what='hole')
    c.eq(g['long'], [1, 40, 70, False], '6 000 windows: sampled once the holes are found, still one line', what='long')
    c.eq(g['longFast'], [1, 0, 147.6, False], '4 100 windows at 520 kt: sampling a very long fast flight does not chop it into pieces', what='long and fast')
    c.eq(g['stretched'], 0, 'a window that says it lasted a day does not stretch a line over 60 NM', what='stretched')
    c.eq(g['flights'], [200, 1, 'F200', 'F1'], '201 flights: the 200 most recent, one counted out', what='flights')
    c.eq(g['points'], [True, True, 0, 6], '6 000 zigzag windows: 500 points at most, both ends of the flight kept', what='points')
    c.eq(g['jumps'], [True, 249, 498], 'too many jumps: the first 249 pieces, and the track says it is cut', what='jumps')
    c.eq(g['files'], [24, 6, 'FuelPhaseMonitor_v0.4_2031-06.csv'], '30 journals: the 24 newest, six counted out', what='files')
    c.eq(g['hostile'], [1, 'F-XQ12<IMG S', 'FXQ12IMGS'], 'the registration of a journal is cut at 12 signs (shown escaped by the screen)', what='hostile')
    c.eq(g['empty'], [0, 0, 0, 0], 'nothing read: nothing', what='empty')


@case('K3522', 'SOG-0993 a track kept with a mission report: 100 points at most with the holes, the ends and the highest point, read back checked, merged with the journal\'s without a double',
      'K', tags=('aircraft',), static=True,
      rule='the user, 30 Dec 2026: the track of a flight kept with its report, read by the company, when the pilot chooses « Garder ce vol » (yes); the ergonomist: 100 points at most, the same flight once, the journal (finer) wins')
def k3522(c):
    g = _node(c, KEPT)
    c.eq(g['kept'], [True, True, 2, 30000, True], '900 windows: 100 points at most in two pieces, the hole still a hole, the highest point kept, no time per point', what='kept')
    c.eq(g['ends'], [[46, 0, 5000], [46, 1.8, 5000]], 'the two ends of the flight', what='ends')
    c.eq([g['size'], g['fine']], [True, [46.1235, -1.9877, None]], 'under 3 kB, 4 decimals, an altitude may be null', what='shape')
    c.eq(g['pieces'], [49, True, 9000, 4.8], '49 pieces are kept whole', what='pieces')
    c.eq(g['none'], [None] * 4, 'more pieces than can be kept, or a track already cut: nothing, never a part given for the whole', what='none')
    c.eq(g['dateline'], [[179.9, 180.1], 179.9, 180.1, 200, 'F-XQ9', 'FXQ9', True, -179.9], 'kept within ±180, continuous again once read', what='antimeridian')
    c.eq(g['merge'], [['R', 'F-XQ78', True, 46], ['B', 'F-XQ77', False, 45]],
         'the same flight once: the line of the journal with the registration of the report; a report met twice counts once', what='merge')
    c.eq(g['alone'], ['F-XQ12', 2, 0], 'without reports the journal is unchanged; without journal the reports alone', what='alone')
    c.eq(g['coupe'], [100, 200], 'the profile of a kept track', what='profile')


def _journal(flights):
    """An invented journal: for each (flight id, registration, first instant, [(lat, lon, alt ft), ...]) one 15 s window per leg."""
    import datetime as dt
    cols = ['flight_id', 'phase', 'aircraft_icao', 'registration', 'start_utc', 'end_utc', 'duration_sec', 'fuel_kg',
            'start_altitude_msl_ft', 'end_altitude_msl_ft', 'start_lat', 'start_lon', 'end_lat', 'end_lon']
    out = [','.join(cols)]
    for fid, reg, start, pts in flights:
        t = dt.datetime.fromisoformat(start)
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            u, v = (t + dt.timedelta(seconds=15 * (i + k)) for k in (0, 1))
            out.append(','.join(str(x) for x in (fid, 'CRUISE', 'BE20', reg, u.strftime('%Y-%m-%dT%H:%M:%SZ'), v.strftime('%Y-%m-%dT%H:%M:%SZ'), 15, 2,
                                                 a[2], b[2], round(a[0], 6), round(a[1], 6), round(b[0], 6), round(b[1], 6))))
    return '\n'.join(out) + '\n'


def _legs(a, b, n, alts):
    """n windows from a to b, the altitude following `alts` (climb, level, descent)."""
    def at(x):
        i = min(int(x * (len(alts) - 1)), len(alts) - 2)
        k = x * (len(alts) - 1) - i
        return round(alts[i] + (alts[i + 1] - alts[i]) * k)
    return [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, at(i / n)) for i in range(n + 1)]


# LFXC → LFXD (F-XQ12, of the fleet), a local flight of an aircraft that is not of the fleet, and an older one in March
_TR_JUNE = [('J1', 'F-XQ12', '2031-06-12T08:10:00', _legs((46.40, -0.70), (45.60, 0.60), 48, [500, 9000, 12000, 9000, 300]))]
_TR_MAY = [('M1', 'N123XP', '2031-05-28T14:00:00', _legs((46.40, -0.70), (46.75, -0.20), 30, [400, 2500, 2500])
            + _legs((46.75, -0.20), (46.40, -0.70), 30, [2500, 2500, 400])[1:])]
_TR_MARCH = [('R1', 'F-XQ34', '2031-03-02T10:00:00', _legs((45.60, 0.60), (45.20, 0.20), 24, [300, 4000, 300]))]
_TR_FILES = {'FuelPhaseMonitor_v0.4_2031-06.csv': _journal(_TR_JUNE), 'FuelPhaseMonitor_v0.4_2031-05.csv': _journal(_TR_MAY),
             'FuelPhaseMonitor_v0.4_2031-03.csv': _journal(_TR_MARCH)}
_TR_VIEW = 'modules/flightlog/tracks_view.js'
_TR_FL = '[data-module=flightlog] [data-fleet-block]'
_TR_SAY = f"""() => [...document.querySelectorAll('{_TR_FL} .trk > p.trk-say')].map(p => p.textContent.replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim())"""


def _tr_open(c):
    c.open('flightlog', docs=_fs_docs(), aero_extra=_FS_AERO)
    c.until("!!document.querySelector('[data-module=flightlog] details[data-fleet-block]')", timeout=20000, what='the block of the state of the aircraft')


def _tr_unfold(c):
    c.js("() => { document.querySelector('[data-fleet-block] > summary').click() }")
    _fs_marks(c)


def _tr_said(c, words, what, fl=None):
    """The first sentence under the map is `words`."""
    say = _TR_SAY.replace(_TR_FL, fl) if fl else _TR_SAY
    c.until(f"w => (({say})()[0] || '') === w", arg=norm(words), timeout=20000, what=what)


def _tr_fits(c, what, fl=_TR_FL):
    """Nothing of the column of the map leaves it, no horizontal scroll, and (other than French) no French word of the view left."""
    r = c.js(f"""() => {{ const col = document.querySelector('{fl} .trk-col'), m = col.getBoundingClientRect();
      const out = [...col.querySelectorAll('.trk-bar > *, .trk-legend span, .trk p, .trk-list button span, canvas.trk-coupe')].filter(e => {{ const b = e.getBoundingClientRect();
        return b.width && (b.right > m.right + 1 || b.left < m.left - 1) }}).map(e => e.className || e.tagName);
      return [out, document.documentElement.scrollWidth > innerWidth, col.textContent] }}""")
    c.eq(r[:2], [[], False], f'nothing overflows the column nor the screen ({what})', what=f'fit {what} ({c.lang})')
    if c.lang != 'fr':
        french = [w for w in ('vols', 'mesurés', 'aéronef', 'journaux', 'Cette année', 'hors flotte', 'Profil', 'cadre') if w in r[2]]
        c.eq(french, [], f'nothing left in French ({what}): {norm(r[2])[:300]}', what=f'French left ({c.lang})')


def _tr_show(c, fl=_TR_FL):
    """The column of the map (selector, map, legend, sentence, list) in the middle of the window, for the shots and the pixels."""
    c.js(f"() => {{ document.querySelector('{fl} .trk-col').scrollIntoView({{ block: 'center' }}) }}")


def _tr_lines(c, what, fl=_TR_FL):
    """The tracks are really ON the map: pixels of the band colours of the legend inside its box.  MapLibre draws after the sentence is written
    (its worker reads the lines), so the screen is read until they are there."""
    _tr_show(c, fl=fl)
    box, high, colours = c.js(f"""() => {{ const col = document.querySelector('{fl} .trk-col'), r = col.querySelector('[data-fs-map]').getBoundingClientRect();
      return [[r.left, r.top, r.width, r.height], innerHeight, [...col.querySelectorAll('.trk-legend i')].map(i => getComputedStyle(i).backgroundColor.match(/[\\d.]+/g).slice(0, 3).map(Number))] }}""")
    x, y, w, h = box
    points = [(x + i, y + j) for i in range(2, int(w) - 2, 2) for j in range(2, int(h) - 2, 2) if 0 <= y + j < high]
    found = 0
    for _ in range(20):
        found = sum(1 for p in c.pixels(points) if any(all(abs(a - b) <= 24 for a, b in zip(p, col)) for col in colours))
        if found >= 15:
            break
        c.wait(500)
    c.ok(found >= 15, f'{found} pixels of the track colours on the map ({what})', 'the tracks are drawn on the map', what=f'lines {what}')


@case('K3523', 'SOG-0993 Mes vols: the tracks of the measured flights on the map of the state of the aircraft — nothing read while the block is folded; with the journals of the '
      'Output folder the selector (aircraft, period), the legend, one sentence, the list folded, the flight chosen with its profile; without any journal one sentence and '
      '« Choisir des journaux »; nothing in Compagnie › Flotte; four languages, nothing overflowing at 390',
      'K', tags=('flightlog', 'aircraft'), designs=('standard',), screens=True, langs4=True, night=False,
      rule='the user, 30 Dec 2026 (tracks with a selector: aircraft, period, zone); the ergonomist: My flights only in lot 1; at rest the map, the legend and the sentence, the '
      'list folded, the profile only for the chosen flight; journals read only when the map is on screen; out-of-fleet flights « (hors flotte) »')
def k3523(c):
    import tempfile
    c.page.clock.install(time=_FS_TODAY)
    no_examples(c)
    T = lambda key: tx(_TR_VIEW, key, c.lang)
    # 1. a device without any journal: one sentence and the button, no selector; then journals chosen by hand
    _tr_open(c)
    _tr_unfold(c)
    _tr_said(c, T('none'), 'without a journal: the sentence')
    c.eq(c.js(f"""() => {{ const col = document.querySelector('{_TR_FL} .trk-col');
      return [col.querySelector('.trk-bar').hidden, !!col.querySelector('.trk-legend, .trk-list'), col.querySelector('.trk > button')?.textContent] }}"""),
         [True, False, T('files')], 'no selector, no legend, no list; the button says what the report says', what='no journal')
    _tr_fits(c, 'no journal')
    _tr_show(c)
    c.shot(f'K3523_sans_journal_{c.width}_{c.lang}.png')
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / 'FuelPhaseMonitor_v0.4_2031-03.csv'
        f.write_text(_journal(_TR_MARCH), encoding='utf-8')
        c.page.set_input_files(f'{_TR_FL} .trk input[data-trk=file]', str(f))
        _tr_said(c, f"{T('chosen')} {T('framed1')}", 'a chosen journal is shown whole, whatever its month')
    c.eq(c.js(f"() => document.querySelector('{_TR_FL} .trk-bar').hidden"), False, 'the selector with a journal', what='bar')
    c.page.select_option(f'{_TR_FL} .trk-bar select:nth-of-type(2)', '30d')
    _tr_said(c, T('noFlight'), 'March journal, 30 days: no flight')
    c.eq(c.count(f'{_TR_FL} .trk-legend'), 0, 'no track drawn: no altitude legend', what='legend')
    c.check_errors()
    # 2. the workstation: its Output folder, read by the launcher, only once the map is on screen
    st = _db_launcher(c, list(_TR_FILES), _TR_FILES)
    reads = lambda: [p['args'].get('name') for p in st['posts'] if p.get('verb') == 'output' and p['args'].get('action') == 'read']
    _tr_open(c)
    c.wait(1500)
    c.eq([p for p in st['posts'] if p.get('verb') == 'output'], [], 'the block folded: nothing asked, no journal read', what='folded')
    _tr_unfold(c)
    _tr_said(c, f"{T('here')} {T('framedN').replace('{n}', '2')}", '30 days: two flights within the frame')
    c.eq(reads(), ['FuelPhaseMonitor_v0.4_2031-06.csv', 'FuelPhaseMonitor_v0.4_2031-05.csv'], 'only the months of the period, the newest first', what='reads')
    c.eq(c.js(f"""() => {{ const col = document.querySelector('{_TR_FL} .trk-col'), d = col.querySelector('.trk-fold');
      return [col.querySelectorAll('.trk-legend span').length, d.open, !!col.querySelector('canvas.trk-coupe'), col.querySelector('.trk-pick').getAttribute('aria-label'),
        [...col.querySelectorAll('.trk-bar select')].map(s => s.value)] }}"""),
         [4, False, False, T('files'), ['*', '30d']], 'at rest: the legend, the list folded, no profile; 30 days, every aircraft', what='rest')
    _tr_fits(c, 'rest')
    _tr_lines(c, 'at rest, nothing chosen')
    c.shot(f'K3523_repos_{c.width}_{c.lang}.png')
    c.js(f"() => {{ document.querySelector('{_TR_FL} .trk-fold > summary').click() }}")
    lines = c.js(f"() => [...document.querySelectorAll('{_TR_FL} .trk-list button')].map(b => [...b.children].map(s => s.textContent))")
    c.eq([ln[0] for ln in lines], ['F-XQ12', T('outFleet').replace('{r}', 'N123XP')], 'the most recent first; out of the fleet said', what='list')
    if c.lang == 'fr':
        c.eq([norm(ln[1]) for ln in lines], ['12 juin', '28 mai'], 'the day as Mes vols writes it', what='days')
    c.page.click(f'{_TR_FL} .trk-list li:first-child button')
    c.until(f"!!document.querySelector('{_TR_FL} canvas.trk-coupe')", what='the profile of the chosen flight')
    c.until(f"""() => {{ const k = document.querySelector('{_TR_FL} canvas.trk-coupe'); if (!k || !k.width || !k.height) return false;
      const d = k.getContext('2d').getImageData(0, 0, k.width, k.height).data; return d.some((v, i) => i % 4 === 3 && v > 0) }}""", timeout=20000, what='the profile is drawn')
    c.ok(norm(c.text(f'{_TR_FL} .trk-head')).startswith(norm(T('profile')) + ' · F-XQ12 · '), norm(c.text(f'{_TR_FL} .trk-head')), 'the title of the profile', what='head')
    c.eq(c.attr(f'{_TR_FL} .trk-list li:first-child button', 'aria-pressed'), 'true', 'the chosen line says it', what='pressed')
    _tr_fits(c, 'chosen')
    c.shot(f'K3523_vol_{c.width}_{c.lang}.png')
    c.page.click(f'{_TR_FL} .trk-list li:first-child button')
    c.until(f"!document.querySelector('{_TR_FL} canvas.trk-coupe')", what='a second tap: no profile')
    # the selector: an aircraft, then the year (which reads March)
    c.page.select_option(f'{_TR_FL} .trk-bar select:first-of-type', '=N123XP')
    _tr_said(c, f"{T('here')} {T('framed1')}", 'one aircraft')
    c.page.select_option(f'{_TR_FL} .trk-bar select:first-of-type', '*')
    c.page.select_option(f'{_TR_FL} .trk-bar select:nth-of-type(2)', 'year')
    _tr_said(c, f"{T('here')} {T('framedN').replace('{n}', '3')}", 'this year: three flights')
    c.eq(reads()[-1], 'FuelPhaseMonitor_v0.4_2031-03.csv', 'March is read when the period asks for it, the others are not read again', what='read once')
    c.eq(len(reads()), 3, 'each journal once', what='reads')
    c.check_errors()
    # 3. Compagnie › Flotte with no track kept with a report: nothing of it (the kept ones are K3527)
    c.open('aircraft?view=fleet', docs=_fs_docs(), wait=False, app='company', aero_extra=_FS_AERO)
    _fs_marks(c)
    c.eq(c.count('.trk-col, .trk-bar, .trk'), 0, 'Flotte keeps its map alone', what='fleet')
    c.check_errors()


@case('K3524', 'SOG-0993 the geometry of the tilted view (modules/stats/tracks.js): a whole factor of a fixed list, the listed flights inside the frame, the highest point under a third of the '
      'map, north up as near as can be, the colour pieces cut at the altitude bands', 'K', tags=('aircraft',), static=True,
      rule='the user, 30 Dec 2026 (tracks 2D, 3D); the ergonomist: a toggle with a fixed view, the same colours as in plan, the factor a whole number')
def k3524(c):
    g = _node(c, TILTS)
    c.eq(g['pieces'], [[0, 500, 3000], [1, 3000, 10000], [2, 10000, 12000]], 'a climb is cut where it crosses 3000 ft and 10000 ft', what='climb')
    c.eq([g['down'], g['same'], g['joined']], [[2, 1, 0], [1, [1], [-1]], True], 'a descent the other way round; a level piece whole; unknown altitude; no gap between pieces', what='pieces')
    c.ok(g['inside'], 'every point, on the ground and at its altitude, is inside the frame', 'inside', what='frame')
    c.ok(0 < g['rise'] <= .34, g['rise'], 'the highest point rises a third of the map at most', what='rise')
    factors = g['factors'][4]
    c.ok(g['whole'] and factors == [1, 2, 3, 5, 8, 10, 15, 20, 30, 50, 80, 100], g['factors'], 'whole factors of the list, never a decimal', what='factor')
    c.ok(g['factors'][0] > g['factors'][1], g['factors'][:2], 'a wide extent is magnified more than a small one', what='extent')
    c.eq(g['bearing'], [30, -60, 30], 'across the longest track, as near north up as can be', what='bearing')
    c.eq([g['north'], g['depth']], [[1000, True], True], 'a unit needle towards the top; the north is farther than the south', what='north')
    c.eq(g['none'], [None] * 4, 'nothing to draw: no track, a frame too small', what='none')


def _tr_pattern(points, n=8):
    """A flight through `points` [(lat, lon, alt ft), ...], `n` windows per leg."""
    out = [points[0]]
    for a, b in zip(points, points[1:]):
        out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, round(a[2] + (b[2] - a[2]) * i / n)) for i in range(1, n + 1)]
    return out


# invented winding flights at LFXC: an out-and-back on the same ground line (the worst fold of a curtain) and a circuit
_TR_BACK = _tr_pattern([(46.40, -0.70, 400), (46.25, -0.45, 8000), (46.10, -0.20, 9000), (46.25, -0.45, 5000), (46.40, -0.70, 400)], 14)
_TR_CIRCUIT = _tr_pattern([(46.40, -0.70, 300), (46.45, -0.70, 1500), (46.45, -0.62, 1500), (46.36, -0.62, 1500), (46.36, -0.70, 1000), (46.40, -0.70, 300)])
_TR_WIND = {'FuelPhaseMonitor_v0.4_2031-06.csv': _journal(_TR_JUNE + [('W1', 'F-XQ56', '2031-06-13T09:00:00', _TR_BACK),
                                                                   ('W2', 'F-XQ78', '2031-06-14T09:00:00', _TR_CIRCUIT)])}
_TR_TILT = f"""() => {{ const col = document.querySelector('{_TR_FL} .trk-col'), box = col.querySelector('[data-fs-map]'), k = box.querySelector('.trk-tilt canvas'),
  gl = box.querySelector(':scope > .fs-gl'), b = box.querySelector('.trk-3d');
  return {{ tilted: box.classList.contains('trk-tilted') && !!k, button: b && [b.textContent, b.getAttribute('aria-label')], touch: k && getComputedStyle(k).touchAction,
    under: gl && getComputedStyle(gl).visibility, marks: [...box.querySelectorAll('.trk-tilt [data-fs-pick]')].map(m => m.dataset.fsPick).sort(),
    say: col.querySelector('.trk-times')?.textContent ?? null }} }}"""


def _tr_tilt(c, what):
    """A tap on « 3D »: the tilted view is drawn and its factor written."""
    c.page.click(f'{_TR_FL} .trk-3d')
    c.until(f"""() => !!document.querySelector('{_TR_FL} .trk-tilt canvas') && !!document.querySelector('{_TR_FL} .trk-times')?.textContent""",
            timeout=20000, what=f'the tilted view ({what})')
    _tr_lines(c, what)


def _tr_factor(c, say, T):
    """The sentence of the factor, whole."""
    for n in (1, 2, 3, 5, 8, 10, 15, 20, 30, 50, 80, 100):
        if norm(say) == norm(T('scale') if n == 1 else T('times').replace('{n}', str(n))):
            return n
    c.ok(False, repr(say), 'the sentence of the factor, with a whole number', what='factor')


@case('K3525', 'SOG-0993 Mes vols, the tilted view of the tracks: « 3D » draws curtains from the ground on our own canvas (with or without the tiles), takes no gesture, keeps the '
      'aerodrome marks and writes the whole factor of the heights; « 2D » gives the map back; an out-and-back and a circuit stay drawn', 'K', tags=('flightlog', 'aircraft'),
      designs=('standard',), screens=True, langs4=True, night=False,
      rule='the user, 30 Dec 2026 (tracks 2D, 3D); the ergonomist: a toggle, not a free camera; a gesture never takes the scroll of the page; offline the same view, never a silent absence; '
      'the factor a whole number; a winding flight seen at 390 before the lot leaves')
def k3525(c):
    c.page.clock.install(time=_FS_TODAY)
    no_examples(c)
    T = lambda key: tx(_TR_VIEW, key, c.lang)
    _db_launcher(c, list(_TR_WIND), _TR_WIND)
    _tr_open(c)
    _tr_unfold(c)
    _tr_said(c, f"{T('here')} {T('framedN').replace('{n}', '3')}", 'three flights')
    _tr_lines(c, 'in plan')
    c.eq(c.js(_TR_TILT)['button'], ['3D', T('tilted')], 'the toggle on the map, saying the tilted view', what='button')
    _tr_tilt(c, 'at rest')
    r = c.js(_TR_TILT)
    c.eq([r['tilted'], r['button'], r['touch']], [True, ['2D', T('flat')], 'auto'], 'tilted; the button goes back to the plan; a finger on the drawing scrolls the page', what='tilted')
    c.ok(r['under'] in (None, 'hidden'), r['under'], 'the map under the drawing is hidden', what='under')
    c.ok(set(r['marks']) >= {'LFXC'}, r['marks'], 'the aerodrome marks are there, at their place', what='marks')
    at_rest = _tr_factor(c, r['say'], T)
    _tr_fits(c, 'tilted')
    c.shot(f'K3525_inclinee_{c.width}_{c.lang}.png')
    c.js(f"() => {{ document.querySelector('{_TR_FL} .trk-fold > summary').click() }}")
    c.page.click(f'{_TR_FL} .trk-list li:first-child button')
    c.until(f"!!document.querySelector('{_TR_FL} canvas.trk-coupe')", what='the profile of the chosen flight')
    c.eq(_tr_factor(c, c.js(_TR_TILT)['say'], T), at_rest, 'choosing a flight does not move the view nor its factor', what='chosen')
    c.page.click(f'{_TR_FL} .trk-list li:first-child button')
    c.page.click(f'{_TR_FL} .trk-3d')
    r = c.js(_TR_TILT)
    c.eq([r['tilted'], r['button'], r['say']], [False, ['3D', T('tilted')], None], '« 2D » gives the map back', what='back')
    _tr_lines(c, 'back in plan')
    # the winding flights, each alone: framed on itself
    for reg, name in (('F-XQ78', 'tour'), ('F-XQ56', 'allerretour')):
        c.page.select_option(f'{_TR_FL} .trk-bar select:first-of-type', '=' + reg.replace('-', ''))
        _tr_said(c, f"{T('here')} {T('framed1')}", reg)
        _tr_tilt(c, name)
        _tr_factor(c, c.js(_TR_TILT)['say'], T)
        _tr_show(c)
        c.wait(500)
        c.shot(f'K3525_{name}_{c.width}_{c.lang}.png')
        c.page.click(f'{_TR_FL} .trk-3d')  # back in plan: the count sentence is the first under the map again
    c.check_errors()
    # without the tiles: the same view, never a silent absence
    c.page.route(re.compile(r'^https://tiles\.openfreemap\.org/'), lambda route: route.abort())
    _tr_open(c)
    _tr_unfold(c)
    _tr_said(c, T('here'), 'without the tiles: no frame to count in')
    _tr_tilt(c, 'without the tiles')
    r = c.js(_TR_TILT)
    c.eq([r['tilted'], r['marks'][:1]], [True, ['LFXC']], 'the tilted view and its marks on the plain background', what='offline')
    c.shot(f'K3525_horsligne_{c.width}_{c.lang}.png')


# ---------------------------------------------------------------- the tracks kept with the reports, on Compagnie › Flotte
FLEET = r'''
globalThis.window = globalThis;
const [F, M, T] = await Promise.all([process.argv[2], process.argv[3], process.argv[4]].map(u => import(u)));
const track = [[[46.4, -0.7, 300], [46.0, -0.1, 9000], [45.6, 0.6, 300]]];
const rep = (o = {}) => M.fromReport({ metadata: { date: o.date || '2031-06-12' }, aircraft: [{ registration: o.reg || 'F-XQ12', type: 'BE20' }],
  timeline: { offBlock: o.off || '08:00', tz: 'Z' }, airline: o.airline ?? 'default', airlineKind: o.kind || 'sog', by: o.by || 'abc',
  measured: { fuelKg: 100, flightId: o.id || 'own', startUtc: `${o.date || '2031-06-12'}T08:00:00Z`, endUtc: `${o.date || '2031-06-12'}T08:38:00Z`,
    ...(o.noTrack ? {} : { track: o.track || track }) } });
const flights = [rep({ id: 'crew-bare', by: 'def', noTrack: true }), rep(), rep({ id: 'other', airline: 'zz', off: '09:00' }),
  rep({ id: 'perso', kind: 'perso', off: '10:00' }), rep({ id: 'outside', reg: 'N999ZZ', off: '11:00' }),
  rep({ id: 'old', airline: '', off: '12:00', date: '2031-05-01', reg: 'F-XQ34' }), rep({ id: 'false', off: '13:00', track: [[[99, 0, 1]]] })];
const regs = ['FXQ12', 'FXQ34', 'FXQ56'];
const shown = F.fleetKept(flights, { regs, airline: 'default' });
const merged = T.mergeTracks([], T.keptTracks(shown)).tracks;
const perso = [rep({ id: 'mine', kind: 'perso', airline: 'perso', by: 'def' }), rep({ id: 'theirs', kind: 'perso', airline: 'perso', off: '09:00' })];
process.stdout.write(JSON.stringify({
  shown: shown.map(e => [e.flightId, e.registration, e.by, e.minutes]),
  merged: merged.map(t => [t.id, t.by]),
  choice: T.aircraftOf(merged).map(a => a.key),
  perso: F.fleetKept(perso, { regs, airline: 'perso', personal: true, me: 'DEF' }).map(e => e.flightId),
}));
'''


@case('K3526', 'SOG-0993 which kept tracks Compagnie › Flotte may show (modules/aircraft/fleet_tracks.js): the reports on an aircraft of the fleet of the OPEN company only — never '
      'another company, never a personal report, never an aircraft outside the fleet; of two reports of one flight the one with the track; in « Personnel » only mine; the selector '
      'offers only the aircraft that have a kept track', 'K', tags=('aircraft',), static=True,
      rule='the ergonomist, 30 Dec 2026: « seuls les trajets gardés d\'aéronefs de la flotte de la compagnie ouverte »; Sécurisation: nothing leaves the company')
def k3526(c):
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    args = [(c.root / 'modules' / p).as_uri() for p in ('aircraft/fleet_tracks.js', 'flightlog/model.js', 'stats/tracks.js')]
    with tempfile.TemporaryDirectory() as td:
        js = Path(td) / 'run.mjs'
        js.write_text(FLEET, encoding='utf-8')
        out = subprocess.run([node, str(js), *args], capture_output=True, encoding='utf-8', timeout=120)
    c.ok(out.returncode == 0, out.stderr[-600:], 'the module runs in node', what='node')
    g = json.loads(out.stdout)
    c.eq(g['shown'], [['own', 'F-XQ12', 'ABC', 38], ['old', 'F-XQ34', 'ABC', 38]],
         'the fleet of the open company: not the other company, the personal report, the aircraft outside the fleet, nor a false track; a report without company (before '
         'companies) counts, as for the state of the aircraft', what='shown')
    c.eq(g['merged'], [['own', 'ABC'], ['old', 'ABC']], 'the most recent first, who kept it', what='merged')
    c.eq(g['choice'], ['FXQ12', 'FXQ34'], 'the selector: only aircraft with a kept track (F-XQ56 of the fleet has none)', what='choice')
    c.eq(g['perso'], ['mine'], 'in « Personnel » only my own reports', what='personal')


def _kept_report(n, day, time, reg, typ, by, airline='', bend=0.0, top=9000):
    r = _fs_report(n, day, time, reg, typ, 38, 'LFXD', 300, airline)
    pts = [[46.40 + (45.60 - 46.40) * i / 10 + bend * (i * (10 - i)) / 25, -0.70 + (0.60 + 0.70) * i / 10,
            300 if i in (0, 10) else top] for i in range(11)]
    r[1]['by'] = by
    r[1]['measured'] = {'fuelKg': 90, 'flightId': n, 'startUtc': f'{day}T{time}:00Z', 'endUtc': f'{day}T{time[:2]}:38:00Z',  # on the hour
                        'track': [[[round(a, 4), round(b, 4), h] for a, b, h in pts]]}
    return r


_KEPT = [('K-1', '2031-06-12', '10:00', 'F-XQ12', 'BE20', 'DEF', '', 0.18, 21000), ('K-2', '2031-06-10', '11:00', 'F-XQ78', 'EC45', 'GHI', '', -0.15, 2500),
         ('K-3', '2031-05-28', '12:00', 'F-XQ34', 'DHC6', 'JKL', '', 0.3, 8500), ('K-4', '2031-06-11', '13:00', 'N999ZZ', 'BE20', 'MNO', '', 0.0, 9000),
         ('K-5', '2031-06-11', '14:00', 'F-XQ56', 'BE20', 'PQR', 'zz', 0.0, 9000)]
_FT = '[data-module=aircraft] [data-fleet-block]'


def _ft_open(c, extra):
    c.open('aircraft?view=fleet', docs=_fs_docs() + extra, wait=False, app='company', aero_extra=_FS_AERO)
    _fs_marks(c)


def _ft_words(c, key):
    return norm(tx(_TR_VIEW, key, c.lang))


@case('K3527', 'SOG-0993 Compagnie › Flotte shows the tracks the pilots kept with their reports, in the view of Mes vols: the selector (only the aircraft with a kept track), the '
      'altitude legend, the company sentence with the flights in the frame, the list folded with who kept each, plan and tilted view, the chosen flight with its profile; no folder '
      'button; a report that cannot be read is said, never silent; four languages, nothing overflowing at 390',
      'K', tags=('flightlog', 'aircraft'), designs=('standard',), screens=True, langs4=True, night=False,
      rule='the user, 30 Dec 2026 (tracks 2D, 3D with a selector: aircraft, period, zone); the ergonomist: the same block as Mes vols, the company sentence, the trigram, no folder '
      'button; « un compte rendu illisible n\'est jamais muet »; nothing of another company')
def k3527(c):
    c.page.clock.install(time=_FS_TODAY)
    no_examples(c)
    bad = _fs_report('X-999A', '2031-06-13', '10:00', 'F-XQ12', 'BE20', 60, 'LFXC', None, '')
    bad[1]['aircraft'][0]['callsign'] = {'toString': 1, 'valueOf': 1}
    _ft_open(c, [_kept_report(*k) for k in _KEPT] + [bad])
    said = f"{_ft_words(c, 'keptFleet')} {_ft_words(c, 'framedN').replace('{n}', '3')}"
    _tr_said(c, said, 'the company sentence, three flights in the frame', fl=_FT)
    r = c.js(f"""() => {{ const col = document.querySelector('{_FT} .trk-col'), sel = col.querySelectorAll('.trk-bar select');
      return [[...sel[0].options].map(o => o.value), sel[1].value, col.querySelectorAll('.trk-legend span').length, !!col.querySelector('.trk-pick, input[type=file]'),
        col.querySelector('.trk-fold').open, [...col.querySelectorAll('.trk-list button')].map(b => [b.children[0].textContent, b.lastElementChild.textContent])] }}""")
    c.eq(r, [['*', '=FXQ12', '=FXQ34', '=FXQ78'], '30d', 4, False, False, [['F-XQ12', 'DEF'], ['F-XQ78', 'GHI'], ['F-XQ34', 'JKL']]],
         'the aircraft that have a kept track; 30 days; the legend; no folder button; the list folded, the most recent first with who kept it; nothing of the other '
         'company nor of an aircraft outside the fleet', what='block')
    note = norm(tx('modules/aircraft/costs_view.js', 'unread1', c.lang)) + '.'
    c.eq([t for t in c.js(f"() => [...document.querySelectorAll('{_FT} .trk-note')].map(p => p.textContent)") if norm(t) == note] != [], True,
         'the unreadable report is said under the tracks, with the sentence of the costs', what='unreadable')
    _tr_fits(c, 'rest', fl=_FT)
    _tr_lines(c, 'at rest', fl=_FT)
    c.shot(f'K3527_plan_{c.width}_{c.lang}.png')
    c.page.click(f'{_FT} .trk-3d')
    c.until(f"!!document.querySelector('{_FT} .trk-tilt canvas')", what='the tilted view')
    _tr_show(c, fl=_FT)
    c.shot(f'K3527_inclinee_{c.width}_{c.lang}.png')
    c.page.click(f'{_FT} .trk-3d')
    c.js(f"() => {{ document.querySelector('{_FT} .trk-fold > summary').click() }}")
    c.page.click(f'{_FT} .trk-list li:first-child button')
    c.until(f"""() => {{ const k = document.querySelector('{_FT} canvas.trk-coupe'); if (!k || !k.width || !k.height) return false;
      const d = k.getContext('2d').getImageData(0, 0, k.width, k.height).data; return d.some((v, i) => i % 4 === 3 && v > 0) }}""", timeout=20000, what='the profile is drawn')
    _tr_fits(c, 'chosen', fl=_FT)
    c.shot(f'K3527_vol_{c.width}_{c.lang}.png')
    c.check_errors()


@case('K3528', 'SOG-0993 Compagnie › Flotte with no kept track in the period: the block stays and says it, the selector still there (a longer period shows the '
      'flight); without any kept track at all, nothing is added to the map', 'K', tags=('flightlog', 'aircraft'), designs=('standard',), screens=True, langs4=True, night=False,
      rule='the ergonomist, 30 Dec 2026: « pas de carte vide muette » — « Aucun trajet gardé sur la période choisie. », one sentence for every period; « rien sans trajet gardé »')
def k3528(c):
    c.page.clock.install(time=_FS_TODAY)
    no_examples(c)
    _ft_open(c, [])
    c.wait(1000)
    c.eq(c.count(f'{_FT} .trk-col, {_FT} .trk-bar, {_FT} .trk'), 0, 'no kept track: the map alone, as before', what='nothing')
    c.check_errors()
    _ft_open(c, [_kept_report('K-9', '2031-03-02', '10:00', 'F-XQ12', 'BE20', 'DEF')])
    _tr_said(c, _ft_words(c, 'noKept'), 'none in 30 days: said, the selector above naming the period', fl=_FT)
    c.eq(c.js(f"() => [document.querySelector('{_FT} .trk-bar').hidden, !!document.querySelector('{_FT} .trk-list')]"), [False, False],
         'the selector stays, no list', what='selector')
    c.eq(c.count(f'{_FT} .trk-legend'), 0, 'no track drawn: no altitude legend', what='legend')
    _tr_fits(c, 'none in the period', fl=_FT)
    _tr_show(c, fl=_FT)
    c.shot(f'K3528_periode_{c.width}_{c.lang}.png')
    c.page.select_option(f'{_FT} .trk-bar select:nth-of-type(2)', 'all')
    _tr_said(c, f"{_ft_words(c, 'keptFleet')} {_ft_words(c, 'framed1')}", 'the whole time: the flight is there', fl=_FT)
    c.eq(c.count(f'{_FT} .trk-legend span'), 4, 'the legend comes back with the lines', what='legend back')
    c.check_errors()


# SOG-1021: the paper of a profile is the one of the design and of the tone: the pixel of its corner against --sog-chart-bg (the same reading as N431)
_TR_TONE = """(sel) => { const k = document.querySelector(sel); if (!k || !k.width) return 'none';
  const p = k.getContext('2d').getImageData(1, 1, 1, 1).data, x = document.createElement('canvas').getContext('2d');
  x.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--sog-chart-bg').trim(); x.fillRect(0, 0, 1, 1);
  const q = x.getImageData(0, 0, 1, 1).data;
  return p[3] === 255 && [0, 1, 2].every(i => Math.abs(p[i] - q[i]) < 3) ? 'tone' : `${[...p]} for ${[...q]}` }"""


@case('K3529', 'Mes vols: the altitude profile of a chosen track takes the colours of the design and of the tone — opened in a dark tone, and when the design or the tone changes while it is on '
      'the screen', 'K', tags=('flightlog',), designs=('standard',), screens=True, langs4=False,
      rule='SOG-1021: the profile stayed white on a dark screen; modules/maps/lib/profile_embed.js `profilePen`, `followTheme`; the workshop of the missions: N431')
def k3529(c):
    c.page.clock.install(time=_FS_TODAY)
    no_examples(c)
    sel = f'{_TR_FL} canvas.trk-coupe'
    put = lambda d, t: c.js("([d, t]) => { document.documentElement.dataset.design = d; document.documentElement.dataset.tone = t }", [d, t])
    is_tone = lambda w: c.until(f"({_TR_TONE})('{sel}') === 'tone'", timeout=20000, what=w)
    _db_launcher(c, list(_TR_FILES), _TR_FILES)
    _tr_open(c)
    put('standard', 'night')
    _tr_unfold(c)
    c.until(f"!!document.querySelector('{_TR_FL} .trk-fold > summary')", timeout=20000, what='the list of the tracks')
    c.js(f"() => {{ document.querySelector('{_TR_FL} .trk-fold > summary').click() }}")
    c.page.click(f'{_TR_FL} .trk-list li:first-child button')
    is_tone('opened by night: the paper of the night')
    c.js(f"document.querySelector('{sel}').scrollIntoView({{block: 'center'}})")
    c.shot(f'K3529_nuit_{c.width}.png')
    for d, t in (('standard', 'day'), ('aqua', 'night'), ('tactique', 'day'), ('standard', 'day')):
        put(d, t)
        is_tone(f'{d}, {t}: the profile follows without a touch')
        if (d, t) != ('standard', 'day'):
            c.shot(f'K3529_{d}_{t}_{c.width}.png')
    c.check_errors()
