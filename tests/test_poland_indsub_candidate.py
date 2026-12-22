"""Poland declaration, proved with invented pages rather than publisher extracts."""
import copy,json,pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
from aip import schema
from aip.sets import Rule
from aip.common import convert_package
from aip.readers import indsub_package as R
from test_indsub_sections import scene,tagged,changed

def declaration():
    return json.loads((ROOT/'docs/technique/EAIP_POLAND_HTML_PROFILE_CANDIDATE.json').read_text())

def invented():
    m,_=scene();p=declaration()
    def replace(s):
        return s.replace('Arcadia',p['country']).replace('Fixture AIS',p['publisher']).replace('420000N','520000N').replace('420100N','520100N').replace('0040000E','0180000E')
    return tagged({k:[replace(s)for s in v]if isinstance(v,list)else replace(v)for k,v in m.items()}),p

class PolandDeclaration(unittest.TestCase):
    def test_candidate_schema_and_existing_family(self):
        p=declaration();self.assertEqual(p['reader'],'indsub_package')
        self.assertEqual(schema.errors(p,json.loads((ROOT/'frame/aerodb/sources/schema.json').read_text())),[])
        for role in ('routes','routes2','routes3'):self.assertLessEqual(len(p['members'][role]),64)
    def test_own_invented_coordinates_and_source_bytes(self):
        m,p=invented();r=R.read(m,p);s=r['segments'][0]
        self.assertEqual((s['a']['lat'],s['a']['lon']),(52.0,18.0));self.assertEqual(s['dir'],'FB')
        self.assertEqual(s['htmlSource']['sha256'],m.origins['routes'][0]['sha256'])
        g=convert_package(R,p,Rule(p),m,'2032-01-23')[0]
        self.assertEqual(g['readerStamp']['cycle'],'2032-01-22')
        self.assertTrue(all('sha256'in f['properties']['htmlSource']for f in g['features']))
    def test_both_published_directions_have_their_own_case(self):
        m,p=invented()
        for a,b,want in [('210 ↓','','F'),('','200 ↑','B')]:
            q=changed(changed(m,'210 ↓',a),'200 ↑',b);self.assertEqual(R.read(q,p)['segments'][0]['dir'],want)
    def test_damaged_position_or_distance_is_accounted_without_link(self):
        m,p=invented()
        for old,new in [('520100N','990100N'),('000° - 1.0','000° - 90.0')]:
            r=R.read(changed(m,old,new),p);self.assertFalse(r['segments']);self.assertGreater(r['stats']['unread'],0)

if __name__=='__main__':unittest.main()
