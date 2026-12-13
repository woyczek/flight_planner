"""Invented positioned runway tables, never base thresholds or real values."""
import copy,json,pathlib,sys,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'))
import vac_runway_table as R

def records():
 return [{'text':'RWY','x':20,'y':300},{'text':'QFU','x':55,'y':300}]+[{'text':v,'x':x,'y':320+i*12} for i,(name,q) in enumerate([('12L','117'),('30R','297'),('12R','117'),('30L','297')]) for v,x in [(name,22),(q,55)]]
def read(rows=None):return R.read(records() if rows is None else rows,sha256='a'*64,page=2)

class RunwayTables(unittest.TestCase):
 def test_parallel_rows_keep_published_codes_and_positions(self):
  rows=records();before=copy.deepcopy(rows);r=read(rows);self.assertEqual(rows,before);self.assertEqual([(x['runway'],x['qfuValue']) for x in r['rows']],[('12L',117),('30R',297),('12R',117),('30L',297)]);self.assertEqual(r['rows'][0]['source']['runway'][0]['pdfXY'],[22,320]);self.assertEqual(r['rows'][0]['source']['qfu'][0]['page'],2);self.assertEqual(r['rows'][0]['source']['qfu'][0]['sha256'],'a'*64);self.assertIn('runway-map-unresolved',r['unread']);self.assertNotIn('lat',r['rows'][0])
 def test_missing_or_ambiguous_header_never_reads_arbitrary_chart_numbers(self):
  self.assertFalse(read(records()[2:])['rows']);self.assertIn('table-header-unread',read([])['unread']);r=records()+[{'text':'RWY','x':20,'y':500},{'text':'QFU','x':55,'y':500}];self.assertIn('table-header-ambiguous',read(r)['unread'])
 def test_split_runway_cell_is_read_but_unknown_suffix_is_rejected(self):
  r=records();r[2]['text']='12';r.insert(3,{'text':'L','x':30,'y':320});self.assertEqual(read(r)['rows'][0]['runway'],'12L');r[3]['text']='unknown';v=read(r);self.assertEqual(v['stats']['rejected'],1);self.assertNotIn('12L',[x['runway'] for x in v['rows']])
 def test_unread_qfu_is_not_repaired_from_a_later_row(self):
  r=records();r[3]['text']='unread';v=read(r);self.assertEqual(v['stats']['rejected'],1);self.assertEqual(v['rows'][0]['runway'],'30R')
 def test_duplicate_runway_is_retained_as_a_rejection(self):
  r=records();r[4]['text']='12L';v=read(r);self.assertEqual(v['rejected'][0]['reason'],'row-ambiguous')
 def test_font_bbox_style_offset_and_roundtrip_order_do_not_change_rows(self):
  a=read();b=read(list(reversed(records())));self.assertEqual(a,b);r=records()
  for w in r:
   w['x']+=100;w['y']+=20
  b=read(r);self.assertEqual([(x['runway'],x['qfuText']) for x in a['rows']],[(x['runway'],x['qfuText']) for x in b['rows']])
 def test_invalid_values_and_no_disk_access(self):
  for v in (float('nan'),10**400):
   r=records();r[0]['x']=v
   with self.assertRaises(ValueError):read(r)
  import builtins
  with patch.object(builtins,'open',side_effect=AssertionError('unexpected disk access')):self.assertEqual(len(read()['rows']),4)
 def test_exact_rows_and_header_limits_then_one_beyond(self):
  rows=[{'text':'RWY','x':20,'y':300},{'text':'QFU','x':55,'y':300}]
  for i in range(1,18):
   rows += [{'text':f'{i:02d}','x':22,'y':308+i*12},{'text':'117','x':55,'y':308+i*12}]
  self.assertEqual(len(read(rows[:-2])['rows']),R.MAX_ROWS)
  with self.assertRaises(ValueError):read(rows)
  rows=[{'text':'RWY','x':20,'y':i*30} for i in range(R.MAX_HEADERS)];read(rows)
  with self.assertRaises(ValueError):read(rows+[{'text':'RWY','x':20,'y':2000}])
 def test_automatic_verdict_keeps_source_table_identity_without_a_map_position(self):
  import vac_auto as A
  sha='a'*64;pages=[{'pdfPage':2,'text':'VISUAL LANDING','nativePathCount':1,'rasterImageCount':0,'runwayTableEvidence':read()}];assessment=A.circuit_assessment(pages,1,1,sha,'2030-06-06');v=A.circuit_runway_verdicts(pages,assessment);self.assertEqual({r['runway'] for r in v},{'12L','30R','12R','30L'});self.assertTrue(all(r['verdict']=='doute' for r in v));self.assertEqual(v[0]['proof']['sourceRunwayTableEvidence'][0]['source']['qfu'][0]['page'],2)
 def test_exact_record_and_work_bounds_then_one_more(self):
  r=records()+[{'text':'context','x':400,'y':400}]*(R.MAX_RECORDS-len(records()));self.assertEqual(read(r)['stats']['records'],R.MAX_RECORDS)
  with self.assertRaises(ValueError):read(r+[r[-1]])
  result=read();n=result['stats']['checks']
  with patch.object(R,'MAX_WORK',n):self.assertEqual(read(),result)
  with patch.object(R,'MAX_WORK',n-1):
   with self.assertRaises(ValueError):read()
 def test_exact_output_bound_then_one_more(self):
  v=read();n=len(json.dumps(v,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(R,'MAX_OUTPUT_CHARS',n):self.assertEqual(read(),v)
  with patch.object(R,'MAX_OUTPUT_CHARS',n-1):
   with self.assertRaises(ValueError):read()

if __name__=='__main__':unittest.main()
