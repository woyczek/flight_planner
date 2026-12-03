"""Invented mutations of an invented ENR table: no distance-free airway leg."""
import sys,time,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import airnav_eaip as A


def page():
    return (ROOT/'tests/fixtures/enr_navaid_join/routes.html').read_text(encoding='utf-8')


def distance(value):
    return page().replace('33.0 NM',value)


class RequiredDistance(unittest.TestCase):
    def test_printed_positive_distance_and_other_fields_are_kept(self):
        leg=A.parse_enr33(page())[0]
        self.assertEqual((leg['route'],leg['a']['id'],leg['b']['id'],leg['nm']),('Z999','TSD','TSTAC',33.0))
        self.assertEqual((leg['dir'],leg['lower'],leg['upper']),('F',7500,24500))
    def test_missing_blank_or_wrong_unit_distance_refuses(self):
        for value in ('','unknown','33.0 KM','33.0 NMjunk'):
            with self.subTest(value=value),self.assertRaises(ValueError):
                A.parse_enr33(distance(value))
    def test_zero_and_float_overflow_refuse(self):
        for value in ('0 NM','0.000 NM','9'*400+' NM'):
            with self.subTest(value=value[:30]),self.assertRaises(ValueError):
                A.parse_enr33(distance(value))
    def test_malformed_decimal_refuses_by_value_error(self):
        with self.assertRaises(ValueError):A.parse_enr33(distance('1..2 NM'))
    def test_failure_after_another_valid_route_returns_no_partial_list(self):
        second=distance('').replace('Z999','Y998')
        with self.assertRaises(ValueError):A.parse_enr33(page()+second)
    def test_missing_distance_cannot_be_replaced_by_geodesic(self):
        with self.assertRaises(ValueError):A.parse_enr33(distance(''))
    def test_exact_input_bound_still_accepts_valid_page_and_refuses_one_over(self):
        p=page();p+=' '*(1000000-len(p));started=time.monotonic()
        self.assertEqual(len(A.parse_enr33(p)),1)
        self.assertLess(time.monotonic()-started,5)
        with self.assertRaises(ValueError):A.parse_enr33(p+' ')
    def test_near_input_bound_overflow_is_bounded_and_refused(self):
        p=distance('9'*900000+' NM');started=time.monotonic()
        with self.assertRaises(ValueError):A.parse_enr33(p)
        self.assertLess(time.monotonic()-started,5)


if __name__=='__main__':unittest.main()
