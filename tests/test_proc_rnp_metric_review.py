import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_rnp_metric_rows as R
def rows():return (ROOT/'tests/fixtures/procedure_authors/rnp_metric/approach.rows.txt').read_text(encoding='utf-8').splitlines()
class MetricReview(unittest.TestCase):
 def test_no_seq_and_all_printed_unread_cells_are_structured(self):
  for old,new in [('+5000 180','5000 180'),('+5000 180','+5000 @180'),('- 7.0 - +5000','- / / +5000')]:
   v=R.read([s.replace(old,new) for s in rows()]);self.assertTrue(all('seq' not in p for t in v['tables'] for p in t['legs']));self.assertIn('cells',v['tables'][0]['partial']['unread']);self.assertTrue(v['warnings'])
 def test_holding_after_last_leg_is_partial_but_resumed_coding_refuses(self):
  a=rows();i=a.index('WAYPOINTS LIST');third='030 CA - - - - - - +7000 - - RNP APCH';good=R.read(a[:i]+[third,'Waypoint Holding']+a[i:]);self.assertEqual(len(good['tables'][0]['legs']),3)
  for marker in ['Waypoint Holding','Remark']:
   bad=R.read(a[:i]+[marker,third]+a[i:]);self.assertEqual(bad['tables'],[]);self.assertEqual(bad['refused'],['RNP Z RWY 35']);self.assertTrue(bad['warnings'])
 def test_refused_envelope_counts_in_output(self):
  a=[s.replace('020 TF','025 TF') for s in rows()];v=R.read(a);n=len(json.dumps(v,ensure_ascii=False,separators=(',',':')))
  with patch.object(R,'MAX_OUTPUT_CHARS',n):self.assertEqual(R.read(a),v)
  with patch.object(R,'MAX_OUTPUT_CHARS',n-1):
   with self.assertRaises(ValueError):R.read(a)
if __name__=='__main__':unittest.main()
