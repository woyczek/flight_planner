"""Area K - the EUROCONTROL RAD taken by the launcher WITHOUT a gesture, at the need of a flight (host decision A-bis of 23 Dec 2026; framing: rad_auto_23-12/cadrage_rad_auto.md).

Nothing real is ever asked: every case replaces the HTTP opener of tools/aero_fetch.py (the pattern of K2417) and records what would have been sent.

Rules covered
  * K2620 one archive per call, and the MEMORY of the cycle (data/local/rad/.take.json): a second call makes zero request; a 403 then a new flight makes zero request and returns the code; a protection page
    with a zip type is `format`, stored nowhere and remembered; a redirection, a wrong type and a size over the cap are remembered too.
  * K2621 the same bytes after a change of cycle make exactly ONE request (the validators of the memory are sent, 304 or the same bytes again) and no more for the whole cycle: no test by file date.
  * K2622 the slot follows the date of the flight (CURRENT for the cycle in force, AIRAC+1 only for the next one, nothing beyond), the holds (404 of the next cycle and 429: 24 h; a network failure: 10 minutes,
    three at most per cycle), and a memory file that is garbage is an empty memory.
  * K2623 the host is in the closed table of the launcher (net_hosts.BASE_SOURCES) and in no other.
"""
import datetime
import email.message
import hashlib
import json
import sys
import tempfile
import urllib.error
from pathlib import Path

from lib import ROOT, case

CYCLE, NEXT_CYCLE = '2026-11-26', '2026-12-24'      # the AIRAC cycle in force on TODAY and the next one
TODAY = '2026-12-01'
IN_CYCLE, IN_NEXT, BEYOND = '2026-12-10', '2026-12-30', '2027-01-30'
ZIP = b'PK\x03\x04 stand-in archive'
ZIP2 = b'PK\x03\x04 stand-in archive, the next edition'
EPOCH = datetime.datetime(2026, 12, 1, 12, 0, tzinfo=datetime.timezone.utc).timestamp()


def _tools():
    t = str(ROOT / 'tools')
    if t not in sys.path:
        sys.path.insert(0, t)
    import aero_fetch
    return aero_fetch


class StandIn:
    """The stand-in for `aero_fetch._open`: a script per address (a list of outcomes, the first is used then dropped; an address with no script answers 404) and the record of every request."""

    def __init__(self, AF):
        self.AF, self.script, self.asked, self.saved = AF, {}, [], None

    class Resp:
        def __init__(self, url, body, ctype, headers=None, final=None, length=None):
            self.url, self.body, self.final, self.at = url, body, final or url, 0
            self.headers = email.message.Message()
            self.headers['Content-Type'] = ctype
            for k, v in (headers or {}).items():
                self.headers[k] = v
            if length is not None:
                self.headers['Content-Length'] = str(length)
            self.status = 200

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

    def __enter__(self):
        self.saved = self.AF._open
        self.AF._open = self
        return self

    def __exit__(self, *a):
        self.AF._open = self.saved

    def __call__(self, req, timeout, quiet):
        url = req.full_url
        self.asked.append((url, dict(req.header_items())))
        out = self.script[url].pop(0) if self.script.get(url) else ('http', 404)
        kind = out[0]
        if kind == 'http':
            raise urllib.error.HTTPError(url, out[1], 'stand-in', None, None)
        if kind == 'net':
            raise OSError('stand-in: no network')
        if kind == 'cond':      # the host honours the validators: 304 when they are sent, else the archive
            if req.get_header('If-none-match') or req.get_header('If-modified-since'):
                raise urllib.error.HTTPError(url, 304, 'stand-in', None, None)
            return self.Resp(url, out[1], out[2], out[3] if len(out) > 3 else None)
        if kind == 'redirect':
            return self.Resp(url, out[1], out[2], final=url + '?elsewhere')
        if kind == 'big':
            return self.Resp(url, b'x', 'application/zip', length=10 ** 9)
        return self.Resp(url, out[1], out[2], out[3] if len(out) > 3 else None)

    def count(self):
        n = len(self.asked)
        self.asked.clear()
        return n

    def urls(self):
        got = [u for u, _ in self.asked]
        self.asked.clear()
        return got


