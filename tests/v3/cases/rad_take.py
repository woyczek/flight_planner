"""Area K - the EUROCONTROL RAD taken by the launcher WITHOUT a gesture, at the need of a flight (host decision A-bis of 23 Dec 2026; framing: rad_auto_23-12/cadrage_rad_auto.md).

Nothing real is ever asked: every case replaces the HTTP opener of tools/aero_fetch.py (the pattern of K2417) and records what would have been sent.

Rules covered
  * K2620 one archive per call, and the MEMORY of the cycle (data/local/rad/.take.json): a second call makes zero request; a 403 then a new flight makes zero request and returns the code; a protection page
    with a zip type is `format`, stored nowhere and remembered; a redirection, a wrong type and a size over the cap are remembered too.
  * K2621 the same bytes after a change of cycle make exactly ONE request (the validators of the memory are sent, 304 or the same bytes again) and no more for the whole cycle: no test by file date.
  * K2622 the slot follows the date of the flight (CURRENT for the cycle in force, AIRAC+1 only for the next one, nothing beyond), the holds (404 of the next cycle and 429: 24 h; a network failure: 10 minutes,
    three at most per cycle), and a memory file that is garbage is an empty memory.
  * K2623 the host is in a closed table of its own (net_hosts.RAD_HOST), listed as an automatic read, and not in BASE_FETCH; the door refuses an address of another table.
  * K2624 the verb `route/rad-take` judges the facts of a flight BEFORE any network, in order (not VFR, an RAD State at departure or arrival, a date in the cycle in force or the next, then the index: a held,
    verified book = zero request): a table of facts gives the expected code, the stand-in records ZERO request for held, VFR, out of the area, out of the cycles, and takes ONE for a flight of any level (no cut by the level at the launcher); the arguments are closed.
  * K2625 what the verb answers after the asked archive: read, unchanged, refused (with the HTTP status), failed (network, reader absent, reader refusing, reader raising), only closed codes, no text or path of an exception,
    the bytes received kept whatever the reading says, a second flight asks nothing.
  * K2627 the policy: `route/rad-take` is in AUTO_OK and BACKGROUND (not a read, not beside), its form is closed, its stop class is clean / taken-stays and jobs_view.FORBIDDEN gained nothing; judged by `regen_auto.claim`, nothing to take
    answers a closed word and creates NO job (even when the place is busy); a queued entry that has nothing to take any more is dropped.
  * K2628 a route calculation started during the take runs to its end and the take is not cut; a take posted while `route/levels` holds the place joins the resume queue (no 409, once per demand) and starts when the place is free.
  * K2629 a cession during the transfer leaves the archive whole and counts ONE request: the take is resumed alone and reads without asking again.
  * K2626 `route/rad-state` is a read (PARALLEL): no request, nothing written, the cycle in force, the books held, the memory of the take; `running` while the take holds the place.
  * K2831 from the screen to the disk: the body of `radEnsure` through the REAL handler of the launcher (POST /__setup/regen/job), a throwaway data folder, a counting opener and every real network door trapped: declined before any network, ONE archive per need of a cycle, the state found (the take on, its reading not wired: `failed`/`reader`) and, with an invented reader at the seam, `read`, the books, `held`.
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

import importlib.util
import threading
import time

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
        if kind == 'gate':      # the transfer is held (out[1]: an Event) until the case lets it go
            out[1].wait(15)
            return self.Resp(url, out[2], out[3])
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
                                  ('redirect', ('redirect', ZIP, 'application/zip'), 'format'), ('big', ('big',), 'too-large'), ('404', ('http', 404), 'http'), ('503', ('http', 503), 'network')):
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
        '404': ('refused', 'http', 1, 'refused', 'http', 0, 1, []), '503': ('failed', 'network', 1, 'failed', 'network', 0, 1, []),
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
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:      # a cycle key written with digits of another script is no cycle: its 429 holds nothing
            rad = Path(td) / 'local' / 'rad'
            rad.mkdir(parents=True)
            rec = {'out': 'http', 'status': 429, 'at': int(EPOCH), 'tries': 0, 'sha256': '', 'lm': '', 'etag': ''}
            for what, key in (('arabic key', '\u0662\u0660\u0662\u0666-\u0661\u0661-\u0662\u0666'), ('fullwidth key', '\uff12\uff10\uff12\uff16-\uff11\uff11-\uff12\uff16'), ('ascii key', CYCLE)):
                AF._RAD_SEEN.clear()      # one folder, three hand-written memories: what the process remembers of the scene before is newer than the file and would win
                (rad / '.take.json').write_text(json.dumps({'v': 1, 'cycles': {key: {'current': rec}}}), encoding='ascii')
                net.script[CUR] = [('ok', ZIP, 'application/zip')]
                r = AF.rad_archive(td, IN_CYCLE, today=TODAY, now=EPOCH + 60)
                (rad / 'current.zip').unlink(missing_ok=True)
                seen[what] = (r['state'], r['requests'], net.count())
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:      # an hour of the far future (a hand-written memory) would hold the address for centuries: the record is ignored; the hour of tomorrow still holds
            rad = Path(td) / 'local' / 'rad'
            rad.mkdir(parents=True)
            for what, at in (('future 2200', 7258118400), ('future +25 h', int(EPOCH) + day + 3600), ('future +23 h', int(EPOCH) + day - 3600)):
                rec = {'out': 'http', 'status': 429, 'at': at, 'tries': 0, 'sha256': '', 'lm': '', 'etag': ''}
                (rad / '.take.json').write_text(json.dumps({'v': 1, 'cycles': {CYCLE: {'current': rec}}}), encoding='ascii')
                net.script[CUR] = [('ok', ZIP, 'application/zip')]
                r = AF.rad_archive(td, IN_CYCLE, today=TODAY, now=EPOCH)
                (rad / 'current.zip').unlink(missing_ok=True)
                seen[what] = (r['state'], r['requests'], net.count(), AF.rad_remembered(td, today=TODAY, now=EPOCH).get('current', {}).get('state'))
    want = {
        'next': (('next', 'taken', None, 200, 1), [NXT], ['next.zip']), 'beyond': ('refused', 'cycle', 0, 0),
        '404 next': (('next', 'refused', 'http', 404, 1), ('next', 'refused', 'http', 404, 0), ('next', 'taken', None, 200, 1), 2),
        '404 current': (('current', 'refused', 'http', 404, 1), ('current', 'refused', 'http', 404, 0), 1),
        '429': (('current', 'refused', 'http', 429, 1), ('current', 'refused', 'http', 429, 0), ('current', 'taken', None, 200, 1), 2),
        'network': [('first', ('failed', 'network', None, 1), 1), ('too soon', ('failed', 'network', None, 0), 0), ('second', ('failed', 'network', None, 1), 1), ('too soon', ('failed', 'network', None, 0), 0),
                    ('third', ('failed', 'network', None, 1), 1), ('no fourth', ('failed', 'network', None, 0), 0)],
        'network new cycle': (('taken', None, 200, 1), 1),
        'garbage': ('taken', 1, 1, 1), 'shape': ('taken', 1, 1, 1), 'big': ('taken', 1, 1, 1), 'depth': ('taken', 1, 1, 1),
        'arabic key': ('taken', 1, 1), 'fullwidth key': ('taken', 1, 1), 'ascii key': ('refused', 0, 0),      # the control: the same record under an ASCII cycle key DOES hold the address
        'future 2200': ('taken', 1, 1, 'unchanged'), 'future +25 h': ('taken', 1, 1, 'unchanged'), 'future +23 h': ('refused', 0, 0, 'refused'),
    }
    c.eq(seen, want, 'the slot follows the date, the holds are the ones decided, and a bad memory file is an empty memory (rewritten whole)', what='slots and holds')


@case('K2623', 'RAD, the host is in a closed table of its OWN in the launcher: `net_hosts.RAD_HOST` says www.nm.eurocontrol.int with its usage (an automatic read, no gesture), `USAGE` and the computed `listing` give it once with that usage, `BASE_SOURCES` and `BASE_FETCH` (the hosts of base/fetch, labelled « Base aéronautique du pays ») '
      'do NOT hold it and no source of base/fetch is named `rad`, `allowed` accepts the two addresses of the archives only against `RAD_HOST`, and `rad_archive` makes NO request when an address is not of that table',
      'K', static=True, tags=('launcher',),
      rule='host decision A-bis (23 Dec 2026): « l\'hôte www.nm.eurocontrol.int entre dans la table fermée du lanceur » ; Sécurisation C4: pas dans BASE_FETCH (mauvais libellé, et l\'ouvreur de la prise de la base) mais dans la liste des sites contactés, en lecture automatique ; K2284 : BASE_FETCH est dérivée de BASE_SOURCES')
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
    usage = N.RAD_HOST.get(host)
    c.ok(list(N.RAD_HOST) == [host] and isinstance(usage, str) and 'RAD' in usage and N.USAGE.get(host) == usage, '', 'the table of its own holds the host alone, with a RAD usage, and USAGE gives the same words')
    c.eq(sorted(h for h in N.BASE_FETCH if 'eurocontrol' in h), [], 'BASE_FETCH (the hosts of base/fetch, « Base aéronautique du pays ») holds no EUROCONTROL host', what='base fetch')
    c.eq(sorted({k for k, v in N.BASE_SOURCES.items() if host in v}), [], 'no source of BASE_SOURCES names the host', what='sources')
    c.ok('rad' not in N.BASE_SOURCES and 'rad' not in BS.SOURCES, '', 'the key `rad` is neither a row of BASE_SOURCES nor the id of a source of base/fetch')
    c.eq([row for row in N.listing([N.BASE_FETCH, N.RAD_HOST]) if row[0] == host], [(host, usage)], 'the computed list of the contacted sites gives the host ONCE, with its RAD usage', what='listing')
    c.eq([row for row in N.listing([N.BASE_FETCH]) if row[0] == host], [], 'the list of base/fetch alone does not', what='listing base')
    c.ok(all(N.allowed(N.RAD_HOST, u) and not N.allowed(N.BASE_FETCH, u) and N.host_of(u) == host and u.startswith(f'https://{host}/RAD/assets/AIRAC-RAD_DATA/') for u in AF.RAD_URLS), '', 'both addresses are accepted by `allowed` against RAD_HOST (not against BASE_FETCH), on that host, under the path of the decision')
    with StandIn(AF) as net:      # the door: an address that is not of the table is not asked
        keep = AF.RAD_URLS
        try:
            AF.RAD_URLS = ('https://www.evil.example/RAD/a.zip', 'http://www.nm.eurocontrol.int/RAD/b.zip')
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                got = [AF.rad_archive(td, d, today=TODAY, now=EPOCH) for d in (IN_CYCLE, IN_NEXT)]
        finally:
            AF.RAD_URLS = keep
        c.eq(([_brief(r) for r in got], net.count()), ([('current', 'refused', 'format', None, 0), ('next', 'refused', 'format', None, 0)], 0), 'a foreign host and an http address are refused before any request', what='door')


# ---------------------------------------------------------------------------------------------------------------------- the verbs, played through the real Jobs
def _cycles():
    """The cycle in force TODAY and its neighbours, as dates: the cases never depend on the day they run."""
    import aero_cycles
    cur = aero_cycles.airac_start()
    d = datetime.date.fromisoformat(cur)
    return {'cur': cur, 'next': (d + datetime.timedelta(days=28)).isoformat(), 'beyond': (d + datetime.timedelta(days=56)).isoformat(), 'past': (d - datetime.timedelta(days=1)).isoformat()}


KEEP = object()      # `_module(reader=KEEP)`: the reader that the file itself wires


def _module(reader=None, on=True, fra=False):
    """tools/regen/rad.py loaded by its file, as `regen_jobs.load_verbs` does, with the reader the case injects (None: no reader is wired; KEEP: the one the file wires). `on` switches the constant `AUTO_TAKE` of THIS copy of the file (the cases of the automatic take play it on; None leaves it as shipped)."""
    _tools()
    spec = importlib.util.spec_from_file_location('regen_rad_case', ROOT / 'tools' / 'regen' / 'rad.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if reader is not KEEP:
        mod.reader = reader
    if on is not None:
        mod.AUTO_TAKE = on
    mod.FRA_TAKE = fra      # the cases of the RAD say what the RAD does: the FRA part (31 Dec 2026, K3298 / K3299) is switched off in their copy
    return mod



def _fra_off(fn):
    """A case of the RAD that goes through the file the launcher really loads: the FRA part of the verb (`FRA_TAKE`, K3298 / K3299 say what it does) is switched off for the case and put back after it."""
    import functools

    @functools.wraps(fn)
    def run(c):
        import regen_jobs as J
        if ('route', 'rad-take') not in J.REGISTRY:
            J.load_verbs()
        shipped = J.REGISTRY[('route', 'rad-take')][0].__globals__
        keep = shipped.get('FRA_TAKE')
        shipped['FRA_TAKE'] = False
        try:
            return fn(c)
        finally:
            shipped['FRA_TAKE'] = keep
    return run


def _jobs(data, mod, extra=None, **kw):
    import regen_jobs as J
    return J.Jobs({**mod.VERBS, **(extra or {})}, ctx={'data': str(data)}, min_gap={}, auto_resume=False, **kw)


def _book(data, *cycles):
    """The books held: ONE file per cycle, `data/local/rad/rad_<cycle>.json.gz` (read by its NAME, never opened: the stand-in holds a few bytes). No index."""
    (Path(data) / 'local' / 'rad').mkdir(parents=True, exist_ok=True)
    for cycle in cycles:
        (Path(data) / 'local' / 'rad' / f'rad_{cycle}.json.gz').write_bytes(b'stand-in book')


def _play(jobs, args, auto=False, verb='rad-take'):
    """Posts the verb; the result of the job (waited for), or the answer of the POST when no job was created."""
    r = jobs.start('route', verb, args, author='TST', page_auto=auto)
    if not r.get('job'):
        return r
    j = next(x for x in (jobs.cur, jobs.side, jobs.reads.get(r['job'])) if x is not None and x.id == r['job'])
    j.thread.join(15)
    return j.data['result']


def _flight(**kw):
    return {'dep': 'LFPG', 'arr': 'EDDM', 'fl': 200, 'rules': 'I', 'date': _cycles()['cur'], **kw}


def _closed(res, mod):
    """A result holds codes only: the keys, the state and the reason are of the closed lists, the status an integer of an HTTP code."""
    return (set(res) <= {'ok', 'state', 'reason', 'status', 'slot', 'cycle'} and res.get('state') in mod.STATES and res.get('reason') in (None, *mod.REASONS)
            and (res.get('status') is None or (res.get('reason') == 'http' and type(res['status']) is int and 100 <= res['status'] <= 599)))


@case('K2624', 'RAD, the verb route/rad-take judges the facts of a flight BEFORE any network, in this order: not VFR, an RAD State at departure or arrival (the prefixes of the engine, read there), a date in the cycle in force or the next, then the books by the NAMES of the files of data/local/rad (rad_<cycle>.json.gz, a cycle start, not empty: ZERO request; no index is read; a liar name, another kind or another suffix, a folder, a link, a file of 0 byte, a book of another cycle: ignored; the scan is bounded); '
      'a table of facts gives the expected code and the stand-in opener records zero request for held, VFR, out of the area and out of the cycles and ONE for a flight of any level (the launcher no longer judges the level: the page knows if the calculation waits); the arguments are closed (types and bounds)',
      'K', static=True, tags=('launcher',),
      rule='host decision A-bis (23 Dec 2026) and D2 of the ergonomist: « jugé par le lanceur avant tout réseau » ; « le calendrier d\'abord : un classeur tenu, vérifié et en vigueur = zéro requête » ; le lanceur ne rend que des codes')
def k2624(c):
    AF = _tools()
    cy = _cycles()
    mod = _module(reader=lambda data, slot: {'ok': True})
    rows = [      # (what, flight, books held, expected (state, reason, status), requests)
        ('held', _flight(), [cy['cur']], ('held', None, None), 0),
        ('VFR', _flight(rules='V'), [], ('not-needed', None, None), 0),
        ('FL190: the launcher does not judge the level', _flight(fl=190), [], ('read', None, None), 1),
        ('FL0: no cut either', _flight(fl=0), [], ('read', None, None), 1),
        ('out of the area', _flight(dep='KJFK', arr='CYYZ'), [], ('not-needed', None, None), 0),
        ('beyond the cycles', _flight(date=cy['beyond']), [], ('out-of-range', None, None), 0),
        ('before the cycle', _flight(date=cy['past']), [], ('out-of-range', None, None), 0),
        ('held but not a cycle start', _flight(), [(datetime.date.fromisoformat(cy['cur']) + datetime.timedelta(days=1)).isoformat()], ('read', None, None), 1),
        ('held, another cycle', _flight(), [cy['next']], ('read', None, None), 1),
        ('FL195', _flight(fl=195), [], ('read', None, None), 1),
        ('arrival only in the area', _flight(dep='KJFK', arr='EGLL', fl=300), [], ('read', None, None), 1),
        ('departure only in the area', _flight(dep='LFPG', arr='KJFK', fl=300), [], ('read', None, None), 1),
        ('next cycle', _flight(date=cy['next']), [], ('read', None, None), 1),
        ('next cycle held', _flight(date=cy['next']), [cy['next']], ('held', None, None), 0),
    ]
    seen, want, closed = {}, {}, []
    with StandIn(AF) as net:
        for what, flight, books, expect, requests in rows:
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                if books:
                    _book(td, *books)
                net.script = {u: [('ok', ZIP, 'application/zip')] for u in AF.RAD_URLS}
                res = _play(_jobs(td, mod), flight, auto=True)
                seen[what] = ((res.get('state'), res.get('reason'), res.get('status')), net.count())
                want[what] = (expect, requests)
                closed.append((what, _closed(res, mod)))
    c.eq(seen, want, 'the code of each row of the table of facts, and the number of requests it made (zero before the archive is needed)', what='facts')
    c.eq([w for w, ok in closed if not ok], [], 'every answer holds closed codes only', what='closed')
    cur = cy['cur']
    arabic = '\u0662\u0660\u0662\u0666-\u0661\u0661-\u0662\u0666'

    def trap(td):      # an index that says « held » and nothing else: no index is read
        for rel in ('route/index.json', 'local/rad/index.json'):
            f = Path(td) / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps({'rad': [cur], 'fra': [cur], 'at': '2026-12-01T00:00:00Z'}), encoding='utf-8')

    def put(*names, folder=False, legacy=False, body=b''):
        def build(td):
            base = Path(td) / 'local' / 'rad'
            base.mkdir(parents=True, exist_ok=True)
            for n in names:
                (base / n).mkdir() if folder else (base / n).write_bytes(body)
            if legacy:
                (Path(td) / 'route').mkdir(parents=True, exist_ok=True)
                (Path(td) / 'route' / 'rad.json.gz').write_bytes(b'')
        return build
    names = [      # (what, how the files are laid, expected state, requests)
        ('name only, a few bytes', put(f'rad_{cur}.json.gz', body=b'x'), 'held', 0),
        ('a file of 0 byte (an interrupted write)', put(f'rad_{cur}.json.gz'), 'read', 1),
        ('a trapped index only', trap, 'read', 1),
        ('the book of the FRA only', put(f'fra_{cur}.json.gz'), 'read', 1),
        ('another suffix', put(f'rad_{cur}.json', f'rad_{cur}.json.gz.bak', f'rad_{cur}.gz'), 'read', 1),
        ('another case', put(f'RAD_{cur}.json.gz', f'Rad_{cur}.JSON.GZ'), 'read', 1),
        ('a folder of that name', put(f'rad_{cur}.json.gz', folder=True), 'read', 1),
        ('digits of another script', put(f'rad_{arabic}.json.gz'), 'read', 1),
        ('not a cycle start', put('rad_2026-12-02.json.gz', 'rad_1999-01-01.json.gz', 'rad_x.json.gz'), 'read', 1),
        ('the old data/route/rad.json.gz is not read', put(legacy=True), 'read', 1),
    ]
    got, wantn = {}, {}
    with StandIn(AF) as net:
        for what, build, state, requests in names:
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                build(td)
                net.script = {u: [('ok', ZIP, 'application/zip')] for u in AF.RAD_URLS}
                res = _play(_jobs(td, mod), _flight(), auto=True)
                got[what] = (res.get('state'), net.count())
                wantn[what] = (state, requests)
        class Entry:
            def __init__(self, name, link=False):
                self.name, self.path, self.link = name, name, link

            def is_file(self, follow_symlinks=True):
                return not self.link

            def stat(self, follow_symlinks=True):
                return type('St', (), {'st_size': 1})()

            def is_symlink(self):
                return self.link

        class Scan:      # a folder of a thousand entries, the book LAST: the scan stops at its bound; a link of the right name is not a book
            def __init__(self, entries):
                self.entries, self.read = entries, 0

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def __iter__(self):      # `read`: the most entries ONE scan took (the judging is made more than once)
                n = 0
                for e in self.entries:
                    n += 1
                    self.read = max(self.read, n)
                    yield e
        for what, entries in (('a link', [Entry(f'rad_{cur}.json.gz', link=True)]), ('past the bound', [Entry(f'x{i}') for i in range(1000)] + [Entry(f'rad_{cur}.json.gz')])):
            scan = Scan(entries)
            real = mod.os.scandir
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                jobs = _jobs(td, mod)
                net.script = {u: [('ok', ZIP, 'application/zip')] for u in AF.RAD_URLS}
                mod.os.scandir = lambda path: scan      # only for the judging of this one request (the folder is cleaned with the real one)
                try:
                    res = _play(jobs, _flight(), auto=True)
                finally:
                    mod.os.scandir = real
            got[what] = (res.get('state'), net.count(), scan.read <= importlib.import_module('rad_archive').MAX_BOOK_FILES + 1)      # the bound of the scan is the one of rad_archive.held_cycles
            wantn[what] = ('read', 1, True)
    c.eq(got, wantn, 'a book is held by the NAME of its file alone; an index, a trap, another kind or suffix or case, a folder, a link, digits of another script, a name that is not a cycle start, the old file of data/route and a book past the bound of the scan are not', what='names')
    bad = [{**_flight(), k: v} for k, v in (('dep', 'lfpg'), ('arr', 'LFPGX'), ('dep', ''), ('arr', 7), ('fl', 601), ('fl', -1), ('fl', True), ('fl', 200.0), ('fl', '200'), ('rules', 'X'), ('rules', 'i'), ('date', '2026-13-01'), ('date', '26-12-01'), ('date', 5), ('date', '\u0662\u0660\u0662\u0666-\u0661\u0662-\u0660\u0661'), ('date', '\uff12\uff10\uff12\uff16-\uff11\uff12-\uff10\uff11'))]
    bad += [{**_flight(), 'extra': 1}, {k: v for k, v in _flight().items() if k != 'rules'}, {}, [], None]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        jobs = _jobs(td, mod)
        refused = [jobs.start('route', 'rad-take', b, page_auto=True).get('status') for b in bad]
        with StandIn(AF) as net:
            c.eq((refused, net.count()), ([400] * len(bad), 0), 'a closed form: a bad type, a bad bound, a missing or an extra key is refused 400 and asks nothing', what='closed arguments')
    prefixes = mod.zone_prefixes()
    src = (ROOT / 'tools' / 'regen' / 'rad.py').read_text(encoding='utf-8')
    c.ok(prefixes and {'LF', 'ED', 'EG'} <= prefixes and 'ZONE_PREFIXES = {' not in src, '', 'the States of the RAD are the prefixes that the engine holds (rad_flight.ZONE_PREFIXES), read there, never copied into the verb')


def _kept(data, slot='current'):
    f = Path(data) / 'local' / 'rad' / f'{slot}.zip'
    return f.read_bytes() if f.is_file() else None


def _archive(cycle, code='2701'):
    """The bytes of an INVENTED archive (a workbook whose cover says `cycle`, built by the helpers of the cases of AeroDB: the same ones that read it): nothing real."""
    A = importlib.import_module('cases.aerodb')
    return A._radz_zip([('AIRAC/RAD_%s_v1_0.xlsx' % code, A._radz_book(datetime.date.fromisoformat(cycle).strftime('%d/%m/%Y'), code))])


def _held(data):
    """The names in data/local/rad/, sorted."""
    folder = Path(data) / 'local' / 'rad'
    return sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []


def _wired(c, AF, cy):
    """The reader that rad.py wires by itself (tools/rad_archive.py, imported on demand): an invented archive is READ and its book lands, the archive of the next cycle too (the cycle of the book is the one of the SLOT, not the cycle in force),
    an unreadable archive is a closed failure and stays on the disk, a reader that raises is `child`; and the file never imports the reader at load."""
    import ast
    import gzip
    out, texts = {}, []
    good, nxt = _archive(cy['cur']), _archive(cy['next'], '2702')
    with StandIn(AF) as net:
        def run(what, script, extra, flights):
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                mod = _module(reader=KEEP)
                jobs = _jobs(td, mod)
                net.script = {AF.RAD_URLS[0]: list(script), AF.RAD_URLS[1]: list(extra)}
                res = []
                for f in flights:
                    r = _play(jobs, f, auto=True)
                    texts.append((what, _closed(r, mod), td in json.dumps(r) or 'Traceback' in json.dumps(r)))
                    res.append(((r.get('state'), r.get('reason'), r.get('status'), r.get('slot')), net.count()))
                state = _play(jobs, {}, verb='rad-state')
                books = {}
                for n in _held(td):
                    if n.startswith('rad_'):
                        books[n] = [e['start'] for e in json.loads(gzip.decompress((Path(td) / 'local' / 'rad' / n).read_bytes()))]
                out[what] = (res, _held(td), books, (state['cycle'], state['held']), _kept(td) == (script[0][1] if script else None), _kept(td, 'next') == (extra[0][1] if extra else None))
        run('valid', [('ok', good, 'application/zip')], [], [_flight(), _flight()])
        run('next cycle', [], [('ok', nxt, 'application/zip')], [_flight(date=cy['next'])])
        run('unreadable', [('ok', ZIP, 'application/zip')], [], [_flight(), _flight()])
        real = importlib.import_module('rad_archive')
        keep = real.read_archive

        def boom(*a, **k):
            raise RuntimeError('C:\\Users\\secret')
        real.read_archive = boom
        try:
            run('reader raises', [('ok', good, 'application/zip')], [], [_flight()])
        finally:
            real.read_archive = keep
    names = ['.read.json', '.take.json', 'current.zip']
    c.eq(out['valid'], ([(('read', None, None, 'current'), 1), (('held', None, None, None), 0)], sorted(names + [f"rad_{cy['cur']}.json.gz"]), {f"rad_{cy['cur']}.json.gz": [cy['cur']]}, (cy['cur'], [cy['cur']]), True, True),
         'the wired reader reads an invented archive: `read`, ONE book of the cycle lands (a list of one entry whose start is the cycle), the archive is kept, the next flight is `held` with zero request, rad-state says the cycle', what='valid')
    c.eq(out['next cycle'], ([(('read', None, None, 'next'), 1)], sorted(['.read.json', '.take.json', 'next.zip', f"rad_{cy['next']}.json.gz"]), {f"rad_{cy['next']}.json.gz": [cy['next']]}, (cy['next'], [cy['next']]), True, True),
         'the archive of the NEXT cycle is read for the next cycle (the reader is given the cycle of the slot, not the cycle in force): its book is rad_<next>', what='next')
    c.eq(out['unreadable'], ([(('failed', 'archive', None, 'current'), 1), (('failed', 'archive', None, 'current'), 0)], sorted(names), {}, (None, []), True, True),
         'an archive that is not one: `failed` with the closed reason of the reader, NO book, the bytes stay on the disk, the next flight asks nothing (the memory) and says the same', what='unreadable')
    c.eq(out['reader raises'][0], [(('failed', 'child', None, 'current'), 1)], 'a reader that raises is `child`, never an exception of the launcher', what='raises')
    c.eq([(w, a, b) for w, a, b in texts if not a or b], [], 'every answer is closed codes only: no text, no path', what='closed')
    src = ast.parse((ROOT / 'tools' / 'regen' / 'rad.py').read_text(encoding='utf-8'))
    top = [a.name for n in src.body if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names] + [n.module for n in src.body if isinstance(n, ast.ImportFrom)]
    c.ok('rad_archive' not in top, str(top), 'the reader is imported ON DEMAND, never at the load of the verb file (the launcher never imports a reader at start)', what='lazy')


@case('K2625', 'RAD, what route/rad-take answers once the archive is asked: read (the injected reader said yes; the book then lands and the next flight is `held`, zero request), unchanged, refused with the HTTP status (a 403 then a new flight: zero request), failed (network; no reader wired: `reader`; a reader that refuses: its code; '
      'a reader that raises: `child`); the bytes received are KEPT whatever the reading says; only closed codes, never the text of an exception or a path; the next cycle asks only AIRAC+1',
      'K', static=True, tags=('launcher',),
      rule='host decision A-bis (23 Dec 2026): « les octets reçus sont gardés même si la lecture échoue » ; le verbe appelle le lecteur par un point d\'injection et, faute de lecteur, répond un code fermé ; règle alpha 7 : jamais un texte d\'exception ni un chemin à la page')
def k2625(c):
    AF = _tools()
    cy = _cycles()
    seen, closed = {}, []
    calls = []

    def lands(data, slot):      # a reader that makes the book land: the index of the books held
        calls.append(slot)
        _book(data, cy['cur'] if slot == 'current' else cy['next'])
        return {'ok': True}

    def secret(data, slot):
        raise RuntimeError(f'C:\\Users\\secret\\{data}')
    with StandIn(AF) as net:
        def run(what, reader, script, flights=None, extra=None):
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                mod = _module(reader=reader)
                jobs = _jobs(td, mod)
                net.script = {AF.RAD_URLS[0]: list(script), AF.RAD_URLS[1]: list(extra or [])}
                out = []
                for f in flights or [_flight(), _flight()]:
                    res = _play(jobs, f, auto=True)
                    closed.append((what, _closed(res, mod), 'secret' in json.dumps(res) or td in json.dumps(res) or 'Traceback' in json.dumps(res)))
                    out.append(((res.get('state'), res.get('reason'), res.get('status'), res.get('slot')), net.count()))
                logs = ' '.join(jobs.cur.data['log']) if jobs.cur else ''
                seen[what] = (out, _kept(td), 'secret' in logs or td in logs)
        run('read', lands, [('ok', ZIP, 'application/zip')])
        run('no reader', None, [('ok', ZIP, 'application/zip')])
        run('reader refuses', lambda d, s: {'ok': False, 'reason': 'archive'}, [('ok', ZIP, 'application/zip')])
        run('reader unknown code', lambda d, s: {'ok': False, 'reason': 'whatever it says'}, [('ok', ZIP, 'application/zip')])
        run('reader raises', secret, [('ok', ZIP, 'application/zip')])
        run('reader says no book', lambda d, s: {'ok': False, 'reason': 'no-book'}, [('ok', ZIP, 'application/zip')])
        run('403', lands, [('http', 403)], [_flight(), _flight(fl=250), _flight(dep='LFPG', arr='EGLL')])
        run('network', lands, [('net',)])
        run('page', lands, [('ok', b'<html>checking</html>', 'application/zip')])
        run('next cycle', lands, [], [_flight(date=cy['next']), _flight(date=cy['next'])], [('ok', ZIP2, 'application/zip')])
    want = {
        'read': ([(('read', None, None, 'current'), 1), (('held', None, None, None), 0)], ZIP, False),
        'no reader': ([(('failed', 'reader', None, 'current'), 1), (('failed', 'reader', None, 'current'), 0)], ZIP, False),
        'reader refuses': ([(('failed', 'archive', None, 'current'), 1), (('failed', 'archive', None, 'current'), 0)], ZIP, False),
        'reader unknown code': ([(('failed', 'reader', None, 'current'), 1), (('failed', 'reader', None, 'current'), 0)], ZIP, False),
        'reader raises': ([(('failed', 'child', None, 'current'), 1), (('failed', 'child', None, 'current'), 0)], ZIP, False),
        'reader says no book': ([(('failed', 'no-book', None, 'current'), 1), (('failed', 'no-book', None, 'current'), 0)], ZIP, False),
        '403': ([(('refused', 'http', 403, 'current'), 1), (('refused', 'http', 403, 'current'), 0), (('refused', 'http', 403, 'current'), 0)], None, False),
        'network': ([(('failed', 'network', None, 'current'), 1), (('failed', 'network', None, 'current'), 0)], None, False),
        'page': ([(('refused', 'format', None, 'current'), 1), (('refused', 'format', None, 'current'), 0)], None, False),
        'next cycle': ([(('read', None, None, 'next'), 1), (('held', None, None, None), 0)], None, False),
    }
    c.eq(seen, want, 'each outcome says its closed code; the next flight asks nothing; the archive stays on the disk when the reading fails; the log of the job holds no text of the exception', what='outcomes')
    c.eq([(w, a, b) for w, a, b in closed if not a or b], [], 'every answer is closed codes only: no text, no path, no exception', what='closed')
    c.eq(calls, ['current', 'next'], 'the reader is called once per archive taken, with the slot of that archive (and never for a refusal, a failure of the network or a page that is not an archive)', what='reader calls')
    _wired(c, AF, cy)
    pd = importlib.import_module('publish_dist')
    named = pd.named_tools()
    want = {f'tools/{n}' for n in ('rad_archive.py', 'rad_archive_book.py', 'rad_archive_child.py')}
    c.eq(sorted(want - named), [], 'the delivery list carries the reader of the archive and its two files (the child is run by the launcher: without them the package would read nothing)', what='delivery')


@case('K2626', 'RAD, route/rad-state is a READ (PARALLEL and READ_ONLY, the client of the launcher says so too; route/rad-take is neither): no request, no child, NOTHING written (the tree is the same before and after); it says the date of the latest book `rad_<cycle>.json.gz` as `cycle` (a date, never a path or a file name), the cycle in force as `current`, the books held (names that are cycle starts only), '
      'the archives present, what the memory of the take says per slot, and `running` while route/rad-take holds the place',
      'K', static=True, tags=('launcher',),
      rule='host decision A-bis (23 Dec 2026) and the cadrage § 3 (1): « rad-state : lecture (PARALLEL), sans réseau ni enfant » ; une lecture n\'écrit RIEN, pas même un cache (K1461, K1462)')
def k2626(c):
    import re
    AF = _tools()
    import regen_jobs as J
    cy = _cycles()
    mod = _module(reader=lambda d, s: {'ok': True})
    key, take = ('route', 'rad-state'), ('route', 'rad-take')
    src = (ROOT / 'frame' / 'lib' / 'launcher.js').read_text(encoding='utf-8')
    client = set(re.findall(r"'([a-z0-9_-]+/[a-z0-9_-]+)'", re.search(r'const LAUNCHER_READ_ONLY = \[(.*?)\];', src, re.S).group(1)))
    c.eq((key in J.PARALLEL, key in J.READ_ONLY, 'route/rad-state' in client, take in J.PARALLEL, take in J.READ_ONLY, 'route/rad-take' in client), (True, True, True, False, False, False),
         'rad-state is a parallel read that the client skips the send for; rad-take is a job that writes: in none of the three tables', what='lanes')

    def tree(root):
        return {p.relative_to(root).as_posix(): ('d',) if p.is_dir() else ('f', p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(Path(root).rglob('*'))}
    seen = {}
    with StandIn(AF) as net:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            jobs = _jobs(td, mod)
            first = _play(jobs, {}, verb='rad-state')
            seen['empty'] = (first, net.count())
            net.script = {AF.RAD_URLS[0]: [('http', 403)]}
            _play(jobs, _flight(), auto=True)
            net.count()
            _book(td, cy['cur'], cy['next'], '1999-01-01', 'not a date')      # only a name that is a cycle start counts as a book
            before = tree(td)
            second = _play(jobs, {}, verb='rad-state')
            seen['after a 403'] = (second, net.count(), tree(td) == before)
            seen['bad args'] = jobs.start(*key, {'date': cy['cur']}).get('status')
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:      # while the take holds the place
            gate = threading.Event()
            net.script = {AF.RAD_URLS[0]: [('gate', gate, ZIP, 'application/zip')]}
            jobs = _jobs(td, mod)
            r = jobs.start('route', 'rad-take', _flight(), page_auto=True)
            t0 = time.time()
            while not net.asked and time.time() - t0 < 10:
                time.sleep(0.01)
            run = _play(jobs, {}, verb='rad-state')
            seen['running'] = run['state']
            seen['taking'] = run['taking']      # 31 Dec 2026: the state NAMES what is being taken (the page of Carburant says it)
            gate.set()
            jobs.cur.thread.join(15)
            seen['after'] = _play(jobs, {}, verb='rad-state')['state']
    base = {'ok': True, 'auto': True, 'taking': None, 'cycle': None, 'current': cy['cur'], 'held': [], 'fra': [], 'archive': {'current': False, 'next': False}, 'slots': {}, 'state': None}
    want = {
        'empty': (base, 0),
        'after a 403': ({**base, 'cycle': cy['next'], 'held': [cy['cur'], cy['next']], 'slots': {'current': {'state': 'refused', 'reason': 'http', 'status': 403}}, 'state': 'refused'}, 0, True),
        'bad args': 400, 'running': 'running', 'taking': 'rad', 'after': 'unchanged',
    }
    c.eq(seen, want, 'rad-state: nothing known at first, then the 403 of the memory and the verified book, no request, the tree untouched; `running` during the take, then the archive is held (the memory says it answered)', what='state')


def _world(td, mod, **kw):
    """The real Jobs with the verbs of the RAD and two stand-ins of the route verbs (which run BESIDE a background job) and a quick gesture; a clock the case moves."""
    clk = [0.0]
    gates = {'compute': threading.Event(), 'levels': threading.Event()}

    def long(name):
        def run(job, a, ctx):
            gates[name].wait(15)
            return {'ok': True, 'name': name}
        return run
    ok = lambda a: a if isinstance(a, dict) else None
    extra = {('route', 'compute'): (long('compute'), ok), ('route', 'levels'): (long('levels'), ok), ('gesture', 'run'): (lambda job, a, ctx: {'ok': True}, ok)}
    return _jobs(td, mod, extra, clock=lambda: clk[0], **kw), clk, gates


def _wait(pred, what, seconds=10):
    t0 = time.time()
    while not pred() and time.time() - t0 < seconds:
        time.sleep(0.01)
    return pred()


@case('K2627', 'RAD, the policy of the job: `route/rad-take` is in AUTO_OK and BACKGROUND (so that a route calculation runs beside it) and neither a read nor a SIDE job; its form is closed; its stop class is clean / taken-stays and jobs_view.FORBIDDEN gained nothing; judged by `regen_auto.claim`, '
      'nothing to take (a held book, VFR, out of the area, out of the cycles) answers a CLOSED word and creates NO job, whether the place is free or busy; a gesture-started take still judges itself; a queued entry that has nothing to take any more is dropped, never started',
      'K', static=True, tags=('launcher',),
      rule='host decision A-bis (23 Dec 2026) and the cadrage § 3 (3): « juger par regen_auto.claim : rien à faire rend un mot fermé et ne crée aucun travail » ; « classe d\'arrêt clean / taken-stays » ; « jobs_view.FORBIDDEN : rien de nouveau sans l\'avoir lu »')
def k2627(c):
    AF = _tools()
    import regen_jobs as J
    import regen_policy as P
    import jobs_view as V
    cy = _cycles()
    key = ('route', 'rad-take')
    form = _flight()
    c.eq((key in P.AUTO_OK, key in J.BACKGROUND, key in J.PARALLEL, key in J.READ_ONLY, key in J.SIDE), (True, True, False, False, False), 'the take is an automatic background job, not a read and not a job that runs beside', what='tables')
    c.eq((P.auto_allowed(key, form), P.auto_allowed(key, {**form, 'x': 1}), P.auto_allowed(key, {k: v for k, v in form.items() if k != 'fl'}), P.auto_allowed(key, None)), (True, False, False, False), 'the form is closed', what='form')
    stop = V.stop_of(key)
    c.eq((stop['stop'], stop['effect'], stop['cause']), ('clean', 'taken-stays', ''), 'a stop is clean and the archive taken stays', what='stop class')
    c.eq(sorted(V.FORBIDDEN), [('route', 'import-rad'), ('signalement', 'ajouter'), ('signalement', 'commenter'), ('signalement', 'noter')], 'FORBIDDEN gained nothing', what='forbidden')
    seen = {}
    mod = _module(reader=lambda d, s: {'ok': True})
    with StandIn(AF) as net:
        net.script = {u: [('ok', ZIP, 'application/zip')] for u in AF.RAD_URLS}
        for what, flight, books in (('held', form, [cy['cur']]), ('VFR', _flight(rules='V'), []), ('area', _flight(dep='KJFK', arr='CYYZ'), []), ('cycles', _flight(date=cy['beyond']), [])):
            for busy in (False, True):
                with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                    jobs, clk, gates = _world(td, mod)
                    if books:
                        _book(td, *books)
                    if busy:
                        jobs.start('route', 'levels', {}, author='TST')
                    before = (jobs.cur.id if jobs.cur else None, len(jobs.reads), list(jobs.queue), dict(jobs.last))
                    r = jobs.start(*key, flight, author='TST', page_auto=True)
                    after = (jobs.cur.id if jobs.cur else None, len(jobs.reads), list(jobs.queue), dict(jobs.last))
                    seen[(what, busy)] = ({k: r.get(k) for k in ('ok', 'state', 'reason', 'status', 'job')}, before == after, net.count())
                    gates['levels'].set()
                    if busy:
                        jobs.cur.thread.join(5)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:      # a take started by a gesture (no `auto`) is a job and judges itself
            jobs, clk, gates = _world(td, mod)
            _book(td, cy['cur'])
            r = jobs.start(*key, form, author='TST')
            jobs.cur.thread.join(5)
            seen['gesture'] = (bool(r.get('job')), jobs.cur.data['result']['state'], net.count())
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:      # an entry of the queue that has nothing to take any more is dropped
            jobs, clk, gates = _world(td, mod)
            jobs.start('route', 'levels', {}, author='TST')
            queued = jobs.start(*key, form, author='TST', page_auto=True)
            _book(td, cy['cur'])      # the book lands meanwhile
            gates['levels'].set()
            jobs.cur.thread.join(5)
            clk[0] = 10.0
            started = jobs.resume_tick()
            seen['dropped'] = (queued.get('state'), started, jobs.queue, jobs.cur.data['verb'], net.count())
    nothing = lambda state: ({'ok': True, 'state': state, 'reason': None, 'status': None, 'job': None}, True, 0)
    want = {(w, b): nothing(st) for w, st in (('held', 'held'), ('VFR', 'not-needed'), ('area', 'not-needed'), ('cycles', 'out-of-range')) for b in (False, True)}
    want['gesture'] = (True, 'held', 0)
    want['dropped'] = ('queued', None, [], 'levels', 0)
    c.eq(seen, want, 'nothing to take: a closed word, no job, nothing queued, no request, the place busy or not; a held book started by a gesture says held; a queue entry that became useless is dropped', what='nothing to take')


@case('K2628', 'RAD, beside and behind: a route calculation started DURING the take runs beside it, to its end, and the take is not cut (not asked to cede); a take posted while `route/levels` holds the place is not refused 409: it joins the resume queue (ONE entry of this verb whatever the arguments) '
      'and starts alone when the place is free; the same demand posted while it runs answers `running`',
      'K', static=True, tags=('launcher',),
      rule='host decision A-bis (23 Dec 2026) and the cadrage § 3 (3): « un calcul lancé pendant la prise va à son terme et la prise n\'est pas coupée » ; « une prise postée quand route/levels tient la place démarre quand elle se libère » ; une demande `auto` qui rencontre « occupé » entre dans la file existante, au lieu d\'un 409')
def k2628(c):
    import regen_policy
    AF = _tools()
    cy = _cycles()
    key = ('route', 'rad-take')
    seen = {}
    mod = _module(reader=lambda d, s: {'ok': True})
    with StandIn(AF) as net:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            jobs, clk, gates = _world(td, mod)
            hold = threading.Event()
            net.script = {AF.RAD_URLS[0]: [('gate', hold, ZIP, 'application/zip')]}
            r = jobs.start(*key, _flight(), author='TST', page_auto=True)
            take = jobs.cur
            _wait(lambda: net.asked, 'the transfer starts')
            same = jobs.start(*key, _flight(), author='TST', page_auto=True)
            comp = jobs.start('route', 'compute', {}, author='TST')
            side = jobs.side
            seen['beside'] = (bool(r.get('job')), {k: same.get(k) for k in ('ok', 'state', 'job')} == {'ok': True, 'state': 'running', 'job': take.id}, comp.get('ok'), side is not None and side.data['verb'], take.data.get('background'),
                              take.data['state'], take.yielded, take.cancelled())
            gates['compute'].set()
            side.thread.join(5)
            seen['compute ends'] = (side.data['state'], side.data['result'], take.data['state'], take.yielded, take.cancelled(), jobs.queue)
            hold.set()
            take.thread.join(10)
            seen['take ends'] = (take.data['state'], take.data['result']['state'], _kept(td), net.count())
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            jobs, clk, gates = _world(td, mod)
            net.script = {AF.RAD_URLS[0]: [('ok', ZIP, 'application/zip')]}
            jobs.start('route', 'levels', {}, author='TST')
            levels = jobs.cur
            first = jobs.start(*key, _flight(), author='TST', page_auto=True, why='flight-plan', screen='fuel')
            again = jobs.start(*key, _flight(), author='TST', page_auto=True)
            other = jobs.start(*key, _flight(date=cy['next']), author='TST', page_auto=True)
            seen['queued'] = ([{k: x.get(k) for k in ('ok', 'state', 'status', 'job')} for x in (first, again, other)], [(e['key'], e['args']['date'] == cy['cur'], e['author'], e['why'], e['origin']) for e in jobs.queue][:1], len(jobs.queue), net.count(), levels.data['state'])
            clk[0] = 2.0
            early = jobs.resume_tick()
            gates['levels'].set()
            levels.thread.join(5)
            clk[0] = 6.0
            seen['quiet'] = (early, jobs.resume_tick() is not None)      # nothing while the place is held; after the quiet window of the resume, the first entry starts alone
            started = jobs.cur
            started.thread.join(10)
            seen['resumed'] = (started.data['verb'], started.data['args']['date'] == cy['cur'], started.data['result'].get('state'), net.count(), jobs.queue)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:      # the queue is the resume queue of the OTHER verbs too (capped): many demands never push a legitimate entry out
            jobs, clk, gates = _world(td, mod)
            net.script = {AF.RAD_URLS[0]: [('ok', ZIP, 'application/zip')]}
            jobs.start('route', 'levels', {}, author='TST')
            mine = [{'key': ('base', 'update'), 'args': {'n': 1}, 'author': 'TST', 'tries': 0, 'born': 0.0, 'origin': '', 'why': '', 'screen': ''},
                    {'key': ('charts', 'build'), 'args': {'n': 2}, 'author': 'TST', 'tries': 0, 'born': 0.0, 'origin': '', 'why': '', 'screen': ''}]
            jobs.queue.extend(dict(e) for e in mine)
            many = [jobs.start(*key, _flight(dep=('LFPG', 'LFPO')[i % 2], arr=('EDDM', 'EDDF', 'EGLL')[i % 3], fl=195 + i, date=cy['cur'] if i % 4 else cy['next']), author='TST', page_auto=True) for i in range(20)]
            seen['many'] = (sorted({(x.get('ok'), x.get('state')) for x in many}), [e['key'] for e in jobs.queue], [e for e in jobs.queue if e['key'] != key] == mine, net.count())
            jobs.queue[:] = [dict(mine[0], args={'n': i}) for i in range(regen_policy.RESUME_MAX)]       # a full queue: the take is refused as busy, nothing of the others is evicted
            full = [dict(e) for e in jobs.queue]
            refused = jobs.start(*key, _flight(), author='TST', page_auto=True)
            seen['full'] = (refused.get('ok'), refused.get('status'), jobs.queue == full)
    gate_closed = (True, True, True, 'compute', True, 'running', False, False)
    want = {
        'beside': gate_closed, 'compute ends': ('done', {'ok': True, 'name': 'compute'}, 'running', False, False, []), 'take ends': ('done', 'read', ZIP, 1),
        'queued': ([{'ok': True, 'state': 'queued', 'status': None, 'job': None}] * 3, [(('route', 'rad-take'), True, 'TST', 'flight-plan', '')], 1, 0, 'running'),
        'quiet': (None, True), 'resumed': ('rad-take', True, 'read', 1, []),
        'many': ([(True, 'queued')], [('base', 'update'), ('charts', 'build'), key], True, 0), 'full': (False, 409, True),
    }
    c.eq(seen, want, 'the calculation beside the take runs to its end and the take is not cut; a take posted behind route/levels is queued (ONE entry whatever the arguments, not refused), starts when the place is free, and asks ONE request; twenty different demands never evict an entry of another verb, a full queue refuses the take as busy', what='beside and behind')


@case('K2629', 'RAD, a cession during the transfer: a gesture of the pilot that comes while the archive is in flight waits for the end of the transfer (the shield), the archive is left WHOLE on the disk and ONE request was made; the take then goes back to the queue (cut before the reading, never a failure) '
      'and is resumed alone: it reads without asking again (zero more request)',
      'K', static=True, tags=('launcher',),
      rule='host decision A-bis (23 Dec 2026) and the cadrage § 3 (3): « un transfert sous job.shield() (une cession ne jette pas les octets en vol) » ; « une cession pendant le transfert laisse l\'archive entière et compte UNE requête »')
def k2629(c):
    AF = _tools()
    key = ('route', 'rad-take')
    reads = []
    mod = _module(reader=lambda d, s: reads.append(s) or {'ok': True, 'read': True})
    seen = {}
    with StandIn(AF) as net, tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        jobs, clk, gates = _world(td, mod, yield_wait_s=1, shield_wait_s=8)
        hold = threading.Event()
        net.script = {AF.RAD_URLS[0]: [('gate', hold, ZIP, 'application/zip'), ('ok', ZIP2, 'application/zip')]}
        jobs.start(*key, _flight(), author='TST', page_auto=True)
        take = jobs.cur
        _wait(lambda: net.asked and take.shielded, 'the archive is in flight, under the shield')
        threading.Timer(0.4, hold.set).start()      # the transfer ends while the gesture waits
        g = jobs.start('gesture', 'run', {}, author='TST')
        take.thread.join(10)
        seen['ceded'] = (g.get('ok'), take.data['state'], take.data.get('yielded'), take.data['result'], _kept(td) == ZIP, net.count(), list(reads), [(e['key'], e['tries']) for e in jobs.queue])
        jobs.cur.thread.join(5)
        clk[0] = 20.0
        again = jobs.resume_tick()
        jobs.cur.thread.join(10)
        seen['resumed'] = (bool(again), jobs.cur.data['result']['state'], _kept(td) == ZIP, net.count(), list(reads), jobs.queue)
    want = {
        'ceded': (True, 'cancelled', True, {'ok': False, 'reason': 'yielded'}, True, 1, [], [(('route', 'rad-take'), 1)]),
        'resumed': (True, 'read', True, 0, ['current'], []),
    }
    c.eq(seen, want, 'the gesture is accepted once the transfer is over, the archive is whole and ONE request was made, the take is queued once; its resumption reads (the reader answers) and asks nothing', what='cession')


# ---- K2838: no code of the LAUNCHER reads a workbook or the archive of the RAD in its own process ------------------------------------------------------------------------------------------------
NOPROC_ENTRIES = {'import_books': {'read_book', 'read_book_bounded', 'rad_book', 'fra_book'}, 'rad_archive': {'read_archive'}}      # the entries of the modules that are also called for other things
NOPROC_SOURCES = (('rad_archive_book', 'tools/rad_archive_book.py'), ('xlsx', 'tools/route_engine/xlsx.py'))      # the readers themselves: EVERY function of these two files is a reader
NOPROC_DYNAMIC = ('__import__', 'import_module', 'getattr', 'spec_from_file_location', 'run_path', 'run_module')
# The closed table of the callers: (file, function, what it calls). It only SHRINKS: a call that is not in it is a fault of the case, a line of it that is not found is a fault too.
NOPROC_CALLERS = {
    # the launcher: the ONLY doors (the two of 23 Dec 2026, and the take of the FRA points of 31 Dec 2026, tools/fra_archive.py), and all start a bounded child (python -I, empty folder, cleaned environment, memory and time bounded: pdf_guard._run_child)
    ('tools/regen/rad.py', 'read_book', 'rad_archive.read_archive'),           # the archive of the RAD taken at the need of a flight
    ('tools/regen/route.py', 'import_rad', 'import_books.read_book_bounded'),  # a workbook of the folder of downloads
    ('tools/fra_archive.py', '_book', 'import_books.read_book_bounded'),  # the workbook of the FRA points staged by the take (31 Dec 2026)
    # the two children (they ARE the bounded process)
    ('tools/rad_archive_child.py', 'answer', 'rad_archive_book.read_archive'),
    ('tools/route_engine/book_child.py', 'main', 'import_books.read_book'),
    # inside the readers
    ('tools/rad_archive_book.py', 'read_sheets', 'xlsx.sheets_of_zip'),
    ('tools/route_engine/import_books.py', 'read_book', 'xlsx.sheet_names'),
    ('tools/route_engine/import_books.py', 'read_book', 'xlsx.sheets'),
    ('tools/route_engine/import_books.py', 'read_book', 'import_books.rad_book'),
    ('tools/route_engine/import_books.py', 'read_book', 'import_books.fra_book'),
}


def _noproc_readers(root):
    """{ module: the names of its reader functions }, read from the SOURCES (a reader added later is covered): every function of the two readers, and the entries of the two modules that are shared."""
    import ast
    out = {m: set(names) for m, names in NOPROC_ENTRIES.items()}
    for mod, rel in NOPROC_SOURCES:
        out[mod] = {n.name for n in ast.parse((root / rel).read_text(encoding='utf-8')).body if isinstance(n, ast.FunctionDef)}
    return out


def _noproc_scan(rel, src, readers):
    """The set of (file, function, what) that `src` (the text of the file `rel`) reads a workbook or the archive with: a reference, a call or not, to a function of a reader through the name of its module
    (imported with or without an alias, or through the dotted path), through a name imported from it, or through a dynamic import; the function is the outermost one that holds the reference."""
    import ast
    import warnings
    with warnings.catch_warnings():      # a file of tools/ with an old escape in a string: the warning is not the case's
        warnings.simplefilter('ignore')
        tree = ast.parse(src)
    alias, bare, found = {}, {}, set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name.split('.')[-1] in readers:
                    alias.setdefault(a.asname or a.name, set()).add(a.name.split('.')[-1])
        elif isinstance(n, ast.ImportFrom):
            mod = (n.module or '').split('.')[-1]
            for a in n.names:
                if a.name in readers:
                    alias.setdefault(a.asname or a.name, set()).add(a.name)
                elif mod in readers and (a.name == '*' or a.name in readers[mod]):
                    bare[a.asname or a.name] = (mod, a.name)
    stem = rel.rsplit('/', 1)[-1][:-3]

    def dotted(node):
        parts = []
        while isinstance(node, ast.Attribute):
            parts.append(node.attr)
            node = node.value
        return [node.id] + parts[::-1] if isinstance(node, ast.Name) else None

    def hit(node, fn):
        if isinstance(node, ast.Attribute):
            parts = dotted(node)
            if parts and len(parts) >= 2:
                mods = {parts[-2]} & set(readers) if len(parts) > 2 else alias.get(parts[0], set())
                found.update((rel, fn, f'{m}.{parts[-1]}') for m in mods if parts[-1] in readers[m])
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            if node.id in bare:
                found.add((rel, fn, '.'.join(bare[node.id])))
            elif stem in NOPROC_ENTRIES and node.id in NOPROC_ENTRIES[stem] and node.id != 'read_book_bounded':      # the shared module itself: a bare call of its in-process entries
                found.add((rel, fn, f'{stem}.{node.id}'))
        elif isinstance(node, ast.ImportFrom) and any(a.name == '*' for a in node.names) and (node.module or '').split('.')[-1] in readers:
            found.add((rel, fn, (node.module or '').split('.')[-1] + '.*'))
        elif isinstance(node, ast.Call):
            name = node.func.id if isinstance(node.func, ast.Name) else node.func.attr if isinstance(node.func, ast.Attribute) else ''
            words = [a.value for a in list(node.args) + [k.value for k in node.keywords] if isinstance(a, ast.Constant) and isinstance(a.value, str)]
            if name in NOPROC_DYNAMIC and any(w.split('.')[-1] in readers or any(w == f for fs in readers.values() for f in fs) for w in words):
                found.add((rel, fn, 'dynamic:' + name))

    def walk(node, fn, cls):
        for ch in ast.iter_child_nodes(node):
            if fn is None and isinstance(ch, ast.ClassDef):
                walk(ch, None, ch.name)
                continue
            if fn is None and isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
                walk(ch, (cls + '.' if cls else '') + ch.name, cls)
                continue
            hit(ch, fn or ((cls + '.' if cls else '') + '<module>'))
            walk(ch, fn, cls)

    walk(tree, None, '')
    return found


def _noproc_tree(root):
    """{ relative path: source } of every Python file of tools/ (the launcher, its jobs, its tools, the engine of the route and the two children): nothing is left out."""
    out = {}
    for f in sorted((root / 'tools').rglob('*.py')):
        if '__pycache__' not in f.parts:
            out[f.relative_to(root).as_posix()] = f.read_text(encoding='utf-8')
    return out


@case('K2838', 'No code of the LAUNCHER reads a workbook or the archive of the RAD in its own process (security contract C5, by the syntax tree of every file of tools/): the readers of the archive (`rad_archive_book`: read_archive, read_sheets, every function) and of the '
      'workbooks (`route_engine.xlsx`: sheets_of_zip, sheet_names, sheets, every function; `import_books.read_book`, `rad_book`, `fra_book`) are called by the two bounded children and inside the readers ONLY, and by the launcher through TWO doors that both '
      'start a bounded child, `rad_archive.read_archive` (regen/rad.py read_book) and `import_books.read_book_bounded` (regen/route.py import_rad); the table of the callers is closed and only shrinks; a call added to a source, in any form (module, alias, dotted '
      'path, name imported, star import, dynamic import), turns the case red; `rad_archive.read_archive` and `read_book_bounded` really start the child',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation C5 (3), 23 Dec 2026: the archive of the RAD and its workbooks are parsed in the CHILD only (rad_archive_child.py, import_books.read_book_bounded), never in the process of the launcher; K2776 checks the imports of the reader files, this case checks the CALLERS')
def k2838(c):
    import ast
    readers = _noproc_readers(ROOT)
    sources = _noproc_tree(ROOT)
    c.ok(len(sources) > 100 and all(k in sources for k in ('tools/launch.py', 'tools/regen_jobs.py', 'tools/regen/rad.py', 'tools/regen/route.py', 'tools/rad_archive.py', 'tools/aero_fetch.py', 'tools/route_engine/engine.py')), len(sources),
         'the whole of tools/ is read (the launcher, its jobs, the engine of the route, the readers and their children), no file is left out', what='scope')
    c.ok({'read_archive', 'read_sheets', 'compile_book'} <= readers['rad_archive_book'] and {'sheets_of_zip', 'sheet_names', 'sheets'} <= readers['xlsx'] and readers['import_books'] <= {'read_book', 'read_book_bounded', 'rad_book', 'fra_book'}
         and readers['rad_archive'] == {'read_archive'}, {m: sorted(v)[:4] for m, v in readers.items()}, 'the names of the readers are read from the sources and are the ones that the case is about', what='readers')

    def verdict(found, table=NOPROC_CALLERS):
        return {'unlisted': sorted(found - table), 'stale': sorted(table - found)}

    per_file = {rel: _noproc_scan(rel, src, readers) for rel, src in sources.items()}
    real = set().union(*per_file.values())
    c.eq(verdict(real), {'unlisted': [], 'stale': []}, 'every call of a reader is in the closed table of the callers (two doors for the launcher, two children, the readers), and every line of the table is a call that is really there', what='callers')
    c.eq(sorted({f for f, _fn, _w in real if f not in ('tools/regen/rad.py', 'tools/regen/route.py', 'tools/fra_archive.py')}), ['tools/rad_archive_book.py', 'tools/rad_archive_child.py', 'tools/route_engine/book_child.py', 'tools/route_engine/import_books.py'],
         'outside the doors of the launcher (regen/rad.py, regen/route.py, fra_archive.py), only the two children and the two reader files call a reader: not launch.py, not regen_jobs.py, not the engine, not the other jobs', what='files')

    # the two doors really start a child: the read is `pdf_guard._run_child(... child=CHILD ...)` on the child script, and no in-process reader is named on the way
    def func(rel, name):
        return next(n for n in ast.parse(sources[rel]).body if isinstance(n, ast.FunctionDef) and n.name == name)

    def runs_child(rel, name):
        calls = [n for n in ast.walk(func(rel, name)) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == '_run_child' and isinstance(n.func.value, ast.Name) and n.func.value.id == 'pdf_guard']
        wired = [k for n in calls for k in n.keywords if k.arg == 'child' and 'CHILD' in ast.unparse(k.value)]
        script = [n.value.args[-1].value for n in ast.parse(sources[rel]).body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'CHILD' for t in n.targets)
                  and isinstance(n.value, ast.Call) and n.value.args and isinstance(n.value.args[-1], ast.Constant)]
        return len(calls), len(wired), script
    c.eq((runs_child('tools/rad_archive.py', '_ask'), runs_child('tools/route_engine/import_books.py', 'read_book_bounded')), ((1, 1, ['rad_archive_child.py']), (1, 1, ['book_child.py'])),
         'the door of the archive (rad_archive._ask) and the door of the workbooks (import_books.read_book_bounded) each make ONE call of pdf_guard._run_child with `child=` set to their child script (python -I, bounded)', what='doors')
    reaches = {n.func.id for n in ast.walk(func('tools/rad_archive.py', 'read_archive')) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    c.ok('_ask' in reaches, sorted(reaches), '`rad_archive.read_archive` reads the archive through `_ask` (the child) and names no reader of the in-memory module', what='read_archive')

    # a call that is added turns the case red: the text of the call is appended to the real source (in memory), the verdict is asked again
    def with_text(rel, text):
        return (real - per_file[rel]) | _noproc_scan(rel, sources[rel] + text, readers)
    added = {
        'the archive reader in the launcher': ('tools/launch.py', '\n\ndef _probe(p):\n    import rad_archive_book\n    return rad_archive_book.read_archive(open(p, "rb").read(), "2026-11-26")\n'),
        'the archive reader, from an alias': ('tools/regen_jobs.py', '\n\nimport rad_archive_book as _RB\n\n\ndef _probe(zf):\n    return _RB.read_sheets(zf)\n'),
        'the workbook reader, whole module': ('tools/regen_jobs.py', '\n\nfrom route_engine import xlsx\n\n\ndef _probe(p):\n    return xlsx.sheets(p)\n'),
        'the workbook reader, by its dotted path': ('tools/aero_fetch.py', '\n\nimport route_engine.xlsx\n\n\ndef _probe(p):\n    return route_engine.xlsx.sheets(p)\n'),
        'the workbook reader, a name imported': ('tools/regen/route.py', '\n\nfrom route_engine.xlsx import sheets_of_zip as _z\n\n\ndef _probe(zf):\n    return _z(zf)\n'),
        'the workbook reader, a star import': ('tools/regen/base.py', '\n\nfrom route_engine.xlsx import *\n'),
        'the in-process book reader': ('tools/regen/rad.py', '\n\nfrom route_engine import import_books as _IB\n\n\ndef _probe(p):\n    return _IB.read_book(p)\n'),
        'the in-process book reader, a name imported': ('tools/aero_fetch.py', '\n\nfrom route_engine.import_books import read_book as _rb\n\n\ndef _probe(p):\n    return _rb(p)\n'),
        'the reader named without a call (handed to a thread)': ('tools/launch.py', '\n\ndef _probe(pool, p):\n    import rad_archive_book as B\n    return pool.submit(B.read_archive, p)\n'),
        'a dynamic import': ('tools/launch.py', '\n\ndef _probe(p):\n    return __import__("route_engine.xlsx", fromlist=["sheets"]).sheets(p)\n'),
        'a dynamic access': ('tools/launch.py', '\n\ndef _probe(m, p):\n    return getattr(m, "sheets_of_zip")(p)\n'),
        'a door used from an unlisted job': ('tools/regen/base.py', '\n\nimport rad_archive\n\n\ndef _probe(a, y, d):\n    return rad_archive.read_archive(a, y, d)\n'),
        'a door used from an unlisted function of its own file': ('tools/regen/route.py', '\n\ndef _probe(p):\n    from route_engine import import_books as I\n    return I.read_book_bounded(p)\n'),
        'the parent of the child reads the archive itself': ('tools/rad_archive.py', '\n\ndef _probe(data, cycle):\n    return B.read_archive(data, cycle)\n'),
        'the engine reads a workbook': ('tools/route_engine/engine.py', '\n\nfrom . import xlsx as _x\n\n\ndef _probe(p):\n    return _x.sheet_names(p)\n'),
        'the shared module reads in process beside its bounded door': ('tools/route_engine/import_books.py', '\n\ndef _probe(path):\n    return read_book(path)\n'),
    }
    red = {}
    for what, (rel, text) in added.items():
        v = verdict(with_text(rel, text))
        red[what] = bool(v['unlisted']) and not v['stale']
    c.eq(red, {what: True for what in added}, 'a call of a reader added to a source, in any form, is UNLISTED: the case is red (every form is tried on the text of a real file of the launcher, in memory)', what='red')
    green = {
        'a read of the compiled books': ('tools/regen/route.py', '\n\ndef _probe(p):\n    from route_engine import import_books as I\n    return I.load(p)\n'),
        'the held cycles': ('tools/regen/rad.py', '\n\ndef _probe(d):\n    import rad_archive\n    return rad_archive.held_cycles(d)\n'),
        'the closed codes of the workbook reader': ('tools/regen/route.py', '\n\ndef _probe():\n    from route_engine import xlsx\n    return xlsx.CODES\n'),
    }
    c.eq({what: verdict(with_text(rel, text)) for what, (rel, text) in green.items()}, {what: {'unlisted': [], 'stale': []} for what in green},
         'what is not a reader (the compiled books, the held cycles, the codes of the reader) is not refused: no false alarm', what='green')
    c.ok(bool(verdict(real, NOPROC_CALLERS | {('tools/launch.py', 'main', 'xlsx.sheets')})['stale']), 'a line of the table that is no longer a call is a fault', 'the table only shrinks: a line that is not found is red too', what='stale')


class _NoNet:
    """Every door to a real network that Python offers, replaced by a trap that COUNTS and raises: a socket connection, the name lookup, `create_connection`, urllib's `urlopen` and opener, http.client's two connections."""

    DOORS = ((('socket', 'socket'), 'connect'), (('socket', 'socket'), 'connect_ex'), (('socket',), 'getaddrinfo'), (('socket',), 'create_connection'),
             (('urllib.request',), 'urlopen'), (('urllib.request', 'OpenerDirector'), 'open'), (('http.client', 'HTTPConnection'), 'connect'), (('http.client', 'HTTPSConnection'), 'connect'))

    def __enter__(self):
        import importlib
        self.hits, self.saved = [], []
        for (mod, *attrs), name in self.DOORS:
            owner = importlib.import_module(mod)
            for a in attrs:
                owner = getattr(owner, a)
            self.saved.append((owner, name, name in vars(owner), getattr(owner, name)))

            def trap(*a, _name=f"{mod}{'.' + attrs[0] if attrs else ''}.{name}", **k):
                self.hits.append(_name)
                raise OSError('trap: a real network door was opened')
            setattr(owner, name, trap)
        return self

    def __exit__(self, *a):
        for owner, name, own, old in reversed(self.saved):
            setattr(owner, name, old) if own else delattr(owner, name)


class _Touched:
    """What the launcher opens, lists, renames or removes: `open`, `os.scandir`, `os.listdir`, `os.replace`, `os.rename`, `os.remove` record the absolute path they are given (a descriptor is not a path)."""

    DOORS = (('builtins', 'open'), ('os', 'scandir'), ('os', 'listdir'), ('os', 'replace'), ('os', 'rename'), ('os', 'remove'))

    def __enter__(self):
        import importlib
        import os
        self.paths, self.saved = [], []
        for mod, name in self.DOORS:
            owner = importlib.import_module(mod)
            old = getattr(owner, name)
            self.saved.append((owner, name, old))

            def rec(*a, _old=old, **k):
                for p in a[:2] if _old.__name__ in ('replace', 'rename') else a[:1]:
                    if isinstance(p, (str, bytes, os.PathLike)):
                        self.paths.append(os.path.normcase(os.path.abspath(os.fsdecode(p))))
                return _old(*a, **k)
            setattr(owner, name, rec)
        return self

    def __exit__(self, *a):
        for owner, name, old in reversed(self.saved):
            setattr(owner, name, old)

    def under(self, root):
        import os
        root = os.path.normcase(os.path.abspath(str(root)))
        return sorted({p for p in self.paths if p == root or p.startswith(root + os.sep)})


def _invented_zip():
    """The invented archive of the RAD: two invented workbooks (the zip is real, its content is not a workbook)."""
    import io
    import zipfile
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z:
        z.writestr('RAD_invented.xlsx', b'invented RAD workbook')
        z.writestr('FRA_invented.xlsx', b'invented FRA workbook')
    return b.getvalue()


def _tree_of(root):
    return {p.relative_to(root).as_posix(): ('d',) if p.is_dir() else ('f', hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(Path(root).rglob('*'))}


@case('K2831', 'RAD automatique, from the screen to the disk (BUGS, 23 Dec 2026; the request of the ergonomist, launcher side): the body that `radEnsure` posts — POST /__setup/regen/job { set: route, verb: rad-take, args: { dep, arr, fl, rules, date }, auto: true, why: flight-plan } — goes through the REAL handler of the launcher, '
      'with a throwaway data folder and no RAD file at the start, a stand-in opener that COUNTS and every real network door trapped (counting and raising). The launcher judges the trigger BEFORE any network (a VFR flight, outside the RAD States, outside the cycles: a closed word, ZERO request, no job, nothing written); '
      'a flight that needs the RAD asks ONE archive of the cycle of its date and keeps it; THE STATE: the case switches the constant `AUTO_TAKE` ON in its own copy of the file (as shipped it is off: K2837), and the READING of the archive is not wired on this base (`rad.reader` is None: AeroDB\'s reader is on another branch), so the answer is `failed` / `reader`, '
      'the archive is kept as data/local/rad/current.zip with the memory of the cycle and NO book (rad_<cycle>, fra_<cycle>) is written; a second need for the same cycle asks NOTHING (the memory); a need of the next cycle asks ONE more (AIRAC+1). '
      'A second world injects an INVENTED reader at the seam: `read`, both books under data/local/rad/, and the next need of the same cycle is `held` by the NAMES of the files, zero request, no job. In both worlds nothing is read or written outside the throwaway folder, '
      'a fake Downloads folder stays byte for byte, and every answer holds closed codes only (no text of the launcher, no path)',
      'K', static=True, tags=('launcher',),
      rule='host decision A-bis (23 Dec 2026): « jugé par le lanceur avant tout réseau » ; « une archive par besoin » ; « les octets reçus sont gardés » ; règle alpha 7 : la page ne reçoit que des codes fermés, jamais un texte d\'exception ni un chemin du poste ; le cas ne fait AUCUNE requête réelle (la première requête réelle du RAD est le mot de l\'utilisateur)')
@_fra_off
def k2831(c):
    import gzip
    import os
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    from cases.base_sources import _caps_request
    import regen_jobs as J
    AF = _tools()
    cy = _cycles()
    zip_cur, zip_next = _invented_zip(), _invented_zip() + b'next'
    got, closed = {}, []

    def post(jobs, args, verb='rad-take', **extra):
        """What radEnsure posts, by the real handler; when a job was made, it is waited for and read by the real GET: (status, answer, result of the job, view)."""
        body = json.dumps({'set': 'route', 'verb': verb, 'args': args, 'author': 'TST', **({'auto': True, 'why': 'flight-plan', 'screen': 'fuel'} if verb == 'rad-take' else {}), **extra}).encode()
        st, out = _caps_request(L, 'POST', '/__setup/regen/job', body)
        closed.append(out)
        if not isinstance(out, dict) or not out.get('job'):
            return st, out, None, None
        j = next(x for x in (jobs.cur, jobs.side, jobs.reads.get(out['job'])) if x is not None and x.id == out['job'])
        j.thread.join(15)
        gst, view = _caps_request(L, 'GET', f"/__setup/regen/job?id={out['job']}")
        closed.append(view)
        return st, out, j.data['result'], view

    def run(name, reader, serve, play):
        """Plays `play(top, data, dl, jobs, net)` in one throwaway tree and records what the doors saw."""
        mod = _module(reader=reader)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, StandIn(AF) as net, _NoNet() as trap, _Touched() as touched:
            top = Path(td)
            data, dl = top / 'data', top / 'Downloads'
            data.mkdir()
            dl.mkdir()
            (dl / 'RAD_2026-11-26.xlsx').write_bytes(b'workbook of the pilot, never read')
            (dl / 'notes.txt').write_bytes(b'notes of the pilot')
            before_dl = _tree_of(dl)
            touched.paths.clear()      # what the case itself did to prepare the folders is not the launcher's
            net.script = serve
            jobs = J.Jobs(dict(mod.VERBS), ctx={'data': str(data), 'downloads': lambda: [str(dl)]}, min_gap={}, auto_resume=False)
            kept = L.REGEN, L.DATA
            L.REGEN, L.DATA = jobs, str(data)
            try:
                got[name] = play(top, data, jobs, net)
            finally:
                L.REGEN, L.DATA = kept
            home = Path(os.path.expanduser('~'))
            seen = {'trap': list(trap.hits), 'touched Downloads': touched.under(dl), 'touched the pilot\'s own': touched.under(home / 'Downloads'), 'touched data/ of the repo': touched.under(ROOT / 'data'), 'outside the folder': sorted({p for p in touched.paths if p not in touched.under(top)})[:5]}
            got[name + ' doors'] = {**seen, 'downloads kept': _tree_of(dl) == before_dl}      # read AFTER the doors are listed: the case walks the folder itself
            got[name + ' texts'] = [s for s in (json.dumps(o, sort_keys=True) for o in closed) if str(top) in s or 'stand-in' in s or 'Traceback' in s or 'trap' in s]

    flight = _flight
    book = lambda data, cycle, kind='rad': (data / 'local' / 'rad' / f'{kind}_{cycle}.json.gz').is_file()

    def declined_rows(jobs, net, data):
        rows = {}
        for what, args in (('VFR', flight(rules='V')), ('outside the States', flight(dep='KJFK', arr='CYYZ')), ('outside the cycles', flight(date=cy['beyond'])), ('past', flight(date=cy['past']))):
            st, out, res, view = post(jobs, args)
            rows[what] = (st, out, net.count(), _tree_of(data), jobs.cur is None and jobs.side is None, jobs.queue)
        return rows

    # ---- world 1: the launcher as it is on this base (the reading of the archive is not wired)
    def play_as_is(top, data, jobs, net):
        s = {'reader': _module().reader, 'verbs': sorted(k for k in jobs.registry)}
        s['declined'] = declined_rows(jobs, net, data)
        first = post(jobs, flight(date=cy['cur']))
        s['need 1'] = (first[0], sorted(first[1]), first[2], first[3]['why'], first[3]['screen'], net.urls())
        s['after 1'] = (set(_tree_of(data)), (data / 'local' / 'rad' / 'current.zip').read_bytes() == zip_cur, book(data, cy['cur']), book(data, cy['cur'], 'fra'))
        second = post(jobs, flight(dep='EDDF', arr='LFPO', fl=250, date=cy['cur']))
        s['need 2 (same cycle)'] = (second[0], second[2], net.urls())
        third = post(jobs, flight(date=cy['next']))
        s['need 3 (next cycle)'] = (third[0], third[2], net.urls())
        s['need 3 again'] = (post(jobs, flight(date=cy['next']))[2], net.urls())
        s['state'] = post_state(jobs)
        return s

    def post_state(jobs):
        res = post(jobs, {}, verb='rad-state')[2]
        return (res['held'], res['cycle'], {k: (v['state'], v['reason'], v['status']) for k, v in res['slots'].items()}, res['state'])

    run('as is', None, {AF.RAD_URLS[0]: [('ok', zip_cur, 'application/zip')], AF.RAD_URLS[1]: [('ok', zip_next, 'application/zip')]}, play_as_is)

    # ---- world 2: an INVENTED reader at the seam (what AeroDB will wire): the chain around it
    def invented_reader(data, slot):
        import zipfile
        cycle = cy['cur'] if slot == 'current' else cy['next']
        with zipfile.ZipFile(Path(data) / 'local' / 'rad' / f'{slot}.zip') as z:
            names = sorted(z.namelist())
            for kind, name in (('rad', 'RAD_invented.xlsx'), ('fra', 'FRA_invented.xlsx')):
                (Path(data) / 'local' / 'rad' / f'{kind}_{cycle}.json.gz').write_bytes(gzip.compress(json.dumps({'invented': z.read(name).decode()}).encode()))
        return {'ok': names == ['FRA_invented.xlsx', 'RAD_invented.xlsx']}

    def play_wired(top, data, jobs, net):
        s = {}
        s['declined'] = declined_rows(jobs, net, data)
        first = post(jobs, flight(date=cy['cur']))
        s['need 1'] = (first[0], first[2], net.urls(), book(data, cy['cur']), book(data, cy['cur'], 'fra'))
        before = jobs.cur.id
        again = post(jobs, flight(dep='EDDF', arr='LFPO', fl=250, date=cy['cur']))
        s['need 2 (same cycle, a book is held)'] = (again[0], again[1], again[2], net.urls(), jobs.cur.id == before and jobs.side is None)
        third = post(jobs, flight(date=cy['next']))
        s['need 3 (next cycle)'] = (third[0], third[2], net.urls(), book(data, cy['next']), book(data, cy['next'], 'fra'))
        s['need 3 again'] = (post(jobs, flight(date=cy['next']))[1], net.urls())
        s['state'] = post_state(jobs)
        return s

    run('wired', invented_reader, {AF.RAD_URLS[0]: [('ok', zip_cur, 'application/zip')], AF.RAD_URLS[1]: [('ok', zip_next, 'application/zip')]}, play_wired)

    nothing = lambda state: (200, {'ok': True, 'state': state, 'reason': None, 'status': None}, 0, {}, True, [])
    declined = {'VFR': nothing('not-needed'), 'outside the States': nothing('not-needed'), 'outside the cycles': nothing('out-of-range'), 'past': nothing('out-of-range')}
    doors = {'trap': [], 'downloads kept': True, 'touched Downloads': [], 'touched the pilot\'s own': [], 'touched data/ of the repo': [], 'outside the folder': []}
    cur_url, next_url = [AF.RAD_URLS[0]], [AF.RAD_URLS[1]]
    c.eq(got['as is']['declined'], declined, 'AS IS, the trigger is judged BEFORE any network: a VFR flight, outside the RAD States, outside the cycles: a closed word, zero request, no job, nothing queued, nothing written', what='as is: declined')
    c.eq({k: v for k, v in got['as is'].items() if k not in ('declined',) and not k.endswith(('doors', 'texts'))}, {
        'reader': None, 'verbs': [('route', 'rad-state'), ('route', 'rad-take')],
        'need 1': (200, ['job', 'ok'], {'ok': True, 'state': 'failed', 'reason': 'reader', 'status': None, 'slot': 'current', 'cycle': cy['cur']}, 'flight-plan', 'fuel', cur_url),
        'after 1': ({'local', 'local/last_results.json', 'local/rad', 'local/rad/.take.json', 'local/rad/current.zip'}, True, False, False),
        'need 2 (same cycle)': (200, {'ok': True, 'state': 'failed', 'reason': 'reader', 'status': None, 'slot': 'current', 'cycle': cy['cur']}, []),
        'need 3 (next cycle)': (200, {'ok': True, 'state': 'failed', 'reason': 'reader', 'status': None, 'slot': 'next', 'cycle': cy['cur']}, next_url),
        'need 3 again': ({'ok': True, 'state': 'failed', 'reason': 'reader', 'status': None, 'slot': 'next', 'cycle': cy['cur']}, []),
        'state': ([], None, {'current': ('unchanged', None, 200), 'next': ('unchanged', None, 200)}, 'unchanged')},
         'AS IS, the take is ON and its reading is not wired: ONE archive for the cycle of the need (the host of the RAD, the current address), kept with the memory, NO book written, the closed answer failed/reader; the same cycle again asks nothing; the next cycle asks ONE more; no book is ever written', what='as is: the take')
    c.eq(got['wired']['declined'], declined, 'WIRED, the same declined rows', what='wired: declined')
    c.eq({k: v for k, v in got['wired'].items() if k not in ('declined',) and not k.endswith(('doors', 'texts'))}, {
        'need 1': (200, {'ok': True, 'state': 'read', 'reason': None, 'status': None, 'slot': 'current', 'cycle': cy['cur']}, cur_url, True, True),
        'need 2 (same cycle, a book is held)': (200, {'ok': True, 'state': 'held', 'reason': None, 'status': None, 'cycle': cy['cur']}, None, [], True),
        'need 3 (next cycle)': (200, {'ok': True, 'state': 'read', 'reason': None, 'status': None, 'slot': 'next', 'cycle': cy['cur']}, next_url, True, True),
        'need 3 again': ({'ok': True, 'state': 'held', 'reason': None, 'status': None, 'cycle': cy['next']}, []),
        'state': ([cy['cur'], cy['next']], cy['next'], {'current': ('unchanged', None, 200), 'next': ('unchanged', None, 200)}, 'unchanged')},
         'WIRED (an invented reader): the take reads, both books land under data/local/rad/, the next need of the same cycle is held by the NAMES of the files (zero request, no job), the next cycle costs ONE request', what='wired: the take')
    for name in ('as is', 'wired'):
        c.eq(got[name + ' doors'], doors, f'{name}: no real network door opened, the Downloads of the pilot untouched byte for byte and never listed, nothing of data/ of the repo or of the pilot\'s own Downloads touched, nothing outside the throwaway folder', what=f'{name}: doors')
        c.eq(got[name + ' texts'], [], f'{name}: no answer carries a path of the workstation, a word of the stand-in or of a trace', what=f'{name}: texts')


class _NoImport:
    """Every import of the named modules is refused and RECORDED (they are taken out of `sys.modules` meanwhile and put back): proves what a code path never reached."""

    def __init__(self, *names):
        self.names, self.hits, self.saved = names, [], {}

    def find_spec(self, name, path=None, target=None):
        if name in self.names:
            self.hits.append(name)
            raise ImportError('trap: ' + name)
        return None

    def __enter__(self):
        self.saved = {n: sys.modules.pop(n) for n in self.names if n in sys.modules}
        sys.meta_path.insert(0, self)
        return self

    def __exit__(self, *a):
        sys.meta_path.remove(self)
        sys.modules.update(self.saved)


@case('K2837', 'RAD automatique, the switch (BUGS, 23 Dec 2026; Sécurisation: « the first real request of the RAD is the user\'s word »): `AUTO_TAKE = False` is a CONSTANT of tools/regen/rad.py (one place, no setting of the station); as shipped, EVERY `auto: true` post of `route/rad-take` through the real handler of the launcher '
      'is declined with the closed word `off` FIRST, before the facts of the flight are judged (a VFR flight gets `off`, not `not-needed`), before `aero_cycles`, `rad_archive` or `aero_fetch` are imported, before any request, any job, any queue entry, any file (a busy place and a resumed entry included): zero request '
      '(counting opener, every real network door trapped), the same closed shape as `not-needed` (`{ ok, state, reason: null, status: null }`). THE STONE: a case that says `rad.AUTO_TAKE is False` in the code as shipped, one assignment in the whole of tools/: the commit that switches it on edits this case. '
      'The GESTURE (no `auto`) is untouched in both states (one archive, a job, the facts still judged), reachable by the workstation only (the route is `poste`, not for the relay; a paired device of the local network or of the relay gets no job and no request); `route/rad-state` says `auto` (false as shipped, true when the case switches it on), '
      'and with the constant on the case plays the behaviour of K2831 again (one request, one archive, a job)',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation, 23 Dec 2026 (the switch: a constant of the code, `off` first, before any import or request, the gesture untouched and for the workstation only, a stone case that the switching commit must edit); the user (« the first real request of the RAD is MY word »); alpha 7: closed codes only; the case makes NO real request')
@_fra_off
def k2837(c):
    import re
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    from cases.base_sources import _caps_request
    import regen_jobs as J
    AF = _tools()
    cy = _cycles()
    zip_cur = _invented_zip()
    cur_url = [AF.RAD_URLS[0]]
    got = {}

    # ---- the stone: the constant as shipped, by the file the launcher really loads, and its only assignment in tools/
    if ('route', 'rad-take') not in J.REGISTRY:
        J.load_verbs()
    shipped = J.REGISTRY[('route', 'rad-take')][0].__globals__
    sites = sorted(p.relative_to(c.root).as_posix() for p in (c.root / 'tools').rglob('*.py') if re.search(r'^\s*AUTO_TAKE\s*=', p.read_text(encoding='utf-8'), re.M))
    got['stone'] = (shipped.get('AUTO_TAKE'), sites)

    def post(jobs, args, verb='rad-take', auto=False, **gate):
        """What the page posts, by the real handler (the gate of the request: workstation, `lan`, `relay`); a job that was made is waited for: (status, answer, result of the job)."""
        body = json.dumps({'set': 'route', 'verb': verb, 'args': args, 'author': 'TST', **({'auto': True, 'why': 'flight-plan', 'screen': 'fuel'} if auto else {})}).encode()
        st, out = _caps_request(L, 'POST', '/__setup/regen/job', body, **gate)
        if not isinstance(out, dict) or not out.get('job'):
            return st, out, None
        j = next(x for x in (jobs.cur, jobs.side, jobs.reads.get(out['job'])) if x is not None and x.id == out['job'])
        j.thread.join(15)
        return st, out, j.data['result']

    def run(name, on, play):
        mod = _module(reader=None, on=on)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, StandIn(AF) as net, _NoNet() as trap:
            data = Path(td) / 'data'
            data.mkdir()
            net.script = {AF.RAD_URLS[0]: [('ok', zip_cur, 'application/zip')] * 3, AF.RAD_URLS[1]: [('ok', zip_cur + b'next', 'application/zip')] * 3}
            jobs, clk, gates = _world(data, mod)
            kept = L.REGEN, L.DATA
            L.REGEN, L.DATA = jobs, str(data)
            try:
                got[name] = play(data, jobs, net, gates)
            finally:
                L.REGEN, L.DATA = kept
                for g in gates.values():
                    g.set()
            got[name + ' trap'] = list(trap.hits)

    idle = lambda jobs: jobs.cur is None and jobs.side is None and not jobs.queue
    flight = _flight

    def state_of(jobs):
        return post(jobs, {}, verb='rad-state')[2].get('auto')

    def declined(jobs, net, data, args, **gate):
        tree = _tree_of(data)
        st, out, res = post(jobs, args, auto=True, **gate)
        return st, out, net.count(), _tree_of(data) == tree, idle(jobs)

    # ---- as shipped (the constant untouched)
    def play_off(data, jobs, net, gates):
        s = {'state': state_of(jobs)}
        s['need (FL200 IFR in the cycle)'] = declined(jobs, net, data, flight())
        s['need of the next cycle'] = declined(jobs, net, data, flight(date=cy['next']))
        facts = {'VFR: off, not not-needed, and nothing imported': flight(rules='V'), 'FL190: off first too': flight(fl=190), 'beyond the cycles: off first too': flight(date=cy['beyond'])}      # built BEFORE the block: `_cycles` imports aero_cycles
        with _NoImport('aero_cycles', 'rad_archive', 'aero_fetch') as block:
            for what, args in facts.items():
                s[what] = declined(jobs, net, data, args) + (list(block.hits),)
        _book(data, cy['cur'])
        s['a book is held: off, not held'] = declined(jobs, net, data, flight())
        busy = jobs.start('route', 'compute', {}, author='TST').get('ok')
        tree = _tree_of(data)
        st, out, res = post(jobs, flight(), auto=True)
        s['the place is busy: off, nothing queued'] = (busy, st, out, net.count(), _tree_of(data) == tree, jobs.queue, jobs.cur.data['verb'])
        gates['compute'].set()
        _wait(lambda: jobs.cur is None or jobs.cur.data['state'] != 'running', 'the route calculation ends')
        s['resumed entry'] = (jobs.start('route', 'rad-take', flight(), author='TST', page_auto=True, _resume={'tries': 0, 'born': 0.0, 'origin': ''}), net.count(), jobs.queue)
        (data / 'local' / 'rad' / f'rad_{cy["cur"]}.json.gz').unlink()
        # the gesture: no `auto`
        g = post(jobs, flight())
        s['gesture, a need'] = (g[0], net.urls(), g[2])
        g = post(jobs, flight(rules='V'))
        s['gesture, VFR: a job, the facts judged'] = (g[0], sorted(g[1]), g[2])
        # who may post it
        s['lan'] = post(jobs, flight(), **{'lan': True})[:2] + (net.count(),)
        s['relay'] = post(jobs, flight(), **{'relay': True})[:2] + (net.count(),)
        return s

    run('off', None, play_off)

    # ---- the case switches the constant on IN ITS OWN WORLD: the behaviour of K2831
    def play_on(data, jobs, net, gates):
        s = {'state': state_of(jobs)}
        n = post(jobs, flight(), auto=True)
        s['need'] = (n[0], net.urls(), n[2])
        s['VFR'] = post(jobs, flight(rules='V'), auto=True)
        g = post(jobs, flight(date=cy['next']))
        s['gesture, next cycle'] = (g[0], net.urls())
        return s

    run('on', True, play_on)

    row = {'ok': True, 'state': 'off', 'reason': None, 'status': None}
    off = lambda *extra: (200, row, 0, True, True, *extra)
    result = {'ok': True, 'state': 'failed', 'reason': 'reader', 'status': None, 'slot': 'current', 'cycle': cy['cur']}
    c.eq(got['stone'], (False, ['tools/regen/rad.py']), 'THE STONE: `AUTO_TAKE` is False in the code as shipped (the file the launcher loads), and tools/ assigns it in ONE place; the commit that switches the take on must edit this case', what='stone')
    c.eq(got['off'], {
        'state': False,
        'need (FL200 IFR in the cycle)': off(),
        'need of the next cycle': off(),
        'VFR: off, not not-needed, and nothing imported': off([]),
        'FL190: off first too': off([]),
        'beyond the cycles: off first too': off([]),
        'a book is held: off, not held': off(),
        'the place is busy: off, nothing queued': (True, 200, row, 0, True, [], 'compute'),
        'resumed entry': ({'ok': False, 'status': 409, 'reason': 'auto-nothing', 'state': 'off', 'message': 'nothing to take'}, 0, []),
        'gesture, a need': (200, cur_url, result),
        'gesture, VFR: a job, the facts judged': (200, ['job', 'ok'], {'ok': True, 'state': 'not-needed', 'reason': None, 'status': None}),
        'lan': (403, {'error': 'réservé au poste'}, 0),
        'relay': (403, {'error': 'réservé au poste'}, 0)}, 'AS SHIPPED: every `auto: true` is `off` first (the facts, the imports, the request, the job, the queue and the disk are never reached; a busy place and a resumed entry included), the gesture is untouched, nobody but the workstation may post it, `route/rad-state` says auto: false', what='off')
    c.eq(got['on'], {
        'state': True,
        'need': (200, cur_url, result),
        'VFR': (200, {'ok': True, 'state': 'not-needed', 'reason': None, 'status': None}, None),
        'gesture, next cycle': (200, [AF.RAD_URLS[1]])}, 'SWITCHED ON by the case: the behaviour of K2831 (one request, one archive of the cycle, a job; the facts are judged again), the gesture as before, `route/rad-state` says auto: true', what='on')
    c.eq((got['off trap'], got['on trap']), ([], []), 'no real network door opened in either world', what='doors')
    c.eq(L.ROUTES[('POST', '/__setup/regen/job')][1:], ('poste', False), 'the route of the verb is the workstation\'s (public poste, not open to the relay)', what='route')


@case('K3228', 'RAD, the request ceiling holds when the memory of the cycle cannot be written (Sécurisation, condition C1 of 29 Dec 2026): the file data/local/rad/.take.json refuses every write (a folder stands in its place), and the process still remembers what it asked: a second call for the same cycle makes ZERO request, and a network failure is retried after 600 s, three times at most, never one request per call; '
      'with a stand-in opener that counts: an archive taken then asked again ten minutes later (1 request, then 0); five network failures spread over 40 minutes (3 requests: now, after 601 s, after 1202 s; the call at 10 s and the one at 2000 s are held)',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation (29 Dec 2026, C1): « si l\'écriture de la mémoire échoue (disque plein, dossier en lecture seule), rad_archive redemandera à chaque appel : une requête par besoin de vol, sans limite » ; un miroir EN MÉMOIRE du processus tient la borne')
def k3228(c):
    AF = _tools()
    CUR = AF.RAD_URLS[0]
    seen = {}
    with StandIn(AF) as net:
        for what, script, times in (('taken then asked again', [('ok', ZIP, 'application/zip'), ('ok', ZIP2, 'application/zip')], (0, 600)),
                                    ('network failures', [('net',)] * 5, (0, 10, 601, 1202, 2000))):
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                rad = Path(td) / 'local' / 'rad'
                (rad / '.take.json').mkdir(parents=True)      # a folder where the memory file belongs: every write of it fails
                net.script[CUR] = list(script)
                net.asked.clear()
                calls = [AF.rad_archive(td, IN_CYCLE, today=TODAY, now=EPOCH + t) for t in times]
                seen[what] = ([(r['state'], r['requests']) for r in calls], net.count(), (rad / '.take.json').is_dir())
    want = {'taken then asked again': ([('taken', 1), ('unchanged', 0)], 1, True),
            'network failures': ([('failed', 1), ('failed', 0), ('failed', 1), ('failed', 1), ('failed', 0)], 3, True)}
    c.eq(seen, want, 'with a memory file that cannot be written, the process remembers: one request for an archive taken, three at most (600 s apart) for a network failure, whatever the number of calls', what='unwritable memory')


@case('K3229', 'RAD, a failure of the SITE is not an answer (Sécurisation, C2 of 29 Dec 2026): a 5xx (a 503 of a maintenance day) or a 408 is kept as a network failure, asked again after 600 s, three times at most per cycle, so that the take starts again when the site is back; a 404, a 403 and the other statuses stay answers that are never asked again in the cycle, and a 429 still holds 24 h; '
      'a stand-in that answers 503, 503, 503 then an archive: three requests in total, the fourth call (after the third failure) is held; then a 408, a 500 and a 599 each count as a failure; a 403 is asked once',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation (29 Dec 2026, C2) : « un 5xx (503 d\'un jour de maintenance) est rangé « a répondu » et n\'est pas redemandé du cycle : traite 500-599 comme une panne de réseau (compteur de 3 essais), pour que la prise reparte » ; la disponibilité, pas la sécurité')
def k3229(c):
    AF = _tools()
    CUR = AF.RAD_URLS[0]
    seen = {}
    with StandIn(AF) as net:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            net.script[CUR] = [('http', 503), ('http', 503), ('http', 503), ('ok', ZIP, 'application/zip')]
            calls = [AF.rad_archive(td, IN_CYCLE, today=TODAY, now=EPOCH + t) for t in (0, 60, 601, 1202, 1900)]
            seen['503 three tries'] = ([_brief(r)[1:] for r in calls], net.count())
        for code in (408, 500, 599, 403):
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                net.script[CUR] = [('http', code), ('ok', ZIP, 'application/zip')]
                calls = [AF.rad_archive(td, IN_CYCLE, today=TODAY, now=EPOCH + t) for t in (0, 60, 601)]
                seen[code] = ([_brief(r)[1:] for r in calls], net.count())
    failed = lambda code, n: ('failed', 'network', code, n)
    want = {'503 three tries': ([failed(503, 1), failed(503, 0), failed(503, 1), failed(503, 1), failed(503, 0)], 3),
            408: ([failed(408, 1), failed(408, 0), ('taken', None, 200, 1)], 2),
            500: ([failed(500, 1), failed(500, 0), ('taken', None, 200, 1)], 2),
            599: ([failed(599, 1), failed(599, 0), ('taken', None, 200, 1)], 2),
            403: ([('refused', 'http', 403, 1), ('refused', 'http', 403, 0), ('refused', 'http', 403, 0)], 1)}
    c.eq(seen, want, 'a 408 or a 5xx is a failure of the site (retried after 600 s, three tries per cycle), a 403 is an answer (asked once)', what='5xx as failure')


@case('K3400', 'RAD, the SIZE the host declares is kept (BUGS\'s first real take, 29 Dec 2026: the archive is over the 32 MiB bound and the refusal said only `too-large`; a bound is chosen on a measure): `rad_archive` answers `size` (the declared Content-Length as a whole number of bytes, None when the host declares none or something that is not a plain number) and the memory of the cycle keeps it, a refusal for size included; '
      'a record of the memory is read as untrusted: no size, a whole size or None are read, a negative, a text, a boolean, a float or a size beyond 10**13 make the record ignored',
      'K', static=True, tags=('launcher',),
      rule='BUGS (29 Dec 2026): the first real take of the archive of the RAD was refused as `too-large` and nothing says how large it is; the ergonomics session: no blind change of a bound, the measure first, without a second request')
def k3381(c):
    AF = _tools()
    CUR = AF.RAD_URLS[0]
    seen = {}
    with StandIn(AF) as net:
        for what, out in (('big', ('big',)), ('declared', ('cond', ZIP, 'application/zip', {'Content-Length': '21'})), ('none', ('cond', ZIP, 'application/zip')),
                          ('text', ('cond', ZIP, 'application/zip', {'Content-Length': '12 MB'})), ('arabic', ('cond', ZIP, 'application/zip', {'Content-Length': '\u0661\u0662'})),
                          ('long', ('cond', ZIP, 'application/zip', {'Content-Length': '9' * 14}))):
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                net.script[CUR] = [out]
                r = AF.rad_archive(td, IN_CYCLE, today=TODAY, now=EPOCH)
                memo = json.loads((Path(td) / 'local' / 'rad' / '.take.json').read_text(encoding='ascii'))
                seen[what] = (r['state'], r['reason'], r['size'], memo['cycles'][CYCLE]['current']['size'])
    c.eq(seen, {'big': ('refused', 'too-large', 10 ** 9, 10 ** 9), 'declared': ('taken', None, 21, 21), 'none': ('taken', None, None, None), 'text': ('taken', None, None, None),
                'arabic': ('taken', None, None, None), 'long': ('refused', 'too-large', None, None)},
         'the answer and the memory carry the size the host declared: for a refusal for size and for a taken archive; nothing declared, a text or digits of another script: None; more than 13 digits: refused, size None', what='size kept')
    base = {'out': 'too-large', 'status': 200, 'at': int(EPOCH), 'tries': 0, 'sha256': '', 'lm': '', 'etag': ''}
    read = lambda extra: (AF._rad_rec({**base, **extra}, EPOCH) or {}).get('size', 'ignored')
    c.eq({'absent': read({}), 'none': read({'size': None}), 'whole': read({'size': 40 * 1024 * 1024}), 'zero': read({'size': 0}), 'negative': read({'size': -1}), 'text': read({'size': '40'}),
          'bool': read({'size': True}), 'float': read({'size': 4.5}), 'huge': read({'size': 10 ** 13 + 1})},
         {'absent': None, 'none': None, 'whole': 40 * 1024 * 1024, 'zero': 0, 'negative': 'ignored', 'text': 'ignored', 'bool': 'ignored', 'float': 'ignored', 'huge': 'ignored'},
         'a record of the memory is untrusted: a whole size (or none, or an old record without it) is read; a negative, text, boolean, float or enormous size makes the record ignored', what='size read')


@case('K3401', 'RAD, ONE bound for the archive (the ergonomist, 29 Dec 2026): the take reads the bound of the READER (`rad_archive_book.MAX_ARCHIVE`, 64 MiB) when it needs it and holds none of its own (it held 32 MiB: an archive that the reader would accept could be refused by the take, and a second real request fall on `too-large` again for nothing): '
      'a size declared between 32 and 64 MiB is no longer refused, one beyond the bound of the reader is, with its size kept, and a bound of the reader that changes is followed at once; no constant `RAD_BYTES` and no second literal in tools/aero_fetch.py',
      'K', static=True, tags=('launcher',),
      rule="the ergonomist (29 Dec 2026): « UNE constante, celle du lecteur (64 Mio, déjà relue), que la prise lit au lieu de tenir la sienne ; pas une valeur de plus »")
def k3401(c):
    import importlib
    AF = _tools()
    B = importlib.import_module('rad_archive_book')
    CUR = AF.RAD_URLS[0]
    MiB = 1024 * 1024
    seen = {}
    c.ok(AF._rad_cap() == B.MAX_ARCHIVE and not hasattr(AF, 'RAD_BYTES'), (AF._rad_cap(), hasattr(AF, 'RAD_BYTES')), 'the bound of the take is the one of the reader, read at the use, and the module holds no constant of its own', what='one bound')
    src = (ROOT / 'tools' / 'aero_fetch.py').read_text(encoding='utf-8')
    c.ok('RAD_BYTES' not in src, src.count('RAD_BYTES'), 'no word RAD_BYTES is left in tools/aero_fetch.py (the old constant)', what='no old name')
    with StandIn(AF) as net:
        for what, declared in (('40 MiB', 40 * MiB), ('64 MiB', 64 * MiB), ('65 MiB', 65 * MiB)):
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                net.script[CUR] = [('cond', ZIP, 'application/zip', {'Content-Length': str(declared)})]
                r = AF.rad_archive(td, IN_CYCLE, today=TODAY, now=EPOCH)
                seen[what] = (r['state'], r['reason'], r['size'])
        real = B.MAX_ARCHIVE
        try:
            B.MAX_ARCHIVE = 1000
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
                net.script[CUR] = [('cond', ZIP, 'application/zip', {'Content-Length': '2000'})]
                r = AF.rad_archive(td, IN_CYCLE, today=TODAY, now=EPOCH)
                seen['reader bound 1000'] = (r['state'], r['reason'], r['size'])
        finally:
            B.MAX_ARCHIVE = real
    c.eq(seen, {'40 MiB': ('taken', None, 40 * MiB), '64 MiB': ('taken', None, 64 * MiB), '65 MiB': ('refused', 'too-large', 65 * MiB), 'reader bound 1000': ('refused', 'too-large', 2000)},
         'a size declared up to the bound of the reader is not refused by the take, one over it is (its size kept), and when the bound of the reader changes the take follows', what='sizes')


_K2806_NODE = """
import { pathToFileURL } from 'node:url';
globalThis.window = globalThis;
await import(pathToFileURL('frame/aerodb/airac.js').href);
const M = await import(pathToFileURL('modules/data/model_route.js').href);
const airac = window.AeroAirac, views = JSON.parse(process.argv[1]), out = {};
for (const [name, view, now] of views) {
  const known = typeof M.heldOf === 'function' ? M.heldOf(view) : 'no-heldOf';
  out[name] = [known, typeof known === 'string' ? null : M.routeState(known, airac, Date.parse(now)).state];
}
console.log(JSON.stringify(out));
"""


@case('K2806', 'Données (the RAD row): the screen reads the state of the RAD from the view `route/rad-state` of the launcher (names of the files of data/local/rad/, never `route/index.json`, which nothing writes any more): no file = no RAD, a book `rad_2026-11-26.json.gz` = '
      'the RAD of that cycle, a book of 0 bytes = no book, the cycle before the one in force = stale (marked, never purged), a read that did not succeed = not read (never « no RAD »); the FRA books come in the same answer; nothing is written',
      'K', static=True, tags=('launcher', 'data'),
      rule='the ergonomist (23 Dec 2026, defect n° 12): the screen of Données read route/index.json (frame/aerodb/publication.js, `publication().route`) which the launcher no longer writes: the state of the RAD was empty or false; one source of truth, the view the launcher already has; rule of 28 Oct: a compiled file is never purged, it is marked stale')
def k2806(c):
    import re
    import subprocess
    mod = _module()
    seen, views = {}, []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        jobs = _jobs(td, mod)
        empty = _play(jobs, {}, verb='rad-state')
        rad = Path(td) / 'local' / 'rad'
        rad.mkdir(parents=True)
        (rad / 'rad_2026-11-26.json.gz').write_bytes(b'invented book')
        (rad / 'fra_2026-11-26.json.gz').write_bytes(b'invented book')
        (rad / 'rad_2026-10-29.json.gz').write_bytes(b'')      # an interrupted write: not a book
        (rad / 'fra_2026-10-29.json.gz').write_bytes(b'')
        (rad / 'fra_2026-11-27.json.gz').write_bytes(b'not a start of a cycle')
        before = sorted(p.relative_to(td).as_posix() for p in Path(td).rglob('*'))
        held = _play(jobs, {}, verb='rad-state')
        after = sorted(p.relative_to(td).as_posix() for p in Path(td).rglob('*'))
        seen['files'] = (before == after, (Path(td) / 'route').exists(), (Path(td) / 'route' / 'index.json').exists())
    pick = lambda r: (r.get('ok'), r.get('cycle'), r.get('held'), r.get('fra'))
    seen['empty'], seen['held'] = pick(empty), pick(held)
    final = lambda r: {'state': 'done', 'result': r}
    views = [['none', final(empty), '2026-12-02'], ['current', final(held), '2026-12-02'], ['stale', final(held), '2026-12-30'],
             ['refused', {'state': 'failed', 'result': None}, '2026-12-02'], ['no view', None, '2026-12-02'],
             ['hostile', final({'ok': True, 'held': ['2026-11-26', 'x', '2026-02-30', 5, None, '2026-11-26'], 'fra': 'no'}), '2026-12-02']]
    r = subprocess.run(['node', '--input-type=module', '-e', _K2806_NODE, json.dumps(views)], cwd=str(ROOT), capture_output=True, text=True, encoding='utf-8', timeout=30)
    c.eq(r.returncode, 0, 'the model of the row loads in node', what=r.stderr[-300:] or 'loads')
    got = json.loads(r.stdout)
    seen['screen'] = {k: [v[0] if isinstance(v[0], str) or v[0] is None else [v[0].get('read'), v[0].get('rad'), v[0].get('fra')], v[1]] for k, v in got.items()}
    texts = subprocess.run(['node', '--input-type=module', '-e', "import { pathToFileURL } from 'node:url'; const { TX } = await import(pathToFileURL('modules/data/texts.js').href); console.log(JSON.stringify([TX.route.noRad, TX.route.radCycle, TX.route.notRead, TX.route.pill]))"],
                           cwd=str(ROOT), capture_output=True, text=True, encoding='utf-8', timeout=30)
    t = json.loads(texts.stdout) if texts.returncode == 0 else []
    words = [t[0], t[1], t[2], *[t[3][k] for k in ('absent', 'stale-cycle', 'ok')]] if len(t) == 4 and isinstance(t[3], dict) else []
    seen['words'] = [bool(isinstance(w, list) and len(w) == 4 and len(set(w)) == 4 and all(isinstance(s, str) and s.strip() for s in w)) for w in words] if words else 'no words'
    seen['rad-text'] = bool(words) and all('{d}' in s for s in t[1]) and all('{d}' not in s for s in t[0])
    src = {p.name: p.read_text(encoding='utf-8') for p in (ROOT / 'modules' / 'data').glob('*.js')}
    seen['reads'] = sorted(n for n, s in src.items() if re.search(r'route/index\.json|ROUTE_MEM|pub\??\.route\b|knownCycles|memoryAfter', s))
    want = {
        'files': (True, False, False),
        'empty': (True, None, [], []), 'held': (True, '2026-11-26', ['2026-11-26'], ['2026-11-26']),
        'screen': {'none': [[True, [], []], 'absent'], 'current': [[True, ['2026-11-26'], ['2026-11-26']], 'ok'], 'stale': [[True, ['2026-11-26'], ['2026-11-26']], 'stale-cycle'],
                   'refused': [None, None], 'no view': [None, None], 'hostile': [[True, ['2026-11-26'], []], 'ok']},
        'words': [True] * 6, 'rad-text': True, 'reads': [],
    }
    c.eq(seen, want, 'rad-state says the books held by their names (RAD and FRA, a book of 0 bytes or a name that is not a cycle start left out), nothing written and no route/index.json; the row reads that view alone: none = « absent », the cycle in force = ok, the one before = stale, an unread view = no verdict; '
         'the words are in four languages; no file of the module reads route/index.json, the memory of the imports or publication().route any more', what='state')
