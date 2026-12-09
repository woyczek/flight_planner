"""Invented native diagrams and procedure thresholds; no real source extracts."""
import copy,hashlib,json,pathlib,sys,tempfile,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'))
import vac_auto as A
from test_vac_auto_circuits import fixture,read,invented_pdf


def detectors(v):return A.circuit_family_detectors(v['objects'],v['labels'],v['text'],read(v),1)

def loop():
 v=fixture();v['objects']=v['objects'][:1];v['objects'][0]['path']=[['m',[90,100]],['l',[80,96]],['l',[82,100]],['l',[80,104]],['h']]
 v['objects'].append({'ref':'C9','stroke':True,'fill':False,'stroking_color':[0,0,0],'linewidth':1.4,'path':[['m',[60,100]],['l',[110,100]],['l',[110,140]],['l',[50,140]],['l',[50,100]],['h']]})
 return v

def proof():
 return {'sha256':'a'*64,'cycle':'2030-01-03','allPagesRead':True,'textComplete':True,'pageImage':False,'runwayMatched':True,'vectorPlanche':True,'referenceProtocol':A.CIRCUIT_REFERENCE_PROTOCOL,'textMentions':False,'detectors':{name:{'state':'rien','hands':[],'evidence':[]} for name in A.CIRCUIT_FAMILIES}}

def procedure(rows=None):
 return {'schema':1,'icao':'ZZZZ','cycle':'2030-01-03','procedures':[],'runways':rows if rows is not None else [{'id':'09','lat':49.99,'lon':30.01,'source':'eaip'},{'id':'27','lat':49.99,'lon':30.02,'source':'eaip'}]}

def body(doc):return json.dumps(doc).encode()

class Families(unittest.TestCase):
 def test_fork_pair_and_positioned_hands(self):
  v=fixture();r=detectors(v);self.assertEqual(r['fourche-finale']['state'],'signe');self.assertEqual(r['fourche-finale']['hands'],['MD','MG']);self.assertEqual({e['runway'] for e in r['fourche-finale']['evidence']},{'13'})
  v['objects']=v['objects'][:2];self.assertEqual(detectors(v)['fourche-finale']['state'],'rien')
 def test_loop_pair_and_arrow_pair(self):
  v=loop();r=detectors(v);self.assertEqual(r['boucle']['state'],'signe');self.assertEqual(r['fleches']['state'],'signe');self.assertEqual(len(r['boucle']['hands']),1);self.assertEqual(r['boucle']['evidence'][0]['boundsPdf'],[50,100,110,140])
  v['objects'].pop();r=detectors(v);self.assertEqual(r['boucle']['state'],'rien');self.assertEqual(r['fleches']['state'],'rien')
 def test_loop_mirror_reverses_turn_not_paint_order(self):
  v=loop();hand=detectors(v)['boucle']['hands']
  for o in v['objects']:
   for command in o['path']:
    for p in command[1:]:p[1]=240-p[1]
  self.assertNotEqual(detectors(v)['boucle']['hands'],hand)
 def test_written_pair_retains_runway_and_never_resolves_free_prose(self):
  v=fixture();v['text']='VISUAL LANDING\nTour de piste piste 13 main droite';r=detectors(v)['mention-ecrite'];self.assertEqual(r['hands'],['MD']);self.assertEqual(r['evidence'][0]['runways'],['13'])
  v['text']='VISUAL LANDING\nInvented apron building';self.assertEqual(detectors(v)['mention-ecrite']['state'],'rien')
  v['text']='VISUAL LANDING\nCircuit restrictions are invented';self.assertEqual(detectors(v)['mention-ecrite']['hands'],[]);self.assertEqual(detectors(v)['mention-ecrite']['state'],'signe')
 def test_threshold_chevron_and_unattached_dart_are_not_direction_arrows(self):
  v=fixture();v['objects']=v['objects'][:1];self.assertEqual(detectors(v)['fleches']['state'],'rien')
 def test_input_and_command_bounds_fail_closed(self):
  v=fixture();v['objects'][0]['path'][0].append([0,0])
  with self.assertRaises(ValueError):detectors(v)
  v=fixture();v['text']='x'*200001
  with self.assertRaises(ValueError):detectors(v)
 def test_written_line_exact_bound_and_next(self):
  v=fixture();v['text']='x'*500;detectors(v);v['text']+='x'
  with self.assertRaises(ValueError):detectors(v)
 def test_north_south_are_searched(self):
  for text in ("a l'est de la piste","a l'ouest de la piste","a l'nord de la piste","a l'sud de la piste",'au nord de la piste','au sud de la piste','north of runway','south of the runway'):
   v=fixture();v['text']='VISUAL LANDING\n'+text;self.assertEqual(detectors(v)['mention-ecrite']['state'],'signe')

 def test_family_path_exact_bound_and_next(self):
  v=fixture();v['objects']=[{'ref':'C0','stroke':True,'fill':False,'stroking_color':[0,0,0],'linewidth':1.4,'path':[['m',[0,0]]]+[['l',[i,0]] for i in range(1,128)]}];detectors(v);v['objects'][0]['path'].append(['l',[128,0]])
  with self.assertRaises(ValueError):detectors(v)
 def test_loop_candidate_exact_bound_and_next(self):
  v=loop();base=v['objects'][1];v['objects']=[dict(copy.deepcopy(base),ref='C'+str(i)) for i in range(32)];self.assertEqual(len(detectors(v)['boucle']['evidence']),32);v['objects'].append(dict(copy.deepcopy(base),ref='C99'))
  with self.assertRaises(ValueError):detectors(v)
 def test_written_evidence_exact_bound_and_next(self):
  v=fixture();v['text']='TDP\n'*256;self.assertEqual(len(detectors(v)['mention-ecrite']['evidence']),256);v['text']+='TDP'
  with self.assertRaises(ValueError):detectors(v)

