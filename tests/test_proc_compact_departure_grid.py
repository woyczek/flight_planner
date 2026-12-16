"""Invented compact departure grids: reuse, both senses, source and boundary guards."""
import builtins,copy,io,json,os,pathlib,sys,tempfile,unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_compact_departure_grid as R
FIXTURE=ROOT/'tests/fixtures/procedure_authors/compact_departure_grid/departure.json'

def source():
 d=json.loads(FIXTURE.read_text(encoding='utf-8'));d['reference']={k:v.encode() for k,v in d['reference'].items()};return d

def table(rows,y=100,step=5):
 n=len(rows[0]);w=560/n
 return {'bbox':[20,y,580,y+len(rows)*step],'rows':rows,'boxes':[[[20,y+i*step,580,y+(i+1)*step] if j==0 and all(v is None for v in row[1:]) else [20+j*w,y+i*step,20+(j+1)*w,y+(i+1)*step] if v is not None else None for j,v in enumerate(row)] for i,row in enumerate(rows)]}

def route_source(n=1,legs=2):
 d=source();rows=[list(R.HEAD)]
 for i in range(n):
  rows.append([f'Z{i:04d} 2C']+[None]*9)
  for j in range(legs):rows.append([f'{10*(j+1):03d}','CF' if j==0 else 'TF','ZALFA' if j==0 else 'ZBRAV','N','090','6.0','-','+FL090','-','RNAV 1'])
 d['pages'][0]['height']=4000;d['pages'][0]['tables'][0]=table(rows);return d

