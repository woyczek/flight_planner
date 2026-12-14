"""Invented eleven-column SID/STAR grids: source scopes, positions and limits."""
import copy,json,pathlib,sys,tempfile,os,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
import proc_serial_coding_grid as R
FIXTURE=pathlib.Path(__file__).parent/'fixtures/procedure_authors/serial_coding_grid/serial.json'
def source():return json.loads(FIXTURE.read_text(encoding='utf-8'))
def read(d):return R.read(**d)
def table(rows,y=120,step=5):
 n=len(rows[0]);w=550/n;boxes=[]
 for i,row in enumerate(rows):
  boxes.append([[20,y+i*step,570,y+(i+1)*step] if j==0 and all(v is None for v in row[1:]) else [20+j*w,y+i*step,20+(j+1)*w,y+(i+1)*step] if v is not None else None for j,v in enumerate(row)])
 return {'bbox':[20,y,570,y+len(rows)*step],'rows':rows,'boxes':boxes}
def routes(n,legs=2):
 d=source();template=d['pages'][0]['tables'][1]['rows'];rows=[]
 for i in range(n):
  rows += [[f'Z{i:04d} 2C']+[None]*10,copy.deepcopy(template[1])]
  for j in range(legs):rows.append([f'{j+1:03d}',*copy.deepcopy(template[2 if j==0 else 3][1:])])
 d['pages'][0]['height']=4000;d['pages'][0]['tables'][1]=table(rows);return d

