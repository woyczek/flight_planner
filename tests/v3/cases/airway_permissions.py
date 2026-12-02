"""Area K - the published DIRECTIONAL permissions of the airways, read by the route engine (`tools/route_engine/airway_permissions.py`; taken from the user's own commit c0d1ffb4c of 1 December 2026, SOG-0770).

The series (`levelDirections`), the floors (`directionFloors`) and the bands (`directionBands`) that the readers keep in the data (SOG-0742) are now READ by the engine: F and B refer to the order of the points of the source, never to the magnetic track; a band is intersected with the original bounds (an exclusive bound is moved inward by one foot); records with different permissions are not merged; a malformed field closes the permission and the check of a written route says « unverifiable »; a record with no such field keeps the legacy behaviour. The cases are the user's offline witnesses, kept as they were written (the same invented published base and the same expected values), moved from `tests/test_airway_permissions.py` to the frame of the suite: every airport, point and airway is INVENTED (`ZZAA`, `ZZBB`, `ABCDE`, `FGHIJ`, `A1`, `B1`).

Rules covered
  * K1026 a published base survives the loading and each source direction is oriented by the order of its points, with its floor and its band; K1027 the search avoids the airway whose published series does not admit the cruising level; K1028 the check of a written route enforces the series; K1029 the reverse direction and the exclusive boundary; K1030 two source records are not lost and the one whose band admits the filed level is selected; K1031 an invalid field and a giant number never open a permission; K1032 a published series overrides the compass fallback and caps without a French table; K1033 a plateau inside a long leg is checked, a climb alone is not.
"""
import copy
import gzip
import json
import sys
import tempfile
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from unittest.mock import patch

from lib import ROOT, case


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    from route_engine import airway_permissions as A, engine as E, fra, level_rule, plan
    return A, E, fra, level_rule, plan


FACTS = {'dir': 'FB', 'levelDirections': {'F': ['odd'], 'B': ['even']},
         'directionFloors': {'F': 11000, 'B': 12000},
         'directionBands': {'F': {'upper': 37000, 'upperExclusive': True}, 'B': {'lower': 33000, 'lowerExclusive': True}}}


@contextmanager
def published(facts=None, alternatives=()):
    A, E, fra, level_rule, plan = _tools()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        root = Path(temp)
        folder = root / 'sia/base/zz/2026-11-26'
        folder.mkdir(parents=True)
        nodes = {'ABCDE': {'id': 'ABCDE', 'lat': 0, 'lon': 3}, 'FGHIJ': {'id': 'FGHIJ', 'lat': 0, 'lon': 7}}
        way = dict(route='A1', a=nodes['ABCDE'], b=nodes['FGHIJ'], lower=10000, upper=66000, **copy.deepcopy(FACTS if facts is None else facts))
        files = {'aeroindex': {'fields': ['icao', 'name', 'lat', 'lon', 'elev', 'bearing', 'magVar'],
                               'rows': [['ZZAA', 'INVENTED A', 0, 0, 100, 0, 0], ['ZZBB', 'INVENTED B', 0, 10, 100, 0, 0]]},
                 'points': list(nodes.values()), 'navaids': [], 'vrp': [],
                 'airways': [way, *[dict(way, **copy.deepcopy(f)) for f in alternatives]]}
        for kind, data in files.items():
            (folder / (kind + '.json')).write_text(json.dumps({'schema': 2, 'zone': 'zz', 'cycle': '2026-11-26', 'kind': kind, 'data': data}), encoding='utf-8')
        (root / 'route').mkdir()
        rad_file, fra_file = root / 'route/rad.json.gz', root / 'route/fra.json.gz'
        book = {'file': 'invented.xlsx', 'title': 'INVENTED RAD', 'start': '2026-11-26', 'end_exclusive': '2026-12-24', 'sha256': '0' * 64,
                'sheets': {name: [] for name in ('Annex 1', 'Annex 2B', 'Annex 3A Conditions', 'Annex 3B DCT', 'Annex 3B FRA LIM')}}
        for target, content in ((rad_file, [book]), (fra_file, [])):
            with gzip.open(target, 'wt', encoding='utf-8') as stream:
                json.dump(content, stream)
        with patch.object(E, 'DATA_DIR', str(root)), patch.object(fra, 'FRA_FILE', str(fra_file)):
            nav = E.Nav(root, date(2026, 12, 1))
        yield root, nav, rad_file, fra_file


