"""Invented graduated source panels, with no geographic/base calibration."""
import copy,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_source_frames as F,vac_auto as V
SHA='d'*64

def line(ref,a,b,blue=False):return {'ref':ref,'stroke':True,'fill':False,'linewidth':.5,'stroking_color':[0,.5,.8] if blue else [0,0,0],'path':[['m',a],['l',b]]}
def scene():
 objects=[{'ref':'R0','stroke':True,'fill':False,'linewidth':1,'stroking_color':[0,0,0],'path':[['m',[10,10]],['l',[290,10]],['l',[290,290]],['l',[10,290]],['h']]}]
 for n in (80,200):
  for a,b in [([n,10],[n,20]),([n,280],[n,290]),([10,n],[20,n]),([280,n],[290,n])]:objects.append(line('L'+str(len(objects)),a,b,True))
 return objects

def read(objects=None,**kwargs):return F.read(scene() if objects is None else objects,'VISUAL LANDING',sha256=SHA,page=2,**kwargs)

class SourceFrames(unittest.TestCase):
 def test_four_edges_and_opposed_graduations_prove_only_a_source_panel(self):
  objects=scene();saved=copy.deepcopy(objects);r=read(objects);self.assertEqual(objects,saved);self.assertEqual(set(r),{'schema','sha256','page','frame','frames','rejected','stats','requiresReview','unread'});self.assertEqual(r['frames'][0]['boundsPdf'],[10,10,290,290]);self.assertEqual({k:len(v) for k,v in r['frames'][0]['graduations'].items()},{'top':2,'bottom':2,'left':2,'right':2});self.assertIsNone(r['frames'][0]['geographicCalibration']);self.assertTrue(r['requiresReview'])
 def test_missing_edge_or_graduation_does_not_invent_a_frame(self):
  o=scene();o[0]['path']=o[0]['path'][:-1];self.assertEqual(read(o)['frames'],[])
  o=scene();self.assertEqual(read(o[0:1]+o[2:])['frames'],[])
 def test_overprinted_ticks_are_not_two_independent_graduations(self):
  o=scene();o=[x for x in o if x['ref'] not in ('L5','L6','L7','L8')]
  for i,obj in enumerate(copy.deepcopy(o[1:])):obj['ref']='L'+str(100+i);o.append(obj)
  self.assertEqual(read(o)['frames'],[])
 def test_inset_is_not_combined_with_its_parent_frame(self):
  o=scene();o.append(line('L90',[10,150],[290,150]))
  for x in (80,200):o.append(line('L'+str(100+x),[x,140],[x,150],True))
  o.extend([line('L401',[10,120],[20,120],True),line('L402',[280,120],[290,120],True)])
  r=read(o);self.assertEqual([x['boundsPdf'] for x in r['frames']],[[10,10,290,150]]);self.assertEqual(r['rejected'][0]['reason'],'contains-graduated-panel')
 def test_nearly_overprinted_borders_remain_ambiguous_not_a_smaller_panel_choice(self):
  o=scene();second=copy.deepcopy(o[0]);second['ref']='R1'
  for cmd in second['path']:
   for p in cmd[1:]:p[1]+=.1
  r=read(o+[second]);self.assertGreater(len(r['frames']),1);self.assertEqual(r['rejected'],[])
 def test_multiple_independent_panels_are_kept_without_nearest_selection(self):
  o=scene();second=copy.deepcopy(o)
  for obj in second:
   obj['ref']=obj['ref'][0]+str(100+int(obj['ref'][1:]))
   for cmd in obj['path']:
    for p in cmd[1:]:p[0]+=400
  r=read(o+second);self.assertEqual(len(r['frames']),2);self.assertIn('multiple-graduated-panels',r['unread'])
 def test_edge_padding_exact_bound_then_one_more(self):
  for delta,count in [(1,1),(1.000001,0)]:
   o=scene()
   for obj in o[1:]:
    if obj['path'][0][1][1]==10:obj['path'][0][1][1]+=delta;obj['path'][1][1][1]+=delta
   self.assertEqual(len(read(o)['frames']),count)
 def test_exact_input_work_output_bounds_and_the_next_value(self):
  r=read();n=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  for key,val in [('MAX_OBJECTS',r['stats']['objects']),('MAX_COMMANDS',r['stats']['commands']),('MAX_CHECKS',r['stats']['checks']),('MAX_OUTPUT',n),('MAX_FRAMES',1),('MAX_EDGES',2),('MAX_TICKS',4)]:
   with patch.object(F,key,val):self.assertEqual(read(),r)
   with patch.object(F,key,val-1),self.assertRaises(ValueError):read()
 def test_full_source_object_and_command_input_bounds(self):
  objects=[{'ref':'C'+str(i),'path':[]} for i in range(6000)];self.assertEqual(read(objects)['stats']['objects'],6000)
  self.assertEqual(F.read(objects,'VISUAL LANDING'+' '*(200000-len('VISUAL LANDING')),sha256=SHA,page=2)['stats']['objects'],6000)
  with self.assertRaises(ValueError):F.read([], 'X'*200001,sha256=SHA,page=2)
  with self.assertRaises(ValueError):read(objects+[{'ref':'C6000','path':[]}])
  obj={'ref':'C0','path':[['m',[0,0]]]*250000};self.assertEqual(read([obj])['stats']['commands'],250000)
  obj['path'].append(['m',[0,0]])
  with self.assertRaises(ValueError):read([obj])
 def test_no_io_repeat_and_no_previous_product_or_base_dependency(self):
  import builtins
  expected=json.dumps(read(),sort_keys=True)
  with tempfile.TemporaryDirectory() as d:
   for prior in (False,True):
    if prior:
     for name in ('previous.json','aerodromes.json'):(pathlib.Path(d)/name).write_text('{}')
    with patch.object(builtins,'open',side_effect=AssertionError('unexpected IO')):self.assertEqual(json.dumps(read(),sort_keys=True),expected)
 def test_whole_pdf_without_a_calage_binds_source_runway_axes(self):
  import io,hashlib
  from pypdf import PdfReader,PdfWriter
  from pypdf.generic import DecodedStreamObject,NameObject
  from test_vac_caption_mask_turns import original
  pdf=PdfReader(io.BytesIO(original()));writer=PdfWriter();writer.add_page(pdf.pages[0]);page=writer.pages[0];ops=['0 G 1 w 10 110 280 280 re S']
  for o in scene()[1:]:
   a,b=[c[1] for c in o['path']];ops.append(f'0 .5 .8 RG .5 w {a[0]} {400-a[1]} m {b[0]} {400-b[1]} l S')
  # Remove ARP only. The chart keeps its original source strip, captions/arrows,
  # graduated rectangular frame, and source-read AIRAC string.
  content=page.get_contents().get_data().replace(b'LAT: 23 00 00 N LONG: 030 00 00 E',b'INVENTED DATA')+b'\n'+'\n'.join(ops).encode('ascii');stream=DecodedStreamObject();stream.set_data(content);page[NameObject('/Contents')]=writer._add_object(stream);body=io.BytesIO();writer.write(body)
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'invented.pdf';p.write_bytes(body.getvalue());entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p),'sha256':hashlib.sha256(body.getvalue()).hexdigest()}}};seed=V.automatic_seed(entry);full=V.extract_automatic(entry)
   self.assertIsNone(seed['sources']['VAC']['pages'][0]['calibration']);self.assertEqual(len(seed['vac']['sourceFrameCandidates']['VAC'][0]['frames']),1);self.assertEqual(len(seed['vac']['runwayAxisCandidates']['VAC'][0]['axes']),2);self.assertEqual(seed['vac']['sourceFrameCandidates'],full['vac']['sourceFrameCandidates']);self.assertIn(('09','MD'),[(r['runway'],r['hand']) for r in full['vac']['circuits']])
   with patch.object(F,'MAX_SOURCE_OUTPUT',1):refused=V.automatic_seed(entry)
   frame=refused['vac']['sourceFrameCandidates']['VAC'][0];self.assertEqual(frame['frames'],[]);self.assertIn('bound',frame['detail']);self.assertEqual(refused['vac']['runwayAxisCandidates']['VAC'][0]['axes'],[])

if __name__=='__main__':unittest.main()
