import json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_star_route_grid as R
class MinimumUnits(unittest.TestCase):
 def sample(self,value,heading=None):
  d=json.loads((ROOT/'tests/fixtures/procedure_authors/star_route_grid/star.json').read_text(encoding='utf-8'));d['native']['tables'][0]['rows'][1][4]=value
  if heading:d['native']['tables'][0]['rows'][0][4]=heading
  return R.read(**d)
 def test_unsigned_level_is_unknown_with_warning_and_cells(self):
  v=self.sample('100');self.assertIsNone(v['tables'][0]['legs'][1]['alt']);self.assertIn('cells',v['tables'][0]['partial']['unread']);self.assertTrue(any('unread altitude cell: 100' in w for w in v['warnings']))
 def test_explicit_flight_level_is_scaled(self):self.assertEqual(self.sample('FL100')['tables'][0]['legs'][1]['alt'],{'type':'min','ft':10000})
 def test_explicit_feet_stays_feet(self):self.assertEqual(self.sample('5000 FT')['tables'][0]['legs'][1]['alt'],{'type':'min','ft':5000})
 def test_unsigned_number_requires_feet_in_header(self):self.assertEqual(self.sample('100','MNM IFR Altitude (FT)')['tables'][0]['legs'][1]['alt'],{'type':'min','ft':100})
 def test_signed_but_unitless_level_is_still_unknown(self):self.assertIsNone(self.sample('+100')['tables'][0]['legs'][1]['alt'])
if __name__=='__main__':unittest.main()