def request(fl=350, reverse=False):
    dep, arr, a, b = ('ZZBB', 'ZZAA', 'FGHIJ', 'ABCDE') if reverse else ('ZZAA', 'ZZBB', 'ABCDE', 'FGHIJ')
    return {'dep': dep, 'arr': arr, 'fl': fl, 'date': '2026-12-01T10:00:00Z', 'mode': 'validate',
            'route': f'{dep} DCT {a} A1 {b} DCT {arr}', 'enable_fra': False, 'use_procedures': False, 'alternatives': False}


def codes(result, key='violations'):
    return {v['code'] for v in result[key]}


@case('K1026', 'Airway permissions (1): the published fields survive the loading of the base, and each source direction is oriented by the order of the points of the source — its floor and its band intersected with the bounds (an exclusive bound moved inward by one foot) — and the graph at a level follows',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit c0d1ffb4c): `test_published_json_survives_loading_and_orients_by_source_order`, invented data')
def k1026(c):
    A, E, fra, level_rule, plan = _tools()
    with published() as (_root, nav, _rad, _fra):
        a, b = nav.resolve('ABCDE'), nav.resolve('FGHIJ')
        forward = nav.graph()[a][0][1]
        backward = nav.graph()[b][0][1]
        c.eq((nav.edges[0]['levelDirections'], (forward['source_flow'], forward['lower'], forward['upper']), (backward['source_flow'], backward['lower'], backward['upper'])),
             (FACTS['levelDirections'], ('F', 11000, 36999), ('B', 33001, 66000)), 'the series survive the loading; F is bounded by its floor and its exclusive upper limit, B by its exclusive lower limit', what='orientation')
        c.eq((bool(nav.graph(350)[a]), bool(nav.graph(350)[b]), bool(nav.graph(340)[b]), bool(nav.graph(370)[a])), (True, False, True, False), 'FL350 is open forward only, FL340 backward only, FL370 is closed forward (the exclusive limit)', what='levels')


@case('K1027', 'Airway permissions (2): the search avoids the airway whose published series does not admit the cruising level when another airway does',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit c0d1ffb4c): `test_search_avoids_published_wrong_cruising_series`, invented data')
def k1027(c):
    A, E, fra, level_rule, plan = _tools()
    with published(alternatives=[{'route': 'B1', 'levelDirections': {'F': ['even'], 'B': ['odd']}}]) as (_root, nav, _rad, _fra):
        a, b = nav.resolve('ABCDE'), nav.resolve('FGHIJ')
        graph = E.RoutingGraph(nav.graph())
        graph.flight = dict(departure=34000, arrival=34000, ceiling=34000, speed_kt=450, climb_fps=2000 / 60, descent_fps=2000 / 60, strict=True)
        path = nav.search(graph, a, b)
        c.eq([edge['route'] for _a, _b, edge in path], ['B1'], 'at FL340 forward, A1 is odd and B1 is even: B1 is taken', what='search')


@case('K1028', 'Airway permissions (3): the check of a written route enforces the published series — FL350 on the odd series is fine, FL340 is a violation and the airway is refused',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit c0d1ffb4c): `test_actual_text_check_enforces_published_series`, invented data')
def k1028(c):
    A, E, fra, level_rule, plan = _tools()
    with published() as (root, _nav, rad_file, fra_file):
        good = plan.compute(request(), str(root), str(rad_file), str(fra_file))['primary']
        bad = plan.compute(request(340), str(root), str(rad_file), str(fra_file))['primary']
        c.eq(('airway_published_series' in codes(good), 'airway_published_series' in codes(bad), any(r['via'] == 'A1' for r in bad['refused'])), (False, True, True),
             'the odd series admits FL350, not FL340; the refused list names the airway', what='check')


@case('K1029', 'Airway permissions (4): the reverse direction is read by its own series, and the exclusive boundary is a violation',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit c0d1ffb4c): `test_actual_reverse_and_exclusive_boundary`, invented data')
def k1029(c):
    A, E, fra, level_rule, plan = _tools()
    with published() as (root, _nav, rad_file, fra_file):
        backward = plan.compute(request(340, True), str(root), str(rad_file), str(fra_file))['primary']
        boundary = plan.compute(request(370), str(root), str(rad_file), str(fra_file))['primary']
        c.eq(('airway_published_series' in codes(backward), bool(boundary['violations'])), (False, True), 'FL340 backward is even and above the exclusive lower limit; FL370 forward reaches the exclusive upper limit', what='reverse and boundary')


