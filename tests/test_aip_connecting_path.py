"""Invented printed plan syntax: no coordinates, distances or permissions."""
import sys,unittest,json
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import aip_connecting_path as P
class ConnectingPath(unittest.TestCase):
    def test_exact_shape_order_and_three_item_types(self):
        value=P.read('DCT to ZENAA-Z801-ZENAB-DCT-ZENAC-DCT');self.assertEqual(set(value),{'items','leadingDirect','trailingDirect'});self.assertEqual(value['items'],[{'kind':'point','id':'ZENAA'},{'kind':'airway','id':'Z801'},{'kind':'point','id':'ZENAB'},{'kind':'direct','id':'DCT'},{'kind':'point','id':'ZENAC'}]);self.assertTrue(value['leadingDirect']);self.assertTrue(value['trailingDirect'])
    def test_printed_spacing_and_direct_ends_are_not_missing_edges(self):
        self.assertEqual(P.read('ZENAA - Z801- ZENAB'),P.read('ZENAA-Z801-ZENAB'));self.assertEqual(P.read('DCT ZAA')['items'],[{'kind':'point','id':'ZAA'}]);self.assertTrue(P.read('ZENAA-DCT')['trailingDirect']);self.assertFalse(P.read('ZENAA')['trailingDirect'])
    def test_single_point_and_printed_repetitions_are_preserved(self):
        self.assertEqual(len(P.read('ZENAA')['items']),1);self.assertEqual([x['id'] for x in P.read('ZENAA-DCT-ZENAA')['items']],['ZENAA','DCT','ZENAA'])
    def test_no_implicit_direct_link_or_bearing_is_created(self):
        for value in ('ZENAA-ZENAB','ZENAA ZENAB','ZENAA-090-ZENAB','ZENAA-12NM-ZENAB','ZENAA-5000FT-ZENAB'):
            with self.assertRaises(ValueError):P.read(value)
    def test_unknown_glyph_case_or_non_text_refuses(self):
        for value in (None,[],True,'zenaa-Z801-ZENAB','ZENAA\u2013ZENAB','ZENAA\ufffdZENAB','ZENAA\nZENAB','ZENAA\t-Z801-ZENAB','ZENAA|Z801|ZENAB'):
            with self.assertRaises(ValueError):P.read(value)
    def test_fixed_alphabetic_point_and_numeric_airway_domains(self):
        for value in ('ZENAA-UL801-ZENAB','ZA-A1B-ZB','ZENAA-Z9999-ZENAB'):self.assertTrue(P.read(value)['items'])
        for value in ('A1','123','VFR','IFR','ZENAAAA','ZENAA-Z10000-ZENAB'):
            with self.assertRaises(ValueError):P.read(value)
    def test_actual_400_characters_and_one_more(self):
        value='ZENAA'+' '*395;self.assertEqual(len(value),400);self.assertEqual(P.read(value),P.read('ZENAA'))
        with self.assertRaisesRegex(ValueError,'bound'):P.read(value+' ')
    def test_actual_65_items_and_one_more(self):
        value='ZENAA'+('-Z8-ZENAB'*32);self.assertEqual(len(P.read(value)['items']),65)
        with self.assertRaisesRegex(ValueError,'bound'):P.read(value+'-Z8')
    def test_exact_output_budget_then_one_character_less(self):
        value=P.read('ZENAA-Z8-ZENAB');size=len(json.dumps(value,ensure_ascii=False,separators=(',',':')))
        with patch.object(P,'MAX_OUTPUT_CHARS',size):self.assertEqual(P.read('ZENAA-Z8-ZENAB'),value)
        with patch.object(P,'MAX_OUTPUT_CHARS',size-1):
            with self.assertRaisesRegex(ValueError,'bound'):P.read('ZENAA-Z8-ZENAB')
if __name__=='__main__':unittest.main()
