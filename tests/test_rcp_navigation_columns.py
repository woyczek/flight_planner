"""Invented eight-column source structure; no original publisher excerpts."""
import builtins,copy,json,pathlib,sys,unittest
from unittest.mock import patch
sys.path[:0]=['tools','tests']
from test_published_html_columns import source,row
from test_choice_html_reuse import bound
from aip.readers import annex_package as R
from aip import published_columns as P
from aip.common import Refusal,convert_package
from aip.sets import Rule

HEADER=['Route Segment RCP/RSP specification','Track MAG ↓ ↑','Geodesic Dist (COP)','Upper and Lower limits MEA','Direction of cruising levels','Navigation accuracy requirement','Remarks Controlling unit, operating channel, and logon address Navigation, RCP/RSP specification(s) limitations {Airspace Classification}']
SURVEY='3.1 The World Geodetic Survey of 1984 (WGS-84) is the authorised geodetic reference datum in Arcadia. Geographical coordinates indicating latitude and longitude are expressed in terms of WGS-84. The application of WGS-84 is by survey or mathematical conversion of coordinates.'
def scene(blank=False):
 m,p=source('series');m['gen']=m['gen'].replace('<p>Fixture AIS</p>','<p>AIP Arcadia Fixture AIS</p>');p['layout'].update(coverStyle='bare-airac',datumStatement='survey-wgs84',pointReference='untyped-reference',pointSpans=[1,1,3,3,1],publishedColumns=[8],headerStyle='icao-nm');m['cover']='<html><body>Arcadia Effective date: 22 JAN 2032 Publication date: 01 JAN 2032 AIRAC 001/2032 - EFF 22 JAN 2032</body></html>';m['datum']=m['datum'].replace('Datum: WGS84',SURVEY)
 old=['{RNP}','MAG Track','Geodesic Distance','Upper limit Lower limit','FL series','Controlling unit'];m['routes'][0]=m['routes'][0].replace(row(old,3,[2,1,1,1,2,1],[2,2,2,2,1,2]),row(HEADER,3,[2,1,1,1,2,1,1],[2,2,2,2,1,2,3]))
 for i,name in enumerate(('ZAAAB','ZAAAC','ZAAAD')):
  coord='420'+str(i)+'00N 0030000E';m['routes'][0]=m['routes'][0].replace(row(['∆',name,coord,'',''],2,[1,1,2,3,1]),row(['',name,coord+' ZRV 302.08° 180 (53)','',''],2,[1,1,3,3,'']))
 oldleg=['RNAV 5','123° 303°','1.0 NM','FL 380 FL 070','Even(1)','Odd(1)','Fixture control'];newleg=['','123 303','1.0 NM','MAA 60000 GNSS MEA 6000'if blank else'FL 380 FL 070',''if blank else'Even(1)',''if blank else'Odd(1)',''if blank else'RNAV 5','Fixture control'];m['routes'][0]=m['routes'][0].replace(row(oldleg,3,[2]+[1]*6),row(newleg,3,[2]+[1]*7));return m,p

