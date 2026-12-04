"""In-memory encoding is independent of JSON input guards."""
import json,sys,unittest,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import aip_fact_budget as B
from aip_fact_encoding import encoded
class FactEncoding(unittest.TestCase):
    def test_returned_facts_and_encoding_stay_identical(self):
        value={'x':[None,True,1,1.25,'é']};self.assertEqual(encoded(value),json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False));self.assertIs(B.encoded,encoded)
    def test_deep_encoding_refuses_by_value_error(self):
        value=[]
        for _ in range(20000):value=[value]
        with self.assertRaisesRegex(ValueError,'invalid fact JSON'):encoded(value)
    def test_no_local_json_reader_recursion_guard(self):
        root=Path(__file__).resolve().parents[1]
        for name in ('aip_fact_budget.py','aip_fact_encoding.py'):
            text=(root/'tools'/name).read_text(encoding='utf-8');guards=[line for line in text.splitlines() if re.match(r'\s*except\b[^#\n]*RecursionError',line)]
            self.assertFalse(guards and re.search(r'json\.loads?\(',text),name)
        self.assertNotIn('except',Path(B.__file__).read_text(encoding='utf-8'))
if __name__=='__main__':unittest.main()
