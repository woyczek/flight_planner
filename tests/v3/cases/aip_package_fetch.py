"""Area K - the capture of the COMPLETE eAIP PACKAGE from the site of the publisher, by the gesture of the user (SOG-0746, lot E: the Netherlands and Estonia).

The cases of a lot are in their own file. The SITE is made up (a page of the downloads, a made-up package, a made-up opener that notes every request): no request leaves for LVNL or EANS. The first REAL `find` and the first REAL `take` are gestures of the user.

Rules covered
  * K784 `find`: the TRUE number of requests (the page, then one `Range`: two; one when the edition in force is installed), the edition in force and the next one, the size announced only by a 206 with a bounded `Content-Range` (a 200 is closed, its body never read), the bound, the room, and a link that is not one of the table is ignored;
  * K785 `take`: the controls of `find` again, one request at a time through the ordinary writer (a deposit), nothing installed on a refusal, a changed block, a cancellation or the deadline, nothing taken when the edition is installed or the weight is not announced or over the bound;
  * K786 the verb `base/package` and the closed tables: { source, action } and nothing else, a writer job, no route of reading, the hosts of the decisions only (Austria: no), the ceiling is a constant of the code, the opener of the launcher (the `Range` header and the user agent, nothing else).
"""
import datetime
import io
import json
import os
import sys
import tempfile
import urllib.error
from pathlib import Path

from lib import ROOT, case


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)


TODAY = datetime.date(2026, 11, 29)
PAGE = 'https://www.lvnl.nl/diensten/aip/downloads'
FILES = 'https://eaip.lvnl.nl/download/'
CURRENT = 'AIRAC AMDT 12-2026_2026_11_26.zip'
NEXT = 'AIRAC AMDT 13-2026_2026_12_24.zip'


def _zip(**change):
    _tools()
    from cases import aip_indsub_package as nl
    return nl.package_zip(**change)


def _page(extra='', current=CURRENT, nxt=NEXT):
    links = ''.join('<a href="' + h + '">link</a>' for h in (FILES + current.replace(' ', '%20'), FILES + nxt.replace(' ', '%20')) if h)
    return '<html><body>' + links + extra + '</body></html>'


class Site:
    """A made-up site: the page of the downloads and ONE package, every request noted, the answers of a real server unless told otherwise."""

    def __init__(self, body=None, page=None, announce=True, status=206, fail=None):
        self.body = body if body is not None else _zip()
        self.page = page if page is not None else _page()
        self.announce, self.status = announce, status
        self.fail = fail or {}      # request number (1-based, ranges only) -> an HTTP code, or a callable (first, last) -> (status, content_range, body)
        self.calls, self.read_bodies = [], 0

    def get_page(self, url, limit):
        self.calls.append(('page', url))
        if 'page' in self.fail:
            raise urllib.error.HTTPError(url, self.fail['page'], 'no', {}, None)
        return self.page.encode('utf-8'), self.fail.get('final', url)

    def get_range(self, url, first, last):
        self.calls.append(('range', url, first, last))
        n = sum(1 for c in self.calls if c[0] == 'range')
        if n in self.fail:
            f = self.fail[n]
            if callable(f):
                return f(first, last, self.body)
            raise urllib.error.HTTPError(url, f, 'no', {}, None)
        total = len(self.body)
        if (first, last) == (0, 0):
            if not self.announce or self.status != 206:
                return self.status, None, b'x'
            self.read_bodies += 1
            return 206, f'bytes 0-0/{total}', self.body[:1]
        self.read_bodies += 1
        return 206, f'bytes {first}-{last}/{total}', self.body[first:last + 1]


class Opener:
    def __init__(self, site):
        self.site = site

    def page(self, url, limit):
        return self.site.get_page(url, limit)

    def range(self, url, first, last):
        return self.site.get_range(url, first, last)


def _lvnl():
    _tools()
    from aip import sources
    return sources.load()['lvnl']


def _find(c, site, data=None, today=TODAY, free=None):
    _tools()
    from unittest.mock import patch
    from aip import package_fetch as P
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        d = data or td
        usage = type('U', (), {'total': 10 ** 12, 'used': 0, 'free': free if free is not None else 10 ** 11})
        try:
            with patch.object(P.shutil, 'disk_usage', return_value=usage):
                return P.find(_lvnl(), Opener(site), d, today)
        except P.SiteError as e:
            return ('site', e.reason)


