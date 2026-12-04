import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_ils_segments_annex as R
def rows():return (ROOT/'tests/fixtures/procedure_authors/ils_segments_annex/approach.rows.txt').read_text(encoding='utf-8').splitlines()
class IlsAnnexReview(unittest.TestCase):
 def test_no_seq_and_unread_cells(self):
  a=[s.replace('+3200 180','3200 @180') for s in rows()];v=R.read(a);self.assertTrue(all('seq' not in p for t in v['tables'] for p in t['legs']));self.assertIn('cells',v['tables'][0]['partial']['unread']);self.assertTrue(v['warnings'])
 def test_bad_heading_still_names_the_recognised_route(self):
  a=[s.replace('Variation (NM)','Variation (KM)') for s in rows()];v=R.read(a);self.assertEqual(v['tables'],[]);self.assertTrue(v['refused'])
 def test_refused_branch_name_is_not_lost_by_annex(self):
  a=rows();a.insert(next(i for i,s in enumerate(a) if s.startswith('020 ')),'Remark');v=R.read(a);self.assertEqual(v['tables'],[]);self.assertTrue(v['refused'])
if __name__=='__main__':unittest.main()
