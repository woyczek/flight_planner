"""Area K - the published DIRECTIONAL permissions of the airways, read by the route engine (`tools/route_engine/airway_permissions.py`; taken from the user's own commit c0d1ffb4c of 1 December 2026, SOG-0770).

The series (`levelDirections`), the floors (`directionFloors`) and the bands (`directionBands`) that the readers keep in the data (SOG-0742) are now READ by the engine: F and B refer to the order of the points of the source, never to the magnetic track; a band is intersected with the original bounds (an exclusive bound is moved inward by one foot); records with different permissions are not merged; a malformed field closes the permission and the check of a written route says « unverifiable »; a record with no such field keeps the legacy behaviour. The cases are the user's offline witnesses, kept as they were written (the same invented published base and the same expected values), moved from `tests/test_airway_permissions.py` to the frame of the suite: every airport, point and airway is INVENTED (`ZZAA`, `ZZBB`, `ABCDE`, `FGHIJ`, `A1`, `B1`).

Rules covered
  * K1026 a published base survives the loading and each source direction is oriented by the order of its points, with its floor and its band; K1027 the search avoids the airway whose published series does not admit the cruising level; K1028 the check of a written route enforces the series; K1029 the reverse direction and the exclusive boundary; K1030 two source records are not lost and the one whose band admits the filed level is selected; K1031 an invalid field and a giant number never open a permission; K1032 a published series overrides the compass fallback and caps without a French table; K1033 a plateau inside a long leg is checked, a climb alone is not; K1303 from end to end: the real engine job behind the Fuel screen, and the sentence read there. K2090 a data folder without a navigation base: a typed error with its code, never a path. K2091 a segment marked « verify » (read from the HTML pages only) stays in the graph and each route that takes it says so (`verify_segments`). K2092–K2094 a malformed segment (an end null or of another type, an end without identifier, a segment without its airway name) is skipped and counted (`skipped_segments`), never raised. K2095 a bound that is a list or an object never breaks the de-duplication of the segments.
"""
import copy
import gzip
import json
import re
import sys
import tempfile
from contextlib import contextmanager
from datetime import date, timedelta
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
def published(facts=None, alternatives=(), meta=None, column=None, near=False, patch_text=None, ends=('ZZAA', 'ZZBB'), cycle='2026-11-26'):
    A, E, fra, level_rule, plan = _tools()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        root = Path(temp)
        folder = root / 'sia/base/zz' / cycle
        folder.mkdir(parents=True)
        nodes = {'ABCDE': {'id': 'ABCDE', 'lat': 0, 'lon': 3}, 'FGHIJ': {'id': 'FGHIJ', 'lat': 0, 'lon': 7}}
        way = dict(route='A1', a=nodes['ABCDE'], b=nodes['FGHIJ'], **dict({'lower': 10000, 'upper': 66000}, **(column or {})), **copy.deepcopy(FACTS if facts is None else facts))
        files = {'aeroindex': {'fields': ['icao', 'name', 'lat', 'lon', 'elev', 'bearing', 'magVar'],
                               'rows': [[ends[0], 'INVENTED A', 0, 2.5 if near else 0, 100, 0, 0], [ends[1], 'INVENTED B', 0, 7.5 if near else 10, 100, 0, 0]]},
                 'points': list(nodes.values()), 'navaids': [], 'vrp': [],
                 'airways': [way, *[dict(way, **copy.deepcopy(f)) for f in alternatives]]}
        for kind, data in files.items():
            text = json.dumps({'schema': 2, 'zone': 'zz', 'cycle': cycle, 'kind': kind, 'data': data})
            (folder / (kind + '.json')).write_text(patch_text(kind, text) if patch_text else text, encoding='utf-8')
        if meta is not None:
            (folder / 'meta.json').write_bytes(meta if isinstance(meta, bytes) else json.dumps(meta).encode('utf-8'))
        (root / 'route').mkdir()
        rad_file, fra_file = root / 'route/rad.json.gz', root / 'route/fra.json.gz'
        book = {'file': 'invented.xlsx', 'title': 'INVENTED RAD', 'start': cycle, 'end_exclusive': (date.fromisoformat(cycle) + timedelta(days=28)).isoformat(), 'sha256': '0' * 64,
                'sheets': {name: [] for name in ('Annex 1', 'Annex 2B', 'Annex 3A Conditions', 'Annex 3B DCT', 'Annex 3B FRA LIM')}}
        for target, content in ((rad_file, [book]), (fra_file, [])):
            with gzip.open(target, 'wt', encoding='utf-8') as stream:
                json.dump(content, stream)
        with patch.object(E, 'DATA_DIR', str(root)), patch.object(fra, 'FRA_FILE', str(fra_file)):
            nav = E.Nav(root, date.fromisoformat(cycle) + timedelta(days=5))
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
    from route_engine import view
    leg = next(l for l in bad['legs'] if l.get('via') == 'A1')
    c.eq([(r['code'], r['values']) for r in view.segment(leg)['reasons']], [(v['code'], v['values']) for v in bad['violations']],
         'SOG-0787: the leg says the published series with the code and the values of the rule, not the French text alone', what='leg reason')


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
    declared = sorted(i for i, p in profiles.items() if (p.get('layout') or {}).get('directionMode'))
    c.eq([i for i in G.BORN_WITH_SERIES if i not in declared], [], 'a source said born with the series (reader written after version 32: no build of version 31 exists for it) declares `directionMode` itself', what='born')
    wanted = [i for i in declared if i not in G.BORN_WITH_SERIES]      # a profile that declares how the direction of its airways is read: the reader keeps the direction, the series, the floors and the bands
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
         ([], [('level_above_ceiling', 'Tronçon A1 ABCDE–FGHIJ : niveau FL250 hors de la bande FL100–FL240 de la voie, au-dessus du plafond FL240 (cycle 2026-11-26, zone zz)')], (10000, 24000)),
         'FL240 is the inclusive cap: open; FL250: the exact text, now with its code `level_above_ceiling` (SOG-0779); the bounds applied (the cap, not the column 66000)', what='ceiling reason')
    from route_engine import view
    c.eq([(r['code'], r['values']) for r in view.segment(leg)['reasons']], [(v['code'], v['values']) for v in bad['violations']],
         'SOG-0787: the leg of the answer says its reason with the code and the values of the rule: one finding, one phrase', what='leg reason')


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
         ([], [('level_below_floor', 'A1 ABCDE–FGHIJ : Profil minimum 11000 ft sous le plancher 12000 ft (écart 1000 ft).')], (12000, 66000)),
         'FL120 is the floor: open; FL110: the exact text, now with its code `level_below_floor` (SOG-0779); the bound applied (the floor 12000, not the column 10000)', what='floor reason')
    from route_engine import view
    c.eq([(r['code'], r['values']) for r in view.segment(leg)['reasons']], [(v['code'], v['values']) for v in bad['violations']],
         'SOG-0787: the leg of the answer says its reason with the code and the values of the rule: one finding, one phrase', what='leg reason')


