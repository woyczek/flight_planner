"""Invented two-segment ILS pages through the public AeroDB contracts."""
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_ils_rnav_segments as R
import proc_layouts as L
import proc_records as P
import proc_geometry as G
import proc_readers as B


def fixture():return (ROOT/'tests/fixtures/procedure_authors/ils_rnav_segments/approach.rows.txt').read_text(encoding='utf-8').splitlines()


class IlsSegments(unittest.TestCase):
    def setUp(self):
        # Test-only proposed metadata; never modify production detection/registry.
        context=patch.dict(P.BY_NAME,{'ils-rnav-segments':L.Layout('ils-rnav-segments',R.detect,R.read,positions="required")})
        context.start();self.addCleanup(context.stop)
    def one(self,rows):
        r=R.read(rows);self.assertEqual(r['warnings'],[]);self.assertEqual(len(r['tables']),1);return r['tables'][0]
    def test_detect_and_read_are_pure_author_row_contracts(self):
        rows=fixture();before=copy.deepcopy(rows);self.assertTrue(R.detect(rows));t=self.one(rows);self.assertEqual(rows,before)
        self.assertEqual((t['kind'],t['name'],t['runways']),('APP','ILS RWY 36',['36']));self.assertTrue(all('seq' not in p for p in t['legs']));self.assertEqual(t['legs'][0]['alt'],dict(type='min',ft=4800));self.assertEqual(t['legs'][1]['true'],0);self.assertEqual(t['legs'][1]['kt'],180)
    def test_two_segments_do_not_invent_threshold_or_final_path(self):
        t=self.one(fixture());self.assertNotIn('RW36',[p['id'] for p in t['legs']]);self.assertFalse(t['chart_data']['uncodedFinal']['geometryRead']);self.assertIn('final-path',t['partial']['unread']);self.assertNotIn('gap',t['legs'][1]);self.assertTrue(t['legs'][2]['gap']);self.assertEqual(t['legs'][2]['phase'],'missed');self.assertEqual(t['legs'][3]['phase'],'missed')
    def test_common_record_keeps_gap_phase_source_and_unknown_positions(self):
        records,warnings=P.records_uk_app('ZZZZ',R.read(fixture()),'invented.pdf','2030-01-01',layout='ils-rnav-segments');d={'schema':1,'procedures':records};self.assertEqual(d['schema'],1);self.assertEqual(len(d['procedures']),1);p=d['procedures'][0];self.assertEqual(p['id'],'ZZZZ.APP.ILSRWY36.RW36');self.assertEqual(p['status'],'doubt');self.assertIn('unresolved',G.codes_of(p));self.assertTrue(p['points'][2]['gap']);self.assertEqual(p['points'][2]['phase'],'missed');self.assertEqual(p['source']['file'],'invented.pdf');self.assertEqual(p['source']['cycle'],'2030-01-01')
    def test_geometry_does_not_compare_across_uncoded_final(self):
        rows=[r.replace('010 CF ZENAC - 002 2 -','010 TF ZENAC - 002 2 1.0') for r in fixture()];t=self.one(rows)
        for p,(lat,lon) in zip(t['legs'],[(51,10),(51+1/60,10),(52,10),(52+1/60,10)]):p.update(lat=lat,lon=lon)
        parsed={'kind':'APP','tables':[t],'warnings':[]};records,_=P.records_uk_app('ZZZZ',parsed,'invented.pdf','2030-01-01',layout='ils-rnav-segments');p=records[0];self.assertEqual(p['status'],'check');checks=G.check_legs(G.legs_of(p['points']));self.assertEqual(checks['compared'],2);self.assertEqual(checks['gaps'],[])
        p['points'][2].pop('gap');self.assertTrue(G.check_legs(G.legs_of(p['points']))['gaps'])
    def test_failed_geometry_is_kept_by_single_common_checker(self):
        t=self.one(fixture())
        for p,(lat,lon) in zip(t['legs'],[(51,10),(53,10),(52,10),(52+1/60,10)]):p.update(lat=lat,lon=lon)
        records,_=P.records_uk_app('ZZZZ',{'kind':'APP','tables':[t],'warnings':[]},'invented.pdf','2030-01-01',layout='ils-rnav-segments');self.assertEqual(len(records),1);self.assertEqual(records[0]['status'],'doubt');self.assertIn('geometry',G.codes_of(records[0]))
    def test_both_published_captions_are_required_in_order(self):
        for change in ('missing-initial','missing-missed','duplicate-initial','duplicate-missed','order'):
            rows=fixture()
            if change=='missing-initial':rows=rows[2:]
            elif change=='missing-missed':rows=[r for r in rows if not r.startswith('T RANSITION')]
            elif change=='duplicate-initial':rows.insert(1,rows[1])
            elif change=='duplicate-missed':rows.append('TRANSITION TO RNAV MISSED APPROACH')
            else:rows.insert(0,rows.pop(rows.index('T RANSITION TO RNAV MISSED APPROACH')))
            self.assertFalse(R.detect(rows),change);self.assertEqual(R.read(rows)['tables'],[],change)
    def test_serials_restart_exactly_once_per_segment(self):
        for row in ('020 TF ZENAB','010 CF ZENAC','020 TF ZENAD'):
            rows=[r.replace(row,row.replace(row[:3],'030')) for r in fixture()];self.assertEqual(R.read(rows)['tables'],[])
    def test_source_words_are_not_guessed_from_country_or_filename(self):
        rows=['Italy file=ILS-RWY36.pdf']+fixture()[2:];self.assertFalse(R.detect(rows));self.assertEqual(R.read(rows)['tables'],[])
    def test_no_unknown_units_or_navigation_per_segment(self):
        for old,new in [('Direction (ft)','Direction (m)'),('(kt)','(km/h)'),('Variation (NM)','Variation (KM)'),('RNAV 1','RNAV UNKNOWN')]:
            rows=[r.replace(old,new) for r in fixture()];self.assertEqual(R.read(rows)['tables'],[])
        rows=fixture();idx=rows.index('T RANSITION TO RNAV MISSED APPROACH');rows=rows[:idx+1]+[r for r in rows[idx+1:] if 'Number Terminator' not in r];self.assertEqual(R.read(rows)['tables'],[])
    def test_gapped_altitude_compaction_is_typed_and_does_not_eat_conditions(self):
        t=self.one(fixture());self.assertEqual(t['legs'][0]['alt']['ft'],4800);self.assertIn('+ 4 8 00',t['chart_data']['initialCoding']['sourceRows'][5])
        rows=[r.replace('+ 4 8 00','+ 4 8 00 ATC') for r in fixture()];self.assertEqual(R.read(rows)['tables'],[])
    def test_unqualified_constraints_remain_unknown_but_retained(self):
        rows=[r.replace('+3200','3200').replace('180 - RNAV','@180 - RNAV') for r in fixture()];v=R.read(rows);t=v['tables'][0];self.assertEqual(len(v['warnings']),2);self.assertIn('cells',t['partial']['unread']);self.assertIsNone(t['legs'][1]['alt']);self.assertIsNone(t['legs'][1]['kt']);self.assertEqual(t['chart_data']['initialCoding']['codingCells'][1]['publishedAltitude'],'3200')
    def test_orphan_or_duplicate_true_course_is_not_borrowed(self):
        rows=fixture();rows.insert(9,'(000.0)');self.assertEqual(R.read(rows)['tables'],[])
        rows=fixture();rows.insert(2,'(000.0)');self.assertEqual(R.read(rows)['tables'],[])
    def test_unread_holding_appendix_cannot_become_a_leg(self):
        t=self.one(fixture()+['HM (1) UNKNOWN 000 (002.0)']);self.assertEqual(len(t['legs']),4);self.assertIn('holding-and-appendix-interpretation',t['partial']['unread']);self.assertIn('HM (1) UNKNOWN 000 (002.0)',t['chart_data']['sourceRows'])
    def test_runway_point_inside_this_uncoded_final_family_is_refused(self):
        rows=[r.replace('ZENAB','RW36') for r in fixture()];self.assertEqual(R.read(rows)['tables'],[])
    def test_missing_fix_on_published_missed_altitude_leg_stays_null(self):
        rows=[r.replace('010 CF ZENAC','010 CA -') for r in fixture()];t=self.one(rows);self.assertIsNone(t['legs'][2]['id']);self.assertIsNone(t['legs'][2]['lat']);self.assertTrue(t['legs'][2]['gap'])
    def test_bounds_and_malformed_inputs(self):
        for rows in (None,{},[None],['x']*10001,['x'*1000001]):
            self.assertFalse(R.detect(rows))
            with self.assertRaises(ValueError):R.read(rows)
    def test_registry_and_fixture_provenance(self):
        self.assertEqual(B.register_problems(),[]);self.assertEqual(B.fixture_problems(str(ROOT/'tests/v3/fixtures/procedure_readers')),[]);self.assertFalse(any('ils-rnav-segments' in e['layouts'] for e in B.READERS));self.assertNotIn('ils-rnav-segments',[e.name for e in L.LAYOUTS])


if __name__=='__main__':unittest.main()