class Verdicts(unittest.TestCase):
 def test_five_closed_verdicts(self):
  for hands,expected in (([],'absence'),(['MG'],'main-gauche'),(['MD'],'main-droite'),(['MG','MD'],'deux-mains')):
   p=proof()
   if hands:p['detectors']['fourche-finale'].update(state='signe',hands=hands)
   row=A.resolve_runway_verdict('13',p);self.assertEqual(row['verdict'],expected);self.assertIsNone(row['reason']);self.assertEqual(row['reader']['version'],A.CIRCUIT_READING)
  p=proof();p['allPagesRead']=False;self.assertEqual(A.resolve_runway_verdict('13',p)['verdict'],'doute')
 def test_each_closed_doubt_reason(self):
  for field,value,reason in [('pageImage',True,'page-image'),('runwayMatched',False,'piste-non-trouvee'),('allPagesRead',False,'page-illisible'),('cycle',None,'detecteur-en-echec'),('textMentions',True,'texte-et-dessin-en-conflit')]:
   p=proof();p[field]=value;self.assertEqual(A.resolve_runway_verdict('13',p)['reason'],reason)
  p=proof();p['detectors']['boucle'].update(state='signe',hands=['MG'],multipleCandidates=True);self.assertEqual(A.resolve_runway_verdict('13',p)['reason'],'plusieurs-candidats')
 def test_missing_any_absence_proof_is_not_absence(self):
  for field in ('allPagesRead','textComplete','runwayMatched','vectorPlanche','referenceProtocol','cycle'):
   p=proof();p[field]=None;self.assertEqual(A.resolve_runway_verdict('13',p)['verdict'],'doute')
  for name in A.CIRCUIT_FAMILIES:
   p=proof();del p['detectors'][name];self.assertEqual(A.resolve_runway_verdict('13',p)['verdict'],'doute')
 def test_conflict_and_unknown_sign_remain_doubt(self):
  p=proof();p['detectors']['fourche-finale'].update(state='signe',hands=['MG']);p['detectors']['mention-ecrite'].update(state='signe',hands=['MD']);self.assertEqual(A.resolve_runway_verdict('13',p)['reason'],'texte-et-dessin-en-conflit')
  p=proof();p['detectors']['boucle']['state']='signe';self.assertEqual(A.resolve_runway_verdict('13',p)['reason'],'detecteur-en-echec')
 def test_truthy_strings_cannot_certify_absence(self):
  for field in ('allPagesRead','textComplete','runwayMatched','vectorPlanche'):
   p=proof();p[field]='yes';self.assertEqual(A.resolve_runway_verdict('13',p)['verdict'],'doute')

 def test_per_runway_evidence_overflow_is_counted_and_is_not_absence(self):
  pages=[]
  for n in range(257):
   family={x:{'state':'rien','hands':[],'evidence':[]} for x in A.CIRCUIT_FAMILIES};family['mention-ecrite']={'state':'signe','hands':[],'evidence':[{'page':n+1,'terms':['tdp'],'runways':['09'],'hands':[]}]};pages.append({'pdfPage':n+1,'text':'','circuitDetectors':family,'nativePathCount':1,'rasterImageCount':0})
  assessment=A.circuit_assessment(pages,len(pages),len(pages),'a'*64,'2030-01-03');base=A.procedure_thresholds(body(procedure()),'ZZZZ');row=A.circuit_runway_verdicts(pages,assessment,base,'ZZZZ')[0];part=row['proof']['detectors']['mention-ecrite'];self.assertEqual(len(part['evidence']),256);self.assertEqual(part['evidenceOverflow'],1);self.assertEqual(part['state'],'echec');self.assertEqual(row['verdict'],'doute')