class RcpNavigation(unittest.TestCase):
 def test_eight_columns_keep_direction_navigation_and_own_positions_separate(self):
  m,p=scene();r=R.read(bound(m),p);self.assertEqual(len(r['segments']),2);s=r['segments'][0];self.assertEqual((s['a']['lat'],s['b']['lat'],s['a']['lon']),(42,42.016667,3));self.assertEqual((s['nm'],s['lower'],s['upper'],s['navSpec']),(1,7000,38000,'RNAV 5'));self.assertEqual(s['dir'],'FB');self.assertEqual(s['trueTracks'],[]);self.assertIn('point-reference-units',s['incomplete']);self.assertIn('horizontal-accuracy-unverified',s['incomplete'])
 def test_blank_direction_and_untyped_limits_stay_unknown(self):
  m,p=scene(True);s=R.read(bound(m),p)['segments'][0];self.assertNotIn('dir',s);self.assertIsNone(s['lower']);self.assertIsNone(s['upper']);self.assertIsNone(s['navSpec']);self.assertIn('vertical-limits',s['incomplete']);self.assertIn('direction',s['incomplete'])
 def test_eight_columns_require_closed_opt_in_and_matching_header(self):
  m,p=scene();q=copy.deepcopy(p);q['layout'].pop('pointReference')
  with self.assertRaises(Refusal):R.read(bound(m),q)
  for a,b in [('Geodesic Dist (COP)','Geodesic Dist KM'),('Navigation accuracy requirement','Other information')]:
   n=copy.deepcopy(m);n['routes'][0]=n['routes'][0].replace(a,b);self.assertFalse(R.read(bound(n),p)['segments'])
 def test_course_never_supplies_missing_permission(self):
  m,p=scene(True);m['routes'][0]=m['routes'][0].replace('123 303','000 180');self.assertNotIn('dir',R.read(bound(m),p)['segments'][0])
 def test_direction_header_can_reverse_without_moving_points(self):
  m,p=scene();a=R.read(bound(m),p)['segments'][0];m['routes'][0]=m['routes'][0].replace('>↓<','>TMP<').replace('>↑<','>↓<').replace('>TMP<','>↑<');b=R.read(bound(m),p)['segments'][0];self.assertEqual(a['a'],b['a']);self.assertEqual(a['levelDirections']['F'],b['levelDirections']['B'])
 def test_reference_is_not_a_position_or_typed_nm_height(self):
  m,p=scene();a=R.read(bound(m),p)['segments'][0];m['routes'][0]=m['routes'][0].replace('302.08° 180 (53)','359.9° 5 (900)');b=R.read(bound(m),p)['segments'][0];self.assertEqual((a['a']['lat'],a['a']['lon']),(b['a']['lat'],b['a']['lon']));self.assertIn('ZRV 359.9° 5 (900)',b['a']['remarks'])
 def test_bad_reference_position_distance_or_units_prevents_bridge(self):
  for a,b in [('302.08°','999.9°'),('420100N','990100N'),('1.0 NM','99.0 NM'),('1.0 NM','1.0 KM')]:
   m,p=scene();m['routes'][0]=m['routes'][0].replace(a,b);self.assertFalse(R.read(bound(m),p)['segments'])
 def test_empty_html_span_is_one_only_for_this_opt_in(self):
  m,p=scene();self.assertEqual(len(R.read(bound(m),p)['segments']),2);m['routes'][0]=m['routes'][0].replace('colspan=""','colspan="0"');self.assertFalse(R.read(bound(m),p)['segments'])
 def test_bare_airac_requires_unique_source_date_and_same_year(self):
  m,p=scene();self.assertEqual(R.identify(bound(m),p)['latest'],{'date':'2032-01-22','amdt':'1/2032'})
  for a,b in [('001/2032','001/2031'),('Publication date: 01 JAN 2032','Publication date: 23 JAN 2032'),('- EFF 22 JAN 2032','- EFF 23 JAN 2032'),('22 JAN 2032','99 JAN 2032'),('AIRAC 001/2032','AIRAC 000/2032'),('AIRAC 001/2032','AIRAC 001/2032 AIRAC 002/2032')]:
   n=copy.deepcopy(m);n['cover']=n['cover'].replace(a,b)
   with self.assertRaises(Refusal):R.identify(bound(n),p)
 def test_global_datum_scope_and_wgs84_are_not_inferred(self):
  for a,b in [('datum in Arcadia','datum in Borealia'),('WGS-84','ED50'),('The application of WGS-84 is by survey or mathematical conversion of coordinates.','')]:
   m,p=scene();m['datum']=m['datum'].replace(a,b)
   with self.assertRaises(Refusal):R.read(bound(m),p)
 def test_nav_spec_comes_from_its_column_not_rcp_rsp(self):
  m,p=scene(True);old=row(['','123 303','1.0 NM','MAA 60000 GNSS MEA 6000','','','','Fixture control'],3,[2]+[1]*7);new=row(['RNP 10','123 303','1.0 NM','MAA 60000 GNSS MEA 6000','','','','Fixture control'],3,[2]+[1]*7);m['routes'][0]=m['routes'][0].replace(old,new);self.assertIsNone(R.read(bound(m),p)['segments'][0]['navSpec'])
 def test_source_purity_replay_and_original_identity(self):
  m,p=scene();b=bound(m);a=R.read(b,p)
  with patch.object(builtins,'open',side_effect=AssertionError('IO')),patch.object(pathlib.Path,'read_bytes',side_effect=AssertionError('base')):self.assertEqual(a,R.read(b,p))
  self.assertEqual(a,R.read(b,p));p.update(id='fixture',zone='zz',file='fixture_{amendment}_{deposit}.geojson',contents=['points','airways'],members={k:k for k in m});out=convert_package(R,p,Rule(p),b,'2032-01-23');self.assertEqual(out[1:3],(3,2));self.assertIn(b.origins['routes'][0]['sha256'],json.dumps(out[0]));self.assertNotIn('"page": 1',json.dumps(out[0]))
 def test_restrictive_source_use_never_grants_operational_status(self):
  m,p=scene();p['layout']['sourceUse']='reference-only';m['notice']='<p>Arcadia</p><p>The HTML portion of the eAIP is provided solely as a convenience to users and does not relieve users of their responsibility to consult the official PDF of the Aeronautical Information Publication as published by the regulatory authority.</p>';self.assertEqual(R.identify(bound(m),p)['sourceUse'],'reference-only');self.assertIn('reference-only-source',R.read(bound(m),p)['segments'][0]['incomplete']);p.update(id='fixture',zone='zz',file='fixture_{amendment}_{deposit}.geojson',contents=['points','airways'],members={k:k for k in m});out=convert_package(R,p,Rule(p),bound(m),'2032-01-23');self.assertEqual(out[0]['sourceUse'],'reference-only');bad=copy.deepcopy(m);bad.pop('notice')
  with self.assertRaises(Refusal):R.read(bound(bad),p)
  p['layout']['sourceUse']='operational'
  with self.assertRaises(Refusal):R.read(bound(m),p)
 def test_full_member_count_exact_and_one_more(self):
  m,p=scene();page=m['routes'][0];m['routes']=[page.replace('Z901','Z'+str(i+1))for i in range(64)];self.assertEqual(len(R.read(bound(m),p)['segments']),128);m['routes'].append(page.replace('Z901','Z65'))
  with self.assertRaises(Refusal):R.read(bound(m),p)
 def test_exact_cell_text_bound_and_one_more(self):
  self.assertEqual(len(P.cells({'cells':[{'parts':['x'*8192]}]})[0]),8192)
  with self.assertRaises(Refusal):P.cells({'cells':[{'parts':['x'*8193]}]})
 def test_opaque_logo_limit_exact_and_one_more(self):
  from aip.notice_text import visible_notice,MAX_IMAGE
  logo='<img src="data:image/png;base64,'+('A'*MAX_IMAGE)+'" alt="Fixture logo" />';self.assertEqual(visible_notice(logo+'<p>Arcadia</p>').strip(),'Arcadia')
  with self.assertRaises(Refusal):visible_notice(logo.replace('A'*MAX_IMAGE,'A'*(MAX_IMAGE+1)))
  with self.assertRaises(Refusal):visible_notice('<a href="'+('x'*5000)+'">Arcadia</a>')
 def test_notice_bytes_bound_exact_and_one_more(self):
  from aip.notice_text import visible_notice,MAX_NOTICE
  notice='<p>Arcadia</p>';notice+=' '*(MAX_NOTICE-len(notice));self.assertEqual(visible_notice(notice).strip(),'Arcadia')
  with self.assertRaises(Refusal):visible_notice(notice+' ')
 def test_hidden_datum_cannot_qualify_the_coordinate_system(self):
  for attrs in ('style="display:none"','hidden="hidden"','class="AmdtDeletedAIRAC"'):
   m,p=scene();m['datum']=m['datum'].replace('<p>'+SURVEY,'<p '+attrs+'>'+SURVEY)
   with self.assertRaises(Refusal):R.read(bound(m),p)
 def test_hidden_notice_is_not_published_visible_evidence(self):
  from aip.notice_text import visible_notice
  for attrs in ('style="display:none"','hidden="hidden"','class="AmdtDeletedAIRAC"'):
   self.assertEqual(visible_notice('<p '+attrs+'>Arcadia policy</p>').strip(),'')
 def test_same_structure_reused_by_second_country(self):
  for country in ('Arcadia','Borealia'):
   m,p=scene();p['country']=country
   for role,v in m.items():m[role]=[s.replace('Arcadia',country)for s in v]if isinstance(v,list)else v.replace('Arcadia',country)
   self.assertEqual(len(R.read(bound(m),p)['segments']),2)
if __name__=='__main__':unittest.main()
