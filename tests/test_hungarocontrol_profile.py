"""Invented headed NIL/FRA pages prove the new profile through existing common intake."""
import copy,json,sys,time,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from aip import readers,schema,sets,common,sources
P=json.loads((ROOT/'frame/aerodb/sources/hungarocontrol.json').read_text(encoding='utf-8'))
R=readers.load(P['reader'])

def members():return json.loads((ROOT/'tests/fixtures/aip_hungarocontrol/members.json').read_text(encoding='utf-8'))
def convert(m=None,p=None):
    p=P if p is None else p
    return common.convert_package(R,p,sets.Rule(p),members() if m is None else m,'2030-01-04')

class HungarianProfile(unittest.TestCase):
    def test_profile_schema_and_closed_existing_family(self):
        sch=json.loads((ROOT/'frame/aerodb/sources/schema.json').read_text(encoding='utf-8'));self.assertEqual(schema.errors(P,sch),[]);self.assertEqual(P['reader'],'fra_points');self.assertEqual(P['contents'],['points']);self.assertIn('K899',P['cases']);self.assertEqual(sources.rule_of(P).template,P['file'])
    def test_exact_pure_reader_shape_and_published_relevance(self):
        m=members();before=copy.deepcopy(m);v=R.read(m,P);self.assertEqual(m,before);self.assertEqual(set(v),{'points','segments','extra','stats'});self.assertEqual([(p['id'],p['fraRelevance']) for p in v['points']],[('ZENAA',['I','E']),('ZENAB',[]),('ZENAC',['X','D'])]);self.assertEqual(v['segments'],[]);self.assertTrue(all(type(x) is int for x in v['stats'].values()))
    def test_common_conversion_preserves_positions_roles_and_no_awy(self):
        geo,np,ns,info,dates=convert();self.assertEqual((np,ns,info['part']),(3,0,'4.4.1'));self.assertEqual([(x['part'],x['publishedNil']) for x in info['routeSections']],[('3.1',True),('3.2',True),('3.3',True)]);self.assertTrue(all(f['properties']['sog']=='point' for f in geo['features']));self.assertEqual(geo['features'][0]['geometry']['coordinates'],[20.0,46.5]);self.assertEqual(geo['routes'],[])
    def test_first_four_nil_sections_are_each_required(self):
        for role in ['enr31','enr32','enr33','enr44nil']:
            m=members();m[role][0]=m[role][0].replace('\nNIL\n','\nA1 463000N 0200000E\n')
            with self.subTest(role=role),self.assertRaises(common.Refusal):convert(m)
    def test_missing_original_is_not_published_nil(self):
        for role in members():
            m=members();del m[role]
            with self.subTest(role=role),self.assertRaises(common.Refusal):convert(m)
    def test_wrong_country_publisher_section_and_page_refuse(self):
        for old,new in [('HUNGARY','INVENTED'),('HungaroControl','Invented AIS'),('ENR 3.1 - 2','ENR 3.2 - 2')]:
            m=members();m['enr31'][1]=m['enr31'][1].replace(old,new)
            with self.assertRaises(common.Refusal):convert(m)
    def test_blank_page_is_only_final_and_cannot_carry_unread_text(self):
        m=members();m['enr31'].append(m['enr31'][0].replace('ENR 3.1 - 1','ENR 3.1 - 3'))
        with self.assertRaises(common.Refusal):convert(m)
        m=members();m['enr31'][1]+='\nExtra route'
        with self.assertRaises(common.Refusal):convert(m)
    def test_unknown_role_is_not_supplied_from_other_row(self):
        m=members();m['enr44'][0]=m['enr44'][0].replace('Nil (I)','Nil unknown')
        with self.assertRaises(common.Refusal):convert(m)
    def test_conflicting_position_and_invalid_dms_refuse(self):
        for old,new in [('ZENAC 463200N','ZENAA 463200N'),('463000N','469900N')]:
            m=members();m['enr44']=[x.replace(old,new) for x in m['enr44']]
            with self.assertRaises(common.Refusal):convert(m)
    def test_profile_with_airways_cannot_create_routes_from_nil(self):
        p=copy.deepcopy(P);p['contents']=['points','airways']
        with self.assertRaisesRegex(common.Refusal,'') as caught:convert(p=p)
        self.assertEqual(caught.exception.reason,'no-routes')
    def test_actual_section_page_limit_and_one_over(self):
        m=members();first=m['enr31'][0];m['enr31']=[first]+[first.replace('ENR 3.1 - 1','ENR 3.1 - '+str(k)) for k in range(2,R.MAX_PAGES+1)];self.assertEqual(R.identify(m,P)['routeSections'][0]['pages'],R.MAX_PAGES);m['enr31'].append(first.replace('ENR 3.1 - 1','ENR 3.1 - '+str(R.MAX_PAGES+1)))
        with self.assertRaises(common.Refusal):R.identify(m,P)
    def test_actual_page_text_limit_and_one_over(self):
        m=members();text=m['enr31'][0];missing=200000-len(text);m['enr31'][0]=text+(' \n'*(missing//2))+(' '*(missing%2));started=time.monotonic();self.assertTrue(R.identify(m,P));self.assertLess(time.monotonic()-started,5);m['enr31'][0]+=' '
        with self.assertRaises(common.Refusal):R.identify(m,P)

if __name__=='__main__':unittest.main()
