"""Invented independent segments, deliberate final gap and explicit DMS positions."""
import copy
import json
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_ils_segments_annex as R
import proc_appendix_positions as H
import proc_geometry as G
import proc_records as P
from proc_layouts import Layout

def rows():return (ROOT/'tests/fixtures/procedure_authors/ils_segments_annex/approach.rows.txt').read_text(encoding='utf-8').splitlines()
def changed(old,new):return [r.replace(old,new) for r in rows()]
def size(v):return len(H.dump(v))

class IlsAppendix(unittest.TestCase):
    def test_exact_shape_purity_and_all_positions(self):
        page=rows();before=copy.deepcopy(page);v=R.read(page);self.assertEqual(page,before);self.assertEqual(set(v),{'kind','tables','warnings'});self.assertEqual(v['kind'],'APP');t=v['tables'][0];self.assertEqual(set(t),{'title','kind','name','runways','transition','legs','chart_data','partial'});self.assertEqual(len(t['legs']),4);self.assertTrue(all(p['lat'] is not None for p in t['legs']));self.assertNotIn('status',t)
    def test_geometry_checks_each_segment_and_not_the_final_gap(self):
        t=R.read(rows())['tables'][0];check=G.check_legs(G.legs_of(t['legs']));self.assertEqual(check['compared'],2);self.assertEqual(check['gaps'],[]);self.assertTrue(t['legs'][2]['gap']);self.assertEqual(t['legs'][2]['phase'],'missed');self.assertIn('final-path',t['partial']['unread']);self.assertNotIn('RW36',[p['id'] for p in t['legs']]);t=R.read(changed('010 CF ZENAC - 002 2 - -','010 TF ZENAC - 002 2 1.0 -'))['tables'][0];self.assertEqual(G.check_legs(G.legs_of(t['legs']))['gaps'],[]);t['legs'][2].pop('gap');self.assertTrue(G.check_legs(G.legs_of(t['legs']))['gaps'])
    def test_missing_datum_keeps_every_position_unknown(self):
        v=R.read(changed('Coordinates (WGS84)','Coordinates'));self.assertTrue(all(p['lat'] is None for p in v['tables'][0]['legs']));self.assertTrue(any('datum' in w for w in v['warnings']))
    def test_conflicting_position_is_not_replaced_from_another_occurrence(self):
        v=R.read(rows()+['ZENAA 41°28’54.80”N – 020°03’58.86”E']);self.assertIsNone(v['tables'][0]['legs'][0]['lat']);self.assertIsNotNone(v['tables'][0]['legs'][1]['lat']);self.assertTrue(v['warnings'])
    def test_unread_altitude_and_speed_survive_as_unknown_and_warning(self):
        v=R.read(changed('+3200 180','3200 @180'));p=v['tables'][0]['legs'][1];self.assertIsNone(p['alt']);self.assertIsNone(p['kt']);self.assertTrue(any('unread alt cell: 3200' in w for w in v['warnings']));self.assertTrue(any('unread kt cell: @180' in w for w in v['warnings']))
    def test_malformed_segment_never_joins_the_other(self):
        for page in (changed('020 TF ZENAB','025 TF ZENAB'),changed('Direction (ft)','Direction (m)'),changed('RNAV 1','UNKNOWN')):
            v=R.read(page);self.assertEqual(v['tables'],[]);self.assertTrue(v['warnings'])
    def test_missing_or_duplicate_appendix_is_not_a_supported_page(self):
        for page in (rows()[:22],rows()+['WAYPOINT LIST']):self.assertFalse(R.detect(page));self.assertEqual(R.read(page)['tables'],[])
    def test_conflicting_datum_refuses_only_by_value_error(self):
        with self.assertRaises(ValueError):R.read(rows()+['Coordinates (ED50)'])
    def test_both_segment_captions_remain_required(self):
        self.assertFalse(R.detect([r for r in rows() if not r.startswith('T RANSITION')]))
    def test_exact_input_limits_and_one_over(self):
        page=rows()+['AIP invented footer'];page+=['']*(R.MAX_ROWS-len(page));page[-1]='x'*(R.MAX_CHARS-sum(map(len,page)));started=time.monotonic();self.assertTrue(R.read(page)['tables']);self.assertLess(time.monotonic()-started,5)
        for bad in (page+[''],page[:-1]+[page[-1]+'x']):
            with self.assertRaises(ValueError):R.read(bad)
    def test_exact_output_size_and_one_less(self):
        result=R.read(rows());limit=size(result)
        with patch.object(R,'MAX_OUTPUT_CHARS',limit):self.assertEqual(R.read(rows()),result)
        with patch.object(R,'MAX_OUTPUT_CHARS',limit-1):
            with self.assertRaises(ValueError):R.read(rows())
    def test_leg_bound(self):
        with patch.object(R,'MAX_LEGS',4):self.assertTrue(R.read(rows())['tables'])
        with patch.object(R,'MAX_LEGS',3):
            with self.assertRaises(ValueError):R.read(rows())
    def test_bad_input_types(self):
        for value in (None,{},[None]):
            self.assertFalse(R.detect(value))
            with self.assertRaises(ValueError):R.read(value)
    def test_common_record_keeps_gap_and_positions_without_registration(self):
        value=R.read(rows())
        with patch.dict(P.BY_NAME,{'author-ils-test':Layout('author-ils-test',R.detect,R.read,positions='required')}):
            records,warnings=P.records_uk_app('ZZZZ',value,'invented.pdf','2030-01-01',layout='author-ils-test')
        self.assertEqual(len(records),1);self.assertTrue(records[0]['points'][2]['gap']);self.assertTrue(all(p['lat'] is not None for p in records[0]['points']));self.assertTrue(set(value['warnings'])<=set(warnings))

