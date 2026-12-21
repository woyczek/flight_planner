"""Independent fabricated numeric-title Annex cases; no original excerpt."""
import builtins,copy,io,json,os,pathlib,sys,tempfile,unittest
from html import escape
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools')]
from aip.readers import annex_package as R
from aip.common import Refusal

def row(values,kind,spans=None):return '<tr class="Table-row-type-'+str(kind)+'">'+''.join('<td'+(' colspan="'+str(spans[i])+'"' if spans else '')+'>'+escape(v)+'</td>' for i,v in enumerate(values))+'</tr>'
HEADER=row(['(RNP / RNAV)','MAG TRACK ⇓ ⇑','DIST','UPPER LIMITS LOWER LIMITS','DIRECTION OF CRUISING LEVELS','Controlling unit'],3,[2,1,1,1,2,1])
def invented(flow='FB'):
 p={'country':'Invented Coast','publisher':'Invented AIS','layout':{'parts':['3.1','3.2'],'bounds':[0,30,60,100],'headingRow':1,'inline':False,'trueTracks':False,'directionMode':'series-by-direction','directionLabels':['F','B'],'directionColumns':[4,5],'coverStyle':'gen-amendment','routeLayout':'mixed-enroute','datum':'WGS84','datumRef':'GEN 2.1','blockSeparators':True,'routeTitles':'numeric-suffix','pointNames':'spaced-code-boundary'}}
 fixes=[('ZALPA','090000N 0800000E'),('ZBRAV','090100N 0800000E'),('ZCHAR','090200N 0800000E')]
 def doc(title,body):return '<head><meta name="EM.authorityCountry" content="ZZ"/><meta name="EM.effectiveDateStart" content="2032-01-22"/><meta name="EM.number" content="01"/><meta name="EM.year" content="32"/></head><body><h2>'+title+'</h2>'+body+'</body>'
 routes=[]
 for conventional in (True,False):
  table=('<table class="ENR-table">'+('' if conventional else HEADER)+row(['Z902' if conventional else 'Z901 10',''],1))
  for i,(name,xy) in enumerate(fixes):
   table+=row(['▲','Invented beacon ( '+name+' )' if i==0 else name,xy,'Invented waypoint auxiliary','Invented point remark'],2)
   if i<2:table+=row(['','000° 180°','1.0 NM']+(['','FL 400 FL 150','','10'] if conventional else ['FL 400 FL 150'])+['Odd' if 'F' in flow else '', 'Even' if 'B' in flow else '', 'Invented control'],3,[2]+[1]*(9 if conventional else 6))
  routes.append(doc('ENR 3.1' if conventional else 'ENR 3.2',table+'</table>'))
 m={'cover':'<p>Invented Coast Effective date: 22 JAN 2032</p>','gen':doc('GEN 0.1','<p>Invented AIS</p>'),'datum':doc('GEN 2.1','<p>All published geographical coordinates indicating latitude and longitude are expressed in terms of the World Geodetic System — 1984 (WGS-84) geodetic reference datum.</p>'),'points':doc('ENR 4.4','<table class="ENR-table">'+''.join(row([a,b,'Z901, Z902','Invented note'],2) for a,b in fixes)+'</table>'),'routes':routes}
 return m,p

