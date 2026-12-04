"""Invented note inventories; limits include repeated retained text."""
import sys,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import aip_html_note_inventory as R
class Limits(unittest.TestCase):
    def test_returned_text_boundary_and_one_over(self):
        def run(n):
            table={'attrs':{'id':'Z1'},'footerNotes':['x'*n],'rows':[]}
            with patch.object(R,'directions',return_value={}),patch.object(R,'_Tables',return_value=SimpleNamespace(tables=[table])),patch.object(R,'_text',side_effect=lambda s:s):return R.read('',lambda s:s)
        self.assertEqual(len(run(999998)['routes'][0]['footerDefinitions'][0]),999998)
        with self.assertRaises(ValueError):run(999999)
    def test_note_count_independent_of_text_and_limit(self):
        b=R._Budget()
        for _ in range(20000):b.note({'texts':[],'sourceCell':''})
        with self.assertRaises(ValueError):b.note({'texts':[],'sourceCell':''})
    def test_every_string_copy_is_charged(self):
        b=R._Budget();b.retain({'texts':['a']*100,'text':'b'*100,'sourceCell':'c'*100,'sourceCells':['d'*100],'footerDefinitions':['e'*100]});self.assertEqual(b.characters,500)
        with patch.object(R,'MAX_TEXT',500):
            with self.assertRaises(ValueError):b.retain('!')
if __name__=='__main__':unittest.main()
