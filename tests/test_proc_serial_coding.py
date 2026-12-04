import json,sys,time,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_serial_coding as R
def rows():return (ROOT/'tests/fixtures/procedure_authors/named_rnp/approach.rows.txt').read_text(encoding='utf-8').splitlines()[2:]
T=['RNP Z RWY 36','RNP Z','36',None]
class SerialCoding(unittest.TestCase):
 def test_no_sequence_on_leg_and_typed_printed_cells(self):
  t=R._table(R._rows(rows()),T);self.assertEqual(len(t['legs']),4);self.assertTrue(all('seq' not in p for p in t['legs']));self.assertEqual(t['legs'][0]['alt'],{'type':'min','ft':4800})
 def test_terminating_section_after_last_leg_is_partial_not_truncated(self):
  for marker in ['Remark','Waypoint Holding']:
   t=R._table(R._rows(rows()+[marker,'Uninterpreted appendix']),T);self.assertEqual(len(t['legs']),4)
 def test_coding_after_remark_or_holding_refuses_entire_branch(self):
  for marker in ['Remark','Waypoint Holding']:
   a=rows();i=next(i for i,s in enumerate(a) if s.startswith('020 '));a.insert(i,marker)
   with self.assertRaises(ValueError):R._table(R._rows(a),T)
 def test_unsigned_altitude_and_unsupported_speed_warn(self):
  for speed in ['@180','+180']:
   a=[r.replace('+3200','3200').replace('180 - RNP',speed+' - RNP') for r in rows()];w=[];t=R._table(R._rows(a),T,warning=w.append);self.assertIsNone(t['legs'][1]['alt']);self.assertIsNone(t['legs'][1]['kt']);self.assertEqual(len(w),2);self.assertIn('cells',t['partial']['unread'])
 def test_exact_input_and_output_budgets(self):
  a=rows();a+=['']*(R.MAX_ROWS-len(a));a[-1]=' '*(R.MAX_CHARS-sum(map(len,a)));started=time.monotonic();t=R._table(R._rows(a),T);self.assertLess(time.monotonic()-started,5)
  with self.assertRaises(ValueError):R._rows(a+[''])
  with self.assertRaises(ValueError):R._rows(a[:-1]+[a[-1]+' '])
  n=len(R.dump(t))
  with patch.object(R,'MAX_OUTPUT_CHARS',n):self.assertEqual(R._table(R._rows(a),T),t)
  with patch.object(R,'MAX_OUTPUT_CHARS',n-1):
   with self.assertRaises(ValueError):R._table(R._rows(a),T)
if __name__=='__main__':unittest.main()
