"""Invented country cases for declaration-only reuse; no original page values."""
import builtins,copy,io,json,os,pathlib,sys,tempfile,unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from aip import common,schema,sources
from aip.common import Refusal
from aip.readers import annex_package as R
from aip.readers.detached_package import BlockTables

DECLARATION=ROOT/'frame/aerodb/sources/kazaeronavigatsia.json'
DATUM='Published geographical coordinates indicating latitude and longitude are expressed in terms of the World Geodetic System — 1984 (WGS-84).'

def row(values,kind):
 return '<tr class="Table-row-type-'+str(kind)+'">'+''.join('<td>'+s+'</td>' for s in values)+'</tr>'

def source(flow='FB'):
 p=json.loads(DECLARATION.read_text(encoding='utf-8'))
 meta='<meta name="EM.effectiveDateStart" content="2032-01-22"/><meta name="EM.authorityCountry" content="ZZ"/>'
 m={'cover':'<p>Kazakhstan Kazaeronavigatsia Effective date: 22 JAN 2032 AIP AMDT 09/2032</p>',
    'gen':meta+'<h2>GEN 0.1</h2><p>Kazaeronavigatsia</p>',
    'datum':meta+'<h2>GEN 2.1</h2><p>'+DATUM+'</p>',
    'points':'<h2>ENR 4.4</h2><table class="ENR-table">','routes':[]}
 route='<h2>ENR '+p['layout']['parts'][0]+'</h2><table class="ENR-table">'+row(['Z901(RNAV 5)',''],1)
 for i,name in enumerate(('ZALFA','ZBRAV','ZCHAR')):
  coord='<div>45'+str(i).zfill(2)+'00N</div><div>0650000E</div>'
  m['points']+=row([name,coord,'Z901','Invented terminal'],3)
  route+=row(['▲',name,coord+'<div>ZZA 123.0° 4.0 NM</div>','',''],2)
  if i<2:route+=row(['','000 180','1.0 NM','FL380 FL180','Odd(1)' if 'F' in flow else '', 'Even(1)' if 'B' in flow else '', 'H24; invented condition (1)'],3)
 m['points']+='</table>';m['routes']=[route+'</table>'];return m,p

