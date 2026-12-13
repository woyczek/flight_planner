"""Invented native VAC drawings, source positions and explicit gaps/branches."""
import copy,json,math,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'))
import vac_trace_geometry as T
import vac_auto as A
from test_vac_auto_circuits import fixture,invented_pdf


def stroke(ref,path):return {'ref':ref,'stroke':True,'fill':False,'linewidth':1.4,'stroking_color':[0,0,0],'path':path}
def line(ref,a,b):return stroke(ref,[['m',a],['l',b]])
def read(objects,labels=None,text='VISUAL LANDING',**kwargs):
 return T.read(objects,labels or [],text,sha256='a'*64,page=3,size=[1000,1000],kind='VAC',**kwargs)


def complex_path():
 # Invented eight-piece circle, with explicit source closure and no AD values.
 path=[['m',[140.,100.]]];k=4/3*math.tan(math.pi/16)
 for i in range(8):
  a=i*math.pi/4;b=(i+1)*math.pi/4;p=[100+40*math.cos(a),100+40*math.sin(a)];q=[100+40*math.cos(b),100+40*math.sin(b)]
  if i==7:q=path[0][1][:]
  path.append(['c',[p[0]-40*k*math.sin(a),p[1]+40*k*math.cos(a)],[q[0]+40*k*math.sin(b),q[1]-40*k*math.cos(b)],q])
 path.append(['h']);return path

