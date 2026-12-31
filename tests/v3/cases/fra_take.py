"""Area K - the FRA points of EUROCONTROL taken by the application at the need of a flight (31 Dec 2026; the design accepted by Sécurisation under six conditions).

Nothing real is ever asked: every case hands `tools/fra_archive.py` a stand-in opener (a script per address) and records what would have been sent. Invented bytes only: no workbook of EUROCONTROL, no
copy of its page, no file of the workstation.

Rules covered
  * K3291 the PATH of the workbook is read in the page (the folder is the month of publication, not the cycle) by the IDENTIFIER of the cycle, the three forms of the name seen over the years, and nothing else:
    another host, `//`, http, an escape, `..`, `&`, a backslash, a query, a fragment, non-ASCII, more than 300 signs, two different paths for one identifier, the year in place of the identifier: no path.
  * K3292 a take: ONE page then ONE workbook (exact addresses, no header of ours), the attempt written in the memory BEFORE each request, the workbook staged then removed, the book written under its name.
  * K3293 the strict budget of the automatic take: the answer of the site is never asked again, a failure either, the gesture is free, a name not resolved is not counted, a take cut after the page asks the workbook alone.
  * K3294 what the site can answer: a redirection (never followed), another type, an encoding, a page or a workbook too large or too slow, not a workbook, a page without the link, a failure of the site.
  * K3295 the memory is trusted or nothing automatic is asked: garbage, too big, a folder in its place; the gesture goes on.
  * K3296 the reading: the bounded reader only, the kind `fra`, the start = the cycle; the stage is exclusive, never through what was there, removed in every case and at the next pass.
  * K3297 the host: a closed table of its own, one host, https only; the opener follows NO redirection.
"""
import email.message
import json
import socket
import sys
import tempfile
import urllib.error
from pathlib import Path

from lib import ROOT, case

CYCLE, IDENT = '2026-12-24', '2613'
ORIGIN = 'https://www.eurocontrol.int'
PAGE = ORIGIN + '/publication/free-route-airspace-fra-points-list-ecac-area'
PATH = '/sites/default/files/2026-11/eurocontrol-airac-2613-fra-points-24-dec-2026.xlsx'
BOOK = ORIGIN + PATH
XLSX = b'PK\x03\x04 invented workbook'
HTML = 'text/html; charset=UTF-8'
SHEET = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'


def _mod():
    t = str(ROOT / 'tools')
    if t not in sys.path:
        sys.path.insert(0, t)
    import fra_archive
    return fra_archive


def page(*hrefs):
    return ('<html><body><a href="/node/1">x</a>' + ''.join(f'<a class="f" href="{h}">file</a>' for h in hrefs) + '</body></html>').encode()


class Opener:
    """The stand-in opener: `script[url]` is a list of outcomes, the first is used then dropped (an address with no script answers 404); `seen` records every request; `on_request(url)` is called
    BEFORE the answer (the cases read the memory there)."""

    class Resp:
        def __init__(self, url, body, ctype, headers=None, final=None, length=None):
            self.url, self.body, self.final, self.at, self.status = url, body, final or url, 0, 200
            self.headers = email.message.Message()
            self.headers['Content-Type'] = ctype
            for k, v in (headers or {}).items():
                self.headers[k] = v
            if length is not None:
                self.headers['Content-Length'] = str(length)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def geturl(self):
            return self.final

        def read(self, n=-1):
            part = self.body[self.at:self.at + (n if n and n > 0 else len(self.body))]
            self.at += len(part)
            return part

    def __init__(self):
        self.script, self.seen, self.on_request = {}, [], None

    def open(self, req, timeout=None, **kw):
        url = req.full_url
        self.seen.append((url, req.header_items()))
        if self.on_request:
            self.on_request(url)
        out = self.script[url].pop(0) if self.script.get(url) else ('http', 404)
        kind = out[0]
        if kind == 'http':
            raise urllib.error.HTTPError(url, out[1], 'stand-in', None, None)
        if kind == 'net':
            raise urllib.error.URLError(OSError('stand-in: no route'))
        if kind == 'gai':
            raise urllib.error.URLError(socket.gaierror('stand-in: name not resolved'))
        if kind == 'ok':
            body, ctype = out[1], out[2]
            return Opener.Resp(url, body, ctype, out[3] if len(out) > 3 else None, final=out[4] if len(out) > 4 else None, length=out[5] if len(out) > 5 else None)
        raise AssertionError(kind)

    def urls(self):
        return [u for u, _ in self.seen]


def reading(start=CYCLE, kind='fra', seen=None):
    """A stand-in for the bounded reader: records the state of the stage when it is read."""
    def read(path):
        if seen is not None:
            seen.append((Path(path).name, Path(path).read_bytes()))
        return kind, {'file': 'invented.xlsx', 'title': 'invented', 'start': start, 'sha256': '0' * 64, 'rows': []}
    return read


def folder(data):
    return Path(data) / 'local' / 'rad'


def memory(data):
    p = folder(data) / '.take-fra.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.is_file() else None


