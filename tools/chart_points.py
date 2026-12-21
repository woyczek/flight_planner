"""The points that the procedures of an aerodrome publish, for the calage of its approach charts (SOG-0843, 14 Dec 2026): the witness of a calage by graticule (tools/iac_graticule.py).

READ ONLY and bounded: `data/proc/<cycle>/<ICAO>.json` (the file that the procedure reader wrote for the cycle) is read as an UNTRUSTED input — a real file under a folder with no link, at most MAX_FILE bytes,
the strict reader of the chart file — and only `procedures[].points[]` of it is kept, with the three fields that a calage needs (identifier, longitude, latitude). Nothing is invented: an identifier that
appears twice at places more than CONFLICT_DEG apart is AMBIGUOUS and is left out (a name with two places would prove nothing). The cycle is the one of the chart (the folder of its file); when the
aerodrome has no file for it, the most recent cycle before it is taken (the points of a fix move rarely from one cycle to the next).

`of(data, icao, cycle)` → { id: (longitude, latitude) } and the signature of that set (16 hexadecimal characters, a hash of the sorted points): a chart is read again when the points of the day, or the
position of its aerodrome (`arps`), are not the ones it was judged with. Standard library only."""
import hashlib
import json
import math
import os
import re

import aero_charts as A

PROC = ('proc',)
MAX_FILE = 16 * 1024 * 1024
MAX_POINTS = 5000
CONFLICT_DEG = 0.02
ID = re.compile(r'[A-Z0-9]{3,6}')
CYCLE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')


def _cycle_folder(data, icao, cycle):
    """The cycle whose file of this aerodrome is read: `cycle` itself, else the most recent before it that has one; None when there is none."""
    base = os.path.join(os.path.realpath(data), *PROC)
    if not A._chain_ok(data, PROC) or not A._real_dir(base):
        return None
    try:
        names = sorted(n for n in os.listdir(base)[:500] if CYCLE.fullmatch(n) and n <= cycle)
    except OSError:
        return None
    for n in reversed(names):
        if A._lstat_file(os.path.join(base, n, icao + '.json'), MAX_FILE) is not None and A._chain_ok(data, PROC + (n,)):
            return n
    return None


def of(data, icao, cycle):
    """({ id: (lon, lat) }, sig) of the published points of one aerodrome, or ({}, '') when there are none or the file is not of the closed form."""
    if not isinstance(icao, str) or not A.ICAO.fullmatch(icao) or not isinstance(cycle, str) or not CYCLE.fullmatch(cycle):
        return {}, ''
    found = _cycle_folder(data, icao, cycle)
    if found is None:
        return {}, ''
    path = os.path.join(os.path.realpath(data), *PROC, found, icao + '.json')
    try:
        doc = A._strict(A._read_file(path, MAX_FILE), MAX_FILE, depth=12, chars=False)
        procedures = doc['procedures']
        if not isinstance(procedures, list):
            return {}, ''
    except (OSError, A.Refused, KeyError, TypeError, ValueError):
        return {}, ''
    seen, bad, n = {}, set(), 0
    for proc in procedures[:2000]:
        for q in (proc.get('points') if isinstance(proc, dict) and isinstance(proc.get('points'), list) else [])[:500]:
            n += 1
            if n > MAX_POINTS * 20:
                break
            i, lon, lat = (q.get('id'), q.get('lon'), q.get('lat')) if isinstance(q, dict) else (None, None, None)
            if type(i) is not str or not ID.fullmatch(i) or type(lon) not in (int, float) or type(lat) not in (int, float):
                continue
            if not (-180 <= lon <= 180 and -90 <= lat <= 90):      # bounds only: a huge integer compares, `isfinite` of it overflows
                continue
            if i in seen and (abs(seen[i][0] - lon) > CONFLICT_DEG or abs(seen[i][1] - lat) > CONFLICT_DEG):
                bad.add(i)
            seen.setdefault(i, (float(lon), float(lat)))
    points = {i: seen[i] for i in sorted(seen) if i not in bad}
    if not points or len(points) > MAX_POINTS:
        return {}, ''
    sig = hashlib.sha256(json.dumps([[i, round(p[0], 5), round(p[1], 5)] for i, p in points.items()], separators=(',', ':')).encode('ascii')).hexdigest()[:16]
    return points, sig


RUNWAY_ID = re.compile(r'(?:RW)?((?:0[1-9]|[12][0-9]|3[0-6])[LRC]?)')
MAX_RUNWAYS = 64


