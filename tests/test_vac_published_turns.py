"""Invented source dashed/solid turns: no preference or missing-hand inference."""
import copy,io,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_trace_geometry as T,vac_published_turns as P,vac_auto as A
from test_vac_auto_circuits import fixture,cluster,invented_pdf
SHA='a'*64

def trace(v=None,**kw):
 v=fixture() if v is None else v
 return T.read(v['objects'],v['labels'],v['text'],sha256=SHA,page=1,size=[4000,4000],kind='VAC',styles=kw.pop('styles','published'),**kw)
def patterned():
 v=fixture();v['objects'][2]['dash']=([7,2],1.25);return v
def pdf(v):
 from pypdf import PdfReader,PdfWriter
 from pypdf.generic import DecodedStreamObject,NameObject
 reader=PdfReader(io.BytesIO(invented_pdf(v)));writer=PdfWriter();writer.add_page(reader.pages[0]);lines=reader.pages[0].get_contents().get_data().decode('ascii').splitlines();i=0;out=[]
 for line in lines:
  if line.startswith('0 G 0 g '):
   dash=v['objects'][i].get('dash') or ([],0);i+=1;out.append('['+' '.join(map(str,dash[0]))+'] '+str(dash[1])+' d')
  out.append(line)
 stream=DecodedStreamObject();stream.set_data('\n'.join(out).encode('ascii'));writer.pages[0][NameObject('/Contents')]=writer._add_object(stream);body=io.BytesIO();writer.write(body);return body.getvalue()

