"""Area K - the SIGMET reader (frame/lib/sigmet.js): the public feed of aviationweather.gov (no account, no key) read into ONE form.

Rules covered
  * K2386 an outsized feed (too many items, rings, points of a ring, or points in all) is an UNREADABLE feed: the reader throws a
    `badFeed` error and never returns a cut list (the store then rests and keeps no copy); a feed at the limits is read whole.
  * K2385 the two families of the feed, international (isigmet) and American (airsigmet), read into one form; a malformed item is
    dropped, never half read; the text of a field is cut and cleaned (it reaches a screen); the point-in-area test follows the
    antimeridian and the levels; invented data only (LFXC and LFXD are not used: no airfield here).
"""
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from lib import case

SCRIPT = """import(process.argv[2]).then(S => {
  const o = {};
  const ring = [{ lon: 10, lat: 40 }, { lon: 12, lat: 40 }, { lon: 12, lat: 42 }, { lon: 10, lat: 42 }];
  const iso = [
    { icaoId: 'lfff', firId: 'LFFF', firName: 'LFFF PARIS', validTimeFrom: 1000, validTimeTo: 5000, seriesId: '3', hazard: 'TS', qualifier: 'EMBD', base: null, top: 45000, geom: 'AREA', coords: ring, dir: 'SW', spd: '5', chng: 'NC', rawSigmet: 'WSFR31 LFFF 231500\\u0007 ABC SFC/FL100 VALID 231500/231900' },
    { icaoId: 'YMMC', firId: 'YMMM', firName: 'YMMM MELBOURNE', validTimeFrom: 1000, validTimeTo: 5000, seriesId: 'W06', hazard: 'TURB', qualifier: 'SEV', base: 20000, top: 30000, geom: 'AREAS', coords: [ring, [{ lon: 179, lat: -10 }, { lon: -179, lat: -10 }, { lon: -179, lat: -12 }, { lon: 179, lat: -12 }]], dir: null, spd: null, chng: 'INTSF', rawSigmet: 'MOV E 231500/231900 2000FT/5000FT' },
    { icaoId: 'XXXX', validTimeFrom: 9000, validTimeTo: 1000, hazard: 'TS', coords: ring },
    { icaoId: 'XXXX', validTimeFrom: 1000, validTimeTo: 5000, hazard: '', coords: ring },
    { icaoId: 'XXXX', validTimeFrom: 'x', validTimeTo: 5000, hazard: 'TS', coords: ring },
    { icaoId: 'BAD1', validTimeFrom: 1000, validTimeTo: 5000, hazard: 'VA', qualifier: 'ERUPTION MT IBU', coords: [{ lon: 1, lat: 1 }, { lon: 2, lat: 2 }] },
    { icaoId: 'BAD2', validTimeFrom: 1000, validTimeTo: 5000, hazard: 'ICE', coords: [{ lon: 1, lat: 1 }, { lon: 2, lat: 2 }, { lon: 3, lat: 99 }] },
    null, 3, 'x'
  ];
  const r = S.readIsigmets(iso);
  o.count = r.length;
  o.first = [r[0].icaoId, r[0].hazard, r[0].hazardClass, r[0].baseFt, r[0].topFt, r[0].areas.length, r[0].areas[0].length, r[0].change, r[0].moveDir, r[0].moveSpd, r[0].id, JSON.stringify(r[0].raw), r[0].levelText];
  o.second = [r[1].areas.length, r[1].baseFt, r[1].topFt, r[1].change, r[1].moveDir, r[1].levelText];
  o.levels = ['SFC/FL100', 'TOP FL300/450 MOV E', 'FL240/FL340', 'SFC/2000FT', '231500/231900', 'VALID 231500/231900 FL', '', 'ABV FL450'].map(x => S.readIsigmet({ validTimeFrom: 1, validTimeTo: 2, hazard: 'TS', rawSigmet: x }).levelText);
  o.noArea = [r[2].icaoId, r[2].areas.length, r[2].qualifier, r[3].areas.length];
  o.inputs = [S.readIsigmets(null).length, S.readIsigmets({}).length, S.readIsigmets({ data: iso }).length, S.readSigmets(iso, 'nope').length, S.readSigmets(iso, 'isigmet').length];
  const air = [
    { icaoId: 'KKCI', alphaChar: 'I', seriesId: 'UNIFORM 1', validTimeFrom: 1000, validTimeTo: 5000, airSigmetType: 'SIGMET', hazard: 'TURB', altitudeHi1: null, altitudeHi2: 40000, altitudeLow1: 32000, altitudeLow2: null, movementDir: 180, movementSpd: 0, severity: 5, coords: ring, rawAirSigmet: 'WSUS04 KKCI' },
    { icaoId: 'KKCI', seriesId: '73C', validTimeFrom: 1000, validTimeTo: 5000, airSigmetType: 'SIGMET', hazard: 'CONVECTIVE', altitudeHi1: 43000, altitudeHi2: 43000, altitudeLow1: null, altitudeLow2: null, coords: ring }
  ];
  const a = S.readAirSigmets(air);
  o.air = [a.length, a[0].kind, a[0].hazardClass, a[0].baseFt, a[0].topFt, a[0].severity, a[0].moveDir, a[0].qualifier, a[1].baseFt, a[1].topFt, a[1].hazardClass, a[1].levelText];
  o.classes = ['TS', 'ts', 'TURB', 'ICE', 'MTW', 'VA', 'TC', 'DS', 'CONVECTIVE', 'ZZ', null, 7].map(S.hazardClass);
  o.active = [S.isActive(r[0], 999), S.isActive(r[0], 1000), S.isActive(r[0], 5000), S.isActive(r[0], 5001), S.isActiveSoon(r[0], 500, 600), S.isActiveSoon(r[0], 500, 400), S.isActiveSoon(r[0], 6000, 10)];
  o.contains = [S.contains(r[0], 41, 11), S.contains(r[0], 43, 11), S.contains(r[0], 41, 13), S.contains(r[0], 41, 11, 50000), S.contains(r[0], 41, 11, 30000),
    S.contains(r[1], 41, 11, 25000), S.contains(r[1], 41, 11, 31000), S.contains(r[1], 41, 11, 10000), S.contains(r[1], -11, 180), S.contains(r[1], -11, -180), S.contains(r[1], -11, 178), S.contains(r[1], -11, 170),
    S.contains(r[2], 0, 0), S.contains(null, 1, 1), S.contains(r[0], 'x', 11), S.contains(r[0], 41, null)];
  o.bbox = [S.bbox(r[0]), S.bbox({ areas: r[1].areas.slice(1) }), S.bbox(r[2]), S.bbox(null)];
  const R = x => x.map(e => ({ t0: Math.round(e.t0 * 1e4) / 1e4, t1: Math.round(e.t1 * 1e4) / 1e4, nmOk: e.toNm > e.fromNm && e.fromNm >= 0 }));
  const pt = (lat, lon) => ({ lat, lon });
  o.cross = [R(S.crossings(r[0], pt(41, 8), pt(41, 14))), R(S.crossings(r[0], pt(45, 8), pt(45, 14))), R(S.crossings(r[0], pt(40.5, 10.5), pt(41.5, 11.5))), R(S.crossings(r[0], pt(41, 8), pt(41, 14), 50000)),
    R(S.crossings(r[0], pt(41, 8), pt(41, 14), 30000)), R(S.crossings(r[1], pt(-11, 170), pt(-11, -170), 25000)), R(S.crossings(r[2], pt(41, 8), pt(41, 14))), R(S.crossings(null, pt(41, 8), pt(41, 14))), R(S.crossings(r[0], pt(41, 8), null)),
    S.crosses(r[0], pt(41, 8), pt(41, 14)), S.crosses(r[0], pt(45, 8), pt(45, 14))];
  const nmOne = S.crossings(r[0], pt(41, 10), pt(41, 12))[0];
  o.nm = [Math.round(nmOne.toNm), nmOne.fromNm];
  o.hazardNoMutation = JSON.stringify(iso[0].coords) === JSON.stringify(ring);
  process.stdout.write(JSON.stringify(o));
}).catch(err => { console.error(String(err && err.stack || err)); process.exit(3) })"""


