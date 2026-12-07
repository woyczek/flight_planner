"""Published-only chart references never become retained/decoded originals."""
import json,pathlib,sys,tempfile,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from source_atlas import Atlas
import aip_chart_index as R
class AtlasChartLinks(unittest.TestCase):
 def test_manifest_is_searchable_but_not_counted_as_a_retained_original(self):
  with tempfile.TemporaryDirectory() as root:
   page='<table><tr><td>Visual Approach Chart</td><td><a href="ZZ_AD_2_ZZAA_1.pdf">PDF</a></td></tr></table>';url='https://publisher.invalid/html/ZZ-AD-2.ZZAA-en-GB.html';d=R.read(page,url);manifest={'schema':1,'kind':'publisher-chart-index','base':url,'country':'si','cycle':'2030-01-03','items':d['charts']};pathlib.Path(root,'chart-index-manifest.json').write_text(json.dumps(manifest),encoding='utf-8');a=Atlas({'invented':root}).build();p=a.public();self.assertEqual(p['originals'],[]);self.assertEqual(len(p['charts']),1);row=p['charts'][0];self.assertEqual(row['url'],'https://publisher.invalid/html/ZZ_AD_2_ZZAA_1.pdf');self.assertEqual(row['format'],'link');self.assertFalse(row['stored']);self.assertNotIn('sha256',row);self.assertNotIn('id',row);self.assertEqual(p['countries'][0]['documents'],0);self.assertEqual(p['countries'][0]['chartLinks'],1)
 def test_cross_publisher_link_in_deposited_manifest_is_refused(self):
  with tempfile.TemporaryDirectory() as root:
   a=Atlas({'invented':root});d=R.read('<a href="a.pdf">VFR</a>','https://publisher.invalid/a.html');d['charts'][0]['url']='https://evil.invalid/a.pdf'
   with self.assertRaises(ValueError):a.chart_manifest({'schema':1,'kind':'publisher-chart-index','base':'https://publisher.invalid/','country':'si','items':d['charts']})
 def test_validated_raw_cache_objects_are_visible_with_logical_mime_and_hash(self):
  from aip.site_cache import cached_get
  from aip.site_fetch import _get
  with tempfile.TemporaryDirectory() as root:
   for name,body in (('EE-ENR-4.4-en-GB.html',b'<html>Invented ENR source</html>'),('EE_ENR_3_3_en.pdf',b'%PDF-1.4 invented bytes')):
    url='https://publisher.invalid/'+name;get=cached_get(root,'eans',lambda *args,body=body,url=url:(body,url));_get(get,url,100)
   a=Atlas({'invented':root}).build();rows=a.public()['originals'];self.assertEqual(len(rows),2);self.assertEqual({row['format'] for row in rows},{'html','pdf'})
   for row in rows:
    body,mime=a.file(row['id']);self.assertEqual(mime,'application/pdf' if row['format']=='pdf' else 'text/html; charset=utf-8');self.assertTrue(row['sha256'])
if __name__=='__main__':unittest.main()
