"""The FRA points of EUROCONTROL taken by the application, at the need of a flight (31 Dec 2026; design accepted by Sécurisation under six conditions).

One call = ONE cycle: the publication page (one request), then the workbook that the page names (one request), read in the bounded child (`import_books.read_book_bounded`) and written as the
compiled book `data/local/rad/fra_<cycle>.json.gz`. Nothing of the workbook is kept (it is staged under a fixed temporary name and removed in every case).

The rules, one by one (the conditions of Sécurisation are numbered):
  * ONE host, `www.eurocontrol.int`, https (`net_hosts.FRA_HOST`: the final address of EACH request goes through `net_hosts.allowed`); no identifier, no cookie, only the header of the launcher.
  * NO redirection is followed, by the OPENER (condition 1: a redirection that is followed is a request that has already left): `outbound.NoRedirect`, a 3xx is a refusal of the site. The network is reached ONLY through
    `outbound` (G6, K2414: this module imports no network module of its own; what it borrows is `NoRedirect`, `Request`, `NET_ERRORS` and `not_resolved`).
  * The memory (`data/local/rad/.take-fra.json`, atomic write) says the attempt BEFORE each request (condition 2); a memory that cannot be read or written: no automatic request at all.
  * Strict budget (condition « STRICT »): an automatic take asks the page once and the workbook once per cycle, whatever happens; an answer of the site is never asked again; a name that is not resolved
    (socket.gaierror: nothing left the machine) is not counted. The gesture of the pilot (`auto` false) is free of the budget.
  * The page is UNTRUSTED text: a bounded scan of the `href` attributes (condition 4); only a PATH of the closed shape `PATH` is kept (condition 3: ASCII, 300 signs at most, no %, &, backslash or «..»,
    never another host: a `//` link is another host); the address of the workbook is built HERE (https + fixed host + that path). Page and workbook come without `Content-Encoding`. The four digits of the
    name are the AIRAC identifier (YYNN, « 2613 » for 24 Dec 2026), never the year: exactly ONE path of the wanted identifier, else `no-book`.
  * The workbook is read by `read_book_bounded` ONLY, its kind must be `fra` and its start the wanted cycle, else `cycle` (condition 5); the temporary file is created exclusively, never through a link,
    removed in every case and at the next pass.
Closed answer: { state: read | refused | failed, reason: None | http | network | too-large | too-slow | format | no-book | cycle | shape | write | child, status, requests }.
Python: standard library only."""
import json
import os
import re
import threading
import time
import urllib.error

TOOLS = os.path.dirname(os.path.abspath(__file__))
import net_hosts  # noqa: E402  (the closed tables of hosts)
import outbound  # noqa: E402  (the opener of the launcher: its header, its console)
import safe_json  # noqa: E402  (the one bounded reader of an untrusted JSON file)

