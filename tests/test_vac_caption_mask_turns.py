"""Invented source caption interruptions, never real chart values or extracts."""
import copy,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_caption_mask_turns as C,vac_trace_geometry as T,vac_runway_axes as A,vac_auto as V
from test_vac_complex_traces import stroke
from test_vac_arrow_path_turns import dart,reverse
SHA='a'*64

def scene(gap=15,lateral=0):
 objects=[stroke('C0',[['m',[80,130]],['c',[80,110],[80,100],[100,100]]]),stroke('L0',[['m',[100+gap,100+lateral]],['l',[155,100+lateral]]]),dart('C1',[150,100+lateral],[1,0])]
 strip=dict(stroke('L99',[['m',[180,100]],['l',[240,100]]]),linewidth=3)
 labels=[{'text':v,'x':x,'y':100} for v,x in [('090°',174),('270°',246),('09',172),('27',248)]]
 fonts={'sha256':SHA,'page':1,'labels':[{'text':'090°','box':[101,93.65,100+gap+1,101.65],'sha256':SHA,'page':1,'method':'explicit-font-differences'}]}
 return objects,strip,labels,fonts

def reports(gap=15,lateral=0):
 o,s,l,f=scene(gap,lateral);return T.read(o,l,'VISUAL LANDING',sha256=SHA,page=1,size=[500,400],kind='VAC',styles='published'),A.read([s],l,bounds=[0,0,500,400],sha256=SHA,page=1),f

def read(*args):return C.read(*args,icao='ZZZZ',kind='VAC')

def original():
 import io
 from pypdf import PdfWriter
 from pypdf.generic import DictionaryObject as D,NameObject as N,DecodedStreamObject,ArrayObject,NumberObject
 h=400;ops=[]
 def text(s,x,y):
  escaped=s.replace('\\',r'\\').replace('(',r'\(').replace(')',r'\)');ops.append(f'BT /F1 7 Tf 1 0 0 1 {x} {h-y} Tm ({escaped}) Tj ET')
 text('VISUAL LANDING',10,350);text('LAT: 23 00 00 N LONG: 030 00 00 E',10,365);text('AIRAC 2026-11-26',10,380)
 for x,label in [(80,"030°00'"),(280,"030°04'")]:
  ops.append(f'0 .5 .8 RG .3 w {x} 400 m {x} 388 l S');text(label,x-13.5,6)
 for y,label in [(20,"23°04'"),(300,"23°00'")]:
  ops.append(f'0 .5 .8 RG .3 w 0 {h-y} m 12 {h-y} l S');text(label,0,y)
 ops.extend(['0 .5 .8 RG .3 w 300 380 m 312 380 l S','0 .5 .8 RG .3 w 280 100 m 280 88 l S'])
 objects,strip,labels,_=scene()
 for label in labels:text(label['text'],label['x'],label['y'])
 for obj in [*objects,strip]:
  ops.append('0 G 0 g '+str(obj['linewidth'])+' w')
  for c in obj['path']:ops.append(' '.join(str(v) for p in c[1:] for v in (p[0],h-p[1]))+' '+c[0])
  ops.append('f' if obj['fill'] else 'S')
 ops.append(r'BT /F2 8 Tf 1 0 0 1 101 300 Tm (\001\002\003\004) Tj ET')
 writer=PdfWriter();page=writer.add_blank_page(500,h)
 font=D({N('/Type'):N('/Font'),N('/Subtype'):N('/Type1'),N('/BaseFont'):N('/Helvetica'),N('/Encoding'):N('/WinAnsiEncoding')})
 custom=D({N('/Type'):N('/Font'),N('/Subtype'):N('/Type1'),N('/BaseFont'):N('/InventedFont'),N('/FirstChar'):NumberObject(1),N('/LastChar'):NumberObject(4),N('/Widths'):ArrayObject([NumberObject(500)]*4),N('/Encoding'):D({N('/Type'):N('/Encoding'),N('/BaseEncoding'):N('/WinAnsiEncoding'),N('/Differences'):ArrayObject([NumberObject(1),N('/MT48'),N('/MT57'),N('/MT48'),N('/MT176')])})})
 custom[N('/FontDescriptor')]=D({N('/Type'):N('/FontDescriptor'),N('/FontName'):N('/InventedFont'),N('/Flags'):NumberObject(32),N('/FontBBox'):ArrayObject([NumberObject(x) for x in (0,-207,1000,793)]),N('/Ascent'):NumberObject(793),N('/Descent'):NumberObject(-207),N('/CapHeight'):NumberObject(700),N('/ItalicAngle'):NumberObject(0),N('/StemV'):NumberObject(80)})
 page[N('/Resources')]=D({N('/Font'):D({N('/F1'):writer._add_object(font),N('/F2'):writer._add_object(custom)})});stream=DecodedStreamObject();stream.set_data('\n'.join(ops).encode('cp1252'));page[N('/Contents')]=writer._add_object(stream);body=io.BytesIO();writer.write(body);return body.getvalue()

