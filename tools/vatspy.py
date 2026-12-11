"""VATSIM zone files of the VATSpy Data Project, read at BUILD time on the build workstation (SOG-0914).

The data are the FIR / UIR boundaries and the FIR / UIR / airport tables of https://github.com/vatsimnetwork/vatspy-data-project, licence
CC BY-SA 4.0. Rules of Sécurisation (see frame/aerodb/DECISIONS.md, 11 Dec 2026):
- the read is a job of the launcher (`tools/regen/vatspy.py`, verb base/vatspy), through `outbound` (named User-Agent), never through /__setup/net; the host is NOT in
  NET_HOSTS. A CLOSED table of TWO entries (HOSTS) says which host and which path form: https only, no port, no credentials, no query, no fragment, no `..`, `//` or `%`,
  no redirect to another host (outbound.SameHost; the final address is checked against the table too);
- bounded: 8 MiB per file counted on the bytes read AND on the decompressed bytes (net_relay.read_capped), gzip asked, 5 s to connect and 30 s for the whole file; THE SHAPE decides,
  never the Content-Type (Boundaries: a FeatureCollection of at most 5 000 Polygon / MultiPolygon features, finite coordinates, 2 000 000 vertices at most, an `id` of 32 signs in
  [A-Za-z0-9_-]; VATSpy.dat: UTF-8, only the sections [Countries], [Airports], [FIRs], [UIRs], [IDL], 100 000 lines of 500 signs at most);
- pinned: the SHA of the head of `master` is read first (`Accept: application/vnd.github.sha`, 40 hexadecimal signs), then BOTH files at that SHA, so that they come from one
  commit; a 403 / 429 is « not read » and the previous copy stays; a refusal keeps the previous result, never a half file; one read at a time, at most one per hour, never in the
  background, no token, no git identity, no cookie;
- written under data/local/vatsim/ (it stays on the workstation: the raw source files, read.json) with a temporary file opened 'xb' then replaced, never a link followed; only the
  DERIVATIVE is published, in data/sia/base/vatsim/ (airspaces.json with a notice in its head, NOTICE.json, NOTICE.txt), CC BY-SA 4.0 under the same licence, never mixed with the
  data of the SIA, SOG or IVAO. Readers treat these files as hostile and apply the same bounds.
Standard library only."""
import calendar
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import net_relay  # noqa: E402
import outbound  # noqa: E402

REPO = 'vatsimnetwork/vatspy-data-project'
REPO_URL = f'https://github.com/{REPO}'
LICENCE = 'CC BY-SA 4.0'
LICENCE_URL = 'https://creativecommons.org/licenses/by-sa/4.0/'
RAW_HOST = 'raw.githubusercontent.com'
API_HOST = 'api.github.com'
FILES = ('Boundaries.geojson', 'VATSpy.dat')
SHA = re.compile(r'[0-9a-f]{40}')
# the CLOSED table: host -> the exact form of the path it may be asked; a host is ADDED here by a decision of Sécurisation, never read from a page
HOSTS = {
    RAW_HOST: re.compile(r'/vatsimnetwork/vatspy-data-project/[0-9a-f]{40}/(?:Boundaries\.geojson|VATSpy\.dat)'),
    API_HOST: re.compile(r'/repos/vatsimnetwork/vatspy-data-project/commits/master'),
}
SHA_URL = f'https://{API_HOST}/repos/{REPO}/commits/master'
CAP = 8 * 1048576
SHA_CAP = 64
CONNECT_S = 5
WALL_S = 30
MIN_GAP_S = 3600
MAX_FEATURES = 5000
MAX_VERTICES = 2_000_000
MAX_LINES = 100_000
MAX_LINE = 500
MAX_STATE = 65536
ID = re.compile(r'[A-Za-z0-9_-]{1,32}')
PREFIX = re.compile(r'[A-Za-z0-9_-]{0,32}')
SECTIONS = ('Countries', 'Airports', 'FIRs', 'UIRs', 'IDL')
LOCAL = ('local', 'vatsim')
PUBLISHED = ('sia', 'base', 'vatsim')
STATE_NAME = 'read.json'
PARSER_VERSION = 1


