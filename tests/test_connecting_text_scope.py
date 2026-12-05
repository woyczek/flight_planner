"""Invented complete heading boundaries and ordinary wrapped-note continuations."""
import sys,unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).resolve().parent)]
import aip_connecting_plans as R
from aip.common import Refusal
from connecting_plans_fixtures import PROFILE,page,DEPARTURE
PLAN='ZENAA ZENAB ZENAA-Z8-ZENAB'
def read(body):return R.read([page(body=DEPARTURE+body)],PROFILE)
class TextScope(unittest.TestCase):
    def test_second_unsupported_heading_never_borrows_airport(self):
        for header in [['ZBBB Dep. Route Final Waypoint ZBBB FRA Departure Connecting Point Flight Plan'],['ZBBB','Dep. Route Fina? Waypoint','ZBBB FRA Departure Connecting Point Flight Plan'],['SID Final Waypoint ZBBB FRA Departure Connecting Point Flight Plan'],['Other Connecting Point Other Initial Point Flight Plan']]:
            with self.subTest(header=header):
                with self.assertRaises(Refusal):read([PLAN]+header+[PLAN])
    def test_lists_outside_wrapped_notes_are_context(self):
        for item in ['a) model restriction','1) model restriction','a)','1)']:
            v=read([item,PLAN]);self.assertEqual(len(v['plans']),1);self.assertIn(item,[r['source'] for r in v['context']])
    def test_word_year_and_punctuation_can_close_a_wrapped_note(self):
        for close in ['model)','2030)','model);','model),','model).']:
            v=read(['(A model note',close,PLAN]);self.assertEqual(len(v['plans']),1);self.assertIn(close,[r['source'] for r in v['context']])
    def test_uppercase_prose_opens_a_note_without_becoming_a_plan(self):
        v=read(['ATC may (when a model condition','holds);',PLAN]);self.assertEqual(len(v['plans']),1);self.assertFalse(v['unread'])
    def test_spaced_dct_has_same_path_with_or_without_labels(self):
        for prefix in ['', 'ZENAA ', 'ZENAA ZENAC ']:
            v=read([prefix+'ZENAA - DCT - ZENAC']);self.assertFalse(v['unread']);self.assertEqual(v['plans'][0]['path'],R.path.read('ZENAA - DCT - ZENAC'));self.assertEqual(v['plans'][0]['printedLabels'],prefix.split())
    def test_airport_role_in_a_note_is_not_a_scope(self):
        v=read(['ZBBB Departure procedures are described in a model note.',PLAN]);self.assertEqual(len(v['tables']),1);self.assertEqual(v['plans'][0]['table'],1)
    def test_unicode_separators_refuse(self):
        for c in ['\u2028','\u2029']:
            with self.assertRaises(Refusal):read([PLAN+c])
if __name__=='__main__':unittest.main()