class PublishedTurns(unittest.TestCase):
 def test_dashed_and_solid_keep_both_hands_with_exact_source_pattern(self):
  v=patterned();saved=copy.deepcopy(v);t=trace(v);r=P.read(t,icao='ZZZZ',kind='VAC');self.assertEqual(v,saved);self.assertEqual(set(r),{'schema','sha256','page','rows','unresolved','stats','requiresReview','unread'});self.assertEqual({x['hand'] for x in r['rows']},{'MG','MD'});self.assertEqual(next(x for x in t['fragments'] if x['objectRef']=='C1')['strokePattern'],{'array':[7,2],'phase':1.25})
  for x in r['rows']:self.assertEqual(x['runway'],'13');self.assertIn('preference-unread',x['unread']);self.assertIn('stroke-pattern-meaning-unread',x['unread']);self.assertFalse(x['source']['geometryAdded']);self.assertTrue(x['requiresReview']);self.assertEqual(x['sha256'],SHA);self.assertEqual(x['page'],1)
 def test_default_native_family_is_unchanged_and_still_refuses_dashes(self):
  v=patterned();r=T.read(v['objects'],v['labels'],v['text'],sha256=SHA,page=1,size=[360,300],kind='VAC');self.assertIn({'objectRef':'C1','reason':'dashed-track-unqualified'},r['rejected']);self.assertTrue(all('strokePattern' not in f for f in r['fragments']))
 def test_pattern_without_a_direction_or_a_unique_runway_is_not_a_hand(self):
  for remove in ['C0','L0']:
   v=patterned();v['objects']=[o for o in v['objects'] if o['ref']!=remove];r=P.read(trace(v),icao='ZZZZ',kind='VAC');self.assertEqual(r['rows'],[]);self.assertIn('complete-hand-coverage-unread',r['unread'])
  v=patterned();v['labels'][1]['text']='130?';self.assertEqual(P.read(trace(v),icao='ZZZZ',kind='VAC')['rows'],[])
 def test_source_paint_order_and_pattern_dont_select_the_hand(self):
  v=patterned();expected={(x['runway'],x['hand']) for x in P.read(trace(v),icao='ZZZZ',kind='VAC')['rows']};v['objects'].reverse()
  for o in v['objects']:
   c=o['path']
   if len(c)==2 and c[1][0]=='c':o['path']=[['m',c[1][3]],['c',c[1][2],c[1][1],c[0][1]]]
  self.assertEqual({(x['runway'],x['hand']) for x in P.read(trace(v),icao='ZZZZ',kind='VAC')['rows']},expected)
 def test_pattern_bounds_are_real_and_invalid_patterns_count_as_rejected(self):
  v=patterned();v['objects'][2]['dash']=([1000]*16,10000);self.assertTrue(any(f['objectRef']=='C1' for f in trace(v)['fragments']))
  for dash in [([1]*17,0),([1000.001],0),([1],10000.001),([0,0],0),([float('nan')],0),([1],-1),('bad',0),([True],0),([1],False)]:
   v['objects'][2]['dash']=dash;r=trace(v);self.assertIn({'objectRef':'C1','reason':'unsupported-stroke-pattern'},r['rejected']);self.assertFalse(any(f['objectRef']=='C1' for f in r['fragments']))
  with self.assertRaises(ValueError):trace(styles='invented')
 def test_exact_work_and_output_bounds_then_one_less(self):
  t=trace(patterned());r=P.read(t,icao='ZZZZ',kind='VAC');n=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(P,'MAX_CHECKS',r['stats']['checks']),patch.object(P,'MAX_OUTPUT',n):self.assertEqual(P.read(t,icao='ZZZZ',kind='VAC'),r)
  for key,val in [('MAX_CHECKS',r['stats']['checks']-1),('MAX_OUTPUT',n-1),('MAX_ROWS',1)]:
   with patch.object(P,key,val),self.assertRaises(ValueError):P.read(t,icao='ZZZZ',kind='VAC')
 def test_32_real_rows_at_limit_and_existing_plus_new_over_limit(self):
  v={'text':'VISUAL LANDING','objects':[],'labels':[]}
  for i in range(16):
   part=cluster(patterned(),220*(i%4),220*(i//4),i,i+1);v['objects'].extend(part['objects']);v['labels'].extend(part['labels'])
  t=trace(v);r=P.read(t,icao='ZZZZ',kind='VAC');self.assertEqual(len(r['rows']),32)
  with patch.object(P,'MAX_ROWS',31),self.assertRaises(ValueError):P.read(t,icao='ZZZZ',kind='VAC')
 def test_full_fragment_and_arrow_input_bound_then_next_item(self):
  # Structural budget cases carry no interpreted turn, never an absence fact.
  v={'text':'VISUAL LANDING','labels':[],'objects':[{'ref':'L'+str(i),'path':[['m',[10,i]],['l',[20,i]]],'stroke':True,'fill':False,'linewidth':1.4,'stroking_color':[0]} for i in range(512)]};t=trace(v);self.assertEqual(len(t['fragments']),512);self.assertEqual(P.read(t,icao='ZZZZ',kind='VAC')['rows'],[])
  t['fragments'].append(dict(t['fragments'][0],id='L999:0',objectRef='L999'))
  with self.assertRaises(ValueError):P.read(t,icao='ZZZZ',kind='VAC')
  t=trace(patterned());t['directedBends']=[];template=t['arrows'][0];t['arrows']=[dict(copy.deepcopy(template),objectRef='C'+str(i)) for i in range(64)];self.assertEqual(P.read(t,icao='ZZZZ',kind='VAC')['rows'],[]);t['arrows'].append(dict(template,objectRef='C999'))
  with self.assertRaises(ValueError):P.read(t,icao='ZZZZ',kind='VAC')
 def test_foreign_source_or_page_never_deduplicates_an_observation(self):
  t=trace(patterned());rows=P.read(t,icao='ZZZZ',kind='VAC')['rows'];self.assertEqual(P.read(t,icao='ZZZZ',kind='VAC',existing=rows)['rows'],[])
  for field,value in [('sha256','b'*64),('page',2)]:
   bad=copy.deepcopy(rows);bad[0][field]=value
   with self.assertRaises(ValueError):P.read(t,icao='ZZZZ',kind='VAC',existing=bad)
 def test_missing_parallel_suffix_stays_unresolved_not_assigned(self):
  t=trace(patterned());table={'sha256':SHA,'page':1,'rows':[{'runway':'13L'},{'runway':'13R'}]};r=P.read(t,icao='ZZZZ',kind='VAC',runway_table=table);self.assertEqual(r['rows'],[]);self.assertEqual({x['reason'] for x in r['unresolved']},{'parallel-runway-unread'})
  table['rows']=[{'runway':'13'}];self.assertEqual(len(P.read(t,icao='ZZZZ',kind='VAC',runway_table=table)['rows']),2);table['sha256']='b'*64
  with self.assertRaises(ValueError):P.read(t,icao='ZZZZ',kind='VAC',runway_table=table)
 def test_helpers_have_no_io_and_results_are_replay_stable(self):
  import builtins
  t=trace(patterned())
  with patch.object(builtins,'open',side_effect=AssertionError('unexpected IO')):self.assertEqual(P.read(t,icao='ZZZZ',kind='VAC'),P.read(t,icao='ZZZZ',kind='VAC'))
 def test_complete_pdf_both_apis_preserve_dashes_and_deterministic_source_facts(self):
  with tempfile.TemporaryDirectory() as name:
   p=pathlib.Path(name)/'invented.pdf';p.write_bytes(pdf(patterned()));entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p)}}};seed=A.automatic_seed(entry);out=A.extract_automatic(entry);self.assertEqual({x['hand'] for x in out['vac']['circuits']},{'MG','MD'});self.assertEqual(out['vac']['publishedTurnCandidates'],seed['vac']['publishedTurnCandidates']);self.assertTrue(any(f['strokePattern']['array'] for f in out['vac']['publishedTrackCandidates']['VAC'][0]['fragments']))
   before=json.dumps(out,ensure_ascii=False,sort_keys=True);(pathlib.Path(name)/'proc').mkdir();(pathlib.Path(name)/'proc/previous.json').write_text('broken base');(pathlib.Path(name)/'previous-output.json').write_text('broken old output');self.assertEqual(json.dumps(A.extract_automatic(entry),ensure_ascii=False,sort_keys=True),before)
 def test_combined_source_output_at_bound_and_one_less_is_closed(self):
  with tempfile.TemporaryDirectory() as name:
   p=pathlib.Path(name)/'invented.pdf';p.write_bytes(pdf(patterned()));entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p)}}};out=A.extract_automatic(entry);v=out['vac'];reports=[v['publishedTrackCandidates']['VAC'][0],v['publishedTurnCandidates']['VAC'][0]];n=len(json.dumps(reports,ensure_ascii=False,allow_nan=False,separators=(',',':')))
   with patch.object(A,'MAX_PUBLISHED_SOURCE_CHARS',n):self.assertEqual(A.extract_automatic(entry),out)
   with patch.object(A,'MAX_PUBLISHED_SOURCE_CHARS',n-1):bad=A.extract_automatic(entry)
   self.assertEqual(bad['vac']['publishedTurnCandidates']['VAC'][0]['rows'],[]);self.assertIn('bound',bad['vac']['publishedTurnCandidates']['VAC'][0]['detail']);self.assertEqual(bad['vac']['nativeTrackCandidates'],v['nativeTrackCandidates'])

if __name__=='__main__':unittest.main()
