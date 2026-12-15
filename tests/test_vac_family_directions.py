"""Invented per-family hands; mixed or unread categories never vote globally."""
import copy,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'))
import vac_family_directions as F
SHA='a'*64

def page(families=('powered-aircraft','powered-aircraft'),number=1):
 roles=[];circuits=[]
 for i,(family,hand,style) in enumerate(zip(families,('MD','MG'),('solid','dashed'))):
  ref='C'+str(i)+':0';roles.append({'fragment':ref,'family':family,'style':style,'role':'circuit' if style=='solid' else 'alternative-circuit'});circuits.append({'id':'invented-'+str(i),'sha256':SHA,'page':number,'chartKind':'VAC','runway':'14','hand':hand,'source':{'turnRef':'C'+str(i),'paths':[{'fragment':ref}]}})
 return {'pdfPage':number,'circuits':circuits,'traceRoleEvidence':{'sha256':SHA,'page':number,'chartKind':'VAC','rows':roles}}
def read(pages=None):return F.read([page()] if pages is None else pages,sha256=SHA,kind='VAC')
def typed(symbol='C10',kind='fixed-wing',hand='MD'):
 return {'runway':'14','aircraftKind':kind,'hand':hand,'handMethod':'published_aircraft_pictogram','symbolId':symbol,'ink':'black' if kind=='fixed-wing' else 'green','paths':[{'fragment':'C0:0'},{'fragment':'C1:0'}],'sourceAxis':{'runways':['14']}}