@case('K784', 'Source profiles, SOG-0746 lot E (1): `find` says the TRUE number of requests — the page of the downloads, then ONE `Range: bytes=0-0` (two; ONE when the edition in force is already installed) — the edition in force and the NEXT one (named, with its date), the weight only from a 206 with a bounded `Content-Range` (a 200 is closed and its body never read), the bound, the free room; a link that is not one of the table (another host, http, a query, a port, credentials, another shape of name, a year that does not repeat) is not a package',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0746 (the ergonomist and Sécurisation, 1 Dec 2026): « `find` est un geste ; il dit le vrai nombre de requêtes (la page plus la requête Range : deux) ; `take` ne prend que l\'édition en vigueur ; la place libre est dite à `find` ; Range 0-0 en 206 seulement, un 200 est fermé sans lire le corps ; le plafond est une constante de code » — a made-up site, no request leaves')
def k784(c):
    site = Site()
    r = _find(c, site)
    cur = r['current']
    c.eq((r['requests'], [x[0] for x in site.calls], site.calls[1][2:], cur['edition'], cur['name'], cur['size'] == len(site.body), cur['installed'], cur['over'], cur['ok'], r['next']), (2, ['page', 'range'], (0, 0), '2026-11-26', CURRENT, True, False, False, True, {'edition': '2026-12-24', 'name': NEXT}),
         'two requests, said so: the page, then one Range of one byte; the edition in force (not the next one) with its weight; the next one is named with its date', what='find')
    c.eq((r['source'], r['zone'], r['host'], r['max'], r['space']), ('lvnl', 'nl', 'www.lvnl.nl', 1024 ** 3, True), 'the answer names the source, the zone, the host, the bound and says that the room is enough', what='answer')
    c.eq(site.calls[1][1], FILES + CURRENT.replace(' ', '%20'), 'the address of the package is the link of the page, on the host of the files of the table', what='address')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        zone = Path(td) / 'sia' / 'zones' / 'nl'
        zone.mkdir(parents=True)
        (zone / 'lvnl_nl_enr_20261126_20261127.geojson').write_text('{}', encoding='utf-8')
        again = Site()
        r2 = _find(c, again, data=td)
        c.eq((r2['requests'], [x[0] for x in again.calls], r2['current']['installed'], r2['current']['ok']), (1, ['page'], True, False), 'the edition in force is installed: ONE request (the page), no Range, and `find` does not offer to take it', what='installed')
    unannounced = Site(announce=False)
    r3 = _find(c, unannounced)
    c.eq((r3['current']['size'], r3['current']['ok'], unannounced.read_bodies), (None, False, 0), 'a 200 to the Range request: the weight is not announced, nothing is offered, and the body of that answer is NEVER read', what='200')
    bad = Site(fail={1: lambda a, b, body: (206, 'bytes 0-5/99', b'x')})
    odd = Site(fail={1: lambda a, b, body: (206, 'bytes 0-0/' + '9' * 40, b'x')})
    c.eq((_find(c, bad)['current']['size'], _find(c, odd)['current']['size']), (None, None), 'a Content-Range that is not « bytes 0-0/total » (another range, a number of forty digits) announces nothing', what='content range')
    heavy = Site(body=b'PK\x03\x04' + b'0' * 100)
    from unittest.mock import patch
    _tools()
    from aip import package_fetch as P
    with patch.dict(P.sites.PACKAGES['www.lvnl.nl'], {'max_bytes': 50}):
        r4 = _find(c, heavy)
    c.eq((r4['max'], r4['current']['over'], r4['current']['ok']), (50, True, False), 'a package over the bound of the row of the table is said so and not offered', what='over')
    with patch.dict(P.sites.PACKAGES['www.lvnl.nl'], {'max_bytes': 10 ** 12}):
        r5 = _find(c, Site())
    c.eq(r5['max'], P.CEILING, 'a row of the table can never go over the constant of the code (1 GiB)', what='ceiling')
    r6 = _find(c, Site(), free=1024 ** 3)
    c.eq((r6['space'], r6['current']['ok']), (False, False), 'free room below the weight plus the margin: said, and not offered', what='room')
    extra = ''.join('<a href="' + h + '">x</a>' for h in (
        'http://eaip.lvnl.nl/download/AIRAC%20AMDT%2014-2027_2027_01_21.zip', 'https://evil.example.org/download/AIRAC%20AMDT%2014-2027_2027_01_21.zip', 'https://eaip.lvnl.nl/download/AIRAC%20AMDT%2014-2027_2027_01_21.zip?x=1',
        'https://eaip.lvnl.nl:8443/download/AIRAC%20AMDT%2014-2027_2027_01_21.zip', 'https://user:pw@eaip.lvnl.nl/download/AIRAC%20AMDT%2014-2027_2027_01_21.zip', 'https://eaip.lvnl.nl/download/AIRAC%20AMDT%2014-2027_2028_01_21.zip',
        'https://eaip.lvnl.nl:abc/download/AIRAC%20AMDT%2014-2027_2027_01_21.zip', 'https://[eaip.lvnl.nl/download/AIRAC%20AMDT%2014-2027_2027_01_21.zip', 'https://eaip.lvnl.nl/download/other.zip', 'https://www.lvnl.nl/download/AIRAC%20AMDT%2014-2027_2027_01_21.zip', 'https://eaip.lvnl.nl/download/AIRAC%20AMDT%2014-2027_2027_02_30.zip'))
    r7 = _find(c, Site(page=_page(extra)))
    c.eq((r7['current']['edition'], r7['next']), ('2026-11-26', {'edition': '2026-12-24', 'name': NEXT}), 'none of the eleven links that are not one of the table is taken (a port that is not a number and a bracket never make `find` fail; http, another host, a query, a port, credentials, a year that does not repeat, another name, the host of the page, an impossible day)', what='links')
    none = _find(c, Site(page=_page(current=CURRENT.replace('2026_11_26', '2026_12_24'))))
    c.eq(none, ('site', 'changed'), 'no package of the edition in force on the page (only the next one): refused, nothing is invented', what='no current')
    c.eq((_find(c, Site(fail={'page': 403})), _find(c, Site(fail={'page': 500})), _find(c, Site(fail={1: 429}))), (('site', 'refused'), ('site', 'network'), ('site', 'refused')), 'a 403 or a 429 is a refusal that stops the gesture (never worked around); another error is a network failure', what='refusals')
    _tools()
    from unittest.mock import patch as _patch
    from aip import package_fetch as P2, sources as S2
    ee = Site(page='<a href="https://aim.eans.ee/sites/default/files/forms/aim_published_aip/eAIP%202026-11-26.zip">now</a><a href="/sites/default/files/forms/aim_published_aip/eAIP%202026-12-24.zip">next</a><a href="https://aim.eans.ee/sites/default/files/forms/aim_published_aip/eAIP%202026-11-26.zip?x=1">query</a>')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _patch.object(P2.shutil, 'disk_usage', return_value=type('U', (), {'free': 10 ** 11})):
        rr = P2.find(S2.load()['eans'], Opener(ee), td, TODAY)
    c.eq((rr['host'], rr['current']['edition'], rr['current']['name'], rr['next'], [x[1] for x in ee.calls if x[0] == 'page']), ('eaip.eans.ee', '2026-11-26', 'eAIP 2026-11-26.zip', {'edition': '2026-12-24', 'name': 'eAIP 2026-12-24.zip'}, ['https://aim.eans.ee/en/eaip']), 'Estonia: the page is the one of the table, a relative link is read on the page, a link with a query is not a package', what='eans')
    away = Site(fail={'final': 'https://elsewhere.example.org/diensten/aip/downloads'})
    c.eq(_find(c, away), ('site', 'changed'), 'a page that the site sends from another host is refused', what='redirect')


