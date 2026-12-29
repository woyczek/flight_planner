"""Invented nine-column sources, coordinates, both senses and exact budgets."""
import builtins,copy,io,json,os,pathlib,sys,tempfile,unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests')]
import proc_tabular_coding_grid as R
from test_proc_compact_departure_grid import table
from test_choice_html_reuse import invented


def scene(kind='SID',legs=2):
 m,p=invented();p['layout'].update(datumArea='Invented FIR');head=m['gen'].split('</head>')[0]+'</head>'
 ref={'gen':m['gen'].encode(),'datum':m['datum'].encode(),'ad':(head+'<body><h2>ZZZZ AD 2.1 AERODROME LOCATION INDICATOR AND NAME</h2><h3>20 COORDINATES OF SID/STAR WAYPOINTS (WGS84 DATUM)</h3><table><tr><td>Name</td><td>Coordinates</td></tr><tr><td>ZALFA</td><td>000000N 0300000E</td></tr><tr><td>ZBRAV</td><td>000000N 0300600E</td></tr></table></body></html>').encode()}
 formal=[['Formal Description','Abbreviated Description','Path Terminator','Fly-Over required']];rows=[list(R.HEAD)]
 for i in range(legs):
  point='ZALFA'if i%2==0 else'ZBRAV';term=('IF'if kind=='STAR'else'CF')if i==0 else'TF';formal.append(['To '+point+' at or above 6400ft.',point+' [A064+] -',term,'N']);rows.append([term,point,'-','-'if term=='IF'else'090(090.0)','-'if term=='IF'else'6.0','-','A064+','K210','RNAV1'])
 page={'schema':1,'page':2,'width':600,'height':2000,'tables':[table(formal,100,2),table(rows,800,2)],'context':[{'text':'AD-2-ZZZZ-'+kind+'-1.1 AIP Arcadia','box':[20,10,580,20]},{'text':'ZEDAA 2C ('+kind+') RNAV GNSS RWY 09/27 - DESCRIPTIONS','box':[20,35,580,45]},{'text':'22 JAN 2032','box':[20,60,180,70]}]}
 return {'pages':[page],'sha256':'a'*64,'reference':ref,'profile':p}

