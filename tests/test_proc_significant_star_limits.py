"""Invented STAR pages at the real route/leg limits; no registry changes."""
import copy,sys,time,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import proc_significant_star as R
HEAD=['STANDARD ARRIVAL CHART (STAR)','DESIGNATOR IDENTIFICATION SIGNIFICANT POINTS MAG TRACK DISTANCE ALTITUDE RESTRICTION REMARKS']
def name(i):
    letters=''
    for _ in range(4):letters=chr(65+i%26)+letters;i//=26
    return 'Z'+letters

def routes(count,legs=2):
    rows=HEAD.copy()
    for i in range(count):
        ident=name(i);rows.extend(['\u25b2 REP '+ident+' - - +FL090',ident+' 1A'])
        rows.extend('\u2206 REP P'+str(j).zfill(4)+' 090 1.0 +4200 ft' for j in range(1,legs))
    return rows
class SignificantLimits(unittest.TestCase):
    def test_exact_128_routes_then_129_refuses(self):
        rows=routes(128);before=copy.deepcopy(rows);start=time.monotonic();v=R.read(rows)
        self.assertEqual(len(v['tables']),128);self.assertEqual(rows,before);self.assertLess(time.monotonic()-start,5)
        self.assertEqual(len({t['name'] for t in v['tables']}),128);self.assertEqual(v['warnings'],[])
        with self.assertRaisesRegex(ValueError,'route bound'):R.read(routes(129))
    def test_exact_256_legs_then_257_refuses(self):
        start=time.monotonic();v=R.read(routes(1,256));legs=v['tables'][0]['legs']
        self.assertEqual(len(legs),256);self.assertEqual(legs[-1]['id'],'P0255');self.assertLess(time.monotonic()-start,5)
        self.assertTrue(all('seq' not in p and p['lat'] is None and p['lon'] is None for p in legs))
        with self.assertRaisesRegex(ValueError,'leg bound'):R.read(routes(1,257))
if __name__=='__main__':unittest.main()