class Refused(Exception):
    """A read or a file refused: `reason` is the word the job says; the previous copy is kept."""

    def __init__(self, reason, detail=''):
        super().__init__(reason + (f': {detail}' if detail else ''))
        self.reason = reason


def check_url(url):
    """The address, if it is one of the closed table; Refused('url') otherwise (https only, no port, no credentials, no query, no fragment, no `..`, `//` or `%`)."""
    if not (isinstance(url, str) and re.fullmatch(r'[\x21-\x7e]+', url)):      # printable ASCII only: urlsplit strips a line break, the guard itself does not
        raise Refused('url')
    try:
        u = urllib.parse.urlsplit(url)
        port = u.port
    except ValueError:
        raise Refused('url')
    ok = (u.scheme == 'https' and u.hostname in HOSTS and u.netloc == u.hostname and port is None and not u.query and not u.fragment
          and '%' not in url and '..' not in u.path and '//' not in u.path and HOSTS[u.hostname].fullmatch(u.path) is not None)
    if not ok:
        raise Refused('url')
    return url


def raw_url(sha, name):
    """The address of one file at one commit (SHA of 40 lowercase hexadecimal signs; a name of FILES)."""
    if not (isinstance(sha, str) and SHA.fullmatch(sha) and name in FILES):
        raise Refused('url')
    return check_url(f'https://{RAW_HOST}/{REPO}/{sha}/{name}')


def default_open(req, timeout):
    """The opener of the launcher (named User-Agent, a redirect only to the same host, the failure said in the console)."""
    return outbound.opener().open(req, timeout=timeout)


def get(url, accept, cap=CAP, opener=None):
    """The whole body of ONE address of the table, bounded; Refused(reason) for everything else: 'url', 'rate' (403 / 429), 'http-<code>', 'network', 'timeout', 'too-large', 'encoding'."""
    check_url(url)
    req = urllib.request.Request(url, headers={'Accept': accept, 'Accept-Encoding': 'gzip'})
    t0 = time.monotonic()
    try:
        r = (opener or default_open)(req, CONNECT_S)
        try:
            final = getattr(r, 'geturl', lambda: url)()
            check_url(final)      # a redirect inside the same host must still land on the table
            return net_relay.read_capped(r, cap, t0 + WALL_S)
        finally:
            close = getattr(r, 'close', None)
            if close:
                close()
    except Refused:
        raise
    except urllib.error.HTTPError as e:
        raise Refused('rate' if e.code in (403, 429) else f'http-{e.code}')
    except net_relay.TooBig:
        raise Refused('too-large')
    except net_relay.BadEncoding:
        raise Refused('encoding')
    except TimeoutError:
        raise Refused('timeout')
    except (OSError, ValueError):
        raise Refused('network')


def read_sha(opener=None):
    """The SHA of the head of master: 40 lowercase hexadecimal signs and nothing else, in 64 bytes at most."""
    body = get(SHA_URL, 'application/vnd.github.sha', SHA_CAP, opener)
    try:
        text = body.decode('ascii')
    except UnicodeDecodeError:
        raise Refused('sha')
    if not SHA.fullmatch(text):
        raise Refused('sha')
    return text


def _num(v):
    # the bound comes FIRST: « <= » on an integer of any size is exact (math.isfinite on a 400-digit integer raises OverflowError); NaN and the infinities fail the bound
    return isinstance(v, (int, float)) and not isinstance(v, bool) and -1000 <= v <= 1000


