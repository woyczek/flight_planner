"""Wholly invented numbered Annex sources; no original excerpt or account data."""
import builtins,copy,io,json,os,pathlib,sys,tempfile,unittest
from html import escape
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from aip import numbered_annex as N
from aip.readers import detached_package as R
from aip.common import Refusal


def row(values,spans=None):
 return '<tr>'+''.join('<td'+(' colspan="'+str(spans[i])+'"' if spans else '')+'>'+escape(v)+'</td>' for i,v in enumerate(values))+'</tr>'

def invented(flow='FB'):
 p={'country':'Inland','publisher':'Inland AIS','layout':{'parts':['3.2'],'bounds':[0,60,40,90],'tableStyle':'numbered-alternating','coverStyle':'indexed-short-year','legColumns':8,'directionColumns':[4,5],'distanceColumn':2,'bandColumn':3,'datum':'WGS84','datumRef':'GEN 2.1'}}
 fixes=[('ZALPA','200000N 0550000E'),('ZBRAV','200100N 0550000E'),('ZCHAR','200200N 0550000E')]
 pts=row(N.POINT_HEADER)+row(['1','2','3','4'])+''.join(row([a,b,'Z901','Invented point note']) for a,b in fixes)
 spans=[2,1,1,1,2,1,1]
 route=row(N.ROUTE_HEADER,spans)+row(list(map(str,range(1,8))),spans)+row(['Z901 (RNAV 5)'],[9])
 for i,(a,b) in enumerate(fixes):
  route+=row([a+' '+b,'','','','','','','Invented point condition'],[2]+[1]*7)
  if i<2:route+=row(['','000° / 180°','1.0 NM','UNL FL150 CLASS A','ODD ↓' if 'F' in flow else '', 'EVEN ↑' if 'B' in flow else '', 'RNP 5','Invented control condition'],[2]+[1]*7)
 record='{pubDate: "01 JAN 2032", effDate: "2032-01-22T00:00:00Z", effDateLabel: "22 JAN 2032", link: "edition.html", desc: "AIRAC AIP AMDT 1-32."}'
 m={'cover':'<p>Inland Inland AIS AIRAC AIP AMDT 01/32: Complete edition</p>','edition':'<h2>Inland Inland AIS</h2><script>const amdtData = ['+record+'];</script>','gen':'<h2>GEN 0.1 PREFACE</h2><p>Inland AIS</p>','datum':'<h2>GEN 2.1 MEASURING SYSTEM</h2><p>3.1 Name/designation of system</p><p>All published geographical coordinates indicating latitude and longitude are expressed in terms of the World Geodetic System - 1984 (WGS-84) geodetic reference datum.</p><p>3.2 Parameters of the Projection</p><p>Invented projection statement.</p>','points':'<h2>ENR 4.4 POINTS</h2><table>'+pts+'</table>','routes':['<h2>ENR 3.2 ROUTES</h2><table>'+route+'</table>']}
 return m,p