class CountryReuse(unittest.TestCase):
 def test_valid_existing_family_declaration_and_schema(self):
  m,p=source();sch=json.loads((ROOT/'frame/aerodb/sources/schema.json').read_text(encoding='utf-8'))
  self.assertEqual(schema.errors(p,sch),[]);self.assertEqual(p['reader'],'annex_package');self.assertEqual(p['intake'],['deposit-package']);self.assertNotIn('host',p)
 def test_positions_distances_limits_both_flow_senses(self):
  for flow in ('F','B','FB'):
   m,p=source(flow);r=R.read(m,p)
   self.assertEqual(set(r),{'points','segments','extra','stats'})
   self.assertEqual([(x['lat'],x['lon']) for x in r['points']],[(45.,65.),(45.016667,65.),(45.033333,65.)])
   self.assertEqual([(s['dir'],s['nm'],s['lower'],s['upper']) for s in r['segments']],[(flow,1.,18000,38000)]*2)
   self.assertTrue(all('track' in s['incomplete'] and 'availability' in s['incomplete'] for s in r['segments']))
   self.assertTrue(all('invented condition (1)' in s['remarks'] for s in r['segments']))
 def test_common_geojson_conversion_not_an_alternate_base(self):
  m,p=source();g,np,ns,info,dates=common.convert_package(R,p,sources.rule_of(p),m,'2032-01-23')
  self.assertEqual((np,ns),(3,2));self.assertEqual(info['latest']['date'],'2032-01-22')
  self.assertIn('levelDirections',json.dumps(g));self.assertEqual(R.identify(m,p)['pages'],2)
 def test_no_block_setting_does_not_guess_word_boundaries(self):
  m,p=source();p['layout']['blockSeparators']=False;r=R.read(m,p)
  self.assertFalse(r['segments']);self.assertGreater(r['stats']['unread'],0)
 def test_switch_is_closed_boolean(self):
  for v in ('true',1,[],None):
   m,p=source();p['layout']['blockSeparators']=v
   with self.assertRaises(Refusal):R.read(m,p)
 def test_source_reference_is_required_not_profile_datum_only(self):
  for key in ('datum','gen'):
   m,p=source();m.pop(key)
   with self.assertRaises(Refusal):R.read(m,p)
 def test_reference_identity_edition_and_foreign_datum_refuse(self):
  for old,new in [('content="ZZ"','content="ZY"'),('2032-01-22','2033-01-22'),('WGS-84','ED50')]:
   m,p=source();m['datum']=m['datum'].replace(old,new)
   with self.assertRaises(Refusal):R.read(m,p)
 def test_ellipsoid_mention_is_not_global_position_datum(self):
  m,p=source();m['datum']=m['datum'].replace(DATUM,'Ellipsoid is expressed in terms of the World Geodetic System — 1984 (WGS-84) ellipsoid.')
  with self.assertRaises(Refusal):R.read(m,p)
 def test_supported_typography_and_contradiction(self):
  for dash in ('-', '–', '—'):
   m,p=source();m['datum']=m['datum'].replace(' — ',dash);self.assertEqual(len(R.read(m,p)['segments']),2)
  m,p=source();m['datum']+='<p>Datum: ED50</p>'
  with self.assertRaises(Refusal):R.read(m,p)
 def test_distance_or_bad_position_never_bridges(self):
  m,p=source();m['routes'][0]=m['routes'][0].replace('1.0 NM','50.0 NM',1);self.assertEqual(len(R.read(m,p)['segments']),1)
  m,p=source();m['routes'][0]=m['routes'][0].replace('450100N','456100N');self.assertFalse(R.read(m,p)['segments'])
 def test_member_at_limit_and_one_beyond(self):
  m,p=source();m['routes'][0]+=' '*(R.MAX_MEMBER_CHARS-len(m['routes'][0]));self.assertEqual(len(R.read(m,p)['segments']),2)
  m['routes'][0]+=' '
  with self.assertRaises(Refusal):R.read(m,p)
 def test_reference_at_limit_and_one_beyond(self):
  m,p=source();m['datum']+=' '*(2000000-len(m['datum'].encode('utf-8')));self.assertEqual(len(R.read(m,p)['segments']),2)
  m['datum']+=' '
  with self.assertRaises(Refusal):R.read(m,p)
 def test_wrong_owner_and_section_refuse(self):
  m,p=source();p['country']='Invented Other Country'
  with self.assertRaises(Refusal):R.identify(m,p)
  m,p=source();m['routes'][0]=m['routes'][0].replace('ENR '+p['layout']['parts'][0],'ENR 3.3')
  with self.assertRaises(Refusal):R.identify(m,p)
 def test_duplicate_conflicting_identity_cannot_restore_position(self):
  m,p=source();m['points']=m['points'].replace('</table>',row(['ZBRAV','450200N 0650000E','Z901',''],3)+'</table>');r=R.read(m,p)
  self.assertGreater(r['stats']['conflicting_points'],0);self.assertNotIn('ZBRAV',[x['id'] for x in r['points']]);self.assertFalse(r['segments'])
 def test_deterministic_without_base_or_previous_product(self):
  m,p=source();saved=copy.deepcopy((m,p));expected=json.dumps(R.read(m,p),sort_keys=True,allow_nan=False)
  with tempfile.TemporaryDirectory() as name:
   before=os.getcwd()
   try:
    os.chdir(name)
    for with_products in (False,True):
     if with_products:
      for n in ('data/proc/index.json','data/sia/base/points.json','previous.geojson'):
       target=pathlib.Path(n);target.parent.mkdir(parents=True,exist_ok=True);target.write_text('{}')
     with patch.object(builtins,'open',side_effect=AssertionError('IO')),patch.object(io,'open',side_effect=AssertionError('IO')):
      self.assertEqual(json.dumps(R.read(m,p),sort_keys=True,allow_nan=False),expected)
   finally:os.chdir(before)
  self.assertEqual((m,p),saved)

if __name__=='__main__':unittest.main()
