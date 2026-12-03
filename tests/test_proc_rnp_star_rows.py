"""Invented non-serial STAR pages, appendix positions and explicit datum cases."""
import copy
import json
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_rnp_star_rows as R
import proc_records as P
import proc_geometry as G
from proc_layouts import Layout


def fixture():return (ROOT/'tests/fixtures/procedure_authors/it/nonserial_star.rows.txt').read_text(encoding='utf-8').splitlines()


class NonserialStar(unittest.TestCase):
    def test_exact_public_contract_and_pure_input(self):
        rows=fixture();before=copy.deepcopy(rows);r=R.read(rows);self.assertEqual(rows,before);self.assertEqual(set(r),{'kind','tables','warnings'});self.assertEqual(r['warnings'],[]);self.assertEqual(r['kind'],'STAR');self.assertEqual(len(r['tables']),2)
        t=r['tables'][0];self.assertEqual(set(t),{'title','kind','name','runways','transition','legs'});self.assertEqual((t['name'],t['runways']),('ZENAA 2B',['35']));a,b,c,d=t['legs'];self.assertEqual((b['crs'],b['true'],b['nm']),(306,310.2,21.8));self.assertEqual(b['alt'],dict(type='min',ft=9000));self.assertEqual(c['kt'],190);self.assertIsNone(c['over']);self.assertFalse(any('status' in t for t in r['tables']))
    def test_annex_positions_are_read_in_the_same_source(self):
        t=R.read(fixture())['tables'][0];self.assertIsNone(t['legs'][0]['lat']);self.assertAlmostEqual(t['legs'][1]['lat'],40+28/60+54.8/3600);self.assertAlmostEqual(t['legs'][2]['lon'],19+56/60+56.69/3600)
        checks=G.check_legs(G.legs_of(t['legs']));self.assertEqual(checks['compared'],1);self.assertEqual(checks['gaps'],[])
    def test_missing_datum_never_becomes_wgs84(self):
        r=R.read([row.replace('Coordinates (WGS84)','Coordinates') for row in fixture()]);self.assertTrue(r['warnings']);self.assertTrue(all(p['lat'] is None and p['lon'] is None for t in r['tables'] for p in t['legs']))
    def test_explicit_non_wgs84_is_not_transformed(self):
        r=R.read([row.replace('Coordinates (WGS84)','Coordinates (ED50)') for row in fixture()]);self.assertTrue(all(p['lat'] is None for t in r['tables'] for p in t['legs']))
    def test_document_datum_can_supply_missing_table_datum(self):
        rows=[row.replace('Coordinates (WGS84)','Coordinates') for row in fixture()];rows.insert(1,'Datum WGS84');self.assertIsNotNone(R.read(rows)['tables'][0]['legs'][1]['lat'])
    def test_table_datum_has_priority_over_document_declaration(self):
        rows=fixture();rows.insert(1,'Datum ED50');self.assertIsNotNone(R.read(rows)['tables'][0]['legs'][1]['lat'])
    def test_conflicting_same_level_datum_is_refused(self):
        rows=fixture()+['Coordinates (ED50)']
        with self.assertRaises(ValueError):R.read(rows)
    def test_all_incident_positions_of_a_conflicting_id_are_unknown(self):
        rows=fixture()+['ZENAB 41°28’54.80”N – 020°03’58.86”E'];r=R.read(rows);self.assertIsNone(r['tables'][0]['legs'][1]['lat']);self.assertTrue(r['warnings'])
    def test_malformed_coordinate_does_not_fall_back_to_another_position(self):
        rows=fixture()+['ZENAB bad coordinate'];r=R.read(rows);self.assertIsNone(r['tables'][0]['legs'][1]['lat']);self.assertTrue(r['warnings'])
    def test_coordinate_ranges_are_checked_before_use(self):
        for old,new in [('40°28','40°68'),('54.80','64.80'),('020°','190°')]:
            r=R.read([row.replace(old,new) for row in fixture()]);self.assertIsNone(r['tables'][0]['legs'][1]['lat'])
    def test_unread_coded_row_refuses_its_branch_but_keeps_other_branch(self):
        for old,new in [('TF ZENAB','RF ZENAB'),('21.8','NaN'),('+FL 90','+FL90 ATC'),('310.2','999.0')]:
            r=R.read([row.replace(old,new) for row in fixture()]);self.assertEqual(len(r['tables']),1);self.assertEqual(r['tables'][0]['name'],'ZENEE 1C');self.assertTrue(r['warnings'])
    def test_blank_flyover_is_not_invented(self):
        p=R.read(fixture())['tables'][0]['legs'][2];self.assertIsNone(p['over']);self.assertEqual(p['id'],'ZENAC');self.assertEqual(p['true'],310)
    def test_atc_condition_is_retained_and_uninterpreted(self):
        rows=[row.replace('ZENAA 2B','ZENAA 2B (ATC Discretion)') for row in fixture()];r=R.read(rows);self.assertEqual(r['tables'][0]['legs'][0]['remark'],'ATC Discretion');self.assertTrue(any('ATC discretion' in w for w in r['warnings']))
    def test_common_record_builder_and_shared_doubt_policy(self):
        with patch.dict(P.BY_NAME,{'rnp-star-rows':Layout('rnp-star-rows',R.detect,R.read,positions='required')}):
            records,w=P.records_uk_app('ZZZZ',R.read(fixture()),'invented.pdf','2030-01-01',layout='rnp-star-rows');self.assertEqual(len(records),2);self.assertEqual(records[0]['source']['cycle'],'2030-01-01');self.assertEqual(records[0]['points'][2]['trk'],310);self.assertEqual(records[0]['status'],'doubt');self.assertIn('unresolved',G.codes_of(records[0]))
    def test_unknown_units_or_multiple_runway_titles_do_not_read(self):
        for old,new in [('Direction (ft)','Direction (m)'),('(kt)','(km/h)'),('Variation (NM)','Variation (KM)'),('RWY35','RWY99')]:
            self.assertEqual(R.read([row.replace(old,new) for row in fixture()])['tables'],[])
        rows=fixture()+['STAR RNP1 RWY09 – Another invented aerodrome'];self.assertFalse(R.detect(rows));self.assertEqual(R.read(rows)['tables'],[])
    def test_duplicate_route_names_do_not_create_duplicate_records(self):
        rows=[row.replace('ZENEE 1C','ZENAA 2B') for row in fixture()]
        with self.assertRaises(ValueError):R.read(rows)
    def test_bounds_raise_only_value_error(self):
        for rows in (None,{},[None],['x']*10001,['x'*1000001]):
            self.assertFalse(R.detect(rows))
            with self.assertRaises(ValueError):R.read(rows)
        for name,value in [('MAX_ROUTES',1),('MAX_LEGS',3),('MAX_OUTPUT_CHARS',400)]:
            with patch.object(R,name,value):
                with self.assertRaises(ValueError):R.read(fixture())
    def test_warning_text_is_charged_as_it_is_built(self):
        rows=fixture()+['ZENZZ '+('x'*200)]*20
        with patch.object(R,'MAX_OUTPUT_CHARS',1000):
            with self.assertRaises(ValueError):R.read(rows)
    def test_return_and_time_have_explicit_bounds(self):
        started=time.monotonic();r=R.read(fixture());self.assertLessEqual(len(json.dumps(r,ensure_ascii=False,separators=(',',':'))),R.MAX_OUTPUT_CHARS);self.assertLess(time.monotonic()-started,5.0)
    def test_near_input_bound_is_bounded_in_time_and_output(self):
        rows=fixture()+['ZENZZ '+('x'*112)]*8000;self.assertLess(sum(map(len,rows)),R.MAX_CHARS);started=time.monotonic()
        try:
            value=R.read(rows);self.assertLessEqual(len(json.dumps(value,ensure_ascii=False,separators=(',',':'))),R.MAX_OUTPUT_CHARS)
        except ValueError as e:self.assertIn('output bound',str(e))
        self.assertLess(time.monotonic()-started,5.0)
    def test_no_country_or_filename_dispatch(self):
        self.assertFalse(R.detect(['Italy','ZZZZ-STAR.pdf']));self.assertEqual(R.read(['Italy','ZZZZ-STAR.pdf'])['tables'],[])


if __name__=='__main__':unittest.main()