class SerialGrid(unittest.TestCase):
 def test_same_family_reads_sid_and_star_with_positions_and_shared_geometry(self):
  outputs=[]
  for kind in ('SID','STAR'):
   d=source()
   if kind=='SID':
    for p in d['pages']:p['tables'][0]['rows'][0][0]=p['tables'][0]['rows'][0][0].replace('ARRIVAL','DEPARTURE').replace('(STAR)','(SID)')
   saved=copy.deepcopy(d);r=read(d);self.assertEqual(d,saved);self.assertEqual(set(r),{'kind','tables','warnings','source'});self.assertEqual(r['kind'],kind);self.assertEqual(len(r['tables']),1);t=r['tables'][0];self.assertEqual(t['source'],{'sha256':'a'*64,'page':2,'cycle':'2030-02-07'});self.assertEqual(t['reader'],R.READER);self.assertEqual(t['runways'],['09']);self.assertEqual(t['icao'],'ZZZZ');self.assertEqual(set(r['source']),{'sha256','pages','reader','coordinateRows','unreadTables'});self.assertEqual(set(t),{'title','name','kind','icao','runways','transition','legs','status','doubt','reader','source','partial','chart_data'});self.assertEqual(set(t['legs'][0]),{'id','leg','lat','lon','alt','kt','speed','crs','true','nm','over','turn','magneticVariation','magneticVariationMagnitude','navigationSpecification','sourceCells','coordinateEvidence'});self.assertEqual([p['lat'] for p in t['legs']],[0,0]);self.assertEqual([p['lon'] for p in t['legs']],[30,30.1]);self.assertEqual(t['chart_data']['geometry']['failed'],0);self.assertEqual(len(t['chart_data']['geometry']['checks']),1);outputs.append(t['legs'])
  self.assertEqual(*outputs)
 def test_source_cells_and_coordinate_appendix_keep_physical_positions(self):
  d=source();t=read(d)['tables'][0];leg=t['legs'][1];self.assertEqual(len(leg['sourceCells']),11);self.assertEqual(leg['sourceCells'][4]['box'],d['pages'][0]['tables'][1]['boxes'][3][4]);self.assertEqual(leg['sourceCells'][4]['page'],2);self.assertEqual(leg['coordinateEvidence']['source'][0]['page'],3);self.assertEqual(len(read(d)['source']['coordinateRows']),2);self.assertEqual(t['legs'][1]['alt'],{'type':'between','ft':8000,'ft2':18000})
 def test_unsigned_variation_is_not_assumed_east_or_west(self):
  t=read(source())['tables'][0];self.assertTrue(all(p['magneticVariation'] is None for p in t['legs']));self.assertEqual(t['legs'][0]['magneticVariationMagnitude'],5);self.assertIn('magnetic-variation-direction',t['partial']['unread'])
 def test_absent_foreign_or_conflicting_datum_cannot_publish_positions(self):
  for datum in ('',' (ED50)'):
   d=source();d['pages'][1]['tables'][1]['rows'][0][0]='WAYPOINT COORDINATES'+datum;t=read(d)['tables'][0];self.assertTrue(all(p['lat'] is None and p['lon'] is None for p in t['legs']));self.assertIn('coordinate-datum',t['partial']['unread']);self.assertEqual(len(read(d)['source']['coordinateRows']),2)
  d=source();d['pages'][0]['context'].append({'text':'Datum ED50','box':[20,730,250,740]})
  with self.assertRaisesRegex(ValueError,'conflicting datum'):read(d)
  d['pages'][0]['context'][-1]['text']='Datum: Pulkovo 1942'
  with self.assertRaisesRegex(ValueError,'datum'):read(d)
 def test_unread_printed_constraints_warn_and_remain_unknown(self):
  for col,value,key in [(8,'5000','alt'),(8,'-FL080/+FL110','alt'),(9,'210','kt'),(4,'999(090)','crs'),(6,'1 min','nm'),(10,'FOO','navigationSpecification')]:
   d=source();d['pages'][0]['tables'][1]['rows'][3][col]=value;r=read(d);self.assertEqual(len(r['tables']),1);self.assertIsNone(r['tables'][0]['legs'][1][key]);self.assertIn('cells',r['tables'][0]['partial']['unread']);self.assertTrue(r['warnings'])
 def test_minimum_speed_never_becomes_a_maximum_kt_field(self):
  d=source();d['pages'][0]['tables'][1]['rows'][3][9]='+180';p=read(d)['tables'][0]['legs'][1];self.assertIsNone(p['kt']);self.assertEqual(p['speed'],{'type':'min','kt':180})
 def test_missing_serial_or_unsupported_terminator_refuses_named_route(self):
  for col,value in [(0,'003'),(1,'RF'),(1,'XX')]:
   d=source();d['pages'][0]['tables'][1]['rows'][3][col]=value;r=read(d);self.assertEqual(r['tables'],[]);self.assertEqual(r['refused'],['ZEDAA 2C'])
 def test_unknown_inserted_merged_title_does_not_truncate_a_successful_route(self):
  d=source();rows=copy.deepcopy(d['pages'][0]['tables'][1]['rows']);rows.insert(3,['Remark']+[None]*10);d['pages'][0]['tables'][1]=table(rows);r=read(d);self.assertEqual(r['tables'],[]);self.assertEqual(r['refused'],['ZEDAA 2C'])
 def test_duplicate_route_identity_refuses_every_occurrence(self):
  d=routes(2);d['pages'][0]['tables'][1]['rows'][4][0]=d['pages'][0]['tables'][1]['rows'][0][0];r=read(d);self.assertEqual(r['tables'],[]);self.assertEqual(r['refused'],['Z0000 2C'])
 def test_coordinate_conflicts_and_bad_rows_never_restore_a_position(self):
  for value in ('00 00 00N 031 00 00E','91 00 00N 030 00 00E'):
   d=source();rows=d['pages'][1]['tables'][1]['rows'];rows.append(['ZENAA',value,'','']);d['pages'][1]['tables'][1]=table(rows);r=read(d);self.assertIsNone(r['tables'][0]['legs'][0]['lat']);self.assertEqual(len(r['source']['coordinateRows']),3)
 def test_different_source_page_cycles_do_not_join_positions(self):
  d=source();d['pages'][1]['context'][0]['text']='AIRAC AMDT 03/30 07 MAR 2030';t=read(d)['tables'][0];self.assertTrue(all(p['lat'] is None for p in t['legs']));self.assertIn('source-cycle-conflict',t['partial']['unread'])
 def test_cycle_is_unknown_without_an_actual_airac_source_date(self):
  d=source()
  for p in d['pages']:p['context']=[]
  self.assertIsNone(read(d)['tables'][0]['source']['cycle'])
 def test_unknown_approach_or_conflicting_chart_identity_refuses(self):
  d=source();d['pages'][0]['tables'][0]['rows'][0][0]=d['pages'][0]['tables'][0]['rows'][0][0].replace('(STAR)','(APP)');d['pages'][1]['tables'][0]['rows'][0][0]='invented unsupported approach'
  with self.assertRaisesRegex(ValueError,'identity'):read(d)
  d=source();d['pages'][1]['tables'][0]['rows'][0][0]=d['pages'][1]['tables'][0]['rows'][0][0].replace('ZZZZ','ZZZY')
  with self.assertRaisesRegex(ValueError,'identity'):read(d)
 def test_actual_route_count_boundary_then_one_beyond(self):
  d=routes(R.MAX_ROUTES);self.assertEqual(len(read(d)['tables']),R.MAX_ROUTES)
  with self.assertRaisesRegex(ValueError,'route bound'):read(routes(R.MAX_ROUTES+1))
 def test_actual_leg_count_boundary_then_one_beyond(self):
  d=routes(1,R.MAX_LEGS);self.assertEqual(len(read(d)['tables'][0]['legs']),R.MAX_LEGS)
  with self.assertRaisesRegex(ValueError,'leg bound'):read(routes(1,R.MAX_LEGS+1))
 def test_page_and_source_identity_limits(self):
  d=source();pages=d['pages'];d['pages']=[]
  for i in range(R.MAX_PAGES):p=copy.deepcopy(pages[0] if i==0 else pages[1]);p['page']=i+1;d['pages'].append(p)
  self.assertEqual(len(read(d)['tables']),1);d['pages'].append(dict(copy.deepcopy(d['pages'][-1]),page=9))
  with self.assertRaisesRegex(ValueError,'page bound'):read(d)
  for sha in ('A'*64,'a'*63,'path/name'):
   d=source();d['sha256']=sha
   with self.assertRaisesRegex(ValueError,'source identity'):read(d)
 def test_exact_input_and_output_budgets_then_one_less(self):
  d=source();r=read(d);n=sum(len(R.dump(p)) for p in d['pages']);out=len(R.dump(r))
  with patch.object(R,'MAX_INPUT',n),patch.object(R,'MAX_OUTPUT',out):self.assertEqual(read(d),r)
  for name,limit in [('MAX_INPUT',n-1),('MAX_OUTPUT',out-1)]:
   with patch.object(R,name,limit),self.assertRaises(ValueError):read(d)
 def test_actual_table_and_row_count_boundaries(self):
  d=source();extra=R.MAX_TABLES-sum(len(p['tables']) for p in d['pages']);d['pages'][0]['tables'] += [table([['invented other details']]) for _ in range(extra)]
  self.assertEqual(len(read(d)['tables']),1);d['pages'][0]['tables'].append(table([['extra']]))
  with self.assertRaisesRegex(ValueError,'table/context bound'):read(d)
  d=source();count=sum(len(t['rows']) for p in d['pages'] for t in p['tables']);d['pages'][0]['height']=4000;d['pages'][0]['tables'] += [table([[''] for _ in range(2000)],step=.8),table([[''] for _ in range(R.MAX_ROWS-count-2000)],step=.8)];self.assertEqual(len(read(d)['tables']),1)
  d['pages'][0]['tables'][-1]=table([[''] for _ in range(R.MAX_ROWS-count-2000+1)],step=.8)
  with self.assertRaisesRegex(ValueError,'row bound'):read(d)
 def test_actual_cell_and_context_count_boundaries(self):
  d=source();count=sum(len(row) for p in d['pages'] for t in p['tables'] for row in t['rows']);full,rest=divmod(R.MAX_CELLS-count,32);d['pages'][0]['height']=4000;d['pages'][0]['tables'] += [table([['']*32 for _ in range(full)],step=1),table([['']*rest])];self.assertEqual(len(read(d)['tables']),1);d['pages'][0]['tables'].append(table([['']]))
  with self.assertRaisesRegex(ValueError,'cell bound'):read(d)
  d=source();count=sum(len(p['context']) for p in d['pages']);d['pages'][0]['context'] += [{'text':'','box':[0,0,0,0]} for _ in range(R.MAX_CONTEXT-count)];self.assertEqual(len(read(d)['tables']),1);d['pages'][0]['context'].append({'text':'','box':[0,0,0,0]})
  with self.assertRaisesRegex(ValueError,'table/context bound'):read(d)
 def test_even_a_fully_refused_reading_carries_its_source_stamp(self):
  d=source();d['pages'][0]['tables'][1]['rows'][3][1]='XX';r=read(d);self.assertEqual(r['tables'],[]);self.assertEqual(r['source']['reader'],R.READER);self.assertEqual(r['source']['sha256'],'a'*64);self.assertEqual(r['source']['pages'],[{'page':2,'cycle':'2030-02-07'},{'page':3,'cycle':'2030-02-07'}])
 def test_following_rnav_word_is_not_a_parallel_runway_suffix(self):
  d=source()
  for p in d['pages']:p['tables'][0]['rows'][0][0]=p['tables'][0]['rows'][0][0].replace('RWY 09','RWY 09 RNAV NOTES')
  self.assertEqual(read(d)['tables'][0]['runways'],['09'])
 def test_no_coordinate_annex_does_not_read_an_external_point_base(self):
  d=source();d['pages']=d['pages'][:1];t=read(d)['tables'][0];self.assertTrue(all(p['lat'] is None for p in t['legs']));self.assertIn('positions',t['partial']['unread']);self.assertEqual(read(d)['source']['coordinateRows'],[])
 def test_position_signs_in_all_quadrants_use_only_the_source_coordinates(self):
  for lathem,latitude in [('N',10),('S',-10)]:
   for lonhem,longitude in [('E',30),('W',-30)]:
    d=source();row=d['pages'][1]['tables'][1]['rows'][2];row[1]=f'10 00 00.0{lathem} 030 00 00.0{lonhem}';row[3]=f'10 00 00.0{lathem} 030 06 00.0{lonhem}';leg=d['pages'][0]['tables'][1]['rows'][3];leg[4]='085(090.0)' if lonhem=='E' else '265(270.0)';leg[6]='5.913';t=read(d)['tables'][0];self.assertEqual(t['legs'][0]['lat'],latitude);self.assertEqual(t['legs'][0]['lon'],longitude);self.assertAlmostEqual(t['legs'][1]['lon'],longitude+(0.1 if lonhem=='E' else -0.1));self.assertEqual(t['chart_data']['geometry']['failed'],0)
 def test_unknown_title_after_two_read_legs_still_refuses_instead_of_truncating(self):
  d=source();rows=copy.deepcopy(d['pages'][0]['tables'][1]['rows']);rows += [['Other routes']+[None]*10,copy.deepcopy(rows[-1])];rows[-1][0]='003';d['pages'][0]['tables'][1]=table(rows);r=read(d);self.assertEqual(r['tables'],[]);self.assertEqual(r['refused'],['ZEDAA 2C']);scope=next(v for v in r['source']['unreadTables'] if v['reason']=='unrecognized-route-title');self.assertEqual(scope['rows'],2)
 def test_orphan_rows_and_unused_coordinates_are_structurally_accounted(self):
  d=source();rows=copy.deepcopy(d['pages'][0]['tables'][1]['rows']);rows.insert(0,copy.deepcopy(rows[-1]));d['pages'][0]['tables'][1]=table(rows);r=read(d);self.assertEqual(len(r['tables']),1);scope=next(v for v in r['source']['unreadTables'] if v['reason']=='orphan-coding-rows');self.assertEqual(scope['rows'],1);self.assertEqual(scope['firstRow'],0)
 def test_one_page_cannot_borrow_its_chart_kind_from_another_page(self):
  d=source();d['pages'][1]['tables'][0]['rows'][0][0]=d['pages'][1]['tables'][0]['rows'][0][0].replace('(STAR)','(APP)')
  with self.assertRaisesRegex(ValueError,'page identity'):read(d)
  d=source();d['pages'][0]['tables'][0]['rows'][0][0]='Unidentified coding page'
  with self.assertRaisesRegex(ValueError,'page identity'):read(d)
 def test_replay_and_input_dictionary_page_order_are_byte_identical(self):
  d=source();a=R.dump(read(d));self.assertEqual(a,R.dump(read(d)));d['pages'].reverse();self.assertEqual(a,R.dump(read(d)))
 def test_previous_product_and_base_presence_do_not_change_fact_bytes(self):
  d=source();expected=R.dump(read(d));old=os.getcwd()
  with tempfile.TemporaryDirectory() as name:
   try:
    os.chdir(name);self.assertEqual(R.dump(read(d)),expected)
    for family in ('proc/2030-02-07','sia/base','sia/vfr','local/charts'):
     p=pathlib.Path(family);p.mkdir(parents=True,exist_ok=True);(p/'ZZZZ.json').write_text('invented invalid prior product',encoding='utf-8')
    self.assertEqual(R.dump(read(d)),expected)
   finally:os.chdir(old)
 def test_no_disk_network_or_output_dependency(self):
  import builtins,socket
  d=source();expected=read(d)
  with patch.object(builtins,'open',side_effect=AssertionError('unexpected file access')),patch.object(socket,'socket',side_effect=AssertionError('unexpected network')):self.assertEqual(read(d),expected)

if __name__=='__main__':unittest.main()