def _ring(points, count):
    """One ring of a GeoJSON polygon as [[lat, lon], …] (the GeoJSON order is [lon, lat]); count: [vertices so far]."""
    if not isinstance(points, list) or len(points) < 4:
        raise Refused('shape', 'ring')
    out = []
    for p in points:
        if not isinstance(p, list) or len(p) < 2 or not _num(p[0]) or not _num(p[1]) or not -180 <= p[0] <= 180 or not -90 <= p[1] <= 90:
            raise Refused('shape', 'coordinate')
        count[0] += 1
        if count[0] > MAX_VERTICES:
            raise Refused('too-large', 'vertices')
        out.append([p[1], p[0]])
    return out


def _no_constant(name):
    raise ValueError(name)


def parse_boundaries(raw):
    """Boundaries.geojson (bytes) -> [{ id, oceanic, polygons: [[outer, hole, …], …] }] in the order of the file, or Refused. The shape is judged, never the Content-Type."""
    if not isinstance(raw, (bytes, bytearray)) or len(raw) > CAP:
        raise Refused('too-large')
    try:
        doc = json.loads(bytes(raw).decode('utf-8-sig'), parse_constant=_no_constant)
    except (ValueError, RecursionError):
        raise Refused('shape', 'not JSON')
    if not isinstance(doc, dict) or doc.get('type') != 'FeatureCollection' or not isinstance(doc.get('features'), list):
        raise Refused('shape', 'not a FeatureCollection')
    if len(doc['features']) > MAX_FEATURES:
        raise Refused('too-large', 'features')
    count, out = [0], []
    for f in doc['features']:
        if not isinstance(f, dict) or f.get('type') != 'Feature' or not isinstance(f.get('properties'), dict) or not isinstance(f.get('geometry'), dict):
            raise Refused('shape', 'feature')
        props, geo = f['properties'], f['geometry']
        fid = props.get('id')
        if not (isinstance(fid, str) and ID.fullmatch(fid)):
            raise Refused('shape', 'id')
        coords = geo.get('coordinates')
        if geo.get('type') == 'Polygon':
            polys = [coords]
        elif geo.get('type') == 'MultiPolygon':
            polys = coords
        else:
            raise Refused('shape', 'geometry')
        if not isinstance(polys, list) or not polys:
            raise Refused('shape', 'polygons')
        shaped = []
        for poly in polys:
            if not isinstance(poly, list) or not poly:
                raise Refused('shape', 'polygon')
            shaped.append([_ring(r, count) for r in poly])
        oc = props.get('oceanic')
        out.append({'id': fid, 'oceanic': oc in (1, '1', True, 'true'), 'polygons': shaped})
    if not out:
        raise Refused('shape', 'empty')
    return out


def parse_dat(raw):
    """VATSpy.dat (bytes) -> { firs: [{ icao, name, prefix, boundary }], uirs: [{ code, name, firs }], airports: n, countries: n, skipped: n } or Refused. UTF-8 only, the five sections only."""
    if not isinstance(raw, (bytes, bytearray)) or len(raw) > CAP:
        raise Refused('too-large')
    try:
        text = bytes(raw).decode('utf-8-sig')
    except UnicodeDecodeError:
        raise Refused('shape', 'not UTF-8')
    lines = text.split('\n')
    if len(lines) > MAX_LINES:
        raise Refused('too-large', 'lines')
    section, firs, uirs, counts, skipped = None, [], [], {'Airports': 0, 'Countries': 0}, 0
    for line in lines:
        line = line.rstrip('\r')
        if len(line) > MAX_LINE:
            raise Refused('too-large', 'line')
        s = line.strip()
        if not s or s.startswith(';'):
            continue
        if any(ord(ch) < 32 and ch != '\t' for ch in s):
            raise Refused('shape', 'control character')
        if s.startswith('['):
            name = s[1:-1] if s.endswith(']') else None
            if name not in SECTIONS:
                raise Refused('shape', 'section')
            section = name
            continue
        if section is None:
            raise Refused('shape', 'line outside a section')
        parts = [p.strip() for p in s.split('|')]
        if section in counts:
            counts[section] += 1
        elif section == 'FIRs':
            if len(parts) >= 4 and ID.fullmatch(parts[0]) and PREFIX.fullmatch(parts[2]) and (parts[3] == '' or ID.fullmatch(parts[3])):
                firs.append({'icao': parts[0], 'name': parts[1][:120], 'prefix': parts[2], 'boundary': parts[3] or parts[0]})
            else:
                skipped += 1
        elif section == 'UIRs':
            members = [m.strip() for m in (parts[2] if len(parts) > 2 else '').split(',') if m.strip()]
            if len(parts) >= 3 and ID.fullmatch(parts[0]) and members and all(ID.fullmatch(m) for m in members):
                uirs.append({'code': parts[0], 'name': parts[1][:120], 'firs': members})
            else:
                skipped += 1
    if not firs:
        raise Refused('shape', 'no FIR')
    return {'firs': firs, 'uirs': uirs, 'airports': counts['Airports'], 'countries': counts['Countries'], 'skipped': skipped}


