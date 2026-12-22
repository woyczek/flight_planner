"""Invented source-only VAC/VACH assembly, arrival invalidation and provenance."""
import copy,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tools/report-vfr')]
import vfr_core as V,vfr_import as I
from regen import vfr as R
A='a'*64;B='b'*64

def pages(code='HA',page=3,longitude='012'):
 return [{'pdfPage':page,'text':"AIRAC 2032-01-22\nSpecific points VFR\n"+code+" 52 10 00 N "+longitude+" 20 00 E\n"}]
def doc(kind='VAC',sha=A,code='HA',page=3):
 return V.extract_document('LFZZ',pages(code,page),{'file':'AD-'+('2'if kind=='VAC'else'3')+'.LFZZ.pdf','sha256':sha,'chartKind':kind,'airac':'2032-01-22'})
def compiled(docs):
 return {'schemaVersion':'2.0','parserVersion':V.PARSER_VERSION,'aerodromes':[V.merge_documents(docs)]}
class VachCompilation(unittest.TestCase):
 def test_two_originals_one_ad_and_distinct_physical_pages(self):
  c=compiled([doc(code='NA'),doc('VACH',B,'HE',7)]);a=c['aerodromes'][0]
  self.assertEqual({p['code']for p in a['points']},{'NA','HE'})
  self.assertEqual({(p['sha256'],p['page'],p['chartKind'])for p in a['points']},{(A,3,'VAC'),(B,7,'VACH')})
  with tempfile.TemporaryDirectory()as d:
   plan=I.plan(c,d);self.assertTrue(plan['ok'],plan['errors']);o=json.loads(plan['files']['sia/vfr/LFZZ.json']);self.assertEqual(len(o['points']),2);self.assertEqual(o['points'][1]['sources'][0]['page'],3);self.assertNotIn('sources',json.loads(plan['files']['sia/vfr/index.json']))
 def test_vach_alone_is_supported(self):
  c=compiled([doc('VACH',B)]);self.assertEqual(c['aerodromes'][0]['sources'][0]['chartKinds'],['VACH'])
  with tempfile.TemporaryDirectory()as d:self.assertTrue(I.plan(c,d)['ok'])
 def test_same_point_unites_provenance(self):
  a=compiled([doc(),doc('VACH',B)])['aerodromes'][0];self.assertEqual(len(a['points']),1);self.assertEqual(len(a['points'][0]['sources']),2)
 def test_repeat_point_on_another_physical_page_keeps_both_references(self):
  source=doc()['source'];a=V.extract_document('LFZZ',pages(page=3)+pages(page=7),source);c=compiled([a])
  self.assertEqual(len(c['aerodromes'][0]['points'][0]['sources']),2)
  with tempfile.TemporaryDirectory()as d:self.assertTrue(I.plan(c,d)['ok'])
 def test_different_positions_do_not_silently_overwrite(self):
  a=doc();b=doc('VACH',B);b['points'][0]['coordinates'][0]+=.01
  with self.assertRaisesRegex(ValueError,'conflicting'):compiled([a,b])
 def test_identical_bytes_are_one_source(self):
  a=compiled([doc(),doc('VACH',A)])['aerodromes'][0];self.assertEqual(len(a['sources']),1);self.assertEqual(a['sources'][0]['chartKinds'],['VAC','VACH']);self.assertEqual(len(a['points']),1)
 def test_pure_repeat_ignores_base_and_previous_product(self):
  p=pages();s=doc()['source'];before=copy.deepcopy(p);a=V.extract_document('LFZZ',p,s)
  with patch('builtins.open',side_effect=AssertionError('IO')):self.assertEqual(a,V.extract_document('LFZZ',p,s))
  with tempfile.TemporaryDirectory()as d:
   for name in ('sia/vfr/LFZZ.json','sia/base/fr/2032-01-22/vrp.json'):
    f=pathlib.Path(d)/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_text('previous')
   self.assertEqual(a,V.extract_document('LFZZ',p,s))
  self.assertEqual(p,before)
 def test_source_page_bound_and_duplicate_refuse(self):
  self.assertEqual(doc(page=2000)['points'][0]['page'],2000)
  for p in (pages(page=2001),pages()+pages(),[{'pdfPage':True,'text':''}]):
   with self.assertRaises(ValueError):V.extract_document('LFZZ',p,doc()['source'])
 def test_text_bound_exact_then_one_more(self):
  s=doc()['source'];p=[{'pdfPage':1,'text':'x'*V.MAX_PAGE_TEXT}];self.assertEqual(V.extract_document('LFZZ',p,s)['points'],[])
  p[0]['text']+='x'
  with self.assertRaises(ValueError):V.extract_document('LFZZ',p,s)
 def test_point_count_300_exact_then_one_more(self):
  text='Reporting points\n'+'\n'.join('P'+str(i)+' 52 10 00 N 012 20 00 E'for i in range(300))
  src=doc()['source'];self.assertEqual(len(V.extract_document('LFZZ',[{'pdfPage':1,'text':text}],src)['points']),300)
  with self.assertRaises(ValueError):V.extract_document('LFZZ',[{'pdfPage':1,'text':text+'\nP300 52 10 00 N 012 20 00 E'}],src)
 def test_note_count_60_exact_then_one_more(self):
  src=doc()['source'];p=[{'pdfPage':i+1,'text':'VFR invented note'}for i in range(60)]
  self.assertEqual(len(V.extract_document('LFZZ',p,src)['instructions']),60)
  with self.assertRaises(ValueError):V.extract_document('LFZZ',p+[{'pdfPage':61,'text':'VFR invented note'}],src)
 def test_output_budget_exact_then_one_more(self):
  a=doc();size=len(json.dumps(V.merge_documents([a]),ensure_ascii=False).encode())
  with patch.object(V,'MAX_AD_JSON',size):self.assertTrue(V.merge_documents([a]))
  with patch.object(V,'MAX_AD_JSON',size-1),self.assertRaises(ValueError):V.merge_documents([a])
 def test_three_documents_refuse(self):
  with self.assertRaises(ValueError):compiled([doc(),doc(),doc()])
 def test_foreign_or_invalid_source_page_refuses_import(self):
  for key,value in [('sha256','c'*64),('page',2001),('chartKind','IAC')]:
   c=compiled([doc()]);c['aerodromes'][0]['points'][0]['sources'][0][key]=value
   with tempfile.TemporaryDirectory()as d:self.assertFalse(I.plan(c,d)['ok'])
 def test_forged_reader_stamp_refuses(self):
  c=compiled([doc()]);c['aerodromes'][0]['readerStamp']['reader']['version']='0'
  with tempfile.TemporaryDirectory()as d:self.assertFalse(I.plan(c,d)['ok'])
 def test_compiler_caches_both_originals_separately_and_invalidates(self):
  with tempfile.TemporaryDirectory()as name:
   root=pathlib.Path(name);src=root/'originals';src.mkdir();cache=root/'text';calls=[]
   for n in ('AD-2.LFZZ.pdf','AD-3.LFZZ.pdf'):(src/n).write_bytes(n.encode())
   def reader(p):calls.append(p.name);return pages('NA'if p.name.startswith('AD-2')else'HA')
   def run():return V.compile_corpus(src,cache,source_airac='2032-01-22',calculation_airac='3201',reader=reader)
   a=run();self.assertEqual(a['errors'],[]);self.assertEqual(len(a['aerodromes']),1);self.assertEqual(len(calls),2);run();self.assertEqual(len(calls),2)
   self.assertEqual({p.name for p in cache.iterdir()},{'LFZZ.json','AD-3.LFZZ.json'})
   (src/'AD-3.LFZZ.pdf').write_bytes(b'changed source');run();self.assertEqual(len(calls),3)
 def test_vach_arrival_same_cycle_rebuilds(self):
  with tempfile.TemporaryDirectory()as d:
   src=pathlib.Path(R.cache_dir(d,'2032-01-22'));src.mkdir(parents=True);(src/'AD-2.LFZZ.pdf').write_bytes(b'vac')
   stamp=R.file_stamp(d,'2032-01-22','LFZZ');out=pathlib.Path(d)/'sia/vfr/LFZZ.json';out.parent.mkdir(parents=True);out.write_text(json.dumps({'source':{'cycle':'2032-01-22'},'inputStamp':[stamp[0],[list(x)for x in stamp[1]]]}))
   self.assertEqual(R.arrivals(d,'2032-01-22'),[]);(src/'AD-3.LFZZ.pdf').write_bytes(b'vach');self.assertEqual(R.arrivals(d,'2032-01-22'),['LFZZ'])
 def test_malformed_existing_product_does_not_break_arrival_queue(self):
  with tempfile.TemporaryDirectory()as d:
   folder=pathlib.Path(d)/'sia/vfr';folder.mkdir(parents=True);(folder/'LFZZ.json').write_text('[1]')
   self.assertEqual(R.built_cycles(d,details=True),{'LFZZ':{'cycle':None,'inputStamp':None}})
 def test_failed_secondary_does_not_publish_partial_ad(self):
  with tempfile.TemporaryDirectory()as d:
   root=pathlib.Path(d)
   for n in ('AD-2.LFZZ.pdf','AD-3.LFZZ.pdf'):(root/n).write_bytes(n.encode())
   def reader(p):
    if p.name.startswith('AD-3'):raise ValueError('invented unread source')
    return pages()
   r=V.compile_corpus(root,reader=reader,calculation_airac='3201');self.assertEqual(r['aerodromes'],[]);self.assertEqual(len(r['errors']),1)
if __name__=='__main__':unittest.main()
