"""Area K - the capture of an eAIP from the site of its publisher, through a profile (SOG-0744, lot C, decision of the ergonomist of 1 Dec 2026: read only, closed list of hosts, ONE request at a time, a refusal stops and is said).

No session reads these hosts for real: every case gives `aip.site_fetch.acquire` a MADE-UP site (a function `get(url, limit) -> (body, final_url)` that answers from a table of invented pages and notes the order of the requests). The first real capture is the gesture of the user in Données.

Rules covered
  * K765 the current issue is read on the page of the editions: only a link of the list of the CURRENT issue, on the host of the profile, in https, without credentials or query, whose path is the one of a base of this site, not after the day; the next and the expired issues are never taken.
  * K766 the capture end to end: the page of the editions, then each member of the profile, ONE request at a time and in the order of the profile; the edition printed on the cover is the one of the link; a 403, a 429 or a page of protection STOPS the capture at that request (never asked again), a redirect elsewhere, a page too large, a page that is not text are refused with their reason.
  * K767 the closed tables: the three hosts of the lot C are in the list with their publisher, a link is followed only on the host of the profile, the table of the sites holds only hosts of the list, a profile that is not read from a site is refused.
"""
import datetime
import sys
import urllib.error
import urllib.parse

from lib import ROOT, case

BASE = 'https://ais.lgs.lv/eAIPfiles/2026_012_26-NOV-2026/data/2026-11-26/html/'
HOME = 'https://ais.lgs.lv/aiseaip'


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)


def home_page(current=None, extra=''):
    """The page of the editions as the site draws it: the current issue, the next ones, the expired ones (invented paths)."""
    current = current or '/eAIPfiles/2026_012_26-NOV-2026/data/2026-11-26/html/index.html'
    return ('<h1>eAIP Latvia</h1><div>CURRENT ISSUE:</div><ul><li><a href="' + current + '">26 NOV 2026</a></li></ul>' + extra
            + '<div>NEXT ISSUES:</div><ul><li><a href="/eAIPfiles/2026_013_24-DEC-2026/data/2026-12-24/html/index.html">24 DEC 2026</a></li></ul>'
            + '<div>Expired Issues</div><ul><li><a href="/eAIPfiles/2026_011_29-OCT-2026/data/2026-10-29/html/index.html">29 OCT 2026</a></li></ul>')


def pages():
    """The invented members of the profile `lgs`: cover, GEN, ENR 4.4 and ENR 3.2 (one route, two legs of one nautical mile at 58 N)."""
    rows = [('AXOPA', '580000N 0250000E'), ('AXOPB', '580100N 0250000E'), ('AXOPC', '580200N 0250000E')]
    cover = '<h1>eAIP Latvia</h1><p>Latvijas Gaisa Satiksme</p><p>Effective date : 26 NOV 2026</p><p>AIP AMDT 012/2026</p>'
    points = '<h2>ENR 4.4</h2><table class="ENR-table">' + ''.join('<tr><td>' + n + '</td><td>' + p + '</td><td>Z901</td><td></td></tr>' for n, p in rows) + '</table>'
    routes = '<h2>ENR 3.2</h2><table class="ENR-table"><tr class="Table-row-type-4"><td>Z901(RNAV 5)</td></tr>'
    for i, (name, pos) in enumerate(rows):
        routes += '<tr class="Table-row-type-2"><td>▲</td><td>FIR BDRY(' + name + ') ' + pos + '</td><td>LEP 247º 62.1 NM 100 FT</td></tr>'
        if i < 2:
            routes += '<tr class="Table-row-type-3"><td></td><td></td><td>1.0 NM</td><td>FL195 3500 FT AMSL</td><td>↓</td><td>↑</td><td>invented</td></tr>'
    routes += '</table>'
    return {'eAIP/EV-cover-en-GB.html': cover, 'eAIP/EV-GEN-0.1-en-GB.html': '<p>Latvijas Gaisa Satiksme national publisher.</p>', 'eAIP/EV-ENR-4.4-en-GB.html': points, 'eAIP/EV-ENR-3.2-en-GB.html': routes + '</body>'}


class Site:
    """A made-up site: `get` answers from a table, notes each request in order, and can be told to fail on an address."""

    def __init__(self, **change):
        self.table = {HOME: home_page(), **{BASE + name: text for name, text in pages().items()}}
        self.table.update(change)
        self.calls, self.fail, self.redirect = [], {}, {}

    def get(self, url, limit):
        self.calls.append(url)
        if url in self.fail:
            raise urllib.error.HTTPError(url, self.fail[url], 'refused', {}, None)
        if url not in self.table:
            raise urllib.error.HTTPError(url, 404, 'not found', {}, None)
        body = self.table[url]
        body = body if isinstance(body, bytes) else body.encode('utf-8')
        return body, self.redirect.get(url, url)


