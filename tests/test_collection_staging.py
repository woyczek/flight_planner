"""Invented reserve originals enter pdf_guard only through owned upload staging."""
import hashlib,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
import base_upload as U
import pdf_guard
class CollectionStaging(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.tmp.name);self.body=b'%PDF-1.4\n% Invented original for staging path checks only.\n';self.digest=hashlib.sha256(self.body).hexdigest();self.folder=pathlib.Path(U._reserve(str(self.root),'fintraffic'));self.folder.mkdir(parents=True,exist_ok=True);self.path=self.folder/(self.digest+'.pdf');self.path.write_bytes(self.body)
 def tearDown(self):self.tmp.cleanup()
 def test_guard_accepts_owned_path_original_preserved_and_staging_removed(self):
  with U._collection_staged(str(self.root),'fintraffic',self.digest) as path:
   staged=pathlib.Path(path);self.assertEqual(staged.read_bytes(),self.body);self.assertNotEqual(staged,self.path);self.assertTrue(staged.is_relative_to(self.root/'local/upload'));self.assertEqual(pathlib.Path(pdf_guard.safe_pdf(str(self.root),path)),staged)
  self.assertFalse(staged.exists());self.assertEqual(self.path.read_bytes(),self.body)
 def test_guard_still_refuses_reserve_path_directly(self):
  with self.assertRaises(pdf_guard.PdfError):pdf_guard.safe_pdf(str(self.root),str(self.path))
 def test_exception_cleans_only_owned_staging(self):
  with self.assertRaisesRegex(RuntimeError,'invented'):
   with U._collection_staged(str(self.root),'fintraffic',self.digest) as path:
    staged=pathlib.Path(path);raise RuntimeError('invented')
  self.assertFalse(staged.exists());self.assertTrue(self.path.exists())
 def test_changed_original_never_enters_guarded_staging(self):
  self.path.write_bytes(self.body+b'changed')
  with self.assertRaises(U.Refused):
   with U._collection_staged(str(self.root),'fintraffic',self.digest):self.fail('accepted changed bytes')
  self.assertFalse((self.root/'local/upload').exists())
 def test_exact_input_bound_and_one_more(self):
  with patch.object(U,'COLLECT_PIECE',len(self.body)):
   with U._collection_staged(str(self.root),'fintraffic',self.digest) as path:self.assertEqual(pathlib.Path(path).read_bytes(),self.body)
  with patch.object(U,'COLLECT_PIECE',len(self.body)-1):
   with self.assertRaises(U.Refused):
    with U._collection_staged(str(self.root),'fintraffic',self.digest):self.fail('over bound')
 def test_digest_cannot_be_a_path(self):
  for digest in ('../escape','A'*64,'0'*65,None):
   with self.assertRaises(U.Refused):
    with U._collection_staged(str(self.root),'fintraffic',digest):self.fail('invalid identity')
if __name__=='__main__':unittest.main()