def _iso(t):
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t))


def derive(boundaries, dat, sha, read_at):
    """The published derivative (airspaces.json as a dict, notice as a dict): one record per boundary id, rings as [[lat, lon], …] exactly as the source draws them (outer rings in
    `rings`, interior rings in `holes`, no vertex added, removed or moved), the ICAO codes, names and callsign prefixes joined from [FIRs]; the [UIRs] kept as `uirs`."""
    by = {}
    for fir in dat['firs']:
        by.setdefault(fir['boundary'], []).append(fir)
    records, seen = [], {}
    for b in boundaries:
        rec = seen.get(b['id'])
        if rec is None:
            rows = by.get(b['id'], [])
            own = next((r for r in rows if r['icao'] == b['id']), rows[0] if rows else None)
            rec = {'type': 'FIR', 'id': b['id'], 'code': own['icao'] if own else None, 'name': own['name'] if own else b['id'],
                   'prefixes': sorted({r['prefix'] or r['icao'] for r in rows}), 'icaos': sorted({r['icao'] for r in rows}), 'oceanic': b['oceanic'],
                   'rings': [], 'holes': [], 'origin': 'vatsim'}
            seen[b['id']] = rec
            records.append(rec)
        for poly in b['polygons']:
            rec['rings'].append(poly[0])
            rec['holes'].extend(poly[1:])
    records.sort(key=lambda r: r['id'])
    known = {r['id'] for r in records}
    uirs = [{'code': u['code'], 'name': u['name'], 'firs': [m for m in u['firs'] if m in known]} for u in dat['uirs']]
    notice = {
        'source': 'VATSpy Data Project (VATSIM)', 'repository': REPO_URL, 'files': list(FILES), 'commit': sha, 'readAt': read_at,
        'licence': LICENCE, 'licenceUrl': LICENCE_URL,
        'changes': [
            'Boundaries.geojson read as GeoJSON polygons and rewritten as [latitude, longitude] rings: the outer rings in `rings`, the interior rings in `holes`; no vertex added, removed or moved.',
            'The ICAO codes, names and callsign prefixes are joined from the [FIRs] section of VATSpy.dat; the [UIRs] section is kept as `uirs` (their member FIRs only).',
            'The [Countries], [Airports] and [IDL] sections are not republished.'],
        'share': 'This derivative is shared under the same licence, CC BY-SA 4.0.'}
    doc = {'schema': 2, 'kind': 'airspaces', 'zone': 'vatsim', 'cycle': read_at[:10], 'parserVersion': PARSER_VERSION, 'notice': notice, 'uirs': uirs, 'data': records}
    return doc, notice


def notice_text(notice):
    """NOTICE.txt: the mention of the source and of the licence, in plain text."""
    lines = ['VATSIM FIR boundaries (derived from the VATSpy Data Project)', '',
             f'Source: {notice["source"]} - {notice["repository"]}', f'Files read: {", ".join(notice["files"])}', f'Commit read: {notice["commit"]}',
             f'Read on: {notice["readAt"]}', f'Licence: {notice["licence"]} - {notice["licenceUrl"]}', '', 'What was changed:']
    lines += [f'- {c}' for c in notice['changes']]
    lines += ['', notice['share'], '']
    return '\n'.join(lines)