PROFILE = {'id': 'lgs', 'zone': 'lv', 'kind': 'enr', 'publisher': 'Latvijas Gaisa Satiksme', 'country': 'Latvia', 'contents': ['points', 'airways'], 'rank': 'primary', 'cadence': 'airac', 'licence': 'personal', 'intake': ['fetch'], 'host': 'ais.lgs.lv',
           'members': {'cover': 'eAIP/EV-cover-en-GB.html', 'gen': 'eAIP/EV-GEN-0.1-en-GB.html', 'points': 'eAIP/EV-ENR-4.4-en-GB.html', 'routes': ['eAIP/EV-ENR-3.2-en-GB.html']},
           'file': 'lgs_lv_enr_{effective}.geojson', 'reader': 'annex_package',
           'layout': {'parts': ['3.2'], 'bounds': [53, 60, 18, 31], 'headingRow': 4, 'inline': True, 'trueTracks': False, 'directionMode': 'arrows-by-series', 'directionLabels': ['odd', 'even'], 'directionColumns': [4, 5]},
           'cases': ['K765', 'K766', 'K767']}      # the profile of Latvia, as it will be written when the capture is wired to the verb of the launcher (the next commit of the lot): here a profile of the case, valid against the schema


def _profile():
    return PROFILE


def _stop(site, today=datetime.date(2026, 11, 29)):
    _tools()
    from aip import common, site_fetch
    try:
        site_fetch.acquire(_profile(), site.get, today)
        return 'accepted'
    except site_fetch.SiteError as e:
        return 'site:' + e.reason
    except common.Refusal as e:
        return 'reader:' + e.reason


