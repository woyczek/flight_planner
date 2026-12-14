"""Invented country declarations, independently selected tests and no execution."""
import copy,json,pathlib,sys,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
import reader_reuse_usage as R

def profiles():return {'alpha':{'reader':'shared_grid','zone':'aa','country':'Invented Alpha','layout':{'parts':['3.2']},'cases':['K800','K801']},'beta':{'reader':'shared_grid','zone':'zz','country':'Invented Beta','layout':{'parts':['3.2'],'style':'split'},'cases':['K802','K801']}}
def procedures():return [{'id':'invented-a','reader':'proc_layouts','layouts':['shared-code'],'state':'Invented Alpha','zones':['aa'],'fixtures':['invented-a'],'kinds':['SID']},{'id':'invented-b','reader':'proc_layouts','layouts':['shared-code'],'state':'Invented Beta','zones':['zz'],'fixtures':['invented-b'],'kinds':['STAR']}]

class Usage(unittest.TestCase):
 def test_two_countries_share_one_reader_and_keep_separate_cases(self):
  p=profiles();saved=copy.deepcopy(p);d=R.derive(p,[]);self.assertEqual(p,saved);self.assertEqual(len(d['readers']),1);r=d['readers'][0];self.assertEqual([u['declaration'] for u in r['users']],['alpha','beta']);self.assertEqual(r['cases'],['K800','K801','K802']);self.assertEqual(r['users'][0]['cases'],['K800','K801']);self.assertEqual(r['users'][1]['cases'],['K802','K801']);self.assertEqual(r['users'][1]['settings'],['parts','style'])
 def test_a_declaration_change_recomputes_all_country_users_and_test_scopes(self):
  p=profiles();p['beta']['reader']='other_grid';d=R.derive(p,[]);self.assertEqual({r['reader']:r['cases'] for r in d['readers']},{'shared_grid':['K800','K801'],'other_grid':['K801','K802']})
 def test_same_procedure_layout_unions_country_fixture_scopes(self):
  r=R.derive({},procedures())['readers'][0];self.assertEqual(r['reader'],'proc_layouts/shared-code');self.assertEqual(r['fixtures'],['invented-a','invented-b']);self.assertEqual(len(r['users']),2)
 def test_different_procedure_layouts_are_not_mistaken_for_one_shared_grammar(self):
  p=procedures();p[1]['layouts']=['other-code'];self.assertEqual(len(R.derive({},p)['readers']),2)
 def test_declaration_order_cannot_change_output(self):
  p=profiles();a=R.derive(p,procedures());b=R.derive(dict(reversed(list(p.items()))),list(reversed(procedures())));self.assertEqual(json.dumps(a),json.dumps(b))
 def test_unavailable_procedure_declaration_is_not_a_reader_user(self):
  self.assertEqual(R.derive({},[{'id':'invented-none','reader':None}])['readers'],[])
 def test_derived_audit_never_opens_sources_or_executes_country_cases(self):
  import builtins,subprocess
  with patch.object(builtins,'open',side_effect=AssertionError('unexpected IO')),patch.object(subprocess,'run',side_effect=AssertionError('unexpected execution')):self.assertEqual(R.derive(profiles(),[]),R.derive(profiles(),[]))
 def test_legacy_publisher_reader_name_is_preserved(self):
  p=profiles();p['alpha']['reader']='invented_publisher';self.assertIn('invented_publisher',[r['reader'] for r in R.derive(p,[])['readers']])

if __name__=='__main__':unittest.main()
