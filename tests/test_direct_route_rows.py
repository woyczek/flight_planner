"""Invented direct point/leg source structure; no original values or counts."""
import builtins,copy,io,json,os,pathlib,sys,tempfile,unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
from aip import direct_route_rows as D,package,schema
from aip.common import Refusal,convert_package
from aip.sets import Rule
from aip.readers import annex_package as R
from test_published_html_columns import source,row
from test_choice_html_reuse import bound


def route_table(count=9,headed=True,code='Z901',span=False,offset=0):
 header=D.HEAD if count==9 else D.CONVENTIONAL
 hs=[2,1,1,1,2,1,1]if count==9 else[2,1,1,1,2,1];ds=[2,2,2,2,1,2,2]if count==9 else[2,2,2,2,1,2]
 rows=row(list(header),spans=hs,downs=ds)+row(['Odd','Even'])+row([str(i)for i in range(1,count-1)])if headed else ''
 values=[code+(' ( RNAV 5)'if count==9 else'')]+['']*(count-3)+['Invented route qualification'];rows+=row(values,spans=[2]+[1]*(count-2))
 for i in range(3):
  name=('ZAAAB','ZAAAC','ZAAAD')[i];coord='450'+str(i+offset)+'00N 1000000E';track='000° / 180° 1.85'if i<2 else'';band='9000 M MSL 1300 M MSL Class: A'if i<2 else'';odd='↓'if i<2 else'';even='↑'if i<2 else''
  v=['△',name+' '+coord,'NIL',track,band,odd,even,'+/- 5 NM','Invented control']if count==9 else['△',name+' '+coord,track,band,'22'if i<2 else'',odd,even,'Invented control']
  spans=[1]*count;downs=[1]*count
  if span and i==0:
   for c in ((4,5,6,7,8)if count==9 else(3,4,5,6,7)):downs[c]=3
  if span and i>0:v=v[:4]if count==9 else v[:3];spans=spans[:len(v)];downs=downs[:len(v)]
  rows+=row(v,spans=spans,downs=downs)
 return '<table fmname="ENR.TABLE">'+rows+'</table>'

def invented(count=9,headed=True):
 m,p=source('series');p['layout']={'parts':['3.2'],'bounds':[40,55,90,120],'headingRow':1,'routeLayout':'published-columns','tableStyle':'direct-rows','datumOwner':'dc-coverage','publishedColumns':[8,9],'coverStyle':'airac-short','datum':'WGS84','datumRef':'GEN 2.1'}
 m['cover']='<html><body>Arcadia Effective date: 22 JAN 2032 AIRAC AIP AMDT 09/32 AIRAC AIP AMDT 09/32</body></html>';m['gen']=m['gen'].replace('Fixture AIS</p>','Arcadia Fixture AIS</p>')
 m['routes']=[m['gen'].replace('GEN 0.1','ENR 3.2').replace('</body>',route_table(count,headed)+'</body>')]
 m['points']=m['gen'].replace('GEN 0.1','ENR 4.4').replace('</body>','<table class="ENR-table">'+row(['Name-code designator','Co-ordinates','ATS route or other route'])+row(['1','2','3'])+''.join(row([name,'450'+str(i)+'00N 1000000E',''])for i,name in enumerate(('ZAAAB','ZAAAC','ZAAAD')) )+'</table></body>')
 return m,p