class NumberedReuse(unittest.TestCase):
 def test_contract_geometry_direction_and_source_row_positions(self):
  for flow in ('F','B','FB'):
   m,p=invented(flow);f=R.read(m,p);self.assertEqual(set(f),{'points','segments','extra','stats'});self.assertEqual((len(f['points']),len(f['segments'])),(3,2));self.assertEqual({s['dir'] for s in f['segments']},{flow});self.assertTrue(all(type(v)is int for v in f['stats'].values()))
   self.assertEqual([(x['lat'],x['lon']) for x in f['points']],[(20.,55.),(20.016667,55.),(20.033333,55.)]);self.assertEqual(R.identify(m,p)['latest'],{'date':'2032-01-22','amdt':'01/2032'})
   for s,indices in zip(f['segments'],[(3,4,5),(5,6,7)]):
    n=s['numberedSource'];self.assertEqual((n['fromRowIndex'],n['legRowIndex'],n['toRowIndex']),indices);self.assertEqual((n['memberIndex'],n['tableIndex']),(0,0));self.assertEqual((s['lower'],s['upper']),(15000,None));self.assertEqual((n['upperState'],n['verticalReference']),('unlimited','unread'));self.assertIn('availability',s['incomplete']);self.assertEqual(n['rawCells'][2],'1.0 NM')
 def test_country_candidate_uses_the_same_invented_layout(self):
  from aip import schema,sources
  root=pathlib.Path(__file__).resolve().parents[1];p=json.loads((root/'docs/technique/EAIP_OMAN_PROFILE_CANDIDATE.json').read_text());m,_=invented()
  m={k:([x.replace('Inland AIS',p['publisher']).replace('Inland',p['country']) for x in v] if isinstance(v,list) else v.replace('Inland AIS',p['publisher']).replace('Inland',p['country'])) for k,v in m.items()}
  self.assertEqual(len(R.read(m,p)['segments']),2);self.assertEqual(schema.errors(p,json.loads((root/'frame/aerodb/sources/schema.json').read_text())),['$.cases: number of items']);self.assertNotIn(p['id'],sources.load())
 def test_deleted_inline_text_never_enters_a_position_and_row_indices_stay_physical(self):
  m,p=invented();needle=row(['Z901 (RNAV 5)'],[9]);deleted='<tr class="AmdtDeletedAIRAC"><td>UNKNOWN TITLE</td></tr>';m['routes'][0]=m['routes'][0].replace(needle,needle+deleted);f=R.read(m,p);self.assertEqual(len(f['segments']),2);self.assertEqual(f['segments'][0]['numberedSource']['fromRowIndex'],4)
  m,p=invented();m['routes'][0]=m['routes'][0].replace('ZBRAV 200100N','<span class="AmdtDeletedAIRAC">ZFALSE</span>ZBRAV 200100N');self.assertEqual(len(R.read(m,p)['segments']),2)
 def test_unknown_title_or_row_stops_the_route_not_only_the_next_leg(self):
  for text in ['UNKNOWN OTHER ROUTES','Z902 Other routes','Note: unknown direction change']:
   m,p=invented();m['routes'][0]=m['routes'][0].replace(row(['Z901 (RNAV 5)'],[9]),row(['Z901 (RNAV 5)'],[9])+row([text]));f=R.read(m,p);self.assertFalse(f['segments']);self.assertGreater(f['stats']['unread'],0)
 def test_own_distance_and_two_points_are_required(self):
  for old,new in [('1.0 NM','50.0 NM'),('200100N','209900N'),('1.0 NM','1.0'),('ZBRAV 200100N 0550000E','ZBRAV see elsewhere')]:
   m,p=invented();m['routes'][0]=m['routes'][0].replace(old,new);self.assertFalse(R.read(m,p)['segments'])
 def test_only_the_published_arrows_decide_direction(self):
  for raw in ['ODD','ODD ↑↓','EVEN ↓','ODD ↓ only','ODD →']:
   m,p=invented();m['routes'][0]=m['routes'][0].replace('ODD ↓',raw);f=R.read(m,p);self.assertTrue(all('dir' not in s and s['directionUnread'] for s in f['segments']))
  m,p=invented('F');m['routes'][0]=m['routes'][0].replace('ODD ↓','ODD ↑');self.assertEqual({s['dir'] for s in R.read(m,p)['segments']},{'B'})
 def test_limits_unlimited_is_not_a_finite_ceiling_and_bare_numbers_stay_unknown(self):
  for raw,expected in [('13000 FT 3500 FT CLASS C',(3500,13000)),('UNL 5500 FT CLASS A+C',(5500,None)),('UNL 8000 CLASS A/C',(None,None)),('FL100 FL200 CLASS A',(None,None)),('UNL 5000 FT AGL CLASS A',(None,None))]:
   m,p=invented();m['routes'][0]=m['routes'][0].replace('UNL FL150 CLASS A',raw);f=R.read(m,p);self.assertEqual({(s['lower'],s['upper']) for s in f['segments']},{expected});json.dumps(f,allow_nan=False)
 def test_bad_table_header_span_or_numbering_refuses(self):
  for old,new in [('Geodesic DIST NM','Geodesic DIST KM'),('colspan="2"','colspan="3"'),('<td colspan="1">7</td>','<td colspan="1">8</td>')]:
   m,p=invented();m['routes'][0]=m['routes'][0].replace(old,new,1)
   with self.assertRaises(Refusal):R.read(m,p)
 def test_source_identity_date_and_datum_refusals(self):
  changes=[('cover','01/32','02/32'),('edition','2032-01-22','2032-13-45'),('edition','22 JAN 2032','23 JAN 2032'),('edition','Inland AIS','Foreign AIS'),('datum','geodetic reference datum.','geodetic reference datum except where indicated.'),('datum','WGS-84','ED50'),('datum','<h2>GEN 2.1','<p>Datum:</p><p>Unknown grid</p><h2>GEN 2.1'),('datum','<h2>GEN 2.1','<p>Datum=Unknown</p><h2>GEN 2.1'),('routes','ENR 3.2','ENR 3.1')]
  for role,a,b in changes:
   m,p=invented();m[role]=[v.replace(a,b) for v in m[role]] if isinstance(m[role],list) else m[role].replace(a,b)
   with self.assertRaises(Refusal,msg=(role,a,b)):R.read(m,p)
 def test_cell_text_exact_bound_and_next_character(self):
  for n in (N.MAX_CELL,N.MAX_CELL+1):
   m,p=invented();m['points']=m['points'].replace('Invented point note','x'*n)
   if n==N.MAX_CELL:self.assertEqual(len(R.read(m,p)['points']),3)
   else:
    with self.assertRaises(Refusal):R.read(m,p)
 def test_fragment_count_and_context_at_the_bound_then_one_more(self):
  for n in (N.MAX_PARTS-1,N.MAX_PARTS):
   m,p=invented();m['points']=m['points'].replace('Invented point note','<span>x</span>'*n)
   if n==N.MAX_PARTS-1:self.assertEqual(len(R.read(m,p)['points']),3)
   else:
    with self.assertRaises(Refusal):R.read(m,p)
  for n in (N.MAX_CONTEXT,N.MAX_CONTEXT+1):
   m,p=invented();lengths=[3999,3999,3999,n-3-3*3999];notes=''.join(row(['x'*v]) for v in lengths);m['routes'][0]=m['routes'][0].replace(row(['Z901 (RNAV 5)'],[9]),notes+row(['Z901 (RNAV 5)'],[9]))
   if n==N.MAX_CONTEXT:self.assertEqual(len(R.read(m,p)['segments']),2)
   else:
    with self.assertRaises(Refusal):R.read(m,p)
 def test_source_char_and_total_byte_caps_at_exact_length(self):
  m,p=invented();largest=max(map(len,[v for v in m.values() if isinstance(v,str)]+m['routes']));total=sum(len(v.encode('utf-8')) for v in [v for v in m.values() if isinstance(v,str)]+m['routes'])
  # The source character ceiling and the independent byte total are both held.
  with patch.object(N,'MAX_MEMBER',largest+20),patch.object(N,'MAX_TOTAL',total):R.identify(m,p)
  with patch.object(N,'MAX_TOTAL',total-1):
   with self.assertRaises(Refusal):R.identify(m,p)
  maxbytes=max(len(v.encode('utf-8')) for v in [v for v in m.values() if isinstance(v,str)]+m['routes'])
  with patch.object(N,'MAX_MEMBER',maxbytes):R.identify(m,p)
  with patch.object(N,'MAX_MEMBER',maxbytes-1):
   with self.assertRaises(Refusal):R.identify(m,p)
 def test_exact_member_count_and_next(self):
  m,p=invented();m['routes']*=63;self.assertEqual(R.identify(m,p)['pages'],64);m['routes'].append(m['routes'][0])
  with self.assertRaises(Refusal):R.identify(m,p)
 def test_exact_output_bound_and_next(self):
  m,p=invented();f=R.read(m,p);size=len(json.dumps(f,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(N,'MAX_JSON',size):self.assertEqual(R.read(m,p),f)
  with patch.object(N,'MAX_JSON',size-1):
   with self.assertRaises(Refusal):R.read(m,p)
 def test_edition_count_bound_and_ambiguity(self):
  m,p=invented();record=m['edition'].split('[',1)[1].split('];',1)[0];other=record.replace('AMDT 1-32','AMDT 2-32');m['edition']=m['edition'].replace(record,','.join([record]+[other]*(N.MAX_EDITIONS-1)));self.assertEqual(R.identify(m,p)['latest']['date'],'2032-01-22');m['edition']=m['edition'].replace('];',','+other+'];')
  with self.assertRaises(Refusal):R.identify(m,p)
  m,p=invented();m['edition']=m['edition'].replace(record,record+','+record)
  with self.assertRaises(Refusal):R.identify(m,p)
 def test_bad_point_row_is_counted(self):
  m,p=invented();m['points']=m['points'].replace('</table>',row(['UNKNOWN POINT ROW'])+'</table>');self.assertGreater(R.read(m,p)['stats']['unread'],0)
 def test_no_io_no_previous_output_no_base_and_deterministic(self):
  m,p=invented();inputs=copy.deepcopy((m,p));expected=json.dumps(R.read(m,p),sort_keys=True,allow_nan=False)
  with tempfile.TemporaryDirectory() as name:
   previous=os.getcwd()
   try:
    os.chdir(name)
    for present in (False,True):
     if present:
      for f in ('previous.geojson','data/proc/index.json','data/sia/base/points.json'):
       q=pathlib.Path(f);q.parent.mkdir(parents=True,exist_ok=True);q.write_text('{}')
     with patch.object(builtins,'open',side_effect=AssertionError('IO')),patch.object(io,'open',side_effect=AssertionError('IO')):self.assertEqual(json.dumps(R.read(m,p),sort_keys=True,allow_nan=False),expected)
   finally:os.chdir(previous)
  self.assertEqual((m,p),inputs)

if __name__=='__main__':unittest.main()
