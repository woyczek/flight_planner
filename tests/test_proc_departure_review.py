import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_departure_constraints as R
class DepartureReview(unittest.TestCase):
 def rows(self):return (ROOT/'tests/fixtures/procedure_authors/es/constraints.rows.txt').read_text(encoding='utf-8').splitlines()
 def test_exact_shape_without_record_or_completeness_fields(self):
  v=R.read(self.rows());self.assertEqual(set(v),{'kind','tables','warnings'});self.assertEqual(v['kind'],'SID')
  for t in v['tables']:
   self.assertFalse({'icao','status','doubt','complete'} & t.keys());self.assertNotIn('sourceExcerpt',t['chart_data']['departureConstraints']);self.assertTrue(all('seq' not in p and p['lat'] is None for p in t['legs']))
 def test_exact_output_bound(self):
  a=self.rows();v=R.read(a);n=len(json.dumps(v,ensure_ascii=False,separators=(',',':')))
  with patch.object(R,'MAX_OUTPUT_CHARS',n):self.assertEqual(R.read(a),v)
  with patch.object(R,'MAX_OUTPUT_CHARS',n-1):
   with self.assertRaises(ValueError):R.read(a)
if __name__=='__main__':unittest.main()
