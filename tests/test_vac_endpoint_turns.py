"""Invented native-endpoint turn primitives, no publisher geometry."""
import copy,json,math,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'))
import vac_endpoint_turns as E
SHA='a'*64

def inputs(angle=90,reverse=False,shaft=0):
 theta=math.radians(angle);radius=20 if angle>0 else -20;k=4/3*math.tan(theta/4);u=[math.cos(theta),math.sin(theta)];end=[100-shaft*u[0],100-shaft*u[1]];start=[end[0]-radius*math.sin(theta),end[1]-radius*(1-math.cos(theta))];cs=[start,[start[0]+k*radius,start[1]],[end[j]-k*radius*u[j] for j in (0,1)],end];cmd=[['m',cs[0]],['c',*cs[1:]]]
 if shaft:cmd.append(['l',[100,100]])
 if reverse:
  old=cmd;cmd=[['m',old[-1][-1]]]
  if shaft:cmd.append(['l',end])
  cmd.append(['c',cs[2],cs[1],cs[0]])
 f={'id':'C0:0','closed':False,'commands':cmd};arrow={'objectRef':'C2','basePdfXY':[100-4*u[0],100-4*u[1]],'tipPdfXY':[100+4*u[0],100+4*u[1]],'axisPdf':u,'fragments':['C0:0'],'ambiguous':False};a={'runways':['09'],'diagramPdfXY':[[100,100],[100+100*u[0],100+100*u[1]]],'widthPt':4,'headingEvidence':[],'runwayEvidence':[{'runway':'09','source':{'text':'09','pdfXY':[100,100],'sha256':SHA,'page':1}}]};return {'sha256':SHA,'page':1,'fragments':[f],'arrows':[arrow]},{'sha256':SHA,'page':1,'axes':[a]}