class NativeTraces(unittest.TestCase):
 def test_long_curved_closed_path_preserves_source_commands_and_shape(self):
  path=complex_path();r=read([stroke('C0',path)]);self.assertEqual(len(path),10);f=r['fragments'][0];self.assertEqual(f['commands'],path);self.assertEqual(f['commandRange'],[0,9]);self.assertTrue(f['closed']);self.assertEqual(f['pdfXY'][0],f['pdfXY'][-1]);self.assertGreater(len(f['pdfXY']),10);self.assertEqual(r['components'][0]['topology'],'closed');self.assertIsNone(r['components'][0]['hand']);self.assertFalse(r['complete']);self.assertEqual(r['verdict'],'doute')
 def test_adaptive_cubic_has_independent_quarter_point_error_check(self):
  a,b,c,d=[10,20],[80,5],[5,95],[90,90];r=read([stroke('C0',[['m',a],['c',b,c,d]])]);poly=r['fragments'][0]['pdfXY']
  def distance(p,u,v):
   x,y=v[0]-u[0],v[1]-u[1];t=max(0,min(1,((p[0]-u[0])*x+(p[1]-u[1])*y)/(x*x+y*y))) if x or y else 0;return math.hypot(p[0]-u[0]-t*x,p[1]-u[1]-t*y)
  for i in range(1001):
   t=i/1000;p=[(1-t)**3*a[k]+3*(1-t)**2*t*b[k]+3*(1-t)*t*t*c[k]+t**3*d[k] for k in (0,1)];self.assertLessEqual(min(distance(p,u,v) for u,v in zip(poly,poly[1:])),.250001)

 def test_shorthand_curves_preserve_the_same_source_geometry_as_explicit_controls(self):
  for shorthand,explicit in ((['v',[50,10],[80,40]],['c',[10,40],[50,10],[80,40]]),(['y',[50,10],[80,40]],['c',[50,10],[80,40],[80,40]])):
   short=read([stroke('C0',[['m',[10,40]],shorthand])])['fragments'][0];full=read([stroke('C0',[['m',[10,40]],explicit])])['fragments'][0];self.assertEqual(short['pdfXY'],full['pdfXY']);self.assertEqual(short['commands'][1],shorthand)
 def test_separate_native_moves_never_get_a_bridge(self):
  r=read([stroke('C0',[['m',[10,10]],['l',[30,10]],['m',[40,10]],['l',[60,10]]])]);self.assertEqual(len(r['fragments']),2);self.assertEqual([x['pdfXY'] for x in r['fragments']],[[[10,10],[30,10]],[[40,10],[60,10]]]);self.assertEqual(len(r['components']),2);self.assertIn('disconnected-source-fragments',r['unread'])
 def test_exact_endpoint_topology_handles_branch_without_inventing_edges(self):
  r=read([line('C0',[10,10],[30,10]),line('C1',[30,10],[50,10]),line('C2',[30,10],[30,30])]);self.assertEqual(len(r['components']),1);self.assertEqual(r['components'][0]['topology'],'branched');self.assertEqual(len(r['fragments']),3)
 def test_crossing_nearby_end_and_interior_touch_are_not_junctions(self):
  for second in (line('C1',[20,0],[20,20]),line('C1',[30.000000000001,10],[50,10]),line('C1',[20,10],[20,20])):
   r=read([line('C0',[10,10],[30,10]),second]);self.assertEqual(len(r['components']),2)
 def test_open_almost_loop_is_not_closed(self):
  r=read([stroke('C0',[['m',[10,10]],['l',[30,10]],['l',[30,30]],['l',[10.01,10]]])]);self.assertFalse(r['fragments'][0]['closed']);self.assertEqual(r['components'][0]['topology'],'open')
 def test_reflection_and_reversed_native_order_preserve_fragments_without_hand(self):
  original=[line('C1',[10,10],[30,10]),line('C0',[30,10],[30,30])];self.assertEqual(read(original),read(list(reversed(original))));mirror=copy.deepcopy(original)
  for o in mirror:
   for command in o['path']:
    for p in command[1:]:p[1]=100-p[1]
  r=read(mirror);self.assertEqual(len(r['components']),1);self.assertIsNone(r['components'][0]['hand'])
 def test_purple_departure_is_not_a_black_circuit_and_label_is_evidence_only(self):
  obj=line('C1',[10,10],[90,10]);obj['stroking_color']=[.6,0,.8];r=read([stroke('C0',complex_path()),obj],[{'text':'DEP 13','x':10,'y':10}]);self.assertEqual([x['objectRef'] for x in r['fragments']],['C0']);self.assertEqual(r['stats']['otherInk'],1);self.assertEqual(r['labels'][0]['text'],'DEP 13');self.assertEqual(r['fragments'][0]['usage'],'unclassified')
 def test_supported_darts_attach_to_published_shafts_and_report_runway_text(self):
  v=fixture();r=read(v['objects'],v['labels']);self.assertEqual(len(r['arrows']),1);self.assertEqual(r['arrows'][0]['runways'],['13']);self.assertEqual(r['arrows'][0]['runwayEvidence'][0]['labelPdfXY'],[121,98]);self.assertEqual(r['arrows'][0]['tipPdfXY'],[110,100]);self.assertEqual(r['components'][0]['topology'],'branched');self.assertIsNone(r['components'][0]['hand'])
 def test_unattached_arrow_or_unknown_heading_never_assigns_runway(self):
  v=fixture();self.assertEqual(read([v['objects'][0]],v['labels'])['arrows'],[]);v['labels'][1]['text']='130?';r=read(v['objects'],v['labels']);self.assertEqual(r['arrows'][0]['runways'],[])
 def test_bad_path_is_accounted_and_not_returned_as_a_successful_fragment(self):
  for path in ([[]],[['m',[0,0]],['unsupported',[10,10]]],[['m',[0,0]],['l',[float('nan'),10]]],[['m',[0,0]],['l',[1,1]],['h'],['l',[5,5]]]):
   r=read([stroke('C0',path)]);self.assertFalse(r['nativeGeometryRead']);self.assertTrue(r['rejected']);self.assertEqual(r['fragments'],[])
 def test_dashed_tracks_are_retained_as_unread_not_reinterpreted(self):
  obj=line('C0',[10,10],[20,20]);obj['dash']=([3,3],0);r=read([obj]);self.assertEqual(r['fragments'],[]);self.assertEqual(r['rejected'][0]['reason'],'dashed-track-unqualified')
 def test_map_scope_does_not_clip_or_invent_border_endpoints(self):
  r=read([line('C0',[10,10],[30,10]),line('C1',[90,10],[110,10])],bounds=[0,0,100,100]);self.assertEqual(len(r['fragments']),1);self.assertEqual(r['stats']['outsideScope'],1);self.assertEqual(r['fragments'][0]['pdfXY'],[[10,10],[30,10]])
 def test_empty_or_other_layout_is_never_an_absence(self):
  for r in (read([]),read([stroke('C0',complex_path())],text='INVENTED AERODROME DATA')):self.assertEqual(r['verdict'],'doute');self.assertFalse(r['complete']);self.assertEqual(r['fragments'],[])
 def test_source_identity_and_frame_are_explicit_without_geographic_coordinates(self):
  r=read([line('C0',[10,10],[30,10])]);self.assertEqual(r['sha256'],'a'*64);self.assertEqual(r['page'],3);self.assertEqual(r['frame'],T.FRAME);self.assertEqual(r['chartKind'],'VAC');self.assertNotIn('coordinates',r['fragments'][0]);self.assertNotIn('geometry',r['fragments'][0])
  for size in ([20,20],[4000,4000]):T.read([],[],'VISUAL LANDING',sha256='a'*64,page=2000,size=size,kind='VACH')
  for size in ([19.99,20],[4000.01,4000]):
   with self.assertRaises(ValueError):T.read([],[],'VISUAL LANDING',sha256='a'*64,page=1,size=size,kind='VAC')
  with self.assertRaises(ValueError):T.read([],[],'VISUAL LANDING',sha256='a'*64,page=2001,size=[300,300],kind='VAC')
 def test_duplicate_vector_identity_refuses_the_whole_reading(self):
  with self.assertRaisesRegex(ValueError,'identity'):read([line('C0',[10,10],[30,10]),line('C0',[40,10],[60,10])])

