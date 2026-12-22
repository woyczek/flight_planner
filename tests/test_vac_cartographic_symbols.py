"""Invented symbols, named-point text and physical PDF pages only."""
import builtins,copy,hashlib,io,json,math,os,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_cartographic_symbols as S,vac_named_references as P,vac_drawn_tracks as M,vac_trace_geometry as T
from vac_track_geometry import Budget
from test_vac_drawn_tracks import inputs,word
from test_vac_complex_traces import stroke
from test_vac_arrow_path_turns import dart
SHA='a'*64


def circle(ref='C2',center=(145,100),r=9):
 x,y=center;k=r*.55228475
 o=stroke(ref,[['m',[x-r,y]],['c',[x-r,y-k],[x-k,y-r],[x,y-r]],['c',[x+k,y-r],[x+r,y-k],[x+r,y]],['c',[x+r,y+k],[x+k,y+r],[x,y+r]],['c',[x-k,y+r],[x-r,y+k],[x-r,y]],['h']]);o['linewidth']=.7;return o


def scene():
 q=[[100,100],[112,100],[114,104],[116,96],[118,104],[120,96],[122,104],[124,96],[126,100],[130,100]]
 objects=[stroke('C0',[['m',q[0]]]+[['l',p] for p in q[1:]]),dart('C1',[136,100],[1,0]),circle()];objects[0]['linewidth']=1.4
 return objects,[word('Q1',[141,97,149,103])]


def model(objects=None,words=None):
 a,b=scene();objects=a if objects is None else objects;words=b if words is None else words
 d=inputs(objects,words,text='VISUAL APPROACH');d['native']=objects;return M.read(**d)


def raw():
 objects,words=scene();d=inputs(objects,words,text='VISUAL APPROACH');fragments,arrows=M._collect(d['tracks'],d['additional'],SHA,2,'VAC',Budget())
 from vac_track_metadata import captions
 cs,_=captions(d['words'],SHA,2,Budget());return fragments,arrows,cs,objects


def classify(f=None,a=None,c=None,n=None):
 F,A,C,N=raw();return S.classify(F if f is None else f,A if a is None else a,C if c is None else c,N if n is None else n,sha256=SHA,page=2,kind='VAC',budget=Budget())


def note(code='Q1',lat='24',lon='043',ns='N',ew='E'):
 return 'AD 2 ZZZZ TXT 01\nReporting points\n'+code+' Invented place '+lat+'°00\x2700" '+ns+' - '+lon+'°00\x2700" '+ew+'\n'


def resolved(text=None,cal=None):
 r=model()['pointReferences'];points=P.read([note() if text is None else text],sha256=SHA,kind='VAC')
 return P.resolve(r,points,{'longitude':[0,40,500,45],'latitude':[0,25,500,20]} if cal is None else cal,sha256=SHA,page=2,kind='VAC')


