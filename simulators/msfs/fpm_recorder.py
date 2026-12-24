"""Fuel Phase Monitor 0.4.0, ported from FlyWithLua to Python, simulator-agnostic: a FAITHFUL port of `FuelPhaseMonitor.lua` (SO Group Virtual), function by
function, so that a MSFS flight writes the SAME journal as an X-Plane flight: same columns in the same order, same phases, 1 s samples and 15 s windows.

The Lua names are kept in the comments and the Lua line numbers are cited as `Lnnn` (script version 0.4.0, 462 lines, as of branch bugs-rb-2412). Differences,
and ONLY these (the report of the prototype lists them with their line numbers):
  (a) samples come from `FpmRecorder.feed(raw)` (a RAW sample, in the units the Lua reads from X-Plane datarefs) instead of datarefs;
  (b) the wall time is injected (`now`), and the file month comes from it (UTC); a raw sample may carry its own `wall`;
  (c) the output folder is given to the constructor; the file is `<prefix><YYYY>-<MM>.csv`, prefix `FuelPhaseMonitor_v0.4_MSFS_` by default;
  (d) no overlay (FPM_draw_overlay, FPM_toggle_overlay, show_overlay), no RVD_S210 profile (X-Plane specific), no dataref binding, no commands registration;
  (e) `status()` gives a closed { state, cause }, never a path nor an error text: the Lua `last_error` text stays out, `last_error_code` is exposed instead.

NOTE (24 Dec 2026): the recorder is unchanged by the ONE departure of the MSFS prototype: simvars.to_raw fills `used` from the throttle lever (MSFS has no
throttle_used_ratio), so `used` is a normal reading here and used_missing / used_partial only mean a missing throttle reading.
Standard library only; Python 3.11 floor."""
import math
import os
import re
import time
from types import SimpleNamespace

VERSION = '0.4.0'                                              # L6
SAMPLE_SEC, WINDOW_SEC, MAX_GAP_SEC = 1, 15, 3                 # L7
FT_PER_M, KT_PER_MPS = 3.280839895, 1.943844492                # L9
PHASES = ('STBY', 'TAXI', 'TAKEOFF', 'CLIMB', 'CRUISE', 'DESCENT', 'APPROACH', 'LANDING')    # L10
DEFAULT_PREFIX = 'FuelPhaseMonitor_v0.4_MSFS_'
# The defaults of the free columns when a raw sample does not say (L102-103, the STANDARD profile).
STANDARD_RPM_SOURCE = 'sim/cockpit2/engine/indicators/engine_speed_rpm'
STANDARD_THROTTLE_SOURCE = 'sim/cockpit2/engine/actuators/throttle_ratio'

# L146-154: (key, column name, digits, with min_/max_/sd_ columns)
METRIC_COLUMNS = (
    ('ff', 'fuel_flow_kg_h', 1, True), ('gs', 'groundspeed_kt', 1, False),
    ('ias', 'ias_kt', 1, False), ('tas', 'tas_kt', 1, False),
    ('msl', 'altitude_msl_ft', 0, True), ('pressure', 'pressure_altitude_ft', 0, False),
    ('agl', 'agl_ft', 0, True), ('vs', 'vertical_speed_fpm', 0, False),
    ('rpm', 'engine_rpm', 0, True), ('throttle', 'throttle_pct', 1, True),
    ('used', 'throttle_used_pct', 1, False), ('n1', 'n1_pct', 1, False),
    ('n2', 'n2_pct', 1, False), ('mixture', 'mixture_pct', 1, False),
)
# L155-160: (key, column name, digits)
ENGINE_COLUMNS = (
    ('rpm', 'engine_rpm', 0), ('throttle', 'engine_throttle_pct', 1),
    ('used', 'engine_throttle_used_pct', 1), ('ff', 'engine_fuel_flow_kg_h', 1),
    ('n1', 'engine_n1_pct', 1), ('n2', 'engine_n2_pct', 1),
    ('mixture', 'engine_mixture_pct', 1),
)