@case('K2385', 'The SIGMET reader (frame/lib/sigmet.js) reads the two families of the public feed of aviationweather.gov into ONE form, drops a malformed item, tests a point against the area and the levels across the antimeridian',
      'K', tags=('data', 'sigmet'), static=True,
      rule='the user, 24 Dec 2026: a source for SIGMET that needs no account, and a reader for its data; no field of a file is trusted (CLAUDE.md)')
def k2385(c):
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    lib = (c.root / 'frame' / 'lib' / 'sigmet.js').as_uri()
    with tempfile.TemporaryDirectory() as td:
        js = Path(td) / 'run.mjs'
        js.write_text(SCRIPT, encoding='utf-8')
        out = subprocess.run([node, str(js), lib], capture_output=True, encoding='utf-8', timeout=60)
    c.ok(out.returncode == 0, out.stderr[-400:], 'the module runs in node', what='node')
    got = json.loads(out.stdout)
    c.eq(got['count'], 4, 'of ten entries, the two good ones and the two without geometry stay; reversed hours, no hazard, a text for hours, null, a number and a string are dropped', what='count')
    c.eq(got['first'], ['LFFF', 'TS', 'ts', None, 45000, 1, 4, 'NC', None, 5, 'LFFF:3:1000', json.dumps('WSFR31 LFFF 231500  ABC SFC/FL100 VALID 231500/231900'), 'SFC/FL100'],
         'an international SIGMET: the identifier upper case, the hazard and its class, no base is null, the ring read, a number written as text read (spd), the control character of the text cleaned (dir « SW » is not a number)', what='first')
    c.eq(got['second'], [2, 20000, 30000, 'INTSF', None, '2000FT/5000FT'], 'a geom AREAS gives two rings, the levels as given, a null direction stays null, the levels as the message writes them (the hours before them are not taken for levels)', what='second')
    c.eq(got['noArea'], ['BAD1', 0, 'ERUPTION MT IBU', 0], 'a ring of two points, or with a latitude of 99, gives no area (never a half-drawn one); the item stays with its qualifier', what='no area')
    c.eq(got['inputs'], [0, 0, 4, 0, 4], 'null, an empty object, a { data } wrapper, an unknown family and a known one', what='inputs')
    c.eq(got['air'], [2, 'airsigmet', 'turb', 32000, 40000, 5, 180, 'SIGMET', None, 43000, 'conv', ''],
         'an American SIGMET: the base is the lowest of the two low altitudes, the top the highest of the two high ones, none is null', what='airsigmet')
    c.eq(got['classes'], ['ts', 'ts', 'turb', 'ice', 'mtw', 'va', 'tc', 'dust', 'conv', 'other', 'other', 'other'], 'the closed classes of a hazard, any case, unknown or absent = other', what='classes')
    c.eq(got['active'], [False, True, True, False, True, False, False], 'valid between its two hours, both included; « soon » is the overlap with the horizon', what='active')
    c.eq(got['contains'], [True, False, False, False, True, True, False, False, True, True, False, False, False, False, False, False],
         'in the ring, out of it, above the top, between the levels, across the antimeridian (180 and -180 inside, 178 outside), a bad point is outside', what='contains')
    b = got['bbox']
    c.eq([b[0], b[1], b[2], b[3]], [{'south': 40, 'north': 42, 'west': 10, 'east': 12}, {'south': -12, 'north': -10, 'west': 179, 'east': -179}, None, None],
         'the box of a ring; west greater than east when the area crosses the antimeridian; null without an area', what='bbox')
    c.eq(got['levels'], ['SFC/FL100', 'FL300/450', 'FL240/FL340', 'SFC/2000FT', '', '', '', ''],
         'the levels as the message writes them: surface, flight levels or feet with their unit; hours and a lone « ABV FL450 » are not levels', what='level text')
    t = lambda a, b, ok=True: {'t0': a, 't1': b, 'nmOk': ok}
    c.eq(got['cross'], [[t(0.3333, 0.6667)], [], [t(0, 1)], [], [t(0.3333, 0.6667)], [t(0.45, 0.55)], [], [], [], True, False],
         'a segment that enters and leaves a small area between two points (one third to two thirds), one that stays out, one inside from end to end, the levels filter it, across the antimeridian, no area, a bad segment', what='crossings')
    c.eq(got['nm'], [91, 0], 'the distances are in nautical miles from the start of the segment (2 degrees of longitude at 41 degrees north, about 91 NM); a segment that starts on the edge is inside from its start', what='nm')
    c.ok(got['hazardNoMutation'], got['hazardNoMutation'], 'the reader does not change what it is given', what='no mutation')


