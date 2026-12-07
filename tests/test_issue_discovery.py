"""Invented issue lists and dated same-host public redirects."""
import datetime,pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from aip import site_fetch,sources
class IssueDiscovery(unittest.TestCase):
 def test_nested_span_and_icon_anchor_read_current_latvian_issue(self):
  p=sources.load()['lgs'];page='CURRENT ISSUE:<a href="eAIPfiles/2030_001_03-JAN-2030/data/2030-01-03/html/index.html"><span>Invented issue</span></a>Next Issues'
  self.assertEqual(site_fetch.discover(p,page,datetime.date(2030,1,4))[0],'2030-01-03')
 def test_relative_finnish_link_uses_page_directory_not_filename(self):
  p=sources.load()['fintraffic'];page='Currently Effective Issue<a href="001-2030_2030_01_03\\index.html">3 JAN 2030</a>Next Issues';self.assertEqual(site_fetch.discover(p,page,datetime.date(2030,1,4)),('2030-01-03','https://www.ais.fi/eaip/001-2030_2030_01_03/'))
 def test_estonian_root_redirect_must_select_same_dated_issue(self):
  p=sources.load()['eans'];page='<a href="index-en-GB.html"><span>English</span></a>';self.assertEqual(site_fetch.discover(p,page,datetime.date(2030,1,4),url='https://eaip.eans.ee/2030-01-03/html/'),('2030-01-03','https://eaip.eans.ee/2030-01-03/'))
  for url in ('https://eaip.eans.ee/','https://eaip.eans.ee/2030-02-31/html/','https://eaip.eans.ee/2030-02-03/html/'):
   with self.assertRaises(site_fetch.SiteError):site_fetch.discover(p,page,datetime.date(2030,1,4),url=url)
 def test_off_host_query_credentials_future_and_redirect_mismatch_refuse(self):
  p=sources.load()['eans']
  for href in ('https://evil.invalid/2030-01-03/html/index-en-GB.html','index-en-GB.html?session=1','https://u:p@eaip.eans.ee/2030-01-03/html/index-en-GB.html','/2030-02-03/html/index-en-GB.html'):
   with self.assertRaises(site_fetch.SiteError):site_fetch.discover(p,'<a href="'+href+'">English</a>',datetime.date(2030,1,4),url='https://eaip.eans.ee/2030-01-03/html/')
 def test_broken_duplicate_and_oversized_anchors_refuse(self):
  p=sources.load()['lgs']
  for page in ('CURRENT ISSUE:<a href="x"><a href="y">bad</a>','CURRENT ISSUE:<a href="x" href="y">bad</a>','CURRENT ISSUE:<a href="x">'+'x'*4001+'</a>','CURRENT ISSUE:<a href="x">unfinished'):
   with self.assertRaises(site_fetch.SiteError):site_fetch.discover(p,page)
 def test_profiles_keep_existing_reader_and_host_registration(self):
  p=sources.load()['eans'];self.assertEqual(p['reader'],'annex_package');self.assertEqual(p['host'],'eaip.eans.ee');self.assertTrue(sources.may_follow(p,p['host']))
 def test_existing_two_date_template_is_reused_by_edition(self):
  import tempfile
  from unittest.mock import patch
  import aero_fetch
  with tempfile.TemporaryDirectory() as root:
   folder=pathlib.Path(root)/'sia/zones/ee';folder.mkdir(parents=True);name='eans_ee_enr_20300103_20300104.geojson';(folder/name).write_text('{}',encoding='utf-8')
   # Isolate filename-template reuse from response lifetime: retained members are fresh.
   from aip import site_cache
   real=site_cache.cached_get
   def fresh(*args,**kwargs):
    get=real(*args,**kwargs);get.needs_revalidation=lambda edition:False;return get
   def acquire(profile,get,today,held):self.assertTrue(held('2030-01-03'));return None
   with patch.object(site_cache,'cached_get',fresh),patch.object(site_fetch,'acquire',acquire):files,errors=aero_fetch.eans(root,datetime.date(2030,1,5),lambda *args:self.fail('unexpected request'))
   self.assertEqual(errors,[]);self.assertEqual(files[0]['name'],name);self.assertTrue(files[0]['unchanged'])
if __name__=='__main__':unittest.main()
