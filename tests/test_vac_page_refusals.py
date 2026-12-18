"""Invented source PDFs: one unread page cannot erase readable siblings."""
import io,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'),str(pathlib.Path(__file__).parent)]
import vac_auto as A,vac_reference_pair as R
from test_vac_auto_circuits import fixture,invented_pdf
from pypdf import PdfReader,PdfWriter

def original(root):
 writer=PdfWriter()
 for _ in range(2):writer.add_page(PdfReader(io.BytesIO(invented_pdf(fixture()))).pages[0])
 out=io.BytesIO();writer.write(out);p=root/'invented.pdf';p.write_bytes(out.getvalue());return {'icao':'ZZZZ','sources':{'VAC':{'file':str(p)}}}
class PageRefusals(unittest.TestCase):
 def test_text_over_bound_skips_only_that_physical_page(self):
  with tempfile.TemporaryDirectory() as name:
   entry=original(pathlib.Path(name));read=A.text_records;calls=0
   def texts(raw,height):
    nonlocal calls
    calls+=1;return ('X'*200001,[]) if calls==1 else read(raw,height)
   with patch.object(A,'text_records',side_effect=texts):out=A.automatic_seed(entry)
   self.assertEqual([p['pdfPage'] for p in out['sources']['VAC']['pages']],[2]);self.assertEqual(out['vac']['pageFailures'][0]['page'],1);self.assertEqual(out['vac']['pageFailures'][0]['reason'],'page-text-bound');self.assertEqual(out['sources']['VAC']['circuitAssessment']['expectedPages'],2)
 def test_reference_refusal_skips_page_and_exports_doubt_without_aborting_pdf(self):
  with tempfile.TemporaryDirectory() as name:
   entry=original(pathlib.Path(name));real=R.evidence;calls=0
   def evidence(*args,**kwargs):
    nonlocal calls
    calls+=1
    if calls==1:raise ValueError('invented reference refusal')
    return real(*args,**kwargs)
   with patch.object(R,'evidence',side_effect=evidence):out=A.extract_automatic(entry)
   self.assertEqual(out['vac']['pageFailures'][0]['reason'],'reference-pair-unread');self.assertEqual(out['vac']['quality']['unreadPages'][0]['page'],1);self.assertTrue(any(c['page']==2 for c in out['vac']['circuits']))
 def test_reference_reader_own_exact_text_boundary_is_unchanged(self):
  self.assertIsNone(R.read('X'*200000))
  with self.assertRaises(ValueError):R.read('X'*200001)
 def test_all_failed_pages_remain_explicit_not_a_claim_of_absence(self):
  with tempfile.TemporaryDirectory() as name:
   entry=original(pathlib.Path(name))
   with patch.object(A,'text_records',return_value=('X'*200001,[])):out=A.extract_automatic(entry)
   self.assertEqual([r['page'] for r in out['vac']['pageFailures']],[1,2]);self.assertEqual(out['vac']['circuits'],[]);self.assertTrue(out['vac']['quality']['reviewRequired'])
 def test_reporting_point_keeps_physical_page_after_a_skipped_page(self):
  with tempfile.TemporaryDirectory() as name:
   v=fixture();v['extraLines']=['Reporting points','QA 52 24 30 N 012 18 00 E'];writer=PdfWriter()
   for _ in range(2):writer.add_page(PdfReader(io.BytesIO(invented_pdf(v))).pages[0])
   data=io.BytesIO();writer.write(data);p=pathlib.Path(name)/'invented.pdf';p.write_bytes(data.getvalue());read=A.text_records;calls=0
   def text(raw,height):
    nonlocal calls
    calls+=1;return ('X'*200001,[]) if calls==1 else read(raw,height)
   with patch.object(A,'text_records',side_effect=text):out=A.extract_automatic({'icao':'ZZZZ','sources':{'VAC':{'file':str(p)}}})
   self.assertEqual(out['points'][0]['pdfPage'],2)

if __name__=='__main__':unittest.main()
