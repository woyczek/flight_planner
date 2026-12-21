"""Invented overprinted procedure tables and source-word proofs, no originals."""
import copy,hashlib,io,json,os,pathlib,sys,tempfile,unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(pathlib.Path(__file__).parent)]
import proc_pdf_titles as H
from test_vac_auto_circuits import invented_pdf


def fragments():
 return [(100.,30.,0,'QAAAB'),(100.,30.,1,'QAAAB 3C\n'),(100.,30.,2,'QAAAB 3C\n'),(100.,44.,3,'B 3C'),(120.,70.,4,'CF QZ901 - 090 089.4 - - 800 - - RNAV 1')]
def words():return [{'row':100.,'column':30.,'text':'QAAAB 3C'},{'row':120.,'column':70.,'text':'CF QZ901'}]
def pdf(duplicates=1,partial=False):
 labels=[{'text':'SID RNAV RWY 07','x':30,'y':50},{'text':'Accuracy (NM) NAV Spec','x':30,'y':70}]
 for title,y,fix in [('QAAAB 3C',100,'QAAAB'),('QAAAC 3C',160,'QAAAC')]:
  labels.extend({'text':title,'x':30,'y':y} for _ in range(duplicates))
  if partial:labels.append({'text':title[:5],'x':30,'y':y})
  labels.extend([{'text':'CF QZ901 - 070 069.4 - - 800 - 160 RNAV 1','x':70,'y':y+15},{'text':'TF '+fix+' - 115 114.4 8.2 - - - - RNAV 1','x':70,'y':y+30}])
 return invented_pdf({'size':[360,300],'objects':[],'labels':labels})

class Titles(unittest.TestCase):
 def test_position_proved_duplicate_and_split_fragments_removed_only(self):
  f=fragments();before=copy.deepcopy(f);r=H.read(f,words());self.assertEqual(r['fragments'],[(100.,30.,1,'QAAAB 3C'),f[-1]]);self.assertEqual(r['stats']['removedFragments'],3);self.assertEqual(f,before)
 def test_exact_title_at_different_positions_is_not_deduplicated(self):
  f=[(10,20,0,'QAAAB 3C'),(40,20,1,'QAAAB 3C')];self.assertEqual(H.read(f,[])['fragments'],f)
 def test_missing_ambiguous_wrong_or_displaced_word_refuses(self):
  for w in ([],words()+[dict(words()[0])],[{'row':100,'column':30,'text':'QAAAC 3C'}],[{'row':100,'column':31,'text':'QAAAB 3C'}]):
   with self.assertRaises(ValueError):H.read(fragments(),w)
 def test_unrelated_cell_on_same_source_row_refuses_not_dropped(self):
  with self.assertRaises(ValueError):H.read(fragments()+[(100,100,5,'1800')],words())
  with self.assertRaises(ValueError):H.read(fragments(),words()+[{'row':100,'column':100,'text':'1800'}])
 def test_fragment_and_word_bounds_exact_then_next(self):
  f=[(i/100,0,i,'x') for i in range(H.MAX_FRAGMENTS)];self.assertEqual(H.read(f,[])['fragments'],f)
  with self.assertRaises(ValueError):H.read(f+[(0,0,H.MAX_FRAGMENTS,'x')],[])
  w=[{'row':0,'column':0,'text':''} for _ in range(H.MAX_WORDS)];H.read([],w)
  with self.assertRaises(ValueError):H.read([],w+[w[0]])
 def test_title_bound_exact_and_next(self):
  f=[];w=[]
  for i in range(H.MAX_TITLES):
   f.extend([(i*10,30,len(f),'QAAAB 3C'),(i*10,30,len(f)+1,'QAAAB 3C')]);w.append({'row':i*10,'column':30,'text':'QAAAB 3C'})
  self.assertEqual(H.read(f,w)['stats']['titles'],H.MAX_TITLES)
  f.extend([(19000,30,len(f),'QAAAB 3C'),(19000,30,len(f)+1,'QAAAB 3C')])
  with self.assertRaises(ValueError):H.read(f,w)
 def test_character_and_check_budgets_exact_and_next(self):
  f=[(0,0,0,'x'*H.MAX_CHARS)];H.read(f,[])
  with self.assertRaises(ValueError):H.read([(0,0,0,'x'*(H.MAX_CHARS+1))],[])
  n=H.read(fragments(),words())['stats']['checks']
  with patch.object(H,'MAX_CHECKS',n):H.read(fragments(),words())
  with patch.object(H,'MAX_CHECKS',n-1):
   with self.assertRaises(ValueError):H.read(fragments(),words())
 def test_invalid_finite_and_fragment_values_refuse(self):
  for f in [[(float('nan'),0,0,'QAAAB 3C')],[(0,float('inf'),0,'QAAAB 3C')],[(0,0,True,'QAAAB 3C')],[(0,0,0,1)],[(0,0,0,'x'),(0,0,0,'y')]]:
   with self.assertRaises(ValueError):H.read(f,[])