def _brief(r):
    """What a call says, as a tuple: (slot, state, reason, status, requests)."""
    return (r['slot'], r['state'], r['reason'], r['status'], r['requests'])


@case('K2620', 'RAD taken at the need of a flight (host decision A-bis, 23 Dec 2026): ONE archive per call and a memory of the cycle on disk (data/local/rad/.take.json) — a second call makes zero request; a 403 then a new flight makes zero request and returns the code; '
      'a protection page with a zip type is `format`, stored nowhere, and remembered; a redirection, a wrong type and a size over the cap are remembered too; nothing real is asked (the opener is a stand-in), only the honest header of the launcher is sent',
      'K', static=True, tags=('launcher',),
      rule='host decision A-bis (23 Dec 2026): « une adresse qui a répondu n\'est pas redemandée dans le cycle » ; « un refus est dit avec son code, jamais contourné » ; sans compte, sans témoin, avec l\'en-tête honnête du lanceur')
def k2620(c):
    AF = _tools()
    CUR = AF.RAD_URLS[0]
    seen = {}
    with StandIn(AF) as net:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            net.script[CUR] = [('ok', ZIP, 'application/zip', {'Last-Modified': 'Tue, 01 Dec 2026 08:00:00 GMT', 'ETag': '"v1"'})]
            r1 = AF.rad_archive(td, IN_CYCLE, today=TODAY, now=EPOCH)
            r2 = AF.rad_archive(td, IN_CYCLE, today=TODAY, now=EPOCH + 5)
            memo = json.loads((Path(td) / 'local' / 'rad' / '.take.json').read_text(encoding='ascii'))
            seen['good'] = (_brief(r1), _brief(r2), (Path(td) / 'local' / 'rad' / 'current.zip').read_bytes() == ZIP, net.count(),
                            memo['cycles'][CYCLE]['current']['sha256'] == hashlib.sha256(ZIP).hexdigest(), sorted(memo['cycles'][CYCLE]), [f.name for f in (Path(td) / 'local' / 'rad').iterdir() if f.suffix == '.zip'])
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            net.script[CUR] = [('http', 403)]
            r1 = AF.rad_archive(td, IN_CYCLE, today=TODAY, now=EPOCH)
            net.asked.clear()
            r2 = AF.rad_archive(td, '2026-12-12', today=TODAY, now=EPOCH + 3600 * 30)      # a new flight, thirty hours later, the same cycle
            r3 = AF.rad_archive(td, IN_CYCLE, today='2026-12-20', now=EPOCH + 3600 * 24 * 19)      # the same cycle still, nineteen days later
            seen['403'] = (_brief(r1), _brief(r2), _brief(r3), net.count(), (Path(td) / 'local' / 'rad' / 'current.zip').exists())
        for what, out, reason in (('page', ('ok', b'<html>checking your browser</html>', 'application/zip'), 'format'), ('type', ('ok', ZIP, 'text/html'), 'format'),
                                  ('redirect', ('redirect', ZIP, 'application/zip'), 'format'), ('big', ('big',), 'too-large'), ('404', ('http', 404), 'http'), ('500', ('http', 503), 'http')):
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                net.script[CUR] = [out, ('ok', ZIP, 'application/zip')]
                r1 = AF.rad_archive(td, IN_CYCLE, today=TODAY, now=EPOCH)
                r2 = AF.rad_archive(td, IN_CYCLE, today=TODAY, now=EPOCH + 60)
                kept = [p.name for p in (Path(td) / 'local' / 'rad').iterdir() if p.suffix == '.zip']
                seen[what] = (r1['state'], r1['reason'], r1['requests'], r2['state'], r2['reason'], r2['requests'], net.count(), kept)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:      # what is sent: the honest header of the launcher, nothing else (no account, no cookie, no disguise)
            net.script[CUR] = [('ok', ZIP, 'application/zip')]
            AF.rad_archive(td, IN_CYCLE, today=TODAY, now=EPOCH)
            seen['remembered'] = AF.rad_remembered(td, TODAY)      # the memory read alone: no request, the cycle in force, the codes
            seen['remembered none'] = (AF.rad_remembered(td, '2026-12-26'), 0)
            sent = net.asked[0][1]
            seen['headers'] = (sorted(k.lower() for k in sent), sent.get('User-agent') == AF.UA['User-Agent'])
    want = {
        'good': (('current', 'taken', None, 200, 1), ('current', 'unchanged', None, 200, 0), True, 1, True, ['current'], ['current.zip']),
        '403': (('current', 'refused', 'http', 403, 1), ('current', 'refused', 'http', 403, 0), ('current', 'refused', 'http', 403, 0), 0, False),
        'page': ('refused', 'format', 1, 'refused', 'format', 0, 1, []), 'type': ('refused', 'format', 1, 'refused', 'format', 0, 1, []),
        'redirect': ('refused', 'format', 1, 'refused', 'format', 0, 1, []), 'big': ('refused', 'too-large', 1, 'refused', 'too-large', 0, 1, []),
        '404': ('refused', 'http', 1, 'refused', 'http', 0, 1, []), '500': ('refused', 'http', 1, 'refused', 'http', 0, 1, []),
        'headers': (['user-agent'], True), 'remembered': {'current': {'state': 'unchanged', 'reason': None, 'status': 200}}, 'remembered none': ({}, 0),
    }
    c.eq(seen, want, 'one archive per call; a second call, a 403 then new flights, a protection page, a wrong type, a redirection, a size over the cap, a 404: ONE request each for the whole cycle, the code returned each time, nothing stored for a refusal', what='memory')


