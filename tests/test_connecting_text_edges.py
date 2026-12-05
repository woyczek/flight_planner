"""Invented text-note scope, DCT token selection and control counterexamples."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
import aip_connecting_plans as R
from aip.common import Refusal
from connecting_plans_fixtures import page,DEPARTURE,PROFILE


class TextEdges(unittest.TestCase):
    def test_inline_open_condition_cannot_release_following_unconditional_plans(self):
        source=page(body=DEPARTURE+['ZENAA (a wrapped restriction','ZENAB ZENAC ZENAB-Z8-ZENAC','ends here.)'])
        with self.assertRaises(Refusal):R.read([source],PROFILE)
    def test_a_list_label_cannot_close_a_wrapped_note_early(self):
        for item in ['a)','a) model item','- a)','1000)','• β)']:
            source=page(body=DEPARTURE+['(An invented wrapped note',item,'ZENAA ZENAB ZENAA-Z8-ZENAB','properly ends here.)'])
            with self.assertRaises(Refusal):R.read([source],PROFILE)
    def test_a_supported_wrapped_prose_note_retains_every_line(self):
        source=page(body=DEPARTURE+['model prose (an invented note','continues here.)','ZENAA ZENAB ZENAA-Z8-ZENAB']);v=R.read([source],PROFILE);self.assertEqual(len(v['plans']),1);self.assertTrue(any(r['source']=='continues here.)' for r in v['context']))
    def test_prose_ending_flight_plan_remains_context(self):
        source=page(body=['Use an invented Flight Plan']+DEPARTURE+['ZENAA ZENAB ZENAA-Z8-ZENAB']);v=R.read([source],PROFILE);self.assertEqual(len(v['plans']),1);self.assertTrue(any(r['source']=='Use an invented Flight Plan' for r in v['context']))
    def test_internal_dct_with_spaces_uses_the_expression_start(self):
        for expression in ['ZENAA - DCT - ZENAB','ZENAA- DCT -ZENAB','DCT to ZENAA - DCT - ZENAB']:
            source=page(body=DEPARTURE+['ZENAA ZENAB '+expression]);v=R.read([source],PROFILE);self.assertFalse(v['unread']);self.assertEqual([x['id'] for x in v['plans'][0]['path']['items']],['ZENAA','DCT','ZENAB'])
    def test_all_c1_controls_refuse_before_splitlines(self):
        for value in range(0x80,0xa0):
            c=chr(value)
            with self.assertRaises(Refusal):R.read([page()+c],PROFILE)
            with self.assertRaises(Refusal):R.read([page()],dict(PROFILE,publisher='MODEL'+c+'AIS'))
    def test_unmatched_closing_parenthesis_never_truncates_a_note(self):
        with self.assertRaises(Refusal):R.read([page(body=DEPARTURE+['A stray ) note','ZENAA ZENAB ZENAA-Z8-ZENAB'])],PROFILE)

if __name__=='__main__':unittest.main()
