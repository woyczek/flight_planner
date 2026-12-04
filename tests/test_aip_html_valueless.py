"""Invented HTML attributes present without a value remain unknown."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import aip_html_navaid_join as H
import aip_html_series as S
class ValuelessAttributes(unittest.TestCase):
    def test_navaid_row_id_without_value_gives_no_coordinate(self):
        self.assertEqual(H.read('<table><tr id><td>ZEN</td></tr></table>'),{'navaids':{},'unread':[]})
    def test_route_table_id_without_value_does_not_match(self):
        page='<table class="ENR-table" id><tr class="Table-row-type-2"><td>ZEN</td></tr></table>';self.assertFalse(H.has_blank(page));self.assertEqual(S.read(page,lambda s:s),{})
    def test_route_row_class_without_value_does_not_become_a_leg(self):
        page='<table class="ENR-table" id="Z800"><tr class><td>ZEN</td></tr></table>';self.assertFalse(H.has_blank(page));self.assertEqual(S.read(page,lambda s:s),{})
    def test_attribute_without_value_and_absent_attribute_agree(self):
        for present,absent in (('<tr id>','<tr>'),('<table id>','<table>')):
            self.assertEqual(H.read(present+'</tr></table>'),H.read(absent+'</tr></table>'))
if __name__=='__main__':unittest.main()
