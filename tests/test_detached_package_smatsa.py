"""Own invented SMATSA-layout evidence; no original data or installed base."""
import json,pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from aip import schema,sources,common
from aip.readers import detached_package as R
from test_detached_package_shared import source
ROOT=pathlib.Path(__file__).resolve().parents[1]

def invented():
    m,_=source();p=json.loads((ROOT/'docs/technique/EAIP_SMATSA_PROFILE_CANDIDATE.json').read_text())
    for key in ('cover','gen'):m[key]=m[key].replace('Invented Service','SMATSA')
    return m,p

class SmatsaDeclaration(unittest.TestCase):
    def test_profile_is_valid_and_reuses_the_existing_family(self):
        _,p=invented();sch=json.loads((ROOT/'frame/aerodb/sources/schema.json').read_text())
        self.assertEqual(schema.errors(p,sch),[]);self.assertEqual(p['reader'],'detached_package')
        self.assertEqual(p['intake'],['deposit-package']);self.assertNotIn('host',p)
    def test_two_sections_and_published_limits_are_preserved(self):
        m,p=invented();r=R.read(m,p)
        self.assertEqual((len(r['points']),len(r['segments']),r['stats']['routes']),(3,4,2))
        self.assertEqual({s['lower'] for s in r['segments']},{4000,7000})
    def test_actual_common_converter_on_invented_sources(self):
        m,p=invented();g,np,ns,info,dates=common.convert_package(R,p,sources.rule_of(p),m,'2031-02-20')
        self.assertEqual((np,ns),(3,4));self.assertEqual(info['latest']['date'],'2031-02-20')
        legs=[f for f in g['features'] if f['properties'].get('sog')=='airway']
        self.assertEqual(len(legs),4);self.assertTrue(all(f['properties']['dir']=='FB' for f in legs))
    def test_missing_part_or_datum_refuses_the_whole_new_conversion(self):
        for field in ('datum','routes'):
            m,p=invented()
            if field=='routes':m[field]=m[field][:1]
            else:del m[field]
            with self.assertRaises((common.Refusal,KeyError)):common.convert_package(R,p,sources.rule_of(p),m,'2031-02-20')

if __name__=='__main__':unittest.main()