def runways(data, icao, cycle):
    """({ number: { lon, lat } }, sig): the published ENDS of the runways of an aerodrome for the calage of its plan (SOG-0947, `tools/plan_fit.py`), from the `runways` of the same aerodrome file (`of`): the number (`10`, `RW10` of
    the CIFP read as `10`; `10L`) and the THR, `lat` / `lon`, the end of the pavement. Never the displaced threshold (`dthr`), never a record that carries `approx`. A number written twice with places more than CONFLICT_DEG
    apart is left out; so is a record whose place is not on the earth. ({}, '') when there is no file or it is not of the closed form. Read only, bounded, the same strict reader. `sig`: 16 hexadecimal characters of the set, so that
    a plan is read again when the published ends change."""
    if not isinstance(icao, str) or not A.ICAO.fullmatch(icao) or not isinstance(cycle, str) or not CYCLE.fullmatch(cycle):
        return {}, ''
    found = _cycle_folder(data, icao, cycle)
    if found is None:
        return {}, ''
    path = os.path.join(os.path.realpath(data), *PROC, found, icao + '.json')
    try:
        rows = A._strict(A._read_file(path, MAX_FILE), MAX_FILE, depth=12, chars=False)['runways']
        if not isinstance(rows, list):
            return {}, ''
    except (OSError, A.Refused, KeyError, TypeError, ValueError):
        return {}, ''
    seen, bad = {}, set()
    for row in rows[:MAX_RUNWAYS]:
        if not isinstance(row, dict) or row.get('approx'):
            continue
        m = RUNWAY_ID.fullmatch(row['id']) if isinstance(row.get('id'), str) else None
        lon, lat = row.get('lon'), row.get('lat')
        if not m or type(lon) not in (int, float) or type(lat) not in (int, float) or not (-180 <= lon <= 180 and -90 <= lat <= 90):
            continue
        if m[1] in seen and (abs(seen[m[1]]['lon'] - lon) > CONFLICT_DEG or abs(seen[m[1]]['lat'] - lat) > CONFLICT_DEG):
            bad.add(m[1])
        seen.setdefault(m[1], {'lon': float(lon), 'lat': float(lat)})
    out = {i: seen[i] for i in sorted(seen) if i not in bad}
    sig = hashlib.sha256(json.dumps([[i, round(p['lon'], 6), round(p['lat'], 6)] for i, p in out.items()], separators=(',', ':')).encode('ascii')).hexdigest()[:16] if out else ''
    return out, sig


BASE = ('sia', 'base')
MAX_AERODROMES_FILE = 24 * 1024 * 1024


def built(data, cycle):
    """False ONLY when the station has no `sia/base/fr/<cycle>/aerodromes.json` at all, for this cycle or an earlier one (nothing is built: `no-base`); True when a file is there, readable or REFUSED, and when the folder cannot be
    read (a refusal is never « not built »: a delivered calage is not let through for it)."""
    if not isinstance(cycle, str) or not CYCLE.fullmatch(cycle):
        return True
    base = os.path.join(os.path.realpath(data), *BASE, 'fr')
    try:
        if not os.path.lexists(base):
            return False
        if not A._chain_ok(data, BASE + ('fr',)) or not A._real_dir(base):
            return True
        return any(os.path.lexists(os.path.join(base, n, 'aerodromes.json')) for n in os.listdir(base)[:500] if CYCLE.fullmatch(n) and n <= cycle)
    except OSError:
        return True


def arps(data, cycle):
    """{ icao: (longitude, latitude) } of the aerodromes as the SIA base publishes them (`sia/base/fr/<cycle>/aerodromes.json`, the most recent cycle not later than `cycle`), or {}: a graticule
    calage must lay its aerodrome inside the page, and takes its hemisphere from it when the chart prints none. Read only, strict, bounded; the zone `fr` only (the charts come from the French eAIP)."""
    out = {}
    if not isinstance(cycle, str) or not CYCLE.fullmatch(cycle):
        return out
    base = os.path.join(os.path.realpath(data), *BASE, 'fr')
    try:
        if not A._chain_ok(data, BASE + ('fr',)) or not A._real_dir(base):
            return out
        names = sorted(n for n in os.listdir(base)[:500] if CYCLE.fullmatch(n) and n <= cycle)
        for n in reversed(names):
            path = os.path.join(base, n, 'aerodromes.json')
            if A._lstat_file(path, MAX_AERODROMES_FILE) is None or not A._chain_ok(data, BASE + ('fr', n)):
                continue
            doc = A._strict(A._read_file(path, MAX_AERODROMES_FILE), MAX_AERODROMES_FILE, depth=8, chars=False)
            seen = set()
            for row in doc['data'][:20000]:
                code = row.get('icao') if isinstance(row, dict) else None
                if isinstance(code, str) and A.ICAO.fullmatch(code) and code not in seen:
                    seen.add(code)
                    lon, lat = row.get('lon'), row.get('lat')
                    if type(lon) in (int, float) and type(lat) in (int, float) and -180 <= lon <= 180 and -90 <= lat <= 90:
                        out[code] = (float(lon), float(lat))
            return out
    except (OSError, A.Refused, KeyError, TypeError, ValueError):
        return {}
    return out