@case('K1030', 'Airway permissions (5): two source records of one airway are not lost and the one whose band admits the filed level is selected',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit c0d1ffb4c): `test_duplicate_source_records_are_not_lost_and_filed_band_is_selected`, invented data')
def k1030(c):
    A, E, fra, level_rule, plan = _tools()
    low = dict(FACTS, directionBands={'F': {'upper': 20000}})
    high = dict(FACTS, directionBands={'F': {'lower': 30000}})
    with published(low, [high]) as (root, nav, rad_file, fra_file):
        result = plan.compute(request(), str(root), str(rad_file), str(fra_file))['primary']
        leg = next(l for l in result['legs'] if l['via'] == 'A1')
        c.eq((len(nav.edges), leg['lower'], 'airway_published_series' in codes(result)), (2, 30000, False), 'both records are kept; the one whose band admits FL350 is the leg', what='records')


@case('K1031', 'Airway permissions (6): a malformed field and a giant number never open a permission — the search is closed and the check of a written route is unverifiable',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit c0d1ffb4c): `test_invalid_metadata_and_giant_number_never_open_a_permission`, invented data')
def k1031(c):
    A, E, fra, level_rule, plan = _tools()
    bad = dict(FACTS, directionFloors={'F': 10 ** 400})
    c.eq(A.metadata(bad), {'permission_error': True}, 'a floor of 10 to the 400 is no number: the permission is an error', what='metadata')
    with published(bad) as (root, nav, rad_file, fra_file):
        result = plan.compute(request(), str(root), str(rad_file), str(fra_file))['primary']
        c.eq((bool(nav.graph(350)[nav.resolve('ABCDE')]), 'airway_direction_metadata' in codes(result, 'unverifiable')), (False, True), 'the search is closed and the check says « unverifiable »', what='closed')


@case('K1032', 'Airway permissions (7): a published series overrides the compass fallback — the cap of the climb and the fit of a level follow the odd series even with no French table',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit c0d1ffb4c): `test_published_series_overrides_compass_fallback_and_caps_without_fr_table`, invented data')
def k1032(c):
    A, E, fra, level_rule, plan = _tools()
    leg = {'published_series': ['odd'], 'lower': 11000, 'upper': 36999}
    c.eq((level_rule.caps([leg], {}, None, 39000), level_rule.fitter([leg], {}, None)(0, 340), level_rule.fitter([leg], {}, None)(0, 350)), ([35000], False, True), 'the highest odd level under the ceiling, FL340 does not fit, FL350 does', what='caps and fit')


@case('K1033', 'Airway permissions (8): a plateau inside a long leg is checked but a climb alone is not, and a series above FL410 stays unverifiable (the labels do not say the high-level sequence)',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit c0d1ffb4c): `test_plateau_inside_long_leg_is_checked_but_climb_is_not`, invented data')
def k1033(c):
    A, E, fra, level_rule, plan = _tools()
    leg = {'via': 'A1', 'published_series': ['odd'], 'start': {'id': 'ABCDE'}, 'end': {'id': 'FGHIJ'},
           'altitude_start_ft': 20000, 'altitude_end_ft': 25000, 'distance_start_nm': 0, 'distance_end_nm': 100}
    profile = {'points': [{'distance_nm': 0, 'altitude_ft': 20000}, {'distance_nm': 20, 'altitude_ft': 34000},
                          {'distance_nm': 80, 'altitude_ft': 34000}, {'distance_nm': 100, 'altitude_ft': 25000}]}
    first = A.findings([copy.deepcopy(leg)], profile)[0]['code']
    climb = A.findings([copy.deepcopy(leg)], {'points': profile['points'][:2]})
    leg.update(altitude_start_ft=45000, altitude_end_ft=45000)
    c.eq((first, climb, A.findings([leg])[0]['code']), ('airway_published_series', [], 'airway_series_unread'), 'the plateau at FL340 is on the wrong series; the climb alone is not a cruise violation; FL450 is not interpreted', what='plateau')


