import json,sys,time,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_significant_star as R
def rows():return (ROOT/'tests/fixtures/procedure_authors/significant_star/star.rows.txt').read_text(encoding='utf-8').splitlines()
class SignificantStar(unittest.TestCase):
 def test_exact_shape_typed_levels_and_unknown_positions(self):
  v=R.read(rows());self.assertEqual(set(v),{'kind','tables','warnings'});t=v['tables'][0];self.assertEqual(len(t['legs']),2);self.assertEqual(t['legs'][1]['alt'],{'type':'min','ft':4200});self.assertTrue(all(p['lat'] is None for p in t['legs']));self.assertTrue(all(not {'seq','publishedLevel','reportingSymbol'} & p.keys() for p in t['legs']));self.assertIn('positions',t['partial']['unread'])
 def test_de_route_k15_shape_is_not_detected(self):
  a=['STANDARD INSTRUMENT ARRIVAL ROUTES (STAR)','Designator IdentificationSignificant Points MagTrack Distance(NM) Minimum Altitude /Flight Level Procedure Remarks','AAAAA 1T AAAAA ONE TANGO','/L50773 AAAAA','101 12 A4000+'];self.assertFalse(R.detect(a));self.assertEqual(R.read(a)['tables'],[])
 def test_unsigned_level_is_unknown_with_warning_and_cells(self):
  v=R.read([s.replace('+4200','4200') for s in rows()]);self.assertIsNone(v['tables'][0]['legs'][1]['alt']);self.assertIn('cells',v['tables'][0]['partial']['unread']);self.assertTrue(any('unread altitude' in w for w in v['warnings']))
 def test_output_budget_exact_and_one_under(self):
  v=R.read(rows());n=len(json.dumps(v,ensure_ascii=False,separators=(',',':')))
  with patch.object(R,'MAX_OUTPUT_CHARS',n):self.assertEqual(R.read(rows()),v)
  with patch.object(R,'MAX_OUTPUT_CHARS',n-1):
   with self.assertRaises(ValueError):R.read(rows())
 def test_exact_input_bound_and_one_over(self):
  a=rows();padding=['']*(R.MAX_ROWS-len(a));padding[0]=' '*(R.MAX_CHARS-sum(map(len,a)));a=padding+a;start=time.monotonic();self.assertEqual(len(R.read(a)['tables']),1);self.assertLess(time.monotonic()-start,5)
  with self.assertRaises(ValueError):R.read(a+[''])
  a[0]+=' '
  with self.assertRaises(ValueError):R.read(a)
 def test_invalid_input_and_unknown_row_refuse_without_extra_keys(self):
  for a in [None,[None],['x']*10001,['x'*1000001]]:
   with self.assertRaises(ValueError):R.read(a)
  v=R.read([s.replace('090 8.5','999 8.5') for s in rows()]);self.assertEqual(v['tables'],[]);self.assertEqual(v['refused'],['ZENAA 2B'])
if __name__=='__main__':unittest.main()
