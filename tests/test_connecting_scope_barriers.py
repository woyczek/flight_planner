"""Invented independent scope barriers and lexical plan/note distinctions."""
import sys,unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).resolve().parent)]
import aip_connecting_plans as R
from aip.common import Refusal
from connecting_plans_fixtures import PROFILE,page,DEPARTURE
PLAN='ZENAA ZENAB ZENAA-Z801-ZENAB'
HEADERS=['ZAAB SID FINAL WAYPOINT / ZAAB FRA DEPARTURE CONNECTING POINT FPL','zaab sid final waypoint / zaab fra departure connecting point FPL','ZAAB Initial Arrival','ZAAB Abflug Verbindungspunkt Flugplan','ZAAB SID Final Waypoint ZAAB FRA Departure Connecting Point Fligt Plan','ZAAB SID Final Waypoint ZAAB FRA Departure Connecting Point','Final Waypoint ZAAB FRA Departure Connecting Point','Connecting Point ZAAB Initial Point','Initial Arrival ZAAB Point','• ZAAB SID Final Waypoint FPL','ZBBB/ZBBC SID Final Waypoint FPL','ZAAB Dep. Rt. Final Wpt FPL']
def read(lines):return R.read([page(body=DEPARTURE+lines)],PROFILE)
class TextBoundaries(unittest.TestCase):
    def test_all_reported_unknown_titles_refuse_at_any_distance(self):
        for gap in [0,10,30]:
            for title in HEADERS:
                with self.subTest(gap=gap,title=title):
                    with self.assertRaises(Refusal):read([PLAN]+['A model note.']*gap+[title,PLAN])
    def test_single_label_wrapped_inline_condition_refuses(self):
        with self.assertRaises(Refusal):read(['ZENAA ZENAA-Z801-ZENAB (only during a model','condition)',PLAN])
    def test_prose_ending_flight_plan_near_header_remains_context(self):
        v=read(['Use an invented Flight Plan',PLAN]);self.assertEqual(len(v['plans']),1);self.assertEqual(len(v['tables']),1)
    def test_role_or_four_capitals_prose_with_header_words_is_context(self):
        for line in ['FRA may use a Final Point Flight reference.','NOTE a Connecting Point and Initial Waypoint Flight reference.','ABCD may describe a Final Waypoint and Connecting Point Flight reference.']:
            v=read([line,PLAN]);self.assertEqual(len(v['plans']),1);self.assertIn(line,[r['source'] for r in v['context']])
    def test_two_uppercase_words_inside_wrapped_note_stay_context(self):
        v=read(['(A model condition','ATC FRA may provide a model service','ZBBB E and ZBBB L model sectors)',PLAN]);self.assertEqual(len(v['plans']),1);self.assertFalse(v['unread'])
    def test_lists_and_closure_followed_by_words_remain_context(self):
        for item in ['ii) a model item','1.) a model item','b1) a model item']:
            v=read([item,'(A model note','closes) with explanatory words',PLAN]);self.assertEqual(len(v['plans']),1);self.assertIn(item,[r['source'] for r in v['context']]);self.assertFalse(v['unread'])
    def test_glued_unlabelled_dct_matches_the_path_helper(self):
        v=read(['ZENAA-DCT-ZENAC']);self.assertFalse(v['unread']);self.assertEqual(v['plans'][0]['printedLabels'],[]);self.assertEqual(v['plans'][0]['path'],R.path.read('ZENAA-DCT-ZENAC'))
    def test_a_real_row_with_a_four_letter_label_is_not_a_title(self):
        v=read(['ABCD ZENAA-DCT-ZENAC']);self.assertFalse(v['unread']);self.assertEqual(v['plans'][0]['printedLabels'],['ABCD'])
if __name__=='__main__':unittest.main()