def write_atomic(path, body, root=None):
    """A temporary file opened 'xb' (a left-over or a link put at that name is removed, never followed), then the replacement. A link at the folder is refused; with `root`, the folder must
    also resolve to the same place under the real root (a link or a junction on any parent is seen: the real path differs)."""
    folder = os.path.dirname(path)
    if os.path.islink(folder):
        raise OSError('the folder is a link')

    def resolves(d):      # the real path of d is where it should be under the real root
        want = os.path.normpath(os.path.join(os.path.realpath(root), os.path.relpath(os.path.abspath(d), os.path.abspath(root))))
        return os.path.normcase(os.path.realpath(d)) == os.path.normcase(want)
    if root is not None:
        near = folder      # BEFORE creating anything: the nearest existing parent must not lead elsewhere
        while not os.path.isdir(near) and near != os.path.dirname(near):
            near = os.path.dirname(near)
        if not resolves(near):
            raise OSError('the folder resolves elsewhere (a link or a junction)')
    os.makedirs(folder, exist_ok=True)
    if root is not None and not resolves(folder):
        raise OSError('the folder resolves elsewhere (a link or a junction)')
    tmp = path + '.part'
    try:
        if os.path.lexists(tmp):
            os.unlink(tmp)
        with open(tmp, 'xb') as f:
            f.write(body)
        os.replace(tmp, path)
    finally:
        if os.path.lexists(tmp):
            try:
                os.unlink(tmp)
            except OSError:
                pass


def read_bounded(path, cap=CAP):
    """The bytes of a file of the workstation or of the data repository (hostile): refused if a link, not a file or larger than cap; None if absent."""
    try:
        st = os.lstat(path)
    except OSError:
        return None
    if not os.path.isfile(path) or os.path.islink(path) or st.st_size > cap:
        return None
    with open(path, 'rb') as f:
        return f.read(cap + 1)


