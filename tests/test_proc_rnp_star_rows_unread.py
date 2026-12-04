"""Invented STAR cells: typed values, explicit unknowns and input/output bounds."""
import json
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_rnp_star_rows as R
import proc_records as P
from proc_layouts import Layout


def rows():return (ROOT/'tests/fixtures/procedure_authors/it/nonserial_star.rows.txt').read_text(encoding='utf-8').splitlines()
def changed(old,new):return [r.replace(old,new) for r in rows()]
def target(result):return result['tables'][0]['legs'][2]

class UnreadCells(unittest.TestCase):
    def test_signed_altitude_is_read_and_unsigned_altitude_is_unknown_with_warning(self):
        good=R.read(rows());self.assertEqual(target(good)['alt'],{'type':'min','ft':6400});self.assertEqual(good['warnings'],[])
        bad=R.read(changed('+6400 -190','5000 -190'));self.assertIsNone(target(bad)['alt']);self.assertEqual(target(bad)['lat'],target(good)['lat']);self.assertEqual(target(bad)['lon'],target(good)['lon'])
        self.assertEqual(bad['warnings'],['ZENAA 2B: ZENAC unread altitude cell: 5000'])
    def test_unsigned_flight_level_is_also_unknown_with_its_printed_cell(self):
        result=R.read(changed('+6400 -190','FL 50 -190'));self.assertIsNone(target(result)['alt']);self.assertEqual(result['warnings'],['ZENAA 2B: ZENAC unread altitude cell: FL 50'])
    def test_explicit_signed_altitude_operators_remain_typed(self):
        for cell,kind in [('+6400','min'),('-6400','max'),('@6400','at')]:
            value=R.read(changed('+6400 -190',cell+' -190'));self.assertEqual(target(value)['alt'],{'type':kind,'ft':6400});self.assertEqual(value['warnings'],[])
    def test_maximum_speed_is_read_and_uninterpreted_speed_has_its_warning(self):
        good=R.read(rows());self.assertEqual(target(good)['kt'],190)
        for cell in ('190','+190','@190'):
            with self.subTest(cell=cell):
                value=R.read(changed('+6400 -190','+6400 '+cell));self.assertIsNone(target(value)['kt']);self.assertEqual(target(value)['alt'],{'type':'min','ft':6400});self.assertEqual(value['warnings'],['ZENAA 2B: ZENAC unread speed cell: '+cell]);self.assertEqual(target(value)['lat'],target(good)['lat'])
    def test_dash_is_absence_not_an_unread_printed_value(self):
        value=R.read(changed('+6400 -190','- -'));self.assertIsNone(target(value)['alt']);self.assertIsNone(target(value)['kt']);self.assertEqual(value['warnings'],[])
    def test_both_unread_cells_are_preserved_without_changing_return_shape(self):
        value=R.read(changed('+6400 -190','5000 190'));self.assertEqual(set(value),{'kind','tables','warnings'});self.assertEqual(set(value['tables'][0]),{'title','kind','name','runways','transition','legs','partial'});self.assertEqual(value['tables'][0]['partial']['unread'],['cells']);self.assertEqual(len(value['warnings']),2);self.assertIsNone(target(value)['alt']);self.assertIsNone(target(value)['kt']);self.assertFalse(any('status' in t or 'doubt' in t for t in value['tables']))
    def test_leg_shape_has_only_contract_fields(self):
        expected={'id','leg','lat','lon','alt','kt','crs','over','remark','true','nm','turn'}
        for value in (R.read(rows()),R.read(changed('+6400 -190','5000 190'))):
            for table in value['tables']:
                for leg in table['legs']:self.assertEqual(set(leg),expected)
    def test_warnings_survive_the_common_record_boundary_without_runtime_wiring(self):
        value=R.read(changed('+6400 -190','5000 190'))
        with patch.dict(P.BY_NAME,{'author-rnp-test':Layout('author-rnp-test',R.detect,R.read,positions='required')}):
            records,warnings=P.records_uk_app('ZZZZ',value,'invented.pdf','2030-01-01',layout='author-rnp-test')
        self.assertEqual(len(records),2);self.assertTrue(value['warnings']);self.assertTrue(set(value['warnings'])<=set(warnings));self.assertIsNone(records[0]['points'][2]['alt']);self.assertNotIn('kt',records[0]['points'][2])
    def test_exact_input_limits_are_accepted_and_one_over_is_refused(self):
        value=rows()+['AIP invented boundary footer'];value+=['']*(R.MAX_ROWS-len(value));value[-1]='x'*(R.MAX_CHARS-sum(map(len,value)))
        self.assertEqual(len(value),R.MAX_ROWS);self.assertEqual(sum(map(len,value)),R.MAX_CHARS);started=time.monotonic();result=R.read(value);self.assertEqual(len(result['tables']),2);self.assertLess(time.monotonic()-started,5)
        for overflow in (value+[''],value[:-1]+[value[-1]+'x']):
            with self.assertRaises(ValueError):R.read(overflow)
    def test_unread_warnings_still_obey_the_output_budget(self):
        value=changed('+6400 -190','5000 190');result=R.read(value);self.assertLessEqual(len(json.dumps(result,ensure_ascii=False,separators=(',',':'))),R.MAX_OUTPUT_CHARS)
        with patch.object(R,'MAX_OUTPUT_CHARS',100):
            with self.assertRaises(ValueError):R.read(value)

if __name__=='__main__':unittest.main()
