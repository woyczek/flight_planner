import sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import pdf_ocr_words_child as R,pdf_guard
class OcrPixels(unittest.TestCase):
 def run_child(self,width,height):
  calls=[]
  class Image:
   def __init__(self):self.width=width;self.height=height
   def convert(self,v):return self
  class Page:
   def get_size(self):return width/3,height/3
   def render(self,**kw):calls.append('render');return types.SimpleNamespace(to_pil=lambda:Image())
   def close(self):pass
  class Doc:
   def __len__(self):return 1
   def __getitem__(self,n):return Page()
   def close(self):pass
  class Engine:
   def __call__(self,a):calls.append('ocr');return [],0
  mods={'pypdfium2':types.SimpleNamespace(PdfDocument=lambda p:Doc()),'numpy':types.SimpleNamespace(asarray=lambda x:None),'rapidocr_onnxruntime':types.SimpleNamespace(RapidOCR=lambda **kw:Engine())}
  with tempfile.TemporaryDirectory() as td,patch.dict(sys.modules,mods),patch.object(R,'_setup',return_value=None),patch.object(pdf_guard,'judge',return_value='ok'),patch.object(pdf_guard,'BOUNDS_ERROR',None),patch('importlib.metadata.version',return_value='1'),patch.object(sys,'argv',['child','invented.pdf',str(Path(td)/'out.json'),'0','1','200000','[]']):R.main()
  return calls
 def test_exact_seven_million_rendered_pixels_is_accepted(self):self.assertIn('ocr',self.run_child(2000,3500))
 def test_nine_million_is_refused_by_child(self):
  with self.assertRaisesRegex(ValueError,'pixel bound'):self.run_child(3000,3000)
if __name__=='__main__':unittest.main()