class SourcePDF(unittest.TestCase):
 def read(self,body):
  from pypdf import PdfReader
  from proc_pdf import rows_from_pdf
  return rows_from_pdf('not-used',reader=PdfReader(io.BytesIO(body)))
 def test_whole_pdf_duplicate_titles_keep_each_route_and_constraints(self):
  from proc_sia import parse_code_table
  ordinary=self.read(pdf());overprinted=self.read(pdf(9,True));self.assertEqual(overprinted,ordinary)
  a=parse_code_table(ordinary);b=parse_code_table(overprinted);self.assertEqual(a,b);self.assertEqual([g['label'] for g in b['groups']],['QAAAB 3C','QAAAC 3C']);self.assertEqual([g['legs'][-1]['id'] for g in b['groups']],['QAAAB','QAAAC']);self.assertEqual(b['runways'],['07']);self.assertEqual((b['read'],b['rows']),(4,4))
 def test_native_character_cap_before_dedup_at_limit_then_next(self):
  from types import SimpleNamespace
  from unittest.mock import MagicMock
  words=[{'text':label,'x0':30,'chars':[{'matrix':[1,0,0,1,30,y]}]} for label,y in [('QAAAB 3C',200),('QAAAC 3C',140)]]
  for n in (H.MAX_SOURCE_CHARS,H.MAX_SOURCE_CHARS+1):
   page=SimpleNamespace(chars=[{}]*n);page.dedupe_chars=MagicMock(return_value=page);page.extract_words=MagicMock(return_value=words)
   context=MagicMock();context.__enter__.return_value=SimpleNamespace(pages=[page])
   with patch('pdfplumber.open',return_value=context):
    if n==H.MAX_SOURCE_CHARS:self.assertEqual(self.read(pdf(5)),self.read(pdf()))
    else:
     with self.assertRaises(ValueError):self.read(pdf(5))
     page.dedupe_chars.assert_not_called()
 def test_multiple_source_pages_keep_reader_stream_and_no_prior_page_state(self):
  from pypdf import PdfReader,PdfWriter
  from proc_pdf import rows_from_pdf
  writer=PdfWriter()
  for body in (pdf(7,True),pdf()):writer.add_page(PdfReader(io.BytesIO(body)).pages[0])
  data=io.BytesIO();writer.write(data);reader=PdfReader(io.BytesIO(data.getvalue()))
  expected=self.read(pdf());self.assertEqual(rows_from_pdf('not-used',0,reader),expected);self.assertFalse(reader.stream.closed);self.assertEqual(rows_from_pdf('not-used',1,reader),expected)
 def test_ordinary_pdf_does_not_need_optional_word_decoder(self):
  with patch.object(H,'read',side_effect=AssertionError('unexpected fallback')):self.assertTrue(self.read(pdf()))
 def test_repeat_and_previous_products_or_base_cannot_change_reading(self):
  body=pdf(7,True);expected=self.read(body)
  with tempfile.TemporaryDirectory() as name:
   before=pathlib.Path.cwd()
   try:
    os.chdir(name);self.assertEqual(self.read(body),expected)
    for n in ('proc/2033-01-20/ZZZZ.json','data/sia/base/aerodromes.json','previous.json'):
     p=pathlib.Path(n);p.parent.mkdir(parents=True,exist_ok=True);p.write_text('{broken previous product')
    self.assertEqual(self.read(body),expected)
   finally:os.chdir(before)

if __name__=='__main__':unittest.main()
