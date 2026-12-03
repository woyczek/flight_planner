"""Invented inline-course RNP pages with degree VPA and explicitly metre TCH."""
import copy
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_rnp_metric_rows as R
import proc_appendix_positions as H
import proc_geometry as G
import proc_records as P
from proc_layouts import Layout

def rows():return (ROOT/'tests/fixtures/procedure_authors/rnp_metric/approach.rows.txt').read_text(encoding='utf-8').splitlines()
def changed(old,new):return [r.replace(old,new) for r in rows()]
def size(v):return len(H.dump(v))

class MetricCoding(unittest.TestCase):
    def test_exact_return_pure_input_and_printed_units(self):
        page=rows();before=copy.deepcopy(page);v=R.read(page);self.assertEqual(page,before);self.assertEqual(set(v),{'kind','tables','warnings'});t=v['tables'][0];self.assertEqual(set(t),{'title','kind','name','runways','transition','legs','chart_data','partial'});self.assertEqual((t['kind'],t['name'],t['runways']),('APP','RNP Z RWY 35',['35']));self.assertNotIn('status',t);self.assertEqual(set(t['legs'][0]),{'seq','id','leg','lat','lon','alt','kt','crs','true','nm','turn','over','remark'})
    def test_inline_true_course_and_joined_geometry(self):
        t=R.read(rows())['tables'][0];self.assertTrue(all(p['lat'] is not None for p in t['legs']));self.assertEqual((t['legs'][1]['crs'],t['legs'][1]['true'],t['legs'][1]['nm']),(306,310,7));check=G.check_legs(G.legs_of(t['legs']));self.assertEqual(check['compared'],1);self.assertEqual(check['gaps'],[])
    def test_metres_are_kept_without_signed_path_inference(self):
        v=R.read(rows());t=v['tables'][0];cell=t['chart_data']['codingCells'][1]['vpaTch'];self.assertEqual((cell['angle'],cell['tch'],cell['tchUnit']),(3,15,'M'));self.assertFalse(cell['signedVpaInterpreted']);self.assertNotIn('vpa',t['legs'][1]);self.assertTrue(any('signed VPA interpretation unread' in w for w in v['warnings']))
    def test_unknown_or_changed_units_are_not_silently_normalized(self):
        for old,new in [('TCH (m)','TCH (ft)'),('VPA (°)/','VPA/'),('Direction (ft)','Direction (m)'),('(kt)','(km/h)')]:
            v=R.read(changed(old,new));self.assertEqual(v['tables'],[]);self.assertTrue(v['warnings'])
    def test_signed_altitude_and_unsigned_warning(self):
        good=R.read(rows());self.assertEqual(good['tables'][0]['legs'][1]['alt'],{'type':'min','ft':5000});bad=R.read(changed('+5000 180','5000 180'));self.assertIsNone(bad['tables'][0]['legs'][1]['alt']);self.assertTrue(any('unread altitude cell: 5000' in w for w in bad['warnings']))
    def test_speed_column_limit_and_uninterpreted_operator(self):
        v=R.read(rows());self.assertEqual(v['tables'][0]['legs'][1]['kt'],180)
        for cell in ('@180','+180'):
            v=R.read(changed('+5000 180','+5000 '+cell));self.assertIsNone(v['tables'][0]['legs'][1]['kt']);self.assertTrue(any('unread speed cell: '+cell in w for w in v['warnings']))
    def test_explicit_no_flyover_is_false_not_unknown(self):
        t=R.read(rows())['tables'][0];self.assertIs(t['legs'][1]['over'],False);self.assertIsNone(t['legs'][0]['over']);t=R.read(changed('ZENAC N','ZENAC Y'))['tables'][0];self.assertIs(t['legs'][1]['over'],True)
    def test_printed_slash_cells_remain_unknown_with_warning(self):
        v=R.read(changed('- 7.0 - +5000','3 / / +5000'));p=v['tables'][0]['legs'][1];self.assertIsNone(p['nm']);self.assertIsNone(p['turn']);self.assertTrue(any('unread distance cell: /' in w for w in v['warnings']));self.assertTrue(any('unread turn cell: /' in w for w in v['warnings']));self.assertTrue(any('variation cell: 3' in w for w in v['warnings']))
    def test_missing_datum_yields_no_positions(self):
        v=R.read(changed('Coordinates (WGS84)','Coordinates'));self.assertTrue(all(p['lat'] is None for p in v['tables'][0]['legs']));self.assertTrue(any('datum' in w for w in v['warnings']))
    def test_conflicting_coordinates_invalidate_incident_point(self):
        v=R.read(rows()+['ZENAB 41°28’54.80”N – 020°03’58.86”E']);self.assertIsNone(v['tables'][0]['legs'][0]['lat']);self.assertIsNotNone(v['tables'][0]['legs'][1]['lat'])
    def test_invalid_coordinate_is_never_repaired(self):
        v=R.read(changed('54.80 ” N','54.80 ” 3N'));self.assertIsNone(v['tables'][0]['legs'][0]['lat']);self.assertTrue(any('unread coordinate row' in w for w in v['warnings']))
    def test_unknown_path_or_bad_numeric_cell_refuses_branch(self):
        for old,new in [('020 TF','020 RF'),('020 TF','025 TF'),('306 (310.0)','999 (310.0)'),('7.0','NaN'),('15.0','250.0'),('3.0/','30.0/')]:
            v=R.read(changed(old,new));self.assertEqual(v['tables'],[]);self.assertTrue(v['warnings'])
    def test_true_course_is_required_where_course_is_printed(self):
        v=R.read(changed('306 (310.0)','306'));self.assertEqual(v['tables'],[]);self.assertTrue(v['warnings'])
    def test_fix_based_leg_requires_its_printed_identifier(self):
        for old,new in [('010 IF ZENAB','010 IF -'),('020 TF ZENAC','020 TF -')]:
            value=R.read(changed(old,new));self.assertEqual(value['tables'],[]);self.assertTrue(value['warnings'])
    def test_wrong_runway_point_is_not_relabelled(self):
        v=R.read(changed('ZENAC N','RW09 N'));self.assertEqual(v['tables'],[])
    def test_valid_branch_survives_an_unread_branch(self):
        page=rows();at=page.index('WAYPOINTS LIST');bad=[r.replace('020 TF','025 TF') for r in page[:at]];good=[r.replace('RNP Z RWY','RNP Y RWY') for r in page];v=R.read(bad+good);self.assertEqual(len(v['tables']),1);self.assertEqual(v['tables'][0]['name'],'RNP Y RWY 35');self.assertTrue(v['warnings'])
    def test_duplicate_identity_is_refused(self):
        page=rows();at=page.index('WAYPOINTS LIST')
        with self.assertRaises(ValueError):R.read(page[:at]+page)
    def test_each_branch_needs_its_own_units(self):
        page=rows();at=page.index('WAYPOINTS LIST');bad=[r.replace('RNP Z RWY','RNP Y RWY') for r in page if 'Number Terminator' not in r];v=R.read(page[:at]+bad);self.assertEqual(len(v['tables']),1);self.assertTrue(any('missing metric column units' in w for w in v['warnings']))
    def test_exact_table_bound_and_one_over(self):
        page=rows();at=page.index('WAYPOINTS LIST')
        def many(n):return [r.replace('Instrument Approach Procedure','Instrument Approach Procedure via ZEN'+str(k)) for k in range(n) for r in page[:at]]+page[at:]
        self.assertEqual(len(R.read(many(R.MAX_TABLES))['tables']),R.MAX_TABLES)
        with self.assertRaises(ValueError):R.read(many(R.MAX_TABLES+1))
    def test_exact_leg_bound_and_one_over(self):
        page=rows();at=page.index('WAYPOINTS LIST');first=page.index(next(r for r in page if r.startswith('010 IF')));template=' TF ZENAC - - - - - - - - RNP APCH'
        def many(n):return page[:first+1]+[str(k*10).zfill(3)+template for k in range(2,n+1)]+page[at:]
        self.assertEqual(len(R.read(many(R.MAX_LEGS))['tables'][0]['legs']),R.MAX_LEGS)
        with self.assertRaises(ValueError):R.read(many(R.MAX_LEGS+1))
    def test_exact_input_bounds_and_one_over(self):
        page=rows()+['AIP invented footer'];page+=['']*(R.MAX_ROWS-len(page));page[-1]='x'*(R.MAX_CHARS-sum(map(len,page)));started=time.monotonic();self.assertTrue(R.read(page)['tables']);self.assertLess(time.monotonic()-started,5)
        for bad in (page+[''],page[:-1]+[page[-1]+'x']):
            self.assertFalse(R.detect(bad))
            with self.assertRaises(ValueError):R.read(bad)
    def test_exact_output_budget_and_one_less(self):
        v=R.read(rows());limit=size(v)
        with patch.object(R,'MAX_OUTPUT_CHARS',limit):self.assertEqual(R.read(rows()),v)
        with patch.object(R,'MAX_OUTPUT_CHARS',limit-1):
            with self.assertRaises(ValueError):R.read(rows())
    def test_default_output_ceiling_refuses_a_large_return(self):
        page=rows();at=page.index('WAYPOINTS LIST');first=page.index(next(r for r in page if r.startswith('010 IF')));body=page[:first+1]+[str(k*10).zfill(3)+' TF ZENAC - - - - - - - - RNP APCH' for k in range(2,R.MAX_LEGS+1)];large=[r.replace('Instrument Approach Procedure','Instrument Approach Procedure via ZEN'+str(k)) for k in range(R.MAX_TABLES) for r in body]+page[at:];self.assertLessEqual(len(large),R.MAX_ROWS);self.assertLessEqual(sum(map(len,large)),R.MAX_CHARS)
        with self.assertRaisesRegex(ValueError,'output bound'):R.read(large)
    def test_bad_types_refuse_only_by_value_error(self):
        for value in (None,{},[None]):
            self.assertFalse(R.detect(value))
            with self.assertRaises(ValueError):R.read(value)
    def test_common_record_boundary_keeps_positions_and_warnings(self):
        value=R.read(rows())
        with patch.dict(P.BY_NAME,{'author-metric-test':Layout('author-metric-test',R.detect,R.read,positions='required')}):
            records,warnings=P.records_uk_app('ZZZZ',value,'invented.pdf','2030-01-01',layout='author-metric-test')
        self.assertEqual(len(records),1);self.assertTrue(all(p['lat'] is not None for p in records[0]['points']));self.assertTrue(set(value['warnings'])<=set(warnings))

if __name__=='__main__':unittest.main()
