"""Invented explicit-RNAV title/class/accuracy cases, no original extracts."""
import copy,json,pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from aip.common import Refusal
from aip.readers import indsub_package as R
from aip import indexed_inline as S,schema
from test_reference_track_reuse import invented,ROOT
from test_indexed_inline import tagged,change

def scene(reverse=False,spaced=True):
 m,p=invented(True,reverse,chapters=1);d=dict(m);p['layout']['titleStyle']='rnav-suffix'
 d['routes']=[s.replace('Z901_IndSubTable','Z901_(RNAV'+('_'if spaced else'')+'7)_IndSubTable').replace('>Z901<','>Z901 (RNAV'+(' 'if spaced else'')+'7)<').replace('RNP/RNAV Type & Accuracy','Navigation accuracy requirement').replace('RNAV 5','(7)')for s in d['routes']]
 return tagged(d),p

class ExplicitRnav(unittest.TestCase):
 def test_title_class_and_numeric_accuracy_agree_in_both_senses(self):
  for rev in (False,True):
   for spaced in (False,True):
    m,p=scene(rev,spaced);r=R.read(m,p);self.assertEqual(len(r['segments']),2);s=r['segments'][0];self.assertEqual(s['navSpec'],'RNAV 7');self.assertEqual((s['a']['lat'],s['b']['lat'],s['a']['lon']),(12,12.016667,-67));self.assertEqual(s['levelDirections'],{'B':['odd'if rev else'even'],'F':['even'if rev else'odd']});self.assertEqual((s['lower'],s['upper']),(7000,39000))
 def test_unknown_title_style_refuses(self):
  m,p=scene();p['layout']['titleStyle']='country-name'
  with self.assertRaises(Refusal):R.read(m,p)
 def test_old_declarations_do_not_accept_suffixed_classes(self):
  m,p=scene();p['layout'].pop('titleStyle')
  with self.assertRaises(Refusal):R.read(m,p)
 def test_class_and_title_conflict_never_assigns_wrong_route(self):
  m,p=scene()
  for a,b in [('>Z901 (RNAV 7)<','>Z901 (RNAV 8)<'),('>Z901 (RNAV 7)<','>Z902 (RNAV 7)<'),('>Z901 (RNAV 7)<','>Z901<')]:self.assertFalse(R.read(change(m,'routes',a,b),p)['segments'])
 def test_numeric_accuracy_does_not_infer_a_type_without_title(self):
  m,p=invented(True,chapters=1);p['layout']['titleStyle']='rnav-suffix';s=R.read(change(m,'routes','RNAV 5','(7)'),p)['segments'][0];self.assertIsNone(s['navSpec']);self.assertIn('navigation-specification',s['incomplete'])
 def test_conflicting_typed_and_numeric_accuracy_stay_unknown(self):
  m,p=scene()
  for value in ('(8)','RNAV 8','RNP 7','unread',''):
   s=R.read(change(m,'routes','(7)',value),p)['segments'][0];self.assertIsNone(s['navSpec']);self.assertIn('navigation-specification',s['incomplete'])
 def test_unqualified_accuracy_cell_does_not_inherit_the_title(self):
  m,p=scene();s=R.read(change(m,'routes','>(7)<','><del>(7)</del><'),p)['segments'][0];self.assertIsNone(s['navSpec']);self.assertIn(6,s['htmlSource']['unqualifiedColumns'])
 def test_bad_title_inside_table_breaks_ownership(self):
  m,p=scene();bad='<tr><td colspan="8">Z901 (RNP 7)</td></tr>'
  d=change(m,'routes','<tr id="ZAAAA">',bad+'<tr id="ZAAAA">');self.assertFalse(R.read(d,p)['segments'])
 def test_route_gaps_and_bad_coordinates_never_bridge(self):
  m,p=scene()
  for a,b in [('120100N','126100N'),('1.0 NM','99.0 NM'),('1.0 NM','1.0')]:
   r=R.read(change(m,'routes',a,b),p);self.assertLess(len(r['segments']),2);self.assertGreater(r['stats']['unjoined'],0)
 def test_conventional_rows_are_preserved_under_same_opt_in(self):
  m,p=invented(False,chapters=1);a=R.read(m,p);p['layout']['titleStyle']='rnav-suffix';self.assertEqual(a,R.read(m,p))
 def test_duplicate_or_damaged_class_never_selects_one_navigation_type(self):
  m,p=scene()
  with self.assertRaises(Refusal):R.read(change(m,'routes','RNAV_7','RNAV_0'),p)
  r=R.read(change(m,'routes','Z901_(RNAV_7)_IndSubTable','Z901_(RNAV_7)_IndSubTable ENR_3_2_Z901_(RNAV_8)_IndSubTable'),p);self.assertFalse(r['segments']);self.assertGreater(r['stats']['unsupported_tables'],0)
 def test_new_candidate_has_own_declaration_gate(self):
  q=json.loads((ROOT/'docs/technique/EAIP_RWANDA_RNAV_PROFILE_CANDIDATE.json').read_text(encoding='utf-8'));self.assertEqual(q['reader'],'indsub_package');self.assertEqual(q['layout']['titleStyle'],'rnav-suffix');self.assertEqual(q['layout']['parts'],['3.1','3.2']);self.assertEqual(schema.errors(q,json.loads((ROOT/'frame/aerodb/sources/schema.json').read_text(encoding='utf-8'))),['$.cases: number of items'])

if __name__=='__main__':unittest.main()
