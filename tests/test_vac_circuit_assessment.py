"""Invented text/page evidence: empty detections never certify circuit absence."""
import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'))
import vac_auto as A

def page(n,text='',circuits=None):return {'pdfPage':n,'text':text,'circuits':circuits or [],'nativePathCount':200,'rasterImageCount':0}
def assess(pages,expected=None,cycle='2030-01-03'):
 n=len(pages) if expected is None else expected
 return A.circuit_assessment(pages,n,len(pages),'a'*64,cycle)

class Assessment(unittest.TestCase):
 def test_no_sign_on_every_vector_page_still_requires_missing_proofs(self):
  r=assess([page(1),page(2)]);self.assertEqual(r['status'],'check');self.assertTrue(r['allPagesRead']);self.assertTrue(r['textScan']['complete']);self.assertIn('runway-base-crosscheck-missing',r['reasons']);self.assertIn('detector-coverage-incomplete',r['reasons']);self.assertIn('family-reference-proofs-incomplete',r['reasons'])
 def test_page_missing_or_not_read_is_not_an_absence(self):
  r=assess([page(1)],expected=2);self.assertFalse(r['allPagesRead']);self.assertEqual(r['status'],'check');self.assertIn('all-pages-not-read',r['reasons'])
 def test_closed_term_pairs_with_and_without_each_indicator(self):
  examples={'tour-de-piste':'Tour de piste','tdp':'TDP','circuit':'Circuit','main':'main à gauche','hand':'right-hand','east-west-runway':"à l’ouest de la piste",'east-west-runway-en':'east of the runway','traffic-pattern':'traffic pattern'}
  self.assertEqual(set(examples),{x[0] for x in A.CIRCUIT_TEXT_TERMS})
  for term,text in examples.items():
   with self.subTest(term=term):
    found=assess([page(1,'Invented diagram'),page(2,text)]);self.assertIn({'page':2,'term':term},found['textScan']['mentions']);self.assertIn('text-without-read-drawing',found['reasons']);self.assertEqual(found['status'],'check')
    empty=assess([page(1,'Invented diagram'),page(2,'Invented aerodrome building')]);self.assertEqual(empty['textScan']['mentions'],[]);self.assertEqual(empty['status'],'check')
 def test_indications_are_retained_without_claiming_absence_or_complete_reading(self):
  r=assess([page(1,'TDP',[{'runway':'13','hand':'MG'}])]);self.assertEqual(r['indicationsRead'],1);self.assertEqual(r['families']['final-fork'],'indications');self.assertEqual(r['status'],'check');self.assertIn('text-mentions-uninterpreted',r['reasons'])
 def test_cycle_and_reader_version_are_explicit_and_never_inferred(self):
  r=assess([page(1)]);self.assertEqual(r['cycle'],'2030-01-03');self.assertEqual(r['reader'],{'name':'vac_auto','version':A.CIRCUIT_READING});self.assertEqual(r['sha256'],'a'*64)
  for cycle in (None,'2030-13-45','2030-02-31','20300103'):
   r=assess([page(1)],cycle=cycle);self.assertIsNone(r['cycle']);self.assertIn('cycle-missing',r['reasons']);self.assertEqual(r['status'],'check')
 def test_text_page_bound_and_total_bound_are_not_silent_negative_results(self):
  self.assertTrue(assess([page(1,'x'*200000)])['textScan']['complete']);r=assess([page(1,'x'*200001)]);self.assertFalse(r['textScan']['complete']);self.assertIn('text-scan-incomplete',r['reasons'])
  pages=[page(n+1,'x'*200000) for n in range(10)];self.assertTrue(assess(pages)['textScan']['complete']);pages.append(page(11,'x'));self.assertFalse(assess(pages)['textScan']['complete'])
 def test_match_bound_at_256_and_one_more(self):
  r=assess([page(1,'TDP '*256)]);self.assertEqual(len(r['textScan']['mentions']),256);self.assertTrue(r['textScan']['complete']);r=assess([page(1,'TDP '*257)]);self.assertFalse(r['textScan']['complete']);self.assertEqual(r['status'],'check')
 def test_seed_and_persisted_output_carry_the_check_verdict(self):
  import hashlib,tempfile
  from test_vac_auto_circuits import fixture,invented_pdf
  with tempfile.TemporaryDirectory() as root:
   p=pathlib.Path(root)/'invented.pdf';v=fixture();v['extraLines']=['AIRAC EFFECTIVE 2030-01-03'];body=invented_pdf(v);p.write_bytes(body);entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(p),'name':p.name,'sha256':hashlib.sha256(body).hexdigest(),'cycle':'2030-01-03'}}};seed=A.automatic_seed(entry);out=A.extract_automatic(entry);a=out['vac']['circuitAssessments']['VAC'];self.assertEqual(a,seed['vac']['circuitAssessments']['VAC']);self.assertEqual(a['status'],'check');self.assertEqual(a['cycle'],'2030-01-03');self.assertEqual(a['reader']['version'],A.CIRCUIT_READING);self.assertEqual(a['readPages'],1);self.assertEqual(a['indicationsRead'],2)
 def test_physical_page_bound_is_explicit(self):
  pages=[page(n+1) for n in range(A.MAX_CIRCUIT_ASSESSMENT_PAGES)];self.assertTrue(assess(pages)['allPagesRead']);pages.append(page(len(pages)+1));r=assess(pages);self.assertFalse(r['allPagesRead']);self.assertFalse(r['textScan']['complete']);self.assertEqual(r['status'],'check')

if __name__=='__main__':unittest.main()
