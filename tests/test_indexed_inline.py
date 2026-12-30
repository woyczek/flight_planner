"""Invented indexed IndSub originals; no publisher data or installed base."""
import builtins,copy,hashlib,json,pathlib,sys,unittest
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools')]
from aip import indexed_inline as S
from aip.package import MemberTexts
from aip.common import Refusal,convert_package
from aip.readers import indsub_package as R
from aip.sets import Rule

def tagged(d):
 m=MemberTexts();m.update(d)
 def origin(s):return {'sha256':hashlib.sha256(s.encode()).hexdigest(),'bytes':len(s.encode())}
 for k,v in m.items():m.origins[k]=[origin(s)for s in v]if isinstance(v,list)else origin(v)
 return m

def scene(variant=0,reverse=False,country='Arcadia'):
 header=list(S.HEADERS)[variant];width,dist,band,nav,bare=S.HEADERS[header]
 def cell(t,span=1,down=1):return '<td colspan="'+str(span)+'" rowspan="'+str(down)+'">'+t+'</td>'
 names={S.C1:'Route designator (RCP) (RSP) Name of significant points Coordinates',S.C2:'Route designator Name of significant points Coordinates'}
 headerrow='<tr>'+''.join(cell(names.get(t,t),2 if i==4 else 1,1 if bare or i==4 else 2)for i,t in enumerate(header))+'</tr>'
 if not bare:headerrow+='<tr><td>ODD</td><td>EVEN</td></tr>'
 headerrow+='<tr>'+''.join(cell(str(i+1),2 if i==4 else 1)for i in range(width-1))+'</tr>'
 def point(name,lat):return '<tr id="'+name+'">'+cell(name+' '+lat+' 0040000E')+cell('')*(width-1)+'</tr>'
 vals=['']*width;vals[dist]='1.0'if bare else'000° 180° 1.0 NM';vals[band]='FL600 FL195';vals[4]='↑'if reverse else'↓';vals[5]='↓'if reverse else'↑'
 if nav is not None:vals[nav]='RNAV 5'
 leg='<tr id="XONE_1">'+''.join(cell(t)for t in vals)+'</tr>'
 part='3.1'if variant<2 else'3.2';text='<h2>ENR '+part+' ROUTES</h2><table class="ENR_'+part.replace('.','_')+'_table ENR_'+part.replace('.','_')+'_Z901_IndSubTable">'+headerrow+'<tr>'+cell('Z901',width)+'</tr>'+point('XONE','420000N')+leg+point('XTWO','420100N')+'</table>'
 statement='The AIP '+country+' is published by Fixture AIS.'
 d={'cover':'<p>AIP '+country+' Effective date: 22 JAN 2032 Publication date: 01 JAN 2032 AIRAC AIP AMDT 01/32</p>','gen':'<h2>GEN 0.1</h2><p>'+statement+'</p>','datum':'<h2>GEN 2.1</h2><p>All published geographical coordinates indicating latitude and longitude are expressed in terms of the World Geodetic System - 1984 (WGS-84) geodetic reference datum.</p>','points':'<h2>ENR 4.4 FIXES</h2><table class="ENR_4_4_table"><tr><td>Name-code designator</td><td>Coordinates</td><td>ATS route or other route</td></tr><tr><td>XONE</td><td>420000N 0040000E</td><td>Z901</td></tr><tr><td>XTWO</td><td>420100N 0040000E</td><td>Z901</td></tr></table>','routes':[text]}
 members={k:'eAIP/'+k+'.html'for k in d if k!='routes'};members['routes']=['eAIP/route.html'];members['menu']='eAIP/menu.html';d['menu']=''.join('<a href="'+s.rsplit('/',1)[-1]+'">source</a>'for k,v in members.items()if k not in ('cover','menu')for s in (v if isinstance(v,list)else[v]))
 p={'id':'fixture','zone':'zz','country':country,'publisher':'Fixture AIS','contents':['points','airways'],'reader':'indsub_package','file':'fixture_{amendment}_{deposit}.geojson','members':members,'layout':{'routeLayout':'indexed-inline','coverStyle':'visible-airac','parts':[part],'bounds':[40,50,0,10],'datum':'WGS84','datumRef':'GEN 2.1','authorityStatement':statement}}
 return tagged(d),p

def change(m,role,a,b):
 d=dict(m);v=d[role];d[role]=[s.replace(a,b)for s in v]if isinstance(v,list)else v.replace(a,b);return tagged(d)