@case('K1034', 'Airway permissions (9): equivalence — for the records that carry NO published permission, the graph (`Nav.graph`, by `airway_permissions.directed`) and the edge record (`airway_permissions.record`) are exactly what the engine built before this lot, for every direction, every level and with or without an airway filter',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 / the relay (1 Dec 2026): « sors la logique d\'engine.py vers un module voisin ; un cas d\'équivalence couvre ce qui a bougé » — the former inline code is written here as the reference')
def k1034(c):
    import collections
    A, E, fra, level_rule, plan = _tools()
    ways = [{'route': 'A1', 'dir': 'F'}, {'route': 'B1', 'dir': 'B'}, {'route': 'C1', 'dir': 'FB'}, {'route': 'D1', 'dir': None}]
    with published({'dir': 'F'}, ways[1:]) as (_root, nav, _rad, _fra):
        def legacy(fl, airway, directed):
            g = collections.defaultdict(list)
            for e in nav.edges:
                if airway and e['route'] != airway:
                    continue
                if fl is not None and not nav.level(e, fl):
                    continue
                if not directed or e.get('dir') != 'B':
                    g[e['a']].append((e['b'], e))
                if not directed or e.get('dir') != 'F':
                    g[e['b']].append((e['a'], e))
            return dict(g)
        bad = []
        for fl in (None, 340, 350, 700):
            for airway in (None, 'A1', 'B1', 'C1', 'D1', 'Z9'):
                for directed in (True, False):
                    if dict(nav.graph(fl, airway, directed)) != legacy(fl, airway, directed):
                        bad.append((fl, airway, directed))
        c.eq((len(nav.edges), bad), (4, []), 'the four records with no published permission give the same graph as before, for every level, airway filter and direction (a one-way segment only in its direction)', what='graph')
        w = {'route': 'A1', 'lower': 10000, 'upper': 66000, 'dir': 'F', 'a': {'id': 'ABCDE'}, 'b': {'id': 'FGHIJ'}}
        c.eq(A.record(w, 1, 2, 98.5, 'zz', '2026-11-26'), dict(a=1, b=2, route='A1', lower=10000, upper=66000, dir='F', nm=98.5, zone='zz', source_cycle='2026-11-26'), 'the edge record of a legacy record is the dict that the engine built inline', what='record')
        w['directionFloors'] = {'F': 11000}
        c.eq(A.record(w, 1, 2, 98.5, 'zz', '2026-11-26')['directionFloors'], {'F': 11000}, 'a record that carries a published field keeps it', what='record with metadata')


@case('K1035', 'Airway permissions (10): the three reasons of the screen for the published directional permissions — `airway_published_series`, `airway_direction_metadata`, `airway_series_unread` — are written in the four languages (the words of the ergonomist: « un niveau {series} est publié dans ce sens », « restrictions par sens illisibles », « niveaux publiés par sens non interprétés »), name the airway and the points, never leave a brace or the raw French text, and fall back on the raw text when the series is not odd or even',
      'K', static=True, tags=('fra-tools',),
      rule='SOG-0770 (the user\'s commit c0d1ffb4c, `tests/test_airway_reasons.mjs`: 16 checks in four languages, run by node) and the words of the ergonomist (1 Dec 2026, aligned on `level_semicircular`)')
def k1035(c):
    import shutil
    import subprocess
    from lib import Skip
    node = shutil.which('node')
    if not node:
        raise Skip('node is not here')
    reasons = (ROOT / 'modules' / 'fuel' / 'route_reasons.js').resolve().as_uri()
    script = r"""import assert from 'node:assert/strict';
const { compose, ROWS } = await import(process.argv[2]);
const codes = ['airway_published_series', 'airway_direction_metadata', 'airway_series_unread'];
const languages = ['fr', 'en', 'de', 'es'];
const expected = ['impair', 'odd', 'ungerade', 'impar'];
let checks = 0;
for (const [index, lang] of languages.entries()) {
  const t = (row, vars = {}) => row[index].replace(/\{(\w+)\}/g, (_match, key) => vars[key] ?? `{${key}}`);
  for (const code of codes) {
    assert.equal(ROWS[code].length, 4);
    const text = compose({ code, values: { from: 'ABCDE', to: 'FGHIJ', via: 'A1', fl: 340, series: 'odd' }, text: 'FRENCH_RAW' }, t, lang);
    assert.ok(text.includes('ABCDE') && text.includes('FGHIJ') && text.includes('A1'));
    assert.ok(!text.includes('{') && !text.includes('FRENCH_RAW'));
    if (code === 'airway_published_series') assert.ok(text.includes(expected[index]));
    checks++;
  }
  const fallback = compose({ code: 'airway_published_series', values: { from: 'ABCDE', to: 'FGHIJ', via: 'A1', fl: 340, series: 'invented' }, text: 'FRENCH_RAW' }, t, lang);
  assert.ok(fallback.endsWith('RAW'));
  checks++;
}
console.log(checks + ' directional reason checks passed (four languages)');
"""
    import tempfile
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        js = Path(td) / 'reasons.mjs'
        js.write_text(script, encoding='utf-8')
        out = subprocess.run([node, str(js), reasons], capture_output=True, encoding='utf-8', timeout=60)
    c.eq((out.returncode, out.stdout.strip(), out.stderr[-300:]), (0, '16 directional reason checks passed (four languages)', ''), 'the four rows of each reason, the names of the airway and of the points, no brace, no raw French text, the raw text kept for a series that is not odd or even', what='node')


