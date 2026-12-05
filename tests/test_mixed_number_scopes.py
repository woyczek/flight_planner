"""Invented number-led scope and literal continuations, in paired contexts."""
import sys,unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).resolve().parent)]
import aip_mixed_sections as R
from aip.common import Refusal
from mixed_sections_fixtures import PROFILE,page

def read(line):return R.read([page().replace('2.2. A model',line+'\n2.2. A model')],PROFILE)
class ScopeNumbers(unittest.TestCase):
    def test_all_reported_unknown_titles_and_damaged_markers_refuse(self):
        for title in ['4 other routes','33 Other routes','4 - Other routes','(3)','3/','Section 3','III','2.2 Hours of model use','2.2 Aircraft require approval']:
            with self.subTest(title=title):
                with self.assertRaises(Refusal):read(title)
    def test_literal_prefixes_remain_in_current_clause(self):
        for line in ['CIV','MIL model traffic','I describe a model requirement','D - a model item','5-10 NM','24-hour','1)','2.','2.5 kg','1:50000','3.5.']:
            with self.subTest(line=line):
                v=read(line);self.assertEqual(len(v['clauses']),2);self.assertIn(line,[r['text'] for r in v['clauses'][0]['source']])
    def test_number_and_unit_case_do_not_create_a_missing_clause_stop(self):
        self.assertIn('2.2 NM',[r['text'] for r in read('2.2 NM')['clauses'][0]['source']])
        with self.assertRaises(Refusal):read('2.2 Hours')
    def test_large_numbers_and_lowercase_titles_do_not_escape_guard(self):
        for n in [3,4,33,999999]:
            with self.assertRaises(Refusal):read(str(n)+' other routes')
if __name__=='__main__':unittest.main()
