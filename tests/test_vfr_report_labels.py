"""Invented place names on the measured standalone VRP label shape."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import vfr_report_labels as R


class ReportLabels(unittest.TestCase):
    def test_all_markers_and_multiline_names(self):
        r=R.read(['TOWNS BEFORE MARKERS\nVRP\nNORTH LAKE\nVRP\nSOUTH\nROUNDABOUT\n123'])
        self.assertEqual([p['label'] for p in r['points']],['NORTH LAKE','SOUTH ROUNDABOUT'])
        self.assertEqual(r['counts'],{'markers':2,'labels':2,'unreadMarkers':0})

    def test_road_names_and_eof(self):
        self.assertEqual(R.read(['VRP\nM12/M13\nINTERCHANGE'])['points'][0]['label'],'M12/M13 INTERCHANGE')

    def test_changes_and_prose_never_create_a_point(self):
        r=R.read(['CHANGE VRP ADDED\nNORTH LAKE\nFollow the VRP to the south'])
        self.assertEqual(r['points'],[]);self.assertEqual(r['counts']['markers'],0)

    def test_unread_marker_is_counted(self):
        r=R.read(['VRP\n123\nVRP\nNorth mixed case'])
        self.assertEqual(r['counts'],{'markers':2,'labels':0,'unreadMarkers':2});self.assertEqual(len(r['warnings']),2)

    def test_no_geometry_dct_or_default_levels(self):
        r=R.read(['VRP\nNORTH LAKE\n123'])
        self.assertFalse(r['complete']);self.assertEqual(r['routes'],[])
        self.assertIsNone(r['points'][0]['position']);self.assertNotIn('alt',r['points'][0])

    def test_oversize_name_is_not_truncated(self):
        self.assertEqual(R.read(['VRP\n'+'X'*81])['points'],[])
        self.assertEqual(R.read(['VRP\n'+'AXOPA\n'*6])['points'],[])

    def test_accented_published_names_are_not_lost(self):
        r=R.read(['VRP\nÉTANG NORD\n123\nVRP\nLÅNGSJÖN'])
        self.assertEqual([p['label'] for p in r['points']],['ÉTANG NORD','LÅNGSJÖN'])

    def test_page_and_bounds(self):
        self.assertEqual(R.read(['No marker','VRP\nWEST LAKE'])['points'][0]['page'],2)
        for p in [None,[],[None],['x']*65,['x'*2000001]]:self.assertFalse(R.read(p)['complete'])


if __name__ == '__main__':unittest.main()
