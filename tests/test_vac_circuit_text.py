"""Invented circuit/aircraft text; evidence never becomes a permission."""
import copy,hashlib,io,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools/report-vfr'))
import vac_circuit_text as T
SHA='a'*64

def read(text='Traffic patterns for helicopters are restricted.',pages=None):return T.read([{'page':1,'text':text}] if pages is None else pages,sha256=SHA,kind='VAC')
class CircuitText(unittest.TestCase):
 def test_french_and_english_terms_keep_exact_source_offsets(self):
  for text,family in [('Tours de piste et exercices proches du sol interdits aux hélicoptères.','helicopter'),('Traffic patterns are prohibited for gliders.','glider'),('Les remorqueurs suivent le circuit indiqué.','towing'),('Les avions suivent le tour de piste indiqué.','powered-aircraft')]:
   x=read(text);self.assertEqual(x['verdict'],'source-terms-found');self.assertTrue(any(family in r['familyMentions'] for r in x['rows']))
   for r in x['rows']:
    self.assertEqual(text[r['start']:r['end']],r['text']);self.assertEqual(r['binding'],'unbound-source-context');self.assertEqual(r['interpretation'],'unresolved')
    for m in r['mentions']:self.assertEqual(text[m['start']:m['end']],m['text'])
 def test_wrapped_term_and_following_condition_are_retained(self):
  text='Invented heading\nTour de\npiste restricted\nfor gliders.\nEnd.';x=read(text);self.assertEqual(x['rows'][0]['mentions'][0]['text'],'Tour de\npiste');self.assertIn('for gliders.',x['rows'][0]['text']);self.assertEqual(x['rows'][0]['mentions'][0]['line'],2)
 def test_no_terms_or_empty_text_is_not_an_absence_certificate(self):
  for text in ('Invented ordinary heading',''):
   x=read(text);self.assertEqual(x['verdict'],'no-source-terms');self.assertTrue(x['requiresReview']);self.assertEqual(x['rows'],[]);self.assertNotIn('absence',json.dumps(x))
  self.assertEqual(read('')['unreadPages'],[{'page':1,'reason':'empty-text'}])
 def test_runway_and_qfu_mentions_never_supply_a_hand_or_category(self):
  x=read('Preferred QFU 123.\nPiste non revêtue : usage limité.');self.assertEqual(x['rows'][0]['familyMentions'],[]);self.assertNotIn('preferredHand',json.dumps(x));self.assertNotIn('runway',x['rows'][0])
 def test_400_pages_and_one_more(self):
  p=[{'page':i,'text':''} for i in range(1,401)];self.assertEqual(read(pages=p)['stats']['pages'],400)
  with self.assertRaises(ValueError):read(pages=p+[{'page':401,'text':''}])
 def test_exact_page_and_cumulative_character_bounds_then_excess(self):
  s='x'*200000;self.assertEqual(read(s)['stats']['characters'],200000)
  with self.assertRaises(ValueError):read(s+'x')
  p=[{'page':i,'text':s} for i in range(1,11)];self.assertEqual(read(pages=p)['stats']['characters'],2000000)
  with self.assertRaises(ValueError):read(pages=p+[{'page':11,'text':'x'}])
 def test_12000_lines_then_excess(self):
  self.assertEqual(read('\n'*11999)['rows'],[])
  with self.assertRaises(ValueError):read('\n'*12000)
 def test_4096_context_characters_then_excess(self):
  s='TDP '+'x'*4092;self.assertEqual(len(read(s)['rows'][0]['text']),4096)
  with self.assertRaises(ValueError):read(s+'x')
 def test_actual_4096_mentions_and_one_more(self):
  p=[{'page':i,'text':'TDP '*64} for i in range(1,65)];self.assertEqual(read(pages=p)['stats']['matches'],4096)
  with self.assertRaises(ValueError):read(pages=p+[{'page':65,'text':'TDP'}])
  with self.assertRaises(ValueError):read('TDP '*65)
 def test_512_rows_then_excess(self):
  self.assertEqual(read(('TDP\n'+'\n'*5)*512)['stats']['rows'],512)
  with self.assertRaises(ValueError):read(('TDP\n'+'\n'*5)*513)
 def test_exact_work_and_output_then_excess(self):
  x=read();n=len(json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  for key,val in [('MAX_WORK',x['stats']['work']),('MAX_OUTPUT',n)]:
   with patch.object(T,key,val):self.assertEqual(read(),x)
   with patch.object(T,key,val-1),self.assertRaises(ValueError):read()
 def test_bad_page_source_and_duplicate_refuse(self):
  for p in ([{'page':0,'text':'TDP'}],[{'page':True,'text':''}],[{'page':1,'text':'TDP'}]*2,[{'page':1,'text':'TDP','kind':'invented'}]):
   with self.assertRaises(ValueError):read(pages=p)
  with self.assertRaises(ValueError):T.read([],sha256='X'*64,kind='VAC')
 def test_order_and_no_io_or_prior_product_dependence(self):
  import builtins
  p=[{'page':3,'text':'Circuit glider'},{'page':1,'text':'Tour de piste'}];saved=copy.deepcopy(p);expected=json.dumps(read(pages=p),sort_keys=True)
  with tempfile.TemporaryDirectory() as d:
   for prior in (False,True):
    if prior:
     for name in ('previous.json','aerodromes.json'):(pathlib.Path(d)/name).write_text('{}')
    with patch.object(builtins,'open',side_effect=AssertionError('IO')):self.assertEqual(json.dumps(read(pages=list(reversed(p))),sort_keys=True),expected)
  self.assertEqual(p,saved)
 def test_whole_pdf_both_apis_preserve_notes_on_a_non_drawing_page(self):
  from pypdf import PdfReader,PdfWriter
  from pypdf.generic import DictionaryObject,NameObject,DecodedStreamObject
  from test_vac_caption_mask_turns import original
  import vac_auto as V
  w=PdfWriter();w.append(PdfReader(io.BytesIO(original())));p=w.add_blank_page(400,600);font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')});p[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):w._add_object(font)})});stream=DecodedStreamObject();stream.set_data(b'BT /F1 10 Tf 20 500 Td (Traffic patterns are prohibited for helicopters.) Tj ET');p[NameObject('/Contents')]=w._add_object(stream);b=io.BytesIO();w.write(b);body=b.getvalue()
  with tempfile.TemporaryDirectory() as d:
   path=pathlib.Path(d)/'invented.pdf';path.write_bytes(body);entry={'icao':'ZZZZ','sources':{'VAC':{'file':str(path),'sha256':hashlib.sha256(body).hexdigest()}}};a=V.automatic_seed(entry);b=V.extract_automatic(entry);x=b['vac']['circuitTextCandidates']['VAC'];self.assertEqual(a['vac']['circuitTextCandidates']['VAC'],x);self.assertEqual(x['stats']['pages'],2);self.assertTrue(any(r['page']==2 and 'helicopter' in r['familyMentions'] for r in x['rows']));self.assertIn('forwardCategoryCandidates',b['vac']);self.assertTrue(all(r['verdict']=='doute' for r in b['vac']['circuits']))
if __name__=='__main__':unittest.main()
