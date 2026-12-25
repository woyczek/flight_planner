"""The launcher's chart cache (SOG-0903, lot 1): the charts that the Map opens, kept by the launcher so that the page opens a LOCAL copy of the address it already knows.

How it works (decisions of 10 Dec 2026: the user, the ergonomist, Sécurisation):
- the page gives the launcher the address of the chart it shows (POST /__setup/chart-cache/prepare { url }); the launcher fetches it ONCE, keeps it, and answers the local link
  `/__cache/<host>/<path>` that the page opens in its place; GET /__cache/<host>/<path> only SERVES the copy (never fetches: an <img> or an iframe of any site could otherwise make the
  launcher fetch). Whatever goes wrong, the page keeps the remote link, silently.
- the launcher acts as a TRANSPARENT proxy towards the origin: the User-Agent of the browser is kept (printable ASCII, 300 signs at most), NO X-Forwarded-For (the origin sees what it sees today).
- bounds (Sécurisation): a CLOSED table of hosts, each with the closed form of its paths (https only, no port, no credentials, no query, no fragment, no `..`); the redirections only to the same host
  (outbound.SameHost); 32 MiB a file; the type by signature (`%PDF-`); ONE fetch at a time; 12 a minute; a ceiling in MiB (2 048 by default, 64 to 4 096), eviction of the least recently used copy.
- the folder is `<suite>/.launcher/chartcache/` (a cache that evicts itself does not belong in data/, where « never purged » holds): `<sha256 of host + path>.pdf`, nothing else but `limit.json`
  ({ "mio": n }) and the temporary files of a fetch under way. Names are the whole truth: no index to get out of step; the last use is the modification time of the copy.
The query of the local link (`?read=1&native=0&auto=1`: the data to keep with the chart, lot 2) is checked against the closed keys read, native, auto (0 / 1) and ignored today.
Standard library only."""
import hashlib
import os
import re
import shutil
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

import outbound
import state_roots

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER = os.path.join(state_roots.cache(ROOT), 'chartcache')      # beside the launcher in the ZIP form (<suite>/.launcher), in the cache folder of the system when installed
MIB = 1 << 20
LIMIT_DEFAULT, LIMIT_MIN, LIMIT_MAX = 2048, 64, 4096      # MiB (2 GiB since 17 Dec 2026: 500 was too small, the user's word)
FILE_MAX = 32 * MIB
FREE_MIN = 1 << 30      # a fetch is refused when the free space of the disk, less the largest file, would fall under 1 GiB (Sécurisation, 10 Dec 2026)
TIMEOUT = 30
PER_MINUTE = 12
QUERY_KEYS = ('read', 'native', 'auto')
SIA = 'www.sia.aviation-civile.gouv.fr'
HOSTS = {      # the CLOSED table: host -> the form of the path of a chart it publishes; a host is ADDED here by a decision (frame/aerodb/DECISIONS.md), never read from a page
    'www.sia.aviation-civile.gouv.fr': re.compile(r'/(?:media/)?dvd/eAIP_\d{2}_[A-Z]{3}_\d{4}/[A-Za-z0-9._~%/-]{1,240}\.pdf', re.ASCII),
    'www.aurora.nats.co.uk': re.compile(r'/htmlAIP/Publications/\d{4}-\d{2}-\d{2}-AIRAC/graphics/\d{1,12}\.pdf', re.ASCII),
}
NAME = re.compile(r'[0-9a-f]{64}\.pdf')
_FETCH = threading.Lock()      # one fetch at a time
_DISK = threading.RLock()      # the folder: write, evict, purge, one at a time
_RECENT = []                   # the instants of the last fetches (12 a minute)


def split(url):
    """(host, path) of an address of the closed table, or None: https, no port, no credentials, no query, no fragment, the path of the form of its host, no « .. » nor « // »."""
    try:
        u = urllib.parse.urlsplit(str(url))
        host, path = u.hostname, u.path
        port = u.port
    except ValueError:
        return None
    if u.scheme != 'https' or port is not None or u.username or u.password or u.query or u.fragment or not host or host not in HOSTS:
        return None
    plain = urllib.parse.unquote(path) if isinstance(path, str) else ''
    # ASCII only (a Unicode digit would pass \d and break the key) and no « %25 » (a second decoding would hide a « .. »)
    if not plain or not path.isascii() or '%25' in path or '..' in plain or '//' in plain or '\\' in plain or not HOSTS[host].fullmatch(path):
        return None
    return host, path


