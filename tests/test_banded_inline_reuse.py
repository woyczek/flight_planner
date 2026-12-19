"""Invented banded tables; no publisher original is a fixture."""
import builtins
import copy
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'tools')]
from aip import banded_route_rows as B
from aip.readers import indsub_package as R
from aip.common import Refusal


def row(values):
    return '<tr>' + ''.join('<td>' + v + '</td>' for v in values) + '</tr>'


def source(kind='rnav', forward='↓', backward='↑'):
    meta = '<meta name="EM.authorityCountry" content="ZZ"><meta name="EM.effectiveDateStart" content="2032-01-22">'
    p = {'country': 'Invented Republic', 'publisher': 'Invented Authority', 'layout': {'routeLayout': 'banded-inline', 'coverStyle': 'full-date-short-amendment', 'parts': ['3.2'], 'bounds': [40, 50, 60, 70], 'datum': 'WGS84', 'datumRef': 'GEN 2.1'}}
    m = {'cover': '<h1>Invented Republic</h1><p>Effective date: 22 JAN 2032</p><p>AIRAC AIP AMDT 02/32</p><p>AIRAC AIP AMDT 02/32</p>', 'gen': meta + '<h1>GEN 0.1</h1><p>Invented Authority</p>', 'datum': meta + '<h1>GEN 2.1</h1><p>Datum: WGS84</p>'}
    pts = [('ZALFA', '450000N 0650000E'), ('ZBRAV', '450100N 0650000E'), ('ZCHAR', '450200N 0650000E')]
    m['points'] = meta + '<h1>ENR 4.4</h1><table>' + row(['Name-code designator', 'Coordinates', 'ATS route or other route', 'Remarks']) + row(['1', '2', '3', '4']) + ''.join(row([n, pos, 'Z901', 'Invented condition']) for n, pos in pts) + '</table>'
    h = ['Route designator Coordinates', 'Waypoint', 'Magnetic bearing GeodesicDIST', 'Upper limits Lower limits Airspace classification', 'Direction of cruising levels', 'Navigation accuracy requirement', 'Remarks Controlling unit'] if kind == 'rnav' else ['Route designator Coordinates', 'Track MAG DIST', 'Upper limits Lower limits MEA Airspace classification', 'Lateral limits MOCA', 'Direction of cruising levels', 'Remarks Controlling unit']
    v = ['', '', '000° 180° 1.0 NM', 'FL 300 FL 100 Class C', forward, backward, '+/-5 NM', 'Invented controller'] if kind == 'rnav' else ['', '000° 180° 1.0 NM', 'FL 300 7000 FT AMSL 6000 FT AMSL Class C', '5 NM', forward, backward, 'Invented controller']
    t = '<table>' + row(h) + row(['Odd', 'Even']) + row([str(i) for i in range(1, len(h) + 1)]) + row(['Z901 (RNAV 5)' if kind == 'rnav' else 'Z901', ''])
    for i, (n, pos) in enumerate(pts):
        t += row(['<span class="AeroSymbol">p</span>' + n + ' ' + pos, ''])
        if i < 2:
            t += row(v)
    m['routes'] = [meta + '<h1>ENR 3.2</h1>' + t + '</table>']
    return m, p