def script(op, pg=None, book=None):
    op.script[PAGE] = [('ok', pg if pg is not None else page(PATH), HTML)] if pg != 'skip' else []
    op.script[BOOK] = [('ok', book if book is not None else XLSX, SHEET)] if book != 'skip' else []


@case('K3291', 'FRA take, the path of the workbook is READ in the page by the identifier of the cycle and only the closed shape is kept (the three forms of the name seen over the years: « eurocontrol-airac-2613-fra-points-24-dec-2026 », '
      '« eurocontrol-2311-fra-points-02nov2023 », « …-17-apr2025 », « _0 » before the extension); another host, `//`, http, an escape, `..`, `&`, a backslash, a query, a fragment, non-ASCII, 300+ signs, two paths for one identifier, '
      'the year for the identifier: nothing',
      'K', tags=('launcher', 'fra-take'), static=True,
      rule='Sécurisation (31 Dec 2026, conditions 3 and 4): « chemin en ASCII, 300 signes au plus ; ni %, &, \\, « .. » ; un href en « // » est un autre hôte » ; the relay: « le dossier (2026-11) est le mois de publication, pas le cycle »')
def k3291(c):
    F = _mod()
    ok = [
        ('/sites/default/files/2026-11/eurocontrol-airac-2613-fra-points-24-dec-2026.xlsx', '2613'),
        ('/sites/default/files/2023-10/eurocontrol-2311-fra-points-02nov2023.xlsx', '2311'),
        ('/sites/default/files/2025-04/eurocontrol-airac-2504-fra-points-17-apr2025.xlsx', '2504'),
        ('/sites/default/files/2026-11/eurocontrol-airac-2613-fra-points-24-dec-2026_0.xlsx', '2613'),
        (ORIGIN + '/sites/default/files/2026-11/a_b/eurocontrol-airac-2613-fra-points-24-dec-2026.xlsx', '2613'),      # the same host written out, one more folder
    ]
    got = [(F.link_of(page(h), ident) is not None) for h, ident in ok]
    c.eq(got, [True] * 5, 'the three forms of the name, « _0 » and the absolute address of the same host: the path is found by the identifier', what='forms')
    c.eq(F.link_of(page(ok[0][0]), '2611'), None, 'the identifier decides: another cycle in the page is not this one', what='ident')
    c.eq(F.link_of(page(ok[0][0], ok[0][0]), '2613'), ok[0][0], 'the same link twice is ONE path', what='twice')
    two = '/sites/default/files/2026-12/eurocontrol-airac-2613-fra-points-24-dec-2026-v2.xlsx'
    c.eq(F.link_of(page(ok[0][0], two), '2613'), None, 'two different paths for one identifier: no path (no-book), nothing guessed', what='two')
    good = 'eurocontrol-airac-2613-fra-points-24-dec-2026.xlsx'
    bad = [
        'https://evil.example/sites/default/files/2026-11/' + good,
        '//www.eurocontrol.int/sites/default/files/2026-11/' + good,      # a protocol-relative link is ANOTHER host
        'http://www.eurocontrol.int/sites/default/files/2026-11/' + good,
        'https://www.eurocontrol.int.evil.example/sites/default/files/2026-11/' + good,
        'https://user@www.eurocontrol.int/sites/default/files/2026-11/' + good,
        '/sites/default/files/2026-11/%2e%2e/' + good,
        '/sites/default/files/2026-11/../' + good,
        '/sites/default/files/2026-11/a..b/' + good,
        '/sites/default/files/2026-11/a&b/' + good,
        '/sites/default/files/2026-11/a\\b/' + good,
        '/sites/default/files/2026-11/' + good + '?t=1',
        '/sites/default/files/2026-11/' + good + '#top',
        '/sites/default/files/2026-11/é/' + good,
        '/sites/default/files/' + 'a' * 300 + '/' + good,
        'sites/default/files/2026-11/' + good,
        '/sites/default/files/.hidden/' + good,
        '/other/2026-11/' + good,
        '/sites/default/files/2026-11/eurocontrol-airac-2026-fra-points-24-dec-2026.xlsx',      # the year (2026) is not the identifier of the cycle (2613)
        '/sites/default/files/2026-11/eurocontrol-airac-2613-rad-points-24-dec-2026.xlsx',
        '/sites/default/files/2026-11/' + good + 'x',
    ]
    c.eq([h for h in bad if F.link_of(page(h), '2613') is not None], [], 'none of the forbidden shapes gives a path', what='bad')
    c.eq(F.link_of(('<a href="' + '/x' * 10 + '">' * 1).encode() * 6000 + page(ok[0][0]), '2613'), None, 'the scan stops after 5000 attributes (a page that is a wall of links is not read to its end)', what='bounded')
    c.eq(F.link_of(page(ok[0][0]).replace(b'href="', b"href='").replace(b'">file', b"'>file"), '2613'), ok[0][0], 'an attribute in single quotes is read like one in double quotes', what='quotes')


