"""Invented civil prose, list sentences, explicit intervals and quoted scope."""
import sys,unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).resolve().parent)]
import aip_mixed_sections as R
from aip.common import Refusal
from mixed_sections_fixtures import PROFILE,page

def read(line):return R.read([page().replace('2.2. A model',line+'\n2.2. A model')],PROFILE)
class CivilRanges(unittest.TestCase):
    def test_civil_words_are_not_bare_roman_headings(self):
        for line in ['Civil aviation authority approval is required','civil and military traffic','did not apply','il est requis']:
            self.assertIn(line,[r['text'] for r in read(line)['clauses'][0]['source']])
    def test_list_sentences_and_explicit_intervals_are_retained(self):
        for line in ['- Aircraft must file a model plan','• Flights are permitted','a) Aircraft must file','5.5 - 6.0 NM','1000 - 2000 ft','5 NM - 10 NM']:
            self.assertIn(line,[r['text'] for r in read(line)['clauses'][0]['source']])
    def test_quoted_and_direction_masked_captions_refuse(self):
        for line in ['1. “Other routes”','1. ‹Other routes›','1. <Other routes>','3 NM North of Other routes']:
            with self.assertRaises(Refusal):read(line)
if __name__=='__main__':unittest.main()
