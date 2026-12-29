"""Invented merged native grids; no published page or workstation counts."""
import builtins,copy,io,json,os,pathlib,sys,tempfile,unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
import proc_inline_native_grid as R
from test_choice_html_reuse import invented
from test_proc_compact_departure_grid import table as ordinary


def grid(rows,spans):
 step=3;w=560/11;boxes=[]
 for ri,row in enumerate(rows):
  line=[]
  for ci,value in enumerate(row):
   down,across=spans.get((ri,ci),(1,1));line.append([20+ci*w,100+ri*step,20+(ci+across)*w,100+(ri+down)*step]if value is not None else None)
  boxes.append(line)
 return {'bbox':[20,100,580,100+len(rows)*step],'rows':rows,'boxes':boxes}


def source(kind='SID',routes=1,legs=2):
 m,p=invented(False);p['chartCountry']='ARCADIA';ref={'gen':m['gen'].encode(),'datum':m['datum'].encode()}
 rows=[['Procedure Coding Table']+[None]*10,list(R.TOP),list(R.SUB)];spans={(0,0):(1,11),(1,0):(2,1),(1,1):(1,3),(1,4):(2,1),(1,5):(2,1),(1,6):(2,1),(1,7):(1,2),(1,9):(2,1),(1,10):(2,1)}
 for n in range(routes):
  rows.append(['INVENTED1A (INVENTED ROUTE)']+[None]*10)
  # The source grammar has a letter-only route base: vary a bounded alphabetic name.
  name='Z'+''.join(chr(65+(n//(26**i))%26)for i in range(3));rows[-1][0]=name+'1A (INVENTED ROUTE)';spans[len(rows)-1,0]=(1,11)
  for j in range(legs):
   first=j==0;term=('IF'if kind=='STAR'else'CF')if first else'TF';point='ZALFA'if j%2==0 else'ZBRAV';coord='000000N 0300000E'if j%2==0 else'000000N 0300600E';rows.append([term,point,'N',coord,'-'if term=='IF'else'090 (090.0)','-'if term=='IF'else'6.0','-','+6400'if first else'+FL090','-210','RNAV 1'if first else None,'Invented condition'if first else None])
   if first:spans[len(rows)-1,9]=(legs,1);spans[len(rows)-1,10]=(legs,1)
 page={'schema':1,'page':2,'width':600,'height':4000,'tables':[grid(rows,spans)],'context':[{'text':'AD 2 ZZZZ 5-1-2 AIP ARCADIA','box':[20,10,580,20]},{'text':'STANDARD '+('DEPARTURE'if kind=='SID'else'ARRIVAL')+' CHART FIELD (ZZZZ) INSTRUMENT ('+kind+') RNAV RWY 09, RWY 27','box':[20,35,580,45]},{'text':'22 JAN 2032','box':[20,3900,180,3910]}]}
 return {'pages':[page],'sha256':'a'*64,'profile':p,'reference':ref}

class InlineNative(unittest.TestCase):
 def test_sid_and_star_exact_contract_positions_constraints_and_merged_origins(self):
  for kind in ('SID','STAR'):
   d=source(kind);saved=copy.deepcopy(d);r=R.read(**d);self.assertEqual(d,saved);self.assertEqual(set(r),{'kind','tables','warnings','source'});t=r['tables'][0];self.assertEqual(t['kind'],kind);self.assertEqual(t['source']['page'],2);self.assertEqual(t['source']['cycle'],'2032-01-22');self.assertEqual(t['runways'],['09','27']);self.assertEqual([(v['lat'],v['lon'])for v in t['legs']],[(0,30),(0,30.1)]);self.assertEqual(t['legs'][0]['alt'],{'type':'min','ft':6400});self.assertEqual(t['legs'][1]['alt'],{'type':'min','ft':9000});self.assertEqual(t['legs'][1]['kt'],210);self.assertEqual(t['legs'][1]['sourceCells'][9]['row'],4);self.assertEqual(t['legs'][1]['sourceCells'][9]['text'],'RNAV 1');self.assertEqual(t['chart_data']['geometry']['failed'],0);self.assertEqual(t['status'],'doubt')
 def test_printed_chart_datum_cannot_be_overridden_by_gen(self):
  for value in ('Datum: ED50','Datum: LOCAL','Datum ED50 WGS84'):
   d=source();d['pages'][0]['context'].append({'text':value,'box':[20,3800,580,3810]})
   with self.assertRaises(ValueError):R.read(**d)
  d=source();d['pages'][0]['context'].append({'text':'Datum: WGS84','box':[20,3800,580,3810]});self.assertEqual(R.read(**d)['tables'][0]['legs'][0]['lon'],30)
 def test_runtime_distribution_contains_new_module_and_shared_kernels(self):
  import publish_dist
  for name in ('proc_inline_native_grid.py','proc_tabular_coding_grid.py','proc_native_grid.py','proc_reader_contract.py'):self.assertIn(name,publish_dist.TOOLS)
 def test_country_candidate_on_own_invented_sid_and_star(self):
  p=json.loads((ROOT/'docs/technique/EAIP_MOLDOVA_PROCEDURE_CANDIDATE.json').read_text())
  for kind in ('SID','STAR'):
   d=source(kind);old=d['profile'];d['profile']=p
   for role,b in d['reference'].items():d['reference'][role]=b.replace(old['country'].encode(),p['country'].encode()).replace(old['publisher'].encode(),p['publisher'].encode())
   for word in d['pages'][0]['context']:word['text']=word['text'].replace('AIP ARCADIA','AIP '+p['chartCountry'])
   t=R.read(**d)['tables'][0];self.assertEqual(t['legs'][0]['lon'],30);self.assertEqual(t['kind'],kind)
 def test_nav_rowspan_cannot_escape_own_route(self):
  d=source(routes=2);t=d['pages'][0]['tables'][0];t['boxes'][4][9][3]=t['boxes'][7][0][3]
  with self.assertRaises(ValueError):R.read(**d)
 def test_both_directions_and_four_quadrants_are_coherent(self):
  for ns,ew in [('N','E'),('S','E'),('N','W'),('S','W')]:
   d=source();rows=d['pages'][0]['tables'][0]['rows'];rows[4][3]=f'100000{ns} 0300000{ew}';rows[5][3]=f'100600{ns} 0300000{ew}';rows[5][4]='000 (000.0)'if ns=='N'else'180 (180.0)';t=R.read(**d)['tables'][0];self.assertEqual(t['legs'][0]['lat'],10 if ns=='N'else-10);self.assertEqual(t['legs'][0]['lon'],30 if ew=='E'else-30);self.assertEqual(t['chart_data']['geometry']['failed'],0)
 def test_unknown_altitude_speed_and_course_warn_without_dropping_point(self):
  for col,value,key in [(7,'5000','alt'),(8,'210','kt'),(4,'UNKNOWN','true')]:
   d=source();d['pages'][0]['tables'][0]['rows'][5][col]=value;r=R.read(**d);self.assertIsNone(r['tables'][0]['legs'][1][key]);self.assertEqual(r['tables'][0]['legs'][1]['lat'],0);self.assertIn('cells',r['tables'][0]['partial']['unread']);self.assertTrue(r['warnings'])
 def test_unknown_path_refuses_route_and_direct_preserves_gap(self):
  d=source();d['pages'][0]['tables'][0]['rows'][5][0]='RF';r=R.read(**d);self.assertEqual(r['tables'],[]);self.assertEqual(len(r['refused']),1)
  d=source();d['pages'][0]['tables'][0]['rows'][5][0]='DF';t=R.read(**d)['tables'][0];self.assertTrue(t['legs'][1]['gapBefore']);self.assertIn('path-geometry',t['partial']['unread'])
 def test_reference_absent_foreign_datum_wrong_owner_or_date(self):
  d=source();d['reference']=None;t=R.read(**d)['tables'][0];self.assertTrue(all(v['lat']is None for v in t['legs']));self.assertIn('coordinate-datum',t['partial']['unread'])
  for role,old,new in [('datum',b'WGS84',b'ED50'),('gen',b'Fixture AIS',b'Other AIS'),('gen',b'2032-01-22',b'2031-01-01')]:
   d=source();d['reference'][role]=d['reference'][role].replace(old,new)
   with self.assertRaises(ValueError):R.read(**d)
 def test_invalid_or_conflicting_positions_are_sticky(self):
  d=source(routes=2);rows=d['pages'][0]['tables'][0]['rows'];rows[7][3]='006100N 0300000E';r=R.read(**d);self.assertTrue(all(v['lat']is None for t in r['tables']for v in t['legs']if v['id']=='ZALFA'))
 def test_unknown_merged_title_does_not_make_previous_route_complete(self):
  d=source(routes=2);d['pages'][0]['tables'][0]['rows'][6][0]='Unrecognized branch';r=R.read(**d);self.assertEqual(r['tables'],[]);self.assertTrue(r['refused']);self.assertEqual(r['source']['unreadTables'][0]['reason'],'unknown-title')
 def test_header_damage_country_icao_and_missing_runway_refuse(self):
  for old,new in [('ARCADIA','OTHERLAND'),('(ZZZZ)','(YYYY)'),('RWY 09, RWY 27','RWY UNKNOWN')]:
   d=source();d['pages'][0]['context']=[{**w,'text':w['text'].replace(old,new)}for w in d['pages'][0]['context']]
   with self.assertRaises(ValueError):R.read(**d)
  d=source();d['pages'][0]['tables'][0]['rows'][1][5]='Dist (KM)'
  with self.assertRaises(ValueError):R.read(**d)
 def test_duplicate_route_names_all_refuse(self):
  d=source(routes=2);rows=d['pages'][0]['tables'][0]['rows'];rows[6][0]=rows[3][0];r=R.read(**d);self.assertEqual(r['tables'],[]);self.assertEqual(len(r['refused']),1)
 def test_exact_128_routes_and_next_refused(self):
  self.assertEqual(len(R.read(**source(routes=128))['tables']),128)
  with self.assertRaises(ValueError):R.read(**source(routes=129))
 def test_exact_256_legs_and_next_refused(self):
  self.assertEqual(len(R.read(**source(legs=256))['tables'][0]['legs']),256)
  with self.assertRaises(ValueError):R.read(**source(legs=257))
 def test_exact_eight_pages_and_ninth_refused(self):
  d=source();page=d['pages'][0];d['pages']=[]
  for i in range(8):
   p=copy.deepcopy(page);p['page']=i+1;p['tables'][0]['rows'][3][0]='Z'+chr(65+i)+'1A (INVENTED ROUTE)';d['pages'].append(p)
  self.assertEqual(len(R.read(**d)['tables']),8);d['pages'].append(copy.deepcopy(page));d['pages'][-1]['page']=9
  with self.assertRaises(ValueError):R.read(**d)
 def test_physical_2000_and_next_refused(self):
  d=source();d['pages'][0]['page']=2000;self.assertEqual(R.read(**d)['tables'][0]['source']['page'],2000);d['pages'][0]['page']=2001
  with self.assertRaises(ValueError):R.read(**d)
 def test_reference_exact_two_million_bytes_and_next_refused(self):
  d=source();d['reference']['gen']+=b' '*(2000000-len(d['reference']['gen']));R.read(**d);d['reference']['gen']+=b' '
  with self.assertRaises(ValueError):R.read(**d)
 def test_serialized_output_at_limit_and_one_under(self):
  d=source();expected=R.read(**d);from proc_reader_contract import dump
  size=len(dump(expected))
  with patch.object(R,'MAX_OUTPUT',size):self.assertEqual(len(dump(R.read(**d))),size)
  with patch.object(R,'MAX_OUTPUT',size-1):
   with self.assertRaises(ValueError):R.read(**d)
 def test_malformed_sha_and_profile_refuse(self):
  for key,value in [('sha256','A'*64),('profile',None)]:
   d=source();d[key]=value
   with self.assertRaises(ValueError):R.read(**d)
 def test_old_output_base_and_pure_replay_independence(self):
  d=source();saved=copy.deepcopy(d);expected=R.read(**d)
  with tempfile.TemporaryDirectory()as folder:
   old=os.getcwd()
   try:
    os.chdir(folder);p=pathlib.Path('data/proc/old.json');p.parent.mkdir(parents=True);p.write_text('poison')
    with patch.object(builtins,'open',side_effect=AssertionError('IO')),patch.object(io,'open',side_effect=AssertionError('IO')):self.assertEqual(R.read(**d),expected);self.assertEqual(R.read(**d),expected)
   finally:os.chdir(old)
  self.assertEqual(d,saved)

if __name__=='__main__':unittest.main()
