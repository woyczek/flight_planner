"""Invented source archives prove byte identity and the aggregate UTF-8 budget."""
import hashlib,pathlib,sys,tempfile,unittest,zipfile
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from aip import package as P
from aip.common import Refusal

class PackageByteProvenance(unittest.TestCase):
 def archive(self,folder,items):
  p=pathlib.Path(folder)/'invented.zip'
  with zipfile.ZipFile(p,'w') as z:
   for name,body in items:z.writestr(name,body)
  return p
 def test_same_bytes_have_same_identity_despite_two_names(self):
  body=b'\xef\xbb\xbf<html><p>Invented source.</p></html>'
  with tempfile.TemporaryDirectory() as d:
   p=self.archive(d,[('a.html',body),('b.html',body)])
   m=P.read_members(str(p),{'members':{'left':'a.html','right':'b.html'}})
   self.assertEqual(m.origins['left'],m.origins['right']);self.assertEqual(m.origins['left']['sha256'],hashlib.sha256(body).hexdigest());self.assertEqual(set(m),{'left','right'})
 def test_changed_bytes_under_same_name_change_identity(self):
  with tempfile.TemporaryDirectory() as d:
   a=P.read_members(str(self.archive(d,[('a.html',b'one')])),{'members':{'x':'a.html'}})
   b=P.read_members(str(self.archive(d,[('a.html',b'two')])),{'members':{'x':'a.html'}})
   self.assertNotEqual(a.origins['x']['sha256'],b.origins['x']['sha256'])
 def test_aggregate_bound_counts_bytes_not_decoded_characters(self):
  with tempfile.TemporaryDirectory() as d:
   p=self.archive(d,[('a.html','éé'.encode()),('b.html',b'x')]);profile={'members':{'routes':['a.html','b.html']}}
   with patch.object(P,'MAX_TOTAL',5):self.assertEqual(P.read_members(str(p),profile)['routes'],['éé','x'])
   with patch.object(P,'MAX_TOTAL',4):
    with self.assertRaises(Refusal):P.read_members(str(p),profile)
 def test_invalid_utf8_still_refuses_instead_of_hash_only_success(self):
  with tempfile.TemporaryDirectory() as d:
   p=self.archive(d,[('a.html',b'\xff')])
   with self.assertRaises(Refusal):P.read_members(str(p),{'members':{'x':'a.html'}})
 def test_text_api_preserves_previous_strings(self):
  with tempfile.TemporaryDirectory() as d:
   p=self.archive(d,[('a.html','Invented é'.encode())])
   with P.Package(p) as pkg:self.assertEqual(pkg.text('a.html'),'Invented é')

if __name__=='__main__':unittest.main()
