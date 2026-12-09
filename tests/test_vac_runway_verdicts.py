"""Invented native diagrams; source-only runway observations; no real source extracts."""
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
   family={x:{'state':'rien','hands':[],'evidence':[]} for x in A.CIRCUIT_FAMILIES};family['mention-ecrite']={'state':'signe','hands':[],'evidence':[{'page':n+1,'terms':['tdp'],'runways':['09'],'hands':[]}]};pages.append({'pdfPage':n+1,'text':'','circuits':[{'runway':'09'}],'circuitDetectors':family,'nativePathCount':1,'rasterImageCount':0})
  assessment=A.circuit_assessment(pages,len(pages),len(pages),'a'*64,'2030-01-03');row=A.circuit_runway_verdicts(pages,assessment)[0];part=row['proof']['detectors']['mention-ecrite'];self.assertEqual(len(part['evidence']),256);self.assertEqual(part['evidenceOverflow'],1);self.assertEqual(part['state'],'echec');self.assertEqual(row['verdict'],'doute')

class SourceIndependence(unittest.TestCase):
 def test_no_procedure_or_normalized_base_api_is_retained(self):
  self.assertFalse(hasattr(A,'procedure_thresholds'));self.assertFalse(hasattr(A,'circuit_runway_matches'))
  for key in ('procedureFile','runwayThresholds'):
   with self.assertRaisesRegex(ValueError,'assembler'):A.automatic_seed({'icao':'ZZZZ','sources':{},key:'not-a-source'})
 def test_actual_pdf_keeps_indications_and_leaves_base_crosscheck_to_assembler(self):
  with tempfile.TemporaryDirectory() as root:
   p=pathlib.Path(root)/'invented.pdf';p.write_bytes(invented_pdf(fixture()));entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p)}}};out=A.extract_automatic(entry);rows=out['vac']['runwayVerdicts']['VAC'];self.assertEqual({r['runway'] for r in rows},{'13'});self.assertEqual({c['hand'] for c in out['vac']['circuits']},{'MG','MD'});self.assertTrue(all(r['verdict']=='doute' for r in rows));self.assertIn('runway-base-crosscheck',rows[0]['proof']['assemblyChecks']);self.assertNotIn('thresholdSource',rows[0]['proof'])

if __name__=='__main__':unittest.main()