SCRIPT_HOURS = """import(process.argv[2]).then(S => {
  const ring = [{ lon: 10, lat: 40 }, { lon: 12, lat: 40 }, { lon: 12, lat: 42 }, { lon: 10, lat: 42 }];
  const one = (i, extra = {}) => ({ icaoId: 'LFFF', seriesId: String(i), validTimeFrom: 1000, validTimeTo: 5000, hazard: 'TS', coords: ring, ...extra });
  const feed = [one(1), one(2, { validTimeTo: 1.8e15 }), one(3), one(4, { validTimeFrom: -1.8e15 }), one(5, { validTimeFrom: 2e11 })];
  const o = {};
  const got = S.readSigmetsCounted ? S.readSigmetsCounted(feed, 'isigmet') : null;
  o.counted = got ? [got.items.map(s => s.series), got.skipped] : null;
  o.plain = S.readSigmets(feed, 'isigmet').map(s => s.series);
  o.shows = S.readIsigmets(feed).every(s => !!new Date(s.fromS * 1000).toISOString() && !!new Date(s.toS * 1000).toISOString());
  o.edge = [S.readIsigmets([one(6, { validTimeTo: 1e11 })]).length, S.readIsigmets([one(7, { validTimeTo: 1e11 + 1 })]).length];
  o.air = got ? S.readSigmetsCounted([{ icaoId: 'KKCI', seriesId: '1', validTimeFrom: 1000, validTimeTo: 1.8e15, airSigmetType: 'SIGMET', hazard: 'CONVECTIVE', coords: ring }], 'airsigmet').skipped : null;
  o.other = got ? [S.readSigmetsCounted(null, 'isigmet').skipped, S.readSigmetsCounted(feed, 'unknown').skipped, S.readSigmetsCounted([], 'isigmet').skipped] : null;
  process.stdout.write(JSON.stringify(o));
}).catch(err => { console.error(String(err && err.stack || err)); process.exit(3) })"""