def _base_of(meta=None):
    A, E, fra, level_rule, plan = _tools()
    from route_engine import view
    with published(meta=meta) as (root, _nav, rad_file, fra_file):
        return view.to_view(plan.compute(request(), str(root), str(rad_file), str(fra_file)), request())


@case('K1216', 'Airway permissions (14): the answer of the engine says the base it was computed on, `base: { zones: { <id>: <8 hex> } }` (SOG-0778, one stamp PER zone) — on an invented base, the zone that served has an 8-digit stamp, the same base gives the same stamp, and a meta.json that differs (the parser version, a missing file, a file over the bound) gives another one; the answer carries no path and no text of the file',
      'K', static=True, tags=('airway-permissions',),
      rule='SOG-0778 (the ergonomist, 2 Dec 2026): the stamp of the base in the answer of the engine, a closed value that the screen compares and never shows')
def k1216(c):
    one = _base_of({'parserVersion': 31, 'note': 'INVENTED'})
    again = _base_of({'parserVersion': 31, 'note': 'INVENTED'})
    other = _base_of({'parserVersion': 32, 'note': 'INVENTED'})
    none = _base_of(None)
    big = _base_of(b'{"parserVersion": 31, "pad": "' + b'x' * 300000 + b'"}')
    stamps = [r['base'] for r in (one, again, other, none, big)]
    c.eq((sorted(stamps[0]), sorted(stamps[0]['zones']), bool(re.fullmatch(r'[0-9a-f]{8}', stamps[0]['zones']['zz']))), (['zones'], ['zz'], True), 'one zone served; its stamp is 8 hexadecimal digits; no overall stamp and nothing else is in the value', what='form')
    c.eq((stamps[0] == stamps[1], len({s['zones']['zz'] for s in stamps})), (True, 4), 'the same base, the same stamp; a version, an absent file and a file over the bound make FOUR stamps in all', what='stability and difference')
    c.eq(('INVENTED' in json.dumps(one['base']), tempfile.gettempdir() in json.dumps(one['base'])), (False, False), 'no text of the file and no path in the stamp', what='closed value')
    _tools()
    from route_engine import base_stamp as S
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        folder = Path(temp) / '2026-11-26'
        folder.mkdir()
        (folder / 'meta.json').mkdir()
        directory = S.meta_of(folder)
        (folder / 'meta.json').rmdir()
        (folder / 'meta.json').write_text('{"parserVersion": 31}', encoding='utf-8')
        plain = S.meta_of(folder)
        (folder / 'meta.json').unlink()
        (Path(temp) / 'real.json').write_text('{"parserVersion": 31}', encoding='utf-8')
        try:
            (folder / 'meta.json').symlink_to(Path(temp) / 'real.json')
            link = S.meta_of(folder)
        except (OSError, NotImplementedError):
            link = (None, 'none')      # no right to make a link on this workstation: the refusal is the same value
        (folder / 'meta.json').unlink(missing_ok=True)
        (folder / 'meta.json').write_text('{"parserVersion": NaN}', encoding='utf-8')
        nan = S.meta_of(folder)
    c.eq((directory, link, plain[0], plain[1] not in ('none', 'big', 'bad'), nan), ((None, 'none'), (None, 'none'), 31, True, (None, 'bad')), 'a directory or a link named meta.json is not read (none); an ordinary file is; a NaN is unreadable (bad)', what='ordinary file only')


@case('K1217', 'Airway permissions (15): what enters the stamp of the base and what does not (SOG-0778) — the zones that served a route (its legs, its two aerodromes), the table of levels of France when `fr` served; never the X-Plane fallback, the NAT layer, a zone that no leg used; at most 60 zones; the union of the routes of an answer',
      'K', static=True, tags=('airway-permissions',),
      rule='SOG-0778 (the ergonomist, 2 Dec 2026): `levels_fr` enters the stamp when the zone `fr` served, the zones are identifiers, sorted, bounded, the fallback stays out')