def _take(c, site, data, today=TODAY, cancelled=None, clock=None, merge=None, block=None, free=None):
    _tools()
    from unittest.mock import patch
    from aip import package_fetch as P
    steps = []
    usage = type('U', (), {'total': 10 ** 12, 'used': 0, 'free': free if free is not None else 10 ** 11})
    kw = {} if clock is None else {'clock': clock}
    with patch.object(P.shutil, 'disk_usage', return_value=usage), patch.object(P, 'BLOCK', block or P.BLOCK):
        try:
            code, answer, found = P.take(_lvnl(), Opener(site), data, today, cancelled=cancelled, step=lambda a, b: steps.append((a, b)), merge_pending=merge, **kw)
            return (code, answer), steps
        except P.SiteError as e:
            return ('site', e.reason), steps


def _tree(data):
    return sorted(p.relative_to(data).as_posix() for p in Path(data).rglob('*') if p.is_file())


@case('K785', 'Source profiles, SOG-0746 lot E (2): `take` repeats the controls of `find`, then takes the blocks ONE request at a time and hands them to the ordinary writer as a DEPOSIT (the original archive kept for the replay, the set under sia/zones/nl, the previous archive removed) — nothing is installed and nothing stays on the disk on a refusal, a block that is not the one asked, a package that changed, a cancellation or the deadline; nothing is taken when the edition in force is installed, when the weight is not announced, over the bound, or when the room is short, or while a merge waits',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0746 (the ergonomist and Sécurisation, 1 Dec 2026): « UNE requête à la fois, sans reprise, 30 minutes au plus, annulable entre deux blocs ; `take` refait les contrôles de `find` ; écrit comme un dépôt ; un refus n\'est jamais contourné » — a made-up site')
def k785(c):
    _tools()
    import hashlib
    body = _zip()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        site = Site(body=body)
        (code, answer), steps = _take(c, site, td, block=700)
        ranges = [x for x in site.calls if x[0] == 'range']
        c.eq((code, answer.get('ok'), answer.get('source'), answer.get('zone'), answer.get('points'), answer.get('segments')), (200, True, 'lvnl', 'nl', 3, 2), 'the package taken is recognised by the members of the profile and written like a deposit', what='written')
        want = [(i, min(i + 699, len(body) - 1)) for i in range(0, len(body), 700)]
        c.eq(([x[0] for x in site.calls[:2]], [x[2:] for x in ranges[1:]], steps[-1], len(ranges) == 1 + len(want)), (['page', 'range'], want, (len(body), len(body)), True), 'the page, the Range of one byte, then the blocks in order, each asked after the previous one is read (the writer reads: one request at a time); the progress ends at the whole weight', what='blocks')
        raw = Path(td) / 'local' / 'upload' / answer['raw']
        c.eq((raw.read_bytes() == body, hashlib.sha256(body).hexdigest() in answer['raw'], (Path(td) / 'sia' / 'zones' / 'nl' / answer['name']).is_file(), [n for n in _tree(td) if '.part' in n or n.startswith('local/upload/.')]), (True, True, True, []), 'every byte of the original stays for the replay, the set is installed, no partial file stays', what='kept')
        again = Site(body=body)
        r, _ = _take(c, again, td, block=700)
        c.eq((r, [x[0] for x in again.calls]), (('site', 'changed'), ['page']), 'the edition in force is now installed: nothing is taken, ONE request (the page)', what='installed')
    refusals = {
        'refused at a block': (Site(body=body, fail={3: 403}), ('site', 'refused')),
        'another range': (Site(body=body, fail={3: lambda a, b, bd: (206, f'bytes {a + 1}-{b}/{len(bd)}', bd[a + 1:b + 1])}), ('site', 'changed')),
        'the package changed': (Site(body=body, fail={3: lambda a, b, bd: (206, f'bytes {a}-{b}/{len(bd) + 5}', bd[a:b + 1])}), ('site', 'changed')),
        'a short block': (Site(body=body, fail={3: lambda a, b, bd: (206, f'bytes {a}-{b}/{len(bd)}', bd[a:b])}), ('site', 'changed')),
        'a 200 for a block': (Site(body=body, fail={3: lambda a, b, bd: (200, None, b'')}), ('site', 'changed')),
        'an error': (Site(body=body, fail={3: 500}), ('site', 'network')),
    }
    for label, (site, want_) in refusals.items():
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            got, _ = _take(c, site, td, block=700)
            c.eq((got, [n for n in _tree(td)]), (want_, []), f'{label}: stopped, said, nothing is installed and nothing stays on the disk', what=label)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        count = [0]

        def cancel():
            count[0] += 1
            return count[0] > 2
        got, steps = _take(c, Site(body=body), td, block=300, cancelled=cancel)
        c.eq((got, _tree(td)), (('site', 'cancelled'), []), 'a cancellation is taken between two blocks: nothing is installed', what='cancel')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        ticks = iter([0, 0, 0, 10 ** 6, 10 ** 6, 10 ** 6, 10 ** 6, 10 ** 6])
        got, _ = _take(c, Site(body=body), td, block=300, clock=lambda: next(ticks))
        c.eq((got, _tree(td)), (('site', 'deadline'), []), 'the global deadline is checked BETWEEN blocks: past it the capture stops and nothing is installed', what='deadline')
    from unittest.mock import patch
    from aip import package_fetch as P
    for label, site, kw, small in (
            ('not announced', Site(body=body, announce=False), {}, False),
            ('over the bound', Site(body=body), {}, True),
            ('no room', Site(body=body), {'free': 1024 ** 3}, False)):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            ctx = patch.dict(P.sites.PACKAGES['www.lvnl.nl'], {'max_bytes': 1024}) if small else patch.dict(P.sites.PACKAGES, {})
            with ctx:
                got, _ = _take(c, site, td, block=700, **kw)
            asked = [x for x in site.calls if x[0] == 'range']
            c.eq((got, len(asked) <= 1, _tree(td)), ((('site', 'space') if label == 'no room' else ('site', 'too-large')), True, []), f'{label}: refused BEFORE any block is read (at most the Range of one byte was asked), nothing written', what=label)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        site = Site(body=body)
        (code, answer), _ = _take(c, site, td, block=700, merge=lambda: 'waiting')
        c.eq((code, answer.get('reason'), len([x for x in site.calls if x[0] == 'range']), _tree(td)), (409, 'merge-pending', 1, []), 'while a merge waits in data/ the writer refuses before it reads a block: only the Range of one byte was asked, nothing is written', what='merge pending')


