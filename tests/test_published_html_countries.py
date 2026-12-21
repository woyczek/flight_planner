"""Each candidate declaration owns its invented positive and damaged-source cases."""
import copy,json,pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from aip import schema
from aip.common import Refusal
from aip.readers import annex_package as R
from test_published_html_columns import source
ROOT=pathlib.Path(__file__).resolve().parents[1]

def declared(country):
 p=json.loads((ROOT/'docs/technique'/('EAIP_'+country+'_HTML_PROFILE_CANDIDATE.json')).read_text())
 m,_=source('bilingual' if country=='FRANCE' else 'bands')
 for key,value in m.items():
  def rename(s):
   s=s.replace('Arcadia',p['country']).replace('Fixture AIS',p['publisher'])
   if country!='FRANCE':s=s.replace('420000N','520000N').replace('420100N','520100N').replace('420200N','520200N')
   if country=='FRANCE':s=s.replace('content="AA"','content="FR"')
   return s
  m[key]=[rename(s) for s in value] if isinstance(value,list) else rename(value)
 if country=='UK':m['routes'].append(m['routes'][0].replace('ENR 3.2','ENR 3.3').replace('Z901','Z902'))
 return m,p

class CountryDeclarations(unittest.TestCase):
 def test_france_declaration_and_own_coding_both_directions(self):
  m,p=declared('FRANCE');self.assertEqual(schema.errors(p,json.loads((ROOT/'frame/aerodb/sources/schema.json').read_text())),[])
  r=R.read(m,p);self.assertEqual(len(r['segments']),2);self.assertTrue(all(s['dir']=='FB' and s['lower']==7000 and s['upper']==38000 for s in r['segments']))
  self.assertEqual(r['points'][1]['lat'],42.016667)
 def test_france_foreign_position_or_reference_cannot_be_filled(self):
  for role,a,b in [('datum','WGS-84','ED50'),('routes','42°01','99°01')]:
   m,p=declared('FRANCE')
   if role=='routes':m[role][0]=m[role][0].replace(a,b);self.assertEqual(R.read(m,p)['segments'],[])
   else:
    m[role]=m[role].replace(a,b)
    with self.assertRaises(Refusal):R.read(m,p)
 def test_uk_declaration_and_own_direction_bands(self):
  m,p=declared('UK');self.assertEqual(schema.errors(p,json.loads((ROOT/'frame/aerodb/sources/schema.json').read_text())),[])
  r=R.read(m,p);self.assertEqual(len(r['segments']),4);self.assertEqual(r['points'][1]['lat'],52.016667)
  self.assertEqual(r['segments'][0]['directionBands']['F']['upper'],32000)
 def test_uk_unknown_cells_remain_unknown_and_counted(self):
  m,p=declared('UK');m['routes'][0]=m['routes'][0].replace('1.0 NM','not read',1);r=R.read(m,p);self.assertEqual(len(r['segments']),3);self.assertGreater(r['stats']['unjoined'],0)
  m,p=declared('UK');m['datum']=m['datum'].replace('NATS','Other AIS')
  with self.assertRaises(Refusal):R.read(m,p)
 def test_shared_family_is_one_implementation_without_country_override(self):
  profiles=[declared(c)[1] for c in ('FRANCE','UK')]
  self.assertEqual({p['reader'] for p in profiles},{'annex_package'})
  self.assertTrue(all(p['layout']['routeLayout']=='published-columns' for p in profiles))
  m,p=declared('UK');p['id']='different_declaration';self.assertEqual(R.read(m,p),R.read(m,{**p,'id':'another'}))

if __name__=='__main__':unittest.main()
