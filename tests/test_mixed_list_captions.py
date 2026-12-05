"""Invented list-label captions and literal ordinal dates."""
import sys,unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).resolve().parent)]
import aip_mixed_sections as R
from aip.common import Refusal
from mixed_sections_fixtures import PROFILE,page

def read(line):return R.read([page().replace('2.2. A model',line+'\n2.2. A model')],PROFILE)
class ListCaptions(unittest.TestCase):
    def test_reported_list_captions_refuse(self):
        for title in ['1. Other routes','2. OTHER ROUTES','2) DESCRIPTION OF FREE ROUTE AIRSPACE (FRA) NIL','1. SONSTIGE STRECKEN','V. Other routes','I. Other routes','C) Other routes','X) OTHER ROUTES']:
            with self.subTest(title=title):
                with self.assertRaises(Refusal):read(title)
    def test_ordinal_month_is_retained_with_source(self):
        for value in ['1st of May','1st of May 2030']:
            v=read(value);self.assertEqual(len(v['clauses']),2);self.assertIn(value,[r['text'] for r in v['clauses'][0]['source']])
    def test_list_caption_guard_retains_noncaption_items(self):
        for value in ['1) a model item','C) a model item','I. a model item']:
            self.assertEqual(len(read(value)['clauses']),2)
if __name__=='__main__':unittest.main()