@case('K786', 'Source profiles, SOG-0746 lot E (3): the verb base/package { source, action } and nothing else (a WRITER job, neither read-only nor parallel; `find` and `take` only; no address from the page), the closed tables (the hosts of the decisions only — Austria no —, each registered for its publisher, the ceiling a constant of the code), the profiles of the Netherlands and Estonia take the site first and the deposit as a way out, no route of the launcher reads or starts it, and the opener of the launcher sends the user agent and the `Range` header only and never reads the body of a 200',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0746 (the ergonomist and Sécurisation, 1 Dec 2026): « verbe base/package { source, action } seulement ; l\'URL est dérivée du profil/site côté lanceur, jamais passée par la page ; aucune route de lecture ; ouvreur unique, UA seul, ni cookie ni Referer ; aucun hôte hors des décisions déjà prises » — a made-up site')
def k786(c):
    import importlib
    import re
    _tools()
    from unittest.mock import patch
    import regen_jobs
    from aip import package_fetch as P, sites, sources
    V = importlib.import_module('regen.base_package')
    key = ('base', 'package')
    failed = [] if key in regen_jobs.REGISTRY else regen_jobs.load_verbs()
    c.ok(failed == [] and key in regen_jobs.REGISTRY and key in V.VERBS and V.VERBS[key][1] is V.check, str(failed), 'the launcher loads the verb with the others, no file refused')
    c.ok(key not in regen_jobs.READ_ONLY and key not in regen_jobs.PARALLEL, '', 'a writer job: neither read-only nor parallel')
    good = {'source': 'lvnl', 'action': 'find'}
    bad = [None, 'x', [], {}, {'source': 'lvnl'}, {**good, 'url': 'https://x.example.org/'}, {**good, 'action': 'drop'}, {**good, 'action': 'status'}, {**good, 'source': '../x'}, {**good, 'source': 3}, {**good, 'source': ''}]
    c.eq(([V.check(good), V.check({**good, 'action': 'take'})], [V.check(x) for x in bad]), ([good, {'source': 'lvnl', 'action': 'find'} | {'action': 'take'}], [None] * len(bad)), 'find and take for a source, and nothing else: no address, no path, no other action', what='check')

    class Job:
        cancelled = staticmethod(lambda: False)

        def __init__(self):
            self.steps = []

        def step(self, *a):
            self.steps.append(a)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        site = Site()
        out = V.run(Job(), good, {'data': td, 'today': TODAY}, Opener(site))
        c.eq((out['ok'], out['requests'], '_url' in out, out['current']['edition']), (True, 2, False, '2026-11-26'), 'the verb gives the answer of `find` without the internal address', what='find')
        other = V.run(Job(), {'source': 'sia', 'action': 'find'}, {'data': td}, Opener(Site()))
        c.eq((other['ok'], other['code']), (False, 'not-a-package'), 'a source that does not take its package from a site is refused before any request', what='other source')
        with patch('regen_jobs.merge_pending', return_value='waiting'):
            site2 = Site()
            wait = V.run(Job(), {'source': 'lvnl', 'action': 'take'}, {'data': td, 'today': TODAY}, Opener(site2))
        c.eq((wait['ok'], wait['reason'], site2.calls), (False, 'merge-pending', []), 'while a merge waits the gesture refuses before any request', what='merge pending')
        site3 = Site()
        job = Job()
        with patch.object(P, 'BLOCK', 900):
            done = V.run(job, {'source': 'lvnl', 'action': 'take'}, {'data': td, 'today': TODAY}, Opener(site3))
        c.eq((done.get('ok'), done.get('via'), done.get('host'), done.get('edition'), len(job.steps) >= 2), (True, 'fetch', 'www.lvnl.nl', '2026-11-26', True), 'the gesture installs the package and says how, from which host and which edition, with its progress', what='take')
        site4 = Site(fail={3: 403})
        with patch.object(P, 'BLOCK', 900):
            refused = V.run(Job(), {'source': 'lvnl', 'action': 'take'}, {'data': tempfile.mkdtemp(dir=td), 'today': TODAY}, Opener(site4))
        c.eq((refused['ok'], refused['reason']), (False, 'refused'), 'a refusal of the publisher is a refusal that is said, never worked around', what='refused')
        count = [0]

        def cancel():
            count[0] += 1
            return count[0] > 1
        job5 = Job()
        job5.cancelled = cancel
        with patch.object(P, 'BLOCK', 900):
            cancelled = V.run(job5, {'source': 'lvnl', 'action': 'take'}, {'data': tempfile.mkdtemp(dir=td), 'today': TODAY}, Opener(Site()))
        c.eq((cancelled['ok'], cancelled.get('cancelled')), (False, True), 'a cancellation answers { ok: false, cancelled: true }', what='cancelled')
    c.eq((sorted(sites.PACKAGES), sorted(h for h in sources.HOSTS if h in ('www.lvnl.nl', 'eaip.lvnl.nl', 'aim.eans.ee', 'eaip.eans.ee', 'www.austrocontrol.at'))), (['aim.eans.ee', 'www.lvnl.nl'], ['aim.eans.ee', 'eaip.eans.ee', 'eaip.lvnl.nl', 'www.lvnl.nl']), 'the table of the packages and the closed list of the hosts hold the hosts of the decisions (LVNL with its second host, EANS) and not Austria', what='hosts')
    c.eq(({h: sources.HOSTS[h] for h in ('www.lvnl.nl', 'eaip.lvnl.nl', 'aim.eans.ee')}, [(r['source'], r['file_host']) for r in sites.PACKAGES.values()], all(r['max_bytes'] <= P.CEILING for r in sites.PACKAGES.values()), P.CEILING), ({'www.lvnl.nl': 'LVNL', 'eaip.lvnl.nl': 'LVNL', 'aim.eans.ee': 'EANS'}, [('lvnl', 'eaip.lvnl.nl'), ('eans', 'aim.eans.ee')], True, 1024 ** 3), 'each host is registered for its publisher, the files are on the host of the same publisher, no row is over the constant of the code', what='registered')
    profiles = sources.load()
    c.eq([(profiles[s]['intake'], profiles[s]['host'], sources.hand_of(profiles[s]['intake'])) for s in ('lvnl', 'eans')], [(['fetch', 'deposit-package'], 'www.lvnl.nl', 'fallback'), (['fetch', 'deposit-package'], 'eaip.eans.ee', 'fallback')], 'the profiles take the site first, with the deposit of the package as the way out of every refusal', what='profiles')
    launch = (ROOT / 'tools' / 'launch.py').read_text(encoding='utf-8')
    fetch = (ROOT / 'tools' / 'aero_fetch.py').read_text(encoding='utf-8')
    c.eq((any(w in launch for w in ('base_package', 'package_fetch', '_range_get', 'PackageOpener')), 'package' in __import__('inspect').getsource(__import__('aero_fetch').fetch), 'aero_fetch.fetch' in fetch), (False, False, False), 'no route of the launcher names the verb or its opener, and the provider list of « Mettre à jour » does not take a package (`aero_fetch` has no provider for it)', what='no route')
    import aero_fetch as AF
    seen = []

    class Resp:
        def __init__(self, status, body, headers):
            self.status, self._body, self.headers = status, io.BytesIO(body), headers
            self.reads = 0

        def read(self, n=-1):
            self.reads += 1
            return self._body.read(n)

        def getcode(self):
            return self.status

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    last = []

    def opener(request, timeout, quiet):
        seen.append((request.full_url, dict(request.header_items()), timeout))
        r = Resp(*last[0])
        last.append(r)
        return r
    with patch.object(AF, '_open', opener):
        last[:] = [(206, b'x', {'Content-Range': 'bytes 0-0/10'})]
        out = AF._range_get('https://eaip.lvnl.nl/download/a.zip', 0, 0)
        last[:] = [(200, b'whole package', {})]
        out2 = AF._range_get('https://eaip.lvnl.nl/download/a.zip', 0, 0)
        reads = last[1].reads
        last[:] = [(206, b'xxxxxxxx', {'Content-Range': 'bytes 0-1/10'})]
        try:
            AF._range_get('https://eaip.lvnl.nl/download/a.zip', 0, 1)
            why = 'accepted'
        except P.SiteError as e:
            why = e.reason
    with patch.object(AF, '_open', opener), patch.object(AF.time, 'monotonic', side_effect=[0, 1000, 1000, 1000]):
        last[:] = [(206, b'x' * 40, {'Content-Range': 'bytes 0-39/100'})]
        try:
            AF._range_get('https://eaip.lvnl.nl/download/a.zip', 0, 39)
            slow = 'accepted'
        except AF.TooSlow:
            slow = 'too-slow'
    c.eq(slow, 'too-slow', 'a body that trickles in past the wall deadline of a block (180 s, whatever the timeout of each read of the socket) is stopped: the cancellation and the deadline of the capture cannot be held by a slow server', what='wall')
    c.eq((out, out2, reads, why, seen[0][1], seen[0][2] == AF.TIMEOUT), ((206, 'bytes 0-0/10', b'x'), (200, None, b''), 0, 'too-large', {'User-agent': AF.UA['User-Agent'], 'Range': 'bytes=0-0'}, True), 'the opener sends the user agent and the Range header and nothing else (no cookie, no Referer); a 200 is closed with its body NEVER read; a body longer than the block asked is stopped', what='opener')


