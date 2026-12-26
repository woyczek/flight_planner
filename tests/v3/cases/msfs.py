"""Area K - Microsoft Flight Simulator prototype (`simulators/msfs/`): position and actual fuel burn, STATIC cases only.

Ids `K3020` ... `K3029`: the range the relay gave on 24 Dec 2026. Nothing here starts a browser, a launcher, a network connection or a real
simulator: the fake transport of `simulators/msfs/fake_sim.py` and raw samples written by hand. The journal is written by a port of the FlyWithLua
script `simulators/xplane/flywithlua/FuelPhaseMonitor.lua` 0.4.0 (`simulators/msfs/fpm_recorder.py`).

Rules covered
  * K3020 the header is the script's header, column for column; K3021 number and CSV formatting; K3022 the phase logic on hand-written vectors;
    K3023 the file (name, header once, refusal on a foreign header, the columns `modules/stats/phases.js` needs, the flags);
    K3024 the position contract; K3025 the reader status (closed codes, no path); K3026 no network and no real simulator;
    K3027 lot 0, Little Navmap linked to MSFS; K3028 units and the type designator; K3029 a synthetic flight end to end.

NOTE for the relay: `tests/v3/lib.py` `CASE_FILES` does not name this file yet (the brief forbids editing existing files): add 'msfs' there when the cases are numbered.
"""
import ast
import csv
import io
import json
import re
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

from lib import ROOT, case

LUA = ROOT / 'simulators' / 'xplane' / 'flywithlua' / 'FuelPhaseMonitor.lua'
FOLDER = ROOT / 'simulators' / 'msfs'
WALL0 = 1798106400          # 2026-12-24T10:00:00Z
MONTH_FILE = 'FuelPhaseMonitor_v0.4_MSFS_2026-12.csv'


def _msfs():
    """The modules of the prototype, imported as the package `simulators.msfs` (the repository root on the path)."""
    import importlib
    root = str(ROOT)
    if root not in sys.path:
        sys.path.insert(0, root)
    names = ('transport', 'simvars', 'fake_sim', 'fpm_recorder', 'fpm_vectors', 'fpm_lua_header', 'reader')
    return SimpleNamespace(**{n: importlib.import_module('simulators.msfs.' + n) for n in names})


def _rows(text):
    return list(csv.DictReader(io.StringIO(text)))


def _first_diff(a, b):
    """None when the two lists are equal, else (index, a[index], b[index])."""
    for i in range(max(len(a), len(b))):
        x = a[i] if i < len(a) else '<missing>'
        y = b[i] if i < len(b) else '<missing>'
        if x != y:
            return (i, x, y)
    return None


def _snap(**kw):
    """A complete hand-made reading in SimVar units: a single piston in the cruise."""
    s = {'lat': 47.5, 'lon': 1.25, 'alt_ft': 3500.0, 'agl_ft': 3000.0, 'on_ground': False, 'heading_true': 90.0, 'track_true': 92.0,
         'gs_kt': 100.0, 'ias_kt': 98.0, 'tas_kt': 102.0, 'pressure_alt_ft': 3600.0, 'vs_fpm': 0.0, 'sim_time': 500.0,
         'engine_count': 1, 'engine_type': 0, 'ff_pph': [55.0], 'rpm': [2300.0], 'throttle_pct': [75.0], 'n1_pct': [0.0], 'n2_pct': [0.0],
         'mixture_pct': [100.0], 'combustion': [True], 'gear_handle': False, 'flaps_pct': 0.0, 'fuel_total_lb': 220.462,
         'title': 'Cessna 172 Skyhawk', 'atc_id': 'F-TEST', 'atc_model': 'C172', 'paused': False, 'replay': False}
    s.update(kw)
    return s


@case('K3020', 'MSFS journal (1): the header of the port is the header of FuelPhaseMonitor.lua 0.4.0, column for column, in the same order; the script must be in the repository',
      'K', static=True, tags=('msfs',),
      rule='Placeholder id. The journal of a MSFS flight is READ by modules/stats/phases.js by column NAME and shares its files and its reader with the X-Plane journal: a column added, '
           'dropped or moved in the port, or a script header changed without the port, silently breaks the reader or the comparison of the two simulators. The script header is BUILT in Lua '
           '(a fixed list, the METRIC_COLUMNS with their 4th flag giving min_/max_/sd_, the position names, the ENGINE_COLUMNS, the two last names): the case parses that construction from '
           'simulators/xplane/flywithlua/FuelPhaseMonitor.lua and compares it with fpm_recorder.HEADER (and the column tables, the version, the timings, the phases). Red before: no '
           'fpm_recorder module (the import fails); and RED while the script is not in the repository (this case FAILS, never skips: the script must be landed first)')
def msfs01(c):
    M = _msfs()
    c.ok(LUA.is_file(), 'the script is absent', 'simulators/xplane/flywithlua/FuelPhaseMonitor.lua is in the repository (it is the reference of the port)',
         'the reference script must be in the repository', what='script')
    parsed = M.fpm_lua_header.parse(LUA.read_text(encoding='utf-8'))
    R = M.fpm_recorder
    c.eq(_first_diff(R.HEADER, parsed['header']), None, 'the first column that differs (index, port, script)', what='header')
    c.eq(len(R.HEADER), len(parsed['header']), 'same number of columns', what='column count')
    c.eq(list(map(tuple, R.METRIC_COLUMNS)), [tuple(x) for x in parsed['metric']], 'METRIC_COLUMNS (key, name, digits, min/max/sd flag)', what='metric table')
    c.eq(list(map(tuple, R.ENGINE_COLUMNS)), [tuple(x) for x in parsed['engine']], 'ENGINE_COLUMNS (key, name, digits)', what='engine table')
    c.eq((R.VERSION, (R.SAMPLE_SEC, R.WINDOW_SEC, R.MAX_GAP_SEC), list(R.PHASES)), (parsed['version'], tuple(parsed['timing']), parsed['phases']),
         'version, (sample, window, max gap) seconds, phase names', what='constants')
    c.eq(R.HEADER[0], 'schema_version', 'first column', what='first')
    c.eq(R.HEADER[-2:], ['quality_flags', 'end_reason'], 'the two last columns', what='last')


@case('K3021', 'MSFS journal (2): number formatting as string.format (%.Nf), integer counters printed 3 and not 3.0, CSV quoting of a comma, a quote and a line break — on a hand-made window',
      'K', static=True, tags=('msfs',),
      rule='Placeholder id. The script formats with string.format("%.Nf") and prints its integer counters through tostring (3, never 3.0); a text field is quoted when it holds a comma, a '
           'quote or a line break, the quote doubled. A Python port that printed 3.0 for the window number, or that left a registration like F-"T,1" unquoted, would shift every column of '
           'the row for the reader. Red before: no fpm_recorder module (the import fails)')
def msfs02(c):
    M = _msfs()
    R = M.fpm_recorder
    c.eq([R.fmt(None, 1), R.fmt(float('nan'), 1), R.fmt(float('inf'), 2), R.fmt('abc', 1), R.fmt(43.2, 1), R.fmt(0.18, 4), R.fmt(4921.2598, 0), R.fmt(47.0, 6), R.fmt(-0.04, 1), R.fmt(1.25), R.fmt(2.5, 0), R.fmt(7, 2)],
         ['', '', '', '', '43.2', '0.1800', '4921', '47.000000', '-0.0', '1.2', '2', '7.00'], 'fmt: nothing for a missing or non-finite value, else %.Nf (default 1 digit, C rounding)', what='fmt')
    c.eq([R.csv(None), R.csv(''), R.csv('a'), R.csv('a,b'), R.csv('say "hi"'), R.csv('l1\nl2'), R.csv('x\ry'), R.csv(3), R.csv(3.0), R.csv(0.25), R.csv(15)],
         ['', '', 'a', '"a,b"', '"say ""hi"""', '"l1\nl2"', '"x\ry"', '3', '3', '0.25', '15'], 'csv: quoted only when needed, quotes doubled, 3.0 printed 3', what='csv')
    doc = M.fpm_vectors.load()
    vec = {'name': 'quoting', 'base': {'tail': 'F-"T,1"', 'file': 'Aircraft/My, "Plane"/x.acf'}, 'steps': [{'n': 16}]}
    with tempfile.TemporaryDirectory() as d:
        res = M.fpm_vectors.play(doc, vec, d)
    c.eq(len(res['rows']), 1, 'sixteen 1 s samples = fifteen intervals = one window of 15 s', what='rows')
    row = res['rows'][0]
    c.eq((row['registration'], row['aircraft_file']), ('F-"T,1"', 'Aircraft/My, "Plane"/x.acf'), 'the quoted fields read back unchanged', what='quoting round trip')
    line = res['text'].splitlines()[1]
    c.ok('"F-""T,1"""' in line, line[:200], 'the registration is written "F-""T,1"""', 'the quote is doubled inside quotes', what='raw line')
    c.eq([row['window'], row['sample_count'], row['engine_count'], row['duration_sec']], ['1', '15', '1', '15.00'], 'integer counters without a decimal point, durations with two decimals', what='counters')
    c.eq(len(next(csv.reader(io.StringIO(line)))), len(R.HEADER), 'the row has as many cells as the header', what='cells')


@case('K3022', 'MSFS journal (3): the phase logic on the hand-written vectors of vectors/phases_basic.json (windows of 15 s, pause, engines off, take-off, taxi hold, cruise hold, gap)',
      'K', static=True, tags=('msfs',),
      rule='Placeholder id. The port must cut, name and close windows exactly as the script does. The vectors are RAW samples in the units the script reads (kg/s, ratios, m, m/s, knots) and their expected '
           'facts were DERIVED BY HAND from process_interval / candidate / commit of the Lua (each expected value has its reasoning in a `why` field), not produced by running the port; the same '
           'file is meant to be played by the real script (vectors/run_fpm.lua, not run here). Red before: no fpm_recorder / fpm_vectors module (the import fails); a faithful port is green')
