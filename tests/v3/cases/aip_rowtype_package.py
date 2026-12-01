"""Area K - the family ROWTYPE_PACKAGE of the ENR readers (SOG-0744, lot C): the eAIP pages whose rows say their type in an attribute (`row_type`) — Norway (contract `v1-package`, frame/aerodb/SPEC.md § 5 octies).

The cases of a family are in their own file. The pages of these cases are INVENTED (the layout, as the user's tool observed it; names, positions and distances made up, nothing copied from an AIP). No session reads the site of the publisher for real: the capture is played on a made-up site that notes the order of the requests. The profile `avinor` is, for now, the profile of the cases (valid against the schema): it joins the folder of the profiles with the wiring to the launcher.

Rules covered
  * K701 the edition of the site follows the link of the CURRENT issue on the page of the editions, checks its label against its path, and refuses another host, a login page and a link that names another day.
  * K702 the table helper hides the implementation spans (hidden database values) and expands ONLY the spans that the page bounds.
  * K703 the owner and the edition come from the visible cover and the GEN page; another State, another edition than the one selected, another section are refused.
  * K704 the legs from the rows by type: the distance is the cell of its own class, the limits come from the explicit span, a point of another route never joins, a bad row is a barrier, the direction columns do not make an aircraft eligible.
  * K705 the capture end to end on a made-up site: the page of the editions (reached by a redirect), then the pages of the profile one at a time; a login page or a 403 stops it.
"""
import datetime
import sys
import urllib.error

from lib import ROOT, case

HOME = 'https://aim-prod.avinor.no/no/AIP/'
HISTORY = 'https://aim-prod.avinor.no/no/AIP/View/Index/156/history-no-NO.html'
BASE = 'https://aim-prod.avinor.no/no/AIP/View/Index/156/2026-11-26-AIRAC/'
PROFILE = {'id': 'avinor', 'zone': 'no', 'kind': 'enr', 'publisher': 'Avinor', 'country': 'Norway', 'contents': ['points', 'airways'], 'rank': 'primary', 'cadence': 'airac', 'licence': 'personal', 'intake': ['fetch'], 'host': 'aim-prod.avinor.no',
           'members': {'cover': 'html/EN-cover-en-GB.html', 'gen': 'html/eAIP/EN-GEN-0.1-en-GB.html', 'points': 'html/eAIP/EN-ENR-4.4-en-GB.html', 'routes': ['html/eAIP/EN-ENR-3.2-en-GB.html']},
           'file': 'avinor_no_enr_{effective}.geojson', 'reader': 'rowtype_package',
           'layout': {'parts': ['3.2'], 'bounds': [45, 90, -50, 65], 'directionMode': 'arrows-by-series', 'directionLabels': ['odd', 'even'], 'directionColumns': [6, 7], 'continueUnbordered': True},
           'cases': ['K701', 'K702', 'K703', 'K704', 'K705']}


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)


def pages():
    """The invented pages: cover, GEN, ENR 4.4 (two points) and ENR 3.2 (route L901: three points, two legs of one nautical mile at 60 N, the limits in a cell that spans three rows)."""
    cover = '<h1>eAIP Norway</h1><p>AMDT number: AIP AMDT 06/2026</p><p>Effective date: 26 NOV 2026</p>'
    points = '<h2>ENR 4.4</h2><table class="ENR-table"><tr><td>AXOPA</td><td>600000.00N 0100000.00E</td><td>L901</td><td>invented</td></tr><tr><td>AXOPB</td><td>600100.00N 0100000.00E</td><td>L901</td><td></td></tr></table>'

    def point(name, pos, kind):
        return '<tr row_type="' + kind + '" RD="L901"><td>△</td><td>' + name + ' ' + pos + '</td></tr>'

    def leg(limit=''):
        return '<tr row_type="2"><td></td><td class="Geo Center">1.0<span class="sdParams" style="display:none">TRTE_SEG;VAL_LEN;999</span></td>' + limit + '<td></td><td></td><td></td><td>↓</td><td>↑</td></tr>'
    routes = '<h2>ENR 3.2</h2><table><tr row_type="ROUTE"><td colspan="2">L901 (RNAV)</td></tr>'
    routes += point('AXOPA', '600000N 0100000E', '1_START') + leg('<td rowspan="3">Upper limit: FL 195 Lower limit: 3500 FT AMSL</td>')
    routes += point('AXOPB', '600100N 0100000E', '1') + leg() + point('Oslo VOR/DME OSL', '600200N 0100000E', '1_END') + '</table>'
    return {'html/EN-cover-en-GB.html': cover, 'html/eAIP/EN-GEN-0.1-en-GB.html': '<p>Avinor, invented GEN publisher statement.</p>', 'html/eAIP/EN-ENR-4.4-en-GB.html': points, 'html/eAIP/EN-ENR-3.2-en-GB.html': routes}


