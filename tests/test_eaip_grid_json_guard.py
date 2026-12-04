"""The replay uses the common encoder and common untrusted JSON reader."""
import sys,tempfile,unittest,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import eaip_grid_replay as R
class ReplayJsonGuard(unittest.TestCase):
    def test_deep_report_refuses_before_writing(self):
        nested=[]
        for _ in range(20000):nested=[nested]
        report={'schema':1,'tool':R.TOOL,'sourceSha256':'a'*64,'data':nested}
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(ValueError,'invalid report JSON'):R.write_report(temp,'report.json',report)
            self.assertFalse((Path(temp)/'report.json').exists())
    def test_no_independent_json_reader_recursion_guard(self):
        text=Path(R.__file__).read_text(encoding='utf-8');self.assertFalse(any(re.match(r'\s*except\b[^#\n]*RecursionError',line) for line in text.splitlines()))
if __name__=='__main__':unittest.main()
