"""Own invented Kyrgyz declaration cases; no real source page or base."""
import json,pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(pathlib.Path(__file__).parent)]
from aip import common,sources,schema
from aip.common import Refusal
from aip.readers import annex_package as R
from test_annex_metric_reuse import source

def invented(flow='FB'):
 m,_=source(flow);p=json.loads((ROOT/'docs/technique/EAIP_KYRGYZ_PROFILE_CANDIDATE.json').read_text(encoding='utf-8'))
 for key in ('cover','gen','datum'):
  m[key]=m[key].replace('Invented Republic',p['country']).replace('Invented Authority',p['publisher'])
 return m,p

class KyrgyzDeclaration(unittest.TestCase):
 def test_candidate_schema_existing_family_and_unregistered_status(self):
  p=json.loads((ROOT/'docs/technique/EAIP_KYRGYZ_PROFILE_CANDIDATE.json').read_text(encoding='utf-8'));sch=json.loads((ROOT/'frame/aerodb/sources/schema.json').read_text(encoding='utf-8'))
  self.assertEqual(schema.errors(p,sch),[]);self.assertEqual(p['reader'],'annex_package');self.assertNotIn(p['id'],sources.load())
 def test_common_conversion_with_the_candidate_as_written(self):
  m,p=invented();g,np,ns,info,dates=common.convert_package(R,p,sources.rule_of(p),m,'2032-01-23');self.assertEqual((np,ns),(3,4));self.assertEqual(info['latest']['date'],'2032-01-22');self.assertIn('metricSource',json.dumps(g));self.assertNotIn(p['id'],sources.load())
 def test_both_flow_senses_and_positions(self):
  for flow in ('F','B','FB'):
   m,p=invented(flow);r=R.read(m,p);self.assertEqual({s['dir'] for s in r['segments']},{flow});self.assertEqual([(x['lat'],x['lon']) for x in r['points']],[(41.,75.),(41.016667,75.),(41.033333,75.)])
 def test_foreign_published_owner_is_refused(self):
  m,p=invented();m['cover']=m['cover'].replace(p['country'],'Other Republic')
  with self.assertRaises(Refusal):R.identify(m,p)
 def test_wrong_hemisphere_is_not_repaired(self):
  m,p=invented();m['points']=m['points'].replace('00N','00S');m['routes']=[s.replace('00N','00S') for s in m['routes']];r=R.read(m,p);self.assertFalse(r['points']);self.assertFalse(r['segments']);self.assertGreater(r['stats']['unread'],0)
 def test_missing_part_does_not_claim_country_scope(self):
  m,p=invented();m['routes']=m['routes'][:1]
  with self.assertRaises(Refusal):R.read(m,p)

if __name__=='__main__':unittest.main()
