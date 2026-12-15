"""Invented, explicitly selected style grammar; never infer it from a country."""
import copy,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'))
import vac_drawing_conventions as C
import vac_family_directions as D
SHA='a'*64

def inputs(pattern=None,width=1.4):
 f={'id':'C0:0','strokePattern':{'array':[6,3] if pattern is None else pattern,'phase':0},'strokeWidthPt':width};role={'fragment':'C0:0','ink':'black','family':'unknown','style':'dashed' if f['strokePattern']['array'] else 'solid','role':'circuit','source':{'path':f}};r={'sha256':SHA,'page':2,'chartKind':'VAC','rows':[role]};rows=[{'sha256':SHA,'page':2,'chartKind':'VAC','runway':'18','hand':'MD','source':{'turnRef':'C0','turnRefs':['C0:0']}}];return r,rows
def read(*args,convention=C.CONVENTION,**kw):return C.read(*(args or inputs(**kw)),convention=convention)
class DrawingConventions(unittest.TestCase):
 def test_no_implicit_convention_or_country_dispatch(self):
  x=read(convention=None);self.assertEqual(x['rows'],[]);self.assertIn('drawing-convention-not-selected',x['unread'])
  with patch.object(C,'MAX_OUTPUT',1),self.assertRaises(ValueError):read(convention=None)
 def test_selected_long_dash_and_solid_in_both_hands(self):
  for pat,family in [([6,3],'glider'),([],'powered-aircraft')]:
   for hand in ('MG','MD'):
    r,rows=inputs(pat);rows[0]['hand']=hand;x=read(r,rows);self.assertEqual(x['rows'][0]['family'],family);self.assertEqual(x['rows'][0]['hand'],hand);self.assertEqual(x['rows'][0]['sharedUse'],'unqualified');self.assertTrue(x['requiresReview'])
 def test_dot_thin_other_patterns_and_arrival_role_stay_unread(self):
  for pat,width in [([.028,4.535],2.26),([2,1],.35),([6,6],1.4),([8,2,1,2],1.4)]:self.assertEqual(read(pattern=pat,width=width)['rows'],[])
  r,rows=inputs();rows[0]['unread']=['arrival-or-circuit-role-unqualified'];self.assertEqual(read(r,rows)['rows'],[])
 def test_exact_pattern_bounds_and_one_beyond(self):
  for pat,n in [([5.75,2.75],1),([6.25,3.25],1),([5.749,3],0),([6,3.251],0)]:self.assertEqual(len(read(pattern=pat)['rows']),n)
  self.assertEqual(len(read(pattern=[6,3,6,3])['rows']),1)
 def test_explicit_category_conflict_not_erased(self):
  r,rows=inputs();r['rows'][0]['family']='powered-aircraft';x=read(r,rows);self.assertEqual(x['rows'],[]);self.assertEqual(x['unresolved'][0]['reason'],'explicit-category-disagrees')
 def test_scope_and_explicit_family_have_precedence_in_summary(self):
  r,rows=inputs();x=read(r,rows);p={'pdfPage':2,'circuits':rows,'traceRoleEvidence':r,'drawingConventionEvidence':x};f=D.read([p],sha256=SHA,kind='VAC')['runways'][0];self.assertEqual(f['families'][0]['family'],'glider');self.assertEqual(f['verdict'],'doute');self.assertIsNone(f['preferredHand'])
  r['rows'][0]['family']='powered-aircraft';f=D.read([p],sha256=SHA,kind='VAC')['runways'][0];self.assertEqual(f['families'][0]['family'],'powered-aircraft');x['convention']=None
  with self.assertRaises(ValueError):D.read([p],sha256=SHA,kind='VAC')
 def test_full_path_and_hand_input_bounds_then_excess(self):
  r,rows=inputs();r['rows']=[{**copy.deepcopy(r['rows'][0]),'fragment':'C'+str(i)+':0','source':{'path':{'id':'C'+str(i)+':0','strokePattern':{'array':[6,3],'phase':0},'strokeWidthPt':1.4}}} for i in range(1536)];self.assertEqual(read(r,[])['stats']['paths'],1536)
  with self.assertRaises(ValueError):read({**r,'rows':r['rows']+[r['rows'][0]]},[])
  r,rows=inputs();self.assertEqual(read(r,rows*32)['stats']['indications'],32)
  with self.assertRaises(ValueError):read(r,rows*33)
 def test_actual_128_bindings_then_next_refusal(self):
  r,rows=inputs();template=r['rows'][0];r['rows']=[];rows=[]
  for i in range(32):
   refs=[]
   for j in range(4):
    ref='C'+str(i*4+j)+':0';z=copy.deepcopy(template);z['fragment']=ref;z['source']['path']['id']=ref;r['rows'].append(z);refs.append(ref)
   rows.append({'sha256':SHA,'page':2,'chartKind':'VAC','runway':f'{i+1:02d}','hand':'MD','source':{'turnRefs':refs}})
  self.assertEqual(len(read(r,rows)['rows']),128);z=copy.deepcopy(template);z['fragment']='C999:0';z['source']['path']['id']='C999:0';r['rows'].append(z);rows[0]['source']['turnRefs'].append('C999:0')
  with self.assertRaises(ValueError):read(r,rows)
 def test_exact_work_and_output_then_one_less(self):
  x=read();n=len(json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  for key,val in [('MAX_CHECKS',x['stats']['checks']),('MAX_OUTPUT',n)]:
   with patch.object(C,key,val):self.assertEqual(read(),x)
   with patch.object(C,key,val-1),self.assertRaises(ValueError):read()
 def test_bad_convention_source_or_pattern_refuses(self):
  with self.assertRaises(ValueError):read(convention='invented')
  for field,value in [('sha256','b'*64),('page',3)]:
   r,rows=inputs();rows[0][field]=value
   with self.assertRaises(ValueError):read(r,rows)
  r,rows=inputs();r['rows'][0]['source']['path']['strokePattern']['array']=[float('nan')]
  with self.assertRaises(ValueError):read(r,rows)
 def test_repeat_without_io_prior_product_or_base_preserves_source(self):
  import builtins
  args=inputs();saved=copy.deepcopy(args);expected=json.dumps(read(*args),sort_keys=True)
  with tempfile.TemporaryDirectory() as d:
   for prior in (False,True):
    if prior:
     for name in ('previous.json','aerodromes.json'):(pathlib.Path(d)/name).write_text('{}')
    with patch.object(builtins,'open',side_effect=AssertionError('IO')):self.assertEqual(json.dumps(read(*args),sort_keys=True),expected)
  self.assertEqual(args,saved)
 def test_whole_pdf_both_apis_explicit_selection_and_cache_identity(self):
  import hashlib,vac_auto as V
  from vac_source_contract import reader_cache_key
  from test_vac_caption_mask_turns import original
  with tempfile.TemporaryDirectory() as d:
   path=pathlib.Path(d)/'invented.pdf';body=original();path.write_bytes(body);entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(path),'sha256':hashlib.sha256(body).hexdigest()}}};default=V.extract_automatic(entry);self.assertTrue(all(not p['rows'] for p in default['vac']['drawingConventionCandidates']['VAC']));key=reader_cache_key(entry,'vac_auto',V.CIRCUIT_READING);entry['sources']['VAC']['drawingConvention']=C.CONVENTION;a=V.automatic_seed(entry);b=V.extract_automatic(entry);self.assertEqual(a['vac']['drawingConventionCandidates'],b['vac']['drawingConventionCandidates']);self.assertTrue(any(p['rows'] for p in b['vac']['drawingConventionCandidates']['VAC']));self.assertNotEqual(key,reader_cache_key(entry,'vac_auto',V.CIRCUIT_READING));self.assertEqual(default['source']['sha256'],b['source']['sha256'])
   with patch.object(V,'MAX_CONVENTION_SOURCE_CHARS',1):refused=V.automatic_seed(entry)
   self.assertEqual(refused['vac']['drawingConventionCandidates']['VAC'][0]['rows'],[]);entry['sources']['VAC']['drawingConvention']='invented'
   with self.assertRaises(ValueError):V.automatic_seed(entry)
if __name__=='__main__':unittest.main()