@case('K3292', 'FRA take, one take of a cycle: ONE page then ONE workbook (the exact addresses, no header of ours: the opener of the launcher adds its own), the attempt is in the memory BEFORE each request, the workbook is staged then '
      'removed, the book is written under its own name and nothing else is left in the folder but the memory',
      'K', tags=('launcher', 'fra-take'), static=True,
      rule='Sécurisation (31 Dec 2026, condition 2): « la tentative est écrite dans la mémoire AVANT chaque requête » ; the design: « UNE page et UN classeur par cycle ; les octets du classeur ne sont pas gardés »')
def k3292(c):
    F = _mod()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
        op, seen, at = Opener(), [], []
        script(op)
        op.on_request = lambda url: at.append((url, (memory(data) or {}).get('cycles', {}).get(CYCLE, {}).get('page'), (memory(data) or {}).get('cycles', {}).get(CYCLE, {}).get('file')))
        got = F.take(data, CYCLE, IDENT, True, op=op, read=reading(seen=seen), now=1000)
        c.eq((got['state'], got['reason'], got['requests']), ('read', None, 2), 'the answer: read, two requests', what='answer')
        c.eq(op.urls(), [PAGE, BOOK], 'the page, then the workbook named by the page, at the exact addresses', what='urls')
        c.eq([h for _, h in op.seen], [[], []], 'no header, no cookie, no credential of ours on either request', what='headers')
        c.eq(at, [(PAGE, 1, 0), (BOOK, 1, 1)], 'the memory already counts the attempt when each request leaves', what='before')
        c.eq(seen, [('.fra-take.xlsx', XLSX)], 'the bounded reader read the staged workbook under its fixed temporary name', what='stage')
        c.eq(sorted(p.name for p in folder(data).iterdir()), ['.take-fra.json', 'fra_2026-12-24.json.gz'], 'the folder holds the book and the memory: the staged workbook is gone', what='folder')
        mem = memory(data)['cycles'][CYCLE]
        c.eq((mem['page'], mem['file'], mem['path'], mem['out'], mem['at']), (1, 1, PATH, 'ok', 1000), 'the memory says what was done', what='memory')
        import gzip
        book = json.loads(gzip.open(folder(data) / 'fra_2026-12-24.json.gz', 'rt', encoding='utf-8').read())
        c.eq([b['start'] for b in book], [CYCLE], 'the book written is the entry of the cycle', what='book')
        before = len(op.seen)
        again = F.take(data, CYCLE, IDENT, True, op=op, read=reading(), now=1100)
        c.eq((len(op.seen) - before, again['state']), (0, 'read'), 'a second automatic call asks nothing', what='twice')


@case('K3293', 'FRA take, the strict budget of the automatic take: the answer of the site is never asked again (403 on the page, 403 on the workbook), a failure either (the cycle is spent), a name that is not resolved is NOT counted, '
      'a take cut after the page asks the workbook alone, and the gesture of the pilot is free of the budget',
      'K', tags=('launcher', 'fra-take'), static=True,
      rule='Sécurisation (31 Dec 2026): « STRICT : deux requêtes automatiques par cycle. Seule exception : nom non résolu (socket.gaierror), rien n\'est parti, donc non compté. Le geste du pilote reste libre. » ; the relay: « un refus du site jamais rejoué »')
def k3293(c):
    F = _mod()
    rows = []
    for what, setup in (('403 on the page', lambda op: op.script.update({PAGE: [('http', 403)]})),
                        ('403 on the workbook', lambda op: (script(op), op.script.update({BOOK: [('http', 403)]}))),
                        ('failure on the page', lambda op: op.script.update({PAGE: [('net',)]})),
                        ('failure on the workbook', lambda op: (script(op), op.script.update({BOOK: [('net',)]})))):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
            op = Opener()
            setup(op)
            first = F.take(data, CYCLE, IDENT, True, op=op, read=reading(), now=1)
            n = len(op.seen)
            script(op)      # the site would now answer: nothing is asked
            second = F.take(data, CYCLE, IDENT, True, op=op, read=reading(), now=2000)
            rows.append((what, first['state'], first['reason'], second['state'], second['reason'], len(op.seen) - n, first['counted'], second['counted']))
    want = [('403 on the page', 'refused', 'http', 'refused', 'http', 0, True, True), ('403 on the workbook', 'refused', 'http', 'refused', 'http', 0, True, True),
            ('failure on the page', 'failed', 'network', 'failed', 'network', 0, True, True), ('failure on the workbook', 'failed', 'network', 'failed', 'network', 0, True, True)]
    c.eq(rows, want, 'the first call asks once and says why; the second call (a long time after) asks NOTHING and says the same', what='spent')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
        op = Opener()
        op.script[PAGE] = [('gai',), ('ok', page(PATH), HTML)]
        op.script[BOOK] = [('ok', XLSX, SHEET)]
        first = F.take(data, CYCLE, IDENT, True, op=op, read=reading(), now=1)
        c.eq((first['state'], first['reason'], first['requests'], memory(data)['cycles'][CYCLE]['page']), ('failed', 'network', 0, 0), 'a name not resolved: nothing left the machine, the attempt is not counted', what='gai')
        c.eq(first['counted'], False, '`counted` says so: false, an automatic try is allowed', what='gai counted')
        second = F.take(data, CYCLE, IDENT, True, op=op, read=reading(), now=2)
        c.eq((second['state'], second['requests']), ('read', 2), 'and the next call still has its whole budget', what='gai again')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
        op = Opener()
        script(op)
        folder(data).mkdir(parents=True)
        (folder(data) / '.take-fra.json').write_text(json.dumps({'v': 1, 'cycles': {CYCLE: {'page': 1, 'file': 0, 'path': PATH, 'out': '', 'status': None, 'at': 5}}}), encoding='utf-8')
        got = F.take(data, CYCLE, IDENT, True, op=op, read=reading(), now=9)
        c.eq((op.urls(), got['state']), ([BOOK], 'read'), 'a take cut after the page (the path is remembered): the workbook alone is asked, the page is not asked a second time', what='cut')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
        op = Opener()
        op.script[PAGE] = [('http', 403), ('ok', page(PATH), HTML)]
        op.script[BOOK] = [('ok', XLSX, SHEET)]
        F.take(data, CYCLE, IDENT, True, op=op, read=reading(), now=1)
        got = F.take(data, CYCLE, IDENT, False, op=op, read=reading(), now=2)
        c.eq((got['state'], op.urls()), ('read', [PAGE, PAGE, BOOK]), 'the gesture of the pilot asks again whatever the memory says', what='gesture')