@case('K3711', 'The SIGMET reader (frame/lib/sigmet.js) drops an element whose hours the date cannot show (validTimeTo in microseconds, 1.8e15: toISOString would throw in every screen that shows it and the SIGMET map would not be drawn), keeps the good ones of the same feed, and COUNTS what it dropped (readSigmetsCounted: skipped), so the head of the map never says a total it cannot stand behind',
      'K', tags=('data', 'sigmet'), static=True,
      rule='Sécurisation, 31 Dec 2026 (a single element of the world feed with hours out of range stopped the SIGMET map); the ergonomist: the dropped element is never lost in silence, it goes through the count of the read ones')
def k3711(c):
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    lib = (c.root / 'frame' / 'lib' / 'sigmet.js').as_uri()
    with tempfile.TemporaryDirectory() as td:
        js = Path(td) / 'run.mjs'
        js.write_text(SCRIPT_HOURS, encoding='utf-8')
        out = subprocess.run([node, str(js), lib], capture_output=True, encoding='utf-8', timeout=60)
    c.ok(out.returncode == 0, out.stderr[-400:], 'the module runs in node', what='node')
    got = json.loads(out.stdout)
    c.eq(got['counted'], [['1', '3'], 3], 'of five elements, the two good ones are read; the hours of 1.8e15 seconds, of minus 1.8e15 and of 2e11 are out of the range a date can show: three dropped, counted', what='counted')
    c.eq(got['plain'], ['1', '3'], 'readSigmets keeps its form (a list) and reads the same two', what='plain')
    c.ok(got['shows'], got['shows'], 'every hour that is read can be written as a date (no RangeError in the screens)', what='shows')
    c.eq(got['edge'], [1, 0], 'the bound is 1e11 seconds (the year 5138): at the bound it is read, one second over it is dropped', what='edge')
    c.eq(got['air'], 1, 'the American family counts its dropped element the same way', what='airsigmet')
    c.eq(got['other'], [0, 0, 0], 'no list, an unknown family or an empty list: nothing dropped', what='nothing')


