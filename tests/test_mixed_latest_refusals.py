"""Invented prefixed captions, ambiguous decimal markers and literal qualifiers."""
import sys,unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).resolve().parent)]
import aip_mixed_sections as R
from aip.common import Refusal
from mixed_sections_fixtures import PROFILE,page

def read(line):return R.read([page().replace('2.2. A model',line+'\n2.2. A model')],PROFILE)
class LatestMixedRefusals(unittest.TestCase):
    def test_list_caption_wrappers_articles_and_language_do_not_hide_title(self):
        for title in ['II) Other routes','IV) OTHER ROUTES','IIII','1. – Other routes','C) – …','2026 – …','1. « Other routes »','1. [Other routes]','1. The other routes','V. les autres routes','1. Sonstige Strecken may']:
            with self.subTest(title=title):
                with self.assertRaises(Refusal):read(title)
    def test_missing_stop_comma_or_title_case_unit_refuses(self):
        for value in ['2,2 An invented requirement','2.2 Day…','2.2 Feet','2.2 Minutes…','2.2 Hr']:
            with self.subTest(value=value):
                with self.assertRaises(Refusal):read(value)
    def test_literal_position_height_and_mach_are_retained(self):
        for value in ['5 NM North of a model fix','1000 ft AGL','10 NM EAST OF a model fix','CIV/MIL …','M 0.80 model value']:
            v=read(value);self.assertEqual(len(v['clauses']),2);self.assertIn(value,[r['text'] for r in v['clauses'][0]['source']])
    def test_unmarked_prose_is_not_a_new_scope(self):
        for value in ['routes provide model access','route(s) of a model flight','other model wording','section of a model document','description of model usage']:
            self.assertIn(value,[r['text'] for r in read(value)['clauses'][0]['source']])
    def test_period_decimal_before_valid_following_clause_is_read(self):
        value=page().replace('2.2. A model sensor is required below a model boundary.','121.500.\n2.2. Equipment required in a model condition.');v=R.read([value],PROFILE);self.assertEqual(len(v['clauses']),2);self.assertEqual(v['clauses'][0]['source'][-1]['text'],'121.500.')
    def test_remaining_scoped_forms_in_the_supplied_recipe_refuse(self):
        for value in ['1. Aircraft routes','1. AIRCRAFT ROUTES','2) Aircraft Operating Routes','V. Aircraft routes','C) Aircraft routes','1. May routes','1. Hours of operation','2. Day routes','V.\nAircraft routes','3/4 May Other routes','3,5 May Other routes','5,5 May Other routes','iii/iv Other routes','Part 3','Chapter 3','ENR 3.4','- 3','* 3.','• Other routes','– Other routes','LIM Other routes','CIV the other routes','3 NM The other routes','2.2 HOURS THE OTHER ROUTES']:
            with self.subTest(value=value):
                with self.assertRaises(Refusal):read(value)
if __name__=='__main__':unittest.main()