def _build_header():
    """L161-170."""
    header = ['schema_version', 'flight_id', 'window', 'phase', 'phase_source', 'aircraft_icao', 'aircraft_file', 'registration', 'engine_count', 'engine_profile',
              'rpm_source', 'throttle_source', 'start_utc', 'end_utc', 'start_sim_sec', 'end_sim_sec', 'duration_sec', 'sample_count', 'fuel_kg', 'tank_delta_kg',
              'fuel_coverage_pct']
    for _key, name, _digits, stats in METRIC_COLUMNS:
        header.append('mean_' + name)
        if stats:
            for prefix in ('min_', 'max_', 'sd_'):
                header.append(prefix + name)
    header += ['start_altitude_msl_ft', 'end_altitude_msl_ft', 'start_lat', 'start_lon', 'end_lat', 'end_lon']
    for _key, name, _digits in ENGINE_COLUMNS:
        header.append(name)
    header += ['quality_flags', 'end_reason']
    return header


HEADER = _build_header()
_HEADER_LINE = ','.join(HEADER)             # L171 (HEADER without its "\n")


def finite(v):
    """L14-17: tonumber(v) when it is a finite number, else None (a bool is not a number; a numeric string is, as in tonumber)."""
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, str):
        try:
            v = float(v)
        except ValueError:
            return None
    if isinstance(v, (int, float)):
        v = float(v)
        if v == v and v not in (math.inf, -math.inf):
            return v
    return None


def bounded(v, lo, hi):
    """L79-81 (0 is a value in Lua: the test is `is not None`)."""
    if v is not None and lo <= v <= hi:
        return v
    return None


def avg(a, n):
    """L82-86: mean of the first n entries that are not None, and how many there were (None when none)."""
    total, count = 0, 0
    for i in range(n):
        if i < len(a) and a[i] is not None:
            total, count = total + a[i], count + 1
    return (total / count if count > 0 else None), count


def av(a, i):
    """L39 (`av(a, i)`; i is 1-based as in the script): finite value of the i-th entry of a per-engine list, None if the list or the entry is missing."""
    if isinstance(a, (list, tuple)) and 1 <= i <= len(a):
        return finite(a[i - 1])
    return None


def fmt(v, digits=1):
    """L172-175: string.format('%.Nf', v), or '' when v is not a finite number."""
    v = finite(v)
    if v is None:
        return ''
    return '%.*f' % (digits, v)


def _tostring(v):
    """Lua 5.1 tostring: numbers with '%.14g' (3.0 prints 3), strings as they are."""
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, (int, float)):
        return '%.14g' % v
    return str(v)


_NEEDS_QUOTES = re.compile(r'[,\n\r"]')


def csv(v):
    """L176-180: a field as text, quoted (quotes doubled) when it holds a comma, a line break or a quote."""
    s = _tostring('' if v is None else v)
    if _NEEDS_QUOTES.search(s):
        return '"' + s.replace('"', '""') + '"'
    return s


def stat_add(st, a, b, dt):
    """L181-191: exact first and second moments of the straight line from a to b over dt seconds, added to the statistics `st` (a dict, or None at first)."""
    if a is None or b is None:
        return st
    if st is None:
        st = {'w': 0.0, 'mean': 0.0, 'm2': 0.0, 'lo': a, 'hi': a}
    x = (a + b) / 2
    delta, w = x - st['mean'], st['w'] + dt
    st['mean'] = st['mean'] + delta * dt / w
    # Exact first and second moments for linear interpolation over the interval.
    st['m2'] = st['m2'] + delta * delta * st['w'] * dt / w + (b - a) ** 2 * dt / 12
    st['w'], st['lo'], st['hi'] = w, min(st['lo'], a, b), max(st['hi'], a, b)
    return st


def file_name(wall, prefix=DEFAULT_PREFIX):
    """L237: the file of the month (UTC) of a wall time."""
    return prefix + time.strftime('%Y-%m', time.gmtime(int(wall))) + '.csv'


def _utc(wall):
    """L211: os.date('!%Y-%m-%dT%H:%M:%SZ', wall)."""
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(int(wall)))


