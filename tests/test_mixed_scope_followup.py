"""Invented subsection scope versus literal-number continuations."""
import sys,unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).resolve().parent)]
import aip_mixed_sections as R
from aip.common import Refusal
from mixed_sections_fixtures import PROFILE,page
class MixedScope(unittest.TestCase):
    def test_unknown_scope_markers_refuse(self):
        for marker in ['3) Other','3- Other','III. Other','3. 3D model routes','3 Hours of model use','3.\nOther model routes','3: Other','3 other routes','2.2 An invented second requirement']:
            with self.subTest(marker=marker):
                with self.assertRaises(Refusal):R.read([page().replace('2.2. A model',marker+'\n2.2. A model')],PROFILE)
    def test_literal_continuations_are_retained_verbatim(self):
        for line in ['121.500.','5.5. An invented continuation','5000 feet','90 degrees','1000 AMSL','2 aircraft','10 000 FT','26 June 2030','1.','2.2 NM model distance']:
            with self.subTest(line=line):
                v=R.read([page().replace('2.2. A model',line+'\n2.2. A model')],PROFILE);self.assertEqual(len(v['clauses']),2);self.assertIn(line,[r['text'] for r in v['clauses'][0]['source']])
    def test_unicode_separators_refuse_before_split(self):
        for c in ['\u2028','\u2029']:
            with self.assertRaises(Refusal):R.read([page()+c],PROFILE)
if __name__=='__main__':unittest.main()