@case('K2621', 'RAD, a change of cycle: the same bytes make exactly ONE request and no more for the whole cycle (no test by file date): the validators of the memory (Last-Modified, ETag) are sent on the first ask of the new cycle; a 304 or the same bytes again leave the file as it is '
      '(its date included), new bytes replace it; an archive removed from the disk is asked again',
      'K', static=True, tags=('launcher',),
      rule='host decision A-bis (23 Dec 2026) and the cadrage § 3 (2): « mêmes octets après un changement de cycle = exactement une requête » ; le test par date de fichier (qui retélécharge tout le cycle si le site sert les mêmes octets) est supprimé')
def k2621(c):
    import os
    AF = _tools()
    CUR = AF.RAD_URLS[0]
    held = {'Last-Modified': 'Tue, 01 Dec 2026 08:00:00 GMT', 'ETag': '"v1"'}
    seen = {}
    with StandIn(AF) as net:
        for what, second in (('304', ('cond', ZIP, 'application/zip', held)), ('same', ('ok', ZIP, 'application/zip', held)), ('new', ('ok', ZIP2, 'application/zip', {'ETag': '"v2"'}))):
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                path = Path(td) / 'local' / 'rad' / 'current.zip'
                net.script[CUR] = [('ok', ZIP, 'application/zip', held), second, ('ok', ZIP2, 'application/zip')]
                AF.rad_archive(td, IN_CYCLE, today=TODAY, now=EPOCH)
                net.asked.clear()
                os.utime(path, (1.0e9, 1.0e9))      # an old date on the file: no test by date may re-download it
                r = AF.rad_archive(td, '2026-12-28', today='2026-12-26', now=EPOCH + 3600 * 24 * 25)      # the cycle of 24 Dec
                conditions = sorted(k.lower() for k in net.asked[0][1] if k.lower() in ('if-none-match', 'if-modified-since')) if net.asked else None
                later = [AF.rad_archive(td, '2026-12-28', today='2026-12-26', now=EPOCH + 3600 * 24 * (26 + n)) for n in range(3)]
                seen[what] = (_brief(r), conditions, net.count(), [_brief(x)[1:] for x in later], path.read_bytes() == (ZIP2 if what == 'new' else ZIP), int(path.stat().st_mtime) == 10 ** 9 or what == 'new')
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:      # the archive removed from the disk (by hand) is asked again, with no validator that would leave it missing
            net.script[CUR] = [('ok', ZIP, 'application/zip', held), ('ok', ZIP, 'application/zip', held)]
            AF.rad_archive(td, IN_CYCLE, today=TODAY, now=EPOCH)
            (Path(td) / 'local' / 'rad' / 'current.zip').unlink()
            net.asked.clear()
            r = AF.rad_archive(td, IN_CYCLE, today=TODAY, now=EPOCH + 60)
            seen['removed'] = (r['state'], r['requests'], net.count(), (Path(td) / 'local' / 'rad' / 'current.zip').read_bytes() == ZIP)
    want = {
        '304': (('current', 'unchanged', None, 304, 1), ['if-modified-since', 'if-none-match'], 1, [('unchanged', None, 304, 0)] * 3, True, True),
        'same': (('current', 'unchanged', None, 200, 1), ['if-modified-since', 'if-none-match'], 1, [('unchanged', None, 200, 0)] * 3, True, True),
        'new': (('current', 'taken', None, 200, 1), ['if-modified-since', 'if-none-match'], 1, [('unchanged', None, 200, 0)] * 3, True, True),
        'removed': ('taken', 1, 1, True),
    }
    c.eq(seen, want, 'after a change of cycle: ONE request carrying the stored validators, then none for the whole cycle, whether the host says 304, serves the same bytes or new ones; the file date plays no part', what='change of cycle')


