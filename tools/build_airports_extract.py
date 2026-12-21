"""Authoring tool: makes the extract of aerodromes that ships with the suite (frame/aerodb/airports_extract.json).

NOT shipped (it is outside TOOLS and TOOLS_IN of tools/publish_dist.py and outside TOOL_FILES; no packaged module imports it): the pilot's station never runs
it and never contacts its two hosts. Only its RESULT, a data file of the repository, is shipped, and it is validated when it is read like any file of data.

What it does, decided by the user and the ergonomist on 21 December 2026 (« oui pour la liste d'aérodromes livrée ») and written by the ergonomist as a host
decision: the open data of OurAirports (public domain, an UNOFFICIAL source) is read ONCE by the author, who runs the tool or says to run it, and reduced to
the aerodromes that are OPEN and have an ICAO code of four letters, small aerodromes and heliports included: code, name, city, country, position, kind. Nothing
else of the source file is kept.

Network (Sécurisation, 21 Dec 2026): https only; a CLOSED list of exactly two hosts written below; a redirection is followed only to one of the two, in https, three
hops at most; the honest User-Agent of the launcher (outbound.UA); one request at a time; no way round a refusal: a 403 or a 429 STOPS and says so with a fixed sentence.
It runs only with the explicit argument `--oui-je-lance` (or with `--from-file`, which reads a file the author put there and never touches the network), never at
import and never from a test: the cases of this tool replace the opener by a false site.

The downloaded file is untrusted: bounded BEFORE it is kept (size, number of lines, length of a field), read as a stream, never executed; every row is checked again
(ICAO code, finite latitude and longitude inside their bounds, country of two letters, kind of a closed list); a bad row is counted and dropped, never corrected;
a name or a city carrying a character that a page could take for markup is refused with its row; one atomic write of the extract.

Provenance is written IN the extract (hosts, date of the read, SHA-256 of the file read, « public domain, unofficial source »): an official source already there
is never replaced by a value of this one (the reader takes the base first and the extract only for the codes the base does not have).

Usage (root of the repository):
    python tools/build_airports_extract.py --oui-je-lance [--out frame/aerodb/airports_extract.json]
    python tools/build_airports_extract.py --from-file airports.csv [--out ...]
"""
import csv
import datetime
import hashlib
import io
import json
import math
import os
import re
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import outbound  # noqa: E402  (the honest User-Agent and the log of a failure, no secret)

HOSTS = ('davidmegginson.github.io', 'ourairports.com')      # the CLOSED list: two exact hosts, never read from a page or an argument
URL = 'https://davidmegginson.github.io/ourairports-data/airports.csv'
OUT = os.path.join(ROOT, 'frame', 'aerodb', 'airports_extract.json')
MAX_BYTES = 64 * 1024 * 1024      # the file of the source is about a dozen MiB: beyond this size nothing is kept
MAX_ROWS = 200000
MAX_FIELD = 400
MAX_HOPS = 3
TIMEOUT = 60
SCHEMA = 1
LICENCE = 'public domain, unofficial source'
KINDS = {'large_airport': 'AD', 'medium_airport': 'AD', 'small_airport': 'AD', 'seaplane_base': 'AD', 'heliport': 'HP'}      # closed: closed, balloonport and others are left out
ICAO = re.compile(r'[A-Z]{4}\Z')
COUNTRY = re.compile(r'[A-Z]{2}\Z')
BAD = re.compile(r'[<>"`\\\x00-\x1f\x7f]')      # what a page could take for markup, and the control characters: the row is refused, not repaired
NAME_MAX, CITY_MAX = 80, 60
REFUSED = 'refused by the site of OurAirports'      # the fixed sentence of a 403 / 429: nothing of the answer is said


class Stop(Exception):
    """The run stops and says why in a fixed sentence (a refusal of the site, a bound passed, a redirection refused)."""


def host_ok(url):
    """True for an https address whose host is EXACTLY one of the two, without port (443 written is accepted), credentials or fragment."""
    try:
        u = urllib.parse.urlsplit(str(url))
        port = u.port
    except ValueError:
        return False
    return (u.scheme == 'https' and (u.hostname or '') in HOSTS and port in (None, 443) and u.username is None and u.password is None and not u.fragment
            and u.netloc.lower() == (u.hostname or '') + (':443' if port == 443 else ''))


class TwoHosts(urllib.request.HTTPRedirectHandler):
    """A redirection is followed only to one of the two hosts, in https, three hops at most."""
    max_redirections = MAX_HOPS

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not host_ok(urllib.parse.urljoin(req.full_url, newurl)):
            raise urllib.error.HTTPError(newurl, code, 'redirect refused: not one of the two hosts, or not https', headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, urllib.parse.urljoin(req.full_url, newurl))


def make_opener():
    """The opener of the real run: the honest User-Agent, the redirections of TwoHosts; the cases give another one (a false site)."""
    return outbound.opener(TwoHosts, what='OurAirports (authoring tool)')


