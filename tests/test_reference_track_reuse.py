"""Invented reference-track IndSub pages: no original extract or workstation count."""
import builtins,copy,hashlib,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from aip import indexed_inline as S,package,schema
from aip.common import Refusal,convert_package
from aip.readers import indsub_package as R
from aip.sets import Rule
from aip.notice_text import MAX_NOTICE
from test_indexed_inline import tagged,change
ROOT=pathlib.Path(__file__).resolve().parents[1]

def cell(t,span=1,down=1):return '<td colspan="'+str(span)+'" rowspan="'+str(down)+'">'+t+'</td>'
def invented(rnav=True,reverse=False,chapters=6,declared=False):
 h=['Route designator Name of significant points Coordinates']
 if rnav:h+=['Waypoint Formation (Angle and Distance Indication) Elevation of DME antenna','Reference Track MAG Rev Track MAG Length','Upper limit Lower limit Airspace class']
 else:h+=['Track MAG Rev Track MAG Length','Upper limit Lower limit MEA Airspace class','Lateral limits (NM) MOCA']
 h+=['Direction of cruising levels']+(['RNP/RNAV Type & Accuracy']if rnav else[])+['Remarks'];width=8 if rnav else 7;part='3.2'if rnav else'3.1';band=3 if rnav else 2;dist=2 if rnav else 1
 body='<tr>'+''.join(cell(x,2 if i==4 else 1,1 if i==4 else 2)for i,x in enumerate(h))+'</tr><tr><td>Odd</td><td>Even</td></tr><tr>'+''.join(cell(str(i+1),2 if i==4 else 1)for i in range(width-1))+'</tr><tr>'+cell('Z901',width-1)+cell('Invented restriction')+'</tr>'
 for i,name in enumerate(('ZAAAA','ZAAAB','ZAAAC')):
  body+='<tr id="'+name+'">'+cell(name+' 120'+str(i)+'00N 0670000W')+cell('')*(width-1)+'</tr>'
  if i<2:
   v=['']*width;v[dist]='000° 180° 1.0 NM';v[band]='FL 390 FL 070'+(''if rnav else' FL 090')+' CLASS A';v[4]='↑'if reverse else'↓';v[5]='↓'if reverse else'↑';v[-1]='Invented control'
   if rnav:v[6]='RNAV 5'
   body+='<tr id="'+name+'_1">'+''.join(cell(x)for x in v)+'</tr>'
 route='<h2>ENR '+part+' ROUTES</h2><table class="ENR_'+part.replace('.','_')+'_table ENR_'+part.replace('.','_')+'_Z901_IndSubTable">'+body+'</table>'
 datum='<h2>GEN 2.1</h2><h3>Invented region {n}</h3><p>All published geographical coordinates indicating latitude and longitude are expressed in terms of the World Geodetic System -- 1984 (WGS-84) geodetic reference datum.</p><h4>Datum</h4><p>The World Geodetic System -- 1984 (WGS-84) is used.</p>'
 m={'cover':'<p>Arcadia</p><p>Effective date: 22 JAN 2032</p><p>Publication date: 01 JAN 2032</p><p>AIRAC AMDT 9-32</p>','gen':'<h2>GEN 0.1</h2><p>The AIP Arcadia is published by Fixture AIS.</p>','datum':[datum.format(n=i)for i in range(chapters)],'points':'<h2>ENR 4.4 FIXES</h2><table class="ENR_4_4_table"><tr><td>Name-code Designator</td><td>Coordinates</td><td>ATS Route or other route</td><td>Remarks</td></tr><tr><td>1</td><td>2</td><td>3</td><td>4</td></tr><tr><td>ZAAAA</td><td>120000N 0670000W</td><td>Z901</td><td>Invented</td></tr></table>','routes':[route]}
 members={'cover':'cover.html','gen':'eAIP/gen.html','datum':['eAIP/datum'+str(i)+'.html'for i in range(chapters)],'points':'eAIP/points.html','routes':['eAIP/route.html'],'menu':'eAIP/menu.html'}
 m['menu']=''.join('<a href="'+name.removeprefix('eAIP/')+'">source</a>'for role,ns in members.items()if role not in ('cover','menu')for name in ns if isinstance(ns,list)) + '<a href="gen.html">source</a><a href="points.html">source</a>'
 p={'id':'fixture_reference','zone':'zz','country':'Arcadia','publisher':'Fixture AIS','kind':'enr','rank':'primary','cadence':'airac','licence':'personal','contents':['points','airways'],'reader':'indsub_package','intake':['deposit-package'],'file':'fixture_reference_{amendment}_{deposit}.geojson','cases':[],'members':members,'layout':{'routeLayout':'indexed-inline','coverStyle':'visible-hyphen-airac','headerStyle':'reference-track','parts':[part],'bounds':[0,25,-80,-55],'datum':'WGS84','datumRef':'GEN 2.1','authorityStatement':'is published by Fixture AIS'}}
 if declared:
  q=json.loads((ROOT/'docs/technique/EAIP_DUTCH_CARIBBEAN_PROFILE_CANDIDATE.json').read_text(encoding='utf-8'));p.update({k:q[k]for k in ('id','zone','country','publisher')});p['layout']['authorityStatement']=q['layout']['authorityStatement']
  m['cover']=m['cover'].replace('Arcadia',p['country'])
  m['gen']='<h2>GEN 0.1</h2><p>Invented authority for '+p['country']+' '+p['layout']['authorityStatement']+'</p>'
 return tagged(m),p

