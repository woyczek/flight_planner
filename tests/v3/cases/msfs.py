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
           'left as it was); (c) the columns phase, flight_id, mean_fuel_flow_kg_h, fuel_kg that modules/stats/phases.js requires are in the header. (d) QUALITY FLAGS — OPEN FOR THE ERGONOMICS SESSION: '
           'MSFS has no throttle_used_ratio, so `used` is None and the script logic, faithfully ported, sets used_missing and used_partial on EVERY window; modules/stats/phases.js eligibleFor ends with '
           '`return !r.quality_flags`, so with this port NO MSFS window is eligible for the cruise statistics. The case asserts exactly what the port does (the flags are used_missing;used_partial and '
           'nothing else on complete samples) and does not decide whether the port, the reader or the simulator column must change. Red before: no fpm_recorder module (the import fails)')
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
        # flags on complete MSFS samples (used = None): exactly what the port does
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
        c.eq(sorted({r['quality_flags'] for r in rows}), ['used_missing;used_partial'], 'complete MSFS samples: only the flags of the missing throttle_used_ratio (OPEN for the ergonomics session)', what='quality_flags')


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
           'Static scan (ast for the imports, regex for the wiring). Red before: no module to scan (the folder holds no .py file)')
def msfs07(c):
    banned = {'socket', 'urllib', 'http', 'ctypes', 'subprocess', 'asyncio', 'ssl', 'requests', 'importlib', 'multiprocessing', 'xmlrpc', 'ftplib', 'smtplib'}
    files = sorted(FOLDER.glob('*.py'))
    c.ok(len(files) >= 7, [f.name for f in files], 'at least seven modules (transport, simvars, fpm_recorder, reader, fake_sim, fpm_vectors, fpm_lua_header)', 'the modules exist', what='modules')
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
    c.eq(bad, [], 'forbidden imports in simulators/msfs', what='imports')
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


@case('K3028', 'MSFS reading (3): to_raw converts to the script\'s units — pounds per hour to kg/s, feet to metres, knots to m/s, percent to ratio, pounds to kg — keeps used None, and the ICAO rule (C172 kept, a localisation key is UNKNOWN)',
      'K', static=True, tags=('msfs',),
      rule='Placeholder id. The recorder eats the units the X-Plane datarefs give: fuel flow in kg/s, altitudes in metres, speeds in m/s (indicated speed in knots, as the script reads it), levers as ratios 0..1, '
           'the tank in kg, the engine type as the X-Plane code the script tests (piston 0). A wrong factor makes a plausible but false journal (the flow is the point of the whole prototype). MSFS has no '
           'throttle_used_ratio: `used` stays None, never invented. MSFS 2020 often gives a localisation key in ATC MODEL: only a string that looks like an ICAO type designator is the type, else UNKNOWN. '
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
    c.eq(raw['used'], None, 'MSFS has no throttle_used_ratio: None, never invented', what='used')
    c.eq((raw['profile'], raw['rpm_source'], raw['throttle_source']), ('MSFS', 'GENERAL ENG RPM', 'GENERAL ENG THROTTLE LEVER POSITION'), 'the free columns say the simulator', what='sources')
    c.eq(raw['etype'], [0], 'piston is the X-Plane code 0', what='etype piston')
    for other in (1, 2, 3, 5):
        code = M.simvars.to_raw(_snap(engine_type=other), WALL0)['etype'][0]
        c.ok(code not in (0, 1), code, 'a code that is neither 0 nor 1', f'MSFS engine type {other} is not a piston: no mixture is kept', what=f'etype {other}')
    c.eq((raw['icao'], raw['tail'], raw['file']), ('C172', 'F-TEST', 'Cessna 172 Skyhawk'), 'type, registration, title', what='aircraft')
    got = [M.simvars.to_raw(_snap(atc_model=m), WALL0)['icao'] for m in ('C172', 'TT:ATCCOM.AC_MODEL_C172.0.text', '', None, 'A320', 'b738', 'TOOLONG', 'C')]
    c.eq(got, ['C172', 'UNKNOWN', 'UNKNOWN', 'UNKNOWN', 'A320', 'UNKNOWN', 'UNKNOWN', 'UNKNOWN'], 'a type designator is [A-Z][A-Z0-9]{1,3}, anything else is UNKNOWN', what='icao rule')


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