SCRIPT_LIMITS = """import(process.argv[2]).then(S => {
  const o = {};
  const L = S.LIMITS;
  const pts = n => Array.from({ length: n }, (_, i) => ({ lat: 40 + (i % 50) / 100, lon: 10 + Math.floor(i / 50) / 100 + (i % 2) / 1000 }));
  const item = (coords, i = 0) => ({ icaoId: 'LFFF', seriesId: String(i), validTimeFrom: 1000, validTimeTo: 5000, hazard: 'TS', coords });
  const kinds = { isigmet: S.readIsigmets, airsigmet: S.readAirSigmets };
  /** What a read gives: the number of items read, or the error mark. */
  const probe = (fn, json) => { try { return fn(json).length; } catch (e) { return [e.badFeed === true, e.message]; } };
  o.limits = [L.items, L.rings, L.points, L.total];
  o.items = [probe(S.readIsigmets, Array.from({ length: L.items }, (_, i) => item(pts(3), i))), probe(S.readIsigmets, Array.from({ length: L.items + 1 }, (_, i) => item(pts(3), i))),
    probe(S.readAirSigmets, Array.from({ length: L.items + 1 }, (_, i) => item(pts(3), i)))];
  o.points = [probe(S.readIsigmets, [item(pts(L.points))]), probe(S.readIsigmets, [item(pts(L.points + 1))]), probe(S.readAirSigmets, [item(pts(L.points + 1))])];
  const ringsOf = n => Array.from({ length: n }, () => pts(4));
  o.rings = [probe(S.readIsigmets, [item(ringsOf(L.rings))]), probe(S.readIsigmets, [item(ringsOf(L.rings + 1))])];
  const per = 100, nItems = L.total / per / 2;
  const total = extra => Array.from({ length: nItems + extra }, (_, i) => item([pts(per), pts(per)], i));
  o.total = [probe(S.readIsigmets, total(0)), probe(S.readIsigmets, total(1))];
  o.family = ['isigmet', 'airsigmet'].map(k => probe(j => S.readSigmets(j, k), Array.from({ length: L.items + 1 }, (_, i) => item(pts(3), i))));
  o.single = probe(x => [S.readIsigmet(x)], item(pts(L.points + 1)));
  o.wrapper = probe(S.readIsigmets, { data: Array.from({ length: L.items + 1 }, (_, i) => item(pts(3), i)) });
  o.unknown = S.readSigmets(Array.from({ length: L.items + 1 }, (_, i) => item(pts(3), i)), 'nope').length;
  process.stdout.write(JSON.stringify(o));
}).catch(err => { console.error(String(err && err.stack || err)); process.exit(3) })"""


@case('K2386', 'The SIGMET reader treats an outsized feed (too many items, rings, points of a ring, or points in all) as an unreadable feed: it throws a badFeed error and never returns a cut list',
      'K', tags=('data', 'sigmet'), static=True,
      rule='Securisation, 24 Dec 2026 (S4): the reader bounds the items, the rings and the points; an outsized feed is « unreadable », so the store rests and never keeps a copy of it')
def k2386(c):
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    lib = (c.root / 'frame' / 'lib' / 'sigmet.js').as_uri()
    with tempfile.TemporaryDirectory() as td:
        js = Path(td) / 'run.mjs'
        js.write_text(SCRIPT_LIMITS, encoding='utf-8')
        out = subprocess.run([node, str(js), lib], capture_output=True, encoding='utf-8', timeout=120)
    c.ok(out.returncode == 0, out.stderr[-400:], 'the module runs in node', what='node')
    got = json.loads(out.stdout)
    bad = [True, 'unreadable feed']
    c.eq(got['limits'], [2000, 24, 400, 200000], 'the limits are published (items, rings of an item, points of a ring, points in all)', what='limits')
    c.eq(got['items'], [2000, bad, bad], 'a feed of 2000 items is read whole, 2001 is an unreadable feed (both families), never the first 2000', what='items')
    c.eq(got['points'], [1, bad, bad], 'a ring of 400 points is read, one of 401 makes the feed unreadable', what='points')
    c.eq(got['rings'], [1, bad], 'an item of 24 rings is read, one of 25 makes the feed unreadable', what='rings')
    c.eq(got['total'], [1000, bad], 'a feed at 200000 points in all is read, one point-bearing item more makes it unreadable (each item well inside its own limits)', what='total')
    c.eq(got['family'], [bad, bad], 'readSigmets, by family, gives the same error', what='by family')
    c.eq(got['single'], bad, 'a single item that is outsized throws too, it is never half read', what='single item')
    c.eq(got['wrapper'], bad, 'a { data } wrapper is bounded like a bare array', what='wrapper')
    c.eq(got['unknown'], 0, 'an unknown family still gives an empty list (nothing is read, nothing to bound)', what='unknown family')