class Symbols(unittest.TestCase):
 def test_symbol_and_circle_label_are_metadata_not_drawing(self):
  r=model();self.assertEqual(r['traces'],[]);self.assertEqual(len(r['pointReferences']),1);ref=r['pointReferences'][0];self.assertEqual(ref['target']['id'],'Q1');self.assertFalse(ref['drawable']);self.assertEqual(ref['source']['sha256'],SHA);self.assertEqual(ref['source']['page'],2);self.assertEqual(len(ref['source']['symbolPointsPdf']),10)
 def test_rotated_reflected_positions_and_reverse_paint_order(self):
  for angle,reflect,reverse in [(0,False,True),(.7,False,False),(1.6,True,False),(3,False,True)]:
   objects,words=scene()
   if reverse:
    q=[c[-1] for c in objects[0]['path']];q.reverse();objects[0]['path']=[['m',q[0]]]+[['l',p] for p in q[1:]]
   def transform(p):
    x,y=p[0]-140,p[1]-100;x=-x if reflect else x;return [240+x*math.cos(angle)-y*math.sin(angle),240+x*math.sin(angle)+y*math.cos(angle)]
   for o in objects:
    for c in o['path']:
     for i,p in enumerate(c[1:],1):c[i]=transform(p)
   center=transform([145,100]);words=[word('Q1',[center[0]-4,center[1]-3,center[0]+4,center[1]+3])]
   r=model(objects,words);self.assertEqual(len(r['pointReferences']),1);self.assertEqual(r['pointReferences'][0]['target']['id'],'Q1');self.assertFalse(r['traces'])
 def test_vach_kind_remains_separate(self):
  a,b=scene();d=inputs(a,b,kind='VACH',text='VISUAL APPROACH');d['native']=a;r=M.read(**d);self.assertEqual(r['pointReferences'][0]['chartKind'],'VACH');points=P.read([note().replace('AD 2','AD 3')],sha256=SHA,kind='VACH');self.assertTrue(P.resolve(r['pointReferences'],points,{'longitude':[0,40,500,45],'latitude':[0,25,500,20]},sha256=SHA,page=2,kind='VACH')[0]['link'])
 def test_circle_missing_keeps_target_unknown_not_nearest_word(self):
  a,b=scene();r=model(a[:2],b);self.assertIsNone(r['pointReferences'][0]['target']);self.assertFalse(r['traces'])
 def test_different_nearby_targets_are_ambiguous(self):
  a,b=scene();a.append(circle('C3',(145,104)));b.append(word('Q2',[141,101,149,107]));r=model(a,b);self.assertIsNone(r['pointReferences'][0]['target']);self.assertIn('ambiguous-target-label',r['pointReferences'][0]['unread'])
 def test_only_the_printed_shape_not_arbitrary_zigzags(self):
  a,b=scene();a[0]['path'][4][1][0]=110;r=model(a,b);self.assertFalse(r['pointReferences']);self.assertTrue(r['traces'])
 def test_native_curve_cannot_be_substituted_for_straight_commands(self):
  d=inputs(scene()[0],scene()[1],text='VISUAL APPROACH');d['native']=copy.deepcopy(scene()[0]);d['native'][0]['path'][1]=['c',[105,100],[108,100],[112,100]];r=M.read(**d);self.assertFalse(r['pointReferences']);self.assertTrue(r['traces'])
 def test_legacy_call_without_native_evidence_is_unchanged(self):
  d=inputs(scene()[0],scene()[1],text='VISUAL APPROACH');r=M.read(**d);self.assertNotIn('pointReferences',r);self.assertTrue(r['traces'])
 def test_false_dashed_box_has_cross_mark_proof(self):
  a=stroke('C0',[['m',[100,100]],['l',[107,100]],['l',[107,118]],['l',[100,118]],['l',[100,100]],['h']]);a.update(linewidth=.48,dash=([4,2],0));words=[word('x',[112,100,118,106]),word('x',[112,112,118,118])]
  d=inputs([a],words);d['native']=[a];d['additional']=[{'ink':'black','family':'thin-dash','report':T.read([a],[],'VISUAL LANDING',sha256=SHA,page=2,size=[500,500],kind='VAC',stroke_family='thin-dash',styles='published')}]
  r=M.read(**d);self.assertFalse(r['traces']);self.assertEqual(len(r['cartographicSymbols']),1);self.assertFalse(r['cartographicSymbols'][0]['drawable']);self.assertEqual(len(r['cartographicSymbols'][0]['marks']),2);self.assertEqual(r['cartographicSymbols'][0]['source'],{'sha256':SHA,'page':2,'fragment':'C0:0'})
  d['words']['words']=[];r=M.read(**d);self.assertFalse(r['traces']);self.assertEqual(r['cartographicSymbols'][0]['reason'],'small-dashed-box-without-flight-evidence')
 def test_rectangle_with_own_direction_is_not_excluded(self):
  f={'id':'C0:0','ink':'black','closed':True,'points':[[100,100],[107,100],[107,118],[100,118],[100,100]],'strokePattern':{'array':[4,2]},'strokeWidthPt':.48};marks=[{'text':'x','box':[112,100,118,106]},{'text':'x','box':[112,112,118,118]}]
  self.assertIsNotNone(S._rectangle(f,{},marks,lambda n=1:None));self.assertIsNone(S._rectangle(f,{('black','C1'):{'fragments':['C0:0']}},marks,lambda n=1:None))
 def test_original_inputs_unchanged(self):
  f,a,c,n=raw();before=copy.deepcopy((f,a,c,n));classify(f,a,c,n);self.assertEqual((f,a,c,n),before)
 def test_native_object_bound_exact_and_next(self):
  n=[{'ref':'C'+str(i),'path':[]} for i in range(S.MAX_OBJECTS)];classify([],{},[],n)
  with self.assertRaises(ValueError):classify([],{},[],n+[{'ref':'C9000','path':[]}])
 def test_command_bound_exact_and_next(self):
  n=[{'ref':'C'+str(i),'path':[['h']]*250} for i in range(1000)];classify([],{},[],n);n[-1]['path'].append(['h'])
  with self.assertRaises(ValueError):classify([],{},[],n)
 def test_circle_and_label_bounds_exact_and_next(self):
  n=[circle('C'+str(i)) for i in range(S.MAX_CIRCLES)];classify([],{},[],n)
  with self.assertRaises(ValueError):classify([],{},[],n+[circle('C999')])
  c=[{'text':'A'+str(i),'box':[1,1,3,3]} for i in range(S.MAX_LABELS)];classify([],{},c,[])
  with self.assertRaises(ValueError):classify([],{},c+[{'text':'B999','box':[1,1,3,3]}],[])
 def test_reference_bound_exact_and_next(self):
  F,A,C,N=raw();fragment=F[0];arrow=next(iter(A.values()))
  def make(n):
   fs=[];ars={};ns=[]
   for i in range(n):
    z=copy.deepcopy(fragment);z['id']='C'+str(i)+':0';fs.append(z);r=copy.deepcopy(arrow);r['objectRef']='L'+str(i);r['fragments']=[z['id']];ars[('black',r['objectRef'])]=r;o=copy.deepcopy(N[0]);o['ref']='C'+str(i);ns.append(o)
   return fs,ars,ns
  f,a,n=make(S.MAX_REFERENCES);self.assertEqual(len(classify(f,a,[],n)['references']),S.MAX_REFERENCES)
  f,a,n=make(S.MAX_REFERENCES+1)
  with self.assertRaises(ValueError):classify(f,a,[],n)
 def test_result_and_work_bounds_exact_then_one_less(self):
  r=classify();size=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(S,'MAX_OUTPUT',size):self.assertEqual(classify(),r)
  with patch.object(S,'MAX_OUTPUT',size-1):
   with self.assertRaises(ValueError):classify()
  with patch.object(S,'MAX_WORK',r['stats']['work']):classify()
  with patch.object(S,'MAX_WORK',r['stats']['work']-1):
   with self.assertRaises(ValueError):classify()