def link(host, path):
    """The local link of a chart: /__cache/<host><path>."""
    return f'/__cache/{host}{path}'


def key(host, path):
    return hashlib.sha256(f'{host}{path}'.encode('ascii')).hexdigest()


def limit(folder=None):
    """The ceiling in MiB: limit.json, an integer in 64 to 4 096, else 2 048 (a hostile or damaged file is the default, never a value out of bounds)."""
    folder = folder or FOLDER
    try:
        with open(os.path.join(folder, 'limit.json'), 'rb') as f:
            raw = f.read(200)
        m = re.fullmatch(rb'\s*\{\s*"mio"\s*:\s*(\d{1,5})\s*\}\s*', raw)
        n = int(m.group(1)) if m else None
    except OSError:
        n = None
    return n if n is not None and LIMIT_MIN <= n <= LIMIT_MAX else LIMIT_DEFAULT


def set_limit(mio, folder=None):
    """Set the ceiling (an integer in 64 to 4 096, never a bool), then evict down to it; the new ceiling, or None when the value is out of bounds."""
    folder = folder or FOLDER
    if not isinstance(mio, int) or isinstance(mio, bool) or not LIMIT_MIN <= mio <= LIMIT_MAX:
        return None
    with _DISK:
        os.makedirs(folder, exist_ok=True)
        tmp = os.path.join(folder, 'limit.json.tmp')
        with open(tmp, 'w', encoding='ascii') as f:
            f.write('{"mio": %d}\n' % mio)
        os.replace(tmp, os.path.join(folder, 'limit.json'))
        evict(folder)
    return mio


def entries(folder=None):
    """[(name, size, mtime)] of the copies: regular files of the form <64 hex>.pdf (never a link, never another name)."""
    folder = folder or FOLDER
    out = []
    try:
        names = os.listdir(folder)
    except OSError:
        return out
    for n in names:
        if not NAME.fullmatch(n):
            continue
        try:
            st = os.lstat(os.path.join(folder, n))
        except OSError:
            continue
        if os.path.isfile(os.path.join(folder, n)) and not os.path.islink(os.path.join(folder, n)):
            out.append((n, st.st_size, st.st_mtime))
    return out


def measure(folder=None):
    """{ bytes, count, mio } of the cache: the size of the copies, their number, the ceiling in MiB."""
    folder = folder or FOLDER
    es = entries(folder)
    return {'bytes': sum(e[1] for e in es), 'count': len(es), 'mio': limit(folder)}


def evict(folder=None, keep=None):
    """Remove the least recently used copies until the cache is within the ceiling (never `keep`, the copy just put). → the number removed."""
    folder = folder or FOLDER
    cap, removed = limit(folder) * MIB, 0
    with _DISK:
        es = sorted(entries(folder), key=lambda e: e[2])
        total = sum(e[1] for e in es)
        for n, size, _t in es:
            if total <= cap:
                break
            if n == keep:
                continue
            try:
                os.remove(os.path.join(folder, n))
            except OSError:
                continue
            total -= size
            removed += 1
    return removed


def purge(folder=None):
    """Remove every copy (and the temporary files of a fetch that was cut): the folder of the cache only, no other. → { removed, bytes }."""
    folder = folder or FOLDER
    removed = freed = 0
    with _DISK:
        for n, size, _t in entries(folder):
            try:
                os.remove(os.path.join(folder, n))
            except OSError:
                continue
            removed += 1
            freed += size
        try:
            for n in os.listdir(folder):
                if n.endswith('.tmp') and n != 'limit.json.tmp':
                    try:
                        os.remove(os.path.join(folder, n))
                    except OSError:
                        pass
        except OSError:
            pass
    return {'removed': removed, 'bytes': freed}


