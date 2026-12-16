"""Country declaration proof on invented pages, not original AIP excerpts."""
import json,pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from aip import schema,sources,common
from aip.readers import annex_package as R
from test_annex_package_variants import source

class ArmeniaDeclaration(unittest.TestCase):
    def test_candidate_schema_and_common_conversion(self):
        p=json.loads((ROOT/'docs/technique/EAIP_ARMATS_PROFILE_CANDIDATE.json').read_text(encoding='utf-8'))
        sch=json.loads((ROOT/'frame/aerodb/sources/schema.json').read_text(encoding='utf-8'))
        self.assertEqual(schema.errors(p,sch),[])
        m,_=source();g,np,ns,info,dates=common.convert_package(R,p,sources.rule_of(p),m,'2032-01-23')
        self.assertEqual((np,ns),(3,2));self.assertEqual(info['latest']['date'],'2032-01-22')
        encoded=json.dumps(g,sort_keys=True)
        self.assertIn('verticalNotes',encoded);self.assertIn('vertical-notes',encoded)
    def test_candidate_is_not_a_live_source_declaration(self):
        self.assertNotIn('armats',sources.load())
    def test_positions_and_direction_both_senses(self):
        p=json.loads((ROOT/'docs/technique/EAIP_ARMATS_PROFILE_CANDIDATE.json').read_text(encoding='utf-8'))
        for flow in ('F','B','FB'):
            m,_=source(flow=flow);r=R.read(m,p)
            self.assertEqual({s['dir'] for s in r['segments']},{flow})
            self.assertEqual([(x['lat'],x['lon']) for x in r['points']],[(40.0,45.0),(40.016667,45.0),(40.033333,45.0)])

if __name__=='__main__':unittest.main()
