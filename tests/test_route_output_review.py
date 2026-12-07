"""Invented amplified source trees are measured before serialization."""
import hashlib,pathlib,sys,unittest
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools'),str(pathlib.Path(__file__).parent)]
import aip_fact_encoding as E
import aip45_routes as R
import aip45_frontier_paths as F
from aip45_route_fixtures import members,document,route,point,leg
from frontier_path_fixtures import sample
class Output(unittest.TestCase):
 def test_exact_finite_size_and_repeated_occurrences(self):
  child={'x':'abc','y':[1,True,None,2.5]};v=[child]*20;size=len(E.encoded(v));self.assertEqual(E.measure(v,size),size)
  with self.assertRaises(ValueError):E.measure(v,size-1)
 def test_no_large_container_is_serialized_to_measure_amplification(self):
  leaf={'data':'x'*4000};value=[leaf]*10000;original=E.encoded
  def scalar(v):
   if isinstance(v,(dict,list)):raise AssertionError('container serialization')
   return original(v)
  with patch.object(E,'encoded',side_effect=scalar):
   with self.assertRaisesRegex(ValueError,'size bound'):E.measure(value)
 def test_cycles_and_nonfinite_values_are_refused(self):
  a=[];a.append(a)
  for v in [a,{'x':float('nan')},{3:'bad'},(1,2)]:
   with self.assertRaises(ValueError):E.measure(v)
 def test_rich_point_repeated_by_route_legs_never_enters_whole_json_encoding(self):
  rich=point().replace('</Dpn>','<metadata>'+'<x/>'*10000+'</metadata></Dpn>');text=document(route()+rich+point(3,'ZAAAC','520600N')+''.join(leg(10+i) for i in range(256)))
  with patch.object(R,'encoded',side_effect=AssertionError('whole result encoded')):
   with self.assertRaisesRegex(ValueError,'size bound'):R.read_part(text,limit=256)
 def test_raw_byte_provenance_preserves_bom_and_no_xml_page_is_invented(self):
  for reader,text in [(R,document(members())),(F,sample())]:
   body=b'\xef\xbb\xbf'+text.encode();d=reader.read_bytes(body);self.assertEqual(d['source']['sha256'],hashlib.sha256(body).hexdigest());self.assertNotIn('page',d['source']);self.assertNotIn('inputTextSha256',d['source']);self.assertIsNone(reader.read(text)['source']['sha256'])
if __name__=='__main__':unittest.main()