def msfs03(c):
    M = _msfs()
    doc = M.fpm_vectors.load()
    names = [v['name'] for v in doc['vectors']]
    c.ok(len(names) >= 6 and len(set(names)) == len(names), names, 'at least six vectors with distinct names', 'the vector file', what='vectors')
    for vec in doc['vectors']:
        with tempfile.TemporaryDirectory() as d:
            res = M.fpm_vectors.play(doc, vec, d)
        exp = vec['expect']
        rows = res['rows']
        c.eq(len(rows), exp['n_rows'], f'{vec["name"]}: number of rows', what=vec['name'] + ' rows')
        c.eq(len({r['flight_id'] for r in rows}), exp.get('flights', 1), f'{vec["name"]}: number of distinct flight_id', what=vec['name'] + ' flights')
        for i, want in enumerate(exp['rows']):
            for col, val in want.items():
                if col == 'why':
                    continue
                c.eq(rows[i][col], val, f'{vec["name"]}, row {i + 1}, column {col}: {want.get("why", "")}', what=f'{vec["name"]} row {i + 1} {col}')


@case('K3023', 'MSFS journal (4): the file — a name the stats reader accepts, the header written once, a foreign header refused (write-failed), the columns phases.js needs, and the quality flags the port sets on complete MSFS samples',
      'K', static=True, tags=('msfs',),
      rule='Placeholder id. (a) The file name FuelPhaseMonitor_v0.4_MSFS_YYYY-MM.csv must match the NAME rule of tools/regen/stats.py (the rule is read from that file, not copied); '
           '(b) the header is written once, on an empty file, and an existing file with another header is NEVER appended to (the script refuses; the status says error / write-failed and the file is '
           'left as it was); (c) the columns phase, flight_id, mean_fuel_flow_kg_h, fuel_kg that modules/stats/phases.js requires are in the header. (d) QUALITY FLAGS — DECIDED by the ergonomics session (24 Dec 2026): '
           'MSFS has no throttle_used_ratio, so simvars.to_raw fills `used` from the throttle lever; a COMPLETE MSFS window therefore has quality_flags EMPTY (modules/stats/phases.js eligibleFor ends with '
           '`return !r.quality_flags`), and a window where the throttle was not read for one sample has throttle_missing;throttle_partial;used_missing;used_partial (see also K3039). '
           'Red before: `used` was None, so every complete window carried used_missing;used_partial')
def msfs04(c):
    M = _msfs()
    R = M.fpm_recorder
    text = (ROOT / 'tools' / 'regen' / 'stats.py').read_text(encoding='utf-8')
    m = re.search(r"^NAME = re\.compile\(r'([^']+)'\)", text, re.M)
    c.ok(m is not None, 'the NAME rule is not found in tools/regen/stats.py', 'NAME = re.compile(r\'…\')', 'the file name rule', what='NAME rule')
    name = re.compile(m.group(1))
    c.eq(R.file_name(WALL0), MONTH_FILE, 'the file of 24 Dec 2026 (UTC month)', what='file name')
    c.ok(name.fullmatch(MONTH_FILE) is not None and name.fullmatch(R.file_name(WALL0 + 40 * 86400)) is not None, MONTH_FILE, 'accepted by NAME', 'the stats reader accepts the name', what='NAME match')
    js = (ROOT / 'modules' / 'stats' / 'phases.js').read_text(encoding='utf-8')
    for col in ('phase', 'flight_id', 'mean_fuel_flow_kg_h', 'fuel_kg'):
        c.ok(col in R.HEADER and f"'{col}'" in js, col, f'{col} in the header and named in phases.js', 'the columns the reader needs', what='column ' + col)
    doc = M.fpm_vectors.load()
    vec = {'name': 'file', 'steps': [{'n': 32}, {'command': 'flush'}]}
    with tempfile.TemporaryDirectory() as d:
        res = M.fpm_vectors.play(doc, vec, d)
        lines = res['text'].splitlines()
        c.eq((lines[0], len(lines), sum(1 for x in lines if x.startswith('schema_version'))), (','.join(R.HEADER), 4, 1), 'header, then three rows (15 s, 15 s, 1 s), header once', what='file lines')
        # an existing file with the right header and no row: rows are appended, the header is not repeated
        Path(d, 'second').mkdir()
        Path(d, 'second', MONTH_FILE).write_text(','.join(R.HEADER) + '\n', encoding='utf-8')
        res2 = M.fpm_vectors.play(doc, vec, str(Path(d, 'second')))
        c.eq((len(res2['text'].splitlines()), res2['text'].count('schema_version')), (4, 1), 'a file that already has the header is appended to', what='existing header')
        # a foreign header: refused, file untouched, status error / write-failed
        Path(d, 'third').mkdir()
        foreign = 'wrong,header\n'
        Path(d, 'third', MONTH_FILE).write_text(foreign, encoding='utf-8')
        res3 = M.fpm_vectors.play(doc, vec, str(Path(d, 'third')))
        c.eq(Path(d, 'third', MONTH_FILE).read_text(encoding='utf-8'), foreign, 'the foreign file is left as it was', what='foreign file')
        c.eq(res3['recorder'].status(), {'state': 'error', 'cause': 'write-failed'}, 'a header mismatch is a write failure', what='status')
        # flags on complete MSFS samples (used filled from the throttle lever), then with one throttle reading missing
        snaps = M.fake_sim.synthetic_flight()
        t0 = M.fake_sim.TIMELINE['cruise'] + 30
        clock = {'t': 0}
        Path(d, 'flags').mkdir()
        rec = R.FpmRecorder(str(Path(d, 'flags')), now=lambda: WALL0 + clock['t'])
        for i in range(40):
            clock['t'] = i
            rec.feed(M.simvars.to_raw(snaps[t0 + i], WALL0 + i))
        rows = _rows(Path(d, 'flags', MONTH_FILE).read_text(encoding='utf-8'))
        c.ok(len(rows) >= 2, len(rows), '>= 2 rows', 'the cruise gives windows', what='rows')
        c.eq(sorted({r['quality_flags'] for r in rows}), [''], 'complete MSFS samples: no flag (used is the throttle ratio)', what='quality_flags')
        Path(d, 'unread').mkdir()
        rec = R.FpmRecorder(str(Path(d, 'unread')), now=lambda: WALL0 + clock['t'])
        for i in range(20):
            clock['t'] = i
            snap = dict(snaps[t0 + i], throttle_pct=[None]) if i == 5 else snaps[t0 + i]
            rec.feed(M.simvars.to_raw(snap, WALL0 + i))
        rows = _rows(Path(d, 'unread', MONTH_FILE).read_text(encoding='utf-8'))
        c.eq(rows[0]['quality_flags'], 'throttle_missing;throttle_partial;used_missing;used_partial', 'one throttle reading missing: the window carries the throttle and used flags', what='unread throttle')


@case('K3024', 'MSFS position (1): to_position gives the contract of tools/sim_position.py — the same keys as the X-Plane reading, source msfs, null for an unknown field, none for a 0/0 or out-of-globe position, true track only when moving',
      'K', static=True, tags=('msfs',),
      rule='Placeholder id. The position of MSFS must be the SAME contract as GET /__setup/sim/position (SOG-0447, SOG-0048, SOG-0622): an unknown field is null (never 0 nor « in flight »), a position '
           'that is not a latitude and a longitude, or 0°/0° (the simulator menu), is none, the heading is the TRUE heading, the track the true track when moving (gs >= 1.943844492 kt, the 1 m/s of X-Plane) else the '
           'true heading, the indicated speed never negative. The key set is compared with what sim_position.xplane() returns on a fake web API (as I59 does), so a key added there is noticed here. '
           'Red before: no simvars module (the import fails)')
def msfs05(c):
    M = _msfs()
    sys.path.insert(0, str(ROOT / 'tools'))
    import sim_position as S
    P = M.simvars.to_position
    got = P(_snap(alt_ft=3500.4, agl_ft=3000.6, heading_true=90.4, track_true=95.6, gs_kt=100.2, ias_kt=99.6))
    c.eq(got, {'lat': 47.5, 'lon': 1.25, 'altFt': 3500, 'aglFt': 3001, 'onGround': False, 'headingDeg': 90, 'trackDeg': 96, 'gsKt': 100, 'iasKt': 100, 'source': 'msfs'},
         'all fields, rounded integers, no `at` (the caller stamps it)', what='full position')
    c.ok(all(isinstance(got[k], int) and not isinstance(got[k], bool) for k in ('altFt', 'aglFt', 'headingDeg', 'trackDeg', 'gsKt', 'iasKt')), got, 'integers', 'rounded integers', what='integer types')
    still = P(_snap(gs_kt=1.0, heading_true=359.6, track_true=200.0, ias_kt=-3.0))
    c.eq((still['headingDeg'], still['trackDeg'], still['iasKt']), (0, 0, 0), 'at a stop the track is the true heading; 359.6 rounds to 360 and is 0; a negative indicated speed is 0', what='stopped')
    c.eq(P(_snap(gs_kt=1.95, heading_true=10.0, track_true=200.0))['trackDeg'], 200, 'moving (from 1 m/s = 1.943844492 kt): the true track', what='moving')
    c.eq(P(_snap(gs_kt=1.94, heading_true=10.0, track_true=200.0))['trackDeg'], 10, 'just under 1 m/s: the true heading', what='under 1 m/s')
    c.eq(P(_snap(gs_kt=None, heading_true=10.0, track_true=200.0))['trackDeg'], 10, 'unknown ground speed: the true heading', what='no gs')
    sparse = P({'lat': 47.5, 'lon': 1.25})
    c.eq({k: v for k, v in sparse.items() if k not in ('lat', 'lon')}, {'altFt': None, 'aglFt': None, 'onGround': None, 'headingDeg': None, 'trackDeg': None, 'gsKt': None, 'iasKt': None, 'source': 'msfs'},
         'a reading with only the position: everything else unknown (null), never 0', what='unknown fields')
    nan = P(_snap(alt_ft=float('nan'), ias_kt=float('inf')))
    c.eq((nan['altFt'], nan['iasKt']), (None, None), 'a non-finite field is unknown', what='non-finite')
    c.eq([P(_snap(lat=0.0, lon=0.0)), P(_snap(lat=0.005, lon=-0.005)), P(_snap(lat=91.0)), P(_snap(lon=-181.0)), P(_snap(lat=float('nan'))), P(_snap(lat=None)), P({}), P(_snap(lat=0.0, lon=0.5)) is None],
         [None, None, None, None, None, None, None, False], '0/0 (and both under 0.01 degrees), out of the globe, non-finite or missing: none; one coordinate at 0 is a place', what='no position')
    # the key set of the X-Plane reading, from a fake web API
    names = list(S.DATAREFS.values())
    vals = {'latitude': 46.0, 'longitude': 1.0, 'elevation': 1000.0, 'hpath': 90.0, 'true_psi': 90.0, 'groundspeed': 60.0, 'indicated_airspeed': 110.0, 'y_agl': 500.0, 'onground_any': 0}

    def fake(port, path):
        if path.startswith('/api/v2/datarefs?'):
            return {'data': [{'name': n, 'id': k} for k, n in enumerate(names, 1)]}
        return {'data': vals[names[int(path.split('/')[-2]) - 1].split('/')[-1]]}
    saved = S._get
    S._get = fake
    try:
        xp = S.xplane(8086)
    finally:
        S._get = saved
    c.ok(xp is not None, xp, 'a position', 'the fake X-Plane answers', what='xplane fake')
    c.eq(sorted(got), sorted(xp), 'the same keys as sim_position.xplane()', what='key set')
    c.eq(got['source'], 'msfs', 'source', what='source')


