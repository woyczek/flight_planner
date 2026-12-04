"""Invented published UNL remains a reader value handled by the common writer."""
import json,sys,unittest,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from aip.readers import marked_sections as R
from aip import common,sets
from aip.reading_json import segment_size
class UnlimitedMarked(unittest.TestCase):
    def test_published_unlimited_survives_common_conversion(self):
        d=json.loads((ROOT/'tests/fixtures/aip_marked_sections/bundle.json').read_text(encoding='utf-8'));d['texts'][1]=d['texts'][1].replace('FL200','UNL');v=R.read(d['texts'],d['profile'],native=d['native']);self.assertEqual(v['segments'][0]['upper'],math.inf);g,np,ns,info,dates=common.convert(R,d['profile'],sets.Rule(d['profile']),d['texts'],'2030-01-03',native=d['native']);edges=[f for f in g['features'] if f['properties'].get('sog')=='airway'];self.assertEqual(edges[0]['properties']['upper'],'UNL');json.dumps(g,allow_nan=False)
    def test_only_published_positive_unlimited_bounds_are_json_unl(self):
        self.assertEqual(segment_size({'upper':math.inf}),len('{"upper":"UNL"}'))
        for v in [{'upper':-math.inf},{'upper':float('nan')},{'nm':math.inf}]:
            with self.assertRaises(common.Refusal):segment_size(v)
if __name__=='__main__':unittest.main()
