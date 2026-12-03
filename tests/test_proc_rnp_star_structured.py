"""Structured cells/refused supplement; accepted constraint semantics unchanged."""
import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import proc_rnp_star_rows as R

def rows():return (ROOT/'tests/fixtures/procedure_authors/it/nonserial_star.rows.txt').read_text(encoding='utf-8').splitlines()
def changed(old,new):return [r.replace(old,new) for r in rows()]
def size(v):return len(json.dumps(v,ensure_ascii=False,separators=(',',':')))

class StructuredStar(unittest.TestCase):
    def test_complete_table_keeps_previous_exact_shape(self):
        v=R.read(rows());self.assertEqual(set(v),{'kind','tables','warnings'});self.assertTrue(all('partial' not in t for t in v['tables']));self.assertEqual(v['warnings'],[])
    def test_unsigned_altitude_is_unknown_scoped_and_structured(self):
        r=[x.replace('+6400','5000') if x.startswith('TF ZENAC ') else x for x in rows()];v=R.read(r);t=v['tables'][0];self.assertIsNone(t['legs'][2]['alt']);self.assertIn('cells',t['partial']['unread']);self.assertTrue(any('ZENAA 2B: ZENAC unread altitude cell: 5000' in w for w in v['warnings']));self.assertNotIn('partial',v['tables'][1])
    def test_untyped_speed_is_unknown_and_structured(self):
        v=R.read(changed('-190','190'));self.assertIsNone(v['tables'][0]['legs'][2]['kt']);self.assertIn('cells',v['tables'][0]['partial']['unread'])
    def test_signed_constraint_semantics_are_unchanged(self):
        t=R.read(rows())['tables'][0];self.assertEqual(t['legs'][2]['alt'],{'type':'min','ft':6400});self.assertEqual(t['legs'][2]['kt'],190)
    def test_datum_warning_is_not_a_cells_flag(self):
        v=R.read(changed('Coordinates (WGS84)','Coordinates'));self.assertTrue(v['warnings']);self.assertTrue(all('partial' not in t for t in v['tables']))
    def test_bad_branch_is_refused_and_other_table_survives(self):
        v=R.read(changed('TF ZENAB','RF ZENAB'));self.assertEqual(v['refused'],['ZENAA 2B']);self.assertEqual([t['name'] for t in v['tables']],['ZENEE 1C'])
    def test_missing_units_is_refused_by_printed_name(self):
        v=R.read(changed('(kt)','(km/h)'));self.assertEqual(v['tables'],[]);self.assertEqual(v['refused'],['ZENAA 2B','ZENEE 1C'])
    def test_cell_warning_survives_later_branch_refusal(self):
        r=changed('+FL 90','9000');r=[x.replace('TF ZENDD 255','RF ZENDD 255') for x in r];v=R.read(r);self.assertEqual(v['refused'],['ZENAA 2B']);self.assertTrue(any('unread altitude cell: 9000' in w for w in v['warnings']))
    def test_printed_qualified_route_name_is_not_truncated(self):
        r=changed('ZENAA 2B','ZENAA 2B (ATC Discretion)');r=[x.replace('TF ZENAB','RF ZENAB') for x in r];self.assertEqual(R.read(r)['refused'],['ZENAA 2B (ATC Discretion)'])
    def test_exact_output_limits_cover_partial_refused_and_ordinary(self):
        for r in [rows(),changed('+6400','5000'),changed('TF ZENAB','RF ZENAB'),changed('(kt)','(km/h)')]:
            v=R.read(r);limit=size(v)
            with patch.object(R,'MAX_OUTPUT_CHARS',limit):self.assertEqual(R.read(r),v)
            with patch.object(R,'MAX_OUTPUT_CHARS',limit-1):
                with self.assertRaises(ValueError):R.read(r)
    def test_unknown_family_does_not_invent_refused_names(self):
        v=R.read(['Unrelated table','ZENAA 2B']);self.assertNotIn('refused',v);self.assertEqual(v['tables'],[])
    def test_actual_refused_count_limit_and_one_over(self):
        r=['STAR RNP1 RWY35 – Invented aerodrome']
        for k in range(128):r.append('A'+str(k).zfill(5)+' 1A')
        self.assertEqual(len(R.read(r)['refused']),128);r.append('B00000 1A')
        with self.assertRaises(ValueError):R.read(r)

if __name__=='__main__':unittest.main()
