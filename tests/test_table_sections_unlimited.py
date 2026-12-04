"""Invented UNL bands of all three inherited RNAV table styles."""
import json,sys,unittest,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from aip.readers import table_sections as R
from aip import common,sets
class UnlimitedTables(unittest.TestCase):
    def test_published_unlimited_survives_each_style_and_common_conversion(self):
        for style in ('compact','symbol','spaced'):
            d=json.loads((ROOT/'tests/fixtures/aip_table_sections'/(style+'.json')).read_text(encoding='utf-8'));d['texts'][1]=d['texts'][1].replace('FL 200','UNL').replace('FL200','UNL');v=R.read(d['texts'],d['profile'],native=d['native']);self.assertEqual(v['segments'][0]['upper'],math.inf);g,np,ns,info,dates=common.convert(R,d['profile'],sets.Rule(d['profile']),d['texts'],'2030-01-03',native=d['native']);edges=[f for f in g['features'] if f['properties'].get('sog')=='airway'];self.assertEqual(edges[0]['properties']['upper'],'UNL');json.dumps(g,allow_nan=False)
if __name__=='__main__':unittest.main()
