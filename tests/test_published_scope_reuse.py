"""Invented source scopes and structural headings, never original examples/counts."""
import builtins,copy,io,json,os,pathlib,sys,tempfile,unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
from aip import schema,published_columns as P
from aip.common import Refusal,convert_package
from aip.sets import Rule
from aip.readers import annex_package as R
from test_published_html_columns import source
from test_choice_html_reuse import bound

COMPACT='7.4 All published geographical coordinates indicating latitude and longitude are expressed in terms of the World Geodetic System-1984(WGS-84) geodetic reference datum.'
AIRSPACE="8.5.2 Geographic co-ordinates for all airspaces and international airports' locations are based upon the World Geodetic System - 1984 (WGS 84) geodetic reference datum. Published co-ordinates meet the accuracy requirements specified in ICAO DOC 10066. Other geographic co-ordinates including those for domestic airports are based upon unverified survey data. Accuracy requirements are not necessarily satisfied."

def invented(short=False):
 m,p=source('series'if short else'conventional');p['layout'].update(coverStyle='effective-issue-table',headerStyle='icao-nm',verticalStyle='grouped-feet',datumStatement='airspace-wgs84'if short else'compact-wgs84')
 m['gen']=m['gen'].replace('<p>Fixture AIS</p>','<p>AIP Arcadia Fixture AIS</p>')
 m['datum']=m['datum'].replace('Datum: WGS84',AIRSPACE if short else COMPACT)
 route=m['routes'][0]
 if short:route=route.replace('{RNP}','{RNP Type}').replace('MAG Track','MAG Bearing').replace('Geodesic Distance','Dist NM').replace('Controlling unit','Controlling unit {Airspace class} Remarks')
 else:route=route.replace('{RNP}','').replace('Track MAG ↓ ↑','Track MAG').replace('>Dist<','>Dist (NM)<').replace('Lateral limits','Lateral limits (NM)').replace('Controlling unit','Controlling unit {Airspace class} Remarks')
 track='MAG Bearing'if short else'Track MAG';route=route.replace('rowspan="2">'+track,'rowspan="1">'+track).replace('1.0 NM','1.0').replace('FL 380 FL 070','FL 380 6 400 FT AMSL');m['routes']=[route]
 m['cover']='<html><body><h2>Arcadia Fixture AIS</h2><h3>Currently Effective Issue</h3>'+''.join('<p>'+v+'</p>'for v in ['eAIP Effective and Publication Dates','Effective date','Publication date','22 JAN 2032','03 JAN 2032','AIP AMDT 09/32'])+'<h3>Next Issues</h3><p>18 FEB 2032</p><p>AIRAC AIP AMDT 10/32</p></body></html>'
 return m,p

