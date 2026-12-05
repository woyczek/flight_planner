"""Invented Unicode/title scope and literal decimal continuation counterexamples."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
import aip_mixed_sections as R
from aip.common import Refusal
from mixed_sections_fixtures import PROFILE,page


class MixedEdges(unittest.TestCase):
    def test_titlecase_unicode_colon_and_missing_stop_headings_refuse(self):
        for heading in ['3. Other model routes','3. Část modelových tras','3: Other routes','3:Other routes','3 Other routes','3. (Other routes)','10000. Other routes']:
            with self.subTest(heading=heading):
                with self.assertRaises(Refusal):R.read([page().replace('2.2. A model',heading+'\n2.2. A model')],PROFILE)
    def test_decimal_frequency_distance_and_time_stay_literal_source(self):
        for literal in ['118.700 MHz model frequency','2.2 NM model distance','0.25 NM model threshold','12 NM model distance','5000 FT model level','03:25 UTC model time','26 JUN 2030']:
            text=page().replace('2.2. A model','2.1. model continuation\n'+literal+'\n2.2. A model');v=R.read([text],PROFILE);self.assertEqual(len(v['clauses']),2);self.assertTrue(any(r['text']==literal for r in v['clauses'][0]['source']))
    def test_decimal_without_second_stop_is_not_a_new_clause_number(self):
        text=page().replace('2.2. A model','2.2 A model');v=R.read([text],PROFILE);self.assertEqual(len(v['clauses']),1);self.assertIn('2.2 A model',v['clauses'][0]['source'][-1]['text'])
    def test_explicit_malformed_or_unsupported_hierarchical_numbers_refuse(self):
        for marker in ['3.1.','2.0.','2.1000.','2.2.1.']:
            with self.assertRaises(Refusal):R.read([page().replace('2.2.',marker)],PROFILE)

    def test_c1_controls_cannot_be_consumed_as_line_separators(self):
        for c in ['\u0080','\u0085','\u009f']:
            with self.assertRaises(Refusal):R.read([page()+c],PROFILE)

if __name__=='__main__':unittest.main()