def k1217(c):
    _tools()
    from route_engine import base_stamp as S

    def zone(name, sources=None):
        return {'zone': name, 'cycle': '2026-11-26', 'sources': sources or [f'/invented/sia/base/{name}/2026-11-26/airways.json']}

    class Nav:
        data_dir = '/invented'
        coverage = [zone('fr'), zone('ed'), zone('zz', ['xplane']), {'zone': 'nat', 'cycle': None, 'sources': []}]
        ad_zone = {'LFAA': 'fr', 'EDAA': 'ed'}

    def route(zones, dep='LFAA', arr='LFAA', **extra):
        return {'ok': True, 'dep': dep, 'arr': arr, 'legs': [dict({'source_zone': z}, **extra) for z in zones]}

    table = {'cycle': '2026-11-26', 'lower': [[1, 3], [2, 4]], 'upper': [[5], [6]]}

    def parts(result, level_table=table):
        with patch.object(S.level_rule, 'load', return_value=level_table):
            return S.parts_of(Nav, result)
    fp = lambda p: S.answer([p])['zones']['fr']
    france, france2, nothing = parts(route(['fr'])), parts(route(['fr']), dict(table, lower=[[1, 3], [2, 6]])), parts(route(['fr']), None)
    c.eq((sorted(france), fp(france) != fp(france2), fp(france) != fp(nothing)), (['fr', 'levels_fr'], True, True), 'France served: the table of levels is in the stamp; another table, or none, is another stamp', what='levels_fr')
    foreign = parts(route(['ed', 'nat', 'qq'], 'EDAA', 'XXXX'))
    fallback = parts(route(['ed', 'ed'], 'XXXX', 'XXXX', src='xplane'))
    c.eq((sorted(foreign), sorted(S.answer([foreign])['zones']), fallback), (['ed'], ['ed'], {}), 'a zone with its base: in; NAT, a zone with no base read (an unknown name), an aerodrome without a zone: out; the legs of the X-Plane fallback: out; the table of France is not in the stamp when `fr` did not serve', what='scope')
    fallback_zone = parts(route(['zz'], 'XXXX', 'XXXX'))
    c.eq((fallback_zone, parts({'ok': False, 'legs': route(['fr'])['legs']}), parts(None)), ({}, {}, {}), 'a zone that the fallback alone covers has no base read; a route that did not come out serves nothing', what='no base')
    union = S.answer([france, foreign, None, {}, 'x'])
    c.eq((sorted(union['zones']), S.answer([{}, {}])), (['ed', 'fr'], None), 'the union of the routes of an answer; none served: no stamp', what='union')
    c.eq((S.answer([foreign])['zones']['ed'], S.answer([france])['zones']['fr']), (union['zones']['ed'], union['zones']['fr']), 'ONE stamp PER zone: the stamp of a zone is the same whichever other zones the route served (two routes on one base do not disagree)', what='independence')
    many = {f'z{n:02d}': f'z{n:02d}|c|1|s' for n in range(80)}
    c.eq((len(S.answer([many])['zones']), sorted(S.answer([{'Bad Id': 'x', 'ok1': 'ok1|c|1|s'}])['zones'])), (60, ['ok1']), 'at most 60 zones; an identifier that is not one is dropped', what='bounds')


@case('K1218', 'Airway permissions (16): the reason for a level outside the bounds of a leg carries a CODE and closed VALUES, and says whether the bound APPLIED comes from a NOTE of the leg or from the COLUMN (SOG-0779) — a ceiling FL240 of the note: `level_above_ceiling`, `note: true`, `upper_from_note` true on the leg; the same ceiling in the column: `note: false`, `upper_from_note` false; the same for the floor 12,000 ft and `level_below_floor`; a note LOOSER than the column is the column',
      'K', static=True, tags=('airway-permissions',),
      rule='SOG-0779 (the ergonomist, 2 Dec 2026): two codes for the reason of a level outside the bounds, and « Borne publiée en note pour ce tronçon. » only when the bound applied is that of a note')
def k1218(c):
    A, E, fra, level_rule, plan = _tools()

    def verdict(fl, **kw):
        with published(**kw) as (root, _nav, rad_file, fra_file):
            r = plan.compute(request(fl=fl), str(root), str(rad_file), str(fra_file))['primary']
        leg = next(l for l in r['legs'] if l.get('via') == 'A1')
        return [(v['code'], v['values']) for v in r['violations']], (leg.get('lower_from_note'), leg.get('upper_from_note'))

    base = {'via': 'A1', 'from': 'ABCDE', 'to': 'FGHIJ', 'cycle': '2026-11-26', 'zone': 'zz', 'gap_ft': 1000}
    col = lambda ft: {'kind': 'col', 'value': ft}
    above = dict(base, fl=250, legs=1)
    below = dict(base, fl=110)
    c.eq(verdict(250, facts={'dir': 'F', 'directionBands': {'F': {'upper': 24000}}}), ([('level_above_ceiling', dict(above, low=col(10000), high={'kind': 'fl', 'value': 240}, note=True))], (False, True)), 'a ceiling of the note: the code, the closed values, the bound comes from the note and is published as a LEVEL (`fl`, 240); the column floor has no unit kept (`col`, in feet)', what='ceiling, note')
    c.eq(verdict(250, facts={'dir': 'F'}, column={'upper': 24000}), ([('level_above_ceiling', dict(above, low=col(10000), high=col(24000), note=False))], (None, None)), 'the same ceiling in the column: `note` false, no mark on the leg, and its unit is not kept by the readers: `col`, 24,000 in feet', what='ceiling, column')
    c.eq(verdict(110, facts={'dir': 'F', 'directionFloors': {'F': 12000}}), ([('level_below_floor', dict(below, low={'kind': 'ft', 'value': 12000}, high=col(66000), note=True))], (True, False)), 'a floor of the note (an explicit MEA): the code `level_below_floor`, the bound comes from the note and is published in FEET (`ft`, 12,000: never converted to a level)', what='floor, note')
    c.eq(verdict(110, facts={'dir': 'F'}, column={'lower': 12000}), ([('level_below_floor', dict(below, low=col(12000), high=col(66000), note=False))], (None, None)), 'the same floor in the column: `note` false, unit `col`', what='floor, column')
    c.eq(verdict(250, facts={'dir': 'F'}, column={'lower': 0, 'upper': 24000})[0], [('level_above_ceiling', dict(above, low={'kind': 'sfc', 'value': 0}, high=col(24000), note=False))], 'a floor on the ground (`lower` 0): `low` is `sfc` (value 0), and BOTH bounds of the band are in the values, each with its published unit, so that the phrase can write « bande SFC–FL240 » or « 11 000 ft–FL240 »', what='the two bounds with their unit')
    c.eq(verdict(250, facts={'dir': 'F', 'directionBands': {'F': {'upper': 30000}}}, column={'upper': 24000})[1], (False, False), 'a note LOOSER than the column (ceiling 30,000 over a column of 24,000): the bound applied is that of the column, `upper_from_note` false', what='looser note')


@case('K1220', 'Airway permissions (17): a bound that is no finite number never breaks the engine — an `airways.json` of the data folder with `"upper": 1e400` (Python reads `inf`; the reader of the data refuses only the word Infinity), `"lower": 1e400` or an integer of 400 digits gives a verdict (unverifiable: `airway_direction_metadata`, the rule of a malformed note, K1031), never an OverflowError, and the profile, called with such a bound, writes `null` for it',
      'K', static=True, tags=('airway-permissions',),
      rule='SOG-0779 (Security, 2 Dec 2026, measured): `_fl` and the gap were applied to every numeric leg: a bound of 1e400 raised OverflowError in `flight_profile.build` (the parent passed); an integer of 400 digits raised in the search itself')