@case('K3025', 'MSFS reader (1): the status is {state, cause} from closed lists — every cause reachable with the fake transport — and never contains the output folder nor an error text',
      'K', static=True, tags=('msfs',),
      rule='Placeholder id. reader.status() is read by a screen that will print its own words from closed codes: state in transport.STATES, cause None or in transport.CAUSES. The case reaches, with '
           'the fake transport only, transport-missing (Unavailable), sim-absent, not-enabled (state off), paused, no-flight, recording and write-failed (a folder that cannot be written), and '
           'checks that the status holds no path (the folder string) and no free text, that every code the transport can raise gives a status in the closed lists, and that no position is given when '
           'the transport fails. Red before: no reader / transport / fake_sim module (the import fails)')
def msfs06(c):
    M = _msfs()
    T, F, Rd, R = M.transport, M.fake_sim, M.reader, M.fpm_recorder
    snaps = F.synthetic_flight()
    live = snaps[F.TIMELINE['engine_start'] + 5:]
    c.eq((T.STATES, 'transport-missing' in T.CAUSES, len(T.CAUSES)), (('recording', 'waiting', 'off', 'unreachable', 'error'), True, 11), 'the closed lists', what='lists')
    c.eq(set(T.CAUSES), {'sim-absent', 'transport-missing', 'transport-refused', 'read-failed', 'not-enabled', 'no-sim-flag', 'no-flight', 'paused', 'replay', 'clock-missing', 'write-failed'}, 'the causes', what='causes')

    def play(source, ticks, folder=None):
        t = {'n': 0}
        rec = R.FpmRecorder(folder, now=lambda: WALL0 + t['n']) if folder is not None else None
        rd = Rd.MsfsReader(F.FakeTransport(source), rec, clock=lambda: float(t['n']), wall=lambda: WALL0 + t['n'])
        for i in range(ticks):
            t['n'] = i
            rd.tick()
        return rd

    c.eq(Rd.MsfsReader(T.Unavailable()).status(), {'state': 'waiting', 'cause': 'no-flight'}, 'before any tick', what='before tick')
    rd = Rd.MsfsReader(T.Unavailable())
    rd.tick()
    c.eq((rd.status(), rd.position()), ({'state': 'unreachable', 'cause': 'transport-missing'}, None), 'no real transport yet', what='transport-missing')
    c.eq(play(['sim-absent'], 1).status(), {'state': 'unreachable', 'cause': 'sim-absent'}, 'the simulator is not running', what='sim-absent')
    c.eq(play(['not-enabled'], 1).status(), {'state': 'off', 'cause': 'not-enabled'}, 'the pilot did not enable it: off', what='not-enabled')
    c.eq(play(['no-flight'], 1).status(), {'state': 'waiting', 'cause': 'no-flight'}, 'the simulator is in its menu', what='no-flight')
    c.eq(play([dict(live[10], paused=True)], 1).status(), {'state': 'waiting', 'cause': 'paused'}, 'paused', what='paused')
    c.eq(play([dict(live[10], replay=True)], 1).status(), {'state': 'waiting', 'cause': 'replay'}, 'replay', what='replay')
    with tempfile.TemporaryDirectory() as d:
        rd = play(live, 10, d)
        c.eq(rd.status(), {'state': 'recording', 'cause': None}, 'live samples: recording', what='recording')
        c.ok(rd.position() is not None and rd.position()['source'] == 'msfs', rd.position(), 'a position with source msfs', 'position while reading', what='position')
        absent = str(Path(d) / 'folder-that-does-not-exist-9f3a')
        rd = play(live, 40, absent)
        st = rd.status()
        c.eq(st, {'state': 'error', 'cause': 'write-failed'}, 'a folder that cannot be written: error / write-failed', what='write-failed')
        c.ok('9f3a' not in json.dumps(st) and absent not in json.dumps(st), st, 'no folder string in the status', 'the status never holds a path', what='no path')
        c.ok('9f3a' not in repr(rd.status()) and set(st) == {'state', 'cause'}, st, 'keys state and cause only', 'closed shape', what='shape')
    for code in T.CAUSES:
        st = play([code], 1).status()
        c.ok(set(st) == {'state', 'cause'} and st['state'] in T.STATES and (st['cause'] is None or st['cause'] in T.CAUSES), st, 'closed lists', f'{code} gives a closed status', what='code ' + code)
    t = {'n': 0}
    rd = Rd.MsfsReader(F.FakeTransport(list(live[:3]) + ['read-failed']), None, clock=lambda: float(t['n']), wall=lambda: WALL0)
    for i in range(4):
        t['n'] = i
        rd.tick()
    c.eq((rd.position(), rd.status()), (None, {'state': 'unreachable', 'cause': 'read-failed'}), 'a failed read: no position, unreachable / read-failed', what='failed read')
    t['n'] = 0
    rd = Rd.MsfsReader(F.FakeTransport(list(live[:3])), None, clock=lambda: float(t['n']), wall=lambda: WALL0)
    rd.tick()
    t['n'] = 2.9
    ok_ = rd.position() is not None
    t['n'] = 3.1
    c.eq((ok_, rd.position()), (True, None), 'a position read 2.9 s ago is given, one read 3.1 s ago is not', what='3 s')


@case('K3026', 'MSFS prototype (5): no network and no real simulator — no import of socket, urllib, http, ctypes, subprocess or asyncio in simulators/msfs, and nothing outside it imports the prototype yet (the launcher is not wired)',
      'K', static=True, tags=('msfs',),
      rule='Placeholder id. The prototype has NO real transport: the protocol with the simulator is not known and the pilot has not consented to anything yet. A module of simulators/msfs/ that imports '
           'socket, urllib, http, ctypes, subprocess or asyncio (or calls __import__ / importlib) is a way to the network or to a DLL, and must be a decision, not an accident; and a file of the '
           'repository outside simulators/msfs/ and tests/v3/cases/msfs.py that imports the prototype is the launcher wired before its owner agreed (the changes to other owners\' files are PROPOSALS). '
           'Static scan (ast for the imports, regex for the wiring). Second lot: the pipe transport exists, so the named pipe path may be named, and opened with open(), in pipe_transport.py ONLY '
           '(and exactly one open() there, of PIPE_PATH); no other module names it or opens anything with `pipe` in its arguments. Red before: no module to scan (the folder holds no .py file)')
def msfs07(c):
    banned = {'socket', 'urllib', 'http', 'ctypes', 'subprocess', 'asyncio', 'ssl', 'requests', 'importlib', 'multiprocessing', 'xmlrpc', 'ftplib', 'smtplib'}
    files = sorted(FOLDER.glob('*.py'))
    c.ok(len(files) >= 10, [f.name for f in files], 'at least ten modules', 'the modules exist', what='modules')
    bad = []
    for f in files:
        src = f.read_text(encoding='utf-8')
        tree = ast.parse(src, filename=str(f))
        for node in ast.walk(tree):
            mods = []
            if isinstance(node, ast.Import):
                mods = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                mods = [node.module or '']
            for mod in mods:
                if mod.split('.')[0] in banned:
                    bad.append(f'{f.name}:{node.lineno} imports {mod}')
            if isinstance(node, ast.Name) and node.id == '__import__':
                bad.append(f'{f.name}:{node.lineno} uses __import__')
    marks = (r'\\.\pipe', r'\\\\.\\pipe')
    for f in files:
        src = f.read_text(encoding='utf-8')
        if f.name != 'pipe_transport.py' and any(mk in src for mk in marks):
            bad.append(f'{f.name} names the pipe path')
        for node in ast.walk(ast.parse(src)):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'open' and f.name != 'pipe_transport.py' and 'pipe' in ast.unparse(node).lower():
                bad.append(f'{f.name}:{node.lineno} opens something named pipe')
    c.eq(bad, [], 'forbidden imports or pipe use in simulators/msfs', what='imports')
    pt = (FOLDER / 'pipe_transport.py').read_text(encoding='utf-8')
    opens = [nd for nd in ast.walk(ast.parse(pt)) if isinstance(nd, ast.Call) and isinstance(nd.func, ast.Name) and nd.func.id == 'open']
    c.ok(any(mk in pt for mk in marks) and len(opens) == 1 and 'PIPE_PATH' in ast.unparse(opens[0]), len(opens), 'the pipe path in pipe_transport.py and one open(PIPE_PATH ...)', 'the one place that opens the pipe', what='pipe open')
    code, out, err = c.git('ls-files', '*.py')
    c.eq(code, 0, 'git ls-files', what='git')
    wired = []
    pat = re.compile(r'simulators[./\\]msfs|^\s*(?:from|import)\s+simulators\b', re.M)
    for rel in out.splitlines():
        if rel.startswith('simulators/msfs/') or rel == 'tests/v3/cases/msfs.py':
            continue
        p = ROOT / rel
        try:
            text = p.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        if pat.search(text):
            wired.append(rel)
    c.eq(wired, [], 'files outside the prototype that name it (the launcher is not wired)', what='wiring')


