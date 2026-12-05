"""Invented literal/heading pairs: comma decimals, complete tails and split markers."""
import itertools,sys,unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).resolve().parent)]
import aip_mixed_sections as R
from aip.common import Refusal
from mixed_sections_fixtures import PROFILE,page

def source(line):return page().replace('2.2. A model',line+'\n2.2. A model')
def read(line):return R.read([source(line)],PROFILE)
class LiteralHeadings(unittest.TestCase):
    def test_comma_decimals_keep_the_literal_and_original_position(self):
        for line in ['5,5 NM','121,500 MHz','3,000 ft']:
            v=read(line);c=v['clauses'][0];self.assertEqual(len(v['clauses']),2);r=next(r for r in c['source'] if r['text']==line);self.assertEqual(source(line).splitlines()[r['line']-1],line)
    def test_all_reported_unknown_titles_refuse(self):
        for title in ['V Other routes','X Other routes','III- Other','3-4 NM Other routes','3-day Other routes','3:1 Other','CIV Other routes','3:4 Other routes','10-hour Other routes','CIV 3. OTHER ROUTES','CIV/MIL OTHER ROUTES','3.1.\nOther routes','2.\nOther routes']:
            with self.subTest(title=title):
                with self.assertRaises(Refusal):read(title)
    def test_all_reported_continuations_are_preserved(self):
        for line in ['118 MHz','8 kHz','5000 Feet','5NM','1000ft','1st a model item','5°','50%','1/2','hPa','knots','miles','100 or above','2026','2026 applicable edition','Z801','ABCD','1) a model item','C) a model item','I. a model item','CD','MD 80','LIM']:
            with self.subTest(line=line):
                v=read(line);self.assertEqual(len(v['clauses']),2);self.assertIn(line,[r['text'] for r in v['clauses'][0]['source']])
    def test_literal_prefix_does_not_exempt_a_title_tail(self):
        for prefix,tail in itertools.product(['3-4 NM','3-day','3:1','10-hour','CIV','121,500 MHz','5000 Feet','5NM'],['Other routes','other routes','OTHER ROUTES']):
            with self.subTest(prefix=prefix,tail=tail):
                with self.assertRaises(Refusal):read(prefix+' '+tail)
    def test_split_markers_use_the_following_source_line(self):
        for marker in ['3.1.','2.','3.5.']:
            with self.assertRaises(Refusal):read(marker+'\nOther routes')
        for marker in ['2.','3.5.']:
            self.assertEqual(len(read(marker)['clauses']),2)
    def test_known_traffic_and_aircraft_words_do_not_hide_numbered_scope(self):
        for prefix in ['CIV','MIL','CD','MD']:
            with self.assertRaises(Refusal):read(prefix+' 3. OTHER ROUTES')
if __name__=='__main__':unittest.main()
