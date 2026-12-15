"""Invented positioned route legends: explicit ARR is not a circuit."""
import copy,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'))
import vac_route_legends as L
SHA='a'*64
PAT={'array':[8,2,1,2],'phase':0}
def role(ref,a,b,aviation=False):
 return {'fragment':ref,'ink':'black','source':{'path':{'id':ref,'commands':[['m',a],['l',b]],'strokePattern':copy.deepcopy(PAT),'strokeWidthPt':1},'aviationEvidence':{'arrow':aviation,'circuit':False}}}
def inputs(label='ARR ACFT point N RWY14'):
 return {'sha256':SHA,'page':2,'chartKind':'VAC','rows':[role('L0:0',[100,100],[160,100]),role('L1:0',[200,200],[230,250],True)]},{'sha256':SHA,'page':2,'words':[{'text':label,'box':[95,105,165,113]}]}
def read(*args,**kw):return L.read(*(args or inputs(**kw)))
class RouteLegends(unittest.TestCase):
 def test_explicit_arrival_and_departure_keep_point_runway_source_role(self):
  for action,role_ in [('ARR','arrival'),('DEP','departure')]:
   x=read(label=action+' ACFT point N RWY14');self.assertEqual(len(x['rows']),1);r=x['rows'][0];self.assertEqual((r['fragment'],r['role'],r['point'],r['runways']),('L1:0',role_,'N',['14']));self.assertEqual(r['family'],'unknown');self.assertFalse(r['source']['geometryAdded']);self.assertTrue(r['requiresReview'])
 def test_missing_caption_solid_or_wrong_style_cannot_label_a_route(self):
  for what in ('caption','solid','width'):
   r,w=inputs()
   if what=='caption':w['words']=[]
   if what=='solid':r['rows'][1]['source']['path']['strokePattern']={'array':[],'phase':0}
   if what=='width':r['rows'][1]['source']['path']['strokeWidthPt']=2
   self.assertEqual(read(r,w)['rows'],[])
 def test_conflicting_same_pattern_legends_never_choose_one(self):
  r,w=inputs();r['rows'].append(role('L2:0',[100,200],[160,200]));w['words'].append({'text':'ARR ACFT point S RWY32','box':[95,205,165,213]});x=read(r,w);self.assertEqual(x['rows'],[]);self.assertEqual(x['unresolved'][0]['reason'],'conflicting-route-legends')
 def test_exact_sample_length_and_gap_then_outside(self):
  for length,count in [(8,1),(100,1),(7.999,0),(100.001,0)]:
   r,w=inputs();r['rows'][0]['source']['path']['commands'][1][1]=[100+length,100];w['words'][0]['box']=[100+length/2-2,120,100+length/2+2,128];self.assertEqual(len(read(r,w)['rows']),count)
  r,w=inputs();w['words'][0]['box']=[95,120.001,165,128.001];self.assertEqual(read(r,w)['rows'],[])
 def test_damaged_or_foreign_source_named_refusal(self):
  for what in ('hash','box','duplicate','pattern','word-type'):
   r,w=inputs()
   if what=='hash':w['sha256']='b'*64
   if what=='box':w['words'][0]['box'][0]=float('nan')
   if what=='duplicate':r['rows']*=2
   if what=='pattern':r['rows'][0]['source']['path']['strokePattern']['array']=[float('inf')]
   if what=='word-type':w['words'][0]['text']=[]
   with self.assertRaises(ValueError,msg=what):read(r,w)
 def test_4096_words_1536_paths_and_next(self):
  r,w=inputs();w['words']=[{'text':'invented','box':[i,10,i+1,11]} for i in range(4096)];r['rows']=[role('L'+str(i)+':0',[i,200],[i+1,210],True) for i in range(1536)];self.assertEqual(read(r,w)['stats']['words'],4096);self.assertEqual(read(r,w)['stats']['paths'],1536)
  with self.assertRaises(ValueError):read(r,{**w,'words':w['words']+[{'text':'x','box':[0,0,1,1]}]})
  with self.assertRaises(ValueError):read({**r,'rows':r['rows']+[role('L9999:0',[0,0],[1,1])]},w)
 def test_64_labels_and_one_more(self):
  r,w=inputs();r['rows']=[];w['words']=[{'text':'ARR ACFT point N RWY14','box':[100,i*20,170,i*20+8]} for i in range(64)];self.assertEqual(read(r,w)['stats']['labels'],64)
  with self.assertRaises(ValueError):read(r,{**w,'words':w['words']+[{'text':'ARR ACFT point N RWY14','box':[100,1300,170,1308]}]})
 def test_exact_work_and_output_then_one_less(self):
  x=read();n=len(json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  for key,val in [('MAX_CHECKS',x['stats']['checks']),('MAX_OUTPUT',n)]:
   with patch.object(L,key,val):self.assertEqual(read(),x)
   with patch.object(L,key,val-1),self.assertRaises(ValueError):read()
 def test_no_io_deterministic_without_prior_product_or_base_preserves_positions(self):
  import builtins
  args=inputs();saved=copy.deepcopy(args);expected=json.dumps(read(*args),sort_keys=True)
  with tempfile.TemporaryDirectory() as d:
   for prior in (False,True):
    if prior:
     for name in ('previous.json','aerodromes.json'):(pathlib.Path(d)/name).write_text('{}')
    with patch.object(builtins,'open',side_effect=AssertionError('IO')):self.assertEqual(json.dumps(read(*args),sort_keys=True),expected)
  self.assertEqual(args,saved)
 def test_whole_pdf_both_apis_keep_explicit_arrival_separate(self):
  import io,hashlib,vac_auto as V
  from pypdf import PdfReader,PdfWriter
  from pypdf.generic import DecodedStreamObject,NameObject
  from test_vac_caption_mask_turns import original
  pdf=PdfReader(io.BytesIO(original()));w=PdfWriter();w.add_page(pdf.pages[0]);p=w.pages[0];ops=b'\n0 G 1.4 w [8 2 1 2] 0 d 180 180 m 240 180 l S 220 150 m 260 125 l S BT /F1 7 Tf 1 0 0 1 174 167 Tm (ARR ACFT point N RWY14) Tj ET';stream=DecodedStreamObject();stream.set_data(p.get_contents().get_data()+ops);p[NameObject('/Contents')]=w._add_object(stream);body=io.BytesIO();w.write(body)
  with tempfile.TemporaryDirectory() as d:
   path=pathlib.Path(d)/'invented.pdf';path.write_bytes(body.getvalue());entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(path),'sha256':hashlib.sha256(body.getvalue()).hexdigest()}}};a=V.automatic_seed(entry);b=V.extract_automatic(entry);x=b['vac']['routeLegendCandidates'];self.assertEqual(a['vac']['routeLegendCandidates'],x);self.assertTrue(any(r['role']=='arrival' and r['point']=='N' and r['runways']==['14'] for p in x['VAC'] for r in p['rows']));self.assertTrue(all(r['family']=='unknown' for p in x['VAC'] for r in p['rows']));self.assertTrue(all(r['sourceRole']=='unqualified-turn' for r in b['vac']['circuits']))
   with patch.object(V,'MAX_ROUTE_LEGEND_SOURCE_CHARS',1):refused=V.automatic_seed(entry)
   self.assertEqual(refused['vac']['routeLegendCandidates']['VAC'][0]['rows'],[]);self.assertIn('bound',refused['vac']['routeLegendCandidates']['VAC'][0]['detail'])
if __name__=='__main__':unittest.main()