def find(host, path, folder=None, touch=True):
    """The path of the kept copy of an address of the closed table, or None; a use renews the copy (its modification time: the eviction takes the oldest first)."""
    folder = folder or FOLDER
    p = os.path.join(folder, key(host, path) + '.pdf')
    try:
        if os.path.islink(p) or not os.path.isfile(p):
            return None
        if touch:
            os.utime(p, None)
    except OSError:
        return None
    return p


def agent(ua):
    """The User-Agent of the browser, kept for the origin (transparent proxy): printable ASCII, 300 signs at most; the launcher's own when there is none."""
    s = str(ua or '')
    return s if 0 < len(s) <= 300 and re.fullmatch(r'[\x20-\x7e]+', s) else outbound.UA


def _tick(now):
    """True if a fetch may start now (12 in the last minute at most)."""
    _RECENT[:] = [t for t in _RECENT if now - t < 60]
    if len(_RECENT) >= PER_MINUTE:
        return False
    _RECENT.append(now)
    return True


def prepare(url, ua='', folder=None, opener=None, now=None, local=None):
    """Make sure that the chart of `url` is kept. → { ok: True, link, fetched: bool } | { ok: False, reason } with reason in
    'url' (not an address of the closed table), 'busy' (a fetch is under way), 'rate', 'too-large', 'not-pdf', 'unreachable', 'disk'. The page keeps the remote link on any refusal."""
    folder = folder or FOLDER
    parts = split(url)
    if parts is None:
        return {'ok': False, 'reason': 'url'}
    host, path = parts
    if (local is not None and local(f'https://{host}{path}')) or find(host, path, folder):      # a chart already in data/local/ (lot 2) is served from there: no request
        return {'ok': True, 'link': link(host, path), 'fetched': False}
    if not _FETCH.acquire(blocking=False):
        return {'ok': False, 'reason': 'busy'}
    try:
        if not _tick(time.time() if now is None else now):
            return {'ok': False, 'reason': 'rate'}
        os.makedirs(folder, exist_ok=True)
        if _free(folder) < FREE_MIN + FILE_MAX:
            return {'ok': False, 'reason': 'disk'}
        dest = os.path.join(folder, key(host, path) + '.pdf')
        tmp = dest + '.tmp'
        op = opener or outbound.opener(what='cartes')
        req = urllib.request.Request(f'https://{host}{path}', headers={'User-Agent': agent(ua), 'Accept': 'application/pdf'})
        try:
            with op.open(req, timeout=TIMEOUT) as r:
                final = urllib.parse.urlsplit(r.geturl()) if hasattr(r, 'geturl') else None
                if final is not None and (final.hostname != host or final.scheme != 'https' or (host == SIA and final.path != path)):      # SIA: a chart kept is filed under its address (chart_keep)
                    return {'ok': False, 'reason': 'unreachable'}
                size = r.headers.get('Content-Length') if getattr(r, 'headers', None) else None
                if size is not None and str(size).isdigit() and int(size) > FILE_MAX:
                    return {'ok': False, 'reason': 'too-large'}
                n, head = 0, b''
                with open(tmp, 'wb') as f:
                    while True:
                        block = r.read(1 << 16)
                        if not block:
                            break
                        if n == 0:
                            head = block[:5]
                        n += len(block)
                        if n > FILE_MAX:
                            f.close()
                            os.remove(tmp)
                            return {'ok': False, 'reason': 'too-large'}
                        f.write(block)
        except (urllib.error.URLError, OSError, ValueError):
            _drop(tmp)
            return {'ok': False, 'reason': 'unreachable'}
        if head != b'%PDF-':
            _drop(tmp)
            return {'ok': False, 'reason': 'not-pdf'}
        try:
            with _DISK:
                os.replace(tmp, dest)
                evict(folder, keep=os.path.basename(dest))
        except OSError:
            _drop(tmp)
            return {'ok': False, 'reason': 'disk'}
        return {'ok': True, 'link': link(host, path), 'fetched': True}
    finally:
        _FETCH.release()


def _free(folder):
    """The free space of the disk of the folder, in bytes (0 when it cannot be read: nothing is written then)."""
    try:
        return shutil.disk_usage(folder).free
    except OSError:
        return 0


def _drop(path):
    try:
        os.remove(path)
    except OSError:
        pass