@case('K3294', 'FRA take, what the site can answer, in closed codes: a redirection is NEVER followed (refused, status 302, one request), another type or an encoding is `format`, a page or a workbook over its ceiling is `too-large`, '
      'a body that is too slow is `too-slow`, not a workbook is `format`, a page without the link is `no-book`, 408 and 5xx are `network`',
      'K', tags=('launcher', 'fra-take'), static=True,
      rule='Sécurisation (31 Dec 2026, conditions 1 and 4): « redirections refusées PAR L\'OUVREUR » ; « page et classeur sans Content-Encoding » ; the design: type fermé, taille bornée, délai borné')
def k3294(c):
    F = _mod()

    def run(setup, **over):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
            op = Opener()
            setup(op)
            saved = {k: getattr(F, k) for k in over}
            for k, v in over.items():
                setattr(F, k, v)
            try:
                got = F.take(data, CYCLE, IDENT, True, op=op, read=reading(), now=1)
            finally:
                for k, v in saved.items():
                    setattr(F, k, v)
            return got['state'], got['reason'], got['status'], len(op.seen)
    def book(**kw):
        return lambda op: (op.script.update({PAGE: [('ok', page(PATH), HTML)]}), op.script.update({BOOK: [kw['out']]}))
    rows = {
        'redirect on the page': run(lambda op: op.script.update({PAGE: [('http', 302)]})),
        'redirect on the workbook': run(book(out=('http', 301))),
        'page of another type': run(lambda op: op.script.update({PAGE: [('ok', page(PATH), 'application/json')]})),
        'page with an encoding': run(lambda op: op.script.update({PAGE: [('ok', page(PATH), HTML, {'Content-Encoding': 'gzip'})]})),
        'workbook with an encoding': run(book(out=('ok', XLSX, SHEET, {'Content-Encoding': 'br'}))),
        'workbook of another type': run(book(out=('ok', XLSX, 'text/html'))),
        'address received is not the address asked': run(book(out=('ok', XLSX, SHEET, None, ORIGIN + '/elsewhere.xlsx'))),
        'page too large': run(lambda op: op.script.update({PAGE: [('ok', page(PATH), HTML)]}), PAGE_CAP=10),
        'workbook too large (declared)': run(book(out=('ok', XLSX, SHEET, None, None, 10 ** 9))),
        'workbook too large (streamed)': run(book(out=('ok', XLSX, SHEET)), BOOK_CAP=5),
        'page too slow': run(lambda op: op.script.update({PAGE: [('ok', page(PATH), HTML)]}), WALL_PAGE=-1),
        'not a workbook': run(book(out=('ok', b'<html>protection page</html>', SHEET))),
        'page without the link': run(lambda op: op.script.update({PAGE: [('ok', page('/sites/default/files/2026-11/eurocontrol-airac-2611-fra-points-29-oct-2026.xlsx'), HTML)]})),
        '408 on the page': run(lambda op: op.script.update({PAGE: [('http', 408)]})),
        '503 on the workbook': run(book(out=('http', 503))),
    }
    want = {
        'redirect on the page': ('refused', 'http', 302, 1), 'redirect on the workbook': ('refused', 'http', 301, 2),
        'page of another type': ('failed', 'format', None, 1), 'page with an encoding': ('failed', 'format', None, 1),
        'workbook with an encoding': ('failed', 'format', None, 2), 'workbook of another type': ('failed', 'format', None, 2),
        'address received is not the address asked': ('failed', 'format', None, 2),
        'page too large': ('failed', 'too-large', None, 1), 'workbook too large (declared)': ('failed', 'too-large', None, 2), 'workbook too large (streamed)': ('failed', 'too-large', None, 2),
        'page too slow': ('failed', 'too-slow', None, 1), 'not a workbook': ('failed', 'format', None, 2), 'page without the link': ('failed', 'no-book', None, 1),
        '408 on the page': ('failed', 'network', None, 1), '503 on the workbook': ('failed', 'network', None, 2),
    }
    c.eq({k: v for k, v in rows.items() if v != want[k]}, {}, 'every answer of the site is a closed code, with the number of requests that left', what='answers')


