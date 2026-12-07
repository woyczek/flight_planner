"""Invented AIP chart rows, literal links, bounds and package replay."""
import pathlib,sys,tempfile,unittest,zipfile
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
import aip_chart_index as R
import chart_link_catalogue as C
from aip_fact_encoding import encoded
URL='https://publisher.invalid/aip/2030-01-03/html/eAIP/ZZ-AD-2.ZZAA-en-GB.html'
def page(label='Visual Approach Chart',href='../../graphics/eAIP/ZZ_AD_2_ZZAA_1.pdf'):
 return '<table><tr><td>'+label+'</td><td><a href="'+href+'"><span>PDF</span></a></td></tr></table>'
class ChartLinks(unittest.TestCase):
 def test_literal_direct_link_context_icao_and_nonstored_status(self):
  d=R.read(page(),URL);v=d['charts'][0];self.assertEqual(v['url'],'https://publisher.invalid/aip/2030-01-03/graphics/eAIP/ZZ_AD_2_ZZAA_1.pdf');self.assertEqual(v['icao'],'ZZAA');self.assertEqual(v['kinds'],['VAC']);self.assertFalse(v['stored']);self.assertTrue(v['requiresReview']);self.assertIn('current-status-unqualified',v['unread'])
 def test_all_requested_chart_families_are_classified_from_titles(self):
  for title,kind in (('Standard instrument departure SID','SID'),('Standard arrival STAR','STAR'),('Instrument Approach Chart ILS','IAC'),('Heliport Visual Approach Chart','VACH'),('Aerodrome Chart','ADC'),('Aircraft Parking Docking Stands','APDC'),('Ground Movement Chart','GMC'),('Unclassified literal title','OTHER')):self.assertIn(kind,R.read(page(title),URL)['charts'][0]['kinds'])
 def test_printed_rowspan_context_does_not_leak_into_next_table(self):
  p='<table><tr><td rowspan="2">Aircraft Parking</td><td><a href="a.pdf">A</a></td></tr><tr><td><a href="b.pdf">B</a></td></tr></table><table><tr><td><a href="c.pdf">Unknown</a></td></tr></table>';d=R.read(p,URL);self.assertEqual([x['kinds'] for x in d['charts']],[['APDC'],['APDC'],['OTHER']])
 def test_conflicting_explicit_airport_is_marked_not_silently_attached(self):
  v=R.read(page(href='ZZ_AD_4_ZZBB_3.pdf'),URL)['charts'][0];self.assertEqual(v['icao'],'ZZBB');self.assertEqual(v['sourceIcao'],'ZZAA');self.assertIn('airport-association-conflict',v['unread'])
 def test_off_host_credentials_queries_and_scripts_never_become_direct_links(self):
  for href in ('https://evil.invalid/x.pdf','https://u:p@publisher.invalid/a.pdf','a.pdf?session=secret','javascript:readFileAsPdf(\'a.pdf\')'):
   d=R.read(page(href=href),URL);self.assertFalse(d['charts']);self.assertTrue(d['rejected'])
 def test_exact_row_text_and_one_more(self):
  with patch.object(R,'MAX_TEXT',7):self.assertEqual(len(R.read('<a href="a.pdf">1234567</a>',URL)['charts']),1)
  with patch.object(R,'MAX_TEXT',6):
   with self.assertRaises(ValueError):R.read('<a href="a.pdf">1234567</a>',URL)
 def test_link_count_and_input_bounds(self):
  with patch.object(R,'MAX_LINKS',2):self.assertEqual(len(R.read('<a href="a.pdf">A</a>'*2,URL)['charts']),2)
  with patch.object(R,'MAX_LINKS',1):
   with self.assertRaises(ValueError):R.read('<a href="a.pdf">A</a>'*2,URL)
  text=page()
  with patch.object(R,'MAX_HTML',len(text)):R.read(text,URL)
  with patch.object(R,'MAX_HTML',len(text)-1):
   with self.assertRaises(ValueError):R.read(text,URL)
 def test_output_is_bounded_even_when_many_links_share_a_long_title(self):
  text=page();d=R.read(text,URL);size=len(encoded(d))
  with patch.object(R,'MAX_OUTPUT',size):self.assertEqual(R.read(text,URL),d)
  with patch.object(R,'MAX_OUTPUT',size-1):
   with self.assertRaises(ValueError):R.read(text,URL)
 def test_unfinished_and_nested_source_rows_refuse_without_partial_results(self):
  for text in ('<a href="a.pdf">A','<tr><td>missing end','<tr><td><tr><td>nested</td></tr></td></tr>','<a href="a.pdf" href="b.pdf">A</a>'):
   with self.assertRaises(ValueError):R.read(text,URL)
 def test_package_generates_links_without_reading_or_extracting_pdfs(self):
  with tempfile.TemporaryDirectory() as root:
   p=pathlib.Path(root)/'invented.zip'
   with zipfile.ZipFile(p,'w') as z:z.writestr('bundle/html/index.html','invented');z.writestr('bundle/html/eAIP/ZZ-AD-2.ZZAA-en-GB.html',page());z.writestr('bundle/graphics/eAIP/ZZ_AD_2_ZZAA_1.pdf',b'not-read-as-PDF')
   d=C.build(p,'https://publisher.invalid/aip/2030-01-03/','zz','2030-01-03');self.assertEqual(len(d['items']),1);self.assertEqual(d['pages'],1);self.assertFalse(d['editionVerified']);self.assertEqual(list(pathlib.Path(root).iterdir()),[p])
 def test_title_and_pdf_on_two_rows_share_only_the_printed_identifier_span(self):
  p='<table><tr><td rowspan="2">ZZAA AD 2.24.01-1</td><td>Aerodrome Chart ICAO</td></tr><tr><td><a href="a.pdf">PDF</a></td></tr><tr><td><a href="b.pdf">Unknown</a></td></tr></table>';d=R.read(p,URL);self.assertEqual(d['charts'][0]['kinds'],['ADC']);self.assertEqual(d['charts'][1]['kinds'],['OTHER'])
 def test_actual_20000_links_and_one_more(self):
  text='<a href="part.html">X</a>'*20000;self.assertEqual(R.read(text,URL)['stats']['links'],20000)
  with self.assertRaises(ValueError):R.read(text+'<a href="part.html">X</a>',URL)
 def test_actual_input_bound_and_one_more(self):
  text=page();text+=' '*(R.MAX_HTML-len(text));self.assertEqual(len(text),R.MAX_HTML);self.assertEqual(len(R.read(text,URL)['charts']),1)
  with self.assertRaises(ValueError):R.read(text+' ',URL)
 def test_actual_label_bound_and_one_more(self):
  text='<a href="a.pdf">'+'x'*R.MAX_TEXT+'</a>';self.assertEqual(len(R.read(text,URL)['charts'][0]['label']),R.MAX_TEXT)
  with self.assertRaises(ValueError):R.read(text.replace('</a>','x</a>'),URL)
 def test_explicit_chart_section_excludes_unrelated_nested_tables(self):
  nested='<table><tr><td><table><tr><td>Other section</td></tr></table></td></tr></table>';text=nested+'<div id="ZZAA-AD-2.24">'+page('Instrument Approach Chart')+'</div>'+page('Other outside')
  d=R.read(text,URL);self.assertEqual(len(d['charts']),1);self.assertEqual(d['charts'][0]['kinds'],['IAC']);self.assertEqual(d['charts'][0]['source']['section'],'ZZAA-AD-2.24')
  with self.assertRaises(ValueError):R.read(text+'<div id="ZZAA-AD-2.24"></div>',URL)
if __name__=='__main__':unittest.main()
