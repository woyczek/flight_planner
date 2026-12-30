"""Fabricated HTML coding pages and GEN/ENR originals; no publisher extracts."""
import builtins,copy,io,json,os,pathlib,sys,tempfile,unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
import proc_waypoint_html as P
from test_published_html_columns import row,source

HEAD=['Waypoint ID','P/T','Fly-Over','Course (°T)','Turn Direction','Altitude (FT)','Distance (NM)','Speed Limit (KT)']

def invented(kind='SID',routes=1,legs=2):
 m,p=source('series');p['layout']['bounds']=[41,44,2,4]
 meta=m['gen'].split('<head>')[1].split('</head>')[0]
 def doc(heading,body):return '<html><head>'+meta+'</head><body><h2>'+heading+'</h2>'+body+'</body></html>'
 points='<table>'+row(['Name-code designator','Co-ordinates','ATS route or other route'])+''.join(row([n,c,'Z901'])for n,c in [('ZAAAB','420000N 0030000E'),('ZAAAC','420100N 0030000E')])+'</table>'
 ref={k:m[k].encode()for k in ('gen','datum')};ref['points']=doc('ENR 4.4',points).encode()
 tables=[]
 for i in range(routes):
  name='ZEN'+chr(65+i//26)+chr(65+i%26)
  title='<p>i) '+name+' 1A (RNAV 1 '+kind+' RWY 07)</p>'
  rows=[['ZAAAB','IF','No','','','+6400','','-180']]
  rows +=[['ZAAAC','TF','No','000.0','Left','+6400','1.0','-180']for _ in range(legs-1)]
  tables.append(title+'<table>'+row(HEAD)+''.join(row(r)for r in rows)+'</table>')
 heading='2.22.9 '+('Standard Instrument Departures (SID)'if kind=='SID'else'Arrivals')
 body=doc('ZAAA AD 2.1 AERODROME','<h3>'+heading+'</h3>'+''.join(tables)).encode()
 return body,p,ref

class WaypointCoding(unittest.TestCase):
 def read(self,body,p,ref,kind='SID'):return P.read(body,kind=kind,profile=p,reference=ref)
 def test_sid_and_star_exact_result_true_geometry_and_original_positions(self):
  for kind in ('SID','STAR'):
   b,p,ref=invented(kind);r=self.read(b,p,ref,kind);self.assertEqual(set(r),{'kind','tables','warnings','source'});self.assertEqual(len(r['tables']),1);t=r['tables'][0];self.assertEqual(t['icao'],'ZAAA');self.assertEqual(t['runways'],['07']);self.assertEqual(t['status'],'doubt');a,z=t['legs'];self.assertEqual((a['lat'],a['lon']),(42,3));self.assertAlmostEqual(z['lat'],42.016667,places=6);self.assertEqual(z['turn'],'L');self.assertFalse(z['over']);self.assertEqual(z['alt'],{'type':'min','ft':6400});self.assertEqual(z['kt'],180);self.assertEqual(t['chart_data']['geometry']['failed'],0)
 def test_course_is_true_and_opposite_direction_positions_are_not_invented(self):
  b,p,r=invented();b=b.replace(b'420000N',b'420000N');r['points']=r['points'].replace(b'420000N',b'420200N');b=b.replace(b'000.0',b'180.0');t=self.read(b,p,r)['tables'][0];self.assertAlmostEqual(t['legs'][0]['lat'],42.033333,places=6);self.assertEqual(t['legs'][1]['true'],180);self.assertEqual(t['chart_data']['geometry']['failed'],0)
 def test_bare_or_combined_altitude_and_speed_unknown_with_warning(self):
  for old,new,field in [(b'+6400',b'5000','alt'),(b'+6400',b'-7000 +5000','alt'),(b'-180',b'180','kt'),(b'-180',b'+180','kt'),(b'-180',b'@180','kt')]:
   b,p,r=invented();out=self.read(b.replace(old,new),p,r);self.assertIsNone(out['tables'][0]['legs'][0][field]);self.assertTrue(any('unread-'+field in w for w in out['warnings']));self.assertEqual(out['tables'][0]['doubt'],'unread')
 def test_missing_position_is_kept_as_doubt_without_base_lookup(self):
  b,p,r=invented();r['points']=r['points'].replace(b'420100N',b'426100N');out=self.read(b,p,r);self.assertIsNone(out['tables'][0]['legs'][1]['lat']);self.assertGreater(out['source']['coordinateUnread'],0)
 def test_conflicting_points_cannot_supply_a_position(self):
  b,p,r=invented();r['points']=r['points'].replace(b'</table>',row(['ZAAAC','430000N 0030000E','Z901']).encode()+b'</table>');out=self.read(b,p,r);self.assertEqual(out['source']['coordinateConflicts'],1);self.assertIsNone(out['tables'][0]['legs'][1]['lat'])
 def test_source_reference_dates_publishers_or_datum_do_not_mix(self):
  for role,a,z in [('points',b'2032-01-22',b'2032-02-19'),('points',b'Fixture AIS',b'Other AIS'),('datum',b'WGS84',b'ED50')]:
   b,p,r=invented();r[role]=r[role].replace(a,z)
   with self.assertRaises(ValueError):self.read(b,p,r)
 def test_unknown_title_and_repeated_title_never_apply_to_next_table(self):
  b,p,r=invented(routes=2);b=b.replace(b'<p>i) ZENAB 1A (RNAV 1 SID RWY 07)</p>',b'<p>unread new route</p>');out=self.read(b,p,r);self.assertEqual(len(out['tables']),1);self.assertEqual(len(out['source']['unreadTables']),1)
  b,p,r=invented(routes=2);b=b.replace(b'<p>i) ZENAB 1A (RNAV 1 SID RWY 07)</p>',b'');out=self.read(b,p,r);self.assertEqual(len(out['tables']),1)
 def test_unknown_kind_section_or_duplicate_route_is_never_complete(self):
  b,p,r=invented();b=b.replace(b'Standard Instrument Departures (SID)',b'Unrelated section');out=self.read(b,p,r);self.assertEqual(out['tables'],[]);self.assertEqual(out['refused'],['ZENAA 1A'])
  b,p,r=invented(routes=2);out=self.read(b.replace(b'ZENAB',b'ZENAA'),p,r);self.assertEqual(out['tables'],[]);self.assertEqual(out['refused'],['ZENAA 1A'])
 def test_shifted_header_rowspan_and_unknown_term_refuse_fiche(self):
  for a,z in [(b'Altitude (FT)',b'Altitude (M)'),(b'<td>ZAAAC',b'<td rowspan="2">ZAAAC'),(b'>TF<',b'>FOO<')]:
   b,p,r=invented();out=self.read(b.replace(a,z),p,r);self.assertEqual(out['tables'],[]);self.assertEqual(out['refused'],['ZENAA 1A'])
 def test_both_published_runways_are_kept(self):
  b,p,r=invented();out=self.read(b.replace(b'RWY 07)',b'RWY 07 L/R)'),p,r);self.assertEqual(out['tables'][0]['runways'],['07L','07R'])
 def test_exact_128_routes_then_one_beyond(self):
  b,p,r=invented(routes=128);self.assertEqual(len(self.read(b,p,r)['tables']),128);b,p,r=invented(routes=129)
  with self.assertRaises(ValueError):self.read(b,p,r)
 def test_exact_256_legs_then_one_beyond(self):
  b,p,r=invented(legs=256);self.assertEqual(len(self.read(b,p,r)['tables'][0]['legs']),256);b,p,r=invented(legs=257)
  with self.assertRaises(ValueError):self.read(b,p,r)
 def test_exact_input_byte_bound_then_next_refuses(self):
  b,p,r=invented();b+=b' '*(P.MAX_REFERENCE-len(b));self.read(b,p,r)
  with self.assertRaises(ValueError):self.read(b+b' ',p,r)
 def test_reference_and_result_budget_exact_then_one_beyond(self):
  b,p,r=invented();r['points']+=b' '*(P.MAX_REFERENCE-len(r['points']));self.read(b,p,r)
  with self.assertRaises(ValueError):self.read(b,p,{**r,'points':r['points']+b' '})
  b,p,r=invented();out=self.read(b,p,r);n=len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(P,'MAX_OUTPUT',n):self.assertEqual(self.read(b,p,r),out)
  with patch.object(P,'MAX_OUTPUT',n-1):
   with self.assertRaises(ValueError):self.read(b,p,r)
 def test_hashes_name_actual_bytes_and_html_never_has_pdf_page(self):
  import hashlib
  b,p,r=invented();out=self.read(b,p,r);self.assertEqual(out['source']['sha256'],hashlib.sha256(b).hexdigest());self.assertNotIn('page',out['source']);self.assertEqual(out['source']['cycle'],'2032-01-22');self.assertTrue(all(c['sha256']==out['source']['sha256']for l in out['tables'][0]['legs']for c in l['sourceCells']))
 def test_no_io_no_old_output_no_base_and_repeat_byte_identical(self):
  b,p,r=invented();orig=copy.deepcopy((b,p,r));expected=json.dumps(self.read(b,p,r),ensure_ascii=False,allow_nan=False,separators=(',',':'))
  with tempfile.TemporaryDirectory()as d:
   previous=os.getcwd()
   try:
    os.chdir(d)
    for populated in (False,True):
     if populated:
      f=pathlib.Path('data/proc/old.json');f.parent.mkdir(parents=True);f.write_text('poison');pathlib.Path('old-output.json').write_text('poison')
     with patch.object(builtins,'open',side_effect=AssertionError('IO')),patch.object(io,'open',side_effect=AssertionError('IO')):
      self.assertEqual(expected,json.dumps(self.read(b,p,r),ensure_ascii=False,allow_nan=False,separators=(',',':')));self.assertEqual(expected,json.dumps(self.read(b,p,r),ensure_ascii=False,allow_nan=False,separators=(',',':')))
   finally:os.chdir(previous)
  self.assertEqual((b,p,r),orig)
 def test_contradictory_datum_or_wrong_point_section_refuses(self):
  for role,a,z in [('body',b'</body>',b'<p>Datum: ED50</p></body>'),('points',b'</body>',b'<p>Datum: Potsdam</p></body>'),('points',b'ENR 4.4',b'GEN 4.4')]:
   b,p,r=invented()
   if role=='body':b=b.replace(a,z)
   else:r[role]=r[role].replace(a,z)
   with self.assertRaises(ValueError):self.read(b,p,r)
 def test_geometry_failure_is_retained_and_marked(self):
  b,p,r=invented();out=self.read(b.replace(b'000.0',b'090.0'),p,r);self.assertEqual(out['tables'][0]['doubt'],'geometry');self.assertEqual(out['tables'][0]['chart_data']['geometry']['failed'],1)
 def test_manual_termination_is_kept_without_an_invented_endpoint(self):
  b,p,r=invented();b=b.replace(b'<td>ZAAAC</td><td>TF</td>',b'<td></td><td>FM</td>');out=self.read(b,p,r);leg=out['tables'][0]['legs'][1];self.assertEqual(leg['leg'],'FM');self.assertIsNone(leg['id']);self.assertIsNone(leg['lat']);self.assertTrue(leg['gapBefore']);self.assertIn('path-geometry',out['tables'][0]['partial']['unread'])
 def test_distribution_and_cross_process_serialization(self):
  import subprocess,publish_dist
  self.assertTrue(all(f in publish_dist.TOOLS for f in ('proc_waypoint_html.py','proc_html_cells.py','proc_rowspan_html.py','proc_inline_native_grid.py','proc_native_grid.py','proc_reader_contract.py')))
  script="import json;from test_proc_waypoint_html import invented;import proc_waypoint_html as P;b,p,r=invented();print(json.dumps(P.read(b,kind='SID',profile=p,reference=r),ensure_ascii=False,allow_nan=False,separators=(',',':')))"
  outputs=[]
  with tempfile.TemporaryDirectory()as d:
   for seed in ('3','91'):
    env=dict(os.environ,PYTHONHASHSEED=seed,PYTHONPATH=os.pathsep.join([str(ROOT/'tools'),str(ROOT/'tests')]))
    p=subprocess.run([sys.executable,'-c',script],capture_output=True,env=env,cwd=d,timeout=20);self.assertEqual(p.returncode,0,p.stderr);outputs.append(p.stdout)
  self.assertEqual(outputs[0],outputs[1])
 def test_four_column_points_and_compact_pairs_keep_source_precision(self):
  b,p,r=invented();r['points']=r['points'].replace(b'<td>ATS route or other route</td>',b'<td>ATS route or other route</td><td>Remarks</td>').replace(b'<td>Z901</td>',b'<td>Z901</td><td>invented remark</td>').replace(b'N 003',b'N003');out=self.read(b,p,r);self.assertEqual(out['source']['coordinateTables'],1);self.assertEqual(out['tables'][0]['legs'][0]['lon'],3);self.assertEqual(out['tables'][0]['legs'][0]['coordinateEvidence']['precisionSec'],[1,1])
 def test_deleted_or_hidden_coding_is_not_read_as_current(self):
  for marker in (b'class="AmdtDeletedAIRAC"',b'style="display:none"',b'style="display: none !important"',b'style="text-decoration:line-through"',b'hidden'):
   b,p,r=invented(routes=2);b=b.replace(b'<table>',b'<table '+marker+b'>',1);out=self.read(b,p,r);self.assertEqual(len(out['tables']),1);self.assertEqual(out['refused'],['ZENAA 1A'])
  b,p,r=invented(routes=2);b=b.replace(b'+6400',b'<del>+6400</del>',1);out=self.read(b,p,r);self.assertEqual(len(out['tables']),1)
 def test_deleted_reference_metadata_or_coordinate_table_refuses(self):
  b,p,r=invented();r['points']=r['points'].replace(b'<table>',b'<table class="deleted">')
  with self.assertRaises(ValueError):self.read(b,p,r)
  b,p,r=invented();b=b.replace(b'<meta name="DC.publisher"',b'<meta class="deleted" name="DC.publisher"')
  with self.assertRaises(ValueError):self.read(b,p,r)
 def test_parameters_refuse_closed(self):
  b,p,r=invented()
  for body in (None,[],b'',b'\xff'):
   with self.assertRaises(ValueError):self.read(body,p,r)
  for profile in (None,{}, {'layout':None}):
   with self.assertRaises(ValueError):self.read(b,profile,r)
  for value in (float('nan'),10**400,True):
   bad=copy.deepcopy(p);bad['layout']['bounds'][0]=value
   with self.assertRaises(ValueError):self.read(b,bad,r)
  b,p,r=invented();self.assertEqual(len(self.read(b.replace(b'</body>',b'<div class style></div></body>'),p,r)['tables']),1)
  with self.assertRaises(ValueError):self.read(b,p,r,'IAC')
if __name__=='__main__':unittest.main()