@case('K3295', 'FRA take, the memory is trusted or nothing automatic is asked: garbage, too big or a folder where the file belongs give `write` with ZERO request; the gesture of the pilot goes on',
      'K', tags=('launcher', 'fra-take'), static=True,
      rule='Sécurisation (31 Dec 2026, condition 2): « mémoire illisible ou non écrivable : aucune demande automatique (l\'inverse du RAD) »')
def k3295(c):
    F = _mod()
    rows = {}
    for what in ('garbage', 'too big', 'wrong shape', 'a folder', 'a cycle that is not a date'):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
            folder(data).mkdir(parents=True)
            mem = folder(data) / '.take-fra.json'
            if what == 'garbage':
                mem.write_text('{not json', encoding='utf-8')
            elif what == 'too big':
                mem.write_bytes(b'{"v":1,"cycles":{}}' + b' ' * 70000)
            elif what == 'wrong shape':
                mem.write_text(json.dumps({'v': 1, 'cycles': {CYCLE: {'page': 'x'}}}), encoding='utf-8')
            elif what == 'a folder':
                mem.mkdir()
            else:
                mem.write_text(json.dumps({'v': 1, 'cycles': {'../x': {'page': 0, 'file': 0, 'path': '', 'out': '', 'status': None, 'at': 0}}}), encoding='utf-8')
            op = Opener()
            script(op)
            auto = F.take(data, CYCLE, IDENT, True, op=op, read=reading(), now=1)
            n = len(op.seen)
            rows[what] = (auto['state'], auto['reason'], n)
    c.eq(rows, {k: ('failed', 'write', 0) for k in ('garbage', 'too big', 'wrong shape', 'a folder', 'a cycle that is not a date')}, 'the memory cannot be trusted: failed / write, nothing left the machine', what='auto')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
        folder(data).mkdir(parents=True)
        (folder(data) / '.take-fra.json').write_text('{not json', encoding='utf-8')
        op = Opener()
        script(op)
        got = F.take(data, CYCLE, IDENT, False, op=op, read=reading(), now=1)
        c.eq((got['state'], len(op.seen)), ('read', 2), 'the gesture of the pilot goes on with a fresh memory', what='gesture')


@case('K3296', 'FRA take, the reading: the bounded reader only, the kind must be `fra` and the start the wanted cycle (else nothing is written), a refusal of the reader is a closed code, the stage is exclusive, never through what was '
      'there, removed in every case and at the next pass',
      'K', tags=('launcher', 'fra-take'), static=True,
      rule='Sécurisation (31 Dec 2026, condition 5): « lecture par read_book_bounded seul, genre `fra` exigé ; fichier temporaire créé en exclusif, jamais à travers un lien, retiré dans tous les cas et au passage suivant » ; the relay: « le contenu lu doit dire le même début de validité que le cycle demandé »')
def k3296(c):
    F = _mod()
    import_books = None
    sys.path.insert(0, str(ROOT / 'tools'))
    from route_engine import xlsx
    rows = {}
    cases = {'a RAD workbook': reading(kind='rad'), 'another start': reading(start='2026-11-26'),
             'too large': lambda p: (_ for _ in ()).throw(xlsx.XlsxError('too-large')), 'a refused one': lambda p: (_ for _ in ()).throw(xlsx.XlsxError('refused')),
             'unreadable': lambda p: (_ for _ in ()).throw(xlsx.XlsxError('unreadable')), 'the reader raises': lambda p: (_ for _ in ()).throw(RuntimeError('C:\\Users\\x\\secret'))}
    for what, rd in cases.items():
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
            op = Opener()
            script(op)
            got = F.take(data, CYCLE, IDENT, True, op=op, read=rd, now=1)
            rows[what] = (got['state'], got['reason'], sorted(p.name for p in folder(data).iterdir()))
    left = ['.take-fra.json']
    c.eq(rows, {'a RAD workbook': ('failed', 'shape', left), 'another start': ('failed', 'cycle', left), 'too large': ('failed', 'too-large', left), 'a refused one': ('failed', 'format', left),
                'unreadable': ('failed', 'child', left), 'the reader raises': ('failed', 'child', left)}, 'every refusal is a closed code, no book is written and the stage is gone', what='refusals')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
        folder(data).mkdir(parents=True)
        (folder(data) / '.fra-take.xlsx').write_bytes(b'left by a take that was cut')
        op, seen = Opener(), []
        script(op)
        got = F.take(data, CYCLE, IDENT, True, op=op, read=reading(seen=seen), now=1)
        c.eq((got['state'], seen), ('read', [('.fra-take.xlsx', XLSX)]), 'a stage left by a cut take is removed at the next pass and the new workbook is what is read', what='left')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
        folder(data).mkdir(parents=True)
        (folder(data) / '.fra-take.xlsx').mkdir()      # something that is not a file where the stage goes (a folder): it cannot be removed as a file
        (folder(data) / '.fra-take.xlsx' / 'x').write_bytes(b'x')
        op = Opener()
        script(op)
        got = F.take(data, CYCLE, IDENT, True, op=op, read=reading(), now=1)
        c.eq((got['state'], got['reason'], len(op.seen)), ('failed', 'write', 0), 'a stage that cannot be removed: nothing is asked', what='blocked')