class _Fanout:
    """An opener for two sites: the packages of the Netherlands (the made-up `lvnl`) and of Estonia (the page of EANS answers an HTTP code), every request of every site noted."""

    def __init__(self, nl, ee=None):
        self.nl, self.ee = nl, ee

    def _site(self, url):
        return self.ee if 'eans.ee' in url and self.ee is not None else self.nl

    def page(self, url, limit):
        return self._site(url).get_page(url, limit)

    def range(self, url, first, last):
        return self._site(url).get_range(url, first, last)


@case('K1694', 'SOG-0746 lot E, amended on the word of the user (11 Dec 2026), the PLAN of « Mettre à jour »: `package_run.plan` says, before anything is taken, for each source of the zones asked that takes its complete package from a site, the edition, the weight and the TRUE number of requests (two: the page and one Range; one when the edition is installed), with one state each (to-take, installed, unannounced, too-large, no-space, unavailable); nothing is taken nor written, a site that fails is its own row and the others go on, a zone without such a source costs no request',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0746 amended (the user, 11 Dec 2026: « zip: yes, you may download automatically »; SPEC « The steps of a State »): « Mettre à jour ANNONCE, avant de partir, ce qu\'il va prendre et son poids » — made-up site, no request leaves for LVNL or EANS')
def k1694(c):
    _tools()
    from unittest.mock import patch
    from aip import package_fetch as P, package_run as R
    usage = type('U', (), {'total': 10 ** 12, 'used': 0, 'free': 10 ** 11})

    def plan(zones, nl, ee=None, today=TODAY, data=None, free=None):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, patch.object(P.shutil, 'disk_usage', return_value=type('U', (), {'total': 10 ** 12, 'used': 0, 'free': free if free is not None else 10 ** 11})):
            return R.plan(data or td, zones, _Fanout(nl, ee), today)
    site = Site()
    out = plan(['nl'], site)
    row = out['sources'][0]
    c.eq((len(out['sources']), row['source'], row['zone'], row['host'], row['state'], row['edition'], row['name'], row['size'] == len(site.body), row['requests'], out['requests'], out['bytes'] == len(site.body), [x[0] for x in site.calls]),
         (1, 'lvnl', 'nl', 'www.lvnl.nl', 'to-take', '2026-11-26', CURRENT, True, 2, 2, True, ['page', 'range']), 'one row for the Netherlands: the edition, the weight, two requests, said so; the total says the same', what='to-take')
    c.eq((row['free'], row['max']), (10 ** 11, 1024 ** 3), 'the row says the free room and the ceiling, so that a package that is not taken can say why with the figures', what='figures')
    c.eq(plan(['be', 'fr'], Site())['sources'], [], 'a zone whose sources take no package from a site costs nothing and says nothing', what='no source')
    nothing = Site()
    plan(['be'], nothing)
    c.eq(nothing.calls, [], 'no request is made for a zone without such a source', what='no request')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        zone = Path(td) / 'sia' / 'zones' / 'nl'
        zone.mkdir(parents=True)
        (zone / 'lvnl_nl_enr_20261126_20261127.geojson').write_text('{}', encoding='utf-8')
        known = Site()
        got = plan(['nl'], known, data=td)
        c.eq((got['sources'][0]['state'], got['sources'][0]['requests'], got['requests'], got['bytes'], [x[0] for x in known.calls]), ('installed', 1, 1, 0, ['page']), 'an edition already installed: ONE request (the page), nothing to take, no weight added', what='installed')
    c.eq([plan(['nl'], Site(announce=False))['sources'][0]['state'], plan(['nl'], Site(), free=1000)['sources'][0]['state']], ['unannounced', 'no-space'], 'a weight that the publisher does not announce, a disk without room: said, not taken', what='states')
    with patch.dict(P.sites.PACKAGES['www.lvnl.nl'], {'max_bytes': 100}):
        big = plan(['nl'], Site())
    c.eq((big['sources'][0]['state'], big['bytes']), ('too-large', 0), 'a package over the bound of its row: said, and not counted in the weight to take', what='too large')
    both = plan(['nl', 'ee'], Site(), ee=Site(fail={'page': 503}))
    c.eq([(r['source'], r['state'], r.get('reason')) for r in both['sources']], [('eans', 'unavailable', 'network'), ('lvnl', 'to-take', None)], 'a site that does not answer is its own row (unavailable, with the reason) and the others go on; the rows are by source', what='one fails')