class SharedPublishedScopes(unittest.TestCase):
 def test_both_header_widths_and_directions_positions(self):
  for short in (False,True):
   m,p=invented(short);r=R.read(m,p);self.assertEqual(len(r['segments']),2);self.assertEqual(set(r),{'points','segments','extra','stats'});self.assertTrue(all(type(v)is int for v in r['stats'].values()))
   s=r['segments'][0];self.assertEqual((s['a']['lat'],s['b']['lat']),(42,42.016667));self.assertEqual(s['dir'],'FB');self.assertEqual((s['lower'],s['upper']),(6400,38000));self.assertEqual(s['htmlSource']['distanceUnit']['basis'],'same-table-header');self.assertEqual(R.identify(m,p)['latest'],{'date':'2032-01-22','amdt':'9/2032'})
 def test_header_direction_reversal_does_not_change_position_or_guess_parity(self):
  m,p=invented();a=R.read(m,p)['segments'][0];m['routes'][0]=m['routes'][0].replace('>↓<','>TMP<').replace('>↑<','>↓<').replace('>TMP<','>↑<');s=R.read(m,p)['segments'][0];self.assertEqual(s['a'],a['a']);self.assertEqual(s['levelDirections'],{'B':a['levelDirections']['F'],'F':a['levelDirections']['B']})
  m['routes'][0]=m['routes'][0].replace('>↓<','>?<');self.assertTrue(all('dir'not in x for x in R.read(m,p)['segments']))
 def test_scoped_current_issue_ignores_next_but_never_selects_from_clock(self):
  m,p=invented();m['cover']=m['cover'].replace('18 FEB 2032','99 XXX 9999');self.assertEqual(R.identify(m,p)['latest']['date'],'2032-01-22')
  for old,new in [('Currently Effective Issue','Current issue'),('Next Issues','Future'),('09/32','09/33'),('03 JAN 2032','23 JAN 2032'),('22 JAN 2032','32 JAN 2032'),('AIP AMDT 09/32','AIP AMDT 0/32')]:
   bad=copy.deepcopy(m);bad['cover']=bad['cover'].replace(old,new)
   with self.assertRaises(Refusal):R.identify(bad,p)
 def test_duplicate_or_extra_current_rows_refuse(self):
  for extra in ('<h3>Currently Effective Issue</h3>','<p>AIP AMDT 10/32</p>','<p>unread extra row</p>'):
   m,p=invented();m['cover']=m['cover'].replace('<h3>Next Issues</h3>',extra+'<h3>Next Issues</h3>')
   with self.assertRaises(Refusal):R.identify(m,p)
 def test_grouped_feet_exact_grammar_and_unknowns(self):
  for value in ('6 40 FT AMSL','6,400 FT AMSL','6400 M AMSL','5000','-6400 FT AMSL','6400 FT AGL'):
   m,p=invented();m['routes'][0]=m['routes'][0].replace('6 400 FT AMSL',value);self.assertTrue(all(s['lower']is None for s in R.read(m,p)['segments']))
  m,p=invented();p['layout'].pop('verticalStyle');self.assertTrue(all(s['lower']is None for s in R.read(m,p)['segments']))
 def test_unlimited_is_not_a_finite_or_non_json_ceiling(self):
  m,p=invented();m['routes'][0]=m['routes'][0].replace('FL 380','UNL');r=R.read(m,p);json.dumps(r,allow_nan=False);self.assertTrue(all(s['upper']is None and 'vertical-limits'in s['incomplete']for s in r['segments']))
 def test_compact_datum_is_opted_in_and_cannot_override_foreign(self):
  m,p=invented();p['layout']['datumStatement']='paragraph'
  with self.assertRaises(Refusal):R.identify(m,p)
  for role in ('datum','points','routes'):
   m,p=invented();m[role]=[m[role][0].replace('</body>','<p>Datum: ED50</p></body>')]if role=='routes'else m[role].replace('</body>','<p>Datum: ED50</p></body>')
   with self.assertRaises(Refusal):R.identify(m,p)
 def test_airspace_datum_qualification_is_retained_and_not_extended(self):
  m,p=invented(True);self.assertTrue(all('horizontal-accuracy-unverified'in s['incomplete']for s in R.read(m,p)['segments']))
  m['datum']=m['datum'].replace('all airspaces','some airspaces')
  with self.assertRaises(Refusal):R.identify(m,p)
 def test_missing_unit_wrong_spans_and_bad_adjacency_never_bridge(self):
  for old,new in [('Dist (NM)','Dist'),('420100N','426100N'),('1.0','99.0')]:
   m,p=invented();m['routes'][0]=m['routes'][0].replace(old,new,1);self.assertLess(len(R.read(m,p)['segments']),2)
 def test_both_country_declarations_own_invented_coordinates_and_hashes(self):
  for name,short,lat,lon in [('KOREA',False,'38','128'),('UAE',True,'25','050')]:
   m,p=invented(short);q=json.loads((ROOT/'docs/technique'/('EAIP_'+name+'_PROFILE_CANDIDATE.json')).read_text(encoding='utf-8'));self.assertEqual(schema.errors(q,json.loads((ROOT/'frame/aerodb/sources/schema.json').read_text(encoding='utf-8'))),[])
   # Publisher statement is a declaration value; this fixture supplies an invented statement.
   if short:q['layout']['authorityStatement']='The AIP '+q['country']+' is published by '+q['publisher']+'.'
   for role,val in m.items():
    def change(s):
     s=s.replace('Arcadia',q['country']).replace('Fixture AIS',q['publisher']).replace('420000N',lat+'0000N').replace('420100N',lat+'0100N').replace('420200N',lat+'0200N').replace('0030000E',lon+'0000E')
     if short:s=s.replace('content="'+q['country']+'"','content=""').replace('content="32"','content="2032"').replace('<p>AIP '+q['country']+' '+q['publisher']+'</p>','<p>'+q['layout']['authorityStatement']+'</p>')
     return s
    m[role]=[change(s)for s in val]if isinstance(val,list)else change(val)
   m['routes']=[s.replace('ENR 3.2','ENR '+q['layout']['parts'][0])for s in m['routes']]
   if short:m['cover']='AIP for '+q['country']+' Publication date: 03 JAN 2032 Amendment : AIRAC Amendment 09/2032'
   g=convert_package(R,q,Rule(q),bound(m),'2032-01-23')[0];self.assertEqual(g['readerStamp']['cycle'],'2032-01-22');self.assertEqual(sum(f['properties'].get('sog')=='airway'for f in g['features']),2)
 def test_exact_input_member_bound_then_one_beyond(self):
  m,p=invented();m['cover']+=' '*(P.MAX_MEMBER-len(m['cover'].encode()));R.identify(m,p);m['cover']+=' '
  with self.assertRaises(Refusal):R.identify(m,p)
 def test_authority_fragments_are_bounded_literals_not_patterns(self):
  from aip.paired_cover import authority_statement
  exact=['a'*80,'b'*79,'c'*79];self.assertEqual(len(authority_statement({'authorityStatement':exact})),240)
  for bad in ([exact[0]+'a',*exact[1:]],['a']*4,[' a'],[],[None]):self.assertIsNone(authority_statement({'authorityStatement':bad}))
  self.assertIsNone(authority_statement({'authorityStatement':'x'*241}))
 def test_repeat_without_io_or_old_products(self):
  m,p=invented();a=json.dumps(R.read(m,p),sort_keys=True,allow_nan=False)
  with patch.object(builtins,'open',side_effect=AssertionError('IO')),patch.object(io,'open',side_effect=AssertionError('IO')):self.assertEqual(a,json.dumps(R.read(m,p),sort_keys=True,allow_nan=False));self.assertEqual(a,json.dumps(R.read(m,p),sort_keys=True,allow_nan=False))
if __name__=='__main__':unittest.main()