def k1220(c):
    A, E, fra, level_rule, plan = _tools()
    from route_engine import flight_profile as FP
    out = {}
    for name, kw in (('upper 1e400', dict(column={'upper': 424242}, patch_text=lambda kind, text: text.replace('424242', '1e400'))),
                     ('lower 1e400', dict(column={'lower': 424242}, patch_text=lambda kind, text: text.replace('424242', '1e400'))),
                     ('lower -1e400', dict(column={'lower': 424242}, patch_text=lambda kind, text: text.replace('424242', '-1e400'))),
                     ('upper 10**400', dict(column={'upper': 10 ** 400})), ('lower 10**400', dict(column={'lower': 10 ** 400}))):
        try:
            with published(facts={'dir': 'F'}, **kw) as (root, _nav, rad_file, fra_file):
                r = plan.compute(request(fl=350), str(root), str(rad_file), str(fra_file))['primary']
            out[name] = (r.get('ok'), r['verdict'], [v['code'] for v in r['violations']], 'airway_direction_metadata' in [v['code'] for v in r['unverifiable']])
        except Exception as exc:      # noqa: BLE001 : the case says WHICH one raised
            out[name] = ('raised', type(exc).__name__)
    c.eq(out, {name: (True, 'unverifiable', [], True) for name in ('upper 1e400', 'lower 1e400', 'lower -1e400', 'upper 10**400', 'lower 10**400')},
         'no raise on any of the five; the airway is closed like a malformed note: the verdict is « unverifiable », no violation', what='data with a bound that is no number')
    leg = {'via': 'A1', 'start': {'id': 'ABCDE', 'lat': 0, 'lon': 3}, 'end': {'id': 'FGHIJ', 'lat': 0, 'lon': 7}, 'nm': 240, 'lower': 10000, 'upper': float('inf'), 'kind': 'AIRWAY', 'source_zone': 'zz', 'source_cycle': '2026-11-26'}
    try:
        profile = FP.build([dict(leg)], 0, 0, 350)
        raised = None
    except Exception as exc:      # noqa: BLE001
        profile, raised = None, type(exc).__name__
    c.eq((raised, FP._fl(float('inf')), FP._fl(10 ** 400), FP._fl(float('nan')), FP._fl(24000), FP._bound(float('inf'), None), FP._bound(10 ** 400, 'fl', True), FP._bound(0, None, True), FP._bound(11000, 'ft'), FP._bound(float('-inf'), None, True), FP._bound(float('nan'), 'fl'), FP._bound(True, None), FP._bound(10_000_001, None)),
         (None, None, None, None, 240, None, None, {'kind': 'sfc', 'value': 0}, {'kind': 'ft', 'value': 11000}, None, None, None, None), 'the profile called with a ceiling of infinity does not raise; `_fl` and `_bound` give null for what is no finite number of ±10,000,000 ft (inf, -inf, NaN, a giant integer, a boolean)', what='profile and helpers')

_SAID_1303 = {'fr': 'ABCDE → FGHIJ, A1, FL280 : un niveau impair est publié dans ce sens',
              'en': 'ABCDE → FGHIJ, A1, FL280: an odd level is published in this direction',
              'de': 'ABCDE → FGHIJ, A1, FL280: eine ungerade Flugfläche ist in dieser Richtung veröffentlicht',
              'es': 'ABCDE → FGHIJ, A1, FL280: se publica un nivel impar en este sentido'}


@case('K1303', 'Airway permissions, END TO END: on an invented base whose airway publishes the ODD series in the direction flown, « Contrôler » in Fuel runs the REAL engine job `route/compute` of the launcher — at FL270 no segment is faulty; at FL280 the segment of the airway is red and the DISPLAYED broken rule says « un niveau impair est publié dans ce sens », with the points, the airway and the level',
      'K', tags=('fuel', 'airway-permissions'), designs=('standard',), screens=False, langs4=True,
      rule='SOG-0770 (the ergonomist, 1 Dec 2026, train 32): one case from end to end on invented data — K1026–K1033 cover the engine and K1035 the text, each on its side')
