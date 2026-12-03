"""Invented explicit-coordinate tables; no original source values."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import proc_point_table as P


class PointTables(unittest.TestCase):
    def test_named_and_described_points_are_all_retained(self):
        rows=['Fix/Point Coordinates', 'AXOPA 420000.0N 0110000.0E',
              'BRG 123.45° Q / 2.0 QQQ 420100.0N 0110100.0E',
              'Q NDB 420200.0N 0110200.0E', 'DER 2 7 420300.0N 0110300.0E',
              'T EMPORARY RESERVED AREAS (TRA)', 'TRA text not a point']
        r=P.read(rows);self.assertTrue(r['complete']);self.assertEqual(len(r['points']),4);self.assertIsNone(r['points'][0]['datum'])
        self.assertEqual([p['id'] for p in r['points']],['AXOPA',None,'Q',None])
        self.assertEqual([p['role'] for p in r['points']],['point','bearing-distance-point','navaid','runway-departure-end'])
        self.assertEqual(r['points'][1]['label'],'BRG 123.45° Q / 2.0 QQQ')
        self.assertEqual(r['points'][1]['precisionSec'],[.1,.1])

    def test_symbol_coordinates_and_split_digits(self):
        r=P.read(['Fix/Point Coordinates', 'AXOPA – description 42°01\'02.3"N 011°0 4\'05.67"E'])
        p=r['points'][0];self.assertEqual(p['id'],'AXOPA')
        self.assertAlmostEqual(p['lat'],42+1/60+2.3/3600)
        self.assertAlmostEqual(p['lon'],11+4/60+5.67/3600)
        self.assertEqual(p['precisionSec'],[.1,.01])

    def test_global_hemispheres_and_named_vfr_points(self):
        r=P.read(['VFR Reporting points','NORTH LAKE 420102,3S 0110405,6W Mandatory report'])
        p=r['points'][0];self.assertLess(p['lat'],0);self.assertLess(p['lon'],0)
        self.assertIsNone(p['id']);self.assertEqual(p['label'],'NORTH LAKE')
        self.assertEqual(p['remarks'],'Mandatory report');self.assertTrue(p['reportingPoint'])

    def test_referenced_beacon_is_not_the_point_identity(self):
        r=P.read(['Fix/Point Coordinates','QQQ VORDME 420000N 0110000E',
                  'AXOPA – BRG 123.45° / 2.0NM QQQ 420100N 0110100E'])
        self.assertTrue(r['complete']);self.assertEqual([p['id'] for p in r['points']],['QQQ','AXOPA'])
        self.assertNotEqual(r['points'][0]['lat'],r['points'][1]['lat'])

    def test_invalid_or_partial_row_refuses_whole_table(self):
        for row in ['AXOPB 426000N 0110000E','AXOPB 420060N 0110000E','AXOPB 900001N 0110000E','AXOPB 420000N 1800001E','AXOPB -420000N 0110000E','AXOPB 9420000N 0110000E','AXOPB unknown coordinate']:
            with self.subTest(row=row):
                r=P.read(['Fix/Point Coordinates','AXOPA 420000N 0110000E',row])
                self.assertFalse(r['complete']);self.assertEqual(r['points'],[])

    def test_two_pairs_are_not_guessed(self):
        r=P.read(['Fix/Point Coordinates','AXOPA 420000N 0110000E 430000N 0120000E'])
        self.assertFalse(r['complete']);self.assertEqual(r['points'],[])

    def test_header_and_conflicts(self):
        self.assertFalse(P.read(['AXOPA 420000N 0110000E'])['complete'])
        r=P.read(['Fix/Point Coordinates','AXOPA 420000N 0110000E','AXOPA 430000N 0120000E'])
        self.assertFalse(r['complete']);self.assertEqual(len(r['points']),2)
        self.assertIn('conflicting',r['warnings'][0])

    def test_coordinate_header_and_stop(self):
        r=P.read(['Waypoint coordinates','Waypoint name WGS-84 latitude WGS-84 longitude',
                  'AXOPA 420000N 0110000E','AIRAC AIP AMDT 01/26','not in table'])
        self.assertTrue(r['complete']);self.assertEqual(len(r['points']),1);self.assertEqual(r['points'][0]['datum'],'WGS84')

    def test_bounds_and_empty_tables(self):
        for rows in [None,[None],['x']*10001,['x'*1000001],['Fix/Point Coordinates']]:
            self.assertFalse(P.read(rows)['complete'])


if __name__ == '__main__':unittest.main()
