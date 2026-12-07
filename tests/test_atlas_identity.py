"""Invented source bytes: immutable identities, members, links and local memo."""
import hashlib,json,pathlib,sys,tempfile,unittest,zipfile
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from source_atlas import Atlas
import aip_chart_index as R
class Identity(unittest.TestCase):
 def test_all_originals_use_content_hash_and_copies_share_one_document(self):
  with tempfile.TemporaryDirectory() as root:
   p=pathlib.Path(root);(p/'one').mkdir();(p/'two').mkdir();a=b'%PDF-1.4 invented first';b=b'%PDF-1.4 invented second';(p/'one/ZZ_AD_2_ZZAA.pdf').write_bytes(a);(p/'two/ZZ_AD_2_ZZAA.pdf').write_bytes(a);(p/'ZZ_AD_2_ZZAA.pdf').write_bytes(b);(p/'ZZ-ENR-3.2.xml').write_bytes(b'<invented/>')
   atlas=Atlas({'invented':root}).build();rows=atlas.public()['originals'];self.assertEqual(len(rows),3);first=atlas.originals[hashlib.sha256(a).hexdigest()];self.assertEqual(len(first['locations']),2)
   for row in rows:self.assertEqual(row['id'],row['sha256']);self.assertRegex(row['url'],r'^/original/[a-f0-9]{64}$')
   self.assertEqual(atlas.resolve('ZZ_AD_2_ZZAA.pdf'),[])
 def test_same_path_changed_bytes_changes_identity_and_unknown_hash_never_falls_back(self):
  with tempfile.TemporaryDirectory() as root:
   p=pathlib.Path(root)/'ZZ_AD_2_ZZAA.pdf';p.write_bytes(b'%PDF-first');a=Atlas({'invented':root});old=a.original(p,'invented');p.write_bytes(b'%PDF-other');new=a.original(p,'invented');self.assertNotEqual(old,new);self.assertEqual(a.resolve(p.name,digest='0'*64),[])
 def test_derived_json_has_own_byte_identity_and_lists_source_digests(self):
  with tempfile.TemporaryDirectory() as root:
   p=pathlib.Path(root);body=b'%PDF-invented';digest=hashlib.sha256(body).hexdigest();(p/'ZZ_AD_2_ZZAA.pdf').write_bytes(body);data={'icao':'ZZAA','sha256':digest,'features':[{'properties':{'sog':'airway','page':3}}]};f=p/'made-up.json';f.write_text(json.dumps(data));a=Atlas({'invented':root}).build();key=hashlib.sha256(f.read_bytes()).hexdigest();self.assertIn(key,a.data);v=a.enriched(key);self.assertEqual(v['sources'],[{'sha256':digest}]);self.assertEqual(v['features'][0]['properties']['source']['sha256'],digest);self.assertEqual(v['features'][0]['properties']['page'],3)
 def test_hash_stat_memo_survives_restart_but_not_changed_bytes(self):
  with tempfile.TemporaryDirectory() as root:
   p=pathlib.Path(root);f=p/'ZZ_AD_2_ZZAA.pdf';f.write_bytes(b'%PDF-a');cache=p/'memo.json';a=Atlas({'invented':root},hash_cache=cache);first=a.digest(f);cache.write_text(json.dumps(a.content_hashes));b=Atlas({'invented':root},hash_cache=cache);self.assertEqual(b.digest(f),first);f.write_bytes(b'%PDF-b');self.assertNotEqual(b.digest(f),first)
 def test_archive_members_have_their_own_byte_hash_and_direct_access_without_extraction(self):
  with tempfile.TemporaryDirectory() as root:
   p=pathlib.Path(root);archive=p/'retained.zip';body=b'%PDF-invented member'
   with zipfile.ZipFile(archive,'w') as z:z.writestr('html/ZZ_AD_2_ZZAA.pdf',body);z.writestr('html/source.xml',b'<invented/>')
   a=Atlas({'invented':root}).build();digest=hashlib.sha256(body).hexdigest();self.assertIn(digest,a.originals);self.assertEqual(a.file(digest),(body,'application/pdf'));self.assertEqual(list(p.iterdir()),[archive]);row=next(r for r in a.public()['originals'] if r['sha256']==digest);self.assertEqual(row['locations'][0]['archive'],{'sha256':hashlib.sha256(archive.read_bytes()).hexdigest()})
 def test_bad_manifest_is_skipped_whole_and_other_documents_survive(self):
  with tempfile.TemporaryDirectory() as root:
   p=pathlib.Path(root);(p/'ZZ_AD_2_ZZAA.pdf').write_bytes(b'%PDF-invented');row=R.read('<a href="x.pdf">VFR</a>','https://publisher.invalid/a.html')['charts'][0];d={'schema':1,'kind':'publisher-chart-index','country':'si','base':'https://publisher.invalid/','items':[row,{'url':'broken'}]};(p/'bad-manifest.json').write_text(json.dumps(d));a=Atlas({'invented':root}).build();self.assertEqual(len(a.originals),1);self.assertEqual(a.chart_refs,{});self.assertIn('chart-manifest-unread: bad-manifest.json',a.notes)
 def test_future_issue_does_not_expire_present_bytes_and_old_issue_stays_separate(self):
  with tempfile.TemporaryDirectory() as root:
   p=pathlib.Path(root);rows=[]
   for cycle,payload in [('2000-01-27',b'%PDF-old'),('2001-01-25',b'%PDF-new'),('2099-01-29',b'%PDF-future')]:
    f=p/cycle/'ZZ_AD_2_ZZAA.pdf';f.parent.mkdir();f.write_bytes(payload);rows.append({'file':str(f.relative_to(p)).replace('\\','/'),'name':f.name,'country':'fr','cycle':cycle,'sha256':hashlib.sha256(payload).hexdigest()})
   (p/'acquisition-manifest.json').write_text(json.dumps({'files':rows}));a=Atlas({'invented':root}).build();old=a.originals[hashlib.sha256(b'%PDF-old').hexdigest()];current=a.originals[hashlib.sha256(b'%PDF-new').hexdigest()];future=a.originals[hashlib.sha256(b'%PDF-future').hexdigest()];self.assertEqual(old['status'],'superseded');self.assertEqual(current['status'],'unqualified');self.assertEqual(future['status'],'future');self.assertEqual(old['data'],[]);self.assertEqual(current['data'],[])
 def test_removing_one_copy_does_not_hide_the_other(self):
  with tempfile.TemporaryDirectory() as root:
   p=pathlib.Path(root);(p/'one').mkdir();(p/'two').mkdir();body=b'%PDF-invented';a=p/'one/ZZ_AD_2_ZZAA.pdf';b=p/'two/ZZ_AD_2_ZZAA.pdf';a.write_bytes(body);b.write_bytes(body);atlas=Atlas({'invented':root}).build();a.unlink();self.assertEqual(atlas.file(hashlib.sha256(body).hexdigest()),(body,'application/pdf'))
 def test_new_json_bytes_cannot_inherit_the_previous_data_links(self):
  with tempfile.TemporaryDirectory() as root:
   p=pathlib.Path(root);body=b'%PDF-invented';digest=hashlib.sha256(body).hexdigest();(p/'ZZ_AD_2_ZZAA.pdf').write_bytes(body);f=p/'data.json';f.write_text(json.dumps({'sha256':digest,'features':[]}));a=Atlas({'invented':root}).build();key=next(iter(a.data));f.write_text(json.dumps({'sha256':'f'*64,'features':[]}))
   with self.assertRaises(ValueError):a.enriched(key)
if __name__=='__main__':unittest.main()
