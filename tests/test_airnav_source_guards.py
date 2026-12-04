"""Invented malformed ENR rows and retained three-page development capture."""
import io,json,sys,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import airnav_eaip as A

def row():return '<tr id="SP-ZENAA"><td id="SP-ZENAA-LAT">550000N</td><td id="SP-ZENAA-LONG">0100000E</td></tr>'
class AirnavSourceGuards(unittest.TestCase):
    def test_valid_point_and_exact_64000_row_then_one_more(self):
        text=row();body=text[text.index('>')+1:-5];body+=' '*(64000-len(body));text=text[:text.index('>')+1]+body+'</tr>';self.assertEqual(A.parse_enr44(text)[0]['id'],'ZENAA')
        with self.assertRaisesRegex(ValueError,'oversized'):A.parse_enr44(text[:-5]+'x</tr>')
    def test_unclosed_rows_at_large_page_refuse_quickly(self):
        text='<tr id="SP-ZENAA">'*15000;start=time.monotonic()
        for suffix in ('','</tr>'):
            with self.assertRaisesRegex(ValueError,'oversized|unfinished'):A.parse_enr44(text+suffix)
        self.assertLess(time.monotonic()-start,1)
    def test_nested_unclosed_point_rows_cannot_steal_a_closing_row(self):
        with self.assertRaisesRegex(ValueError,'unfinished'):A.parse_enr44('<tr id="SP-ZENAB">'+row())
    def test_opening_tag_is_bounded(self):
        with self.assertRaisesRegex(ValueError,'opening bound'):A.parse_enr44('<tr id="SP-ZENAA" '+'x'*2049+'>'+row())
    def test_exact_page_bound_and_one_more(self):
        text='<!--'+'x'*(4000000-7)+'-->';self.assertEqual(len(text),4000000);self.assertEqual(A.parse_enr44(text),[])
        with self.assertRaisesRegex(ValueError,'page bound'):A.parse_enr44(text+'x')
    def test_main_keeps_three_originals_reuses_cache_and_passes_navaid_and_datum(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);calls=[]
            def fetch(request,**kw):
                calls.append(request.full_url);response=io.BytesIO(('invented '+request.full_url).encode());response.geturl=lambda:request.full_url;return response
            network=SimpleNamespace(open=fetch)
            with patch.object(A,'DEV_CACHE',str(root/'cache')),patch.object(A,'current_issue',return_value=('https://www.airnav.ie/AIRAC/2030-01-03-AIRAC/html/index.html','2030-01-03')),patch.object(A,'convert',return_value=({},0,0)) as convert,patch('outbound.opener',return_value=network),patch('builtins.print'):
                argv=[str(root/'out'),'--datum','WGS84','--datum-reference','GEN 2.1.3 invented edition 2030-01-03'];A.main(argv);self.assertEqual(len(calls),4);self.assertIn('EI-ENR-4.1-en-IE.html',convert.call_args.kwargs['navaid_page']);self.assertEqual(convert.call_args.kwargs['datum'],'WGS84');self.assertEqual(len(list((root/'cache/originals').glob('*.html'))),4)
                manifests=[json.loads(p.read_text(encoding='utf-8')) for p in (root/'cache').glob('*.manifest.json')];self.assertEqual(len(manifests),4);self.assertTrue(any(m['files'][0]['name']==A.PAGES[2] for m in manifests));self.assertTrue(all((root/'cache'/m['files'][0]['file']).is_file() for m in manifests))
                with patch.object(network,'open',side_effect=AssertionError('cached source must not fetch')):A.main(argv)
                A.main(argv+['--refresh']);self.assertEqual(len(calls),8);self.assertEqual(A.PAGES[2],'EI-ENR-4.1-en-IE.html')
if __name__=='__main__':unittest.main()
