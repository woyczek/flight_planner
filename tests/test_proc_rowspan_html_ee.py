"""Distinct invented national-layout cases; no source registration or consumer wiring."""
import json
import pathlib
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'tools'))
import proc_rowspan_html as R
FIXTURE = pathlib.Path(__file__).parent / 'fixtures/procedure_authors/rowspan_html'


class EstonianRowspanLayout(unittest.TestCase):
    def source(self, kind):
        return (FIXTURE / ('ee-' + kind.lower() + '-invented.html')).read_bytes()

    def test_sid_same_source_reference_supplies_datum_and_units(self):
        r = R.read(self.source('SID'), kind='SID', reference=(FIXTURE / 'ee-gen-invented.html').read_bytes())
        t = r['tables'][0]
        self.assertEqual((t['icao'], t['runways'], len(t['legs'])), ('EEXX', ['08'], 2))
        self.assertEqual((t['legs'][0]['lat'], t['legs'][0]['alt']['ft'], t['legs'][0]['kt']), (25, 6400, 190))
        self.assertEqual(t['source']['cycle'], '2031-02-20')

    def test_star_no_reference_does_not_invent_coordinates_or_units(self):
        r = R.read(self.source('STAR'), kind='STAR')
        self.assertIsNone(r['tables'][0]['legs'][0]['lat'])
        self.assertIsNone(r['tables'][0]['legs'][0]['alt'])
        self.assertTrue(r['warnings'])
        self.assertEqual(r['source']['coordinateRows'][0]['position']['lat'], 25)

    def test_iac_transition_and_type_have_distinct_fields(self):
        r = R.read(self.source('IAC'), kind='IAC', reference=(FIXTURE / 'ee-gen-invented.html').read_bytes())
        t = r['tables'][0]
        self.assertEqual((t['name'], t['transition']), ('RNP Z RWY 08', 'Z0000'))
        self.assertEqual(t['legs'][0]['waypointType'], 'IAF')
        self.assertEqual(t['legs'][0]['lat'], 25)

    def test_foreign_datum_refuses_and_missing_coordinate_is_retained_unread(self):
        with self.assertRaises(ValueError):
            R.read(self.source('STAR'), kind='STAR', reference=(FIXTURE / 'ee-gen-invented.html').read_bytes().replace(b'WGS84', b'ED50'))
        r = R.read(self.source('STAR').replace(b'250600N 0400000E', b'unread'), kind='STAR')
        self.assertIsNone(r['tables'][0]['legs'][1]['lat'])
        self.assertTrue(any('coordinate-unread' in w for w in r['warnings']))

    def test_sources_manifest_covers_exactly_the_invented_pages(self):
        manifest = json.loads((FIXTURE / 'sources.json').read_text())
        self.assertEqual({r['fixture'] for r in manifest}, {p.name for p in FIXTURE.glob('*.html')})


if __name__ == '__main__':
    unittest.main()
