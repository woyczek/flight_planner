"""Invented departure prose at the real input/table limits."""
import copy,sys,time,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import proc_departure_constraints as R

def name(i):
    letters=''
    for _ in range(4):letters=chr(65+i%26)+letters;i//=26
    return 'Z'+letters

def rows(count=1):return ['PISTA 09 RUNWAY 09']+[line for i in range(count) for line in ['SALIDA FICTICIA ('+name(i)+'1A)','Pendiente m\u00ednima de ascenso 4.2% hasta 2800 ft.']]
class DepartureLimits(unittest.TestCase):
    def test_exact_128_tables_then_129_refuses(self):
        a=rows(128);before=copy.deepcopy(a);start=time.monotonic();v=R.read(a)
        self.assertEqual(len(v['tables']),128);self.assertEqual(a,before);self.assertLess(time.monotonic()-start,5)
        self.assertEqual(len(v['warnings']),128);self.assertEqual(len({t['name'] for t in v['tables']}),128)
        self.assertTrue(all(t['runways']==['09'] and len(t['legs'])==1 and t['legs'][0]['lat'] is None for t in v['tables']))
        with self.assertRaisesRegex(ValueError,'table bound'):R.read(rows(129))
    def test_exact_10000_rows_and_million_characters_then_one_over(self):
        a=rows();padding=['']*(R.MAX_ROWS-len(a));padding[0]=' '*(R.MAX_CHARS-sum(map(len,a)));a=padding+a
        self.assertEqual(len(a),10000);self.assertEqual(sum(map(len,a)),1000000);start=time.monotonic();v=R.read(a)
        self.assertEqual(len(v['tables']),1);self.assertLess(time.monotonic()-start,5)
        with self.assertRaisesRegex(ValueError,'input bound'):R.read(a+[''])
        a[0]+=' '
        with self.assertRaisesRegex(ValueError,'input bound'):R.read(a)
if __name__=='__main__':unittest.main()
