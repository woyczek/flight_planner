import json,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import pdf_grid_child as R,pdf_guard
class GridWork(unittest.TestCase):
 def run_child(self,h,v,repeat=False):
  calls=[]
  class Page:
   width=1000;height=1000;chars=[];page_number=1
   edges=[{'orientation':'h','top':(i%100 if repeat else i)+10} for i in range(h)]+[{'orientation':'v','x0':(i%100 if repeat else i)+10} for i in range(v)]
   def find_tables(self):calls.append('find');return []
   def extract_words(self,**kw):return []
   def close(self):pass
  class Doc:
   pages=[Page()]
   def __enter__(self):return self
   def __exit__(self,*args):pass
  mod=types.SimpleNamespace(open=lambda p:Doc())
  with tempfile.TemporaryDirectory() as td,patch.dict(sys.modules,{'pdfplumber':mod}),patch.object(R,'_setup',return_value=None),patch.object(pdf_guard,'judge',return_value='ok'),patch.object(pdf_guard,'BOUNDS_ERROR',None),patch('importlib.metadata.version',return_value='1'),patch.object(sys,'argv',['child','invented.pdf',str(Path(td)/'out.json'),'0','1','200000','[]']):R.main()
  return calls
 def test_exact_ten_thousand_positions_calls_table_finder(self):self.assertEqual(self.run_child(100,100),['find'])
 def test_product_is_refused_before_table_finder(self):
  with self.assertRaisesRegex(ValueError,'grid.*bound'):self.run_child(101,100)
 def test_exact_twenty_thousand_edges_are_accepted(self):self.assertEqual(self.run_child(20000,0,repeat=True),['find'])
 def test_edge_count_is_also_bounded(self):
  with self.assertRaisesRegex(ValueError,'grid.*bound'):self.run_child(20001,0,repeat=True)
if __name__=='__main__':unittest.main()