class FamilyDirections(unittest.TestCase):
 def test_same_family_has_both_hands_with_style_preference_but_no_operational_verdict(self):
  r=read()['runways'][0];self.assertEqual(r['observedHands'],['MD','MG']);self.assertEqual(r['verdict'],'doute');self.assertIsNone(r['preferredHand']);g=r['families'][0];self.assertEqual(g['sourceVerdict'],'deux-mains');self.assertEqual(g['preferredHand'],'MD');self.assertEqual(g['preferenceBasis'],'same-family-main-and-alternative')
 def test_opposite_aircraft_categories_are_not_merged_into_a_global_direction(self):
  r=read([page(('powered-aircraft','glider'))])['runways'][0];self.assertEqual(len(r['families']),2);self.assertEqual(r['verdict'],'doute');self.assertIsNone(r['preferredHand']);self.assertTrue(all(g['preferredHand'] is None for g in r['families']))
 def test_unread_categories_never_supply_a_preference_or_global_hand(self):
  r=read([page(('unknown','unknown'))])['runways'][0];self.assertEqual(r['verdict'],'doute');self.assertEqual(r['reason'],'detecteur-en-echec');self.assertIn('aircraft-family-unread',r['unread']);self.assertEqual(r['families'][0]['sourceVerdict'],'doute');self.assertIsNone(r['candidatePreference'])
 def test_unassigned_alternative_stays_conditional_and_is_not_borrowed(self):
  r=read([page(('powered-aircraft','unknown'))])['runways'][0];self.assertEqual(r['observedHands'],['MD','MG']);self.assertEqual(r['candidatePreference']['hand'],'MD');self.assertEqual(r['candidatePreference']['status'],'conditional');self.assertIsNone(r['families'][0]['preferredHand']);self.assertEqual(len(r['families']),2)
 def test_glider_dashes_are_not_a_nonpreferred_powered_alternative(self):
  r=read([page(('glider','glider'))])['runways'][0];self.assertEqual(r['families'][0]['sourceVerdict'],'deux-mains');self.assertIsNone(r['families'][0]['preferredHand'])
 def test_preferences_do_not_cross_pages_or_condition_sheets(self):
  a=page(number=1);b=page(number=2);a['circuits']=a['circuits'][:1];b['circuits']=b['circuits'][1:];r=read([a,b])['runways'][0];self.assertEqual(r['families'][0]['observedHands'],['MD','MG']);self.assertIsNone(r['families'][0]['preferredHand']);self.assertIsNone(r['candidatePreference'])
 def test_source_page_and_kind_mismatches_refuse(self):
  for field,value in (('sha256','b'*64),('page',2),('chartKind','VACH')):
   p=page();p['circuits'][0][field]=value
   with self.assertRaises(ValueError):read([p])
  with self.assertRaises(ValueError):read([page(),page()])
 def test_exact_work_and_output_bounds_then_excess(self):
  r=read();n=len(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  for key,val in (('MAX_CHECKS',r['stats']['checks']),('MAX_OUTPUT',n)):
   with patch.object(F,key,val):self.assertEqual(read(),r)
   with patch.object(F,key,val-1),self.assertRaises(ValueError):read()
 def test_512_indications_and_400_pages_then_excess(self):
  pages=[]
  for n in range(1,17):
   p=page(number=n);p['circuits']*=16;pages.append(p)
  self.assertEqual(read(pages)['stats']['indications'],512)
  p=page(number=17);p['circuits']=p['circuits'][:1]
  with self.assertRaises(ValueError):read(pages+[p])
  empty=[{'pdfPage':n,'circuits':[]} for n in range(1,401)];self.assertEqual(read(empty)['stats']['pages'],400)
  with self.assertRaises(ValueError):read(empty+[{'pdfPage':401,'circuits':[]}])
 def test_whole_pdf_exports_cannot_present_a_raw_hand_as_a_runway_verdict(self):
  import hashlib,vac_auto as V
  from test_vac_caption_mask_turns import original
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'invented.pdf';body=original();p.write_bytes(body);entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p),'sha256':hashlib.sha256(body).hexdigest()}}};seed=V.automatic_seed(entry);full=V.extract_automatic(entry)
   self.assertEqual(seed['vac']['familyDirectionCandidates'],full['vac']['familyDirectionCandidates']);self.assertEqual(full['vac']['circuitsScope'],'source-indications-not-runway-verdicts');self.assertTrue(full['vac']['circuits'])
   for r in full['vac']['circuits']:self.assertEqual(r['verdict'],'doute');self.assertTrue(r['sourceOnly']);self.assertIn(r['hand'],('MG','MD'))
   self.assertTrue(all(r['verdict']=='doute' for r in full['vac']['familyDirectionCandidates']['VAC']['runways']))
 def test_parallel_suffixes_stay_separate_and_full_role_bound_is_enforced(self):
  p=page(('powered-aircraft','glider'));p['circuits'][1]['runway']='14L';r=read([p]);self.assertEqual([x['runway'] for x in r['runways']],['14','14L']);self.assertTrue(all(x['preferredHand'] is None for x in r['runways']))
  pages=[];remaining=8192
  for n in range(1,7):
   count=min(1536,remaining);remaining-=count;roles=[{'fragment':'C'+str(i)+':0','family':'unknown','style':'solid','role':'unknown'} for i in range(count)];pages.append({'pdfPage':n,'circuits':[],'traceRoleEvidence':{'sha256':SHA,'page':n,'chartKind':'VAC','rows':roles}})
  self.assertEqual(read(pages)['stats']['roles'],8192);pages[-1]['traceRoleEvidence']['rows'].append({'fragment':'L999:0','family':'unknown','style':'solid','role':'unknown'})
  with self.assertRaises(ValueError):read(pages)
 def test_repeat_without_io_prior_product_or_base_and_input_unchanged(self):
  import builtins
  p=[page()];saved=copy.deepcopy(p);expected=json.dumps(read(p),sort_keys=True)
  with tempfile.TemporaryDirectory() as d:
   for prior in (False,True):
    if prior:
     for name in ('previous.json','aerodromes.json'):(pathlib.Path(d)/name).write_text('{}')
    with patch.object(builtins,'open',side_effect=AssertionError('unexpected IO')):self.assertEqual(json.dumps(read(p),sort_keys=True),expected)
  self.assertEqual(p,saved)
 def test_typed_pictogram_source_without_legacy_row_keeps_both_aircraft_families(self):
  p=page();p['circuits']=[];p['pictogramDirectionEvidence']={'sha256':SHA,'page':1,'observations':[typed('C10','fixed-wing','MG'),typed('C11','rotorcraft','MD')]};saved=copy.deepcopy(p);x=read([p])['runways'][0];self.assertEqual([(f['family'],f['observedHands']) for f in x['families']],[('helicopter',['MD']),('powered-aircraft',['MG'])]);self.assertEqual(x['verdict'],'doute');self.assertIsNone(x['preferredHand']);self.assertEqual(p,saved)
 def test_pictogram_foreign_or_inconsistent_source_refuses(self):
  for what in ('hash','axis','ink','path','family','duplicate'):
   p=page();p['circuits']=[];t={'sha256':SHA,'page':1,'observations':[typed()]};p['pictogramDirectionEvidence']=t
   if what=='hash':t['sha256']='b'*64
   if what=='axis':t['observations'][0]['sourceAxis']['runways']=['14L']
   if what=='ink':t['observations'][0]['ink']='green'
   if what=='path':t['observations'][0]['paths'][1]['fragment']='unread'
   if what=='family':t['observations'][0]['aircraftKind']='glider'
   if what=='duplicate':t['observations']*=2
   with self.assertRaises(ValueError,msg=what):read([p])
 def test_actual_32_typed_rows_page_and_512_joint_then_excess(self):
  pages=[]
  for n in range(1,17):
   p={'pdfPage':n,'circuits':[],'pictogramDirectionEvidence':{'sha256':SHA,'page':n,'observations':[typed('C'+str(i)) for i in range(32)]}};pages.append(p)
  self.assertEqual(read(pages)['stats']['indications'],512);pages[0]['pictogramDirectionEvidence']['observations'].append(typed('C99'))
  with self.assertRaises(ValueError):read(pages)
  pages[0]['pictogramDirectionEvidence']['observations'].pop();pages.append({'pdfPage':17,'circuits':[],'pictogramDirectionEvidence':{'sha256':SHA,'page':17,'observations':[typed()]}})
  with self.assertRaises(ValueError):read(pages)
 def test_typed_and_untyped_rows_share_one_source_budget(self):
  pages=[]
  for n in range(1,17):
   p=page(number=n);p['circuits']*=16;pages.append(p)
  pages[0]['pictogramDirectionEvidence']={'sha256':SHA,'page':1,'observations':[typed()]}
  with self.assertRaises(ValueError):read(pages)
if __name__=='__main__':unittest.main()