@case('K3027', 'MSFS position (2), lot 0: Little Navmap linked to MSFS already gives a position — source lnm, true heading and indicated speed unknown; an inactive link or the menu position 0/0 gives none',
      'K', static=True, tags=('msfs',),
      rule='Placeholder id. LOT 0 GUARD, GREEN FROM THE START (it guards existing behaviour of tools/sim_position.lnm(); it needs no module of the prototype). A pilot of MSFS who runs Little Navmap with its web '
           'server already gets a position through /api/sim/info: lat/lon, indicated_altitude, ground_speed, heading (magnetic: headingDeg stays None, trackDeg takes it as the module documents), '
           'altitude_above_ground, on_ground; iasKt is None (SOG-0048: the indicated speed comes from X-Plane only). With "active": false (no simulator linked) or with 0°/0° (the MSFS main menu) there is none. '
           'The web API is SIMULATED (a fake _get, CONF isolated as I59 does). If this case ever goes red, the lot 0 promise to MSFS pilots is broken')
def msfs08(c):
    import os
    sys.path.insert(0, str(ROOT / 'tools'))
    import sim_position as S
    saved, saved_conf = S._get, S.CONF
    S.CONF = os.path.join(str(c.root), 'tests', 'v3', '.absent-sim-msfs08', '.sim.json')
    info = {'active': True, 'position': {'lat': 43.6, 'lon': 1.37}, 'indicated_altitude': 3500.0, 'ground_speed': 95.0, 'heading': 271.0, 'altitude_above_ground': 3000.0, 'on_ground': False}
    seen = []

    def make(payload):
        def fake(port, path):
            seen.append((port, path))
            return payload
        return fake
    try:
        S._get = make(info)
        got = S.lnm(8965)
        c.eq(got, {'lat': 43.6, 'lon': 1.37, 'altFt': 3500, 'aglFt': 3000, 'onGround': False, 'headingDeg': None, 'trackDeg': 271, 'gsKt': 95, 'iasKt': None, 'source': 'lnm'},
             'a position, source lnm, no true heading, no indicated speed', what='linked')
        c.eq(seen, [(8965, '/api/sim/info')], 'one request, to /api/sim/info', what='request')
        S._get = make(dict(info, active=False))
        c.eq(S.lnm(8965), None, 'not active: no simulator linked', what='inactive')
        S._get = make(dict(info, position={'lat': 0.0, 'lon': 0.0}))
        c.eq(S.lnm(8965), None, '0/0 (the main menu of MSFS): none', what='menu')
        S._get = make({'active': True})
        c.eq(S.lnm(8965), None, 'active without a position: none', what='no position')
    finally:
        S._get, S.CONF = saved, saved_conf


@case('K3028', 'MSFS reading (3): to_raw converts to the script\'s units — pounds per hour to kg/s, feet to metres, knots to m/s, percent to ratio, pounds to kg — fills used from the throttle, and the ICAO rule (C172 kept, a localisation key is UNKNOWN)',
      'K', static=True, tags=('msfs',),
      rule='Placeholder id. The recorder eats the units the X-Plane datarefs give: fuel flow in kg/s, altitudes in metres, speeds in m/s (indicated speed in knots, as the script reads it), levers as ratios 0..1, '
           'the tank in kg, the engine type as the X-Plane code the script tests (piston 0). A wrong factor makes a plausible but false journal (the flow is the point of the whole prototype). MSFS has no '
           'throttle_used_ratio: since 24 Dec `used` is the throttle lever ratio (decision of the ergonomics session; K3039), never an invented value. MSFS 2020 often gives a localisation key in ATC MODEL: only a string that looks like an ICAO type designator is the type, else UNKNOWN. '
           'Red before: no simvars module (the import fails)')
def msfs09(c):
    M = _msfs()
    raw = M.simvars.to_raw(_snap(ff_pph=[100.0], alt_ft=1000.0, agl_ft=500.0, gs_kt=100.0, tas_kt=120.0, ias_kt=95.0, pressure_alt_ft=1200.0, vs_fpm=-300.0, throttle_pct=[75.0], mixture_pct=[50.0],
                                 n1_pct=[0.0], n2_pct=[0.0], rpm=[2400.0], fuel_total_lb=220.462, flaps_pct=50.0, gear_handle=True, on_ground=True, sim_time=42.5), WALL0)
    c.eq(raw['ff'][0], 100.0 * 0.45359237 / 3600, 'pounds per hour to kg/s', tol=1e-9, what='ff')
    c.eq(raw['msl_m'], 304.8, 'feet to metres (altitude)', tol=1e-9, what='msl')
    c.eq(raw['agl_m'], 152.4, 'feet to metres (height above ground)', tol=1e-9, what='agl')
    c.eq(raw['gs_mps'], 100.0 / 1.943844492, 'knots to m/s (ground speed)', tol=1e-9, what='gs')
    c.eq(raw['tas_mps'], 120.0 / 1.943844492, 'knots to m/s (true airspeed)', tol=1e-9, what='tas')
    c.eq((raw['ias'], raw['vs'], raw['pressure_ft']), (95.0, -300.0, 1200.0), 'indicated speed stays in knots, vertical speed in ft/min, pressure altitude in feet', what='as read')
    c.eq(raw['throttle'][0], 0.75, 'percent to ratio (throttle)', tol=1e-12, what='throttle')
    c.eq(raw['mixture'][0], 0.5, 'percent to ratio (mixture)', tol=1e-12, what='mixture')
    c.eq(raw['flaps'], 0.5, 'percent to ratio (flaps)', tol=1e-12, what='flaps')
    c.eq(raw['tank'], 220.462 * 0.45359237, 'pounds to kg', tol=1e-9, what='tank')
    c.eq((raw['on_ground'], raw['gear'], raw['clock'], raw['paused'], raw['replay'], raw['engine_count'], raw['running'], raw['rpm']), (1, 1, 42.5, 0, 0, 1, [1], [2400.0]), 'flags as 0/1, clock = simulation time', what='scalars')
    c.eq(raw['used'], [0.75], 'MSFS has no throttle_used_ratio: `used` is the throttle lever ratio', tol=1e-12, what='used')
    c.eq((raw['profile'], raw['rpm_source'], raw['throttle_source']), ('MSFS', 'GENERAL ENG RPM', 'GENERAL ENG THROTTLE LEVER POSITION'), 'the free columns say the simulator', what='sources')
    c.eq(raw['etype'], [0], 'piston is the X-Plane code 0', what='etype piston')
    for other in (1, 2, 3, 5):
        code = M.simvars.to_raw(_snap(engine_type=other), WALL0)['etype'][0]
        c.ok(code not in (0, 1), code, 'a code that is neither 0 nor 1', f'MSFS engine type {other} is not a piston: no mixture is kept', what=f'etype {other}')
    c.eq((raw['icao'], raw['tail'], raw['file']), ('C172', 'F-TEST', 'Cessna 172 Skyhawk'), 'type, registration, title', what='aircraft')
    got = [M.simvars.to_raw(_snap(atc_model=m), WALL0)['icao'] for m in ('C172', 'TT:ATCCOM.AC_MODEL_C172.0.text', '', None, 'A320', 'b738', 'TOOLONG', 'C', 'B738\n')]
    c.eq(got, ['C172', 'UNKNOWN', 'UNKNOWN', 'UNKNOWN', 'A320', 'UNKNOWN', 'UNKNOWN', 'UNKNOWN', 'UNKNOWN'], 'a type designator is [A-Z][A-Z0-9]{1,3}, anything else is UNKNOWN', what='icao rule')


@case('K3029', 'MSFS journal (5): a synthetic flight end to end through the reader and the recorder — the phases come in order, one flight_id, the fuel total is the integral of the fake flow, the last window ends engines_off',
      'K', static=True, tags=('msfs',),
      rule='Placeholder id. The 830 one-second readings of fake_sim.synthetic_flight() (C172-like single piston: parked, start, taxi, take-off roll, climb, a stable cruise of 120 s, descent, approach with '
           'flaps and gear, landing roll, taxi, stop, engine off) go through MsfsReader.tick() into a temporary folder with a simulated wall clock. Expected: the successive phases of the rows, repeats '
           'merged, are STBY TAXI TAKEOFF CLIMB CRUISE DESCENT APPROACH LANDING TAXI STBY; one flight_id; the sum of fuel_kg equals the trapezoid integral of the fake fuel flow (the same integral the '
           'recorder computes) within 0.0001 kg per row (each row is rounded to 4 decimals); the last row ends engines_off and nothing is written after it. Red before: no reader / fake_sim / '
           'recorder module (the import fails)')
def msfs10(c):
    M = _msfs()
    snaps = M.fake_sim.synthetic_flight()
    c.ge(len(snaps), 800, 'a flight of at least 800 s', what='length')
    t = {'n': 0}
    with tempfile.TemporaryDirectory() as d:
        rec = M.fpm_recorder.FpmRecorder(d, now=lambda: WALL0 + t['n'])
        rd = M.reader.MsfsReader(M.fake_sim.FakeTransport(snaps), rec, clock=lambda: float(t['n']), wall=lambda: WALL0 + t['n'])
        for i in range(len(snaps)):
            t['n'] = i
            rd.tick()
        rows = _rows(Path(d, MONTH_FILE).read_text(encoding='utf-8'))
        status = rd.status()
    c.ge(len(rows), 40, 'about 50 windows for a 12 minute flight', what='rows')
    order = []
    for r in rows:
        if not order or order[-1] != r['phase']:
            order.append(r['phase'])
    c.eq(order, ['STBY', 'TAXI', 'TAKEOFF', 'CLIMB', 'CRUISE', 'DESCENT', 'APPROACH', 'LANDING', 'TAXI', 'STBY'], 'the phases in order', what='phase order')
    c.eq(len({r['flight_id'] for r in rows}), 1, 'one flight', what='flights')
    ff = [s['ff_pph'][0] * 0.45359237 / 3600 for s in snaps]
    integral = sum((ff[i] + ff[i + 1]) / 2 for i in range(len(ff) - 1))
    total = sum(float(r['fuel_kg']) for r in rows)
    c.eq(total, integral, 'sum of fuel_kg (kg) = trapezoid integral of the fake flow, tolerance 0.0001 kg per row', tol=0.0001 * len(rows), what='fuel total')
    c.ok(integral > 3.0, integral, '> 3 kg', 'the flight burns fuel (a vacuous integral proves nothing)', what='integral')
    c.eq(rows[-1]['end_reason'], 'engines_off', 'the last window closes on the engines off', what='last reason')
    c.eq([r['end_reason'] for r in rows if r['end_reason'] not in ('window', 'phase', 'candidate', 'engines_off')], [], 'no other reason in a clean flight (no pause, no gap, no reset)', what='reasons')
    c.eq(float(rows[-1]['end_sim_sec']) <= snaps[-1]['sim_time'] - 10, True, 'nothing is recorded in the last seconds after the engines-off close', what='nothing after')
    c.eq(status['state'], 'waiting', 'after the flight the reader waits', what='final state')


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Second lot (24 Dec 2026): the SimConnect pipe transport (own code), its fake server, the trial script, the throttle decision. Ids K3030 ... K3039.
# Nothing here opens a pipe: the transport is given a fake duplex stream (simulators/msfs/fake_simconnect.py).
def _simconnect():
    M = _msfs()
    import importlib
    for n in ('pipe_transport', 'fake_simconnect', 'trial_read'):
        setattr(M, n, importlib.import_module('simulators.msfs.' + n))
    return M


