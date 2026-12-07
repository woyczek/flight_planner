"""Invented bytes: validation before persistence, quotas, expiry and confinement."""
import hashlib,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from aip import site_cache as C
from aip.site_fetch import _get,SiteError
URL='https://publisher.invalid/ZZ-ENR-4.4-en-GB.html'
BODY=b'<html>Invented source page</html>'
class SourceCache(unittest.TestCase):
 def test_no_write_before_validation_and_reuse_afterwards(self):
  with tempfile.TemporaryDirectory() as root:
   calls=[]
   def get(url,n):calls.append(url);return BODY,url
   f=C.cached_get(root,'invented',get);f(URL,100);self.assertEqual(list(pathlib.Path(root).rglob('*.bin')),[])
   _get(f,URL,100);g=C.cached_get(root,'invented',lambda *a:self.fail('network'));self.assertEqual(_get(g,URL,100),BODY);self.assertEqual(g.cache_stats['reused'],1)
 def test_protection_and_bad_redirect_are_not_persisted_or_replayed(self):
  for body,final in [(b'<html>Just a moment...</html>',URL),(BODY,'https://evil.invalid/a.html')]:
   with tempfile.TemporaryDirectory() as root:
    f=C.cached_get(root,'invented',lambda *a:(body,final))
    with self.assertRaises(SiteError):_get(f,URL,100)
    self.assertEqual(list(pathlib.Path(root).rglob('*.bin')),[])
    self.assertEqual(_get(C.cached_get(root,'invented',lambda *a:(BODY,URL)),URL,100),BODY)
 def test_replay_expires_at_28_days_without_sliding_extension(self):
  with tempfile.TemporaryDirectory() as root:
   now=[10000000];calls=[]
   def get(url,n):calls.append(url);return BODY,url
   f=C.cached_get(root,'invented',get,clock=lambda:now[0]);_get(f,URL,100)
   now[0]+=C.MAX_AGE-1;_get(f,URL,100);self.assertEqual(len(calls),1)
   now[0]+=1;_get(f,URL,100);self.assertEqual(len(calls),2)
 def test_refresh_replaces_session_objects_instead_of_accumulating(self):
  with tempfile.TemporaryDirectory() as root:
   count=[0]
   def get(url,n):count[0]+=1;return ('<html>Token '+str(count[0])+'</html>').encode(),url
   for _ in range(50):
    f=C.cached_get(root,'invented',get,refresh_all=True,discovery_urls=(URL,));_get(f,URL,100);f.pin_edition('2030-01-03')
   paths=list(pathlib.Path(root).rglob('*'));self.assertEqual(len([p for p in paths if p.is_file()]),3)
 def test_exact_response_bound_and_next_byte(self):
  with tempfile.TemporaryDirectory() as root:
   f=C.cached_get(root,'invented',lambda url,n:(BODY,url));self.assertEqual(_get(f,URL,len(BODY)),BODY)
   with self.assertRaises(ValueError):C.cached_get(root,'invented',lambda url,n:(BODY,url),refresh_all=True)(URL,len(BODY)-1)
 def test_safe_logical_name_or_digest_fallback(self):
  for tail in ('..%2F..%2Fx.pdf','C:%5Csecret.pdf','bad%00.pdf','normal.pdf','a.htm','x.HTML'):
   with tempfile.TemporaryDirectory() as root:
    url='https://publisher.invalid/'+tail;body=b'%PDF-1.4 invented';f=C.cached_get(root,'invented',lambda *a:(body,url));_get(f,url,100)
    doc=json.loads(next(pathlib.Path(root).rglob('*-manifest.json')).read_text())['files'][0];self.assertRegex(doc['name'],C.NAME)
    if tail!='normal.pdf':self.assertTrue(doc['name'].startswith(hashlib.sha256(body).hexdigest()))
 def test_linked_path_refuses_before_creating_outside_directory(self):
  with tempfile.TemporaryDirectory() as root,tempfile.TemporaryDirectory() as outside:
   data=pathlib.Path(root)/'data';data.mkdir();link=data/'local'
   try:link.symlink_to(outside,target_is_directory=True)
   except OSError:
    try:
     import _winapi
     _winapi.CreateJunction(str(outside),str(link))
    except (ImportError,AttributeError,OSError):self.skipTest('link creation unavailable')
   with self.assertRaises(ValueError):C.cached_get(data,'invented',None)
   self.assertEqual(list(pathlib.Path(outside).iterdir()),[])
 def test_byte_and_file_quotas_refuse_current_edition_without_eviction(self):
  for field,value in [('MAX_BYTES',len(BODY)-1),('MAX_FILES',2)]:
   with tempfile.TemporaryDirectory() as root,patch.object(C,field,value):
    f=C.cached_get(root,'invented',lambda url,n:(BODY,url));f.pin_edition('2030-01-03')
    with self.assertRaises(SiteError):_get(f,URL,100)
    self.assertEqual(list(pathlib.Path(root).rglob('*.bin')),[])
 def test_old_edition_eviction_and_free_space_guard(self):
  with tempfile.TemporaryDirectory() as root:
   f=C.cached_get(root,'invented',lambda url,n:(BODY,url));f.pin_edition('2030-01-03');_get(f,URL,100)
   with patch.object(C,'MAX_FILES',5):
    f.pin_edition('2030-01-31');_get(f,URL+'x',100)
   self.assertEqual(len(list(pathlib.Path(root).rglob('*.json'))),2);self.assertGreater(f.cache_stats['evicted'],0)
   with patch.object(C.shutil,'disk_usage',return_value=type('Disk',(),{'free':0})()):
    with self.assertRaises(SiteError):_get(f,URL+'z',100)
 def test_legacy_unvalidated_entries_are_discarded(self):
  with tempfile.TemporaryDirectory() as root:
   folder=pathlib.Path(root)/'local/sources/invented/http';folder.mkdir(parents=True);key=hashlib.sha256(URL.encode()).hexdigest();digest=hashlib.sha256(BODY).hexdigest();(folder/(digest+'.bin')).write_bytes(BODY);(folder/(key+'.json')).write_text(json.dumps({'schema':1,'url':URL,'sha256':digest}));calls=[]
   def get(url,n):calls.append(url);return BODY,url
   _get(C.cached_get(root,'invented',get),URL,100);self.assertEqual(calls,[URL])
 def test_changed_current_document_keeps_the_previous_original(self):
  with tempfile.TemporaryDirectory() as root:
   bodies=[BODY,BODY+b' corrected'];index=[0]
   def get(url,n):return bodies[index[0]],url
   f=C.cached_get(root,'invented',get,refresh_all=True);f.pin_edition('2030-01-03');_get(f,URL,100);index[0]=1;_get(f,URL,100)
   folder=pathlib.Path(root)/'local/sources/invented/http'
   for body in bodies:self.assertTrue((folder/(hashlib.sha256(body).hexdigest()+'.bin')).exists())
   self.assertEqual(len([p for p in folder.iterdir() if p.is_file()]),6)
 def test_validated_discovery_is_deferred_until_edition_is_known(self):
  with tempfile.TemporaryDirectory() as root:
   f=C.cached_get(root,'invented',lambda *a:(BODY,URL),discovery_urls=(URL,));_get(f,URL,100);self.assertEqual(list(pathlib.Path(root).rglob('*.bin')),[]);f.pin_edition('2030-01-03');self.assertEqual(len(list(pathlib.Path(root).rglob('*.bin'))),1)
 def test_installed_edition_must_revalidate_after_one_cycle(self):
  with tempfile.TemporaryDirectory() as root:
   now=[10000000];f=C.cached_get(root,'invented',lambda *a:(BODY,URL),clock=lambda:now[0]);f.pin_edition('2030-01-03');self.assertTrue(f.needs_revalidation('2030-01-03'));_get(f,URL,100);self.assertFalse(f.needs_revalidation('2030-01-03'));now[0]+=C.MAX_AGE;self.assertTrue(f.needs_revalidation('2030-01-03'))
if __name__=='__main__':unittest.main()
