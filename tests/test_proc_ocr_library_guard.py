"""The native dependency is judged before any manually launched OCR PDF open."""
import pathlib,sys,types,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
import proc_ocr as O
import pdf_guard as G
class GuardedOCR(unittest.TestCase):
 def test_refused_versions_never_import_or_open_a_native_pdf(self):
  for function in (O.render_page,O.page_count):
   for version in (None,'5.14.0','6.0.0'):
    def package(name):
     if version is None:
      from importlib.metadata import PackageNotFoundError
      raise PackageNotFoundError(name)
     return version
    opened=[];fake=types.SimpleNamespace(PdfDocument=lambda path:opened.append(path))
    with patch('importlib.metadata.version',side_effect=package),patch.dict(sys.modules,{'pypdfium2':fake}):
     with self.assertRaises(SystemExit) as caught:function('invented.pdf')
    self.assertFalse(opened);self.assertEqual(str(caught.exception),G.library_sentence('pypdfium2','missing' if version is None else 'old' if version=='5.14.0' else 'new'))
 def test_accepted_library_opens_and_closes_after_check(self):
  events=[]
  class Document:
   def __init__(self,path):events.append(('open',path))
   def __len__(self):return 3
   def __getitem__(self,page):events.append(('page',page));return self
   def render(self,scale):events.append(('scale',scale));return self
   def to_pil(self):return 'invented-image'
   def close(self):events.append('close')
  for function,expected in ((O.render_page,'invented-image'),(O.page_count,3)):
   events.clear()
   with patch.object(G,'check_library',side_effect=lambda name,plain=False:events.append(('guard',name,plain))),patch.dict(sys.modules,{'pypdfium2':types.SimpleNamespace(PdfDocument=Document)}):self.assertEqual(function('invented.pdf'),expected)
   self.assertEqual(events[0],('guard','pypdfium2',True));self.assertEqual(events[-1],'close')
if __name__=='__main__':unittest.main()