@case('K3297', 'FRA take, the host: a closed table of its own (`net_hosts.FRA_HOST`: www.eurocontrol.int, one host, https only, listed in USAGE, not in BASE_FETCH, not the host of the RAD), and the opener follows NO redirection '
      '(the only redirect handler of the opener of the take is the one that refuses)',
      'K', tags=('launcher', 'fra-take', 'hosts'), static=True,
      rule='Sécurisation (31 Dec 2026, conditions 1 and 3): « adresse finale passée par net_hosts.allowed(FRA_HOST) » ; « redirections refusées PAR L\'OUVREUR (aucune suivie) : celui du lanceur suit celles du même hôte »')
def k3297(c):
    import urllib.request
    F = _mod()
    import net_hosts as N
    c.eq((list(N.FRA_HOST), N.USAGE.get('www.eurocontrol.int') == N.FRA_HOST['www.eurocontrol.int'], 'www.eurocontrol.int' in N.BASE_FETCH, set(N.FRA_HOST) & set(N.RAD_HOST)),
         (['www.eurocontrol.int'], True, False, set()), 'one host, in USAGE, apart from BASE_FETCH and from the host of the RAD', what='table')
    c.eq([N.allowed(N.FRA_HOST, u) for u in (PAGE, BOOK, 'http://www.eurocontrol.int/x', 'https://www.nm.eurocontrol.int/x', 'https://www.eurocontrol.int:8443/x', 'https://u@www.eurocontrol.int/x', 'https://eurocontrol.int/x')],
         [True, True, False, False, False, False, False], 'the page and the workbook pass; http, another host, a port and credentials do not', what='allowed')
    op = F.opener()
    handlers = [h for h in op.handlers if isinstance(h, urllib.request.HTTPRedirectHandler)]
    c.eq([type(h).__name__ for h in handlers], ['NoRedirect'], 'the opener has ONE redirect handler and it is the one that refuses', what='opener')
    c.eq(handlers[0].redirect_request(None, None, 302, 'Found', {}, ORIGIN + '/x'), None, 'that handler builds no new request', what='refuses')