@case('K2622', 'RAD, the slot follows the date of the flight: CURRENT_AIRAC for a date of the cycle in force, AIRAC+1 ONLY for a date of the next cycle (and nothing else is asked), nothing at all beyond; a 404 of the next cycle and a 429 are held 24 h (a 404 of the cycle in force, the whole cycle); '
      'a network failure is retried after 600 s, three times at most per cycle; a memory file that is garbage or over its bound is an empty memory',
      'K', static=True, tags=('launcher',),
      rule='host decision A-bis (23 Dec 2026, D3 and D4 of the ergonomist): une archive par besoin ; 404 du cycle suivant et 429 retenus 24 h ; panne de réseau : après 10 minutes, trois essais au plus par cycle')
def k2622(c):
    AF = _tools()
    CUR, NXT = AF.RAD_URLS
    seen = {}
    day = 24 * 3600
    with StandIn(AF) as net:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            net.script[NXT] = [('ok', ZIP2, 'application/zip')]
            r = AF.rad_archive(td, IN_NEXT, today=TODAY, now=EPOCH)
            rad = Path(td) / 'local' / 'rad'
            seen['next'] = (_brief(r), net.urls(), sorted(p.name for p in rad.iterdir() if p.suffix == '.zip'))
            r = AF.rad_archive(td, BEYOND, today=TODAY, now=EPOCH)
            seen['beyond'] = (r['state'], r['reason'], r['requests'], net.count())
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            net.script[NXT] = [('http', 404), ('ok', ZIP2, 'application/zip')]
            a = AF.rad_archive(td, IN_NEXT, today=TODAY, now=EPOCH)
            b = AF.rad_archive(td, IN_NEXT, today=TODAY, now=EPOCH + day - 60)
            d = AF.rad_archive(td, IN_NEXT, today=TODAY, now=EPOCH + day + 60)
            seen['404 next'] = (_brief(a), _brief(b), _brief(d), net.count())
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            net.script[CUR] = [('http', 404), ('ok', ZIP, 'application/zip')]
            a = AF.rad_archive(td, IN_CYCLE, today=TODAY, now=EPOCH)
            b = AF.rad_archive(td, IN_CYCLE, today=TODAY, now=EPOCH + day * 3)
            seen['404 current'] = (_brief(a), _brief(b), net.count())
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            net.script[CUR] = [('http', 429), ('ok', ZIP, 'application/zip')]
            a = AF.rad_archive(td, IN_CYCLE, today=TODAY, now=EPOCH)
            b = AF.rad_archive(td, IN_CYCLE, today=TODAY, now=EPOCH + day - 60)
            d = AF.rad_archive(td, IN_CYCLE, today=TODAY, now=EPOCH + day + 60)
            seen['429'] = (_brief(a), _brief(b), _brief(d), net.count())
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            net.script[CUR] = [('net',), ('net',), ('net',), ('ok', ZIP, 'application/zip'), ('net',)]
            steps = [(0, 'first'), (100, 'too soon'), (601, 'second'), (700, 'too soon'), (1300, 'third'), (day, 'no fourth')]
            seen['network'] = [(why, _brief(AF.rad_archive(td, IN_CYCLE, today=TODAY, now=EPOCH + s))[1:], net.count()) for s, why in steps]
            r = AF.rad_archive(td, '2026-12-28', today='2026-12-26', now=EPOCH + day * 25)      # a new cycle: three new tries
            seen['network new cycle'] = (_brief(r)[1:], net.count())
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            rad = Path(td) / 'local' / 'rad'
            rad.mkdir(parents=True)
            for what, text in (('garbage', b'{ not json'), ('shape', json.dumps({'v': 1, 'cycles': {CYCLE: {'current': {'out': 'http', 'status': 'x', 'at': 'y'}}, 'bad': 7}}).encode()),
                               ('big', b'{"v":1,"cycles":{}}' + b' ' * (AF.RAD_MEMO_BYTES + 1)), ('depth', b'[' * 100000)):
                (rad / '.take.json').write_bytes(text)
                net.script[CUR] = [('ok', ZIP, 'application/zip')]
                r = AF.rad_archive(td, IN_CYCLE, today=TODAY, now=EPOCH)
                (rad / 'current.zip').unlink(missing_ok=True)
                seen[what] = (r['state'], r['requests'], net.count(), json.loads((rad / '.take.json').read_text(encoding='ascii'))['v'])
    want = {
        'next': (('next', 'taken', None, 200, 1), [NXT], ['next.zip']), 'beyond': ('refused', 'cycle', 0, 0),
        '404 next': (('next', 'refused', 'http', 404, 1), ('next', 'refused', 'http', 404, 0), ('next', 'taken', None, 200, 1), 2),
        '404 current': (('current', 'refused', 'http', 404, 1), ('current', 'refused', 'http', 404, 0), 1),
        '429': (('current', 'refused', 'http', 429, 1), ('current', 'refused', 'http', 429, 0), ('current', 'taken', None, 200, 1), 2),
        'network': [('first', ('failed', 'network', None, 1), 1), ('too soon', ('failed', 'network', None, 0), 0), ('second', ('failed', 'network', None, 1), 1), ('too soon', ('failed', 'network', None, 0), 0),
                    ('third', ('failed', 'network', None, 1), 1), ('no fourth', ('failed', 'network', None, 0), 0)],
        'network new cycle': (('taken', None, 200, 1), 1),
        'garbage': ('taken', 1, 1, 1), 'shape': ('taken', 1, 1, 1), 'big': ('taken', 1, 1, 1), 'depth': ('taken', 1, 1, 1),
    }
    c.eq(seen, want, 'the slot follows the date, the holds are the ones decided, and a bad memory file is an empty memory (rewritten whole)', what='slots and holds')


