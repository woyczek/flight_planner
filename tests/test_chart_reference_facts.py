"""Fabricated procedure charts and VFR selections; no original excerpt."""
import copy,hashlib,io,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import chart_reference_facts as R
from test_vac_cartographic_symbols import scene
from test_vac_auto_circuits import invented_pdf

class ChartReferences(unittest.TestCase):
 def pdf(self,kind):
  objects,_=scene();return invented_pdf({'size':[360,300],'objects':objects,'labels':[{'text':'Q1','x':141,'y':103}],'extraLines':[kind+' RWY 09','AD 2 ZZZZ','AIRAC 2032-01-22']})
 def source_read(self,kind):
  from pypdf import PdfReader
  from pdf_iac_child import read_one
  with tempfile.TemporaryDirectory() as name:
   p=pathlib.Path(name)/'source.pdf';b=self.pdf(kind);p.write_bytes(b);total,texts=read_one(PdfReader,str(p),100000)
   self.assertEqual(total,1);return json.loads(texts[0]),hashlib.sha256(b).hexdigest()
 def test_actual_child_read_for_all_procedure_kinds_and_parent_transport(self):
  import aero_chart_local as L
  for kind in ('IAC','SID','STAR'):
   doc,sha=self.source_read(kind);v=doc['pointReferences'];R.check(v,sha256=sha,page=1);self.assertEqual(v['verdict'],'read');self.assertEqual(v['rows'][0]['target'],'Q1');self.assertFalse(v['rows'][0]['drawable']);self.assertEqual(len(v['rows'][0]['symbolPointsPdf']),10)
   checked=L.iac_of(json.dumps(doc));rec=L.iac_page(1,checked,[],None);self.assertEqual(rec['pointReferences'],v);L.check_iac({'sig':'a'*16,'pages':[rec]})
 def test_legacy_plan_and_calibration_unchanged(self):
  import aero_chart_local as L
  doc,_=self.source_read('SID');old=copy.deepcopy(doc);old.pop('pointReferences');a=L.iac_page(1,L.iac_of(json.dumps(old)),[],None);b=L.iac_page(1,L.iac_of(json.dumps(doc)),[],None);b.pop('pointReferences');self.assertEqual(a,b)
 def test_cycle_is_only_source_read_and_never_computed(self):
  doc,_=self.source_read('IAC');self.assertEqual(doc['pointReferences']['cycle'],'2032-01-22')
  bad=copy.deepcopy(doc['pointReferences']);bad['cycle']='2032-13-45'
  with self.assertRaises(ValueError):R.check(bad)
  bad['cycle']=None;R.check(bad)
 def test_no_sign_is_read_empty_but_not_certified_absence(self):
  from pypdf import PdfReader
  import pdfplumber
  body=invented_pdf({'size':[360,300],'objects':[],'labels':[],'extraLines':['SID RWY 09']})
  with pdfplumber.open(io.BytesIO(body)) as pdf:
   v=R.read(pdf.pages[0],PdfReader(io.BytesIO(body)).pages[0].get('/Resources',{}),sha256=hashlib.sha256(body).hexdigest(),number=1)
  self.assertEqual((v['verdict'],v['rows'],v['cycle']),('read',[],None));self.assertNotIn('absence',v)
 def test_manifest_binds_reference_facts_to_original_digest(self):
  import aero_chart_local as L
  doc,sha=self.source_read('SID');rec=L.iac_page(1,L.iac_of(json.dumps(doc)),[],None)
  record={'pages':1,'boxes':{},'native':{},'iac':{'sig':'a'*16,'pages':[rec]}}
  manifest={'schema':1,'tool':'','files':{},'read':{sha:record}};L.check_manifest(manifest)
  manifest['read']={'a'*64:record}
  with self.assertRaises(L.A.Refused):L.check_manifest(manifest)
 def test_foreign_page_or_digest_rejected(self):
  doc,sha=self.source_read('IAC');v=doc['pointReferences']
  for args in ({'page':2},{'sha256':'a'*64}):
   with self.assertRaises(ValueError):R.check(v,**args)
 def test_closed_shape_unknown_and_invalid_fields_rejected(self):
  doc,_=self.source_read('STAR');v=doc['pointReferences']
  for f in (lambda x:x.update(extra=1),lambda x:x.update(page=True),lambda x:x['reader'].update(version=True),lambda x:x['rows'][0].update(target='x'),lambda x:x['rows'][0].update(drawable=True),lambda x:x['rows'][0].update(axisPdf=[0,0]),lambda x:x['rows'][0].update(startPdf=[float('nan'),0])):
   bad=copy.deepcopy(v);f(bad)
   with self.assertRaises(ValueError):R.check(bad)
 def test_exact_row_and_output_bounds_then_next(self):
  doc,_=self.source_read('SID');v=doc['pointReferences'];row=v['rows'][0];v['rows']=[]
  for i in range(R.MAX_ROWS):
   r=copy.deepcopy(row);r['fragment']='C'+str(i)+':0';v['rows'].append(r)
  R.check(v);v['rows'].append(dict(row,fragment='C999:0'))
  with self.assertRaises(ValueError):R.check(v)
  v['rows'].pop();n=len(json.dumps(v,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  with patch.object(R,'MAX_OUTPUT',n):R.check(v)
  with patch.object(R,'MAX_OUTPUT',n-1):
   with self.assertRaises(ValueError):R.check(v)
 def test_image_and_budget_failure_are_explicit_not_absence(self):
  class Page: images=[{}]
  self.assertEqual(R.read(Page(),{},sha256='a'*64,number=1)['reason'],'page-image')
  class Huge: images=[];curves=[{}]*6001;lines=[]
  self.assertEqual(R.read(Huge(),{},sha256='a'*64,number=1)['reason'],'source-bound')
 def test_reviewed_vac_and_vach_do_not_plot_reference_even_if_selected(self):
  import vac_reviewed as V
  for kind in ('VAC','VACH'):
   with tempfile.TemporaryDirectory() as name:
    p=pathlib.Path(name)/'original.pdf';body=self.pdf(kind);p.write_bytes(body);sha=hashlib.sha256(body).hexdigest();cal={'longitude':[0,40,360,45],'latitude':[0,25,300,20]}
    entry={'icao':'ZZZZ','sources':{kind:{'file':str(p),'sha256':sha}}};seed={'sourceSha256':sha,'calibrations':{'1':cal},'features':[{'key':'invented','kind':'circuit','pdfPage':1,'vectorRefs':['C0']}]};params={'aerodromes':{'ZZZZ':{kind:seed}}}
    out=V.read(entry,params);self.assertEqual(out['vac']['charts'][kind]['pages'][0]['features'],[]);self.assertEqual(out['vac']['pointReferences'][0]['target']['id'],'Q1');self.assertIsNone(out['vac']['pointReferences'][0].get('link'))
 def test_repeated_source_read_is_identical_without_previous_product_or_base(self):
  import os
  with tempfile.TemporaryDirectory() as name:
   before=pathlib.Path.cwd()
   try:
    os.chdir(name);a,_=self.source_read('IAC');p=pathlib.Path('data/proc/old.json');p.parent.mkdir(parents=True);p.write_text('{bad previous product');b,_=self.source_read('IAC');self.assertEqual(a,b)
   finally:os.chdir(before)

if __name__=='__main__':unittest.main()
