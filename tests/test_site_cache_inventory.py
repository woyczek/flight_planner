"""Invented source-cache entries: incremental inventory, accounting and eviction."""
import hashlib,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from aip import site_cache as C
from aip.site_fetch import _get,SiteError

def seed(root,records=682):
 folder=pathlib.Path(root)/'local/sources/invented/http';folder.mkdir(parents=True)
 for i in range(records):
  url='https://publisher.invalid/old-'+str(i)+'.pdf';body=('%PDF-1.4 invented '+str(i)).encode();key=hashlib.sha256(url.encode()).hexdigest();digest=hashlib.sha256(body).hexdigest()
  d={'schema':2,'url':url,'final':url,'sha256':digest,'bytes':len(body),'validatedAt':9000000+i,'edition':'2030-01-03','name':'old-'+str(i)+'.pdf','original':True}
  (folder/(key+'.json')).write_text(json.dumps(d),encoding='utf-8');(folder/(key+'-manifest.json')).write_text('{}',encoding='utf-8');(folder/(digest+'.bin')).write_bytes(body)
 return folder

class Inventory(unittest.TestCase):
 def test_full_inventory_is_read_once_and_updated_at_each_eviction(self):
  with tempfile.TemporaryDirectory() as root:
   folder=seed(root)
   self.assertEqual(len(list(folder.iterdir())),2046)
   scan=C.os.scandir;read=C.safe_json.read
   with patch.object(C.os,'scandir',wraps=scan) as scans,patch.object(C.safe_json,'read',wraps=read) as reads:
    f=C.cached_get(root,'invented',lambda url,n:(('%PDF invented '+url).encode(),url),clock=lambda:10000000);f.pin_edition('2030-01-31')
    for i in range(12):_get(f,'https://publisher.invalid/new-'+str(i)+'.pdf',100)
    self.assertFalse(f.needs_revalidation('2030-01-31'))
    self.assertEqual(_get(f,'https://publisher.invalid/new-11.pdf',100),b'%PDF invented https://publisher.invalid/new-11.pdf')
    self.assertEqual(scans.call_count,1);self.assertEqual(reads.call_count,682)
   self.assertEqual(f.cache_stats['evicted'],36);self.assertEqual(len(list(folder.iterdir())),2046)
   # A fresh transport must reconstruct the same valid accounting and replay.
   g=C.cached_get(root,'invented',lambda *a:self.fail('unexpected request'),clock=lambda:10000000)
   self.assertEqual(_get(g,'https://publisher.invalid/new-11.pdf',100),b'%PDF invented https://publisher.invalid/new-11.pdf')
 def test_foreign_files_are_preserved_counted_and_charged_at_exact_file_bound(self):
  with tempfile.TemporaryDirectory() as root:
   folder=seed(root);foreign={'desktop.ini':b'invented desktop metadata','old (conflict).pdf':b'invented conflict copy'}
   for name,body in foreign.items():(folder/name).write_bytes(body)
   self.assertEqual(len(list(folder.iterdir())),C.MAX_FILES)
   f=C.cached_get(root,'invented',lambda url,n:(b'%PDF invented new',url));self.assertEqual(f.cache_stats['ignored'],2);f.pin_edition('2030-01-31');_get(f,'https://publisher.invalid/new.pdf',100)
   self.assertEqual(len(list(folder.iterdir())),C.MAX_FILES);self.assertGreater(f.cache_stats['evicted'],0)
   for name,body in foreign.items():self.assertEqual((folder/name).read_bytes(),body)
   (folder/'another.conflict').write_bytes(b'invented')
   with self.assertRaisesRegex(ValueError,'quota'):C.cached_get(root,'invented',None)
 def test_foreign_bytes_still_spend_the_source_quota(self):
  with tempfile.TemporaryDirectory() as root:
   folder=seed(root,0);(folder/'desktop.ini').write_bytes(b'x'*100)
   with patch.object(C,'MAX_BYTES',100):
    f=C.cached_get(root,'invented',lambda url,n:(b'<html>Invented</html>',url));self.assertEqual(f.cache_stats['ignored'],1)
    with self.assertRaises(SiteError):_get(f,'https://publisher.invalid/new.html',100)
   self.assertEqual((folder/'desktop.ini').read_bytes(),b'x'*100)
 def test_shared_blob_survives_eviction_of_one_metadata_owner(self):
  with tempfile.TemporaryDirectory() as root:
   body=b'%PDF invented shared';f=C.cached_get(root,'invented',lambda url,n:(body,url));f.pin_edition('2030-01-03');_get(f,'https://publisher.invalid/old.pdf',100);f.pin_edition('2030-01-31');_get(f,'https://publisher.invalid/current.pdf',100)
   with patch.object(C,'MAX_FILES',7):_get(f,'https://publisher.invalid/another.pdf',100)
   blob=pathlib.Path(root)/'local/sources/invented/http'/(hashlib.sha256(body).hexdigest()+'.bin');self.assertEqual(blob.read_bytes(),body)
   self.assertEqual(_get(f,'https://publisher.invalid/current.pdf',100),body)

if __name__=='__main__':unittest.main()
