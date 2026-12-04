import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_rnp_star_rows as R
def rows():return (ROOT/'tests/fixtures/procedure_authors/it/nonserial_star.rows.txt').read_text(encoding='utf-8').splitlines()
class StarDatum(unittest.TestCase):
 def test_bare_coordinates_heading_is_not_wgs84(self):
  v=R.read([s.replace('Coordinates (WGS84)','Coordinates') for s in rows()]);self.assertTrue(all(p['lat'] is None for t in v['tables'] for p in t['legs']));self.assertTrue(any('datum' in w for w in v['warnings']))
 def test_printed_document_table_conflict_refuses(self):
  for doc,table in [('ED50','WGS84'),('WGS84','ED50')]:
   with self.assertRaises(ValueError):R.read(['Datum '+doc]+[s.replace('Coordinates (WGS84)','Coordinates ('+table+')') for s in rows()])
if __name__=='__main__':unittest.main()