# ---------------------------------------------------------------------------------------------------------------------- the verb route/rad-take, played through the real Jobs
def _rad_module(fra=False, rad=False):
    """tools/regen/rad.py loaded by its file, as `regen_jobs.load_verbs` does; `fra` and `rad` switch the constants `FRA_TAKE` and `AUTO_TAKE` of THIS copy (None: as shipped)."""
    import importlib.util
    _mod()
    spec = importlib.util.spec_from_file_location('regen_rad_fra_case', ROOT / 'tools' / 'regen' / 'rad.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if fra is not None:
        mod.FRA_TAKE = fra
    if rad is not None:
        mod.AUTO_TAKE = rad
    return mod


def _cycle_now():
    import aero_cycles
    import importlib
    cur = aero_cycles.airac_start()
    return cur, importlib.import_module('regen.base_cycle').airac_id(cur)


def _scene(op, cur, ident):
    path = f'/sites/default/files/2026-11/eurocontrol-airac-{ident}-fra-points-x.xlsx'
    op.script[PAGE] = [('ok', page(path), HTML)]
    op.script[ORIGIN + path] = [('ok', XLSX, SHEET)]
    return path


class _Play:
    """The verb played through the real `Jobs`, with the opener of the take, the bounded reader and the door of the RAD replaced (and put back)."""

    def __init__(self, data, mod, op, cur):
        import aero_fetch
        import regen_jobs as J
        from route_engine import import_books
        self.F, self.AF, self.IB, self.J = _mod(), aero_fetch, import_books, J
        self.data, self.mod, self.op, self.cur, self.rad_asked = data, mod, op, cur, []
        self.jobs = J.Jobs(mod.VERBS, ctx={'data': str(data)}, min_gap={}, auto_resume=False)

    def __enter__(self):
        self.kept = (self.F._OPENER[:], self.AF._open, self.IB.read_book_bounded)
        self.F._OPENER[:] = [self.op]
        self.AF._open = lambda req, timeout, quiet: self.rad_asked.append(req.full_url) or (_ for _ in ()).throw(AssertionError('no request to the RAD is expected here'))
        self.IB.read_book_bounded = reading(start=self.cur)
        return self

    def __exit__(self, *a):
        self.F._OPENER[:], self.AF._open, self.IB.read_book_bounded = self.kept[0], self.kept[1], self.kept[2]

    def __call__(self, auto=True, **flight):
        args = {'dep': 'LFPG', 'arr': 'EDDM', 'fl': 200, 'rules': 'I', 'date': self.cur, **flight}
        r = self.jobs.start('route', 'rad-take', args, author='TST', page_auto=auto)
        if not r.get('job'):
            return r
        j = next(x for x in (self.jobs.cur, self.jobs.side, self.jobs.reads.get(r['job'])) if x is not None and x.id == r['job'])
        j.thread.join(15)
        return j.data['result']


@case('K3298', 'FRA take, the switch and the judgement: `FRA_TAKE` is True in the code as shipped (31 Dec 2026, its own commit; `AUTO_TAKE` of the RAD stays False), the FRA points are taken ALONE, the site of the RAD never contacted, and, switched off in a copy (the verb of before: `off`, no `fra` key), the facts of a flight are '
      'judged BEFORE any network, for the two books: a held book of the cycle for each (the RAD only when it is on) is zero request, a book missing is a take',
      'K', tags=('launcher', 'fra-take'), static=True,
      rule='the relay (31 Dec 2026): « l\'allumage est un commit à part, avec ses mots exacts » ; « Ces mots ne couvrent pas le RAD : AUTO_TAKE reste False »')
def k3298(c):
    cur, ident = _cycle_now()
    shipped = _rad_module(fra=None, rad=None)
    c.eq((shipped.FRA_TAKE, shipped.AUTO_TAKE), (True, False), 'THE STONE: `FRA_TAKE` is True (turned on by its own commit, the words of the user quoted in rad.py) and `AUTO_TAKE` of the RAD stays False: the user\'s words do not cover the RAD', what='stone')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
        flight = {'dep': 'LFPG', 'arr': 'EDDM', 'fl': 200, 'rules': 'I', 'date': cur}
        c.eq((shipped.judge(flight, data, auto=True), shipped.judge(flight, data, auto=False)), (None, None), 'shipped: a flight that needs the FRA points and has none is a take, without or with a gesture (the RAD part of it follows its own switch)', what='shipped')
        c.eq([shipped.judge({**flight, **kw}, data, auto=True)['state'] for kw in ({'rules': 'V'}, {'dep': 'KJFK', 'arr': 'CYYZ'}, {'date': '2031-01-01'})], ['not-needed', 'not-needed', 'out-of-range'],
             'shipped: a VFR flight, a flight out of the area and a date out of the cycles are judged BEFORE any network: no call (the launcher judges no level: `levelBand` of the page is the only cut, decision of 29 Dec 2026)', what='shipped no call')
        rows = {}
        for what, fra, rad, books, auto in (('on, fra held', True, False, ('fra',), True), ('on, nothing held', True, False, (), True), ('on, rad off, rad held only', True, False, ('rad',), True),
                                            ('on, both held (gesture)', True, True, ('rad', 'fra'), False), ('on, gesture, fra held rad not', True, True, ('fra',), False),
                                            ('on, rad on, rad held fra not', True, True, ('rad',), True), ('off, gesture, rad held', False, True, ('rad',), False)):
            mod = _rad_module(fra=fra, rad=rad)
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
                (Path(d) / 'local' / 'rad').mkdir(parents=True)
                for kind in books:
                    (Path(d) / 'local' / 'rad' / f'{kind}_{cur}.json.gz').write_bytes(b'stand-in book')
                said = mod.judge(flight, d, auto=auto)
                rows[what] = None if said is None else said['state']
        c.eq(rows, {'on, fra held': 'held', 'on, nothing held': None, 'on, rad off, rad held only': None, 'on, both held (gesture)': 'held', 'on, gesture, fra held rad not': None,
                    'on, rad on, rad held fra not': None, 'off, gesture, rad held': 'held'}, 'the judgement looks at the book of each switch that is on, and only at those', what='judge')
        for what, kw in (('VFR', {'rules': 'V'}), ('out of the area', {'dep': 'KJFK', 'arr': 'CYYZ'})):
            mod = _rad_module(fra=True, rad=False)
            c.eq(mod.judge({**flight, **kw}, data, auto=True)['state'], 'not-needed', f'{what}: nothing to take, before any network', what=what)
        c.eq(_rad_module(fra=True, rad=False).judge({**flight, 'date': '2031-01-01'}, data, auto=True)['state'], 'out-of-range', 'a date out of the two cycles', what='range')


@case('K3299', 'FRA take, the verb played through the real Jobs with a stand-in opener: without the RAD (its switch is off) a request without gesture takes the FRA points ALONE (two requests, no request to the RAD), answers the closed '
      'shape with the key `fra`, a second request is `held` with no job; a refusal of the site is said and never asked again; the gesture with the RAD held takes the FRA points only',
      'K', tags=('launcher', 'fra-take'), static=True,
      rule='the relay (31 Dec 2026): « la prise du FRA par l\'application » ; Sécurisation: « Appareil relié : mêmes refus que route/rad-take » ; the design: the same verb, the same facts, the same stop class')
def k3299(c):
    cur, ident = _cycle_now()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
        op = Opener()
        path = _scene(op, cur, ident)
        with _Play(data, _rad_module(fra=True, rad=False), op, cur) as play:
            res = play()
            c.eq((res.get('state'), res.get('reason'), res.get('cycle'), res.get('fra')), ('read', None, cur, {'state': 'read', 'reason': None, 'status': None}), 'the answer is the one of the FRA points, with the key `fra`', what='read')
            c.eq((res.get('took'), 'counted' in res, 'counted' in res['fra']), ('fra', False, False), 'the answer names what THIS call asked of the network (`took`: fra) and says nothing of the budget when the take succeeded', what='took')
            c.eq((op.urls(), play.rad_asked, sorted(p.name for p in folder(data).iterdir())), ([PAGE, ORIGIN + path], [], ['.take-fra.json', f'fra_{cur}.json.gz']), 'two requests to the host of the FRA points, none to the RAD, the book is there', what='traffic')
            again = play()
            c.eq((again.get('state'), len(op.seen)), ('held', 2), 'the next request has nothing to take: held, and no job, no request', what='held')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
        op = Opener()
        op.script[PAGE] = [('http', 403)]
        with _Play(data, _rad_module(fra=True, rad=False), op, cur) as play:
            res = play()
            n = len(op.seen)
            again = play()
            c.eq(((res.get('state'), res.get('reason'), res.get('status'), res.get('fra', {}).get('state')), n, (again.get('state'), again.get('reason'), again.get('status')), len(op.seen)),
                 (('refused', 'http', 403, 'refused'), 1, ('refused', 'http', 403), 1), 'a refusal of the site is said (state, reason, status) and the next request asks nothing', what='refused')
            c.eq((res.get('counted'), res['fra'].get('counted'), res.get('took'), again.get('counted')), (True, True, 'fra', True), 'THE BUDGET IS SAID: `counted` true = no automatic try before the next cycle (on the top object and in `fra`), the answer repeated from the memory says it too', what='counted')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
        op = Opener()
        op.script[PAGE] = [('gai',)]
        with _Play(data, _rad_module(fra=True, rad=False), op, cur) as play:
            res = play()
            c.eq((res.get('state'), res.get('reason'), res.get('counted'), res['fra'].get('counted')), ('failed', 'network', False, False), 'a name not resolved (nothing left the machine): `counted` false, an automatic try is allowed', what='not counted')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
        mod = _rad_module(fra=True, rad=False)
        said = [mod.state(None, {}, {'data': data, 'running': (lambda step=step, verb=verb: {'set': 'route', 'verb': verb, 'step': step})}).get('taking') for step, verb in (('fra', 'rad-take'), ('rad', 'rad-take'), ('other', 'rad-take'), ('fra', 'rad-state'))]
        c.eq((said, mod.state(None, {}, {'data': data, 'running': lambda: None}).get('taking', 'absent')), (['fra', 'rad', None, None], None), '`rad-state` NAMES what the running take is on (`taking`: rad | fra, only for route/rad-take and only these two words), None otherwise', what='taking')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
        (Path(data) / 'local' / 'rad').mkdir(parents=True)
        (Path(data) / 'local' / 'rad' / f'rad_{cur}.json.gz').write_bytes(b'stand-in book')
        op = Opener()
        _scene(op, cur, ident)
        with _Play(data, _rad_module(fra=True, rad=True), op, cur) as play:
            res = play(auto=False)
            c.eq((res.get('state'), res.get('fra', {}).get('state'), len(op.seen), play.rad_asked, res.get('took')), ('read', 'read', 2, [], 'fra'), 'the gesture with the RAD held: the RAD is not asked, the FRA points are taken', what='gesture')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
        op = Opener()
        path = _scene(op, cur, ident)
        with _Play(data, _rad_module(fra=None, rad=None), op, cur) as play:
            res = play()
            c.eq((res.get('state'), res.get('fra'), op.urls(), play.rad_asked), ('read', {'state': 'read', 'reason': None, 'status': None}, [PAGE, ORIGIN + path], []),
                 'AS SHIPPED (FRA on, RAD off), a request without a gesture takes the FRA points ALONE and the site of the RAD is never contacted', what='fra alone')
    import launcher_sites
    rows = {r['host']: r for r in launcher_sites.rows()}
    c.eq(((rows['www.eurocontrol.int']['what'], rows['www.eurocontrol.int']['when'], rows['www.eurocontrol.int']['bound']), (rows['www.nm.eurocontrol.int']['what'], rows['www.nm.eurocontrol.int']['when'])),
         (('fra', 'need', 'per-cycle'), ('rad', 'gesture')), 'the list of the sites says it: the FRA points at the need of a flight, at most once per cycle; the RAD still at the pilot\'s request', what='sites')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
        op = Opener()
        _scene(op, cur, ident)
        with _Play(data, _rad_module(fra=False, rad=False), op, cur) as play:
            res = play()
            c.eq((res.get('state'), len(op.seen), 'fra' in res), ('off', 0, False), 'the switch off in a copy: `off`, no request, no key (what the verb did before)', what='off')