def k1303(c):
    from cases import fuel as F
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    from regen import route as R
    cycle = F._in_force()                                      # the invented base and RAD are the ones in force on the day of the run

    class Job:
        def step(self, *a, **k):
            pass

        def cancelled(self):      # the launcher's Job: route/compute reads the cancel at each stage of the engine (plan.compute(stop=…)); nothing is cancelled here
            return False

    with published(ends=('LFRS', 'LFML'), cycle=cycle) as (root, _nav, _rad, _fra):      # the aerodromes of the seeded flight, at INVENTED places
        asked, answers = [], []

        def engine(route):
            req = route.request
            if req.url.split('?')[0].endswith('/cancel'):
                return route.fallback()
            if req.method == 'POST':
                job = json.loads(req.post_data or '{}')
                if (job.get('set'), job.get('verb')) != ('route', 'compute'):
                    return route.fallback()
                args = R.check_compute(job.get('args'))         # the door of the launcher: the closed request
                asked.append(job.get('args'))
                answers.append(R.compute(Job(), args, {'data': str(root)}) if args else {'ok': False, 'reason': 'invalid', 'message': 'refused at the door'})
                return route.fulfill(status=200, content_type='application/json', body=json.dumps({'job': 'j%d' % len(answers)}))
            if not answers:
                return route.fallback()
            return route.fulfill(status=200, content_type='application/json',
                                 body=json.dumps({'id': 'j%d' % len(answers), 'state': 'done', 'step': '', 'done': 1, 'total': 1, 'unit': '', 'log': [], 'result': answers[-1]}))

        F._route_launcher(c, ['route/compute'])                 # the rest of the launcher (status, verbs, folders), invented
        c.context.route(re.compile(r'/__setup/regen/job'), engine)      # registered later: it takes the job first
        F.open_proc(c, aero_extra={'points': [{'id': 'ABCDE', 'lat': 46.4, 'lon': -0.5, 'type': 'RNAV'}, {'id': 'FGHIJ', 'lat': 44.6, 'lon': 3.2, 'type': 'RNAV'}]})
        F._route_typed(c, 'LFRS DCT ABCDE A1 FGHIJ DCT LFML')
        check = f'{F.FUEL} [data-do="rcheck"]'
        c.until(f"!!document.querySelector('{F.FUEL} [data-reng]:not([hidden]) [data-do=rcheck]')", timeout=10000, what='the button « Contrôler »')
        red = f"[...document.querySelectorAll('{F.FUEL} [data-segerr]')].map(e => e.dataset.segerr)"
        # FL270, the seeded level: odd, admitted
        c.tap(check)
        c.until(f"!!document.querySelector('{F.FUEL} [data-routealts] [data-rlimits]')", timeout=20000, what='the answer of the engine at FL270')
        c.settle()
        first = answers[-1]
        c.eq((first.get('ok'), asked[-1]['action'], asked[-1]['fl'], [x for x in first.get('issues') or [] if x.get('code') == 'airway_published_series'], c.js(red)), (True, 'check', 270, [], []),
             'FL270 on the odd series: the real engine answers, no published series is broken, no segment is red', what='FL270')
        # FL280: even, refused
        F.to_step(c, 0)
        fl = f'{F.FUEL} input[data-k="fl"]'
        c.page.fill(fl, '280')
        c.page.locator(fl).blur()
        F.cf_doc(c, lambda d: (d.get('level') or {}).get('ft') == 28000, 'the level written in the flight')
        F.to_step(c, 1)
        n = len(answers)
        c.tap(check)
        c.until(f"document.querySelectorAll('{F.FUEL} [data-segerr]').length > 0", timeout=20000, what='a faulty segment at FL280')
        c.settle()
        c.eq((len(answers) > n, asked[-1]['fl'], [x['code'] for x in answers[-1].get('issues') or [] if x.get('code') == 'airway_published_series']), (True, 280, ['airway_published_series']),
             'the level of the flight is asked, the real engine finds the published series broken', what='FL280 engine')
        c.eq(c.js(red), ['ABCDE-FGHIJ'], 'one faulty segment, the leg of the airway', what='segment')
        said = f'{F.FUEL} [data-routealts] [data-reasons=violates] [data-reason=airway_published_series]'
        c.until(f"window.__t.shown(document.querySelector('{said}'))", what='the broken rule is on screen without a gesture')
        got = c.js(f"[...document.querySelectorAll('{said}')].map(e => e.textContent.replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim())")
        c.eq(got, [_SAID_1303[c.lang]], 'the DISPLAYED reason, in the language of the run: the points, the airway, the level, « un niveau impair est publié »', what='reason on screen')
        c.js(f"document.querySelector('{said}').scrollIntoView({{block: 'center'}})")
        c.shot(f'K1303_{c.design}_{c.width}_{c.lang}.png')


@case('K1322', 'Procedures: a SID with an altitude constraint that cannot be read (a giant whole number, NaN, Infinity, a text, no `ft`, not an object, a giant `ft2`) is said INCOMPLETE and is not flown without its constraint; the check '
      'of a written route that names it still answers. Witnesses: a readable constraint is kept on its leg, no constraint stays no constraint', 'K', static=True, tags=('airway-permissions',),
      rule='ordered by the relay, 3 Dec 2026: a giant whole number in data/proc raised OverflowError in the altitude profile and the whole check of a route taking the procedure was lost; only `airway_permissions.number` is '
           'accepted, and the procedure is said incomplete rather than its constraint dropped in silence')
def k1322(c):
    A, E, fra, level_rule, plan = _tools()

    def check(alt):
        with published() as (root, _nav, rad_file, fra_file):
            (root / 'proc/2026-11-26').mkdir(parents=True)
            points = [{'id': 'ZZSDX', 'lat': 0.2, 'lon': 1.5, 'leg': 'TF', 'alt': alt}, {'id': 'ABCDE', 'lat': 0, 'lon': 3, 'leg': 'TF', 'alt': None}]
            doc = {'cycle': '2026-11-26', 'procedures': [{'id': 'ZZAA-S1', 'name': 'ZZSID1', 'kind': 'SID', 'status': 'check', 'points': points}]}
            (root / 'proc/2026-11-26/ZZAA.json').write_text(json.dumps(doc), encoding='utf-8')
            asked = dict(request(fl=250), route='ZZAA ZZSID1 ABCDE A1 FGHIJ DCT ZZBB', use_procedures=True)
            try:
                answer = plan.compute(asked, str(root), str(rad_file), str(fra_file))['primary']
            except Exception as e:
                return type(e).__name__
        kept = [(l['node_constraints']['end_min'], l['node_constraints']['end_max']) for l in answer['legs'] if l.get('procedure_name') == 'ZZSID1'][:1]
        said = any(i['level'] == 'REVUE' and i['text'].startswith('ZZAA : aucune SID complète') and '1 incomplètes' in i['text'] for i in answer['issues'])
        return answer['procedure_coverage']['ZZAA'], kept, said

    usable = {'SID_total': 1, 'SID_usable': 1}
    c.eq(check({'type': 'min', 'ft': 4000}), (usable, [(4000, None)], False), 'a readable constraint: the SID is flown and its first leg carries it', what='readable')
    c.eq(check(None), (usable, [(None, None)], False), 'no constraint: the SID is flown, with none', what='none')
    damaged = {'giant': {'type': 'min', 'ft': 10 ** 400}, 'giant below zero': {'type': 'max', 'ft': -10 ** 400}, 'NaN': {'type': 'min', 'ft': float('nan')}, 'minus Infinity': {'type': 'max', 'ft': float('-inf')},
               'text': {'type': 'min', 'ft': '4000'}, 'no ft': {'type': 'min'}, 'not an object': 5, 'giant ft2': {'type': 'between', 'ft': 3000, 'ft2': 10 ** 400}}
    c.eq({name: check(alt) for name, alt in damaged.items()}, {name: ({'SID_total': 1, 'SID_incomplete': 1}, [], True) for name in damaged},
         'each damaged constraint: the check answers, the SID is counted incomplete, none of its legs is flown, and the review says it', what='damaged')