ORIGIN = 'https://www.eurocontrol.int'
PAGE = ORIGIN + '/publication/free-route-airspace-fra-points-list-ecac-area'
FOLDER = ('local', 'rad')
MEMORY = '.take-fra.json'
STAGE = '.fra-take.xlsx'
PAGE_CAP = 1024 * 1024      # bytes: the page of the publication (about 170 kB when this was written)
BOOK_CAP = 16 * 1024 * 1024      # bytes: the workbook (about 1.6 MB when this was written)
TIMEOUT = 60      # seconds: each read of the socket once connected
WALL_PAGE = 120      # seconds: the whole body of the page
WALL_BOOK = 300      # seconds: the whole body of the workbook
MAX_HREFS = 5000      # attributes scanned in the page, never more
MAX_PATH = 300
MAX_MEMORY = 64 * 1024
KEEP = 8      # cycles that the memory remembers
BUDGET = 2      # requests per cycle, automatic take
XLSX_TYPES = ('application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'application/octet-stream')
OUTS = ('ok', 'http', 'network', 'too-large', 'too-slow', 'format', 'no-book', 'cycle', 'shape', 'write', 'child')
ISO = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')
# the three forms of the name seen over the years (« eurocontrol-airac-2613-fra-points-24-dec-2026 », « eurocontrol-2311-fra-points-02nov2023 », « …-17-apr2025 », sometimes « _0 » before the
# extension); the folder (« 2026-11 ») is the month of publication, NOT the cycle: the path is read in the page, by the identifier
PATH = re.compile(r'/sites/default/files/(?:[A-Za-z0-9_-][A-Za-z0-9_.-]*/)+eurocontrol-(?:airac-)?([0-9]{4})-fra-points-[A-Za-z0-9-]+(?:_[0-9]{1,2})?\.xlsx', re.A)
HREF = re.compile(rb'''href\s*=\s*(?:"([^"<>]{1,300})"|'([^'<>]{1,300})')''', re.I)
_LOCK = threading.Lock()      # one take at a time in this process


class Refused(Exception):
    """A response that the take does not accept: `code` is a closed reason, `status` the HTTP code (for `http`)."""

    def __init__(self, code, status=None):
        super().__init__(code)
        self.code, self.status = code, status


_OPENER = []


def opener():
    if not _OPENER:
        _OPENER.append(outbound.opener(outbound.NoRedirect(), what='fra'))
    return _OPENER[0]


def path_of(href):
    """The PATH of an `href` that is allowed (same host, closed shape) or None. A `//` link is another host; a relative link, a query, a fragment, an escape: ignored."""
    try:
        text = href.decode('ascii')
    except UnicodeDecodeError:
        return None
    if text.startswith(ORIGIN + '/'):
        text = text[len(ORIGIN):]
    if not text.startswith('/') or text.startswith('//') or len(text) > MAX_PATH or '..' in text or any(c in text for c in '%&\\?#'):
        return None
    return text if PATH.fullmatch(text) else None


def link_of(page, ident):
    """The path of the workbook of the identifier `ident` (« 2613 ») in the bytes of the page: exactly ONE distinct path, else None."""
    found = set()
    for n, m in enumerate(HREF.finditer(page)):
        if n >= MAX_HREFS:
            break
        path = path_of(m.group(1) or m.group(2))
        if path is not None and PATH.fullmatch(path).group(1) == ident:
            found.add(path)
    return found.pop() if len(found) == 1 else None


def _read(r, cap, wall):
    """The body, read by blocks and stopped at the ceiling or the wall time."""
    declared = r.headers.get('Content-Length') or ''
    if declared.isascii() and declared.isdigit() and len(declared) <= 13 and int(declared) > cap:
        raise Refused('too-large')
    parts, n, start = [], 0, time.monotonic()
    read = getattr(r, 'read1', None) or r.read
    while True:
        part = read(65536)
        if not part:
            return b''.join(parts)
        n += len(part)
        if n > cap:
            raise Refused('too-large')
        parts.append(part)
        if time.monotonic() - start > wall:
            raise Refused('too-slow')


def _get(url, cap, wall, types, op):
    """ONE request: the body, or a Refused with its closed reason. Nothing is asked of an address that is not of the table of the host."""
    if not net_hosts.allowed(net_hosts.FRA_HOST, url):
        raise Refused('format')
    with op.open(outbound.Request(url), timeout=TIMEOUT) as r:
        status = getattr(r, 'status', None) or 200
        if status != 200:
            raise Refused('http', status)
        if r.geturl() != url:
            raise Refused('format')
        enc = (r.headers.get('Content-Encoding') or '').strip().lower()
        if enc and enc != 'identity':
            raise Refused('format')
        if r.headers.get_content_type() not in types:
            raise Refused('format')
        return _read(r, cap, wall)


def _fresh():
    return {'page': 0, 'file': 0, 'path': '', 'out': '', 'status': None, 'at': 0}


def _rec_ok(c, r):
    return (isinstance(c, str) and ISO.fullmatch(c) and isinstance(r, dict) and set(r) == set(_fresh()) and all(type(r[k]) is int and 0 <= r[k] <= 99 for k in ('page', 'file')) and type(r['at']) is int and 0 <= r['at'] < 10 ** 11
            and isinstance(r['path'], str) and (r['path'] == '' or (path_of(r['path'].encode('ascii', 'replace')) == r['path'])) and r['out'] in ('',) + OUTS
            and (r['status'] is None or (type(r['status']) is int and 100 <= r['status'] <= 599)))


def _load(data):
    """The memory: {cycle: record}; {} when there is no file; None when it is there and cannot be used (a link, too big, another shape)."""
    path = os.path.join(data, *FOLDER, MEMORY)
    if os.path.islink(path):
        return None
    got, why = safe_json.read(path, MAX_MEMORY)
    if why == 'missing':
        return {}
    cycles = got.get('cycles') if why == '' and isinstance(got, dict) and got.get('v') == 1 and set(got) == {'v', 'cycles'} else None
    if not isinstance(cycles, dict) or len(cycles) > 4 * KEEP or not all(_rec_ok(c, r) for c, r in cycles.items()):
        return None
    return cycles


def _save(data, cycles):
    """Atomic write of the memory; False when it cannot be written (a link, a folder, no room)."""
    folder = os.path.join(data, *FOLDER)
    path = os.path.join(folder, MEMORY)
    tmp = path + '.part'
    try:
        os.makedirs(folder, exist_ok=True)
        for p in (path, tmp):
            if os.path.islink(p):
                return False
        keep = {c: cycles[c] for c in sorted(cycles)[-KEEP:]}
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump({'v': 1, 'cycles': keep}, f, separators=(',', ':'))
        os.replace(tmp, path)
        return True
    except OSError:
        return False


def _unstage(path):
    try:
        if os.path.lexists(path):
            os.remove(path)
    except OSError:
        pass
    return not os.path.lexists(path)


def _answer(out, status=None, requests=0, counted=False):
    """The closed answer. `counted` (said for `failed` / `refused` only): True = the automatic budget of the cycle is spent, no automatic try before the next cycle; False = nothing is retained (nothing left the machine, or the memory could not be written), an automatic try is allowed."""
    if out == 'ok':
        return {'state': 'read', 'reason': None, 'status': None, 'requests': requests}
    if out == 'http':
        return {'state': 'refused', 'reason': 'http', 'status': status, 'requests': requests, 'counted': counted is True}
    return {'state': 'failed', 'reason': out if out in OUTS else 'format', 'status': None, 'requests': requests, 'counted': counted is True}


def _code(e):
    """The closed reason of a failed request (the text of the exception never goes out)."""
    if isinstance(e, Refused):
        return e.code, e.status
    if isinstance(e, urllib.error.HTTPError):
        return ('network', None) if e.code == 408 or 500 <= e.code <= 599 else ('http', e.code)
    return 'network', None


class _End(Exception):
    """The take ends here with the code kept in `out`."""


def take(data, cycle, ident, auto, op=None, read=None, now=None):
    """One cycle of the FRA points. `cycle`: AAAA-MM-JJ (the start of the AIRAC cycle), `ident`: its identifier (« 2613 »), `auto`: without a gesture. `op`, `read`, `now`: the opener, the reader of
    the workbook and the clock, for the cases. Never raises: an unforeseen failure is the code `child`."""
    try:
        return _take(data, cycle, ident, auto, op, read, now)
    except Exception:  # noqa: BLE001  (the answer is a closed code, never the text of an exception)
        return _answer('child')


def _take(data, cycle, ident, auto, op, read, now):
    now = int(time.time() if now is None else now)
    op = op or opener()
    asked, out, status, uncounted, stage_of = 0, 'network', None, False, 'page'
    with _LOCK:
        cycles = _load(data)
        if cycles is None:
            if auto:
                return _answer('write')      # a memory that cannot be trusted: nothing is asked without a gesture (the opposite of the RAD)
            cycles = {}
        rec = cycles.setdefault(cycle, _fresh())
        if auto and rec['page'] >= 1 and (not rec['path'] or rec['file'] >= 1):
            return _answer(rec['out'] or 'network', rec['status'], counted=True)      # the budget of the cycle is spent: what happened is said again, nothing is asked
        stage = os.path.join(data, *FOLDER, STAGE)
        if not _unstage(stage):
            return _answer('write')
        try:
            path = rec['path'] if auto and rec['path'] else ''
            if not path:
                rec['page'] += 1
                rec['out'], rec['at'] = '', now
                if not _save(data, cycles) and auto:      # the attempt is written BEFORE the request (condition 2)
                    rec['page'] -= 1
                    out = 'write'
                    raise _End
                asked, stage_of = 1, 'page'
                try:
                    link = link_of(_get(PAGE, PAGE_CAP, WALL_PAGE, ('text/html',), op), ident)
                except (Refused, *outbound.NET_ERRORS) as e:
                    uncounted = outbound.not_resolved(e)
                    out, status = _code(e)
                    raise _End from None
                if link is None:
                    out = 'no-book'
                    raise _End
                rec['path'] = path = link
            rec['file'] += 1
            if not _save(data, cycles) and auto:
                rec['file'] -= 1
                out = 'write'
                raise _End
            asked, stage_of = asked + 1, 'file'
            try:
                body = _get(ORIGIN + path, BOOK_CAP, WALL_BOOK, XLSX_TYPES, op)
            except (Refused, *outbound.NET_ERRORS) as e:
                uncounted = outbound.not_resolved(e)
                out, status = _code(e)
                raise _End from None
            if not body.startswith(b'PK\x03\x04'):
                out = 'format'
                raise _End
            out = _book(data, cycle, body, stage, read)
        except _End:
            pass
        finally:
            _unstage(stage)
            if uncounted:      # nothing left the machine (the name is not resolved): the attempt is not counted
                rec[stage_of] -= 1
                asked -= 1
            rec.update(out='' if uncounted else out, status=status if out == 'http' else None, at=now)
            _save(data, cycles)
        return _answer(out, status, asked, counted=rec['page'] >= 1 and (not rec['path'] or rec['file'] >= 1))      # the budget is spent when the page was asked and the workbook too (or no workbook is named): read from the memory, after the correction of an uncounted name


def _book(data, cycle, body, stage, read):
    """The workbook staged, read by the bounded child, checked and written as the book of the cycle: the closed code of the outcome."""
    from route_engine import import_books, xlsx
    try:
        fd = os.open(stage, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOFOLLOW', 0), 0o600)
        with os.fdopen(fd, 'wb') as f:
            f.write(body)
    except OSError:
        return 'write'
    try:
        kind, entry = (read or import_books.read_book_bounded)(stage)
    except xlsx.XlsxError as e:
        return 'too-large' if e.code == 'too-large' else 'format' if e.code in ('refused', 'encoding', 'invalid') else 'child'
    except Exception:  # noqa: BLE001  (the reader is the code of another: its failure is a code)
        return 'child'
    if kind != 'fra' or not isinstance(entry, dict):
        return 'shape'
    if entry.get('start') != cycle:
        return 'cycle'
    try:
        import_books.write(os.path.join(data, *FOLDER, f'fra_{cycle}.json.gz'), [entry])
    except OSError:
        return 'write'
    return 'ok'