def members(**change):
    p = pages()
    return {'cover': p['html/EN-cover-en-GB.html'], 'gen': p['html/eAIP/EN-GEN-0.1-en-GB.html'], 'points': p['html/eAIP/EN-ENR-4.4-en-GB.html'], 'routes': [p['html/eAIP/EN-ENR-3.2-en-GB.html']], **change}


def history(current='2026-11-26-AIRAC/html/index-no-NO.html', label='26 NOV 2026'):
    return '<h1>eAIP Norge</h1><h2>Gjeldende utgave</h2><table><tr><td><a href="' + current + '">' + label + '</a></td></tr></table><h2>Neste utgave</h2><a href="2026-12-24-AIRAC/html/index-no-NO.html">24 DEC 2026</a>'


class Site:
    """A made-up site: the home page sends to the history page (a redirect), then the pages; `calls` notes the requests in order."""

    def __init__(self):
        self.table = {HISTORY: history(), **{BASE + name: text for name, text in pages().items()}}
        self.calls, self.fail = [], {}

    def get(self, url, limit):
        self.calls.append(url)
        if url in self.fail:
            raise urllib.error.HTTPError(url, self.fail[url], 'refused', {}, None)
        if url == HOME:
            return self.table[HISTORY].encode('utf-8'), HISTORY
        if url not in self.table:
            raise urllib.error.HTTPError(url, 404, 'not found', {}, None)
        return self.table[url].encode('utf-8'), url


def _convert(m, day=datetime.date(2026, 11, 29)):
    _tools()
    from aip import common, readers, sets
    return common.convert_package(readers.load(PROFILE['reader']), PROFILE, sets.Rule(PROFILE), m, day)


def _why(m):
    _tools()
    from aip import common
    try:
        _convert(m)
        return 'accepted'
    except common.Refusal as e:
        return e.reason


