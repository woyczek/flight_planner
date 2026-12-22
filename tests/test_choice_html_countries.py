"""Each new declaration is replayed on its own invented source pages."""
import copy,json,pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
from aip import schema
from aip.common import Refusal,convert_package
from aip.sets import Rule
from aip.readers import annex_package as R
from test_choice_html_reuse import invented,bound

def scene(key):
 p=json.loads((ROOT/'docs/technique'/('EAIP_'+key.upper()+'_PROFILE_CANDIDATE.json')).read_text())
 m,_=invented(key=='singapore');lat='12'if key=='singapore'else'22';lon='103'if key=='singapore'else'113'
 def change(s):
  s=s.replace('Arcadia',p['country']).replace('Fixture AIS',p['publisher']).replace('0030000E',lon+'0000E')
  for n in ('00','01','02'):s=s.replace('42'+n+'00N',lat+n+'00N')
  return s
 for k,v in m.items():m[k]=[change(s)for s in v]if isinstance(v,list)else change(v)
 m['routes']=[m['routes'][0].replace('ENR 3.2','ENR '+part).replace('Z901','Z90'+str(i+1))for i,part in enumerate(p['layout']['parts'])]
 return m,p

class CountryReuse(unittest.TestCase):
 def check_declaration(self,key):
  m,p=scene(key);self.assertEqual(schema.errors(p,json.loads((ROOT/'frame/aerodb/sources/schema.json').read_text())),[])
  r=R.read(m,p);self.assertEqual(len(r['segments']),4);self.assertEqual({s['dir']for s in r['segments']},{'FB'});self.assertEqual(r['points'][0]['lat'],12. if key=='singapore'else 22.)
  g=convert_package(R,p,Rule(p),bound(m),'2032-01-23')[0];self.assertEqual(g['readerStamp']['cycle'],'2032-01-22');self.assertEqual(g['readerStamp']['name'],'annex_package')
 def test_singapore_own_declaration_positions_and_conversion(self):self.check_declaration('singapore')
 def test_hongkong_own_declaration_positions_and_conversion(self):self.check_declaration('hongkong')
 def check_counter(self,key):
  for old,new in [('120100N'if key=='singapore'else'220100N','996100N'),('1.0 NM'if key=='singapore'else'1.0','99.0')]:
   m,p=scene(key);m['routes'][0]=m['routes'][0].replace(old,new,1);r=R.read(m,p);self.assertLess(len(r['segments']),4);self.assertGreater(r['stats']['unjoined'],0)
  m,p=scene(key);m['datum']=m['datum'].replace('Datum: WGS84','Datum: ED50')
  with self.assertRaises(Refusal):R.read(m,p)
 def test_singapore_own_damaged_source_is_not_bridged(self):self.check_counter('singapore')
 def test_hongkong_own_damaged_source_is_not_bridged(self):self.check_counter('hongkong')
 def check_senses(self,key):
  m,p=scene(key)
  for even,odd,want in [('Even(1)','','F'),('','Odd(1)','B')]:
   q=copy.deepcopy(m);q['routes']=[s.replace('Even(1)',even).replace('Odd(1)',odd)for s in q['routes']];self.assertEqual({s['dir']for s in R.read(q,p)['segments']},{want})
 def test_singapore_own_both_flow_directions(self):self.check_senses('singapore')
 def test_hongkong_own_both_flow_directions(self):self.check_senses('hongkong')
if __name__=='__main__':unittest.main()