class NumericTitles(unittest.TestCase):
 def test_two_layouts_both_directions_source_cells_and_positions(self):
  for flow in ('F','B','FB'):
   m,p=invented(flow);f=R.read(m,p);self.assertEqual((len(f['points']),len(f['segments'])),(3,4));self.assertEqual({s['dir'] for s in f['segments']},{flow});self.assertTrue(all((s['lower'],s['upper'])==(15000,40000) for s in f['segments']));self.assertEqual([(p['lat'],p['lon']) for p in f['points']],[(9.,80.),(9.016667,80.),(9.033333,80.)]);self.assertEqual(set(f),{'points','segments','extra','stats'});self.assertTrue(all(type(v)is int for v in f['stats'].values()))
   source=next(s['annexSource'] for s in f['segments'] if s['route']=='Z901');self.assertEqual((source['memberIndex'],source['tableIndex'],source['rowIndex']),(1,0,3));self.assertEqual(source['routeHeading'],'Z901 10');self.assertEqual(source['pointRows'][0]['rowIndex'],2);self.assertEqual(source['pointRows'][0]['rawCells'][3],'Invented waypoint auxiliary');self.assertNotIn('page',source)
 def test_existing_default_does_not_opt_in_or_load_later_headers(self):
  m,p=invented();p['layout'].pop('routeTitles');self.assertFalse(any(s['route']=='Z901' for s in R.read(m,p)['segments']))
  m,p=invented();m['routes'][1]=m['routes'][1].replace(HEADER,'').replace('</table>',HEADER+'</table>');self.assertFalse(any(s['route']=='Z901' for s in R.read(m,p)['segments']))
 def test_unknown_title_suffix_or_header_does_not_relabel_rows(self):
  for old,new in [('Z901 10','Z901 10X'),('Z901 10','Z901 0'),('Z901 10','Z901 100'),('UPPER LIMITS LOWER LIMITS','Unknown columns'),('colspan="2"','colspan="3"')]:
   m,p=invented();m['routes'][1]=m['routes'][1].replace(old,new,1);self.assertFalse(any(s['route']=='Z901' for s in R.read(m,p)['segments']))
 def test_spaced_point_code_is_closed_and_own_distance_still_required(self):
  for old,new in [('( ZALPA )','( ZALPA ZBRAV )'),('090100N','099900N'),('1.0 NM','90.0 NM'),('1.0 NM','1.0')]:
   m,p=invented();m['routes']=[s.replace(old,new) for s in m['routes']];f=R.read(m,p);self.assertLess(len(f['segments']),4);self.assertGreater(f['stats']['unread'],0)
 def test_wrong_gen_or_foreign_datum_refuses(self):
  for key,old,new in [('gen','2032-01-22','2032-01-23'),('datum','WGS-84','ED50')]:
   m,p=invented();m[key]=m[key].replace(old,new)
   with self.assertRaises(Refusal):R.read(m,p)
 def test_cell_and_result_exact_limits_then_next(self):
  from aip import scoped_annex as S
  for n in (S.MAX_CELL,S.MAX_CELL+1):
   m,p=invented();m['points']=m['points'].replace('Invented note','x'*n)
   if n==S.MAX_CELL:self.assertEqual(len(R.read(m,p)['points']),3)
   else:
    with self.assertRaises(Refusal):R.read(m,p)
  m,p=invented();f=R.read(m,p);n=len(json.dumps(f,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(R,'MAX_MIXED_JSON',n):self.assertEqual(R.read(m,p),f)
  with patch.object(R,'MAX_MIXED_JSON',n-1):
   with self.assertRaises(Refusal):R.read(m,p)
 def test_candidate_own_declaration_on_invented_coordinates(self):
  from aip import schema,sources
  root=pathlib.Path(__file__).resolve().parents[1];p=json.loads((root/'docs/technique/EAIP_SRILANKA_PROFILE_CANDIDATE.json').read_text());m,_=invented();m={k:([s.replace('Invented Coast',p['country']).replace('Invented AIS',p['publisher']) for s in v] if isinstance(v,list) else v.replace('Invented Coast',p['country']).replace('Invented AIS',p['publisher'])) for k,v in m.items()};self.assertEqual(len(R.read(m,p)['segments']),4);self.assertNotIn(p['id'],sources.load());self.assertEqual(schema.errors(p,json.loads((root/'frame/aerodb/sources/schema.json').read_text())),['$.cases: number of items'])
 def test_no_io_no_base_no_previous_output_and_repeated_result(self):
  m,p=invented();before=copy.deepcopy((m,p));encode=lambda:json.dumps(R.read(m,p),sort_keys=True,allow_nan=False);expected=encode()
  with tempfile.TemporaryDirectory() as name:
   cwd=os.getcwd()
   try:
    os.chdir(name)
    for present in (False,True):
     if present:
      for name in ('previous.geojson','data/proc/index.json','data/sia/base/points.json'):
       f=pathlib.Path(name);f.parent.mkdir(parents=True,exist_ok=True);f.write_text('{}')
     with patch.object(builtins,'open',side_effect=AssertionError('IO')),patch.object(io,'open',side_effect=AssertionError('IO')):self.assertEqual(encode(),expected)
   finally:os.chdir(cwd)
  self.assertEqual((m,p),before)
if __name__=='__main__':unittest.main()
