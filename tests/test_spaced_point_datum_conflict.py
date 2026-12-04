import json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from aip import spaced_point_cells as R
class Conflict(unittest.TestCase):
 def test_table_and_document_conflict_in_both_directions(self):
  for doc,table in [('ED50','WGS84'),('WGS84','ED50')]:
   d=json.loads((ROOT/'tests/fixtures/aip_spaced_point_cells/pages.json').read_text(encoding='utf-8'));d['texts'][0]=d['texts'][0].replace('Legend for','Datum '+doc+'\nLegend for');d['texts']=[t.replace('DESIGNATOR COORDINATES ATS','DESIGNATOR COORDINATES ('+table+') ATS') for t in d['texts']]
   with self.assertRaises(R.Refusal):R.read(d['texts'],d['profile'])
if __name__=='__main__':unittest.main()