class CaptionInterruptions(unittest.TestCase):
 def test_source_caption_reads_a_hand_but_never_adds_a_connector(self):
  args=reports();saved=copy.deepcopy(args);r=read(*args);self.assertEqual(args,saved);self.assertEqual([(x['runway'],x['hand']) for x in r['rows']],[('09','MD')]);s=r['rows'][0]['source'];self.assertFalse(s['geometryAdded']);self.assertEqual(s['interruption']['gapPt'],15);self.assertEqual(len(s['paths']),2);self.assertEqual(s['paths'][0]['commands'],scene()[0][0]['path']);self.assertNotEqual(s['paths'][0]['pdfXY'][-1],s['paths'][1]['pdfXY'][0])
 def test_absent_wrong_or_estimated_caption_never_closes_a_gap(self):
  for field,value in [('labels',[]),('method','estimated'),('text','180°'),('box',[150,150,165,160])]:
   t,a,f=reports()
   if field=='labels':f[field]=value
   else:f['labels'][0][field]=value
   self.assertEqual(read(t,a,f)['rows'],[])
 def test_foreign_page_and_damaged_source_refuse(self):
  for field,value in [('sha256','b'*64),('page',2)]:
   t,a,f=reports();f[field]=value
   with self.assertRaises(ValueError):read(t,a,f)
  t,a,f=reports();t['fragments'][0]['commands'][1][1]=[float('nan'),0]
  with self.assertRaises(ValueError):read(t,a,f)
 def test_valid_unresolved_source_axes_do_not_invent_a_runway(self):
  t,a,f=reports()
  for axis in a['axes']:axis.update(runways=[],publishedHeading=None)
  self.assertEqual(read(t,a,f)['rows'],[])
 def test_caption_and_path_ambiguity_remain_unresolved(self):
  t,a,f=reports();f['labels']*=2;r=read(t,a,f);self.assertEqual(r['rows'],[]);self.assertIn('caption-box-ambiguous',[x['reason'] for x in r['unresolved']])
  t,a,f=reports();other=copy.deepcopy(t['fragments'][0]);other.update(id='C9:0',objectRef='C9');t['fragments'].append(other);r=read(t,a,f);self.assertEqual(r['rows'],[]);self.assertIn('caption-turn-ambiguous',[x['reason'] for x in r['unresolved']])
 def test_gap_lateral_and_glyph_padding_exact_bound_then_beyond(self):
  self.assertEqual(len(read(*reports(24))['rows']),1);self.assertEqual(read(*reports(24.000001))['rows'],[])
  self.assertEqual(len(read(*reports(15,.5))['rows']),1);self.assertEqual(read(*reports(15,.500001))['rows'],[])
  t,a,f=reports();f['labels'][0]['box'][0]=101.000001;self.assertEqual(read(t,a,f)['rows'],[])
 def test_reversed_native_paint_and_reflected_diagram(self):
  o,s,l,f=scene();o[0]['path']=reverse(o[0]['path']);t=T.read(o,l,'VISUAL LANDING',sha256=SHA,page=1,size=[500,400],kind='VAC',styles='published');a=A.read([s],l,bounds=[0,0,500,400],sha256=SHA,page=1);self.assertEqual(read(t,a,f)['rows'][0]['hand'],'MD')
  # Reflect the entire source, including its glyph box and strip evidence.
  for obj in [*o,s]:
   for cmd in obj['path']:
    for p in cmd[1:]:p[1]=300-p[1]
  for label in l:label['y']=300-label['y']
  b=f['labels'][0]['box'];f['labels'][0]['box']=[b[0],300-b[3],b[2],300-b[1]]
  t=T.read(o,l,'VISUAL LANDING',sha256=SHA,page=1,size=[500,400],kind='VAC',styles='published');a=A.read([s],l,bounds=[0,0,500,400],sha256=SHA,page=1);self.assertEqual(read(t,a,f)['rows'][0]['hand'],'MG')
 def test_exact_work_and_output_bounds_then_one_less(self):
  args=reports();r=read(*args);n=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(C,'MAX_CHECKS',r['stats']['checks']),patch.object(C,'MAX_OUTPUT',n),patch.object(C,'MAX_ROWS',1),patch.object(C,'MAX_INPUT_NODES',r['stats']['inputNodes']),patch.object(C,'MAX_INPUT_CHARS',r['stats']['inputChars']):self.assertEqual(read(*args),r)
  for key,val in [('MAX_CHECKS',r['stats']['checks']-1),('MAX_OUTPUT',n-1),('MAX_ROWS',0),('MAX_INPUT_NODES',r['stats']['inputNodes']-1),('MAX_INPUT_CHARS',r['stats']['inputChars']-1)]:
   with patch.object(C,key,val),self.assertRaises(ValueError):read(*args)
 def test_full_32_distinct_rows_then_33_refuses(self):
  # Independent invented drawing figures, not a geographical runway layout.
  def batch(n):
   objects=[];axes=[];labels=[]
   for i in range(n):
    dx,dy=(i%8)*350,(i//8)*350;o,_,_,f=scene();a=copy.deepcopy(reports()[1]['axes'][0]);a['runways']=[f'{i+1:02d}'];a['runwayEvidence'][0]['runway']=a['runways'][0]
    for p in a['diagramPdfXY']:p[0]+=dx;p[1]+=dy
    axes.append(a)
    for j,obj in enumerate(o):
     obj['ref']=('L' if j==1 else 'C')+str(100*i+j)
     for cmd in obj['path']:
      for p in cmd[1:]:p[0]+=dx;p[1]+=dy
    objects.extend(o);label=f['labels'][0];b=label['box'];label['box']=[b[0]+dx,b[1]+dy,b[2]+dx,b[3]+dy];labels.append(label)
   t=T.read(objects,[],'VISUAL LANDING',sha256=SHA,page=1,size=[3000,2000],kind='VAC',styles='published');return t,{'sha256':SHA,'page':1,'axes':axes},{'sha256':SHA,'page':1,'labels':labels}
  self.assertEqual(len(read(*batch(32))['rows']),32)
  with self.assertRaises(ValueError):read(*batch(33))
 def test_no_io_and_independent_previous_product_and_base(self):
  import builtins
  args=reports();expected=json.dumps(read(*args),sort_keys=True)
  with tempfile.TemporaryDirectory() as d:
   for prior in (False,True):
    if prior:
     for name in ('previous.json','aerodromes.json'):(pathlib.Path(d)/name).write_text('{}')
    with patch.object(builtins,'open',side_effect=AssertionError('unexpected IO')):self.assertEqual(json.dumps(read(*args),sort_keys=True),expected)
 def test_whole_original_pdf_both_automatic_entry_points(self):
  import hashlib
  with tempfile.TemporaryDirectory() as d:
   body=original();p=pathlib.Path(d)/'invented.pdf';p.write_bytes(body);entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p),'sha256':hashlib.sha256(body).hexdigest()}}};seed=V.automatic_seed(entry);full=V.extract_automatic(entry)
   self.assertEqual(seed['vac']['captionInterruptionCandidates'],full['vac']['captionInterruptionCandidates']);self.assertEqual([(x['runway'],x['hand']) for x in full['vac']['captionInterruptionCandidates']['VAC'][0]['rows']],[('09','MD')]);self.assertEqual(seed['vac']['mapObservationCandidates'],full['vac']['mapObservationCandidates'])

 def test_source_evidence_budgets_fail_closed_without_poisoning_other_channels(self):
  import hashlib,vac_map_observations as M
  with tempfile.TemporaryDirectory() as d:
   body=original();p=pathlib.Path(d)/'invented.pdf';p.write_bytes(body);entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p),'sha256':hashlib.sha256(body).hexdigest()}}}
   for module,key,channel in ((V,'MAX_CAPTION_SOURCE_CHARS','captionInterruptionCandidates'),(M,'MAX_SOURCE_OUTPUT','mapObservationCandidates')):
    with patch.object(module,key,1):r=V.automatic_seed(entry)
    x=r['vac'][channel]['VAC'][0];self.assertIn('bound',x['detail']);self.assertEqual(x.get('rows',x.get('labels')),[]);self.assertEqual(len(r['vac']['runwayAxisCandidates']['VAC'][0]['axes']),2)

if __name__=='__main__':unittest.main()