def _poll(pred, timeout=3.0):
    """True as soon as pred() is truthy (the reader thread of the transport runs on its own); False after `timeout` real seconds."""
    import time
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if pred():
            return True
        time.sleep(0.005)
    return bool(pred())


def _result(M, t):
    """('ok', snapshot) or ('code', transport code)."""
    try:
        return ('ok', t.snapshot())
    except M.transport.TransportError as e:
        return ('code', e.code)


def _session(M, **kw):
    """A fake server, a transport on its client stream, and the first snapshot() that connects (nothing to read yet)."""
    fake = M.fake_simconnect.FakeSimConnect(**{k: v for k, v in kw.items() if k in ('refuse', 'answer_open')})
    t = M.pipe_transport.PipeTransport(open_stream=fake.client_stream, protocol=kw.get('protocol', 5), clock=kw.get('clock', None) or time.monotonic)
    return fake, t


@case('K3030', 'SimConnect pipe (1): the Open frame is exact, byte for byte, for the protocols 4, 5 and 6 — header, 256-byte name, alias, version numbers',
      'K', static=True, tags=('msfs', 'pipe'),
      rule='The Open packet decides whether the simulator answers at all. Its bytes are written by hand here (little-endian: size 296 = 16 + 280, protocol, type 0xF0000001, send id, then the application name '
           'zero-padded to 256, a uint32 0, a uint8 0, the alias on 3 bytes, major, minor, build major, build minor) from the facts given for the three protocols (FSX_SP2 4: 10, 0, 61259, 0, XSF; KittyHawk 5: '
           '11, 0, 62651, 3, HK; SunRise 6: 12, 2, 282174, 999, RS), NOT produced by the encoder. CAVEAT: the field order of the Open payload comes from a model summary of a truncated page and is NOT proven '
           'before the real trial; this case proves the encoder follows what was decided, nothing more. Red before: no pipe_transport module (the import fails)')
def msfs_b1(c):
    P = _simconnect().pipe_transport
    head = lambda proto, sid: bytes([0x28, 0x01, 0, 0, proto, 0, 0, 0, 0x01, 0, 0, 0xF0, sid, 0, 0, 0])
    name = b'SOG Suite' + bytes(256 - 9)
    exp = {
        4: head(4, 1) + name + bytes([0, 0, 0, 0, 0]) + b'XSF' + bytes([10, 0, 0, 0, 0, 0, 0, 0, 0x4B, 0xEF, 0, 0, 0, 0, 0, 0]),
        5: head(5, 1) + name + bytes([0, 0, 0, 0, 0]) + b'HK\x00' + bytes([11, 0, 0, 0, 0, 0, 0, 0, 0xBB, 0xF4, 0, 0, 3, 0, 0, 0]),
        6: head(6, 1) + name + bytes([0, 0, 0, 0, 0]) + b'RS\x00' + bytes([12, 0, 0, 0, 2, 0, 0, 0, 0x3E, 0x4E, 0x04, 0, 0xE7, 0x03, 0, 0]),
    }
    for proto, want in exp.items():
        got = P.encode_open(proto, 1)
        c.eq(len(got), 296, f'protocol {proto}: size', what=f'open size {proto}')
        c.eq(got.hex(), want.hex(), f'protocol {proto}: the Open frame, byte for byte', what=f'open bytes {proto}')
    c.eq(P.encode_open(5, 7)[12:16], bytes([7, 0, 0, 0]), 'the send id is the 4th header field', what='send id')
    c.eq(sorted(P.PROTOCOLS), [4, 5, 6], 'the three protocols', what='protocols')
    try:
        P.encode_open(9, 1)
        refused = False
    except ValueError:
        refused = True
    c.ok(refused, 'protocol 9 was encoded', 'ValueError', 'an unknown protocol is refused', what='unknown protocol')


@case('K3031', 'SimConnect pipe (2): the definition, request and subscription frames are exact, and a string is latin1, zero-padded to its width, and an over-long or non-latin1 one is refused',
      'K', static=True, tags=('msfs', 'pipe'),
      rule='AddToDataDefinition 0x0C (define id, SimVar name 256, unit 256, data type, float32 epsilon 0, datum id 0xFFFFFFFF), RequestDataOnSimObject 0x0E (eight uint32: request, define, object 0, period 4 SECOND, '
           'flags, origin, interval, limit all 0) and SubscribeToSystemEvent 0x17 (client event id, name 256) are compared with bytes written by hand. A string that does not fit its fixed width (256 including its '
           'terminating zero: at most 255 characters) is REFUSED rather than allowed to overrun into the next field, and a character outside latin1 is refused rather than replaced. Red before: no pipe_transport module (the import fails)')
