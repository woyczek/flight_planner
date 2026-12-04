"""Invented named-RNP coding/appendix pages; no original is a fixture."""
import copy
import json
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_named_rnp_annex as R
import proc_geometry as G
import proc_records as P
from proc_layouts import Layout

FIXTURE=ROOT/'tests/fixtures/procedure_authors/named_rnp_annex/approach.rows.txt'
def rows():return FIXTURE.read_text(encoding='utf-8').splitlines()
def changed(old,new):return [r.replace(old,new) for r in rows()]
def size(value):return len(json.dumps(value,ensure_ascii=False,separators=(',',':')))

class NamedRnpAnnex(unittest.TestCase):
    def test_exact_contract_pure_input_and_every_leg_position(self):
        page=rows();before=copy.deepcopy(page);self.assertTrue(R.detect(page));value=R.read(page);self.assertEqual(page,before);self.assertEqual(set(value),{'kind','tables','warnings'});self.assertEqual(value['kind'],'APP');table=value['tables'][0]
        self.assertEqual(set(table),{'title','kind','name','runways','transition','legs','chart_data','partial'});self.assertEqual(table['name'],'RNP Z RWY 35');self.assertEqual(table['runways'],['35']);self.assertTrue(all(p['lat'] is not None and p['lon'] is not None for p in table['legs']));self.assertNotIn('status',table);self.assertNotIn('doubt',table)
    def test_positions_agree_with_printed_geometry(self):
        table=R.read(rows())['tables'][0];self.assertAlmostEqual(table['legs'][0]['lat'],40+28/60+54.8/3600);self.assertAlmostEqual(table['legs'][1]['lon'],19+56/60+56.69/3600);check=G.check_legs(G.legs_of(table['legs']));self.assertEqual(check['compared'],1);self.assertEqual(check['gaps'],[])
    def test_no_datum_means_no_position_and_a_warning(self):
        value=R.read(changed('Coordinates (WGS84)','Coordinates'));self.assertTrue(all(p['lat'] is None and p['lon'] is None for p in value['tables'][0]['legs']));self.assertTrue(any('datum' in w for w in value['warnings']))
    def test_non_wgs84_datum_is_not_transformed(self):
        value=R.read(changed('Coordinates (WGS84)','Coordinates (ED50)'));self.assertTrue(all(p['lat'] is None for p in value['tables'][0]['legs']));self.assertTrue(value['warnings'])
    def test_document_datum_can_fill_the_missing_table_declaration(self):
        page=changed('Coordinates (WGS84)','Coordinates');page.insert(1,'Datum WGS84');self.assertIsNotNone(R.read(page)['tables'][0]['legs'][0]['lat'])
    def test_table_document_datum_conflict_refuses(self):
        page=rows();page.insert(1,'Datum ED50')
        with self.assertRaises(ValueError):R.read(page)
    def test_datum_beyond_the_page_footer_cannot_supply_a_position(self):
        page=changed('Coordinates (WGS84)','Coordinates')+['AIP invented footer','Coordinates (WGS84)'];value=R.read(page);self.assertTrue(all(p['lat'] is None for p in value['tables'][0]['legs']))
    def test_conflicting_datum_declarations_raise_value_error(self):
        for page in (rows()+['Coordinates (ED50)'],['Datum WGS84','Datum ED50']+rows()):
            with self.assertRaises(ValueError):R.read(page)
    def test_contradiction_invalidates_every_incident_position(self):
        value=R.read(rows()+['ZENAB 41°28’54.80”N – 020°03’58.86”E']);self.assertIsNone(value['tables'][0]['legs'][0]['lat']);self.assertIsNotNone(value['tables'][0]['legs'][1]['lat']);self.assertTrue(any('ZENAB' in w for w in value['warnings']))
    def test_invalid_coordinate_does_not_fall_back_to_another_occurrence(self):
        for line in ['ZENAB unread coordinate','ZENAB 40°68’54.80”N – 020°03’58.86”E','ZENAB 90°28’54.80”N – 020°03’58.86”E']:
            value=R.read(rows()+[line]);self.assertIsNone(value['tables'][0]['legs'][0]['lat']);self.assertTrue(value['warnings'])
    def test_spaced_and_compact_dms_are_the_same_explicit_positions(self):
        page=rows();compact=[r.replace(' ° ','°').replace(' ’ ','’').replace(' ” ','”').replace('” N','”N').replace('” E','”E') for r in page];a=R.read(page);b=R.read(compact);self.assertEqual([(p['lat'],p['lon']) for p in a['tables'][0]['legs']],[(p['lat'],p['lon']) for p in b['tables'][0]['legs']])
    def test_damaged_hemisphere_is_not_repaired(self):
        value=R.read(changed('54.80 ” N','54.80 ” 3N'));self.assertIsNone(value['tables'][0]['legs'][0]['lat']);self.assertTrue(any('unread coordinate row' in w for w in value['warnings']))
    def test_missing_coordinate_leaves_only_that_point_unknown(self):
        page=[r for r in rows() if not r.startswith('ZENAC 40')];value=R.read(page);self.assertIsNotNone(value['tables'][0]['legs'][0]['lat']);self.assertIsNone(value['tables'][0]['legs'][1]['lat']);self.assertTrue(any('ZENAC position unread' in w for w in value['warnings']))
    def test_printed_uninterpreted_altitude_and_speed_leave_warnings(self):
        page=changed('+5000 -180','5000 @180');value=R.read(page);p=value['tables'][0]['legs'][1];self.assertIsNone(p['alt']);self.assertIsNone(p['kt']);self.assertTrue(any('unread alt cell: 5000' in w for w in value['warnings']));self.assertTrue(any('unread kt cell: @180' in w for w in value['warnings']))
    def test_unread_coded_branch_is_not_bridged(self):
        value=R.read(changed('020 TF','025 TF'));self.assertEqual(value['tables'],[]);self.assertTrue(value['warnings'])
    def test_unsupported_units_or_missing_appendix_are_not_read(self):
        for page in (changed('Direction (ft)','Direction (m)'),rows()[:8],rows()+['WAYPOINTS LIST']):
            self.assertEqual(R.read(page)['tables'],[])
    def test_duplicate_identity_is_refused(self):
        page=rows();annex=page.index('WAYPOINTS LIST');page=page[:annex]+page
        with self.assertRaises(ValueError):R.read(page)
    def test_exact_table_limit_and_one_over(self):
        page=rows();i=page.index('WAYPOINTS LIST');body=page[:i];annex=page[i:]
        def many(n):return [r.replace('RNP Z RWY 35 - Instrument Approach Procedure','RNP Z RWY 35 - Instrument Approach Procedure via ZEN'+str(k)) for k in range(n) for r in body]+annex
        self.assertEqual(len(R.read(many(R.MAX_TABLES))['tables']),R.MAX_TABLES)
        with self.assertRaises(ValueError):R.read(many(R.MAX_TABLES+1))
    def test_leg_and_coordinate_bounds(self):
        with patch.object(R,'MAX_LEGS',2):self.assertEqual(len(R.read(rows())['tables'][0]['legs']),2)
        with patch.object(R,'MAX_LEGS',1):
            with self.assertRaises(ValueError):R.read(rows())
        with patch.object(R,'MAX_COORDINATES',2):self.assertTrue(R.read(rows())['tables'])
        with patch.object(R,'MAX_COORDINATES',1):
            with self.assertRaises(ValueError):R.read(rows())
    def test_exact_input_limits_and_one_over(self):
        page=rows()+['AIP invented footer'];page+=['']*(R.MAX_ROWS-len(page));page[-1]='x'*(R.MAX_CHARS-sum(map(len,page)));started=time.monotonic();self.assertTrue(R.read(page)['tables']);self.assertLess(time.monotonic()-started,5)
        for bad in (page+[''],page[:-1]+[page[-1]+'x']):
            self.assertFalse(R.detect(bad))
            with self.assertRaises(ValueError):R.read(bad)
    def test_exact_output_budget_accepts_and_one_less_refuses(self):
        result=R.read(rows());limit=size(result)
        with patch.object(R,'MAX_OUTPUT_CHARS',limit):self.assertEqual(R.read(rows()),result)
        with patch.object(R,'MAX_OUTPUT_CHARS',limit-1):
            with self.assertRaises(ValueError):R.read(rows())
    def test_bad_types_refuse_only_by_value_error(self):
        for value in (None,{},[None]):
            self.assertFalse(R.detect(value))
            with self.assertRaises(ValueError):R.read(value)
    def test_common_record_boundary_keeps_positions_without_registration(self):
        value=R.read(rows())
        with patch.dict(P.BY_NAME,{'author-annex-test':Layout('author-annex-test',R.detect,R.read,positions='required')}):
            records,warnings=P.records_uk_app('ZZZZ',value,'invented.pdf','2030-01-01',layout='author-annex-test')
        self.assertEqual(len(records),1);self.assertTrue(all(p['lat'] is not None for p in records[0]['points']));self.assertTrue(set(value['warnings'])<=set(warnings))

if __name__=='__main__':unittest.main()