class ReferenceTrack(unittest.TestCase):
 def test_both_layouts_and_senses_positions_and_contract(self):
  for rn in (False,True):
   for rev in (False,True):
    m,p=invented(rn,rev);r=R.read(m,p);self.assertEqual(set(r),{'points','segments','extra','stats'});self.assertTrue(all(type(x)is int for x in r['stats'].values()));self.assertEqual(len(r['segments']),2)
    s=r['segments'][0];self.assertEqual((s['a']['lat'],s['b']['lat'],s['a']['lon']),(12,12.016667,-67));self.assertEqual((s['lower'],s['upper']),(7000,39000));self.assertEqual(s['levelDirections'],{'B':['odd'if rev else'even'],'F':['even'if rev else'odd']});self.assertIsNone(s['trk']);self.assertIsNone(s['page']);self.assertEqual(s['minimumFlightAltitudeText'],None if rn else'FL 090');self.assertEqual(len(s['htmlSource']['datumSources']),6)
 def test_unlimited_upper_is_not_a_finite_ceiling_or_a_lost_floor(self):
  m,p=invented();s=R.read(change(m,'routes','FL 390 FL 070','UNL FL 070'),p)['segments'][0];self.assertEqual(s['lower'],7000);self.assertIsNone(s['upper']);self.assertIn('vertical-limits',s['incomplete'])
 def test_declared_candidate_has_own_invented_positive_and_damaged_source(self):
  m,p=invented(declared=True);self.assertEqual(len(R.read(m,p)['segments']),2)
  with self.assertRaises(Refusal):R.read(change(m,'gen',p['publisher'],'Invented Other AIS'),p)
  q=json.loads((ROOT/'docs/technique/EAIP_DUTCH_CARIBBEAN_PROFILE_CANDIDATE.json').read_text(encoding='utf-8'));self.assertEqual(schema.errors(q,json.loads((ROOT/'frame/aerodb/sources/schema.json').read_text(encoding='utf-8'))),['$.cases: number of items'])
 def test_cover_date_and_every_amendment_marker_must_agree(self):
  m,p=invented();self.assertEqual(R.identify(m,p)['latest'],{'date':'2032-01-22','amdt':'9/2032'})
  for a,b in [('9-32','9-31'),('9-32','0-32'),('22 JAN','99 JAN'),('9-32','9/32'),('9-32','9-32 AIRAC AMDT FOO'),('9-32','9-32 Effective date: unread')]:
   with self.assertRaises(Refusal):R.identify(change(m,'cover',a,b),p)
 def test_hidden_or_deleted_identity_and_datum_never_qualify(self):
  m,p=invented()
  for role,a,b in [('cover','Arcadia','<span hidden>Arcadia</span>'),('gen','Fixture AIS','<del>Fixture AIS</del>'),('datum','<p>All published geographical','<p hidden>All published geographical')]:
   with self.assertRaises(Refusal):R.identify(change(m,role,a,b),p)
 def test_every_datum_chapter_and_its_menu_link_required(self):
  m,p=invented();d=dict(m);d['datum']=list(m['datum']);d['datum'][3]=d['datum'][3].replace('WGS-84','ED50')
  with self.assertRaises(Refusal):R.read(tagged(d),p)
  with self.assertRaises(Refusal):R.read(change(m,'menu','datum3.html','unlisted.html'),p)
  d['datum'][3]=d['datum'][2]
  with self.assertRaises(Refusal):R.read(tagged(d),p)
 def test_eight_distinct_chapters_exact_limit_ninth_refused(self):
  for n in (1,8):
   m,p=invented(chapters=n);self.assertEqual(R.read(m,p)['stats']['datum_chapters'],n)
  m,p=invented(chapters=9)
  with self.assertRaises(Refusal):R.read(m,p)
 def test_notice_byte_limit_exact_and_one_more(self):
  m,p=invented();d=dict(m);d['cover']+=' '*(MAX_NOTICE-len(d['cover'].encode()));R.identify(tagged(d),p);d['cover']+=' '
  with self.assertRaises(Refusal):R.identify(tagged(d),p)
 def test_notice_overflow_refuses_before_other_text_capture(self):
  m,p=invented();d=dict(m);d['cover']+=' '*(MAX_NOTICE+1-len(d['cover'].encode()))
  with patch.object(S,'text_of',side_effect=AssertionError('premature unbounded identity capture')),self.assertRaises(Refusal):R.identify(tagged(d),p)
 def test_exact_64_route_members_then_one_beyond(self):
  m,p=invented();d=dict(m);q=copy.deepcopy(p);d['routes']=[];q['members']['routes']=[]
  for i in range(64):
   code='Z'+str(i+1);name='r'+str(i)+'.html';d['routes'].append(m['routes'][0].replace('Z901',code));q['members']['routes'].append('eAIP/'+name);d['menu']+='<a href="'+name+'">source</a>'
  self.assertEqual(len(R.read(tagged(d),q)['segments']),128);d['routes'].append(d['routes'][0])
  with self.assertRaises(Refusal):R.read(tagged(d),q)
 def test_exact_output_limit_and_one_character_less(self):
  m,p=invented();v=R.read(m,p);size=len(json.dumps(v,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(S,'MAX_OUTPUT',size):self.assertEqual(R.read(m,p),v)
  with patch.object(S,'MAX_OUTPUT',size-1),self.assertRaises(Refusal):R.read(m,p)
 def test_broken_point_or_distance_never_bridges(self):
  m,p=invented()
  for a,b in [('120100N','126100N'),('1.0 NM','90.0 NM'),('1.0 NM','1.0'),('1.0 NM','NaN NM')]:
   r=R.read(change(m,'routes',a,b),p);self.assertLess(len(r['segments']),2);self.assertGreater(r['stats']['unjoined'],0);self.assertFalse(any(s['a']['id']=='ZAAAA'and s['b']['id']=='ZAAAC'for s in r['segments']))
 def test_unknown_direction_and_unsigned_altitude_are_unknown(self):
  m,p=invented();s=R.read(change(change(m,'routes','↓','MAYBE'),'routes','FL 390 FL 070','390 70 CLASS A'),p)['segments'][0];self.assertNotIn('dir',s);self.assertIsNone(s['lower']);self.assertIn('vertical-limits',s['incomplete'])
 def test_double_class_delimiter_is_structural_not_an_identifier_repair(self):
  m,p=invented();r=R.read(change(m,'routes','Z901_IndSubTable','Z901__IndSubTable'),p);self.assertEqual(len(r['segments']),2)
  with self.assertRaises(Refusal):R.read(change(m,'routes','Z901_IndSubTable','Z901___IndSubTable'),p)
  self.assertFalse(R.read(change(m,'routes','>Z901<','>Z902<'),p)['segments'])
 def test_heading_datum_needs_exact_following_assertion_and_no_contradiction(self):
  m,p=invented()
  for a,b in [('is used.','might be used.'),('is used.','is used. Datum: ED50'),('is used.','is used. Datum: see GEN 2.1'),('WGS-84','Pulkovo')]:
   with self.assertRaises(Refusal):R.read(change(m,'datum',a,b),p)
 def test_opt_in_does_not_expand_old_header_or_datum_grammar(self):
  from test_indexed_inline import scene
  m,p=scene();d=dict(m);d['datum']=[m['datum']]
  with self.assertRaises(Refusal):R.read(tagged(d),p)
  m,p=invented();p['layout'].pop('headerStyle')
  with self.assertRaises(Refusal):R.read(m,p)
 def test_common_conversion_raw_identity_and_null_pdf_page(self):
  m,p=invented();v=convert_package(R,p,Rule(p),m,'2032-01-23')[0];encoded=json.dumps(v,ensure_ascii=False);self.assertIn(m.origins['routes'][0]['sha256'],encoded)
  for datum in m.origins['datum']:self.assertIn(datum['sha256'],encoded)
  self.assertNotIn('"page": 1',encoded)
 def test_pure_repeat_without_previous_products_or_base(self):
  m,p=invented();a=R.read(m,p)
  with tempfile.TemporaryDirectory()as folder:
   root=pathlib.Path(folder);(root/'aerodromes.json').write_text('{}');(root/'previous.geojson').write_text('{}')
   with patch.object(builtins,'open',side_effect=AssertionError('IO')),patch.object(pathlib.Path,'read_bytes',side_effect=AssertionError('IO')):b=R.read(m,p)
  self.assertEqual(json.dumps(a,sort_keys=True),json.dumps(b,sort_keys=True));self.assertEqual(a,R.read(m,p))

if __name__=='__main__':unittest.main()