class DirectedTurns(unittest.TestCase):
 def test_two_arrow_directed_source_branches_keep_both_hands_and_original_paths(self):
  v=fixture();r=read(v['objects'],v['labels']);self.assertEqual({x['hand'] for x in r['directedTurns']},{'MG','MD'});self.assertEqual({x['runway'] for x in r['directedTurns']},{'13'})
  for x in r['directedTurns']:
   self.assertEqual(x['sha256'],'a'*64);self.assertEqual(x['page'],3);self.assertTrue(x['requiresReview']);self.assertIn(x['fragment'],[f['id'] for f in r['fragments']]);self.assertIn('circuit-use-unqualified',x['unread'])
  self.assertEqual(r['verdict'],'doute')
 def test_long_curved_branches_keep_both_hands_without_a_synthetic_join(self):
  v=fixture();v['objects']=[o for o in v['objects'] if o['ref']!='L0']
  for o in v['objects']:
   if o['ref'] in ('C1','C2'):o['path'] += [['l',[x,100]] for x in range(64,105,4)]
  r=read(v['objects'],v['labels']);self.assertEqual({x['hand'] for x in r['directedTurns']},{'MG','MD'});self.assertTrue(all(not x['viaFragments'] for x in r['directedTurns']));self.assertTrue(all(len(f['commands'])>8 for f in r['fragments']))
 def test_a_small_gap_between_bend_and_arrow_shaft_is_never_bridged(self):
  v=fixture()
  for o in v['objects']:
   if o['ref'] in ('C1','C2'):o['path'][1][-1][0]-=.001
  self.assertEqual(read(v['objects'],v['labels'])['directedTurns'],[])
 def test_reciprocal_labels_establish_source_axis_without_repairing_heading(self):
  v=fixture();labels=[{'text':'13','x':121,'y':98},{'text':'31','x':250,'y':98}];r=read(v['objects'],labels,bounds=[0,0,350,250]);self.assertEqual(r['arrows'][0]['runways'],['13']);self.assertEqual(r['arrows'][0]['runwayEvidence'][0]['method'],'reciprocal-published-labels');self.assertEqual({x['hand'] for x in r['directedTurns']},{'MG','MD'})
  for bad in ([labels[0]],labels+[dict(labels[1])],[labels[0],{'text':'32','x':250,'y':98}]):self.assertEqual(read(v['objects'],bad,bounds=[0,0,350,250])['directedTurns'],[])
 def test_wrong_arrow_axis_and_opposite_labels_outside_map_never_assign(self):
  v=fixture();labels=[{'text':'13','x':121,'y':98},{'text':'31','x':20,'y':98}];self.assertEqual(read(v['objects'],labels,bounds=[0,0,350,250])['directedTurns'],[])
  labels[1]['x']=250;self.assertEqual(read(v['objects'],labels,bounds=[0,0,200,250])['directedTurns'],[])
 def test_reversing_paint_order_does_not_reverse_measured_hand(self):
  v=fixture();r=read(v['objects'],v['labels']);v['objects'].reverse()
  for o in v['objects']:
   p=o['path']
   if len(p)==2 and p[1][0]=='c':o['path']=[['m',p[1][3]],['c',p[1][2],p[1][1],p[0][1]]]
  self.assertEqual(read(v['objects'],v['labels'])['directedTurns'],r['directedTurns'])
 def test_approach_tracks_do_not_acquire_a_circuit_hand(self):
  v=fixture();r=read(v['objects'],v['labels'],text='VISUAL APPROACH');self.assertTrue(r['fragments']);self.assertEqual(r['directedTurns'],[])
 def test_visible_source_labels_get_a_closed_doubt_without_a_base(self):
  sha='a'*64;pages=[{'pdfPage':1,'text':'VISUAL LANDING','nativePathCount':1,'rasterImageCount':0,'runwayLabels':[{'runway':'17','pdfXY':[1,1]}],'nativeTrackGeometry':{'runwayAxes':[{'runway':'13','labelPdfXY':[1,1],'oppositeRunway':'31','oppositePdfXY':[50,1]}]}}];assessment=A.circuit_assessment(pages,1,1,sha,'2026-11-26');r=A.circuit_runway_verdicts(pages,assessment);self.assertEqual([x['runway'] for x in r],['13']);self.assertEqual(r[0]['verdict'],'doute');self.assertEqual(r[0]['reason'],'piste-non-trouvee');self.assertEqual(r[0]['proof']['sourceRunwayAxes'][0]['page'],1);self.assertEqual(r[0]['proof']['sourceRunwayAxes'][0]['sha256'],sha)

