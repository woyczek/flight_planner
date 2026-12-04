import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_named_rnp_annex as R
def rows():return (ROOT/'tests/fixtures/procedure_authors/named_rnp_annex/approach.rows.txt').read_text(encoding='utf-8').splitlines()
class AnnexReview(unittest.TestCase):
 def test_no_seq_and_unread_cells_are_structured(self):
  a=[s.replace('+5000','5000') for s in rows()];v=R.read(a);self.assertTrue(all('seq' not in p for t in v['tables'] for p in t['legs']));self.assertIn('cells',v['tables'][0]['partial']['unread']);self.assertTrue(any('unread' in w for w in v['warnings']))
 def test_recognised_branch_is_reported_when_refused(self):
  a=rows();a.insert(next(i for i,s in enumerate(a) if s.startswith('020 ')),'Remark');v=R.read(a);self.assertEqual(v['tables'],[]);self.assertTrue(v['refused'])
 def test_bad_heading_still_names_the_recognised_route(self):
  a=[s.replace('Variation (NM)','Variation (KM)') for s in rows()];v=R.read(a);self.assertEqual(v['tables'],[]);self.assertEqual(v['refused'],['RNP Z RWY 35'])
 def test_refused_envelope_is_in_output_bound(self):
  a=[s.replace('020 TF','025 TF') for s in rows()];v=R.read(a);n=len(json.dumps(v,ensure_ascii=False,separators=(',',':')))
  with patch.object(R,'MAX_OUTPUT_CHARS',n):self.assertEqual(R.read(a),v)
  with patch.object(R,'MAX_OUTPUT_CHARS',n-1):
   with self.assertRaises(ValueError):R.read(a)
if __name__=='__main__':unittest.main()