def load_state(data):
    """read.json of the workstation (hostile too): { sha, readAt, triedAt } or {}."""
    raw = read_bounded(os.path.join(data, *LOCAL, STATE_NAME), MAX_STATE)
    try:
        doc = json.loads(raw.decode('utf-8')) if raw else None
    except (ValueError, UnicodeDecodeError):
        doc = None
    if not isinstance(doc, dict):
        return {}
    ok = {}
    if isinstance(doc.get('sha'), str) and SHA.fullmatch(doc['sha']):
        ok['sha'] = doc['sha']
    for k in ('readAt', 'triedAt'):
        if isinstance(doc.get(k), str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z', doc[k]):
            ok[k] = doc[k]
    return ok


def _ts(iso):
    try:
        return calendar.timegm(time.strptime(iso, '%Y-%m-%dT%H:%M:%SZ'))
    except (ValueError, OverflowError):
        return 0


def read(data, now=None, opener=None, fresh=None):
    """ONE read of the source, pinned: { ok, reason, sha?, kept?, … }. reason: 'recent' (less than an hour since the last try: nothing asked), 'unchanged' (the head is the SHA already held),
    'read' (both files at the new SHA, validated, written under data/local/vatsim/), or the reason of a refusal ('rate', 'sha', 'url', 'shape', 'too-large', …: the previous copy stays).
    `fresh`, a dict, receives what was read THIS turn ({ sha, readAt, features, dat }): it is the only source of a publication, the raw copies of data/local are informative (hostile files).
    'unchanged' only when the NOTICE.json already published carries the head SHA; a date of the last try in the future is ignored (a forged read.json must not lock the read)."""
    now = time.time() if now is None else now
    state = load_state(data)
    if state.get('triedAt') and 0 <= now - _ts(state['triedAt']) < MIN_GAP_S:
        return {'ok': True, 'reason': 'recent', **({'sha': state['sha']} if 'sha' in state else {})}
    keep = {'kept': state['sha']} if 'sha' in state else {}

    def tried(extra):
        try:
            write_atomic(os.path.join(data, *LOCAL, STATE_NAME), json.dumps({**state, **extra}, separators=(',', ':')).encode('utf-8'), data)
        except OSError:
            pass
    try:
        sha = read_sha(opener)
        if sha == published_sha(data):
            tried({'triedAt': _iso(now)})
            return {'ok': True, 'reason': 'unchanged', 'sha': sha}
        bodies = {n: get(raw_url(sha, n), 'application/octet-stream', CAP, opener) for n in FILES}
        features = parse_boundaries(bodies['Boundaries.geojson'])
        dat = parse_dat(bodies['VATSpy.dat'])
    except (Refused, OverflowError) as e:      # a number out of any bound is a refused shape, never a crash
        tried({'triedAt': _iso(now)})
        return {'ok': False, 'reason': getattr(e, 'reason', 'shape'), 'message': str(e), **keep}
    try:
        for n in FILES:
            write_atomic(os.path.join(data, *LOCAL, n), bodies[n], data)
        tried({'sha': sha, 'readAt': _iso(now), 'triedAt': _iso(now)})
    except OSError:
        return {'ok': False, 'reason': 'write', **keep}
    if fresh is not None:
        fresh.update(sha=sha, readAt=_iso(now), features=features, dat=dat)
    return {'ok': True, 'reason': 'read', 'sha': sha, 'readAt': _iso(now), 'features': len(features), 'firs': len(dat['firs']), 'uirs': len(dat['uirs'])}


def published_sha(data):
    """The commit of the derivative now published (None if none or unreadable)."""
    raw = read_bounded(os.path.join(data, *PUBLISHED, 'NOTICE.json'), MAX_STATE)
    try:
        doc = json.loads(raw.decode('utf-8')) if raw else None
    except (ValueError, UnicodeDecodeError):
        return None
    sha = doc.get('commit') if isinstance(doc, dict) else None
    return sha if isinstance(sha, str) and SHA.fullmatch(sha) else None


def publish(data, fresh=None):
    """The derivative of what `read` just read (`fresh`: { sha, readAt, features, dat }) into data/sia/base/vatsim/, only when the SHA is not the published one. -> { written, paths (relative
    to data/), sha, records }. NEVER of the raw copies of data/local/vatsim/ (hostile files that could carry a forged drawing under the name of the true commit): without `fresh`, nothing is written."""
    if not fresh or not all(k in fresh for k in ('sha', 'readAt', 'features', 'dat')):
        return {'written': False, 'reason': 'not-read', 'paths': []}
    if published_sha(data) == fresh['sha']:
        return {'written': False, 'reason': 'unchanged', 'sha': fresh['sha'], 'paths': []}
    try:
        doc, notice = derive(fresh['features'], fresh['dat'], fresh['sha'], fresh['readAt'])
    except (Refused, OverflowError) as e:
        return {'written': False, 'reason': getattr(e, 'reason', 'shape'), 'message': str(e), 'paths': []}
    body = json.dumps(doc, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    folder = os.path.join(data, *PUBLISHED)
    files = {'airspaces.json': body, 'NOTICE.json': (json.dumps(notice, ensure_ascii=False, indent=1) + '\n').encode('utf-8'),
             'NOTICE.txt': notice_text(notice).encode('utf-8')}
    for name in ('airspaces.json', 'NOTICE.txt', 'NOTICE.json'):      # the notice last: it says the commit that the other two hold
        write_atomic(os.path.join(folder, name), files[name], data)
    return {'written': True, 'sha': fresh['sha'], 'records': len(doc['data']), 'paths': ['/'.join(PUBLISHED + (n,)) for n in files]}
