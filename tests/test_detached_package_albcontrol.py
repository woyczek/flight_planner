"""Own invented Albanian-layout cases for a declaration-only second reuse."""
import json,pathlib,re,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from aip import schema,sources,common
from aip.readers import detached_package as R
from test_detached_package_shared import source
ROOT=pathlib.Path(__file__).resolve().parents[1]

def invented():
    m,_=source();p=json.loads((ROOT/'frame/aerodb/sources/albcontrol.json').read_text())
    m['cover']='<p>Albania ALBCONTROL Effective date: 20 FEB 2031 AIP AMDT 02/2031</p>'
    m['gen']=m['gen'].replace('Invented Service','ALBCONTROL')
    m['routes']=m['routes'][1:]
    m['routes']=[re.sub(r'44([0-9]{4}N)',r'41\1',t) for t in m['routes']]
    m['points']=re.sub(r'44([0-9]{4}N)',r'41\1',m['points'])
    return m,p

class AlbanianDeclaration(unittest.TestCase):
    def test_profile_validates_without_a_new_reader_or_host(self):
        _,p=invented();sch=json.loads((ROOT/'frame/aerodb/sources/schema.json').read_text())
        self.assertEqual(schema.errors(p,sch),[]);self.assertEqual(p['reader'],'detached_package')
        self.assertEqual(p['layout']['sectionColumns'],[7]);self.assertEqual(p['intake'],['deposit-package'])
    def test_full_year_cover_reuses_the_existing_identity(self):
        m,p=invented();self.assertEqual(R.identify(m,p)['latest'],{'date':'2031-02-20','amdt':'02/2031'})
    def test_reader_and_common_converter_keep_positions_series_and_bounds(self):
        m,p=invented();g,np,ns,_,_=common.convert_package(R,p,sources.rule_of(p),m,'2031-02-20')
        self.assertEqual((np,ns),(3,2));legs=[f for f in g['features'] if f['properties'].get('sog')=='airway']
        self.assertTrue(all(f['properties']['dir']=='FB' and f['properties']['lower']==7000 for f in legs))
        self.assertEqual(g['features'][0]['geometry']['coordinates'],[22,41])
    def test_full_year_cover_does_not_skip_datum_qualification(self):
        m,p=invented();del m['datum']
        with self.assertRaises(common.Refusal):R.read(m,p)
    def test_omitting_the_datum_setting_cannot_bypass_new_layout_qualification(self):
        m,p=invented();del p['layout']['datumRef'];del m['datum']
        with self.assertRaises(common.Refusal):R.read(m,p)
    def test_an_unread_printed_distance_is_not_an_inferred_edge(self):
        m,p=invented();m['routes'][0]=m['routes'][0].replace('1.0 NM','unknown',1)
        r=R.read(m,p);self.assertEqual(len(r['segments']),1);self.assertGreater(r['stats']['unread'],0)

if __name__=='__main__':unittest.main()
