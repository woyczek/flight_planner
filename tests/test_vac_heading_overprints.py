"""Invented overprinted captions; positions and every original occurrence retained."""
import copy,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'))
import vac_heading_overprints as H
from vac_runway_axes import read as axes
SHA='a'*64

def rec(text,x,y):return {'text':text,'x':x,'y':y,'upright':True,'size':8}
def read(records=None):return H.read([rec('080°',85,100),rec('080°',85.01,100.02)] if records is None else records,sha256=SHA,page=2)
class HeadingOverprints(unittest.TestCase):
 def test_exact_radius_then_outside_and_all_source_positions_retained(self):
  x=read([rec('080°',85,100),rec('080°',85.25,100)]);self.assertEqual(len(x['records']),1);self.assertEqual(x['groups'][0]['memberIndices'],[0,1]);self.assertEqual([z['x'] for z in x['groups'][0]['sourceRecords']],[85,85.25]);self.assertEqual(x['stats']['merged'],1)
  self.assertEqual(len(read([rec('080°',85,100),rec('080°',85.250001,100)])['records']),2)
 def test_transitive_near_chain_keeps_all_captions(self):
  rs=[rec('080°',v,100) for v in (85,85.2,85.4)];x=read(rs);self.assertEqual(x['records'],rs);self.assertEqual(x['stats']['merged'],0);self.assertEqual(x['groups'][0]['status'],'ambiguous-near-captions')
 def test_distinct_values_or_non_headings_are_never_collapsed(self):
  for rs in ([rec('080°',85,100),rec('081°',85,100)],[rec('08',85,100)]*2,[rec('000°',85,100),rec('360°',85,100)]):self.assertEqual(read(rs)['records'],rs)
 def test_one_caption_position_is_selected_not_averaged(self):
  x=read([rec('080°',85.1,100.1),rec('080°',85,100)]);self.assertEqual((x['records'][0]['x'],x['records'][0]['y']),(85,100));self.assertEqual(x['groups'][0]['canonicalIndex'],1)
 def test_4096_records_then_excess(self):
  rs=[rec('invented',i,0) for i in range(4096)];self.assertEqual(read(rs)['stats']['records'],4096)
  with self.assertRaises(ValueError):read(rs+[rec('invented',5000,0)])
 def test_256_overprints_then_excess(self):
  x=read([rec('080°',85,100) for _ in range(256)]);self.assertEqual(x['stats']['headings'],256);self.assertEqual(x['stats']['merged'],255)
  with self.assertRaises(ValueError):read([rec('080°',85,100)]*257)
 def test_exact_work_and_output_then_one_less(self):
  x=read();n=len(json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  for key,val in [('MAX_CHECKS',x['stats']['checks']),('MAX_OUTPUT',n)]:
   with patch.object(H,key,val):self.assertEqual(read(),x)
   with patch.object(H,key,val-1),self.assertRaises(ValueError):read()
 def test_bad_positions_foreign_record_and_unknown_fields_refuse(self):
  for extra in ({'x':float('nan')},{'page':3},{'sha256':'b'*64},{'box':[0,0,1,float('inf')]},{'method':[]},{'unexpected':'field'}):
   with self.assertRaises(ValueError):read([{**rec('080°',85,100),**extra}])
 def test_shared_source_axes_recover_without_changing_canonical_positions(self):
  objects=[{'ref':'L0','stroke':True,'fill':False,'linewidth':4,'stroking_color':[0,0,0],'path':[['m',[100,100]],['l',[200,100]]]}];rs=[rec('080°',85,100),rec('080°',85.01,100.02),rec('260°',215,100),rec('08',90,100),rec('26',210,100)];kw={'bounds':[0,0,300,300],'sha256':SHA,'page':2};old=axes(objects,rs,**kw);x=read(rs);new=axes(objects,x['records'],**kw);self.assertEqual(old['axes'],[]);self.assertEqual(sorted(z['runways'] for z in new['axes']),[['08'],['26']]);self.assertEqual(new['axes'][0]['headingEvidence'][0]['pdfXY'],[85,100])
 def test_repeat_with_without_prior_product_or_base_no_io_and_input_unchanged(self):
  import builtins
  rs=[rec('080°',85,100),rec('080°',85.01,100.02)];saved=copy.deepcopy(rs);expected=json.dumps(read(rs),sort_keys=True)
  with tempfile.TemporaryDirectory() as d:
   for prior in (False,True):
    if prior:
     for name in ('previous.json','aerodromes.json'):(pathlib.Path(d)/name).write_text('{}')
    with patch.object(builtins,'open',side_effect=AssertionError('IO')):self.assertEqual(json.dumps(read(rs),sort_keys=True),expected)
  self.assertEqual(rs,saved)
 def test_whole_pdf_both_apis_keep_the_overprint_proof(self):
  import io,hashlib,vac_auto as V
  from pypdf import PdfReader,PdfWriter
  from pypdf.generic import DecodedStreamObject,NameObject
  from test_vac_caption_mask_turns import original
  pdf=PdfReader(io.BytesIO(original()));w=PdfWriter();w.add_page(pdf.pages[0]);p=w.pages[0];ops=p.get_contents().get_data()+b'\nBT /F1 7 Tf 1 0 0 1 174.06 300 Tm (090\xb0) Tj ET';stream=DecodedStreamObject();stream.set_data(ops);p[NameObject('/Contents')]=w._add_object(stream);body=io.BytesIO();w.write(body)
  with tempfile.TemporaryDirectory() as d:
   path=pathlib.Path(d)/'invented.pdf';path.write_bytes(body.getvalue());entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(path),'sha256':hashlib.sha256(body.getvalue()).hexdigest()}}};a=V.automatic_seed(entry);b=V.extract_automatic(entry);x=b['vac']['headingOverprintCandidates'];self.assertEqual(a['vac']['headingOverprintCandidates'],x);self.assertGreaterEqual(x['VAC'][0]['stats']['merged'],1);self.assertTrue(any(g['text']=='090°' and len(g['sourceRecords'])==2 for g in x['VAC'][0]['groups']))
if __name__=='__main__':unittest.main()
