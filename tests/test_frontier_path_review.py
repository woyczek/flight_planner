"""Invented mixed arc/FNT and strict source identities; no generated rings."""
import pathlib,sys,unittest
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/'tools'),str(pathlib.Path(__file__).parent)]
import aip45_frontier_paths as R
from frontier_path_fixtures import border,boundary,avx,document
class Review(unittest.TestCase):
 def test_mixed_clockwise_and_counterclockwise_centres_both_traversals(self):
  for instruction in ('CWA','CCA'):
   for start,end,indices in [(0,2,[0,1,2]),(3,0,[3,2,1,0])]:
    arc=avx(1,instruction).replace('</Avx>','<geoLatArc>510000N</geoLatArc><geoLongArc>0120000E</geoLongArc></Avx>');d=R.read(document(border()+boundary(body=avx(start,'FNT')+avx(end)+arc)));self.assertFalse(d['rejected']);self.assertEqual(d['resolved'][0]['frontiers'][0]['path']['indices'],indices);self.assertIn('arc-instructions-uninterpreted',d['resolved'][0]['unread']);self.assertNotIn('rings',d['resolved'][0])
 def test_border_remark_retained_and_marked(self):
  b=border().replace('</Gbr>','<txtRmk>Invented border note</txtRmk></Gbr>');d=R.read(document(b+boundary()));self.assertFalse(d['borderRejected']);self.assertIn('remarks-uninterpreted',d['borders'][0]['unread']);self.assertIn('Invented border note',str(d['borders'][0]['source']))
 def test_missing_invalid_or_stray_arc_centre_refuses_whole_boundary(self):
  for kind,extra in [('CWA',''),('CCA','<geoLatArc>990000N</geoLatArc><geoLongArc>0120000E</geoLongArc>'),('GRC','<geoLatArc>510000N</geoLatArc>')]:
   arc=avx(1,kind).replace('</Avx>',extra+'</Avx>');d=R.read(document(border()+boundary(body=avx(0,'FNT')+avx(2)+arc)));self.assertFalse(d['resolved']);self.assertTrue(d['rejected'])
 def test_bad_types_and_border_names_reject_without_repair(self):
  for b in [border().replace('OTHER','bad type'),border().replace('INVENTED_BORDER_1','&lt;bad&gt;'),border().replace('INVENTED_BORDER_1','bad&amp;name')]:
   d=R.read(document(b+boundary()));self.assertFalse(d['resolved']);self.assertTrue(d['borderRejected'])
if __name__=='__main__':unittest.main()