class NamedPoints(unittest.TestCase):
 def test_two_position_link_uses_original_text_page(self):
  r=resolved()[0];self.assertEqual(r['link']['positions'],[[41,24],[43,24]]);self.assertIsNone(r['link']['datum']);self.assertEqual(r['link']['targetSources'][0]['page'],1);self.assertFalse(r['drawable']);self.assertTrue(r['link']['requiresReview'])
 def test_all_hemispheres_and_physical_page(self):
  for n,s in [('N',1),('S',-1)]:
   for e,t in [('E',1),('W',-1)]:
    p=P.read(['',note(ns=n,ew=e)],sha256=SHA,kind='VAC')['points'][0];self.assertEqual(p['position'],[43*t,24*s]);self.assertEqual(p['source']['page'],2)
 def test_conflicting_occurrences_are_kept_and_never_chosen(self):
  text=note()+note(lon='044');p=P.read([text],sha256=SHA,kind='VAC');self.assertEqual(len(p['points']),2);r=resolved(text)[0];self.assertIsNone(r['link']);self.assertIn('target-coordinate-conflict',r['unread'])
 def test_missing_scope_or_coordinate_or_conflicting_airports(self):
  for text in ('AD 2 ZZZZ\nReporting points','Reporting points\n'+note().split('\n',2)[-1],note()+'\nAD 2 ZZZY'):
   r=resolved(text)[0];self.assertIsNone(r['link'])
 def test_missing_graticule_and_conflicting_axis_are_explicit(self):
  self.assertIsNone(resolved(cal={})[0]['link']);self.assertIsNone(resolved(note(lat='21'))[0]['link']);self.assertIn('source-axis-target-conflict',resolved(note(lat='21'))[0]['unread'])
 def test_invalid_coordinate_or_row_identity_never_becomes_a_position(self):
  for text in (note(lat='99'),note(lat='124'),note(lon='181'),note().replace('00\x2700"','60\x2700"'),note().replace(' E\n',' EQ2\n')):
   p=P.read([text],sha256=SHA,kind='VAC');self.assertFalse(p['points'])
 def test_oversized_or_degenerate_calibration_cannot_qualify_an_axis(self):
  for x in ([0,40,1e308,45],[0,40,500,40.00000000001],[0,181,500,182],[True,40,500,45]):
   self.assertIsNone(resolved(cal={'longitude':x,'latitude':[0,25,500,20]})[0]['link'])
 def test_foreign_source_or_kind_refuses(self):
  points=P.read([note()],sha256=SHA,kind='VAC');refs=model()['pointReferences']
  for key,value in [('sha256','b'*64),('kind','VACH'),('page',0)]:
   args={'sha256':SHA,'page':2,'kind':'VAC'};args[key]=value
   with self.assertRaises(ValueError):P.resolve(refs,points,{},**args)
 def test_source_text_limits_exact_and_next(self):
  P.read(['']*P.MAX_PAGES,sha256=SHA,kind='VAC')
  with self.assertRaises(ValueError):P.read(['']*(P.MAX_PAGES+1),sha256=SHA,kind='VAC')
  P.read(['x'*P.MAX_TEXT],sha256=SHA,kind='VAC')
  with self.assertRaises(ValueError):P.read(['x'*(P.MAX_TEXT+1)],sha256=SHA,kind='VAC')
  texts=['x'*P.MAX_TEXT]*(P.MAX_TOTAL//P.MAX_TEXT);P.read(texts,sha256=SHA,kind='VAC')
  with self.assertRaises(ValueError):P.read(texts+['x'],sha256=SHA,kind='VAC')
 def test_point_count_exact_and_next(self):
  row=note().split('\n',2)[-1];text='AD 2 ZZZZ\nReporting points\n'+row*P.MAX_POINTS;p=P.read([text],sha256=SHA,kind='VAC');self.assertEqual(len(p['points']),P.MAX_POINTS)
  with self.assertRaises(ValueError):P.read([text+row],sha256=SHA,kind='VAC')
 def test_output_limits_exact_and_one_less(self):
  r=P.read([note()],sha256=SHA,kind='VAC');size=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(P,'MAX_OUTPUT',size):self.assertEqual(P.read([note()],sha256=SHA,kind='VAC'),r)
  with patch.object(P,'MAX_OUTPUT',size-1):
   with self.assertRaises(ValueError):P.read([note()],sha256=SHA,kind='VAC')
 def test_resolution_reference_and_output_bounds_exact_and_next(self):
  refs=model()['pointReferences'];points=P.read([note()],sha256=SHA,kind='VAC');cal={'longitude':[0,40,500,45],'latitude':[0,25,500,20]}
  args={'sha256':SHA,'page':2,'kind':'VAC'}
  r=P.resolve(refs*P.MAX_REFERENCES,points,cal,**args);self.assertEqual(len(r),P.MAX_REFERENCES)
  with self.assertRaises(ValueError):P.resolve(refs*(P.MAX_REFERENCES+1),points,cal,**args)
  r=P.resolve(refs,points,cal,**args);size=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(P,'MAX_OUTPUT',size):self.assertEqual(P.resolve(refs,points,cal,**args),r)
  with patch.object(P,'MAX_OUTPUT',size-1):
   with self.assertRaises(ValueError):P.resolve(refs,points,cal,**args)
 def test_no_io_prior_result_base_or_input_mutation(self):
  a,b=scene();p=P.read([note()],sha256=SHA,kind='VAC');refs=model(a,b)['pointReferences'];before=copy.deepcopy((a,b,p,refs));expected=json.dumps(resolved(),sort_keys=True)
  with tempfile.TemporaryDirectory() as name:
   previous=os.getcwd()
   try:
    os.chdir(name)
    for present in (False,True):
     if present:
      for n in ('previous.json','data/proc/index.json','data/sia/base/points.json'):
       target=pathlib.Path(n);target.parent.mkdir(parents=True,exist_ok=True);target.write_text('{}')
     with patch.object(builtins,'open',side_effect=AssertionError('IO')),patch.object(io,'open',side_effect=AssertionError('IO')):self.assertEqual(json.dumps(resolved(),sort_keys=True),expected)
   finally:os.chdir(previous)
  self.assertEqual((a,b,p,refs),before)


class WholeOriginal(unittest.TestCase):
 def test_both_automatic_apis_keep_reference_and_physical_identity(self):
  import vac_auto as A
  from test_vac_auto_circuits import invented_pdf
  objects,_=scene();v={'size':[360,300],'objects':objects,'labels':[{'text':'Q1','x':141,'y':103}],'extraLines':['AD 2 ZZZZ APP 01','AIRAC EFFECTIVE 2032-01-22']}
  with tempfile.TemporaryDirectory() as name:
   p=pathlib.Path(name)/'invented.pdf';p.write_bytes(invented_pdf(v));entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p)}}};sha=hashlib.sha256(p.read_bytes()).hexdigest()
   for result in (A.automatic_seed(entry),A.extract_automatic(entry)):
    refs=result['vac']['pointReferences'];self.assertEqual(len(refs),1);self.assertEqual(refs[0]['target']['id'],'Q1');self.assertEqual(refs[0]['source']['sha256'],sha);self.assertEqual(refs[0]['source']['page'],1);self.assertIn('target-coordinate-unresolved',refs[0]['unread'])


if __name__=='__main__':unittest.main()