class Tabular(unittest.TestCase):
 def test_sid_and_star_exact_contract_positions_and_typed_fields(self):
  for kind in ('SID','STAR'):
   d=scene(kind);saved=copy.deepcopy(d);r=R.read(**d);self.assertEqual(d,saved);self.assertEqual(set(r),{'kind','tables','warnings','source'});t=r['tables'][0];self.assertEqual(t['kind'],kind);self.assertEqual(t['icao'],'ZZZZ');self.assertEqual(t['runways'],['09','27']);self.assertEqual(t['source']['cycle'],'2032-01-22');self.assertEqual(t['source']['page'],2);self.assertEqual(t['reader'],R.READER)
   self.assertEqual([(x['lat'],x['lon'])for x in t['legs']],[(0,30),(0,30.1)]);self.assertEqual(t['legs'][0]['alt'],{'type':'min','ft':6400});self.assertIsNone(t['legs'][0]['kt']);self.assertEqual(t['legs'][0]['speedObservation']['kt'],210);self.assertIsNone(t['legs'][0]['speedObservation']['relation']);self.assertEqual(t['chart_data']['geometry']['failed'],0);self.assertFalse(t['legs'][0]['over']);self.assertEqual(t['legs'][0]['sourceCells'][0]['box'],d['pages'][0]['tables'][1]['boxes'][1][0])
 def test_both_directions_and_four_hemisphere_positions(self):
  for ns,ew in [('N','E'),('S','E'),('N','W'),('S','W')]:
   d=scene();d['reference']['ad']=d['reference']['ad'].replace(b'000000N 0300000E',f'100000{ns} 0300000{ew}'.encode()).replace(b'000000N 0300600E',f'100600{ns} 0300000{ew}'.encode());d['pages'][0]['tables'][1]['rows'][2][3]='000(000.0)'if ns=='N'else'180(180.0)';t=R.read(**d)['tables'][0];self.assertEqual(t['chart_data']['geometry']['failed'],0);self.assertEqual(t['legs'][0]['lat'],10 if ns=='N'else-10);self.assertEqual(t['legs'][1]['lat'],10.1 if ns=='N'else-10.1);self.assertEqual(t['legs'][0]['lon'],30 if ew=='E'else-30)
 def test_reversed_track_and_positions_are_geometrically_consistent(self):
  d=scene();d['reference']['ad']=d['reference']['ad'].replace(b'0300000E',b'TMPE').replace(b'0300600E',b'0300000E').replace(b'TMPE',b'0300600E')
  for row in d['pages'][0]['tables'][1]['rows'][1:]:row[3]='270(270.0)'
  t=R.read(**d)['tables'][0];self.assertEqual(t['chart_data']['geometry']['failed'],0);self.assertEqual(t['legs'][0]['lon'],30.1);self.assertEqual(t['legs'][1]['lon'],30.)
 def test_altitude_requires_own_formal_unit_and_unread_speed_is_warned(self):
  d=scene();d['pages'][0]['tables'][0]['rows'][1][0]='To ZALFA without a readable altitude.';d['pages'][0]['tables'][1]['rows'][1][7]='210';r=R.read(**d);self.assertIsNone(r['tables'][0]['legs'][0]['alt']);self.assertIsNone(r['tables'][0]['legs'][0]['speedObservation']);self.assertTrue(any('unread-altitude'in w for w in r['warnings']));self.assertTrue(any('unread-speed'in w for w in r['warnings']))
 def test_negated_or_different_formal_prose_does_not_qualify_encoded_altitude(self):
  for phrase in ('Not at or above 6400ft.','To ZALFA not at or above 6400ft.','To ZBRAV at or above 6400ft.','To ZALFA at or above 6400ft. except when forbidden.'):
   d=scene();d['pages'][0]['tables'][0]['rows'][1][0]=phrase;r=R.read(**d);self.assertIsNone(r['tables'][0]['legs'][0]['alt']);self.assertTrue(any('unread-altitude'in w for w in r['warnings']))
 def test_explicit_fl_minimum_maximum_and_wrong_sign_unknown(self):
  for value,want in [('FL090+',{'type':'min','ft':9000}),('FL090-',{'type':'max','ft':9000}),('9000',None),('A090',None)]:
   d=scene();d['pages'][0]['tables'][1]['rows'][1][6]=value;self.assertEqual(R.read(**d)['tables'][0]['legs'][0]['alt'],want)
 def test_no_reference_or_unresolved_point_stays_unknown(self):
  d=scene();d['reference']=None;t=R.read(**d)['tables'][0];self.assertTrue(all(x['lat']is None for x in t['legs']));self.assertIn('positions',t['partial']['unread'])
  d=scene();d['reference']['ad']=d['reference']['ad'].replace(b'ZBRAV',b'ZOTHR');self.assertIsNone(R.read(**d)['tables'][0]['legs'][1]['lat'])
 def test_reference_owner_datum_date_and_bad_positions(self):
  for role,before,after in [('gen',b'Fixture AIS',b'Other AIS'),('datum',b'WGS84',b'ED50'),('ad',b'ZZZZ AD 2.1',b'YYYY AD 2.1'),('ad',b'2032-01-22',b'2033-01-22')]:
   d=scene();d['reference'][role]=d['reference'][role].replace(before,after)
   with self.assertRaises(ValueError):R.read(**d)
  d=scene();d['reference']['ad']=d['reference']['ad'].replace(b'000000N 0300000E',b'006100N 0300000E');self.assertIsNone(R.read(**d)['tables'][0]['legs'][0]['lat'])
 def test_conflicting_points_cannot_be_restored_by_a_later_valid_row(self):
  d=scene();d['reference']['ad']=d['reference']['ad'].replace(b'</table>',b'<tr><td>ZALFA</td><td>000000N 0310000E</td></tr><tr><td>ZALFA</td><td>000000N 0300000E</td></tr></table>');self.assertIsNone(R.read(**d)['tables'][0]['legs'][0]['lat'])
 def test_heading_to_altitude_and_direct_legs_keep_unlocated_path(self):
  d=scene();d['pages'][0]['tables'][1]['rows'][1][:2]=['VA','-'];d['pages'][0]['tables'][1]['rows'][1][6]='A030';d['pages'][0]['tables'][0]['rows'][1]=['Climb heading 090°, expect radar vectors.','-','VA','N'];d['pages'][0]['tables'][1]['rows'][2][0]='DF';d['pages'][0]['tables'][0]['rows'][2][2]='DF';t=R.read(**d)['tables'][0];self.assertIsNone(t['legs'][0]['id']);self.assertIsNone(t['legs'][0]['lat']);self.assertIsNone(t['legs'][0]['alt']);self.assertTrue(all(v['gapBefore']for v in t['legs']));self.assertIn('path-geometry',t['partial']['unread'])
 def test_unknown_terminator_or_merged_coding_row_refuses_route(self):
  d=scene();d['pages'][0]['tables'][1]['rows'][2][0]='RF';r=R.read(**d);self.assertEqual(r['tables'],[]);self.assertEqual(r['refused'],['ZEDAA 2C'])
 def test_geometric_disagreement_is_kept_as_doubt_without_repair(self):
  d=scene();d['pages'][0]['tables'][1]['rows'][2][3]='270(270.0)';t=R.read(**d)['tables'][0];self.assertEqual(t['doubt'],'geometry');self.assertEqual(t['chart_data']['geometry']['failed'],1);self.assertEqual(t['legs'][1]['true'],270.);self.assertEqual(t['legs'][1]['lon'],30.1)
 def test_chart_identity_is_in_the_header_not_a_body_caption(self):
  d=scene();d['pages'][0]['context'][1]['box']=[20,1700,580,1710]
  with self.assertRaises(ValueError):R.read(**d)
 def test_source_kind_owner_title_and_duplicate_page_refuse(self):
  for before,after in [('AD-2-ZZZZ-SID','AD-2-YYYY-STAR'),('ZEDAA 2C','UNKNOWN TITLE'),('09/27','09/09')]:
   d=scene();d['pages'][0]['context']=[{**w,'text':w['text'].replace(before,after)}for w in d['pages'][0]['context']]
   with self.assertRaises(ValueError):R.read(**d)
  d=scene();d['pages']*=2
  with self.assertRaises(ValueError):R.read(**d)
 def test_formal_flyover_conflict_refuses_and_other_grids_are_retained(self):
  d=scene();d['pages'][0]['tables'][1]['rows'][1][2]='Y';self.assertEqual(R.read(**d)['tables'],[])
  d=scene();d['pages'][0]['tables'].append(table([['Uninterpreted published note']],1800,2));r=R.read(**d);self.assertEqual(len(r['source']['unreadTables']),2);self.assertEqual(r['source']['unreadTables'][-1]['rows'],[['Uninterpreted published note']])
 def test_exact_256_legs_and_one_more(self):
  self.assertEqual(len(R.read(**scene(legs=256))['tables'][0]['legs']),256)
  with self.assertRaises(ValueError):R.read(**scene(legs=257))
 def test_exact_eight_pages_and_ninth_refused(self):
  d=scene();page=d['pages'][0];d['pages']=[]
  for i in range(8):
   q=copy.deepcopy(page);q['page']=i+1;q['context'][1]['text']=q['context'][1]['text'].replace('ZEDAA',f'Z{i:04d}');d['pages'].append(q)
  self.assertEqual(len(R.read(**d)['tables']),8);d['pages'].append(copy.deepcopy(page));d['pages'][-1]['page']=9
  with self.assertRaises(ValueError):R.read(**d)
 def test_exact_64_tables_and_one_more(self):
  d=scene();d['pages'][0]['tables'] +=[table([['Note']],1850,1)for _ in range(62)];self.assertEqual(len(R.read(**d)['tables']),1);d['pages'][0]['tables'].append(table([['Note']],1850,1))
  with self.assertRaises(ValueError):R.read(**d)
 def test_page_2000_and_next_refused(self):
  d=scene();d['pages'][0]['page']=2000;self.assertEqual(R.read(**d)['tables'][0]['source']['page'],2000);d['pages'][0]['page']=2001
  with self.assertRaises(ValueError):R.read(**d)
 def test_exact_reference_byte_limit_and_next_refused(self):
  d=scene();d['reference']['gen']+=b' '*(R.MAX_REFERENCE-len(d['reference']['gen']));R.read(**d);d['reference']['gen']+=b' '
  with self.assertRaises(ValueError):R.read(**d)
 def test_exact_serialized_result_bound_and_one_under(self):
  d=scene();size=len(R.dump(R.read(**d)))
  with patch.object(R,'MAX_OUTPUT',size):self.assertEqual(len(R.dump(R.read(**d))),size)
  with patch.object(R,'MAX_OUTPUT',size-1):
   with self.assertRaises(ValueError):R.read(**d)
 def test_exact_4096_rows_and_next_refused(self):
  d=scene();p=d['pages'][0];p['height']=4000;current=sum(len(t['rows'])for t in p['tables']);need=R.MAX_ROWS-current;p['tables'] +=[table([['Note']]*(need//2),100,1),table([['Note']]*(need-need//2),100,1)];self.assertEqual(sum(len(t['rows'])for t in p['tables']),R.MAX_ROWS);self.assertEqual(len(R.read(**d)['tables']),1);p['tables'].append(table([['Note']],1850,1))
  with self.assertRaises(ValueError):R.read(**d)
 def test_exact_32768_cells_and_next_refused(self):
  d=scene();p=d['pages'][0];p['height']=4000;current=sum(sum(map(len,t['rows']))for t in p['tables']);need=R.MAX_CELLS-current;n,tail=divmod(need,32);p['tables'].append(table([['x']*32]*n,100,1))
  if tail:p['tables'].append(table([['x']*tail],1850,1))
  self.assertEqual(sum(sum(map(len,t['rows']))for t in p['tables']),R.MAX_CELLS);self.assertEqual(len(R.read(**d)['tables']),1);p['tables'].append(table([['x']],1850,1))
  with self.assertRaises(ValueError):R.read(**d)
 def test_exact_serialized_input_bound_and_next_refused(self):
  d=scene();page=d['pages'][0];d['pages']=[]
  for i in range(8):
   q=copy.deepcopy(page);q['page']=i+1;q['context'][1]['text']=q['context'][1]['text'].replace('ZEDAA',f'Z{i:04d}');d['pages'].append(q)
  size=len(R.dump(d['pages']));i=0
  while size<R.MAX_INPUT:
   w={'text':'','box':[20,1900,580,1902]};cost=len(R.dump(w))+1;remaining=R.MAX_INPUT-size
   if remaining<=cost:
    d['pages'][i%8]['context'][-1]['text']+=' '*remaining;size+=remaining;break
   w['text']=' '*min(4000,remaining-cost);d['pages'][i%8]['context'].append(w);size+=cost+len(w['text']);i+=1
  self.assertEqual(len(R.dump(d['pages'])),R.MAX_INPUT);self.assertEqual(len(R.read(**d)['tables']),8);d['pages'][0]['context'][-1]['text']+=' '
  with self.assertRaises(ValueError):R.read(**d)
 def test_exact_4095_coordinate_rows_and_next_refused(self):
  d=scene();more=''.join('<tr><td>Z'+str(i).zfill(4)+'</td><td>000000N 0300000E</td></tr>'for i in range(4093));d['reference']['ad']=d['reference']['ad'].replace(b'</table>',more.encode()+b'</table>');self.assertEqual(len(R.read(**d)['source']['coordinateRows']),4095);d['reference']['ad']=d['reference']['ad'].replace(b'</table>',b'<tr><td>ZEXTR</td><td>000000N 0300000E</td></tr></table>')
  with self.assertRaises(ValueError):R.read(**d)
 def test_runtime_distribution_contains_the_shared_adapter(self):
  import publish_dist
  self.assertIn('proc_tabular_coding_grid.py',publish_dist.TOOLS)
 def test_old_output_base_and_identical_replays(self):
  d=scene();expected=R.dump(R.read(**d));saved=copy.deepcopy(d)
  with tempfile.TemporaryDirectory()as folder:
   old=os.getcwd()
   try:
    os.chdir(folder);p=pathlib.Path('data/proc/2032-01-22/ZZZZ.json');p.parent.mkdir(parents=True);p.write_text('poison')
    with patch.object(builtins,'open',side_effect=AssertionError('IO')),patch.object(io,'open',side_effect=AssertionError('IO')):self.assertEqual(R.dump(R.read(**d)),expected);self.assertEqual(R.dump(R.read(**d)),expected)
   finally:os.chdir(old)
  self.assertEqual(d,saved)

if __name__=='__main__':unittest.main()