@case('K1324', 'Route engine (SOG-0795): a coordinate that is a giant whole number is no position, in a procedure point as in the published base — the check of a written route answers; a procedure point without a position is placed by its identifier '
      'as one that has none, else its procedure is incomplete; a spoiled row of the base changes nothing of the answer', 'K', static=True, tags=('airway-permissions',),
      rule='SOG-0795, ordered by the relay, 3 Dec 2026, on a defect AeroDB reported: a giant latitude raised OverflowError in `Nav.valid`, and both the check and the calculation of a route were lost')
def k1324(c):
    A, E, fra, level_rule, plan = _tools()
    huge = 10 ** 400
    c.eq([E.Nav.valid(p) for p in ({'lat': 45, 'lon': 3}, {'lat': huge, 'lon': 3}, {'lat': 45, 'lon': -huge}, {'lat': float('nan'), 'lon': 3}, {'lat': 45, 'lon': float('inf')}, {'lat': 90.5, 'lon': 3}, {'lat': '45', 'lon': 3})],
         [True] + [False] * 6, 'a position is two numbers within the bounds, whatever the size of a wrong one', what='valid')

    def check(points=None, patch_text=None):
        asked = request(fl=250)
        try:
            with published(patch_text=patch_text) as (root, _nav, rad_file, fra_file):
                if points:
                    (root / 'proc/2026-11-26').mkdir(parents=True)
                    doc = {'cycle': '2026-11-26', 'procedures': [{'id': 'ZZAA-S1', 'name': 'ZZSID1', 'kind': 'SID', 'status': 'check', 'points': points}]}
                    (root / 'proc/2026-11-26/ZZAA.json').write_text(json.dumps(doc), encoding='utf-8')
                    asked = dict(asked, route='ZZAA ZZSID1 ABCDE A1 FGHIJ DCT ZZBB', use_procedures=True)
                answer = plan.compute(asked, str(root), str(rad_file), str(fra_file))['primary']
        except Exception as e:
            return type(e).__name__
        if points:
            return answer['procedure_coverage']['ZZAA']
        return sorted(codes(answer)), [l.get('via') for l in answer['legs']]

    first, last = {'id': 'ZZSDX', 'lat': 0.2, 'lon': 1.5, 'leg': 'TF', 'alt': None}, {'id': 'ABCDE', 'lat': 0, 'lon': 3, 'leg': 'TF', 'alt': None}
    c.eq(check([dict(first, lat=huge), last]), {'SID_total': 1, 'SID_incomplete': 1}, 'a point the base does not hold, with a giant latitude: the check answers, the SID is incomplete', what='unknown point')
    c.eq(check([first, dict(last, lat=huge, lon=-huge)]), {'SID_total': 1, 'SID_usable': 1}, 'a point the base holds, with giant coordinates: placed by its identifier, the SID is flown', what='known point')

    def spoiled(kind, text):
        doc = json.loads(text)
        if kind == 'points':
            doc['data'].append({'id': 'ZZHUG', 'lat': huge, 'lon': 1})
        if kind == 'airways':
            doc['data'].append({'route': 'B9', 'a': {'id': 'ZZHUG', 'lat': huge, 'lon': 1}, 'b': {'id': 'ABCDE', 'lat': 0, 'lon': 3}, 'lower': 0, 'upper': 66000})
        if kind == 'aeroindex':
            doc['data']['rows'].append(['ZZHU', 'INVENTED C', 0, -huge, 0, 0, 0])
        return json.dumps(doc)

    witness = check()
    c.ok('A1' in witness[1], str(witness), 'the written route is checked on its airway (the case is not vacuous)')
    c.eq(check(patch_text=spoiled), witness, 'a spoiled point, airway and aerodrome row in the base: the same answer as without them', what='base')


@case('K1326', 'Route engine (SOG-0805): an aerodrome elevation that is a giant whole number is refused like any elevation out of bounds — the check and the calculation of a route answer and name the aerodrome — and no '
      'refused elevation enters the search for connection gaps; an elevation written as text, which the check accepts, is flown as its number', 'K', static=True, tags=('airway-permissions',),
      rule='SOG-0805, from the reservations of Security, validated by the ergonomist, ordered by the relay on 4 Dec 2026: a giant `elev` in the aerodrome index raised OverflowError and the whole check of a route was lost')
def k1326(c):
    A, E, fra, level_rule, plan = _tools()
    from route_engine import flight_profile, recovery
    huge = 10 ** 400

    def said(value):
        try:
            return flight_profile.elevation('ZZAA', value)
        except ValueError:
            return 'refused'
        except Exception as e:
            return type(e).__name__

    c.eq([said(v) for v in (None, -10, '1200', 30000, 30001, float('nan'), '1e400', huge, -huge, 10 ** 4000)], [0.0, -10.0, 1200.0, 30000.0] + ['refused'] * 6,
         'absent is 0, a number or its text within the bounds is read; everything else is refused, whatever its size', what='elevation')

    def compute(mode, elevations, read):
        def spoiled(kind, text):
            doc = json.loads(text)
            if kind == 'aeroindex':
                for row in doc['data']['rows']:
                    row[4] = elevations.get(row[0], row[4])
            return json.dumps(doc)

        try:
            with published(near=True, patch_text=spoiled) as (root, _nav, rad_file, fra_file):
                answer = plan.compute(dict(request(fl=250), mode=mode), str(root), str(rad_file), str(fra_file))['primary']
        except Exception as e:
            return type(e).__name__
        return read(answer)

    def check(mode, elevations):
        def read(answer):
            error = str(answer.get('error', ''))
            return bool(answer['legs']), next((icao for icao in ('ZZAA', 'ZZBB') if error.startswith(f'Élévation de {icao} : ')), error)

        return compute(mode, elevations, read)

    def flown(mode, elevations):
        return compute(mode, elevations, lambda answer: (bool(answer['legs']), (answer.get('profile') or {}).get('departure_ft'), (answer.get('profile') or {}).get('arrival_ft')))

    for mode in ('validate', 'calculate'):
        c.eq(check(mode, {}), (True, ''), f'{mode}: with readable elevations the route has its legs (the case is not vacuous)', what=mode + ' witness')
        c.eq((check(mode, {'ZZAA': huge}), check(mode, {'ZZBB': -huge})), ((False, 'ZZAA'), (False, 'ZZBB')),
             f'{mode}: a giant elevation of the departure or of the arrival: the engine answers, with no leg, and names the aerodrome', what=mode + ' giant')
        c.eq(flown(mode, {'ZZAA': '100', 'ZZBB': '-10'}), (True, 100.0, -10.0), f'{mode}: elevations written as text, which the check accepts, are flown as their numbers', what=mode + ' text')

    def gaps(value):
        with published() as (_root, nav, _rad, _fra):      # the aerodromes are far from the airway: only an invented FRA gateway is near the departure
            nav.nodes['gate'] = {'id': 'ZZGAT', 'lat': 0, 'lon': 0.2}
            nav.fra.records = [{'key': 'gate', 'enroute': 'E', 'terminal': '', 'dep': 'ZZAA', 'arr': '', 'lower': 30000}]
            nav.ads['ZZAA']['elev'] = value
            try:
                return sum(g.startswith('ZZAA : portes FRA proches au plancher minimal FL300') for g in recovery.terminal_gaps({'dep': 'ZZAA', 'arr': 'ZZBB'}, nav))
            except Exception as e:
                return type(e).__name__

    c.eq([gaps(v) for v in (None, 100, '100')], [1, 1, 1], 'a gateway whose floor cannot be reached from the ground is said, the elevation absent, a number or its text', what='gaps witness')
    c.eq([gaps(v) for v in (huge, -huge, -1000000, 'high')], [0, 0, 0, 0], 'a refused elevation proves nothing about the gateways: nothing is said of their floor, and nothing is raised', what='gaps refused')


