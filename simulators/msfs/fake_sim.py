"""The fake simulator of the cases: scripted snapshots in SimVar units. Never touches a network or a real simulator (no import of anything that could).

`FakeTransport(source)` is a Transport answering from a list (or a function of the call number); an entry that is a TransportError, or a string that is one of
transport.CAUSES, is raised. `synthetic_flight()` is a deterministic C172-like single-piston flight, one snapshot per second."""
from .transport import CAUSES, Transport, TransportError

SIM0 = 1000.0       # simulation time of the first snapshot (seconds)


class FakeTransport(Transport):
    """Answers snapshot() from `source`: a sequence (the i-th call gives the i-th entry; past its end: `sim-absent`, the simulator went away)
    or a function i -> entry. An entry is a snapshot dict (a copy is given), a TransportError, or a code of CAUSES (raised)."""
    name = 'fake'

    def __init__(self, source):
        self._source = source
        self.calls = 0

    @classmethod
    def raising(cls, code):
        """A transport that always raises `code`."""
        return cls(lambda i: code)

    def snapshot(self):
        i = self.calls
        self.calls += 1
        if callable(self._source):
            item = self._source(i)
        else:
            item = self._source[i] if i < len(self._source) else 'sim-absent'
        if isinstance(item, TransportError):
            raise item
        if isinstance(item, str):
            if item not in CAUSES:
                raise ValueError('not a transport code: ' + item)
            raise TransportError(item)
        return dict(item)


# Start second (index of the snapshot) of each part of synthetic_flight(); the flight has END snapshots (0 .. END - 1).
TIMELINE = {'parked': 0, 'engine_start': 20, 'taxi': 40, 'takeoff_roll': 80, 'rotate': 100, 'climb': 100, 'cruise': 280, 'descent': 400, 'approach': 490,
            'touchdown': 670, 'taxi_back': 700, 'stop': 760, 'engine_off': 778, 'end': 830}

FIELD_FT = 500.0    # elevation of the fictional field (feet)
_RAMPED = ('gs', 'ias', 'alt', 'agl', 'ff', 'rpm', 'throttle')
# (start key of TIMELINE, mode, numeric targets, discrete values); mode 'step': every second of the part has the target; 'ramp': straight line from the
# value at the end of the previous part to the target, reached at the last second of the part. Units: knots, feet, pounds per hour, rpm, percent.
_PARTS = (
    ('parked', 'step', dict(gs=0, ias=0, alt=FIELD_FT, agl=0, ff=0, rpm=0, throttle=0), dict(ground=True, vs=0, comb=False, gear=True, flaps=0)),
    ('engine_start', 'step', dict(gs=0, ias=0, alt=FIELD_FT, agl=0, ff=25, rpm=800, throttle=8), dict(comb=True)),
    ('taxi', 'step', dict(gs=8, ias=8, alt=FIELD_FT, agl=0, ff=40, rpm=1000, throttle=15), {}),
    ('takeoff_roll', 'ramp', dict(gs=60, ias=60, alt=FIELD_FT, agl=0, ff=62, rpm=2400, throttle=100), {}),
    ('climb', 'ramp', dict(gs=80, ias=75, alt=FIELD_FT + 3000, agl=3000, ff=58, rpm=2400, throttle=85), dict(ground=False, vs=1000, gear=False)),
    ('cruise', 'step', dict(gs=100, ias=95, alt=FIELD_FT + 3000, agl=3000, ff=50, rpm=2300, throttle=70), dict(vs=0)),
    ('descent', 'ramp', dict(gs=90, ias=85, alt=FIELD_FT + 1500, agl=1500, ff=35, rpm=2000, throttle=40), dict(vs=-1000)),
    ('approach', 'ramp', dict(gs=65, ias=65, alt=FIELD_FT, agl=0, ff=18, rpm=1800, throttle=15), dict(vs=-500, gear=True, flaps=50)),
    ('touchdown', 'ramp', dict(gs=10, ias=10, alt=FIELD_FT, agl=0, ff=6, rpm=800, throttle=5), dict(ground=True, vs=0)),
    ('taxi_back', 'step', dict(gs=8, ias=8, alt=FIELD_FT, agl=0, ff=28, rpm=1000, throttle=12), dict(flaps=0)),
    ('stop', 'step', dict(gs=0, ias=0, alt=FIELD_FT, agl=0, ff=25, rpm=800, throttle=8), {}),
    ('engine_off', 'step', dict(gs=0, ias=0, alt=FIELD_FT, agl=0, ff=0, rpm=0, throttle=0), dict(comb=False)),
)
_KT_TO_DEG_PER_S = 0.514444 / 111195      # metres per second per knot, then degrees of latitude per metre (heading north)


def synthetic_flight():
    """A deterministic list of 1 s snapshots (SimVar units, keys of simvars.SIMVARS plus paused / replay) for a C172-like single piston: parked with the engine
    off (20 s), engine start and idle, taxi, take-off roll, climb to 3500 ft, a stable cruise (120 s), descent, approach with gear and flaps, landing roll, taxi,
    stop, engine off (52 s: the 30 s of engine off close a window that the 15 s rhythm has not closed, so the last row ends `engines_off`). See TIMELINE for the start second of each part."""
    out = []
    cur = {k: 0.0 for k in _RAMPED}
    disc = {}
    lat, fuel = 47.0, 250.0
    starts = [TIMELINE[p[0]] for p in _PARTS] + [TIMELINE['end']]
    for idx, (key, mode, target, discrete) in enumerate(_PARTS):
        disc.update(discrete)
        t0, t1 = starts[idx], starts[idx + 1]
        prev = dict(cur)
        for t in range(t0, t1):
            k = t - t0 + 1
            for name in _RAMPED:
                cur[name] = target[name] if mode == 'step' else prev[name] + (target[name] - prev[name]) * k / (t1 - t0)
            lat += cur['gs'] * _KT_TO_DEG_PER_S
            fuel -= cur['ff'] / 3600
            out.append({
                'lat': round(lat, 7), 'lon': 1.0, 'alt_ft': cur['alt'], 'agl_ft': cur['agl'], 'on_ground': disc['ground'],
                'heading_true': 0.0, 'track_true': 0.0, 'gs_kt': cur['gs'], 'ias_kt': cur['ias'], 'tas_kt': cur['ias'] * (1 + cur['alt'] / 50000),
                'pressure_alt_ft': cur['alt'] + 50, 'vs_fpm': float(disc['vs']), 'sim_time': SIM0 + t,
                'engine_count': 1, 'engine_type': [0], 'ff_pph': [cur['ff']], 'rpm': [cur['rpm']], 'throttle_pct': [cur['throttle']],
                'n1_pct': [0.0], 'n2_pct': [0.0], 'mixture_pct': [100.0], 'combustion': [disc['comb']],
                'gear_handle': disc['gear'], 'flaps_pct': float(disc['flaps']), 'fuel_total_lb': fuel,
                'title': 'Cessna 172 Skyhawk (fictional)', 'atc_id': 'F-TEST', 'atc_model': 'C172', 'paused': False, 'replay': False})
    return out