def target(path):
    """(host, path, query) of a local link `/__cache/<host>/<path>[?query]`, or None: the host and the path of the closed table, the query empty or made of the closed keys (0 / 1), one value each."""
    p = urllib.parse.urlsplit(path)
    if not p.path.startswith('/__cache/'):
        return None
    rest = p.path[len('/__cache/'):]
    host, _, tail = rest.partition('/')
    q = urllib.parse.parse_qs(p.query, keep_blank_values=True)
    if any(k not in QUERY_KEYS or len(v) != 1 or v[0] not in ('0', '1') for k, v in q.items()):
        return None
    if split(f'https://{host}/{tail}') is None:
        return None
    return host, f'/{tail}', {k: v[0] for k, v in q.items()}


def workstation(h, post=False):
    """The request comes from the page of THIS workstation: loopback client, neither the local network nor the relay, Host of this workstation, and the browser says where it comes from
    (Sec-Fetch-Site same-origin or none, PRESENT: a program, an <img> or an iframe of another site do not pass); a POST also carries the header of the setup pages (`_allowed`)."""
    if h.client_address[0] not in ('127.0.0.1', '::1') or h._lan() or h._relay() or not h._local_host():
        return False
    if h.headers.get('Sec-Fetch-Site') not in ('same-origin', 'none'):
        return False
    return h._allowed() if post else h.headers.get('Sec-Fetch-Dest') in ('document', 'iframe', 'embed', 'object')


def serve(h, folder=None, local=None):
    """GET /__cache/<host>/<path>: the copy of data/local/ (`local(url)`, lot 2) or the kept copy, or a refusal; NEVER a fetch. 403 for the guards, 404 when there is no copy."""
    folder = folder or FOLDER
    t = target(h.path)
    if t is None or not workstation(h):
        return h._json({'error': 'refusé'}, 403)
    p = (local(f'https://{t[0]}{t[1]}') if local is not None else None) or find(t[0], t[1], folder)
    if p is None:
        return h._json({'error': 'absent'}, 404)
    try:
        with open(p, 'rb') as f:
            body = f.read(FILE_MAX + 1)
    except OSError:
        return h._json({'error': 'absent'}, 404)
    if len(body) > FILE_MAX or body[:5] != b'%PDF-':
        return h._json({'error': 'absent'}, 404)
    h._strict_csp = "default-src 'none'; frame-ancestors 'self'"      # Setup.end_headers: this CSP (not `sandbox`: the viewer of the browser would be blocked), no-store, nosniff
    h.send_response(200)
    h.send_header('Content-Type', 'application/pdf')
    h.send_header('Content-Length', str(len(body)))
    h.send_header('Content-Disposition', 'inline; filename="chart.pdf"')
    h.end_headers()
    h.wfile.write(body)
    return None


def post(h, body, folder=None, local=None, then=None):
    """POST /__setup/chart-cache/prepare { url }: keep the chart of an address of the closed table and answer { ok, link, fetched } | { ok: false, reason }; the page keeps the remote link on a refusal.
    The guards of `workstation(post=True)`; the body is exactly { url: <string of 600 signs at most> }.
    `then(url, copy)` (lot 2, tools/chart_keep.py) gives a kept chart its place in data/local/ and says 'reading' while it is being read: the answer then carries `kept`."""
    folder = folder or FOLDER
    import json
    if not workstation(h, post=True):
        return h._json({'error': 'refusé'}, 403)
    try:
        a = json.loads(body or b'{}')
    except ValueError:
        a = None
    if not isinstance(a, dict) or set(a) != {'url'} or not isinstance(a['url'], str) or len(a['url']) > 600:
        return h._json({'ok': False, 'reason': 'url'}, 400)
    r = prepare(a['url'], h.headers.get('User-Agent') or '', folder, local=local)
    if then is not None and r['ok']:
        state = then(a['url'], find(*split(a['url']), folder, touch=False))
        if state:
            r = {**r, 'kept': state}
    return h._json(r, 200 if r['ok'] else 409 if r['reason'] in ('busy', 'rate') else 502 if r['reason'] in ('unreachable', 'too-large', 'not-pdf', 'disk') else 400)