def read_url(url=URL, opener=None):
    """The bytes of the file, bounded before they are kept. Raises Stop: host outside the list, refusal (403 / 429, the fixed sentence), a bound passed."""
    if not host_ok(url):
        raise Stop('address refused before any request: not https or not one of the two hosts')
    opener = opener or make_opener()
    try:
        with opener.open(urllib.request.Request(url, headers={'Accept': 'text/csv'}), timeout=TIMEOUT) as r:
            body = r.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as e:
        raise Stop(REFUSED if e.code in (403, 429) else f'the site answered HTTP {e.code}')
    except (OSError, ValueError) as e:
        raise Stop(f'no answer ({type(e).__name__})')
    if len(body) > MAX_BYTES:
        raise Stop('the file is larger than the bound: nothing kept')
    return body


def clean(text, limit):
    """A name or a city: None when it carries a forbidden character or is empty after trimming; otherwise the spaces collapsed, cut at `limit`."""
    t = ' '.join(str(text or '').split())
    return None if not t or BAD.search(str(text or '')) else t[:limit]


def number(v, lo, hi):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) and lo <= x <= hi else None


def extract(data):
    """`(rows, counts)` from the bytes of the file: rows sorted by code, one per ICAO code (the first kept), [code, name, city, country, lat, lon, kind]; counts says
    what was read, kept and dropped (bad row, refused text, closed kind, duplicate). Raises Stop on a bound (lines, field length)."""
    text = io.TextIOWrapper(io.BytesIO(data), encoding='utf-8-sig', errors='replace', newline='')
    reader = csv.DictReader(text)
    out, seen = {}, set()
    n = {'read': 0, 'kept': 0, 'bad': 0, 'refused': 0, 'closed': 0, 'duplicate': 0}
    for row in reader:
        n['read'] += 1
        if n['read'] > MAX_ROWS:
            raise Stop('more lines than the bound: nothing kept')
        if any(len(str(v or '')) > MAX_FIELD for v in row.values() if not isinstance(v, list)):
            raise Stop('a field is longer than the bound: nothing kept')
        kind = KINDS.get(row.get('type'))
        if kind is None:
            n['closed'] += 1
            continue
        code = next((c for c in (str(row.get('gps_code') or '').strip().upper(), str(row.get('ident') or '').strip().upper()) if ICAO.match(c)), None)
        lat, lon = number(row.get('latitude_deg'), -90, 90), number(row.get('longitude_deg'), -180, 180)
        country = str(row.get('iso_country') or '').strip().upper()
        if code is None or lat is None or lon is None or not COUNTRY.match(country):
            n['bad'] += 1
            continue
        name, city = clean(row.get('name'), NAME_MAX), clean(row.get('municipality'), CITY_MAX) or ''
        if name is None or BAD.search(str(row.get('municipality') or '')):
            n['refused'] += 1
            continue
        if code in seen:
            n['duplicate'] += 1
            continue
        seen.add(code)
        out[code] = [code, name, city, country, round(lat, 5), round(lon, 5), kind]
        n['kept'] += 1
    return [out[k] for k in sorted(out)], n


def body_of(rows, data, counts, hosts_read, today=None):
    """The extract: provenance first, then the rows. Deterministic for a given file and a given day."""
    return {'schema': SCHEMA, 'source': {'hosts': list(hosts_read), 'licence': LICENCE, 'read': (today or datetime.date.today()).isoformat(),
                                         'sha256': hashlib.sha256(data).hexdigest(), 'counts': counts},
            'fields': ['icao', 'name', 'city', 'country', 'lat', 'lon', 'kind'], 'rows': rows}


def write_atomic(path, obj):
    """One atomic write: a temporary file next to the target, then the replacement. Returns the size in bytes."""
    text = json.dumps(obj, ensure_ascii=False, separators=(',', ':')) + '\n'
    folder = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(prefix='.airports.', suffix='.tmp', dir=folder)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    return len(text.encode('utf-8'))


def main(argv, opener=None, today=None):
    """Runs only with an explicit argument; never at import. Returns 0, or 2 when it stops (the sentence is printed)."""
    args = list(argv)
    out = OUT
    if '--out' in args:
        i = args.index('--out')
        out = args[i + 1] if i + 1 < len(args) else ''
        del args[i:i + 2]
    src = None
    if '--from-file' in args:
        i = args.index('--from-file')
        src = args[i + 1] if i + 1 < len(args) else ''
        del args[i:i + 2]
    if args not in (['--oui-je-lance'], []) or not out or (args == [] and src is None):
        print(__doc__.split('Usage')[1].strip() if 'Usage' in __doc__ else 'usage: --oui-je-lance | --from-file FILE')
        return 2
    try:
        if src is not None:
            with open(src, 'rb') as f:
                data = f.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES:
                raise Stop('the file is larger than the bound: nothing kept')
            hosts_read = ()
        else:
            data, hosts_read = read_url(URL, opener), (HOSTS[0],)
        rows, counts = extract(data)
        size = write_atomic(out, body_of(rows, data, counts, hosts_read, today))
    except Stop as e:
        print(f'stopped: {e}')
        return 2
    print(f'{counts["kept"]} aerodromes kept of {counts["read"]} lines ({counts}), {size} bytes -> {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