class CompactDeparture(unittest.TestCase):
 def test_exact_contract_source_identity_positions_and_units(self):
  d=source();saved=copy.deepcopy(d);r=R.read(**d);self.assertEqual(d,saved);self.assertEqual(set(r),{'kind','tables','warnings','source'});t=r['tables'][0]
  self.assertEqual(t['source'],{'sha256':'a'*64,'page':2,'cycle':'2030-01-10'});self.assertEqual(t['reader'],R.READER);self.assertEqual(t['icao'],'ZZZZ');self.assertEqual(t['runways'],['09']);self.assertEqual(t['name'],'ZEDAA 2C');self.assertEqual(t['status'],'doubt');self.assertEqual(t['doubt'],'unread')
  self.assertEqual([(x['lat'],x['lon']) for x in t['legs']],[(0,30),(0,30.1)]);self.assertEqual(t['legs'][0]['alt'],{'type':'min','ft':6400});self.assertEqual(t['legs'][1]['alt'],{'type':'min','ft':9000});self.assertFalse(any('seq' in x for x in t['legs']))
  self.assertEqual(t['legs'][0]['sourceCells'][4]['box'],d['pages'][0]['tables'][0]['boxes'][2][4]);self.assertEqual(len(t['legs'][0]['sourceCells']),10);self.assertEqual(len(r['source']['references'][2]['sources']),2)
 def test_both_directions_and_four_hemisphere_positions(self):
  for ns,ew in [('N','E'),('S','E'),('N','W'),('S','W')]:
   d=source();rows=d['pages'][0]['tables'][1]['rows'];rows[1][1]=f'100000{ns} 0300000{ew}';rows[2][1]=f'100600{ns} 0300000{ew}'
   t=R.read(**d)['tables'][0];self.assertEqual(t['legs'][0]['lat'],10 if ns=='N' else -10);self.assertEqual(t['legs'][1]['lat'],10.1 if ns=='N' else -10.1);self.assertEqual(t['legs'][0]['lon'],30 if ew=='E' else -30)
   self.assertTrue(all(x['true'] is None for x in t['legs']))
 def test_unsigned_altitude_unknown_warned_and_speed_not_truncated(self):
  d=source();row=d['pages'][0]['tables'][0]['rows'][2];row[7]='5000';row[8]='210.5';r=R.read(**d);self.assertIsNone(r['tables'][0]['legs'][0]['alt']);self.assertEqual(r['tables'][0]['legs'][0]['kt'],210.5);self.assertTrue(any('unread-alt' in w for w in r['warnings']))
 def test_unqualified_feet_does_not_hide_explicit_flight_level(self):
  d=source();d['reference']['datum']=d['reference']['datum'].replace(b'Feet and Flight Levels',b'Unknown');t=R.read(**d)['tables'][0];self.assertIsNone(t['legs'][0]['alt']);self.assertEqual(t['legs'][1]['alt']['ft'],9000)
 def test_without_reference_raw_positions_remain_unknown(self):
  d=source();d['reference']=None;r=R.read(**d);self.assertTrue(all(x['lat'] is None for x in r['tables'][0]['legs']));self.assertEqual(r['source']['coordinateRows'][0]['position']['lon'],30);self.assertIn('coordinate-datum',r['tables'][0]['partial']['unread'])
 def test_reference_identity_date_datum_and_encoding_refuse(self):
  for role,before,after in [('gen',b'INVENTED PUBLISHER',b'OTHER'),('datum',b'content="ZZ"',b'content="XY"'),('datum',b'WGS84',b'ED50'),('gen',b'2030-02-07',b'2029-01-01'),('gen',b'2030-02-07',b'2030-13-45')]:
   d=source();d['reference'][role]=d['reference'][role].replace(before,after)
   with self.assertRaises(ValueError):R.read(**d)
  d=source();d['reference']['datum']=b'\xff'
  with self.assertRaises(ValueError):R.read(**d)
 def test_foreign_datum_on_chart_refuses_even_with_reference(self):
  d=source();d['pages'][0]['context'].append({'text':'Datum: ED50','box':[20,50,580,58]})
  with self.assertRaises(ValueError):R.read(**d)
 def test_ca_and_df_preserve_unlocated_and_unqualified_paths(self):
  d=source();row=d['pages'][0]['tables'][0]['rows'][2];row[1:6]=['CA','-','-','090','-'];r=R.read(**d);leg=r['tables'][0]['legs'][0];self.assertIsNone(leg['id']);self.assertIsNone(leg['lat']);self.assertTrue(leg['gapBefore']);self.assertIn('path-geometry',r['tables'][0]['partial']['unread'])
  d=source();d['pages'][0]['tables'][0]['rows'][3][1]='DF';self.assertTrue(R.read(**d)['tables'][0]['legs'][1]['gapBefore'])
 def test_missing_coordinate_never_borrows_another_page(self):
  d=source();d['pages'].append(copy.deepcopy(d['pages'][0]));d['pages'][1]['page']=3;d['pages'][1]['tables']=d['pages'][1]['tables'][1:];rows=d['pages'][0]['tables'][1]['rows'];d['pages'][0]['tables'][1]=table(rows[:2],250);r=R.read(**d);self.assertIsNone(r['tables'][0]['legs'][1]['lat']);self.assertTrue(any('position-unread' in w for w in r['warnings']))
 def test_bad_conflicting_and_later_valid_point_cannot_restore_position(self):
  for coord in ('000000N 0310000E','006000N 0300000E'):
   d=source();rows=d['pages'][0]['tables'][1]['rows'];rows+=[['ZALFA',coord],['ZALFA','000000N 0300000E']];d['pages'][0]['tables'][1]=table(rows,250);r=R.read(**d);self.assertIsNone(r['tables'][0]['legs'][0]['lat']);self.assertEqual(len(r['source']['coordinateRows']),4)
 def test_unknown_merged_title_refuses_previous_route_not_truncated_success(self):
  d=source();rows=d['pages'][0]['tables'][0]['rows'];rows.insert(3,['Remark']+[None]*9);d['pages'][0]['tables'][0]=table(rows);r=R.read(**d);self.assertEqual(r['tables'],[]);self.assertEqual(r['refused'],['ZEDAA 2C']);self.assertEqual(r['source']['unreadTables'][0]['reason'],'unknown-title')
 def test_bad_sequence_missing_cell_or_unknown_terminator_refuses(self):
  for col,value in [(0,'030'),(1,'RF'),(2,'BROKEN NAME')]:
   d=source();rows=d['pages'][0]['tables'][0]['rows'];rows[3][col]=value
   r=R.read(**d);self.assertEqual(r.get('refused'),['ZEDAA 2C'])
  d=source();d['pages'][0]['tables'][0]['rows'][3][3]=None;d['pages'][0]['tables'][0]['boxes'][3][3]=None
  with self.assertRaises(ValueError):R.read(**d)
 def test_duplicate_route_names_all_refuse(self):
  d=route_source(2);d['pages'][0]['tables'][0]['rows'][4][0]='Z0000 2C';r=R.read(**d);self.assertEqual(r['tables'],[]);self.assertEqual(r['refused'],['Z0000 2C'])
 def test_unknown_grid_is_retained_and_accounted(self):
  d=source();d['pages'][0]['tables'].append(table([['Unrecognised chart note']],350));r=R.read(**d);self.assertEqual(len(r['tables']),1);self.assertEqual(r['source']['unreadTables'][0]['reason'],'unsupported-grid')
 def test_sha_and_source_owner_ambiguity_refuse(self):
  for sha in ('A'*64,'bad','a'*63):
   d=source();d['sha256']=sha
   with self.assertRaises(ValueError):R.read(**d)
  d=source();d['pages'][0]['context'].append({'text':'YYYY AD 2.24','box':[20,55,580,63]})
  with self.assertRaises(ValueError):R.read(**d)
 def test_exact_128_routes_and_one_more(self):
  self.assertEqual(len(R.read(**route_source(128))['tables']),128)
  with self.assertRaises(ValueError):R.read(**route_source(129))
 def test_exact_256_legs_and_one_more(self):
  self.assertEqual(len(R.read(**route_source(legs=256))['tables'][0]['legs']),256)
  with self.assertRaises(ValueError):R.read(**route_source(legs=257))
 def test_exact_eight_pages_and_one_more(self):
  d=source();d['pages']*=8;d['pages']=[copy.deepcopy(p) for p in d['pages']]
  for i,p in enumerate(d['pages']):p['page']=i+1;p['tables'][0]['rows'][1][0]=f'Z{i:04d} 2C'
  self.assertEqual(len(R.read(**d)['tables']),8);d['pages'].append(copy.deepcopy(d['pages'][0]));d['pages'][-1]['page']=9
  with self.assertRaises(ValueError):R.read(**d)
 def test_physical_pdf_page_2000_and_one_more(self):
  d=source();d['pages'][0]['page']=2000;self.assertEqual(R.read(**d)['tables'][0]['source']['page'],2000);d['pages'][0]['page']=2001
  with self.assertRaises(ValueError):R.read(**d)
 def test_exact_reference_byte_bound_and_one_more(self):
  d=source();d['reference']['gen']+=b' '*(2000000-len(d['reference']['gen']));R.read(**d);d['reference']['gen']+=b' '
  with self.assertRaises(ValueError):R.read(**d)
 def test_exact_json_input_bound_and_one_more(self):
  d=source();context=d['pages'][0]['context']
  while len(R.dump(d['pages']))<R.MAX_INPUT:
   remain=R.MAX_INPUT-len(R.dump(d['pages']))
   empty={'text':'','box':[20,650,580,658]};cost=len(R.dump(empty))+1
   if remain<=cost:context[-1]['text']+=' '*remain;break
   context.append(empty);empty['text']=' '*min(4000,remain-cost)
  self.assertEqual(len(R.dump(d['pages'])),R.MAX_INPUT);self.assertEqual(len(R.read(**d)['tables']),1);context[-1]['text']+=' '
  with self.assertRaises(ValueError):R.read(**d)
 def test_exact_64_tables_and_one_more(self):
  d=source();d['pages'][0]['tables'] += [table([['Note']],400) for _ in range(62)];self.assertEqual(len(R.read(**d)['tables']),1);d['pages'][0]['tables'].append(table([['Note']],400))
  with self.assertRaises(ValueError):R.read(**d)
 def test_exact_4096_rows_and_one_more(self):
  d=source();p=d['pages'][0];p['height']=4000;p['tables'] += [table([['Note']]*2044,350,.5),table([['Note']]*2045,350,.5)]
  self.assertEqual(sum(len(t['rows']) for t in p['tables']),R.MAX_ROWS);self.assertEqual(len(R.read(**d)['tables']),1);p['tables'].append(table([['Note']],350,.5))
  with self.assertRaises(ValueError):R.read(**d)
 def test_exact_8192_cells_and_one_more(self):
  d=source();p=d['pages'][0];p['tables'] += [table([['x']*32]*254,350,.5),table([['x']*18],350)]
  self.assertEqual(sum(sum(map(len,t['rows'])) for t in p['tables']),R.MAX_CELLS);self.assertEqual(len(R.read(**d)['tables']),1);p['tables'].append(table([['x']],350))
  with self.assertRaises(ValueError):R.read(**d)
 def test_reference_publisher_is_not_a_substring_alias(self):
  d=source();d['reference']['gen']=d['reference']['gen'].replace(b'INVENTED PUBLISHER',b'OTHERINVENTED PUBLISHER')
  with self.assertRaises(ValueError):R.read(**d)
 def test_source_cycle_is_not_from_clock_or_reference(self):
  d=source();d['reference']=None;d['pages'][0]['context']=[c for c in d['pages'][0]['context'] if '10 JAN' not in c['text']];t=R.read(**d)['tables'][0];self.assertIsNone(t['source']['cycle']);self.assertIn('source-cycle',t['partial']['unread'])

 def test_replay_old_output_and_base_independence(self):
  d=source();expected=R.dump(R.read(**d));saved=copy.deepcopy(d)
  with tempfile.TemporaryDirectory() as folder:
   old=os.getcwd()
   try:
    os.chdir(folder)
    for name in ('previous.json','data/proc/2030-01-10/ZZZZ.json','data/sia/base/aerodromes.json'):
     p=pathlib.Path(name);p.parent.mkdir(parents=True,exist_ok=True);p.write_text('{"poison":true}')
    with patch.object(builtins,'open',side_effect=AssertionError('reader IO')),patch.object(io,'open',side_effect=AssertionError('reader IO')):
     self.assertEqual(R.dump(R.read(**d)),expected);self.assertEqual(R.dump(R.read(**d)),expected)
   finally:os.chdir(old)
  self.assertEqual(d,saved)

if __name__=='__main__':unittest.main()
