"""Invented source legend, dash cycles, glider/powered kinds and VACH scopes."""
import copy,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_trace_roles as R,vac_trace_geometry as T,vac_glider_glyphs as G,vac_aircraft_glyphs as A,vac_auto as V
from test_vac_complex_traces import stroke
from test_vac_arrow_path_turns import dart
from test_vac_glider_glyphs import glider
from test_vac_aircraft_glyphs import plane
SHA='f'*64

def scene():
 objects=[]
 for i,(ink,dash) in enumerate((('black',[]),('black',[6,3]),('black',[8,3,1,3]),('green',[]),('purple',[]))):
  color={'black':[0,0,0],'green':[0,.8,0],'purple':[.7,0,.7]}[ink];o=stroke('L'+str(i),[['m',[100,100+50*i]],['l',[150,100+50*i]]]);o.update(stroking_color=color,dash=(dash,0));arrow=dart('C'+str(90+i),[140,100+50*i],[1,0]);arrow['non_stroking_color']=color;objects.extend([o,arrow])
 sample=stroke('L5',[['m',[20,350]],['l',[40,350]]]);sample['dash']=([8,3,1,3],0);objects.append(sample);objects.append(dict(stroke('L6',[['m',[100,400]],['l',[150,400]]]),stroking_color=[0,.8,0],dash=([],0)))
 words={'sha256':SHA,'page':1,'words':[{'text':'Towing','box':[42,345,62,352]},{'text':'ACFT','box':[64,345,82,352]}]};return objects,words

def reports(objects=None,kind='VAC'):
 o,_=scene();return {ink:T.read(o if objects is None else objects,[],'VISUAL LANDING',sha256=SHA,page=1,size=[500,500],kind=kind,styles='published',ink=ink) for ink in ('black','green','purple')}

def read(tracks=None,words=None,glyphs=(),kind='VAC',circuits=()):return R.read(reports(kind=kind) if tracks is None else tracks,scene()[1] if words is None else words,glyphs,sha256=SHA,page=1,kind=kind,text='VISUAL LANDING',circuits=circuits)
def rows(r):return {x['fragment']:x for x in r['rows']}

def shifted_glider(y=150):
 obj=glider()
 for c in obj['path']:
  for p in c[1:]:x,z=p[0]-200,p[1]-200;p[:]=[92+z,y-x]
 return G.read([obj],sha256=SHA,page=1)

