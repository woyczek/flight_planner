import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_appendix_positions as R
class AppendixDatum(unittest.TestCase):
 def test_position_requires_a_datum_and_printed_declarations_must_agree(self):
  base=['WAYPOINTS LIST','Coordinates (WGS84)','ZENAA 45°00’00.00”N – 010°00’00.00”E'];self.assertIn('ZENAA',R.read(base)['positions']);self.assertEqual(R.read([s.replace('Coordinates (WGS84)','Coordinates') for s in base])['positions'],{})
  for doc,table in [('ED50','WGS84'),('WGS84','ED50')]:
   a=['Datum '+doc]+[s.replace('WGS84',table) for s in base]
   with self.assertRaises(ValueError):R.read(a)
if __name__=='__main__':unittest.main()