class TraceBounds(unittest.TestCase):
 def test_object_and_command_exact_bounds_and_next(self):
  objects=[{'ref':'C'+str(i),'path':[]} for i in range(T.MAX_OBJECTS)];self.assertEqual(read(objects)['stats']['objects'],T.MAX_OBJECTS)
  with self.assertRaises(ValueError):read(objects+[{'ref':'L0','path':[]}])
  obj={'ref':'C0','path':[['h']]*T.MAX_SOURCE_COMMANDS};self.assertEqual(read([obj])['stats']['sourceCommands'],T.MAX_SOURCE_COMMANDS);obj['path'].append(['h'])
  with self.assertRaises(ValueError):read([obj])
  obj=stroke('C0',[['h']]*T.MAX_COMMANDS);self.assertEqual(read([obj])['stats']['commands'],T.MAX_COMMANDS);obj['path'].append(['h'])
  with self.assertRaises(ValueError):read([obj])

 def test_dense_background_does_not_spend_the_target_curve_budget(self):
  background={'ref':'C99','stroke':True,'fill':False,'linewidth':.4,'stroking_color':[.5,.5,.5],'path':[['m',[0,0]]]+[['l',[i%100,0]] for i in range(40000)]};r=read([background,stroke('C0',complex_path())]);self.assertEqual(len(r['fragments']),1);self.assertEqual(r['stats']['sourceCommands'],40001+len(complex_path()));self.assertEqual(r['stats']['commands'],len(complex_path()))
 def test_path_exact_bound_and_one_more_is_accounted(self):
  obj=stroke('C0',[['m',[0,0]]]+[['l',[i,0]] for i in range(1,T.MAX_PATH_COMMANDS)]);self.assertEqual(len(read([obj])['fragments']),1);obj['path'].append(['l',[513,0]]);r=read([obj]);self.assertEqual(r['rejected'][0]['reason'],'path-command-bound');self.assertEqual(r['fragments'],[])
 def test_fragment_and_sample_exact_bounds_and_next(self):
  objects=[line('C'+str(i),[10,i],[20,i]) for i in range(T.MAX_FRAGMENTS)];self.assertEqual(len(read(objects)['fragments']),T.MAX_FRAGMENTS)
  with self.assertRaisesRegex(ValueError,'fragment'):read(objects+[line('L0',[20,600],[30,600])])
  objects=[stroke('C'+str(i),[['m',[0,0]]]+[['l',[j,0]] for j in range(1,500)]) for i in range(40)];self.assertEqual(read(objects)['stats']['samples'],T.MAX_SAMPLES)
  with self.assertRaisesRegex(ValueError,'sample'):read(objects+[stroke('L0',[['m',[0,0]]])])
 def test_label_count_and_label_length_at_bound_and_next(self):
  labels=[{'text':'x'*500,'x':0,'y':0} for _ in range(T.MAX_LABELS)];read([],labels)
  with self.assertRaises(ValueError):read([],labels+[labels[0]])
  with self.assertRaises(ValueError):read([],[{'text':'x'*501,'x':0,'y':0}])
  context=[{'text':'DEP','x':0,'y':0} for _ in range(256)];self.assertEqual(len(read([],context)['labels']),256)
  with self.assertRaisesRegex(ValueError,'context'):read([],context+[context[0]])
 def test_real_comparison_and_output_work_at_a_stricter_bound(self):
  v=fixture();r=read(v['objects'],v['labels']);n=r['stats']['checks'];chars=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(T,'MAX_CHECKS',n),patch.object(T,'MAX_OUTPUT_CHARS',chars):self.assertEqual(read(v['objects'],v['labels']),r)
  with patch.object(T,'MAX_CHECKS',n-1):
   with self.assertRaisesRegex(ValueError,'comparison'):read(v['objects'],v['labels'])
  with patch.object(T,'MAX_OUTPUT_CHARS',chars-1):
   with self.assertRaisesRegex(ValueError,'output'):read(v['objects'],v['labels'])

 def test_heading_search_indexes_irrelevant_labels_once_and_charges_the_bound(self):
  v=fixture();labels=v['labels']+[{'text':'invented irrelevant words '*19,'x':400,'y':400} for _ in range(T.MAX_LABELS-len(v['labels']))]
  r=read(v['objects'],labels);base=read(v['objects'],v['labels']);self.assertEqual(r['arrows'],base['arrows']);self.assertEqual(r['stats']['checks']-base['stats']['checks'],len(labels)-len(v['labels']))
  with patch.object(T,'MAX_CHECKS',r['stats']['checks']):self.assertEqual(read(v['objects'],labels),r)
  with patch.object(T,'MAX_CHECKS',r['stats']['checks']-1):
   with self.assertRaisesRegex(ValueError,'comparison'):read(v['objects'],labels)

 def test_arrow_and_text_bounds_at_limit_and_next(self):
  obj=fixture()['objects'][0];objects=[dict(copy.deepcopy(obj),ref='C'+str(i)) for i in range(T.MAX_ARROWS)];read(objects)
  with self.assertRaisesRegex(ValueError,'arrow'):read(objects+[dict(copy.deepcopy(obj),ref='L0')])
  text='VISUAL LANDING'+'x'*(200000-len('VISUAL LANDING'));read([],text=text)
  with self.assertRaisesRegex(ValueError,'text'):read([],text=text+'x')