@case('K1695', 'SOG-0746 lot E, amended (11 Dec 2026), the RUN of « Mettre à jour »: `package_run.run` takes ONLY the sources that the page showed (`wanted`), one after the other, with the controls of `take` redone (weight, room, one request at a time); it installs like a package that the user drops, says `unchanged` for an installed edition, `failed` with its reason for a refusal and goes on, stops the rest as `not-attempted` on a cancellation or an interrupted merge, and takes nothing for an empty `wanted` or for a source that takes no package from a site',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0746 amended (the user, 11 Dec 2026): « dans « Mettre à jour », qui reste SON geste ; jamais en tâche de fond ; toutes les bornes de SOG-0746 restent » — made-up site, the ordinary writer, a temporary data folder')
def k1695(c):
    _tools()
    from unittest.mock import patch
    from aip import package_fetch as P, package_run as R
    usage = type('U', (), {'total': 10 ** 12, 'used': 0, 'free': 10 ** 11})

    def run(data, wanted, nl, zones=('nl',), cancelled=None, merge=None, ee=None):
        with patch.object(P.shutil, 'disk_usage', return_value=usage), patch.object(P, 'BLOCK', 700):
            return R.run(data, set(zones), wanted if isinstance(wanted, dict) else {w: '2026-11-26' for w in wanted}, _Fanout(nl, ee), TODAY, cancelled=cancelled, merge_pending=merge)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        idle = Site()
        c.eq((run(td, [], idle), idle.calls, _tree(td)), ({'results': [], 'stopped': None}, [], []), 'an empty `wanted` takes nothing and asks nothing: an update that was not shown the plan takes no package', what='empty')
        c.eq((run(td, ['sia', 'airnav'], idle)['results'], idle.calls), ([], []), 'a source that is not a package of a site (or not of the zones asked) is ignored: no request', what='not a package')
        site = Site()
        out = run(td, ['lvnl'], site)
        r = out['results'][0]
        c.eq((out['stopped'], len(out['results']), r['source'], r['zone'], r['state'], r.get('edition'), r['answer'].get('ok'), r['answer'].get('points')), (None, 1, 'lvnl', 'nl', 'taken', '2026-11-26', True, 3), 'the package that was shown is taken and installed like a package that the user drops (three points)', what='taken')
        c.eq(len([x for x in site.calls if x[0] == 'range']) > 2 and all(x[0] in ('page', 'range') for x in site.calls), True, 'the blocks are taken by ranges, one request at a time', what='blocks')
        again = Site()
        c.eq(run(td, ['lvnl'], again)['results'], [{'source': 'lvnl', 'zone': 'nl', 'state': 'unchanged'}], 'the same edition again: unchanged, nothing taken twice', what='unchanged')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        moved = Site()
        c.eq(([(x['state'], x.get('reason')) for x in run(td, {'lvnl': '2026-10-29'}, moved)['results']], [x[0] for x in moved.calls], _tree(td)), ([('failed', 'changed')], ['page', 'range'], []), 'the publisher has published another edition than the one the plan announced: nothing is taken (only the two requests of the controls), the reason is `changed`', what='changed edition')
        down = run(td, ['lvnl'], Site(fail={3: 403}))['results'][0]
        c.eq((down['state'], down['reason'], 'answer' in down, _tree(td)), ('failed', 'refused', False, []), 'a refusal of the publisher is a failed row with its reason, never worked around, and nothing is installed', what='refused')
        with patch.dict(P.sites.PACKAGES['www.lvnl.nl'], {'max_bytes': 100}):
            heavy = run(td, ['lvnl'], Site())['results'][0]
        c.eq((heavy['state'], heavy['reason']), ('failed', 'too-large'), 'the controls of the take are redone: a package over the bound is not taken', what='too large')
        n = [0]

        def cancel():
            n[0] += 1
            return n[0] > 1
        cut = run(td, ['lvnl'], Site(), cancelled=cancel)
        c.eq((cut['stopped'], [(x['source'], x['state']) for x in cut['results']], _tree(td)), ('cancelled', [('lvnl', 'not-attempted')], []), 'a cancellation between two blocks stops the package: it is not attempted and nothing is half installed', what='cancel')
        first = run(td, ['eans', 'lvnl'], Site(), zones=('nl', 'ee'), cancelled=lambda: True, ee=Site())
        c.eq((first['stopped'], [(x['source'], x['state']) for x in first['results']]), ('cancelled', [('eans', 'not-attempted'), ('lvnl', 'not-attempted')]), 'a cancellation before the start: every source is not attempted, none is asked', what='cancel first')
        waiting = Site()
        held = run(td, ['lvnl'], waiting, merge=lambda: 'waiting')
        c.eq((held['stopped'], held['results'], waiting.calls), ('merge-pending', [{'source': 'lvnl', 'zone': 'nl', 'state': 'not-attempted'}], []), 'while a merge waits nothing is asked of the publisher', what='merge')
    # five invented package sources: the filter comes BEFORE the cut, and a plan stops when four are to be taken (the fifth, and the sources installed meanwhile, come at the next update)
    ids = ['pk%d' % i for i in range(1, 6)]
    profs = {i: {'id': i, 'zone': 'nl', 'host': i + '.example.org', 'intake': ['fetch', 'deposit-package']} for i in ids}
    state = {}

    def fake_find(profile, opener, data, today=None):
        st = state.get(profile['id'], 'to-take')
        cur = {'edition': '2026-11-26', 'name': 'x.zip', 'size': 1000, 'installed': st == 'installed', 'over': False, 'ok': True}
        return {'current': cur, 'space': True, 'requests': 1 if st == 'installed' else 2, 'free': 10 ** 10, 'max': 1024 ** 3}
    taken = []

    def fake_take(profile, opener, data, today=None, edition=None, **kw):
        taken.append((profile['id'], edition))
        return 200, {'ok': True}, {'current': {'edition': edition}}
    with patch.object(R.sources, 'load', return_value=profs), patch.object(R.sites, 'package_of', side_effect=lambda h: {'source': h.split('.')[0]}), patch.object(P, 'find', side_effect=fake_find), patch.object(P, 'take', side_effect=fake_take):
        c.eq(([p['id'] for p in R.candidates({'nl'}, only={'pk5'})], [p['id'] for p in R.candidates({'nl'})]), (['pk5'], ids), 'the filter comes BEFORE the cut: the fifth source asked for is a candidate (the cut came first and it was never taken)', what='filter first')
        first = R.plan('d', {'nl'}, None)
        c.eq(([x['source'] for x in first['sources']], first['requests']), (ids[:4], 8), 'a plan stops when four packages are to be taken: the fifth is not looked at', what='plan cap')
        state['pk1'] = 'installed'
        second = R.plan('d', {'nl'}, None)
        c.eq(([(x['source'], x['state']) for x in second['sources']], second['requests']), ([('pk1', 'installed')] + [(i, 'to-take') for i in ids[1:]], 9), 'the source installed meanwhile costs one request and takes no place among the four: the fifth comes at this update', what='next update')
        done = R.run('d', {'nl'}, {i: '2026-11-26' for i in ids[1:]}, None, TODAY)
        c.eq((sorted(taken), [x['state'] for x in done['results']]), ([(i, '2026-11-26') for i in ids[1:]], ['taken'] * 4), 'the run takes the sources it is given, with the edition that the plan announced', what='run edition')


@case('K1696', 'SOG-0746 lot E, amended (11 Dec 2026), the WIRING of the package in « Mettre à jour »: `base/update` takes `packages` (at most four { source, edition }, each source once) and `base/package-plan { zones }` (a writer job like `find`, nothing else); the sub-phase takes ONLY the sources of `packages`, an update without `packages` (or without `fetch`) asks nothing of any publisher, the ceilings agree (the module and the verb), the reason of a refusal of the arguments is said',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0746 amended (the user, 11 Dec 2026; the ergonomist: the announce then the gesture) — made-up site; the answers of base/update are read from a made-up job')
def k1696(c):
    import importlib
    _tools()
    import regen_jobs
    from aip import package_run as R
    V = importlib.import_module('regen.base_package')
    S = importlib.import_module('regen.base_state')
    failed = [] if ('base', 'package-plan') in regen_jobs.REGISTRY else regen_jobs.load_verbs()
    key = ('base', 'package-plan')
    c.ok(failed == [] and key in regen_jobs.REGISTRY and V.VERBS[key][1] is V.check_plan, str(failed), 'the launcher loads the verb of the plan with the others')
    c.ok(key not in regen_jobs.READ_ONLY and key not in regen_jobs.PARALLEL, '', 'a writer job like `find`: the plan speaks to the publisher, it never goes beside another job')
    c.eq(([V.check_plan({'zones': z}) for z in (['nl'], ['ee', 'nl', 'nl'])], [V.check_plan(x) for x in (None, {}, {'zones': []}, {'zones': ['nl'], 'url': 'x'}, {'zones': ['../x']}, {'zones': [3]}, {'zones': 'nl'}, {'zones': ['nl'] * 61}, {'zones': ['NL']})]),
         ([{'zones': ['nl']}, {'zones': ['ee', 'nl']}], [None] * 9), 'the plan takes { zones } and nothing else: no address, no source, no path', what='plan args')
    good = {'source': 'lvnl', 'action': 'take', 'edition': '2026-11-26'}
    c.eq(([V.check(good), V.check({**good, 'action': 'find'}), V.check({**good, 'edition': 'x'}), V.check({**good, 'edition': 3}), V.check({**good, 'url': 'x'})], V.check({'source': 'lvnl', 'action': 'take'})),
         ([good, None, None, None, None], {'source': 'lvnl', 'action': 'take'}), '`base/package` takes the `edition` of the plan for `take` only, a date and nothing else; without it the gesture of the card is as it was', what='package edition')
    ok = {'zones': ['nl']}
    c.eq((S.check_update({**ok, 'packages': [{'source': 'lvnl', 'edition': '2026-11-26'}]}), S.check_update(ok)['packages'], [S.check_update({**ok, 'packages': p}) for p in ('lvnl', ['lvnl'], [{'source': 'lvnl'}], [{'source': 'lvnl', 'edition': 'x'}], [{'source': 'lvnl', 'edition': '2026-11-26', 'url': 'x'}], [{'source': '../x', 'edition': '2026-11-26'}], [{'source': 'lvnl', 'edition': '2026-11-26'}] * 2, [{'source': 'a%d' % i, 'edition': '2026-11-26'} for i in range(5)])]),
         ({'zones': ['nl'], 'personal': [], 'fetch': True, 'packages': [{'source': 'lvnl', 'edition': '2026-11-26'}]}, [], [None] * 8), '`packages`: a list of at most four { source, edition } (the edition that the plan announced), each source once; absent, it is empty', what='update args')
    c.eq(R.MAX_PACKAGES, S.MAX_PACKAGES, 'the ceiling of the packages of an update is the same in the module and in the check of the arguments', what='ceiling')
    c.eq((S.explain('update')({**ok, 'packages': 'lvnl'})['field'], S.explain('update')({**ok, 'packages': [{'source': 'a%d' % i, 'edition': '2026-11-26'} for i in range(5)]})['reason']), ('packages', 'bad-field'), 'the refusal of the arguments says which field, in its code', what='explain')

    class Job:
        def __init__(self, cancelled=False):
            self.data, self.logs, self.steps = {}, [], []
            self._c = cancelled

        def cancelled(self):
            return self._c

        def log(self, *a):
            self.logs.append(a)

        def step(self, *a):
            self.steps.append(a)
    from unittest.mock import patch
    from aip import package_fetch as P
    usage = type('U', (), {'total': 10 ** 12, 'used': 0, 'free': 10 ** 11})
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, patch.object(P.shutil, 'disk_usage', return_value=usage), patch.object(P, 'BLOCK', 700):
        site = Site()
        ctx = {'data': td, 'today': TODAY, 'package_opener': Opener(site)}
        none = V.phase(Job(), {'zones': ['nl'], 'packages': []}, ctx)
        c.eq((none, site.calls), ({'results': [], 'stopped': None}, []), 'without `packages` the sub-phase asks nothing of any publisher', what='none')
        plan = V.plan_run(Job(), {'zones': ['nl']}, ctx)
        c.eq((plan['ok'], plan['requests'], [x['state'] for x in plan['sources']], _tree(td)), (True, 2, ['to-take'], []), 'the plan verb says what would be taken and writes nothing', what='plan')
        done = V.phase(Job(), {'zones': ['nl'], 'packages': [{'source': 'lvnl', 'edition': '2026-11-26'}]}, ctx)
        c.eq((done['stopped'], [(x['source'], x['state']) for x in done['results']]), (None, [('lvnl', 'taken')]), 'the sub-phase takes the source of `packages`', what='phase')
        with patch('regen_jobs.merge_pending', return_value='waiting'):
            site2 = Site()
            held = V.phase(Job(), {'zones': ['nl'], 'packages': [{'source': 'lvnl', 'edition': '2026-11-26'}]}, {**ctx, 'package_opener': Opener(site2)})
        c.eq((held, site2.calls), ({'results': [], 'stopped': 'merge-pending'}, []), 'an interrupted merge: nothing is asked', what='merge')
    # the whole update, with the fetch and the build of the launcher replaced by nothing (never a request, never a browser): the package comes after the fetch and before the status, only with `packages`
    import types
    orig = regen_jobs.REGISTRY[('base', 'fetch')]
    nofetch = types.FunctionType((lambda job, a, ctx: {'ok': True}).__code__, orig[0].__globals__)      # the names of the verb stay (the update reads them), its body asks nobody
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, patch.object(P.shutil, 'disk_usage', return_value=usage), patch.object(P, 'BLOCK', 700),             patch.dict(regen_jobs.REGISTRY, {('base', 'fetch'): (nofetch, orig[1])}):
        site = Site()
        ctx = {'data': td, 'today': TODAY, 'package_opener': Opener(site), 'build': lambda job, a, ctx: {'ok': True, 'built': [], 'failed': []}}
        without = S.update(Job(), S.check_update({'zones': ['nl']}), ctx)
        c.eq(('package' in without, site.calls), (False, []), 'an update without `packages` takes nothing and asks nothing of any publisher', what='update without')
        job = Job()
        res = S.update(job, S.check_update({'zones': ['nl'], 'packages': [{'source': 'lvnl', 'edition': '2026-11-26'}]}), ctx)
        c.eq(([(x['source'], x['state']) for x in res['package']['results']], job.data.get('phase'), [x[0] for x in site.calls][:2]), ([('lvnl', 'taken')], 'done', ['page', 'range']), 'the update takes the package that the page showed, between the fetch and the status', what='update with')
        off = S.update(Job(), S.check_update({'zones': ['nl'], 'packages': [{'source': 'lvnl', 'edition': '2026-11-26'}], 'fetch': False}), {**ctx, 'package_opener': Opener(Site())})
        c.eq('package' in off, False, 'without the fetch phase there is no package either: the same rule as the EAD', what='fetch off')
