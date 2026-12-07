"""Invented hostile markup is rejected before HTMLParser; local outputs only."""
import pathlib,sys,unittest,tempfile
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
import aip_chart_index as R
import chart_link_catalogue as C
URL='https://publisher.invalid/a.html'
class Review(unittest.TestCase):
 def test_tag_span_exact_and_one_byte_more(self):
  text='<!--'+'x'*(R.MAX_TAG_SPAN-7)+'-->';self.assertEqual(len(text),R.MAX_TAG_SPAN);R.preflight(text)
  with self.assertRaises(ValueError):R.preflight(text.replace('-->','x-->'))
 def test_markup_and_entity_counts_at_the_real_threshold(self):
  R.preflight('<x>'*R.MAX_MARKUP)
  with self.assertRaises(ValueError):R.preflight('<x>'*(R.MAX_MARKUP+1))
  R.preflight('&amp;'*R.MAX_ENTITIES)
  with self.assertRaises(ValueError):R.preflight('&amp;'*(R.MAX_ENTITIES+1))
 def test_expensive_unterminated_forms_never_reach_parser(self):
  for unit in ('<a','<a href="','<'):
   text=(unit*(15*1024*1024//len(unit)))
   with patch.object(R,'Links',side_effect=AssertionError('parser entered')):
    with self.assertRaises(ValueError):R.read(text,URL)
 def test_manifest_destination_is_checked_before_package_read(self):
  with tempfile.TemporaryDirectory() as root,patch.object(C.sys if hasattr(C,'sys') else sys,'argv',['catalogue','missing.zip','--base','https://publisher.invalid/','--country','zz','--cycle','2030-01-03','--out',str(pathlib.Path(root)/'outside.json')]),patch.object(C,'build',side_effect=AssertionError('package read')):
   with self.assertRaises(ValueError):C.main()
   self.assertEqual(list(pathlib.Path(root).iterdir()),[])
 def test_alternate_ad_section_id_and_parking_type_are_distinct(self):
  text='<div id="AD-2.24.ZZAA"><a href="ZZ_AD_2_ZZAA_APDC_01.pdf">Aircraft parking north west</a></div>';d=R.read(text,'https://publisher.invalid/ZZ-AD-2.ZZAA-en-GB.html');self.assertEqual(d['charts'][0]['kinds'],['APDC']);self.assertEqual(d['charts'][0]['source']['section'],'AD-2.24.ZZAA');self.assertNotIn('sha256',d['charts'][0]['source'])
 def test_printed_chart_table_marker_excludes_outer_nested_rows(self):
  text='<table><tr><td><table><tr><td>Other section</td></tr></table><a id="AD 2 ZZAA 1_CHARTS_TABLE"></a><table><tr><td>Aircraft parking</td><td><a href="part.pdf">PDF</a></td></tr></table></td></tr></table>'
  d=R.read(text,'https://publisher.invalid/EH-AD%202%20ZZAA%201-en-GB.html');self.assertEqual(len(d['charts']),1);self.assertEqual(d['charts'][0]['kinds'],['APDC'])
  with self.assertRaises(ValueError):R.read(text.replace('<a id="AD 2','<a id="AD 2',1)+'<a id="AD 2 ZZAA 1_CHARTS_TABLE"></a>', 'https://publisher.invalid/EH-AD%202%20ZZAA%201-en-GB.html')
 def test_full_designators_in_figure_layout_do_not_mix_other_chart_kinds(self):
  links=''.join('<a href="'+name+'.pdf">'+name+'</a>' for name in ['AD_2_ZZAA_APDC_01','AD_2_ZZAA_IAC_01']*500)
  text='<div id="AD-2.24.eAIP.ZZAA"><table><tr><td>'+links+'</td></tr></table></div>';d=R.read(text,'https://publisher.invalid/ZZ-AD-2.ZZAA-en-GB.html');self.assertEqual(len(d['charts']),1000);self.assertEqual(d['charts'][0]['kinds'],['APDC']);self.assertEqual(d['charts'][1]['kinds'],['IAC'])
 def test_byte_identity_and_pdf_page_fragments_use_common_bounds(self):
  import hashlib
  body=b'\xef\xbb\xbf<a href="a.pdf#page=2000">VFR</a>';v=R.read_bytes(body,URL)['charts'][0];self.assertEqual(v['source']['sha256'],hashlib.sha256(body).hexdigest());self.assertNotIn('page',v['source']);self.assertTrue(R.read('<a href="a.pdf#page=2001">VFR</a>',URL)['rejected'])
if __name__=='__main__':unittest.main()
