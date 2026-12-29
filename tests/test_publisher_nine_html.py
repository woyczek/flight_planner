"""Invented nine-column sources: explicit publisher ownership, never a country parser."""
import copy,json,pathlib,sys,unittest,io,builtins,tempfile,os
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
from aip import schema
from aip.common import Refusal,convert_package
from aip.sets import Rule
from aip.readers import annex_package as R
from test_published_html_columns import source,row
from test_choice_html_reuse import bound


def invented(country=False):
 m,p=source('conventional');p['layout'].update(datumOwner='publisher',authorityStatement='The Arcadia AIP is published by Fixture AIS.',publishedColumns=[9],pointSpans=[1,1,3,4,1],coverStyle='publication-effective',headerStyle='icao-nm',pointLayout='by-header',datumStatement='coordinate-datum')
 route=m['routes'][0];route=route.replace('{RNP}','{RNAV/RNP Type}').replace('Track MAG ↓ ↑','Track MAG').replace('>Dist<','>Dist (NM)<').replace('Minimum flight altitude</td><td colspan="1" rowspan="2">','').replace('Lateral limits','Lateral limits (NM)').replace('FL series','Direction of cruising levels').replace('Controlling unit','Controlling unit {Airspace class} Remarks')
 route=route.replace('<td colspan="1">6000 FT</td>','').replace('colspan="5"','colspan="4"').replace('1.0 NM','1.0').replace('>↓<','>↓ ↑</td><td>↓<',1)
 route=route.replace('>Track MAG</td>','>Track MAG</td>',1).replace('<td colspan="1" rowspan="2">Track MAG','<td colspan="1" rowspan="1">Track MAG')
 m['routes']=[route];m['cover']='AIP for Arcadia Publication date: 01 JAN 2032 Amendment : AIRAC Amendment 09/2032'
 m['gen']=m['gen'].replace('<p>Fixture AIS</p>','<p>'+p['layout']['authorityStatement']+'</p>')
 m['datum']=m['datum'].replace('Datum: WGS84','3.1.1 The geographical co-ordinates indicating Latitude and Longitude are expressed in terms of the World Geodetic System–1984 (WGS-84) geodetic reference datum.')
 for k,v in m.items():
  def change(s):return s.replace('content="Arcadia"','content=""').replace('content="32"','content="2032"')
  m[k]=[change(s)for s in v]if isinstance(v,list)else change(v)
 if country:
  candidate=json.loads((ROOT/'docs/technique/EAIP_QATAR_PROFILE_CANDIDATE.json').read_text(encoding='utf-8'))
  def change(s):return s.replace('Arcadia','Qatar').replace('Fixture AIS',candidate['publisher']).replace('Civil Aviation Authority of the State of Qatar',candidate['publisher']).replace('420000N','250000N').replace('420100N','250100N').replace('420200N','250200N').replace('0030000E','0500000E')
  for k,v in m.items():m[k]=[change(s)for s in v]if isinstance(v,list)else change(v)
  m['gen']=m['gen'].replace('The Qatar AIP is published by '+candidate['publisher']+'.',candidate['layout']['authorityStatement']);p=candidate
 return m,p