@case('K1051', 'Airway permissions (11): the gain of reader version 32 is the one of the sources that PUBLISH the levels by direction — the sources are DERIVED from the profiles (the ones whose layout declares `directionMode`), never listed by hand nor taken from « everything built before 32 »; a country outside has NO gain and stays plainly up to date; the gesture is the re-reading; the words are a fragment in the four languages, with no key of consequence',
      'K', static=True, tags=('airway-permissions',),
      rule='SOG-0770 (the ergonomist, 1 Dec 2026): « seules les zones dont la source PUBLIE ces niveaux par sens passent au vert strié ; une zone dont le lecteur ne les lit pas reste verte ; le geste est Relire ce pays, jamais Mettre à jour ; les quatre langues et un cas qui dit la portée »')
def k1051(c):
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import base_gains as G
    from aip import sources
    gain = [g for g in G.GAINS if g['id'] == 'v32-airway-level-series']
    c.eq(len(gain), 1, 'the table has the line of version 32', what='line')
    g = gain[0]
    profiles = sources.load()
    wanted = sorted(i for i, p in profiles.items() if (p.get('layout') or {}).get('directionMode'))      # a profile that declares how the direction of its airways is read: the reader keeps the direction, the series, the floors and the bands
    c.eq((sorted(g['sources']), 'zones' not in g, g['since'], g['kind']), (wanted, True, 32, 'absent'), 'the scope is the list of the sources whose profile declares `directionMode`, DERIVED from the profiles (twelve: a profile added later with its direction joins the scope, a source without one never does) — no « all that was built before 32 »', what='scope')
    zone = {i: p['zone'] for i, p in profiles.items()}
    for source in wanted:
        got = G.pending(zone[source], 31, [source], lambda x: True)
        c.eq(([x['id'] for x in got['redo']], got['update']), (['v32-airway-level-series'], []), f'{zone[source]}: built by the reader 31 and holding a file of {source}: a re-reading is offered (the sources are on the workstation: no download), never an update', what='redo ' + source)
    outside = sorted({(zone[i], i) for i in profiles if i not in wanted and profiles[i].get('contents')})
    leaks = [(z, i) for z, i in outside if any(x['id'] == 'v32-airway-level-series' for x in G.pending(z, 31, [i], lambda x: True)['redo'] + G.pending(z, 31, [i], lambda x: True)['update'])]
    c.eq(leaks, [], 'a country whose source does not read these columns (all the other profiles) has NO gain of version 32: it stays plainly up to date', what='outside')
    c.eq([x['id'] for x in G.pending('cz', 32, ['anscr'], lambda x: True)['redo']], [], 'a country already read by version 32 has nothing to re-read', what='current')
    c.eq([x['id'] for x in G.pending('cz', 31, [], lambda x: True)['redo']], [], 'a country with no file of the sources on the workstation is not offered the gain', what='no file')
    pub = G.public(g)
    fragment = lambda v: isinstance(v, list) and len(v) == 4 and all(isinstance(x, str) and x.strip() and x[0] != ' ' and not x.endswith('.') and x.endswith(')') for x in v)
    c.eq((fragment(pub['label']), sorted(pub), 'consequence' in g, pub['kind']), (True, ['id', 'kind', 'label'], False, 'absent'), 'the words are a FRAGMENT in each of the four languages [fr, en, de, es], in the form of the lines of versions 29 to 31, and the table carries no key of consequence', what='words')
    c.eq(pub['label'][0], 'niveaux des voies publiés par sens (absents aujourd’hui)', 'the fragment of the ergonomist, in French', what='fr')
    c.eq(sorted(z for z, i in {(zone[s], s) for s in wanted} if G.pending(z, 31, [i], lambda x: True)['redo']), ['at', 'ch', 'cz', 'dk', 'ee', 'fi', 'it', 'lv', 'nl', 'no', 'si', 'sk'], 'the zones touched, in clear: Austria, Switzerland, Czech Republic, Denmark, Estonia, Finland, Italy, Latvia, Netherlands, Norway, Slovenia, Slovakia', what='zones')