@case('K2090', 'Route engine on a NEW workstation (no navigation base in the data folder): the calculation fails with a typed error and its CODE (`no_base`), its sentence constant — '
      'never the path of the disk, which carried the name of the Windows account up to the Fuel screen', 'K', static=True, tags=('fra-tools',),
      rule='The relay and Sécurisation, 22 Dec 2026 (route of Essais on a new workstation): « une erreur TYPÉE, sans chemin dans le message » ; a closed code, never a path nor a free text. '
           'Red before: ValueError « Base introuvable : <path of the data folder>/sia/base »')
def k2090(c):
    _A, _E, _fra, _level_rule, plan = _tools()
    with tempfile.TemporaryDirectory(prefix='K2090_Users_') as td:
        data = Path(td) / 'data'
        (data / 'sia').mkdir(parents=True)      # a data folder of a new workstation: nothing built, no sia/base
        got = None
        try:
            plan.compute(request(), str(data), str(data / 'rad.json'), None)
        except ValueError as e:
            got = e
        c.eq((type(got).__name__, getattr(got, 'code', None)), ('NoBase', 'no_base'), 'an empty data folder: the typed error, with its code for the screen', what='typed')
        leaks = [w for w in (td, str(data), Path(td).name, 'Users', ':\\', ':/', 'sia/base', 'sia\\base', 'K2090') if w in str(got)]
        c.eq(leaks, [], 'its sentence names no path: no drive, no folder of the account, no folder of the data', what='no path')


def _calc(root, rad_file, fra_file, mode='calculate'):
    _A, _E, _fra, _level_rule, plan = _tools()
    return plan.compute(dict(request(), mode=mode, alternatives=False), str(root), str(rad_file), str(fra_file))


def _verify_of(answer):
    p = answer['primary']
    return (p.get('ok'), [l['via'] for l in p.get('legs') or [] if l['via'] != 'DCT'], p.get('verify_segments'), [bool(l.get('verify')) for l in p.get('legs') or [] if l['via'] != 'DCT'])


@case('K2091', 'Route engine, α7 (the French airways read from the HTML pages of the eAIP): a segment marked « verify » (not yet cross-checked) STAYS in the graph — a new base must compute a route by '
      'the airways — and each route that takes at least one says it, `verify_segments` (the number of its segments marked verify; 0 without), its leg carrying `verify: true`; an official record of '
      'the same segment wins over its HTML copy, in either order', 'K', static=True, tags=('fra-tools',),
      rule='The ergonomist through the relay, 23 Dec 2026: « Le moteur GARDE les tronçons verify ; quand la route rendue en emprunte au moins un, la réponse le dit par un champ » ; '
           'Features writes ONE line under the route. Red before: the field did not exist')
def k2091(c):
    plain = {'dir': 'FB'}
    for mode in ('calculate', 'validate'):
        with published(near=True, facts=plain) as (root, _nav, rad_file, fra_file):
            c.eq(_verify_of(_calc(root, rad_file, fra_file, mode)), (True, ['A1'], 0, [False]), f'{mode}: no segment marked verify: the route by A1, and the field says 0', what=mode + ' witness')
        with published(near=True, facts=plain, column={'verify': True}) as (root, nav, rad_file, fra_file):
            kept = sum(1 for e in nav.edges if e.get('verify'))
            answer = _calc(root, rad_file, fra_file, mode)
            c.eq((kept, _verify_of(answer)), (1, (True, ['A1'], 1, [True])),
                 f'{mode}: the only airway is marked verify: it stays in the graph, the route takes it and says so', what=mode + ' verify')
            from route_engine import view
            screen = view.to_view(answer, dict(request(), mode=mode))
            c.eq([(a['verifySegments'], [s['via'] for s in a['segments'] if s.get('verify')]) for a in screen['alternatives']][:1], [(1, ['A1'])],
                 f'{mode}: the form of the Fuel screen says it too: `verifySegments` on the route, `verify` on its segment', what=mode + ' screen')
    for name, column, twin in (('official first', None, {'verify': True}), ('verify first', {'verify': True}, {'verify': False})):
        with published(near=True, facts=plain, column=column, alternatives=[twin]) as (root, nav, rad_file, fra_file):
            c.eq((len(nav.edges), _verify_of(_calc(root, rad_file, fra_file))), (1, (True, ['A1'], 0, [False])),
                 f'{name}: the official record and its HTML copy are one segment, the official one: the route is not marked', what=name)


_ENDS = ({'id': 'ABCDE', 'lat': 0, 'lon': 3}, {'id': 'FGHIJ', 'lat': 0, 'lon': 7})


