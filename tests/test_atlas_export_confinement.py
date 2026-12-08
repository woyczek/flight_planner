"""Invented directories and byte sources: export must not traverse a junction."""
import hashlib,json,os,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from source_atlas import Atlas,private_output

class ExportConfinement(unittest.TestCase):
 @unittest.skipUnless(os.name=='nt','Windows junction test')
 def test_linked_json_junction_refuses_in_preflight_and_direct_export(self):
  import _winapi
  with tempfile.TemporaryDirectory() as root,tempfile.TemporaryDirectory() as outside:
   p=pathlib.Path(root);sources=p/'sources';sources.mkdir();out=p/'out';out.mkdir();link=out/'linked-json';sentinel=pathlib.Path(outside)/'untouched.txt';sentinel.write_text('invented sentinel',encoding='utf-8')
   body=b'%PDF-invented source';sha=hashlib.sha256(body).hexdigest();(sources/'ZZ_ENR_3_2.pdf').write_bytes(body);(sources/'facts.json').write_text(json.dumps({'pdfSha256':sha,'features':[]}),encoding='utf-8');atlas=Atlas({'invented':sources}).build();self.assertEqual(len(atlas.data),1)
   _winapi.CreateJunction(outside,str(link));self.assertTrue(link.is_junction());self.assertFalse(link.is_symlink())
   with self.subTest(entry='standalone preflight'),self.assertRaisesRegex(ValueError,'linked'):private_output(out)
   with self.subTest(entry='direct export'),self.assertRaisesRegex(ValueError,'linked'):atlas.export(out,'http://127.0.0.1:8800')
   self.assertEqual(sorted(x.name for x in pathlib.Path(outside).iterdir()),['untouched.txt']);self.assertEqual(sentinel.read_text(encoding='utf-8'),'invented sentinel');self.assertEqual(sorted(x.name for x in out.iterdir()),['linked-json'])
 def test_direct_export_checks_confinement_before_mkdir(self):
  with tempfile.TemporaryDirectory() as root:
   atlas=Atlas({'invented':root});out=pathlib.Path(root)/'out'
   with patch('aip.site_cache.confined',side_effect=ValueError('invented confinement refusal')) as guard,patch.object(pathlib.Path,'mkdir') as mkdir:
    with self.assertRaisesRegex(ValueError,'confinement'):atlas.export(out,'')
    guard.assert_called_once_with(out.absolute(),out.absolute()/'linked-json');mkdir.assert_not_called()
   self.assertFalse(out.exists())
 def test_regular_export_directory_is_created_only_inside_output(self):
  with tempfile.TemporaryDirectory() as root:
   atlas=Atlas({'invented':root});out=pathlib.Path(root)/'out';self.assertEqual(atlas.export(out,''),0);self.assertEqual(sorted(x.name for x in out.iterdir()),['linked-json'])

if __name__=='__main__':unittest.main()
