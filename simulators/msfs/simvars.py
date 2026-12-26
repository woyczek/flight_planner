"""The SimVars read from MSFS 2020 / 2024, and the two conversions: `to_position` (the contract of tools/sim_position.py) and `to_raw` (a RAW
sample in the units the FlyWithLua script FuelPhaseMonitor.lua reads from X-Plane datarefs, which fpm_recorder eats).

SimVar names and units READ on 24 Dec 2026 in the MSFS 2020 SDK documentation (docs.flightsimulator.com/html/Programming_Tools/SimVars/: Aircraft_Misc,
Aircraft_Engine, Aircraft_Fuel, Aircraft_RadioNavigation, Aircraft_Control, Aircraft_Brake_Landing_Gear, Aircraft_System, Miscellaneous variables and
Simulation_Variable_Units): the unit is asked per definition, so the default units of the documentation (radians for latitude, longitude, heading and
track; feet per SECOND for VERTICAL SPEED; METRES for PRESSURE ALTITUDE; percent over 100 for the flaps and gear handles) are converted by the simulator.
NOT verified: SIMULATION TIME (not found in the 2020 documentation), anything of MSFS 2024 (its documentation answered 404), what ATC MODEL holds for a
given aircraft (the documentation says only « a string with a maximum number of 10 characters »; no variable gives the ICAO type designator in 2020).

ONE DEPARTURE from the faithful port of the script (decision of the ergonomics session, 24 Dec 2026): MSFS has no throttle_used_ratio, so `to_raw` fills `used`
from the throttle lever position (the same ratio as `throttle`) and `throttle_source` names the SimVar. used_missing / used_partial are then raised only when the
throttle reading is really missing in a window. The recorder itself does not change.
Standard library only; Python 3.11 floor."""
import math
import re

# (key of the snapshot, SimVar name, unit, indexed): an indexed SimVar is asked per engine (`NAME:1`, `NAME:2`, ...: SimConnect numbers engines from 1)
# and a snapshot holds a list, index 0 = engine 1. `paused` and `replay` are not SimVars here: the transport gives them as booleans.
SIMVARS = (
    ('lat', 'PLANE LATITUDE', 'degrees', False),
    ('lon', 'PLANE LONGITUDE', 'degrees', False),
    ('alt_ft', 'PLANE ALTITUDE', 'feet', False),
    ('agl_ft', 'PLANE ALT ABOVE GROUND', 'feet', False),
    ('on_ground', 'SIM ON GROUND', 'bool', False),
    ('heading_true', 'PLANE HEADING DEGREES TRUE', 'degrees', False),
    ('track_true', 'GPS GROUND TRUE TRACK', 'degrees', False),
    ('gs_kt', 'GROUND VELOCITY', 'knots', False),
    ('ias_kt', 'AIRSPEED INDICATED', 'knots', False),
    ('tas_kt', 'AIRSPEED TRUE', 'knots', False),
    ('pressure_alt_ft', 'PRESSURE ALTITUDE', 'feet', False),      # default metres (Aircraft_System_Variables)
    ('vs_fpm', 'VERTICAL SPEED', 'feet/minute', False),          # default ft/s; « feet per minute » is not a unit name of the SDK, « feet/minute » is
    ('sim_time', 'SIMULATION TIME', 'seconds', False),            # NOT FOUND in the 2020 documentation: to verify at the real trial
    ('engine_count', 'NUMBER OF ENGINES', 'number', False),
    ('engine_type', 'ENGINE TYPE', 'enum', False),                # NOT indexed (one type per aircraft): 0 piston, 1 jet, 2 none, 3 helo turbine, 4 unsupported, 5 turboprop
    ('ff_pph', 'ENG FUEL FLOW PPH', 'pounds per hour', True),
    ('rpm', 'GENERAL ENG RPM', 'rpm', True),
    ('throttle_pct', 'GENERAL ENG THROTTLE LEVER POSITION', 'percent', True),
    ('n1_pct', 'TURB ENG N1', 'percent', True),
    ('n2_pct', 'TURB ENG N2', 'percent', True),
    ('mixture_pct', 'GENERAL ENG MIXTURE LEVER POSITION', 'percent', True),
    ('combustion', 'GENERAL ENG COMBUSTION', 'bool', True),
    ('gear_handle', 'GEAR HANDLE POSITION', 'percent over 100', False),   # 0 retracted, 1 fully down
    ('flaps_pct', 'FLAPS HANDLE PERCENT', 'percent', False),
    ('fuel_total_lb', 'FUEL TOTAL QUANTITY WEIGHT', 'pounds', False),
    ('title', 'TITLE', 'string', False),
    ('atc_id', 'ATC ID', 'string', False),
    ('atc_model', 'ATC MODEL', 'string', False),
)

KG_PER_LB = 0.45359237          # exact
FT_M = 0.3048                    # exact
KT_PER_MPS = 1.943844492         # the script's constant (KT_PER_MPS)
MOVING_KT = 1.943844492          # tools/sim_position.py: a track means something from 1 m/s (gs >= 1 m/s there), i.e. 1.943844492 kt
ICAO = re.compile(r'[A-Z][A-Z0-9]{1,3}')     # used with fullmatch: a `$` anchor would let a trailing newline through
PISTON = 0                       # MSFS ENGINE TYPE piston (Aircraft_Engine_Variables, read 24 Dec)
NOT_PISTON = 2                   # any other MSFS type becomes an X-Plane code that is neither 0 nor 1 (the script keeps the mixture of 0 and 1 only)