class TraceRoles(unittest.TestCase):
 def test_role_table_and_dash_dot_source_legend_are_read_without_defaults(self):
  r=read();s=rows(r);self.assertEqual(set(r),{'schema','sha256','page','chartKind','frame','rows','legends','unresolved','stats','requiresReview','unread'});self.assertEqual(s['L0:0']['role'],'circuit');self.assertIsNone(s['L0:0']['preferred']);self.assertEqual(s['L1:0']['style'],'dashed');self.assertEqual(s['L1:0']['alternatives'],['non-preferred-alternative','glider-circuit']);self.assertEqual((s['L2:0']['role'],s['L2:0']['family']),('category-specific','towing'));self.assertEqual(s['L3:0']['family'],'helicopter');self.assertEqual(s['L4:0']['role'],'departure');self.assertEqual(s['L6:0']['role'],'unknown');self.assertNotIn('L5:0',s);self.assertEqual(r['legends'][0]['fragment'],'L5:0')
 def test_glider_and_powered_dash_have_different_preference_semantics(self):
  r=rows(read(glyphs=[shifted_glider()]));self.assertEqual((r['L1:0']['family'],r['L1:0']['role']),('glider','circuit'));self.assertIsNone(r['L1:0']['preferred'])
  objects=plane()
  for o in objects:
   for c in o['path']:
    for p in c[1:]:p[1]+=50
  glyphs=A.read(objects,sha256=SHA,page=1,bounds=[0,0,500,500]);r=rows(read(glyphs=[glyphs]));self.assertEqual((r['L1:0']['family'],r['L1:0']['role'],r['L1:0']['preferred']),('powered-aircraft','alternative-circuit',False))
 def test_towing_is_more_specific_than_powered_and_glider_conflicts_are_retained(self):
  objects=plane()
  for o in objects:
   for c in o['path']:
    for p in c[1:]:p[1]+=100
  glyphs=A.read(objects,sha256=SHA,page=1,bounds=[0,0,500,500]);r=rows(read(glyphs=[glyphs]));self.assertEqual(r['L2:0']['family'],'towing');self.assertEqual(len(r['L2:0']['source']['categoryEvidence']),2)
  for o in objects:
   for c in o['path']:
    for p in c[1:]:p[1]-=50
  glyphs=A.read(objects,sha256=SHA,page=1,bounds=[0,0,500,500]);r=rows(read(glyphs=[glyphs,shifted_glider()]));self.assertEqual(r['L1:0']['family'],'unknown');self.assertIn('aircraft-category-conflict',r['L1:0']['unread']);self.assertIsNone(r['L1:0']['preferred'])
 def test_a_different_or_missing_dash_dot_legend_never_defaults_to_towing(self):
  w=scene()[1];w['words']=[{'text':'Gliders','box':[42,345,82,352]}];self.assertEqual(rows(read(words=w))['L2:0']['family'],'glider')
  w['words']=[];r=rows(read(words=w));self.assertEqual(r['L2:0']['family'],'unknown');self.assertEqual(r['L2:0']['style'],'dash-dot');self.assertIn('aircraft-category-unread',r['L2:0']['unread']);self.assertNotIn('stroke-pattern-unread',r['L2:0']['unread'])
 def test_kerned_legend_words_are_ordered_by_their_actual_boxes(self):
  w=scene()[1];w['words']=[{'text':v,'box':[42+4*i,345,45+4*i,352]} for i,v in enumerate('TowingACFT')];self.assertEqual(rows(read(words=w))['L2:0']['family'],'towing');self.assertEqual(rows(read(words={**w,'words':list(reversed(w['words']))}))['L2:0']['family'],'towing')
 def test_vach_heading_is_its_own_scope_not_a_vac_category_override(self):
  w=scene()[1];w['words'].append({'text':'HELIPORT','box':[10,10,80,20]});self.assertEqual(rows(read(words=w,kind='VACH'))['L0:0']['family'],'helicopter');self.assertEqual(rows(read(words=w,kind='VAC'))['L0:0']['family'],'unknown');self.assertEqual(read(kind='VACH')['chartKind'],'VACH');self.assertEqual(rows(read(kind='VACH'))['L0:0']['family'],'helicopter')
 def test_black_legend_does_not_assign_a_category_to_other_inks(self):
  t=reports()
  for f in t['purple']['fragments']:f['strokePattern']={'array':[8,3,1,3],'phase':0}
  r=rows(read(tracks=t));self.assertEqual(r['L4:0']['role'],'departure');self.assertEqual(r['L4:0']['family'],'unknown')
  t['green']['fragments'][0]['id']='L0:0';t['green']['fragments'][0]['objectRef']='L0'
  with self.assertRaises(ValueError):read(tracks=t)
 def test_pattern_odd_cycle_phase_dash_dot_and_unread_forms(self):
  for arr,value in (([],'solid'),([6],'dashed'),([0,3],'dashed'),([8,3,1,3],'dash-dot'),([1,3,8,3],'dash-dot'),([8,3,4,3],'unread'),([6,0],'unread')):self.assertEqual(R.pattern({'array':arr,'phase':7},1.4),value)
  for arr in ([0,0],[float('nan'),3]):
   with self.assertRaises(ValueError):R.pattern({'array':arr,'phase':0},1.4)
 def test_glyph_binding_is_bounded_and_unambiguous(self):
  for offset,family in ((3,'glider'),(3.000001,'unknown')):self.assertEqual(rows(read(glyphs=[shifted_glider(150+offset)]))['L1:0']['family'],family)
  w=scene()[1];w['words']=[{'text':'HELICOPTERS','box':[42,345,100,352]}];r=rows(read(words=w,kind='VACH'));self.assertEqual(r['L2:0']['family'],'helicopter')
 def test_cyclic_pattern_and_repeated_period_keep_the_same_legend(self):
  t=reports();f=next(x for x in t['black']['fragments'] if x['id']=='L2:0');f['strokePattern']={'array':[1,3,8,3,1,3,8,3],'phase':5};r=rows(read(tracks=t));self.assertEqual(r['L2:0']['family'],'towing');self.assertEqual(r['L2:0']['source']['path']['strokePattern'],f['strokePattern'])
 def test_short_dash_channel_merges_native_evidence_without_duplicate_or_bridge(self):
  objects,_=scene();obj=stroke('L7',[['m',[100,450]],['l',[150,450]]]);obj.update(linewidth=2.2,dash=([.05,4],0));objects.extend([obj,dart('C97',[140,450],[1,0])]);extra=T.read(objects,[],'VISUAL LANDING',sha256=SHA,page=1,size=[500,500],kind='VAC',styles='published',stroke_family='short-dash');before=copy.deepcopy(extra);r=R.read(reports(),scene()[1],[],sha256=SHA,page=1,kind='VAC',text='VISUAL LANDING',additional_black=extra);self.assertEqual(extra,before);s=rows(r);self.assertEqual(s['L7:0']['style'],'dashed');self.assertEqual(s['L7:0']['role'],'circuit');self.assertEqual(sum(v['fragment']=='L0:0' for v in r['rows']),1)
  extra['fragments'][0]['commands'][1][1]=[333,333]
  with self.assertRaises(ValueError):R.read(reports(),scene()[1],[],sha256=SHA,page=1,kind='VAC',text='VISUAL LANDING',additional_black=extra)
 def test_full_fragment_bound_then_excess(self):
  t=reports()
  for color_index,(ink,report) in enumerate(t.items()):
   template=copy.deepcopy(report['fragments'][0]);report['arrows']=[];report['fragments']=[]
   for i in range(512):
    f=copy.deepcopy(template);f.update(id='L'+str(i+512*color_index)+':0',objectRef='L'+str(i+512*color_index));report['fragments'].append(f)
  r=read(tracks=t,words={'sha256':SHA,'page':1,'words':[]});self.assertEqual(len(r['rows']),1536)
  t['black']['fragments'].append(copy.deepcopy(t['black']['fragments'][0]))
  with self.assertRaises(ValueError):read(tracks=t)
 def test_foreign_source_malformed_commands_and_word_positions_refuse(self):
  for field,val in (('page',2),('sha256','a'*64)):
   w=scene()[1];w[field]=val
   with self.assertRaises(ValueError):read(words=w)
  t=reports();t['black']['fragments'][0]['commands'][1]=['unknown',[10,10]]
  with self.assertRaises(ValueError):read(tracks=t)
  with self.assertRaises(ValueError):R.read(reports(),scene()[1],[],sha256=SHA,page=1,kind='VAC',text='Invented unrelated drawing')
  w=scene()[1];w['words'][0]['box'][0]=float('nan')
  with self.assertRaises(ValueError):read(words=w)
 def test_exact_work_and_output_bounds_then_excess(self):
  r=read();n=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(R,'MAX_CHECKS',r['stats']['checks']),patch.object(R,'MAX_OUTPUT',n):self.assertEqual(read(),r)
  for key,val in (('MAX_CHECKS',r['stats']['checks']-1),('MAX_OUTPUT',n-1)):
   with patch.object(R,key,val),self.assertRaises(ValueError):read()
 def test_full_word_limit_then_next_word_refuses(self):
  w={'sha256':SHA,'page':1,'words':[{'text':'Unrelated','box':[10,400,40,405]}]*4096};self.assertEqual(read(words=w)['stats']['words'],4096);w['words'].append(w['words'][0])
  with self.assertRaises(ValueError):read(words=w)
 def test_no_io_no_mutation_and_no_prior_base_feedback(self):
  import builtins
  t,w=reports(),scene()[1];saved=copy.deepcopy((t,w));expected=json.dumps(read(t,w),sort_keys=True)
  with tempfile.TemporaryDirectory() as d:
   for prior in (False,True):
    if prior:
     for name in ('previous.json','aerodromes.json'):(pathlib.Path(d)/name).write_text('{}')
    with patch.object(builtins,'open',side_effect=AssertionError('unexpected IO')):self.assertEqual(json.dumps(read(t,w),sort_keys=True),expected)
  self.assertEqual((t,w),saved)
 def test_whole_pdf_both_apis_keep_vac_and_vach_facts_separate(self):
  import io,hashlib
  from pypdf import PdfReader,PdfWriter
  from pypdf.generic import DecodedStreamObject,NameObject
  from test_vac_caption_mask_turns import original
  pdf=PdfReader(io.BytesIO(original()));writer=PdfWriter();writer.add_page(pdf.pages[0]);p=writer.pages[0];ops=['BT /F1 7 Tf 1 0 0 1 10 370 Tm (HELIPORT) Tj ET','0 G 1.4 w [8 3 1 3] 0 d 20 200 m 40 200 l S','BT /F1 7 Tf 1 0 0 1 42 198 Tm (Towing ACFT) Tj ET','0 G 1.4 w [8 3 1 3] 0 d 120 180 m 220 180 l S'];stream=DecodedStreamObject();stream.set_data(p.get_contents().get_data()+b'\n'+'\n'.join(ops).encode('ascii'));p[NameObject('/Contents')]=writer._add_object(stream);body=io.BytesIO();writer.write(body)
  with tempfile.TemporaryDirectory() as d:
   path=pathlib.Path(d)/'invented.pdf';path.write_bytes(body.getvalue());second=pathlib.Path(d)/'invented-vach.pdf';second.write_bytes(body.getvalue()+b'\n% distinct fabricated original\n');source={'file':str(path),'sha256':hashlib.sha256(body.getvalue()).hexdigest()};other={'file':str(second),'sha256':hashlib.sha256(second.read_bytes()).hexdigest()};entry={'icao':'ZZZZ','sources':{'VAC':source,'VACH':other}};seed=V.automatic_seed(entry);full=V.extract_automatic(entry)
   self.assertEqual(seed['vac']['traceRoleCandidates'],full['vac']['traceRoleCandidates']);self.assertEqual(set(full['vac']['traceRoleCandidates']),{'VAC','VACH'});self.assertNotEqual(full['vac']['traceRoleCandidates']['VAC'][0]['sha256'],full['vac']['traceRoleCandidates']['VACH'][0]['sha256'])
   for kind in ('VAC','VACH'):
    report=full['vac']['traceRoleCandidates'][kind][0];self.assertNotIn('detail',report);self.assertTrue(any(x['family']=='towing' for x in report['rows']));self.assertTrue(all(x['source']['chartKind']==kind for x in report['rows']))
   self.assertTrue(any(x['family']=='helicopter' and x['role']=='circuit' for x in full['vac']['traceRoleCandidates']['VACH'][0]['rows']))
   with patch.object(G,'MAX_CHECKS',0):partial=V.automatic_seed(entry)
   self.assertTrue(any(x['family']=='towing' for x in partial['vac']['traceRoleCandidates']['VAC'][0]['rows']));self.assertIn('glider-detector-unread',partial['vac']['traceRoleCandidates']['VAC'][0]['unread'])
   with patch.object(R,'MAX_SOURCE_OUTPUT',1):refused=V.automatic_seed(entry)
   self.assertEqual(refused['vac']['traceRoleCandidates']['VAC'][0]['rows'],[]);self.assertIn('bound',refused['vac']['traceRoleCandidates']['VAC'][0]['detail'])

if __name__=='__main__':unittest.main()
