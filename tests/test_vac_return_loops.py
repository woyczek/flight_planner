"""Invented open return-loop drawings and opposed printed heading references."""
import copy,io,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_return_loops as R,vac_trace_geometry as T,vac_auto as A
from test_vac_complex_traces import stroke
from test_vac_arrow_path_turns import dart,reverse
from test_vac_published_turns import pdf
SHA='a'*64

def source():
 path=[['m',[100,200]],['l',[100,100]],['c',[100,70],[130,70],[160,70]],['l',[240,70]],['c',[270,70],[300,100],[300,130]],['l',[300,370]],['c',[300,400],[270,430],[240,430]],['l',[160,430]],['c',[130,430],[100,400],[100,370]],['l',[100,300]]];objects=[stroke('C0',path),dart('C1',[100,150],[0,-1]),dart('C2',[100,330],[0,1])];records=[{'text':'360°','x':70,'y':150},{'text':'180°','x':70,'y':330}]
 for o in objects:
  for c in o['path']:
   for p in c[1:]:p[0]/=2;p[1]/=2
 for r in records:r['x']/=2;r['y']/=2
 return objects,records

def data(objects=None,records=None):
 o,r=source();o=o if objects is None else objects;r=r if records is None else records;t=T.read(o,r,'VISUAL APPROACH',sha256=SHA,page=1,size=[3000,2000],kind='VAC');return t,r

def original():
 from pypdf import PdfReader,PdfWriter
 from pypdf.generic import DecodedStreamObject,NameObject
 o,r=source();body=pdf({'size':[360,300],'objects':o,'labels':r});reader=PdfReader(io.BytesIO(body));writer=PdfWriter();writer.add_page(reader.pages[0]);stream=DecodedStreamObject();stream.set_data(reader.pages[0].get_contents().get_data().replace(b'VISUAL LANDING',b'VISUAL APPROACH'));writer.pages[0][NameObject('/Contents')]=writer._add_object(stream);out=io.BytesIO();writer.write(out);return out.getvalue()