def _num(v):
    """A finite number (bool refused), else None."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    v = float(v)
    return v if math.isfinite(v) else None


def _flag(v):
    """A truth value (a number is true from 0.5), or None when unknown."""
    if isinstance(v, bool):
        return v
    n = _num(v)
    return None if n is None else n >= 0.5


def to_position(snap):
    """The position contract of tools/sim_position.py (xplane()): { lat, lon, altFt, aglFt, onGround, headingDeg, trackDeg, gsKt, iasKt, source: 'msfs' },
    without `at` (the caller stamps it); None when there is no verified latitude and longitude. An unknown field is None, never 0."""
    lat, lon = _num(snap.get('lat')), _num(snap.get('lon'))
    if lat is None or lon is None or abs(lat) > 90 or abs(lon) > 180 or (abs(lat) < .01 and abs(lon) < .01):
        return None
    gs, hdg, trk = _num(snap.get('gs_kt')), _num(snap.get('heading_true')), _num(snap.get('track_true'))
    alt, agl, ias = _num(snap.get('alt_ft')), _num(snap.get('agl_ft')), _num(snap.get('ias_kt'))
    track = trk if gs is not None and gs >= MOVING_KT and trk is not None else hdg      # true track when moving, else the true heading
    return {
        'lat': lat, 'lon': lon,
        'altFt': None if alt is None else round(alt),
        'aglFt': None if agl is None else round(agl),
        'onGround': _flag(snap.get('on_ground')),
        'headingDeg': None if hdg is None else round(hdg) % 360,
        'trackDeg': None if track is None else round(track) % 360,
        'gsKt': None if gs is None else round(gs),
        'iasKt': None if ias is None else max(0, round(ias)),
        'source': 'msfs',
    }


def _per_engine(snap, key, n, fn):
    """A list of n values of an indexed SimVar, converted by fn (None stays None)."""
    src = snap.get(key)
    out = []
    for i in range(n):
        v = _num(src[i]) if isinstance(src, (list, tuple)) and i < len(src) else None
        out.append(None if v is None else fn(v))
    return out


def _scaled(snap, key, factor):
    v = _num(snap.get(key))
    return None if v is None else v * factor


def to_raw(snap, wall):
    """A RAW sample for fpm_recorder: the units the script reads from X-Plane datarefs. `wall` is the wall time (epoch seconds) of the reading.
    `used` (throttle_used_ratio) does not exist in MSFS: it is filled from the throttle lever (the ONE departure, see the head of this file), never invented."""
    n = _num(snap.get('engine_count'))
    n = 0 if n is None else max(0, int(n))
    atc = snap.get('atc_model')
    title, tail = snap.get('title'), snap.get('atc_id')
    comb = snap.get('combustion')
    etype = _num(snap.get('engine_type'))      # ENGINE TYPE: one value for the aircraft
    running = [None if i >= len(comb or ()) or comb[i] is None else (1 if _flag(comb[i]) else 0) for i in range(n)]
    on_ground, gear = _flag(snap.get('on_ground')), _flag(snap.get('gear_handle'))
    paused, replay = snap.get('paused'), snap.get('replay')
    throttle = _per_engine(snap, 'throttle_pct', n, lambda v: v / 100)
    return {
        'wall': wall,
        'ff': _per_engine(snap, 'ff_pph', n, lambda v: v * KG_PER_LB / 3600),
        'rpm': _per_engine(snap, 'rpm', n, lambda v: v),
        'throttle': throttle,
        'used': list(throttle),
        'n1': _per_engine(snap, 'n1_pct', n, lambda v: v),
        'n2': _per_engine(snap, 'n2_pct', n, lambda v: v),
        'mixture': _per_engine(snap, 'mixture_pct', n, lambda v: v / 100),
        'running': running,
        'etype': [None if etype is None else (0 if int(etype) == PISTON else NOT_PISTON)] * n,
        'lat': _num(snap.get('lat')), 'lon': _num(snap.get('lon')),
        'msl_m': _scaled(snap, 'alt_ft', FT_M), 'agl_m': _scaled(snap, 'agl_ft', FT_M),
        'pressure_ft': _num(snap.get('pressure_alt_ft')),
        'gs_mps': _scaled(snap, 'gs_kt', 1 / KT_PER_MPS), 'tas_mps': _scaled(snap, 'tas_kt', 1 / KT_PER_MPS),
        'ias': _num(snap.get('ias_kt')), 'vs': _num(snap.get('vs_fpm')),
        'on_ground': None if on_ground is None else int(on_ground),
        'clock': _num(snap.get('sim_time')),
        'paused': 1 if paused else 0, 'replay': 1 if replay else 0,
        'engine_count': n,
        'gear': None if gear is None else int(gear),
        'flaps': _scaled(snap, 'flaps_pct', 0.01),
        'tank': _scaled(snap, 'fuel_total_lb', KG_PER_LB),
        'icao': atc if isinstance(atc, str) and ICAO.fullmatch(atc) else 'UNKNOWN',     # MSFS 2020 often gives a localisation key there
        'tail': tail if isinstance(tail, str) else '',
        'file': title if isinstance(title, str) else None,
        'profile': 'MSFS',
        'rpm_source': 'GENERAL ENG RPM',
        'throttle_source': 'GENERAL ENG THROTTLE LEVER POSITION',
    }
