"""Large invented LFN pages: one context copy per page and retained budgets."""
import sys,time,unittest,copy
from pathlib import Path
from unittest.mock import patch
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'tools'),str(Path(__file__).resolve().parent)]
from aip.readers import restricted_grid as R
from restricted_grid_fixtures import document
class RestrictedContext(unittest.TestCase):
    def test_large_accepted_page_builds_context_once_without_input_alias(self):
        d=document(legs_per_route=1000,alternating=True);d['native'][1]['context']=[{'text':'MODEL','box':[1,1,2,2]} for _ in range(10)];before=copy.deepcopy(d);start=time.monotonic()
        with patch.object(R,'_page_context',wraps=R._page_context) as build:
            out=R.read(d['texts'],d['profile'],native=d['native']);self.assertEqual(build.call_count,1)
        self.assertEqual(len(out['segments']),1000);self.assertEqual(d,before);self.assertLess(time.monotonic()-start,2)
        d['native'][1]['context'][0]['text']='changed';self.assertEqual(out['segments'][0]['publishedUsage']['pageContext'][0]['text'],'MODEL')
    def test_thousand_legs_ten_thousand_words_stay_bounded(self):
        d=document(legs_per_route=1000,alternating=True);d['native'][1]['context']=[{'text':'MODEL','box':[1,1,2,2]} for _ in range(10000)];start=time.monotonic()
        with patch.object(R,'_page_context',wraps=R._page_context) as build:
            with self.assertRaisesRegex(ValueError,'output bound'):R.read(d['texts'],d['profile'],native=d['native'])
            self.assertEqual(build.call_count,1)
        self.assertLess(time.monotonic()-start,2)
if __name__=='__main__':unittest.main()