class ReturnLoops(unittest.TestCase):
 def test_two_opposed_traversals_keep_headings_and_never_invent_runway_numbers(self):
  t,r=data();saved=copy.deepcopy((t,r));v=R.read(t,r);self.assertEqual((t,r),saved);self.assertEqual({(x['heading'],x['hand']) for x in v['observations']},{(360,'MD'),(180,'MG')});self.assertTrue(all(x['runway'] is None for x in v['observations']));self.assertTrue(all(not x['geometryAdded'] and not x['nativePath']['closed'] for x in v['observations']));self.assertIn('runway-unassigned',v['unread']);self.assertIn('preference-unread',v['unread'])
 def test_one_missing_arrow_or_nonreciprocal_or_duplicate_heading_stays_unresolved(self):
  o,r=source();self.assertEqual(R.read(*data(o[:-1],r))['observations'],[]);r[1]['text']='190°';self.assertEqual(R.read(*data(o,r))['observations'],[])
  o,r=source();r.append(dict(r[0]));self.assertEqual(R.read(*data(o,r))['observations'],[])
 def test_closed_shape_without_supported_open_return_is_not_a_circuit(self):
  o,r=source();o[0]['path'].append(['h']);self.assertEqual(R.read(*data(o,r))['observations'],[])
 def test_source_paint_reversal_and_reflection_preserve_and_reflect_hands(self):
  o,r=source();o[0]['path']=reverse(o[0]['path']);v=R.read(*data(list(reversed(o)),r));self.assertEqual({(x['heading'],x['hand']) for x in v['observations']},{(360,'MD'),(180,'MG')})
  o,r=source()
  for x in o:
   for c in x['path']:
    for p in c[1:]:p[0]=300-p[0]
  for x in r:x['x']=300-x['x']
  self.assertEqual({(x['heading'],x['hand']) for x in R.read(*data(o,r))['observations']},{(360,'MG'),(180,'MD')})
 def test_exact_work_and_output_bounds_then_one_less(self):
  t,r=data();v=R.read(t,r);n=len(json.dumps(v,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(R,'MAX_CHECKS',v['stats']['checks']),patch.object(R,'MAX_OUTPUT',n),patch.object(R,'MAX_OBSERVATIONS',2):self.assertEqual(R.read(t,r),v)
  for key,val in [('MAX_CHECKS',v['stats']['checks']-1),('MAX_OUTPUT',n-1),('MAX_OBSERVATIONS',1)]:
   with patch.object(R,key,val),self.assertRaises(ValueError):R.read(t,r)
 def test_full_64_observations_and_the_next_arrow_input_refuses(self):
  objects=[];records=[]
  for i in range(32):
   o,r=source();dx,dy=200*(i%8),260*(i//8)
   for j,x in enumerate(o):
    x['ref']='C'+str(i*10+j)
    for c in x['path']:
     for p in c[1:]:p[0]+=dx;p[1]+=dy
   for x in r:x['x']+=dx;x['y']+=dy
   objects.extend(o);records.extend(r)
  t,r=data(objects,records);self.assertEqual(len(R.read(t,r)['observations']),64)
  t['arrows'].append(dict(t['arrows'][0],objectRef='C99999'))
  with self.assertRaises(ValueError):R.read(t,r)
 def test_heading_distance_at_45_points_and_next_value(self):
  o,r=source();r[0]['x']=5;r[0]['y']=75;self.assertEqual(len(R.read(*data(o,r))['observations']),2);r[0]['x']=4.999999;self.assertEqual(R.read(*data(o,r))['observations'],[])
 def test_heading_candidate_bound_is_real_and_the_next_heading_refuses(self):
  t,r=data();r.extend({'text':'270°','x':2500,'y':1500} for _ in range(256-len(r)));self.assertEqual(len(R.read(t,r)['observations']),2);r.append({'text':'270°','x':2500,'y':1500})
  with self.assertRaises(ValueError):R.read(t,r)
 def test_record_limit_and_nonfinite_positions_are_closed_failures(self):
  t,r=data();r.extend({'text':'invented note','x':2000,'y':1500} for _ in range(4096-len(r)));self.assertEqual(len(R.read(t,r)['observations']),2);r.append({'text':'extra','x':1,'y':1})
  with self.assertRaises(ValueError):R.read(t,r)
  t,r=data();r[0]['x']=float('nan')
  with self.assertRaises(ValueError):R.read(t,r)
 def test_no_io_and_complete_pdf_both_apis_are_replay_stable(self):
  import builtins
  t,r=data()
  with patch.object(builtins,'open',side_effect=AssertionError('unexpected IO')):self.assertEqual(R.read(t,r),R.read(t,r))
  with tempfile.TemporaryDirectory() as name:
   p=pathlib.Path(name)/'invented.pdf';p.write_bytes(original());entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p)}}};out=A.extract_automatic(entry);self.assertEqual(out['vac']['returnLoopCandidates'],A.automatic_seed(entry)['vac']['returnLoopCandidates']);self.assertEqual(len(out['vac']['returnLoopCandidates']['VAC'][0]['observations']),2);self.assertEqual(out['vac']['circuits'],[]);before=json.dumps(out,ensure_ascii=False,sort_keys=True);(pathlib.Path(name)/'proc').mkdir();(pathlib.Path(name)/'proc/base.json').write_text('broken base');(pathlib.Path(name)/'old-output.json').write_text('broken old');self.assertEqual(json.dumps(A.extract_automatic(entry),ensure_ascii=False,sort_keys=True),before)
 def test_source_output_at_bound_and_one_less_is_closed(self):
  with tempfile.TemporaryDirectory() as name:
   p=pathlib.Path(name)/'invented.pdf';p.write_bytes(original());entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p)}}};out=A.extract_automatic(entry);n=len(json.dumps(out['vac']['returnLoopCandidates']['VAC'][0],ensure_ascii=False,allow_nan=False,separators=(',',':')))
   with patch.object(A,'MAX_RETURN_LOOP_SOURCE_CHARS',n):self.assertEqual(A.extract_automatic(entry),out)
   with patch.object(A,'MAX_RETURN_LOOP_SOURCE_CHARS',n-1):bad=A.extract_automatic(entry)
   self.assertEqual(bad['vac']['returnLoopCandidates']['VAC'][0]['observations'],[]);self.assertIn('bound',bad['vac']['returnLoopCandidates']['VAC'][0]['detail']);self.assertEqual(bad['vac']['nativeTrackCandidates'],out['vac']['nativeTrackCandidates'])

if __name__=='__main__':unittest.main()