class NineHTML(unittest.TestCase):
 def test_exact_envelope_positions_and_source_column_ownership(self):
  m,p=invented();r=R.read(m,p);self.assertEqual(set(r),{'points','segments','extra','stats'});self.assertEqual(len(r['segments']),2);s=r['segments'][0];self.assertEqual(s['lower'],7000);self.assertEqual(s['upper'],38000);self.assertEqual(s['dir'],'FB');self.assertEqual(s['directionEvidence']['physicalColumns'],[6,7]);self.assertEqual(s['a']['lat'],42.);self.assertEqual(s['b']['lat'],42.016667)
 def test_both_published_orientations(self):
  m,p=invented();m['routes'][0]=m['routes'][0].replace('>↓<','>X<').replace('>↑<','>↓<').replace('>X<','>↑<');s=R.read(m,p)['segments'][0];self.assertEqual(s['levelDirections'],{'B':['even'],'F':['odd']})
 def test_country_own_declaration_positions_conversion_and_schema(self):
  m,p=invented(True);self.assertEqual(schema.errors(p,json.loads((ROOT/'frame/aerodb/sources/schema.json').read_text(encoding='utf-8'))),[]);g=convert_package(R,p,Rule(p),bound(m),'2032-01-23')[0];self.assertEqual(len(g['routes']),1);self.assertEqual(R.read(m,p)['points'][0]['lat'],25.);self.assertEqual(g['readerStamp']['cycle'],'2032-01-22')
 def test_missing_unit_shifted_header_and_malformed_position_never_bridge(self):
  for old,new in [('Dist (NM)','Dist (KM)'),('250100N','256100N'),('1.0','70.0'),('Lateral limits (NM)','Other facts')]:
   m,p=invented(True);m['routes'][0]=m['routes'][0].replace(old,new,1);self.assertLess(len(R.read(m,p)['segments']),2)
 def test_unknown_row_is_counted_and_is_not_a_shortcut(self):
  m,p=invented();m['routes'][0]=m['routes'][0].replace('Fixture control','Fixture control</td></tr><tr><td>UNKNOWN FACT',1);r=R.read(m,p);self.assertLess(len(r['segments']),2);self.assertGreater(r['stats']['unjoined'],0)
 def test_publisher_statement_must_be_whole_and_coverage_blank(self):
  for role,old,new in [('gen','The Arcadia AIP','The Otherland AIP'),('gen','by Fixture AIS.','by Fixture AIS extra.'),('datum','content="Fixture AIS"','content="Other AIS"'),('routes','content=""','content="Otherland"')]:
   m,p=invented();m[role]=[s.replace(old,new)for s in m[role]]if isinstance(m[role],list)else m[role].replace(old,new)
   with self.assertRaises(Refusal):R.read(m,p)
 def test_publication_is_not_effectivity_and_short_or_conflicting_year_refuses(self):
  m,p=invented();self.assertEqual(R.identify(m,p)['latest'],{'date':'2032-01-22','amdt':'9/2032'})
  for old,new in [('01 JAN','30 JAN'),('09/2032','09/2031'),('09/2032','00/2032')]:
   q=copy.deepcopy(m);q['cover']=q['cover'].replace(old,new)
   with self.assertRaises(Refusal):R.read(q,p)
 def test_datum_is_a_whole_source_assertion_not_an_ellipsoid(self):
  for old,new in [('geodetic reference datum','ellipsoid'),('World Geodetic System','Other System')]:
   m,p=invented();m['datum']=m['datum'].replace(old,new)
   with self.assertRaises(Refusal):R.read(m,p)
 def test_duplicate_empty_coverage_is_bounded_and_conflict_refused(self):
  m,p=invented();extra='<meta name="DC.coverage" content="">';m['gen']=m['gen'].replace('</head>',extra*7+'</head>');self.assertEqual(len(R.read(m,p)['segments']),2);m['gen']=m['gen'].replace('</head>',extra+'</head>')
  with self.assertRaises(Refusal):R.read(m,p)
 def test_unknown_settings_and_statement_length_refuse(self):
  for key,val in [('publishedColumns',[8]),('authorityStatement','x'*241),('datumOwner','unknown')]:
   m,p=invented();p['layout'][key]=val
   with self.assertRaises(Refusal):R.read(m,p)
 def test_exact_authority_statement_bound_and_next_refused(self):
  m,p=invented();old=p['layout']['authorityStatement'];new=old+'x'*(240-len(old));p['layout']['authorityStatement']=new;m['gen']=m['gen'].replace(old,new);self.assertEqual(len(R.read(m,p)['segments']),2);p['layout']['authorityStatement']+='x';m['gen']=m['gen'].replace(new,new+'x')
  with self.assertRaises(Refusal):R.read(m,p)
 def test_missing_publisher_parameters_are_closed_refusals(self):
  for key in ('country','publisher'):
   m,p=invented();p[key]=None
   with self.assertRaises(Refusal):R.read(m,p)
 def test_previous_products_base_and_repeat_do_not_change_output(self):
  m,p=invented();expected=R.read(m,p);saved=copy.deepcopy(m)
  with tempfile.TemporaryDirectory()as d:
   old=os.getcwd()
   try:
    os.chdir(d);q=pathlib.Path('data/proc/old.json');q.parent.mkdir(parents=True);q.write_text('poison')
    with patch.object(builtins,'open',side_effect=AssertionError('IO')),patch.object(io,'open',side_effect=AssertionError('IO')):self.assertEqual(R.read(m,p),expected);self.assertEqual(R.read(m,p),expected)
   finally:os.chdir(old)
  self.assertEqual(m,saved)

if __name__=='__main__':unittest.main()
