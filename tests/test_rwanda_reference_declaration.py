"""Own invented declaration proof for the conventional reference-track grammar."""
import copy,json,pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from aip.common import Refusal
from aip.readers import indsub_package as R
from aip import schema
from test_reference_track_reuse import invented,ROOT
from test_indexed_inline import tagged,change

def scene(reverse=False):
 m,p=invented(False,reverse,chapters=1);q=json.loads((ROOT/'docs/technique/EAIP_RWANDA_PROFILE_CANDIDATE.json').read_text(encoding='utf-8'))
 p.update({k:q[k]for k in ('id','zone','country','publisher')});p['layout'].update({k:q['layout'][k]for k in ('coverStyle','bounds','authorityStatement')})
 d=dict(m);d['cover']=d['cover'].replace('Arcadia',p['country']).replace('9-32','9/32');d['gen']='<h2>GEN 0.1</h2><p>Invented source '+p['country']+' '+p['publisher']+'</p><p>'+p['layout']['authorityStatement']+'</p>'
 for role in ('routes','points'):
  def coordinates(s):return s.replace('120000N 0670000W','020000S 0300000E').replace('120100N 0670000W','020100S 0300000E').replace('120200N 0670000W','020200S 0300000E').replace(' CLASS A',' (Class A/C)')
  d[role]=[coordinates(s)for s in d[role]]if isinstance(d[role],list)else coordinates(d[role])
 d['datum']=[s.replace('System -- 1984 (WGS-84) geodetic','System 1984 (WGS 84) geodetic')for s in d['datum']]
 return tagged(d),p

class RwandaDeclaration(unittest.TestCase):
 def test_own_declared_both_senses_south_coordinates_and_constraints(self):
  for rev in (False,True):
   m,p=scene(rev);r=R.read(m,p);self.assertEqual(len(r['segments']),2);s=r['segments'][0];self.assertEqual((s['a']['lat'],s['b']['lat'],s['a']['lon']),(-2,-2.016667,30));self.assertEqual((s['lower'],s['upper'],s['minimumFlightAltitudeText']),(7000,39000,'FL 090'));self.assertEqual(s['levelDirections'],{'B':['odd'if rev else'even'],'F':['even'if rev else'odd']});self.assertIsNone(s['navSpec'])
 def test_complete_source_datum_required_not_a_spheroid_hint(self):
  m,p=scene()
  for a,b in [('All published geographical coordinates','Some published geographical coordinates'),('System 1984','System1984'),('WGS 84','ED50')]:
   with self.assertRaises(Refusal):R.read(change(m,'datum',a,b),p)
 def test_visible_source_prose_is_not_a_second_amendment_descriptor(self):
  m,p=scene();d=dict(m);d['cover']+='<p>This AIRAC AMDT contains invented changes.</p>';self.assertEqual(R.identify(tagged(d),p)['latest']['amdt'],'9/2032')
  d['cover']+='<p>AIRAC AMDT unread</p>'
  with self.assertRaises(Refusal):R.identify(tagged(d),p)
 def test_both_punctuation_variants_remain_closed(self):
  m,p=scene()
  for a,b in [('9/32','9-32'),('9/32','9/31'),('9/32','9/32 unread'),('9/32','0/32')]:
   with self.assertRaises(Refusal):R.identify(change(m,'cover',a,b),p)
 def test_no_rnav_title_or_foreign_table_accepted_by_conventional_declaration(self):
  m,p=scene()
  with self.assertRaises(Refusal):R.read(change(m,'routes','ENR_3_1','ENR_3_2'),p)
  self.assertFalse(R.read(change(m,'routes','>Z901<','>Z901 (RNAV10)<'),p)['segments'])
 def test_damaged_cell_or_unit_cannot_fill_a_missing_leg(self):
  m,p=scene()
  for a,b in [('020100S','026100S'),('1.0 NM','100.0 NM'),('1.0 NM','1.0 KM')]:
   r=R.read(change(m,'routes',a,b),p);self.assertLess(len(r['segments']),2);self.assertGreater(r['stats']['unjoined'],0)
 def test_amended_band_stays_unknown_and_unlimited_is_not_a_ceiling(self):
  m,p=scene();s=R.read(change(m,'routes','FL 390 FL 070 FL 090 (Class A/C)','UNL FL 070 Class A'),p)['segments'][0];self.assertEqual(s['lower'],7000);self.assertIsNone(s['upper'])
  s=R.read(change(m,'routes','FL 390 FL 070','<del>FL 410 FL 090</del>FL 390 FL 070'),p)['segments'][0];self.assertIsNone(s['lower']);self.assertIn(2,s['htmlSource']['unqualifiedColumns'])
 def test_unknown_class_shape_keeps_altitude_unknown(self):
  m,p=scene();s=R.read(change(m,'routes','(Class A/C)','(Class MAYBE)'),p)['segments'][0];self.assertIsNone(s['lower']);self.assertIsNone(s['upper']);self.assertIn('vertical-limits',s['incomplete'])
 def test_declaration_stays_author_only_and_has_no_runtime_country_branch(self):
  q=json.loads((ROOT/'docs/technique/EAIP_RWANDA_PROFILE_CANDIDATE.json').read_text(encoding='utf-8'));self.assertEqual(q['reader'],'indsub_package');self.assertEqual(q['layout']['parts'],['3.1']);self.assertEqual(schema.errors(q,json.loads((ROOT/'frame/aerodb/sources/schema.json').read_text(encoding='utf-8'))),['$.cases: number of items'])
  m,p=scene();a=R.read(m,p);p['id']='other_id';self.assertEqual(a,R.read(m,p))

if __name__=='__main__':unittest.main()