@case('K1213', 'Airway permissions (12): the reason for a level refused by a published CEILING, from end to end in the engine — on an invented base whose leg carries a ceiling FL240, the typed route at FL240 has no violation and at FL250 has ONE: the exact text « Tronçon A1 ABCDE–FGHIJ : niveau FL250 hors de la bande FL100–FL240 de la voie, au-dessus du plafond FL240 (cycle 2026-11-26, zone zz) », and the bounds of the leg of the answer are the bounds APPLIED (the ceiling), not those of the column',
      'K', static=True, tags=('airway-permissions',),
      rule='SOG-0777 (the ergonomist, 2 Dec 2026, point 3): the phrase that v3 says for a level refused by the upper bound of a leg, and whether the bounds written are those of the note')
def k1213(c):
    A, E, fra, level_rule, plan = _tools()
    facts = {'dir': 'F', 'directionBands': {'F': {'upper': 24000, 'upperExclusive': False}}}
    with published(facts=facts) as (root, _nav, rad_file, fra_file):
        ok = plan.compute(request(fl=240), str(root), str(rad_file), str(fra_file))['primary']
        bad = plan.compute(request(fl=250), str(root), str(rad_file), str(fra_file))['primary']
    leg = next(l for l in bad['legs'] if l.get('via') == 'A1')
    c.eq(([v['code'] for v in ok['violations']], [(v['code'], v['text']) for v in bad['violations']], (leg['lower'], leg['upper'])),
         ([], [('other', 'Tronçon A1 ABCDE–FGHIJ : niveau FL250 hors de la bande FL100–FL240 de la voie, au-dessus du plafond FL240 (cycle 2026-11-26, zone zz)')], (10000, 24000)),
         'FL240 is the inclusive cap: open; FL250: the exact text; the bounds applied (the cap, not the column 66000)', what='ceiling reason')


@case('K1214', 'Airway permissions (13): the reason for a level under a published FLOOR (an explicit MEA), from end to end in the engine — on an invented base whose leg carries a floor of 12,000 ft, the typed route at FL120 has no violation and at FL110 has ONE: « A1 ABCDE–FGHIJ : Profil minimum 11000 ft sous le plancher 12000 ft (écart 1000 ft). », and the lower bound of the leg of the answer is the floor APPLIED (12,000), not the column\'s (10,000)',
      'K', static=True, tags=('airway-permissions',),
      rule='SOG-0777 (the ergonomist, 2 Dec 2026, point 3 for the two bounds): the phrase that v3 says for a level refused by the lower bound of a leg, and whether the bound written is the one of the note')
def k1214(c):
    A, E, fra, level_rule, plan = _tools()
    facts = {'dir': 'F', 'directionFloors': {'F': 12000}}
    with published(facts=facts) as (root, _nav, rad_file, fra_file):
        ok = plan.compute(request(fl=120), str(root), str(rad_file), str(fra_file))['primary']
        bad = plan.compute(request(fl=110), str(root), str(rad_file), str(fra_file))['primary']
    leg = next(l for l in bad['legs'] if l.get('via') == 'A1')
    c.eq(([v['code'] for v in ok['violations']], [(v['code'], v['text']) for v in bad['violations']], (leg['lower'], leg['upper'])),
         ([], [('other', 'A1 ABCDE–FGHIJ : Profil minimum 11000 ft sous le plancher 12000 ft (écart 1000 ft).')], (12000, 66000)),
         'FL120 is the floor: open; FL110: the exact text; the bound applied (the floor 12000, not the column 10000)', what='floor reason')