class FullAutomaticTraceRead(unittest.TestCase):
 def test_invented_pdf_retains_long_curves_in_both_source_readings(self):
  with tempfile.TemporaryDirectory() as name:
   p=pathlib.Path(name)/'invented.pdf';v=fixture();v['objects']=[stroke('C0',complex_path())];p.write_bytes(invented_pdf(v));entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p)}}};seed=A.automatic_seed(entry);out=A.extract_automatic(entry);rows=out['vac']['nativeTrackCandidates']['VAC'];self.assertEqual(rows,seed['vac']['nativeTrackCandidates']['VAC']);self.assertEqual(len(rows[0]['fragments']),1);self.assertGreater(len(rows[0]['fragments'][0]['commands']),8);self.assertTrue(rows[0]['fragments'][0]['closed']);self.assertEqual(rows[0]['sha256'],A.circuit_source_sha(p));self.assertEqual(rows[0]['page'],1);self.assertFalse(rows[0]['complete'])
 def test_source_geometry_budget_failure_does_not_erase_read_turn_attributes(self):
  with tempfile.TemporaryDirectory() as name:
   p=pathlib.Path(name)/'invented.pdf';p.write_bytes(invented_pdf(fixture()));entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p)}}};before=A.extract_automatic(entry)
   for name,detail in (('MAX_SOURCE_OUTPUT_CHARS','source-trace-output-bound'),('TRACE_PAGE_OUTPUT_CHARS','page-trace-output-bound')):
    with patch.object(A,name,1):out=A.extract_automatic(entry)
    self.assertEqual(out['vac']['circuits'],before['vac']['circuits']);r=out['vac']['nativeTrackCandidates']['VAC'][0];self.assertEqual(r['fragments'],[]);self.assertFalse(r['nativeGeometryRead']);self.assertEqual(r['detail'],detail)

 def test_native_geometry_next_to_a_raster_is_still_a_doubt(self):
  import io
  from pypdf import PdfReader,PdfWriter
  from pypdf.generic import DecodedStreamObject,DictionaryObject,NameObject,NumberObject
  with tempfile.TemporaryDirectory() as name:
   p=pathlib.Path(name)/'invented.pdf';writer=PdfWriter();writer.add_page(PdfReader(io.BytesIO(invented_pdf(fixture()))).pages[0]);image=DecodedStreamObject();image.set_data(bytes(3));image.update({NameObject('/Type'):NameObject('/XObject'),NameObject('/Subtype'):NameObject('/Image'),NameObject('/Width'):NumberObject(1),NameObject('/Height'):NumberObject(1),NameObject('/ColorSpace'):NameObject('/DeviceRGB'),NameObject('/BitsPerComponent'):NumberObject(8)});ref=writer._add_object(image);writer.pages[0]['/Resources'][NameObject('/XObject')]=DictionaryObject({NameObject('/Im0'):ref});stream=DecodedStreamObject();stream.set_data(writer.pages[0].get_contents().get_data()+b'\nq 1 0 0 1 2 2 cm /Im0 Do Q');writer.pages[0][NameObject('/Contents')]=writer._add_object(stream)
   with p.open('wb') as out:writer.write(out)
   r=A.extract_automatic({'icao':'ZZZZ','sources':{'VAC':{'file':str(p)}}})['vac']['nativeTrackCandidates']['VAC'][0];self.assertEqual(r['verdict'],'doute');self.assertEqual(r['reason'],'page-image');self.assertIn('raster-image-observed',r['unread']);self.assertFalse(r['complete'])
 def test_pure_geometry_has_no_disk_network_or_clock_dependency(self):
  import builtins
  with patch.object(builtins,'open',side_effect=AssertionError('unexpected disk access')):r=read([stroke('C0',complex_path())]);self.assertEqual(len(r['fragments']),1)

if __name__=='__main__':unittest.main()
