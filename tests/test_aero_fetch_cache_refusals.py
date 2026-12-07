"""Invented directories and failures: cache refusals remain closed and spoken."""
import datetime,pathlib,sys,tempfile,unittest
from unittest.mock import Mock,patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
import aero_fetch
from aip import site_cache

class CacheRefusals(unittest.TestCase):
 def check_provider(self,root,provider,get):
  target=pathlib.Path(root)/'sia/zones'/('ee' if provider=='eans' else 'fi');target.mkdir(parents=True,exist_ok=True);kept=target/'invented-existing.geojson';kept.write_bytes(b'{"invented":true}')
  files,errors=getattr(aero_fetch,provider)(root,datetime.date(2030,1,5),get)
  self.assertEqual(files,[]);self.assertEqual(len(errors),1);self.assertIn('cache local',errors[0]);self.assertIn('rien n’a été téléchargé ni installé',errors[0]);self.assertEqual(kept.read_bytes(),b'{"invented":true}');get.assert_not_called()
 def test_foreign_files_over_quota_are_refused_with_a_sentence(self):
  for provider in ('eans','fintraffic'):
   with self.subTest(provider=provider),tempfile.TemporaryDirectory() as root:
    folder=pathlib.Path(root)/'local/sources'/provider/'http';folder.mkdir(parents=True);foreign=folder/'desktop.ini';foreign.write_bytes(b'x'*101)
    with patch.object(site_cache,'MAX_BYTES',100):self.check_provider(root,provider,Mock())
    self.assertEqual(foreign.read_bytes(),b'x'*101)
 def test_junction_or_link_is_still_refused_with_a_sentence(self):
  for provider in ('eans','fintraffic'):
   with self.subTest(provider=provider),tempfile.TemporaryDirectory() as root,tempfile.TemporaryDirectory() as outside:
    link=pathlib.Path(root)/'local/sources'/provider/'http';link.parent.mkdir(parents=True);sentinel=pathlib.Path(outside)/'untouched.txt';sentinel.write_text('invented',encoding='utf-8')
    try:link.symlink_to(outside,target_is_directory=True)
    except OSError:
     try:
      import _winapi
      _winapi.CreateJunction(outside,str(link))
     except (ImportError,AttributeError,OSError):self.skipTest('link creation unavailable')
    self.check_provider(root,provider,Mock());self.assertEqual(sentinel.read_text(encoding='utf-8'),'invented')
 def test_operating_system_error_during_cache_construction_is_spoken(self):
  for provider in ('eans','fintraffic'):
   with self.subTest(provider=provider),tempfile.TemporaryDirectory() as root,patch.object(site_cache,'cached_get',side_effect=PermissionError('invented refusal')):
    self.check_provider(root,provider,Mock())

if __name__=='__main__':unittest.main()