def read(*args,existing=(),**kw):return E.read(*(args or inputs(**kw)),icao='ZZZZ',kind='VAC',existing=existing)
class EndpointTurns(unittest.TestCase):
 def test_both_hands_reversed_native_commands_and_shafts(self):
  for angle in (-90,90):
   for reverse in (False,True):
    for shaft in (0,10):
     x=read(angle=angle,reverse=reverse,shaft=shaft);self.assertEqual(len(x['rows']),1);r=x['rows'][0];self.assertEqual(r['hand'],'MD' if angle>0 else 'MG');self.assertEqual(r['source']['reverse'],reverse);self.assertFalse(r['source']['geometryAdded']);self.assertIn('arrival-or-circuit-role-unqualified',r['unread'])
 def test_exact_native_turn_bounds_and_one_beyond(self):
  for a in (15,125,-15,-125):self.assertEqual(len(read(angle=a)['rows']),1)
  for a in (14.999,125.001,-14.999,-125.001):self.assertEqual(read(angle=a)['rows'],[])
 def test_shaft_40_points_then_beyond(self):
  self.assertEqual(len(read(shaft=40)['rows']),1);self.assertEqual(read(shaft=40.001)['rows'],[])
 def test_endpoint_must_be_inside_painted_arrow_not_merely_near(self):
  t,a=inputs();v=t['arrows'][0]['axisPdf']
  for p in ('basePdfXY','tipPdfXY'):t['arrows'][0][p]=[t['arrows'][0][p][j]+9*v[j] for j in (0,1)]
  self.assertEqual(read(t,a)['rows'],[])
 def test_axis_ambiguity_missing_source_name_and_foreign_source(self):
  t,a=inputs();a['axes']*=2;self.assertEqual(read(t,a)['rows'],[])
  t,a=inputs();a['axes'][0]['runwayEvidence']=[];self.assertEqual(read(t,a)['rows'],[])
  t,a=inputs();a['sha256']='b'*64
  with self.assertRaises(ValueError):read(t,a)
 def test_existing_hand_not_replaced_or_duplicated(self):
  row=read()['rows'][0];self.assertEqual(read(existing=[row])['rows'],[])
 def test_closed_or_mixed_curvature_is_not_a_final_turn(self):
  t,a=inputs();t['fragments'][0]['closed']=True;self.assertEqual(read(t,a)['rows'],[])
  t,a=inputs();t['fragments'][0]['commands'][1][1]=[150,0];self.assertEqual(read(t,a)['rows'],[])
 def test_malformed_commands_nonunit_arrow_or_unknown_fragments_refuse(self):
  for what in ('command','nan','axis','fragment'):
   t,a=inputs()
   if what=='command':t['fragments'][0]['commands'][1][0]='x'
   if what=='nan':t['arrows'][0]['tipPdfXY'][0]=float('nan')
   if what=='axis':t['arrows'][0]['axisPdf']=[100,0]
   if what=='fragment':t['arrows'][0]['fragments']=['C999:0']
   with self.assertRaises(ValueError,msg=what):read(t,a)
 def test_512_fragments_and_one_more(self):
  t,a=inputs();f=t['fragments'][0];t['arrows']=[];t['fragments']=[{**copy.deepcopy(f),'id':'C'+str(i)+':0'} for i in range(512)];self.assertEqual(read(t,a)['stats']['fragments'],512);t['fragments'].append({**copy.deepcopy(f),'id':'C999:0'})
  with self.assertRaises(ValueError):read(t,a)
 def test_actual_32768_commands_and_one_more(self):
  t,a=inputs();t['arrows']=[];t['fragments']=[{'id':'C'+str(i)+':0','closed':False,'commands':[['m',[0,0]]]+[['l',[j,0]] for j in range(1,512)]} for i in range(64)];self.assertEqual(read(t,a)['stats']['commands'],32768);t['fragments'][0]['commands'].pop(1);t['fragments'].append({'id':'C999:0','closed':False,'commands':[['m',[0,0]],['l',[1,0]]]})
  with self.assertRaises(ValueError):read(t,a)
 def test_exact_work_sample_output_limits_then_one_less(self):
  x=read();n=len(json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  for key,val in [('MAX_CHECKS',x['stats']['checks']),('MAX_SAMPLES',x['stats']['samples']),('MAX_OUTPUT',n)]:
   with patch.object(E,key,val):self.assertEqual(read(),x)
   with patch.object(E,key,val-1),self.assertRaises(ValueError):read()
 def test_64_arrows_and_axes_then_excess(self):
  t,a=inputs();f=t['arrows'][0];a['axes']=[];t['arrows']=[{**copy.deepcopy(f),'objectRef':'C'+str(i+10)} for i in range(64)];self.assertEqual(read(t,a)['stats']['arrows'],64);t['arrows'].append({**f,'objectRef':'C99'})
  with self.assertRaises(ValueError):read(t,a)
  t,a=inputs();t['arrows']=[];a['axes']*=64;self.assertEqual(read(t,a)['rows'],[]);a['axes'].append(copy.deepcopy(a['axes'][0]))
  with self.assertRaises(ValueError):read(t,a)
 def test_repeat_with_without_prior_output_or_base_no_io_and_positions_unchanged(self):
  import builtins
  args=inputs();saved=copy.deepcopy(args);expected=json.dumps(read(*args),sort_keys=True)
  with tempfile.TemporaryDirectory() as d:
   for prior in (False,True):
    if prior:
     for name in ('previous.json','aerodromes.json'):(pathlib.Path(d)/name).write_text('{}')
    with patch.object(builtins,'open',side_effect=AssertionError('IO')):self.assertEqual(json.dumps(read(*args),sort_keys=True),expected)
  self.assertEqual(args,saved)
 def test_32_rows_at_the_bound_and_next_refusal(self):
  def batch(n):
   t,a=inputs();ft,ar,ax=t['fragments'][0],t['arrows'][0],a['axes'][0];t['fragments']=[];t['arrows']=[];a['axes']=[]
   for i in range(n):
    f,r,x=copy.deepcopy((ft,ar,ax));f['id']='C'+str(i*3)+':0';r['objectRef']='C'+str(i*3+2);r['fragments']=[f['id']];name=f'{i+1:02d}';x['runways']=[name];x['runwayEvidence'][0]['runway']=name;x['runwayEvidence'][0]['source']['text']=name
    for c in f['commands']:
     for p in c[1:]:p[1]+=i*100
    for key in ('basePdfXY','tipPdfXY'):r[key][1]+=i*100
    for p in x['diagramPdfXY']:p[1]+=i*100
    x['runwayEvidence'][0]['source']['pdfXY'][1]+=i*100;t['fragments'].append(f);t['arrows'].append(r);a['axes'].append(x)
   return t,a
  self.assertEqual(len(read(*batch(32))['rows']),32)
  with self.assertRaises(ValueError):read(*batch(33))
 def test_whole_pdf_both_apis_retain_new_shallow_turn_and_old_proof(self):
  import io,hashlib,vac_auto as V
  from pypdf import PdfReader,PdfWriter
  from pypdf.generic import DecodedStreamObject,NameObject
  from test_vac_caption_mask_turns import original
  from test_vac_arrow_path_turns import dart
  pdf=PdfReader(io.BytesIO(original()));w=PdfWriter();w.add_page(pdf.pages[0]);p=w.pages[0];t,_a=inputs(angle=30);cs=t['fragments'][0]['commands'];angle=math.radians(60);co,si=math.cos(angle),math.sin(angle)
  def tr(p):return [250+co*(p[0]-100)-si*(p[1]-100),180+si*(p[0]-100)+co*(p[1]-100)]
  cs=[[c[0],*[tr(p) for p in c[1:]]] for c in cs];ar=dart('C2',[250,184],[0,1]);ops=['0 G 1.4 w']
  for c in cs:ops.append(' '.join(str(v) for p in c[1:] for v in (p[0],400-p[1]))+' '+c[0])
  ops.append('S 0 g')
  for c in ar['path']:ops.append(' '.join(str(v) for p in c[1:] for v in (p[0],400-p[1]))+' '+c[0])
  ops.extend(['f','0 G 3 w 250 220 m 250 160 l S'])
  for text,y in [('180°',174),('000°',246),('18',172),('36',248)]:ops.append(f'BT /F1 7 Tf 1 0 0 1 250 {400-y} Tm ({text}) Tj ET')
  stream=DecodedStreamObject();stream.set_data(p.get_contents().get_data()+b'\n'+'\n'.join(ops).encode('cp1252'));p[NameObject('/Contents')]=w._add_object(stream);body=io.BytesIO();w.write(body)
  with tempfile.TemporaryDirectory() as d:
   path=pathlib.Path(d)/'invented.pdf';path.write_bytes(body.getvalue());entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(path),'sha256':hashlib.sha256(body.getvalue()).hexdigest()}}};a=V.automatic_seed(entry);b=V.extract_automatic(entry);x=b['vac']['endpointTurnCandidates'];self.assertEqual(a['vac']['endpointTurnCandidates'],x);self.assertIn(('18','MD'),[(r['runway'],r['hand']) for p in x['VAC'] for r in p['rows']]);self.assertIn(('09','MD'),[(r['runway'],r['hand']) for r in b['vac']['circuits']]);self.assertTrue(all(r['verdict']=='doute' and r['sourceOnly'] for r in b['vac']['circuits']))
   with patch.object(V,'MAX_ENDPOINT_SOURCE_CHARS',1):refused=V.automatic_seed(entry)
   self.assertEqual(refused['vac']['endpointTurnCandidates']['VAC'][0]['rows'],[]);self.assertIn('bound',refused['vac']['endpointTurnCandidates']['VAC'][0]['detail']);self.assertIn(('09','MD'),[(r['runway'],r['hand']) for r in refused['vac']['circuits']])
 def test_cumulative_native_counterturn_exact_two_degrees_and_next(self):
  for counter,count in [(2,1),(2.001,0)]:
   t,a=inputs();angle=math.radians(90-counter);u=[math.cos(angle),math.sin(angle)];end=[100+10*u[0],100+10*u[1]];t['fragments'][0]['commands'].append(['l',end]);r=t['arrows'][0];r['basePdfXY']=[end[k]-4*u[k] for k in (0,1)];r['tipPdfXY']=[end[k]+4*u[k] for k in (0,1)];r['axisPdf']=u;a['axes'][0]['diagramPdfXY']=[end,[end[k]+100*u[k] for k in (0,1)]];x=read(t,a);self.assertEqual(len(x['rows']),count)
   if count:self.assertAlmostEqual(x['rows'][0]['source']['counterTurnDegrees'],2)
if __name__=='__main__':unittest.main()