MATCH_KM = 150.0      # the navaids and points of the base that a name may be matched to: within this distance of the aerodrome
MAX_MATCH = 20000
MAX_BASE_FILE = 2_800_000      # about four times the largest file of the base, every zone and cycle present (measured 16 Dec 2026: points.json of `us` 675 759 bytes, navaids.json of `us` 159 990; `fr` 322 448 and 58 822). A file over it, or one that is refused, is SAID (`UNREADABLE`), never read as empty
class Unbuilt(dict):
    """The `matches` of a station whose SIA base of the cycle is not built (no aerodrome position at all): the same points, with the word that makes the page say `no-base` where it would say `no-position` or `no-points`."""


UNREADABLE = 'unreadable'      # the signature of `matches` when a file of the base is there and refused: the calage by the points says `base-unreadable`


def _base_rows(data, cycle, kind, cache=None):
    """The rows of `sia/base/fr/<cycle>/<kind>.json` (`navaids` or `points`: the most recent cycle not later than `cycle` that holds the file), read as an untrusted input, or []."""
    if cache is not None and (cycle, kind) in cache:
        return cache[(cycle, kind)]
    rows = _base_read(data, cycle, kind)
    if cache is not None:
        cache[(cycle, kind)] = rows      # parsed ONCE per (cycle, kind) in a pass: the base is read for the first aerodrome only
    return rows


def _base_read(data, cycle, kind):
    """The rows of the file, [] when there is none, None when the newest file that is there is REFUSED (over MAX_BASE_FILE, not strict JSON, not a list, a link): said, never read as empty."""
    base = os.path.join(os.path.realpath(data), *BASE, 'fr')
    try:
        if not A._chain_ok(data, BASE + ('fr',)) or not A._real_dir(base):
            return []
        for n in reversed(sorted(x for x in os.listdir(base)[:500] if CYCLE.fullmatch(x) and x <= cycle)):
            path = os.path.join(base, n, kind + '.json')
            if not os.path.lexists(path):
                continue
            if A._lstat_file(path, MAX_BASE_FILE) is None or not A._chain_ok(data, BASE + ('fr', n)):
                return None
            doc = A._strict(A._read_file(path, MAX_BASE_FILE), MAX_BASE_FILE, depth=8, chars=False)
            rows = doc.get('data') if isinstance(doc, dict) else doc      # a base file is { data: [...] } or the list itself
            return rows[:200000] if isinstance(rows, list) else None
    except (OSError, A.Refused, KeyError, TypeError, ValueError):
        return None
    return []


def zone_read(icao):
    """True when the zone of this aerodrome is one that the calage by the points reads: the SIA zone (`fr`, the regions of the French eAIP: `proc_sia.region_of`). Another State's aerodrome is NOT read yet
    (SOG-0934): the page says `zone-not-read`, which is not `no-position` (that one says that the base does not know the aerodrome)."""
    import proc_sia
    return proc_sia.region_of(icao) is not None


def matches(data, icao, cycle, arp, cache=None):
    """({ id: (lon, lat) }, sig): the places that a NAME written on a procedure chart can be matched to, for the calage by the named points (tools/iac_graticule.py `fit_points`): the points of the procedures of
    the aerodrome (`of`) and the navaids and points of the base of the cycle (the identifiers of three letters included) within MATCH_KM of the aerodrome `arp` (longitude, latitude; without it, the
    procedures' points only). It is for MATCHING names, never a witness: the witness of a calage by graticule stays `of`. A name that stands at two places more than CONFLICT_DEG apart (two points of one
    name, or one in the procedures and another in the base) is left out: it would prove nothing. Read only, bounded, the same strict reader."""
    mine, _sig = of(data, icao, cycle)
    seen, bad = dict(mine), set()
    if arp is not None and isinstance(cycle, str) and CYCLE.fullmatch(cycle):
        k = math.cos(math.radians(arp[1]))
        for kind in ('navaids', 'points'):
            rows = _base_rows(data, cycle, kind, cache)
            if rows is None:
                return {}, UNREADABLE      # a file of the base is there and refused: the caller says so (`base-unreadable`)
            for row in rows:
                i, lon, lat = (row.get('id'), row.get('lon'), row.get('lat')) if isinstance(row, dict) else (None, None, None)
                if type(i) is not str or not ID.fullmatch(i) or type(lon) not in (int, float) or type(lat) not in (int, float) or not (-180 <= lon <= 180 and -90 <= lat <= 90):
                    continue
                if math.hypot((lon - arp[0]) * k, lat - arp[1]) * 111.195 > MATCH_KM:
                    continue
                if i in seen and (abs(seen[i][0] - lon) > CONFLICT_DEG or abs(seen[i][1] - lat) > CONFLICT_DEG):
                    bad.add(i)
                seen.setdefault(i, (float(lon), float(lat)))
                if len(seen) > MAX_MATCH:
                    return {}, ''
    out = {i: seen[i] for i in sorted(seen) if i not in bad}
    sig = hashlib.sha256(json.dumps([[i, round(p[0], 5), round(p[1], 5)] for i, p in out.items()], separators=(',', ':')).encode('ascii')).hexdigest()[:16] if out else ''
    return out, sig