@case('K765', 'Source profiles, SOG-0744 lot C, Latvia (1): the CURRENT issue is read on the page of the editions — only a link of the list of the current issue, on the host of the profile, in https, without credentials or query, whose path is the one of a base of this site, not after the day; the next and the expired issues are never taken, a link of another host or another path is passed over',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0744 (the ergonomist, 1 Dec 2026, host by host): read only, a link followed only on the SAME host; the patterns of the sites are code in `aip/sites.py`, never a field of a profile; invented page, nothing read for real')
def k765(c):
    _tools()
    from aip import site_fetch
    p = _profile()
    day = datetime.date(2026, 11, 29)

    def found(page, today=day):
        try:
            return site_fetch.discover(p, page, today)
        except site_fetch.SiteError as e:
            return 'site:' + e.reason
    c.eq(found(home_page()), ('2026-11-26', BASE), 'the issue in force is the first link of the list « CURRENT ISSUE » that fits the base of the site: the next one (24 Dec) and the expired one (29 Oct) are not taken', what='current')
    hostile = {
        'another host': home_page('https://evil.example.org/eAIPfiles/2026_012_26-NOV-2026/data/2026-11-26/html/index.html'),
        'http': home_page('http://ais.lgs.lv/eAIPfiles/2026_012_26-NOV-2026/data/2026-11-26/html/index.html'),
        'credentials': home_page('https://user:pass@ais.lgs.lv/eAIPfiles/2026_012_26-NOV-2026/data/2026-11-26/html/index.html'),
        'a query': home_page('/eAIPfiles/2026_012_26-NOV-2026/data/2026-11-26/html/index.html?go=1'),
        'another path': home_page('/elsewhere/2026-11-26/html/index.html'),
        'another file': home_page('/eAIPfiles/2026_012_26-NOV-2026/data/2026-11-26/html/other.html'),
        'a climbing path': home_page('/eAIPfiles/2026_012_26-NOV-2026/data/2026-11-26/html/../../x/index.html'),
        'an impossible day': home_page('/eAIPfiles/2026_012_26-NOV-2026/data/2026-02-31/html/index.html'),
    }
    c.eq({k: found(v) for k, v in hostile.items()}, {k: 'site:changed' for k in hostile}, 'a link of another host, a clear http, credentials, a query, another path or another file, a path that climbs, an impossible day: the current issue is not found', what='hostile')
    import time
    t0 = time.monotonic()
    slow = (found('<div>CURRENT ISSUE:</div>' + '<a ' * 300000), found(home_page(extra='<a ' * 300000)))
    c.eq((slow, time.monotonic() - t0 < 5), (('site:changed', ('2026-11-26', BASE)), True), 'a page of 2 MB made of `<a ` that never close is read in linear time (the list of the links is bounded, the scan never starts again at each tag): refused when it holds no link, and the link of the current issue is still found when the junk follows it; quickly', what='linear')
    c.eq((found(home_page(), datetime.date(2026, 11, 20)), found('<h1>no list here</h1>')), ('site:changed', 'site:changed'), 'an issue that is not yet in force at the day (a link dated after it) and a page with no list of the current issue are refused', what='not current')
    c.eq(found(home_page('\\eAIPfiles\\2026_012_26-NOV-2026\\data\\2026-11-26\\html\\index.html')), ('2026-11-26', BASE), 'a path written with backslashes (the site\'s own habit) is read as slashes, nothing more', what='backslash')


@case('K766', 'Source profiles, SOG-0744 lot C, Latvia (2): the capture end to end — the page of the editions, then each member of the profile ONE AT A TIME in the order of the profile; the edition of the cover is the one of the link; a 403, a 429 or a page of protection STOPS the capture at that request, never asked again; a redirect elsewhere, a page too large, a page that is not text are refused with their reason',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0744 (the ergonomist, 1 Dec 2026): « une requête à la fois, jamais en parallèle ; un refus arrête la prise et il est dit ; jamais contourné, jamais retenté sous un autre nom de client » — made-up site, the order of the requests is noted')
def k766(c):
    _tools()
    from aip import site_fetch
    site = Site()
    g, n_points, n_legs, info, (eff, dep), proof = site_fetch.acquire(_profile(), site.get, datetime.date(2026, 11, 29))
    c.eq((n_points, n_legs, str(eff), str(dep), info['latest'], proof['edition'], proof['base']), (3, 2, '2026-11-26', '2026-11-29', {'date': '2026-11-26', 'amdt': '012/2026'}, '2026-11-26', BASE), 'three points, two legs, the edition of the link and of the cover', what='result')
    c.eq(site.calls, [HOME] + [BASE + n for n in ('eAIP/EV-cover-en-GB.html', 'eAIP/EV-GEN-0.1-en-GB.html', 'eAIP/EV-ENR-4.4-en-GB.html', 'eAIP/EV-ENR-3.2-en-GB.html')], 'the page of the editions first, then the members in the order of the profile, each ONCE, one after the other', what='order')
    c.eq(([f['key'] for f in proof['files']], g['packageEditionVerified'], g['editionVerified'], len(g['captureSha256'])), (['history', 'cover', 'gen', 'points', 'routes_0'], True, False, 64), 'the proof lists what was read (the page of the editions is not part of the fingerprint: it carries tokens of session), the edition is the printed one, never the one « in force at the publisher »', what='proof')
    legs = [f['properties'] for f in g['features'] if f['properties']['sog'] == 'airway']
    c.eq(([x['nm'] for x in legs], [x['dir'] for x in legs], [x['trueTracks'] for x in legs]), ([1.0, 1.0], ['FB', 'FB'], [[], []]), 'the reader of the family: the legs, the direction from the two series columns, no true track for this State', what='legs')
    refused = {}
    for code in (403, 429):
        s = Site()
        s.fail[BASE + 'eAIP/EV-ENR-4.4-en-GB.html'] = code
        refused[code] = (_stop(s), s.calls.count(BASE + 'eAIP/EV-ENR-4.4-en-GB.html'), len(s.calls))
    c.eq(refused, {403: ('site:refused', 1, 4), 429: ('site:refused', 1, 4)}, 'a 403 or a 429 on the third page: the capture stops there, the page is asked ONCE, the fourth is never asked', what='refused')
    s = Site()
    s.table[BASE + 'eAIP/EV-GEN-0.1-en-GB.html'] = '<html><title>Just a moment...</title>Enable JavaScript and cookies to continue</html>'
    c.eq((_stop(s), len(s.calls)), ('site:refused', 3), 'a page of protection in place of a page of the AIP stops the capture: nothing is asked after it', what='protection')
    s = Site()
    s.fail[HOME] = 403
    c.eq((_stop(s), s.calls), ('site:refused', [HOME]), 'the site that refuses the page of the editions: one request, said', what='home refused')
    other = {}
    s = Site()
    s.redirect[BASE + 'eAIP/EV-ENR-4.4-en-GB.html'] = BASE + 'eAIP/elsewhere.html'
    other['redirected away'] = _stop(s)
    s = Site()
    s.redirect[BASE + 'eAIP/EV-cover-en-GB.html'] = 'https://evil.example.org/eAIPfiles/2026_012_26-NOV-2026/data/2026-11-26/html/eAIP/EV-cover-en-GB.html'
    other['another host'] = _stop(s)
    s = Site()
    s.table[BASE + 'eAIP/EV-ENR-3.2-en-GB.html'] = b'\xff\xfe not utf-8'
    other['not text'] = _stop(s)
    s = Site()
    s.table[BASE + 'eAIP/EV-cover-en-GB.html'] = pages()['eAIP/EV-cover-en-GB.html'].replace('26 NOV 2026', '24 DEC 2026').replace('012/2026', '013/2026')
    other['cover of another edition'] = _stop(s)
    s = Site()
    s.table[BASE + 'eAIP/EV-cover-en-GB.html'] = pages()['eAIP/EV-cover-en-GB.html'].replace('Latvia', 'Elsewhere')
    other['cover of another State'] = _stop(s)
    s = Site()
    s.fail[BASE + 'eAIP/EV-ENR-3.2-en-GB.html'] = 500
    other['server error'] = _stop(s)
    c.eq(other, {'redirected away': 'site:changed', 'another host': 'site:changed', 'not text': 'site:changed', 'cover of another edition': 'site:changed', 'cover of another State': 'reader:not-enr', 'server error': 'site:network'},
         'a redirect to another path or another host, a page that is not text, a cover of another edition than the link are « changed »; a cover of another State is the refusal of the reader; a server error is « network »: each with its reason', what='others')
    small = site_fetch.MAX_PAGE
    site_fetch.MAX_PAGE = 100
    try:
        c.eq(_stop(Site()), 'site:too-large', 'a page larger than the bound is refused', what='too large')
    finally:
        site_fetch.MAX_PAGE = small


@case('K767', 'Source profiles, SOG-0744 lot C (3): the closed tables — the three hosts of the lot (Avinor, Fintraffic, Latvijas Gaisa Satiksme) are in the list of the hosts with their publisher, a link is followed only on the host of the profile, the table of the sites holds only hosts of the list, a profile that is not read from a site (a deposit, another host, a reader of another contract) is refused by the capture',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0744 (the ergonomist, 1 Dec 2026, host by host): « HOSTS fermé, `may_follow` sur le même hôte seulement » — the table of the sites is code, a host that is not in both tables is read by nobody')
def k767(c):
    _tools()
    import json
    from aip import schema, site_fetch, sites, sources
    sch = json.loads((ROOT / 'frame' / 'aerodb' / 'sources' / 'schema.json').read_text(encoding='utf-8'))
    c.eq(schema.errors(PROFILE, sch), [], 'the profile of Latvia (a fetch, its host, its members, its layout) is valid against the schema', what='profile')
    c.eq({h: sources.HOSTS[h] for h in ('aim-prod.avinor.no', 'www.ais.fi', 'ais.lgs.lv')}, {'aim-prod.avinor.no': 'Avinor', 'www.ais.fi': 'FINTRAFFIC ANS', 'ais.lgs.lv': 'Latvijas Gaisa Satiksme'}, 'each host of the lot is in the closed list, for its publisher', what='hosts')
    p = _profile()
    c.eq((sources.may_follow(p, 'ais.lgs.lv'), sources.may_follow(p, 'www.ais.fi'), sources.may_follow(p, 'aim-prod.avinor.no'), sources.may_follow(p, 'ais.lgs.lv.evil.org'), sources.may_follow(p, 'AIS.LGS.LV'), sources.may_follow(p, None)), (True, False, False, False, False, False),
         'a link is followed on the host of the profile and nowhere else (not the other hosts of the list, not a look-alike, not another case)', what='follow')
    c.eq((sorted(set(sites.SITES) - set(sources.HOSTS)), all(s['home'].startswith('https://' + h) for h, s in sites.SITES.items()), sites.site_of('example.org'), sites.site_of(None)), ([], True, None, None), 'the table of the sites holds only hosts of the list, with their home page in https on that host; an unknown host has no site', what='sites')
    refused = {}
    for name, profile in {'a deposit': {**p, 'intake': ['deposit-package']}, 'another host': {**p, 'host': 'www.airnav.ie'}, 'a reader of pages': {**p, 'reader': 'marked_rnav'}}.items():
        try:
            site_fetch.acquire(profile, Site().get, datetime.date(2026, 11, 29))
            refused[name] = 'accepted'
        except site_fetch.SiteError as e:
            refused[name] = e.reason
    c.eq(refused, {'a deposit': 'changed', 'another host': 'changed', 'a reader of pages': 'changed'}, 'a profile that is not read from a site (a deposit, a host without a site, a reader of another contract) is refused before any request', what='refused')


@case('K768', 'Source profiles, SOG-0744 lot C, Latvia (4): the verb of the launcher — `aero_fetch.fetch(data, "lgs")` takes the edition IN FORCE from the site by its profile and writes the set like any set of a profile (the original pages are not kept, the set carries the hash of the pages and the edition printed on the cover); the edition already held is NOT read again (only the page of the editions is asked); a refusal of the site writes nothing and says so; a direction that is not read refuses the set, as for every profile',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0744 (the ergonomist, 1 Dec 2026): « lecture seule, une requête à la fois, un refus arrête la prise et il est dit » — through the real provider (`aero_fetch.lgs`, `aip_site`) and the real writer (`base_upload._write_pdf_enr`), made-up site')
def k768(c):
    import json
    import tempfile
    from pathlib import Path
    from unittest.mock import patch
    _tools()
    import aero_fetch as AF
    today = datetime.date(2026, 11, 29)
    with tempfile.TemporaryDirectory() as td:
        data = Path(td) / 'data'
        data.mkdir()
        site = Site()
        files, errors = AF.lgs(str(data), today, site.get)
        zone = data / 'sia' / 'zones' / 'lv'
        c.eq((errors, [(f['name'], f['unchanged'], f['edition']) for f in files], sorted(p.name for p in zone.iterdir()), (data / 'sia' / 'base').exists()), ([], [('lgs_lv_enr_20261126.geojson', False, '2026-11-26')], ['lgs_lv_enr_20261126.geojson'], False),
             'the edition in force is written as the set of the zone `lv`, and no country base is installed', what='written')
        g = json.loads((zone / 'lgs_lv_enr_20261126.geojson').read_text(encoding='utf-8'))
        c.eq((len(g['captureSha256']), g['packageEditionVerified'], g['editionVerified'], g['amendment']['amdt']), (64, True, False, '012/2026'), 'the set carries the fingerprint of the pages, the printed edition, and never « in force at the publisher »', what='provenance')
        again = Site()
        files2, errors2 = AF.lgs(str(data), today, again.get)
        c.eq((errors2, [f['unchanged'] for f in files2], again.calls), ([], [True], [HOME]), 'the edition already held is not read again: only the page of the editions is asked, once', what='held')
    with tempfile.TemporaryDirectory() as td:
        data = Path(td) / 'data'
        data.mkdir()
        site = Site()
        site.fail[BASE + 'eAIP/EV-ENR-4.4-en-GB.html'] = 403
        files, errors = AF.lgs(str(data), today, site.get)
        c.eq((files, len(errors), 'refuse' in errors[0], (data / 'sia' / 'zones' / 'lv').exists(), len(site.calls)), ([], 1, True, False, 4), 'a 403 stops the capture: one error said, nothing written, the pages after it never asked', what='refused')
        blind = Site()
        blind.table[BASE + 'eAIP/EV-ENR-3.2-en-GB.html'] = pages()['eAIP/EV-ENR-3.2-en-GB.html'].replace('<td>↓</td><td>↑</td>', '<td></td><td></td>')
        files, errors = AF.lgs(str(data), today, blind.get)
        c.eq((files, 'unread-direction' in errors[0], (data / 'sia' / 'zones' / 'lv').exists()), ([], True, False), 'a set whose direction is not read is refused by the writer, as for every profile: nothing installed', what='direction')
        with patch.object(AF, '_site_get', Site().get):
            result = AF.fetch(str(data), 'lgs')
        c.eq((result['ok'], [f['name'] for f in result['files']], result['errors'], AF.fetch(str(data), 'nowhere')['ok']), (True, ['lgs_lv_enr_20261126.geojson'], [], False), 'the verb of the launcher reaches the provider by its name (`lgs`), and an unknown provider is refused', what='dispatch')


@case('K769', 'Source profiles, SOG-0744 lot C (5): the opener of the sites — `outbound.UA` and NOTHING else (no cookie, no identifying header), a redirect only on the SAME host and refused BEFORE the request leaves, the body read in pieces and stopped at the bound (`too-large`), a timeout; never called by a route that only reads',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0744 (Sécurisation, review of the lot C (1), conditions of the wiring): the opener does not follow a redirect to another host (the check of `_get` comes after), reads at most limit+1 bytes, has a delay, sends `outbound.UA` and nothing more, is called by a job of writing only')
def k769(c):
    import re
    import urllib.request
    from unittest.mock import patch
    _tools()
    import aero_fetch as AF
    import outbound
    from aip import site_fetch
    seen = []

    class Response:
        headers = {}

        def __init__(self, body, url, declared=None):
            self.body, self.url = body, url
            if declared is not None:
                self.headers = {'Content-Length': str(declared)}

        def read(self, n=-1):
            out, self.body = self.body[:n], self.body[n:]
            return out

        def geturl(self):
            return self.url

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def opener(request, timeout, quiet):
        seen.append((request.full_url, dict(request.header_items()), timeout, quiet))
        return Response(b'x' * 10, request.full_url)
    with patch.object(AF, '_open', opener):
        body, final = AF._site_get('https://ais.lgs.lv/aiseaip', 1000)
    c.eq((body, final, seen[0][0], seen[0][1], seen[0][2] == AF.TIMEOUT), (b'x' * 10, 'https://ais.lgs.lv/aiseaip', 'https://ais.lgs.lv/aiseaip', {'User-agent': outbound.UA}, True), 'the request carries the User-Agent of the launcher and no other header (no cookie, no identification), and a delay', what='headers')
    why = []
    for declared in (5000, None):
        try:
            with patch.object(AF, '_open', lambda *a: Response(b'x' * 5000, 'https://ais.lgs.lv/a', declared=declared)):
                AF._site_get('https://ais.lgs.lv/a', 1000)
            why.append('accepted')
        except site_fetch.SiteError as e:
            why.append(e.reason)
    c.eq(why, ['too-large', 'too-large'], 'a body that declares more than the bound, or that grows past it without saying, is stopped: nothing is kept', what='bound')
    req = urllib.request.Request('https://ais.lgs.lv/aiseaip', headers=dict(AF.UA))
    refused = []
    for new in ('https://evil.example.org/x', 'http://ais.lgs.lv/x', 'https://ais.lgs.lv.evil.org/x'):
        try:
            outbound.SameHost().redirect_request(req, None, 302, 'Found', {}, new)
            refused.append('followed')
        except urllib.error.HTTPError:
            refused.append('refused')
    c.eq(refused, ['refused'] * 3, 'a redirect to another host, to clear http, or to a look-alike is refused by the opener BEFORE any request leaves for it', what='redirect')
    source = (ROOT / 'tools' / 'aero_fetch.py').read_text(encoding='utf-8')
    launch = (ROOT / 'tools' / 'launch.py').read_text(encoding='utf-8')
    c.eq((len(re.findall(r'_site_get', source)) >= 2, '_site_get' in launch, 'aip_site' in launch), (True, False, False), 'the opener is used by the provider of the launcher only: no route of the launcher (and so no read of the page) calls it', what='callers')


@case('K770', 'Source profiles, SOG-0744 lot C, Finland (1): the capture of a COLLECTION of PDFs from the site — the page of the editions, the menu (the INDEX of the publisher), the two pages that say where the PDFs are, then ONE PDF a route, each handed to the ordinary writer as a deposit would be (the same reserve) and the ordinary assembly, told what the index announced: the set says « verified against the index »; the edition already installed and verified is not taken again; a refusal of the site stops it with the pieces already in reserve; a menu outside the bounds, a page that no longer says where the PDFs are, a piece that is not a PDF are refused',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0744 (the ergonomist, 1 Dec 2026, Finland by the launcher): « UN lecteur et UN assemblage : la prise lit la page d\'index de l\'éditeur et les pièces, les met dans la MÊME réserve, et l\'assemblage est celui du dépôt ; mêmes bornes » — made-up site, invented pieces of a fictional State (the split family), the real reserve and the real assembly')
def k770(c):
    import hashlib
    import json
    import tempfile
    from pathlib import Path
    from unittest.mock import patch
    _tools()
    from cases import aip_marked_fixtures as f
    import aero_cycles      # BEFORE the patch of the folder of the profiles
    import base_upload as U
    from aip import site_collection, site_fetch, sources
    today = datetime.date(2026, 11, 30)
    root = 'https://www.ais.fi/eaip/001-2026_2026_11_12/'
    home_url = 'https://www.ais.fi/eaip/default.html'
    prof = f.profile('split_rnav')
    prof.update(id='modelais', file='modelais_xx_enr_{amendment}_{deposit}.geojson', intake=['fetch', 'deposit-pdf'], host='www.ais.fi')
    PAGES, NATIVE = {}, {}

    def piece(route, day='12 NOV 2026'):
        raw = f'%PDF-1.4 invented {route} {day}'.encode()
        PAGES[raw] = [f.split(route=route, day=day)]
        value = f.native('FB')
        value[0]['words'][1]['text'] = route
        NATIVE[raw] = value
        return raw
    routes = ['Z810', 'Z811']

    class Site:
        def __init__(self, routes=routes):
            menu = ''.join('<a href="EF-ENR 3.2 ' + r + '-en-GB.html">' + r + '</a>' for r in routes)
            self.table = {home_url: '<div>Currently Effective Issue</div><a href="/eaip/001-2026_2026_11_12/index.html">12 NOV 2026</a><div>Next Issues</div>', root + 'eAIP/menu.html': menu,
                          root + 'commands.js': 'function readFileAsPdf(){}', root + 'navigationCommand.js': 'var d = "/documents/PDF/";'}
            self.table.update({root + 'documents/PDF/EF-ENR 3.2 ' + r + '.pdf': piece(r) for r in routes})
            self.calls, self.fail = [], {}

        def get(self, raw, limit):
            url = urllib.parse.unquote(raw)
            self.calls.append(url)
            if url in self.fail:
                raise urllib.error.HTTPError(url, self.fail[url], 'refused', {}, None)
            body = self.table[url]
            return (body if isinstance(body, bytes) else body.encode('utf-8')), raw
    with tempfile.TemporaryDirectory() as td, patch.dict(sources.HOSTS, {'www.ais.fi': 'Model AIS'}):
        folder = Path(td) / 'sources'
        folder.mkdir()
        (folder / 'schema.json').write_bytes((ROOT / 'frame' / 'aerodb' / 'sources' / 'schema.json').read_bytes())
        (folder / 'modelais.json').write_text(json.dumps(prof), encoding='utf-8')
        data = str(Path(td) / 'data')
        read = lambda d, path, first=0, count=201, timeout=40: {'pages': 1, 'texts': PAGES[Path(path).read_bytes()][first:first + count], 'fonts': 0}
        native = lambda path, d, keep=8: NATIVE[Path(path).read_bytes()]

        def run(site):
            with patch.object(sources, 'FOLDER', str(folder)), patch('pdf_guard.read_text', side_effect=read), patch.object(U, '_direction_native', side_effect=native):
                profile = sources.load()['modelais']
                try:
                    return site_collection.take(profile, data, site.get, today)
                except site_fetch.SiteError as e:
                    return 'site:' + e.reason + ':' + e.message
        site = Site()
        got = run(site)
        result = got['result']
        c.eq((got['ok'], got['edition'], got['pieces'], result['routes'], result['name']), (True, '2026-11-12', 2, ['Z810', 'Z811'], 'modelais_xx_enr_20261112_20261130.geojson'), 'the two routes of the index are taken and assembled in ONE set, named like the set of a deposit', what='taken')
        c.eq(site.calls, [home_url, root + 'eAIP/menu.html', root + 'commands.js', root + 'navigationCommand.js', root + 'documents/PDF/EF-ENR 3.2 Z810.pdf', root + 'documents/PDF/EF-ENR 3.2 Z811.pdf'],
             'the page of the editions, the menu, the two pages that say where the PDFs are, then the pieces in the order of the routes: one request at a time', what='order')
        g = json.loads((Path(data) / 'sia' / 'zones' / 'xx' / result['name']).read_text(encoding='utf-8'))
        c.eq((g['collection']['index'], g['collection']['edition'], g['collection']['pieces'], g['editionVerified']), ({'announced': 2, 'read': 2, 'missing': [], 'unknown': [], 'verified': True}, '2026-11-12', 2, False),
             'the set says that its collection is verified against the index of the publisher and for which edition (never that the edition is the one in force)', what='verified')
        c.eq((sorted(p.name for p in (Path(data) / 'local' / 'collections' / 'modelais').glob('*.pdf')), len(list((Path(data) / 'local' / 'upload').glob('modelais-xx-*.pdf')))), ([], 2), 'after the assembly the reserve is empty and the originals stay for the replay, as for a deposit', what='after')
        again = Site()
        held = run(again)
        c.eq((held['unchanged'], held['pieces'], again.calls), (True, 0, [home_url]), 'the edition installed and verified is not taken again: only the page of the editions is asked', what='held')
        refused = Site(['Z810', 'Z811', 'Z812'])
        for p in (Path(data) / 'sia' / 'zones' / 'xx').glob('*.geojson'):
            p.unlink()
        refused.fail[root + 'documents/PDF/EF-ENR 3.2 Z811.pdf'] = 403
        r = run(refused)
        c.eq((r.split(':')[:2], refused.calls.count(root + 'documents/PDF/EF-ENR 3.2 Z811.pdf'), root + 'documents/PDF/EF-ENR 3.2 Z812.pdf' in refused.calls, len(list((Path(data) / 'local' / 'collections' / 'modelais').glob('*.pdf'))), list((Path(data) / 'sia' / 'zones' / 'xx').glob('*.geojson'))),
             (['site', 'refused'], 1, False, 1, []), 'a 403 on a piece stops the capture: asked once, the next never asked, the piece already taken stays in reserve (it was read and bounded), nothing is installed', what='refused')
        many = Site()
        many.table[root + 'eAIP/menu.html'] = ''.join('<a href="EF-ENR 3.2 A' + str(i) + '-en-GB.html"></a>' for i in range(121))
        none = Site()
        none.table[root + 'eAIP/menu.html'] = '<p>no route here</p>'
        moved = Site()
        moved.table[root + 'navigationCommand.js'] = 'var d = "/elsewhere/";'
        notpdf = Site()
        notpdf.table[root + 'documents/PDF/EF-ENR 3.2 Z810.pdf'] = b'<html>Just a page</html>'
        c.eq([x.split(':')[:2] for x in (run(many), run(none), run(moved), run(notpdf))], [['site', 'changed']] * 4, 'a menu of more than 120 routes, a menu with no route, a page that no longer says where the PDFs are, a piece that is not a PDF: refused, with nothing asked after', what='changed')
        refused_piece = Site()
        refused_piece.table[root + 'documents/PDF/EF-ENR 3.2 Z810.pdf'] = piece('Z810', '12 NOV 2026').replace(b'invented', b'ELSEWHERE')
        PAGES[refused_piece.table[root + 'documents/PDF/EF-ENR 3.2 Z810.pdf']] = [f.split(route='Z810').replace('XLAND', 'ELSEWHERE')]
        NATIVE[refused_piece.table[root + 'documents/PDF/EF-ENR 3.2 Z810.pdf']] = f.native('FB')
        rp = run(refused_piece)
        c.eq((rp.split(':')[:2], 'not-enr' in rp), (['site', 'piece'], True), 'a PDF of the publisher that the family does not read (another State printed on it) is a refusal that stops the capture, said with its code', what='piece')


@case('K781', 'Source profiles, SOG-0744 lot C, Finland (2): the provider `fintraffic` of the launcher — « Mettre à jour » takes the collection of PDFs from the site of the publisher by the profile, ONE request at a time, and installs ONE set verified against the index; the edition already installed and verified is not taken again; a refusal of the site stops the capture and is said; nothing is asked of the site while a merge waits in data/; the profile of the folder is the one that takes the site first and the deposit as a fallback',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0744 (the ergonomist, 1 Dec 2026, Finland by the launcher: `intake: [fetch, deposit-pdf]`) and the conditions of Sécurisation: the provider is called by a WRITE job of the launcher only, refuses while a merge waits in data/, uses the opener of the other sites (`_site_get`), and never works around a refusal')
def k781(c):
    import json
    import tempfile
    from pathlib import Path
    from unittest.mock import patch
    _tools()
    from cases import aip_marked_fixtures as f
    import aero_cycles      # BEFORE the patch of the folder of the profiles
    import aero_fetch as AF
    import data_sync
    from aip import sources
    today = datetime.date(2026, 11, 30)
    root = 'https://www.ais.fi/eaip/001-2026_2026_11_12/'
    home_url = 'https://www.ais.fi/eaip/default.html'
    real = sources.load()['fintraffic']
    c.eq((real['intake'], real['host'], sources.hand_of(real['intake']), 'fintraffic' in __import__('inspect').getsource(AF.fetch)), (['fetch', 'deposit-pdf'], 'www.ais.fi', 'fallback', True), 'the profile of Finland takes the site first and the deposit of PDFs as a fallback (the hand is `fallback`)', what='profile')
    prof = f.profile('split_rnav')
    prof.update(id='fintraffic', file='fintraffic_xx_enr_{amendment}_{deposit}.geojson', intake=['fetch', 'deposit-pdf'], host='www.ais.fi')
    PAGES, NATIVE = {}, {}

    def piece(route, day='12 NOV 2026'):
        raw = f'%PDF-1.4 invented {route} {day}'.encode()
        PAGES[raw] = [f.split(route=route, day=day)]
        value = f.native('FB')
        value[0]['words'][1]['text'] = route
        NATIVE[raw] = value
        return raw
    routes = ['Z810', 'Z811']

    class Site:
        def __init__(self, routes=routes):
            menu = ''.join('<a href="EF-ENR 3.2 ' + r + '-en-GB.html">' + r + '</a>' for r in routes)
            self.table = {home_url: '<div>Currently Effective Issue</div><a href="/eaip/001-2026_2026_11_12/index.html">12 NOV 2026</a><div>Next Issues</div>', root + 'eAIP/menu.html': menu,
                          root + 'commands.js': 'function readFileAsPdf(){}', root + 'navigationCommand.js': 'var d = "/documents/PDF/";'}
            self.table.update({root + 'documents/PDF/EF-ENR 3.2 ' + r + '.pdf': piece(r) for r in routes})
            self.calls, self.fail = [], {}

        def get(self, raw, limit):
            url = urllib.parse.unquote(raw)
            self.calls.append(url)
            if url in self.fail:
                raise urllib.error.HTTPError(url, self.fail[url], 'refused', {}, None)
            body = self.table[url]
            return (body if isinstance(body, bytes) else body.encode('utf-8')), raw
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, patch.dict(sources.HOSTS, {'www.ais.fi': 'Model AIS'}):
        folder = Path(td) / 'sources'
        folder.mkdir()
        (folder / 'schema.json').write_bytes((ROOT / 'frame' / 'aerodb' / 'sources' / 'schema.json').read_bytes())
        (folder / 'fintraffic.json').write_text(json.dumps(prof), encoding='utf-8')
        data = str(Path(td) / 'data')
        read = lambda d, path, first=0, count=201, timeout=40: {'pages': 1, 'texts': PAGES[Path(path).read_bytes()][first:first + count], 'fonts': 0}
        native = lambda path, d, keep=8: NATIVE[Path(path).read_bytes()]
        import base_upload as U

        def run(site):
            with patch.object(sources, 'FOLDER', str(folder)), patch('pdf_guard.read_text', side_effect=read), patch.object(U, '_direction_native', side_effect=native):
                return AF.fintraffic(data, today, site.get)
        site = Site()
        files, errors = run(site)
        c.eq((errors, len(files), files[0]['name'], files[0]['edition'], files[0]['pieces'], files[0]['unchanged'], files[0]['features'] > 0), ([], 1, 'fintraffic_xx_enr_20261112_20261130.geojson', '2026-11-12', 2, False, True), 'the collection of the site is taken and installed: one set, the edition read on the page of the editions, the two pieces of the index', what='taken')
        c.eq(site.calls, [home_url, root + 'eAIP/menu.html', root + 'commands.js', root + 'navigationCommand.js', root + 'documents/PDF/EF-ENR 3.2 Z810.pdf', root + 'documents/PDF/EF-ENR 3.2 Z811.pdf'], 'one request at a time, in the order of the index', what='order')
        again = Site()
        files2, errors2 = run(again)
        c.eq((errors2, files2[0]['unchanged'], files2[0]['name'], again.calls), ([], True, 'fintraffic_xx_enr_20261112_20261130.geojson', [home_url]), 'the edition installed and verified is not taken again: only the page of the editions is asked, the file is named', what='held')
        for p in (Path(data) / 'sia' / 'zones' / 'xx').glob('*.geojson'):
            p.unlink()
        refused = Site(['Z810', 'Z811', 'Z812'])
        refused.fail[root + 'documents/PDF/EF-ENR 3.2 Z811.pdf'] = 403
        files3, errors3 = run(refused)
        c.eq((files3, len(errors3), 'refuse' in str(errors3[0]), root + 'documents/PDF/EF-ENR 3.2 Z812.pdf' in refused.calls, list((Path(data) / 'sia' / 'zones' / 'xx').glob('*.geojson'))), ([], 1, True, False, []), 'a 403 stops the capture and is said (never worked around): the next piece is never asked, nothing is installed', what='refused')
        for p in (Path(data) / 'local' / 'collections' / 'fintraffic').glob('*'):
            p.unlink()
        waiting = Site()
        with patch.object(data_sync, 'merge_pending', return_value='waiting'):
            files4, errors4 = run(waiting)
        c.eq((files4, len(errors4), waiting.calls), ([], 1, []), 'while a merge waits in data/ nothing is asked of the site and nothing is written', what='merge pending')
        for p in (Path(data) / 'sia' / 'zones' / 'xx').glob('*.geojson'):
            p.unlink()
        from aip import site_collection
        with patch.object(site_collection, 'take', return_value={'ok': True, 'edition': '2026-11-12', 'pieces': 0, 'unchanged': True, 'result': None}):
            files6, errors6 = run(Site())
        c.eq((files6, len(errors6)), ([], 1), 'an edition said installed whose set was removed in between is an error that is said, never an exception of the job', what='vanished')
        other = dict(prof, id='fintraffic', intake=['deposit-pdf'])
        other.pop('host', None)
        (folder / 'fintraffic.json').write_text(json.dumps(other), encoding='utf-8')
        nosite = Site()
        files5, errors5 = run(nosite)
        c.eq((files5, len(errors5), nosite.calls), ([], 1, []), 'a profile that does not take the site (deposit only) is refused before any request', what='not a site')
    c.eq(AF.fetch(str(Path(tempfile.gettempdir()) / 'sog-no-such-data'), 'nope')['errors'][0].startswith('fournisseur inconnu'), True, 'an unknown provider is still refused', what='unknown')