class BandedReuse(unittest.TestCase):
    def test_positions_distances_limits_and_all_published_directions(self):
        for kind in ('rnav', 'conventional'):
            for f, b, expected in [('↓', '↑', 'FB'), ('↓', '', 'F'), ('', '↑', 'B'), ('↑', '↓', 'FB')]:
                with self.subTest(kind=kind, f=f, b=b):
                    m, p = source(kind, f, b); r = R.read(m, p)
                    self.assertEqual((len(r['points']), len(r['segments']), r['stats']['unread']), (3, 2, 0))
                    self.assertEqual([(x['lat'], x['lon']) for x in r['points']], [(45., 65.), (45.016667, 65.), (45.033333, 65.)])
                    self.assertEqual([s['dir'] for s in r['segments']], [expected] * 2)
                    self.assertEqual([(s['lower'], s['upper']) for s in r['segments']], [(10000 if kind == 'rnav' else 7000, 30000)] * 2)
                    self.assertEqual(r['segments'][0]['magTracks'], [0, 180])
                    self.assertEqual(r['segments'][0]['levelDirections']['F' if f == '↓' else 'B'], ['odd'] if f else ['even'])
    def test_raw_constraints_survive_without_operational_permission(self):
        m, p = source('conventional'); s = R.read(m, p)['segments'][0]
        self.assertIn('6000 FT AMSL', s['sourceCells'][2]); self.assertEqual(s['navSpec'], '')
        self.assertIn('other-published-constraints', s['incomplete']); self.assertIn('availability', s['incomplete'])
    def test_missing_forward_bearing_never_becomes_a_forward_value(self):
        m, p = source(); m['routes'][0] = m['routes'][0].replace('000° 180°', '- 180°')
        s = R.read(m, p)['segments'][0]
        self.assertEqual(s['magTracks'], []); self.assertEqual(s['magneticTracksByDirection'], {'B':180})
        self.assertIn('track', s['incomplete']); self.assertEqual(s['navSpec'], 'RNAV 5')
    def test_accuracy_cell_does_not_replace_published_navigation_specification(self):
        m, p = source(); s = R.read(m, p)['segments'][0]
        self.assertEqual(s['navSpec'], 'RNAV 5'); self.assertEqual(s['sourceCells'][6], '+/-5 NM')
    def test_unknown_direction_keeps_geometry_unknown_permission(self):
        m, p = source(forward='MAYBE'); s = R.read(m, p)['segments'][0]
        self.assertNotIn('dir', s); self.assertIn('direction', s['incomplete']); self.assertIn('directionUnread', s)
    def test_edition_deduplicates_only_identical_printed_amendments(self):
        m, p = source(); self.assertEqual(R.identify(m, p)['latest'], {'date': '2032-01-22', 'amdt': '02/2032'})
        for old, new in [('02/32</p>', '03/32</p>'), ('22 JAN 2032', '31 FEB 2032'), ('02/32', '02/31')]:
            a = copy.deepcopy(m); a['cover'] = a['cover'].replace(old, new, 1)
            with self.assertRaises(Refusal): R.identify(a, p)
    def test_amendment_occurrence_bound(self):
        m, p = source(); m['cover'] += '<p>AIP AMDT 02/32</p>' * 2; R.identify(m, p)
        m['cover'] += '<p>AIP AMDT 02/32</p>'
        with self.assertRaises(Refusal): R.identify(m, p)
    def test_wrong_authority_effective_date_section_or_owner_refuses(self):
        for role, old, new in [('points', 'ZZ', 'ZY'), ('routes', '2032-01-22', '2032-01-23'), ('points', 'ENR 4.4', 'ENR 4.1'), ('routes', 'ENR 3.2', 'ENR 3.1'), ('cover', 'Invented Republic', 'Elsewhere'), ('gen', 'Invented Authority', 'Someone')]:
            m, p = source(); m[role] = [m[role][0].replace(old, new)] if role == 'routes' else m[role].replace(old, new)
            with self.subTest(role=role), self.assertRaises(Refusal): R.read(m, p)
    def test_datum_missing_foreign_or_conditional_refuses(self):
        for value in ('', 'Datum: ED50', 'In general Datum: WGS84'):
            m, p = source(); m['datum'] = m['datum'].replace('Datum: WGS84', value)
            with self.assertRaises(Refusal): R.read(m, p)
    def test_fir_boundary_and_navaid_identifier_are_source_read(self):
        m, p = source(); m['routes'][0] = m['routes'][0].replace('ZALFA 450000', 'ZALFA (FIR boundary) 450000').replace('ZCHAR 450200', 'Invented NDB (ZZ) 450200')
        r = R.read(m, p)
        self.assertIn('FIR BDRY', r['segments'][0]['a']['remarks']); self.assertEqual(r['segments'][-1]['b']['id'], 'ZZ')
    def test_plain_lowercase_is_not_a_font_symbol(self):
        m, p = source(); m['routes'][0] = m['routes'][0].replace('<span class="AeroSymbol">p</span>', 'p')
        self.assertFalse(R.read(m, p)['segments']); self.assertGreater(R.read(m, p)['stats']['unread'], 0)
    def test_bad_position_distance_missing_or_duplicate_leg_is_not_bridged(self):
        for old, new in [('450100N', '459900N'), ('1.0 NM', '80.0 NM'), ('1.0 NM', 'unread distance'), ('000° 180°', 'unread tracks')]:
            m, p = source(); m['routes'][0] = m['routes'][0].replace(old, new)
            r = R.read(m, p); self.assertFalse(r['segments']); self.assertGreater(r['stats']['unread'], 0)
    def test_unknown_heading_or_intervening_row_stops_route(self):
        for text in ('UNKNOWN OTHER ROUTES', 'Z902 malformed heading', 'Invented unknown row'):
            m, p = source(); mark = '<tr><td><span class="AeroSymbol">p</span>ZBRAV'
            m['routes'][0] = m['routes'][0].replace(mark, row([text]) + mark)
            self.assertFalse(R.read(m, p)['segments'])
    def test_header_and_series_are_positive_evidence(self):
        for old, new in [('GeodesicDIST', 'Unlabelled column'), ('Odd', 'Unknown series'), ('Upper limits Lower limits', 'Other values')]:
            m, p = source(); m['routes'][0] = m['routes'][0].replace(old, new)
            self.assertFalse(R.read(m, p)['segments'])
    def test_cell_span_mismatch_does_not_shift_direction(self):
        m, p = source(); m['routes'][0] = m['routes'][0].replace('<td>↓</td>', '<td colspan="2">↓</td>')
        self.assertFalse(R.read(m, p)['segments'])
    def test_untyped_reversed_or_missing_limits_remain_unknown(self):
        for band in ('300 100', 'FL 100 FL 300', '9000 FT AGL 1000 FT AGL'):
            m, p = source(); m['routes'][0] = m['routes'][0].replace('FL 300 FL 100', band)
            s = R.read(m, p)['segments'][0]; self.assertIsNone(s['lower']); self.assertIsNone(s['upper']); self.assertIn('vertical-limits', s['incomplete'])
    def test_conflicting_points_drop_affected_segments(self):
        m, p = source(); m['points'] = m['points'].replace('</table>', row(['ZBRAV', '460000N 0650000E', 'Z901', '']) + '</table>')
        r = R.read(m, p); self.assertFalse(r['segments']); self.assertEqual(r['stats']['conflicting_points'], 1)
    def test_deleted_rows_do_not_supply_facts(self):
        m, p = source(); m['routes'][0] = m['routes'][0].replace('<tr><td></td><td></td>', '<tr class="deleted"><td></td><td></td>')
        self.assertFalse(R.read(m, p)['segments'])
    def test_exact_fact_row_json_member_aggregate_and_page_bounds(self):
        m, p = source(); result = R.read(m, p)
        sizes = [('MAX_FACTS', 5), ('MAX_ROWS', 14), ('MAX_JSON', len(json.dumps(result, ensure_ascii=False, allow_nan=False, separators=(',', ':')))), ('MAX_MEMBER', max([len(m[k].encode('utf-8')) for k in ('cover','gen','datum','points')] + [len(m['routes'][0].encode('utf-8'))]))]
        sizes += [('MAX_TOTAL', sum(len(m[k].encode('utf-8')) for k in ('cover','gen','datum','points')) + len(m['routes'][0].encode('utf-8'))), ('MAX_MEMBERS', 1)]
        for key, n in sizes:
            with self.subTest(key=key):
                with patch.object(B, key, n): self.assertEqual(R.read(m, p), result)
                with patch.object(B, key, n - 1), self.assertRaises(Refusal): R.read(m, p)
    def test_natural_4096_fact_boundary_and_one_more(self):
        m, p = source()
        filler = ''.join(row(['Z' + str(i).zfill(4), '450000N 0650000E', '', '']) for i in range(3891))
        m['points'] = m['points'].replace('</table>', filler + '</table>')
        tail = ''.join(row(['<span class="AeroSymbol">r</span>Y' + str(i).zfill(5) + ' 450000N 0650000E', '']) for i in range(200))
        m['routes'][0] = m['routes'][0].replace('</table>', tail + '</table>')
        r = R.read(m, p); self.assertEqual(len(r['points']) + len(r['segments']), 4096)
        m['routes'][0] = m['routes'][0].replace('</table>', row(['<span class="AeroSymbol">r</span>Y99999 450000N 0650000E', '']) + '</table>')
        with self.assertRaises(Refusal): R.read(m, p)
    def test_unfinished_and_duplicate_leg_are_counted(self):
        m, p = source(); needle = '<tr><td></td><td></td><td>000° 180° 1.0 NM</td><td>FL 300 FL 100 Class C</td><td>↓</td><td>↑</td><td>+/-5 NM</td><td>Invented controller</td></tr>'
        self.assertIn(needle, m['routes'][0])
        a = copy.deepcopy(m); a['routes'][0] = a['routes'][0].replace(needle, needle + needle, 1)
        self.assertFalse(R.read(a, p)['segments']); self.assertGreater(R.read(a, p)['stats']['unread'], 0)
        m['routes'][0] = m['routes'][0].replace('</table>', needle + '</table>')
        r = R.read(m, p); self.assertEqual(len(r['segments']), 2); self.assertEqual(r['stats']['unread'], 1)
    def test_unknown_datum_on_a_route_or_point_page_refuses(self):
        for role in ('routes', 'points'):
            m, p = source()
            if role == 'routes': m[role][0] += '<p>Datum: ED50</p>'
            else: m[role] += '<p>Datum=ED50</p>'
            with self.assertRaises(Refusal): R.read(m, p)
    def test_cell_capture_exact_limit_and_one_more(self):
        m, p = source(); m['points'] = m['points'].replace('Invented condition', 'a' * 400); R.read(m, p)
        m['points'] = m['points'].replace('a' * 400, 'a' * 401)
        with self.assertRaises(Refusal): R.read(m, p)
    def test_deterministic_pure_and_independent_of_previous_products(self):
        m, p = source(); before = copy.deepcopy((m, p)); expected = json.dumps(R.read(m, p), sort_keys=True)
        with tempfile.TemporaryDirectory() as name:
            root = Path(name); previous_cwd = Path.cwd()
            try:
                os.chdir(root)
                for previous in (False, True):
                    if previous:
                        (root/'previous.json').write_text('{}')
                        for target in ('data/proc/index.json', 'data/sia/base/points.json', 'aerodromes.json'):
                            file = root/target; file.parent.mkdir(parents=True, exist_ok=True); file.write_text('{}')
                    with patch.object(builtins, 'open', side_effect=AssertionError('IO')), patch.object(io, 'open', side_effect=AssertionError('IO')):
                        self.assertEqual(json.dumps(R.read(m, p), sort_keys=True), expected)
            finally:
                os.chdir(previous_cwd)
        self.assertEqual((m, p), before)
    def test_default_indsub_output_remains_unchanged(self):
        sys.path.insert(0, str(Path(__file__).resolve().parent/'v3'))
        from cases.aip_indsub_package import pages
        from aip import sources
        m = pages(); p = sources.load()['lvnl']; before = R.read(m, p); p['layout']['routeLayout'] = 'indsub'
        self.assertEqual(R.read(m, p), before); self.assertEqual(len(before['segments']), 2)
    def test_text_api_provides_exact_locations_without_minting_a_byte_hash(self):
        m, p = source(); r = R.read(m, p)
        for segment in r['segments']:
            self.assertNotIn('sha256', segment); self.assertNotIn('page', segment)
            self.assertEqual(segment['sourceLocation']['role'], 'routes')
            self.assertEqual(segment['sourceLocation']['member'], 1)
            self.assertEqual(segment['sourceReading'], {'reader':'indsub_package','version':R.READING,'schema':1,'cycle':'2032-01-22'})
        self.assertEqual(r['segments'][0]['pointLocations']['a'], {'role':'points','member':1,'table':1,'row':3})
        self.assertNotIn('sha256', r['points'][0])
    def test_common_converter_retains_raw_cells_and_source_locations(self):
        from aip import common, sources
        m, p = source(); p.update(id='invented', zone='zz', kind='enr', contents=['points','airways'], reader='indsub_package', file='invented_{amendment}_{deposit}.geojson', members={k:k for k in m})
        g, np, ns, info, dates = common.convert_package(R, p, sources.rule_of(p), m, '2032-01-23')
        self.assertEqual((np, ns), (3, 2))
        legs = [f['properties'] for f in g['features'] if f['properties'].get('sog') == 'airway']
        self.assertEqual(len(legs), 2)
        self.assertTrue(all('sourceCells' in v and 'sourceLocation' in v for v in legs))
    def test_exact_public_contract_has_no_private_precision_on_points(self):
        m, p = source(); r = R.read(m, p)
        self.assertEqual(set(r), {'points','segments','extra','stats'})
        self.assertTrue(all(set(pt) <= {'id','lat','lon','remarks'} for pt in r['points']))
        self.assertTrue(all(type(v) is int for v in r['stats'].values()))
    def test_country_candidate_is_declarative_and_not_registered(self):
        root = Path(__file__).resolve().parents[1]
        p = json.loads((root/'docs/technique/EAIP_GEORGIA_PROFILE_CANDIDATE.json').read_text())
        self.assertEqual(p['reader'], 'indsub_package'); self.assertEqual(p['layout']['routeLayout'], 'banded-inline')
        self.assertEqual(p['layout']['parts'], ['3.1','3.2'])
        self.assertFalse((root/'frame/aerodb/sources/sakaeronavigatsia.json').exists())
        from aip import schema
        self.assertEqual(schema.errors(p, json.loads((root/'frame/aerodb/sources/schema.json').read_text())), ['$.cases: number of items'])
    def test_deleted_point_row_does_not_shift_source_location(self):
        m, p = source(); m['points'] = m['points'].replace('<tr><td>ZALFA', '<tr class="deleted"><td>Invented deleted row</td></tr><tr><td>ZALFA')
        r = R.read(m, p); self.assertEqual(r['segments'][0]['pointLocations']['a']['row'], 4)
    def test_unknown_grammar_is_closed(self):
        m, p = source(); p['layout']['routeLayout'] = 'some-other-shape'
        with self.assertRaises(Refusal): R.read(m, p)
        m, p = source(); m['routes'][0] += chr(0xd800)
        for function in (R.identify, R.read):
            with self.assertRaises(Refusal): function(m, p)


if __name__ == '__main__': unittest.main()
