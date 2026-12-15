"""Invented HTML coding sources, physical spans, provenance, both directions and bounds."""
import builtins
import copy
import hashlib
import json
import os
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'tools'))
import proc_html_cells as H
import proc_rowspan_html as R


def cell(value, **attrs):
    return '<td' + ''.join(' ' + k + '="' + str(v) + '"' for k, v in attrs.items()) + '>' + value + '</td>'


def row(values):
    return '<tr>' + ''.join(cell(v) for v in values) + '</tr>'


def document(content, publisher='Invented AIS', cycle='2031-02-20'):
    return ('<html><head><meta name="DC.publisher" content="' + publisher + '"/>' +
            ('' if cycle is None else '<meta name="EM.effectiveDateStart" content="' + cycle + '"/>') +
            '</head><body>' + content + '</body></html>').encode()


def reference(cycle='2031-02-20', datum=True):
    return document('<h1>ZZ GEN 2.1</h1>' + ('<p>Datum: WGS84</p>' if datum else '') +
        '<table>' + row(['Altitudes, elevations and heights', 'Feet (ft)']) +
        row(['Horizontal speed including wind speed', 'Knots (kt)']) + '</table>', cycle=cycle)


def coding(kind='STAR', routes=1, legs=2, header_units=True, coords=True, north='N', east='E'):
    title = '1.2.3 ZZZZ RNP Z RWY 08 - Coding' if kind == 'IAC' else '1.2.3 RNAV ' + kind + ' ZZZZ RWY 08 - Coding'
    head = ['PROC ID', 'Navigation specification', 'P/ T', 'WPT name', 'Flyover', 'Course ° T', 'Course ° MAG', 'Distance NM', 'Turn direction', 'Altitude (FT)' if header_units else 'Altitude', 'MAX IAS kt' if header_units else 'Speed limit']
    if kind == 'IAC':
        head.insert(4, 'Type')
    rows = [row(head)]
    for i in range(routes):
        for j in range(legs):
            term, ident = ('IF', 'ZAAAA') if j == 0 else ('TF', 'ZAAAB')
            values = [term, ident, '-', '-' if not j else '000', '-' if not j else '350', '-' if not j else '6.004', '-', '+6400', '190']
            if kind == 'IAC':
                values.insert(2, 'IAF' if not j else 'FAF')
            if not j:
                prefix = cell('Z%04d' % i if kind == 'IAC' else 'Z%04d 1A' % i, rowspan=legs) + cell('RNAV 1', rowspan=legs)
            else:
                prefix = ''
            rows.append('<tr>' + prefix + ''.join(cell(v) for v in values) + '</tr>')
    content = '<h3>' + title + '</h3><table>' + ''.join(rows) + '</table>'
    if coords:
        content += '<h3>1.2.4 Waypoint List</h3><table>' + row(['WPT NAME', 'Coordinates (WGS84)']) + row(['ZAAAA', '250000' + north + ' 0400000' + east]) + row(['ZAAAB', '250600' + north + ' 0400000' + east]) + '</table>'
    return document(content)