def _with_bad(c, bad, what):
    """The bench with `bad` appended to its `airways.json` (data of the folder: an entry not to trust): the malformed segments skipped and counted, the good one makes the graph and the route."""
    def spoiled(kind, text):
        if kind != 'airways':
            return text
        doc = json.loads(text)
        doc['data'].extend(bad)
        return json.dumps(doc)

    try:
        with published(near=True, facts={'dir': 'FB'}, patch_text=spoiled) as (root, nav, rad_file, fra_file):
            answer = _calc(root, rad_file, fra_file)
            got = (len(nav.edges), answer.get('skipped_segments'), _verify_of(answer))
    except Exception as e:      # noqa: BLE001 : the case says WHICH exception lost the graph
        got = ('raised', type(e).__name__, str(e)[:80])
    c.eq(got, (1, len(bad), (True, ['A1'], 0, [False])), f'{what}: skipped and counted ({len(bad)}); the good segment makes the graph and the route', what=what)


@case('K2092', 'Route engine, α7, malformed `airways.json` (1/3), an END that is null or of another type (a text, a number), or an entry that is no object: the segment is skipped and COUNTED '
      '(`skipped_segments` of the answer), the graph is built with the others and the route computed — never an exception that loses the whole graph; an end without coordinates (an unknown '
      'radio aid), already skipped, is now counted too', 'K', static=True, tags=('fra-tools',),
      rule='The relay and the ergonomist, 23 Dec 2026: « airways.json est un fichier de data/, une entrée non fiable : le moteur SAUTE et compte un tronçon mal formé, jamais une exception ; un cas '
           'rouge par forme ». Red before: AttributeError')
def k2092(c):
    a, b = _ENDS
    _with_bad(c, [{'route': 'B9', 'a': None, 'b': b}, {'route': 'B9', 'a': a, 'b': None}], 'a null end')
    _with_bad(c, [{'route': 'B9', 'a': 'ABCDE', 'b': b}, {'route': 'B9', 'a': a, 'b': 7}, {'route': 'B9', 'a': [0, 5], 'b': b}], 'an end of another type')
    _with_bad(c, ['a text', None, 7, ['A1']], 'an entry that is no object')
    _with_bad(c, [{'route': 'B9', 'a': {'id': 'ZZUNK'}, 'b': b}], 'an end without coordinates')


@case('K2093', 'Route engine, α7, malformed `airways.json` (2/3), an END WITHOUT an identifier (coordinates but no `id`, an empty one, or one that is no text): skipped and counted, never an '
      'exception', 'K', static=True, tags=('fra-tools',),
      rule='The relay and the ergonomist, 23 Dec 2026 (one red case per form). Red before: KeyError (no id), AttributeError (an id that is a number)')
def k2093(c):
    _a, b = _ENDS
    _with_bad(c, [{'route': 'B9', 'a': {'lat': 0, 'lon': 5}, 'b': b}], 'an end without id')
    _with_bad(c, [{'route': 'B9', 'a': {'id': 7, 'lat': 0, 'lon': 5}, 'b': b}, {'route': 'B9', 'a': {'id': '  ', 'lat': 0, 'lon': 5}, 'b': b}], 'an id empty or no text')


@case('K2094', 'Route engine, α7, malformed `airways.json` (3/3), a SEGMENT WITHOUT its airway name (`route` absent, empty, or no text): skipped and counted, never an exception',
      'K', static=True, tags=('fra-tools',),
      rule='The relay and the ergonomist, 23 Dec 2026 (one red case per form). Red before: KeyError (no route)')
def k2094(c):
    a, b = _ENDS
    _with_bad(c, [{'a': a, 'b': b}], 'a segment without route')
    _with_bad(c, [{'route': 7, 'a': a, 'b': b}, {'route': '', 'a': a, 'b': b}], 'a route empty or no text')
    try:      # every segment of the base malformed: no graph at all, a TYPED error with its code (the table of the faults of route/compute), its sentence the one of before
        with published(near=True, facts={'dir': 'FB'}, patch_text=lambda kind, text: text.replace('"route": "A1"', '"route": ""') if kind == 'airways' else text) as (root, _nav, rad_file, fra_file):
            got = ('built',)
    except ValueError as e:
        got = (type(e).__name__, getattr(e, 'code', None), getattr(e, 'skipped', None), str(e))
    c.eq(got, ('NoAirways', 'no-airways', 1, 'Aucun segment airway dans les cycles disponibles à cette date.'), 'no usable segment at all: the typed error, its code, the count of the skipped', what='no airway left')


@case('K2095', 'Route engine, α7, malformed `airways.json`: a BOUND that is a list or an object (`lower: []`, `upper: {}`) on a segment otherwise well formed never breaks the graph — the signature '
      'that de-duplicates the segments takes the safe form of the bounds (a finite number, or nothing); the segment is kept and closed like any bound that is no number (SOG-0779), the route '
      'is computed by the good one', 'K', static=True, tags=('fra-tools',),
      rule='Sécurisation, 23 Dec 2026 (review of b0489fd4b0): « si lower ou upper est une liste ou un objet, TypeError (non hachable) échappe à Nav.__init__ et le graphe est perdu ». '
           'Red before: TypeError unhashable type')
def k2095(c):
    for name, twin in (('lower []', {'route': 'B8', 'lower': []}), ('upper {}', {'route': 'B8', 'upper': {}}), ('both', {'route': 'B8', 'lower': [1], 'upper': {'a': 1}})):
        try:
            with published(near=True, facts={'dir': 'FB'}, alternatives=[twin]) as (root, nav, rad_file, fra_file):
                b8 = [e for e in nav.edges if e['route'] == 'B8']
                answer = _calc(root, rad_file, fra_file)
                got = (len(nav.edges), [(e['lower'] is None or isinstance(e['lower'], (int, float)), e['upper'] is None or isinstance(e['upper'], (int, float))) for e in b8],
                       answer.get('skipped_segments'), answer['primary'].get('ok'))
        except Exception as e:      # noqa: BLE001 : the case says WHICH exception lost the graph
            got = ('raised', type(e).__name__, str(e)[:80])
        c.eq(got, (2, [(True, True)], 0, True), f'{name}: the segment is kept, its bounds a number or nothing, nothing raised; the route is computed', what=name)