class AppendixHelper(unittest.TestCase):
    def test_internal_shape_and_explicit_coordinates(self):
        v=H.read(rows());self.assertEqual(set(v),{'positions','warnings'});self.assertEqual(len(v['positions']),4);self.assertEqual(v['warnings'],[])
    def test_datum_is_never_guessed_or_transformed(self):
        for name in ('Coordinates','Coordinates (ED50)'):
            v=H.read(changed('Coordinates (WGS84)',name));self.assertEqual(v['positions'],{});self.assertTrue(v['warnings'])
    def test_table_over_document_and_no_footer_datum(self):
        v=H.read(['Datum ED50']+rows());self.assertEqual(len(v['positions']),4)
        v=H.read(changed('Coordinates (WGS84)','Coordinates')+['AIP invented footer','Coordinates (WGS84)']);self.assertEqual(v['positions'],{})
    def test_malformed_duplicate_invalidates_every_occurrence(self):
        v=H.read(rows()+['ZENAA damaged DMS']);self.assertNotIn('ZENAA',v['positions']);self.assertIn('ZENAB',v['positions']);self.assertTrue(v['warnings'])
    def test_output_budget_counts_positions_and_warnings(self):
        page=rows()+['ZENAA damaged DMS'];v=H.read(page);limit=size(v)
        with patch.object(H,'MAX_OUTPUT_CHARS',limit):self.assertEqual(H.read(page),v)
        with patch.object(H,'MAX_OUTPUT_CHARS',limit-1):
            with self.assertRaises(ValueError):H.read(page)
    def test_input_budget_and_only_value_error(self):
        page=rows()+['AIP invented footer'];page+=['']*(H.MAX_ROWS-len(page));page[-1]='x'*(H.MAX_CHARS-sum(map(len,page)));self.assertTrue(H.read(page)['positions'])
        for bad in (None,[None],page+[''],page[:-1]+[page[-1]+'x']):
            with self.assertRaises(ValueError):H.read(bad)

if __name__=='__main__':unittest.main()