class FpmRecorder:
    """The state and the functions of the script (its upvalues are attributes here). `folder`: where the monthly file is written (it must exist: the script does
    not create its folder); `now`: wall clock in epoch seconds (os.time); `prefix`: file name prefix; `max_engines`: MAX_ENGINES (L8: 16 for X-Plane 12)."""

    def __init__(self, folder, now=time.time, prefix=DEFAULT_PREFIX, max_engines=16):
        self.folder, self._now, self.prefix, self.max_engines = folder, now, prefix, max_engines
        # L12, L193-197: the upvalues
        self.last_error_code = None          # last_error: the code only (write-failed, clock-missing), never its text
        self.forced_phase = None
        self.window = None
        self.previous = None
        self.phase = None
        self.vs_filtered = None
        self.pending = []
        self.pending_phase, self.pending_seconds, self.takeoff_start = None, 0, None
        self.flight_id, self.flight_serial, self.window_serial, self.off_seconds = None, 0, 0, 0
        self.disk_rows, self.disk_bytes, self.written_seconds, self.last_path = 0, 0, 0, ''
        self.carry_flags, self.failed_windows, self.retry_wall = set(), [], -1
        self.hold_cause = None               # 'paused' / 'replay' while the last frame was one (status() only; not in the script)

    # ------------------------------------------------------------------------------------------------------------ read_sample (L87-144)
    def _read_sample(self, raw, clock):
        wall = finite(raw.get('wall'))
        s = SimpleNamespace(t=clock, wall=int(wall if wall is not None else self._now()), engines=[], metrics={}, flags=set())    # L88: wall = os.time()
        # aircraft() L73-78
        icao, tail, file = raw.get('icao'), raw.get('tail'), raw.get('file')
        s.icao = icao if isinstance(icao, str) and icao != '' else 'UNKNOWN'
        s.tail = tail if isinstance(tail, str) else ''
        s.file = file if isinstance(file, str) else 'Aircraft'
        s.key = s.icao + '|' + s.tail + '|' + s.file
        count = finite(raw.get('engine_count'))
        s.n = max(0, min(self.max_engines, int(math.floor(count if count is not None else 0))))        # L90
        # L91-99 (the RVD_S210 profile) is X-Plane specific and left out: the profile is STANDARD unless the raw sample names another one.
        s.profile = raw.get('profile') or 'STANDARD'                                                   # L100
        s.rpm_source = raw.get('rpm_source') or STANDARD_RPM_SOURCE                                    # L102
        s.throttle_source = raw.get('throttle_source') or STANDARD_THROTTLE_SOURCE                     # L103
        ff_total, ff_count, running = 0.0, 0, False
        lists = {'rpm': [], 'throttle': [], 'used': [], 'n1': [], 'n2': [], 'mixture': []}             # L105
        for i in range(1, s.n + 1):                                                                    # L106
            e = {}
            e['ff'] = bounded(av(raw.get('ff'), i), 0, 100)                                            # L108
            if e['ff'] is not None:
                ff_total, ff_count = ff_total + e['ff'], ff_count + 1
            e['rpm'] = bounded(av(raw.get('rpm'), i), 0, 200000)                                       # L110
            throttle = bounded(av(raw.get('throttle'), i), -1, 2)                                      # L111
            e['throttle'] = throttle * 100 if throttle is not None else None
            used = bounded(av(raw.get('used'), i), -1, 2)                                              # L113 (MSFS gives none: raw['used'] is None)
            e['used'] = used * 100 if used is not None else None
            e['n1'], e['n2'] = bounded(av(raw.get('n1'), i), 0, 200), bounded(av(raw.get('n2'), i), 0, 200)       # L115
            etype = av(raw.get('etype'), i)
            # Jets' mixture_ratio is generally a cutoff switch, not mixture richness.
            e['mixture'] = None
            if etype == 0 or etype == 1:                                                               # L118
                mixture = bounded(av(raw.get('mixture'), i), 0, 1)
                e['mixture'] = mixture * 100 if mixture is not None else None
            if av(raw.get('running'), i) == 1 or (e['ff'] is not None and e['ff'] > 0.00001):          # L122
                running = True
            s.engines.append(e)                                                                        # L123
            for k, a in lists.items():
                a.append(e[k])                                                                         # L124
        for k, a in lists.items():                                                                     # L126
            m, cnt = avg(a, s.n)
            s.metrics[k] = m
            if k != 'mixture' and cnt < s.n:
                s.flags.add(k + '_partial')                                                            # L129
        # A missing engine's flow must not silently become a measured zero.
        s.metrics['ff'] = ff_total * 3600 if s.n > 0 and ff_count == s.n else None                    # L132
        s.running = running
        s.lat, s.lon = bounded(finite(raw.get('lat')), -90, 90), bounded(finite(raw.get('lon')), -180, 180)       # L134
        s.ground = finite(raw.get('on_ground')) == 1                                                   # L135
        s.gear, s.flaps = finite(raw.get('gear')), finite(raw.get('flaps'))                            # L136
        m = s.metrics
        gs, tas, msl, agl = finite(raw.get('gs_mps')), finite(raw.get('tas_mps')), finite(raw.get('msl_m')), finite(raw.get('agl_m'))       # L138
        m['gs'], m['tas'] = (gs * KT_PER_MPS if gs is not None else None), (tas * KT_PER_MPS if tas is not None else None)                 # L139
        m['msl'], m['agl'] = (msl * FT_PER_M if msl is not None else None), (agl * FT_PER_M if agl is not None else None)                 # L140
        m['pressure'], m['ias'], m['vs'] = finite(raw.get('pressure_ft')), finite(raw.get('ias')), finite(raw.get('vs'))                  # L141
        s.tank = finite(raw.get('tank'))                                                               # L142
        return s

    # ------------------------------------------------------------------------------------------------------------ append_window (L198-261)
    def _append_window(self, w, reason):
        if w is None or w.seconds <= 0:
            return True
        first, last, fields = w.first, w.last, []
        ff = w.stats.get('ff')
        if not ff or ff['w'] < w.seconds - 0.01:
            w.flags.add('fuel_missing')
        if not w.stats.get('rpm'):
            w.flags.add('rpm_missing')
        if not w.stats.get('throttle'):
            w.flags.add('throttle_missing')
        if not w.stats.get('msl'):
            w.flags.add('altitude_missing')
        flags = sorted(w.flags)                                                                        # L206-208

        def push(v):                                                                                   # L209
            fields.append('' if v is None else v)
        for v in (VERSION, w.flight, w.serial, w.phase, w.mode, first.icao, first.file, first.tail, first.n, first.profile, first.rpm_source, first.throttle_source):
            push(v)                                                                                    # L210
        push(_utc(first.wall))
        push(_utc(last.wall))                                                                          # L211
        push(fmt(first.t, 2))
        push(fmt(last.t, 2))
        push(fmt(w.seconds, 2))
        push(w.samples)                                                                                # L212
        push(fmt(ff['mean'] * ff['w'] / 3600, 4) if ff else '')                                        # L213
        push(fmt(first.tank - last.tank, 3) if first.tank is not None and last.tank is not None else '')   # L214
        push(fmt(ff['w'] / w.seconds * 100 if ff else 0, 1))                                           # L215
        for key, _name, digits, with_stats in METRIC_COLUMNS:                                          # L216
            st = w.stats.get(key)
            push(fmt(st['mean'], digits) if st else '')
            if with_stats:
                push(fmt(st['lo'], digits) if st else '')
                push(fmt(st['hi'], digits) if st else '')
                push(fmt(math.sqrt(max(0, st['m2'] / st['w'])), digits) if st else '')
        push(fmt(first.metrics.get('msl'), 0))
        push(fmt(last.metrics.get('msl'), 0))                                                          # L224
        push(fmt(first.lat, 6))
        push(fmt(first.lon, 6))
        push(fmt(last.lat, 6))
        push(fmt(last.lon, 6))                                                                         # L225
        for key, _name, digits in ENGINE_COLUMNS:                                                      # L226
            packed = []
            for i in range(1, first.n + 1):
                st = w.engines.get(i, {}).get(key)
                packed.append(fmt(st['mean'] * (3600 if key == 'ff' else 1), digits) if st else '')
            push(';'.join(packed))
        push(';'.join(flags))
        push(reason)                                                                                   # L234
        line = ','.join(csv(v) for v in fields) + '\n'                                                 # L235-236
        path = os.path.join(str(self.folder), file_name(first.wall, self.prefix))                      # L237
        data = line.encode('utf-8')
        try:
            with open(path, 'a+b') as f:                                                               # L238 (binary: no end-of-line translation)
                if f.seek(0, 2) == 0:                                                                  # L240
                    f.write((_HEADER_LINE + '\n').encode('utf-8'))                                     # L241
                else:
                    f.seek(0)
                    existing = f.readline().rstrip(b'\r\n')                                            # L245
                    if existing != _HEADER_LINE.encode('utf-8'):                                       # L246: a foreign header is refused, nothing is written
                        raise OSError('header mismatch')
                f.write(data)                                                                          # L252 (a+ appends)
                f.flush()
        except OSError:
            self.last_error_code = 'write-failed'                                                      # L254 (the text stays out)
            return False
        self.last_error_code, self.last_path = None, path                                              # L258
        self.disk_rows, self.disk_bytes, self.written_seconds = self.disk_rows + 1, self.disk_bytes + len(data), self.written_seconds + w.seconds     # L259
        return True

    # ------------------------------------------------------------------------------------------------------------ flush / new_flight / commit
    def _flush(self, reason):
        """L262-269 (local flush)."""
        if self.window is not None:
            if self.failed_windows or not self._append_window(self.window, reason):
                self.failed_windows.append({'data': self.window, 'reason': reason})
            self.window = None

    def _new_flight_id(self):
        """L270-273 (local new_flight; the public command of the same name is `new_flight()` below, L431)."""
        self.flight_serial, self.window_serial = self.flight_serial + 1, 0
        self.flight_id = time.strftime('%Y%m%dT%H%M%SZ', time.gmtime(int(self._now()))) + '-' + str(self.flight_serial)

    def _commit(self, interval, target):
        """L274-304."""
        a, b, dt = interval.a, interval.b, interval.dt
        if self.window is None:
            self.window_serial += 1
            self.window = SimpleNamespace(first=a, last=b, seconds=0, samples=0, stats={}, engines={}, flags=self.carry_flags, flight=self.flight_id,
                                          serial=self.window_serial, phase=target, mode='MANUAL' if self.forced_phase else 'AUTO')
            self.carry_flags = set()
        w = self.window
        w.seconds, w.samples, w.last = w.seconds + dt, w.samples + 1, b                                # L283
        w.flags |= a.flags
        w.flags |= b.flags                                                                             # L284-285
        # L286-288 (flag clock_missing when the clock dataref is not bound) cannot happen here: a sample without a clock never gets this far (feed returns first).
        # L289-290 (rvd_rpm_fallback, rvd_throttle_fallback): the RVD_S210 profile is left out.
        for key, _name, _digits, _stats in METRIC_COLUMNS:                                             # L291
            w.stats[key] = stat_add(w.stats.get(key), a.metrics.get(key), b.metrics.get(key), dt)
            if key != 'mixture' and (a.metrics.get(key) is None or b.metrics.get(key) is None):
                w.flags.add(key + '_missing')                                                          # L294
        for i in range(1, a.n + 1):                                                                    # L296
            eng = w.engines.setdefault(i, {})
            for key, _name, _digits in ENGINE_COLUMNS:
                eng[key] = stat_add(eng.get(key), a.engines[i - 1].get(key), b.engines[i - 1].get(key), dt)
        if w.seconds >= WINDOW_SEC:
            self._flush('window')                                                                      # L303

    def _release_pending(self, target):
        """L305-308."""
        for interval in self.pending:
            self._commit(interval, target)
        self.pending, self.pending_phase, self.pending_seconds = [], None, 0

    def _close_observations(self, reason):
        """L309-312."""
        if self.pending:
            self._release_pending(self.phase)
        self._flush(reason)

    # ------------------------------------------------------------------------------------------------------------ candidate / process_interval / moved
    def _candidate(self, s):
        """L313-332. In Lua 0 is true: every `x or y` of the script becomes an explicit test against None here."""
        if self.forced_phase:
            return self.forced_phase
        m = s.metrics
        v = self.vs_filtered if self.vs_filtered is not None else (m.get('vs') if m.get('vs') is not None else 0)
        gs = m.get('gs') if m.get('gs') is not None else 0
        agl = m.get('agl')
        throttle = m.get('throttle') if m.get('throttle') is not None else 0
        phase = self.phase
        if s.ground:
            if phase in ('APPROACH', 'DESCENT', 'CRUISE', 'CLIMB', 'LANDING') and gs > 30:
                return 'LANDING'
            if gs > 40 and throttle >= 65:
                return 'TAKEOFF'
            return 'STBY' if gs < 1.5 else 'TAXI'
        if phase == 'TAKEOFF' and agl is not None and agl < 400 and s.t - (self.takeoff_start if self.takeoff_start is not None else s.t) < 90:
            return 'TAKEOFF'
        configured = s.gear == 1 or (s.flaps is not None and s.flaps > 0.1)
        if v > 400:
            return 'CLIMB'
        if configured and agl is not None and agl < 2500 and (v < -200 or phase == 'APPROACH'):
            return 'APPROACH'
        if v < -400:
            return 'DESCENT'
        if phase == 'CLIMB' and v > 150:
            return 'CLIMB'
        if phase == 'DESCENT' and v < -150:
            return 'DESCENT'
        # Newly airborne aircraft must not become CRUISE during the VSI's spin-up.
        if (phase == 'TAXI' or phase == 'STBY') and agl is not None and agl < 400:
            return 'CLIMB'
        return 'CRUISE'

    def _process_interval(self, interval):
        """L333-362."""
        s, dt = interval.b, interval.dt
        v = s.metrics.get('vs')
        if v is not None:                                                                              # L336
            self.vs_filtered = (self.vs_filtered + (1 - math.exp(-dt / 4)) * (v - self.vs_filtered)) if self.vs_filtered is not None else v
        wanted = self._candidate(s)
        if self.phase is None:                                                                         # L338
            self.phase = wanted
            if self.phase == 'TAKEOFF':
                self.takeoff_start = interval.a.t
        if wanted == self.phase:                                                                       # L342
            if self.pending:
                self._release_pending(self.phase)
            self._commit(interval, self.phase)
            return
        if self.pending_phase != wanted:                                                               # L347
            if self.pending:
                self._release_pending(self.phase)
            self.pending_phase, self.pending_seconds = wanted, 0
            self._flush('candidate')
        self.pending.append(interval)
        self.pending_seconds += dt                                                                     # L352
        hold = 2 if wanted == 'TAKEOFF' else 2 if wanted == 'LANDING' else 8                          # L353
        if wanted == 'CRUISE':
            hold = 12
        if self.forced_phase:
            hold = 0
        if self.pending_seconds >= hold:                                                               # L356
            self._flush('phase')
            self.phase = wanted
            if self.phase == 'TAKEOFF':
                self.takeoff_start = self.pending[0].a.t
            self._release_pending(self.phase)

    @staticmethod
    def _moved(a, b, dt):
        """L363-368."""
        if a.lat is None or b.lat is None or a.lon is None or b.lon is None:
            return False
        dlon = (b.lon - a.lon + 180) % 360 - 180
        distance = math.sqrt(((b.lat - a.lat) * 111195) ** 2 + (dlon * math.cos(b.lat * math.pi / 180) * 111195) ** 2)
        return distance > max(5000, dt * 1200)

    # ------------------------------------------------------------------------------------------------------------ FPM_sample (L370-418)
    def feed(self, raw):
        """One frame: a RAW sample (a dict, in the units the script reads from X-Plane datarefs; see simvars.to_raw). Called about once a second."""
        # Keep the failed flush (at most two windows including a pending transition), retry at most once per wall second and stop ingesting until disk is writable.
        if self.failed_windows:                                                                        # L374
            now = int(self._now())
            if now == self.retry_wall:
                return
            self.retry_wall = now
            while self.failed_windows:
                item = self.failed_windows[0]
                if not self._append_window(item['data'], item['reason']):
                    return
                self.failed_windows.pop(0)
            self.previous, self.carry_flags = None, {'after_write_error'}                              # L383
        clock = finite(raw.get('clock'))
        if clock is None:
            self.last_error_code = 'clock-missing'                                                     # L386
            return
        if self.last_error_code == 'clock-missing':
            self.last_error_code = None          # departure: the script only clears last_error on a write; a status must not stay stuck on a clock that is back
        replay = finite(raw.get('replay')) == 1
        if finite(raw.get('paused')) == 1 or replay:                                                   # L387
            if self.previous is not None:
                self._close_observations('replay' if replay else 'pause')
            self.previous, self.vs_filtered = None, None
            self.hold_cause = 'replay' if replay else 'paused'
            return
        self.hold_cause = None
        if self.previous is not None and clock >= self.previous.t and clock - self.previous.t < SAMPLE_SEC:       # L392
            return
        s = self._read_sample(raw, clock)
        if self.previous is None:                                                                      # L394
            self.previous = s
            return
        a, dt = self.previous, s.t - self.previous.t
        new_context = a.key != s.key or dt < 0 or a.n != s.n or self._moved(a, s, dt)                  # L399
        if new_context or dt > MAX_GAP_SEC or a.rpm_source != s.rpm_source or a.throttle_source != s.throttle_source:
            self._close_observations('reset' if new_context else 'gap')
            self.carry_flags = {'after_gap'}
            if new_context:
                self.flight_id, self.phase, self.takeoff_start = None, None, None
                self.forced_phase = None
            self.previous, self.vs_filtered = s, None
            return
        self.previous = s                                                                              # L407
        if dt <= 0:
            return
        live = s.running or a.running or not s.ground                                                  # L409
        if not live and self.flight_id is None:
            return
        if self.flight_id is None:
            self._new_flight_id()
        self._process_interval(SimpleNamespace(a=a, b=s, dt=dt))
        gs = s.metrics.get('gs') if s.metrics.get('gs') is not None else 0
        self.off_seconds = self.off_seconds + dt if (s.ground and not s.running and gs < 1.5) else 0  # L413
        if self.off_seconds >= 30:
            self._close_observations('engines_off')
            self.flight_id, self.phase, self.takeoff_start, self.off_seconds = None, None, None, 0

    # ------------------------------------------------------------------------------------------------------------ commands (L419-437)
    def set_phase(self, name):
        """FPM_set_phase (L419-426): force a phase by hand."""
        if name not in PHASES:
            return
        self._close_observations('manual')
        self.forced_phase, self.phase = name, name

    def auto_phase(self):
        """FPM_auto_phase (L427-430)."""
        self._close_observations('auto')
        self.forced_phase, self.phase, self.vs_filtered = None, None, None

    def new_flight(self):
        """FPM_new_flight (L431-434): the command (the next live interval opens a new flight_id)."""
        self._close_observations('new_flight')
        self.flight_id, self.phase, self.previous, self.takeoff_start, self.off_seconds = None, None, None, None, 0

    def flush(self):
        """FPM_flush (L435)."""
        self._close_observations('manual_flush')

    def shutdown(self):
        """FPM_shutdown (L437)."""
        self._close_observations('shutdown')

    # ------------------------------------------------------------------------------------------------------------ status (not in the script)
    def status(self):
        """{ 'state', 'cause' } from the closed lists of transport.py: never a path, never a text. error + the code of the last failure (write-failed, clock-missing);
        waiting + paused / replay while the simulator is paused or in replay; recording while a flight is being recorded; else waiting + no-flight."""
        if self.last_error_code is not None:
            return {'state': 'error', 'cause': self.last_error_code}
        if self.hold_cause is not None:
            return {'state': 'waiting', 'cause': self.hold_cause}
        if self.flight_id is not None:
            return {'state': 'recording', 'cause': None}
        return {'state': 'waiting', 'cause': 'no-flight'}