def msfs_b2(c):
    P = _simconnect().pipe_transport
    pad = lambda s: s + bytes(256 - len(s))
    add = P.encode_add_definition(5, 2, 1, 'PLANE LATITUDE', 'degrees', 4)
    want = bytes([0x20, 0x02, 0, 0, 5, 0, 0, 0, 0x0C, 0, 0, 0xF0, 2, 0, 0, 0, 1, 0, 0, 0]) + pad(b'PLANE LATITUDE') + pad(b'degrees') + bytes([4, 0, 0, 0, 0, 0, 0, 0, 0xFF, 0xFF, 0xFF, 0xFF])
    c.eq(add.hex(), want.hex(), 'AddToDataDefinition, FLOAT64', what='add definition')
    add_s = P.encode_add_definition(5, 3, 2, 'TITLE', '', 9)
    want_s = bytes([0x20, 0x02, 0, 0, 5, 0, 0, 0, 0x0C, 0, 0, 0xF0, 3, 0, 0, 0, 2, 0, 0, 0]) + pad(b'TITLE') + pad(b'') + bytes([9, 0, 0, 0, 0, 0, 0, 0, 0xFF, 0xFF, 0xFF, 0xFF])
    c.eq(add_s.hex(), want_s.hex(), 'AddToDataDefinition, STRING256 with an empty unit', what='add string')
    req = P.encode_request(5, 4, 1, 1)
    want_r = bytes([0x30, 0, 0, 0, 5, 0, 0, 0, 0x0E, 0, 0, 0xF0, 4, 0, 0, 0]) + bytes([1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
    c.eq(req.hex(), want_r.hex(), 'RequestDataOnSimObject: user object, period SECOND', what='request')
    sub = P.encode_subscribe(5, 5, 1, 'Pause')
    want_u = bytes([0x14, 0x01, 0, 0, 5, 0, 0, 0, 0x17, 0, 0, 0xF0, 5, 0, 0, 0, 1, 0, 0, 0]) + pad(b'Pause')
    c.eq(sub.hex(), want_u.hex(), 'SubscribeToSystemEvent', what='subscribe')
    c.eq(P.pack_string('abc', 8), b'abc\x00\x00\x00\x00\x00', 'zero padded to the width', what='padding')
    c.eq(P.pack_string('\u00e9', 4), b'\xe9\x00\x00\x00', 'latin1, one byte for e-acute', what='latin1')
    c.eq(len(P.pack_string('a' * 255, 256)), 256, '255 characters fit a 256-byte string (terminator kept)', what='fits')
    for bad, what in (('a' * 256, 'over-long'), ('\u03a9', 'not latin1'), ('a' * 8, 'width 8')):
        width = 8 if what == 'width 8' else 256
        try:
            P.pack_string(bad, width)
            refused = False
        except ValueError:
            refused = True
        c.ok(refused, f'{what} string was packed', 'ValueError', 'refused, never truncated nor replaced', what=what)
    try:
        P.encode_open(5, 1, app_name='x' * 300)
        refused = False
    except ValueError:
        refused = True
    c.ok(refused, 'a 300-character application name was packed', 'ValueError', 'the Open frame refuses an over-long name', what='open name')


@case('K3032', 'SimConnect pipe (3): a full session against the fake server — open, one core definition (documented SimVars, engines 1..4) and one for SIMULATION TIME, a tick gives the snapshot in the units asked, Pause and Sim events',
      'K', static=True, tags=('msfs', 'pipe'),
      rule='The encoder and the decoder are proven against each other through a fake SimConnect server that parses the client\'s bytes (sizes, types, protocol, send ids 1, 2, 3 ...), answers OPEN, records the '
           'definitions it receives and builds SIMOBJECT_DATA from THEM. Expected: send ids consecutive from 1; one core definition holding every SimVar of simvars.SIMVARS except sim_time, the indexed ones '
           'asked as NAME:1 .. NAME:4, strings as STRING256 with an empty unit, numbers as FLOAT64 in the unit of simvars; SIMULATION TIME alone in a second definition and request; Pause and Sim subscribed; the '
           'snapshot after a tick equals the fake flight\'s snapshot (engines trimmed to NUMBER OF ENGINES, booleans as numbers), has exactly the README\'s snapshot keys, replay None; Pause 1 gives paused True; '
           'Sim 0 (no flight) raises no-flight. Red before: no pipe_transport / fake_simconnect module (the import fails)')
def msfs_b3(c):
    M = _simconnect()
    P = M.pipe_transport
    fake, t = _session(M)
    c.eq(_result(M, t), ('code', 'no-flight'), 'connected, nothing read yet: waiting', what='first call')
    n_core = sum(4 if idx else 1 for key, _n, _u, idx in M.simvars.SIMVARS if key != 'sim_time')
    c.ok(_poll(lambda: len(fake.packets) >= n_core + 8), len(fake.packets), 'all setup packets received', 'the client writes its setup at once', what='setup')
    c.eq([p['send_id'] for p in fake.packets], list(range(1, 1 + n_core + 8)), 'send ids 1, 2, 3 ... one per packet (Open, core, request, time and rate definitions and requests, two events)', what='send ids')
    c.eq(fake.packets[0]['type'], 0x01, 'the first packet is Open', what='first')
    c.eq({p['protocol'] for p in fake.packets}, {5}, 'every packet carries the protocol asked', what='protocol')
    c.eq(fake.errors, [], 'the fake found nothing malformed in the client\'s bytes', what='client errors')
    core = fake.definitions[P.CORE_DEFINE_ID]
    c.eq(len(core), n_core, 'the core definition holds every documented SimVar, indexed ones four times', what='core size')
    names = [d['name'] for d in core]
    c.ok('SIMULATION TIME' not in names and 'ENG FUEL FLOW PPH:1' in names and 'ENG FUEL FLOW PPH:4' in names and 'ENG FUEL FLOW PPH:5' not in names and 'ENGINE TYPE' in names, names[:6],
         'no SIMULATION TIME, engines 1..4, ENGINE TYPE not indexed', 'the core definition', what='core names')
    by = {d['name']: d for d in core}
    c.eq((by['VERTICAL SPEED']['unit'], by['PLANE LATITUDE']['unit'], by['PLANE LATITUDE']['datatype'], by['TITLE']['unit'], by['TITLE']['datatype']), ('feet/minute', 'degrees', 4, '', 9), 'units and types as defined', what='units')
    c.eq(fake.definitions[P.TIME_DEFINE_ID], [{'name': 'SIMULATION TIME', 'unit': 'seconds', 'datatype': 4}], 'SIMULATION TIME alone', what='time definition')
    c.eq(fake.definitions[P.RATE_DEFINE_ID], [{'name': 'SIMULATION RATE', 'unit': 'number', 'datatype': 4}], 'SIMULATION RATE alone', what='rate definition')
    c.eq(fake.requests, {P.CORE_REQUEST_ID: P.CORE_DEFINE_ID, P.TIME_REQUEST_ID: P.TIME_DEFINE_ID, P.RATE_REQUEST_ID: P.RATE_DEFINE_ID}, 'one request per definition', what='requests')
    c.eq(sorted(fake.events.values()), ['Pause', 'Sim'], 'the two system events', what='events')
    snap = dict(M.fake_sim.synthetic_flight()[M.fake_sim.TIMELINE['cruise'] + 10], sim_rate=2.0)
    fake.tick(fake.values_from_snapshot(snap))
    c.ok(_poll(lambda: t.optional_alive('sim_time') is True and t.optional_alive('sim_rate') is True and _result(M, t)[0] == 'ok'), _result(M, t), 'a snapshot', 'a tick gives a snapshot', what='snapshot')
    got = _result(M, t)[1]
    c.eq(set(got), {k for k, _n, _u, _i in M.simvars.SIMVARS} | {'paused', 'replay', 'sim_rate'}, 'the keys of the README plus sim_rate', what='keys')
    c.eq({k: got[k] for k in snap if k not in ('paused', 'replay')}, {k: v for k, v in snap.items() if k not in ('paused', 'replay')}, 'the values are those the fake flight had (numbers for booleans)', what='values')
    c.eq(got['sim_rate'], 2.0, 'SIMULATION RATE served by the fake is in the snapshot (optional, not used by to_raw nor the recorder)', what='sim_rate')
    c.eq((got['paused'], got['replay'], len(got['ff_pph'])), (False, None, 1), 'not paused, replay unknown, engines trimmed to the count', what='flags')
    fake.event('Pause', 1)
    c.ok(_poll(lambda: _result(M, t)[0] == 'ok' and _result(M, t)[1]['paused'] is True), _result(M, t), 'paused True', 'the Pause event sets paused', what='pause')
    fake.event('Pause', 0)
    c.ok(_poll(lambda: _result(M, t)[0] == 'ok' and _result(M, t)[1]['paused'] is False), _result(M, t), 'paused False', 'and unsets it', what='unpause')
    fake.event('Sim', 0)
    c.ok(_poll(lambda: _result(M, t) == ('code', 'no-flight')), _result(M, t), 'no-flight', 'Sim 0: no flight loaded', what='sim off')
    fake.event('Sim', 1)
    c.ok(_poll(lambda: _result(M, t)[0] == 'ok'), _result(M, t), 'a snapshot again', 'Sim 1: back', what='sim on')
    t.close()


@case('K3033', 'SimConnect pipe (4): SIMULATION TIME refused gives sim_time None and the core intact; an exception on a core packet is transport-refused',
      'K', static=True, tags=('msfs', 'pipe'),
      rule='SIMULATION TIME is not in the 2020 documentation: it lives in its OWN definition and request. An EXCEPTION whose send id is one of THAT definition\'s packets marks it dead (sim_time None, time_alive False); the same for SIMULATION RATE (sim_rate), each killed alone: neither is verified in the documentation, and the rate is not used by to_raw nor the recorder '
           'and touches nothing else: the position and the other readings go on. An EXCEPTION on a core packet (here: PLANE LATITUDE refused) is a refusal of the whole session: transport-refused. The send id '
           'to packet map is the transport\'s: the fake answers with the send id of the offending packet. Red before: no pipe_transport / fake_simconnect module (the import fails)')
def msfs_b4(c):
    M = _simconnect()
    snap = M.fake_sim.synthetic_flight()[M.fake_sim.TIMELINE['cruise'] + 10]
    fake, t = _session(M, refuse=('SIMULATION TIME',))
    _result(M, t)
    fake.tick(fake.values_from_snapshot(snap))
    c.ok(_poll(lambda: _result(M, t)[0] == 'ok'), _result(M, t), 'a snapshot', 'the core still answers', what='core alive')
    got = _result(M, t)[1]
    c.eq((got['sim_time'], got['lat'], got['alt_ft'], t.time_alive), (None, snap['lat'], snap['alt_ft'], False), 'sim_time None, the rest intact, the time definition marked dead', what='time refused')
    t.close()
    snap = dict(snap, sim_rate=2.0)
    fake, t = _session(M, refuse=('SIMULATION RATE',))
    _result(M, t)
    fake.tick(fake.values_from_snapshot(snap))
    c.ok(_poll(lambda: t.optional_alive('sim_time') is True and _result(M, t)[0] == 'ok'), _result(M, t), 'a snapshot', 'the rate alone refused', what='rate refused')
    got = _result(M, t)[1]
    c.eq((got['sim_rate'], got['sim_time'], got['lat'], t.optional_alive('sim_rate'), t.optional_alive('sim_time')), (None, snap['sim_time'], snap['lat'], False, True),
         'sim_rate None, sim_time and the core intact', what='rate refused alone')
    t.close()
    fake, t = _session(M, refuse=('SIMULATION TIME',))
    _result(M, t)
    fake.tick(fake.values_from_snapshot(snap))
    c.ok(_poll(lambda: t.optional_alive('sim_rate') is True and _result(M, t)[0] == 'ok'), _result(M, t), 'a snapshot', 'the time alone refused', what='time refused alone')
    got = _result(M, t)[1]
    c.eq((got['sim_time'], got['sim_rate'], got['lat'], t.optional_alive('sim_time'), t.optional_alive('sim_rate')), (None, 2.0, snap['lat'], False, True),
         'the converse: sim_time None, sim_rate and the core intact', what='time refused alone')
    t.close()
    fake, t = _session(M)
    _result(M, t)
    fake.tick(fake.values_from_snapshot(snap))
    c.ok(_poll(lambda: t.time_alive is True and _result(M, t)[0] == 'ok'), _result(M, t), 'a snapshot', 'control', what='control')
    c.eq((_result(M, t)[1]['sim_time'], t.time_alive), (snap['sim_time'], True), 'accepted: sim_time read, time_alive True', what='time accepted')
    t.close()
    fake, t = _session(M, refuse=('PLANE LATITUDE',))
    _result(M, t)
    c.ok(_poll(lambda: _result(M, t) == ('code', 'transport-refused')), _result(M, t), 'transport-refused', 'an exception on a core packet refuses the session', what='core refused')
    t.close()


@case('K3034', 'SimConnect pipe (5): no OPEN answer within 5 s is transport-refused (injected clock, no real wait); before that the transport is waiting',
      'K', static=True, tags=('msfs', 'pipe'),
      rule='A simulator that accepts the pipe but never answers Open (a protocol it does not know) must end as transport-refused after 5 s, so that the trial can try the other protocol; before the deadline the '
           'answer is the waiting code no-flight (no OPEN yet). The clock is injected: the case moves it by hand and waits for nothing. Red before: no pipe_transport / fake_simconnect module (the import fails)')
def msfs_b5(c):
    M = _simconnect()
    clk = [100.0]
    fake = M.fake_simconnect.FakeSimConnect(answer_open=False)
    t = M.pipe_transport.PipeTransport(open_stream=fake.client_stream, protocol=5, clock=lambda: clk[0], open_timeout=5.0)
    c.eq(_result(M, t), ('code', 'no-flight'), 'just connected, no OPEN yet', what='t=0')
    clk[0] = 104.9
    c.eq(_result(M, t), ('code', 'no-flight'), '4.9 s: still waiting', what='t=4.9')
    clk[0] = 105.1
    c.eq(_result(M, t), ('code', 'transport-refused'), '5.1 s without OPEN: refused', what='t=5.1')
    c.eq(_result(M, t), ('code', 'transport-refused'), 'and it stays refused (the owner chooses another protocol)', what='sticky')
    t.close()
    c.ok(fake.closed_by_client, fake.closed_by_client, True, 'the stream is closed on refusal', what='closed')


@case('K3035', 'SimConnect pipe (6): QUIT and end of stream are sim-absent, an opener that fails (no pipe) is sim-absent, and the next call connects again',
      'K', static=True, tags=('msfs', 'pipe'),
      rule='When the simulator quits (QUIT frame) or the pipe ends (end of stream), the transport says sim-absent; when the pipe cannot be opened (FileNotFoundError or any OSError) it says sim-absent too; and the '
           'call after a sim-absent tries to connect again, so a pilot who starts MSFS after the trial script gets data without restarting anything. Red before: no pipe_transport / fake_simconnect module (the import fails)')
def msfs_b6(c):
    M = _simconnect()
    snap = M.fake_sim.synthetic_flight()[M.fake_sim.TIMELINE['cruise'] + 10]
    for how in ('quit', 'eof'):
        fake, t = _session(M)
        _result(M, t)
        fake.tick(fake.values_from_snapshot(snap))
        c.ok(_poll(lambda: _result(M, t)[0] == 'ok'), _result(M, t), 'a snapshot', 'control ' + how, what='control ' + how)
        getattr(fake, how)()
        c.ok(_poll(lambda: _result(M, t) == ('code', 'sim-absent')), _result(M, t), 'sim-absent', how + ' ends the session', what=how)
        c.eq(_result(M, t), ('code', 'no-flight'), 'the next call connects again (waiting for data)', what='reconnect call ' + how)
        c.eq(fake.sessions, 2, 'a second session was opened', what='reconnect ' + how)
        t.close()

    def missing():
        raise FileNotFoundError('no pipe')

    def denied():
        raise PermissionError('denied')
    for opener in (missing, denied):
        t = M.pipe_transport.PipeTransport(open_stream=opener)
        c.eq(_result(M, t), ('code', 'sim-absent'), 'an opener that fails: sim-absent', what=opener.__name__)
        c.eq(_result(M, t), ('code', 'sim-absent'), 'and it tries again at the next call', what=opener.__name__ + ' again')
    # an OLD reader thread, held blocked in a read, ends only after the transport was closed and used again: it must not touch the next session
    fake, t = _session(M)
    _result(M, t)
    c.ok(_poll(lambda: fake.setup_done and ('read',) in fake.order), fake.order[:2], 'the reader reads', 'session 1 is up', what='old: up')
    fake.hold_reads = True
    fake.tick(fake.values_from_snapshot(snap))          # a read now sticks in the fake
    _poll(lambda: False, 0.1)
    t.close()                                           # the stream is closed, the join gives up: the old thread is still blocked
    c.eq((_result(M, t), fake.sessions), (('code', 'no-flight'), 1), 'no second session while the old reader is alive: no-flight, the opener is not called', what='old: no second session')
    fake.release()                                      # the old thread now sees end of stream and ends
    got = []
    c.ok(_poll(lambda: got.append(_result(M, t)) or fake.sessions == 2), got[-1:], 'second session', 'the next session starts once the old reader is gone', what='old: reconnect')
    c.ok(_poll(lambda: fake.setup_done), fake.setup_done, True, 'the new setup is written', what='old: setup')
    c.eq(_result(M, t), ('code', 'no-flight'), 'the late end of the old thread did not make the new session sim-absent', what='old: not sim-absent')
    fake.tick(fake.values_from_snapshot(snap))
    c.ok(_poll(lambda: _result(M, t)[0] == 'ok'), _result(M, t), 'a snapshot', 'the new session reads its data', what='old: data')
    t.close()
    # the generation guard itself, without any waiting for a thread: a stale thread's failure and data are ignored
    fake, t = _session(M)
    _result(M, t)
    old = t._gen
    t._drop()
    t._fail('sim-absent', old, None)
    t._reset()
    t._fail('sim-absent', old, None)
    c.eq(t._error, None, 'an error reported for an older generation is ignored', what='stale fail')


@case('K3036', 'SimConnect pipe (7): a malformed frame (size under 12, size over 1 MiB, truncated data) is read-failed and the stream is closed; an unknown frame id is skipped by its size',
      'K', static=True, tags=('msfs', 'pipe'),
      rule='Everything read from the pipe is bounded: a received size under 12 (its own header) or over 1 MiB is read-failed, WITHOUT reading the announced body (the oversize case sends only the header: a '
           'transport that tried to read 2 MiB would hang and the case would fail); a SIMOBJECT_DATA whose length does not match its definition is read-failed; in each case the client closes the stream. A frame '
           'with an id the transport does not know is skipped by its announced size and the session goes on. Red before: no pipe_transport / fake_simconnect module (the import fails)')
def msfs_b7(c):
    M = _simconnect()
    snap = M.fake_sim.synthetic_flight()[M.fake_sim.TIMELINE['cruise'] + 10]
    for kind in ('short', 'oversize', 'truncated_data'):
        fake, t = _session(M)
        _result(M, t)
        c.ok(_poll(lambda: len(fake.packets) >= 10 and fake.setup_done), len(fake.packets), 'setup done', 'control', what='setup ' + kind)
        fake.malformed(kind)
        got = []
        c.ok(_poll(lambda: got.append(_result(M, t)) or got[-1] == ('code', 'read-failed')), got[-1:], 'read-failed', kind + ' frame', what=kind)    # measured = the last poll's answer: one more snapshot() would connect again
        c.ok(_poll(lambda: fake.closed_by_client), fake.closed_by_client, True, 'the stream is closed by the client', what='closed ' + kind)
        t.close()
    fake, t = _session(M)
    _result(M, t)
    fake.unknown_frame()
    fake.tick(fake.values_from_snapshot(snap))
    c.ok(_poll(lambda: _result(M, t)[0] == 'ok'), _result(M, t), 'a snapshot', 'an unknown frame id is skipped and the data after it is read', what='unknown id')
    t.close()


@case('K3037', 'SimConnect pipe (8): every setup packet is written BEFORE the reader thread reads anything, nothing is written after, there is one daemon reader thread, and close() ends it',
      'K', static=True, tags=('msfs', 'pipe'),
      rule='A synchronous Windows pipe handle serialises reads and writes: a write issued while a read is pending would wait for it. So all setup packets are written first, THEN one daemon thread only reads; '
           'the transport never writes again. The fake stream records the order of the client\'s calls: no write after the first read, no write at all during later snapshot() calls; exactly one live thread '
           'named msfs-pipe-reader, daemon; close() ends it. Red before: no pipe_transport / fake_simconnect module (the import fails)')
def msfs_b8(c):
    import threading
    M = _simconnect()
    snap = M.fake_sim.synthetic_flight()[M.fake_sim.TIMELINE['cruise'] + 10]
    before = {th.ident for th in threading.enumerate() if th.name == 'msfs-pipe-reader'}    # a thread left by an earlier case is not this transport's
    fake, t = _session(M)
    _result(M, t)
    c.ok(_poll(lambda: 'read' in [o[0] for o in fake.order]), fake.order[:3], 'a read happened', 'the thread reads', what='first read')
    for _ in range(3):
        fake.tick(fake.values_from_snapshot(snap))
        _poll(lambda: _result(M, t)[0] == 'ok')
        _result(M, t)
    kinds = [o[0] for o in fake.order]
    first_read = kinds.index('read')
    c.eq([k for k in kinds[first_read:] if k == 'write'], [], 'no write after the first read', what='writes after read')
    c.eq(kinds[:first_read].count('write'), len(fake.packets), 'every packet was written before it', what='writes before read')
    threads = [th for th in threading.enumerate() if th.name == 'msfs-pipe-reader' and th.ident not in before]
    c.eq((len(threads), threads[0].daemon if threads else None), (1, True), 'one daemon reader thread', what='thread')
    t.close()
    c.ok(_poll(lambda: not [th for th in threading.enumerate() if th.name == 'msfs-pipe-reader']), 'thread alive', 'thread gone', 'close() ends the reader thread', what='close')
    # a simulator that never reads the pipe: the write blocks the reader thread, never the caller
    import time as _time
    fake = M.fake_simconnect.FakeSimConnect()
    fake.hold_writes = True
    clk = [0.0]
    t = M.pipe_transport.PipeTransport(open_stream=fake.client_stream, protocol=5, clock=lambda: clk[0], open_timeout=5.0)
    t0 = _time.monotonic()
    first = _result(M, t)
    second = _result(M, t)
    c.ok(_time.monotonic() - t0 < 0.2 and first == second == ('code', 'no-flight'), (first, second), 'no-flight twice, under 0.2 s', 'snapshot() does not wait for a blocked write', what='blocked write')
    clk[0] = 6.0
    t0 = _time.monotonic()
    c.eq(_result(M, t), ('code', 'transport-refused'), 'the setup never went through: the open timeout applies', what='blocked write timeout')
    c.ok(_time.monotonic() - t0 < 0.2, _time.monotonic() - t0, 'under 0.2 s', 'and it does not wait either', what='timeout fast')
    fake.release()
    t.close()
    c.ok(_poll(lambda: not [th for th in threading.enumerate() if th.name == 'msfs-pipe-reader' and th.ident not in before]), 'thread alive', 'thread gone', 'the released reader ends', what='released')


@case('K3038', 'MSFS trial script: refuses an --out inside the repository or a data folder and bad minutes without touching a transport, imports only allowed modules, and prints a closed summary with no path',
      'K', static=True, tags=('msfs', 'pipe'),
      rule='simulators/msfs/trial_read.py is run BY THE USER for the real trial, never by us. It must refuse (exit 2, one closed message, no transport created) an --out inside the repository or in a folder named '
           'data, and minutes that are not a number in (0, 600]; it imports nothing beyond argparse, os, sys, time, csv, io, pathlib, collections and the prototype\'s own modules (static scan); with a fake transport '
           'it prints every 30 s one `progress` line and at the end ONE `summary` line of key=value tokens made of closed codes and counts (connected, protocol, positions, windows, journal, phases, icao, sim_time, sim_rate, sim_time_span, sim_rate_values, '
           'none_fields, status), never a path, falls back to protocol 4 when 5 is refused, and exits 0 only if it connected and read a position (else 1). Red before: no trial_read module (the import fails)')
def msfs_b9(c):
    M = _simconnect()
    T = M.trial_read
    tree = ast.parse((FOLDER / 'trial_read.py').read_text(encoding='utf-8'))
    allowed = {'argparse', 'os', 'sys', 'time', 'csv', 'io', 'pathlib', 'collections', 'simulators', '__future__'}
    seen = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            seen |= {a.name.split('.')[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            seen.add((node.module or '').split('.')[0])
    c.eq(sorted(seen - allowed), [], 'imports beyond the allowed ones', what='imports')

    def boom(protocol):
        raise AssertionError('a transport was created')
    lines = []
    with tempfile.TemporaryDirectory() as d:
        for argv, code in ((['--minutes', '5', '--out', str(ROOT / 'data' / 'x')], 'out-in-data'), (['--minutes', '5', '--out', str(ROOT / 'tmp-trial')], 'out-in-repository'),
                           (['--minutes', '5', '--out', str(ROOT)], 'out-in-repository'), (['--minutes', '5', '--out', str(Path(d) / 'data' / 'x')], 'out-in-data')):
            lines.clear()
            rc = T.main(argv, make_transport=boom, out=lines.append)
            c.eq((rc, T.check_out(argv[3])), (2, code), f'{code}: exit 2 and the closed code', what=code)
            c.ok(any(code in x for x in lines) and not any(str(ROOT) in x or d in x for x in lines), lines, 'the code, no path', 'the message is a closed code', what='message ' + code)
        for argv in (['--out', d], ['--minutes', '0', '--out', d], ['--minutes', 'abc', '--out', d], ['--minutes', '9999', '--out', d], ['--minutes', '5']):
            c.eq(T.main(argv, make_transport=boom, out=lambda s: None), 2, f'{argv}: refused', what='bad args')
        c.eq(T.check_out(d), None, 'a folder outside the repository and not named data is accepted', what='accepted')
        # a run: protocol 5 refused, protocol 4 gives the synthetic flight
        n = {'t': 0}
        made = []

        def make(protocol):
            made.append(protocol)
            if protocol == 5:
                return M.fake_sim.FakeTransport(['transport-refused'] * 50)
            return M.fake_sim.FakeTransport(M.fake_sim.synthetic_flight())

        def sleep(s):
            n['t'] += 1
        lines.clear()
        rc = T.main(['--minutes', '14', '--out', d], make_transport=make, sleep=sleep, clock=lambda: float(n['t']), wall=lambda: WALL0 + n['t'], out=lines.append)
        c.eq((rc, made), (0, [5, 4]), 'protocol 5 refused, then 4; exit 0', what='run')
        c.ok(not any(d in x for x in lines), lines[-1], 'no path in any line', 'never a path', what='no path')
        c.eq(sum(1 for x in lines if x.startswith('progress')), 28, 'one progress line per 30 s of 14 minutes', what='progress lines')
        summary = [x for x in lines if x.startswith('summary')]
        c.eq(len(summary), 1, 'one summary line', what='summary')
        tok = dict(x.split('=', 1) for x in summary[0].split()[1:])
        c.eq((tok['connected'], tok['protocol'], tok['icao'], tok['sim_time'], tok['none_fields']), ('yes', '4', 'C172', 'accepted', '-'), 'connected on 4, aircraft read, SIMULATION TIME accepted, no field None', what='tokens')
        c.ok(int(tok['positions']) >= 800 and int(tok['windows']) >= 40 and tok['phases'].startswith('STBY>TAXI>TAKEOFF>CLIMB>CRUISE'), tok, 'positions >= 800, windows >= 40, phases in order', 'counts and phases', what='counts')
        c.eq((tok['sim_rate'], tok['sim_rate_values'], tok['journal']), ('unknown', '-', 'written'), 'a transport that says nothing of the rate: unknown, no values; the journal is written', what='rate unknown')

        class Opt(M.transport.Transport):
            """A transport of the synthetic flight that serves (or refuses) the two optional SimVars and says which."""
            name = 'opt'

            def __init__(self, snaps, alive):
                self.snaps, self.alive, self.i = snaps, alive, 0

            def snapshot(self):
                self.i += 1
                if self.i > len(self.snaps):
                    raise M.transport.TransportError('sim-absent')
                return dict(self.snaps[self.i - 1])

            def optional_alive(self, key):
                return self.alive.get(key)
        flight = M.fake_sim.synthetic_flight()
        served = [dict(sn, sim_rate=1.0 if i < 400 else 2.004) for i, sn in enumerate(flight)]
        refused = [dict(sn, sim_time=None, sim_rate=None) for sn in flight]
        for what, snaps, alive, want in (('both accepted', served, {'sim_time': True, 'sim_rate': True}, ('accepted', 'accepted', '829.0', '1.00,2.00', 'written')),
                                         ('both refused', refused, {'sim_time': False, 'sim_rate': False}, ('refused', 'refused', '-', '-', 'none'))):
            lines.clear()
            n['t'] = 0
            sub = str(Path(d) / what.replace(' ', '_'))
            rc = T.main(['--minutes', '14', '--out', sub], make_transport=lambda p, snaps=snaps, alive=alive: Opt(snaps, alive), sleep=sleep, clock=lambda: float(n['t']),
                        wall=lambda: WALL0 + n['t'], out=lines.append)
            tok = dict(x.split('=', 1) for x in [x for x in lines if x.startswith('summary')][0].split()[1:])
            c.eq((rc, tok['sim_time'], tok['sim_rate'], tok['sim_time_span'], tok['sim_rate_values'], tok['journal']), (0,) + want,
                 f'{what}: sim_time, sim_rate, span of the sim_time read (last minus first, seconds), distinct rates rounded to 0.01, journal', what='tokens ' + what)
            c.ok(not any(d in x or sub in x for x in lines), lines[-1], 'no path', 'closed tokens and numbers only', what='no path ' + what)
        lines.clear()
        n['t'] = 0
        rc = T.main(['--minutes', '1', '--out', str(Path(d) / 'second')], make_transport=lambda p: M.fake_sim.FakeTransport(['sim-absent'] * 100), sleep=sleep, clock=lambda: float(n['t']), wall=lambda: WALL0 + n['t'], out=lines.append)
        tok = dict(x.split('=', 1) for x in [x for x in lines if x.startswith('summary')][0].split()[1:])
        c.eq((rc, tok['connected'], tok['windows']), (1, 'no', '0'), 'never connected: exit 1, connected=no', what='no sim')
        c.eq(tok['end'], 'time', 'a normal end', what='end time')
        # Ctrl+C after 150 ticks of the synthetic flight: one summary, end=ctrl-c, the open window written, the transport closed, no path
        class Closing(M.fake_sim.FakeTransport):
            closed = 0

            def close(self):
                Closing.closed += 1
        lines.clear()
        n['t'] = 0

        def sleep_int(s):
            n['t'] += 1
            if n['t'] >= 700:
                raise KeyboardInterrupt
        sub = str(Path(d) / 'ctrlc')
        rc = T.main(['--minutes', '14', '--out', sub], make_transport=lambda p: Closing(M.fake_sim.synthetic_flight()), sleep=sleep_int, clock=lambda: float(n['t']), wall=lambda: WALL0 + n['t'], out=lines.append)
        summary = [x for x in lines if x.startswith('summary')]
        tok = dict(x.split('=', 1) for x in summary[0].split()[1:])
        c.eq((rc, len(summary), tok['end'], tok['journal'], Closing.closed >= 1, tok['ticks']), (0, 1, 'ctrl-c', 'written', True, '700'), 'Ctrl+C: one summary with end=ctrl-c, the journal written, the transport closed, exit 0 (it had connected)', what='ctrl-c')
        c.ok(not any(d in x or sub in x for x in lines), lines[-1], 'no path', 'no path after Ctrl+C either', what='no path ctrl-c')
        lines.clear()
        n['t'] = 0

        def sleep_now(s):
            raise KeyboardInterrupt
        rc = T.main(['--minutes', '1', '--out', str(Path(d) / 'ctrlc0')], make_transport=lambda p: M.fake_sim.FakeTransport(['sim-absent'] * 100), sleep=sleep_now, clock=lambda: 0.0, wall=lambda: WALL0, out=lines.append)
        tok = dict(x.split('=', 1) for x in [x for x in lines if x.startswith('summary')][0].split()[1:])
        c.eq((rc, tok['end'], tok['journal']), (1, 'ctrl-c', 'none'), 'Ctrl+C at the first tick, never connected: end=ctrl-c, exit 1, no journal', what='ctrl-c early')


@case('K3039', 'MSFS throttle decision: `used` is filled from the throttle lever, so a complete MSFS window has no quality flag and a window where the throttle was not read for a sample has the throttle and used flags',
      'K', static=True, tags=('msfs',),
      rule='Decision of the ergonomics session (24 Dec 2026): MSFS has no throttle_used_ratio, so simvars.to_raw fills `used` from the throttle lever position (the same ratio as `throttle`), and throttle_source names '
           'the SimVar. used_missing / used_partial are then raised only when the throttle reading is really missing in a window; this is the ONE departure from the faithful port (the recorder itself does not change). '
           'The vectors of vectors/msfs_snapshots.json (MSFS readings in SimVar units, expected rows derived by hand) go through to_raw and the recorder: a complete window gives quality_flags EMPTY (so '
           'modules/stats/phases.js eligibleFor can accept it); one unread throttle sample gives throttle_missing;throttle_partial;used_missing;used_partial. Red before: used was None and every window carried '
           'used_missing;used_partial; and no play_snapshots / msfs_snapshots.json (the import fails)')
def msfs_b10(c):
    M = _msfs()
    doc = M.fpm_vectors.load(M.fpm_vectors.SNAPSHOT_PATH)
    for vec in doc['vectors']:
        with tempfile.TemporaryDirectory() as d:
            res = M.fpm_vectors.play_snapshots(doc, vec, d)
        exp, rows = vec['expect'], res['rows']
        c.eq(len(rows), exp['n_rows'], f'{vec["name"]}: rows', what=vec['name'] + ' rows')
        for i, want in enumerate(exp['rows']):
            for col, val in want.items():
                if col != 'why':
                    c.eq(rows[i][col], val, f'{vec["name"]}, row {i + 1}, {col}: {want.get("why", "")}', what=f'{vec["name"]} {col}')
    raw = M.simvars.to_raw(_snap(throttle_pct=[60.0]), WALL0)
    c.eq((raw['used'], raw['throttle']), ([0.6], [0.6]), '`used` is the throttle ratio, as a list of its own', tol=1e-12, what='used = throttle')
    c.ok(raw['used'] is not raw['throttle'], 'same list object', 'two lists', 'no aliasing', what='copy')
    c.eq(M.simvars.to_raw(_snap(throttle_pct=[None]), WALL0)['used'], [None], 'an unread throttle is an unread used', what='unread')
