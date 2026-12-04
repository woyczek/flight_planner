"""Invented SID headers refuse before any table construction."""
import sys,time,unittest
from pathlib import Path
from unittest.mock import patch
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).resolve().parent)]
import proc_departure_constraints as D
from test_proc_departure_limits import rows
class DeparturePreflight(unittest.TestCase):
    def test_exact_128_headers_build_and_129_refuse_before_builder(self):
        with patch.object(D,'parse_es_prose',wraps=D.parse_es_prose) as build:self.assertEqual(len(D.read(rows(128))['tables']),128);self.assertEqual(build.call_count,1)
        with patch.object(D,'parse_es_prose',side_effect=AssertionError('builder must not run')):
            with self.assertRaisesRegex(ValueError,'table bound'):D.read(rows(129))
    def test_9999_headers_refuse_before_builder_under_one_second(self):
        page=['PISTA 09 RUNWAY 09']+['SALIDA FICTICIA (ZENAA1A)']*9999;start=time.monotonic()
        with patch.object(D,'parse_es_prose',side_effect=AssertionError('builder must not run')):
            with self.assertRaisesRegex(ValueError,'table bound'):D.read(page)
        self.assertLess(time.monotonic()-start,1)
    def test_unmatched_or_runwayless_headings_do_not_count_as_tables(self):
        self.assertFalse(D.read(['SALIDA FICTICIA (ZENAA1A)']*9999)['tables']);self.assertFalse(D.read(['PISTA 09']+['SALIDA unrelated prose']*9999)['tables'])
    def test_whitespace_normalization_matches_the_prose_builder(self):
        page=['  '.join(r.split()) for r in rows(128)];self.assertEqual(len(D.read(page)['tables']),128)
        with self.assertRaisesRegex(ValueError,'table bound'):D.read(['  '.join(r.split()) for r in rows(129)])
if __name__=='__main__':unittest.main()
