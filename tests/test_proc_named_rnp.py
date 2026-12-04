"""Invented named-RNP coding pages through the public AeroDB pipeline."""
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
sys.path.insert(0,str(ROOT/'tests'))
from procedure_delivery_policy import PLANNED_LAYOUTS
import proc_named_rnp as R
import proc_layouts as L
import proc_records as P
import proc_readers as B
import proc_geometry as G


def fixture():return (ROOT/'tests/fixtures/procedure_authors/named_rnp/approach.rows.txt').read_text(encoding='utf-8').splitlines()


class NamedRnp(unittest.TestCase):
    def setUp(self):
        # Test-only proposed metadata; never modify production detection/registry.
        context=patch.dict(P.BY_NAME,{'named-rnp':L.Layout('named-rnp',R.detect,R.read,positions="required")})
        context.start();self.addCleanup(context.stop)
    def one(self,rows):
        r=R.read(rows);self.assertEqual(r['warnings'],[]);self.assertEqual(len(r['tables']),1);return r['tables'][0]
    def test_author_layout_and_fields(self):
        rows=fixture();before=copy.deepcopy(rows);self.assertTrue(R.detect(rows));t=self.one(rows);self.assertEqual(rows,before)
        self.assertEqual((t['kind'],t['name'],t['runways']),('APP','RNP Z RWY 36',['36']));self.assertTrue(all('seq' not in p for p in t['legs']));a,b,c,d=t['legs'];self.assertEqual(b['true'],0);self.assertEqual(b['crs'],2);self.assertEqual(b['nm'],1);self.assertEqual(a['alt'],dict(type='min',ft=4800));self.assertEqual(b['kt'],180);self.assertTrue(c['over']);self.assertIsNone(a['lat'])
    def test_split_tch_and_true_course_are_kept_without_vertical_sign_guess(self):
        t=self.one(fixture());v=t['chart_data']['codingCells'][2]['vpaTch'];self.assertEqual((v['angle'],v['tch'],v['tchUnit']),(3.1,48,'FT'));self.assertFalse(v['signedVpaInterpreted']);self.assertNotIn('vpa',t['legs'][2])
    def test_common_schema_and_missed_phase_after_runway(self):
        records,warnings=P.records_uk_app('ZZZZ',R.read(fixture()),'invented.pdf','2030-01-01',layout='named-rnp');d={'schema':1,'procedures':records};self.assertEqual(d['schema'],1);self.assertEqual(len(d['procedures']),1);p=d['procedures'][0];self.assertEqual(p['id'],'ZZZZ.APP.RNPZRWY36.RW36');self.assertEqual(p['source']['file'],'invented.pdf');self.assertEqual(p['points'][1]['trk'],0);self.assertEqual(p['points'][3]['phase'],'missed');self.assertEqual(p['status'],'doubt');self.assertIn('unresolved',G.codes_of(p));self.assertIn('codingCells',p['chart_data'])
    def test_existing_common_geometry_keeps_failed_reading(self):
        t=self.one(fixture());coords=[(51,10),(51+1/60,10),(51+2/60,10),(51+3/60,10)]
        for p,(lat,lon) in zip(t['legs'],coords):p.update(lat=lat,lon=lon)
        parsed={'kind':'APP','tables':[t],'warnings':[]};records,_=P.records_uk_app('ZZZZ',parsed,'invented.pdf','2030-01-01',layout='named-rnp');self.assertEqual(records[0]['status'],'check')
        t['legs'][1]['lat']=52;records,_=P.records_uk_app('ZZZZ',parsed,'invented.pdf','2030-01-01',layout='named-rnp');self.assertEqual(len(records),1);self.assertIn('geometry',G.codes_of(records[0]));self.assertEqual(G.TOLERANCES['true'],(.25,.2))
    def test_all_serial_rows_counted_no_bridge(self):
        for old,new in [('020','025'),('020 TF','020 ZZ'),('020 TF','020TF'),('030 TF','050 TF')]:
            rows=[r.replace(old,new) for r in fixture()];self.assertEqual(R.read(rows)['tables'],[]);self.assertTrue(R.read(rows)['warnings'])
    def test_bad_constraint_and_extra_numeric_tokens_refuse(self):
        for old,new in [('+3200','+3200 ATC'),('1.0','1.0 OR 2.0'),('002','999'),('180','999'),('RNP APCH','RNP APCH WHEN ACTIVE')]:
            rows=[r.replace(old,new) for r in fixture()];self.assertEqual(R.read(rows)['tables'],[])
    def test_true_course_is_not_repeated_or_patched(self):
        for change in ('duplicate','nan','overflow'):
            rows=fixture()
            if change=='duplicate':rows.insert(8,'(000.0)')
            elif change=='nan':rows=[r.replace('(00 0 . 0 )','(NaN)') for r in rows]
            else:rows=[r.replace('(00 0 . 0 )','('+('9'*400)+')') for r in rows]
            self.assertEqual(R.read(rows)['tables'],[],change)
    def test_unqualified_altitude_and_exact_speed_are_not_maximum_guesses(self):
        rows=[r.replace('+3200','3200').replace('180 - RNP','@180 - RNP') for r in fixture()];v=R.read(rows);t=v['tables'][0];self.assertEqual(len(v['warnings']),2);self.assertIn('cells',t['partial']['unread']);self.assertIsNone(t['legs'][1]['alt']);self.assertIsNone(t['legs'][1]['kt']);self.assertEqual(t['chart_data']['codingCells'][1]['publishedAltitude'],'3200');self.assertEqual(t['chart_data']['codingCells'][1]['publishedSpeed'],'@180')
    def test_missing_true_course_stays_unread(self):
        rows=[r for r in fixture() if r!='(00 0 . 0 )'];t=self.one(rows);self.assertIsNone(t['legs'][1]['true']);self.assertIn('true-course-cells',t['partial']['unread'])
    def test_no_invented_runway_or_terminator_for_arc(self):
        for old,new in [('RWY 36','RWY 99'),('RW36','RW09'),('020 TF','020 RF')]:
            self.assertEqual(R.read([r.replace(old,new) for r in fixture()])['tables'],[])
    def test_holding_appendix_is_retained_without_becoming_route(self):
        rows=fixture()+['HM (1) UNKNOWN 123.0 data'];t=self.one(rows);self.assertEqual(len(t['legs']),4);self.assertIn('HM (1) UNKNOWN 123.0 data',t['chart_data']['sourceRows']);self.assertIn('holding-and-appendix-interpretation',t['partial']['unread'])
    def test_partial_tch_and_duplicate_height_are_refused(self):
        rows=[r.replace('(000.0) 48FT','(000.0)') for r in fixture()];self.assertEqual(R.read(rows)['tables'],[])
        rows=[r.replace('3.1°/','3.1°/48FT') for r in fixture()];self.assertEqual(R.read(rows)['tables'],[])
    def test_two_named_branches_keep_separate_serials_and_names(self):
        a=fixture();b=[r.replace('RNP Z RWY','RNP Y RWY') for r in fixture()];r=R.read(a+b);self.assertEqual(len(r['tables']),2);self.assertEqual(r['warnings'],[])
        r=R.read(a+a);self.assertEqual(r['tables'],[]);self.assertTrue(r['warnings'])
    def test_valid_branch_is_kept_when_another_has_unread_counts(self):
        a=[r.replace('020 TF','025 TF') for r in fixture()];b=[r.replace('RNP Z RWY','RNP Y RWY') for r in fixture()];r=R.read(a+b);self.assertEqual(len(r['tables']),1);self.assertTrue(r['warnings'])
    def test_published_leg_without_fix_stays_null(self):
        rows=[r.replace('040 CF ZENAC','040 CA -') for r in fixture()];t=self.one(rows);p=t['legs'][3];self.assertIsNone(p['id']);self.assertIsNone(p['lat']);self.assertIsNone(p['lon']);self.assertEqual(p['leg'],'CA');self.assertEqual(p['alt']['ft'],2600)
        rows=[r.replace('020 TF ZENAB','020 TF -') for r in fixture()];self.assertEqual(R.read(rows)['tables'],[])
    def test_each_branch_requires_its_own_printed_units(self):
        for old,new in [('Direction (ft)','Direction (m)'),('Limit (kt)','Limit'),('Variation (NM)','Variation (KM)')]:
            rows=[r.replace(old,new) for r in fixture()];self.assertEqual(R.read(rows)['tables'],[])
        a=fixture();b=[r.replace('RNP Z RWY','RNP Y RWY') for r in fixture()];b=[r for r in b if 'Number Terminator' not in r];r=R.read(a+b);self.assertEqual(len(r['tables']),1);self.assertTrue(r['warnings'])
    def test_registry_and_fixture_provenance(self):
        self.assertEqual(B.register_problems(),[]);self.assertEqual(B.fixture_problems(str(ROOT/'tests/v3/fixtures/procedure_readers')),[]);self.assertIn('named-rnp',PLANNED_LAYOUTS)
    def test_invalid_input_is_bounded_and_not_a_country_dispatch(self):
        for rows in (None,{},[None],['x']*10001,['x'*1000001]):
            self.assertFalse(R.detect(rows))
            with self.assertRaises(ValueError):R.read(rows)
        self.assertFalse(R.detect(['country=it','filename=RNP-Z-RWY36.pdf']))


if __name__=='__main__':unittest.main()