class Indexed(unittest.TestCase):
 def test_four_closed_headers_positions_units_and_both_directions(self):
  for v in range(4):
   for rev in (False,True):
    m,p=scene(v,rev);r=R.read(m,p);self.assertEqual(len(r['segments']),1);s=r['segments'][0]
    self.assertEqual((s['a']['lat'],s['b']['lat'],s['lower'],s['upper']),(42,42.016667,19500,60000))
    self.assertEqual(s['levelDirections'],{'B':['odd'if rev else'even'],'F':['even'if rev else'odd']});self.assertIsNone(s['page']);self.assertIn('member-edition-unverified',s['incomplete'])
 def test_second_country_is_only_a_parameter(self):
  for country in ('Arcadia','Borealia'):
   m,p=scene(country=country);self.assertEqual(len(R.read(m,p)['segments']),1)
 def test_dates_are_printed_not_filename_or_clock(self):
  m,p=scene();self.assertEqual(R.identify(m,p)['latest'],{'date':'2032-01-22','amdt':'1/2032'})
  for a,b in [('22 JAN','99 JAN'),('01/32','01/31'),('01 JAN 2032','23 JAN 2032')]:
   with self.assertRaises(Refusal):R.identify(change(m,'cover',a,b),p)
 def test_authority_datum_section_and_menu_required(self):
  m,p=scene()
  for role,a,b in [('gen','Fixture AIS','Other AIS'),('datum','WGS-84','ED50'),('routes','ENR_3_1_Z901','ENR_3_2_Z901'),('menu','route.html','other.html'),('points','ENR 4.4','ENR 4.3')]:
   with self.assertRaises(Refusal):R.identify(change(m,role,a,b),p)
 def test_menu_collapsed_navigation_is_not_a_deleted_link(self):
  m,p=scene();d=dict(m);d['menu']='<div style="display:none">'+m['menu']+'</div></a>';self.assertEqual(len(R.read(tagged(d),p)['segments']),1)
  for mark in ('deleted','AmdtDeleted'):
   d['menu']='<div class="'+mark+'">'+m['menu']+'</div>'
   with self.assertRaises(Refusal):R.identify(tagged(d),p)
 def test_lost_position_distance_or_units_never_bridges(self):
  m,p=scene()
  for a,b in [('420100N','990100N'),('1.0 NM','90.0 NM'),('1.0 NM','unread'),('DIST(NM)','DIST(KM)'),('ODD','ODDISH')]:
   self.assertFalse(R.read(change(m,'routes',a,b),p)['segments'])
 def test_unknown_direction_and_limits_are_not_invented(self):
  m,p=scene()
  s=R.read(change(change(m,'routes','↓','MAYBE'),'routes','FL600 FL195','UNL 5000 FT AMSL 4000 FT'),p)['segments'][0]
  self.assertNotIn('dir',s);self.assertIsNone(s['lower']);self.assertIsNone(s['upper']);self.assertIn('direction',s['incomplete'])
 def test_symbol_coordinates_and_punctuated_bad_points_accounted(self):
  m,p=scene();d=change(m,'points','420000N 0040000E',"42°00'00''N 004°00'00''E");self.assertEqual(len(R.read(d,p)['points']),2)
  d=change(m,'points','<td>XONE</td>','<td>XONE,</td>');self.assertGreater(R.read(d,p)['stats']['unread'],0)
 def test_deleted_coordinate_breaks_but_remark_does_not_destroy_position(self):
  m,p=scene();a='<td colspan="1" rowspan="1">XTWO 420100N 0040000E</td>'
  r=R.read(change(m,'routes',a,a.replace('XTWO','<span class="AmdtDeleted">XTWO</span>')),p);self.assertFalse(r['segments']);self.assertGreater(r['stats']['unread'],0)
  d=change(m,'points','<td>Z901</td>','<td><span class="AmdtDeleted">OLD</span>Z901</td>');self.assertEqual(len(R.read(d,p)['points']),2)
 def test_deleted_distance_is_gap_not_fabricated_measurement(self):
  m,p=scene();r=R.read(change(m,'routes','000° 180° 1.0 NM','<span class="AmdtDeleted">000° 180° 1.0 NM</span>'),p);self.assertFalse(r['segments']);self.assertEqual(r['stats']['published_gaps'],1)
 def test_duplicate_route_original_refuses(self):
  m,p=scene();d=dict(m);d['routes']=m['routes']*2;q=copy.deepcopy(p);q['members']['routes']*=2
  with self.assertRaises(Refusal):R.read(tagged(d),q)
 def test_relative_member_names_only(self):
  m,p=scene()
  for name in ('../route.html','eAIP/../route.html','/eAIP/route.html','eAIP/route.html'+chr(0)):
   q=copy.deepcopy(p);q['members']['routes']=[name]
   with self.assertRaises(Refusal):R.identify(m,q)
 def test_exact_member_bytes_and_one_over(self):
  m,p=scene();d=dict(m);d['cover']='x'*S.MAX_MEMBER;self.assertTrue(S.members_of(d));d['cover']+='x'
  with self.assertRaises(Refusal):S.members_of(d)
 def test_exact_192_route_members_and_one_over_role(self):
  m,p=scene();d=dict(m)
  for role in S.ROLES:d[role]=['x']*64
  self.assertEqual(len(S.members_of(d)),192);d['routes'].append('x')
  with self.assertRaises(Refusal):S.members_of(d)
 def test_aggregate_bytes_exact_and_one_over(self):
  m,p=scene();d={k:'x'for k in ('cover','gen','datum','points','menu')};d['routes']=['x'*S.MAX_MEMBER]*7+['x'*(S.MAX_MEMBER-5)];self.assertEqual(len(S.members_of(d)),8);d['menu']+='x'
  with self.assertRaises(Refusal):S.members_of(d)
 def test_link_count_and_depth_exact_and_one_over(self):
  self.assertEqual(S.Links('<a href="r">x</a>'*10000).count,10000)
  with self.assertRaises(Refusal):S.Links('<a href="r">x</a>'*10001)
  S.Links('<div>'*64+'</div>'*64)
  with self.assertRaises(Refusal):S.Links('<div>'*65+'</div>'*65)
 def test_retained_output_bound_and_cell_bound(self):
  m,p=scene();r=R.read(m,p);size=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(S,'MAX_OUTPUT',size-1):
   with self.assertRaises(Refusal):R.read(m,p)
  S.Capture('<table><tr><td>'+'x'*8192+'</td></tr></table>')
  with self.assertRaises(Refusal):S.Capture('<table><tr><td>'+'x'*8193+'</td></tr></table>')
 def test_source_pure_repeated_base_and_prior_output_independent(self):
  m,p=scene();a=R.read(m,p)
  with patch.object(builtins,'open',side_effect=AssertionError('reader IO forbidden')),patch.object(pathlib.Path,'read_bytes',side_effect=AssertionError('product IO forbidden')):
   b=R.read(m,p)
  self.assertEqual(a,b);self.assertEqual(json.dumps(a,sort_keys=True),json.dumps(R.read(m,p),sort_keys=True))
 def test_common_conversion_raw_identity_no_fake_pdf_page(self):
  m,p=scene();out=convert_package(R,p,Rule(p),m,'2032-01-23');data=out[0];self.assertEqual(out[1:3],(2,1))
  edges=[f for f in data['features']if f['geometry']['type']=='LineString'];self.assertEqual(len(edges),1);self.assertIn(m.origins['routes'][0]['sha256'],json.dumps(edges));self.assertNotIn('"page": 1',json.dumps(edges))
 def test_second_and_third_route_roles_preserve_original_identity(self):
  m,p=scene();d=dict(m);q=copy.deepcopy(p)
  for i,role in enumerate(('routes2','routes3'),2):
   d[role]=[m['routes'][0].replace('Z901','Z90'+str(i))];q['members'][role]=['eAIP/route'+str(i)+'.html'];d['menu']+='<a href="route'+str(i)+'.html">source</a>'
  r=R.read(tagged(d),q);self.assertEqual(len(r['segments']),3);self.assertEqual({s['htmlSource']['memberRole']for s in r['segments']},set(S.ROLES))
 def test_single_track_not_given_a_reciprocal_or_traffic_permission(self):
  m,p=scene();s=R.read(change(m,'routes','000° 180° 1.0 NM','000° 1.0 NM'),p)['segments'][0];self.assertEqual(s['magneticTrackObservations'],[0]);self.assertEqual(s['dir'],'FB');self.assertIsNone(s['trk'])
 def test_minimum_flight_altitude_is_separate_from_limits(self):
  m,p=scene();s=R.read(change(m,'routes','FL600 FL195','FL600 FL195 FL210'),p)['segments'][0];self.assertEqual((s['lower'],s['upper'],s['minimumFlightAltitudeText']),(19500,60000,'FL210'))
 def test_ndb_position_and_unknown_beacon_are_distinct(self):
  self.assertEqual(S.point("▲ INVENTED NDB 'NK' 420000N 0040000E",[40,50,0,10])['id'],'NK');self.assertIsNone(S.point("▲ INVENTED UNKNOWN 'NK' 420000N 0040000E",[40,50,0,10]))
 def test_full_192_route_sources_are_read_at_exact_bound(self):
  m,p=scene();d=dict(m);q=copy.deepcopy(p);d['menu']=''
  for k in ('gen','datum','points'):d['menu']+='<a href="'+k+'.html">source</a>'
  for ri,role in enumerate(S.ROLES):
   d[role]=[];q['members'][role]=[]
   for i in range(64):
    n=ri*64+i+1;name='eAIP/r'+str(n)+'.html';d[role].append(m['routes'][0].replace('Z901','Z'+str(n)));q['members'][role].append(name);d['menu']+='<a href="r'+str(n)+'.html">source</a>'
  self.assertEqual(len(R.read(tagged(d),q)['segments']),192)
 def test_exact_point_budget_and_one_more(self):
  m,p=scene();d=dict(m);head='<h2>ENR 4.4 FIXES</h2><table class="ENR_4_4_table"><tr><td>Name-code designator</td><td>Coordinates</td><td>ATS route or other route</td></tr>'
  rows=['<tr><td>P'+str(i).zfill(4)+'</td><td>420000N 0040000E</td><td></td></tr>'for i in range(19998)]
  d['points']=head+''.join(rows)+'</table>';self.assertEqual(len(R.read(tagged(d),p)['points']),20000)
  d['points']=head+''.join(rows)+rows[0].replace('P0000','EXTRA')+'</table>'
  with self.assertRaises(Refusal):R.read(tagged(d),p)
 def test_blank_source_row_breaks_an_existing_leg(self):
  m,p=scene();d=change(m,'routes','<tr id="XTWO">','<tr>'+('<td></td>'*7)+'</tr><tr id="XTWO">');r=R.read(d,p);self.assertFalse(r['segments']);self.assertEqual(r['stats']['published_gaps'],1)
 def test_amended_direction_is_not_a_blank_permission(self):
  m,p=scene();s=R.read(change(m,'routes','↓','<del>↓</del>'),p)['segments'][0];self.assertNotIn('dir',s);self.assertIn('direction',s['incomplete'])
 def test_registered_issue_requires_consistent_visible_register(self):
  m,p=scene();d=dict(m);d['cover']=m['cover'].replace('AIRAC AIP AMDT 01/32','');d['register']='<h2>GEN 0.2</h2><table class="GEN_0_2_table"><tr><td>AIRAC AIP AMENDMENT</td></tr><tr><td>NR/Year</td><td>Publication date</td><td>Effective Date</td><td>Inserted by</td></tr><tr><td>AIRAC AIP AMDT 01/32</td><td>01 JAN 2032</td><td>22 JAN 2032</td><td>Fixture</td></tr></table>';d['menu']+='<a href="register.html">source</a>';q=copy.deepcopy(p);q['members']['register']='eAIP/register.html';q['layout']['coverStyle']='registered-airac';self.assertEqual(R.identify(tagged(d),q)['latest']['amdt'],'1/2032')
  for a,b in [('22 JAN 2032','23 JAN 2032'),('01/32','01/31'),('01 JAN 2032','<del>01 JAN 2032</del>')]:
   with self.assertRaises(Refusal):R.identify(change(tagged(d),'register',a,b),q)
 def test_each_country_declaration_has_own_invented_family_case(self):
  root=pathlib.Path(__file__).resolve().parents[1]
  for state,v,country in [('SAUDI',0,'Arcadia'),('TAIPEI',2,'Borealia')]:
   candidate=json.loads((root/'docs/technique'/('EAIP_'+state+'_PROFILE_CANDIDATE.json')).read_text(encoding='utf-8'));Rule(candidate)
   m,p=scene(v,country=country);self.assertEqual(candidate['reader'],R.FAMILY);self.assertEqual(candidate['layout']['routeLayout'],p['layout']['routeLayout']);self.assertEqual(len(R.read(m,p)['segments']),1)
 def test_surface_or_unspecified_feet_are_not_absolute_numeric_limits(self):
  m,p=scene()
  for value in ('FL600 SFC','FL600 GND','FL600 5000 FT'):
   s=R.read(change(m,'routes','FL600 FL195',value),p)['segments'][0];self.assertIsNone(s['lower']);self.assertIsNone(s['upper'])
 def test_distribution_contains_generic_helper(self):
  text=(pathlib.Path(__file__).resolve().parents[1]/'tools/publish_dist.py').read_text(encoding='utf-8');self.assertIn('indexed_inline.py',text)
if __name__=='__main__':unittest.main()