@case('K701', 'Source profiles, SOG-0744 lot C, Norway (1): the edition of the site follows the link of the CURRENT issue on the page of the editions (reached by the redirect of the home page), checks the label of the link against its path, and refuses another host, a login page, a label that names another day and an issue after the day',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0744 (K701 of the user\'s tool, the decision of the ergonomist of 1 Dec 2026 for `aim-prod.avinor.no`): invented public history, current/future separation, wrong host, login redirect; no constructed AIRAC directory')
def k701(c):
    _tools()
    from aip import site_fetch
    day = datetime.date(2026, 11, 29)

    def found(page, url=HISTORY, today=day):
        try:
            return site_fetch.discover(PROFILE, page, today, url)
        except site_fetch.SiteError as e:
            return 'site:' + e.reason
    c.eq(found(history()), ('2026-11-26', BASE), 'the current linked issue is the edition, the next one is not taken, the base is the address of the issue (no constructed directory)', what='selection')
    c.eq({k: found(v) for k, v in {'a label of another day': history(label='29 OCT 2026'), 'another host': history('https://invalid.example/2026-11-26-AIRAC/html/index-no-NO.html'), 'a future day': history('2026-12-24-AIRAC/html/index-no-NO.html', '24 DEC 2026'), 'no list': '<h1>nothing</h1>'}.items()},
         {k: 'site:changed' for k in ('a label of another day', 'another host', 'a future day', 'no list')}, 'a label that names another day than the path, a link of another host, an issue after the day, a page with no list of the current issue: refused', what='boundary')
    site = Site()
    site.table[HISTORY] = history()
    redirected = Site()
    redirected.get = lambda url, limit: (b'<h1>Login</h1>', 'https://aim-prod.avinor.no/Account/Index') if url == HOME else Site.get(redirected, url, limit)
    try:
        site_fetch.acquire(PROFILE, redirected.get, day)
        stopped = 'accepted'
    except site_fetch.SiteError as e:
        stopped = e.reason
    c.eq(stopped, 'changed', 'a home page that sends to a login page and not to the history of the editions stops the capture', what='login')


@case('K702', 'Source profiles, SOG-0744 lot C, Norway (2): the shared table helper hides the implementation spans and the amendments, and expands ONLY the spans that the page bounds — a hidden database value is never a visible fact, a blank cell never inherits an expired span, a span outside the bounds is refused',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0744 (K702 of the user\'s tool): actual helper (`aip.html_tables`), invented classless table and span')
def k702(c):
    _tools()
    from aip.html_tables import Tables, cell_text, grid
    page = '<table><tr><td>A</td><td rowspan="2">B<span class="sdParams" style="display:none">SECRET;1</span></td></tr><tr><td>C</td></tr><tr><td>D</td><td>E<span class="deleted">gone</span></td></tr></table>'
    rows = list(grid(Tables(page).tables[0]['rows']))
    c.eq([[cell_text(x) for x in cells] for _, cells in rows], [['A', 'B'], ['C', 'B'], ['D', 'E']], 'a hidden span and a deleted text are not read; the cell that spans two rows is read in both, the third row has its own', what='visible')
    bad = {}
    for name, markup in {'a span that is not a number': '<td rowspan="x">A</td>', 'a span of zero': '<td rowspan="0">A</td>', 'a span beyond the bound': '<td colspan="99">A</td>', 'a span of 20 000 rows': '<td rowspan="20000">A</td>'}.items():
        try:
            list(grid(Tables('<table><tr>' + markup + '</tr></table>').tables[0]['rows']))
            bad[name] = 'accepted'
        except ValueError:
            bad[name] = 'refused'
    c.eq(bad, {k: 'refused' for k in ('a span that is not a number', 'a span of zero', 'a span beyond the bound', 'a span of 20 000 rows')}, 'a span that is not bounded by the page is refused, never guessed', what='bounds')
    import time
    from aip_directions import html_cells
    t0 = time.monotonic()
    cell = {'attrs': {'style': 'border-top:0' + ' ' * 400000}, 'parts': ['']}
    facts = html_cells([cell, cell], {'mode': 'arrows-by-series', 'columns': {'odd': 0, 'even': 1}, 'continue_unbordered': True}, {'dir': 'F', 'levelDirections': {}, 'directionEvidence': {'columns': []}})
    c.eq((facts.get('dir'), time.monotonic() - t0 < 2), (None, True), 'a style attribute of 400 000 spaces is read in linear time and gives no « unbroken » direction (the attribute is cut at 400 signs, the pattern has no two runs of spaces around an option)', what='style linear')
    short = list(grid(Tables('<table><tr><td rowspan="1">A</td><td rowspan="3">B</td></tr><tr><td>C</td></tr><tr><td>D</td></tr><tr><td>E</td></tr></table>').tables[0]['rows']))
    c.eq([[cell_text(x) if x else None for x in cells] for _, cells in short], [['A', 'B'], ['C', 'B'], ['D', 'B'], ['E']], 'a span that ends ends: the fourth row does not inherit the third row of the span', what='expired')


@case('K703', 'Source profiles, SOG-0744 lot C, Norway (3): the owner and the edition come from the visible cover and the GEN page — country, publisher, `Effective date`, `AMDT number`; another State, a cover in a comment, another section, a missing page are refused with their reason',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0744 (K703 of the user\'s tool): invented cover and tables; a mismatch of issue or a military ENR 3.3 substituted never establishes RNAV ownership')
def k703(c):
    m = members()
    g, n_points, n_legs, info, (eff, dep) = _convert(m)
    c.eq((info['latest'], str(eff), n_points, n_legs), ({'date': '2026-11-26', 'amdt': '06/2026'}, '2026-11-26', 3, 2), 'the owned pages give their own facts: the edition printed on the cover, three points, two legs', what='source')
    c.eq({'another State': _why({**m, 'cover': m['cover'].replace('Norway', 'Elsewhere')}), 'another publisher': _why({**m, 'gen': '<p>Elsewhere.</p>'}), 'a cover in a comment': _why({**m, 'cover': '<!--' + m['cover'] + '-->'}),
          'the military 3.3 for the 3.2': _why({**m, 'routes': [m['routes'][0].replace('ENR 3.2', 'ENR 3.3')]}), 'another year': _why({**m, 'cover': m['cover'].replace('06/2026', '06/2025')}), 'no GEN': _why({k: v for k, v in m.items() if k != 'gen'})},
         {'another State': 'not-enr', 'another publisher': 'not-enr', 'a cover in a comment': 'not-enr', 'the military 3.3 for the 3.2': 'not-enr', 'another year': 'no-amendment', 'no GEN': 'not-enr'}, 'each refusal comes with its reason of the closed list', what='refusals')


@case('K704', 'Source profiles, SOG-0744 lot C, Norway (4): the rows by type — the distance is the cell of its OWN class (a hidden database value is never a length), the limits come from the explicit span, the code of the beacon in the name is the identifier, a point of another route never joins, a bad position or a distance that does not agree is a barrier, and the direction columns do not make an aircraft eligible',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0744 (K704 of the user\'s tool): independent one-NM geometry at 60 N, explicit bounds span, hidden ids, invalid-point / route / distance barriers and an unknown flight permission')
def k704(c):
    _tools()
    from aip import readers
    m = members()
    reader = readers.load(PROFILE['reader'])
    got = reader.read(m, PROFILE)
    legs = got['segments']
    c.eq((len(got['points']), [(x['a']['id'], x['b']['id'], x['lower'], x['upper']) for x in legs]), (3, [('AXOPA', 'AXOPB', 3500, 19500), ('AXOPB', 'OSL', 3500, 19500)]), 'the beacon code in the name and the limit cell that spans three rows own both one-NM legs', what='geometry')
    c.eq(([x.get('dir') for x in legs], all('aircraft-eligibility' in x['incomplete'] for x in legs)), (['FB', 'FB'], True), 'the direction comes from the published columns, and does not establish that an aircraft may fly the leg', what='direction')

    def n(**change):
        r = m['routes'][0]
        for a, b, *once in change.get('swap', ()):
            r = r.replace(a, b, *once)
        return len(reader.read({**m, 'routes': [r]}, PROFILE)['segments'])
    c.eq((n(swap=[('600100N', '606100N')]), n(swap=[('RD="L901"', 'RD="L902"')]), n(swap=[('1.0<span', '10.0<span', 1)]), n(swap=[('rowspan="3"', 'rowspan="1"')])), (0, 0, 1, 2),
         'a position outside the box, a point of another route, a distance that does not agree (only its own leg goes), a span cut short (the limits are then unknown, the legs stay): each as its rule says', what='barriers')
    c.eq([x['lower'] for x in reader.read({**m, 'routes': [m['routes'][0].replace('rowspan="3"', 'rowspan="1"')]}, PROFILE)['segments']], [3500, None], 'a blank cell never inherits an expired span: the second leg has no limits, nothing is invented', what='no invented bounds')


@case('K705', 'Source profiles, SOG-0744 lot C, Norway (5): the capture end to end on a made-up site — the home page (sent to the history of the editions), then the pages of the profile ONE AT A TIME in the order of the profile; a login page, a 403 or a cover of another edition than the link stops it, saying why',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0744 (K705 of the user\'s tool and the decision of 1 Dec 2026): « une requête à la fois ; un refus arrête la prise » — made-up site, the order of the requests is noted; nothing is retained or written here')
def k705(c):
    _tools()
    from aip import site_fetch
    site = Site()
    g, n_points, n_legs, info, (eff, dep), proof = site_fetch.acquire(PROFILE, site.get, datetime.date(2026, 11, 29))
    c.eq((n_points, n_legs, proof['edition'], proof['base']), (3, 2, '2026-11-26', BASE), 'the edition of the link, read through the redirect of the home page', what='result')
    c.eq(site.calls, [HOME] + [BASE + n for n in ('html/EN-cover-en-GB.html', 'html/eAIP/EN-GEN-0.1-en-GB.html', 'html/eAIP/EN-ENR-4.4-en-GB.html', 'html/eAIP/EN-ENR-3.2-en-GB.html')], 'the home page first, then the four pages of the profile, each once, one after the other', what='order')
    stopped = Site()
    stopped.fail[BASE + 'html/eAIP/EN-ENR-4.4-en-GB.html'] = 403
    try:
        site_fetch.acquire(PROFILE, stopped.get, datetime.date(2026, 11, 29))
        why = 'accepted'
    except site_fetch.SiteError as e:
        why = e.reason
    c.eq((why, stopped.calls.count(BASE + 'html/eAIP/EN-ENR-4.4-en-GB.html'), len(stopped.calls)), ('refused', 1, 4), 'a 403 on the third page stops the capture there: asked once, the fourth page is never asked', what='refused')
    other = Site()
    other.table[BASE + 'html/EN-cover-en-GB.html'] = pages()['html/EN-cover-en-GB.html'].replace('26 NOV 2026', '24 DEC 2026')
    try:
        site_fetch.acquire(PROFILE, other.get, datetime.date(2026, 11, 29))
        why = 'accepted'
    except site_fetch.SiteError as e:
        why = e.reason
    c.eq(why, 'changed', 'a cover that prints another edition than the link of the current issue is refused', what='edition')