class DirectRows(unittest.TestCase):
 def test_two_structures_positions_units_direction_limits_and_envelope(self):
  for count in (8,9):
   m,p=invented(count);r=R.read(m,p);self.assertEqual(set(r),{'points','segments','extra','stats'});self.assertEqual(r['stats']['unjoined'],0);self.assertEqual(len(r['segments']),2)
   s=r['segments'][0];self.assertEqual(s['a']['lat'],45);self.assertAlmostEqual(s['b']['lat'],45+1/60,places=6);self.assertAlmostEqual(s['nm'],1.85/1.852);self.assertAlmostEqual(s['lower'],1300/.3048);self.assertAlmostEqual(s['upper'],9000/.3048);self.assertEqual(s['dir'],'FB');self.assertEqual(s['levelDirections'],{'F':['odd'],'B':['even']});self.assertEqual(s['navSpec'],'RNAV 5'if count==9 else None);self.assertEqual(s['htmlSource']['rawCells'][2 if count==8 else 3],'000° / 180° 1.85')
 def test_real_declaration_with_own_invented_source_and_hash_provenance(self):
  m,p=invented();q=json.loads((ROOT/'docs/technique/EAIP_MONGOLIA_PROFILE_CANDIDATE.json').read_text(encoding='utf-8'));self.assertEqual(schema.errors(q,json.loads((ROOT/'frame/aerodb/sources/schema.json').read_text(encoding='utf-8'))),[])
  for role,v in m.items():
   def change(s):return s.replace('Arcadia','Mongolia').replace('Fixture AIS',q['publisher'])
   m[role]=[change(s)for s in v]if isinstance(v,list)else change(v)
  m['routes']+=[m['routes'][0].replace('ENR 3.2','ENR 3.1')];g=convert_package(R,q,Rule(q),bound(m),'2032-01-23')[0];self.assertEqual(g['readerStamp']['cycle'],'2032-01-22');s=next(f for f in g['features']if f['properties']['sog']=='airway');self.assertRegex(s['properties']['htmlSource']['sha256'],r'^[a-f0-9]{64}$');self.assertEqual(s['properties']['dir'],'FB')
 def test_nm_header_preserves_single_bearing_and_explicit_units(self):
  m,p=invented();old=row(list(D.HEAD),spans=[2,1,1,1,2,1,1],downs=[2,2,2,2,1,2,2]);new=row(list(D.HEAD_NM),spans=[2,1,1,1,2,1,1],downs=[2,2,2,2,1,2,2]);m['routes'][0]=m['routes'][0].replace(old,new).replace('000° / 180° 1.85','000 ° / - 1.0').replace('9000 M MSL 1300 M MSL Class: A','FL 380 4500 FT NIL');s=R.read(m,p)['segments'][0];self.assertEqual(s['nm'],1);self.assertEqual(s['magneticTracksByDirection'],{'F':0.});self.assertEqual((s['lower'],s['upper']),(4500,38000));self.assertIn('vertical-reference',s['incomplete']);self.assertEqual(s['htmlSource']['distanceUnit']['unit'],'NM')
 def test_own_second_country_declaration_and_conditional_datum(self):
  m,p=invented();q=json.loads((ROOT/'docs/technique/EAIP_BAHRAIN_PROFILE_CANDIDATE.json').read_text(encoding='utf-8'));self.assertEqual(schema.errors(q,json.loads((ROOT/'frame/aerodb/sources/schema.json').read_text(encoding='utf-8'))),[])
  for role,v in m.items():
   def change(s):return s.replace('content="Arcadia"','content="'+q['layout']['sourceCoverage']+'"').replace('Arcadia',q['country']).replace('Fixture AIS',q['publisher']).replace('450000N','250000N').replace('450100N','250100N').replace('450200N','250200N').replace('1000000E','0500000E')
   m[role]=[change(s)for s in v]if isinstance(v,list)else change(v)
  m['datum']=m['datum'].replace('Datum: WGS84','All published geographical co-ordinates indicating latitude and longitude are expressed in terms of the World Geodetic system – 1984 (WGS - 84) geodetic reference datum except where indicated that the International 1909 spheroid is still extant.')
  self.assertEqual(len(R.read(m,q)['segments']),2);self.assertIn('horizontal-datum-exceptions',R.read(m,q)['segments'][0]['incomplete'])
  bad=copy.deepcopy(m);bad['datum']=bad['datum'].replace('WGS - 84','ED50')
  with self.assertRaises(Refusal):R.read(bad,q)
  bad=copy.deepcopy(q);bad['layout']['sourceCoverage']='Other country'
  with self.assertRaises(Refusal):R.read(m,bad)
  bad=copy.deepcopy(m);bad['routes'][0]=bad['routes'][0].replace('ZAAAC 250100N 0500000E','ZAAAC 250100N 0500000E Datum: 1909');self.assertEqual(R.read(bad,q)['segments'],[])
 def test_opposite_sense_and_four_coordinate_quadrants(self):
  for ns,ew in (('N','E'),('S','E'),('N','W'),('S','W')):
   m,p=invented();p['layout']['bounds']=[-55,55,-120,120]
   for role,value in m.items():
    def change(s):return s.replace('00N','00'+ns).replace('00E','00'+ew).replace('000° / 180°','180° / 000°'if ns=='S'else'000° / 180°')
    m[role]=[change(s)for s in value]if isinstance(value,list)else change(value)
   s=R.read(m,p)['segments'][0];self.assertEqual(s['a']['lat'],45 if ns=='N'else -45);self.assertEqual(s['a']['lon'],100 if ew=='E'else -100);self.assertEqual(s['dir'],'FB');self.assertEqual(s['magneticTracksByDirection']['F'],0 if ns=='N'else 180)
 def test_exact_hundred_thousand_cells_and_next_refused(self):
  m,p=invented();base=sum(sum(len(r['cells'])for r in t['rows'])for body in (m['points'],*m['routes'])for t in D.SourceTables(body).tables);n=100000-base;whole,tail=divmod(n,64);extra='<table>'+row(['x']*64)*whole+(row(['x']*tail)if tail else'')+'</table>';m['points']=m['points'].replace('</body>',extra+'</body>');self.assertEqual(R.read(m,p)['stats']['cells'],100000);m['points']=m['points'].replace('</body>','<table><tr><td>x</td></tr></table></body>')
  with self.assertRaises(Refusal):R.read(m,p)
 def test_exact_sixty_four_cells_per_row_and_next_refused(self):
  m,p=invented();m['points']=m['points'].replace('</body>','<table>'+row(['x']*64)+'</table></body>');self.assertEqual(len(R.read(m,p)['segments']),2);m['points']=m['points'].replace(row(['x']*64),row(['x']*65))
  with self.assertRaises(Refusal):R.read(m,p)
 def test_actual_expanded_work_limit_and_one_character_beyond(self):
  m,p=invented();head=row(list(D.HEAD),spans=[2,1,1,1,2,1,1],downs=[2,2,2,2,1,2,2])+row(['Odd','Even'])+row(['1','2','3','4','5','6','7'])+row(['Z901 ( RNAV 5)']+['']*7,spans=[2]+[1]*7)
  values=['△','UNKNOWN','NIL','','','','','','x'*7600];per=sum(map(len,values));n,rem=divmod(D.MAX_WORK,per);parts=[]
  for i in range(n):
   v=values.copy();v[0]='△'+('x'*rem if i==n-1 else'')
   if i==0:parts.append(row(v,downs=[1]*4+[n]*5))
   else:parts.append(row(v[:4]))
  text='<table fmname="ENR.TABLE">'+head+''.join(parts)+'</table>';m['routes'][0]=m['routes'][0].replace(route_table(),text);self.assertEqual(R.read(m,p)['stats']['expanded_characters'],D.MAX_WORK)
  m['routes'][0]=m['routes'][0].replace('△'+'x'*rem,'△'+'x'*(rem+1),1)
  with self.assertRaises(Refusal):R.read(m,p)
 def test_exact_attribute_limit_one_over_and_duplicate_refuse(self):
  m,p=invented();tag='<div '+ ' '.join('data-z'+str(i)+'="x"'for i in range(24))+'></div>';m['routes'][0]=m['routes'][0].replace('</body>',tag+'</body>');self.assertEqual(len(R.read(m,p)['segments']),2)
  for bad in (tag.replace('></div>',' data-extra="x"></div>'),'<div class="AmdtDeletedAIRAC" class=""></div>'):
   data=copy.deepcopy(m);data['routes'][0]=data['routes'][0].replace(tag,bad)
   with self.assertRaises(Refusal):R.read(data,p)
 def test_full_serialization_is_identical_across_hash_seeds(self):
  import subprocess
  m,p=invented();m['routes'][0]=m['routes'][0].replace('↓','↓ ↑')
  script="import json,sys;from aip.readers import annex_package as R;m,p=json.load(sys.stdin);sys.stdout.buffer.write(json.dumps(R.read(m,p),ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf-8'))"
  outputs=[]
  with tempfile.TemporaryDirectory()as folder:
   for seed in ('1','72'):
    env=dict(os.environ,PYTHONHASHSEED=seed,PYTHONPATH=str(ROOT/'tools'));r=subprocess.run([sys.executable,'-c',script],input=json.dumps([m,p]).encode(),capture_output=True,env=env,cwd=folder,timeout=20);self.assertEqual(r.returncode,0,r.stderr);outputs.append(r.stdout)
  self.assertEqual(outputs[0],outputs[1])
 def test_new_parameter_guards_refuse_with_closed_reason(self):
  m,p=invented()
  for bad in (None,[],{'layout':None}):
   with self.assertRaises(Refusal):D.read(m,bad)
  for value in (None,17,[],{}):
   q=copy.deepcopy(p);q['country']=value;q['layout']['sourceCoverage']='Other'
   with self.assertRaises(Refusal):D.read(m,q)
 def test_header_reuse_within_document_but_never_route_facts(self):
  m,p=invented();m['routes'][0]=m['routes'][0].replace('</body>',route_table(headed=False,code='W902').replace('↓','').replace('↑','')+'</body>');r=R.read(m,p);self.assertEqual(len(r['segments']),4);s=r['segments'][2];self.assertNotIn('dir',s);self.assertEqual(s['htmlSource']['headerTableIndex'],0);self.assertEqual(s['route'],'W902');self.assertEqual(s['htmlSource']['routeRemarks'],'Invented route qualification')
 def test_header_not_borrowed_from_other_member(self):
  m,p=invented();m['routes'].append(m['routes'][0].replace(route_table(),route_table(headed=False,code='W902')));r=R.read(m,p);self.assertEqual(len(r['segments']),2);self.assertGreater(r['stats']['unread'],0)
 def test_unknown_peer_table_clears_header_scope(self):
  m,p=invented();m['routes'][0]=m['routes'][0].replace('</body>','<table fmname="ENR.TABLE"><tr><td>OTHER TABLE</td></tr></table>'+route_table(headed=False,code='W902')+'</body>');r=R.read(m,p);self.assertEqual(len(r['segments']),2)
 def test_published_rowspans_have_actual_owner_proof(self):
  for count in (8,9):
   m,p=invented(count);m['routes'][0]=m['routes'][0].replace(route_table(count),route_table(count,span=True));s=R.read(m,p)['segments'][1];self.assertEqual(s['dir'],'FB');self.assertEqual(s['htmlSource']['physicalOwners'][5]['rowIndex'],4)
 def test_missing_position_or_bad_distance_never_bridges(self):
  for old,new in [('450100N','456100N'),('1.85','99.0')]:
   m,p=invented();m['routes'][0]=m['routes'][0].replace(old,new,1);r=R.read(m,p);self.assertLess(len(r['segments']),2);self.assertGreater(r['stats']['unjoined'],0)
 def test_point_position_must_be_owned_by_its_row(self):
  m,p=invented();m['routes'][0]=m['routes'][0].replace('ZAAAB 450000N 1000000E</td>','ZAAAB 450000N 1000000E</td>',1).replace('<td colspan="1" rowspan="1">ZAAAB','<td colspan="1" rowspan="2">ZAAAB',1)
  try:r=R.read(m,p);self.assertEqual(r['segments'],[])
  except Refusal:pass
 def test_missing_header_or_shifted_unit_or_span_never_qualifies(self):
  for old,new in [('DIST(KM)','DIST(NM)'),('ODD','ODD'),('UPPERLIMITSLOWERLIMITSAIRSPACECLASSIFICATION','OTHER LIMITS')]:
   if old=='ODD':continue
   m,p=invented();m['routes'][0]=m['routes'][0].replace(old,new);self.assertEqual(R.read(m,p)['segments'],[])
  m,p=invented(headed=False);self.assertEqual(R.read(m,p)['segments'],[])
 def test_unsupported_vertical_reference_is_unknown(self):
  m,p=invented();m['routes'][0]=m['routes'][0].replace(' M MSL ',' M AGL ');r=R.read(m,p);self.assertTrue(all(s['lower']is None and 'vertical-limits'in s['incomplete']for s in r['segments']))
 def test_deleted_point_is_not_an_inferred_shortcut(self):
  m,p=invented();m['routes'][0]=m['routes'][0].replace('<tr><td colspan="1" rowspan="1">△</td><td colspan="1" rowspan="1">ZAAAC','<tr class="AmdtDeletedAIRAC"><td colspan="1" rowspan="1">△</td><td colspan="1" rowspan="1">ZAAAC');r=R.read(m,p);self.assertEqual(r['segments'],[]);self.assertGreater(r['stats']['distance_rejected'],0)
 def test_unknown_amendment_deletion_style_refuses(self):
  m,p=invented();m['routes'][0]=m['routes'][0].replace('<table fmname','<div class="AmdtDeletedUnknown"></div><table fmname',1)
  with self.assertRaises(Refusal):R.read(m,p)
 def test_foreign_datum_and_wrong_source_identity_refuse(self):
  for role,old,new in [('datum','WGS84','ED50'),('gen','content="Arcadia"','content="Other"'),('cover','09/32','09/33')]:
   m,p=invented();m[role]=m[role].replace(old,new)
   with self.assertRaises(Refusal):R.read(m,p)
 def test_default_variant_is_isolated(self):
  m,p=invented();p['layout'].update(tableStyle='row-types',publishedColumns=[9],pointSpans=[1]*5);self.assertEqual(R.read(m,p)['segments'],[])
 def test_exact_64_members_and_one_over(self):
  m,p=invented();m['routes']*=64;self.assertEqual(len(R.read(m,p)['segments']),128);m['routes'].append(m['routes'][0])
  with self.assertRaises(Refusal):R.read(m,p)
 def test_exact_twenty_thousand_points_and_next_refused(self):
  m,p=invented();extra=''.join(row(['Z'+str(i).zfill(5),'450000N 1000000E',''])for i in range(19997));m['points']=m['points'].replace('</table>',extra+'</table>');self.assertEqual(len(R.read(m,p)['points']),20000);m['points']=m['points'].replace('</table>',row(['ZEXTRA','450000N 1000000E',''])+'</table>')
  with self.assertRaises(Refusal):R.read(m,p)
 def test_exact_hundred_thousand_rows_and_next_refused(self):
  m,p=invented();base=sum(len(t['rows'])for body in (m['points'],*m['routes'])for t in D.SourceTables(body).tables);n=100000-base;extra='<table>'+('<tr></tr>'*50000)+'</table><table>'+('<tr></tr>'*(n-50000))+'</table>';m['points']=m['points'].replace('</body>',extra+'</body>');self.assertEqual(R.read(m,p)['stats']['rows'],100000);m['points']=m['points'].replace('</body>','<table><tr></tr></table></body>')
  with self.assertRaises(Refusal):R.read(m,p)
 def test_retained_and_complete_output_bound(self):
  m,p=invented();r=R.read(m,p);size=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(D.common,'MAX_OUTPUT',size):self.assertEqual(R.read(m,p),r)
  with patch.object(D.common,'MAX_OUTPUT',size-1):
   with self.assertRaises(Refusal):R.read(m,p)
 def test_distribution_contains_the_shared_helper(self):
  import publish_dist
  self.assertIn('direct_route_rows.py',publish_dist.TOOLS_IN['aip'])
 def test_replay_is_pure_and_independent_of_old_products(self):
  m,p=invented();before=copy.deepcopy(m);expected=json.dumps(R.read(m,p),ensure_ascii=False,sort_keys=True)
  with tempfile.TemporaryDirectory()as folder:
   previous=os.getcwd()
   try:
    os.chdir(folder);f=pathlib.Path('data/proc/old.json');f.parent.mkdir(parents=True);f.write_text('poison')
    with patch.object(builtins,'open',side_effect=AssertionError('IO')),patch.object(io,'open',side_effect=AssertionError('IO')):self.assertEqual(json.dumps(R.read(m,p),ensure_ascii=False,sort_keys=True),expected);self.assertEqual(json.dumps(R.read(m,p),ensure_ascii=False,sort_keys=True),expected)
   finally:os.chdir(previous)
  self.assertEqual(m,before)
if __name__=='__main__':unittest.main()