class Thresholds(unittest.TestCase):
 def test_exact_proc_thresholds_and_actual_byte_identity(self):
  raw=body(procedure());r=A.procedure_thresholds(raw,'ZZZZ');self.assertEqual(r['sha256'],hashlib.sha256(raw).hexdigest());self.assertEqual([x['runway'] for x in r['thresholds']],['09','27']);self.assertEqual({x['runwayId'] for x in r['thresholds']},{'09/27'})
 def test_approx_missing_nonfinite_and_duplicates(self):
  for change in ({'approx':True},{'lat':None},{'lat':float('nan')}):
   d=procedure();d['runways'][0].update(change);r=A.procedure_thresholds(body(d),'ZZZZ');self.assertEqual(len(r['rejected']),1);self.assertEqual(len(r['thresholds']),1)
  d=procedure();d['runways'].append(d['runways'][0])
  with self.assertRaises(ValueError):A.procedure_thresholds(body(d),'ZZZZ')
 def test_displaced_is_not_silently_substituted(self):
  d=procedure();d['runways'][0].update(displaced=500,dthr={'lat':49.9901,'lon':30.0102});r=A.procedure_thresholds(body(d),'ZZZZ')['thresholds'][0];self.assertEqual(r['coordinates'],[30.01,49.99]);self.assertEqual(r['dthr'],d['runways'][0]['dthr'])
 def test_32_runways_exact_bound_and_next(self):
  d=procedure([{'id':f'{i:02}','lat':20+i*.001,'lon':30,'source':'eaip'} for i in range(1,33)]);self.assertEqual(len(A.procedure_thresholds(body(d),'ZZZZ')['thresholds']),32);d['runways'].append({'id':'33','lat':20,'lon':30})
  with self.assertRaises(ValueError):A.procedure_thresholds(body(d),'ZZZZ')
 def test_identity_calendar_and_byte_bound(self):
  for change in ({'icao':'ZZZY'},{'cycle':'2030-02-31'},{'schema':2}):
   d=procedure();d.update(change)
   with self.assertRaises(ValueError):A.procedure_thresholds(body(d),'ZZZZ')
  raw=body(procedure());raw+=b' '*(4000000-len(raw));A.procedure_thresholds(raw,'ZZZZ')
  with self.assertRaises(ValueError):A.procedure_thresholds(raw+b' ','ZZZZ')
 def test_unique_strip_match_and_wrong_cycle_datum_or_geometry(self):
  base=A.procedure_thresholds(body(procedure()),'ZZZZ');cal={'longitude':[0,30,300,30.03],'latitude':[0,50,300,49.97]};labels=[{'text':'09','x':100,'y':90},{'text':'090°','x':100,'y':80},{'text':'27','x':200,'y':90},{'text':'270°','x':200,'y':80}];obj={'ref':'C99','fill':True,'non_stroking_color':[0,0,0],'path':[['m',[100,97]],['l',[200,97]],['l',[200,103]],['l',[100,103]],['h']]}
  r=A.circuit_runway_matches([obj],labels,cal,base,'ZZZZ','2030-01-03','WGS84');self.assertTrue(all(x['matched'] for x in r));self.assertEqual(len(r),2)
  self.assertEqual(A.circuit_runway_matches([obj],labels,cal,base,'ZZZZ','2030-01-03',''),[]);self.assertEqual(A.circuit_runway_matches([obj],labels,cal,base,'ZZZZ','2030-02-28','WGS84'),[])
  r=A.circuit_runway_matches([obj,dict(obj,ref='C98')],labels,cal,base,'ZZZZ','2030-01-03','WGS84');self.assertTrue(all(not x['matched'] for x in r))

 def test_rejected_approximate_direction_still_has_a_doubt_verdict(self):
  d=procedure();d['runways'][0]['approx']=True;base=A.procedure_thresholds(body(d),'ZZZZ');assessment=A.circuit_assessment([],1,0,'a'*64,'2030-01-03');r=A.circuit_runway_verdicts([],assessment,base,'ZZZZ');self.assertEqual({x['runway'] for x in r},{'09','27'});self.assertTrue(all(x['verdict']=='doute' for x in r));self.assertTrue(next(x for x in r if x['runway']=='09')['proof']['thresholdRejected'])
 def test_wrong_ad_base_is_not_borrowed_and_duplicate_json_refuses(self):
  base=A.procedure_thresholds(body(procedure()),'ZZZZ');assessment=A.circuit_assessment([],1,0,'a'*64,'2030-01-03');self.assertEqual(A.circuit_runway_verdicts([],assessment,base,'ZZZY'),[])
  with self.assertRaises(ValueError):A.procedure_thresholds(b'{"schema":1,"schema":1,"icao":"ZZZZ"}','ZZZZ')
 def test_actual_pdf_seed_and_extraction_carry_closed_per_runway_doubt(self):
  with tempfile.TemporaryDirectory() as root:
   p=pathlib.Path(root)/'invented.pdf';p.write_bytes(invented_pdf(fixture()));base=pathlib.Path(root)/'proc.json';base.write_bytes(body(procedure()));entry={'icao':'ZZZZ','procedureFile':str(base),'sources':{'VAC':{'file':str(p),'cycle':'2030-01-03'}}};seed=A.automatic_seed(entry);out=A.extract_automatic(entry);rows=out['vac']['runwayVerdicts']['VAC'];self.assertEqual(rows,seed['vac']['runwayVerdicts']['VAC']);self.assertEqual({r['runway'] for r in rows},{'09','27'});self.assertTrue(all(r['verdict']=='doute' for r in rows));self.assertTrue(all(r['reason'] in A.CIRCUIT_DOUBTS for r in rows))

if __name__=='__main__':unittest.main()
