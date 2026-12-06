"""Invented generic subject/modal list bodies and existing heading barriers."""
import sys,unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).resolve().parent)]
import aip_mixed_sections as R
from aip.common import Refusal
from mixed_sections_fixtures import PROFILE,page

def source(line):return page().replace('2.2. A model',line+'\n2.2. A model')
def read(line):return R.read([source(line)],PROFILE)
class ListSentences(unittest.TestCase):
    def test_named_subjects_and_list_marks_keep_full_source_and_position(self):
        for line in ['1. Pilots must file a flight plan','A) Operators shall advise ATC','- Pilots must file a flight plan','a) Operators shall advise ATC']:
            value=read(line);self.assertEqual(len(value['clauses']),2);r=next(r for r in value['clauses'][0]['source'] if r['text']==line);self.assertEqual(source(line).splitlines()[r['line']-1],line)
    def test_predicate_titles_and_incomplete_body_still_refuse(self):
        for line in ['1. Areas where flights are permitted','1. Aircraft operators must','C) Airspace which is closed','1. DIRECT ROUTING IS PERMITTED']:
            with self.subTest(line=line):
                with self.assertRaises(Refusal):read(line)
    def test_sentence_at_actual_raw_line_limit_and_one_beyond(self):
        prefix='1. Pilots must file ';line=prefix+'x'*(400-len(prefix));self.assertEqual(len(line),400);self.assertIn(line,[r['text'] for r in read(line)['clauses'][0]['source']])
        with self.assertRaises(Refusal):read(line+'x')

if __name__=='__main__':unittest.main()