@case('K2623', 'RAD, the host is in the closed table of the launcher: `net_hosts.BASE_SOURCES` says www.nm.eurocontrol.int once (the key `rad`, which is not a source of base/fetch: base/hosts never names it), `allowed` accepts it, the two addresses of the archives are on it under the path of the decision, '
      'and no other host of the table is EUROCONTROL',
      'K', static=True, tags=('launcher',),
      rule='host decision A-bis (23 Dec 2026): « l\'hôte www.nm.eurocontrol.int entre dans la table fermée du lanceur » ; K2284 : BASE_FETCH est dérivée, jamais écrite deux fois')
def k2623(c):
    AF = _tools()
    import importlib
    import types
    import net_hosts as N
    sys.path.insert(0, str(ROOT / 'tools' / 'regen'))
    RJ = importlib.import_module('regen_jobs')
    if ('base', 'fetch') not in RJ.REGISTRY:
        RJ.load_verbs()
    BS = types.SimpleNamespace(**RJ.REGISTRY[('base', 'fetch')][0].__globals__)
    host = 'www.nm.eurocontrol.int'
    c.eq(N.BASE_SOURCES.get('rad'), (host,), 'the table names the host under `rad`', what='table')
    c.eq(sorted(h for h in N.BASE_FETCH if 'eurocontrol' in h), [host], 'the only EUROCONTROL host of the launcher is the one of the decision', what='only')
    c.ok(all(N.allowed(N.BASE_FETCH, u) and N.host_of(u) == host and u.startswith(f'https://{host}/RAD/assets/AIRAC-RAD_DATA/') for u in AF.RAD_URLS), '', 'both addresses are accepted by `allowed`, on that host, under the path of the decision')
    c.eq(sorted({k for k, v in N.BASE_SOURCES.items() if host in v}), ['rad'], 'no source of base/fetch names the host (the take of the RAD is not a « Mettre à jour » source)', what='sources')
    c.ok('rad' not in BS.SOURCES, '', 'the key `rad` is not the id of a source of base/fetch')