class RowspanContract(unittest.TestCase):
    def test_exact_envelope_table_leg_contract(self):
        result = R.read(coding(), kind='STAR')
        self.assertEqual(set(result), {'kind', 'tables', 'warnings', 'source'})
        t = result['tables'][0]
        self.assertEqual(set(t), {'title', 'name', 'kind', 'icao', 'runways', 'transition', 'legs', 'status', 'doubt', 'reader', 'source', 'partial', 'chart_data'})
        self.assertEqual(set(t['legs'][0]), {'id', 'leg', 'lat', 'lon', 'alt', 'kt', 'crs', 'true', 'nm', 'over', 'turn', 'navigationSpecification', 'waypointType', 'sourceCells', 'coordinateEvidence'})
        self.assertEqual((t['status'], t['doubt']), ('doubt', 'unread'))
        self.assertEqual(result['source']['reader'], R.READER)

    def test_three_kinds_positive_and_negative(self):
        for kind in ('SID', 'STAR', 'IAC'):
            with self.subTest(kind=kind):
                r = R.read(coding(kind), kind=kind)
                self.assertEqual((len(r['tables']), len(r['tables'][0]['legs'])), (1, 2))
                self.assertEqual(r['tables'][0]['kind'], kind)
                self.assertEqual(R.read(coding(kind), kind='SID' if kind != 'SID' else 'STAR')['tables'], [])

    def test_source_hashes_physical_html_position_and_no_pdf_page(self):
        b = coding(); r = R.read(b, kind='STAR')
        self.assertEqual(r['source']['sha256'], hashlib.sha256(b).hexdigest())
        c = r['tables'][0]['legs'][1]['sourceCells'][2]
        self.assertEqual((c['row'], c['column'], c['text']), (3, 3, 'TF'))
        self.assertGreater(c['offset'], 0)
        self.assertNotIn('page', json.dumps(r))

    def test_coordinates_all_quadrants_and_geometry(self):
        for ns in ('N', 'S'):
            for ew in ('E', 'W'):
                r = R.read(coding(north=ns, east=ew), kind='STAR'); t = r['tables'][0]
                self.assertEqual(t['legs'][0]['lat'], 25 if ns == 'N' else -25)
                self.assertEqual(t['legs'][0]['lon'], 40 if ew == 'E' else -40)
                self.assertEqual(t['chart_data']['geometry']['failed'], int(ns == 'S'))

    def test_unknown_datum_retains_positions_observations_without_using_them(self):
        b = coding().replace(b'Coordinates (WGS84)', b'Coordinates')
        r = R.read(b, kind='STAR')
        self.assertIsNone(r['tables'][0]['legs'][0]['lat'])
        self.assertEqual(r['source']['coordinateRows'][0]['position']['lat'], 25)

    def test_datum_reference_exact_edition_publisher_and_hash(self):
        b = coding(header_units=False).replace(b'Coordinates (WGS84)', b'Coordinates')
        r = R.read(b, kind='STAR', reference=reference()); l = r['tables'][0]['legs'][0]
        self.assertEqual((l['lat'], l['alt']['ft'], l['kt']), (25, 6400, 190))
        self.assertEqual(r['source']['references'][0]['sha256'], hashlib.sha256(reference()).hexdigest())
        for ref in (reference(cycle='2031-03-20'), reference().replace(b'Invented AIS', b'Other AIS'), reference().replace(b'GEN 2.1', b'GEN 3.1')):
            with self.assertRaises(ValueError):
                R.read(b, kind='STAR', reference=ref)

    def test_units_are_not_invented_and_fl_still_has_its_unit(self):
        r = R.read(coding(header_units=False), kind='STAR'); l = r['tables'][0]['legs'][0]
        self.assertIsNone(l['alt']); self.assertIsNone(l['kt']); self.assertTrue(r['warnings'])
        r = R.read(coding(header_units=False).replace(b'+6400', b'+FL100'), kind='STAR')
        self.assertEqual(r['tables'][0]['legs'][0]['alt']['ft'], 10000)

    def test_unsigned_explicit_feet_at_altitude_and_signed_min(self):
        for raw, expected in ((b'5000', {'type': 'at', 'ft': 5000}), (b'+6400', {'type': 'min', 'ft': 6400})):
            r = R.read(coding().replace(b'+6400', raw), kind='STAR')
            self.assertEqual(r['tables'][0]['legs'][0]['alt'], expected)

    def test_bad_constraint_warns_without_purging_route(self):
        for before, after in ((b'+6400', b'FOO'), (b'>190<', b'>9999<')):
            r = R.read(coding().replace(before, after), kind='STAR')
            self.assertEqual(len(r['tables']), 1); self.assertTrue(r['warnings'])
            self.assertIn('cells', r['tables'][0]['partial']['unread'])

    def test_letter_suffixed_approach_transition_and_header_units(self):
        b = coding('IAC').replace(b'>Z0000<', b'>Z0000 A<').replace(b'Altitude (FT)', b'Altitude ft')
        r = R.read(b, kind='IAC')
        self.assertEqual(r['tables'][0]['transition'], 'Z0000 A')
        self.assertEqual(r['tables'][0]['legs'][0]['alt']['ft'], 6400)
        for name in (b'RNP', b'ILS', b'ILS or LOC'):
            r = R.read(b.replace(b'RNP Z RWY', name + b' RWY'), kind='IAC')
            self.assertEqual(r['tables'][0]['name'], name.decode() + ' RWY 08')

    def test_kind_and_type_column_cannot_be_substituted(self):
        b = coding('IAC').replace(b'1.2.3 ZZZZ RNP Z RWY 08 - Coding', b'1.2.3 RNAV SID ZZZZ RWY 08 - Coding')
        r = R.read(b, kind='SID')
        self.assertFalse(r['tables'])
        self.assertTrue(any('kind/header mismatch' in w for w in r['warnings']))

    def test_reference_does_not_override_a_contradictory_source(self):
        with self.assertRaises(ValueError):
            R.read(coding().replace(b'</body>', b'<p>Datum ED50</p></body>'), kind='STAR', reference=reference())

    def test_only_broken_route_refuses_no_bridge(self):
        b = coding(routes=2).replace(b'>TF<', b'>RF<', 1)
        r = R.read(b, kind='STAR')
        self.assertEqual(r['refused'], ['Z0000 1A'])
        self.assertEqual([t['name'] for t in r['tables']], ['Z0001 1A'])

    def test_duplicate_route_both_refuse(self):
        r = R.read(coding(routes=2).replace(b'Z0001 1A', b'Z0000 1A'), kind='STAR')
        self.assertFalse(r['tables']); self.assertEqual(r['refused'], ['Z0000 1A'])

    def test_unknown_heading_and_column_not_silently_discarded(self):
        for before, after in ((b'- Coding', b'- Unknown'), (b'Course \xc2\xb0 T', b'Unknown course')):
            r = R.read(coding().replace(before, after), kind='STAR')
            self.assertFalse(r['tables']); self.assertTrue(r['warnings'])
            self.assertIn('coding-grid-unread', [t['reason'] for t in r['source']['unreadTables']])

    def test_broken_dangling_span_refuses_named_approach(self):
        r = R.read(coding('IAC').replace(b'rowspan="2"', b'rowspan="3"', 1), kind='IAC')
        self.assertEqual(r['refused'], ['RNP Z RWY 08']); self.assertFalse(r['tables'])

    def test_coordinate_conflict_never_repairs_from_neighbor(self):
        b = coding().replace(b'</body>', ('<h3>1.3.4 Waypoint List</h3><table>' + row(['WPT NAME', 'Coordinates (WGS84)']) + row(['ZAAAA', '260000N 0400000E']) + '</table></body>').encode())
        r = R.read(b, kind='STAR'); self.assertIsNone(r['tables'][0]['legs'][0]['lat'])

    def test_coordinate_symbol_corruption_is_accounted(self):
        r = R.read(coding().replace(b'250000N', b'256000N'), kind='STAR')
        self.assertIsNone(r['tables'][0]['legs'][0]['lat']); self.assertTrue(any('coordinate-unread' in w for w in r['warnings']))

    def test_decorative_margins_do_not_shift_nonempty_cells(self):
        b = coding().replace(b'<td>WPT NAME', b'<td></td><td>WPT NAME').replace(b'<td>ZAAAA</td><td>250000', b'<td></td><td>ZAAAA</td><td>250000').replace(b'<td>ZAAAB</td><td>250600', b'<td></td><td>ZAAAB</td><td>250600')
        r = R.read(b, kind='STAR'); self.assertEqual(r['tables'][0]['legs'][0]['lat'], 25)
        self.assertEqual(r['source']['coordinateRows'][0]['source'][0]['column'], 2)

    def test_exact_128_routes_and_one_over(self):
        self.assertEqual(len(R.read(coding(routes=128), kind='STAR')['tables']), 128)
        with self.assertRaisesRegex(ValueError, 'route bound'):
            R.read(coding(routes=129), kind='STAR')

    def test_exact_256_legs_and_one_over(self):
        self.assertEqual(len(R.read(coding(legs=256), kind='STAR')['tables'][0]['legs']), 256)
        with self.assertRaisesRegex(ValueError, 'leg bound'):
            R.read(coding(legs=257), kind='STAR')

    def test_input_byte_exact_bound_and_one_over(self):
        prefix = b'<html><body>'; suffix = b'</body></html>'
        b = prefix + b' ' * (H.MAX_BYTES - len(prefix) - len(suffix)) + suffix
        self.assertEqual(len(b), H.MAX_BYTES); self.assertEqual(R.read(b, kind='SID')['tables'], [])
        with self.assertRaisesRegex(ValueError, 'byte bound'):
            R.read(b + b' ', kind='SID')

    def test_tag_exact_bound_and_one_over(self):
        stem = '<x a="' + 'x' * 1900 + '" b="' + 'y' * 1900 + '"'
        tag = stem + ' ' * (H.MAX_TAG - len(stem) - 2) + '/>'
        H.capture(('<html>' + tag + '</html>').encode())
        with self.assertRaises(ValueError):
            H.capture(('<html>' + tag.replace('/>', ' />') + '</html>').encode())

    def test_cell_text_exact_bound_and_one_over(self):
        for n in (H.MAX_TEXT, H.MAX_TEXT + 1):
            b = document('<table>' + row(['x' * n]) + '</table>')
            if n == H.MAX_TEXT:
                H.capture(b)
            else:
                with self.assertRaises(ValueError): H.capture(b)

    def test_exact_output_bound_and_one_less(self):
        b = coding(); r = R.read(b, kind='STAR'); size = len(json.dumps(r, ensure_ascii=False, separators=(',', ':'), allow_nan=False))
        with patch.object(R, 'MAX_OUTPUT', size): self.assertEqual(R.read(b, kind='STAR'), r)
        with patch.object(R, 'MAX_OUTPUT', size - 1):
            with self.assertRaises(ValueError): R.read(b, kind='STAR')

    def test_unknown_datums_and_negated_reference_are_not_qualifiers(self):
        b = coding().replace(b'Coordinates (WGS84)', b'Coordinates')
        for datum in (b'FOO', b'ED50', b'Pulkovo'):
            with self.assertRaises(ValueError):
                R.read(b, kind='STAR', reference=reference().replace(b'Datum: WGS84', b'Datum: ' + datum))
        ref = reference().replace(b'Datum: WGS84', b'All geographical coordinates are not expressed in WGS-84 geodetic reference datum')
        self.assertIsNone(R.read(b, kind='STAR', reference=ref)['tables'][0]['legs'][0]['lat'])

    def test_no_matching_scope_is_unread_never_an_absence_claim(self):
        r = R.read(document('<p>An invented source without coding tables.</p>'), kind='STAR')
        self.assertEqual(r['tables'], [])
        self.assertIn('coding-tables-unread', r['warnings'])
        self.assertEqual(r['source']['reader'], R.READER)

    def test_bad_meta_date_unknown_kind_and_contradictory_datum(self):
        for b in (coding().replace(b'2031-02-20', b'2031-13-45'), coding().replace(b'</body>', b'<p>Datum ED50</p></body>')):
            with self.assertRaises(ValueError): R.read(b, kind='STAR')
        with self.assertRaises(ValueError): R.read(coding(), kind='APP')
        self.assertIsNone(R.read(coding().replace(b'<meta name="EM.effectiveDateStart" content="2031-02-20"/>', b''), kind='STAR')['source']['cycle'])

    def test_determinism_and_no_file_base_or_previous_product_dependency(self):
        b = coding(); baseline = json.dumps(R.read(b, kind='STAR'), sort_keys=True)
        with tempfile.TemporaryDirectory() as d:
            old = os.getcwd()
            try:
                os.chdir(d)
                for name in ('prior.json', 'data/proc/2031-02-20/ZZZZ.json', 'data/sia/base/aerodromes.json'):
                    p = pathlib.Path(name); p.parent.mkdir(parents=True, exist_ok=True); p.write_text('{"invented":true}')
                with patch.object(builtins, 'open', side_effect=AssertionError('reader IO forbidden')):
                    self.assertEqual(json.dumps(R.read(b, kind='STAR'), sort_keys=True), baseline)
                    self.assertEqual(json.dumps(R.read(b, kind='STAR'), sort_keys=True), baseline)
            finally: os.chdir(old)

    def test_hostile_unclosed_markup_and_missing_row_cell(self):
        for b in (b'<a' * 10000, b'<a href="' + b'x' * 10000, b'<' * 10000, coding().replace(b'<td>TF</td>', b'<td>TF', 1)):
            with self.assertRaises(ValueError): R.read(b, kind='STAR')

    def test_table_exact_bound_and_one_over(self):
        H.capture(document('<table><tr><td>x</td></tr></table>' * H.MAX_TABLES))
        with self.assertRaisesRegex(ValueError, 'table bound'):
            H.capture(document('<table><tr><td>x</td></tr></table>' * (H.MAX_TABLES + 1)))

    def test_row_exact_bound_and_one_over(self):
        H.capture(document('<table>' + row(['x']) * H.MAX_ROWS + '</table>'))
        with self.assertRaisesRegex(ValueError, 'row bound'):
            H.capture(document('<table>' + row(['x']) * (H.MAX_ROWS + 1) + '</table>'))

    def test_cells_exact_bound_and_one_over(self):
        rows = row(['x'] * 32) * (H.MAX_CELLS // 32)
        H.capture(document('<table>' + rows + '</table>'))
        with self.assertRaisesRegex(ValueError, 'cell bound'):
            H.capture(document('<table>' + rows + row(['x']) + '</table>'))

    def test_span_overlap_rejected(self):
        b = document('<table><tr>' + cell('A', rowspan=2) + cell('B') + '</tr><tr>' + cell('C', colspan=2) + '</tr></table>')
        with self.assertRaises(ValueError): H.lattice(H.capture(b)['tables'][0])


if __name__ == '__main__':
    unittest.main()
