import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_ils_rnav_segments as R
def rows():return (ROOT/'tests/fixtures/procedure_authors/ils_rnav_segments/approach.rows.txt').read_text(encoding='utf-8').splitlines()
class IlsReview(unittest.TestCase):
 def test_direct_coding_never_borrows_appendix_positions(self):
  a=rows()+['WAYPOINT LIST','Coordinates (WGS84)','ZENAB 51\u00b001\u201900.00\u201dN - 010\u00b000\u201900.00\u201dE'];v=R.read(a);self.assertTrue(v['tables']);self.assertTrue(all(p['lat'] is None and p['lon'] is None for t in v['tables'] for p in t['legs']))

 def test_no_silent_cut_and_refused_name(self):
  for marker in ['Remark','Waypoint Holding']:
   a=rows();a.insert(next(i for i,s in enumerate(a) if s.startswith('020 ')),marker);v=R.read(a);self.assertEqual(v['tables'],[]);self.assertTrue(v['refused']);self.assertTrue(v['warnings'])
 def test_exception_text_is_fixed_and_output_is_bounded(self):
  with patch.object(R,'_table',side_effect=ValueError('LIBRARY_SECRET')):v=R.read(rows())
  self.assertNotIn('LIBRARY_SECRET',str(v));self.assertTrue(v['refused']);good=R.read(rows());n=len(json.dumps(good,ensure_ascii=False,separators=(',',':')))
  with patch.object(R,'MAX_OUTPUT_CHARS',n):self.assertEqual(R.read(rows()),good)
  with patch.object(R,'MAX_OUTPUT_CHARS',n-1):
   with self.assertRaises(ValueError):R.read(rows())
if __name__=='__main__':unittest.main()
