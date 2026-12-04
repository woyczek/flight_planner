import json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_common_coding_grid as R
class Conflict(unittest.TestCase):
 def test_table_and_document_conflict_in_both_directions(self):
  for doc,table in [('ED50','WGS84'),('WGS84','ED50')]:
   d=json.loads((ROOT/'tests/fixtures/procedure_authors/common_coding_grid/coding.json').read_text(encoding='utf-8'));d['rows']=[r.replace('Datum WGS84','Datum '+doc) for r in d['rows']];d['native']['tables'][0]['rows'][0][3]='Coordinates ('+table+')'
   with self.assertRaises(ValueError):R.read(**d)
if __name__=='__main__':unittest.main()
